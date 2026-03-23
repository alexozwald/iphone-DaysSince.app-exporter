# Days Since App Exporter

Export your habit-tracker data from the iOS **Days Since** app out of an iPhone backup — no subscription required.

## How it works

1. **Extract** — decrypt the iPhone backup and pull `data.realm`
2. **Export** (manual) — open `raw/extracted/data.realm` in [Realm Studio](https://studio.realm.io/) and export to `raw/Realm.data.json`
3. **Parse** — convert the Realm JSON to CSV/JSON

> The unified `export-dayssinceapp` CLI skips step 2 entirely by reading the Realm file directly via Node.js.

## Requirements

- Python 3.12+ and [uv](https://docs.astral.sh/uv/)
- Node.js + npm (for the unified CLI only)
- An iPhone backup on this machine

## Installation

```bash
uv sync
npm install realm@12   # only needed for the unified CLI
```

## Usage

### Unified (recommended)

```bash
uv run export-dayssinceapp             # auto-detects backup, prompts for password
uv run export-dayssinceapp -p mypass   # pass password directly
```

Outputs timestamped `YYYYMMDD_HHMMSS.days-since.{csv,json}` to `./out/`.

### Manual pipeline

```bash
# Step 1 — extract data.realm from backup
uv run src/extract.py

# Step 2 — open raw/extracted/data.realm in Realm Studio → export to raw/Realm.data.json

# Step 3 — parse to CSV (or JSON, or both)
uv run src/parse_export.py             # → out/days-since-export.csv
uv run src/parse_export.py -f json    # → out/days-since-export.json
uv run src/parse_export.py -f all     # → both
```

## Backup password

Scripts prompt interactively. Pass `-p` to skip the prompt:

```bash
uv run export-dayssinceapp -p mypass
uv run src/extract.py -p mypass
```
