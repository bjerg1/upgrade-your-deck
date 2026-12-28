// Decides which situation the start window shows. Only looks at facts and remembers what was answered, so installer\test-guide.ps1 can try every case without any hardware.
// One situation at a time, in the order in which things are plugged in. The words and pictures for each one are in ui\guide.js. C# 5 only.
using System;
public class Facts {
  public bool Exe = true, Rekordbox, Driver = true, Chrome = true, Mirror, Lid;      // Lid: closing the laptop puts it to sleep
  public string Controller = "", Other = "", Stick = "";      // Stick: "ok", "empty" (nothing exported) or "" (none)
  public int Extra = 2;      // screens besides the one people work on
  public string Saved = "";      // the remembered choice, if all its screens are there: "two", "one", "laptop" or ""
  public bool On, Sound; public int Playing; public string Version = "", Error = "", Lost = "";      // the running player. Lost: "left" or "right"
}
public class Guide {
  public string Version = "";      // of this program
  public bool First, LidOk, FullOk;      // remembered between starts
  public bool Pick, Change, LaptopOnly, OneOnly, NoStick, AskStop, Full, Failed; public string Busy = "", PickSide = "";
  bool had, gone; double since = -1, hello = -1, quiet = -1;
  // now: seconds, from any start
  public string Next(Facts f, double now) {
    if (hello < 0) hello = now; if (First && now - hello < 1.8) return "hello";
    if (f.On && f.Sound) { had = true; quiet = -1; } else if (f.On) { if (quiet < 0) quiet = now; } else { had = gone = false; quiet = -1; }
    if (Busy != "") return Busy;
    if (f.On) {
      Failed = false; since = -1;
      if (AskStop && f.Playing > 0) return "stop"; AskStop = false;
      if (f.Version != Version) return "old";
      if (Change) return Screens(f);
      // the player opens the sound again by itself, but not the buttons and wheels
      if (f.Sound && gone) return "again";
      if (f.Sound) return f.Lost == "left" ? "lostLeft" : f.Lost == "right" ? "lostRight" : "live";
      if (now - quiet < 7 && f.Error == "") return had ? "live" : "starting";
      if (f.Controller == "" && had) gone = true;
      return f.Controller == "" ? "lost" : "silent";
    }
    AskStop = false; if (f.Controller != "") since = -1;
    if (!f.Exe) return "broken";
    if (f.Rekordbox) return "rekordbox";
    if (f.Controller == "" && f.Other != "") return "foreign";
    if (f.Controller == "") { if (since < 0) since = now; return now - since > 40 ? "controllerWait" : "controller"; }
    if (!f.Driver) return "driver";
    if (!f.Chrome) return "chrome";
    if (Failed) return "failed";
    if (Change || f.Saved == "" || f.Saved == "laptop" && f.Extra > 0 && !LaptopOnly) return Screens(f);
    if (f.Stick == "" && !NoStick) return "stick";
    if (f.Stick == "empty" && !NoStick) return "empty";
    if (f.Lid && !LidOk && f.Saved != "laptop") return "lid";
    return Full ? "full" : "ready";
  }
  public void KeepGoing() { gone = false; }
  string Screens(Facts f) {
    if (f.Mirror) return "mirror";
    if (f.Extra == 0) { Pick = false; return "noScreen"; }
    if (f.Extra == 1) { Pick = false; return "oneScreen"; }
    return Pick ? PickSide == "right" ? "pickRight" : "pickLeft" : "assign";
  }
}
