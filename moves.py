"""One long take with something changed while it plays. For the Desmodus Versio's second switch and FSU.

    moves.py <tag>        jmp, bnd or lrp: hold a 1 kHz tone, move Size up and then back
    moves.py fsu          a note goes round, FSU is held from Pulse Out 1, then let go
    moves.py fsu-silent   no sound in, FSU held for 3 seconds, then let go
    moves.py duck         a 1 kHz tail near the top of Regen, then three 300 Hz bursts over it
    moves.py fsu-silent-0.5   like fsu-silent, with Size at 0.5 V (or any other number)
    moves.py regen-step   hold a 1 kHz tone, Regen 0 to 2.2 V, 6 s later back
"""
import json, sys, time
from datetime import datetime

import numpy as np
import soundfile as sf

import capture as c

tag = sys.argv[1]
m, rig = c.load("desmodus-versio")
def burst(x, at, hz):
    n, f = c.RATE // 2, c.RATE // 200
    s = 0.3 * np.sin(2 * np.pi * hz * np.arange(n) / c.RATE)
    s[:f] *= np.linspace(0, 1, f)
    s[-f:] *= np.linspace(1, 0, f)
    x[int(at * c.RATE):int(at * c.RATE) + n] = s


r = c.Rig(m, rig)
held = lambda: r.say("bb.pulseout[1]:high()")
let_go = lambda: r.say("bb.pulseout[1]:low()")
if tag == "fsu":
    start, kind, seconds = {"regen": 2.2}, "note", 18
    events = [(3, "FSU held", held), (7, "FSU let go", let_go)]
elif tag == "fsu-silent":
    start, kind, seconds = {"regen": 0}, "none", 14
    events = [(2, "FSU held", held), (5, "FSU let go", let_go)]
elif tag.startswith("fsu-silent-"):
    start, kind, seconds = {"regen": 0, "size": float(tag.rsplit("-", 1)[1])}, "none", 8
    events = [(2, "FSU held", held), (5, "FSU let go", let_go)]
elif tag == "regen-step":
    start, kind, seconds = {"regen": 0}, "tone", 18
    events = [(4, "Regen 0 to 2.2 V", lambda: r.turn({"regen": 2.2})), (10, "Regen back to 0 V", lambda: r.turn({"regen": 0}))]
elif tag == "duck":
    start, kind, seconds = {"regen": 4.5}, "duck", 14.25
    events = []
else:
    start, kind, seconds = {}, "tone", 30
    events = [(8, "Size 2.5 to 3.75 V", lambda: r.turn({"size": 3.75})), (18, "Size back to 2.5 V", lambda: r.turn({}))]
folder = c.HERE / "takes" / ("desmodus-versio-" + tag)
if folder.exists():
    folder.rename(folder.with_name(folder.name + datetime.now().strftime("-before-%Y%m%d-%H%M%S")))
folder.mkdir(parents=True)
try:
    r.say("bb.pulseout[1]:low()")
    quiet = r.settle()
    r.turn({})
    time.sleep(12)          # anything slow has arrived
    r.turn(start)
    time.sleep(1)
    if kind == "duck":      # 1 kHz at 0.25 s, then 5 s of tail, then three bursts 2 s apart
        x = c.sound("none", seconds)
        burst(x, 0.25, 1000)
        for at in (5.75, 7.75, 9.75):
            burst(x, at, 300)
    else:
        x = c.sound(kind, seconds)
    a = m["audio"]
    began = time.time()
    y = r.sd.playrec(x.reshape(-1, 1), c.RATE, device=(r.device, r.device), input_mapping=a["in"], output_mapping=[a["out"]], dtype="float32")
    done = []
    for at, what, act in events:
        time.sleep(max(0, began + at - time.time()))
        done.append({"at_s": round(time.time() - began, 2), "what": what})
        act()
    r.sd.wait()
    y = np.array(y)
finally:
    r.say("bb.pulseout[1]:low()")
    r.close()
sf.write(folder / "take.flac", y, c.RATE, subtype="PCM_24")
out = {"when": datetime.now().isoformat(timespec="minutes"), "sound": kind, "volts": {**m["home"], **start}, "events": done, "started_quiet": quiet,
       "top_db": round(c.db(np.abs(y).max()), 1), "clipped": bool(np.abs(y).max() > 0.98), "level_db_10_a_second": [], "tone_hz_100_a_second": [], "peaks_each_second": []}
for s in range(2):
    v, n = y[:, s].astype(float), c.RATE // 10
    out["level_db_10_a_second"].append([round(c.db(np.sqrt(np.mean(v[k:k + n] ** 2))), 1) for k in range(0, len(v) - n + 1, n)])
    if tag == "regen-step":
        n = c.RATE // 100
        out.setdefault("level_db_100_a_second", []).append([round(c.db(np.sqrt(np.mean(v[k:k + n] ** 2))), 1) for k in range(0, len(v) - n + 1, n)])
    out["peaks_each_second"].append([c.peaks(v[k:k + c.RATE], 5) for k in range(0, len(v) - c.RATE + 1, c.RATE)])
    if kind == "duck":      # the 1 kHz tail on its own, clear of the 300 Hz bursts
        f = np.fft.rfftfreq(len(v), 1 / c.RATE)
        t = np.fft.irfft(np.where((f > 900) & (f < 1100), np.fft.rfft(v), 0), len(v))
        out.setdefault("tail_1k_db_10_a_second", []).append([round(c.db(np.sqrt(np.mean(t[k:k + n] ** 2))), 1) for k in range(0, len(t) - n + 1, n)])
    if kind == "tone":
        f = np.fft.fftfreq(len(v), 1 / c.RATE)
        z = np.fft.ifft(np.where((f > 200) & (f < 4000), 2 * np.fft.fft(v), 0))
        w, k = np.abs(z[1:]) ** 2, np.ones(480) / 480
        hz = np.angle(z[1:] * np.conj(z[:-1])) * c.RATE / (2 * np.pi)
        hz = np.convolve(hz * w, k, "same") / (np.convolve(w, k, "same") + 1e-20)
        out["tone_hz_100_a_second"].append([round(float(h), 1) for h in hz[::480]])
(c.HERE / "results" / ("desmodus-versio-" + tag + ".json")).write_text(json.dumps(out, separators=(",", ":")) + "\n")
print(tag, done, "loudest %.0f dB" % out["top_db"], "CLIPPED" if out["clipped"] else "", "" if quiet else "wasn't quiet first")
