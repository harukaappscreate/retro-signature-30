"""Break-away bridges between the pieces. Bridges are 2.4 mm wide; the frame is what is left of the panel."""
from nest import *
from shapely.strtree import STRtree
P_=dict(PL); BIG={'deck','paper','sideL','sideR','back'}
rect=box(0,0,W_,H_); free=rect.difference(unary_union([q.buffer(GAPR,join_style=1) for q in P_.values()]))
fr=free.buffer(-1.4).buffer(1.4); fr=[f for f in(fr.geoms if fr.geom_type=='MultiPolygon' else [fr]) if f.area>25]
N=dict(P_); 
for i,f in enumerate(sorted(fr,key=lambda f:-f.area)): N[f'frame{i}']=f
# places where a bridge must not leave a stub: the plug-in tabs of the boards and the slots
def keep(n):
    if n.startswith(('key','space','knob','spool','lever','paddle','frame','side')): return None
    q=P_[n]; b=q.bounds; return unary_union([box(b[0]-1,b[1]-9,b[0]+3.6,b[3]+9),box(b[2]-3.6,b[1]-9,b[2]+1,b[3]+9)])
KP={n:keep(n) for n in N}
cand=[]
names=list(N)
for i,a in enumerate(names):
    for b in names[:i]:
        Aa,Bb=N[a],N[b]
        if Aa.distance(Bb)>3.0: continue
        step=1.0 if min(Aa.area,Bb.area)<200 else 2.0; pts=[]
        for L_,k in [(l,k) for l in([Aa.exterior]+[r for r in Aa.interiors if r.length>60]) for k in range(int(l.length/step))]:
            p=L_.interpolate(k*step); d=Bb.distance(p)
            if d>3.0: continue
            q=Bb.boundary.interpolate(Bb.boundary.project(p)); 
            if any(z is not None and (z.contains(p) or z.contains(q)) for z in(KP[a],KP[b])): continue
            c=LineString([p,q]); br=c.buffer(1.2,cap_style=2)
            if br.length<1: continue
            if any(o not in(a,b) and N[o].intersects(br) for o in names if N[o].distance(p)<3.5): continue
            pts.append((round(d,2),p,q,br))
        for t in pts: cand.append((a,b)+t)
deg={n:0 for n in N}; comp={n:n for n in N}
def root(n):
    while comp[n]!=n: n=comp[n]
    return n
TAB=[]; far=lambda p,n,m: all(t[3].distance(p)>m for t in TAB if n in t[:2])
def take(t): TAB.append(t); a,b=t[:2]; deg[a]+=1; deg[b]+=1; comp[root(a)]=root(b)
cand.sort(key=lambda t:t[2])
for t in cand:                                   # 1: one connected panel
    if root(t[0])!=root(t[1]): take(t)
for n in P_:                                     # 2: enough bridges for each piece
    want=5 if n in('deck','paper','sideL','sideR') else 4 if n=='back' else 3 if n.startswith(('slat','apron','ruler')) else 2
    for m in(45,30,16,8):
        for t in cand:
            if deg[n]>=want: break
            if n in t[:2] and far(t[3],n,m if n not in('space',) else 12): take(t)
if __name__=='__main__':
    print('scrap parts',[ (n,round(N[n].area)) for n in N if n.startswith('frame')][:12]); print('bridges',len(TAB),'separate groups',len({root(n) for n in N}),'fewest',min((deg[n],n) for n in P_))
    from collections import defaultdict
    g_=defaultdict(list); [g_[root(n)].append(n) for n in N]; print([v[:6] for v in g_.values() if len(v)<20])
    print('lever',sorted((round(N['lever'].distance(N[o]),2),o) for o in N if o!='lever')[:4], sum('lever' in t[:2] for t in cand))
