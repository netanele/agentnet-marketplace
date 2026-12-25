"""Find and download background photos from Wikimedia Commons (free licences).
usage:
  python3 -I wiki.py search <workdir> <tag> <query words...> [--n 12]   # landscape, width>=2400; thumbs -> cand/<id>.jpg
  python3 -I wiki.py sheet  <workdir>                                    # cand.html + cand.png contact sheet (for YOU to look at)
  python3 -I wiki.py get    <workdir> <id | "File:Title.jpg"> <bg/name.jpg> # full-res via API iiurlwidth=3840 (thumburl)
Generic User-Agent, no personal data. Do not hand-edit thumb URLs (that returned HTML error pages).
Licences/authors are kept in cand/cand.json and bg/credits.json (attribution if the video is posted publicly)."""
import html, json, os, re, sys, time, urllib.parse, urllib.request
sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
UA = 'lyric-video-maker/1.0 (personal use)'
API = 'https://commons.wikimedia.org/w/api.php?'
def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA}), timeout=60).read()
def api(**p):
    p.update(action='query', format='json'); return json.loads(get(API + urllib.parse.urlencode(p)))
def meta(ii, k):
    v = (ii.get('extmetadata') or {}).get(k, {}).get('value', ''); return re.sub(r'<[^>]+>', '', v)[:120]
def download(url, out):
    data = get(url)
    if not (data[:3] == b'\xff\xd8\xff' or data[:8] == b'\x89PNG\r\n\x1a\n'):
        raise SystemExit(f'not an image (got {data[:60]!r}) from {url}')
    open(out, 'wb').write(data)
a = sys.argv
if len(a) < 3 or a[1] in ('-h', '--help'):
    print(__doc__); sys.exit(0)
cmd, W = a[1], a[2]; C = os.path.join(W, 'cand'); os.makedirs(C, exist_ok=True)
cj = os.path.join(C, 'cand.json'); cand = json.load(open(cj)) if os.path.exists(cj) else []
if cmd == 'search':
    n = int(a[a.index('--n') + 1]) if '--n' in a else 12
    q = ' '.join(x for i, x in enumerate(a[4:], 4) if x != '--n' and a[i - 1] != '--n')
    r = api(generator='search', gsrnamespace=6, gsrlimit=n * 2, gsrsearch=q + ' filetype:bitmap', prop='imageinfo',
            iiprop='url|size|extmetadata', iiurlwidth=480)
    pages = sorted((r.get('query') or {}).get('pages', {}).values(), key=lambda p: p.get('index', 0))
    got = 0; have = {c['title'] for c in cand}
    for p in pages:
        ii = (p.get('imageinfo') or [{}])[0]
        if p['title'] in have or ii.get('width', 0) < 2400 or ii.get('width', 0) <= ii.get('height', 1) or not ii.get('thumburl'): continue
        cid = max([c['id'] for c in cand], default=-1) + 1
        try: download(ii['thumburl'], f'{C}/{cid}.jpg')
        except SystemExit as e: print(e); continue
        cand.append(dict(id=cid, tag=a[3], title=p['title'], w=ii['width'], h=ii['height'], lic=meta(ii, 'LicenseShortName'),
                         artist=meta(ii, 'Artist'), desc=meta(ii, 'ImageDescription')))
        print(f"{cid:4d} {a[3]:10s} {ii['width']}x{ii['height']} {p['title']}"); got += 1; time.sleep(0.3)
        if got >= n: break
    json.dump(cand, open(cj, 'w'), ensure_ascii=False, indent=1)
elif cmd == 'sheet':
    cells = ''.join(f'<div style="width:320px;height:222px"><img src="cand/{c["id"]}.jpg" style="width:320px;height:196px;object-fit:cover">'
                    f'<div>{c["id"]} {html.escape(c["tag"])}</div></div>' for c in cand)
    open(W + '/cand.html', 'w').write(f'<html><body style="margin:0;background:#111;color:#fff;font:15px sans-serif;display:flex;flex-wrap:wrap;width:1920px">{cells}</body></html>')
    from lv_common import chrome
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=chrome()); pg = b.new_page(viewport={'width': 1920, 'height': 1080})
        pg.goto('file://' + os.path.abspath(W + '/cand.html')); pg.wait_for_timeout(800)
        pg.screenshot(path=W + '/cand.png', full_page=True); b.close()
    print(W + '/cand.png', len(cand), 'candidates')
elif cmd == 'get':
    key, out = a[3], a[4]; out = out if os.path.isabs(out) else os.path.join(W, out)
    title = next((c['title'] for c in cand if str(c['id']) == key), key)
    r = api(titles=title, prop='imageinfo', iiprop='url|size|extmetadata', iiurlwidth=3840)
    ii = list(r['query']['pages'].values())[0]['imageinfo'][0]
    os.makedirs(os.path.dirname(out), exist_ok=True); download(ii.get('thumburl') or ii['url'], out)
    cp = os.path.join(W, 'bg', 'credits.json'); cr = json.load(open(cp)) if os.path.exists(cp) else {}
    cr[os.path.basename(out)] = dict(title=title, lic=meta(ii, 'LicenseShortName'), artist=meta(ii, 'Artist'), url=ii.get('descriptionurl'))
    json.dump(cr, open(cp, 'w'), ensure_ascii=False, indent=1); print(out, cr[os.path.basename(out)])
