import json

import pytest
from fastapi.testclient import TestClient

from backend import main

client = TestClient(main.app)


@pytest.fixture
def dataset_path(tmp_path, monkeypatch):
    # Point the real endpoint at an isolated file for dataset edge cases.
    path = tmp_path / "trending_topics.json"
    monkeypatch.setattr(main, "DATASET_PATH", path)
    return path


def test_successful_response():
    response = client.get("/api/trends")

    assert response.status_code == 200
    topics = response.json()
    assert len(topics) >= 5
    assert all(set(topic) == {"id", "title", "trend_score"} for topic in topics)


def test_ranks_topics_by_weighted_score(dataset_path):
    dataset_path.write_text(json.dumps([
        {"id": "views", "title": "Views", "views_24h": 10, "likes_24h": 0, "comments_24h": 0},
        {"id": "likes", "title": "Likes", "views_24h": 0, "likes_24h": 20, "comments_24h": 0},
        {"id": "comments", "title": "Comments", "views_24h": 0, "likes_24h": 0, "comments_24h": 25},
    ]), encoding="utf-8")

    response = client.get("/api/trends")

    assert response.status_code == 200
    assert [topic["id"] for topic in response.json()] == ["likes", "views", "comments"]


def test_calculates_fractional_score(dataset_path):
    dataset_path.write_text(json.dumps([
        {"id": "sample", "title": "Sample", "views_24h": 9, "likes_24h": 4, "comments_24h": 2},
    ]), encoding="utf-8")

    response = client.get("/api/trends")

    assert response.status_code == 200
    assert response.json() == [{"id": "sample", "title": "Sample", "trend_score": 6.1}]


def test_missing_dataset(dataset_path):
    response = client.get("/api/trends")

    assert response.status_code == 500
    assert response.json() == {"detail": "Could not load trending topics"}


def test_empty_dataset(dataset_path):
    dataset_path.write_text("[]", encoding="utf-8")

    response = client.get("/api/trends")

    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.parametrize("contents", [
    "{",
    '{"topics": []}',
    '[{"id": "bad", "title": "Bad", "views_24h": -1, "likes_24h": 0, "comments_24h": 0}]',
    '[{"id": "bad", "title": "Bad", "views_24h": true, "likes_24h": 0, "comments_24h": 0}]',
])
def test_invalid_dataset(dataset_path, contents):
    dataset_path.write_text(contents, encoding="utf-8")

    assert client.get("/api/trends").status_code == 500
