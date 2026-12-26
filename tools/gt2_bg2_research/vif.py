import os; RE=os.environ.get('NFS_RE',r'C:\re').rstrip('\\/')+'/'  # project folder; set NFS_RE to use another
import struct
d=open(RE+'bg2_extract/R15/R15W_R15W.ps','rb').read()
def parse(o,n,maxp=80):
    end=o+n; out=[]
    while o<end and len(out)<maxp:
        w=struct.unpack_from('<I',d,o)[0]
        imm=w&0xffff; num=(w>>16)&0xff; cmd=w>>24
        s='%06x: %08x cmd=%02x num=%d imm=%04x'%(o,w,cmd,num,imm)
        o+=4
        if cmd&0x60==0x60:
            vn=(cmd>>2)&3; vl=cmd&3
            bits=[32,16,8,16][vl] if False else [32,16,8,5][vl]
            comp=vn+1
            sz=(comp*bits+7)//8 if vl!=3 else 2
            tot=((num*sz+3)//4)*4  # wl=cl assumed
            s+=' UNPACK V%d-%d addr=%x n=%d bytes=%d'%(comp,bits,imm&0x3ff,num,tot)
            o+=tot
        elif cmd in (0x30,0x31): s+=' STROW/COL'; o+=16
        elif cmd==0x4a: s+=' MPG'; o+=num*8
        out.append(s)
    return out,o
if __name__=='__main__':
    L,o=parse(32000,11276,60)
    print('\n'.join(L)); print(hex(o))
