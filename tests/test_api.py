from fastapi.testclient import TestClient

from app.main import app
from app.triage import classify

client = TestClient(app)


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_classify_rules():
    assert classify("Request timed out after 30s") == "timeout"
    assert classify("AssertionError: expected 3 but got 4") == "assertion"
    assert classify("Connection refused by host") == "connection"
    assert classify("kernel: Out of memory: killed process") == "resource"
    assert classify("Segmentation fault (core dumped)") == "crash"
    assert classify("Permission denied (403 Forbidden)") == "permission"
    assert classify("all good") == "other"


def test_triage_counts_and_skips_blank_lines():
    payload = {"lines": ["timeout waiting for device", "", "timed out again", "weird thing"]}
    r = client.post("/triage", json=payload)
    assert r.status_code == 200
    body = r.json()
    assert body["total"] == 3
    assert body["by_category"] == {"timeout": 2, "other": 1}


def test_metrics_exposed():
    client.post("/triage", json={"lines": ["panic: runtime error"]})
    r = client.get("/metrics")
    assert r.status_code == 200
    assert "triage_requests_total" in r.text
