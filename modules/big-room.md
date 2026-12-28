# The Big Room, with a 4FB3A1B spring tank

The aim: our own spring, with the real jangle and splash. Gareth judges it by ear, against the recordings.

## Getting the loud notes back clean, 28 Dec 2026
200 Hz came back flattened on both inputs, everything else the same:

| | M6 input 5 | M6 input 1, gain fully left |
|---|---|---|
| 1 kHz comes back | -19.1 dB | -17.9 dB |
| 200 Hz stops getting louder at | full scale | 3 dB under it |
| 200 Hz at -18 dB in | clean | already flat |

So input 1 flattens by itself, about 4 dB sooner than input 5. **Back to input 5, with Gareth's passive attenuator between OUT WET and the Xport,** which spares the Xport as well (its red light came on).
If the loud notes still go flat with room to spare on the M6, that is the Big Room, and it goes in the model. The delay is the same on both inputs, to the sample.

The levels in dB below, `quiet_db` and the loudness steps in the plan are from input 5 without the attenuator, so they wait for a new first run.

## Known, 28 Dec 2026, on input 5 (`results/big-room-first-input-5.json`)
- **M6 output 3 reaches 3.72 V** either way, from his meter. The rack runs at about 5 V, 2.6 dB more. So what it does at full rack level hasn't been measured.
- **Hum:** about -67 dB, mostly 50 and 150 Hz.
- **It bends when it's hit hard.** At 1 kHz the level coming back is steady up to -6 dB (1.9 V), 0.7 dB short at -3 (2.6 V) and 2.5 dB short at -0.5 (3.5 V). The third harmonic goes from 48 to 24 dB under the note over that range.
- **200 Hz came back 31 dB louder than 1 kHz** for the same note in. Two pitches only, and a spring has peaks and dips, so the sweeps must say how much of that is the tank's tone.
- **200 Hz overloads by -12 dB in.** Probably the M6's input, but the module's own output hasn't been ruled out. So the full sweep stops at -18, and a second one from 400 Hz up goes loud.
- **CV FB:** nothing below about 1 V, then steep. 1.55 V still dies away, 1.6 hangs, 1.65 grows. `first.py` called 1.6 safe, and it isn't quite.

## Good enough to push, for this one
- It won't be 99% alike. Report `alike_percent` for the averaged takes, and the home takes, and don't re-record for it.
- `slow`, `slow-highs`, `clicks` and `ticks` may each end with one CLIPPED take. That is how the loudest usable one is found. Anywhere else, clipping is a fault.
