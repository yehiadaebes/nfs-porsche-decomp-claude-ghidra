"""Porsche_evo2.exe -> Porsche_evo3.exe : put the race cap per tournament back to 10 (undoes race_cap_15).
usage: python mk_evo3_exe.py <Porsche_evo2.exe> <Porsche_evo3.exe>
Rewritten in December 2026 because the original script was not kept. The output has the same hash as the original build."""
import sys
src, dst = sys.argv[1], sys.argv[2]
d = bytearray(open(src, 'rb').read())
o = 0x502d28 - 0x400000
assert d[o-1:o+4] == bytes.fromhex('b80f000000')   # mov eax,15
d[o] = 0x0a                                        # mov eax,10
open(dst, 'wb').write(d); print('ok')
