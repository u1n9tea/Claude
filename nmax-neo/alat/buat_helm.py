"""Helm full face pengendara dari signed distance field -> helm.glb.  Pakai: python3 buat_helm.py keluar.glb
Koordinat kerja: x kanan, y maju, z atas (glTF: x, z, -y)."""
import sys,json,struct,numpy as np
from skimage import measure
A=lambda *p:np.array(p,float)
rs=np.random.default_rng(7)
# ---------- alat SDF ----------
ln=np.linalg.norm
def cap(p,a,b,r0,r1=None):
    r1=r0 if r1 is None else r1;ab=b-a;t=np.clip(((p-a)@ab)/(ab@ab),0,1);return ln(p-a-t[:,None]*ab,axis=1)-(r0+(r1-r0)*t)
def ell(p,c,r,R=None):
    q=p-c
    if R is not None:q=q@R
    k=ln(q/r,axis=1);return k*(k-1)/np.maximum(ln(q/r**2,axis=1),1e-9)
def box(p,c,h,r,R=None):
    q=p-c
    if R is not None:q=q@R
    d=abs(q)-(np.array(h)-r);return ln(np.maximum(d,0),axis=1)+np.minimum(d.max(1),0)-r
def smin(a,b,k):
    h=np.maximum(k-abs(a-b),0)/k;return np.minimum(a,b)-h*h*h*k/6
def U(k,*d):
    o=d[0]
    for e in d[1:]:o=smin(o,e,k)
    return o
W_=rs.normal(size=(10,3));W_/=ln(W_,axis=1)[:,None];F_=rs.uniform(.6,1.7,10);H_=rs.uniform(0,7,10)
def noise(p,f):
    o=0
    for w,a,h in zip(W_,F_,H_):o=o+np.sin(p@w*f*a+h+1.3*np.sin(p@np.roll(w,1)*f*.7+h*2))
    return o/4.5
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def rx(a):c,s=np.cos(a),np.sin(a);return np.array([[1,0,0],[0,c,-s],[0,s,c]])
def rz(a):c,s=np.cos(a),np.sin(a);return np.array([[c,-s,0],[s,c,0],[0,0,1]])
HD=A(0,0,0)
# helm full face
HR=rx(-.10)
def helmbase(p):
    q=(p-HD)@HR;o=U(.05,ell(q,A(0,-.008,.020),A(.126,.152,.130)),ell(q,A(0,.030,-.055),A(.108,.126,.080)));o=U(.03,o,ell(q,A(0,.082,-.082),A(.070,.078,.045)))
    o=U(.02,o,ell(q,A(0,-.128,.045),A(.075,.050,.022)));return np.maximum(o,-(q[:,2]+.120+.10*(q[:,1])*.3)),q
def kaca(q):
    az=np.arctan2(abs(q[:,0]),q[:,1]+.02);top=.072-.030*ss(.5,1.5,az);bot=-.040+.022*ss(.3,1.5,az);return np.maximum(np.maximum(q[:,2]-top,bot-q[:,2]),(az-1.52)*.12)
def helm(p):
    d,q=helmbase(p);k=kaca(q);d=d+.0065*ss(.0035,-.0015,k)
    for x0 in(-.030,.030):d=np.maximum(d,-box(q,A(x0,.085,.118),[.013,.030,.030],.006,rx(-.5))+0)
    d=np.maximum(d,-box(q,A(0,.155,-.082),[.030,.030,.0075],.005));d=np.maximum(d,-(ell(q,A(0,0,-.115),A(.090,.105,.060))))
    return d-.0014*ss(.003,.0,abs(abs(q[:,0])-.060-.15*(q[:,2]-.05)*0)-.0012)*ss(.05,.10,q[:,2])
def visor(p):
    d,q=helmbase(p);return np.maximum(np.maximum(d+.0005,-(d+.012)),kaca(q)+.0025)
# ---------- permukaan ----------
def mesh(f,lo,hi,h):
    ax=[np.arange(l,u+h,h) for l,u in zip(lo,hi)];sh=tuple(map(len,ax));G=np.stack(np.meshgrid(*ax,indexing='ij'),-1).reshape(-1,3)
    D=np.concatenate([f(G[i:i+400000]) for i in range(0,len(G),400000)]).reshape(sh);v,t,_,_=measure.marching_cubes(D,0,spacing=(h,)*3);v=v+np.array(lo)
    for _ in range(2):v=v-f(v)[:,None]*norm(f,v)*.8
    n=norm(f,v);e=np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]]);
    if (e*n[t[:,0]]).sum(1).mean()<0:t=t[:,::-1]
    return v,n,t
def norm(f,v,e=.0012):
    g=np.stack([f(v+e*np.eye(3)[i])-f(v-e*np.eye(3)[i]) for i in range(3)],1);return g/np.maximum(ln(g,axis=1),1e-9)[:,None]
out=[]
def put(name,v,n,t,c=None,uv=None,sym=False):
    c=np.ones((len(v),3)) if c is None else c;out.append((name,v,n,t,c,uv))
    if sym:m=A(-1,1,1);out.append((name,v*m,n*m,t[:,::-1],c,uv))
def proj(f,p,off=0,it=8):
    p=np.array(p,float)
    for _ in range(it):p=p-f(p)[:,None]*norm(f,p)
    return p+norm(f,p)*off
mixc=lambda a,b,m:a+(b-a)*m[:,None]
HJ_,MER=A(.012,.012,.014),A(.34,.010,.012)
v,n,t=mesh(helm,tuple(HD-A(.145,.20,.155)),tuple(HD+A(.145,.20,.175)),.0030);q=(v-HD)@HR;X=abs(q[:,0]);c=np.tile(A(.74,.75,.77),(len(v),1))
k=kaca(q);s1=q[:,2]-.045+.55*(q[:,1]+.02)
w_=.0022;pt_=lambda x,a,b:ss(a-w_,a+w_,x)*ss(b+w_,b-w_,x);at_=ss(.045,.055,q[:,2]);full=lambda z:np.tile(z,(len(v),1))
sw=q[:,2]+.45*q[:,1]+.030;sd=ss(.040,.050,X)
c=mixc(c,full(HJ_),np.maximum(ss(.030+w_,.030-w_,X)*at_,pt_(sw,-.030,0)*sd));c=mixc(c,full(MER),np.maximum(pt_(X,.032,.039)*at_,pt_(sw,-.043,-.034)*sd));c=mixc(c,full(HJ_),np.maximum(ss(-.096,-.100,q[:,2]),ss(.0085,.0045,k)))
c[helmbase(v)[0]<-.0075]=HJ_;put('R_Helm',v,n,t,c)
v,n,t=mesh(visor,tuple(HD-A(.145,.06,.09)),tuple(HD+A(.145,.19,.12)),.0030);put('R_Visor',v,n,t,None)
for s_ in(1,-1):   # engsel kaca
    c0=HD+HR@A(s_*.1185,-.006,.018);a=np.linspace(0,2*np.pi,29)[:-1];rr=[(.0,.019),(.0045,.018),(.006,.014),(.0062,.0)];V=np.array([[c0+A(s_*x,0,0)+HR@A(0,r*np.cos(w),r*np.sin(w)) for w in a] for x,r in rr]);V=V.reshape(-1,3);T=[]
    for i in range(3):
        for j in range(28):k2=(j+1)%28;T+=[[i*28+j,i*28+k2,i*28+28+j],[i*28+k2,i*28+56-28+k2,i*28+28+j]]
    T=np.array(T);T=T if s_>0 else T[:,::-1];N=np.zeros_like(V);N[:,0]=s_;put('R_HelmHitam',V,N,T,np.tile(HJ_,(len(V),1)))
# nama di belakang helm
nx,nz=49,15;gx,gz=np.meshgrid(np.linspace(-.066,.066,nx),np.linspace(-.060,-.016,nz));g=np.c_[gx.ravel(),np.full(gx.size,-.19),gz.ravel()]
for _ in range(60):g[:,1]+=np.clip(helm(g),-.02,.02)*.8
g[:,1]-=.0012;uv=np.c_[(gx.ravel()+.066)/.132,1-(gz.ravel()+.060)/.044];t=[]
for i in range(nz-1):
    for j in range(nx-1):a=i*nx+j;t+=[[a,a+1,a+nx],[a+1,a+nx+1,a+nx]]
put('R_Nama',g,norm(helm,g,.004),np.array(t),None,uv)
# ---------- tulis GLB ----------
BUF=bytearray();acc=[];bv=[]
def add(a,ty,ct,tgt,mm=False,nz_=False):
    while len(BUF)%4:BUF.append(0)
    bv.append(dict(buffer=0,byteOffset=len(BUF),byteLength=a.nbytes,target=tgt));BUF.extend(a.tobytes());d=dict(bufferView=len(bv)-1,componentType=ct,count=len(a),type=ty)
    if mm:d.update(min=a.min(0).tolist(),max=a.max(0).tolist())
    if nz_:d['normalized']=True
    acc.append(d);return len(acc)-1
names=sorted({o[0] for o in out});nodes=[];meshes=[];tot=0
for nm in names:
    V,N,T,C,UV=[],[],[],[],[];o0=0
    for o in out:
        if o[0]!=nm:continue
        V.append(o[1]);N.append(o[2]);T.append(o[3]+o0);C.append(o[4]);UV.append(o[5]);o0+=len(o[1])
    g=lambda x:np.c_[x[:,0],x[:,2],-x[:,1]].astype('<f4');V=np.vstack(V);N=np.vstack(N);T=np.vstack(T);C=np.clip(np.vstack(C),0,1);C=np.c_[C,np.ones(len(C))];tot+=len(T)
    at=dict(POSITION=add(g(V),'VEC3',5126,34962,True),NORMAL=add(np.c_[np.round(g(N)*127),np.zeros(len(N))].astype('i1'),'VEC3',5120,34962,nz_=True) if 0 else add(g(N),'VEC3',5126,34962),COLOR_0=add(np.round(C*65535).astype('<u2'),'VEC4',5123,34962,nz_=True))
    if UV[0] is not None:at['TEXCOORD_0']=add(np.vstack(UV).astype('<f4'),'VEC2',5126,34962)
    meshes.append(dict(name=nm,primitives=[dict(attributes=at,indices=add(T.reshape(-1).astype('<u4'),'SCALAR',5125,34963),material=len(meshes))]));nodes.append(dict(name=nm,mesh=len(meshes)-1))
J=json.dumps(dict(asset=dict(version='2.0'),scene=0,scenes=[dict(nodes=list(range(len(nodes))))],nodes=nodes,meshes=meshes,materials=[dict(name=n) for n in names],accessors=acc,bufferViews=bv,buffers=[dict(byteLength=len(BUF))])).encode();J+=b' '*(-len(J)%4)
while len(BUF)%4:BUF.append(0)
open(sys.argv[1],'wb').write(struct.pack('<4sII',b'glTF',2,28+len(J)+len(BUF))+struct.pack('<I4s',len(J),b'JSON')+J+struct.pack('<I4s',len(BUF),b'BIN\0')+BUF);print('segitiga',tot,'MB',round(len(BUF)/1e6,1))
