"""Numbers for the design AI: outlines, places, bridges."""
from tabs import *; import json,ezdxf
r2=lambda p:[[round(x,3),round(y,3)] for x,y in list(p.coords)[:-1]]
def poly(p): p=p.simplify(.01); return dict(outline=r2(p.exterior),holes=[r2(h) for h in p.interiors])
sl={'sideL':1,'sideR':1}
J=dict(unit='mm',thickness=T,machine=dict(inner_width=2*IN,slope_deg=SLOPE,paper_tilt_deg=PAPER_TILT,platen_axis_yz=PLATEN),
 note='outline: 2D shape of a piece. origin/x_axis/y_axis: where local (0,0), local x and local y are in the machine (x right, y back, z up). The board fills z0..z0+1.6 along x_axis cross y_axis.',
 pieces={n:dict(**poly(p['poly']),origin=[round(float(v),4) for v in p['o']],x_axis=[round(float(v),6) for v in p['a']],y_axis=[round(float(v),6) for v in p['b']],z0=p['z0']) for n,p in PIECES.items()},
 side_slots=[dict(y=round(y,3),z=round(z,3),angle_deg=round(math.degrees(a),2),tab_width=w,slot_length=round(w+1.3,2),slot_width=SLOT,for_piece=n) for y,z,a,w,n in SLOTS],
 deck=dict(note='u right, v up the slope, 0,0 = middle of the front edge line',keys=[dict(key=k['ch'].replace('<','BACK'),u=round(k['u'],3),v=k['v'],bar=k['slot']+1) for k in keys()],space_switches=[[s,SPACE_V] for s in SPACE_SW],
   key_lines=[dict(key=r['ch'].replace('<','BACK'),bar=r['slot']+1,width=.55,path=[[round(x,3),round(y,3)] for x,y in r['pts']]) for r in routes()],
   bars=[dict(bar=s+1,tip=[round(c,3) for c in fan_pt(s,FAN_R0)],root=[round(c,3) for c in fan_pt(s,FAN_R1)],width_tip=.42,width_root=1.9) for s in range(30)],
   parts=[dict(name=n,u=u,v=v,du=a,dv=b,height=h) for n,u,v,a,b,h in BODY if not n.startswith('sw')],speaker=dict(u=-57,v=111,d=28,side='bottom')),
 left_side=dict(switch_yz=LEVER_SW,bolt_yz=[PLATEN,LEVER_B2],lever_inner_face_from_side=10.0))
json.dump(J,open('out/spec/data/geometry.json','w'),ensure_ascii=False,indent=1)
solid=unary_union([q.buffer(.004) for q in N.values()]+[t[5].buffer(.02) for t in TAB]).buffer(-.004)
assert solid.geom_type=='Polygon',solid.geom_type
doc=ezdxf.new(units=4); ms=doc.modelspace()
for l,c in(('EDGE',7),('PIECES',3),('BRIDGE',1),('BITES',5),('SLOTS',6)): doc.layers.add(l,color=c)
loops=0
sidep=[translate(Polygon(h),0,0) for n in('sideL','sideR') for h in P_[n].interiors]
for ring in [solid.exterior]+list(solid.interiors):
    c=Polygon(ring).centroid; isslot=any(abs(c.x-h.centroid.x)<.05 and abs(c.y-h.centroid.y)<.05 for h in sidep)
    ms.add_lwpolyline([(x,y) for x,y in ring.simplify(.008).coords][:-1],close=True,dxfattribs=dict(layer='SLOTS' if isslot else 'EDGE')); loops+=not isslot
for n,q in P_.items(): ms.add_lwpolyline([(x,y) for x,y in q.simplify(.01).exterior.coords][:-1],close=True,dxfattribs=dict(layer='PIECES'))
nb=0; T2=[]
for a,b_,d,p,q,br in TAB:
    ms.add_lwpolyline([(x,y) for x,y in br.exterior.coords][:-1],close=True,dxfattribs=dict(layer='BRIDGE')); v=np.array([q.x-p.x,q.y-p.y]); v/=np.hypot(*v); w=np.array([-v[1],v[0]])
    holes=[]
    for e,nm in((p,a),(q,b_)):
        if nm.startswith('frame'): continue
        s=1 if e is p else -1
        for k in(-1,0,1): h=np.array([e.x,e.y])+v*s*.25+w*.85*k; ms.add_circle(h,.25,dxfattribs=dict(layer='BITES')); holes.append([round(float(z),3) for z in h]); nb+=1
    T2.append(dict(between=[a,b_],holes=holes))
doc.saveas('out/spec/data/panel.dxf')
pj=dict(unit='mm',size=[W_,round(H_,2)],note='the 0.5 mm holes sit on the edge of the piece, 0.85 mm apart',pieces={},bridges=T2)
for n,q in P_.items(): b=q.bounds; pj['pieces'][n]=dict(bbox=[round(v,3) for v in b],outline=r2(q.simplify(.01).exterior))
json.dump(pj,open('out/spec/data/panel.json','w'),ensure_ascii=False,indent=0)
print('edge loops',loops,'bridges',len(TAB),'bite holes',nb,'panel',W_,round(H_,1))
