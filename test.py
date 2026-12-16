"""A fresh copy, checked end to end with tunes nobody owns: 12 old melodies become full 'songs' with chords and drums,
then each is hummed, whistled and sung as short 'tum tum', out of key and at another speed.  python3 test.py"""
import numpy as np, finder, listen
SR = 16000; rng = np.random.default_rng(7)
T = {'Ode to Joy': '4 4 5 7 7 5 4 2 0 0 2 4 4. 2- 2: 4 4 5 7 7 5 4 2 0 0 2 4 2. 0- 0:', 'Twinkle Twinkle': '0 0 7 7 9 9 7: 5 5 4 4 2 2 0: 7 7 5 5 4 4 2: 7 7 5 5 4 4 2:', 'Frere Jacques': '0 2 4 0 0 2 4 0 4 5 7: 4 5 7: 7- 9- 7- 5- 4 0 7- 9- 7- 5- 4 0',
     'Jingle Bells': '4 4 4: 4 4 4: 4 7 0. 2- 4: 4: 5 5 5. 5- 5 4 4 4- 4- 4 2 2 4 2: 7:', 'Auld Lang Syne': '-5 0. 0- 0 4 2. 0- 2 4 0. 0- 4 7 9: 9: 9 7. 4- 4 0 2. 0- 2 4 0. -3- -3 -5 0:', 'Greensleeves': '-3 0: 2 4. 5- 4 2: -1 -5. -3- -1 0: -3 -3. -4- -3 -1: -4 -8: -3 0: 2 4. 5- 4 2:',
     'Amazing Grace': '-5 0: 4- 0- 4: 2 0: -3 -5: -5 0: 4- 0- 4: 2 7: 7:', 'When the Saints': '0 4 5 7: 7: 0 4 5 7: 7: 0 4 5 7: 4: 0: 4: 2: 2:', 'London Bridge': '7. 9- 7 5 4 5 7: 2 4 5: 4 5 7: 7. 9- 7 5 4 5 7: 2: 7: 4 0:',
     'Fur Elise': '16- 15- 16- 15- 16- 11- 14- 12- 9: 0- 4- 9- 11: 4- 8- 11- 12: 4- 16- 15- 16- 15- 16- 11- 14- 12- 9:', 'Yankee Doodle': '0 0 2 4 0 4 2: 0 0 2 4 0: -1: 0 0 2 4 5 4 2 0 -1 -5 -3 -1 0: 0:', 'Scarborough Fair': '-3: -3 4: 4 -1. 0- -1 -3: -3: 4 7 9: 7 4 6 2 4: 4:'}


def line(s, beat, base):
    f = []
    for t in s.split(): m = {'-': .5, '.': 1.5, ':': 2}.get(t[-1], 1); f.append((base * 2 ** (int(t.rstrip('.:') if t[-1] != '-' else t[:-1]) / 12), int(m * beat * SR)))
    return f


def song(s, beat=.45, base=262):
    L, R = [], []
    for r in range(3):
        for i, (f, n) in enumerate(line(s, beat, base)):
            t = np.arange(n) / SR; e = np.exp(-2 * t) * np.clip(t / .01, 0, 1); v = e * sum(np.sin(2 * np.pi * f * h * t) / h for h in range(1, 7))
            c = .25 * e * sum(np.sin(2 * np.pi * 131 * 2 ** (k / 12) * t) for k in ((0, 4, 7), (5, 9, 12), (7, 11, 14))[i // 4 % 3]); d = rng.normal(0, .5, n) * np.exp(-40 * t)
            L.append(v + c * 1.4 + d); R.append(v + c * .6 + d)
    return listen.song(np.stack([np.concatenate(L), np.concatenate(R)], 1).astype(np.float32) * .1)


def voice(s, kind):
    x = []; beat = .45 * rng.uniform(.8, 1.25); key = 2 ** (rng.uniform(-5, 5) / 12); base = (1050 if kind == 'whistle' else 165) * key
    for f, n in line(s, beat, base):
        t = np.arange(n) / SR; f *= 2 ** (rng.normal(0, .25) / 12); ph = 2 * np.pi * np.cumsum(f * (1 + .006 * np.sin(2 * np.pi * 5.5 * t))) / SR
        on = (.4 if kind == 'tum' else .92) * n / SR; e = np.clip(t / .02, 0, 1) * np.clip((on - t) / .03, 0, 1); x.append(e * (np.sin(ph) if kind == 'whistle' else sum(np.sin(h * ph) / h for h in range(1, 9))))
    x = np.concatenate(x)[:14 * SR]; return (x * .2 + rng.normal(0, .004, len(x))).astype(np.float32)[:, None]


if __name__ == '__main__':
    F = finder.Finder([(k, *song(s)) for k, s in T.items()]); ok = 0; n = 0
    for kind in ('hum', 'whistle', 'tum'):
        miss = [k for k, s in T.items() if F.name(listen.hum(voice(s, kind)))[0][0]['song'] != k]; n += len(T); ok += len(T) - len(miss)
        print('%-8s %2d of %d named first%s' % (kind, len(T) - len(miss), len(T), ', missed: ' + ', '.join(miss) if miss else ''))
    raise SystemExit(0 if ok >= .9 * n else 1)
