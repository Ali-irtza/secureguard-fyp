import io
from types import SimpleNamespace
from unittest.mock import Mock
import zipfile
import pytest
from fastapi import HTTPException
from app.services.project_files import file_service as service


def fake_db(others):
    db=Mock()
    q=db.table.return_value
    q.select.return_value=q; q.eq.return_value=q; q.neq.return_value=q; q.delete.return_value=q
    q.execute.side_effect=[SimpleNamespace(data=[{'id':'row','storage_path':'project/scan-sources/actual.zip','filename':'nested/a.c'}]),SimpleNamespace(data=others),SimpleNamespace(data=[])]
    return db


def test_final_archive_file_removes_actual_object(monkeypatch):
    monkeypatch.setattr(service,'_require_project_owner',lambda *a:None)
    db=fake_db([])
    service.delete_project_file('project','nested/a.c','owner',db)
    db.storage.from_.return_value.remove.assert_called_once_with(['project/scan-sources/actual.zip'])


def test_shared_archive_retains_other_source(monkeypatch):
    monkeypatch.setattr(service,'_require_project_owner',lambda *a:None)
    db=fake_db([{'filename':'b.c'}])
    raw=io.BytesIO()
    with zipfile.ZipFile(raw,'w') as z:
        z.writestr('nested/a.c','deleted');z.writestr('b.c','keep')
    db.storage.from_.return_value.download.return_value=raw.getvalue()
    upload=Mock();monkeypatch.setattr(service,'_upload_bytes',upload)
    service.delete_project_file('project','nested/a.c','owner',db)
    with zipfile.ZipFile(io.BytesIO(upload.call_args.args[1])) as z:
        assert z.namelist()==['b.c']
        assert z.read('b.c')==b'keep'
    db.storage.from_.return_value.remove.assert_not_called()


def test_non_owner_cannot_delete(monkeypatch):
    def reject(*a):raise HTTPException(403,'Not owner')
    monkeypatch.setattr(service,'_require_project_owner',reject)
    db=Mock()
    with pytest.raises(HTTPException):service.delete_project_file('project','a.c','other',db)
    db.table.assert_not_called()
