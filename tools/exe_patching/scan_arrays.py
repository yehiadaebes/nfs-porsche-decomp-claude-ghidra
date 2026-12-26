"""Read-only scan of Porsche.exe: how many places in the code use the fixed-size per-car arrays?
Usage: python scan_arrays.py <Porsche.exe> <output.txt>
The game keeps its per-car lists in global arrays. This counts every 4-byte address inside each array that
appears in the program, so we can judge how hard it would be to move the arrays and raise the car limit."""
import sys
exe, out = sys.argv[1], sys.argv[2]
d = open(exe, "rb").read()
CODE_LO, CODE_HI = 0x1000, min(len(d), 0x1A0000)
ARRAYS = [
    ("racer pointer array (9 slots)", 0x5E8E2C, 0x24),
    ("car array A (9 slots)",        0x5E8AEC, 0x24),
    ("car array B (9 slots)",        0x5E8B10, 0x24),
    ("sorted-position table",         0x608B38, 0x90),
    ("results/HUD sort table",        0x608B3C, 0x8C),
]
lines = []
total = 0
for name, base, size in ARRAYS:
    hits = []
    for off in range(CODE_LO, CODE_HI - 3):
        v = int.from_bytes(d[off:off+4], "little")
        if base <= v < base + size:
            hits.append((off + 0x400000 - 2, v))
    exact = [h for h in hits if h[1] == base]
    lines.append("%s  base %08x  size %#x: %d references (%d exactly at the start)" % (name, base, size, len(hits), len(exact)))
    for va, v in hits:
        lines.append("    code ~%08x  address %08x (base+%#x)" % (va, v, v - base))
    total += len(hits)
lines.append("")
lines.append("TOTAL references: %d" % total)
txt = "\n".join(lines)
print(txt.split("\n\n")[0] if len(txt) > 5000 else txt)
open(out, "w").write(txt)
print("wrote", out)
