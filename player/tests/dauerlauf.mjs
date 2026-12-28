// Dauerlauf ohne DDJ: zwei Decks spielen, laden und scratchen im Wechsel. Aufruf: node dauerlauf.mjs STICK ARBEITSORDNER MINUTEN
import { spawn, execFileSync } from 'node:child_process';
import { mkdirSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
const [stick, tmp, min] = process.argv.slice(2), HERE = dirname(fileURLToPath(import.meta.url)), PORT = +process.env.PORT || 18792, U = `http://127.0.0.1:${PORT}`, wait = ms => new Promise(r => setTimeout(r, ms));
mkdirSync(tmp, { recursive: true });
const pl = spawn(process.env.PLAYER || join(HERE, '../build/Release/player.exe'), ['--no-ddj', '--stick-read-only', '--port', PORT, '--stick', stick, '--web', join(HERE, '../web'), '--data', join(tmp, 'daten')], { stdio: 'ignore', windowsHide: true });
let weg = false; pl.on('exit', c => { weg = c; });
const post = (p, o) => fetch(U + p, { method: 'POST', body: JSON.stringify(o) }), midi = (...m) => post('/sim', { midi: m.join('') }), state = async () => { const r = await fetch(U + '/events'), rd = r.body.getReader(); let s = ''; while (!s.includes('\n\n')) s += Buffer.from((await rd.read()).value).toString(); rd.cancel(); return JSON.parse(s.slice(6, s.indexOf('\n\n'))); }, stat = async () => (await fetch(U + '/status')).json();
const mem = () => Math.round(+execFileSync('powershell', ['-NoProfile', '-c', `(Get-Process -Id ${pl.pid}).PrivateMemorySize64/1MB`]).toString().replace(',', '.'));
const pos = [0, 0], hid = (fl, a, b) => { pos[0] = (pos[0] + a) & 65535; pos[1] = (pos[1] + b) & 65535; const h = Buffer.alloc(64); h[1] = 0x20; h[2] = fl; h[4] = 0xC9; h.writeUInt16LE(pos[0], 5); h.writeUInt16LE(pos[1], 7); return post('/sim', { hid: h.toString('hex') }); };
await wait(2000);
for (const c of [0, 1]) await midi(...[0, 4, 7, 11, 15].flatMap(n => [`b${c}${n.toString(16).padStart(2, '0')}40`, `b${c}${(n + 32).toString(16)}00`]), `b${c}137f`, `b${c}337f`);
await midi('b64001'); await wait(900); await midi('96467f'); await wait(300);
const end = Date.now() + min * 60000; let n = 0, first = 0, top = 0;
while (Date.now() < end && weg === false) {
  const d = n & 1;
  await midi(`9${d}0c7f`); await midi(`9${d}0c00`); await wait(150);                    // CUE: anhalten, dann neu laden
  if (n) { await midi('b64001'); await wait(900); }
  await midi('b64001', d ? '96477f' : '96467f'); await wait(1500); await midi(`9${d}0b7f`);
  for (let i = 0; i < 200; i++) { const v = Math.round(60 * Math.sin(i / 8)); await hid(d ? 0x13 : 0x1A, d ? 0 : v, d ? v : 0); await wait(5); }
  await hid(0x12, 0, 0); 
  await midi(`94${(32 + n % 14).toString(16)}7f`, `94${(16 + n % 5).toString(16)}7f`, n & 1 ? '94467f' : '944b7f', 'b40250', 'b42200');        // Beat FX reihum, Ziel reihum
  if (n % 4 === 3) await midi('944600');
  if (n === 1) await midi('91587f', '90407f');                                         // ab jetzt Deck 2 mit SYNC, Deck 1 mit SLIP
  const keys = [[0, '14'], [0, '12'], [0, '13'], [0, '10'], [0, '11'], [0, '4d'], [0, '15'], [0, '38'], [7, '23'], [7, '26'], [7, '62'], [7, '6b'], [7, '01'], [7, '05']];
  for (let i = 0; i < 40; i++) { const [c, k] = keys[Math.floor(Math.random() * keys.length)], ch = (9 * 16 + (c ? 7 + d * 2 : d)).toString(16); await midi(ch + k + '7f'); await wait(60); await midi(ch + k + '00'); await wait(40); }
const st = await state(); if (st.decks.some(x => !Number.isFinite(x.time) || x.time < -1)) { console.log('ungültige Position', JSON.stringify(st.decks.map(x => x.time))); weg = 'Position'; }
  const m = mem(); if (n === 3) first = m; top = Math.max(top, m); n++;
}
const s = weg === false ? await stat() : null; console.log(`${n} Ladevorgänge, Speicher nach 4: ${first} MB, höchstens ${top} MB, am Ende ${weg === false ? mem() : '?'} MB`); console.log(JSON.stringify(s));
const ok = s && s.over <= 2 && s.playing === 2 && top < first * 1.6 + 100; console.log(ok ? 'BESTANDEN' : `NICHT BESTANDEN (beendet: ${weg})`);
await post('/quit', {}).catch(() => {}); await wait(500); pl.kill(); process.exit(ok ? 0 : 1);
