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
    def playrec(x, rate, device, input_mapping, output_mapping, dtype):
        volts = float(Path(os.environ["PRETEND_VOLTS"]).read_text())
        x = np.asarray(x)[:, 0]
        y = np.zeros(len(x))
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
    for name in ("capture.py", "rig.py", "rig.json"):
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
    print("\nEverything worked on the pretend rig.")


if __name__ == "__main__":
    main()
