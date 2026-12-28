import bpy,sys,math,numpy as np,json
from mathutils import Vector,Matrix,Euler
which,scale,spp,out=sys.argv[1],float(sys.argv[2]),int(sys.argv[3]),sys.argv[4]
R=np.random.default_rng(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene; C=S.collection
S.render.engine='CYCLES'; S.cycles.device='CPU'; S.cycles.samples=spp
S.cycles.use_denoising=True; S.cycles.max_bounces=6; S.cycles.transparent_max_bounces=8
S.render.film_transparent=True
S.render.resolution_x=int(1200*scale); S.render.resolution_y=int(2133*scale)
S.render.image_settings.file_format='PNG'; S.render.image_settings.color_mode='RGBA'
S.view_settings.view_transform='AgX'
w=bpy.data.worlds.new('w'); S.world=w; w.use_nodes=True
nt=w.node_tree; bg=nt.nodes.get('Background') or nt.nodes.new('ShaderNodeBackground')
bg.inputs[0].default_value=(.78,.88,.95,1); bg.inputs[1].default_value=.75
sd=bpy.data.lights.new('s','SUN'); sd.energy=1.6; sd.angle=.9; sd.color=(1,.96,.88)
so=bpy.data.objects.new('s',sd); so.rotation_euler=(math.radians(38),math.radians(-28),0); C.objects.link(so)
b2=bpy.data.lights.new('back','SUN'); b2.energy=2.6 if which=='far' else 1.7; b2.angle=.35; b2.color=(1,.95,.82)
bo=bpy.data.objects.new('back',b2); bo.rotation_euler=(math.radians(-58),math.radians(14),0); C.objects.link(bo)
def wetmap(N,L,scale,lo,hi,a=.42,b=.58):
    # roughness map: noise posisi -> basah (lo) / kering (hi)
    g=N.new('ShaderNodeNewGeometry'); n=N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=scale; n.inputs['Detail'].default_value=6
    m=N.new('ShaderNodeMapRange'); m.inputs['From Min'].default_value=a; m.inputs['From Max'].default_value=b; m.inputs['To Min'].default_value=lo; m.inputs['To Max'].default_value=hi
    L.new(g.outputs['Position'],n.inputs['Vector']); L.new(n.outputs[0],m.inputs['Value']); return m.outputs[0]
cd=bpy.data.cameras.new('c'); cam=bpy.data.objects.new('c',cd); C.objects.link(cam); S.camera=cam
cd.sensor_fit='VERTICAL'; cd.angle=math.radians(62); cam.rotation_euler=(math.pi/2,0,0); cd.clip_end=2000; cd.clip_start=.05

def noise1(x,s=0): return .5*np.sin(x*.9+s)+.3*np.sin(x*2.3+1.7*s)+.2*np.sin(x*5.1+2.9*s)
def mesh(name,v,f,uv=None,smooth=False,rnd=None):
    m=bpy.data.meshes.new(name); m.from_pydata(np.asarray(v).tolist(),[],np.asarray(f).tolist() if not isinstance(f,list) else f)
    li=np.zeros(len(m.loops),np.int32); m.loops.foreach_get('vertex_index',li)
    if uv is not None:
        l=m.uv_layers.new(name='UV'); l.data.foreach_set('uv',np.asarray(uv,np.float32)[li].ravel())
    if rnd is not None:
        a=m.attributes.new('rnd','FLOAT','POINT'); a.data.foreach_set('value',np.asarray(rnd,np.float32))
    if smooth: m.polygons.foreach_set('use_smooth',np.ones(len(m.polygons),bool))
    m.update(); return m
def obj(m,mat=None,M=None):
    if mat and not m.materials: m.materials.append(mat)
    o=bpy.data.objects.new(m.name,m); C.objects.link(o)
    if M is not None: o.matrix_world=M
    return o
def leafmat(name,cols,rough=.45,trans=.3,veins=False):
    m=bpy.data.materials.new(name); m.use_nodes=True; t=m.node_tree; N=t.nodes; L=t.links; N.clear()
    o=N.new('ShaderNodeOutputMaterial'); p=N.new('ShaderNodeBsdfPrincipled'); tr=N.new('ShaderNodeBsdfTranslucent'); mx=N.new('ShaderNodeMixShader')
    a=N.new('ShaderNodeAttribute'); a.attribute_name='rnd'; oi=N.new('ShaderNodeObjectInfo'); ad=N.new('ShaderNodeMath'); ad.operation='ADD'
    m1=N.new('ShaderNodeMath'); m1.operation='MULTIPLY'; m1.inputs[1].default_value=.45; m2=N.new('ShaderNodeMath'); m2.operation='MULTIPLY'; m2.inputs[1].default_value=.55
    L.new(a.outputs['Fac'],m1.inputs[0]); L.new(oi.outputs['Random'],m2.inputs[0]); L.new(m1.outputs[0],ad.inputs[0]); L.new(m2.outputs[0],ad.inputs[1])
    r=N.new('ShaderNodeValToRGB'); e=r.color_ramp.elements
    while len(e)<len(cols): e.new(.5)
    for i,c in enumerate(cols): e[i].position=i/(len(cols)-1); e[i].color=(*c,1)
    L.new(ad.outputs[0],r.inputs[0]); col=r.outputs[0]
    if veins:
        uv=N.new('ShaderNodeUVMap'); sx=N.new('ShaderNodeSeparateXYZ'); L.new(uv.outputs[0],sx.inputs[0])
        def M(op,x,y=None):
            n=N.new('ShaderNodeMath'); n.operation=op
            for i,q in enumerate((x,y)):
                if q is None: continue
                if isinstance(q,(int,float)): n.inputs[i].default_value=q
                else: L.new(q,n.inputs[i])
            return n.outputs[0]
        au=M('ABSOLUTE',sx.outputs[0]); ph=M('SUBTRACT',M('MULTIPLY',sx.outputs[1],75.),M('MULTIPLY',au,16.))
        side=M('POWER',M('ADD',M('MULTIPLY',M('SINE',ph),.5),.5),5.); mid=M('SUBTRACT',1.,M('MINIMUM',M('MULTIPLY',au,16.),1.))
        nz=N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=9
        fac=M('MINIMUM',M('ADD',M('MULTIPLY',side,.22),M('MULTIPLY',mid,.7)),1.)
        mi=N.new('ShaderNodeMix'); mi.data_type='RGBA'; L.new(fac,mi.inputs[0]); L.new(col,mi.inputs[6]); mi.inputs[7].default_value=(.16,.27,.07,1); col=mi.outputs[2]
        # cahaya tembus: hijau kekuningan, urat lebih gelap
        mt=N.new('ShaderNodeMix'); mt.data_type='RGBA'; L.new(fac,mt.inputs[0]); mt.inputs[6].default_value=(.24,.42,.05,1); mt.inputs[7].default_value=(.035,.09,.015,1); tcol=mt.outputs[2]
        L.new(wetmap(N,L,16,.10,.55),p.inputs['Roughness'])
        b=N.new('ShaderNodeBump'); b.inputs['Strength'].default_value=.35; b.inputs['Distance'].default_value=.004
        L.new(M('ADD',M('MULTIPLY',side,-1.),M('MULTIPLY',nz.outputs[0],.8)),b.inputs['Height']); L.new(b.outputs[0],p.inputs['Normal'])
    L.new(col,p.inputs['Base Color']); L.new(tcol if veins else col,tr.inputs[0]); p.inputs['Roughness'].default_value=rough
    mx.inputs[0].default_value=trans; L.new(p.outputs[0],mx.inputs[1]); L.new(tr.outputs[0],mx.inputs[2]); L.new(mx.outputs[0],o.inputs[0]); return m
def rockmat(c1,c2,sc,rough=.8,bump=.6,dist=.3):
    m=bpy.data.materials.new('rock'); m.use_nodes=True; t=m.node_tree; N=t.nodes; L=t.links; p=next(n for n in N if n.type=='BSDF_PRINCIPLED')
    n=N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=sc; n.inputs['Detail'].default_value=10; tc=N.new('ShaderNodeNewGeometry'); L.new(tc.outputs['Position'],n.inputs['Vector'])
    r=N.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position=.35; r.color_ramp.elements[1].position=.68; r.color_ramp.elements[0].color=(*c1,1); r.color_ramp.elements[1].color=(*c2,1)
    L.new(n.outputs[0],r.inputs[0]); L.new(r.outputs[0],p.inputs['Base Color']); L.new(wetmap(N,L,2.6 if sc>1 else .12,.40 if sc>1 else .16,.9,.50,.64),p.inputs['Roughness'])
    b=N.new('ShaderNodeBump'); b.inputs['Strength'].default_value=bump; b.inputs['Distance'].default_value=dist; L.new(n.outputs[0],b.inputs['Height']); L.new(b.outputs[0],p.inputs['Normal']); p.inputs['Specular IOR Level'].default_value=.22 if sc>1 else .5; return m

if which=='far':
    lipY=lambda x:150-.010*(x+8)**2+3*noise1(x*.16,1)
    lipZ=lambda x:15+2.2*noise1(x*.12,3)
    def hill(x,d):
        s=np.interp(x,[-70,-45,-10,15,45,70],[1.0,.95,.72,.5,.62,.66]); top=np.interp(x,[-70,-45,-12,10,45,70],[78,72,50,40,52,54])
        return top*(1-np.exp(-d*s/top*1.25))+2.5*noise1(x*.1+d*.07,5)*np.minimum(d/12,1)
    xs=np.linspace(-85,85,240); rows=[]
    for z0 in np.linspace(-30,0,8): rows.append(np.c_[xs,lipY(xs)-4-(-z0)*.5+1.2*noise1(xs*.5+z0,z0),np.interp(z0,[-30,0],[-30,-18])*np.ones_like(xs)])
    for k in np.linspace(0,1,26): rows.append(np.c_[xs,lipY(xs)-4*(1-k)+1.6*noise1(xs*.45+k*6,2)*math.sin(k*math.pi)+.5*noise1(xs*2.1+k*17,4),-18+(lipZ(xs)+18)*k])
    for d in np.linspace(1,150,70): rows.append(np.c_[xs,lipY(xs)+d,lipZ(xs)+hill(xs,d)])
    V=np.concatenate(rows); n=len(xs); r=len(rows); i=(np.arange(r-1)[:,None]*n+np.arange(n-1)).ravel()
    obj(mesh('terr',V,np.c_[i,i+1,i+n+1,i+n],smooth=True),rockmat((.012,.017,.010),(.05,.062,.035),.35,dist=1.))
    def tree(seed,h,spread,nb,per,ls):
        r=np.random.default_rng(seed); cs=[]
        for b in range(nb):
            a=r.uniform(0,2*math.pi); q=math.sqrt(r.uniform(0,1))*spread; cs.append((q*math.cos(a),q*math.sin(a),h*(1-.45*(q/spread)**2)*r.uniform(.5,1.0),r.uniform(.13,.25)*h))
        V=[];F=[];K=[];k=0
        for cx,cy,cz,rr in cs:
            d=r.normal(size=(per,3)); d/=np.linalg.norm(d,axis=1)[:,None]; d[:,2]=np.abs(d[:,2])*1.0-.25
            p=np.c_[cx,cy,cz]+d*rr*(r.uniform(.55,1.08,(per,1)))*np.array([1.1,1.1,.95])
            nrm=d+r.normal(size=(per,3))*.55; nrm/=np.linalg.norm(nrm,axis=1)[:,None]
            t=np.cross(nrm,r.normal(size=(per,3))); t/=np.linalg.norm(t,axis=1)[:,None]; bt=np.cross(nrm,t); s=ls*r.uniform(.6,1.3,(per,1))
            V.append(np.stack([p-t*s,p-bt*s*.45,p+t*s,p+bt*s*.45],1).reshape(-1,3)); F.append(np.arange(per*4).reshape(-1,4)+k); k+=per*4
            K.append(np.repeat(np.clip(r.normal(.5,.2,per)+r.normal(0,.12),0,1),4))
        V=np.concatenate(V);F=np.concatenate(F).tolist();K=np.concatenate(K); mi=[0]*len(F)
        def limb(a,b,ra,rb):
            nonlocal V,K
            a=np.array(a);b=np.array(b);ax=(b-a)/np.linalg.norm(b-a);u=np.cross(ax,[.3,1,.2]);u/=np.linalg.norm(u);vv=np.cross(ax,u);base=len(V);an=np.arange(6)*math.pi/3
            ring=lambda c,q:c+q*(np.cos(an)[:,None]*u+np.sin(an)[:,None]*vv)
            V=np.r_[V,ring(a,ra),ring(b,rb)];K=np.r_[K,np.zeros(12)]
            for j in range(6): F.append([base+j,base+(j+1)%6,base+6+(j+1)%6,base+6+j]); mi.append(1)
        fk=(0,0,h*.5); limb((0,0,-1.5),fk,h*.022,h*.014)
        for c in cs[:9]: limb(fk,(c[0],c[1],c[2]-.1*h),h*.011,h*.004)
        m=mesh('tree%d'%seed,V,F,rnd=K); m.materials.append(LM); m.materials.append(TM); m.polygons.foreach_set('material_index',np.array(mi,np.int32)); return m
    LM=leafmat('lf',[(.016,.045,.014),(.04,.10,.024),(.085,.17,.036),(.19,.26,.06)],.5,.42)
    TM=bpy.data.materials.new('tr'); TM.use_nodes=True; next(n for n in TM.node_tree.nodes if n.type=='BSDF_PRINCIPLED').inputs['Base Color'].default_value=(.16,.14,.11,1)
    T=[tree(i,9+i%4,2.8+.5*(i%3),16+3*(i%4),420,.26) for i in range(8)]
    T+=[tree(20+i,14,2.6,13,420,.26) for i in range(2)]
    B=[tree(40+i,2.4,1.7,10,260,.2) for i in range(5)]
    falls=[(-60,-41),(-38.5,-36.5),(-33.5,-31.5),(-23,18)]
    TX,TZ=31.,34.
    cnt=0; placed=[]
    for _ in range(9000):
        x=R.uniform(-75,75); d=R.uniform(.5,1)**1*0+R.uniform(0,1)**1.35*135; y=lipY(x)+d; z=lipZ(x)+hill(x,d)
        if abs(x)>y*.40+8: continue
        if abs(x-TX)<3.2 and z<TZ+1: continue
        inf=any(a<x<b for a,b in falls)
        if inf and d<2.5: continue
        P=np.array([x,y]); 
        if placed and np.min(np.sum((np.array(placed)-P)**2,1))<(3.3+d*.012)**2: continue
        placed.append((x,y)); k=R.integers(0,len(T)) if d>10 else R.integers(0,4); s=R.uniform(.55,1.4)*(1 if d>14 else .55+.03*d)
        obj(T[k],M=Matrix.Translation((x,y,z-.3))@Euler((R.normal(0,.05),R.normal(0,.05),R.uniform(0,6.3))).to_matrix().to_4x4()@Matrix.Scale(s,4)); cnt+=1
    for _ in range(2600):
        x=R.uniform(-60,60); k=R.uniform(0,1.02)
        inf=any(a-.6<x<b+.6 for a,b in falls)
        if inf and not (R.uniform()<.05): continue
        if not inf and math.sin(x*.55+k*3)+math.sin(x*1.7-k*7)+R.normal(0,.6)<-.35: continue
        if abs(x-TX)<1.6: continue
        y=lipY(x)-4*(1-k)-.6; z=-18+(lipZ(x)+18)*k
        obj(B[R.integers(0,5)],M=Matrix.Translation((x,y,z-1))@Euler((R.uniform(.2,.9),0,R.uniform(-.8,.8))).to_matrix().to_4x4()@Matrix.Scale(R.uniform(.5,1.25),4)); cnt+=1
    print('objects',cnt)
    if len(sys.argv)<=5:  # kabut volume di sela pohon
        me=bpy.data.meshes.new('fog'); x0,x1,y0,y1,z0,z1=-110,110,112,330,-32,95
        me.from_pydata([(x,y,z) for x in(x0,x1) for y in(y0,y1) for z in(z0,z1)],[],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)])
        vm=bpy.data.materials.new('fog'); vm.use_nodes=True; N=vm.node_tree.nodes; L=vm.node_tree.links; N.clear()
        o=N.new('ShaderNodeOutputMaterial'); v=N.new('ShaderNodeVolumePrincipled'); g=N.new('ShaderNodeNewGeometry'); n=N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=.035; n.inputs['Detail'].default_value=4
        m=N.new('ShaderNodeMapRange'); m.inputs['From Min'].default_value=.42; m.inputs['From Max'].default_value=.68; m.inputs['To Min'].default_value=.0012; m.inputs['To Max'].default_value=.020
        L.new(g.outputs['Position'],n.inputs['Vector']); L.new(n.outputs[0],m.inputs['Value']); L.new(m.outputs[0],v.inputs['Density']); v.inputs['Color'].default_value=(.93,.97,1,1); v.inputs['Anisotropy'].default_value=.35
        L.new(v.outputs[0],o.inputs['Volume']); obj(me,vm); S.cycles.volume_bounces=1
    # lip table in uv (origin top-left)
    th=math.tan(math.radians(31)); asp=1200/2133
    f=lambda x,z,y:(.5+.5*(x/y)/(th*asp),.5-.5*(z/y)/th)
    xx=np.linspace(-62,62,400); tab=[f(x,lipZ(x),lipY(x)) for x in xx]; dt=np.array([ (TZ-lipZ(TX)) ])
    ds=np.linspace(0,120,600); dd=ds[np.argmin(abs(hill(TX,ds)+lipZ(TX)-TZ))]
    json.dump(dict(lip=tab,falls=[(f(a,15,lipY(a))[0],f(b,15,lipY(b))[0]) for a,b in falls],tall=f(TX,TZ,lipY(TX)+dd),base=f(0,-18,146)[1]),open('lip.json','w'))
else:
    LF=leafmat('bl',[(.006,.030,.010),(.012,.055,.014),(.03,.095,.02),(.075,.15,.03)],.27,.40,True)
    FR=leafmat('fr',[(.012,.045,.012),(.03,.09,.02),(.07,.15,.03)],.45,.35)
    LT=leafmat('lt',[(.05,.022,.010),(.10,.045,.018),(.16,.09,.03)],.6,.1)
    def blade(L,W,up,droop,fold,seed,pet=.35,nt_=30,nu=10):
        r=np.random.default_rng(seed); t=np.linspace(0,1,nt_); u=np.linspace(-1,1,nu+1); ang=up-droop*t**1.4; ds=L/nt_
        cx=np.cumsum(np.cos(ang))*ds; cz=np.cumsum(np.sin(ang))*ds; pl=L*pet; ax=math.cos(up)*pl; az=math.sin(up)*pl
        wd=W*np.sin(np.pi*np.clip(t,0,1)**.72)**.85*(1-.25*t); wd[-1]=.0005; wd[0]=.004
        tw=r.normal(0,.25)*t; V=[];UV=[]
        for i in range(nt_):
            nx,nz=-math.sin(ang[i]),math.cos(ang[i]); ph=r.uniform(0,6)
            for q in u:
                lift=abs(q)*fold*wd[i]-.35*q*q*wd[i]+.045*wd[i]*math.sin(t[i]*34+q*2+seed)*abs(q)+q*tw[i]*wd[i]
                V.append((ax+cx[i]+nx*lift,q*wd[i],az+cz[i]+nz*lift)); UV.append((q,t[i]))
        n=nu+1; F=[[i*n+j,i*n+j+1,(i+1)*n+j+1,(i+1)*n+j] for i in range(nt_-1) for j in range(nu)]
        b=len(V); m=8
        for i in range(m+1):
            s=i/m; c=np.array([ax*s,0,az*s-.02*math.sin(s*3.1)]); rr=.0075*L/.6
            for j in range(5): a=j*2*math.pi/5; V.append((c[0]-math.sin(up)*rr*math.cos(a),rr*math.sin(a),c[2]+math.cos(up)*rr*math.cos(a))); UV.append((0,s*.02))
        F+=[[b+i*5+j,b+i*5+(j+1)%5,b+(i+1)*5+(j+1)%5,b+(i+1)*5+j] for i in range(m) for j in range(5)]
        return mesh('bl%d'%seed,V,F,UV,True,np.full(len(V),r.uniform(0,1)))
    def fern(L,up,droop,seed,n=34):
        r=np.random.default_rng(seed);V=[];F=[];K=[]; t=np.linspace(0,1,n);ang=up-droop*t**1.3;cx=np.cumsum(np.cos(ang))*L/n;cz=np.cumsum(np.sin(ang))*L/n
        for i in range(n):
            if i<n-1:
                b=len(V);V+= [(cx[i],-.002,cz[i]),(cx[i],.002,cz[i]),(cx[i+1],.002,cz[i+1]),(cx[i+1],-.002,cz[i+1])];F.append([b,b+1,b+2,b+3]);K+=[.2]*4
            if i<4: continue
            l=L*.23*math.sin(math.pi*min(1,(t[i]*.93+.07))**.75)+.004; g=np.array([math.cos(ang[i]),0,math.sin(ang[i])])
            for sg in(-1,1):
                c=np.array([cx[i],0,cz[i]]);dr=np.array([0,sg,0])*.93+g*.35;b=len(V);wv=g*L*.0125;kk=r.uniform(.2,.9)
                for s,wf in((0,.7),(.3,1.),(.65,.75),(1,.05)):
                    p=c+dr*l*s-np.array([0,0,.30*l*s*s]);V+=[tuple(p-wv*wf),tuple(p+wv*wf)];K+=[kk]*2
                F+=[[b+2*j,b+2*j+1,b+2*j+3,b+2*j+2] for j in range(3)]
        return mesh('fern%d'%seed,V,F,None,True,K)
    gz=lambda x,y:-1.62+.30*np.exp(-((x-.75)/.75)**2)+.10*np.exp(-((x+.9)/.5)**2)-.55*np.maximum(y-3.1,0)**1.5+.025*noise1(x*6,1)+.02*noise1(y*8+x*3,2)
    xs=np.linspace(-2.2,2.2,260);ys=np.linspace(1.2,4.6,200);X,Y=np.meshgrid(xs,ys)
    rn=np.random.default_rng(3); Z=gz(X,Y)+rn.normal(0,.0025,X.shape); V=np.c_[X.ravel(),Y.ravel(),Z.ravel()];n=260;i=(np.arange(199)[:,None]*n+np.arange(n-1)).ravel()
    obj(mesh('g',V,np.c_[i,i+1,i+n+1,i+n],smooth=True),rockmat((.005,.005,.004),(.024,.019,.014),14,.38,.9,.03))
    lits=[blade(.07,.02,.1,.4,.2,900+k,.05,10,4) for k in range(5)]
    for _ in range(650):
        x=R.uniform(-1.6,1.6);y=R.uniform(1.9,3.6); obj(lits[R.integers(0,5)],LT,Matrix.Translation((x,y,gz(x,y)+.008))@Euler((R.normal(0,.4),R.normal(0,.3),R.uniform(0,6.3))).to_matrix().to_4x4()@Matrix.Scale(R.uniform(.35,1.),4))
    sv=20
    def clump(x,y,n,L,facing=None,sp=6.3,zo=0.):
        global sv
        for k in range(n):
            sv+=1; a=(facing if facing is not None else 0)+(R.uniform(-sp/2,sp/2)); l=L*R.uniform(.65,1.15)
            obj(blade(l,l*R.uniform(.15,.2),R.uniform(.75,1.4),R.uniform(.9,2.1),R.uniform(.2,.5),sv,R.uniform(.35,.7)),LF,Matrix.Translation((x+R.normal(0,.04),y+R.normal(0,.05),gz(x,y)-.03+zo))@Euler((0,0,a)).to_matrix().to_4x4())
    def ferns(x,y,n,L):
        global sv
        for k in range(n):
            sv+=1; obj(fern(L*R.uniform(.7,1.15),R.uniform(.7,1.3),R.uniform(1.1,2.),sv),FR,Matrix.Translation((x,y,gz(x,y)-.01))@Euler((R.normal(0,.15),0,k*6.283/n+R.uniform(-.3,.3))).to_matrix().to_4x4())
    clump(-1.05,2.9,15,.62); clump(-.72,2.65,13,.5); clump(-.98,2.3,11,.42); clump(-1.25,3.2,10,.68); clump(-.42,2.75,7,.3)
    clump(1.15,2.85,12,.5); clump(1.0,2.45,8,.34); clump(1.3,3.1,8,.55)
    ferns(-.3,2.6,9,.33); ferns(-.62,2.25,10,.36); ferns(.72,2.7,8,.26); ferns(.95,2.2,9,.33); ferns(-.05,2.95,7,.2)
S.render.filepath=out
if len(sys.argv)>5:  # depth
    m=bpy.data.materials.new('d'); m.use_nodes=True; N=m.node_tree.nodes; N.clear(); o=N.new('ShaderNodeOutputMaterial'); e=N.new('ShaderNodeEmission'); c=N.new('ShaderNodeCameraData'); d=N.new('ShaderNodeMath'); d.operation='MULTIPLY'; d.inputs[1].default_value=1/300
    L=m.node_tree.links; L.new(c.outputs['View Z Depth'],d.inputs[0]); L.new(d.outputs[0],e.inputs[0]); L.new(e.outputs[0],o.inputs[0]); S.view_layers[0].material_override=m; S.view_settings.view_transform='Raw'; S.cycles.use_denoising=False
bpy.ops.render.render(write_still=True)
