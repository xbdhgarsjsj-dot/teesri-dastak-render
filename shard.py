"""python3 shard.py I N : render part I (0-based) of N of all frames"""
import sys,os,subprocess
ROOT=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,ROOT+'/engine/scripts')
os.environ['EPDIR']=ROOT+'/proj'
import json
from timing import resolve,step
def load(p):return resolve(json.load(open(p,encoding='utf8')),os.path.dirname(p))
def frames(ep,s):return range(0,max(1,round(s['dur']*24)),step(ep))
ep=load(ROOT+'/proj/episode.json');todo=[(s['id'],f) for s in ep['shots'] for f in frames(ep,s)]
if sys.argv[1]=='shot':
    from stage import build,setup,bpy
    s=next(x for x in ep['shots'] if x['id']==sys.argv[2]);build(ep,s);setup(ep);sc=bpy.context.scene
    for f in map(int,sys.argv[3:]):
        sc.frame_set(f);sc.render.filepath=f"{ROOT}/proj/out/frames/{s['id']}/{f:04d}.png";bpy.ops.render.render(write_still=True)
else:
    i,n=int(sys.argv[1]),int(sys.argv[2]);mine=todo[len(todo)*i//n:len(todo)*(i+1)//n]
    for sid in dict.fromkeys(s for s,_ in mine):
        os.makedirs(f'{ROOT}/proj/out/frames/{sid}',exist_ok=True)
        subprocess.run([sys.executable,__file__,'shot',sid,*[str(f) for s,f in mine if s==sid]],check=True,stdout=subprocess.DEVNULL)
        print('done',sid,flush=True)
