"""python3 post.py episode.json  -> out/<name>.mp4 : in-between frames, grade, captions, title, voice, sound."""
import numpy as np,cv2,glob,subprocess,math,sys,os,json
from PIL import Image,ImageDraw,ImageFont,ImageFilter
from scipy.io import wavfile
from scipy.signal import butter,sosfilt,fftconvolve
from timing import resolve,step
HERE=os.path.dirname(os.path.abspath(__file__));FD=os.path.join(HERE,'..','assets','fonts','');FPS=24;SR=48000
path=os.path.abspath(sys.argv[1]);root=os.path.dirname(path);ep=resolve(json.load(open(path,encoding='utf8')),root);out=os.path.join(root,'out')
tall=ep.get('aspect','16:9')=='9:16';W,H=(1080,1920) if tall else (1920,1080);TT=ep.get('title_time',1.8) if ep.get('title') else 0
COL={'white':(255,255,255),'orange':(255,190,84),'yellow':(255,222,90),'blue':(140,200,255),'red':(255,112,96),'green':(170,240,150),'teal':(120,232,214),'pink':(255,178,196),'purple':(206,178,255)}
def col(l):
    c='white' if l.get('narration') or not l.get('who') else ep['cast'][l['who']].get('caption','white');return tuple(COL.get(c,c) if isinstance(c,str) else c)
def layout(parts,size,wt,maxw):
    while True:
        f=ImageFont.truetype(FD+wt,size,layout_engine=ImageFont.Layout.RAQM);d=ImageDraw.Draw(Image.new('L',(8,8)));rows=[[]];x=0
        for t,c in parts:
            for w in t.split():
                k=d.textlength(w+' ',font=f)
                if x+k>maxw and rows[-1]:rows.append([]);x=0
                rows[-1].append((w,c,k));x+=k
        if all(sum(k for *_,k in r)<=maxw*1.02 for r in rows) and len(rows)<=3:return f,rows
        size-=4
def txt(parts,size,wt='NotoSansDevanagari_700Bold.ttf',base=None,stroke=7,glow=0):
    f,rows=layout(parts,size,wt,W*(.86 if tall else .80));lh=f.size*1.42;y0=(base or H*.90)-lh*len(rows);im=Image.new('RGBA',(W,H),(0,0,0,0))
    def draw(im,st):
        d=ImageDraw.Draw(im)
        for i,r in enumerate(rows):
            sp=d.textlength(' ',font=f);x=(W-(sum(k for *_,k in r)-sp))/2
            for w,c,k in r:d.text((x,y0+i*lh),w,font=f,fill=(*c,255),**({'stroke_width':stroke,'stroke_fill':(8,6,8,235)} if st else {}));x+=k
    if glow:draw(im,False);im=im.filter(ImageFilter.GaussianBlur(glow))
    draw(im,True);return np.asarray(im).astype(np.float32)/255
def over(a,b,al=1.):m=b[...,3:]*al;return a*(1-m)+b[...,:3]*m
yy,xx=np.mgrid[0:H,0:W];vig=(1-.42*np.clip((((xx-W/2)/(W/2))**2+((yy-H/2)/(H/2))**2)/2,0,1)**1.3)[...,None].astype(np.float32)
rng=np.random.default_rng(1);GR=[cv2.resize(rng.normal(size=(H//2+8,W//2+8)).astype(np.float32),(W+16,H+16))[:H,:W,None] for _ in range(7)]
def grade(im,n):
    x=np.clip(cv2.resize(im,(W,H),interpolation=cv2.INTER_LANCZOS4).astype(np.float32)[...,::-1]/255,0,1);x=np.clip(x+.45*(x-cv2.GaussianBlur(x,(0,0),2.2)),0,1)
    s=cv2.resize(np.clip(x-.62,0,1),(W//4,H//4));x=x+.75*cv2.resize(cv2.GaussianBlur(s,(0,0),9)+.7*cv2.GaussianBlur(s,(0,0),30),(W,H))
    x=np.clip(x,0,None)**(.88/ep.get('brightness',1.));l=x.mean(-1,keepdims=True);x=l+(x-l)*1.12;x=x+(1-np.clip(l,0,1))**3*np.array([-.004,.002,.014],np.float32);x=np.clip(x,0,None);x=np.where(x>.8,.8+.2*np.tanh((x-.8)/.2),x)
    return np.clip(x*vig+GR[n%7]*.014,0,1)
def video(o):
    p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-c:v','libx264','-crf','20','-preset','medium','-maxrate','10M','-bufsize','20M','-pix_fmt','yuv420p',o],stdin=subprocess.PIPE);put=lambda x:p.stdin.write((np.clip(x,0,1)*255).astype(np.uint8).tobytes())
    dis=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM);n=0;last=np.zeros((H,W,3),np.float32);st=step(ep)
    for s in ep['shots']:
        N=max(1,round(s['dur']*FPS));need=[f"{out}/frames/{s['id']}/{f:04d}.png" for f in range(0,N,st)];miss=[q for q in need if not os.path.exists(q)]
        if miss:raise SystemExit(f"shot {s['id']}: {len(miss)} frames not rendered yet - run render.py video again")
        I=[cv2.imread(q) for q in need];caps=[(l['at'],l['at']+l['dur']+.08,txt([(l['text'],col(l))],64 if tall else 58,base=H*(.80 if tall else .925))) for l in s.get('lines',[])]
        big=[(b[0],b[1],txt([(b[2],COL['red'])],150,'NotoSansDevanagari_900Black.ttf',base=H*.24,stroke=9)) for b in s.get('big',[])]
        flow=None
        for f in range(N):
            k=f//st;im=I[min(k,len(I)-1)]
            if f%st and k+1<len(I):
                a,b=I[k],I[k+1]
                if f%st==1 or flow is None:ga,gb=[cv2.cvtColor(q,cv2.COLOR_BGR2GRAY) for q in(a,b)];h,w=ga.shape;flow=(dis.calc(ga,gb,None),dis.calc(gb,ga,None));gx,gy=np.meshgrid(np.arange(w,dtype=np.float32),np.arange(h,dtype=np.float32))
                u=(f%st)/st;fl,fb=flow;im=cv2.addWeighted(cv2.remap(a,gx-u*fl[...,0],gy-u*fl[...,1],1,borderMode=cv2.BORDER_REPLICATE),1-u,cv2.remap(b,gx-(1-u)*fb[...,0],gy-(1-u)*fb[...,1],1,borderMode=cv2.BORDER_REPLICATE),u,0)
            x=grade(im,n);t=f/FPS;last=x
            for a,b,c in caps+big:
                if a<=t<b:x=over(x,c,min(1,(t-a)/.08+.4))
            put(x);n+=1
    if TT:
        bg=cv2.GaussianBlur(last,(0,0),14)*.22;T1=txt([(t,COL.get(c,(255,255,255)) if c!='red' else (255,38,26)) for t,c in ep['title']],150,'NotoSansDevanagari_900Black.ttf',base=H*.58,stroke=6,glow=26);T2=txt([(ep['part'],(240,176,60))],64,base=H*.70,stroke=4) if ep.get('part') else None
        for f in range(round(TT*FPS)):
            t=f/FPS;x=over(bg.copy(),T1,(1 if t>.3 or f in(1,2,5) else .15)*min(1,(TT-t)/.25))
            if T2 is not None:x=over(x,T2,min(1,max(0,(t-.45)/.25))*min(1,(TT-t)/.25))
            put(x+GR[n%7]*.014);n+=1
    p.stdin.close();p.wait()
def pcm(q):r=subprocess.run(['ffmpeg','-v','error','-i',q,'-ac','1','-ar',str(SR),'-f','f32le','-'],capture_output=True,check=True).stdout;return np.frombuffer(r,np.float32).astype(float)
def audio(o):
    D=[max(1,round(s['dur']*FPS))/FPS for s in ep['shots']];L=sum(D)+TT;n=int(L*SR);t=np.arange(n)/SR;r=np.random.default_rng(3);S=np.r_[0,np.cumsum(D)];M=np.zeros((n,2));V=np.zeros(n)
    bp=lambda x,a,b,k=2:sosfilt(butter(k,[a,b],'band',fs=SR,output='sos'),x);lp=lambda x,a:sosfilt(butter(2,a,fs=SR,output='sos'),x)
    def add(x,at,g=1,pan=0):
        i=max(0,int(at*SR))
        if i<n:x=x[:n-i]*g;M[i:i+len(x),0]+=x*math.cos((pan+1)*math.pi/4)*1.414;M[i:i+len(x),1]+=x*math.sin((pan+1)*math.pi/4)*1.414
    for ch in(0,1):w=bp(r.normal(size=n),180,900);w/=w.std();M[:,ch]+=w*.022*(1+.6*np.sin(2*np.pi*.17*t+ch)+.3*np.sin(2*np.pi*.43*t+2*ch))
    if ep.get('music'):
        q=ep['music'] if os.path.isabs(ep['music']) else os.path.join(root,ep['music']);x=pcm(q);x=np.tile(x,n//len(x)+1)[:n];M+=(x/(abs(x).max()+1e-9)*.20)[:,None]
    else:M+=(sum(np.sin(2*np.pi*f*t+.5*np.sin(2*np.pi*.11*t*k))*a for k,(f,a) in enumerate([(49,.5),(51.9,.4),(73.6,.22),(98.7,.12)],1))*.07*np.clip(t/1.5,0,1))[:,None]
    x=np.zeros(n)
    for s,a,d in zip(ep['shots'],S,D):
        if s.get('set','village')=='road':continue
        for i in r.integers(int(a*SR),max(int(a*SR)+1,int((a+d)*SR)-3000),int(d*16)):
            k=int(r.integers(60,700));k=min(k,n-i);x[i:i+k]+=r.normal(size=k)*np.exp(-np.arange(k)/(k/5))*r.random()**2
    M+=(bp(x,900,7000)*.16)[:,None]
    def hit(f0=95,f1=34,d=1.3):q=np.arange(int(d*SR))/SR;return np.sin(2*np.pi*np.cumsum(f1+(f0-f1)*np.exp(-q*16))/SR)*np.exp(-q*3.4)+lp(r.normal(size=len(q)),1400)*np.exp(-q*34)*.9
    def whoosh(d=.45):q=np.linspace(0,1,int(d*SR));x=bp(r.normal(size=len(q)),350,3200);return x/x.std()*np.sin(np.pi*q**1.7)**2*.3
    def riser(d=2.,f=392):q=np.arange(int(d*SR))/SR;x=sum(np.sign(np.sin(2*np.pi*f*k*q*(1+.0025*np.sin(2*np.pi*(6+k)*q))))*.3 for k in(1,1.06,1.5,1.59));return lp(bp(x,300,3800),3200)*(q/d)**2.2
    def heart(d=2.4):
        x=np.zeros(int(d*SR)+SR)
        for k in range(int(d/.62)):
            for a,g in((0,.42),(.19,.28)):h=hit(70,42,.4);i=int((k*.62+a)*SR);x[i:i+len(h)]+=h*g
        return x
    def breathe(d=2.4):q=np.arange(int(d*SR))/SR;x=bp(r.normal(size=len(q)),500,2600);return x/x.std()*np.clip(np.sin(2*np.pi*.62*q),0,1)**2*.03
    def dhol(d=4.):
        y=np.zeros(int(d*SR)+SR)
        for b in range(int(d/.27)):
            if b%8 in(0,2,3,5,6):lo=b%8 in(0,3,6);q=np.arange(int(.35*SR))/SR;z=np.sin(2*np.pi*np.cumsum((78 if lo else 210)+(50 if lo else 60)*np.exp(-q*30))/SR)*np.exp(-q*(11 if lo else 22));i=int(b*.27*SR);y[i:i+len(z)]+=z
        y=lp(y,650);ir=r.normal(size=int(1.1*SR))*np.exp(-np.arange(int(1.1*SR))/SR*5);w=fftconvolve(y,ir)[:len(y)];return y*.12+w/(abs(w).max()+1e-9)*.12
    def bell(d=2.2):q=np.arange(int(d*SR))/SR;return sum(np.sin(2*np.pi*f*q)*a*np.exp(-q*k) for f,a,k in((880,.2,2.2),(2093,.1,3.5),(2637,.06,5)))
    def knock(k=3):
        x=np.zeros(int((k*.42+.6)*SR));ir=r.normal(size=int(.5*SR))*np.exp(-np.arange(int(.5*SR))/SR*9)
        for i in range(int(k)):q=np.arange(int(.22*SR))/SR;z=(np.sin(2*np.pi*(118+40*np.exp(-q*60))*q)*np.exp(-q*26)+bp(r.normal(size=len(q)),250,1500)*np.exp(-q*60)*1.2);j=int(i*.42*SR);x[j:j+len(z)]+=z
        w=fftconvolve(x,ir)[:len(x)];return x*.8+w/(abs(w).max()+1e-9)*.22
    def clang(d=1.4):q=np.arange(int(d*SR))/SR;return sum(np.sin(2*np.pi*f*q)*a*np.exp(-q*k) for f,a,k in((610,.16,4),(1470,.14,5),(2310,.10,7),(3380,.06,10)))
    X=dict(knock=knock,clang=clang,hit=hit,whoosh=whoosh,riser=riser,heart=heart,breath=breathe,dhol=dhol,bell=bell);G=dict(knock=.95,clang=.8,hit=.85,whoosh=.45,riser=.14,heart=1.,breath=1.,dhol=1.,bell=.6)
    for i,(s,a) in enumerate(zip(ep['shots'],S)):
        if i:add(whoosh(),a-.22,.30,(-1)**i*.3)
        for e in s.get('sfx',[]):add(X[e[0]](*e[2:3]),a+e[1],G[e[0]])
        for l in s.get('lines',[]):
            if l.get('voice'):v=pcm(l['voice']);v=v/(np.sqrt((v[abs(v)>.02*abs(v).max()]**2).mean())+1e-9)*.13;j=int((a+l['at'])*SR);v=v[:max(0,n-j)];V[j:j+len(v)]+=v
    if TT:add(whoosh(.6),L-TT-.4,.5);add(hit(140,26,1.8),L-TT,1.1)
    e=lp(abs(V),6);M*=(1-.55*np.clip(e/.05,0,1))[:,None];M=np.tanh(M*1.4)*.62+V[:,None];M*=np.clip((L-t)/.35,0,1)[:,None];M/=max(1e-6,abs(M).max())/.88;wavfile.write(o,SR,(M*32767).astype(np.int16))
os.makedirs(out,exist_ok=True);a,v=out+'/_a.wav',out+'/_v.mp4';o=f"{out}/{ep.get('name','video')}.mp4";audio(a);video(v)
subprocess.run(['ffmpeg','-v','error','-y','-i',v,'-i',a,'-c:v','copy','-af','loudnorm=I=-15:TP=-1.5:LRA=9','-ar','48000','-c:a','aac','-b:a','192k','-shortest','-movflags','+faststart',o],check=True)
ns=sum(max(1,round(s['dur']*FPS)) for s in ep['shots']);print('VIDEO',o,f'{(ns/FPS+TT):.1f}s',f'{W}x{H}','| voices:',sum(bool(l.get('voice')) for s in ep['shots'] for l in s.get('lines',[])),'/',sum(len(s.get('lines',[])) for s in ep['shots']))
