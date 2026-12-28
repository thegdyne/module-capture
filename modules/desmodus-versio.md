# Desmodus Versio

The aim: our own reverb, Wash, that behaves like it. Gareth wants every control, and most of all to know what Dense really does.

## Known, 28 Dec 2026
- All CVs take 0 to 5 V and add to the knob (the maker's manual). A driven knob starts fully left.
- Regen at noon never fades and buries everything.
- **Size** sets the time of one step, T: 4.0 ms at 0 V, 23 at 1.25, 85 at 2.5, 190 at 3.75, 338 at 5 V. It goes up as the square of the knob, apart from the first half volt. The first echo comes at 2T, then 3T, 4T and so on.
- **Dense moves the echoes apart. It adds none, and blurs none.** With Size 2.5 V and Regen 0:
  - Fully left, every path takes the same time, so they land on top of each other. Some are upside down and cancel, which is why it sounds like a plain delay.
  - Turning it up only makes every path shorter, each by its own amount, close to a straight line with the knob. First echoes at 5 V, against 169.8 ms at 0 V: left 142.9, right 70.4 and 103.9.
  - The earliest echo, from 0 to 5 V in 0.5 V steps: 169.3, 160.7, 150.6, 140.6, 130.4, 120.2, 110.4, 100.2, 90.0, 80.0, 70.0 ms (corrected voltages, new supply).
  - **Dense glides.** After a change it is still moving for seconds, rising or falling. From 0 to 5 V, the first echo had 12.5 ms still to go after 0.2 s,
    6.7 after 1 s, 3.1 after 2 s, 0.7 after 4 s and none at 10 s. Falling is about the same. Size does not do this.
    I take it to be the module, though the meter can't show how fast Audio Out 1 moves. Turning the knob by hand would settle it.
  - The level of each path never changes: about -29.7, -45.6 and -61.4 dB for the first three rounds, at every setting. The energy stays the same within 0.1 dB from 0.5 V up.
  - **All the paths, first two rounds** (`desmodus-versio.json` for In L, `desmodus-versio-in-r.json` for In R). Times at Dense 5 V, Size 2.5 V, Regen 0; all are 169.7 (first round) or 254.6 (second) at Dense 0.

    | Sound in | Out L, first round | Out R, first round | Out L, second | Out R, second |
    |---|---|---|---|---|
    | In L | 142.9 | 70.4, 103.9 | 162.5, 196.0, 213.5 | 152.2, 167.0, 174.5 |
    | In R | none | 69.9 to 70.4 | 161.3, 211.9 | 173.2 |

    So In R never reaches Out L in the first round. Each first-round path is -30.6 dB and each second-round one about -46.5 dB, whichever input. Third round: about 15 to each output from In L, too close to part reliably.
  - **"In L" above means both inputs.** With nothing in In R, the module copies In L to it (the manual says so). It shows: all 43 of the In R run's first and second round echoes, at every Dense setting, are in the In L run too, same sign, mostly within 0.03 ms.
    (0.5 to 1.6 ms out at Dense 5 V and one other, which look like Size jumps.) So take In R's away to get what the left input does alone, at Dense 5 V:

    | Input alone | First round | Second round |
    |---|---|---|
    | Left | L 142.9, R 103.9 | L +196.0, R +152.2, -167.0 |
    | Right | R 70.4 | L -162.5, -213.5, R +174.5 |

    Three second-round paths each, so the two sides are close to even. It is not a full mix where every delay feeds every other: far fewer paths than that would give.
- The first round is 6 dB louder on the right with sound in In L because two paths land together there at Dense 0.
- **Regen** also sets how loud the first echo is: 18 dB from bottom to middle. At 0 V each round is 16 dB quieter. It doesn't fade from about 2.5 to 3.25 V (a flat spot), and grows from about 3.5 V.
- Dense made no difference with Size at its shortest.

## Index and Speed, 28 Dec (`results/desmodus-versio-movement.json`)
1 kHz tone, Size 2.5 V, Regen 0, Dense 0, both knobs fully left so the voltage is the whole setting. Out L unless said.
- **Index left of noon is not random. It is a loop.** At Speed 2.5 V the same pitch movement comes round every 4.05 s (match 0.999), at every Index left of noon, and in takes made minutes apart.
  It repeats every 16.5 s at Speed 0 V and every 3.8 s at 5 V. The shape stays much the same as Index changes (0.88 to 1.0 alike); mostly the depth changes.
  The pitch traces in `takes/desmodus-versio-movement/` hold the path itself, so Wash could copy it.
- Left depth, Index from 0 to 2 V: about -395..+310 cents down to -60..+51, smoothly. 2.25 V: 15 cents.
- Off from 2.5 to 2.75 V. It starts at 3 V (1 cent).
- **Right of noon is a regular wobble**, 14.6 Hz at Speed 2.5 V. Depth from 3 to 5 V: 1, 8, 24, 55, 103, 170, 275, 405, 580 cents either way.
- **Speed**, right side: 3.4, 4.4, 5.5, 6.7, 8.0, 9.5, 11.2, 12.8, 14.6 Hz from 0 to 2.5 V in 0.31 V steps, then 15.5 Hz from 2.8 V up.
- The depth at Index 3.75 V does not change smoothly with Speed: 12, 10, 5, 10, 24, 43, 65, 74, 55 cents over those first nine steps. Why is not known.
  **Explained by two delays in a row, both pushed by the same wobble at the same moment.** Sound meets it twice, one step (T) apart, so the two pushes add up or cancel depending on the rate.
  `cents = 5.6 x Hz x |cos(pi x Hz x T)|` gives Out L within about 2 cents (Out R 4) at all ten rates. Left to find T for itself it picks 85.6 ms (Out R 86.6), and the clicks gave 84.85.
  So at Index 3.75 V each delay moves about 0.25 ms either way, the same at every Speed. Only the rate changes. Fitted, not yet tried at another Size.
- The Speed knob does nothing more from about 2.8 V up, on either side of Index.
- The take at Speed 3.44 V has 33 cents where its neighbours have 46, steadily. Probably a Size jump, not proven.
- Left side, Out R: level moves up to 24 dB, as its two paths cancel. Out L moves 5 to 8 dB.

## The first switch, read from the numbers in the browser, 28 Dec
From `desmodus-versio-lim`, `-lim-note`, `-dst` and `-shm`. Size 2.5 V.
- **The network is the same in all three.** The ordinary echoes keep their times and signs. DST is about 3.3 dB quieter than LIM, SHM about 0.7 to 1.2 dB louder.
- **DST** fades at the same rate as LIM with Regen low. With Regen at the top it settles about 2 dB lower.
- **SHM is a real pitch shift, one octave.** 1000 and 1300 Hz come back as 2000 and 2600, and later 4000. Nothing at 2300 or 300 among the eight strongest in any window, so anything there is under about -55 dB, 10 dB or more below the octaves.
- **The octaves build while the note fades.** Regen 2.2 V, Out L: over the first 7 windows of the note take the note drops about 10 dB and the octave stays near -44 dB, so they end up level. On Out R the octave ends 3 dB louder. The second octave shows up late, about 10 dB under the first.
- **The octave depends on Regen.** For a click, 40 dB or more under the echo at Regen 0 and 14 to 25 dB under from 0.6 V up. So it sits in the feedback, not across the input.
- **It comes in on the right, and before the first ordinary echo:** 93 to 167 ms, against 169.3. It is never sooner than one step (84.85 ms), so I read it as: one delay, then the shifter, then out. The time changes from take to take, as a shifter that reads in overlapping pieces would do. That is why SHM's home takes are 98.4% alike, not 99.9%.
- Not worked out: the length of the shifter's pieces, and exactly where its output goes back in. The manual says "into the input".

## Last takes, 28 Dec. Recording is finished
- **Blind test:** `blind/dry.flac` (drums, speech, plucked chords, silence) and what came back: `A-` to `D-lim`, `C-dst`, `C-shm`. Settings are in `blind/takes.json`. Tone 2.5 V, JMP. Nothing clipped.
- **Regen has no glide.** Stepping 0 to 2.2 V and back, the tone's level changed within 0.3 s, most of which is the trip through the loop (`desmodus-versio-regen-step.json`).
- **FSU in silence at Size 0.5 and 1.25 V** (`desmodus-versio-fsu-silent-0.5`, `-1.25`): again the noise lasts as long as FSU is held. Peaks near -3 dB, louder than at Size 2.5 V (-9).
- The note on SHM at Size 0.5 V: `desmodus-versio-shm-note-size0.5.json`. 2000 Hz is there within the first second.

- **FSU recordings:** `fsu/` holds `fsu`, `fsu-silent`, `fsu-silent-0.5` and `fsu-silent-1.25` as FLAC (Out L and Out R). Hold and let-go times are in the matching `results/` files.
- `note-sound` and `measure-movement` are now merged into `main`, so `moves.py`, `blind.py` and the tone movement figures are all there.

## Switches, ducking and FSU, 28 Dec
From the maker's manual: **SHM is a one octave shift that feeds back into the input, and DST is slight saturation in place of the limiter.**
Short runs, one switch at a time: `desmodus-versio-lim`, `-dst`, `-shm` (and `-lim-note`). The note is 1000 and 1300 Hz for 60 ms at Regen 2.2 V.
- **SHM:** 2000 and 2600 Hz appear, an octave up, not harmonics (no 2300). 4000 and 5200 Hz show too, fainter, so the shifted sound goes round and is shifted again.
- **DST:** about 2.6 dB quieter than LIM on echoes up to Regen 2.5 V. On a held tone at Regen 2.2 V the third harmonic is 7 to 8 dB stronger (-38 and -33 dB against -45 and -41). The short note was too quiet to show it.
- SHM's two home takes are 98.4% alike, under the usual 99%. Not re-recorded. My guess is that the shifter runs free.
- The Dense check stopped the first DST run (the two identical takes didn't match). Run again unchanged, it passed.

Second switch: a held 1 kHz tone, Size 2.5 to 3.75 V at 8 s and back at 18 s, Regen 1.25 V (`desmodus-versio-jmp`, `-bnd`, `-lrp`; pitch and level traces inside).
- **JMP:** pitch is disturbed for 1.3 to 2.1 s after each move, down 210 cents going up, up 490 coming back.
- **LRP:** the same shape but much bigger: down 1670 cents, up 960, settling in 1.5 to 2.3 s.
- **BND:** the pitch hardly moved (under 20 cents). The level changed unevenly for a few seconds. Odd, given the name. Not re-recorded.

**Ducking** (`desmodus-versio-duck`: Regen 4.5 V, a 1 kHz tail, three 300 Hz bursts): **not clearly shown.** The 1 kHz tail fell 2 to 6 dB over the bursts, but it moves by several dB on its own.
There is no take without bursts to compare with.

**FSU** from Pulse Out 1 (`desmodus-versio-fsu`, `-fsu-silent`):
- In silence, a low rumble (most of it under 100 Hz) starts when FSU goes high, **lasts as long as it is held** (3 s), and dies within about a second of letting go. The manual says a short burst.
- With a note going round, holding it adds the same low noise and the level climbs; after letting go it decays.

## FSU, ducking and BND, a second look from the browser, 28 Dec
- **FSU's "low rumble" is the reverb itself howling, not noise being played.** In silence, all but one very low one (1.1 Hz, after letting go) of the clear peaks sit at whole multiples of 1/(2T) = 5.89 Hz: 1, 2, 5, 6, 9, 15, 19, 20, 63, 68 and 108 times it, within the 1 Hz or so one second can show. T is the Size step, 84.85 ms.
  (4.4 Hz on Out R in the first half second is the other exception.) So something short starts it, the loop is over 100%, and it rings at the pitch of its own length. That fits the manual: a short burst, and Size sets the pitch.
  It climbs from about -43 to -19 dB in 3 s, about 8 dB a second. With Regen at 0, letting go drops it about 50 dB in half a second. At Regen 2.2 V it takes about 10 s to fall 20 dB.
  **Settled from the recording (`fsu/fsu-silent.flac`, above 200 Hz): nothing new goes in after the start.** Each stretch of sound was predicted from what came out one or more steps of T earlier. From the third step on, 94 to 99.9% of it is explained up to 1.4 s in, and 89 to 97% after that, as it gets loud.
  With T wrong by 15 ms or more it is 1% or less, and even 0.35 ms out it is 11% or less. If noise were still being fed in, it could not be predicted like that.
  The burst is broad noise, falling away above 2 kHz, loudest in its first 50 ms or so and gone within about 0.17 s. The sound comes out about 0.12 s after FSU goes high (sound card delay not taken off).
  At Size 0.5 and 1.25 V the peaks don't line up with T. It gets loud within half a second there, so it is probably overload, but that hasn't been tested.
- **Ducking is there, as a trade and not a dip.** Total level stays within about 2 dB all through. As the 300 Hz comes in, the 1 kHz tail goes down 3 to 6 dB on both sides and does not come back in the 4 s after. 400, 900, 1600 and 1700 Hz appear, which are mixes of the two (1000 less 600, plus 600, and so on).
  So one ceiling holds everything, and a new sound takes room from the old one. No separate ducker is needed to explain it.
- **BND is Blend, a crossfade** (the manual), so a pitch that hardly moves is right. Nothing odd there.

## The new power supply, 28 Dec
The old USB supply was too small. The rack is now on a Frequency Central supply. **Use `results/desmodus-versio.json`**, the whole run on the new supply with all four outputs measured.
Everything in `results/old-supply/` was taken before (its Dense in `desmodus-versio.json` there is wrong: read after 1 s).
- Size, levels and Regen match the old supply. Dense differs by up to 1 ms, mostly or wholly because Audio Out 1 is now corrected (it had been 55 mV high at 5 V).
- Tone matches to within about 1 dB wherever it is above the noise.
- **Dense still glides**, at the same speed. Not the supply.
- **Size still jumps**: everything 1.3 ms early or late at 2.5 V, in 4 of 53 repeats of the same setting, in both directions. Not the supply.
  It looks like the module's reading of Size landing one step over, but that is a guess.
  In the results: `size` at 3.75 V is 2 ms early (379.34 is the usual), and `dense+regen` at 0.5 V is 1.3 ms late.
- The noise bursts part way through quiet Regen takes did not show, apart from one tiny blip. One run, so not proof.
- Noise floor in quiet takes is about -93 to -95 dB. The old supply gave -93 in one run and -99 in another, so no clear change.

## Not right yet
- Regen's loudest peak is -0.4 dB from full scale. Nothing clipped, but another run could.
- Whether Tone glides like Dense has not been timed (its takes wait 12 s). Regen does not.
- The Xport figures in `rig.json` were measured on the old supply.
- A smaller shift, 0.19 ms, shows in some takes. The first In R run failed the home takes on it (79% alike). The repeat passed (99.99%).
- A Size jump can make the Dense cable check fail with the cable fine. It passed both times in this run.

## Next, in order
1. Done: Size, Dense, Tone and Regen with LIM and JMP, 28 Dec.
2. Done: the meter on all four outputs, again on the new supply.
3. Done: the Xport, Regen without clipping, and Dense settled, 28 Dec. Done: `dense` with sound in In R (`desmodus-versio-in-r`).
4. Done: Index and Speed, 28 Dec.
5. Done: the switches, 28 Dec.
6. Done: FSU and ducking, 28 Dec.
