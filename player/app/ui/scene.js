// The setup as a real 3D scene: laptop, stick, controller with cable, two screens. guide.js says what to show, this file moves it there.
// Lengths in millimetres. The parts come from models\, one file per thing and one node per movable part, so better models only replace a file.
import * as THREE from 'three';
import { GLTFLoader } from './lib/loaders/GLTFLoader.js';
import { mergeGeometries } from './lib/utils/BufferGeometryUtils.js';
import wires from './wires.js';

const V = (x, y, z) => new THREE.Vector3(x, z, -y);      // Blender (z up) to three (y up)
export const MAC = (new URLSearchParams(location.search).get('os') || navigator.platform).toLowerCase().startsWith('mac');      // ?os=mac shows it on any computer
const FLOOR = -55, LAP = V(0, 460, FLOOR), LAPS = 1.12;
export const calm = matchMedia('(prefers-reduced-motion: reduce)');
const ease = { out: t => 1 - Math.pow(1 - t, 4), inout: t => t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2, snap: t => { const c = 1.35; return 1 + (c + 1) * Math.pow(t - 1, 3) + c * Math.pow(t - 1, 2); }, lin: t => t };

// ---- a small animation helper: every value that moves is a Val ----
const css = getComputedStyle(document.documentElement), look = n => css.getPropertyValue('--' + n).trim(), num = n => parseFloat(look(n));      // everything about the look is in look.css
const vals = new Set();
export class Val {
  constructor(v) { this.v = this.to = v; }
  go(to, ms = 700, e = 'out', wait = 0) { if (to === this.to && !this.t1) { return this; } if (to === this.to) return this; this.from = this.v; this.to = to; if (calm.matches) { ms = Math.min(ms, 160); wait = 0; } this.t0 = now + wait; this.t1 = this.t0 + ms; this.e = ease[e]; vals.add(this); wake(); return this; }
  set(v) { this.v = this.to = v; this.t1 = 0; vals.delete(this); wake(); return this; }
  step() { if (now < this.t0) return; const t = Math.min(1, (now - this.t0) / (this.t1 - this.t0)); this.v = this.from + (this.to - this.from) * this.e(t); if (t >= 1) { this.v = this.to; this.t1 = 0; vals.delete(this); } }
}
// day while things are set up, night while the music plays: { light-room: [day, night], ... } from look.css
let now = performance.now(), busy = true; const wake = () => { busy = true; };

export async function makeScene(canvas, name) {
  const r = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, stencil: true, powerPreference: 'low-power' });
  r.setPixelRatio(Math.min(devicePixelRatio, 2)); r.toneMapping = THREE.NeutralToneMapping; r.shadowMap.enabled = true; r.shadowMap.type = THREE.VSMShadowMap; r.setClearColor(0, 0);
  const scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(24, 1, 100, 9000);

  // studio light: a few soft boxes, seen by the shiny parts as reflections
  const room = floor => { const s = new THREE.Scene(); s.background = new THREE.Color(.34, .34, .345);
    const add = (x, y, z, w, h, c) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: c, side: THREE.DoubleSide })); m.position.set(x, y, z); m.lookAt(0, 0, 0); s.add(m); }, box = (x, y, z, w, h, e) => add(x, y, z, w, h, new THREE.Color(look('light')).multiplyScalar(e));
    add(0, -3, .001, 60, 60, floor); box(-5, 8, -5, 9, 4, 7); box(8, 3, -2, .7, 7, 12); box(-6, 4, 9, 8, 4, 2.2); box(0, 2.2, -9, 14, .6, 9); box(7, 6, 6, 3, 6, 1.6);
    const p = new THREE.PMREMGenerator(r), t = p.fromScene(s, .025).texture; p.dispose(); return t; };
  const day = room(new THREE.Color(look('back')).multiplyScalar(num('light-bounce'))), dusk = room(new THREE.Color(look('night'))); scene.environment = day;      // the table shines back up in its own colour
  const L = Object.fromEntries(['light-room', 'light-sun', 'light-fill', 'exposure', 'shadow'].map(n => [n, new Val(num(n))])); const mood = (night, ms) => { scene.environment = night ? dusk : day; for (const n in L) L[n].go(num(night ? 'night-' + n : n), ms, 'inout'); };
  const sun = new THREE.DirectionalLight(look('light')); sun.position.set(-520, 1500, -520); sun.target.position.set(0, 0, -160); sun.castShadow = true; sun.shadow.mapSize.set(1024, 1024); sun.shadow.radius = 7; sun.shadow.blurSamples = 12; sun.shadow.bias = -.0004; sun.shadow.normalBias = 2; sun.shadow.autoUpdate = false;
  Object.assign(sun.shadow.camera, { left: -760, right: 760, top: 760, bottom: -760, near: 300, far: 2900 }); scene.add(sun, sun.target);
  const fill = new THREE.DirectionalLight(look('light')); fill.position.set(500, 700, 1100); scene.add(fill); sun.layers.enable(1); fill.layers.enable(1);
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(6000, 6000), new THREE.ShadowMaterial()); floor.rotation.x = -Math.PI / 2; floor.position.y = FLOOR; floor.receiveShadow = true; floor.renderOrder = -2; scene.add(floor);

  const loader = new GLTFLoader(), load = async n => { const g = (await loader.loadAsync(`./models/${n}.glb`)).scene; g.updateMatrixWorld(true); return n => g.getObjectByName('E_' + n); };
  // a controller is in the picture as soon as models has a file with its name. Without one the DDJ-1000 stands in
  const file = n => load(n.toLowerCase()); name ||= 'DDJ-1000';
  // on a Mac a Mac stands on the table, everywhere else the grey laptop that belongs to nobody. Both have the same size and the same names inside
  const [lap, usb, wire, ddj] = await Promise.all([MAC ? load('laptop-mac').catch(() => load('laptop')) : load('laptop'), ...['stick', 'cable'].map(load), file(name).catch(() => file(name = 'DDJ-1000'))]);

  const GHOST = num('ghost-strength'), MISSING = num('missing-strength'), QUIET = new THREE.Color(look('ghost')), WANTED = new THREE.Color(look('missing')), CONTACT = num('shadow-contact');
  // ---- one part: solid, a ghost (missing, with an outline) or quiet (there, but not the topic now) ----
  // written like this a part can fade without a new shader, which would stop the picture for a moment
  const parts = [], SEE = { blending: THREE.CustomBlending, blendSrc: THREE.SrcAlphaFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.OneFactor, blendDstAlpha: THREE.OneMinusSrcAlphaFactor };
  class Part {
    constructor(nodes, from, shadow) {
      parts.push(this); this.g = new THREE.Group(); this.in = new Val(0); this.solid = new Val(0); this.ghost = new Val(0); this.line = new Val(0); this.from = from; this.mats = []; this.ghosts = []; this.home = new THREE.Vector3(); this.in.casts = this.solid.casts = true;
      // one merged mesh per movable node draws the depth, the shadow, the ghost and the mask for the outline. The many small materials are only drawn once
      this.gm = new THREE.MeshStandardMaterial({ color: look('ghost'), roughness: 1, transparent: true, depthWrite: false, toneMapped: false, polygonOffset: true, polygonOffsetFactor: -1, stencilWrite: true, stencilRef: parts.length, stencilFunc: THREE.NotEqualStencilFunc, stencilZPass: THREE.ReplaceStencilOp }); this.meshes = []; this.pres = [];
      const seen = new Map(); for (const n of nodes) {
        n.updateWorldMatrix(true, true); const back = n.matrixWorld.clone().invert(), all = [], geo = []; n.traverse(o => o.isMesh && all.push(o)); this.g.add(n);
        for (const o of all) {
          if (!seen.has(o.material)) { const m = Object.assign(o.material.clone(), SEE); seen.set(o.material, m); this.mats.push(m); } o.material = seen.get(o.material); o.receiveShadow = true; this.meshes.push(o);
          const g = new THREE.BufferGeometry(); g.setIndex(o.geometry.index); for (const a of ['position', 'normal']) g.setAttribute(a, o.geometry.attributes[a].clone()); geo.push(g.applyMatrix4(back.clone().multiply(o.matrixWorld)));
        }
        const one = mergeGeometries(geo), pre = new THREE.Mesh(one, PRE), gh = new THREE.Mesh(one, this.gm); gh.renderOrder = 6; pre.layers.enable(1); this.pres.push(pre); this.ghosts.push(gh); n.add(pre, gh);
      } scene.add(this.g);
      // soft contact shadow, gets lighter when the part is lifted
      this.contact = new THREE.Mesh(new THREE.PlaneGeometry(shadow[2], shadow[3]), new THREE.MeshBasicMaterial({ map: blob(shadow[2], shadow[3], shadow[4]), transparent: true, depthWrite: false, opacity: 0 })); this.contact.rotation.x = -Math.PI / 2; this.contact.position.set(shadow[0], FLOOR + .4, shadow[1]); this.contact.renderOrder = -1; scene.add(this.contact);
    }
    show(how) {      // 1 there, 'ghost' missing here, 'quiet' in the background, 0 not in the picture
      if (how === this.how) return; const was = this.how; this.how = how; const real = how === 1 || how === 'quiet', wasReal = was === 1 || was === 'quiet';
      if (real && !wasReal) { this.in.set(was === 'ghost' ? .82 : 0).go(1, was === 'ghost' ? 620 : 1000, was === 'ghost' ? 'snap' : 'out'); }
      if (!real && wasReal) this.in.go(how === 'ghost' ? 1 : .6, 500, 'inout');
      if (how === 'ghost') this.in.set(1);
      this.solid.go(how === 1 ? 1 : 0, how === 1 ? 420 : 460, 'inout'); this.ghost.go(how === 'ghost' ? 1 : how === 'quiet' ? .8 : 0, 460, 'inout'); this.line.go(how === 'ghost' ? 1 : 0, 380, 'inout');
      wake();
    }
    step() {
      const k = 1 - this.in.v; this.g.position.copy(this.home).addScaledVector(this.from, k); const s = this.solid.v, on = s > .004, full = s > .996; if (full !== this.full) { this.full = full; for (const m of this.mats) m.transparent = !full; for (const o of this.meshes) o.renderOrder = full ? 0 : 5.5; }      // fading: the depth is drawn first, so nothing inside shines through
      for (const m of this.mats) m.opacity = s;
      for (const m of this.mats) m.visible = on;
      const g = this.ghost.v * (1 - s * .9), gv = g > .01; this.gm.opacity = (GHOST + (MISSING - GHOST) * this.line.v) * g; this.gm.color.lerpColors(QUIET, WANTED, this.line.v); this.gm.color.multiplyScalar(1 - .82 * this.line.v); this.gm.emissive.copy(WANTED).multiplyScalar(.72 * this.line.v); this.gm.envMapIntensity = 1 - .7 * this.line.v; for (const o of this.ghosts) o.visible = gv; for (const o of this.pres) { o.visible = gv || on; o.castShadow = s > .5; o.renderOrder = full ? -1 : 5; }
      this.contact.material.opacity = Math.max(s, this.ghost.v * .18) * CONTACT * Math.max(0, 1 - Math.abs(k) * 1.6);
    }
  }
  const PRE = new THREE.MeshBasicMaterial({ colorWrite: false, polygonOffset: true, polygonOffsetFactor: .5, polygonOffsetUnits: 1 }), all = (get, ...n) => n.map(get), xyz = (n, s = 1) => n.getWorldPosition(new THREE.Vector3()).multiplyScalar(s);
  const PORTS = Object.fromEntries(['USBA_links', 'USBA_rechts', 'USBC_rechts', 'USBC_1', 'USBC_2', 'HDMI'].map(n => ['Laptop_' + n, LAP.clone().add(xyz(lap('buchse_Laptop_' + n), LAPS))])), stickIn = PORTS.Laptop_USBA_links, port = PORTS.Laptop_USBA_rechts;      // the sockets, as they are in the models
  // the displays in the jog wheels: one canvas per side for every controller that has them, drawn by guide.js. The wheels themselves stand still, they have no motor
  const J = {}; for (const n of ['left', 'right']) { const c = document.createElement('canvas'); c.width = c.height = 512; const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.flipY = false; t.anisotropy = r.capabilities.getMaxAnisotropy(); J[n] = { c, x: c.getContext('2d'), t }; }
  const Controller = get => { const more = { back: xyz(get('buchse_Controller_USB_B')), at: all(get, 'screenL', 'screenR').map(o => xyz(o)) }; const p = Object.assign(new Part(all(get, 'controller', 'jogL', 'jogR'), new THREE.Vector3(0, 90, 460), [0, 180, 920, 580, 52]), more); for (const m of p.mats) { const n = /BILD_Jog_links/.test(m.name) ? 'left' : /BILD_Jog_rechts/.test(m.name) ? 'right' : ''; if (n) { m.emissiveMap = J[n].t; m.emissiveIntensity = 1.2; m.envMapIntensity = .25; m.needsUpdate = true; } } return p; };
  // what holds the screens is in mount.js. Without that file two plain feet stand in for it
  { const c = new THREE.Box3().setFromObject(ddj('controller')), M = await import('./mount.js').then(m => m.default(THREE, mergeGeometries), () => 0);
    for (const n of ['screenL', 'screenR']) { const o = ddj(n), at = xyz(o); let m; o.traverse(x => { if (!x.isMesh || x.material.name === 'BILD') return; m ||= x.material; if (M) x.geometry = M.make(-at.y, c.min.z - at.z); });
      if (!M) for (const x of [-46, 46]) { const f = new THREE.Mesh(new THREE.BoxGeometry(15, 36, 7), m); f.position.set(x, -58, 26); o.add(f); } } }
  const first = Controller(ddj), KIND = { [name]: first };
  const P = {
    laptop: new Part(all(lap, 'laptop', 'deckel'), new THREE.Vector3(0, 60, -420), [0, LAP.z + 118, 560, 450, 42]),
    stick: new Part(all(usb, 'stick'), new THREE.Vector3(-190, 0, 0), [stickIn.x - 36, stickIn.z, 120, 48, 10]),
    controller: first,
    left: new Part(all(ddj, 'screenL'), new THREE.Vector3(0, 240, 0), [first.at[0].x, -30, 190, 60, 16]),
    right: new Part(all(ddj, 'screenR'), new THREE.Vector3(0, 240, 0), [first.at[1].x, -30, 190, 60, 16]),
  };
  P.laptop.home.copy(LAP); P.laptop.g.scale.setScalar(LAPS); P.stick.home.copy(stickIn).x += 11.75 * LAPS; P.stick.g.scale.setScalar(LAPS);
  const node = n => { for (const p of parts) { const o = p.g.getObjectByName('E_' + n); if (o) return o; } };
  const lid = node('deckel'), lidV = new Val(-16), spin = new Val(0); lidV.casts = true; let played = 0;
  // the controller in the picture is the one on the table
  async function kind(n) {
    if (!n || KIND[n] === P.controller) return; if (!KIND[n]) { const get = await file(n).catch(() => 0); if (!get) { KIND[n] = KIND['DDJ-1000'] || first; return; } if (!KIND[n]) { KIND[n] = Controller(get); await r.compileAsync(scene, cam); } }
    const a = P.controller, b = KIND[n]; if (a === b) return; for (const k of ['in', 'solid', 'ghost', 'line']) { const v = a[k]; b[k].set(v.v); if (v.to !== v.v) b[k].go(v.to, 500, 'inout'); a[k].set(0); } b.how = a.how; a.how = 0; P.controller = b; lastPlug = -1;
    [P.left, P.right].forEach((p, i) => { p.home.x = b.at[i].x - first.at[i].x; p.contact.position.x = b.at[i].x; }); wake();
  }

  const swap = new Val(0), GAP = () => P.controller.at[1].x - P.controller.at[0].x; swap.casts = true;      // 1: the two screens have changed places
  // ---- cable: grows out of the controller, then the plug snaps into the laptop ----
  const plug = new Val(0), CAB = new THREE.MeshStandardMaterial({ color: 0x0b0b0c, roughness: .5 }); plug.casts = true;
  const head = new THREE.Group(), tail = wire('stecker_b'), a0 = wire('stecker_a'); a0.position.set(0, 0, 0); a0.rotation.set(0, Math.PI, 0); a0.scale.setScalar(LAPS); head.add(a0); tail.position.set(0, 0, 0); tail.rotation.set(0, -Math.PI / 2, 0); for (const o of [head, tail]) o.traverse(o => { o.castShadow = o.isMesh; });
  const tube = new THREE.Mesh(new THREE.BufferGeometry(), CAB); tube.castShadow = true; scene.add(tube, head, tail); let lastPlug = -1, lastIn = -1;
  function cable() {
    const c = P.controller, k = plug.v, off = 1 - k; const vis = c.solid.v > .4; tube.visible = head.visible = tail.visible = vis; if (!vis || (k === lastPlug && c.in.v === lastIn)) return; lastPlug = k; lastIn = c.in.v;
    tail.position.copy(c.back).add(c.g.position); head.position.copy(port).add(new THREE.Vector3(off * 150, Math.sin(Math.min(1, off * 1.4) * Math.PI) * 18 - Math.min(1, off * 3) * 4, off * 60)); head.rotation.y = -off * .9;
    const e = new THREE.Vector3(33.6 * LAPS, 0, 0).applyEuler(head.rotation).add(head.position), e2 = new THREE.Vector3(84, 0, 0).applyEuler(head.rotation).add(head.position), a = tail.position.clone(); a.z -= 37.6; const y = FLOOR + 3, z = a.z - 24;
    const curve = new THREE.CatmullRomCurve3([a, a.clone().add(new THREE.Vector3(2, -4, -20)), new THREE.Vector3(a.x + 34, y, z), new THREE.Vector3(80, y, z + 6), new THREE.Vector3(262, y, z), new THREE.Vector3(338, y, z - 90), new THREE.Vector3(330 + off * 30, y, (z + port.z) / 2 - 40), e2.setY(Math.max(y, e2.y - 4)), e], false, 'centripetal');
    tube.geometry.dispose(); tube.geometry = new THREE.TubeGeometry(curve, 110, 2.3, 10);
  }

  const wired = wires({ THREE, mergeGeometries, Part, Val, P, first, socket: n => PORTS[n].clone(), floor: FLOOR, wanted: WANTED, wake });

  // ---- displays: canvases on the laptop and on the two screens ----
  function display(n, w, h) {
    const o = node(n), c = document.createElement('canvas'); c.width = w; c.height = h; const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
    const uv = [], p = o.geometry.attributes.position; o.geometry.computeBoundingBox(); const bb = o.geometry.boundingBox, s = bb.getSize(new THREE.Vector3()), tall = s.y > s.z ? 'y' : 'z';
    for (let i = 0; i < p.count; i++) { const v = tall === 'y' ? (p.getY(i) - bb.min.y) / s.y : (bb.max.z - p.getZ(i)) / s.z; uv.push((p.getX(i) - bb.min.x) / s.x, v); }
    o.geometry.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); const m = o.material; m.color.set(0); m.roughness = .16; m.metalness = 0; m.emissive = new THREE.Color(1, 1, 1); m.emissiveMap = t; m.emissiveIntensity = 1.15; m.envMapIntensity = n === 'bild_deckel' ? .12 : .3; m.needsUpdate = true;
    return { c, x: c.getContext('2d'), t, m, o, light: new Val(0) };
  }
  const D = { laptop: display('bild_deckel', 1280, 800), left: display('bild_screenL', 1024, 600), right: display('bild_screenR', 1024, 600) };

  // ---- outline around what is missing ----
  const mask = new THREE.WebGLRenderTarget(4, 4, { samples: 4 }), cam2 = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1), WHITE = new THREE.MeshBasicMaterial({ color: 0xffffff }), BLACK = new THREE.MeshBasicMaterial({ color: 0 });
  const lineM = new THREE.ShaderMaterial({ transparent: true, depthTest: false, uniforms: { m: { value: mask.texture }, px: { value: new THREE.Vector2() }, t: { value: 0 }, a: { value: 0 }, c: { value: new THREE.Color(look('line')).convertLinearToSRGB() } }, vertexShader: 'varying vec2 u;void main(){u=uv;gl_Position=vec4(position.xy,0.,1.);}',
    fragmentShader: 'varying vec2 u;uniform sampler2D m;uniform vec2 px;uniform float t,a;uniform vec3 c;void main(){float lo=1.,hi=0.;for(int i=0;i<16;i++){float w=float(i)*.3926991;vec2 d=vec2(cos(w),sin(w));for(int j=1;j<3;j++){float v=texture2D(m,u+d*px*float(j)*.72).r;lo=min(lo,v);hi=max(hi,v);}}float e=smoothstep(.15,.85,hi-lo);float glow=.62+.38*sin(t*2.6);gl_FragColor=vec4(c,e*a*glow);}' });
  const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), lineM), scene2 = new THREE.Scene(); scene2.add(quad); quad.frustumCulled = false;

  // ---- camera: a few places it travels between ----
  const VIEWS = {      // where the camera is, what it looks at, lens. The picture is shifted to the right, so the text on the left stays free
    all: [[-230, 1400, 1760], [30, 10, -105], 24], laptop: [[-190, 760, 900], [10, 90, -400], 27.5], screens: [[-80, 1030, 1430], [0, 98, 0], 25.6], controller: [[-300, 1190, 1500], [60, 78, 20], 26.9], stick: [[-330, 720, 300], [-122, 78, -390], 29.5], live: [[-150, 1090, 1660], [10, 40, -45], 23.5], wires: [[-160, 1500, 1130], [16, 22, -232], 24.8], lid: [[-230, 1400, 1760], [30, 44, -150], 25] };
  const C = {}; for (const [i, a] of ['px', 'py', 'pz', 'tx', 'ty', 'tz', 'f'].entries()) C[a] = new Val([...VIEWS.all[0], ...VIEWS.all[1], VIEWS.all[2]][i]);
  const mouse = { x: 0, y: 0, sx: 0, sy: 0 }; addEventListener('pointermove', e => { mouse.x = e.clientX / innerWidth - .5; mouse.y = e.clientY / innerHeight - .5; wake(); });
  function view(name, ms = 1300) { const v = VIEWS[name], a = [...v[0], ...v[1], v[2]]; ['px', 'py', 'pz', 'tx', 'ty', 'tz', 'f'].forEach((k, i) => C[k].go(a[i], ms, 'inout')); }
  const size = () => { const w = canvas.clientWidth, h = canvas.clientHeight; if (!w || !h) return; r.setSize(w, h, false); cam.aspect = w / h; const d = r.getDrawingBufferSize(new THREE.Vector2()); mask.setSize(d.x, d.y); lineM.uniforms.px.value.set(r.getPixelRatio() / d.x, r.getPixelRatio() / d.y); wake(); }; addEventListener('resize', size); size();

  const ray = new THREE.Raycaster(); const at = e => { const b = canvas.getBoundingClientRect(); ray.setFromCamera(new THREE.Vector2((e.clientX - b.left) / b.width * 2 - 1, 1 - (e.clientY - b.top) / b.height * 2), cam); for (const n of ['left', 'right', 'stick', 'laptop', 'controller']) if (P[n].solid.v > .5 && ray.intersectObject(P[n].g, true).length) return n; return null; };
  // a laptop that cannot keep up gets a slightly coarser picture instead of a jerky one. A few seconds later it is tried sharp again
  const sharp = r.getPixelRatio(); let few = 0, sum = 0, retry = 0; const ratio = v => { r.setPixelRatio(v); size(); };
  const again = () => { clearTimeout(retry); retry = setTimeout(() => vals.size ? again() : ratio(sharp), 8000); };
  const slow = ms => { if (!vals.size || ms > 250) return; sum += ms; if (++few < 40) return; const pr = r.getPixelRatio(), low = Math.min(1, sharp); if (sum / few > 28 && pr > low) { ratio(Math.max(low, pr * .7)); again(); } few = sum = 0; };
  const jogs = { paint: null, at: () => played, again() { J.left.at = J.right.at = -1; wake(); } }, paint = {}; let turnOf = 0, last = 0, frames = 0;
  function loop(t) {
    requestAnimationFrame(loop); now = t; const live = parts.some(p => p.line.v > .01) || spin.v > .001 || Object.keys(paint).length || Math.abs(mouse.x - mouse.sx) + Math.abs(mouse.y - mouse.sy) > .002; if (!busy && !live && !vals.size) return; if (!vals.size && !busy && t - last < 30) return;
    const dt = Math.min(60, t - last); const moved = busy || vals.size || Math.abs(mouse.x - mouse.sx) + Math.abs(mouse.y - mouse.sy) > .002; slow(t - last); last = t; busy = false;
    mouse.sx += (mouse.x - mouse.sx) * .06; mouse.sy += (mouse.y - mouse.sy) * .06;
    sun.shadow.needsUpdate = [...vals].some(v => v.casts) || !frames; for (const v of vals) v.step(); for (const p of parts) p.step(); { const k = swap.v, up = Math.sin(k * Math.PI) * 110; for (const [n, d] of [['left', 1], ['right', -1]]) { P[n].g.position.x += GAP() * k * d; P[n].g.position.y += up; P[n].g.position.z += up * .8 * d; P[n].contact.position.x = P.controller.at[d > 0 ? 0 : 1].x + GAP() * k * d; if (k) P[n].contact.material.opacity *= 1 - up / 130; } } lid.rotation.x = THREE.MathUtils.degToRad(lidV.v);      // -16: open, leaning back. 90: closed
    played += dt / 1000 * spin.v; cable(); wired.step();
    turnOf = 1 - turnOf; for (const [n, f] of Object.entries(paint)) if (n !== ['left', 'right'][turnOf]) { f(D[n].x, D[n].c, t); D[n].t.needsUpdate = true; }
    // a new picture for the graphics card costs time. So the wheels take turns, each one gets every fourth frame
    if (jogs.paint && frames % 2) { const side = frames % 4 === 1 ? 'left' : 'right', j = J[side]; const at = jogs.at(side); if (j.at !== at) { j.at = at; jogs.paint(j.x, j.c, side, at); j.t.needsUpdate = true; } } if (jogs.paint && (J.left.at !== jogs.at('left') || J.right.at !== jogs.at('right'))) wake(); for (const d of Object.values(D)) d.m.emissiveIntensity = 1.15 * d.light.v;
    const a = calm.matches ? 0 : 1; cam.position.set(C.px.v + mouse.sx * 150 * a, C.py.v - mouse.sy * 90 * a, C.pz.v); const W = canvas.clientWidth, H = canvas.clientHeight, small = THREE.MathUtils.clamp((1250 - W) / 350, 0, 1); cam.fov = C.f.v * Math.max(1, 1.62 / cam.aspect) * (1 + small * .1); cam.setViewOffset(W, H, -W * (.13 + small * .025), -H * .09, W, H); cam.lookAt(C.tx.v, C.ty.v, C.tz.v);
    scene.environmentIntensity = L['light-room'].v; sun.intensity = L['light-sun'].v; fill.intensity = L['light-fill'].v; r.toneMappingExposure = L.exposure.v; floor.material.opacity = L.shadow.v;
    r.render(scene, cam);
    const g = Math.max(...parts.map(p => p.line.v)); if (g > .01) {
      // mask: what stands in front black, the missing part white. The line runs around what is left. Only drawn again when something moved
      if (moved) { const vis = new Map(); for (const p of parts) for (const o of p.pres) { vis.set(o, o.visible); const line = p.line.v > .01; o.visible = line || p.solid.v > .5; o.material = line ? WHITE : BLACK; } cam.layers.set(1); r.setRenderTarget(mask); r.setClearColor(0, 1); r.clear(); r.render(scene, cam); r.setRenderTarget(null); r.setClearColor(0, 0); cam.layers.set(0); for (const [o, v] of vis) { o.visible = v; o.material = PRE; } }
      lineM.uniforms.t.value = calm.matches ? .6 : t / 1000; lineM.uniforms.a.value = g; r.autoClear = false; r.render(scene2, cam2); r.autoClear = true; }
    frames++;
  }
  await r.compileAsync(scene, cam); requestAnimationFrame(loop);
  function blob(w, h, soft) { const c = document.createElement('canvas'), k = 256 / Math.max(w, h); c.width = Math.ceil(w * k); c.height = Math.ceil(h * k); const x = c.getContext('2d'); x.filter = `blur(${soft * k}px)`; x.fillStyle = '#000'; const p = soft * 2.9 * k; x.fillRect(p, p, c.width - 2 * p, c.height - 2 * p); return new THREE.CanvasTexture(c); }
  return { P, D, swap, view, kind, mood, plug, lid: lidV, spin, jogs, wires: wired, played: () => played, paint, at, wake, calm, info: () => ({ frames, ratio: r.getPixelRatio(), tris: r.info.render.triangles, vals: vals.size }), THREE, cam, size };
}
