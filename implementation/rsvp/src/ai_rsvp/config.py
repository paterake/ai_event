import os
from pathlib import Path
from typing import Any

import yaml

_DEFAULT_CONFIG = Path("config/event.yaml")


def load(path: Path | None = None) -> dict[str, Any]:
    config_path = path or Path(os.environ.get("RSVP_CONFIG", str(_DEFAULT_CONFIG)))
    with open(config_path) as f:
        cfg = yaml.safe_load(f)

    # Optional env var overrides — avoids editing YAML on the server.
    if pw := os.environ.get("RSVP_ADMIN_PASSWORD"):
        cfg.setdefault("admin", {})["password"] = pw
    if db := os.environ.get("RSVP_DB_PATH"):
        cfg.setdefault("storage", {})["db_path"] = db

    return cfg
