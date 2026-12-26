# Reverse engineering Need for Speed: Porsche Unleashed

I took apart a closed-source PC game from 2000, worked out how its code and data files work, and used that to change it. The project covers decompiling with Ghidra, decoding undocumented file formats with Python, and patching the program byte by byte.

![Goal times for the 34 rebuilt missions, original game against my final version](docs/figures/fd_goal_times_before_after.png)

## What I changed

| Change | Result |
| --- | --- |
| **Bigger races** | 9 cars on the grid. The original game stops at 8 |
| **Career mode** | 35 tournaments rebuilt from a plan, with new year-by-year progression |
| **Car parts** | 521 new parts, and gear-ratio tuning on every car |
| **Missions** | All 34 driving missions rebuilt |
| **New tracks** | 3 mountain roads made from real GPS routes. **They don't load yet from their own menu slots** ([details](docs/paper.md#134-the-unsolved-problem-file_loadpack)) |

The final program differs from the original by only **260 bytes**. Most changes were made in the data files, because the biggest finding was that the game reads almost all its content from them.

## How I did it

```mermaid
flowchart LR
    A[1. Decompile<br>Ghidra] --> B[2. Search<br>names and limits]
    B --> C[3. Decode<br>file formats]
    C --> D[4. Prove it<br>identical rebuild]
    D --> E[5. Change<br>one thing]
    E --> F[6. Play-test<br>and record]
    F --> B
```

1. **Decompile.** Ghidra turned the program into 5,841 readable functions, which I exported as text so I could search them.
2. **Search.** File names and messages inside the code pointed to the functions that mattered.
3. **Decode.** I compared the code with the raw bytes to work out what each field means.
4. **Prove it.** Each table had to export to CSV and rebuild into an identical file before I edited anything.
5. **Change one thing.** Every edit was made on a copy, and patches stop if the bytes aren't what they expect.
6. **Play-test and record.** Failures are written up as carefully as successes.

## Where to start reading

The full write-up is a 54-page paper: [read it on GitHub](docs/paper.md), or as a [PDF](docs/paper.pdf) or [Word file](docs/paper.docx).

| If you want to | Read |
| --- | --- |
| Get the overview in 5 minutes | [Abstract](docs/paper.md#abstract) and [how the game is built](docs/paper.md#3-anatomy-of-the-game) |
| Understand my method | [From binary to knowledge](docs/paper.md#4-method-from-binary-to-knowledge) |
| Follow one small change from start to finish | [Raising the race cap](docs/paper.md#5-raising-the-race-cap-per-tournament-10--15--10) |
| See the hardest patch | [A hand-written code cave](docs/paper.md#8-year-progression-a-hand-written-code-cave) |
| See the data and geometry work | [Generating parts](docs/paper.md#113-generating-parts) and [bending tracks along GPS routes](docs/paper.md#132-the-warp-pipeline) |
| Learn from what went wrong | [Troubleshooting log](docs/paper.md#15-troubleshooting-log) and [failed paths](docs/paper.md#16-failed-parked-and-open) |
| Learn the assembly and C you need | [Beginner primer](docs/paper.md#appendix-e--beginner-primer-the-assembly-and-c-you-need) and [glossary](docs/paper.md#appendix-f--glossary) |
| Look up a file format | [Data schemas](data_schemas/README.md) |

## Try it yourself

**Without the game**, you can run the tests:

```
pip install -r requirements.txt
pytest
```

**With your own copy of the game**, on Windows with Python 3:

1. Copy the whole game folder somewhere safe. Only work on copies.
2. Check that your data files can be rebuilt exactly. The folder is a copy of the game's `FEData\Data`:

   ```
   python tools\data_tables\pu_tables.py verify C:\re\data_copy
   ```

3. Build the final program. This needs [NASM](https://www.nasm.us), and checks every step against a known hash:

   ```
   python tools\exe_patching\build_evo7.py C:\re\backup_vanilla\Porsche.exe C:\re\build
   ```

It only works with the exact version I used, whose SHA-256 is `02437ddbf41af86dffe14251b28ed8889bd1c4c904fe77ff730d8912257ec90d`. The [reproduction guide](docs/paper.md#18-reproduction-guide) covers the rest, and [tools/README.md](tools/README.md) says which scripts run on their own and which are a record of the work.

## What's here

| Folder | Contents |
| --- | --- |
| [`docs/`](docs) | The paper, its chapters and figures, and the script that builds it |
| [`tools/`](tools/README.md) | Python and Ghidra scripts, grouped by job |
| [`data_schemas/`](data_schemas/README.md) | What each field in the game's files means |
| [`notes/`](notes/README.md) | My working notes, in date order |
| [`gpx/`](gpx) | GPS routes of the real roads |
| [`tests/`](tests) | Checks that run without the game |

## What's not here

There are no game files, decompiled game code, files from other games, or community-made missions. They belong to their owners, so you need your own copy of the game.

## Who did what

The goals, design decisions, test plans and all testing in the game are mine. I was new to assembly and C, so I used Claude (Anthropic) as an engineering assistant. It did most of the low-level code reading and patch building, and drafted much of the Python, which I directed, ran and tested. [Section 1.3](docs/paper.md#13-division-of-labour) sets this out in full.

My own code and writing are under the [MIT License](LICENSE). Need for Speed: Porsche Unleashed belongs to Electronic Arts, and this project is not connected to them or to Porsche.
