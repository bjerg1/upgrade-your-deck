// The start window of the installed version. It shows what is missing, lets people choose their screens, starts and quits the player.
// The picture is a page of its own (app\ui), drawn by WebView2, the browser part that comes with Windows. guide.cs decides what is shown, this file finds the facts and does what is clicked.
// It does not play anything itself. Starting and quitting are done by start.ps1 and stop.ps1, so the ZIP and the installed version behave the same.
// C# 5 only, compiled by installer\build-installer.ps1 with the compiler that comes with Windows.
using System; using System.Collections.Generic; using System.Diagnostics; using System.Drawing; using System.Drawing.Text; using System.IO; using System.Net; using System.Runtime.InteropServices; using System.Text; using System.Text.RegularExpressions; using System.Threading; using System.Web.Script.Serialization; using System.Windows.Forms; using Microsoft.Web.WebView2.Core; using Microsoft.Web.WebView2.WinForms;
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
// a big letter on a real screen, so everybody sees at once which one is which
class Sign : Form {
  [DllImport("user32.dll")] static extern IntPtr GetMessageExtraInfo();
  public string Id = "", Word = ""; public bool Finger; public Action Clicked;      // Finger: it was touched, not clicked with the mouse
  public Sign() { FormBorderStyle = FormBorderStyle.None; ShowInTaskbar = false; StartPosition = FormStartPosition.Manual; TopMost = true; BackColor = Color.FromArgb(11, 11, 11); ForeColor = Color.FromArgb(236, 236, 236); DoubleBuffered = true; AutoScaleMode = AutoScaleMode.None; Text = "Screen"; Cursor = Cursors.Hand; }
  protected override bool ShowWithoutActivation { get { return true; } }
  protected override CreateParams CreateParams { get { CreateParams p = base.CreateParams; p.ExStyle |= 0x80; return p; } }      // not in Alt+Tab
  protected override void OnMouseUp(MouseEventArgs e) { base.OnMouseUp(e); Finger = (GetMessageExtraInfo().ToInt64() & 0xFFFFFF00) == 0xFF515700; if (Clicked != null) Clicked(); }
  protected override void OnPaint(PaintEventArgs e) {
    float px = Word.Length < 2 ? Math.Min(ClientSize.Height * .72f, ClientSize.Width * .5f) : Math.Min(ClientSize.Height * .3f, ClientSize.Width * 1.3f / Word.Length); e.Graphics.TextRenderingHint = TextRenderingHint.AntiAlias;
    using (var f = new Font("Segoe UI Semibold", Math.Max(12, px), FontStyle.Regular, GraphicsUnit.Pixel)) using (var b = new SolidBrush(ForeColor)) using (var s = new StringFormat(StringFormatFlags.NoWrap)) { s.Alignment = s.LineAlignment = StringAlignment.Center; e.Graphics.DrawString(Word, f, b, ClientRectangle, s); } }
}
class Place { public string Id; public int[] At; public bool Mine; }      // one connected screen. Mine: the one in the laptop, where people work
class Window : Form {
  [DllImport("user32.dll")] static extern bool AllowSetForegroundWindow(int pid);
  [DllImport("dwmapi.dll")] static extern int DwmSetWindowAttribute(IntPtr h, int a, ref int v, int n);
  const string REPO = "https://github.com/fourfourdev/upgrade-your-deck", HOST = "start.example";      // .example never exists on the internet: the page can only come from the folder
  readonly string dir = AppDomain.CurrentDomain.BaseDirectory.TrimEnd('\\'), data, url, memo; readonly Color back, night; string names; readonly Choices choices; readonly WebView2 view = new WebView2(); readonly Guide guide = new Guide(); readonly JavaScriptSerializer json = new JavaScriptSerializer();
  readonly AutoResetEvent look = new AutoResetEvent(false); readonly List<Sign> signs = new List<Sign>(); readonly Stopwatch clock = Stopwatch.StartNew(); readonly string[] pair = { "", "" };      // the chosen left and right screen
  volatile bool closing; bool leave;      // leave: the window was closed while the player runs. It goes when the player is gone
  bool page, hidden, wasHere, hearing; IntPtr finger; readonly Dictionary<IntPtr, bool> outside = new Dictionary<IntPtr, bool>(); int touch, looks; bool ran; Facts facts; string driver = "", shown = "", now = ""; long blocks = -1; List<Place> all = new List<Place>();
  public Window() {
    data = File.Exists(Path.Combine(dir, "installed.txt")) ? Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "Upgrade Your Deck") : Path.Combine(dir, "data"); choices = new Choices(data); memo = Path.Combine(data, "start-window.txt");
    int port; if (!int.TryParse(Environment.GetEnvironmentVariable("UYD_PORT"), out port)) port = 8790; url = "http://127.0.0.1:" + port;
    guide.Version = Read(Path.Combine(dir, "VERSION")).Trim(); string old = Read(memo); guide.First = old == ""; guide.LidOk = old.Contains("lid"); guide.FullOk = old.Contains("full"); guide.CloseOk = old.Contains("close"); Match tap = Regex.Match(old, "(tap|without)=([0-9]+)"); if (tap.Success) { guide.TapOk = true; guide.Without = tap.Groups[1].Value == "without"; guide.Seen = int.Parse(tap.Groups[2].Value); }
    string css = Read(Path.Combine(dir, "app", "ui", "look.css")); back = Colour(css, "back", 0xFFFFFF); night = Colour(css, "night", 0x0D0E0F);      // the whole look is in look.css
    float k; using (Graphics g = CreateGraphics()) k = g.DpiX / 96f; Rectangle w = Screen.PrimaryScreen.WorkingArea;
    Text = Program.TITLE; Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath); BackColor = back; AutoScaleMode = AutoScaleMode.None; StartPosition = FormStartPosition.CenterScreen;
    MinimumSize = new Size((int)Math.Min(900 * k, w.Width), (int)Math.Min(600 * k, w.Height)); Size = new Size((int)Math.Min(1280 * k, w.Width * .94), (int)Math.Min(800 * k, w.Height * .94));
    view.Dock = DockStyle.Fill; view.DefaultBackgroundColor = back; Controls.Add(view);
    HandleCreated += delegate { Frame(back); };
    Shown += delegate { Open(); }; FormClosing += delegate(object o, FormClosingEventArgs a) { if (a.CloseReason == CloseReason.UserClosing && !closing && !MayClose()) { a.Cancel = true; return; } closing = true; look.Set(); Signs(""); }; Activated += delegate { if (wasHere) TopMost = true; };
  }
  static Color Colour(string css, string name, int other) { Match m = Regex.Match(css, "--" + name + @":\s*#([0-9a-fA-F]{6})"); return Color.FromArgb(255, Color.FromArgb(m.Success ? Convert.ToInt32(m.Groups[1].Value, 16) : other)); }
  void Frame(Color x) { int c = x.R | x.G << 8 | x.B << 16; DwmSetWindowAttribute(Handle, 35, ref c, 4); c = x.GetBrightness() < .5f ? 1 : 0; DwmSetWindowAttribute(Handle, 20, ref c, 4); }      // the title bar in the colour of the page, Windows 11. A dark one gets light buttons
  static string Read(string f) { try { return File.ReadAllText(f); } catch (IOException) { return ""; } catch (UnauthorizedAccessException) { return ""; } }
  void Remember() { try { Directory.CreateDirectory(data); File.WriteAllText(memo, "seen" + (guide.LidOk ? " lid" : "") + (guide.FullOk ? " full" : "") + (guide.CloseOk ? " close" : "") + (guide.TapOk ? (guide.Without ? " without=" : " tap=") + guide.Seen : "")); } catch (IOException) { } catch (UnauthorizedAccessException) { } }
  protected override void WndProc(ref Message m) {
    if (m.Msg == 0x219 || m.Msg == 0x7E) look.Set();      // something was plugged in or out: look at once
    if (m.Msg == 0xFF && hearing) Finger(Screens.TouchDevice(m.LParam));
    if (m.Msg == 0x2E0) { var r = (int[])Array.CreateInstance(typeof(int), 4); Marshal.Copy(m.LParam, r, 0, 4); MinimumSize = Size.Empty; SetBounds(r[0], r[1], r[2] - r[0], r[3] - r[1]); }      // moved to a screen with another scale
    base.WndProc(ref m);
  }

  // ---- the page ----
  async void Open() {
    try {
      var o = new CoreWebView2EnvironmentOptions("--host-resolver-rules=\"MAP * ~NOTFOUND\" --disable-background-networking --disable-component-update"); o.IsCustomCrashReportingEnabled = true;      // WebView2 likes to call Microsoft by itself. The page comes from the folder, so it gets no network at all
      CoreWebView2Environment e = await CoreWebView2Environment.CreateAsync(null, Path.Combine(data, "window"), o); await view.EnsureCoreWebView2Async(e);
    } catch (Exception x) {
      if (closing) return;
      if (MessageBox.Show(this, "This window needs WebView2, a part of Windows that is missing here. Open the Microsoft page to get it?\n\nWithout it you can start the player with Start.cmd in\n" + dir + "\n\n" + x.Message, Program.TITLE, MessageBoxButtons.YesNo, MessageBoxIcon.Information) == DialogResult.Yes) Go("https://developer.microsoft.com/microsoft-edge/webview2/");
      Close(); return;
    }
    if (closing) return; CoreWebView2 c = view.CoreWebView2; CoreWebView2Settings s = c.Settings; s.AreDefaultContextMenusEnabled = s.AreDevToolsEnabled = s.IsStatusBarEnabled = s.IsZoomControlEnabled = s.AreBrowserAcceleratorKeysEnabled = s.IsGeneralAutofillEnabled = s.IsPasswordAutosaveEnabled = s.IsPinchZoomEnabled = s.IsSwipeNavigationEnabled = false;
    c.SetVirtualHostNameToFolderMapping(HOST, Path.Combine(dir, "app", "ui"), CoreWebView2HostResourceAccessKind.DenyCors);
    c.NavigationStarting += delegate(object o, CoreWebView2NavigationStartingEventArgs a) { if (!a.Uri.StartsWith("https://" + HOST + "/")) a.Cancel = true; }; c.NewWindowRequested += delegate(object o, CoreWebView2NewWindowRequestedEventArgs a) { a.Handled = true; };
    c.ProcessFailed += delegate(object o, CoreWebView2ProcessFailedEventArgs a) { if (a.ProcessFailedKind == CoreWebView2ProcessFailedKind.RenderProcessExited) { page = false; c.Reload(); } };
    c.WebMessageReceived += delegate(object o, CoreWebView2WebMessageReceivedEventArgs a) { if (!a.Source.StartsWith("https://" + HOST + "/")) return; var m = json.DeserializeObject(a.WebMessageAsJson) as Dictionary<string, object>; object side; if (m != null && m.ContainsKey("do")) Do(m["do"] as string, m.TryGetValue("side", out side) ? side as string : ""); };
    c.Navigate("https://" + HOST + "/index.html"); var t = new Thread(Watch); t.IsBackground = true; t.Start();
  }

  // ---- what is there? every two seconds, and at once when something is plugged in ----
  void Watch() {
    while (!closing) {
      try { Facts f = Look(); BeginInvoke((MethodInvoker)delegate { facts = f; Step(); }); } catch (InvalidOperationException) { return; } catch (Exception) { }
      look.WaitOne(2000);
    }
  }
  Dictionary<string, object> Status(int ms) {
    var q = (HttpWebRequest)WebRequest.Create(url + "/status"); q.Timeout = ms; q.Proxy = null; q.KeepAlive = false; using (var a = q.GetResponse()) using (var r = new StreamReader(a.GetResponseStream(), Encoding.UTF8)) return new JavaScriptSerializer().DeserializeObject(r.ReadToEnd()) as Dictionary<string, object>; }
  // Windows needs two seconds to say that nobody answers on a port. The list of open ports is there at once
  bool Listening() { int port = new Uri(url).Port; try { return Array.Exists(System.Net.NetworkInformation.IPGlobalProperties.GetIPGlobalProperties().GetActiveTcpListeners(), delegate(IPEndPoint x) { return x.Port == port; }); } catch (System.Net.NetworkInformation.NetworkInformationException) { return true; } }
  // asked right before the music would stop: the last look can be some seconds old
  int PlayingNow() { try { object v; var s = Status(700); return s != null && s.TryGetValue("playing", out v) ? Convert.ToInt32(v) : 0; } catch (WebException) { } catch (IOException) { } catch (ArgumentException) { } return facts.Playing; }
  Facts Look() {
    var f = new Facts(); try {
      var s = Listening() ? Status(1500) : null; if (s != null && s.ContainsKey("blocks")) { object v; f.On = true; long b = Convert.ToInt64(s["blocks"]); f.Sound = s.TryGetValue("ddj", out v) && true.Equals(v) && b > 0 && (blocks < 0 || b != blocks) && (!s.TryGetValue("sound", out v) || true.Equals(v)); blocks = b;
        if (s.TryGetValue("playing", out v)) f.Playing = Convert.ToInt32(v); if (s.TryGetValue("version", out v)) f.Version = v as string ?? ""; if (s.TryGetValue("error", out v)) f.Error = v as string ?? ""; }
    } catch (WebException) { } catch (IOException) { } catch (ArgumentException) { } if (!f.On) blocks = -1;
    foreach (Check c in Checks.Run(dir, data, Path.Combine(dir, "player.exe"), "", false, true)) { bool stop = c.State == "stop"; switch (c.Id) {
        case "app": f.Exe &= !stop; break; case "rekordbox": f.Rekordbox = stop; break; case "controller": if (stop) f.Other = c.Name; else f.Controller = c.Name; break;
        case "driver": f.Driver = !stop; if (c.Link != null) driver = c.Link; break; case "chrome": f.Chrome = !stop; break; case "stick": f.Stick = c.State == "ok" ? "ok" : Checks.AnyStick() ? "empty" : ""; break; case "lid": f.Lid = true; break; } }
    f.Mirror = Screens.Mirrored(); if (f.Controller != "" && (f.On ? !guide.TapOk || !ran || looks++ % 5 == 0 : Extra().Count < 2)) touch = Checks.TouchScreens(); ran = f.On; f.Touch = touch;      // takes a moment, so only now and then while everything works
    Pretend(f);
    return f;
  }
  // for tests without any hardware, for example UYD_FACTS=Controller=DDJ-1000;Driver=True;Stick=ok
  static void Pretend(Facts f) { foreach (string p in (Environment.GetEnvironmentVariable("UYD_FACTS") ?? "").Split(';')) { int i = p.IndexOf('='); var x = i < 0 ? null : typeof(Facts).GetField(p.Substring(0, i)); if (x != null) x.SetValue(f, Convert.ChangeType(p.Substring(i + 1), x.FieldType)); } }
  // the screens as they are now, and what was chosen for them
  void LookAtScreens(Facts f) {
    List<int[]> at = Screens.All(); List<string> ids = Screens.Ids(); if (at.Count != ids.Count || at.Count == 0) return; string own = Screens.BuiltIn(); int work = Guide.Work(at, own == "" ? -1 : ids.FindIndex(delegate(string x) { return string.Equals(x, own, StringComparison.OrdinalIgnoreCase); }));
    var l = new List<Place>(); for (int i = 0; i < at.Count; i++) l.Add(new Place { Id = ids[i], At = at[i], Mine = i == work });
    all = l; f.Extra = Extra().Count; f.Here = work < 0; f.Laptop = own != "" && ids.Exists(delegate(string x) { return string.Equals(x, own, StringComparison.OrdinalIgnoreCase); }); choices.Look(ids, f.Extra); f.Saved = choices.Kind; f.Lost = choices.Lost; f.New = choices.New; f.Wire = Screens.Wire(Extra().ConvertAll(delegate(Place x) { return x.Id; })); Pretend(f);
  }
  List<Place> Extra() { return all.FindAll(delegate(Place x) { return !x.Mine; }); }
  static bool Has(List<Place> l, string id) { return l.Exists(delegate(Place x) { return x.Id == id; }); }
  Place Under() { Point m = Screens.Middle(Handle); return all.Find(delegate(Place x) { return m.X >= x.At[0] && m.X < x.At[0] + x.At[2] && m.Y >= x.At[1] && m.Y < x.At[1] + x.At[3]; }); }      // the screen this window is on
  // Where this window belongs. Normally on the laptop, never under the letters on a deck screen. With the laptop closed there are only deck screens: then it stays in front until the music runs, and comes back when it is needed
  void Settle(bool here) {
    if (here) {
      if (now == "live" || now == "starting") { if (now == "live" && !hidden) { hidden = true; TopMost = false; WindowState = FormWindowState.Minimized; } }
      else if (!hidden) TopMost = true; else if (now == "lost" || now == "silent" || now == "again" || !facts.On) { hidden = false; WindowState = FormWindowState.Normal; TopMost = true; }
    } else {
      if (wasHere) { TopMost = false; if (hidden) WindowState = FormWindowState.Normal; hidden = false; }
      Place p = all.Find(delegate(Place x) { return x.Mine; }); if (p != null && WindowState == FormWindowState.Normal && (wasHere || now == "assign" || now == "pickLeft" || now == "pickRight" || now == "oneScreen" || now == "onePicture") && Under() != p) {
        int w = (int)Math.Min(Width, p.At[2] * .94), h = (int)Math.Min(Height, p.At[3] * .9); Screens.Place(Handle, new[] { p.At[0] + (p.At[2] - w) / 2, p.At[1] + (p.At[3] - h) / 2, w, h }, false); }
    } wasHere = here;
  }

  // ---- show it ----
  void Step() {
    if (!page || facts == null || closing) return; LookAtScreens(facts); now = guide.Next(facts, clock.Elapsed.TotalSeconds); if (guide.First && now != "hello") { guide.First = false; Remember(); }
    if (leave && !guide.AskStop && guide.Busy == "") leave = false;      // the track ended while the question was there: ask again next time
    Settle(facts.Here); Hear(now.StartsWith("tap") || now == "noTouch"); Signs(now); string t = json.Serialize(new Dictionary<string, object> { { "show", now }, { "version", guide.Version }, { "name", facts.Controller }, { "names", names ?? (names = Checks.Names(Checks.Known(dir))) }, { "other", facts.Other }, { "error", facts.Error }, { "extra", facts.Extra }, { "saved", facts.Saved }, { "here", facts.Here }, { "wire", facts.Wire }, { "on", facts.On }, { "side", guide.Side }, { "laptop", facts.Laptop } });
    if (t != shown) { shown = t; view.CoreWebView2.PostWebMessageAsJson(t); }
  }
  // letters on the real screens while they are being chosen
  void Signs(string at) {
    var want = new Dictionary<string, string>(); List<Place> extra = Extra();
    if (at == "assign" && extra.Count > 1) { if (!Has(extra, pair[0]) || !Has(extra, pair[1]) || pair[0] == pair[1]) Guess(extra); want[pair[0]] = "L"; want[pair[1]] = "R"; }
    // the letters cover the decks, so they only come while no track plays. Without them the finger is heard as well
    else if (at.StartsWith("tap") && at != "tapWrong" && facts.Playing == 0) { string[] p = Decks(); if (at == "tapOne") { if (Has(extra, p[0])) want[p[0]] = "Tap"; } else if (Has(extra, p[0]) && Has(extra, p[1])) { want[p[0]] = at == "tapLeft" ? "Tap" : "OK"; want[p[1]] = at == "tapLeft" ? "R" : "Tap"; } }
    else if ((at == "oneScreen" || at == "onePicture") && extra.Count > 0) want[extra[0].Id] = "L + R"; else if (at == "pickLeft") foreach (Place x in extra) want[x.Id] = "Left?"; else if (at == "pickRight") foreach (Place x in extra) want[x.Id] = x.Id == pair[0] ? "L" : "Right?";
    foreach (Sign s in signs.ToArray()) if (!want.ContainsKey(s.Id)) { signs.Remove(s); s.Dispose(); }
    foreach (var w in want) {
      string id = w.Key; Sign s = signs.Find(delegate(Sign x) { return x.Id == id; }); Place p = all.Find(delegate(Place x) { return x.Id == id; });
      if (s == null) { s = new Sign { Id = id }; s.Clicked = delegate { Clicked(id); }; signs.Add(s); s.Show(); }
      if (s.Word != w.Value) { s.Word = w.Value; s.Invalidate(); } if (!Screens.At(s.Handle, p.At)) Screens.Place(s.Handle, p.At, true);
    }
  }
  // a first guess, the same as in setup.ps1: what was chosen before, or the two smallest screens from left to right
  void Guess(List<Place> extra) {
    string[] p = choices.Pair(); pair[0] = p[0]; pair[1] = p[1];
    if (pair[0] != pair[1] && Has(extra, pair[0]) && Has(extra, pair[1])) return;
    extra.Sort(delegate(Place a, Place b) { int d = (a.At[2] * a.At[3]).CompareTo(b.At[2] * b.At[3]); return d != 0 ? d : a.At[0].CompareTo(b.At[0]); });
    int l = extra[0].At[0] != extra[1].At[0] ? extra[0].At[0] < extra[1].At[0] ? 0 : 1 : extra[0].At[1] <= extra[1].At[1] ? 0 : 1; pair[0] = extra[l].Id; pair[1] = extra[1 - l].Id;
  }
  // ---- does touch work? ----
  string[] Decks() { if (choices.Kind == "one") return new[] { choices.Both(), "" }; return choices.Pair(); }
  // the part of Windows that asks for a tap on every screen and remembers which touch belongs to which one. It needs administrator rights, so Windows asks first
  void MatchTouch() { var t = new Thread(delegate() { try { using (Process p = Process.Start(Path.Combine(Environment.SystemDirectory, "MultiDigiMon.exe"), "-touch")) p.WaitForExit(); BeginInvoke((MethodInvoker)delegate { guide.Retap(); Step(); }); } catch (System.ComponentModel.Win32Exception) { } catch (InvalidOperationException) { } }); t.IsBackground = true; t.Start(); }
  void Hear(bool on) { if (on == hearing) return; hearing = Screens.HearTouch(Handle, on) && on; }
  // comes for every movement of every finger, so it has to be quick
  void Finger(IntPtr d) {
    if (d == IntPtr.Zero || !page || facts == null || guide.Busy != "") return; finger = d; string was = now; int[] r = Screens.TouchAt(d); Place p = r == null ? null : all.Find(delegate(Place x) { return x.At[0] == r[0] && x.At[1] == r[1]; }); string[] w = Decks();
    string at = p == null ? "" : p.Id == w[0] ? "left" : p.Id == w[1] ? "right" : "other"; if (signs.Count > 0 && at != "other") return;      // the letter under the finger says it better
    if (at == "other") { bool o; if (!outside.TryGetValue(d, out o)) outside[d] = o = Checks.External(Screens.TouchName(d)); if (!o) return; }      // a finger on the laptop itself
    guide.Tapped(facts, d.ToString(), at); if (guide.TapOk) Remember(); now = guide.Next(facts, clock.Elapsed.TotalSeconds); if (now != was) Step();
  }
  void Clicked(string id) { Sign s = signs.Find(delegate(Sign x) { return x.Id == id; }); if (now.StartsWith("tap")) { if (s != null && s.Finger) { guide.Tapped(facts, finger == IntPtr.Zero ? "" : finger.ToString(), id == Decks()[0] ? "left" : "right"); if (guide.TapOk) Remember(); Step(); } return; }
    if (!guide.Pick) return; if (guide.PickSide == "left") { pair[0] = id; pair[1] = ""; guide.PickSide = "right"; } else if (id != pair[0]) { pair[1] = id; guide.Pick = false; } Step(); Activate(); }
  void Save(params string[] byRole) {      // the place in the list is the role: 1 left, 2 right, 3 both sides
    var list = new List<Dictionary<string, object>>(); for (int r = 1; r < byRole.Length; r++) { Place s = all.Find(delegate(Place x) { return x.Id == byRole[r]; }); if (s != null) list.Add(new Dictionary<string, object> { { "role", r }, { "at", string.Join(",", s.At) }, { "id", s.Id }, { "main", s.Mine }, { "turn", Screens.Turn(s.Id) } }); }
    try { choices.Save(list); } catch (Exception e) { MessageBox.Show(this, e.Message, Program.TITLE); }
    guide.Change = guide.Pick = false; guide.Retap(); Remember(); if (facts.On) Start();
  }

  // ---- do it ----
  void Do(string what, string side) {
    if (what == "frame") { Frame(side == "night" ? night : back); return; }
    if (what == "ready") { page = true; shown = ""; Step(); return; } if (!page || facts == null || guide.Busy != "") return;
    List<Place> extra = Extra(); switch (what) {
      case "start": if (now != "ready" && now != "full" && now != "failed") break; guide.Failed = false; if (!guide.FullOk && now != "full" && facts.Saved != "laptop") { guide.Full = true; break; } if (guide.Full) { guide.FullOk = true; guide.Full = false; Remember(); } Start(); break;
      case "again": Stop(true); break;
      case "quit": Quit(); break;
      case "stop": guide.AskStop = false; Stop(false); break;
      case "back": guide.AskStop = false; if (leave) { leave = false; WindowState = FormWindowState.Minimized; } break;
      case "noTap": guide.Nothing(facts); break;
      case "tap": guide.Retap(); break;
      case "without": guide.Skip(facts); Remember(); break;
      case "touchFix": MatchTouch(); break;
      case "closed": guide.CloseOk = true; Remember(); break;
      case "screens": guide.Change = true; pair[0] = pair[1] = ""; break;
      case "stay": choices.Stay(); break;
      case "decks": if (choices.Kind != "") Start(); else guide.Change = true; break;
      case "hereLeft": case "hereRight": { Place u = Under(), o = extra.Find(delegate(Place x) { return x != u; }); if (now != "assignHere" || u == null || o == null) break; if (what == "hereLeft") Save(null, u.Id, o.Id); else Save(null, o.Id, u.Id); break; }
      case "ok": if (now == "assign") Save(null, pair[0], pair[1]); break;
      case "swap": { string x = pair[0]; pair[0] = pair[1]; pair[1] = x; break; }
      case "turn": if (now == "assign") { string id = pair[side == "right" ? 1 : 0]; int t = Screens.Turn(id); if (t >= 0) Screens.SetTurn(id, (t + 2) % 4); } break;
      case "pick": guide.Pick = true; guide.PickSide = "left"; break;
      case "unpick": guide.Pick = false; pair[0] = pair[1] = ""; break;
      case "one": if ((now == "oneScreen" || now == "onePicture") && extra.Count > 0) { Save(null, null, null, extra[0].Id); } break;
      case "laptop": foreach (Place x in all) if (x.Mine) { Save(null, null, null, x.Id); break; } break;
      case "extend": Go(Path.Combine(Environment.SystemDirectory, "DisplaySwitch.exe"), "/extend"); break;
      case "later": if (now == "lid") { guide.LidOk = true; Remember(); } else guide.NoStick = true; break;
      case "lid": Go(Path.Combine(Environment.SystemDirectory, "control.exe"), "/name Microsoft.PowerOptions /page pageGlobalSettings"); break;
      case "driver": if (driver.StartsWith("https://")) Go(driver); break;
      case "chrome": Go("https://www.google.com/chrome/"); break;
      case "tell": Go(REPO + "/issues/new?template=" + (facts.Controller == "" && facts.Other != "" ? "controller.yml&model=" + Uri.EscapeDataString(facts.Other) : "bug.yml")); break;
      case "download": Go(REPO + "/releases/latest"); break;
      case "log": Directory.CreateDirectory(data); Go(data); break;
      case "help": Go(REPO + "#readme"); break;
    }
    Step(); look.Set();
  }
  void Quit() { facts.Playing = PlayingNow(); if (facts.Playing > 0) guide.AskStop = true; else Stop(false); }
  // The window is being closed. The player and the decks go with it, but never while a track plays without asking
  bool MayClose() {
    if (guide.Busy != "") { leave = true; return false; } if (!Listening()) return true; if (facts == null) facts = new Facts(); facts.On = true;
    leave = true; if (WindowState == FormWindowState.Minimized) WindowState = FormWindowState.Normal; Quit(); if (guide.AskStop && !page) { guide.AskStop = false; if (MessageBox.Show(this, "Stop the music?", Program.TITLE, MessageBoxButtons.YesNo) == DialogResult.Yes) Stop(false); else leave = false; } Step(); return false;
  }
  void Go(string what, string more = "") { try { Process.Start(what, more); } catch (Exception e) { MessageBox.Show(this, what + "\n\n" + e.Message, Program.TITLE); } }
  void Start() { try { choices.Use(); } catch (IOException) { } catch (UnauthorizedAccessException) { } Run("start.ps1", "starting", delegate(int code) { guide.Failed = code == 1; }); }
  void Stop(bool again) { Run("stop.ps1", again ? "starting" : "stopping", delegate(int code) { if (code != 0) { leave = false; MessageBox.Show(this, "The player did not stop. Please end player.exe in the Task Manager.", Program.TITLE); } else if (again && !leave) Start(); else if (leave) { closing = true; Close(); } }); }
  void Run(string script, string text, Action<int> done) {
    guide.Busy = text; Step(); var t = new Thread(delegate() {
      int code = 1; try {
        var i = new ProcessStartInfo(Path.Combine(Environment.SystemDirectory, @"WindowsPowerShell\v1.0\powershell.exe"), "-NoProfile -ExecutionPolicy Bypass -File \"" + Path.Combine(dir, script) + "\" -FromApp"); i.UseShellExecute = false; i.CreateNoWindow = true; i.WorkingDirectory = dir;
        using (Process p = Process.Start(i)) { AllowSetForegroundWindow(p.Id); p.WaitForExit(); code = p.ExitCode; }
      } catch (Exception) { }
      Facts f = null; try { f = Look(); } catch (Exception) { }      // look first, so the window does not jump back to the old state for a moment
      try { BeginInvoke((MethodInvoker)delegate { if (f != null) facts = f; guide.Busy = ""; done(code); if (closing) return; if (leave && guide.Busy == "") { if (facts.On) Quit(); else { closing = true; Close(); return; } } Step(); look.Set(); }); } catch (InvalidOperationException) { }
    }); t.IsBackground = true; t.Start();
  }
}
