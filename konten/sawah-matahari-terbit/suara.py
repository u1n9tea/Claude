# Suara pagi di sawah: angin, gemericik air, burung (semua sintetis)
import numpy as np,wave
sr=48000;N=sr*10;r=np.random.default_rng(8);t=np.arange(N)/sr
def band(x,lo,hi): X=np.fft.rfft(x);f=np.fft.rfftfreq(len(x),1/sr);X*=1/(1+(lo/np.maximum(f,1))**4)/(1+(f/hi)**4);y=np.fft.irfft(X,len(x));return y/np.abs(y).max()
def slow(hz): k=np.arange(0,11,1/hz);return np.interp(t,k,r.uniform(0,1,len(k)))
L=np.zeros((N,2)); g=slow(.7)
for c in(0,1):
    L[:,c]+=.13*band(r.normal(size=N),120,700)*(.4+.6*g)+.05*band(r.normal(size=N),1800,6500)*(.2+.8*g**2)+.06*band(r.normal(size=N),500,2400)*(.6+.4*slow(9))
for _ in range(150):   # tetes dan gemericik
    a=int(r.uniform(0,9.8)*sr);n=int(.05*sr);q=np.arange(n)/sr;f=r.uniform(500,1500);x=np.sin(2*np.pi*(f*q+f*5*q*q))*np.exp(-q*90)*r.uniform(.01,.05);p=r.uniform(.2,.8);m=min(n,N-a);L[a:a+m]+=x[:m,None]*[1-p,p]
def bird(at,f0,notes,pan,vol):
    for k,(dt,df,dur,sw) in enumerate(notes):
        a=int((at+dt)*sr);n=int(dur*sr)
        if a+n>=N: return
        q=np.linspace(0,1,n);f=f0*df*(1+sw*np.sin(q*np.pi*1.0)+.02*np.sin(2*np.pi*28*q*dur));x=np.sin(2*np.pi*np.cumsum(f)/sr)*np.sin(np.pi*q)**.7*vol
        for dl,gn in((0,1),(.09,.25),(.21,.12)): b=a+int(dl*sr);m=min(n,N-b);L[b:b+m]+=(x[:m]*gn)[:,None]*[1-pan,pan]
A=[(0,1,.09,.12),(.13,1.15,.08,-.1),(.25,.95,.12,.18)];B=[(i*.075,1+.03*i,.05,.2) for i in range(7)];C=[(0,1,.28,-.18),(.36,.82,.34,.10)]
for at,f,n,p,v in((.5,3300,A,.25,.10),(1.7,4400,B,.75,.06),(2.6,2300,C,.4,.09),(3.9,3400,A,.2,.09),(4.6,4500,B,.8,.06),(5.8,3100,A,.6,.06),(6.5,2300,C,.38,.09),(7.6,4350,B,.7,.06),(8.3,3300,A,.25,.09)): bird(at,f,n,p,v)
L=np.tanh(L*2.2);L*=.6/np.abs(L).max();L*=(np.clip(t/.6,0,1)*np.clip((10-t)/.9,0,1))[:,None]
w=wave.open('suara.wav','wb');w.setnchannels(2);w.setsampwidth(2);w.setframerate(sr);w.writeframes((L*32767).astype('<i2').tobytes());w.close()
