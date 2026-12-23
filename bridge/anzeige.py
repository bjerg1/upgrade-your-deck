"""Einstellungen der neuen Oberfläche (web/neu.html): gelten für beide Monitore, stehen in anzeige.json und im Zustand unter "ui".
Bedienung am DDJ: Library -> BACK bis zu den Quellen -> Einstellungen. Drehen = Zeile, Drücken = nächster Wert, BACK = zu. Mit der Maus geht alles direkt."""
import json, os, threading
DATEI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "anzeige.json")
LOOK = {1: {"phase": "punkt", "ms": "aus"}, 2: {"phase": "spur", "ms": "an"}}      # wie LOOK in web-source/kern.js
SETS = [("look", [1, 2]), ("theme", ["nacht", "eis", "glut", "neon", "wald", "mono", "tag"]), ("farbe", ["dezent", "kraeftig"]), ("wave", ["theme", "std", "rgb"]), ("phase", ["spur", "punkt", "block", "aus"]),
        ("phase2", ["an", "aus"]), ("ms", ["an", "aus"]), ("view", ["solo", "dual", "duo", "quad"])]      # gleiche Reihenfolge wie SETS in web-source/kern.js
ZU_NACH = 60      # Sekunden ohne Eingabe, danach geht das Fenster zu und der BROWSE-Regler gehört wieder der Library

class Anzeige:
    def __init__(self, state, lock, datei=DATEI):
        self.state, self.lock, self.datei = state, lock, datei; self.mx = threading.RLock(); self.aktiv = False; self.open = False; self.si = 0; self.uhr = None      # aktiv: die neue Oberfläche wird benutzt
        self.w = {k: o[0] for k, o in SETS}; self.w["look"] = 2
        try: self.setzen(json.load(open(datei, encoding="utf-8")), False)
        except Exception: pass
        self.zeigen()
    def zeigen(self):
        with self.lock: self.state["ui"] = dict(self.w, open=self.open, si=self.si)
    def setzen(self, neu, preset=True):
        """übernimmt nur bekannte Werte; ein Wechsel des Designs stellt dessen Phasemeter mit ein"""
        ok = {k: neu[k] for k, o in SETS if k in neu and neu[k] in o and type(neu[k]) is type(o[0])}
        if preset and "look" in ok: ok = {**LOOK[ok["look"]], **ok}
        self.w.update(ok); return bool(ok)
    def post(self, o):
        with self.mx:
            if "open" in o: self.open = bool(o["open"])
            if self.setzen(o):
                self.si = next((i for i, (k, _) in enumerate(SETS) if k in o), self.si)
                with open(self.datei, "w", encoding="utf-8") as f: json.dump(self.w, f)
            self.wecken(); self.zeigen()
    def wechseln(self):
        """SHIFT+VIEW: eine Ansicht je Monitor wechselt zwischen 1 und 2 Decks, der geteilte Bildschirm zwischen 2 und 4"""
        if self.aktiv: self.post({"view": {"solo": "dual", "dual": "solo", "duo": "quad", "quad": "duo"}[self.w["view"]]})
    def oeffnen(self): self.post({"open": True})
    def wecken(self):
        if self.uhr: self.uhr.cancel()
        self.uhr = None
        if self.open: self.uhr = threading.Timer(ZU_NACH, self.post, ({"open": False},)); self.uhr.daemon = True; self.uhr.start()
    def knob(self, kind, val):
        """True = Eingabe gehörte den Einstellungen"""
        with self.mx:
            if not self.open: return False
            if kind == "turn": self.si = max(0, min(len(SETS) - 1, self.si + val)); self.post({})
            elif kind == "load": k, o = SETS[self.si]; self.post({k: o[(o.index(self.w[k]) + 1) % len(o)]})
            else: self.post({"open": False})
            return True
