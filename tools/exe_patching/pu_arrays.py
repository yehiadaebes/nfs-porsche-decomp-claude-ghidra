#!/usr/bin/env python3
"""
pu_arrays.py - move the game's fixed-size per-car arrays into free memory so they can hold more cars.
Makes a patched COPY of Porsche.exe; the original is never touched.

    python pu_arrays.py plan  <original_exe>                    (shows what would change, writes nothing)
    python pu_arrays.py apply <original_exe> <new_exe> [N]      (N = slots per array, default 12, max 40)

Arrays moved (old address -> new space after the end of the .data section, which is zero-filled and unused):
    racer pointer array        005E8E2C  9 x 4 bytes     (84 references expected)
    car array A                005E8AEC  9 x 4 bytes     ( 6 references expected)
    car array B                005E8B10  9 x 4 bytes     ( 5 references expected)
    sorted-position table      00608B38  9 x 16 bytes    (19 references expected)
Every 4-byte address inside the old arrays that appears in the program code is rewritten to the same offset in
the new array. The tool refuses to write anything if the number of references differs from what is expected.
"""
import hashlib, sys

VANILLA_SHA256 = "02437ddbf41af86dffe14251b28ed8889bd1c4c904fe77ff730d8912257ec90d"
IMAGE_BASE = 0x400000
CODE_LO, CODE_HI = 0x1000, 0x1B0000          # file offsets of the .text section
FREE_START = 0x6C1540                        # first byte after the end of .data (zero-filled); .rsrc starts at 6C2000
FREE_END = 0x6C2000
ARRAYS = [  # name, old address, old slots, bytes per slot, expected references
    ("racers", 0x5E8E2C, 9, 4, 84),
    ("carA",   0x5E8AEC, 9, 4, 6),
    ("carB",   0x5E8B10, 9, 4, 5),
    ("sorted", 0x608B38, 9, 16, 19),
]


def find_refs(data):
    refs = {}
    for name, base, slots, stride, expect in ARRAYS:
        size = slots * stride
        hits = []
        for off in range(CODE_LO, CODE_HI - 3):
            v = int.from_bytes(data[off:off + 4], "little")
            if base <= v < base + size:
                hits.append(off)
        refs[name] = hits
    return refs


def layout(n):
    pos = FREE_START
    out = {}
    for name, base, slots, stride, expect in ARRAYS:
        out[name] = pos
        pos += n * stride
        pos = (pos + 15) & ~15
    if pos > FREE_END:
        raise SystemExit("not enough free space for %d slots" % n)
    return out, pos


def cmd_plan(src):
    data = open(src, "rb").read()
    refs = find_refs(data)
    for name, base, slots, stride, expect in ARRAYS:
        print("%-7s old %08x: %d references found (expected %d)%s" %
              (name, base, len(refs[name]), expect, "" if len(refs[name]) == expect else "   <-- MISMATCH"))


def cmd_apply(src, dst, n):
    data = bytearray(open(src, "rb").read())
    if hashlib.sha256(data).hexdigest() != VANILLA_SHA256:
        print("WARNING: not the exe whose hash I know; relying on the reference counts to catch problems.")
    refs = find_refs(data)
    for name, base, slots, stride, expect in ARRAYS:
        if len(refs[name]) != expect:
            raise SystemExit("%s: found %d references, expected %d. Nothing written." % (name, len(refs[name]), expect))
    if any(data[FREE_START - IMAGE_BASE:FREE_START - IMAGE_BASE]):
        pass
    new, end = layout(n)
    changed = 0
    for name, base, slots, stride, expect in ARRAYS:
        for off in refs[name]:
            v = int.from_bytes(data[off:off + 4], "little")
            nv = new[name] + (v - base)
            data[off:off + 4] = nv.to_bytes(4, "little")
            changed += 1
    open(dst, "wb").write(bytes(data))
    print("moved %d arrays for %d slots each; %d references rewritten" % (len(ARRAYS), n, changed))
    for name, base, slots, stride, expect in ARRAYS:
        print("  %-7s %08x -> %08x (%d bytes)" % (name, base, new[name], n * stride))
    print("free space used: %08x - %08x (limit %08x)" % (FREE_START, end, FREE_END))
    print("wrote %s  SHA256 %s" % (dst, hashlib.sha256(data).hexdigest()))


def main(argv):
    if len(argv) >= 3 and argv[1] == "plan":
        return cmd_plan(argv[2])
    if len(argv) >= 4 and argv[1] == "apply":
        n = int(argv[4]) if len(argv) > 4 else 12
        if not 9 <= n <= 40:
            raise SystemExit("N must be between 9 and 40")
        return cmd_apply(argv[2], argv[3], n)
    print(__doc__)


if __name__ == "__main__":
    main(sys.argv)
