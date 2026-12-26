import struct, sys
src, dst = sys.argv[1], sys.argv[2]
extra = int(sys.argv[3]) if len(sys.argv) > 3 else 8
d = open(src, "rb").read()
total, count, hdr = struct.unpack(">III", d[4:16])
ents = []
p = 16
for i in range(count):
    off, size = struct.unpack(">II", d[p:p+8])
    e = d.index(b"\0", p + 8)
    ents.append((d[p+8:e], d[off:off+size]))
    p = e + 1
out = []
for name, data in ents:
    if name == b"oneshots.txt":
        text = data.decode("latin-1")
        nl = "\r\n" if "\r\n" in text else "\n"
        lines = text.split(nl)
        i = lines.index("#Phrase_kLap")
        j = i + 1
        while j < len(lines) and lines[j].strip() != "":
            j += 1
        lines[j:j] = ['    "Lap8.bnk"'] * extra
        data = nl.join(lines).encode("latin-1")
    out.append((name, data))
hsize = 16 + sum(8 + len(n) + 1 for n, _ in out)
hsize = max(hsize, hdr)
off = hsize
table = b""
body = b""
for n, dta in out:
    table += struct.pack(">II", off, len(dta)) + n + b"\0"
    body += dta
    off += len(dta)
head = b"BIGF" + struct.pack(">III", off, len(out), hsize) + table
head += bytes(hsize - len(head))
open(dst, "wb").write(head + body)
print("wrote", dst, "size", off, "entries", len(out), "(original", total, ")")