"""Characters from a plain spec (see references/episode-format.md)."""
import bpy,math,numpy as np
from human import *
from mats import *
from scipy.ndimage import gaussian_filter,maximum_filter,gaussian_filter1d
from scipy.spatial import cKDTree
def rest(o):
    m=o.data;P=np.empty(len(m.vertices)*3,np.float32);m.vertices.foreach_get('co',P)
    a=m.attributes.new('rest','FLOAT_VECTOR','POINT');a.data.foreach_set('vector',P)
def bodymats(h,sk,teeth=(.55,.47,.33),lash=(.01,.008,.008)):
    o=h.body;ms=[sk,flat(h.name+'teeth',teeth,.3,fog=False),flat(h.name+'tongue',(.3,.07,.06),.4,fog=False),flat(h.name+'lash',lash,.6,fog=False)]
    for m in ms:o.data.materials.append(m)
    g=[f for f,_ in zip(h.fgb,range(10**6))]
    o.data.polygons.foreach_set('material_index',[1 if 'teeth' in x else 2 if 'tongue' in x else 3 if 'lash' in x else 0 for x in g]);o.data.update()
def tex(name,sc,typ='CLOUDS'):
    t=bpy.data.textures.new(name,typ);t.noise_scale=sc;return t
def arms(h,down=38,elbow=12,fwd=0):
    for s,sd in(('L',1),('R',-1)):
        h.rot('upperarm01.'+s,(0,1,0),sd*down);h.rot('lowerarm01.'+s,(1,0,0),-elbow)
        if fwd:h.rot('upperarm01.'+s,(1,0,0),-fwd)
def scarf(h,mat,rings=3,rad=.024,z0=None,grow=.012):
    N=h.P[:13380];zc=h.rig.data.bones['neck02'].head_local.z if z0 is None else z0
    rng=np.random.default_rng(4);V=[];F=[]
    for r in range(rings):
        z=zc+(r-(rings-1)/2)*rad*1.15
        q=N[(abs(N[:,2]-z)<.012)&(abs(N[:,0])<.09)];c=q.mean(0);rx=np.ptp(q[:,0])/2+rad*.75+grow*(rings-r);ry=np.ptp(q[:,1])/2+rad*.75+grow*(rings-r)
        n,m=96,14;b=len(V);ph=rng.random(4)*6
        for i in range(n):
            a=2*math.pi*i/n;R=rad*(1+.16*math.sin(3*a+ph[0])+.08*math.sin(7*a+ph[1]))
            ce=np.array([c[0]+rx*math.sin(a),c[1]-ry*math.cos(a),z+.012*math.sin(a+ph[2])-.016*math.cos(a)])
            o=np.array([math.sin(a),-math.cos(a),0])
            for j in range(m):
                t=2*math.pi*j/m;k=1+.10*math.sin(5*t+2*a+ph[3]);V.append(ce+o*R*math.cos(t)*k+np.array([0,0,R*1.05*math.sin(t)*k]))
        for i in range(n):
            for j in range(m):F.append([b+i*m+j,b+((i+1)%n)*m+j,b+((i+1)%n)*m+(j+1)%m,b+i*m+(j+1)%m])
    o=mesh(h.name+'_scarf',V,F,mat,col=h.col);rest(o);mod(o,'SUBSURF',levels=1,render_levels=1);headbone(h.rig,o,'neck01');return o
def posed(h,objs):
    dg=bpy.context.evaluated_depsgraph_get();dg.update();P=[]
    for o in objs:
        e=o.evaluated_get(dg);m=e.to_mesh();a=np.empty(len(m.vertices)*3,np.float32);m.vertices.foreach_get('co',a);P.append(a.reshape(-1,3));e.to_mesh_clear()
    return np.concatenate(P)
def shawl(h,mat,bottom=.75,marg=.016,face=58,line=.052,chin=-.115,chest=9,seed=2,folds=.016,border=None):
    P=posed(h,[h.body]+h.wear);E=(h.s if 0 else (h.E[0]+h.E[1])/2);top=P[:,2].max()+marg
    nz,nf=110,140
    u=np.linspace(0,1,nz);zz=top-(top-bottom)*(u**1.6);hd=P[P[:,2]>E[2]-.05];hy=(hd[:,1].min()+hd[:,1].max())/2+.012
    tor=P[(P[:,2]<E[2]-.25)&(P[:,2]>bottom)&(abs(P[:,0])<.12)];ty=tor[:,1].mean()
    ay=lambda z:np.interp(z,[E[2]-.24,E[2]-.08],[ty,hy])
    ph=np.linspace(0,2*np.pi,nf+1)[:-1];Rm=np.zeros((nz,nf))
    d=P-np.stack([np.zeros(len(P)),ay(P[:,2]),np.zeros(len(P))],1);r=np.hypot(d[:,0],d[:,1]);fi=(np.arctan2(d[:,0],-d[:,1])%(2*np.pi));T=cKDTree(np.stack([fi/.09*1.,P[:,2]/.02],1))
    for i,z in enumerate(zz):
        for j,f in enumerate(ph):
            ix=T.query_ball_point([f/.09,z/.02],1.3);Rm[i,j]=r[ix].max() if ix else 0
    # crown as ellipsoid support
    for i,z in enumerate(zz):
        if z>E[2]:Rm[i]=np.maximum(Rm[i],0)
    Rm=maximum_filter(Rm,(3,7),mode=('nearest','wrap'));G=gaussian_filter(Rm,(2.2,4),mode=('nearest','wrap'));Rm=np.maximum(G,Rm*.97)+marg
    hc=E[2]+.02;ht=top-hc
    for i,z in enumerate(zz):
        if z>hc:Rm[i]=np.minimum(Rm[i],1e9);k=np.sqrt(max(0,1-((z-hc)/ht)**2));Rm[i]=Rm[np.argmin(abs(zz-hc))]*k*.55+Rm[i]*.45 if k>.0 else 0
    # cloth hangs: radius shouldn't shrink fast going down from head
    for i in range(1,nz):
        if zz[i]<E[2]-.02:Rm[i]=np.maximum(Rm[i],Rm[i-1]-.22*(zz[i-1]-zz[i]))
    rng=np.random.default_rng(seed);fs=[(rng.integers(5,17),rng.random()*6,rng.normal()) for _ in range(7)]
    V=np.zeros((nz,nf+1,3))
    for i,z in enumerate(zz):
        o=np.interp(z,[bottom,E[2]-.32,E[2]+chin-.05,E[2]+chin,E[2]-.03,E[2]+line-.03,E[2]+line-.012,E[2]+line-.002],[chest*2,chest,face*.42,face*.72,face,face*.80,face*.50,face*.30]);o=0 if z>E[2]+line+.004 else o;o=math.radians(o)
        f=o+(2*np.pi-2*o)*np.linspace(0,1,nf+1);R=np.interp(f,np.r_[ph,2*np.pi],np.r_[Rm[i],Rm[i,0]])
        am=folds*np.clip((E[2]+.08-z)/.3,0,1.6);w=sum(c*np.sin(k*f+p+z*3*c) for k,p,c in fs)/2.6;R=R+am*w
        V[i]=np.stack([R*np.sin(f),ay(z)-R*np.cos(f),np.full(nf+1,z)+(.006*np.sin(3*f) if z<E[2] else 0)],1)
    V=np.stack([gaussian_filter1d(V[...,k],1.1,axis=0,mode='nearest') for k in range(3)],-1)
    F=[[i*(nf+1)+j,(i+1)*(nf+1)+j,(i+1)*(nf+1)+j+1,i*(nf+1)+j+1] for i in range(nz-1) for j in range(nf)]
    VV=V.reshape(-1,3);o=mesh(h.name+'_shawl',VV,F,mat,col=h.col);rest(o)
    if border:
        o.data.materials.append(border);idx=[]
        for i in range(nz-1):
            for j in range(nf):
                e=min(j,nf-1-j);idx.append(1 if (zz[i]<E[2]+line+.004 and e<4 and e!=2) else 0)
        o.data.polygons.foreach_set('material_index',idx)
    zn=E[2]-.13;w=np.clip((VV[:,2]-(zn-.12))/.16,0,1);a=o.vertex_groups.new(name='head');b=o.vertex_groups.new(name='spine02')
    for i,x in enumerate(w):
        if x>0:a.add([i],float(x),'REPLACE')
        if x<1:b.add([i],float(1-x),'REPLACE')
    import bmesh;bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=.0012);bm.to_mesh(o.data);bm.free()
    # undo pose of the bones it follows is identity here (head/spine untouched when built)
    mod(o,'SOLIDIFY',thickness=.004,offset=1);mod(o,'SUBSURF',levels=1,render_levels=1);o.parent=h.rig;mod(o,'ARMATURE',object=h.rig)
    while o.modifiers[0].type!='ARMATURE':o.modifiers.move(len(o.modifiers)-1,0)
    return o
def finish(h,sub=1):
    mod(h.body,'SUBSURF',levels=1,render_levels=sub)
def garment(h,name,sel,vs,mat,off=.02,wr=.012,sc=.09,solid=.004,sub=1):
    o=h.part(name,sel,off=off,vsel=vs,keys=False);o.data.materials.append(mat);mod(o,'SUBSURF',levels=1,render_levels=sub+0)
    t=tex(h.name+name,sc);d=mod(o,'DISPLACE',texture=t,strength=wr,mid_level=.5);d.texture_coords='LOCAL'
    if solid:mod(o,'SOLIDIFY',thickness=solid,offset=1)
    h.wear.append(o);return o
def human(name,V,static,skinm,eyem,**k):
    h=Human(name,V,static);h.fgb=list(h.fg);h.wear=[];h.eyes(eyem);bodymats(h,skinm(h));return h

BASE={
 'young_man':dict(g='male',age=(('young',1),),w=(('minweight',.35),('averageweight',.65)),h=0,mods={'head/head-oval':.5,'nose/nose-hump-incr':.25,'eyes/*-eye-scale-incr':.55,'eyes/*-eye-height2-incr':.35,'chin/chin-width-decr':.3,'cheek/*-cheek-volume-decr':.35,'ears/*-ear-wing-incr':.25},static={'worry':.4,'wide':.45}),
 'young_woman':dict(g='female',age=(('young',1),),w=(('averageweight',1),),h=-.1,mods={'head/head-oval':.6,'eyes/*-eye-scale-incr':.7,'eyes/*-eye-height2-incr':.3,'chin/chin-width-decr':.3},static={'wide':.35}),
 'old_man':dict(g='male',age=(('old',.9),('young',.1)),w=(('minweight',.7),('averageweight',.3)),h=-.1,mods={'head/head-age-incr':.6,'nose/nose-hump-incr':.8,'nose/nose-scale-vert-incr':.35,'nose/nose-point-down':.4,'eyes/*-eye-scale-incr':.7,'eyes/*-eye-bag-incr':.8,'cheek/*-cheek-bones-incr':.8,'cheek/*-cheek-volume-decr':.9,'ears/*-ear-scale-incr':.4},static={'wide':.7}),
 'old_woman':dict(g='female',age=(('old',.95),('young',.05)),w=(('minweight',.8),('averageweight',.2)),h=-.4,mods={'head/head-age-incr':.7,'nose/nose-hump-incr':.7,'nose/nose-point-down':.7,'nose/nose-scale-depth-incr':.5,'nose/nose-scale-vert-incr':.25,'eyes/*-eye-scale-incr':.9,'eyes/*-eye-bag-incr':.8,'cheek/*-cheek-bones-incr':.8,'cheek/*-cheek-volume-decr':.9,'chin/chin-prominent-incr':.5,'chin/chin-width-decr':.5,'mouth/mouth-laugh-lines-in':.8,'mouth/mouth-scale-horiz-incr':.6},static={'wide':.75}),
 'girl':dict(g='female',age=(('child',1),),w=(('averageweight',1),),h=0,mods={'eyes/*-eye-scale-incr':.9,'eyes/*-eye-height2-incr':.4,'head/head-round':.5,'cheek/*-cheek-volume-incr':.4},static={'wide':.5}),
 'child':dict(g='male',age=(('child',1),),w=(('averageweight',1),),h=0,mods={'eyes/*-eye-scale-incr':.9,'eyes/*-eye-height2-incr':.4,'head/head-round':.4},static={'wide':.5}),
}
SKIN={'fair':(.46,.25,.15),'wheat':(.36,.175,.095),'brown':(.27,.125,.066),'dark':(.18,.085,.047),'dead':(.26,.24,.22),'ash':(.42,.40,.37)}
GEST={'rest':[],'reach':[('upperarm01.L',(1,0,0),-68),('upperarm01.R',(1,0,0),-68)],'point':[('upperarm01.R',(1,0,0),-72)],'raise':[('upperarm01.L',(0,1,0),-95)],'surrender':[('upperarm01.L',(0,1,0),-70),('lowerarm01.L',(0,1,0),-75),('upperarm01.R',(0,1,0),70),('lowerarm01.R',(0,1,0),75)]}
def person(name,p,bg=False):
    """p: spec dict. bg=True keeps it lighter for background use."""
    d=BASE[p.get('base','young_man')];mods={**d['mods'],**p.get('face',{})};old=any(a=='old' for a,_ in d['age'])
    V=morph(d['g'],d['age'],weight=d['w'],height=p.get('height',d['h']),mods=mods)
    tone=p.get('skin','wheat');dead=tone in('dead','ash');tone=SKIN.get(tone,tone);ey=p.get('eyes','brown')
    em=eye(name+'eye',(.06,.022,.008)) if ey=='brown' else eye(name+'eye',(.30,.26,.20),r=.30,pupil=.085,white=(.72,.66,.54),red=.5) if ey=='pale' else eye(name+'eye',(.5,.02,.01),r=.32,pupil=.07,white=(.35,.28,.24),red=.9) if ey=='red' else eye(name+'eye',(.003,.003,.003),r=.42,pupil=.4)
    h=human(name,V,{**d['static'],**p.get('mood',{})},lambda h:skin(name+'skin',tuple(tone),p.get('hollow',.78 if old or dead else .42),lip=(.13,.04,.035) if old else (.12,.10,.10) if dead else (.24,.07,.055),wr=p.get('wrinkles',.38 if old else .3 if dead else 0),eyec=h.E,blotch=.28 if old else .35),em)
    sc=1. if d['age'][0][0]!='child' else .7
    T=p.get('top',{});col=tuple(T.get('color',(.10,.115,.05)));sty=T.get('style','kurta');waist=h.rig.data.bones['spine05'].head_local.z
    isT=lambda g:g=='helper-tights';isS=lambda g:g=='helper-skirt'
    if sty=='jacket':garment(h,'top',isT,lambda q,i:q[2]>waist-.09*sc,flat(name+'top',col,.72,noise=14,bscale=160,bst=.45,sheen=.2,rest=True),off=.024*sc,wr=.03*sc,sc=.075,solid=.006)
    elif sty=='sweater':garment(h,'top',isT,lambda q,i:q[2]>waist-.08*sc,knit(name+'top',col,120,col2=(*T.get('stripe',col),1),stripe=T.get('stripe_n',55) if T.get('stripe') else None),off=.018*sc,wr=.02*sc)
    else:garment(h,'top',isT,lambda q,i:q[2]>waist-.12*sc,flat(name+'top',col,.86,noise=26,bscale=330,bst=.8,sheen=.3,rest=True),off=.017*sc,wr=.034*sc,sc=.07)
    B0=p.get('bottom',{});bc=tuple(B0.get('color',(.03,.045,.08)));bs=B0.get('style','pants' if sty!='kurta' else 'long')
    if bs=='pants':garment(h,'bottom',isT,lambda q,i:q[2]<waist+.06*sc,flat(name+'bot',bc,.85,noise=30,bscale=300,rest=True),off=.024*sc,wr=.022*sc)
    else:garment(h,'bottom',isS,None,flat(name+'bot',bc,.85,noise=12,bscale=120,rest=True),off=.03*sc,wr=.05*sc,sc=.16)
    if p.get('scarf'):scarf(h,knit(name+'sc',tuple(p['scarf']),120),rings=2,rad=.021*sc,z0=h.E[0][2]-.158*sc,grow=.02*sc)
    H=p.get('hair',{});hc=tuple(H.get('color',(.42,.40,.37) if old else (.014,.009,.007)));hm=hairm(name+'hair',hc,.45 if old else .32);head=p.get('head','hair');n=.35 if bg else 1
    if head=='shawl':
        def comb(R,N,E):
            C=np.zeros_like(R);C[:,0]=np.sign(R[:,0])*.95;C[:,1]=.45;C[:,2]=-.35;return C
        if not bg:h.hair(hm,n=9000,length=.06,comb=comb,line=.062,side=0.,lift=0.,clump=.3,sp=.1,rad=.0002,lenfn=lambda R,E:np.where(R[:,1]<E[1]+.075,.55,.12))
    elif head=='cap' and H.get('style')=='long':longhair(h,hm,n,H.get('length',.26))
    elif head=='hair':
        st=H.get('style','messy')
        if st in('long','tied'):longhair(h,hm,n,H.get('length',.26))
        else:
            def comb(R,N,E):
                C=np.zeros_like(R);t=np.clip((R[:,1]-E[1])/.17,0,1);C[:,0]=.42+.22*np.tanh(R[:,0]/.05);sd=np.clip(abs(R[:,0])/.07,0,1)**2;C[:,1]=np.interp(t,[.15,.95],[-.75,.35])-.25*sd;C[:,2]=np.interp(t,[.2,.9],[-.15,-.9])-.8*sd;C[:,0]*=1-sd;return C
            h.hair(hm,n=int(19000*n),length=H.get('length',.028 if st=='short' else .070),comb=comb,line=.066,side=.006,back=-.075,lift=.26,clump=.75,sp=.75 if st=='messy' else .3,rad=.00024,lenfn=lambda R,E:np.interp(R[:,2]-E[2],[-.07,.0,.05,.1],[.25,.38,.75,1.1]))
    if not bg or p.get('base','').startswith('old'):h.brows(hm,n=170 if old else 150 if d['age'][0][0]=='child' else 330 if d['g']=='female' else 520,thick=.004 if old else .0022 if d['age'][0][0]=='child' else .0032 if d['g']=='female' else .0052,length=.011 if old else .009)
    F=p.get('beard')
    if F:
        m=h.mouth;w=h.lipw;nz=h.nose
        lip=lambda C:((abs(C[:,0]-m[0])<w*1.05)&(abs(C[:,2]-m[2])<.011))
        mous=lambda C:((abs(C[:,0])<w*1.25)&(C[:,2]>m[2]+.009)&(C[:,2]<nz[2]-.006)&(C[:,1]<m[1]+.03)).astype(float)
        jaw=lambda C:((C[:,2]<m[2]+np.interp(abs(C[:,0]),[0,w,.055,.075],[-.012,-.004,.018,.045]))&(C[:,2]>m[2]-.075)).astype(float)*(~lip(C))
        if F=='stubble':h.beard(hairm(name+'st',(.02,.013,.01)),lambda C:np.clip(jaw(C)+mous(C),0,1),n=int(3000*n),length=.0022,rad=.00011)
        if F=='full':h.beard(hm,lambda C:np.clip(jaw(C)+mous(C)*1.4,0,1),n=int(12000*n),length=p.get('beard_length',.021),rad=.0002,k=7,down=1.15,out=.28)
        if F in('moustache','full'):
            q=[];r=np.random.default_rng(8);L=.034 if F=='moustache' else .018
            for sd in(1,-1):
                for _ in range(int(1500*n)):
                    t=r.random();x=sd*w*(.04+1.0*t);z=nz[2]-.012+(m[2]+.011-nz[2]+.012)*r.random()
                    c=h.bvh.ray_cast(Vector((x,m[1]-.3,z)),Vector((0,1,0)))
                    if c[0] is None:continue
                    k=np.linspace(0,1,8)[:,None];q.append(np.array(c[0])+k*L*np.array([sd,-.10,-.42])+np.sin(k*2.4)*np.array([0,-.010,0])+k**2*np.array([sd*.006,.012,.016])+r.normal(size=3)*.0016*k)
            o=curves(name+'_mous',np.array(q),.00022,hm,h.col);headbone(h.rig,o)
    if p.get('ash'):pass
    arms(h,down=33 if sty=='jacket' else 38,elbow=p.get('elbow',-3 if not old else 12))
    if head=='shawl':
        s=p.get('shawl',{});h.shawl=shawl(h,flat(name+'sh',tuple(s.get('color',(.018,.085,.10))),.88,noise=16,bscale=240,bst=.5,sheen=.4,rest=True),bottom=.75*sc,border=flat(name+'zari',tuple(s['border']),.45,metal=.6,bscale=300,rest=True) if s.get('border') else None)
    if head in('turban','cap'):
        E=(h.E[0]+h.E[1])/2;c=tuple(p.get('headcolor',(.36,.10,.02)));Q=h.P[:13380];q=Q[Q[:,2]>E[2]+.045*sc];c0=q.mean(0);rx=np.ptp(q[:,0])/2;ry=np.ptp(q[:,1])/2;VV=[];FF=[]
        if head=='turban':
            r=np.random.default_rng(len(name));m=flat(name+'tur',c,.85,noise=20,bscale=200)
            for k in range(5):
                b=len(VV);s=[1.02,1.08,1.04,.86,.5][k];z=E[2]+.062*sc+k*.021;til=r.uniform(-.25,.25)
                for a in range(64):
                    th=2*math.pi*a/64
                    for j in range(10):
                        f=2*math.pi*j/10;R=.022*(1+.12*math.sin(4*th+k));VV.append((c0[0]+(rx*s+R*math.cos(f))*math.sin(th),c0[1]-(ry*s+R*math.cos(f))*math.cos(th),z+R*math.sin(f)+.04*til*math.sin(th+k)))
                for a in range(64):
                    for j in range(10):FF.append([b+a*10+j,b+((a+1)%64)*10+j,b+((a+1)%64)*10+(j+1)%10,b+a*10+(j+1)%10])
        else:
            m=knit(name+'cap',c,120);top=Q[:,2].max()+.012;z0=E[2]+.040*sc;q2=Q[(Q[:,2]>E[2]-.02)&(Q[:,1]>E[1]-.05)];rx=np.ptp(q2[:,0])/2*.93+.008;yf=Q[(Q[:,2]>z0)&(Q[:,2]<z0+.03)][:,1].min()-.010;yb=Q[Q[:,2]>E[2]][:,1].max()+.012
            for i in range(17):
                t=i/16;z=z0+(top-z0)*math.sin(t*math.pi/2);s=max(.03,math.cos(t*math.pi/2)**.62)*(1.06 if i<3 else 1)
                for a in range(64):th=2*math.pi*a/64;VV.append((c0[0]+rx*s*math.sin(th),(yf+yb)/2-(yb-yf)/2*s*math.cos(th),z-.045*sc*(1-t)*max(0,-math.cos(th))))
            for i in range(16):
                for a in range(64):FF.append([i*64+a,i*64+(a+1)%64,(i+1)*64+(a+1)%64,(i+1)*64+a])
        o=mesh(name+'_'+head,VV,FF,m,col=h.col);rest(o);headbone(h.rig,o)
        if head=='cap':mod(o,'SOLIDIFY',thickness=.006,offset=1)
    if p.get('bindi'):
        q=h.bvh.ray_cast(Vector((0,h.nose[1]-.3,h.E[0][2]+.030)),Vector((0,1,0)));bpy.ops.mesh.primitive_uv_sphere_add(radius=.0058,location=q[0]);r=bpy.context.object;r.scale=(1,.18,1);r.data.materials.append(flat(name+'bindi',(.45,.01,.012),.3));own(h,r);headbone(h.rig,r)
    if p.get('nosering'):
        q=h.bvh.ray_cast(Vector((.0165,h.nose[1]-.2,h.nose[2]-.001)),Vector((0,1,0)))[0]
        if q:bpy.ops.mesh.primitive_torus_add(major_radius=.0135,minor_radius=.0018,major_segments=48,location=(q[0]+.004,q[1]-.001,q[2]-.0125),rotation=(math.pi/2,0,.5));r=bpy.context.object;r.data.materials.append(flat(name+'gold',(.75,.42,.12),.25,metal=1));r.data.polygons.foreach_set('use_smooth',[True]*len(r.data.polygons));own(h,r);headbone(h.rig,r)
    finish(h,0 if bg else 1);h.spec=p;return h
def longhair(h,hm,n,length):
    """centre parting, strands hug the skull then hang past the ears"""
    r=np.random.default_rng(6);E=(h.E[0]+h.E[1])/2;top=h.P[:13380,2].max();yb=h.P[:13380][abs(h.P[:13380,2]-E[2])<.03][:,1].max();c=Vector((0,0,E[2]+.012));S=[]
    cl=r.normal(size=(260,4));N=int(9000*n)
    for _ in range(N):
        u=r.random()**.8;y0=E[1]-.003+(yb-.009-E[1])*u;sd=1 if r.random()<.5 else -1;y1=max(y0,E[1]+.078)+.012;q=cl[r.integers(260)];lay=r.random();p0=math.radians(r.uniform(30,89) if u>.10 else r.uniform(66,89));pts=[]
        for i in range(9):
            t=i/8;ph=p0+(math.radians(-8)-p0)*t;y=y0+(y1-y0)*min(1,t*1.15);d=Vector((sd*math.cos(ph),0,math.sin(ph)));o=Vector((0,y,c.z));k=h.bvh.ray_cast(o+d*.4,-d);R=(k[0]-o).length if k[0] else .02
            if abs(ph)<.45:R=min(R,.088)
            pts.append(o+d*(R+.002+.012*lay*min(1,t*2.5)+.002*q[0]*t))
        e=pts[-1];L=length*(1+.10*q[1]+.05*r.normal())
        for i in range(1,8):
            t=i/7;pts.append(e+Vector((sd*(.004*math.sin(t*5+q[2])+.010*t)-sd*.012*t*t+.003*q[3]*t,.006*math.sin(t*4+q[2])+(.02-.045*t)*t*(1 if u<.5 else .2),-L*t)))
        S.append([tuple(p) for p in pts])
    o=curves(h.name+'_hair',np.array(S),.00030,hm,h.col);headbone(h.rig,o)
def own(h,o):
    for c in list(o.users_collection):c.objects.unlink(o)
    h.col.objects.link(o)
def extra(i,seed=100):
    """random blank-eyed villager"""
    r=np.random.default_rng(seed+i);c=[(.35,.30,.22),(.30,.04,.05),(.10,.13,.17),(.33,.16,.03),(.30,.27,.24),(.13,.04,.13)];m=i%2==0
    return person(f'x{i}',dict(base='old_man' if m else 'old_woman',skin=['brown','dark','wheat'][i%3],eyes='pale',mood={'wide':.9,'smile':.95,'teeth':.35},height=float(r.uniform(-.5,.2)),face={'nose/nose-hump-incr':float(r.random()),'head/head-oval':float(r.random())},top={'color':c[i%6]},bottom={'style':'long','color':c[i%6] if m else c[(i+3)%6]},head='turban' if m else 'shawl',headcolor=[(.36,.10,.02),(.05,.10,.16),(.34,.28,.2)][(i//2)%3],shawl={'color':c[(i+1)%6]},beard='moustache' if i%4==0 else None),bg=True)
