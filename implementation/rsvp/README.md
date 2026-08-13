# ai_rsvp

Config-driven RSVP web app with QR code generation. Edit `config/event.yaml` to customise for any event — no code changes required.

## Quick start

```bash
uv sync
uv run uvicorn ai_rsvp.app:app --reload
```

Open http://localhost:8000/rsvp

## Documentation

| Document | Purpose |
|----------|---------|
| [docs/RUNBOOK.md](docs/RUNBOOK.md) | All commands — local testing, deploy, QR code, export |
| [docs/CONFIGURATION.md](docs/CONFIGURATION.md) | Every config key explained |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | How the app works |
| [PRD.md](PRD.md) | Acceptance criteria and scope |
