import bpy,math,os,numpy as np,random
from human import mesh,mod
from mats import *
from mathutils import Vector
R=random.Random(7)
def light(l,e,c,r=.15,t='POINT',tgt=None,size=1.):
    d=bpy.data.lights.new('L',t);d.energy=e;d.color=c
    if t=='AREA':d.size=size
    else:d.shadow_soft_size=r
    o=bpy.data.objects.new('L',d);bpy.context.scene.collection.objects.link(o);o.location=l
    if tgt is not None:o.rotation_euler=(Vector(tgt)-Vector(l)).to_track_quat('-Z','Y').to_euler()
    return o
def box(V,F,c,s,rz=0,o=(0,0,0)):
    b=len(V);ca,sa=math.cos(rz),math.sin(rz)
    for z in(-1,1):
        for y in(-1,1):
            for x in(-1,1):
                p=(c[0]+x*s[0]/2,c[1]+y*s[1]/2,c[2]+z*s[2]/2);V.append((o[0]+p[0]*ca-p[1]*sa,o[1]+p[0]*sa+p[1]*ca,o[2]+p[2]))
    for f in((0,2,3,1),(4,5,7,6),(0,1,5,4),(2,6,7,3),(0,4,6,2),(1,3,7,5)):F.append([b+i for i in f])
def mud():
    s=M('mud');o=s.n('TexCoord').outputs['Object'];n=s.noise(.9,6,o,.6);w=s.ramp(n,[(.36,(0,0,0)),(.44,(1,1,1))])
    c=s.mix(s.noise(5,6,o,.7),(.040,.026,.018),(.13,.085,.055));c=s.mix(w,(.012,.009,.008),c)
    r=s.math('ADD',.16,s.math('MULTIPLY',w,.62));h=s.math('MULTIPLY',s.math('ADD',s.noise(7,6,o,.7),s.math('MULTIPLY',s.noise(38,4,o),.4)),w)
    return s.out(s.bsdf(Base_Color=c,Roughness=r,Normal=s.bump(h,.7,.05)))
def wall():
    s=M('wall');o=s.n('TexCoord').outputs['Object'];n=s.noise(1.6,6,o,.65)
    c=s.mix(s.ramp(n,[(.4,(0,0,0)),(.62,(1,1,1))]),(.055,.030,.018),(.17,.10,.058));sp=s.n('SeparateXYZ',{0:o}).outputs[2]
    c=s.mix(s.ramp(sp,[(.0,(1,1,1)),(.75,(0,0,0))]),c,(.03,.018,.012))
    return s.out(s.bsdf(Base_Color=c,Roughness=.92,Normal=s.bump(s.math('ADD',s.noise(9,6,o,.7),s.noise(2.2,3,o)),.8,.05)))
def tiles():
    s=M('tiles');o=s.n('TexCoord').outputs['UV'];w=s.n('TexBrick',{'Vector':o,'Scale':1.,'Mortar Size':.03,'Color1':(.14,.05,.025,1),'Color2':(.07,.03,.018,1),'Mortar':(.008,.005,.004,1)})
    return s.out(s.bsdf(Base_Color=w.outputs[0],Roughness=.85,Normal=s.bump(s.math('SUBTRACT',1.,w.outputs[1]),.8,.03)))
def village(front=True):
    sc=bpy.context.scene
    ground(mud())
    W,T=wall(),tiles();wood=flat('wood',(.05,.028,.016),.8,noise=6,bscale=30);glowm=glow('win',(1.,.27,.055),5.);dark=flat('dark',(.006,.005,.005),.9)
    BV=[];BF=[];GV=[];GF=[];DV=[];DF=[];WV=[];WF=[]
    def house(x,y,rz,w,d,h):
        o=(x,y,0);box(WV,WF,(0,0,h/2),(w,d,h),rz,o)
        ca,sa=math.cos(rz),math.sin(rz);Q=lambda p:(x+p[0]*ca-p[1]*sa,y+p[0]*sa+p[1]*ca,p[2])
        ov=.45;hh=h+w*.0+1.0;P=[(-w/2-ov,-d/2-ov,h-.12),(w/2+ov,-d/2-ov,h-.12),(w/2+ov,0,hh),(-w/2-ov,0,hh),(-w/2-ov,d/2+ov,h-.12),(w/2+ov,d/2+ov,h-.12)]
        m=mesh('roof',[Q(p) for p in P],[[0,1,2,3],[3,2,5,4]],T,smooth=False);u=m.data.uv_layers.new();u.data.foreach_set('uv',[0,0,w*2,0,w*2,d*1.6,0,d*1.6]*2);mod(m,'SOLIDIFY',thickness=.1)
        f=-d/2;dx=R.uniform(-.25,.25)*w
        box(DV,DF,(dx,f-.01,1.0),(1.0,.06,2.0),rz,o);box(BV,BF,(dx,f-.03,2.06),(1.3,.14,.13),rz,o)
        for s in(-1,1):box(BV,BF,(dx+s*.56,f-.03,1.),(.12,.14,2.),rz,o);box(BV,BF,(s*(w/2+.1),f-.5,h/2),(.12,.12,h),rz,o)
        wx=dx+(1.35 if dx<0 else -1.35);box(GV,GF,(wx,f-.02,1.55),(.75,.05,.8),rz,o)
        for k in range(4):box(BV,BF,(wx-.27+k*.18,f-.06,1.55),(.035,.03,.8),rz,o)
        for s in(-1,1):box(BV,BF,(wx,f-.06,1.55+s*.43),(.9,.08,.08),rz,o)
        # side window (visible from the lane)
        for s in(-1,1):box(GV,GF,(s*(w/2+.015),R.uniform(-.2,.2)*d,1.55),(.04,.7,.75),rz,o)
    # a lane running along +y, houses both sides, courtyard around origin; back house closes it
    for k,(x,y,rz,w,d,h) in enumerate([(-6.6,2.5,1.57,4.6,3.6,2.7),(6.7,3.0,-1.57,4.8,3.6,2.6),(-6.9,8.4,1.6,4.8,3.6,2.9),(7.0,9.0,-1.55,5,3.6,2.8),(-3.4,13.6,0.12,5.2,3.6,2.7),(3.6,14.2,-.1,5.4,3.6,2.9),(-6.8,-4.,1.5,4.8,3.6,2.7),(6.9,-3.6,-1.62,4.8,3.6,2.8),(-7.2,-10.,1.55,5,3.6,2.6),(7.1,-10.4,-1.5,5,3.6,2.8),(-3.2,-15.5,3.2,5.2,3.6,2.7),(3.9,-15.9,3.05,5.2,3.6,2.9)]):house(x,y,rz,w,d,h)
    mesh('walls',WV,WF,W,False);mesh('beams',BV,BF,wood,False);mesh('wins',GV,GF,glowm,False);mesh('doors',DV,DF,dark,False)
    # string lights
    LV=[];LF=[];wire=[];gar=[];ico=[(0,0,1),(.89,0,.45),(.28,.85,.45),(-.72,.53,.45),(-.72,-.53,.45),(.28,-.85,.45),(.72,.53,-.45),(-.28,.85,-.45),(-.89,0,-.45),(-.28,-.85,-.45),(.72,-.53,-.45),(0,0,-1)]
    icf=[(0,1,2),(0,2,3),(0,3,4),(0,4,5),(0,5,1),(1,6,2),(2,7,3),(3,8,4),(4,9,5),(5,10,1),(6,7,2),(7,8,3),(8,9,4),(9,10,5),(10,6,1),(11,7,6),(11,8,7),(11,9,8),(11,10,9),(11,6,10)]
    def ball(p,r,A,Bf):
        b=len(A);A.extend((p[0]+r*a,p[1]+r*c,p[2]+r*d) for a,c,d in ico);Bf.extend([b+i for i in f] for f in icf)
    GV2=[];GF2=[]
    for y0,y1,z in[(1.5,2.2,3.35),(4.4,5.2,3.5),(7.6,8.2,3.6),(10.8,11.4,3.7),(-3,-3.6,3.4),(-6.5,-7,3.5),(-10,-10.5,3.6)]:
        if not front and y0<0:continue
        pr=None
        for i in range(41):
            t=i/40;p=Vector((-4.9+9.8*t,y0+(y1-y0)*t,z-1.0*(1-(2*t-1)**2)*.75+.02*math.sin(i*3)))
            ball(p-Vector((0,0,.05)),.028,LV,LF)
            if i%3==0:
                for q in range(R.randint(3,6)):ball(p-Vector((0,0,.12+q*.052)),.03,GV2,GF2)
            if pr:wire.append((pr,p))
            pr=p
    mesh('bulbs',LV,LF,glow('bulb',(1.,.62,.28),16.));mesh('garland',GV2,GF2,flat('mari',(.75,.20,.01),.8))
    cu=bpy.data.curves.new('wire','CURVE');cu.dimensions='3D';cu.bevel_depth=.006
    for a,b in wire:
        s=cu.splines.new('POLY');s.points.add(1);s.points[0].co=(*a,1);s.points[1].co=(*b,1)
    o=bpy.data.objects.new('wire',cu);sc.collection.objects.link(o);cu.materials.append(dark)
    trees([(-10.5,12),(9.8,14),(0.4,19),(-11,-9),(11,-12),(1,-21),(-9.5,20)]);sky()
def sky(c=(.012,.019,.034)):
    w=bpy.data.worlds.new('w');bpy.context.scene.world=w;w.use_nodes=True;b=w.node_tree.nodes['Background'];b.inputs[0].default_value=(*c,1);b.inputs[1].default_value=1.
def trees(pts):
    tc=bpy.data.curves.new('trees','CURVE');tc.dimensions='3D';tc.bevel_depth=1.;tc.bevel_resolution=1
    def br(p,d,l,r,k):
        s=tc.splines.new('POLY');n=5;s.points.add(n-1);q=Vector(p)
        for i in range(n):
            s.points[i].co=(*q,1);s.points[i].radius=r*(1-.45*i/(n-1));d=(d+Vector((R.gauss(0,.16),R.gauss(0,.16),R.gauss(0,.08)))).normalized();q=q+d*l/(n-1) if i<n-1 else q
        if k:
            for _ in range(3 if k>2 else 2):br(q,(d+Vector((R.gauss(0,.65),R.gauss(0,.65),R.gauss(.12,.35)))).normalized(),l*.68,r*.55,k-1)
    for x,y in pts:br((x,y,0),Vector((0,0,1)),2.8,.2,5)
    o=bpy.data.objects.new('trees',tc);bpy.context.scene.collection.objects.link(o);tc.materials.append(flat('bark',(.012,.010,.010),.9))
def board(lines,at=(1.7,2.2),face=0,tmp='/tmp'):
    '''old painted sign; lines=[[text,'k'|'r'],...] dark or red paint'''
    from PIL import Image,ImageDraw,ImageFont
    im=Image.new('RGB',(1000,640),(186,122,34));d=ImageDraw.Draw(im);r=random.Random(3);n=len(lines);h=560/n
    for i,(t,c) in enumerate(lines):
        z=int(min(h*.72,230));f=ImageFont.truetype(A+'fonts/NotoSansDevanagari_700Bold.ttf',z)
        while d.textlength(t,font=f)>900:z-=4;f=ImageFont.truetype(A+'fonts/NotoSansDevanagari_700Bold.ttf',z)
        d.text((500,40+h*(i+.5)),t,font=f,fill=(150,14,10) if c=='r' else (24,18,14),anchor='mm')
    p=os.path.join(tmp,f'board{abs(hash(str(lines)))}.png');im.save(p)
    s=M('board');u=s.n('TexCoord').outputs['UV'];c=s.n('TexImage',{0:u},image=bpy.data.images.load(p)).outputs[0];o=s.n('TexCoord').outputs['Object']
    c=s.mix(s.ramp(s.noise(4,6,o,.7),[(.48,(0,0,0)),(.66,(1,1,1))]),c,(.05,.03,.02));m=s.out(s.bsdf(Base_Color=c,Roughness=.75,Normal=s.bump(s.noise(30,4,o),.4,.01)))
    W,H,z=1.5,.96,1.75;q=mesh('board',[(-W/2,0,z-H/2),(W/2,0,z-H/2),(W/2,0,z+H/2),(-W/2,0,z+H/2)],[[0,1,2,3]],m,False);l=q.data.uv_layers.new();l.data.foreach_set('uv',[0,0,1,0,1,1,0,1])
    V=[];F=[]
    for x in(-W/2,W/2):box(V,F,(x,.05,1.2),(.08,.08,2.4))
    for y in(-1,1):box(V,F,(0,.03,z+y*H/2),(W+.12,.08,.07))
    f=mesh('boardf',V,F,flat('bwood',(.03,.018,.012),.9,noise=9),False)
    for o in(q,f):o.location=(at[0],at[1],0);o.rotation_euler=(0,0,math.radians(face))
def ground(mat):
    n=90;V=[((i/n-.5)*60,(j/n-.5)*60,0) for j in range(n+1) for i in range(n+1)];mesh('ground',V,[[j*(n+1)+i,j*(n+1)+i+1,(j+1)*(n+1)+i+1,(j+1)*(n+1)+i] for j in range(n) for i in range(n)],mat)
def road():
    '''lonely foggy road at night, runs along y'''
    ground(mud());n=60;V=[];F=[]
    for j in range(n+1):
        y=-30+j;c=.8*math.sin(y*.09)
        for x in(-1.7,-.6,.6,1.7):V.append((c+x,y,.02+.02*(abs(x)<1)))
    for j in range(n):
        for i in range(3):F.append([j*4+i,j*4+i+1,j*4+5+i,j*4+4+i])
    mesh('road',V,F,flat('tar',(.030,.032,.036),.55,noise=8,bscale=60))
    trees([(-3.6,2.5),(3.9,5.2),(-4.4,8),(4.8,11),(-3.4,14),(3.4,17),(-6,-4),(5.5,-3),(-4.5,-9),(5,-11),(-7,19),(8,21)]);sky((.016,.026,.040))
    light((-6,10,8),900,(.32,.52,1.),t='AREA',tgt=(0,0,0),size=5.)
def room(door=None):
    '''mud room inside, one lantern; open towards -y'''
    ground(flat('floor',(.10,.062,.04),.9,noise=3,bscale=20));V=[];F=[];W=wall()
    box(V,F,(0,3.2,1.5),(6.4,.2,3.));box(V,F,(-3.1,0,1.5),(.2,6.4,3.));box(V,F,(3.1,0,1.5),(.2,6.4,3.));box(V,F,(0,-3.4,1.5),(6.4,.2,3.));mesh('roomw',V,F,W,False)
    V=[];F=[]
    for i in range(7):box(V,F,(0,-3+i*1.,2.9),(6.4,.14,.16))
    box(V,F,(0,0,3.05),(6.6,6.8,.08));box(V,F,(-1.5,2.95,.32),(1.9,.9,.10));[box(V,F,(-1.5+a*.85,2.95+b*.38,.16),(.08,.08,.32)) for a in(-1,1) for b in(-1,1)]
    mesh('roomb',V,F,flat('rwood',(.045,.026,.016),.85,noise=6,bscale=30),False)
    sky((.004,.006,.010))
    if door:doorway(door)
    else:
        V=[];F=[];box(V,F,(1.45,3.09,1.65),(.8,.04,.8));mesh('rwin',V,F,glow('moonwin',(.10,.20,.42),1.6),False);V=[];F=[]
        for k in range(5):box(V,F,(1.13+k*.16,3.05,1.65),(.03,.05,.8))
        mesh('rbars',V,F,flat('rbar',(.01,.008,.007),.8),False)
    lantern((-.9,1.9,1.02),70);V=[];F=[];box(V,F,(-.9,1.9,.45),(.5,.5,.9));mesh('stool',V,F,flat('st',(.06,.035,.02),.8,noise=8),False)
def lantern(p,e=60,frames=0):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.05,location=p);o=bpy.context.object;o.scale=(.8,.8,1.3);o.data.materials.append(glow('lflame',(1.,.42,.10),14.));o.visible_shadow=False
    V=[];F=[];box(V,F,(0,0,-.10),(.17,.17,.05));box(V,F,(0,0,.12),(.15,.15,.04));[box(V,F,(a*.075,b*.075,0),(.012,.012,.22)) for a in(-1,1) for b in(-1,1)];q=mesh('lant',V,F,flat('lm',(.05,.04,.03),.4,metal=.8),False);q.location=p;q.visible_shadow=False
    return light(p,e,(1.,.42,.13),.06)
def breath(h,t0,t1,fps,strength=.5,side=0):
    '''cold breath puffs from the mouth, camera facing soft cards'''
    cam=bpy.context.scene.camera;s=M('breath',False);o=s.n('TexCoord').outputs['Object'];sp=s.n('VectorMath',{0:o},operation='LENGTH').outputs['Value'];oi=s.n('ObjectInfo');nv=s.n('VectorMath',{0:o,1:oi.outputs['Location']},operation='ADD').outputs[0]
    a=s.math('MULTIPLY',s.ramp(sp,[(.15,(1,1,1)),(1.,(0,0,0))]),s.ramp(s.noise(2.2,5,nv,.65),[(.38,(0,0,0)),(.72,(1,1,1))]));a=s.math('MULTIPLY',a,s.math('MULTIPLY',oi.outputs['Alpha'],strength))
    s.n('OutputMaterial',{0:s.n('MixShader',{0:a,1:s.n('BsdfTransparent').outputs[0],2:s.n('Emission',{0:(.55,.66,.80,1),1:.55}).outputs[0]}).outputs[0]});m=s.m
    r=random.Random(5);f0=int(t0*fps);per=int(fps*1.5);b=h.rig.matrix_world
    for c in range(int((t1-t0)*fps/per)+1):
        for k in range(9):
            q=mesh('puff',[(-1,-1,0),(1,-1,0),(1,1,0),(-1,1,0)],[[0,1,2,3]],m,False);q.visible_shadow=False;con=q.constraints.new('COPY_ROTATION');con.target=cam;st=f0+c*per+k*2;L=int(fps*1.0);p=b@Vector(h.mouth+np.array([0,-.012,0]));d=b.to_3x3()@Vector((side*.6+r.uniform(-.15,.15),-1,r.uniform(-.05,.25)))
            for t,sc,al in((0,.008,0.),(.12,.022,1.),(.5,.06,.55),(1,.10,0.)):
                f=st+t*L;q.location=p+d*(.16*t**.7)+Vector((0,0,.05*t*t));q.scale=(sc*r.uniform(.8,1.2),)*3;q.color=(1,1,1,al);q.keyframe_insert('location',frame=f);q.keyframe_insert('scale',frame=f);q.keyframe_insert('color',frame=f)
def flamemat():
    s=M('flame',False);o=s.n('TexCoord').outputs['Generated'];z=s.n('SeparateXYZ',{0:o}).outputs[2]
    c=s.ramp(z,[(0.,(1,.75,.35)),(.45,(1,.36,.06)),(1.,(.8,.08,.01))]);lw=s.n('LayerWeight',{0:.35}).outputs[1]
    a=s.math('MULTIPLY',s.math('SUBTRACT',1.,lw),s.ramp(z,[(.55,(1,1,1)),(1.,(0,0,0))]))
    s.n('OutputMaterial',{0:s.n('MixShader',{0:a,1:s.n('BsdfTransparent').outputs[0],2:s.n('Emission',{0:c,1:9.}).outputs[0]}).outputs[0]});return s.m
def fire(x,y,sz=1.,e=260,frames=0,vis=True):
    s0=random.Random(int(x*10+y))
    if vis:
        fm=bpy.data.materials.get('flame') or flamemat();lg=flat('log',(.02,.012,.008),.9)
        for i in range(6):
            bpy.ops.mesh.primitive_cylinder_add(radius=.05*sz,depth=.8*sz,location=(x,y,.1*sz),rotation=(1.35,0,i*1.05));bpy.context.object.data.materials.append(lg)
        tx=bpy.data.textures.new('ft','CLOUDS');tx.noise_scale=.22*sz
        for i in range(7):
            a=i*.9;r=.16*sz*(i>0);H=(.95 if i==0 else s0.uniform(.4,.75))*sz;V=[];F=[]
            for k in range(13):
                t=k/12;q=.15*sz*math.sin(math.pi*min(1,t*.85+.15))**.8*(1-t)**.55
                for j in range(12):V.append((x+r*math.cos(a)+q*math.cos(j*math.pi/6),y+r*math.sin(a)+q*math.sin(j*math.pi/6),.08*sz+t*H))
            for k in range(12):
                for j in range(12):F.append([k*12+j,k*12+(j+1)%12,(k+1)*12+(j+1)%12,(k+1)*12+j])
            o=mesh('flame',V,F,fm);o.visible_shadow=False;e0=bpy.data.objects.new('fe',None);bpy.context.scene.collection.objects.link(e0);e0.location=(x,y,0)
            if frames:e0.keyframe_insert('location',frame=0);e0.location=(x,y,-frames*.05);e0.keyframe_insert('location',frame=frames)
            d=mod(o,'DISPLACE',texture=tx,strength=.22*sz,mid_level=.5);d.texture_coords='OBJECT';d.texture_coords_object=e0
    L=light((x,y,.75*sz),e,(1.,.36,.09),.18*sz)
    for f in range(frames+1):L.data.energy=e*(1+.13*math.sin(f*1.9)+.08*math.sin(f*3.1+x)+s0.uniform(-.04,.04));L.data.keyframe_insert('energy',frame=f)
    return L
def embers(n,box0,box1,frames,seed=1,size=.006):
    r=random.Random(seed);m=glow('ember',(1.,.33,.06),20.,False);V=[];F=[]
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=size);src=bpy.context.object.data;src.materials.append(m);bpy.data.objects.remove(bpy.context.object)
    for i in range(n):
        o=bpy.data.objects.new('em',src);bpy.context.scene.collection.objects.link(o);o.visible_shadow=False;p=[r.uniform(a,b) for a,b in zip(box0,box1)];v=(r.uniform(-.25,.25),r.uniform(-.15,.15),r.uniform(.1,.5));o.scale=(r.uniform(.4,1.2),)*3
        for f in(0,frames):o.location=[a+b*f/24 for a,b in zip(p,v)];o.keyframe_insert('location',frame=f)

def doorway(shake=None):
    """old plank door in the back wall; moonlight leaks round it. shake=[[t0,t1],...] seconds"""
    x0,y0,w,h=1.25,3.08,.96,2.02
    V=[];F=[];box(V,F,(x0,y0+.01,h/2+.01),(w+.035,.02,h+.05));mesh('leak',V,F,glow('moonwin',(.12,.28,.75),1.7),False)
    V=[];F=[]
    for s in(-1,1):box(V,F,(x0+s*(w/2+.10),y0-.02,h/2),(.13,.16,h+.1))
    box(V,F,(x0,y0-.02,h+.11),(w+.42,.18,.15));mesh('dframe',V,F,flat('dfr',(.04,.022,.013),.8,noise=6,bscale=30),False)
    V=[];F=[]
    for k in range(5):box(V,F,(-w/2+w*(k+.5)/5,0,h/2+.02),(w/5-.0035,.045,h-.03))
    for z in(.35,1.05,1.72):box(V,F,(0,-.035,z),(w-.04,.035,.11))
    d=mesh('doorp',V,F,flat('dpl',(.085,.045,.024),.8,noise=9,bscale=40),False);d.location=(x0,y0-.04,0)
    V=[];F=[];box(V,F,(0,-.065,1.12),(.62,.025,.045));box(V,F,(-.30,-.075,1.07),(.03,.03,.14));box(V,F,(.24,-.07,1.12),(.05,.05,.09));k=mesh('latch',V,F,flat('lat',(.25,.21,.16),.35,metal=.9),False);k.location=d.location
    L=light((x0,y0-.35,.12),5,(.25,.45,1.),r=.2)
    for a,b in(shake if isinstance(shake,list) else []):
        for f in range(int(a*24),int(b*24)+1):
            t=(f-a*24)/max(1,(b-a)*24);v=math.sin(f*2.4)*(1-t) if f<int(b*24) else 0
            for o in(d,k):o.location=(x0+v*.006,y0-.04-abs(v)*.03,0);o.rotation_euler=(0,0,v*.022);o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_euler',frame=f)
def lathe(V,F,prof,c,n=48):
    b=len(V)
    for r,z in prof:
        for i in range(n):a=2*math.pi*i/n;V.append((c[0]+r*math.cos(a),c[1]+r*math.sin(a),c[2]+z))
    for k in range(len(prof)-1):
        for i in range(n):F.append([b+k*n+i,b+k*n+(i+1)%n,b+(k+1)*n+(i+1)%n,b+(k+1)*n+i])
def chowki(cfg,fps=24,frames=0):
    """long low table with food. cfg: true, or {"thali":[x,...],"appear":[[x,seconds],...]}"""
    cfg=cfg if isinstance(cfg,dict) else {};P=[(x,0) for x in cfg.get('thali',[])]+[tuple(q) for q in cfg.get('appear',[])]
    V=[];F=[];TZ=.36
    for k in range(4):box(V,F,(0,-.255+k*.17,TZ-.025),(4.1,.162,.05))
    for x in(-1.95,1.95):
        for y in(-.24,.24):box(V,F,(x,y,TZ/2-.03),(.09,.09,TZ-.04))
    box(V,F,(0,-.27,TZ-.09),(3.9,.04,.09));mesh('chowki',V,F,flat('chw',(.085,.043,.022),.62,noise=7,bscale=40),False)
    br=flat('brass',(.62,.36,.11),.24,metal=1.,noise=30,bscale=200);ro=flat('roti',(.42,.27,.13),.85,noise=22,bscale=90);da=flat('daal',(.42,.20,.02),.25);ri=flat('rice',(.62,.58,.50),.8,noise=90,bscale=120)
    for i,(x,p5) in enumerate(P):
        r=random.Random(i);y=-.02;O=[]
        V=[];F=[];lathe(V,F,[(0,.006),(.150,.006),(.166,.030),(.176,.033),(.176,.027),(.158,.0),(0,0)],(0,0,0))
        for a in(2.2,1.2):
            c=(.098*math.cos(a),.098*math.sin(a),.006);lathe(V,F,[(0,.004),(.030,.004),(.040,.036),(.043,.036),(.034,0),(0,0)],c,32)
        O.append(mesh('thali',V,F,br))
        V=[];F=[]
        for a in(2.2,1.2):lathe(V,F,[(.0385,.031),(0,.032)],(.098*math.cos(a),.098*math.sin(a),.006),32)
        O.append(mesh('daal',V,F,da))
        V=[];F=[]
        for k in range(3):lathe(V,F,[(.001,.010+k*.006),(.066,.009+k*.006),(.070,.006+k*.006),(.066,.003+k*.006)],(-.055+r.uniform(-.006,.006),-.05+r.uniform(-.006,.006),.004),40)
        O.append(mesh('roti',V,F,ro))
        V=[];F=[];lathe(V,F,[(.052,.0),(.045,.014),(.028,.028),(.001,.034)],(.07,-.05,.007),32);O.append(mesh('rice',V,F,ri))
        for o in O:
            o.location=(x,y,TZ)
            if p5:
                f=int(p5*fps);f-=f%2
                o.hide_render=True;o.keyframe_insert('hide_render',frame=0);o.hide_render=False;o.keyframe_insert('hide_render',frame=f)
