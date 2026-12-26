"""Porsche_grid9c.exe -> Porsche_evo1.exe : replace the hard-coded game-year progression table (17 years) with an 18-year one.
The year table at 0x5B8670 drives the dealer's 'current year' (one step per first-time tournament completion).
New table is stored in the zero padding at the end of .rdata (VA 0x5CAF10) and the 5 code references are redirected."""
import struct,sys
src,dst=sys.argv[1],sys.argv[2]
YEARS=[1950,1954,1959,1962,1967,1972, 1973,1974,1975,1978,1982,1988, 1989,1993,1996,1997,1999,2000]
d=bytearray(open(src,'rb').read())
NEW=0x5CAF10; off=lambda va:va-0x400000
old=struct.unpack_from('<17I',d,off(0x5B8670)); assert list(old)==[1950,1956,1960,1965,1969,1970,1973,1975,1978,1982,1988,1989,1993,1996,1997,1999,2000]
assert set(d[0x1b2000+NEW-0x5b2000:0x1b2000+NEW-0x5b2000+0x48])=={0}
struct.pack_into('<18I',d,0x1b2000+NEW-0x5b2000,*YEARS)
def patch(va,oldb,newb):
    o=off(va); assert bytes(d[o:o+len(oldb)])==oldb,hex(va); d[o:o+len(newb)]=newb
p=lambda x:struct.pack('<I',x)
patch(0x503bc4,b'\xb8\x70\x86\x5b\x00',b'\xb8'+p(NEW))
patch(0x503bcd,b'\x3d\xb0\x86\x5b\x00',b'\x3d'+p(NEW+17*4))
patch(0x503bd8,b'\x3d\xb4\x86\x5b\x00',b'\x3d'+p(NEW+18*4))
patch(0x503be1,b'\x8b\x0c\x8d\x74\x86\x5b\x00',b'\x8b\x0c\x8d'+p(NEW+4))
patch(0x504af4,b'\x8b\x04\x85\x70\x86\x5b\x00',b'\x8b\x04\x85'+p(NEW))
open(dst,'wb').write(d); print('wrote',dst,len(d))
