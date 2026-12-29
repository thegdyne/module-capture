"""Tries leave.py with nothing plugged in: every run, with the switches right and with them wrong.   python tests/pretend_leave.py

The pretend module here is our own oscillator, so it needs open-starter cloned beside this repo, and a C++ compiler."""
import json, os, pty, re, shutil, subprocess, sys, tempfile, threading, time, tty
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
LAB = REPO.parent / "open-starter/source/library/rumination-lab"
PLAY = r'''
#include "sound/ComplexOscillator.h"
#include <cstdio>
#include <cstdlib>
using namespace rumination;
int main (int, char** v)   // way master mod damp hzA hzB, then how many samples unheard, before the pulse, and after it
{
    ComplexOscillator o;
    o.set ({ .hzA = (float) atof (v[5]), .hzB = (float) atof (v[6]), .morph = 0, .fold = 0, .mod = (float) atof (v[3]), .damp = (float) atof (v[4]), .way = (ComplexOscillator::Way) atoi (v[1]), .master = (ComplexOscillator::Master) atoi (v[2]) });
    o.prepare (96000);
    for (int i = atoi (v[7]); --i >= 0;) o.tick();
    for (int i = atoi (v[8]); --i >= 0;) { float x = o.tick(); std::fwrite (&x, 4, 1, stdout); }
    if (atoi (v[9]) > 0) o.restart();
    for (int i = atoi (v[9]); --i >= 0;) { float x = o.tick(); std::fwrite (&x, 4, 1, stdout); }
}
'''
SOUND = '''
import json, os, subprocess, numpy as np
from pathlib import Path
count = [0]
def query_devices(): return [{"name": "Pretend 4", "max_input_channels": 6, "max_output_channels": 4}]
def playrec(x, rate, device, input_mapping, output_mapping, dtype):
    v = json.loads(Path(os.environ["PRETEND_VOLTS"]).read_text())
    a, b, mod, damp = [v.get(k, 0) for k in os.environ.get("PRETEND_ORDER", "1234")]
    way, master = os.environ["PRETEND_SWITCHES"].split()
    n, up = len(x), np.flatnonzero(x[:, 0] > 0.4)
    before = min(n, up[0] + int(0.3889 * rate)) if len(up) and not os.environ.get("PRETEND_NO_SYNC") else n
    count[0] += 1
    rng = np.random.default_rng(count[0])
    out = subprocess.run([str(Path(__file__).with_name("play")), way, master, str(min(1, mod / 4.93)), str(min(1, damp / 4.93)), str(54 * 2 ** a), str(90 * 2 ** b), str(int(rng.integers(2000, 20000))), str(before), str(n - before)], capture_output=True, check=True).stdout
    return (0.29 * np.frombuffer(out, np.float32) + 1e-5 * rng.standard_normal(n)).astype(np.float32)[:, None]
def wait(): pass
'''
SWITCH = {"PM": "0", "SS": "1", "VO": "2", "middle": "0", "A": "1", "B": "2"}


def main():
    if not LAB.exists():
        return print("Skipped: open-starter isn't cloned beside this repo")
    folder = Path(tempfile.mkdtemp())
    for name in ("capture.py", "own_sound.py", "tune.py", "leave.py"):
        shutil.copy(REPO / name, folder)
    (folder / "modules").mkdir()
    (folder / "sounddevice.py").write_text(SOUND)
    (folder / "play.cpp").write_text(PLAY)
    subprocess.run([*os.environ.get("CXX", "c++").split(), "-std=c++20", "-O2", "-I", str(LAB), str(folder / "play.cpp"), "-o", str(folder / "play")], check=True)
    rig = json.loads((REPO / "rig.json").read_text())
    rig["interface"] = ["Pretend 4"]
    for o in rig["outputs"].values():
        o.update(zero=0, gain=1)
    (folder / "rig.json").write_text(json.dumps(rig))
    m = json.loads((REPO / "modules/loquelic-pitch.json").read_text())
    m["wait"] = 0.05
    if "--whole" not in sys.argv:              # a few of each, or it takes a long time
        for s in m["stages"]:
            s["plan"] = [{"group": "home", "times": 2}, {"group": "a", "knob": "pitch-a", "steps": 3}, {"group": "random", "random": 6, "seed": 1}, {"group": "home"}]
    (folder / "modules/own.json").write_text(json.dumps(m))
    volts, (ours, theirs) = folder / "volts.json", pty.openpty()
    volts.write_text("{}")
    tty.setraw(theirs)

    def card():
        text, v = b"", {}
        while True:
            text += os.read(ours, 1000)
            *whole, text = text.split(b"\n")
            for line in whole:
                if line == b"^^v":
                    os.write(ours, b"^^version('blackbird-1.2')\n")
                v.update({k: float(x) for k, x in re.findall(r"output\[(\d)\]\.volts = ([-\d.]+)", line.decode())})
                part = volts.with_suffix(".new")
                part.write_text(json.dumps(v))
                part.replace(volts)
    threading.Thread(target=card, daemon=True).start()

    def run(algorithm, master, good=True, only=(), **more):
        print("\n$ leave %s  (%s, master %s%s)" % (" ".join(only), algorithm, master, "".join(", %s" % k for k in more)), flush=True)
        done = subprocess.run([sys.executable, "own_sound.py", "leave", "own", *only, "--port", os.ttyname(theirs)], cwd=folder, text=True, capture_output=True,
                              env={**os.environ, "PRETEND_VOLTS": str(volts), "PRETEND_SWITCHES": SWITCH[algorithm] + " " + SWITCH[master], "NO_WINDOW": "1", **more})
        said = done.stdout + done.stderr
        print(said, end="", flush=True)
        assert (done.returncode == 0) == good and "Traceback" not in said, "that wasn't meant to happen"
        return said
    ways = [(a, b) for a in ("PM", "SS", "VO") for b in ("middle", "A", "B")]
    assert "Pitch" in run("PM", "middle", False, PRETEND_ORDER="2134")
    assert "Modulate and Damp" in run("PM", "middle", False, PRETEND_ORDER="1243")
    assert "Sync" in run("PM", "middle", False, PRETEND_NO_SYNC="1")
    missed = []
    for s in m["stages"]:
        want = s["algorithm"], s["master"]
        for other in ways:                     # wrong switches first: nothing may be recorded
            if other != want:
                said = run(*other, False)
                if "It has to be" not in said:
                    missed.append((want, other))
        run(*want)
        got = json.loads((folder / "results" / ("own-%s.json" % s["stage"])).read_text())
        assert min(got["homes_alike_percent"]) > 99 and not got["clipped"] and abs(got["takes_hold_ms"] - 388.9) < 2, (got["homes_alike_percent"], got["takes_hold_ms"])
    assert not missed, missed
    assert "Every run is done" in run("VO", "middle")
    print("\nEverything worked on the pretend module.")


if __name__ == "__main__":
    main()
