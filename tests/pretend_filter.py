"""A pretend filter, and pretend hands that only do what the window says, to try filters.py with nothing plugged in.   python tests/pretend_filter.py

A two pole filter that sings at the top of its knob. It only has to have the right things in it: it isn't a model of any real one.
Needs a C compiler. PRETEND_LIB can name another filter with the same way in.
"""
import json, os, pty, re, shutil, subprocess, sys, tempfile, textwrap, threading, time, tty, urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
FILTER = r'''
#include <math.h>
/* volts in, cutoff in Hz at every sample, how much it damps itself, and four outputs in volts: LP, BP, HP, N */
void play(const double* in, const double* hz, double damp, double res, int n, double* out) {
    double low = 0.001, band = 0.001; unsigned seed = 1;
    for (int i = -48000; i < n; ++i) {                 /* half a second first, so that a song is under way */
        int j = i < 0 ? 0 : i; double high = 0, x = i < 0 ? 0 : in[i], k = 2 * M_PI * hz[j] / 0.6742 / 384000;
        for (int s = 0; s < 4; ++s) {
            seed = seed * 1664525u + 1013904223u;
            high = 10 * tanh((-(x + low + 3e-4 * (seed / 4294967296.0 - 0.5)) / 2.2 - 100.0 / 33 * damp * band) / 10);
            band += k * 9 * tanh(high / 9); band = fmax(-7, fmin(7, band)); low += k * 9 * tanh(band / 9); low = fmax(-11, fmin(11, low));
        }
        if (i >= 0) { out[4*i] = low; out[4*i+1] = band; out[4*i+2] = high; out[4*i+3] = low + high; }
    }
}
'''
SOUND = textwrap.dedent('''
    import ctypes, json, os, numpy as np
    from pathlib import Path
    lib = ctypes.CDLL(os.environ["PRETEND_LIB"])
    arr = np.ctypeslib.ndpointer(np.float64, flags="C")
    lib.play.argtypes = [arr, arr, ctypes.c_double, ctypes.c_double, ctypes.c_int, arr]
    LATE, FULL, count = 37123, 6.9, [0]
    def query_devices(): return [{"name": "Pretend 6", "max_input_channels": 6, "max_output_channels": 4}]
    def playrec(x, rate, device, input_mapping, output_mapping, dtype):
        assert rate == 96000 and input_mapping == [5, 6] and output_mapping == [3, 4] and abs(x).max() <= 1 and x[:, 1].min() >= 0
        h, v = json.loads(Path(os.environ["PRETEND_HANDS"]).read_text()), json.loads(Path(os.environ["PRETEND_VOLTS"]).read_text())
        n, x = len(x), np.asarray(x, np.float64) * 3.72
        cv1, cv2 = np.full(n, float(v.get("1", 0))), x[:, 1]
        if h.get("no_cv1"): cv1 = 0 * cv1
        if h.get("no_cv2"): cv2 = 0 * cv2
        hz = np.clip(h["cutoff"] * 2.0 ** (h.get("octaves", 1) * (cv1 + cv2)), 5, 22000)
        damp = float(np.interp(h["res"], [0, .5, .7, .8, .85, .89, .92, .95, 1], [1.0783, .0862, .0292, .0184, .0122, .0037, -.0042, -.0144, -.0807]))
        out = np.zeros((n, 4))
        lib.play(np.ascontiguousarray(x[:, 0] * h["input"]), np.ascontiguousarray(hz), damp, h["res"], n, out)
        y = out[:, h["cables"]] * np.array(h["pads"]) / FULL * (0 if h.get("dead") else 1)
        count[0] += 1
        y = np.concatenate([np.zeros((LATE, 2)), y])[:n] + 2e-5 * np.random.default_rng(count[0]).standard_normal((n, 2))
        return np.clip(y, -1, 1).astype(np.float32)
    def wait(): pass
''')


def main():
    folder = Path(tempfile.mkdtemp())
    for name in ("capture.py", "own_sound.py", "tune.py", "leave.py", "filters.py"):
        shutil.copy(REPO / name, folder)
    (folder / "modules").mkdir()
    (folder / "sounddevice.py").write_text(SOUND)
    rig = json.loads((REPO / "rig.json").read_text())
    rig["interface"] = ["Pretend 6"]
    for o in rig["outputs"].values():
        o.update(zero=0, gain=1)
    (folder / "rig.json").write_text(json.dumps(rig))
    m = json.loads((REPO / "modules/humpback.json").read_text())
    m["wait"] = 0.05
    if "all" not in sys.argv:      # the checks matter here, not every take
        for p in m["plan"]:
            p["cutoff"] = p["cutoff"][::4]
    (folder / "modules/it.json").write_text(json.dumps(m))
    lib = os.environ.get("PRETEND_LIB")
    if not lib:
        (folder / "filter.c").write_text(FILTER)
        lib = str(folder / "filter.so")
        subprocess.run(["cc", "-O2", "-shared", "-fPIC", "-o", lib, str(folder / "filter.c"), "-lm"], check=True)
    volts, at = folder / "volts.json", folder / "hands.json"
    volts.write_text("{}")
    ours, theirs = pty.openpty()
    tty.setraw(theirs)

    def put(file, what):
        file.with_suffix(".new").write_text(json.dumps(what))
        file.with_suffix(".new").replace(file)

    def card():
        text, v = b"", {}
        while True:
            text += os.read(ours, 1000)
            *whole, text = text.split(b"\n")
            for line in whole:
                if line == b"^^v":
                    os.write(ours, b"^^version('blackbird-1.2')\n")
                told = re.findall(r"output\[(\d)\]\.volts = ([-\d.]+)", line.decode())
                if told:
                    assert all(0 <= float(x) <= 5 for _, x in told), line
                    v.update({k: float(x) for k, x in told})
                    put(volts, v)
    threading.Thread(target=card, daemon=True).start()
    hands = {"res": 0.75, "cutoff": 170.0, "input": 1.0, "pads": [0.9, 0.2], "cables": [0, 1]}

    def run(stage=None, good=True, why="", **change):
        """Somebody sets the knobs, and then does what the window says until it's done. Whatever goes wrong isn't kept."""
        now = {**hands, **change}
        put(at, now)
        print("\n$ filters.py leave it %s  %s" % (stage or "", change), flush=True)
        p = subprocess.Popen([sys.executable, "filters.py", "leave", "it", *([stage] if stage else []), "--port", os.ttyname(theirs)], cwd=folder, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             env={**os.environ, "PRETEND_VOLTS": str(volts), "PRETEND_HANDS": str(at), "PRETEND_LIB": lib, "NO_WINDOW": "1", "PYTHONUNBUFFERED": "1"})
        head = p.stdout.readline() + p.stdout.readline()
        lines = []
        reader = threading.Thread(target=lambda: lines.extend(p.stdout), daemon=True)
        reader.start()
        url, last, told = head.split()[-1], None, []
        while p.poll() is None:
            try:
                s = json.loads(urllib.request.urlopen(url + "state").read())
            except (OSError, ValueError):
                break
            if not told or told[-1] != s["do"]:
                told.append(s["do"])
            way = {"right": 1, "up": 1, "left": -1, "down": -1}.get(s["do"])
            if way:
                if s["knob"] == "cutoff":
                    now["cutoff"] *= 2 ** (way * 0.03)
                elif s["knob"] == "res":
                    now["res"] = min(1, max(0, now["res"] + way * 0.0015))
                else:
                    k = 0 if s["knob"].endswith("LP") else 1
                    now["pads"] = [v * 1.03 ** (way if i == k else 0) for i, v in enumerate(now["pads"])]
                put(at, now)
            time.sleep(0.08)
        p.wait()
        reader.join(5)
        said = head + "".join(lines)
        print(said, "  window:", " ".join(told), {k: now[k] for k in ("res", "cutoff", "pads")}, flush=True)
        assert (p.returncode == 0) == good and why in said, "that wasn't meant to happen"
        if good:
            hands.update(now)
        return said
    result = lambda s: json.loads((folder / "results" / ("it-%s.json" % s)).read_text())

    run("noon", good=False, why="first run has to be done first", res=0.5)
    run(good=False, why="No sound is coming back", dead=1)
    run(good=False, why="wrong way round", cables=[1, 0])
    run(good=False, why="Those sound like HP and N", cables=[2, 3])
    run(good=False, why="Check the cable to CV1", no_cv1=1)
    run(good=False, why="to CV2", no_cv2=1)
    run()
    first = result("half-two")
    fits = [t for t in first["takes"] if "fit" in t]
    for t in fits:                 # each was put where it was asked for
        if 100 < t["cutoff"] < 9000:
            assert abs(t["fit"]["hz"] / t["cutoff"] - 1) < 0.06, (t["cutoff"], t["fit"])
    assert not first["clipped"]
    run(good=False, why="too far right", res=0.75)
    run(good=False, why="knocked", res=0.5, cutoff=hands["cutoff"] * 1.4)
    run(good=False, why="isn't as loud", res=0.5, input=0.6)
    run(good=False, why="It's singing", res=1)
    run(res=0.5)
    run(good=False, why="too far right", res=0.5)
    run(res=0)
    assert result("left")["place"]["q"] < result("noon")["place"]["q"] < first["place"]["q"]
    run(res=0.85)                  # the window does the rest
    assert not any(t.get("song", {}).get("sings") for t in result("nearly")["takes"] if t["cutoff"] == 2000)
    run()
    run(good=False, why="hasn't moved")
    run(res=1)
    assert not any(result(s)["clipped"] for s in ("noon", "left", "nearly", "sings", "right")), "the attenuators should have been enough"
    run(good=False, why="Those sound like LP and BP", res=0.75)
    run(good=False, why="wrong way round", res=0.75, cables=[3, 2])
    run(res=0.75, cables=[2, 3])
    run(res=1)
    assert "Every run is done" in subprocess.run([sys.executable, "filters.py", "leave", "it"], cwd=folder, capture_output=True, text=True).stdout
    import soundfile as sf
    for s in m["stages"]:
        got, (y, rate) = result(s["stage"]), sf.read(folder / "recordings/it" / (s["stage"] + ".flac"), always_2d=True)
        assert rate == 96000 and len(y) == sum(t["samples"] for t in got["takes"]) and y.shape[1] == 2
        print("%-12s %5.1f s  %5.1f MB  %s" % (s["stage"], len(y) / rate, (folder / "recordings/it" / (s["stage"] + ".flac")).stat().st_size / 1e6, got["place"]))
    print("\nEverything worked on the pretend filter.  (%s)" % folder)


if __name__ == "__main__":
    main()
