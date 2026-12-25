"""Approval preview: each chosen background exactly as it will look (same darkening/blur/crop) with sample
lyric text in the final style and a numbered label. Output preview.jpg (2 columns) + pv<k>.jpg full size.
usage: python3 -I preview.py <workdir>
song.json "preview": [{"sec": "home", "tag": "1. ילדות", "title": true},
                      {"sec": "canada", "tag": "2. פזמון – קנדה", "lines": ["a", "b", "c"], "cur": 1, "ref": "ישעיהו מג, טז"}]
Then: open preview.jpg for the user and list the scenes in plain Hebrew. WAIT for explicit approval."""
import html, json, os, subprocess, sys
sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lv_common import chrome, load_cfg, page_html, title_html, FIT_JS, bg_filter, section_spec

if len(sys.argv) < 2 or sys.argv[1] in ('-h', '--help'):
    print(__doc__); sys.exit(0)
W = sys.argv[1]; cfg = load_cfg(W); scenes = cfg.get('preview') or []
if not scenes: raise SystemExit('song.json has no "preview" list')
os.makedirs(W + '/pv', exist_ok=True)
def run(c): r = subprocess.run(c, capture_output=True, text=True); r.returncode and sys.exit(r.stderr[-800:])
for k, s in enumerate(scenes):
    sp = section_spec(cfg, s['sec']); src = sp['src']; src = src if os.path.isabs(src) else os.path.join(W, src)
    run(['ffmpeg', '-y', '-v', 'error', '-i', src, '-vf', bg_filter(sp, 1, still=True), '-frames:v', '1', '-q:v', '2', f'{W}/pv/bg{k}.jpg'])
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=chrome()); pg = b.new_page(viewport={'width': 1920, 'height': 1080})
    pg.set_content(page_html(cfg, W).replace('</body>', '<div id="tag" style="position:absolute;top:24px;left:30px;font:600 34px sans-serif;color:#fff;background:rgba(0,0,0,.6);padding:6px 16px;border-radius:8px;direction:rtl"></div></body>'))
    pg.evaluate("document.fonts.load(\"900 72px 'Frank Ruhl Libre'\")"); pg.wait_for_timeout(1500)
    for k, s in enumerate(scenes):
        if s.get('title'): body = title_html(cfg)
        else:
            body = ''.join(f'<div class="ln{" cur" if j == s.get("cur", 0) else ""}">{html.escape(t)}</div>' for j, t in enumerate(s['lines']))
            if s.get('ref'): body += f'<div class="refln">({html.escape(s["ref"])})</div>'
        pg.evaluate('([h,t])=>{document.getElementById("c").innerHTML=h;document.getElementById("tag").textContent=t}', [body, s.get('tag', str(k + 1))])
        pg.evaluate(FIT_JS, [section_spec(cfg, s['sec']).get('layout', 'center'), cfg.get('text_top', 540)])
        pg.screenshot(path=f'{W}/pv/ov{k}.png', omit_background=True)
    b.close()
outs = []
for k in range(len(scenes)):
    run(['ffmpeg', '-y', '-v', 'error', '-i', f'{W}/pv/bg{k}.jpg', '-i', f'{W}/pv/ov{k}.png', '-filter_complex', '[0][1]overlay', '-q:v', '2', f'{W}/pv{k}.jpg'])
    outs.append(f'{W}/pv{k}.jpg')
if len(outs) % 2:
    run(['ffmpeg', '-y', '-v', 'error', '-f', 'lavfi', '-i', 'color=black:s=1920x1080', '-frames:v', '1', f'{W}/pv/black.jpg']); outs.append(f'{W}/pv/black.jpg')
n = len(outs); rows = n // 2
ins = sum((['-i', o] for o in outs), [])
fc = ''.join(f'[{i}]scale=960:540[s{i}];' for i in range(n)) + \
     ''.join(f'[s{2*r}][s{2*r+1}]hstack[r{r}];' for r in range(rows)) + \
     (''.join(f'[r{r}]' for r in range(rows)) + f'vstack={rows}[o]' if rows > 1 else '[r0]copy[o]')
run(['ffmpeg', '-y', '-v', 'error'] + ins + ['-filter_complex', fc, '-map', '[o]', '-q:v', '2', W + '/preview.jpg'])
print(W + '/preview.jpg', f'({len(scenes)} scenes)')
