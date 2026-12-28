"""How strong each echo is with Dense down, from blind/A-lim.flac. Writes model/beats.json.

    python model/beats.py

With Dense down all the paths of a round land together, and what is left after they cancel is a clue to the wiring.
"""
import json
from pathlib import Path

import numpy as np
import soundfile as sf

HERE = Path(__file__).resolve().parent
RATE, STEP = 48000, 4073.35   # one step of the echoes, in samples
PART = 0.35                   # the delays are read between two samples: this far to the second

x, _ = sf.read(HERE.parent / "blind/dry.flac")
y, _ = sf.read(HERE.parent / "blind/A-lim.flac")
# What a single click would have given: the recording divided by the sound that went in.
n = 1 << 21
X, Y = np.fft.rfft(x, n), np.fft.rfft(y, n, axis=0)
power = np.abs(X) ** 2
floor = 0.02 * np.convolve(power, np.ones(2001) / 2001, "same")
h = np.fft.irfft(Y * np.conj(X)[:, None] / (power + floor)[:, None], n, axis=0)[:4 * RATE]

f = np.fft.rfftfreq(4096, 1 / RATE)
w, band = 2 * np.pi * f / RATE, (f > 150) & (f < 6000)
start = int(np.argmax(np.abs(h[:RATE, 1])))


def piece(at, side):
    i = int(np.floor(at))
    return np.fft.rfft(h[i - 300:i + 300, side] * np.hanning(600), 4096) * np.exp(1j * w * (300 + at - i))


first = piece(start, 0)
beats = [[0.0, 0.0], [0.0, 0.0]]
for k in range(38):   # each echo against the first, which has lost a little more of its highs on every trip
    want = first * ((1 - PART) + PART * np.exp(-1j * w)) ** k * np.exp(1j * w * PART * k)
    beats.append([float(np.vdot(want[band], piece(start + k * STEP, s)[band]).real / np.vdot(want[band], want[band]).real) for s in (0, 1)])
(HERE / "beats.json").write_text(json.dumps([[v for v in b] for b in beats]) + "\n")
print("first echo at sample %d. Left and right:" % start, [[round(v, 2) for v in b] for b in beats[2:10]])
