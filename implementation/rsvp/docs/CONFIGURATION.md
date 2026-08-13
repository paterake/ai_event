# Configuration: ai_rsvp

All configuration lives in `config/event.yaml`. No values are hardcoded in source.

## Config path

Default: `config/event.yaml` (relative to working directory).  
Override: set `RSVP_CONFIG=/path/to/other.yaml` environment variable.

---

## Keys

### `event`

| Key | Type | Description |
|-----|------|-------------|
| `name` | string | Event name, shown in the page heading and browser tab |
| `host` | string | Name of the birthday person, used in the thank-you page |
| `date` | string | Event date, shown on the form. Set to `"TBC"` to hide. |
| `time` | string | Event time. Set to `"TBC"` to hide. |
| `location` | string | Venue. Set to `"TBC"` to hide. |
| `tagline` | string | Subtitle shown under the event name on the form |

### `form`

| Key | Type | Description |
|-----|------|-------------|
| `title` | string | Form section heading |
| `submit_label` | string | Text on the submit button |
| `fields` | list | Ordered list of form field definitions (see below) |

#### Field definition

| Key | Type | Description |
|-----|------|-------------|
| `key` | string | Internal identifier (used as the HTML `name` attribute and DB key) |
| `label` | string | Label shown above the input |
| `type` | string | One of: `text`, `email`, `number`, `select`, `textarea` |
| `required` | bool | Whether the field is required before submission |
| `options` | list | (select only) List of option strings |

### `admin`

| Key | Type | Description |
|-----|------|-------------|
| `username` | string | HTTP Basic Auth username for `/admin` |
| `password` | string | Password default. **Override with `RSVP_ADMIN_PASSWORD` env var in production.** |

### `storage`

| Key | Type | Description |
|-----|------|-------------|
| `db_path` | string | Path to the SQLite file. Default: `./rsvp.db`. On Render with a disk, use `/data/rsvp.db`. |
