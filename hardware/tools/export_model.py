# The numbers for the 3D machine on the browser page: the shapes, where each piece lies on the panel, the parts, the gold lines
import json, math, sys, numpy as np
import layout as Y, design as d, fixed as fx, place
from shapely.geometry import Polygon, Point, LineString, box
from shapely.ops import unary_union
src=open('make_pcb.py').read(); exec(src[src.index('def dxf'):src.index('D_=dxf')]); D_=dxf('../data/panel.dxf')
r=lambda c,k=2:[round(float(v),k) for p in c for v in p]
def shape(g,e=.02): g=g.simplify(e); return dict(e=r(list(g.exterior.coords)[:-1]),h=[r(list(h.coords)[:-1]) for h in g.interiors])
P={}
for n,p in Y.G['pieces'].items():
    f=Y.FIT[n]; P[n]=dict(**shape(Y.shape(n)),o=p['origin'],a=p['x_axis'],b=p['y_axis'],z=p['z0'],m=[int(v) for v in f['m'].flatten()],t=[round(float(v),3) for v in f['t']],mir=int(f['mir']))
outer=box(0,0,Y.W,Y.H); cuts=[Polygon([(x,y) for x,y in e['p']]) for e in D_ if e.get('l')=='EDGE' and e['t']=='LWPOLYLINE' and Polygon(e['p']).area<9e4]
flip=lambda g:__import__('shapely').affinity.affine_transform(g,[1,0,0,-1,0,Y.H])
pieces=unary_union([flip(Y.put(n,Polygon(Y.shape(n).exterior))).buffer(.01) for n in Y.FIT]); scrap=outer.difference(unary_union(cuts)).difference(pieces).buffer(-.02).buffer(.02); scrap=[shape(g,.04) for g in scrap.geoms if g.area>.3]
# parts on the deck: kind, centre u v, size, height, turn
HI=dict(R=.5,RN=.45,C=.95,U=1.3,Q=1.2,D=1.1,DP=1.1,F=.9,IC=1.1,TACT=2.0); parts=[]; pads=[]
for p in d.PARTS:
    if p['ref'] in('SW33','J2','J3','LS1') or p['kind']=='TP': continue
    u,v=place.uv(*p['pos']); k=p['kind']
    if k in HI:
        f=place.pcbnew.FootprintLoad(place.LIBP,p['fp'].split(':')[1]); fab=[(place.T(q.GetStart().x),place.T(q.GetStart().y)) for q in f.GraphicalItems() if q.GetLayer()==place.pcbnew.F_Fab and q.GetClass()=='MGRAPHIC'] or [(place.T(q.GetStart0().x),place.T(q.GetStart0().y)) for q in f.GraphicalItems() if q.GetLayer()==place.pcbnew.F_Fab and hasattr(q,'GetStart0')]
        w=max(a for a,_ in fab)-min(a for a,_ in fab); h=max(a for _,a in fab)-min(a for _,a in fab); a=round(p['rot'],2); parts.append([k,round(u,3),round(v,3),round(w,2),round(h,2),HI[k],a])
    for a in p['pads']:
        if a['t']=='smd' and a['mask']&1 and a['n'] and p['kind'] not in('S3',): x,y=place.uv(a['x'],a['y']); pads.append([round(x,2),round(y,2),round(a['w'],2),round(a['h'],2),round(a['a'],1)])
lines=[]
for s,k in enumerate(d.ORDER):
    L=LineString(fx.LINES[k]).buffer(.275,cap_style=2); a=d.ang(s); bar=Polygon([(q[0]+e*math.cos(a)*w/2,q[1]+e*math.sin(a)*w/2) for q,w,e in((fx.fan(s,9),.42,-1),(fx.fan(s,36),1.9,-1),(fx.fan(s,36),1.9,1),(fx.fan(s,9),.42,1))]).union(Point(fx.fan(s,36)).buffer(1.25)); lines.append(dict(k={'BACK':'<'}.get(k,k),**shape(L.union(bar),.03)))
J=dict(T=1.6,panel=[Y.W,Y.H],pieces=P,scrap=scrap,keys=[dict(c={'BACK':'<'}.get(k['key'],k['key']),u=k['u'],v=k['v']) for k in Y.G['deck']['keys']],space=Y.G['deck']['space_switches'],parts=parts,pads=pads,lines=lines,slots=[[s['y'],s['z'],s['angle_deg'],s['tab_width'],s['for_piece']] for s in Y.G['side_slots']],
 s3=[44.0,111.0],usb=[62.0,130.32],fpc=[0,118.0],pots=[[-61.8,84.5],[61.8,84.5]],speaker=[-57,111],lever=Y.G['left_side']['switch_yz'],bolts=Y.G['left_side']['bolt_yz'])
json.dump(J,open(sys.argv[1],'w'),separators=(',',':')); print(len(json.dumps(J,separators=(',',':')))//1024,'KB',len(parts),'parts',len(pads),'pads',len(scrap),'scrap')
