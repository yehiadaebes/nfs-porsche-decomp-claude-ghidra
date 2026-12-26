# 2. Environment, tools and working method

## 2.1 Folder layout and the backup rule

All work lived under `C:\re`:

```
C:\re\NFSPU        the installed game (the thing being modified)
C:\re\scripts      my Python / Java / batch tools
C:\re\tools        Ghidra 12.1.4, x64dbg, crp.py, refpack.py
C:\re\tables       CSV exports of the game's binary tables
C:\re\export_v1    Ghidra decompiler output (5,841 functions in 117 chunks)
C:\re\notes        notes, schemas, test logs
C:\re\gpx          real-road GPX routes
C:\re\missions     20 community Factory Driver mission zips
C:\re\backup_*     frozen originals (never overwritten)
```

The single most useful rule was: **before changing any core game file, copy the original into a backup folder and never overwrite that copy.** I ended up with `backup_vanilla`, `backup_prev`, `backup_fd_v2`, `backup_canyon`, `backup_slots`, `backup_newslots` and `backup_fd_save`, documented in `BACKUPS.md`. This rule paid for itself several times (§15), most notably when I needed to restore three original tracks that had been used as test slots.

## 2.2 Tool list

| Tool | Used for | Notes |
|---|---|---|
| **Ghidra 12.1.4 PUBLIC** | Decompiling the 32-bit exe; exporting all functions as C text; objdump-style assembly dump | Scripted via `ExportDecompiled.java` and `DumpAsm.java` |
| **Detect It Easy 3.21** | Checking for packers/protectors | Showed none: a plain Visual C++ binary |
| **x64dbg (x32dbg)** | Debugger; examined crash addresses | Used sparingly; most work was static |
| **Python 3** (stdlib + NumPy, Matplotlib, Pillow) | All data tooling | Table parsers, CSV round-trip, geometry |
| **NASM** | Assembling the hand-written code cave | Output spliced into a copy of the exe |
| **pandoc + python-docx + LibreOffice** | Building this document: Markdown → Word (`.docx`) → PDF | The Word file is the master; it can also be printed to PDF from Word |
| **Car Parts Editor** (third-party) | Reading/editing car parts and save files | Used to confirm values; *not redistributed* |
| **Factory Driver editor** (third-party) | Created the "Hardy" profile with harder missions | Not redistributed |
| **mapstogpx.com** | Converting a Google-Maps route to GPX | Source of my real-road routes |
| **Gran Turismo 2 / Battle Gear 2 data** | Reference geometry (see Ch. 13) | Extracted from my own discs; not redistributed |

## 2.3 The core workflow

Every change in this project followed the same loop. I think of it as a small scientific method:

1. **Observe.** Find a limit or behaviour I want to change (e.g. "the game never shows more than 10 races in a tournament").
2. **Locate.** Search the decompiled code for the relevant strings, constants and data (`FUN_00502ba0`, the tournament loader, contains `if (10 < …)`).
3. **Hypothesise.** State precisely what change should have what effect.
4. **Patch a copy.** Never the original. Patches are expressed as *(bytes before, bytes after)* pairs with a rule that the "before" pattern must match **exactly once** in the original file; this makes a wrong-version exe fail loudly instead of being silently corrupted (`pu_patch.py`).
5. **Test one change at a time**, usually on a *fresh game profile*, because a save file keeps its own copy of the tournament table.
6. **Record the result** in the notes, including negative results.

## 2.4 Data tooling principle: round-trip or it didn't happen

For the binary data tables I held myself to a stricter rule: the tool must export a table to CSV, rebuild it from the CSV, and produce a file **byte-identical** to the original *before* I edit a single value. `pu_tables.py verify` does this for the car, track, tournament and driver tables. It guards against the classic failure of reverse-engineered formats — a parser that "mostly" works and quietly drops a field you did not know existed.

## 2.5 Executable versions

I kept every experimental exe so that bisecting a crash was cheap. Appendix B lists all 16 with SHA-256 prefixes. The final one is **`Porsche_evo7.exe`**, which contains the Evolution changes, the nine-car grid, the heap enlargement, the used-lot fix and the gear-ratio panel. The Factory Driver missions and the new tracks are *data-only* and do not depend on which exe is used.

\newpage
