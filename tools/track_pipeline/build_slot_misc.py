from slot_common import *
import math
# ---- scn
def warp1(p):
    w,s,d=warp_pts(np.array([p],float)); s=s[0]
    _,tc,_=C.at(np.array([s])); _,tp,_=P.at(np.array([KS*(s-SA)]))
    a=lambda t:math.atan2(t[0][1],t[0][0]); return w[0],a(tp)-a(tc)
def rot(v,dl):
    c,s=math.cos(dl),math.sin(dl); x,y,z=v; return (c*x-s*z,y,s*x+c*z)
f6=lambda v:' '.join('%.6f'%x for x in v)
def do_scn(raw):
    L=raw.decode('latin1').split('\r\n'); i=0; out=[]; n=0
    while i<len(L):
        l=L[i]; m=re.match(r'^(TRIGGER|GEOM|CAMERA|AUDIO)_ELEMENT (\d+)$',l)
        if not m: out.append(l); i+=1; continue
        kind=m.group(1); blk=[l]; i+=1
        pos=[float(x) for x in L[i].split()]; npos,dl=warp1(pos); blk.append(f6(npos)); i+=1
        if kind!='AUDIO':
            rows=[[float(x) for x in r.split()] for r in L[i].split('\t')]
            ident=all(abs(rows[a][b]-(1.0 if a==b else 0.0))<1e-6 for a in range(3) for b in range(3))
            if kind=='CAMERA' and ident: nr=rows
            else:
                nr=[[0]*3 for _ in range(3)]
                for col in range(3):
                    v=rot((rows[0][col],rows[1][col],rows[2][col]),dl)
                    for r_ in range(3): nr[r_][col]=v[r_]
            blk.append('\t'.join(f6(r) for r in nr)); i+=1
        if kind=='TRIGGER':
            pr=L[i].split(); i+=1
            b2=L[i].split('\t'); p1=[float(x) for x in b2[0].split()]; p2=[float(x) for x in b2[1].split()]; i+=1
            w1,_=warp1(p1); w2,_=warp1(p2)
            old=math.dist((p1[0],p1[2]),(p2[0],p2[2])); new=math.dist((w1[0],w1[2]),(w2[0],w2[2]))
            if abs(float(pr[3])-old)<0.05*old+0.05: pr[3]='%.6f'%new
            blk.append(' '.join(pr)); blk.append(f6(w1)+'\t'+f6(w2))
            parts=L[i].split('\t'); i+=1; np_=[]
            for q in parts:
                q=q.split()
                if len(q)==4 and any(abs(float(x))>0 for x in q[1:]):
                    v=rot(tuple(float(x) for x in q[1:]),dl); q=[q[0]]+['%.6f'%x for x in v]
                np_.append(' '.join(q))
            blk.append('\t'.join(np_))
        out+=blk; n+=1
    return '\r\n'.join(out).encode('latin1'),n
for f in [g for g in os.listdir(SRC) if g.lower().endswith('.scn')]:
    o,n=do_scn(open(SRC+f,'rb').read()); open(OUTD+f,'wb').write(o); print(f,n)
# ---- edg
c=Crp('%s.crp.raw'%SLOT); b=c.b; A=artis(c)
p1=[];pO=[]
for a in A:
    it=mesh_items(a); nm=cstr(b,it[b'emaN'][0][3]) if b'emaN' in it else ''
    m=re.match(r'RD(\d+)C \((\d+) PRIMARY\)',nm)
    if m:
        tg=it[b'\0\0tv'][0]; V=read_tv(b,tg[3],tg[2])[:,[0,2]]; (p1 if m.group(2)=='1' else pO).append(V)
t1=cKDTree(np.vstack(p1)); tO=cKDTree(np.vstack(pO))
raw=open(SRC+SLOT+'.edg','rb').read(); hdr=raw[:4]; n=(len(raw)-4)//28
rec=np.frombuffer(raw[4:],dtype=np.dtype([('t','<u4'),('p','<f4',(6,))])).copy()
P0=rec['p'][:,0:3].astype(float); P1=rec['p'][:,3:6].astype(float)
W0,s0,d0=warp_pts(P0); W1,s1,d1=warp_pts(P1)
tag=rec['t']&0xff
d1a,_=t1.query(P0[:,[0,2]]); dOa,_=tO.query(P0[:,[0,2]]); d1b,_=t1.query(P1[:,[0,2]]); dOb,_=tO.query(P1[:,[0,2]])
other=(dOa<d1a-2)|(dOb<d1b-2); far=(np.abs(d0)>25)|(np.abs(d1)>25)
drop=((tag==0)|(tag==16))&(far|other); drop|=((tag==32)|(tag==96))&other
print('edges',n,'drop',drop.sum(),collections.Counter(tag[drop]))
rec['p'][:,0:3]=W0; rec['p'][:,3:6]=W1; rec=rec[~drop]
open(OUTD+SLOT+'.edg','wb').write(hdr+rec.tobytes()); print('kept',len(rec))
# ---- keys
for f in [g for g in os.listdir(SRC) if g.endswith('.key')]:
    k=bytearray(open(SRC+f,'rb').read()); cnt=(len(k)-8)//8
    for i in range(cnt):
        o=8+8*i; struct.pack_into('<f',k,o+4,3000.0)
    open(OUTD+f,'wb').write(bytes(k)); print(f,cnt)
# ---- unchanged files
import shutil
for f in [g for g in os.listdir(SRC) if os.path.isfile(SRC+g) and g.split('.')[-1] in ('dtx','env','fsh','jnc','map')]: shutil.copy(SRC+f,OUTD+f)
os.makedirs(OUTD+'Sky',exist_ok=True)
if not os.path.isdir(SRC+'Sky'): os.makedirs(SRC+'Sky',exist_ok=True)
for f in os.listdir(SRC+'Sky'): shutil.copy(SRC+'Sky/'+f,OUTD+'Sky/'+f)

if os.path.exists(SRC+SLOT+'.cop'):
    cop=list(struct.unpack('<21I',open(SRC+SLOT+'.cop','rb').read()))
    for i in (2,7,12,17): cop[i]=int(round(cop[i]*KS))
    open(OUTD+SLOT+'.cop','wb').write(struct.pack('<21I',*cop)); print('cop',cop)
