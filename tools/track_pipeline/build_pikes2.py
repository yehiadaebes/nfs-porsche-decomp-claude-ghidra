import os; RE=os.environ.get('NFS_RE',r'C:\re').rstrip('\\/')+'/'  # project folder; set NFS_RE to use another
import os,sys; sys.path[:0]=[os.path.join(os.path.dirname(os.path.abspath(__file__)),'..',p) for p in ('archives','track_pipeline','real_road')]
import sys; sys.path.insert(0,'.')
from warp_lib import *
from refpack import unrefpack
from rp_enc import refpack_literal
OUTD=RE+'out/pp_test3/'
import os; os.makedirs(OUTD,exist_ok=True)
MIRROR=False
# ---------- paths
C=Path(np.load('corsica_ctr.npy')); _P0=Path(np.load('pikes_ctr.npy')); SCALE=(8162.94-296.39)/_P0.L; P=Path(np.load('pikes_ctr.npy')*SCALE)
print('pikes scale',SCALE)
SA=296.39; SB=8162.94; K=P.L/(SB-SA)
print('Corsica L',C.L,'Pikes L',P.L,'k',K)
def f_lat(e,lim=12.0,soft=0.25):
    a=np.abs(e); return np.sign(e)*np.where(a<=lim,a,lim+soft*(a-lim))
def warp_pts(p,hintsel=None):
    p=np.asarray(p,float); s,d,dy=C.project(p)
    s2=K*(s-SA); d2=f_lat(K*d); 
    pos,t,n=P.at(s2)
    nx=n[:,0]; nz=n[:,1]
    if MIRROR: d2=-d2
    out=np.stack([pos[:,0]+nx*d2,pos[:,1]+K*dy,pos[:,2]+nz*d2],-1)
    return out,s,d

from scipy.ndimage import gaussian_filter1d
_th=np.unwrap(np.arctan2(P.t[:,1],P.t[:,0])); KAPPA=np.gradient(gaussian_filter1d(_th,8),P.s)  # + = turning left (centre on +n side)
def warp_win(p,center_s,window):
    """windowed projection (coherent s per mesh) + inner-bend fold cap"""
    p=np.asarray(p,float); s,d,dy=C.project(p,window=window,center_s=center_s)
    s2=K*(s-SA); d2=f_lat(K*d)
    pos,t,n=P.at(s2)
    kap=np.interp(np.clip(s2,0,P.L),P.s,KAPPA)
    inner=np.sign(kap)*d2>0
    R=1.0/np.maximum(np.abs(kap),1e-4)
    dmax=0.7*R
    capped=np.where(inner&(np.abs(d2)>0), np.sign(d2)*dmax*np.tanh(np.abs(d2)/dmax), d2)
    d2=np.where(R<400,capped,d2)
    out=np.stack([pos[:,0]+n[:,0]*d2,pos[:,1]+K*dy,pos[:,2]+n[:,1]*d2],-1)
    return out
if __name__=='__main__':
    c=Crp('canyon.crp.raw'); b=bytearray(c.b); A=artis(c)
    # ribbon vertex index (RD chunks) for nearest-ribbon test
    rd_pts=[];rd_rib=[]
    meta={}
    for a in A:
        it=mesh_items(a)
        nm=cstr(b,it[b'emaN'][0][3]) if b'emaN' in it else ''
        m=re.match(r'RD(\d+)C \((\d+) PRIMARY\)',nm)
        meta[a['i']]=(nm,it)
        if m:
            tg=it[b'\0\0tv'][0]; V=read_tv(b,tg[3],tg[2])[:,:3]
            rd_pts.append(V); rd_rib+= [int(m.group(2))]*len(V)
    rd_pts=np.vstack(rd_pts); rd_rib=np.array(rd_rib); rtree=cKDTree(rd_pts[:,[0,2]])
    def nearest_rib(p):
        dist,i=rtree.query(p[:,[0,2]]); return rd_rib[i],dist
    stats=collections.Counter()
    # collapse point for dropped meshes: far below Pikes start
    far=np.array([P.pts[0,0],P.pts[0,1]-800.0,P.pts[0,2]])
    for a in A:
        nm,it=meta[a['i']]
        if b'\0\0tv' not in it or b'esaB' not in it: continue
        tv_blocks=it[b'\0\0tv']+it.get(b'\x01\0tv'[:0] or b'x',[])
        # collect all tv blocks (any LOD): tags with last two bytes 'tv'
        blocks=[x for k,v in it.items() if k[2:]==b'tv' for x in v]
        V0=read_tv(b,it[b'\0\0tv'][0][3],it[b'\0\0tv'][0][2])[:,:3]
        bb=struct.unpack_from('<16f',b,it[b'esaB'][0][3]); cen=np.array(bb[11:14])
        mrd=re.match(r'RD(\d+)C \((\d+) PRIMARY\)',nm); mcn=re.match(r'CNK(\d+)[LR] \((\d+) ',nm)
        local = (not mrd and not mcn) and (np.hypot(cen[0],cen[2])<4.0)
        if local: stats['local']+=1; continue
        collapse=False
        if mrd and int(mrd.group(2))!=1: collapse=True
        elif mcn and int(mcn.group(2))!=1: collapse=True
        elif not mrd and not mcn:
            rb,dist=nearest_rib(cen[None]); 
            if rb[0]!=1 and dist[0]<40: collapse=True
        newV0=None
        _cw,_,_=warp_pts(V0.mean(0)[None]); pt=_cw[0].copy(); pt[1]-=300.0
        for (tg,fl,cn,ab) in blocks:
            V=read_tv(b,ab,cn)
            if collapse: W=np.tile(pt,(cn,1))
            else:
                _s0,_,_=C.project(V0.mean(0)[None]); _r=np.linalg.norm(V0-V0.mean(0),axis=1).max()
                W=warp_win(V[:,:3],float(_s0[0]),min(600.0,_r+80.0))
            V[:,:3]=W.astype(np.float32)
            b[ab:ab+16*cn]=V.astype('<f4').tobytes()
            if tg==b'\0\0tv': newV0=W

        # --- triangle cleanup (stretched / overlapping the road): degenerate them
        if (not collapse) and (not mrd) and newV0 is not None:
            import tri_clean as TC
            from topo import rp_tris
            for lod in (0,1,2):
                r=rp_tris(b,it,lod)
                if r is None: continue
                ds,wd,idx,nv_,cnt=r
                if len(idx)%3 or idx.max()>=len(newV0): continue
                st,ov=TC.bad_tris(V0.astype(float),newV0.astype(float),idx)
                bad=st|ov
                if bad.any():
                    T=idx.reshape(-1,3).copy(); T[bad]=T[bad][:,[0]]
                    raw_=T.reshape(-1).astype('u1' if wd==1 else '<u2').tobytes(); b[ds:ds+len(raw_)]=raw_
                    stats['tri_stretch']+=int(st.sum()); stats['tri_overlap']+=int(ov.sum()); stats['tri_meshes']+=1
        # Base bbox
        lo=newV0.min(0); hi=newV0.max(0); ce=(lo+hi)/2; rad=np.linalg.norm(newV0-ce,axis=1).max()
        bo=it[b'esaB'][0][3]
        vals=list(lo)+list(hi)+list(ce)
        struct.pack_into('<9f',b,bo+5*4,*vals); r0=struct.unpack_from('<f',b,bo+15*4)[0]; r1=struct.unpack_from('<f',b,bo+16*4)[0]
        if not collapse:
            struct.pack_into('<f',b,bo+15*4,max(rad,r0)); struct.pack_into('<f',b,bo+16*4,max(rad,r1))
        else:
            struct.pack_into('<f',b,bo+15*4,rad); struct.pack_into('<f',b,bo+16*4,rad)
        stats['collapsed' if collapse else 'warped']+=1
    print(stats)
    out=refpack_literal(bytes(b)); assert unrefpack(out)[0]==bytes(b)
    open(OUTD+'canyon.crp','wb').write(out); print('crp',len(out))
