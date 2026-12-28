# Sawah terasering saat matahari terbit.
# python scene.py <warna|data> <skala> <sampel> <keluar.png>   data: R=jarak G=air B=tanaman
import bpy,sys,math,numpy as np
from mathutils import Matrix,Euler
mode,scale,spp,out=sys.argv[1],float(sys.argv[2]),int(sys.argv[3]),sys.argv[4]
R=np.random.default_rng(21); EYE=3.4; TH=.52; ST=.62
bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene; C=S.collection
S.render.engine='CYCLES'; S.cycles.samples=spp; S.cycles.use_denoising=mode=='warna'; S.cycles.max_bounces=5; S.render.film_transparent=True
S.render.resolution_x=int(1080*scale); S.render.resolution_y=int(1920*scale); S.render.image_settings.file_format='PNG'; S.render.image_settings.color_mode='RGBA'
S.view_settings.view_transform='Standard' if mode=='warna' else 'Raw'; S.view_settings.exposure=-1 if mode=='warna' else 0
cd=bpy.data.cameras.new('c'); cam=bpy.data.objects.new('c',cd); C.objects.link(cam); S.camera=cam; cd.sensor_fit='VERTICAL'; cd.angle=2*math.atan(TH); cd.clip_end=9000; cd.shift_y=-.14
cam.location=(0,0,EYE); cam.rotation_euler=(math.pi/2,0,0)
SUN=np.array([.082,1,.115]); SUN/=np.linalg.norm(SUN)
# ---- noise vektor
def hsh(i,j,s): 
    n=(i*374761393+j*668265263+s*1274126177)&0xffffffff; n=((n^(n>>13))*1274126177)&0xffffffff; return ((n^(n>>16))&0xffff)/65535.
def vn(x,y,s=0):
    x=np.asarray(x,float);y=np.asarray(y,float);i=np.floor(x).astype(np.int64);j=np.floor(y).astype(np.int64);f=x-i;g=y-j;f=f*f*(3-2*f);g=g*g*(3-2*g)
    return (hsh(i,j,s)*(1-f)+hsh(i+1,j,s)*f)*(1-g)+(hsh(i,j+1,s)*(1-f)+hsh(i+1,j+1,s)*f)*g
def fb(x,y,s=0,o=4): return sum(.5**(k+1)*vn(x*2.03**k+k*17.1,y*2.03**k+k*9.7,s+k) for k in range(o))
# ---- langit (dipakai untuk cahaya dan pantulan di air)
w=bpy.data.worlds.new('w'); S.world=w; w.use_nodes=True; nt=w.node_tree; bg=nt.nodes.get('Background') or nt.nodes.new('ShaderNodeBackground')
hh,ww=512,1024; el=(np.arange(hh)+.5)/hh*math.pi-math.pi/2; az=(np.arange(ww)+.5)/ww*2*math.pi-math.pi; A,E=np.meshgrid(az,el)
d=np.stack([np.cos(E)*np.sin(A),np.cos(E)*np.cos(A),np.sin(E)],-1); mu=(d@SUN).clip(-1,1); e=np.clip(d[...,2],0,1)
lerp=lambda a,b,t:np.asarray(a)*(1-t[...,None])+np.asarray(b)*t[...,None]
sky=lerp((1.0,.56,.27),(.34,.44,.62),np.clip(e*3.2,0,1)**.7); sky=lerp(sky,(.13,.22,.42),np.clip(e*1.3-.2,0,1)); sky+=np.asarray((1.0,.45,.14))*(2.4*np.exp((mu-1)*60)+.55*np.exp((mu-1)*7))[...,None]
cl=np.clip((fb(A*7,E*22,3,5)-.46)*4,0,1)*np.clip(e*8,0,1)*np.clip(1.5-e*1.5,0,1); sky=sky*(1-.45*cl[...,None])+np.asarray((1.,.50,.30))*(cl*(.25+.9*np.exp((mu-1)*4)))[...,None]
sky[d[...,2]<0]*=.25
im=bpy.data.images.new('sky',ww,hh,float_buffer=True); im.colorspace_settings.name='Linear Rec.709'; im.pixels.foreach_set(np.dstack([sky,np.ones((hh,ww))]).astype(np.float32).ravel()); im.pack()
te=nt.nodes.new('ShaderNodeTexEnvironment'); te.image=im; nt.links.new(te.outputs[0],bg.inputs[0]); bg.inputs[1].default_value=1.7
mp=nt.nodes.new('ShaderNodeMapping'); tc=nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(tc.outputs['Generated'],mp.inputs[0]); nt.links.new(mp.outputs[0],te.inputs[0]); 
# equirect Blender: tengah gambar = +X; diputar supaya matahari berada di +Y
mp.inputs['Rotation'].default_value=(0,0,-math.pi/2)
sl=bpy.data.lights.new('s','SUN'); sl.energy=11; sl.angle=.03; sl.color=(1,.62,.32); so=bpy.data.objects.new('s',sl); C.objects.link(so)
from mathutils import Vector
so.rotation_mode='QUATERNION'; so.rotation_quaternion=Vector((.082,1,.30)).to_track_quat('Z','Y')
# ---- material
TAG={}
def base(name,tag): m=bpy.data.materials.new(name); m.use_nodes=True; TAG[name]=tag; return m,m.node_tree.nodes,m.node_tree.links,next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
def mat(name,cols,sc,rough=(.5,.9),bump=.4,dist=.02,trans=0,rand=0,tag=0,fog=0):
    m,N,L,p=base(name,tag); g=N.new('ShaderNodeNewGeometry'); n=N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=sc; n.inputs['Detail'].default_value=8; L.new(g.outputs['Position'],n.inputs['Vector']); v=n.outputs[0]
    if rand: 
        oi=N.new('ShaderNodeObjectInfo'); a=N.new('ShaderNodeMath'); a.operation='MULTIPLY_ADD'; a.inputs[1].default_value=rand; L.new(oi.outputs['Random'],a.inputs[0]); b=N.new('ShaderNodeMath'); b.operation='MULTIPLY'; b.inputs[1].default_value=1-rand; L.new(v,b.inputs[0]); L.new(b.outputs[0],a.inputs[2]); v=a.outputs[0]
    r=N.new('ShaderNodeValToRGB'); e=r.color_ramp.elements
    while len(e)<len(cols): e.new(.5)
    for i,c in enumerate(cols): e[i].position=.25+.5*i/(len(cols)-1); e[i].color=(*c,1)
    L.new(v,r.inputs[0]); L.new(r.outputs[0],p.inputs['Base Color'])
    q=N.new('ShaderNodeMapRange'); q.inputs['From Min'].default_value=.4;q.inputs['From Max'].default_value=.6;q.inputs['To Min'].default_value=rough[0];q.inputs['To Max'].default_value=rough[1]; L.new(n.outputs[0],q.inputs['Value']); L.new(q.outputs[0],p.inputs['Roughness'])
    if bump: b=N.new('ShaderNodeBump'); b.inputs['Strength'].default_value=bump; b.inputs['Distance'].default_value=dist; L.new(n.outputs[0],b.inputs['Height']); L.new(b.outputs[0],p.inputs['Normal'])
    s=p.outputs[0]; o=next(x for x in N if x.type=='OUTPUT_MATERIAL')
    if trans: t=N.new('ShaderNodeBsdfTranslucent'); h=N.new('ShaderNodeHueSaturation'); h.inputs['Value'].default_value=1.7; L.new(r.outputs[0],h.inputs['Color']); L.new(h.outputs[0],t.inputs[0]); x=N.new('ShaderNodeMixShader'); x.inputs[0].default_value=trans; L.new(s,x.inputs[1]); L.new(t.outputs[0],x.inputs[2]); s=x.outputs[0]
    L.new(s,o.inputs[0]); return m
def mesh(name,v,f,mats,smooth=False,mi=None):
    m=bpy.data.meshes.new(name); v=np.asarray(v,np.float32); 
    if isinstance(f,np.ndarray):
        k=f.shape[1]; m.vertices.add(len(v)); m.vertices.foreach_set('co',v.ravel()); m.loops.add(f.size); m.loops.foreach_set('vertex_index',f.astype(np.int32).ravel()); m.polygons.add(len(f)); m.polygons.foreach_set('loop_start',np.arange(0,f.size,k,dtype=np.int32))
    else: m.from_pydata(v.tolist(),[],f)
    for x in (mats if isinstance(mats,list) else [mats]): m.materials.append(x)
    if smooth: m.polygons.foreach_set('use_smooth',np.ones(len(m.polygons),bool))
    if mi is not None: m.polygons.foreach_set('material_index',np.array(mi,np.int32))
    m.update(calc_edges=True); m.validate(); return m
def put(m,loc=(0,0,0),rot=(0,0,0),s=1):
    o=bpy.data.objects.new(m.name,m); C.objects.link(o); o.matrix_world=Matrix.Translation(loc)@Euler(rot).to_matrix().to_4x4()@Matrix.Scale(s,4); return o
def scatter(m,P,s,yaw=None): # instance per muka: ribuan rumpun tanpa ribuan objek
    if len(P)==0: return
    P=np.asarray(P);a=R.uniform(0,6.283,len(P)) if yaw is None else yaw; s=np.asarray(s); c=[]
    for k in range(4): t=a+k*math.pi/2+math.pi/4; c.append(P+np.c_[np.cos(t),np.sin(t),np.zeros(len(P))]*(s/math.sqrt(2))[:,None])
    V=np.stack(c,1).reshape(-1,3); par=put(mesh('titik',V,np.arange(len(V)).reshape(-1,4),m.materials[0])); par.instance_type='FACES'; par.use_instance_faces_scale=True; par.show_instancer_for_render=False
    o=bpy.data.objects.new(m.name,m); C.objects.link(o); o.parent=par
# ---- bentuk lahan
def B(x,y):
    x=np.asarray(x,float);y=np.asarray(y,float); s=lambda a,b,t:(lambda q:q*q*(3-2*q))(np.clip((t-a)/(b-a),0,1))
    v=-.165*np.minimum(y,62)+.0*y; v=v+15*s(72,190,y); v+=.030*np.maximum(-x-1-.05*y,0)**1.55; v+=.020*np.maximum(x-4-.10*y,0)**1.5
    return v+2.6*(vn(x*.055+3,y*.045,1)-.5)*np.clip(y/12,.25,1)+.8*(vn(x*.16,y*.13,2)-.5)
def terr(x,y):
    t=B(x,y)/ST; l=np.floor(t); f=t-l; q=np.clip((f-.80)/.20,0,1); z=l*ST+ST*(q*q*(3-2*q))*.97
    bund=.20*np.exp(-((f-.045)/.035)**2); return z+bund,l,f
state=lambda l:hsh(np.asarray(l).astype(np.int64),np.asarray(l).astype(np.int64)*0+5,9)
ys=1.6*(200/1.6)**np.linspace(0,1,1000); us=np.linspace(-1,1,620); U,Y=np.meshgrid(us,ys); X=U*(2.6+Y*.40); Z,Lv,Fr=terr(X,Y); Z=Z+.03*(fb(X*2,Y*2,5)-.5)*2
nx=len(us);ny=len(ys);idx=np.arange(nx*ny).reshape(ny,nx); Q=np.stack([idx[:-1,:-1],idx[:-1,1:],idx[1:,1:],idx[1:,:-1]],-1).reshape(-1,4)
GM=mat('tanah',[(.030,.022,.013),(.040,.055,.014),(.085,.105,.025)],1.6,(.5,.95),.5,.05)
put(mesh('lahan',np.c_[X.ravel(),Y.ravel(),Z.ravel()],Q,GM,True))
Lf=Lv.ravel(); same=(Lf[Q]==Lf[Q[:,:1]]).all(1); q=Q[same]; WV=np.c_[X.ravel(),Y.ravel(),Lf*ST+.085]
m,N,L_,p=base('air',1); p.inputs['Base Color'].default_value=(.020,.022,.016,1); p.inputs['Roughness'].default_value=.035; p.inputs['IOR'].default_value=1.33; p.inputs['Specular IOR Level'].default_value=1.
n=N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=5; g=N.new('ShaderNodeNewGeometry'); L_.new(g.outputs['Position'],n.inputs['Vector']); b=N.new('ShaderNodeBump'); b.inputs['Strength'].default_value=.05; b.inputs['Distance'].default_value=.02; L_.new(n.outputs[0],b.inputs['Height']); L_.new(b.outputs[0],p.inputs['Normal'])
put(mesh('air',WV,q,m,True))
# ---- padi dan rumput
def clump(seed,nb,h,lean,wd,M):
    r=np.random.default_rng(seed);V=[];F=[]
    for b in range(nb):
        a=r.uniform(0,6.283);H=h*r.uniform(.6,1.1);ln=lean*H*r.uniform(.25,1.1);px,py=r.normal(0,.035,2);k=len(V);sx,sy=-math.sin(a)*wd,math.cos(a)*wd
        for i in range(5): t=i/4;x=px+math.cos(a)*ln*t**1.8;y=py+math.sin(a)*ln*t**1.8;w=1-t*.93;V+=[(x-sx*w,y-sy*w,H*t*(1-.25*t*lean)),(x+sx*w,y+sy*w,H*t*(1-.25*t*lean))]
        F+=[(k+2*i,k+2*i+1,k+2*i+3,k+2*i+2) for i in range(4)]
    return mesh('rumpun%d'%seed,V,F,M)
RC=mat('padi',[(.045,.095,.012),(.095,.175,.022),(.19,.26,.04)],.35,(.35,.6),0,0,.45,.35,2); GC=mat('rumput',[(.035,.06,.012),(.075,.12,.022),(.15,.17,.05)],.8,(.4,.7),0,0,.40,.5,2)
lush=[clump(i,26,.52,.75,.0062,RC) for i in range(4)]; young=[clump(10+i,9,.24,.5,.0045,RC) for i in range(3)]; gr=[clump(20+i,22,.30,.95,.0055,GC) for i in range(4)]
def pts(y0,y1,sp,jit):
    P=[]
    y=y0
    ylist=np.arange(y0,y1,sp)
    for y in ylist: hw=1.6+y*.335; x=np.arange(-hw,hw,sp); P.append(np.c_[x,np.full(len(x),y)])
    P=np.concatenate(P); return P+R.uniform(-jit,jit,P.shape)*sp
cnt=0
for y0,y1,sp,sc in((2.2,22,.23,1.),(22,55,.42,1.45),(55,120,.85,2.5),(120,190,1.5,4.)):
    P=pts(y0,y1,sp,.16); z,l,f=terr(P[:,0],P[:,1]); st=state(l); tread=(f>.13)&(f<.80); gz=l*ST+.02
    a=tread&(st>.60); k=R.integers(0,4,len(P)); 
    for i in range(4): u=a&(k==i); scatter(lush[i],np.c_[P[u],gz[u]],sc*R.uniform(.8,1.2,u.sum())); cnt+=u.sum()
    a=tread&(st<=.60)&(st>.16); k=R.integers(0,3,len(P))
    for i in range(3): u=a&(k==i); scatter(young[i],np.c_[P[u],gz[u]],sc*R.uniform(.8,1.2,u.sum())); cnt+=u.sum()
    P=pts(y0,y1,sp*.72,.5); z,l,f=terr(P[:,0],P[:,1]); a=(f>=.80)|(f<.10); k=R.integers(0,4,len(P))
    for i in range(4): u=a&(k==i); scatter(gr[i],np.c_[P[u],z[u]-.02],sc*R.uniform(.45,1.05,u.sum())); cnt+=u.sum()
print('rumpun',cnt)
# ---- pohon
BK=mat('batang',[(.05,.035,.022),(.14,.10,.065)],3,(.7,.95),.6,.03); LM=mat('daun',[(.018,.040,.010),(.045,.085,.018),(.10,.14,.03)],.5,(.4,.7),0,0,.35,.5,2); PL=mat('pelepah',[(.03,.06,.012),(.07,.12,.022),(.15,.17,.04)],.6,(.3,.55),0,0,.35,.4,2)
def palm(seed,H):
    r=np.random.default_rng(seed);V=[];F=[];mi=[];be=r.uniform(.6,1.6);a0=r.uniform(0,6.28);n=16
    c=lambda t:np.array([math.cos(a0)*be*t*t,math.sin(a0)*be*t*t,H*t])
    for i in range(n+1):
        o=c(i/n);q=.15*(1-.4*i/n)*(1+.10*(i%2))
        for j in range(9): V.append((o[0]+q*math.cos(j*.698),o[1]+q*math.sin(j*.698),o[2]))
    for i in range(n):
        for j in range(9): F.append((i*9+j,i*9+(j+1)%9,(i+1)*9+(j+1)%9,(i+1)*9+j));mi.append(1)
    top=c(1)
    for b in range(24):
        a=b*2.4+r.uniform(-.2,.2);el=1.25-1.75*(b/24)+r.uniform(-.1,.1);L=r.uniform(2.6,3.4);p=top.copy();m=34;ang=el;dh=np.array([math.cos(a),math.sin(a),0.]);sd=np.array([-math.sin(a),math.cos(a),0.])
        for i in range(m):
            t=i/m;g=dh*math.cos(ang)+np.array([0,0,math.sin(ang)]);p2=p+g*L/m;k=len(V);V+=[p-sd*.018,p+sd*.018,p2+sd*.015,p2-sd*.015];F.append((k,k+1,k+2,k+3));mi.append(0)
            if i>3:
                l=.72*math.sin(math.pi*min(1,t*.86+.14))**.7+.05
                for s in(-1,1):
                    dr=sd*s*.80+g*.52+np.array([0,0,-.30-.25*r.uniform()]);k=len(V);w=g*.024;V+=[p-w,p+w,p+dr*l*.55+w*.9,p+dr*l*.55-w*.9,p+dr*l-np.array([0,0,.10*l])];F+=[(k,k+1,k+2,k+3),(k+3,k+2,k+4)];mi+=[0,0]
            p=p2;ang-=(1.15+.5*t)/m*1.35
    return mesh('kelapa%d'%seed,V,F,[PL,BK],False,mi)
def tree(seed,h,sp,nb,per,ls):
    r=np.random.default_rng(seed);V=[];F=[];mi=[]
    for j in range(7): V.append((.02*h*math.cos(j*.9),.02*h*math.sin(j*.9),-1))
    for j in range(7): V.append((.012*h*math.cos(j*.9),.012*h*math.sin(j*.9),h*.7))
    F=[(j,(j+1)%7,7+(j+1)%7,7+j) for j in range(7)];mi=[1]*7;pp=[]
    for b in range(nb):
        a=r.uniform(0,6.28);q=math.sqrt(r.uniform())*sp;c=np.array([q*math.cos(a),q*math.sin(a),h*(1-.4*(q/sp)**2)*r.uniform(.45,1.)]);d=r.normal(size=(per,3));d/=np.linalg.norm(d,axis=1)[:,None];p=c+d*h*r.uniform(.13,.24)*r.uniform(.5,1.05,(per,1))
        nn=d+r.normal(size=(per,3))*.6;t=np.cross(nn,r.normal(size=(per,3)));t/=np.linalg.norm(t,axis=1)[:,None];bt=np.cross(nn,t);bt/=np.linalg.norm(bt,axis=1)[:,None];s=ls*r.uniform(.6,1.3,(per,1));k=len(V);V+=np.stack([p-t*s,p-bt*s*.45,p+t*s,p+bt*s*.45],1).reshape(-1,3).tolist();F+=[(k+4*i,k+4*i+1,k+4*i+2,k+4*i+3) for i in range(per)];mi+=[0]*per
    return mesh('pohon%d'%seed,V,F,[LM,BK],False,mi)
hz=lambda x,y:float(terr(np.array([x]),np.array([y]))[0][0])
PA=[palm(i,h) for i,h in enumerate((7.5,9.,6.2))]
for x,y,i,s in((-7.2,25.5,1,1.),(-8.6,28,0,.95),(-6.3,30,2,1.),(9.3,31,1,1.),(10.6,33,0,1.05),(8.0,35,2,.95),(-11,44,1,1.),(-13,47,0,1.),(14,58,1,1.),(3,82,1,1.),(-6,95,0,1.1),(-17,88,1,1.),(22,92,0,1.),(12,110,1,1.1),(-22,120,0,1.1)): put(PA[i],(x,y,hz(x,y)-.1),(0,0,R.uniform(0,6)),s)
TR=[tree(i,6+i,2.6+.3*i,16,330,.22) for i in range(5)]
for _ in range(620):
    y=R.uniform(26,196);x=R.uniform(-1,1)*(y*.42+3); side=abs(x)/(y*.42+3)
    if vn(x*.045+7,y*.04,31)<(.66 if y<120 else .52)-.20*side or (y<75 and side<.62): continue
    put(TR[R.integers(5)],(x,y,hz(x,y)-.2),(0,0,R.uniform(0,6)),R.uniform(.55,1.15))
# ---- gubuk
WD=mat('kayu',[(.07,.045,.025),(.20,.13,.075)],7,(.6,.95),.6,.01); JR=mat('jerami',[(.20,.14,.065),(.46,.34,.17)],16,(.7,.95),1.,.03)
def box(V,F,a,b): k=len(V);V+=[(x,y,z) for x in(a[0],b[0]) for y in(a[1],b[1]) for z in(a[2],b[2])];F+=[(k+i for i in q) for q in((0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3))];F[-6:]=[tuple(q) for q in F[-6:]]
V=[];F=[]
for x in(-1.05,1.05):
    for y in(-.8,.8): box(V,F,(x-.05,y-.05,-1.2),(x+.05,y+.05,1.95))
box(V,F,(-1.2,-.95,.62),(1.2,.95,.70)); box(V,F,(-1.1,-.84,1.02),(1.1,-.79,1.08)); box(V,F,(-1.1,.78,.7),(1.1,.82,1.5)); box(V,F,(-1.25,-.85,1.88),(1.25,-.77,1.96)); box(V,F,(-1.25,.77,1.88),(1.25,.85,1.96))
gx,gy=-3.9,21.5; gz=hz(gx,gy); put(mesh('gubuk',V,F,WD),(gx,gy,gz),(0,0,.42))
V=[];F=[];a=60;b=16;r=np.random.default_rng(4)
for sg in(-1,1):
    for lay in range(5):   # jerami berlapis
        o=len(V);t0=lay/5;t1=min(1.08,t0+.34)
        for i in range(a+1):
            for j in range(3): t=t0+(t1-t0)*j/2+(r.uniform(-.05,.05) if j==2 else 0); V.append((-1.65+3.3*i/a,sg*(1.42*t),2.85-1.02*t+.035*(5-lay)*0+.03*(j==2)+r.uniform(-.012,.012)+.02*lay))
        F+=[(o+i*3+j,o+(i+1)*3+j,o+(i+1)*3+j+1,o+i*3+j+1) for i in range(a) for j in range(2)]
put(mesh('atap',V,F,JR),(gx,gy,gz),(0,0,.42))
# ---- gunung
def mount(nm,y0,dep,hf,cols,nx,ny,wd): 
    x=np.linspace(-wd*y0,wd*y0,nx);t=np.linspace(0,1,ny);XX,TT=np.meshgrid(x,t);ZZ=hf(XX,TT);i=np.arange(nx*ny).reshape(ny,nx);put(mesh(nm,np.c_[XX.ravel(),(y0+dep*TT).ravel(),ZZ.ravel()],np.stack([i[:-1,:-1],i[:-1,1:],i[1:,1:],i[1:,:-1]],-1).reshape(-1,4),mat(nm,cols,.004,(.8,.95),.5,12.),True))
def volc(x,t):
    y=(t-.5)*2600;r=np.hypot(x+330,y);a=np.arctan2(y,x+330);c=690*np.exp(-r/780.)-70*np.exp(-(r/75)**2);g=(np.abs(fb(a*9+3,r*.0016,41,4)-.47))*230*np.clip(r/500,0,1)*np.exp(-r/1300.);return c-g+40*(fb(x*.004,t*9,43)-.5)-20
mount('gunung',2100,2600,volc,[(.035,.045,.04),(.075,.08,.06)],500,300,.75)
rd=lambda s,h,a:(lambda x,t:-6+np.sin(np.clip(t*1.3,0,1)*math.pi/2)*(h*(.45+1.1*fb(x*a,t*1.5+s,s,5))+h*.5*np.abs(x)/300))
mount('bukit1',330,260,rd(51,26,.012),[(.018,.032,.012),(.05,.07,.022)],300,60,.55); mount('bukit2',760,500,rd(57,80,.0055),[(.02,.035,.018),(.05,.065,.03)],300,60,.55)
F2=[tree(30+i,9,3.4,10,90,.75) for i in range(3)]
for _ in range(900): x=R.uniform(-160,160);t=R.uniform(0,.8);put(F2[R.integers(3)],(x,330+260*t,float(rd(51,26,.012)(np.array([x]),np.array([t]))[0])-1),(0,0,R.uniform(0,6)),R.uniform(.7,1.5))
if mode=='data':
    bg.inputs[1].default_value=0
    for mm in bpy.data.materials:
        if mm.name not in TAG: continue
        t=TAG[mm.name];N=mm.node_tree.nodes;L=mm.node_tree.links;N.clear();o=N.new('ShaderNodeOutputMaterial');e=N.new('ShaderNodeEmission');c=N.new('ShaderNodeCameraData');l=N.new('ShaderNodeMath');l.operation='LOGARITHM';l.inputs[1].default_value=4000;cb=N.new('ShaderNodeCombineColor')
        L.new(c.outputs['View Z Depth'],l.inputs[0]);L.new(l.outputs[0],cb.inputs[0]);cb.inputs[1].default_value=float(t==1);cb.inputs[2].default_value=float(t==2);L.new(cb.outputs[0],e.inputs[0]);L.new(e.outputs[0],o.inputs[0])
S.render.filepath=out; bpy.ops.render.render(write_still=True)
