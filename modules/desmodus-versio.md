# Desmodus Versio

The aim: our own reverb, Wash, that behaves like it. Gareth wants every control, and most of all to know what Dense really does.

## Known, 28 Dec 2026
- All CVs take 0 to 5 V and add to the knob (the maker's manual). A driven knob starts fully left.
- Regen at noon never fades and buries everything.
- The time between echoes is 4.0 ms at Size 0 V, 84.85 at 2.5 V, 336.6 at 5 V. The first echo comes at twice that.
- With sound in In L only, the first echo is 6 dB quieter on the left. The next is upside down on the left and not on the right. So it is several delays feeding each other.
- Regen, with Size at its shortest: a quick fade up to about 1.5 V, never fading from about 2.5 V.
- Dense makes no difference with Size at its shortest. With Size and Regen up it changes almost everything (2% alike).

## Next, in order
1. The run `run.py` made on 28 Dec, about 12:05: put its takes in `takes/desmodus-versio` and work out the numbers. This is Size, Dense, Tone and Regen with LIM and JMP.
2. The meter on the other three outputs.
3. **Dense:** follow single echoes as it goes up. Do they move apart, blur, or multiply? Say which, with numbers.
4. **Index and Speed.** Needs its own module file, `desmodus-versio-movement.json`: Index and Speed on the two Audio Outs, their knobs fully left, Size and Regen as they are, Dense and Tone back to hand (left, and noon). Index off is 2.5 V. Play `tone` and measure how the pitch and level move. To the left it is random, so measure how far and how fast, not the path.
5. **The switches,** one short run each, with Gareth flipping them: DST, SHM, then BND and LRP. For BND, move Size while the tone plays.
6. **FSU,** from Pulse Out 1: `bb.pulseout[1]:high()` and `:low()`. `capture.py` doesn't do this yet.
