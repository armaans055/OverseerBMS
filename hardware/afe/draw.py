from pathlib import Path
from sexpdata import loads,dumps,Symbol as S
from uuid import uuid4
import re
root=Path('/Applications/KiCad/KiCad.app/Contents/SharedSupport/symbols')
def uid():return str(uuid4())
def sub(x,key):return [y for y in x if isinstance(y,list) and str(y[0])==key]
def get(x,key):return sub(x,key)[0]
parts={}
for name,lib,base in [('U','Amplifier_Operational','LM2902'),('Q','Transistor_FET','Q_NMOS_GSD'),('R','Device','R'),('C','Device','C'),('J','Connector_Generic','Conn_01x04')]:
    raw=(root/(lib+'.kicad_sym')).read_text()
    start=raw.index('\n\t(symbol "'+base+'"')
    part=loads(raw[start:raw.index('\n\t)',start)+3])
    parts[name]=part
    for unit in sub(part,'symbol'):
        print(unit[1],[(get(p,'number')[1],get(p,'at')[1:]) for p in sub(unit,'pin')])
from copy import deepcopy
parts['P']=deepcopy(parts['J'])
for unit in sub(parts['P'],'symbol'):
    unit[1]=unit[1].replace('Conn_01x04','BenchSupply')
    for pin in sub(unit,'pin'):
        if get(pin,'number')[1] in ['1','2']:pin[1]=S('power_out')
parts['P'][1]='BenchSupply'
sheet=uid()
out=[f'(kicad_sch (version 20250114) (generator "eeschema") (uuid {sheet}) (paper "A3") (title_block (title "OverseerBMS  |  Passive fixture AFE") (rev "A0")) (lib_symbols']
for key,part in parts.items():
    if key in 'UQ':
        new={'U':'OPA4197','Q':'2N7002'}[key]
        for unit in sub(part,'symbol'):unit[1]=unit[1].replace(part[1],new)
        part[1]=new
        for prop in sub(part,'property'):
            if prop[1]=='Value':prop[2]=new
            elif prop[1]!='Reference':prop[2]=''
    part[1]='Overseer:'+part[1]
    out.append(dumps(part))
out.append(')')
def note(x,y,s,h=2):
    out.append(f'(text "{s}" (exclude_from_sim no) (at {x} {y} 0) (effects (font (size {h} {h}) (bold yes)) (justify left)) (uuid {uid()}))')
def put(ref,val,x,y,nets,u=1):
    k='P' if ref=='J1' else ref[0]
    part=parts[k]
    x,y=round(x*2.54,3),round(y*2.54,3)
    fp={'U':'Package_SO:TSSOP-14_4.4x5mm_P0.65mm','Q':'Package_TO_SOT_SMD:SOT-23','P':'Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical','J':'Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical'}.get(k,('Resistor_SMD:' if k=='R' else 'Capacitor_SMD:')+k+'_0805_2012Metric')
    out.append(f'(symbol (lib_id "{part[1]}") (at {x} {y} 0) (unit {u}) (uuid {uid()})')
    for i,(a,b) in enumerate([('Reference',ref),('Value',val),('Footprint',fp)]):
        hide='(hide yes)' if i==2 else ''
        out.append(f'(property "{a}" "{b}" (at {x+8} {y-6+i*2.54} 0) (effects (font (size 1.27 1.27)) {hide}))')
    pins=sub(next(t for t in sub(part,'symbol') if t[1].endswith(f'_{u}_1')),'pin')
    assert len(nets)==len(pins)
    labels=[]
    for p,net in zip(pins,nets):
        num=get(p,'number')[1]
        dx,dy,d=get(p,'at')[1:]
        a,b=round(x+dx,3),round(y-dy,3)
        tx,ty=round(a+{0:-5.08,180:5.08}.get(d,0),3),round(b+{270:-3.81,90:3.81}.get(d,0),3)
        rot=180 if d in [0,270] else 0
        out.append(f'(pin "{num}" (uuid {uid()}))')
        labels.append(f'(wire (pts (xy {a} {b}) (xy {tx} {ty})) (stroke (width 0) (type default)) (uuid {uid()})) (label "{net}" (at {tx} {ty} {rot}) (effects (font (size 1.27 1.27)) (justify left bottom)) (uuid {uid()}))')
    out.append(f'(instances (project "OverseerBMS" (path "/{sheet}" (reference "{ref}") (unit {u})))) )')
    out.extend(labels)
note(18,18,'OverseerBMS   /   01      Powered RC fixture     -     engineering draft only',3.2)
note(18,27,'No cell connection.  External current limit required.  No onboard fault cutoff or ADC clamps yet.',1.7)
rows=[('01   Command and sink',[(1,'R1'),(2,'R2'),(3,'C1'),(4,'A'),(5,'R3'),(6,'R4'),(7,'Q1'),(8,'R5')]),('02   Current readout    /    100 V per V',list(enumerate(['B','R6','R7','R13','C3'],1))),('03   Load voltage    /    4 V per V',list(enumerate(['C','R8','R9','R10','R11','D','R12','C2'],1))),('04   Supply and headers    /    logic signals are external',list(enumerate(['E','C4','C5','J1','J2'],1)))]
data={l.split()[0]:l.split()[1:] for l in Path('hardware/afe/core.inc').read_text().splitlines() if l[0] in 'RC'}
for j,(title,items) in enumerate(rows):
    note(18,44+j*56,title)
    for i,k in items:
        x,y=14+19*(i-1),27+22*j
        if k in data:
            a,b,v=data[k]
            put(k,v,x,y,[a,b])
        elif k=='Q1':put(k,'2N7002',x,y,['gate','sh','drain'])
        elif k.startswith('J'):put(k,'BENCH' if k=='J1' else 'HOST',x,y,['vcc','0','supply','drain'] if k=='J1' else ['dac','0','iout','vout'])
        else:put('U1','OPA4197',x,y,dict(A=['drive','sh','cmd'],B=['sh','fb','iraw'],C=['buf','buf','drain'],D=['vp','vn','vraw'],E=['vcc','0'])[k],ord(k)-64)
note(18,267,'J1   1 +5 V   2 return   3 fixture high   4 fixture low      |      J2   1 DAC   2 return   3 current   4 voltage',1.6)
out.append(f'(sheet_instances (path "/" (page "1"))))')
Path('hardware/afe/OverseerBMS.kicad_sch').write_text('\n'.join(out))
for part in parts.values():part[1]=part[1].split(':')[1]
Path('hardware/afe/Overseer.kicad_sym').write_text('(kicad_symbol_lib (version 20250114) (generator "kicad_symbol_editor")\n'+'\n'.join(map(dumps,parts.values()))+')')
Path('hardware/afe/sym-lib-table').write_text('(sym_lib_table (version 7) (lib (name "Overseer")(type "KiCad")(uri "${KIPRJMOD}/Overseer.kicad_sym")(options "")(descr "AFE draft")))\n')
