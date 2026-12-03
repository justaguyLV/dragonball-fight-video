import numpy as np, wave
sr=44100; n=int(10*sr); rng=np.random.default_rng(1); a=np.zeros(n)
def add(t0,sig):
    i=int(t0*sr); j=min(n,i+len(sig)); a[i:j]+=sig[:j-i]
def noise(d,lp=0):
    x=rng.standard_normal(int(d*sr))
    if lp: x=np.convolve(x,np.ones(int(lp))/lp,'same')*(lp**.5)
    return x
def env(d,att=.005,dec=6):
    tt=np.arange(int(d*sr))/sr; return np.minimum(tt/att,1)*np.exp(-dec*tt)
def hit(t0,amp=1):
    m=int(.35*sr); tt=np.arange(m)/sr
    th=np.sin(2*np.pi*(90*tt-60*tt**2))*env(.35,.003,7)
    nz=np.zeros(m); k=int(.25*sr); nz[:k]=noise(.25,4)[:k]*env(.25,.002,18)*.5
    add(t0,(th+nz)*amp)
def sw(t0,d,lp,amp):
    tt=np.arange(int(d*sr))/sr; add(t0,noise(d,lp)*np.sin(np.pi*tt/d)*amp)
m=int(1.2*sr); tt=np.arange(m)/sr; add(1.0,(np.sin(2*np.pi*(55+40*tt)*tt)*.5+noise(1.2,30)*.25)*np.minimum(tt/.4,1)*np.minimum((1.2-tt)/.2,1))
sw(2.3,.65,10,.6)
for t0,aa in ((2.95,.9),(3.35,.8),(3.72,1.3),(4.35,1.0)): hit(t0,aa)
m=int(1.1*sr); tt=np.arange(m)/sr; s=np.sin(np.pi*tt/1.1); add(5.0,np.sin(2*np.pi*(180+25*np.sin(tt*30))*tt)*.28*s+noise(1.1,12)*.12*s)
for k,f0 in enumerate((880,1320,1760)):
    m=int(.9*sr); tt=np.arange(m)/sr; add(6.2+k*.05,np.sin(2*np.pi*f0*tt)*np.exp(-4*tt)*.25)
sw(6.85,.3,8,.5); sw(7.45,.3,8,.5)
m=int(.4*sr); tt=np.arange(m)/sr; add(7.8,np.sin(2*np.pi*(300+1400*(tt/.4)**2)*tt)*.3*(tt/.4))
m=int(.8*sr); tt=np.arange(m)/sr; add(8.2,(noise(.8,3)*.5+np.sin(2*np.pi*120*tt)*.5)*np.minimum(tt/.05,1)*np.minimum((.8-tt)/.25,1))
hit(8.3,1.5)
m=int(1.0*sr); tt=np.arange(m)/sr; add(9.0,(noise(1.0,20)*.9+np.sin(2*np.pi*50*tt)*.8)*np.exp(-3.5*tt)*np.minimum(tt/.01,1))
a=a/np.max(np.abs(a))*.85
w=wave.open('sfx.wav','wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
w.writeframes((a*32767).astype(np.int16).tobytes()); w.close()
