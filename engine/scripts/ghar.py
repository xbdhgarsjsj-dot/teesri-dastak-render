"""extra props for this episode: bed, almirah, garlanded photo, clock, ghost hand/eyes, glasses"""
import bpy,math,os
from mathutils import Vector
from sets import box,light
from human import mesh
from mats import *
from cast import headbone
def B(name,boxes,mat):
    V=[];F=[]
    for c,s in boxes:box(V,F,c,s)
    return mesh(name,V,F,mat,False)
def tube(pts,rad,mat,name='t'):
    cu=bpy.data.curves.new(name,'CURVE');cu.dimensions='3D';cu.bevel_depth=1;cu.use_fill_caps=True
    p=cu.splines.new('POLY');p.points.add(len(pts)-1)
    for i,(q,r) in enumerate(zip(pts,rad)):p.points[i].co=(*q,1);p.points[i].radius=r
    o=bpy.data.objects.new(name,cu);bpy.context.scene.collection.objects.link(o);cu.materials.append(mat);return o
def eyes(x,y,z,gap=.085,on=0):
    for s in(-1,1):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=.016,location=(x+s*gap/2,y,z));o=bpy.context.object;o.scale=(1,.4,.62);o.data.materials.append(glow('geye',(.85,.93,1.),14.))
        if on:o.hide_render=True;o.keyframe_insert('hide_render',frame=0);o.hide_render=False;o.keyframe_insert('hide_render',frame=on)
def hand(x,y,z,d=1):
    """long thin fingers curling round an edge at x; d=+1 reaches to +x"""
    sk=flat('gskin',(.22,.24,.23),.6,noise=30)
    for i,L in enumerate((.17,.22,.23,.19)):
        zz=z-i*.062
        tube([(x-d*.04,y+.02,zz),(x+d*L*.35,y-.045,zz+.008),(x+d*L*.75,y-.052,zz-.004),(x+d*L,y-.02,zz-.045)],[.0125,.0105,.008,.0015],sk)
def pallu(x,y,z0=.1,z1=1.35):
    n,m=14,30;V=[];F=[]
    for j in range(m+1):
        t=j/m;z=z0+(z1-z0)*t
        for i in range(n+1):
            u=i/n;V.append((x-.10+u*(.20-.06*t),y-.03*math.sin(u*14+t*3)*(1-t*.5),z))
    for j in range(m):
        for i in range(n):a=j*(n+1)+i;F.append([a,a+1,a+n+2,a+n+1])
    mesh('pallu',V,F,flat('gsari',(.42,.44,.46),.9))
def add(ep,s,H,F,root):
    wood=flat('awood',(.075,.038,.02),.6,noise=6,bscale=30);brass=flat('abr',(.5,.33,.1),.3,metal=1.);black=flat('void',(0,0,0),1.,fog=False)
    # bed on the low cot
    B('matt',[((-1.5,2.93,.42),(1.86,.86,.10))],flat('matt',(.10,.03,.03),.9,noise=12))
    B('pillow',[((-2.15,2.95,.53),(.42,.6,.12))],flat('pil',(.42,.40,.36),.9))
    B('quilt',[((-1.2,2.9,.485),(1.15,.9,.05))],flat('qui',(.03,.07,.10),.9,noise=9))
    # almirah
    ax,ay=-2.4,2.2;B('almi',[((ax,ay,1.07),(.98,.5,2.14))],wood);B('almtop',[((ax,ay,2.18),(1.08,.58,.08)),((ax,ay-.27,1.05),(.012,.02,1.9))],flat('awood2',(.03,.016,.01),.7))
    B('alpan',[((ax+q*.24,ay-.262,z),(.36,.02,.72)) for q in(-1,1) for z in(.55,1.5)],flat('awood3',(.095,.048,.024),.65,noise=9))
    B('alknob',[((ax+q*.06,ay-.29,1.1),(.035,.035,.12)) for q in(-1,1)],brass)
    a=s.get('almirah')
    if a:
        B('aslit',[((ax+.02,ay-.285,1.07),(.22,.02,1.9))],black)
        eyes(ax+.02,ay-.31,1.48,on=int(a.get('eyes',0)*24));hand(ax-.09,ay-.31,1.18,1) if a.get('hand') else None
    # garlanded photo
    p=os.path.join(root,'dadi_photo.png')
    if os.path.exists(p):
        x,y,z,w,h=.18,3.085,1.72,.46,.60
        m=M('photo');u=m.n('TexCoord').outputs['UV'];c=m.n('TexImage',{0:u},image=bpy.data.images.load(p)).outputs[0]
        q=mesh('photo',[(x-w/2,y,z-h/2),(x+w/2,y,z-h/2),(x+w/2,y,z+h/2),(x-w/2,y,z+h/2)],[[0,1,2,3]],m.out(m.bsdf(Base_Color=c,Roughness=.6,Emission_Color=c,Emission_Strength=.10)),False)
        l=q.data.uv_layers.new();l.data.foreach_set('uv',[0,0,1,0,1,1,0,1])
        B('pframe',[((x+q_*(w/2+.02),y-.01,z),(.045,.04,h+.085)) for q_ in(-1,1)]+[((x,y-.01,z+q_*(h/2+.02)),(w+.04,.04,.045)) for q_ in(-1,1)],brass)
        mari=flat('mari2',(.75,.22,.01),.8)
        for i in range(29):
            t=i/28;bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=.032,location=(x-w/2-.02+(w+.04)*t,y-.05,z+h/2+.03-.11*math.sin(math.pi*t)));bpy.context.object.data.materials.append(mari)
    # wall clock showing two o'clock
    cx,cz=2.25,2.05
    ring=[(cx+.2*math.cos(i*math.pi/16),3.07,cz+.2*math.sin(i*math.pi/16)) for i in range(33)]
    mesh('face',[(q[0],3.085,q[2]) for q in ring[:32]],[list(range(32))],flat('cface',(.5,.47,.38),.8),False)
    tube(ring,[.018]*33,brass);ink=flat('ink',(.005,.004,.004),.8)
    tube([(cx,3.06,cz),(cx,3.06,cz+.16)],[.008]*2,ink);tube([(cx,3.06,cz),(cx+.095,3.06,cz+.055)],[.011]*2,ink)
    g=s.get('gap')
    if g:
        gx=.86;B('gapv',[((gx,3.0,1.03),(.24,.012,1.96))],black)
        if g.get('eyes'):eyes(gx+.01,2.98,1.52,on=int(g.get('at',0)*24))
        if g.get('hand'):hand(gx-.12,2.97,1.30,1)
        if g.get('pallu'):pallu(gx+.02,2.96)
    if s.get('warm'):light((.9,.4,2.0),90,(1.,.72,.28),r=.5)
    for i,h in H.items():
        if ep['cast'][i].get('glasses'):
            W=h.rig.matrix_world
            E0,E1=Vector(h.E[0]),Vector(h.E[1]);gold=flat('spec',(.35,.24,.08),.3,metal=1.);f=Vector((0,-.038,0))
            for E in(E0,E1):
                o=tube([tuple(W@(E+f+Vector((.021*math.cos(k*math.pi/12),0,.018*math.sin(k*math.pi/12))))) for k in range(25)],[.0024]*25,gold);headbone(h.rig,o,'head')
            d=1 if E1.x>E0.x else -1;W=h.rig.matrix_world
            o=tube([tuple(W@(E0+f+Vector((.021*d,0,.004)))),tuple(W@(E1+f-Vector((.021*d,0,-.004))))],[.0015]*2,gold);headbone(h.rig,o,'head')
