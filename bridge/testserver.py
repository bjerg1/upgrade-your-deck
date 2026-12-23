"""Anzeige-Test auf Port 8799, ohne rekordbox und DDJ (Stick wird nur gelesen): /neu.html?deck=1
/ev/<turn|load|back|view>/<n> wie am DDJ   /set/layer/3/2  /set/load/1/Titel  /set/err/1/Text  /set/clear/1  /set/track/3/<n>  /set/play/1/1  /set/loop/1/4  /set/pos/1/60  /set/usb/1/0  /set/ok/0  /set/master/2"""
import threading, time, urllib.parse, tempfile, os, rkbx_live as R, library_view as V
from http.server import ThreadingHTTPServer
R.UI.datei = os.path.join(tempfile.gettempdir(), "anzeige-test.json")
for d in R.grid_index.sticks(): R.load_stick_meta(d)
n = max((x for x in R.NODES if x["id"] != -1 and not x["folder"]), key=lambda x: len(x["dirs"]))["dirs"]; S = R.STATE; ohne = lambda d: not any(c["hot"] for c in R.cues(R.tags(d + "/ANLZ0000.EXT")))
mit = [d for x in R.NODES for d in x["dirs"] if os.path.exists(d + "/ANLZ0000.EXT") and not ohne(d)][:40]; alle = list(dict.fromkeys(mit + n))
P = [True, True, False, False]; U4 = [True] * 4; Q = [60.0, 60.3, 120.0, 30.0]; LP = [None] * 4; TR = [R.id_for(alle[i]) for i in (0, 4, 8, 45)]; B = [R.track_json(t)["bpm100"][50] / 100 for t in TR]; ZIEL = 140.0; DRIFT = 1.0; ALT = [None] * 4
def takt(i):
    """Deck auf den nächsten Taktanfang des Masters legen"""
    g = lambda k: (lambda j: [m / 1000 for m, b in zip(j["beat_ms"], j["beats"]) if b == 1])(R.track_json(TR[k]))
    a, b = g(1), g(i); n = max(x for x, m in enumerate(a) if m <= Q[1]); f = (Q[1] - a[n]) / (a[n + 1] - a[n]); k = min(range(len(b) - 2), key=lambda x: abs(b[x] - Q[i])); Q[i] = b[k] + f * (b[k + 1] - b[k])
S.update(connected=True, master=1)
STUFE = 0.0213; RAST = [(0, 0, 0)] * 4
def keep():
    l = time.time()
    while True:
        now = time.time()
        for i in range(4):
            if P[i]: Q[i] += (now - l) * ZIEL / B[i] * (1 if i == 1 else DRIFT)
            if LP[i] and Q[i] >= LP[i][1]: Q[i] -= LP[i][1] - LP[i][0]
        l = now
        for i in range(4):      # wie rekordbox: Position kommt stufenweise (je Deck versetzt) und in ganzen ms
            n = int((now + i * .0057) / STUFE)
            if n != RAST[i][0] or not P[i]: RAST[i] = (n, round(Q[i], 3), now)
        with R.LOCK:
            S["decks"] = [{"time": RAST[i][1], "stamp": RAST[i][2], "track": TR[i], "title": (R.TRACKS.get(TR[i]) or {}).get("Title"), "artist": (R.TRACKS.get(TR[i]) or {}).get("ArtistName"), "playing": P[i], "rate": ZIEL / B[i], **({"tempo": ZIEL / B[i], "obpm": B[i]} if TR[i] else {})} for i in range(4)]
            neu = [{"bpm": ZIEL if TR[i] else 0, "pct": round((ZIEL / B[i] - 1) * 100, 2), "range": "WIDE" if abs(ZIEL / B[i] - 1) > .16 else "16" if abs(ZIEL / B[i] - 1) > .1 else "10" if abs(ZIEL / B[i] - 1) > .06 else "6", "loop": LP[i], "pos": RAST[i][1], "dur": 215.0, "t": now if U4[i] else 0} for i in range(4)]; S["decks_usb"] = [neu[i] if i + 1 in S["layer"] else S["decks_usb"][i] for i in range(4)]; S["t"] = now      # wie am Gerät: Daten nur für die gewählten Decks
        time.sleep(.01)
class Ld:
    busy = False; sent = False; last = 0
    def prepare(s): pass
    def start(s, d, k, done):
        def lauf(): time.sleep(1.2); TR[k - 1] = R.id_for(d); B[k - 1] = R.track_json(TR[k - 1])["bpm100"][50] / 100; Q[k - 1] = 0; LP[k - 1] = None; done(True, "geladen")
        threading.Thread(target=lauf, daemon=True).start()
    port = type("P", (), {"steps": lambda s, n: None, "forward": lambda s: None, "load": lambda s, d: None})()
    quelle = staticmethod(lambda n: "ok")
    W = {"focus": "tree", "title": "SoundCloud", "count": None, "sel": None, "rows": [], "tree": [{"name": a, "level": b, "pl": False} for a, b in (("SoundCloud", 0), ("Likes", 1), ("Playlists", 1))], "tree_sel": 1}
    def look(s): return dict(s.W)
    def to_tree(s, n): return dict(s.W)
V.OPEN_S = 9999
R.BV = lib = V.Library(S, R.LOCK, R.LibCtx, Ld())
threading.Thread(target=lib.run, daemon=True).start(); threading.Thread(target=keep, daemon=True).start()
class H(R.H):
    def do_GET(self):
        if self.path.startswith("/ev/"):
            k, v = self.path.split("/")[2:4]
            if k == "mode": R.UI.wechseln()
            elif not R.UI.knob(k, int(v)): lib.event(k, int(v))
            return self.send_json({"ok": 1})
        if not self.path.startswith("/set/"): return super().do_GET()
        k, *a = [urllib.parse.unquote(x) for x in self.path.split("/")[2:]]; i = int(float(a[0])) - 1
        if k == "layer": S["layer"] = [int(a[0]), int(a[1])]
        if k == "load": R.LibCtx.loading(i + 1, a[1])
        if k == "err": R.LibCtx.loading(i + 1, err=a[1])
        if k == "clear": R.LibCtx.loading(i + 1)
        if k == "track":
            j = int(a[1]); TR[i] = R.id_for(alle[j]) if j >= 0 else 0; P[i] = P[i] and j >= 0
            if j >= 0: B[i] = R.track_json(TR[i])["bpm100"][50] / 100
        if k == "takt": takt(i)
        if k == "ziel": globals()["ZIEL"] = float(a[0])
        if k == "play": P[i] = a[1] == "1"
        if k == "pos": Q[i] = float(a[1])
        if k == "loop": g = R.track_json(TR[i])["beat_ms"]; b = next(x for x, m in enumerate(g) if m / 1000 > Q[i]); LP[i] = [g[b] / 1000, g[b + int(a[1])] / 1000] if int(a[1]) else None
        if k == "usb": U4[i] = a[1] == "1"
        if k == "ok": S.update(connected=a[0] == "1", error=None if a[0] == "1" else "rekordbox is not running")
        if k == "master": S["master"] = i
        return self.send_json({"ok": 1})
ThreadingHTTPServer(("127.0.0.1", 8799), H).serve_forever()
