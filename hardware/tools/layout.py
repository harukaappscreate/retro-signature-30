# The numbers of the shapes: where every one of the 57 pieces lies on the panel. All from ../data (made by ../data/shape/*.py)
# local (a piece's own mm, y up) -> panel (x right, y down, as in KiCad)
import json, math, os
import numpy as np
from shapely.geometry import Polygon, Point, LineString, box
from shapely.ops import unary_union
HERE=os.path.dirname(os.path.abspath(__file__)); DATA=os.path.join(HERE,'..','data')
G=json.load(open(DATA+'/geometry.json')); P=json.load(open(DATA+'/panel.json')); W,H=P['size']
def fit(a,b):                        # turn by 0/90/180/270, maybe mirrored, then move; the outlines may start at different corners
    best=None; a=Polygon(a); b=Polygon(b)
    for mir in(0,1):
        for r in range(4):
            c,s=[(1,0),(0,1),(-1,0),(0,-1)][r]; m=np.array([[c,-s],[s,c]])@np.diag([-1 if mir else 1,1]); q=np.array(a.exterior.coords)@m.T
            t=np.array(b.bounds[:2])-q.min(0); d=Polygon(q+t).symmetric_difference(b).area
            if best is None or d<best[0]-1e-3: best=(d,m,t,mir,r*90)
    return best
FIT={}
KEYROT=(np.array([[0,-1],[1,0]]),90)       # the key tops lie turned a quarter (a circle does not show it); they are glued on as one group
for n in P['pieces']:
    d,m,t,mir,rot=fit(G['pieces'][n]['outline'],P['pieces'][n]['outline']); 
    if n.startswith('key'): m,rot=KEYROT; b=P['pieces'][n]['bbox']; t=np.array([(b[0]+b[2])/2,(b[1]+b[3])/2]); mir=0
    FIT[n]=dict(m=m,t=t,mir=mir,rot=rot,err=d)
def at(n,x,y): f=FIT[n]; q=f['m']@np.array([x,y],float)+f['t']; return float(q[0]),float(H-q[1])
def put(n,g):                        # a shapely shape from a piece's own mm to the panel
    from shapely.ops import transform
    f=FIT[n]; m,t=f['m'],f['t']; return transform(lambda x,y:(m[0,0]*np.asarray(x)+m[0,1]*np.asarray(y)+t[0],H-(m[1,0]*np.asarray(x)+m[1,1]*np.asarray(y)+t[1])),g)
def shape(n): g=G['pieces'][n]; return Polygon(g['outline'],g['holes'])
if __name__=='__main__':
    for n,f in FIT.items():
        if f['err']>.02 or not n.startswith(('key','slat')): print(n,'err %.4f'%f['err'],'mirror',f['mir'],'rot',f['rot'],np.round(f['t'],3))
    print('deck 0,0 ->',at('deck',0,0)); print('W H',W,H)
