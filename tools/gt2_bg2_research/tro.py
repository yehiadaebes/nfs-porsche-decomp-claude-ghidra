import struct
class Tro:
    def __init__(s,path):
        b=open(path,'rb').read(); s.b=b
        u32=lambda o:struct.unpack_from('<I',b,o)[0]
        s.off_chunks=u32(0x10); s.off_lodlook=u32(0x14); s.off_loddata=u32(0x18); s.off_1c=u32(0x1c); s.off_20=u32(0x20)
        o=s.off_chunks
        s.vfinish=struct.unpack_from('<h',b,o+2)[0]; s.nchunks=struct.unpack_from('<H',b,o+4)[0]; s.unkcount=struct.unpack_from('<H',b,o+6)[0]
        s.unkoff=u32(o+8); s.choffs=[u32(o+12+4*i) for i in range(s.nchunks)]
        s.chunks=[s.parse_chunk(i) for i in range(s.nchunks)]
    def parse_shape(s,o):
        b=s.b; u32=lambda x:struct.unpack_from('<I',b,x)[0]
        voff=u32(o); lists=[u32(o+4+4*i) for i in range(8)]; off24=u32(o+0x24); off28=u32(o+0x28)
        nv=u32(o+0x2c); cnts=list(struct.unpack_from('<8H',b,o+0x30)); n24=u32(o+0x40)
        verts=[struct.unpack_from('<hhh',b,voff+8*k) for k in range(nv)] if voff else []
        polys=[]
        for li in range(8):
            for j in range(cnts[li]):
                r=b[lists[li]+12*j:lists[li]+12*j+12]; polys.append((li,r))
        return dict(voff=voff,nv=nv,cnts=cnts,verts=verts,polys=polys,n24=n24,off24=off24,lists=lists)
    def parse_chunk(s,i):
        b=s.b; o=s.choffs[i]; u32=lambda x:struct.unpack_from('<I',b,x)[0]
        c=dict(o=o,prev=struct.unpack_from('<H',b,o)[0],next=struct.unpack_from('<H',b,o+2)[0])
        c['vcoord']=struct.unpack_from('<h',b,o+0x12)[0]
        c['v18']=struct.unpack_from('<3i',b,o+0x18); c['v24']=struct.unpack_from('<3h',b,o+0x24)
        c['center']=struct.unpack_from('<3i',b,o+0x30)
        c['off94']=u32(o+0x94); c['offbound']=u32(o+0x98); c['off9c']=u32(o+0x9c); c['offa0']=u32(o+0xa0)
        c['shape']=s.parse_shape(o+0xa4)
        c['shape94']=s.parse_shape(c['off94']) if c['off94'] else None
        return c

def poly_idx(r):
    prim=r[11]
    quad = prim in (0x28,0x2c,0x38,0x3c)
    idx=[r[0], r[1]>>1, r[2]>>2]
    if quad: idx.append(r[4])
    return prim,idx
def world(c,v):
    return (c['center'][0]/65536+v[0]/64.0, c['center'][2]/65536+v[1]/64.0, c['center'][1]/65536+v[2]/64.0)
def tris_of(c,shape='shape',lists=(0,1,2,3,4,5,6,7)):
    sh=c[shape]; v=sh['verts']; out=[]
    for li,r in sh['polys']:
        if li not in lists: continue
        prim,idx=poly_idx(r)
        if max(idx)>=len(v): continue
        if len(idx)==3: out.append((li,prim,idx))
        else: out+= [(li,prim,[idx[0],idx[1],idx[2]]),(li,prim,[idx[1],idx[2],idx[3]])]
    return out
