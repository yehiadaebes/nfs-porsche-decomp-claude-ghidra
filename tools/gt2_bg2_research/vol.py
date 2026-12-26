import os; RE=os.environ.get('NFS_RE',r'C:\re').rstrip('\\/')+'/'  # project folder; set NFS_RE to use another
import struct,os,collections
F=open(RE+'gt2/GT2.VOL','rb')
SIZE=os.path.getsize(F.name)
F.seek(0x590); T=struct.unpack('<10916I',F.read(43664))
F.seek(0xb020); D=F.read(350978)
ents=[]
for i in range(len(D)//32):
    r=D[i*32:i*32+32]; ts=struct.unpack_from('<I',r,0)[0]; fid=r[4]|r[5]<<8|r[6]<<16
    name=r[7:].split(b'\0')[0].decode('latin1'); ents.append((fid,name,ts))
def data(fid):
    a=T[fid]; b=T[fid+1] if fid+1<len(T) else SIZE
    F.seek(a); return F.read(b-a)
