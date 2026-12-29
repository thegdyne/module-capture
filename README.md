# Module capture

**Measure a real Eurorack module, then build your own software version of how it behaves.**

A computer turns the module's knobs with known voltages, plays a known sound through it, and records what comes back. Do that a few hundred times and you know what each knob really does. Then you, or your AI, write code that does the same, and check it against the recordings.

## What you'll need

- **A module** where every knob that matters has a CV input. Delays and reverbs work now, and so does an oscillator with a sync input. Other kinds need new measurements adding.
- **Something to send the voltages:** a Music Thing Modular Workshop Computer, with the free Blackbird program on a card.
- **An audio interface** with a line output and two line inputs. It doesn't have to be DC coupled, as the Workshop Computer does the voltages.
- **An output module** to bring the level down. We used a Boredbrain Xport. Eurorack is much louder than line level.
- **A multimeter.**
- **A Mac.** Linux may work. Windows won't yet.
- **An AI that can run commands on your computer.** We used Claude Code. You can do the measuring without one, but turning the results into sound takes either an AI or knowing DSP.

## How to start

**1. Clone it and start your AI in the folder:**

```
git clone https://github.com/thegdyne/module-capture
cd module-capture
claude
```

**2. Paste this,** with your own kit in it:

> Read CLAUDE.md and docs/HOW-TO.md. I want to capture my **[module]**. I have a **[audio interface]**, a Workshop Computer and a multimeter, on a **[Mac or Linux]**. Look up the module's manual and tell me if it's a good one to try. Then take me through it one step at a time, and wait for me at each one.

**3. Do what it asks.** It sets up the rig with you, tells you what to plug in where, checks every cable, runs the capture and reads the results. You move the cables, read the meter and use your ears.

**Doing it by hand?** Every step, with what to type and what you should see: **[docs/HOW-TO.md](docs/HOW-TO.md)**

**Nothing to plug in yet?** Do step 1 of the how-to. It runs the whole thing on a pretend rig.

## What one looks like finished

We did it with a Desmodus Versio, a reverb by Noise Engineering, in a day. **[Here's the whole story](docs/DESMODUS.md)**: what we found, how near our version got, and what we got wrong. Then an oscillator, a Loquelic Iteritas, in a morning: **[that story](docs/LOQUELIC.md)**. It has only been tried with one Mac and one interface.

| Where | What |
|---|---|
| `capture.py`, `rig.py`, `rig.json` | The tool, and the rig it's on |
| `own_sound.py` | The same for a module that makes its own sound |
| `modules/` | One file for each module. Copy `starter.json` for yours |
| `results/`, `blind/`, `fsu/` | What came back from the Desmodus, as numbers and recordings |
| `model/` | From those to our own reverb, and how near it is |

## Being fair about it

Measure from outside and write your own code. Don't take a maker's firmware or plugin apart, and don't put their name on what you release. If it isn't your module, ask first. No maker is involved in this.

## Thanks

- **[Blackbird](https://github.com/TomWhitwell/Workshop_Computer/tree/main/releases/41_blackbird)** by Dune Desormeaux (dessertplanet) is what sends the voltages. It's built on monome's [crow](https://github.com/monome/crow), and is under the GPL, version 3 or later. None of its code is in this repo: you download it yourself, and we send it commands over USB.
- **[Workshop Computer](https://github.com/TomWhitwell/Workshop_Computer)** by Tom Whitwell, Music Thing Modular.

## Licence

MIT licence. The spoken sentence in the test recordings is a computer voice that comes with macOS. It belongs to Apple, so our licence doesn't cover it.
