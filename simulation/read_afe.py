import numpy as np
from pathlib import Path
out=Path('analysis/afe')
rows=[]
for name,end,span,tones in [('bench',.04,.005,[1000]),('gear',.04,.005,[1000]),('multi',.08,.02,[100,200,500,1000])]:
    a=np.loadtxt(out/(name+'.dat'))
    assert a[-1,0]>=end-1e-10
    t=end-span+np.arange(round(span*1e6))*1e-6
    y=np.array([np.interp(t,a[:,0],v) for v in a.T[1::2]])
    for f in tones:
        s=y@np.exp(-2j*np.pi*t*f)*2/len(t)
        ref=10+100/(1+2j*np.pi*f*.01)
        z=250*s[3]/s[2]
        ratio=z/ref
        print(name,f,'Hz',z,'mag %',100*(abs(ratio)-1),'phase deg',np.angle(ratio,deg=True))
        rows.append([name,f,z.real,z.imag,abs(s[0])*100,100*(abs(ratio)-1),np.angle(ratio,deg=True)])
np.savetxt(out/'phasors.csv',rows,delimiter=',',fmt='%s',header='case,Hz,real_ohm,imag_ohm,peak_mA,signed_mag_pct,phase_deg')
