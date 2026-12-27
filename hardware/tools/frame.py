# the frame that is thrown away: three marks for the machine, four tooling holes, words that help to put it together, the place for the order number
free=box(0,0,Y.W,Y.H).difference(unary_union([Polygon([(x,Y.H-y) for x,y in e['p']]) for e in D_ if e.get('l')=='EDGE' and e['t']=='LWPOLYLINE' and Polygon(e['p']).area<9e4])).difference(unary_union([Y.put(n,Y.shape(n)).buffer(1.7) for n in Y.FIT]))
for x,y in((3.2,40.0),(246.8,40.0),(3.2,Y.H-8.0),(246.8,Y.H-8.0)):
    assert free.contains(Point(x,y).buffer(1.5+.6)),('tooling',x,y,free.distance(Point(x,y))); fpt('Tooling_3mm',(x,y),ref=f'TOOL{(nh:=nh+1)}',art_=True)
FI=[(2.6,3.4),(247.4,3.4),(2.6,Y.H-3.0)]
for i,(x,y) in enumerate(FI): assert free.contains(Point(x,y).buffer(1.5)),('mark',x,y); f=fpt('Fiducial_1mm_Mask2mm',(x,y),ref=f'FID{i+1}',art_=True)
for i,(x,y,s) in enumerate(d.FID): fpt('Fiducial_1mm_Mask2mm',(x,y),ref=f'FID{i+4}',art_=True)
FT=[]
def ftext(t,x,y,mm,f='bold',r=0,side='F'):
    g=art.text(t,f,mm); g=art.affinity.scale(g,1 if side=='F' else -1,-1,origin=(0,0)); g=art.at(g,x,y,r); bad=g.difference(free.buffer(-.4)).area
    if bad>0: print('text off the frame',t,round(bad,2),[round(v,1) for v in g.bounds])
    FT.append(g); return g
exec(open('frame_words.py').read())
print('frame print',geo(unary_union(FT),FS))
t=pcbnew.PCB_TEXT(b); t.SetText('WayWayWay'); t.SetLayer(FS); t.SetTextSize(VECTOR2I(MM(1.5),MM(1.5))); t.SetTextThickness(MM(.2)); t.SetPosition(V(*ORDERNO)); b.Add(t)
