"""Tells the tool about your rig. Do these once, before the first capture. Each one writes what it finds into rig.json.

    rig.py sound                  what audio interfaces there are
    rig.py sound "<name>"         use this one
    rig.py meter <output>         correct a voltage output, with your multimeter: cv1, cv2, audio1 or audio2
    rig.py delay <out> <in>       how long sound takes to get out and back, with one cable from that output to that input
    rig.py loud <out>             how many volts that output of the interface can give, with your multimeter on AC volts
"""
import json, sys, time
from datetime import date

import numpy as np

import capture as c

FILE = c.HERE / "rig.json"
ASK = (0, 1, 2.5, 5)


def save(rig):
    lines = ['  "interface": %s' % json.dumps(rig["interface"]), '  "round_trip_ms": %s' % json.dumps(rig["round_trip_ms"]),
             '  "outputs": {\n%s\n  }' % ",\n".join("    %s: %s" % (json.dumps(k), json.dumps(v)) for k, v in rig["outputs"].items())]
    lines += ["  %s: %s" % (json.dumps(k), json.dumps(v)) for k, v in rig.items() if k not in ("interface", "round_trip_ms", "outputs")]
    FILE.write_text("{\n" + ",\n".join(lines) + "\n}\n")


def sound(rig, name=None):
    import sounddevice
    found = [d for d in sounddevice.query_devices() if d["max_input_channels"] and d["max_output_channels"]]
    if name is None:
        for d in found:
            print("  %-32s %2d in, %2d out%s" % (d["name"].strip(), d["max_input_channels"], d["max_output_channels"], "   <- in use" if d["name"].strip() in rig["interface"] else ""))
        return print('\nTo use one:  python rig.py sound "its name"')
    if name not in [d["name"].strip() for d in found]:
        c.stop("there's nothing called %s that has both inputs and outputs. What there is: python rig.py sound" % name)
    rig["interface"] = [name]
    save(rig)
    print("Using %s. Next: python rig.py delay" % name)


def meter(rig, output, port):
    if output not in rig["outputs"]:
        c.stop("the outputs are " + ", ".join(rig["outputs"]))
    o = rig["outputs"][output]
    print("Unplug everything from %s. Put the meter on it, set to DC volts." % o["socket"])
    b, read = c.Blackbird(rig, port), []
    try:
        for v in ASK:
            b.say("output[%d].volts = %g" % (o["number"], v))
            time.sleep(1)
            while True:
                try:
                    said = float(input("Asked for %g V. The meter says: " % v).strip().rstrip("Vv").replace(",", "."))
                except ValueError:
                    print("  Just the number, such as 2.484")
                    continue
                if abs(said - v) < 0.5:
                    break
                print("  That's more than half a volt out. Is it the right socket, and is the meter on volts? Read it again")
            read.append(said)
    finally:
        b.say("output[%d].volts = 0" % o["number"])
        b.close()
    gain, zero = np.polyfit(ASK, read, 1)
    miss = max(abs(zero + gain * v - r) for v, r in zip(ASK, read))
    if miss > 0.02:
        c.stop("those four don't sit on a straight line (%.0f mV off it). One was probably misread. Nothing saved: try again" % (1000 * miss))
    o.update(zero=round(float(zero), 4), gain=round(float(gain), 4), checked="%s, with a meter: %s at 0, 1, 2.5, 5 V" % (date.today().isoformat(), " ".join("%g" % r for r in read)))
    save(rig)
    print("Saved. It was up to %.0f mV out. Now it should be within %.0f." % (1000 * max(abs(r - v) for v, r in zip(ASK, read)), max(1, 1000 * miss)))


def delay(rig, out, into):
    import sounddevice as sd
    device = c.interface(sd, rig, into, out)
    print("One cable, from output %d straight to input %d, with no module. Speakers off." % (out, into))
    times = []
    for _ in range(5):
        y = sd.playrec(c.sound("click", 1.5).reshape(-1, 1), c.RATE, device=(device, device), input_mapping=[into], output_mapping=[out], dtype="float32")
        sd.wait()
        y = np.array(y)
        top = float(np.abs(y).max())
        if not y.any():
            c.stop("nothing at all came back. Is this program allowed the microphone?")
        if top < 0.01:
            c.stop("the click didn't come back (loudest %.0f dB). Is the cable in output %d and input %d?" % (c.db(top), out, into))
        # The first moment it is over a third of its loudest: capture.py finds an echo the same way
        times.append(int(np.argmax(np.abs(y[:, 0]) > 0.3 * top)) * 1000 / c.RATE - 1000 * c.LEAD)
    print("  " + "  ".join("%.2f" % t for t in times) + " ms")
    if max(times) - min(times) > 0.5:
        c.stop("it isn't the same each time, so echoes can't be timed from the start of a take. Close other programs that use sound and try again. Nothing saved")
    was, rig["round_trip_ms"] = rig["round_trip_ms"], round(float(np.median(times)), 2)
    save(rig)
    print("Saved: %.2f ms. It was %.2f." % (rig["round_trip_ms"], was))


def loud(rig, out):
    import sounddevice as sd
    device = c.interface(sd, rig, 0, out)
    print("Speakers off. One patch cable in output %d and nothing on its other end but the meter, on AC volts: one probe on the tip, one on the sleeve." % out)
    x = 0.5 * np.sin(2 * np.pi * 100 * np.arange(120 * c.RATE) / c.RATE)
    x[:4800] *= np.linspace(0, 1, 4800)
    sd.play(x.astype(np.float32).reshape(-1, 1), c.RATE, device=device, mapping=[out])
    try:
        while True:
            try:
                said = float(input("A 100 Hz tone is playing, for 2 minutes. The meter says: ").strip().rstrip("Vv").replace(",", "."))
            except ValueError:
                print("  Just the number, such as 2.48")
                continue
            if 0.05 < said < 15:
                break
            print("  That can't be right. Is the meter on AC volts, and the cable in output %d? Read it again" % out)
    finally:
        sd.stop()
    rig.setdefault("loudest_volts", {})[str(out)] = round(said * 2 ** 0.5 / 0.5, 2)
    save(rig)
    print("Saved. Output %d reaches %.1f V either way at its loudest." % (out, rig["loudest_volts"][str(out)]))


if __name__ == "__main__":
    args, port = sys.argv[1:], None
    if "--port" in args:
        i = args.index("--port")
        port = args[i + 1]
        del args[i:i + 2]
    rig = json.loads(FILE.read_text())
    if args[:1] == ["sound"] and len(args) <= 2:
        sound(rig, *args[1:])
    elif args[:1] == ["meter"] and len(args) == 2:
        meter(rig, args[1], port)
    elif args[:1] == ["delay"] and len(args) == 3 and all(a.isdigit() for a in args[1:]):
        delay(rig, int(args[1]), int(args[2]))
    elif args[:1] == ["loud"] and len(args) == 2 and args[1].isdigit():
        loud(rig, int(args[1]))
    else:
        sys.exit(__doc__)
