# PRD: ai_rsvp

**Version:** 0.1  
**Status:** 🟡 In development

---

## Problem

Organising a party RSVP by text or email is fragmented and hard to tally. A shareable QR code pointing to a form is easier for guests and keeps all responses in one place.

## Solution

A lightweight web app where:
- Guests scan a QR code → fill a form → see a thank-you page.
- The organiser visits `/admin` → sees all responses and a summary, and can export CSV.
- All event details and form fields are in `config/event.yaml` — no code changes needed to customise for a new event.

---

## Requirements

### Functional

1. System SHALL serve an RSVP form at `/rsvp` driven entirely by config.
2. System SHALL save each submission to persistent SQLite storage.
3. System SHALL redirect guests to a thank-you page after submission.
4. System SHALL serve an admin view at `/admin` protected by HTTP Basic Auth.
5. System SHALL provide CSV export at `/admin/export`.
6. System SHALL generate a QR code PNG from a given URL via `ai-rsvp-qr`.

### Non-functional

1. App SHALL run locally with a single `uv run uvicorn` command.
2. App SHALL be deployable to Railway or Render from the same codebase.
3. No env var SHALL be a hard runtime dependency — all have config-file defaults.

---

## Out of scope

- Email confirmations to guests
- Editing or cancelling an existing RSVP
- Payment or ticketing
- Multi-event support in a single deployment
