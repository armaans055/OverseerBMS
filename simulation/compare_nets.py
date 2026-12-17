from xml.etree import ElementTree as ET
from pathlib import Path
nets = ET.parse('analysis/afe/net.xml').findall('./nets/net')
actual = {(p.get('ref'),int(p.get('pin'))): n.get('name').lstrip('/') for n in nets for p in n.findall('node')}
expected = {}
for line in Path('hardware/afe/core.inc').read_text().splitlines():
    name,*nodes=line.split()
    if name.startswith('.'):continue
    if name.startswith('XU'):
        for pin,node in zip(dict(A=[3,2,4,11,1],B=[5,6,4,11,7],C=[10,9,4,11,8],D=[12,13,4,11,14])[name[-1]],nodes):
            expected['U1',pin]=node
    elif name=='XQ1':
        for pin,node in zip([3,1,2],nodes):expected['Q1',pin]=node
    else:
        for pin,node in enumerate(nodes[:2],1):expected[name,pin]=node
for ref,order in [('J1','vcc 0 supply drain'),('J2','dac 0 iout vout')]:
    for pin,node in enumerate(order.split(),1):expected[ref,pin]=node
assert actual==expected,actual.items()^expected.items()
print(len(actual),'pin connections match across',len(nets),'nets')
