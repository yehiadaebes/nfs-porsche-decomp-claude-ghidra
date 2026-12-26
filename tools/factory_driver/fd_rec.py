import os; RE=os.environ.get('NFS_RE',r'C:\re').rstrip('\\/')+'/'  # project folder; set NFS_RE to use another
import struct,sys,os
sys.path.insert(0,'.')
R=RE
d=bytearray(open(R+'backup_vanilla/SaveData/XXDefXX.sav','rb').read())
h=open(R+'NFSPU/SaveData/8Hardy.sav','rb').read()
c=bytearray(open(R+'NFSPU/SaveData/XXDefXX.sav','rb').read())
assert len(c)==len(d)==147684
RS=lambda r:13+240*r
UNMENT=[4,5,9,10,12,13,15,17,18,20,21,23,25,26,28,29,31,32,33,34]
new=bytearray(c)
for m in UNMENT:
    r=m-1
    rec=bytes(d[RS(r):RS(r)+16])+bytes(h[RS(r)+16:RS(r)+228])+bytes(c[RS(r)+228:RS(r)+232])
    new[RS(r):RS(r)+232]=rec
def settime(m,sec):
    r=m-1; new[RS(r)+194]=sec&255; new[RS(r)+195]=sec>>8
settime(2,24); settime(19,36)
# mission 14: traffic like mission 6 -> b84=0 (no traffic), b86=2 (police); time for full track
r=13; new[RS(r)+84]=0; new[RS(r)+86]=2; settime(14,300)
# validation vs current tables
prt=open(R+'NFSPU/FEData/Data/nfs5.prt','rb').read(); pids={struct.unpack_from('<h',prt,i*360)[0] for i in range(len(prt)//360)}
car=open(R+'NFSPU/FEData/Data/nfs5.car','rb').read(); cids={struct.unpack_from('<H',car,i*1648)[0] for i in range(len(car)//1648)}
bad=0
for r in range(34):
    b=new[RS(r):RS(r)+232]; n=b[114]|b[115]<<8
    parts=[b[116+2*k]|b[117+2*k]<<8 for k in range(n)]
    miss=[p for p in parts if p not in pids]; cid=b[112]|b[113]<<8
    t=b[194]|b[195]<<8
    flag=''
    if miss or cid not in cids: flag='  <-- PROBLEM car_ok=%s missing parts %s'%(cid in cids,miss); bad+=1
    print('M%2d car %3d parts %2d time %3d b84 %d b86 %d%s'%(r+1,cid,n,t,b[84],b[86],flag))
print('bad',bad)
open('new_default.bin','wb').write(new)
