from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def test_audit_rejects_internal_url():
    r = client.post("/audit", json={"url": "http://127.0.0.1:8000/"})
    assert r.status_code == 400


def test_audit_security_rejects_metadata_ip():
    r = client.post("/audit/security", json={"url": "http://169.254.169.254/latest/meta-data/"})
    assert r.status_code == 400


def test_discover_rejects_localhost():
    r = client.post("/scan/discover", json={"institution_name": "x", "root_url": "http://localhost"})
    assert r.status_code == 400
