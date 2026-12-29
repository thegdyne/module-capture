"""A pretend module that makes its own sound, to try own_sound.py with nothing plugged in.   python tests/pretend_own.py

Two sines pushing each other's phase, a folder, and a pulse that starts both again. It only has to have the right things in it: it isn't a
model of any real one. Works on Mac and Linux.
"""
import json, os, pty, re, shutil, subprocess, sys, tempfile, textwrap, threading, time, tty, urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SOUND = textwrap.dedent('''
    import json, os, threading, time, numpy as np
    from pathlib import Path
    has, now, count = lambda k: os.environ.get("PRETEND_" + k), {}, [0]
    def query_devices(): return [{"name": "Pretend 4", "max_input_channels": 6, "max_output_channels": 4}]
    def read():
        v = json.loads(Path(os.environ["PRETEND_VOLTS"]).read_text())
        v = [v.get(str(k), 0) for k in (1, 2, 3, 4)]                 # morph, fold, mod, damp
        order = has("SWAPPED")                                        # which cable is in each: 0132 is mod and damp the wrong way round
        return [v[int(k)] for k in order] if order else v
    def make(x, rate, was, to, at):
        n, late = len(x), int(float(has("LATE") or 0.13) * rate)
        t = np.arange(n) / rate
        move = np.where(t < at, 0, 1 - np.exp(-np.maximum(0, t - at) / 0.1))    # a knob takes about half a second
        morph, fold, mod, damp = (u + (v - u) * move for u, v in zip(was, to))
        count[0] += 1
        rng = np.random.default_rng(count[0])                         # different for every take, and the same every time this is run
        hz = np.array([110.0, 178.0]) * (2 ** (rng.normal(0, 20, 2) / 1200) if has("DRIFTS") else 1)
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
        switch = Path(has("SWITCHES")).read_text() if has("SWITCHES") else "pm"
        if switch != "pm":                                            # not like the real ones. Only different from each other
            y = y * {"ss": np.cos(phase[1]), "vo": np.exp(-(phase[1] / 2 / np.pi) % 1 * 3), "vo-master-a": np.exp(-(phase[0] / 2 / np.pi) % 1 * 3), "vo-master-b": np.cos(phase[0] + phase[1])}[switch]
        y = 2 / np.pi * np.arcsin(np.sin(np.pi / 2 * y * (1 + fold)))
        return (0.3 * y * (0 if has("SILENCE") else 1) + 1e-5 * rng.standard_normal(n)).astype(np.float32)
    class InputStream:                                               # all the time, for tuning. The pitches are wherever the hand has put them
        def __init__(self, device, samplerate, channels, dtype, callback):
            self.rate, self.channels, self.tell, self.on = samplerate, channels, callback, True
        def start(self): threading.Thread(target=self.go, daemon=True).start()
        def stop(self): self.on = False
        def close(self): pass
        def go(self):
            phase, n, due = np.zeros(2), self.rate // 20, time.time()
            while self.on:
                hz, damp = json.loads(Path(os.environ["PRETEND_PITCH"]).read_text()), read()[3] / 5
                p = phase[:, None] + 2 * np.pi * np.array([[hz["a"]], [hz["b"]]]) * np.arange(1, n + 1) / self.rate
                phase, (a, b) = p[:, -1] % (2 * np.pi), np.sin(p)
                if has("B_FIRST"): a, b = b, a
                y = (1 - damp) * (a + b) / 2 + damp * a * b if has("TIMES") else (1 - damp) * a + damp * b + (1 - damp) * damp * a * b
                self.tell(np.repeat(0.3 * y[:, None], self.channels, 1).astype(np.float32), n, None, None)
                due += n / self.rate
                time.sleep(max(0, due - time.time()))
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
    for name in ("capture.py", "own_sound.py", "tune.py", "sitting.py", "leave.py"):
        shutil.copy(REPO / name, folder)
    (folder / "modules").mkdir()
    (folder / "sounddevice.py").write_text(SOUND)
    rig = json.loads((REPO / "rig.json").read_text())
    rig["interface"] = ["Pretend 4"]
    for o in rig["outputs"].values():
        o.update(zero=0, gain=1)
    (folder / "rig.json").write_text(json.dumps(rig))
    m = json.loads((REPO / "modules/loquelic-iteritas.json").read_text())
    m.update(wait=0.05, takes_hold_ms=130)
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
    def by_hand(a, b, fine=2.0, stuck=None, **more):
        """Somebody who only does what the window says. Coarse is clumsy, and Fine only reaches a couple of semitones."""
        print("\n$ own_sound.py tune own  (from %g and %g Hz)%s" % (a, b, "".join("  (%s)" % k for k in more)), flush=True)
        at, put = {"a-coarse": a, "b-coarse": b, "a-fine": 0.0, "b-fine": 0.0}, folder / "pitch.json"
        def write_pitch():
            part = put.with_suffix(".new")
            part.write_text(json.dumps({k: at[k + "-coarse"] * 2 ** (at[k + "-fine"] / 12) for k in "ab"}))
            part.replace(put)
        write_pitch()
        p = subprocess.Popen([sys.executable, "own_sound.py", "tune", "own", *port], cwd=folder, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             env={**os.environ, "PRETEND_VOLTS": str(volts), "PRETEND_PITCH": str(put), "NO_WINDOW": "1", "PYTHONUNBUFFERED": "1", **more})
        url, began, told = p.stdout.readline().split()[-1], time.time(), []
        assert b"<title>Tuning" in urllib.request.urlopen(url).read()
        while time.time() - began < 90:
            s = json.loads(urllib.request.urlopen(url + "state").read())
            if not told or told[-1] != (s["knob"], s["do"]):
                told.append((s["knob"], s["do"]))
            if s["do"] == "done":
                break
            way = {"right": 1, "left": -1, "either": 1}.get(s["do"], 0)
            if s["do"] in ("left", "right") and stuck == s["knob"]:          # it won't go any further, so press the button
                urllib.request.urlopen(url + "skip", data=b"")
                time.sleep(1)
                continue
            if way and s["knob"].endswith("coarse"):
                at[s["knob"]] *= 2 ** (way * (0.25 if abs(s["off"]) < 300 else 1) / 12)
            elif way:
                at[s["knob"]] = max(-fine, min(fine, at[s["knob"]] + way * 0.05))
            write_pitch()
            time.sleep(0.1)
        if told[-1][1] != "done":
            p.kill()
            print("  stuck. It said:", told[-12:], at, s)
        said = p.stdout.read()
        p.wait()
        print("  %.0f s. It said: %s\n  %s" % (time.time() - began, ", ".join(" ".join(t) for t in told), said.strip()), flush=True)
        assert "Right way round" in said and p.returncode == 0
        now = json.loads(put.read_text())
        assert (stuck or abs(now["a"] / 110 - 1) < 0.03) and abs(now["b"] / 178 - 1) < 0.03, now
        assert len(told) < 40, "it keeps changing its mind"

    by_hand(500, 505)                       # both at noon, nearly the same
    by_hand(60, 45, PRETEND_B_FIRST="1")    # the other one heard at home, and B under A
    by_hand(400, 300, PRETEND_TIMES="1")    # both heard at once, and they have to cross
    by_hand(130, 400, stuck="a-coarse")     # A won't go low enough
    by_hand(3000, 18)                       # one too high for a tune, one too low to hear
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
    run("own_sound.py", "first", "own", PRETEND_LATE="0.39")   # the real one took hold this late, and the last window ran off the end
    assert abs(result("own-first.json")["pulse_takes_hold_ms"] - 390) <= 10
    run("own_sound.py", "first", "own", PRETEND_NO_SYNC="1")
    assert not result("own-first.json")["repeats"], "with no Sync cable it can't repeat"
    run("own_sound.py", "first", "own", good=None, PRETEND_DRIFTS="1")   # a cable check may well fail when the pitch jumps about. It must still finish and save
    late = result("own-first.json")["with_pulse"]["alike_percent_worst_and_middle"]
    assert late["2 to 2.9 s"][0] < 90, late

    def sit(*start, flicks):
        """The whole sitting, with somebody who flicks a switch a while after being told to, and does nothing else."""
        print("\n$ own_sound.py all own %s" % " ".join(start), flush=True)
        switches = folder / "switches"
        switches.write_text(start[0] if start else "pm")
        p = subprocess.Popen([sys.executable, "own_sound.py", "all", "own", *start, *port], cwd=folder, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             env={**os.environ, "PRETEND_VOLTS": str(volts), "PRETEND_SWITCHES": str(switches), "NO_WINDOW": "1", "PYTHONUNBUFFERED": "1"})
        url, told, began, todo = p.stdout.readline().split()[-1], [], time.time(), list(flicks)
        while p.poll() is None and time.time() - began < 240:
            try:
                now = json.loads(urllib.request.urlopen(url + "state").read())
            except OSError:
                break
            if now["do"] == "flick" and (not told or told[-1] != now["knob"] + " " + now["to"]):
                told.append(now["knob"] + " " + now["to"])
                time.sleep(1.5)
                assert json.loads(urllib.request.urlopen(url + "state").read())["do"] == "flick", "it went on before the switch was flicked"
                part = switches.with_suffix(".new")
                part.write_text(todo.pop(0))
                part.replace(switches)
            time.sleep(0.1)
        said = p.stdout.read()
        print(said, "  told to:", told, flush=True)
        assert p.wait() == 0 and not todo and "All done" in said
    few = lambda seed: [{"group": "home", "times": 2}, {"group": "fold", "knob": "fold", "steps": 3}, {"group": "random", "random": 4, "seed": seed}, {"group": "home"}]
    for n, stage in enumerate(m["stages"]):
        stage["plan"] = few(n)
    write()
    names = ["pm", "ss", "vo", "vo-master-a", "vo-master-b"]
    sit(flicks=names[1:])
    import soundfile as sf
    for stage in names:
        got = result("own-%s.json" % stage)
        y, rate = sf.read(folder / "recordings/own" / (stage + ".flac"))
        assert rate == 96000 and len(got["takes"]) == 10 and len(y) == 10 * got["each_is_samples"]
        assert sum(t.get("held_back", False) for t in got["takes"]) == 2 and min(got["homes_alike_percent"]) > 99.9
        assert len(got["gestures"]) == (0 if "master" in stage else 2) and all(len(g["sent"]) > 100 for g in got["gestures"])
    sit("vo-master-a", flicks=["vo-master-b"])   # carrying on from part way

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
