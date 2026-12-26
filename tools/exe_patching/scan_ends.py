#!/usr/bin/env python3
"""scan_ends.py <exe> - READ-ONLY. Lists every 4-byte value in the whole file equal to an array's
start, inside it, or one-past-its-end, with the bytes around it, and says whether it is in the code section.
Reports what pu_arrays.py would NOT rewrite (end pointers, references outside .text)."""
import sys
ARR = [("racers",0x5E8E2C,9,4),("carA",0x5E8AEC,9,4),("carB",0x5E8B10,9,4),("sorted",0x608B38,9,16)]
CODE_LO, CODE_HI = 0x1000, 0x1B0000
d = open(sys.argv[1],"rb").read()
for name,base,n,stride in ARR:
    end = base+n*stride
    print("== %s  %08x..%08x (end %08x)" % (name,base,end,end))
    for off in range(0,len(d)-3):
        v = int.from_bytes(d[off:off+4],"little")
        if base <= v <= end:
            where = "code" if CODE_LO<=off<CODE_HI else "NOT-CODE"
            tag = "END" if v==end else "in"
            if tag=="END" or where!="code":
                ctx = d[max(0,off-3):off+7].hex(" ")
                print("  file %06x  va %08x  value %08x  %s %s   [%s]" % (off,off+0x400000,v,tag,where,ctx))
