"""One run, one switch position, nobody needed. own_sound.py leave <module> [stage], or ./next.sh

It takes the first stage in the module's file that has no results yet. Before it starts it listens, and stops if a switch or a cable isn't
where that stage needs it. Once the window says you can go, there is nothing to do until it's finished.
"""
import json, os, subprocess, sys, time, webbrowser
from datetime import datetime

import numpy as np
import soundfile as sf

import capture as c
import own_sound as o
import tune

KEEP, EARLY = 0.72, 0.005      # seconds of each take kept for modelling, and how much of that is before the pulse takes hold


def shares(y, hz):
    """How much of the sound is at multiples of one pitch, 0 to 1."""
    w = np.blackman(len(y))
    s = np.abs(np.fft.rfft((y - y.mean()) * w)) ** 2
    f = np.fft.rfftfreq(len(y), 1 / o.RATE)
    s[f < 20] = 0
    near = 3.5 * o.RATE / len(y)
    off = np.abs(f - hz * np.maximum(1, np.round(f / hz)))
    return float(s[off < near + 0.0008 * f].sum() / s.sum())


def louder(y, f, n):
    """How loud the nth multiple of a note is beside the note itself, in dB."""
    s, step = o.spectrum(y)
    loud = lambda f: s[max(0, int((f - 3) / step)):int((f + 3) / step) + 1].max()
    return c.db(loud(n * f) / loud(f))


def master(y, a, b):
    """Who is starting the other again, from the sound with Modulate up a little and Damp at 0. Then everything is at multiples of that
    one's pitch. SS has a third oscillator that nobody starts again, but it can't be heard with Damp at 0."""
    by_a, by_b = shares(y, a), shares(y, b)
    return "A" if by_a > 0.95 and by_a > by_b else "B" if by_b > 0.95 else "middle"


def algorithm(home, end, a, b, who):
    """Which algorithm, from the sound at home and the sound with Damp at 5 V. At home PM and SS are one plain note, A, rounded by the same
    curve, but SS goes into it at a third of the size. VO is a string of bursts. With master at B none of that can be heard at home, but then
    PM still ends on a plain B, with no even multiples in it, and SS has only every fourth multiple of B."""
    plain = lambda y, f: shares(y, f) > 0.95 and louder(y, f, 2) < -30
    if who != "B":
        third = louder(home, a, 3)
        return "VO" if not plain(home, a) else "PM" if abs(third + 15) < 2.5 else "SS" if abs(third + 23.4) < 2.5 else "VO"
    return "PM" if plain(end, b) and abs(louder(end, b, 3) + 15) < 2.5 else "SS" if shares(home, 4 * b) > 0.95 else "VO"


def running_at(name):
    """The speed the interface is really at, as the Mac tells it. None if it can't say."""
    if sys.platform != "darwin":
        return None
    try:
        told = json.loads(subprocess.run(["system_profiler", "-json", "SPAudioDataType"], capture_output=True, timeout=30).stdout)
        found = [d["coreaudio_device_srate"] for part in told["SPAudioDataType"] for d in part.get("_items", []) if name in d["_name"] and "coreaudio_device_srate" in d]
        return float(found[0]) if found else None
    except (ValueError, KeyError, subprocess.SubprocessError):
        return None


def converted(y):
    """Does it look as if the computer made it up from a slower recording? Then there is a cliff, and nothing at all above it, not even hiss.
    Only a hint: the module's own top end stops short too, at some pitches."""
    n = 8192
    s = np.mean([np.abs(np.fft.rfft(y[k:k + n] * np.blackman(n))) ** 2 for k in range(0, len(y) - n, n // 2)], axis=0)
    level = lambda low, high: 10 * np.log10(np.median(s[int(low * n / o.RATE):int(high * n / o.RATE)]) + 1e-30)
    return level(30000, 40000) < level(14000, 20000) - 60


def takes_hold(takes):
    """When the pulse takes hold, in ms after it was sent: from then on every take is the same."""
    rough = o.starts(takes)
    if rough is None:
        return None
    ys, n = np.array(takes), o.RATE // 10000
    d = ys.std(axis=0)
    d = d[:len(d) // n * n].reshape(-1, n).mean(axis=1)
    begin, end = int((o.PULSE_AT + rough / 1000 - 0.025) * 10000), int((o.PULSE_AT + rough / 1000 + 0.012) * 10000)
    high = d[int(o.PULSE_AT * 10000):begin].mean()
    for k in range(begin, end):
        if (d[k:k + 60] < 0.08 * high).all():
            return round(k / 10 - 1000 * o.PULSE_AT, 1)
    return rough


class Run:
    def __init__(self, r, name, stage):
        self.r, self.name, self.stage, self.heard = r, name, stage, []
        self.state = {"do": "wait", "knob": "Checking", "off": 0, "step": 0, "hint": "Stay here for a minute. It will say when you can go."}

    def wrong(self, why):
        if self.heard:             # what it went by, so that somebody can look
            folder = c.HERE / "recordings" / (self.name + "-stopped")
            folder.mkdir(parents=True, exist_ok=True)
            file = folder / (self.stage["stage"] + datetime.now().strftime("-%H%M%S"))
            sf.write(file.with_suffix(".flac"), np.concatenate([y for _, y in self.heard]), o.RATE, subtype="PCM_16")
            file.with_suffix(".json").write_text(json.dumps({"why": why, "heard": [{"volts": v, "samples": len(y)} for v, y in self.heard]}) + "\n")
        self.state.update(do="wrong", knob=why)
        for _ in range(30):
            if self.state.get("seen"):
                break
            time.sleep(0.1)
        c.stop(why)

    def check(self):
        m, s = self.r.m, self.stage

        def hear(v, seconds=1.6):
            y = self.r.record_after(v, seconds)
            self.heard.append((v, y))
            return y
        y = hear({})
        if c.db(np.sqrt(np.mean(y ** 2))) < -60:
            self.wrong("No sound is coming back. Check the cable from Out")
        if np.abs(y).max() > 0.98:
            self.wrong("It's too loud for the interface. Turn the attenuator down")
        speed = running_at(self.r.rig["interface"][0])
        if speed and speed != o.RATE:
            self.wrong("The %s is at %g kHz. Open Audio MIDI Setup, pick it, and choose 96,000" % (self.r.rig["interface"][0], speed / 1000))
        self.speed = {"interface_hz": speed, "looks_converted": bool(converted(y))}
        print("  the interface is at %s%s" % ("%g kHz" % (speed / 1000) if speed else "a speed this computer can't tell", ". But there is nothing at all at the top" if converted(y) else ""), flush=True)
        pitches = c.HERE / "results" / (self.name + "-pitches.json")
        end = hear({"damp": 5})
        if s.get("cables"):        # the first run: which notes are they, and does each pitch cable move its own
            first = lambda y: (o.notes(y, 20, 9000, 1) or [1.0])[0]
            a, b = first(y), first(end)
        elif not pitches.exists():
            self.wrong("The first run has to be done first")
        else:
            p = json.loads(pitches.read_text())
            a, b = p["a"], p["b"]
            note = (o.notes(y, 20, 9000, 1) or [1.0])[0]
            if shares(y, note) > 0.95 and louder(y, note, 2) < -30 and 15 < abs(o.cents(note, a)) < 1100:
                self.wrong("Pitch A has moved, from %.1f Hz to %.1f. Was a pitch knob knocked" % (a, note))
        place = lambda who: "in the middle" if who == "middle" else "at " + who
        for again in (True, False):
            who = master(hear({"mod": 1}), a, b)
            which = algorithm(y, end, a, b, who)
            print("  Algorithm sounds like %s, master %s" % (which, place(who)), flush=True)
            if (which, who) == (s["algorithm"], s["master"]) or not again:
                break
            print("  That isn't what this run needs, so listening once more", flush=True)
            time.sleep(1)
            y, end = hear({}), hear({"damp": 5})
        if who != s["master"]:
            self.wrong("master sounds like it's %s. It has to be %s" % (place(who), place(s["master"])))
        if which != s["algorithm"]:
            self.wrong("Algorithm sounds like it's at %s. It has to be at %s" % (which, s["algorithm"]))
        if s.get("cables"):
            if abs(o.cents(b, a)) < 10:
                self.wrong("Damp doesn't go from A to B. Check the cables to Modulate and Damp")
            for jack, near, far, was in (("Pitch A", {"pitch-a": 1}, {"pitch-b": 1}, a), ("Pitch B", {"pitch-b": 1, "damp": 5}, {"pitch-a": 1, "damp": 5}, b)):
                up, still = (o.cents(first(hear(v)), was) for v in (near, far))
                print("  %s: a volt moves it %.0f cents, and the other cable %.0f" % (jack, up, still), flush=True)
                if abs(up - 1200) > 60 or abs(still) > 30:
                    self.wrong("Check the cable to %s" % jack)
            if o.cents(b, a) < 300:
                self.wrong("A and B are too close together. Tune it again")
            pitches.write_text(json.dumps({"a": a, "b": b}) + "\n")
        self.r.turn(s["hold_at"])
        time.sleep(m["wait"])
        hold = takes_hold([self.r.record(1.3) for _ in range(8)])
        if hold is None:
            self.wrong("The pulse doesn't start it again. Check the cable from M6 output 3 to Sync")
        print("  the pulse takes hold after %.1f ms" % hold, flush=True)
        return hold

    def go(self, after):
        hold, todo = self.check(), list(o.plan({**self.r.m, "plan": self.stage["plan"]}, []))
        tag = "%s-%s" % (self.name, self.stage["stage"])
        folder, home = o.folder_for(tag), c.HERE / "recordings" / self.name
        home.mkdir(parents=True, exist_ok=True)
        seconds, begin = o.PULSE_AT + hold / 1000 + KEEP + 0.02, int((o.PULSE_AT + hold / 1000 - EARLY) * o.RATE)
        pieces, done, clipped, began = [], [], 0, time.time()
        print("All good. It takes about %d minutes, and doesn't need you" % round(len(todo) * (seconds + self.r.m["wait"] + 0.45) / 60 + 0.5), flush=True)
        for n, q in enumerate(todo):
            y = self.r.at(q["volts"], seconds, self.r.m["wait"])
            top = float(np.abs(y).max())
            if top < 1e-4:
                self.wrong("The sound has stopped. Has a cable come out?")
            clipped += top > 0.98
            sf.write(folder / ("%03d-%s.flac" % (n, q["group"])), y, o.RATE, subtype="PCM_24")
            pieces.append(y[begin:begin + int(KEEP * o.RATE)])
            done.append({"group": q["group"], "volts": {**self.r.m["home"], **q["volts"]}, "top_db": round(c.db(top), 1), **({"held_back": True} if q.get("held_back") else {})})
            left = (time.time() - began) / (n + 1) * (len(todo) - n - 1)
            self.state.update(do="working", knob=self.stage["say"], part=round(100 * (n + 1) / len(todo)), hint="You can go. Back in about %d min." % max(1, round(left / 60)))
            if n % 20 == 0:
                print("  %3d%%  loudest %.0f dB, about %d min left" % (100 * (n + 1) / len(todo), c.db(top), max(1, round(left / 60))), flush=True)
        sf.write(home / (self.stage["stage"] + ".flac"), np.concatenate(pieces), o.RATE, subtype="PCM_16")
        homes = [p[int(3 * EARLY * o.RATE):] for p, t in zip(pieces, done) if t["volts"] == self.r.m["home"]]
        alike = [round(100 * float(np.corrcoef(homes[0], p)[0, 1]), 2) for p in homes[1:]]
        told = {"module": self.r.m["name"], "stage": self.stage["say"], "when": datetime.now().isoformat(timespec="minutes"), "rate": o.RATE, **self.speed, "each_is_samples": int(KEEP * o.RATE), "pulse_takes_hold_at_sample": int(EARLY * o.RATE),
                "takes_hold_ms": hold, "patch": self.r.m["patch"], "outputs": self.r.rig["outputs"], "homes_alike_percent": alike, "clipped": clipped, "takes": done}
        (c.HERE / "results" / (tag + ".json")).write_text(json.dumps(told, separators=(",", ":")).replace('{"group"', '\n{"group"') + "\n")
        print("%s done: %d takes, %d clipped, home takes %s like the first" % (self.stage["say"], len(done), clipped, " and ".join("%s%%" % a for a in alike)), flush=True)
        self.state.update(do="done", knob=self.stage["say"] + " is done", say="Next: %s. Then paste the same line again." % after["first"] if after else "That was the last one. Tell Claude it's all done.")
        for _ in range(30):
            if self.state.get("seen"):
                break
            time.sleep(0.1)


def leave(r, name, which=None):
    r.record_after = lambda v, seconds: o.after(r.at(v, seconds, r.m["wait"], fire=False), r.rig)
    stages = r.m["stages"]
    names = [s["stage"] for s in stages]
    if which and which not in names:
        c.stop("the stages are " + ", ".join(names))
    (c.HERE / "results").mkdir(exist_ok=True)
    left = [s for s in stages if not (c.HERE / "results" / ("%s-%s.json" % (name, s["stage"]))).exists()]
    if not which and not left:
        return print("Every run is done.")
    stage = stages[names.index(which)] if which else left[0]
    after = next((s for s in left if s is not stage), None)
    for t in stage["plan"]:
        for knob, v in t.get("with", {}).items():
            low, high = c.limits(r.m, knob)
            if not low <= v <= high:
                c.stop("%s at %g V isn't allowed" % (knob, v))
    run = Run(r, name, stage)
    print("%s, run %d of %d. Algorithm at %s, master %s." % (stage["say"], names.index(stage["stage"]) + 1, len(stages), stage["algorithm"], "in the middle" if stage["master"] == "middle" else "at " + stage["master"]), flush=True)
    url = tune.window(run.state)
    print("The window is open: %s" % url, flush=True)
    if not os.environ.get("NO_WINDOW"):
        webbrowser.open(url)
    run.go(after)
