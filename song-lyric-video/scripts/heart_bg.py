"""Heart-shaped background (used for "בית בליבי"): the photo shows sharp inside a gold heart, dim outside.
Writes bg/heart.png (2304x1296, composed) and heart.txt = the text-fit path in 1920x1080 coords (drawn a bit
smaller than the visible heart, so text stays inside while the image zooms).
usage: python3 -I heart_bg.py <workdir> <photo> [--tone sunset|plain]
song.json: "bg": {"sec": {"src": "bg/heart.png", "composed": true, "zoom": 0.05}}, "fit": {"heart": "heart.txt"}, "text_top": 489"""
import os, shutil, sys
sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lv_common import chrome
a = sys.argv
if len(a) < 3 or a[1] in ('-h', '--help'):
    print(__doc__); sys.exit(0)
W, photo = a[1], a[2]; tone = a[a.index('--tone') + 1] if '--tone' in a else 'sunset'
os.makedirs(W + '/bg', exist_ok=True); ext = os.path.splitext(photo)[1].lower() or '.jpg'
shutil.copy(photo, f'{W}/bg/heart_src{ext}')
def heart(cx, cy, s):
    P = lambda x, y: f'{cx + (x - 50) * s:.1f} {cy + (y - 50) * s:.1f}'
    return (f'M{P(50,90)} C{P(18,66)} {P(0,46)} {P(6,26)} C{P(12,6)} {P(40,2)} {P(50,22)} '
            f'C{P(60,2)} {P(88,6)} {P(94,26)} C{P(100,46)} {P(82,66)} {P(50,90)} Z')
HC = (1152, 660, 13.5); hp = heart(*HC); hpin = heart(HC[0], HC[1], 12.6)
out_path = heart(HC[0] / 1.2, HC[1] / 1.2, 12.2 / 1.2)
top = round(HC[1] / 1.2 - 6 * 12.2 / 1.2)
img = lambda st: f'<image href="heart_src{ext}" x="0" y="0" width="2304" height="1296" preserveAspectRatio="xMidYMid slice" style="{st}"/>'
outer, inner, tint = (('filter:brightness(.3) sepia(.7) saturate(1.4) blur(3px)', 'filter:brightness(.55) sepia(.45) saturate(1.3) blur(1px)',
                       '<rect width="2304" height="1296" fill="#3a1e00" opacity=".25"/>') if tone == 'sunset' else
                      ('filter:brightness(.26) saturate(.6) blur(3px)', 'filter:brightness(.5) blur(1px)', ''))
svg = f'''<html><body style="margin:0;background:#000"><svg width="2304" height="1296" xmlns="http://www.w3.org/2000/svg"><defs>
<clipPath id="h"><path d="{hp}"/></clipPath>
<linearGradient id="gold" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fff4c8"/><stop offset=".18" stop-color="#f3cf6b"/>
<stop offset=".38" stop-color="#b8862b"/><stop offset=".52" stop-color="#fbe9a6"/><stop offset=".7" stop-color="#c8952f"/>
<stop offset=".86" stop-color="#8c5c14"/><stop offset="1" stop-color="#f1d27a"/></linearGradient>
<filter id="glow" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="22"/></filter>
<radialGradient id="dim" cx="50%" cy="52%" r="38%"><stop offset="0" stop-color="#000" stop-opacity=".5"/><stop offset="1" stop-color="#000" stop-opacity="0"/></radialGradient>
<radialGradient id="v" cx="50%" cy="50%" r="70%"><stop offset="55%" stop-color="#000" stop-opacity="0"/><stop offset="100%" stop-color="#000" stop-opacity=".75"/></radialGradient></defs>
{img(outer)}<g clip-path="url(#h)">{img(inner)}</g>{tint}<rect width="2304" height="1296" fill="url(#dim)"/>
<path d="{hp}" fill="none" stroke="#e8b84a" stroke-width="30" filter="url(#glow)" opacity=".75"/>
<path d="{hp}" fill="none" stroke="#5a3a08" stroke-width="20" opacity=".8"/><path d="{hp}" fill="none" stroke="url(#gold)" stroke-width="15"/>
<path d="{hpin}" fill="none" stroke="url(#gold)" stroke-width="4" opacity=".9"/><rect width="2304" height="1296" fill="url(#v)"/></svg></body></html>'''
open(f'{W}/bg/heart.html', 'w').write(svg); open(f'{W}/heart.txt', 'w').write(out_path)
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=chrome()); pg = b.new_page(viewport={'width': 2304, 'height': 1296})
    pg.goto('file://' + os.path.abspath(f'{W}/bg/heart.html')); pg.wait_for_timeout(800); pg.screenshot(path=f'{W}/bg/heart.png'); b.close()
print(f'{W}/bg/heart.png  {W}/heart.txt  -> set "fit": {{"heart": "heart.txt"}}, "text_top": {top}')
