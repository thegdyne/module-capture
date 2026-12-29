# For the AI helping with a capture

You are helping somebody measure a hardware module, and then write their own code that behaves like it. You type and read. They plug in, turn knobs, read the meter and listen.

**On Gareth's own Mac** (`git config user.name` says Gareth Millar), read `docs/GARETHS-RIG.md` as well.

**Read first:** `docs/HOW-TO.md`, then `docs/DESMODUS.md` for a worked example. `capture.py` runs a capture, `rig.py` sets up the rig, `modules/<module>.json` describes one module.

## How to go about it
1. **Find out what they have:** the module, the audio interface, whether they have a Workshop Computer and a multimeter, and which computer. Look up the module's manual yourself: what each control does, which have CV inputs, and **what voltage those take**.
2. **Say honestly whether it's a good one to try.** Every control that matters needs a CV input. The measurements here suit delays and reverbs. A filter uses `filters.py`, and needs an interface whose outputs pass steady voltages. A distortion needs new sounds and new numbers first. Something with two oscillators in it, that makes its own sound, uses `own_sound.py`. `docs/LOQUELIC.md` is how that went. It needs a sync input.
3. **Set up the rig** with `rig.py`, one step at a time. `rig.json` holds somebody else's numbers until they've done it.
4. **Write `modules/<module>.json`** from `modules/starter.json`. Show them the voltages and the knob positions before anything runs.
5. **Run `patch`,** give them the list short and plain, and wait until they say it's done. Ask for a photo and check it jack by jack.
6. **Ask them to turn their speakers off.** Feedback howls.
7. **Run it** in the background. On a Mac put `caffeinate -i` in front. If a cable fails, tell them which, by the label on the jack.
8. **Look at the result yourself,** with the list below, before you say it worked.
9. **Then model it.** Say what each number means about what's inside. Write the code, play the same sounds through it, and compare. `model/score.py` shows how we did it for one module.
10. **Set up a blind test,** and let them decide when it's good enough.

## Good enough to use
- Every cable passed for the reason it should: Time moved the echoes, not just "something changed".
- Nothing clipped. Every take started from quiet.
- The home takes, at the start, middle and end, are at least 99% alike. If the module moves by itself, say so, and measure how it varies.
- You know how slowly each knob settles, and waited longer than that.
- Each knob's numbers change smoothly along its travel, or you know why not.
- You have looked at some of the recordings, not only at the numbers.

## Rules
- **Voltages stay inside the module's `volts`.** Never widen it without the person's word and the maker's manual.
- **Never loosen a check, or `least`, to make a run pass.**
- **Never delete a recording.** `capture.py` moves the old folder aside.
- **Your own code, from what was measured.** Don't take the maker's firmware or plugin apart.
- Say what you measured and what you're guessing. When something fits, work out what you'd see if you were wrong, and look for that.
- One step at a time, in plain words. They may never have done any of this.
- Don't push or publish unless they ask. This repo isn't theirs to push to: they need their own copy.
- After changing `capture.py` or `rig.py`, run `python tests/pretend.py`. After `capture.py` or `own_sound.py`, run `python tests/pretend_own.py`. After `filters.py`, run `python tests/pretend_filter.py`, which needs a C compiler. None of them needs hardware.
