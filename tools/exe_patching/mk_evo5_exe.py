"""Porsche_evo4.exe -> Porsche_evo5.exe : bigger game heap (FILE_load 'unable to reserve memory' errors).
 - 0x554b5b : default heap size 0xC00000 (12 MB) -> 0x2000000 (32 MB)
 - 0x4679da/0x4679e9/0x467f45/0x467f54 : 'Increased texture allocation' heap 0x1800000 (24 MB) -> 0x3000000 (48 MB)"""
import struct,sys
d=bytearray(open(sys.argv[1],'rb').read()); o=lambda va:va-0x400000
def p(va,old,new,pre):
    assert d[o(va)-len(pre):o(va)]==pre and struct.unpack_from('<I',d,o(va))[0]==old,(hex(va),d[o(va)-1:o(va)+4].hex())
    struct.pack_into('<I',d,o(va),new)
p(0x554b5c,0xc00000,0x2000000,b'\xbe')
for va in (0x4679db,0x4679ea,0x467f46,0x467f55): p(va,0x1800000,0x3000000,b'\x68')
open(sys.argv[2],'wb').write(d); print('ok')
