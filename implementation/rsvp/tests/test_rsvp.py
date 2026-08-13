"""Unit tests — no live server, no network, SQLite in a temp file."""
from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient


# ---------------------------------------------------------------------------
# Minimal config fixture
# ---------------------------------------------------------------------------

_MINIMAL_CONFIG = {
    "event": {
        "name": "Test Party",
        "host": "Tester",
        "date": "TBC",
        "time": "TBC",
        "location": "TBC",
        "tagline": "Join us!",
    },
    "form": {
        "title": "RSVP",
        "submit_label": "Send",
        "fields": [
            {"key": "name", "label": "Name", "type": "text", "required": True},
            {"key": "email", "label": "Email", "type": "email", "required": False},
            {
                "key": "attending",
                "label": "Attending?",
                "type": "select",
                "required": True,
                "options": ["Yes", "No"],
            },
        ],
    },
    "admin": {"username": "admin", "password": "test"},
    "storage": {},  # db_path set per test
}


@pytest.fixture()
def cfg_file(tmp_path: Path):
    cfg = dict(_MINIMAL_CONFIG)
    cfg["storage"] = {"db_path": str(tmp_path / "test.db")}
    p = tmp_path / "event.yaml"
    p.write_text(yaml.dump(cfg))
    return p


@pytest.fixture()
def client(cfg_file: Path):
    from ai_rsvp.app import create_app
    app = create_app(cfg_file)
    return TestClient(app, raise_server_exceptions=True)


# ---------------------------------------------------------------------------
# Route tests
# ---------------------------------------------------------------------------

def test_root_redirects_to_rsvp(client: TestClient) -> None:
    resp = client.get("/", follow_redirects=False)
    assert resp.status_code == 307
    assert resp.headers["location"] == "/rsvp"


def test_rsvp_form_renders(client: TestClient) -> None:
    resp = client.get("/rsvp")
    assert resp.status_code == 200
    assert "Test Party" in resp.text
    assert "Name" in resp.text


def test_submit_new_shows_received(client: TestClient) -> None:
    resp = client.post(
        "/rsvp",
        data={"name": "Jane Smith", "email": "", "attending": "Yes"},
        follow_redirects=False,
    )
    assert resp.status_code == 303
    assert resp.headers["location"] == "/thanks"

    thanks = client.get("/thanks")
    assert "Your RSVP has been received." in thanks.text
    assert "I look forward to celebrating with you!" in thanks.text


def test_submit_update_shows_updated(client: TestClient) -> None:
    client.post("/rsvp", data={"name": "Jane Smith", "email": "jane@example.com", "attending": "Yes"})
    resp = client.post(
        "/rsvp",
        data={"name": "Jane Smith", "email": "jane@example.com", "attending": "No"},
        follow_redirects=False,
    )
    assert resp.headers["location"] == "/thanks?updated=1"

    thanks = client.get("/thanks?updated=1")
    assert "Your RSVP has been updated." in thanks.text
    assert "I look forward to celebrating with you!" in thanks.text


def test_admin_requires_auth(client: TestClient) -> None:
    resp = client.get("/admin")
    assert resp.status_code == 401


def test_admin_shows_responses(client: TestClient) -> None:
    client.post("/rsvp", data={"name": "Alice", "email": "", "attending": "Yes"})
    resp = client.get("/admin", auth=("admin", "test"))
    assert resp.status_code == 200
    assert "Alice" in resp.text


def test_admin_export_csv(client: TestClient) -> None:
    client.post("/rsvp", data={"name": "Bob", "email": "", "attending": "No"})
    resp = client.get("/admin/export", auth=("admin", "test"))
    assert resp.status_code == 200
    assert "text/csv" in resp.headers["content-type"]
    assert "Bob" in resp.text


# ---------------------------------------------------------------------------
# Upsert behaviour tests
# ---------------------------------------------------------------------------

def test_upsert_same_email_overwrites(cfg_file: Path) -> None:
    from ai_rsvp import config as cfg_module, db

    cfg = cfg_module.load(cfg_file)
    db_path = cfg["storage"]["db_path"]
    db.init(db_path)

    db.upsert_response(db_path, {"email": "a@b.com", "attending": "Yes"})
    db.upsert_response(db_path, {"email": "a@b.com", "attending": "No"})

    rows = db.get_all(db_path)
    assert len(rows) == 1
    assert rows[0]["attending"] == "No"
    assert rows[0]["updated_at"] is not None


def test_upsert_blank_email_always_inserts(cfg_file: Path) -> None:
    from ai_rsvp import config as cfg_module, db

    cfg = cfg_module.load(cfg_file)
    db_path = cfg["storage"]["db_path"]
    db.init(db_path)

    db.upsert_response(db_path, {"email": "", "attending": "Yes"})
    db.upsert_response(db_path, {"email": "", "attending": "Yes"})

    assert len(db.get_all(db_path)) == 2


def test_db_summary(cfg_file: Path) -> None:
    from ai_rsvp import config as cfg_module, db

    cfg = cfg_module.load(cfg_file)
    db_path = cfg["storage"]["db_path"]
    db.init(db_path)
    db.upsert_response(db_path, {"attending": "Yes"})
    db.upsert_response(db_path, {"attending": "Yes"})
    db.upsert_response(db_path, {"attending": "No"})

    summary = db.get_summary(db_path)
    assert summary["Yes"] == 2
    assert summary["No"] == 1
