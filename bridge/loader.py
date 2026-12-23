"""Lädt einen Track in rekordbox: Markierung per virtuellem MIDI-Controller auf die richtige Zeile bringen, am Bildschirm prüfen, erst dann laden.
Geht etwas nicht auf, wird NICHT geladen, sondern eine Meldung gezeigt."""
import threading, time
from config import PLAYLISTS_LABEL

class Fail(Exception): pass
class Loader:
    def __init__(self, ctx, port, look, quelle=None):
        self.ctx, self.port, self.look = ctx, port, look       # look() -> sichtbare Zeilen wie BrowseView.read
        self.quelle = quelle or (lambda name: "fehler")        # wählt eine Quelle im Symbolstreifen von rekordbox ("ok" = geklappt)
        self.busy = False; self.last = 0; self.log = []; self.sent = False      # sent: Ladebefehl ist raus
    def prepare(self):
        """beim Öffnen der Library die rekordbox-Liste schon einmal lesen, damit das Laden nicht auf die Texterkennung wartet"""
        if not self.busy: threading.Thread(target=self._quiet, daemon=True).start()
    def _quiet(self):
        try: self.look()
        except Exception as e: print("Lader:", repr(e), flush=True)
    def start(self, d, deck, done):
        if self.busy: return
        self.busy = True; threading.Thread(target=self._run, args=(d, deck, done), daemon=True).start()
    def _run(self, d, deck, done):
        t = time.time(); ok = False
        try: self.load(d, deck); ok = True; text = "geladen"
        except Fail as e: text = str(e); self.foto(text)
        except Exception as e: text = f"Not loaded ({e})"; print("Lader:", repr(e), flush=True)
        self.busy = False; self.last = time.time()
        print(f"Laden Deck {deck}: {self.ctx.meta(d).get('Title')} -> {text} [{self.last - t:.2f} s, {' '.join(self.log)}]", flush=True); done(ok, text)
    # ---- Schritte ----
    def see(self):
        v = self.look()
        if v.get("covered"): raise Fail("Not loaded: the rekordbox list is covered")
        if v.get("unknown") or not v.get("rows"): raise Fail("Not loaded: track list in rekordbox is not visible")
        return v
    def settled(self, before=None, limit=1.5):
        """wartet, bis sich die Liste bewegt hat und zweimal gleich aussieht"""
        key = lambda v: (v["sel"], tuple(r["id"] for r in v["rows"])); end = time.time() + limit; old = None; b = key(before) if before else None
        while True:
            v = self.see(); k = key(v)
            if k == old and k != b or time.time() > end: return v
            old = k; time.sleep(0.04)
    def offset(self, v, tid):
        """Abstand von der Markierung zum gesuchten Track in Zeilen"""
        ids = [r["id"] for r in v["rows"]]
        if tid in ids: return ids.index(tid) - v["sel"]
        best = None
        for name, order in self.ctx.orders():
            pos = {t: i for i, t in enumerate(order)}; off = [pos[t] - i for i, t in enumerate(ids) if t in pos]
            if not off: continue
            o = max(set(off), key=off.count)
            if off.count(o) < len(ids) * 0.7: continue
            rank = (name == v.get("title"), -abs(len(order) - (v.get("count") or 0)), tid in pos)
            if best is None or rank > best[0]: best = (rank, pos.get(tid), o)
        if best is None: raise Fail("Not loaded: rekordbox list is sorted differently (sort by #)")
        if best[1] is None: raise Fail(f"Not loaded: please open “{PLAYLISTS_LABEL}” in rekordbox")
        return best[1] - best[2] - v["sel"]
    def to_tree(self, name):
        """Quelle wählen und den Ordnerbaum aktivieren. Direkt nach der Auswahl sitzt die Bedienung auf der Symbolleiste: dort nie drehen."""
        r = self.quelle(name)
        if "klein" in r: raise Fail("rekordbox library is too small: hide the sampler or enlarge it")
        if not r.startswith("ok"): print("Quelle", name, "->", r, flush=True); raise Fail("Source in rekordbox is not available")
        time.sleep(0.25); self.port.forward(); end = time.time() + 3
        while time.time() < end:
            v = self.look()
            if v.get("focus") == "tree": return v
            if v.get("covered"): raise Fail("rekordbox is minimized or closed")
            time.sleep(0.05)
        raise Fail("Folder tree in rekordbox is not active")
    def into_list(self, limit=3):
        """Vom Baum in die Trackliste. Liegt die Markierung dort außerhalb des Bildes, ist nirgends Blau zu sehen: ein Schritt holt sie zurück.
        Nur direkt nach dem Wechsel aus dem Baum erlaubt, sonst könnte die Bedienung auf der Symbolleiste sitzen."""
        self.port.forward(); end = time.time() + limit; none = tree = geholt = 0; v = {}
        while time.time() < end:
            time.sleep(0.05); v = self.look(); f = v.get("focus")
            if f == "list" and v.get("rows"): return v
            none = none + 1 if f == "none" and v.get("rows") and not v.get("covered") else 0
            tree = tree + 1 if f == "tree" else 0
            if none >= 4 and geholt < 3: self.log.append("holen"); self.port.steps(-1 if geholt == 1 else 1); geholt += 1; none = -4; end = max(end, time.time() + 1)      # mehrmals: große Listen brauchen einen Moment, bis sie den Schritt annehmen
            elif tree == 12 and not geholt: self.log.append("noch mal"); self.port.forward()      # der Druck kam nicht an, die Bedienung sitzt noch sicher im Baum
        return v
    def baum(self, v, limit=1.2):
        """nur nachsehen, bis die Markierung im Baum lesbar ist (rekordbox zeichnet kurz neu, die Texterkennung übersieht mal eine Zeile)"""
        end = time.time() + limit
        while (v.get("focus") != "tree" or v.get("tree_sel") is None) and time.time() < end: time.sleep(0.08); v = self.look()
        return v
    def to_all(self):
        """Stick > Wiedergabelisten öffnen (dort stehen alle Titel)"""
        self.log.append("Stick"); v = self.to_tree("geraete")
        for _ in range(8):
            v = self.baum(v); t = [x["name"] for x in v.get("tree") or []]; s = v.get("tree_sel")
            if v.get("focus") != "tree" or s is None: self.log.append("Baum: " + ("Fokus " + str(v.get("focus")) if v.get("focus") != "tree" else "keine Markierung")); break
            if t[s] == PLAYLISTS_LABEL:
                v = self.into_list()
                if v.get("focus") == "list" and v.get("rows"): return v
                break
            R = [x.get("row", i) for i, x in enumerate(v["tree"])]; zu = None if PLAYLISTS_LABEL in t else self.zugeklappt(v["tree"])
            if zu == s:                # der Stick ist in rekordbox zugeklappt: aufklappen
                self.log.append("auf"); self.port.forward(); b = time.time() + 4; w = v
                def offen(w): b = w.get("tree") or []; return bool(b) and (len(b) > len(t) or PLAYLISTS_LABEL in [x["name"] for x in b] or self.zugeklappt(b) != s)
                while time.time() < b and not offen(w): time.sleep(0.08); w = self.look()      # nach dem Start von rekordbox dauert das Einlesen des Sticks
                if not offen(w): self.log.append("Stick ging nicht auf"); break
                v = w; continue
            n = R[t.index(PLAYLISTS_LABEL)] - R[s] if PLAYLISTS_LABEL in t else R[zu] - R[s] if zu is not None else -6       # weiter unten im Baum: Wiedergabelisten steht darüber
            self.port.steps(n); time.sleep(0.2); a = self.look()
            for _ in range(20):        # warten, bis der Baum steht
                time.sleep(0.05); v = self.look()
                if (v.get("tree_sel"), v.get("tree")) == (a.get("tree_sel"), a.get("tree")): break
                a = v
        raise Fail(f"Not loaded: please open “{PLAYLISTS_LABEL}” of the USB stick in rekordbox")
    @staticmethod
    def zugeklappt(tree):
        """Nummer der Zeile, die aufgeklappt werden muss (Geräte, Laufwerk oder Device Library), None = unklar"""
        i = next((i for i, x in enumerate(tree) if x["level"] == 0), None)
        if i is None: return None
        for _ in range(2):             # solange die nächste Zeile eine Stufe tiefer liegt, ist diese offen
            if i + 1 < len(tree) and tree[i + 1]["level"] == tree[i]["level"] + 1: i += 1
        return i if i + 1 >= len(tree) or tree[i + 1]["level"] <= tree[i]["level"] else None
    def foto(self, text):
        """bei einem Fehler das rekordbox-Fenster lokal sichern, damit die Ursache später zu sehen ist"""
        try: f = getattr(getattr(self.look, "__self__", None), "foto", None); f and f(text)
        except Exception as e: print("Fehlerbild:", repr(e), flush=True)
    def usable(self, v, tid):
        """ist in rekordbox schon eine Liste offen, in der der Track steht?"""
        if v.get("covered"): raise Fail("Not loaded: rekordbox is minimized or closed")
        if not v.get("rows") or v["focus"] == "none": return False
        try: self.offset(dict(v, sel=v["sel"] or 0), tid); return True
        except Fail: return False
    def load(self, d, deck):
        self.log = []; self.sent = False; tid = self.ctx.id_for(d); v = self.look()
        if not self.usable(v, tid): v = self.to_all()
        if v["focus"] == "tree":
            self.log.append("Baum"); v = self.into_list(1.5)
            if v.get("focus") != "list": v = self.to_all()
        if v["focus"] != "list": raise Fail("Not loaded: track list in rekordbox is not active")
        still = 0
        for _ in range(8):
            if v["focus"] == "none": v = self.to_all()
            if v["sel"] is None:           # Markierung außerhalb des Bildes: ein Schritt holt sie zurück
                self.log.append("holen"); self.port.steps(1); v = self.settled(v)
                if v["sel"] is None: raise Fail("Not loaded: no row selected in rekordbox")
            if v["rows"][v["sel"]]["id"] == tid: break
            n = self.offset(v, tid)
            if n == 0: raise Fail("Not loaded: row in rekordbox was not recognized for sure")
            if v["focus"] != "list": raise Fail("Not loaded: track list in rekordbox is not active")      # nie auf der Symbolleiste drehen
            self.log.append(f"{n:+d}"); self.port.steps(n); w = self.settled(v)
            still = still + 1 if (w["sel"], w["rows"][0]["id"]) == (v["sel"], v["rows"][0]["id"]) else 0; v = w
            if still == 2: raise Fail("Not loaded: rekordbox does not react to the bridge (MIDI mapping?)")
        # Schlusskontrolle mit frischem Bild direkt vor dem Ladebefehl
        time.sleep(0.03); v = self.see()
        if v["focus"] != "list" or v["sel"] is None or v["rows"][v["sel"]]["id"] != tid: raise Fail("Not loaded: track not found in rekordbox")
        wait = self.last + 1.0 - time.time()      # zwei schnelle Ladebefehle wären in rekordbox ein „Instant Double“
        if wait > 0: time.sleep(wait); 
        self.ctx.expect(deck, d); sent = time.time(); self.port.load(deck); self.sent = True; self.log.append("LOAD")
        while time.time() - sent < 6:
            r = self.ctx.arrived(deck, sent, d)
            if r is True: return
            if r is False: raise Fail(f"Warning: there is a different track on deck {deck}")
            time.sleep(0.05)
        raise Fail("Not loaded: is the deck playing? Also check the audio settings in rekordbox")
