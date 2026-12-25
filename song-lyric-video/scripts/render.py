"""Render the text overlays as transparent 1920x1080 PNGs + ov/list.txt (concat demuxer with durations).
usage: python3 -I render.py <workdir>
Needs song.json (title, dur, theme, bg sections), lines.json (fixed by hand after align.py), optional refs.json
({"last line of a verse": "ספר פרק, פסוק"} -> source line in parentheses under that line).
States: title from 0.0 (no fade-in: the WhatsApp thumbnail is the title) -> each line highlighted when it
STARTS being sung (start-0.05) with its whole stanza shown -> title again in any instrumental gap > mid_title_gap
(default 10s) -> final title at min(last end+1, dur-2.5).
Layout per section from song.json bg.<sec>.layout: "center" (default) or "right" (text in the right half,
for a framed photo on the left). fit {"heart": "heart.txt"} fits text inside that SVG path instead."""
import glob, html, json, os, sys
sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lv_common import chrome, load_cfg, page_html, title_html, FIT_JS, section_spec

if len(sys.argv) < 2 or sys.argv[1] in ('-h', '--help'):
    print(__doc__); sys.exit(0)
W = sys.argv[1]; cfg = load_cfg(W); DUR = float(cfg['dur'])
lines = json.load(open(W + '/lines.json', encoding='utf8'))
bad = [l['text'] for l in lines if l.get('start') is None or l.get('end') is None]
if bad: raise SystemExit('lines.json has lines without start/end - fix by hand first:\n  ' + '\n  '.join(bad))
refs = json.load(open(W + '/refs.json', encoding='utf8')) if os.path.exists(W + '/refs.json') else {}
GAP = float(cfg.get('mid_title_gap', 10)); TOP = cfg.get('text_top', 540)
st = {}
for i, l in enumerate(lines): st.setdefault(l['stanza'], []).append(i)
def layout(sec): return section_spec(cfg, sec).get('layout', 'center')
def ln(j, i):
    t = lines[j]['text']; r = refs.get(t)
    d = f'<div class="ln{" cur" if j == i else (" past" if j < i else "")}">{html.escape(t)}</div>'
    return d + (f'<div class="refln">({html.escape(r)})</div>' if r else '')
def stanza_html(i): return ''.join(ln(j, i) for j in st[lines[i]['stanza']])
TITLE = title_html(cfg)
states = [(0.0, TITLE, layout(lines[0]['sec']))]
def push(t, body, lay):
    t = max(t, states[-1][0] + 0.3)          # monotonic, never a negative duration
    states.append((t, body, lay))
for i, l in enumerate(lines):
    if i > 0 and l['start'] - lines[i - 1]['end'] > GAP:
        push(lines[i - 1]['end'] + 2.0, TITLE, layout(lines[i - 1]['sec']))
    push(max(l['start'] - 0.05, 0), stanza_html(i), layout(l['sec']))
push(min(lines[-1]['end'] + 1.0, DUR - 2.5), TITLE, layout(lines[-1]['sec']))
if states[-1][0] >= DUR - 0.5: raise SystemExit('end title starts after the audio ends: check lines.json / dur')
for f in glob.glob(W + '/ov/s*.png'): os.remove(f)
os.makedirs(W + '/ov', exist_ok=True)
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=chrome()); pg = b.new_page(viewport={'width': 1920, 'height': 1080})
    pg.set_content(page_html(cfg, W))
    pg.evaluate("document.fonts.load(\"900 72px 'Frank Ruhl Libre'\")"); pg.wait_for_timeout(1500)
    lst = open(W + '/ov/list.txt', 'w'); small = []
    for k, (t, body, lay) in enumerate(states):
        pg.evaluate('h=>{document.getElementById("c").innerHTML=h}', body)
        s = pg.evaluate(FIT_JS, [lay, TOP])
        if s < 0.6: small.append((k, round(s, 2)))
        f = f'{W}/ov/s{k:03d}.png'; pg.screenshot(path=f, omit_background=True)
        end = states[k + 1][0] if k + 1 < len(states) else DUR
        lst.write(f"file '{f}'\nduration {end - t:.3f}\n")
    lst.write(f"file '{f}'\n"); lst.close(); b.close()
print(f'{len(states)} states -> {W}/ov/list.txt')
for k, (t, body, lay) in enumerate(states): print(f'  s{k:03d} {t:7.2f} {lay}')
if small: print('text shrunk a lot (consider splitting the line/stanza):', small)
