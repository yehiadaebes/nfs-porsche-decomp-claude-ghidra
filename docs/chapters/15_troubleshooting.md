# Part III — Troubleshooting, failures and lessons {.part}

# 15. Troubleshooting log

Every problem I hit, the cause where known, and the fix. Entries marked ✗ are unresolved.

| # | Symptom | Cause | Fix / status |
|---|---|---|---|
| 1 | Crash in `gimme.dll` (fault `0x1055ac` / `0x1055e0`) on profile creation or in menus | Intermittent; also happens on the unmodified exe, so not mine | Workaround: enter Evolution before creating a profile. ✗ cause not investigated |
| 2 | Tournament with 12 races showed 10 | Loader clamps the count to 10 (`if (10 < …)`) | `race_cap_15` patch (Ch. 5) |
| 3 | Divide-by-zero with ≥8 opponents | Driver pool (`rand % size`) smaller than the opponent count | Extended `nfs5.per` to 53 drivers (Ch. 6) |
| 4 | HUD garbled with 9 cars | 9 name slots of 25 bytes overran the object | `hud_9`: stride 25 → 20, base moved to `+0x18f` |
| 5 | Crash on the results board with 9 cars | 9th row read past the 8 ordinal labels / 8-row grid | `results_8rows`: stop at row 8 |
| 6 | Crash ~9.5 s into a 12-slot race, `0x4A9817` | Sound code reads list A past its end (works in the original only because list B follows it) | Stopped at 9 cars; diagnosed (Ch. 6) |
| 7 | Crash on 10-car race load, `0x4A4C94` (`era%d.fsh`) | Other 9-slot structures, front-end arrays | Parked |
| 8 | Lap 9 finish crashes; lap-8 voice line missing | Present in the **vanilla** exe too; a padded test copy of `zzzxeng.viv` had been installed | Restored the original `zzzxeng.viv`; the missing-line bug is parked ✗ |
| 9 | Descriptions all blank in the new Evolution | String ids pointed at nothing | Archived old text; wrote new via `mk_loc_plan2.py` |
| 10 | `KeyError: 30000` in `mk_loc_plan2.py` | CSV ids already rewritten by a previous run | Always re-run `build_plan2.py` first |
| 11 | `ModuleNotFoundError: pu_loc`; `gcount((' 27',0))` typo | Script path / key typo | Fixed |
| 12 | GT1 Rally still AWD-only | Old eligibility list left in place | Set to classic + golden + modern |
| 13 | Year stuck on repeated years | Vanilla look-up-by-value | Code cave (Ch. 8) |
| 14 | Old cars vanish from used market | 25-entry cap + age dead-band | `evo6` (Ch. 9) |
| 15 | Tuning screen: no gear panel on most cars | Class-504 check | `evo7` (Ch. 11) |
| 16 | New parts cheaper at higher tiers | Prices not validated against the inflation table | v15 ladder pricing |
| 17 | Intermittent `pic16.fsh` memory error | Probably heap exhaustion | Larger heaps in `evo5`; ✗ retest pending |
| 18 | New tracks show "Not Found" in the drop-down | Missing **short**-name strings | Added ids 356–358 (long id + 40) |
| 19 | `FILE_loadpack – unable to unpack file` on each new track | Unknown | ✗ unsolved (§13.4) |
| 20 | A police (`.cop`) file in the Track root instead of `Track\Cops` | Misplaced copy | Moved |
| 21 | Three original tracks overwritten by test builds | Used donor slots for testing | Restored from `backup_*` (the backup rule) |
| 22 | FD mission 8 scene file (`skidpad_st17`) not as the author made it | My edit differed from the author's | Restored the author's file |
| 23 | Minimap spike on rebuilt tracks | One collapsed segment | Fixed in the pipeline |
| 24 | Pipeline helpers failed (`tri_clean` import, odd-sized buffers in `rp_tris`, env variables not persisting across shell calls) | Tooling bugs | Fixed; env variables are now passed on one command line |
| 25 | Race-number 3-digit experiment (`evo8`) | Did not work out in testing | Dropped; race numbers stay two digits |
| 26 | Device bridge offline while copying files | Infrastructure | Retried after reconnect |
| 27 | Mission 34 upgrade step-down used a tyre the car could not fit | Stepped every part down one level, including tyres | Keep the stock tyre part (Ch. 12) |
| 28 | Name replacement corrupted a file | Sliced the data at wrong lengths | Same-length replacement + whole-file round trip (§14.2) |
| 29 | First briefing notebook had no pass/fail quotes | The quotes live in `hud.loc`, which I had not found | Found by listing the game folder; notebook v2 (§14.2) |
| 30 | Mission 33's build needed more than 18 parts | A mission record holds at most 18 parts | Dropped the Hood (Ch. 12) |
| 31 | `apply` refused 21-part opponent builds: "column opp1_parts: 21 entries, room for 20" | Seven car models produced 21 parts | Dropped the Doors part (§7.5) |
| 32 | Garage edit asserted: list not where expected | Guessed offset; record lengths vary | Located the list by the signature of its count words (§14.4) |
| 33 | Garage body value reset to 48.5 after the game re-saved the profile | Game recomputes or normalises it | Set it again to 100; cause **to be confirmed** (§14.4) |
| 34 | Mission setups I believed were in the default template were not | The template had received only the track change | Rebuilt the template from the full records (`fd_final`) |
| 35 | Looked for `8evo7.sav`; file was `2evo7.sav` | The game sets the first digit of the name | Look profiles up by name (§14.4) |

\newpage

# 16. Failed, parked and open

## 16.1 Failed or abandoned paths

| Path | What I tried | What I learned | Why I stopped |
|---|---|---|---|
| **More than nine cars** | Moving the eleven car-pointer lists to 12 and 10 slots; growing the opponent block | The limit is distributed across dozens of sites (261 references to the list block alone); one reader (sound) relied on list adjacency | Cost far above benefit once nine cars were proven |
| **Decode Battle Gear 2 PS2 meshes** | Parsed the VIF unpack stream (`vif.py`) | Positions look like a coarse grid; likely per-chunk/per-node decoding, or a terrain layer, with the road elsewhere | Real-road GPX routes made it unnecessary |
| **Race number up to 3 digits** (`evo8`) | Exe patch | Not working | Dropped |
| **Max-power in the garage** | `evo8` | Deleted | Parked |
| **Original Pikes Peak (GT2) as the only route** | Built `pikes_peak` v1 in the Corsica slot | Works as a player-only track | Superseded by the full-length GPX version |
| **Loading screen as the cause of the loadpack error** | Added `TrackArt\<crp>.fsh` and cops files | No effect | Cause still unknown |

## 16.2 Parked because of time

* Ninth-place row on the results board; more than nine cars; laps above eight (lap-9 crash and missing audio exist in vanilla).
* A custom starting grid in quick race (needs menu work in the exe).
* ~~Driver names~~ — done in November (65-driver pool, 38 renamed, §14.1); real racing names were not used.
* Rebalancing Evolution prizes (911 Cup and the Classic Final pay less than 356B Competition), and a wider review of the opponents' car choices; play-testing of the ultra opponents (§7.5).
* Confirm whether parts add to or multiply torque; genuine new parts (not clones) for Boxster and 356; the 70-part limit.
* Updating the third-party Car Parts Editor for the final exe and save format.
* Factory Driver: arrow placement polish, redrawing the remaining mission pictures (the briefing *text* is done, §14.2), `canyon_st210.scn`; **mission 14** (goal 270 s and more police, §12.9); a possible **"race team" mission chain** in which the player joins a team (mission 32 hints at it); in-play confirmation of grid order, random paint and the five-opponent limit.
* Tracks: the loadpack error, real elevation, opponents and traffic, Pikes Peak finish line, own menu art, missions for new tracks, other Pikes Peak variants.
* `pic16.fsh` memory error retest; `gimme.dll` menu crash; lap-8 audio.

## 16.3 Things I would do differently

1. Capture error text verbatim the moment it appears (the loadpack file name would have saved days).
2. Keep a running change log in the repo from day one instead of reconstructing it from chat history.
3. Write the round-trip tests *first* for every new file format.
4. Version every generated data file together with the exact script that produced it.
5. **Keep scripts in the repository folder, not in a temporary directory.** The November scripts (`partslib.py`, `build_v12.py` and the November mission scripts) lived in a temporary working folder of my assistant's environment, which was reset; the algorithms are described in §7.5, §12.6 and §14.1, but the code itself is gone. The older scripts under `tools/` were saved and are unaffected.

\newpage

# 17. Lessons and the skills this project exercised

**Technical lessons.**

* *Static analysis scales if you make the code searchable.* Exporting every function to text turned reverse engineering into a data-analysis problem I could attack with grep, regular expressions and Python.
* *Limits hide in loaders and in layouts.* A clamp (`if (10 < x) x = 10`) and an array that works only because the next array follows it are both invisible until you test beyond the limit.
* *Never trust a parse until it round-trips.* The byte-identical rebuild caught wrong assumptions long before the game did.
* *Patches should refuse to run when the world is not what you think.* Hash checks and "must match exactly once" turned dozens of potential silent corruptions into loud errors.
* *Bisect with versioned artefacts.* Keeping every exe build with a hash let me narrow crashes quickly.

**Skills demonstrated** (mapped for readers evaluating engineering, data and quantitative roles):

| Skill | Where it shows |
|---|---|
| Data modelling from raw bytes; schema inference; validation | Ch. 4, 7, 11, 12, Appendix D |
| Python data engineering: parsers, CSV round-trips, generators, assertion layers | `pu_tables.py`, `build_plan2.py`, `mk_parts_v15.py`, `fd_rec.py` |
| Constraint-based generation and balancing (rewards, availability windows, tier pricing) | Ch. 7, 11 |
| Numerical geometry: curve fitting, arc-length parameterisation, curvature-aware warping, smoothing | Ch. 13, `warp_lib.py`, `fit.py` |
| Reverse engineering and low-level debugging (x86, calling conventions, crash triage) | Ch. 4–10 |
| Experiment design: change one variable, observe, record | Throughout; Ch. 15 |
| Technical writing and documentation | This document |
| Working effectively with AI tools, with explicit verification | §1.3, Appendix I |

\newpage

# 18. Reproduction guide

This is the shortest correct path, assuming you own the game. All commands assume Windows, Python 3 and a copy of the game in `C:\re\NFSPU`. **Work on copies. Never edit the only copy.**

**Step 0 — Backups.** Copy the whole game folder to `C:\re\backup_vanilla`. Record `sha256 Porsche.exe` and compare to `02437ddbf41af86dffe14251b28ed8889bd1c4c904fe77ff730d8912257ec90d`. If it differs, `build_evo7.py` stops, and `pu_patch.py` prints a warning and continues only where every byte pattern still matches.

**Step 1 — Decompile (optional, for research).** Install Ghidra 12.x, import `Porsche.exe` (x86, 32-bit PE), analyse with defaults, run `tools/ghidra/ExportDecompiled.java` and `DumpAsm.java` via the Script Manager.

**Step 2 — Exe patches.**
```
python tools\exe_patching\pu_patch.py list
python tools\exe_patching\pu_patch.py apply race_cap_15 grid_9 hud_9 results_8rows Porsche.exe Porsche_grid9c.exe
python tools\exe_patching\pu_patch.py check Porsche.exe Porsche_grid9c.exe
```
To build the final exe in one step, run `python tools\exe_patching\build_evo7.py Porsche.exe <out dir>`. It runs `mk_evo2_exe.py` to `mk_evo7_exe.py` in order, each on the previous build, and checks every result against the hashes in Appendix B. It needs NASM. Appendix A is the complete list of bytes for `evo7`, so you can also verify a build by hand.

**Step 3 — Tables.**
```
python tools\data_tables\pu_tables.py verify  <FEData\Data copy>
python tools\data_tables\pu_tables.py export  <FEData\Data copy> <csv dir>
   (edit the CSV files)
python tools\data_tables\pu_tables.py apply   <FEData\Data copy> <csv dir> <out dir>
```
Copy results into a **test copy** of the game and create a **new** profile.

**Step 4 — Strings.** `python tools\data_tables\pu_loc.py` (read/write helpers); see `mk_loc_plan2.py` for the workflow.

**Step 5 — Parts.** Run `mk_parts_v15.py` against a copy of `nfs5.prt`/`nfs5.car`, then `validate15.py`.

**Step 6 — Factory Driver.** Use `tools/factory_driver/*` with the scene files of the missions (inputs: your own copies).

**Step 7 — Tracks.** Set `SLOT`, `GPX`, `ELEV0`, `ELEV1`, `OUTN` (environment variables) and run `build_slot_crp.py`, `build_slot_misc.py`, then `build_sky2.py`. Add the three records to `nfs5.trk` (both copies) and the six strings to `festrings.loc`. Expect the `FILE_loadpack` error (§13.4).

**Paths.** Scripts that need the project folder look in `C:\re`. Set the environment variable `NFS_RE` to use another folder.

\newpage
