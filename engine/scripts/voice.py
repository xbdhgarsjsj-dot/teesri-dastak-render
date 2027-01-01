"""Work with one long voiceover.
  python3 voice.py list full.mp3                      every spoken piece: start-end, length, median pitch in Hz
  python3 voice.py hear full.mp3 0-11.3 11.3-19.3     speech to text (Hindi) for these pieces
  python3 voice.py cut  full.mp3 voice/01.wav 0.10-2.62 voice/02.wav 2.92-5.10"""
import sys,os,subprocess,numpy as np
URL='https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/sherpa-onnx-whisper-medium.tar.bz2'
DIR=os.path.expanduser('~/.cache/desi3d');M=DIR+'/sherpa-onnx-whisper-medium/medium-';SR=16000
def load(p):return np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',p,'-ac','1','-ar',str(SR),'-f','f32le','-'],capture_output=True,check=True).stdout,np.float32).copy()
def rng(s):a,b=s.split('-');return float(a),float(b)
def pitch(x):
    f=[]
    for i in range(0,len(x)-800,320):
        w=x[i:i+800]*np.hanning(800);e=(w**2).sum()
        if e<1e-3:continue
        c=np.fft.irfft(abs(np.fft.rfft(w,2048))**2)[:260];c=c/c[0];k=36+int(np.argmax(c[36:230]))
        if c[k]>.45:f.append(SR/k)
    return f'{np.median(f):.0f}' if len(f)>3 else '-'
def pieces(y):
    n=len(y)//160;r=np.sqrt((y[:n*160].reshape(n,160)**2).mean(1));r=np.convolve(r,np.ones(3)/3,'same');s=r>r.max()*.016;i=0
    while i<n:
        j=i
        while j<n and s[j:j+14].any():j+=1
        if j-i>6:yield i/100,j/100
        i=max(j,i+1)
def main():
    mode,src=sys.argv[1:3]
    if mode=='list':
        y=load(src);print(f'length {len(y)/SR:.2f} s')
        for a,b in pieces(y):print(f'{a:.2f}-{b:.2f}  {b-a:.2f}s  {pitch(y[int(a*SR):int(b*SR)])} Hz')
    elif mode=='hear':
        try:import sherpa_onnx
        except ImportError:subprocess.run([sys.executable,'-m','pip','install','--break-system-packages','-q','sherpa-onnx'],check=True);import sherpa_onnx
        if not os.path.exists(M+'encoder.int8.onnx'):
            os.makedirs(DIR,exist_ok=True);t=DIR+'/m.tar.bz2'
            if subprocess.run(['curl','-fsSL','-o',t,URL]).returncode:raise SystemExit('MODEL_BLOCKED: speech model could not be downloaded; match the lines by length and pitch from "list"')
            subprocess.run(['tar','xjf',t,'-C',DIR,'--wildcards','*int8*','*tokens.txt'],check=True);os.remove(t)
        R=sherpa_onnx.OfflineRecognizer.from_whisper(encoder=M+'encoder.int8.onnx',decoder=M+'decoder.int8.onnx',tokens=M+'tokens.txt',language='hi',task='transcribe',num_threads=os.cpu_count() or 2);y=load(src)
        for q in sys.argv[3:]:
            a,b=rng(q);x=y[int(a*SR):int(b*SR)];x=x/(abs(x).max()+1e-9)*.9;s=R.create_stream()
            try:s.set_option('max_tokens_per_second','25')
            except Exception:pass
            s.accept_waveform(SR,x);R.decode_stream(s);print(q,s.result.text,flush=True)
    elif mode=='cut':
        for o,q in zip(sys.argv[3::2],sys.argv[4::2]):
            a,b=rng(q);os.makedirs(os.path.dirname(os.path.abspath(o)),exist_ok=True)
            subprocess.run(['ffmpeg','-v','error','-y','-ss',str(a),'-to',str(b),'-i',src,'-af',f'afade=t=in:d=0.02,afade=t=out:st={max(0,b-a-.05):.2f}:d=0.05','-ar','48000','-ac','1',o],check=True);print(o,f'{b-a:.2f}s')
main()
