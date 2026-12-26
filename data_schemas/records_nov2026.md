# Record maps added in November 2026

Offsets are from the start of the record. "Confirmed" means observed in the running game; everything else is read from the data and the loader code. Paper chapters in brackets.

## Factory Driver mission record (`nfs5.fac`, 240 bytes; 34 per file) [§12.6]
| Offset | Type | Meaning |
|---|---|---|
| +0 | u32 | briefing text id (title = id + 1) |
| +12 | u32 | promotion text id |
| +0x20 | u16 | track id |
| +0x22 | u16 | laps |
| +0x28 | u16 | direction (2 = reversed) |
| +0x54 / +0x56 | u8 | traffic mode / police flag |
| +112 | u16 | player car id |
| +114 | u16 | part count |
| +116 | u16[<=18] | part ids |
| +0xA0 / +0xA4 / +0xA8 | 4 bytes | colour: flag, R, G, B (+0xB0: second colour) |
| +0xBC | i16 | livery package |
| +0xBE | i16 | race number (-1 in most records) |
| +194 | u16 | goal time (s) |
| +212..+231 | 5 x (u16 driver, u16 car) | opponents; the last stored entry starts on pole (to be confirmed) |
| +232 | u16 | completion (0 = not completed) |

Track ids: 8 coastal, 9 forest, 10 foothills, 11 alps, 12 autobahn, 13 castle, 14 farmland, 16 industrial, 18 Monaco 1, 25 Monaco 2, 26 Monaco 3, 29 Monaco 4, 30 Monaco 5, 32 skid pad, 34 canyon (Corsica).

In a save and in `XXDefXX.sav`: `Missions\0`, u32 `0x1fe0` (= 34 x 240), then the records, record *m* at `13 + 240*(m-1)`.

Scene files: `<track>_st<N><M>.scn`; mission 1 -> stage 1; missions 2-13 -> stage 1, index m-1; 14-23 -> stage 2, index m-13; 24-30 -> stage 3, index m-23. Briefing pictures: `FEData\Factory\<stage>M<nn>.fsh` (missions 24-32 = `3M01`..`3M09`).

## Driver record (`nfs5.per`, 44 bytes; 65 drivers) [§14.1]
| Offset | Type | Meaning |
|---|---|---|
| +0 | u16 | driver number |
| +4 | u32 | name text id |
| +0x0C.. | 4+4 floats | four skills, four variations |

## Car record (`nfs5.car`, 1,648 bytes; 113 records) - fields used [§14.3]
| Offset | Meaning |
|---|---|
| +2 | name string id |
| +814 / +816 | allowed-parts count (<=70) / ids |
| +956 / +958 | stock-parts count / ids |

Hidden opponent-only cars: ids 203-206 (clones of the Boxster, Boxster S, GT1 and 996 Turbo; class, era and price 0).

## Evolution tournament opponent columns (`nfs5.trn`) [§7.1, §7.5]
Seven opponent blocks of 88 bytes from +280; each holds driver, car, parts (**at most 20**), colour r/g/b.

## Save files [§14.4]
Serialized property tree: lists are a count followed by items; garage car records are 2,064-2,200 bytes (1,648-byte car record + variable tail); installed-parts list at record +814; damage list `(part id, f32)` in the tail; money is a u32 before a small u32 and the two copies of the profile name; Evolution saves hold their own copy of the tournament table; the first digit of the file name is set by the game (meaning unknown).

## Text files [§14.2]
`festrings.loc` and `hud.loc`: index (`LOCI`) + seven language blocks (`LOCL`), cp1252, string id lookup. Only English (index 0) was edited.
