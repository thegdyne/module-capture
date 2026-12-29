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

## Known so far
Nothing measured yet.
