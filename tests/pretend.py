"""A pretend rig, so the tool can be tried with nothing plugged in.   python tests/pretend.py

A made-up Blackbird on a made-up USB port, and a made-up interface with a simple delay on it. Works on Mac and Linux.
"""
import json, os, pty, shutil, subprocess, sys, tempfile, textwrap, threading, tty
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SOUND = textwrap.dedent('''
    import os, numpy as np
    from pathlib import Path
    LATE = 4800 + 37                       # samples there and back
    def query_devices():
        return [{"name": "Speakers", "max_input_channels": 0, "max_output_channels": 2}, {"name": "Pretend 4", "max_input_channels": 4, "max_output_channels": 4}]
    def wait(): pass
    def play(x, rate, device, mapping): pass
    def stop(): pass
    def spring(x, rate, volts):            # hums, bends when it is hit hard, and howls from 3 V
        rng, n, step = np.random.default_rng(), len(x), int(0.04 * rate)
        noise = 1e-5 * rng.standard_normal(n) + 3e-3 * np.sin(2 * np.pi * (50 * np.arange(n) / rate + rng.random()))
        into, y = np.concatenate([np.zeros(LATE), np.tanh(x)[:-LATE]]) + 0.1 * noise, np.zeros(n)
        for k in range(step, n, step):
            m = len(y[k:k + step])
            y[k:k + step] = np.tanh(0.5 * into[k - step:k - step + m] + (0.25 + 0.2505 * volts) * y[k - step:k - step + m])
        return np.clip(y * float(os.environ.get("PRETEND_HOT", 1)), -1, 1) + noise
    def playrec(x, rate, device, input_mapping, output_mapping, dtype):
        volts = float(Path(os.environ["PRETEND_VOLTS"]).read_text())
        x = np.asarray(x)[:, 0]
        y = np.zeros(len(x))
        if os.environ.get("PRETEND_SPRING"):
            y = spring(x, rate, volts)
            return np.stack([y] * len(input_mapping), 1).astype(np.float32)
        if os.environ.get("PRETEND_SILENCE"):        # the cable into the module has come out
            pass
        elif os.environ.get("PRETEND_CABLE"):          # output straight to input
            y[LATE:] = 0.5 * x[:-LATE]
        else:                                        # a delay: 50 ms and 100 ms more for each volt, a few repeats
            step = int(rate * (0.05 + 0.1 * volts))
            for k in range(1, 6):
                at = LATE + k * step
                if at < len(x):
                    y[at:] += 0.5 ** k * x[:-at]
        y = np.stack([y] * len(input_mapping), 1) + 1e-5 * np.random.default_rng(1).standard_normal((len(x), len(input_mapping)))
        return y.astype(np.float32)
''')
OUT_BY, TIMES = 0.03, 0.98                 # how far out the made-up voltage output is


def main():
    folder = Path(tempfile.mkdtemp())
    for name in ("capture.py", "rig.py", "first.py", "rig.json"):
        shutil.copy(REPO / name, folder)
    shutil.copytree(REPO / "modules", folder / "modules")
    (folder / "sounddevice.py").write_text(SOUND)
    volts = folder / "volts"
    volts.write_text("0")
    ours, theirs = pty.openpty()
    tty.setraw(theirs)

    def card():
        text = b""
        while True:
            text += os.read(ours, 1000)
            *lines, text = text.split(b"\n")
            for line in lines:
                line = line.decode()
                if line == "^^v":
                    os.write(ours, b"^^version('blackbird-1.2')\n")
                elif line.startswith("output[1].volts"):
                    part = volts.with_suffix(".new")
                    part.write_text(str(OUT_BY + TIMES * float(line.split("=")[1])))
                    part.replace(volts)
    threading.Thread(target=card, daemon=True).start()
    port, env = ["--port", os.ttyname(theirs)], {**os.environ, "PRETEND_VOLTS": str(volts)}

    def run(*words, say="", good=True, **more):
        print("\n$ " + " ".join(w for w in words if w not in port), flush=True)
        done = subprocess.run([sys.executable, *words], cwd=folder, input=say, text=True, capture_output=True, env={**env, **more})
        print(done.stdout + done.stderr, end="", flush=True)
        assert (done.returncode == 0) == good, "that wasn't meant to happen"
        return done.stdout + done.stderr
    rig = lambda: json.loads((folder / "rig.json").read_text())

    before = rig()
    run("rig.py", "sound")
    run("rig.py", "sound", "Nonsense", good=False)
    run("rig.py", "sound", "Pretend 4")
    assert rig()["interface"] == ["Pretend 4"] and rig()["outputs"] == before["outputs"] and rig()["xport"] == before["xport"]
    run("rig.py", "delay", "1", "1", PRETEND_CABLE="1")
    assert abs(rig()["round_trip_ms"] - 4837 / 48) < 0.3
    readings = ["%.4f" % (OUT_BY + TIMES * v) for v in (0, 1, 2.5, 5)]
    run("rig.py", "meter", "cv1", *port, say="\n".join(["what", "3", *readings]) + "\n")
    assert abs(rig()["outputs"]["cv1"]["zero"] - OUT_BY) < 0.001 and abs(rig()["outputs"]["cv1"]["gain"] - TIMES) < 0.001
    run("rig.py", "meter", "cv1", *port, say="0\n1\n2.9\n5\n", good=False)
    run("capture.py", "patch", "starter")
    assert "OUT 2  ->  Pretend 4 input 6" in run("capture.py", "patch", "desmodus-versio")
    assert "no sound is coming back" in run("capture.py", "check", "starter", *port, good=False, PRETEND_SILENCE="1")
    said = run("capture.py", "run", "starter", *port)
    assert "works" in said and "100.0% like the first" in said or "99.9" in said
    takes = json.loads((folder / "results/starter.json").read_text())["takes"]
    for t in takes:                        # the voltage is corrected, so the echo is where it should be
        assert abs(t["first_echo_ms"] - (50 + 100 * t["volts"]["time"])) < 0.5, t

    # A module that hums, bends and howls. Its file starts with nothing measured, as a real one would
    run("rig.py", "loud", "1", say="what\n90\n2.5\n")
    assert abs(rig()["loudest_volts"]["1"] - 7.07) < 0.01
    m = {"name": "Pretend spring", "volts": [0, 5], "patch": {"feedback": {"from": "cv1", "to": "CV FB"}}, "audio": {"out": 1, "to": "In", "in": [1], "from": ["Out"]},
         "hands": {}, "home": {"feedback": 0}, "quiet": {"feedback": 0}, "howls": "feedback", "checks": [], "plan": []}
    write = lambda: (folder / "modules/spring.json").write_text(json.dumps(m))
    write()
    assert "no checks yet" in run("capture.py", "run", "spring", *port, good=False, PRETEND_SPRING="1")
    run("first.py", "spring", *port, PRETEND_SPRING="1")
    found = json.loads((folder / "results/spring-first.json").read_text())
    assert -52 < found["hum"]["quiet_db"] < -46 and abs(found["hum"]["peaks"][0][0] - 50) < 1, found["hum"]
    assert abs(found["howl"]["howls_at_volts"] - 3) < 0.11 and found["howl"]["tried"][-1]["volts"] < 3.3, found["howl"]
    gains = [t["gain_db"] for t in found["drive"] if t["hz"] == 1000]
    assert abs(gains[0] - gains[1]) < 0.3 and gains[0] - gains[-1] > 0.5, gains

    m["quiet_db"] = -75                    # without its own figure, a hum is never quiet enough
    m["checks"] = [{"knob": "feedback", "kind": "longer", "least": 6, "sound": "click", "a": {}, "b": {"feedback": found["howl"]["last_good_volts"]}}]
    m["plan"] = [{"group": "soft-to-loud", "sound": "tick", "seconds": 3, "levels": [-20, -0.5], "times": 4},
                 {"group": "slow", "sound": "slow", "seconds": 12, "levels": [-30]},
                 {"group": "held", "sound": "held", "seconds": 4, "hz": [200, 1000]},
                 {"group": "feedback", "sound": "click", "seconds": 8, "knob": "feedback", "between": [2, 5], "steps": 7, "times": 2, "stop": "howl"}]
    write()
    assert "won't go quiet" in run("capture.py", "check", "spring", *port, good=False, PRETEND_SPRING="1")
    m["quiet_db"] = found["hum"]["quiet_db"]
    write()
    run("capture.py", "run", "spring", *port, PRETEND_SPRING="1")
    takes = json.loads((folder / "results/spring.json").read_text())["takes"]
    soft, loud = [t for t in takes if t["group"] == "soft-to-loud"]
    assert soft["times"] == 4 and soft["level"] == -20 and loud["top_db"] > soft["top_db"], (soft, loud)
    assert loud["alike_percent"]["above_2k"] > 95 > soft["alike_percent"]["all"], (soft, loud)
    assert len(list((folder / "takes/spring").glob("000-soft-to-loud-?.flac"))) == 4
    tried = [t for t in takes if t["group"] == "feedback"]
    assert [t.get("howled", False) for t in tried] == [False, False, True] and tried[-1]["volts"]["feedback"] == 3, tried
    sys.path.insert(0, str(folder))
    import soundfile as sf
    import numpy as np
    click = [t for t in takes if t["sound"] == "slow"][0]["as_a_click"]
    y = sf.read(folder / click["file"])[0] * click["times_by"]
    at = int(np.abs(y).argmax()) * 1000 / 48000 - click["starts_at_ms"]
    assert abs(at - 40) < 1, at            # the made-up spring's first trip is 40 ms
    m["plan"] = [{"group": "louder", "sound": "held", "seconds": 4, "levels": [-24, -12, -6, -0.5], "stop": "clip"},
                 {"group": "highs", "sound": "slow", "seconds": 12, "levels": [-30], "hz": [400]},
                 {"group": "tap", "sound": "none", "seconds": 3, "say": "Tap it now"}]
    write()
    assert "Tap it now" not in run("capture.py", "run", "spring", *port, PRETEND_SPRING="1", PRETEND_HOT="4")
    takes = json.loads((folder / "results/spring.json").read_text())["takes"]
    assert [t["level"] for t in takes if t["group"] == "louder"] == [-24, -12, -6] and takes[2]["clipped"] and not takes[1]["clipped"], takes
    highs = dict(zip(takes[-1]["bands_hz"], takes[-1]["bands_db"][0]))
    assert highs[250] is None and highs[1000] is not None, highs
    assert "Tap it now" in run("capture.py", "run", "spring", "tap", *port, PRETEND_SPRING="1")
    print("\nEverything worked on the pretend rig.")


if __name__ == "__main__":
    main()
