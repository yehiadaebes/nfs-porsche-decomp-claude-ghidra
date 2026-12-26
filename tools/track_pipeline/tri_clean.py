import sys; sys.path.insert(0,'.')
import numpy as np, struct
from topo import *
import build_pikes2 as B
BARY=np.array([[1/3,1/3,1/3],[.5,.5,0],[0,.5,.5],[.5,0,.5],[.75,.25,0],[.25,.75,0],[0,.75,.25],[0,.25,.75],[.75,0,.25],[.25,0,.75],[.6,.2,.2],[.2,.6,.2],[.2,.2,.6]])
def in_corr(tree,pts,P_pts,xyz,rad=6.0,dyl=3.5):
    idx=tree.query_ball_point(xyz[:,[0,2]],rad); out=np.zeros(len(xyz),bool)
    for k,(ix,v) in enumerate(zip(idx,xyz)):
        if ix and (np.abs(P_pts[ix,1]-v[1])<dyl).any(): out[k]=True
    return out
def bad_tris(V,W,idx):
    T=idx.reshape(-1,3); a,b_,c=V[T[:,0]],V[T[:,1]],V[T[:,2]]; wa,wb,wc=W[T[:,0]],W[T[:,1]],W[T[:,2]]
    me0=np.max([np.linalg.norm(a-b_,axis=1),np.linalg.norm(b_-c,axis=1),np.linalg.norm(c-a,axis=1)],axis=0)
    me1=np.max([np.linalg.norm(wa-wb,axis=1),np.linalg.norm(wb-wc,axis=1),np.linalg.norm(wc-wa,axis=1)],axis=0)
    stretch=(me1>1.8*me0+5)
    # overlap
    S0=(BARY[None,:,:,None]*np.stack([a,b_,c],1)[:,None,:,:]).sum(2).reshape(-1,3)
    S1=(BARY[None,:,:,None]*np.stack([wa,wb,wc],1)[:,None,:,:]).sum(2).reshape(-1,3)
    n1=in_corr(B.P.tree,None,B.P.pts,S1); n0=in_corr(B.C.tree,None,B.C.pts,S0)
    ov=(n1&~n0).reshape(-1,len(BARY)).any(1)
    return stretch,ov
