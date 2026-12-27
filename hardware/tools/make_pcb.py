# Builds the KiCad 7 board: one panel of 250 x 421.51 mm, two layers, 57 pieces, held by 115 bridges
import sys, json, math, os, pcbnew
from pcbnew import ToMM, VECTOR2I
import design as d, place, fixed as fx, layout as Y, art
from shapely.geometry import Polygon, box, Point, LineString
from shapely.ops import unary_union
OUT='../'; NAME=d.NAME; rec=json.load(open(OUT+'symbol_records.json')); MM=lambda v:pcbnew.FromMM(float(v)); OX,OY=20.0,20.0
def V(x,y): return VECTOR2I(MM(round(float(OX+x),4)),MM(round(float(OY+y),4)))
F,B=pcbnew.F_Cu,pcbnew.B_Cu; FS,BS,FM,BM=pcbnew.F_SilkS,pcbnew.B_SilkS,pcbnew.F_Mask,pcbnew.B_Mask; E=pcbnew.Edge_Cuts
b=pcbnew.BOARD(); b.SetCopperLayerCount(2)
ds=b.GetDesignSettings(); ds.SetBoardThickness(MM(1.6)); ds.SetAuxOrigin(V(0,Y.H)); ds.SetGridOrigin(V(0,Y.H)); ds.m_TrackMinWidth=MM(.15); ds.m_ViasMinSize=MM(.6); ds.m_MinThroughDrill=MM(.2); ds.m_MinClearance=MM(.15); ds.m_CopperEdgeClearance=MM(.3); ds.m_HoleToHoleMin=MM(.25); ds.m_SilkClearance=0; ds.m_NetSettings.m_DefaultNetClass.SetClearance(MM(.15)); ds.m_HoleClearance=MM(.18); ds.m_MinResolvedSpokes=1
nets={}
def net(n):
    if n not in nets: i=pcbnew.NETINFO_ITEM(b,n); b.Add(i); nets[n]=i
    return nets[n]
LIB=OUT+'lib/SignParts.pretty'
def fpt(name,pos,rot=0,side='F',ref='',hidden=True,art_=False):
    f=pcbnew.FootprintLoad(LIB,name); f.SetFPID(pcbnew.LIB_ID('SignParts',name)); f.SetReference(ref); b.Add(f); f.SetPosition(V(*pos))
    if rot: f.SetOrientationDegrees(rot)
    if side=='B': f.Flip(V(*pos),False)
    f.Reference().SetVisible(False); f.Value().SetVisible(False)
    if art_: f.SetAttributes(f.GetAttributes()|pcbnew.FP_BOARD_ONLY|pcbnew.FP_EXCLUDE_FROM_BOM|pcbnew.FP_EXCLUDE_FROM_POS_FILES)
    return f
for p in d.PARTS:
    f=fpt(p['fp'].split(':')[1],p['pos'],p['rot'],p['side'],p['ref']); f.SetValue(p['value']); r=rec[p['ref']]; f.SetPath(pcbnew.KIID_PATH('/'+r['sheet']+'/'+r['sym'])); f.SetProperty('Sheetname',r['sheetname']); f.SetProperty('Sheetfile',r['sheetfile'])
    if p['mpn']: f.SetProperty('MPN',p['mpn'])
    if p['nobom']: f.SetAttributes(f.GetAttributes()|pcbnew.FP_EXCLUDE_FROM_BOM|pcbnew.FP_EXCLUDE_FROM_POS_FILES)
    for a in f.Pads():
        n=p['pins'].get(a.GetNumber())
        if n: a.SetNet(net(n))
    if p['kind'] in('TAB','SLOT'): f.SetValue(p['value'])
# ---- 扇の棒：キーの線の一部
for s,k in enumerate(d.ORDER):
    f=fpt(f'Type_Bar_{s+1:02d}',d.D(*d.FC),0,ref=f'BAR{s+1}',art_=True); f.SetValue(k); [a.SetNet(net(d.nm(k))) for a in f.Pads()]
# ---- 耳と、耳の通る穴。どこにもつながない金
TABS=[]; nt=0
for s in Y.G['side_slots']:
    n=s['for_piece']; o=Y.G['pieces'][n]['outline']; w=s['tab_width']
    ys=sorted({round(q[1],3) for q in o if q[0]>74}); pr=[(ys[i],ys[i+1]) for i in range(0,len(ys),2)]; k=min(pr,key=lambda q:abs(q[1]-q[0]-w)) if n!='deck' else next(q for q in pr if abs(q[1]-q[0]-w)<.01)
    v=(k[0]+k[1])/2
    for x,r in((-73.1,0),(73.1,180)):
        if n=='deck' and w==12 and x<0: continue
        fpt(f'Tab_{w:g}mm',Y.at(n,x,v),r,ref=f'TAB{(nt:=nt+1)}',art_=True)
    a=math.radians(s['angle_deg'])
    for sd in('sideL','sideR'):
        if sd=='sideL' and n=='deck' and w==12: continue
        fpt(f'Slot_{w:g}mm',Y.at(sd,s['y'],s['z']),d.pdir(sd,math.cos(a),math.sin(a)),ref=f'SLOT{(nt:=nt+1)}',art_=True)
# ---- 外形：DXF の削る線。丸い穴はドリルにする
def dxf(p):
    L=open(p).read().split('\n'); o=[]; c=None
    for k,v in ((L[i].strip(),L[i+1].strip()) for i in range(0,len(L)-1,2)):
        if k=='0': c={'t':v,'p':[]}; o.append(c)
        elif c is not None:
            if k=='8': c['l']=v
            elif k=='10': c['p'].append([float(v),0.])
            elif k=='20' and c['p']: c['p'][-1][1]=float(v)
            elif k=='40': c['r']=float(v)
    return o
D_=dxf('../data/panel.dxf'); nl=nh=0
def shp(layer,w,kind): s=pcbnew.PCB_SHAPE(b); s.SetLayer(layer); s.SetWidth(MM(w)); s.SetShape(kind); return s
def ring(pts,layer=E,w=.1):
    p=[]
    for q in (V(*q) for q in pts):
        if not p or math.hypot(q.x-p[-1].x,q.y-p[-1].y)>=MM(.012): p.append(q)
    while math.hypot(p[0].x-p[-1].x,p[0].y-p[-1].y)<MM(.012): p.pop()
    for a,c in zip(p,p[1:]+p[:1]): s=shp(layer,w,pcbnew.SHAPE_T_SEGMENT); s.SetStart(a); s.SetEnd(c); b.Add(s)
for e in D_:
    if e.get('l')=='EDGE' and e['t']=='LWPOLYLINE' or e.get('l')=='SLOTS' and e['t']=='LWPOLYLINE':
        g=Polygon([(x,Y.H-y) for x,y in e['p']]); x0,y0,x1,y1=g.bounds; w,h=x1-x0,y1-y0; round_=abs(w-h)<.06 and abs(g.area-math.pi*w*w/4)<.03*g.area and w<6.3
        if round_: dia=min((1.5,3.2,4.6,6.1),key=lambda q:abs(q-max(w,h))); assert abs(dia-max(w,h))<.03,(w,h); fpt(f'Hole_{dia:g}mm',((x0+x1)/2,(y0+y1)/2),ref=f'HOLE{(nh:=nh+1)}',art_=True)
        elif e['l']=='EDGE': ring(list(g.simplify(.003).exterior.coords)[:-1]); nl+=1
fpt('Bites',(0,0),ref='BITES',art_=True); print('cut lines',nl,'round holes',nh)
# ---- 線とビア
J=json.load(open('route_best.json')); names=J['names']; LY={0:F,2:B}; ox,oy=J['ox'],J['oy']; cnt=0; vias=[]; TR=[]
def track(n,l,x0,y0,x1,y1,w):
    global cnt
    if math.dist((x0,y0),(x1,y1))<.004: return
    t=pcbnew.PCB_TRACK(b); t.SetStart(V(x0,y0)); t.SetEnd(V(x1,y1)); t.SetWidth(MM(w)); t.SetLayer(LY[l]); t.SetNet(net(n)); b.Add(t); cnt+=1; TR.append((x0,y0,x1,y1))
for l in open('route_best.txt'):
    a=l.split(); n=names[int(a[1])]
    if a[0]=='S': x0,y0,x1,y1,w=map(float,a[2:7]); track(n,int(a[7]),x0+ox,y0+oy,x1+ox,y1+oy,w)
    else: vias.append((float(a[2])+ox,float(a[3])+oy,n))
for n,l,x0,y0,x1,y1,w in fx.SEG+J['bus']: track(n,l,x0,y0,x1,y1,w)
vias+=[(x,y,n) for n,x,y in fx.VIA]
# ---- 本体のベタ：裏は全面 GND。表は、扇とキーのまわりを除いて GND
deck=Y.put('deck',Y.shape('deck')); body=box(*d.D(-73.1,134),*d.D(73.1,5.4)).buffer(-.5)
fan=unary_union([g.buffer(2.0) for g in fx.BARS.values()]+[LineString([d.D(*p) for p in L]).buffer(1.6) for L in fx.LINES.values()]+[box(*d.D(-11.2,103),*d.D(11.2,84))]+[p['court'].buffer(1.2) for p in d.PARTS if p['kind']=='SW' and p['ref']!='SW33'])
fan=fan.buffer(4).buffer(-4); fan=Polygon(fan.exterior) if fan.geom_type=='Polygon' else fan
front=body.difference(fan).buffer(-1.0).buffer(1.0)
import numpy as np; EN=np.array([(t_[i],t_[i+1]) for t_ in TR for i in(0,2)]); inside=front.buffer(-.6); free_=lambda x,y:np.abs(EN-(x,y)).max(1).min()>.02 and not inside.contains(Point(x,y))
seen=set(); nv=0
for x,y,n in vias:
    k=(round(x,2),round(y,2))
    if k in seen or n=='GND' and free_(x,y): continue      # 表にベタの無い所の、つなぐ物の無いビアは要らない
    seen.add(k)
    v=pcbnew.PCB_VIA(b); v.SetPosition(V(x,y)); v.SetDrill(MM(.3)); v.SetWidth(MM(.6)); v.SetNet(net(n)); b.Add(v); nv+=1
print('tracks',cnt,'vias',nv)
def zone(layer,n,g,clr=.2):
    for q in (g.geoms if hasattr(g,'geoms') else [g]):
        if q.area<4: continue
        z=pcbnew.ZONE(b); z.SetLayer(layer); z.SetNet(net(n)); o=z.Outline(); o.NewOutline()
        for x,y in list(q.simplify(.02).exterior.coords)[:-1]: c=V(x,y); o.Append(c.x,c.y)
        for h in q.interiors:
            hi=o.NewHole()
            for x,y in list(h.simplify(.02).coords)[:-1]: c=V(x,y); o.Append(c.x,c.y,0,hi)
        z.SetLocalClearance(MM(clr)); z.SetMinThickness(MM(.25)); z.SetThermalReliefGap(MM(.2)); z.SetThermalReliefSpokeWidth(MM(.4)); z.SetPadConnection(pcbnew.ZONE_CONNECTION_THT_THERMAL); z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS); b.Add(z)
zone(B,'GND',body); zone(F,'GND',front)
# ---- 左の側板の中：レバーの 2 本（裏）
exec(open('lever.py').read())
# ---- 金と印刷
def geo(g,layer):
    n=0
    for g_ in (g.geoms if hasattr(g,'geoms') else [g]):
        if g_.is_empty or g_.geom_type!='Polygon' or g_.area<.004: continue
        ps=pcbnew.SHAPE_POLY_SET(); ps.NewOutline(); [ps.Append(MM(round(OX+x,4)),MM(round(OY+y,4))) for x,y in list(g_.exterior.coords)[:-1]]
        for h in g_.interiors: hi=ps.NewHole(0); [ps.Append(MM(round(OX+x,4)),MM(round(OY+y,4)),0,hi) for x,y in list(h.coords)[:-1]]
        ps.Fracture(pcbnew.SHAPE_POLY_SET.PM_FAST)
        for i in range(ps.OutlineCount()): one=pcbnew.SHAPE_POLY_SET(); one.AddOutline(ps.Outline(i)); s=shp(layer,0,pcbnew.SHAPE_T_POLY); s.SetFilled(True); s.SetPolyShape(one); b.Add(s); n+=1
    return n
sm=lambda g:g.simplify(.006)
print('gold',geo(sm(art.G_['F']),F),geo(sm(art.G_['F'].buffer(.05)),FM),geo(sm(art.G_['B']),B),geo(sm(art.G_['B'].buffer(.05)),BM),'openings',geo(sm(unary_union(art.MASKONLY)),FM),'print',geo(sm(art.SILK_['F']),FS),geo(sm(art.SILK_['B']),BS))
exec(open('frame.py').read())
b.Save(OUT+NAME+'.kicad_pcb'); print('saved')
