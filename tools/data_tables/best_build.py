import os; RE=os.environ.get('NFS_RE',r'C:\re').rstrip('\\/')+'/'  # project folder; set NFS_RE to use another
import csv,struct,collections
D=RE+'tables/data_orig'
P={int(p['part_id']):p for p in csv.DictReader(open('csv_v5/parts.csv',encoding='utf-8-sig'))}
car=open(D+'/nfs5.car','rb').read()
def rec(cid):
    for i in range(109):
        if struct.unpack_from('<H',car,i*1648)[0]==cid: return car[i*1648:(i+1)*1648]
def allowed(cid):
    r=rec(cid); out=[]
    for k in range(0,40):
        v=struct.unpack_from('<H',r,812+2*k)[0]
        if v==0: 
            if k>20 and not out[-1:]: break
            if k>20: break
            continue
        out.append(v)
    return out
def stock(cid):
    r=rec(cid); n=struct.unpack_from('<H',r,956)[0]
    return [struct.unpack_from('<H',r,958+2*k)[0] for k in range(n)]
def cat(pid):
    p=P[pid]
    if p['sort_code']=='5302': return 'Body (shell)'
    return p['name'] or 'Unnamed-5124..5138'
def best(cid):
    by=collections.defaultdict(list)
    for pid in allowed(cid):
        if pid in P: by[cat(pid)].append(pid)
    pick={}
    for c,l in by.items():
        l.sort(key=lambda x:(-int(P[x]['value_92']),float(P[x]['float_96'])))
        pick[c]=l[0]
    pick.pop('Engine',None)   # decided with the user: keep the standard engine, no aftermarket engines
    return pick,by
if __name__=='__main__':
    for cid in (83,76):
        pick,by=best(cid)
        print('car',cid,'allowed',allowed(cid))
        print(' categories:',{c:l for c,l in by.items()})
        print(' best:',sorted(pick.values()))
    print('user chose for car 83:',sorted([88,630,47,48,49,46,44,41,38,71,57,55,53,51]))
