"""v15 parts generator: price-ordered tiers for every group + ultra tier.
usage: python mk_parts_v15.py <vanilla nfs5.prt> <v12 nfs5.car> <festrings.loc> <v14 report csv> <cars csv> <sim dir> <out_dir>
Writes nfs5.prt, nfs5.car, festrings.loc, new_parts_report.csv, car_summary.csv, audit.txt
"""
import struct,sys,os,statistics,csv,math,collections
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import pu_loc
prt_in,car_in,loc_in,old_rep,cars_csv,simdir,out=sys.argv[1:8]
os.makedirs(out,exist_ok=True)
prt=open(prt_in,'rb').read(); car=bytearray(open(car_in,'rb').read())
R=[bytearray(prt[i*360:(i+1)*360]) for i in range(len(prt)//360)]
loc=pu_loc.read(loc_in); ix=dict(loc['idx'])
u32=lambda r,o: struct.unpack_from('<I',r,o)[0]
f32=lambda r,o: struct.unpack_from('<f',r,o)[0]
s16=lambda r,o: struct.unpack_from('<h',r,o)[0]
fam=lambda r: bytes(r[8:36]).split(b'\0')[0].decode()
pid=lambda r: s16(r,0); sort=lambda r: u32(r,4); year=lambda r: struct.unpack_from('<H',r,70)[0]
cat=lambda r: u32(r,36)>>16; price=lambda r: u32(r,92)
cname=lambda r: bytes(r[40:68]).split(b'\0')[0].decode()
BYID={pid(r):r for r in R}
def lname(i): return loc['langs'][0][ix[i]].decode('cp1252') if i in ix else None

# ---------------- price inflation (exe table at VA 0x5ba4a4) ----------------
INFL=(1,2,2,2,2,3,4,5,4,5,6,7,8,12,4,5,4,2,3,2,3,4,3,5,6,7,2,4,5,8,9,2,5,4,6,3,7,4,7,6,6,4,7,3,6,8,3,4,5,2,4,3,4,2,5,2,1,3,7,5,4,3)
CUM=[0]
for x in INFL: CUM.append(CUM[-1]+x)
def A(n):
    n=max(0,min(int(n),62)); return 1+CUM[n]/100.0
def disp(p,y,g): return p*A(g-y)
def D2000(p,y): return disp(p,y,2000)

# ---------------- ladders ----------------
LAD={'brake':[5000,5002,5004,5006],'spring':[5022,5024,5026,5028],'shock':[5030,5032,5034,5036,5038],
     'intake':[5148,5090,5092,5094,5096],'fly':[5100,5102,5104],'exh':[5116,5118,5120,5122],
     'thr':[5192,5112],'inj':[5162,5114],'ecu':[5152,5098],'ic':[5106,5108,5110],'carb':[5085,5086,5088],
     'turbo':[5062,5064,5066,5068,5070],'twin':[5062,5072,5074],'sc':[5078,5080,5082,5084],'sway':[5040,5042,5044]}
SORT2LAD={}
for k,v in LAD.items():
    for s in v: SORT2LAD.setdefault(s,[]).append(k)
# ultra parts: sort -> (name, description, ladder-key, template sort, curve factor, price factor, handling add)
ULTRA={
 5097:('Prototype Intake System','A one-off prototype intake with individual throttle runners and a sealed airbox. Far more airflow than any production system.','intake',5096,1.30,1.8),
 5105:('Ultralight Flywheel','A machined and drilled racing flywheel. The engine revs almost instantly, at the cost of low-speed smoothness.','fly',5104,1.30,1.9),
 5123:('Racing Performance Exhaust System','A free-flow racing exhaust with equal-length headers and no silencing. Built for the track only.','exh',5122,1.30,1.9),
 5193:('Enhanced Big Bore Throttle Body','Individual oversized throttle bodies with race-tuned linkage for instant response and maximum flow.','thr',5112,1.35,1.8),
 5075:('Twin-Turbo Stage 3 Kit','Larger twin turbochargers with a high-flow manifold and a retuned boost map. A serious step above Stage 2.','twin',5074,1.30,1.35),
 5077:('Twin-Turbo Stage 4 Kit','The ultimate twin-turbo conversion. Very high boost for competition use.','twin',5074,1.60,1.75),
 5071:('Turbo Stage 5 Kit','A race-grade single turbocharger system, well beyond Stage 4. Expect plenty of lag and a lot of power.','turbo',5070,1.25,1.35),
 5087:('Supercharger Stage 5 Kit','A race-grade supercharger with a larger rotor set and a high-boost drive. Beyond Stage 4.','sc',5084,1.25,1.35),
 5111:('75% Larger Intercooler','A large front-mounted intercooler with 75% more cooling capacity than the standard unit.','ic',5110,1.30,1.4),
 5109:('100% Larger Intercooler','A double-size racing intercooler with twice the cooling capacity of the standard unit.','ic',5110,1.60,1.85),
 5099:('Race Spec ECU','A fully programmable race ECU with an optimised fuel and ignition map.','ecu',5098,1.25,1.9),
 5115:('Super-High Flow Fuel Injector','Racing injectors that deliver far more fuel than the High Flow injectors.','inj',5114,1.35,1.8),
 5003:('Prototype Brake Package','Carbon-ceramic prototype brakes. The ultimate in stopping power.','brake',5006,None,2.2),
 5021:('Ultra Transmission Quick Shifter','A pneumatic sequential shift system. The fastest gear changes possible.','shifter',5020,None,2.2),
 5029:('Prototype Racing Springs','Prototype racing springs developed for the very limit of grip.','spring',5028,None,2.0),
 5039:('Prototype Racing Shocks','Prototype racing dampers with fully adjustable valving.','shock',5038,None,2.0),
 5045:('Toughened Sway Bar','A forged, hollow racing anti-roll bar. Stiffer than any standard sway bar.','sway',5044,None,1.5),
 5059:('Stage 1 Weight Reduction Kit','Removes sound deadening, rear seats and carpets.','weight',None,None,None),
 5061:('Stage 2 Weight Reduction Kit','Stage 1 plus thin glass, a stripped interior and lighter fittings.','weight',None,None,None),
 5063:('Stage 3 Weight Reduction Kit','Stage 2 plus a roll cage, bucket seats and removal of all non-essential trim.','weight',None,None,None),
 5065:('Stage 4 Weight Reduction Kit','Full race preparation: everything not needed to go fast has been removed.','weight',None,None,None),
 5137:('Soft Slicks','Soft compound racing slicks. More grip than ordinary slicks but they wear quickly. Dry weather only.','tyre',5136,None,1.25),
 5139:('Super Soft Slicks','Qualifying-grade super soft slicks. Maximum dry grip. Never use them in the wet.','tyre',5136,None,1.5),
}
for s,v in ULTRA.items():
    assert s not in ix and (s+500) not in ix,(s)
WEIGHT_STAGE_PCT=[0.025,0.05,0.08,0.11]   # share of the car's mass removed
WEIGHT_PRICE996=[1500,3000,5500,9000]
CARMASS={'356':900,'911':1100,'914':940,'911 (930)':1200,'944':1250,'911 (964)':1350,'911 (993)':1400,'911 (996)':1380,'Boxster':1250,'550A':560,'935':1030,'GT1':950}

# ---------------- cars ----------------
rows=list(csv.DictReader(open(cars_csv,encoding='utf-8-sig')))
CARYEAR={int(r['index']):int(r['year']) for r in rows}
CARSIM={int(r['index']):r['sim_file'] for r in rows}
def simpeak(i):
    p=os.path.join(simdir,CARSIM[i]+'.sim')
    if not os.path.exists(p): return None
    return max(struct.unpack_from('<16f',open(p,'rb').read(),156))
def carlist(i):
    r=car[i*1648:(i+1)*1648]; n=struct.unpack_from('<H',r,814)[0]
    return [struct.unpack_from('<H',r,816+2*k)[0] for k in range(n)]
def setlist(i,l):
    assert len(l)<=70,(i,len(l))
    struct.pack_into('<H',car,i*1648+814,len(l))
    for k in range(70): struct.pack_into('<H',car,i*1648+816+2*k,l[k] if k<len(l) else 0)
NCAR=len(car)//1648
ORIG_LIST={i:carlist(i) for i in range(NCAR)}
# remove the old 996 test parts from the Boxster lists (as in v14)
FIRST996=[567,568,569,570,572,573,574,575,581,582,586,587,588,589,590,591,592,593,562,563,564,584,585]
for i in (60,66,106): ORIG_LIST[i]=[p for p in ORIG_LIST[i] if p not in FIRST996]

# old ids (v14) so existing saves stay valid
OLDID={}
for r in csv.DictReader(open(old_rep,encoding='utf-8-sig')):
    pass   # filled below (needs set year, see CARSET)

# ---------------- classify each car ----------------
LADDER_CATS=(1,2,3,4,5,8)
def is_ladder_rec(r): return sort(r)<5200 and cat(r) in LADDER_CATS and sort(r) not in (5124,5136,5138) and year(r)>1900
CARSET={}   # idx -> (F,Ys)
OVR={60:('Boxster',1997),106:('Boxster',1997),66:('Boxster',2000)}
for i in range(NCAR):
    L=ORIG_LIST[i]
    if not L: continue
    recs=[BYID[p] for p in L if p in BYID]
    if i in OVR: CARSET[i]=OVR[i]; continue
    lr=[r for r in recs if is_ladder_rec(r) and fam(r) not in ('',)]
    if not lr: continue
    c=collections.Counter(('356' if fam(r).startswith('356') else fam(r)) for r in lr)
    F=c.most_common(1)[0][0]
    ys=sorted({year(r) for r in lr if ('356' if fam(r).startswith('356') else fam(r))==F})
    le=[y for y in ys if y<=CARYEAR[i]]
    Ys=max(le) if le else min(ys)
    if F=='356': Ys=1950
    CARSET[i]=(F,Ys)
for r in csv.DictReader(open(old_rep,encoding='utf-8-sig')):
    OLDID[(r['family'],int(r['year']),int(r['sort']))]=int(r['id'])

# ---------------- reference torque per family ----------------
peaks=collections.defaultdict(list)
for i,(F,Ys) in CARSET.items():
    pk=simpeak(i)
    if pk: peaks[F].append((i,pk))
def turbo_car(i): return any(5062<=sort(BYID[p])<=5074 for p in ORIG_LIST[i] if p in BYID)
TREF={}
for F,l in peaks.items():
    na=[pk for i,pk in l if not turbo_car(i)] or [pk for i,pk in l]
    TREF[F]=statistics.median(na)
TREF['Boxster']=None   # set by year below
TREFY={('Boxster',1997):181.0,('Boxster',2000):225.0}
def tref(F,Y):
    if (F,Y) in TREFY: return TREFY[(F,Y)]
    return TREF[F]
EXP=0.75
def GFAC(F,c):
    if F=='356': return 0.65
    return 0.8 if (F=='Boxster' and c in ('Supercharger','Intercooler')) else 1.0

# ---------------- configuration per family ----------------
RACE={'550A','935','GT1'}
CARB={'356','911','914','550A'}
ECU_F={'944','911 (964)','911 (993)','911 (996)','Boxster','GT1'}
INJ_F={'944','911 (964)','911 (993)','911 (996)','Boxster','GT1'}
TWIN_F={'911 (993)','911 (996)','GT1'}
PREF={'Boxster':['911 (996)','911 (993)','911 (964)','944','911 (930)','911'],
      '356':['911','914','911 (930)','944','911 (964)','911 (993)','911 (996)'],
      '911':['911 (930)','914','944','911 (964)','911 (993)'],
      '914':['911','911 (930)','944','911 (964)'],
      '911 (930)':['911 (964)','944','911 (993)','911 (996)'],
      '944':['911 (964)','911 (993)','911 (996)','911 (930)'],
      '911 (964)':['911 (993)','944','911 (996)','911 (930)'],
      '911 (993)':['911 (964)','911 (996)','944'],
      '911 (996)':['911 (993)','911 (964)','944'],
      '550A':['911','914','356','911 (930)'],
      '935':['911 (930)','911 (964)','944','911 (993)'],
      'GT1':['911 (996)','911 (993)','911 (964)','944']}
COMMON=[5090,5092,5094,5096,5148,5100,5102,5104,5192,5112,5116,5118,5120,5122,5000,5002,5004,5006,5014,5016,5018,5020,
        5022,5024,5026,5028,5030,5032,5034,5036,5038,5040,5042,5044,5046,5048,5050,5054,5056,5058]
EXTRA_BOX=[5152,5098,5162,5114,5078,5080,5082,5084,5108,5110]
SC_ALL=[5078,5080,5082,5084]
STD_GEAR={('Boxster',1997):602,('Boxster',2000):605,('356',1950):39}
CARBON_YEAR_356=1991

def wanted(i,F,Ys):
    """sorts a car should have (in priority groups): returns list of (group,sort)"""
    have={sort(BYID[p]) for p in ORIG_LIST[i] if p in BYID}
    w=[]
    race=F in RACE
    tc=turbo_car(i)
    # Boxster and 356 keep their v14 definition (plus the new forced induction)
    if F=='Boxster':
        for s in COMMON+EXTRA_BOX: w.append(('base',s))
    elif F=='356':
        for s in COMMON+[5085,5086,5088]+SC_ALL: w.append(('base',s))
    else:
        def ladder(key,skip=()):
            for s in LAD[key]:
                if s in skip: continue
                w.append(('base',s))
        pro=lambda k: (race and ORIG_LIST[i] and any(sort(BYID[p])==LAD[k][-1] for p in ORIG_LIST[i] if p in BYID))
        for k in ('brake','spring'):
            if pro(k): continue
            for s in LAD[k]:
                if s in have or True: w.append(('base',s))
        if not pro('shock'):
            for s in (5030,5036,5038): w.append(('base',s))
        w+= [('base',s) for s in (5090,5092,5094,5096)]
        w+= [('base',s) for s in (5102,5104)]
        if not pro('exh'):
            w+= [('base',s) for s in (5118,5120,5122)]
        if F in CARB:
            if F!='550A': w+= [('base',s) for s in (5085,5086,5088)]
            else: w+= [('base',s) for s in (5086,5088)]
        if F!='550A': w.append(('base',5112))
        if F in ECU_F: w.append(('base',5098))
        if F in INJ_F: w.append(('base',5114))
        if tc:
            if F in TWIN_F: w+= [('base',5072),('base',5074)]
            else: w+= [('base',s) for s in (5064,5066,5068,5070)]
        elif not race:
            w+= [('base',s) for s in SC_ALL]
        if (tc or (not race)) and Ys>=1975:
            w+= [('base',5108),('base',5110)]
    # drop what the car already has
    w=[(g,s) for g,s in w if s not in have]
    # drop forced induction not appropriate for turbo cars (356/Boxster lists only)
    if F in ('356','Boxster') and tc:
        w=[(g,s) for g,s in w if s not in SC_ALL]
    if F in RACE:
        w=[(g,s) for g,s in w if s not in (5000,5002,5004,5022,5024,5026,5030,5036,5116,5118,5120)]
    # remove duplicates keeping order
    seen=set(); w2=[]
    for g,s in w:
        if s in seen: continue
        seen.add(s); w2.append((g,s))
    return w2

# ---------------- part creation ----------------
newR=[]; report=[]; made={}
nextid=[max(BYID)+1]
if max(BYID)+1<732: nextid[0]=732
USED_OLD=set(OLDID.values())
def newid(key):
    if key in OLDID and OLDID[key] not in BYID: return OLDID[key]
    while nextid[0] in BYID or nextid[0] in USED_OLD: nextid[0]+=1
    v=nextid[0]; nextid[0]+=1; return v
def orig_recs(F,s):
    fams=[F]+(['356A','356B'] if F=='356' else [])
    return [r for r in R if fam(r) in fams and sort(r)==s and pid(r) not in MADEIDS]
MADEIDS=set()
def nearest_year(rs,y):
    return sorted(rs,key=lambda r:(abs(year(r)-y),pid(r)))
def anchor(F,Ys,s):
    """(price,year) of the family's own original part for sort s nearest to Ys, or None"""
    rs=orig_recs(F,s)
    if not rs: return None
    r=nearest_year(rs,Ys)[0]
    if year(r)<1900: r=sorted(rs,key=lambda r:-price(r))[0]
    return price(r),year(r) if year(r)>1900 else Ys
def template(F,s,y):
    for f in [F]+PREF[F]+['944','911 (964)','911 (993)','911 (996)','911 (930)','911']:
        c=[r for r in R if fam(r)==f and sort(r)==s and pid(r) not in MADEIDS and year(r)>1900]
        if c:
            c.sort(key=lambda r:(abs(year(r)-y),pid(r)))
            return c[0]
    return None
def family_level(F,Ys,tf):
    """median ratio of displayed(2000) prices, family F vs template family tf over shared sorts"""
    def pm(f):
        d={}
        for r in R:
            if fam(r)==f and sort(r)<5200 and cat(r) not in (9,10,6) and pid(r) not in MADEIDS and year(r)>1900:
                d.setdefault(sort(r),[]).append(D2000(price(r),year(r)))
        return {k:statistics.median(v) for k,v in d.items()}
    a,b=pm(F),pm(tf)
    xs=[a[k]/b[k] for k in a if k in b and b[k]>0]
    if not xs: xs=[1.0]
    return statistics.median(xs)
def scale_curve(r,k):
    c=list(struct.unpack_from('<16f',r,272))
    for i in range(1,16):
        if c[i]>500: c[i]=c[i-1]
    c=[float(round(x*k)) for x in c]
    struct.pack_into('<16f',r,272,*c)
def set_price(r,p):
    p=max(10,p); q=1 if p<200 else 5
    struct.pack_into('<I',r,92,int(math.ceil(p/q)*q))

def need_above(p_low,y_low,y_new,margin):
    """minimum base price of a part of year y_new so that it is dearer than (p_low,y_low) at every game year 1950..2000"""
    best=0
    for g in range(max(y_new,y_low),2001):
        best=max(best,margin*disp(p_low,y_low,g)/A(g-y_new))
    return best
def cap_below(p_up,y_up,y_new,margin):
    best=1e18
    for g in range(max(y_new,y_up),2001):
        best=min(best,p_up*disp(1,y_up,g)/(margin*A(g-y_new)))
    return best
def ladder_price_ctx(F,Ys,s,lad,have_prices):
    """have_prices: dict sort->(price,year) for sorts in this ladder present for this set (originals + already-made)"""
    return None

def make_base(F,Ys,s,audit):
    """create (or fetch) the base-tier part for sort s in set (F,Ys)."""
    key=(F,Ys,s)
    if key in made: return made[key]
    t=template(F,s,Ys)
    assert t is not None,(F,Ys,s)
    r=bytearray(t); tf=fam(t)
    struct.pack_into('<h',r,0,newid((F,Ys,s)))
    r[8:36]=F.encode().ljust(28,b'\0')
    yr=Ys
    if F=='356' and s in (5046,5048,5050): yr=CARBON_YEAR_356
    struct.pack_into('<H',r,70,yr)
    # ---- price: ladder chain ----
    lads=[k for k in SORT2LAD.get(s,[]) if k in ('brake','spring','shock','intake','fly','exh','thr','inj','ecu','ic','carb','turbo','twin','sc','sway')]
    tp_t=D2000(price(t),year(t))
    target=None
    if lads:
        # choose the ladder where this sort has neighbours
        lad=LAD[lads[0]] if not (s==5062 and False) else LAD[lads[0]]
        if s in (5072,5074): lad=LAD['twin']
        elif s in (5064,5066,5068,5070): lad=LAD['turbo']
        idx=lad.index(s)
        # nearest lower anchor
        lower=None
        for j in range(idx-1,-1,-1):
            a=anchor(F,Ys,lad[j])
            k2=(F,Ys,lad[j])
            if k2 in made:
                rr=made[k2]; a=(price(rr),year(rr))
            if a: lower=(lad[j],a); break
        upper=None
        for j in range(idx+1,len(lad)):
            a=anchor(F,Ys,lad[j])
            if a: upper=(lad[j],a); break
        def tdisp(sort_):
            tt=template(F,sort_,Ys)
            # prefer the same template family
            c=[x for x in R if fam(x)==tf and sort(x)==sort_ and pid(x) not in MADEIDS and year(x)>1900]
            if c:
                c.sort(key=lambda x:(abs(year(x)-year(t)),pid(x))); tt=c[0]
            return D2000(price(tt),year(tt)) if tt is not None else None
        ts=tp_t
        tl=tdisp(lower[0]) if lower else None
        tu=tdisp(upper[0]) if upper else None
        Dl=D2000(*lower[1]) if lower else None
        Du=D2000(*upper[1]) if upper else None
        if lower and upper and tl and tu:
            if abs(math.log(tu)-math.log(tl))>1e-6:
                fr=(math.log(ts)-math.log(tl))/(math.log(tu)-math.log(tl))
            else: fr=0.5
            fr=min(0.9,max(0.1,fr))
            target=math.exp(math.log(Dl)+fr*(math.log(Du)-math.log(Dl)))
        elif lower and tl:
            target=Dl*ts/tl
        elif upper and tu:
            target=Du*ts/tu
    if target is None:
        lvl=family_level(F,Ys,tf)
        target=tp_t*lvl
    pbase=target/A(2000-yr)
    set_price(r,pbase)
    # enforce ordering: above lower tier, below upper original
    if lads:
        lad2=LAD['twin'] if s in (5072,5074) else LAD['turbo'] if s in (5064,5066,5068,5070) else LAD[lads[0]]
        idx=lad2.index(s)
        for j in range(idx-1,-1,-1):
            ls=lad2[j]; rr=made.get((F,Ys,ls)); 
            a=(price(rr),year(rr)) if rr is not None else anchor(F,Ys,ls)
            if a:
                need=need_above(a[0],a[1],yr,1.08)
                if price(r)<need: set_price(r,need)
                break
        for j in range(idx+1,len(lad2)):
            a=anchor(F,Ys,lad2[j])
            if a:
                cap=cap_below(a[0],a[1],yr,1.03)
                if price(r)>cap:
                    # try to sit between the lower tier and the upper original
                    lo=0
                    for jj in range(idx-1,-1,-1):
                        rr=made.get((F,Ys,lad2[jj])); aa=(price(rr),year(rr)) if rr is not None else anchor(F,Ys,lad2[jj])
                        if aa: lo=need_above(aa[0],aa[1],yr,1.02); break
                    if cap>=lo: set_price(r,cap)
                    else:
                        set_price(r,max(lo,cap))
                        audit.append('WARN cannot fit %d between neighbours for %s %d (upper original %d at %d)'%(s,F,Ys,lad2[j],a[0]))
                break
    # ---- engine curve ----
    if any(t[272:336]):
        k=min(1.0,(tref(F,Ys)/tref(tf,year(t)))**EXP) if tf!=F else 1.0
        k*=GFAC(F,cname(t))
        scale_curve(r,k)
    # ---- gearbox (v14 logic) ----
    if s==5016:
        base=BYID[STD_GEAR[(F,Ys)]]
        cands=[x for x in R if fam(x)==tf and sort(x) in (5007,5008,5009) and abs(year(x)-year(t))<=2 and pid(x) not in MADEIDS]
        cands.sort(key=lambda x:(abs(year(x)-year(t)),pid(x))); tpl_std=cands[0]
        ng=struct.unpack_from('<I',base,236)[0]; nt=struct.unpack_from('<I',t,236)[0]
        g=[f32(base,248+4*i) for i in range(ng)]
        for i in range(min(ng,nt)):
            a=f32(t,248+4*i); b=f32(tpl_std,248+4*i)
            if b: g[i]=round(g[i]*a/b,3)
        rr_=bytearray(base)
        struct.pack_into('<h',rr_,0,pid(r)); rr_[8:36]=r[8:36]; struct.pack_into('<I',rr_,4,5016)
        struct.pack_into('<H',rr_,70,yr)
        for i in range(ng): struct.pack_into('<f',rr_,248+4*i,g[i])
        struct.pack_into('<f',rr_,96,f32(t,96))
        struct.pack_into('<I',rr_,92,int(round(price(base)*price(t)/price(tpl_std)/5)*5))
        r=rr_
    made[key]=r; newR.append(r); MADEIDS.add(pid(r))
    report.append(dict(id=pid(r),family=F,year=yr,set_year=Ys,tier='base',category=cname(r),sort=s,name=lname(s),price=price(r),
        peak_add=max(struct.unpack_from('<16f',r,272)),template_id=pid(t),template_family=tf,template_year=year(t)))
    return r

# ---------------- ultra parts ----------------
def cur_part(F,Ys,s,lst):
    """best (newest <= Ys) part with sort s in this car's final list"""
    c=[BYID[p] for p in lst if p in BYID and sort(BYID[p])==s]
    if not c: return None
    c.sort(key=lambda r:(-(year(r) if year(r)<=max(Ys,CARBON_YEAR_356) else 0),pid(r)))
    return c[0]
def make_ultra(F,Ys,us,lst,audit,carmass):
    key=(F,Ys,us)
    if key in made: return made[key]
    name,desc,lk,ts_,cf,pf=ULTRA[us]
    if lk=='weight':
        stage=[5059,5061,5063,5065].index(us)
        t=next(r for r in R if sort(r)==5048 and fam(r)=='911 (996)')
        r=bytearray(t)
        r[40:68]=b'Weight Reduction'.ljust(28,b'\0')
        struct.pack_into('<I',r,72,0); struct.pack_into('<I',r,76,0)
        kg=round(carmass*WEIGHT_STAGE_PCT[stage]/5)*5
        struct.pack_into('<f',r,84,-float(kg)); struct.pack_into('<f',r,96,100.0)
        struct.pack_into('<h',r,0,newid(key)); struct.pack_into('<I',r,4,us)
        r[8:36]=F.encode().ljust(28,b'\0'); struct.pack_into('<H',r,70,Ys)
        lvl=family_level(F,Ys,'911 (996)')
        set_price(r,WEIGHT_PRICE996[stage]*lvl/A(2000-Ys)*A(2000-1998))
        made[key]=r; newR.append(r); MADEIDS.add(pid(r))
        report.append(dict(id=pid(r),family=F,year=Ys,set_year=Ys,tier='ultra',category='Weight Reduction',sort=us,name=name,price=price(r),peak_add=-kg,template_id=pid(t),template_family='911 (996)',template_year=year(t)))
        return r
    top=cur_part(F,Ys,ts_,lst)
    if top is None: return None
    r=bytearray(top)
    struct.pack_into('<h',r,0,newid(key)); struct.pack_into('<I',r,4,us)
    r[8:36]=F.encode().ljust(28,b'\0'); struct.pack_into('<H',r,70,Ys if lk!='tyre' else year(top))
    if cf and any(top[272:336]):
        scale_curve(r,cf)
        # a bit lighter than the top tier
        w=f32(top,96)
        if w<100: struct.pack_into('<f',r,96,max(60.0,w-4))
    elif lk in ('brake','spring','shock','sway'):
        m=f32(top,192); n=f32(top,196)
        if F in RACE and m<=1.0:
            m2=1.25 if lk!='shock' else 1.2
        else:
            step={'brake':0.5,'spring':0.5,'shock':0.5,'sway':0.5}[lk]
            m2=m+step
        struct.pack_into('<f',r,192,round(m2,2))
        if n>0: struct.pack_into('<f',r,196,round(n+5,1))
        w=f32(top,96)
        if w<100: struct.pack_into('<f',r,96,max(60.0,w-3))
    elif lk=='tyre':
        rain=[x for x in R if fam(x)==fam(top) and sort(x)==5138 and year(x)==year(top)]
        base=max([f32(top,192)]+[f32(x,192) for x in rain])
        mult=1.08 if us==5137 else 1.16
        g=round(base*mult*20)/20
        struct.pack_into('<f',r,192,g); struct.pack_into('<f',r,196,g)
    # price: dearer than the top tier by factor pf (display terms at 2000)
    yr=year(r)
    if lk=='tyre':
        tgt=D2000(price(top),year(top))*pf
    elif lk=='weight':
        tgt=0
    else:
        tgt=D2000(price(top),year(top))*pf
    set_price(r,tgt/A(2000-yr))
    need=need_above(price(top),year(top),yr,1.15)
    if price(r)<need: set_price(r,need)
    made[key]=r; newR.append(r); MADEIDS.add(pid(r))
    report.append(dict(id=pid(r),family=F,year=yr,set_year=Ys,tier='ultra',category=cname(r),sort=us,name=name,price=price(r),
        peak_add=max(struct.unpack_from('<16f',r,272)),template_id=pid(top),template_family=fam(top),template_year=year(top)))
    return r

# ---------------- main loop ----------------
audit=[]; summary=[]
PRI_ULTRA_ORDER=[5097,5105,5123,5193,5099,5115,5075,5077,5071,5087,5111,5109,5003,5029,5039,5021,5045,5059,5061,5063,5065,5137,5139]
for i,(F,Ys) in sorted(CARSET.items()):
    orig=ORIG_LIST[i]
    lst=list(orig)
    w=wanted(i,F,Ys)
    # --- ladder-ordered creation of base tiers (ascending so lower tiers exist first) ---
    adds=[]
    for g,s in sorted(w,key=lambda gs:(gs[1])):
        pass
    order=[]
    for key in ('brake','spring','shock','intake','fly','exh','thr','inj','ecu','ic','carb','turbo','twin','sc','sway'):
        for s in LAD[key]:
            if any(s==x for _,x in w) and s not in order: order.append(s)
    for g,s in w:
        if s not in order: order.append(s)
    base_added=[]
    for s in order:
        r=make_base(F,Ys,s,audit)
        base_added.append(pid(r))
    cand=lst+base_added
    # ultra
    have_sorts={sort(BYID[p]) for p in cand if p in BYID}
    # R may not know new ids yet: build id map including new records
    for r in newR: BYID[pid(r)]=r
    have_sorts={sort(BYID[p]) for p in cand if p in BYID}
    tc=turbo_car(i)
    ultra_wants=[]
    carmass=CARMASS[F]
    if 5096 in have_sorts: ultra_wants.append(5097)
    if 5104 in have_sorts: ultra_wants.append(5105)
    if 5122 in have_sorts: ultra_wants.append(5123)
    if 5112 in have_sorts: ultra_wants.append(5193)
    if 5098 in have_sorts: ultra_wants.append(5099)
    if 5114 in have_sorts: ultra_wants.append(5115)
    if tc and F in TWIN_F: ultra_wants+= [5075,5077]
    elif tc: ultra_wants.append(5071)
    elif 5084 in have_sorts: ultra_wants.append(5087)
    if 5110 in have_sorts: ultra_wants+= [5111,5109]
    if 5006 in have_sorts: ultra_wants.append(5003)
    if 5028 in have_sorts: ultra_wants.append(5029)
    if 5038 in have_sorts: ultra_wants.append(5039)
    if 5020 in have_sorts: ultra_wants.append(5021)
    if have_sorts & {5040,5042,5044}: ultra_wants.append(5045)
    ultra_wants+= [5059,5061,5063,5065]
    ultra_ids=[]
    for us in PRI_ULTRA_ORDER:
        if us not in ultra_wants or us in (5137,5139): continue
        r=make_ultra(F,Ys,us,cand,audit,carmass)
        if r is not None:
            BYID[pid(r)]=r; ultra_ids.append(pid(r))
    # tyres: soft/super soft for each distinct slick set in the car's list
    tyre_ids=[]
    for p in cand:
        if p in BYID and sort(BYID[p])==5136 and year(BYID[p])>1900:
            top=BYID[p]
            for us in (5137,5139):
                key=(fam(top),year(top),us)
                if key in made: rr=made[key]
                else:
                    tt=ULTRA[us]
                    rain=[x for x in R if fam(x)==fam(top) and sort(x)==5138 and year(x)==year(top) and pid(x) not in MADEIDS]
                    base=max([f32(top,192)]+[f32(x,192) for x in rain])
                    rr=bytearray(top)
                    struct.pack_into('<h',rr,0,newid(key)); struct.pack_into('<I',rr,4,us)
                    g=round(base*(1.08 if us==5137 else 1.16)*20)/20
                    struct.pack_into('<f',rr,192,g); struct.pack_into('<f',rr,196,g)
                    pr=D2000(price(top),year(top))*tt[5]/A(2000-year(top))
                    set_price(rr,pr)
                    made[key]=rr; newR.append(rr); MADEIDS.add(pid(rr)); BYID[pid(rr)]=rr
                    report.append(dict(id=pid(rr),family=fam(top),year=year(top),set_year=Ys,tier='ultra',category='tyre',sort=us,name=tt[0],price=price(rr),peak_add=g,template_id=pid(top),template_family=fam(top),template_year=year(top)))
                tyre_ids.append(pid(rr))
    summary.append(dict(idx=i,F=F,Ys=Ys,orig=len(orig),base=len(base_added),ultra=len(ultra_ids),tyre=len(tyre_ids),
                        base_ids=base_added,ultra_ids=ultra_ids,tyre_ids=tyre_ids))

# ---------------- slot budgeting ----------------
LIMIT=70
PRIO={5071:1,5075:1,5077:1,5087:1,5097:2,5123:2,5099:2,5105:2,5193:3,5115:3,5111:3,5109:3,5003:4,5029:4,5039:4,5137:5,5139:5,5021:6,5045:6,5059:7,5061:7,5063:7,5065:7}
USED=set()
for sm in summary:
    i=sm['idx']; orig=list(ORIG_LIST[i])
    cands=[(PRIO[sort(BYID[p])],k,p) for k,p in enumerate(sm['ultra_ids']+sm['tyre_ids'])]
    room=LIMIT-len(orig)-len(sm['base_ids'])
    cands.sort()
    keep=[p for _,_,p in cands[:max(0,room)]]
    drop=[p for _,_,p in cands[max(0,room):]]
    base=list(sm['base_ids'])
    if room<0:
        raise SystemExit('base overflow %d'%i)
    # keep original ordering of ultra items
    keep=[p for p in sm['ultra_ids']+sm['tyre_ids'] if p in keep]
    final=orig+base+keep
    assert len(final)<=LIMIT and len(set(final))==len(final)
    sm['dropped']=drop; sm['final']=len(final); sm['kept_ultra']=keep; sm['removed_orig']=[]
    sm['total_wanted']=len(orig)+len(base)+len(cands)
    USED.update(base); USED.update(keep)
    setlist(i,final)
newR=[r for r in newR if pid(r) in USED]

# ---------------- write outputs ----------------
for r in newR: pass
open(os.path.join(out,'nfs5.prt'),'wb').write(prt+b''.join(bytes(r) for r in newR))
open(os.path.join(out,'nfs5.car'),'wb').write(car)
# strings
M=loc
nl=len(M['langs']); n0=len(M['langs'][0])
for us,(name,desc,*_) in ULTRA.items():
    for sid,txt in ((us,name),(us+500,desc)):
        for L in range(nl): M['langs'][L].append(txt.encode('cp1252'))
        M['idx'].append((sid,len(M['langs'][0])-1))
M['idx'].sort()
pu_loc.write(M,os.path.join(out,'festrings.loc'))
fields=['id','family','year','set_year','tier','category','sort','name','price','peak_add','template_id','template_family','template_year']
report=[x for x in report if x['id'] in USED]
with open(os.path.join(out,'new_parts_report.csv'),'w',newline='',encoding='utf-8-sig') as f:
    w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(report)
with open(os.path.join(out,'car_summary.csv'),'w',newline='',encoding='utf-8-sig') as f:
    w=csv.writer(f); w.writerow(['car_idx','group','set_year','orig','base_added','ultra_added','tyre_added','wanted_total','final','dropped','removed_superseded'])
    for sm in summary:
        w.writerow([sm['idx'],sm['F'],sm['Ys'],sm['orig'],len(sm['base_ids']),len(sm['ultra_ids']),len(sm['tyre_ids']),sm['total_wanted'],sm['final'],len(sm['dropped']),len(sm['removed_orig'])])
open(os.path.join(out,'audit.txt'),'w').write('\n'.join(audit))
print('new parts',len(newR),'ids',min(pid(r) for r in newR),max(pid(r) for r in newR))
for sm in summary:
    print('car %3d %-10s %4d  orig %2d +base %2d +ultra %2d +tyre %2d  want %3d final %2d dropped %2d superseded-removed %2d'%(sm['idx'],sm['F'],sm['Ys'],sm['orig'],len(sm['base_ids']),len(sm['ultra_ids']),len(sm['tyre_ids']),sm['total_wanted'],sm['final'],len(sm['dropped']),len(sm['removed_orig'])))
print('\n'.join(audit[:40]))
dd=collections.defaultdict(collections.Counter)
for sm in summary:
    for p in sm['dropped']: dd[(sm['F'],sm['Ys'])][ULTRA[sort(BYID[p])][0]]+=1
for k,v in sorted(dd.items()): print('DROPPED',k,dict(v))

