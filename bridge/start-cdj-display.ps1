# Startet die CDJ-Anzeige: Live-Bruecke zu rekordbox 7.2.8 + je ein Vollbild-Fenster auf den beiden kleinen Monitoren.
# Aufruf:  powershell -ExecutionPolicy Bypass -File start-cdj-display.ps1   [-Swap]   (-Swap = Deck 1 und 2 tauschen die Monitore, wird gemerkt; erneut -Swap tauscht zurueck)
param([switch]$Swap, [switch]$NurNachVorn)
$dir = $PSScriptRoot
$chrome = "$env:ProgramFiles\Google\Chrome\Application\chrome.exe"
Add-Type @"
using System; using System.Runtime.InteropServices; using System.Collections.Generic;
public class CdjWin {
  public delegate bool EW(IntPtr h, IntPtr l); public delegate bool EM(IntPtr m, IntPtr d, ref RECT r, IntPtr l);
  [StructLayout(LayoutKind.Sequential)] public struct RECT { public int L, T, R, B; }
  [DllImport("user32.dll")] static extern IntPtr SetThreadDpiAwarenessContext(IntPtr v);
  [DllImport("user32.dll")] static extern bool EnumWindows(EW p, IntPtr l);
  [DllImport("user32.dll")] static extern bool EnumDisplayMonitors(IntPtr a, IntPtr b, EM p, IntPtr l);
  [DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr h);
  [DllImport("user32.dll")] static extern bool IsIconic(IntPtr h);
  [DllImport("user32.dll")] static extern bool ShowWindow(IntPtr h, int c);
  [DllImport("user32.dll")] static extern int GetWindowTextLength(IntPtr h);
  [DllImport("user32.dll")] static extern bool GetWindowRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] static extern bool SetWindowPos(IntPtr h, IntPtr a, int x, int y, int w, int e, uint f);
  [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr h, out uint p);
  // Nebenmonitore in echten Pixeln (Hauptmonitor = 0,0), von links nach rechts
  public static List<int[]> Small() { SetThreadDpiAwarenessContext((IntPtr)(-4)); var o = new List<int[]>();
    EnumDisplayMonitors(IntPtr.Zero, IntPtr.Zero, delegate(IntPtr m, IntPtr d, ref RECT r, IntPtr l) { if (r.L != 0 || r.T != 0) o.Add(new int[] { r.L, r.T, r.R - r.L, r.B - r.T }); return true; }, IntPtr.Zero);
    o.Sort(delegate(int[] a, int[] b) { return a[0].CompareTo(b[0]); }); return o; }
  public static IntPtr Find(uint pid) { IntPtr f = IntPtr.Zero;
    EnumWindows(delegate(IntPtr h, IntPtr l) { uint p; GetWindowThreadProcessId(h, out p); if (p == pid && IsWindowVisible(h) && GetWindowTextLength(h) > 0) { f = h; return false; } return true; }, IntPtr.Zero); return f; }
  // ueber die Windows-Taskleiste heben (die liegt selbst "immer im Vordergrund")
  public static void Top(IntPtr h) { SetWindowPos(h, (IntPtr)(-2), 0, 0, 0, 0, 0x13); SetWindowPos(h, (IntPtr)(-1), 0, 0, 0, 0, 0x13); }
  public static bool Place(IntPtr h, int[] m) { SetThreadDpiAwarenessContext((IntPtr)(-4)); if (IsIconic(h)) ShowWindow(h, 9);
    SetWindowPos(h, (IntPtr)(-1), m[0], m[1], m[2], m[3], 0x30); System.Threading.Thread.Sleep(300);
    RECT r; GetWindowRect(h, out r); return r.L == m[0] && r.T == m[1] && r.R - r.L == m[2] && r.B - r.T == m[3]; }
}
"@
function Get-DeckChrome([int]$d) { Get-CimInstance Win32_Process -Filter "Name='chrome.exe'" | Where-Object { "$($_.CommandLine)".Contains("$dir\browser-profiles\deck$d") -and $_.CommandLine -notlike '*--type=*' } | Select-Object -First 1 }

if ($NurNachVorn) { foreach ($deck in 1, 2) { $p = Get-DeckChrome $deck; if ($p) { [CdjWin]::Top([CdjWin]::Find([uint32]$p.ProcessId)) } }; Write-Host 'windows brought to front'; return }

# 1) Bruecke starten, falls sie noch nicht laeuft
$up = $false
try { Invoke-WebRequest -UseBasicParsing -TimeoutSec 1 http://127.0.0.1:8766/state | Out-Null; $up = $true } catch {}
if (-not $up) {
  Start-Process -WindowStyle Hidden -FilePath python -ArgumentList '-u', "$dir\rkbx_live.py", '--usb' -WorkingDirectory $dir `
    -RedirectStandardOutput "$dir\live.log" -RedirectStandardError "$dir\live-err.log"
  Start-Sleep -Seconds 2
}

# 2) Pro kleinem Monitor ein eigenes Chrome-Fenster (eigenes Profil) im Kiosk-Vollbild, danach fest platzieren und pruefen
$small = [CdjWin]::Small()
$swapFile = "$dir\monitore-getauscht.txt"
if ($Swap) { if (Test-Path $swapFile) { Remove-Item $swapFile } else { Set-Content $swapFile 'swapped' } }
if ((Test-Path $swapFile) -and $small.Count -ge 2) { $small = @($small[1], $small[0]) }
if ($small.Count -lt 2) { Write-Host "Only $($small.Count) extra monitor(s) found" }
for ($i = 0; $i -lt [Math]::Min(2, $small.Count); $i++) {
  $deck = $i + 1; $m = $small[$i]
  $old = Get-DeckChrome $deck
  if ($old) { Stop-Process -Id $old.ProcessId -Force; Start-Sleep -Milliseconds 800 }
  $url = "http://localhost:8766/neu.html?deck=$deck&v=$([DateTime]::Now.Ticks)"
  Start-Process -FilePath $chrome -ArgumentList "--user-data-dir=`"$dir\browser-profiles\deck$deck`"", '--no-first-run', '--no-default-browser-check',
    "--window-position=$($m[0]),$($m[1])", "--window-size=$($m[2]),$($m[3])", '--kiosk', "--app=$url"
  $ok = $false
  for ($t = 0; $t -lt 20 -and -not $ok; $t++) {
    Start-Sleep -Milliseconds 500
    $p = Get-DeckChrome $deck; if (-not $p) { continue }
    $h = [CdjWin]::Find([uint32]$p.ProcessId); if ($h -eq [IntPtr]::Zero) { continue }
    if ($t -ge 2) { $ok = [CdjWin]::Place($h, $m) }
  }
  Write-Host "Deck $deck -> Monitor $($m[0]),$($m[1]) $($m[2])x$($m[3]): $(if ($ok) { 'ok' } else { 'NOT placed' })"
}
Start-Sleep -Seconds 2
foreach ($deck in 1, 2) { $p = Get-DeckChrome $deck; if ($p) { $h = [CdjWin]::Find([uint32]$p.ProcessId); if ($h -ne [IntPtr]::Zero) { [CdjWin]::Top($h) } } }
Write-Host "Deck display started. To quit, run Stop.cmd."
