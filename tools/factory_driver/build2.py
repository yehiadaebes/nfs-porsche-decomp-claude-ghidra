from fd_build import *
O=OUT+'GameData/Track/'
U=unit
def trig(s,k): return [e for e in s.els if e['kind']=='trig' and e['f'][0]==k]
# ---------- M3: flip the vanilla (invisible, f0=0) end arrow to a visible one
s=cur(3)
ea=[e for e in s.els if e['kind']=='geom' and tagname(e)=='ARW1'][0]
F=trig(s,'1')[0]; sg=F['seg']; S0=trig(s,'2')[0]
d=np.array([sg[3]-sg[0],sg[5]-sg[2]]); n=np.array([-d[1],d[0]]); n/=np.linalg.norm(n)
sp=np.array([S0['seg'][0]-sg[0],S0['seg'][2]-sg[2]])
if n@sp>0: n=-n
ea['f'][0]='1'; set_arrow(ea,'ARW1','R',n)
s.save(O+M[3][0]+'.scn')
print('M3 end arrow at',ea['pos'],'dir',n)
# ---------- M14: full castle track
s=cur(14)
F=trig(s,'1')[0]
c=np.array([3.5,-215.0]); dirn=U([0.37,0.93]); perp=np.array([dirn[1],-dirn[0]])
a=c-perp*11; b=c+perp*11; y=41.5
F['seg']=[a[0],y,a[1],b[0],y,b[1]]; F['pos']=[c[0],y,c[1]]
for e in s.arrows():           # finish arrow 28 m before the line
    q=c-dirn*28; set_arrow(e,'ARW1','R',dirn,[q[0],y+4.5,q[1]]); e['pos'][1]=y+4.5
s.save(O+M[14][0]+'.scn')
# ---------- M16: block warehouse 1, new gate order
s=cur(16)
G={int(e['f'][7]):e for e in trig(s,'0')}
Sg=trig(s,'2')[0]; En=trig(s,'1')[0]
import copy
def gate(idx,src):
    e=copy.deepcopy(src); e['f'][7]=str(idx); return e
g7=G[7]
new=[gate(1,g7),gate(2,G[2]),gate(3,G[3]),gate(4,G[4]),gate(5,G[5]),gate(6,G[6]),gate(7,g7)]
En['f'][7]='8'
s.els=[e for e in s.els if not(e['kind']=='trig' and e['f'][0]=='0') and not(e['kind']=='geom' and e['f'][0]=='1' and e['name']!='af')]
s.els+=new
P=route(s); print('M16 route',P.round().tolist())
# arrows before each gate, y from the gate trigger
for k in range(1,len(P)):
    tin=U(P[k]-P[k-1]);
    kind,gl=(classify(turn_deg(P,k),45,135) if k<len(P)-1 else ('ARW1','R'))
    back=min(18,0.5*np.linalg.norm(P[k]-P[k-1])); pos=P[k]-tin*back
    gy=(new[k-1]['seg'][1] if k<=len(new) else En['seg'][1])
    e=mk_arrow([pos[0],gy+4.0,pos[1]],tin,kind,gl,60.0,name='n%d'%k); e['_t']=tin; s.els.append(e)
    print(' arrow',k,kind,gl,pos.round())
e=mk_arrow([-607,Sg['seg'][1]+4.0,-2540],U([0,-1]),'ARW1','R',60.0,name='n0'); e['_t']=U([0,-1]); s.els.append(e)
# blockers
def cones_on(a,b,ys,rows=((0,0),(1.4,1.2)),step=2.3,ext=2.5):
    a=np.array(a,float); b=np.array(b,float); d=U(b-a); nn=np.array([-d[1],d[0]])
    L=np.linalg.norm(b-a)+2*ext; out=[]
    for off,sh in rows:
        t=-ext+sh
        while t<=np.linalg.norm(b-a)+ext:
            p=a+d*t+nn*off; out.append(p); t+=step
    return out
cs=cones_on((-825,-2778),(-801,-2792),-2)+cones_on((-874,-2851),(-851,-2864),-2)
for p in cs:
    s.els.append(dict(kind='geom',ver='4',pos=[p[0],-2.0,p[1]],rot=[0.999937,0,0,0,0.999968,0,0,0,0.999968],f=['0','1162760003','0','0','-1','1','1','100'],name='Geometry Element'))
print('blocker cones',len(cs))
s.save(O+M[16][0]+'.scn')
