"""Transcribe with mlx-whisper (Hebrew, ivrit-ai turbo), word timestamps.
Run with the venv python:  ~/song-videos-work/venv/bin/python tx.py <audio> <out.json> [--from SEC] [--to SEC]
--from/--to: transcribe only that part (e.g. an unclear outro); timestamps are shifted back to song time."""
import json, os, subprocess, sys, tempfile
if len(sys.argv) < 3 or sys.argv[1] in ('-h', '--help'):
    print(__doc__); sys.exit(0)
import mlx_whisper
src, out = sys.argv[1], sys.argv[2]
a = float(sys.argv[sys.argv.index('--from') + 1]) if '--from' in sys.argv else None
b = float(sys.argv[sys.argv.index('--to') + 1]) if '--to' in sys.argv else None
off = 0.0
if a is not None or b is not None:
    off = a or 0.0
    wav = os.path.join(os.path.dirname(os.path.abspath(out)), 'part.wav')
    cmd = ['ffmpeg', '-y', '-v', 'error', '-ss', str(off), '-i', src] + (['-t', str(b - off)] if b else []) + ['-ac', '1', '-ar', '16000', wav]
    subprocess.run(cmd, check=True); src = wav
r = mlx_whisper.transcribe(src, path_or_hf_repo="mlx-community/ivrit-ai-whisper-large-v3-turbo-mlx",
                           language="he", word_timestamps=True, condition_on_previous_text=False)
if off:
    for s in r['segments']:
        s['start'] += off; s['end'] += off
        for w in s.get('words', []): w['start'] += off; w['end'] += off
json.dump(r, open(out, 'w'), ensure_ascii=False, indent=1)
for s in r['segments']:
    print(f"{s['start']:7.2f}-{s['end']:7.2f}  {s['text'].strip()}")
