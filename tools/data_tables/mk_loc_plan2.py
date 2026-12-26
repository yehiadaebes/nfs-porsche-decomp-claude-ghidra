import csv,json,sys,bisect
sys.path.insert(0,'.')
import pu_loc
CSV=sys.argv[1]; LOCIN=sys.argv[2]; LOCOUT=sys.argv[3]; DESC=sys.argv[4]
import re
D={}
for blk in open(DESC,encoding='utf-8-sig').read().split('='*70)[1:]:
    mm=re.search(r'slot id (\d+)',blk); nd=re.search(r'NEW DESCRIPTION:(.*)',blk,re.S)
    if mm and nd and nd.group(1).strip(): D[mm.group(1)]=' '.join(nd.group(1).split())
D['32']=D['32'].replace('five lap','eight lap')
print(len(D),'descriptions read')
m=pu_loc.read(LOCIN); idx=sorted(m['idx']); ids=[a for a,_ in idx]; assert [a for a,_ in m['idx']]==ids
d=dict(idx); S=lambda i:m['langs'][0][d[i]]
rows=list(csv.DictReader(open(CSV+'/tournaments.csv',encoding='utf-8-sig'))); cols=list(rows[0].keys())
texts={t['tournament_id']:t for t in json.load(open(CSV+'/_texts.json'))}
nxt=[30000]; newidx=[]
def new(text):
    nid=nxt[0]; nxt[0]+=1
    i=len(m['langs'][0])
    for L in m['langs']: L.append(text.encode('cp1252'))
    m['idx'].append((nid,i)); return nid
for r in rows:
    t=texts[r['tournament_id']]
    old_title=S(int(r['text_id_2'])).decode('cp1252')
    keep=(old_title==t['_title'])
    desc_old=int(r['text_id_3'])
    r['text_id_2']=str(new(t['_title'])) if not keep else r['text_id_2']
    r['text_id_1']=str(new(t['_short']))
    r['text_id_3']=str(new(D[r['tournament_id']])) if r['tournament_id'] in D else str(desc_old if keep else new('[Placeholder] %s - description to be written.'%t['_title']))
    r['text_id_4']=str(new(t['_restr']))
m['idx'].sort()
pu_loc.write(m,LOCOUT)
w=csv.DictWriter(open(CSV+'/tournaments.csv','w',newline='',encoding='utf-8-sig'),cols); w.writeheader(); w.writerows(rows)
m2=pu_loc.read(LOCOUT); d2=dict(m2['idx'])
for r in rows[:3]: print([m2['langs'][0][d2[int(r['text_id_%d'%k])]] for k in (1,2,3,4)])
print(len(m2['idx']),'strings')
