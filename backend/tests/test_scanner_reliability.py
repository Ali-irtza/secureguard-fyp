import asyncio
import io
import os
from pathlib import Path
from unittest.mock import patch
import zipfile

os.environ.setdefault('SUPABASE_URL', 'https://example.invalid')
os.environ.setdefault('SUPABASE_ANON_KEY', 'offline-test')
os.environ.setdefault('SUPABASE_SERVICE_ROLE_KEY', 'offline-test')
os.environ['SCANNER_AI_ENABLED'] = 'false'
import pytest
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.testclient import TestClient
from app.services.model_scanner import graph_runner as graph
from app.services.model_scanner import static_analyzer as static
from app.services.scans.upload_service import _extract_upload_files, MAX_UPLOAD_BYTES

VULNERABLE = '#include <string.h>\nint main(int argc, char **argv) { char buf[8]; strcpy(buf, argv[1]); return buf[0]; }\n'
CLEAN = 'int main(void) { return 0; }\n'


def test_real_tools_preserve_buffer_overflow(tmp_path):
    path = tmp_path / 'example.c'
    path.write_text(VULNERABLE)
    raw = static.run_flawfinder(str(path))
    findings = static.parse_flawfinder_output(raw)
    assert any('CWE-120' in f['possible_cwes'] for f in findings)
    assert 'CWE-120' in static.analyze_file(str(path))


def test_scan_without_model_retains_evidence():
    with patch.object(graph.requests, 'post', side_effect=AssertionError('No external calls allowed')):
        result = graph.run_analysis('example.c', VULNERABLE)
    assert result['analysis_mode'] == 'static'
    assert any(v['cwe_id'] == 'CWE-120' and v['line_number'] == 2 for v in result['vulnerabilities'])
    assert result['corrected_code'] == 'None'
    assert not result['corrected_code_is_clean']


def test_clean_scan_has_no_findings():
    result = graph.run_analysis('clean.c', CLEAN)
    assert not result['is_vulnerable']
    assert 'No issues detected' in result['static_findings']


def test_invalid_syntax_is_rejected():
    with pytest.raises(graph.SyntaxValidationError):
        graph.run_analysis('broken.c', 'int main( { return 0; }')


def test_missing_tools_never_claim_safe(tmp_path, monkeypatch):
    path = tmp_path / 'sample.c'; path.write_text(VULNERABLE)
    monkeypatch.setenv('PATH', '/nonexistent')
    with pytest.raises(RuntimeError, match='incomplete'):
        static.analyze_file(str(path))


def test_invalid_tool_output_never_claim_safe():
    with pytest.raises(RuntimeError):
        static.parse_cppcheck_output('broken XML')
    with pytest.raises(RuntimeError):
        static.parse_flawfinder_output('<li>unexpected format</li>')


@pytest.mark.parametrize('model_response', [('', 'unavailable'), ('invalid json', ''), ('{}', '')])
def test_model_failure_preserves_static_findings(model_response):
    with patch.object(graph.settings, 'scanner_ai_enabled', True), patch.object(graph, 'call_model', return_value=model_response):
        result = graph.run_analysis('example.c', VULNERABLE)
    assert result['analysis_mode'] == 'static'
    assert result['warnings']
    assert any(v['cwe_id'] == 'CWE-120' for v in result['vulnerabilities'])


# Exercise actual multipart decoding and the actual scanner together, without a database.
app = FastAPI()
@app.post('/scan')
async def scan(files: list[UploadFile] = File(...)):
    extracted = await _extract_upload_files(files)
    return {name: graph.run_analysis(name, code) for name, code in extracted.items()}
client = TestClient(app)


def test_multipart_file_scan():
    response = client.post('/scan', files={'files': ('example.c', VULNERABLE, 'text/plain')})
    assert response.status_code == 200
    assert response.json()['example.c']['is_vulnerable']


def test_zip_scan():
    data = io.BytesIO()
    with zipfile.ZipFile(data, 'w') as archive:
        archive.writestr('src/example.c', VULNERABLE)
        archive.writestr('notes.txt', 'ignored')
    response = client.post('/scan', files={'files': ('code.zip', data.getvalue(), 'application/zip')})
    assert response.status_code == 200
    assert response.json()['src/example.c']['is_vulnerable']


@pytest.mark.parametrize('name,body,status', [('code.py', b'print(1)',422),('broken.zip',b'not zip',422),('empty.c',b' ',422),('large.c',b'x'*(MAX_UPLOAD_BYTES+1),413),('../bad.c',b'int main(){}',422)])
def test_rejected_uploads(name, body, status):
    assert client.post('/scan', files={'files': (name,body)}).status_code == status


def test_zip_path_traversal():
    data=io.BytesIO()
    with zipfile.ZipFile(data,'w') as archive:archive.writestr('../bad.c', CLEAN)
    assert client.post('/scan', files={'files': ('code.zip',data.getvalue())}).status_code == 422


def test_zip_expansion_limit():
    data=io.BytesIO()
    with zipfile.ZipFile(data,'w',compression=zipfile.ZIP_DEFLATED) as archive:archive.writestr('large.c',b'x'*(MAX_UPLOAD_BYTES+1))
    assert client.post('/scan', files={'files': ('code.zip',data.getvalue())}).status_code == 413


def test_streaming_and_sync_agree():
    events=list(graph.iter_analysis_events('example.c', VULNERABLE))
    result=next(e['result'] for e in events if e['event']=='file_result')
    sync=graph.run_analysis('example.c', VULNERABLE)
    assert result['vulnerabilities']==sync['vulnerabilities']

@pytest.fixture
def actual_api(monkeypatch):
    from types import SimpleNamespace
    from app.main import app as actual_app
    from app.dependencies import get_current_user, get_supabase
    from app.routers import scans
    actual_app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(id='test-user')
    actual_app.dependency_overrides[get_supabase] = lambda: object()
    monkeypatch.setattr(scans, 'save_scanned_sources_zip', lambda *a, **kw: None)
    monkeypatch.setattr(scans, 'create_scan_record', lambda *a, **kw: 'offline-test-scan')
    monkeypatch.setattr(scans, 'save_vulnerabilities', lambda *a, **kw: None)
    monkeypatch.setattr(scans, 'save_report_artifact', lambda *a, **kw: None)
    try:
        yield TestClient(actual_app)
    finally:
        actual_app.dependency_overrides.clear()


def test_actual_upload_route_response(actual_api):
    response=actual_api.post('/scan/upload-files',files={'files':('example.c',VULNERABLE)})
    assert response.status_code==200,response.text
    result=response.json()
    assert result['analysis_mode']=='static'
    assert any(v['cwe_id']=='CWE-120' for v in result['vulnerabilities'])
    assert result['scan_id']=='offline-test-scan'


def test_actual_stream_route_response(actual_api):
    import json
    response=actual_api.post('/scan/upload-files/stream',files={'files':('example.c',VULNERABLE)})
    events=[json.loads(line) for line in response.text.splitlines()]
    assert not any(e['event']=='error' for e in events)
    result=next(e['result'] for e in events if e['event']=='scan_result')
    assert result['analysis_mode']=='static'
    assert any(v['cwe_id']=='CWE-120' for v in result['vulnerabilities'])


def test_actual_json_upload_rejects_non_source(actual_api):
    response=actual_api.post('/scan/upload',json={'filename':'bad.py','source_code':'print(1)','project_id':'test'})
    assert response.status_code==422


def test_actual_app_rejects_anonymous_scan():
    from app.main import app as actual_app
    response=TestClient(actual_app).post('/scan/upload-files',files={'files':('example.c',VULNERABLE)})
    assert response.status_code in (401,403)
