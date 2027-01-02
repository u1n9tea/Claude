import bpy,bmesh,sys,math
from mathutils import Vector
src,out=sys.argv[1:3]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
D=bpy.data
def mat(n,c,m,r,coat=0,em=None,es=0,alpha=1):
    k=D.materials.new(n);k.use_nodes=True;p=k.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value=(*c,1);p.inputs['Metallic'].default_value=m;p.inputs['Roughness'].default_value=r
    p.inputs['Coat Weight'].default_value=coat;p.inputs['Coat Roughness'].default_value=.05
    if em:p.inputs['Emission Color'].default_value=(*em,1);p.inputs['Emission Strength'].default_value=es
    if alpha<1:p.inputs['Alpha'].default_value=alpha
    return k
P=mat('Paint',(.35,.012,.016),.35,.32,1);SE=mat('Seat',(.018,.018,.02),0,.72);BK=mat('BlackPlastic',(.022,.023,.026),0,.5)
GL=mat('GlossBlack',(.008,.008,.01),.1,.12,.6);SI=mat('Panel',(.055,.058,.064),.55,.36);RB=mat('Tire',(.02,.02,.021),0,.82)
WH=mat('Wheel',(.03,.031,.034),.6,.34);ST=mat('Metal',(.5,.52,.55),1,.28);DK=mat('DarkMetal',(.07,.072,.078),.85,.4)
EX=mat('Exhaust',(.045,.046,.05),.7,.42);VI=mat('Visor',(.01,.011,.014),0,.05,1,alpha=.55)
DR=mat('DRL',(1,1,1),0,.2,0,(.85,.93,1),6);HL=mat('Headlamp',(1,1,1),0,.1,0,(.9,.96,1),12)
TL=mat('TailLight',(.5,.01,.01),0,.15,0,(1,.03,.02),6);AM=mat('Amber',(.9,.3,.01),0,.15);TF=mat('Dash',(.02,.1,.2),0,.1,0,(.25,.6,1),1.5)
EM=mat('Emblem',(.75,.77,.8),1,.18);MR=mat('Mirror',(.8,.82,.85),1,.03);RR=mat('Reflector',(.6,.01,.01),0,.15)
M={'Amber_Reflector':AM,'Angel_Blue':DR,'BiLED_Core':HL,'Brake_Disc':ST,'Carbon':P,'Chrome':ST,'CNC_Billet':DK,'Dark_Visor':VI,'DRL_White':DR,'Gloss_Black':GL,'Gold_Anodized':DK,'Gunmetal':DK,'Matte_Charcoal':BK,'Metallic_Blue':BK,'Rainbow_Titanium':EX,'Red_CNC':DK,'Red_Reflector':RR,'Red_Taillight':TL,'Satin_Silver':GL,'TFT_Screen':TF,'Tire_Rubber':RB}
kill=['Cone.033','Cone.034','Cone.035','Cube.079','Cube.080','Cylinder.011','Cylinder.012','Cone','Cone.001','Cylinder','Cylinder.001','Cylinder.002','Cylinder.003']
for n in kill:
    if n in D.objects:D.objects.remove(D.objects[n])
for o in list(D.objects):
    if o.type!='MESH':continue
    for i,m in enumerate(o.data.materials):
        k=m.name.replace('NMAX_','')
        if k in M:o.data.materials[i]=M[k]
    if o.parent and o.data.materials[0]==GL:o.data.materials[0]=WH
    if o.name in('Plane.002','Plane.003'):o.data.materials[0]=MR
    if o.name.startswith('NMAX_Eye_Trim'):o.data.materials[0]=ST
b=D.objects['NMAX_Body_Shell'];me=b.data
bm=bmesh.new();bm.from_mesh(me);bm.transform(b.matrix_world);b.matrix_world.identity()
bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-5)
# buang serpihan lepas
seen=set();junk=[]
for f in bm.faces:
    if f in seen:continue
    st=[f];seen.add(f);isl=[]
    while st:
        g=st.pop();isl.append(g)
        for e in g.edges:
            for h in e.link_faces:
                if h not in seen:seen.add(h);st.append(h)
    if len(isl)<400:junk+=isl
bmesh.ops.delete(bm,geom=junk,context='FACES')
bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.calc_center_median().y<-.125 and f.calc_center_median().z<.56],context='FACES')
def cut(a,c,ax=('y','z'),lim=None):
    a,c=Vector(a),Vector(c);d=c-a;n=Vector((d.y,-d.x))
    I={'x':0,'y':1,'z':2};co=Vector((0,0,0));no=Vector((0,0,0))
    co[I[ax[0]]]=a.x;co[I[ax[1]]]=a.y;no[I[ax[0]]]=n.x;no[I[ax[1]]]=n.y
    lo0,hi0=min(a.x,c.x)-.02,max(a.x,c.x)+.02;lo1,hi1=min(a.y,c.y)-.02,max(a.y,c.y)+.02
    fs=[f for f in bm.faces if (lim is None or lim(f)) and any(lo0<=v.co[I[ax[0]]]<=hi0 and lo1<=v.co[I[ax[1]]]<=hi1 for v in f.verts)]
    g=set(fs)
    for f in fs:g.update(f.edges);g.update(f.verts)
    bmesh.ops.bisect_plane(bm,geom=list(g),plane_co=co,plane_no=no,dist=1e-5)
def poly(pts,ax=('y','z'),lim=None,close=False):
    for a,c in zip(pts,pts[1:]+([pts[0]] if close else [])):cut(a,c,ax,lim)
def interp(pts,x):
    pts=sorted(pts)
    if x<=pts[0][0]:return pts[0][1]
    for (a,b0),(c,d) in zip(pts,pts[1:]):
        if x<=c:return b0+(d-b0)*(x-a)/(c-a)
    return pts[-1][1]
ear=[(.36,.944),(.5,.953),(.66,.953)]
poly(ear);bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.calc_center_median().y>.34 and f.calc_center_median().z>interp(ear,f.calc_center_median().y)],context='FACES')
seat=[(-.86,.975),(-.72,.945),(-.6,.887),(-.4,.812),(-.25,.745),(-.1,.692),(.05,.676),(.17,.664)]
rear=[(-.36,.645),(-.2,.665),(-.06,.6845)]           # ujung depan panel belakang
crease=[(.385,.96),(.43,.84),(.5,.685),(.558,.55)]
low=[(.558,.55),(.5,.49),(.4,.385),(.325,.303)]
belt=[(-.14,.385),(-.06,.358),(.1,.328),(.325,.303)]
top=[(-.14,.47),(-.04,.452),(.1,.497),(.3,.47),(.4,.398)]
for p in(seat,rear,crease,low,belt,top,[(.325,.303),(.29,.17)],[(-.70,.6),(-.70,.80)],[(-.70,.80),(-.9,.80)]):poly(p)
mask=[(0,.69),(.1,.705),(.19,.765),(.215,.9),(.12,.875),(0,.845)]
fl=lambda f:f.calc_center_median().y>.55
poly(mask,('x','z'),fl);poly([(-x,z) for x,z in mask],('x','z'),fl)
me.materials.clear()
for m in(P,SE,BK,GL,SI):me.materials.append(m)
bm.normal_update()
def inpoly(x,z,p):
    c=False
    for (a,b0),(e,d) in zip(p,p[1:]+p[:1]):
        if (b0>z)!=(d>z) and x<(e-a)*(z-b0)/(d-b0)+a:c=not c
    return c
cr=[(z,y) for y,z in crease+low[1:]]
full=mask
for f in bm.faces:
    c=f.calc_center_median();y,z,x=c.y,c.z,abs(c.x);n=f.normal;nx=n.x*(1 if c.x>0 else -1)
    if y<.17 and z>interp(seat,y):k=1
    elif y<-.06 and z>(interp(rear,y) if y>-.36 else .5):k=0 if (x>.1 and nx>-.2) and not (z<.8 and y<-.7) else 2
    elif z>.303 and y>interp(cr,z):
        k=0 if (nx>.05 or n.y>.25) and not(y<.55 and z<.3) else 2
        if y>.55 and inpoly(x,z,full):k=3
        elif z<.665 and x<.2 and nx<.35:k=2
    elif z<=.303 and y>.325-(.303-z)*.263 and nx>.05:k=0
    elif -.14<y<.45 and interp(belt,y)<z<interp(top,y) and nx>.2:k=4
    else:k=2
    f.material_index=k;f.smooth=True
bm.to_mesh(me);bm.free()
# emblem diproyeksikan ke bodi
def emb(t,y,z,size,side,tilt,shear=.25):
    cu=D.curves.new(t,'FONT');cu.body=t;cu.size=size;cu.extrude=.0004;cu.align_x='CENTER';cu.align_y='CENTER';cu.shear=shear;cu.space_character=1.12;cu.offset=size*.012
    o=D.objects.new('Emb',cu);bpy.context.collection.objects.link(o)
    o.rotation_euler=(math.pi/2,tilt*side*-1 if 0 else 0,math.pi/2*side);o.location=(.42*side,y,z)
    bpy.context.view_layer.update();
    from mathutils import Matrix
    o.matrix_world=Matrix.Translation(o.location)@Matrix.Rotation(-tilt,4,'X')@o.rotation_euler.to_matrix().to_4x4()
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get();m2=D.meshes.new_from_object(o.evaluated_get(dg));m2.transform(o.matrix_world);D.objects.remove(o)
    q=D.objects.new('Emblem_'+t,m2);bpy.context.collection.objects.link(q);m2.materials.clear();m2.materials.append(EM)
    bb=bmesh.new();bb.from_mesh(m2);bmesh.ops.triangulate(bb,faces=bb.faces);bmesh.ops.subdivide_edges(bb,edges=[e for e in bb.edges if e.calc_length()>.008],cuts=2)
    from mathutils.bvhtree import BVHTree
    bv=BVHTree.FromObject(b,dg)
    for v in bb.verts:
        h=bv.ray_cast(Vector((.6*side,v.co.y,v.co.z)),Vector((-side,0,0)))
        ex=(v.co.x-.42*side)
        v.co.x=(h[0].x if h[0] else .2*side)+side*.0016+ex
    bb.to_mesh(m2);bb.free()
bpy.context.view_layer.update()
for s in(1,-1):
    emb('NMAX',-.5,.79,.052,s,.2);emb('NEO',.03,.415,.034,s,-.1);emb('YAMAHA',.52,.80,.034,s,0,0)
# gabung per grup
def join(obs,n):
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs:
        if o.data.users>1:o.data=o.data.copy()
        o.select_set(True)
    bpy.context.view_layer.objects.active=obs[0];bpy.ops.object.join();obs[0].name=n;return obs[0]
for w in('Wheel_Front','Wheel_Rear'):join([o for o in D.objects if o.type=='MESH' and o.parent and o.parent.name==w],w+'_Mesh')
B=join([o for o in D.objects if o.type=='MESH' and not o.parent],'NMAX_Neo_Body')
bpy.ops.object.material_slot_remove_unused()
for w in('Wheel_Front','Wheel_Rear'):print(w,D.objects[w].matrix_world.translation)
bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.gltf(filepath=out,export_format='GLB',use_selection=True,export_yup=True,export_texcoords=False)
