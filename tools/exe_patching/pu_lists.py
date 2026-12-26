#!/usr/bin/env python3
"""
pu_lists.py - move the game's per-car lists to free memory with room for more cars.  Works on COPIES only.

    python pu_lists.py plan  <exe>                      read-only: classify every reference, show anything unclear
    python pu_lists.py apply <exe> <new_exe> [N] [LISTS]  write a patched copy (N slots per list, default 12;
                                                         LISTS = comma list such as R,S to move only those)

Findings from the car-register function (0040F170..): the game keeps 11 lists of 9 car pointers each, laid out
back to back with their count variables in between, plus the sorted-position table (16-byte entries).
Code walks them with start/end pointers, so every reference (start, middle AND end) has to move together.
Count variables stay where they are. Nothing is written unless every reference is classified.
"""
import hashlib, sys

IMAGE_BASE = 0x400000
CODE_LO, CODE_HI = 0x1000, 0x1B0000
FREE_START, FREE_END = 0x6C1540, 0x6C2000
OLD_SLOTS = 9
# name, base address, entry size
LISTS = [
    ("H",  0x5E8AC4, 4), ("A",  0x5E8AEC, 4), ("B",  0x5E8B10, 4), ("C",  0x5E8B34, 4),
    ("G",  0x5E8B60, 4), ("C2", 0x5E8B88, 4), ("C3", 0x5E8BAC, 4), ("F",  0x5E8BD4, 4),
    ("E",  0x5E8C00, 4), ("D",  0x5E8C24, 4), ("R",  0x5E8E2C, 4), ("S",  0x608B38, 16),
]
# single variables inside/next to the lists: never moved
VARS = {0x5E8B84, 0x608BC8, 0x5E8AB8, 0x5E8ABC, 0x5E8AC0, 0x5E8AE8, 0x5E8B58, 0x5E8B5C, 0x5E8BD0, 0x5E8BF8, 0x5E8BFC, 0x5E8E24, 0x5E8E28}
REGION = (0x5E8AB0, 0x5E8E50)   # values in here that are not a known list/variable get reported
SORT_REGION = (0x608B38, 0x608BC8 + 1)


def span(l):
    return OLD_SLOTS * l[2]


def u32(d, o):
    return int.from_bytes(d[o:o + 4], "little")


MODRM_OPS = {0x83, 0x80, 0xC6, 0xC7, 0x3A, 0x01, 0x03, 0x09, 0x0B, 0x13, 0x1B, 0x21, 0x23, 0x29, 0x2B, 0x31, 0x33, 0x39, 0x3B, 0x85, 0x87, 0x89, 0x8B, 0x8D, 0xD8, 0xD9, 0xDA, 0xDB, 0xDC, 0xDD, 0xDE, 0xDF, 0xFF, 0xF7, 0xF6, 0x0F}


def kind_of(d, off):
    """classify how the 4-byte value at file offset off is used, from the bytes in front of it"""
    b1, b2 = d[off - 1], d[off - 2]
    if (b1 & 0xC7) == 0x04 + 0 and False:
        pass
    if (b2 & 0xC7) == 0x04 and (b1 & 0x07) == 5 and ((b1 >> 3) & 7) != 4 and (b2 & 0xC0) == 0:
        return "index"          # [reg*scale + disp32]
    if 0xB8 <= b1 <= 0xBF or b1 == 0x68:
        return "imm-mov"        # mov reg,imm32 / push imm32
    if b1 == 0x3D and b2 in MODRM_OPS:
        return "mem"            # modrm byte 3D (e.g. cmp [abs],edi / mov [abs],edi), not "cmp eax,imm32"
    if b1 == 0x3D or (b2 == 0x81 and (b1 & 0xF8) == 0xF8):
        return "imm-cmp"        # cmp eax,imm / cmp reg,imm32
    if b2 == 0x81 and (b1 & 0xC0) == 0xC0:
        return "imm-arith"      # add/sub/... reg,imm32
    if d[off - 4] == 0xC7 and (d[off - 3] & 0xC7) == 0x44 and b2 == 0x24 + 0 and False:
        pass
    if d[off - 4] == 0xC7 and (d[off - 3] & 0xC7) == 0x44 and d[off - 2] == 0x24:
        return "imm-mov"        # mov [esp+disp8], imm32
    if d[off - 3] == 0xC7 and (d[off - 2] & 0xC7) in (0x41, 0x42, 0x43, 0x45, 0x46, 0x47):
        return "imm-mov"        # mov [reg+disp8], imm32
    if b1 in (0xA1, 0xA3):
        return "mem"            # mov eax,[abs] / mov [abs],eax
    if (b1 & 0xC7) == 0x05:
        return "mem"            # modrm mod=00 rm=101: [abs]
    if (b1 & 0xC0) == 0x80 and (b1 & 7) != 4:
        return "regdisp"        # [reg + disp32]
    if (b2 & 0xC7) == 0x84:
        return "regdisp"        # [base + index*scale + disp32]
    return "other"


def classify(d):
    """yield dicts for every reference; resolve into (new_value_function inputs)"""
    out = []
    starts = {l[1]: l for l in LISTS}
    for off in range(CODE_LO, CODE_HI - 3):
        v = u32(d, off)
        in_a = REGION[0] <= v < REGION[1]
        in_s = SORT_REGION[0] <= v < SORT_REGION[1]
        if not (in_a or in_s):
            continue
        k = kind_of(d, off)
        lst, role = None, None
        if v in VARS and k == "mem":
            out.append(dict(off=off, v=v, k=k, list=None, role="var", ok=True))
            continue
        # candidate lists
        base_hit = next((l for l in LISTS if l[1] == v), None)
        in_hit = next((l for l in LISTS if l[1] < v < l[1] + span(l)), None)
        end_hit = next((l for l in LISTS if l[1] + span(l) == v), None)
        if k in ("index", "mem", "regdisp"):
            if base_hit: lst, role = base_hit, "elem"
            elif in_hit: lst, role = in_hit, "elem"
        elif k in ("imm-mov", "imm-arith"):
            if base_hit: lst, role = base_hit, "start"
            elif in_hit: lst, role = in_hit, "elem"
            elif end_hit: lst, role = end_hit, "end?"      # unclear: needs a look
        elif k == "imm-cmp":
            if end_hit: lst, role = end_hit, "end"
            elif base_hit: lst, role = base_hit, "start?"
            elif in_hit: lst, role = in_hit, "elem"
        ok = lst is not None and not role.endswith("?")
        out.append(dict(off=off, v=v, k=k, list=lst, role=role or "unknown", ok=ok))
    return out


GROUPS = [["H", "A", "B", "C"], ["G", "C2", "C3"], ["F"], ["E", "D"], ["R"], ["S"]]   # lists that sat back to back stay back to back


def layout(n):
    size = {l[0]: n * l[2] for l in LISTS}
    pos, new = FREE_START, {}
    for g in GROUPS:
        for name in g:
            new[name] = pos
            pos += size[name]
        pos = (pos + 15) & ~15
    if pos > FREE_END:
        raise SystemExit("not enough free space for %d slots (need up to %08x)" % (n, pos))
    return new, pos


def new_value(r, n, new):
    l = r["list"]
    if r["role"] == "end":
        return new[l[0]] + n * l[2]
    return new[l[0]] + (r["v"] - l[1])


def report(refs):
    from collections import Counter
    c = Counter((r["list"][0] if r["list"] else "-", r["role"]) for r in refs)
    for (name, role), cnt in sorted(c.items()):
        print("  %-3s %-8s %d" % (name, role, cnt))
    bad = [r for r in refs if not r["ok"]]
    print("\nvariable refs left alone: %d" % sum(1 for r in refs if r["role"] == "var"))
    print("references to move: %d" % sum(1 for r in refs if r["ok"] and r["role"] != "var"))
    print("UNCLEAR references: %d" % len(bad))
    for r in bad:
        print("  va %08x  value %08x  kind %-9s guess %s/%s" % (r["off"] + IMAGE_BASE, r["v"], r["k"], r["list"][0] if r["list"] else "-", r["role"]))
    return bad


def cmd_plan(src):
    d = open(src, "rb").read()
    refs = classify(d)
    report(refs)


def cmd_apply(src, dst, n, only=None):
    d = bytearray(open(src, "rb").read())
    refs = classify(d)
    bad = report(refs)
    if bad:
        raise SystemExit("\nRefusing to write: %d unclear references. Send me this output." % len(bad))
    new, end = layout(n)
    cnt = 0
    for r in refs:
        if r["role"] == "var":
            continue
        if only is not None and r["list"][0] not in only:
            continue
        d[r["off"]:r["off"] + 4] = new_value(r, n, new).to_bytes(4, "little")
        cnt += 1
    open(dst, "wb").write(bytes(d))
    print("\n%d references rewritten for %d slots per list" % (cnt, n))
    for l in LISTS:
        print("  %-3s %08x -> %08x" % (l[0], l[1], new[l[0]]))
    print("free space used %08x..%08x (limit %08x)" % (FREE_START, end, FREE_END))
    print("wrote %s  SHA256 %s" % (dst, hashlib.sha256(d).hexdigest()))


if __name__ == "__main__":
    a = sys.argv
    if len(a) >= 3 and a[1] == "plan":
        cmd_plan(a[2])
    elif len(a) >= 4 and a[1] == "apply":
        n = int(a[4]) if len(a) > 4 else 12
        if not 9 <= n <= 36:
            raise SystemExit("N must be 9..36")
        only = set(a[5].split(",")) if len(a) > 5 else None
        cmd_apply(a[2], a[3], n, only)
    else:
        print(__doc__)
