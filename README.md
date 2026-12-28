# Module capture

**[How it works, from cables to a finished reverb](docs/HOW-IT-WORKS.md).** Start there.

Measures a real Eurorack module so that its behaviour can be modelled. The Mac sets voltages on the module's knobs, plays a known sound through it, and records what comes back.

- **Workshop Computer** (Music Thing Modular) with the **Blackbird** card sends the voltages: four, about -6 to +6 V, over USB.
- **MOTU M6** plays the test sound and records the module.
- `modules/<module>.json` says what plugs in where, where the knobs go and what to measure. `rig.json` is the rig itself. `capture.py` knows nothing about any one module.

```
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python capture.py patch desmodus-versio
.venv/bin/python capture.py run desmodus-versio
```

Recordings stay in `takes/` on the Mac. The numbers go in `results/`.

| Where | What |
|---|---|
| `capture.py`, `rig.json`, `modules/` | Measuring |
| `results/`, `blind/`, `fsu/` | What came back from a Desmodus Versio, as numbers and recordings |
| `modules/desmodus-versio.md` | Everything we found out about it |
| `model/` | From the measurements to our own reverb, and how near it is |

Tried on one module, one Mac and one interface. We measure what a module does and write our own code. We don't take makers' firmware or plugins apart, and no maker is involved in this.

MIT licence. The spoken sentence in the test recordings is a computer voice that comes with macOS. It belongs to Apple, so our licence doesn't cover it.
