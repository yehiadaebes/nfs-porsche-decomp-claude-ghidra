import os; RE=os.environ.get('NFS_RE',r'C:\re').rstrip('\\/')+'/'  # project folder; set NFS_RE to use another
import struct,numpy as np
d=open(RE+'bg2_extract/R15/R15W_R15W.ps','rb').read()
T=np.array(struct.unpack_from('<%dI'%(288*3),d,28512+32)).reshape(-1,3)
def batches(o,n):
    """parse VIF stream; return list of batches dict"""
    end=o+n; out=[]; cur=None
    while o+4<=end:
        w=struct.unpack_from('<I',d,o)[0]; imm=w&0xffff; num=(w>>16)&0xff; cmd=w>>24; o+=4
        if cmd&0x60==0x60:
            vn=(cmd>>2)&3; vl=cmd&3
            bits=[32,16,8,5][vl]; comp=vn+1
            sz=(comp*bits+7)//8 if vl!=3 else 2
            tot=((num*sz+3)//4)*4
            addr=imm&0x3ff
            if cur is None: cur={}
            cur[(comp,bits,addr)]=(o,num)
            o+=tot
        elif cmd in (0x30,0x31):
            if cmd==0x31:
                if cur: out.append(cur)
                cur={}
            o+=16
        elif cmd==0x4a: o+=num*8
    if cur: out.append(cur)
    return out

def all_chunks():
    pos=32000; res=[]
    for k in range(288):
        A=int(T[k,0])
        if A==0: continue
        res.append((k,pos,A)); pos+=A
    return res,pos
