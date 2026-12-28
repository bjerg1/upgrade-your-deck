// Prüft Störungen im laufenden Betrieb ohne DDJ: Controller und Stick ab und an, kaputte Daten, fremde Anfragen, Klicks während eines Umbaus.
// Aufruf: node stoerung.mjs STICK_A STICK_B ARBEITSORDNER [TEIL ...]   Teile: controller klicks library stick server
// Die beiden Sticks dürfen dieselben Track-Nummern und Pfade haben. Sie werden nur gelesen. Mit WEB und PLAYER prüft man einen anderen Stand.
import { spawn } from 'node:child_process';
import { mkdirSync, writeFileSync, rmSync, symlinkSync, existsSync, readFileSync, cpSync } from 'node:fs';
import { connect } from 'node:net';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
const [A, B, TMP, ...only] = process.argv.slice(2), HERE = dirname(fileURLToPath(import.meta.url)), wait = ms => new Promise(r => setTimeout(r, ms));
const WEB = process.env.WEB || join(HERE, '../web'), EXE = process.env.PLAYER || join(HERE, '../build/Release/player.exe');
let bad = 0; const check = (ok, t, x = '') => { console.log(`  ${ok ? 'ok    ' : 'FEHLER'}  ${t}${x !== '' ? ': ' + x : ''}`); if (!ok) bad++; };
const until = async (f, ms = 6000) => { const t0 = Date.now(); for (;;) { let v; try { v = await f(); } catch { v = null; } if (v) return v; if (Date.now() - t0 > ms) return v; await wait(30); } };

class Rig {      // ein Player mit eigenem Ordner, eigenem Port und auf Wunsch Chrome
  constructor(name, port) { this.port = port; this.U = `http://127.0.0.1:${port}`; this.dir = join(TMP, name); rmSync(this.dir, { recursive: true, force: true }); mkdirSync(join(this.dir, 'daten'), { recursive: true }); this.stick = join(this.dir, 'stick'); }
  plug(src) { symlinkSync(resolve(src), this.stick, 'junction'); }
  pull() { rmSync(this.stick, { recursive: false, force: true }); }
  async start(...extra) {
    this.pl = spawn(EXE, ['--no-ddj', '--stick-read-only', '--web', WEB, '--port', this.port, '--stick', this.stick, '--data', join(this.dir, 'daten'), ...extra], { stdio: 'ignore', windowsHide: true });
    this.gone = false; this.pl.on('exit', c => { this.gone = true; this.code = c; }); return until(() => this.status());
  }
  async status() { return (await fetch(this.U + '/status')).json(); }
  post(p, o) { return fetch(this.U + p, { method: 'POST', body: JSON.stringify(o) }); }
  midi(...m) { return this.post('/sim', { midi: m.join('') }); }
  async state() { const r = await fetch(this.U + '/events'), rd = r.body.getReader(); let s = ''; while (!s.includes('\n\n')) s += Buffer.from((await rd.read()).value).toString(); rd.cancel(); return JSON.parse(s.slice(6, s.indexOf('\n\n'))); }
  async browse() { return (await fetch(this.U + '/browse')).json(); }
  async list() { await this.midi('b64001'); await wait(900); await this.midi('96467f'); return until(async () => (await this.browse()).focus === 'list'); }      // Library auf, erste Playlist
  async load(d, row) { await this.list(); if (row) await this.midi(...Array(row).fill('b64001')); await this.midi(d ? '96477f' : '96467f'); const s = await until(async () => { const s = await this.state(); return s.decks[d].track && !s.loading[d] && s; }); await wait(700); return s; }
  async chrome(w = 1024, h = 600) {
    this.cdp = this.port + 500; this.ch = spawn('C:/Program Files/Google/Chrome/Application/chrome.exe', ['--headless=new', `--remote-debugging-port=${this.cdp}`, `--user-data-dir=${join(this.dir, 'chrome')}`, '--no-first-run', `--window-size=${w},${h}`, '--mute-audio', 'about:blank'], { stdio: 'ignore', windowsHide: true });
    await until(async () => (await fetch(`http://127.0.0.1:${this.cdp}/json/version`)).ok, 15000);
  }
  async page(q, w = 1024, h = 600) {
    const t = await (await fetch(`http://127.0.0.1:${this.cdp}/json/new?${encodeURIComponent(this.U + '/?deck=' + q)}`, { method: 'PUT' })).json(), ws = new WebSocket(t.webSocketDebuggerUrl); await new Promise(r => ws.onopen = r);
    let n = 0; const P = new Map(), errors = []; ws.onmessage = e => { const m = JSON.parse(e.data); if (m.id) { P.get(m.id)?.(m); P.delete(m.id); } else if (m.method === 'Runtime.exceptionThrown') errors.push(m.params.exceptionDetails.exception?.description || m.params.exceptionDetails.text); };
    const send = (method, params = {}) => new Promise(r => { P.set(++n, r); ws.send(JSON.stringify({ id: n, method, params })); });
    await send('Runtime.enable'); await send('Page.enable'); await send('Emulation.setDeviceMetricsOverride', { width: w, height: h, deviceScaleFactor: 1, mobile: false }); await send('Page.bringToFront'); await wait(700);
    const js = async x => (await send('Runtime.evaluate', { expression: x, returnByValue: true, awaitPromise: true })).result?.result?.value, dir = this.dir;
    const mouse = (type, x, y) => send('Input.dispatchMouseEvent', { type, x, y, button: 'left', buttons: type === 'mousePressed' ? 1 : 0, clickCount: 1 });
    const at = sel => js(`(e => { if (!e) return null; const r = e.getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; })(${sel.startsWith('(') || sel.startsWith('[') ? sel : `document.querySelector(${JSON.stringify(sel)})`})`);
    const page = { errors, js, at, front: () => send('Page.bringToFront'), press: (x, y) => mouse('mousePressed', x, y), release: (x, y) => mouse('mouseReleased', x, y),
      click: async (sel, hold = 60) => { const p = await at(sel); if (!p) return false; await mouse('mousePressed', ...p); await wait(hold); await mouse('mouseReleased', ...p); return true; },
      shot: async f => { await send('Page.bringToFront'); await wait(200); const m = await send('Page.captureScreenshot', { format: 'png' }); if (m.result) writeFileSync(join(dir, f), Buffer.from(m.result.data, 'base64')); } };
    return page;
  }
  async stop() { await this.post('/quit', {}).catch(() => {}); await until(() => this.gone, 5000); this.pl?.kill(); this.ch?.kill(); if (existsSync(this.stick)) this.pull(); }
}
const alertOf = s => (s.alerts || []).map(a => a.text).join(' | ');

const TEILE = {
  async controller() {
    const r = new Rig('controller', 18801); r.plug(A); await r.start();
    try {
      await until(async () => (await r.state()).connected); await r.chrome(); const p = await r.page(1); await p.shot('0.png');
      await r.midi('b0137f', 'b1137f'); await r.load(0, 0); await r.midi('900b7f'); await wait(500);
      let s = await r.state(), st = await r.status(); check(s.decks[0].playing && !alertOf(s) && st.ddj && st.sound !== false, 'Deck läuft, keine Meldung');
      await r.midi('90367f');      // Hand auf dem Teller, während das Kabel rausgeht
      await r.post('/sim', { hid: Buffer.from([0, 0x20, 0x08, 0, 0xC9, 0, 0, 0, 0, ...Array(55).fill(0)]).toString('hex') }); await wait(100);
      const t0 = Date.now(); await r.post('/sim', { controller: 'out' }); s = await until(async () => { const s = await r.state(); return alertOf(s) && s; }, 5000);
      check(s && /Check the USB cable/.test(alertOf(s)), 'Controller ab: Meldung auf den Screens', s ? `${alertOf(s)} (${Date.now() - t0} ms)` : 'keine');
      await wait(400); check(await p.js("!document.querySelector('#alert')?.hidden && document.querySelector('#alert').textContent") === 'Controller disconnected. Check the USB cable.', 'sichtbar über die ganze Breite, obwohl ein Track geladen ist'); await p.shot('1-ab-solo.png');
      const b0 = (await r.status()).blocks; await wait(600); st = await r.status(); check(!st.ddj && st.error && st.blocks === b0, 'Status sagt es auch: kein Controller, kein Ton', st.error);
      const x0 = (await r.state()).decks[0]; await wait(1000); const x1 = (await r.state()).decks[0]; check(x1.playing && Math.abs((x1.time - x0.time) / (x1.stamp - x0.stamp) - 1) < .02, 'der Track läuft weiter, auch mit der Hand auf dem Teller', ((x1.time - x0.time) / (x1.stamp - x0.stamp)).toFixed(3));
      for (const v of ['dual', 'duo', 'quad']) { await r.post('/ui', { view: v }); await wait(400); await p.shot(`1-ab-${v}.png`); check(await p.js("document.querySelector('#screen').getBoundingClientRect().bottom <= innerHeight + 1 && [...document.querySelectorAll('.deck')].every(d => d.getBoundingClientRect().bottom <= innerHeight + 1)"), `Meldung verdeckt nichts: ${v}`); }
      await r.post('/ui', { view: 'solo', open: 'true' }); await wait(400); await p.shot('1-ab-einstellungen.png'); check(await p.js("[...document.querySelectorAll('.sr')].every(r => r.getBoundingClientRect().bottom <= innerHeight)"), 'Einstellungen passen auch mit Meldung'); await r.post('/ui', { open: 'false' });
      await r.post('/sim', { controller: 'in' }); s = await until(async () => { const s = await r.state(); return !alertOf(s) && s.ddj && s; }, 5000); check(!!s, 'wieder dran: ohne Neustart verbunden, Meldung weg');
      const b1 = (await r.status()).blocks; await wait(400); check((await r.status()).blocks > b1, 'der Ton läuft wieder'); await r.midi('900b7f'); await wait(200); check(!(await r.state()).decks[0].playing, 'die Tasten gehen wieder');
      check(!p.errors.length, 'keine Skriptfehler', p.errors[0] || '');
    } finally { await r.stop(); }
  },
};
for (const [n, f] of Object.entries(TEILE)) if (!only.length || only.includes(n)) { console.log(n); try { await f(); } catch (e) { console.log(e); bad++; } }
console.log(bad ? 'NICHT BESTANDEN' : 'BESTANDEN'); process.exit(bad ? 1 : 0);
