"""Schaltet rekordbox mit der Leertaste in die große Library-Ansicht, falls sie klein ist. Aufruf: gross.py <PID> [--nur-pruefen]
Drückt nur, wenn das Hauptfenster wirklich vorn ist und kein Dialog offen steht: die Leertaste würde dort sonst einen Knopf auslösen."""
import ctypes, ctypes.wintypes as wt, sys, time, browse_reader as B
u = ctypes.windll.user32; u.SetProcessDPIAware(); pid = int(sys.argv[1]); u.GetForegroundWindow.restype = wt.HWND; u.GetWindow.restype = wt.HWND
def hoehe(): r = B.browser_rect(pid); return r[3] if r and r[2] > 1500 else 0
def fenster():
    """sichtbare Fenster von rekordbox, größtes zuerst"""
    out = []
    @ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
    def f(h, _):
        p = wt.DWORD(); u.GetWindowThreadProcessId(wt.HWND(h), ctypes.byref(p)); r = wt.RECT()
        if p.value == pid and u.IsWindowVisible(wt.HWND(h)) and u.GetWindowRect(wt.HWND(h), ctypes.byref(r)):
            g = (r.right - r.left) * (r.bottom - r.top)
            if g > 20000: out.append((g, h))
        return True
    u.EnumWindows(f, 0); return sorted(out, reverse=True)
def raus(text, code): print(text); sys.exit(code)
h = hoehe(); w = fenster()
if h >= 400: raus("gross", 0)
if not h or not w: raus("Library nicht gefunden", 1)
if len(w) > 1 or not u.IsWindowEnabled(wt.HWND(w[0][1])): raus("in rekordbox steht ein Fenster offen", 1)
if "--nur-pruefen" in sys.argv: raus(f"klein ({h})", 2)
m = w[0][1]; u.SetForegroundWindow(wt.HWND(m)); time.sleep(.4)
if u.GetForegroundWindow() != m: raus("rekordbox liess sich nicht nach vorn holen", 1)
u.keybd_event(0x20, 0x39, 0, 0); time.sleep(.05); u.keybd_event(0x20, 0x39, 2, 0)
for _ in range(20):
    time.sleep(.15)
    if hoehe() >= 400: raus("gross", 0)
raus("Leertaste hat nichts bewirkt", 1)
