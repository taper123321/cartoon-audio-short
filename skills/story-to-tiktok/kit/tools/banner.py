"""banner.py <part | film.mp4> [banner.json] [--plan] : puts a sponsor banner into a finished film the way the sponsor's rules say
-> out_banner/<name>.mp4, <name>_phone.mp4 and work/banner/<name>_check.jpg. --plan prints times and sizes and stops. Settings (default web/banner.json), all but "file" optional:
file      the banner: video or picture. Transparent (mov, webm, png) is best; a flat green or blue background is keyed out
mode      "pause": the story waits while the banner plays, so two voices never overlap (default). "over": the story goes on underneath
at        "middle" (default) or a list of seconds, each the CENTRE of one show in the finished film
long      {"from":120,"at":[30,90,150]} other marks for films that end up this long or longer
area      smallest share of the frame the open banner must cover (0.25 = a quarter). Or width: share of the frame width (default 0.9)
x, y      centre of the banner in the frame, 0-1 (default .5 .5)          stretch  how far it may be stretched on one side to reach "area" (default 1.25)
level     banner sound against the narrator, dB (default 0)               duck     the story's own sound under it in "over" mode, dB (default -14)
seconds   length of a picture banner (default 5)                          limits   [shortest, longest] allowed film, seconds
key       "#00ff00" background colour to remove, "none" to keep it        cut      {"s1":[39.9]} own pause points in the story, seconds
dim       how much the waiting picture darkens (default .35)              voice    clean voice file, for finding pauses when the input is an mp4"""
import sys,os,json,re,subprocess,glob,zlib;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np;from PIL import Image,ImageEnhance
from media import run,read,write,gated,ffmpeg,SR,dB
A=[a for a in sys.argv[1:] if a!='--plan']
if not A:raise SystemExit(__doc__)
src=A[0];Z=json.load(open(A[1] if len(A)>1 else 'web/banner.json',encoding='utf8'));mp4=os.path.isfile(src);os.makedirs('work/banner',exist_ok=True);F=30;say=lambda *a:print(*a,flush=True)
unknown=set(Z)-set('file mode at long area width x y stretch level duck seconds limits key cut dim voice'.split())
if unknown:raise SystemExit(f'unknown settings: {sorted(unknown)}')
pause=Z.get('mode','pause')=='pause';info=lambda p:run('-i',p).stderr.decode(errors='replace');size=lambda t:tuple(map(int,re.search(r'Video:.*?[ ,](\d{2,5})x(\d{2,5})',t).groups()))
# the film
if mp4:
    name=os.path.splitext(os.path.basename(src))[0];t=info(src);W,H=size(t);N=int(re.findall(r'frame=\s*(\d+)',run('-i',src,'-map','0:v:0','-r',F,'-f','null','-').stderr.decode(errors='replace'))[-1]);INP=['-i',src];FIX='scale=in_color_matrix=bt709:in_range=tv,format=rgb24' if 'bt709' in t else 'format=rgb24';y=read(src);meta={};LINES=[]
    v=read(Z['voice']) if Z.get('voice') else y
else:
    from script import PR
    meta=json.load(open(f'work/{src}_meta.json',encoding='utf8'));N=round(meta['end']*F);have=len(glob.glob(f'frames/{src}/f*.jpg'));name=re.sub(r'[^\w-]+','_',PR['parts'].get(src,{}).get('name',src))
    if have!=N:raise SystemExit(f'{have} frames of {N}. Render first: RESUME=1 node tools/film.mjs {src} frames/{src} all 3')
    W,H=Image.open(f'frames/{src}/f00000.jpg').size;INP=['-framerate',F,'-i',f'frames/{src}/f%05d.jpg'];FIX='format=rgb24';y=read(f'work/{src}/mix.wav');v=read(f'work/{src}/voice.wav');LINES=json.load(open(f'web/{src}_time.json',encoding='utf8'))['lines']
n=lambda f:int(round(f*SR/F));y=np.pad(y,((0,0),(0,max(0,n(N)-y.shape[1]))))[:,:n(N)];ref=gated(v)
# the banner: background, size of the open plate
f0=Z['file'];t=info(f0)
if 'Video:' not in t:raise SystemExit(f'cannot read the banner {f0}')
w0,h0=size(t);still=f0.lower().endswith(('.png','.jpg','.jpeg','.webp','.bmp'));vp='vp9' if 'Video: vp9' in t else 'vp8' if 'Video: vp8' in t else '';trans=bool(re.search(r'Video:.*?(rgba|bgra|argb|abgr|yuva|gbrap|ya8|ya16|pal8)',t)) or 'alpha_mode' in t.lower()
BI=[*(['-loop',1,'-framerate',F,'-t',Z.get('seconds',5)] if still else ['-c:v','libvpx-'+vp if vp=='vp9' else 'libvpx'] if vp and trans else []),'-i',f0]
def stream(args,w,h,ch,vf):
    p=subprocess.Popen([ffmpeg(),*map(str,['-hide_banner','-nostdin','-v','error',*args,'-an','-vf',vf,'-r',F,'-f','rawvideo','-pix_fmt','rgba' if ch==4 else 'rgb24','-'])],stdout=subprocess.PIPE)
    try:
        while len(b:=p.stdout.read(w*h*ch))==w*h*ch:yield np.frombuffer(b,np.uint8).reshape(h,w,ch)
    finally:p.kill();p.stdout.close();p.wait()
key=Z.get('key','auto')
if key=='auto':
    key='none'
    if not trans:
        q=next(stream(BI,w0,h0,3,'format=rgb24')).astype(float);c=np.array([q[a,b] for a in(2,-3) for b in(2,-3)]);m=c.mean(0)
        if np.abs(c-m).max()<30 and max(m[1],m[2])-m[0]>90 and abs(m[1]-m[2])>60:key='#%02x%02x%02x'%tuple(int(round(x)) for x in m)
        else:say('! the banner has no transparency and no flat green or blue background: it goes in as a solid rectangle')
CUT='format=rgba' if key=='none' else f'chromakey=0x{key[1:]}:.13:.07,despill=type={"green" if int(key[3:5],16)>=int(key[5:7],16) else "blue"},format=rgba'
L=0;box=[];spill=0;g=1 if key=='none' or int(key[3:5],16)>=int(key[5:7],16) else 2
for q in stream(BI,w0,h0,4,CUT):
    L+=1;a=q[...,3]>127;r,c=np.where(a.any(1))[0],np.where(a.any(0))[0];box.append((a.sum(),c[0],r[0],c[-1]+1,r[-1]+1) if len(r) else (0,0,0,1,1))
    if key!='none':x=q[...,:3].astype(int);spill=max(spill,((q[...,3]>25)&(x[...,g]-np.maximum(x[...,0],x[...,3-g])>70)).mean())
if not L:raise SystemExit('the banner has no frames')
top=max(b[0] for b in box);bx=np.median([b[1:] for b in box if b[0]>=.9*top],0);pw,ph=bx[2]-bx[0],bx[3]-bx[1]
if 'area' in Z:
    need=Z['area']*1.01*W*H;sx=sy=(need/pw/ph)**.5
    if pw*sx>W:sx=W/pw;sy=need/(pw*sx)/ph
    elif ph*sy>H:sy=H/ph;sx=need/(ph*sy)/pw
    k=max(sx/sy,sy/sx)
    if k>Z.get('stretch',1.25) or pw*sx>W+1 or ph*sy>H+1:raise SystemExit(f'to cover {Z["area"]:.0%} of the frame this banner would have to be stretched {k:.2f} times. Ask for a taller banner, or allow it with "stretch"')
else:sx=sy=min(Z.get('width',.9)*W/pw,H/ph);k=1
bw,bh=round(w0*sx),round(h0*sy);X0=round(Z.get('x',.5)*W-(bx[0]+bx[2])/2*sx);Y0=round(Z.get('y',.5)*H-(bx[1]+bx[3])/2*sy);share=pw*sx*ph*sy/W/H
left,upper=X0+bx[0]*sx,Y0+bx[1]*sy
say(f'banner {f0}: {w0}x{h0}, {L/F:.2f} s,',f'background {key} removed, {spill:.2%} of it left' if key!='none' else 'transparent' if trans else 'solid',f'| open plate {pw*sx:.0f}x{ph*sy:.0f} at {left:.0f},{upper:.0f} = {share:.1%} of the frame'+(f', stretched {k:.2f}x' if k>1.001 else ''))
if min(left,upper)<-1.5 or left+pw*sx>W+1.5 or upper+ph*sy>H+1.5:say('! the plate leaves the frame')
if spill>.002:say('! the background colour is still visible: set "key" to its exact colour, or ask for the transparent file')
# where the story may wait: silent places between words
words=[w for l in LINES for w in l['tok']]
def cost(a,b):                                 # seconds it is worth moving to avoid this place: best after a sentence, worst inside a phrase
    if not words:return max(0,.5-(b-a))*3
    q=[w['s'] for w in words if w['a']<(a+b)/2][-1:] or ['.'];return 0 if re.search(r'[.!?…]\W*$',q[0]) else 1 if re.search(r'[,:;—-]\W*$',q[0]) else 3
def rest():
    h=SR//100;m=np.atleast_2d(v).mean(0);e=np.sqrt((m[:len(m)//h*h].reshape(-1,h)**2).mean(1));thr=max(ref*10**(-26/20),np.percentile(e,12)*1.4 if mp4 and not Z.get('voice') else 0);o=[];a=None
    for i,q in enumerate(np.append(e<thr,False)):
        if q and a is None:a=i
        if not q and a is not None:
            if i-a>=12:o.append((int(np.ceil((a/100+.04)*F)),int((i/100-.04)*F),i/100,cost(a/100,i/100)))
            a=None
    return [r for r in o if r[1]>=r[0]]
R=rest() if pause else [];own=[round(q*F) for q in Z.get('cut',{}).get(name if mp4 else src,[])]
end=round((meta['card'] if meta.get('card') else meta['end'] if meta else N/F)*F)
def near(want,last,below):                     # in the middle case every second away costs two seconds of still
    o=[(abs(c-want)/F*(1 if below else 2)+k,c) for a,b,_,k in R for c in [min(max(want,a),b)] if last<c<end and not(below and c>want)]
    if not o:raise SystemExit(f'no silent place near {want/F:.1f} s; give one with "cut"')
    return min(o)[1]
def middle():
    if not pause:return [((N-L)//2,0,0)],N
    c=own[0] if own else near(N//2,0,False);e,f=max(0,N-2*c),max(0,2*c-N);return [(c,e,f)],N+L+e+f
def marks(ms):
    o=[];add=last=0
    for i,m in enumerate(sorted(ms)):
        s=round(m*F-L/2);w=s-add
        if s<0 or w>=end or (not pause and s+L>N):continue
        if pause:c=own[i] if i<len(own) else near(w,last,True);e=w-c;o.append((c,e,0));add+=L+e;last=c
        else:o.append((s,0,0))
        if pause and e<0:raise SystemExit(f'"cut" {c/F:.2f} s is too late for the mark {m} s')
    return o,N+add
at=Z.get('at','middle');P,T=middle() if at=='middle' else marks(at);big=Z.get('long')
if big and T>=big['from']*F:P,T=marks(big['at'])
if not P:raise SystemExit('no mark fits into this film')
say(f'{name}: {N/F:.2f} s -> {T/F:.2f} s, shows: {len(P)}');add=0;OUT=[]
for c,e,f in P:
    s=c+add+e;OUT.append(s);add+=(L+e+f) if pause else 0;b=' '.join(w['s'] for w in words if w['a']<c/F)[-45:];a=' '.join(w['s'] for w in words if w['a']>=c/F)[:45]
    say(f'  {s/F:.2f}-{(s+L)/F:.2f} s, centre {(s+L/2)/F:.2f}'+(f' | the story waits at {c/F:.2f}, extra still {e/F:.2f} before, {f/F:.2f} after' if pause else '')+(f' | "...{b}" [banner] "{a}..."' if words else ''))
    if max(e,f)>1.2*F:say('! a long still: move a pause in the script closer to this moment, or choose another point with "cut"')
if at=='middle' and len(P)==1 and not(big and T>=big['from']*F):say(f'  middle of the film {T/2/F:.2f}')
lo,hi=Z.get('limits',[0,1e9])
if not lo<=T/F<=hi:raise SystemExit(f'the film would be {T/F:.1f} s, the rules allow {lo}-{hi}')
if '--plan' in sys.argv:sys.exit()
# sound
def fade(x,a,z):
    x=x.copy();i=min(int(a*SR),x.shape[1]);x[:,:i]*=np.linspace(0,1,i);i=min(int(z*SR),x.shape[1])
    if i:x[:,-i:]*=np.linspace(1,0,i)
    return x
b=np.zeros((2,n(L)))
if 'Audio:' in t:b=read(f0);b=b*ref/(gated(b) or 1)*10**(Z.get('level',0)/20);b*=min(1,.95/np.abs(b).max());b=np.pad(b,((0,0),(0,max(0,n(L)-b.shape[1]))))[:,:n(L)]
else:say('! the banner has no sound')
def bed(c,k):                                  # the place keeps breathing quietly while the story waits
    am=next((s['amb'] for s in meta.get('shots',[]) if s['a']<=c/F-.05<s['b']),None)
    if am in(None,'none'):return np.zeros((2,n(k)))
    import sounds as S,fx as X;S.seed(zlib.crc32((src+am).encode())%99991);w=X.pad(X.AMB[am](k/F+.3) if am in X.AMB else S.ambience(am,k/F+.3),n(k));w=S.spectrum(w,[(18,-40),(45,-6),(90,0),(24000,0)]);return fade(w*ref*.4/(np.sort(np.abs(w).max(0)[::50])[int(n(k)/50*.985)]+1e-9),.25,.25)
if pause:
    o=[];last=0
    for c,e,f in P:q=bed(c,L+e+f);q[:,n(e):n(e)+b.shape[1]]+=b[:,:q.shape[1]-n(e)];o+=[fade(y[:,n(last):n(c)],.03 if last else 0,.03),q];last=c
    o=np.concatenate([*o,fade(y[:,n(last):],.03,0)],1)
else:
    g=np.ones(y.shape[1]);d=10**(Z.get('duck',-14 if np.abs(b).max()>0 else 0)/20);r=int(.15*SR);o=np.zeros_like(y)
    for s,_,_ in P:i,j=n(s),min(n(s)+b.shape[1],y.shape[1]);g[i:j]=d;o[:,i:j]+=b[:,:j-i]
    q=np.cumsum(np.pad(g,(r,r),mode='edge'));o+=y*((q[2*r:]-q[:-2*r])/(2*r))[:y.shape[1]]
    if np.abs(b).max()>0:say('! the banner speaks over the narrator: listen to it, or use mode "pause"')
o*=min(1,.95/np.abs(o).max());mix=f'work/banner/{name}.wav';write(mix,np.pad(o,((0,0),(0,max(0,n(T)-o.shape[1]))))[:,:n(T)])
# picture
clean={}
if pause and not mp4:                          # without captions: the last word must not hang on screen, nor flash after the banner
    for c,_,_ in P:
        z=max([c]+[int((r[2]-.03)*F) for r in R if r[0]<=c<=r[1]]);z=min(z,end-1);d=f'work/banner/{src}_still';q=subprocess.run(['node','tools/film.mjs',src,d,f'{c-1}-{max(z,c)}','1','.96'],capture_output=True,text=True,env={**os.environ,'NOCAP':'1'})
        if q.returncode:raise SystemExit(q.stdout+q.stderr)
        for i in range(c-1,z):clean[i]=f'{d}/f{i:05d}.jpg'
def lay(img,p):
    x0,x1,y0,y1=max(0,X0),min(W,X0+bw),max(0,Y0),min(H,Y0+bh);q=p[y0-Y0:y1-Y0,x0-X0:x1-X0].astype(np.float32);a=q[...,3:]/255;img=img.copy();img[y0:y1,x0:x1]=np.clip(q[...,:3]+img[y0:y1,x0:x1]*(1-a)+.5,0,255).astype(np.uint8);return img
plates=lambda:stream(BI,bw,bh,4,CUT+f',format=gbrap,premultiply=inplace=1,scale={bw}:{bh}:flags=lanczos,format=rgba')
def wait(img,k):                               # slow push in and out, a little darker
    im=Image.fromarray(img)
    for i in range(k):u=np.sin(np.pi*i/k)**2;z=1+.05*u;w,h=W/z,H/z;q=im.resize((W,H),Image.BICUBIC,box=((W-w)/2,(H-h)/2,(W+w)/2,(H+h)/2));yield np.array(ImageEnhance.Brightness(q).enhance(1-Z.get('dim',.35)*min(1,u*4)))
def film():
    stop={c:(e,f) for c,e,f in P};now=None;last=None
    for i,img in enumerate(stream(INP,W,H,3,FIX)):
        if i>=N:break
        if i in stop:
            if pause:
                e,f=stop[i];h=np.array(Image.open(clean[i-1]).convert('RGB')) if i-1 in clean else last;p=plates()
                for j,q in enumerate(wait(h,L+e+f)):
                    s=next(p,None) if e<=j<e+L else None;yield q if s is None else lay(q,s)
            else:now=plates()
        if i in clean and i not in {c-1 for c in stop}:img=np.array(Image.open(clean[i]).convert('RGB'))
        last=img
        if now:
            q=next(now,None)
            if q is None:now=None
            else:img=lay(img,q)
        yield img
def loud(p):t=run('-i',p,'-vn','-af','ebur128=peak=true','-f','null','-').stderr.decode(errors='replace');s=t[t.rindex('Summary:'):];return float(re.search(r'I:\s+(-?[\d.]+)',s)[1]),float(re.search(r'Peak:\s+(-?[\d.]+)',s)[1])
os.makedirs('out_banner',exist_ok=True);G=-14-loud(mix)[0];a1,b1=f'out_banner/{name}.mp4',f'out_banner/{name}_phone.mp4';K=int(min(2800,27*8000/(T/F)-128));C=['-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:a','aac','-movflags','+faststart']
p=subprocess.Popen([ffmpeg(),*map(str,['-hide_banner','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-framerate',F,'-i','-','-i',mix,'-filter_complex',f'[0:v]scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,split[a][b];[b]scale=720:-2[s];[1:a]volume={G:.2f}dB,aresample=192000,alimiter=limit=0.82:level=false:attack=2:release=80,aresample=48000,asplit[x][y]','-map','[a]','-map','[x]','-c:v','libx264','-preset','veryfast','-crf',19,'-maxrate','9000k','-bufsize','18000k','-b:a','192k',*C,a1,'-map','[s]','-map','[y]','-c:v','libx264','-preset','fast','-b:v',f'{K}k','-maxrate',f'{K*3//2}k','-bufsize',f'{K*3}k','-b:a','128k',*C,b1])],stdin=subprocess.PIPE)
k=0
for img in film():p.stdin.write(img.tobytes());k+=1
p.stdin.close()
if p.wait() or k!=T:raise SystemExit(f'failed: {k} frames written, {T} expected')
for q in(a1,b1):I,pk=loud(q);say(q,re.search(r'Duration: ([\d:.]+)',info(q))[1],f'{os.path.getsize(q)/1e6:.1f} MB  {I:.1f} LUFS  peak {pk:.1f} dB')
# frames of the finished file around every show: look at them
S=Image.new('RGB',(9*184,len(P)*330),'#777')
for r,s in enumerate(OUT):
    for c,j in enumerate([-3,2,5,L//4,L//2,3*L//4,L-5,L-2,L+3]):
        q='work/banner/q.png';run('-v','error','-y','-ss',f'{max(0,s+j)/F+.001:.3f}','-i',a1,'-frames:v',1,'-vf','scale=181:-1',q);S.paste(Image.open(q),(c*184,r*330))
S.save(f'work/banner/{name}_check.jpg',quality=90);os.remove('work/banner/q.png');say(f'look at work/banner/{name}_check.jpg: edges, the first and last frames, captions')
