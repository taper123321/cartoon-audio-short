"""python fake_voice.py script.txt out.wav  -> nonsense "cartoon talk" with believable timing, for testing before the real voiceover exists"""
import json, re, sys
import numpy as np
import sounds as S
from media import SR, write
from timing import syllables
r = np.random.default_rng(3); parts = []; truth = []; t = .12; parts.append(np.zeros(int(t * SR))); F = [(730, 1090), (530, 1840), (390, 1990), (570, 840), (440, 1020), (660, 1720)]
for w in open(sys.argv[1], encoding='utf8').read().split():
    k = max(1, round(syllables(w) - .08 * len(w))); a = t
    for _ in range(k):
        L = r.uniform(.13, .19); u = np.arange(int(L * SR)) / SR; f0 = 112 * (1 + .13 * r.standard_normal()) * (1 - .14 * u / L); ph = np.cumsum(f0) / SR; src = 2 * (ph % 1) - 1; y = np.zeros(len(u)); a1, b1 = F[r.integers(6)]
        for c, g in ((a1, 1), (b1, .55), (2550, .2)): y += S.rms(S.spectrum(src, S.band(c * .9, c * 1.1, 12))) * g
        y += S.rms(S.noise(L, S.band(2500, 8000)))[:len(u)] * np.exp(-u / .02) * .5; parts.append(y * np.sin(np.pi * np.clip(u / L, 0, 1)) ** .5 * .11); t += len(u) / SR
    truth.append([w, a, t]); g = .85 if w.endswith('...') else .42 if re.search(r'[.!?]$', w) else .2 if re.search(r'[,;:]$', w) else .012; g = int(g * SR); parts.append(np.zeros(g)); t += g / SR
parts.append(np.zeros(int(.75 * SR))); y = np.concatenate(parts); write(sys.argv[2], np.stack([y, y])); json.dump(truth, open(sys.argv[2] + '.truth.json', 'w'))
