"""Screenshot an HTML file with the Playwright headless shell.
usage: python3 -I shot.py <page.html> <out.png> [width height] [--full]"""
import os, sys
sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lv_common import chrome
a = [x for x in sys.argv[1:] if x != '--full']
if len(a) < 2 or a[0] in ('-h', '--help'):
    print(__doc__); sys.exit(0)
w, h = (int(a[2]), int(a[3])) if len(a) >= 4 else (1920, 1080)
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=chrome()); pg = b.new_page(viewport={'width': w, 'height': h})
    pg.goto('file://' + os.path.abspath(a[0])); pg.wait_for_timeout(1500)
    pg.screenshot(path=a[1], full_page='--full' in sys.argv); b.close()
print(a[1])
