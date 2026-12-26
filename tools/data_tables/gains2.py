import struct,sys,csv,os,collections
d=sys.argv[1]
prt=open(d+'/nfs5.prt','rb').read(); car=open(d+'/nfs5.car','rb').read()
R=[prt[i*360:(i+1)*360] for i in range(len(prt)//360)]
u32=lambda r,o: struct.unpack_from('<I',r,o)[0]
B={struct.unpack_from('<h',r,0)[0]:r for r in R}
rows={int(r['index']):r for r in csv.DictReader(open('cars.csv',encoding='utf-8-sig'))}
def simc(i):
    p='../pu_sim/Simulation/CarData/'+rows[i]['sim_file']+'.sim'
    if os.path.exists(p): return list(struct.unpack_from('<16f',open(p,'rb').read(),156))
    return None
def curve(r):
    c=list(struct.unpack_from('<16f',r,272))
    for k in range(1,16):
        if c[k]>500: c[k]=c[k-1]
    return c
BOLT=[5090,5092,5094,5096,5097,5100,5102,5104,5105,5112,5193,5114,5115,5116,5118,5120,5122,5123,5098,5099,5085,5086,5088]
ULT=(5097,5105,5193,5115,5123,5099,5071,5075,5077,5087,5111,5109)
FI=[5062,5064,5066,5068,5070,5071,5072,5074,5075,5077,5078,5080,5082,5084,5087]
IC=[5106,5108,5110,5111,5109]
def total(i,L,ultra):
    sc=simc(i)
    if sc is None: return None
    best={}
    for p in L:
        rr=B[p]; s=u32(rr,4)
        if not any(rr[272:336]) or s>=5200: continue
        if not ultra and s in ULT: continue
        best.setdefault(s,[]).append(curve(rr))
    tot=[0.0]*16
    def add(c):
        for k in range(16): tot[k]+=c[k]
    GROUPS=[[5090,5092,5094,5096,5097],[5100,5102,5104,5105],[5112,5193],[5114,5115],[5116,5118,5120,5122,5123],[5098,5099],[5085,5086,5088]]
    for grp in GROUPS:
        cs=[c for s in grp if s in best for c in best[s]]
        if cs: add(max(cs,key=lambda c:sum(c)))
    fis=[(max(sum(c) for c in best[s]),s) for s in FI if s in best]
    if fis:
        s=max(fis)[1]; add(max(best[s],key=lambda c:sum(c)))
        ics=[(max(sum(c) for c in best[s2]),s2) for s2 in IC if s2 in best]
        if ics: add(max(best[max(ics)[1]],key=lambda c:sum(c)))
    n=max(k for k in range(16) if sc[k]>0)+1
    tc=[sc[k]+tot[k] for k in range(n)]
    return max(sc)/1, max(tc)
if __name__=='__main__':
    # list: stock, old(top) total, new total
    old=open(sys.argv[2],'rb').read() if len(sys.argv)>2 and os.path.exists(sys.argv[2]) else None
    print('idx name | stock | total with best old/base-tier parts | with ultra | gain% old new')
    for i in [0,8,20,32,39,42,44,47,52,56,60,61,65,66,67,68,69,98,99,100,101]:
        r=car[i*1648:(i+1)*1648]; n=struct.unpack_from('<H',r,814)[0]
        L=[struct.unpack_from('<H',r,816+2*k)[0] for k in range(n)]
        a=total(i,L,False); b=total(i,L,True)
        if not a: continue
        print('%3d %-28s %5.0f | %5.0f %5.0f | %+4.0f%% %+4.0f%%'%(i,rows[i]['name'][:28],a[0],a[1],b[1],100*(a[1]/a[0]-1),100*(b[1]/a[0]-1)))
