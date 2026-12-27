"""Every board piece: 2D outline (mm) + where it sits in space. Used by the picture, the collision check and the panel."""
import math, numpy as np
from shapely.geometry import Polygon, Point, LineString, box
from shapely.ops import unary_union
from shapely import affinity
from geom import *
T=1.6; IN=73.2; GAP=0.1; OUT=IN+T; TAB=0.8          # inner face of the sides, play, tab sticks out 0.8
SLOT=1.9
S16,C16=math.sin(math.radians(SLOPE)),math.cos(math.radians(SLOPE))
S12,C12=math.sin(math.radians(PAPER_TILT)),math.cos(math.radians(PAPER_TILT))
X=(1,0,0); Z=(0,0,1)
def tabs(poly,places):
    """places: (centre along the edge, width)"""
    b=[poly]
    for c,w in places: b+= [box(-OUT-TAB,c-w/2,-IN+1,c+w/2),box(IN-1,c-w/2,OUT+TAB,c+w/2)]
    return unary_union(b)
L=IN-GAP
PIECES={}   # name -> dict(poly,o,a,b,z0) ; local n = a x b ; slab z0..z0+T
SLOTS=[]    # (y,z,angle,width,name)
def piece(name,poly,o,a,b,z0,**k): PIECES[name]=dict(poly=poly,o=o,a=a,b=b,z0=z0,**k)
def slot(name,o,b,z0,c,w):
    b=np.array(b,float); n=np.cross(X,b); m=np.array(o,float)+b*c+n*(z0+T/2); SLOTS.append((m[1],m[2],math.atan2(b[2],b[1]),w,name))
# --- deck
GR=[Point(-57+3.1*i+(1.55 if j%2 else 0),111+2.7*j).buffer(.75,8) for i in range(-3,4) for j in range(-3,4) if math.hypot(3.1*i+(1.55 if j%2 else 0),2.7*j)<9.6]
DT=[(30,10),(88,12),(127,8)]
D=dict(o=(0,0,FRONT_Z),a=X,b=(0,C16,S16),z0=-T)
piece('deck',tabs(box(-L,5.4,L,DECK_L),DT).difference(unary_union(GR)),**D)
for c,w in DT: slot('deck',D['o'],D['b'],-T,c,w)
# --- apron, ruler, back
A=dict(o=(0,3.0,1.6),a=X,b=Z,z0=-T); piece('apron',tabs(box(-L,0,L,16),[(8,8)]),**A); slot('apron',A['o'],Z,-T,8,8)
R=dict(o=(0,91.0,47.6),a=X,b=Z,z0=-T); piece('ruler',tabs(box(-L,0,L,9).difference(Polygon([(-5,9.1),(5,9.1),(2.2,5.8),(-2.2,5.8)])),[(4.5,5)]),**R); slot('ruler',R['o'],Z,-T,4.5,5)
B=dict(o=(0,132.6,3.0),a=X,b=Z,z0=0.0); piece('back',tabs(box(-L,0,L,41),[(21,14)]),o=(0,131.0,3.0),a=X,b=Z,z0=-T); slot('back',(0,131.0,3.0),Z,-T,21,14)
# --- paper (display behind it, upright 240x320)
PW=84.0; PH=98.0; AA=(43.2,57.6); AA0=32.0; WINC=AA0+AA[1]/2; WIN=(43.8,58.2); LOWH=25.0
P=dict(o=(0,PAPER_Y0,PAPER_Z0),a=X,b=(0,S12,C12),z0=-T)
up=box(-PW/2+3,LOWH-10,PW/2-3,PH-3).buffer(3)
pap=unary_union([box(-L,0,L,LOWH),up]).buffer(-2).buffer(2).buffer(3).buffer(-3)
pap=pap.difference(box(-21,-5,21,20)).difference(box(-WIN[0]/2,WINC-WIN[1]/2,WIN[0]/2,WINC+WIN[1]/2))
piece('paper',tabs(pap,[(10.5,11)]),**P); slot('paper',P['o'],P['b'],-T,10.5,11)
# --- platen: five slats of an octagon
for k,a in enumerate((45,90,135,180,225)):
    n=(0,math.cos(math.radians(a)),math.sin(math.radians(a))); b=(0,-n[2],n[1])
    b=b if np.dot(np.cross(X,b),n)>0 else (0,n[2],-n[1])
    o=(0,PLATEN[0]+n[1]*PLATEN_R,PLATEN[1]+n[2]*PLATEN_R)
    piece(f'slat{k+1}',tabs(box(-L,-4.25,L,4.25),[(0,4.6)]),o=o,a=X,b=b,z0=-T); slot(f'slat{k+1}',o,b,-T,0,4.6)
# --- sides
def side_poly(left):
    t=math.tan(math.radians(SLOPE))
    hump=Point(PLATEN).buffer(19.5,64)
    body=Polygon([(0,0),(0,FRONT_Z+8),(3,FRONT_Z+11),(84,FRONT_Z+84*t+11),(94,56),(118,72),(127,70),(136,64),(136,0)])
    p=unary_union([body,hump])
    if left: p=unary_union([p,LineString([PLATEN,LEVER_SW]).buffer(8.2)])
    p=p.difference(Polygon([(20,-1),(26,5.5),(104,5.5),(110,-1)]))
    p=p.buffer(2).buffer(-4).buffer(2)
    for y,z,an,w,_ in SLOTS:
        d=(w+1.3-SLOT)/2; q=LineString([(y-d*math.cos(an),z-d*math.sin(an)),(y+d*math.cos(an),z+d*math.sin(an))]).buffer(SLOT/2,12); p=p.difference(q)
    p=p.difference(Point(PLATEN).buffer(1.6))
    if left: p=p.difference(Point(LEVER_B2).buffer(1.6))
    return p
LEVER_SW=(85.0,74.6); LEVER_B2=(112.7,55.3)
piece('sideR',side_poly(False),o=(IN,0,0),a=(0,1,0),b=Z,z0=0.0); piece('sideL',side_poly(True),o=(-IN,0,0),a=(0,1,0),b=Z,z0=-T)
# --- lever: bends 0.3 mm to press the switch on the left side
LX=OUT+10.0
tip=(56.0,96.0)
arm=unary_union([LineString([PLATEN,LEVER_B2]).buffer(4.5),LineString(bez(PLATEN,(98,66),(91,71),LEVER_SW)+bez(LEVER_SW,(77,79),(70,90),tip)).buffer(3.4),Point(LEVER_SW).buffer(4.6),Point(tip).buffer(5.2)])
arm=arm.difference(Point(PLATEN).buffer(1.6)).difference(Point(LEVER_B2).buffer(1.6)).difference(LineString([(tip[0]-4.55,tip[1]),(tip[0]+4.55,tip[1])]).buffer(.95))
piece('lever',arm,o=(-LX,0,0),a=(0,1,0),b=Z,z0=-T)
pad=unary_union([box(0,-10,15,10).buffer(-3).buffer(3),box(-T-TAB,-4.6,1,4.6)])
piece('paddle',pad,o=(-LX-T,tip[0],tip[1]+T/2),a=(-1,0,0),b=(0,-1,0),z0=-T)
# --- knobs
def cog(r): return Point(0,0).buffer(r,48).difference(unary_union([Point((r+.35)*math.cos(k*math.pi/16),(r+.35)*math.sin(k*math.pi/16)).buffer(.8,8) for k in range(32)]))
for s,x0 in(('R',OUT+2.0),('L',LX+T+2.6)):
    for i,r in enumerate((14.4,13.0,14.4)):
        q=(cog(r) if r>14 else Point(0,0).buffer(r,48)).difference(Point(0,0).buffer(1.6))
        piece(f'knob{s}{i+1}',q,o=((x0+i*T) if s=='R' else -(x0+i*T),PLATEN[0],PLATEN[1]),a=(0,1,0) if s=='R' else (0,-1,0),b=Z,z0=0.0)
# --- spools on the two knobs of the deck
SPOOL=(61.8,84.5); SPR=10.9
wn=[affinity.rotate(affinity.translate(Point(0,0).buffer(2.3,16),6.7,0),60*k+30,origin=(0,0)) for k in range(6)]
for s in(-1,1):
    n='L' if s<0 else 'R'
    for i,(r,h) in enumerate(((9.2,7.4),(SPR,9.0),(4.4,10.6))):
        q=Point(0,0).buffer(r,48).difference(Point(0,0).buffer(3.05,24))
        if i==1: q=q.difference(unary_union(wn))
        piece(f'spool{n}{i+1}',q,o=tuple(np.array(deck_pt(s*SPOOL[0],SPOOL[1],h))),a=X,b=D['b'],z0=0.0)
# --- key tops
for k in keys(): piece('key'+k['ch'],Point(0,0).buffer(KEY_D/2,24),o=deck_pt(k['u'],k['v'],9.5),a=X,b=D['b'],z0=0.0)
piece('space',LineString([(-SPACE_W/2+4,0),(SPACE_W/2-4,0)]).buffer(4,16),o=deck_pt(0,SPACE_V,9.5),a=X,b=D['b'],z0=0.0)
# --- parts (boxes on the deck: u,v,du,dv,h) and others
BODY=[]
for k in keys(): BODY.append(('sw'+k['ch'],k['u'],k['v'],6.2,6.2,3.5)); 
for s in SPACE_SW: BODY.append(('swsp',s,SPACE_V,6.2,6.2,3.5))
BODY+=[('ESP32',44,111.5,25.5,18,3.2),('EXP_L',-5.6,100.0,7.8,6.4,1.2),('EXP_R',5.6,100.0,7.8,6.4,1.2),('FPC',0,118.0,28.5,5.4,2.1),('USB',62,130.6,8.94,7.35,3.26),
 ('potL',-SPOOL[0],SPOOL[1],9.7,11.0,6.8),('potR',SPOOL[0],SPOOL[1],9.7,11.0,6.8),('AMP',-32,112,3,3,.8),('BOOT',-30,129,6,4,2.0),('EN',-20,129,6,4,2.0)]
def frame(o,a,b):
    a=np.array(a,float); b=np.array(b,float); n=np.cross(a,b); M=np.eye(4); M[:3,0]=a; M[:3,1]=b; M[:3,2]=n; M[:3,3]=o; return M
