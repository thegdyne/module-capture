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
- **Raw recordings never go on `main`** (Gareth, 29 Dec 2026). When the browser needs to read some, they go in `recordings/` on the module's own branch. Merge that branch without the folder, in one commit, and keep the branch. Results and the short sounds for a blind test do go on `main`.
- A question from Gareth isn't a yes. Answer it and change nothing.
- Short, plain words, no em dashes. Files for him go in Downloads. Command blocks for him have no comments in them.
- Our own code from what we measure. Don't take the maker's firmware or plugin apart. Don't flash his Desmodus: it is what we're measuring.

## The rig
- Blackbird speaks plain text over USB serial: `output[1].volts = 2.5`. `^^k` stops its own script, so the Workshop Computer's knobs and switch do nothing here. The Mac shows it as `/dev/cu.usbmodem3101` or near; the one with M6 in its name is the M6.
- All four outputs have been measured with his meter, and `rig.json` corrects them. `rig.py meter <output>` does one again.
- M6 inputs 5 and 6 have no gain knob. 48 V must be off. The M6 is assumed not to record slow or steady voltages.
- From playing a sound to recording it takes 258.17 ms, measured with a cable from M6 output 3 to input 5. Until then it was taken as 261.6 ms, worked out from the Desmodus's own echoes, so `first_echo_ms` in results saved before this is 3.4 ms short. The blind test recordings and `model/score.py` still use 261.6, which matches each other.
- The first run was miswired and the old check passed it, because a howling reverb is never the same twice. That's why each check now looks for one particular change.

## Now: Loquelic Iteritas, on the branch `loquelic`
It makes its own sound, so it's `own_sound.py`, not `capture.py`. Read `modules/loquelic-iteritas.md` first. **This is only the short first run, about 6 minutes.** The main run waits for what it finds.
1. `.venv/bin/python tests/pretend_own.py`, about 3 minutes. Stop if it doesn't pass.
2. `.venv/bin/python own_sound.py patch loquelic-iteritas`. Give Gareth the list. **Power amp off:** it never goes quiet.
3. `tune` needs his hands and his own Terminal. Give him the whole line, with the folder in it: `.venv/bin/python own_sound.py tune loquelic-iteritas`. It opens a window that says which knob, which way, and when to stop. Wait until he says tuning is done.
4. `caffeinate -i .venv/bin/python own_sound.py first loquelic-iteritas`, in the background.
5. Look at some of the recordings. Is any wave flat on top? Say how loud it is.
6. Copy `takes/loquelic-iteritas-first/` to `recordings/loquelic-iteritas-first/`. Commit that and `results/loquelic-iteritas-first.json` to this branch, and push. **Do this even if a check says NOT AS EXPECTED:** that is a finding, and the browser needs to see it. Change no check.
7. For Gareth to hear, put five in `~/Downloads/Loquelic/`, named so he knows what each is: home, then Morph, Fold, Modulate and Damp each at 5 V (`check-<knob>-5.00.flac`). Turn each up so its loudest moment is -6 dB.
8. Tell him what it found, in a few sentences: did the pulse make it repeat, how long do the knobs take, did each cable do its own job.

## Done
- **Desmodus Versio:** `modules/desmodus-versio.md`. It became `Wash.h`.
- **The Big Room:** `modules/big-room.md`. It became `SpringTank.h`. Its raw recordings are on the branch `spring`, in `recordings/`.
