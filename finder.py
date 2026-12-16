"""Zero-shot finder: it knows songs, it has never learned from a hum.  The laws are in laws.h, the loops in finder.c."""
import ctypes as C, hashlib, os, subprocess, numpy as np, listen, hold
HERE = os.path.dirname(os.path.abspath(__file__))
TEMPOS = [2 ** (k / 8) for k in range(-5, 6)]          # hummed from 0.65 to 1.54 times the real speed
P = lambda a: a.ctypes.data_as(C.c_void_p)


class Hit(C.Structure): _fields_ = [(k, C.c_int32) for k in ('song', 'key', 'off', 'tempo', 'score', 'fine')]


def lib():
    tag = hashlib.md5((open(HERE + '/finder.c').read() + open(HERE + '/laws.h').read()).encode()).hexdigest()[:10]
    so = f'{HERE}/data/finder_{tag}.so'; os.makedirs(HERE + '/data', exist_ok=True)
    if not os.path.exists(so): subprocess.run(['cc', '-O3', '-fwrapv', '-shared', '-fPIC', '-pthread', '-I', HERE, '-o', so, HERE + '/finder.c'], check=True)
    L = C.CDLL(so); L.win.restype = C.c_int32; return L


class Finder:
    """entries: list of (song key, notes, weights); one song may have many recordings"""
    def __init__(s, entries):
        s.key = [e[0] for e in entries]; s.lib = lib()
        s.n = np.concatenate([np.where(e[1] < 0, 0, e[1] % 64) for e in entries]).astype(np.uint8)
        s.w = np.concatenate([np.where(e[1] < 0, 0, e[2]) for e in entries]).astype(np.uint8)
        s.start = np.cumsum([0] + [len(e[1]) for e in entries]).astype(np.int32)

    def scan(s, p):
        hs = [listen.frames(p, t) for t in TEMPOS]; st = np.cumsum([0] + [len(h) for h in hs]).astype(np.int32)
        h = np.concatenate(hs).astype(np.int16); h = np.where(h == -999, -999, h % 64 + 64).astype(np.int16)
        H = (Hit * len(s.key))(); s.lib.scan(P(s.n), P(s.w), P(s.start), len(s.key), P(h), P(st), len(hs), H)
        return h, st, H, np.frombuffer(H, np.int32).reshape(-1, 6)[:, 4]

    def one(s, p, top=500):
        """What a song gives the hum, less what it gives the same hum upside down, backwards, and both."""
        V = [s.scan(x) for x in (p, -p, p[::-1], -p[::-1])]; F = []
        o = np.argsort(-(3 * V[0][3].astype(np.int64) - V[1][3] - V[2][3] - V[3][3]))[:top]
        for h, st, H, _ in V:
            G = (Hit * len(o))(*[H[i] for i in o]); s.lib.refine(P(s.n), P(s.w), P(s.start), P(h), P(st), G, len(o)); F.append(np.frombuffer(G, np.int32).reshape(-1, 6).copy())
        best = {}
        for a, f in zip(F[0], (3 * F[0][:, 5].astype(np.int64) - F[1][:, 5] - F[2][:, 5] - F[3][:, 5]) // 3):
            k = s.key[a[0]]
            if k not in best or f > best[k][0]: best[k] = (int(f), max(0, int(a[2]) / 10), TEMPOS[a[3]])
        return best

    def name(s, p):
        """Read the recording twice, as sung and with every short note held, and add up what both say."""
        R = [s.one(q) for q in (p, hold.held(p))]; low = [min(v[0] for v in r.values()) for r in R]
        o = sorted(((sum(r[k][0] if k in r else l for r, l in zip(R, low)), k) for k in {k for r in R for k in r}), reverse=True)
        v = [x[0] // 2 for x in o] + [0] * 10; a, b = (v[0] - v[1]) >> 3, (v[1] - v[9]) >> 3; out = []
        for f, k in o: _, at, tempo = max(r[k] for r in R if k in r); out.append(dict(song=k, score=f, at=at, tempo=tempo))
        return out, len(o) > 9 and bool(s.lib.win(C.c_int32((max(0, min(a, 32767)) << 16) | max(0, min(b, 16383)))))
