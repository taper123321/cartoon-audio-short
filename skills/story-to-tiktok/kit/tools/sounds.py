"""Sound library: environments and foley, synthesised at 48 kHz stereo from physical models
(resonant bodies, thousands of single drops or grains, measured-style room echoes).
Nothing is looped, so an environment never repeats. Drop real recordings in  sounds/<name>.wav  to override any entry."""
import numpy as np
SR = 48000
rng = np.random.default_rng(7)
def seed(n): global rng; rng = np.random.default_rng(n)
def n_(d): return max(1, int(round(d * SR)))
def tt(d): return np.arange(n_(d)) / SR
def db(x): return 10 ** (x / 20)

# ---------- building blocks ----------
def spectrum(x, curve):
    """Filter with any curve given as [(Hz, dB), ...], interpolated on a log scale."""
    n = x.shape[-1]; m = int(2 ** np.ceil(np.log2(n + 4096))); f = np.fft.rfftfreq(m, 1 / SR); hz, g = zip(*curve)
    mag = 10 ** (np.interp(np.log10(np.maximum(f, 1)), np.log10(hz), g) / 20); return np.fft.irfft(np.fft.rfft(x, m) * mag, m)[..., :n]
def noise(d, curve=None, ch=1): x = rng.standard_normal((ch, n_(d))); x = spectrum(x, curve) if curve else x; return x if ch > 1 else x[0]
def band(lo, hi, slope=24): return [(max(1, lo / 4), -2 * slope), (lo / 2, -slope), (lo, 0), (hi, 0), (min(hi * 2, 23000), -slope), (min(hi * 4, 23999), -2 * slope)]
def drift(d, rate, lo=0., hi=1.):
    """Slow random movement between lo and hi (rate = changes per second)."""
    k = int(d * rate) + 5; p = rng.random(k); x = np.arange(n_(d)) / SR * rate + 1; i = x.astype(int); f = x - i; a, b, c, e = p[i - 1], p[i], p[i + 1], p[np.minimum(i + 2, k - 1)]
    return lo + (hi - lo) * np.clip(b + .5 * f * (c - a + f * (2 * a - 5 * b + 4 * c - e + f * (3 * (b - c) + e - a))), 0, 1)
def env(d, a, dec, curve=1.0): t = tt(d); return np.minimum(1, t / max(a, 1e-4)) * np.exp(-np.maximum(0, t - a) / dec) ** curve
def fade(x, a=.004, b=.01): x = x.copy(); n = x.shape[-1]; i, o = min(n_(a), n // 2), min(n_(b), n // 2); x[..., :i] *= np.sin(np.linspace(0, np.pi / 2, i)) ** 2; x[..., n - o:] *= np.cos(np.linspace(0, np.pi / 2, o)) ** 2; return x
def modes(d, parts):
    """Struck body: parts = [(Hz, level, decay seconds)], slightly detuned each time."""
    t = tt(d); y = np.zeros(len(t))
    for f, g, dec in parts: y += g * np.sin(2 * np.pi * f * (1 + .02 * rng.standard_normal()) * t + rng.random() * .6) * np.exp(-t / (dec * (1 + .15 * rng.standard_normal())))
    return y
def click(d=.004, lo=1500, hi=9000): return noise(max(d * 6, .01), band(lo, hi)) * env(max(d * 6, .01), .0003, d)
def join(*parts):
    """parts = (start seconds, sound, gain)"""
    L = max(n_(s) + p.shape[-1] for s, p, _ in parts); st = any(p.ndim == 2 for _, p, _ in parts); y = np.zeros((2, L) if st else L)
    for s, p, g in parts: i = n_(s) if s > 0 else 0; y[..., i:i + p.shape[-1]] += p * g
    return y
def pan(x, p=0.): a = (np.clip(p, -1, 1) + 1) * np.pi / 4; return np.stack([x * np.cos(a), x * np.sin(a)]) * 1.189
def unit(x, peak=1.): return x * (peak / (np.abs(x).max() + 1e-12))
def rms(x, r=1.): return x * (r / (np.sqrt((x ** 2).mean()) + 1e-12))
def scatter(d, rate, grains, gain=(.2, 1.), width=1., when=None):
    """Thousands of separate little events, each with its own time, place and level."""
    N = n_(d); y = np.zeros((2, N + SR)); k = rng.poisson(rate * d); at = rng.random(k) * d if when is None else when(k)
    lo, hi = gain; g = lo * (hi / lo) ** (rng.random(k) ** 1.6 if lo > 0 else rng.random(k)); p = (rng.random(k) * 2 - 1) * width; a = (p + 1) * np.pi / 4; L, R = np.cos(a) * g, np.sin(a) * g; w = rng.integers(0, len(grains), k)
    for s, l, r, j in zip((at * SR).astype(int), L, R, w): q = grains[j]; e = s + len(q); y[0, s:e] += q * l; y[1, s:e] += q * r
    return y[:, :N]

# ---------- rooms ----------
SPACES = {  # decay time low/mid/high in seconds, first reflection ms, wet level, air (Hz where highs die)
    'dry': None, 'room': (.38, .32, .2, 5, .16, 9000), 'kitchen': (.45, .5, .38, 5, .24, 12000), 'bathroom': (.7, .95, .7, 4, .4, 14000), 'corridor': (1.0, .95, .55, 8, .34, 9000), 'stairwell': (2.3, 2.0, 1.05, 12, .46, 8500),
    'hall': (2.2, 1.9, 1.0, 22, .36, 8000), 'garage': (2.0, 1.7, .8, 16, .4, 7000), 'tunnel': (3.2, 2.8, 1.2, 18, .5, 6000), 'street': (.5, .45, .25, 38, .1, 6500), 'courtyard': (1.0, .85, .4, 45, .18, 7000), 'forest': (.8, .5, .2, 30, .08, 5000), 'car': (.09, .06, .04, 2, .22, 6000), 'church': (4.6, 4.0, 1.6, 30, .5, 7000)}
_ir = {}
def impulse(space):
    if space in _ir: return _ir[space]
    lo, mid, hi, first, wet, air = SPACES[space]; r = np.random.default_rng(abs(hash_(space))); d = max(lo, mid) * 1.25 + .05; N = n_(d); t = np.arange(N) / SR; y = np.zeros((2, N))
    for (a, b), rt in zip([(60, 300), (300, 2200), (2200, 14000)], (lo, mid, hi)): x = spectrum(r.standard_normal((2, N)), band(a, b, 18)); y += rms(x) * np.exp(-6.9 * t / rt)
    y *= np.minimum(1, t / (first / 1000 * 2.2)) ** 1.5; y /= np.sqrt((y ** 2).sum(1).mean())
    for i in range(9): k = int((first * (1 + i * .8) + r.random() * first * .7) / 1000 * SR); g = .5 * .74 ** i; j = r.random(); y[0, k] += g * (1 - .6 * j) * r.choice([-1, 1]); y[1, min(N - 1, k + int(r.random() * 30))] += g * (.4 + .6 * j) * r.choice([-1, 1])
    y = spectrum(y, [(20, -18), (90, 0), (air / 2, 0), (air, -5), (min(air * 2, 22000), -20)]); _ir[space] = y; return y
def hash_(s): h = 5381; [h := (h * 33 + ord(c)) % 2 ** 31 for c in s]; return h
def place(x, space='room', dist=1.5, p=0., wet=None):
    """Put a dry sound in a room: distance softens it and brings up the echo."""
    x = pan(x, p) if x.ndim == 1 else x; near = 1 / max(.5, dist) ** .75; dry = spectrum(x, [(20, 0), (2500, 0), (12000, -min(16, 1.1 * dist)), (20000, -min(26, 1.8 * dist))]) if dist > 1 else x
    if SPACES.get(space) is None: return dry * near
    ir = impulse(space); w = SPACES[space][4] if wet is None else wet; L = x.shape[-1] + ir.shape[-1]; m = int(2 ** np.ceil(np.log2(L))); mid = x.mean(0) * .6; src = np.stack([mid + x[0] * .4, mid + x[1] * .4]); rev = np.fft.irfft(np.fft.rfft(src, m) * np.fft.rfft(ir, m), m)[:, :L]
    y = np.zeros((2, L)); y[:, :x.shape[-1]] += dry * near; return y + rev * w * 1.3 / max(.5, dist) ** .3

# ---------- small natural events ----------
def drop_hard(): f = rng.uniform(1800, 7500); return unit(click(rng.uniform(.0006, .0022), f * .6, min(f * 2.4, 20000)))
def bubble(f=None, d=None):  # a drop entering water: tiny tick, then an air bubble whose pitch rises as it shrinks
    f = f or rng.uniform(700, 4200); d = d or 9 / f * rng.uniform(2.2, 4.5); L = d * 5 + .004; t = tt(L); y = np.sin(2 * np.pi * f * (t + rng.uniform(.6, 2.6) * t * t / d * .12)) * np.exp(-t / d) * np.minimum(1, t / .0008); c = click(.0008, 3000, 14000) * .22; y[:len(c)] += c[:len(y)]; return unit(y)
def tick_wood(): return unit(modes(.05, [(rng.uniform(380, 900), 1, .008), (rng.uniform(1200, 2600), .5, .004)]) + np.pad(click(.001), (0, max(0, n_(.05) - len(click(.001)))))[:n_(.05)] * .4)
def grit(): f = rng.uniform(1600, 7000); return unit(click(rng.uniform(.0008, .004), f * .5, min(f * 2, 20000)))
def bank(fn, k=90): return [fn() for _ in range(k)]
def birdsong(kind=None):
    kind = rng.integers(0, 4) if kind is None else kind; out = []; s = 0
    base = rng.uniform(2600, 5200); reps = rng.integers(2, 7)
    for i in range(reps):
        L = [rng.uniform(.05, .11), rng.uniform(.12, .24), rng.uniform(.03, .05), rng.uniform(.16, .3)][kind]; t = tt(L); u = t / L
        f = base * [1 + .28 * np.sin(np.pi * u), 1.25 - .4 * u + .03 * np.sin(2 * np.pi * 38 * t), 1 + .5 * u, 1 + .16 * np.sin(2 * np.pi * rng.uniform(14, 26) * t)][kind] * (1 + .07 * rng.standard_normal())
        out.append((s, np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * u) ** .7 * (1 + .12 * np.sin(4 * np.pi * np.cumsum(f) / SR)), rng.uniform(.6, 1))); s += L + [.05, .09, .02, .14][kind] * rng.uniform(.7, 1.5)
    return join(*out)
def cricket(d): t = tt(d); f = rng.uniform(4100, 4900); r = rng.uniform(2.1, 3.0); ph = (t * r + rng.random()) % 1; gate = np.where(ph < .32, np.abs(np.sin(np.pi * ph / .32 * 3)), 0); return np.sin(2 * np.pi * f * t + .4 * np.sin(2 * np.pi * 31 * t)) * gate * drift(d, .3, .3, 1)
def pass_by(d=7., speed=1., wet=0., heavy=0.):  # a vehicle driving past: distance, panning, pitch fall, tyre hiss and engine
    t = tt(d); x = (t / d - .5) * 2 * 26 * speed * rng.choice([-1, 1]); r = np.sqrt(x * x + 16); g = 4 / r; tyre = noise(d, [(60, -14), (300, -4), (900, 0), (2200, -6), (6000, -20 + 14 * wet), (14000, -34 + 22 * wet)]); low = noise(d, [(25, -6), (70, 0), (160, -8), (500, -30)])
    f = rng.uniform(62, 88) * (1 - .4 * heavy) * (1 - .035 * np.tanh(x / 7) * np.sign(x[-1])); eng = sum(np.sin(2 * np.pi * np.cumsum(f * h) / SR + h) / h ** 1.1 for h in (1, 2, 3, 4, 6)); y = rms(tyre) * g ** 1.3 + rms(low) * .8 * g + rms(eng) * (.3 + .5 * heavy) * g ** 1.2; a = (np.clip(x / 14, -1, 1) * .85 + 1) * np.pi / 4; return fade(np.stack([y * np.cos(a), y * np.sin(a)]), .8, .8)
def murmur(d, voices=7, soft=1.):  # unintelligible talk from several people
    y = np.zeros((2, n_(d)))
    for _ in range(voices):
        f0 = rng.uniform(95, 215); syl = drift(d, rng.uniform(3.6, 5.2)) ** 2.2 * (drift(d, .45) > .42).astype(float); syl = np.maximum(0, spectrum(syl, [(1, 0), (40, 0), (90, -30), (400, -80)])); f = f0 * (1 + .18 * (drift(d, 2.4) - .5)); ph = np.cumsum(f) / SR; src = 2 * (ph % 1) - 1 + .12 * rng.standard_normal(n_(d)); a, b = rng.uniform(350, 700), rng.uniform(1000, 1900); m1, m2 = drift(d, 5), drift(d, 5)
        v = spectrum(src, band(a, a * 1.5, 14)) * m1 + spectrum(src, band(b, b * 1.35, 14)) * .5 * m2; y += pan(rms(v * syl) * rng.uniform(.4, 1), rng.uniform(-.9, .9))
    return spectrum(y, [(80, -20), (200, 0), (2500 * soft, -3), (6000 * soft, -26), (16000, -60)])
def thunder_(d=6.5, close=.5):
    t = tt(d); y = noise(d, [(18, -4), (45, 0), (120, -6), (500, -24 + 14 * close), (3000, -50 + 34 * close)], 2); e = np.zeros(n_(d))
    for s in np.sort(rng.random(9) ** 1.6 * d * .55): i = n_(s); u = t[:n_(d) - i]; e[i:] += rng.uniform(.3, 1) * np.minimum(1, u / .05) * np.exp(-u / rng.uniform(.5, 1.5))
    y = rms(y) * e; 
    if close > .3: c = noise(.7, band(500, 9000, 10), 2) * env(.7, .002, .09) * (.4 + .6 * np.abs(noise(.7, band(20, 60)))); y[:, :c.shape[1]] += c * close * 1.6
    return fade(unit(y), .004, 1.)

# ---------- environments: AMB[name](seconds) -> stereo ----------
def hum(d, f=50, hs=((1, 1), (2, .6), (3, .25), (4, .3), (6, .12), (8, .06))): t = tt(d); return sum(g * np.sin(2 * np.pi * f * h * t + h * 1.7) for h, g in hs) * drift(d, .4, .82, 1)
def tone(d, dark=0): return rms(noise(d, [(20, -10), (50, 0), (140, -5), (400, -15 - dark), (1500, -28 - dark), (6000, -42 - dark), (16000, -54)], 2))
def far_city(d, muffle=0): y = rms(noise(d, [(25, -8), (60, 0), (180, -4), (500, -11 - muffle), (1500, -20 - 2 * muffle), (5000, -38 - 2 * muffle), (16000, -70)], 2)); return y * drift(d, .35, .55, 1.15)
def events(d, every, make, gain=(.4, 1.), space=None, dist=(4, 12), first=None):
    y = np.zeros((2, n_(d) + 12 * SR)); t = (rng.uniform(.15, .7) * every) if first is None else first
    while t < d: s = make(); s = place(s, space, rng.uniform(*dist), rng.uniform(-.85, .85)) if space else (pan(s, rng.uniform(-.8, .8)) if s.ndim == 1 else s); i = n_(t); s = s[:, :y.shape[1] - i]; y[:, i:i + s.shape[1]] += s * rng.uniform(*gain); t += every * rng.uniform(.5, 1.6)
    return y[:, :n_(d)]
def rain(d, rate=2200, puddles=70, wash=1., bright=0.): return rms(noise(d, [(90, -34), (400, -17), (1200, -7), (3500, 0), (8000, -2 + bright), (15000, -9 + bright), (22000, -22)], 2)) * .16 * wash * drift(d, .5, .85, 1.1) + scatter(d, rate, bank(drop_hard, 160), (.02, .5)) + scatter(d, puddles, bank(bubble, 120), (.03, .55))
def gusts(d, rate=.35, whistle=.12):
    g = drift(d, rate) ** 1.6; y = noise(d, [(30, -12), (90, -2), (260, 0), (700, -8), (2200, -22), (9000, -46)], 2); hi = noise(d, band(500, 1500, 9), 2); w = np.zeros(n_(d))
    for f0 in (410, 640, 980): f = f0 * (1 + .3 * drift(d, .5)); w += np.sin(2 * np.pi * np.cumsum(f) / SR + 3 * np.cumsum(rng.standard_normal(n_(d))) / 260) * drift(d, .7) ** 3
    return rms(y) * (.3 + g) + rms(hi) * .5 * g ** 2 + pan(rms(w) * g ** 2 * whistle)
AMB = {
    'room_quiet': lambda d: tone(d, 4) + far_city(d, 16) * .35,
    'room_night': lambda d: tone(d, 8) * .9 + far_city(d, 20) * .3 + pan(rms(hum(d)) * .06, .4) + events(d, 7, lambda: spectrum(tick_wood(), [(60, 0), (900, 0), (4000, -24)]), (.15, .5), 'room', (3, 6)),
    'kitchen': lambda d: tone(d) * .7 + pan(rms(hum(d, 50, ((1, 1), (2, .9), (3, .4), (5, .2), (7, .1)))) * .55 + rms(noise(d, band(180, 700, 9))) * .16, .5) + far_city(d, 13) * .3 + events(d, 5.5, lambda: bubble(rng.uniform(900, 1700)), (.4, .9), 'kitchen', (1.5, 2.5)),
    'stairwell': lambda d: place(tone(d, 2), 'stairwell', 1, 0)[:, :n_(d)] * .55 + pan(rms(hum(d, 100, ((1, 1), (2, .7), (3, .5), (5, .3), (8, .2), (12, .1)))) * .13 * (.8 + .2 * drift(d, 6)), -.2) + far_city(d, 14) * .4 + events(d, 6, lambda: spectrum(sfx('door_close'), [(40, 0), (300, -4), (1500, -28)]), (.08, .22), 'stairwell', (9, 16)) + events(d, 5, lambda: bubble(rng.uniform(800, 1500)), (.05, .16), 'stairwell', (6, 10)),
    'street_day': lambda d: far_city(d) + events(d, 3.4, lambda: pass_by(rng.uniform(5, 8), rng.uniform(.8, 1.3), 0, rng.random() ** 3), (.35, .95), first=-2) + events(d, 3.2, birdsong, (.05, .14), 'street', (8, 18)) + murmur(d, 4) * .09,
    'street_night': lambda d: far_city(d, 5) * .75 + events(d, 8.5, lambda: pass_by(rng.uniform(7, 10), .8), (.2, .55)) + gusts(d, .3, .02) * .1 + pan(rms(hum(d, 100)) * .03, .3),
    'street_rain': lambda d: far_city(d, 4) * .5 + rain(d, 2600, 120) * 1.4 + events(d, 5, lambda: pass_by(rng.uniform(5, 8), 1, 1), (.4, .9), first=1),
    'courtyard': lambda d: far_city(d, 9) * .6 + events(d, 2.2, birdsong, (.12, .4), 'courtyard', (6, 16)) + murmur(d, 3) * .09 + gusts(d, .3, 0) * .14,
    'park': lambda d: far_city(d, 12) * .35 + events(d, 1.3, birdsong, (.12, .5), 'forest', (5, 18)) + leaves(d) * .5,
    'forest_day': lambda d: leaves(d) * .8 + events(d, 1.0, birdsong, (.12, .5), 'forest', (5, 22)) + gusts(d, .25, 0) * .16,
    'forest_night': lambda d: leaves(d) * .4 + sum(pan(cricket(d) * rng.uniform(.03, .13), rng.uniform(-1, 1)) for _ in range(9)) + events(d, 9, owl, (.2, .4), 'forest', (10, 20)),
    'rain_light': lambda d: rain(d, 700, 60, .45) * 1.2, 'rain_heavy': lambda d: rain(d, 5200, 130, 2.0, 2) + rms(noise(d, band(90, 500, 8), 2)) * .05,
    'rain_window': lambda d: spectrum(rain(d, 2400, 40, 1.4), [(60, 0), (500, -2), (1600, -10), (6000, -21), (18000, -36)]) * 1.5 + scatter(d, 26, [unit(modes(.06, [(rng.uniform(900, 2600), 1, .006), (rng.uniform(280, 520), .6, .012)])) for _ in range(80)], (.04, .4)) + tone(d, 6) * .06,
    'rain_roof': lambda d: spectrum(rain(d, 1500, 0, 1.), [(60, 0), (900, -3), (5000, -16), (16000, -30)]) + scatter(d, 240, [unit(modes(.09, [(rng.uniform(420, 1300), 1, .013), (rng.uniform(1500, 3600), .6, .008)])) for _ in range(110)], (.03, .4)),
    'storm': lambda d: rain(d, 4800, 90, 2.2, 1) + gusts(d, .45, .1) * .28 + events(d, 8, lambda: thunder_(6.5, rng.uniform(.1, .8)), (.7, 1.4), first=.6),
    'wind': lambda d: gusts(d), 'winter': lambda d: gusts(d, .3, .2) * .8 + rms(noise(d, band(3500, 11000, 10), 2)) * .05 * drift(d, .6) ** 2,
    'sea': lambda d: rms(noise(d, [(30, -4), (90, 0), (350, -7), (2000, -18), (9000, -34)], 2)) * .5 + sum(wave(d, i) for i in range(int(d / 4.5) + 2)) + gusts(d, .3, 0) * .12,
    'river': lambda d: rms(noise(d, [(90, -26), (300, -8), (900, 0), (2500, -5), (7000, -16), (18000, -34)], 2)) * .22 * drift(d, 1.5, .8, 1.1) + scatter(d, 170, bank(lambda: bubble(rng.uniform(350, 2200)), 160), (.03, .5)),
    'fire': lambda d: rms(noise(d, [(25, -4), (80, 0), (300, -10), (1500, -28)], 2)) * .3 * drift(d, 3, .5, 1.2) + scatter(d, 24, bank(grit, 80), (.05, 1.)) + scatter(d, 2.2, bank(tick_wood, 40), (.4, 1.6)) + rms(noise(d, band(2500, 9000, 9), 2)) * .02,
    'cafe': lambda d: place(murmur(d, 14, 1.2), 'hall', 1.5)[:, :n_(d)] + tone(d) * .25 + events(d, .9, lambda: sfx(rng.choice(['cup_down', 'clink', 'spoon'])), (.1, .4), 'hall', (3, 9)) + events(d, 9, lambda: rms(noise(1.8, band(2500, 9000, 10))) * env(1.8, .15, .9) * .5, (.2, .4), 'hall', (5, 7)),
    'office': lambda d: rms(noise(d, [(40, -6), (110, 0), (400, -7), (1500, -18), (6000, -34), (16000, -50)], 2)) * .6 + pan(rms(hum(d)) * .06) + events(d, .16, lambda: sfx('key'), (.03, .17), 'room', (3, 7)) + murmur(d, 3) * .1 + events(d, 9, lambda: spectrum(sfx('phone_ring'), [(100, -10), (3000, 0), (9000, -20)]), (.03, .06), 'hall', (9, 12)),
    'shop': lambda d: rms(noise(d, [(45, -3), (120, 0), (500, -9), (2500, -22), (9000, -40)], 2)) * .6 + place(murmur(d, 8), 'hall', 3)[:, :n_(d)] * .5 + events(d, 1.7, lambda: beep_(1250, .09), (.04, .09), 'hall', (7, 14)) + pan(rms(hum(d)) * .16, -.5),
    'metro': lambda d: place(murmur(d, 9), 'tunnel', 4)[:, :n_(d)] * .4 + rms(noise(d, [(20, 0), (55, 0), (140, -7), (600, -18), (3000, -32), (12000, -52)], 2)) * (.45 + .8 * drift(d, .16) ** 2) + events(d, .5, lambda: sfx('step_tile'), (.05, .2), 'tunnel', (5, 14)),
    'train': lambda d: rms(noise(d, [(20, -2), (50, 0), (160, -5), (700, -14), (3000, -28), (12000, -48)], 2)) * .8 * drift(d, .8, .8, 1.1) + events(d, .82, lambda: join((0, clack(), 1), (.13, clack(), .85)), (.45, .7), first=.1),
    'car_inside': lambda d: rms(noise(d, [(20, -2), (45, 0), (130, -5), (450, -16), (2000, -31), (9000, -50)], 2)) * drift(d, .5, .8, 1.1) + pan(rms(hum(d, 38, ((1, 1), (2, .8), (3, .4), (4, .3)))) * .5),
    'hospital': lambda d: tone(d) * .7 + rms(noise(d, band(150, 600, 9), 2)) * .22 + events(d, 1.02, lambda: beep_(990, .12), (.07, .09), 'corridor', (5, 5.1), first=.4) + place(murmur(d, 3), 'corridor', 6)[:, :n_(d)] * .12,
    'attic': lambda d: spectrum(gusts(d, .4, .3), [(50, 0), (700, -3), (3000, -20)]) * .6 + tone(d, 5) * .4 + events(d, 4, lambda: sfx('wood_creak'), (.1, .35), 'room', (3, 8)),
    'silence': lambda d: tone(d, 14) * .3}
def leaves(d): g = drift(d, .5, .25, 1); return rms(noise(d, [(300, -30), (1200, -10), (3500, 0), (8000, -3), (15000, -12)], 2)) * .3 * g ** 1.5 + scatter(d, 220, bank(grit, 90), (.01, .12)) * g
def wave(d, i): L = 9.; t = tt(L); e = np.minimum(1, t / 2.2) ** 2 * np.exp(-np.maximum(0, t - 2.4) / 1.6); y = rms(noise(L, [(100, -14), (500, -3), (1500, 0), (5000, -5), (14000, -18)], 2)) * e * rng.uniform(.6, 1.1); o = np.zeros((2, n_(d))); s = n_(max(0, i * 4.5 - 2 + rng.uniform(-.6, .6))); m = min(L * SR, o.shape[1] - s); m = int(max(0, m)); o[:, s:s + m] = y[:, :m]; return o
def owl(): p = []; [p.append((s, np.sin(2 * np.pi * np.cumsum(390 - 25 * tt(L) / L) / SR) * np.sin(np.pi * tt(L) / L) ** .8 + .1 * noise(L, band(350, 800)) * np.sin(np.pi * tt(L) / L), 1)) for s, L in ((0, .38), (.62, .14), (.84, .55))]; return join(*p)
def beep_(f, L): t = tt(L); return fade(np.sin(2 * np.pi * f * t) + .2 * np.sin(4 * np.pi * f * t), .004, .012) * .7
def clack(): return unit(modes(.3, [(72, 1, .06), (145, .7, .04), (410, .35, .02), (980, .2, .01)]) + np.pad(click(.003, 600, 5000), (0, n_(.3) - len(click(.003, 600, 5000)))) * .5)

# ---------- footsteps ----------
def crunch(L, count, lo, hi, tail=.5):  # snow, gravel, leaves: a burst of tiny breaks
    y = np.zeros(n_(L) + 4000)
    for _ in range(count): s = int(rng.beta(1.6, 2.6) * L * SR); g = click(rng.uniform(.0006, .005), rng.uniform(lo, lo * 2), rng.uniform(hi * .5, hi)); y[s:s + len(g)] += g[:len(y) - s] * rng.random() ** 2.2
    return y
def step(surface, weight=1.):
    """One footfall: heel, roll, ball of the foot. Every call is different."""
    S = {  # body resonances, click band and level, scuff band and level, heel-to-toe gap
        'concrete': ([(82, 1, .022), (165, .5, .014), (430, .2, .007)], (900, 6000, .5), (1800, 9000, .05)), 'tile': ([(96, .7, .018), (420, .3, .01), (1450, .25, .008)], (1600, 11000, .75), (2500, 12000, .04)),
        'wood': ([(104, 1, .05), (188, .8, .04), (330, .4, .022), (640, .16, .012)], (500, 3600, .3), (900, 5000, .04)), 'carpet': ([(70, 1, .03), (130, .5, .02)], (200, 1100, .12), (500, 3000, .06)),
        'metal': ([(118, .7, .08), (290, .7, .12), (710, .5, .1), (1630, .3, .07), (2890, .16, .05)], (1200, 8000, .4), (2000, 9000, .04)), 'grass': ([(65, .7, .028)], (300, 1500, .1), (1400, 9000, .3)), 'dirt': ([(74, 1, .032), (140, .4, .018)], (300, 1900, .22), (900, 6000, .13))}
    gap = rng.uniform(.075, .115); L = .42
    if surface in S:
        body, (cl, ch, cg), (sl, sh, sg) = S[surface]; hit = lambda k: unit(modes(.32, body)) * k + np.pad(click(.0028, cl, ch), (0, n_(.32)))[:n_(.32)] * cg * k; heel, toe = hit(1.), hit(rng.uniform(.38, .6)); sc = rms(noise(.2, band(sl, sh, 10))) * np.sin(np.pi * tt(.2) / .2) ** 2 * sg * 2.2
        y = join((.01, heel, 1), (.01 + gap, spectrum(toe, [(60, -3), (300, 0), (9000, 2)]), 1), (.02, sc, 1), (gap + .02, sc[::-1], .5))
    else:
        a, b, c, lvl, th = {'snow': (120, 500, 5200, 1., .28), 'gravel': (80, 900, 9500, 1.2, .3), 'leaves': (60, 1500, 13000, 1., .2), 'puddle': (0, 1, 1, 0, .4)}[surface]; y = join((0, unit(modes(.3, [(76, 1, .03), (150, .4, .02)])) * th, 1))
        if surface == 'puddle': w = rms(noise(.3, band(700, 9000, 9))) * env(.3, .012, .055) * .3; y = join((0, y, 1), (0, w, 1), *[(rng.uniform(.01, .2), bubble(rng.uniform(500, 2600)), rng.uniform(.08, .35)) for _ in range(14)])
        else: k1, k2 = crunch(.13, a, b, c), crunch(.15, int(a * .8), b, c); y = join((0, y, 1), (0, k1 / (np.abs(k1).max() + 1e-9), .8 * lvl), (gap + .03, k2 / (np.abs(k2).max() + 1e-9), .55 * lvl))
        if surface == 'snow': y = join((0, y, 1), (.03, rms(spectrum(rng.standard_normal(n_(.2)), band(500, 1700, 12))) * np.sin(np.pi * tt(.2) / .2) * (.5 + .5 * np.sin(2 * np.pi * 95 * tt(.2))) * .16, 1))
    return fade(unit(y, .8 * weight), .001, .05)

# ---------- single effects ----------
def creak(L, f0, f1, rough=1.):  # stick-slip friction: a pulse train that wanders, ringing a wooden or metal body
    t = tt(L); f = np.interp(t, np.linspace(0, L, 6), np.linspace(f0, f1, 6) * (1 + .25 * rng.standard_normal(6))); ph = np.cumsum(np.maximum(12, f)) / SR; tr = np.diff(np.floor(ph), prepend=0) * (1 + .4 * rng.standard_normal(len(t))); y = np.zeros(len(t))
    for c, g in ((520, 1), (930, .8), (1480, .6), (2350, .35), (3700, .15)): y += rms(spectrum(tr, band(c * .93, c * 1.07, 20))) * g
    return unit(y * np.sin(np.pi * t / L) ** .6 * (.5 + .5 * drift(L, 9)))
def knock_(hard=1.): f = rng.uniform(150, 172); y = modes(.35, [(f, 1, .035), (f * 1.62, .75, .026), (f * 2.7, .45, .016), (f * 4.4, .25, .009), (f * 7.1, .12, .005)]); c = click(.0016, 900, 5200); y[:len(c)] += c * .55 * hard; return unit(y)
def cloth(L=.35, g=1.): return rms(noise(L, [(200, -22), (900, -6), (3000, 0), (8000, -6), (16000, -18)])) * np.sin(np.pi * tt(L) / L) ** 1.3 * (.3 + .7 * drift(L, 22)) * .22 * g
def latch(): return join((0, unit(modes(.12, [(1350, 1, .012), (2750, .7, .009), (4600, .4, .006), (320, .5, .015)])), .7), (0, click(.001, 1800, 9000), .5), (.045, unit(modes(.12, [(980, 1, .014), (2200, .6, .01), (240, .7, .02)])), .8))
def ring_metal(fs, dec): return modes(dec * 5, [(f, 1 / (i + 1) ** .6, dec / (1 + i * .35)) for i, f in enumerate(fs)])
def whoosh_(L=.45, lo=300, hi=2600): t = tt(L); u = np.clip(t / L, 0, 1); y = sum(rms(noise(L, band(c * .75, c * 1.3, 14))) * np.exp(-((u - m) / .2) ** 2) for c, m in zip(np.geomspace(lo, hi, 5), (.25, .4, .5, .6, .75))); return unit(y * np.sin(np.pi * u) ** 1.5)
FX = {
    'knock': lambda n=3, gap=.21, hard=1.: join(*[(i * gap * rng.uniform(.93, 1.07), knock_(hard), rng.uniform(.82, 1)) for i in range(int(n))]), 'knock_metal': lambda n=3, gap=.22: join(*[(i * gap, unit(modes(.9, [(142, 1, .1), (318, .8, .14), (611, .5, .12), (1190, .35, .09), (2310, .2, .05)])), rng.uniform(.8, 1)) for i in range(int(n))]),
    'door_open': lambda: join((0, latch(), .75), (.12, creak(.85, 34, 62), .3), (.1, cloth(.9), .5), (.16, unit(modes(.3, [(88, 1, .05), (170, .5, .03)])), .3)), 'door_close': lambda: join((0, creak(.35, 60, 38), .12), (.33, unit(modes(.55, [(68, 1, .09), (124, .8, .06), (235, .5, .035), (520, .22, .016)])), 1), (.33, click(.004, 500, 5000), .4), (.37, latch(), .6)),
    'door_slam': lambda: join((0, unit(modes(.9, [(54, 1, .13), (104, .9, .09), (210, .6, .05), (470, .35, .025), (1100, .16, .01)])), 1), (0, click(.007, 300, 7000), .8), (.03, latch(), .5), (.06, sum(join((.03 * i, tick_wood(), .3 ** i), (.45, np.zeros(4), 1)) for i in range(4)), .3)),
    'lock': lambda: join((0, latch(), .7), (.16, unit(modes(.1, [(610, 1, .012), (1720, .6, .01)])), .6), (.31, latch(), 1)), 'keys': lambda: join(*[(rng.random() * .55, ring_metal([rng.uniform(2600, 5200), rng.uniform(6000, 9500), rng.uniform(10000, 14000)], .045), rng.uniform(.1, .4)) for _ in range(16)]),
    'switch': lambda: join((0, unit(modes(.05, [(1900, 1, .004), (3300, .7, .003), (420, .6, .008)])), .8), (.018, unit(modes(.05, [(1500, 1, .004), (2900, .5, .003)])), .5)), 'doorbell': lambda: join((0, ring_metal([660, 1330, 1985, 3320], .42), .5), (.42, ring_metal([524, 1050, 1580, 2630], .6), .5)),
    'phone_buzz': lambda: join(*[(s, rms(np.sign(np.sin(2 * np.pi * 172 * tt(.36))) * .4 + noise(.36, band(300, 2500, 9)) * .25) * np.minimum(1, np.minimum(tt(.36), .36 - tt(.36)) / .02) * .5, 1) for s in (0, .55)]), 'phone_ring': lambda: join(*[(i * .12, ring_metal([[988, 1319][i % 2], [1976, 2637][i % 2]], .09), .5) for i in range(8)]), 'notification': lambda: join((0, ring_metal([1175, 2350, 3525], .12), .5), (.11, ring_metal([1760, 3520], .2), .5)),
    'beep': lambda f=1800, L=.09: beep_(f, L), 'alarm': lambda n=4: join(*[(i * .25 + k * .07, beep_(2050, .045), .8) for i in range(int(n)) for k in range(2)]), 'key': lambda: join((0, unit(modes(.03, [(rng.uniform(1700, 2900), 1, .003), (430, .5, .006)])), .6), (.055, unit(modes(.03, [(rng.uniform(2200, 3600), 1, .002)])), .25)), 'typing': lambda L=1.6: join(*[(t, FX['key'](), rng.uniform(.5, 1)) for t in np.cumsum(rng.uniform(.06, .19, int(L / .125)))]), 'mouse_click': lambda: join((0, click(.0012, 1900, 9000), .7), (.075, click(.0009, 2600, 11000), .4)), 'shutter': lambda: join((0, click(.003, 900, 9000), .8), (.05, rms(noise(.05, band(1500, 7000))) * .15, 1), (.1, click(.004, 700, 7000), .9)),
    'screw': lambda n=5: join(*[(i * .17, creak(.12, 110, 160), .5) for i in range(int(n))]), 'drill': lambda L=.9: rms(sum(np.sin(2 * np.pi * np.cumsum(np.interp(tt(L), [0, .12, L - .12, L], [90, 410, 380, 120]) * h) / SR) / h for h in (1, 2, 3, 5, 7)) + noise(L, band(1500, 9000, 9)) * .5) * .32 * np.minimum(1, np.minimum(tt(L), L - tt(L)) / .05), 'cloth': cloth, 'bed_creak': lambda: join((0, creak(.42, 26, 48), .5), (.12, creak(.3, 70, 44), .22), (0, cloth(.5), .9)), 'wood_creak': lambda: creak(rng.uniform(.5, .9), 22, 46),
    'thud': lambda: unit(modes(.6, [(48, 1, .1), (92, .8, .06), (180, .4, .03)]) + np.pad(click(.005, 200, 2500), (0, n_(.6)))[:n_(.6)] * .35), 'body_fall': lambda: join((0, FX['thud'](), 1), (.09, FX['thud'](), .55), (0, cloth(.45), 1.3)), 'box_drop': lambda: join((0, unit(modes(.4, [(92, 1, .05), (210, .7, .03), (430, .4, .02)])), 1), (0, crunch(.12, 30, 400, 4000), .25), (.11, unit(modes(.3, [(110, 1, .04), (260, .5, .02)])), .35)), 'paper': lambda L=.5: crunch(L, int(170 * L), 1800, 14000) * .5 + np.pad(cloth(L, .8), (0, 4000)),
    'cup_down': lambda: join((0, unit(modes(.25, [(1320, 1, .025), (2840, .8, .02), (4700, .4, .012), (240, .6, .015)])), .7), (.03, unit(modes(.2, [(1500, 1, .02), (3100, .5, .014)])), .25)), 'clink': lambda: ring_metal([2350, 5480, 9100], .16) * .6, 'spoon': lambda: join(*[(i * .13, ring_metal([3150, 6900, 10800], .05), rng.uniform(.3, .6)) for i in range(3)]), 'glass_break': lambda: join((0, click(.006, 1500, 14000), 1), *[(rng.beta(1, 3.2) * .9, ring_metal([rng.uniform(2400, 6000), rng.uniform(6500, 11000), rng.uniform(11000, 15000)], rng.uniform(.015, .07)), rng.uniform(.06, .45)) for _ in range(75)]),
    'pour': lambda L=1.8: join((0, rms(noise(L, band(700, 6500, 9))) * .1 * fade(np.ones(n_(L)), .15, .3), 1), *[(t, bubble(rng.uniform(450, 900) * (1 + .9 * t / L)), rng.uniform(.12, .5)) for t in rng.random(int(75 * L)) * L]), 'drip': lambda: bubble(rng.uniform(950, 1700), .035), 'drips': lambda n=4: join(*[(t, bubble(rng.uniform(850, 1900), .03), rng.uniform(.5, 1)) for t in np.cumsum(rng.uniform(.25, .8, int(n)))]), 'raindrop': lambda: unit(modes(.07, [(rng.uniform(900, 2400), 1, .007), (rng.uniform(280, 520), .7, .014)])), 'splash': lambda: join((0, rms(noise(.7, band(400, 8000, 8))) * env(.7, .015, .13) * .32, 1), *[(rng.beta(1.2, 3) * .7, bubble(rng.uniform(350, 2400)), rng.uniform(.1, .5)) for _ in range(45)]),
    'whoosh': whoosh_, 'thunder': lambda close=.6: thunder_(6.5, close), 'gust': lambda: unit(gusts(3., .8, .1) * np.sin(np.pi * tt(3.) / 3) ** 1.2), 'car_pass': lambda wet=0.: unit(pass_by(5., 1.2, wet)), 'car_door': lambda: join((0, unit(modes(.4, [(74, 1, .06), (138, .8, .04), (310, .4, .02)])), 1), (.012, latch(), .4)), 'car_horn': lambda L=.6: fade(rms(sum(np.tanh(2 * np.sin(2 * np.pi * f * tt(L))) for f in (412, 516))) * .4, .015, .06), 'engine_start': lambda: join((0, rms(np.sin(2 * np.pi * 11 * tt(.9)) * noise(.9, band(200, 1800, 9))) * .3, 1), (.8, fade(rms(sum(np.sin(2 * np.pi * np.cumsum(np.interp(tt(2.2), [0, .25, .7, 2.2], [18, 62, 40, 36]) * h) / SR + h) / h ** .8 for h in (1, 2, 3, 4, 5, 6)) + noise(2.2, band(60, 700, 9)) * .7) * .35, .05, .7), 1)),
    'elevator_ding': lambda: ring_metal([1046, 2093, 3140, 5230], .4) * .7, 'elevator_doors': lambda: join((0, rms(noise(1.3, [(60, -4), (180, 0), (700, -9), (4000, -24)])) * np.sin(np.pi * tt(1.3) / 1.3) ** .5 * .22, 1), (1.24, FX['thud'](), .4)), 'clock_tick': lambda: join((0, unit(modes(.05, [(2650, 1, .004), (4300, .6, .003), (900, .3, .006)])), .6)), 'heartbeat': lambda: join((0, unit(modes(.3, [(46, 1, .05), (78, .5, .03)])), 1), (.27, unit(modes(.3, [(56, 1, .04), (90, .4, .025)])), .7)),
    'breath': lambda L=1.1: rms(noise(L, [(200, -20), (700, -4), (1700, 0), (4000, -8), (11000, -24)])) * np.sin(np.pi * tt(L) / L) ** 1.6 * .14, 'snore': lambda L=1.3: rms(spectrum(np.maximum(0, np.sin(2 * np.pi * np.cumsum(np.interp(tt(L), [0, L], [31, 24])) / SR)) ** 9 * (1 + .3 * noise(L)), [(40, -40), (120, -14), (320, 0), (800, -2), (1800, -13), (6000, -32)])) * np.sin(np.pi * tt(L) / L) ** 1.2 * .3, 'tv_static': lambda L=.5: rms(noise(L, band(900, 9000, 6))) * .2, 'glitch': lambda: join(*[(rng.random() * .22, beep_(rng.uniform(300, 5200), rng.uniform(.008, .035)), .35) for _ in range(9)], (0, FX['tv_static'](.26), .6)),
}
# ---- action sounds
def _pad(x, d): n = n_(d); return np.pad(x, (0, max(0, n - len(x))))[:n]
def gunshot_(): # muzzle crack, chest thump, rolling echo off the hills
    d = 2.6; crack = _pad(rms(noise(.09, [(80, -8), (400, 0), (3000, 0), (9000, -5), (18000, -16)])) * env(.09, .0004, .016), d); boom = _pad(modes(.5, [(62, 1, .07), (108, .8, .05), (190, .5, .03)]), d); tail = np.zeros(n_(d))
    for t0, g, f in ((.16, .22, 2600), (.33, .15, 1700), (.58, .1, 1100), (.95, .06, 800)): e = rms(noise(1.2, [(90, -8), (300, 0), (f, -5), (f * 3, -26)])) * env(1.2, .03, .24) * g; i = n_(t0); e = e[:len(tail) - i]; tail[i:i + len(e)] += e
    return unit(np.tanh(2.2 * (unit(crack) + .8 * unit(boom))) + tail)
def hawk_(L=.95): # gathering it up from the very bottom
    t = tt(L); f = np.interp(t, [0, L * .7, L], [36, 52, 66]); ph = np.cumsum(f) / SR; rattle = np.maximum(0, np.sin(2 * np.pi * ph)) ** 5 * (1 + .5 * noise(L, band(10, 60))); y = rms(noise(L, [(200, -16), (600, -2), (1300, 0), (2600, -5), (6000, -16), (14000, -30)])) * (.3 + rattle); return unit(y * np.interp(t, [0, .08, L * .75, L], [0, .6, 1, 0]))
def spit_(): return join((0, unit(modes(.06, [(190, 1, .012), (420, .6, .008)])), .7), (.004, unit(rms(noise(.16, [(700, -14), (2200, 0), (6500, -2), (15000, -12)])) * env(.16, .003, .035)), 1), (.03, whoosh_(.28, 700, 3800), .35))
def splat_(): return unit(join((0, unit(modes(.16, [(120, 1, .025), (260, .7, .018)])), .8), (0, unit(rms(noise(.2, band(500, 4200, 10))) * env(.2, .002, .03)), 1), *[(rng.uniform(.01, .16), bubble(rng.uniform(400, 1500), .03), rng.uniform(.15, .5)) for _ in range(9)]))
def screech_(L=1.5): # tyres letting go
    t = tt(L); w = drift(L, 9, -1, 1); y = sum(np.sin(2 * np.pi * np.cumsum(f * (1 + .035 * w) * np.interp(t, [0, .15, L], [.86, 1, .8])) / SR + i) * g for i, (f, g) in enumerate(((690, 1), (1045, .75), (1390, .5), (2110, .25)))); return unit((np.tanh(1.6 * y) * .5 + rms(noise(L, band(700, 5200, 10))) * .45) * np.interp(t, [0, .04, L * .55, L], [0, 1, .8, 0]) * (.7 + .3 * drift(L, 24)))
def glass_thump_(): return unit(join((0, unit(modes(.35, [(96, 1, .05), (178, .9, .04), (340, .6, .03), (910, .25, .02), (1650, .16, .012)])), 1), (0, click(.003, 300, 3000), .3), (.02, unit(modes(.2, [(2400, .3, .02), (3300, .2, .015)])), .12)))
def engine_run_(L=5., a=900., b=3800., shifts=2): # rpm climbs, drops at every gear change
    t = tt(L); n = int(shifts) + 1; rpm = np.zeros(len(t)); seg = L / n
    for i in range(n): m = (t >= i * seg) & (t < (i + 1) * seg + 1); u = np.clip((t[m] - i * seg) / seg, 0, 1); rpm[m] = (a if i == 0 else b * .55) + (b - (a if i == 0 else b * .55)) * u ** .7
    k = np.ones(n_(.06)) / n_(.06); rpm = np.convolve(np.pad(rpm, len(k), mode='edge'), k, 'same')[len(k):-len(k)]; ph = np.cumsum(rpm / 60 * 2) / SR; y = sum(np.sin(2 * np.pi * ph * h + h * h) / h ** .75 for h in (.5, 1, 1.5, 2, 3, 4, 5, 6, 8)); y = np.tanh(1.1 * rms(y)) + rms(noise(L, band(120, 1500, 9))) * .35; return unit(spectrum(y, [(30, -14), (70, 0), (500, -2), (1600, -11), (5000, -26), (14000, -46)]) * np.interp(t, [0, .06, L - .5, L], [0, 1, .8, 0]))
FX.update({'gunshot': gunshot_, 'hawk': hawk_, 'spit': spit_, 'splat': splat_, 'screech': screech_, 'glass_thump': glass_thump_, 'engine_run': engine_run_, 'ricochet': lambda: unit(join((0, unit(rms(noise(.12, band(900, 9000, 9))) * env(.12, .001, .02)), 1), (.01, np.sin(2 * np.pi * np.cumsum(np.interp(tt(.5), [0, .5], [rng.uniform(3000, 3900), rng.uniform(1300, 1800)])) / SR) * env(.5, .01, .12), .3), (.05, crunch(.4, 40, 700, 5000), .4))), 'kick_hit': lambda: unit(join((0, FX['thud'](), 1), (0, click(.006, 300, 3500), .7), (.0, cloth(.25), .8))),
    'riser': lambda L=2.: unit(whoosh_(L, 200, 1400) * np.linspace(.1, 1, n_(L)) ** 2 + .5 * np.sin(2 * np.pi * np.cumsum(np.interp(tt(L), [0, L], [48, 74])) / SR) * np.linspace(0, 1, n_(L)) ** 2), 'sub_hit': lambda: unit(modes(1.8, [(38, 1, .5), (57, .6, .3), (76, .3, .2)]) + _pad(click(.01, 80, 900), 1.8) * .4), 'zap': lambda: join((0, FX['switch'](), 1), (.02, beep_(1250, .05), .25))})
for _s in 'concrete tile wood carpet metal grass dirt snow gravel leaves puddle'.split(): FX['step_' + _s] = (lambda s: lambda weight=1.: step(s, weight))(_s)
def stone_(L=1.1): # тяжёлый бетон рывками едет по бетону
    t = tt(L); n = len(t); slip = np.zeros(n); p = 0.
    while p < L: i = int(p * SR); k = min(n - i, n_(.07)); slip[i:i + k] += np.exp(-np.arange(k) / SR / .018) * rng.uniform(.5, 1); p += rng.uniform(.012, .034)
    y = rms(noise(L, [(60, -10), (180, 0), (500, -3), (1400, -6), (3800, -4), (9000, -18)])) * slip + .5 * rms(noise(L, band(1800, 5200, 10))) * slip ** 2 + .6 * rms(noise(L, band(45, 130, 12))) * drift(L, 14, .3, 1)
    return unit(np.tanh(1.3 * y) * np.interp(t, [0, .05, L * .8, L], [0, 1, .85, 0]))
def sneeze_(): # вдох, вдох и «чхи»
    a = rms(noise(.34, band(900, 3600, 10))) * np.linspace(.05, .5, n_(.34)); t = tt(.42); v = sum(np.sin(2 * np.pi * np.cumsum(np.interp(t, [0, .05, .42], [190, 260, 120])) / SR * h) / h for h in range(1, 7)); b = (rms(noise(.42, [(500, -12), (1800, 0), (5200, 0), (12000, -10)])) + .55 * v) * env(.42, .004, .11)
    return unit(join((0, unit(a), .16), (.3, unit(b), 1)))
FX.update({'stone': stone_, 'sneeze': sneeze_})
def sfx(name, **k):
    if name not in FX: raise SystemExit(f'Unknown sound "{name}". Available: ' + ', '.join(sorted(FX)))
    return FX[name](**k)
def ambience(name, d):
    if name not in AMB: raise SystemExit(f'Unknown environment "{name}". Available: ' + ', '.join(sorted(AMB)))
    y = AMB[name](d); mid = spectrum(y.mean(0), [(10, -40), (32, -6), (55, 0), (130, 0), (300, -24), (900, -60)]) * .55; rest = spectrum(y, [(40, -50), (120, -12), (260, 0), (24000, 0)])
    return fade(rest + mid, .02, .02)  # lows in the middle, everything above keeps its width
