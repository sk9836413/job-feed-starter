import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")  # needed by TestClient

from fastapi.testclient import TestClient  # noqa: E402

from app import JOBS, app  # noqa: E402
from jobfeed.feed import search  # noqa: E402

client = TestClient(app)


def test_get_jobs_matches_search_and_is_newest_first():
    r = client.get("/jobs", params={"city": "Pune", "q": "analyst"})
    assert r.status_code == 200
    body = r.json()
    assert body == search(JOBS, city="Pune", role_contains="analyst") != []
    assert r.headers["x-total-count"] == str(len(body))
    assert [j["posted_on"] for j in body] == sorted((j["posted_on"] for j in body), reverse=True)


def test_get_jobs_without_params_is_the_fresher_feed():
    assert len(client.get("/jobs").json()) == 206
    assert len(client.get("/jobs", params={"fresher_only": "false"}).json()) == 300


def test_get_jobs_rejects_bad_input():
    assert client.get("/jobs", params={"q": "x" * 101}).status_code == 422
    assert client.get("/jobs", params={"fresher_only": "maybe"}).status_code == 422


def test_unknown_city_is_an_empty_list_not_an_error():
    r = client.get("/jobs", params={"city": "Atlantis"})
    assert r.status_code == 200 and r.json() == []
