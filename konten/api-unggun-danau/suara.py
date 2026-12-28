# Suara api unggun, jangkrik, dan riak air (semua sintetis)
import numpy as np,wave
sr=48000;N=sr*10;r=np.random.default_rng(5);t=np.arange(N)/sr
def band(x,lo,hi):
    X=np.fft.rfft(x);f=np.fft.rfftfreq(len(x),1/sr);X*=1/(1+(lo/np.maximum(f,1))**4)/(1+(f/hi)**4);return np.fft.irfft(X,len(x))
def slow(hz): return np.interp(t,np.arange(0,11,1/hz),r.uniform(0,1,len(np.arange(0,11,1/hz))))
norm=lambda x:x/np.abs(x).max()
out=[]
cr=[(r.uniform(0,9.9),r.exponential(.22)+.03,r.uniform(-.5,.5),r.uniform(900,5200),r.uniform(.0015,.010)) for _ in range(330)]
bed=norm(band(r.normal(size=N),60,420))*(.5+.5*slow(5)); chirp=[]
for k,(f0,rate) in enumerate(((4150,2.1),(4520,1.7),(3900,2.6))):
    ph=(t*rate+k*.37)%1; chirp.append(np.sin(2*np.pi*f0*t)*(ph<.42)*np.sin(np.pi*np.clip(ph/.42,0,1))*np.clip(np.sin(2*np.pi*33*t),0,1))
for ch in(0,1):
    x=.20*bed+.05*norm(band(r.normal(size=N),1500,7000))*(.4+.6*slow(8))
    for a,g,p,f,d in cr:
        i=int(a*sr);n=min(int(d*9*sr),N-i);e=np.exp(-np.arange(n)/(d*sr));x[i:i+n]+=min(g,1)*(.6+(.5*p if ch else -.5*p))*e*(.6*r.normal(size=n)*.5+.6*np.sin(2*np.pi*f*np.arange(n)/sr))
    for k,c in enumerate(chirp): x+=c*(.018,.012,.009)[k]*((1.3,.7) if k%2 else (.7,1.3))[ch]
    x+=.075*norm(band(r.normal(size=N),250,1400))*slow(1.4)**2
    out.append(x)
y=np.stack(out,1);y=np.tanh(y*1.3);y*=.7/np.abs(y).max();fa=np.clip(t/.5,0,1)*np.clip((10-t)/.8,0,1);y*=fa[:,None]
w=wave.open('suara.wav','wb');w.setnchannels(2);w.setsampwidth(2);w.setframerate(sr);w.writeframes((y*32767).astype('<i2').tobytes());w.close()
