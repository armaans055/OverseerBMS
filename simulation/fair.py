from pathlib import Path
import numpy as np
out=Path('analysis/afe')
a=np.loadtxt(out/'allocation.csv',delimiter=',',usecols=(1,2,3)).reshape(4,10,3)
f=a[0,:,0].astype(int)
q=3.3/4096
s=2j*np.pi*f
h=1/(1+s*33e-6)
basis=np.exp(np.outer(np.arange(10000)/10000,s))
cases=[]
for budget in ['peak','rms']:
    for load,rs,rp,c in [('design',10,100,100e-6),('holdout',22,47,220e-6),('resistor',33,0,0),('lowR',10,0,0)]:
        z=rs+rp/(1+s*rp*c)
        for name,tones in zip(['equal','phase','weighted','floor22'],a):
            rng=np.random.default_rng(217)
            i=tones[:,1]*np.exp(1j*tones[:,2])
            if budget=='rms':i*=np.linalg.norm(a[0,:,1])/np.linalg.norm(i)
            y=np.stack([1+(basis@(1000*h*i)).imag,4*.001*(rs+rp)+(basis@(4*z*h*i)).imag])
            errors=[]
            for trial in range(100):
                records=y[:,None,:]+rng.uniform(-q/2,q/2,(2,1,1))+rng.normal(0,.25*q,(2,4,10000))
                codes=np.rint(records/q)
                assert codes.min()>=0 and codes.max()<4096
                current,voltage=np.fft.rfft(codes.mean(axis=1))[:,f]
                errors.append(250*voltage/current/z-1)
            errors=np.array(errors)
            p95=np.percentile(np.max(abs(errors),axis=1)*100,95)
            cases.append([budget,load,name,np.linalg.norm(i)*1000/np.sqrt(2),p95])
            print(budget,load,name,round(p95,4),flush=True)
np.savetxt(out/'fair.csv',cases,fmt='%s',delimiter=',',header='limit,fixture,method,rms_mA,p95_of_record_max_complex_pct')
