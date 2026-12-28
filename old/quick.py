import glob, os, sys, time, tty, wave
import numpy as np
import sounddevice as sd
RATE, SECONDS, OUT, IN = 48000, 6, 3, [5, 6]
SIZES = [0, 2.5, 5]
FILE = os.path.expanduser("~/Downloads/desmodus-test.wav")
db = lambda x: 20 * np.log10(max(float(x), 1e-9))

def say(f, text, wait=0.4):
    os.write(f, (text + "\n").encode())
    time.sleep(wait)
    try:
        return os.read(f, 4096).decode(errors="replace").strip()
    except BlockingIOError:
        return ""

def workshop():
    for port in sys.argv[1:] or glob.glob("/dev/cu.usbmodem*"):
        if "M6" in port:
            continue
        f = os.open(port, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
        tty.setraw(f)
        time.sleep(1)
        if "blackbird" in say(f, "^^v"):
            return f
        os.close(f)
    sys.exit("STOP: can't find the Workshop Computer. Is the rack on and the USB in?")

def m6():
    for i, d in enumerate(sd.query_devices()):
        if d["name"].strip() in ("M6", "MOTU M6") and d["max_input_channels"] >= 6 and d["max_output_channels"] >= 4:
            return i
    print(sd.query_devices())
    sys.exit("STOP: can't find the M6. Send me the list above")

def size(f, volts):
    volts = min(5, max(0, volts))
    say(f, "output[1].volts = %.4f" % ((volts - 0.0297) / 0.9815))

def take(device, loud):
    x = np.zeros((RATE * SECONDS, 1), np.float32)
    n = RATE // 1000
    at = RATE // 4
    x[at:at + n, 0] = loud * np.sin(np.pi * np.arange(n) / n)
    y = sd.playrec(x, RATE, device=(device, device), input_mapping=IN, output_mapping=[OUT], dtype="float32")
    sd.wait()
    return np.array(y)

def echoes(y):
    a = np.abs(y).max(axis=1)
    w = RATE // 1000
    e = np.convolve(a, np.ones(w) / w, "same")
    floor = max(e.max() * 10 ** (-30 / 20), 4 * np.median(e[:RATE // 5]))
    found, gap, i = [], RATE // 200, 0
    while i < len(e):
        if e[i] > floor:
            top = i + int(np.argmax(e[i:i + gap]))
            if e[top] == e[max(0, top - gap):top + gap].max():
                found.append(top)
            i = top + gap
        else:
            i += 1
    return [((t - found[0]) * 1000 / RATE, db(e[t] / e.max())) for t in found]

device = m6()
f = workshop()
takes = []
try:
    say(f, "^^k", 1)
    say(f, "output[1].slew = 0")
    size(f, 0)
    time.sleep(3)
    print("Silence: listening for hum", flush=True)
    quiet = take(device, 0)
    takes.append(quiet)
    if not quiet.any():
        sys.exit("STOP: the Mac is sending pure nothing. Allow Terminal in System Settings, Privacy and Security, Microphone, then quit Terminal and run it again")
    noise = np.sqrt(np.mean(quiet ** 2, axis=0))
    print("  left %.0f dB, right %.0f dB" % (db(noise[0]), db(noise[1])))
    for v in SIZES:
        size(f, v)
        time.sleep(2)
        print("Size at %g V" % v, flush=True)
        y = take(device, 0.8)
        takes.append(y)
        top = np.abs(y).max(axis=0)
        print("  loudest: left %.0f dB, right %.0f dB%s" % (db(top[0]), db(top[1]), "  TOO LOUD, it clipped" if top.max() > 0.98 else ""))
        if top.max() < 10 * noise.max():
            print("  no clear echo heard")
        else:
            got = echoes(y)
            print("  %d echoes, ms after the first: %s" % (len(got), "  ".join("%.1f (%.0f dB)" % g for g in got[:10])))
finally:
    size(f, 0)
    os.close(f)
    if takes:
        z = (np.clip(np.concatenate(takes), -1, 1) * (2 ** 31 - 256)).astype("<i4")
        with wave.open(FILE, "wb") as w:
            w.setnchannels(2)
            w.setsampwidth(3)
            w.setframerate(RATE)
            w.writeframes(z.view(np.uint8).reshape(-1, 4)[:, 1:].tobytes())
        print("Saved", FILE)
