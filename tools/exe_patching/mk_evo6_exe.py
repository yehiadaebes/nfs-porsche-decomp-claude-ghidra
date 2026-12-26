"""Porsche_evo5.exe -> Porsche_evo6.exe : used-car lot keeps every older car available.
The lot (list at 0x691b88) is rebuilt on every market update by 0x4f80c0 from the car list in file order:
  * a car is only added if rand%60 >= table[age] (table at 0x5b7a10, ages 0..59; values up to 80 = never)
  * the lot holds at most 0x19 = 25 cars; when full, the OLDEST entry is evicted -> early cars (356, 356A...) drop out
Patch: table all zeros (every car older than 1 year always offered) and cap 25 -> 127."""
import struct,sys
d=bytearray(open(sys.argv[1],'rb').read()); o=lambda va:va-0x400000
assert d[o(0x4f8171):o(0x4f8171)+3]==bytes.fromhex('83f919')
d[o(0x4f8171)+2]=0x7f
t=o(0x5b7a10); old=struct.unpack_from('<60I',d,t); assert old[0]==5 and max(old)==80
struct.pack_into('<60I',d,t,*([0]*60))
open(sys.argv[2],'wb').write(d); print('ok')
