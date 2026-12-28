"""How near Wash is to the module: the same sounds through both, and the difference in dB.

    git clone https://github.com/thegdyne/open-starter ../open-starter
    python model/score.py [what...]

what is any of: blind regen tone index size fsu shimmer. All of them if you don't say.
Needs numpy, soundfile and a C++20 compiler. blind also writes ours to model/ours/, to listen to beside blind/.
"""
import json, os, subprocess, sys, tempfile
from pathlib import Path

import numpy as np
import soundfile as sf

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
WASH = Path(os.environ.get("OPEN_STARTER", REPO.parent / "open-starter")) / "source/library/rumination-lab"
RATE = 48000
LATE = 0.2616     # seconds from playing a sound to recording it, with this rig
LEVEL = -4.3      # dB to turn ours down by, so both are as loud. Found once from the recordings and used everywhere
WORK = Path(tempfile.mkdtemp())
np.set_printoptions(precision=1, suppress=True, linewidth=150)

results = lambda name: json.loads((REPO / "results" / ("desmodus-versio%s.json" % name)).read_text())
db = lambda v: 20 * np.log10(np.maximum(np.abs(v), 1e-9))


def build():
    if not (WASH / "sound/Wash.h").exists():
        sys.exit("Can't find Wash. Clone open-starter beside this folder, or set OPEN_STARTER to where it is")
    subprocess.run([os.environ.get("CXX", "c++"), "-std=c++20", "-O3", "-ffast-math", "-I", str(WASH), str(HERE / "play.cpp"), "-o", str(WORK / "play")], check=True)


def ours(x, *settings, **volts):
    np.asarray(x, np.float32).tofile(WORK / "in")
    subprocess.run([WORK / "play", WORK / "in", WORK / "out", *settings, *("%s=%s" % v for v in volts.items())], check=True)
    return np.fromfile(WORK / "out", np.float32).reshape(-1, 2).astype(float) * 10 ** (LEVEL / 20)


def tone(seconds, level=0.3):
    return level * np.sin(2 * np.pi * 1000 * np.arange(int(seconds * RATE)) / RATE)


def pitch(x):
    """The pitch of a 1 kHz tone on one side, in Hz, 1000 times a second."""
    f = np.fft.fftfreq(len(x), 1 / RATE)
    a = np.fft.ifft(np.where((f > 200) & (f < 4000), 2 * np.fft.fft(x), 0))
    w, k = np.abs(a[1:]) ** 2, np.ones(480) / 480
    hz = np.angle(a[1:] * np.conj(a[:-1])) * RATE / (2 * np.pi)
    return (np.convolve(hz * w, k, "same") / (np.convolve(w, k, "same") + 1e-20))[::48]


EDGES = [40, 80, 160, 315, 630, 1250, 2500, 5000, 10000, 20000]


def bands(y, hop=4800):
    """dB in each band, ten times a second, on each side."""
    f, w, out = np.fft.rfftfreq(2 * hop, 1 / RATE), np.hanning(2 * hop)[:, None], []
    for k in range(len(y) // hop - 1):
        p = np.abs(np.fft.rfft(y[k * hop:(k + 2) * hop] * w, axis=0)) ** 2
        out.append([[p[(f >= a) & (f < b), s].sum() for a, b in zip(EDGES, EDGES[1:])] for s in (0, 1)])
    return 10 * np.log10(np.array(out) / hop ** 2 * 2.67 + 1e-12)


def blind():
    print("\nREAL SOUNDS: ours less the module's, dB, in the bands between", EDGES)
    dry, _ = sf.read(REPO / "blind/dry.flac")
    (HERE / "ours").mkdir(exist_ok=True)
    for file, take in json.loads((REPO / "blind/takes.json").read_text())["takes"].items():
        y, _ = sf.read(REPO / "blind" / file)
        y = y[int(LATE * RATE):]
        o = ours(np.concatenate([dry, np.zeros(RATE)]), style=("lim", "dst", "shm").index(take["switch"]), **take["volts"])[:len(y)]
        sf.write(HERE / "ours" / file, o, RATE)
        p, q = bands(y), bands(o)
        heard = p > -75
        miss = q - p
        over = [np.array([miss[:, s, b][heard[:, s, b]].mean() for b in range(len(EDGES) - 1)]) for s in (0, 1)]
        print("%-11s typical miss %.1f   left %s   right %s" % (file[:-5], np.median(np.abs(miss[heard])), *over))


def regen():
    print("\nREGEN: the first echo, and the loudest moment, dB")
    x = np.zeros(8 * RATE)
    x[RATE // 4:RATE // 4 + 48] = .95 * np.sin(np.pi * np.arange(48) / 48)
    for t in results("")["takes"]:
        if t["group"] == "regen":
            o = ours(x, **t["volts"])
            first = db(o[RATE // 4 + 7900:RATE // 4 + 8400, 0]).max()
            theirs = [e[1] for e in t["echoes"][0] if abs(e[0]) < .6]
            print("  %.2f V   first: module %s, ours %.1f   loudest: module %.1f, ours %.1f" % (t["volts"]["regen"], theirs[0] if theirs else "hidden", first, t["top_db"], db(o).max()))


def tone_knob():
    print("\nTONE: change from the middle, dB, ours less the module's")
    n, r = 2 * RATE, np.log(1000)
    t, x = np.arange(n) / RATE, np.zeros(8 * RATE)
    x[RATE // 4:RATE // 4 + n] = .3 * np.sin(2 * np.pi * 20 * 2 / r * (np.exp(t * r / 2) - 1))
    takes = {t["volts"]["tone"]: t for t in results("")["takes"] if t["group"] == "tone"}
    hz = np.array(takes[2.5]["bands_hz"])[::3]
    f, went = np.fft.rfftfreq(len(x), 1 / RATE), np.abs(np.fft.rfft(x)) ** 2

    def shape(volts):
        p = np.abs(np.fft.rfft(ours(x, **volts)[:, 1])) ** 2
        return np.array([10 * np.log10(p[i].sum() / went[i].sum() + 1e-12) for i in ((f > h / 1.122) & (f < h * 1.122) for h in hz)])
    middle, real = shape(takes[2.5]["volts"]), lambda v: np.array(takes[v]["bands_db"][1])[::3]
    print("  bands", hz)
    for v in sorted(takes):
        change = real(v) - real(2.5)
        print("  %.1f V " % v, np.where(change > -40, shape(takes[v]["volts"]) - middle - change, np.nan))


def index():
    print("\nINDEX AND SPEED: how far the pitch goes, cents")
    for t in results("-movement")["takes"]:
        if t["sound"] == "tone":
            c = 1200 * np.log2(np.clip(pitch(ours(tone(12), **t["volts"])[:, 0])[1000:-300], 100, 4000) / 1000)
            m = t["movement"][0]
            print("  Index %.2f Speed %.2f   module %d to %d, ours %d to %d" % (t["volts"]["index"], t["volts"]["speed"], m["cents_low"], m["cents_high"], *np.percentile(c, [1, 99])))


def size():
    print("\nWHEN SIZE MOVES: the pitch of a 1 kHz tone, every 0.1 s after the move, Hz")
    x = tone(30)
    x[:RATE // 4] = 0
    for name, change in (("bnd", 0), ("lrp", 1), ("jmp", 2)):
        real = np.array(results("-" + name)["tone_hz_100_a_second"][1])
        mine = pitch(ours(x, "size=3.75@7.75", "size=2.5@17.75", size=2.5, regen=1.25, change=change)[:, 1])
        for word, at in (("up", 800), ("down", 1800)):
            print("  %s %-4s module %s\n           ours   %s" % (name, word, real[at:at + 130:10].astype(int), mine[(at - 25) * 10:(at + 105) * 10:100].astype(int)))


def fsu():
    print("\nFSU, held for 3 s in silence: level at", (when := [.1, .3, .6, 1, 1.5, 2, 2.5, 2.9, 3.1, 3.3, 3.6]), "s")
    loud = lambda y: np.array([db(np.sqrt((y[int(a * RATE):int((a + .2) * RATE)] ** 2).mean(0))).mean() for a in when])
    for name, volts in (("fsu-silent", 2.5), ("fsu-silent-1.25", 1.25), ("fsu-silent-0.5", .5)):
        y, _ = sf.read(REPO / "fsu" / (name + ".flac"))
        print("  Size %.2f   module %s\n              ours   %s" % (volts, loud(y[int(2.1168 * RATE):]), loud(ours(np.zeros(9 * RATE), "hold=1@1", "hold=0@4", size=volts, regen=0)[RATE:])))


def shimmer():
    print("\nSHIMMER: a 1 kHz note, and what is at 1, 2 and 4 kHz in each second after, left, dB")
    x, n = np.zeros(10 * RATE), 2880
    t = np.arange(n) / RATE
    s = .15 * (np.sin(2 * np.pi * 1000 * t) + np.sin(2 * np.pi * 1300 * t))
    s[:240] *= np.linspace(0, 1, 240)
    s[-240:] *= np.linspace(1, 0, 240)
    x[RATE // 4:RATE // 4 + n] = s
    o = ours(x, size=2.5, regen=2.2, style=2)[:, 0]
    real = [t for t in results("-shm")["takes"] if t["sound"] == "note"][0]["peaks"][0]
    for k in range(0, min(9, len(real)), 2):
        y = o[RATE // 2 - int(LATE * RATE) + k * RATE:][:RATE]
        a = 2 * np.abs(np.fft.rfft(y * np.hanning(RATE))) / (RATE / 2)
        print("  second %d   module %s   ours %s" % (k + 1, np.array([max([q[1] for q in real[k] if abs(q[0] - f) < 45] + [-99.]) for f in (1000, 2000, 4000)]), np.array([db(a[f - 40:f + 41].max()) for f in (1000, 2000, 4000)])))


if __name__ == "__main__":
    all_of_them = {"blind": blind, "regen": regen, "tone": tone_knob, "index": index, "size": size, "fsu": fsu, "shimmer": shimmer}
    asked = sys.argv[1:] or list(all_of_them)
    if set(asked) - set(all_of_them):
        sys.exit(__doc__)
    build()
    for what in asked:
        all_of_them[what]()
