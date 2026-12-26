import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock
import pytest
from fastapi import HTTPException
from app.services.github_urls import parse_github_repository
from app.services.scans import scanner_service, scan_storage_service
from app.services.projects.project_github_service import _pat_headers
from app.services.teams.github_service import _get_installation_token

@pytest.mark.parametrize('url', ['https://github.com/owner/repo', 'https://github.com/owner/repo.git/'])
def test_repository_url(url):
    assert parse_github_repository(url) == ('owner', 'repo')

@pytest.mark.parametrize('url', ['http://github.com/o/r', 'https://evil.test/github.com/o/r', 'https://github.com/o/r/tree/main', 'https://github.com/o/r?token=secret', 'https://github.com/o/..', 'https://user@github.com/o/r'])
def test_reject_malformed_repo_urls(url):
    with pytest.raises(HTTPException): parse_github_repository(url)

def test_public_repo_does_not_use_empty_bearer_or_app_secret():
    assert 'Authorization' not in _pat_headers('')
    assert asyncio.run(_get_installation_token(0)) == ''

def test_team_scan_fetches_selected_branch(monkeypatch):
    response = Mock(status_code=200)
    response.json.return_value = {'encoding':'base64', 'content':'aW50IG1haW4odm9pZCl7cmV0dXJuIDA7fQ=='}
    client = SimpleNamespace(get=AsyncMock(return_value=response))
    name, code = asyncio.run(scanner_service._fetch_blob_content(client, 'o', 'r', 'src/main.c', {}, 'feature/fix'))
    assert name == 'src/main.c' and 'main' in code
    assert client.get.call_args.kwargs['params'] == {'ref':'feature/fix'}

def test_history_retains_all_findings_and_stable_identifiers(monkeypatch):
    monkeypatch.setattr(scan_storage_service, 'cleanup_expired_reports', lambda _:None)
    db=Mock(); query=db.table.return_value
    for method in ['select','eq','order','limit','in_']: getattr(query,method).return_value=query
    findings=[{'id':'f1','scan_id':'s1','severity':'Critical'}, {'id':'f2','scan_id':'s1','severity':'High'}]
    query.execute.side_effect=[SimpleNamespace(data=[{'id':'s1'}]), SimpleNamespace(data=findings)]
    result=scan_storage_service.get_scans_for_user(db,'owner')
    assert result[0]['findings'] == findings
    assert result[0]['critical_findings'] == [findings[0]]
    assert result[0]['severity_counts'] == {'critical':1,'high':1,'medium':0,'low':0}
    assert query.select.call_args_list[-1].args[0].startswith('id,scan_id,')
    query.eq.assert_called_with('user_id', 'owner')

@pytest.mark.parametrize('role,branches,branch', [('viewer', [], 'main'), ('developer', ['dev'], 'main')])
def test_team_scan_rejects_unassigned_or_viewer_branch_before_fetch(monkeypatch, role, branches, branch):
    from app.services.teams import github_service
    monkeypatch.setattr(github_service, 'require_member', lambda *args:{'role':role,'branches':branches})
    db=Mock()
    with pytest.raises(HTTPException) as denied:
        asyncio.run(scanner_service.fetch_selected_code_hybrid('team',branch,['a.c'],'user',db))
    assert denied.value.status_code == 403
    db.table.assert_not_called()


def test_public_connection_request_accepts_explicit_empty_token():
    from app.models.teams import ConnectGithubRequest
    request = ConnectGithubRequest(repo_url="https://github.com/owner/repo", pat="")
    assert request.pat == ""


def test_project_deletion_removes_sources_and_report_objects_before_cascade(monkeypatch):
    from app.services.projects import project_service
    monkeypatch.setattr(project_service, 'require_owner', lambda *args:{'id':'p1','owner_id':'owner'})
    db=Mock(); query=db.table.return_value
    for method in ['select','in_','eq','delete']: getattr(query,method).return_value=query
    query.execute.side_effect=[
        SimpleNamespace(data=[{'storage_path':'p1/source.zip'}, {'storage_path':'p1/source.zip'}]),
        SimpleNamespace(data=[{'id':'s1','report_storage_path':'owner/s1/report.zip'}]),
        SimpleNamespace(data=[{'file_path':'owner/s1/report.zip'},{'file_path':'owner/s1/report.csv.zip'}]),
        SimpleNamespace(data=[]),SimpleNamespace(data=[]),
    ]
    project_service.delete_project('p1','owner',db)
    assert db.storage.from_.call_args_list[0].args == ('project-files',)
    assert db.storage.from_.call_args_list[1].args == ('scan-reports',)
    assert db.storage.from_.return_value.remove.call_args_list[0].args == (['p1/source.zip'],)
    assert set(db.storage.from_.return_value.remove.call_args_list[1].args[0]) == {'owner/s1/report.zip','owner/s1/report.csv.zip'}
    assert query.delete.call_count == 2


def test_project_delete_authorization_precedes_object_cleanup(monkeypatch):
    from app.services.projects import project_service
    def denied(*args): raise HTTPException(403,'Not owner')
    monkeypatch.setattr(project_service, 'require_owner', denied)
    db=Mock()
    with pytest.raises(HTTPException): project_service.delete_project('p1','other',db)
    db.storage.from_.assert_not_called()


def test_static_mode_does_not_claim_ai_correction_started():
    from app.services.model_scanner.graph_runner import iter_analysis_events
    events=list(iter_analysis_events('clean.c','int main(void) { return 0; }\n'))
    assert not any(event['event'] == 'correction_started' for event in events)

@pytest.mark.parametrize('fmt,content', [('pdf',b'%PDF-1.4\n'), ('csv',b'cwe,severity\nCWE-120,High\n')])
def test_report_download_accepts_unicode_project_names(monkeypatch, fmt, content):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from app.routers import scans
    from app.dependencies import get_current_user, get_supabase
    app=FastAPI();app.include_router(scans.router)
    app.dependency_overrides[get_current_user]=lambda:SimpleNamespace(id='owner')
    app.dependency_overrides[get_supabase]=lambda:Mock()
    monkeypatch.setattr(scans,'get_report_for_user',lambda *args:{'name':'Scan — مثال','file_path':'owner/report.zip','format':fmt})
    monkeypatch.setattr(scans,'load_report_from_zip',lambda *args:(content,'report.'+fmt,'application/pdf' if fmt=='pdf' else 'text/csv'))
    response=TestClient(app).get('/reports/report-id/download')
    assert response.status_code == 200 and response.content == content
    header=response.headers['content-disposition']
    assert 'filename*=UTF-8' in header and '%E2%80%94' in header
    assert header.isascii()
