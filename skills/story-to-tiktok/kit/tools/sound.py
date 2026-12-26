"""sound.py <part> : voice + a living background per place + action sounds + end card -> work/<part>/mix.wav
Reads work/<part>_meta.json, which film.mjs writes: run film.mjs (even one frame) after changing sounds in web/<part>.js."""
import sys,os,json,zlib;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np;from media import SR,read,write,gated,dB;import sounds as S,fx as H,mix as M;from script import PR
ep=sys.argv[1];m=json.load(open(f'work/{ep}_meta.json',encoding='utf8'));D=json.load(open(f'web/{ep}_time.json',encoding='utf8'));V=f'work/{ep}/voice.wav';N=int(round(m['end']*SR));os.makedirs(f'work/{ep}',exist_ok=True)
if os.path.exists(V) and '--fake' not in sys.argv:v=read(V)
else:v=np.zeros((2,N));print('no voice: levels are only a guess')
v=np.pad(v,((0,0),(0,max(0,N-v.shape[1]))))[:,:N];cut=int((m['end']-m['black'])*SR);ref=gated(v) or .1;peak=max(.3,np.abs(v).max());sh=m['shots'];GA={'winter':1.7,'room':.85,'hall':.8,'night':1.25,'pipes':.9,'none':.25,'car':.8,'dorm':.8,**PR.get('ambience',{})}
bad={s.get('amb') for s in sh}-set(H.AMB)-set(S.AMB);assert not bad,f'unknown amb {bad}; known: {sorted(set(H.AMB)|set(S.AMB))}'
bed=np.zeros((2,N));f=int(.07*SR)
for n in dict.fromkeys(s['amb'] for s in sh):
    S.seed(zlib.crc32((ep+n).encode())%99991);y=H.pad(H.AMB[n](m['end']+.1) if n in H.AMB else S.ambience(n,m['end']+.1),N);y=S.spectrum(y,[(18,-40),(45,-6),(90,0),(24000,0)]);b=np.sort(np.abs(y).max(0)[::50])[int(N/50*.985)];y*=ref*1.15*GA.get(n,.9)/(b+1e-9);g=np.zeros(N)
    for s in sh:
        if s['amb']==n:g[int(s['a']*SR):int(s['b']*SR)]=1
    c=np.cumsum(np.pad(g,(f,f),mode='edge'));bed+=y*((c[2*f:]-c[:-2*f])/(2*f))[:N]
Q=[(s['a']+q[1],q) for s in sh for q in s['snd']]
for a,b,st in PR['parts'].get(ep,{}).get('pulse',[]):t0,t1=[next(l['a'] for l in D['lines'] if l['id']==k) for k in(a,b)];Q+=[(t,['pulse',0,-2+2*(j%2==0)]) for j,t in enumerate(np.arange(t0,t1,st))]
miss={q[0] for _,q in Q}-set(H.FX);assert not miss,f'unknown sound {miss}; known: {sorted(H.FX)}'
def put(o,t,q,j):
    a=q[3] if len(q)>3 and q[3] else {};a=a if 'args' in a or set(a)<={'pan','dist'} else {'args':a};y,sp,di=H.fx(q[0],j,a.get('args',{}),a.get('dist'));y=y if y.ndim==2 else S.place(y,sp,di,a.get('pan',0));y=y/(np.abs(y).max()+1e-9)*.42*peak*10**(q[2]/20);i=max(0,int(t*SR));e=min(N,i+y.shape[1]);o[:,i:e]+=y[:,:max(0,e-i)]
fx=np.zeros((2,N))
for j,(t,q) in enumerate(Q):put(fx,t,q,j)
top=1.05*peak;fx=np.where(np.abs(fx)>top*.6,np.sign(fx)*(top*.6+top*.4*np.tanh((np.abs(fx)-top*.6)/(top*.4))),fx)
sp=[[int(l['a']*30),int(l['b']*30)] for l in D['lines']];g=M.clear(v,bed+fx,sp,N,want=7,most=9) if np.abs(v).max()>0 else 1.;o=(bed+fx)*g;o[:,cut:]=0;k=int(.012*SR);o[:,cut-k:cut]*=np.linspace(1,0,k)
if m.get('card'):
    for j,q in enumerate(PR.get('cardSounds',[])):put(o,m['card']+q[1],[q[0],0,*q[2:]],900+j)
y=v+o;y[:,-int(.05*SR):]*=np.linspace(1,0,int(.05*SR));pk=np.abs(y).max();y*=min(1,.95/pk);write(f'work/{ep}/mix.wav',y)
F=lambda x:np.sqrt((np.abs(np.fft.rfft(x)[(lambda q:(q>300)&(q<3400))(np.fft.rfftfreq(len(x),1/SR))])**2).sum())+1e-9;R=[(l['id'],round(dB(F(v[0,int(l['a']*SR):int(l['b']*SR)])/F(o.mean(0)[int(l['a']*SR):int(l['b']*SR)])))) for l in D['lines']]
print(ep,len(Q),'sounds | voice above everything else, dB:',R,'| too close:',[r for r in R if r[1]<8] or 'none')
