"""List the files inside an EA .viv archive (read-only).
Usage: python viv_list.py <file.viv> [output.txt]"""
import struct, sys
path = sys.argv[1]
out = sys.argv[2] if len(sys.argv) > 2 else None
d = open(path, "rb").read()
lines = ["file: %s  size: %d  first 16 bytes: %s" % (path, len(d), d[:16].hex(" "))]
magic = d[:4]
lines.append("magic: %r" % magic)
if magic in (b"BIGF", b"BIGH", b"BIG4"):
    total, count, hdr = struct.unpack(">III", d[4:16])
    lines.append("archive size field: %d  entries: %d  header size: %d" % (total, count, hdr))
    p = 16
    for i in range(count):
        off, size = struct.unpack(">II", d[p:p+8])
        e = d.index(b"\0", p + 8)
        name = d[p+8:e].decode("latin-1")
        lines.append("%4d  %-40s offset %9d  size %9d" % (i, name, off, size))
        p = e + 1
else:
    lines.append("unknown format - send me this output and the file size")
txt = "\n".join(lines)
print(txt)
if out:
    open(out, "w").write(txt)
