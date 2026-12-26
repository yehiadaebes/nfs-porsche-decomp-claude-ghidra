import csv,random,copy,os
import best_build2 as b
rnd=random.Random(1950)
src=list(csv.DictReader(open('csv_v7/tournaments.csv',encoding='utf-8-sig')))
ext=list(csv.DictReader(open('csvx8/tournaments.csv',encoding='utf-8-sig')))
cols=list(ext[0].keys())
rows=[]
for r,e in zip(src,ext):
    r=dict(r)
    for k in cols:
        if k not in r: r[k]=e[k]
    rows.append(r)
AZUR,NORM,PYR,MC3=8,14,10,26
def builds(row,cars,colours=None):
    for k in range(1,8):
        c=cars[k-1]; row['opp%d_car'%k]=str(c)
        pick,_=b.best(c); row['opp%d_parts'%k]=' '.join(map(str,sorted(pick.values())))
        if colours: row['opp%d_color_r'%k],row['opp%d_color_g'%k],row['opp%d_color_b'%k]=map(str,colours[k-1])
def races(row,tmpl,spec):
    for i in range(15):
        t='r%02d_'%(i+1)
        if i<len(spec):
            tr,laps,rev=spec[i]; ti=min(i,int(tmpl['num_races'])-1); tt='r%02d_'%(ti+1)
            for f in ['prize_%d'%j for j in range(1,9)]+['safety_bonus','difficulty']: row[t+f]=tmpl[tt+f]
            row[t+'track_id']=str(tr); row[t+'laps']=str(laps); row[t+'reverse']=str(rev)
        else:
            for f in ['track_id','laps','reverse']+['prize_%d'%j for j in range(1,9)]+['safety_bonus']: row[t+f]='0'
            row[t+'difficulty']='0'
    row['num_races']=str(len(spec))
def mix(pool,n=7):   # random but guarantees every model appears
    l=list(pool)+[rnd.choice(pool) for _ in range(n-len(pool))] if len(pool)<=n else [rnd.choice(pool) for _ in range(n)]
    rnd.shuffle(l); return l[:n]
O=lambda i:dict(rows[i])
# A1 Introducing the Porsche
A1=O(0); A1['tournament_id']='1'; A1['era_year']='1950'
builds(A1,mix([76,77]),[(rnd.randrange(30,256),rnd.randrange(30,256),rnd.randrange(30,256)) for _ in range(7)])
races(A1,rows[0],[(AZUR,0,0)])
# A2 356 Event (new content, vanilla id 9)
A2=O(0); A2['index']=''; A2['clone_of']='0'; A2['tournament_id']='9'; A2['era_year']='1954'
A2['text_id_1'],A2['text_id_2'],A2['text_id_3'],A2['text_id_4']='2147','2148','2149','2130'
builds(A2,mix([82,83])); races(A2,rows[0],[(NORM,0,0),(PYR,0,0)])
# A3 356A Challenge (id 13)
A3=O(3); A3['tournament_id']='13'; A3['era_year']='1959'
builds(A3,mix([102,103,105,107])); races(A3,rows[3],[(AZUR,0,1),(MC3,2,0)])
# A4 356B Competition (id 20)
A4=O(4); A4['tournament_id']='20'; A4['era_year']='1962'
builds(A4,[119]*3+[rnd.choice([112,113,118,175]) for _ in range(4)]); races(A4,rows[4],[(PYR,0,1),(NORM,0,1)])
# A5 911 Cup (id 23)
A5=O(9); A5['tournament_id']='23'; A5['era_year']='1967'
builds(A5,[121,123,121,123,121,123,121]); races(A5,rows[9],[(MC3,2,0),(AZUR,0,0),(PYR,0,0)])
# A7 550A Trophy (parts rebuilt, race unchanged: MC3 5 laps)
A7=O(17)
out=list(rows)
for slot,r in zip([0,3,4,8,9,17],[A1,A2,A3,A4,A5,A7]): out[slot]=r
os.makedirs('csv_v9',exist_ok=True)
for fn in os.listdir('csv_v7'):
    if fn!='tournaments.csv': open('csv_v9/'+fn,'wb').write(open('csv_v7/'+fn,'rb').read())
w=csv.DictWriter(open('csv_v9/tournaments.csv','w',newline='',encoding='utf-8-sig'),cols if False else list(out[0].keys())); w.writeheader(); w.writerows(out)
for r in out[:20]:
    if r['era_id']=='521': print(r['index'] or 'new',r['tournament_id'],r['era_year'],r['num_races'],[r['opp%d_car'%k] for k in range(1,8)],[(r['r%02d_track_id'%i],r['r%02d_laps'%i],r['r%02d_reverse'%i]) for i in range(1,int(r['num_races'])+1)])
