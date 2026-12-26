import os; RE=os.environ.get('NFS_RE',r'C:\re').rstrip('\\/')+'/'  # project folder; set NFS_RE to use another
import sys,struct; sys.path.insert(0,'.')
import numpy as np
from fshlib import *
raw=open(RE+'backup_canyon/Sky_Canyon.fsh','rb').read(); assert raw[:4]==b'SHPI'
bb=bytearray(raw); es={e['name']:e for e in parse(raw)}
def gm(l,dark,light,g=1.0):
    l=np.clip(l,0,1)**g; return np.array(dark)[None,:]/255*(1-l[:,None])+np.array(light)[None,:]/255*l[:,None]
def lum(c): return .3*c[:,0]+.59*c[:,1]+.11*c[:,2]
def do32(e,dark,light,g=1.0,keep_sat=0.0):
    w,h=e['w'],e['h']; n=w*h; d=np.frombuffer(raw[e['off']+16:e['off']+16+n*4],np.uint8).reshape(n,4).astype(float)/255
    rgb=d[:,[2,1,0]]; new=gm(lum(rgb),dark,light,g)
    out=np.zeros((n,4)); out[:,0]=d[:,2]*0;  # placeholder
    o=np.zeros((n,4),np.uint8); o[:,0]=(new[:,2]*255+.5); o[:,1]=(new[:,1]*255+.5); o[:,2]=(new[:,0]*255+.5); o[:,3]=d[:,3]*255
    bb[e['off']+16:e['off']+16+n*4]=o.tobytes()
def do1555(e,dark,light,g=1.0):
    w,h=e['w'],e['h']; d=np.frombuffer(raw[e['off']+16:e['off']+16+w*h*2],'<u2').astype(int)
    r=((d>>10)&31)/31; gg=((d>>5)&31)/31; b=(d&31)/31; a=(d>>15)&1
    new=gm(lum(np.stack([r,gg,b],1)),dark,light,g)
    q=(new*31+.5).astype(int); v=(q[:,0]<<10)|(q[:,1]<<5)|q[:,2]|(a<<15)
    # keep fully transparent pixels as 0
    v=np.where(a==1,v,d)
    bb[e['off']+16:e['off']+16+w*h*2]=v.astype('<u2').tobytes()
do32(es['st1a'],(12,34,92),(112,118,140),1.0)
do32(es['sc1a'],(95,80,85),(190,160,140))
do32(es['cc1a'],(95,80,85),(190,160,140))
do32(es['hzcl'],(150,120,100),(150,120,100))
for nm in ('hor1','hor2','horz'): do1555(es[nm],(34,30,40),(196,150,118),1.15)
open(RE+'out/pp_test3/Canyon_sky_dark.fsh','wb').write(bb)
from PIL import Image
S=Image.new('RGB',(4*260,260),(60,0,60))
for k,nm in enumerate(('hor1','st1a','cc1a','horz')):
    e=es[nm]; w,h=e['w'],e['h']; r_=bytes(bb)
    if e['code']==125:
        im=Image.frombuffer('RGBA',(w,h),r_[e['off']+16:e['off']+16+w*h*4],'raw','BGRA',0,1)
    else:
        d=np.frombuffer(r_[e['off']+16:e['off']+16+w*h*2],'<u2').astype(int); a=np.zeros((h,w,4),np.uint8)
        d=d.reshape(h,w); a[...,0]=((d>>10)&31)*255//31; a[...,1]=((d>>5)&31)*255//31; a[...,2]=(d&31)*255//31; a[...,3]=np.where(d&0x8000,255,0); im=Image.fromarray(a,'RGBA')
    im=im.resize((256,256),Image.NEAREST); bg=Image.new('RGB',im.size,(70,100,160)); bg.paste(im,mask=im.split()[3]); S.paste(bg,(k*260,0))
S.save(RE+'out/pp_test3/sky_dark.png')
