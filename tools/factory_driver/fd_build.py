import os; RE=os.environ.get('NFS_RE',r'C:\re').rstrip('\\/')+'/'  # project folder; set NFS_RE to use another
import sys,os,shutil,glob; sys.path.insert(0,'.')
from fdlib import *
VAN=RE+'backup_vanilla/FactoryDriver/'
CUR=RE+'NFSPU/GameData/Track/'
OUT=RE+'fd_mod3/'
for d in ('GameData/Track','FEData/Factory','FEData/Data','SaveData'): os.makedirs(OUT+d,exist_ok=True)
M={1:('skidpad_st1','0M01'),2:('skidpad_st11','1M01'),3:('canyon_st12','1M02'),4:('skidpad_st13','1M03'),5:('autobahn_st14','1M04'),6:('coastal_st16','1M06'),7:('farmland_st15','1M05'),8:('skidpad_st17','1M07'),9:('industrial_st18','1M08'),10:('canyon_st19','1M09'),11:('skidpad_st110','1M10'),12:('canyon_st111','1M11'),14:('castle_st21','2M01'),16:('industrial_st23','2M03'),17:('skidpad_st24','2M04'),18:('foothills_st25','2M05'),19:('skidpad_st26','2M06'),20:('foothills_st27','2M07'),22:('skidpad_st29','2M09'),24:('skidpad_st31','3M01'),27:('skidpad_st34','3M04'),30:('skidpad_st37','3M07')}
def cur(m): return Scn(CUR+M[m][0]+'.scn')
def van(m): return Scn(VAN+'Track/'+M[m][0]+'.scn')
def unit(v): v=np.array(v,float); return v/np.linalg.norm(v)
def retarget_all(scn,P,lookahead=45,straight=35,uturn=135,only=None):
    for k,e in enumerate(scn.arrows()):
        if tagname(e)=='ARW4': continue
        if only is not None and k not in only: continue
        q=np.array([e['pos'][0],e['pos'][2]])
        i,t,d=seg_info(P,q)
        trav=unit(P[i+1]-P[i])
        j=i+1
        kind,gl='ARW1','R'
        if j<len(P)-1 and np.linalg.norm(P[j]-q)<=lookahead:
            kind,gl=classify(turn_deg(P,j),straight,uturn)
        set_arrow(e,kind,gl,trav); e['_t']=trav
def put(scn,idx,kind,glyph,trav=None,pos=None,P=None):
    e=scn.arrows()[idx]
    if trav is None:
        q=np.array([e['pos'][0],e['pos'][2]]); i,t,d=seg_info(P,q); trav=unit(P[i+1]-P[i])
    set_arrow(e,kind,glyph,trav,pos); e['_t']=np.array(trav,float)

def per_gate(scn,P,back=14,straight=50,uturn=135,y=4.0,scale=45.0,min_sep=9,skip=(),keep_arw4=True,name='g'):
    """replace all (non ARW4) arrows by one arrow before each gate (+ finish)"""
    keep=[e for e in scn.arrows() if tagname(e)=='ARW4'] if keep_arw4 else []
    scn.els=[e for e in scn.els if not (e['kind']=='geom' and e['f'][0]=='1' and e not in keep)]
    placed=[]
    for k in range(1,len(P)):
        if k in skip: continue
        tin=unit(P[k]-P[k-1])
        if k<len(P)-1: kind,gl=classify(turn_deg(P,k),straight,uturn)
        else: kind,gl='ARW1','R'
        back_k=min(back,0.5*np.linalg.norm(P[k]-P[k-1]))
        pos=P[k]-tin*back_k
        if any(np.linalg.norm(pos-q)<min_sep for q in placed): continue
        placed.append(pos)
        e=mk_arrow([pos[0],y,pos[1]],tin,kind,gl,scale,name='%s%d'%(name,k))
        e['_t']=tin; scn.els.append(e)
