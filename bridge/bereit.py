"""Höhe der rekordbox-Library in Pixeln (0 = Hauptfenster noch nicht da). Schaut nur nach, für start-alles.ps1.
--klein: 1 = kleine Library-Ansicht, 0 = große; --bereich: links oben Breite Höhe der Library, dazu Höhe des ganzen Fensters"""
import ctypes, ctypes.wintypes as wt, sys, browse_reader as B
u = ctypes.windll.user32
class MI(ctypes.Structure): _fields_ = [("n", wt.DWORD), ("m", wt.RECT), ("w", wt.RECT), ("f", wt.DWORD)]
def schirm(r):
    """Breite des Bildschirms, auf dem die Mitte dieses Bereichs liegt"""
    B.u32.MonitorFromPoint.argtypes = [wt.POINT, wt.DWORD]; B.u32.MonitorFromPoint.restype = wt.HANDLE; B.u32.GetMonitorInfoW.argtypes = [wt.HANDLE, ctypes.c_void_p]
    i = MI(); i.n = ctypes.sizeof(MI); ok = B.u32.GetMonitorInfoW(B.u32.MonitorFromPoint(wt.POINT(r[0] + r[2] // 2, r[1] + r[3] // 2), 2), ctypes.byref(i))
    return i.m.right - i.m.left if ok else 1920
def breit(r):
    """ab dieser Breite ist es das Hauptfenster und nicht das Startbild; auf kleinen Bildschirmen entsprechend weniger"""
    return min(1500, schirm(r) * 0.8)
def fenster(pid):
    """Höhe des Hauptfensters, 0 = nicht da"""
    hs = []
    @B.PROC
    def f(h, _):
        if B.pid_of(h) == pid and u.IsWindowVisible(h): r = B.rect(h); hs.append((r[2] * r[3], r[3]))
        return True
    B.u32.EnumWindows(f, 0); return max(hs)[1] if hs else 0
def ab(pid):
    """ab dieser Höhe ist es die große Ansicht: 400 Pixel, bei niedrigem Fenster dessen Hälfte"""
    h = fenster(pid); return min(400, h // 2) if h else 400
def hoehe(pid): r = B.browser_rect(pid); return r[3] if r and r[2] > breit(r) else 0
if __name__ == "__main__":
    u.SetProcessDPIAware(); p = int(sys.argv[1]); h = hoehe(p)
    if "--bereich" in sys.argv: print(*B.browser_rect(p), fenster(p)) if h else print()
    else: print(int(h < ab(p)) if "--klein" in sys.argv else h)
