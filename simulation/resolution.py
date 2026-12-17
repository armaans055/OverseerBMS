import numpy as np
from pathlib import Path
from scipy.optimize import minimize
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

out=Path('analysis/afe')
f=np.array([1,2,5,10,20,50,100,200,500,1000])
z=10+100/(1+2j*np.pi*f*.01)
w=2j*np.pi*f
h=1/(1+w*33e-6)
q=3.3/4096
rng=np.random.default_rng(431)
basis=np.exp(np.outer(np.arange(10000)/10000,w))
p=np.loadtxt('analysis/phase_search/phase.csv',delimiter=',')[:,1]
def optimize(a):
    def loss(x):
        y=basis*(a*np.exp(1j*x))
        v=y.imag.sum(axis=1)
        s=64
        weights=np.sign(v)*abs(v/abs(v).max())**(s-1)
        return np.log(abs(v).max())+np.log(np.sum((v/abs(v).max())**s))/s,weights@y.real/(weights@v)
    choices=[p]
    for seed in [p,np.arange(10)**2*.31,np.arange(10)**2*.75]:
        choices.append(minimize(loss,seed,jac=True,method='BFGS',options={'maxiter':60}).x)
    return min(choices,key=lambda x:abs((fine@(a*np.exp(1j*x))).imag).max())

# Balance voltage and current channel quantization in the ratio.
weights=np.sqrt(1/1000**2+1/abs(4*z)**2)/abs(h)
fine=np.exp(np.outer(np.arange(100000)/100000,w))
robust=np.maximum(weights,np.sqrt(1/1000**2+1/(4*22)**2)/abs(h))
fig,ax=plt.subplots(2,1,figsize=(10,7),layout='constrained')
rows=[]
for name,a,phase in [('equal',np.ones(10),np.zeros(10)),('phase',np.ones(10),optimize(np.ones(10))),('weighted',weights,optimize(weights)),('floor22',robust,optimize(robust))]:
    amps=a*np.exp(1j*phase)
    amps*=.0005/abs((fine@amps).imag).max()
    i=(basis@(amps*h*1000)).imag+1
    v=(basis@(amps*h*4*z)).imag+.44
    errors=[]
    for _ in range(100):
        def adc(y):
            codes=np.rint((y+rng.uniform(-q/2,q/2)+rng.normal(0,.25*q,len(y)))/q)
            assert codes.min()>=0 and codes.max()<4096
            return np.fft.rfft(codes)[f]
        errors.append(250*adc(v)/adc(i)/z-1)
    e=np.array(errors)
    m=np.percentile(abs(e)*100,95,axis=0)
    print(name,'crest',.0005/np.linalg.norm(amps)*np.sqrt(2),'worst p95 complex %',m.max(),'rms mA',np.linalg.norm(amps)*1000/np.sqrt(2))
    ax[0].semilogx(f,abs(amps)*1e6,'o-',label=name)
    ax[1].loglog(f,m,'o-',label=name)
    for k,hz in enumerate(f):rows.append([name,hz,abs(amps[k]),phase[k],m[k]])
np.savetxt(out/'allocation.csv',rows,fmt='%s',delimiter=',',header='method,Hz,peak_A,phase_rad,p95_complex_pct')
for a in ax:a.legend();a.grid(alpha=.2)
ax[0].set(ylabel='Tone peak (µA)',title='Same 0.5 mA AC peak limit | ideal linear fixture')
ax[1].set(xlabel='Frequency (Hz)',ylabel='95th percentile complex error (%)',title='100 simulated 1 s records | 12-bit ADC and 0.25 LSB noise')
fig.savefig(out/'allocation.png',dpi=160)
