# 決まりで引いた分の残り（電源、液晶、音、I2C、レバー、スペース）を自動で配線するための入力を作る。裏は GND の面なので、できるだけ表で引く
import json, math
import place as q, fixed as fx, design as d, layout as Y
from collections import defaultdict
from shapely.geometry import LineString, Point, Polygon, box
PARTS=[p for p in d.PARTS if p['ref'] not in('SW33','J3')]; OX,OY,BW,BH=6.5,286.2,151.4,128.8; PLANE={'GND'}
CL={'VBUS':3,'5V0':3,'3V3':2,'GND':2,'LCD_A':1,'LCD_K':1,'SPK_P':2,'SPK_N':2}
names=sorted({n for p in PARTS for n in p['pins'].values() if n}); nid={n:i for i,n in enumerate(names)}
K=[]   # 物：kind a b c d r mask tr vi clr net
def obj(kind,a,b,c,e,r,mask,tr,vi,clr,net=-1): K.append((kind,a-OX,b-OY,(c-OX) if kind!=1 else 0,(e-OY) if kind!=1 else 0,r,mask,int(tr),int(vi),clr,net))
deck=Y.put('deck',Y.shape('deck')); x0,y0,x1,y1=deck.bounds; X0,Y0=d.D(-73.1,134); X1,Y1=d.D(73.1,5.4)
for b in((-10,-10,300,Y0),(-10,Y1,300,500),(-10,-10,x0,500),(x1,-10,300,500)): obj(0,*b,0,7,1,1,.45)
v2=lambda v:d.D(0,v)[1]
for a,b in((134,131),(123,94),(82,35),(25,5.4)):                       # 耳と耳の間
    for xa,xb in((x0-1,X0),(X1,x1+1)): obj(0,xa,v2(a),xb,v2(b),0,7,1,1,.45)
for h in deck.interiors: c=Point(Polygon(h).centroid); obj(1,c.x,c.y,0,0,.75,7,1,1,.3)
for b in Y.P['bridges']:                                               # 折る所の 2 mm 以内に穴を打たない
    if 'deck' in b['between']:
        for x,y in b['holes']:
            if deck.exterior.distance(Point(x,Y.H-y))<.4: obj(1,x,Y.H-y,0,0,.25,7,1,0,.3); obj(1,x,Y.H-y,0,0,1.7,7,0,1,0)
for v,w in((30,10),(88,12),(127,8)):                                     # 耳の金
    for sx in(-1,1):
        if not(v==88 and sx<0): a,b=d.D(sx*72.1,v+w/2-.3),d.D(sx*75.4,v-w/2+.3); obj(0,min(a[0],b[0]),a[1],max(a[0],b[0]),b[1],0,7,1,1,.3)
for x,y,s in d.FID: obj(1,x,y,0,0,1.0,1 if s=='F' else 4,1,1,.2)
for i in range(1,33): c=d.D(*fx.uv(*next(p for p in d.PARTS if p['ref']==f'SW{i}')['pos'])); 
# 扇と、金に見える線のまわり：表に、ほかの線も穴も入れない
for s,k in enumerate(d.ORDER):
    a,b=d.D(*fx.fan(s,14)),d.D(*fx.fan(s,d.FR1)); obj(2,*a,*b,1.6,1,1,0,.2); obj(2,*a,*b,1.6,1,0,1,.2)
    L=fx.LINES[k]; g=[p for p in L if p[1]>=50][::4]+[L[-1]]
    for a,b in zip(g,g[1:]): obj(2,*d.D(*a),*d.D(*b),1.5,1,1,1,.2)
u=lambda *a:obj(0,min(d.D(a[0],a[1])[0],d.D(a[2],a[3])[0]),min(d.D(a[0],a[1])[1],d.D(a[2],a[3])[1]),max(d.D(a[0],a[1])[0],d.D(a[2],a[3])[0]),max(d.D(a[0],a[1])[1],d.D(a[2],a[3])[1]),0,a[4],a[5],a[6],0)
u(-7,86.5,7,99,5,1,1)                                                   # 1k の内側の束の間
PRE=[]; pads=[]; units=[]; bynet=defaultdict(list); grp=defaultdict(list)
def pad(n,mask,s,cx,cy,md,smd,cl):
    k,a,b,c,e,r=s; pads.append((nid[n] if n else -1,mask,k,a-OX,b-OY,(c-OX) if k!=1 else 0,(e-OY) if k!=1 else 0,r,cx-OX,cy-OY,md,smd,cl)); return len(pads)-1
for n,l,a,b,c,e,w in fx.SEG:
    if a>160 or b<280: continue
    if n in nid: grp[n].append(pad(n,1<<l,(2,a,b,c,e,w/2),(a+c)/2,(b+e)/2,w,0,1 if w<.35 else 2))
for n,x,y in fx.VIA: grp[n].append(pad(n,7,(1,x,y,0,0,.3),x,y,.6,0,2)); obj(1,x,y,0,0,0,7,0,1,.3)
for n,s in ((d.nm(k),i) for i,k in enumerate(d.ORDER)): a,b=d.D(*fx.fan(s,9.2)),d.D(*fx.fan(s,14)); grp[n].append(pad(n,1,(2,*a,*b,.35),*a,.5,0,0))
def shape(a):
    x,y,w,h,r=a['x'],a['y'],a['w'],a['h'],a['a']%180; md=min(w,h)
    if a['shape']==0 or abs(w-h)<1e-6 and a['shape']==2: return (1,x,y,0,0,w/2)
    if min(r,180-r)<.01 or abs(r-90)<.01:
        if abs(r-90)<.01: w,h=h,w
        if a['shape']==2: k=md/2; return (2,x-(w/2-k),y-(h/2-k),x+(w/2-k),y+(h/2-k),k)
        return (0,x-w/2,y-h/2,x+w/2,y+h/2,0)
    t=math.radians(r); L=max(w,h)/2-md/2; ux,uy=(math.cos(t),-math.sin(t)) if w>=h else (math.sin(t),math.cos(t)); return (2,x-ux*L,y-uy*L,x+ux*L,y+uy*L,md/2)
for p in PARTS:
    for a in p['pads']:
        mask=7 if a['mask']==5 or a['t']!='smd' else a['mask']; md=min(a['w'],a['h'])
        if a['t']=='npth': obj(1,a['x'],a['y'],0,0,a['drill'][0]/2,7,1,1,.3); continue
        if not mask: continue
        n=p['pins'].get(a['n']); cl=3 if md>=.95 else 2 if md>=.45 else 1 if md>=.29 else 0
        if p['kind']=='R' and n not in('5V0','3V3'): cl=min(cl,1)
        i=pad(n,mask,shape(a),a['x'],a['y'],md,int(a['t']=='smd'),cl)
        if not n: continue
        if (p['ref'],a['n']) in fx.DONE:
            if n in('K_SPACE','K_LEVER') or n.startswith(('K_','P_')): grp[n].append(i)
            continue
        if n in PLANE:
            if a['t']!='smd' or p['kind']=='S3' and a['n']=='41' or p['kind']=='TAB': continue
            if p['kind']=='FPC' and a['n'].isdigit() and 41-int(a['n']) in(15,16,17,19,20,21,23,24,25,27,28): continue      # 隣とつながる足（足のすぐ外の線でつなぐ）
            units.append((nid[n],1,CL[n],0 if p['kind'] in('IC','USB','S3','FPC') else 5,[i],[]))
        else: bynet[n].append(i)
# 液晶の口の、GND の足 14-29 番（液晶の番号）を、足のすぐ手前の 1 本の線でつなぐ
fp=[a for a in next(p for p in PARTS if p['kind']=='FPC')['pads'] if a['n'].isdigit() and 13<=41-int(a['n'])<=29]; yb=fp[0]['y']+.95
BUS=[('GND',0,min(a['x'] for a in fp),yb,max(a['x'] for a in fp),yb,.3)]+[('GND',0,a['x'],a['y'],a['x'],yb,.25) for a in fp]
for n,l,a,b,c,e,w in BUS: grp[n].append(pad(n,1,(2,a,b,c,e,w/2),(a+c)/2,(b+e)/2,w,0,1))
crit={'USB_DP':-5,'USB_DM':-5,'VBUS':-6,'CC1':-3,'CC2':-3,'5V0':-4,'3V3':20,'K_LEVER':-4,'K_SPACE':-4,'SPK_P':-3,'SPK_N':-3}
def comps(ids):
    G=[]; par=list(range(len(ids)))
    for i in ids: _,m,k,a,b,c,e,rr=pads[i][:8]; G.append((m,box(a,b,c,e) if k==0 else Point(a,b).buffer(rr) if k==1 else LineString([(a,b),(c,e)]).buffer(rr)))
    def f(i):
        while par[i]!=i: i=par[i]
        return i
    for i in range(len(ids)):
        for j in range(i):
            if f(i)!=f(j) and G[i][0]&G[j][0] and G[i][1].distance(G[j][1])<1e-3: par[f(i)]=f(j)
    o=defaultdict(list); [o[f(k)].append(ids[k]) for k in range(len(ids))]; return sorted(o.values(),key=len,reverse=True)
one=[]
for n in sorted(set(bynet)|{g for g in grp if g not in PLANE}):
    v=bynet[n]; g=grp.get(n,[])
    if n.startswith(('K_','P_')) and n not in('K_SPACE','K_LEVER'): 
        c=comps(g+v); 
        if len(c)>1: one.append((n,'not joined',len(c)))
        continue
    if g:
        cc=comps(g+v); g=max(cc,key=lambda c:sum(i in g for i in c)); v=[max(c,key=lambda i:(pads[i][1]==7,pads[i][12])) for c in cc if c is not g]
        if not v: continue
    if len(v)+(1 if g else 0)<2: one.append(n); continue
    pts=[pads[i][8:10] for i in v]; L=max(a[0] for a in pts)-min(a[0] for a in pts)+max(a[1] for a in pts)-min(a[1] for a in pts)
    units.append((nid[n],0,CL.get(n,0),crit.get(n,10+L/10),v,g))
with open('/tmp/route.in','w') as f:
    f.write(f'{BW} {BH} {len(names)}\n{len(K)}\n'); [f.write(' '.join(f'{x:g}' for x in k)+'\n') for k in K]
    f.write(f'{len(pads)}\n'); [f.write(' '.join(f'{x:.6g}' for x in k)+'\n') for k in pads]
    f.write(f'{len(units)}\n'); [f.write(f'{a} {b} {c} {e:g} {len(v)} '+' '.join(map(str,v))+f' {len(g)} '+' '.join(map(str,g))+'\n') for a,b,c,e,v,g in units]
    f.write(f"0\n{nid['CC1']} {nid['CC2']}\n0\n")
json.dump(dict(names=names,ox=OX,oy=OY,bus=BUS),open('/tmp/route.json','w'))
if __name__=='__main__': print('things',len(K),'pads',len(pads),'units',len(units),'single',one)
