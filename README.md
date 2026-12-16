# Which Movie?

You remember a tune but not the film. Hum it, whistle it, sing the words or go "tum tum tum", and the app names the film and the song. Any key, any speed.

It runs on your own machine. Your recording is never sent anywhere and the sound is thrown away after the search.

## Run it

You need Python 3.10 or newer, `ffmpeg` and a C compiler (`cc`).

```bash
pip install -r requirements.txt
python3 app.py
```

Open http://localhost:8801 in Chrome. It starts with no songs. Press **Feed it a full song** and give it a file you own, or let it listen to a browser tab while the song plays. It keeps the notes, not the sound.

## Zero-shot

It has never learned from anybody's humming. It knows songs, and five small laws decide everything else:

| Law | What it decides |
|---|---|
| `FOLD` | How far apart two notes are, whatever the octave |
| `FAIR` | What one matching note is worth. It adds up to exactly 0 over the octave, so random notes earn nothing |
| `PLUS` | Drop a path once it stops earning |
| `MAX` | Keep the better of two paths |
| `WIN` | Say "sure" only when the lead is at least twice the spread of the songs behind it |

The laws in [laws.h](laws.h) are **machine-authored**: integer program synthesis found them, nobody wrote them by hand. They have no branches and no tables. [check_laws.c](check_laws.c) compares each one with its plain definition on every possible input:

```bash
cc -O2 -fwrapv check_laws.c -o check && ./check
```

Everything around the laws (listening, loops, the web page) is ordinary code.

## How well it works

**On real people it is still weak.** We took 160 hums and whistles from 20 people it had never heard (MLEnd Hums and Whistles) and searched 1,293 tunes:

| | Right tune first |
|---|---|
| One 30-second clip of each song | 1 of 160 |
| About 12 recordings of each test song | 32 of 160 (20%) |

It said "sure" 22 times and was right 15 times. That test was sealed and run once, on an earlier version that did not hold short notes ("tum tum") or hear high whistles. On a separate practice set of 160 hums, holding short notes moved it from 45 to 49 right.

More music helps far more than anything else, so feed it full songs.

`python3 test.py` checks a fresh copy with 12 old melodies, each hummed, whistled and sung as "tum tum" by a made-up singer. It gets 36 of 36. That is a check that your copy works, not a measure of real singing.

## What it can't do

- A whisper, clapping or tapping has no notes, so it can't be searched.
- It only knows the songs you feed it.
- With fewer than ten songs it never says "sure".

## Files

`listen.py` turns sound into notes, `hold.py` holds short notes, `finder.c` and `finder.py` search, `songs.py` keeps the songs, `app.py` and `index.html` are the app.
