import os; RE=os.environ.get('NFS_RE',r'C:\re').rstrip('\\/')+'/'  # project folder; set NFS_RE to use another
import csv,struct,collections
D=RE+'tables/data_orig'
P={int(p['part_id']):p for p in csv.DictReader(open('csv_v5/parts.csv',encoding='utf-8-sig'))}
car=open(D+'/nfs5.car','rb').read()
def rec(cid):
    for i in range(109):
        if struct.unpack_from('<H',car,i*1648)[0]==cid: return car[i*1648:(i+1)*1648]
def stock(cid):
    r=rec(cid); n=struct.unpack_from('<H',r,956)[0]
    return [struct.unpack_from('<H',r,958+2*k)[0] for k in range(n)]
def fams(cid): return {P[s]['car_family'] for s in stock(cid) if s in P}
def allowed(cid):
    r=rec(cid); F=fams(cid); out=[]; o=800
    while o<956 and not all(struct.unpack_from('<H',r,o+2*j)[0]==0 for j in range(3)):
        v=struct.unpack_from('<H',r,o)[0]
        if v in P and P[v]['car_family'] in F and v not in out: out.append(v)
        o+=2
    for s in stock(cid):
        if s not in out: out.append(s)
    return out
def cat(pid):
    p=P[pid]
    if p['sort_code']=='5302': return 'Body (shell)'
    return p['name'] or 'Unnamed'
def best(cid):
    by=collections.defaultdict(list)
    for pid in allowed(cid): by[cat(pid)].append(pid)
    pick={}
    for c,l in by.items():
        if c=='Gear Box':   # high-speed: newest year, highest sort code (5018 = lowest float_96)
            l.sort(key=lambda x:(-int(P[x]['year']),-int(P[x]['sort_code']),-int(P[x]['value_92'])))
        else:
            l.sort(key=lambda x:(-int(P[x]['value_92']),float(P[x]['float_96'])))
        pick[c]=l[0]
    for c in ('Engine','Engine (Standard)','Body (shell)'): pick.pop(c,None)
    for p in stock(cid):
        if cat(p) in ('Engine','Engine (Standard)','Body (shell)'): pick['stock:'+cat(p)]=p
    st=stock(cid)
    for c in ('Rims','Roof','Spoiler','Front Dam / Rear Dam'):   # cosmetic: keep only the car's stock one
        sp=[p for p in st if cat(p)==c]
        if sp: pick[c]=sp[0]
        else: pick.pop(c,None)
    for c in ('Shifter','Sway Bars'):
        if len(pick)<=20: break
        pick.pop(c,None)
    return pick,by
if __name__=='__main__':
    import sys
    for cid in map(int,sys.argv[1:]):
        pick,by=best(cid)
        print(cid,rec(cid)[2:24].split(b'\0')[0],'stock',[(s,cat(s)) for s in stock(cid)])
        print(' best:',[(c,v,P[v]['value_92'],P[v]['sort_code']) for c,v in sorted(pick.items())])
