from fd_build import *
import sys
for m in map(int,sys.argv[1:]):
    s=cur(m); P=route(s)
    print('M',m,M[m][0],'route',[tuple(map(int,p)) for p in P])
    for k,e in enumerate(s.arrows()):
        print('  A%d %s pos(%.0f,%.0f,%.0f) n(%.2f,%.2f)'%(k,tagname(e),e['pos'][0],e['pos'][1],e['pos'][2],e['rot'][6],e['rot'][8]),e['f'][4:7],e['f'][7])
    print('  cones',len(s.cones()),'others',[ (tagname(e) if e['kind']=='geom' else 'T'+e['f'][0]) for e in s.els if (e['kind']=='trig' and e['f'][0]!='0') or (e['kind']=='geom' and e['f'][0]!='0' and e['f'][0]!='1')])
