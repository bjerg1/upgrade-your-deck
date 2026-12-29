// Finds, places and turns screens and windows. Used by windows.ps1 and by the start window (app\launcher.cs). C# 5 only.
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
  // rotation of a monitor: 0 = normal, 1 = 90, 2 = 180, 3 = 270 degrees; -1 = not connected
  [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)] struct DM { [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 32)] public string dev; public ushort spec, drv, size, extra; public uint fields; public int x, y; public uint turn, fixedOut; public short color, duplex, yres, tt, collate;
    [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 32)] public string form; public ushort logpix; public uint bpp, w, h, flags, freq, icm1, icm2, media, dither, r1, r2, pw, ph; }
  [DllImport("user32.dll", CharSet = CharSet.Unicode)] static extern bool EnumDisplaySettingsExW(string d, int n, ref DM m, uint f);
  [DllImport("user32.dll", CharSet = CharSet.Unicode)] static extern int ChangeDisplaySettingsExW(string d, ref DM m, IntPtr h, uint f, IntPtr l);
  static string Dev(string id) { for (uint n = 0; n < 32; n++) { var a = new DD(); a.cb = Marshal.SizeOf(a); if (!EnumDisplayDevicesW(null, n, ref a, 0)) break; if ((a.f & 1) == 0) continue;
      var x = new DD(); x.cb = Marshal.SizeOf(x); if (EnumDisplayDevicesW(a.name, 0, ref x, 1) && x.id == id) return a.name; } return null; }
  static bool Mode(string id, out string dev, out DM m) { m = new DM(); m.size = (ushort)Marshal.SizeOf(m); dev = Dev(id); return dev != null && EnumDisplaySettingsExW(dev, -1, ref m, 0); }
  public static int Turn(string id) { string dev; DM m; return Mode(id, out dev, out m) ? (int)m.turn : -1; }
  // 0 = done. Windows keeps it for this combination of screens
  public static int SetTurn(string id, int turn) { string dev; DM m; if (!Mode(id, out dev, out m)) return -1; if (m.turn == turn) return 0;
    if ((m.turn + turn) % 2 == 1) { uint t = m.w; m.w = m.h; m.h = t; } m.turn = (uint)turn; m.fields = 0x80 | 0x80000 | 0x100000; return ChangeDisplaySettingsExW(dev, ref m, IntPtr.Zero, 1, IntPtr.Zero); }
  [StructLayout(LayoutKind.Sequential)] struct PT { public int X, Y; }
  [DllImport("user32.dll")] static extern IntPtr WindowFromPoint(PT p);
  [DllImport("user32.dll")] static extern IntPtr GetAncestor(IntPtr h, uint f);
  [DllImport("user32.dll", CharSet = CharSet.Unicode)] static extern int GetClassNameW(IntPtr h, System.Text.StringBuilder s, int n);
  // is the taskbar in front of the window on this monitor?
  public static bool Taskbar(int[] m) { var old = SetThreadDpiAwarenessContext((IntPtr)(-4)); bool hit = false; int cx = m[0] + m[2] / 2, cy = m[1] + m[3] / 2;
    foreach (var p in new PT[] { new PT { X = cx, Y = m[1] + m[3] - 6 }, new PT { X = cx, Y = m[1] + 6 }, new PT { X = m[0] + 6, Y = cy }, new PT { X = m[0] + m[2] - 6, Y = cy } }) {
      var s = new System.Text.StringBuilder(64); GetClassNameW(GetAncestor(WindowFromPoint(p), 2), s, 64); string c = s.ToString(); hit |= c == "Shell_TrayWnd" || c == "Shell_SecondaryTrayWnd"; }
    SetThreadDpiAwarenessContext(old); return hit; }
  public static IntPtr Find(uint pid) { IntPtr f = IntPtr.Zero;
    EnumWindows(delegate(IntPtr h, IntPtr l) { uint p; GetWindowThreadProcessId(h, out p); if (p == pid && IsWindowVisible(h) && GetWindowTextLength(h) > 0) { f = h; return false; } return true; }, IntPtr.Zero); return f; }
  public static bool At(IntPtr h, int[] m) { var old = SetThreadDpiAwarenessContext((IntPtr)(-4)); RECT r; GetWindowRect(h, out r); SetThreadDpiAwarenessContext(old); return r.L == m[0] && r.T == m[1] && r.R - r.L == m[2] && r.B - r.T == m[3]; }
  // the middle of a window in real pixels
  public static System.Drawing.Point Middle(IntPtr h) { var old = SetThreadDpiAwarenessContext((IntPtr)(-4)); RECT r; GetWindowRect(h, out r); SetThreadDpiAwarenessContext(old); return new System.Drawing.Point((r.L + r.R) / 2, (r.T + r.B) / 2); }
  // full screen goes above the taskbar, which is always on top itself
  public static bool Place(IntPtr h, int[] m, bool top) { var old = SetThreadDpiAwarenessContext((IntPtr)(-4));
    SetWindowPos(h, (IntPtr)(top ? -1 : -2), m[0], m[1], m[2], m[3], 0x30); SetThreadDpiAwarenessContext(old); return true; }
  [DllImport("user32.dll")] static extern int GetDisplayConfigBufferSizes(uint f, out uint p, out uint m);
  [DllImport("user32.dll")] static extern int QueryDisplayConfig(uint f, ref uint p, byte[] pa, ref uint m, byte[] ma, IntPtr t);
  [DllImport("user32.dll")] static extern int DisplayConfigGetDeviceInfo(byte[] p);
  // the fixed name of the screen that is built into the laptop, or "" when the laptop is closed or this is a desktop computer
  public static string BuiltIn() { uint p, m; if (GetDisplayConfigBufferSizes(2, out p, out m) != 0) return ""; var pa = new byte[p * 72]; var ma = new byte[m * 64]; if (QueryDisplayConfig(2, ref p, pa, ref m, ma, IntPtr.Zero) != 0) return "";
    for (int i = 0; i < p; i++) { uint how = BitConverter.ToUInt32(pa, i * 72 + 36); if (how != 0x80000000 && how != 11 && how != 13 && how != 6) continue;      // internal, embedded DisplayPort, embedded UDI, LVDS
      var q = new byte[420]; q[0] = 2; BitConverter.GetBytes(420).CopyTo(q, 4); Array.Copy(pa, i * 72 + 20, q, 8, 12); if (DisplayConfigGetDeviceInfo(q) == 0) return System.Text.Encoding.Unicode.GetString(q, 164, 256).Split('\0')[0]; } return ""; }
  // How do these screens get their picture? "direct" if exactly one of them comes over HDMI: then it is most likely the port of the laptop. Everything over USB-C reports DisplayPort, a hub as well as an adapter, so there is no answer for those
  public static string Wire(List<string> ids) { int hdmi = 0; foreach (var x in Links()) if (x.Value == 5 && ids.Exists(delegate(string i) { return string.Equals(i, x.Key, StringComparison.OrdinalIgnoreCase); })) hdmi++; return hdmi == 1 ? "direct" : ""; }
  // name and kind of the connection of every screen: 5 HDMI, 10 DisplayPort or USB-C, 15 wireless, 16 DisplayLink, 11 built in ...
  public static List<KeyValuePair<string, uint>> Links() { var o = new List<KeyValuePair<string, uint>>(); uint p, m; if (GetDisplayConfigBufferSizes(2, out p, out m) != 0) return o; var pa = new byte[p * 72]; var ma = new byte[m * 64]; if (QueryDisplayConfig(2, ref p, pa, ref m, ma, IntPtr.Zero) != 0) return o;
    for (int i = 0; i < p; i++) { var q = new byte[420]; q[0] = 2; BitConverter.GetBytes(420).CopyTo(q, 4); Array.Copy(pa, i * 72 + 20, q, 8, 12); if (DisplayConfigGetDeviceInfo(q) == 0) o.Add(new KeyValuePair<string, uint>(System.Text.Encoding.Unicode.GetString(q, 164, 256).Split('\0')[0], BitConverter.ToUInt32(pa, i * 72 + 36))); } return o; }
  // does Windows show the same picture on two screens? Then two connected screens share one picture source
  public static bool Mirrored() { uint p, m; if (GetDisplayConfigBufferSizes(2, out p, out m) != 0) return false; var pa = new byte[p * 72]; var ma = new byte[m * 64]; if (QueryDisplayConfig(2, ref p, pa, ref m, ma, IntPtr.Zero) != 0) return false;
    var seen = new HashSet<string>(); for (int i = 0; i < p; i++) if (!seen.Add(BitConverter.ToString(pa, i * 72, 12))) return true; return false; }
  // ---- touch ----
  [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)] struct PDI { public uint turn; public IntPtr dev; public int type; public IntPtr mon; public uint cursor; public ushort fingers; [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 520)] public string name; }
  [StructLayout(LayoutKind.Sequential)] struct RID { public ushort page, use; public uint flags; public IntPtr h; }
  [DllImport("user32.dll")] static extern bool GetPointerDevices(ref uint n, [In, Out] PDI[] p);
  [DllImport("user32.dll")] static extern bool RegisterRawInputDevices(RID[] d, uint n, uint size);
  [DllImport("user32.dll")] static extern uint GetRawInputData(IntPtr h, uint what, byte[] o, ref uint size, uint head);
  [DllImport("user32.dll", CharSet = CharSet.Unicode)] static extern uint GetRawInputDeviceInfoW(IntPtr h, uint what, System.Text.StringBuilder s, ref uint size);
  // tell this window about every finger on any touch screen, also while another window is in front
  public static bool HearTouch(IntPtr h, bool on) { return RegisterRawInputDevices(new[] { new RID { page = 0x0D, use = 0x04, flags = on ? 0x100u : 1u, h = on ? h : IntPtr.Zero } }, 1, (uint)Marshal.SizeOf(typeof(RID))); }
  // from the message 0xFF: which device it was
  public static IntPtr TouchDevice(IntPtr l) { uint head = (uint)(8 + 2 * IntPtr.Size), size = head; var b = new byte[head]; if (GetRawInputData(l, 0x10000005, b, ref size, head) != head || BitConverter.ToUInt32(b, 0) != 2) return IntPtr.Zero; return IntPtr.Size == 8 ? (IntPtr)BitConverter.ToInt64(b, 8) : (IntPtr)BitConverter.ToInt32(b, 8); }
  public static string TouchName(IntPtr d) { uint n = 512; var s = new System.Text.StringBuilder((int)n); uint r = GetRawInputDeviceInfoW(d, 0x20000007, s, ref n); return r == 0 || r == uint.MaxValue ? "" : s.ToString(); }
  // on which screen does Windows put the fingers of this device? null if it does not say. That can be the wrong screen when there are several
  public static int[] TouchAt(IntPtr d) { uint n = 0; if (!GetPointerDevices(ref n, null) || n == 0) return null; var p = new PDI[n]; if (!GetPointerDevices(ref n, p)) return null;
    var old = SetThreadDpiAwarenessContext((IntPtr)(-4)); try { for (int i = 0; i < n; i++) if (p[i].dev == d && p[i].mon != IntPtr.Zero) { var m = new MI(); m.cb = Marshal.SizeOf(m); if (GetMonitorInfoW(p[i].mon, ref m)) return new[] { m.m.L, m.m.T, m.m.R - m.m.L, m.m.B - m.m.T }; } } finally { SetThreadDpiAwarenessContext(old); } return null; }
}
