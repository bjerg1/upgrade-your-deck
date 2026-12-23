"""Reads the sections of rekordbox analysis files (ANLZ0000.DAT/.EXT/.2EX): waveforms, beatgrid, path and cues."""
import struct

def tags(path):
    b = open(path, "rb").read()
    hl = struct.unpack(">I", b[4:8])[0]
    off, out = hl, {}
    while off + 12 <= len(b):
        fourcc = b[off:off+4].decode("latin1")
        lh, lt = struct.unpack(">II", b[off+4:off+12])
        out.setdefault(fourcc, []).append(b[off:off+lt])
        off += lt
    return out

def ppth(t):
    raw = t["PPTH"][0]; lh = struct.unpack(">I", raw[4:8])[0]
    return raw[lh:].decode("utf-16-be").rstrip("\x00")

def entries(raw):
    lh = struct.unpack(">I", raw[4:8])[0]
    return raw[lh:]

def cues(t):
    out = []
    for raw in t.get("PCO2", []):
        lh = struct.unpack(">I", raw[4:8])[0]
        typ = struct.unpack(">I", raw[12:16])[0]; n = struct.unpack(">H", raw[16:18])[0]
        off = lh
        for _ in range(n):
            ll = struct.unpack(">I", raw[off+8:off+12])[0]
            e = raw[off:off+ll]
            hot = struct.unpack(">I", e[12:16])[0]; kind = e[16]
            ms = struct.unpack(">I", e[20:24])[0]; loop = struct.unpack(">I", e[24:28])[0]
            col = None
            if len(e) >= 0x2c:
                lc = struct.unpack(">I", e[0x28:0x2c])[0]
                cp = 0x2c + lc
                if len(e) >= cp + 4: col = list(e[cp+1:cp+4])
            out.append({"hot": hot, "type": kind, "ms": ms, "loop_ms": loop if kind == 2 else None, "rgb": col, "memory": typ == 0})
            off += ll
    return out
