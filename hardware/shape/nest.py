"""One panel for all 57 pieces + the leftover frame."""
from parts import *
from shapely.affinity import rotate,translate,scale
import json,sys
GAPR=1.6
def pc(n): return PIECES[n]['poly']
PL=[]   # name, polygon on the panel, (dx,dy,rot,mirror)
def put(n,x,y,rot=0,mir=False,poly=None,at='bl'):
    p=poly if poly is not None else pc(n)
    q=scale(p,-1,1,origin=(0,0)) if mir else p
    q=rotate(q,rot,origin=(0,0)); b=q.bounds; q=translate(q,x-b[0],y-b[1]); PL.append((n,q)); return q.bounds
R0=5+GAPR       # 5 mm rail
g=GAPR+.4
# column 1: everything that runs from side to side
y=R0; x=R0
for n in('deck','back','apron','ruler','slat1','slat2','slat3','slat4','slat5'):
    b=put(n,x,y); y=b[3]+g
yp=y; b=put('paper',x,y); H1=b[3]
cx=x+(b[2]-b[0])/2; 
# knob discs in the free corners beside the sheet
for k,(n) in enumerate(('knobR1','knobR2','knobR3','knobL1','knobL2','knobL3')[:4]):
    sx=x+1+2.2 if k<2 else cx+PW/2+g; put(n,sx,yp+LOWH+g+(k%2)*(28.8+g))
X2=x+(b[2]-b[0])+GAPR+.1
# column 2 (at most 83.5 wide): the sides head to tail, the key tops, the small round ones
b1=put('sideL',X2,R0,rot=90,mir=True)
SR=pc('sideR'); best=None
for ro in(90,270):
    q=rotate(SR,ro,origin=(0,0)); bb=q.bounds
    for sh in np.arange(0,250-R0-X2-(bb[2]-bb[0])+.01,.5):
        lo,hi=0,150
        for _ in range(16):
            m=(lo+hi)/2; t=translate(q,X2-bb[0]+sh,R0-bb[1]+m)
            if t.distance(PL[-1][1])>=g: hi=m
            else: lo=m
        if best is None or hi<best[0]: best=(hi,sh,ro)
hi,sh,ro=best; q=rotate(SR,ro,origin=(0,0)); bb=q.bounds; t=translate(q,X2-bb[0]+sh,R0-bb[1]+hi+.05); PL.append(('sideR',t)); y2=t.bounds[3]+g
KY=y2+66.2; KX=X2+45.5+6      # key tops turned a quarter: u runs up the panel, v runs to the left
def turn(p,u,v): return translate(rotate(p,90,origin=(0,0)),KX-v,KY+u)
for k in keys(): PL.append(('key'+k['ch'],turn(pc('key'+k['ch']),k['u'],k['v'])))
PL.append(('space',turn(pc('space'),0,SPACE_V)))
kr=KX-(SPACE_V-4)+g; yy=y2
for n in('knobL2','knobL3'): b=put(n,kr,yy); yy=b[3]+g
for n in('spoolL2','spoolR2','spoolL1'): b=put(n,kr+3,yy); yy=b[3]+g
yl=max(yy,KY+66.2+g)
yp2=H1+g; b=put('lever',x+4,yp2,rot=0,mir=True)
b=put('paddle',b[2]+g,yp2+12); b=put('spoolR1',b[2]+g,yp2+12); b=put('spoolL3',b[2]+g,yp2+14); b=put('spoolR3',b[2]+g,yp2+14)
allp=unary_union([q for _,q in PL]); W_=250.0; H_=allp.bounds[3]+R0
bad=[(a[0],b[0],round(a[1].distance(b[1]),2)) for i,a in enumerate(PL) for b in PL[:i] if a[1].distance(b[1])<GAPR-1e-6]
if __name__=='__main__':
    print('col1 top',round(H1,1),'col2 top',round(max(q.bounds[3] for n,q in PL if q.bounds[0]>=X2-1),1),'right edge',round(allp.bounds[2],1)); print('pieces',len(PL),len(set(n for n,_ in PL)),'panel',round(W_,1),'x',round(H_,1),'too close',bad[:6], 'use',round(allp.area/(W_*H_)*100),'%')
