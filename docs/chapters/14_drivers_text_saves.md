# 14. Drivers, text, opponent cars and save files (November 2026)

The Factory Driver rebuild (Chapter 12) and the ultra opponents (§7.5) needed four supporting pieces of work that are not tied to one game mode: the pool of AI drivers, the game's text files, a few extra cars that only opponents drive, and direct editing of save files. This chapter records what I learned about each.

## 14.1 The driver pool (`nfs5.per`)

**What it is.** Every AI opponent is a *driver* record in `nfs5.per` (the "personalities" table): a number, a name, and a handful of floats describing how well and how consistently the driver drives. Tournaments and missions refer to a driver by its **number**.

**Record layout (44 bytes), as far as I decoded it:**

| Offset | Type | Meaning |
|---|---|---|
| +0 | u16 | driver number (the id used by tournaments and missions) |
| +4 | u32 | text id of the driver's name (a string in `festrings.loc`) |
| +0x0C … | 4 + 4 floats | four **skill** values and four **variation** values |

The skills are the quantities I tuned. The four variations are small (typically 0.05) and give the driver a little randomness from race to race.

**Size of the pool.** The game shipped with a small pool; Chapter 6 grew it to 53 so that eight opponents always have enough distinct drivers. In November it became **65 drivers**: 12 more clones, so that each difficulty class has more distinct names. Clones copy a driver's skills; I then changed the skills and the names.

**The CSV I edit.** `drivers.csv` has one row per driver: `driver_number, current_name, skill_score_avg, difficulty_class, skill1..skill4, var1..var4, cloned_from_index, NEW_NAME_(fill_in), final_Name`. I kept the file open in a spreadsheet, filled in names and changed skills there, and a build script wrote the result into `nfs5.per` and the name strings. The three difficulty classes in the final file are:

| Class | Drivers | Average skill range |
|---|---|---|
| 0 (easy) | 23 | 0.30 – 0.585 |
| 1 (medium) | 16 | 0.585 – 0.78 |
| 2 (hard) | 26 | 0.71 – 1.00 |

(The classes overlap slightly because the class is a label I assigned, not a computed band.) **38 of the 65 drivers have a new name**: the original pool contained many duplicates (several drivers called "Ogre", two "Billy"s, two "Frank"s, two "Rolf"s), and I wanted every driver to be distinguishable in a race.

I changed the stats and pushed them into the game **several times** in one day, as I play-tested; because the CSV is the source of truth each push was a single command. The build script (`build_v12.py`) was a scratch script and is not in the repository (§16.3); the table layout above is enough to rebuild it.

**Test.** The renamed drivers show up in races and in the mission grids of Chapter 12 (**confirmed**). Whether the new skill values feel right at each difficulty is a matter of play-testing that I have only done informally.

## 14.2 Text: `festrings.loc` and `hud.loc`

The game keeps its text in two files, both with the same structure: an index (`LOCI`) followed by **seven language blocks** (`LOCL`), cp1252, with strings found by numeric id.

| File | Holds |
|---|---|
| `FEData\Locale\festrings.loc` | menus, tournament titles and descriptions, car and part names, **mission titles and briefings**, driver names |
| `FEData\Locale\hud.loc` | strings shown during a mission, including the **pass and fail quotes** (what the character says when you succeed or fail) |

I edited **English only** (language index 0). The other six tables are real translations of the original text and I left them alone, so a player running another language would see the old text; that is a known limitation, not a bug.

**Mission text.** Each mission has a briefing id (record offset +0; the title is `id + 1`) and a promotion id (+12) in `festrings.loc`, and a block of quote ids in `hud.loc`. The numbering of the quotes differs from mission to mission, so I looked each up rather than guessing: mission 23's pass quotes are 3331 and 3335, mission 34's quotes are 3489 (pass) and 3490/3491 (fail), and mission 32's block starts at 3500.

**Workflow.** Writing 34 briefings that all agree with the new cars, tracks, goal times and opponents is easy to get wrong, so I built a **Jupyter notebook** (`factory_driver_text_v2.ipynb`) that lists, for each mission, the current text beside the facts of the new mission (car, build, course, laps, goal, opponents). I wrote the new text in the notebook cells; a script then wrote the cells into the two `.loc` files through `pu_loc.py`, and I read the missions in the game. (The notebook contains the game's original strings, so it is not part of the repository.) The first notebook missed `hud.loc` completely and so had no quotes: I only discovered the file when I listed what the game folder contained, which is why the second version exists.

**Same-length trap.** An early name-replacement step in my build script sliced the data at the wrong lengths and corrupted the output. The fix was to replace names with a same-length byte replacement where possible and to **round-trip the whole `.loc`** (read, write, compare) before installing, the same rule as for every other table (§2.4).

## 14.3 Opponent-only cars

Factory Driver missions need opponents that are stronger than any car the player can buy, but the car table has a single shared list of cars, and a car that appears there normally also shows up in the dealer, the garage and Evolution eligibility lists. The solution was four **new, hidden cars**:

| Id | Car | Based on |
|---|---|---|
| 203 | '97 Boxster (Ultra) | '97 Boxster |
| 204 | '00 Boxster S (Ultra) | '00 Boxster S |
| 205 | '98 911 GT1 (Ultra) | '98 911 GT1 race version |
| 206 | '00 911 Turbo (996) (Ultra) | '00 911 Turbo (996) |

Each is a **clone** of the normal car's 1,648-byte record, with its *stock* part list (record `+956`: count, then ids from `+958`) replaced by the strongest legal parts for that car (the same `best()` idea as §7.5), and its **class, era and price set to 0** so that no shop, tournament or eligibility rule can reach it. The car table grew from 109 to **113 records**. The new cars appear only where a mission record names them; missions 23, 32 and 34 use them.

Two details from the car record that these edits relied on: the car's **name** string id is at `+2`, and the **allowed-parts list** is a count at `+814` followed by up to 70 ids from `+816`.

## 14.4 Editing save files

A profile is stored in `SaveData\<digit><name>.sav`, plus two small companion files (`<name>1.hud`, `<name>2.hud`). Because several experiments needed a save in a particular state (a rich player, a damaged car, a fully completed career), I learned enough of the format to edit it safely.

**Facts established by experiment** (all by comparing saves before and after a known change in the game):

* A save is a **serialized property tree**, not a fixed struct. Lists are stored as a **count followed by the items**, and the counts are element counts, not byte sizes. Records can therefore change length: the car records in the garage are 2,064 to 2,200 bytes (a 1,648-byte car record plus a variable tail), and any edit that changes a list length must keep the counts consistent.
* The first digit of the file name (`8FD v4.sav`, `3Cars.sav`, `2evo7.sav`, `8evo6.sav`) is **set by the game** and I have not worked out what it encodes; it changes. (I once looked for `8evo7.sav` and the file was `2evo7.sav`, so I now look the profile up by name, not by digit.)
* **Money** is a `u32` stored just before a small `u32` and the two copies of the profile name. In one profile 522 became 10,522 after adding 10,000; in a test garage I raised about 1.02 million to 999,999,999.
* The tournament block near the start of an Evolution save holds the year, the current tournament index, the era and the club flag, and its own copy of the tournament table (§7.1). A completion counter at `+0xD3C` of each tournament record marks it finished, which is how I produced a "career completed" save for testing.
* **Installed parts** of a car in the garage are a count plus a list of part ids inside the car's record, at record offset `+814`; **damage** is kept in the tail of the record as a list of `(part id, float)` pairs.

**Experiment: damage and added parts.** In a copy of a test save (`3Cars - Copy.sav`) I took the GT1 in the garage, set the damage value of **every part** to the maximum I could enter and raised the **body** value to 100; later I installed a **weight-reduction kit and a sway bar** in the same list and damaged them to 100 as well. The game showed the car as damaged afterwards (**confirmed** that the edit takes effect). Three things I did **not** establish: whether a *larger* number means *more* damage (I assumed it does and did not check the displayed percentages against the stored numbers); whether the GT1 accepts a sway bar taken from another car family; and why the game, after I loaded and re-saved the profile, **rewrote the body value to 48.5**: I set it to 100 again, which suggests the game normalises or recomputes it.

**How I found my way around.** My first guess for the position of the installed-parts list was wrong (an assertion in my script caught it). I then found the list by searching for the signature of its count words (`12, 12, 0x145` as three consecutive `u32`) rather than for a fixed offset, because the offset moves with the length of each car record.

**Rules I followed:** edit a copy, never the original; write the original to a backup folder first (`backup_cars_copy`, `backup_evo7_money`); change one thing; and open the result in the game before relying on it. Every save edit in this project was a single, reversible change for that reason.

## 14.5 Process, and what this chapter did *not* establish

* **Verification of "only what I meant to change changed".** After each `pu_tables.py apply`, every output file was compared byte-for-byte with the installed one; only the intended file ever differed. This caught nothing in the end, but the check is cheap and I would run it again.
* **Not established:** the meaning of the first digit of a save name; the direction of the damage numbers; whether a sway bar from another family works on a GT1; whether all four opponent-only cars behave in every possible race (they have been used in missions only); and the effect of the new skill values on race difficulty beyond informal play.

\newpage
