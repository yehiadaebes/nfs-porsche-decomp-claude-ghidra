# 1. Introduction

## 1.1 Why this game

I picked *Porsche Unleashed* as a first serious reverse-engineering project for three reasons. It is a game I know well, so every change I make is one I can judge by playing it. It is small (a ~2 MB executable and a few hundred MB of data), so the whole thing fits in my head and in a decompiler session. And in late 2026 there was a visible wave of news about AI-assisted game modding, which made it a good moment to test how far an AI assistant can take a person who has never written assembly. The honest answer, which the rest of this document tries to substantiate, is: a long way, *if* the human keeps asking "how do we know that?" and builds checks.

## 1.2 Goals

My stated goals at the start were to get the game running on Windows 11, make its code easier to analyse, and then modify it: more cars on the grid, a better career mode, more parts and tuning, harder and different Factory Driver missions, and eventually new tracks. Concretely, each chapter in Part II exists because of a specific motivation:

| Change | Why I wanted it |
|---|---|
| Nine-car races (Ch. 6) | The game allows 8 cars; I wanted to test whether that limit was a design choice or a hard-coded one. Nine is the smallest increase that proves the point. |
| Evolution overhaul (Ch. 7–9) | Editing the career by hand, one value at a time, was slow. Once the format was understood I could rebuild all 35 tournaments from a plan I wrote in plain English. |
| Gear ratios and "ultra" parts (Ch. 11) | Only some cars could adjust gearing, and low-class cars could not reach high-performance parts. I wanted to extend both. |
| Factory Driver (Ch. 12) | The original missions were too easy. I had an older profile (from 2024) edited with a community editor, and a folder of 20 community mission mods to integrate. |
| Drivers, text, opponent-only cars and saves (Ch. 14) | Missions and tournaments needed distinct, tunable opponents, briefings that match the new missions, hidden cars for opponents only, and test saves in a chosen state. |
| New tracks (Ch. 13) | I have always wanted to drive a particular real mountain road in this game. Gran Turismo 2 and Battle Gear 2 are of a similar era, so they were the natural reference material. |

## 1.3 Division of labour

I want to be explicit about this, because it matters for how the work should be read.

* **Mine:** every goal and design decision; the Evolution plan (which tournaments, which cars, which opponents, how rewards should scale); all play-testing and bug reports; the real-road GPX files; the sourcing of the mission mods and the Hardy profile; the rule set for the project (back up before editing, never overwrite a backup, change one thing at a time); the Python data work I directed and reviewed, which is the part most relevant to data-analysis, engineering and quantitative roles.
* **AI-assisted (Claude):** reading decompiled x86, locating the exact instructions to patch, hand-assembling the code cave, interpreting crash addresses, writing much of the Ghidra scripting, and drafting a lot of the Python which I then ran, tested and iterated on.

I was new to assembly and C when the project started. Appendix E is the primer I would have wanted.

## 1.4 Scope, legality and what the repo contains

Everything here was done on my own legally owned copy for personal, non-commercial study. I do not distribute the game, so I do not redistribute any file derived from its proprietary content in bulk. What the repository does contain is described in the README; in short: tools, documentation, byte-level patch descriptions, and my own diagrams. The reasons for each exclusion are in Appendix I.

## 1.5 How to read this document

Part I explains the setup and the methodology. Part II has one chapter per change; each follows the same template — *motivation → what the code/data looks like → the change → tests and iterations → how to reproduce → what is still uncertain*. Part III (Chapters 15–18) collects the troubleshooting log, failed paths, open problems, lessons and a reproduction guide. The appendices hold the full patch tables, build hashes, tool reference, a beginner primer and a to-do list for screenshots that I will add later.

A word on confidence. I use three labels throughout:

* **Confirmed** — checked against the game's own code *and* observed in the running game.
* **Likely** — consistent with the data and the code, not yet observed in-game.
* **To be confirmed** — a hypothesis or an untested build.

\newpage
