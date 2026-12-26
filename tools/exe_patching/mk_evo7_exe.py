import sys
src,dst=sys.argv[1],sys.argv[2]
d=bytearray(open(src,'rb').read())
o=0x4f1b95-0x400000
assert d[o:o+2]==bytes([0x75,0x5c]) and d[o-10:o-4]==bytes([0x81,0xb8,0xac,0x01,0x00,0x00])
d[o:o+2]=b'\x90\x90'   # gear-ratio tuning panel for every car (was: only class_id 504)
open(dst,'wb').write(d)
print('ok')
