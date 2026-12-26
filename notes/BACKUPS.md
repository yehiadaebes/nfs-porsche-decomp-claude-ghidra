# Backup policy and index (C:\re\notes\BACKUPS.md)
Rule: before any change to a core game file, copy the original into a backup folder under C:\re and never overwrite that copy.
Existing backups:
- C:\re\backup_vanilla  : original game files (vanilla)
- C:\re\backup_prev     : files before earlier edits
- C:\re\backup_fd_v2    : files before the Factory Driver mission edits
- C:\re\backup_canyon   : original Corsica ("canyon") track files + Sky_Canyon.fsh (original sky)
Parked work:
- C:\re\pikes_peak      : finished Pikes Peak v1 build (copy over GameData\Track to use it in the Corsica slot) + build scripts
State of the game folder (2026-11-03): Corsica restored to original files; canyon_st12/st19/st111.scn are the Factory Driver versions (not the vanilla ones).
Next backup folders to create before touching files: C:\re\backup_schwarz (forest track originals) for the Nagao test.

## 2026-11-04 new track slots
- C:\re\backup_newslots : FEData\Data\nfs5.trk, FEData\Locale\festrings.loc, SaveData\nfs5.trk as they were before the change (15 tracks).
- forest / foothills / canyon restored to originals (Schwarzwald, Pyrenees, Corsica; FD scn versions kept). Modded builds parked in C:\re\nagao_gpx, haruna_gpx, pikes_full.
- New slots after Corsica: nagao (id 15, string 316 "Nagao Pass"), akina (id 17, 317 "Mt. Akina"), pikespeak (id 19, 318 "Pikes Peak"). Sky files are Sky\<crp name>.*; menu art reuses Forest/Foothills/canyon art.
- To undo: restore the 3 files from backup_newslots and delete nagao*/akina*/pikespeak* in GameData\Track and Sky.

## Added 2026-11 (Factory Driver round two, Evolution ultra opponents, saves)
- C:\re\backup_fd_v3_prev … backup_fd_v12_prev, backup_fd_final_prev : everything each Factory Driver build replaced (one folder per build, never overwritten)
- C:\re\backup_fd_saves_removed : old Factory Driver saves moved aside
- C:\re\backup_cars_copy : `3Cars - Copy.sav` before the garage/damage/money experiments
- C:\re\backup_evo_ultra_prev : `nfs5.trn` before the ultra-opponent build (§7.5 of the paper)
- C:\re\backup_evo7_money : `2evo7.sav` before the money edit
- C:\re\tables\tournaments_ultra.csv : the CSV that produced the ultra-opponent `nfs5.trn`

