"""Parse Realm Studio JSON export → CSV/JSON matching the Days Since export format."""

import argparse
import csv
import json
from collections import Counter
from pathlib import Path

INPUT = Path("raw/Realm.data.json")
_BASE_OUTPUT = Path("out/days-since-export")


def _write_csv(rows, path):
    fieldnames = [
        "counterId",
        "counterName",
        "counterColor",
        "counterOrder",
        "counterUnit",
        "resetDate",
        "resetNote",
    ]
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def _write_json(rows, path):
    with path.open("w", encoding="utf-8") as f:
        json.dump(rows, f, indent=2, ensure_ascii=False)


def main():
    parser = argparse.ArgumentParser(description="Parse Realm Studio JSON export.")
    parser.add_argument(
        "-f",
        "--format",
        choices=["csv", "json", "all"],
        default="csv",
        help="Output format (default: csv); 'all' writes both",
    )
    args = parser.parse_args()

    data = json.loads(INPUT.read_text())

    # Flat array — every element is reachable by its index (referenced as strings)
    def get(ref):
        """Dereference a string index into the flat array."""
        if isinstance(ref, str) and ref.isdigit():
            return data[int(ref)]
        return ref

    schema = data[0]  # {'CounterBase': '1', 'CounterSince': '2', ..., 'Reset': '6', ...}

    # ── Extract CounterSince rows ──────────────────────────────────────────────
    counter_table = data[int(schema["CounterSince"])]  # list of string refs

    rows = []
    for counter_ref in counter_table:
        c = data[int(counter_ref)]

        counter_id = get(c.get("id"))
        counter_name = get(c.get("name"))
        counter_color = get(c.get("color"))
        counter_order = c.get("order")  # already an int in the JSON
        counter_unit = get(c.get("unit"))

        # resets is a list-ref → resolve to list of reset refs
        resets_list_ref = c.get("resets")
        if isinstance(resets_list_ref, str) and resets_list_ref.isdigit():
            reset_refs = data[int(resets_list_ref)]  # list of string refs
        elif isinstance(resets_list_ref, list):
            reset_refs = resets_list_ref
        else:
            reset_refs = []

        for reset_ref in reset_refs:
            # Counter's resets list points directly to Reset objects (different refs
            # from the top-level Reset table list, which wraps them differently)
            raw = data[int(reset_ref)] if isinstance(reset_ref, str) and reset_ref.isdigit() else {}
            rows.append(
                {
                    "counterId": counter_id or "",
                    "counterName": counter_name or "",
                    "counterColor": counter_color or "",
                    "counterOrder": counter_order if counter_order is not None else "",
                    "counterUnit": counter_unit or "",
                    "resetDate": get(raw.get("date")) or "",
                    "resetNote": get(raw.get("note")) or "",
                }
            )

    # Sort by counterOrder then resetDate
    rows.sort(
        key=lambda r: (
            r["counterOrder"] if isinstance(r["counterOrder"], int) else 999,
            r["resetDate"],
        )
    )

    # ── Write output ──────────────────────────────────────────────────────────
    outputs = []
    if args.format in ("csv", "all"):
        p = _BASE_OUTPUT.with_suffix(".csv")
        _write_csv(rows, p)
        outputs.append(p)
    if args.format in ("json", "all"):
        p = _BASE_OUTPUT.with_suffix(".json")
        _write_json(rows, p)
        outputs.append(p)

    for p in outputs:
        print(f"Wrote {len(rows)} records to {p}")

    # ── Summary ───────────────────────────────────────────────────────────────
    counts = Counter(r["counterName"] for r in rows)
    print("\nResets per counter:")
    for name, n in sorted(counts.items(), key=lambda x: -x[1]):
        print(f"  {n:3d}  {name}")


if __name__ == "__main__":
    main()
