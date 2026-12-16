"""The songs the app knows: only the ones you feed it.  The sound is thrown away, only the notes are kept, in data/ on your machine."""
import os, pickle, re, subprocess, numpy as np, listen
FULL = 'data/songs.pkl'


def base(t): return re.sub(r'[\W_]', '', re.sub(r'\(.*?\)|\[.*?\]', '', t.lower())) or t.lower()
def known(): return pickle.load(open(FULL, 'rb')) if os.path.exists(FULL) else []
def keep(L): os.makedirs('data', exist_ok=True); pickle.dump(L, open(FULL + '.tmp', 'wb')); os.replace(FULL + '.tmp', FULL)
def windows(n, w, size=600, hop=400):      # a full song becomes overlapping one-minute stretches
    return [(n[a:a + size], w[a:a + size]) for a in range(0, max(1, len(n) - size + hop), hop) if len(n[a:a + size]) >= 80]


def decode(data):
    p = subprocess.run(['ffmpeg', '-v', 'error', '-i', 'pipe:0', '-t', '3600', '-vn', '-f', 'f32le', '-ac', '2', '-ar', '16000', 'pipe:1'], input=data, capture_output=True)
    x = np.frombuffer(p.stdout, np.float32)
    if len(x) < 32000 * 20: raise ValueError('too short')
    return x[:len(x) // 2 * 2].reshape(-1, 2)


def notes(x, step=listen.SR * 120):      # two minutes at a time, so an hour of music fits in memory
    P = [listen.song(x[a:a + step]) for a in range(0, len(x), step) if len(x[a:a + step]) > listen.SR]
    return np.concatenate([p[0] for p in P]), np.concatenate([p[1] for p in P])


def learn(data, title, film):
    x = decode(data); n, w = notes(x)
    keep([r for r in known() if (r['title'], r['film']) != (title, film)] + [dict(title=title, film=film, n=n, w=w, secs=len(x) / 16000)]); return len(x) / 16000


def learn_album(data, film):
    """One long recording, cut into songs at its silences."""
    x = decode(data); n, w = notes(x); m = x.mean(1); R = np.array([np.sqrt(np.mean(m[a:a + 1600] ** 2)) for a in range(0, len(m) - 1600, 1600)])
    low = R < .03 * np.median(R[R > 0]); cut = [0]; t = 0
    while t < len(low):
        u = t
        while u < len(low) and low[u]: u += 1
        if u - t >= 4 and (t + u) // 2 - cut[-1] >= 300: cut.append((t + u) // 2)
        t = max(u, t + 1)
    cut = [c for c in cut if len(n) - c >= 200] + [len(n)]; L = known(); had = sum(r['film'] == film for r in L)
    new = [dict(title='Song %d' % (i + 1 + had), film=film, n=n[a:b], w=w[a:b], secs=(b - a) / 10) for i, (a, b) in enumerate(zip(cut, cut[1:]))]
    keep(L + new); return [dict(title=r['title'], secs=round(r['secs'])) for r in new]


def load():
    C, E = {}, []
    for r in known():
        k = r['film'] + '|' + base(r['title']); C[k] = dict(id=k, movie=r['film'], title=r['title'], secs=round(r['secs'])); E += [(k, n, w) for n, w in windows(r['n'], r['w'])]
    return C, E
