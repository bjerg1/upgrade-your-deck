"""Track-Erkennung über das Beatgrid: rekordbox schickt es beim Laden komplett an den DDJ-1000 (Bericht 0x2F).
Index aller ANLZ-Dateien (PC-Bibliothek + Sticks): Grid-Bytes -> Ordner. Liest nur Dateien, weder rekordbox noch master.db."""
import os, glob, json, struct, time, hashlib, threading
SHARE = os.path.join(os.environ["APPDATA"], "Pioneer", "rekordbox", "share")
CACHE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "grid-cache.json")

def grid_bytes(dat):
    """PQTZ -> dieselbe 4-Byte-Form wie im USB-Bericht: [Beat][Zeit ms 24 Bit LE]"""
    with open(dat, "rb") as f: b = f.read()
    if b[:4] != b"PMAI": return b""
    off = struct.unpack(">I", b[4:8])[0]
    while off + 12 <= len(b):
        tag = b[off:off + 4]; lh, lt = struct.unpack(">II", b[off + 4:off + 12])
        if lt <= 0: break
        if tag == b"PQTZ":
            q = b[off + lh:off + lt]
            return b"".join(bytes([be & 0xFF]) + ms.to_bytes(4, "little")[:3] for be, _, ms in struct.iter_unpack(">HHI", q[:len(q) // 8 * 8]))
        off += lt
    return b""

def key(g): return hashlib.md5(g).hexdigest()
def sticks():
    return [f"{c}:" for c in "DEFGHIJKLMNOPQRSTUVWXYZ" if os.path.isdir(f"{c}:/PIONEER/USBANLZ")]

class Index:
    def __init__(self): self.map = {}; self.lock = threading.Lock(); self.ready = False; self.last = 0
    def build(self):
        with self.lock:
            t0 = time.time(); new = {}; n = 0
            try: cache = json.load(open(CACHE_FILE))
            except Exception: cache = {}
            fresh = {}
            for root in [SHARE + "/PIONEER/USBANLZ"] + [s + "/PIONEER/USBANLZ" for s in sticks()]:
                for dp, dn, fn in os.walk(root):
                    if "ANLZ0000.DAT" not in fn: continue
                    p = os.path.join(dp, "ANLZ0000.DAT").replace("\\", "/")
                    try:
                        st = os.stat(p); sig = [st.st_size, int(st.st_mtime)]
                        c = cache.get(p)
                        k = c[1] if c and c[0] == sig else (lambda g: key(g) if len(g) >= 16 else "")(grid_bytes(p))
                        fresh[p] = [sig, k]; n += 1
                        if k: new.setdefault(k, []).append(dp.replace("\\", "/"))
                    except OSError: continue
            self.map = new; self.ready = True; self.last = time.time()
            try: json.dump(fresh, open(CACHE_FILE, "w"))
            except OSError: pass
            return n, time.time() - t0
    def find(self, g): return self.map.get(key(g), [])

class GridAssembler:
    """setzt die 0x2F-Berichte eines Decks zusammen; liefert das fertige Grid (b'' = Deck leer)"""
    def __init__(self): self.parts = {}
    def feed(self, d):
        deck = d[0] >> 4; idx, total = struct.unpack_from("<HH", d, 2)
        if idx == 1: self.parts[deck] = (total, {})
        if deck not in self.parts or self.parts[deck][0] != total: return None
        self.parts[deck][1][idx] = bytes(d[6:64])
        got = self.parts[deck][1]
        if idx != total: return None
        del self.parts[deck]
        if len(got) != total: return None
        raw = b"".join(got[i] for i in range(1, total + 1))
        n = struct.unpack_from("<H", raw, 0)[0]; out = raw[2:2 + 4 * n]      # [Anzahl u16][Beat, ms 24 Bit] × Anzahl
        if len(out) != 4 * n: return None
        return deck, bytes(out)

if __name__ == "__main__":
    import sys
    ix = Index(); print("Index:", "%d Dateien in %.1f s" % ix.build(), len(ix.map), "Grids,", sum(len(v) > 1 for v in ix.map.values()), "mehrfach")
