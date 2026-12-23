"""Höhe der rekordbox-Library in Pixeln (0 = Hauptfenster noch nicht da). Schaut nur nach, für start-alles.ps1."""
import ctypes, sys, browse_reader as B
ctypes.windll.user32.SetProcessDPIAware(); r = B.browser_rect(int(sys.argv[1])); print(r[3] if r and r[2] > 1500 else 0)
