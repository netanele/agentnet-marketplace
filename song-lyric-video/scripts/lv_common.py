"""Shared helpers for the song-lyric-video scripts.
Scripts add their own folder to sys.path, so this works under python3 -I."""
import glob, json, os, re

WORK_ROOT = os.path.expanduser('~/song-videos-work')
VENV_PY = os.path.join(WORK_ROOT, 'venv/bin/python')
CREDIT = 'נכתב ע״י נתנאל אלבז'
FONT_URL = "https://fonts.googleapis.com/css2?family=Frank+Ruhl+Libre:wght@400;500;700;900&display=block"

def chrome():
    """Newest Playwright headless-shell on this Mac (glob fallback)."""
    pats = ['~/Library/Caches/ms-playwright/chromium_headless_shell-*/chrome-headless-shell-mac-arm64/chrome-headless-shell',
            '~/Library/Caches/ms-playwright/chromium-*/chrome-mac*/Chromium.app/Contents/MacOS/Chromium']
    for p in pats:
        hits = glob.glob(os.path.expanduser(p))
        if hits:
            return sorted(hits, key=lambda h: int((re.findall(r'-(\d+)/', h) or ['0'])[-1]))[-1]
    raise SystemExit('No Playwright chromium found. Run: python3 -m playwright install chromium-headless-shell')

def load_cfg(W):
    p = os.path.join(W, 'song.json')
    if not os.path.exists(p):
        raise SystemExit(f'missing {p} (run setup.py first)')
    return json.load(open(p, encoding='utf8'))

def save_cfg(W, cfg):
    json.dump(cfg, open(os.path.join(W, 'song.json'), 'w', encoding='utf8'), ensure_ascii=False, indent=1)

FIN = {'ך': 'כ', 'ם': 'מ', 'ן': 'נ', 'ף': 'פ', 'ץ': 'צ'}
def norm(s):
    """Loose Hebrew key: no niqqud/punctuation, no ו/י, final letters folded."""
    s = re.sub(r'[֑-ׇ]', '', s); s = re.sub(r'[^א-ת]', '', s)
    s = s.replace('ו', '').replace('י', '')
    return s[:-1] + FIN.get(s[-1], s[-1]) if s else s

def read_lyrics(W):
    """lyrics.txt -> [{text, sec, stanza}].
    [name]  = new screen (stanza); name picks the background in song.json "bg".
    [+name] = SAME screen continues, but the background changes to name."""
    lines = []; sec = None; stanza = 0
    for raw in open(os.path.join(W, 'lyrics.txt'), encoding='utf8').read().split('\n'):
        raw = raw.strip()
        if not raw or raw.startswith('#'):
            continue
        if raw.startswith('[') and raw.endswith(']'):
            name = raw[1:-1].strip()
            if name.startswith('+'):
                name = name[1:].strip()
            else:
                stanza += 1
            sec = name; continue
        lines.append({'text': raw, 'sec': sec, 'stanza': stanza})
    return lines

def whisper_words(tx):
    return [(w['word'], w['start'], w['end']) for s in tx['segments'] for w in s.get('words', [])]

# Colour themes: current-line colour, its glow, title colour, ornament colour.
THEMES = {
    'gold':  dict(cur='#ffe08a', glow='255,200,90',  title='#ffe7a3', orn='#e9c46a'),   # religious / father
    'peach': dict(cur='#ffd9b0', glow='255,170,120', title='#ffe1c2', orn='#f0b98a'),   # mother
    'pink':  dict(cur='#ffc9de', glow='255,140,190', title='#ffe0ec', orn='#f5a8c8'),   # daughter
    'sky':   dict(cur='#bfe3ff', glow='120,180,255', title='#e2f2ff', orn='#9cc9f0'),   # son / sea / calm
}

def css(cfg):
    th = dict(THEMES.get(cfg.get('theme', 'gold'), THEMES['gold']))
    th.update(cfg.get('theme_override', {}))
    t1 = cfg.get('title_px', 150)
    return f'''
@import url('{FONT_URL}');
html,body{{margin:0;width:1920px;height:1080px;background:transparent;overflow:hidden}}
body{{direction:rtl;font-family:'Frank Ruhl Libre',serif;color:#fff;text-align:center}}
#c{{position:absolute;top:var(--top,540px);transform:translateY(-50%);display:flex;flex-direction:column;align-items:center;left:0;right:0}}
#c.right{{left:960px;right:40px}}
.ln{{font-size:calc(60px*var(--s,1));line-height:1.55;font-weight:700;color:rgba(255,255,255,.85);-webkit-text-stroke:1.5px rgba(0,0,0,.55);paint-order:stroke fill;text-shadow:0 3px 14px rgba(0,0,0,.95),0 0 4px #000;white-space:nowrap}}
.ln.past{{color:rgba(255,255,255,.72)}}
.ln.cur{{color:{th['cur']};font-weight:900;font-size:calc(72px*var(--s,1));-webkit-text-stroke:2px rgba(40,20,0,.7);text-shadow:0 0 28px rgba({th['glow']},.55),0 3px 14px #000,0 0 4px #000}}
.refln{{font-size:calc(38px*var(--s,1));line-height:1.4;font-weight:500;color:{th['orn']};white-space:nowrap;text-shadow:0 2px 10px #000,0 0 4px #000}}
.title .t1{{font-size:calc({t1}px*var(--s,1));font-weight:900;color:{th['title']};white-space:nowrap;text-shadow:0 0 40px rgba({th['glow']},.6),0 6px 24px #000}}
.title .orn{{font-size:calc(48px*var(--s,1));color:{th['orn']};margin-top:10px;text-shadow:0 2px 10px #000}}
.cr{{font-size:calc(44px*var(--s,1));font-weight:500;color:#fff;margin-top:36px;text-shadow:0 2px 12px #000,0 0 4px #000;white-space:nowrap}}
'''

def title_html(cfg):
    import html as H
    return (f'<div class="title"><div class="t1">{H.escape(cfg["title"])}</div>'
            f'<div class="orn">{H.escape(cfg.get("ornament", "✦"))}</div>'
            f'<div class="cr">{H.escape(cfg.get("credit", CREDIT))}</div></div>')

# Text fit: shrink --s until every glyph box is inside a rectangle, or inside an SVG path (#hp).
FIT_JS = '''([mode, top]) => { const c=document.getElementById("c");
 c.className = mode==="right" ? "right" : ""; c.style.setProperty("--top", top+"px");
 const P=document.getElementById("hp");
 const R = mode==="right" ? [1000,110,1880,970] : [170,110,1750,970];
 const inside=(x,y)=> P ? P.isPointInFill(new DOMPoint(x,y)) : (x>=R[0]&&x<=R[2]&&y>=R[1]&&y<=R[3]);
 const ok=()=>{for(const e of c.querySelectorAll(".ln,.refln,.t1,.orn,.cr")){const r=document.createRange();r.selectNodeContents(e);
   for(const q of r.getClientRects()){for(const [x,y] of [[q.left,q.top],[q.right,q.top],[q.left,q.bottom],[q.right,q.bottom]]) if(!inside(x,y)) return false;}}return true;};
 let s=1;c.style.setProperty("--s",s);while(!ok()&&s>0.4){s-=0.02;c.style.setProperty("--s",s);} return s; }'''

def bg_filter(spec, frames, still=False):
    """ffmpeg -vf for one background segment (input: -loop 1 image).
    Photo: 4608x2592 crop (x/y = 0..1 crop position) -> blur 2.5 (stops grain shimmer) -> darken -> vignette
           -> zoompan rendered at 3840x2160 -> lanczos down to 1080 (zoompan straight to 1080 FLICKERS).
    composed=true (framed photo / heart already darkened): skip blur, darken, vignette; zoom 0.03."""
    x, y = spec.get('x', 0.5), spec.get('y', 0.5)
    f = [f'scale=4608:2592:force_original_aspect_ratio=increase:flags=lanczos',
         f'crop=4608:2592:(iw-4608)*{x}:(ih-2592)*{y}']
    composed = spec.get('composed', False)
    if not composed:
        d = spec.get('dark', 0.58)
        f += [f'gblur=sigma={spec.get("blur", 2.5)}', f'colorchannelmixer=rr={d}:gg={d}:bb={d}', 'vignette=angle=PI/4.5']
    if still:
        f += ['scale=1920:1080:flags=lanczos']
    else:
        z = spec.get('zoom', 0.03 if composed else 0.05)
        zexpr = f'1+{z}-{z}*on/{frames}' if spec.get('zoom_dir') == 'out' else f'1+{z}*on/{frames}'
        f += [f"zoompan=z='{zexpr}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=3840x2160:fps=25",
              'scale=1920:1080:flags=lanczos']
    return ','.join(f + ['format=yuv420p'])

def section_spec(cfg, sec):
    return cfg.get('bg', {}).get(sec) or {}

def page_html(cfg, W):
    hp = ''
    fit = cfg.get('fit', 'rect')
    if isinstance(fit, dict) and fit.get('heart'):
        d = open(os.path.join(W, fit['heart'])).read().strip()
        hp = f'<svg width="1920" height="1080" style="position:absolute;left:0;top:0;visibility:hidden"><path id="hp" d="{d}"/></svg>'
    return f'<html><head><meta charset="utf-8"><style>{css(cfg)}</style></head><body>{hp}<div id="c"></div></body></html>'
