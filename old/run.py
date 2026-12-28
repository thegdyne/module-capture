import glob, json, os, sys, time, tty, zipfile
import numpy as np
import sounddevice as sd
import soundfile as sf
RATE, OUT, IN = 48000, 3, [5, 6]
KNOBS = {"size": 1, "regen": 2, "dense": 3, "tone": 4}
FIX = {"size": (0.0297, 0.9815)}
HOME = {"size": 2.5, "regen": 1.25, "dense": 0, "tone": 2.5}
steps = lambda n: [round(5 * i / (n - 1), 4) for i in range(n)]
PLAN = [("home", 6, "click", {})]
PLAN += [("size", 4, "click", {"size": v, "regen": 0}) for v in steps(17)]
PLAN += [("dense", 5, "click", {"dense": v, "regen": 0}) for v in steps(11)]
PLAN += [("dense+regen", 6, "click", {"dense": v}) for v in steps(11)]
PLAN += [("tone", 6, "sweep", {"tone": v}) for v in steps(11)]
PLAN += [("home", 6, "click", {})]
PLAN += [("regen", 8, "click", {"regen": v}) for v in steps(21)]
PLAN += [("home", 6, "click", {})]
WORK = os.path.expanduser("~/src/module-capture/takes")
ZIP = os.path.expanduser("~/Downloads/desmodus-run.zip")
db = lambda x: 20 * np.log10(max(float(x), 1e-9))

def say(text, wait=0.05):
    os.write(f, (text + "\n").encode())
    time.sleep(wait)
    try:
        return os.read(f, 4096).decode(errors="replace").strip()
    except BlockingIOError:
        return ""

def workshop():
    global f
    for port in sys.argv[1:] or glob.glob("/dev/cu.usbmodem*"):
        if "M6" in port:
            continue
        f = os.open(port, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
        tty.setraw(f)
        time.sleep(1)
        if "blackbird" in say("^^v", 0.5):
            return
        os.close(f)
    sys.exit("STOP: can't find the Workshop Computer. Is the rack on and the USB in?")

def m6():
    for i, d in enumerate(sd.query_devices()):
        if d["name"].strip() in ("M6", "MOTU M6") and d["max_input_channels"] >= 6 and d["max_output_channels"] >= 4:
            return i
    sys.exit("STOP: can't find the M6")

def turn(**want):
    for name, volts in {**HOME, **want}.items():
        zero, gain = FIX.get(name, (0, 1))
        say("output[%d].volts = %.4f" % (KNOBS[name], (min(5, max(0, volts)) - zero) / gain))

def sound(kind, seconds):
    x = np.zeros(int(RATE * seconds), np.float32)
    at = RATE // 4
    if kind == "click":
        n = RATE // 1000
        x[at:at + n] = 0.95 * np.sin(np.pi * np.arange(n) / n)
    if kind == "sweep":
        t = np.arange(2 * RATE) / RATE
        r = np.log(1000)
        s = 0.3 * np.sin(2 * np.pi * 20 * 2 / r * (np.exp(t * r / 2) - 1))
        s[:480] *= np.linspace(0, 1, 480)
        s[-480:] *= np.linspace(1, 0, 480)
        x[at:at + len(s)] = s
    return x

def take(kind, seconds):
    y = sd.playrec(sound(kind, seconds).reshape(-1, 1), RATE, device=(M6, M6), input_mapping=IN, output_mapping=[OUT], dtype="float32")
    sd.wait()
    return np.array(y)

def clear():
    turn(size=0, regen=0)
    for _ in range(40):
        time.sleep(0.3)
        if np.sqrt(np.mean(take("none", 0.6)[RATE // 3:] ** 2)) < 10 ** (-75 / 20):
            return True
    return False

def measure(kind, seconds, want):
    ok = clear()
    turn(**want)
    time.sleep(1)
    return take(kind, seconds), ok

def shape(y):
    n = RATE // 100
    e = np.sqrt(np.mean(y[:len(y) // n * n].reshape(-1, n, 2) ** 2, axis=1))
    return 20 * np.log10(np.maximum(e, 10 ** (-80 / 20)))

def change(a, b):
    a, b = shape(a), shape(b)
    heard = (a > -79) | (b > -79)
    return float(np.mean(np.abs(a - b)[heard])) if heard.any() else 0

M6 = m6()
workshop()
done = []
try:
    say("^^k", 1)
    for n in KNOBS.values():
        say("output[%d].slew = 0" % n)
    print("Checking the cables, about a minute", flush=True)
    plain, ok = measure("click", 5, {"regen": 0})
    if not plain.any():
        sys.exit("STOP: no sound from the M6 at all. Check Terminal is allowed the microphone")
    if not ok:
        sys.exit("STOP: the reverb won't go quiet. Is CV Out 2 going to Regen, and the Regen knob fully left?")
    start = lambda y: int(np.argmax(np.abs(y).max(axis=1) > 0.3 * np.abs(y[RATE // 3:]).max())) * 1000 / RATE
    late = lambda y: db(np.sqrt(np.mean(y[2 * RATE:4 * RATE] ** 2)))
    def bright(y):
        p = np.abs(np.fft.rfft(y[:, 1])) ** 2
        return 10 * np.log10((p[len(y) * 3000 // RATE:len(y) * 8000 // RATE].sum() + 1e-12) / (p[len(y) * 100 // RATE:len(y) * 1000 // RATE].sum() + 1e-12))
    def alike(p, q):
        return float(np.corrcoef(p[RATE // 2:2 * RATE].ravel(), q[RATE // 2:2 * RATE].ravel())[0, 1])
    test = lambda **w: measure("click", 5, {"regen": 0, **w})[0]
    same = alike(plain, test())
    moved = start(plain) - start(test(size=1))
    fades = late(test(regen=2.2)) - late(plain)
    dense = alike(test(regen=1.5), test(regen=1.5, dense=5))
    dull = bright(measure("sweep", 6, {"regen": 0})[0]) - bright(measure("sweep", 6, {"regen": 0, "tone": 0})[0])
    bad = []
    for name, good, words in (
            ("Size", moved > 30, "first echo moved %.0f ms" % moved),
            ("Regen", fades > 15, "tail got %.0f dB louder" % fades),
            ("Dense", dense < same - 0.05, "%.0f%% the same as before, %.0f%% when nothing changed" % (100 * dense, 100 * same)),
            ("Tone", dull > 6, "%.0f dB duller" % dull)):
        print("  %-6s %s  (%s)" % (name, "works" if good else "NOT WORKING", words), flush=True)
        if not good:
            bad.append(name)
    if bad:
        sys.exit("STOP: check the cable for " + " and ".join(bad) + ". Nothing has been measured")
    os.makedirs(WORK, exist_ok=True)
    for old in glob.glob(WORK + "/*"):
        os.remove(old)
    print("All four work. Measuring now, about 15 minutes. Leave it alone", flush=True)
    for i, (group, seconds, kind, want) in enumerate(PLAN):
        y, ok = measure(kind, seconds, want)
        name = "%02d-%s.flac" % (i, group)
        sf.write(os.path.join(WORK, name), y, RATE, subtype="PCM_16")
        top = float(np.abs(y).max())
        done.append({"file": name, "group": group, "sound": kind, "volts": {**HOME, **want}, "top_db": round(db(top), 1), "clipped": top > 0.98, "started_quiet": ok})
        note = ("  CLIPPED" if top > 0.98 else "") + ("" if ok else "  tail hadn't cleared")
        print("%3d%%  %-12s %s  loudest %.0f dB%s" % (100 * (i + 1) / len(PLAN), group, " ".join("%s %.2f" % (k, v) for k, v in want.items()), db(top), note), flush=True)
finally:
    turn(size=0, regen=0)
    os.close(f)
    if done:
        with open(os.path.join(WORK, "run.json"), "w") as j:
            json.dump({"rate": RATE, "corrected": FIX, "takes": done}, j, indent=1)
        with zipfile.ZipFile(ZIP, "w") as z:
            for name in sorted(os.listdir(WORK)):
                z.write(os.path.join(WORK, name), name)
        print("Saved %s, %.0f MB, %d of %d takes" % (ZIP, os.path.getsize(ZIP) / 1e6, len(done), len(PLAN)))
