# NMAX Neo dibangun dari garis panel foto samping (meter; +y depan, +z atas, +x kanan motor)
import bpy,sys,math,numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt
from shapely.geometry import Polygon,Point,LineString
from shapely.ops import unary_union
import shapely
from scipy.interpolate import RBFInterpolator,PchipInterpolator
out=sys.argv[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
PITCH=.035                      # di foto motor bertumpu pada standar tengah
def T(p):
    p=np.asarray(p,float).reshape(-1,3).copy();y,z=p[:,1].copy(),p[:,2].copy()
    p[:,2]=z-PITCH*(.667-y);p[:,1]=y-PITCH*(z-.24);return p
MATS={}
def mat(n,c,m,r,coat=0,em=None,es=0,alpha=1):
    k=bpy.data.materials.new(n);k.use_nodes=True;p=k.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value=(*c,1);p.inputs['Metallic'].default_value=m;p.inputs['Roughness'].default_value=r;p.inputs['Coat Weight'].default_value=coat;p.inputs['Coat Roughness'].default_value=.04
    if em:p.inputs['Emission Color'].default_value=(*em,1);p.inputs['Emission Strength'].default_value=es
    p.inputs['Alpha'].default_value=alpha;k.use_backface_culling=False;MATS[n]=k
for a in [('Paint',(.80,.81,.80),0,.28,1),('Seat',(.02,.02,.021),0,.62),('BlackPlastic',(.022,.023,.025),0,.50),('SatinBlack',(.028,.030,.033),0,.33,.15),('GlossBlack',(.006,.006,.007),0,.10,1),
 ('Panel',(.085,.088,.092),.2,.45),('Tire',(.016,.016,.017),0,.78),('Wheel',(.018,.018,.020),.4,.32,.5),('Metal',(.55,.56,.58),1,.28),('DarkMetal',(.10,.10,.11),.9,.42),('Exhaust',(.03,.03,.033),.5,.42),
 ('Gold',(.50,.25,.13),.9,.35),('Visor',(.008,.009,.011),0,.03,1,None,0,.80),('Lens',(.02,.021,.024),0,.04,1),('Reflector2',(.55,.57,.60),.9,.25),('DRL',(.62,.65,.68),0,.15,1,(.9,.96,1),.25),('Headlamp',(.13,.14,.155),.85,.10,1),
 ('TailLight',(.38,.004,.003),0,.12,1,(1,.02,.005),.22),('Amber',(.85,.25,.01),0,.15,1),('Reflector',(.45,.005,.008),0,.2,1),('Glass',(.55,.60,.65),0,.03,1,None,0,.22),('Silver',(.30,.305,.31),.55,.42,.2),('Stitch',(.35,.35,.36),0,.7),('LCD',(.01,.03,.35),0,.2,1,(.02,.06,.9),.6),('Arrow',(.10,.35,.16),0,.25,1),('TellR',(.5,.01,.01),0,.25,1),('TellO',(.7,.25,.01),0,.25,1),('TellB',(.02,.12,.8),0,.25,1),('TellG',(.02,.5,.12),0,.25,1),('Smoke',(.03,.03,.032),0,.05,1,None,0,.45),('Dash',(.03,.05,.06),0,.1,1),('Emblem',(.75,.77,.79),1,.16),('EmblemDark',(.02,.02,.022),.3,.3),('Mirror',(.85,.86,.88),1,.02)]:mat(*a)
BUF={}
def add(mt,V,F,grp='body',tf=True):
    V=T(V) if tf else np.asarray(V,float)
    b=BUF.setdefault((grp,mt),[[],[],0]);b[0].append(V);b[1]+= [tuple(i+b[2] for i in f) for f in F];b[2]+=len(V)
def mir(V,F):return np.asarray(V)*[-1,1,1],[tuple(reversed(f)) for f in F]
def quad(c):
    c=np.asarray(c,float);f=lambda u,v:np.stack([np.ones_like(u),u,v,u*u,u*v,v*v],-1)
    if len(c)<6:f=lambda u,v:np.stack([np.ones_like(u),u,v],-1)
    A=f(c[:,0],c[:,1]);k=np.linalg.lstsq(np.vstack([A,1e-3*np.eye(A.shape[1])]),np.r_[c[:,2],np.zeros(A.shape[1])],rcond=None)[0]
    return lambda u,v:f(u,v)@k
def tps(c,s=1e-6):
    c=np.asarray(c,float);g=RBFInterpolator(c[:,:2],c[:,2],kernel='thin_plate_spline',smoothing=s);return lambda u,v:g(np.stack([u,v],-1))
def smin(fs,k=.0035):
    def g(u,v):
        W=np.stack([f(u,v) for f in fs]);m=W.min(0);return m-k*np.log(np.exp(-(W-m)/k).sum(0))+0*m
    return g
def sym(o):return list(o)+[(-x,z) for x,z in reversed(o) if abs(x)>1e-6]
def symc(c):return [q for a in c for q in ([a] if abs(a[0])<1e-6 else [a,(-a[0],*a[1:])])]
def panel(mt,o,f,ax='x',sides=(1,-1),r=.006,depth=.018,cr=.008,h=.011,off=0,holes=(),sgn=1,holes_poly=()):
    """panel = poligon di tampak samping/depan + permukaan f, tepi membulat dan dinding balik"""
    P=Polygon(o).buffer(0)
    if cr:P=P.buffer(-cr).buffer(cr*2).buffer(-cr)
    if P.geom_type!='Polygon':P=max(P.geoms,key=lambda g:g.area)
    for q_ in holes_poly:P=P.difference(Polygon(q_))
    for c,rad in holes:P=P.difference(Point(c).buffer(rad,quad_segs=8))
    pts=[];edges=[];bnd=[]
    def ring(R,step,keep=False):
        n=max(8,int(R.length/step));q=[R.interpolate(i/n,normalized=True).coords[0] for i in range(n)]
        # sertakan sudut asli supaya garis tetap tegas
        s=len(pts);pts.extend(q);edges.extend([(s+i,s+(i+1)%n) for i in range(n)])
        if keep:bnd.append((s,n))
    for R in [P.exterior,*P.interiors]:ring(R,h*.55,True)
    for d in (r*.3,r*.7,r*1.15):
        Q=P.buffer(-d)
        for g in (Q.geoms if hasattr(Q,'geoms') else [Q]):
            if g.is_empty:continue
            for R in [g.exterior,*g.interiors]:ring(R,h*.55)
    I=P.buffer(-r*1.6);x0,y0,x1,y1=P.bounds
    gx,gy=np.meshgrid(np.arange(x0,x1,h),np.arange(y0,y1,h));gx=gx+((np.arange(gy.shape[0])%2)*h/2)[:,None]
    g=np.c_[gx.ravel(),gy.ravel()]
    if not I.is_empty:pts+=[tuple(p) for p in g[shapely.contains_xy(I,g[:,0],g[:,1])]]
    R=delaunay_2d_cdt([Vector(p) for p in pts],edges,[],0,1e-7);V=np.array([tuple(p) for p in R[0]]);om={}
    for i,l in enumerate(R[3]):
        for a in l:om[a]=i
    cen=np.array([V[list(t)].mean(0) for t in R[2]]);ok=shapely.contains_xy(P,cen[:,0],cen[:,1]);F=[tuple(t) for t,k in zip(R[2],ok) if k]
    d=shapely.distance(P.boundary,shapely.points(V));d=np.clip(d,0,r);w=f(V[:,0],V[:,1])+off-(r-np.sqrt(np.maximum(r*r-(r-d)**2,0)))
    n0=len(V);V3=np.c_[V,w];ex=[]
    for s,n in bnd:
        ids=[om.get(s+i,0) for i in range(n)];b=n0+len(ex);ex+=[(V3[i][0],V3[i][1],V3[i][2]-depth) for i in ids]
        for i in range(n):
            j=(i+1)%n;F.append((ids[j],ids[i],b+i,b+j))
    V3=np.vstack([V3,np.array(ex)])
    if ax=='x':X=np.c_[V3[:,2],V3[:,0],V3[:,1]]
    elif ax=='y':X=np.c_[V3[:,0],sgn*V3[:,2],V3[:,1]]
    else:X=np.c_[V3[:,1],V3[:,0],V3[:,2]]     # (y,x)->z
    flip=(ax=='y' and sgn>0) or ax=='z'
    if flip:F=[tuple(reversed(t)) for t in F]
    if ax=='x':
        if 1 in sides:add(mt,X,F)
        if -1 in sides:add(mt,*mir(X,F))
    else:add(mt,X,F)
def luar(V,F):
    C=V.mean(0);q=0
    for f in F:
        for k in range(1,len(f)-1):q+=np.dot(V[f[0]]-C,np.cross(V[f[k]]-C,V[f[k+1]]-C))
    return F if q>=0 else [tuple(reversed(f)) for f in F]
def grid(mt,G,closeu=False,closev=False,caps=False,grp='body',tf=True,both=False,balik=False):
    G=np.asarray(G,float);a,b=G.shape[:2];F=[]
    for i in range(a-(0 if closeu else 1)):
        for j in range(b-(0 if closev else 1)):F.append((i*b+j,((i+1)%a)*b+j,((i+1)%a)*b+(j+1)%b,i*b+(j+1)%b))
    V=G.reshape(-1,3)
    if caps:
        V=np.vstack([V,G[0].mean(0),G[-1].mean(0)]);n=a*b
        for j in range(b):F.append((n,j,(j+1)%b));F.append((n+1,(a-1)*b+(j+1)%b,(a-1)*b+j))
    F=luar(V,F)
    if balik:F=[tuple(reversed(f)) for f in F]
    add(mt,V,F,grp,tf)
    if both:add(mt,*mir(V,F),grp,tf)
def spl(P,n):
    P=np.asarray(P,float);t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))];t/=t[-1]
    if len(P)==2:return P[0]+(P[1]-P[0])*np.linspace(0,1,n)[:,None]
    from scipy.interpolate import CubicSpline
    return CubicSpline(t,P,bc_type='natural')(np.linspace(0,1,n))
def tube(mt,P,r,n=24,k=12,both=False,sq=None,up=(1,0,0),smooth=True,grp='body',tf=True):
    P=spl(P,n) if smooth else np.asarray(P,float);n=len(P);r=np.interp(np.linspace(0,1,n),np.linspace(0,1,len(np.atleast_1d(r))),np.atleast_1d(r))
    t=np.gradient(P,axis=0);t/=np.linalg.norm(t,axis=1)[:,None];a=np.cross(t,np.asarray(up,float));a/=np.linalg.norm(a,axis=1)[:,None]+1e-9;b=np.cross(t,a)
    th=np.linspace(0,2*np.pi,k,endpoint=False);sx,sy=sq or (1,1)
    e=2/3.2 if sq else 1;C=np.sign(np.cos(th))*abs(np.cos(th))**e*sx;D=np.sign(np.sin(th))*abs(np.sin(th))**e*sy
    G=P[:,None]+r[:,None,None]*(a[:,None]*C[None,:,None]+b[:,None]*D[None,:,None]);grid(mt,G,closev=True,caps=True,both=both,grp=grp,tf=tf)
def rev(mt,c,prof,axis=(1,0,0),n=48,grp='body',tf=True,both=False,closed=False):
    """putar profil [(aksial,radius)] di sekitar poros"""
    ax=np.array(axis,float);ax/=np.linalg.norm(ax);u=np.cross(ax,[0,0,1]);u=u if np.linalg.norm(u)>.1 else np.cross(ax,[0,1,0]);u/=np.linalg.norm(u);v=np.cross(ax,u)
    th=np.linspace(0,2*np.pi,n,endpoint=False);pr=np.asarray(prof,float)
    G=np.asarray(c)+pr[:,0][:,None,None]*ax+pr[:,1][:,None,None]*(np.cos(th)[None,:,None]*u+np.sin(th)[None,:,None]*v);grid(mt,G,closeu=closed,closev=True,grp=grp,tf=tf,both=both)
def box(mt,c,s,R=None,both=False,grp='body',tf=True,ch=.15):
    # balok dengan tepi dipinggul
    s=np.array(s)/2;q=min(s)*ch*2;ring=lambda x,i:[(x,y*(s[1]-i),z*(s[2]-i)) for y,z in((1,1),(-1,1),(-1,-1),(1,-1))]
    G=np.array([ring(-s[0],q),ring(-s[0]+q,0),ring(s[0]-q,0),ring(s[0],q)])
    if R is not None:G=G@np.array(R).T
    grid(mt,G+np.array(c),closev=True,caps=True,both=both,grp=grp,tf=tf)
def rx(a):c,s=math.cos(a),math.sin(a);return [[1,0,0],[0,c,-s],[0,s,c]]

def logo(mt,c,ax_,r):   # cakram emblem dengan tiga garpu
    ax_=np.array(ax_,float);ax_/=np.linalg.norm(ax_);u=np.cross(ax_,[0,0,1]);u/=np.linalg.norm(u);v=np.cross(u,ax_);c=np.array(c)
    rev('EmblemDark',c,[(0,0),(.0015,0),(.0015,r*.9),(0,r*.9)][::-1],axis=ax_,n=32);rev(mt,c,[(0,r),(.0032,r),(.0038,r*.94),(.0032,r*.86),(0,r*.86)],axis=ax_,n=40)
    for k in range(3):
        a=np.pi/2+k*2*np.pi/3;d=u*math.cos(a)+v*math.sin(a);e=-u*math.sin(a)+v*math.cos(a)
        o_=c+ax_*.0022
        tube(mt,[o_,o_+d*r*.36],r*.085,n=2,k=8,up=ax_);tube(mt,[o_+d*r*.33,o_+d*r*.90],r*.065,n=2,k=8,up=ax_)
        for w in(-1,1):tube(mt,[o_+d*r*.34,o_+d*r*.40+e*w*r*.17,o_+d*r*.55+e*w*r*.215,o_+d*r*.84+e*w*r*.215],r*.06,n=14,k=8,up=ax_)
# ================= PANEL CAT =================
S1=quad([(.45,.865,.262),(.30,.945,.248),(.55,.79,.256),(.395,.82,.259),(.49,.67,.258),(.52,.60,.252),(.585,.49,.232),(.60,.70,.248),(.36,1.0,.256)])
def lin(c):
    c=np.array(c,float);k=np.linalg.lstsq(np.c_[np.ones(len(c)),c[:,:2]],c[:,2],rcond=None)[0];return lambda u,v:k[0]+k[1]*u+k[2]*v
S2=lin([(.40,.90,.262),(.55,.79,.254),(.598,.90,.186),(.50,.99,.197),(.455,1.02,.204),(.36,1.0,.232)])
S3=lin([(.56,.79,.252),(.60,.83,.198),(.60,.90,.190),(.625,.72,.178),(.61,.70,.205),(.585,.70,.240)])
S4=quad([(.645,.66,.126),(.665,.607,.144),(.60,.50,.203),(.575,.60,.236),(.60,.70,.218)])
shield=smin([S1,S2,S3,S4],.0016)
O_sh=[(.455,1.02),(.42,1.021),(.365,1.006),(.335,.983),(.297,.947),(.34,.905),(.395,.82),(.445,.74),(.492,.675),(.491,.64),(.52,.575),(.58,.472),(.588,.472),(.607,.505),(.64,.56),(.665,.607),(.645,.66),(.625,.72),(.61,.79),(.598,.865),(.597,.90),(.55,.95),(.50,.99)]
panel('Paint',O_sh,shield,r=.007,depth=.022,cr=.006,h=.006)
belly=smin([quad([(.56,.44,.165),(.49,.425,.198),(.40,.35,.228),(.29,.27,.240),(.18,.203,.240),(0,.232,.228),(-.08,.25,.215),(.10,.21,.236)]),quad([(.49,.35,.200),(.425,.27,.212),(.38,.24,.222),(.30,.20,.226),(.355,.165,.196),(.22,.142,.190),(.10,.17,.198),(0,.20,.208),(.2,.18,.222)])])
O_be=[(.56,.44),(.49,.426),(.468,.41),(.40,.35),(.29,.27),(.262,.222),(.24,.206),(.18,.203),(.10,.212),(0,.233),(-.08,.252),(-.076,.243),(-.05,.230),(0,.20),(.10,.17),(.18,.145),(.22,.141),(.32,.149),(.36,.166),(.385,.205),(.425,.27),(.49,.35)]
panel('Paint',O_be,belly,r=.005,depth=.03,cr=.004,h=.006)
rearp=smin([quad([(-.195,.618,.196),(-.35,.655,.212),(-.50,.70,.225),(-.62,.74,.222),(-.75,.79,.186),(-.57,.648,.216),(-.70,.715,.200),(-.815,.797,.150)]),quad([(-.27,.65,.200),(-.42,.72,.203),(-.58,.80,.182),(-.71,.834,.146),(-.50,.72,.222),(-.64,.76,.212),(-.79,.80,.150),(-.35,.68,.205)])],.003)
O_re=[(-.195,.618),(-.27,.65),(-.35,.682),(-.42,.72),(-.50,.765),(-.58,.80),(-.66,.823),(-.71,.834),(-.75,.826),(-.818,.797),(-.78,.765),(-.70,.715),(-.62,.665),(-.57,.648),(-.50,.646),(-.42,.645),(-.37,.635),(-.31,.617)]
panel('Paint',O_re,rearp,r=.006,cr=.004,h=.0045)
# tutup garpu depan dengan dua lubang baut
fk=tps([(.615,.51,.092),(.695,.485,.098),(.66,.44,.112),(.59,.445,.100),(.735,.36,.100),(.70,.34,.112),(.65,.33,.104),(.757,.28,.094),(.725,.21,.094),(.72,.27,.104)])
panel('Paint',[(.615,.512),(.68,.497),(.695,.484),(.712,.44),(.735,.36),(.758,.28),(.75,.24),(.725,.207),(.70,.235),(.65,.33),(.588,.445)],fk,r=.006,depth=.035,cr=.006,holes=[((.663,.418),.0095),((.702,.333),.0095)])
for q in((.663,.418),(.702,.333)):rev('BlackPlastic',(.085,*q),[(0,0),(0,.0105),(.02,.0105),(.02,.006),(.012,.005),(.012,0)],n=20,both=True)
# ================= PANEL HITAM =================
darkr=tps([(-.25,.557,.198),(-.43,.642,.210),(-.57,.645,.210),(-.40,.49,.170),(-.53,.585,.182),(-.76,.73,.130),(-.62,.61,.168),(-.35,.52,.192),(-.68,.69,.19)])
panel('BlackPlastic',[(-.25,.557),(-.30,.590),(-.37,.626),(-.43,.639),(-.57,.642),(-.625,.659),(-.70,.709),(-.775,.757),(-.77,.72),(-.70,.66),(-.60,.61),(-.53,.585),(-.46,.545),(-.42,.50),(-.40,.48),(-.365,.508),(-.35,.52)],darkr,r=.005,cr=.004,off=-.003)
_t=np.array([(.47,.640),(.36,.655),(.30,.650),(.25,.625),(.20,.590),(.16,.581),(.10,.588),(.04,.602),(-.02,.6165),(-.10,.6165),(-.20,.609),(-.33,.606)])[::-1]
_b=np.array([(.47,.590),(.38,.588),(.30,.540),(.22,.511),(.10,.535),(0,.561),(-.10,.563),(-.20,.546),(-.33,.525)])[::-1]
_y=np.linspace(-.33,.47,70);_zt=PchipInterpolator(*_t.T)(_y);_zb=PchipInterpolator(*_b.T)(_y);_x=np.interp(_y,[-.33,-.19,0,.3,.47],[.178,.186,.207,.198,.196]);_e=np.interp(_y,[-.2,0,.15,.47],[14,5,2.6,3]);G=[]
for y,a,b,x,e in zip(_y,_zt,_zb,_x,_e):
    u=np.sin(np.linspace(-1,1,45)*np.pi/2);G.append(np.c_[x*u,np.full(45,y),b+(a-b)*(1-abs(u)**e)])
grid('BlackPlastic',np.array(G)[::-1])
boom=smin([quad([(.44,.56,.205),(.30,.50,.215),(.1,.50,.228),(-.05,.50,.232),(-.2,.48,.226),(-.34,.50,.204),(.02,.442,.230),(-.15,.395,.222),(.26,.45,.214),(-.28,.455,.212)]),quad([(.44,.58,.200),(.30,.53,.200),(.22,.508,.202),(.10,.53,.207),(0,.558,.209),(-.1,.56,.209),(-.22,.54,.209),(-.34,.52,.202),(-.05,.515,.232),(.1,.495,.229)])])
panel('SatinBlack',[(.468,.583),(.38,.580),(.30,.533),(.22,.505),(.10,.529),(0,.555),(-.10,.557),(-.20,.540),(-.35,.519),(-.335,.49),(-.28,.452),(-.20,.402),(-.15,.396),(-.10,.41),(-.04,.435),(.02,.442),(.10,.432),(.18,.42),(.26,.435),(.33,.448),(.38,.47),(.43,.53)],boom,r=.006,cr=.006,h=.006)
for q in((.409,.52),(.335,.474)):rev('Metal',(.196,*q),[(0,0),(0,.0085),(.016,.0085),(.018,.006),(.016,.004),(.016,0)],n=18,both=True)
low=tps([(.49,.47,.17),(.26,.43,.185),(0,.43,.195),(-.2,.39,.198),(-.08,.305,.186),(.2,.255,.182),(.4,.36,.175),(.1,.34,.172)])
panel('BlackPlastic',[(.56,.455),(.52,.52),(.46,.56),(.42,.52),(.37,.466),(.32,.444),(.26,.431),(.18,.416),(.10,.428),(.02,.438),(-.04,.431),(-.10,.406),(-.15,.392),(-.20,.398),(-.19,.34),(-.05,.27),(.10,.24),(.24,.235),(.29,.285),(.40,.365),(.47,.425)],low,r=.005,cr=.004)
panel('Panel',[(-.278,.447),(-.20,.398),(-.15,.36),(-.085,.311),(-.20,.315),(-.213,.325),(-.24,.375)],tps([(-.27,.44,.208),(-.2,.35,.214),(-.09,.312,.208),(-.21,.32,.206)]),r=.004,cr=.003)
panel('BlackPlastic',[(.24,.21),(.10,.217),(0,.238),(-.08,.257),(-.085,.307),(-.20,.311),(-.215,.322),(-.245,.375),(-.283,.45),(-.335,.486),(-.345,.44),(-.30,.33),(-.25,.27),(-.21,.245),(-.16,.20),(-.02,.172),(.10,.166)],tps([(.2,.2,.19),(-.08,.28,.204),(-.25,.35,.2),(-.33,.46,.18),(-.1,.20,.17),(.1,.18,.18),(-.2,.28,.198)]),r=.005,cr=.004)
# lantai pijakan kaki dan karet
fl=[(.55,.442),(.47,.415),(.40,.357),(.295,.277),(.262,.232),(.24,.2155),(.18,.212),(.10,.221),(0,.242),(-.08,.262),(-.19,.318)]
fp=np.array(fl);xo=np.interp(fp[::-1,0],[-.19,0,.3,.47,.55],[.198,.222,.232,.2,.165])[::-1]
grid('BlackPlastic',np.stack([np.c_[np.full(len(fp),.12),fp],np.c_[xo,fp]],1)[:,::-1],both=True)
for i in range(9):
    y=.24-.035*i;z=np.interp(y,fp[::-1,0],fp[::-1,1])+.002;tube('Seat',[(.178,y,z),(.222,y,z)],.0045,n=2,k=8,both=True)
# inti gelap di dalam bodi
def slab(mt,o,w,both=False):
    n=len(o);V=[(-w,*p) for p in o]+[(w,*p) for p in o];P=Polygon(o);F=[]
    for t in delaunay_2d_cdt([Vector(p) for p in o],[(i,(i+1)%n) for i in range(n)],[],1,1e-7)[2]:F+=[tuple(t),tuple(n+i for i in reversed(t))]
    add(mt,V,F+[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)])
slab('BlackPlastic',[(.47,.60),(.30,.60),(.17,.55),(0,.585),(-.3,.60),(-.45,.66),(-.66,.77),(-.70,.72),(-.50,.60),(-.36,.50),(-.30,.33),(-.2,.21),(.2,.17),(.33,.19),(.385,.30),(.42,.42)],.135)
grid('BlackPlastic',np.array([[(x*w,y,z) for x in(-1,-.5,0,.5,1)] for y,z,w in[(.60,.66,.17),(.57,.60,.185),(.53,.54,.19),(.48,.47,.185),(.43,.39,.18),(.39,.27,.185),(.36,.18,.17)]]))
# sisi dalam tameng (menghadap pengendara)
ie=[(.945,.300,.300),(.905,.262,.338),(.86,.240,.370),(.80,.228,.408),(.74,.238,.447),(.675,.285,.490),(.62,.335,.505),(.575,.37,.525)]
c=[]
for z,cy,ey in ie:
    c+=[(0,z,-cy),(.09,z,-cy-.0),(.17,z,-(cy*.72+ey*.28)),(.243 if z>.6 else .225,z,-ey)]
panel('BlackPlastic',sym([(0,.955),(.12,.96),(.235,.95),(.246,.86),(.245,.78),(.236,.67),(.224,.59),(.10,.585),(0,.585)]),tps(symc(c),1e-5),'y',sgn=-1,r=.006,cr=.01,h=.013)
pk=tps(symc(c),1e-5)
panel('SatinBlack',[(.10,.925),(.205,.928),(.222,.86),(.216,.74),(.17,.70),(.105,.73)],pk,'y',sgn=-1,r=.008,depth=.008,cr=.014,off=.009)
panel('SatinBlack',[(-.10,.925),(-.205,.928),(-.222,.86),(-.216,.74),(-.17,.70),(-.105,.73)],pk,'y',sgn=-1,r=.008,depth=.008,cr=.014,off=.009)
for s_ in(1,-1):panel('Silver',[(s_*a,b) for a,b in[(.098,.917),(.190,.945),(.214,.938),(.208,.923),(.126,.893),(.092,.800),(.089,.755),(.070,.755),(.071,.805)]],pk,'y',sgn=-1,r=.004,depth=.012,cr=.003,off=.011,h=.008)
LK=[(-.128,.893),(-.206,.914),(-.219,.872),(-.207,.832),(-.142,.826),(-.122,.858)]
panel('SatinBlack',list(Polygon(LK).buffer(.007,join_style=2).exterior.coords)[:-1],pk,'y',sgn=-1,r=.005,depth=.01,cr=.005,off=.0125,h=.009);panel('GlossBlack',LK,pk,'y',sgn=-1,r=.002,depth=.003,cr=.006,off=.0135,h=.01)
panel('SatinBlack',[(.128,.890),(.206,.914),(.219,.874),(.211,.850),(.136,.842)],pk,'y',sgn=-1,r=.005,depth=.01,cr=.005,off=.0145,h=.009);panel('GlossBlack',[(.140,.836),(.209,.843),(.203,.828),(.146,.822)],pk,'y',sgn=-1,r=.002,depth=.004,cr=.004,off=.0125,h=.009)
# kunci putar, dua tombol, dan tutup abu-abu di bawahnya
ky=lambda z,o=0:-float(pk(np.array([0.]),np.array([z]))[0])-o
panel('GlossBlack',[(-.046,.905),(.046,.905),(.050,.86),(.040,.748),(-.040,.748),(-.050,.86)],pk,'y',sgn=-1,r=.003,depth=.008,cr=.006,off=.004,h=.009)
panel('SatinBlack',[(-.034,.848),(.034,.848),(.036,.80),(.032,.757),(-.032,.757),(-.036,.80)],pk,'y',sgn=-1,r=.004,depth=.008,cr=.007,off=.010,h=.008)
kc=(0,ky(.815,.009),.815);kx=(0,-1,.10);rev('DarkMetal',kc,[(0,.0275),(.006,.0275),(.008,.0255),(.0075,.019)],axis=kx,n=48);rev('SatinBlack',kc,[(.006,.0190),(.010,.0185),(.011,.015),(.011,0)],axis=kx,n=40)
for a in np.arange(0,2*np.pi,np.pi/6):
    if abs(a-np.pi*1.5)>.3:tube('Stitch',[(.0225*math.cos(a),ky(.815,.0172),.815+.0225*math.sin(a)),(.0245*math.cos(a),ky(.815,.0170),.815+.0245*math.sin(a))],.0006,n=2,k=5,smooth=False,up=(0,1,0))
tube('SatinBlack',[(-.006,ky(.815,.024),.830),(.005,ky(.815,.026),.802)],[.0052,.0068],n=8,k=14,sq=(1,1.7),up=(0,1,0))
for x_ in(-.0155,.0155):box('GlossBlack',(x_,ky(.772,.012),.772),(.027,.008,.014),ch=.25);tube('Stitch',[(x_-.005,ky(.772,.0168),.772),(x_+.005,ky(.772,.0168),.772)],.0007,n=2,k=5,smooth=False,up=(0,1,0))
panel('Silver',[(-.046,.738),(.046,.738),(.040,.640),(.030,.632),(-.030,.632),(-.040,.640)],pk,'y',sgn=-1,r=.007,depth=.012,cr=.006,off=.010,h=.009)
# ================= MUKA =================
fc=tps(symc([(0,1.05,.49),(0,1.0,.535),(0,.93,.600),(0,.875,.646),(0,.80,.684),(0,.745,.676),(0,.69,.655),(.05,.875,.637),(.05,.79,.674),(.05,.73,.663),(.10,1.0,.522),(.10,.90,.610),(.10,.82,.644),(.10,.74,.650),(.16,.93,.574),(.16,.85,.620),(.15,.78,.637),(.13,.70,.645),(.205,.88,.613),(.185,.80,.629),(.19,1.0,.497),(.175,.95,.548),(.19,1.05,.45),(.215,1.0,.485),(.215,.93,.566)]),1e-5)
# topeng atas doff, sudut bodi yang masuk di atas lampu
panel('SatinBlack',sym([(0,.884),(.012,.883),(.034,.873),(.0535,.850),(.0545,.792),(.157,.857),(.170,.90),(.193,1.0),(.185,1.03),(.10,1.036),(0,1.036)]),fc,'y',r=.005,cr=.002,off=.005,h=.009)
for s_ in(1,-1):panel('Paint',[(s_*a,b) for a,b in[(.160,.8585),(.2065,.888),(.214,.93),(.216,1.0),(.196,1.0),(.173,.90)]],fc,'y',r=.005,cr=.002,off=.002,h=.008)
# kaca lampu hitam menyatu kiri-kanan, garis atas menukik ke hidung
O_eye=[(0,.800),(.050,.788),(.158,.8525),(.2065,.883),(.198,.840),(.184,.798),(.164,.745),(.1445,.700),(.122,.706),(.121,.738),(.107,.745),(.075,.727),(.035,.708),(0,.694)]
panel('Lens',sym(O_eye),fc,'y',r=.004,cr=.002,off=-.003,h=.008)
def fpath(P,o=0):P=np.array(P,float);return np.c_[P[:,0],fc(P[:,0],P[:,1])+o,P[:,1]]
def ftube(mt,P,r,o=0,both=True,n=30,sm=False,sq=None):
    P=np.array(P,float);L=LineString(P);q=[L.interpolate(i/(n-1),normalized=True).coords[0] for i in range(n)];tube(mt,fpath(q,o),r,smooth=False,both=both,up=(0,1,0),sq=sq)
ftube('GlossBlack',[(.052,.789),(.158,.8535),(.208,.885),(.199,.840),(.185,.797),(.165,.744),(.1455,.698),(.121,.704)],.0032,-.001,n=90)
# reflektor bergaris halus di sisi luar
HX=[(.190,.846),(.152,.806),(.129,.778),(.1275,.716),(.141,.709),(.160,.750),(.179,.800)]
for s_ in(1,-1):
    panel('Headlamp',[(s_*a,b) for a,b in HX],fc,'y',r=.002,cr=.002,depth=.006,off=-.0005)
    PP=Polygon(HX).buffer(-.0035)
    for z in np.arange(.711,.846,.0052):
        g=PP.intersection(LineString([(.10,z),(.22,z+.012)]))
        for l in (g.geoms if hasattr(g,'geoms') else [g]):
            if l.is_empty or l.length<.004:continue
            n_=int(l.length/.0042)
            for k in range(n_):
                a=l.interpolate((k+.16)/n_,normalized=True);b=l.interpolate((k+.84)/n_,normalized=True)
                tube('Reflector2',fpath([(s_*a.x,a.y),(s_*b.x,b.y)],.0008),.00155,n=2,k=4,smooth=False,up=(0,1,0))
# alur DRL menekuk, bingkai gelap di atas-bawahnya
D_=[(.163,.842),(.128,.8165),(.073,.787),(.056,.783),(.055,.771),(.072,.772),(.123,.797),(.150,.823)]
for s_ in(1,-1):panel('DRL',[(s_*a,b) for a,b in D_],fc,'y',r=.003,cr=.002,depth=.006,off=.0015,h=.006)
ftube('GlossBlack',[(.055,.766),(.073,.767),(.124,.791),(.127,.775),(.126,.742)],.0030,.000,n=40)
ftube('GlossBlack',[(.050,.758),(.080,.752),(.108,.762)],.0022,-.001,n=20)
# hidung: bingkai bersudut, kotak bening berisi proyektor
def ring2(mt,o,i_,off,r,depth=.03,h=.005):
    P=Polygon(sym(o)).difference(Polygon(sym(i_)));e=list(P.exterior.coords)[:-1];q=[list(g.coords)[:-1] for g in P.interiors]
    return e,q
A_o=[(0,.881),(.011,.880),(.032,.870),(.0505,.848),(.0515,.790),(.046,.756),(.034,.744)]
A_i=[(.0265,.752),(.0345,.768),(.0385,.818),(.036,.840),(.022,.853),(0,.856)]
for s_ in(1,-1):
    half=[(s_*a,b) for a,b in A_o+A_i];panel('GlossBlack',half,fc,'y',r=.0045,cr=.0015,depth=.03,off=.013,h=.006)
panel('GlossBlack',sym([(0,.858),(.030,.856),(.042,.838),(.040,.750),(0,.745)]),fc,'y',r=.002,cr=.002,depth=.004,off=-.001)
yn=lambda z,o=0:float(fc(np.array([0.]),np.array([z]))[0])+o
c1=(0,yn(.826,-.006),.826);ax_=(0,1,.10)
rev('Headlamp',c1,[(0,.030),(.004,.029),(.002,.019)],axis=ax_,n=40);rev('Reflector2',c1,[(.003,.0195),(.008,.0190),(.0085,.0165),(.006,.0160)],axis=ax_,n=40);rev('Headlamp',c1,[(.005,.0165),(.011,.0135),(.014,.008),(.0152,0)],axis=ax_,n=36)
panel('Headlamp',sym([(0,.793),(.024,.794),(.028,.776),(.023,.762),(0,.760)]),fc,'y',r=.003,cr=.003,depth=.004,off=.003)
panel('Glass',sym([(0,.855),(.021,.852),(.0355,.839),(.038,.818),(.034,.768),(.026,.753),(0,.750)]),fc,'y',r=.011,cr=.003,depth=.004,off=.019,h=.005)
# proyektor bawah di ceruk dagu kaca
c2=(0,yn(.727,-.002),.727)
panel('GlossBlack',[(-.046,.752),(.046,.752),(.040,.727),(.022,.704),(0,.696),(-.022,.704),(-.040,.727)],fc,'y',r=.005,cr=.003,depth=.02,off=.004,h=.006)
rev('GlossBlack',c2,[(.004,.0215),(.011,.0210),(.012,.0185),(.007,.0175)],axis=ax_,n=40);rev('Reflector2',c2,[(.006,.0178),(.010,.0172),(.0095,.0150)],axis=ax_,n=40);rev('Headlamp',c2,[(.007,.0152),(.012,.0122),(.0145,.007),(.0155,0)],axis=ax_,n=36)
# dagu doff dengan bibir V
chin=tps(symc([(0,.69,.650),(0,.65,.641),(0,.61,.622),(.06,.73,.655),(.06,.69,.645),(.06,.63,.625),(.12,.735,.638),(.12,.70,.632),(.155,.63,.610),(.12,.64,.617)]),1e-5)
panel('SatinBlack',sym([(0,.691),(.036,.705),(.075,.724),(.107,.741),(.1185,.733),(.1185,.702),(.126,.692),(.146,.692),(.160,.632),(.10,.630),(0,.606)]),chin,'y',r=.004,cr=.002,off=-.001,h=.008)
panel('SatinBlack',sym([(0,.655),(.045,.667),(.096,.684),(.120,.675),(.127,.655),(.090,.652),(.045,.639),(0,.627)]),chin,'y',r=.006,cr=.002,depth=.03,off=.013,h=.006)
for s_ in(1,-1):
    rev('Metal',(s_*.088,.606,.600),[(0,.0095),(.006,.0095),(.008,.006),(.008,0)],axis=(0,1,.1),n=20);rev('Metal',(s_*.088,.600,.575),[(0,.008),(.006,.008),(.008,.005),(.008,0)],axis=(0,1,.1),n=20)
# windshield
_vs=quad(symc([(0,.895,.645),(0,1.05,.562),(0,1.20,.470),(.07,.90,.622),(.08,1.05,.535),(.08,1.19,.445),(.155,1.02,.475),(.13,1.12,.437),(.11,.96,.560)]))
vs=lambda u,v:_vs(u,v)+.020*np.clip((1.10-v)/.10,0,1)
panel('Visor',sym([(0,.894),(.060,.907),(.090,.922),(.152,1.030),(.159,1.085),(.136,1.155),(.100,1.196),(.05,1.205),(0,1.207)]),vs,'y',r=.003,cr=.008,depth=.003)
_w=lambda P,o:np.c_[np.array(P)[:,0],vs(np.array(P)[:,0],np.array(P)[:,1])+o,np.array(P)[:,1]]
_L=LineString([(-.143,1.014),(-.090,.922),(-.060,.907),(0,.894),(.060,.907),(.090,.922),(.143,1.014)]);tube('BlackPlastic',_w([_L.interpolate(i/90,normalized=True).coords[0] for i in range(91)],-.006),.0052,smooth=False,k=10)
for q in((.074,.932),(.136,1.045),(.030,.955)):rev('Metal' if q[0]>.05 else 'BlackPlastic',(q[0],float(vs(np.array([q[0]]),np.array([q[1]]))[0]),q[1]),[(-.001,.0085),(.002,.0085),(.0035,.0065),(.002,.004),(.002,0)],axis=(.2,1,.55),n=24,both=True)
# ================= RUMAH SPIDO, STANG =================
hy=lambda z:.378+.55*(z-1.02)             # bidang bibir tudung, condong ke depan
HO=[(.142,1.028),(.146,1.066),(.101,1.140),(.080,1.152),(0,1.156)];HI=[(.066,1.137),(.084,1.128),(.120,1.068),(.110,1.030)]
panel('SatinBlack',HO+[(-a,b) for a,b in HO[:-1][::-1]]+[(-a,b) for a,b in HI[::-1]]+[(0,1.140)]+HI,lambda u,v:-hy(v),'y',sgn=-1,r=.006,depth=.030,cr=.003,h=.008)
_h=LineString(sym(HO[::-1]) if 0 else HO+[(-a,b) for a,b in HO[::-1][1:]]);_q=np.array([_h.interpolate(i/60,normalized=True).coords[0] for i in range(61)])
grid('SatinBlack',np.array([[(x*(.985-.12*k_),hy(z)+.006+(.030+.30*max(0,1.15-z))*k_,z-.003-.018*k_*k_) for x,z in _q] for k_ in np.linspace(0,1,7)]))
mw=lambda o=0:(lambda u,v:-(hy(v)+.024)+o)
my=lambda z,o=0:hy(z)+.024-o
_i=LineString(HI[::-1]+[(0,1.140)]+[(-a,b) for a,b in HI]);_q=np.array([_i.interpolate(i/50,normalized=True).coords[0] for i in range(51)])
grid('BlackPlastic',np.array([[(x*(1-.05*k_),hy(z)+.002+.024*k_,z-.003*k_) for x,z in _q] for k_ in np.linspace(0,1,4)]),balik=True)
MF=[(0,1.139),(.064,1.136),(.081,1.126),(.117,1.068),(.108,1.040),(.092,1.026),(0,1.022)]
panel('GlossBlack',sym(MF),mw(),'y',sgn=-1,r=.002,depth=.006,cr=.003,h=.012)
# bingkai timbul: layar tengah dan dua mata panah
def ringp(mt,o,t,off,dp=.006,r=.002):
    P=Polygon(o);a=list(P.exterior.coords)[:-1];b=list(P.buffer(-t,join_style=2).exterior.coords)[:-1]
    panel(mt,a,mw(off),'y',sgn=-1,r=r,depth=dp,cr=.0015,h=.006,holes_poly=[b])
LC=[(-.046,1.098),(.046,1.098),(.047,1.054),(.040,1.046),(-.040,1.046),(-.047,1.054)]
ringp('SatinBlack',LC,.0035,.0065);panel('LCD',list(Polygon(LC).buffer(-.0028,join_style=2).exterior.coords)[:-1],mw(.002),'y',sgn=-1,r=.0006,depth=.002,cr=.0005,h=.012)
for s_ in(1,-1):
    AR=[(s_*a,b) for a,b in[(.056,1.096),(.068,1.096),(.089,1.068),(.076,1.047),(.056,1.050)]];ringp('SatinBlack',AR,.0045,.0055)
    panel('Arrow',[(s_*a,b) for a,b in[(.0625,1.088),(.0665,1.088),(.0800,1.068),(.0715,1.056),(.0625,1.057)]],mw(.003),'y',sgn=-1,r=.001,depth=.002,cr=.001,h=.006)
    tube('SatinBlack',[(s_*.050,my(1.103,.005),1.103),(s_*.070,my(1.104,.005),1.104),(s_*.092,my(1.110,.004),1.110)],.0018,n=12,k=8,up=(0,1,0))
    for a,b in(((.0735,1.0695),(.0665,1.0695)),((.0735,1.0695),(.0705,1.0725)),((.0735,1.0695),(.0705,1.0665))):tube('GlossBlack',[(s_*a[0],my(a[1],.0052),a[1]),(s_*b[0],my(b[1],.0052),b[1])],.0008,n=2,k=6,smooth=False,up=(0,1,0))
tube('SatinBlack',[(-.050,my(1.103,.005),1.103),(.050,my(1.103,.005),1.103)],.0018,n=2,k=8,up=(0,1,0))
for x_,m_ in((-.036,'TellR'),(-.026,'TellR'),(-.008,'TellB'),(.002,'TellO'),(.012,'TellG'),(.022,'TellO'),(.032,'TellR')):rev(m_,(x_,my(1.1115,.001),1.1115),[(0,.0030),(.0008,.0028),(.001,0)],axis=(0,-1,.5),n=6)
panel('SatinBlack',[(-.026,1.134),(.026,1.134),(.018,1.122),(-.018,1.122)],mw(.004),'y',sgn=-1,r=.0015,depth=.004,cr=.001,h=.006)
panel('Glass',sym(MF),mw(.011),'y',sgn=-1,r=.002,depth=.001,cr=.003,h=.02)
panel('BlackPlastic',[(.49,-.135),(.49,.135),(.455,.165),(.42,.195),(.36,.226),(.31,.22),(.30,0),(.31,-.22),(.36,-.226),(.42,-.195),(.455,-.165)],lambda u,v:.995-.25*(.45-u)-.5*v*v,'z',r=.008,cr=.01,h=.016)
# penutup setang: sisi pengendara miring 45 derajat, sisi depan melandai ke spido
by=lambda x,z:.198+.85*(z-1.01)+1.0*x*x
OC=sym([(0,1.096),(.122,1.096),(.150,1.089),(.190,1.080),(.197,1.056),(.190,1.022),(.150,1.014),(.100,.996),(.058,.980),(0,.978)])
panel('SatinBlack',OC,lambda u,v:-by(u,v),'y',sgn=-1,r=.010,depth=.018,cr=.008,h=.008)
fy_=lambda u,v:by(u,np.full_like(v,1.094))+(1.096-v)*np.clip(.85-3.0*abs(u),.16,1)
panel('SatinBlack',list(Polygon(OC).buffer(-.004).exterior.coords)[:-1],lambda u,v:fy_(u,v)+.006,'y',sgn=1,r=.012,depth=.001,cr=.004,h=.010)
bw=lambda u,v:-by(u,v)
panel('Seat',sym([(0,1.0935),(.067,1.0935),(.0655,1.058),(.0585,1.022),(.044,1.010),(0,1.008)]),bw,'y',sgn=-1,r=.007,depth=.008,cr=.003,off=.007,h=.007)
for s_ in(1,-1):
    panel('Seat',[(s_*a,b) for a,b in[(.0705,1.0935),(.106,1.0935),(.103,1.078),(.0655,1.031),(.0690,1.058)]],bw,'y',sgn=-1,r=.005,depth=.008,cr=.002,off=.0045,h=.007)
    panel('Silver',[(s_*a,b) for a,b in[(.109,1.0935),(.126,1.0935),(.121,1.070),(.068,1.0065),(.0615,1.020),(.1065,1.0765)]],bw,'y',sgn=-1,r=.004,depth=.008,cr=.002,off=.0065,h=.006)
logo('Emblem',(0,by(0,1.056)-.0068*1.3,1.056),(0,-1,.85),.0150)
tube('DarkMetal',[(.196,.2235,1.046),(.22,.215,1.047),(.37,.165,1.045)],.0111,both=True)
# grip: pangkal bergerigi, badan berlekuk, bandul ujung
GA=np.array([.945,-.33,0]);GU=np.array([.33,.945,0]);G0=np.array([.250,.2055,1.046])
rev('Seat',G0,[(-.002,.0),(-.002,.0215),(.003,.0215),(.006,.0180),(.012,.0172),(.060,.0165),(.100,.0172),(.108,.0185),(.111,.0185),(.112,0)],axis=GA,n=40,both=True)
for i in range(11):
    for m_ in range(14):
        if i<5:
            a=m_*2*np.pi/14+(i%2)*np.pi/14;p=G0+GA*(.014+i*.005)+.0172*(GU*math.cos(a)+np.array([0,0,1])*math.sin(a));rev('BlackPlastic',p,[(0,.0018),(.0011,0)],axis=GU*math.cos(a)+np.array([0,0,1])*math.sin(a),n=4,both=True)
for w_ in range(5):
    L_=[]
    for t in np.linspace(0,1,26):
        a=w_*2*np.pi/5+.45*math.sin(t*np.pi*2);L_.append(G0+GA*(.042+.060*t)+(.0168+.0003*math.sin(t*3))*(GU*math.cos(a)+np.array([0,0,1])*math.sin(a)))
    tube('BlackPlastic',L_,.0012,smooth=False,k=6,both=True)
rev('DarkMetal',G0+GA*.112,[(0,0),(0,.0165),(.004,.0185),(.014,.0185),(.019,.0150),(.021,.008),(.018,0)],axis=GA,n=28,both=True)
# rumah saklar dengan tombol
MR=np.array([[.945,.33,0],[-.33,.945,0],[0,0,1]])
SC=np.array([.2235,.2155,1.046]);tl=math.radians(35);RX=np.array([[1,0,0],[0,math.cos(tl),math.sin(tl)],[0,-math.sin(tl),math.cos(tl)]])
def sb(mt,o,sz,sd,ch=.25):   # o: posisi lokal (sepanjang stang, belakang, atas) di muka saklar
    M_=MR@RX;V0=len(BUF.get(('body',mt),[[],[],0])[0]);c=SC+M_@np.array([o[0],-o[1],o[2]])
    sz=np.array(sz)/2;q=min(sz)*ch*2;rg=lambda x,i:[(x,y*(sz[1]-i),z*(sz[2]-i)) for y,z in((1,1),(-1,1),(-1,-1),(1,-1))]
    Gm=np.array([rg(-sz[0],q),rg(-sz[0]+q,0),rg(sz[0]-q,0),rg(sz[0],q)])@M_.T+c
    if sd<0:Gm=Gm*[-1,1,1]
    grid(mt,Gm,closev=True,caps=True)
for sd in(1,-1):
    sb('SatinBlack',(0,0,0),(.048,.040,.060),sd,.3);sb('BlackPlastic',(-.0005,0,0),(.0495,.034,.002),sd)
    F_=.0215
    if sd>0:
        sb('GlossBlack',(-.008,F_,.019),(.022,.006,.013),1);sb('GlossBlack',(.004,F_,.001),(.020,.007,.010),1);sb('GlossBlack',(-.002,F_,-.017),(.018,.006,.012),1)
        for x_,z_ in((.013,.021),(.013,.014),(-.012,.002),(.014,-.016)):sb('Stitch',(x_,.0203,z_),(.005,.0010,.0016),1)
        sb('Reflector',(-.014,.0206,.002),(.005,.002,.005),1)
    else:
        sb('GlossBlack',(.008,F_,.019),(.016,.007,.014),-1);sb('GlossBlack',(-.012,F_,.016),(.013,.007,.021),-1);sb('GlossBlack',(.006,F_+.001,.001),(.012,.009,.008),-1);sb('GlossBlack',(.008,F_,-.014),(.019,.006,.011),-1);sb('SatinBlack',(.006,.012,-.034),(.030,.024,.013),-1,.3)
        for x_,z_ in((-.012,.016),(.008,-.014),(.006,-.001)):sb('Stitch',(x_,.0253,z_),(.006,.0010,.0016),-1)
# tabung minyak rem, tuas, kabel
box('SatinBlack',(.196,.270,1.062),(.056,.050,.026),both=True,ch=.3);box('GlossBlack',(.196,.270,1.077),(.048,.042,.005),both=True)
for q in((.178,.270),(.214,.270)):rev('Metal',(q[0],q[1],1.0792),[(0,.0032),(.0012,.0030),(.0015,0)],axis=(0,0,1),n=12,both=True)
tube('DarkMetal',[(.212,.272,1.046),(.262,.264,1.038),(.335,.235,1.034),(.366,.219,1.034)],[.0065,.0078,.0072,.0070],both=True,k=12,sq=(1.25,.75));rev('DarkMetal',(.368,.218,1.034),[(-.008,0),(-.007,.007),(0,.0095),(.007,.007),(.008,0)],axis=GA,n=18,both=True)
tube('BlackPlastic',[(.222,.232,1.018),(.200,.245,.992),(.150,.262,.985),(.090,.30,.975)],.0034,k=8);tube('BlackPlastic',[(.215,.240,1.016),(.190,.252,.985),(.135,.270,.978),(.085,.30,.965)],.0030,k=8)
# tangkai spion bersarung karet dan spion bersayap
tube('BlackPlastic',[(.172,.248,1.070),(.172,.246,1.105),(.172,.244,1.140)],[.0150,.0128,.0112],n=10,both=True,k=20);rev('GlossBlack',(.172,.249,1.082),[(-.004,0),(-.004,.019),(.002,.019),(.003,.015)],axis=(0,-.05,1),n=28,both=True)
tube('DarkMetal',[(.172,.244,1.138),(.173,.243,1.160),(.190,.235,1.178),(.262,.222,1.232),(.290,.216,1.250)],.0056,both=True,k=14)
mo=[(.258,1.251),(.272,1.281),(.306,1.300),(.404,1.284),(.424,1.279),(.398,1.244),(.320,1.211),(.266,1.231)]
mg=[(.264,1.252),(.277,1.278),(.307,1.294),(.392,1.280),(.396,1.272),(.390,1.247),(.320,1.2175),(.271,1.234)]
for s_ in(1,-1):
    g=lambda u,v,s_=s_:-.192+.16*(s_*u-.34)-.1*(v-1.255)
    panel('BlackPlastic',[(s_*a,b) for a,b in mo],g,'y',sgn=-1,r=.003,depth=.004,cr=.004,h=.010);panel('Mirror',[(s_*a,b) for a,b in mg],lambda u,v,g=g:g(u,v)+.0012,'y',sgn=-1,r=.001,depth=.002,cr=.004,h=.02)
    panel('SatinBlack',[(s_*a,b) for a,b in mo],lambda u,v,g=g,s_=s_:-g(u,v)+.006+.026*np.clip(1-((s_*u-.335)/.085)**2-((v-1.256)/.055)**2,0,1),'y',sgn=1,r=.007,depth=.008,cr=.004,h=.008)
# ================= JOK =================
yt=[.016,.0,-.015,-.035,-.06,-.10,-.14,-.25,-.33,-.40,-.45,-.50,-.55,-.65,-.72,-.765]
zt=[.625,.655,.680,.708,.738,.765,.776,.780,.790,.815,.846,.880,.893,.901,.900,.893]
zb=[.612,.614,.616,.618,.619,.621,.625,.640,.668,.705,.735,.768,.795,.840,.866,.880]
hw=[.060,.078,.090,.103,.118,.135,.150,.182,.196,.196,.190,.180,.172,.150,.125,.09]
Y=np.linspace(.016,-.765,70);f=lambda a:PchipInterpolator(np.array(yt)[::-1],np.array(a)[::-1])(Y);ZT,ZB,HW=f(zt),f(zb),f(hw)
sec=[]
for s in np.linspace(-1,1,41):
    a=abs(s)
    if a<.62:u=a/.62;X=.80*u;Zn=1-.07*u**2.5
    elif a<.80:u=(a-.62)/.18*np.pi/2;X=.80+.17*math.sin(u);Zn=.93-.20*(1-math.cos(u))
    else:u=(a-.80)/.20;X=.97+.03*math.sin(u*np.pi)+.02*u;Zn=.73*(1-u)
    sec.append((math.copysign(X,s),Zn))
sec=np.array(sec);grid('Seat',np.stack([np.stack([sec[:,0]*w,np.full(len(sec),y),b+(t-b)*sec[:,1]],1) for y,t,b,w in zip(Y,ZT,ZB,HW)])[::-1],caps=True)
sm=lambda a,x:[(x*w*.985,y,b+(t-b)*a+.0008) for y,t,b,w in zip(Y[4:-3],ZT[4:-3],ZB[4:-3],HW[4:-3])]
tube('BlackPlastic',sm(.735,1.0),.0016,smooth=False,both=True,k=6)
for k_ in (33,36):
    y,t,b,w=Y[k_],ZT[k_],ZB[k_],HW[k_];tube('BlackPlastic',np.c_[sec[4:-4,0]*w,np.full(33,y),b+(t-b)*sec[4:-4,1]+.0005],.0014,smooth=False,k=6)
for s_ in(1,-1):
    L_=[(s_*.60*HW[k],Y[k],ZB[k]+(ZT[k]-ZB[k])*np.interp(.60*.62/.80,sec[20:,0],sec[20:,1]) if 0 else ZB[k]+(ZT[k]-ZB[k])*np.interp(.60,sec[20:,0],sec[20:,1])+.0006) for k in range(3,62)];tube('GlossBlack',L_,.0012,smooth=False,k=6)
    for k in range(0,57,1):tube('Stitch',[np.array(L_[k])+[s_*.004,0,-.0002],np.array(L_[k])*.45+np.array(L_[k+1])*.55+[s_*.004,0,-.0002]],.0008,n=2,k=5,smooth=False)
# ================= BEHEL, BUNTUT =================
rl=spl([(.176,-.565,.806),(.189,-.64,.833),(.191,-.725,.857),(.182,-.785,.880),(.146,-.832,.906),(.07,-.847,.913),(0,-.850,.914)],60);rl=np.vstack([rl,(rl*[-1,1,1])[-2::-1]])
tg=np.gradient(rl,axis=0);tg/=np.linalg.norm(tg,axis=1)[:,None];sd=np.cross(tg,[0,0,1]);sd/=np.linalg.norm(sd,axis=1)[:,None];up=np.cross(sd,tg);n=len(rl);a=np.linspace(0,1,n);wd=np.interp(np.abs(a-.5)*2,[0,.5,.85,1],[.036,.031,.022,.008]);tk=np.interp(np.abs(a-.5)*2,[0,.7,1],[.0165,.0135,.006])
q=np.linspace(0,2*np.pi,20,endpoint=False);e=.6;CX=np.sign(np.cos(q))*abs(np.cos(q))**e;CY=np.sign(np.sin(q))*abs(np.sin(q))**e
grid('SatinBlack',rl[:,None]+sd[:,None]*(wd[:,None]*CX)[...,None]+up[:,None]*(tk[:,None]*CY)[...,None],closev=True,caps=True)
for s in(1,-1):tube('SatinBlack',[(s*.10,-.79,.862),(s*.11,-.815,.89),(s*.115,-.83,.905)],.011,sq=(1,1.5))
panel('BlackPlastic',[(-.45,-.16),(-.45,.16),(-.58,.178),(-.71,.146),(-.79,.13),(-.825,.09),(-.835,0),(-.825,-.09),(-.79,-.13),(-.71,-.146),(-.58,-.178)],lambda u,v:np.interp(u,[-.84,-.78,-.71,-.58,-.5,-.45],[.852,.868,.856,.812,.772,.745])-.35*v*v,'z',r=.008,cr=.01,h=.015)
tf=tps(symc([(0,.868,.815),(0,.82,.850),(0,.77,.838),(.06,.86,.812),(.06,.82,.842),(.06,.77,.830),(.12,.85,.796),(.12,.815,.815),(.12,.775,.800),(.165,.84,.745),(.165,.81,.760),(.155,.775,.750)]),1e-5)
panel('BlackPlastic',sym([(0,.872),(.10,.868),(.15,.850),(.172,.828),(.165,.795),(.135,.768),(0,.758)]),tf,'y',sgn=-1,r=.006,cr=.006)
ut=tps(symc([(0,.758,.835),(0,.71,.79),(0,.66,.72),(.10,.765,.805),(.10,.71,.765),(.10,.66,.70),(.16,.775,.745),(.155,.70,.70)]),1e-5)
panel('BlackPlastic',sym([(0,.755),(.135,.765),(.166,.79),(.178,.76),(.165,.69),(.12,.655),(0,.65)]),ut,'y',sgn=-1,r=.005,cr=.006)
for s_ in(1,-1):
    Lo=[(.142,.841),(.046,.8365),(.027,.8135),(.082,.8145),(.092,.808),(.120,.8135)];o=[(s_*a,b) for a,b in Lo];PL=Polygon(o)
    panel('GlossBlack',list(PL.buffer(.0045,join_style=2).exterior.coords)[:-1],tf,'y',sgn=-1,r=.002,cr=.001,depth=.006,off=.0015,h=.007)
    panel('Headlamp',o,tf,'y',sgn=-1,r=.001,cr=.001,depth=.003,off=.0022,h=.007)
    for z0,x0,x1 in((.8345,.054,.130),(.8285,.050,.126),(.823,.046,.122),(.8165,.078,.112)):
        q0=np.linspace(x0,x1,16)*s_;zz=z0+.06*(abs(q0)-.09);tube('TailLight',np.c_[q0,-tf(q0,zz)-.0036,zz],.0021,smooth=False,k=8,up=(0,1,0))
    panel('Smoke',o,tf,'y',sgn=-1,r=.003,cr=.0015,depth=.004,off=.0075,h=.006)
    # sirip reflektor di bawah ekor
    vn=[(s_*a,b) for a,b in[(.070,.744),(.100,.747),(.116,.706),(.083,.701)]]
    panel('GlossBlack',list(Polygon(vn).buffer(.005,join_style=2).exterior.coords)[:-1],ut,'y',sgn=-1,r=.002,cr=.001,depth=.006,off=.002,h=.007);panel('Headlamp',vn,ut,'y',sgn=-1,r=.003,cr=.002,depth=.004,off=.0045,h=.006)
    # garis celah panel atas ekor
    q0=np.linspace(.060,.138,20)*s_;zz=np.interp(abs(q0),[.06,.10,.158],[.860,.854,.836]);tube('GlossBlack',np.c_[q0,-tf(q0,zz)-.0005,zz],.0014,smooth=False,k=6,up=(0,1,0))
logo('Emblem',(0,-.8515,.828),(0,-1,.12),.0175)
for s in(1,-1):
    y,z=.466,.818;h_=.004;w=lambda a,b:float(shield(np.array([a]),np.array([b]))[0]);nr=np.array([1,-(w(y+h_,z)-w(y-h_,z))/2/h_,-(w(y,z+h_)-w(y,z-h_))/2/h_]);logo('Emblem',(s*(w(y,z)+.0005),y,z),nr*[s,1,1],.0215)
# ================= SPAKBOR BELAKANG =================
hp=spl([(-.735,.705),(-.79,.665),(-.86,.575),(-.925,.475),(-.975,.395)],26);tt=np.linspace(0,1,26);w=np.interp(tt,[0,.25,.6,.85,1],[.115,.095,.070,.072,.052]);X=np.linspace(-1,1,17)
nrm=np.gradient(hp,axis=0);nrm/=np.linalg.norm(nrm,axis=1)[:,None]
G=np.array([[(x*wi,p[0]+m[1]*(.016*(1-abs(x)**3)-.045*max(abs(x)-.82,0)/.18),p[1]-m[0]*(.016*(1-abs(x)**3)-.045*max(abs(x)-.82,0)/.18)) for x in X] for p,m,wi in zip(hp,nrm,w)])
grid('BlackPlastic',G);grid('BlackPlastic',(G-[0,-.006,.004])[:,::-1],balik=True)
box('Reflector',(0,-.951,.462),(.086,.008,.026),rx(-.62));box('BlackPlastic',(0,-.945,.462),(.098,.010,.036),rx(-.62));box('BlackPlastic',(0,-.83,.645),(.11,.05,.035),rx(-.5));box('BlackPlastic',(0,-.875,.60),(.20,.006,.04),rx(-.55))
for s in(1,-1):
    rev('BlackPlastic',(s*.085,-.800,.668),[(-.03,.034),(.004,.034),(.008,.031),(.006,.0275)],axis=(s,-.30,0),n=40);rev('Amber',(s*.085,-.800,.668),[(.004,.028),(.010,.026),(.0145,.018),(.016,0)],axis=(s,-.30,0),n=36)
    tube('GlossBlack',[(s*.045,-.8795,.604),(s*.078,-.8785,.606)],.0058,n=3,k=10);rev('Metal',(s*.0615,-.880,.586),[(0,.0055),(.004,.005),(.005,0)],axis=(0,-1,.5),n=16)
    tube('BlackPlastic',[(s*.050,-.812,.650),(s*.046,-.875,.560),(s*.040,-.945,.445)],.0045)
box('BlackPlastic',(0,-.800,.668),(.165,.070,.070),rx(-.25),ch=.25);box('SatinBlack',(0,-.842,.676),(.062,.045,.040),rx(-.35),ch=.3);box('Smoke',(0,-.858,.655),(.040,.016,.012),rx(-.35),ch=.3)
# ================= SPAKBOR DEPAN =================
WF=np.array([0,.667,.242]);WR=np.array([0,-.673,.256])
A=np.linspace(math.radians(37),math.radians(122),40);rows=[]
for t,a in zip(np.linspace(0,1,40),A):
    W_=np.interp(t,[0,.12,.4,1],[.040,.060,.076,.078]);R_=np.interp(t,[0,.3,.7,1],[.262,.276,.290,.292]);sk=np.interp(t,[0,.25,.6,1],[.012,.045,.062,.06]);r_=[]
    for s in np.linspace(-1,1,25):
        b=abs(s);xx=W_*min(b/.72,1)*(1 if b<.72 else 1+.05*(b-.72)/.28);rr=R_+.010*(1-min(b/.72,1))-(.010*(min(b/.72,1))**4)-(0 if b<.72 else sk*(b-.72)/.28);r_.append((math.copysign(xx,s),WF[1]+rr*math.cos(a),WF[2]+rr*math.sin(a)))
    rows.append(r_)
G=np.array(rows);grid('Panel',G,tf=False);C=G.copy();d=C-WF;d[...,0]=0;l=np.linalg.norm(d,axis=2)[...,None];C=C-d/l*.004;C[...,0]*=.95;grid('BlackPlastic',C[:,::-1],tf=False,balik=True)
# ================= RODA =================
def wheel(g,c,R,W,rim,disc):
    hw_=W/2;n=96;P=[]
    for a in np.linspace(-1,1,29):P.append((hw_*math.sin(a*np.pi*.5)*(1+.0),R-(R-rim-.012)*(1-math.cos(a*np.pi*.5))**1.05*.62))
    sd_=[(hw_*.985,rim+.018),(hw_*.86,rim+.004),(hw_*.78,rim-.002)];prof=[(-a,b) for a,b in sd_[::-1]]+P+sd_
    rev('Tire',c,prof,n=n,grp=g,tf=False)
    rw=hw_*.80;lip=[(-rw,rim+.006),(-rw-.003,rim+.002),(-rw,rim-.004),(-rw+.006,rim-.010),(-rw*.55,rim-.016),(0,rim-.026),(rw*.55,rim-.016),(rw-.006,rim-.010),(rw,rim-.004),(rw+.003,rim+.002),(rw,rim+.006)]
    rev('Wheel',c,lip[::-1],n=n,grp=g,tf=False)
    rev('Wheel',c,[(-.042,0),(-.042,.022),(-.034,.032),(-.018,.036),(.018,.036),(.034,.032),(.042,.022),(.042,0)][::-1],n=40,grp=g,tf=False)
    for k in range(5):
        a0=k*2*np.pi/5+.3
        for s in(-1,1):
            q=[]
            for t in np.linspace(0,1,12):
                r_=.030+(rim-.014-.030)*t;a=a0+s*(.10+.24*t**1.15)*(1);q.append((c[0]+.010*math.sin(t*np.pi),c[1]+r_*math.cos(a),c[2]+r_*math.sin(a)))
            tube('Wheel',q,[.0125,.0095,.0085,.0115],smooth=False,sq=(.72,1.25),grp=g,tf=False,k=16)
    x=disc[0];ro=disc[1];rev('Metal',c,[(x,ro*.72),(x,ro),(x+.004,ro),(x+.004,ro*.72)],n=72,grp=g,tf=False,closed=True)
    for k in range(5):
        a=k*2*np.pi/5;tube('DarkMetal',[(x+.002,c[1]+.03*math.cos(a),c[2]+.03*math.sin(a)),(x+.002,c[1]+ro*.76*math.cos(a+.25),c[2]+ro*.76*math.sin(a+.25))],[.010,.007],n=6,grp=g,tf=False,k=8)
    for k in range(30):
        a=k*2*np.pi/30;rr=ro*(.80+.065*(k%3));p=(x-.0005,c[1]+rr*math.cos(a),c[2]+rr*math.sin(a));rev('BlackPlastic',p,[(0,0),(0,.0032),(.005,.0032),(.005,0)],n=8,grp=g,tf=False)
wheel('Wheel_Front',WF,.242,.110,.170,(.058,.115));wheel('Wheel_Rear',WR,.256,.130,.170,(.068,.115))
rev('Metal',WF,[(-.105,0),(-.105,.008),(-.098,.012),(-.09,.012),(.09,.012),(.098,.012),(.105,.008),(.105,0)],n=20,tf=False)
# garpu depan, kaliper
for s in(1,-1):
    tube('DarkMetal',[(s*.083,.667,.242),(s*.083,.620,.400)],.0205,n=4,k=20,tf=False);tube('Metal',[(s*.083,.620,.400),(s*.083,.555,.62)],.0145,n=4,k=18,tf=False)
box('DarkMetal',(.083,.585,.292),(.05,.05,.085),rx(.5),tf=False);rev('Metal',(.108,.585,.292),[(0,.016),(.006,.014),(.006,0)],n=20,tf=False)
tube('BlackPlastic',[(.09,.60,.33),(.10,.56,.43),(.09,.53,.55)],.0035,tf=False)
# ================= MESIN, CVT (KIRI) =================
cv=lambda k,pts:tps([(u,v,w) for u,v,w in pts])
panel('SatinBlack',[(-.375,.372),(-.41,.42),(-.47,.487),(-.55,.510),(-.62,.518),(-.72,.506),(-.80,.462),(-.858,.398),(-.85,.372),(-.80,.345),(-.70,.352),(-.60,.362),(-.50,.357)],tps([(-.40,.39,.150),(-.55,.49,.150),(-.62,.43,.198),(-.50,.42,.188),(-.72,.48,.155),(-.83,.39,.150),(-.72,.40,.192),(-.6,.365,.186),(-.64,.515,.135)]),sides=(-1,),r=.008,depth=.09,cr=.012)
tube('BlackPlastic',[(-.155,-.45,.478),(-.172,-.56,.500),(-.168,-.68,.500),(-.158,-.79,.455)],.008,sq=(1,1.6))
panel('BlackPlastic',[(-.255,.29),(-.28,.322),(-.42,.322),(-.43,.315),(-.57,.322),(-.64,.342),(-.72,.33),(-.762,.285),(-.765,.24),(-.73,.205),(-.66,.187),(-.55,.188),(-.42,.188),(-.28,.184),(-.25,.21)],tps([(-.27,.25,.165),(-.35,.25,.182),(-.5,.25,.182),(-.65,.26,.186),(-.75,.26,.165),(-.5,.19,.168),(-.5,.32,.168)]),sides=(-1,),r=.010,depth=.10,cr=.010)
rev('SatinBlack',(-.178,-.655,.262),[(0,.078),(-.010,.076),(-.016,.068),(-.017,.030),(-.020,.024),(-.020,0)][::-1],n=48);rev('SatinBlack',(-.174,-.345,.255),[(0,.060),(-.008,.058),(-.012,.050),(-.012,0)][::-1],n=48)
for q in((-.29,.30),(-.42,.305),(-.56,.305),(-.29,.20),(-.44,.20),(-.56,.20)):rev('Metal',(-.166,*q),[(-.014,0),(-.014,.005),(-.010,.007),(0,.007)],n=14)
tube('DarkMetal',[(-.19,-.42,.215),(-.205,-.44,.20),(-.215,-.46,.13)],.006)
slab('DarkMetal',[(-.24,.36),(-.50,.34),(-.66,.31),(-.66,.22),(-.45,.18),(-.22,.19)],.095)
# sisi kanan, koordinat dari foto samping kanan (W: dunia -> kerangka model)
W_=lambda L:[(y+PITCH*(z-.24),z+PITCH*(.667-y)) for y,z in L]
pt=lambda x,y,z:(x,*W_([(y,z)])[0])
cst=lambda c:(lambda u,v:np.full_like(u,c))
RO=W_([(-.432,.405),(-.405,.425),(-.335,.422),(-.285,.395),(-.262,.335),(-.208,.275),(-.212,.208),(-.250,.190),(-.300,.196),(-.415,.222),(-.418,.236),(-.392,.262),(-.398,.345)])
RI=W_([(-.380,.330),(-.268,.304),(-.222,.268),(-.226,.216),(-.256,.206),(-.366,.240)])
panel('BlackPlastic',RO,cst(.176),sides=(1,),r=.006,depth=.06,cr=.006,h=.009,holes_poly=[RI]);ip=Polygon(RI).buffer(.004,join_style=2);e_=list(ip.exterior.coords)[:-1];panel('SatinBlack',e_,cst(.181),sides=(1,),r=.002,depth=.01,cr=.002,h=.008,holes_poly=[list(Polygon(RI).buffer(-.003,join_style=2).exterior.coords)[:-1]])
panel('GlossBlack',RI,cst(.150),sides=(1,),r=.001,depth=.004,cr=.001,h=.014)
for q in(0,1,2):   # kisi lengkung berbentuk V
    y_=-.345+.044*q;L_=[pt(.166,y_+.012,.322-.010*q),pt(.172,y_-.012,.296-.008*q),pt(.172,y_-.006,.262-.004*q),pt(.166,y_+.032,.222)];tube('SatinBlack',L_,[.010,.0125,.0125,.010],n=20,k=14,sq=(1.3,.7))
for q in((-.412,.392),(-.398,.243),(-.305,.405),(-.226,.222)):rev('Metal',pt(.176,*q),[(0,.0065),(.004,.006),(.005,.003),(.003,0)],n=16)
panel('SatinBlack',W_([(-.42,.214),(-.25,.186),(-.235,.176),(-.30,.168),(-.40,.190)]),cst(.172),sides=(1,),r=.004,depth=.05,cr=.003)
# lengan ayun, kaliper, baut
tube('DarkMetal',[pt(.125,-.34,.265),pt(.135,-.48,.262),pt(.138,-.60,.252),pt(.136,-.675,.250)],[.030,.026,.026,.030],n=14,k=18,sq=(.6,1.1))
rev('Metal',pt(.150,-.673,.250),[(0,.022),(.006,.022),(.008,.016),(.018,.0155),(.020,.012),(.026,.011),(.026,0)],n=6);rev('DarkMetal',pt(.140,-.673,.250),[(0,.036),(.008,.035),(.012,.028),(.012,0)],n=32)
box('DarkMetal',pt(.098,-.745,.300),(.046,.062,.085),rx(-.7),ch=.3);box('BlackPlastic',pt(.122,-.745,.300),(.010,.046,.066),rx(-.7),ch=.3)
for q in((-.735,.283),(-.768,.318),(-.612,.221),(-.452,.346),(-.425,.275)):rev('Metal',pt(.132,*q),[(0,.011),(.006,.011),(.0065,.0075),(.013,.0075),(.014,.005),(.014,0)],n=18)
tube('BlackPlastic',[pt(.120,-.76,.33),pt(.125,-.66,.345),pt(.120,-.52,.33),pt(.11,-.42,.30)],.004)
# sok belakang ganda dengan tabung emas
for s in(1,-1):
    a=np.array([s*.125,-.640,.300]);b=np.array([s*.135,-.625,.655]);d=b-a;tube('BlackPlastic',[a,a+d*.45],.016,n=3,k=16);tube('Metal',[a+d*.4,b],.007,n=3,k=12)
    t=np.linspace(0,1,210);ph=t*2*np.pi*8.5;P=a+d*(.20+.66*t)[:,None]+np.c_[.029*np.cos(ph),.029*np.sin(ph),0*ph];tube('SatinBlack',P,.0048,smooth=False,k=8,up=(0,0,1))
    for q in(.18,.88):rev('SatinBlack',a+d*q,[(-.006,0),(-.006,.034),(.006,.034),(.006,0)],axis=d,n=24)
    c0=np.array([s*.142,-.700,.515]);c1=np.array([s*.146,-.690,.640]);dd=c1-c0;rev('Gold',c0,[(0,0),(0,.017),(.004,.021),(.018,.021),(.020,.0195),(.085,.0195),(.087,.021),(.100,.021)],axis=dd,n=28);rev('Metal',c0,[(.100,.0215),(.122,.0215),(.126,.018),(.126,0)],axis=dd,n=28);box('Metal',(s*.140,-.66,.655),(.03,.07,.018))
# ================= KNALPOT (KANAN) =================
tube('BlackPlastic',[pt(.06,-.02,.185),pt(.105,-.12,.165),pt(.130,-.24,.155)],.0155,n=14,k=18);tube('SatinBlack',[pt(.128,-.23,.155),pt(.134,-.25,.155),pt(.150,-.36,.158),pt(.155,-.385,.165)],[.016,.0215,.0215,.016],n=14,k=20);tube('BlackPlastic',[pt(.154,-.38,.163),pt(.172,-.43,.190),pt(.190,-.47,.245),pt(.198,-.505,.272)],[.0155,.0155,.019,.024],n=14,k=18)
MC=np.array([(-.440,.246,.010,.016),(-.462,.256,.021,.026),(-.50,.274,.036,.037),(-.56,.300,.053,.047),(-.64,.336,.066,.054),(-.74,.381,.072,.057),(-.84,.427,.071,.057),(-.900,.455,.066,.054),(-.930,.469,.060,.050),(-.938,.473,.052,.043)])
MS=np.r_[0,np.cumsum(np.hypot(np.diff(MC[:,0]),np.diff(MC[:,1])))];MI=[PchipInterpolator(MS,MC[:,i]) for i in range(4)];MX=.212
md=np.array([MC[-1,0]-MC[0,0],MC[-1,1]-MC[0,1]]);md/=np.linalg.norm(md);mn=np.array([-md[1],md[0]]);mn=mn if mn[1]>0 else -mn
def msec(t,g=0,n=44):   # penampang segi delapan membulat
    c=np.array([MI[0](t),MI[1](t)]);h_,w_=MI[2](t)+g,MI[3](t)+g;o=[]
    for a in np.linspace(0,2*np.pi,n,endpoint=False):
        ca_,sa=math.cos(a),math.sin(a);r_=(abs(ca_)**3.2+abs(sa)**3.2+.55*abs(ca_*sa)**1.6)**(-1/3.2);p=c+mn*h_*r_*sa;o.append(pt(MX+.02*min(1,t/.25)*0+w_*r_*ca_,*p))
    return o
def mside(u,v):
    u=np.asarray(u,float);v=np.asarray(v,float);P_=np.c_[u,v];wy=u-PITCH*(v-.24);wz=v-PITCH*(.667-u);t=np.clip((wy-MC[0,0])*md[0]+(wz-MC[0,1])*md[1],0,MS[-1]);q=((wy-MI[0](t))*mn[0]+(wz-MI[1](t))*mn[1])/MI[2](t)
    return MX+MI[3](t)*(1-np.clip(abs(q),0,.999)**3.2)**(1/3.2)
grid('Exhaust',np.array([msec(t) for t in np.linspace(0,MS[-1],46)]),closev=True,caps=True)
# pelindung panas, garis lis, dan tutup ujung dengan lubang
panel('SatinBlack',W_([(-.752,.452),(-.700,.432),(-.620,.390),(-.550,.347),(-.492,.300),(-.462,.264),(-.505,.262),(-.580,.263),(-.630,.281),(-.668,.318),(-.700,.372)]),mside,sides=(1,),r=.006,depth=.016,cr=.004,off=.0055,h=.008)
tube('SatinBlack',[(float(mside([a],[b])[0])+.0005,a,b) for a,b in W_([(-.478,.250),(-.56,.246),(-.64,.268),(-.72,.304),(-.80,.341)])],.0026,n=30,k=8)
rev('Metal',(float(mside(*[np.array([q]) for q in W_([(-.566,.287)])[0]])[0])+.004,*W_([(-.566,.287)])[0]),[(0,.0075),(.004,.0070),(.005,.004),(.0035,0)],n=18)
grid('SatinBlack',np.array([msec(t,g) for t,g in((MS[-1]-.100,.000),(MS[-1]-.098,.0035),(MS[-1]-.050,.0038),(MS[-1]-.016,.0030),(MS[-1]-.004,-.001),(MS[-1],-.009))]),closev=True,caps=False)
e0=np.array(pt(MX,*(MC[-1,:2]+md*.0005)));ex=np.array([0,*(np.array(W_([tuple(MC[-1,:2]+md)])[0])-np.array(W_([tuple(MC[-1,:2])])[0]))]);ex/=np.linalg.norm(ex)
rev('Metal',e0,[(0,.027),(.008,.027),(.010,.0245),(.008,.022),(-.050,.021)],axis=ex,n=36);rev('GlossBlack',e0,[(-.045,.021),(-.045,0)],axis=ex,n=24)
HL=W_([(-.921,.484),(-.884,.484),(-.868,.452),(-.890,.444)]);panel('GlossBlack',HL,mside,sides=(1,),r=.002,depth=.004,cr=.004,off=.0052,h=.006);panel('SatinBlack',list(Polygon(HL).buffer(.005,join_style=2).exterior.coords)[:-1],mside,sides=(1,),r=.003,depth=.006,cr=.005,off=.0068,h=.006,holes_poly=[HL])
rev('Metal',(float(mside(*[np.array([q]) for q in W_([(-.832,.418)])[0]])[0]),*W_([(-.832,.418)])[0]),[(0,.0070),(.004,.0065),(.005,.004),(.0035,0)],n=18)
# ================= PIJAKAN, STANDAR =================
tube('Metal',[(.180,-.300,.428),(.196,-.335,.462),(.204,-.378,.503)],[.016,.014,.010],both=True,sq=(1,.8));box('Metal',(.172,-.312,.425),(.03,.035,.03),both=True)
tube('BlackPlastic',[(-.135,-.20,.19),(-.16,-.28,.155),(-.175,-.42,.135)],.0095);rev('BlackPlastic',(-.178,-.43,.133),[(-.012,0),(-.012,.018),(.006,.02),(.006,0)],axis=(1,0,0),n=18)
for s in(1,-1):tube('BlackPlastic',[(s*.09,-.30,.19),(s*.115,-.40,.165),(s*.13,-.50,.16)],.011)
tube('BlackPlastic',[(-.09,-.31,.19),(.09,-.31,.19)],.011,n=3)
# ================= EMBLEM NMAX =================
BP={'N':[((0,0),(.10,.95),(.18,1),(.62,0),(.70,.05),(.80,1))],'M':[((0,0),(.22,1),(.48,.35),(.86,1),(.80,0))],'A':[((0,0),(.62,1),(.86,0)),((.28,.33),(.80,.33))],'X':[((.02,1),(.34,.95),(.72,.05),(1.0,0)),((1.05,1),(.0,0))]}
def word(y0,z0,h_,ang,f,sides=(1,-1)):
    for s_ in sides:
        xo=0
        for ch,wd in zip('NMAX',(1.02,1.10,1.06,1.15)):
            g=unary_union([LineString([(a+xo+.22*b,b) for a,b in st]).buffer(.105,cap_style=2,join_style=2,mitre_limit=2.5) for st in BP[ch]]);g=g.intersection(Polygon([(-9,-.0),(9,-.0),(9,1),(-9,1)]))
            for q in (g.geoms if hasattr(g,'geoms') else [g]):
                def tr(c):
                    c=np.array(c)[:-1]*h_;c[:,0]-=2.25*h_;a,b=c[:,0]*math.cos(ang)-c[:,1]*math.sin(ang)*(1 if s_<0 else -1)*1,c[:,1]*math.cos(ang)+c[:,0]*math.sin(ang)*(1 if s_<0 else -1)
                    return [(y0+(-u if s_<0 else u),z0+v) for u,v in zip(a,b)]
                e=tr(q.exterior.coords);panel('EmblemDark',e,f,sides=(s_,),r=.0006,depth=.0025,cr=0,off=.0014,h=.005,holes_poly=[tr(r_.coords) for r_ in q.interiors])
            xo+=wd+.10
word(-.655,.755,.026,.40,rearp)
# ================= RAKIT =================
em={}
for g in('Wheel_Front','Wheel_Rear'):
    e=bpy.data.objects.new(g,None);e.location=(WF if g=='Wheel_Front' else WR);bpy.context.collection.objects.link(e);em[g]=e
import bmesh
for (g,mt),(V,F,_) in BUF.items():
    V=np.vstack(V)
    if g in em:V=V-np.array(em[g].location)
    me=bpy.data.meshes.new(g+'_'+mt);me.from_pydata(V.tolist(),[],F);me.validate();me.materials.append(MATS[mt])
    bm=bmesh.new();bm.from_mesh(me);bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=2e-5);bmesh.ops.dissolve_degenerate(bm,edges=bm.edges,dist=1e-5)
    for f_ in bm.faces:f_.smooth=True
    for e_ in bm.edges:
        if len(e_.link_faces)==2 and e_.calc_face_angle(0)>math.radians(38):e_.smooth=False
    bm.to_mesh(me);bm.free();o=bpy.data.objects.new(g+'_'+mt,me);bpy.context.collection.objects.link(o)
    if g in em:o.parent=em[g]
print('tris',sum(len(p.vertices)-2 for o in bpy.data.objects if o.type=='MESH' for p in o.data.polygons))
bpy.ops.export_scene.gltf(filepath=out,export_format='GLB',export_yup=True,export_texcoords=False)
