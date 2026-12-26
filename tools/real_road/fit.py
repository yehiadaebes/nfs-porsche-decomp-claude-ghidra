import sys,os,subprocess; PIPE=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','track_pipeline'); sys.path.insert(0,PIPE)
import numpy as np
from scipy.ndimage import gaussian_filter1d
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
def resamp(p,n):
    d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]; t=np.linspace(0,d[-1],n)
    return np.c_[np.interp(t,d,p[:,0]),np.interp(t,d,p[:,1])],d[-1]
def smooth(p,sig): return np.c_[gaussian_filter1d(p[:,0],sig,mode='nearest'),gaussian_filter1d(p[:,1],sig,mode='nearest')]
def proc(A,B,refl):
    a=A-A.mean(0); b=B-B.mean(0)
    if refl: b=b*np.array([-1,1])
    U,S,Vt=np.linalg.svd(a.T@b); R=U@Vt
    if np.linalg.det(R)<0: U[:,-1]*=-1; R=U@Vt
    s=S.sum()/(b**2).sum(); bb=s*b@R.T
    # note: best rotation mapping b->a
    return np.sqrt(((a-bb)**2).sum(1).mean())/np.sqrt((a**2).sum(1).mean()), bb+A.mean(0), s
def game(slot,po):
    env=dict(os.environ,SLOT=slot,PO=po,OUTN='tmp_cmp')
    subprocess.run([sys.executable,'-c',"import sys;sys.path.insert(0,sys.argv[1]);import numpy as np\nfrom slot_common import *\nnp.save('g_%s.npy',np.c_[P.pts[:,0],P.pts[:,2],P.pts[:,1]])"%slot,PIPE],env=env,check=True,capture_output=True)
    return np.load('g_%s.npy'%slot)
cfg={'nagao':('forest','R15',None),'haruna':('foothills','R05',7890.0),'pikes':(None,None,4506.0)}
res={}
fig,ax=plt.subplots(3,3,figsize=(18,18))
for r,(k,(slot,po,km)) in enumerate(cfg.items()):
    real=np.load(k+'_px2.npy'); real=real*np.array([1,-1]); real=smooth(real,1.2)
    if slot: G=game(slot,po)[:,:2]
    else:
        from warp_lib import Path
        Pk=Path(np.load('pikes_ctr.npy')*1.8201180009254974); G=Pk.pts[:,[0,2]]
    G=smooth(G,3)
    Gr,Lg=resamp(G,2000); best=None
    R200,Lr=resamp(real,200)
    for refl in (0,1):
      for rev in (0,1):
        for frac in np.arange(0.25,1.001,0.05):
            w=int(2000*frac)
            for st in range(0,2000-w+1,25):
                seg=Gr[st:st+w]; seg=seg[::-1] if rev else seg
                S200,_=resamp(seg,200); e,fit,s=proc(R200,S200,refl)
                if best is None or e<best[0]: best=(e,refl,rev,frac,st,fit,S200)
    e,refl,rev,frac,st,fit,S200=best
    # also report best for refl 0 vs 1 (rev=0 only)
    alt={}
    for refl_ in (0,1):
        bb=None
        for frac_ in np.arange(0.25,1.001,0.05):
            w=int(2000*frac_)
            for st_ in range(0,2000-w+1,25):
                S,_=resamp(Gr[st_:st_+w],200); e_,_,_=proc(R200,S,refl_)
                if bb is None or e_<bb[0]: bb=(e_,frac_,st_)
        alt[refl_]=bb
    print(k,'best rms-rel %.3f refl=%d rev=%d window frac %.2f start %.2f'%(e,refl,rev,frac,st/2000),'| same-direction: no-mirror %.3f (frac %.2f start %.2f) mirror %.3f (frac %.2f start %.2f)'%(alt[0][0],alt[0][1],alt[0][2]/2000,alt[1][0],alt[1][1],alt[1][2]/2000), 'real len px',Lr)
    res[k]=alt
    a=ax[r]; a[0].plot(real[:,0],real[:,1],'r-'); a[0].plot(*real[0],'go'); a[0].set_aspect('equal'); a[0].set_title(k+' REAL (Google Maps trace, north up, green=start)')
    a[1].plot(G[:,0],G[:,1],'b-',lw=.8); a[1].plot(*G[0],'go'); a[1].set_aspect('equal'); a[1].set_title('GAME centreline (x,z)')
    a[2].plot(R200[:,0]-R200[:,0].mean(),R200[:,1]-R200[:,1].mean(),'r-',label='real'); a[2].plot(fit[:,0]-R200[:,0].mean(),fit[:,1]-R200[:,1].mean(),'b-',label='game best-fit section'); a[2].set_aspect('equal'); a[2].legend(); a[2].set_title('overlay, best fit err %.0f%%  (mirror=%d, reversed=%d, window %.0f%% of game)'%(e*100,refl,rev,frac*100))
plt.tight_layout(); plt.savefig('real_vs_game_routes.png',dpi=55)
