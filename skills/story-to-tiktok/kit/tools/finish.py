"""finish.py <part> <frames folder> : frames + work/<part>/mix.wav -> out/<name>.mp4 (1080x1920) and out/<name>_phone.mp4 (720x1280, under 30 MB), -14 LUFS, checked"""
import sys,os,json,glob,re;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from media import run;from script import PR
ep,fr=sys.argv[1:3];m=json.load(open(f'work/{ep}_meta.json',encoding='utf8'));N=round(m['end']*30);have=len(glob.glob(f'{fr}/f*.jpg'));name=re.sub(r'[^\w-]+','_',PR['parts'].get(ep,{}).get('name',ep));os.makedirs('out',exist_ok=True);mix=f'work/{ep}/mix.wav'
if have!=N:raise SystemExit(f'{have} frames of {N}. Run: RESUME=1 node tools/film.mjs {ep} {fr} all 3')
def loud(p):t=run('-i',p,'-vn','-af','ebur128=peak=true','-f','null','-').stderr.decode(errors='replace');s=t[t.rindex('Summary:'):];return float(re.search(r'I:\s+(-?[\d.]+)',s)[1]),float(re.search(r'Peak:\s+(-?[\d.]+)',s)[1])
C=['-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:a','aac','-movflags','+faststart'];K=int(min(2800,27*8000/m['end']-128));G=-14-loud(mix)[0];A,B=f'out/{name}.mp4',f'out/{name}_phone.mp4'
r=run('-v','error','-y','-framerate',30,'-i',f'{fr}/f%05d.jpg','-i',mix,'-filter_complex',f'[0:v]scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,split[a][b];[b]scale=720:-2[s];[1:a]volume={G:.2f}dB,aresample=192000,alimiter=limit=0.82:level=false:attack=2:release=80,aresample=48000,asplit[x][y]','-map','[a]','-map','[x]','-frames:v',N,'-c:v','libx264','-preset','veryfast','-crf',20,'-maxrate','9000k','-bufsize','18000k','-b:a','192k',*C,A,'-map','[s]','-map','[y]','-frames:v',N,'-c:v','libx264','-preset','fast','-b:v',f'{K}k','-maxrate',f'{K*3//2}k','-bufsize',f'{K*3}k','-b:a','128k',*C,B)
if r.returncode:raise SystemExit(r.stderr.decode(errors='replace'))
q=run('-i',B,'-vf','blackdetect=d=0.12:pix_th=0.03','-an','-f','null','-').stderr.decode(errors='replace')
for p in(A,B):I,P=loud(p);print(p,f"{m['end']:.1f} s  {os.path.getsize(p)/1e6:.1f} MB  {I:.1f} LUFS  peak {P:.1f} dB")
print('black at:',re.findall(r'black_start:([\d.]+)',q) or 'none',f"(expected once, near {m['end']-m['black']:.1f})")
