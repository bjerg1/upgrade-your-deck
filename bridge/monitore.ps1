# Welche Bildschirme bekommen ein Deck? Wird von start-alles.ps1 und start-cdj-display.ps1 eingebunden.
#   Normal: alle ausser dem Hauptbildschirm. Gibt es nur ein oder zwei kleine Bildschirme (z. B. Mini-PC ohne Monitor),
#   bekommen alle ein Deck, und rekordbox liegt dahinter ueber die ganze Breite.
if (-not ('CdjMon' -as [type])) { Add-Type @"
using System; using System.Runtime.InteropServices; using System.Collections.Generic;
public class CdjMon {
  public delegate bool EW(IntPtr h, IntPtr l); public delegate bool EM(IntPtr m, IntPtr d, ref RECT r, IntPtr l);
  [StructLayout(LayoutKind.Sequential)] public struct RECT { public int L, T, R, B; }
  [DllImport("user32.dll")] static extern IntPtr SetThreadDpiAwarenessContext(IntPtr v);
  [DllImport("user32.dll")] static extern bool EnumWindows(EW p, IntPtr l);
  [DllImport("user32.dll")] static extern bool EnumDisplayMonitors(IntPtr a, IntPtr b, EM p, IntPtr l);
  [DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr h);
  [DllImport("user32.dll")] static extern bool IsZoomed(IntPtr h);
  [DllImport("user32.dll")] static extern bool IsIconic(IntPtr h);
  [DllImport("user32.dll")] static extern bool ShowWindow(IntPtr h, int c);
  [DllImport("user32.dll")] static extern bool GetWindowRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] static extern bool SetWindowPos(IntPtr h, IntPtr a, int x, int y, int w, int e, uint f);
  [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr h, out uint p);
  [StructLayout(LayoutKind.Sequential)] public struct WP { public int len, flags, cmd, x1, y1, x2, y2; public RECT n; }
  [DllImport("user32.dll")] static extern bool GetWindowPlacement(IntPtr h, ref WP p);
  // alle Bildschirme in echten Pixeln: links, oben, Breite, Hoehe
  public static List<int[]> All() { var old = SetThreadDpiAwarenessContext((IntPtr)(-4)); var o = new List<int[]>();
    EnumDisplayMonitors(IntPtr.Zero, IntPtr.Zero, delegate(IntPtr m, IntPtr d, ref RECT r, IntPtr l) { o.Add(new int[] { r.L, r.T, r.R - r.L, r.B - r.T }); return true; }, IntPtr.Zero);
    SetThreadDpiAwarenessContext(old); return o; }
  // groesstes sichtbares Fenster eines Programms; ein minimiertes zaehlt mit seiner normalen Groesse
  public static IntPtr Biggest(uint pid) { IntPtr f = IntPtr.Zero; long g = 0;
    EnumWindows(delegate(IntPtr h, IntPtr l) { uint p; RECT r; GetWindowThreadProcessId(h, out p); if (p == pid && IsWindowVisible(h) && GetWindowRect(h, out r)) { if (IsIconic(h)) { WP w = new WP(); w.len = 44; if (GetWindowPlacement(h, ref w)) r = w.n; } long a = (long)(r.R - r.L) * (r.B - r.T); if (a > g) { g = a; f = h; } } return true; }, IntPtr.Zero); return f; }
  // Fenster auf einen Bereich legen, ohne es nach vorn zu holen
  public static bool Lay(IntPtr h, int x, int y, int w, int e) { var old = SetThreadDpiAwarenessContext((IntPtr)(-4)); RECT r; GetWindowRect(h, out r);
    if (r.L != x || r.T != y || r.R - r.L != w || r.B - r.T != e) { if (IsZoomed(h) || IsIconic(h)) ShowWindow(h, 9); SetWindowPos(h, IntPtr.Zero, x, y, w, e, 0x14); System.Threading.Thread.Sleep(400); GetWindowRect(h, out r); }
    SetThreadDpiAwarenessContext(old); return r.R - r.L >= w * 9 / 10; }
}
"@ }
# Wie weit muss das Fenster nach oben, damit die Library ganz im Bild ist? -1 = passt gar nicht
function Get-Schub([int]$LibOben, [int]$LibHoehe, [int]$Oben, [int]$Hoehe) { if ($LibHoehe -le 0 -or $LibHoehe -gt $Hoehe) { return -1 }; [Math]::Max(0, $LibOben + $LibHoehe - $Oben - $Hoehe) }
# rekordbox hinter die Decks legen. Es hat eine Mindesthoehe (768 Pixel bei 100 % Skalierung) und ragt auf kleinen Bildschirmen unten hinaus;
# was ausserhalb liegt, zeichnet rekordbox nicht. Deshalb nach oben schieben, bis die Library am unteren Rand endet.
function Set-RekordboxDahinter([int]$Id, $r, [string]$dir) {
  $h = [CdjMon]::Biggest([uint32]$Id); if (-not [CdjMon]::Lay($h, $r[0], $r[1], $r[2], $r[3])) { return $false }
  Start-Sleep -Milliseconds 800; Push-Location $dir; $b = "$(python -X utf8 bereit.py $Id --bereich)" -split ' '; Pop-Location; if ($b.Count -lt 5) { return $false }
  $s = Get-Schub $b[1] $b[3] $r[1] $r[3]; if ($s -lt 0) { return $false }
  if ($s -gt 0) { return [CdjMon]::Lay($h, $r[0], ($r[1] - $s), $r[2], [int]$b[4]) }
  $true
}
function Get-DeckMonitore($Alle, [switch]$AllScreens) {
  $m = @($Alle | ForEach-Object { [pscustomobject]@{ X = $_[0]; Y = $_[1]; W = $_[2]; H = $_[3]; Haupt = ($_[0] -eq 0 -and $_[1] -eq 0) } } | Sort-Object X, Y)
  $gross = @($m | Where-Object { $_.W -gt 1280 -or $_.H -gt 800 }).Count
  $ohne = $m.Count -ge 1 -and $m.Count -le 2 -and ($AllScreens -or $gross -eq 0)
  $b = $null      # Platz fuer rekordbox: beide Bildschirme zusammen, wenn sie gleich hoch nebeneinander stehen, sonst der Hauptbildschirm
  if ($ohne) { $h = $m | Where-Object { $_.Haupt } | Select-Object -First 1
    if ($m.Count -eq 2 -and $m[0].Y -eq $m[1].Y -and $m[0].H -eq $m[1].H -and $m[0].X + $m[0].W -eq $m[1].X) { $b = @($m[0].X, $m[0].Y, ($m[0].W + $m[1].W), $m[0].H) } else { $b = @($h.X, $h.Y, $h.W, $h.H) } }
  [pscustomobject]@{ Ohne = $ohne; Anzahl = $m.Count; Decks = @($m | Where-Object { $ohne -or -not $_.Haupt }); Rekordbox = $b }
}
