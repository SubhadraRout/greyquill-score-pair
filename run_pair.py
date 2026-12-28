"""Run score_pair on two records from a customer records CSV.

Usage:
    python run_pair.py R0087 R0126
    python run_pair.py R0087 R0126 path/to/customer-records.csv
"""

from __future__ import annotations

import csv
import sys

from score_pair import PLAN, score_pair


def main() -> int:
    if len(sys.argv) < 3:
        print(__doc__.strip())
        return 1
    first_id, second_id = sys.argv[1], sys.argv[2]
    csv_path = sys.argv[3] if len(sys.argv) > 3 else "customer-records.csv"

    with open(csv_path, newline="", encoding="utf-8-sig") as handle:
        records = {row["record_id"]: row for row in csv.DictReader(handle)}

    missing = [rid for rid in (first_id, second_id) if rid not in records]
    if missing:
        print("Record not found:", ", ".join(missing))
        return 1

    result = score_pair(records[first_id], records[second_id], PLAN)
    print(f"{first_id} vs {second_id}")
    print(f"confidence: {result.confidence}")
    print(f"algorithm:  {result.algorithm}")
    for field, value in result.field_scores.items():
        print(f"  {field}: {value}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
