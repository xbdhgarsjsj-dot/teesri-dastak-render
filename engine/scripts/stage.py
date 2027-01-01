import bpy,math,random,os,subprocess
bpy.ops.wm.read_factory_settings(use_empty=True)
import addon_utils;addon_utils.enable('cycles')
from cast import *
import sets
from sets import light,fire,embers
from timing import hd,size
FPS=24
def env(path):
    raw=subprocess.run(['ffmpeg','-v','error','-i',path,'-ac','1','-ar','12000','-f','f32le','-'],capture_output=True).stdout;x=np.abs(np.frombuffer(raw,np.float32));k=12000//FPS;x=np.pad(x,(0,-len(x)%k)).reshape(-1,k);e=np.sqrt((x**2).mean(1));return np.clip(e/(np.percentile(e,92)+1e-6),0,1.25)
def talk(h,l,amp,seed):
    """mouth from the real voice if there is one, otherwise from the text rhythm"""
    r=np.random.default_rng(seed);a=l['at'];F0=round(a*FPS);h.key('open',.0,F0-2)
    if l.get('voice'):
        e=env(l['voice'])
        for i in range(0,len(e),2):h.key('open',float(amp*e[i:i+2].mean()**.8),F0+i);h.key('pucker',float(r.random()<.3)*.45*float(e[i]>.25),F0+i)
        end=F0+len(e)
    else:
        t=a;st=.165;end=round((a+l['dur']*.9)*FPS)
        for w in l['text'].split():
            for _ in range(max(1,round(len(w)/2.6))):
                if t>a+l['dur']*.88:break
                v=amp*r.uniform(.6,1.1);h.key('open',v,(t+st*.45)*FPS);h.key('pucker',float(r.random()<.3)*.45,(t+st*.45)*FPS);h.key('open',v*.18,(t+st)*FPS);t+=st
            if w[-1] in ',.।?!…':t+=.18
        end=max(end,round(t*FPS)+1)
    h.key('open',.03,end+2);h.key('pucker',0,end+2)
def sway(h,F,amp,seed):
    r=np.random.default_rng(seed);B_=('neck01','head','spine02');p=r.random((3,3))*6;q0={b:h.rig.pose.bones[b].rotation_quaternion.copy() for b in B_}
    for f in range(0,F+5,4):
        for b,q in zip(B_,p):
            x=h.rig.pose.bones[b];x.rotation_mode='QUATERNION';x.rotation_quaternion=q0[b]
            for ax,ph,k in zip(((1,0,0),(0,1,0),(0,0,1)),q,(.8,.6,1.)):h.rot(b,ax,amp*k*math.sin(f/FPS*2.1+ph))
            x.keyframe_insert('rotation_quaternion',frame=f)
def tracks(h,w,F):
    """w: actor block. every track is [[seconds,value...],...]"""
    for k,v in w.get('expr',{}).items():
        for t,x in(v if isinstance(v,list) else [[0,v]]):h.key(k,x,t*FPS)
    for t,y,p in w.get('look',[]):h.look(y,p,t*FPS)
    for t,a in w.get('turn',[]):h.rot('neck02',(0,0,1),a,t*FPS,True)
    if w.get('tilt'):h.rot('neck03',(0,1,0),w['tilt'])
    if w.get('nod'):h.rot('neck03',(1,0,0),w['nod'])
    for t in w.get('blink',[]):h.key('blink',0,t*FPS-3);h.key('blink',1,t*FPS);h.key('blink',0,t*FPS+3)
    gesture(h,w.get('gesture'),F)
def gesture(h,g,F):
    if not g:return
    g=[[0,g]] if isinstance(g,str) else g;bones={b for v in GEST.values() for b,_,_ in v};q0={b:h.rig.pose.bones[b].rotation_quaternion.copy() for b in bones}
    last=None
    for t,n in g:
        for f,name in(((t*FPS-1,last),(t*FPS+12,n)) if last and t>0 else ((t*FPS,n),)):
            if name=='wave':
                for i in range(int((F-f)/8)+1):
                    pose(h,q0,GEST['raise']+[('lowerarm01.L',(0,1,0),-75 if i%2 else -32)],f+i*8)
            else:pose(h,q0,GEST[name],f)
        last=n if n!='wave' else 'raise'
def pose(h,q0,G,f):
    for b,q in q0.items():h.rig.pose.bones[b].rotation_mode='QUATERNION';h.rig.pose.bones[b].rotation_quaternion=q
    for b,ax,a in G:h.rot(b,ax,a)
    for b in q0:h.rig.pose.bones[b].keyframe_insert('rotation_quaternion',frame=f)
def vis(h,shadow=None,camera=None):
    for o in h.col.objects:
        if shadow is not None:o.visible_shadow=shadow
        if camera is not None:o.visible_camera=o.visible_diffuse=o.visible_glossy=o.visible_transmission=camera
def camkey(l,t,lens,f,roll=0):
    s=bpy.context.scene;o=s.camera;o.data.lens=lens;o.location=l;o.rotation_euler=((Vector(t)-Vector(l)).to_track_quat('-Z','Y').to_matrix()@Matrix.Rotation(math.radians(roll),3,'Z')).to_euler('XYZ',o.rotation_euler);o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_euler',frame=f)
def build(ep,s):
    sc=bpy.context.scene;sc.render.fps=FPS;F=max(1,round(s['dur']*FPS));sc.frame_end=F;tall=ep.get('aspect','16:9')=='9:16'
    c=bpy.data.cameras.new('c');co=bpy.data.objects.new('c',c);sc.collection.objects.link(co);sc.camera=co
    fr=s.get('frame','close');st=s.get('set','village');high=fr in('wide','ground')
    if st=='village':sets.village(not high)
    elif st=='road':sets.road()
    else:sets.room(s.get('door'));sets.chowki(s['table'],FPS,F) if s.get('table') else None
    if s.get('board'):b=s['board'];sets.board(b['lines'],tuple(b.get('at',(1.7,2.2))),b.get('face',0));bx,by=b.get('at',(1.7,2.2));light((bx-.5,by-1.7,2.3),26,(1.,.72,.42),r=.2)
    H={};W=s.get('who',[])
    for i,w in enumerate(W):
        h=person(w['id'],ep['cast'][w['id']]);H[w['id']]=h;x,y=w.get('at',(0,0));h.place((x,y,-w.get('sink',0)),w.get('face',0));h.sink=w.get('sink',0);sway(h,F,w.get('sway',1.),i+3);tracks(h,w,F)
        if w.get('shadow') is False or ep['cast'][w['id']].get('no_shadow'):vis(h,shadow=False)
        if w.get('shadow_gesture'):   # the shadow acts on its own: an unseen double casts it
            vis(h,shadow=False);g=person(w['id']+'_shadow',ep['cast'][w['id']]);g.place((x,y,0),w.get('face',0));gesture(g,w['shadow_gesture'],F);vis(g,shadow=True,camera=False)
        for j,l in enumerate(s.get('lines',[])):
            if l.get('who')==w['id']and not l.get('narration'):talk(h,l,w.get('mouth',.5),i*10+j)
    bpy.context.view_layer.update()
    m=H[s.get('on',W[0]['id'])] if W else None
    def P(v):return m.rig.matrix_world@Vector(v)
    # camera presets are relative to the character in focus: d = the way it faces, r = its left
    if m:
        E=P((m.E[0]+m.E[1])/2);M3=m.rig.matrix_world.to_3x3();d=M3@Vector((0,-1,0));r=M3@Vector((1,0,0));up=Vector((0,0,1));sd=s.get('side',.09);hs=min(1.,((E.z+m.sink)/1.55))**.6
        K={'extreme':(.86,.60,-.040,-.030,70),'close':(1.40,1.12,-.075,-.055,62),'medium':(2.5,2.1,-.28,-.25,50),'full':(5.0,4.5,-.72,-.70,42)}
    if s.get('cam'):
        for t,l,a in s['cam']['keys']:camkey(l,a,s['cam'].get('lens',36),t*FPS)
    elif fr in K if m else False:
        a,b,ta,tb,lens=K[fr];lens*=.80 if tall else 1
        for f,q,z in((0,a,ta),(F,b,tb)):
            q*=hs;camkey(E+d*q+r*sd*q+up*(.02 if fr!='full' else .1),E+up*z*hs,lens,f,s.get('roll',0))
    elif fr=='over':  # over the shoulder of who[1] towards the focus character
        o=H[next(w['id'] for w in W if H[w['id']] is not m)];q=o.rig.matrix_world@Vector((o.E[0]+o.E[1])/2);v=(E-q).normalized();n=v.cross(up)
        for f,k in((0,1.15),(F,.95)):camkey(q-v*k+n*.52+up*.12,E+up*-.10,46,f)
    elif fr=='ground':  # looks down on the ground so a shadow reads clearly; shadow falls along -y
        x,y=W[0].get('at',(0,0))
        for f,l,a in((0,(3.7,-1.9,3.15),(-.1,-1.15,.42)),(F,(3.2,-1.75,2.85),(-.1,-1.25,.42))):camkey((l[0]+x,l[1]+y+(.35 if tall else 0),l[2]),(a[0]+x,a[1]+y+(.12 if tall else 0),a[2]),18 if tall else 30,f)
    else:
        for f,l,a in((0,(.35,-6.2,3.35),(-.05,.55,.62)),(F,(.15,-5.,3.05),(-.05,.55,.60))):camkey(l,a,28 if tall else 36,f)
    tight=fr in('extreme','close','medium','over')
    if tight:
        c.dof.use_dof=True;c.dof.aperture_fstop={'extreme':3.6,'close':3.6}.get(fr,2.8);e=bpy.data.objects.new('focus',None);sc.collection.objects.link(e);e.location=E+d*.012;c.dof.focus_object=e
        q=1 if s.get('key','right')=='right' else -1;k=s.get('key_power',1.75 if st=='room' else 1.)*(33 if m.spec.get('head')=='shawl' else 27);cold=st=='road'
        light(E+d*1.25+r*.62*q-up*.18,k*(.55 if cold else 1),(1,.46,.17) if not cold else (.62,.76,1.),r=.28);light(E-d*.8-r*1.1*q+up*.45,30,(.30,.50,1),t='AREA',tgt=E,size=.6);light(E+d*1.5-r*.7*q+up*.1,7,(.45,.6,1),t='AREA',tgt=E,size=.8)
        ex=s.get('extras',0 if st!='village' else 3)
        away=(E-Vector(co.location)).normalized();sidev=away.cross(up)
        for i in range(ex):
            o=extra(i+s.get('extra_seed',0));p=E+away*(4.2+1.5*i)+sidev*([-1.7,1.15,-.8,2.1][i%4]);o.place((p.x,p.y,0),math.degrees(math.atan2(-away.x,away.y))+random.Random(i).uniform(-12,12));vis(o,shadow=s.get('extras_shadow',True));sway(o,F,.5,i)
        if st=='village':
            for i,(a_,b_) in enumerate(((2.3,4.8),(-2.9,8.4))):p=E+away*b_+sidev*a_;fire(p.x,p.y,1.1,210,F)
        if st=='village':embers(36,(E.x-1.5,E.y-1.,.9),(E.x+1.5,E.y+4,2.2),F)
    else:
        for i,(x,y,r_) in enumerate([(-1.75,1.6,48),(1.8,1.9,-48),(-2.6,.1,62),(2.55,.35,-64),(-1.2,3.,22),(1.3,3.3,-22)][:s.get('extras',6 if fr=='wide' and st=='village' else 0)]):
            o=extra(i);o.place((x,y,0),r_);vis(o,shadow=s.get('extras_shadow',True));sway(o,F,.4,i)
        if st=='village':
            if fr=='wide':fire(1.,5.9,1.6,350,F);fire(-4.2,9.5,1.,200,F)
            light((.2,3.9,4.1) if fr=='ground' else (.35,5.4,2.75),5200 if fr=='ground' else 4200,(1.,.40,.12),r=.05)
        if fr=='full' and m:q_=1;light(E+d*1.9+r*1.1+up*.25,150,(1.,.55,.25) if st=='village' else (.6,.76,1.),r=.3)
        if st=='room':light((-.5,-.9,1.9),s.get('lamp',115),(1.,.50,.20),r=.12);light((1.6,2.4,2.3),40,(1.,.42,.13),r=.08)
        if st=='road':light((.3,5.5,2.6),1500,(.55,.72,1.),r=.12)
        light((3,-5,4),45,(.35,.5,1),t='AREA',tgt=(0,0,.5),size=2.);light((2.6,-2.6,1.8),50 if st!='road' else 20,(1,.47,.18) if st!='road' else (.6,.75,1),r=.4).data.use_shadow=False
        if st=='village':embers(45,(-3,-2,.3),(3,5,2.5),F,3,.009)
    for w in W:
        if w.get('breath'):t=w['breath'] if isinstance(w['breath'],list) else [0,s['dur']];sets.breath(H[w['id']],t[0],t[1],FPS,.55,side=q if tight else .9)
    if st=='room':import ghar;ghar.add(ep,s,H,F,os.environ.get('EPDIR','.'))
    return F
def setup(ep,still=False):
    s=bpy.context.scene;s.render.engine='CYCLES';c=s.cycles;fast=not hd(ep);c.samples=ep.get('samples',4 if ep.get('mode')=='turbo' else 6 if fast else 10);c.use_denoising=True;c.denoising_quality='BALANCED' if fast else 'HIGH';c.use_adaptive_sampling=False;c.max_bounces=1 if fast else 2;c.diffuse_bounces=0 if fast else 1;c.glossy_bounces=1;c.transparent_max_bounces=14;c.use_light_tree=False;c.caustics_reflective=c.caustics_refractive=False;c.sample_clamp_indirect=4
    for m in bpy.data.materials:
        if m.name.split('.')[0] in('bulb','ember','flame','win','breath','lflame','moonwin'):m.cycles.emission_sampling='NONE'
    if fast:
        for m in bpy.data.materials:
            for n in m.node_tree.nodes:
                if n.type=='BSDF_PRINCIPLED' and 'skin' not in m.name:n.inputs['Subsurface Weight'].default_value=0
    w,h=size(ep);s.render.use_persistent_data=True;s.render.resolution_x=w;s.render.resolution_y=h;s.render.image_settings.file_format='PNG';s.view_settings.look='None'
