# Puts every part in its place (with KiCad itself), so that pads, courtyards and overlaps are the real ones
import pcbnew, math, sys
from shapely.geometry import Polygon, Point, box
from shapely.ops import unary_union
import design as d, layout as Y
MM=lambda v:pcbnew.FromMM(float(v)); T=pcbnew.ToMM; LIBP='../lib/SignParts.pretty'
V=lambda x,y:pcbnew.VECTOR2I(MM(round(float(x),4)),MM(round(float(y),4)))
_b=pcbnew.BOARD(); _b.SetCopperLayerCount(2)
def poly(ps): return unary_union([Polygon([(T(ps.Outline(i).CPoint(k).x),T(ps.Outline(i).CPoint(k).y)) for k in range(ps.Outline(i).PointCount())]).buffer(0) for i in range(ps.OutlineCount())])
def load(name,pos,rot=0,side='F'):
    f=pcbnew.FootprintLoad(LIBP,name); _b.Add(f); f.SetPosition(V(*pos)); 
    if rot: f.SetOrientationDegrees(rot)
    if side=='B': f.Flip(V(*pos),False)
    return f
def pads(f):
    o=[]
    for a in f.Pads():
        ps=pcbnew.SHAPE_POLY_SET(); a.TransformShapeToPolygon(ps,pcbnew.F_Cu if a.IsOnLayer(pcbnew.F_Cu) else pcbnew.B_Cu,0,MM(.005))
        m=(1 if a.IsOnLayer(pcbnew.F_Cu) else 0)|(4 if a.IsOnLayer(pcbnew.B_Cu) else 0); p=a.GetPosition(); dr=a.GetDrillSize()
        k={pcbnew.PAD_ATTRIB_SMD:'smd',pcbnew.PAD_ATTRIB_PTH:'pth',pcbnew.PAD_ATTRIB_NPTH:'npth'}[a.GetAttribute()]
        o.append(dict(n=a.GetNumber(),t=k,mask=m,x=T(p.x),y=T(p.y),w=T(a.GetSize().x),h=T(a.GetSize().y),a=a.GetOrientation().AsDegrees(),shape=a.GetShape(),poly=poly(ps),drill=(T(dr.x),T(dr.y)),paste=a.IsOnLayer(pcbnew.F_Paste)))
    return o
def court(f,side='F'):
    f.BuildCourtyardCaches() if hasattr(f,'BuildCourtyardCaches') else None
    ps=f.GetPolyCourtyard(pcbnew.F_CrtYd if side=='F' else pcbnew.B_CrtYd) if hasattr(f,'GetPolyCourtyard') else f.GetCourtyard(pcbnew.F_CrtYd if side=='F' else pcbnew.B_CrtYd)
    return poly(ps) if ps.OutlineCount() else None
for p in d.PARTS:
    f=load(p['fp'].split(':')[1],p['pos'],p['rot'],p['side']); p['pads']=pads(f); c=court(f,p['side'])
    if p['kind']=='S3':                        # 無線は使わないので、標準の広い空き地はいらない。本体と足だけ
        u,v=d.S3; q=[d.D(u-13.4,v-9.8),d.D(u+13.1,v+9.8)]; c=box(min(q[0][0],q[1][0]),min(q[0][1],q[1][1]),max(q[0][0],q[1][0]),max(q[0][1],q[1][1]))
    p['court']=c if c is not None else unary_union([a['poly'] for a in p['pads']])
def uv(x,y): return x-82.2,420.31-y
if __name__=='__main__':
    err=[]; deck=Y.put('deck',Y.shape('deck')); side=Y.put('sideL',Y.shape('sideL'))
    for i,a in enumerate(d.PARTS):
        bd=side if a['ref'] in('SW33','J3') else deck; c=a['court']; ctr=tuple(round(v,2) for v in uv(*a['pos']))
        if a['kind'] not in('USB','TAB','SLOT') and not bd.buffer(-.3).contains(c): err.append(('edge or hole',a['ref'],a['value'],ctr,round(c.difference(bd.buffer(-.3)).area,2)))
        for b in d.PARTS[i+1:]:
            if a['side']==b['side'] and c.intersection(b['court']).area>.002: err.append(('overlap',a['ref'],a['value'],ctr,b['ref'],b['value'],tuple(round(v,2) for v in uv(*b['pos'])),[round(v,2) for v in c.intersection(b['court']).bounds]))
            for p,q in((a,b),(b,a)):
                for k in p['pads']:
                    if k['t']!='smd' and p['side']!=q['side'] and k['poly'].buffer(.2).intersects(q['court']): err.append(('leg',p['ref'],k['n'],q['ref'],q['value']))
        # 紙の板のすぐ下（v 121 から 126、中央の 42 mm を除く）には、部品もはんだも置かない
        for k in a['pads']:
            u0,v1=uv(*k['poly'].bounds[:2]); u1,v0=uv(*k['poly'].bounds[2:])
            if a['kind'] not in('SLOT',) and a['ref'] not in('SW33',) and v0<126 and v1>121 and (u1>21 or u0<-21) and k['t']!='npth' and (k['mask']&1): err.append(('under the paper',a['ref'],a['value'],k['n'],round(v0,2),round(v1,2)))
    print('parts',len(d.PARTS),'problems',len(err)); [print('  ',e) for e in err[:50]]
