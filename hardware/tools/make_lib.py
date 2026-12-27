# Symbols and footprints. The standard ones are copied too, so they look the same in every version of KiCad. スイッチ、つまみ、扇の棒、耳と穴の足形は自作
import os, shutil, copy, math, uuid, random
from sexp import *
import libinfo, design as d, layout as Y
OUT='../lib/'; PT=OUT+'SignParts.pretty/'; shutil.rmtree(PT,ignore_errors=True); os.makedirs(PT); S=Sym; N='from_my_earlier_boards/'
_R=random.Random(30); U=lambda:str(uuid.UUID(int=_R.getrandbits(128),version=4)); G=2.54
own=[]
for l,n in d.SRC_SYM:
    q=copy.deepcopy(libinfo.resolve(l,n))
    for p in find(q,'property'):
        if p[1]=='Footprint' and p[2]: p[2]='SignParts:'+p[2].split(':')[-1]
    if n=='MAX98357A':                    # its thermal pad has no type in the standard symbol, and KiCad warns about that
        def fix(x):
            for e in x:
                if isinstance(e,list) and e: (e.__setitem__(1,S('passive')) if e[0]=='pin' and str(e[1])=='unspecified' else fix(e))
        fix(q)
    own.append(q)
open(OUT+'SignParts.kicad_sym','w').write(dump([S('kicad_symbol_lib'),[S('version'),S('20220914')],[S('generator'),S('kicad_symbol_editor')],*own])+'\n')
ismodel=lambda x:isinstance(x,list) and x and x[0]=='model'
def take(l,n,new=None,nosilk=True,src=None,descr=None,mod=None):
    q=parse(open(src or f'/usr/share/kicad/footprints/{l}.pretty/{n}.kicad_mod').read())[0]; q[1]=new or n
    if nosilk: q=[x for x in q if not(isinstance(x,list) and x and str(x[0]).startswith('fp_') and x[0]!='fp_text' and find1(x,'layer')[1]=='F.SilkS')]
    q=[x for x in q if not(isinstance(x,list) and x and x[0]=='zone')]
    if descr: find1(q,'descr')[1]=descr
    if mod: q=mod(q) or q
    open(PT+(new or n)+'.kicad_mod','w').write(dump(q)+'\n')
ln=lambda x1,y1,x2,y2,ly,w:[S('fp_line'),[S('start'),x1,y1],[S('end'),x2,y2],[S('stroke'),[S('width'),w],[S('type'),S('solid')]],[S('layer'),ly],[S('tstamp'),S(U())]]
rect=lambda x0,y0,x1,y1,ly,w:[ln(*a,ly,w) for a in ((x0,y0,x1,y0),(x1,y0,x1,y1),(x1,y1,x0,y1),(x0,y1,x0,y0))]
tx=lambda k,v,x,y,s=1:[S('fp_text'),S(k),v,[S('at'),x,y],[S('layer'),'F.Fab'],[S('effects'),[S('font'),[S('size'),s,s],[S('thickness'),s*.15]]],[S('tstamp'),S(U())]]
def pad(n,t,shape,x,y,w,h,layers,drill=None,extra=()): return [S('pad'),n,S(t),S(shape),[S('at'),x,y],[S('size'),w,h]]+([[S('drill'),*drill]] if drill else [])+[[S('layers'),*layers],*extra,[S('tstamp'),S(U())]]
FCM,BCM=('F.Cu','F.Mask'),('B.Cu','B.Mask')
def fp(n,desc,body,attr=('smd',)): open(PT+n+'.kicad_mod','w').write(dump([S('footprint'),n,[S('version'),S('20221018')],[S('generator'),S('pcbnew')],[S('layer'),'F.Cu'],[S('descr'),desc],[S('attr'),*[S(a) for a in attr]],tx('reference','REF**',0,-1.2),tx('value',n,0,1.2),*body])+'\n')
HAND=('exclude_from_pos_files','exclude_from_bom'); ART=('board_only','exclude_from_pos_files','exclude_from_bom')
own3d=lambda n:[S('model'),'${KIPRJMOD}/lib/SignParts.3dshapes/'+n+'.wrl',[S('offset'),[S('xyz'),0,0,0]],[S('scale'),[S('xyz'),1,1,1]],[S('rotate'),[S('xyz'),0,0,0]]]
def switch():      # Wuerth 430182095816 の図面（Rev 002.002）の推奨パッド。1 と 3、2 と 4 が中でつながっている
    take('Button_Switch_SMD','SW_Push_1P1T_NO_6x6mm_H9.5mm',new='SW_Wuerth_430182095816',descr='Wuerth 430182095816, 6 x 6 mm, height 9.5 mm. Pads 1.55 x 1.3 mm at +-3.975, +-2.25. Upper pair = contacts 1 and 3 of the maker (joined inside) = pad 1, lower pair = contacts 2 and 4 = pad 2',mod=lambda q:[x for x in q if not ismodel(x)]+[own3d('SW_Wuerth_430182095816')])
def lug(x):         # 2 本の固定の足。めっきの穴にして、はんだで支える（どこにもつながない）
    if isinstance(x,list) and x and x[0]=='pad' and x[2]=='np_thru_hole': x=copy.deepcopy(x); x[2]=S('thru_hole'); find1(x,'size')[1:]=[3.4,3.4]; find1(x,'layers')[1:]=['*.Cu','*.Mask']
    return x
def pot():
    take('Potentiometer_THT','Potentiometer_Bourns_PTV09A-1_Single_Vertical',new='Bourns_PTV09A-4',mod=lambda q:[lug(x) for x in q if not ismodel(x)]+[own3d('Bourns_PTV09A-4015F')])
def custom(n,x,y,pts,layers,anchor=.3): return pad(n,'smd','custom',x,y,anchor,anchor,layers,extra=([S('options'),[S('clearance'),S('outline')],[S('anchor'),S('circle')]],[S('primitives'),[S('gr_poly'),[S('pts'),*[[S('xy'),round(a-x,4),round(b-y,4)] for a,b in pts]],[S('width'),0],[S('fill'),S('yes')]]]))
def tab_lever():   # 本体の左の耳（v=88、幅 12）：手前の半分が GND、奥の半分がレバー。はんだで側板の穴の金とつなぐ
    b=[]
    for n,s in(('1',1),('2',-1)):
        for ly in(FCM,BCM): b.append(pad(n,'smd','rect',-.65,s*3.4,3.1,4.6,ly))
        b.append(pad(n,'thru_hole','circle',1.3,s*3.4,.7,.7,('*.Cu',),(.3,)))
    fp('Tab_Lever','Tab of the deck, 12 mm wide: 1 = GND (front half), 2 = lever (back half), 2.2 mm apart, gold on both sides',b+rect(-2.5,-6,2,6,'F.Fab',.1),HAND)
LLEN,LW=d.SLOTL[3],d.SLOTL[4]
def slot_lever():  # 側板の、耳が通る穴。めっき無し。両端に別々の金
    from shapely.geometry import LineString, box
    c=(LLEN-LW)/2; hole=LineString([(-c,0),(c,0)]).buffer(LW/2+.36,24); out=LineString([(-c,0),(c,0)]).buffer(LW/2+1.7,24); b=[pad('','np_thru_hole','oval',0,0,LLEN,LW,('*.Cu','*.Mask'),(S('oval'),LLEN,LW))]
    for n,s in(('1',-1),('2',1)):
        g=out.difference(hole).intersection(box(1.2,-5,20,5) if s>0 else box(-20,-5,-1.2,5)); p=[(round(x,3),round(y,3)) for x,y in list(g.simplify(.004).exterior.coords)[:-1]]; ax=s*(LLEN/2+1.0)
        for ly in(FCM,BCM): b.append(custom(n,ax,0,p,ly))
        b.append(pad(n,'thru_hole','circle',ax,0,.7,.7,('*.Cu',),(.3,)))
    fp('Slot_Lever','Slot of the left side plate for the lever tab, no copper inside. 1 = GND, 2 = lever, 2.4 mm apart, gold on both sides',b,HAND)
def spk():
    b=[pad('1','smd','roundrect',-2,0,2.4,3.2,FCM,extra=([S('roundrect_rratio'),.2],)),pad('2','smd','roundrect',2,0,2.4,3.2,FCM,extra=([S('roundrect_rratio'),.2],))]
    fp('Speaker_Pads','Two pads for the wires of the speaker Same Sky CMS-28528N-L152. 1 = red (+), 2 = black (-)',b+rect(-3.6,-2,3.6,2,'F.CrtYd',.05),HAND)
OWN={'SW_Wuerth_430182095816':switch,'Bourns_PTV09A-4':pot,'Tab_Lever':tab_lever,'Slot_Lever':slot_lever,'Speaker_Pads':spk,'ESP32-S3-WROOM-1_no_radio':lambda:take('','ESP32-S3-WROOM-1_no_radio',src=N+'ESP32-S3-WROOM-1_no_radio.kicad_mod')}
for f in d.SRC_FP:
    l,n=f.split(':')
    if l=='SignParts': OWN[n]()
    else: take(l,n)
# ---- 板だけの足形（回路図には無い）
def bar(i,deg):    # 活字の棒：半径 9 から 36。レジストは 12.4 から外だけ開ける。角度ごとに 1 つずつ
    from shapely.geometry import Polygon, Point; from shapely import affinity
    w=lambda r:(.42+(1.9-.42)*(r-d.FR0)/(d.FR1-d.FR0))/2; tip=affinity.rotate(Point(0,d.FR1),-deg,origin=(0,0))
    q=lambda r0,m,rr:[(round(x,3),round(y,3)) for x,y in list(affinity.rotate(Polygon([(-w(r0)-m,r0),(w(r0)+m,r0),(w(d.FR1)+m,d.FR1),(-w(d.FR1)-m,d.FR1)]).union(Point(0,d.FR1).buffer(rr+m,16)).simplify(.003),-deg,origin=(0,0)).exterior.coords)[:-1]]
    b=[custom('1',round(tip.x,3),round(tip.y,3),q(d.FR0,0,1.25),('F.Cu',),1.0),[S('fp_poly'),[S('pts'),*[[S('xy'),x,y] for x,y in q(12.4,.05,1.25)]],[S('stroke'),[S('width'),0],[S('type'),S('solid')]],[S('fill'),S('solid')],[S('layer'),'F.Mask'],[S('tstamp'),S(U())]]]
    fp(f'Type_Bar_{i:02d}',f'Gold bar no. {i} of the fan, 27 mm long, 0.42 to 1.9 mm wide, turned by {deg:.1f} degrees. Origin = centre of the fan. Part of the wire of a key',b,ART)
for i in range(30): bar(i+1,math.degrees(d.ang(i)))
TABS=sorted({s['tab_width'] for s in Y.G['side_slots']})
for w in TABS:
    b=[pad('','smd','rect',-.65,0,3.1,round(w-.6,2),ly) for ly in(FCM,BCM)]; fp(f'Tab_{w:g}mm',f'Gold on both sides of a tab, {w:g} mm wide. Not connected, only for soldering',b,ART)
    l=round(w+1.3,2); fp(f'Slot_{w:g}mm',f'Plated slot of 1.9 x {l:g} mm for a tab of {w:g} mm. Not connected, only for soldering',[pad('','thru_hole','oval',0,0,l+1.4,3.3,('*.Cu','*.Mask'),(S('oval'),l,1.9))],ART)
def hole(n,dia,desc): fp(n,desc,[pad('','np_thru_hole','circle',0,0,dia,dia,('*.Cu','*.Mask'),(dia,))],ART)
for dia in(1.5,3.2,4.6,6.1): hole(f'Hole_{dia:g}mm',dia,f'Hole of {dia:g} mm without copper')
hole('Tooling_3mm',3.0,'Tooling hole on the frame')
fp('Bites',f'{444} holes of 0.5 mm where the pieces break apart: three on the edge of each piece at each of the 115 bridges',[pad('','np_thru_hole','circle',round(x,3),round(Y.H-y,3),.5,.5,('*.Cu','*.Mask'),(.5,)) for b_ in Y.P['bridges'] for x,y in b_['holes']],ART)
open('../sym-lib-table','w').write('(sym_lib_table\n  (version 7)\n  (lib (name "SignParts")(type "KiCad")(uri "${KIPRJMOD}/lib/SignParts.kicad_sym")(options "")(descr "%s"))\n)\n'%d.TITLE)
open('../fp-lib-table','w').write('(fp_lib_table\n  (version 7)\n  (lib (name "SignParts")(type "KiCad")(uri "${KIPRJMOD}/lib/SignParts.pretty")(options "")(descr "%s"))\n)\n'%d.TITLE)
print(len(os.listdir(PT)),'footprints',len(own),'symbols')
