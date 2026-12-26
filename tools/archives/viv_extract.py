import os, struct, sys
path, name, outdir = sys.argv[1], sys.argv[2], sys.argv[3]
d = open(path, "rb").read()
total, count, hdr = struct.unpack(">III", d[4:16])
p = 16
os.makedirs(outdir, exist_ok=True)
for i in range(count):
    off, size = struct.unpack(">II", d[p:p+8])
    e = d.index(b"\0", p + 8)
    n = d[p+8:e].decode("latin-1")
    p = e + 1
    if name == "*" or n == name:
        open(os.path.join(outdir, n.replace("&", "_and_")), "wb").write(d[off:off+size])
        print("extracted", n, size)