"""Fills in shot and caption timing. Voice files, when given, decide the timing; otherwise text length does."""
import os,subprocess
def secs(p):return float(subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',p],capture_output=True,text=True,check=True).stdout)
def resolve(ep,root):
    for s in ep['shots']:
        t=s.get('lead',.15)
        for l in s.get('lines',[]):
            v=l.get('voice')
            if v:
                v=l['voice']=v if os.path.isabs(v) else os.path.join(root,v)
                if not os.path.exists(v):raise SystemExit(f'voice file missing: {v}')
            d=secs(v) if v else l.get('dur') or max(.7,len(l['text'])*.062+.25)
            l['at']=l.get('at',round(t,3));l['dur']=round(d,3);t=l['at']+d+l.get('gap',.12)
        need=t+s.get('tail',.25);s['dur']=round(max(s.get('dur',0),need if s.get('lines') else s.get('dur',2.)),3)
    return ep
def hd(ep):return ep.get('mode','fast')=='hd'
def step(ep):
    """render every n-th frame of 24 fps; the ones between are made by optical flow"""
    return 1 if ep.get('smooth')==24 else 2 if hd(ep) else 3
def size(ep):
    tall=ep.get('aspect','16:9')=='9:16';w,h=ep.get('size') or ([896,504] if hd(ep) else [512,288] if ep.get('mode')=='turbo' else [800,450]);return (min(w,h),max(w,h)) if tall else (w,h)
