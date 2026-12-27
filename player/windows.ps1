# Finds, places and closes the windows on the extra monitors. Used by start.ps1 and stop.ps1.
# The windows are found by their address, so those of another copy of the player are closed too.
if (-not ('Screens' -as [type])) { Add-Type @"
using System; using System.Runtime.InteropServices; using System.Collections.Generic;
public class Screens {
  public delegate bool EW(IntPtr h, IntPtr l); public delegate bool EM(IntPtr m, IntPtr d, ref RECT r, IntPtr l);
  [StructLayout(LayoutKind.Sequential)] public struct RECT { public int L, T, R, B; }
  [DllImport("user32.dll")] static extern IntPtr SetThreadDpiAwarenessContext(IntPtr v);
  [DllImport("user32.dll")] static extern bool EnumWindows(EW p, IntPtr l);
  [DllImport("user32.dll")] static extern bool EnumDisplayMonitors(IntPtr a, IntPtr b, EM p, IntPtr l);
  [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)] struct MI { public int cb; public RECT m, w; public uint f; [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 32)] public string dev; }
  [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)] struct DD { public int cb; [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 32)] public string name; [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 128)] public string text; public uint f; [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 128)] public string id; [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 128)] public string key; }
  [DllImport("user32.dll", CharSet = CharSet.Unicode)] static extern bool GetMonitorInfoW(IntPtr m, ref MI i);
  [DllImport("user32.dll", CharSet = CharSet.Unicode)] static extern bool EnumDisplayDevicesW(string d, uint n, ref DD o, uint f);
  [DllImport("user32.dll")] public static extern bool IsWindow(IntPtr h);
  [DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr h);
  [DllImport("user32.dll")] static extern int GetWindowTextLength(IntPtr h);
  [DllImport("user32.dll")] static extern bool GetWindowRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] static extern bool SetWindowPos(IntPtr h, IntPtr a, int x, int y, int w, int e, uint f);
  [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr h, out uint p);
  // all monitors in real pixels: left, top, width, height
  public static List<int[]> All() { var old = SetThreadDpiAwarenessContext((IntPtr)(-4)); var o = new List<int[]>();
    EnumDisplayMonitors(IntPtr.Zero, IntPtr.Zero, delegate(IntPtr m, IntPtr d, ref RECT r, IntPtr l) { o.Add(new int[] { r.L, r.T, r.R - r.L, r.B - r.T }); return true; }, IntPtr.Zero);
    SetThreadDpiAwarenessContext(old); return o; }
  // a fixed name for each monitor (model and connector), in the same order as All(). Positions change when the laptop is closed, this does not
  public static List<string> Ids() { var o = new List<string>();
    EnumDisplayMonitors(IntPtr.Zero, IntPtr.Zero, delegate(IntPtr m, IntPtr d, ref RECT r, IntPtr l) { var i = new MI(); i.cb = Marshal.SizeOf(i); var x = new DD(); x.cb = Marshal.SizeOf(x);
      o.Add(GetMonitorInfoW(m, ref i) && EnumDisplayDevicesW(i.dev, 0, ref x, 1) ? x.id : ""); return true; }, IntPtr.Zero); return o; }
  public static IntPtr Find(uint pid) { IntPtr f = IntPtr.Zero;
    EnumWindows(delegate(IntPtr h, IntPtr l) { uint p; GetWindowThreadProcessId(h, out p); if (p == pid && IsWindowVisible(h) && GetWindowTextLength(h) > 0) { f = h; return false; } return true; }, IntPtr.Zero); return f; }
  public static bool At(IntPtr h, int[] m) { var old = SetThreadDpiAwarenessContext((IntPtr)(-4)); RECT r; GetWindowRect(h, out r); SetThreadDpiAwarenessContext(old); return r.L == m[0] && r.T == m[1] && r.R - r.L == m[2] && r.B - r.T == m[3]; }
  // full screen goes above the taskbar, which is always on top itself
  public static bool Place(IntPtr h, int[] m, bool top) { var old = SetThreadDpiAwarenessContext((IntPtr)(-4));
    SetWindowPos(h, (IntPtr)(top ? -1 : -2), m[0], m[1], m[2], m[3], 0x30); SetThreadDpiAwarenessContext(old); return true; }
}
"@ }
function Get-DeckWindow([string]$url, [string]$deck) { Get-CimInstance Win32_Process -Filter "Name='chrome.exe'" | Where-Object { $_.CommandLine -and $_.CommandLine.Contains("--app=$url/?deck=$deck") -and -not $_.CommandLine.Contains('--type=') } }
function Stop-DeckWindows([string]$url) { $p = @(Get-DeckWindow $url ''); foreach ($x in $p) { Stop-Process -Id $x.ProcessId -Force -ErrorAction SilentlyContinue }; if ($p) { Start-Sleep -Milliseconds 500 } }
