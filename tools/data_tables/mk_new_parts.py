"""Generate new parts for the Boxster and 356 groups.
usage: python mk_new_parts.py <nfs5.prt (vanilla)> <nfs5.car (v12 base)> <festrings.loc> <out_dir>
Writes out_dir/nfs5.prt, nfs5.car, new_parts_report.csv
"""
import struct,sys,os,statistics,csv,math
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import pu_loc
prt_in,car_in,loc_in,out=sys.argv[1:5]
prt=open(prt_in,'rb').read(); car=bytearray(open(car_in,'rb').read())
R=[bytearray(prt[i*360:(i+1)*360]) for i in range(len(prt)//360)]
loc=pu_loc.read(loc_in); S=loc['langs'][0]; ix=dict(loc['idx'])
def lname(i): return S[ix[i]].decode('cp1252') if i in ix else None
u32=lambda r,o: struct.unpack_from('<I',r,o)[0]
f32=lambda r,o: struct.unpack_from('<f',r,o)[0]
fam=lambda r: bytes(r[8:36]).split(b'\0')[0].decode()
pid=lambda r: u32(r,0); sort=lambda r: u32(r,4); year=lambda r: struct.unpack_from('<H',r,70)[0]
cat=lambda r: u32(r,36)>>16; price=lambda r: u32(r,92)
cname=lambda r: bytes(r[40:68]).split(b'\0')[0].decode()
BYID={pid(r):r for r in R}
# peak torque of a representative stock engine per family (from the .sim files)
TREF={'356':80,'911':128,'914':115,'911 (930)':253,'944':140,'911 (964)':229,'911 (993)':243,'911 (996)':258,'Boxster97':181,'Boxster00':225}
PREF={'Boxster':['911 (996)','911 (993)','911 (964)','944','911 (930)','911'],
      '356':['911','914','911 (930)','944','911 (964)','911 (993)','911 (996)']}
EXP=0.75   # new engine parts add torque*(target engine torque / template engine torque)^EXP
def GFAC(F,c):
    # extra trim so the best kit lands near +75% (356) / +110% (Boxster with supercharger) of stock torque
    if F=='356': return 0.65
    return 0.8 if c in ('Supercharger','Intercooler') else 1.0
BOLT_CATS_FOR_PRICE=lambda r: cname(r) not in ('Engine','Engine (Standard)','Body','Rims','Roof','','Front Dam / Rear Dam','Spoiler') and cat(r)!=9
# sets of sort codes wanted
COMMON=[5090,5092,5094,5096,5148,5100,5102,5104,5192,5112,5116,5118,5120,5122,5000,5002,5004,5006,5014,5016,5018,5020,
        5022,5024,5026,5028,5030,5032,5034,5036,5038,5040,5042,5044,5046,5048,5050,5054,5056,5058]
WANT={'Boxster':COMMON+[5152,5098,5162,5114,5078,5080,5082,5084,5108,5110],
      '356':COMMON+[5085,5086,5088]}
STD_GEAR={ ('Boxster',1997):602, ('Boxster',2000):605, ('356',1950):39 }
def ratio(ft,fp):
    """median price ratio target family ft vs template family fp over shared bolt-on sorts"""
    def pm(f):
        d={}
        for r in R:
            if fam(r)==f and BOLT_CATS_FOR_PRICE(r): d.setdefault(sort(r),[]).append(price(r))
        return {k:statistics.median(v) for k,v in d.items()}
    a,b=pm(ft),pm(fp)
    xs=[a[k]/b[k] for k in a if k in b and b[k]>0 and k not in (5000,5002)]  # all shared
    xs=[a[k]/b[k] for k in a if k in b and b[k]>0]
    return statistics.median(xs) if xs else None
_rc={}
def rr(ft,fp):
    if (ft,fp) not in _rc:
        v=ratio(ft,fp)
        if v is None: v=ratio(ft,'911') or ratio(ft,'911 (996)') or 0.5
        _rc[(ft,fp)]=v
    return _rc[(ft,fp)]
newR=[]; report=[]
nextid=max(BYID)+1
made={}  # (fam,sort,year)->record
def template(group,s,y):
    best=None
    for f in PREF[group]:
        c=[r for r in R if fam(r)==f and sort(r)==s]
        if c:
            c.sort(key=lambda r:(abs(year(r)-y),pid(r)))
            return c[0]
    return None
def scale_curve(r,k):
    c=list(struct.unpack_from('<16f',r,272))
    for i in range(1,16):
        if c[i]>500: c[i]=c[i-1]            # corrupted last value in the 996 stage-4 supercharger
    c=[float(round(x*k)) for x in c]
    struct.pack_into('<16f',r,272,*c)
def make(group,F,Y,s):
    global nextid
    key=(F,s,Y)
    if key in made: return made[key]
    t=template(group,s,Y)
    assert t is not None,(group,s,Y)
    r=bytearray(t)
    tf=fam(t)
    struct.pack_into('<I',r,0,nextid); nextid+=1
    r[8:36]=F.encode().ljust(28,b'\0')
    struct.pack_into('<H',r,70,Y)
    # price
    pr=price(t)*rr(F,tf)
    struct.pack_into('<I',r,92,max(10,int(round(pr/ (1 if pr<200 else 5))*(1 if pr<200 else 5))))
    # engine curve scaling
    if any(t[272:336]):
        tref=TREF['Boxster%02d'%(Y%100)] if F=='Boxster' else TREF[F]
        k=min(1.0,(tref/TREF[tf])**EXP)
        k*=GFAC(F,cname(t))
        scale_curve(r,k)
    # gearbox derived ratios
    if s==5016:
        base=BYID[STD_GEAR[(F,Y)]]
        tpl_std=None
        # template std gearbox of same family/year nearest
        cands=[x for x in R if fam(x)==tf and sort(x) in (5007,5008,5009) and abs(year(x)-year(t))<=2]
        cands.sort(key=lambda x:(abs(year(x)-year(t)),pid(x))); tpl_std=cands[0]
        ng=struct.unpack_from('<I',base,236)[0]; nt=struct.unpack_from('<I',t,236)[0]
        g=[f32(base,248+4*i) for i in range(ng)]
        for i in range(min(ng,nt)):
            a=f32(t,248+4*i); b=f32(tpl_std,248+4*i)
            if b: g[i]=round(g[i]*a/b,3)
        rr_=bytearray(base)
        struct.pack_into('<I',rr_,0,pid(r)); rr_[8:36]=r[8:36]; struct.pack_into('<I',rr_,4,5016)
        struct.pack_into('<H',rr_,70,Y)
        for i in range(ng): struct.pack_into('<f',rr_,248+4*i,g[i])
        struct.pack_into('<f',rr_,96,f32(t,96))
        struct.pack_into('<I',rr_,92,int(round(price(base)*price(t)/price(tpl_std)/5)*5))
        r=rr_
    made[key]=r; newR.append(r)
    report.append(dict(id=pid(r),family=F,year=Y,category=cname(r),sort=s,name=lname(s),price=price(r),
        peak_add=max(struct.unpack_from('<16f',r,272)),template_id=pid(t),template_family=tf,template_year=year(t),template_price=price(t)))
    return r
# car records
def carlist(i):
    r=car[i*1648:(i+1)*1648]; n=struct.unpack_from('<H',r,814)[0]
    return [struct.unpack_from('<H',r,816+2*k)[0] for k in range(n)]
def setlist(i,l):
    assert len(l)<=70
    struct.pack_into('<H',car,i*1648+814,len(l))
    for k in range(70): struct.pack_into('<H',car,i*1648+816+2*k,l[k] if k<len(l) else 0)
targets=[]   # (car idx, group, family, year)
for i in range(0,8): targets.append((i,'356','356',1950))
for i in list(range(8,20))+list(range(20,32))+[70,71,72,102,103]: targets.append((i,'356','356',1950))
targets += [(60,'Boxster','Boxster',1997),(106,'Boxster','Boxster',1997),(66,'Boxster','Boxster',2000)]
# the Boxster lists restart from their own parts (removes the 996 test parts added earlier)
FIRST996=[567,568,569,570,572,573,574,575,581,582,586,587,588,589,590,591,592,593,562,563,564,584,585]
log=[]
for i,group,F,Y in targets:
    base=[p for p in carlist(i) if p not in FIRST996]
    have={sort(BYID[p]) for p in base}
    add=[]
    for s in WANT[group]:
        if s in have: continue
        if s==5016 and (F,Y) not in STD_GEAR: continue
        r=make(group,F,Y,s); add.append(pid(r))
    new=base+add
    setlist(i,new)
    log.append((i,len(base),len(add),len(new)))
open(os.path.join(out,'nfs5.prt'),'wb').write(prt+b''.join(bytes(r) for r in newR))
open(os.path.join(out,'nfs5.car'),'wb').write(car)
with open(os.path.join(out,'new_parts_report.csv'),'w',newline='',encoding='utf-8-sig') as f:
    w=csv.DictWriter(f,fieldnames=list(report[0])); w.writeheader(); w.writerows(report)
for l in log: print('car idx %3d  before %2d  added %2d  total %2d'%l)
print('new parts',len(newR),'first id',pid(newR[0]),'last id',pid(newR[-1]))
