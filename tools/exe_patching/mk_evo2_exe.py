"""Porsche_grid9c.exe -> Porsche_evo2.exe : edit the first 5 entries of the game-year table (0x5B8670) in place (Classic era years)."""
import struct,sys
d=bytearray(open(sys.argv[1],'rb').read()); o=0x5B8670-0x400000
assert list(struct.unpack_from('<5I',d,o))==[1950,1956,1960,1965,1969]
struct.pack_into('<5I',d,o,1950,1954,1959,1962,1967)
open(sys.argv[2],'wb').write(d); print(struct.unpack_from('<17I',d,o))
