# Porsche Unleashed data tables: what is decoded (v1)

Tool: `pu_tables.py` (Python 3, no extra packages). Round trip tested: exporting all tables to CSV and rebuilding them gives files **byte-identical** to the originals.
Confidence labels: **confirmed** = checked against the game's own loader code or against files in your install; **likely** = fits the data, not yet tested in the game; **unknown**.

## 1. Tables and record sizes (all confirmed from the exe's loader functions)

| File (in `FEData\Data`) | Record size | Records | Loader in exe | Editable in CSV |
|---|---|---|---|---|
| `nfs5.car` | 1,648 (0x670) | 109 cars | `004f3a40` | yes (`cars.csv`) |
| `nfs5.trk` | 1,192 (0x4a8) | 15 tracks | `004fae20`, `004fb750` | yes (`tracks.csv`) |
| `nfs5.trn` | 3,392 (0xd40) | 35 tournaments | `00502ff0`, `005029f0` | partly (`tournaments.csv`) |
| `nfs5.per` | 44 (0x2c) | 35 personalities | `004e2f30` | yes (`personalities.csv`) |
| `nfs5.fac` | 240 (0xf0) | 34 Factory Driver missions | `0051aba0` | no, raw only (`dump`, `poke`) |
| `nfs5.prt` | 360 (0x168) | 683 parts | `0049c3a0` | no, raw only |
| `nfs5.loc` | not a record table | 352 bytes of floats | not examined | no |

The game takes the record count from the file size. Adding a record is therefore done by appending one. Whether other code limits the count has not been tested.

## 2. Cars (`nfs5.car`)

| Column | Meaning | Confidence |
|---|---|---|
| `id` | car ID (76 to 223), the number tournaments use | confirmed |
| `name`, `short_name` | display names | likely |
| `model_file` | file name of the 3D model: `GameData\CarModel\<name>.crp` (exists for all 109 cars) | confirmed |
| `sim_file` | physics file: `GameData\Simulation\CarData\<name>.sim` (92 of 93 non-blank entries exist) | confirmed |
| `ai_file` | AI data: `GameData\Simulation\AICarData\<name>.ais` (all 93 exist) | confirmed |
| `sound_set` | engine sound set, such as `sd1b`, `sd7a` | likely |
| `logo`, `car_key`, `text_227`, `body_type`, `engine_text` | names and descriptive strings | likely or unknown |
| `era_id` | 521 (42 cars), 522 (16), 523 (35), 0 (16 cars: cop cars and development cars, price 0). Matches the era ids in `nfs5.trn` | likely |
| `class_id` | 501 to 504 (and 0). Purpose unknown | unknown |
| `year`, `price` | model year (1948 to 2000) and dealer price | likely |

Not yet decoded: the rest of each record, including two tables of about 20 numbers (probably price changes over time), handling numbers, part lists and colour palettes.

Note: a copy of `nfs5.car` (same size) also sits in `GameData\CarModel`. Keep both copies identical when you edit (compare their hashes first).

## 3. Tracks (`nfs5.trk`)

15 tracks: coastal, forest, foothills, alps, autobahn, castle, farmland, industrial, monaco1 to monaco5, skidpad, canyon.
- `track_id` (8 to 34, not consecutive) and `name_string_id` (300 to 315, a text ID in the locale files).
- `crp_name`: the track file `GameData\Track\<name>.crp`. **The game only lists a track if this file exists** (code strings: "using track", "ignoring track not found").
- 8 best-time entries per track: driver, car, time in hundredths of a second (`best1_...` to `best8_...`). Likely.
- Inferred from the code, not tested: the game keeps a working copy of this file in `SaveData` for the best times and copies it from `FEData\Data` only when missing. After editing the track list you may need to move the `SaveData` copy out of the way.

## 4. Tournaments (`nfs5.trn`): the career structure

Decoded:
- `tournament_id` (1 to 59, with gaps) and `era_id` (521 to 526).
- `eligible_cars`: list of car IDs allowed in the tournament (confirmed: every ID exists in the car table).
- Four text IDs (name and description strings).

Seen in the data but not yet confirmed:
- **Prize-money tables with exactly 8 entries** (one per finishing position), for example 5000, 4000, 3000, 2500, 2000, 1500, 1000, 500. Relevant to grid size: a grid bigger than 8 will need these arrays extended, and probably the code that reads them.
- Repeating blocks of about 88 bytes holding lists of small numbers (possibly per-race settings such as tracks or opponent cars), plus colour-like values.

Everything else in the 3,392 bytes is unknown. Use `dump` to view a record and `poke` to change one value for an experiment.

## 5. Personalities (`nfs5.per`)

35 records: a number, a 2-letter tag (PF, QF, RF, SF and so on) and 8 decimal numbers, which look like four value-and-variation pairs (for example 0.6 and 0.05). What they control (AI aggression, skill) is unknown.

## 6. Plain-text AI files (`GameData\Simulation\AI`)

`tuning.csv`, `prsonal.csv`, `SPREAD.CSV`, `glue.csv`, `SCRIPTS.CSV` are the developers' own commented source files. Their first line includes `FileSize,N`, and N x 4 equals the size of the matching `.bin` (for example `tuning.csv` has 140 and `tuning.bin` is 560 bytes). The game reads the `.bin`; no converter ships with the game. Writing one is a good next task and would open up AI behaviour and "rubber-banding" ("glue") tuning.

## 7. How to use the tool safely

1. Make a **test copy** of the game folder. Never edit the only copy.
2. `python pu_tables.py export <copy of FEData\Data> <csv folder>`
3. Edit the CSVs in Excel. Save them as CSV (UTF-8) and keep the column names.
4. `python pu_tables.py apply <copy of FEData\Data> <csv folder> <out folder>`
5. Copy the files from `<out folder>` into the test game folder and run the game.
6. Change one thing at a time and write down what happened in `C:\re\notes`.

Other commands: `verify` (round-trip check), `dump <folder> <table> <record>` (hex view of one record), `poke` (change a single value at a byte offset, with the original untouched).
