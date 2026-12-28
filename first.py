"""Before the real run, for a module that hums, breaks up or howls: how much, how soon and where.   first.py <module>

Nothing is changed by it. The numbers go in results/<module>-first.json, and what to put in the module's file is printed.
Speakers off. It turns the feedback up until it howls, then straight back down.
"""
import json, sys, time
from datetime import datetime

import numpy as np
import soundfile as sf

import capture as c

LEVELS = (-36, -30, -24, -18, -12, -6, -3, -0.5)
rms = lambda v: c.db(np.sqrt(np.mean(v ** 2)))


def hum(r, keep):
    """The level is read over as long as settle() in capture.py reads it, so the two can be compared."""
    r.turn(r.m["quiet"])
    time.sleep(15)
    y = r.play(c.sound("none", 30))
    keep("hum", y)
    if not y.any():
        c.stop("%s sends nothing at all. Is this program allowed the microphone?" % r.rig["interface"][0])
    n = int(0.6 * c.RATE) - c.RATE // 3
    levels = [rms(y[k:k + n]) for k in range(c.RATE, len(y) - n, n)]   # the first second can hold a sound card's own click
    usual, most = float(np.median(levels)), float(np.percentile(levels, 95))
    falling = float(np.median(levels[:15]) - np.median(levels[-15:]))
    found = {"usual_db": round(usual, 1), "nineteen_in_twenty_under_db": round(most, 1), "loudest_db": round(max(levels), 1), "peaks": c.peaks(y[c.RATE:c.RATE + (1 << 17), 0]),
             "quiet_db": max(c.QUIET_DB, int(np.ceil(most)) + 3)}
    print("Hum: usually %.0f dB, at its loudest %.0f. Strongest at %s" % (usual, max(levels), ", ".join("%g Hz" % p[0] for p in found["peaks"][:4]) or "nothing in particular"), flush=True)
    if falling > 3:
        c.stop("it was still dying away while the hum was measured. Is the feedback down? Nothing saved")
    return found


def harmonics(y, hz):
    """The pitch that was played, and twice and three times it, in the last second of the held note."""
    p = c.peaks(y[int((c.LEAD + 1.2) * c.RATE):int((c.LEAD + 2) * c.RATE), 0], 40)
    return [max([v for f, v in p if abs(f - k * hz) < 4], default=None) for k in (1, 2, 3)]


def drive(r, keep):
    """The same held note, louder and louder. Until something bends, 6 dB more in is 6 dB more out."""
    out, top_level = [], 0
    for hz in (200, 1000):
        print("A held note at %d Hz, louder and louder" % hz)
        for level in LEVELS:
            y, quiet = r.take("held", 5, {}, level=level, hz=hz)
            keep("held-%d-%g" % (hz, -level), y)
            top, (one, two, three) = float(np.abs(y).max()), harmonics(y, hz)
            out.append({"hz": hz, "level": level, "top_db": round(c.db(top), 1), "clipped": top > 0.98, "started_quiet": quiet, "gain_db": None if one is None else round(one - level, 1), "second_db": two, "third_db": three})
            under = lambda v: "none seen" if v is None or one is None else "%.0f dB under" % (one - v)
            print("  %5g dB in: %s, second harmonic %s, third %s%s" % (level, "not heard" if one is None else "%.1f dB back" % one, under(two), under(three), "  CLIPPED" if top > 0.98 else ""), flush=True)
            if top > 0.98:   # the interface is flattening it, not the module
                break
    if all(t["gain_db"] is None for t in out):
        c.stop("no sound is coming back. Check the cable to %s, and the one from %s" % (r.m["audio"]["to"], r.m["audio"]["from"][0]))
    for hz in (200, 1000):
        g = [t for t in out if t["hz"] == hz and t["gain_db"] is not None and not t["clipped"]]
        if len(g) > 2:
            lost = max(t["gain_db"] for t in g[:3]) - g[-1]["gain_db"]
            print("At %d Hz, the loudest came back %.1f dB quieter than it should. %s" % (hz, lost, "So it is being pushed" if lost > 1 else "So it isn't bending yet"))
    return out


def howl(r, keep, knob):
    """Up in quarter volts to the first howl, then again from the last good one in twentieths."""
    low, high = r.m["volts"]
    tried, print_to = [], "  %s %.2f V: %s"
    print("Turning %s up until it howls" % knob)

    def howls(v):
        y, quiet = r.take("click", 8, {knob: v})
        keep("howl-%.2f" % v, y)
        at = lambda s: rms(y[int(s * c.RATE):int((s + 1) * c.RATE)])
        bad = c.howling(y, r.quiet_db)
        tried.append({"volts": v, "at_1_s_db": round(at(1), 1), "at_3_s_db": round(at(3), 1), "at_7_s_db": round(at(7), 1), "howls": bad, "started_quiet": quiet})
        print(print_to % (knob, v, "%.0f dB after 1 s, %.0f after 3, %.0f after 7%s" % (at(1), at(3), at(7), "  HOWLING" if bad else "")), flush=True)
        r.turn(r.m["quiet"])
        return bad

    good = None
    for v in np.arange(low, high + 0.001, 0.25):
        if howls(round(float(v), 2)):
            break
        good = round(float(v), 2)
    else:
        print("It never howled, up to %g V" % high)
        return {"tried": tried, "last_good_volts": good, "howls_at_volts": None}
    if good is None:
        c.stop("it howls with %s at %g V. Is its own knob fully left?" % (knob, low))
    bad = good + 0.25
    for v in np.arange(good + 0.05, bad - 0.001, 0.05):
        if howls(round(float(v), 2)):
            bad = v
            break
        good = round(float(v), 2)
    return {"tried": tried, "last_good_volts": good, "howls_at_volts": round(float(bad), 2)}


def main(name, port):
    m, rig = c.load(name)
    folder = c.HERE / "takes" / (name + "-first")
    if folder.exists():
        folder.rename(folder.with_name(folder.name + datetime.now().strftime("-before-%Y%m%d-%H%M%S")))
    folder.mkdir(parents=True)
    keep = lambda what, y: sf.write(folder / (what + ".flac"), y, c.RATE, subtype="PCM_24")
    found = {"module": m["name"], "when": datetime.now().isoformat(timespec="minutes"), "loudest_volts": rig.get("loudest_volts", {}).get(str(m["audio"]["out"]))}
    out = c.HERE / "results" / (name + "-first.json")
    out.parent.mkdir(exist_ok=True)
    r = c.Rig(m, rig, port)
    try:
        found["hum"] = hum(r, keep)
        r.quiet_db = found["hum"]["quiet_db"]
        found["drive"] = drive(r, keep)
        if "howls" in m:
            found["howl"] = howl(r, keep, m["howls"])
    finally:
        r.close()
    out.write_text(json.dumps(found, indent=1) + "\n")
    print('\nFor modules/%s.json:  "quiet_db": %d' % (name, found["hum"]["quiet_db"]))
    if "howl" in found:
        print("%s is safe up to %g V%s" % (m["howls"], found["howl"]["last_good_volts"], "" if found["howl"]["howls_at_volts"] is None else ", and howls at %g" % found["howl"]["howls_at_volts"]))
    print("Saved in %s" % out.relative_to(c.HERE))


if __name__ == "__main__":
    args, port = sys.argv[1:], None
    if "--port" in args:
        i = args.index("--port")
        port = args[i + 1]
        del args[i:i + 2]
    if len(args) != 1:
        sys.exit(__doc__)
    main(args[0], port)
