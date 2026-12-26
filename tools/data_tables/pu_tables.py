#!/usr/bin/env python3
"""
pu_tables.py - read, edit and rebuild the Porsche Unleashed (NFS5) data tables.

Tables handled (record sizes taken from the game's own loader code):
    nfs5.car  1648 bytes/record   cars
    nfs5.trk  1192 bytes/record   tracks (and their best-time entries)
    nfs5.trn  3392 bytes/record   tournaments (career events; only part decoded)
    nfs5.per    44 bytes/record   driver personalities
    nfs5.fac   240 bytes/record   Factory Driver missions   (raw only)
    nfs5.prt   360 bytes/record   car parts                 (raw only)

Commands
    python pu_tables.py verify  <DataFolder>
    python pu_tables.py export  <DataFolder> <CsvFolder>
    python pu_tables.py apply   <DataFolder> <CsvFolder> <OutFolder>
    python pu_tables.py dump    <DataFolder> <table> <record>
    python pu_tables.py poke    <DataFolder> <table> <record> <offset> <type> <value> <OutFolder>

<DataFolder> is a COPY of FEData\\Data (never point it at your only copy).
Only standard-library Python 3 is needed.

CSV editing rules (cars.csv, tracks.csv, tournaments.csv, personalities.csv)
  * Each row is one record, in the order of the rows.
  * "index"     = take the original record with that number, then apply the edits in the row.
  * "clone_of"  = (leave index empty) start from a copy of that original record. Use this to add new records.
  * Delete a row to drop that record. Reorder rows to reorder records.
  * Only cells whose value differs from the original are written, so unedited data stays byte-identical.
  * Text is Latin-1 and must fit its field (width-1 characters).
"""
import csv
import os
import struct
import sys

TABLES = {
    "car": ("nfs5.car", 0x670),
    "trk": ("nfs5.trk", 0x4A8),
    "trn": ("nfs5.trn", 0xD40),
    "per": ("nfs5.per", 0x2C),
    "fac": ("nfs5.fac", 0xF0),
    "prt": ("nfs5.prt", 0x168),
}

# ---- field layouts: (column, kind, offset, size) -----------------------------------
# kinds: str (zero padded text), u8 u16 u32 f32, u16list (zero terminated, size = max entries)
CAR_FIELDS = (
    [("id", "u16", 0, 0),
     ("name", "str", 2, 50),
     ("short_name", "str", 52, 25),
     ("car_key", "str", 77, 50),
     ("model_file", "str", 127, 50),      # CarModel\<name>.crp
     ("sim_file", "str", 177, 50),        # Simulation\CarData\<name>.sim
     ("text_227", "str", 227, 50),        # purpose not known yet
     ("ai_file", "str", 277, 50),         # Simulation\AICarData\<name>.ais
     ("logo", "str", 327, 50),
     ("sound_set", "str", 377, 50),
     ("class_id", "u32", 428, 0),         # purpose not known yet
     ("era_id", "u32", 432, 0),           # matches the era ids used by tournaments (521..)
     ("body_type", "str", 436, 14),
     ("engine_text", "str", 450, 50),
     ("year", "u32", 504, 0),
     ("year_until", "u16", 514, 0),   # last game year in which the dealer sells it new (dealer: year <= game year <= year_until)
     ("price", "u32", 520, 0)]
)

TRK_FIELDS = [("track_id", "u32", 0, 0),
              ("name_string_id", "u32", 4, 0),
              ("crp_name", "str", 8, 20),
              ("text_28", "str", 28, 20),
              ("art_name", "str", 48, 20),
              ("sp_name", "str", 68, 20),
              ("spsm_name", "str", 88, 24)]
for k in range(8):
    base = 0x1B0 + k * 0x4C
    TRK_FIELDS += [("best%d_driver" % (k + 1), "str", base, 20),
                   ("best%d_car" % (k + 1), "str", base + 20, 32),
                   ("best%d_time_cs" % (k + 1), "u32", base + 0x48, 0)]

TRN_FIELDS = [("tournament_id", "u32", 0, 0),
              ("era_id", "u32", 4, 0),
              ("era_year", "u16", 8, 0),
              ("text_id_1", "u32", 32, 0),
              ("text_id_2", "u32", 36, 0),
              ("text_id_3", "u32", 40, 0),
              ("text_id_4", "u32", 44, 0),
              ("eligible_cars", "u16list", 48, 84)]   # car ids; room up to offset 216; count is kept at offset 218
# championship prize money by finishing position (positions 1..8)
for k in range(8):
    TRN_FIELDS.append(("champ_prize_%d" % (k + 1), "u32", 236 + 4 * k, 0))
# the 7 opponents: 88-byte blocks starting at 280. Layout of a block (confirmed by comparing two save files,
# where the game keeps a byte-for-byte copy of the block):
#   +0  u16 driver (the "number" of a record in nfs5.per)      +2  u16 car id (nfs5.car)
#   +4  u16 number of parts                                      +6  u16 part ids (nfs5.prt), zero terminated, room for 20
#   +53 u8 R, +54 u8 G, +55 u8 B   car paint colour (the other bytes of the tail are not decoded)
for k in range(7):
    b0 = 280 + 88 * k
    TRN_FIELDS.append(("opp%d_driver" % (k + 1), "u16", b0, 0))
    TRN_FIELDS.append(("opp%d_car" % (k + 1), "u16", b0 + 2, 0))
    TRN_FIELDS.append(("opp%d_parts" % (k + 1), "u16list", b0 + 6, 20))
    TRN_FIELDS.append(("opp%d_color_r" % (k + 1), "u8", b0 + 53, 0))
    TRN_FIELDS.append(("opp%d_color_g" % (k + 1), "u8", b0 + 54, 0))
    TRN_FIELDS.append(("opp%d_color_b" % (k + 1), "u8", b0 + 55, 0))
# races: count at 924, then 164-byte entries from 928. The game's own limit is 10 (see warning in apply)
TRN_FIELDS.append(("num_races", "u16", 924, 0))
for r in range(15):
    b = 928 + 164 * r
    tag = "r%02d_" % (r + 1)
    TRN_FIELDS.append((tag + "track_id", "u16", b, 0))
    TRN_FIELDS.append((tag + "laps", "u16", b + 2, 0))       # circuits only (Monte Carlo); 0 = the track's own length
    TRN_FIELDS.append((tag + "reverse", "u16", b + 4, 0))    # 1 = run the track backwards
    for k in range(8):
        TRN_FIELDS.append((tag + "prize_%d" % (k + 1), "u32", b + 8 + 4 * k, 0))
    TRN_FIELDS.append((tag + "safety_bonus", "u32", b + 40, 0))
    TRN_FIELDS.append((tag + "difficulty", "f32", b + 44, 0))

PER_FIELDS = [("number", "u32", 0, 0),
              ("tag", "str", 4, 8)]
for i in range(8):
    PER_FIELDS.append(("float_%d" % (i + 1), "f32", 12 + 4 * i, 0))

# parts shop table (360-byte records). Only what was recognised is listed; unlisted bytes stay untouched.
PRT_FIELDS = [("part_id", "u32", 0, 0),            # the number tournaments and saves use
              ("sort_code", "u32", 4, 0),          # 5000.. groups parts by kind (likely)
              ("car_family", "str", 8, 28),        # e.g. 356, 911, 550A
              ("category_code", "u32", 36, 0),     # 65536 x kind, e.g. 262144 = Springs (likely)
              ("name", "str", 40, 28),             # e.g. Springs, Engine (Standard)
              ("year", "u16", 70, 0),              # e.g. 1950 (likely the model year it fits)
              ("value_92", "u32", 92, 0),          # probably the price: unconfirmed
              ("float_96", "f32", 96, 0),          # 100 or 88 ... effect or quality: unconfirmed
              ("float_192", "f32", 192, 0),
              ("float_196", "f32", 196, 0)]

CSV_TABLES = {"cars": ("car", CAR_FIELDS), "tracks": ("trk", TRK_FIELDS),
              "tournaments": ("trn", TRN_FIELDS), "personalities": ("per", PER_FIELDS),
              "parts": ("prt", PRT_FIELDS)}


# ---- low level helpers -----------------------------------------------------------------
def read_table(folder, key):
    fname, size = TABLES[key]
    data = open(os.path.join(folder, fname), "rb").read()
    if len(data) % size:
        raise SystemExit("%s: size %d is not a multiple of %d" % (fname, len(data), size))
    return [bytearray(data[i:i + size]) for i in range(0, len(data), size)]


def write_table(folder, key, records):
    fname, _ = TABLES[key]
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, fname), "wb") as fh:
        for r in records:
            fh.write(bytes(r))


def get(rec, kind, off, size):
    if kind == "str":
        return bytes(rec[off:off + size]).split(b"\0")[0].decode("latin-1")
    if kind == "u8":
        return str(rec[off])
    if kind == "u16":
        return str(struct.unpack_from("<H", rec, off)[0])
    if kind == "u32":
        return str(struct.unpack_from("<I", rec, off)[0])
    if kind == "f32":
        return "%.6g" % struct.unpack_from("<f", rec, off)[0]
    if kind == "u16list":
        out = []
        for i in range(size):
            v = struct.unpack_from("<H", rec, off + 2 * i)[0]
            if v == 0:
                break
            out.append(str(v))
        return " ".join(out)
    raise ValueError(kind)


def put(rec, kind, off, size, text, col):
    if kind == "str":
        raw = text.encode("latin-1", errors="strict")
        if len(raw) > size - 1:
            raise SystemExit("column %s: '%s' is %d characters, the field holds %d" % (col, text, len(raw), size - 1))
        rec[off:off + size] = raw + b"\0" * (size - len(raw))
    elif kind == "u8":
        rec[off] = int(text)
    elif kind == "u16":
        struct.pack_into("<H", rec, off, int(text))
    elif kind == "u32":
        struct.pack_into("<I", rec, off, int(text))
    elif kind == "f32":
        struct.pack_into("<f", rec, off, float(text))
    elif kind == "u16list":
        vals = [int(x) for x in text.split()]
        if len(vals) > size:
            raise SystemExit("column %s: %d entries, room for %d" % (col, len(vals), size))
        rec[off:off + 2 * size] = b"".join(struct.pack("<H", v) for v in vals) + b"\0\0" * (size - len(vals))
    else:
        raise ValueError(kind)


# ---- commands ----------------------------------------------------------------------------
def cmd_export(data_folder, csv_folder):
    os.makedirs(csv_folder, exist_ok=True)
    for name, (key, fields) in CSV_TABLES.items():
        recs = read_table(data_folder, key)
        path = os.path.join(csv_folder, name + ".csv")
        with open(path, "w", newline="", encoding="utf-8-sig") as fh:
            w = csv.writer(fh)
            w.writerow(["index", "clone_of"] + [f[0] for f in fields])
            for i, r in enumerate(recs):
                w.writerow([i, ""] + [get(r, k, o, s) for _, k, o, s in fields])
        print("wrote %s (%d rows)" % (path, len(recs)))


def check_tournament(rec, line_no):
    n = struct.unpack_from("<H", rec, 924)[0]
    if n > 15:
        raise SystemExit("tournaments.csv line %d: num_races is %d, the record only has room for 15" % (line_no, n))
    if n > 10:
        print("WARNING line %d: num_races %d. The game's own loader caps a tournament at 10 races, so races above 10 "
              "will not appear until the exe is patched." % (line_no, n))
    for r in range(n):
        d = struct.unpack_from("<f", rec, 928 + 164 * r + 44)[0]
        if not 0.0 <= d <= 1.0:
            print("WARNING line %d: race %d difficulty %g is outside 0..1" % (line_no, r + 1, d))


def cmd_apply(data_folder, csv_folder, out_folder):
    for name, (key, fields) in CSV_TABLES.items():
        path = os.path.join(csv_folder, name + ".csv")
        if not os.path.exists(path):
            print("skipping %s (no CSV)" % name)
            continue
        originals = read_table(data_folder, key)
        out = []
        changed = 0
        with open(path, newline="", encoding="utf-8-sig") as fh:
            for line_no, row in enumerate(csv.DictReader(fh), start=2):
                if row.get("index", "").strip() != "":
                    src = int(row["index"])
                elif row.get("clone_of", "").strip() != "":
                    src = int(row["clone_of"])
                else:
                    raise SystemExit("%s line %d: fill in 'index' or 'clone_of'" % (path, line_no))
                if not 0 <= src < len(originals):
                    raise SystemExit("%s line %d: record %d does not exist" % (path, line_no, src))
                rec = bytearray(originals[src])
                for col, kind, off, size in fields:
                    cell = row.get(col)
                    if cell is None:
                        continue
                    if cell != get(rec, kind, off, size):
                        put(rec, kind, off, size, cell, col)
                        changed += 1
                        if key == "trn" and col.startswith("opp") and col.endswith("_parts"):
                            k = int(col[3]) - 1
                            struct.pack_into("<H", rec, 280 + 88 * k + 4, len(cell.split()))
                        if key == "trn" and col == "eligible_cars":
                            # the game loops over this count (offset 218), so keep it in sync
                            struct.pack_into("<H", rec, 218, len(cell.split()))
                if key == "trn":
                    check_tournament(rec, line_no)
                out.append(rec)
        write_table(out_folder, key, out)
        print("%s: %d records written, %d cells changed" % (TABLES[key][0], len(out), changed))
    # tables without CSV support are copied unchanged
    for key in ("fac", "prt"):
        if key == "prt" and os.path.exists(os.path.join(csv_folder, "parts.csv")):
            continue
        write_table(out_folder, key, read_table(data_folder, key))
        print("%s: copied unchanged" % TABLES[key][0])


def cmd_verify(data_folder):
    import tempfile
    ok = True
    with tempfile.TemporaryDirectory() as tmp:
        csv_dir, out_dir = os.path.join(tmp, "csv"), os.path.join(tmp, "out")
        cmd_export(data_folder, csv_dir)
        cmd_apply(data_folder, csv_dir, out_dir)
        for key, (fname, size) in TABLES.items():
            a = open(os.path.join(data_folder, fname), "rb").read()
            b = open(os.path.join(out_dir, fname), "rb").read()
            same = a == b
            ok &= same
            print("%-10s %7d records:%4d  round-trip %s" % (fname, len(a), len(a) // size, "IDENTICAL" if same else "DIFFERENT"))
    print("ALL OK" if ok else "PROBLEM: round trip failed")
    return 0 if ok else 1


def cmd_dump(data_folder, table, record):
    recs = read_table(data_folder, table)
    r = recs[int(record)]
    print("%s record %s of %d (%d bytes)" % (TABLES[table][0], record, len(recs), len(r)))
    for off in range(0, len(r), 16):
        chunk = r[off:off + 16]
        hexs = " ".join("%02x" % b for b in chunk)
        txt = "".join(chr(b) if 32 <= b < 127 else "." for b in chunk)
        print("%5d  %-47s  %s" % (off, hexs, txt))


def cmd_poke(data_folder, table, record, offset, kind, value, out_folder):
    recs = read_table(data_folder, table)
    r = recs[int(record)]
    off = int(offset, 0)
    before = get(r, kind, off, 0 if kind != "str" else len(value) + 1)
    put(r, kind, off, len(value) + 1 if kind == "str" else 0, value, "poke")
    write_table(out_folder, table, recs)
    for key in TABLES:
        if key != table:
            write_table(out_folder, key, read_table(data_folder, key))
    print("%s record %s offset %d: %s -> %s" % (TABLES[table][0], record, off, before, value))


def main(argv):
    if len(argv) < 3:
        print(__doc__)
        return 2
    cmd = argv[1]
    if cmd == "verify":
        return cmd_verify(argv[2])
    if cmd == "export" and len(argv) == 4:
        return cmd_export(argv[2], argv[3]) or 0
    if cmd == "apply" and len(argv) == 5:
        return cmd_apply(argv[2], argv[3], argv[4]) or 0
    if cmd == "dump" and len(argv) == 5:
        return cmd_dump(argv[2], argv[3], argv[4]) or 0
    if cmd == "poke" and len(argv) == 9:
        return cmd_poke(*argv[2:]) or 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))