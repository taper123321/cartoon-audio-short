"""python timing.py voice.mp3 script.txt [--out web/timing.json]   -> a start and end frame for every word
Uses faster-whisper when installed. Otherwise lines the script up with the pauses in the recording."""
import argparse, json, re, sys
import numpy as np
from media import SR, read
FPS = 30
def syllables(w):
    w = re.sub(r"[^\w']", '', w.lower()); n = len(re.findall(r'[aeiouyаеёиоуыэюяіїє]+', w)); n -= bool(re.search(r'[^aeiouyl]e$', w)) and n > 1
    return max(1, n) + .08 * len(w) + (1.2 * len(re.findall(r'\d', w)))
def speech(m):
    n = SR // 100; e = np.sqrt((m[:len(m) // n * n].reshape(-1, n) ** 2).mean(1)); e = np.convolve(e, np.ones(3) / 3, 'same'); hi, lo = np.percentile(e, 92), np.percentile(e, 4); th = max(lo * 2.2, hi * .055); on = e > th; seg = []; i = 0
    while i < len(on):
        if on[i]:
            j = i
            while j < len(on) and on[j]: j += 1
            if seg and i - seg[-1][1] < 11: seg[-1][1] = j
            else: seg.append([i, j])
            i = j
        else: i += 1
    return [(a / 100, b / 100) for a, b in seg if b - a >= 6]
def align(words, seg):
    W, S = len(words), len(seg); wt = np.array([syllables(w) for w in words]); cum = np.r_[0, np.cumsum(wt)]; dur = np.array([b - a for a, b in seg]); k = dur.sum() / cum[-1]
    end = [2 if re.search(r'[.!?…]["”’)]*$', w) else 1 if re.search(r'[,;:—–-]["”’)]*$', w) else 0 for w in words]; inside = np.r_[0, np.cumsum([(0, .12, .7)[e] for e in end])]
    INF = 1e18; best = np.full((S + 1, W + 1), INF); back = np.zeros((S + 1, W + 1), int); best[0, 0] = 0
    for s in range(1, S + 1):
        gap = seg[s][0] - seg[s - 1][1] if s < S else 0
        for j in range(0, W + 1):
            stop = 0 if s == S or j == 0 else (0, .25, 1)[2 - end[j - 1]] * min(1.2, gap * 2.2); i = np.arange(0, j + 1); need = k * (cum[j] - cum[i]); c = best[s - 1, i] + (dur[s - 1] - need) ** 2 / (.06 + .12 * dur[s - 1]) + np.where(i < j, inside[max(0, j - 1)] - inside[i], .5 + 3 * dur[s - 1]) + stop; q = int(np.argmin(c)); best[s, j], back[s, j] = c[q], q
    out = []; j = W; cuts = []
    for s in range(S, 0, -1): i = back[s, j]; cuts.append((s - 1, i, j)); j = i
    for s, i, j in reversed(cuts):
        if i == j: continue
        a, b = seg[s]; t = a; u = (b - a) / (cum[j] - cum[i])
        for w in range(i, j): out.append((words[w], t, t + wt[w] * u)); t += wt[w] * u
    return out, float(best[S, W] / max(1, S))
def main():
    p = argparse.ArgumentParser(); p.add_argument('voice'); p.add_argument('script', nargs='?'); p.add_argument('--out', default='web/timing.json'); p.add_argument('--no-asr', action='store_true'); a = p.parse_args(); m = read(a.voice, 1)[0]; L = len(m) / SR; got = None; how = 'pauses'
    if not a.no_asr:
        try:
            from faster_whisper import WhisperModel
            s, _ = WhisperModel('small', compute_type='int8').transcribe(a.voice, word_timestamps=True); got = [(w.word.strip(), w.start, w.end) for x in s for w in x.words]; how = 'whisper'
        except ImportError: pass
    if got is None:
        if not a.script: raise SystemExit('No speech recognition installed, so the script text is needed.')
        words = [w for w in open(a.script, encoding='utf8').read().split() if re.search(r'\w', w)]; seg = speech(m)
        if not seg: raise SystemExit('No speech found in the recording.')
        got, score = align(words, seg); print(f'{len(seg)} spoken stretches, fit {score:.2f} (under 1 is good)')
    f = lambda t: int(round(t * FPS)); out = dict(fps=FPS, frames=f(L), seconds=round(L, 3), how=how, words=[{'w': w, 'from': f(s), 'to': max(f(e), f(s) + 1)} for w, s, e in got]); json.dump(out, open(a.out, 'w', encoding='utf8'), ensure_ascii=False, indent=1); line = []; print(f'{L:.2f} s = {out["frames"]} frames, {len(got)} words ({how})')
    for x in out['words']:
        line.append(x['w'])
        if re.search(r'[.!?,;:…]["”’)]*$', x['w']): print(f'  ..{x["to"]:4d}  ' + ' '.join(line)); line = []
    if line: print('        ' + ' '.join(line))
if __name__ == '__main__': main()
