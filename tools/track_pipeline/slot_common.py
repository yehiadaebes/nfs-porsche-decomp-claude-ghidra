import os; RE=os.environ.get('NFS_RE',r'C:\re').rstrip('\\/')+'/'  # project folder; set NFS_RE to use another
import os,sys; sys.path[:0]=[os.path.join(os.path.dirname(os.path.abspath(__file__)),'..',p) for p in ('archives','track_pipeline','real_road')]
import sys,os; sys.path.insert(0,'.')
from warp_lib import *
from scipy.ndimage import gaussian_filter1d
SLOT=os.environ.get('SLOT','forest'); PO=os.environ.get('PO','R15'); OUTN=os.environ.get('OUTN','nagao_v1')
OUTD=RE+'out/%s/GameData/Track/'%OUTN
import os; os.makedirs(OUTD,exist_ok=True)
SRC='%s/GameData/Track/'%SLOT
MIRROR=False
C=Path(np.load('%s_ctr_raw.npy'%SLOT)); SA=0.0; SB=C.L
po=np.frombuffer(open(RE+'bg2_extract/%s/%s.po'%(PO,PO),'rb').read(),'<f4').reshape(-1,3).astype(float)
# smooth lightly, scale so length matches forest
po_s=np.c_[gaussian_filter1d(po[:,0],1.0,mode='nearest'),po[:,1],gaussian_filter1d(po[:,2],1.0,mode='nearest')]
po_s[0]=po[0]; po_s[-1]=po[-1]
# real Nagao: start at the summit (35.2886N 138.9714E) heading south and descend; mirror the BG2 layout
po_s[:,0]*=-1.0
_y=po[:,1]; _yy=(_y-_y.min()) if _y[0]>_y[-1] else (_y.max()-_y)  # always start at the summit and descend
po_s[:,1]=gaussian_filter1d(_yy,2.0,mode='nearest')+300.0/2.0
GPX=os.environ.get('GPX')
if GPX:
    import gp
    _seg=gp.load(GPX)[0][0]; _m=gp.tom(_seg,_seg[0])   # x east, z north (metres)
    _m=np.c_[gaussian_filter1d(_m[:,0],1.0,mode='nearest'),gaussian_filter1d(_m[:,1],1.0,mode='nearest')]
    _m[0]=gp.tom(_seg,_seg[0])[0]; _m[-1]=gp.tom(_seg,_seg[0])[-1]
    _e0,_e1=float(os.environ['ELEV0']),float(os.environ['ELEV1'])
    _dd=np.r_[0,np.cumsum(np.linalg.norm(np.diff(_m,axis=0),axis=1))]
    po_g=np.c_[_m[:,0],_e0+(_e1-_e0)*_dd/_dd[-1],_m[:,1]]
    P=Path(po_g); SCALE=1.0; K=1.0; KS=P.L/(SB-SA)
else:
    _P0=Path(po_s); SCALE=(SB-SA)/_P0.L; P=Path(po_s*SCALE); K=P.L/(SB-SA); KS=K
def f_lat(e,lim=12.0,soft=0.25):
    a=np.abs(e); return np.sign(e)*np.where(a<=lim,a,lim+soft*(a-lim))
def warp_pts(p):
    p=np.asarray(p,float); s,d,dy=C.project(p)
    s2=KS*(s-SA); d2=f_lat(K*d)
    pos,t,n=P.at(s2)
    if MIRROR: d2=-d2
    return np.stack([pos[:,0]+n[:,0]*d2,pos[:,1]+K*dy,pos[:,2]+n[:,1]*d2],-1),s,d
_th=np.unwrap(np.arctan2(P.t[:,1],P.t[:,0])); KAPPA=np.gradient(gaussian_filter1d(_th,8),P.s)
def warp_win(p,center_s,window):
    p=np.asarray(p,float); s,d,dy=C.project(p,window=window,center_s=center_s)
    s2=KS*(s-SA); d2=f_lat(K*d)
    pos,t,n=P.at(s2)
    kap=np.interp(np.clip(s2,0,P.L),P.s,KAPPA)
    inner=np.sign(kap)*d2>0
    R=1.0/np.maximum(np.abs(kap),1e-4); dmax=0.7*R
    capped=np.where(inner&(np.abs(d2)>0),np.sign(d2)*dmax*np.tanh(np.abs(d2)/dmax),d2)
    d2=np.where(R<400,capped,d2)
    return np.stack([pos[:,0]+n[:,0]*d2,pos[:,1]+K*dy,pos[:,2]+n[:,1]*d2],-1)
if __name__=='__main__':
    print('scale',SCALE,'K',K,'forest L',C.L,'P L',P.L, 'min R',1/np.abs(KAPPA).max(), 'frac R<60',(1/np.maximum(np.abs(KAPPA),1e-6)<60).mean())
    print('P y range',P.pts[:,1].min(),P.pts[:,1].max(),'C y',C.pts[:,1].min(),C.pts[:,1].max())
