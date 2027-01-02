"""Pengendara NMAX Neo dari signed distance field -> pengendara.glb.  Pakai: python3 buat_pengendara.py motor-neo.glb keluar.glb
Koordinat kerja: x kanan, y maju, z atas (glTF: x, z, -y)."""
import sys,json,struct,numpy as np,trimesh
from skimage import measure
A=lambda *p:np.array(p,float)
rs=np.random.default_rng(7)
# ---------- posisi grip diambil dari model motor ----------
sc=trimesh.load(sys.argv[1],force='scene');P=[]
for n in sc.graph.nodes_geometry:
    M,g=sc.graph[n];me=sc.geometry[g]
    if getattr(me.visual,'material',None) is not None and me.visual.material.name.startswith('Seat'):P.append(trimesh.transform_points(me.vertices,M))
P=np.vstack(P);P=np.c_[P[:,0],-P[:,2],P[:,1]];P=P[(P[:,0]>.262)&(P[:,2]>.98)]
GC=(P.min(0)+P.max(0))/2;GA=np.linalg.svd(P-P.mean(0),full_matrices=False)[2][0];GA*=np.sign(GA[0]);UP=A(0,0,1);UP=UP-GA*(UP@GA);UP/=np.linalg.norm(UP);GF=np.cross(UP,GA);GF*=np.sign(GF[1])
GC=P.mean(0);print('grip',GC.round(3),GA.round(3))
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
def ik(a,b,l1,l2,pole):
    d=b-a;D=ln(d);d=d/D;x=(l1*l1-l2*l2+D*D)/(2*D);h=np.sqrt(max(l1*l1-x*x,1e-4));q=pole-d*(pole@d);return a+d*x+q/ln(q)*h
def folds(p,a,b,f,amp,c,w):   # kerutan kain melintang anggota badan, paling dalam di sekitar sendi c
    d=b-a;L=ln(d);d=d/L;r=p-a;t=r@d;s_=np.cross(d,A(.3,.2,1.));s_/=ln(s_);u=np.cross(d,s_);ph=np.arctan2(r@u,r@s_);k=np.exp(-((t-c*L)/w)**2)
    n=noise(p,13);s=np.sin(t*f*.46+2.6*n+.9*np.sin(ph+c*5)+.5*np.sin(2*ph));m=ss(-.25,.35,np.sin(ph*1.5+t*f*.21+3*n));return -amp*(k*.95+.10)*(1-abs(s))**1.7*m
# ---------- kerangka ----------
HIP=A(0,-.285,.855);CH=A(0,-.215,1.175);NK=A(0,-.155,1.405);HD=A(0,-.105,1.572)
SH=A(.178,-.185,1.325);WR=GC-GF*.072+UP*.020-GA*.004;EL=ik(SH,WR,.295,.265,A(.75,-.35,-.75))
HJ=A(.095,-.265,.845);AN=A(.262,.075,.338);KN=ik(HJ,AN,.425,.415,A(.28,.9,.35))
print('siku',EL.round(3),'lutut',KN.round(3))
mir=lambda p:np.c_[abs(p[:,0]),p[:,1:]]
def jaket(p):
    q=mir(p)
    t=U(.09,ell(p,A(0,-.285,.93),A(.172,.132,.14)),ell(p,A(0,-.258,1.04),A(.176,.132,.16)),ell(p,A(0,-.222,1.19),A(.180,.132,.17)),ell(p,A(0,-.185,1.305),A(.150,.100,.095)))
    t=U(.07,t,cap(q,A(.05,-.175,1.365),SH,.062,.072),ell(q,A(.075,-.140,1.20),A(.090,.060,.10)))
    t=U(.03,t,cap(p,A(0,-.165,1.37),A(0,-.150,1.425),.073,.068))                       # kerah
    s=np.sin(p[:,2]*34+2.4*noise(p*A(.7,.7,1.),10)+p[:,0]*5);f=-.0075*(1-abs(s))**1.8*ss(1.16,.95,p[:,2])*ss(-.3,.4,noise(p,8)+.25)-.0030*(1-abs(np.sin(p[:,0]*40+p[:,2]*26+2*noise(p,12))))**2*ss(1.02,1.16,p[:,2])*ss(1.33,1.22,p[:,2])
    t=t+f
    a=U(.03,cap(q,SH,EL,.068,.059),cap(q,EL,WR-(WR-EL)*.10,.058,.043))
    a=a+folds(q,SH,EL,120,.0075,.95,.075)+folds(q,EL,WR,125,.0065,.05,.07)+folds(q,EL,WR,150,.0050,.85,.05)+.0025*noise(q,26)
    a=U(.012,a,cap(q,WR-(WR-EL)*.16,WR-(WR-EL)*.06,.041,.040))
    hem=p[:,2]-.835-.25*(-p[:,1]-.285)*0
    o=U(.045,t,a);o=U(.008,o,np.maximum(abs(ell(p,A(0,-.285,.93),A(.158,.118,.13))+.0)-.006,abs(p[:,2]-.862)-.020)) if 0 else o
    return np.maximum(o,-(hem))
def celana(p):
    q=mir(p);t=U(.06,ell(p,A(0,-.285,.855),A(.162,.125,.108)),cap(q,HJ,KN,.087,.066))
    a=U(.05,t,cap(q,KN,AN+A(0,0,.03),.066,.052),ell(q,KN+A(0,.006,.0),A(.064,.060,.066)))
    a=a+folds(q,HJ,KN,85,.0080,.10,.10)+folds(q,HJ,KN,105,.0060,.95,.07)+folds(q,KN,AN,100,.0065,.03,.06)+folds(q,KN,AN,95,.0085,.93,.10)+.003*noise(q,22)
    return np.maximum(a,AN[2]-.012-p[:,2]+.10*(p[:,1]-AN[1]))
def sepatu(p):
    R=rz(-.10);c=A(.236,.155,.245);q=(p-c)@R
    sol=np.maximum(box(q,A(0,0,.006),[.046-0,.142,.014],.010),0*q[:,0]-1);w=1-.25*ss(.03,.14,q[:,1])-.18*ss(-.02,-.14,q[:,1])*0
    q2=np.c_[q[:,0]/w,q[:,1:]];sol=box(q2,A(0,0,.008),[.046,.142,.015],.012)*.85
    up=U(.03,ell(q,A(0,.075,.034),A(.041,.062,.034)),cap(q,A(0,-.085,.050),A(0,.05,.040),.037,.034),cap(q,A(.004,-.085,.05),(AN-c)@R+A(0,0,.02),.040,.043))
    up=np.maximum(up,-(q[:,2]-.004));lace=0.0022*(abs(np.sin(q[:,1]*150))**6)*ss(.02,-.0,abs(q[:,0])-.016)*ss(-.05,-.02,q[:,1])*ss(.075,.05,q[:,1])
    return U(.006,sol,up-lace)
def sarung(p):
    o=None;fw=GC
    for i in range(4):
        r=[.0100,.0106,.0104,.0094][i];off=GA*(-.030+.0215*i);R0=.0178+r;an=np.linspace(1.75,-1.75,9);pts=[fw+off+R0*(GF*np.cos(a)+UP*np.sin(a)) for a in an]
        k=None
        for j in range(8):k=cap(p,pts[j],pts[j+1],r,r*.96) if k is None else smin(k,cap(p,pts[j],pts[j+1],r,r*.96),.004)
        k=smin(k,cap(p,pts[0],WR+off*.55+UP*.010+GF*.018,r*1.05,r*1.45),.012);k=U(.004,k,ell(p,pts[1]+UP*.003,A(.0118,.0118,.0108)))
        o=k if o is None else smin(o,k,.006)
    o=smin(o,box(p,(WR+GC)/2+UP*.024-GF*.004,[.040,.034,.013],.012,np.c_[GA,GF,UP]),.018)
    th=[WR+GF*.012-GA*.022-UP*.004,GC-GA*.050-GF*.028-UP*.010,GC-GA*.046-GF*.004-UP*.030,GC-GA*.036+GF*.020-UP*.024]
    for j in range(3):o=smin(o,cap(p,th[j],th[j+1],.0125-.001*j,.0115-.001*j),.010)
    o=smin(o,cap(p,WR+GF*.018,WR-(WR-EL)*.10,.030,.034),.02);o=U(.004,o,cap(p,WR-(WR-EL)*.02,WR-(WR-EL)*.07,.0365,.0375))
    return o+.0008*noise(p,120)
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
leher=lambda p:cap(p,A(0,-.165,1.36),A(0,-.118,1.50),.060,.064)+.002*abs(np.sin(p[:,2]*110))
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
def seam(f,pts,r=.0016,off=.0004,mt='R_Tali',sym=False,N=70,c=(.05,.05,.055)):
    pts=np.array(pts,float);s=np.r_[0,np.cumsum(ln(np.diff(pts,axis=0),axis=1))];u=np.linspace(0,s[-1],N);q=np.stack([np.interp(u,s,pts[:,i]) for i in range(3)],1);q=proj(f,q,off)
    T=np.gradient(q,axis=0);T/=ln(T,axis=1)[:,None];B=norm(f,q);S_=np.cross(T,B);a=np.linspace(0,2*np.pi,7)[:-1];nn=np.cos(a)[None,:,None]*B[:,None]+np.sin(a)[None,:,None]*S_[:,None];v=q[:,None]+r*nn;t=[]
    for i in range(N-1):
        for j in range(6):k=(j+1)%6;t+=[[i*6+j,i*6+k,i*6+6+j],[i*6+k,i*6+6+k,i*6+6+j]]
    put(mt,v.reshape(-1,3),nn.reshape(-1,3),np.array(t),np.tile(c,(N*6,1)),sym=sym)
mixc=lambda a,b,m:a+(b-a)*m[:,None]
v,n,t=mesh(jaket,(-.56,-.46,.82),(.56,.16,1.46),.0048);q=mir(v)
HIT,ABU,PUT,MER=A(.016,.017,.020),A(.075,.080,.088),A(.62,.64,.66),A(.34,.010,.012)
dS=((q-SH)@(EL-SH))/((EL-SH)@(EL-SH));arm=ss(.018,.008,cap(q,SH,EL,.068,.059))*(q[:,0]>.15)
e_=.0045;hb=v[:,2]-1.262-.12*q[:,0];atas=ss(.44,.42,dS);c=np.tile(HIT,(len(v),1));c=mixc(c,np.tile(ABU,(len(v),1)),ss(-e_,e_,hb)*atas);pita=lambda x,a,b,w:ss(a-w,a+w,x)*ss(b+w,b-w,x)
c=mixc(c,np.tile(PUT,(len(v),1)),np.maximum(pita(hb,-.019,0,e_)*atas,pita(dS,.43,.50,.012)*arm));c=mixc(c,np.tile(MER,(len(v),1)),pita(dS,.53,.560,.012)*arm)
c*=(1+.10*noise(v,60))[:,None];put('R_Jaket',v,n,t,c)
v,n,t=mesh(celana,(-.46,-.44,.30),(.46,.30,.99),.0055);c=np.tile(A(.020,.024,.034),(len(v),1));kn=ss(.085,.0,ln(mir(v)-KN-A(0,.03,.01),axis=1));c=mixc(c,np.tile(A(.045,.052,.068),(len(v),1)),kn*.7)*(1+.12*noise(v,70))[:,None];put('R_Celana',v,n,t,c)
lo=GC-.115;hi=GC+.115;v,n,t=mesh(sarung,lo-A(.0,.06,0),hi,.0028);c=np.tile(A(.014,.014,.016),(len(v),1));back=((v-GC)@UP>.026)&((v-WR)@GF>.03);c[back]=A(.055,.058,.064);put('R_Sarung',v,n,t,c,sym=True)
v,n,t=mesh(sepatu,(.16,-.03,.215),(.33,.33,.44),.0036);c=np.tile(A(.022,.022,.025),(len(v),1));c[v[:,2]<.262]=A(.55,.55,.54);put('R_Sepatu',v,n,t,c,sym=True)
v,n,t=mesh(leher,(-.08,-.25,1.33),(.08,-.03,1.56),.005);put('R_Sarung',v,n,t,np.tile(A(.012,.012,.014),(len(v),1)))
v,n,t=mesh(helm,tuple(HD-A(.145,.20,.155)),tuple(HD+A(.145,.20,.175)),.0030);q=(v-HD)@HR;X=abs(q[:,0]);c=np.tile(A(.74,.75,.77),(len(v),1))
k=kaca(q);s1=q[:,2]-.045+.55*(q[:,1]+.02);HJ_=A(.012,.012,.014)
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
# jahitan, ritsleting, garis pantul
seam(jaket,[(0,-.09,1.41),(0,-.04,1.25),(0,-.08,1.05),(0,-.13,.88)],.0026,.0006);seam(jaket,[(0,-.30,1.24),(0,-.36,1.08),(0,-.40,.90)],.0012)
for o_ in(0,-.019):seam(jaket,[(0,-.33,1.262+o_),(.08,-.31,1.2716+o_),(.16,-.26,1.281+o_)],.0011,sym=True)
seam(jaket,[(.165,-.25,1.38),(.165,-.31,1.27),(.150,-.33,1.14),(.140,-.36,.96)],.0012,sym=True);seam(celana,[HJ+A(.09,0,0),(HJ+KN)/2+A(.08,0,0),KN+A(.07,0,0),(KN+AN)/2+A(.06,0,0),AN+A(.05,0,.05)],.0012,sym=True,c=(.06,.07,.09))
# nama di punggung: bidang yang dibungkuskan ke jaket
nx,nz=61,21;gx,gz=np.meshgrid(np.linspace(-.118,.118,nx),np.linspace(1.135,1.215,nz));f0=lambda p:jaket(p);g=np.c_[gx.ravel(),np.full(gx.size,-.44),gz.ravel()]
for _ in range(60):g[:,1]+=np.clip(f0(g),-.02,.02)*.8
from scipy.ndimage import gaussian_filter
Y=gaussian_filter(g[:,1].reshape(nz,nx),1.5,mode='nearest');Y=np.minimum(Y,g[:,1].reshape(nz,nx))-.0016;v=np.c_[gx.ravel(),Y.ravel(),gz.ravel()];uv=np.c_[(gx.ravel()+.118)/.236,1-(gz.ravel()-1.135)/.080];t=[]
for i in range(nz-1):
    for j in range(nx-1):a=i*nx+j;t+=[[a,a+1,a+nx],[a+1,a+nx+1,a+nx]]
put('R_Nama',v,norm(jaket,v,.006),np.array(t),None,uv)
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
open(sys.argv[2],'wb').write(struct.pack('<4sII',b'glTF',2,28+len(J)+len(BUF))+struct.pack('<I4s',len(J),b'JSON')+J+struct.pack('<I4s',len(BUF),b'BIN\0')+BUF);print('segitiga',tot,'MB',round(len(BUF)/1e6,1))
