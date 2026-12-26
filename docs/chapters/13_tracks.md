# 13. New tracks

**Motivation.** I wanted to drive a particular real mountain road in this game. Building a track from nothing requires meshes, textures, collision, AI lines and physics data in formats I did not know; the cheaper route is to **reuse an existing track as a donor and bend it along a new path**. The tracks I ended up with are *Nagao Pass* and *Mt. Akina* (Japanese touge roads) and *Pikes Peak*, added as three new slots after Corsica in the track list.

## 13.1 Reference material and why GPS replaced it

My first plan was to port tracks from games of the same era whose geometry I owned: **Gran Turismo 2** (PS1) for Pikes Peak and **Battle Gear 2** (PS2; EU: *Tokyo Road Race*) for the touge courses.

* **GT2.** The disc volume (`GT2.VOL`, a `GTFS` container) stores 2048-byte-aligned, mostly gzip-compressed files whose original names are in the gzip header. `vol.py` lists and decompresses them. The Pikes Peak files (`pikes`, `pikes_rev`, `pikes_2p`, `pikes_2p_rev`, `L_pikes_climb`, `L_pikes_down`) hold geometry (`.tro`, magic `GT-PS`, ~330 KB), texture pages (`.trp`) and a palette/TIM (`.tim`); `*.dgf` files hold AI driving lines I did not need for a player-only track. `tro.py` parses the chunk and shape tables so the road centre-line can be recovered.
* **BG2.** Each course has a `.po` file (a plain array of float3 road points; easy) and a PS2 model file. I wrote a parser for the PS2 **VIF packet** stream (`vif.py`, `load.py`): 288 rows describing 287 chunks of geometry batches. **It failed**: decoded positions did not line up with the road path (a coarse ±1900 m grid, values saturating at ±2032 m), so either per-chunk decoding is needed or this is a coarse terrain/LOD layer, and the road is elsewhere. I stopped; the `.po` centre-lines were enough for layout. The failed investigation is written up in §16.

I then asked which BG2 course corresponded to which real road. I traced the real roads from my own map screenshots (`trace2.py`: pixel mask → path), resampled both, and searched for the best-fit window and mirroring (`fit.py`). Overlay errors were 16 % (Nagao), 11 % (Haruna) and 25 % (Pikes Peak, where the mirror/reverse flags were needed). My own corrections then fixed which course is which: Pyrenees is the foothills slot; "Haruna New" is not Haruna; R15 resembles Nagao more than R08; Japanese touge layouts should be mirrored; Nagao should start at 35°17′18.8″N 138°58′17.0″E heading south.

The decisive improvement was to stop using the PS2 layouts at all and build from the **real-world roads**. I drew each route in Google Maps and converted it to GPX with *mapstogpx.com*; `gp.py` converts latitude/longitude into a local metric frame (x east, z north) and I smooth it with a 1-D Gaussian filter. The GPX files are in `gpx/`.

![Game centre-lines and height profiles of the three built tracks, with the GPS-derived length/elevation comparison in each title](../figures/track_centrelines_vs_real.png){ width=95% }

![Real traced road (left), game centre-line (middle) and best-fit overlay (right) for the three roads, from the BG2-layout stage](../figures/real_trace_vs_game_route.png){ width=95% }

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

\newpage
