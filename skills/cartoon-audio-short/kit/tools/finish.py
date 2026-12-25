"""python finish.py "Title"  -> out/<title>.mp4 : frames + work/mix.wav, loudness set to -14 LUFS, checked for frozen or black stretches"""
import glob, json, os, re, subprocess, sys
from media import read, run
title = sys.argv[1] if len(sys.argv) > 1 else 'short'; name = re.sub(r'[^\w-]+', '_', title).strip('_') or 'short'; os.makedirs('out', exist_ok=True); out = f'out/{name}.mp4'; N = json.load(open('web/timing.json', encoding='utf8'))['frames']; have = len(glob.glob('frames/f*.jpg'))
if have != N: raise SystemExit(f'{have} frames rendered but {N} are needed. Run: RESUME=1 node tools/render.mjs frames all')
def loud(p): t = run('-i', p, '-af', 'ebur128=peak=true', '-f', 'null', '-').stderr.decode(errors='replace'); s = t[t.rindex('Summary:'):]; return float(re.search(r'I:\s+(-?[\d.]+)', s)[1]), float(re.search(r'Peak:\s+(-?[\d.]+)', s)[1])
I, _ = loud('work/mix.wav'); r = run('-v', 'error', '-y', '-framerate', 30, '-i', 'frames/f%04d.jpg', '-i', 'work/mix.wav', '-af', f'volume={-14 - I:.2f}dB,alimiter=limit=0.84:level=false:attack=4:release=60,aresample=48000', '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-preset', 'medium', '-crf', 17, '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:a', 'aac', '-b:a', '256k', '-frames:v', N, '-movflags', '+faststart', out)
if r.returncode: raise SystemExit(r.stderr.decode(errors='replace'))
q = run('-i', out, '-vf', 'freezedetect=n=-62dB:d=0.4,blackdetect=d=0.12:pix_th=0.03', '-an', '-f', 'null', '-').stderr.decode(errors='replace'); I, P = loud(out); fz = re.findall(r'freeze_start: ([\d.]+)', q); bk = re.findall(r'black_start:([\d.]+)', q); d = re.search(r'Duration: ([\d:.]+)', q)[1]
print(f'{out}  {d}  {os.path.getsize(out) / 1e6:.1f} MB  {I:.1f} LUFS  peak {P:.1f} dB\nfrozen at: {fz or "none"}   black at: {bk or "none"}')
