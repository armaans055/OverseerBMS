import numpy as np
from itertools import product
from pathlib import Path
rng=np.random.default_rng(197)
out=Path('analysis/afe')
for tol in [.01,.001,.0001]:
    a,b,c,d=1+tol*np.array(list(product([-1,1],repeat=4))).T
    k=4*b/a
    alpha=4*d/(c+4*d)
    leak=(1+k)*alpha-k
    print('R',tol,'max common-mode mV',max(abs(leak))*3300,'gain error %',max(abs(k/4-1))*100,'min at 50mV',min(leak*3.3+k*.05))
f=np.array([1,2,5,10,20,50,100,200,500,1000])
s=2j*np.pi*f
z=10+100/(1+s*.01)
n=20000
def spread(tol):return rng.uniform(1-tol,1+tol,(n,1))
for cap in [.05,.01]:
    gain=spread(.001)/spread(.001)/spread(.001)/(1+99*spread(.001)/spread(.001))*100
    taui=33e-6*spread(.01)*spread(cap)
    tauv=33e-6*spread(.01)*spread(cap)
    gbw=1e7*spread(.2)
    ratio=gain*(1+s*taui)/(1+s*tauv)*(1+s*100/(2*np.pi*gbw))/(1+s*5/(2*np.pi*gbw))
    for mode,r in [('raw',ratio),('1Hz',ratio/ratio[:,0:1]),('two-point',ratio/ratio[:,0:1]*np.exp(-1j*np.angle(ratio[:,-1:]/ratio[:,0:1])*(f-1)/999))]:
        m=np.percentile(abs(abs(r)-1)*100,99,axis=0)
        p=np.percentile(abs(np.angle(r,deg=True)),99,axis=0)
        print(cap,mode,'worst p99 mag %, phase deg',max(m),max(p))
        np.savetxt(out/f'corners-{cap}-{mode}.csv',np.c_[f,m,p],delimiter=',',header='Hz,p99_mag_pct,p99_phase_deg')
