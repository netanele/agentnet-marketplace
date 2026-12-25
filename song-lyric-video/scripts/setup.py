"""Create the work dir for one song.
usage: python3 -I setup.py <audio file> <slug> [--title "שם השיר"]
-> ~/song-videos-work/<slug>/ with song.json (audio, dur, tags) and mono.f32 (16 kHz mono float, for onset analysis)."""
import json, os, subprocess, sys
sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lv_common import WORK_ROOT, save_cfg

if len(sys.argv) < 3 or sys.argv[1] in ('-h', '--help'):
    print(__doc__); sys.exit(0)
audio = os.path.abspath(os.path.expanduser(sys.argv[1])); slug = sys.argv[2]
title = sys.argv[sys.argv.index('--title') + 1] if '--title' in sys.argv else None
W = os.path.join(WORK_ROOT, slug); os.makedirs(W + '/bg', exist_ok=True); os.makedirs(W + '/ov', exist_ok=True)
pr = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration:format_tags:stream=codec_name,sample_rate,bit_rate',
                                '-of', 'json', audio], capture_output=True, text=True, check=True).stdout)
dur = round(float(pr['format']['duration']), 3)
p = os.path.join(W, 'song.json')
cfg = json.load(open(p, encoding='utf8')) if os.path.exists(p) else {}
cfg.update({'audio': audio, 'dur': dur, 'tags': pr['format'].get('tags', {}), 'audio_stream': pr.get('streams', [{}])[0]})
cfg.setdefault('title', title or pr['format'].get('tags', {}).get('title', slug))
if title: cfg['title'] = title
cfg.setdefault('theme', 'gold'); cfg.setdefault('ornament', '✦'); cfg.setdefault('bg', {})
save_cfg(W, cfg)
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', audio, '-ac', '1', '-ar', '16000', '-f', 'f32le', W + '/mono.f32'], check=True)
print(json.dumps({'work': W, 'dur': dur, 'tags': cfg['tags'], 'stream': cfg['audio_stream']}, ensure_ascii=False, indent=1))
