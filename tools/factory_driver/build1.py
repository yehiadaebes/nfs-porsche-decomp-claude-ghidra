from fd_build import *
import shutil
O=OUT+'GameData/Track/'
def save(m,s): s.save(O+M[m][0]+'.scn')
# --- vanilla restores
for m in (4,5,9,10,12,17,18,20):
    shutil.copy(VAN+'Track/'+M[m][0]+'.scn',O+M[m][0]+'.scn')
# --- 6,7 unchanged (copy installed)
for m in (6,7):
    shutil.copy(CUR+M[m][0]+'.scn',O+M[m][0]+'.scn')
U=unit
# M1
s=cur(1); P=route(s); A=s.arrows()
tr=[U(P[1]-P[0]),U(P[2]-P[1]),U(P[3]-P[2]),U(P[4]-P[3]),U(P[5]-P[4]),U(P[6]-P[5])]
spec=[('ARW1','R'),('ARW1','R'),('ARW3','L'),('ARW2','L'),('ARW1','R'),('ARW1','R')]
for e,(k,g),t in zip(A,spec,tr): set_arrow(e,k,g,t); e['_t']=t
save(1,s)
# M2
s=cur(2); P=route(s)
s.els=[e for e in s.els if not(e['kind']=='geom' and e['f'][0]=='1')]
spec=[('ARW1','R'),('ARW3','R'),('ARW2','R'),('ARW2','R'),('ARW3','R'),('ARW2','R'),('ARW1','R')]
for k in range(1,len(P)):
    tin=U(P[k]-P[k-1]); back=min(14,0.5*np.linalg.norm(P[k]-P[k-1])); pos=P[k]-tin*back
    kd,gl=spec[k-1]
    if k==len(P)-1: pos=P[k]-tin*10
    e=mk_arrow([pos[0],4.0,pos[1]],tin,kd,gl,45.0,name='g%d'%k); e['_t']=tin; s.els.append(e)
save(2,s)
# M3 ending arrow
s=cur(3)
F=[e for e in s.els if e['kind']=='trig' and e['f'][0]=='1'][0]; S=[e for e in s.els if e['kind']=='trig' and e['f'][0]=='2'][0]
sg=F['seg']; d=np.array([sg[3]-sg[0],sg[5]-sg[2]]); n=np.array([-d[1],d[0]]); n/=np.linalg.norm(n)
sp=np.array([S['seg'][0]-sg[0],S['seg'][2]-sg[2]])
if n@sp>0: n=-n   # point away from start
mid=np.array([(sg[0]+sg[3])/2,(sg[2]+sg[5])/2])
for dist,nm in ((25,'end1'),):
    pos=mid-n*dist
    e=mk_arrow([pos[0],F['seg'][1]+4.5,pos[1]],n,'ARW1','R',58.0,name=nm); s.els.append(e)
save(3,s)
print('M3 arrow',pos,n)
# M8
s=cur(8); P=route(s); per_gate(s,P,back=14,straight=60,uturn=135,min_sep=12,scale=47.0); save(8,s)
# M11
s=cur(11); P=route(s); A=s.arrows()
spec=[('ARW1','R',(0,-1)),('ARW3','L',(0,-1)),('ARW1','R',(0,1)),('ARW1','R',(0,1))]
for e,(k,g,t) in zip(A,spec): set_arrow(e,k,g,U(t)); e['_t']=U(t)
# put u-turn arrow just before the far end
A[1]['pos'][2]=-45
save(11,s)
# M19
s=cur(19); P=route(s); per_gate(s,P,back=14,straight=40,uturn=135,min_sep=9,scale=50.0,keep_arw4=False); save(19,s)
# M22
s=cur(22); P=route(s); retarget_all(s,P,lookahead=45,straight=40,uturn=130); save(22,s)
# M24
s=cur(24); P=route(s); retarget_all(s,P,lookahead=45,straight=40,uturn=135); save(24,s)
# M27
s=cur(27); P=route(s); retarget_all(s,P,lookahead=45,straight=40,uturn=135); save(27,s)
# M30
s=cur(30); P=route(s); per_gate(s,P,back=12,straight=50,uturn=135,min_sep=10,scale=45.0,keep_arw4=False); save(30,s)
