"""Eigene Library auf beiden Deck-Monitoren. Drehen = blättern, Knopf = öffnen bzw. auf die gedrückte Seite laden, BACK = eine Ebene zurück, VIEW = auf/zu.
Beide BROWSE-Knöpfe und beide BACK-Tasten des DDJ senden dieselbe Nachricht (gemessen 19.12.), nur das Drücken nennt das Deck: deshalb zeigen beide Monitore dieselbe Ansicht.
Quelle USB1: eigene Stick-Daten, rekordbox wird nur zum Laden angesprochen. Andere Quellen (SoundCloud …): Ordner bedient die Bridge in rekordbox; Tracklisten liest sie im Hintergrund vollständig ein (LISTEN, auch auf Platte),
geblättert wird dann nur im eigenen Speicher. rekordbox kommt erst beim Laden wieder dran."""
import threading, time, os, json, difflib, importlib, ddj_usb
importlib.reload(ddj_usb)      # Auswertung des USB-Mitschnitts ohne Neustart der Brücke erneuern
import quellen
importlib.reload(quellen)
PAUSE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "library-pause.txt")      # vorhanden: rekordbox-Liste anzeigen wie bisher, Library und Lader ruhen
OPEN_S = 30; ROWS = 12
MENU = [("USB1", "usb"), ("SoundCloud", "soundcloud"), ("Spotify", "spotify"), ("Beatport", "beatport"), ("Beatsource", "beatsource"), ("TIDAL", "tidal"), ("rekordbox Collection", "sammlung"), ("rekordbox Playlists", "playlists")]      # iTunes fehlt absichtlich (Sperrfenster)
NAME = {k: n for n, k in MENU}
SETUP = ("Settings", "einstellungen")      # nur mit der neuen Oberfläche, letzter Eintrag unter den Quellen
LFILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "listen-cache.json")
import browse_reader
norm = browse_reader.norm
from sammlung import CAM      # Tonart einheitlich als 9A statt Em

class Library:
    def __init__(self, state, lock, ctx, loader):
        self.state, self.lock, self.ctx, self.loader = state, lock, ctx, loader
        self.mx = threading.RLock(); self.ev = threading.Event(); self.ende = False
        self.pause = os.path.exists(PAUSE); self.until = 0; self.seq = 0; self._data = {}; self.msg = None; self.msg_end = 0; self.quiet = 0
        self.path = [[0, 0]]       # Ordner-Ebenen: [Ordner-ID, markierter Eintrag]
        self.lst = None            # offene Playlist: [Knoten, Markierung, oberste Zeile]
        self.menu = False; self.msel = 0; self.src = "usb"
        self.rv = None; self.rq = []; self.rev = threading.Event(); self.rbusy = False      # fremde Quelle: letzte Ansicht, Befehle
        self.auf = (0, 0)          # Drehung, die die Library geöffnet hat: (Beginn, letzter Klick)
        self.ziel = None           # fremde Quelle: Zeile, auf der rekordbox nach dem Drehen stehen muss
        self.rl = None             # geöffnete fremde Liste: {key, title, count, rows, sel, top, pos}
        try: self.listen = json.load(open(LFILE, encoding="utf-8"))
        except Exception: self.listen = {}
        with lock: state["browse"] = {"open": False, "deck": 0, "seq": 0}
    @property
    def data(self): return self.reader.data if self.pause else self._data
    # ---- Daten ----
    def kids(self): return [n for n in self.ctx.nodes() if n["parent"] == self.path[-1][0]]
    def rows(self, dirs, top=0):
        on = self.ctx.loaded(); out = []
        for i, d in enumerate(dirs[top:top + ROWS]):
            m = self.ctx.meta(d); t = self.ctx.id_for(d)
            out.append({"id": t, "title": m.get("Title") or "?", "artist": m.get("ArtistName") or "", "bpm": m.get("_bpm") or 0, "key": m.get("KeyName") or "", "loaded": t in on, "no": top + i + 1})
        return out
    def view(self):
        if self.menu:
            return {"lib": True, "focus": "tree", "title": "SOURCE", "count": None, "sel": None, "tree": [{"name": n, "level": 0, "pl": False, "n": ""} for n, _ in self.entries()], "tree_sel": self.msel, "rows": [], "msg": self.msg}
        if self.rl:
            l = self.rl; on = self.ctx.loaded(); out = []
            for i, r in enumerate(l["rows"][l["top"]:l["top"] + ROWS]):
                t = self.ctx.id_for(r["_dir"]) if r and r.get("_dir") else 0; m = self.ctx.info(r["_dir"]) if t else {}
                out.append({"id": t, "title": m.get("Title") or (r["title"] if r else "…"), "artist": m.get("ArtistName") or (r["artist"] if r else ""), "bpm": m.get("_bpm") or (r["bpm"] if r else ""), "key": m.get("KeyName") or (CAM.get(r["key"], r["key"]) if r else ""),
                            "loaded": bool(t and t in on), "no": l["top"] + i + 1})
            return {"lib": True, "src": NAME[self.src], "focus": "list", "title": l["title"], "count": l["count"], "sel": l["sel"] - l["top"], "rows": out, "msg": self.msg}
        if self.src != "usb":
            v = self.rv or {"wait": True}
            t = [dict(x, n="") for x in v.get("tree") or []]
            return {"lib": True, "src": NAME[self.src], "focus": "list" if v.get("focus") == "list" else "tree", "title": (v.get("title") or NAME[self.src]) if v.get("focus") == "list" else NAME[self.src], "count": v.get("count"), "sel": v.get("sel"),
                    "tree": t, "tree_sel": v.get("tree_sel"), "rows": v.get("rows") or [], "covered": bool(v.get("covered")), "unknown": bool(v.get("unknown")) and not t, "wait": bool(v.get("wait")), "msg": self.msg}
        if self.lst:
            n, sel, top = self.lst
            return {"lib": True, "focus": "list", "title": n["name"], "count": len(n["dirs"]), "sel": sel - top if n["dirs"] else None, "rows": self.rows(n["dirs"], top), "msg": self.msg}
        k = self.kids(); s = self.path[-1][1]; cur = k[s] if k else None
        name = next((n["name"] for n in self.ctx.nodes() if n["id"] == self.path[-1][0]), "PLAYLIST")
        return {"lib": True, "focus": "tree", "title": name, "count": None, "sel": None, "tree": [{"name": n["name"], "level": 0, "pl": not n["folder"], "n": len(n["dirs"])} for n in k],
                "tree_sel": s if k else None, "rows": self.rows(cur["dirs"]) if cur else [], "msg": self.msg}
    def publish(self):
        with self.mx:
            d = self.view()
            if d != self._data: self._data = d; self.seq += 1
            with self.lock: self.state["browse"] = {"open": time.time() < self.until, "deck": 0, "seq": self.seq}      # deck 0 = beide Monitore
    def say(self, text, kind="info", secs=4):
        with self.mx: self.msg = {"text": text, "kind": kind}; self.msg_end = time.time() + secs
        self.ev.set()
    # ---- Bedienung ----
    def event(self, kind, val=0):
        if self.pause: return self.reader.event(kind, val)
        with self.mx:
            now = time.time(); was = now < self.until
            if now < self.quiet: return            # kurz nach einem Ladebefehl: Doppeldruck und Nachdrehen nicht auswerten
            if self.loader.busy: return
            if self.rbusy == "load" or any(c[0] == "rload" for c in self.rq): return      # rekordbox wird gerade auf die Zeile gestellt
            if not was:
                if kind != "back":
                    self.until = now + OPEN_S; self.auf = (now, now) if kind == "turn" else (0, 0)
                    if self.src == "usb": self.loader.prepare()
                    else: self.ask("look")
            elif kind == "view": self.until = 0
            elif kind == "turn" and now - self.auf[1] < 0.25 and now - self.auf[0] < 0.7: self.auf = (self.auf[0], now)      # Rest der Drehung, die nur öffnen sollte
            else:
                self.until = now + OPEN_S; self.auf = (0, 0)
                if self.menu: self.in_menu(kind, val)
                elif self.rl and kind == "turn": self.rl["sel"], self.rl["top"] = self.move(self.rl["sel"], self.rl["top"], self.rl["count"], val); self.rev.set()
                elif self.rl and kind == "back": self.rl = None; self.ask("tree")
                elif self.rl and kind == "load":
                    r = self.rl["rows"][self.rl["sel"]]
                    if r: self.begin(val, r["title"], now); self.rq.clear(); self.rq.append(("rload", val, (self.rl["sel"], r))); self.rev.set()
                    else: self.say("This row is still being read …", "info", 2)
                elif self.src != "usb": self.ask(kind, val)
                elif kind == "turn": self.turn(val)
                elif kind == "load": self.press(val, now)
                elif kind == "back":
                    if self.lst: self.lst = None
                    elif len(self.path) > 1: self.path.pop()
                    else: self.to_menu()
        self.publish(); self.ev.set()
    @staticmethod
    def move(s, top, n, v):
        s = max(0, min(n - 1, s + v)); return s, max(0, s - ROWS + 1 if s >= top + ROWS else min(top, s))
    def entries(self): return MENU + [SETUP] if getattr(self.ctx, "has_settings", bool)() else MENU
    def to_menu(self): self.menu = True; self.msel = next(i for i, m in enumerate(MENU) if m[1] == self.src)
    def in_menu(self, kind, val):
        if kind == "turn": self.msel = max(0, min(len(self.entries()) - 1, self.msel + val))
        elif kind == "back": self.menu = False; self.until = 0
        elif kind == "load":
            e = self.entries(); new = e[min(self.msel, len(e) - 1)][1]; self.menu = False
            if new == SETUP[1]: self.until = 0; return self.ctx.settings()
            self.rq.clear()
            if new != self.src: self.rv = None; self.rl = None
            self.src = new; r = getattr(self, "reader", None)
            if r and hasattr(r, "use"): r.use(self.ctx.stick_lib if new == "usb" else self.ctx.sammlung_lib)      # Stick-Titel dürfen nie mit Sammlungstiteln verwechselt werden
            if new != "usb": self.ask("open")
    def turn(self, v):
        if self.lst:
            n, s, top = self.lst; self.lst = [n, *self.move(s, top, len(n["dirs"]), v)]
        else: self.path[-1][1] = max(0, min(len(self.kids()) - 1, self.path[-1][1] + v))
    def press(self, deck, now):
        if self.lst:
            n, s, _ = self.lst
            if not n["dirs"]: return
            d = n["dirs"][s]; self.begin(deck, self.ctx.meta(d).get("Title"), now); self.loader.sent = False; self.loader.start(d, deck, lambda ok, text: self.done(ok, text, deck, self.loader.sent))
        else:
            k = self.kids()
            if not k: return
            n = k[self.path[-1][1]]
            if n["folder"]: self.path.append([n["id"], 0])
            else: self.lst = [n, 0, 0]
    def begin(self, deck, title, now):
        """Ladebefehl angenommen: Library sofort zu, das Deck zeigt „Track wird geladen“"""
        self.quiet = now + 0.6; self.until = 0; self.msg = None; self.ctx.loading(deck, title or "Track")
    def done(self, ok, text, deck, sent=False):
        """Rückmeldung des Laders; sent = Ladebefehl war schon raus, dann bleibt die Library zu und der Grund steht auf dem Deck"""
        with self.mx:
            now = time.time(); self.quiet = now + 0.4
            if ok: self.msg = None; self.ctx.loading(deck)
            else:
                self.ctx.loading(deck, err=text); threading.Timer(7, self.clear_err, (deck, text)).start()
                if not sent: self.rq.clear(); self.say(text, "error", 8)      # Grund steht auf dem Deck; die Library nicht von selbst aufmachen
        self.publish(); self.ev.set()
    def clear_err(self, deck, text):
        x = self.state["loading"][deck - 1]
        if x and x["err"] == text: self.ctx.loading(deck)
    def watch(self, deck, sent, d):
        """wartet im Hintergrund, bis der gestreamte Track am DDJ ankommt; die Library ist solange frei"""
        while time.time() - sent < (180 if self.ctx.emptied(deck, sent) else 10) and not self.ende:      # Deck schon geleert = rekordbox lädt, die Analyse dauert
            if self.ctx.arrived(deck, sent, d) is not None: return self.done(True, "", deck, True)
            x = self.state["loading"][deck - 1]
            if x is None or x["t"] > sent: return                  # inzwischen erkannt oder neuer Ladebefehl
            time.sleep(0.05)
        if not self.ende: self.done(False, "Not loaded: is the deck playing? Also check the audio settings in rekordbox", deck, True)
    # ---- fremde Quellen: Befehle laufen nacheinander in einem eigenen Faden ----
    @staticmethod
    def mark(v):
        """was gerade markiert ist (zum Vergleich: Anzeige am Monitor gegen rekordbox)"""
        if not v: return None
        if v.get("focus") == "list": r = v.get("rows") or []; s = v.get("sel"); return ("list", v.get("title"), r[s]["title"] if s is not None and s < len(r) else None)
        t = v.get("tree") or []; s = v.get("tree_sel"); return ("tree", t[s]["name"] if s is not None and s < len(t) else None)
    def ask(self, kind, val=0):
        v = self.rv or {}; t, s = v.get("tree") or [], v.get("tree_sel")
        if kind == "turn" and v.get("focus") == "tree" and s is not None and 0 <= s + val < len(t):      # im sichtbaren Baum: Markierung sofort bewegen, rekordbox zieht nach
            R = [x.get("row", i) for i, x in enumerate(t)]; self.rv = dict(v, tree_sel=s + val, rows=[], sel=None, title=t[s + val]["name"]); val = R[s + val] - R[s]; self.ziel = self.mark(self.rv)
        elif kind == "turn": self.ziel = None
        if kind == "turn" and self.rq and self.rq[-1][0] == "turn": self.rq[-1] = ("turn", self.rq[-1][1] + val, None)      # schnelles Drehen zusammenfassen
        elif kind == "load" and v.get("focus") != "tree" and (self.rbusy or self.rq): return      # rekordbox ist noch beim Blättern: Druck zählt nur auf das, was zu sehen ist
        else: self.rq.append((kind, val, self.mark(self.rv)))
        self.rev.set()
    def seen(self, v):
        with self.mx:
            if any(c[0] == "turn" for c in self.rq): return v      # inzwischen weitergedreht: die Anzeige ist schon weiter als dieses Bild
            self.rv = v
        self.publish(); return v
    def rlook(self): return self.seen(self.loader.look())
    def rwait(self, old, limit=1.5, quiet=0.12):
        """wartet, bis sich die Ansicht geändert hat und wieder ruhig steht"""
        key = lambda v: (self.mark(v), [r["title"] for r in v.get("rows") or []][:4], len(v.get("tree") or [])); k0 = key(old); end = time.time() + limit; last = None; since = 0
        while time.time() < end and not self.ende:
            v = self.rlook(); k = key(v)
            if k != last: last, since = k, time.time()
            elif k != k0 and time.time() - since > quiet: return v
            time.sleep(0.02)
        return self.rlook()
    def ready(self):
        """Ansicht mit aktivem Baum oder aktiver Liste; sitzt die Bedienung auf der Symbolleiste, wird die Quelle neu gewählt"""
        v = self.rlook()
        if v.get("focus") in ("tree", "list"): return v
        return self.seen(self.loader.to_tree(self.src))
    def remote(self, kind, val, shown):
        p = self.loader.port
        if kind == "open": return self.seen(self.loader.to_tree(self.src))
        if kind == "look": return self.rlook()
        if kind == "tree":
            v = self.rv or {}; self.rv = dict(v, focus="tree", rows=[], sel=None); self.publish(); return self.seen(self.loader.to_tree(self.src))
        if kind == "rload": return self.rload(val, *shown)
        if kind == "turn" and (self.rv or {}).get("focus") == "tree" and self.reader_focus() == "tree":
            with self.mx: ziel, vor = (None if self.rq else self.ziel), self.rv
            p.steps(val); time.sleep(0.05); end = time.time() + 1.2
            if not ziel:
                if not self.rq: self.rwait(vor, 0.6, 0.05)
                return
            while time.time() < end and not self.rq and not self.ende:      # rekordbox hinkt nach: alte Bilder nicht anzeigen, sonst springt die Markierung zurück und man dreht zu weit
                v = self.loader.look()
                if self.mark(v) == ziel: self.seen(v); return
                time.sleep(0.03)
            if not self.rq: self.rlook()
            return
        v = self.ready()
        if kind == "turn":
            n = max(-12, min(12, val))
            if v["focus"] == "tree":
                s, t = v.get("tree_sel"), v.get("tree") or []
                if s is not None and t[s].get("row", s) + n < 0 and t[0]["level"] == 0: n = -t[s].get("row", s)      # nicht über den Anfang hinaus
            if n: p.steps(n); self.rwait(v, 0.5, 0.05)
        elif kind == "back":
            if v["focus"] == "list": return self.seen(self.loader.to_tree(self.src))
            t, s = v.get("tree") or [], v.get("tree_sel")
            up = next((i for i in range(s - 1, -1, -1) if t[i]["level"] < t[s]["level"]), None) if s else None
            if up is None:
                with self.mx: self.to_menu()
                return self.publish()
            p.steps(t[up].get("row", up) - t[s].get("row", s)); self.rwait(v)
        elif kind == "load":
            if v["focus"] == "tree":
                if self.mark(v) != shown: v = self.rwait({}, 0.8, 0.1)
                if self.mark(v) != shown: return
                p.forward(); w = self.rwait(v, 2.5)
                if w.get("focus") == "none" and w.get("rows"): p.steps(1); w = self.rwait(w, 1.5)      # Markierung lag außerhalb des Bildes: ein Schritt holt sie zurück
                if w.get("focus") == "list" and w.get("count") and w.get("rows"): self.open_list(w)
                return
            if self.mark(v) != shown: return                # Anzeige war nicht auf dem Stand von rekordbox: nur aktualisieren, nichts auslösen
            if v.get("sel") is None or not v["rows"]: return
            r = v["rows"][v["sel"]]; self.begin(val, r["title"], time.time()); self.publish(); self.ctx.expect(val, {"stream": r}); sent = time.time(); p.load(val); self.loader.last = sent
            print(f"Laden Deck {val} aus {NAME[self.src]}: {r['title']}", flush=True)
            threading.Thread(target=self.watch, args=(val, sent, None), daemon=True).start()
    def reader_focus(self):
        r = getattr(self, "reader", None); return r.focus() if r and hasattr(r, "focus") else self.loader.look().get("focus")
    # ---- fremde Trackliste vollständig einlesen ----
    def wert(self): return self.q.wert() if getattr(self, "q", None) else self.loader.port.wert()
    def rolle(self, v): return self.q.rolle(v) if getattr(self, "q", None) else self.loader.port.rolle(v)
    def first(self, l, w=None):
        """Nummer der obersten sichtbaren Zeile (mit Nachkommastelle)"""
        w = w or self.wert()
        if w is None: raise RuntimeError("Track list in rekordbox cannot be read (too small?)")      # nie raten: sonst landen Zeilen an der falschen Nummer
        return 0.0 if not w[1] else w[0] / self.unit(l, w)
    @staticmethod
    def unit(l, w):
        """Höhe einer Zeile im Rollbalken; rekordbox lädt lange Listen in 500er-Blöcken nach, die Gesamthöhe allein täuscht also"""
        return w[2] if len(w) > 2 and w[2] > 0 else w[1] / l["count"]
    def open_list(self, v):
        key = f"{self.src}|{v['title']}|{v['count']}"; l = {"key": key, "title": v["title"], "count": v["count"], "rows": [None] * v["count"], "sel": 0, "top": 0, "fail": {}}
        old = self.listen.get(key); f = self.first(l); seen = self.place(l, v, f)
        if old and len(old) == v["count"] and seen and all(old[i] and self.same(old[i], l["rows"][i]) for i in seen): l["rows"] = [o or r for o, r in zip(old, l["rows"])]      # unverändert: gespeicherte Fassung
        if v.get("sel") is not None: l["sel"] = max(0, min(v["count"] - 1, round(f + v["ry"][v["sel"]]))); l["top"] = max(0, min(l["sel"], v["count"] - ROWS))
        l["pos"] = l["sel"] if v.get("sel") is not None else None      # hier steht die Markierung in rekordbox, auch wenn das Einlesen die Ansicht wegrollt
        l["new"] = sum(r is None for r in l["rows"])
        with self.mx: self.rl = l
        self.publish()
    def neu_lesen(self, l, count=None):
        """gespeicherte Zeilen verwerfen, die Liste wird neu eingelesen"""
        with self.mx:
            n = l["count"] = count or l["count"]; l["key"] = f"{self.src}|{l['title']}|{n}"; l["rows"] = [None] * n; l["fail"] = {}; l["new"] = n; l.pop("nc", None)
            l["sel"] = min(l["sel"], n - 1); l["top"] = max(0, min(l["top"], n - ROWS))
    def place(self, l, v, f):
        """sichtbare Zeilen an ihre Nummer schreiben"""
        out = []
        for r, y in zip(v.get("rows") or [], v.get("ry") or []):
            i = round(f + y)
            if 0 <= i < l["count"] and len(r["title"]) > 1: l["rows"][i] = {"title": r["title"], "artist": r["artist"], "bpm": r["bpm"], "key": r["key"], "_dir": self.ctx.dir_of(r["id"])}; out.append(i)
        return out
    @staticmethod
    def same(a, b):
        if a.get("_dir") and a.get("_dir") == b.get("_dir"): return True
        x, y = norm(a["title"]), norm(b["title"]); n = min(len(x), len(y)); return n > 0 and difflib.SequenceMatcher(None, x[:n], y[:n]).ratio() > 0.85
    def scan(self):
        """eine Seite einlesen, die der Markierung am nächsten liegt; True = es gibt noch etwas zu tun"""
        l = self.rl; todo = [i for i, r in enumerate(l["rows"]) if r is None and l["fail"].get(i, 0) < 4]
        if not todo:
            if l.pop("new", 0): self.listen[l["key"]] = l["rows"]; json.dump(self.listen, open(LFILE, "w", encoding="utf-8"), ensure_ascii=False); print(f"Liste eingelesen: {l['title']}, {sum(r is not None for r in l['rows'])} von {l['count']}", flush=True)
            return False
        s = l["sel"]; i = min(todo, key=lambda k: (l["fail"].get(k, 0), abs(k - s) if k >= s else (s - k) * 1.5)); w = self.wert()
        if w and w[1]:
            u = self.unit(l, w); a = i if i >= s else max(0, i - 5); self.rolle(a * u); time.sleep(0.03)
        v = self.loader.look()
        if self.rl is not l: return False
        if v.get("title") != l["title"] or v.get("count") != l["count"]:      # in rekordbox wurde etwas anderes geöffnet
            if v.get("title") == l["title"] and v.get("count"):      # gleiche Liste, aber Titel dazugekommen oder weg (zweimal gesehen, damit ein Lesefehler nichts auslöst)
                if l.get("nc") == v["count"]: self.neu_lesen(l, v["count"]); self.publish(); return True
                l["nc"] = v["count"]
            l["fail"][i] = l["fail"].get(i, 0) + 1; time.sleep(0.3); return True
        w2 = self.wert(); self.place(l, v, self.first(l, w2))
        for k in range(i, min(l["count"], i + 2)):
            if l["rows"][k] is None: l["fail"][k] = l["fail"].get(k, 0) + 1; time.sleep(0.15)      # Zeile war noch nicht geladen
        self.publish(); return True
    def rload(self, deck, idx, row):
        """Markierung in rekordbox auf die Zeile bringen, Titel prüfen, laden"""
        l = self.rl; log = []
        if not l: return
        for baum in (False, True):      # zweiter Versuch: Liste über den Ordnerbaum frisch öffnen
            try: return self.rload1(l, deck, idx, row, log, baum)
            except RuntimeError as e:
                print("Laden:", e, log, flush=True)
                if baum or not ("not active" in str(e) or "not found" in str(e)): raise
                self.loader.foto("first try " + str(e)); log.append("noch mal")
    def rload1(self, l, deck, idx, row, log, baum):
        p = self.loader.port; t0 = time.time(); F = "Not loaded: "
        def zeig(n):
            """Ansicht dorthin rollen, wo die Markierung stehen muss. Rollen dreht nicht und ist deshalb immer erlaubt."""
            v = self.loader.look(); w = self.wert()
            if n is None or not w or not w[1]: return v
            self.rolle(max(0, n - len(v.get("rows") or []) // 2) * self.unit(l, w)); log.append(f"zeig {n + 1}"); end = time.time() + 0.6
            while time.time() < end:
                time.sleep(0.05); v = self.loader.look()
                if v.get("focus") == "list" and v.get("sel") is not None: break
            return v
        v = self.loader.look()
        if not baum and v.get("title") == l["title"] and v.get("focus") == "none": v = zeig(l.get("pos"))      # Markierung nur aus dem Bild gerollt
        if baum or v.get("focus") != "list" or v.get("title") != l["title"]:
            v = self.loader.to_tree(self.src); tr = v.get("tree") or []; s = v.get("tree_sel"); log.append("Baum")
            if s is None or difflib.SequenceMatcher(None, norm(tr[s]["name"]), norm(l["title"])).ratio() < 0.8: raise RuntimeError(F + "the list is no longer open in rekordbox (press BACK and open it again)")
            end = time.time() + 3; v = self.loader.into_list()
            if v.get("focus") != "list" and v.get("title") == l["title"]: v = zeig(l.get("pos"))
            if v.get("focus") != "list": raise RuntimeError(F + "track list in rekordbox is not active")
            while time.time() < end + 2 and (v.get("title"), v.get("count")) != (l["title"], l["count"]): time.sleep(0.05); v = self.loader.look()
            if (v.get("title"), v.get("count")) != (l["title"], l["count"]): raise RuntimeError(F + "the list is no longer open in rekordbox (press BACK and open it again)")
        def where(soll=None):
            """Nummer der markierten Zeile, sobald die Ansicht ruhig steht"""
            end = time.time() + 4; last = None; weg = 0
            while time.time() < end:
                w = self.wert(); v = self.loader.look(); s = v.get("sel"); k = (w, s)
                if v.get("focus") != "list":      # beim Rollen kurz normal: erst nach mehreren Bildern aufgeben
                    weg += 1; last = None; time.sleep(0.06)
                    if weg in (5, 10): zeig(soll)
                    if weg > 14: raise RuntimeError(F + "track list in rekordbox is not active")
                    continue
                weg = 0
                if k == last and s is not None and w == self.wert(): l["pos"] = round(self.first(l, w) + v["ry"][s]); return l["pos"], v
                last = k; time.sleep(0.03)
            return None, v
        pos = None
        if v.get("sel") is not None: pos, v = where()
        for versuch in range(8):
            if pos is None:            # Markierung ist außerhalb des Bildes: ein Schritt holt sie herein
                p.steps(1 if versuch % 2 == 0 else -1); log.append("holen"); time.sleep(0.1); pos, v = where(); continue
            if pos == idx: break
            p.steps(idx - pos); log.append(f"{idx - pos:+d}"); time.sleep(0.05 + min(0.6, abs(idx - pos) * 0.002)); l["pos"] = idx; pos, v = where(idx)
        neu = False; passt = lambda r: self.same(dict(r, _dir=self.ctx.dir_of(r["id"])), row); end = time.time() + 2.5; fremd = 0; gelesen = []
        while pos == idx and not passt(v["rows"][v["sel"]]) and time.time() < end:      # nach einem weiten Sprung lädt rekordbox die Zeilen erst nach: noch mal hinsehen statt aufgeben
            t = v["rows"][v["sel"]]["title"]
            if t not in gelesen: gelesen.append(t); log.append(f"las {t[:30]!r}")
            fremd = fremd + 1 if sum(passt(r) for r in v["rows"]) == 1 else 0
            if fremd >= 3: break          # der Track steht eindeutig ein paar Zeilen weiter
            time.sleep(0.12); pos, v = where(idx)
        if pos == idx and not passt(v["rows"][v["sel"]]):      # Liste ist um ein paar Zeilen verrutscht: steht der Titel genau einmal im Bild, dorthin gehen
            da = [i for i, r in enumerate(v["rows"]) if passt(r)]
            if len(da) == 1: n = da[0] - v["sel"]; p.steps(n); log.append(f"verrutscht {n:+d}"); time.sleep(0.1); p2, v = where(); pos = idx if p2 == idx + n else None; neu = True
        x = v["rows"][v["sel"]] if pos == idx else None
        if not x or not self.same(dict(x, _dir=self.ctx.dir_of(x["id"])), row):
            if baum: l["rows"] = [None] * l["count"]; l["fail"] = {}; l["new"] = l["count"]      # erst nach dem zweiten Versuch: Liste neu einlesen
            raise RuntimeError(F + "track not found in the list, please load it again")      # nie auf Verdacht laden
        if neu:                       # richtiger Track, aber die gespeicherte Liste stimmt nicht mehr: beim nächsten Öffnen neu einlesen
            self.neu_lesen(l, v.get("count"))
        d = row.get("_dir"); wait = self.loader.last + 1.0 - time.time()
        if wait > 0: time.sleep(wait)
        self.ctx.expect(deck, d or {"stream": row}); sent = time.time(); p.load(deck); self.loader.last = sent
        print(f"Laden Deck {deck} aus {NAME[self.src]}: {row['title']} [{sent - t0:.2f} s, {' '.join(log)}]", flush=True)
        threading.Thread(target=self.watch, args=(deck, sent, d), daemon=True).start()
    def remote_run(self):
        more = False
        while not self.ende:
            on = self.src != "usb" and not self.menu and time.time() < self.until
            if not self.rq and not (self.rl and on and more): self.rev.wait(0.4 if on and not self.rl else 5); self.rev.clear()
            more = False
            with self.mx: c = self.rq.pop(0) if self.rq else None; self.rbusy = "load" if c and c[0] == "rload" else bool(c)
            if self.ende: return
            try:
                if not c and self.rl:
                    if not self.menu and time.time() < self.until: more = self.scan()
                elif c and self.src != "usb" and not self.menu: self.remote(*c)
                elif on and not c: self.rlook()
            except Exception as e:
                if c: self.loader.foto(str(e))
                if c and c[0] == "rload": self.done(False, str(e), c[1])
                else:
                    with self.mx:
                        if c and c[0] in ("back", "open", "tree") and self.src != "usb" and not self.menu: self.rq.clear(); self.rv = self.rl = None; self.to_menu()      # rekordbox antwortet nicht: BACK führt trotzdem ins Quellen-Menü
                        if c: self.until = time.time() + OPEN_S
                    self.say(str(e), "error", 6)
                print("Quelle:", repr(e), flush=True)
            self.rbusy = False
    # ---- Takt: Schließen nach Zeit, Meldungen ausblenden, geladene Tracks grün ----
    def run(self):
        if self.pause: self.reader.seq = self.seq; print("Library pausiert, zeige rekordbox-Liste", flush=True); return self.reader.run()
        if getattr(self, "reader", None) and self.loader.quelle("liste").startswith("fehler"):       # erste Ladung nach dem Start: Quellenwahl einhängen
            self.q = quellen.Quellen(self.reader.get_pid); self.loader.quelle = lambda n: self.q.waehle(n) if n in quellen.PLATZ else self.q.ask(n)
        threading.Thread(target=self.remote_run, daemon=True).start()
        while not self.ende:
            try:
                with self.mx:
                    if self.msg and time.time() > self.msg_end: self.msg = None
                self.publish(); self.test()
            except Exception as e: print("Library:", repr(e), flush=True)
            self.ev.wait(0.3); self.ev.clear()
    def test(self):
        """Testeingang: Befehl aus test-befehl.txt an den virtuellen Controller (steps n | note n) oder an die Library (ev art wert)"""
        f = os.path.join(os.path.dirname(os.path.abspath(__file__)), "test-befehl.txt")
        if not os.path.exists(f): return
        c = open(f, encoding="utf-8").read().split(); os.remove(f); t = time.time()
        if c[0] == "steps": self.loader.port.steps(int(c[1]))
        elif c[0] == "forward": self.loader.port.forward()
        elif c[0] == "ev": self.event(c[1], int(c[2]))
        print("Test:", *c, "%.3f s" % (time.time() - t), flush=True)
    def stop(self):
        self.ende = True; self.ev.set(); self.rev.set(); r = getattr(self, "reader", None)
        if getattr(self, "q", None): self.q.stop()
        if r and self.pause: r.stop()
        elif r and r.ocr: r.ocr.stop()
