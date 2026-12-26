"""say.py <part|all> <seed..> [--role l] : voices a script with a local TTS server (Fish Audio Drama 3 in llama.cpp) -> voice/<part>[-role]_<seed>.wav
TTS_URL overrides http://127.0.0.1:9931/tts. Rare roles sound better recorded alone: say.py all 31 --role l"""
import sys,os,json,time,urllib.request;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from script import rows,ROLES
A=sys.argv[1:];role=None
if '--role' in A:i=A.index('--role');role=A[i+1];del A[i:i+2]
ep,seeds=A[0],A[1:];ID={k:i for i,k in enumerate(ROLES)};P='';last=None;seen=set();R=rows(ep,role);first=R[0][1]
for i,w,d,t in R:
    if w!=last:P+=f'<|speaker:{0 if role else ID[w]}|>'
    if w not in seen or w!=first:P+=f"[{ROLES[w]['voice']}]";seen.add(w)
    P+=d+' '+t.replace('*','')+' ';last=w
n=ep+(f'-{role}' if role else '');os.makedirs('voice',exist_ok=True);open(f'voice/{n}_prompt.txt','w',encoding='utf8').write(P);L=min(3400,int(400+sum(len(r[3].split()) for r in R)*26))
for s in seeds:
    t0=time.time();q=urllib.request.Request(os.environ.get('TTS_URL','http://127.0.0.1:9931/tts'),json.dumps(dict(input=P.strip(),seed=int(s),n_predict=L)).encode(),{'content-type':'application/json'});b=urllib.request.urlopen(q,timeout=1800).read();open(f'voice/{n}_{s}.wav','wb').write(b);print(n,s,len(b)//1024,'KB in',round(time.time()-t0),'s',flush=True)
