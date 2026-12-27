"""RETRO typewriter: one source of truth for the geometry (mm).
Deck local axes: u = right, v = up the slope from the front edge, 0,0 = middle of the front edge.
World axes: x = right, y = back, z = up."""
import math, json
from shapely.geometry import Polygon, Point, LineString, box, MultiPolygon
from shapely.ops import unary_union
from shapely import affinity
T=1.6
W=150.0            # between the side plates
DECK_L=134.0
SLOPE=16.0
FRONT_Z=12.0
PITCH=12.6
ROWV=[46.0,34.0,22.0]      # Q row, A row, Z row
ROWX=[-4.2,0.0,4.2]
ROWS=["QWERTYUIOP","ASDFGHJKL<","ZXCVBNM.-_"]
KEY_D=10.4
SPACE_V=10.0; SPACE_W=74.0; SPACE_H=8.0; SPACE_SW=[-24.0,24.0]
FAN_C=(0.0,96.0); FAN_R0=9.0; FAN_R1=36.0; FAN_A=84.0
def keys():
    out=[]
    for r,row in enumerate(ROWS):
        for i,c in enumerate(row):
            out.append(dict(ch=c,row=r,i=i,u=-4.5*PITCH+ROWX[r]+i*PITCH,v=ROWV[r]))
    order=sorted(range(30),key=lambda k:(out[k]['u'],out[k]['row']))
    for s,k in enumerate(order): out[k]['slot']=s
    return out
def bez(p0,p1,p2,p3,n=40):
    r=[]
    for k in range(n+1):
        t=k/n; a=(1-t)**3; b=3*(1-t)**2*t; c=3*(1-t)*t*t; d=t**3
        r.append((a*p0[0]+b*p1[0]+c*p2[0]+d*p3[0], a*p0[1]+b*p1[1]+c*p2[1]+d*p3[1]))
    return r
def slot_angle(s): return math.radians(-FAN_A+2*FAN_A*s/29)
def fan_pt(s,r):
    a=slot_angle(s); return (FAN_C[0]+r*math.sin(a), FAN_C[1]-r*math.cos(a))
def routes():
    """key pad -> lane between the switches -> bar of the fan"""
    ks=keys(); out=[]
    for k in ks:
        x1=-4.5*PITCH+ROWX[0]+k['i']*PITCH
        u,v=k['u'],k['v']; top=ROWV[0]+7.0
        if k['row']==0: pts=[(u,v+2.25),(u,top)]; lane=u
        elif k['row']==1:
            lane=x1+5.3
            pts=[(u,v+2.25),(u,v+4.4),(lane,v+5.8),(lane,top)]
        else:
            lane=x1+7.3; mid=x1+10.5
            pts=[(u,v+2.25),(u,v+4.2),(mid,v+6.6),(mid,ROWV[1]+4.6),(lane,ROWV[1]+7.4),(lane,top)]
        e=fan_pt(k['slot'],FAN_R1); a=slot_angle(k['slot'])
        d=math.hypot(e[0]-lane,e[1]-top)
        h=0.42*d
        c1=(lane,top+h*0.9); c2=(e[0]+math.sin(a)*h, e[1]-math.cos(a)*h)
        curve=bez((lane,top),c1,c2,e)
        out.append(dict(ch=k['ch'],slot=k['slot'],row=k['row'],pts=pts+curve[1:]))
    return out
def bar_poly(s,w0=0.42,w1=1.9):
    a=slot_angle(s); n=(math.cos(a),math.sin(a))
    p0=fan_pt(s,FAN_R0); p1=fan_pt(s,FAN_R1)
    return Polygon([(p0[0]-n[0]*w0/2,p0[1]-n[1]*w0/2),(p1[0]-n[0]*w1/2,p1[1]-n[1]*w1/2),(p1[0]+n[0]*w1/2,p1[1]+n[1]*w1/2),(p0[0]+n[0]*w0/2,p0[1]+n[1]*w0/2)]).union(Point(p1).buffer(w1/2+0.15))
def deck_pt(u,v,h=0):
    s=math.radians(SLOPE)
    return (u, v*math.cos(s)-h*math.sin(s), FRONT_Z+v*math.sin(s)+h*math.cos(s))
PLATEN=(106.0,62.0); PLATEN_R=12.0       # y,z of the axis, distance axis->slat face
PAPER_TILT=12.0; PAPER_Y0=117.0; PAPER_Z0=46.5
def check():
    rs=routes(); lines=[LineString(r['pts']) for r in rs]
    m=9e9; w=None
    for i in range(30):
        for j in range(i+1,30):
            d=lines[i].distance(lines[j])
            if d<m: m=d; w=(rs[i]['ch'],rs[j]['ch'])
    print('closest centre lines',round(m,2),w)
    bars={r['slot']:bar_poly(r['slot']) for r in rs}
    b=min(bars[s].distance(bars[s+1]) for s in range(29)); print('closest bars',round(b,2))
    ks=keys(); m=9e9
    for r,l in zip(rs,lines):
        for k in ks:
            if k['ch']==r['ch']: continue
            d=l.distance(box(k['u']-4.25,k['v']-3.25,k['u']+4.25,k['v']+3.25)); 
            if d<m: m=d; w=(r['ch'],k['ch'])
    print('line to other switch pads',round(m,2),w)
if __name__=='__main__': check()
