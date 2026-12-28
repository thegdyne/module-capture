"""Prints model/wiring.json as the C++ tables in Wash.h.

    python model/table.py [file]
"""
import json, sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
w = json.loads(Path(sys.argv[1] if len(sys.argv) > 1 else HERE / "wiring.json").read_text())
step = json.loads((HERE / "paths.json").read_text())["step_ms"]
u, _, v = np.linalg.svd(np.array(w["mix"]))   # the numbers are rounded: the nearest mix that neither adds nor loses level
rows = lambda m: ",\n    ".join(", ".join("%.5f" % x for x in r) for r in m)
n = len(u)
print("static constexpr double wiring[%d * %d] {\n    %s };" % (n, n, rows(u @ v)))
print("static constexpr double into[2 * %d] {\n    %s };" % (n, rows(w["into"])))
print("static constexpr double outOf[2 * %d] {\n    %s };" % (n, rows(w["out_of"])))
print("static constexpr double drawnIn[%d] { %s };" % (n, ", ".join("%.5f" % (x / step) for x in w["ms_at_full_dense"])))
