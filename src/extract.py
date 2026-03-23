import argparse
import getpass
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from iphone_backup_decrypt import EncryptedBackup

from backup_utils import find_backups, select_backup  # noqa: E402

APP_DOMAIN = "AppDomain-npetrova.DaysSince"


def dump_sqlite(path: Path) -> None:
    try:
        conn = sqlite3.connect(path)
        tables = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
        ).fetchall()
        if not tables:
            print("    (no tables)")
            return
        for (table,) in tables:
            count = conn.execute(f"SELECT COUNT(*) FROM [{table}]").fetchone()[0]
            cols = [row[1] for row in conn.execute(f"PRAGMA table_info([{table}])").fetchall()]
            print(f"    table {table!r}: {count} rows, columns: {', '.join(cols)}")
        conn.close()
    except Exception as e:
        print(f"    (could not read SQLite: {e})")


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract Days Since app data from iPhone backup")
    parser.add_argument(
        "--backup-dir", metavar="PATH", help="Path to backup directory (auto-detected if omitted)"
    )
    parser.add_argument(
        "--password", "-p", metavar="PASS", help="Backup password (interactive prompt if omitted)"
    )
    parser.add_argument(
        "--output", default="raw/extracted", help="Output directory (default: ./raw/extracted)"
    )
    args = parser.parse_args()

    backups = find_backups(args.backup_dir)
    backup_path = select_backup(backups)
    password = args.password or getpass.getpass("Enter backup password: ")

    output_dir = Path(args.output)
    output_dir.mkdir(exist_ok=True)

    print("Decrypting backup manifest...")
    backup = EncryptedBackup(backup_directory=str(backup_path), passphrase=password)

    with backup.manifest_db_cursor() as cur:
        cur.execute(
            "SELECT fileID, relativePath FROM Files WHERE domain = ? AND flags = 1",
            (APP_DOMAIN,),
        )
        rows = cur.fetchall()

    print(f"Found {len(rows)} file(s) in {APP_DOMAIN}\n")

    for file_id, rel_path in rows:
        dest = output_dir / rel_path
        dest.parent.mkdir(parents=True, exist_ok=True)
        backup.extract_file(relative_path=rel_path, output_filename=str(dest))
        size = dest.stat().st_size if dest.exists() else 0
        print(f"  [{size:>10,} B]  {rel_path}")
        if dest.suffix in (".sqlite", ".db", "") and size > 0:
            # check sqlite magic bytes
            try:
                magic = dest.read_bytes()[:16]
                if magic.startswith(b"SQLite format 3"):
                    print("    -> SQLite database detected")
                    dump_sqlite(dest)
            except Exception:
                pass

    print(f"\nExtracted to: {output_dir.resolve()}")


if __name__ == "__main__":
    main()
