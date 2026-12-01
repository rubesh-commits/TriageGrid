"""Tests for app/security.py."""

from fastapi.testclient import TestClient

from app.main import create_app


def test_security_headers_present():
    with TestClient(create_app()) as client:
        resp = client.get("/healthz")
        assert resp.status_code == 200
        assert "Content-Security-Policy" in resp.headers
        assert resp.headers["X-Content-Type-Options"] == "nosniff"
        assert resp.headers["Referrer-Policy"] == "no-referrer"
        assert "Strict-Transport-Security" in resp.headers


def test_rate_limiter_returns_429():
    with TestClient(create_app(rate_limit_per_minute=3)) as client:
        assert client.get("/api/coverage").status_code == 200
        assert client.get("/api/coverage").status_code == 200
        assert client.get("/api/coverage").status_code == 200
        limited = client.get("/api/coverage")
        assert limited.status_code == 429
        assert limited.headers.get("Retry-After") == "60"


def test_oversized_body_rejected():
    with TestClient(create_app()) as client:
        big_payload = {"data": "x" * 70000}
        resp = client.post("/api/georeference", json=big_payload)
        assert resp.status_code == 413
