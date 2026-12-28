"""Draws the charts in HOW-IT-WORKS.md from the results.   python docs/make_pictures.py   (needs matplotlib; run model/score.py blind first)"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import soundfile as sf

REPO = Path(__file__).resolve().parent.parent
OUT = REPO / "docs/pictures"
BLUE, ORANGE, INK, SOFT, GRID, PAPER = "#257de0", "#f47230", "#0b0b0b", "#52514e", "#e1e0d9", "#fcfcfb"
plt.rcParams.update({"font.size": 13, "font.family": "DejaVu Sans", "text.color": INK, "axes.labelcolor": SOFT, "xtick.color": SOFT, "ytick.color": SOFT, "axes.edgecolor": GRID, "axes.facecolor": PAPER,
                     "figure.facecolor": PAPER, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": GRID, "axes.axisbelow": True, "axes.titlesize": 15, "axes.titleweight": "bold", "axes.titlelocation": "left"})
takes = json.loads((REPO / "results/desmodus-versio.json").read_text())["takes"]
group = lambda g: [t for t in takes if t["group"] == g]


def save(f, name):
    f.tight_layout()
    f.savefig(OUT / name, dpi=130)
    plt.close(f)


f, a = plt.subplots(figsize=(8, 4.4))
v, ms = zip(*((t["volts"]["size"], t["first_echo_ms"]) for t in group("size")))
a.plot(v, ms, "-o", color=BLUE, lw=2, ms=8)
a.set(title="Size: when the first echo arrives", xlabel="Volts into Size", ylabel="Milliseconds after the click", ylim=(0, 720))
for i in (0, 8, 16):
    a.annotate("%.0f ms" % ms[i], (v[i], ms[i]), xytext=(-8 if i else 0, 12), textcoords="offset points", ha="right" if i else "left", color=INK)
save(f, "size.png")

f, both = plt.subplots(1, 2, figsize=(10, 5.2), sharex=True, sharey=True)
for side, a in enumerate(both):
    for t in group("dense"):
        loud = [(e[0] + t["first_echo_ms"], e[1]) for e in t["echoes"][side] if e[1] > -47.6]
        kept = []   # a loud echo is followed by a little ringing, which isn't an echo
        for at, db in loud:
            if not any(0 < at - b < 9 and db < d - 10 for b, d in kept):
                kept.append((at, db))
        for at, db in kept:
            first = db > -38
            a.plot(at, t["volts"]["dense"], "o", ms=10 if first else 7, color=BLUE if first else ORANGE, mec=PAPER, mew=1.5)
    a.set(title=("Left", "Right")[side], xlabel="Milliseconds after the click")
both[0].set_ylabel("Volts into Dense")
both[1].plot([], [], "o", ms=10, color=BLUE, label="first echoes")
both[1].plot([], [], "o", ms=7, color=ORANGE, label="next ones")
f.legend(*both[1].get_legend_handles_labels(), loc="upper right", ncol=2, frameon=False)
save(f, "dense.png")

f, rows = plt.subplots(2, 1, figsize=(10, 6.4), sharex=True)
for a, (name, title) in zip(rows, (("A-lim", "Echoes: Size and Regen in the middle, Dense down"), ("C-lim", "Big and long: this is where ours fades too slowly"))):
    for path, colour, skip, label in ((REPO / "blind", BLUE, .2616, "the module"), (REPO / "model/ours", ORANGE, 0, "ours")):
        y, rate = sf.read(path / (name + ".flac"))
        y = y[int(skip * rate):][:int(20.6 * rate)]
        n = rate // 5
        level = 10 * np.log10((y[:len(y) // n * n] ** 2).reshape(-1, n, 2).mean((1, 2)) + 1e-10)
        a.plot((np.arange(len(level)) + .5) / 5, level, color=colour, lw=2, label=label)
    a.set(title=title, ylabel="Level, dB", ylim=(-70, -8))
rows[0].legend(frameon=False, ncol=2, loc="lower left")
rows[1].set_xlabel("Seconds: drums, then speech, then plucked chords, then nothing going in")
save(f, "ours-and-theirs.png")
