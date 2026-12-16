# Which Movie?

You remember a tune but not the film. Hum it, whistle it, sing the words or go "tum tum tum", and the app names the film and the song. Any key, any speed.

It runs on your own machine. Your recording is never sent anywhere and the sound is thrown away after the search.

## Give it full songs

It can only find a part of a song it has heard, so this matters more than anything else.

| Test | With 30-second clips | With the full song |
|---|---|---|
| 13 parts of one song, the real singer with the music, searched among 151 tunes | 2 of 13 named first | **8 of 13 named first** |
| The author's hum of another song | 64th place | **1st place**, after hearing 97 seconds of it |
| 12 old melodies, hummed, whistled and sung as "tum tum" by a made-up singer, searched among the 12 | not tested | **36 of 36 named first** |

It is not perfect, even then. Of 7 hums by the author of songs fed this way, 5 came first.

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

## Strangers' humming

This is the hard test, and it is still weak here. We took 160 hums and whistles from 20 people it had never heard (MLEnd Hums and Whistles) and searched 1,293 tunes. All the music was clips of about 30 seconds, never a full song:

| | Right tune first |
|---|---|
| One clip of each song | 1 of 160 |
| About 12 recordings of each test song | 32 of 160 (20%) |

It said "sure" 22 times and was right 15 times. That test was sealed and run once, on an earlier version that did not hold short notes ("tum tum") or hear high whistles. On a separate practice set of 160 hums, holding short notes moved it from 45 to 49 right. Strangers' hums have not been tested against full songs yet.

`python3 test.py` repeats the 36 of 36 test on your own copy.

## What it can't do

- A whisper, clapping or tapping has no notes, so it can't be searched.
- It only knows the songs you feed it.
- With fewer than ten songs it never says "sure".

## Files

`listen.py` turns sound into notes, `hold.py` holds short notes, `finder.c` and `finder.py` search, `songs.py` keeps the songs, `app.py` and `index.html` are the app.
