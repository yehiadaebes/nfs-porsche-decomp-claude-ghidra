import struct,collections
class Crp:
    def __init__(s,path):
        b=open(path,'rb').read(); s.b=b
        s.tag,s.flags,s.n,s.off=struct.unpack_from('<4sIII',b,0)
        s.extra=s.flags>>5
        base=0+s.off*16+s.extra*16
        s.base=base; s.ents=[]
        for i in range(s.n):
            p=base+16*i
            t,f,a,o=struct.unpack_from('<4sIII',b,p)
            ab=p+o if f&2 else o
            s.ents.append(dict(i=i,pos=p,tag=t,flags=f,a=a,off=o,abs=ab))
        so=sorted(set(e['abs'] for e in s.ents)|{len(b)})
        for e in s.ents:
            k=so.index(e['abs']); e['len']=so[k+1]-e['abs']
        s.extra_blocks=[b[16+16*i:32+16*i] for i in range(s.extra)]

def cstr(b,o):
    e=b.index(b'\0',o); return b[o:e].decode('latin-1')
def artis(c):
    b=c.b; out=[]
    for i in range(c.extra):
        t,f,cnt,o=struct.unpack_from('<4s3I',b,16+16*i); ab=16+16*i+16*o
        items=[]
        for k in range(cnt):
            tg,fl,cn,of=struct.unpack_from('<4s3I',b,ab+16*k)
            # offset field relative to item pos? try both
            items.append((tg,fl,cn,of,ab+16*k))
        out.append(dict(i=i,items=items))
    return out
