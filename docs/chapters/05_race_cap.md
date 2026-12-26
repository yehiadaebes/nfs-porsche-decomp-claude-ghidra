# Part II — Changes {.part}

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

\newpage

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

\newpage
