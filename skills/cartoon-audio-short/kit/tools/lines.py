"""python tools/lines.py  -> web/timing.json + work/voice.wav from script.json
Voice, best first:  voice/<line id>.mp3  one file per line, or  voice/<speaker>.mp3  all lines of one speaker in order,
with a clear pause (1 s or more) between lines. Lines without a recording get an estimated length and captions."""
import glob, json, os, re
import numpy as np
from media import SR, read, write, gated
from timing import align, speech
FPS = 30
def find(n): f = [p for e in ('wav', 'mp3', 'm4a', 'ogg', 'flac') for p in glob.glob(f'voice/{n}.{e}')]; return f[0] if f else None
def trim(y):
    s = speech(y.mean(0)); a = max(0, int((s[0][0] - .04) * SR)); b = min(y.shape[1], int((s[-1][1] + .12) * SR)); return y[:, a:b]
def level(y, want=.11): return y * want / (gated(y) + 1e-9)
def guess(t):
    v = len(re.findall(r'[аеёиоуыэюяіїє]|[aeiouy]+', t.lower())); return v / 6.1 + .30 * len(re.findall(r'[.!?…]+\s', t)) + .14 * len(re.findall(r'[,:]\s', t)) + .3 * t.count('...') + .25
S = json.load(open('script.json', encoding='utf8')); clips = {}
for who in S['speakers']:
    L = [l for l in S['lines'] if l['who'] == who]; f = find(who)
    if f:
        y = read(f); seg = speech(y.mean(0)); gaps = sorted(range(1, len(seg)), key=lambda i: seg[i - 1][1] - seg[i][0])[:len(L) - 1]
        if len(gaps) < len(L) - 1: raise SystemExit(f'{f}: {len(L)} lines expected, but only {len(gaps) + 1} separate stretches heard. Use one file per line.')
        cut = [0] + sorted(gaps) + [len(seg)]; g = [seg[i][0] - seg[i - 1][1] for i in sorted(gaps)]; print(f'{f}: pauses between lines {min(g or [9]):.2f} s or longer')
        for l, a, b in zip(L, cut, cut[1:]): clips[l['id']] = y[:, max(0, int((seg[a][0] - .04) * SR)):int((seg[b - 1][1] + .12) * SR)]
    for l in L:
        f = find(l['id'])
        if f: clips[l['id']] = trim(read(f))
t = S['head']; parts = []; out = []; words = []
for l in S['lines']:
    c = clips.get(l['id']); W = l['text'].split(); d = guess(l['text']) if c is None else c.shape[1] / SR
    if c is not None: seg = speech(c.mean(0)); al, _ = align(W, seg) if len(seg) <= len(W) else align(W, [(0, d)]); parts.append((t, level(c)))
    else: al, _ = align(W, [(0, d - .05)])
    a = round(t * FPS); out.append(dict(id=l['id'], who=l['who'], text=l['text'], to=round((t + d) * FPS), voiced=c is not None, words=[{'w': w, 'from': round((t + s) * FPS), 'to': max(round((t + e) * FPS), round((t + s) * FPS) + 1)} for w, s, e in al], **{'from': a})); words += out[-1]['words']; t += d + l['gap']
card = round(t * FPS); N = round((t + S['card'] + S['tail']) * FPS); v = np.zeros((2, int(N / FPS * SR)))
for s, y in parts: i = int(s * SR); e = min(v.shape[1], i + y.shape[1]); v[:, i:e] += y[:, :e - i]
os.makedirs('work', exist_ok=True); write('work/voice.wav', v); miss = [l['id'] for l in out if not l['voiced']]
json.dump(dict(fps=FPS, frames=N, card=card, captions=bool(miss), lines=out, words=words), open('web/timing.json', 'w', encoding='utf8'), ensure_ascii=False, indent=1)
print(f'{N} frames = {N / FPS:.1f} s, voiced {len(out) - len(miss)}/{len(out)}'); [print(f"{l['from']:5d}-{l['to']:5d} {l['id']:8s} {l['text']}") for l in out]
