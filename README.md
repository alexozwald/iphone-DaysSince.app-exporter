# Days Since App Exporter

Export your habit-tracker data from the iOS **Days Since** app out of an iPhone backup — no subscription required.

## How it works

One command: decrypt the backup, read `data.realm` directly via Node.js, write CSV/JSON.

## Requirements

- Python 3.12+ and [uv](https://docs.astral.sh/uv/)
- Node.js + npm
- An iPhone backup on this machine

## Installation

```bash
uv sync
npm install realm@12
```

## Usage

```bash
uv run export-dayssinceapp             # auto-detects backup, prompts for password
uv run export-dayssinceapp -p mypass   # pass password directly
uv run export-dayssinceapp -f csv      # CSV only (default); also: json, all
uv run export-dayssinceapp --list-backups
```

Outputs timestamped `YYYYMMDD_HHMMSS.days-since.{csv,json}` to `./out/`.

## Backup password

Scripts prompt interactively. Pass `-p` to skip the prompt:

```bash
uv run export-dayssinceapp -p mypass
```
