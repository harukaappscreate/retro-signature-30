# RETRO SIGNATURE 30: the one list of parts and wires. Schematic, placement and checks are all made from it
# 場所は、パネル（250 x 421.51 mm）の左上が 0,0。本体の部品は D(u,v)（u は右、v は坂の上）で書く
# 電源・USB-C・ESP32-S3 は RETRO GIANT 68K、液晶と TCA9555 は RETRO GAME PAD 16、アンプは RETRO DISK 525（どれも自作）の回路から
import math, json, os
import layout as Y
NAME='retro-signature-30'; TITLE='RETRO SIGNATURE 30'; DATE='2026-12-28'; REV='0.1'; L='SignParts'
R3='Resistor_SMD:R_0603_1608Metric'; C3='Capacitor_SMD:C_0603_1608Metric'; C8='Capacitor_SMD:C_0805_2012Metric'
S23='Package_TO_SOT_SMD:SOT-23'; S5='Package_TO_SOT_SMD:SOT-23-5'; S6='Package_TO_SOT_SMD:SOT-23-6'; TPF='TestPoint:TestPoint_Pad_D1.5mm'
W,H=Y.W,Y.H; D=lambda u,v:Y.at('deck',u,v)
PARTS=[]; _n={}; _g=['']
def G(t): _g[0]=t
def add(pre,lib,sym,val,fp,pins,block,pos=None,rot=0,side='F',kind=None,mpn='',ref=None,nobom=False,note=''):
    if not ref: _n[pre]=_n.get(pre,0)+1; ref=f'{pre}{_n[pre]}'
    PARTS.append(dict(ref=ref,lib=lib,sym=sym,value=val,fp=fp,pins={str(k):v for k,v in pins.items()},block=block,pos=pos,rot=rot,side=side,kind=kind or pre,mpn=mpn,nobom=nobom,grp=_g[0],note=note)); return ref
RM={'1k':'RC0603FR-071KL','4.7k':'RC0603FR-074K7L','10k':'RC0603FR-0710KL','5.1k':'RC0603FR-075K1L','330R':'RC0603FR-07330RL','100R':'RC0603FR-07100RL'}
CM={'100n':('C0603C104K4RACTU',C3),'1u':('CL10B105KA8NNNC',C3),'10u 10V':('CC0805KRX5R6BB106',C8)}
def R(v,a,b,bl,uv,rot=0): return add('R','Device','R',v,R3,{1:a,2:b},bl,D(*uv),rot,mpn=RM[v])
def C(v,a,bl,uv,rot=0,b='GND'): return add('C','Device','C',v,CM[v][1],{1:a,2:b},bl,D(*uv),rot,mpn=CM[v][0])
# ---- the fan: which key goes to which input. Everything (schematic, firmware, page) reads this order
FC=(0.0,96.0); FR0,FR1,FA=9.0,36.0,84.0                                # centre, tip, root, half of the angle
ORDER=[k['key'] for k in sorted(Y.G['deck']['key_lines'],key=lambda k:k['bar'])]
WORD={'.':'DOT','-':'DASH','_':'LINE'}
nm=lambda k:'K_'+WORD.get(k,k)
IN=['LEVER',*ORDER,'SPACE']; NETS=['K_LEVER',*[nm(k) for k in ORDER],'K_SPACE']     # 32 inputs, from left to right
PO=lambda n:n.replace('K_','P_',1)                                     # the same wire behind its 1k resistor
ang=lambda s:math.radians(-FA+2*FA*s/29)                               # s = 0..29 for the bars, -1 and 30 for lever and space
CHIP=[(-7.2,104.2),(7.2,104.2)]; PIN16=[4,5,6,7,8,9,10,11,13,14,15,16,17,18,19,20]    # pin of P00..P07, P10..P17
KEYMAP=[dict(key=k,chip=0x20+i//16,port=(i%16)//8,bit=i%8) for i,k in enumerate(IN)]
# ==== power ====
K='PWR'
G('USB-C input (5 V): ESD, PTC and surge protection. The board has no battery')
add('J','Connector','USB_C_Receptacle_USB2.0_16P','USB-C','Connector_USB:USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal',
    {**{a:'GND' for a in('A1','A12','B1','B12','S1')},**{a:'VBUS' for a in('A4','A9','B4','B9')},'A5':'CC1','B5':'CC2','A6':'USB_DP','B6':'USB_DP','A7':'USB_DM','B7':'USB_DM','A8':None,'B8':None},K,pos=D(62,130.32),rot=180,kind='USB',mpn='USB4105-GF-A')
R('5.1k','CC1','GND',K,(60.2,119.4),180); R('5.1k','CC2','GND',K,(64.6,119.4),0)
add('U','Power_Protection','USBLC6-2SC6','USBLC6-2SC6',S6,{1:'USB_DP',6:'USB_DP',3:'USB_DM',4:'USB_DM',2:'GND',5:'VBUS'},K,pos=D(53.4,129.6),rot=0,kind='IC',mpn='USBLC6-2SC6')
add('F','Device','Polyfuse','PTC 1.1A 16V','Fuse:Fuse_1812_4532Metric',{1:'VBUS',2:'5V0'},K,pos=D(64.6,115.2),rot=180,kind='F',mpn='MF-MSMF110/16X-2')
add('D','Diode','SMF5V0A','SMF5.0A','Diode_SMD:D_SMF',{1:'5V0',2:'GND'},K,pos=D(63.2,111.2),rot=0,kind='DP',mpn='SMF5.0A')
C('10u 10V','5V0',K,(60.6,108.2),0)
G('3.3 V for everything but the amplifier and the backlight')
add('U','Regulator_Linear','AP2112K-3.3','AP2112K-3.3',S5,{1:'5V0',2:'GND',3:'5V0',4:None,5:'3V3'},K,pos=D(66.4,106.8),rot=0,kind='IC',mpn='AP2112K-3.3TRG1')
C('1u','5V0',K,(61.8,105.8),0); C('10u 10V','3V3',K,(66.4,103.2),0)
# ==== the brain ====
K='MCU'; S3=(44.0,111.0)
GPIO={0:'BOOT',1:'LCD_RST',2:'LCD_DC',3:'LCD_CS',4:None,5:None,6:None,7:None,8:'ADC_SPEED',9:'ADC_VOLUME',10:None,11:None,12:None,13:None,14:None,15:None,16:'I2S_DIN',17:'I2S_BCLK',18:'I2S_LRC',21:'AMP_EN',47:None,48:None,
 19:'USB_DM',20:'USB_DP',38:'KEY_INT',39:'I2C_SDA',40:'I2C_SCL',41:'LCD_SCK',42:'LCD_MOSI',45:'LCD_BL',46:None,43:'UART_TX',44:'UART_RX',35:None,36:None,37:None}
S3PIN={4:4,5:5,6:6,7:7,8:15,9:16,10:17,11:18,12:8,13:19,14:20,15:3,16:46,17:9,18:10,19:11,20:12,21:13,22:14,23:21,24:47,25:48,26:45,27:0,28:35,29:36,30:37,31:38,32:39,33:40,34:41,35:42,36:44,37:43,38:2,39:1}
G('ESP32-S3 (GPIO 35-37 are used inside the module by the PSRAM). No radio is used. GPIO 45 and 46 must be low at reset: no pull-ups')
add('U','RF_Module','ESP32-S3-WROOM-1','ESP32-S3-WROOM-1-N16R8',L+':ESP32-S3-WROOM-1_no_radio',{1:'GND',40:'GND',41:'GND',2:'3V3',3:'EN',**{p:GPIO[g] for p,g in S3PIN.items()}},K,pos=D(*S3),rot=270,kind='S3',mpn='ESP32-S3-WROOM-1-N16R8')
C('10u 10V','3V3',K,(48.6,128.2),90); C('100n','3V3',K,(46.2,128.0),90)
R('10k','3V3','EN',K,(44.2,128.0),270); C('1u','EN',K,(42.2,128.0),90); R('10k','3V3','BOOT',K,(28.6,100.6),180)
G('BOOT and EN (only to write the first firmware). Test points on the back')
for n,p in(('BOOT',(-30,129.2)),('EN',(-20,129.2))): add('SW','Switch','SW_Push',n,'Button_Switch_SMD:SW_SPST_TL3342',{1:n,2:'GND'},K,pos=D(*p),kind='TACT',mpn='TL3342F160QG',ref={'BOOT':'SW41','EN':'SW42'}[n])
for i,n in enumerate(('5V0','3V3','GND','UART_TX','UART_RX')): add('TP','Connector','TestPoint',n,TPF,{1:n},K,pos=D(8+5*i,130.4),side='B',kind='TP',nobom=True)
# ==== keys ====
K='EXP'
for c in(0,1):
    G(f'Key reader {c+1}, I2C address 0x{0x20+c:02X}. The inputs have pull-ups of 100k inside. Any change pulls KEY_INT low')
    add('U','Interface_Expansion','TCA9555PWR','TCA9555PWR','Package_SO:TSSOP-24_4.4x7.8mm_P0.65mm',{1:'KEY_INT',21:'3V3' if c else 'GND',2:'GND',3:'GND',12:'GND',24:'3V3',22:'I2C_SCL',23:'I2C_SDA',**{p:PO(n) for p,n in zip(PIN16,NETS[16*c:16*c+16])}},K,pos=D(*CHIP[c]),kind='IC',mpn='TCA9555PWR')
    C('100n','3V3',K,((-4.2,110.0) if c==0 else (10.2,110.0)),0)
R('4.7k','3V3','I2C_SDA',K,(17.4,104.4),0); R('4.7k','3V3','I2C_SCL',K,(17.4,102.6),0); R('10k','3V3','KEY_INT',K,(17.4,100.8),0)
G('1k in each of the 32 wires: the gold bars can be touched, and a finger can carry static electricity')
RA=7.25
for j in range(8):
    a=ang(4*j+.5); q=NETS[4*j:4*j+4]; x,y=FC[0]+RA*math.sin(a),FC[1]-RA*math.cos(a)
    add('RN','Device','R_Pack04','4 x 1k','Resistor_SMD:R_Array_Convex_4x0402',{**{1+i:n for i,n in enumerate(q)},**{8-i:PO(n) for i,n in enumerate(q)}},K,pos=D(x,y),rot=(90+math.degrees(a))%360,kind='RN',mpn='YC124-JR-071KL')
K='KEYS'; SWF=L+':SW_Wuerth_430182095816'; KEYV={k['key']:(k['u'],k['v']) for k in Y.G['deck']['keys']}
sw=lambda n,net,g,pos,rot,ref: add('SW','Switch','SW_Push',n,SWF,{1:net,2:g},K,pos=pos,rot=rot,kind='SW',mpn='430182095816',ref=ref)
G('30 keys. The wire of each key goes through its gold bar in the fan. Pressed = low')
for i,k in enumerate(ORDER): sw(k if k not in WORD else WORD[k],nm(k),'GND',D(*KEYV[k]),0,f'SW{i+1}')
G('Space bar: two switches, one wire')
for i,(u,v) in enumerate(Y.G['deck']['space_switches']): sw('SPACE','K_SPACE','GND',D(u,v),0,f'SW{31+i}')
G('Lever: its switch sits on the left side plate, which is another board. Two solder joints at the tab of the deck join them')
LT=(88.0,12.0)                                                         # tab of the deck: v, width
add('J','Connector_Generic','Conn_01x02','LEVER, tab of the deck',L+':Tab_Lever',{1:'GND',2:'K_LEVER'},K,pos=D(-73.1,LT[0]),rot=0,kind='TAB',nobom=True)
_s=[s for s in Y.G['side_slots'] if s['for_piece']=='deck'][1]; SLOTL=(_s['y'],_s['z'],_s['angle_deg'],_s['slot_length'],_s['slot_width'])
def pdir(n,ax,ay): x0,y0=Y.at(n,0,0); x1,y1=Y.at(n,ax,ay); return math.degrees(math.atan2(-(y1-y0),x1-x0))%360     # a direction on a piece as a KiCad angle
_a=math.radians(SLOTL[2]); add('J','Connector_Generic','Conn_01x02','LEVER, slot of the side plate',L+':Slot_Lever',{1:'GND_SIDE',2:'LEVER_SIDE'},K,pos=Y.at('sideL',SLOTL[0],SLOTL[1]),rot=pdir('sideL',math.cos(_a),math.sin(_a)),kind='SLOT',nobom=True)
LSW=Y.G['left_side']['switch_yz']; sw('LEVER','LEVER_SIDE','GND_SIDE',Y.at('sideL',*LSW),90,'SW33')
# ==== display ====
K='LCD'; LC=(0.0,118.0)
lcd={1:'GND',2:None,3:None,4:None,5:None,6:None,7:'3V3',8:'3V3',9:'LCD_MOSI',10:'LCD_CS',11:'LCD_SCK',12:'LCD_DC',13:'GND',**{p:'GND' for p in range(14,30)},30:'LCD_RST',31:'GND',32:'3V3',33:'3V3',**{p:'LCD_K' for p in range(34,38)},38:'LCD_A',39:'GND',40:None}
G('LCD connector. It looks to the back, so contact n of the connector meets contact 41-n of the display (NHD-2.8-240320AF-CSXP-F). IM2-0 = 110 (4-wire SPI)')
add('J','Connector_Generic_MountingPin','Conn_01x40_MountingPin','LCD, contacts 40..1','Connector_FFC-FPC:Omron_XF2M-4015-1A_1x40-1MP_P0.5mm_Horizontal',{**{41-p:n for p,n in lcd.items()},'MP':'GND'},K,pos=D(*LC),rot=180,kind='FPC',mpn='XF2M-4015-1A')
C('10u 10V','3V3',K,(-10.6,111.6),180); C('100n','3V3',K,(4.6,112.2),0); R('10k','3V3','LCD_CS',K,(-10.6,109.4),0); R('10k','3V3','LCD_RST',K,(-16.2,111.6),0)
G('Backlight: three resistors hold it below 20 mA, whatever the program does. PWM, off while booting')
for i in range(3): R('330R','5V0','LCD_A',K,(21.6,118.8-1.9*i),180)
add('Q','Transistor_FET','AO3400A','AO3400A',S23,{1:'BL_G',2:'GND',3:'LCD_K'},K,pos=D(17.4,111.0),rot=180,kind='Q',mpn='AO3400A'); R('100R','LCD_BL','BL_G',K,(22.4,111.2),180); R('10k','LCD_BL','GND',K,(22.4,109.2),180)
# ==== sound and knobs ====
K='SOUND'; AM=(-32.0,112.0)
G('Class D amplifier. GAIN to 5 V = 6 dB, SD_MODE low = off (10k, and 100k inside the chip)')
add('U','Audio','MAX98357A','MAX98357AETE+T','Package_DFN_QFN:TQFN-16-1EP_3x3mm_P0.5mm_EP1.23x1.23mm',{1:'I2S_DIN',2:'5V0',3:'GND',4:'AMP_EN',7:'5V0',8:'5V0',9:'SPK_P',10:'SPK_N',11:'GND',14:'I2S_LRC',15:'GND',16:'I2S_BCLK',17:'GND'},K,pos=D(*AM),rot=270,kind='IC',mpn='MAX98357AETE+T')
R('10k','AMP_EN','GND',K,(-26.4,113.6),0); C('10u 10V','5V0',K,(-32.6,106.8),180); C('100n','5V0',K,(-32.6,108.9),180)
G('Speaker, 28 mm, 8 ohm: glued on the back, its two wires are soldered to these pads')
add('LS','Device','Speaker','8R 2W, on wires',L+':Speaker_Pads',{1:'SPK_P',2:'SPK_N'},K,pos=D(-53.0,95.0),side='B',kind='LS',nobom=True)
G('Two knobs under the ribbon spools')
for i,(n,u) in enumerate((('VOLUME',-61.8),('SPEED',61.8))):
    add('RV','Device','R_Potentiometer',n+' 10k',L+':Bourns_PTV09A-4',{1:'GND',2:n[:3]+'_W',3:'3V3'},K,pos=D(u-2.5,84.5+7),rot=270,kind='RV',mpn='PTV09A-4015F-B103')
R('1k','VOL_W','ADC_VOLUME',K,(27.0,107.2),0); C('100n','ADC_VOLUME',K,(27.0,105.4),0)
R('1k','SPE_W','ADC_SPEED',K,(59.8,98.4),0); C('100n','ADC_SPEED',K,(59.8,100.2),0)
FID=[(*D(-40.0,104.0),'F'),(*D(28.0,96.6),'F')]                         # two marks near the fine parts; three more are on the frame
PWR_FLAGS=['GND','VBUS','5V0','GND_SIDE']
SRC_SYM=sorted({(p['lib'],p['sym']) for p in PARTS}); SRC_FP=sorted({p['fp'] for p in PARTS}|{'Fiducial:Fiducial_1mm_Mask2mm'})
for p in PARTS: p['lib']=L; p['fp']=L+':'+p['fp'].split(':')[1]
if __name__=='__main__':
    print(len(PARTS),'parts',sum(not p['nobom'] for p in PARTS),'on the parts list'); print(' '.join(IN))
    json.dump(dict(note='32 inputs in the order of the fan, from left to right. Made by design.py; the schematic and the firmware use it',inputs=KEYMAP),open('../data/keymap.json','w'),indent=1)
