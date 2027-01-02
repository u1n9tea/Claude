"""Suara video dari laju motor yang sama dengan malam.js.  Pakai: python3 buat_suara.py keluar.wav"""
import sys,numpy as np
from scipy.signal import butter,sosfilt,sosfiltfilt,fftconvolve
from scipy.io import wavfile
SR=48000;T=10.;N=int(SR*T);t=np.arange(N)/SR;r=np.random.default_rng(3)
ss=lambda x:(lambda u:u*u*(3-2*u))(np.clip(x,0,1))
v=40+70*ss((t-3.6)/3.5);gas=np.clip(np.gradient(v,t)/30,0,1);gas=.28+.72*ss(gas*1.3)*(t<7.3)+.45*ss((t-7.0)/.3)*(t>=7.0);gas=np.clip(gas,0,1)
bp=lambda x,a,b,o=2:sosfilt(butter(o,[a,b],'band',fs=SR,output='sos'),x);lp=lambda x,f,o=2:sosfilt(butter(o,f,'low',fs=SR,output='sos'),x);hp=lambda x,f,o=2:sosfilt(butter(o,f,'high',fs=SR,output='sos'),x)
g_=sosfiltfilt(butter(2,3,'low',fs=SR,output='sos'),gas)
# CVT: putaran melompat begitu gas dibuka, lalu naik pelan mengejar laju
rpm=4700+1500*ss((t-3.45)/.7)+33*(v-40)+35*lp(r.normal(size=N),4)*60;ph=np.cumsum(rpm/120)/SR
k=np.floor(ph).astype(int);f=ph-k;amp=(1+.16*r.normal(size=k.max()+2))[k];jit=(.018*r.normal(size=k.max()+2))[k];f=np.clip(f+jit,0,1)
# ledakan satu silinder: dorongan tajam, balikan, lalu langkah isap
nz=r.normal(size=N)
burst=amp*(np.exp(-f*16)*np.sin(2*np.pi*f*3.1)*1.5+np.exp(-((f-.30)/.07)**2)*-.45+.25*np.exp(-((f-.55)/.10)**2))
blow=np.exp(-f*11)*nz*amp;intake=np.exp(-((f-.55)/.12)**2)*nz
knal=.75*lp(burst,420)+.7*bp(burst,90,190)+1.5*bp(burst,260,420)+1.5*bp(burst,600,1000)+.9*bp(burst,1300,2000)*(.3+g_)+.8*bp(blow,180,900)+.50*bp(blow,900,2600)*(.4+g_)
knal=np.tanh(knal*(1.1+1.5*g_))*(.50+.50*g_)
mek=.10*bp(intake,350,1400)*(.3+g_)+.05*bp((np.sin(2*np.pi*ph*2)>.97)*nz,2500,6000)
cvt=.018*np.sin(2*np.pi*np.cumsum(v*13.5+120)/SR)*(.3+.7*(v-40)/70)+.010*np.sin(2*np.pi*np.cumsum(v*20.3+190)/SR)
mesin=knal+mek+cvt*(1+.3*lp(nz,12)*20)
def wide(fn):return np.stack([fn(r.normal(size=N)) for _ in range(2)],1)
sp=(v/110)[:,None];gust=1+.35*np.clip(lp(r.normal(size=N),1.6)*110,-1.5,1.5)[:,None]
angin=(wide(lambda x:lp(hp(x,60),420))*1.1+wide(lambda x:bp(x,500,1700))*.35*sp)*sp**2*gust
basah=(wide(lambda x:bp(x,1800,6500))*.16+wide(lambda x:hp(x,6000))*.06)*sp**1.1*(1+.18*lp(r.normal(size=N),7)*50)[:,None]
kota=wide(lambda x:lp(hp(x,45),170))*.05
s=np.cumsum(v/3.6)/SR;w=np.exp(-(((s%20)-10)/2.2)**2)[:,None]*sp**1.5;lewat=wide(lambda x:bp(x,220,1100))*w*.30
# sudut dengar per adegan: [mulai, akhir, mesin, angin, basah, lewat, pan, tumpul(Hz)]
A=[(0,2.25,(.34,.62),.25,.7,.5,(.10,.15),3800),(2.25,4.5,(.72,.80),.30,.9,.9,(-.18,.22),9000),(4.5,7.5,(.66,.74),1.0,.45,.9,(0,0),2600),(7.5,10.01,(1.0,.34),.35,.9,.6,(.05,.18),9000)]
out=np.zeros((N,2))
for a,b,m,wa,wb,wl,pn,cut in A:
    u=np.clip((t-a)/(b-a),0,1);e=np.clip((t-a)/.03+.5,0,1)*np.clip((b-t)/.03+.5,0,1)
    if a==0:e=np.clip(t/.25,0,1)*np.clip((b-t)/.03+.5,0,1)
    M=lp(mesin,cut)*(m[0]+(m[1]-m[0])*u);p=(pn[0]+(pn[1]-pn[0])*u);st=np.stack([M*np.sqrt((1-p)/2),M*np.sqrt((1+p)/2)],1)*1.41
    out+=(st*.62+angin*wa*1.6+basah*wb*1.9+lewat*wl*1.5)*e[:,None]
out+=kota
ir=np.stack([r.normal(size=int(SR*.9))*np.exp(-np.arange(int(SR*.9))/SR*6.5) for _ in range(2)],1);ir[:int(.018*SR)]=0;ir/=np.sqrt((ir**2).sum(0))
wet=np.stack([fftconvolve(lp(out[:,i],3500),ir[:,i])[:N] for i in range(2)],1);out=out+.16*wet
out=sosfilt(butter(2,32,'high',fs=SR,output='sos'),out,axis=0);out*=np.clip((T-t)/.7,0,1)[:,None]**.8
out=np.tanh(out/np.percentile(abs(out),99.3)*.95)*.84;wavfile.write(sys.argv[1],SR,(out*32767).astype('<i2'))
for a in np.arange(0,10,1.):
    i=(t>=a)&(t<a+1);x=out[i].mean(1);F=abs(np.fft.rfft(x*np.hanning(len(x))));fr=np.fft.rfftfreq(len(x),1/SR);lo=(fr>25)&(fr<95);print(int(a),'km/jam',round(v[i].mean()),'ledakan/dtk',round(rpm[i].mean()/120),'puncak nada',round(fr[lo][F[lo].argmax()]),'RMS dB',round(20*np.log10(np.sqrt((out[i]**2).mean())),1),'pusat spektrum',round((F*fr).sum()/F.sum()))
