# ai_event — Event Management Workshop Apps

Small, focused event-management demos built as standalone deployable services or local scripts.

| Demo | What it is | Package |
|---|---|---|
| **RSVP Web App** | Config-driven FastAPI RSVP site with QR invite codes, admin review, SQLite store, and one-click deploys to Fly.io / Render | `implementation/rsvp/` |
| **Family Pub Quiz** | Script that turns YAML question banks into printable and emailable quizmaster sheets | `implementation/quiz/` |

## Why this is a separate repo

The RSVP module depends only on FastAPI + Jinja2 + qrcode + uvicorn + httpx + SQLite — no code in common with the governed inference/context-assembly substrate in `ai_platform`. It was carrying deployment-specific files (`Dockerfile`, `fly.toml`, `render.yaml`) and binary artefacts (QR PNGs, a SQLite DB) that didn't belong in the core platform workspace. Keeping it here isolates deployment noise and keeps each repo's scope obvious.

Split rule: anything that depends on `ai-agent-core`, the context assembler, retriever substrate, trust/eval gate, or LLMOps contracts lives in `ai_platform`; anything that's an end-user deployable FastAPI app or local event script with no inference substrate lives here.

## Quick start

```bash
uv sync --all-packages

# generate an admin QR
uv run --package ai-rsvp ai-rsvp-qr --config implementation/rsvp/config/event_aida_60th.yaml --out rsvp_qr.png

# serve the RSVP app
uv run --package ai-rsvp ai-rsvp-serve --config implementation/rsvp/config/event_aida_60th.yaml

# generate the quiz sheets into ~/Documents/__ai/ai_event/quiz
uv run --package ai-quiz ai-quiz-generate
```

Then open the URL printed at startup. See `implementation/rsvp/docs/RUNBOOK.md` for deployment.

## Repo layout

```
ai_event/
├── implementation/
│   ├── quiz/                         — package: ai-quiz
│   │   ├── config/                   — question banks, one YAML per round
│   │   ├── src/ai_quiz/              — sheet generator
│   │   └── tests/
│   └── rsvp/                         — package: ai-rsvp
│       ├── config/                   — per-event YAML configs
│       ├── src/ai_rsvp/              — FastAPI app + QR + DB
│       │   ├── static/               — event banners/heroes
│       │   └── templates/            — Jinja2 RSVP + admin pages
│       ├── tests/
│       ├── docs/                     — ARCHITECTURE / CONFIGURATION / RUNBOOK
│       ├── Dockerfile / fly.toml / render.yaml
│       └── pyproject.toml            — preserved verbatim
├── pyproject.toml                    — uv workspace root
└── README.md
```
