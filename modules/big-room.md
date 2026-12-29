# The Big Room, with a 4FB3A1B spring tank

The aim: all of a real spring's character in our own DSP. The Big Room is how we get at it, exactly as Gareth built it, quirks included. He judges it by ear, against the recordings.

## Known, 28 Dec 2026
From three first runs: `results/big-room-first.json` (the one to use: M6 input 5, attenuator before the Xport), `-input-5` (no attenuator) and `-input-1`.
- **M6 output 3 reaches 3.72 V** either way, from his meter. The rack runs at about 5 V, 2.6 dB more, so what it does at full rack level hasn't been measured.
- **The attenuator takes off about 10.7 dB.** Hum is then -78 dB, mostly 50 and 150 Hz.
- **It runs out of room by itself.** 200 Hz is clean up to -18 dB in. At -6 and up it is flat at +0.296 and -0.25 of full scale, 10.6 dB under the top, with the M6 and Xport well inside their range. Without the attenuator the same ceiling happened to sit at the M6's full scale.
  My reading is that it is after the spring, in the output op amps: a wave flattened before the spring wouldn't come out of it still flat. Not proven.
- **M6 input 1 really does flatten first,** at about 0.71 of full scale, gain fully left. That one was the M6.
- **The driver bends separately.** 1 kHz comes back 0.7 dB short at 2.6 V in and 2.5 dB short at 3.5 V. A hard ceiling at 2.2 V in fits both. The harmonics are the same size against the note with and without the attenuator.
- **200 Hz comes back 31 dB louder than 1 kHz.** Two pitches only: the sweeps must say how much is the tone and how much is a peak.
- **CV FB:** nothing below about 1 V, then steep. 1.55 V dies away, 1.6 hangs, 1.65 grows, at 235 Hz. The same in all three runs.
- The delay is the same on inputs 1 and 5, to the sample.

## From the schematic (rev 3, 2018, in the maker's build document)
Sums and a rough model, not measurements.
- Input, then an LM13700 driver with a gain of about 3.8, a transistor buffer, a capacitor, the tank, a 470k recovery stage, a capacitor, the output. About 2.6 V in takes the driver to 10 V, against the 2.2 V measured.
- The two capacitors are 220n on the drawing and 1 uF on the board and parts list. With 1 uF, a simple model of the tank's coils gives 200 Hz about 18 dB over 1 kHz.
- So there are three parts to model: the driver's ceiling, the spring with its coils' tone, and the output's ceiling.

## Good enough to push, for this one
- It won't be 99% alike. Report `alike_percent` for the averaged takes, and the home takes, and don't re-record for it.
- Nothing should reach full scale now. Loud takes will go flat at about 0.3: that is the Big Room, and it's wanted.

## The main run, 28 Dec 2026 (`results/big-room.json`, sweeps as clicks in `results/clicks/big-room/`)
45 takes, none clipped. Home takes 99.7 and 99.6% like the first. The sweeps repeat to 99.9% or better, highs included, so trust those. The clicks and ticks are hum and noise above 2 kHz at low levels.

Read from the sweep at -24 dB, which is clean below about 200 Hz and above; the loud ones go into the output's ceiling:
- **Two springs, and they are plain to see.** At 1 kHz the sound first arrives after 32.6 ms (spring 1) and 41.4 ms (spring 2), then at 98 and 164 (3 and 5 times spring 1), 124 and 207 (3 and 5 times spring 2). So it goes up and down: each repeat is two lengths later, 65 and 83 ms.
- Fainter arrivals at 2 times each length, 65.4 and 82.8 ms, about 14 dB down.
- **The drip:** the first arrival is later the higher it is: 32 ms at 1 kHz, 34 at 2, 37 at 3, 43 at 4, 49 at 4.5. It runs out at about 5.6 kHz. Nothing from the spring was seen above that.
- **The space between the echoes fills in** within about 150 ms, soonest in the highs. That is the coils' unevenness scattering the sound, and I take it to be a large part of the jangle.
- **How long it rings** (60 dB, from the first 20 dB): 125 Hz 4.7 s, 250 5.0, 500 4.4, 1k 4.0, 2k 3.2, 3k 2.5, 4k 2.1.
- **Its tone:** against 1 kHz, 250 Hz is 24 dB up, 500 is 13 up, 2 kHz 14 down, 4 kHz 30 down.
- **Some dry sound gets through at once,** with no delay, rising 6 dB an octave. It is louder than the spring's own first arrival from 2 kHz up. The schematic has a 2.2 pF capacitor across the tank that would do this. By a rough sum it is more than that part gives alone, so cables or the tank's coils may add to it.

## Our library's spring against it (`Spaces.h`, type 5, its own settings)
![Real and ours](../docs/pictures/spring-real-and-ours.png)
- Three springs, not two, and its repeats come about twice as fast: 33, 37 and 41 ms apart, not 65 and 83.
- The first sound is at 20 ms, not 33.
- The highs pile up at 4 kHz and there is a second set of them above it. The real one has neither.
- It rings for 2.3 s at 1 kHz, not 4.0, and is nearly level from 250 Hz to 4 kHz, where the real one falls 54 dB.
- Its echoes stay separate and regular. The real ones break up into a haze.

So new numbers alone won't do it. The haze, the tone and the way it bends all need building.

## By hand: taps and shakes, 28 Dec 2026 (`recordings/big-room-tap/`, `recordings/big-room-shake/`)
All the raw recordings are on the branch `spring`, not on `main`.

Good enough to build a crash from. No more needed.
- **Taps:** one faint (1.6 s in) and four strong (10, 17, 24.5 and 30 s). Broad noise all at once up to 5 kHz and over, with no drip at the front, then the highs go first and the lows ring on.
- **Shakes:** four gentle ones that are nearly all rumble under 150 Hz, and three big ones (17, 20.5 and 37 s). In the big ones there are separate clicks through the tail, for 2 to 3 s: I take those to be the coils knocking together. The last one is cut off after 3 s by the end of the recording.
- The loud ones reach the output's ceiling, about 0.3 of full scale.
- So a gentle knock and a crash aren't one sound at two levels: past some point the coils start hitting. Where that point is hasn't been measured.
- The shakes were recorded without the quiet check. Hum was 4 to 5 dB up by then, mostly at 150 Hz, as the tank had been moved.

## A second look, 28 Dec 2026, from what Gareth heard
- **The ring wavers at three speeds, and he heard all three.** Each spring's own flutter, about 15 and 12 a second. The two drifting in and out of step, about 3 a second. And a slower sway on top.
- **The slowest comes from pairs of notes.** Between 180 and 450 Hz the recording has 78 separate notes where one wave going up and down each spring would give about 38; 120 against 62 up to 900 Hz; 172 against 86 up to 1500. Many sit 1 to 2.5 Hz from a neighbour (282.8 and 283.9 Hz, say). My reading: each spring swings two ways at once, slightly out of tune. Not seen, only heard.
- **Each spring is two pieces hooked together in the middle** (his photo). The echoes at twice each spring's length are what that would give.
- **Taps:** `recordings/big-room-knocks/` has soft and hard ones. Ranked with the earlier ones there are 13. Leaving out two that are only a rumble, they are the same sound from -36 to -19 dB: louder is only louder, until it reaches the output's ceiling. Not used: soft at 7.6 s (a rumble) and 14.5 s (as loud as a hard one), hard at 22.6 s (into the ceiling).
