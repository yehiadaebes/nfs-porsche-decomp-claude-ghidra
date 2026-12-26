import os,re,numpy as np
D=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','gpx','')  # the gpx folder of this repository
def load(n):
    t=open(D+n).read(); trks=re.findall(r'<trk>.*?</trk>',t,re.S); 
    segs=[np.array(re.findall(r'<trkpt lat="([-\d.]+)" lon="([-\d.]+)"',s),float) for s in trks]
    rte=np.array(re.findall(r'<rtept lat="([-\d.]+)" lon="([-\d.]+)"',t),float)
    return segs,rte,t
def tom(ll,ref):
    R=6371008.8; lat0=np.radians(ref[0])
    return np.c_[(np.radians(ll[:,1]-ref[1]))*R*np.cos(lat0),np.radians(ll[:,0]-ref[0])*R]
if __name__=='__main__':
    for n in ('nagao_pass','haruna','pikes_peak'):
        segs,rte,t=load(n+'.gpx'); print(n,'trk',len(segs),[len(s) for s in segs],'rte',len(rte), re.findall(r'<name>(.*?)</name>',t)[:3])
        p=segs[0]; m=tom(p,p[0]); d=np.linalg.norm(np.diff(m,axis=0),axis=1); print(' start',p[0],'end',p[-1],'len km',d.sum()/1000,'spacing med/max',np.median(d),d.max())
