import os; RE=os.environ.get('NFS_RE',r'C:\re').rstrip('\\/')+'/'  # project folder; set NFS_RE to use another
import numpy as np, networkx as nx
from PIL import Image
from skimage.morphology import skeletonize
from scipy.ndimage import label, binary_fill_holes
from scipy.spatial import cKDTree
base=RE+'road_screenshots/'  # my own map screenshots, not included
fs={'nagao':('nagao.png',(320,50),(355,597)),'pikes':('pikes_peak.png',(225,640),(40,160)),'haruna':('haruna.png',(55,480),(425,115))}
for k,(f,a,b) in fs.items():
    im=np.array(Image.open(base+f).convert('RGB')).astype(int)
    m=(im[...,2]>140)&(im[...,0]<120)&(im[...,1]<70)
    m=binary_fill_holes(m)
    l,n=label(m,np.ones((3,3))); sz=np.bincount(l.ravel()); m=np.isin(l,[i for i in range(1,n+1) if sz[i]>=25])
    sk=skeletonize(m); ys,xs=np.nonzero(sk); arr=np.c_[xs,ys]; idx={tuple(p):i for i,p in enumerate(arr)}
    G=nx.Graph()
    for i,(x,y) in enumerate(arr):
        for dx in (-1,0,1):
            for dy in (-1,0,1):
                j=idx.get((x+dx,y+dy))
                if (dx or dy) and j is not None: G.add_edge(i,j,weight=(dx*dx+dy*dy)**.5)
    comp={}
    for ci,cs in enumerate(nx.connected_components(G)):
        for v in cs: comp[v]=ci
    T=cKDTree(arr)
    ends=[v for v in G if G.degree(v)==1]
    cand=[]
    for v in ends:
        for j in T.query_ball_point(arr[v],130):
            if comp[j]!=comp[v]: cand.append((np.linalg.norm(arr[v]-arr[j]),v,j))
    cand.sort()
    import networkx as _nx
    for w,v,j in cand:
        if not _nx.has_path(G,v,j): G.add_edge(v,j,weight=w*2)
    near=lambda p:int(np.argmin(((arr-np.array(p))**2).sum(1)))
    s,e=near(a),near(b); path=arr[nx.shortest_path(G,s,e,weight='weight')].astype(float)
    d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(path,axis=0),axis=1))]
    print(k,'path px',len(path),'len',round(d[-1]))
    np.save(k+'_px2.npy',path)
