# Reads the finished board file and checks what would make it fail: shapes, bridges, the 30 gold lines, directions of the parts
import pcbnew, math, json, collections, re
from shapely.geometry import Polygon, Point, LineString, box
from shapely.ops import unary_union, polygonize
from shapely.strtree import STRtree
import design as d, layout as Y, fixed as fx
b=pcbnew.LoadBoard('../'+d.NAME+'.kicad_pcb'); T=pcbnew.ToMM; O=20.0; ng=0
def ok(s,c,x=''):
    global ng; ng+=not c; print('OK ' if c else 'NG ',s,x)
xy=lambda p:(T(p.x)-O,T(p.y)-O)
# ---- shape: the cut lines and the drilled holes against panel.dxf
src=open('make_pcb.py').read(); exec(src[src.index('def dxf'):src.index('D_=dxf')]); D_=dxf('../data/panel.dxf')
E=[LineString([xy(s.GetStart()),xy(s.GetEnd())]) for s in b.GetDrawings() if s.GetLayer()==pcbnew.Edge_Cuts]; rings=sorted(polygonize(unary_union(E)),key=lambda p:-p.area); outer=Polygon(rings[0].exterior); cut=[Polygon(r.exterior) for r in rings[1:]] if len(rings)>1 else []
F={f.GetReference():f for f in b.GetFootprints()}
holes=[]; 
for f in F.values():
    for a in f.Pads():
        q=a.GetDrillSize(); 
        if a.GetAttribute()==pcbnew.PAD_ATTRIB_SMD or not q.x: continue
        c=xy(a.GetPosition()); w,h=T(q.x),T(q.y); r=min(w,h)/2; L=max(w,h)/2-r; t=math.radians(a.GetOrientation().AsDegrees()+(90 if h>w else 0)); holes.append((f.GetReference(),a,LineString([(c[0]-L*math.cos(t),c[1]+L*math.sin(t)),(c[0]+L*math.cos(t),c[1]-L*math.sin(t))]).buffer(r,64) if L>1e-6 else Point(c).buffer(r,64)))
want=[Polygon([(x,Y.H-y) for x,y in e['p']]) for e in D_ if e.get('l') in('EDGE','SLOTS') and e['t']=='LWPOLYLINE']; have=cut+[outer]+[g for r,a,g in holes if r.startswith(('HOLE','SLOT')) or r=='J3' and a.GetNumber()=='']; tr=STRtree(have); worst=0; un=0
for w in want:
    c=[have[i] for i in tr.query(w)]; e=min((max(w.exterior.hausdorff_distance(q.exterior),q.exterior.hausdorff_distance(w.exterior)) for q in c),default=99); worst=max(worst,e); un+=e>.02
ok('shape: %d cut lines and slots of panel.dxf are in the board, largest difference %.4f mm (limit 0.02)'%(len(want),worst),un==0); ok('nothing else is cut',len(have)==len(want),(len(have),len(want)))
bt=[xy(a.GetPosition()) for a in F['BITES'].Pads()]; ok('444 breaking holes',len(bt)==444)
mat=outer.difference(unary_union(cut)); ok('the panel is one piece',mat.geom_type=='Polygon')
n=collections.Counter(x for q in Y.P['bridges'] for x in q['between']); ok('each of the 57 pieces hangs on at least two bridges',len(Y.FIT)==57 and min(n[k] for k in Y.FIT)>=2,min(n[k] for k in Y.FIT))
par={k:k for k in n}
def root(k):
    while par[k]!=k: k=par[k]
    return k
for q in Y.P['bridges']: par[root(q['between'][0])]=root(q['between'][1])
ok('and all of them hang together',len({root(k) for k in Y.FIT})==1)
gap=min(math.dist(p,q)-.5 for i,p in enumerate(bt) for q in bt[:i]); ok('between two breaking holes at least 0.25 mm',gap>=.25,'%.3f'%gap)
# how much board there is really: across every row of breaking holes, and at the narrowest place of the whole panel
solid=mat.difference(unary_union([Point(p).buffer(.25,32) for p in bt])); left=[]
for q in Y.P['bridges']:
    for e in range(0,len(q['holes']),3):
        (ax,ay),(mx,my),(cx,cy)=[(x,Y.H-y) for x,y in q['holes'][e:e+3]]; l=math.hypot(cx-ax,cy-ay); tx,ty=(cx-ax)/l,(cy-ay)/l
        left.append((min(solid.intersection(LineString([(mx-ty*o-tx*1.15,my+tx*o-ty*1.15),(mx-ty*o+tx*1.15,my+tx*o+ty*1.15)])).length for o in [k*.05 for k in range(-12,13)]),q['between']))
ok('%d ends of bridges: at least 0.75 mm of board between the holes'%len(left),min(left)[0]>=.75,'%.2f %s'%min(left))
core=mat.buffer(-.5); ok('no piece hangs on less than 1 mm of board',core.geom_type=='Polygon' or sum(g.area>5 for g in core.geoms)==1)
for n_ in Y.FIT: g=Y.shape(n_).buffer(-.5); (g.geom_type=='Polygon' or sum(e.area>1 for e in g.geoms)==1) or ok('narrower than 1 mm: '+n_,False)
# ---- the 30 gold lines
pin=collections.defaultdict(list); [pin[a.GetNetname()].append((f.GetReference(),a.GetNumber())) for f in F.values() for a in f.Pads() if a.GetNetname()]
P=lambda r,n:[(*xy(a.GetPosition()),a.GetNetname()) for a in F[r].Pads() if a.GetNumber()==str(n)]; N=lambda r,*k:[P(r,q)[0][2] for q in k]
key=json.load(open('../data/keymap.json'))['inputs']; used=set(); bad=[]; via=collections.Counter(v.GetNetname() for v in b.GetTracks() if v.Type()==pcbnew.PCB_VIA_T); lay=collections.defaultdict(set); [lay[t.GetNetname()].add(t.GetLayer()) for t in b.GetTracks() if t.Type()!=pcbnew.PCB_VIA_T]
for i,k in enumerate(d.ORDER):
    a,c=d.nm(k),d.PO(d.nm(k)); s={r for r,_ in pin[a]}; e=[x for x in pin[c] if x[0][0]=='U']; m=key[i+1]
    if s!={f'SW{i+1}',f'BAR{i+1}',f'RN{(i+1)//4+1}'} or len(e)!=1 or e[0] in used or m['key']!=k or e[0]!=('U4' if m['chip']==0x20 else 'U5',str(d.PIN16[m['port']*8+m['bit']])): bad.append(k)
    used.update(e)
    if via[a] or via[c] or lay[a]!={pcbnew.F_Cu} or lay[c]!={pcbnew.F_Cu}: bad.append((k,'via'))
ok('30 lines: each from its own key, through its own bar and 1k, to its own input of the chips; all on the front, no via',not bad and len(used)==30,bad)
ok('order of the fan, from the left: '+' '.join(d.ORDER),d.ORDER==[*'QAZWSXEDCRFVTGBYHNUJMIK.OL-P','BACK','_'])
mk=[]
def poly(q,o=None):          # the polygon of a footprint is counted from the footprint
    ps=q.GetPolyShape(); f=lambda c:xy(c) if o is None else (T(c.x)+o[0],T(c.y)+o[1]); return [Polygon([f(ps.Outline(i).CPoint(k)) for k in range(ps.Outline(i).PointCount())]).buffer(0) for i in range(ps.OutlineCount())]
for q in b.GetDrawings():
    if q.GetLayer()==pcbnew.F_Mask and q.GetClass()=='PCB_SHAPE': mk+=poly(q)
for i in range(30): f=F[f'BAR{i+1}']; [mk.extend(poly(q,xy(f.GetPosition()))) for q in f.GraphicalItems() if q.GetLayer()==pcbnew.F_Mask]
op=unary_union(mk); far=Point(d.D(*d.FC)).buffer(12.5,64)
bars=unary_union([g.difference(far) for g in fx.BARS.values()]); lines=unary_union([LineString(p).buffer(w/2,cap_style=2) for p,w in [([d.D(*q) for q in L],w) for _,L,w in fx.MASKL]]); left=bars.union(lines).difference(op.buffer(.002)).area; ok('the gold of the fan and the curves lies open (no solder mask on it): %.3f mm2 covered'%left,left<.05)
gnd=unary_union([Y.put('deck',LineString(list(q.coords)).buffer(fx.RW/2)) for g in fx.RIMGOLD for q in (g.geoms if hasattr(g,'geoms') else [g])]); ok('bare GND is at least 5 mm away from the gold of the keys',gnd.distance(bars.union(lines))>=5,'%.1f'%gnd.distance(bars.union(lines)))
# ---- directions
p1,p2=P('SW1',1),P('SW1',2); ok('switches: the two upper contacts (1, 3 of the maker) are the key, the two lower (2, 4) are GND',all(P(f'SW{i}',1)[0][1]<P(f'SW{i}',2)[0][1] and P(f'SW{i}',2)[0][2]=='GND' for i in range(1,33)) and abs(p1[0][0]-p1[1][0])>7.9)
ok('lever switch: LEVER_SIDE and GND_SIDE, the same pair wise',{q[2] for q in P('SW33',1)}=={'LEVER_SIDE'} and {q[2] for q in P('SW33',2)}=={'GND_SIDE'})
u=lambda x,y:(x-82.2,420.31-y); a,c=u(*P('J2',1)[0][:2]),u(*P('J2',2)[0][:2]); inv=lambda x,y:__import__('numpy').linalg.inv(Y.FIT['sideL']['m'])@(__import__('numpy').array([x,Y.H-y])-Y.FIT['sideL']['t']); g,l=inv(*P('J3',1)[0][:2]),inv(*P('J3',2)[0][:2])
ok('lever tab: GND is the front half on the deck and on the side plate',a[1]<88<c[1] and g[0]<l[0] and N('J2',1,2)==['GND','K_LEVER'] and N('J3',1,2)==['GND_SIDE','LEVER_SIDE'])
q=[u(*P('J4',k)[0][:2]) for k in(1,40)]; mp=[u(*z[:2]) for z in P('J4','MP')]; ok('display connector: mouth to the back, its contact 1 on the right, so it carries contact 40 of the display',q[0][0]>q[1][0] and min(z[1] for z in mp)>q[0][1]+1)
L=lambda n:N('J4',41-n)[0]; ok('display: 9 MOSI, 10 CS, 11 SCK, 12 DC, 30 RESET, IM 0 1 1, 38 = light +, 34-37 = light -',[L(k) for k in(9,10,11,12,30,31,32,33,38,34,35,36,37,7,8,1,13,39)]==['LCD_MOSI','LCD_CS','LCD_SCK','LCD_DC','LCD_RST','GND','3V3','3V3','LCD_A','LCD_K','LCD_K','LCD_K','LCD_K','3V3','3V3','GND','GND','GND'])
v=[u(*P('J1',k)[0][:2]) for k in('A5','B5','A6','A7')]; ok('USB-C: mouth to the back, D+ on A6 B6, D- on A7 B7, 5.1k on each CC',max(z[1] for z in v)<128 and {z[2] for k in('A6','B6') for z in P('J1',k)}=={'USB_DP'} and {z[2] for k in('A7','B7') for z in P('J1',k)}=={'USB_DM'} and {N('R1',1)[0],N('R2',1)[0]}=={'CC1','CC2'} and N('R1',2)==N('R2',2)==['GND'])
ok('SMF5.0A: cathode (1) on 5V0. AP2112K: 1, 3 = 5V0, 2 = GND, 5 = 3V3. AO3400A: 1 gate, 2 GND, 3 light -',N('D1',1,2)==['5V0','GND'] and N('U2',1,2,3,5)==['5V0','GND','5V0','3V3'] and N('Q1',1,2,3)==['BL_G','GND','LCD_K'])
ok('MAX98357A: DIN 1, GAIN 2 on 5V0 (6 dB), SD 4, power 7 8, out 9 10, LRC 14, BCLK 16, GND 3 11 15 17',N('U6',1,2,3,4,7,8,9,10,11,14,15,16,17)==['I2S_DIN','5V0','GND','AMP_EN','5V0','5V0','SPK_P','SPK_N','GND','I2S_LRC','GND','I2S_BCLK','GND'])
ok('TCA9555: addresses 0x20 and 0x21, SCL 22, SDA 23, INT 1',N('U4',2,3,21)==['GND']*3 and N('U5',2,3,21)==['GND','GND','3V3'] and N('U4',22,23,1,24,12)==N('U5',22,23,1,24,12)==['I2C_SCL','I2C_SDA','KEY_INT','3V3','GND'])
res={}; [res.setdefault(frozenset(N(p['ref'],1,2)),[]).append(p['value']) for p in d.PARTS if p['kind']=='R']
ok('GPIO 45 is pulled down, GPIO 46 is free; I2C 4.7k, KEY_INT 10k up, AMP_EN 10k down',res[frozenset(('LCD_BL','GND'))]==['10k'] and frozenset(('LCD_BL','3V3')) not in res and res[frozenset(('I2C_SDA','3V3'))]==res[frozenset(('I2C_SCL','3V3'))]==['4.7k'] and res[frozenset(('KEY_INT','3V3'))]==['10k'] and res[frozenset(('AMP_EN','GND'))]==['10k'])
r=res[frozenset(('5V0','LCD_A'))]; i=(5.25-2.9)/(330/len(r)); ok('light of the display: %d x 330R, at most %.1f mA with 5.25 V and 2.9 V at the LEDs (limit 25)'%(len(r),i*1000),len(r)==3 and i<.025)
g3={41-int(k):n for k,n in ((a.GetNumber(),a.GetNetname()) for a in F['J4'].Pads()) if k.isdigit()}; ok('ESP32-S3: every pin as in design.py',all((P('U3',p)[0][2] or None)==d.GPIO[x] for p,x in d.S3PIN.items()))
# ---- places
dk=[Point(x,y) for x,y in bt if Y.put('deck',Y.shape('deck')).exterior.distance(Point(x,y))<.4]; m=min(((p.distance(Point(*xy(v.GetPosition()))),v.GetNetname()) for p in dk for v in b.GetTracks() if v.Type()==pcbnew.PCB_VIA_T)); ok('no via within 2 mm of a breaking hole of the deck',m[0]>=1.99,'%.2f'%m[0])
from place import uv; low=[(p['ref'],round(min(p2.distance(p['court']) for p2 in dk),1)) for p in d.PARTS if p['ref'] not in('SW33','J3','J2')]; x=min(low,key=lambda z:z[1]); ok('no part within 2 mm of a breaking hole of the deck',x[1]>=2,x)
wd=collections.defaultdict(lambda:collections.Counter()); [wd[t.GetNetname()].__setitem__(round(T(t.GetWidth()),2),wd[t.GetNetname()][round(T(t.GetWidth()),2)]+T(t.GetLength())) for t in b.GetTracks() if t.Type()!=pcbnew.PCB_VIA_T]
for n in('VBUS','5V0','3V3','SPK_P','SPK_N','LCD_A','LCD_K','USB_DP','USB_DM'): print('   ',n,{k:round(v,1) for k,v in sorted(wd[n].items())},'vias',via[n])
print('NG',ng); raise SystemExit(ng>0)
