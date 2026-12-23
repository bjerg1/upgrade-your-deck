"""Titel der rekordbox-Sammlung samt SoundCloud/Spotify-Tracks (voller Titel, Tonart, Cover, Analyse-Ordner) aus einer KOPIE von master.db.
Wird einmal beim Start gelesen; rekordbox und die echte Datei bleiben unberührt."""
import os, shutil, tempfile
APP = os.path.join(os.environ["APPDATA"], "Pioneer", "rekordbox")
CAM = {}
for i, (dur, moll) in enumerate(zip("B F# Db Ab Eb Bb F C G D A E".split(), "Abm Ebm Bbm Fm Cm Gm Dm Am Em Bm F#m Dbm".split())): CAM[dur] = f"{i + 1}B"; CAM[moll] = f"{i + 1}A"
CAM.update({"Gb": "2B", "C#": "3B", "G#": "4B", "D#": "5B", "A#": "6B", "G#m": "1A", "D#m": "2A", "A#m": "3A", "Gbm": "11A", "C#m": "12A"})
def load(share):
    """Analyse-Ordner -> Titeldaten"""
    d = tempfile.mkdtemp(prefix="cdjsam"); out = {}
    try:
        for f in ("master.db", "master.db-wal"):
            if os.path.exists(os.path.join(APP, f)): shutil.copyfile(os.path.join(APP, f), os.path.join(d, f))
        from pyrekordbox.masterdb import MasterDatabase
        db = MasterDatabase(path=os.path.join(d, "master.db")); g = lambda o, a: getattr(o, a, None) if o is not None else None
        for c in db.get_content().all():
            if not c.AnalysisDataPath: continue
            k = g(c.Key, "ScaleName") or ""; p = share.replace("\\", "/") + os.path.dirname(c.AnalysisDataPath)
            out[p] = {"Title": c.Title or "", "ArtistName": g(c.Artist, "Name") or "", "KeyName": CAM.get(k, k), "ImagePath": c.ImagePath, "_bpm": (c.BPM or 0) / 100, "_dur": c.Length or 0}
        db.close()
    finally: shutil.rmtree(d, ignore_errors=True)
    return out
if __name__ == "__main__":
    import time, collections, rkbx_live as R; t = time.time(); s = load(R.SHARE); print(len(s), "Titel in %.1f s" % (time.time() - t), collections.Counter(v["KeyName"] for v in s.values()).most_common(30))
