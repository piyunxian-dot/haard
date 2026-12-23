"""Compare the KiCad-exported netlist with connections written by hand from the datasheets.
verify.py <netlist> <footprints dir>"""
import sys,os; from sx import *
t=parse(open(sys.argv[1],encoding='utf8').read()); val=lambda n,k:u(sub(n,k)[0][1])
got={}; names={}
for n in sub(sub(t,'nets')[0],'net'):
    got[val(n,'name').lstrip('/')]={val(x,'ref')+'.'+val(x,'pin') for x in sub(n,'node')}
    for x in sub(n,'node'):
        if sub(x,'pinfunction'): names[val(x,'ref')+'.'+val(x,'pin')]=val(x,'pinfunction')
E={
'VBUS':'J1.A4 J1.A9 J1.B4 J1.B9 U1.5 U2.1 U2.3 C1.1',
'+3V3':'U2.5 C2.1 C3.1 R7.1 U3.2 C5.1 C6.1 R3.1 R4.1 U4.5 C7.1 R5.1 R6.1',
'GND':'J1.A1 J1.A12 J1.B1 J1.B12 J1.SH R1.2 R2.2 U1.2 U2.2 C1.2 C2.2 C3.2 D1.1 U3.1 U3.40 U3.41 C4.2 C5.2 C6.2 SW1.1 SW2.1 D2.1 U4.2 U4.7 U4.8 U4.9 C7.2',
'USB_D+':'J1.A6 J1.B6 U1.1 U1.6 U3.14','USB_D-':'J1.A7 J1.B7 U1.3 U1.4 U3.13',
'I2C_SDA':'U3.12 U4.1 R5.2','I2C_SCL':'U3.17 U4.4 R6.2','EN':'U3.3 R3.2 C4.1 SW1.2','IO0':'U3.27 R4.2 SW2.2','LED':'U3.4 R8.1',
'cc1':'J1.A5 R1.1','cc2':'J1.B5 R2.1','pwrled':'R7.2 D1.2','userled':'R8.2 D2.2'}
bad=0; multi={k:v for k,v in got.items() if len(v)>1}
for k,v in E.items():
    v=set(v.split()); m=multi.pop(k,None) if k[0].isupper() or k[0]=='+' else next((multi.pop(a) for a,b in list(multi.items()) if b==v),None)
    if m!=v: bad+=1; print('MISMATCH',k,'missing',v-(m or set()),'extra',(m or set())-v)
if multi: bad+=1; print('UNEXPECTED NETS',multi)
print('nets checked:',len(E))
# datasheet pin tables: ESP32-S3-WROOM-1 v1.8 T3-1, AP2112 SOT25, SHT3x-DIS v7.1 T7
esp='GND 3V3 EN IO4 IO5 IO6 IO7 IO15 IO16 IO17 IO18 IO8 USB_D- USB_D+ IO3 IO46 IO9 IO10 IO11 IO12 IO13 IO14 IO21 IO47 IO48 IO45 IO0 IO35 IO36 IO37 IO38 IO39 IO40 IO41 IO42 RXD0 TXD0 IO2 IO1 GND GND'.split()
D={'U3':esp,'U2':'VIN GND EN NC VOUT'.split(),'U4':'SDA ADDR ALERT SCL VDD ~{RESET} R VSS'.split()}; c=0
for r,l in D.items():
    for i,n in enumerate(l,1):
        g=names.get(f'{r}.{i}','(none)'); c+=1
        if g not in(n,f'{n}_{i}'): bad+=1; print('PIN NAME',r,i,'datasheet',n,'symbol',g)
print('datasheet pins checked:',c)
comps=sub(sub(t,'components')[0],'comp')
for x in comps:
    l,n=val(x,'footprint').split(':'); p=f'{sys.argv[2]}/{l}.pretty/{n}.kicad_mod'
    if not os.path.exists(p): bad+=1; print('NO FOOTPRINT',val(x,'ref'),l,n); continue
    pads={u(q[1]) for q in sub(parse(open(p,encoding='utf8').read()),'pad')}-{''}
    need={a.split('.')[1] for s in got.values() for a in s if a.split('.')[0]==val(x,'ref')}
    if need-pads: bad+=1; print('PADS MISSING',val(x,'ref'),need-pads)
print('components:',len(comps)); print('RESULT','FAIL' if bad else 'PASS',bad); sys.exit(bool(bad))
