# Porsche Unleashed: first triage of export_v1

Source: `C:\re\export_v1` (5,841 functions, 117 chunks, Ghidra 12.1.4). Exe SHA256 `02437ddbf41af86dffe14251b28ed8889bd1c4c904fe77ff730d8912257ec90d`.

Confidence labels: **high** = the code states it in a string; **medium** = inferred from several clues; **low** = a guess to be checked in the debugger.
Everything below comes from reading the decompiled text and its strings. Nothing has been run or verified in x32dbg yet.

---

## 1. What the program is made of

| Address range (approx.) | What it appears to be | Confidence |
|---|---|---|
| `0x401000` to `0x531fff` (about 3,900 functions) | Game and front-end code: menus, car and track lists, career, race setup, physics | medium (boundary is approximate) |
| `0x532000` to `0x59dfff` | EA's own engine library, shown by source paths such as `\real\cmn\stream.c`, `\real\pc\nfile.c`, `\real\pc\tapipkt.c`. Contains file system, streaming, timers, fonts, shapes, networking (TCP, modem, serial) and the loader for the separate 3D driver DLL ("THRASH") | high |
| `0x59e000` to about `0x5adfff` | Microsoft Visual C++ runtime (`__ftol`, "Bad dynamic_cast!", locale and math helpers) | high |
| `0x5aed60` onward | More engine code (`SHAPE_loadfile`) | medium |
| 32 very large functions around `0x540000` to `0x551000` (chunk_0086) | Probably unrolled pixel-conversion or blitting routines. Low relevance to your goals | low |

Why DIE showed no Direct3D: 3D drawing is done by a separate driver DLL that the exe loads at run time (`THRASH_opendll`, with entry points such as `_THRASH_drawtrimesh@12`). The exe itself only imports DirectDraw, DirectInput and DirectSound.

Internal names found in strings: the game calls itself **NFS5** (`nfs5_car`, `d:\Nfs\Nfs5\game\...`) and uses a library called **EAGL2**.

---

## 2. Main finding: cars, tracks and career are data-driven

The code loads its content from external data files and builds lists from them. Names seen in the strings:

| Data | String clue | Loader function |
|---|---|---|
| Car list | `nfs5_car`, `CCarList` | `004f3a40` |
| Track list | `nfs5_trk`, `Tracks`, `TrackList`, "No tracks found in %s" | `004fae20`, `004fb750`, `004fb1a0` |
| Tournaments | `nfs5_trn`, `Tournaments` | `00502ff0`, `005029f0` |
| Factory Driver missions | `nfs5_fac`, `CMissions` | `0051aba0`, `0051a760` |
| Driver personalities | `nfs5_per` | `004e2f30` |
| Car parts | `nfs5_prt`, `CCarParts` | `0049c3a0` |
| Car and AI specs | `carSpecs`, `AISpecs` | `00410d60` |
| Default physics and AI files | `default.sim`, `default.ais` (labels `_sdefault_sim`, `_sdefault_ais`) | `0049c6c0`, `0049ca30` |
| Per-track binary | label `_sTr_02d_bin` (likely a pattern like `Tr%02d.bin`) | `00475c80` |
| `.crp` files in a folder | "No .crp files in %s" | `00471c90` |

Other file types the strings mention: `.fsh` (graphics), `.viv` (probably audio), `.lay` (screen layouts), `.mad` (video), `.hud`, `.rpl` (replays), `.sav`, `.scn`, `.loc` (text), `.ini`, `.txt`.
The engine also has a **BIG archive** lookup (`BIG_locateentry`, source file `locatbig.c`) which suggests the game data lives inside BIG-style archive files. Not confirmed until we see your install folder.

**What this means for adding cars and tracks:** most of the work will be understanding these data formats, and the code changes are likely smaller than you expected.

Names that look like tracks (medium confidence): monaco1 to monaco5, industrial, forest, foothills, farmland, coastal, canyon, autobahn, skidpad, castle. Car names seen include 993coupe36 and BOXSTER.

---

## 3. Leads for your first goals

### Grid size (number of cars)
The game keeps race options in named fields: `Game_NumOpponents`, `Game_NumKOOpponents` (knockout mode), `Game_MaxHumanCars`, `Game_Difficutly` (spelled that way in the code), `Game_Damage`, `Game_GameType`.

| Function | Why it matters | Confidence |
|---|---|---|
| `004ecf00` (1,743 bytes) | Uses NumOpponents and NumKOOpponents | medium |
| `004e5520` (276 bytes) | Uses NumOpponents, NumKOOpponents, Difficulty and Damage together; looks like a race-options setup | medium |
| `0050b810` (966 bytes) | Uses MaxHumanCars | medium |
| `004ddf30`, `004dde90`, `004ecdf0`, `004ebba0` | Smaller functions on the same fields (likely getters and setters) | low |

First experiment to try: see whether the number of opponents is capped in code, or only in data.

### Career progression
- Game modes are selected by button callbacks named `SETTYPECAREERMODE`, `SETTYPEFACTORYDRIVER`, `SETTYPEKNOCKOUT`, `SETTYPEQUICKKNOCKOUT`, `SETTYPEQUICKRACE`, `SETTYPEMULTIPLAYER`. These are registered in `0050ff40`.
- The career is built around **eras and years** ("Chronicle"): strings `Chronicle_Year`, `EndOfEra`, "Current era is now %s", "Current year is now %d". Functions: `00504a40`, `004c14e0`, `00506d90`, `00507e20`, `005089f0`.
- Tournaments track their progress with `Tournament_RemainingTracks`, handled in `004f9790`, `004fc0b0`, `00505570`, `005056a0`.
- **Built-in cheat commands exist**: `CHEATCASH`, `JUMPFWDAYEAR` (in `0050f810`), `CHEATALLCARS` and `MAKERANDOMKNOCKOUT` (in `0050c130`). These are probably the quickest way to find where money, year and unlocked-car state are stored. Start with `0050f810`.
- `DEALERCARPRICE` is used in `00506250`.

### Tracks per event
Fields `Track1` to `Track7`, each with `_Track`, `_Laps`, `_Direction` and `_Traffic`, plus `Knockout_Track`, `Knockout_Laps` and `LoopedTrack_Track`. This looks like up to seven tracks per tournament (medium).

---

## 4. Other useful discoveries

- **Front-end data bindings:** `004b7ab0` (396 callers) registers 102 named screen fields such as `OwnedCar_*`, `DealerCar_*`, `Parts_*`, `Display_*`, `Controller_*`. The list is in `accessor_names_v1.csv`. Likely a "register field by name" helper (medium).
- **Disc check:** `0059d650` contains "Please insert the NFS 5 CD now" (high). It matters if you later change the exe.
- **Online components:** strings for `earacing.com`, `updater.exe`, `EAUpdate.exe`, `Autorun.exe`, plus the `MRBUPD.DLL` import (functions named `mrbInitUpdate`, `mrbIsRepairNeeded`, and so on) appear to be EA's update and online system. I did not check whether those services still exist. Low priority.
- **Multiplayer:** TCP, modem (TAPI) and serial code is in the engine part. Low priority.
- **Easter egg strings** exist (a developer name and a cat) and can be ignored.

---

## 5. Suggested next steps

1. Send a listing of the install folder (see the message in chat) so we can match the file types above to real files.
2. Open the leads in section 3 one at a time: read the decompiled function, check it against the game in x32dbg, then name it.
3. Rename the functions we are sure about in Ghidra (I'll write a script that applies a CSV of names), then re-export as `export_v2`.

## Files delivered with this report
- `string_labels_v1.csv`: 1,232 game strings (label, address, functions that use them). Labels are Ghidra's cleaned-up versions, so punctuation became underscores and long strings are cut short.
- `accessor_names_v1.csv`: the 102 front-end field names and where each is registered.
