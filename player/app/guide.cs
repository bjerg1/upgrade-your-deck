// Decides which situation the start window shows. Only looks at facts and remembers what was answered, so installer\test-guide.ps1 can try every case without any hardware.
// One situation at a time, in the order in which things are plugged in. The words and pictures for each one are in ui\guide.js. C# 5 only.
using System;
public class Facts {
  public bool Exe = true, Rekordbox, Driver = true, Chrome = true, Mirror, Lid, Here, New;      // Lid: closing the laptop puts it to sleep. Here: the laptop is closed and this window is on one of the deck screens. New: there are screens nobody has chosen for yet
  public string Controller = "", Other = "", Stick = "";      // Stick: "ok", "empty" (nothing exported) or "" (none)
  public int Extra = 2;      // screens besides the one people work on
  public int Touch;      // screens whose touch answers over USB. More of them than pictures: the HDMI cable or the port is the problem
  public bool Laptop;      // the screen in the laptop is on, so there is a lid that can be closed. Not with a closed laptop and a monitor, and not with a PC
  public string Wire = "";      // "direct" if one of the screens seems to hang on the HDMI port of the laptop. A hub and an adapter look the same to Windows
  public string Saved = "";      // the choice that counts for these screens: "two", "one", "laptop" or "" if it has to be asked
  public bool On, Sound; public int Playing; public string Version = "", Error = "", Lost = "";      // the running player. Lost: "left", "right" or "both" (one screen for both sides)
}
public class Guide {
  public string Version = "";      // of this program
  public bool First, LidOk, FullOk;      // remembered between starts
  public bool Pick, Change, NoStick, AskStop, Full, Failed; public string Busy = "", PickSide = "";
  // The end: does a finger on each screen arrive, and may the laptop be closed? TapOk, Without, CloseOk and Seen (screens with touch at that time) are remembered between starts
  public bool TapOk, Without, CloseOk; public int Seen; public string Side = "";      // Side: which screen has no touch, "left", "right", "one" (one of two) or "" (all)
  bool left, wrong, none; int asked; string first = "";
  bool had, gone; double since = -1, hello = -1, quiet = -1, half = -1, back = -1;
  // Does the choice from last time still count? Every combination of screens has its own answer (same), like Windows does it itself.
  // Somebody who tried it on the laptop first and then connects screens is asked. Closing the laptop or a TV on top of two deck screens changes nothing.
  public static string Choice(string saved, bool gone, bool same, int extra) { return saved == "" || gone || !same && (saved == "laptop" && extra > 0 || saved == "one" && extra > 1) ? "" : saved; }
  // On which screen do people work? The one in the laptop. Without it the main screen or the largest one, but never a small deck screen: then the laptop is closed and there is none (-1).
  public static int Work(System.Collections.Generic.List<int[]> at, int builtIn) {
    if (builtIn >= 0 || at.Count == 1) return Math.Max(0, builtIn); int big = -1; for (int i = 0; i < at.Count; i++) { if (at[i][2] <= 1366 && at[i][3] <= 800) continue; if (at[i][0] == 0 && at[i][1] == 0) return i; if (big < 0 || at[i][2] * at[i][3] > at[big][2] * at[big][3]) big = i; } return big; }
  // now: seconds, from any start
  public string Next(Facts f, double now) {
    if (hello < 0) hello = now; if (First && now - hello < 1.8) return "hello";
    if (f.On && f.Sound) { had = true; quiet = -1; } else if (f.On) { if (quiet < 0) quiet = now; } else { had = gone = false; quiet = -1; }
    if (Busy != "") return Busy;
    if (f.On) {
      Failed = false; since = -1;
      if (AskStop && f.Playing > 0) return "stop"; AskStop = false;
      if (f.Version != Version) return "old";
      if (Change) return Screens(f, now);
      if (f.Sound) gone = false;
      if (f.Sound) return f.Lost == "left" ? "lostLeft" : f.Lost == "right" ? "lostRight" : f.Lost == "both" ? "lostOne" : f.New ? "newScreens" : End(f);
      if (now - quiet < 7 && f.Error == "") return had ? "live" : "starting";
      if (f.Controller == "") { gone = had; back = -1; return "lost"; }
      // plugged in again: the player connects buttons, wheels and sound by itself, only the driver needs some seconds. Nothing to click unless that takes too long
      if (gone) { if (back < 0) back = now; if (now - back < 15) return "again"; }
      return f.Rekordbox ? "rekordbox" : "silent";      // rekordbox is the only other program that is known for sure to use the controller
    }
    AskStop = false; if (f.Controller != "") since = -1;
    if (!f.Exe) return "broken";
    if (f.Rekordbox) return "rekordbox";
    if (f.Controller == "" && f.Other != "") return "foreign";
    if (f.Controller == "") { if (since < 0) since = now; return now - since > 40 ? "controllerWait" : "controller"; }
    if (!f.Driver) return "driver";
    if (!f.Chrome) return "chrome";
    if (Failed) return "failed";
    if (Change || f.Saved == "") return Screens(f, now);
    if (f.Stick == "" && !NoStick) return "stick";
    if (f.Stick == "empty" && !NoStick) return "empty";
    return Full ? "full" : "ready";
  }
  // Only when the sound runs: with the lid closed there is no mouse and no keyboard left. Touch is looked at before that, but it is not needed
  string End(Facts f) {
    if (f.Here || f.Saved != "two" && f.Saved != "one") return "live"; bool two = f.Saved == "two";
    if (Without && f.Touch > Seen) Retap();
    if (TapOk && !Without && f.Touch < Seen) { Side = two && f.Touch > 0 ? "one" : ""; return "noTouch"; }      // it worked before, today a USB cable is missing
    if (!TapOk) {
      if (wrong) return "tapWrong"; if (none && f.Touch != asked) none = false;
      Side = !two || f.Touch == 0 && !left && !none ? "" : left ? "right" : "left";
      if (none || f.Touch == 0 && !left || two && left && f.Touch == 1) return "noTouch";
      return !two ? "tapOne" : left ? "tapRight" : "tapLeft";
    }
    if (!f.Laptop) return "live";      // without touch the laptop may be closed as well: everything can be played from the controller
    return f.Lid ? LidOk ? "live" : "lid" : CloseOk ? "live" : "canClose";
  }
  // A finger arrived. device: which touch screen, "" if not known. at: where Windows puts it, "left", "right", "other" (not on a deck screen) or "" if not known
  public void Tapped(Facts f, string device, string at) {
    if (TapOk || wrong) return; bool two = f.Saved == "two";
    if (!two) { if (at == "other") wrong = true; else Done(f); return; }
    if (left && (device == first || device == "" && at == "left")) return;      // the left one once more
    if (at != "" && at != (left ? "right" : "left")) { wrong = true; return; }
    none = false; if (left) Done(f); else { left = true; first = device; }
  }
  void Done(Facts f) { TapOk = true; Without = false; Seen = f.Touch; }
  public void Nothing(Facts f) { none = true; asked = f.Touch; }      // "I tapped and nothing happens"
  public void Skip(Facts f) { TapOk = Without = true; Seen = f.Touch; }
  public void Retap() { TapOk = Without = left = wrong = none = false; first = ""; }
  string Screens(Facts f, double now) {
    // a screen that was just plugged in answers over USB first, the picture takes a few seconds longer
    if (f.Touch <= f.Extra || f.Extra > 1 || f.Mirror) half = -1; else if (half < 0) half = now; bool dark = half >= 0 && now - half > 8;
    if (f.Mirror) return "mirror";
    if (f.Extra == 0) { Pick = false; return dark ? "noPicture" : "noScreen"; }
    if (f.Extra == 1) { Pick = false; return dark ? "onePicture" : "oneScreen"; }
    if (f.Here) { Pick = false; return "assignHere"; }
    return Pick ? PickSide == "right" ? "pickRight" : "pickLeft" : "assign";
  }
}
