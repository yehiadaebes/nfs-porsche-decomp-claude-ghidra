#!/usr/bin/env python3
"""
make_race_test.py - builds a test CSV set where tournament 1 (the 356 Challenge) has 12 races.

    python make_race_test.py <csv_in_folder> <csv_out_folder>

Copies every CSV from <csv_in_folder> to <csv_out_folder>, then in tournaments.csv sets
tournament_id 1 to 12 races: races 3..12 copy race 2's prizes, bonus and difficulty, and
use the tracks listed below. Nothing else is changed.
"""
import csv
import os
import shutil
import sys

TRACKS = [9, 10, 11, 12, 13, 16, 18, 25, 26, 29]   # tracks for races 3..12
N = 12


def main(a, b):
    os.makedirs(b, exist_ok=True)
    for f in os.listdir(a):
        if f.lower().endswith(".csv"):
            shutil.copy(os.path.join(a, f), os.path.join(b, f))
    path = os.path.join(b, "tournaments.csv")
    with open(path, newline="", encoding="utf-8-sig") as fh:
        rows = list(csv.reader(fh))
    head = rows[0]
    col = {name: i for i, name in enumerate(head)}
    row = next(r for r in rows[1:] if r[col["tournament_id"]] == "1")
    row[col["num_races"]] = str(N)
    for race in range(3, N + 1):
        t = "r%02d_" % race
        s = "r02_"
        row[col[t + "track_id"]] = str(TRACKS[race - 3])
        for k in range(1, 9):
            row[col[t + "prize_%d" % k]] = row[col[s + "prize_%d" % k]]
        row[col[t + "safety_bonus"]] = row[col[s + "safety_bonus"]]
        row[col[t + "difficulty"]] = row[col[s + "difficulty"]]
    with open(path, "w", newline="", encoding="utf-8-sig") as fh:
        csv.writer(fh).writerows(rows)
    print("tournament 1 now has %d races; wrote %s" % (N, path))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(2)
    main(sys.argv[1], sys.argv[2])
