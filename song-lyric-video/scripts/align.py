"""Align lyrics.txt to tx.json -> lines.json (start/end per line).
usage: python3 -I align.py <workdir>
difflib match of normalized Hebrew words; line start = word-length heuristic blended with the
spectral-flux onset peak near the first word. Then REVIEW the printed table and fix lines.json by hand:
  !!  no word matched (start=None)  -> must fix, render.py refuses to run
  ?   1-2 words matched, duration <0.8s, gap >8s before it, or start earlier than the previous line
Use peak.py (flux/RMS) and the words in tx.json around the line to pick the true start."""
import difflib, json, os, re, sys
import numpy as np
sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lv_common import norm, read_lyrics, whisper_words

if len(sys.argv) < 2 or sys.argv[1] in ('-h', '--help'):
    print(__doc__); sys.exit(0)
W = sys.argv[1]
words = whisper_words(json.load(open(W + '/tx.json')))
lines = read_lyrics(W)
lw = [(norm(w), i) for i, l in enumerate(lines) for w in l['text'].split() if norm(w)]
A = [n for n, _ in lw]; B = [norm(w[0]) for w in words]
sm = difflib.SequenceMatcher(None, A, B, autojunk=False); match = {}
for a, b, n in sm.get_matching_blocks():
    for k in range(n): match[a + k] = b + k
for tag, i1, i2, j1, j2 in sm.get_opcodes():
    if tag == 'replace':
        for i in range(i1, i2):
            best = max(((difflib.SequenceMatcher(None, A[i], B[j]).ratio(), j) for j in range(j1, j2)), default=None)
            if best and best[0] >= 0.6: match[i] = best[1]
x = np.fromfile(W + '/mono.f32', dtype=np.float32); hop = 160; n = 1024
fr = np.lib.stride_tricks.sliding_window_view(x, n)[::hop] * np.hanning(n)
mag = np.log1p(np.abs(np.fft.rfft(fr, axis=1)) * 10)
flux = np.r_[0, np.maximum(0, np.diff(mag, axis=0)).sum(1)]; flux = np.convolve(flux, np.ones(5) / 5, 'same')
def est(w): k = len(re.sub(r'[^א-ת]', '', w)); return min(.9, max(.4, .09 * k + .25))
for i, l in enumerate(lines):
    m = [match[k] for k, (nm, li) in enumerate(lw) if li == i and k in match]
    l['matched'] = len(m)
    if not m: l['start'] = l['end'] = None; continue
    w0 = words[min(m)]; l['end'] = words[max(m)][2]
    heur = max(w0[1], w0[2] - est(w0[0]))
    ia, ib = int((w0[1] - .15) * 100), int(max(w0[1] + .1, w0[2] - .2) * 100)
    seg = flux[max(ia, 0):ib]
    if len(seg) < 3: l['start'] = heur; continue
    k = int(np.argmax(seg)); prom = seg[k] / np.median(flux[max(0, ia - 300):ib + 300]); t = (max(ia, 0) + k) / 100
    l['start'] = t if prom >= 1.8 else (t + heur) / 2 if prom >= 1.2 else heur
json.dump(lines, open(W + '/lines.json', 'w'), ensure_ascii=False, indent=1)
prev = None; bad = 0
for i, l in enumerate(lines):
    s, e = l['start'], l['end']; flag = ''
    if s is None: flag = '!!'; bad += 1
    else:
        nw = sum(1 for w in l['text'].split() if norm(w))
        if (l['matched'] < nw and l['matched'] <= 2) or e - s < .8: flag = '?'
        if prev and prev['end'] is not None and (s - prev['end'] > 8 or s < prev['start']): flag = '?'
    print(f"{i:3d} {flag:2s} {'' if s is None else f'{s:7.2f}':>7} {'' if e is None else f'{e:7.2f}':>7}  m={l['matched']}  st={l['stanza']:2d} [{l['sec']}] {l['text'][:40]}")
    if s is not None: prev = l
if bad: print(f'\n{bad} line(s) unmatched: set start/end by hand in lines.json (see peak.py)')
