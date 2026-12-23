"""Quelle in rekordbox wählen (Symbolstreifen links), über quellen_helper.ps1."""
import os, subprocess, threading, ctypes
import browse_reader as B
# iTunes (5) und Apple Music (6) fehlen absichtlich: iTunes sperrt rekordbox mit einem Fenster, das nur die Maus schließt
PLATZ = {"sammlung": 0, "playlists": 1, "spotify": 7, "soundcloud": 8, "beatport": 9, "beatsource": 10, "tidal": 11, "explorer": 12, "geraete": 13}
class Quellen:
    def __init__(self, get_pid): self.get_pid, self.p, self.lock = get_pid, None, threading.Lock()
    def ask(self, was):
        with self.lock:
            pid = self.get_pid(); h = B.lib_hwnd(pid) if pid else None
            if not h: return "fehler Bibliothek nicht sichtbar"
            if B.rect(h)[3] < 200: return "fehler klein"      # Kopf 84 Pixel + mindestens zwei, drei Zeilen zu je 42
            if self.p is None or self.p.poll() is not None:
                self.p = subprocess.Popen(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", os.path.join(B.HERE, "quellen_helper.ps1")],
                    stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, creationflags=0x08000000, encoding="utf-8"); self.p.stdout.readline()
            self.p.stdin.write(f"{h} {was}\n"); self.p.stdin.flush(); return self.p.stdout.readline().strip()
    def wert(self):
        """(Rollposition, Gesamthöhe, Zeilenhöhe) der Trackliste in rekordbox; (0, 0, 0) = alles sichtbar"""
        r = self.ask("wert").split(); return tuple(float(x) for x in r[1:4]) if r[0] == "ok" else None
    def rolle(self, v): return self.ask(f"rolle:{v:.0f}").startswith("ok")
    def waehle(self, name): return self.ask(PLATZ[name])
    def stop(self):
        if self.p: self.p.kill(); self.p = None
if __name__ == "__main__":
    import sys, time, rkbx_live as R; ctypes.windll.user32.SetProcessDPIAware(); pid = R.find_rekordbox()[0]; q = Quellen(lambda: pid)
    for a in sys.argv[1:] or ["liste"]: t = time.time(); print(a, "->", q.waehle(a) if a in PLATZ else q.ask(a), "%.2f s" % (time.time() - t))
    q.stop()
