"""Liest die sichtbare Trackliste von rekordbox vom Bildschirm ab (nur Bildausschnitt, kein Zugriff auf das Programm).
Ergebnis: sichtbare Zeilen, markierte Zeile, Fokus links (Ordnerbaum) oder rechts (Trackliste)."""
import os, re, json, time, ctypes, subprocess, tempfile, threading, difflib, unicodedata, math
import ctypes.wintypes as wt
import numpy as np
from PIL import Image
u32 = ctypes.WinDLL("user32", use_last_error=True)
HERE = os.path.dirname(os.path.abspath(__file__))

# ---------- Fenster ----------
PROC = ctypes.WINFUNCTYPE(ctypes.c_bool, wt.HWND, wt.LPARAM)
def rect(h):
    r = wt.RECT(); u32.GetWindowRect(h, ctypes.byref(r)); return r.left, r.top, r.right - r.left, r.bottom - r.top
def pid_of(h):
    p = wt.DWORD(); u32.GetWindowThreadProcessId(wt.HWND(h), ctypes.byref(p)); return p.value
def browser_rect(pid):
    """Bereich der Bibliothek: das unterste breite Teilfenster von rekordbox"""
    tops, kids = [], []
    def top(h, _):
        if u32.IsWindowVisible(h) and pid_of(h) == pid and not u32.IsIconic(h): tops.append(h)
        return True
    u32.EnumWindows(PROC(top), 0)
    if not tops: return None
    main = max(tops, key=lambda h: rect(h)[2] * rect(h)[3]); mw = rect(main)[2]
    def kid(h, _):
        r = rect(h)
        if u32.IsWindowVisible(h) and r[2] > mw * 0.8 and r[3] > 50: kids.append(r)      # bei vier Decks mit Sampler bleiben nur 92 Pixel
        return True
    u32.EnumChildWindows(main, PROC(kid), 0)
    return max(kids, key=lambda r: r[1]) if kids else None
u32.WindowFromPoint.argtypes = [wt.POINT]; u32.WindowFromPoint.restype = wt.HWND
def covered(pid, r):
    """liegt ein anderes Programm über der Liste?"""
    pts = [(r[0] + r[2] * fx // 100, r[1] + r[3] * fy // 100) for fx in (27, 45, 70) for fy in (15, 50, 90)]
    return sum(pid_of(u32.WindowFromPoint(wt.POINT(*p))) != pid for p in pts) > 1

def lib_hwnd(pid):
    """Teilfenster, in dem rekordbox die Bibliothek zeichnet"""
    r = browser_rect(pid); out = []
    def kid(h, _):
        if u32.IsWindowVisible(h) and rect(h) == r: out.append(h)
        return True
    def top(h, _):
        if pid_of(h) == pid and u32.IsWindowVisible(h): u32.EnumChildWindows(h, PROC(kid), 0)
        return True
    if r: u32.EnumWindows(PROC(top), 0)
    return out[0] if out else None
G = ctypes.WinDLL("gdi32")
class BMI(ctypes.Structure): _fields_ = [("s", wt.DWORD), ("w", wt.LONG), ("h", wt.LONG), ("p", wt.WORD), ("b", wt.WORD), ("c", wt.DWORD), ("i", wt.DWORD), ("x", wt.LONG), ("y", wt.LONG), ("u", wt.DWORD), ("v", wt.DWORD)]
u32.GetDC.restype = G.CreateCompatibleDC.restype = G.CreateCompatibleBitmap.restype = G.SelectObject.restype = wt.HANDLE
u32.GetDC.argtypes = [wt.HWND]; u32.ReleaseDC.argtypes = [wt.HWND, wt.HANDLE]; u32.PrintWindow.argtypes = [wt.HWND, wt.HANDLE, wt.UINT]
G.CreateCompatibleDC.argtypes = G.DeleteDC.argtypes = G.DeleteObject.argtypes = [wt.HANDLE]; G.SelectObject.argtypes = [wt.HANDLE, wt.HANDLE]
G.CreateCompatibleBitmap.argtypes = [wt.HANDLE, ctypes.c_int, ctypes.c_int]; G.GetDIBits.argtypes = [wt.HANDLE, wt.HANDLE, wt.UINT, wt.UINT, ctypes.c_void_p, ctypes.c_void_p, wt.UINT]
def capture(pid):
    """Bild der Bibliothek direkt vom Fenster, auch wenn ein anderes Programm darüber liegt (rund 40 ms)"""
    h = lib_hwnd(pid)
    if not h: return None
    _, _, w, hh = rect(h); dc = u32.GetDC(None); m = G.CreateCompatibleDC(dc); b = G.CreateCompatibleBitmap(dc, w, hh); old = G.SelectObject(m, b)
    try:
        if not u32.PrintWindow(h, m, 2): return None
        buf = np.zeros((hh, w, 4), np.uint8); bi = BMI(40, w, -hh, 1, 32); G.SelectObject(m, old); G.GetDIBits(dc, b, 0, hh, buf.ctypes.data, ctypes.byref(bi), 0)
        return buf[..., 2::-1].copy()
    finally: G.DeleteObject(b); G.DeleteDC(m); u32.ReleaseDC(None, dc)

# ---------- Texterkennung ----------
def clean(img):
    """nur die blau markierten Pixel abdunkeln, damit die Schrift darauf wie in den anderen Zeilen aussieht"""
    a = np.asarray(img)[..., :3].copy(); i = a.astype(int)
    m = (i[..., 2] - i[..., 0] > 60) & (i[..., 2] > 150)           # Markierung samt Schrifträndern
    v = np.clip((i[..., 1] - 115) * 255 // 140, 0, 255).astype(np.uint8); a[m] = np.repeat(v[m][:, None], 3, 1)
    return Image.fromarray(a)
def gerade(W, grad, size):
    """Windows hält Bilder mit wenig Text manchmal für leicht schief und meldet die Orte im gerade gedrehten Bild: zurückdrehen, sonst passt die markierte Zeile nicht zum Namen"""
    if abs(grad) < 0.02: return W
    c, s = math.cos(math.radians(grad)), math.sin(math.radians(grad)); mx, my = size[0] / 2, size[1] / 2; out = []
    for x, y, w, h, t in W:
        u, v = x + w / 2 - mx, y + h / 2 - my; out.append([round(mx + u * c - v * s - w / 2), round(my + u * s + v * c - h / 2), w, h, t])
    return out
class Ocr:
    def __init__(self): self.p = None; self.lock = threading.Lock(); self.f = os.path.join(tempfile.gettempdir(), f"cdjbrowse-{os.getpid()}.bmp")
    def start(self):
        self.p = subprocess.Popen(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", os.path.join(HERE, "ocr_helper.ps1")],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, creationflags=0x08000000, encoding="utf-8")
        self.p.stdout.readline()
    def words(self, img):
        with self.lock:
            if self.p is None or self.p.poll() is not None: self.start()
            clean(img).save(self.f); self.p.stdin.write(self.f + "\n"); self.p.stdin.flush()
            r = json.loads(self.p.stdout.readline() or "{}"); return gerade(r.get("w", []), r.get("g", 0), img.size)
    def stop(self):
        if self.p: self.p.kill()
        try: os.remove(self.f)
        except OSError: pass

# ---------- Auswertung ----------
HEAD = {"bpm": ("bpm",), "dur": ("dau", "time", "dur", "zeit", "län"), "key": ("tonar", "key", "to"), "title": ("trackn", "track", "titel"),
        "artist": ("interp", "artist", "künst"), "stars": ("wertu", "rating"), "preview": ("vorsch", "previe"), "art": ("bild", "artwo"), "date": ("datum", "date")}
def blue(a): return (a[..., 2] > 190) & (a[..., 1] > 85) & (a[..., 1] < 150) & (a[..., 0] < 70)          # Markierung mit Fokus
def dim(a): return (a[..., 2] > 90) & (a[..., 2] < 140) & (a[..., 1] > 60) & (a[..., 1] < 100) & (a[..., 0] < 60)   # Markierung ohne Fokus
def bands(mask, need, minh=12):
    on = mask.mean(axis=1) > need; out = []; s = None
    for y, v in enumerate(list(on) + [False]):
        if v and s is None: s = y
        if not v and s is not None:
            if y - s >= minh: out.append((s, y))
            s = None
    return out
def selection(a, g):
    """markierte Zeile und Fokus (Liste oder Ordnerbaum) am Blauton"""
    lst = a[g["hy"] + 15:, g["x0"]:g["xb"]].astype(int); sb = bands(blue(lst), 0.55); sd = bands(dim(lst), 0.55) if not sb else []
    sel = None
    for s in (sb or sd)[:1]:
        c = g["hy"] + 15 + (s[0] + s[1]) / 2; sel = next((i for i, y in enumerate(g["ys"]) if abs(y - c) < 16), None)
    tree = not sb and tree_focus(a, g["left"])
    return sel, "list" if sb else "tree" if tree else "none"      # none: Bedienung sitzt auf der Symbolleiste, ein Drehschritt würde dort die Quelle wechseln
def tree_x(a):
    """linker Rand des Ordnerbaums = rechts neben dem Symbolstreifen. Der Streifen rutscht, je nachdem ob die Spalte ganz links in rekordbox offen oder zugeklappt ist."""
    m = np.median(np.asarray(a[60:min(720, a.shape[0]), :460, :3]).max(axis=2), axis=0) if a.shape[0] > 100 else np.zeros(0); n = 0
    for x, v in enumerate(m):
        n = n + 1 if 18 <= v <= 60 else 0
        if n == 6: return x - 5 + 62
    return 92      # nicht erkannt: wie bisher
def tree_focus(a, left): x = tree_x(a); return bool(bands(blue(a[:, x:max(x + 10, left - 60)].astype(int)), 0.5))
def norm(s): return re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFKD", s.replace("Ø", "O").replace("ø", "o").replace("ß", "ss")).lower())

def fields(line, cols):
    """Wörter einer Zeile auf die Spalten verteilen"""
    c = {}
    for v in sorted(line, key=lambda v: v["x"]):
        k = ([k for x, k in cols if x - 16 <= v["x"]] or ["?"])[-1]; c[k] = (c.get(k, "") + " " + v["t"]).strip()
    return c
def read_rows(a, g, ys, ocr):
    """Texterkennung nur für einzelne Zeilen (Streifen untereinander gesetzt)"""
    H = 46; s = np.full((H * len(ys) + 20, g["x1"] - g["x0"] + 40, 3), 20, np.uint8)
    for i, y in enumerate(ys):
        z = a[max(0, y - 18):y + 19, g["x0"]:g["x1"]]; s[10 + i * H:10 + i * H + z.shape[0], 20:20 + z.shape[1]] = z
    L = [[] for _ in ys]
    for x, y, w, h, t in ocr.words(Image.fromarray(s)):
        i = int((y + h / 2 - 10) // H)
        if 0 <= i < len(ys): L[i].append({"x": x - 20 + g["x0"], "t": t})
    return [{k: c.get(k, "") for k in ("title", "artist", "bpm", "dur", "key")} for c in (fields(l, g["cols"]) for l in L)]
def divider(a):
    """durchgehend schwarzer Streifen zwischen Ordnerbaum und Trackliste"""
    x0, x1 = int(a.shape[1] * 0.12), int(a.shape[1] * 0.5); m = a[:, x0:x1].max(axis=(0, 2)) < 14; n = 0
    for i, v in enumerate(m):
        n = n + 1 if v else 0
        if n == 4: return x0 + i
    return None
def parse(img, words):
    """Bild + erkannte Wörter -> {'focus','rows','sel','tree','tree_sel','title','count'}"""
    a = np.asarray(img)[..., :3].astype(int)
    W = [dict(x=w[0], y=w[1], w=w[2], h=w[3], cy=w[1] + w[3] / 2, t=w[4]) for w in words]
    heads = [w for w in W if w["t"].lower().startswith("bpm")]
    if not heads:              # z. B. Genre-Kacheln bei SoundCloud: nur der Ordnerbaum ist lesbar
        left = LEFT[0] or int(a.shape[1] * 0.2436); tree, tsel = read_tree(a, W, left)
        if not tree: return None
        return {"focus": "tree" if tree_focus(a, left) else "none", "geo": None, "rows": [], "sel": None, "tree": tree, "tree_sel": tsel, "title": tree[tsel]["name"] if tsel is not None else "", "count": None}
    hy = min(heads, key=lambda w: w["y"])["cy"]; cols = []; div = divider(a) or 0      # "Search Tracks" im Baum kann auf Höhe der Spaltenköpfe stehen
    for w in sorted((w for w in W if abs(w["cy"] - hy) < 12 and w["x"] >= div), key=lambda w: w["x"]):
        k = next((k for k, v in HEAD.items() if w["t"].lower().startswith(v)), "?"); cols.append((w["x"], k))
    xt = min([x for x, k in cols if k in ("title", "artist", "bpm")] or [0])
    left = min([x for x, k in cols if k in ("preview", "art", "title")] or [xt]) - 14     # linker Rand der Liste
    num = next((w for w in W if 18 < hy - w["cy"] < 70 and re.match(r"^\(\d+", w["t"])), None); tl = [num] if num else []
    for w in sorted((w for w in W if num and abs(w["cy"] - num["cy"]) < 14 and div <= w["x"] < num["x"]), key=lambda w: -w["x"]):
        if tl[0]["x"] - w["x"] - w["w"] > 40: break
        tl.insert(0, w)
    label = " ".join(w["t"] for w in tl); m = re.search(r"\((\d+)", label)
    if tl: left = min(left, tl[0]["x"] - 8)
    # Zeilen: überall dort, wo die BPM-Spalte eine Zahl hat
    bx = next(x for x, k in cols if k == "bpm"); bend = min([x for x, k in cols if x > bx + 20] or [bx + 200])
    rows = []; ys = []
    for cy in sorted(w["cy"] for w in W if w["cy"] > hy + 15 and bx - 16 <= w["x"] < bend - 8 and re.match(r"^\d{2,3}[.,]?\d", w["t"])):
        if not ys or cy - ys[-1] >= 14: ys.append(cy)
    if len(ys) > 2:            # fehlende Zeilen über den festen Zeilenabstand ergänzen
        pitch = float(np.median(np.diff(ys))); full = []
        pitch = float(np.mean([d / max(1, round(d / pitch)) for d in np.diff(ys)]))
        for y0, y1 in zip(ys, ys[1:]): full += [y0 + (y1 - y0) * k / max(1, round((y1 - y0) / pitch)) for k in range(max(1, round((y1 - y0) / pitch)))]
        full.append(ys[-1])
        while full[0] - pitch > hy + pitch * 0.55: full.insert(0, full[0] - pitch)
        while full[-1] + pitch * 1.45 < a.shape[0]: full.append(full[-1] + pitch)
        ys = full
    for cy in ys:
        w = {"cy": cy}
        c = fields([v for v in W if abs(v["cy"] - w["cy"]) < 13 and v["x"] >= left - 60], cols)
        y = int(w["cy"]); seg = a[max(0, y - 14):y + 14, xt:bend]
        green = ((seg[..., 1] > 200) & (seg[..., 0] < 60) & (seg[..., 2] < 60)).mean() > 0.004
        rows.append({"y": y, "title": c.get("title", ""), "artist": c.get("artist", ""), "bpm": c.get("bpm", ""), "dur": c.get("dur", ""), "key": c.get("key", ""), "loaded": bool(green)})
    while rows and not (rows[-1]["title"] or rows[-1]["bpm"]): rows.pop()        # Liste kürzer als der Bildschirm
    g = {"hy": int(hy), "left": left, "x0": xt - 4, "x1": min([x for x, k in cols if x > max([x for x, k in cols if k in ("key", "dur", "bpm")]) + 20] or [a.shape[1]]) - 8,
         "xb": bend, "cols": cols, "ys": [r["y"] for r in rows], "shape": a.shape}
    if div: left = max(left, div)
    g["left"] = left; sel, focus = selection(a, g); LEFT[0] = left; tree, tsel = read_tree(a, W, left)
    if not num and div:        # langer Name: rekordbox schneidet die Anzahl ab
        label = " ".join(w["t"] for w in sorted((w for w in W if 18 < hy - w["cy"] < 70 and div <= w["x"] < div + 520), key=lambda w: w["x"]))
    return {"focus": focus, "geo": g, "rows": rows, "sel": sel, "tree": tree, "tree_sel": tsel,
            "title": re.sub(r"\s*\(\d.*$", "", label).strip(), "count": int(m.group(1)) if m else None}
def read_mark(a, ocr):
    """nur die markierte Zeile im Ordnerbaum lesen -> Wörter mit Koordinaten des ganzen Bildes"""
    left = LEFT[0] or int(a.shape[1] * 0.2436); tx = tree_x(a); tr = a[:, tx:max(tx + 10, left - 60)].astype(int); b = (bands(blue(tr), 0.5) or bands(dim(tr), 0.5))[:1]
    if not b: return []
    y0, y1 = max(0, b[0][0] - 2), min(a.shape[0], b[0][1] + 2); x0, x1 = tx + 20, left - 60; z = a[y0:y1, x0:x1]
    s = np.full((3 * 46, z.shape[1] + 40, 3), 30, np.uint8); s[46:46 + z.shape[0], 20:20 + z.shape[1]] = z
    return [[x - 20 + x0, y - 46 + y0, w, h, t] for x, y, w, h, t in ocr.words(Image.fromarray(s))]
LEFT = [None]      # zuletzt gesehener linker Rand der Trackliste
def read_tree(a, W, left):
    """Ordnerbaum links"""
    tx = tree_x(a); tr = a[:, tx:max(tx + 10, left - 60)]; tb = bands(blue(tr), 0.5); td = bands(dim(tr), 0.5); tree = []; tsel = None; used = []
    for w in sorted((w for w in W if tx + 20 < w["x"] < left - 60 and w["cy"] > 36 and w["t"] not in ("Auth",)), key=lambda w: (w["cy"], w["x"])):
        if used and abs(used[-1]["cy"] - w["cy"]) < 12: used[-1]["ws"].append((w["x"], w["t"]))
        else: used.append(dict(w, ws=[(w["x"], w["t"])]))
    for u in used:             # Pfeil und Symbol vor dem Namen liest die Texterkennung als einzelne Zeichen
        ws = sorted(u["ws"])
        while len(ws) > 1 and (len(ws[0][1]) == 1 and not ws[0][1].isdigit() or re.match(r"^[1Il|]{1,3}[,.]$|^[^\w(&]+$", ws[0][1])): ws.pop(0)
        u["x"] = ws[0][0]; u["t"] = " ".join(t for _, t in ws)
    for w in used: tree.append({"x": w["x"], "y": int(w["cy"]), "name": re.sub(r"( [vV>])+$", "", re.sub(r"^[^\w(]+ ?|^[vV>] ", "", w["t"]))})
    for s in (tb or td)[:1]: tsel = next((i for i, r in enumerate(tree) if s[0] - 4 <= r["y"] <= s[1] + 4), None)
    return tree, tsel

def match(row, lib):
    """Zeile -> Eintrag der Stick-Bibliothek über BPM, Dauer, Key und (abgeschnittenen) Titel"""
    try: bpm = float(re.sub(r"[^\d.]", "", row["bpm"].replace(",", ".").replace("O", "0")))
    except ValueError: bpm = None
    d = re.match(r"^(\d+)[:.;](\d\d)", row["dur"].replace("O", "0")); dur = int(d.group(1)) * 60 + int(d.group(2)) if d else None
    t = norm(row["title"]); best, bs = None, 0
    if dur is not None: lib = [e for e in lib if abs(e["dur"] - dur) <= 1]      # Dauer passt immer, spart den teuren Titelvergleich
    for e in lib:
        s = 0
        if bpm is not None: s += 2 if abs(e["bpm"] - bpm) < 0.011 else 1 if abs(e["bpm"] * 10 - bpm) < 0.2 or abs(e["bpm"] * 100 - bpm) < 1.1 else -2
        if dur is not None: s += 2 if abs(e["dur"] - dur) <= 1 else -2
        if row["key"] and norm(row["key"]) == norm(e["key"] or ""): s += 1
        if t:
            n = norm(e["title"])[:len(t)]; q = difflib.SequenceMatcher(None, t, n).ratio(); s += 4 * q - 1
            if q < 0.7 and "rekordbox/share" in e["dir"].replace("\\", "/"): continue      # große Sammlung: gleiche BPM, Dauer und Tonart kommen dort auch bei fremden Titeln vor
        if s > bs: best, bs = e, s
    return best if bs >= 4.2 else None
