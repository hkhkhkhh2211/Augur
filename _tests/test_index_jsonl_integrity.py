# -*- coding: utf-8 -*-
"""Guard the canonical forecast index against malformed JSONL rows."""
import json
import pathlib
import sys

INDEX = pathlib.Path(__file__).resolve().parents[1] / "ledger" / "应验索引.jsonl"

def main():
    lines = [line for line in INDEX.read_text(encoding="utf-8").splitlines() if line.strip()]
    errors = []
    rows = []
    for line_no, line in enumerate(lines, 1):
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError as exc:
            errors.append((line_no, exc.msg, exc.pos))
    checks = {
        "expected_35_rows": len(lines) == 35,
        "all_rows_parse": len(rows) == len(lines),
        "unique_ids": len({row.get("id") for row in rows}) == len(rows),
    }
    by_id = {row.get("id"): row for row in rows}
    checks["P1_keeps_partial"] = by_id.get("P1", {}).get("outcome") == "partial(2对/1错)"
    checks["S1_pending_until_source_recovered"] = by_id.get("S1", {}).get("outcome") == "pending"
    checks["S2_pending_until_source_recovered"] = by_id.get("S2", {}).get("outcome") == "pending"
    for label, passed in checks.items():
        print(("PASS" if passed else "FAIL"), label)
    print("parse_errors", errors)
    print(f"RESULT={sum(checks.values())}/{len(checks)}")
    return 0 if all(checks.values()) else 1

if __name__ == "__main__":
    sys.exit(main())
