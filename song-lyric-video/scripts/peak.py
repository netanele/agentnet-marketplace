"""Print spectral flux and RMS every 0.1s between two times, to find where a line really starts.
usage: python3 -I peak.py <workdir|mono.f32> <from_sec> <to_sec>
A jump in flux with rising RMS = a sung onset."""
import os, sys
import numpy as np
if len(sys.argv) < 4 or sys.argv[1] in ('-h', '--help'):
    print(__doc__); sys.exit(0)
f0 = sys.argv[1]; f0 = os.path.join(f0, 'mono.f32') if os.path.isdir(f0) else f0
x = np.fromfile(f0, dtype=np.float32); hop = 160; n = 1024
a, b = int(float(sys.argv[2]) * 16000), int(float(sys.argv[3]) * 16000); x = x[a:b]
fr = np.lib.stride_tricks.sliding_window_view(x, n)[::hop] * np.hanning(n)
mag = np.log1p(np.abs(np.fft.rfft(fr, axis=1)) * 10); f = np.r_[0, np.maximum(0, np.diff(mag, axis=0)).sum(1)]; f = np.convolve(f, np.ones(5) / 5, 'same')
rms = np.sqrt((fr ** 2).mean(1))
for i in range(0, len(f), 10): print(round(float(sys.argv[2]) + i / 100, 2), int(f[i:i + 10].max()), round(float(rms[i:i + 10].mean()), 4))
