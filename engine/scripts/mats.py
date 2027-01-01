import bpy,os
A=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','assets','')
FOG=dict(col=(.012,.017,.028),k=.035)
class M:
    def __init__(s,name,fog=True):
        s.m=bpy.data.materials.new(name);s.m.use_nodes=True;s.t=s.m.node_tree;s.t.nodes.clear();s.fog=fog
    def n(s,t,inp={},**k):
        x=s.t.nodes.new('ShaderNode'+t)
        for a,b in k.items():setattr(x,a,b)
        for a,b in inp.items():
            if isinstance(b,bpy.types.NodeSocket):s.t.links.new(b,x.inputs[a])
            else:x.inputs[a].default_value=b
        return x
    def rest(s):return s.n('Attribute',attribute_name='rest').outputs['Vector']
    def ramp(s,f,stops):
        r=s.n('ValToRGB',{0:f});e=r.color_ramp.elements
        while len(e)<len(stops):e.new(.5)
        for q,(p,c) in zip(e,stops):q.position=p;q.color=(c if len(c)==4 else (*c,1))
        return r.outputs[0]
    def mix(s,f,a,b,mode='MIX'):
        x=s.n('Mix',data_type='RGBA',blend_type=mode)
        for i,v in ((0,f),(6,a),(7,b)):
            if isinstance(v,bpy.types.NodeSocket):s.t.links.new(v,x.inputs[i])
            else:x.inputs[i].default_value=v if i==0 else ((*v,1) if len(v)==3 else v)
        return x.outputs[2]
    def math(s,op,a,b=0.):return s.n('Math',{0:a,1:b},operation=op).outputs[0]
    def noise(s,scale,detail=4,vec=None,rough=.55,**k):
        i={'Scale':scale,'Detail':detail,'Roughness':rough}
        if vec is not None:i['Vector']=vec
        return s.n('TexNoise',i,**k).outputs[0]
    def img(s,p):return s.n('TexImage',image=bpy.data.images.load(A+p,check_existing=True)).outputs[0]
    def out(s,sh):
        if s.fog:
            c=s.n('CameraData');f=s.math('SUBTRACT',1.,s.math('POWER',2.718,s.math('MULTIPLY',c.outputs['View Distance'],-FOG['k'])))
            f=s.math('MULTIPLY',f,s.n('LightPath').outputs['Is Camera Ray'])
            sh=s.n('MixShader',{0:f,1:sh,2:s.n('Emission',{'Color':(*FOG['col'],1),'Strength':1.}).outputs[0]}).outputs[0]
        s.n('OutputMaterial',{0:sh});return s.m
    def bsdf(s,**k):
        return s.n('BsdfPrincipled',{a.replace('_',' '):b for a,b in k.items()}).outputs[0]
    def bump(s,h,st=.3,dist=.002,normal=None):
        i={'Height':h,'Strength':st,'Distance':dist}
        if normal is not None:i['Normal']=normal
        return s.n('Bump',i).outputs[0]
def skin(name,tone,dark=.55,lip=(.24,.07,.055),wr=0,rough=.46,blotch=.35,eyec=None):
    s=M(name);o=s.rest();n=s.noise(28,5,o)
    c=s.mix(s.ramp(n,[(.35,(0,0,0)),(.7,(1,1,1))]),tuple(x*(1-blotch) for x in tone),tone)
    c=s.mix(s.math('MULTIPLY',s.ramp(s.noise(260,2,o),[(.58,(0,0,0)),(.72,(1,1,1))]),.22),c,tuple(x*.4 for x in tone))
    if eyec:  # dark hollows around the eyes
        for e in eyec:
            d=s.n('VectorMath',{0:s.n('Attribute',attribute_name='rest').outputs['Vector'],1:tuple(e)},operation='DISTANCE').outputs['Value']
            c=s.mix(s.math('MULTIPLY',s.ramp(s.math('MULTIPLY',d,20.),[(.30,(1,1,1)),(.72,(0,0,0))]),dark),c,(.05,.02,.022))
    c=s.mix(s.math('MULTIPLY',s.img('lips.png'),.75),c,lip)
    h=s.math('ADD',s.noise(420,3,o),s.math('MULTIPLY',s.noise(90,4,o),.6))
    b=s.bump(h,.28,.0012)
    if wr:
        mp=s.n('Mapping',{'Vector':o,'Scale':(28,28,95)}).outputs[0]
        w=s.ramp(s.noise(1.6,6,mp,.6,noise_dimensions='3D'),[(.38,(0,0,0)),(.52,(1,1,1))]);b=s.bump(w,wr,.0035,b)
        c=s.mix(s.math('MULTIPLY',s.math('SUBTRACT',1.,w),.35*wr),c,tuple(x*.35 for x in tone))
    r=s.math('ADD',rough-.12,s.math('MULTIPLY',n,.24))
    sh=s.bsdf(Base_Color=c,Roughness=r,Normal=b,Subsurface_Weight=.12,Subsurface_Radius=(1.,.35,.18),Subsurface_Scale=.006,Coat_Weight=.08,Coat_Roughness=.35)
    return s.out(sh)
def flat(name,col,rough=.5,noise=0,sheen=0,bscale=0,bst=.3,metal=0,fog=True,stripe=None,col2=None,rest=False):
    s=M(name,fog);o=s.rest() if rest else s.n('TexCoord').outputs['Object'];c=(*col,1);nm=None
    if noise:c=s.mix(s.noise(noise,4,o),tuple(x*.45 for x in col),tuple(min(1,x*1.35) for x in col))
    if stripe:
        w=s.n('TexWave',{'Vector':o,'Scale':stripe,'Distortion':.6,'Detail':1.},bands_direction='Z',wave_profile='SIN').outputs[1]
        c=s.mix(s.ramp(w,[(.45,(0,0,0)),(.55,(1,1,1))]),c,col2)
    k=dict(Base_Color=c,Roughness=rough,Metallic=metal)
    if bscale:
        h=s.math('ADD',s.noise(bscale,3,o),s.math('MULTIPLY',s.noise(9,3,o),2.5));k['Normal']=s.bump(h,bst,.006)
    if sheen:k.update(Sheen_Weight=sheen,Sheen_Roughness=.5)
    return s.out(s.bsdf(**k))
def knit(name,col,sc=230,col2=None,stripe=None):
    s=M(name);o=s.rest();sp=s.n('SeparateXYZ',{0:o})
    ang=s.math('ARCTAN2',sp.outputs[0],sp.outputs[1]);w=s.math('SINE',s.math('MULTIPLY',ang,150.));z=s.math('SINE',s.math('MULTIPLY',s.math('ADD',sp.outputs[2],s.math('MULTIPLY',w,.001)),float(sc*6)))
    h=s.math('ADD',s.math('MULTIPLY',w,.7),s.math('MULTIPLY',z,.3));c=(*col,1)
    if stripe:c=s.mix(s.ramp(s.math('ADD',s.math('MULTIPLY',s.math('SINE',s.math('MULTIPLY',sp.outputs[2],stripe)),.5),.5),[(.48,(0,0,0)),(.52,(1,1,1))]),c,col2)
    c=s.mix(s.math('ADD',s.math('MULTIPLY',h,.35),.5),s.mix(.6,c,(0,0,0)),c)
    b=s.bump(h,.55,.003,s.bump(s.noise(11,3,o),.5,.02))
    return s.out(s.bsdf(Base_Color=c,Roughness=.9,Normal=b,Sheen_Weight=.25))
def hairm(name,col,rough=.32):
    s=M(name,False);r=s.n('HairInfo').outputs['Random']
    c=s.mix(r,tuple(x*.6 for x in col),tuple(min(1,x*1.4) for x in col))
    return s.out(s.bsdf(Base_Color=c,Roughness=rough,Specular_IOR_Level=.6))
def eye(name,iris=(.09,.035,.012),r=.36,pupil=.15,white=(.62,.57,.5),red=.25):
    s=M(name,False);o=s.n('TexCoord').outputs['Object'];sp=s.n('SeparateXYZ',{0:o})
    rad=s.math('SQRT',s.math('ADD',s.math('POWER',sp.outputs[0],2.),s.math('POWER',sp.outputs[2],2.)));fr=s.math('LESS_THAN',sp.outputs[1],0.)
    ang=s.math('ARCTAN2',sp.outputs[0],sp.outputs[2]);cb=s.n('CombineXYZ',{0:s.math('MULTIPLY',ang,3.),1:s.math('MULTIPLY',rad,1.5)}).outputs[0]
    ir=s.mix(s.noise(5,4,cb),tuple(x*.35 for x in iris),tuple(x*2.6 for x in iris))
    ir=s.mix(s.ramp(rad,[(r*.75,(0,0,0)),(r,(1,1,1))]),ir,(.01,.006,.004));ir=s.mix(s.ramp(rad,[(pupil,(1,1,1)),(pupil+.025,(0,0,0))]),ir,(.001,.001,.001))
    ve=s.ramp(s.noise(7,6,o,.7),[(.5,(0,0,0)),(.56,(1,1,1)),(.60,(0,0,0))])
    wh=s.mix(s.math('MULTIPLY',ve,red),white,(.4,.05,.03));wh=s.mix(s.math('MULTIPLY',s.ramp(rad,[(.45,(0,0,0)),(1.,(1,1,1))]),.55),wh,(.25,.1,.07))
    f=s.math('MULTIPLY',s.ramp(rad,[(r,(1,1,1)),(r+.03,(0,0,0))]),fr);c=s.mix(f,wh,ir)
    return s.out(s.bsdf(Base_Color=c,Roughness=.25,Coat_Weight=1.,Coat_Roughness=.02,Subsurface_Weight=0.))
def glow(name,col,st,fog=True):
    s=M(name,fog);return s.out(s.n('Emission',{'Color':(*col,1),'Strength':st}).outputs[0])
