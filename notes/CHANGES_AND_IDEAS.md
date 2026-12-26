# Porsche Unleashed mod project: every change so far, and open ideas (2026-11-04)

## A. Factory Driver (FD)
- Installed community mission mods (C:\re\missions, 20 zips from nfs2000.de): rewritten missions in `FEData\Data\nfs5.fac` (240-byte records, 34 missions), plus changed mission scenery files in `GameData\Track`: autobahn_st14, canyon_st12/19/111, castle_st21, coastal_st16, farmland_st15, foothills_st25/27, industrial_st18/23, the skidpad_st* files, animdefs.txt, Cops\castle.cop, Cops\coastal.cop.
- First 30 missions tested by you; notes written. Test saves: 8FDStart, 8FDTest, XXDefXX.
- Backups: C:\re\backup_fd_v2 and the FD copies in fd_mod3.
- Open: arrow placement on some missions, mission images and descriptions, the last missions untested.

## B. New tracks (this week)
- Pikes Peak v1 (GT2 data) built first in the Corsica slot, then Nagao and Haruna built over Schwarzwald and Pyrenees from BG2 layouts, then rebuilt on your real-road GPX files (nagao_pass, haruna, pikes_peak_full). Minimap spike fixed; Pikes full road ~15.9 km.
- 2026-11-04: originals restored (Schwarzwald, Pyrenees, Corsica; FD scn kept). Three new slots after Corsica: nagao (id 15, "Nagao Pass"), akina (id 17, "Mt. Akina"), pikespeak (id 19, "Pikes Peak"): nfs5.trk (FEData + SaveData), festrings.loc, GameData\Track files, Sky files, TrackArt\<name>.fsh, Cops\<name>.cop.
- Backups: backup_canyon, backup_slots, backup_newslots. Parked builds: nagao_gpx, haruna_gpx, pikes_full (+ older pikes_peak, nagao_v1, haruna_v1, pikes_gpx).
- Open: loadpack error on the new tracks (see chat), real elevation (GPX has none, heights assumed), opponents and traffic, Pikes finish line, canyon_st210.scn not rescaled, own menu pictures, mission files.

## C. Evolution, exe, data (Oct 2026)
- Exes: grid9c (9-car races, HUD, 8 result rows, race cap 15), evo4 (year by tournaments completed), evo5 (bigger heaps for the pic16.fsh error), evo6 (used-car lot 127, no random skips), evo7 (gear-ratio panel on every car).
- Data: nfs5.per 53 drivers; nfs5.trn 35 tournaments (v12 plan, 8 drivers, difficulty 1, prizes rescaled); nfs5.car year/until changes and 996 engine parts for the Boxster; nfs5.prt parts v14/v15 (ultra tiers, new strings 5xxx); festrings.loc with your descriptions.
- Tools: pu_tables.py, pu_loc.py, pu_patch.py, pu_lists.py, build_plan2.py, mk_evo*_exe.py.

## D. Parked / ideas
- Exe: 9th-place results row, laps above 8 (lap 9 crash in vanilla), more than 8 opponents, custom quick-race grid.
- Evolution: reward rebalance (911 Cup and Classic Final pay less than 356B Competition), rebuild opponents, confirm part torque adds or multiplies, genuine new parts for Boxster and 356, 70-part limit per car.
- Tools: update the Car Parts Editor for the final exe and save format.
- Bugs: lap 8 audio (vanilla too), gimme.dll menu crash, pic16.fsh memory error (retest).
- Content: new driver names, FD mission images/text, more tracks (other Pikes Peak variants), tidy-up and delete old exes (archive_old_exes.bat).

## E. November 2026 (after the 4 Nov snapshot)
- Factory Driver round two (paper Ch. 12.6–12.10): all 34 missions rebuilt and finalised as the default for new profiles (`nfs5.fac` + `XXDefXX.sav`); mission 32 moved to Monaco 2 with a redrawn briefing diagram; races use five opponents with chosen grids; random paint, livery and race number; cone mass restored to 20.
- Four hidden opponent-only cars (ids 203–206, `nfs5.car` 109 → 113 records).
- Driver pool: 65 drivers (was 53), 38 renamed, skills edited from `drivers.csv` (paper §14.1).
- Text: briefings, titles and pass/fail quotes rewritten in `festrings.loc` and `hud.loc`, English only (paper §14.2).
- Evolution: all 245 opponent builds in `nfs5.trn` replaced by ultra-part builds (paper §7.5); needs a new profile.
- Save experiments: garage damage and parts edit, money edits (paper §14.4).
- Still open: mission 14 (goal 270 s, more police); a possible "race team" mission chain; in-play confirmation of grid order and random paint; play-test of the ultra opponents; prize rebalancing.

