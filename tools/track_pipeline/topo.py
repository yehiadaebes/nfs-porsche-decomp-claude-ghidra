import sys; sys.path.insert(0,'.')
from warp_lib import *
def rp_tris(b,it,lod=0):
    """returns (abs_offset_of_vI_data, width, idx array) for LOD0 rp, or None"""
    key=bytes([lod,0])+b'rp'
    if key not in it: return None
    tg,fl,cn,o=it[key][0]
    tv=it[bytes([lod,0])+b'tv'][0] if bytes([lod,0])+b'tv' in it else (it[b'\x00\x00tv'][0] if b'\x00\x00tv' in it else None)
    nv=tv[2] if tv else None
    # locate vI header
    blob=b[o:o+4096]
    p=blob.find(b'\x01\x00vI')
    if p<0: return None
    q=blob.find(b'\x01\x00uI',p)
    if q<0: return None
    cnt=struct.unpack_from('<I',blob,q+4)[0]
    dstart=q+8
    width=1 if (nv is not None and nv<=256) else 2
    n=cnt//1 if width==1 else cnt//2
    # cnt may be bytes
    raw=blob[dstart:dstart+cnt]
    if width==1: idx=np.frombuffer(raw,dtype=np.uint8).astype(int)
    else: idx=np.frombuffer(raw,dtype='<u2').astype(int)
    return o+dstart,width,idx,nv,cnt
if __name__=='__main__':
    import re
    c=Crp('canyon.crp.raw'); b=c.b; A=artis(c); ok=bad=0; tot=0
    for a in A:
        it=mesh_items(a); nm=cstr(b,it[b'emaN'][0][3]) if b'emaN' in it else ''
        r=rp_tris(b,it)
        if r is None: continue
        tot+=1
        ds,w,idx,nv,cnt=r
        if idx.max()<nv and len(idx)%3==0: ok+=1
        else:
            bad+=1
            if bad<8: print(nm,nv,w,len(idx),idx.max(),cnt)
    print(tot,ok,bad)
