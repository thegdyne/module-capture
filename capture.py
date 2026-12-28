"""Sets voltages on a module, plays a sound through it, and records what comes back.

    capture.py patch  <module>             what to plug in where
    capture.py check  <module>             does every cable do its job? About two minutes
    capture.py run    <module> [group...]  check, then measure
    capture.py numbers <module> [group...] work the numbers out again from the recordings

A module is modules/<module>.json. Nothing in this file is about any one module.
Recordings go in takes/ and stay on this machine. The numbers go in results/ and are committed.
"""
import glob, json, os, sys, time, tty
from datetime import datetime
from pathlib import Path

import numpy as np
import soundfile as sf

HERE = Path(__file__).resolve().parent
RATE = 48000
LEAD = 0.25
CHECK_WAIT = 12   # seconds from setting the knobs to the sound: a slow knob must have arrived


def db(x):
    return 20 * np.log10(max(float(x), 1e-9))


def stop(why):
    sys.exit("STOP: " + why)


def load(name):
    path = HERE / "modules" / (name + ".json")
    if not path.exists():
        stop("no such module. There is: " + ", ".join(sorted(p.stem for p in path.parent.glob("*.json"))))
    m, rig = json.loads(path.read_text()), json.loads((HERE / "rig.json").read_text())
    low, high = m["volts"]
    used = [w["from"] for w in m["patch"].values()]
    if len(m["audio"].get("through", m["audio"]["in"])) != len(m["audio"]["in"]):
        stop("through must give a pair for every input")
    if len(set(used)) != len(used):
        stop("two knobs are on the same output")
    for w in m["patch"].values():
        if w["from"] not in rig["outputs"]:
            stop("the rig has no output called " + w["from"])
    for knobs in [m["home"], m["quiet"]] + [t.get("with", {}) for t in m["plan"]] + [c[k] for c in m["checks"] for k in "ab"]:
        for knob, v in knobs.items():
            if knob not in m["patch"] or not low <= v <= high:
                stop("%s at %s V isn't allowed by %s" % (knob, v, path.name))
    if set(m["home"]) != set(m["patch"]):
        stop("home must give every knob a voltage")
    return m, rig


def show(m, rig):
    print("%s\n\nCables:" % m["name"])
    for w in m["patch"].values():
        print("  Workshop Computer %s  ->  %s" % (rig["outputs"][w["from"]]["socket"], w["to"]))
    a, name = m["audio"], rig["interface"][0]
    print("  %s output %d  ->  %s" % (name, a["out"], a["to"]))
    for i, (source, number) in enumerate(zip(a["from"], a["in"])):
        if a.get("through"):   # an output module on the way back: [what goes in, what comes out] for each side
            into, out = a["through"][i]
            print("  %s  ->  %s" % (source, into))
            source = out
        print("  %s  ->  %s input %d" % (source, name, number))
    if a.get("note"):
        print("  " + a["note"])
    print("\nKnobs and switches:")
    for what, where in m["hands"].items():
        print("  %s: %s" % (what, where))


class Blackbird:
    """The Workshop Computer with the Blackbird card in it, over USB."""
    def __init__(self, rig, port=None):
        for p in [port] if port else sorted(glob.glob("/dev/cu.usbmodem*") + glob.glob("/dev/ttyACM*")):
            if not port and any(name in p for name in rig["interface"]):
                continue   # the audio interface can have a port of its own
            try:
                self.f = os.open(p, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
            except OSError:
                continue
            tty.setraw(self.f)
            time.sleep(1)
            if "blackbird" in self.say("^^v", 0.5):
                break
            os.close(self.f)
        else:
            stop("can't find the Workshop Computer. Is the rack on, the USB in, and the Blackbird card in it?")
        self.say("^^k", 1)
        for o in rig["outputs"].values():
            self.say("output[%d].slew = 0" % o["number"])

    def say(self, text, wait=0.05):
        os.write(self.f, (text + "\n").encode())
        time.sleep(wait)
        try:
            return os.read(self.f, 4096).decode(errors="replace").strip()
        except BlockingIOError:
            return ""

    def close(self):
        os.close(self.f)


def interface(sd, rig, inputs, outputs):
    for i, d in enumerate(sd.query_devices()):
        if d["name"].strip() in rig["interface"] and d["max_input_channels"] >= inputs and d["max_output_channels"] >= outputs:
            return i
    stop("can't find %s with %d inputs and %d outputs. What there is: python rig.py sound" % (rig["interface"][0], inputs, outputs))


class Rig:
    def __init__(self, m, rig, port=None):
        import sounddevice
        self.sd, self.m, self.rig = sounddevice, m, rig
        self.device = interface(sounddevice, rig, max(m["audio"]["in"]), m["audio"]["out"])
        self.volts = Blackbird(rig, port)
        self.say = self.volts.say

    def turn(self, want):
        low, high = self.m["volts"]
        for knob, volts in {**self.m["home"], **want}.items():
            o = self.rig["outputs"][self.m["patch"][knob]["from"]]
            self.say("output[%d].volts = %.4f" % (o["number"], (min(high, max(low, volts)) - o["zero"]) / o["gain"]))

    def play(self, x):
        a = self.m["audio"]
        y = self.sd.playrec(x.reshape(-1, 1), RATE, device=(self.device, self.device), input_mapping=a["in"], output_mapping=[a["out"]], dtype="float32")
        self.sd.wait()
        return np.array(y)

    def settle(self):
        self.turn(self.m["quiet"])
        for _ in range(40):
            time.sleep(0.3)
            if np.sqrt(np.mean(self.play(sound("none", 0.6))[RATE // 3:] ** 2)) < 10 ** (-75 / 20):
                return True
        return False

    def take(self, kind, seconds, want, wait=1):
        quiet = self.settle()
        self.turn(want)
        time.sleep(wait)
        return self.play(sound(kind, seconds)), quiet

    def close(self):
        self.turn(self.m["quiet"])
        self.volts.close()


def sound(kind, seconds):
    x = np.zeros(int(RATE * seconds), np.float32)
    at = int(LEAD * RATE)
    if kind == "click":
        n = RATE // 1000
        x[at:at + n] = 0.95 * np.sin(np.pi * np.arange(n) / n)
    elif kind == "sweep":
        t, r = np.arange(2 * RATE) / RATE, np.log(1000)
        s = 0.3 * np.sin(2 * np.pi * 20 * 2 / r * (np.exp(t * r / 2) - 1))
        s[:480] *= np.linspace(0, 1, 480)
        s[-480:] *= np.linspace(1, 0, 480)
        x[at:at + len(s)] = s
    elif kind == "tone":
        x[at:] = 0.3 * np.sin(2 * np.pi * 1000 * np.arange(len(x) - at) / RATE)
    elif kind == "note":
        n, f = int(0.06 * RATE), int(0.005 * RATE)
        t = np.arange(n) / RATE
        s = 0.15 * (np.sin(2 * np.pi * 1000 * t) + np.sin(2 * np.pi * 1300 * t))
        s[:f] *= np.linspace(0, 1, f)
        s[-f:] *= np.linspace(1, 0, f)
        x[at:at + n] = s
    elif kind != "none":
        stop("no sound called " + kind)
    return x


def first(y):
    a = np.abs(y).max(axis=1)
    return int(np.argmax(a > 0.3 * a[RATE // 3:].max())) * 1000 / RATE


def bright(y):
    p = (np.abs(np.fft.rfft(y, axis=0)) ** 2).sum(axis=1)
    band = lambda low, high: p[len(y) * low // RATE:len(y) * high // RATE].sum() + 1e-12
    return 10 * np.log10(band(3000, 8000) / band(100, 1000))


def alike(a, b):
    a, b = (v[RATE // 2:2 * RATE].ravel() for v in (a, b))
    return 100 * float(np.corrcoef(a, b)[0, 1])


def movement(x):
    """How the pitch and level of the 1 kHz tone move on one side, from 1 s in."""
    n = len(x)
    f = np.fft.fftfreq(n, 1 / RATE)
    a = np.fft.ifft(np.where((f > 400) & (f < 2500), 2 * np.fft.fft(x), 0))[RATE:n - RATE // 4]
    env, k = np.abs(a), np.ones(480) / 480
    w = env[1:] ** 2
    hz = np.angle(a[1:] * np.conj(a[:-1])) * RATE / (2 * np.pi)
    hz = (np.convolve(hz * w, k, "valid") / (np.convolve(w, k, "valid") + 1e-20))[::48]   # 1000 a second
    env = np.convolve(env, k, "valid")[::48]
    cents = 1200 * np.log2(np.clip(hz, 100, 4000) / 1000)
    p = np.abs(np.fft.rfft((cents - cents.mean()) * np.hanning(len(cents)), 1 << 17)) ** 2
    f = np.fft.rfftfreq(1 << 17, 0.001)
    p[(f < 0.1) | (f > 50)] = 0
    low, high = np.percentile(cents, [1, 99])
    quiet, loud = np.percentile(env, [1, 99])
    return {"cents_low": round(float(low), 1), "cents_high": round(float(high), 1), "cents_per_s": round(float(np.sqrt(np.mean((np.diff(cents) * 1000) ** 2)))),
            "strongest_hz": round(float(f[p.argmax()]), 2), "level_db": round(db(env.mean()), 1), "level_range_db": round(db(loud) - db(quiet), 1)}


def swing(y):
    m = movement(y[:, 0])
    return m["cents_high"] - m["cents_low"]


KINDS = {
    "wobbles": (lambda a, b, same: swing(b) - swing(a), "pitch swings %.0f cents more"),
    "quicker": (lambda a, b, same: movement(b[:, 0])["strongest_hz"] - movement(a[:, 0])["strongest_hz"], "wobble got %.1f Hz quicker"),
    "moves": (lambda a, b, same: abs(first(b) - first(a)), "first echo moved %.0f ms"),
    "longer": (lambda a, b, same: db(np.sqrt(np.mean(b[2 * RATE:4 * RATE] ** 2))) - db(np.sqrt(np.mean(a[2 * RATE:4 * RATE] ** 2))), "tail got %.0f dB louder"),
    "louder": (lambda a, b, same: db(np.sqrt(np.mean(b ** 2))) - db(np.sqrt(np.mean(a ** 2))), "%.0f dB louder"),
    "duller": (lambda a, b, same: bright(a) - bright(b), "%.0f dB duller"),
    "differs": (lambda a, b, same: same - alike(a, b), "%.0f%% less alike than two takes with nothing changed"),
}


def heard(y):
    """Did a sound come back? It has to stand well clear of what was there before the sound was played."""
    return np.abs(y).max() > 10 * np.abs(y[:RATE // 5]).max()


def check(r):
    print("Checking the cables", flush=True)
    bad = []
    for c in r.m["checks"]:
        a, quiet = r.take(c["sound"], 6, c["a"], CHECK_WAIT)
        if not a.any():
            stop("%s sends nothing at all. Is this program allowed the microphone?" % r.rig["interface"][0])
        if not quiet:
            stop("the module won't go quiet. Check the cables and knobs in: capture.py patch")
        same = alike(a, r.take(c["sound"], 6, c["a"], CHECK_WAIT)[0]) if c["kind"] == "differs" else 100
        work, words = KINDS[c["kind"]]
        b = r.take(c["sound"], 6, c["b"], CHECK_WAIT)[0]
        if not heard(a) and not heard(b):
            sound = r.m["audio"]
            stop("no sound is coming back, only noise. Check the cable to %s, and the ones from %s. Nothing has been measured" % (sound["to"], " and ".join(sound["from"])))
        found = work(a, b, same)
        good = found >= c["least"]
        print("  %-10s %s  (%s)" % (c["knob"], "works" if good else "NOT WORKING", words % found), flush=True)
        if not good:
            bad.append(r.m["patch"][c["knob"]]["to"])
    if bad:
        stop("check the cable for " + " and ".join(bad) + ". Nothing has been measured")


def takes(m, only):
    low, high = m["volts"]
    for p in m["plan"]:
        if only and p["group"] not in only:
            continue
        for i in range(p.get("steps", 1)):
            want = dict(p.get("with", {}))
            if "knob" in p:
                want[p["knob"]] = round(low + (high - low) * i / (p["steps"] - 1), 4)
            yield p["group"], p["sound"], p["seconds"], want, p.get("wait", 1)


def echoes(y, most=60):
    """The loudest arrivals on each side: ms after the first, dB, and which way up."""
    zero, out = first(y), []
    for side in y.T:
        a = np.abs(side)
        e = np.convolve(a, np.ones(24) / 24, "same")
        floor = max(6 * np.median(e[:RATE // 5]), e.max() / 3000)
        found = []
        while len(found) < most and e.max() > floor:
            i = int(e.argmax())
            j = max(0, i - 48) + int(a[max(0, i - 48):i + 48].argmax())
            found.append([round(j * 1000 / RATE - zero, 2), round(db(a[j]), 1), 1 if side[j] > 0 else -1])
            e[max(0, i - 72):i + 72] = 0
        out.append(sorted(found))
    return out


def peaks(x, most=8):
    """The strongest frequencies in a stretch of sound, as [Hz, dB of a sine that loud]."""
    w = np.hanning(len(x))
    a = 2 * np.abs(np.fft.rfft(x * w, 1 << 17)) / w.sum()
    out = []
    while len(out) < most:
        i = int(a.argmax())
        if a[i] < 10 ** (-85 / 20):
            break
        out.append([round(i * RATE / (1 << 17), 1), round(db(a[i]), 1)])
        a[max(0, i - 55):i + 55] = 0
    return out


def numbers(name, rig):
    folder = HERE / "takes" / name
    run = json.loads((folder / "run.json").read_text())
    for t in run["takes"]:
        y, _ = sf.read(folder / t["file"], always_2d=True)
        n = RATE // 10
        t["level_db"] = [[round(db(np.sqrt(np.mean(y[k:k + n, s] ** 2))), 1) for k in range(0, len(y) - n + 1, n)] for s in range(y.shape[1])]
        if t["sound"] == "click":
            t["first_echo_ms"] = round(first(y) - 1000 * LEAD - rig["round_trip_ms"], 2)
            t["echoes"] = echoes(y)
        if t["sound"] == "note":   # what is in each second of the tail, on each side
            t["peaks"] = [[peaks(y[k:k + RATE, s]) for k in range(RATE // 2, len(y) - RATE + 1, RATE)] for s in range(y.shape[1])]
        if t["sound"] == "tone":
            t["movement"] = [movement(y[:, s]) for s in range(y.shape[1])]
        if t["sound"] == "sweep":
            x = np.abs(np.fft.rfft(sound("sweep", len(y) / RATE)))
            z = np.abs(np.fft.rfft(y, axis=0))
            bands = [round(1000 * 2 ** (k / 3)) for k in range(-16, 13)]
            t["bands_hz"] = bands
            t["bands_db"] = []
            for s in range(y.shape[1]):
                row = []
                for hz in bands:
                    a, b = (int(hz * 2 ** v * len(y) / RATE) for v in (-1 / 6, 1 / 6))
                    row.append(round(10 * np.log10((z[a:b + 1, s] ** 2).sum() / (x[a:b + 1] ** 2).sum() + 1e-12), 1))
                t["bands_db"].append(row)
    homes = [sf.read(folder / t["file"], always_2d=True)[0] for t in run["takes"] if t["group"] == "home"]
    run["homes_alike_percent"] = [round(alike(homes[0], h), 2) for h in homes[1:]]
    out = HERE / "results" / (name + ".json")
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(run, indent=None, separators=(",", ":")).replace('{"file"', '\n{"file"') + "\n")
    clipped = sum(t["clipped"] for t in run["takes"])
    loud = sum(not t["started_quiet"] for t in run["takes"])
    print("%s: %d takes, %d clipped, %d started before it was quiet, %s" % (out.relative_to(HERE), len(run["takes"]), clipped, loud, "home takes " + " and ".join("%s%%" % h for h in run["homes_alike_percent"]) + " like the first" if run["homes_alike_percent"] else "no home takes to compare"))


def measure(r, name, only):
    folder = HERE / "takes" / name
    if folder.exists():
        folder.rename(folder.with_name(name + datetime.now().strftime("-before-%Y%m%d-%H%M%S")))
    folder.mkdir(parents=True)
    plan, done = list(takes(r.m, only)), []
    try:
        for i, (group, kind, seconds, want, wait) in enumerate(plan):
            y, quiet = r.take(kind, seconds, want, wait)
            file, top = "%03d-%s.flac" % (i, group), float(np.abs(y).max())
            sf.write(folder / file, y, RATE, subtype="PCM_24")
            done.append({"file": file, "group": group, "sound": kind, "volts": {**r.m["home"], **want}, "top_db": round(db(top), 1), "clipped": top > 0.98, "started_quiet": quiet, "wait_s": wait})
            print("%3d%%  %-12s %s  loudest %.0f dB%s%s" % (100 * (i + 1) / len(plan), group, " ".join("%s %.2f" % v for v in want.items()), db(top), "  CLIPPED" if top > 0.98 else "", "" if quiet else "  wasn't quiet first"), flush=True)
    finally:
        (folder / "run.json").write_text(json.dumps({"module": r.m["name"], "when": datetime.now().isoformat(timespec="minutes"), "rate": RATE, "patch": r.m["patch"], "hands": r.m["hands"], "outputs": r.rig["outputs"], "takes": done}, indent=1))


def main(args):
    if len(args) < 2 or args[0] not in ("patch", "check", "run", "numbers"):
        sys.exit(__doc__)
    port = None
    if "--port" in args:
        i = args.index("--port")
        port = args[i + 1]
        del args[i:i + 2]
    what, name, only = args[0], args[1], args[2:]
    m, rig = load(name)
    wrong = set(only) - {p["group"] for p in m["plan"]}
    if wrong:
        stop("no group called " + ", ".join(sorted(wrong)))
    tag = "-".join([name] + [g for g in only])   # some groups only: kept apart from the full set
    if what == "patch":
        return show(m, rig)
    if what in ("check", "run"):
        r = Rig(m, rig, port)
        try:
            check(r)
            if what == "run":
                print("All the cables work. Measuring, %d takes" % len(list(takes(m, only))), flush=True)
                measure(r, tag, only)
        finally:
            r.close()
    if what in ("run", "numbers"):
        numbers(tag, rig)


if __name__ == "__main__":
    main(sys.argv[1:])
