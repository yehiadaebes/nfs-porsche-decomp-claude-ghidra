#!/usr/bin/env python3
"""
pu_patch.py - make a patched COPY of Porsche.exe. The original is never modified.

    python pu_patch.py list
    python pu_patch.py apply <patch_name> [<patch_name> ...] <original_exe> <new_exe>
    python pu_patch.py check <original_exe> <new_exe>        (shows every byte that differs)

Each patch is a byte pattern that must be found exactly once in the original,
so a wrong or already-modified exe is refused instead of being damaged.
"""
import hashlib
import sys

VANILLA_SHA256 = "02437ddbf41af86dffe14251b28ed8889bd1c4c904fe77ff730d8912257ec90d"

# A patch is a description plus a list of (bytes before, bytes after) pairs.
# Every "before" pattern must be found exactly once in the original exe.
# The patterns come from the disassembly of the game's own code (see asm_v1.txt).
def _h(x):
    return bytes.fromhex(x.replace(" ", ""))


PATCHES = {
    "race_cap_15": (
        "Tournament loader: allow up to 15 races per tournament instead of 10 "
        "(MOV EAX,0xa ... CMP [rec+0x39c],AX in function 00502ba0)",
        [(_h("B8 0A 00 00 00 66 39 84 0F 9C 03 00 00 7E 08 66 89 84 0F 9C 03 00 00"),
          _h("B8 0F 00 00 00 66 39 84 0F 9C 03 00 00 7E 08 66 89 84 0F 9C 03 00 00"))],
    ),
}


def grid_patch(n):
    """Experimental: a grid of n cars (n-1 opponents plus the player), for exhibition mode.
    Changes, in the race-setup and opponent-car code:
      (a) cap on opponents+humans 8 -> n, and on opponents+humans+traffic 9 -> max(9, n)   [function 004ecf00]
      (b) the largest value of the two opponent-count spinners 7 -> n-1                   [function 004e5520]
      (c) the opponent-car storage block: allocation size, number of slots built, the number of cars the
          generator fills (3 loops) and the two pointer fields that sit after the last slot
          [functions 004f1ea0, 004f4e50, 004f4fa0]
    The race engine itself may still assume 8 cars. Needs hard difficulty (21 drivers) or more drivers in
    the easy/medium pools. Limited to 10 cars: the front-end arrays in 004ddf30 hold 9 opponents."""
    assert 9 <= n <= 10
    slots = n - 1
    x = 0x24 + slots * 0x760            # offset of the first pointer field (after the last slot)
    le = lambda v: v.to_bytes(4, "little")
    b = lambda v: "%02X" % v
    total = max(9, n)
    pairs = [
        (_h("83 F8 08 7E 0B B8 08 00 00 00 2B C7 89 44 24 14"),
         _h("83 F8 %s 7E 0B B8 %s 00 00 00 2B C7 89 44 24 14" % (b(n), b(n)))),
        (_h("83 F9 09 7E 0F B8 09 00 00 00 2B C7 2B C5 2B C2"),
         _h("83 F9 %s 7E 0F B8 %s 00 00 00 2B C7 2B C5 2B C2" % (b(total), b(total)))),
        (_h("6A 00 6A 02 6A 07 6A 00 6A 04 6A 00 68 24 9F 5D 00"),
         _h("6A 00 6A 02 6A %s 6A 00 6A 04 6A 00 68 24 9F 5D 00" % b(n - 1))),
        (_h("6A 00 6A 02 6A 07 6A 01 6A 04 6A 00 68 18 74 5D 00"),
         _h("6A 00 6A 02 6A %s 6A 01 6A 04 6A 00 68 18 74 5D 00" % b(n - 1))),
        # constructor of the opponent-car block (004f4e50)
        (_h("BB 07 00 00 00 8B CF E8 46 97 FF FF 81 C7 60 07 00 00 4B 75 F0 8B 4C 24 14 6A 00 "
            "89 8E C8 33 00 00 8B CE C7 86 C4 33 00 00 00 00 00 00"),
         _h("BB %s 00 00 00 8B CF E8 46 97 FF FF 81 C7 60 07 00 00 4B 75 F0 8B 4C 24 14 6A 00 89 8E" % b(slots))
         + le(x + 4) + _h("8B CE C7 86") + le(x) + _h("00 00 00 00")),
        # allocation size (004f1ea0)
        (_h("50 68 CC 33 00 00 E8 7C CE 0A 00"),
         _h("50 68") + le(x + 8) + _h("E8 7C CE 0A 00")),
        # the three loops of the opponent-car generator (004f4fa0)
        (_h("83 C5 24 C7 44 24 20 07 00 00 00 89 6C 24 1C"),
         _h("83 C5 24 C7 44 24 20") + le(slots) + _h("89 6C 24 1C")),
        (_h("8D 45 24 C7 44 24 2C 07 00 00 00 89 44 24 24 FF 95 C8 33 00 00"),
         _h("8D 45 24 C7 44 24 2C") + le(slots) + _h("89 44 24 24 FF 95") + le(x + 4)),
        (_h("8D 4D 24 C7 44 24 1C 07 00 00 00 89 4C 24 20 EB 04 8B 6C 24 18 FF 95 C8 33 00 00"),
         _h("8D 4D 24 C7 44 24 1C") + le(slots) + _h("89 4C 24 20 EB 04 8B 6C 24 18 FF 95") + le(x + 4)),
    ]
    for old, new in pairs:
        assert len(old) == len(new), (old.hex(), new.hex())
    return ("EXPERIMENT: grid of %d cars (opponent storage %d slots)" % (n, slots), pairs)


for _n in range(9, 11):
    PATCHES["grid_%d" % _n] = grid_patch(_n)


PATCHES["hud_9"] = (
    "In-race HUD (object built by 0042a790, updated by 0042b000): per-car text areas for 9 cars. "
    "Keeps the 12-byte gap-string slots at +0x123, moves the name slots to +0x18f and shrinks them 25 -> 20 bytes "
    "so 9 names end at +0x243 (before the count field at +0x254). Names longer than about 19 characters may be cut.",
    [
        # constructor 0042a790: base of the name slots
        (_h("C7 44 24 18 2C 8E 5E 00 8D AB 83 01 00 00 8B 44 24 18"),
         _h("C7 44 24 18 2C 8E 5E 00 8D AB 8F 01 00 00 8B 44 24 18")),
        # constructor: slot stride
        (_h("8B 0D E8 8A 5E 00 40 83 C6 04 83 C5 19 3B C1"),
         _h("8B 0D E8 8A 5E 00 40 83 C6 04 83 C5 14 3B C1")),
        # HUD update 0042b000: base of the name slots
        (_h("8D 8B 23 01 00 00 8D 93 83 01 00 00 C7 45 F4 2C 8E 5E 00"),
         _h("8D 8B 23 01 00 00 8D 93 8F 01 00 00 C7 45 F4 2C 8E 5E 00")),
        # HUD update: slot stride
        (_h("8B 0D E8 8A 5E 00 40 83 C7 19 83 C6 04 83 C2 0C 3B C1"),
         _h("8B 0D E8 8A 5E 00 40 83 C7 14 83 C6 04 83 C2 0C 3B C1")),
    ],
)

PATCHES["hud_10"] = (
    "In-race HUD for 10 cars: gap-string slots stay at +0x123 (stride 12, now 10 of them -> end +0x19b); the name slots "
    "move to +0x19b with stride 18 so 10 names end at +0x24f (before the pointer field at +0x250). Names longer than "
    "about 17 characters may be cut or run into the next slot.",
    [
        (_h("C7 44 24 18 2C 8E 5E 00 8D AB 83 01 00 00 8B 44 24 18"),
         _h("C7 44 24 18 2C 8E 5E 00 8D AB 9B 01 00 00 8B 44 24 18")),
        (_h("8B 0D E8 8A 5E 00 40 83 C6 04 83 C5 19 3B C1"),
         _h("8B 0D E8 8A 5E 00 40 83 C6 04 83 C5 12 3B C1")),
        (_h("8D 8B 23 01 00 00 8D 93 83 01 00 00 C7 45 F4 2C 8E 5E 00"),
         _h("8D 8B 23 01 00 00 8D 93 9B 01 00 00 C7 45 F4 2C 8E 5E 00")),
        (_h("8B 0D E8 8A 5E 00 40 83 C7 19 83 C6 04 83 C2 0C 3B C1"),
         _h("8B 0D E8 8A 5E 00 40 83 C7 12 83 C6 04 83 C2 0C 3B C1")),
    ],
)

PATCHES["results_8rows"] = (
    "Results board (0042c080 / 0042c110 -> 0042c210): build at most 8 rows (a car that finished 9th is skipped). With 9 cars the 9th row would read past "
    "the 8 ordinal labels and the 8-row text grid and crash; this stops the 9th row being drawn (the last-place car "
    "is simply missing from the board).",
    [
        (_h("A1 E8 8A 5E 00 46 83 C7 04 3B F0 7C C2"),
         _h("B8 08 00 00 00 46 83 C7 04 3B F0 7C C2")),
        # 0042c110: the row is the car's finishing place - 1 (ESI); skip places >= 9 instead of the car-count test
        (_h("85 F6 7C 13 3B 35 E8 8A 5E 00 7D 0B 56 51 50 57"),
         _h("85 F6 7C 13 83 FE 08 90 90 90 7D 0B 56 51 50 57")),
    ],
)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def cmd_list():
    for name, (desc, pairs) in PATCHES.items():
        print("%-14s %s" % (name, desc))


def cmd_apply(names, src, dst):
    data = bytearray(open(src, "rb").read())
    if sha256(data) != VANILLA_SHA256:
        print("WARNING: %s is not the exe whose hash I know (%s...). "
              "Continuing only because each patch checks its own bytes." % (src, VANILLA_SHA256[:12]))
    for name in names:
        if name not in PATCHES:
            raise SystemExit("unknown patch '%s' (try: list)" % name)
        desc, pairs = PATCHES[name]
        plan = []
        for old, new in pairs:
            assert len(old) == len(new)
            hits = []
            pos = data.find(old)
            while pos != -1:
                hits.append(pos)
                pos = data.find(old, pos + 1)
            if len(hits) != 1:
                raise SystemExit("patch %s: a pattern was found %d times (needs exactly 1). Nothing written." %
                                 (name, len(hits)))
            plan.append((hits[0], old, new))
        for at, old, new in plan:
            data[at:at + len(new)] = new
            diff = [i for i in range(len(old)) if old[i] != new[i]]
            print("patch %s applied at file offset 0x%08X; changed byte(s) at %s" %
                  (name, at, ", ".join("0x%08X (%02X -> %02X)" % (at + i, old[i], new[i]) for i in diff)))
    with open(dst, "wb") as fh:
        fh.write(bytes(data))
    print("wrote %s  SHA256 %s" % (dst, sha256(data)))


def cmd_check(src, dst):
    a = open(src, "rb").read()
    b = open(dst, "rb").read()
    if len(a) != len(b):
        raise SystemExit("sizes differ: %d vs %d" % (len(a), len(b)))
    diffs = [i for i in range(len(a)) if a[i] != b[i]]
    print("%d byte(s) differ" % len(diffs))
    for i in diffs[:50]:
        print("  0x%08X: %02X -> %02X" % (i, a[i], b[i]))


def main(argv):
    if len(argv) >= 2 and argv[1] == "list":
        return cmd_list()
    if len(argv) >= 5 and argv[1] == "apply":
        return cmd_apply(argv[2:-2], argv[-2], argv[-1])
    if len(argv) == 4 and argv[1] == "check":
        return cmd_check(argv[2], argv[3])
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))