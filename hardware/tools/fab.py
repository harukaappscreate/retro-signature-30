# Files for the factory: Gerber, drill, positions, parts list
import subprocess,os,csv,shutil,glob,zipfile
from collections import OrderedDict
import design as d
P='../'; N=d.NAME; O=P+'manufacturing/'; shutil.rmtree(O,ignore_errors=True); os.makedirs(O+'gerber')
r=lambda *a:subprocess.run(['kicad-cli',*a],capture_output=True,text=True)
r('pcb','export','gerbers',P+N+'.kicad_pcb','-o',O+'gerber/','-l','F.Cu,B.Cu,F.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts','--use-drill-file-origin')
r('pcb','export','drill',P+N+'.kicad_pcb','-o',O+'gerber/','--format','excellon','--excellon-separate-th','--drill-origin','plot','--generate-map','--map-format','gerberx2')
r('pcb','export','pos',P+N+'.kicad_pcb','-o',O+N+'_positions.csv','--format','csv','--units','mm','--side','front','--use-drill-file-origin')
NOTES={'SW_Wuerth_430182095816':'33 pieces: 32 on the deck, 1 on the left side plate (SW33). If it cannot be bought: C&K PTS645SK95SMTR92 LFS, same size and height, harder to press','Bourns_PTV09A-4':'Through-hole, on the front. The shaft must be 15 mm (4015F), a longer one touches the platen','Omron_XF2M-4015-1A_1x40-1MP_P0.5mm_Horizontal':'For the display NHD-2.8-240320AF-CSXP-F, which is put in by hand'}
SRC={q['MPN']:q['Shop']+' '+q['Link'] for q in csv.DictReader(open('sources.csv'))}
MAKER={'4301820':'Wuerth Elektronik','USB4105':'GCT','RC0603':'YAGEO','CC0805':'YAGEO','YC124':'YAGEO','USBLC6':'STMicroelectronics','MF-MSMF':'Bourns','PTV09A':'Bourns','SMF5':'Littelfuse','CL10':'Samsung Electro-Mechanics','AP2112':'Diodes Incorporated','ESP32':'Espressif','C0603C':'KEMET','TL3342':'E-Switch','TCA9555':'Texas Instruments','MAX98357':'Analog Devices','XF2M':'Omron','AO3400':'Alpha & Omega Semiconductor'}
g=OrderedDict()
for p in d.PARTS:
    if not p['nobom']: g.setdefault(('switch' if p['kind'] in('SW','TACT') else p['value'],p['fp'].split(':')[-1],p['mpn']),[]).append(p['ref'])
with open(O+N+'_bom.csv','w',newline='') as f:
    w=csv.writer(f); w.writerow(['Refs','Qty','Value','Package','Manufacturer','MPN','Side','Source','Notes'])
    for (v,fp,m),x in g.items(): w.writerow([' '.join(x),len(x),v,fp,next(q for k,q in MAKER.items() if m.startswith(k)),m,'top',SRC[m],NOTES.get(fp,'')])
z=zipfile.ZipFile(O+N+'_gerbers.zip','w',zipfile.ZIP_DEFLATED); [z.write(x,os.path.basename(x)) for x in sorted(glob.glob(O+'gerber/*'))]; z.close()
for x in sorted(glob.glob(O+'**',recursive=True)):
    if os.path.isfile(x): print(os.path.getsize(x),x[len(O):])
