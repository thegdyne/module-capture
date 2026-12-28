# How to capture a module

Every step, what to type and what you should see. If you have an AI helping, it reads this too, and you can stay on the [front page](../README.md).

You type everything in the `module-capture` folder. Allow an afternoon for the first one. Most of that is setting up, which you do once.

## Once: set up your rig

### 1. Install it

```
git clone https://github.com/thegdyne/module-capture
cd module-capture
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python tests/pretend.py
```

**You should see** `Everything worked on the pretend rig.` That took about a minute, with nothing plugged in. When you open a new terminal later, do the `cd` and `source` lines again.

### 2. Put Blackbird on a card

Blackbird lets a computer set the Workshop Computer's voltages. It's by Dune Desormeaux, and it's free.

1. Download [`blackbird.1.2.release.uf2`](https://github.com/TomWhitwell/Workshop_Computer/tree/main/releases/41_blackbird/UF2), or a newer one.
2. Put a blank card in the Workshop Computer. Whatever is on the card gets replaced.
3. Connect its front USB to your computer and turn the rack on.
4. Pull off the big knob. There's a small button under it, on the right. Hold that, tap the reset button down by the card slot, and let go.
5. A drive appears on your computer. Drag the `.uf2` file onto it. The drive vanishes by itself, which means it worked.

### 3. Pick your audio interface

```
python rig.py sound
python rig.py sound "M6"
```

The first line lists what's there. The second is only an example: use your own interface's name exactly as it's shown, which may be shorter than what's printed on the box.

### 4. Measure its delay

Sound takes a moment to get out of the computer and back. Turn your speakers off. Run **one cable from an output straight to an input**, with no module, and give their numbers. This is output 3 to input 5:

```
python rig.py delay 3 5
```

**You should see** five nearly identical times, then `Saved`. If it says the click didn't come back, it's the wrong socket or the input is turned down.

### 5. Correct the voltages

Unplug everything from the output it names, and plug in one patch cable. Put your multimeter on DC volts, with the red probe on the tip of the cable's free end and the black probe on the sleeve. It sets four voltages, and you type what the meter says each time.

```
python rig.py meter cv1
python rig.py meter cv2
python rig.py meter audio1
python rig.py meter audio2
```

**You should see** `Saved. It was up to 60 mV out`, or something near. Only do the outputs you'll use: one for each knob.

## For each module

### 6. Find out what it can take

Look in the manual for **the voltage range of its CV inputs**, often 0 to 5 V. The tool never sends anything outside the range you give it, so get this right.

While you're there, check whether the voltage **adds to the knob**. If it does, a knob you're driving starts fully left.

### 7. Write its file

```
cp modules/starter.json modules/my-delay.json
```

Open it and change it for your module:

| Part | What goes in it |
|---|---|
| `volts` | The lowest and highest voltage allowed |
| `patch` | Each knob you'll drive, which output drives it, and the name on its jack |
| `audio` | Interface output and inputs, by number, and which jacks they go to. If the sound comes back through an output module, `through` gives the way in and the way out of it for each side, such as `[["Xport IN 1", "Xport OUT 1"], ["Xport IN 2", "Xport OUT 2"]]` |
| `hands` | Where you put every other knob and switch yourself |
| `home` | The setting everything else is compared with. Every knob in `patch` needs one |
| `quiet` | The setting that makes it fall silent. Turn feedback right down here |
| `checks` | What each cable has to do, to prove it's in the right place |
| `plan` | What to measure: a knob, how many steps, which sound, how many seconds |

**For `sound`,** choose the one that shows what you're after:

| Sound | What it shows |
|---|---|
| `click` | When each echo arrives, how loud, and which way up |
| `sweep` | What a tone control does, from 20 Hz to 20 kHz |
| `tone` | How far and how fast the pitch moves |
| `note` | What notes come back, for a shimmer or a distortion |
| `tick` | A much shorter click. Use it when the highs matter, as `click` has little above 1.2 kHz |
| `slow` | A long sweep, from 20 Hz to 20 kHz. The best one for a spring or anything noisy. What a perfect click would have done is worked out from it, and saved in `results/clicks/` |
| `held` | One pitch for 2 seconds, then how it dies away |

**For a check's `kind`,** choose the change that only the right cable could cause. `a` and `b` are the two settings to compare, and `least` is how big the change must be:

| Kind | The knob has to | In |
|---|---|---|
| `moves` | Move the first echo | ms |
| `longer` | Make the tail louder, 2 to 4 seconds in | dB |
| `louder` | Make it louder | dB |
| `duller` | Take off the highs | dB |
| `wobbles` | Move the pitch further | cents |
| `quicker` | Make the wobble faster | Hz |
| `differs` | Change the sound more than two identical takes differ. Only if nothing else fits | % |

**Three rules for the plan**
- Change **one knob at a time** from home.
- Put a `home` group at the start, middle and end. If they don't match, something moved.
- **Find out how slow each knob is first.** Some keep creeping for seconds after they're moved. Give those a `"wait"` in seconds.

**If it hums, breaks up when it's hit hard, or howls,** plug it in as in step 8, then run `python first.py my-spring` before filling in `checks` and `plan`. It takes about 10 minutes, and says how much it hums, how loud it can be played, and where the feedback howls if you name that knob in `howls`. Before that, `python rig.py loud 3` measures how many volts output 3 of your interface can give. It needs your multimeter, on AC volts. Then you can use these:

| In the file | What it does |
|---|---|
| `"quiet_db": -58` | How quiet it must be before each take. Only the figure `first.py` gives. Without it, -75 |
| `"levels": [-30, -20, -10]` | In a line of the plan: the same sound at each loudness, in dB under the loudest your interface can go |
| `"hz": [200, 1000]` | In a line of the plan. For `held`, which pitches. For `slow`, where the sweep starts |
| `"times": 8` | In a line of the plan: play it 8 times and average them, to get under the hum. Each one is kept, and it says how alike they were |
| `"between": [0, 2]` | In a line of the plan: only that part of the knob's volts |
| `"stop": "howl"` | In a line of the plan: go no higher once it howls |
| `"stop": "clip"` | In a line of the plan: go no louder once your interface is overloaded. Leave that last take out of any sums |
| `"say": "Tap it"` | In a line of the plan: something for your hands. It's shown as the recording starts, and only done when you ask for the group by name |

[`desmodus-versio.json`](../modules/desmodus-versio.json) is a full one to look at.

### 8. Plug it in

```
python capture.py patch my-delay
```

That lists every cable, one to a line, and where every knob goes. Take the sound back through your output module, so it doesn't clip. Turn **48 V off** on the interface, and use inputs with no gain knob if it has them, as a knob that gets nudged spoils everything after it.

**Turn your speakers off.** Feedback howls.

### 9. Run it

```
caffeinate -i python capture.py run my-delay
```

`caffeinate -i` stops a Mac going to sleep. Leave it out on Linux.

**You should see** every cable pass, then a line for each take:

```
Checking the cables
  time       works  (first echo moved 300 ms)
All the cables work. Measuring, 13 takes
```

| If it says | Then |
|---|---|
| `NOT WORKING` | First check the sound cables, both into the module and back. Then that knob's cable, and that the knob is where `patch` says. It stops before measuring |
| `no sound is coming back` | Check the cable into the module, then the ones back, and that the module is on and fully wet |
| One `works` and another doesn't | Don't trust either until they all pass |
| `sends nothing at all` | Give your terminal permission to use the microphone, in System Settings, and restart it |
| `won't go quiet` | The feedback is still up. Check the knobs, and `quiet` in the file |
| `can't find the Workshop Computer` | Check the rack is on, the USB is in and the card is Blackbird |
| `CLIPPED` | Too loud. Bring the level down and run it again |

**Never loosen a check to make it pass.** We've been caught by a check that was too easy. It's [in the story](DESMODUS.md#what-we-got-wrong).

### 10. Look at what came back

The last line should say nothing clipped, everything started from quiet, and the home takes are 99% alike or better.

The numbers are in `results/my-delay.json`, and the recordings are in `takes/my-delay/`. Listen to a few. To do one group again:

```
python capture.py run my-delay time
```

## Turn it into sound

This part has no recipe. It's where an AI, or knowing some DSP, comes in. What worked for us:

1. **Ask what each number says about the inside.** Turning our Size knob moved the first echo twice as far as it changed the gap between the later ones, so sound had to go through two delays.
2. **Work out what you'd see if you were wrong, then look for it.** It's easy to find a story that fits.
3. **Copy what you measured.** A table of measurements with straight lines between them is fine. You don't need the maker's formula.
4. **Play the same sounds through yours** and compare, in dB and milliseconds. [`model/score.py`](../model/score.py) is ours. It's written for one module, so copy the idea.
5. **Listen without knowing which is which.** Half right is what guessing gives.

To see ours work, with only a computer and a C++ compiler:

```
git clone https://github.com/thegdyne/open-starter ../open-starter
python model/score.py
```

## With a different setup

- **Another way of sending voltages,** such as a DC coupled interface or a MIDI to CV module: write your own version of `Blackbird` in [`capture.py`](../capture.py), and of the line in `turn` that sets a voltage.
- **Windows:** the USB part would need rewriting.
- **Knobs with no CV input:** set them by hand and run the whole thing once for each position. Slow, but it works.
- **Filters, distortions, oscillators:** add a sound to `sound` and a measurement to `numbers`, both in `capture.py`.
