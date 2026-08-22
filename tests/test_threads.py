import importlib
import re

import pytest
from starlette.testclient import TestClient


@pytest.fixture
def client(tmp_path, monkeypatch):
    database = tmp_path / "valmiki.db"
    monkeypatch.setenv("VALMIKI_DB_PATH", str(database))
    web = importlib.import_module("valmiki.app")
    connection = getattr(web._thread_local, "conn", None)
    if connection is not None:
        connection.close()
    web._thread_local.conn = None
    web.db_path = database
    web._init_db()
    with TestClient(web.app) as test_client:
        test_client.post(
            "/login/submit",
            data={
                "first_name": "Test",
                "last_name": "Reader",
                "birth_date": "2000-01-01",
            },
        )
        yield test_client
    connection = getattr(web._thread_local, "conn", None)
    if connection is not None:
        connection.close()
    web._thread_local.conn = None


def test_duplicate_thread_name_shows_error_without_creating_thread(client):
    response = client.get(
        "/threads/new",
        params={"name": "Sundara Kanda", "kanda": 2, "sarga": 3},
        headers={"HX-Request": "true"},
    )

    assert response.status_code == 200
    assert "same name already exists" in response.text.lower()
    assert client.get("/").text.count("Sundara Kanda") == 1


def test_successful_thread_creation_shows_confirmation_and_thread_card(client):
    response = client.get(
        "/threads/new",
        params={"name": "Aranya Study", "kanda": 3, "sarga": 4},
        headers={"HX-Request": "true"},
    )

    assert response.status_code == 200
    assert "Created" in response.text
    assert "background:#14532d" in response.text
    assert "Aranya Study" in response.text
    assert "Resume" in response.text


def test_reset_restores_progress_to_thread_creation_position(client):
    created = client.get(
        "/threads/new",
        params={"name": "Resettable", "kanda": 3, "sarga": 4, "sloka": 9},
        headers={"HX-Request": "true"},
    )
    thread_id = int(re.search(r'thread-card-(\d+)', created.text).group(1))
    client.post(
        "/kanda/5/sarga/6/sloka/7/mark-read",
        params={"thread": thread_id},
    )

    response = client.post(
        f"/threads/{thread_id}/reset-progress",
        headers={"HX-Request": "true"},
    )

    assert response.status_code == 200
    assert f'/kanda/3/sarga/4/sloka/1?thread={thread_id}' in response.text
    assert "Reset reading progress" in response.text
