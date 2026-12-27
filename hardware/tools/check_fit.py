# Puts the 57 pieces, all parts and the bolts together as in the finished machine and looks for things that touch
import math, itertools, numpy as np, trimesh, design as d, place, layout as Y
from shapely.geometry import Point, box
from shapely.ops import unary_union
T=1.6; G=Y.G
def frame(p): a=np.array(p['x_axis'],float); b=np.array(p['y_axis'],float); M=np.eye(4); M[:3,0]=a; M[:3,1]=b; M[:3,2]=np.cross(a,b); M[:3,3]=p['origin']; return M
def ext(g,h,z,M):
    m=trimesh.util.concatenate([trimesh.creation.extrude_polygon(q,h) for q in (g.geoms if hasattr(g,'geoms') else [g])]); m.apply_translation((0,0,z)); m.apply_transform(M); return m
S={n:ext(Y.shape(n),T,G['pieces'][n]['z0'],frame(G['pieces'][n])) for n in G['pieces']}
DM=frame(G['pieces']['deck'])
HI=dict(R=.5,RN=.45,C=.95,U=1.3,Q=1.2,D=1.1,DP=1.1,F=1.1,IC=1.3,S3=3.2,FPC=2.1,USB=3.31,TACT=2.0,SW=3.5,RV=6.8)
def uvp(g): from shapely.affinity import affine_transform; return affine_transform(g,[1,0,0,-1,-82.2,420.31])
for p in d.PARTS:
    k=p['kind']
    if k not in HI or p['ref']=='SW33': continue
    c=uvp(p['court'])
    if k=='SW': x,y=uvp(Point(*p['pos'])).coords[0]; c=box(x-3.1,y-3.1,x+3.1,y+3.1); S['stem '+p['ref']]=ext(Point(x,y).buffer(1.6),5.95,3.52,DM)
    if k=='RV': x,y=uvp(Point(*p['pos'])).coords[0]; x,y=x+2.5,y-7; c=box(x-4.85,y-6,x+4.85,y+6); S['shaft '+p['ref']]=ext(Point(x,y).buffer(2.98),8.2,6.8,DM); [S.__setitem__(f'leg {p["ref"]}{i}',ext(Point(x+q,y+r).buffer(.5),2.0,-T-2.0,DM)) for i,(q,r) in enumerate(((-2.5,7),(0,7),(2.5,7),(-4.4,0),(4.4,0)))]
    if k=='USB': c=box(62-4.47,133.99-7.0,62+4.47,134.55)
    if k=='FPC': c=box(-14.25,115.3,14.25,120.7)
    S[p['ref']]=ext(c,HI[k]-.03,.03,DM)
S['speaker']=ext(Point(-57,111).buffer(14,32),5.2,-T-.2-5.2,DM); S['ears']=ext(unary_union([Point(-57+s*11.31,111-s*11.31).buffer(2.8) for s in(-1,1)]).difference(Point(-57,111).buffer(14.0)),1.5,-T-.2-1.5,DM)
PM=frame(G['pieces']['paper']); S['LCD']=ext(box(-25,23.45,25,92.65),3.39,-T-3.41,PM); S['LCD tail']=ext(box(-19.5,13.7,19.5,18.4),1.4,-T-1.45,PM)
SM=frame(G['pieces']['sideL']); y,z=G['left_side']['switch_yz']; S['lever switch']=ext(box(y-3.1,z-3.1,y+3.1,z+3.1),3.5,-T-3.52,SM); S['lever stem']=ext(Point(y,z).buffer(1.6),5.9,-T-9.45,SM)
IN=73.2; OUT=IN+T; LX=OUT+10; (py,pz),(by,bz)=G['left_side']['bolt_yz']; KL=-(LX+T+2.6+3*T); KR=OUT+2+3*T
def cyl(x0,x1,r,y,z,s=32): m=trimesh.creation.cylinder(r,abs(x1-x0),sections=s); m.apply_transform(trimesh.transformations.rotation_matrix(math.pi/2,(0,1,0))); m.apply_translation(((x0+x1)/2,y,z)); return m
B={'L head':cyl(-IN+.02,-IN+1.67,2.85,py,pz),'L':cyl(-IN,-IN-25,1.45,py,pz),'L nut':cyl(KL-.02,KL-4,3.2,py,pz,6),'L2 head':cyl(-LX-T-.02,-LX-T-1.67,2.85,by,bz),'L2':cyl(-LX-T,-LX-T+16,1.45,by,bz),'L2 nut':cyl(-IN+.02,-IN+2.42,3.2,by,bz,6),'R head':cyl(IN-.02,IN-1.67,2.85,py,pz),'R':cyl(IN,IN+14,1.45,py,pz),'R nut':cyl(KR+.02,KR+4,3.2,py,pz,6)}
for k,v in B.items(): S['bolt '+k]=v
bad=0; N=list(S); near=[]
for a,b in itertools.combinations(N,2):
    A,C=S[a],S[b]
    if (A.bounds[0]>C.bounds[1]).any() or (C.bounds[0]>A.bounds[1]).any() or a.startswith('bolt') and b.startswith('bolt') or {a,b}=={'speaker','ears'}: continue
    v=trimesh.boolean.intersection([A,C],engine='manifold').volume
    if v>.02: bad+=1; print('HIT',a,'|',b,round(v,2),'mm3')
print('solids',len(S),'pairs that touch',bad)
al=trimesh.util.concatenate([S[n] for n in G['pieces']]); print('size of the machine',(al.bounds[1]-al.bounds[0]).round(1).tolist(),'mm; bare boards',round(sum(S[n].volume for n in G['pieces'])*1.85e-3),'g')
if bad: raise SystemExit(1)
