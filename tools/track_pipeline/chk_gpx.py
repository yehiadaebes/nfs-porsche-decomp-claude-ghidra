import sys,os; sys.path.insert(0,'.')
from slot_common import *
from refpack import unrefpack
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
raw,_=unrefpack(open(OUTD+SLOT+'.crp','rb').read()); open('chk_new.raw','wb').write(raw)
c=Crp('chk_new.raw'); b=c.b; A=artis(c); rows=[]
for a in A:
    it=mesh_items(a); nm=cstr(b,it[b'emaN'][0][3]) if b'emaN' in it else ''
    m=re.match(r'RD(\d+)C \((\d+) PRIMARY\)',nm)
    if m and m.group(2)=='1':
        tg=it[b'\0\0tv'][0]; V=read_tv(b,tg[3],tg[2])[:,:3]; s,d,dy=P.project(V); rows.append((int(m.group(1)),V.mean(0),np.abs(d).max(),np.ptp(V[:,1])))
rows.sort(key=lambda r:r[0]); md=np.array([r[2] for r in rows]); print('chunks',len(rows),'max|d| pct',np.percentile(md,[50,99,100]))
ds=[np.linalg.norm(rows[i+1][1]-rows[i][1]) for i in range(len(rows)-1)]; print('chunk step',min(ds),max(ds))
e=[x for x in c.ents if x['tag']==b'DmiS'][0]; n=e['len']//80
F=np.frombuffer(b[e['abs']:e['abs']+e['len']],'<f4').reshape(n,20).astype(float); pos=F[:,1:4]; m=pos[:,1]>-700
s,d,_=P.project(pos); print('simd main',m.sum(),'max|d|',np.abs(d[m]).max(),'max step',np.linalg.norm(np.diff(pos[m],axis=0),axis=1).max())
rec=np.frombuffer(open(OUTD+SLOT+'.edg','rb').read()[4:],dtype=np.dtype([('t','<u4'),('p','<f4',(6,))])); p0=rec['p'][:,:3]; p1=rec['p'][:,3:]
sx,_,_=P.project(p0); h=np.histogram(sx,bins=np.arange(0,P.L+100,100))[0]; print('100m bins with <3 edges:',(h<3).sum(),'of',len(h))
fig,ax=plt.subplots(1,2,figsize=(16,7)); ax[0].plot(P.pts[:,0],P.pts[:,2],'r-',lw=.8); cen=np.array([r[1] for r in rows]); ax[0].plot(cen[:,0],cen[:,2],'b.',ms=3); ax[0].plot(pos[m,0],pos[m,2],'g.',ms=1); ax[0].set_aspect('equal')
tag=rec['t']&0xff
for t,col in ((0,'k'),(16,'b'),(32,'g'),(96,'r')):
    mm=tag==t; ax[1].plot(np.c_[p0[mm,0],p1[mm,0]].T,np.c_[p0[mm,2],p1[mm,2]].T,col+'-',lw=.5)
ax[1].set_aspect('equal'); plt.savefig('chk_%s.png'%SLOT,dpi=60)
