"""One recording of a tank being knocked by hand, all at one strength.   knock.py <module> <name>   e.g. knock.py big-room soft

It goes in recordings/<module>-knocks/, and doing it again keeps the last one. It doesn't wait for silence, as a knock is far louder than the hum.
"""
import sys, time

import soundfile as sf

import capture as c

if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    module, name = sys.argv[1:]
    m, rig = c.load(module)
    folder = c.HERE / "recordings" / (module + "-knocks")
    folder.mkdir(parents=True, exist_ok=True)
    r = c.Rig(m, rig)
    try:
        r.turn(m["quiet"])
        print("Get ready", flush=True)
        time.sleep(5)
        print("Recording for 40 seconds. Tap %s, about 5 times, all the same. Count to 7 between them" % name.upper(), flush=True)
        y = r.play(c.sound("none", 40))
    finally:
        r.close()
    if not y.any():
        c.stop("nothing at all was recorded. Is this program allowed the microphone?")
    file = folder / ("%s-%s.flac" % (name, time.strftime("%H%M%S")))
    sf.write(file, y, c.RATE, subtype="PCM_24")
    print("Done. Loudest %.0f dB. Saved as %s" % (c.db(abs(y).max()), file.relative_to(c.HERE)))
