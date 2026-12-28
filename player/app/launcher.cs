// The start window of the installed version: shows what is missing, starts and quits the player and shows the version.
// It does not play anything itself. Starting, screens and quitting are done by start.ps1 and stop.ps1, so the ZIP and the installed version behave the same.
// C# 5 only, compiled by installer\build-installer.ps1 with the compiler that comes with Windows.
using System; using System.Collections.Generic; using System.Diagnostics; using System.Drawing; using System.IO; using System.Net; using System.Runtime.InteropServices; using System.Text; using System.Text.RegularExpressions; using System.Threading; using System.Windows.Forms;
static class Program {
  [DllImport("user32.dll")] static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] static extern bool ShowWindow(IntPtr h, int n);
  [DllImport("user32.dll")] static extern bool IsIconic(IntPtr h);
  [DllImport("user32.dll", CharSet = CharSet.Unicode)] static extern IntPtr FindWindow(string c, string t);
  public const string TITLE = "Upgrade Your Deck";
  [STAThread] static void Main() {
    bool first; using (var one = new Mutex(true, @"Local\UpgradeYourDeckStartWindow", out first)) {
      if (!first) { IntPtr h = FindWindow(null, TITLE); if (h != IntPtr.Zero) { if (IsIconic(h)) ShowWindow(h, 9); SetForegroundWindow(h); } return; }
      Application.EnableVisualStyles(); Application.SetCompatibleTextRenderingDefault(false);
      Application.Run(new Window());
      GC.KeepAlive(one);
    }
  }
}
class Window : Form {
  [DllImport("user32.dll")] static extern bool AllowSetForegroundWindow(int pid);
  [DllImport("dwmapi.dll")] static extern int DwmSetWindowAttribute(IntPtr h, int a, ref int v, int n);
  static readonly Color BG = Color.FromArgb(11, 13, 18), CARD = Color.FromArgb(30, 34, 44), HOT = Color.FromArgb(48, 54, 68), TEXT = Color.FromArgb(244, 246, 251), DIM = Color.FromArgb(160, 168, 184), OK = Color.FromArgb(61, 220, 151), NOTE = Color.FromArgb(255, 177, 61), STOP = Color.FromArgb(255, 107, 107);
  const string REPO = "https://github.com/fourfourdev/upgrade-your-deck";
  readonly string dir = AppDomain.CurrentDomain.BaseDirectory.TrimEnd('\\'), data, url, version;
  readonly float k; readonly Label head, sub, foot; readonly Panel list; readonly Button go, screens, quit;
  volatile bool closing, busy; string shown = ""; string notice; int still; long blocks = -1; bool playing;
  class Status { public bool On, Ddj; public long Blocks; public int Playing; public string Error = "", Version = ""; }
  public Window() {
    data = File.Exists(Path.Combine(dir, "installed.txt")) ? Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "Upgrade Your Deck") : Path.Combine(dir, "data");
    int port; if (!int.TryParse(Environment.GetEnvironmentVariable("UYD_PORT"), out port)) port = 8790; url = "http://127.0.0.1:" + port;
    try { version = File.ReadAllText(Path.Combine(dir, "VERSION")).Trim(); } catch (IOException) { version = "unknown"; }
    using (Graphics g = CreateGraphics()) k = g.DpiX / 96f;
    Text = Program.TITLE; Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath); BackColor = BG; ForeColor = TEXT; AutoScaleMode = AutoScaleMode.None; Font = F(15, false);
    FormBorderStyle = FormBorderStyle.FixedSingle; MaximizeBox = false; StartPosition = FormStartPosition.CenterScreen; ClientSize = S(680, 600); DoubleBuffered = true;
    Add(Program.TITLE, 28, true, TEXT, 32, 22, 616, 42);
    head = Add("Checking …", 19, true, DIM, 32, 70, 616, 30); sub = Add("", 14.5f, false, DIM, 32, 100, 616, 24);
    list = new Panel(); list.Bounds = R(32, 136, 616, 348); list.BackColor = BG; Controls.Add(list);
    go = Push("Start", 468, 502, 180, true); screens = Push("Change screens", 32, 502, 190, false); quit = Push("Quit", 234, 502, 120, false);
    go.Click += delegate { Begin("start.ps1", "Starting …", false); }; screens.Click += delegate { Begin("start.ps1", "Choose your screens in the window that opens.", true); }; quit.Click += delegate { Stop(); };
    foot = Add("Version " + version.Replace('-', ' '), 13, false, DIM, 32, 562, 200, 22);
    Link("Display settings", 296, 112, delegate { Open("ms-settings:display"); }); Link("Report a problem", 412, 122, delegate { Open(REPO + "/issues/new?template=bug.yml"); }); Link("Log folder", 546, 102, delegate { Directory.CreateDirectory(data); Open(data); });
    go.Enabled = screens.Enabled = quit.Enabled = false; AcceptButton = go;
    HandleCreated += delegate { int on = 1; DwmSetWindowAttribute(Handle, 20, ref on, 4); };
    Shown += delegate { var t = new Thread(Watch); t.IsBackground = true; t.Start(); };
    FormClosing += delegate { closing = true; };
  }
  Font F(float px, bool bold) { return new Font("Segoe UI", px * k, bold ? FontStyle.Bold : FontStyle.Regular, GraphicsUnit.Pixel); }
  Size S(int w, int h) { return new Size((int)(w * k), (int)(h * k)); }
  Rectangle R(int x, int y, int w, int h) { return new Rectangle((int)(x * k), (int)(y * k), (int)(w * k), (int)(h * k)); }
  Label Make(string t, float px, bool bold, Color c, Rectangle r) { var l = new Label(); l.Text = t; l.Font = F(px, bold); l.ForeColor = c; l.Bounds = r; l.UseMnemonic = false; l.AutoEllipsis = true; l.TextAlign = ContentAlignment.MiddleLeft; return l; }
  Label Add(string t, float px, bool bold, Color c, int x, int y, int w, int h) { Label l = Make(t, px, bold, c, R(x, y, w, h)); Controls.Add(l); return l; }
  Button Style(Button b, bool main) {
    b.FlatStyle = FlatStyle.Flat; b.FlatAppearance.BorderSize = 0; b.UseVisualStyleBackColor = false; b.Cursor = Cursors.Hand;
    EventHandler paint = delegate { b.BackColor = b.Enabled && main ? TEXT : CARD; b.ForeColor = main ? BG : TEXT; b.FlatAppearance.MouseOverBackColor = main ? Color.White : HOT; }; b.EnabledChanged += paint; paint(null, null); return b; }
  Button Push(string t, int x, int y, int w, bool main) { var b = new Button(); b.Text = t; b.Font = F(16, main); b.Bounds = R(x, y, w, 46); Controls.Add(b); return Style(b, main); }
  void Link(string t, int x, int w, EventHandler h) { var l = new LinkLabel(); l.Text = t; l.Font = F(13, false); l.Bounds = R(x, 562, w, 22); l.TextAlign = ContentAlignment.MiddleRight; l.LinkColor = l.ActiveLinkColor = DIM; l.LinkBehavior = LinkBehavior.HoverUnderline; l.LinkClicked += delegate { h(null, null); }; Controls.Add(l); }
  static void Open(string what) { try { Process.Start(what); } catch (Exception e) { MessageBox.Show(what + "\n\n" + e.Message, Program.TITLE); } }

  // looks every two seconds, so plugging in the controller or closing rekordbox shows at once
  void Watch() {
    while (!closing) {
      if (!busy) { try {
          Status s = Ask(); List<Check> c = s.On ? null : Checks.Run(dir, data, Path.Combine(dir, "player.exe"), "", false, true);
          if (!closing && !busy) BeginInvoke((MethodInvoker)delegate { if (!busy) Show(s, c); });
        } catch (InvalidOperationException) { return; } catch (Exception e) { string m = e.Message; try { BeginInvoke((MethodInvoker)delegate { Say("The check did not work.", STOP, m); }); } catch (InvalidOperationException) { return; } } }
      for (int i = 0; i < 20 && !closing; i++) Thread.Sleep(100);
    }
  }
  Status Ask() {
    var s = new Status(); try {
      var q = (HttpWebRequest)WebRequest.Create(url + "/status"); q.Timeout = 1500; q.Proxy = null; q.KeepAlive = false; string t; using (var a = q.GetResponse()) using (var r = new StreamReader(a.GetResponseStream(), Encoding.UTF8)) t = r.ReadToEnd();
      if (!t.Contains("\"blocks\":")) return s; s.On = true; s.Ddj = t.Contains("\"ddj\":true"); long.TryParse(Field(t, "blocks"), out s.Blocks); int.TryParse(Field(t, "playing"), out s.Playing); s.Error = Field(t, "error"); s.Version = Field(t, "version");
    } catch (WebException) { } catch (IOException) { } return s; }
  static string Field(string t, string key) { Match m = Regex.Match(t, "\"" + key + "\":(?:\"((?:[^\"\\\\]|\\\\.)*)\"|([0-9.]+))"); return !m.Success ? "" : m.Groups[1].Success ? Regex.Unescape(m.Groups[1].Value) : m.Groups[2].Value; }
  void Say(string h, Color c, string s) { head.Text = h; head.ForeColor = c; sub.Text = s; }

  void Show(Status s, List<Check> c) {
    playing = s.Playing > 0;
    if (s.On) {
      c = new List<Check>(); bool old = s.Version != version, sound = s.Ddj && s.Blocks > 0 && (blocks < 0 || s.Blocks != blocks); still = sound ? 0 : still + 1; blocks = s.Blocks;
      if (old) c.Add(new Check("old", "note", "Another version of the player is running" + (s.Version != "" ? " (" + s.Version + ")." : "."), "Click Quit, then Start to use version " + version + ".", null, null));
      else if (sound) c.Add(new Check("sound", "ok", "Controller and sound are working", null, null, null));
      else if (still > 3 || s.Error != "") c.Add(new Check("sound", "stop", s.Error != "" ? s.Error + "." : "No sound yet.", "The player keeps trying. Is the controller connected and switched on, and every other DJ program closed?", null, null));
      c.Add(new Check("hint", "ok", "You can close this window, the music keeps playing", "Open it again with the icon on your desktop to quit or to change the screens.", null, null));
      c.Add(new Check("hint", "ok", "Picture upside down?", "Turn the screen in the Windows display settings. The player remembers it, also for a closed laptop.", "ms-settings:display", "Turn screen"));
      if (Checks.LidSleeps()) c.Add(new Check("lid", "note", "Closing the laptop would stop the music.", "Set \"When I close the lid\" to \"Do nothing\", or leave the laptop open.", "lid", "Open setting"));
      Say("The player is running", old ? NOTE : sound || still <= 3 && s.Error == "" ? OK : NOTE, "Your decks are on the screens you chose."); notice = null;
    } else {
      blocks = -1; still = 0; int stop = 0; foreach (Check x in c) if (x.State == "stop") stop++;
      if (stop > 0) Say(stop == 1 ? "One thing is missing" : stop + " things are missing", STOP, "This window notices by itself when it is fixed."); else Say("Ready to start", OK, File.Exists(Path.Combine(data, "screens.json")) ? "" : "On the first start you choose which screen shows what.");
      if (notice != null) { sub.Text = notice; }
      go.Enabled = stop == 0;
    }
    if (s.On) go.Enabled = false; quit.Enabled = s.On; screens.Enabled = s.On ? s.Version == version : go.Enabled && File.Exists(Path.Combine(data, "screens.json"));
    Rows(c);
  }
  void Rows(List<Check> c) {
    var by = new List<Check>(); foreach (string state in new[] { "stop", "note", "ok" }) foreach (Check x in c) if (x.State == state) by.Add(x); c = by;      // what needs attention comes first
    var t = new StringBuilder(); foreach (Check x in c) t.Append(x.State).Append(x.Text).Append(x.Fix).Append('|'); if (t.ToString() == shown) return; shown = t.ToString();      // nothing new: no flicker
    list.SuspendLayout(); foreach (Control x in new System.Collections.ArrayList(list.Controls)) x.Dispose(); list.Controls.Clear();
    int y = 0; foreach (Check x in c) {
      if (x.Id == "app" && x.State == "ok" || x.Id == "cues" && x.State == "ok") continue;
      Color col = x.State == "ok" ? OK : x.State == "note" ? NOTE : STOP; int w = x.Link != null ? 420 : 580, hi = x.Fix == null ? 30 : 66;
      Label s = Make(x.State == "ok" ? "\u2713" : x.State == "note" ? "!" : "\u2715", 17, true, col, R(0, y, 28, 28)); s.TextAlign = ContentAlignment.MiddleCenter; s.AccessibleName = x.State == "ok" ? "OK" : x.State == "note" ? "Note" : "Missing"; list.Controls.Add(s);
      list.Controls.Add(Make(x.Text, 15.5f, x.State != "ok", TEXT, R(36, y, w, 28)));
      if (x.Fix != null) { Label f = Make(x.Fix, 13.5f, false, DIM, R(36, y + 26, w, 38)); f.TextAlign = ContentAlignment.TopLeft; list.Controls.Add(f); }
      if (x.Link != null) { var b = new Button(); string link = x.Link; b.Text = x.Button; b.Font = F(14, false); b.Bounds = R(476, y + 6, 140, 38); b.Click += delegate { if (link == "lid") Lid(); else Open(link); }; list.Controls.Add(Style(b, false)); }
      y += hi;
    }
    list.AutoScroll = y > 348; list.ResumeLayout();
  }
  static void Lid() { try { Process.Start(Path.Combine(Environment.SystemDirectory, "control.exe"), "/name Microsoft.PowerOptions /page pageGlobalSettings"); } catch (Exception e) { MessageBox.Show(e.Message, Program.TITLE); } }

  void Begin(string script, string text, bool setup) { Run(script, (setup ? " -Setup" : ""), text, delegate(int code) {
      notice = code == 3 ? "Cancelled, nothing was changed." : code == 1 ? "The last start did not work. \"Log folder\" below opens the details (player.log)." : null; }); }
  void Stop() {
    if (playing && MessageBox.Show(this, "A track is still playing. Quit anyway?", Program.TITLE, MessageBoxButtons.YesNo, MessageBoxIcon.Warning, MessageBoxDefaultButton.Button2) != DialogResult.Yes) return;
    Run("stop.ps1", "", "Quitting …", delegate(int code) { notice = code == 0 ? null : "The player did not stop. Please end player.exe in the Task Manager."; }); }
  void Run(string script, string more, string text, Action<int> done) {
    busy = true; go.Enabled = screens.Enabled = quit.Enabled = false; Say(text, TEXT, "");
    var t = new Thread(delegate() {
      int code = 1; try {
        var i = new ProcessStartInfo(Path.Combine(Environment.SystemDirectory, @"WindowsPowerShell\v1.0\powershell.exe"), "-NoProfile -ExecutionPolicy Bypass -File \"" + Path.Combine(dir, script) + "\" -FromApp" + more);
        i.UseShellExecute = false; i.CreateNoWindow = true; i.WorkingDirectory = dir;
        using (Process p = Process.Start(i)) { AllowSetForegroundWindow(p.Id); p.WaitForExit(); code = p.ExitCode; }
      } catch (Exception) { }
      try { BeginInvoke((MethodInvoker)delegate { done(code); shown = ""; busy = false; }); } catch (InvalidOperationException) { }
    }); t.IsBackground = true; t.Start();
  }
}
