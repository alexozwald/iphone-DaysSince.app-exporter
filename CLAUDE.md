# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this project does

Extracts habit-tracker data from the "Days Since" iOS app (`npetrova.DaysSince`) out of an encrypted iPhone backup, bypassing the app's paid export feature. The pipeline is:

1. **`src/extract.py`** — Decrypts the iPhone backup and pulls the app's files (including `data.realm`) into `raw/extracted/`
2. **Realm Studio** (manual step) — Open `raw/extracted/data.realm` in the GUI app and export to `raw/Realm.data.json`
3. **`src/parse_export.py`** — Parses the Realm Studio JSON export into a clean CSV at `out/days-since-export.csv`

## Commands

```bash
# Step 1: extract app files from encrypted iPhone backup
uv run src/extract.py                   # writes to raw/extracted/ by default
uv run src/extract.py --output raw/extracted

# Step 3: parse Realm Studio JSON export → CSV
uv run src/parse_export.py              # reads raw/Realm.data.json, writes out/days-since-export.csv
```

## Key constants (hardcoded in src/extract.py)

- `BACKUP_DIR` — path to the iPhone backup on this Mac
- `APP_DOMAIN` — `AppDomain-npetrova.DaysSince` (the backup domain for the app)
- Backup password is read from `.env` as `BACKUP_PASS='...'`

## Realm.data.json format

Realm Studio exports a flat JSON array where every object/string is stored once and referenced by its numeric array index (as a string). The schema map is always at `data[0]`. To resolve a value: if it's a digit string `"N"`, the real value is `data[N]`. `CounterSince.resets` is a list-ref that resolves to a list of direct Reset object refs (not the same refs as the top-level Reset table).

## Layout

```
src/           source scripts
raw/           committed source materials
  extracted/   files pulled from iPhone backup (data.realm lives here)
  Realm.data.json  Realm Studio export (input to parse_export.py)
out/           gitignored generated outputs (.gitkeep keeps dir tracked)
```
