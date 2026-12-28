# Desmodus Versio

The aim: our own reverb, Wash, that behaves like it. Gareth wants every control, and most of all to know what Dense really does.

## Known, 28 Dec 2026
- All CVs take 0 to 5 V and add to the knob (the maker's manual). A driven knob starts fully left.
- Regen at noon never fades and buries everything.
- **Size** sets the time of one step, T: 4.0 ms at 0 V, 23 at 1.25, 85 at 2.5, 190 at 3.75, 338 at 5 V. It goes up as the square of the knob, apart from the first half volt. The first echo comes at 2T, then 3T, 4T and so on.
- **Dense moves the echoes apart. It adds none, and blurs none.** With Size 2.5 V and Regen 0:
  - Fully left, every path takes the same time, so they land on top of each other. Some are upside down and cancel, which is why it sounds like a plain delay.
  - Turning it up only makes every path shorter, each by its own amount, close to a straight line with the knob. First echoes at 5 V, against 169.8 ms at 0 V: left 142.8, right 70.1 and 103.7.
  - The earliest echo, from 0 to 5 V in 0.5 V steps: 169.4, 160.8, 150.4, 140.2, 130.0, 119.8, 109.8, 99.3, 89.1, 79.3, 69.8 ms.
  - **Dense glides.** After a change it is still moving for seconds, rising or falling. From 0 to 5 V, the first echo had 12 ms still to go after 0.2 s,
    6.6 after 1 s, 3.2 after 2 s, 0.7 after 4 s and none at 10 s. Falling is about the same. Size does not do this.
    I take it to be the module, but Audio Out 1 is unmeasured. Turning the knob by hand would settle it.
  - The level of each path never changes: about -29.7, -45.6 and -61.4 dB for the first three rounds, at every setting. The energy stays the same within 0.1 dB from 0.5 V up.
  - Paths found: first round 1 left, 2 right; second round 3 and 3; third about 17 and 16, some too close to part. Slid back together with their signs, they give the echoes at Dense 0.
- Sound goes in In L only. The first round is 6 dB louder on the right because two paths land together there.
- **Regen** also sets how loud the first echo is: 18 dB from bottom to middle. At 0 V each round is 16 dB quieter. It doesn't fade from about 2.5 to 3.25 V (a flat spot), and grows from about 3.5 V.
- Dense made no difference with Size at its shortest.

## Which results to use
- Size: `desmodus-versio-home-size.json`. Regen: `desmodus-versio-home-regen.json`. Tone: `desmodus-versio-tone.json`. Dense: `desmodus-versio-home-dense-dense+regen.json`.
- These four went through a Boredbrain Xport: 0.6 dB quieter on each side, tone unchanged (figures in `rig.json`).
- `desmodus-versio.json` is the first run, without the Xport. **Its Dense numbers are wrong** (read after 1 s), and its first Tone take probably is too, as it came right after Dense at 5 V.
- Its odd first `dense+regen` take was Dense still falling. It came up again, the same to 0.05 ms, in a home take after Dense at 5 V.

## Not right yet
- Some takes have Size landing a hair short: the earliest echo 0.8 to 1.3 ms early (under 1%), about one take in ten, with settings unchanged. Cause unknown.
  It has probably made the Dense cable check stop twice with the cable fine, as its two identical takes then don't match. Running again passed. The check is unchanged.
- Regen did not clip this time, but the loudest peak is 0.97 of full scale (0.3 dB to spare). At the top it builds up differently each time, so it could clip another day.
- Whether Regen or Tone glide like Dense has not been timed. Their takes wait 1 s.
- Some quiet Regen takes have a short low burst of noise part way through (about -65 dB). Cause unknown.
- The 12 s wait for Dense is on branch `wait-for-slow-knobs`, not yet on `main`. Use that branch to record Dense.

## Next, in order
1. Done: Size, Dense, Tone and Regen with LIM and JMP, 28 Dec.
2. The meter on the other three outputs.
3. Done: the Xport, Regen without clipping, and Dense settled, 28 Dec. Still to do: `dense` once more with sound in In R only, so that all the paths are known.
4. **Index and Speed.** Needs its own module file, `desmodus-versio-movement.json`: Index and Speed on the two Audio Outs, their knobs fully left, Size and Regen as they are, Dense and Tone back to hand (left, and noon). Index off is 2.5 V. Play `tone` and measure how the pitch and level move. To the left it is random, so measure how far and how fast, not the path.
5. **The switches,** one short run each, with Gareth flipping them: DST, SHM, then BND and LRP. For BND, move Size while the tone plays.
6. **FSU,** from Pulse Out 1: `bb.pulseout[1]:high()` and `:low()`. `capture.py` doesn't do this yet.
