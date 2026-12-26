# Tools

Scripts look for the project folder in `C:\re`. To use another folder, set the environment variable `NFS_RE`. Appendix C of the [paper](../docs/paper.md#appendix-c--tool-reference) describes the main scripts.

## Scripts you can run on your own copy of the game

| Script | What it does |
| --- | --- |
| `exe_patching/build_evo7.py` | Builds the final program from the original, checking every step |
| `exe_patching/pu_patch.py` | Lists, applies and compares single patches |
| `data_tables/pu_tables.py` | Turns cars, tracks, tournaments and drivers into CSV and back |
| `data_tables/pu_loc.py` | Reads and writes the game's text file |
| `data_tables/csv_set.py` | Changes named cells in one row of a CSV |
| `archives/viv_list.py`, `viv_extract.py` | List and extract the game's `.viv` archives |
| `archives/refpack.py` | Unpacks the game's compressed files |
| `ghidra/ExportDecompiled.java`, `DumpAsm.java` | Export the decompiled code and assembly from Ghidra |
| `real_road/gp.py` | Reads the routes in `gpx/` |

`mk_evo_exe.py` built `evo1`, an experiment that later builds don't use. `mk_evo3_exe.py` was rewritten in December 2026 because the original wasn't kept. Its output matches the original build exactly.

## Scripts kept as a record of the work

These show how each result was made, but they won't run from this repository alone:

| Folder or script | What's missing |
| --- | --- |
| `data_tables/build_plan*.py`, `build_classic2.py`, `best_build*.py`, `mk_*`, `audit15.py`, `gains2.py`, `validate15.py` | CSV and data files from earlier steps, made from the game's own data |
| `track_pipeline/`, `real_road/fit.py` | Unpacked track files, and the road centre-lines (`*_ctr.npy`) taken from them |
| `factory_driver/` | Mission scene files, some by community authors. `render.py` also used a small picture loader, `fsh.py`, that wasn't kept |
| `gt2_bg2_research/` | Files from *Gran Turismo 2* and *Battle Gear 2* |
| `real_road/trace2.py` | My map screenshots |

The scripts that built the November opponents and missions were lost, and the paper describes their method instead ([section 16.3](../docs/paper.md#163-things-i-would-do-differently)).
