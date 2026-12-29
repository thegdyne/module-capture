# Humpback

A two pole filter by God's Box, 8 HP, with LP, BP, HP and N out at once. Gareth's looks like the older one: no input light, and a trimmer's screw behind a hole in the front.
We already have a filter made from its published circuit, `Whalesong.h`, that was never compared with a real one. **This is to score that, and correct it only where it's wrong.**

**Nothing has been measured yet.** What is below is the plan.

## Why it's done this way
- **res has no CV,** so it's set by hand, a run for each place. Where the knob is doesn't matter: Q, or the note it sings, says how much there is.
- **The cutoff is held by the Workshop Computer, 0 to 5 V into CV1. The M6 adds to it from output 4, into CV2.** That one is in step with the recording, so fast movement can be compared wave by wave. Together they reach 8.7 V. Neither goes below 0.
- **Output 4 hasn't been metered.** It's taken to reach 3.72 V, like output 3. It doesn't matter for the cutoff, as the first run finds what every voltage does. It does for how far the fast movements go: compare the "CV2" line with the map.
- **An attenuator on each side.** Our model says LP could reach 11 or 12 V, and 13 with the jumper on the back. The M6's inputs are thought to top out near 7. The window sets them by ear at the loudest sound that doesn't sing. The song can be 1 or 2 dB louder than that, and there is room for it.
- **Half past two comes first,** as that's loud enough to set the attenuators and not singing yet. HP and N come last: one swap.
- **M6 output 3 reaches 3.72 V,** 2.6 dB under the rack's usual 5. The very hottest drive isn't measured.

## What each run plays
Nothing at all, quiet sweeps and clicks at twelve cutoffs, loud sweeps at three, notes getting louder at three, the cutoff gliding, jumping, wobbling at 5 Hz and at 150 Hz, then drums and chords for the blind test. While it sings the quiet sweeps are left out.

## Rehearsed on Whalesong
All eight runs, `python tests/pretend_filter.py all` with Whalesong in place of the pretend filter: nothing clipped, Q 0.20, 2.6, 9.4 and 18 at the four places that don't sing, each found again within 2%, and the cutoffs within 1%. Swapped cables, a missing CV cable and knocked knobs were all noticed.
- **With res fully left, how loud it is can only be judged at a high cutoff.** At 300 Hz the resonance's capacitor bends the curve near 15 Hz, and the fit is 1.9 dB out. At 2 kHz it's 0.2.
