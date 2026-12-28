# Gareth's rig, for Claude Code on his Mac

Only for that. Anyone else's AI: read [CLAUDE.md](../CLAUDE.md) and leave this alone.

You run the captures here. A second Claude, in the browser, writes the module files from Gareth's photos and turns the results into DSP. It can't hear from you except through this repo, and Gareth tells it when to look. Neither of you can move a cable: Gareth does that.

## A capture, start to finish
1. `git pull`. The module's file is `modules/<module>.json`.
2. `capture.py patch <module>`. Give Gareth that list, short and plain, and wait until he says it's done. If you're given a photo, check it against the list, jack by jack.
3. **Ask him to turn the power amp off.** High feedback howls.
4. `caffeinate -i .venv/bin/python capture.py run <module>` in the background. It checks every cable first and stops if one is wrong. Tell him which, in his words: the label on the jack.
5. Look at the result yourself, with the list below. Fix and run again until it passes. One group alone: `capture.py run <module> dense`.
6. Commit `results/` and push. Tell him in a sentence or two what was found, and that it's ready for the browser.

## Good enough to push
- Every cable passed for the reason it should: Size moved the echoes, not just "something changed".
- Nothing clipped. Every take started from quiet.
- The home takes, at the start, middle and end, are at least 99% alike. If the module moves by itself (chaos, random), say so instead, and measure how it varies.
- Each knob's numbers change smoothly along its travel, or you know why not.
- You have looked at some of the recordings, not only at the numbers.

**Never loosen a check, or `least`, to make a run pass.** Say what you measured and what you're guessing.

## Rules
- Voltages stay inside the module's `volts`. Don't widen it without Gareth's word. It can be somebody else's module.
- Code changes go on a new branch, one thing at a time. Module files, results and notes can go on `main`. Every commit is pushed.
- Never delete a recording. `capture.py` moves the old folder aside.
- A question from Gareth isn't a yes. Answer it and change nothing.
- Short, plain words, no em dashes. Files for him go in Downloads. Command blocks for him have no comments in them.
- Our own code from what we measure. Don't take the maker's firmware or plugin apart. Don't flash his Desmodus: it is what we're measuring.

## The rig
- Blackbird speaks plain text over USB serial: `output[1].volts = 2.5`. `^^k` stops its own script, so the Workshop Computer's knobs and switch do nothing here. The Mac shows it as `/dev/cu.usbmodem3101` or near; the one with M6 in its name is the M6.
- All four outputs have been measured with his meter, and `rig.json` corrects them. `rig.py meter <output>` does one again.
- M6 inputs 5 and 6 have no gain knob. 48 V must be off. The M6 is assumed not to record slow or steady voltages.
- From playing a sound to recording it takes 258.17 ms, measured with a cable from M6 output 3 to input 5. Until then it was taken as 261.6 ms, worked out from the Desmodus's own echoes, so `first_echo_ms` in results saved before this is 3.4 ms short. The blind test recordings and `model/score.py` still use 261.6, which matches each other.
- The first run was miswired and the old check passed it, because a howling reverb is never the same twice. That's why each check now looks for one particular change.

## Now: The Big Room, on the branch `spring`
**The sound now comes back into M6 input 1, not 5.** Input 5 overloaded on loud low notes. If a main run is going, stop it. So first:

1. `caffeinate -i .venv/bin/python first.py big-room` again, about 10 minutes. The old takes are moved aside, not lost.
2. Compare `howl-0.00.flac` in the new takes and the ones moved aside: by how many samples does the click come back earlier or later? The round trip was only measured on input 5. Put the answer in the commit message.
3. Commit `results/big-room-first.json` and push. Say whether 200 Hz at -12 dB still clips. **Stop there.** The browser sets the levels from it before the main run.

### The main run, once the browser says so
Read `modules/big-room.md`: some of the usual rules for a good run don't fit a real spring. The patch is unchanged.
1. `caffeinate -i .venv/bin/python capture.py run big-room`, roughly 35 minutes.
2. `caffeinate -i .venv/bin/python blind.py play spring A B C D --module big-room`, about 2 minutes. C may clip: say so and keep it.
3. Copy the takes the browser needs: everything in `takes/big-room/` except the separate repeats, whose names end in `-1.flac`, `-2.flac` and so on, to `recordings/big-room/`. They come off the branch before it is merged.
4. Copy `blind/big-room/*.flac` to `~/Downloads/Big Room/` for Gareth to hear.
5. Commit `results/`, `blind/big-room/` and `recordings/`, and push.
6. Gareth does the taps himself, in his own Terminal, as he has to see when to start: `capture.py run big-room tap`, then `capture.py run big-room shake`. Then copy those takes from `takes/big-room-tap/` and `takes/big-room-shake/` in the same way, and push.

## Before: Desmodus Versio
Read `modules/desmodus-versio.md` for what is known.
