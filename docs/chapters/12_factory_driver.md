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

![Gate order and arrow placement for missions 1, 2 and 11 (plan view)](../figures/fd_gate_layouts_m1_m2_m11.png){ width=45% }

![Mission 3: the road-section mission, gates and the end arrow](../figures/fd_m3_gate_plot.png){ width=85% }

## 12.4 Troubleshooting

* My edited `skidpad_st17.scn` (11,201 bytes) was replaced, at my request, by the mod author's original from the zip (11,080 bytes, md5 `96bf39e8…`); the edited one is backed up as `skidpad_st17_before_restore.scn`.
* `canyon_st12/19/111` and `foothills_st25/27` are the FD versions, so when I temporarily replaced the Corsica and Pyrenees tracks for the new-track tests I had to **restore the originals but keep the FD scene files**.
* An unresolved item: `canyon_st210.scn` was never rescaled (§16).

## 12.5 Tests, status and what is open

In this first round I played the first 30 missions and wrote notes on each; the last four were untested. Round two (§12.6) rebuilt the whole set again and is the state described in the rest of the paper. Open: arrow placement is acceptable but not perfect on some missions; the mission pictures and descriptions in the front end still show the originals (they are game art and strings; updating them is parked).

**Reproduce.** Take a vanilla `nfs5.fac`, apply per-mission edits through `pu_tables.py dump/poke` or rebuild with `fd_rec.py`; edit scene files with `fdlib.py`; test in a copy of the game with a profile whose missions are unlocked (or edit the save with `FUN_0051b1a0`-style completion flags as above).

\newpage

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

![Goal times, original game versus the final set. Open circles are the original goal; filled circles are the final goal (blue: lowered, i.e. harder; red: raised).](../figures/fd_goal_times_before_after.png){ width=95% }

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

\newpage
