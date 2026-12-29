"""Everything in one go. own_sound.py all <module> opens a window that says when to flick a switch, hears that it's been done, and carries on.

The stages are in the module's file. Every take is kept whole in takes/. What is needed for modelling, from just before the pulse takes hold,
is put end to end in recordings/<module>/<stage>.flac, with where each one is in results/<module>-<stage>.json.
To start again part way: own_sound.py all <module> <stage>, which does that one and the ones after it.
"""
import json, os, time, webbrowser
from datetime import datetime

import numpy as np
import soundfile as sf

import capture as c
import own_sound as o
import tune

SECONDS, KEEP, EARLY = 1.4, 0.72, 0.005    # each take, how much of it is kept for modelling, and how much of that is before the pulse
MOVES = 8                                  # seconds, for all four knobs moving together


def gesture(m, n, t):
    """Where every knob is at t seconds. All four move at once, each at its own speed."""
    speeds = [(0.31, 0.47, 0.23, 0.61), (0.9, 0.5, 1.3, 0.7)][n]
    return {k: round((0.5 - 0.5 * np.cos(2 * np.pi * s * t)) * 0.9 * c.limits(m, k)[1], 4) for k, s in zip(m["patch"], speeds)}


class Sitting:
    def __init__(self, r, name):
        self.r, self.name, self.hold = r, name, r.m["takes_hold_ms"] / 1000
        self.at = int((o.PULSE_AT + self.hold) * o.RATE)
        self.state = {"do": "wait", "knob": "", "off": 0, "step": 0}

    def take(self, want):
        return self.r.at(want, SECONDS, self.r.m["wait"])

    def sounds(self):
        """A short stretch after the pulse, at the setting where the switches make a difference."""
        return self.take(self.r.m["both"])[self.at + o.RATE // 50:self.at + o.RATE // 2]

    def flick(self, stage, before):
        """Say what to flick, and wait until it sounds different three times running. The pulse makes each take the same but for the switch."""
        self.state.update(do="flick", knob=stage["flick"], to=stage["to"])
        print("\n>>> Flick %s to %s\n\a" % (stage["flick"], stage["to"]), flush=True)
        changed = 0
        while changed < 3:
            now = self.sounds()
            changed = changed + 1 if np.corrcoef(now, before)[0, 1] < 0.98 or abs(c.db(now.std() / before.std())) > 1 else 0
        self.state.update(do="working", knob=stage["say"])
        print("Heard it", flush=True)

    def settings(self, stage):
        out = []
        for p in o.plan({**self.r.m, "plan": stage["plan"]}, []):
            out.append(p)
        return out

    def stage(self, stage, left):
        """left: takes still to do after this stage, for saying how long there is to go."""
        todo, tag = self.settings(stage), "%s-%s" % (self.name, stage["stage"])
        folder, home = o.folder_for(tag), c.HERE / "recordings" / self.name
        home.mkdir(parents=True, exist_ok=True)
        pieces, done, clipped, began = [], [], 0, time.time()
        for n, p in enumerate(todo):
            y = self.take(p["volts"])
            top = float(np.abs(y).max())
            if top < 1e-4:
                c.stop("nothing is coming back any more. Has a cable come out? Start again with: own_sound.py all %s %s" % (self.name, stage["stage"]))
            clipped += top > 0.98
            sf.write(folder / ("%03d-%s.flac" % (n, p["group"])), y, o.RATE, subtype="PCM_24")
            begin = self.at - int(EARLY * o.RATE)
            pieces.append(y[begin:begin + int(KEEP * o.RATE)])
            t = {"group": p["group"], "volts": {**self.r.m["home"], **p["volts"]}, "top_db": round(c.db(top), 1)}
            if p.get("held_back"):
                t["held_back"] = True
            done.append(t)
            each = (time.time() - began) / (n + 1)
            self.state.update(do="working", knob=stage["say"], part=round(100 * (n + 1) / len(todo)), minutes=max(1, round(each * (len(todo) - n - 1) / 60)), all_minutes=max(1, round(each * (len(todo) - n - 1 + left) / 60)))
            if n % 20 == 0:
                print("  %s %3d%%  loudest %.0f dB, about %d min left of this one" % (stage["say"], 100 * (n + 1) / len(todo), c.db(top), self.state["minutes"]), flush=True)
        sf.write(home / (stage["stage"] + ".flac"), np.concatenate(pieces), o.RATE, subtype="PCM_16")
        moved = [self.gestures(n, folder, home, stage) for n in range(stage.get("gestures", 0))]
        homes = [q[int(3 * EARLY * o.RATE):] for q, t in zip(pieces, done) if t["volts"] == self.r.m["home"]]
        alike = [round(100 * float(np.corrcoef(homes[0], q)[0, 1]), 2) for q in homes[1:]] if homes and homes[0].std() > 1e-4 else []
        told = {"module": self.r.m["name"], "stage": stage["say"], "when": datetime.now().isoformat(timespec="minutes"), "rate": o.RATE, "each_is_samples": int(KEEP * o.RATE), "pulse_takes_hold_at_sample": int(EARLY * o.RATE),
                "takes_hold_ms": self.r.m["takes_hold_ms"], "patch": self.r.m["patch"], "outputs": self.r.rig["outputs"], "homes_alike_percent": alike, "clipped": clipped, "gestures": moved, "takes": done}
        (c.HERE / "results").mkdir(exist_ok=True)
        (c.HERE / "results" / (tag + ".json")).write_text(json.dumps(told, separators=(",", ":")).replace('{"group"', '\n{"group"') + "\n")
        print("%s done: %d takes, %d clipped, home takes %s like the first" % (stage["say"], len(done), clipped, " and ".join("%s%%" % a for a in alike) or "not compared"), flush=True)

    def gestures(self, n, folder, home, stage):
        """All four moving together, 20 times a second. Over USB, so when each was sent is written down."""
        self.state.update(do="working", knob="%s, all four moving" % stage["say"])
        self.r.turn(gesture(self.r.m, n, 0))
        time.sleep(1)
        sent, began = [], time.time()

        def move(t):
            def act():
                sent.append([round(time.time() - began, 4), list(gesture(self.r.m, n, t).values())])
                self.r.turn(gesture(self.r.m, n, t))
            return act
        began = time.time()
        y = self.r.record(MOVES + 1.5, True, [(0.7 + t, move(t)) for t in np.arange(0, MOVES, 0.06)])
        file = "%s-moving-%d.flac" % (stage["stage"], n + 1)
        sf.write(folder / file, y, o.RATE, subtype="PCM_24")
        sf.write(home / file, y, o.RATE, subtype="PCM_16")
        return {"file": file, "sent": sent}


def everything(r, name, start=None):
    m = r.m
    stages = m["stages"]
    names = [s["stage"] for s in stages]
    if start and start not in names:
        c.stop("the stages are " + ", ".join(names))
    first = names.index(start) if start else 0
    s = Sitting(r, name)
    url = tune.window(s.state)
    print("The window is open: %s" % url, flush=True)
    if not os.environ.get("NO_WINDOW"):
        webbrowser.open(url)
    if first == 0:
        s.state.update(do="working", knob="Checking the cables", part=0)
        bad = o.check(r)[1]
        if bad:
            c.stop("check the cable for %s. Nothing has been measured" % " and ".join(bad))
    count = [len(s.settings(x)) for x in stages]
    began = time.time()
    before = None
    for i in range(first, len(stages)):
        stage = stages[i]
        if "flick" in stage and i > first:
            s.flick(stage, before)
        elif "flick" in stage:
            print("Starting at %s, so %s has to be at %s already" % (stage["say"], stage["flick"], stage["to"]), flush=True)
        s.stage(stage, sum(count[i + 1:]))
        before = s.sounds()
    s.state.update(do="done", knob="", say="All recorded. Go back to Claude Code and tell it: the sitting is done.")
    print("\nAll done, in %.0f minutes" % ((time.time() - began) / 60), flush=True)
    for _ in range(30):
        if s.state.get("seen"):
            break
        time.sleep(0.1)
