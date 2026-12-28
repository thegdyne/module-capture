"""Real sounds through the module, to compare by ear with our copy. Recordings go in blind/ and are committed.

    blind.py make                 write blind/dry.flac: drums, a spoken sentence, plucked chords, silence
    blind.py play <tag> <setting...>   e.g. blind.py play lim A B C D. Another module: add --module big-room
    blind.py note <tag> <size>    the note at Regen 2.2 V with Size at <size> volts
"""
import json, subprocess, sys, tempfile, time
from datetime import datetime
from pathlib import Path

import numpy as np
import soundfile as sf

import capture as c

FOLDER = c.HERE / "blind"
SENTENCE = "The rain stopped just after four, so we walked down to the harbour."


def make():
    R = c.RATE
    rng = np.random.default_rng(1)
    t = lambda s: np.arange(int(s * R)) / R

    def put(x, at, s):
        i = int(at * R)
        x[i:i + len(s)] += s[:len(x) - i]

    def level(x):
        return x / np.abs(x).max()

    drums = np.zeros(5 * R)
    k = t(0.25)
    kick = np.sin(2 * np.pi * (45 * k + 90 * 0.03 * (1 - np.exp(-k / 0.03)))) * np.exp(-k / 0.09)
    s = t(0.18)
    snare = (0.7 * rng.standard_normal(len(s)) + 0.5 * np.sin(2 * np.pi * 190 * s)) * np.exp(-s / 0.05) * 0.6
    h = t(0.05)
    for beat in range(8):   # two bars at 120, ending before 4.5 s
        at = 0.1 + beat * 0.5
        put(drums, at, kick if beat % 2 == 0 else snare)
        for half in (0, 0.25):
            put(drums, at + half, np.diff(rng.standard_normal(len(h) + 1)) * np.exp(-h / 0.012) * 0.15)

    with tempfile.TemporaryDirectory() as d:
        path = str(Path(d) / "say.wav")
        subprocess.run(["say", "-o", path, "--data-format=LEI16@48000", SENTENCE], check=True)
        voice, rate = sf.read(path)
    if rate != R or len(voice) > 4.9 * R:
        c.stop("the sentence is %.1f s at %d Hz" % (len(voice) / rate, rate))
    speech = np.zeros(5 * R)
    put(speech, 0.05, voice)

    def pluck(hz, seconds):   # Karplus-Strong
        n = int(round(R / hz))
        y = np.zeros(int(seconds * R))
        y[:n] = rng.uniform(-1, 1, n)
        for i in range(n + 1, len(y)):
            y[i] = 0.996 * 0.5 * (y[i - n] + y[i - n - 1])
        return y * np.minimum(1, (len(y) - np.arange(len(y))) / (0.05 * R))

    chords = np.zeros(5 * R)
    for at, notes in ((0.1, (220.0, 261.6, 329.6)), (1.3, (174.6, 220.0, 261.6)), (2.5, (196.0, 246.9, 293.7)), (3.7, (164.8, 207.7, 246.9))):
        for i, hz in enumerate(notes):
            put(chords, at + 0.02 * i, pluck(hz, 1.1))

    x = np.concatenate([level(drums), level(speech), level(chords), np.zeros(5 * R)]) * 10 ** (-6 / 20)
    FOLDER.mkdir(exist_ok=True)
    sf.write(FOLDER / "dry.flac", x, R, subtype="PCM_24")
    print("blind/dry.flac: %.1f s, peak %.1f dB, speech %.1f s" % (len(x) / R, c.db(np.abs(x).max()), len(voice) / R))


def record(r, start, x, last="regen", wait=12):
    """Set the knobs, anything slow first and the feedback last, then play x and record it."""
    quiet = r.settle()
    r.turn({**start, last: r.m["quiet"][last]})
    time.sleep(wait)
    r.turn(start)
    time.sleep(1)
    return r.play(x), quiet


def play(tag, wanted, module):
    """The settings are "blind" in the module's file. The Desmodus's recordings are in blind/, any other's in a folder of its own."""
    m, rig = c.load(module)
    b = m.get("blind") or c.stop("modules/%s.json has no blind settings yet" % module)
    folder = FOLDER if module == "desmodus-versio" else FOLDER / module
    dry, rate = sf.read(FOLDER / "dry.flac", dtype="float32")
    x = np.concatenate([dry, np.zeros(rate, np.float32)])   # a second more, for the time round the loop
    folder.mkdir(exist_ok=True)
    log = folder / "takes.json"
    note = "each recording starts when dry.flac starts playing; the round trip of %.1f ms is not taken off. The sides are the module's %s" % (rig["round_trip_ms"], " and ".join(m["audio"]["from"]))
    done = json.loads(log.read_text()) if log.exists() else {"note": note, "takes": {}}
    r = c.Rig(m, rig)
    try:
        for name in wanted:
            want, level = b["takes"][name]["volts"], b["takes"][name].get("level")
            loud = 1 if level is None else 10 ** (min(0, level) / 20) / np.abs(x).max()
            y, quiet = record(r, want, x * np.float32(loud), b["last"], b["wait"])
            file, top = "%s-%s.flac" % (name, tag), float(np.abs(y).max())
            if (folder / file).exists():
                (folder / file).rename(folder / (file[:-5] + datetime.now().strftime("-before-%H%M%S.flac")))
            sf.write(folder / file, y, c.RATE, subtype="PCM_24")
            done["takes"][file] = {"volts": want, "switch": tag, "top_db": round(c.db(top), 1), "clipped": top > 0.98, "started_quiet": quiet, **({} if level is None else {"level": level})}
            log.write_text(json.dumps(done, indent=1) + "\n")
            print(file, "loudest %.1f dB" % c.db(top), "CLIPPED" if top > 0.98 else "", "" if quiet else "wasn't quiet first", flush=True)
    finally:
        r.close()


def note(tag, size):
    m, rig = c.load("desmodus-versio")
    name = "desmodus-versio-%s-note-size%s" % (tag, size)
    folder = c.HERE / "takes" / name
    folder.mkdir(parents=True)
    want = {**m["home"], "size": float(size), "regen": 2.2}
    r = c.Rig(m, rig)
    try:
        y, quiet = record(r, want, c.sound("note", 10))
    finally:
        r.close()
    sf.write(folder / "000-note.flac", y, c.RATE, subtype="PCM_24")
    top = float(np.abs(y).max())
    (folder / "run.json").write_text(json.dumps({"module": m["name"], "when": datetime.now().isoformat(timespec="minutes"), "rate": c.RATE, "patch": m["patch"], "switch": tag, "outputs": rig["outputs"],
        "takes": [{"file": "000-note.flac", "group": "note", "sound": "note", "volts": want, "top_db": round(c.db(top), 1), "clipped": top > 0.98, "started_quiet": quiet}]}, indent=1))
    c.numbers(name, rig)


if __name__ == "__main__":
    module = "desmodus-versio"
    if "--module" in sys.argv:
        i = sys.argv.index("--module")
        module = sys.argv[i + 1]
        del sys.argv[i:i + 2]
    what = sys.argv[1]
    if what == "make":
        make()
    elif what == "play":
        play(sys.argv[2], sys.argv[3:], module)
    elif what == "note":
        note(sys.argv[2], sys.argv[3])
    else:
        sys.exit(__doc__)
