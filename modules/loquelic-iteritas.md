# Loquelic Iteritas

Two digital oscillators, A and B, in one 10 HP module by Noise Engineering. Gareth's is in the capture rack and has the Sync jack.
The aim: our own oscillator for the library, with this one's behaviour, from measurements and the published papers. PM first, and all the way to his ears before SS or VO.

**From the maker's manual:** Morph, Fold, Mod and Damp take 0 to 5 V. Pitch takes 0 to 8 V, a volt an octave. Sync starts both again on a rise past about 2 V. The output passes no steady voltage. It has no fixed sample rate: its samples are timed from both pitches.
**Not in it, so to be found:** how loud it is, and whether the voltage adds to the knob.

## Why it's done this way
- **The M6 fires Sync, from output 3.** Its outputs pass steady voltages, and output 3 was metered at 3.7 V. So the pulse is in step with the recording. One from the Workshop Computer comes over USB and lands somewhere a little different each time.
- **A at 110 Hz, B at 178.** Not 1.4 times: that is 7 to 5, and their harmonics land on each other.
- **Each cable is known by the notes it adds.** Morph: 2A or 2B. Fold: odd ones such as 3A and 5A, nothing even, judged at 5 V, as Morph half way up is a triangle and has those too. Mod: A+B or A-B, and the ones beyond, such as 2A-B. Damp: hands over from one note to the other. These are worked out from how it is described, not measured. If one doesn't hold, find out why before touching a check.
- With Mod, the two notes at A-B can cancel, when each pushes the other equally.

- **At home there is probably one note, not two.** The manual says Damp blends between A and B through their product, so one end is A alone and the other B alone. The tool finds the other with Damp at 5 V, and copes if both are there. Sync is tested with Damp half way, so that both are heard.

## Where the model starts (Gareth, 29 Dec 2026)
Noise Engineering print the core code of all three algorithms in the manual, "for reference": https://noiseengineering.us/manuals/loquelic-iteritas/. **That is the basis of our model.** We follow what it does, step for step, and write our own code for it. None of theirs is pasted in here or in the library: they give no licence for it, and ours is public under licences of its own. Say where it came from wherever ours is described. This is what they chose to publish. Their firmware and plugins still aren't taken apart.

**What it settles, for PM:** each oscillator is worked out when its own next sample is due, whichever comes first. Each one's push on the other is smoothed. Then A, B and the two multiplied are added, rounded off, and folded, in that order.

**What it leaves out, so the capture has to find it:** the three waveforms and how Morph moves between them, the shape of the rounding and of the folder, how each knob's voltage becomes an amount, and how long each oscillator waits between samples.

**Still prove it.** The code in the manual may not be what is in this module. If the recordings disagree, the recordings win.

## Known so far, from the first run, 29 Dec 2026
A 111.19 Hz, B 177.72. Loudest take about -6 dB, nothing clipped, hiss far down.
- **The pulse works.** Takes are 99.99% alike for the first third of a second, and 99.5% after two. So waves can be compared directly. It takes hold 388.9 ms after it's sent, at 96 kHz. The rig's 258 ms was measured at 48.
- **At home it is one note, A, and it isn't a pure sine:** it is flattened evenly, top and bottom, as the rounding-off in the manual's code would do. Damp hands over from A to B, with A+B and A-B in between, as the manual says.
- **Modulate does nothing at 5 V.** The wave is the same as home to 99.9998%, at the same level. At 3.75 V it's wild. So the amount snaps back to nothing somewhere between. The main run has 25 steps there, to find where. The cable isn't the cause: 1.25 to 3.75 V all work through it.
- **Every knob has settled within about 0.6 s.** The slower figures in the results (Fold 1.0 s, Modulate 1.9) are the last of a small wobble, a few percent in Modulate, and not the knob still moving.
- Morph: a saw at 5 V, with even notes from about half way.
- Everything rides on a slow tilt. The output blocks steady voltages, and so may the M6. That has to be in the model or taken off the recordings.

## PM, worked out from the sitting, 29 Dec 2026 (`model/two-oscillators/pm.py`)
Every knob is full at 4.93 V. Below, a knob goes from 0 to 1. All odd shapes are the same for minus.
- **One curve is used everywhere:** `curve(x) = 2x - x*x`.
- **Morph:** 0 is a triangle put through the curve, which passes for a sine. It fades to the plain triangle at a half. Then the triangle's tip slides over, from a quarter of the cycle to its very start: a saw that falls.
- **Damp:** A is at `curve(1 - damp)` and B at `curve(damp)`. A, B and the two multiplied are added, held to 1, and go through the curve.
- **Fold:** a plain triangle folder, that turns back at `1 - 0.9 * fold`, and is brought up to the same loudness after. All of it after the curve.
- **Modulate,** in whole cycles, in straight lines between quarter points. The middle values were fitted; that they are straight lines to round numbers is a reading of them, borne out by the score.

| Modulate | 0 | 1/4 | 1/2 | 3/4 | 1 |
|---|---|---|---|---|---|
| B pushes A | 0 | 1 | 1/2 | 1/4 | 0 |
| A pushes B | 0 | 0 | 1/4 | 3/4 | 1 |

So it doesn't snap off at the top, as I first said. It fades out **for A**, which is all that's heard with Damp down.
- **Samples:** 512 to a cycle for each oscillator, at its own pitch. 256 and 1024 fit worse. Each push is smoothed by an eighth at every sample of either. Only measured at 111 and 178 Hz: whether it is 512 at every pitch isn't known.
- **The pulse** puts both at the middle of the cycle. The output then goes through a 4.1 Hz highpass.

**Score, one fixed model, nothing fitted to a single take:** the 60 random settings held back are 0.27 dB out in tone (median; third octaves, down to 50 dB under the loudest) and 2.0 dB at worst. Wave for wave, 11% out over 90 ms. The worst are high Fold with high Modulate, where the two feed each other and a hair's difference grows. Moving all four at once: 0.4 dB out, 50 ms at a time.

**The recordings stop at about 22 kHz,** sharply, though they were asked for at 96. It looks as if the Mac had the M6 at 44.1 and converted. Nothing audible is missing. Set it to 96 in Audio MIDI Setup before another run.
**VO takes 0 to 3 are SS:** the tool went on before the switch was flicked. SS doesn't start the same way at every pulse once Damp is up, which fooled it.

## VO and SS, 29 Dec 2026 (`model/two-oscillators/`)
Same knobs, curve, waves and folder as PM, and the same 4.93 V. Each starts from the manual's code. The numbers are from the recordings.

**VO**
- **A plays an octave up.** The manual doesn't say so.
- A goes through the folder, then is multiplied by a burst that B starts again every cycle, made louder by `1 + 1.8 * morph * (1 - damp)` (2, probably), held to 1, and rounded by the curve. So here the folder comes before the rounding.
- **The burst** rises from wherever it was, towards 1.52, until it reaches 1. Then it falls away for ever. The fall takes `0.039 + 2.28 * damp^2` of B's cycles to drop to 37%. The rise is `0.011 + 0.21 * damp - 0.035 * damp^2`. Fitted, and the rise is the least sure part.
- **Modulate** pushes A by the burst, 0 to 1 cycle, in a straight line.
- **Master B:** B starts A again, half way through its cycle, the same place as the pulse. **Master A:** A starts the burst again, at that same point.

**SS**
- **B plays two octaves up,** and the third oscillator is at the difference: 4B - A. The manual doesn't say so.
- `(A - a*C) / (1 + 1/128 + a*a - 2*a*B) / 3`, C being the third. **Damp is a, up to 7/8.** Made louder by `1 + 5 * morph`, held to 1, rounded, then folded.
- B is a quarter of a cycle on, plus half of Morph.
- **Modulate:** B pushes A, 0 to 1 cycle, in a straight line. Not smoothed.
- 256 steps for a cycle of A or B, half of PM. Other counts fit worse.
- **The pulse doesn't start the third one again.** So SS never repeats exactly once Damp is up. That is what sent the tool on to VO early.

**Score, on held back takes** (tone, third octaves, down to 50 dB under the loudest):

| | Typical | Worst |
|---|---|---|
| PM | 0.27 dB | 2.0 |
| VO | 0.75 dB | 3.1 |
| SS | 1.7 dB | 4.2 |
| VO, master B | 1.9 dB | 3.7 |
| VO, master A | 2.3 dB | 16.8 |

In SS the notes themselves were within 1 dB where they were looked at (Modulate alone). The rest is faint false notes, 30 dB and more down. Master A's worst are takes whose wave is close (6 to 36% out): everything is locked to A, so whole bands have next to nothing in them, and I take the big numbers to be noise there. Not proved.
**Not known:** any of it at other pitches. Master wasn't recorded in PM or SS, only read from the code. No verdict by ear yet.

**The second session** is `modules/loquelic-pitch.json`: Pitch A and B in place of Morph and Fold, at a true 96 kHz, in seven runs, one for each switch position. `./next.sh` does the next one. The first session was recorded at 44.1 kHz and converted, so nothing above 22 kHz in it is real.
