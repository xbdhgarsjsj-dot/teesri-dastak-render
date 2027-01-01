"""Render an episode.json shot by shot.
  python3 render.py episode.json plan             length, frames and time estimate, renders nothing
  python3 render.py episode.json still            one preview still per shot  -> out/stills/<shot>.png
  python3 render.py episode.json still s2 0.3     one still of s2 at 30% of the shot
  python3 render.py episode.json video --budget 540   render frames, stop cleanly after 540 s; run again to continue
Every shot renders in its own process so memory stays flat; finished frames are skipped."""
import sys,json,os,time,subprocess
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,HERE)
FPS=24
def load(p):
    from timing import resolve
    return resolve(json.load(open(p,encoding='utf8')),os.path.dirname(os.path.abspath(p)))
from timing import step
def frames(ep,s):return range(0,max(1,round(s['dur']*FPS)),step(ep))
def main():
    ap=sys.argv;path=os.path.abspath(ap[1]);mode=ap[2];ep=load(path);out=os.path.join(os.path.dirname(path),'out')
    if mode=='plan':
        L=sum(s['dur'] for s in ep['shots'])+(ep.get('title_time',1.8) if ep.get('title') else 0);m=ep.get('mode','fast');n=sum(len(frames(ep,s)) for s in ep['shots'])
        for s in ep['shots']:print(s['id'],s.get('frame','close'),f"{s['dur']:.1f}s",'|'.join(l['text'] for l in s.get('lines',[])))
        print(f"TOTAL {L:.1f}s  {ep.get('aspect','16:9')}  mode {m}  {n} frames  about {round((n*{'turbo':2.7,'fast':6.2,'hd':18}[m]+12*len(ep['shots'])+6*L)/60)} min on 2 cores");return
    if '--child' not in ap:
        budget=float(ap[ap.index('--budget')+1]) if '--budget' in ap else 1e9;t0=time.time();ids=[s['id'] for s in ep['shots']]
        sel=[a for a in ap[3:] if a in ids] or ids
        for i in sel:
            left=budget-(time.time()-t0)
            if left<45:break
            s=next(x for x in ep['shots'] if x['id']==i)
            if mode=='video' and all(os.path.exists(f'{out}/frames/{i}/{f:04d}.png') for f in frames(ep,s)):continue
            x=[a for a in ap[3:] if a.replace('.','',1).isdigit() and a!=(ap[ap.index('--budget')+1] if '--budget' in ap else None)]
            r=subprocess.run([sys.executable,__file__,path,mode,i,*(x[:1]),'--child','--left',str(left)],capture_output=True,text=True)
            for l in r.stdout.splitlines():
                if l.startswith(('SHOT','STILL')):print(l,flush=True)
            if r.returncode:print(r.stderr[-1800:]);sys.exit(1)
        if mode=='video':
            tot=sum(len(frames(ep,s)) for s in ep['shots']);done=sum(os.path.exists(f"{out}/frames/{s['id']}/{f:04d}.png") for s in ep['shots'] for f in frames(ep,s))
            print(f'DONE {done}/{tot} frames'+('' if done<tot else ' - all rendered, now run post.py'))
        return
    from stage import build,setup,bpy
    s=next(x for x in ep['shots'] if x['id']==ap[3]);left=float(ap[ap.index('--left')+1]);t0=time.time();F=build(ep,s);setup(ep,still=mode=='still');sc=bpy.context.scene
    if mode=='still':
        at=float(ap[4]) if ap[4][0].isdigit() else s.get('still',.6);os.makedirs(out+'/stills',exist_ok=True);sc.frame_set(int(F*at));sc.render.filepath=f"{out}/stills/{s['id']}.png";bpy.ops.render.render(write_still=True);print('STILL',sc.render.filepath);return
    os.makedirs(f"{out}/frames/{s['id']}",exist_ok=True);n=0;avg=20
    for f in frames(ep,s):
        p=f"{out}/frames/{s['id']}/{f:04d}.png"
        if os.path.exists(p):continue
        if time.time()-t0+avg*1.3>left:break
        t=time.time();sc.frame_set(f);sc.render.filepath=p;bpy.ops.render.render(write_still=True);avg=time.time()-t;n+=1
    print('SHOT',s['id'],f'{n} new frames, {avg:.0f}s per frame')
main()
