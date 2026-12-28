# How to measure a module and build your own version of how it behaves

A computer turns a module's knobs with known voltages, plays a known sound through it, and records what comes out. Do that a few hundred times and you know what each knob really does, in milliseconds and dB. Then you write your own code to do the same, play the same sounds through it, and see how far out it is.

We did it with a Desmodus Versio, a reverb by Noise Engineering, over one day: 28 December 2026. What came out is [`Wash.h`](https://github.com/thegdyne/open-starter/blob/main/source/library/rumination-lab/sound/Wash.h), a reverb for plugins.

**What to know first**
- It has been tried on **one module, one Mac and one audio interface**. Expect to change things for yours.
- It suits modules with **voltage control over everything that matters**. Any knob without a CV input has to be turned by hand, one full run for each position.
- We only measured the module from outside. **We didn't look at the maker's code or open up their plugin,** and Wash is our own code. Noise Engineering had nothing to do with this. If you like the sound, buy the module: ours is close in places and not in others.

## 1. What you need

| Part | We used | What matters |
|---|---|---|
| Something to send voltages | Music Thing Modular Workshop Computer with the Blackbird card | Four outputs, set over USB by plain text such as `output[1].volts = 2.5` |
| Audio interface | MOTU M6 | One output to the module, two inputs back, 48 kHz |
| Getting the level down | Boredbrain Xport | The module is much louder than line level. Ours clipped with Regen up until we had it |
| Computer | A Mac | `capture.py` finds the USB port the way a Mac names it. Linux may work with `--port`, but we haven't tried |
| A multimeter | UNI-T UT61E | To check the voltages are what you asked for |

For a different interface, put its name in `interface` in [`rig.json`](../rig.json). For a different voltage source, change `say` and `turn` in [`capture.py`](../capture.py).

## 2. Before you start

1. **Look up what voltage the module's CV inputs take.** Put it in the module's file as `volts`. Nothing outside it is ever sent.
2. **Meter each output** at four voltages: 0, 1, 2.5 and 5 V. Ours were up to about 60 mV out. Draw a straight line through them and put it in `rig.json` as `zero` and `gain`.
3. **Turn your speakers off.** A reverb with its feedback up howls, for minutes.
4. **Turn off 48 V** on the interface, and use inputs with no gain knob if you have them. A knob nudged half way through spoils every number after it.
5. **Power the rack properly.** We started on a USB supply that was too small and did the whole run again on a real one. The answers were nearly the same, but we didn't know that until we'd done it.

## 3. Run it

```
git clone https://github.com/thegdyne/module-capture && cd module-capture
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python capture.py patch desmodus-versio
.venv/bin/python capture.py run desmodus-versio
```

`patch` tells you what to plug in where. `run` checks every cable, then measures, and takes from minutes to about an hour. On a Mac, put `caffeinate -i` in front of it so it doesn't sleep. The program needs permission to use the microphone, or it records silence.

![The rack, patched](pictures/patched-right.jpg)

*Four coloured cables carry the voltages: green to Size, red to Regen, yellow to Dense, blue to Tone.*

For each take it turns the module down and **waits until it's silent**, sets the knobs, waits for them to settle, plays the sound and records. Recordings stay in `takes/` on your computer. The numbers go in `results/`.

**The four sounds**

| Sound | What it shows |
|---|---|
| A click, 1 ms | When each echo arrives, how loud, and which way up |
| A sweep, 20 Hz to 20 kHz | What a tone control does |
| A steady 1 kHz tone | How far and how fast the pitch moves |
| A short note, 1000 and 1300 Hz together | Whether a shimmer moves pitch or adds harmonics. An octave up gives 2000 and 2600. Distortion would give 2300 as well |

## 4. Check the cables with something that can't pass by luck

![The first run, patched wrong](pictures/patched-wrong.jpg)

*Our first run. There's nothing in Size, and the cable meant for it is in Regen. The check passed it, and we measured the whole thing before noticing.*

The first check asked whether anything changed when a voltage changed. With the feedback up, the module never sounds the same twice, so the answer was always yes.

Now each cable has to cause **its own particular change**:

| Knob | Has to |
|---|---|
| Size | Move the first echo by at least 30 ms |
| Regen | Make the tail at least 15 dB louder |
| Tone | Take at least 6 dB off the highs |
| Dense | Change the sound more than two takes with nothing changed differ |

**Take the same thing three times too,** at the start, middle and end. Ours were 99.99% alike, so nothing had drifted. If yours aren't, either something is wrong or the module moves by itself, and you need to know which.

And **never loosen a check to make a run pass.**

## 5. Add your own module

Copy [`modules/desmodus-versio.json`](../modules/desmodus-versio.json) and change it. `capture.py` knows nothing about any one module.

| Part | What goes in it |
|---|---|
| `volts` | The lowest and highest voltage allowed |
| `patch` | Which output goes to which knob's CV input |
| `audio` | Which interface sockets |
| `hands` | Where to put every knob and switch by hand. Where voltage adds to the knob, a driven knob starts fully left |
| `home` | The setting everything else is compared with |
| `quiet` | The setting that makes it fall silent |
| `checks` | What each cable has to do, and by how much: `moves`, `longer`, `louder`, `duller`, `wobbles`, `quicker` or `differs` |
| `plan` | What to measure: a knob, how many steps, which sound, how many seconds |

Change **one knob at a time** from home. Two together only when you think they affect each other. Do one switch position fully, and then only a short run for the others, to see what's different.

`blind.py` and `moves.py` are for the Desmodus only. They're examples of what you may want beyond the main run: real sounds, and something changed while a sound plays.

## 6. What the numbers said

All of it is in [`modules/desmodus-versio.md`](../modules/desmodus-versio.md). Four examples of how a number became an idea of what's inside:

**Size.** The first echo always came after exactly twice the time between the later ones. So sound goes through **two delays** before you hear it.

![When the first echo arrives, against volts into Size](pictures/size.png)

**Dense.** We thought it smeared echoes into a wash. It doesn't. With it down, every path takes the same time and the echoes land on top of each other. Turning it up makes each path shorter by its own amount, so they part. **None are added and none are blurred.** Our old reverb had this wrong.

![Each echo's time as Dense goes up, left and right](pictures/dense.png)

**The wobble.** Its depth went up and down in a strange way as Speed went up. That fits one thing: two delays pushed by the same wobble at the same moment, so the two pushes sometimes add and sometimes cancel. One short formula then gave the depth at every speed to within about 2 cents.

**FSU, the panic button.** It sounds like it plays noise for as long as you hold it. To find out, we tried to predict each moment of the recording from what had come out a few echoes earlier. After the first few echoes nearly all of it could be predicted: 89 to 99.9%. With the echo time deliberately wrong, 1% or less. So **nothing new goes in after the start.** It's one short burst of noise, with the input shut and the feedback turned right up.

The last one is the most useful trick here: **work out what you'd see if you were wrong, then look for that.**

## 7. From numbers to sound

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

## 8. Score it, then listen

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

## 9. What we got wrong

- **The cables,** above. A check that can pass for the wrong reason is worse than none, because you stop looking.
- **Reading Dense too soon.** It keeps creeping for several seconds after it's moved. We waited one. All our first Dense times were wrong, and we only saw it because they didn't line up. **Find out how slow each knob is before you measure it.**
- **Calling it lopsided.** With only the left input used, the two sides looked very different. The manual says the left input is copied to the right when nothing is plugged in there. **Read the manual again after measuring.** It means more the second time.
- **Deciding FSU was the reverb ringing at its own pitch.** It fitted at one Size. At two smaller ones it didn't, so we asked for the recordings and tested it properly.
- **Clipping.** Loud settings were flattened by the interface. Those takes were thrown away and done again with the level down.

Still not known:
- the module's real wiring
- how it moves between dry and wet, as every take was fully wet
- why Size sometimes lands about 1.3 ms out, in 4 of 53 repeats
- whether any of this holds for a second Desmodus

## 10. Who did what

Gareth had the idea, owns the rack, moved every cable, set the switches, used the meter, and judged the sound. The code and the analysis were done by Claude, an AI, in two places at once:

- **Claude Code on his Mac** ran the captures, checked them and pushed the results.
- **Claude in the browser** wrote each module's file, read the results and wrote the DSP.

The two couldn't talk to each other, so this repo was how they passed things on. [`CLAUDE.md`](../CLAUDE.md) is the note one left for the other. It works for people too.

## 11. Using this

The code, measurements and notes are under the [MIT licence](../LICENSE). The spoken sentence in the test recordings is a computer voice that comes with macOS. It belongs to Apple, so our licence doesn't cover it. `Wash.h` lives in open-starter, which has its own licence, the AGPL.

If you measure a module, please say whose it is, make clear yours is your own work, and don't put the maker's name on what you release. If it isn't your module, ask first.
