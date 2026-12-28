"""Convert a native Power BI DAX Query View tab-separated clipboard export."""
import argparse
import csv
from pathlib import Path

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    with args.source.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.reader(f, delimiter="\t"))
    expected = ["Scope", "Key"] + [f"M{i:03d}" for i in range(1, 50)]
    if not rows or [v.strip("[]") for v in rows[0]] != expected:
        raise ValueError("Unexpected export header")
    if len(rows) != 208 or any(len(row) != len(expected) for row in rows):
        raise ValueError("Unexpected export shape")
    rows[0] = expected
    with args.destination.open("w", encoding="utf-8", newline="") as f:
        csv.writer(f, lineterminator="\n").writerows(rows)

if __name__ == "__main__":
    main()
