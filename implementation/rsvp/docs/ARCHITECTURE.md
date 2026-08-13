# Architecture: ai_rsvp

## Overview

A single-process FastAPI app. No external services required — SQLite is the data store.

```
Guest (browser / QR scan)
  │
  ▼
FastAPI app  (app.py)
  ├── GET  /rsvp       → renders rsvp.html (Jinja2)
  ├── POST /rsvp       → saves to SQLite → redirect /thanks
  ├── GET  /thanks     → renders thanks.html
  ├── GET  /admin      → renders admin.html (HTTP Basic Auth)
  └── GET  /admin/export → streams CSV

Config loader  (config.py)
  └── reads config/event.yaml at startup

DB layer  (db.py)
  └── SQLite via stdlib sqlite3
       └── responses table: id, created_at, data (JSON blob)

QR generator  (qr.py)
  └── CLI: ai-rsvp-qr <url> --output rsvp_qr.png
```

## Data model

Responses are stored as JSON blobs. This keeps the schema stable if form fields change between deployments.

```sql
CREATE TABLE responses (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL,    -- UTC ISO-8601
    data       TEXT NOT NULL     -- JSON: {field_key: value, ...}
);
```

## Config-driven form

The form fields rendered in `rsvp.html` are driven entirely by `config/event.yaml → form.fields`. The template loops over the field list and renders the correct HTML element per `type` (`text`, `email`, `number`, `select`, `textarea`). Adding or removing a field requires only a config change.

## Deployment targets

- **Local**: `uv run uvicorn ai_rsvp.app:app --reload`
- **Railway / Render**: single web service, start command sets `$PORT`
- **SQLite persistence**: database file path set via `storage.db_path` in config. On ephemeral hosts (Render free tier), data is lost on redeploy — use a persistent disk or Railway (which persists the filesystem).
