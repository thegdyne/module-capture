# Desmodus Versio

The aim: our own reverb, Wash, that behaves like it. Gareth wants every control, and most of all to know what Dense really does.

## Known, 28 Dec 2026
- All CVs take 0 to 5 V and add to the knob (the maker's manual). A driven knob starts fully left.
- Regen at noon never fades and buries everything.
- **Size** sets the time of one step, T: 4.0 ms at 0 V, 23 at 1.25, 85 at 2.5, 190 at 3.75, 338 at 5 V. It goes up as the square of the knob, apart from the first half volt. The first echo comes at 2T, then 3T, 4T and so on.
- **Dense moves the echoes apart. It adds none, and blurs none.** With Size 2.5 V and Regen 0:
  - Fully left, every path takes the same time, so they land on top of each other. Some are upside down and cancel, which is why it sounds like a plain delay.
  - Turning it up only makes every path shorter, each by its own amount, close to a straight line with the knob. First echoes at 5 V, against 169.8 ms at 0 V: left 144.5, right 76.7 and 107.9.
  - The level of each path never changes: about -29.7, -45.6 and -61.4 dB for the first three rounds, at every setting. The energy stays the same within 0.1 dB from 0.5 V up.
  - Paths found: first round 1 left, 2 right; second round 3 and 3; third about 17 and 16, some too close to part. Slid back together with their signs, they give the echoes at Dense 0.
- Sound goes in In L only. The first round is 6 dB louder on the right because two paths land together there.
- **Regen** also sets how loud the first echo is: 18 dB from bottom to middle. At 0 V each round is 16 dB quieter. It doesn't fade from about 2.5 to 3.25 V (a flat spot), and grows from about 3.5 V.
- Dense made no difference with Size at its shortest.

## Not right yet
- Regen from 4 V up clipped the M6 (5 takes). The module is louder than the M6's inputs 5 and 6 take. It needs Veils or another attenuator on both outputs, its level measured first, and `regen` again.
- The first take of `dense+regen` doesn't match the home takes, though the voltages are the same: its two first echoes on the right are 1.3 ms apart, as if Dense were a little above 0. It came straight after Dense at 5 V. Find out why (a slow or sticky reading?) before trusting small Dense steps.

## Next, in order
1. Done: Size, Dense, Tone and Regen with LIM and JMP, 28 Dec.
2. The meter on the other three outputs.
3. The two things under "Not right yet". Then `dense` once more with sound in In R only, so that all the paths are known.
4. **Index and Speed.** Needs its own module file, `desmodus-versio-movement.json`: Index and Speed on the two Audio Outs, their knobs fully left, Size and Regen as they are, Dense and Tone back to hand (left, and noon). Index off is 2.5 V. Play `tone` and measure how the pitch and level move. To the left it is random, so measure how far and how fast, not the path.
5. **The switches,** one short run each, with Gareth flipping them: DST, SHM, then BND and LRP. For BND, move Size while the tone plays.
6. **FSU,** from Pulse Out 1: `bb.pulseout[1]:high()` and `:low()`. `capture.py` doesn't do this yet.
