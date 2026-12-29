// What the player needs, and one plain sentence for everything that is missing. Used by start.ps1 and by the start window (app\launcher.cs).
// C# 5 only: Windows compiles this file itself, nothing has to be installed.
using System; using System.Collections.Generic; using System.Diagnostics; using System.IO; using System.Management; using System.Runtime.InteropServices; using System.Text; using System.Text.RegularExpressions; using Microsoft.Win32;
public class Check {
  public string Id, State, Text, Fix, Link, Button, Name = "";      // Name: the controller this is about, State: ok, note (works anyway) or stop
  public Check(string id, string state, string text, string fix, string link, string button) { Id = id; State = state; Text = text; Fix = fix; Link = link; Button = button; }
}
public static class Checks {
  public class Controller { public string Name, Midi, Audio, Page; }
  // controllers\*.txt says which controllers are known. The player reads the files itself, here only the names are needed.
  public static List<Controller> Known(string dir) {
    var o = new List<Controller>(); string folder = Path.Combine(dir, "controllers"); if (!Directory.Exists(folder)) return o;
    foreach (string f in Directory.GetFiles(folder, "*.txt")) {
      if (Path.GetFileName(f).StartsWith("_")) continue;
      var c = new Controller();
      foreach (string l in File.ReadAllLines(f, Encoding.UTF8)) {
        Match m = Regex.Match(l, @"^\s*(name|midi|audio|driver-page)\s*=\s*(.+?)\s*(\s#.*)?$"); if (!m.Success) continue;
        string v = m.Groups[2].Value; switch (m.Groups[1].Value) { case "name": c.Name = v; break; case "midi": c.Midi = v; break; case "audio": c.Audio = v; break; default: c.Page = v; break; }
      }
      if (c.Name != null && c.Midi != null && c.Audio != null) o.Add(c);
    }
    o.Sort(delegate(Controller a, Controller b) { return b.Midi.Length != a.Midi.Length ? b.Midi.Length - a.Midi.Length : string.CompareOrdinal(a.Name, b.Name); });      // the longer name is the more exact one
    return o;
  }
  // names of the connected devices that contain this text
  static List<string> Devices(string part) {
    var o = new List<string>();
    using (var q = new ManagementObjectSearcher("SELECT Name, Present FROM Win32_PnPEntity WHERE Name LIKE '%" + Regex.Replace(part, @"[%_'\[\\]", "_") + "%'")) using (var all = q.Get())
      foreach (ManagementObject x in all) using (x) if (x["Present"] is bool && (bool)x["Present"]) o.Add((string)x["Name"]);
    return o;
  }
  // How many touch screens are connected over USB? One that is built into the laptop does not count. A screen that only gets power, or has a cable without data, cannot be seen here
  public static int TouchScreens(string use = "UP:000D_U:0004") {
    var o = new HashSet<string>(); try { using (var q = new ManagementObjectSearcher("SELECT * FROM Win32_PnPEntity WHERE PNPClass = 'HIDClass' AND PNPDeviceID LIKE 'HID\\\\VID[_]%'")) using (var all = q.Get())
      foreach (ManagementObject x in all) using (x) { var h = x["HardwareID"] as string[]; if (h == null || !Array.Exists(h, delegate(string s) { return s.EndsWith(use, StringComparison.OrdinalIgnoreCase); }) || !(x["Present"] is bool) || !(bool)x["Present"]) continue;
        var a = new object[] { new[] { "DEVPKEY_Device_InLocalMachineContainer", "DEVPKEY_Device_Parent" }, null }; x.InvokeMethod("GetDeviceProperties", a); var p = a[1] as ManagementBaseObject[]; if (p == null || p.Length < 2) continue;
        try { if (false.Equals(p[0]["Data"])) o.Add(Convert.ToString(p[1]["Data"])); } catch (ManagementException) { } }      // one screen can show up as several devices, all behind the same USB device. The serial number does not help: the usual 7-inch screens all say STM32
    } catch (ManagementException) { } catch (COMException) { } catch (UnauthorizedAccessException) { } return o.Count; }
  // Is this touch screen connected from outside? raw: its name from Windows, \\?\HID#VID_0484&PID_5750#8&1234&0&0000#{...}
  public static bool External(string raw) {
    string[] n = raw.Split('#'); if (n.Length < 3) return false; try { using (var q = new ManagementObjectSearcher("SELECT * FROM Win32_PnPEntity WHERE PNPDeviceID = 'HID\\\\" + n[1].Replace("'", "") + "\\\\" + n[2].Replace("'", "") + "'")) using (var all = q.Get())
      foreach (ManagementObject x in all) using (x) { var a = new object[] { new[] { "DEVPKEY_Device_InLocalMachineContainer" }, null }; x.InvokeMethod("GetDeviceProperties", a); var p = a[1] as ManagementBaseObject[]; if (p != null && p.Length > 0) return false.Equals(p[0]["Data"]); }
    } catch (ManagementException) { } catch (COMException) { } catch (UnauthorizedAccessException) { } return false; }
  // DDJ-1000 must not match a DDJ-1000SRT
  static bool Has(List<string> names, string midi) { foreach (string n in names) if (Regex.IsMatch(n, Regex.Escape(midi) + "(?![A-Za-z0-9])")) return true; return false; }
  public static string Names(List<Controller> known) { var l = new List<Controller>(known); l.Sort(delegate(Controller a, Controller b) { return string.CompareOrdinal(a.Name, b.Name); }); var s = new StringBuilder(); for (int i = 0; i < l.Count; i++) s.Append(i == 0 ? "" : i == l.Count - 1 ? " or " : ", ").Append(l[i].Name); return s.ToString(); }
  public static bool Driver(string audio) {
    using (var k = RegistryKey.OpenBaseKey(RegistryHive.LocalMachine, RegistryView.Registry64)) using (var a = k.OpenSubKey(@"SOFTWARE\ASIO")) {
      if (a != null) foreach (string n in a.GetSubKeyNames()) if (n.Contains(audio)) return true; return false; } }
  public static string Chrome() {
    foreach (string v in new[] { "ProgramW6432", "ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA" }) {
      string b = Environment.GetEnvironmentVariable(v); if (string.IsNullOrEmpty(b)) continue;
      string f = Path.Combine(b, @"Google\Chrome\Application\chrome.exe"); if (File.Exists(f)) return f; }
    return null; }
  public static string Stick(string only) {
    if (!string.IsNullOrEmpty(only)) return File.Exists(only.TrimEnd('\\') + @"\PIONEER\rekordbox\export.pdb") ? only.TrimEnd('\\') : null;
    foreach (DriveInfo d in DriveInfo.GetDrives()) try { if (d.DriveType != DriveType.CDRom && !d.Name.StartsWith("C") && d.IsReady && File.Exists(d.Name + @"PIONEER\rekordbox\export.pdb")) return d.Name.TrimEnd('\\'); } catch (IOException) { } catch (UnauthorizedAccessException) { }
    return null; }
  // a stick is there, whatever is on it
  public static bool AnyStick() { foreach (DriveInfo d in DriveInfo.GetDrives()) try { if (d.DriveType == DriveType.Removable && d.IsReady) return true; } catch (IOException) { } catch (UnauthorizedAccessException) { } return false; }
  [DllImport("powrprof.dll")] static extern uint PowerGetActiveScheme(IntPtr root, out IntPtr scheme);
  [DllImport("powrprof.dll")] static extern uint PowerReadACValueIndex(IntPtr root, IntPtr scheme, ref Guid sub, ref Guid set, out uint v);
  [DllImport("powrprof.dll")] static extern uint PowerReadDCValueIndex(IntPtr root, IntPtr scheme, ref Guid sub, ref Guid set, out uint v);
  [DllImport("powrprof.dll")] [return: MarshalAs(UnmanagedType.U1)] static extern bool GetPwrCapabilities(byte[] c);
  [DllImport("kernel32.dll")] static extern IntPtr LocalFree(IntPtr p);
  // does closing the laptop put it to sleep? Then the music stops. Only read, never changed.
  public static bool LidSleeps() {
    try {
      var c = new byte[256]; if (!GetPwrCapabilities(c) || c[2] == 0) return false;      // third field: LidPresent
      IntPtr s; if (PowerGetActiveScheme(IntPtr.Zero, out s) != 0) return false;
      try { var sub = new Guid("4f971e89-eebd-4455-a8de-9e59040e7347"); var lid = new Guid("5ca83367-6e45-459f-a27b-476b1d01c936"); uint ac, dc;
        return PowerReadACValueIndex(IntPtr.Zero, s, ref sub, ref lid, out ac) == 0 && ac != 0 || PowerReadDCValueIndex(IntPtr.Zero, s, ref sub, ref lid, out dc) == 0 && dc != 0;
      } finally { LocalFree(s); }
    } catch (Exception) { return false; } }
  static bool Runs(string name) { Process[] p = Process.GetProcessesByName(name); foreach (Process x in p) x.Dispose(); return p.Length > 0; }
  // dir: the folder of the player, data: where it keeps its files, exe: player.exe or null, stick: only this drive or empty
  public static List<Check> Run(string dir, string data, string exe, string stick, bool running, bool windows) {
    var o = new List<Check>();
    if (exe != null && File.Exists(exe)) o.Add(new Check("app", "ok", "player.exe", null, null, null));
    else o.Add(new Check("app", "stop", "player.exe is missing.", "Install it again, or unpack the whole ZIP first. In the source folder, run build.ps1.", null, null));
    if (running) o.Add(new Check("running", "ok", "The player is already running", null, null, null));
    else {
      if (Runs("rekordbox")) o.Add(new Check("rekordbox", "stop", "rekordbox is open.", "Close it. Only one program can use the controller at a time.", null, null));
      else o.Add(new Check("rekordbox", "ok", "rekordbox is closed", null, null, null));
      List<Controller> known = Known(dir); Controller dev = null;
      if (known.Count == 0) o.Add(new Check("app", "stop", "No controller file found.", "Install it again, or unpack the whole ZIP first. The files are in the folder controllers.", null, null));
      else {
        foreach (Controller c in known) if (Has(Devices(c.Midi), c.Midi)) { dev = c; break; }
        if (dev != null) o.Add(new Check("controller", "ok", dev.Name + " is connected", null, null, null) { Name = dev.Name });
        else {
          string other = null; foreach (string n in Devices("DDJ-")) { Match m = Regex.Match(n, "DDJ-[A-Za-z0-9]+"); if (m.Success) { other = m.Value; break; } }
          if (other != null) o.Add(new Check("controller", "stop", "The " + other + " is not supported yet.", "This version works with the " + Names(known) + ".", null, null) { Name = other });
          else o.Add(new Check("controller", "stop", "No controller found.", "Connect your " + Names(known) + " by USB, switch it on and wait a few seconds.", null, null));
        }
        // nothing connected yet: one installed driver is enough for now
        Controller have = null; foreach (Controller c in known) if (Driver(c.Audio) && (dev == null || dev == c)) { have = c; break; }
        if (have != null) o.Add(new Check("driver", "ok", have.Name + " audio driver (ASIO)", null, null, null));
        else if (dev != null) o.Add(new Check("driver", "stop", "The audio driver (ASIO) of the " + dev.Name + " is missing.", "Install the Windows driver from the manufacturer's page, then restart Windows.", dev.Page, "Get driver") { Name = dev.Name });
        else o.Add(new Check("driver", "stop", "No audio driver (ASIO) of a " + Names(known) + " found.", "Connect the controller first, then this shows where to get its driver.", null, null));
      }
    }
    if (windows) {
      if (Chrome() != null) o.Add(new Check("chrome", "ok", "Google Chrome", null, null, null));
      else o.Add(new Check("chrome", "stop", "Google Chrome is missing. It shows the deck screens.", "Install it for free from google.com/chrome.", "https://www.google.com/chrome/", "Get Chrome"));
    }
    string st = Stick(stick);
    if (st != null) o.Add(new Check("stick", "ok", "USB stick with a rekordbox export (" + st + ")", null, null, null));
    else o.Add(new Check("stick", "note", "No USB stick with a rekordbox export found.", "Export your playlists to a stick in rekordbox. You can plug it in later, the player keeps looking.", null, null));
    if (LidSleeps()) o.Add(new Check("lid", "note", "Closing the laptop would stop the music.", "Set \"When I close the lid\" to \"Do nothing\", or leave the laptop open.", "lid", "Open setting"));
    string cues = null; try { cues = File.ReadAllText(Path.Combine(data, "save-cues-to-stick.txt")).Trim(); } catch (IOException) { } catch (UnauthorizedAccessException) { }
    if (cues == "on") o.Add(new Check("cues", "note", "Saving hot cues to the stick is ON.", "The originals are kept in " + Path.Combine(data, "stick-backup") + ". To switch it off: Start.cmd -SaveCuesToStick off", null, null));
    else o.Add(new Check("cues", "ok", "Hot cues stay on this computer, the stick is not changed", null, null, null));
    return o;
  }
}
