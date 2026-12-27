# Mends the panel of the first plan, before anything else reads it:
#   1. two bridges were right under the pads of the space bar switches, where breaking them would bend the solder joints: they move sideways
#   2. two wheels hung on two bridges that met their notched edge with 0.2 to 0.4 mm of board: the bridges now reach into the notches
#   3. the paddle hung on one of its corners: that bridge moves to its straight edge
#   4. the slot for the paddle cut the round head of the lever almost off (0.5 mm were left): the head grows
#   5. slits thinner than 0.6 mm next to the bridges, which no tool can mill, are board now
# usage: python3 mend_panel.py IN_FOLDER OUT_FOLDER   (geometry.json, panel.json, panel.dxf)
import sys, os, json, math, ezdxf, numpy as np
from shapely.geometry import Polygon, Point, LineString, box
from shapely.ops import unary_union
I,O=sys.argv[1:3]; G=json.load(open(I+'/geometry.json')); J=json.load(open(I+'/panel.json')); D=ezdxf.readfile(I+'/panel.dxf'); M=D.modelspace()
pts=lambda e:[(p[0],p[1]) for p in e.get_points()]; many=lambda g:list(getattr(g,'geoms',[g])); r3=lambda c:[[round(x,3),round(y,3)] for x,y in list(c)[:-1]]
piece=lambda n:Polygon(J['pieces'][n]['outline'])
def voids(): return [e for e in M.query('LWPOLYLINE[layer=="EDGE"]') if Polygon(pts(e)).area<9e4]
def recut(g,change):                                 # all openings that touch g become change(their union); slivers under 1 mm2 stay board
    near=[e for e in voids() if Polygon(pts(e)).distance(g)<.05]; new=change(unary_union([Polygon(pts(e)) for e in near]).buffer(.03,join_style=2).buffer(-.03,join_style=2))
    for e in near: M.delete_entity(e)
    n=0
    for p in many(new):
        if p.area>1:
            n+=1; M.add_lwpolyline(list(p.simplify(.004).exterior.coords)[:-1],close=True,dxfattribs=dict(layer='EDGE'))
            for h in p.interiors: assert Polygon(h).area<1,'a loose island'
    return len(near),n
def dots(old,new):                                   # the breaking holes in the drawing follow
    for (a,b),(c,d) in zip(old,new):
        e=next(e for e in M.query('CIRCLE[layer=="BITES"]') if math.hypot(e.dxf.center.x-a,e.dxf.center.y-b)<.01); e.dxf.center=(c,d)
def bridge(holes): return next(b for b in J['bridges'] if any(abs(h[0]-holes[0])+abs(h[1]-holes[1])<.02 for h in b['holes']))
def drawn(c): return min(M.query('LWPOLYLINE[layer=="BRIDGE"]'),key=lambda e:Polygon(pts(e)).distance(Point(c)))
# 1
for x0,x1 in {56.399:47.4,102.399:117.0}.items():
    q=bridge((x0,6.35)); old=q['holes']; q['holes']=[[round(x+x1-x0,3),y] for x,y in old]; dots(old,q['holes']); e=drawn((x0,6)); r=Polygon(pts(e)).bounds; e.set_points([(x+x1-x0,y) for x,y in pts(e)],format='xy')
    print('bridge moved',recut(box(*r),lambda u:u.union(box(r[0]-.05,5.0,r[2]+.05,6.6)).buffer(.03,join_style=2).buffer(-.03,join_style=2).difference(box(x1-1.2,0,x1+1.2,7))))
# 2
for n in('knobL1','knobR1'):
    c=piece(n).centroid
    for q in J['bridges']:
        if n not in q['between']: continue
        h=np.array(q['holes'][:3] if len(q['holes'])==3 or q['between'][0]==n else q['holes'][3:]); m=h[1]; t=(h[2]-h[0])/np.hypot(*(h[2]-h[0])); o=np.array([t[1],-t[0]]); o=o if o@(m-np.array([c.x,c.y]))>0 else -o
        rect=Polygon([m+t*1.2+o*.6,m-t*1.2+o*.6,m-t*1.2-o*1.7,m+t*1.2-o*1.7]); print(n,'bridge reaches in',recut(rect,lambda u:u.difference(rect)))
# 3
p=piece('paddle'); q=next(b for b in J['bridges'] if 'paddle' in b['between'] and min(h[0] for h in b['holes'])<79); old=q['holes']; e=drawn(old[1]); r=Polygon(pts(e)); gap=p.buffer(1.58)
top=max(y for x,y in p.exterior.coords); x1=87.0; q['holes']=[[x1+.85*k,round(top+.25,3)] for k in(-1,0,1)]; dots(old,q['holes']); rect=box(x1-1.2,top-.2,x1+1.2,top+2.2); e.set_points([(x,y) for x,y in rect.exterior.coords][:-1],format='xy')
print('paddle',recut(r.union(rect),lambda u:u.union(r.buffer(.3).intersection(gap).difference(p)).buffer(.03,join_style=2).buffer(-.03,join_style=2).difference(rect)))
# 4
R=7.2; a=G['pieces']['lever']; g=Polygon(a['outline']); head=Point(56.0,96.0); slot=LineString([(56-4.62,96),(56+4.62,96)]).buffer(.95,quad_segs=8)
new=max(many(g.union(slot).buffer(.01).buffer(-.01).union(head.buffer(R,quad_segs=24)).buffer(-1.5).buffer(1.5)),key=lambda x:x.area); body=new.union(g.union(slot).buffer(.01).buffer(-.01)).simplify(.004)
from layout import fit                               # the place of the lever on the panel, from the old outlines
_,m,t,_,_=fit(a['outline'],J['pieces']['lever']['outline']); put=lambda s:Polygon(np.array(s.exterior.coords)@m.T+t); b=put(body); sl=put(slot); assert b.is_valid and b.area>piece('lever').area
a['outline']=r3(body.exterior.coords); a['holes'].append(r3(slot.exterior.coords)); J['pieces']['lever']['outline']=r3(b.exterior.coords); J['pieces']['lever']['bbox']=[round(v,3) for v in b.bounds]
hx,hy=(lambda c:(c.x,c.y))(sl.centroid); zone=Point(hx,hy).buffer(R+2.6)
def grow(u): return u.union(zone.intersection(b.buffer(1.58))).buffer(.03,join_style=2).buffer(-.03,join_style=2).difference(b)
print('lever',recut(zone.intersection(b.buffer(1.5)),grow)); M.add_lwpolyline(r3(sl.exterior.coords),close=True,dxfattribs=dict(layer='EDGE'))
for e in M.query('LWPOLYLINE[layer=="PIECES"]'):
    if Polygon(pts(e)).distance(Point(hx,hy))<1.2: e.set_points(r3(b.exterior.coords),format='xy')
# 5
n=0; lost=0
for e in list(voids()):
    v=Polygon(pts(e)); w=v.buffer(-.3,join_style=2,mitre_limit=3).buffer(.3,join_style=2,mitre_limit=3).intersection(v); g=[p for p in many(w) if p.area>1]; a_=v.area-sum(p.area for p in g)
    if a_<.004: continue
    n+=1; lost+=a_; M.delete_entity(e)
    for p in g: M.add_lwpolyline(list(p.simplify(.003).exterior.coords)[:-1],close=True,dxfattribs=dict(layer='EDGE'))
print('thin slits filled in',n,'openings, together %.2f mm2'%lost)
json.dump(G,open(O+'/geometry.json','w'),ensure_ascii=False,indent=1); json.dump(J,open(O+'/panel.json','w'),ensure_ascii=False,indent=0); D.saveas(O+'/panel.dxf')
