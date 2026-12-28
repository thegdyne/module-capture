import os, sys, time, tty
f = os.open(sys.argv[1], os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
tty.setraw(f)
def say(text, wait=0.5):
    os.write(f, (text + "\n").encode())
    time.sleep(wait)
    try:
        return os.read(f, 4096).decode(errors="replace").strip()
    except BlockingIOError:
        return ""
time.sleep(1)
print("Version:", say("^^v") or "no answer")
say("^^k", 1)
say("output[1].slew = 0")
for v in (0, 1, 2.5, 5, 0):
    say("output[1].volts = %g" % v)
    print("CV Out 1 should read", v, "V", flush=True)
    time.sleep(float(sys.argv[2]) if len(sys.argv) > 2 else 8)
os.close(f)
print("Done")
