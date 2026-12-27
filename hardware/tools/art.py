# Everything you see on the pieces: gold lines (copper without mask) and white print. All words are in English
# 板ごとの座標（mm、y は上）で描いて、パネルへ移す。裏は、裏から読めるように左右を返す
import math, os
from functools import lru_cache
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import DecomposingRecordingPen
from shapely.geometry import Polygon, Point, LineString, MultiPolygon, box
from shapely.ops import unary_union
from shapely import affinity
import layout as Y, design as d, fixed as fx
HERE=os.path.dirname(os.path.abspath(__file__)); FN={'elite':'special-elite-latin-400-normal','bold':'courier-prime-latin-700-normal','reg':'courier-prime-latin-400-normal'}
@lru_cache(None)
def font(f): t=TTFont(f'{HERE}/fonts/{FN[f]}.woff2'); return t,t.getGlyphSet(),t.getBestCmap(),t['head'].unitsPerEm
@lru_cache(None)
def glyph(f,ch):
    t,gs,cm,em=font(f); pen=DecomposingRecordingPen(gs); g=gs[cm[ord(ch)]]; g.draw(pen); C=[];c=[]
    for op,a in pen.value:
        if op=='moveTo': c=[a[0]]
        elif op=='lineTo': c.append(a[0])
        elif op=='qCurveTo':
            q=list(a); p0=c[-1]
            for i in range(len(q)-1):
                e=q[i+1] if i==len(q)-2 else ((q[i][0]+q[i+1][0])/2,(q[i][1]+q[i+1][1])/2)
                c+=[tuple((1-k/6)**2*p0[j]+2*(1-k/6)*k/6*q[i][j]+(k/6)**2*e[j] for j in(0,1)) for k in range(1,7)]; p0=e
        elif op=='curveTo':
            p0=c[-1]; c+=[tuple((1-k/8)**3*p0[j]+3*(1-k/8)**2*k/8*a[0][j]+3*(1-k/8)*(k/8)**2*a[1][j]+(k/8)**3*a[2][j] for j in(0,1)) for k in range(1,9)]
        elif op in('closePath','endPath') and len(c)>2: C.append(Polygon(c).buffer(0)); c=[]
    o=Polygon()
    for p in sorted(C,key=lambda p:-p.area): o=o.symmetric_difference(p)
    return affinity.scale(o,1/em,1/em,origin=(0,0)),g.width/em
def text(t,f,mm,anchor='c',sp=0,clean=.07):
    """mm = em size. The middle of the capital letters is at y = 0"""
    x=0; o=[]; H=glyph(f,'H')[0].bounds; cap=(H[1]+H[3])/2
    for ch in t:
        if ch==' ': x+=font(f)[1][font(f)[2][32]].width/font(f)[3]+sp; continue
        g,w=glyph(f,ch); o.append(affinity.translate(g,x,-cap)); x+=w+sp
    g=affinity.scale(unary_union(o),mm,mm,origin=(0,0)); b=g.bounds; g=affinity.translate(g,{'c':-(b[0]+b[2])/2,'l':-b[0],'r':-b[2]}[anchor],0)
    return g.buffer(clean,quad_segs=3).buffer(-2*clean,quad_segs=3).buffer(clean,quad_segs=3).simplify(.008) if clean else g
at=lambda g,x,y,r=0: affinity.translate(affinity.rotate(g,r,origin=(0,0)),x,y)
line=lambda p,w: LineString(p).buffer(w/2,quad_segs=6)
ring=lambda x,y,a,b: Point(x,y).buffer(b,32).difference(Point(x,y).buffer(a,32))
F,B='F','B'; GOLD={F:[],B:[]}; SILK={F:[],B:[]}; MASKONLY=[]          # panel mm
def lay(n,side,g):                                                     # 裏、または左右を返して置いた板では、x を返して読めるようにする
    f=Y.FIT[n]; return Y.put(n,g)
def gold(n,g,side=F,flip=False): GOLD[side].append(lay(n,side,affinity.scale(g,-1,1,origin=(0,0)) if flip else g))
def silk(n,g,side=F,flip=False): SILK[side].append(lay(n,side,affinity.scale(g,-1,1,origin=(0,0)) if flip else g))
def words(n,side,t,x,y,mm,f='reg',r=0,to=silk,**k):                    # reads the right way round on its own side
    m=Y.FIT[n]['mir']^(side==B); g=text(t,f,mm,**k); g=affinity.scale(g,-1,1,origin=(0,0)) if m else g; to(n,at(g,x,y,-r if m else r),side)
IN=73.1; X2=70.6
# ---- deck
deck='deck'
for s in range(30): silk(deck,line([fx.fan(s,d.FR0+.45),fx.fan(s,d.FR0+2.85)],.5))      # the type at the end of each bar
for p in fx.RIMGOLD: MASKONLY+=[Y.put(deck,line(list(g.coords),fx.RW+.1)) for g in (p.geoms if hasattr(p,'geoms') else [p])]
for n,p,w in fx.MASKL: MASKONLY.append(Y.put(deck,LineString(p).buffer(w/2+.05,cap_style=2)))
words(deck,F,'VOLUME',-65.4,69.6,2.7,'bold'); words(deck,F,'SPEED',65.4,69.6,2.7,'bold'); words(deck,F,'BOOT',-30,125.0,2.0,'bold'); words(deck,F,'EN',-20,125.0,2.0,'bold'); words(deck,F,'USB-C  5 V',62,122.4,2.2,'bold')
words(deck,F,'VOLUME',-61.8,96.6,2.0,'bold') if 0 else None
_e=[Point(-57+s_*16*math.cos(math.pi/4),111-s_*16*math.sin(math.pi/4)).buffer(2.8,16) for s_ in(-1,1)]; _o=unary_union([Point(-57,111).buffer(14.1,48)]+_e); silk(deck,_o.difference(_o.buffer(-.2)),B); silk(deck,unary_union([Point(-57+s_*11.31,111-s_*11.31).buffer(1.5).difference(Point(-57+s_*11.31,111-s_*11.31).buffer(1.3)) for s_ in(-1,1)]),B)   # speaker, its two ears at 45 degrees, clear of the legs of the knob
words(deck,B,'SPEAKER HERE',-57,100.1,2.0,'bold')
for _n,_t in(('1','+'),('2','-')): _x,_y=fx.P('LS1',_n); words(deck,B,_t,_x+(2.4 if _x>-53 else -2.4),_y,3.0,'bold')
for i,n in enumerate(('5V','3.3V','GND','TX','RX')): words(deck,B,n,8+5*i,127.9,1.8,'bold')
words(deck,B,d.TITLE,0,62,7.0,'elite'); words(deck,B,'Type a name, push the lever, hear its theme.',0,54,3.2); words(deck,B,'haruka_apps  2026   MIT License   rev '+d.REV,0,48,3.0); words(deck,B,'5 V from USB-C only. No battery, no radio. Not tested, no warranty.',0,42.6,2.6)
# ---- key tops
CH={'BACK':None,'.':None,'-':None,'_':None}
for k in Y.G['deck']['keys']:
    n='key'+('<' if k['key']=='BACK' else k['key']); c=k['key']; n=n if n in Y.FIT else 'key'+c; gold(n,ring(0,0,4.05,4.85))
    if c=='BACK': g=unary_union([line([(-1.6,0),(2.2,0)],.62),Polygon([(-2.9,0),(-.7,1.6),(-.7,-1.6)])])
    elif c=='.': g=Point(0,-.6).buffer(.75)
    elif c=='-': g=line([(-1.6,0),(1.6,0)],.7)
    elif c=='_': g=line([(-1.8,-1.7),(1.8,-1.7)],.7)
    else: g=text(c,'bold',6.6)
    m=Y.FIT[n]; silk(n,affinity.rotate(g,0,origin=(0,0)))
o=LineString([(-33,0),(33,0)]).buffer(3.3,24); gold('space',o.difference(o.buffer(-.75)))
# ---- paper: white print, the letters are left black
PW,PH,LOW=84.0,98.0,25.0; WIN=(43.8,58.2); WC=32.0+57.6/2; paper=Y.shape('paper')
w=box(-PW/2+1.6,LOW+1.5,PW/2-1.6,PH-1.6).buffer(-1.5).buffer(1.5).difference(box(-WIN[0]/2-.4,WC-WIN[1]/2-.4,WIN[0]/2+.4,WC+WIN[1]/2+.4))
fr=lambda e,q: box(-WIN[0]/2-e-q,WC-WIN[1]/2-e-q,WIN[0]/2+e+q,WC+WIN[1]/2+e+q).difference(box(-WIN[0]/2-e,WC-WIN[1]/2-e,WIN[0]/2+e,WC+WIN[1]/2+e))
cut=[fr(1.2,.25)]+[Point(s*(PW/2-4.6),PH-7-i*5.2).buffer(1.25) for i in range(12) for s in(-1,1)]+[at(text('TYPE A NAME','elite',3.6,sp=.06),-(PW/2-11.4),WC,90),at(text('PUSH THE LEVER','elite',3.6,sp=.06),PW/2-11.4,WC,-90)]
silk('paper',w.difference(unary_union(cut)))
for s in(-1,1): gold('paper',box(*sorted((s*70.6,s*(PW/2+2)))[:1],LOW-2.2,sorted((s*70.6,s*(PW/2+2)))[1],LOW-1.8))
silk('paper',box(-25.1,58.05-34.7,25.1,58.05+34.7).difference(box(-24.9,58.05-34.5,24.9,58.05+34.5)),B); words('paper',B,'SCREEN HERE, FACE TO THE WINDOW',0,95.0,2.2,'bold'); words('paper',B,'PIN 1',-21.0,20.2,1.8,'bold') if 0 else None
# ---- front strip, ruler, slats, back
gold('apron',line([(-70.4,2.2),(70.4,2.2)],.35)); gold('apron',line([(-70.4,13.6),(70.4,13.6)],.35)); words('apron',F,'   '.join(' '.join(x) for x in d.TITLE.split()),0,7.9,5.6,'elite',to=gold)
for i in range(-34,35):
    x=i*2.0; L=3.4 if i%10==0 else 2.3 if i%5==0 else 1.4
    if abs(x)<5.2: continue                                             # the notch in the middle
    gold('ruler',line([(x,8.1),(x,8.1-L)],.28))
    if i%10==0: words('ruler',F,str(i+30),x,2.5,2.9,'bold')
words('ruler',F,'30',0,2.5,2.9,'bold')
for k in range(1,6):
    for y in(-2.9,2.9): gold(f'slat{k}',line([(-70.4,y),(70.4,y)],.22))
    words(f'slat{k}',B,f'SLAT {k}',0,0,2.4,'bold')
gold('back',line([(-69.4,3),(69.4,3),(69.4,38),(-69.4,38),(-69.4,3)],.35),B); words('back',B,d.TITLE,0,23.4,6.4,'elite'); words('back',B,'haruka_apps  2026',0,14.2,3.4)
words('back',F,'BACK, OTHER SIDE OUT',0,20,2.6,'bold'); words('apron',B,'FRONT',0,8,2.6,'bold'); words('ruler',B,'RULER',0,4.0,2.2,'bold'); words('paper',B,'PAPER',-56,13,2.6,'bold')
# ---- sides
def spiral(cx,cy,r0,turn,sg,st): return [(cx+sg*(r0*(1-k/90*.85))*math.cos(st+turn*k/90),cy+(r0*(1-k/90*.85))*math.sin(st+turn*k/90)) for k in range(91)]
def bez(p0,p1,p2,p3,n=40): return [tuple((1-t)**3*p0[j]+3*(1-t)**2*t*p1[j]+3*(1-t)*t*t*p2[j]+t**3*p3[j] for j in(0,1)) for t in (k/n for k in range(n+1))]
for n in('sideL','sideR'):
    p=Y.shape(n); o=Polygon(p.exterior.coords); hol=unary_union([Polygon(h).buffer(1.9) for h in p.interiors])
    if n=='sideL': c=next(q for q in d.PARTS if q['ref']=='SW33'); u,v=d.LSW; hol=hol.union(box(u-5.6,v-4.9,u+7.0,v+3.6))
    for off,wd in((2.0,.7),(3.6,.22)):
        q=o.buffer(-off); q=max(q.geoms,key=lambda g:g.area) if q.geom_type=='MultiPolygon' else q; g=LineString(q.exterior.coords).buffer(wd/2,quad_segs=4).difference(hol); gold(n,unary_union([e for e in (g.geoms if hasattr(g,'geoms') else [g]) if e.area>.6]))
    x,y=78,19
    for s in(-1,1): gold(n,unary_union([line(bez((x,y),(x+s*9,y+8),(x+s*18,y-8),(x+s*27,y-1)),.55),line(spiral(x+s*27,y+2.4,3.4,math.pi*2.2,s,-math.pi/2),.5)]))
    gold(n,Point(x,y).buffer(1.2))
    for h in p.interiors:
        h=Polygon(h); b=h.bounds
        if abs((b[2]-b[0])-(b[3]-b[1]))<.1 and b[2]-b[0]<3.5: gold(n,h.centroid.buffer(2.9).difference(h.centroid.buffer(1.95)))
    words(n,B,'LEFT' if n=='sideL' else 'RIGHT',50,18.4,4.0,'bold'); words(n,B,'THIS SIDE IN',50,13,2.4)
# ---- lever, wheels
lv=Y.shape('lever'); gold('lever',lv.buffer(-.4)); gold('lever',lv.buffer(-.4),B); pd=Y.shape('paddle'); gold('paddle',pd.buffer(-.4)); gold('paddle',pd.buffer(-.4),B)
for s in 'LR':
    g=[ring(0,0,9.5,10.4),ring(0,0,3.4,4.2)]+[line([(4*math.cos(k*math.pi/3),4*math.sin(k*math.pi/3)),(9.8*math.cos(k*math.pi/3),9.8*math.sin(k*math.pi/3))],.9) for k in range(6)]
    gold(f'spool{s}2',unary_union(g).intersection(Y.shape(f'spool{s}2').buffer(-.33))); gold(f'spool{s}3',ring(0,0,3.4,4.05))
    for i in(1,3): gold(f'knob{s}{i}',unary_union([ring(0,0,9.6,10.3),ring(0,0,2.0,3.0)]+[line([(11.4*math.cos(k*math.pi/16+math.pi/32),11.4*math.sin(k*math.pi/16+math.pi/32)),(13.7*math.cos(k*math.pi/16+math.pi/32),13.7*math.sin(k*math.pi/16+math.pi/32))],.7) for k in range(32)]))
    for i in(1,2,3): words(f'knob{s}{i}',B if i!=2 else F,f'KNOB {s}{i}',0,6.2,2.2,'bold')
    words(f'spool{s}1',B,'SPOOL',0,6.0,1.9,'bold'); words(f'spool{s}1',B,'1, BELOW',0,-6.0,1.6,'bold')
# ---- clean up: print keeps 0.2 mm away from every opening of the mask
SMALL=lambda g,a: unary_union([e for e in (g.geoms if hasattr(g,'geoms') else [g]) if e.geom_type=='Polygon' and e.area>a]) if not g.is_empty else g
G_={s:unary_union(GOLD[s]) for s in(F,B)}; BARM=[g.difference(Point(d.D(*d.FC)).buffer(12.35,64)).buffer(.05) for g in fx.BARS.values()]
def openings(side):       # pads and gold
    m=1 if side==F else 4; o=[G_[side]]+(MASKONLY+BARM if side==F else [])
    o+=[a['poly'] for p in d.PARTS for a in p['pads'] if a['mask']&m or a['t']=='npth']; return unary_union(o)
OPEN={s:openings(s) for s in(F,B)}
SILK_={s:SMALL(unary_union(SILK[s]).difference(OPEN[s].buffer(.2,quad_segs=4)).buffer(-.07,quad_segs=2).buffer(.07,quad_segs=2),.03) for s in(F,B)}
if __name__=='__main__':
    for s in(F,B): print(s,'gold %.0f mm2'%G_[s].area,'white %.0f mm2'%SILK_[s].area,'gap %.3f'%SILK_[s].distance(OPEN[s]))
    print('names',sorted(n for n in Y.FIT if n.startswith('key'))[:6])
