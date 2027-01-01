import bpy,json,gzip,os,math,numpy as np
from mathutils import Vector,Matrix,Quaternion
from mathutils.bvhtree import BVHTree
A=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','assets','')
_c={}
def base():
    if 'V' in _c: return _c
    z=np.load(A+'human.npz');m=json.loads(str(z['meta']));_c.update(V=z['V'].astype(float),T=z['T'].astype(float),F=z['F'].tolist(),FT=z['FT'].tolist(),G=[m['groups'][i] for i in z['G']],meta=m)
    _c['off']=dict(zip(m['targets'],zip(np.r_[0,np.cumsum(z['tl'])[:-1]],z['tl'])));_c['ti']=z['ti'];_c['td']=z['td'].astype(float);_c['w']=(z['wi'],z['wj'],z['wv']);return _c
def target(p):
    k='t'+p
    if k not in _c:
        b=base();a=np.zeros((19158,3))
        if p not in b['off']:raise KeyError(f'unknown face/body target: {p}')
        o,n=b['off'][p];a[b['ti'][o:o+n]]=b['td'][o:o+n];_c[k]=a
    return _c[k]
def mask(f):
    k='m'+f
    if k not in _c:
        i=bpy.data.images.load(A+f+'.png',check_existing=True);n=i.size[0];_c[k]=np.array(i.pixels[:]).reshape(n,n,-1)[:,:,0]
    return _c[k]
def sample(f,uv):
    m=mask(f);n=len(m);return m[min(n-1,int(uv[1]*n)),min(n-1,int(uv[0]*n))]
def B(v): v=np.asarray(v); return np.stack([v[...,0],-v[...,2],v[...,1]],-1)*0.1
def morph(gender='male',age=(('young',1),),eth=(('caucasian',.55),('african',.3),('asian',.15)),muscle='averagemuscle',weight=(('averageweight',1),),height=0,mods={}):
    V=base()['V'].copy()
    for a,wa in age:
        for e,we in eth: V+=wa*we*target(f'macrodetails/{e}-{gender}-{a}')
        for w,ww in weight:
            V+=wa*ww*target(f'macrodetails/universal-{gender}-{a}-{muscle}-{w}')
            if height: V+=wa*ww*abs(height)*target(f'macrodetails/height/{gender}-{a}-{muscle}-{w}-{"max" if height>0 else "min"}height')
    for k,x in mods.items():
        if '*' in k:
            for s in 'lr': V+=x*target(k.replace('*',s))
        else: V+=x*target(k)
    return V
EXP={'open':{'mouth-open':1},'smile':{'mouth-corner-puller':1,'mouth-upward-retraction':.25,'mouth-retraction':.35},'teeth':{'mouth-parling':1,'mouth-part-later':.5},
 'blink':{'eye-left-closure':1,'eye-right-closure':1},'wide':{'eye-left-opened-up':1,'eye-right-opened-up':1},
 'browup':{'eyebrows-left-up':1,'eyebrows-right-up':1},'worry':{'eyebrows-left-inner-up':1,'eyebrows-right-inner-up':1},'frown':{'eyebrows-left-down':1,'eyebrows-right-down':1},'sad':{'mouth-depression':1},'pucker':{'mouth-pursing':1}}
def expr(n,eth='caucasian'): return sum(w*target(f'expression/units/{eth}/{k}') for k,w in EXP[n].items())
def mesh(name,verts,faces,mat=None,smooth=True,col=None):
    m=bpy.data.meshes.new(name);m.from_pydata([tuple(map(float,v)) for v in verts],[],[list(map(int,f)) for f in faces]);m.update()
    if smooth: m.polygons.foreach_set('use_smooth',[True]*len(m.polygons))
    o=bpy.data.objects.new(name,m);(col or bpy.context.scene.collection).objects.link(o)
    if mat:m.materials.append(mat)
    return o
def mod(o,t,**k):
    m=o.modifiers.new(t,t)
    for a,b in k.items(): setattr(m,a,b)
    return m
def headbone(rig,o,bone='head'):
    o.parent=rig;o.parent_type='BONE';o.parent_bone=bone
    b=rig.data.bones[bone];o.matrix_parent_inverse=(rig.matrix_world@b.matrix_local@Matrix.Translation((0,b.length,0))).inverted()
def curves(name,P,rad,mat,col=None):
    """P: n x k x 3 strands"""
    n,k,_=P.shape
    c=bpy.data.hair_curves.new(name);c.add_curves([k]*n)
    c.position_data.foreach_set('vector',P.astype(np.float32).ravel())
    r=np.tile(np.linspace(1,.25,k)*rad,n).astype(np.float32)
    a=c.attributes.get('radius') or c.attributes.new('radius','FLOAT','POINT');a.data.foreach_set('value',r)
    c.materials.append(mat);o=bpy.data.objects.new(name,c);(col or bpy.context.scene.collection).objects.link(o);return o

class Human:
    def __init__(s,name,V,static={},keys=('open','smile','teeth','blink','wide','browup','worry','frown','sad','pucker')):
        s.name=name;b=base()
        s.col=bpy.data.collections.new(name);bpy.context.scene.collection.children.link(s.col)
        for k,x in static.items(): V=V+x*expr(k)
        gz=V[13380:][:,1].min()*0; foot=V[:13380,1].min(); V=V-np.array([0,foot,0]); s.V=V;s.P=B(V)
        # armature
        R=b['meta']['rig'];VG=b['meta']['cubes']
        def grp(n): 
            i=[]
            for a,c in VG[n]: i+=range(a,c+1)
            return i
        def pos(e):
            t=e['strategy']
            if t=='CUBE': return s.P[grp(e['cube_name'])].mean(0)
            if t=='VERTEX': return s.P[e['vertex_index']]
            return s.P[e['vertex_indices']].mean(0)
        ad=bpy.data.armatures.new(name);s.rig=bpy.data.objects.new(name+'_rig',ad);s.col.objects.link(s.rig)
        bpy.context.view_layer.objects.active=s.rig;bpy.ops.object.mode_set(mode='EDIT')
        for n,x in R.items():
            e=ad.edit_bones.new(n);e.head=pos(x['head']);e.tail=pos(x['tail'])
            if e.length<1e-4:e.tail=e.head+Vector((0,0,.01))
            e.roll=x.get('roll',0)
        for n,x in R.items():
            if x.get('parent'): ad.edit_bones[n].parent=ad.edit_bones[x['parent']]
        bpy.ops.object.mode_set(mode='OBJECT');s.rig.hide_render=True
        s.bn=b['meta']['bones'];s.W=np.zeros((19158,len(s.bn)),np.float32);i,j,v=b['w'];s.W[i,j]=v
        s.keys=keys
        hide=('helper-tights','helper-skirt','helper-hair','helper-genital','helper-l-eye','helper-r-eye')
        s.body=s.part('body',lambda g:g not in hide)
        s.E=[s.P[14598:14670].mean(0),s.P[14670:14742].mean(0)];s.er=[np.ptp(s.P[14598:14670,2])/2,np.ptp(s.P[14670:14742,2])/2]
        s.bvh=BVHTree.FromPolygons([tuple(p) for p in s.P[:13380]],[f for f,g in zip(b['F'],b['G']) if g=='body'])
        L=[i for f,ft,g in zip(b['F'],b['FT'],b['G']) if g=='body' and sample('lips',b['T'][ft].mean(0))>.5 for i in f];q=s.P[L];s.mouth=np.array([q[:,0].mean(),q[:,1].min(),q[:,2].mean()]);s.lipw=np.ptp(q[:,0])/2;s.nose=s.P[:13380][(s.P[:13380,2]<s.E[0][2]-.01)&(s.P[:13380,2]>s.mouth[2]+.008)&(abs(s.P[:13380,0])<.012)];s.nose=s.nose[s.nose[:,1].argmin()]
    def part(s,name,sel,off=0,fn=None,vsel=None,keys=True):
        b=base();F=[(f,t,g) for f,t,g in zip(b['F'],b['FT'],b['G']) if sel(g) and (vsel is None or all(vsel(s.P[i],i) for i in f))]
        ids=sorted({i for f,_,_ in F for i in f});mp={i:n for n,i in enumerate(ids)}
        P=s.P[ids].copy();nf=[[mp[i] for i in f] for f,_,_ in F]
        if off or fn:
            N=np.zeros_like(P)
            for f in nf:
                n=np.cross(P[f[2]]-P[f[0]],P[f[-1]]-P[f[1]])
                for i in f:N[i]+=n
            N/=np.linalg.norm(N,axis=1,keepdims=True)+1e-9
            d=off(P) if callable(off) else off
            P=P+N*(np.asarray(d).reshape(-1,1) if np.ndim(d) else d)
            if fn:P=fn(P)
        o=mesh(s.name+'_'+name,P,nf,col=s.col);m=o.data
        uv=m.uv_layers.new(name='UV');uv.data.foreach_set('uv',np.array([b['T'][t] for _,ft,_ in F for t in ft]).ravel())
        a=m.attributes.new('rest','FLOAT_VECTOR','POINT');a.data.foreach_set('vector',P.astype(np.float32).ravel())
        o['fg']=0;s.fg=[g for _,_,g in F]
        w=s.W[ids]
        for j,n in enumerate(s.bn):
            nz=np.nonzero(w[:,j]>1e-3)[0]
            if len(nz):
                g=o.vertex_groups.new(name=n)
                for i in nz:g.add([int(i)],float(w[i,j]),'REPLACE')
        if keys:
            o.shape_key_add(name='Basis')
            for k in s.keys:
                dl=B(expr(k))[ids]
                if abs(dl).max()<1e-6: continue
                sk=o.shape_key_add(name=k);sk.data.foreach_set('co',(P+dl).astype(np.float32).ravel());sk.slider_min=-1;sk.slider_max=2;sk.value=0
        o.parent=s.rig;mod(o,'ARMATURE',object=s.rig)
        return o
    def key(s,name,val,frame=None):
        for o in s.col.objects:
            if o.type=='MESH' and o.data.shape_keys and name in o.data.shape_keys.key_blocks:
                k=o.data.shape_keys.key_blocks[name];k.value=val
                if frame is not None:k.keyframe_insert('value',frame=frame)
    def rot(s,bone,axis,deg,frame=None,reset=False):
        """rotate pose bone about a world(rest) axis, accumulates on top of current pose"""
        pb=s.rig.pose.bones[bone];pb.rotation_mode='QUATERNION'
        ax=pb.bone.matrix_local.to_3x3().inverted()@Vector(axis)
        q=Quaternion(ax,math.radians(deg))
        pb.rotation_quaternion=q if reset else q@pb.rotation_quaternion
        if frame is not None:pb.keyframe_insert('rotation_quaternion',frame=frame)
    def eyes(s,mat):
        s.eye=[]
        for i,(c,r) in enumerate(zip(s.E,s.er)):
            bpy.ops.mesh.primitive_uv_sphere_add(segments=48,ring_count=32,radius=1);o=bpy.context.object
            for c0 in o.users_collection:c0.objects.unlink(o)
            s.col.objects.link(o);o.name=s.name+f'_eye{i}';o.data.polygons.foreach_set('use_smooth',[True]*len(o.data.polygons));o.data.materials.append(mat)
            e=bpy.data.objects.new(s.name+f'_ec{i}',None);s.col.objects.link(e);e.location=c;headbone(s.rig,e)
            o.parent=e;o.scale=(r*.985,)*3;s.eye.append(o)
    def look(s,yaw,pitch,frame=None):
        for o in s.eye:
            o.rotation_euler=(math.radians(pitch),0,math.radians(yaw))
            if frame is not None:o.keyframe_insert('rotation_euler',frame=frame)
    def place(s,loc,rz=0): s.rig.location=loc;s.rig.rotation_euler=(0,0,math.radians(rz))
    def hair(s,mat,n=14000,length=.07,line=.075,comb=None,seed=1,rad=.00022,side=.0,back=-.06,lift=.45,k=9,mid=.62,clump=.6,sp=.6,lenfn=None):
        rng=np.random.default_rng(seed);b=base()
        E=(s.E[0]+s.E[1])/2;top=s.P[:13380,2].max();yf=E[1]
        F=[];Fa=[];H=top-E[2]
        for f,ft,g in zip(b['F'],b['FT'],b['G']):
            if g!='body':continue
            c=s.P[f].mean(0)
            if c[2]<E[2]+back:continue
            u=b['T'][ft].mean(0)
            if sample('ears',u)>.2:continue
            t=(c[1]-yf)/.17  # 0 face .. 1 back
            thr=np.interp(t,[0,.12,.35,.5,.62,1.1],[line,line,line*mid,side,back*.5,back])
            if c[2]>E[2]+thr+rng.normal()*.003:
                q=s.P[f];F.append(q);Fa.append(np.linalg.norm(np.cross(q[2]-q[0],q[3]-q[1]))/2)
        F=np.array(F);Fa=np.array(Fa);i=rng.choice(len(F),n,p=Fa/Fa.sum());a,c=rng.random((2,n,1));q=F[i]
        R=(q[:,0]*(1-a)+q[:,1]*a)*(1-c)+(q[:,3]*(1-a)+q[:,2]*a)*c
        N=np.cross(q[:,2]-q[:,0],q[:,3]-q[:,1]);N/=np.linalg.norm(N,axis=1,keepdims=True)
        C=comb(R,N,E) if comb is not None else np.tile([0,.3,-1.],(n,1))
        C=C-N*np.sum(C*N,1,keepdims=True)*.9;C/=np.linalg.norm(C,axis=1,keepdims=True)+1e-9
        # clumps
        cid=rng.integers(0,n//22,n);seedp=R[rng.choice(n,n//22)]
        from scipy.spatial import cKDTree
        cid=cKDTree(seedp).query(R)[1];cd=rng.normal(size=(len(seedp),3))*.35;cl=rng.uniform(.75,1.2,len(seedp))
        L=length*cl[cid]*rng.uniform(.8,1.1,n)
        if lenfn is not None:L=L*lenfn(R,E)
        d=N*lift+C+cd[cid]*sp+rng.normal(size=(n,3))*.12
        P=np.zeros((n,k,3));p=R-N*.001;v=N*(lift+.25)+C*.8;P[:,0]=p
        ctr=np.array([E[0],E[1]+.085,E[2]+.03])
        for j in range(1,k):
            f=j/(k-1);v=v*(1-.42)+d*.42+np.array([0,0,-.12*f]);vv=v/np.linalg.norm(v,axis=1,keepdims=True)
            p=p+vv*(L/(k-1))[:,None];P[:,j]=p
            P[:,j]+=clump*f*.35*(seedp[cid]-R)
        s.hr=curves(s.name+'_hair',P,rad,mat,s.col);headbone(s.rig,s.hr);return s.hr
    def brows(s,mat,n=420,up=.024,w=.027,thick=.0045,arch=.006,length=.009,seed=3,rad=.00016,tilt=0):
        rng=np.random.default_rng(seed);P=[]
        for sd,c in zip((1,-1),s.E):
            t=rng.random(n);x=c[0]+sd*(t*2-1)*w+sd*.002;z=c[2]+up+arch*np.sin(t*2.4)-.005*t+tilt*(t-.5)*.02+rng.normal(size=n)*thick*(1-.65*t)*.5
            for a,b1,u in zip(x,z,t):
                if abs(a)<.0125:continue
                h=s.bvh.ray_cast(Vector((a,c[1]-.3,b1)),Vector((0,1,0)))
                if h[0] is None:continue
                N=np.array(h[1]);N=N if N[1]<0 else -N;d=np.array([sd*(.35+u*.9),0,.75-1.0*u]);d-=N*(d@N);d/=np.linalg.norm(d);q=np.array(h[0]);L=length*rng.uniform(.6,1.1);r=rng.normal(size=3)*.15
                P.append([q+ (d+r)*L*j/4+N*(.0006+.0016*math.sin(j/4*2.6)) for j in range(5)])
        o=curves(s.name+'_brow',np.array(P),rad,mat,s.col);headbone(s.rig,o);return o
    def beard(s,mat,fn,n=5000,length=.004,rad=.00015,seed=5,down=.7,k=4,out=.6):
        """fn(points)->probability"""
        rng=np.random.default_rng(seed);b=base();Q=np.array([s.P[f] for f,g in zip(b['F'],b['G']) if g=='body' and s.P[f][:,2].mean()>s.E[0][2]-.16 and s.P[f][:,1].mean()<s.E[0][1]+.09])
        A=np.linalg.norm(np.cross(Q[:,2]-Q[:,0],Q[:,3]-Q[:,1]),axis=1);C=Q.mean(1);A=A*fn(C);i=rng.choice(len(Q),n,p=A/A.sum());q=Q[i];a,c=rng.random((2,n,1))
        R=(q[:,0]*(1-a)+q[:,1]*a)*(1-c)+(q[:,3]*(1-a)+q[:,2]*a)*c;N=np.cross(q[:,2]-q[:,0],q[:,3]-q[:,1]);N/=np.linalg.norm(N,axis=1,keepdims=True)
        d=N*out+np.array([0,0,-down])+rng.normal(size=(n,3))*.25;P=np.stack([R+d*length*j/(k-1) for j in range(k)],1)
        o=curves(s.name+'_beard',P,rad,mat,s.col);headbone(s.rig,o,'jaw');return o
