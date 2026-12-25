"""python mix.py voice.mp3 work/cues.json  -> work/mix.wav
Voice untouched. Environments sit at 20 % of the voice, effects peak at half of it; per-cue `gain` in dB moves either.
cues: {ambience:[{name,from,to,gain,fade}], sfx:[{name,at,gain,space,dist,pan,args}]}  (from/to/at are frames)
A file sounds/<name>.wav (or .mp3 .ogg .flac) replaces the built-in sound of that name."""
import glob, json, os, sys, time
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import sounds as S
from media import SR, dB, gated, read, write
FPS = 30; HERE = os.path.dirname(os.path.abspath(__file__)); OWN = os.path.join(HERE, '..', 'sounds')
def own(name): f = [p for e in ('wav', 'flac', 'mp3', 'ogg', 'm4a') for p in glob.glob(os.path.join(OWN, f'{name}.{e}'))]; return read(f[0]) if f else None
def bed(job):
    i, a, sec = job; S.seed(100 + i); y = own(a['name'])
    if y is None: y = S.ambience(a['name'], sec)
    else:  # loop a recording with a one second crossfade
        n, x = int(sec * SR), SR
        if y.shape[1] <= 2 * x: x = max(1, y.shape[1] // 4)
        while y.shape[1] < n: b = own(a['name']); r = np.sin(np.linspace(0, np.pi / 2, x)); y = np.concatenate([y[:, :-x], y[:, -x:] * r[::-1] + b[:, :x] * r, b[:, x:]], 1)
        y = y[:, :n]
    return y
def hit(job):
    i, c = job; S.seed(1000 + i); y = own(c['name']); y = S.sfx(c['name'], **c.get('args', {})) if y is None else y; y = y / (np.abs(y).max() + 1e-9); return S.place(y, c.get('space', 'room'), c.get('dist', 1.5), c.get('pan', 0), c.get('wet'))
def main():
    t0 = time.time(); v = read(sys.argv[1]); cues = json.load(open(sys.argv[2], encoding='utf8')); N = v.shape[1]; ref = gated(v); peak = np.abs(v).max(); silent = ref < 1e-4
    if silent: ref, peak = .11, .62  # no narration yet: use the level a voice would have
    amb = np.zeros((2, N)); fx = np.zeros((2, N)); A, C = cues.get('ambience', []), cues.get('sfx', [])
    jobs = [(i, a, (a.get('to', N / SR * FPS) - a.get('from', 0)) / FPS + 2 * a.get('fade', .12)) for i, a in enumerate(A)]
    with ProcessPoolExecutor(max(1, min(4, (os.cpu_count() or 2) - 1))) as ex: beds = list(ex.map(bed, jobs)); hits = list(ex.map(hit, enumerate(C), chunksize=4))
    for (_, a, _), y in zip(jobs, beds):
        f = a.get('fade', .12); s = int((a.get('from', 0) / FPS - f) * SR); k = int(2 * f * SR); y = y * (ref * .2 / (np.sqrt((S.spectrum(y, [(20, -40), (100, -12), (300, 0), (24000, 0)]) ** 2).mean()) + 1e-12)) * 10 ** (a.get('gain', 0) / 20); r = np.sin(np.linspace(0, np.pi / 2, max(1, k)))
        if a.get('from', 0) > 0: y[:, :k] *= r
        else: y = y[:, -s:]; s = 0
        if a.get('to', 1e9) < N / SR * FPS - 1: y[:, -k:] *= r[::-1]
        e = min(N, s + y.shape[1]); amb[:, s:e] += y[:, :e - s]
    for c, y in zip(C, hits):
        g = .5 * peak * 10 ** (c.get('gain', 0) / 20); y = y * g; s = max(0, int(c['at'] / FPS * SR)); e = min(N, s + y.shape[1]); fx[:, s:e] += y[:, :max(0, e - s)]
    top = np.abs(fx).max()
    if top > .8 * peak: fx = np.tanh(fx / (.8 * peak)) * .8 * peak  # keep crashes from poking out over the narrator
    # music: [{file, from, to, start (s into the track), gain (dB vs voice), fadeIn, fadeOut, lo, hi (band limits)}]; dips under speech
    mus = np.zeros((2, N)); duck = np.ones(N)
    if cues.get('speech'):
        for a, b in cues['speech']: duck[max(0, int((a / FPS - .12) * SR)):min(N, int((b / FPS + .15) * SR))] = 10 ** (-7 / 20)
        w = int(.22 * SR); c = np.cumsum(np.pad(duck, (w, w), mode='edge')); duck = ((c[2 * w:] - c[:-2 * w]) / (2 * w))[:N]
    for m in cues.get('music', []):
        a, b = int(m['from'] / FPS * SR), min(N, int(m['to'] / FPS * SR)); y = read(os.path.join(HERE, '..', 'music', m['file'])); s0 = int(m.get('start', 0) * SR); y = y[:, s0:s0 + b - a]; y = y * ref / (gated(y) + 1e-9) * 10 ** (m.get('gain', -8) / 20)
        if m.get('lo') or m.get('hi'): lo, hi = m.get('lo', 20), m.get('hi', 20000); y = S.spectrum(y, [(lo / 3, -30), (lo, 0), (hi, 0), (min(hi * 3, 23900), -34)])
        L = y.shape[1]; i, o = min(L, int(m.get('fadeIn', .05) * SR)), min(L, int(m.get('fadeOut', .4) * SR)); y[:, :i] *= np.sin(np.linspace(0, np.pi / 2, max(1, i)))[:i]; y[:, L - o:] *= np.cos(np.linspace(0, np.pi / 2, max(1, o)))[:o]; mus[:, a:a + L] += y
    mus *= duck; y = v + amb + fx + mus; k = int(.25 * SR); y[:, -k:] *= np.cos(np.linspace(0, np.pi / 2, k)) ** 2; os.makedirs('work', exist_ok=True); write('work/mix.wav', y); write('work/voice_only.wav', v); write('work/sound_only.wav', amb + fx + mus)
    print(f'voice {dB(ref):.1f} dB | environment {dB(np.sqrt((S.spectrum(amb, [(20, -40), (100, -12), (300, 0), (24000, 0)]) ** 2).mean())) - dB(ref):+.1f} dB vs voice | loudest effect {dB(np.abs(fx).max()) - dB(peak):+.1f} dB vs voice peak | {time.time() - t0:.1f}s')
if __name__ == '__main__': main()
