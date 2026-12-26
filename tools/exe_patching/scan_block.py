"""scan_block.py <exe> <out.txt> - READ-ONLY. Lists every code reference to the global block 5E8AE0..5E8B60
(car count variable, car arrays A, B and the array after them) and guesses whether it is an indexed access
([reg*4+addr]) or a plain one. Usage: python scan_block.py C:\\re\\backup_vanilla\\Porsche.exe C:\\re\\notes\\scan_block.txt"""
import sys, collections
d = open(sys.argv[1], "rb").read()
LO, HI = 0x5E8AE0, 0x5E8B60
rows = []
for off in range(0x1000, 0x1B0000 - 3):
    v = int.from_bytes(d[off:off+4], "little")
    if LO <= v < HI:
        modrm, sib = d[off-2], d[off-1]
        idx = (modrm & 0xC7) == 0x04 and (sib & 0x07) == 5 and (sib >> 6) == 2 and (sib >> 3 & 7) != 4
        kind = "INDEXED*4" if idx else "plain/other"
        rows.append((v, off, kind))
rows.sort()
c = collections.Counter((v, k) for v, o, k in rows)
out = ["summary (value, kind): count"]
for (v, k), n in sorted(c.items()):
    out.append("  %08x  %-12s %d" % (v, k, n))
out.append("")
for v, off, k in rows:
    out.append("va %08x  value %08x  %-12s [%s]" % (off + 0x400000, v, k, d[off-3:off+7].hex(" ")))
open(sys.argv[2], "w").write("\n".join(out))
print("\n".join(out[:60]))
