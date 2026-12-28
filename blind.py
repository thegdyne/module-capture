"""Real sounds through the module, to compare by ear with our copy. Recordings go in blind/ and are committed.

    blind.py make                 write blind/dry.flac: drums, a spoken sentence, plucked chords, silence
    blind.py play <tag> <setting...>   e.g. blind.py play lim A B C D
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
SETTINGS = {"A": (2.5, 0, 1.5), "B": (1.25, 5, 1.9), "C": (3.4, 1.5, 2.2), "D": (2.5, 0, 4.0)}   # Size, Dense, Regen in volts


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


def record(r, start, x):
    """Set the knobs, anything slow first and Regen last, then play x and record it."""
    quiet = r.settle()
    r.turn({**start, "regen": 0})
    time.sleep(12)
    r.turn(start)
    time.sleep(1)
    return r.play(x), quiet


def play(tag, wanted):
    m, rig = c.load("desmodus-versio")
    dry, rate = sf.read(FOLDER / "dry.flac", dtype="float32")
    x = np.concatenate([dry, np.zeros(rate, np.float32)])   # a second more, for the time round the loop
    log = FOLDER / "takes.json"
    done = json.loads(log.read_text()) if log.exists() else {"note": "each recording starts when dry.flac starts playing; the round trip of %.1f ms is not taken off. Left and right are the module's Out L and Out R, through the Xport" % rig["round_trip_ms"], "takes": {}}
    r = c.Rig(m, rig)
    try:
        for name in wanted:
            size, dense, regen = SETTINGS[name]
            want = {"size": size, "dense": dense, "regen": regen, "tone": 2.5}
            y, quiet = record(r, want, x)
            file, top = "%s-%s.flac" % (name, tag), float(np.abs(y).max())
            if (FOLDER / file).exists():
                (FOLDER / file).rename(FOLDER / (file[:-5] + datetime.now().strftime("-before-%H%M%S.flac")))
            sf.write(FOLDER / file, y, c.RATE, subtype="PCM_24")
            done["takes"][file] = {"volts": want, "switch": tag, "top_db": round(c.db(top), 1), "clipped": top > 0.98, "started_quiet": quiet}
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
    what = sys.argv[1]
    if what == "make":
        make()
    elif what == "play":
        play(sys.argv[2], sys.argv[3:])
    elif what == "note":
        note(sys.argv[2], sys.argv[3])
    else:
        sys.exit(__doc__)
