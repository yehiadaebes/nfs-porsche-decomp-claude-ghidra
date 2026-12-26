---
title: "Reverse Engineering and Modding *Need for Speed: Porsche Unleashed* (2000)"
subtitle: "Decompilation, data-format analysis, binary patching and procedural track generation on a 26-year-old game"
author: "yehiadaebes (with AI assistance from Claude, Anthropic)"
date: "November 2026"
---

# Abstract

*Need for Speed: Porsche Unleashed* (NFSPU, PC, 2000) is a closed-source 32-bit Windows game whose career mode, car list, parts shop, missions and tracks are all driven by binary data files that nobody ever documented. Over roughly five weeks I treated it as a reverse-engineering and data-analysis problem: decompile the executable (5,841 functions) with Ghidra, work out the record layouts of the game's data tables by comparing the files against the decompiled loader code, build round-trip-safe tooling (CSV in, byte-identical binary out), and then use that understanding to change the game in ways its designers never allowed.

The work produced, among other things: a patched executable that races **nine cars instead of eight**; a rebuilt **35-tournament Evolution career** with a new year-progression algorithm injected into the binary through a hand-assembled code cave; a **fixed used-car market**; **ultra-part builds for all 245 Evolution opponents**; a 65-driver opponent pool with edited skills and names; a **gear-ratio tuning panel for every car**; **521 new parts** (683 → 1,204; including ~290 "ultra" tier parts); **34 rebuilt Factory Driver missions** (programmatic cone and arrow layouts, new cars, goal times, tracks, opponents, paint and briefing text, finalised as the default for new profiles); and **three new race tracks** (two Japanese mountain roads and Pikes Peak) generated from real-world GPX routes by warping the game's own road meshes along a fitted path. Several attempts failed or were parked (more than nine cars, decoding the PlayStation 2 mesh format, a loader error on the new tracks); they are documented here with the same care as the successes, because the dead ends are where most of the learning happened.

This document is written for two audiences. For **hiring managers and engineers** it is a worked example of how I approach an unfamiliar, undocumented system: form a hypothesis from the evidence, build a tool to test it, validate with a round-trip or a controlled experiment, and write down what is *confirmed* versus *guessed*. For **beginners and modders** it contains step-by-step guides, a primer on the assembly and C concepts needed to follow the code (Appendix E), and a log of every error I hit and how it was resolved.

> **Credit and honesty note.** The ideas, goals, test plans, play-testing and all in-game verification are mine. I could not have produced the x86 patching, the Ghidra scripting or the crash-address analysis alone, and I used Anthropic's Claude as an engineering assistant for those parts, and for large parts of the Python tooling, under my direction and review. The Python data-handling code (table parsers, CSV round-tripping, plan builders, geometry and GPS processing) is where I can speak to the design in most depth, and the sections are written to make clear who did what. Where something was not tested in-game I say **"to be confirmed"**.

> **What is *not* in the repository.** No game files, no Ghidra export of the game's code, no extracted assets from other games (Gran Turismo 2, Battle Gear 2) and no files authored by the community mission-mod authors are redistributed. The game, its assets and those mods belong to their owners, and the mission-mod readmes forbid redistribution. This repository contains my own tools, patch descriptions (byte offsets and values, which are facts about the file, not the file), schemas, notes, diagrams and this paper. See §1.4 and Appendix I.

\newpage
