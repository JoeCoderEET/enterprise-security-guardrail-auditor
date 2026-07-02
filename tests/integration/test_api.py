from pathlib import Path
import pytest
from starlette.testclient import TestClient

FIXTURES_DIR = Path(__file__).parent.parent.parent / "fixtures"


def test_root(client: TestClient):
    resp = client.get("/")
    assert resp.status_code == 200
    assert "message" in resp.json()


def test_health(client: TestClient):
    resp = client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert "status" in data
    assert data["db"] == "connected"


def test_scan_vulnerable_tf(client: TestClient):
    tf_path = FIXTURES_DIR / "vulnerable.tf"
    with open(tf_path, "rb") as f:
        resp = client.post("/scans", files={"file": ("vulnerable.tf", f, "text/plain")})
    assert resp.status_code == 200
    data = resp.json()
    assert data["risk_score"] > 0
    assert data["finding_count"] > 0
    assert data["risk_label"] in ("HIGH", "CRITICAL")


def test_scan_invalid_extension(client: TestClient):
    resp = client.post("/scans", files={"file": ("infra.txt", b"not terraform", "text/plain")})
    assert resp.status_code == 400


def test_list_scans(client: TestClient):
    tf_path = FIXTURES_DIR / "vulnerable.tf"
    with open(tf_path, "rb") as f:
        client.post("/scans", files={"file": ("vulnerable.tf", f, "text/plain")})
    resp = client.get("/scans")
    assert resp.status_code == 200
    assert resp.json()["total"] >= 1


def test_get_scan_detail(client: TestClient):
    tf_path = FIXTURES_DIR / "vulnerable.tf"
    with open(tf_path, "rb") as f:
        scan = client.post("/scans", files={"file": ("vulnerable.tf", f, "text/plain")}).json()
    resp = client.get(f"/scans/{scan['id']}")
    assert resp.status_code == 200
    assert "findings" in resp.json()


def test_export_csv(client: TestClient):
    tf_path = FIXTURES_DIR / "vulnerable.tf"
    with open(tf_path, "rb") as f:
        scan = client.post("/scans", files={"file": ("vulnerable.tf", f, "text/plain")}).json()
    resp = client.get(f"/scans/{scan['id']}/export")
    assert resp.status_code == 200
    assert "rule_id" in resp.text


def test_delete_scan(client: TestClient):
    tf_path = FIXTURES_DIR / "vulnerable.tf"
    with open(tf_path, "rb") as f:
        scan = client.post("/scans", files={"file": ("vulnerable.tf", f, "text/plain")}).json()
    resp = client.delete(f"/scans/{scan['id']}")
    assert resp.status_code == 204
    assert client.get(f"/scans/{scan['id']}").status_code == 404


def test_get_nonexistent_scan(client: TestClient):
    assert client.get("/scans/99999").status_code == 404
