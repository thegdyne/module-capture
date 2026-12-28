"""Looks for a set of delays, and a way of feeding them into each other, that gives the echoes we measured.

    python model/find_wiring.py [delays] [first seed] [tries]     such as 16 1 20. About half a minute a try
    python model/find_wiring.py check                             how well the one Wash uses does
    needs: pip install torch

Each try starts from random numbers and is nudged, thousands of times, towards the measured echoes. Most tries end nowhere, so it
takes many. It is that touchy: the same start with a number changed in its last decimal place ends somewhere else, so you won't get
our answer again by running ours again. The best so far is saved in model/found-<delays>-<seed>.json. model/wiring.json is the one Wash uses.

What it may change: how much each delay feeds each other one, how the two inputs and outputs connect, and the length of each delay.
What it may not: the feeding neither adds nor loses level (an orthogonal matrix), and both sides are equally strong.
"""
import json, math, sys
from pathlib import Path

import torch

HERE = Path(__file__).resolve().parent
torch.set_num_threads(1)
torch.set_default_dtype(torch.float64)
measured = json.loads((HERE / "paths.json").read_text())
SIDES = {"left": 0, "right": 1}
PATHS = {int(n): [(SIDES[k.split()[0]], SIDES[k.split()[2]], v) for k, v in r.items()] for n, r in measured["rounds"].items()}
BEATS = torch.tensor(json.loads((HERE / "beats.json").read_text()))
ALONE = {int(k): torch.tensor(v) for k, v in measured["right_alone_dense_0"].items() if k != "about"}
WEIGHT = {1: 4, 2: 5, 3: 3, 4: 1}          # how much each round matters. Nothing at all may come out after one delay
PATH_COUNT = {1: 1, 2: 3, 3: 6, 4: 34}
FADE = 0.875                               # what one trip leaves in the recording the beats are from
COMPLEX = torch.complex128


def wanted(w):
    out = {1: torch.zeros(len(w), 2, 2, dtype=COMPLEX)}
    for n, paths in PATHS.items():
        f = torch.zeros(len(w), 2, 2, dtype=COMPLEX)
        for i, o, arrivals in paths:
            for ms, way in arrivals:
                f[:, o, i] += way * .5 ** (n - 2) * torch.exp(-1j * w * (ms - n * 60.))
        out[n] = f
    return out


def given(mix, into, out_of, ms, w):
    late = torch.exp(-1j * w[:, None] * (ms - 60.)[None])[:, :, None]
    x, rounds = late * into.to(COMPLEX)[None], {}
    for n in (1, 2, 3, 4):
        rounds[n] = out_of.to(COMPLEX) @ x
        x = late * (mix.to(COMPLEX) @ x)
    return rounds


def misses(mix, into, out_of, ms, w):
    """One number for each round, then one for the beats with Dense down and for delays too short or too long."""
    have, want = given(mix, into, out_of, ms, w), wanted(w)
    parts = [((have[n] - want[n]).abs() ** 2).mean() * 4. ** max(0, n - 2) * 4 / PATH_COUNT[n] * WEIGHT[n] for n in have]
    v, beats = into, 0.
    for n in range(1, 20):
        if n >= 5:
            y = out_of @ v
            beats = beats + ((y[:, 0] + y[:, 1] - BEATS[n] / FADE ** (n - 2)) ** 2).sum()
            if n in ALONE:
                beats = beats + .5 * ((y[:, 1] - ALONE[n]) ** 2).sum()
        v = mix @ v
    return parts + [beats * .06 + (torch.relu(14 - ms) ** 2 + torch.relu(ms - 108) ** 2).sum() * .02]


def search(delays, seed, steps=6000):
    torch.manual_seed(seed)
    turn = (torch.randn(delays, delays) * .7).requires_grad_()
    a = (torch.randn(delays, 2) * .4).requires_grad_()
    b = (torch.randn(2, delays) * .4).requires_grad_()
    ms = (20 + 90 * torch.rand(delays)).requires_grad_()
    by = torch.optim.Adam([{"params": [turn, a, b], "lr": .02}, {"params": [ms], "lr": .5}])
    parts = lambda: (torch.matrix_exp(turn - turn.T), torch.linalg.qr(a)[0], torch.linalg.qr(b.T)[0].T * 2., ms)
    for k in range(steps):
        # Low sounds first, as they show roughly where an echo is. Then higher and higher, which show exactly.
        top = 2 + 598 * max(0, (k / steps - .1) / .75) ** 3 if k < .85 * steps else 600
        by.zero_grad()
        sum(misses(*parts(), 2 * math.pi / 1000 * top * torch.rand(48))).backward()
        by.step()
        for group, rate in zip(by.param_groups, (.02, .5)):
            group["lr"] = rate * (1 - .9 * k / steps)
    with torch.no_grad():
        p = parts()
        return p, [float(v) for v in misses(*p, 2 * math.pi / 1000 * 600 * torch.linspace(0, 1, 1500))]


if __name__ == "__main__":
    if sys.argv[1:] == ["check"]:
        ours = json.loads((HERE / "wiring.json").read_text())
        t = lambda k: torch.tensor(ours[k])
        miss = [float(v) for v in misses(t("mix"), t("into").T, t("out_of"), t("ms_at_full_dense"), 2 * math.pi / 1000 * 600 * torch.linspace(0, 1, 1500))]
        print("misses by %.3f (rounds %s, beats %.3f)" % (sum(miss), " ".join("%.3f" % v for v in miss[:4]), miss[4]))
        sys.exit()
    delays, first, tries = (int(v) for v in (sys.argv[1:] + ["16", "1", "20"][len(sys.argv) - 1:])[:3])
    best = None
    for seed in range(first, first + tries):
        (mix, into, out_of, ms), miss = search(delays, seed)
        if best is None or sum(miss) < best:
            best = sum(miss)
            rows = lambda m: [[round(float(v), 5) for v in r] for r in m]
            (HERE / ("found-%d-%d.json" % (delays, first))).write_text(json.dumps({"seed": seed, "miss": round(best, 3), "mix": rows(mix), "into": rows(into.T), "out_of": rows(out_of), "ms_at_full_dense": rows([ms])[0]}) + "\n")
        print("seed %d misses by %.3f (rounds %s, beats %.3f). Best so far %.3f" % (seed, sum(miss), " ".join("%.3f" % v for v in miss[:4]), miss[4], best), flush=True)
