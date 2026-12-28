"""One long take with something changed while it plays. For the Desmodus Versio's second switch and FSU.

    moves.py <tag>        jmp, bnd or lrp: hold a 1 kHz tone, move Size up and then back
    moves.py fsu          a note goes round, FSU is held from Pulse Out 1, then let go
"""
import json, sys, time
from datetime import datetime

import numpy as np
import soundfile as sf

import capture as c

tag = sys.argv[1]
m, rig = c.load("desmodus-versio")
r = c.Rig(m, rig)
if tag == "fsu":
    start, kind, seconds = {"regen": 2.2}, "note", 18
    events = [(3, "FSU held", lambda: r.say("bb.pulseout[1]:high()")), (7, "FSU let go", lambda: r.say("bb.pulseout[1]:low()"))]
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
    r.turn(start)
    time.sleep(12)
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
    out["peaks_each_second"].append([c.peaks(v[k:k + c.RATE], 5) for k in range(0, len(v) - c.RATE + 1, c.RATE)])
    if kind == "tone":
        f = np.fft.fftfreq(len(v), 1 / c.RATE)
        z = np.fft.ifft(np.where((f > 200) & (f < 4000), 2 * np.fft.fft(v), 0))
        w, k = np.abs(z[1:]) ** 2, np.ones(480) / 480
        hz = np.angle(z[1:] * np.conj(z[:-1])) * c.RATE / (2 * np.pi)
        hz = np.convolve(hz * w, k, "same") / (np.convolve(w, k, "same") + 1e-20)
        out["tone_hz_100_a_second"].append([round(float(h), 1) for h in hz[::480]])
(c.HERE / "results" / ("desmodus-versio-" + tag + ".json")).write_text(json.dumps(out, separators=(",", ":")) + "\n")
print(tag, done, "loudest %.0f dB" % out["top_db"], "CLIPPED" if out["clipped"] else "", "" if quiet else "wasn't quiet first")
