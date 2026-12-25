"""Composite background + overlays + ORIGINAL audio -> .mov, verify audio, contact sheet, optional delivery.
usage: python3 -I compose.py <workdir> [--test-seconds N] [--deliver [--name "שם"]] [--sheet-only]
- audio is copied untouched (-c:a copy); container .mov (QuickTime has no sound for MP3-in-.mp4)
- 2.2s fade-out at the end, no fade-in (first frame = title = WhatsApp thumbnail)
- checks audio MD5 of source == output (skipped with --test-seconds)
- writes <workdir>/sheet.jpg (8 frames) -> LOOK at it before delivering
--deliver: quits QuickTime (overwriting an open file looks "stuck"), moves final.mov to
  ~/Downloads/"<title without niqqud> - קליפ מילים.mov" and opens it. Never deliver before the user approved the design."""
import json, os, re, shutil, subprocess, sys, time
sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lv_common import load_cfg

a = sys.argv
if len(a) < 2 or a[1] in ('-h', '--help'):
    print(__doc__); sys.exit(0)
W = a[1]; cfg = load_cfg(W); DUR = float(cfg['dur']); AUD = cfg['audio']
test = float(a[a.index('--test-seconds') + 1]) if '--test-seconds' in a else None
out = f'{W}/final_test.mov' if test else f'{W}/final.mov'
T = test or DUR
def sh(cmd): return subprocess.run(cmd, capture_output=True, text=True)
if '--sheet-only' not in a:
    fc = f'[1]fps=25,format=rgba[ov];[0][ov]overlay=format=auto,fade=t=out:st={DUR - 2.2:.2f}:d=2.2,format=yuv420p[v]'
    r = sh(['ffmpeg', '-y', '-v', 'error', '-i', W + '/bgmove.mp4', '-f', 'concat', '-safe', '0', '-i', W + '/ov/list.txt', '-i', AUD,
            '-filter_complex', fc, '-map', '[v]', '-map', '2:a', '-c:v', 'libx264', '-crf', '17', '-bf', '0', '-x264-params', 'ipratio=1.0:pbratio=1.0:aq-mode=0', '-preset', 'medium',
            '-c:a', 'copy', '-t', f'{T:.3f}', '-movflags', '+faststart', out])
    if r.returncode: raise SystemExit('ffmpeg failed: ' + r.stderr[-1500:])
    if not test:
        m1 = sh(['ffmpeg', '-v', 'error', '-i', AUD, '-map', '0:a', '-c', 'copy', '-f', 'md5', '-']).stdout.strip()
        m2 = sh(['ffmpeg', '-v', 'error', '-i', out, '-map', '0:a', '-c', 'copy', '-f', 'md5', '-']).stdout.strip()
        print('audio identical:', m1 == m2, m1, m2)
        if m1 != m2: raise SystemExit('AUDIO DIFFERS from the source - do not deliver')
print(sh(['ffprobe', '-v', 'error', '-show_entries', 'format=duration,size:stream=codec_name,width,height', '-of', 'compact', out]).stdout)
lines = json.load(open(W + '/lines.json', encoding='utf8'))
ts = [0.5] + [l['start'] + 0.6 for l in lines[:: max(1, len(lines) // 6)]][:6] + [T - 3]
ts = sorted({round(min(max(t, 0), T - 0.5), 2) for t in ts})[:8]
while len(ts) < 8: ts.append(round(T - 1, 2))
jpgs = []
for i, t in enumerate(ts):
    j = f'{W}/sheet_{i}.jpg'; sh(['ffmpeg', '-y', '-v', 'error', '-ss', str(t), '-i', out, '-frames:v', '1', '-vf', 'scale=640:-2', j]); jpgs.append(j)
sh(['ffmpeg', '-y', '-v', 'error'] + sum((['-i', j] for j in jpgs), []) + ['-filter_complex', '[0][1][2][3]hstack=4[a];[4][5][6][7]hstack=4[b];[a][b]vstack', W + '/sheet.jpg'])
for j in jpgs: os.remove(j)
print('frames at', ts, '->', W + '/sheet.jpg')
if '--deliver' in a and not test:
    name = a[a.index('--name') + 1] if '--name' in a else re.sub(r'[֑-ׇ]', '', cfg['title'])
    dest = os.path.expanduser(f'~/Downloads/{name} - קליפ מילים.mov')
    subprocess.run(['osascript', '-e', 'tell application "QuickTime Player" to quit'], capture_output=True); time.sleep(1.5)
    shutil.move(out, dest); subprocess.run(['open', dest]); print('delivered:', dest)
