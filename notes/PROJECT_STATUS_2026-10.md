# Porsche Unleashed mod project - status (23 Oct 2026)

## Best build: Porsche_grid9c.exe
Made from the vanilla exe with `pu_patch.py apply race_cap_15 grid_9 hud_9 results_8rows`.
- 9-car exhibition races (8 opponents) on Beginner, Advanced and Hard: loads, HUD correct, race completes, quitting works.
- Quick knockout with 9 cars / 8 laps tested once, fine.
- Results board shows 8 rows; the car finishing 9th is not drawn (parked, fix only on request).
- race_cap_15 (up to 15 races per tournament) is in the exe; Evolution itself was not retested in this session.
- Known issues, not caused by our patches: finishing lap 9 crashes even in vanilla; a random menu crash in gimme.dll (fault 0x1055e0) also happens in grid9c.

## Data changes (FEData\Data)
- nfs5.per now has 53 drivers (Easy 16, Medium 16, Hard 21). Needed so an 8+ opponent race never runs out of drivers (a pool smaller than the opponent count gives a divide-by-zero crash).
- Editable source: C:\re\tables\csv_v4\personalities.csv. Previous file: C:\re\backup_vanilla\nfs5.per.before_v4. Originals: C:\re\tables\data_orig.

## Tools built (C:\re\scripts)
pu_patch.py (exe patches on copies), pu_tables.py (cars/tracks/tournaments/drivers as CSV), pu_lists.py (moves the per-car lists), DumpAsm.java + run_asm.bat (Ghidra dumps), scan_*.py, find_text.py, viv_*.py.

## Beyond 9 cars: what we learned (stopped here)
- The engine keeps 11 lists of 9 car pointers (plus a 16-byte-per-entry sorted table) in one block of globals, each list with its own count variable. pu_lists.py can move all of them; with 9 slots per list this is proven to work (Porsche_lists9.exe and the bisect builds).
- With 12 slots per list the game crashes ~9.5 s into a race (0x4A9817). The sound code reads list A past its end, which in the original silently runs into list B.
- A 10-car build also crashed at race load in a file lookup (era%d.fsh, 0x4A4C94) and several other 9-slot structures (HUD, results, front-end arrays) would still need work. Judged not worth the effort for now.
- Everything needed to restart is in pu_lists.py and the notes above.

## Parked
9th-place results row; laps above 8 (lap-9 crash, missing lap audio); more than 8 opponents; real driver names (Mazepin, Timo) via festrings.loc; 9th-place speech.

## Next candidates (rough order)
1. Factory Driver missions (nfs5.fac, 240-byte records, raw only so far) - data-driven.
2. Evolution mode (nfs5.trn, 3392-byte records, partly decoded; the 7 opponent blocks limit Evolution to 7 opponents).
3. Driver names and in-game text (festrings.loc).
4. Custom grid in quick race (needs menu work in the exe; harder).
5. New tracks and cars (.crp/.fsh formats; research needed; hardest).

## Housekeeping
Can be deleted from C:\re\NFSPU: Porsche_copy.exe, Porsche_p1.exe, Porsche_grid9.exe, Porsche_grid9b.exe, Porsche_patch1.exe, Porsche_grid10.exe, Porsche_move12.exe, Porsche_lists12.exe, Porsche_lists9.exe, Porsche_bis_*.exe, Porsche_try10.exe. Keep Porsche_grid9c.exe and C:\re\backup_vanilla.

## Next project (agreed 23 Oct): Evolution overhaul, still 8 drivers per race
Goals: more tournaments; edit race order and track choices; edit timeline progression; which cars can be bought when, and their eligibility; give opponent cars the best performance parts so they are as hard as possible.
Plan: (1) map every field of a tournament record in nfs5.trn (3392 bytes; compare records, change one field at a time and watch the game); (2) find how opponent cars and their parts are stored (the 7 opponent blocks; parts table nfs5.prt, 360 bytes/record, still raw); (3) car purchase timing and eligibility from cars.csv / the tournament records; (4) CSV workflow through pu_tables.py. Use a fresh profile for tests: changing tournament count or order may break existing saves.

## v15 (2026-10-27): price-ordered tiers for all groups + ultra tier
- User feedback on v14: cars faster/handle better; new top-tier parts were cheaper than mid-tier -> fixed. Original part prices untouched; new part prices come from the tier ladder, checked against the exe's year-inflation table (VA 0x5ba4a4: displayed price = base x (1 + cumulative % over years since part year/100)).
- Shop gate confirmed in exe (VA ~0x517da9): a part is listed only if part.year <= game year. Car allowed lists are already one part per subcategory per car (no duplicates to prune).
- Carbon fibre panels for the 356 now carry year 1991. 356 gets supercharger Stage 1-4 (Judson-style), no turbo.
- All groups extended with missing ladder tiers (not gearbox, sway bars, panels, aero, rims). Race cars: no lower tiers where the professional part is standard.
- Ultra parts (new sort codes, odd numbers 5003-5139; strings 5xxx and +500 added to festrings.loc): Prototype Intake System, Ultralight Flywheel, Racing Performance Exhaust System, Enhanced Big Bore Throttle Body, Twin-Turbo Stage 3/4, Turbo Stage 5, Supercharger Stage 5, 75%/100% Larger Intercooler, Race Spec ECU, Super-High Flow Fuel Injector, Prototype Brake Package, Ultra Transmission Quick Shifter, Prototype Racing Springs/Shocks, Toughened Sway Bar, Stage 1-4 Weight Reduction Kit, Soft Slicks, Super Soft Slicks.
- Hard limit: the allowed-part list holds 70 ids per car. 964/993/996 cars start at 57-61, so lower-priority ultras are dropped there (see car_summary_v15.csv). Options pending with the user.
- Tyre data: grip multipliers at part +192/+196 (stock 1.0; rain 1.5-2.0; slick 1.3-2.0, in 964/993/996 slicks < rain).
- Files: C:\re\scripts\mk_parts_v15.py (+audit15.py, validate15.py, gains2.py), tables new_parts_v15.csv / car_summary_v15.csv, save 8evo6end4.sav, backups in C:\re\backup_prev (nfs5_v14.prt/.car, festrings_v12.loc).
