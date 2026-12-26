"""festrings.loc reader/writer. Layout: LOCH header (7 language offsets), LOCI (id->index u16 pairs), 7x LOCL (u32 offsets, NUL-terminated strings)."""
import struct,sys
def read(path):
    d=open(path,'rb').read()
    assert d[:4]==b'LOCH'
    hsz,ver,nl=struct.unpack_from('<III',d,4)
    offs=struct.unpack_from('<%dI'%nl,d,16)
    assert d[hsz:hsz+4]==b'LOCI'
    isz,cnt=struct.unpack_from('<II',d,hsz+4)
    idx=[struct.unpack_from('<HH',d,hsz+16+4*i) for i in range(cnt)]
    langs=[]
    for L in range(nl):
        b=offs[L]; assert d[b:b+4]==b'LOCL'
        size,_,c=struct.unpack_from('<III',d,b+4)
        so=struct.unpack_from('<%dI'%c,d,b+16)
        strs=[]
        for o in so:
            e=d.index(b'\0',b+o); strs.append(d[b+o:e])
        langs.append(strs)
    return dict(head=d[:hsz],ver=ver,idx=idx,langs=langs,hsz=hsz,tail=None)
def write(m,path):
    nl=len(m['langs']); idx=m['idx']; cnt=len(idx)
    loci=b'LOCI'+struct.pack('<II',16+4*cnt,cnt)+b'\0'*4+b''.join(struct.pack('<HH',a,b) for a,b in idx)
    blocks=[]
    for strs in m['langs']:
        tbl=16+4*len(strs); body=b''; offs=[]
        for s in strs: offs.append(tbl+len(body)); body+=s+b'\0'
        if (tbl+len(body))%4: body+=b'\0'*(4-(tbl+len(body))%4)
        size=tbl+len(body)
        blocks.append(b'LOCL'+struct.pack('<III',size,0,len(strs))+b''.join(struct.pack('<I',o) for o in offs)+body)
    hsz=m['hsz']; start=hsz+len(loci); offs=[]; p=start
    for b in blocks: offs.append(p); p+=len(b)
    head=b'LOCH'+struct.pack('<III',hsz,m['ver'],nl)+b''.join(struct.pack('<I',o) for o in offs)
    head+=b'\0'*(hsz-len(head))
    open(path,'wb').write(head+loci+b''.join(blocks))
if __name__=='__main__':
    m=read(sys.argv[1]); write(m,sys.argv[2])
    print(open(sys.argv[1],'rb').read()==open(sys.argv[2],'rb').read())
