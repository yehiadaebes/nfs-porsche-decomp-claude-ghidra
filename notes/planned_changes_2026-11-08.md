# Planned changes (noted 8 Nov 2026) - NOT applied yet

1. Mission 14 goal time: 300 s -> 270 s
   - nfs5.fac (FEData\Data), record index 13, offset +194 (u16). Also embedded copy in saves.
2. Mission 14 police density (castle_st21, GameData\Track\Cops\castle.cop, b86=2)
   - .cop format: u32 count, then count x 5 u32 [1, position, 0, 1 (or 0xFFFFFFFF), 1].
   - Vanilla castle: 13 entries. Current: 34 entries, spaced 200 apart (100..1500, 2500..3100, 3700..7900).
   - Gaps that could be filled: 1700,1900,2100,2300, 3300,3500 (+6 entries -> 40).
   - Engine's hard cap on entries not yet found.
