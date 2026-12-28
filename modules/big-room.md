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
