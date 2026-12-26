from slot_common import *
import tri_clean as TC, slot_common as _NC; TC.B=_NC
from topo import rp_tris
from refpack import unrefpack
from rp_enc import refpack_literal
c=Crp('%s.crp.raw'%SLOT); b=bytearray(c.b); A=artis(c)
rd_pts=[];rd_rib=[];meta={}
for a in A:
    it=mesh_items(a); nm=cstr(b,it[b'emaN'][0][3]) if b'emaN' in it else ''
    m=re.match(r'RD(\d+)C \((\d+) PRIMARY\)',nm); meta[a['i']]=(nm,it)
    if m:
        tg=it[b'\0\0tv'][0]; V=read_tv(b,tg[3],tg[2])[:,:3]; rd_pts.append(V); rd_rib+=[int(m.group(2))]*len(V)
rd_pts=np.vstack(rd_pts); rd_rib=np.array(rd_rib); rtree=cKDTree(rd_pts[:,[0,2]])
def nearest_rib(p):
    dist,i=rtree.query(p[:,[0,2]]); return rd_rib[i],dist
stats=collections.Counter()
for a in A:
    nm,it=meta[a['i']]
    if b'\0\0tv' not in it or b'esaB' not in it: continue
    blocks=[x for k,v in it.items() if k[2:]==b'tv' for x in v]
    V0=read_tv(b,it[b'\0\0tv'][0][3],it[b'\0\0tv'][0][2])[:,:3]
    bb=struct.unpack_from('<16f',b,it[b'esaB'][0][3]); cen=np.array(bb[11:14])
    mrd=re.match(r'RD(\d+)C \((\d+) PRIMARY\)',nm); mcn=re.match(r'CNK(\d+)[LR] \((\d+) ',nm)
    if (not mrd and not mcn) and np.hypot(cen[0],cen[2])<4.0: stats['local']+=1; continue
    collapse=False
    if mrd and int(mrd.group(2))!=1: collapse=True
    elif mcn and int(mcn.group(2))!=1: collapse=True
    elif not mrd and not mcn:
        rb,dist=nearest_rib(cen[None])
        if rb[0]!=1 and dist[0]<40: collapse=True
    newV0=None
    _cw,_,_=warp_pts(V0.mean(0)[None]); pt=_cw[0].copy(); pt[1]-=300.0
    _s0,_,_=C.project(V0.mean(0)[None]); _r=np.linalg.norm(V0-V0.mean(0),axis=1).max()
    for (tg,fl,cn,ab) in blocks:
        V=read_tv(b,ab,cn)
        W=np.tile(pt,(cn,1)) if collapse else warp_win(V[:,:3],float(_s0[0]),min(600.0,_r+80.0))
        V[:,:3]=W.astype(np.float32); b[ab:ab+16*cn]=V.astype('<f4').tobytes()
        if tg==b'\0\0tv': newV0=W
    if (not collapse) and (not mrd) and newV0 is not None:
        for lod in (0,1,2):
            try: r=rp_tris(b,it,lod)
            except Exception: r=None
            if r is None: continue
            ds,wd,idx,nv_,cnt=r
            if len(idx)%3 or idx.max()>=len(newV0): continue
            st,ov=TC.bad_tris(V0.astype(float),newV0.astype(float),idx); bad=st|ov
            if bad.any():
                T=idx.reshape(-1,3).copy(); T[bad]=T[bad][:,[0]]
                raw_=T.reshape(-1).astype('u1' if wd==1 else '<u2').tobytes(); b[ds:ds+len(raw_)]=raw_
                stats['tri_stretch']+=int(st.sum()); stats['tri_overlap']+=int(ov.sum()); stats['tri_meshes']+=1
    lo=newV0.min(0); hi=newV0.max(0); ce=(lo+hi)/2; rad=np.linalg.norm(newV0-ce,axis=1).max()
    bo=it[b'esaB'][0][3]
    struct.pack_into('<9f',b,bo+5*4,*(list(lo)+list(hi)+list(ce)))
    r0=struct.unpack_from('<f',b,bo+15*4)[0]; r1=struct.unpack_from('<f',b,bo+16*4)[0]
    if not collapse: struct.pack_into('<f',b,bo+15*4,max(rad,r0)); struct.pack_into('<f',b,bo+16*4,max(rad,r1))
    else: struct.pack_into('<f',b,bo+15*4,rad); struct.pack_into('<f',b,bo+16*4,rad)
    stats['collapsed' if collapse else 'warped']+=1
print(stats)
# ---- SimD + Vis
b0=c.b
ent=lambda t:[x for x in c.ents if x['tag']==t][0]
e=ent(b'DmiS'); n=e['len']//80
F=np.frombuffer(b0[e['abs']:e['abs']+e['len']],'<f4').reshape(n,20).astype(np.float64).copy()
pos=F[:,1:4]
rb,dist=nearest_rib(pos)
_idx=np.arange(n); _st=np.linalg.norm(np.diff(pos,axis=0),axis=1); _j=int(np.nonzero(_st>40)[0][0])+1; print('main simd recs',_j); _s,_d,_=C.project(pos); park=((rb!=1)&(dist<40))|(_idx>=_j)|(np.abs(_d)>40)
print('simd',n,'park (near other ribbon)',park.sum(),'dist pct',np.percentile(dist,[50,90,99,100]))
Wp,s,d=warp_pts(pos)
eps=0.5
def wdir(v):
    w,_,_=warp_pts(pos+eps*v); x=w-Wp; return x/np.linalg.norm(x,axis=1,keepdims=True)
nv=[wdir(F[:,4:7]),wdir(F[:,7:10]),wdir(F[:,10:13])]
nrm=lambda x:x/np.linalg.norm(x,axis=1,keepdims=True)
f=nv[1]; r=nrm(nv[2]-(nv[2]*f).sum(1,keepdims=True)*f); u=np.cross(f,r); u=u*np.sign((u*nv[0]).sum(1,keepdims=True)+1e-12)
nv=[nrm(u),f,r]
G=F.copy(); G[:,1:4]=Wp
for i,v in enumerate(nv): G[:,4+3*i:7+3*i]=v
G[:,16:20]=F[:,16:20]*K
xz=G[~park][:,[1,3]]; lo_,hi_=xz.min(0),xz.max(0); gx=np.stack(np.meshgrid(np.linspace(lo_[0],hi_[0],81),np.linspace(lo_[1],hi_[1],161)),-1).reshape(-1,2)
dd,_=cKDTree(xz).query(gx); i=np.argmax(dd); farp=np.array([gx[i,0],-800.0,gx[i,1]]); G[park,1:4]=farp
b[e['abs']:e['abs']+e['len']]=G.astype('<f4').tobytes()
v=ent(b' siV'); nf=v['len']//12
V2=np.zeros((nf,3),'<f4'); V2[:,0]=2.0e6+np.arange(nf)*10.0; V2[:,2]=2.0e6
b[v['abs']:v['abs']+nf*12]=V2.tobytes(); print('vis pts',nf)
out=refpack_literal(bytes(b)); assert unrefpack(out)[0]==bytes(b)
open(OUTD+SLOT+'.crp','wb').write(out); print('crp',len(out))
