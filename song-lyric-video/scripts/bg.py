"""Build the moving background video bgmove.mp4 (one image per section, cross-faded).
usage: python3 -I bg.py <workdir> [--dry-run] [--only segs|xfade] [--seg I] [--test-seconds N] [--jobs 4]
song.json "bg": {"<section>": {"src": "bg/x.jpg", "dark": .58, "blur": 2.5, "zoom": .05, "zoom_dir": "in|out",
                 "x": .5, "y": .5, "composed": false, "layout": "center|right"}}
Consecutive lines whose sections use the same src form one segment. Cut k = first line of the group - lead (0.6s),
or song.json "bg_cuts": [[t, "section"], ...] to set cuts by hand (first entry t=0).
xfade 1.5s centred on each cut; segment k = [cut_k-0.75, cut_k+1 +0.75] so the total equals the audio duration.
Each segment is its own ffmpeg (parallel); the xfade pass is separate (keep each command < 10 min)."""
import json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lv_common import load_cfg, bg_filter, section_spec

a = sys.argv
if len(a) < 2 or a[1] in ('-h', '--help'):
    print(__doc__); sys.exit(0)
W = a[1]; cfg = load_cfg(W); DUR = float(cfg['dur']); X = 1.5; H = X / 2
opt = lambda k, d=None: a[a.index(k) + 1] if k in a else d
dry = '--dry-run' in a; only = opt('--only'); one = opt('--seg'); test = opt('--test-seconds'); jobs = int(opt('--jobs', 4))
lead = float(cfg.get('bg_lead', 0.6))
if cfg.get('bg_cuts'):
    cuts = [(float(t), s) for t, s in cfg['bg_cuts']]
else:
    lines = json.load(open(W + '/lines.json', encoding='utf8'))
    miss = sorted({l['sec'] for l in lines if not section_spec(cfg, l['sec'])})
    if miss: raise SystemExit(f'song.json bg has no entry for sections: {miss}')
    cuts = []
    for l in lines:
        if l.get('start') is None: continue
        src = section_spec(cfg, l['sec'])['src']
        if not cuts or section_spec(cfg, cuts[-1][1])['src'] != src:
            cuts.append((0.0 if not cuts else l['start'] - lead, l['sec']))
segs = []
for k, (t, sec) in enumerate(cuts):
    st = 0.0 if k == 0 else t - H
    en = DUR if k == len(cuts) - 1 else cuts[k + 1][0] + H
    segs.append(dict(k=k, sec=sec, spec=section_spec(cfg, sec), st=st, en=en, out=f'{W}/seg{k}.mp4'))
for s in segs: print(f"seg{s['k']}: {s['st']:7.2f}-{s['en']:7.2f} ({s['en'] - s['st']:5.1f}s) [{s['sec']}] {s['spec'].get('src')}")
def seg_cmd(s, seconds=None):
    fr = round(((seconds or (s['en'] - s['st']))) * 25)
    src = s['spec']['src']; src = src if os.path.isabs(src) else os.path.join(W, src)
    out = s['out'] if not seconds else f"{W}/seg_test{s['k']}.mp4"
    return ['ffmpeg', '-y', '-v', 'error', '-loop', '1', '-framerate', '25', '-i', src, '-vf', bg_filter(s['spec'], fr),
            '-frames:v', str(fr), '-c:v', 'libx264', '-crf', '14', '-bf', '0', '-x264-params', 'ipratio=1.0:pbratio=1.0:aq-mode=0', '-preset', 'fast', out]
def run(cmd):
    if dry: print(' '.join(repr(c) if ' ' in c or "'" in c else c for c in cmd)); return 0
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode: print('FAILED:', cmd[-1], r.stderr[-800:])
    return r.returncode
if test:
    sys.exit(run(seg_cmd(segs[int(one or 0)], float(test))))
if only in (None, 'segs'):
    todo = [segs[int(one)]] if one is not None else segs
    with ThreadPoolExecutor(jobs) as ex: codes = list(ex.map(lambda s: run(seg_cmd(s)), todo))
    if any(codes): sys.exit(1)
if only in (None, 'xfade') and one is None:
    if len(segs) == 1:
        cmd = ['ffmpeg', '-y', '-v', 'error', '-i', segs[0]['out'], '-c', 'copy', '-t', f'{DUR:.3f}', W + '/bgmove.mp4']
    else:
        fc, prev = '', '[0]'
        for k in range(1, len(segs)):
            lab = '[v]' if k == len(segs) - 1 else f'[x{k}]'
            fc += f'{prev}[{k}]xfade=transition=fade:duration={X}:offset={cuts[k][0] - H:.3f}{lab};'; prev = lab
        cmd = ['ffmpeg', '-y', '-v', 'error'] + sum((['-i', s['out']] for s in segs), []) + \
              ['-filter_complex', fc[:-1], '-map', '[v]', '-c:v', 'libx264', '-crf', '14', '-bf', '0', '-x264-params', 'ipratio=1.0:pbratio=1.0:aq-mode=0', '-preset', 'fast', '-t', f'{DUR:.3f}', W + '/bgmove.mp4']
    sys.exit(run(cmd))
