import csv
import io
import secrets
from pathlib import Path
from typing import Annotated, Any

import uvicorn
from fastapi import Depends, FastAPI, Form, HTTPException, Request, status
from fastapi.responses import RedirectResponse, StreamingResponse
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from . import config as cfg_module
from . import db

TEMPLATES_DIR = Path(__file__).parent / "templates"
STATIC_DIR = Path(__file__).parent / "static"

_cfg: dict[str, Any] = {}


def _get_config() -> dict[str, Any]:
    return _cfg


security = HTTPBasic()


def _require_admin(
    credentials: Annotated[HTTPBasicCredentials, Depends(security)],
    cfg: Annotated[dict, Depends(_get_config)],
) -> None:
    admin = cfg.get("admin", {})
    correct_user = secrets.compare_digest(credentials.username, admin.get("username", "admin"))
    correct_pass = secrets.compare_digest(credentials.password, admin.get("password", "changeme"))
    if not (correct_user and correct_pass):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect credentials",
            headers={"WWW-Authenticate": "Basic"},
        )


def create_app(config_path: Path | None = None) -> FastAPI:
    global _cfg
    _cfg = cfg_module.load(config_path)

    db_path: str = _cfg.get("storage", {}).get("db_path", "./rsvp.db")
    db.init(db_path)

    app = FastAPI(title=_cfg["event"]["name"], docs_url=None, redoc_url=None)
    templates = Jinja2Templates(directory=str(TEMPLATES_DIR))
    if STATIC_DIR.exists():
        app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

    @app.get("/")
    async def root() -> RedirectResponse:
        return RedirectResponse(url="/rsvp")

    @app.get("/rsvp")
    async def rsvp_form(request: Request):  # type: ignore[return]
        return templates.TemplateResponse(request, "rsvp.html", {"cfg": _cfg})

    @app.post("/rsvp")
    async def rsvp_submit(request: Request) -> RedirectResponse:
        form_data = await request.form()
        fields = _cfg["form"]["fields"]
        data = {f["key"]: form_data.get(f["key"], "") for f in fields}
        email_key = _email_key(_cfg)
        _, was_updated = db.upsert_response(db_path, data, email_key)
        dest = "/thanks?updated=1" if was_updated else "/thanks"
        return RedirectResponse(url=dest, status_code=303)

    @app.get("/thanks")
    async def thanks(request: Request):  # type: ignore[return]
        updated = request.query_params.get("updated") == "1"
        return templates.TemplateResponse(request, "thanks.html", {"cfg": _cfg, "updated": updated})

    @app.get("/admin", dependencies=[Depends(_require_admin)])
    async def admin_view(request: Request):  # type: ignore[return]
        attending_key = _attending_key(_cfg)
        responses = db.get_all(db_path)
        summary = db.get_summary(db_path, attending_key)
        return templates.TemplateResponse(
            request,
            "admin.html",
            {"cfg": _cfg, "responses": responses, "summary": summary},
        )

    @app.get("/admin/export", dependencies=[Depends(_require_admin)])
    async def admin_export() -> StreamingResponse:
        rows = db.get_all(db_path)
        if not rows:
            raise HTTPException(status_code=404, detail="No responses yet.")
        buf = io.StringIO()
        writer = csv.DictWriter(buf, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
        buf.seek(0)
        return StreamingResponse(
            iter([buf.getvalue()]),
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=rsvp_responses.csv"},
        )

    return app


def _attending_key(cfg: dict[str, Any]) -> str:
    for field in cfg.get("form", {}).get("fields", []):
        if field.get("type") == "select":
            return field["key"]
    return "attending"


def _email_key(cfg: dict[str, Any]) -> str:
    for field in cfg.get("form", {}).get("fields", []):
        if field.get("type") == "email":
            return field["key"]
    return "email"


def serve() -> None:
    app = create_app()
    uvicorn.run(app, host="0.0.0.0", port=8000)


# Render/Railway expect an `app` object at module level.
try:
    app = create_app()
except FileNotFoundError:
    app = FastAPI(title="ai_rsvp", docs_url=None, redoc_url=None)
