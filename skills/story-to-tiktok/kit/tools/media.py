import json, os, shutil, subprocess, sys
import numpy as np
SR = 48000
def ffmpeg():
    p = shutil.which('ffmpeg')
    if p: return p
    try: import imageio_ffmpeg; return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError: raise SystemExit('ffmpeg is missing. Run: python -m pip install --user imageio-ffmpeg')
def run(*a, **k): return subprocess.run([ffmpeg(), '-hide_banner', '-nostdin', *map(str, a)], capture_output=True, **k)
def read(path, ch=2):
    r = run('-v', 'error', '-i', path, '-f', 'f32le', '-ac', ch, '-ar', SR, '-')
    if r.returncode or not r.stdout: raise SystemExit(f'Cannot read {path}: ' + r.stderr.decode(errors='replace')[-400:])
    return np.frombuffer(r.stdout, np.float32).reshape(-1, ch).T.astype(np.float64)
def write(path, y):
    r = run('-v', 'error', '-y', '-f', 'f32le', '-ar', SR, '-ac', y.shape[0], '-i', '-', '-c:a', 'pcm_s24le', path, input=y.T.astype(np.float32).tobytes())
    if r.returncode: raise SystemExit(r.stderr.decode(errors='replace'))
def gated(y, floor=-38):
    """Loudness of the parts that are actually sounding (400 ms blocks), as RMS."""
    m = np.atleast_2d(y).mean(0); n = int(.4 * SR); k = max(1, len(m) // (n // 4) - 3); p = np.array([(m[i * (n // 4):i * (n // 4) + n] ** 2).mean() for i in range(k)]); top = p.max(); return float(np.sqrt(p[p > top * 10 ** (floor / 20)].mean()) if top > 0 else 0)
def dB(x): return 20 * np.log10(max(x, 1e-9))
