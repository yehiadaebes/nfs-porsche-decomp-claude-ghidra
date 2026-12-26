# Reverse Engineering and Modding Need for Speed: Porsche Unleashed (2000)

*Decompilation, data-format analysis, binary patching, rebuilt game modes and procedural track generation on a 26-year-old game*

**Author:** yehiadaebes  ·  with AI assistance from Claude (Anthropic) · **November 2026**

> Word and PDF versions: [`paper.docx`](paper.docx), [`paper.pdf`](paper.pdf).


# Abstract

*Need for Speed: Porsche Unleashed* (NFSPU, PC, 2000) is a closed-source 32-bit Windows game whose career mode, car list, parts shop, missions and tracks are all driven by binary data files that nobody ever documented. Over roughly five weeks I treated it as a reverse-engineering and data-analysis problem: decompile the executable (5,841 functions) with Ghidra, work out the record layouts of the game's data tables by comparing the files against the decompiled loader code, build round-trip-safe tooling (CSV in, byte-identical binary out), and then use that understanding to change the game in ways its designers never allowed.

The work produced, among other things: a patched executable that races **nine cars instead of eight**; a rebuilt **35-tournament Evolution career** with a new year-progression algorithm injected into the binary through a hand-assembled code cave; a **fixed used-car market**; **ultra-part builds for all 245 Evolution opponents**; a 65-driver opponent pool with edited skills and names; a **gear-ratio tuning panel for every car**; **521 new parts** (683 → 1,204; including ~290 "ultra" tier parts); **34 rebuilt Factory Driver missions** (programmatic cone and arrow layouts, new cars, goal times, tracks, opponents, paint and briefing text, finalised as the default for new profiles); and **three new race tracks** (two Japanese mountain roads and Pikes Peak) generated from real-world GPX routes by warping the game's own road meshes along a fitted path. Several attempts failed or were parked (more than nine cars, decoding the PlayStation 2 mesh format, a loader error on the new tracks); they are documented here with the same care as the successes, because the dead ends are where most of the learning happened.

This document is written for two audiences. For **hiring managers and engineers** it is a worked example of how I approach an unfamiliar, undocumented system: form a hypothesis from the evidence, build a tool to test it, validate with a round-trip or a controlled experiment, and write down what is *confirmed* versus *guessed*. For **beginners and modders** it contains step-by-step guides, a primer on the assembly and C concepts needed to follow the code (Appendix E), and a log of every error I hit and how it was resolved.

> **Credit and honesty note.** The ideas, goals, test plans, play-testing and all in-game verification are mine. I could not have produced the x86 patching, the Ghidra scripting or the crash-address analysis alone, and I used Anthropic's Claude as an engineering assistant for those parts, and for large parts of the Python tooling, under my direction and review. The Python data-handling code (table parsers, CSV round-tripping, plan builders, geometry and GPS processing) is where I can speak to the design in most depth, and the sections are written to make clear who did what. Where something was not tested in-game I say **"to be confirmed"**.

> **What is *not* in the repository.** No game files, no Ghidra export of the game's code, no extracted assets from other games (Gran Turismo 2, Battle Gear 2) and no files authored by the community mission-mod authors are redistributed. The game, its assets and those mods belong to their owners, and the mission-mod readmes forbid redistribution. This repository contains my own tools, patch descriptions (byte offsets and values, which are facts about the file, not the file), schemas, notes, diagrams and this paper. See §1.4 and Appendix I.

# 1. Introduction

## 1.1 Why this game

I picked *Porsche Unleashed* as a first serious reverse-engineering project for three reasons. It is a game I know well, so every change I make is one I can judge by playing it. It is small (a ~2 MB executable and a few hundred MB of data), so the whole thing fits in my head and in a decompiler session. And in late 2026 there was a visible wave of news about AI-assisted game modding, which made it a good moment to test how far an AI assistant can take a person who has never written assembly. The honest answer, which the rest of this document tries to substantiate, is: a long way, *if* the human keeps asking "how do we know that?" and builds checks.

## 1.2 Goals

My stated goals at the start were to get the game running on Windows 11, make its code easier to analyse, and then modify it: more cars on the grid, a better career mode, more parts and tuning, harder and different Factory Driver missions, and eventually new tracks. Concretely, each chapter in Part II exists because of a specific motivation:

| Change | Why I wanted it |
|---|---|
| Nine-car races (Ch. 6) | The game allows 8 cars; I wanted to test whether that limit was a design choice or a hard-coded one. Nine is the smallest increase that proves the point. |
| Evolution overhaul (Ch. 7–9) | Editing the career by hand, one value at a time, was slow. Once the format was understood I could rebuild all 35 tournaments from a plan I wrote in plain English. |
| Gear ratios and "ultra" parts (Ch. 11) | Only some cars could adjust gearing, and low-class cars could not reach high-performance parts. I wanted to extend both. |
| Factory Driver (Ch. 12) | The original missions were too easy. I had an older profile (from 2024) edited with a community editor, and a folder of 20 community mission mods to integrate. |
| Drivers, text, opponent-only cars and saves (Ch. 14) | Missions and tournaments needed distinct, tunable opponents, briefings that match the new missions, hidden cars for opponents only, and test saves in a chosen state. |
| New tracks (Ch. 13) | I have always wanted to drive a particular real mountain road in this game. Gran Turismo 2 and Battle Gear 2 are of a similar era, so they were the natural reference material. |

## 1.3 Division of labour

I want to be explicit about this, because it matters for how the work should be read.

* **Mine:** every goal and design decision; the Evolution plan (which tournaments, which cars, which opponents, how rewards should scale); all play-testing and bug reports; the real-road GPX files; the sourcing of the mission mods and the Hardy profile; the rule set for the project (back up before editing, never overwrite a backup, change one thing at a time); the Python data work I directed and reviewed, which is the part most relevant to data-analysis, engineering and quantitative roles.
* **AI-assisted (Claude):** reading decompiled x86, locating the exact instructions to patch, hand-assembling the code cave, interpreting crash addresses, writing much of the Ghidra scripting, and drafting a lot of the Python which I then ran, tested and iterated on.

I was new to assembly and C when the project started. Appendix E is the primer I would have wanted.

## 1.4 Scope, legality and what the repo contains

Everything here was done on my own legally owned copy for personal, non-commercial study. I do not distribute the game, so I do not redistribute any file derived from its proprietary content in bulk. What the repository does contain is described in the README; in short: tools, documentation, byte-level patch descriptions, and my own diagrams. The reasons for each exclusion are in Appendix I.

## 1.5 How to read this document

Part I explains the setup and the methodology. Part II has one chapter per change; each follows the same template — *motivation → what the code/data looks like → the change → tests and iterations → how to reproduce → what is still uncertain*. Part III (Chapters 15–18) collects the troubleshooting log, failed paths, open problems, lessons and a reproduction guide. The appendices hold the full patch tables, build hashes, tool reference, a beginner primer and a to-do list for screenshots that I will add later.

A word on confidence. I use three labels throughout:

* **Confirmed** — checked against the game's own code *and* observed in the running game.
* **Likely** — consistent with the data and the code, not yet observed in-game.
* **To be confirmed** — a hypothesis or an untested build.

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

# 3. Anatomy of the game

## 3.1 The executable

`Porsche.exe` is a 32-bit Windows PE built with Microsoft Visual C++ 6 (2,129,965 bytes; SHA-256 `02437ddb…ec90d`). Detect It Easy found no packer. Three layers are visible in the decompiled output:

| VA range (approx.) | Contents | Confidence |
|---|---|---|
| `0x401000`–`0x531fff` (~3,900 functions) | Game and front-end code: menus, car and track lists, career, race set-up, physics | likely (boundary approximate) |
| `0x532000`–`0x59dfff` | EA's engine library, named by embedded source paths such as `\real\cmn\stream.c`, `\real\pc\nfile.c` — file system, streaming, fonts, shapes, networking, the loader for the 3D driver DLL ("THRASH") | confirmed |
| `0x59e000`–`0x5adfff` | The Visual C++ runtime (`__ftol`, "Bad dynamic_cast!") | confirmed |

Two facts matter for everything that follows. First, **file offset = virtual address − 0x400000** for this binary, so a patch at VA `0x502d28` is at file offset `0x102d28`. Second, 3D drawing is done by a separate driver DLL (the exe imports only DirectDraw, DirectInput and DirectSound), which is why a static look at the imports shows no Direct3D.

The code calls itself **NFS5** internally (`nfs5_car`, `d:\Nfs\Nfs5\game\…`).

## 3.2 The central finding: it is data-driven

Reading the strings of the decompiled code showed the game does not hard-code its content. It loads lists from files and builds objects from them:

| Data | Loader (VA) | File | Record size × count |
|---|---|---|---|
| Cars | `004f3a40` | `nfs5.car` | 1,648 B × 109 |
| Tracks | `004fae20`, `004fb750` | `nfs5.trk` | 1,192 B × 15 (18 after my change) |
| Tournaments | `00502ff0`, `005029f0` | `nfs5.trn` | 3,392 B × 35 |
| Driver personalities | `004e2f30` | `nfs5.per` | 44 B × 35 (53 after my change) |
| Factory Driver missions | `0051aba0` | `nfs5.fac` | 240 B × 34 |
| Parts | `0049c3a0` | `nfs5.prt` | 360 B × 683 |
| Text | — | `festrings.loc` | index + 7 languages |

This was the pivotal discovery of the project: most of what I wanted (new tournaments, new parts, new missions, new tracks) is a **data problem**, not a code problem. The record count is derived from the file size, so adding a record is "append 1,648 bytes" — subject to limits inside the code that I had to find one at a time (Ch. 5, 6).

## 3.3 Container and asset formats

| Format | What it is | Status |
|---|---|---|
| `.viv` | BIGF archive (audio, car assets) | Fully handled: list / extract / repack (`viv_*.py`) |
| `.crp` | Track and car container, EA RefPack-compressed; `Trak` header, `Arti` mesh records, `RD…C` road chunks, `SimD`/`SimT`, `sn` name table | Largely decoded for roads (see §3.4) |
| `.fsh` | EA texture archive | Read/write for sky and menu images |
| `.edg` | Collision/edge segments | Decoded; used for minimaps and warping |
| `.scn` | Text scene files: `TRIGGER_ELEMENT` and `GEOM_ELEMENT` blocks | Fully decoded (Ch. 12) |
| `.map`, `.env`, `.key`, `.jnc`, `.cop` | Track side-files | Treated as per-track data; warped or cloned |
| `.sav` | Profile / save | Partially decoded (FD part in Ch. 12) |
| `.loc` | `LOCH`/`LOCI`/7×`LOCL` string tables, cp1252 | Fully handled (`pu_loc.py`) |

## 3.4 The `.crp` track container (reverse engineered)

After RefPack decompression the container starts with a 16-byte header (`Trak`, flags, entry count, offset). Resource entries are 16 bytes (`tag`, flags, `a`, `off`). Tags include `CmAn` (camera animations), `Desc` (object-library paths from the developers' build machine, `I:\NFS5Tracks\ModelLibrary\…`), `RMth` (render methods), `SimD`/`SimT` (simulation data), `mt` (materials), `sn` (name table), `Vis ` (visibility). A mesh is an `Arti` record: a list of items (`Base`, `Name`, then per LOD `fd`, `pr`, `vu`, `tv` streams); LOD-0 `tv` holds 16-byte `(x, y, z, 1.0)` float vertices and `vu` holds per-vertex grid coordinates. A typical road chunk (`RD0000C`) is a 9×3 vertex grid with 32 triangles; Corsica ("canyon") has 224 of them. The polygon stream `pr` I never fully decoded and did not need to: the track pipeline in Ch. 13 moves *vertices* and leaves the triangle topology untouched.

# 4. Method: from binary to knowledge

## 4.1 Getting the code into a form I can search

Ghidra's GUI is excellent for exploring but poor for the kind of bulk questions I wanted to ask ("show me every function that mentions a number in this range"). So I scripted an export: `ExportDecompiled.java` walks all functions and writes the decompiled C text into 117 chunk files, each function headed by `// ==== FUN_00502ba0 @ 00502ba0 (size 1062 bytes, refs 3) ====`. `DumpAsm.java` produces an objdump-style listing. With the code as plain text, Python and grep became my main analysis tools.

```java
// ExportDecompiled.java (excerpt) – one chunk of N functions per output file
DecompInterface ifc = new DecompInterface();
ifc.openProgram(currentProgram);
for (Function f : currentProgram.getFunctionManager().getFunctions(true)) {
    DecompileResults r = ifc.decompileFunction(f, 60, monitor);
    out.write("// ==== FUN_" + f.getEntryPoint() + " @ " + f.getEntryPoint()
        + " (size " + f.getBody().getNumAddresses() + " bytes, refs "
        + f.getSymbol().getReferenceCount() + ") ====\n");
    out.write(r.getDecompiledFunction().getC());
}
```
*(simplified from the repository version)*

## 4.2 String triage

The first pass is cheap and high-yield: list every string and what refers to it. Strings such as `"using track %s"`, `"ignoring track %s not found in list"`, `"nfs5_trn"`, `"Game_NumOpponents"` and `"FILE_loadpack - unable to unpack file %s"` each pointed straight at the function that mattered. My triage note (`notes/TRIAGE_v1.md`) is the output of this step and sorted every finding by confidence.

## 4.3 Find the loader, then decode the record

For a table such as `nfs5.trn` the recipe was always the same:

1. Find the loader function via the file-name string.
2. Note every `record + constant` access in the code that processes the table; each constant is a field offset.
3. Compare the raw bytes of different records to infer field types (a run of eight ascending integers is a prize table; a car id appears in the car table).
4. Change **one** field in a copy, run the game, observe.

For example, the tournament record turned out to be: `era_id` at +4, text ids at +32…+44, eligible-car list at +48 (count at +218), opponent blocks of 88 bytes from +280, a race count at +924 and 164-byte race entries from +928 (track `u16`@0, laps `u16`@2, reverse `u16`@4, eight prize `u32`s @8, safety bonus @40, difficulty `float`@44), a completion counter `u16` at +0xD3C and a type word at +0xE4 (2 = bonus). Chapter 7 shows how this was used.

## 4.4 Patching safely: `pu_patch.py`

Patches are data, not ad-hoc hex edits. Each is a description plus a list of `(before, after)` byte strings of equal length; the tool refuses to proceed unless each "before" pattern occurs exactly once. It also compares the exe with the known vanilla hash and warns if it differs.

```python
PATCHES = {
  "race_cap_15": (
    "Tournament loader: allow up to 15 races per tournament instead of 10",
    [(_h("B8 0A 00 00 00 66 39 84 0F 9C 03 00 00 7E 08 66 89 84 0F 9C 03 00 00"),
      _h("B8 0F 00 00 00 66 39 84 0F 9C 03 00 00 7E 08 66 89 84 0F 9C 03 00 00"))],
  ),
}
```

`python pu_patch.py check original.exe patched.exe` prints every differing byte, which is how I produced the 260-byte vanilla→evo7 diff in Appendix A.

## 4.5 Reading a crash address

When a build crashed, Windows reported a fault address (e.g. `0x4A9817`). Because file offset = VA − 0x400000 and I had the asm dump, I could jump straight to the faulting instruction and ask what it was reading. This is how the 12-slot experiment (§6.5) was diagnosed.

# Part II — Changes

# 5. Raising the race cap per tournament (10 → 15 → 10)

**Motivation.** The tournament table can list more than ten races, but only ten ever appeared in-game. I wanted to know whether this was a data or a code limit.

**What the code looks like.** In the tournament loader `FUN_00502ba0` the race count is clamped as the table is read (decompiler output, unedited):

```c
do {
  if (10 < *(short *)(iVar8 + 0x39c + DAT_00691e58)) {
    *(undefined2 *)(iVar8 + 0x39c + DAT_00691e58) = 10;
  }
  if (*(short *)(iVar8 + 0xe4 + DAT_00691e58) == 2) goto switchD_00502d65_default;
  switch(*(undefined4 *)(iVar8 + 4 + DAT_00691e58)) {   /* era id */
  case 0x209: ...
```

`DAT_00691e58` is the base of the loaded tournament array, `iVar8` is the record offset (stride `0xd40`), `+0x39c` is the race-count field, `+0xe4` is the bonus-type word and `+4` is the era id. The `10` is a compare-immediate in the assembly: `mov eax, 0x0A`.

**The patch.** One byte, found by matching the surrounding 23-byte instruction sequence (the "must match exactly once" rule):

| VA | Before | After | Meaning |
|---|---|---|---|
| `0x502d28` | `B8 0A 00 00 00` | `B8 0F 00 00 00` | `mov eax, 10` → `mov eax, 15` |

**Tests.**

1. Edited a save so a tournament listed 12 races; the vanilla exe showed 10, the patched exe showed all 12 and all 12 loaded properly (**confirmed**).
2. Edited a save to 15 races; all 15 appeared (**confirmed**).
3. First new profile after patching crashed once in `gimme.dll` (fault offset `0x1055ac`), then worked. This crash is intermittent and also occurs with an unmodified exe copy, so it is not caused by the patch (**confirmed**; workaround: enter Evolution before creating a profile).

**Later reversal.** In the final Evolution design no tournament has more than 10 races, so the final exe (`evo3` onwards) restores the original cap of 10. The patch remains available in `pu_patch.py` as `race_cap_15`.

**Lesson.** A limit can live in a loader that silently clamps ("saturates") a value, so data you add is accepted but never shown. Searching the decompiled loader for numeric literals compared against a field is a quick way to find such caps.

# 6. Nine cars on the grid

**Motivation.** The game allows seven opponents (an eight-car grid). I wanted to see whether eight opponents was possible and what broke.

## 6.1 Where the limit lives

The limit is not in one place. The decompilation showed named option fields (`Game_NumOpponents`, `Game_NumKOOpponents`, `Game_MaxHumanCars`) and several structures sized for eight or nine cars. I found these by searching for the literals 7, 8 and 9 around those names:

* `004ecf00` — race-setup: the cap on opponents + humans (8) and on opponents + humans + traffic (9).
* `004e5520` — the maximum value of the two opponent-count spinners in the menu (7).
* `004f1ea0`, `004f4e50`, `004f4fa0` — the opponent-car storage block: allocation size, number of slots built, and three loops in the generator.
* `0042a790`/`0042b000` — the in-race HUD object: per-car name and gap-string slots.
* `0042c080`/`0042c110`/`0042c210` — the results board.

## 6.2 The patch (`grid_9`)

The opponent-car storage is a block of `slots × 0x760` bytes plus a header; growing the slot count from 7 to 8 moves the two pointer fields that sit after the last slot. `pu_patch.py` computes these from `n`, which let me generate the 10-car variant for free:

```python
slots = n - 1
x = 0x24 + slots * 0x760            # offset of the first pointer field after the last slot
pairs = [
  (_h("83 F8 08 7E 0B B8 08 00 00 00 2B C7 89 44 24 14"),      # cap on opponents+humans: 8 -> n
   _h("83 F8 %s 7E 0B B8 %s 00 00 00 2B C7 89 44 24 14" % (b(n), b(n)))),
  ...
  (_h("50 68 CC 33 00 00 E8 7C CE 0A 00"),                     # allocation size 0x33CC -> x+8
   _h("50 68") + le(x + 8) + _h("E8 7C CE 0A 00")),
]
```

The final byte-level differences in `Porsche_evo7.exe` for this feature (VA: before → after):

| VA | Change | Meaning |
|---|---|---|
| `0x4e553c`, `0x4e556f` | `07 → 08` | menu: largest value of the two opponent-count spinners (7 → 8 opponents) |
| `0x4ed00f`, `0x4ed013` | `08 → 09` | race set-up: cap on humans + opponents (8 → 9); the cap including traffic stays 9 |
| `0x4f4e6f`, `0x4f5004`, `0x4f520e`, `0x4f54b9` | `07 → 08` | opponent-car slot count: constructor and the three generator loops |
| `0x4f213b`, `0x4f4e8b`, `0x4f5218`, `0x4f54c9` | `cc 33 → 2c 3b` | storage block size `0x33CC → 0x3B2C` and the two pointer fields after the last slot |

## 6.3 The HUD and the results board

With nine cars the in-race HUD overwrote its own fields. The per-car name slots are 25 bytes each at `+0x183`; nine of them overrun the field that follows at `+0x254`. `hud_9` keeps the 12-byte gap-string slots, moves the name slots to `+0x18f` and shrinks the stride from 25 to 20 bytes (`0x42acff`, `0x42adb8`, `0x42b1b3`, `0x42b54e`). The cost: names longer than about 19 characters may be truncated.

The results board has eight ordinal labels and an eight-row text grid. A ninth row read past both and crashed. `results_8rows` makes the board build at most eight rows, so the car that finishes ninth is not drawn. In assembly:

```
; before (0x42c17c):  cmp esi, [0x5e8ae8]   ; esi = place-1, compared against the car count
; after:              cmp esi, 8 ; nop nop nop
```

Drawing a ninth row would require editing the 8-row text grid and the ordinal string table; I judged it low value (user decision: "fine to drop the 9th row for now") and parked it.

## 6.4 Data side: enough drivers

Nine cars need eight AI drivers per race. A driver pool smaller than the opponent count produced a **divide-by-zero crash** (the picker takes `rand % pool_size`). The vanilla `nfs5.per` has 35 records split across difficulty tiers; the Easy and Medium pools were too small. I extended it to **53 drivers** (Easy 16, Medium 16, Hard 21) by cloning existing records (records are 44 bytes: an id, a two-letter tag, and eight decimals that look like four value/variation pairs). A consequence I accepted: many drivers share names.

## 6.5 Tests, and the attempt to go beyond nine

| Build | Result |
|---|---|
| `grid9c` (`race_cap_15 grid_9 hud_9 results_8rows`) | 9-car exhibition races on Beginner / Advanced / Hard load, run, finish and quit cleanly (**confirmed**); a quick knockout with 9 cars and 8 laps was fine once. The 9th-placed car is missing from the results board (by design). |
| `grid_10` / `try10` (10-car attempt) | Crash at race load in a file lookup (`era%d.fsh`, `0x4A4C94`) |
| `move12` / `lists12` (12 slots per list) | Crash ~9.5 s into a race at `0x4A9817` |
| `lists9` (lists moved but still 9 slots) | Works, which proves the list-moving tool itself is correct |

The intermediate builds (`patch1`, `grid10`, `try10`, `move12`, `lists12`, `lists9`, `bis_*`) are kept only as bisect evidence; the exact order in which individual patches were first tried is **to be confirmed** from my chat history.

The engine keeps **eleven lists of nine car pointers**, plus a 16-byte-per-entry sorted table, in one block of globals, each list with its own count variable. `pu_lists.py` relocates all of them (it scans for every reference to the block and classifies it: 261 references to move, 187 variable references left alone, 17 unclear). With 9 slots per list it works. With 12 slots the **sound code reads list A past its end**, which in the original silently runs into list B, so the original code only works *by accident of layout*. Several other 9-slot structures (HUD, results, front-end arrays) would also need work. I stopped here; the experiment answered the research question (the limit is distributed, not a single constant) and the remaining effort was out of proportion to the payoff.

Related, **not caused by my patches**: finishing lap 9 crashes in the vanilla exe, and the lap-8 voice line is missing (see §16).

**Reproduce.** `python pu_patch.py apply race_cap_15 grid_9 hud_9 results_8rows Porsche.exe Porsche_grid9c.exe`; replace `nfs5.per` with a 53-driver version built through `pu_tables.py` (CSV → binary). Test in Exhibition mode with 8 opponents on each difficulty.

# 7. Rebuilding the Evolution career from a plan

**Motivation.** Evolution (the career mode) has 35 tournament records across three eras (Classic, Golden, Modern) with "main" and "club" events. Editing them value-by-value in a hex editor was slow and error-prone. Once the record format was understood (§4.3) I wanted to write the career as a *plan in plain English* and have a script generate the binary.

## 7.1 The record in detail

`nfs5.trn` is 35 × 3,392 bytes. The fields I decoded (confirmed against the loader and by experiment):

| Offset | Type | Meaning |
|---|---|---|
| +0 | u16 | tournament id (1–59, with gaps) |
| +4 | u32 | era id: 521 Classic, 522 Golden, 523 Modern, 524–526 Club eras |
| +32…+44 | 4 × u16 | text ids: short name, title, description, restriction text |
| +48 | u16[≤84] | eligible car ids (count at +218) |
| +280 + 88·k | 88 B | opponent block *k* (7 blocks: this is why Evolution is limited to 7 opponents) |
| +0xE4 | u16 | type word (2 = bonus tournament) |
| +924 / +928 | u16 / 164·n | race count and race entries |
| +0xD3C | u16 | completion counter |

Each 164-byte race entry holds the track (`u16`@0), laps (`u16`@2), reverse flag (`u16`@4), **eight prize values** (`u32`@8, one per finishing position), the safety bonus (@40) and difficulty (`float`@44). Club tournaments (era ≥ 524) take a different code path and do not advance the in-game year.

An important lesson: **a save file holds its own copy of the tournament table**, so any change to `nfs5.trn` needs a *new profile* to show up. I learned this the first time a change "did nothing".

## 7.2 The plan and the generator

I wrote the career as a list of tournaments with, for each: title, year, number of races, which cars may enter (e.g. "any 911 from 1965–1967"), and the opponents. The structure:

* **Classic main:** 356 Challenge (1954), 356A Event (1959), 356B Competition (1962), 911 Cup (1967), Classic Era Final Challenge (1972), plus a bonus *550A Proving Ground*.
* **Golden main:** 914 Trophy (1974), Class 3 Challenge (1975), Carrera RS 2.7 Competition (1976), Turbo Introduction (1978), 944 Cup (1988), Golden Era Final Challenge (1988), bonus *935 Endurance*.
* **Modern main:** Class 3 Trophy (1991), 964 Turbo Gauntlet (1993), Class 2 Trophy (1999), Boxster Showcase (2000), Class 1 Trophy (2000), Beat the GT1 (2000), bonus *Final Challenge*.
* **Clubs:** four Classic, six Golden and five Modern club events (Hillclimb, Monte Carlo, GT1 Rally, …).

`build_plan2.py` converts that into the table. Its distinguishing features, all driven by my notes after play-testing:

* a **track picker** that chooses randomly but prefers tracks used less often, covering all tracks, with reverse variants counted as separate choices and a pattern (`counter % 3 == phase`) that spreads reverse routes evenly through each era (my play-test complaint was "too many reverse variants");
* **prize scaling**: e.g. the 356 Challenge must pay at least 11,000 for third place once race, safety and tournament money are combined; 356A 16,000; 356B 21,000; the Carrera RS +10,000 for first place, scaled for the other places; percentage increases the same elsewhere;
* **car data patches** so each era covers the right cars (year/"until" fields in `nfs5.car`: e.g. 911 S 2.4 available to 1976, both 930 variants to 1988, Carrera RS 2.7 not in the Modern era, 996-era Class 2 Carreras available to 2000);
* **eligibility lists** built from rules ("any 944 in the Golden era", "GT1 only");
* an **assertion layer**: every stage must contain at least one buyable eligible car (a *dealer check*), every opponent build must respect the 20-part limit, every referenced car id must exist.

In this first round opponent cars were given the strongest *original-tier* parts via `best_build2.best(car_id)`. That was the hardest the rules allowed at the time, but the "ultra" parts (Chapter 11) did not exist yet; the second round (§7.5) upgrades every opponent to ultra parts.

## 7.3 Strings

Titles and descriptions live in `festrings.loc`. The file is an index (`LOCI`) and seven language blocks (`LOCL`), cp1252, with ids sorted. My editor (`pu_loc.py`, `read`/`write`) round-trips it byte-for-byte. New strings are appended to **all seven languages** with ids from 30000 (and later 5000+), so the game never looks up a missing id in a language that lacks it. The workflow: I wrote descriptions in a notepad file (`tournament_descriptions.txt`); `mk_loc_plan2.py` parsed the "slot id N / NEW DESCRIPTION:" blocks, allocated string ids, wrote the `.loc` and rewrote the text-id columns in the CSV. Order matters: `build_plan2.py` must be re-run before each `mk_loc_plan2.py`, otherwise ids were already rewritten (a `KeyError: 30000` taught me this).

## 7.4 Tests and iterations

Each iteration was a fresh profile, played by me, with notes fed back:

1. First full build: all descriptions were gone (the string ids pointed nowhere) → archived all old descriptions to a text file, I wrote the new ones, the generator injected them.
2. Reward feedback → rescaled prizes (above).
3. "356 MC3 should be forward; too many reverse variants" → the reverse-balancing pattern.
4. "Change back to 550A opponents for the bonus; difficulty 1, 2 laps, mix colours" → applied.
5. Car availability windows (911 S 2.4 to 1976, 930 to 1988, Carrera RS 2.7 not Modern) → applied.
6. 935 Endurance description corrected to eight laps (`'five lap'→'eight lap'`).
7. To skip to the end of the game for testing I asked for a save with every tournament marked complete and money 100,000,000; I edited the save directly (completion counter at +0xD3C and the money field) to browse the used-car market and club descriptions.

All races use difficulty 1. **Still open:** 911 Cup and the Classic Final pay *less* than the 356B Competition (flagged; not rebalanced), and the prizes have not been rebalanced (see §16). The opponents were upgraded to ultra parts in November (§7.5).

## 7.5 Ultra opponents (November 2026)

**Motivation.** By November the parts shop had ultra tiers (Chapter 11), but every AI opponent in Evolution still drove a build made from the original parts only. I wanted the opponents to use the same parts I could now buy, so that the career stays hard once the player is fully upgraded.

**Review first.** Before changing anything I went through the whole career as a table: for each of the 35 tournaments, its seven opponent blocks (driver, car, part list, body colour), the eligible cars, the tracks and the prizes. The opponent part lists turned out to be the original-tier ("high-performance") builds. The cars, tracks and prizes needed no change for this task, and I left them as they were. (A wider review of car choices and prizes is still open, §16.2.)

**Method.** The tournament table is edited through the CSV round trip of §2.4, so the whole job was: export the installed `nfs5.trn` to `tournaments.csv`, replace the `oppK_parts` column of every opponent block with a freshly generated build, check the result and write it back with `pu_tables.py apply`.

```python
rows = list(csv.DictReader(open('tournaments.csv', encoding='utf-8-sig')))
for r in rows:
    for k in range(1, 8):                       # seven opponent blocks per tournament
        car = int(r[f'opp{k}_car'])
        if car == 0:                            # empty block
            continue
        build = best(car, maxn=20)              # {category: part_id}, strongest legal part per category
        r[f'opp{k}_parts'] = ' '.join(map(str, sorted(build.values())))
```

`best()` is the "ultra build" function: for each part category it takes the part the car is **allowed** to fit (the allowed list in `nfs5.car`) with the highest performance value in the parts table, and adds the car's standard engine, body shell and similar fixed items. It lived in a scratch module (`partslib.py`) which was not kept (§16.3); the algorithm above is the whole of it.

**The 20-part limit.** A tournament opponent column holds **at most 20 parts**, and `pu_tables.py apply` refuses more ("`column opp1_parts: 21 entries, room for 20`"). Seven car models (ids 142, 157, 144, 159, 177, 178, 180) produced 21 parts. I dropped the lowest-impact *cosmetic* part, **Doors**, from those builds (the generator tries Doors, then Hood, then Spoiler, and in practice only the first was needed). Engine, tyre, brake, suspension, weight and forced-induction parts are never dropped.

**Verification.**

* `apply` reported 35 tournament records written and **245 cells changed** (35 tournaments × 7 opponent blocks), with the other tables rewritten **byte-identical** (`cmp` against the installed copies: only `nfs5.trn` differed).
* The original `nfs5.trn` was copied to `C:\re\backup_evo_ultra_prev\` before installing, and the CSV that produced the new file is kept as `tournaments_ultra.csv`.

**Status.** Installed; a **new profile is needed** to see it (§7.1). Not yet play-tested: if a tournament proves unfair, the fix is one CSV cell (to be confirmed in play). The same "strongest legal parts" idea gave the opponent-only cars used in Factory Driver (§14.3).

**Reproduce.** `python pu_tables.py export <FEData\Data copy> <csv dir>` → edit or regenerate with `build_plan2.py` → `python pu_tables.py apply …` → install into a **test copy** of the game → create a **new** profile.

# 8. Year progression: a hand-written code cave

**Problem.** The in-game year decides which cars the dealer sells and which parts are unlocked. In vanilla, the year advances by looking up the current year in a 17-entry table and moving to the *next entry*. My plan has repeated years (the Golden Final and its bonus are both 1988; three Modern events are 2000), and a lookup-by-value cannot step through repeated values — it finds the first match and stalls.

## 8.1 Vanilla code

The relevant instructions live inside `FUN_00503ad0` ("tournament completed"). The year logic, from the assembly dump, at `0x503bbc`:

```
503bbc: mov  edx, [0x5db764]        ; edx = current year
503bc2: xor  ecx, ecx               ; ecx = index
503bc4: mov  eax, 0x5b8670          ; eax = &YEAR_TABLE[0]
503bc9: cmp  [eax], edx             ; find the current year in the table
503bcb: jne  next
503bcd: cmp  eax, 0x5b86b0
503bd2: jne  found
 next:  add eax,4 ; inc ecx ; cmp eax,0x5b86b4 ; jl 503bc9 ; jmp 503bee
 found: mov ecx,[ecx*4+0x5b8674]    ; year = next entry
        mov [0x5db764], ecx         ; store as the new year
503bee: ...
```

and the vanilla table `[1950, 1956, 1960, 1965, 1969, 1970, 1973, 1975, 1978, 1982, 1988, 1989, 1993, 1996, 1997, 1999, 2000]`.

The branch condition above it (`inc word [ebp+0xd3c]; cmp word [ebp+0xd3c], 1; jne skip`) means the year is advanced only the first time a tournament is completed.

## 8.2 Design

Replace "find current year and take the next" with "**count how many main tournaments are complete and index a table with that count**". N = number of tournaments with era < 524 (not a club), type ≠ 2 (not a bonus) and completion counter ≠ 0; year = `YEARS[min(N, 17)]`. This is a pure function of the save state, so repeated years are no problem and the year can never get stuck.

## 8.3 The cave

The executable has a section (`PACODE`, VA `0x5B0000`) whose virtual size exceeds its raw size; the zero padding from `0x5B1AF9` is unused and executable, so I put the new code at `0x5B1B00`. The hook overwrites the 5 bytes at `0x503bbc` with a `jmp` and pads the rest of the old code with `nop`s (50 bytes in total, up to `0x503bee`). The new table lives in the zero padding at the end of `.rdata` (`0x5CAF10`).

```nasm
        mov  esi, [0x691e64]        ; tournament count
        mov  edi, [0x691e58]        ; base of the tournament array
        xor  ecx, ecx               ; N = 0
L:      cmp  dword [edi+4], 0x20c   ; era >= 524 (club)?
        jge  S
        cmp  word  [edi+0xe4], 2    ; bonus?
        je   S
        cmp  word  [edi+0xd3c], 0   ; not completed?
        je   S
        inc  ecx                    ; N++
S:      add  edi, 0xd40             ; next record
        dec  esi
        jnz  L
        cmp  ecx, 17                ; clamp N
        jbe  K
        mov  ecx, 17
K:      mov  ecx, [ecx*4 + 0x5CAF10]
        mov  [0x5db764], ecx        ; year = YEARS[N]
        jmp  0x503bee               ; resume the original code
```

Assembled with NASM and spliced in by `mk_evo4_exe.py`, which first **asserts** that the bytes at the cave and the hook are what it expects. The 18-entry table is `[1954, 1959, 1962, 1967, 1972, 1974, 1975, 1976, 1978, 1988, 1988, 1991, 1993, 1999, 2000, 2000, 2000, 2000]` and the initial year dword at `0x5db764` changes from 1950 to 1954 (file `0x1db764`: `9e → a2`).

The hook is 5 bytes: `E9 3F DF 0A 00` = `jmp 0x503bbc + 5 + 0x0ADF3F = 0x5B1B00`. The cave is 81 bytes; the encoded cave is in `mk_evo4_exe.py`.

## 8.4 Tests and what remains unconfirmed

* The year rises through the Classic era as intended and repeated years (1988, 1988) do not stall (**confirmed** in play).
* A bonus tournament does not advance the year; after the Golden Final (1988) the Golden bonus is accessible and the first Modern tournament moves the year to 1991 (design; **confirmed** in the main path, edge cases **to be confirmed**).
* Earlier steps only changed the table: `evo1` pointed the code at a new 18-entry table, and `evo2` instead edited the first five years in place. That in-place table (still visible at `0x5B8670` in the final exe) is now unused.

# 9. The used-car market

**Symptom.** Deep into Evolution, early cars (356, 356A) disappeared from the used market while the 356B stayed. I wanted all cars to remain available.

## 9.1 The code

`FUN_004f80c0` rebuilds the used-car lot every time the market updates (it is called from `0x4f7db0`). Excerpt of the decompiled output:

```c
iVar11 = DAT_006919f0[1] - *DAT_006919f0 >> 2;      /* number of cars in the master list */
...
iVar9 = (int)*(short *)(iVar10 + 0x1f8);            /* car model year */
if ( iVar9 < iVar6 - 1                              /* age >= 2 years */
  && type != 3 && type != 2                         /* not cop / development cars */
  && table_005b7a10[ iVar6 - iVar9 ] <= rand() % 0x3c ) {   /* age-dependent probability */
    uVar5 = FUN_004f82c0(car);                      /* make a lot entry */
    ...
    if ( 0x18 < (lot.size) ... ) { evict the oldest entry that is not flagged }
```

Two mechanisms conspire:

1. **A hard cap of 25 entries** (`0x18 <` comparison). When the lot is full, the oldest unflagged entry is evicted. Because cars are processed in `nfs5.car` order, early cars (356, 356A) are evicted first.
2. **A random skip table**: 60 dwords at `0x5b7a10` indexed by car age; a car is considered only if `table[age] <= rand() % 60`. The vanilla table starts `5, 10, 15, 20, 25, 35, 50, 70, 80, 80, 70, 50, 40, 30, 20, 10, 5, 5, …`, so for ages 7–10 (values 70–80, which `rand()%60` can never reach, its maximum being 59) a car is **never** offered. As the in-game year advances, each old car crosses this dead band and drops out of the market. This, together with the 25-entry cap, explains why cars "disappeared at a certain point".

## 9.2 The patch (`evo6`)

| VA | Change |
|---|---|
| `0x4f8173` | `19 → 7f` — the `cmp … 0x19` immediate: cap 25 → 127 |
| `0x5b7a10` (60 dwords) | all set to 0, so every car passes the probability test |

(The edit is the `0x19` immediate, one byte, which I found by reading the instruction bytes around the comparison.)

## 9.3 Test

On a new profile all cars now appear in the used market (**confirmed**: "used car market is good"). Whether the shop UI copes with ~100 entries, and the behaviour late in the career, worked in the test run I did; extended play is **to be confirmed**.

# 10. Memory heaps and the `pic16.fsh` error

**Symptom.** An intermittent memory error mentioning `pic16.fsh` when loading some screens.

**Hypothesis.** The game's own heaps are too small for the data it now loads (more cars and parts, bigger tables). The engine's file loader (`FILE_load`) allocates from a heap created with `VirtualAlloc` by `FUN_00553fc0`; the default size is `0xC00000` (12 MiB) at `0x554b5b`, and the texture heap is `0x1800000` (24 MiB) at `0x4679da`, `0x4679e9`, `0x467f45`, `0x467f54`.

**Patch (`evo5`).**

| VA | Before | After | Meaning |
|---|---|---|---|
| `0x554b5c` (dword) | `0x00C00000` | `0x02000000` | default heap 12 → 32 MiB |
| `0x4679db`, `0x4679ea`, `0x467f46`, `0x467f55` (dwords) | `0x01800000` | `0x03000000` | texture heap 24 → 48 MiB |

**Status.** Applied in the final exe. Because the error was intermittent I could not prove cause and effect; **retest is pending** ("to be confirmed"). A texture-heap-only variant (`tex1`) also exists as a bisect build.

# 11. Parts, gear ratios and "ultra" tiers

## 11.1 Gear ratios on every car

The in-game tuning screen showed a **gear-ratio panel** only on some cars (race cars and cars with an add-on). The code that decides this is in the front-end function around `0x4f1b80`:

```
4f1b80: mov  ecx, [esi+0x284]
4f1b86: call 0x529fd0               ; fetch the car/option object (likely)
4f1b8b: cmp  dword [eax+0x1ac], 0x1f8   ; value 504 (0x1f8) = class id of race cars (likely)?
4f1b95: jne  0x4f1bf3               ; if not: skip the gear-ratio panel
```

Patch: `75 5c → 90 90` at `0x4f1b95`, i.e. replace the conditional jump with two `nop`s so the panel is built for **every** car (`evo7`).

**Test.** I bought two Boxsters, two 911 Turbo (996) and two 911 GT1 in a test profile, one of each pair stock, the other tuned. On the modified GT1 I changed only the gear ratios, to *offsets* −0.50/−0.45/−0.40/−0.35/−0.30/−0.25 (reverse −0.50, final −0.50) relative to the car file. The panel appeared on cars that did not have it before and the changes behaved as expected (**confirmed**; the offsets are relative to the stock values in the car file).

## 11.2 How parts are stored

`nfs5.prt` has 360-byte records. Part fields I used: part id, "clone of" index, sort code, car family, category and subcategory codes, name string, year of availability, base price, and two floats at `+192/+196`. Findings:

* Parts sit in categories (e.g. *Engine*) and subcategories (*Air Intake*). A subcategory has **repeats**, one per model year, and a car can use only one of each, normally the newest existing when the car was new.
* The shop only lists a part if `part.year <= game year` (shop gate at VA `~0x517da9`). Combined with Chapter 8 this means parts unlock through the career.
* The displayed price is `base × (1 + cumulative % inflation for years since the part's year)` using a table at `0x5ba4a4`; **new part prices must be checked against it**, otherwise a "better" part can show cheaper than a worse one (a bug I produced in v14, §11.4).
* Each car has an **allowed-parts list of at most 70 ids**. 964/993/996 cars already start at 57–61, so not every new part can fit (§11.5).
* Tyre grip multipliers sit at part `+192/+196` (stock 1.0; rain 1.5–2.0; slicks 1.3–2.0; in the 964/993/996 families the stock slicks were weaker than rain tyres).
* Gearbox parts store a ratio-like float at `+192` (e.g. 4.428).

## 11.3 Generating parts

`mk_parts_v15.py` builds new parts by **cloning a template part from another car family** and rewriting its family, year, price and name id. Inputs: a tier ladder per category (Stage 1…4, plus new "ultra" tiers), a template map, and the car → allowed-parts lists. Outputs: a new `nfs5.prt`, a new `nfs5.car` (extended allowed lists), new strings in `festrings.loc` (ids `5xxx`) and a validation report. `validate15.py` and `audit15.py` assert referential integrity (every part id exists; no car exceeds 70; prices strictly ordered by tier), and `gains2.py` compares performance contributions across tiers.

* Every group gets the missing tiers of the ladder (e.g. the Boxster and 356 groups gain parts that 911 and 944 already had). Race cars get no lower tiers where the professional part is already standard.
* **Ultra parts** (new sort codes, odd numbers 5003–5139) add tiers above "high performance": *Prototype Intake System, Ultralight Flywheel, Racing Performance Exhaust, Enhanced Big Bore Throttle Body, Twin-Turbo Stage 3/4, Turbo Stage 5, Supercharger Stage 5, 75%/100% Larger Intercooler, Race Spec ECU, Super-High Flow Fuel Injector, Prototype Brake Package, Ultra Transmission Quick Shifter, Prototype Racing Springs/Shocks, Toughened Sway Bar, Stage 1–4 Weight Reduction Kit, Soft Slicks, Super Soft Slicks*. No aftermarket engines (a standing rule of the project).
* The 356 gets supercharger stages 1–4 (Judson-style) but no turbo, and its carbon-fibre panels carry year 1991 so they are not available too early.

The installed `nfs5.prt` has 1,204 records (vanilla 683). The v17 report lists 468 new parts: 291 *ultra* and 177 *base* (filling ladder tiers a family lacked). The remaining +53 in the final file were added in a later regeneration whose exact content is **to be confirmed**.

## 11.4 Iteration history

1. **Boxster experiment.** To test high-performance parts I gave the Boxster, the car furthest from the high parts, the engine parts used on the 911 Turbo. In my test profile it was noticeably faster (**confirmed**). I compared the part data and the stock/modified performance numbers.
2. **Naming.** The parts I borrowed kept 996-era names; my goal was entirely new parts per family, so I wrote my knowledge of the structure (categories, year/price, one part per subcategory per car, uneven part counts between groups) and the generator was built on it.
3. **v14 feedback.** Cars were faster and handled better, but new top-tier parts were *cheaper* than mid-tier ones → v15 derives prices from the tier ladder and checks them against the inflation table.
4. **v15 → v17 → v18.** Added ultra tiers to every group, then regenerated; save-state tests were done with a series of test profiles (`8evo6end…`).

## 11.5 Open questions

* **Do parts add to, or multiply, torque?** I asked this and the answer is **to be confirmed**: the engine part records contain torque-table deltas but I did not isolate whether the game adds them or scales the curve.
* The **70-part limit** forces lower-priority ultra parts to be dropped on 964/993/996 cars (`car_summary_v15.csv` lists which).
* Ultra parts are not year-gated beyond the standard gate (parked).
* The third-party **Car Parts Editor** needs an update for the final exe and part format (parked).

# 12. Factory Driver missions

*This chapter has two rounds. §12.1–12.5 describe the first round (October–early November 2026): integrating the community mods and the Hardy profile and generating arrows. §12.6–12.10 describe the second round (10 November 2026), in which I decided every mission myself and the full set was rebuilt by script and finalised as the default for new profiles.*

**Motivation.** *Factory Driver* is a driving-test mode of 34 missions (slalom-like gate courses with a goal time, on a closed course or a stretch of road). The original missions were too easy. I had two sources of harder content: an older profile ("**Hardy**", made in 2024 with a community Factory Driver editor which made cars and goal times harder, applied on vanilla files) and a folder of **20 mission-mod archives** from the community site nfs2000.de. My job was to merge them into one coherent, playable set, fix arrow placement, and keep the save files consistent.

## 12.1 What a mission is

A mission is two things:

1. a **240-byte record** in `FEData\Data\nfs5.fac` (and, inside a profile, in the save file) holding the car, its parts, the goal time, traffic flags and a progress field;
2. a **scene file** `GameData\Track\<track>_stNN.scn`, a plain-text list of elements that place the start line, the numbered gates, the finish line and the visual cues (cones and direction arrows).

### The record (`nfs5.fac`, 240 bytes)

| Offset | Meaning |
|---|---|
| +84 / +86 | traffic mode / police flag (bytes) |
| +112 | car id (u16) |
| +114 | number of parts (u16) |
| +116 … | part ids (u16 each) |
| +194 | goal time, in seconds (u16) |
| +232 | (save only) completion flag (u16), followed by the achieved time in 1/100 s |

A **save file** begins with the ASCII `Missions\0`, a u32 (`0x1fe0` = 8,160 = 34 × 240, the size of the record block), and then 34 records identical to `nfs5.fac` plus progress fields. The function that writes a completion is `FUN_0051aef0`; another, `FUN_0051b1a0`, marks the first *N−1* missions complete when a profile jumps ahead. I used both findings to (a) complete the mission I was stuck on in my `8FD v2.sav` by writing `01 00 | 0a 0e (= 3594 → 35.94 s) | 00 00 | 00 00` at `13 + 7·240 + 232`, after taking a backup, and (b) validate every record.

### The scene file

```
GEOM_ELEMENT 5                       (illustrative values)
-24.0 4.0 80.0                       <- position
0.0 0.0 1.0   0.0 1.0 0.0   ...      <- 3x3 rotation matrix (rows)
1 827806273 0 0 -1 0 1 45 45 45      <- flags: kind, TAG, ..., scale xyz
g3
TRIGGER_ELEMENT ...                  <- start / gate / finish (a segment + index)
```

The tag integers are four ASCII characters read as a little-endian u32: `827806273 = 0x31575241 = "ARW1"` (straight arrow), `ARW2` (90° turn), `ARW3` (U-turn), `ARW4` (360°), `CONE`, `ENDW`, `FNSH`. Triggers have a type: `2` start, `0` gate (index in field 7), `1` finish.

## 12.2 Where each mission came from

I reconstructed this from my scripts (`fd_rec.py`, `fd_build.py`) and not from memory, so it is a reliable record of the final state:

* **Missions rebuilt from the community mods** (scene files edited and records taken from the mod): **1, 2, 3, 6, 7, 8, 11, 14, 16, 19, 22, 24, 27, 30** — 14 missions.
* **Missions taken from the Hardy profile** (record bytes 16–227 copied from `8Hardy.sav`, keeping the vanilla header and my progress field): **4, 5, 9, 10, 12, 13, 15, 17, 18, 20, 21, 23, 25, 26, 28, 29, 31, 32, 33, 34** — 20 missions. Their scene files were restored to the **vanilla** versions for 4, 5, 9, 10, 12, 17, 18, 20 (the mod's scenery was inconsistent with the harder records).
* Hand adjustments after play-testing: mission 2 goal time 24 s, mission 19 goal time 36 s; mission 14 had traffic like mission 6 (`b84 = 0` no traffic, `b86 = 2` police) and a 300 s goal for the full track.

The split between "which mission came from which zip file" beyond this is **to be confirmed** by diffing the 20 zips against the final scene files; the table above is what the build scripts did.

A validation pass (`fd_rec.py`) cross-checks every record against the current car and part tables: *car id exists? every part id exists?* — so that a mission cannot reference a car or part my other changes removed (which would crash on mission start).

## 12.3 Arrow and gate generation (the programming)

Cone and arrow placement was the part most in need of tooling. The original files had arrows that did not point where the route went (or pointed at the wrong gate). I wrote `fdlib.py`:

```python
def route(scn):
    """start, gates sorted by idx, finish -> list of (x,z) points"""
    S=[e for e in scn.els if e['kind']=='trig' and e['f'][0]=='2']
    G=[e for e in scn.els if e['kind']=='trig' and e['f'][0]=='0']
    F=[e for e in scn.els if e['kind']=='trig' and e['f'][0]=='1']
    mid=lambda e:np.array([(e['seg'][0]+e['seg'][3])/2,(e['seg'][2]+e['seg'][5])/2])
    G=sorted(G,key=lambda e:int(e['f'][7]))
    return np.array([mid(S[0])]+[mid(g) for g in G]+[mid(F[0])])

def turn_deg(P,i):                    # signed turn at vertex i (left positive)
    a=P[i]-P[i-1]; b=P[i+1]-P[i]
    return math.degrees(math.atan2(a[0]*b[1]-a[1]*b[0], a@b))

def classify(turn,straight=35,uturn=135):
    a=abs(turn)
    if a<straight: return 'ARW1','R'
    return ('ARW3' if a>=uturn else 'ARW2'),('L' if turn>0 else 'R')

def arrow_rot(travel_xz, glyph):
    """rotation so a sign of chirality R or L is seen by a driver moving along travel_xz."""
    t=np.array(travel_xz,float); t/=np.linalg.norm(t)
    n=-t if glyph=='R' else t
    r2=np.array([n[0],0,n[1]]); r1=np.array([0,1,0.]); r0=np.cross(r1,r2)
    return list(r0)+list(r1)+list(r2)
```

The idea: reduce the course to the polyline *start → gate1 → … → finish*, compute the signed turn at each gate, choose the arrow type by angle (under 35° straight, 35°–135° a 90° turn, above 135° a U-turn) and its handedness by the sign, and orient the sign by building a rotation matrix whose "forward" axis is opposite the travel direction (the sign is visible from its front face). `per_gate()` then places one arrow a fixed distance before each gate (with a minimum separation so arrows do not overlap), while `retarget_all()` keeps the original arrow positions but re-aims them. Missions 8, 19 and 30 use `per_gate`; 22, 24 and 27 use `retarget_all`; 1, 2, 3 and 11 have hand-specified arrow kinds (e.g. M1: `ARW1, ARW1, ARW3 L, ARW2 L, ARW1, ARW1`); 16 gets a rebuilt gate order and blocking cones; 14 and 3 get a finish arrow.

The three diagrams below are the plots I used to check the result: each shows gates (numbered grey segments), the start (orange), the finish (red) and the arrows (arrow glyph and kind) in plan view. *(In the working version each diagram was shown next to the game's own mission picture; the pictures are the game's artwork and are omitted here.)*

![Gate order and arrow placement for missions 1, 2 and 11 (plan view)](figures/fd_gate_layouts_m1_m2_m11.png)

![Mission 3: the road-section mission, gates and the end arrow](figures/fd_m3_gate_plot.png)

## 12.4 Troubleshooting

* My edited `skidpad_st17.scn` (11,201 bytes) was replaced, at my request, by the mod author's original from the zip (11,080 bytes, md5 `96bf39e8…`); the edited one is backed up as `skidpad_st17_before_restore.scn`.
* `canyon_st12/19/111` and `foothills_st25/27` are the FD versions, so when I temporarily replaced the Corsica and Pyrenees tracks for the new-track tests I had to **restore the originals but keep the FD scene files**.
* An unresolved item: `canyon_st210.scn` was never rescaled (§16).

## 12.5 Tests, status and what is open

In this first round I played the first 30 missions and wrote notes on each; the last four were untested. Round two (§12.6) rebuilt the whole set again and is the state described in the rest of the paper. Open: arrow placement is acceptable but not perfect on some missions; the mission pictures and descriptions in the front end still show the originals (they are game art and strings; updating them is parked).

**Reproduce.** Take a vanilla `nfs5.fac`, apply per-mission edits through `pu_tables.py dump/poke` or rebuild with `fd_rec.py`; edit scene files with `fdlib.py`; test in a copy of the game with a profile whose missions are unlocked (or edit the save with `FUN_0051b1a0`-style completion flags as above).

## 12.6 Round two: what is in a mission record, completely

In round one I knew the record only roughly. For round two I decoded every field I wanted to control, by comparing the records against the loader code and against each other. The full map of the 240-byte record (offsets from the start of the record):

| Offset | Type | Meaning |
|---|---|---|
| +0 | u32 | text id of the **briefing** (the mission title is `id + 1`) |
| +12 | u32 | text id of the **promotion** message |
| +0x20 | u16 | track id (10 foothills, 16 industrial, 18/25/26/29/30 Monaco 1–5, 34 canyon, 8 coastal, 9 forest, 11 alps, 12 autobahn, 13 castle, 14 farmland, 32 skid pad) |
| +0x22 | u16 | number of laps |
| +0x28 | u16 | direction (2 = reversed) |
| +0x54 / +0x56 | bytes | traffic mode / police flag (round one) |
| +112 | u16 | player's car id |
| +114 | u16 | number of parts |
| +116 | u16[≤18] | part ids (**at most 18**) |
| +0xA0 / +0xA4 / +0xA8 | 4 bytes each | colour as flag, R, G, B (`+0xB0` is a second colour) |
| +0xBC | i16 | livery package |
| +0xBE | i16 | race number (−1 in most records) |
| +194 | u16 | goal time, seconds |
| +212 … +231 | 5 × (u16 driver, u16 car) | **opponents** (only five slots exist) |
| +232 | u16 | completion (0 = not completed); in a save, followed by the best time |

Three consequences shaped everything that follows:

1. **At most five opponents** per mission, so a request for seven (Rolf, Dylan, Parise, Steele, Wingnut + two more) had to be cut to five.
2. **At most 18 parts** for the player: for the 996 Turbo of mission 33 the Hood was dropped to fit.
3. **Opponents are stored in reverse grid order**: the *last* stored entry starts on pole. This is what I observed when comparing a mission before and after changing the order; it is a likely reading, not something I confirmed in a race with timing (**to be confirmed**).

**Which scene and picture belongs to which mission.** Scene files are named `<track>_st<N><M>.scn`. Mission 1 uses stage 1 (`st1…`); missions 2–13 use stage 1 with index *m − 1*; missions 14–23 use stage 2 with index *m − 13*; missions 24–30 use stage 3 with index *m − 23*. Mission briefing diagrams are `FEData\Factory\<stage>M<nn>.fsh`; missions 24–32 map to `3M01 … 3M09` (so mission 31 is `3M08` and mission 32 `3M09`).

## 12.7 The final mission set

For each mission I chose the car, its build, the course, the laps, the goal time and (for races) the opponents. Player builds come in four kinds: **stock**, **high-performance** (original-tier parts, no ultra), **ultra** (§7.5, strongest legal parts), and the two **bonus cars** (ids 221 and 223, prize cars with their own upgrades). Goal times were kept next to the original so that the effect of each change is visible in the table. (Table made from the installed records on 10 November.)

| # | Mission | Player car and build | Course | Goal, s |
|---|---|---|---|---|
| 1 | Applying Test | '97 Boxster — stock | Skid pad, one run | 27 |
| 2 | Simple Slalom | '94 911 Carrera Coupé (993) — stock | Skid pad, one run | 24 (was 26) |
| 3 | S-turn | '73 911 Carrera RS 2.7 Coupe — stock | Canyon, one run | 32 |
| 4 | 360 Spin | '56 550 A Spyder — stock | Skid pad, one run | 15 |
| 5 | Open Road Slalom | '97 911 Carrera S 3.6 Coupé (993) — stock | Autobahn, one run | 26 (was 28) |
| 6 | Car Delivery 1 | '98 911 GT1 race version — stock | Coastal (reversed), one run | 152 (was 110) |
| 7 | Extended Slalom | '98 911 Carrera 3.4 Cabriolet (996) — stock | Farmland (reversed), one run | 50 |
| 8 | Franks Challenge | '96 911 Carrera Targa (993) — stock | Skid pad, one run | 58 |
| 9 | Car Delivery 2 | '98 911 GT1 race version — stock | Industrial (reversed), one run | 104 (was 180) |
| 10 | Capture the Flag 1 | '93 911 Turbo 3.6 Coupé (964) — stock | Canyon, one run | 205 (was 240) |
| 11 | More 360's | '95 911 Turbo 3.6 Coupé (993) — stock | Skid pad, one run | 36 |
| 12 | Demo a 996 | '72 911 S 2.4 Coupé — stock | Canyon, one run | 240 |
| 13 | 1st Promotion | '73 911 Carrera RS 2.7 Coupe — stock | Autobahn, one run | 45 (was 59) |
| 14 | Car Delivery 3 | '97 Boxster — stock | Castle (reversed), one run | 300 (was 153) |
| 15 | Snow Testing | '93 911 Turbo 3.6 Coupé (964) — stock | Alps, one run | 66 (was 69) |
| 16 | Klaus' Delivery | '73 911 Carrera RS 2.7 Coupe, upgraded (13 parts, 1 changed from stock) | Industrial (reversed), one run | 165 (was 187) |
| 17 | Billy's First Day | '78 935/78 Coupe "Moby Dick" — stock | Skid pad, one run | 34 (was 39) |
| 18 | Billy's Challenge | '00 Boxster S — stock | Foothills, one run | 120 |
| 19 | Boxster Test | '00 Boxster S — stock | Skid pad, one run | 36 (was 39) |
| 20 | Team Race 1 | '78 911 Turbo 3.3 Coupé (930), high-performance parts | Foothills (reversed), one run | 120 |
| 21 | Capture the Flag 2 | '78 935/78 Coupe "Moby Dick" — stock | Castle (reversed), one run | 260 (was 385) |
| 22 | Billy's Stunt Course | '98 911 Carrera 3.4 Cabriolet (996) — stock | Skid pad, one run | 65 (was 43) |
| 23 | Promotion Race | '97 Boxster (bonus car), bonus-car build, with its own upgrades | Canyon (reversed), one run | 120 |
| 24 | Race Car Test | '98 911 GT1 race version — stock | Skid pad, one run | 102 (was 37) |
| 25 | Dieter's Late | '91 944 Turbo Cabriolet, high-performance parts | Industrial, one run | 150 (was 210) |
| 26 | Stephanie's Slalom | '90 911 Carrera 2 Targa (964) — stock | Forest, one run | 39 (was 37) |
| 27 | Billy's Challenge 2 | '99 911 Carrera 4 Coupé (996) — stock | Skid pad, one run | 192 (was 50) |
| 28 | Stephanie's Challenge | '67 911 Targa — stock | Alps, one run | 45 (was 37) |
| 29 | Team Race 2 | '93 911 Turbo 3.6 Coupé (964), upgraded (16 parts, 8 changed from stock) | Foothills (reversed), one run | 120 |
| 30 | Porsche Commercial | '98 911 Carrera 3.4 Cabriolet (996) — stock | Skid pad, one run | 120 (was 50) |
| 31 | Race Car Test 2 | '78 935/78 Coupe "Moby Dick" — stock | Monaco 1 (reversed), 5 laps | 350 (was 220) |
| 32 | Race Team invitation | '78 935/78 Coupe "Moby Dick", ultra parts | Monaco 2, 5 laps | 120 |
| 33 | Joy Ride | '00 911 Turbo (996), high-performance parts | Monaco 4, 2 laps | 190 (was 150) |
| 34 | Ace Challenge | '00 911 Turbo (996) (bonus car), bonus-car build stepped down one level — stock tyres | Monaco 3 (reversed), 3 laps | 120 |

**Races with opponents** (the other missions are time trials). Opponents are listed in grid order, pole first, as I specified them:

| # | Mission | Opponents | Opponent cars |
|---|---|---|---|
| 18 | Billy's Challenge | Billy | `'99 911 Carrera 4 (996)` |
| 20 | Team Race 1 | Billy, Frank, Richard, Jeremy, James | `'00 911 Turbo (996)` |
| 23 | Promotion Race | Rolf, Dylan, Parise, Steele, Wingnut | Boxster / Boxster S **Ultra** |
| 29 | Team Race 2 | Billy, Frank, Troll, Peter, Quagmire | `'00 911 Turbo (996)` |
| 32 | Race Team invitation | Darius, Eddie, Ryo, Razor, Kazunori | `'98 911 GT1` **Ultra** (×5) |
| 34 | Ace Challenge | Stephanie | `'00 911 Turbo (996)` **Ultra** |

![Goal times, original game versus the final set. Open circles are the original goal; filled circles are the final goal (blue: lowered, i.e. harder; red: raised).](figures/fd_goal_times_before_after.png)

Notable design decisions:

* **Mission 31 (Race Car Test 2)** now runs on Monaco 1 (reversed) for five laps (the original had three, the Hardy version eight); its briefing picture (`3M08.fsh`) is the diagram that mission 32 used before it moved to Monaco 2.
* **Mission 32 (Race Team invitation)** was moved to **Monaco 2**, which meant redrawing its briefing diagram (`3M09.fsh`): the player drives a 1978 935 with ultra parts against five GT1 Ultra cars over five laps. The name is a hint of a possible future project in which the player joins a race team (see §16.2); I did not build that.
* **Mission 34 (Ace Challenge)** gives the bonus 996 Turbo (id 223) but **stepped down one level** in its upgrades. My first version stepped the tyres down to a part this car could not use; the fix was to keep the stock tyre part (id 696).
* **Mission 33** is the only fixed-paint race: white body, black livery, package 7, number 99.
* An experimental variant of mission 34 (a tuned 1950 356 1100 Coupé against five stock GT1s, **`8FD v5.sav` only**) was made without touching the defaults.

## 12.8 Paint, livery and race number

I set the body colour, the livery package and the race number of the race missions to the game's *random* values so that no two runs look the same, and checked the other race missions as well as 32 and 34. Whether each field really re-rolls every race in play (rather than once per profile) is **to be confirmed**.

## 12.9 Cones, police and the missions I did not change

* **Cone mass.** The mission mods made cones heavier; the animation definition file `animdefs.txt` held a cone mass of 120. I restored the game's value (**20**) and kept the original size (100 %) for all cones; two mods had used 70 % cones in missions 22 and 30, which I also returned to 100 %. (The three versions of the file are kept as `animdefs_before_fix_mass120.txt`, `animdefs_install.txt` and `animdefs_vanilla_mass20.txt`.)
* **Mission 14** (Car Delivery 3) is **deliberately not changed yet**: goal time 300 s → 270 s (record offset +194) and more police (the `.cop` file of the castle track: a u32 count followed by 5 × u32 per entry `[1, position, 0, 1, 1]`; vanilla castle has 13 entries, my current file 34 spaced 200 apart, with six gaps that could be filled). The engine's maximum number of police entries is not known, which is why I did not just add them.

## 12.10 Text, defaults and process

* **Text.** Titles, briefings and the pass and fail quotes all live in two language files and were rewritten; this is its own chapter (§14.2).
* **Defaults.** A new profile starts from a template: the mission records in `nfs5.fac` and the save template `XXDefXX.sav`. I wrote the final set into **both** (each record at `13 + 240·(m−1)` in the save; all missions incomplete), so new profiles get it. Old Factory Driver saves keep their own copy of the records, so they must be deleted or recreated to see the new set. My assistant's file access could not delete files, so removing old saves is a manual step for me; the ones it could move went to a backup folder.
* **Process.** The set was built in about a dozen numbered builds (`fd_v3` … `fd_v12`, then `fd_final`) in a single day. Each build was a script run on the previous installed state, wrote a `backup/` folder of everything it replaced and a `new/` folder of everything it produced, and was installed only after I checked that the records were consistent with the car and part tables. After each build I played, and the next build was driven by my comments. The finished set was accepted by me at the end of the day.

**Status.** The set is installed and I accepted it after play-testing the earlier builds. The last edits (the grids of missions 20, 23 and 29 and the randomised paint) were applied after that and are **to be confirmed** in play, together with the other hypotheses flagged above (grid order, randomness of paint).

# 13. New tracks

**Motivation.** I wanted to drive a particular real mountain road in this game. Building a track from nothing requires meshes, textures, collision, AI lines and physics data in formats I did not know; the cheaper route is to **reuse an existing track as a donor and bend it along a new path**. The tracks I ended up with are *Nagao Pass* and *Mt. Akina* (Japanese touge roads) and *Pikes Peak*, added as three new slots after Corsica in the track list.

## 13.1 Reference material and why GPS replaced it

My first plan was to port tracks from games of the same era whose geometry I owned: **Gran Turismo 2** (PS1) for Pikes Peak and **Battle Gear 2** (PS2; EU: *Tokyo Road Race*) for the touge courses.

* **GT2.** The disc volume (`GT2.VOL`, a `GTFS` container) stores 2048-byte-aligned, mostly gzip-compressed files whose original names are in the gzip header. `vol.py` lists and decompresses them. The Pikes Peak files (`pikes`, `pikes_rev`, `pikes_2p`, `pikes_2p_rev`, `L_pikes_climb`, `L_pikes_down`) hold geometry (`.tro`, magic `GT-PS`, ~330 KB), texture pages (`.trp`) and a palette/TIM (`.tim`); `*.dgf` files hold AI driving lines I did not need for a player-only track. `tro.py` parses the chunk and shape tables so the road centre-line can be recovered.
* **BG2.** Each course has a `.po` file (a plain array of float3 road points; easy) and a PS2 model file. I wrote a parser for the PS2 **VIF packet** stream (`vif.py`, `load.py`): 288 rows describing 287 chunks of geometry batches. **It failed**: decoded positions did not line up with the road path (a coarse ±1900 m grid, values saturating at ±2032 m), so either per-chunk decoding is needed or this is a coarse terrain/LOD layer, and the road is elsewhere. I stopped; the `.po` centre-lines were enough for layout. The failed investigation is written up in §16.

I then asked which BG2 course corresponded to which real road. I traced the real roads from my own map screenshots (`trace2.py`: pixel mask → path), resampled both, and searched for the best-fit window and mirroring (`fit.py`). Overlay errors were 16 % (Nagao), 11 % (Haruna) and 25 % (Pikes Peak, where the mirror/reverse flags were needed). My own corrections then fixed which course is which: Pyrenees is the foothills slot; "Haruna New" is not Haruna; R15 resembles Nagao more than R08; Japanese touge layouts should be mirrored; Nagao should start at 35°17′18.8″N 138°58′17.0″E heading south.

The decisive improvement was to stop using the PS2 layouts at all and build from the **real-world roads**. I drew each route in Google Maps and converted it to GPX with *mapstogpx.com*; `gp.py` converts latitude/longitude into a local metric frame (x east, z north) and I smooth it with a 1-D Gaussian filter. The GPX files are in `gpx/`.

![Game centre-lines and height profiles of the three built tracks, with the GPS-derived length/elevation comparison in each title](figures/track_centrelines_vs_real.png)

![Real traced road (left), game centre-line (middle) and best-fit overlay (right) for the three roads, from the BG2-layout stage](figures/real_trace_vs_game_route.png)

## 13.2 The warp pipeline

The key idea in `slot_common.py` / `build_slot_crp.py`:

1. Extract the donor track's **centre-line** `C` (a path with arc-length `s`) from its road meshes (`RD####C`).
2. Define the **new path** `P` from the GPX route, with a height profile.
3. For every vertex `p` of every mesh in the donor track, compute `(s, d, dy)`: its arc-length position along `C`, its signed lateral offset from `C` and its height above `C`.
4. Move it to `P(s′) + n(s′)·d′ + dy`, where `s′ = KS·(s − SA)` rescales length, `n` is the new path's normal and `d′` is the lateral offset after soft limiting.

```python
def f_lat(e, lim=12.0, soft=0.25):       # compress lateral offsets beyond 12 m
    a = np.abs(e); return np.sign(e)*np.where(a<=lim, a, lim+soft*(a-lim))

def warp_pts(p):
    s, d, dy = C.project(p)               # donor-space coordinates
    s2 = KS*(s-SA); d2 = f_lat(K*d)
    pos, t, n = P.at(s2)                  # point and normal on the new path
    return np.stack([pos[:,0]+n[:,0]*d2, pos[:,1]+K*dy, pos[:,2]+n[:,1]*d2], -1)
```

Practical refinements, each added after seeing a defect:

* **Window-limited projection and an inner-curve cap** (`warp_win`): a vertex far to the *inside* of a tight bend would end up on the other side of the new road, so offsets on the inner side are limited to `0.7 R` with a `tanh` roll-off (R = local radius of curvature).
* **Collapse of far and duplicate objects:** meshes that belong to the donor's *other* road ribbons (alternate routes) or lie on non-primary strips are collapsed to a single point, so no stray scenery floats in the new landscape.
* **Triangle clean-up** (`tri_clean.py`): after warping, long stretched triangles are removed where an edge becomes several times its original length.
* **Simulation and visibility data:** `SimD` (physics surface data) records that sit on non-primary ribbons (or beyond the main road) are *parked* far below the map (y = −800 m) and the `Vis ` data moved; otherwise the game thinks the car is off the road. The **minimap spike** bug (a stray line to the origin) was caused by one collapsed segment and fixed.
* **Side files** are warped with the same function: scene files (`build_slot_misc.py` warps triggers, geometry and audio/camera positions), `.edg` collision edges, `.key` and the `.cop` police files. `canyon_st210.scn` (an FD scene) was missed (§16).
* **Textures and sky:** `build_sky2.py` / `build_tex2.py` edit the `.fsh` archives (`fshlib.py`) to recolour the sky darker; `rp_enc.py` is a RefPack **encoder** (literal-only mode), enough to re-pack a modified `.crp` the game will decompress.

**Elevation.** A GPX route from a map provider has no elevation, so I used a linear ramp between two assumed end heights (`ELEV0`, `ELEV1`): Nagao 850 → 520 m, Haruna 980 → 680 m, Pikes Peak a relative 100 → 1,540 m. These are placeholders; real elevation profiles are future work. The final game lengths are ≈10.7 km (Nagao, −438 m), ≈9.3 km (Haruna, −742 m, 95 % grade 20 %) and ≈15.9 km for the full Pikes Peak road (the earlier GT2-based Pikes Peak v1 was 7.9 km, +676 m).

## 13.3 Adding the tracks as new slots

A first test used donor slots directly (Nagao replaced Schwarzwald, Haruna replaced Pyrenees, Pikes Peak replaced Corsica); this worked but destroyed three tracks, so I **restored the originals** from backup and added the three builds as **new** tracks. Findings from the track-list code (`FUN_004fb750` prints `"using track %s"` or `"ignoring track %s not found in list"`):

* The track list lives in `nfs5.trk`, 1,192 bytes per record: `track_id`@0, `name_string_id`@4, `crp_name`@8, `art_name`@48, `sp_name`@68, `spsm_name`@88, then eight best-time entries from `0x1b0` (0x4c bytes each; an unset time is 359999). A track appears only if `<crp_name>.crp` exists.
* I appended three records cloned from the donors with best times zeroed: `nagao` (id 15), `akina` (id 17), `pikespeak` (id 19) — ids non-consecutive like the originals (8–34). The file went from 15 to 18 records (21,456 bytes).
* **The game keeps a working copy** in `SaveData\nfs5.trk` (it holds best times), copied from `FEData\Data` only when missing, so both files must be changed.
* Track names are string ids in `festrings.loc`: long names 316–318 ("Nagao Pass", "Mt. Akina", "Pikes Peak") and **short** names at *long id + 40* (356–358). Without the short names the track drop-down showed **"Not Found"**; adding them fixed it (**confirmed**). This relation (300–315 → 340–355) was found by comparing existing records, not from the code.
* Per-track files: `GameData\Track\<name>.*` (crp, edg, env, fsh, jnc, map, dtx, key files, scn files), `Sky\<name>.*`, `FEData\TrackArt\<name>.fsh` (loading screen) and `Cops\<name>.cop`.

## 13.4 The unsolved problem: `FILE_loadpack`

Selecting each new track shows:

```
FILE_loadpack - unable to unpack file [FILE = \real\cmn\loadpack.c, LINE=146]
```

The decompiled wrapper is tiny:

```c
int FUN_0056e4a0(undefined4 param_1, undefined4 param_2) {
  int iVar1 = FUN_0056e3e0(param_1, param_2);        /* try to unpack */
  if (iVar1 == 0) {
    DAT_005deb74 = "\\real\\cmn\\loadpack.c";
    DAT_005deb78 = 0x92;                              /* = 146, the reported LINE */
    (*(code *)PTR_FUN_005debf0)("FILE_loadpack - unable to unpack file %s\n", param_1);
  }
  return iVar1;
}
```

`0x92 = 146` matches the line in the message, so the message comes from this function and `param_1` is the name of the file that could not be unpacked — but I never captured the printed name (the dialog shows it; I did not record it). My best guess was that the game expected a *loading-screen* file for each track (`TrackArt\<crp>.fsh`) and a cops file, so I added both (cloned from the donors) and that did not resolve it. **Status: unsolved.** The cleanest continuation is (1) read the file name from the dialog; (2) *bisect*: copy the donor's files verbatim under the new name, one category at a time (crp → fsh → sky → cop → art), to see which category triggers the error; (3) check whether my `rp_enc.py` literal-only RefPack output is what the *file* named in the message is (an unpack failure is more likely for a file I re-encoded than for one I copied).

## 13.5 What is still missing from the tracks

Opponents and traffic, a proper Pikes Peak finish line, real elevation, menu pictures of their own (the loading and menu art reuse Schwarzwald, Pyrenees and Corsica), and Factory Driver missions for them. Parked builds are kept in `nagao_gpx`, `haruna_gpx` and `pikes_full` (older: `pikes_peak`, `nagao_v1`, `haruna_v1`, `pikes_gpx`).

# 14. Drivers, text, opponent cars and save files (November 2026)

The Factory Driver rebuild (Chapter 12) and the ultra opponents (§7.5) needed four supporting pieces of work that are not tied to one game mode: the pool of AI drivers, the game's text files, a few extra cars that only opponents drive, and direct editing of save files. This chapter records what I learned about each.

## 14.1 The driver pool (`nfs5.per`)

**What it is.** Every AI opponent is a *driver* record in `nfs5.per` (the "personalities" table): a number, a name, and a handful of floats describing how well and how consistently the driver drives. Tournaments and missions refer to a driver by its **number**.

**Record layout (44 bytes), as far as I decoded it:**

| Offset | Type | Meaning |
|---|---|---|
| +0 | u16 | driver number (the id used by tournaments and missions) |
| +4 | u32 | text id of the driver's name (a string in `festrings.loc`) |
| +0x0C … | 4 + 4 floats | four **skill** values and four **variation** values |

The skills are the quantities I tuned. The four variations are small (typically 0.05) and give the driver a little randomness from race to race.

**Size of the pool.** The game shipped with a small pool; Chapter 6 grew it to 53 so that eight opponents always have enough distinct drivers. In November it became **65 drivers**: 12 more clones, so that each difficulty class has more distinct names. Clones copy a driver's skills; I then changed the skills and the names.

**The CSV I edit.** `drivers.csv` has one row per driver: `driver_number, current_name, skill_score_avg, difficulty_class, skill1..skill4, var1..var4, cloned_from_index, NEW_NAME_(fill_in), final_Name`. I kept the file open in a spreadsheet, filled in names and changed skills there, and a build script wrote the result into `nfs5.per` and the name strings. The three difficulty classes in the final file are:

| Class | Drivers | Average skill range |
|---|---|---|
| 0 (easy) | 23 | 0.30 – 0.585 |
| 1 (medium) | 16 | 0.585 – 0.78 |
| 2 (hard) | 26 | 0.71 – 1.00 |

(The classes overlap slightly because the class is a label I assigned, not a computed band.) **38 of the 65 drivers have a new name**: the original pool contained many duplicates (several drivers called "Ogre", two "Billy"s, two "Frank"s, two "Rolf"s), and I wanted every driver to be distinguishable in a race.

I changed the stats and pushed them into the game **several times** in one day, as I play-tested; because the CSV is the source of truth each push was a single command. The build script (`build_v12.py`) was a scratch script and is not in the repository (§16.3); the table layout above is enough to rebuild it.

**Test.** The renamed drivers show up in races and in the mission grids of Chapter 12 (**confirmed**). Whether the new skill values feel right at each difficulty is a matter of play-testing that I have only done informally.

## 14.2 Text: `festrings.loc` and `hud.loc`

The game keeps its text in two files, both with the same structure: an index (`LOCI`) followed by **seven language blocks** (`LOCL`), cp1252, with strings found by numeric id.

| File | Holds |
|---|---|
| `FEData\Locale\festrings.loc` | menus, tournament titles and descriptions, car and part names, **mission titles and briefings**, driver names |
| `FEData\Locale\hud.loc` | strings shown during a mission, including the **pass and fail quotes** (what the character says when you succeed or fail) |

I edited **English only** (language index 0). The other six tables are real translations of the original text and I left them alone, so a player running another language would see the old text; that is a known limitation, not a bug.

**Mission text.** Each mission has a briefing id (record offset +0; the title is `id + 1`) and a promotion id (+12) in `festrings.loc`, and a block of quote ids in `hud.loc`. The numbering of the quotes differs from mission to mission, so I looked each up rather than guessing: mission 23's pass quotes are 3331 and 3335, mission 34's quotes are 3489 (pass) and 3490/3491 (fail), and mission 32's block starts at 3500.

**Workflow.** Writing 34 briefings that all agree with the new cars, tracks, goal times and opponents is easy to get wrong, so I built a **Jupyter notebook** (`factory_driver_text_v2.ipynb`) that lists, for each mission, the current text beside the facts of the new mission (car, build, course, laps, goal, opponents). I wrote the new text in the notebook cells; a script then wrote the cells into the two `.loc` files through `pu_loc.py`, and I read the missions in the game. (The notebook contains the game's original strings, so it is not part of the repository.) The first notebook missed `hud.loc` completely and so had no quotes: I only discovered the file when I listed what the game folder contained, which is why the second version exists.

**Same-length trap.** An early name-replacement step in my build script sliced the data at the wrong lengths and corrupted the output. The fix was to replace names with a same-length byte replacement where possible and to **round-trip the whole `.loc`** (read, write, compare) before installing, the same rule as for every other table (§2.4).

## 14.3 Opponent-only cars

Factory Driver missions need opponents that are stronger than any car the player can buy, but the car table has a single shared list of cars, and a car that appears there normally also shows up in the dealer, the garage and Evolution eligibility lists. The solution was four **new, hidden cars**:

| Id | Car | Based on |
|---|---|---|
| 203 | '97 Boxster (Ultra) | '97 Boxster |
| 204 | '00 Boxster S (Ultra) | '00 Boxster S |
| 205 | '98 911 GT1 (Ultra) | '98 911 GT1 race version |
| 206 | '00 911 Turbo (996) (Ultra) | '00 911 Turbo (996) |

Each is a **clone** of the normal car's 1,648-byte record, with its *stock* part list (record `+956`: count, then ids from `+958`) replaced by the strongest legal parts for that car (the same `best()` idea as §7.5), and its **class, era and price set to 0** so that no shop, tournament or eligibility rule can reach it. The car table grew from 109 to **113 records**. The new cars appear only where a mission record names them; missions 23, 32 and 34 use them.

Two details from the car record that these edits relied on: the car's **name** string id is at `+2`, and the **allowed-parts list** is a count at `+814` followed by up to 70 ids from `+816`.

## 14.4 Editing save files

A profile is stored in `SaveData\<digit><name>.sav`, plus two small companion files (`<name>1.hud`, `<name>2.hud`). Because several experiments needed a save in a particular state (a rich player, a damaged car, a fully completed career), I learned enough of the format to edit it safely.

**Facts established by experiment** (all by comparing saves before and after a known change in the game):

* A save is a **serialized property tree**, not a fixed struct. Lists are stored as a **count followed by the items**, and the counts are element counts, not byte sizes. Records can therefore change length: the car records in the garage are 2,064 to 2,200 bytes (a 1,648-byte car record plus a variable tail), and any edit that changes a list length must keep the counts consistent.
* The first digit of the file name (`8FD v4.sav`, `3Cars.sav`, `2evo7.sav`, `8evo6.sav`) is **set by the game** and I have not worked out what it encodes; it changes. (I once looked for `8evo7.sav` and the file was `2evo7.sav`, so I now look the profile up by name, not by digit.)
* **Money** is a `u32` stored just before a small `u32` and the two copies of the profile name. In one profile 522 became 10,522 after adding 10,000; in a test garage I raised about 1.02 million to 999,999,999.
* The tournament block near the start of an Evolution save holds the year, the current tournament index, the era and the club flag, and its own copy of the tournament table (§7.1). A completion counter at `+0xD3C` of each tournament record marks it finished, which is how I produced a "career completed" save for testing.
* **Installed parts** of a car in the garage are a count plus a list of part ids inside the car's record, at record offset `+814`; **damage** is kept in the tail of the record as a list of `(part id, float)` pairs.

**Experiment: damage and added parts.** In a copy of a test save (`3Cars - Copy.sav`) I took the GT1 in the garage, set the damage value of **every part** to the maximum I could enter and raised the **body** value to 100; later I installed a **weight-reduction kit and a sway bar** in the same list and damaged them to 100 as well. The game showed the car as damaged afterwards (**confirmed** that the edit takes effect). Three things I did **not** establish: whether a *larger* number means *more* damage (I assumed it does and did not check the displayed percentages against the stored numbers); whether the GT1 accepts a sway bar taken from another car family; and why the game, after I loaded and re-saved the profile, **rewrote the body value to 48.5**: I set it to 100 again, which suggests the game normalises or recomputes it.

**How I found my way around.** My first guess for the position of the installed-parts list was wrong (an assertion in my script caught it). I then found the list by searching for the signature of its count words (`12, 12, 0x145` as three consecutive `u32`) rather than for a fixed offset, because the offset moves with the length of each car record.

**Rules I followed:** edit a copy, never the original; write the original to a backup folder first (`backup_cars_copy`, `backup_evo7_money`); change one thing; and open the result in the game before relying on it. Every save edit in this project was a single, reversible change for that reason.

## 14.5 Process, and what this chapter did *not* establish

* **Verification of "only what I meant to change changed".** After each `pu_tables.py apply`, every output file was compared byte-for-byte with the installed one; only the intended file ever differed. This caught nothing in the end, but the check is cheap and I would run it again.
* **Not established:** the meaning of the first digit of a save name; the direction of the damage numbers; whether a sway bar from another family works on a GT1; whether all four opponent-only cars behave in every possible race (they have been used in missions only); and the effect of the new skill values on race difficulty beyond informal play.

# Part III — Troubleshooting, failures and lessons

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

# Appendices

# Appendix A — Complete byte differences, vanilla → `Porsche_evo7.exe`

260 bytes differ in total (2,129,965 bytes each). File offset = VA − `0x400000`. Groups of adjacent bytes are merged.

| VA | File offset | Before → After | Feature |
|---|---|---|---|
| `0x42acff` | `0x02acff` | `83 → 8f` | HUD name-slot base (constructor) |
| `0x42adb8` | `0x02adb8` | `19 → 14` | HUD slot stride (constructor) |
| `0x42b1b3` | `0x02b1b3` | `83 → 8f` | HUD name-slot base (update) |
| `0x42b54e` | `0x02b54e` | `19 → 14` | HUD slot stride (update) |
| `0x42c0d1` | `0x02c0d1` | `a1 e8 8a 5e → b8 08 00 00` | results: row count constant 8 |
| `0x42c17c` | `0x02c17c` | `3b 35 e8 8a 5e 00 → 83 fe 08 90 90 90` | results: skip places ≥ 9 |
| `0x4679dd`, `0x4679ec`, `0x467f48`, `0x467f57` | `0x0679dd` … | `80 01 → 00 03` | texture heap 24 → 48 MiB |
| `0x4e553c`, `0x4e556f` | `0x0e553c`, `0x0e556f` | `07 → 08` | opponent-count spinner max |
| `0x4ed00f`–`0x4ed013` | `0x0ed00f` | `08 7e 0b b8 08 → 09 7e 0b b8 09` | humans + opponents cap 9 |
| `0x4f1b95` | `0x0f1b95` | `75 5c → 90 90` | gear-ratio panel on every car |
| `0x4f213b` | `0x0f213b` | `cc 33 → 2c 3b` | opponent-car block allocation size |
| `0x4f4e6f` | `0x0f4e6f` | `07 → 08` | slot count (constructor) |
| `0x4f4e8b`… | `0x0f4e8b` | `c8 33 00 00 8b ce c7 86 c4 33 → 28 3b 00 00 8b ce c7 86 24 3b` | pointer fields after the last slot |
| `0x4f5004`, `0x4f520e`, `0x4f54b9` | | `07 → 08` | generator loop counts |
| `0x4f5218`, `0x4f54c9` | | `c8 33 → 28 3b` | pointer-field references |
| `0x4f8173` | `0x0f8173` | `19 → 7f` | used-car lot cap 25 → 127 |
| `0x503bbc` | `0x103bbc` | 50 bytes → `e9 3f df 0a 00` + 45 × `90` | year hook → cave |
| `0x554b5e` | `0x154b5e` | `c0 00 → 00 02` | default heap 12 → 32 MiB |
| `0x5b1b00` | `0x1b1b00` | 81 bytes (zero → code) | year code cave |
| `0x5b7a10` | `0x1b7a10` | 60 dwords → 0 | used-lot skip table cleared |
| `0x5b8674`… | `0x1b8674` | `a4 07 … → a2 07 …` | in-place year table (now unused) |
| `0x5caf10` | `0x1caf10` | 72 bytes (zero → table) | 18-entry year table |
| `0x5db764` | `0x1db764` | `9e → a2` | initial year 1950 → 1954 |

*Note:* the `race_cap_15` patch (`0x502d28`) is applied in `grid9c` but reverted from `evo3` onward (Chapter 5).

# Appendix B — Executable builds

All are 2,129,965 bytes. SHA-256 prefixes (first 16 hex digits):

| File | Hash prefix | Contents |
|---|---|---|
| `Porsche.exe` (vanilla) | `02437ddbf41af86d` | original |
| `Porsche_patch1.exe` | `b9230178b91a8cf5` | race cap 10 → 15 |
| `Porsche_grid10.exe` | `a44f9c0d48efc4ca` | 10-car experiment |
| `Porsche_try10.exe` | `031b1086572846f6` | 10-car attempt (bisect) |
| `Porsche_move12.exe` | `eeee98429155500b` | lists moved to 12 slots (bisect) |
| `Porsche_lists12.exe` | `7d23e6dadcf0ca3f` | 12-slot lists |
| `Porsche_lists9.exe` | `b42ea1bf21035367` | lists moved, 9 slots (works) |
| `Porsche_grid9c.exe` | `9b48721b19a01479` | 9-car grid + HUD + results + race cap 15 |
| `Porsche_evo1.exe` | `b6303218bc11273a` | 18-entry table in `.rdata` (not used in later builds) |
| `Porsche_evo2.exe` | `06233b5a0415d638` | first five years replaced in place (made from `grid9c`) |
| `Porsche_evo3.exe` | `10863376652c5e13` | race cap back to 10 |
| `Porsche_evo4.exe` | `73a93c8d15a2683e` | year by tournaments completed (code cave) |
| `Porsche_evo5.exe` | `1832309067cc750e` | larger heaps |
| `Porsche_evo6.exe` | `4dffa94aa2201dc3` | used-car lot fix |
| `Porsche_evo7.exe` | `e160499f6cf1e54d` | **final**: gear-ratio panel on every car |
| `Porsche_tex1.exe` | `28f3d8048b28ccfc` | texture-heap-only variant (bisect) |

(`evo8` experiments — race number 3 digits, max power in garage — were abandoned and are not listed.)

# Appendix C — Tool reference

| Script | Purpose |
|---|---|
| `exe_patching/pu_patch.py` | Named byte patches with must-match-once checks; `list`, `apply`, `check` |
| `exe_patching/pu_lists.py`, `pu_arrays.py` | Relocate the 11 car-pointer lists (experiment) |
| `exe_patching/scan_*.py`, `find_text.py`, `pe_info.py` | Search the asm dump / PE for patterns, strings, sections |
| `exe_patching/mk_evo*_exe.py` | Build the Evolution exes (assemble cave with NASM, assert bytes) |
| `exe_patching/build_evo7.py` | Run every exe step in order and check each result against Appendix B |
| `data_tables/pu_tables.py` | Cars, tracks, tournaments, drivers ↔ CSV with a round-trip `verify` |
| `data_tables/pu_loc.py` | Read/write `festrings.loc` |
| `data_tables/build_plan2.py` | Generate `nfs5.trn`/`nfs5.car` edits from the Evolution plan |
| `data_tables/best_build2.py` | Strongest legal part set for an opponent car (original tiers; the November "ultra" version, `partslib.py`, was not kept, §7.5) |
| `data_tables/mk_loc_plan2.py` | Allocate and write the plan's strings |
| `data_tables/mk_parts_v15.py`, `validate15.py`, `audit15.py`, `gains2.py` | Generate, validate and audit new parts |
| `ghidra/ExportDecompiled.java`, `DumpAsm.java` | Export all decompiled C and an asm listing |
| `archives/viv_*.py` | BIGF list / extract / pad |
| `archives/crp.py`, `refpack.py` | `.crp` parser and RefPack decompressor |
| `track_pipeline/*` | Warp a donor track along a GPX path (Ch. 13) |
| `gt2_bg2_research/*` | GT2 volume and BG2 VIF experiments (research only) |
| `real_road/*` | GPX loader, map-trace extraction, best-fit overlay |
| `factory_driver/*` | `.scn` parser and writer, arrow/gate generation, mission record builder (round one; the November builders were not kept, §12.6) |
| `docs/build.py` | Build `paper.docx`, `paper.pdf` and `paper.md` from the chapters |

# Appendix D — File-format cheat sheet

See `data_schemas/` for per-file field tables. Record sizes: car 1,648; track 1,192; tournament 3,392; personality 44; mission 240; part 360 bytes. Track record: `track_id`@0, `name_string_id`@4, `crp_name`@8, `bk`@28, `art_name`@48, `sp_name`@68, `spsm_name`@88, best-times from `0x1b0` (0x4c each). Mission: briefing-text@0, promotion-text@12, track@0x20, laps@0x22, direction@0x28, car@112, nparts@114, parts@116 (max 18), colours@0xA0, package@0xBC, race number@0xBE, goal-seconds@194, opponents@212 (5 × driver,car; last is pole), completion@232 (full map in §12.6). Driver (`nfs5.per`): number@0, name-text-id@4, skills and variations (floats) from 0x0C (§14.1). Car (`nfs5.car`): name-string@2, allowed parts count@814 and ids@816, stock parts count@956 and ids@958 (§14.3). Tournament: see §7.1. Save files: §14.4.

# Appendix E — Beginner primer: the assembly and C you need

**Bits, bytes, hex.** A byte is 8 bits, written as two hex digits (`0x7f` = 127). A 32-bit value is four bytes. This game's CPU (x86) is **little-endian**: the number `0x00C00000` is stored in memory as `00 00 C0 00`. When you read bytes in a hex editor you must reverse them. That is why the heap-size patch changes the bytes `c0 00` to `00 02` (not `0x00C0…`).

**Addresses.** The exe is loaded into memory at `0x400000`. A *virtual address* (VA) such as `0x502d28` therefore corresponds to the file offset `0x502d28 − 0x400000 = 0x102d28`. Ghidra shows VAs; a hex editor shows file offsets.

**Registers.** The CPU has a handful of 32-bit scratch variables: `eax, ebx, ecx, edx, esi, edi` (general purpose), `esp` (stack pointer), `ebp` (frame pointer), `eip` (the next instruction). `[0x5db764]` means "the memory at that address" (the current year). `[ecx*4 + 0x5CAF10]` is an array look-up: a table at `0x5CAF10` indexed by `ecx` with 4-byte elements.

**Instructions used in this document.**

| Instruction | Meaning | Opcode bytes |
|---|---|---|
| `mov a, b` | copy | `8b`, `89`, `b8+r` … |
| `cmp a, b` | compare (sets flags) | `3b`, `83 f8 ib` … |
| `jne / je / jl / jg` | jump if not equal / equal / less / greater | `75` / `74` / `7c` / `7f` (short) |
| `jmp` | jump | `eb` (short), `e9` (near) |
| `call` / `ret` | call a function / return | `e8` / `c3` |
| `inc / dec / add` | arithmetic | `40+r` / `48+r` / `83 c0 ib` |
| `nop` | do nothing | `90` |

A **conditional jump** like `jne target` skips code unless two compared values are equal; changing `75 5c` to `90 90` replaces "jump if not equal, 0x5c bytes ahead" with two no-ops, so the code that was being skipped now *always runs*. That is the whole gear-ratio patch.

**An *immediate*** is a number encoded inside the instruction (e.g. `mov eax, 10` is `b8 0a 00 00 00`); changing that number is how a hard-coded limit is changed.

**Functions and the stack.** `call` pushes the return address; arguments are pushed before it (Visual C++ 6, `__stdcall`/`__cdecl`). By convention a function must preserve `esi`/`edi`/`ebx`/`ebp`. My code cave does not save them because the original code overwrites `esi`, `edi`, `ebx` and `ecx` immediately after the hook point (`0x503bee` onward loads them afresh); this was reasoned from the assembly and is confirmed by the build working.

**C you will see in the decompiler.** `*(short *)(p + 0x39c)` means "treat address `p + 0x39c` as a pointer to a 16-bit integer and read it": it is a **struct field at offset 0x39c**. `undefined4` is a 4-byte value Ghidra could not type. `DAT_00691e58` is a global variable at that address; `FUN_00502ba0` is a function at that address. Decompiler output is a *reconstruction*: variable names (`iVar8`) are invented, loops may be re-arranged, and sometimes it is simply wrong, so I always confirm with the assembly.

**Code cave and hook.** A *cave* is unused space in the file where new code can be written. A *hook* overwrites a few bytes at the place you want to change with a `jmp` into the cave; the cave does the new work and jumps back (Chapter 8).

**Data tables.** A "record" is a fixed-size struct stored back to back. A table with record size S and count N has size S×N; the game here derives N from the file size.

# Appendix F — Glossary

**BIGF** – archive container (`.viv`). **Code cave** – unused region used to host new code. **Donor track** – an existing track whose meshes are bent into a new shape. **EAGL / THRASH** – EA's engine and 3D driver layers. **FD** – Factory Driver mode. **GPX** – GPS exchange format. **Hook** – a patched jump into new code. **Immediate** – a constant encoded in an instruction. **NFSPU** – the game. **RefPack** – EA's LZ-style compression. **Round trip** – parse → write → byte-identical file. **VA** – virtual address. **VIF** – PlayStation 2 vector interface packets.

# Appendix G — Screenshots to take (to-do list)

I will add these later.

| # | Chapter | What to capture |
|---|---|---|
| 1 | §2 | Ghidra with `Porsche.exe` open (function list + decompiler pane) |
| 2 | §4 | A chunk file from `export_v1` in an editor, showing the `// ==== FUN_… ====` header |
| 3 | §5 | Tournament screen showing 12 races on the patched exe, and 10 on vanilla (before/after) |
| 4 | §6 | Nine-car start grid; in-race HUD with nine names; the 8-row results board |
| 5 | §6 | Race-setup screen with 8 opponents selected |
| 6 | §7 | Evolution tournament list with the new tournaments and a description screen |
| 7 | §8 | The dealer showing year 1988 twice in a row (Golden Final and bonus) |
| 8 | §9 | The used-car lot with ≫25 cars including 356 and 356A |
| 9 | §11 | The gear-ratio panel on a car that did not have it before |
| 10 | §11 | Parts shop showing a new ultra-tier part and the price ladder |
| 11 | §12 | An FD mission with arrows correctly pointing to gates (before and after) |
| 12 | §13 | Track list showing Nagao Pass, Mt. Akina, Pikes Peak (names and short names) |
| 13 | §13 | The `FILE_loadpack` error dialog **with the file name visible** |
| 14 | §13 | An in-game view of each new track |
| 15 | §2 | Folder view of `C:\re` and the backup folders |
| 16 | §12 | The Factory Driver mission list with the final titles, and one briefing with the new text |
| 17 | §7.5 | An Evolution opponent's parts list showing ultra parts (after the new profile is created) |

# Appendix H — More chapters to come

These will be added after further testing:

* Retest of the `pic16.fsh` memory error with the larger heaps (§10).
* Lap-8 audio and the 9th-place row, if I decide to pursue them.
* Resolution of the `FILE_loadpack` error and the tracks' opponents, traffic, elevation and finish line (§13).
* Play-test of the ultra opponents (§7.5) and prize rebalancing (§7).
* In-play confirmation of mission grid order and random paint (§12.6, §12.8), mission 14 (§12.9), and a possible "race team" mission chain.
* Full-precision confirmation of the parts torque model (§11.5).
* A verified comparison of every community mission file against my final scene files (§12.2).
* Re-creating the November scratch scripts (§16.3) inside the repository.
* Updated Car Parts Editor.

# Appendix I — Credits, licensing and why some files are not included

**Credits.** Game and assets: © Electronic Arts / Porsche AG (2000); the game is not distributed here. Community Factory Driver missions: authors of the nfs2000.de mission pack (their readmes prohibit redistribution). *Car Parts Editor* and the *Factory Driver editor*: third-party tools, not redistributed. Ghidra: NSA Research Directorate (open source). Real-road routes: drawn by me in a map application and converted with mapstogpx.com. Reference geometry: *Gran Turismo 2* (Polyphony Digital / Sony) and *Battle Gear 2* (Taito) from my own discs.

**AI assistance.** I used Claude (Anthropic) throughout. Everything was run, tested and reviewed by me; in particular, all in-game verification is mine. Claude contributed most of the x86 reading and patch construction, much of the Ghidra scripting, and drafts of Python which I iterated on.

**Licence.** My own code, documentation and diagrams are released under the MIT licence (see `LICENSE`). This does not grant any rights to the game or other third-party material.

**Why not include the files?** Game files, extracted assets from other games and mod-author files are copyrighted, and the mod authors explicitly forbid redistribution. Patches are published as *descriptions* (offsets and replacement bytes), which are facts about a file you must own to apply them to, and as scripts that operate on your own copy.
