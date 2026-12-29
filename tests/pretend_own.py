"""A pretend module that makes its own sound, to try own_sound.py with nothing plugged in.   python tests/pretend_own.py

Two sines pushing each other's phase, a folder, and a pulse that starts both again. It only has to have the right things in it: it isn't a
model of any real one. Works on Mac and Linux.
"""
import json, os, pty, re, shutil, subprocess, sys, tempfile, textwrap, threading, tty
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SOUND = textwrap.dedent('''
    import json, os, time, numpy as np
    from pathlib import Path
    has, now, count = lambda k: os.environ.get("PRETEND_" + k), {}, [0]
    def query_devices(): return [{"name": "Pretend 4", "max_input_channels": 6, "max_output_channels": 4}]
    def read():
        v = json.loads(Path(os.environ["PRETEND_VOLTS"]).read_text())
        v = [v.get(str(k), 0) for k in (1, 2, 3, 4)]                 # morph, fold, mod, damp
        order = has("SWAPPED")                                        # which cable is in each: 0132 is mod and damp the wrong way round
        return [v[int(k)] for k in order] if order else v
    def make(x, rate, was, to, at):
        n, late = len(x), int(0.13 * rate)
        t = np.arange(n) / rate
        move = np.where(t < at, 0, 1 - np.exp(-np.maximum(0, t - at) / 0.1))    # a knob takes about half a second
        morph, fold, mod, damp = (u + (v - u) * move for u, v in zip(was, to))
        count[0] += 1
        rng = np.random.default_rng(count[0])                         # different for every take, and the same every time this is run
        hz = np.array([110.0 * (1.003 if has("NUDGE") and count[0] > int(has("NUDGE")) else 1), 178.0]) * (2 ** (rng.normal(0, 20, 2) / 1200) if has("DRIFTS") else 1)
        phase = 2 * np.pi * (hz[:, None] * t + rng.random((2, 1)))
        up = np.flatnonzero(x > 0.4)
        if len(up) and not has("NO_SYNC"):
            for k in up[np.diff(up, prepend=-9) > 1] + late:          # every pulse, not only the first
                if k < n:
                    phase[:, k:] -= phase[:, k:k + 1]
        def wave(p):                                                  # sine, triangle, saw
            m, sine, tri, saw = morph / 2.5, np.sin(p), 2 / np.pi * np.arcsin(np.sin(p)), 1 - 2 * ((p / (2 * np.pi)) % 1)
            return np.where(m < 1, (1 - m) * sine + m * tri, (2 - m) * tri + (m - 1) * saw)
        a, b = wave(phase[0] + mod * np.sin(phase[1])), wave(phase[1] + mod * np.sin(phase[0]))
        if has("TIMES"):                                              # both at home, going to the two multiplied
            y = (1 - damp / 5) * (a + b) / 2 + damp / 5 * a * b
        else:                                                         # one at home, going to the other, by way of the two multiplied
            a, b = (1 - damp / 5) * a, damp / 5 * b
            y = np.clip(a + b + a * b, -1, 1)
            y = 1.5 * y - 0.5 * y ** 3                                # rounded off, so there is some 3A from the start
        y = 2 / np.pi * np.arcsin(np.sin(np.pi / 2 * y * (1 + fold)))
        return (0.3 * y * (0 if has("SILENCE") else 1) + 1e-5 * rng.standard_normal(n)).astype(np.float32)
    def playrec(x, rate, device, input_mapping, output_mapping, dtype):
        assert rate == 96000 and x.min() >= 0
        now.update(x=np.asarray(x)[:, 0], rate=rate, volts=read(), began=time.time())
        now["y"] = make(now["x"], rate, now["volts"], now["volts"], 0)[:, None]
        return now["y"]
    def wait():
        if read() != now["volts"]:                                    # something was turned while it played
            at = Path(os.environ["PRETEND_VOLTS"]).stat().st_mtime - now["began"]
            now["y"][:, 0] = make(now["x"], now["rate"], now["volts"], read(), at)
''')


def main():
    folder = Path(tempfile.mkdtemp())
    for name in ("capture.py", "own_sound.py"):
        shutil.copy(REPO / name, folder)
    (folder / "modules").mkdir()
    (folder / "sounddevice.py").write_text(SOUND)
    rig = json.loads((REPO / "rig.json").read_text())
    rig["interface"] = ["Pretend 4"]
    for o in rig["outputs"].values():
        o.update(zero=0, gain=1)
    (folder / "rig.json").write_text(json.dumps(rig))
    m = json.loads((REPO / "modules/loquelic-iteritas.json").read_text())
    m["wait"] = 0.05
    m["plan"] = [{"group": "home"}, {"group": "fold", "knob": "fold", "steps": 3}, {"group": "both", "knobs": ["morph", "mod"], "steps": 2}, {"group": "random", "random": 4, "seed": 1}, {"group": "home"}]
    write = lambda: (folder / "modules/own.json").write_text(json.dumps(m))
    write()
    volts = folder / "volts.json"
    volts.write_text("{}")
    ours, theirs = pty.openpty()
    tty.setraw(theirs)
    lines = []

    def card():
        text, v = b"", {}
        while True:
            text += os.read(ours, 1000)
            *whole, text = text.split(b"\n")
            for line in whole:
                line = line.decode()
                if line == "^^v":
                    os.write(ours, b"^^version('blackbird-1.2')\n")
                told = re.findall(r"output\[(\d)\]\.volts = ([-\d.]+)", line)
                if told:
                    lines.append(line)
                    v.update({k: float(x) for k, x in told})
                    part = volts.with_suffix(".new")
                    part.write_text(json.dumps(v))
                    part.replace(volts)
    threading.Thread(target=card, daemon=True).start()
    port = ["--port", os.ttyname(theirs)]

    def run(*words, say="", good=True, **more):
        print("\n$ " + " ".join(words) + "".join("  (%s)" % k for k in more), flush=True)
        done = subprocess.run([sys.executable, *words, *port], cwd=folder, input=say, text=True, capture_output=True, env={**os.environ, "PRETEND_VOLTS": str(volts), **more})
        print(done.stdout + done.stderr, end="", flush=True)
        assert good is None or (done.returncode == 0) == good, "that wasn't meant to happen"
        return done.stdout + done.stderr
    result = lambda name: json.loads((folder / "results" / name).read_text())

    assert "use own_sound.py" in run("capture.py", "run", "own", good=False)
    assert "Right way round" in run("own_sound.py", "tune", "own", say="\n", PRETEND_NUDGE="8")
    assert "Right way round" in run("own_sound.py", "tune", "own", say="\n", PRETEND_NUDGE="4", PRETEND_TIMES="1")
    assert "neither moved" in run("own_sound.py", "tune", "own", say="\n", good=False)
    assert "almost nothing" in run("own_sound.py", "check", "own", good=False, PRETEND_SILENCE="1")
    said = run("own_sound.py", "check", "own")
    assert said.count("works") == 4
    assert run("own_sound.py", "check", "own", PRETEND_TIMES="1").count("works") == 4
    for more in ({}, {"PRETEND_TIMES": "1"}):   # every pair of cables, the wrong way round
        for order, wrong in (("0132", "Modulate Damp"), ("1023", "Morph Fold"), ("2103", "Morph Modulate"), ("3120", "Morph Damp"), ("0213", "Fold Modulate"), ("0321", "Fold Damp")):
            said = run("own_sound.py", "check", "own", good=False, PRETEND_SWAPPED=order, **more)
            last = said.splitlines()[-1]   # it stops before the checks if the second note can't be found, and says which cable finds it
            assert "check the cables to Damp" in last and "Damp" in wrong or all(w in last for w in wrong.split()), "swapped cables must not pass, and it must say which"

    run("own_sound.py", "first", "own")
    found = result("own-first.json")
    assert abs(found["home"]["a_hz"] - 110) < 0.003 and abs(found["home"]["b_hz"] - 178) < 0.003, found["home"]
    assert found["repeats"] and abs(found["pulse_takes_hold_ms"] - 130) <= 10, found
    for knob, t in found["arrives_s"].items():
        assert all(t[k] and 0.35 < t[k] < 0.8 for k in ("up", "down")), (knob, t)   # 0.1 s to get two thirds of the way, so 0.46 to 0.6 to be there
    run("own_sound.py", "first", "own", PRETEND_NO_SYNC="1")
    assert not result("own-first.json")["repeats"], "with no Sync cable it can't repeat"
    run("own_sound.py", "first", "own", good=None, PRETEND_DRIFTS="1")   # a cable check may well fail when the pitch jumps about. It must still finish and save
    late = result("own-first.json")["with_pulse"]["alike_percent_worst_and_middle"]
    assert late["2 to 2.9 s"][0] < 90, late

    run("own_sound.py", "run", "own")
    takes = result("own.json")["takes"]
    assert len(takes) == 13 and [t.get("held_back", False) for t in takes if t["group"] == "random"] == [False, True, False, True]
    assert len(takes[0]["notes_hz"]) == 1 and not any(t["clipped"] for t in takes)
    assert all(line.count("output[") == 4 for line in lines), "every voltage goes in one line"
    m["patch"]["mod"]["volts"] = [0, 2]     # one jack with a smaller range than the rest
    write()
    run("own_sound.py", "run", "own", "random")
    assert max(t["volts"]["mod"] for t in result("own-random.json")["takes"]) <= 2 < max(t["volts"]["fold"] for t in result("own-random.json")["takes"])
    m["home"]["mod"] = 3
    write()
    assert "isn't allowed" in run("own_sound.py", "check", "own", good=False)
    print("\nEverything worked on the pretend module.")


if __name__ == "__main__":
    main()
