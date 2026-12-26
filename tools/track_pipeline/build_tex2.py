import os; RE=os.environ.get('NFS_RE',r'C:\re').rstrip('\\/')+'/'  # project folder; set NFS_RE to use another
import os,sys; sys.path[:0]=[os.path.join(os.path.dirname(os.path.abspath(__file__)),'..',p) for p in ('archives','track_pipeline','real_road')]
import sys,struct; sys.path.insert(0,'.')
from fshlib import *
from PIL import Image
from rp_enc import refpack_literal
from refpack import unrefpack
# ---- decode GT2 textures
b=open(RE+'gt2/pk/pikes.trp','rb').read()
n=struct.unpack_from('<I',b,0)[0]; o=4; G={}
for i in range(n):
    p=o+8; bl,x,y,w,h=struct.unpack_from('<IHHHH',b,p)
    pal=[struct.unpack_from('<H',b,p+12+2*k)[0] for k in range(16)]; p+=bl
    bl2,x2,y2,w2,h2=struct.unpack_from('<IHHHH',b,p); raw=b[p+12:p+bl2]; W=w2*4
    im=Image.new('RGBA',(W,h2)); px=im.load()
    for yy in range(h2):
        for xx in range(W):
            v=raw[yy*w2*2+xx//2]; c=pal[(v>>4) if xx&1 else v&15]
            px[xx,yy]=(((c&31)*255)//31,(((c>>5)&31)*255)//31,(((c>>10)&31)*255)//31,0 if c==0 else 255)
    G[i]=im; o=p+bl2
def bleed(im):  # fill transparent pixels with nearby opaque colour to avoid dark fringes
    px=im.load(); w,h=im.size; src=[[px[x,y] for x in range(w)] for y in range(h)]
    for it in range(3):
        new=[r[:] for r in src]
        for y in range(h):
            for x in range(w):
                if src[y][x][3]==0:
                    for dx,dy in((1,0),(-1,0),(0,1),(0,-1)):
                        xx,yy=x+dx,y+dy
                        if 0<=xx<w and 0<=yy<h and src[yy][xx][3]>0:
                            c=src[yy][xx]; new[y][x]=(c[0],c[1],c[2],0); break
        src=new
    for y in range(h):
        for x in range(w): px[x,y]=src[y][x]
    return im
def fit(im,w,h,kind='fill'):
    if kind=='tile':   # tile source (2x2) then resize
        t=Image.new('RGBA',(im.width*2,im.height*2))
        for a in range(2):
            for c in range(2): t.paste(im,(a*im.width,c*im.height))
        im=t
    return im.resize((w,h),Image.LANCZOS if im.mode=='RGBA' and min(im.size)<w else Image.BICUBIC)
def sheet(imgs,w,h,pad_bottom=True):
    S=Image.new('RGBA',(w,h),(0,0,0,0)); k=len(imgs); cw=w//k
    for i,im in enumerate(imgs):
        t=im.resize((cw,h),Image.BICUBIC); S.paste(t,(i*cw,0))
    return S
conifer=G[6].crop((0,0,48,64)); bush=G[8]
rep={}
for nm,src in (('clfa',16),('clfb',14),('clfc',17),('clfe',33)): rep[nm]=('tile',G[src])
import numpy as np, colorsys
def recolour(im,th,sat,val,lo=45,hi=175):
    a=np.asarray(im.convert('RGBA')).astype(np.float64)/255; out=a.copy()
    r,g,b_=a[...,0],a[...,1],a[...,2]; mx=a[...,:3].max(-1); mn=a[...,:3].min(-1); d=mx-mn+1e-9
    h=np.where(mx==r,((g-b_)/d)%6,np.where(mx==g,(b_-r)/d+2,(r-g)/d+4))*60; s_=np.where(mx>0,d/(mx+1e-9),0)
    w=((h>=lo)&(h<=hi)&(s_>0.12)).astype(float)
    edge=np.minimum((h-lo)/10,(hi-h)/10).clip(0,1); w=w*edge   # soft edges
    nh=np.where(w>0,th,h); ns=s_*(1-w+w*sat); nv=mx*(1-w+w*val)
    # hsv->rgb
    c=nv*ns; hp=(nh%360)/60; x=c*(1-np.abs(hp%2-1)); m=nv-c
    z=np.zeros_like(c); sel=[(c,x,z),(x,c,z),(z,c,x),(z,x,c),(x,z,c),(c,z,x)]
    R=np.zeros_like(c);Gc=np.zeros_like(c);B=np.zeros_like(c); i=np.floor(hp).astype(int)%6
    for k,(rr,gg,bb_) in enumerate(sel):
        mk=i==k; R[mk]=rr[mk];Gc[mk]=gg[mk];B[mk]=bb_[mk]
    out[...,0]=R+m;out[...,1]=Gc+m;out[...,2]=B+m
    return Image.fromarray((out.clip(0,1)*255+0.5).astype('uint8'),'RGBA')
for nm in 'grs2 grs4 grsd rdsc rdgf rdsh rdbb rdgd rdge rdtg rdbs'.split(): rep[nm]=('recolour',(34,0.78,0.98))
for nm in 'oaka decb deca decc shrb nbsh cas2 cas3 sh80 at15'.split(): rep[nm]=('recolour',(40,0.72,0.88))
# ---- patch fsh
raw,_=unrefpack(open(RE+'backup_canyon/canyon.fsh','rb').read())
bb=bytearray(raw); es=parse(raw); done=[]
for k,e in enumerate(es):
    if e['name'] not in rep: continue
    kind,src=rep[e['name']]; w,h=e['w'],e['h']
    if kind=='recolour':
        im=recolour(img(raw,e),*src); kind='done'
    if kind=='tile': im=fit(src.convert('RGBA'),w,h,'tile')
    elif kind=='fill': im=fit(src,w,h)
    elif kind=='done': pass
    else: im=src(w,h)
    im=im.convert('RGBA'); 
    if kind in('fill','img'): im=bleed(im)
    chain=[]; lv=im; sz=w
    while True:
        chain.append(lv.tobytes('raw','BGRA'))
        if sz==1: break
        sz//=2; lv=im.resize((sz,max(1,h*sz//w)),Image.BOX)
    data=b''.join(chain); nxt=es[k+1]['off'] if k+1<len(es) else len(raw)
    assert 16+len(data)<=nxt-e['off'],(e['name'],len(data),nxt-e['off'])
    bb[e['off']+16:e['off']+16+len(data)]=data; done.append(e['name'])
print('replaced',done)
out=refpack_literal(bytes(bb)); assert unrefpack(out)[0]==bytes(bb)
open(RE+'out/pp_test3/canyon.fsh','wb').write(out); print(len(out))
open('canyon_new.fsh.raw','wb').write(bb)
