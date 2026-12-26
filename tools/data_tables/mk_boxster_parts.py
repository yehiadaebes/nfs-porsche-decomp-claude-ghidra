# Adds 996 engine parts (and supercharger kit) to the Boxster allowed-part lists.
# usage: python mk_boxster_parts.py <in nfs5.car> <out nfs5.car>   (optionally patches a save: see end)
import struct,sys
ADD=[567,568,569,570,572,573,574,575,581,582,586,587,588,589,590,591,592,593,562,563,564,584,585]
def patch(rec):
    r=bytearray(rec); n=struct.unpack_from('<H',r,814)[0]
    lst=[struct.unpack_from('<H',r,816+2*k)[0] for k in range(n)]
    new=lst+[p for p in ADD if p not in lst]; assert len(new)<=61
    struct.pack_into('<H',r,814,len(new))
    for k,p in enumerate(new): struct.pack_into('<H',r,816+2*k,p)
    return bytes(r)
car=bytearray(open(sys.argv[1],'rb').read())
for i in (60,66,106): car[i*1648:(i+1)*1648]=patch(bytes(car[i*1648:(i+1)*1648]))
open(sys.argv[2],'wb').write(car)
