from pathlib import Path
import numpy as np
from scipy.optimize import least_squares
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

out = Path(__file__).resolve().parents[1] / "analysis/phase_search"
f = np.array([1,2,5,10,20,50,100,200,500,1000])
rng = np.random.default_rng(431)
def model(hz, rs, rp, c):
    return rs + rp/(1+2j*np.pi*hz*rp*c)

def wave(p, rate):
    return np.sin(2*np.pi*np.outer(np.arange(rate)/rate,f)+p).sum(axis=1)

# Search one repeating second, then check peaks on a finer grid.
phases = np.vstack([np.zeros(10),rng.uniform(-np.pi,np.pi,(2000,10))])
peaks = np.array([abs(wave(p,10000)).max() for p in phases])
best = min(phases[peaks.argsort()[:20]],key=lambda p:abs(wave(p,100000)).max())
np.savetxt(out/'phase.csv',np.c_[f,best],delimiter=',',header='Hz,radians')
fig,axes = plt.subplots(2,1,figsize=(10,6),layout='constrained')
rows = []
for mode,p in enumerate([None,np.zeros(10),best]):
    name = ['stepped','equal phase','optimized'][mode]
    peak = 1 if mode==0 else abs(wave(p,100000)).max()
    amp = .0005/peak
    crest = peak/np.sqrt(.5 if mode==0 else 5)
    if mode:
        axes[0].plot(np.arange(1000)/10,wave(p,10000)[:1000]*amp*1000,label=name,lw=1)
    trials = []
    for trial in range(20):
        estimates = []
        for idx in ([np.array([k]) for k in range(10)] if mode==0 else [np.arange(10)]):
            hz = f[idx]
            n = int(40000/hz.min())
            a = np.exp(2j*np.pi*np.outer(hz,np.arange(n)/10000))
            tones = a*(1 if mode==0 else np.exp(1j*p[idx,None]))*amp
            i = tones.imag.sum(axis=0)+rng.normal(0,5e-7,n)
            v = (tones*model(hz,10,100,.0001)[:,None]).imag.sum(axis=0)+rng.normal(0,5e-6,n)
            estimates.extend((a.conj()@v)/(a.conj()@i))
        trials.append(estimates)
    z = np.array(trials)
    ratio = z/model(f,10,100,.0001)
    err = abs(abs(ratio)-1)*100
    phase = abs(np.angle(ratio,deg=True))
    cv = abs(z).std(axis=0,ddof=1)/abs(z).mean(axis=0)*100
    axes[1].loglog(f,err.mean(axis=0),'o-',label=name)
    train = np.arange(10)%2==0
    def residual(x):
        r = model(f,*x)/z.mean(axis=0)-1
        return np.r_[r.real[train],r.imag[train]]
    fit = least_squares(residual,[8,80,.0002],bounds=(0,np.inf),x_scale='jac').x
    held = abs(model(f,*fit)/z.mean(axis=0)-1)[~train]
    print(name,'crest, tone uA, max mag %, phase deg, CV %, fit, held max %',crest,amp*1e6,err.max(),phase.max(),cv.max(),fit,held.max()*100)
    for t,k in np.ndindex(z.shape):
        rows.append([mode,t,f[k],amp,crest,z[t,k].real,z[t,k].imag,err[t,k],phase[t,k],cv[k]])
np.savetxt(out/'trials.csv',rows,delimiter=',',header='mode_0step_1equal_2optimized,trial,Hz,tone_A,crest,real_ohm,imag_ohm,mag_error_pct,phase_error_deg,cv_pct')
axes[0].set(xlabel='Time (ms)',ylabel='AC current (mA)',title='Simulated multisine currents | 0.5 mA peak budget')
axes[1].set(xlabel='Frequency (Hz)',ylabel='Mean absolute magnitude error (%)',title='20 simulated trials per method')
for ax in axes:
    ax.legend()
    ax.grid(alpha=.2)
fig.savefig(out/'tradeoff.png',dpi=150)
