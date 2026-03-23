# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this project does

Extracts habit-tracker data from the "Days Since" iOS app (`npetrova.DaysSince`) out of an iPhone backup, bypassing the app's paid export feature.

The sole CLI is `export-dayssinceapp` (`src/days_since.py`). It:
1. Finds and decrypts the iPhone backup
2. Extracts `data.realm` from the app's backup domain
3. Reads the Realm file directly via Node.js (`src/export.js` using `realm@12`)
4. Writes timestamped `YYYYMMDD_HHMMSS.days-since.{csv,json}` to `./out/`

`src/extract.py` is a separate diagnostic utility — it dumps *all* files from the app's backup domain to `raw/extracted/`. Useful for exploration but not part of the main pipeline.

## Commands

```bash
# Main export
uv run export-dayssinceapp                    # auto-detects backup, prompts for password
uv run export-dayssinceapp -p mypass          # pass password directly
uv run export-dayssinceapp -f csv             # CSV only (default); also: json, all
uv run export-dayssinceapp --list-backups     # show available backups

# Diagnostic: dump all app files from backup
uv run src/extract.py                         # writes to raw/extracted/
```

## Layout

```
src/
  days_since.py   unified CLI entry point (export-dayssinceapp)
  export.js       Node.js Realm reader, called by days_since.py
  backup_utils.py shared backup helpers
  extract.py      diagnostic: dumps all app backup files to raw/extracted/
raw/
  extracted/      files pulled from iPhone backup
out/              gitignored generated outputs (.gitkeep keeps dir tracked)
```
