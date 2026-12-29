"""For a filter. One run for each place of a knob that has no CV input, and nobody needed once it says you can go.

    filters.py patch <module>            what to plug in where
    filters.py leave <module> [stage]    the next run that has no results yet, or that one. ./next.sh does this, and pushes

The interface plays the sound into the filter, and moves its cutoff from a second output, so both are in step with the recording. The
Workshop Computer holds the cutoff still. The first run finds out what the voltages do. The rest are checked against it, so a knob that has
been knocked is noticed. It copes with a filter that sings by itself.
"""
import json, os, sys, time, webbrowser
from datetime import datetime

import numpy as np
import soundfile as sf

import capture as c
import own_sound as o
import tune
from leave import running_at

RATE = o.RATE
LEAD = 0.25                        # seconds of nothing before the sound
TAIL = 1.0                         # and after it, for the ringing
EARLY = 0.02                       # seconds kept from before the sound comes back
QUIET = -30                        # dB under the most the interface can do, for finding the cutoff
WINDOW = (-14, -4.5)               # how loud the loudest test sound should come back, in dB under the top
SHAPES = {"LP": lambda x: 1 + 0 * x, "BP": lambda x: 1j * x, "HP": lambda x: -x * x, "N": lambda x: 1 - (0.674 * x) ** 2}   # N is LP and HP added
AT = np.geomspace(28, 20000, 360)


# ---- sounds, 0 dB being the most the interface can do ----

def sweep(seconds=2.0, low=15, high=40000):
    t, r = np.arange(int(seconds * RATE)) / RATE, np.log(high / low)
    s = np.sin(2 * np.pi * low * seconds / r * (np.exp(t * r / seconds) - 1))
    s[:480] *= np.linspace(0, 1, 480)
    s[-480:] *= np.linspace(1, 0, 480)
    return s


def saw(hz, seconds):
    """Made of sines, so nothing in it is false."""
    t = np.arange(int(seconds * RATE)) / RATE
    s = sum(np.sin(2 * np.pi * hz * k * t) / k for k in range(1, int(20000 / hz) + 1))
    return s / np.abs(s).max()


def steps(hz, levels, each=0.4):
    """One note, louder and louder. The levels are in dB."""
    t = np.arange(int(len(levels) * each * RATE)) / RATE
    size = np.repeat([10 ** (v / 20) for v in levels], int(each * RATE))
    size = np.convolve(np.pad(size, (240, 240), "edge"), np.ones(481) / 481, "valid")
    return size * np.sin(2 * np.pi * hz * t)


def drums():
    rng, n = np.random.default_rng(1), int(4 * RATE)
    x, beat = np.zeros(n + RATE), RATE // 4
    def put(at, s, size):
        x[at:at + len(s)] += size * s
    t = np.arange(RATE // 3) / RATE
    kick = np.sin(2 * np.pi * (48 * t + 9 * (1 - np.exp(-t / 0.03)))) * np.exp(-t / 0.09)
    noise = lambda long: rng.standard_normal(len(t)) * np.exp(-t / long) / 3
    for k in range(16):
        if k % 8 in (0, 3, 5):
            put(k * beat, kick, 1)
        if k % 4 == 2:
            put(k * beat, noise(0.06) + 0.4 * np.sin(2 * np.pi * 190 * t) * np.exp(-t / 0.05), 0.8)
        put(k * beat, np.diff(noise(0.015), prepend=0), 0.5)
    return x[:n] / np.abs(x[:n]).max()


def chords():
    parts = []
    for notes in ((110, 130.81, 164.81), (87.31, 130.81, 174.61), (98, 146.83, 196), (82.41, 123.47, 164.81)):
        s = sum(saw(f * d, 1.0) for f in notes for d in (0.998, 1.002))
        s[:960] *= np.linspace(0, 1, 960)
        s[-960:] *= np.linspace(1, 0, 960)
        parts.append(s)
    x = np.concatenate(parts)
    return x / np.abs(x).max()


def sound(p):
    kind = p["sound"]
    if kind == "sweep":
        return sweep()
    if kind == "click":
        return np.sin(np.pi * np.arange(48) / 48)
    if kind == "nothing":
        return np.zeros(int(p.get("seconds", 1) * RATE))
    if kind == "steps":
        return steps(p["hz"], p["levels"])
    if kind == "saw":
        return saw(p["hz"], p.get("seconds", 3))
    if kind in ("drums", "chords"):
        return {"drums": drums, "chords": chords}[kind]()
    c.stop("no sound called " + kind)


def movement(kind, n):
    """What the cutoff does while the sound plays, 0 to 1. Never below nothing."""
    t = np.arange(n) / RATE
    if kind == "jumps":
        return (t * 4 % 1 < 0.5).astype(float)
    if kind == "glide":            # up, and back down
        return 1 - np.abs(2 * t / t[-1] - 1)
    if kind == "wobble":
        return (1 - np.cos(2 * np.pi * 5 * t)) / 2
    if kind == "buzz":
        return (1 - np.cos(2 * np.pi * 150 * t)) / 2
    c.stop("no movement called " + kind)


# ---- working out what the filter did ----

def click_of(x, y):
    """What one perfect click would have brought back. Everything the filter added comes out before the start, so it isn't counted."""
    size = 1 << int(np.ceil(np.log2(len(y) + RATE)))
    a = np.fft.rfft(x, size)
    power = np.abs(a) ** 2
    f = np.fft.rfftfreq(size, 1 / RATE)
    keep = np.clip((f - 12) / 6, 0, 1) * np.clip((41000 - f) / 2000, 0, 1)
    return np.fft.irfft(np.fft.rfft(y, size, axis=0) * (np.conj(a) * keep / (power + 1e-6 * power.max()))[:, None], size, axis=0)


def response(click, start):
    """How loud each frequency comes back, on both sides, from the moment the sound arrives."""
    begin, n = start - RATE // 1000, int(0.95 * RATE)
    h = click[begin:begin + n].copy()
    h[-n // 5:] *= (0.5 + 0.5 * np.cos(np.linspace(0, np.pi, n // 5 + (n % 5 > 0))))[:, None][-len(h[-n // 5:]):]
    f = np.fft.rfftfreq(1 << 18, 1 / RATE)
    s = np.abs(np.fft.rfft(h, 1 << 18, axis=0))
    return np.stack([np.interp(AT, f, s[:, k]) for k in range(s.shape[1])], 1)


def fit(got):
    """The two pole filter nearest to it: which outputs those are, the cutoff in Hz, Q, and the size of each side."""
    want = 20 * np.log10(got + 1e-12)
    use = want > want.max(axis=0) - 45
    want = np.maximum(want, want.max(axis=0) - 45)

    def off(pair, hz, q):
        x = AT / hz
        under = 1 - x * x + 1j * x / q
        d = np.stack([20 * np.log10(np.abs(SHAPES[k](x) / under) + 1e-6) for k in pair], 1)
        size = np.array([np.median((want - d)[use[:, k], k]) for k in (0, 1)])
        return want - np.maximum(d + size, want.max(axis=0) - 45), size
    miss = lambda *a: float(np.sqrt(np.mean(np.minimum(np.abs(off(*a)[0]), 12) ** 2)))
    best = min((miss(pair, hz, q), pair, hz, q) for pair in (("LP", "BP"), ("BP", "LP"), ("HP", "N"), ("N", "HP")) for hz in np.geomspace(25, 24000, 50) for q in np.geomspace(0.12, 120, 14))
    err, pair, hz, q = best
    step = np.array([0.1, 0.25])
    while step.max() > 1e-4:       # feel around it, closer and closer
        tries = [(miss(pair, hz * np.exp(a * step[0]), q * np.exp(b * step[1])), hz * np.exp(a * step[0]), q * np.exp(b * step[1])) for a in (-1, 0, 1) for b in (-1, 0, 1)]
        new = min(tries)
        if new[0] < err - 1e-9:
            err, hz, q = new
        else:
            step /= 2
    size = off(pair, hz, q)[1]
    return {"outputs": list(pair), "hz": round(float(hz), 2), "q": round(float(q), 4), "size_db": [round(float(v), 2) for v in size], "off_by_db": round(err, 2)}


def song(y):
    """Is it singing, with nothing going in? The note, and how loud each multiple of it is on both sides."""
    y = y - y.mean(axis=0)
    loud = [c.db(np.sqrt(np.mean(y[:, k] ** 2))) for k in range(y.shape[1])]
    s = [o.spectrum(y[:, k]) for k in range(y.shape[1])]
    step = s[0][1]
    both = sum(v[0] for v in s)
    both[:int(20 / step)] = 0
    i = int(both.argmax())
    near = lambda f, a: a[max(0, int((f - 4) / step)):int((f + 4) / step) + 1].max()
    at = i * step
    clear = c.db(near(at, both)) - c.db(np.median(both[int(20 / step):int(20000 / step)]))
    sings = bool(max(loud) > -45 and clear > 45)
    told = {"sings": sings, "level_db": [round(v, 1) for v in loud]}
    if sings:
        l, m, r = np.log(both[i - 1:i + 2] + 1e-12)
        at = (i + 0.5 * (l - r) / (l - 2 * m + r)) * step
        told["hz"] = round(float(at), 2)
        told["multiples_db"] = [[round(c.db(near(k * at, a)), 1) for k in range(1, 9) if k * at < 40000] for a, _ in s]
    return told


class Filter(c.Rig):
    """One number for the cutoff, "reach": the Workshop Computer's voltage first, and when that's at its top, the interface's on top of it."""
    def __init__(self, m, rig, port=None):
        super().__init__(m, rig, port)
        self.hold, self.move = m["hold"], m["move"]
        self.top = c.limits(m, self.hold)[1]
        self.most = rig["loudest_volts"].get(str(self.move["out"])) or rig["loudest_volts"][str(m["audio"]["out"])]
        self.now = None

    def record(self, reach, x, move=None, much=0, tail=TAIL):
        volts = min(reach, self.top)
        if volts != self.now:
            self.turn({self.hold: volts})
            self.now = volts
            time.sleep(self.m["wait"])
        still = max(0, reach - self.top) / self.most
        if still + much > 1.0001 or np.abs(x).max(initial=0) > 1:
            c.stop("that is more than %s can send" % self.rig["interface"][0])
        a, lead = self.m["audio"], int(LEAD * RATE)
        out = np.zeros((lead + len(x) + int((tail + 0.45) * RATE), 2), np.float32)
        out[lead:lead + len(x), 0] = x
        out[:, 1] = still
        if move:
            out[lead:lead + len(x), 1] += much * movement(move, len(x))
        out = np.clip(out, -1, 1)
        y = self.sd.playrec(out, RATE, device=(self.device, self.device), input_mapping=a["in"], output_mapping=[a["out"], self.move["out"]], dtype="float32", **o.as_asked())
        self.sd.wait()
        y = np.array(y)
        if not y.any():
            c.stop("%s sends nothing at all. Is this program allowed the microphone?" % self.rig["interface"][0])
        return out[:, 0], y

    def close(self):
        self.now = None
        super().close()


class Run:
    def __init__(self, r, name, stage):
        self.r, self.name, self.stage = r, name, stage
        self.setup_file = c.HERE / "results" / (name + "-setup.json")
        self.setup = json.loads(self.setup_file.read_text()) if self.setup_file.exists() else None
        self.state = {"do": "wait", "knob": "Checking", "off": 0, "step": 0, "plain": True, "hint": "Stay here. It will say when you can go."}

    def seen(self):
        for _ in range(30):
            if self.state.get("seen"):
                break
            time.sleep(0.1)

    def wrong(self, why):
        self.state.update(do="wrong", knob=why)
        self.seen()
        c.stop(why)

    def look(self, reach, seconds=1.0):
        """Where the cutoff is, from a quiet sweep."""
        x, y = self.r.record(reach, 10 ** (QUIET / 20) * sweep(seconds))
        click = click_of(x, y)
        start = self.setup["trip"] if self.setup else self.trip
        return fit(response(click, start))

    def reach(self, hz):
        """The voltages for a cutoff, from what the first run found. None if it can't get there."""
        v, f = np.array(self.setup["reach"]), np.log(self.setup["hz"])
        return float(np.interp(np.log(hz), f, v)) if f[0] - 0.05 <= np.log(hz) <= f[-1] + 0.05 else None

    def guide(self, knob, ask, hint):
        """Somebody turns a knob until ask() has said "stop" twice."""
        good, began = 0, time.time()
        while good < 2:
            do = ask()
            good = good + 1 if do == "stop" else 0
            self.state.update(knob=knob, do=do, hint=hint if do != "stop" else "Good. Hands off for a second.")
            if time.time() - began > 600:
                self.wrong("Nobody turned " + knob)
        self.state.update(do="wait", knob="Checking", hint="Hands off now. It will say when you can go.")

    def listen(self, hz=2000, seconds=0.8):
        """Nothing in. Singing or not."""
        return song(self.r.record(self.reach(hz), np.zeros(int(seconds * RATE)), tail=0)[1][int(0.45 * RATE):])

    def first(self):
        """Only once: the delay, the two hand settings, and what the voltages do."""
        m, top = self.r.m, self.r.top + self.r.most
        x, y = self.r.record(top, 10 ** (QUIET / 20) * sweep())
        click = np.abs(click_of(x, y)).max(axis=1)
        self.trip = int(click[:RATE].argmax())
        if click[self.trip] < 20 * np.median(click[:RATE]):
            self.wrong("No sound is coming back. Check the cables to %s, and from %s" % (m["audio"]["to"], " and ".join(self.stage["outputs"])))
        low, high = m["lowest"]

        def cutoff():
            got = self.look(0, 0.6)
            print("  cutoff %.0f Hz" % got["hz"], flush=True)
            return "right" if got["hz"] < low else "left" if got["hz"] > high else "stop"
        self.guide("cutoff", cutoff, "Slowly. It listens about once a second.")
        # What the voltages do, and that each cable does it. Both sides have to be the outputs they should.
        vs, hz, q = [], [], []
        for v in np.linspace(0, top, 14):
            got = self.look(float(v))
            if hz and got["hz"] < hz[-1] * 1.05:
                if hz[-1] > 9000:
                    break
                self.wrong("The cutoff stops going up at %.0f Hz. Check the cable to %s" % (hz[-1], self.r.move["to"] if v > self.r.top else m["patch"][self.r.hold]["to"]))
            self.outputs(got)
            vs.append(round(float(v), 4)); hz.append(got["hz"]); q.append(got["q"])
            print("  %.2f V  %.0f Hz  Q %.2f" % (v, hz[-1], q[-1]), flush=True)
            if got["hz"] > 16000:
                break
        if hz[-1] < 5000:
            self.wrong("The cutoff only gets to %.0f Hz. Are the knobs CV1 and CV2 fully right" % hz[-1])
        still = self.look(1.0)["hz"]      # both cables, one at a time
        a = self.moved(1.0, 10 ** (QUIET / 20) * sweep(1.0))
        print("  %s: 0.2 of full moves it from %.0f to %.0f Hz" % (self.r.move["to"], still, a["hz"]), flush=True)
        if a["hz"] < still * 1.15:
            self.wrong("Check the cable from %s output %d to %s" % (self.r.rig["interface"][0], self.r.move["out"], self.r.move["to"]))
        self.setup = {"trip": self.trip, "reach": vs, "hz": hz, "q": q}
        for k, out in enumerate(self.stage["outputs"]):
            def level():
                at = self.reach(300)
                _, y = self.r.record(at, steps(self.look(at)["hz"], [0], 0.5), tail=0.1)
                peak = c.db(np.abs(y[:, k]).max())
                print("  %s comes back at %.1f dB" % (out, peak), flush=True)
                return "down" if peak > WINDOW[1] else "up" if peak < WINDOW[0] else "stop"
            self.guide("the attenuator after " + out, level, "A little at a time. Then leave it alone until everything is done.")
        got = self.look(self.reach(1000))
        self.setup.update(size_db=got["size_db"], when=datetime.now().isoformat(timespec="minutes"))
        self.setup_file.write_text(json.dumps(self.setup) + "\n")

    def moved(self, reach, x):
        """The same look, with only the interface's own cable pushing the cutoff."""
        keep, self.r.top = self.r.top, reach     # everything over this comes from the interface
        try:
            x, y = self.r.record(reach + 0.2 * self.r.most, x)
        finally:
            self.r.top = keep
        return fit(response(click_of(x, y), self.trip))

    def outputs(self, got):
        want = self.stage["outputs"]
        if got["outputs"] != want:
            self.wrong("%s and %s are the wrong way round. Swap them at the module" % tuple(want) if got["outputs"] == want[::-1] else "Those sound like %s and %s. This run needs %s and %s" % (*got["outputs"], *want))
        if got["off_by_db"] > 4:
            self.wrong("That doesn't sound like a filter (%.1f dB out). Are both cables from the module in" % got["off_by_db"])

    def before(self):
        """The knob with no CV: is it where this run needs it, and is everything else where it was?"""
        s, done = self.stage, {}
        for t in self.r.m["stages"]:
            f = c.HERE / "results" / ("%s-%s.json" % (self.name, t["stage"]))
            if f.exists() and t is not s:
                done[t["stage"]] = json.loads(f.read_text())["place"]
        q_of = lambda t: done.get(t, {}).get("q")
        if s.get("guide"):
            def ask():
                sings = self.listen()["sings"]
                if s["sings"]:
                    return "stop" if sings else "right"
                if sings:
                    return "left"
                q = self.look(self.reach(2000))["q"]
                print("  Q %.1f" % q, flush=True)
                return "stop" if q > 1.5 * (q_of(s["over"]) or 8) else "right"
            self.guide(s["knob"], ask, s["guide"])
        place = self.listen()
        if place["sings"] != s["sings"]:
            self.wrong("It isn't singing. %s has to be %s" % (s["knob"], s["to"]) if s["sings"] else "It's singing. Turn %s back. It has to be %s" % (s["knob"], s["to"]))
        if place["sings"]:
            off = place["hz"] / 2000
            if not 0.65 < off < 1.3:
                self.wrong("It sings at %.0f Hz, and that should be near 2000. Has cutoff, CV1 or CV2 been knocked" % place["hz"])
            for t, was in done.items():
                if was.get("sings") and was["outputs"] == s["outputs"]:
                    near = abs(place["hz"] / was["hz"] - 1) < 0.01 and max(abs(a - b) for a, b in zip(place["multiples_db"][0][:3], was["multiples_db"][0][:3])) < 1
                    if near:
                        self.wrong("%s hasn't moved since the last run. It has to be %s" % (s["knob"], s["to"]))
        else:
            for hz in (300, 2000):
                got = self.look(self.reach(hz))
                self.outputs(got)
                if abs(np.log(got["hz"] / hz)) > 0.15:
                    self.wrong("The cutoff is at %.0f Hz, and should be near %d. Has cutoff, CV1 or CV2 been knocked" % (got["hz"], hz))
                # How loud it is, is only sure at the higher one: heavily damped and low, the capacitors that keep out steady voltages bend the curve
                if hz == 2000 and s["outputs"] == self.r.m["stages"][0]["outputs"] and max(abs(a - b) for a, b in zip(got["size_db"], self.setup["size_db"])) > 1.5:
                    self.wrong("It isn't as loud as it was. Has input, or an attenuator, been knocked")
            place.update(q=got["q"], cutoff_hz=got["hz"])
            over, under = q_of(s.get("over")), q_of(s.get("under"))
            if over and got["q"] < 1.25 * over:
                self.wrong("%s isn't far enough right. It has to be %s" % (s["knob"], s["to"]))
            if under and got["q"] > under / 1.25:
                self.wrong("%s is too far right. It has to be %s" % (s["knob"], s["to"]))
        place["outputs"] = s["outputs"]
        print("  %s: %s" % (s["knob"], "singing at %.0f Hz" % place["hz"] if place["sings"] else "Q %.2f" % place["q"]), flush=True)
        return place

    def todo(self):
        out, missed = [], set()
        for p in self.r.m["plan"]:
            if p.get("only", self.stage["sings"]) != self.stage["sings"]:
                continue
            for hz in p["cutoff"]:
                at = self.reach(hz)
                if at is None:
                    missed.add(hz)
                    continue
                for level in p.get("level", [0]):
                    for note in p.get("notes", [None]):
                        q = {k: v for k, v in p.items() if k not in ("cutoff", "level", "notes", "only")}
                        q.update(cutoff=hz, reach=round(at, 4), level=level)
                        if note:
                            q["hz"] = round(note * hz, 3)
                        if "much" in q and max(0, at - self.r.top) / self.r.most + q["much"] > 1:
                            c.stop("the cutoff can't be moved that far from %g Hz" % hz)
                        out.append(q)
        return out, sorted(missed)

    def go(self, after):
        speed = running_at(self.r.rig["interface"][0])
        if speed and speed != RATE:
            self.wrong("The %s is at %g kHz. Open Audio MIDI Setup, pick it, and choose 96,000" % (self.r.rig["interface"][0], speed / 1000))
        if self.stage is self.r.m["stages"][0]:
            self.setup = None
            self.first()
        elif not self.setup:
            self.wrong("The first run has to be done first")
        place = self.before()
        todo, missed = self.todo()
        if missed:
            print("  Out of reach, so left out: " + ", ".join("%g Hz" % f for f in missed), flush=True)
        tag, trip = "%s-%s" % (self.name, self.stage["stage"]), self.setup["trip"]
        folder, home = o.folder_for(tag), c.HERE / "recordings" / self.name
        home.mkdir(parents=True, exist_ok=True)
        long = lambda q: len(sound(q)) / RATE + TAIL + 1.6
        whole, spent, began = sum(long(q) for q in todo), 0, time.time()
        print("All good. It takes about %d minutes, and doesn't need you" % round(whole / 60 + 0.5), flush=True)
        pieces, done, clipped, at = [], [], 0, 0
        for n, q in enumerate(todo):
            tail = 0.1 if q["sound"] in ("nothing", "steps", "saw") else TAIL
            x, y = self.r.record(q["reach"], 10 ** (q["level"] / 20) * sound(q), q.get("move"), q.get("much", 0), tail)
            top = float(np.abs(y).max())
            if top < 1e-5:
                self.wrong("The sound has stopped. Has a cable come out?")
            clipped += top > 0.98
            sf.write(folder / ("%03d-%s.flac" % (n, q["group"])), y, RATE, subtype="PCM_24")
            begin, end = trip + int((LEAD - EARLY) * RATE), min(len(y), trip + int((LEAD + tail) * RATE) + len(sound(q)))
            piece = y[begin:end]
            size = float(np.abs(piece).max()) / 0.99 or 1.0
            pieces.append(piece / size)
            t = {**q, "starts_at": at, "samples": len(piece), "times_by": size, "top_db": round(c.db(top), 1)}
            at += len(piece)
            if q["sound"] == "sweep" and not place["sings"]:
                t["fit"] = fit(response(click_of(x, y), trip))
            if q["sound"] == "nothing" and not q.get("move"):
                t["song"] = song(piece[int(0.1 * RATE):])
            done.append(t)
            spent += long(q)
            left = (time.time() - began) * (whole / spent - 1)
            self.state.update(do="working", knob=self.stage["say"], part=round(100 * spent / whole), hint="You can go. Back in about %d min." % max(1, round(left / 60)))
            if n % 8 == 0 or top > 0.98:
                print("  %3d%%  %s, loudest %.0f dB%s" % (100 * spent / whole, q["group"], c.db(top), "  CLIPPED" if top > 0.98 else ""), flush=True)
        end = self.listen() if place["sings"] else self.look(self.reach(2000))      # has anything drifted? Beside "place"
        sf.write(home / (self.stage["stage"] + ".flac"), np.concatenate(pieces), RATE, subtype="PCM_16")
        told = {"module": self.r.m["name"], "stage": self.stage["say"], "when": datetime.now().isoformat(timespec="minutes"), "rate": RATE, "interface_hz": speed, "outputs": self.stage["outputs"], "sound_starts_at_sample": int(EARLY * RATE),
                "full_is_volts": self.r.most, "place": place, "at_the_end": end, "clipped": clipped, "left_out_hz": missed, "takes": done}
        (c.HERE / "results" / (tag + ".json")).write_text(json.dumps(told, separators=(",", ":")).replace('{"group"', '\n{"group"') + "\n")
        print("%s done: %d takes, %d clipped" % (self.stage["say"], len(done), clipped), flush=True)
        self.state.update(do="done", knob=self.stage["say"] + " is done", say="Next: %s. Then run the same line again." % after["first"] if after else "That was the last one. Tell Claude it's all done.")
        self.seen()


def show(m, rig):
    c.show(m, rig)
    print("\nAnd one more cable:\n  %s output %d  ->  %s" % (rig["interface"][0], m["move"]["out"], m["move"]["to"]))


def main(args):
    port = None
    if "--port" in args:
        i = args.index("--port")
        port = args[i + 1]
        del args[i:i + 2]
    if len(args) < 2 or args[0] not in ("patch", "leave"):
        sys.exit(__doc__)
    what, name, which = args[0], args[1], (args[2:] or [None])[0]
    m, rig = c.load(name)
    if m.get("kind") != "filter":
        c.stop("that one isn't a filter")
    if what == "patch":
        return show(m, rig)
    stages = m["stages"]
    names = [s["stage"] for s in stages]
    if which and which not in names:
        c.stop("the stages are " + ", ".join(names))
    (c.HERE / "results").mkdir(exist_ok=True)
    left = [s for s in stages if not (c.HERE / "results" / ("%s-%s.json" % (name, s["stage"]))).exists()]
    if not which and not left:
        return print("Every run is done.")
    stage = stages[names.index(which)] if which else left[0]
    after = next((s for s in left if s is not stage), None)
    print("%s, run %d of %d. First: %s." % (stage["say"], names.index(stage["stage"]) + 1, len(stages), stage["first"]), flush=True)
    r = Filter(m, rig, port)
    try:
        run = Run(r, name, stage)
        url = tune.window(run.state)
        print("The window is open: %s" % url, flush=True)
        if not os.environ.get("NO_WINDOW"):
            webbrowser.open(url)
        run.go(after)
    finally:
        r.close()


if __name__ == "__main__":
    main(sys.argv[1:])
