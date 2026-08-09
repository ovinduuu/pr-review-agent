from unittest.mock import patch

from fastapi.testclient import TestClient

from src.agent.executor import ReviewIncompleteError
from src.agent.workflow import ReviewInputError
from src.api.app import create_app
from src.tools.github_fetch import GitHubFetchError


def test_health_check():
    client = TestClient(create_app())
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_create_review_requires_exactly_one_source():
    client = TestClient(create_app())
    response = client.post("/api/reviews", json={})
    assert response.status_code == 422


def test_create_review_rejects_multiple_sources():
    client = TestClient(create_app())
    response = client.post(
        "/api/reviews", json={"diff_text": "diff", "pr_url": "https://github.com/o/r/pull/1"}
    )
    assert response.status_code == 422


def test_create_review_returns_structured_result():
    client = TestClient(create_app())
    fake_result = {
        "verdict": "request_changes",
        "summary": "Found one issue.",
        "findings": [
            {
                "file": "app.py",
                "line_start": 3,
                "line_end": 3,
                "severity": "warning",
                "category": "style",
                "message": "Unused import.",
                "suggested_fix": "Remove the unused import.",
            }
        ],
    }
    with patch("src.api.routes.run_review", return_value=fake_result):
        response = client.post("/api/reviews", json={"diff_text": "diff --git a/x b/x\n"})

    assert response.status_code == 200
    body = response.json()
    assert body["verdict"] == "request_changes"
    assert body["findings"][0]["file"] == "app.py"


def test_create_review_maps_input_error_to_400():
    with patch("src.api.routes.run_review", side_effect=ReviewInputError("bad input")):
        client = TestClient(create_app())
        response = client.post("/api/reviews", json={"diff_text": "diff"})
    assert response.status_code == 400


def test_create_review_maps_github_error_to_502():
    with patch("src.api.routes.run_review", side_effect=GitHubFetchError("github down")):
        client = TestClient(create_app())
        response = client.post(
            "/api/reviews", json={"pr_url": "https://github.com/o/r/pull/1"}
        )
    assert response.status_code == 502


def test_create_review_maps_incomplete_review_to_504():
    with patch("src.api.routes.run_review", side_effect=ReviewIncompleteError("timed out")):
        client = TestClient(create_app())
        response = client.post("/api/reviews", json={"diff_text": "diff"})
    assert response.status_code == 504


def test_create_review_maps_unexpected_error_to_500():
    with patch("src.api.routes.run_review", side_effect=RuntimeError("boom")):
        client = TestClient(create_app())
        response = client.post("/api/reviews", json={"diff_text": "diff"})
    assert response.status_code == 500
