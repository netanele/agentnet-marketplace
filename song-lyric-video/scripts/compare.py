"""Double-check the lyrics against what is actually sung.
usage: python3 -I compare.py <workdir> [tx.json]
Reads lyrics.txt + tx.json. Prints: lyric lines not heard, sung words/runs that are not in the lyrics
(intro/outro repeats etc., with times), and word swaps. Whisper mishears often: judge each item,
then tell the user briefly; never change the user's wording silently."""
import difflib, json, os, sys
sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lv_common import norm, read_lyrics, whisper_words

if len(sys.argv) < 2 or sys.argv[1] in ('-h', '--help'):
    print(__doc__); sys.exit(0)
W = sys.argv[1]; txp = sys.argv[2] if len(sys.argv) > 2 else os.path.join(W, 'tx.json')
lines = read_lyrics(W); words = whisper_words(json.load(open(txp)))
lw = [(norm(w), i, w) for i, l in enumerate(lines) for w in l['text'].split() if norm(w)]
A = [n for n, _, _ in lw]; B = [norm(w[0]) for w in words]
sm = difflib.SequenceMatcher(None, A, B, autojunk=False)
hit = [0] * len(lines); tot = [0] * len(lines)
for _, i, _ in lw: tot[i] += 1
extra, swaps, missing = [], [], []
for tag, i1, i2, j1, j2 in sm.get_opcodes():
    if tag == 'equal':
        for k in range(i1, i2): hit[lw[k][1]] += 1
    elif tag == 'insert':
        extra.append((words[j1][1], words[j2 - 1][2], ' '.join(w[0].strip() for w in words[j1:j2])))
    elif tag == 'delete':
        missing.append(' '.join(lw[k][2] for k in range(i1, i2)))
    else:
        lyr = ' '.join(lw[k][2] for k in range(i1, i2)); sung = ' '.join(w[0].strip() for w in words[j1:j2])
        close = difflib.SequenceMatcher(None, ''.join(A[i1:i2]), ''.join(B[j1:j2])).ratio()
        swaps.append((words[j1][1], lyr, sung, close))
        for k in range(i1, i2):
            if any(difflib.SequenceMatcher(None, A[k], B[j]).ratio() >= .6 for j in range(j1, j2)): hit[lw[k][1]] += 1
print('== Lyric lines NOT heard (0 words matched) ==')
for i, l in enumerate(lines):
    if tot[i] and hit[i] == 0: print(f'  [{l["sec"]}] {l["text"]}')
print('== Lyric lines weakly matched (<50%) ==')
for i, l in enumerate(lines):
    if tot[i] and 0 < hit[i] < tot[i] / 2: print(f'  {hit[i]}/{tot[i]} [{l["sec"]}] {l["text"]}')
print('== Sung but NOT in the lyrics (time, words) ==')
for a, b, t in extra: print(f'  {a:7.2f}-{b:7.2f}  {t}')
print('== Differences (time | lyrics -> heard | similarity) ==')
for t, lyr, sung, c in swaps: print(f'  {t:7.2f} | {lyr} -> {sung} | {c:.2f}{"  (probably mishearing)" if c >= .75 else ""}')
if missing:
    print('== Lyric words not heard inside otherwise-sung lines ==')
    for m in missing: print('  ' + m)
if words:
    last = words[-1][2]
    try:
        dur = json.load(open(os.path.join(W, 'song.json')))['dur']
        if dur - last > 8: print(f'NOTE: {dur - last:.0f}s of audio after the last heard word ({last:.1f}s). If there is singing there, re-run tx.py --from {max(0, last - 5):.0f} on the tail.')
    except Exception: pass
