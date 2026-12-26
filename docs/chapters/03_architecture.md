# 3. Anatomy of the game

## 3.1 The executable

`Porsche.exe` is a 32-bit Windows PE built with Microsoft Visual C++ 6 (2,129,965 bytes; SHA-256 `02437ddb…ec90d`). Detect It Easy found no packer. Three layers are visible in the decompiled output:

| VA range (approx.) | Contents | Confidence |
|---|---|---|
| `0x401000`–`0x531fff` (~3,900 functions) | Game and front-end code: menus, car and track lists, career, race set-up, physics | likely (boundary approximate) |
| `0x532000`–`0x59dfff` | EA's engine library, named by embedded source paths such as `\real\cmn\stream.c`, `\real\pc\nfile.c` — file system, streaming, fonts, shapes, networking, the loader for the 3D driver DLL ("THRASH") | confirmed |
| `0x59e000`–`0x5adfff` | The Visual C++ runtime (`__ftol`, "Bad dynamic_cast!") | confirmed |

Two facts matter for everything that follows. First, **file offset = virtual address − 0x400000** for this binary, so a patch at VA `0x502d28` is at file offset `0x102d28`. Second, 3D drawing is done by a separate driver DLL (the exe imports only DirectDraw, DirectInput and DirectSound), which is why a static look at the imports shows no Direct3D.

The code calls itself **NFS5** internally (`nfs5_car`, `d:\Nfs\Nfs5\game\…`).

## 3.2 The central finding: it is data-driven

Reading the strings of the decompiled code showed the game does not hard-code its content. It loads lists from files and builds objects from them:

| Data | Loader (VA) | File | Record size × count |
|---|---|---|---|
| Cars | `004f3a40` | `nfs5.car` | 1,648 B × 109 |
| Tracks | `004fae20`, `004fb750` | `nfs5.trk` | 1,192 B × 15 (18 after my change) |
| Tournaments | `00502ff0`, `005029f0` | `nfs5.trn` | 3,392 B × 35 |
| Driver personalities | `004e2f30` | `nfs5.per` | 44 B × 35 (53 after my change) |
| Factory Driver missions | `0051aba0` | `nfs5.fac` | 240 B × 34 |
| Parts | `0049c3a0` | `nfs5.prt` | 360 B × 683 |
| Text | — | `festrings.loc` | index + 7 languages |

This was the pivotal discovery of the project: most of what I wanted (new tournaments, new parts, new missions, new tracks) is a **data problem**, not a code problem. The record count is derived from the file size, so adding a record is "append 1,648 bytes" — subject to limits inside the code that I had to find one at a time (Ch. 5, 6).

## 3.3 Container and asset formats

| Format | What it is | Status |
|---|---|---|
| `.viv` | BIGF archive (audio, car assets) | Fully handled: list / extract / repack (`viv_*.py`) |
| `.crp` | Track and car container, EA RefPack-compressed; `Trak` header, `Arti` mesh records, `RD…C` road chunks, `SimD`/`SimT`, `sn` name table | Largely decoded for roads (see §3.4) |
| `.fsh` | EA texture archive | Read/write for sky and menu images |
| `.edg` | Collision/edge segments | Decoded; used for minimaps and warping |
| `.scn` | Text scene files: `TRIGGER_ELEMENT` and `GEOM_ELEMENT` blocks | Fully decoded (Ch. 12) |
| `.map`, `.env`, `.key`, `.jnc`, `.cop` | Track side-files | Treated as per-track data; warped or cloned |
| `.sav` | Profile / save | Partially decoded (FD part in Ch. 12) |
| `.loc` | `LOCH`/`LOCI`/7×`LOCL` string tables, cp1252 | Fully handled (`pu_loc.py`) |

## 3.4 The `.crp` track container (reverse engineered)

After RefPack decompression the container starts with a 16-byte header (`Trak`, flags, entry count, offset). Resource entries are 16 bytes (`tag`, flags, `a`, `off`). Tags include `CmAn` (camera animations), `Desc` (object-library paths from the developers' build machine, `I:\NFS5Tracks\ModelLibrary\…`), `RMth` (render methods), `SimD`/`SimT` (simulation data), `mt` (materials), `sn` (name table), `Vis ` (visibility). A mesh is an `Arti` record: a list of items (`Base`, `Name`, then per LOD `fd`, `pr`, `vu`, `tv` streams); LOD-0 `tv` holds 16-byte `(x, y, z, 1.0)` float vertices and `vu` holds per-vertex grid coordinates. A typical road chunk (`RD0000C`) is a 9×3 vertex grid with 32 triangles; Corsica ("canyon") has 224 of them. The polygon stream `pr` I never fully decoded and did not need to: the track pipeline in Ch. 13 moves *vertices* and leaves the triangle topology untouched.

\newpage

# 4. Method: from binary to knowledge

## 4.1 Getting the code into a form I can search

Ghidra's GUI is excellent for exploring but poor for the kind of bulk questions I wanted to ask ("show me every function that mentions a number in this range"). So I scripted an export: `ExportDecompiled.java` walks all functions and writes the decompiled C text into 117 chunk files, each function headed by `// ==== FUN_00502ba0 @ 00502ba0 (size 1062 bytes, refs 3) ====`. `DumpAsm.java` produces an objdump-style listing. With the code as plain text, Python and grep became my main analysis tools.

```java
// ExportDecompiled.java (excerpt) – one chunk of N functions per output file
DecompInterface ifc = new DecompInterface();
ifc.openProgram(currentProgram);
for (Function f : currentProgram.getFunctionManager().getFunctions(true)) {
    DecompileResults r = ifc.decompileFunction(f, 60, monitor);
    out.write("// ==== FUN_" + f.getEntryPoint() + " @ " + f.getEntryPoint()
        + " (size " + f.getBody().getNumAddresses() + " bytes, refs "
        + f.getSymbol().getReferenceCount() + ") ====\n");
    out.write(r.getDecompiledFunction().getC());
}
```
*(simplified from the repository version)*

## 4.2 String triage

The first pass is cheap and high-yield: list every string and what refers to it. Strings such as `"using track %s"`, `"ignoring track %s not found in list"`, `"nfs5_trn"`, `"Game_NumOpponents"` and `"FILE_loadpack - unable to unpack file %s"` each pointed straight at the function that mattered. My triage note (`notes/TRIAGE_v1.md`) is the output of this step and sorted every finding by confidence.

## 4.3 Find the loader, then decode the record

For a table such as `nfs5.trn` the recipe was always the same:

1. Find the loader function via the file-name string.
2. Note every `record + constant` access in the code that processes the table; each constant is a field offset.
3. Compare the raw bytes of different records to infer field types (a run of eight ascending integers is a prize table; a car id appears in the car table).
4. Change **one** field in a copy, run the game, observe.

For example, the tournament record turned out to be: `era_id` at +4, text ids at +32…+44, eligible-car list at +48 (count at +218), opponent blocks of 88 bytes from +280, a race count at +924 and 164-byte race entries from +928 (track `u16`@0, laps `u16`@2, reverse `u16`@4, eight prize `u32`s @8, safety bonus @40, difficulty `float`@44), a completion counter `u16` at +0xD3C and a type word at +0xE4 (2 = bonus). Chapter 7 shows how this was used.

## 4.4 Patching safely: `pu_patch.py`

Patches are data, not ad-hoc hex edits. Each is a description plus a list of `(before, after)` byte strings of equal length; the tool refuses to proceed unless each "before" pattern occurs exactly once. It also compares the exe with the known vanilla hash and warns if it differs.

```python
PATCHES = {
  "race_cap_15": (
    "Tournament loader: allow up to 15 races per tournament instead of 10",
    [(_h("B8 0A 00 00 00 66 39 84 0F 9C 03 00 00 7E 08 66 89 84 0F 9C 03 00 00"),
      _h("B8 0F 00 00 00 66 39 84 0F 9C 03 00 00 7E 08 66 89 84 0F 9C 03 00 00"))],
  ),
}
```

`python pu_patch.py check original.exe patched.exe` prints every differing byte, which is how I produced the 260-byte vanilla→evo7 diff in Appendix A.

## 4.5 Reading a crash address

When a build crashed, Windows reported a fault address (e.g. `0x4A9817`). Because file offset = VA − 0x400000 and I had the asm dump, I could jump straight to the faulting instruction and ask what it was reading. This is how the 12-slot experiment (§6.5) was diagnosed.

\newpage
