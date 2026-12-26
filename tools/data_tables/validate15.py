import struct,sys,csv,collections
sys.path.insert(0,'.')
import pu_loc
d=sys.argv[1]
prt=open(d+'/nfs5.prt','rb').read(); car=open(d+'/nfs5.car','rb').read(); van=open('vanilla.prt','rb').read(); c12=open('v12.car','rb').read()
assert len(prt)%360==0
R=[prt[i*360:(i+1)*360] for i in range(len(prt)//360)]
V=len(van)//360
assert prt[:len(van)]==van, 'originals changed'
ids=[struct.unpack_from('<h',r,0)[0] for r in R]
assert len(set(ids))==len(ids),'dup ids'
assert max(ids)<32767
loc=pu_loc.read(d+'/festrings.loc'); ix=dict(loc['idx'])
for r in R[V:]:
    s=struct.unpack_from('<I',r,4)[0]
    assert s in ix and s+500 in ix,s
    f=struct.unpack_from('<f',r,96)[0]
    for k in range(272,336,4):
        v=struct.unpack_from('<f',r,k)[0]; assert -1<=v<500,(ids[R.index(r)],v)
idset=set(ids)
assert len(car)==len(c12)
chg=0
for i in range(len(car)//1648):
    a=car[i*1648:(i+1)*1648]; b=c12[i*1648:(i+1)*1648]
    if a!=b:
        chg+=1
        assert a[:814]==b[:814] and a[956:]==b[956:],('non-list bytes changed',i)
    n=struct.unpack_from('<H',a,814)[0]; assert n<=70
    L=[struct.unpack_from('<H',a,816+2*k)[0] for k in range(n)]
    assert len(set(L))==n,('dup in list',i)
    assert all(p in idset for p in L),('missing id',i)
    assert not any(a[816+2*n:956]),('stale',i)
# loc roundtrip
pu_loc.write(loc,d+'/_rt.loc'); assert open(d+'/_rt.loc','rb').read()==open(d+'/festrings.loc','rb').read()
# orphan check
used=set()
for i in range(len(car)//1648):
    a=car[i*1648:(i+1)*1648]; n=struct.unpack_from('<H',a,814)[0]
    used.update(struct.unpack_from('<H',a,816+2*k)[0] for k in range(n))
orph=[i for i in ids[V:] if i not in used]
print('OK. records',len(R),'new',len(R)-V,'orphans',len(orph),'cars changed',chg)
