"""For a module with two oscillators in it, that makes its own sound. Nothing is played into it but a pulse to start it again.

    own_sound.py patch <module>             what to plug in where
    own_sound.py tune  <module>             says how far to turn each pitch, while you turn it
    own_sound.py first <module>             the cables, does the pulse make it repeat, how slow is each knob, what do the cables add
    own_sound.py check <module>             only the cables
    own_sound.py run   <module> [group...]  the cables, then everything in the plan

A module is modules/<module>.json, with "makes_sound" in it. Recordings go in takes/, at 96 kHz, and the numbers in results/.
A and B are the pitches of its two oscillators. A line at 2A-B is a note at twice A less B.
"""
import json, sys, time
from datetime import datetime

import numpy as np
import soundfile as sf

import capture as c

RATE = c.RATE = 96000      # its false notes and squeals are wanted, so nothing may be lost under 48 kHz
PULSE_AT = 0.25            # seconds into a take
NEAR = 25                  # cents: near enough, when tuning
UP = 12                    # dB a line has to rise by to count
SEEN = -50                 # dB under the loudest line: anything fainter isn't there
LINES = [(i, j) for i in range(9) for j in range(-8, 9) if 0 < i + abs(j) <= 8 and (i or j > 0)]
WINDOWS = ((0.01, 0.1), (0.1, 0.3), (0.3, 1), (1, 2), (2, 2.9))   # seconds after the pulse


def pulse(seconds, fire=True, every=None):
    """Up only, never below nothing. The interface sends it, so it is in step with the recording. every: again and again, that far apart."""
    x = np.zeros(int(RATE * seconds), np.float32)
    if fire:
        for at in np.arange(PULSE_AT, seconds if every else PULSE_AT + 0.001, every or 1):
            x[int(at * RATE):int(at * RATE) + RATE // 100] = 0.95
    return x


def spectrum(y):
    w = np.hanning(len(y))
    size = 1 << (int(np.ceil(np.log2(len(y)))) + 2)
    return 2 * np.abs(np.fft.rfft(y * w, size)) / w.sum(), RATE / size


def notes(y, low=30, high=2000, most=2):
    """The strongest notes, lowest first, leaving out any that are only a multiple of a lower one. Good to about a hundredth of a cent
    when it's clean."""
    a, step = spectrum(y)
    a = a.copy()
    a[:int(low / step)] = a[int(high / step):] = 0
    top, out = a.max(), []
    while len(out) < 8 and a.max() > max(1e-4, 0.05 * top):
        i = int(a.argmax())
        l, m, r = np.log(a[i - 1:i + 2] + 1e-12)
        out.append(((i + 0.5 * (l - r) / (l - 2 * m + r)) * step, float(np.exp(m))))
        wide = int(3 * RATE / len(y) / step)
        a[max(0, i - wide):i + wide] = 0
    multiple = lambda f, g: round(f / g) > 1 and abs(cents(f, g * round(f / g))) < 10
    out = [(f, loud) for f, loud in out if not any(multiple(f, g) and louder > loud for g, louder in out)]
    out = sorted(f for f, _ in sorted(out, key=lambda n: -n[1])[:most])
    t = np.arange(len(y)) / RATE
    for _ in range(2):   # then by how far each has slid between the two halves
        for k, f in enumerate(out):
            z, half = y * np.exp(-2j * np.pi * f * t), len(y) // 2
            w = np.hanning(half)
            slid = np.angle((z[half:2 * half] * w).sum() * np.conj((z[:half] * w).sum()))
            if abs(slid) < 2:
                out[k] = f + slid / (2 * np.pi * half / RATE)
    return out


def lines(y, a, b):
    """How loud each note that A and B can make together is, in dB."""
    s, step = spectrum(y)
    out = {}
    for i, j in LINES:
        f = abs(i * a + j * b)
        if 20 < f < RATE / 2 - 100:
            k, wide = int(round(f / step)), max(1, int(1 / step))
            out[i, j] = c.db(s[k - wide:k + wide + 1].max())
    return out


def told(i, j):
    part = lambda n, name: "" if not n else ("" if n == 1 else "%d" % n) + name
    return part(i, "A") + ("" if not (i and j) else "+" if j > 0 else "-") + part(abs(j), "B")


def cents(f, g):
    return 1200 * np.log2(f / g)


class Own(c.Rig):
    def record(self, seconds, fire=True, during=(), every=None):
        """during: [(seconds in, what to do)]. Those go over USB, so they land a few ms late, and not always the same."""
        a = self.m["audio"]
        x, began = pulse(seconds, fire, every), time.time()
        y = self.sd.playrec(x.reshape(-1, 1), RATE, device=(self.device, self.device), input_mapping=a["in"], output_mapping=[a["out"]], dtype="float32")
        for at, act in during:
            time.sleep(max(0, began + at - time.time()))
            act()
        self.sd.wait()
        y = np.array(y)[:, 0]
        if not y.any():
            c.stop("%s sends nothing at all. Is this program allowed the microphone?" % self.rig["interface"][0])
        return y

    def at(self, want, seconds=2.25, wait=None, fire=True):
        self.turn(want)
        time.sleep(self.m.get("wait", 3) if wait is None else wait)
        return self.record(seconds, fire)


def after(y, rig):
    """What came after the pulse: the way there and back, and a little to spare."""
    return y[int((PULSE_AT + rig["round_trip_ms"] / 1000 + 0.03) * RATE):]


def both_notes(r, hear):
    """A and B, lowest first. With everything at home there may be only one of them, and the other at the far end of a knob:
    "other" in the module's file says which. hear(want) sets the knobs and records."""
    found = notes(hear({}))
    if len(found) == 1:
        found = sorted(found + [f for f in notes(hear(r.m["other"])) if abs(cents(f, found[0])) > 10][:1])
    return found


def home_notes(r):
    """A and B now, and what comes out with everything at home."""
    y = after(r.at({}, 2.5), r.rig)
    rms = c.db(np.sqrt(np.mean(y ** 2)))
    if rms < -60:
        c.stop("almost nothing is coming back (%.0f dB). Check the cable from %s, and that the module is on" % (rms, r.m["audio"]["from"][0]))
    if np.abs(y).max() > 0.98:
        c.stop("it's too loud for the interface. Turn it down before the interface, then start again")
    want, found = r.m["tuned"], both_notes(r, lambda v: after(r.at(v, 2.5), r.rig) if v else y)
    if len(found) < 2:
        c.stop("only one note can be heard (%s), at home and with %s. Are the four tone knobs fully left, and the switches where patch says? If so, check the cables to %s" % (", ".join("%.1f Hz" % f for f in found), " ".join("%s at %g V" % v for v in r.m["other"].items()), " and ".join(r.m["patch"][k]["to"] for k in r.m["other"])))
    off = [abs(cents(f, g)) for f, g in zip(found, (want["a"], want["b"]))]
    if max(off) > 100:
        c.stop("it isn't in tune: %.1f and %.1f Hz, where %g and %g are wanted. If tune said they were good, check the cables to %s: one of those notes is found by turning it up. If not, run own_sound.py tune" % (*found, want["a"], want["b"], " and ".join(r.m["patch"][k]["to"] for k in r.m["other"])))
    return found, y


# What each cable must do, and nothing else can. Each is given the lines before and after, and says yes or no.
def rises(was, now, which):
    top = max(now.values())
    return [k for k in which if k in was and now[k] - was[k] > UP and now[k] - top > SEEN]


def fold(was, now):      # odd ones only: three, five or seven times, and nothing at an even place
    odd, even = rises(was, now, [(3, 0), (5, 0), (7, 0), (0, 3), (0, 5), (0, 7)]), rises(was, now, [(2, 0), (0, 2), (1, 1), (1, -1)])
    return bool(odd) and not [k for k in even if now[k] > max(now[t] for t in odd) - 15]


def morph(was, now):     # twice each, and nothing where A and B meet
    two, both = rises(was, now, [(2, 0), (0, 2)]), rises(was, now, [(1, 1), (1, -1)])
    return bool(two) and not [k for k in both if now[k] > max(now[t] for t in two) - 15]


def mod(was, now):       # the sum or the difference, and the next ones out. When both push equally, the two at A-B cancel
    return len(rises(was, now, [(1, 1), (1, -1)])) >= 1 and len(rises(was, now, [(1, 2), (1, -2), (2, 1), (2, -1)])) >= 2


def damp(was, now):
    """Either it hands over from one note to the other, which no other knob can do: the other is now the loudest, and nothing but its own
    multiples is within 20 dB. Or it goes to the two multiplied: the sum and difference, no further out, and A itself goes down."""
    ends = [(1, 0), (0, 1)]
    before, there = max(ends, key=was.get), max(now, key=now.get)
    if there in ends and there != before and was[before] - was[there] > 20:
        return not [k for k in now if k[0] * there[1] != k[1] * there[0] and now[k] > now[there] - 20]
    near, far = rises(was, now, [(1, 1), (1, -1)]), rises(was, now, [(1, 2), (1, -2), (2, 1), (2, -1), (3, 0)])
    return len(near) == 2 and bool(was[1, 0] - now[1, 0] > 6) and not [k for k in far if now[k] > min(now[n] for n in near) - 15]


KINDS = {"fold": (fold, "adds odd ones, such as 3A or 5A, and nothing at 2A or A+B"), "morph": (morph, "adds 2A and 2B, and nothing at A+B"),
         "mod": (mod, "adds A+B or A-B, and the ones beyond, such as 2A-B"), "damp": (damp, "hands over from one note to the other, or takes A down and adds A+B and A-B only")}


def check(r, keep=None):
    """Each knob at four voltages. One of them has to show its own change, clear of what any other cable would do."""
    (a, b), y = home_notes(r)
    print("Checking the cables. A is %.2f Hz, B is %.2f" % (a, b), flush=True)
    was, out, bad = lines(y, a, b), {}, []
    for k in r.m["checks"]:
        knob, (good, words) = k["knob"], KINDS[k["kind"]]
        high, tries = c.limits(r.m, knob)[1], []
        for part in (0.25, 0.5, 0.75, 1):
            v = round(high * part, 3)
            whole = r.at({knob: v})
            if keep:
                keep("check-%s-%.2f" % (knob, v), whole)
            now = lines(after(whole, r.rig), a, b)
            new = sorted(rises(was, now, was), key=lambda n: -now[n])[:6]
            tries.append({"volts": v, "works": good(was, now), "a_db": round(now[1, 0] - was[1, 0], 1), "b_db": round(now[0, 1] - was[0, 1], 1), "new": [[told(*n), round(now[n], 1)] for n in new]})
        works = [t["volts"] for t in tries if t["works"]]
        if k["kind"] == "fold" and not tries[-1]["works"]:   # Morph half way up is a triangle, which is odd ones too. All the way up it isn't
            works = []
        out[knob] = {"works": bool(works), "tries": tries}
        print("  %-10s %s" % (knob, "works  (%s, at %g V)" % (words, works[0]) if works else "NOT AS EXPECTED. It should be the one that %s" % words), flush=True)
        if not works:
            bad.append(r.m["patch"][knob]["to"])
            for t in tries:
                print("      %4.2f V: A %+.0f dB, B %+.0f dB, new: %s" % (t["volts"], t["a_db"], t["b_db"], ", ".join("%s %.0f" % tuple(n) for n in t["new"]) or "nothing"), flush=True)
    return out, bad


def same(takes, rig):
    """How alike takes are after the pulse, in percent: each against every other, the worst and the middle one. Never moved to fit,
    except by the few samples that a card may start late. That is found once for each pair, in the first tenth of a second."""
    ys, late, out = [after(y, rig) for y in takes], [], {}
    like = lambda p, q: 100 * float(np.corrcoef(p, q)[0, 1])
    pairs = [(i, j) for i in range(len(ys)) for j in range(i)]
    cut = lambda y, s, e, d=0: y[int(s * RATE) + d:int(e * RATE) + d]
    for i, j in pairs:
        late.append(max(range(-4, 5), key=lambda d: like(cut(ys[i], 0.01, 0.1, d), cut(ys[j], 0.01, 0.1))))
    for s, e in WINDOWS:
        v = [like(cut(ys[i], s, e, d), cut(ys[j], s, e)) for (i, j), d in zip(pairs, late)]
        out["%g to %g s" % (s, e)] = [round(min(v), 2), round(float(np.median(v)), 2)]
    return out, max(abs(d) for d in late)


def starts(takes):
    """When the pulse takes hold, in ms after it was sent: from then on, all the takes are the same. None if they never are.
    Measured here because the way there and back is not the same length at 96 kHz as at 48."""
    ys, n = np.array(takes), RATE // 100
    blocks = lambda v: v[:, :v.shape[1] // n * n].reshape(len(v), -1, n)
    b = blocks(ys)
    differ = (b.var(axis=0).mean(axis=1) + 1e-12) / ((b ** 2).mean(axis=(0, 2)) + 1e-12)
    for k in range(int(PULSE_AT * 100), len(differ) - 5):
        if (differ[k:k + 5] < 0.05).all():
            return round(k * 10 - 1000 * PULSE_AT, 1)
    return None


EVERY = 0.1   # seconds between pulses, while a knob is moving


def arrival(y, hold):
    """A knob was moved about a second in, with a pulse every tenth of a second. Each pulse starts both oscillators again, so two stretches
    after two pulses differ only if the knob is somewhere else. How long until they stop changing, to a tenth of a second or so.
    None if nothing changed, or if it was still changing at the end."""
    seconds = len(y) / RATE
    at = [t + hold / 1000 + 0.005 for t in np.arange(PULSE_AT, seconds, EVERY)]
    v = np.array([y[int(round(t * RATE)):int(round(t * RATE)) + int(0.08 * RATE)] for t in at if t + 0.09 < seconds])
    away = lambda to: np.sqrt(((v - to) ** 2).mean(axis=1) / (to ** 2).mean())
    n = int(0.6 / EVERY)
    left, there = away(v[:n].mean(axis=0)), away(v[-2 * n:].mean(axis=0))
    went = np.flatnonzero(left > 0.01 + 2 * left[:n].max())
    came = np.flatnonzero(there > 0.01 + 2 * np.median(there[-n:]))
    if not len(went) or not len(came) or came[-1] >= len(v) - n:
        return None
    return round(float(came[-1] + 1 - went[0] + 1) * EVERY, 2)


def under(y, a, b):
    """What is left between the notes, in dB: hiss, and the loudest thing that isn't one of theirs."""
    s, step = spectrum(y)
    f = np.arange(len(s)) * step
    clear = (f > 300) & (f < 20000)
    for i in range(-40, 41):
        for j in range(-40, 41):
            at = abs(i * a + j * b)
            if abs(i) + abs(j) <= 40 and at < 20100:
                clear[max(0, int((at - 3) / step)):int((at + 3) / step) + 1] = False
    if not clear.any():
        return None
    k = int(np.argmax(np.where(clear, s, 0)))
    return {"hiss_db": round(c.db(np.median(s[clear])), 1), "loudest_db": round(c.db(s[k]), 1), "loudest_hz": round(float(f[k]), 1)}


def folder_for(tag):
    folder = c.HERE / "takes" / tag
    if folder.exists():
        folder.rename(folder.with_name(tag + datetime.now().strftime("-before-%Y%m%d-%H%M%S")))
    folder.mkdir(parents=True)
    return folder


def first(r, name):
    folder = folder_for(name + "-first")
    keep = lambda what, y: sf.write(folder / (what + ".flac"), y, RATE, subtype="PCM_24")
    found = {"module": r.m["name"], "when": datetime.now().isoformat(timespec="minutes"), "rate": RATE}
    out = c.HERE / "results" / (name + "-first.json")
    out.parent.mkdir(exist_ok=True)
    (a, b), y = home_notes(r)
    keep("home", y)
    found["home"] = {"a_hz": round(a, 4), "b_hz": round(b, 4), "top_db": round(c.db(np.abs(y).max()), 1), "between_the_notes": under(y, a, b)}
    found["checks"], bad = check(r, keep)

    print("Does the pulse make it start the same way? Ten times with it, then ten without", flush=True)
    for fire in (True, False):
        r.turn(r.m["both"])   # where both can be heard, or only one of them would be tried
        time.sleep(r.m.get("wait", 3))
        got = [r.record(3.5, fire) for _ in range(10)]
        for n, y in enumerate(got):
            keep("%s-pulse-%d" % ("with" if fire else "no", n + 1), y)
        if fire:
            hold = found["pulse_takes_hold_ms"] = starts(got)
            if hold is not None:
                r.rig["round_trip_ms"] = hold
        alike, late = same(got, r.rig)
        each = [notes(after(y, r.rig)) for y in got]
        wander = [round(float(max(cents(e[k], each[0][k]) for e in each) - min(cents(e[k], each[0][k]) for e in each)), 3) for k in (0, 1)] if all(len(e) == 2 for e in each) else None
        found["with_pulse" if fire else "no_pulse"] = {"alike_percent_worst_and_middle": alike, "samples_late": late, "a_and_b_wander_cents": wander}
        print("  %-8s %s" % ("with" if fire else "without", ",  ".join("%s: %.1f%%" % (k, v[1]) for k, v in alike.items())), flush=True)
    good = [v[0] for v in found["with_pulse"]["alike_percent_worst_and_middle"].values()]
    chance = max(v[0] for v in found["no_pulse"]["alike_percent_worst_and_middle"].values())
    found["repeats"] = bool(good[0] > 95 and chance < 80)
    print("  So %s" % ("yes, it repeats" if found["repeats"] else "NO, not well enough to compare waves"), flush=True)

    if found["repeats"]:
        print("How long does each knob take to arrive?", flush=True)
        found["arrives_s"] = {}
        for knob in r.m["patch"]:
            half = c.limits(r.m, knob)[1] / 2
            t = found["arrives_s"][knob] = {"to_volts": half}
            for way, start, end in (("up", {}, {knob: half}), ("down", {knob: half}, {})):
                r.turn(start)
                time.sleep(r.m.get("wait", 10))
                y = r.record(8, True, [(1.2, lambda: r.turn(end))], EVERY)
                keep("step-%s-%s" % (knob, way), y)
                t[way] = arrival(y, hold)
            say = lambda v: "couldn't tell" if v is None else "%.1f s" % v
            print("  %-10s up %s, down %s" % (knob, say(t["up"]), say(t["down"])), flush=True)
    else:
        print("How long each knob takes wasn't measured, as that needs the pulse to work", flush=True)
    out.write_text(json.dumps(found, indent=1) + "\n")
    print("\nIt's at %.0f dB at its loudest at home. Saved in %s" % (found["home"]["top_db"], out.relative_to(c.HERE)))
    if bad:
        c.stop("not as expected: %s. It's either those cables, or the module does something we didn't guess. Look before changing a check" % " and ".join(bad))


def plan(m, only):
    """Every setting to record. Half of the random ones are held back: nothing may be fitted to them, only scored on them."""
    for p in m["plan"]:
        if only and p["group"] not in only:
            continue
        base = {"group": p["group"], "seconds": p.get("seconds", 2.25)}
        spread = lambda knob, n: [round(v, 4) for v in np.linspace(*p.get("between", c.limits(m, knob)), n).tolist()]
        if "knobs" in p:
            one, two = p["knobs"]
            for u in spread(one, p["steps"]):
                for v in spread(two, p["steps"]):
                    yield {**base, "volts": {**p.get("with", {}), one: u, two: v}}
        elif "knob" in p:
            for v in spread(p["knob"], p["steps"]):
                yield {**base, "volts": {**p.get("with", {}), p["knob"]: v}}
        elif "random" in p:
            dice = np.random.default_rng(p["seed"])
            for n in range(p["random"]):
                yield {**base, "volts": {k: round(float(dice.uniform(*c.limits(m, k))), 4) for k in m["patch"]}, "held_back": n % 2 == 1}
        else:
            for _ in range(p.get("times", 1)):
                yield {**base, "volts": dict(p.get("with", {}))}


def run(r, name, only):
    if "wait" not in r.m:
        c.stop('the module\'s file has no "wait" yet, so nothing says how long its knobs take. Do own_sound.py first, first')
    _, bad = check(r)
    if bad:
        c.stop("check the cable for %s. Nothing has been measured" % " and ".join(bad))
    todo = list(plan(r.m, only))
    tag, done, began = "-".join([name, *only]), [], time.time()
    folder = folder_for(tag)
    print("All the cables work. Measuring, %d takes" % len(todo), flush=True)
    try:
        for n, p in enumerate(todo):
            y = r.at(p["volts"], p["seconds"])
            file, top = "%03d-%s.flac" % (n, p["group"]), float(np.abs(y).max())
            sf.write(folder / file, y, RATE, subtype="PCM_24")
            t = {"file": file, "group": p["group"], "volts": {**r.m["home"], **p["volts"]}, "top_db": round(c.db(top), 1), "level_db": round(c.db(np.sqrt(np.mean(after(y, r.rig) ** 2))), 1), "clipped": top > 0.98}
            if p.get("held_back"):
                t["held_back"] = True
            if t["volts"] == r.m["home"]:
                t["notes_hz"] = [round(f, 4) for f in notes(after(y, r.rig))]
            done.append(t)
            if n % 10 == 0 or t["clipped"]:
                left = (time.time() - began) / (n + 1) * (len(todo) - n - 1) / 60
                print("%3d%%  %-14s loudest %.0f dB%s  about %.0f min left" % (100 * (n + 1) / len(todo), p["group"], c.db(top), "  CLIPPED" if t["clipped"] else "", left), flush=True)
    finally:
        told = {"module": r.m["name"], "when": datetime.now().isoformat(timespec="minutes"), "rate": RATE, "pulse_at_s": PULSE_AT, "round_trip_ms": r.rig["round_trip_ms"], "patch": r.m["patch"], "hands": r.m["hands"], "outputs": r.rig["outputs"], "takes": done}
        text = json.dumps(told, separators=(",", ":")).replace('{"file"', '\n{"file"') + "\n"
        (folder / "run.json").write_text(text)
        (c.HERE / "results").mkdir(exist_ok=True)
        (c.HERE / "results" / (tag + ".json")).write_text(text)
    homes = [t["notes_hz"] for t in done if t.get("notes_hz")]
    moved = max((abs(cents(p, q)) for h in homes for p, q in zip(h, homes[0])), default=0)
    print("results/%s.json: %d takes, %d clipped. The pitch at home moved by up to %.2f cents over the run" % (tag, len(done), sum(t["clipped"] for t in done), moved))


def tune(r):
    want = [r.m["tuned"]["a"], r.m["tuned"]["b"]]
    print("Pitch A to %g Hz, then Pitch B to %g. Coarse first, then Fine. It only has to be near. Ctrl-C stops.\n" % tuple(want), flush=True)
    near = 0

    def hear(seconds=0.6):
        def at(v):
            r.turn(v)
            time.sleep(0.5)
            return r.record(seconds + 0.2, False)[RATE * 3 // 10:]
        return both_notes(r, at)

    def words(f, g):
        off = cents(f, g)
        return "%7.1f Hz, %s" % (f, "good" if abs(off) < NEAR else "turn %s, %s" % ("DOWN" if off > 0 else "UP", "%.1f octaves" % abs(off / 1200) if abs(off) > 900 else "%.1f semitones" % abs(off / 100)))
    while near < 3:
        f = hear()
        if len(f) == 2:
            print("  lower note (A) %-34s  higher note (B) %s" % (words(f[0], want[0]), words(f[1], want[1])), flush=True)
            near = near + 1 if all(abs(cents(p, q)) < NEAR for p, q in zip(f, want)) else 0
        else:
            near = 0
            print("  " + ("only one note, %.1f Hz. The other may be the same, or too low or high to hear" % f[0] if f else "nothing heard"), flush=True)
    was = hear(1.5)
    input("\nBoth good. Now to be sure which is which: turn Pitch A Fine a tiny bit, leave B alone, and press Enter ")
    now = hear(1.5)
    if len(was) < 2 or len(now) < 2:
        c.stop("lost one of the notes. Run tune again")
    moved = [abs(cents(p, q)) for p, q in zip(now, was)]
    if max(moved) < 2:
        c.stop("neither moved. Run tune again, and turn it a bit further at the end")
    if moved[1] > moved[0]:
        c.stop("they're the wrong way round: that moved the higher one. Run tune again, with Pitch A as the lower note")
    print("Right way round. A is %.1f Hz and B is %.1f. Leave the pitch knobs alone now" % tuple(now))


def main(args):
    if len(args) < 2 or args[0] not in ("patch", "tune", "first", "check", "run"):
        sys.exit(__doc__)
    port = None
    if "--port" in args:
        i = args.index("--port")
        port = args[i + 1]
        del args[i:i + 2]
    what, name, only = args[0], args[1], args[2:]
    m, rig = c.load(name)
    if not m.get("makes_sound"):
        c.stop("this one needs a sound played into it, so use capture.py")
    wrong = set(only) - {p["group"] for p in m["plan"]}
    if wrong:
        c.stop("no group called " + ", ".join(sorted(wrong)))
    if what == "patch":
        return c.show(m, rig)
    r = Own(m, rig, port)
    try:
        if what == "tune":
            tune(r)
        elif what == "first":
            first(r, name)
        elif what == "check":
            bad = check(r)[1]
            if bad:
                c.stop("check the cable for " + " and ".join(bad))
        else:
            run(r, name, only)
    except KeyboardInterrupt:
        print("\nStopped")
    finally:
        r.close()


if __name__ == "__main__":
    main(sys.argv[1:])
