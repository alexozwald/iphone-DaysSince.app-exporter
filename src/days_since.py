#!/usr/bin/env python3
"""Unified Days Since extractor: iPhone backup → timestamped CSV + JSON."""

import argparse
import getpass
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from backup_utils import (  # noqa: E402
    extract_file,
    find_backups,
    get_backup_info,
    is_encrypted,
    open_manifest_db,
    select_backup,
)

APP_DOMAIN = "AppDomainGroup-group.npetrova.dayssince"
REALM_REL_PATH = "data.realm"


def main():
    parser = argparse.ArgumentParser(
        description="Extract Days Since app data from an iPhone backup.",
        epilog="Outputs YYYYMMDD_HHMMSS.days-since.{csv,json} to --output-dir.",
    )
    parser.add_argument(
        "--backup-dir",
        metavar="PATH",
        help="Path to backup directory (auto-detected if omitted)",
    )
    parser.add_argument(
        "--password",
        "-p",
        metavar="PASS",
        help="Backup password (interactive prompt if omitted)",
    )
    parser.add_argument(
        "--output-dir",
        "-o",
        metavar="PATH",
        default="./out",
        help="Output directory (default: ./out)",
    )
    parser.add_argument(
        "--list-backups",
        action="store_true",
        help="List available backups and exit",
    )
    parser.add_argument(
        "-f",
        "--format",
        choices=["csv", "json", "all"],
        default="csv",
        help="Output format (default: csv); 'all' writes both",
    )
    parser.add_argument(
        "--debug-schema",
        action="store_true",
        help="Dump full realm schema + a sample CounterSince object to stderr",
    )
    args = parser.parse_args()

    backups = find_backups(args.backup_dir)

    if args.list_backups:
        print(f"Found {len(backups)} backup(s):")
        for bp in backups:
            info = get_backup_info(bp)
            print(f"  {info['device_name']} ({info['product_type']})  —  {info['last_backup']}")
            print(f"    {bp}")
        return

    backup_path = select_backup(backups)
    info = get_backup_info(backup_path)
    print(f"\nUsing backup: {info['device_name']} ({info['product_type']})")
    print(f"  Last backup: {info['last_backup']}")

    encrypted = is_encrypted(backup_path)
    if encrypted:
        print("  Backup is ENCRYPTED")
        if not args.password:
            args.password = getpass.getpass("  Enter backup password: ")

    manifest_conn, tmp_dir, enc_backup = open_manifest_db(backup_path, args.password)
    tmp_realm = None

    try:
        cur = manifest_conn.cursor()
        cur.execute(
            "SELECT fileID FROM Files WHERE domain = ? AND relativePath = ? AND flags = 1",
            (APP_DOMAIN, REALM_REL_PATH),
        )
        row = cur.fetchone()
        if not row:
            print(
                f"Error: {REALM_REL_PATH!r} not found in domain {APP_DOMAIN!r}",
                file=sys.stderr,
            )
            sys.exit(1)
        file_id = row[0]

        with tempfile.NamedTemporaryFile(suffix=".realm", delete=False) as f:
            tmp_realm = Path(f.name)

        success = extract_file(
            backup_path,
            file_id,
            tmp_realm,
            enc_backup,
            relative_path=REALM_REL_PATH,
        )
        if not success:
            print("Error: failed to extract data.realm", file=sys.stderr)
            sys.exit(1)

        print(f"  Extracted data.realm ({tmp_realm.stat().st_size:,} bytes)")

        export_js = Path(__file__).parent / "export.js"
        if not export_js.exists():
            print(f"Error: {export_js} not found", file=sys.stderr)
            sys.exit(1)

        node_modules = Path(__file__).parent.parent / "node_modules"
        if not node_modules.exists():
            print(
                "Error: node_modules not found — run 'npm install realm@12' first", file=sys.stderr
            )
            sys.exit(1)

        output_dir = Path(args.output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        print("  Parsing realm file...", flush=True)
        node_args = [
            "node",
            str(export_js),
            str(tmp_realm),
            "--output-dir",
            str(output_dir),
            "--format",
            args.format,
            "--device-name",
            info["device_name"],
            "--product-type",
            info["product_type"],
        ]
        if args.debug_schema:
            node_args.append("--debug-schema")
        # stderr flows to terminal so progress/errors from node are visible
        result = subprocess.run(
            node_args,
            stdout=subprocess.PIPE,
            text=True,
        )
        if result.returncode != 0:
            print("Error: export.js failed", file=sys.stderr)
            sys.exit(1)

        out = json.loads(result.stdout)
        print(f"\nExported {out['rows']} resets across {out['counters']} counters")
        if out.get("csvPath"):
            print(f"  CSV:  {out['csvPath']}")
        if out.get("jsonPath"):
            print(f"  JSON: {out['jsonPath']}")

    finally:
        if tmp_realm is not None:
            tmp_realm.unlink(missing_ok=True)
        manifest_conn.close()
        if tmp_dir:
            shutil.rmtree(tmp_dir, ignore_errors=True)


if __name__ == "__main__":
    main()
