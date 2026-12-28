# What happened when we did it: a Desmodus Versio

To do this with your own module, start at [HOW-TO.md](HOW-TO.md). This page is one worked example: what we measured, how it became a reverb, how near it got and what we got wrong.

The module is a Desmodus Versio, a reverb by Noise Engineering. It took one day, 28 December 2026. What came out is [`Wash.h`](https://github.com/thegdyne/open-starter/blob/main/source/library/rumination-lab/sound/Wash.h), a reverb for plugins.

We only measured it from outside. **We didn't look at the maker's code or open up their plugin,** and Wash is our own code. Noise Engineering had nothing to do with this. If you like the sound, buy the module: ours is close in places and not in others.

![The rack, patched](pictures/patched-right.jpg)

*Four coloured cables carry the voltages: green to Size, red to Regen, yellow to Dense, blue to Tone. The sound went out of a MOTU M6, and came back through a Boredbrain Xport.*

## What the numbers said

All of it is in [`modules/desmodus-versio.md`](../modules/desmodus-versio.md). Four examples of how a number became an idea of what's inside:

**Size.** The first echo came after twice the time between the later ones, plus about 3 ms, and moved twice as far as that time when Size turned. So sound goes through **two delays** before you hear it.

![When the first echo arrives, against volts into Size](pictures/size.png)

*We measured the rig's own delay after this was drawn. Every time in these pictures is really about 3 ms later.*

**Dense.** We thought it smeared echoes into a wash. It doesn't. With it down, every path takes the same time and the echoes land on top of each other. Turning it up makes each path shorter by its own amount, so they part. **None are added and none are blurred.** Our old reverb had this wrong.

![Each echo's time as Dense goes up, left and right](pictures/dense.png)

**The wobble.** Its depth went up and down in a strange way as Speed went up. That fits one thing: two delays pushed by the same wobble at the same moment, so the two pushes sometimes add and sometimes cancel. One short formula then gave the depth at every speed to within about 2 cents.

**FSU, the panic button.** It sounds like it plays noise for as long as you hold it. To find out, we tried to predict each moment of the recording from what had come out a few echoes earlier. After the first few echoes nearly all of it could be predicted: 89 to 99.9%. With the echo time deliberately wrong, 1% or less. So **nothing new goes in after the start.** It's one short burst of noise, with the input shut and the feedback turned right up.

The last one is the most useful trick here: **work out what you'd see if you were wrong, then look for that.**

## From numbers to sound

**Most of it was read straight off.** The echo times, the loss on each trip, the tone filters and the wobble are tables of measurements with straight lines between them. You don't need to know the maker's formula to match what it does.

**One part had to be searched for: how the delays feed each other.** We knew the time and sign of the echoes in the first two rounds, and most of the third. We guessed at sixteen delays. Then [`model/find_wiring.py`](../model/find_wiring.py) starts from random connections and nudges them, thousands of times, towards those echoes. Of about fifty starts, three came close. We used the best.

**It isn't the module's real wiring.** The first two rounds of echoes match, and the third only roughly.

```
.venv/bin/pip install torch
.venv/bin/python model/find_wiring.py check
.venv/bin/python model/find_wiring.py 16 1 20
.venv/bin/python model/table.py
```

`check` scores the wiring Wash uses. The next line searches again, and won't find the same one: a change in the last decimal place sends it somewhere else. `table.py` prints the wiring as C++.

## How near it is

```
git clone https://github.com/thegdyne/open-starter ../open-starter
.venv/bin/python model/score.py
```

That builds Wash, plays the same sounds through it as went through the module, and prints both sets of numbers. It needs a C++ compiler.

| What | How near ours is |
|---|---|
| Six recordings of drums, speech and plucked chords | Typically 1.6 to 2.9 dB out in each band |
| Tone | Usually within 1 dB. Up to 3 dB out near where the highs are cut |
| Regen | First echo about 1 dB out wherever it could be measured. Our loudest moment is 2 to 3 dB quieter with Regen near the top |
| Index right of noon | Within about 18 cents, on a wobble that goes up to nearly 600 |
| Index left of noon | Close at high Speed. At low Speed ours moves too little, at worst under half as much |
| BND and LRP | BND matches. LRP bends about as far and settles in about the same time, but is well out in its first tenth of a second |
| JMP | Too wild for the first half second |
| FSU | Starts right. Ends about as loud at small sizes, and is up to 13 dB behind on the way up at the middle size |

![Level over time, the module and ours](pictures/ours-and-theirs.png)

**Then listen without knowing which is which.** Play the module's recording and yours, at the same loudness, in random order, and say which is real. Half right is what guessing gives. [Wash's page](https://github.com/thegdyne/open-starter/blob/main/source/library/rumination-lab/sketch/wash.html) has a blind test built in: download it and open it in a browser.

Numbers tell you what to fix. Ears tell you when to stop.

## What we got wrong

- **The cables.** On our first run there was nothing in Size, and the cable meant for it was in Regen (the picture below). The check asked whether anything changed when a voltage changed. With the feedback up this module never sounds the same twice, so the answer was always yes. We measured the whole thing before noticing. Now each cable has to cause its own particular change. A check that can pass for the wrong reason is worse than none, because you stop looking.
- **Reading Dense too soon.** It keeps creeping for several seconds after it's moved. We waited one. All our first Dense times were wrong, and we only saw it because they didn't line up. **Find out how slow each knob is before you measure it.**
- **Calling it lopsided.** With only the left input used, the two sides looked very different. The manual says the left input is copied to the right when nothing is plugged in there. **Read the manual again after measuring.** It means more the second time.
- **Deciding FSU was the reverb ringing at its own pitch.** It fitted at one Size. At two smaller ones it didn't, so we asked for the recordings and tested it properly.
- **Clipping.** Loud settings were flattened by the interface. Those takes were thrown away and done again with the level down.

![The first run, patched wrong](pictures/patched-wrong.jpg)

Still not known:

- the module's real wiring
- how it moves between dry and wet, as every take was fully wet
- why Size sometimes lands about 1.3 ms out, in 4 of 53 repeats
- whether any of this holds for a second Desmodus

## Who did what

Gareth had the idea, owns the rack, moved every cable, set the switches, used the meter, and judged the sound. The code and the analysis were done by Claude, an AI, in two places at once:

- **Claude Code on his Mac** ran the captures, checked them and pushed the results.
- **Claude in the browser** wrote each module's file, read the results and wrote the DSP.

The two couldn't talk to each other, so this repo was how they passed things on. [`GARETHS-RIG.md`](GARETHS-RIG.md) is the note one left for the other.

## Using this

The code, measurements and notes are under the [MIT licence](../LICENSE). The spoken sentence in the test recordings is a computer voice that comes with macOS. It belongs to Apple, so our licence doesn't cover it. `Wash.h` lives in open-starter, which has its own licence, the AGPL.
