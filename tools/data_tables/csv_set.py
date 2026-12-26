#!/usr/bin/env python3
"""
csv_set.py - change named cells in one row of a table CSV, leaving everything else as it is.

    python csv_set.py <csv_file> <key_column> <key_value> <column>=<value> [<column>=<value> ...]

Example (tournament 1, first-place prize of race 1 to 9999):
    python csv_set.py tournaments.csv tournament_id 1 r01_prize_1=9999
"""
import csv
import sys


def main(argv):
    if len(argv) < 5:
        print(__doc__)
        return 2
    path, key_col, key_val = argv[1], argv[2], argv[3]
    edits = []
    for item in argv[4:]:
        if "=" not in item:
            raise SystemExit("not a column=value pair: %s" % item)
        col, val = item.split("=", 1)
        edits.append((col, val))
    with open(path, newline="", encoding="utf-8-sig") as fh:
        rows = list(csv.reader(fh))
    head = rows[0]
    for name in [key_col] + [c for c, _ in edits]:
        if name not in head:
            raise SystemExit("no column named '%s' in %s" % (name, path))
    kc = head.index(key_col)
    hits = [r for r in rows[1:] if r[kc] == key_val]
    if len(hits) != 1:
        raise SystemExit("%d rows have %s = %s (need exactly 1)" % (len(hits), key_col, key_val))
    row = hits[0]
    for col, val in edits:
        i = head.index(col)
        print("%s: %s -> %s" % (col, row[i], val))
        row[i] = val
    with open(path, "w", newline="", encoding="utf-8-sig") as fh:
        csv.writer(fh).writerows(rows)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
