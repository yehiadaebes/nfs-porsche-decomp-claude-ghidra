import os,sys; sys.path[:0]=[os.path.join(os.path.dirname(os.path.abspath(__file__)),'..',p) for p in ('archives','track_pipeline','real_road')]
import sys,struct,re,collections,math
sys.path.insert(0,'.')
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.spatial import cKDTree
from crp import *
def mesh_items(a):
    it={}
    for tg,fl,cn,o,p in a['items']: it.setdefault(tg,[]).append((tg,fl,cn,p+o))
    return it
def read_tv(b,ab,cn): return np.frombuffer(bytes(b[ab:ab+16*cn]),dtype='<f4').reshape(cn,4).copy()
class Path:
    """smooth 3D path through control points; param by arclength of xz"""
    def __init__(self,P,step=1.0,pad=400.0):
        P=np.asarray(P,float)
        d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P[:,[0,2]],axis=0),axis=1))]
        cs=CubicSpline(d,P,bc_type='natural')
        # dense
        ss=np.arange(0,d[-1],step); pts=cs(ss); 
        # arclength reparam
        seg=np.linalg.norm(np.diff(pts[:,[0,2]],axis=0),axis=1); arc=np.r_[0,np.cumsum(seg)]
        n=int(arc[-1]/step); s=np.arange(0,n)*step
        pts=np.array([np.interp(s,arc,pts[:,k]) for k in range(3)]).T

        self.s=s; self.pts=pts; self.L=s[-1]
        t=np.gradient(pts[:,[0,2]],axis=0); t/=np.linalg.norm(t,axis=1)[:,None]; self.t=t
        self.n=np.c_[-t[:,1],t[:,0]]  # left normal in (x,z)? (rotate +90)
        self.tree=cKDTree(pts[:,[0,2]])
    def at(self,s):
        """position (x,y,z), tangent(2), normal(2) at arclength s with straight extrapolation outside"""
        s=np.asarray(s,float); sc=np.clip(s,0,self.L)
        x=np.interp(sc,self.s,self.pts[:,0]); y=np.interp(sc,self.s,self.pts[:,1]); z=np.interp(sc,self.s,self.pts[:,2])
        tx=np.interp(sc,self.s,self.t[:,0]); tz=np.interp(sc,self.s,self.t[:,1]); nn=np.hypot(tx,tz); tx/=nn; tz/=nn
        ex=s-sc  # extension distance
        x=x+tx*ex; z=z+tz*ex
        return np.stack([x,y,z],-1),np.stack([tx,tz],-1),np.stack([-tz,tx],-1)
    def project(self,p,window=None,center_s=None):
        """p: (N,3). returns s,d(left+),dy"""
        p=np.asarray(p,float)
        if window is None:
            dist,i=self.tree.query(p[:,[0,2]])
        else:
            # restrict to samples within window of center_s
            lo=max(0,int((center_s-window)/1.0)); hi=min(len(self.s),int((center_s+window)/1.0)+1)
            sub=self.pts[lo:hi,[0,2]]; 
            dd=np.linalg.norm(p[:,None,[0,2]]-sub[None],axis=2); i=lo+dd.argmin(1)
        c=self.pts[i]; t=self.t[i]; n=self.n[i]
        dv=p[:,[0,2]]-c[:,[0,2]]
        s=self.s[i]+(dv*t).sum(1); d=(dv*n).sum(1); dy=p[:,1]-c[:,1]
        return s,d,dy
