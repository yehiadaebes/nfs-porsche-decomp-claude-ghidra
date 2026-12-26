import csv,random,os,sys,shutil,copy
sys.path.insert(0,'../v3')
import best_build2 as b, pu_loc
rnd=random.Random(2026)
SRC='csv_v10'; OUT=sys.argv[1] if len(sys.argv)>1 else 'csv_v11'
rows=list(csv.DictReader(open(SRC+'/tournaments.csv',encoding='utf-8-sig')))
cars={int(r['id']):r for r in csv.DictReader(open(SRC+'/cars.csv',encoding='utf-8-sig'))}
by={r['tournament_id']:r for r in rows}
# ---------- car groups ----------
cops={131,211,217,218,219,220}; dups={221,222,223}
def grp(era,cls=None):
    return [i for i,c in cars.items() if c['era_id']==str(era) and i not in cops|dups and (cls is None or c['class_id']==str(cls)) and i<186+100 and int(c['price'])>0]
classic=grp(521); golden=grp(522); modern=grp(523)
class3_all=[i for i in grp(521)+grp(522)+grp(523) if cars[i]['class_id']=='501']
# ---------- tracks ----------
MC={18,25,26,29,30}
NEW={'C':[8,14,10,26],'G':[9,34,16,18,25],'M':[13,11,12,29,30]}
def race(t,rev=0,laps=None):
    if laps is None: laps=2 if t in MC else 0
    return (t,laps,rev)
class Era:
    def __init__(s,k,phase=2): s.new=list(NEW[k]); s.avail=[]; s.used=set(); s.cnt=0; s.phase=phase
    def unlock(s,prev): s.avail=list(prev)+s.new
    def pick(s,n,first_forward=False,laps=None,force=None):
        out=[]; tracks=[]
        for j in range(n):
            pool=[t for t in s.new if t not in s.used and t not in tracks] or [t for t in s.avail if t not in s.used and t not in tracks] or [t for t in s.avail if t not in tracks]
            t=rnd.choice(pool) if not (force and j==0) else force
            tracks.append(t); s.used.add(t)
            rev=1 if (s.cnt%3==s.phase) else 0
            if (first_forward and j==0) or (force and j==0): rev=0
            s.cnt+=1
            out.append(race(t,rev,laps))
        return out
C=Era('C',2); C.unlock([]); G=Era('G',1); G.unlock(NEW['C']); M=Era('M',0); M.unlock(NEW['C']+NEW['G'])
# ---------- helper to fill a row ----------
def fill_races(row,tmpl,spec):
    for i in range(15):
        t='r%02d_'%(i+1)
        if i<len(spec):
            tr,laps,rev=spec[i]; ti=min(i,int(tmpl['num_races'])-1); tt='r%02d_'%(ti+1)
            for f in ['prize_%d'%j for j in range(1,9)]+['safety_bonus']: row[t+f]=tmpl[tt+f]
            row[t+'difficulty']='1'; row[t+'track_id']=str(tr); row[t+'laps']=str(laps); row[t+'reverse']=str(rev)
        else:
            for f in ['track_id','laps','reverse','difficulty','safety_bonus']+['prize_%d'%j for j in range(1,9)]: row[t+f]='0'
    row['num_races']=str(len(spec))
def fill_opp(row,cl):
    assert len(cl)==7
    for k in range(1,8):
        c=cl[k-1]; row['opp%d_car'%k]=str(c)
        pick,_=b.best(c); assert len(pick)<=20,(c,len(pick))
        row['opp%d_parts'%k]=' '.join(map(str,sorted(pick.values())))
        for ch in 'rgb': row['opp%d_color_%s'%(k,ch)]=str(rnd.randrange(30,256))
def alt(a,bb,n=7): return [a if i%2==0 else bb for i in range(n)]
def rc(pool,n): return [rnd.choice(pool) for _ in range(n)]
def mixall(pool,n=7):   # random, every model appears at least once if possible
    l=(list(pool)+rc(pool,max(0,n-len(pool))))[:n] if len(pool)<=n else rc(pool,n)
    rnd.shuffle(l); return l
# ---------- plan ----------
P=[]   # (tid, title, short, restriction, year, elig, opp, races)
def add(tid,title,short,restr,year,elig,opp,races): P.append(dict(tid=str(tid),title=title,short=short,restr=restr,year=year,elig=elig,opp=opp,races=races))
pre_a=[76,78,173,80,82,77,79,174,81,83]; a356=[84,98,100,102,106,107,97,99,101,103,104,105]
b356=[108,110,112,109,111,113,119,116,117,118,114,115,175]
# ---- Classic main ----
add(1,'356 Challenge','356','356 models up to 1956 only',1954,pre_a,mixall(pre_a),C.pick(1,True,force=26))
add(9,'356A Event','356A','356A models only',1959,a356,mixall([102,103,105,107]),C.pick(1))
add(13,'356B Competition','356B','356B models only',1962,b356,[119]*3+rc([112,113,118,175],4),C.pick(2))
add(20,'911 Cup','911 Cup','1965-67 911s only',1967,[120,121,122,123],alt(121,123),C.pick(2))
add(23,'Classic Era Final Challenge','Final','Classic Era cars only',1972,classic,[124,125,121,123,168,119,119],C.pick(3))
add(31,'550A Proving Ground','550 A','550 A Spyders only',1972,[168],[168]*7,[race(26,0,2)])
# remap: ids in file order are 1,9,13,20,23,31 -> assigned above in that order
# ---- Golden main ----
G.unlock(NEW['C'])
g=[]
add(2,'914 Trophy','914','914s only',1974,[127,129,128],[128]*7,G.pick(2))
class3g=[i for i in golden if cars[i]['class_id']=='501']
add(4,'Class 3 Challenge','Class 3','Golden Era Class 3 cars only',1975,class3g,[124,125,128,124,125,128,124] if False else [124,125,128,124,125,128,124],G.pick(2))
# P3 and P6 = Steele and Amazon drivers: set below by driver id lookup
add(24,'Carrera RS 2.7 Competition','RS 2.7','911 Carrera RS 2.7 only',1976,[126],[126]*7,G.pick(3))
add(25,'Turbo Introduction','Turbo','911 Turbo 3.0 or 3.3 only',1978,[209,134],[134]*7,G.pick(3))
add(26,'944 Cup','944 Cup','Golden Era 944s only',1988,[138,140,141],[141]*4+[140]*3,G.pick(4))
add(27,'Golden Era Final Challenge','Final','Golden Era cars only',1988,[i for i in golden],[169,169,134,209,141,126,140],G.pick(4))
add(32,'935 Endurance','935','935s only',1988,[169],[169]*7,[race(18,0,8)])
# ---- Modern main ----
c3m=[i for i in modern if cars[i]['class_id']=='501']
add(15,'Class 3 Trophy','Class 3','Class 3 only',1991,[178,143,177,142,179,144,185,184,161,167],mixall([i for i in c3m if i not in(161,167)]),M.pick(2))
add(16,'964 Turbo Gauntlet','964 Turbo','964 turbos only',1993,[146,152],[152]*7,M.pick(2))
add(18,'Class 2 Trophy','Class 2','Modern Era Class 2 only',1999,[i for i in modern if cars[i]['class_id']=='502'],rc([163,165],4)+[180,rnd.choice([154,159]),146],M.pick(3))
add(28,'Boxster Showcase','Boxster','Boxster and Boxster S only',2000,[161,167],[167]*7,M.pick(3))
add(29,'Class 1 Trophy','Class 1','996 or 993 Turbo only',2000,[166,157],[166]*7,M.pick(4))
add(30,'Beat the GT1','Beat GT1','Modern Era cars only',2000,modern,[170]*3+mixall([166,134,209],4) ,M.pick(5))
add(33,'Final Challenge','Final','911 GT1s only',2000,[170],[170]*7,[race(29,0,5)])
# ---- Classic club ----
cc=NEW['C']; tmpl_race=lambda tid:by[tid]
r40=C.avail and [race(t,rnd.randint(0,1)) for t in rnd.sample([8,14,10,26],2)]
add(40,'356 Challenge - Part 2','356 Part 2','Any 356, 356A or 356B',0,None,[119,119,rnd.choice([112,113,118,175]),rnd.choice([112,113,118,175]),rnd.choice([102,103,105,107]),rnd.choice([102,103,105,107]),rnd.choice([82,83])],r40)
add(41,'550A vs 911 Test','550A vs 911','550 A Spyders only',0,[168],alt(124,125),[race(10),race(34),race(8)])
add(42,'550A Competition','550A Comp.','550 A Spyders only',0,[168],[168]*7,[race(18,0,2),race(25,0,2),race(26,0,2)])
add(44,'Top Gear Classic Car Rally','Classic Rally','Classic Era only',0,None,[124,125,121,123,168,119,128],None)
# ---- Golden club ----
add(46,'911 Collection','911 Collection','Golden Era cars (no 935)',0,[i for i in golden if i!=169],[177,142,134,209,126,126,126],None)
add(47,'Widowmaker Challenge','Widowmaker','Classic and Golden Era, no 930 Turbo or 935',0,[i for i in classic+golden if i not in(134,209,169)],[134]*7,None)
add(48,'Classic Endurance Rally','Endurance Rally','Classic and Golden Era',0,classic+golden,[169]*7,'rally_rev')
add(49,'Carrera RS Challenge Part 2','RS Part 2','911 Carrera RS 2.7 only',0,[126],[126]*7,'rs2')
add(53,'Hillclimb','Hillclimb','Classic and Golden Era',0,None,[169,142,134,141,184,126,140],None)
add(54,'Monte Carlo 935','MC 935','935s only',0,[169],[169]*7,[race(25,0,3),race(26,0,3),race(29,0,3),race(30,0,3)])
# ---- Modern club ----
add(55,'GT1 Rally','GT1 Rally','None',0,None,[170]*7,'rally_shuf')
add(56,'Hillclimb 2','Hillclimb 2','None',0,None,[170,166,157,165,180,146,144],None)
add(57,'Monte Carlo GT1','MC GT1','911 GT1s only',0,[170],[170]*7,[race(18,0,3),race(25,0,3),race(26,0,3),race(29,0,3),race(30,0,3)])
add(58,'Rally of Europe','Rally of Europe','Class 3 cars only',0,sorted(class3_all),None,None)
add(59,'Turbo Trophy','Turbo','Factory Turbos only',0,None,[166]*4+[157]*3,None)
# ---------- post-processing ----------
spec0={p['tid']:p for p in P}
gt=['2','4','24','25','26','27']
def gcount(skip=None):
    c={}
    for t in gt:
        for k,(tr,lp,rv) in enumerate(spec0[t]['races']):
            if (t,k)!=skip: c[tr]=c.get(tr,0)+1
    return c
# Golden Final Challenge: first circuit -> point-to-point, picking the least-used track
fr=spec0['27']['races']
if fr[0][0] in MC:
    cnt=gcount(('27',0)); p2p=[x for x in G.avail if x not in MC]
    low=min(cnt.get(x,0) for x in p2p); cand=[x for x in p2p if cnt.get(x,0)==low and x not in [r[0] for r in fr[1:]]]
    fr[0]=race(rnd.choice(cand),fr[0][2])
# at least one forward MC2 in Golden main
if not any(tr==25 and rv==0 for t in gt for tr,lp,rv in spec0[t]['races']):
    done=False
    for t in gt:
        for k,(tr,lp,rv) in enumerate(spec0[t]['races']):
            if tr==25 and not done: spec0[t]['races'][k]=(25,lp,0); done=True
    if not done:
        cnt=gcount(); t='24'; ks=[k for k,(tr,lp,rv) in enumerate(spec0[t]['races']) if cnt[tr]>1 and tr not in(25,)]
        k=ks[-1]; spec0[t]['races'][k]=race(25,0)
# prize targets: 3rd place total (race+safety+champion) / scale factors
def prize_scale(r,tmpl_races,target3=None,factor=None):
    pass
# ---------- apply ----------
orig_rally=[(int(by['58']['r%02d_track_id'%i]),int(by['58']['r%02d_laps'%i]),int(by['58']['r%02d_reverse'%i])) for i in range(1,10)]
orig48=[(int(by['48']['r%02d_track_id'%i]),0,1) for i in range(1,10)]
rs2_tracks=rnd.sample(NEW['M'],3)
out=[]
spec={p['tid']:p for p in P}
assert set(spec)==set(r['tournament_id'] for r in rows),set(r['tournament_id'] for r in rows)^set(spec)
for r in rows:
    r=dict(r); p=spec[r['tournament_id']]; t=r['tournament_id']
    r['_title']=p['title']; r['_short']=p['short']; r['_restr']=p['restr']
    if p['year']: r['era_year']=str(p['year'])
    if p['elig'] is not None: r['eligible_cars']=' '.join(map(str,p['elig']))
    # races
    rc_=p['races']
    if rc_=='rally_rev': rc_=[(t_,0,1) for t_,_,_ in orig48]; rnd.shuffle(rc_)
    elif rc_=='rs2': rc_=[race(t_,rnd.randint(0,1),3 if t_ in MC else 0) for t_ in rs2_tracks]
    elif rc_=='rally_shuf': rc_=list(orig_rally); rnd.shuffle(rc_)
    elif rc_ is None: rc_=[(int(r['r%02d_track_id'%i]),int(r['r%02d_laps'%i]),int(r['r%02d_reverse'%i])) for i in range(1,int(r['num_races'])+1)]
    fill_races(r,by[t],rc_)
    TG={'1':11000,'9':16000,'13':21000}; FA={'24':32500/22500,'25':40000/25000}
    if t in TG or t in FA:
        n_=int(r['num_races']); fixed=sum(int(r['r%02d_prize_3'%k])+int(r['r%02d_safety_bonus'%k]) for k in range(1,n_+1))
        f=FA[t] if t in FA else (TG[t]-fixed)/int(r['champ_prize_3'])
        for k in range(1,9): r['champ_prize_%d'%k]=str(int(round(int(r['champ_prize_%d'%k])*f/50.0)*50))
        if t in TG: assert int(r['champ_prize_3'])+fixed>=TG[t],(t,r['champ_prize_3'],fixed)
    # opponents
    opp=p['opp']
    if opp is None: opp=[int(r['opp%d_car'%k]) for k in range(1,8)]
    if t=='4':   # Class 3 Challenge: P3 / P6 are the Steele and Amazon drivers -> 914 2.0
        names={}
        pers={int(x['driver_id']) if 'driver_id' in x else None:x for x in []}
    fill_opp(r,opp)
    out.append(r)
os.makedirs(OUT,exist_ok=True)
for fn in os.listdir(SRC):
    if fn!='tournaments.csv': shutil.copy(SRC+'/'+fn,OUT+'/'+fn)
U={120:1972,121:1972,122:1972,123:1972,127:1976,168:2000,169:2000,157:2000,124:1976,125:1976,209:1988,146:1999,152:1999,126:1988}
for c in (153,154,155,156,158,159,160,162,163,164,165,180,181): U[c]=2000
Y={169:1988}
cf=OUT+'/cars.csv'; cr=list(csv.DictReader(open(cf,encoding='utf-8-sig'))); cc_=list(cr[0].keys())
for x in cr:
    i=int(x['id'])
    if i in U: x['year_until']=str(U[i])
    if i in Y: x['year']=str(Y[i])
w_=csv.DictWriter(open(cf,'w',newline='',encoding='utf-8-sig'),cc_); w_.writeheader(); w_.writerows(cr)
cols=[k for k in out[0] if not k.startswith('_')]
open(OUT+'/_titles.csv','w',newline='',encoding='utf-8').write('')
w=csv.DictWriter(open(OUT+'/tournaments.csv','w',newline='',encoding='utf-8-sig'),cols,extrasaction='ignore'); w.writeheader(); w.writerows(out)
import json; json.dump([{k:r[k] for k in('tournament_id','_title','_short','_restr','text_id_1','text_id_2','text_id_3','text_id_4')} for r in out],open(OUT+'/_texts.json','w'),indent=1)
for r in out:
    n=int(r['num_races'])
    print(r['tournament_id'],r['era_id'],r['era_year'],r['_title'],[ (r['r%02d_track_id'%i],r['r%02d_laps'%i],r['r%02d_reverse'%i]) for i in range(1,n+1)],[r['opp%d_car'%k] for k in range(1,8)])
