"""Which Movie?  Hum a tune, get the film.  Runs only on your own machine.

    python3 app.py      then open http://localhost:8801
"""
import http.server, json, os, pickle, threading, time, sys
HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE); sys.path.insert(0, HERE)
import numpy as np, finder, hold, listen, songs
PORT = int(os.environ.get('PORT', 8801)); HOSTS = {f'localhost:{PORT}', f'127.0.0.1:{PORT}'}
INFO = {}; FIND = None; SIZE = {}


def load():
    global INFO, FIND, SIZE
    INFO, e = songs.load(); FIND = finder.Finder(e) if e else None; films = [v['movie'] for v in INFO.values()]
    SIZE = dict(songs=len(INFO), movies=len(set(films)), names=sorted(set(films), key=lambda m: -films.count(m))[:6])


load()
HUMS = {}; LOCK = threading.Lock(); MINE = 'data/my_hums.pkl'


def card(i, **k): return dict(id=i, movie=INFO[i]['movie'], song=INFO[i]['title'], **k)


def search(data):
    if not FIND: return dict(error='It knows no songs yet. Press \u201cFeed it a full song\u201d first.')
    p = listen.hum(listen.decode(data, 1)); voiced = int((~np.isnan(p)).sum())
    if voiced < 100 or (~np.isnan(hold.held(p))).sum() < 250: return dict(state='quiet', heard=voiced / 100)      # too little to name a tune
    hits, sure = FIND.name(p); hid = '%x' % time.time_ns(); HUMS[hid] = p
    for old in list(HUMS)[:-20]: HUMS.pop(old)
    line = [None if np.isnan(v) else round(float(v), 1) for v in p[::5]]
    return dict(state='sure' if sure else 'unsure', hum=hid, heard=voiced / 100, line=line, hits=[card(h['song'], at=h['at']) for h in hits[:10]])


class H(http.server.BaseHTTPRequestHandler):
    def send(self, code, data, kind='application/json'):
        if not isinstance(data, bytes): data = json.dumps(data).encode()
        self.send_response(code); self.send_header('Content-Type', kind); self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-store'); self.end_headers(); self.wfile.write(data)

    def do_GET(self):
        if self.headers.get('Host') not in HOSTS: return self.send(403, {'error': 'Not allowed.'})
        path, _, q = self.path.partition('?')
        if path == '/': return self.send(200, open('index.html', 'rb').read(), 'text/html; charset=utf-8')
        if path == '/about':
            return self.send(200, SIZE)
        if path == '/songs':
            from urllib.parse import parse_qs
            w = parse_qs(q).get('q', [''])[0].lower().split()
            return self.send(200, [card(i) for i, s in INFO.items() if w and all(x in (s['title'] + ' ' + s['movie']).lower() for x in w)][:12])
        self.send(404, {'error': 'Not found.'})

    def do_POST(self):
        if self.headers.get('Host') not in HOSTS or (self.headers.get('Origin') or '').replace('http://', '') not in HOSTS:
            return self.send(403, {'error': 'Not allowed.'})
        path, _, q = self.path.partition('?'); n = int(self.headers.get('Content-Length', 0))
        if n > (90_000_000 if path == '/learn' else 12_000_000): return self.send(413, {'error': 'That recording is too long.'})
        body = self.rfile.read(n)
        try:
            if path == '/find':
                with LOCK: return self.send(200, search(body))
            if path == '/learn':
                from urllib.parse import parse_qs
                a = parse_qs(q); t, m = (a.get(k, [''])[0].strip()[:80] for k in ('song', 'movie'))
                al = bool(a.get('album'))
                if not m or not (t or al): return self.send(400, {'error': 'Type the movie first.' if al else 'Type the song and the movie first.'})
                with LOCK:
                    try: parts = songs.learn_album(body, m) if al else None; secs = sum(p['secs'] for p in parts) if al else songs.learn(body, t, m)
                    except ValueError: return self.send(200, {'error': 'I heard less than 20 seconds. Play more of the song.'})
                    load()
                return self.send(200, {'secs': round(secs), 'parts': parts})
            if path == '/teach':
                b = json.loads(body)
                if b['hum'] not in HUMS or b['song'] not in INFO: return self.send(400, {'error': 'That recording is gone. Hum it again.'})
                with LOCK:
                    L = pickle.load(open(MINE, 'rb')) if os.path.exists(MINE) else []
                    L = [x for x in L if x[0] != b['hum']] + [(b['hum'], b['song'], HUMS[b['hum']])]
                    os.makedirs('data', exist_ok=True); pickle.dump(L, open(MINE + '.tmp', 'wb')); os.replace(MINE + '.tmp', MINE)
                return self.send(200, {'kept': len(L)})
        except ValueError:
            return self.send(200, {'state': 'quiet', 'heard': 0})
        self.send(404, {'error': 'Not found.'})

    def log_message(self, *a): pass


if __name__ == '__main__':
    print(f'{len(INFO)} songs ready at http://localhost:{PORT}', flush=True)
    http.server.ThreadingHTTPServer(('127.0.0.1', PORT), H).serve_forever()
