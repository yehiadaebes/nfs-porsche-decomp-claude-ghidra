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

\newpage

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

\newpage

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
