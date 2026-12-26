import math,struct,re
import numpy as np
TAG={'ARW1':827806273,'ARW2':844583489,'ARW3':861360705,'ARW4':878137921,'CONE':1162760003,'ENDW':1464094277,'FNSH':1213419078}
ITAG={v:k for k,v in TAG.items()}
class Scn:
    """list of raw element blocks (text) with parsed view"""
    def __init__(s,path=None):
        s.els=[]
        if path: s.load(path)
    def load(s,path):
        t=open(path,'rb').read().decode('latin-1').replace('\r','')
        L=t.split('\n'); i=0; s.els=[]
        while i<len(L):
            l=L[i].strip()
            if l.startswith('GEOM_ELEMENT'):
                e=dict(kind='geom',ver=l.split()[1],pos=[float(x) for x in L[i+1].split()],rot=[float(x) for x in L[i+2].split()],f=L[i+3].split(),name=L[i+4]); i+=5
                s.els.append(e)
            elif l.startswith('TRIGGER_ELEMENT'):
                e=dict(kind='trig',ver=l.split()[1],pos=[float(x) for x in L[i+1].split()],rot=[float(x) for x in L[i+2].split()],f=L[i+3].split(),seg=[float(x) for x in L[i+4].split()],g=L[i+5].split(),name=L[i+6]); i+=7
                s.els.append(e)
            else: i+=1
    def dump(s):
        o=[]
        for e in s.els:
            if e['kind']=='geom':
                o+= ['GEOM_ELEMENT '+e['ver'], '%f %f %f'%tuple(e['pos']), '%f %f %f\t%f %f %f\t%f %f %f'%tuple(e['rot']), ' '.join(e['f']), e['name']]
            else:
                o+= ['TRIGGER_ELEMENT '+e['ver'], '%f %f %f'%tuple(e['pos']), '%f %f %f\t%f %f %f\t%f %f %f'%tuple(e['rot']), ' '.join(e['f']), '%f %f %f\t%f %f %f'%tuple(e['seg']), ' '.join(e['g'][:4])+'\t'+' '.join(e['g'][4:]), e['name']]
                o.append('')
        return ('\r\n'.join(o)+'\r\n').encode('latin-1')
    def save(s,path): open(path,'wb').write(s.dump())
    def arrows(s): return [e for e in s.els if e['kind']=='geom' and e['f'][0]=='1']
    def cones(s): return [e for e in s.els if e['kind']=='geom' and e['f'][0]=='0']
    def wps(s): return [e for e in s.els if e['kind']=='trig' and e['f'][0]=='0' ]
def tagname(e): return ITAG.get(int(e['f'][1]),'?')
def arrow_rot(travel_xz, glyph):
    """rotation (9 floats, rows) so a sign of chirality `glyph` ('R' or 'L') is seen by a driver moving along travel_xz.
    model +z normal = row2. Right glyph is visible from +normal side -> row2 = -travel. Left glyph (back face) -> row2 = +travel."""
    t=np.array(travel_xz,float); t/=np.linalg.norm(t)
    n=-t if glyph=='R' else t
    r2=np.array([n[0],0,n[1]]); r1=np.array([0,1,0.]); r0=np.cross(r1,r2)
    return list(r0)+list(r1)+list(r2)
def mk_arrow(pos,travel_xz,kind,glyph='R',scale=60.0,name='a',ver='5',flag='0'):
    # kind ARW1 straight, ARW2 90deg, ARW3 180deg(u-turn), ARW4 360
    return dict(kind='geom',ver=ver,pos=list(pos),rot=arrow_rot(travel_xz,'R' if kind=='ARW1' else glyph),
        f=['1',str(TAG[kind]),'0','0','-1',flag,'1','%f'%scale,'%f'%scale,'%f'%scale],name=name)

def route(scn):
    """start, gates sorted by idx, finish -> list of (x,z) points + list of kinds"""
    S=[e for e in scn.els if e['kind']=='trig' and e['f'][0]=='2']
    G=[e for e in scn.els if e['kind']=='trig' and e['f'][0]=='0']
    F=[e for e in scn.els if e['kind']=='trig' and e['f'][0]=='1']
    mid=lambda e:np.array([(e['seg'][0]+e['seg'][3])/2,(e['seg'][2]+e['seg'][5])/2])
    G=sorted(G,key=lambda e:int(e['f'][7]))
    pts=[mid(S[0])]+[mid(g) for g in G]+[mid(F[0])]
    return np.array(pts)
def seg_info(P,q):
    """nearest point on polyline P to q -> (segment idx, t along seg, dist)"""
    best=None
    for i in range(len(P)-1):
        a,b=P[i],P[i+1]; d=b-a; L=d@d
        if L<1e-9: continue
        t=max(0,min(1,((q-a)@d)/L)); c=a+t*d; dist=np.linalg.norm(q-c)
        if best is None or dist<best[2]: best=(i,t,dist)
    return best
def turn_deg(P,i):
    """signed turn at vertex i (ccw/left positive) between seg i-1 and i"""
    a=P[i]-P[i-1]; b=P[i+1]-P[i]
    if np.linalg.norm(a)<1e-6 or np.linalg.norm(b)<1e-6: return 0.0
    return math.degrees(math.atan2(a[0]*b[1]-a[1]*b[0], a@b))
def classify(turn,straight=35,uturn=135):
    a=abs(turn)
    if a<straight: return 'ARW1','R'
    return ('ARW3' if a>=uturn else 'ARW2'),('L' if turn>0 else 'R')
def set_arrow(e,kind,glyph,travel,pos=None):
    e['f'][1]=str(TAG[kind])
    e['rot']=arrow_rot(travel,'R' if kind=='ARW1' else glyph)
    if pos is not None: e['pos']=list(pos)
