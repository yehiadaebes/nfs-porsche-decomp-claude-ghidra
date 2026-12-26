import sys; sys.path.insert(0,'.'); pass
import numpy as np, math
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from fdlib import *
try: from fsh import load          # briefing-picture loader; this helper was not kept
except ImportError:
    def load(path): raise RuntimeError('fsh.py is not in the repository: briefing picture not shown')
def draw(ax,scn,title='',view=None):
    wp=0
    try: P_=route(scn)
    except Exception: P_=None
    for e in scn.els:
        if e['kind']=='geom' and e['f'][0]=='1' and '_t' not in e and P_ is not None and len(P_)>1:
            q=np.array([e['pos'][0],e['pos'][2]]); i,t_,d_=seg_info(P_,q); v=P_[i+1]-P_[i]; e['_t']=v/np.linalg.norm(v)
    for e in scn.els:
        if e['kind']=='trig':
            s=e['seg']; k=e['f'][0]
            c={'0':'gray','1':'red','2':'green'}[k]
            ax.plot([s[0],s[3]],[s[2],s[5]],'-',color=c,lw=2)
            if k=='0':
                wp+=1; ax.text((s[0]+s[3])/2,(s[2]+s[5])/2,str(wp),fontsize=7,color='k',weight='bold')
        elif e['f'][0]=='0':
            t=tagname(e); ax.plot(e['pos'][0],e['pos'][2],'o',color='orange' if t=='CONE' else 'brown',ms=3)
        else:
            t=tagname(e); R=np.array(e['rot']).reshape(3,3); n=np.array([R[2,0],R[2,2]]); n/=np.linalg.norm(n)+1e-9
            x,z=e['pos'][0],e['pos'][2]
            L=14 if view is None else view
            col={'ARW1':'tab:blue','ARW2':'tab:purple','ARW3':'tab:red','ARW4':'k'}[t]
            # LH rule: driver travelling along +n sees LEFT glyph; along -n sees RIGHT glyph
            tl=n if True else -n
            for sgn,g in ((1,'L'),(-1,'R')):
                tr=n*sgn
                a0=np.array([x,z])-tr*L; a1=np.array([x,z])
                lab={'ARW1':'^','ARW2':'90','ARW3':'U','ARW4':'360'}[t]
                if t!='ARW1': lab+=g
                strong = ('_t' not in e) or (np.dot(tr,e['_t'])>0)
                if t=='ARW1' and '_t' not in e and sgn==-1: continue
                if not strong: continue
                ax.annotate('',xy=(x,z),xytext=tuple(a0),arrowprops=dict(arrowstyle='-|>',color=col,lw=1.6))
                ax.text(a0[0],a0[1],lab,fontsize=7,color=col,ha='center',weight='bold')
    ax.set_aspect('equal'); ax.set_title(title,fontsize=8); ax.tick_params(labelsize=6)
def sheet(items,out,cols=1):
    n=len(items)
    fig,axs=plt.subplots(n,2,squeeze=False,figsize=(13,5*n),gridspec_kw={'width_ratios':[1,1.6]})
    for i,(name,fsh,scn) in enumerate(items):
        a,b=axs[i]
        try:
            im,_=load(fsh); a.imshow(im)
        except Exception as ex: a.text(.5,.5,str(ex))
        a.axis('off'); a.set_title(name,fontsize=9,fontweight='bold')
        draw(b,scn,name)
    plt.tight_layout(); plt.savefig(out,dpi=80); plt.close()
