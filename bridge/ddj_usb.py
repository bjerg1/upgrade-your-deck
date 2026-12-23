"""Passiver Mitleser: Jog-Display-Berichte, die rekordbox an den DDJ-1000 schickt (USB-Endpunkt 0x06, 64 Byte).
Bericht 0x21 pro Deck (aus dem Mixer-Projekt, mixer/DESIGN.md):
  Byte 0 Deck (0x10/0x20/...), 1 = 0x21, 4 = Tempobereich (0x11/21/31/41 = ±6/10/16/WIDE),
  Byte 21 BPM ganzzahlig, 22 Zehntel × 16, Byte 23/24 Tempo-Abweichung int16 LE in % × 100."""
import struct, os as _os, time as _time

RANGES = {1: '6', 2: '10', 3: '16', 4: 'WIDE'}   # oberes Nibble von Byte 4; die unteren Bits sind andere Flags

def pcap_records(f):
    """liest einen klassischen pcap-Strom (auch aus einer Pipe)"""
    def need(n):
        b = b''
        while len(b) < n:
            c = f.read(n - len(b))
            if not c: return None
            b += c
        return b
    gh = need(24)
    if not gh: return
    le = gh[:4] == b'\xd4\xc3\xb2\xa1'
    E = '<' if le else '>'
    while True:
        h = need(16)
        if not h: return
        ts, tu, incl, _ = struct.unpack(E + 'IIII', h)
        d = need(incl)
        if d is None: return
        yield ts + tu / 1e6, d

def decode(pkt):
    """USBPcap-Paket -> (deck, info) für Tempo-Berichte, sonst None"""
    if len(pkt) < 27: return None
    hlen = struct.unpack_from('<H', pkt, 0)[0]
    if pkt[16] & 1 or (pkt[21] & 0x7F) != 0x06: return None      # nur Host -> Gerät, Endpunkt 6
    d = pkt[hlen:]
    if len(d) < 25 or d[1] != 0x21: return None
    deck = d[0] >> 4
    if not 1 <= deck <= 4: return None
    pct = struct.unpack_from('<h', d, 23)[0] / 100
    # Loop (gemessen 16.12.): Byte 25–27 Loop-In, 28–30 Loop-Out in ms (24 Bit LE);
    # Bit 7 von Byte 27 gesetzt = kein Loop aktiv, Byte 10 ≠ 0 solange der Loop läuft
    lin = (d[25] | d[26] << 8 | (d[27] & 0x7F) << 16) / 1000
    lout = (d[28] | d[29] << 8 | d[30] << 16) / 1000
    loop = [lin, lout] if not d[27] & 0x80 and d[10] and 0 < lin < lout else None
    # Position und Länge (gemessen 19.12. auf allen vier Decks): Minute, Sekunde, ms (16 Bit LE) ab Byte 11 bzw. 15
    pos = d[11] * 60 + d[12] + (d[13] | d[14] << 8) / 1000; dur = d[15] * 60 + d[16] + (d[17] | d[18] << 8) / 1000
    return deck, {"pos": pos, "dur": dur, "bpm": d[21] + (d[22] >> 4) / 10, "pct": pct, "range": RANGES.get((d[4] >> 4) & 7), "loop": loop}

def layer(pkt):
    """welches Deck links und rechts am DDJ gewählt ist (DECK-Tasten) -> [1|3, 2|4], sonst None
    Byte 4 im Statuspaket (Kanal 7): C9 = 1/2, D1 = 3/2, CA = 1/4, D2 = 3/4"""
    if len(pkt) < 32 or pkt[21] != 0x87 or not pkt[16] & 1: return None
    d = pkt[struct.unpack_from('<H', pkt, 0)[0]:]
    if len(d) < 5 or d[0] != 0x00 or d[1] != 0x20: return None
    li, re = {0x08: 1, 0x10: 3}.get(d[4] & 0x18), {0x01: 2, 0x02: 4}.get(d[4] & 0x03)
    return [li, re] if li and re else None

def midi_in(pkt):
    """MIDI-Nachrichten DDJ -> Rechner als (Status, Daten1, Daten2)"""
    if len(pkt) < 31 or not pkt[16] & 1 or pkt[22] != 3 or not pkt[21] & 0x80: return []
    d = pkt[struct.unpack_from('<H', pkt, 0)[0]:]
    if len(d) > 512: return []
    return [(d[i + 1], d[i + 2], d[i + 3]) for i in range(0, len(d) - 3, 4) if d[i] in (0x08, 0x09, 0x0B)]

HIDLOG = None      # Pfad setzen, um Änderungen im Statuspaket (USB-Kanal 7) und BROWSE-Nachrichten mitzuschreiben; Ergebnis 19.12.: links/rechts ist bei Drehen und BACK nicht zu unterscheiden
_hid = {}
def hid_probe(pkt):
    """schreibt nur Unterschiede; darf nie einen Fehler nach außen geben, sonst endet der Mitschnitt"""
    try:
        if len(pkt) > 27 and pkt[21] == 0x87 and pkt[16] & 1:
            d = pkt[struct.unpack_from('<H', pkt, 0)[0]:]
            if not d: return
            old = _hid.get(d[0])
            if old == d: return
            _hid["n"] = _hid.get("n", 0) + 1
            if _hid["n"] > 4000: return                # Obergrenze, damit beim Auflegen nichts vollläuft
            with open(HIDLOG, "a") as f:
                if old is None or len(old) != len(d): f.write("%.3f START %s\n" % (_time.time(), d.hex(" ")))
                else: f.write("%.3f H%02x %s\n" % (_time.time(), d[0], " ".join("%d:%02x>%02x" % (i, a, b) for i, (a, b) in enumerate(zip(old, d)) if a != b)))
            _hid[d[0]] = d
        else:
            m = [x for x in midi_in(pkt) if x[0] in (0xB6, 0x96)]
            if m:
                with open(HIDLOG, "a") as f: f.write("%.3f MIDI %s\n" % (_time.time(), " | ".join("%02x %02x %02x" % x for x in m)))
    except Exception: pass

def knob(pkt):
    if HIDLOG: hid_probe(pkt)
    return _knob(pkt)
def _knob(pkt):
    """BROWSE-Bereich laut rekordbox' eigener DDJ-1000-Zuordnung -> Liste (Art, Wert)
    turn = blättern, zoom = SHIFT+drehen (Waveform-Zoom aller Decks), load = Deck 1-4, back, view"""
    out = []
    for st, a, v in midi_in(pkt):
        if st == 0xB6 and a in (0x40, 0x64) and v: out.append(("zoom" if a == 0x64 else "turn", v if v < 64 else v - 128))
        elif st == 0x96 and v:
            if 0x46 <= a <= 0x49: out.append(("load", a - 0x45))
            elif a == 0x65: out.append(("back", 0))
            elif a == 0x7A: out.append(("view", 0))
            elif a == 0x68: out.append(("mode", 0))      # SHIFT+VIEW
    return out

if __name__ == '__main__':
    import sys, collections
    last = {}; kinds = collections.Counter(); n = 0
    with open(sys.argv[1], 'rb') as f:
        for t, p in pcap_records(f):
            n += 1
            if len(p) >= 27:
                hl = struct.unpack_from('<H', p, 0)[0]
                if not p[16] & 1 and (p[21] & 0x7F) == 6 and len(p) > hl + 1: kinds[p[hl:hl + 2].hex()] += 1
            r = decode(p)
            if r and last.get(r[0]) != r[1]:
                last[r[0]] = r[1]; print("%.3f deck %d %s" % (t, *r))
    print(n, "Pakete; Berichtstypen an EP6:", kinds.most_common(8))
