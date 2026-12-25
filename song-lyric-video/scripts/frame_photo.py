"""Personal photo background (e.g. a parent): photo in a gold frame on the LEFT, blurred copy behind,
text goes in the right half. Output 3840x2160 PNG (already darkened -> use "composed": true, "layout": "right").
usage: python3 -I frame_photo.py <workdir> <photo> <bg/out.png>
song.json: "bg": {"dad": {"src": "bg/dad_framed.png", "composed": true, "layout": "right", "zoom": 0.03}}"""
import os, shutil, sys
sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lv_common import chrome
if len(sys.argv) < 4 or sys.argv[1] in ('-h', '--help'):
    print(__doc__); sys.exit(0)
W, photo, out = sys.argv[1:4]; out = out if os.path.isabs(out) else os.path.join(W, out)
os.makedirs(W + '/bg', exist_ok=True)
ext = os.path.splitext(photo)[1].lower() or '.jpg'
shutil.copy(photo, f'{W}/bg/person_src{ext}')
GOLD = 'linear-gradient(135deg,#fff4c8,#f3cf6b 18%,#b8862b 38%,#fbe9a6 52%,#c8952f 70%,#8c5c14 86%,#f1d27a)'
page = f'''<html><body style="margin:0;background:#000;width:1920px;height:1080px;overflow:hidden;position:relative">
<div style="position:absolute;inset:-60px;background:url(person_src{ext}) center/cover;filter:blur(28px) brightness(.4) saturate(.9)"></div>
<div style="position:absolute;inset:0;background:radial-gradient(ellipse at 50% 50%,rgba(0,0,0,0) 50%,rgba(0,0,0,.7) 100%)"></div>
<div style="position:absolute;left:110px;top:120px;width:820px;height:840px;padding:14px;box-sizing:border-box;background:{GOLD};
 border-radius:10px;box-shadow:0 0 40px rgba(232,184,74,.55),0 20px 50px rgba(0,0,0,.8)">
 <div style="width:100%;height:100%;background:url(person_src{ext}) center/cover;border-radius:4px;box-shadow:inset 0 0 0 3px rgba(90,58,8,.8)"></div></div>
</body></html>'''
open(f'{W}/bg/person_frame.html', 'w').write(page)
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=chrome())
    pg = b.new_page(viewport={'width': 1920, 'height': 1080}, device_scale_factor=2)
    pg.goto('file://' + os.path.abspath(f'{W}/bg/person_frame.html')); pg.wait_for_timeout(800)
    pg.screenshot(path=out); b.close()
print(out, '(check the face is not cut by the frame: adjust background-position in bg/person_frame.html if needed)')
