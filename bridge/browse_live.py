"""Browse-Ansicht: hält die sichtbare Trackliste von rekordbox bereit, solange am DDJ geblättert wird.
Ruht vollständig, wenn niemand blättert. Wiederholte Zeilen werden am Bildmuster erkannt (ohne Texterkennung)."""
import os, time, threading, difflib
import numpy as np
import browse_reader as B
OPEN_S = 12          # so lange bleibt die Ansicht nach der letzten Bewegung offen

class BrowseView:
    def __init__(self, state, lock, get_pid, lib, id_for, playlists):
        self.state, self.lock, self.get_pid, self.lib, self.id_for, self.playlists = state, lock, get_pid, lib, id_for, playlists
        self.ev = threading.Event(); self.rl = threading.RLock(); self.ocr = None; self.ende = False; self.until = 0; self.hot = 0; self.data = {}; self.seq = 0; self.deck = 1
        self.cache = []; self.geo = None; self.memo = {}; self.stats = {"ocr": 0, "teil": 0, "schnell": 0}
        with lock: state["browse"] = {"open": False, "deck": 1, "seq": 0}
    # ---- Auslöser (aus dem USB-Mitschnitt) ----
    def event(self, kind, val=0):
        now = time.time()
        if kind == "load":
            self.until = min(self.until, now + 0.5); self.ev.set(); return      # geladen: zurück zur Waveform
        if now > self.until:
            d = self.state["decks"]; p = [bool(x.get("playing")) for x in d]; t = [bool(x.get("track")) for x in d]
            # nie die Waveform des laufenden Decks verdecken; sonst das leere Deck, sonst das Nicht-Master-Deck
            self.deck = 2 if p[0] and not p[1] else 1 if p[1] and not p[0] else 2 if t[0] and not t[1] else 1 if t[1] and not t[0] else (2 if self.state.get("master") == 0 else 1)
        self.until = now + OPEN_S; self.hot = now + 0.5; self.ev.set()
    def publish(self, data=None):
        if data is not None and data != self.data: self.data = data; self.seq += 1
        with self.lock: self.state["browse"] = {"open": time.time() < self.until, "deck": self.deck, "seq": self.seq}
    # ---- Leser ----
    def run(self):
        import mss
        self.warm()      # Texterkennung vorab laden, damit die erste Drehung nicht wartet
        with mss.mss() as sct:
            while not self.ende:
                if time.time() >= self.until:
                    self.publish(); self.ev.wait(); self.ev.clear()
                    if time.time() >= self.until: continue
                self.publish()
                try:
                    if self.step(sct): self.hot = time.time() + 0.5
                except Exception as e: print("Browse:", repr(e), flush=True); time.sleep(0.5)
                # nach jeder Drehung eine halbe Sekunde dicht nachsehen (rekordbox reagiert etwas später), sonst nur gelegentlich
                self.ev.wait(0.01 if time.time() < self.hot else 0.35); self.ev.clear()
        self.ocr.stop()
    def stop(self): self.ende = True; self.ev.set()
    # ---- nur als Leser für die eigene Library ----
    def warm(self):
        with self.rl:
            if not getattr(self, "ocr", None): self.ocr = B.Ocr(); self.ocr.start()
    def look(self):
        """ein Blick auf die rekordbox-Liste -> sichtbare Zeilen"""
        import mss
        self.warm()
        with self.rl:
            pid = self.get_pid(); r = B.browser_rect(pid) if pid else None
            if not r: self.geo = None; return {"covered": True}
            if B.covered(pid, r):
                a = B.capture(pid); return self.read(a) if a is not None else {"covered": True}
            with mss.mss() as sct: s = sct.grab({"left": r[0], "top": r[1], "width": r[2], "height": r[3]})
            return self.read(np.frombuffer(s.bgra, np.uint8).reshape(s.height, s.width, 4)[..., 2::-1])
    def foto(self, text):
        """Fehlerbild nach error-pictures/ (nur lokal, die letzten 20)"""
        import glob; from PIL import Image
        pid = self.get_pid(); a = B.capture(pid) if pid else None
        if a is None: return
        d = os.path.join(B.HERE, "error-pictures"); os.makedirs(d, exist_ok=True); n = "".join(c if c.isalnum() else "-" for c in text)[:60]
        Image.fromarray(a).save(os.path.join(d, time.strftime("%m%d-%H%M%S-") + n + ".png"))
        for f in sorted(glob.glob(os.path.join(d, "*.png")))[:-20]: os.remove(f)
    def focus(self):
        """nur nachsehen, wo die Bedienung sitzt (ohne Texterkennung): tree, list, none"""
        pid = self.get_pid(); a = B.capture(pid) if pid else None
        if a is None: return "none"
        left = B.LEFT[0] or int(a.shape[1] * 0.2436)
        if B.tree_focus(a, left): return "tree"
        return "list" if B.bands(B.blue(a[:, left + 300:left + 1500].astype(int)), 0.4) else "none"
    def use(self, lib):
        """andere Titelsammlung zum Abgleich (Stick oder rekordbox-Sammlung)"""
        with self.rl: self.lib = lib; self.memo = {}; self.cache = []; self.geo = None
    def step(self, sct):
        pid = self.get_pid(); r = B.browser_rect(pid) if pid else None
        if not r or B.covered(pid, r): self.publish({"covered": True}); self.geo = None; return False
        s = sct.grab({"left": r[0], "top": r[1], "width": r[2], "height": r[3]})
        a = np.frombuffer(s.bgra, np.uint8).reshape(s.height, s.width, 4)[..., 2::-1]
        old = self.seq; self.publish(self.read(a)); return self.seq != old
    def read(self, a):
        d = self.fast(a)
        if d: return d
        from PIL import Image
        img = Image.fromarray(a); W = self.ocr.words(img); p = B.parse(img, W); self.stats["ocr"] += 1
        if p and p["tree_sel"] is None:          # kurze Namen wie „Likes“ übersieht die Texterkennung im großen Bild: markierte Baumzeile einzeln lesen
            more = B.read_mark(a, self.ocr)
            if more: p = B.parse(img, W + more) or p
        if not p: self.geo = None; return {"covered": False, "unknown": True}
        rows = [self.entry(x) for x in p["rows"]]
        if p["geo"] and rows: self.remember(a, p, rows)
        else: self.geo = None
        self.page = {"title": p["title"], "count": p["count"], "tree": self.tree(p["tree"]), "tree_sel": p["tree_sel"]}
        return self.pack(rows, p["sel"], p["focus"])
    def entry(self, x):
        k = (x["title"], x["bpm"], x["dur"], x["key"])
        if k not in self.memo: self.memo[k] = B.match(x, self.lib())
        e = self.memo[k]
        return {"id": self.id_for(e["dir"]) if e else 0, "title": e["title"] if e else x["title"], "artist": e["artist"] if e else x["artist"],
                "bpm": e["bpm"] if e else x["bpm"], "key": e["key"] if e else x["key"].replace("I", "1").replace("O", "0"), "loaded": x.get("loaded", False), "_dir": e["dir"] if e else None}
    def pack(self, rows, sel, focus):
        n = self.numbers(rows)
        g = self.geo; ys = g["ys"] if g else []; pitch = float(np.median(np.diff(ys))) if len(ys) > 1 else 42.0
        return dict(self.page, focus=focus, sel=sel, ry=[(y - g["hy"] - pitch) / pitch for y in ys[:len(rows)]], rows=[dict({k: v for k, v in r.items() if k[0] != "_"}, no=n[i]) for i, r in enumerate(rows)])
    def tree(self, t):
        names = {B.norm(n): n for n in self.playlists()}; xs = sorted(x["x"] for x in t); xs = [x for i, x in enumerate(xs) if not i or x - xs[i - 1] > 10]; out = []      # Einrückungsstufen: Sprünge über 10 Pixel
        dy = [b["y"] - a["y"] for a, b in zip(t, t[1:])]; pitch = min([d for d in dy if d > 20] or [42])
        for x in t:
            m = difflib.get_close_matches(B.norm(x["name"]), names, 1, 0.8)
            out.append({"name": names[m[0]] if m else x["name"], "level": sum(x["x"] >= v for v in xs) - 1, "pl": bool(m), "row": round((x["y"] - t[0]["y"]) / pitch)})      # row: echte Zeile, auch wenn dazwischen eine nicht gelesen wurde
        return out
    def numbers(self, rows):
        """Positionsnummern über die Reihenfolge der Playlist; None = unbekannt"""
        dirs = [r["_dir"] for r in rows]; best = None
        for name, order in self.playlists().items():
            if self.page["count"] and abs(len(order) - self.page["count"]) > 1: continue
            idx = {d: i for i, d in enumerate(order)}
            off = [idx[d] - i for i, d in enumerate(dirs) if d in idx]
            if off:
                o = max(set(off), key=off.count)
                if off.count(o) >= len(rows) * 0.7 and (best is None or B.norm(name) == B.norm(self.page["title"])): best = o
        return [best + i + 1 if best is not None else None for i in range(len(rows))]
    # ---- Schnellweg: bekannte Zeilen am Pixelmuster ----
    @staticmethod
    def ink(x): i = x.astype(np.int16); return (i[..., 0] > 140) | ((i[..., 1] > 160) & (i[..., 2] < i[..., 1] - 60))
    def sigs(self, a, g): return [np.packbits(self.ink(a[max(0, y - 14):max(0, y - 14) + 28, g["x0"]:g["x1"]])) for y in g["ys"]]
    def frame(self, a, g): return np.packbits(self.ink(a[g["hy"] - 60:g["hy"] + 14, g["x0"] - 320:g["x1"]])), np.packbits(self.ink(a[:, 60:g["left"] - 70]))
    def remember(self, a, p, rows):
        g = p["geo"]; g["ys"] = [r["y"] for r in p["rows"]]; f = self.frame(a, g)
        if not self.geo or self.geo["x0"] != g["x0"] or self.geo["x1"] != g["x1"] or len(self.cache) > 1500: self.cache = []
        for s, r in zip(self.sigs(a, g), rows):
            if not any(len(c[0]) == len(s) and self.diff(c[0], s) <= 6 for c in self.cache) and (r["id"] or len(r["title"]) > 2): self.cache.append((s, r))
        self.geo = g; self.geo["f"] = f
    @staticmethod
    def diff(x, y): return int(np.bitwise_count(x ^ y).sum())
    def fast(self, a):
        g = self.geo
        if not g or g["shape"] != a.shape: return None
        f = self.frame(a, g)
        if any(self.diff(x, y) > 60 for x, y in zip(f, g["f"])): return None
        S = self.sigs(a, g); rows = [None] * len(S); new = []
        for n, s in enumerate(S):
            # dieselbe Zeile: höchstens 25 Pixel Unterschied (markiert/unmarkiert), andere Tracks: mehrere Hundert
            c = min(((self.diff(c[0], s), i) for i, c in enumerate(self.cache) if len(c[0]) == len(s)), default=(99, 0))
            if c[0] <= 40: rows[n] = self.cache[c[1]][1]
            elif np.bitwise_count(s).sum() < 15: return None       # leere Zeile: Liste ist kürzer geworden
            else: new.append(n)
        if new:
            for n, x in zip(new, B.read_rows(a, g, [g["ys"][n] for n in new], self.ocr)):
                rows[n] = self.entry(x)
                if not rows[n]["id"] and not x["title"]: return None
                if rows[n]["id"] or len(x["title"]) > 2: self.cache.append((S[n], rows[n]))
        self.stats["teil" if new else "schnell"] += 1
        for n, y in enumerate(g["ys"]):
            z = a[max(0, y - 14):y + 14, g["x0"]:g["x1"]]; rows[n] = dict(rows[n], loaded=bool(((z[..., 1] > 200) & (z[..., 0] < 60) & (z[..., 2] < 60)).mean() > 0.004))
        sel, focus = B.selection(a, g); return self.pack(rows, sel, focus)
