# 決まりで引く配線：キーから扇の棒、1k、TCA9555 まで 30 本（表だけ、ビア無し）。スイッチの GND のビア、本体のふちの金の線。残りは route.cpp
import math, design as d, layout as Y, place as q
from shapely.geometry import LineString, Polygon, Point, box
from shapely.ops import unary_union
SEG=[]; VIA=[]; DONE=set(); MASKL=[]          # (net, layer 0 front 2 back, x0,y0,x1,y1, width) / (net,x,y) / pads that are finished / gold lines without solder mask (net, points in u,v, width)
def seg(n,l,w,pts):
    pts=[d.D(*p) for p in pts]
    for a,b in zip(pts,pts[1:]):
        if math.dist(a,b)>.004: SEG.append((n,l,round(a[0],4),round(a[1],4),round(b[0],4),round(b[1],4),w))
def path(n,l,w,*p,ch=.6):                     # corners at 45 degrees
    o=[p[0]]
    for i in range(1,len(p)-1):
        a,b,c=p[i-1],p[i],p[i+1]; e=min(ch,math.dist(a,b)/2,math.dist(b,c)/2)
        if e<.02: continue
        o+=[tuple(b[k]+(a[k]-b[k])*e/math.dist(a,b) for k in(0,1)),tuple(b[k]+(c[k]-b[k])*e/math.dist(b,c) for k in(0,1))]
    seg(n,l,w,o+[p[-1]])
PART={p['ref']:p for p in d.PARTS}; uv=q.uv
def P(ref,n,k=0): a=[a for a in PART[ref]['pads'] if a['n']==str(n)][k]; return uv(a['x'],a['y'])
fan=lambda s,r:(d.FC[0]+r*math.sin(d.ang(s)),d.FC[1]-r*math.cos(d.ang(s)))
KW=.55; LINES={k['key']:k['path'] for k in Y.G['deck']['key_lines']}; BARW=(.42,1.9); GOLDV=53.0
def bar(s):
    a=d.ang(s); n=(math.cos(a),math.sin(a)); p0,p1=fan(s,d.FR0),fan(s,d.FR1)
    return Polygon([d.D(p[0]+e*n[0]*w/2,p[1]+e*n[1]*w/2) for p,w,e in((p0,.42,-1),(p1,1.9,-1),(p1,1.9,1),(p0,.42,1))]).union(Point(d.D(*p1)).buffer(1.25))
BARS={}
for s,k in enumerate(d.ORDER):
    n=d.nm(k); u,v=d.KEYV[k]; BARS[n]=bar(s); ref=f'SW{s+1}'
    seg(n,0,KW,[(u-3.975,v+2.25),(u+3.975,v+2.25)]); L=LINES[k]; seg(n,0,KW,L)
    g=LineString(L).intersection(box(-99,GOLDV,99,199)); MASKL.append((n,list(g.coords),KW))
    DONE.add((ref,'1'))
# 1k の外側から棒の先まで
for j in range(8):
    for i in range(4):
        k=4*j+i; r=f'RN{j+1}'; s=k-1
        a=P(r,1+i); b=P(r,8-i); e=.42/math.dist(a,b)
        if 0<=s<=29: seg(d.NETS[k],0,.2,[a,(a[0]+(a[0]-b[0])*e,a[1]+(a[1]-b[1])*e),fan(s,d.FR0+.15)]); DONE.add((r,str(1+i)))
# 1k の内側から TCA9555 まで。左右は鏡
W=.18; PT=.38; LV=97.15; J1=[]
for i in range(32):
    n=d.PO(d.NETS[i]); j,k=divmod(i,4); r=f'RN{j+1}'; a=P(r,8-k); b=P(r,1+k); e=.4/math.dist(a,b); a2=(a[0]+(a[0]-b[0])*e,a[1]+(a[1]-b[1])*e)
    c=(i-15.5)*PT; m=min(i,31-i); g=96.2-.2*m; chip=d.CHIP[i//16]; pin=d.PIN16[i%16]; q2=P('U4' if i<16 else 'U5',pin); sgn=-1 if i<16 else 1
    p=[a,a2,(c,g)]
    if m<8: lv=LV+PT*m; x=chip[0]+sgn*(3.6+.42+PT*(7-m)); p+=[(c,lv),(x,lv),(x,q2[1]),q2]
    else: p+=[(c,q2[1]),q2]
    path(n,0,W,*p,ch=.35); DONE|={(r,str(8-k)),('U4' if i<16 else 'U5',str(pin))}
# スイッチの手前の足 2 枚は GND。すぐ横のビアで裏の GND へ
for i in range(1,33):
    for k in(0,1): x,y=P(f'SW{i}',2,k); y2=y-1.25 if i<31 else y; x2=x if i<31 else x+(1.45 if k==(0 if P(f'SW{i}',2,0)[0]>P(f'SW{i}',2,1)[0] else 1) else -1.45); seg('GND',0,.5,[(x,y),(x2,y2)]); VIA.append(('GND',*d.D(x2,y2)))
    DONE.add((f'SW{i}','2'))
# ふちを一周する細い金の線（GND）。USB-C の所と、レバーの耳の所は切る。紙の板のすぐ下（v 121 から 126）はレジストをかぶせる
RW=.35; X,Y0,Y1=71.2,6.3,132.4
RIM=[[(-X,95.2),(-X,Y1),(55.6,Y1)],[(68.4,Y1),(X,Y1),(X,Y0),(-X,Y0),(-X,80.8)]]
for p in RIM: seg('GND',0,RW,p)
RIMGOLD=[LineString(p).difference(box(-99,120.6,99,126.4)) for p in RIM]
# レバー（左の側板の中）
def sseg(n,w,*pts):
    pts=[Y.at('sideL',*p) for p in pts]
    for a,b in zip(pts,pts[1:]): SEG.append((n,0,round(a[0],4),round(a[1],4),round(b[0],4),round(b[1],4),w))
if __name__=='__main__':
    it=[(n,LineString([(a,b),(c,e)]).buffer(w/2)) for n,l,a,b,c,e,w in SEG if l==0]+[(n,Point(x,y).buffer(.3)) for n,x,y in VIA]+list(BARS.items())+[(p['pins'].get(a['n']) or '-',a['poly']) for p in d.PARTS for a in p['pads'] if a['mask']&1]
    from shapely.strtree import STRtree
    t=STRtree([g for _,g in it]); bad={}
    for i,(n,g) in enumerate(it):
        for j in t.query(g.buffer(.3)):
            if j>i and it[j][0]!=n:
                dd=g.distance(it[j][1])
                if dd<.279: k=tuple(sorted((n,it[j][0]))); bad[k]=min(bad.get(k,9),round(dd,3))
    print('lines',len(SEG),'vias',len(VIA)); r=sorted(bad.items(),key=lambda x:x[1]); print('closest',r[:16],len(r))
