# Runbook: ai_rsvp

> **All commands must be run from `implementation/ai_rsvp/`**, not the repo root.
> Run `cd implementation/ai_rsvp` once before anything below.

---

## Run locally

```bash
cd implementation/ai_rsvp
uv sync
RSVP_CONFIG=config/event_aida_60th.yaml uv run uvicorn ai_rsvp.app:app --reload
```

The `--reload` flag restarts automatically when you edit the config or any source file.

### Test checklist

| URL | What to verify |
|-----|----------------|
| http://localhost:8000/rsvp | Form renders with event details from `event_aida_60th.yaml` |
| Submit the form | Redirects to `/thanks` with "received" message |
| Submit again with same email | Redirects to `/thanks` with "updated" message |
| http://localhost:8000/admin | Browser prompts for username/password |
| http://localhost:8000/admin | Submission appears in the table |
| http://localhost:8000/admin/export | Downloads a CSV |

### Test the QR code on your phone

```bash
uv run python -m ai_rsvp.qr http://localhost:8000/rsvp --output test_qr.png
```

Scan `test_qr.png` with your phone — works if your phone is on the same WiFi as your laptop.

---

## Deploy to Fly.io

Complete these steps once in order.

| Step | Command | Status |
|------|---------|--------|
| 1. Install CLI | `brew install flyctl` | ✅ Done |
| 2. Log in | `fly auth login` | ✅ Done |
| 3. Register app | `fly launch --no-deploy` | ✅ Done |
| 4. Create volume | `fly volumes create rsvp_data --size 1` | ✅ Done |
| 5. Set password | `fly secrets set RSVP_ADMIN_PASSWORD='yourpassword'` | ✅ Done |
| 6. Deploy | `fly deploy` | ✅ Done |

App is live at: **https://ai-rsvp-aida-60th.fly.dev**

### Redeploy after changes

```bash
cd implementation/ai_rsvp
fly deploy
```

### Reset the admin password

Always wrap the password in **single quotes** to prevent the shell interpreting special characters:

```bash
fly secrets set RSVP_ADMIN_PASSWORD='yournewpassword' -a ai-rsvp-aida-60th
```

The machine restarts automatically — no redeploy needed.

### Use a local shell variable for the admin password

For CLI commands on **your laptop**, you can store the live admin password in a local shell variable:

```bash
export ENV_FLY_IO_ADMIN='yourpassword'
```

This is only for local convenience. The deployed app still reads the password from the Fly secret `RSVP_ADMIN_PASSWORD`.

If you want to push the local value into Fly, run:

```bash
fly secrets set RSVP_ADMIN_PASSWORD="$ENV_FLY_IO_ADMIN" -a ai-rsvp-aida-60th
```

### View live logs

```bash
fly logs -a ai-rsvp-aida-60th
```

### Check secrets

```bash
fly secrets list -a ai-rsvp-aida-60th
```

---

## Generate the QR code

Run once after deployment:

```bash
cd implementation/ai_rsvp
uv run python -m ai_rsvp.qr https://ai-rsvp-aida-60th.fly.dev/rsvp
# → rsvp_qr.png
```

Print `rsvp_qr.png` on the invitation.

---

## View and export responses

- **Admin dashboard**: https://ai-rsvp-aida-60th.fly.dev/admin
- **Download CSV**: https://ai-rsvp-aida-60th.fly.dev/admin/export  
  (or click "Download CSV" on the admin page)

### Export the CSV from the CLI

Use the existing admin export endpoint with HTTP Basic Auth:

```bash
curl -u "admin:$ENV_FLY_IO_ADMIN" \
  -L 'https://ai-rsvp-aida-60th.fly.dev/admin/export' \
  -o ~/Downloads/rsvp_responses.csv
```

This creates `~/Downloads/rsvp_responses.csv`.

### Check how many responses are stored

```bash
fly ssh console -a ai-rsvp-aida-60th -C \
"python -c 'import sqlite3; conn=sqlite3.connect(\"/data/rsvp.db\"); print(conn.execute(\"SELECT COUNT(*) FROM responses\").fetchone()[0])'"
```

### Clear all responses from the CLI

This deletes all guest responses but leaves the table/schema in place:

```bash
fly ssh console -a ai-rsvp-aida-60th -C \
"python -c 'import sqlite3; conn=sqlite3.connect(\"/data/rsvp.db\"); conn.execute(\"DELETE FROM responses\"); conn.execute(\"DELETE FROM sqlite_sequence WHERE name = \\\"responses\\\"\"); conn.commit(); print(\"responses cleared\")'"
```

---

## Customise the event details

Edit `config/event_aida_60th.yaml`, then redeploy:

```bash
cd implementation/ai_rsvp
fly deploy
```

---

## Troubleshooting

| Problem | Fix |
|---------|-----|
| Admin login loops even with correct credentials | Password contains special characters — reset using single quotes: `fly secrets set RSVP_ADMIN_PASSWORD='newpassword' -a ai-rsvp-aida-60th` |
| Admin page shows 401 | Verify secret is set: `fly secrets list -a ai-rsvp-aida-60th` |
| `fly` commands say "missing app name" | Run from `implementation/ai_rsvp/` or add `-a ai-rsvp-aida-60th` to the command |
| Deploy warning "app not listening on expected address" | Harmless timing issue — check `fly logs` to confirm uvicorn started |
| Form submissions not saving | Check volume is mounted: `fly volumes list -a ai-rsvp-aida-60th` |
| QR code scans to wrong URL | Regenerate: `uv run python -m ai_rsvp.qr <correct-url>` |
| App not starting | Check logs: `fly logs -a ai-rsvp-aida-60th` |
