import struct,sys,csv,collections,statistics
d=sys.argv[1]
prt=open(d+'/nfs5.prt','rb').read(); car=open(d+'/nfs5.car','rb').read()
R=[prt[i*360:(i+1)*360] for i in range(len(prt)//360)]
u32=lambda r,o: struct.unpack_from('<I',r,o)[0]
fam=lambda r: bytes(r[8:36]).split(b'\0')[0].decode()
B={struct.unpack_from('<h',r,0)[0]:r for r in R}
year=lambda r: struct.unpack_from('<H',r,70)[0]
INFL=(1,2,2,2,2,3,4,5,4,5,6,7,8,12,4,5,4,2,3,2,3,4,3,5,6,7,2,4,5,8,9,2,5,4,6,3,7,4,7,6,6,4,7,3,6,8,3,4,5,2,4,3,4,2,5,2,1,3,7,5,4,3)
CUM=[0]
for x in INFL: CUM.append(CUM[-1]+x)
A=lambda n:1+CUM[max(0,min(int(n),62))]/100
LAD={'brake':[5000,5002,5004,5006,5003],'spring':[5022,5024,5026,5028,5029],'shock':[5030,5032,5034,5036,5038,5039],
 'intake':[5148,5090,5092,5094,5096,5097],'fly':[5100,5102,5104,5105],'exh':[5116,5118,5120,5122,5123],'thr':[5192,5112,5193],
 'inj':[5162,5114,5115],'ecu':[5152,5098,5099],'ic':[5106,5108,5110,5111,5109],'carb':[5085,5086,5088],
 'turbo':[5062,5064,5066,5068,5070,5071],'twin':[5062,5072,5074,5075,5077],'sc':[5078,5080,5082,5084,5087],'sway':[5040,5042,5044,5045],
 'tyre':[5136,5137,5139],'wt':[5059,5061,5063,5065]}
import csv as _c
names={int(r['index']):r['name'] for r in _c.DictReader(open('cars.csv',encoding='utf-8-sig'))}
yrs={int(r['index']):int(r['year']) for r in _c.DictReader(open('cars.csv',encoding='utf-8-sig'))}
bad=0; badorig=0
for i in range(len(car)//1648):
    r=car[i*1648:(i+1)*1648]; n=struct.unpack_from('<H',r,814)[0]
    if not n: continue
    L=[struct.unpack_from('<H',r,816+2*k)[0] for k in range(n)]
    bys=collections.defaultdict(list)
    for p in L: bys[u32(B[p],4)].append(B[p])
    for k,lad in LAD.items():
        seq=[]
        for s in lad:
            if s in bys:
                rr=sorted(bys[s],key=lambda r:-year(r))[0]
                seq.append((s,rr))
        for (s1,r1),(s2,r2) in zip(seq,seq[1:]):
            if k=='tyre' and False: continue
            y1,y2=year(r1),year(r2); p1,p2=u32(r1,92),u32(r2,92)
            if k=='wt': continue
            if k=='twin' and s1==5062: pass
            for g in range(max(y1,y2,yrs[i]),2001):
                if p2*A(g-y2)<=p1*A(g-y1)*1.0:
                    new=(struct.unpack_from('<h',r1,0)[0]>=732 or struct.unpack_from('<h',r2,0)[0]>=732)
                    if new: bad+=1; print('INVERSION car',i,names[i][:24],k,s1,p1,y1,'>=',s2,p2,y2,'at game year',g)
                    else: badorig+=1
                    break
print('inversions involving new parts:',bad,' among originals only:',badorig)
