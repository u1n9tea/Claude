# Api unggun di tepi danau. Lapisan cahaya dirender terpisah supaya api bisa berkedip saat animasi.
# python scene.py <amb|fire1|fire2> <direct|refl> <skala> <sampel> <keluar.png>
import bpy,bmesh,sys,math,numpy as np
from mathutils import Vector,Matrix,Euler,noise
lamp,view,scale,spp,out=sys.argv[1],sys.argv[2],float(sys.argv[3]),int(sys.argv[4]),sys.argv[5]
R=np.random.default_rng(11); H=1.1; FX,FY=.45,9.0
bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene; C=S.collection
S.render.engine='CYCLES'; S.cycles.samples=spp; S.cycles.use_denoising=True; S.cycles.max_bounces=5; S.render.film_transparent=True
S.render.resolution_x=int(1080*scale); S.render.resolution_y=int(1920*scale)
S.render.image_settings.file_format='PNG'; S.render.image_settings.color_mode='RGBA'; S.view_settings.view_transform='Standard'
w=bpy.data.worlds.new('w'); S.world=w; w.use_nodes=True; bg=w.node_tree.nodes.get('Background') or w.node_tree.nodes.new('ShaderNodeBackground')
bg.inputs[0].default_value=(.22,.42,.85,1); bg.inputs[1].default_value=.16 if lamp=='amb' else 0
cd=bpy.data.cameras.new('c'); cam=bpy.data.objects.new('c',cd); C.objects.link(cam); S.camera=cam; cd.sensor_fit='VERTICAL'; cd.angle=2*math.atan(.52); cd.clip_end=5000
cam.location=(0,0,H if view=='direct' else -H); cam.rotation_euler=(math.pi/2,0,0); cd.shift_y=.05 if view=='direct' else -.05
def light(kind,loc,e,col,size,rot=None):
    l=bpy.data.lights.new('l',kind); l.energy=e; l.color=col
    if kind=='SUN': l.angle=size
    else: l.shadow_soft_size=size
    o=bpy.data.objects.new('l',l); o.location=loc; C.objects.link(o)
    if rot: o.rotation_euler=rot
if lamp=='amb':
    light('SUN',(0,0,0),1.5,(.55,.72,1),.02,(math.radians(-55),math.radians(22),0))      # bulan dari belakang (rim light)
    light('POINT',(-1.25,11.6,.95),16,(1,.55,.22),.12)                                      # lampu di dalam tenda
else:
    dx,dz=(-.13,.62) if lamp=='fire1' else (.12,.88)
    light('POINT',(FX+dx,FY-.03,dz+.33),190,(1,.42,.12),.13)
def P(m): return next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
def mat(name,c1,c2,sc,rlo=.35,rhi=.9,bump=.5,dist=.02,trans=0,rand=False):
    m=bpy.data.materials.new(name); m.use_nodes=True; N=m.node_tree.nodes; L=m.node_tree.links; p=P(m); g=N.new('ShaderNodeTexCoord')
    n=N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=sc; n.inputs['Detail'].default_value=9; L.new(g.outputs['Object'],n.inputs['Vector'])
    r=N.new('ShaderNodeValToRGB'); e=r.color_ramp.elements; e[0].position=.33;e[1].position=.68;e[0].color=(*c1,1);e[1].color=(*c2,1); L.new(n.outputs[0],r.inputs[0]); col=r.outputs[0]
    if rand:
        oi=N.new('ShaderNodeObjectInfo'); h=N.new('ShaderNodeHueSaturation'); mr=N.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value=.55; mr.inputs['To Max'].default_value=1.5
        L.new(oi.outputs['Random'],mr.inputs['Value']); L.new(mr.outputs[0],h.inputs['Value']); L.new(col,h.inputs['Color']); col=h.outputs[0]
    L.new(col,p.inputs['Base Color'])
    n2=N.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value=sc*.35; L.new(g.outputs['Object'],n2.inputs['Vector']); q=N.new('ShaderNodeMapRange'); q.inputs['From Min'].default_value=.4;q.inputs['From Max'].default_value=.6;q.inputs['To Min'].default_value=rlo;q.inputs['To Max'].default_value=rhi
    L.new(n2.outputs[0],q.inputs['Value']); L.new(q.outputs[0],p.inputs['Roughness'])
    b=N.new('ShaderNodeBump'); b.inputs['Strength'].default_value=bump; b.inputs['Distance'].default_value=dist; L.new(n.outputs[0],b.inputs['Height']); L.new(b.outputs[0],p.inputs['Normal'])
    if trans:
        t=N.new('ShaderNodeBsdfTranslucent'); mx=N.new('ShaderNodeMixShader'); mx.inputs[0].default_value=trans; L.new(col,t.inputs[0]); o=next(x for x in N if x.type=='OUTPUT_MATERIAL'); L.new(p.outputs[0],mx.inputs[1]); L.new(t.outputs[0],mx.inputs[2]); L.new(mx.outputs[0],o.inputs[0])
    return m
def mesh(name,v,f,mats,smooth=False,mi=None):
    m=bpy.data.meshes.new(name); m.from_pydata(np.asarray(v).tolist(),[],np.asarray(f).tolist() if not isinstance(f,list) else f)
    for x in (mats if isinstance(mats,list) else [mats]): m.materials.append(x)
    if smooth: m.polygons.foreach_set('use_smooth',np.ones(len(m.polygons),bool))
    if mi is not None: m.polygons.foreach_set('material_index',np.array(mi,np.int32))
    m.update(); return m
def put(m,loc,rot=(0,0,0),s=1):
    o=bpy.data.objects.new(m.name,m); C.objects.link(o); s=(s,)*3 if np.isscalar(s) else s; o.matrix_world=Matrix.Translation(loc)@Euler(rot).to_matrix().to_4x4()@Matrix.Diagonal((*s,1)); return o
nz=lambda x,y,z=0: noise.fractal((x,y,z),1.,2.,5)
ys=lambda x:6.7+.35*math.sin(x*1.3+.5)+.3*noise.noise((x*.9,3.1,0))
def gz(x,y):
    d=y-ys(x); a=.40*(1-math.exp(-max(d,0)*.95))-.5*max(-d,0); back=max(y-19-1.5*noise.noise((x*.3,9,0)),0)
    return a-back*.25+.035*nz(x*1.6,y*1.6)*min(1,abs(d)*2)+.012*nz(x*7,y*7)
# tanah
X=np.arange(-9,9.01,.06);Y=np.concatenate([np.arange(5.6,12,.05),np.arange(12,24,.15)]);n=len(X)
V=[(x,y,gz(x,y)) for y in Y for x in X]; F=[]
for j in range(len(Y)-1):
    for i in range(n-1):
        q=(j*n+i,j*n+i+1,(j+1)*n+i+1,(j+1)*n+i)
        if max(V[k][2] for k in q)>0: F.append(q)
obj_g=put(mesh('tanah',V,F,mat('tanah',(.018,.013,.009),(.075,.055,.036),5,.3,.95,.5,.03),True),(0,0,0))
# batu
def rock(seed,sub=4):
    bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=sub,radius=1); s=seed*7.3
    for v in bm.verts:
        p=v.co.copy(); d=1+.32*noise.noise(p*.9+Vector((s,0,0)))+.16*noise.noise(p*2.2+Vector((0,s,0)))+.05*noise.noise(p*6+Vector((0,0,s))); v.co=p*d
        for a in ((.3,.5,.8),(-.7,.2,.6),(.6,-.7,.2)):
            a=Vector(a).normalized(); k=v.co.dot(a)-.82
            if k>0: v.co-=a*k*.8
    m=bpy.data.meshes.new('batu%d'%seed); bm.to_mesh(m); bm.free(); m.polygons.foreach_set('use_smooth',np.ones(len(m.polygons),bool)); m.materials.append(RM); return m
RM=mat('batu',(.035,.036,.038),(.17,.165,.155),2.6,.22,.85,.55,.06,rand=True)
big=[rock(i) for i in range(6)]; small=[rock(20+i,2) for i in range(6)]
for x,y,s in((-1.05,4.6,.30),(-.72,4.95,.17),(1.30,5.2,.26),(1.62,5.6,.36),(-1.9,6.3,.42),(.95,6.35,.13)):
    o=put(big[R.integers(6)],(x,y,-.03),R.uniform(0,6,3),(s,s*.9,s*.62))
    if 1:  # potong tepat di permukaan air supaya tidak melayang
        m=o.data.copy(); m.transform(o.matrix_world); o.matrix_world=Matrix(); o.data=m; bm=bmesh.new(); bm.from_mesh(m); bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=(0,0,0),plane_no=(0,0,1),clear_inner=True); bm.to_mesh(m); bm.free()
for _ in range(1500):
    x=R.uniform(-3.6,3.6); y=ys(x)+abs(R.normal(0,.55))-.06; s=R.uniform(.012,.06)*(1.7 if R.uniform()<.08 else 1); put(small[R.integers(6)],(x,y,gz(x,y)+s*.2),R.uniform(0,6,3),(s,s*.85,s*.6))
g0=gz(FX,FY)
for k in range(11):
    a=k/11*6.283+R.uniform(-.1,.1); r=.47+R.uniform(-.02,.03); s=R.uniform(.09,.13); put(big[k%6],(FX+r*math.cos(a),FY+r*math.sin(a),g0+.04),R.uniform(0,6,3),(s,s*.85,s*.75))
# kayu
BK=mat('kulit',(.012,.008,.006),(.10,.062,.036),9,.6,.95,.9,.03); CH=mat('arang',(.004,.004,.004),(.035,.028,.024),14,.6,.95,.9,.02); CT=mat('potong',(.07,.038,.018),(.19,.115,.055),18,.6,.9,.2,.01)
def log(L,r,seed,m):
    V=[];F=[];mi=[];a=20;b=26
    for i in range(b+1):
        for j in range(a):
            t=j/a*6.283; q=r*(1+.10*noise.noise((math.cos(t)*1.6+seed,math.sin(t)*1.6,i*.12))+.05*noise.noise((math.cos(t)*7,math.sin(t)*7+seed,i*.35))); V.append((q*math.cos(t)+.03*L*math.sin(i*.12+seed),q*math.sin(t),(i/b-.5)*L))
    for i in range(b):
        for j in range(a): F.append((i*a+j,i*a+(j+1)%a,(i+1)*a+(j+1)%a,(i+1)*a+j)); mi.append(0)
    F.append(tuple(range(a))[::-1]); F.append(tuple(b*a+j for j in range(a))); mi+=[1,1]; return mesh('kayu%d'%seed,V,F,[m,CT if m is BK else m],True,mi)
for k in range(7):
    a=k/7*6.283+.3; tilt=R.uniform(.72,.92); put(log(.72,.042,k,CH),(FX+.17*math.cos(a),FY+.17*math.sin(a),g0+.24),(0,-tilt,a),1)
put(log(1.7,.15,31,BK),(FX+1.25,FY+.75,gz(FX+1.25,FY+.75)+.12),(math.pi/2,0,1.05)); 
for i,(dx,dz) in enumerate(((0,.07),(.17,.07),(.085,.2))): put(log(.6,.075,40+i,BK),(-.72+dx,9.9,gz(-.7,9.9)+dz),(math.pi/2,0,.15))
# tenda
TC=mat('kanvas',(.42,.17,.05),(.55,.25,.08),30,.7,.95,.15,.004,.5); RP=mat('tali',(.5,.45,.35),(.6,.55,.45),30)
def tent():
    W,Ht,Ln=.92,1.32,2.3;V=[];F=[];a=14;b=14
    for sg in(-1,1):
        o=len(V)
        for i in range(a+1):
            for j in range(b+1):
                u=i/a;v=j/b; sag=.07*math.sin(v*math.pi)*(1-.3*math.sin(u*math.pi))+.012*noise.noise((u*5,v*6,sg)); V.append((sg*(W*(1-v)-sag*.8),(u-.5)*Ln,Ht*v-sag*.55-.05*math.sin(u*math.pi)*v))
        F+=[(o+i*(b+1)+j,o+(i+1)*(b+1)+j,o+(i+1)*(b+1)+j+1,o+i*(b+1)+j+1) for i in range(a) for j in range(b)]
    y=-Ln/2
    for sg in(-1,1):   # pintu depan, disibak
        o=len(V)
        for i in range(9):
            for j in range(11):
                u=i/8;v=j/10; edge=W*(1-v); inner=edge*(.42 if v<.8 else .42*(1-v)/.2); x=edge+(inner-edge)*u; V.append((sg*x,y-.03*math.sin(u*9+v*2)*u-.10*u*(1-v),Ht*v))
        F+=[(o+i*11+j,o+(i+1)*11+j,o+(i+1)*11+j+1,o+i*11+j+1) for i in range(8) for j in range(10)]
    o=len(V);V+=[(-W,Ln/2,0),(W,Ln/2,0),(0,Ln/2,Ht)];F.append((o,o+1,o+2)); return mesh('tenda',V,F,TC,True)
put(tent(),(-1.25,11.7,gz(-1.25,11.4)-.02),(0,0,.34))
# cemara
ND=mat('jarum',(.008,.024,.014),(.030,.065,.030),1.2,.45,.8,0,.01,.25,rand=True)
def pine(seed,h,dens):
    r=np.random.default_rng(seed);V=[];F=[];mi=[]
    for i in range(9):
        for j in range(7): a=j/7*6.283; q=h*.013*(1-i/8.2); V.append((q*math.cos(a),q*math.sin(a),h*i/8))
    for i in range(8):
        for j in range(7): F.append((i*7+j,i*7+(j+1)%7,(i+1)*7+(j+1)%7,(i+1)*7+j)); mi.append(1)
    z=h*.10
    while z<h*.985:
        f=1-(z/h); L0=h*.23*f**.8+.05; nb=int(5+4*f)
        for b in range(nb):
            a=r.uniform(0,6.283); L=L0*r.uniform(.6,1.12); dr=r.uniform(.15,.45)*(f+.25); d=np.array([math.cos(a),math.sin(a)]); m=int(max(6,L*dens)); t=r.uniform(.08,1,m)**.8
            pz=z-dr*L*t+.20*L*t**3; side=(r.uniform(-1,1,m))*(1-t*.85)*L*.30; ctr=np.c_[d[0]*L*t-d[1]*side,d[1]*L*t+d[0]*side,pz-.10*abs(side)+r.normal(0,.015*h/9,m)]
            u=np.c_[d[0]-d[1]*np.sign(side)*.8+r.normal(0,.35,m),d[1]+d[0]*np.sign(side)*.8+r.normal(0,.35,m),r.normal(-.15,.3,m)];u/=np.linalg.norm(u,axis=1)[:,None]; v=np.cross(u,r.normal(size=(m,3)));v/=np.linalg.norm(v,axis=1)[:,None]
            l=h*.0125*r.uniform(.7,1.4,(m,1)); k=len(V); q=np.stack([ctr-u*l,ctr+v*l*.2,ctr+u*l,ctr-v*l*.2],1).reshape(-1,3); V+=q.tolist(); F+=[(k+4*i,k+4*i+1,k+4*i+2,k+4*i+3) for i in range(m)]; mi+=[0]*m
        z+=h*.021*(.6+f*.7)
    return mesh('cemara%d'%seed,V,F,[ND,BK],False,mi)
PN=[pine(i,9.5+i,70) for i in range(3)]
for x,y,s in((-4.3,14.6,1.),(-4.9,16.2,1.15),(-3.0,17.4,.92),(-1.6,18.6,.66),(3.7,15.2,.80),(4.8,17.8,.98),(3.0,18.3,.52),(-6.1,14.3,1.1),(-.7,19.2,.40)): put(PN[R.integers(3)],(x,y,gz(x,y)-.1),(R.normal(0,.02),R.normal(0,.02),R.uniform(0,6)),s)
# rumput
GR=mat('rumput',(.02,.045,.012),(.06,.10,.028),2,.4,.8,0,.01,.35,rand=True)
def tuft(seed):
    r=np.random.default_rng(seed);V=[];F=[]
    for b in range(26):
        a=r.uniform(0,6.283);h=r.uniform(.08,.24);ln=r.uniform(.02,.13);p=r.normal(0,.03,2);k=len(V);sx,sy=-math.sin(a)*.0035,math.cos(a)*.0035
        for i in range(5): t=i/4;x=p[0]+math.cos(a)*ln*t*t;y=p[1]+math.sin(a)*ln*t*t;q=1-t*.95;V+=[(x-sx*q,y-sy*q,h*t*(1-.2*t)),(x+sx*q,y+sy*q,h*t*(1-.2*t))]
        F+=[(k+2*i,k+2*i+1,k+2*i+3,k+2*i+2) for i in range(4)]
    return mesh('rumput%d'%seed,V,F,GR)
TF=[tuft(i) for i in range(6)]
for _ in range(1500):
    x=R.uniform(-5,5);y=R.uniform(7.2,17); 
    if y-ys(x)<.55 or math.hypot(x-FX,y-FY)<.95 or (abs(x+1.25)<1.1 and 10.4<y<12.9) or noise.noise((x*.8,y*.8,4))<-.12: continue
    put(TF[R.integers(6)],(x,y,gz(x,y)-.01),(0,0,R.uniform(0,6)),R.uniform(.6,1.35))
# seberang danau dan gunung (kabut jarak di material)
if lamp=='amb':
    def far(m,dens):
        N=m.node_tree.nodes;L=m.node_tree.links;c=N.new('ShaderNodeCameraData');e=N.new('ShaderNodeMath');e.operation='MULTIPLY';e.inputs[1].default_value=-dens;x=N.new('ShaderNodeMath');x.operation='EXPONENT';s=N.new('ShaderNodeMath');s.operation='SUBTRACT';s.inputs[0].default_value=1
        L.new(c.outputs['View Distance'],e.inputs[0]);L.new(e.outputs[0],x.inputs[0]);L.new(x.outputs[0],s.inputs[1]);em=N.new('ShaderNodeEmission');em.inputs[0].default_value=(.030,.060,.115,1);mx=N.new('ShaderNodeMixShader');o=next(q for q in N if q.type=='OUTPUT_MATERIAL');src=o.inputs[0].links[0].from_socket
        L.new(s.outputs[0],mx.inputs[0]);L.new(src,mx.inputs[1]);L.new(em.outputs[0],mx.inputs[2]);L.new(mx.outputs[0],o.inputs[0]);return m
    def ridge(y0,depth,hf,m,nx=420,ny=90,wd=1.):
        X=np.linspace(-.42*y0*wd,.42*y0*wd,nx);V=[];
        for j in range(ny):
            t=j/(ny-1)
            for x in X: V.append((x,y0+depth*t,hf(x,t)))
        put(mesh('gunung',V,[(j*nx+i,j*nx+i+1,(j+1)*nx+i+1,(j+1)*nx+i) for j in range(ny-1) for i in range(nx-1)],m,True),(0,0,0))
    rf=lambda x,y,s:noise.ridged_multi_fractal((x,y,s),.9,2.1,7,1.,2.)
    MM=far(mat('gunung',(.05,.055,.06),(.75,.78,.82),.010,.7,.95,.6,8.),.00036)
    ridge(1500,900,lambda x,t:-20+(math.sin(min(t*1.25,1)*math.pi/2))*(330+230*math.exp(-((x+230)/210)**2)+120*math.exp(-((x-330)/160)**2))*(.45+.36*rf(x*.0032,t*2.4,2)),MM)
    M2=far(mat('bukit',(.010,.018,.014),(.030,.045,.032),.05,.8,.95,.6,3.),.0016)
    hz=lambda x,t:-2+math.sin(min(t*1.4,1)*math.pi/2)*(22+20*noise.noise((x*.011,1.7,0))+16*abs(x)/130)
    ridge(260,220,hz,M2,240,50,1.2)
    PF=[]
    for i in range(3):
        q=PN[i].copy(); q.materials[0]=far(ND.copy(),.0030); q.materials[1]=q.materials[0]; PF.append(q)
    for _ in range(1100):
        x=R.uniform(-125,125);t=R.uniform(0,.75)**1.3; put(PF[R.integers(3)],(x,260+220*t,hz(x,t)-.5),(0,0,R.uniform(0,6)),R.uniform(.7,1.5))
S.view_settings.exposure=1 if lamp=='amb' else 0
S.render.filepath=out; bpy.ops.render.render(write_still=True)
