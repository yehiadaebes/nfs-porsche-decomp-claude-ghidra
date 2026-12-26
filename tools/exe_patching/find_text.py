import os, sys
needle = sys.argv[1]
root = sys.argv[2]
pats = [needle.encode("latin-1"), needle.encode("utf-16-le")]
for d, _, files in os.walk(root):
    for f in files:
        p = os.path.join(d, f)
        try:
            data = open(p, "rb").read()
        except Exception:
            continue
        for pat in pats:
            i = data.find(pat)
            if i >= 0:
                print(p, "offset", hex(i), "(utf-16)" if pat == pats[1] else "(ascii)")
                break