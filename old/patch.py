s = open("run.py").read()
a = s.index('    first, ok = measure("click", 5, {})')
b = s.index('    os.makedirs(WORK, exist_ok=True)')
new = '''    plain, ok = measure("click", 5, {"regen": 0})
    if not plain.any():
        sys.exit("STOP: no sound from the M6 at all. Check Terminal is allowed the microphone")
    if not ok:
        sys.exit("STOP: the reverb won't go quiet. Is CV Out 2 going to Regen, and the Regen knob fully left?")
    start = lambda y: int(np.argmax(np.abs(y).max(axis=1) > 0.3 * np.abs(y[RATE // 3:]).max())) * 1000 / RATE
    late = lambda y: db(np.sqrt(np.mean(y[2 * RATE:4 * RATE] ** 2)))
    def bright(y):
        p = np.abs(np.fft.rfft(y[:, 1])) ** 2
        return 10 * np.log10((p[len(y) * 3000 // RATE:len(y) * 8000 // RATE].sum() + 1e-12) / (p[len(y) * 100 // RATE:len(y) * 1000 // RATE].sum() + 1e-12))
    def alike(p, q):
        return float(np.corrcoef(p[RATE // 2:2 * RATE].ravel(), q[RATE // 2:2 * RATE].ravel())[0, 1])
    test = lambda **w: measure("click", 5, {"regen": 0, **w})[0]
    same = alike(plain, test())
    moved = start(plain) - start(test(size=1))
    fades = late(test(regen=2.2)) - late(plain)
    dense = alike(test(regen=1.5), test(regen=1.5, dense=5))
    dull = bright(measure("sweep", 6, {"regen": 0})[0]) - bright(measure("sweep", 6, {"regen": 0, "tone": 0})[0])
    bad = []
    for name, good, words in (
            ("Size", moved > 30, "first echo moved %.0f ms" % moved),
            ("Regen", fades > 15, "tail got %.0f dB louder" % fades),
            ("Dense", dense < same - 0.05, "%.0f%% the same as before, %.0f%% when nothing changed" % (100 * dense, 100 * same)),
            ("Tone", dull > 6, "%.0f dB duller" % dull)):
        print("  %-6s %s  (%s)" % (name, "works" if good else "NOT WORKING", words), flush=True)
        if not good:
            bad.append(name)
    if bad:
        sys.exit("STOP: check the cable for " + " and ".join(bad) + ". Nothing has been measured")
'''
open("run.py", "w").write(s[:a] + new + s[b:])
