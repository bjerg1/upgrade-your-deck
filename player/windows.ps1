# Finds, places and closes the windows on the extra monitors. Used by start.ps1 and stop.ps1.
if (-not ('Screens' -as [type])) { Add-Type @"
using System; using System.Runtime.InteropServices; using System.Collections.Generic;
public class Screens {
  public delegate bool EW(IntPtr h, IntPtr l); public delegate bool EM(IntPtr m, IntPtr d, ref RECT r, IntPtr l);
  [StructLayout(LayoutKind.Sequential)] public struct RECT { public int L, T, R, B; }
  [DllImport("user32.dll")] static extern IntPtr SetThreadDpiAwarenessContext(IntPtr v);
  [DllImport("user32.dll")] static extern bool EnumWindows(EW p, IntPtr l);
  [DllImport("user32.dll")] static extern bool EnumDisplayMonitors(IntPtr a, IntPtr b, EM p, IntPtr l);
  [DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr h);
  [DllImport("user32.dll")] static extern int GetWindowTextLength(IntPtr h);
  [DllImport("user32.dll")] static extern bool GetWindowRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] static extern bool SetWindowPos(IntPtr h, IntPtr a, int x, int y, int w, int e, uint f);
  [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr h, out uint p);
  // all monitors in real pixels: left, top, width, height
  public static List<int[]> All() { var old = SetThreadDpiAwarenessContext((IntPtr)(-4)); var o = new List<int[]>();
    EnumDisplayMonitors(IntPtr.Zero, IntPtr.Zero, delegate(IntPtr m, IntPtr d, ref RECT r, IntPtr l) { o.Add(new int[] { r.L, r.T, r.R - r.L, r.B - r.T }); return true; }, IntPtr.Zero);
    SetThreadDpiAwarenessContext(old); return o; }
  public static IntPtr Find(uint pid) { IntPtr f = IntPtr.Zero;
    EnumWindows(delegate(IntPtr h, IntPtr l) { uint p; GetWindowThreadProcessId(h, out p); if (p == pid && IsWindowVisible(h) && GetWindowTextLength(h) > 0) { f = h; return false; } return true; }, IntPtr.Zero); return f; }
  // above the taskbar, which is always on top itself
  public static bool Place(IntPtr h, int[] m) { var old = SetThreadDpiAwarenessContext((IntPtr)(-4));
    SetWindowPos(h, (IntPtr)(-1), m[0], m[1], m[2], m[3], 0x30); System.Threading.Thread.Sleep(300); RECT r; GetWindowRect(h, out r);
    SetThreadDpiAwarenessContext(old); return r.L == m[0] && r.T == m[1] && r.R - r.L == m[2] && r.B - r.T == m[3]; }
}
"@ }
function Get-DeckWindow([string]$dir, [int]$deck) { Get-CimInstance Win32_Process -Filter "Name='chrome.exe'" | Where-Object { $_.CommandLine -and $_.CommandLine.Contains("$dir\data\chrome\deck$deck") -and -not $_.CommandLine.Contains('--type=') } | Select-Object -First 1 }
function Stop-DeckWindows([string]$dir) { foreach ($d in 1, 2) { $p = Get-DeckWindow $dir $d; if ($p) { Stop-Process -Id $p.ProcessId -Force -ErrorAction SilentlyContinue; Start-Sleep -Milliseconds 500 } } }
