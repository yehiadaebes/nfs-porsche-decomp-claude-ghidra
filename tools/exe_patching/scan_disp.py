import sys
exe = sys.argv[1]
out = sys.argv[2]
vals = [int(v, 0) for v in sys.argv[3:]] or [0x183, 0x250, 0x254, 0x258]
d = open(exe, 'rb').read()
lo, hi = 0x1000, min(len(d), 0x1A0000)
lines = []
for val in vals:
    pat = val.to_bytes(4, 'little')
    i = lo
    while True:
        i = d.find(pat, i, hi)
        if i < 0: break
        op = d[i-2]
        kind = {0x89: 'WRITE reg->mem', 0x88: 'WRITE byte', 0xC7: 'WRITE const', 0xC6: 'WRITE const byte',
                0x8B: 'read', 0x8A: 'read byte', 0x8D: 'address calc', 0x3B: 'compare', 0x39: 'compare'}.get(op, 'other')
        lines.append("%#x  va=%08x  op=%02x %s  bytes=%s" % (val, i - 2 + 0x400000, op, kind, d[i-3:i+4].hex(' ')))
        i += 1
txt = "\n".join(lines)
print(txt)
open(out, 'w').write(txt)