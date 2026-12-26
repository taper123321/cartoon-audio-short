"""assemble.py <part> [--fake] : takes -> work/<part>/voice.wav and web/<part>_time.json (time of every word)
script/<part>.tune.json: takes {def: take, role or line id: take}; gap {id: pause after the line, "id~": longest pause inside it}; rate / tempo / gain {role or id}.
rate moves speed and pitch together, tempo only speed. --fake: rough timing with no voice, for drawing first."""
import sys,os,json;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np;from media import SR,read,write,gated,run;from script import *
ep=sys.argv[1];FAKE='--fake' in sys.argv;U=J(f'script/{ep}.tune.json');TK,GAP=U.get('takes',{}),U.get('gap',{});KEEP=U.get('keep',.1);TAIL=PR['parts'].get(ep,{}).get('tail',1.7);L=[]
val=lambda k,i,r,d:U.get(k,{}).get(i,ROLES[r].get(k,d))
for i,w,d,t in rows(ep):
    k=False;T=[]
    for q in t.split():on=k or q.startswith('*');k=(k!=(q.count('*')%2==1));T.append([q.replace('*',''),on])
    L.append((i,w,T))
def env(y,h=.005): n=int(SR*h);return np.sqrt(np.array([(y[i:i+n]**2).mean() for i in range(0,len(y)-n,n)])+1e-12)
C={}
def load(s):
    if s not in C:
        n,R=take(ep,s);E=words(R);H=J(f'work/heard_{n}.json',[])
        if not H:raise SystemExit(f'run first: python tools/check.py voice/{n}.wav')
        y=read(f'voice/{n}.wav',1)[0];C[s]=(y,env(y),align(E,H)[0],E)
    return C[s]
def seg(li):
    i0,k,T=L[li];y,e,m,E=load(TK.get(i0,TK.get(k,TK.get('def'))));I=[i for i,x in enumerate(E) if x[1]==i0]
    if not all(m[i] for i in I):raise SystemExit(f'{i0}: some words are missing in this take, choose another')
    q=lambda a,b:(int(a/.005)+int(np.convolve(e[int(a/.005):max(int(a/.005)+3,int(b/.005))],np.ones(9)/9,'same').argmin()))*.005
    a=q(m[I[0]-1][1]-.1,m[I[0]][0]+.1) if I[0] and m[I[0]-1] else max(0,m[I[0]][0]-.15);b=q(m[I[-1]][1]-.06,m[I[-1]+1][0]+.1) if I[-1]+1<len(E) and m[I[-1]+1] else min(len(y)/SR,m[I[-1]][1]+.7)
    s=y[int(a*SR):int(b*SR)].copy();w=[[m[i][0]-a,m[i][1]-a] for i in I];r=env(s);th=r.max()*.05;on=np.where(r>r.max()*.012)[0];o0=max(0,on[0]*.005-.03);o1=min(len(s)/SR,on[-1]*.005+.08);cut=[(0,o0)];qz=r<th;i=0;keep=GAP.get(i0+'~',KEEP)
    while i<len(r):
        if qz[i]:
            j=i
            while j<len(r) and qz[j]:j+=1
            g=(j-i)*.005
            if g>keep+.04 and i*.005>o0 and j*.005<o1:d=(g-keep)*.85;c=(i+j)/2*.005;cut.append((c-d/2,c+d/2))
            i=j
        else:i+=1
    cut.append((o1,len(s)/SR));P=[];p=0;f=int(.006*SR)
    for x,z in cut:
        c=s[int(p*SR):int(x*SR)].copy();p=z
        if len(c)>2*f:c[:f]*=np.linspace(0,1,f);c[-f:]*=np.linspace(1,0,f)
        P.append(c)
    s=np.concatenate(P);z0=len(s);tm=val('tempo',i0,k,1.);R=val('rate',i0,k,1.)
    if tm!=1:s=np.frombuffer(run('-v','error','-f','f32le','-ar',SR,'-ac',1,'-i','-','-af',f'atempo={tm}','-f','f32le','-ar',SR,'-ac',1,'-',input=s.astype(np.float32).tobytes()).stdout,np.float32).astype(np.float64)
    q0=len(s)/z0;mp=lambda t:(t-sum(min(max(t-x,0),z-x) for x,z in cut))*q0;n2=int(len(s)/R);X=np.fft.rfft(s);X[np.fft.rfftfreq(len(s),1/SR)>SR/2/R]=0;s=np.interp(np.arange(n2)*R,np.arange(len(s)),np.fft.irfft(X,len(s)))
    s*=.1/gated(s[None])*10**(val('gain',i0,k,0)/20);w=iter([[max(0,mp(b)/R),max(0,mp(c)/R)] for b,c in w]);o=[];p=0.
    for x,_ in T:  # a lone dash or other mark has no sound of its own
        v=next(w) if norm(x) else [p,p];o.append(v);p=v[1]
    return s,o
P=[];O=[];t=0.;sp=0
for li,(i0,k,T) in enumerate(L):
    if FAKE:
        w=[];u=0
        for q,_ in T:d=.09+.058*len(norm(q));w.append([u,u+d]);u+=d+(.25 if q[-1] in '.!?' else .1 if q[-1]==',' else .02)
        s=np.zeros(int(u*SR))
    else:s,w=seg(li)
    O.append(dict(id=i0,who=k,a=round(t+w[0][0],3),b=round(t+w[-1][1],3),tok=[dict(s=q,a=round(t+a,3),b=round(t+b,3),k=int(e)) for (q,e),(a,b) in zip(T,w)]));g=GAP.get(i0,.16) if li<len(L)-1 else TAIL
    P+=[s,np.zeros(int(g*SR))];t+=len(s)/SR+int(g*SR)/SR;sp+=len(s)/SR
v=np.concatenate(P);v*=min(1,.89/(np.abs(v).max()+1e-9));os.makedirs(f'work/{ep}',exist_ok=True)
if not FAKE:write(f'work/{ep}/voice.wav',np.stack([v,v]))
end=round(round(t*30)/30,4);json.dump(dict(lines=O,end=end),open(f'web/{ep}_time.json','w',encoding='utf8'),ensure_ascii=False);n=sum(len(x[2]) for x in L);print(f'{ep}: {end:.1f} s, speech {sp:.1f} s, {n/max(sp,1):.2f} words/s'+(' (rough, no voice)' if FAKE else ''))
