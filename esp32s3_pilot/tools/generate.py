"""Generate the pilot schematic. Run with KiCad's python: generate.py <kicad symbols dir> <project dir>
Coordinates are in 2.54 mm grid units. WARNING: overwrites manual edits of the .kicad_sch."""
import sys,uuid,json,os
from sx import *
S,OUT=sys.argv[1:3]; NAME='esp32s3_pilot'; G=2.54
uid=lambda k:str(uuid.uuid5(uuid.NAMESPACE_URL,NAME+k))
ROOT=uid('root'); libs={}; used={}; body=[]; wires=[]; pinpts=[]; P={}; cnt=[0]
f=lambda v:('%.4f'%v).rstrip('0').rstrip('.')
def nid(): cnt[0]+=1; return uid('i%d'%cnt[0])
def sym(lib,n):
    if lib not in libs: libs[lib]=load(S,lib)
    k=lib+':'+n
    if k not in used: used[k]=flat(libs[lib],n)
    return used[k]
def rotp(x,y,r):
    for _ in range(r//90): x,y=-y,x
    return x,y
def put(ref,lib,n,val,pin,at,rot=0,fp='',rp=None,vp=None,just='left',mpn=''):
    """Place a symbol so that `pin` (None = symbol origin) lands on `at`."""
    s=sym(lib,n); ps={p[0]:p for p in pins(s)}; ox=oy=0
    if pin:
        a,b=rotp(ps[pin][3],ps[pin][4],rot); ox,oy=a,-b
    X,Y=at[0]*G-ox,at[1]*G-oy
    for p in ps.values():
        a,b=rotp(p[3],p[4],rot); q=(round((X+a)/G,3),round((Y-b)/G,3)); P[ref,p[0]]=q
        if q not in pinpts: pinpts.append(q)
    pw=lib=='power'
    rp=rp or (.8,-.5); vp=vp or (.8,.5)
    def prop(k,v,d,hide=False):
        j='' if pw else f' (justify {"right" if rot==90 else just})'
        return f'(property "{k}" "{v}" (at {f(X+d[0]*G)} {f(Y+d[1]*G)} {90 if rot in(90,270) else 0}) {"(hide yes)" if hide else ""} (effects (font (size 1.27 1.27)){j}))'
    ds=next((u(p[2]) for p in sub(s,'property') if u(p[1])=='Datasheet'),'')
    pr=[prop('Reference',ref,rp,pw),prop('Value',val,vp),prop('Footprint',fp,(0,0),True),prop('Datasheet',ds,(0,0),True)]
    if mpn: pr.append(prop('MPN',mpn,(0,0),True))
    body.append(f'(symbol (lib_id "{lib}:{n}") (at {f(X)} {f(Y)} {rot}) (unit 1) (exclude_from_sim no) (in_bom {"no" if pw else "yes"}) (on_board yes) (dnp no) (uuid "{nid()}") '
      +' '.join(pr)+' '.join(f'(pin "{k}" (uuid "{nid()}"))' for k in ps)
      +f' (instances (project "{NAME}" (path "/{ROOT}" (reference "{ref}") (unit 1)))))')
np=[0]
def pwr(n,x,y,rot=0):
    np[0]+=1; r=('#FLG%02d' if n=='PWR_FLAG' else '#PWR%02d')%np[0]
    put(r,'power',n,n,'1',(x,y),rot,vp=(0,1.5) if n=='GND' else (0,-1.5))
def w(*pt):
    for a,b in zip(pt,pt[1:]): wires.append((a,b))
def lab(n,x,y,left=False):
    body.append(f'(label "{n}" (at {f(x*G)} {f(y*G)} {180 if left else 0}) (effects (font (size 1.27 1.27)) (justify {"right" if left else "left"} bottom)) (uuid "{nid()}"))')
def nc(ref,*ns):
    for n in ns:
        x,y=P[ref,n]; body.append(f'(no_connect (at {f(x*G)} {f(y*G)}) (uuid "{nid()}"))')
def box(t,x1,y1,x2,y2):
    body.append(f'(rectangle (start {f(x1*G)} {f(y1*G)}) (end {f(x2*G)} {f(y2*G)}) (stroke (width 0.2) (type dash)) (fill (type none)) (uuid "{nid()}"))')
    note(t,x1+1,y1+1.6,2.2)
def note(t,x,y,sz=1.27):
    body.append(f'(text "{t}" (exclude_from_sim no) (at {f(x*G)} {f(y*G)} 0) (effects (font (size {sz} {sz})) (justify left)) (uuid "{nid()}"))')
FR='Resistor_SMD:R_0603_1608Metric'; FC='Capacitor_SMD:C_0603_1608Metric'; FC8='Capacitor_SMD:C_0805_2012Metric'; FL='LED_SMD:LED_0603_1608Metric'; FS='Button_Switch_SMD:SW_SPST_TL3342'
def R(ref,v,x,y): put(ref,'Device','R',v,'1',(x,y),fp=FR)
def C(ref,v,x,y,fp=FC): put(ref,'Device','C',v,'1',(x,y),fp=fp); pwr('GND',x,y+3)

# --- USB-C input and ESD
box('USB-C input + ESD protection',7,14,62,43)
put('J1','Connector','USB_C_Receptacle_USB2.0_16P','USB-C 16P',None,(16,28),fp='Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12',rp=(-4,-8.2),vp=(0,-8.2),mpn='TYPE-C-31-M-12')
w((22,22),(29,22)); pwr('VBUS',26,22); pwr('PWR_FLAG',29,22)
w((22,24),(39,24),(39,25)); R('R1','5.1k 1%',39,25); pwr('GND',39,28)
w((22,25),(33,25)); R('R2','5.1k 1%',33,25); pwr('GND',33,28)
w((22,27),(24,27)); w((22,28),(23,28),(23,27)); lab('USB_D-',24,27)
w((22,29),(24,29)); w((22,30),(23,30),(23,29)); lab('USB_D+',24,29)
nc('J1','A8','B8'); w((13,37),(13,38),(16,38)); w((16,37),(16,38)); pwr('GND',16,38)
put('U1','Power_Protection','USBLC6-2SC6','USBLC6-2SC6',None,(52,28),fp='Package_TO_SOT_SMD:SOT-23-6',rp=(1.6,-2.4),vp=(1.6,3),mpn='USBLC6-2SC6')
w((52,26),(52,25)); pwr('VBUS',52,25); pwr('GND',52,31)
for y,n in((28,'USB_D+'),(29,'USB_D-')):
    w((50,y),(48,y)); lab(n,48,y,True); w((54,y),(56,y)); lab(n,56,y)
# --- LDO
box('3.3 V LDO (600 mA max)',66,14,130,43)
put('U2','Regulator_Linear','AP2112K-3.3','AP2112K-3.3',None,(84,24),fp='Package_TO_SOT_SMD:SOT-23-5',rp=(-2,-2.6),vp=(0,-2.6),mpn='AP2112K-3.3TRG1')
w((72,23),(81,23)); w((81,24),(79,24),(79,23)); pwr('VBUS',72,23); C('C1','4.7uF',74,23,FC8); pwr('GND',84,27)
w((87,23),(100,23)); C('C2','22uF',91,23,FC8); C('C3','100nF',95,23); pwr('+3V3',100,23)
w((106,26),(109,26)); pwr('PWR_FLAG',106,26); pwr('GND',109,26)
R('R7','1k',118,21); pwr('+3V3',118,21)
put('D1','Device','LED','PWR green','2',(118,24),90,FL,(1.2,-.5),(1.2,.5)); pwr('GND',118,27)
note('Thermal: (5.0-3.3) V x I. At 350 mA = 0.6 W in SOT-23-5; give GND/VOUT copper.',68,40)
# --- ESP32-S3
box('ESP32-S3-WROOM-1 minimum system',28,49,96,91)
put('U3','RF_Module','ESP32-S3-WROOM-1','ESP32-S3-WROOM-1-N8',None,(60,72),fp='RF_Module:ESP32-S3-WROOM-1',rp=(1,-10.8),vp=(1,11.4),mpn='ESP32-S3-WROOM-1-N8')
w((60,61),(60,56),(72,56)); pwr('+3V3',60,56); C('C5','22uF',67,56,FC8); C('C6','100nF',72,56); pwr('GND',60,83)
w((54,63),(36,63)); R('R3','10k',46,60); pwr('+3V3',46,60); C('C4','1uF',41,63); lab('EN',50,63)
put('SW1','Switch','SW_Push','RESET','2',(36,63),90,FS,(1.2,-.5),(1.2,.5)); pwr('GND',36,67)
w((54,65),(50,65),(50,71),(36,71)); R('R4','10k',46,68); pwr('+3V3',46,68); lab('IO0',42,71)
put('SW2','Switch','SW_Push','BOOT','2',(36,71),90,FS,(1.2,-.5),(1.2,.5)); pwr('GND',36,75)
for y,n in((69,'LED'),(73,'I2C_SDA'),(74,'I2C_SCL')): w((54,y),(53,y)); lab(n,53,y,True)
for y,n in((67,'USB_D-'),(68,'USB_D+')): w((66,y),(68,y)); lab(n,68,y)
nc('U3',*[str(i) for i in(5,6,7,8,9,10,11,15,16,18,19,20,21,22,23,24,25,26,28,29,30,31,32,33,34,35,36,37,38,39)])
w((84,65),(86,65)); lab('LED',84,65,True); R('R8','1k',86,65)
put('D2','Device','LED','USER red','2',(86,68),90,FL,(1.2,-.5),(1.2,.5)); pwr('GND',86,71)
note('Hold BOOT, tap RESET: USB download mode',30,88)
# --- SHT31
box('SHT31 temperature / humidity, I2C 0x44',100,49,148,91)
put('U4','Sensor_Humidity','SHT31-DIS','SHT31-DIS',None,(120,68),fp='Sensor_Humidity:Sensirion_DFN-8-1EP_2.5x2.5mm_P0.5mm_EP1.1x1.7mm',rp=(1,-2.6),vp=(1,2.8),mpn='SHT31-DIS-B')
w((120,65),(120,61),(110,61)); pwr('+3V3',120,61); C('C7','100nF',110,61); pwr('GND',120,71)
w((116,67),(114,67),(114,71)); w((116,69),(114,69)); pwr('GND',114,71); nc('U4','3','6')
R('R5','4.7k',129,63); R('R6','4.7k',133,63); pwr('+3V3',129,63); pwr('+3V3',133,63)
w((129,66),(129,67)); w((133,66),(133,68))
w((124,67),(137,67)); lab('I2C_SDA',137,67); w((124,68),(137,68)); lab('I2C_SCL',137,68)
note('Keep away from LDO and module heat',102,88)

# junctions: an endpoint/pin inside a wire, or >=3 ends meeting
pts={p for s in wires for p in s}|set(pinpts)
def inside(p,s):
    (a,b),(c,d)=s; return p not in s and ((a==c==p[0] and min(b,d)<p[1]<max(b,d)) or (b==d==p[1] and min(a,c)<p[0]<max(a,c)))
for p in sorted(pts):
    n=sum(p in s for s in wires)+(p in pinpts)+2*sum(inside(p,s) for s in wires)
    if n>=3: body.append(f'(junction (at {f(p[0]*G)} {f(p[1]*G)}) (diameter 0) (color 0 0 0 0) (uuid "{nid()}"))')
for a,b in wires: body.append(f'(wire (pts (xy {f(a[0]*G)} {f(a[1]*G)}) (xy {f(b[0]*G)} {f(b[1]*G)})) (stroke (width 0) (type default)) (uuid "{nid()}"))')
def ser(n): return '('+' '.join(ser(x) if isinstance(x,list) else (x+'"' if x.startswith('"') else x) for x in n)+')'
L=' '.join(ser([s[0],'"'+k]+s[2:]) for k,s in used.items())
os.makedirs(OUT,exist_ok=True)
open(f'{OUT}/{NAME}.kicad_sch','w',encoding='utf8',newline='\n').write(f'(kicad_sch (version 20250114) (generator "claude_pilot") (generator_version "1.0") (uuid "{ROOT}") (paper "A3") (title_block (title "ESP32-S3 + SHT31 pilot") (date "2026-12-23") (rev "0.1") (comment 1 "Generated; review before fabrication"))\n(lib_symbols {L})\n'+'\n'.join(body)+'\n(sheet_instances (path "/" (page "1"))) (embedded_fonts no))\n')
pro=f'{OUT}/{NAME}.kicad_pro'
if not os.path.exists(pro): json.dump({'meta':{'filename':NAME+'.kicad_pro','version':3},'sheets':[[ROOT,'Root']]},open(pro,'w'),indent=2)
# project-level library tables: work even before KiCad's first launch
fps=sorted({x.split(':')[0] for x in (FR,FC,FL,FS)}|{'Connector_USB','Package_TO_SOT_SMD','RF_Module','Sensor_Humidity'})
for fn,tag,names,env,ext in(('sym-lib-table','sym_lib_table',sorted({k.split(':')[0] for k in used}),'KICAD10_SYMBOL_DIR','kicad_sym'),('fp-lib-table','fp_lib_table',fps,'KICAD10_FOOTPRINT_DIR','pretty')):
    if not os.path.exists(f'{OUT}/{fn}'):
        open(f'{OUT}/{fn}','w',newline='\n').write(f'({tag}\n  (version 7)\n'+''.join(f'  (lib (name "{n}")(type "KiCad")(uri "${{{env}}}/{n}.{ext}")(options "")(descr ""))\n' for n in names)+')\n')
