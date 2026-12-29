# What happened when we did it: a Loquelic Iteritas

The third module, and the first that makes its own sound. [DESMODUS.md](DESMODUS.md) is the first one's story, and [HOW-TO.md](HOW-TO.md) is how to do it with yours.

The module is a Loquelic Iteritas, an oscillator by Noise Engineering: two oscillators, A and B, four tone controls and three algorithms. Tuning it and recording it took a morning, 29 December 2026. What came out is `ComplexOscillator.h`, a part for our plugins, with [a page to play it on](https://github.com/thegdyne/open-starter/blob/main/source/library/rumination-lab/sketch/complex.html) beside the real one. Download it and open it in a browser.

![The module's wave, and ours drawn over it](pictures/two-oscillators-waves.png)

*Grey is the module. Red is ours. In VO's first few milliseconds they part, then meet: that is the start we chose for it.*

**Noise Engineering had nothing to do with this.** If you like the sound, buy the module.

## What we were allowed to know

Their manual prints the core code of all three algorithms, "for reference". **We started from that.** It gives the order things happen in. It doesn't give the shape of the waves, the rounding or the folder, what a knob does to an amount, or how long each oscillator waits between samples. Those came from the recordings.

We wrote our own code. None of theirs is in here or in the library, as they give no licence for it. We didn't look inside the firmware or the plugin.

**So read the manual to the end before you start.** We first worked from a summary of it that had left the code out. A morning's plan rested on a wrong guess about what Damp does.

## Making it hold still

Two oscillators drift against each other, so the same settings never give the same recording twice. You can't lay a copy over that and see how well it fits.

The way out was the **Sync jack.** A pulse there starts both oscillators again. We sent it from the audio interface, not over USB, so it fell at the same moment in every recording. Then ten takes of one setting were **99.99% alike** for the first third of a second. That made everything after it possible. Not every interface can do it: its outputs have to pass a steady voltage.

## The sitting

1. **Tuning.** A to 110 Hz and B to 178. A window lights up one knob at a time and says left, right or stop. We first had it print numbers in a terminal, and that was horrible to use.
2. **A short run,** 6 minutes. Did each cable do its own job? Does the pulse work? How long does a knob take to settle?
3. **Everything else in one go,** half an hour. 747 takes, and the only hands-on part was flicking a switch four times. The window says when, hears that it's been done, and carries on.

**Each cable is known by the notes it adds.** Morph brings in even harmonics, Fold only odd ones, Modulate makes notes at A plus and minus B and further out, and Damp swaps one oscillator for the other. We tried every pair of cables the wrong way round on a pretend module first, and none got past.

**Half of the random settings were locked away.** Nothing was fitted to them. They're only for the score.

## From waves to rules

It's digital, so what's inside is exact, and the answers kept coming out as round numbers. That's how you know you're there.

**Undo one thing at a time.** With only Fold turned up, the output drawn against a plain wave *is* the folder:

![What Fold does to a wave, at four voltages](pictures/two-oscillators-fold.png)

It's a plain triangle, and the point where it turns back falls in a straight line with the voltage. The bend before it was harder. A curve with three terms fitted the plain wave to within half a percent, so we believed it. Then Morph's triangle came out with bowed sides. The real curve was simpler: **2x − x²**. **A good fit isn't the same as the right answer. Look for the place where it would show.**

That one curve turned up again as the "sine" and as Damp's mix.

**Modulate** looked as if it switched off at the top. It doesn't. First B pushes A, then they push each other, and by the top only A pushes B. With Damp down you only hear A, so it seems to do nothing.

**Two things the manual doesn't mention:** in VO, A plays an octave up, and in SS, B plays two octaves up. Both showed up as soon as we stopped fitting and listed the notes.

Every rule and number is in [`modules/loquelic-iteritas.md`](../modules/loquelic-iteritas.md).

## How near it is

The library's own C++, on settings it was never fitted to. Tone is the error in third octaves, down to 50 dB under the loudest.

| | Settings | Typical | Worst |
|---|---|---|---|
| PM | 60 | 0.3 dB | 3.0 dB |
| VO | 60 | 0.8 dB | 3.1 dB |
| SS | 60 | 1.7 dB | 3.8 dB |
| VO, master A | 20 | 2.4 dB | 16.8 dB |
| VO, master B | 20 | 2.0 dB | 3.7 dB |

Gareth's ears, on recordings with all four controls moving: "Very difficult to tell them apart if you listen to them separately."

**What isn't known**
- **Any other pitch.** It was recorded at two. How the number of steps changes higher up is worked out from the octaves it uses inside.
- **How each VO burst starts.** The first few hundredths of it are fitted, not understood.
- **Master in PM and SS.** Only read from their code.
- **Why master A's worst is so bad.** Its waves are close. We think the bad bands have almost nothing in them, but haven't proved it.
- Whether a second one would be the same.

## What we got wrong

- **The switch that flicked itself.** The tool waits for the sound to change. In SS a third oscillator isn't started again by the pulse, so SS changes on its own, and the tool went on to VO before anyone had touched the switch. Four takes were spoiled.
- **Settling times that weren't.** Two knobs seemed to take 1 to 2 seconds. It was the last of a small wobble. Everything is there in 0.6.
- **A test that passed by luck.** The pretend module picked new random numbers each time. It passed for us and failed for Gareth.
- **96 kHz that wasn't.** We asked for it, but the recordings stop dead at 22 kHz. It looks as if the Mac had the interface at 44.1 and converted. Set it yourself first.
- **Too many instructions at once.** When somebody has their hands on a rack, give them one thing to do.

## Try the scoring

The recordings are big, so they're on the branch `loquelic` and not on `main`.

```
git clone https://github.com/thegdyne/open-starter ../open-starter
git switch loquelic
pip install numba scipy
python model/two-oscillators/library.py
```

That builds the oscillator, plays every recorded setting through it and prints the table. It needs a C++ compiler.

## Who did what

Gareth had the idea, owns the rack, patched and tuned it, flicked the switches, decided what to build on, and judged the sound. Claude in the browser wrote the tool, read the recordings and wrote the oscillator. Claude Code on his Mac ran the captures, and found and fixed a fault in the tool on the way.

## The second session: every pitch
The first session only ever heard two pitches, and was recorded at 44.1 kHz without anybody noticing. So there was a second: `modules/loquelic-pitch.json`, seven runs, one for each switch position, 731 recordings at a true 96 kHz. `./next.sh` did one at a time, and checked the switches by ear before it would start.

What it found, and the first session couldn't have:
- **The steps were guessed right.** Each oscillator moves a power of two times in a cycle. The tones above hearing give the count away.
- **It can't move twice within about 3.1 millionths of a second.** The second move waits. That one number took the tones above hearing in PM from 5.5 dB out to 1.
- **B stops going up**, at 1527 Hz in VO and 3055 in SS. Both are 100 MHz divided by 1023 and then by a power of two.
- **With Damp up, VO's bursts remember the last one.** They settle into patterns of two, three or five, so there are notes at a half, a third or a fifth of B.
- **SS's third oscillator sometimes stops for about 21 seconds**, then goes on. That is half the time a 32-bit counter at 100 MHz takes to go round. It looks like a slip in the module. Ours doesn't copy it.
- **In VO it goes silent** with B at its limit and Damp near 0. Ours doesn't copy that either.

How far out our own C++ is, in tone, on settings it was never fitted to. Each take may tune itself by a few cents, as the false notes move a long way with the smallest change of pitch:

| | Middle one, dB | 9 in 10 are under, dB |
|---|---|---|
| PM | 0.5 | 1.7 |
| PM, master A and B | 1.5 and 1.2 | 5.2 and 6.0 |
| VO | 1.1 | 5.5 |
| SS | 5.0 | 9.1 |

SS looks worse than it is, as that counts the takes where the module's third oscillator had stopped. Allowing for those, and for how far off it runs from one take to the next, it was 2.4. What is left is nearly all with B above 1600 Hz.
