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

\newpage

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

\newpage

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

\newpage

# 10. Memory heaps and the `pic16.fsh` error

**Symptom.** An intermittent memory error mentioning `pic16.fsh` when loading some screens.

**Hypothesis.** The game's own heaps are too small for the data it now loads (more cars and parts, bigger tables). The engine's file loader (`FILE_load`) allocates from a heap created with `VirtualAlloc` by `FUN_00553fc0`; the default size is `0xC00000` (12 MiB) at `0x554b5b`, and the texture heap is `0x1800000` (24 MiB) at `0x4679da`, `0x4679e9`, `0x467f45`, `0x467f54`.

**Patch (`evo5`).**

| VA | Before | After | Meaning |
|---|---|---|---|
| `0x554b5c` (dword) | `0x00C00000` | `0x02000000` | default heap 12 → 32 MiB |
| `0x4679db`, `0x4679ea`, `0x467f46`, `0x467f55` (dwords) | `0x01800000` | `0x03000000` | texture heap 24 → 48 MiB |

**Status.** Applied in the final exe. Because the error was intermittent I could not prove cause and effect; **retest is pending** ("to be confirmed"). A texture-heap-only variant (`tex1`) also exists as a bisect build.

\newpage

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

\newpage
