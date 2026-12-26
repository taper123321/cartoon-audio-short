"""check.py <file.wav..> : recognised words with times -> work/heard_<name>.json, match with the script, pitch and pace of every line
voice/<part>_<take>.wav is compared with that part. Any other wav: check.py --as s1 file.wav. WHISPER_MODEL: size or folder (default small)."""
import sys,json,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np;from faster_whisper import WhisperModel;from media import read,SR;from script import PR,take,words,align,rows
A=sys.argv[1:];AS=None
if '--as' in A:i=A.index('--as');AS=A[i+1];del A[i:i+2]
m=WhisperModel(os.environ.get('WHISPER_MODEL','small'),device='cpu',compute_type='int8',cpu_threads=max(2,(os.cpu_count() or 4)//2));os.makedirs('work',exist_ok=True)
def f0(y):
    y=y[::4];sr=SR//4;o=[]
    for i in range(0,len(y)-1024,512):
        x=y[i:i+1024];x=x-x.mean()
        if np.sqrt((x**2).mean())<.01:continue
        r=np.fft.irfft(np.abs(np.fft.rfft(x,2048))**2)[:512];a,b=sr//400,sr//60;j=a+int(r[a:b].argmax())
        if r[j]>.45*r[0]:o.append(sr/j)
    return o
for p in A:
    n=os.path.splitext(os.path.basename(p))[0];R=rows(AS) if AS else take(*(lambda a,b:(a,a+'_'+b if '-' in a else b))(*n.rsplit('_',1)))[1];E=words(R)
    y=read(p,1)[0];x=np.interp(np.arange(0,len(y),3),np.arange(len(y)),np.convolve(y,np.ones(3)/3,'same')).astype(np.float32)
    s,_=m.transcribe(x,language=PR.get('lang'),beam_size=5,word_timestamps=True,condition_on_previous_text=False);H=[[w.word.strip(),round(float(w.start),2),round(float(w.end),2)] for q in s for w in q.words];json.dump(H,open(f'work/heard_{n}.json','w',encoding='utf8'),ensure_ascii=False)
    M,r,bad=align(E,H);print(f'{n}: {len(y)/SR:.1f} s, words match {r*100:.1f}% | differences:',bad);Z={}
    for q in R:
        T=[t for t,e in zip(M,E) if e[1]==q[0]];K=[t for t in T if t]
        if not K:print(' ',q[0],'MISSING');continue
        a,b=K[0][0],K[-1][1];f=f0(y[int(a*SR):int(b*SR)]);Z.setdefault(q[1],[]).extend(f);print(' ',q[0],q[1],f'{a:.1f}-{b:.1f}',f'{len(T)/max(.2,b-a):.1f} w/s',f'{np.median(f):.0f} Hz ({np.percentile(f,10):.0f}..{np.percentile(f,90):.0f})' if f else '-',f'{len(T)-len(K)} words missing' if len(K)<len(T) else '',flush=True)
    for k,f in Z.items():
        if len(f)>9:s=12*np.log2(np.percentile(f,90)/np.percentile(f,10));print(f'  role {k}: {np.median(f):.0f} Hz, moves {s:.1f} semitones',('-> FLAT, take another seed' if s<3 else '-> lively' if s>5 else '-> calm'))
