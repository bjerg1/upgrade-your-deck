// The setup as a real 3D scene: laptop, stick, controller with cable, two screens. guide.js says what to show, this file moves it there.
// Lengths in millimetres. The parts come from setup.glb, one node per movable part, so better models only replace that file.
import * as THREE from 'three';
import { GLTFLoader } from './lib/loaders/GLTFLoader.js';

const V = (x, y, z) => new THREE.Vector3(x, z, -y);      // Blender (z up) to three (y up)
const FLOOR = -55, LAP = V(0, 460, FLOOR), LAPS = 1.22;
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
let now = performance.now(), busy = true; const wake = () => { busy = true; };

export async function makeScene(canvas) {
  const r = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: 'low-power' });
  r.setPixelRatio(Math.min(devicePixelRatio, 2)); r.toneMapping = THREE.AgXToneMapping; r.toneMappingExposure = num('exposure'); r.shadowMap.enabled = true; r.shadowMap.type = THREE.VSMShadowMap; r.setClearColor(0, 0);
  const scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(24, 1, 100, 9000);

  // studio light: a few soft boxes, seen by the shiny parts as reflections
  { const s = new THREE.Scene(); s.background = new THREE.Color(.34, .34, .345);
    const box = (x, y, z, w, h, e) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(look('light')).multiplyScalar(e), side: THREE.DoubleSide })); m.position.set(x, y, z); m.lookAt(0, 0, 0); s.add(m); };
    box(-5, 8, -5, 9, 4, 7); box(8, 3, -2, .7, 7, 12); box(-6, 4, 9, 8, 4, 2.2); box(0, 2.2, -9, 14, .6, 9); box(7, 6, 6, 3, 6, 1.6);
    const p = new THREE.PMREMGenerator(r); scene.environment = p.fromScene(s, .025).texture; scene.environmentIntensity = num('light-room'); p.dispose(); }
  const sun = new THREE.DirectionalLight(look('light'), num('light-sun')); sun.position.set(-520, 1500, -520); sun.target.position.set(0, 0, -160); sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048); sun.shadow.radius = 14; sun.shadow.blurSamples = 20; sun.shadow.bias = -.0004; sun.shadow.normalBias = 2;
  Object.assign(sun.shadow.camera, { left: -760, right: 760, top: 760, bottom: -760, near: 300, far: 2900 }); scene.add(sun, sun.target);
  const fill = new THREE.DirectionalLight(look('light'), num('light-fill')); fill.position.set(500, 700, 1100); scene.add(fill);
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(6000, 6000), new THREE.ShadowMaterial({ opacity: num('shadow') })); floor.rotation.x = -Math.PI / 2; floor.position.y = FLOOR; floor.receiveShadow = true; floor.renderOrder = -2; scene.add(floor);

  const gltf = await new GLTFLoader().loadAsync('./setup.glb'), G = {}; gltf.scene.updateMatrixWorld(true);
  const take = n => gltf.scene.getObjectByName('E_' + n);
  const groups = { laptop: ['laptop', 'deckel'], stick: ['stick'], controller: ['controller', 'jogL', 'jogR'], left: ['screenL'], right: ['screenR'] };

  const GHOST = num('ghost-strength'), CONTACT = num('shadow-contact');
  // ---- one part: solid, a ghost (missing, with an outline) or quiet (there, but not the topic now) ----
  class Part {
    constructor(name, nodes, from, shadow) {
      this.name = name; this.g = new THREE.Group(); this.in = new Val(0); this.solid = new Val(0); this.ghost = new Val(0); this.line = new Val(0); this.from = from; this.mats = []; this.ghosts = []; this.home = new THREE.Vector3(); this.tilt = 0;
      for (const n of nodes) this.g.add(n); scene.add(this.g);
      const seen = new Map(), all = []; this.g.traverse(o => o.isMesh && all.push(o));
      for (const o of all) {
        if (!seen.has(o.material)) { const m = o.material.clone(); tune(m); seen.set(o.material, m); this.mats.push(m); }
        o.material = seen.get(o.material); o.castShadow = o.receiveShadow = true;
        const pre = new THREE.Mesh(o.geometry, PRE), gh = new THREE.Mesh(o.geometry, this.gm ||= new THREE.MeshStandardMaterial({ color: look('ghost'), roughness: .8, transparent: true, opacity: .2, depthWrite: false, depthFunc: THREE.LessEqualDepth, polygonOffset: true, polygonOffsetFactor: -1 }));
        pre.renderOrder = 5; gh.renderOrder = 6; pre.layers.enable(1); this.ghosts.push(pre, gh); o.add(pre, gh); (this.meshes ||= []).push(o);
      }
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
      const k = 1 - this.in.v; this.g.position.copy(this.home).addScaledVector(this.from, k); const s = this.solid.v, on = s > .004, full = s > .996; if (full !== this.full) { this.full = full; for (const m of this.mats) { m.transparent = !full; m.needsUpdate = true; } for (const o of this.meshes) o.renderOrder = full ? 0 : 5.5; }      // fading: the depth is drawn first, so nothing inside shines through
      for (const m of this.mats) m.opacity = s;
      for (const o of this.meshes) { o.material.visible = on; o.castShadow = s > .5; }
      const g = this.ghost.v * (1 - s * .9), gv = g > .01, fade = on && !full; this.gm.opacity = GHOST * g; for (const o of this.ghosts) o.visible = gv || fade && o.material === PRE;
      this.contact.material.opacity = Math.max(s, this.ghost.v * .18) * CONTACT * Math.max(0, 1 - Math.abs(k) * 1.6);
    }
  }
  const PRE = new THREE.MeshBasicMaterial({ colorWrite: false });
  const P = {
    laptop: new Part('laptop', groups.laptop.map(take), new THREE.Vector3(0, 60, -420), [0, LAP.z + 139, 620, 480, 42]),
    stick: new Part('stick', groups.stick.map(take), new THREE.Vector3(-190, 0, 0), [-262, 0, 130, 50, 10]),
    controller: new Part('controller', groups.controller.map(take), new THREE.Vector3(0, 90, 460), [0, 186, 920, 570, 52]),
    left: new Part('left', groups.left.map(take), new THREE.Vector3(0, 240, 0), [-232, -30, 190, 60, 16]),
    right: new Part('right', groups.right.map(take), new THREE.Vector3(0, 240, 0), [232, -30, 190, 60, 16]),
  };
  P.laptop.home.copy(LAP); P.laptop.g.scale.setScalar(LAPS);
  const socket = LAP.clone().add(V(-165, -46, 3).multiplyScalar(LAPS)); P.stick.home.copy(socket); P.stick.g.scale.setScalar(LAPS); P.stick.contact.position.set(socket.x - 50, FLOOR + .4, socket.z);
  const node = n => { for (const p of Object.values(P)) { const o = p.g.getObjectByName('E_' + n); if (o) return o; } };
  const lid = node('deckel'), jogs = [node('jogL'), node('jogR')], lidV = new Val(-16), spin = new Val(0); let turn = 0;

  const swap = new Val(0), GAP = P.right.g.getObjectByName('E_screenR').position.x - P.left.g.getObjectByName('E_screenL').position.x;      // 1: the two screens have changed places
  // ---- cable: grows out of the controller, then the plug snaps into the laptop ----
  const plug = new Val(0), CAB = new THREE.MeshStandardMaterial({ color: 0x070708, roughness: .42 }), STEEL = new THREE.MeshStandardMaterial({ color: 0x9a9a9c, metalness: 1, roughness: .28 });
  const port = LAP.clone().add(V(165, -60, 6).multiplyScalar(LAPS)), back = V(190, -2, -22);
  const head = new THREE.Group(); { const b = new THREE.Mesh(new THREE.CapsuleGeometry(5.2, 24, 8, 20), CAB); b.rotation.z = Math.PI / 2; b.scale.set(.78, 1, 1.25); b.position.x = 24; const t = new THREE.Mesh(new THREE.BoxGeometry(12, 3.4, 10), STEEL); t.position.x = 4; head.add(b, t); head.traverse(o => o.castShadow = true); }
  const tube = new THREE.Mesh(new THREE.BufferGeometry(), CAB); tube.castShadow = true; scene.add(tube, head); let lastPlug = -1, lastIn = -1;
  function cable() {
    const c = P.controller, k = plug.v, off = 1 - k; const vis = c.solid.v > .4; tube.visible = head.visible = vis; if (!vis || (k === lastPlug && c.in.v === lastIn)) return; lastPlug = k; lastIn = c.in.v;
    head.position.copy(port).add(new THREE.Vector3(off * 150, Math.sin(Math.min(1, off * 1.4) * Math.PI) * 18 - Math.min(1, off * 3) * 4, off * 60)); head.rotation.y = -off * .9;
    const e = new THREE.Vector3(44, 0, 0).applyEuler(head.rotation).add(head.position), e2 = new THREE.Vector3(96, 0, 0).applyEuler(head.rotation).add(head.position), a = back.clone().add(c.g.position);
    const curve = new THREE.CatmullRomCurve3([a, a.clone().add(new THREE.Vector3(2, -10, -34)), new THREE.Vector3(a.x + 34, FLOOR + 4, a.z - 86), new THREE.Vector3(330 + off * 30, FLOOR + 4, (a.z - 110 + port.z) / 2), e2.setY(Math.max(FLOOR + 4, e2.y - 3)), e], false, 'centripetal');
    tube.geometry.dispose(); tube.geometry = new THREE.TubeGeometry(curve, 90, 3.1, 12);
  }

  // ---- displays: canvases on the laptop and on the two screens ----
  function display(n, w, h) {
    const o = node(n), c = document.createElement('canvas'); c.width = w; c.height = h; const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
    const uv = [], p = o.geometry.attributes.position; o.geometry.computeBoundingBox(); const bb = o.geometry.boundingBox, s = bb.getSize(new THREE.Vector3()), tall = s.y > s.z ? 'y' : 'z';
    for (let i = 0; i < p.count; i++) { const v = tall === 'y' ? (p.getY(i) - bb.min.y) / s.y : (bb.max.z - p.getZ(i)) / s.z; uv.push((p.getX(i) - bb.min.x) / s.x, v); }
    o.geometry.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); const m = o.material; m.color.set(0); m.roughness = .16; m.metalness = 0; m.emissive = new THREE.Color(1, 1, 1); m.emissiveMap = t; m.emissiveIntensity = 1.15; m.envMapIntensity = .55; m.needsUpdate = true;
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
    all: [[-190, 1560, 1880], [0, -30, -120], 23], laptop: [[-170, 740, 760], [0, 90, -430], 24], screens: [[-70, 760, 1330], [0, 40, 10], 23.5], controller: [[-260, 1080, 1560], [0, -10, 120], 23], stick: [[-560, 520, 380], [-215, -10, -500], 21], live: [[-120, 1330, 1960], [0, -10, -90], 23] };
  const C = {}; for (const [i, a] of ['px', 'py', 'pz', 'tx', 'ty', 'tz', 'f'].entries()) C[a] = new Val([...VIEWS.all[0], ...VIEWS.all[1], VIEWS.all[2]][i]);
  const mouse = { x: 0, y: 0, sx: 0, sy: 0 }; addEventListener('pointermove', e => { mouse.x = e.clientX / innerWidth - .5; mouse.y = e.clientY / innerHeight - .5; wake(); });
  function view(name, ms = 1300) { const v = VIEWS[name], a = [...v[0], ...v[1], v[2]]; ['px', 'py', 'pz', 'tx', 'ty', 'tz', 'f'].forEach((k, i) => C[k].go(a[i], ms, 'inout')); }
  const size = () => { const w = canvas.clientWidth, h = canvas.clientHeight; if (!w || !h) return; r.setSize(w, h, false); cam.aspect = w / h; const d = r.getDrawingBufferSize(new THREE.Vector2()); mask.setSize(d.x, d.y); lineM.uniforms.px.value.set(r.getPixelRatio() / d.x, r.getPixelRatio() / d.y); wake(); }; addEventListener('resize', size); size();

  const ray = new THREE.Raycaster(); const at = e => { const b = canvas.getBoundingClientRect(); ray.setFromCamera(new THREE.Vector2((e.clientX - b.left) / b.width * 2 - 1, 1 - (e.clientY - b.top) / b.height * 2), cam); for (const n of ['left', 'right', 'stick', 'laptop', 'controller']) if (P[n].solid.v > .5 && ray.intersectObject(P[n].g, true).length) return n; return null; };
  const paint = {}; let last = 0, frames = 0;
  function loop(t) {
    requestAnimationFrame(loop); now = t; const live = Object.values(P).some(p => p.line.v > .01) || spin.v > .001 || Object.keys(paint).length || Math.abs(mouse.x - mouse.sx) + Math.abs(mouse.y - mouse.sy) > .002; if (!busy && !live && !vals.size) return; if (!vals.size && !busy && t - last < 30) return;
    const dt = Math.min(60, t - last); last = t; busy = false; for (const v of vals) v.step();
    mouse.sx += (mouse.x - mouse.sx) * .06; mouse.sy += (mouse.y - mouse.sy) * .06;
    for (const p of Object.values(P)) p.step(); { const k = swap.v, up = Math.sin(k * Math.PI) * 110; for (const [n, d] of [['left', 1], ['right', -1]]) { P[n].g.position.x += GAP * k * d; P[n].g.position.y += up; P[n].g.position.z += up * .8 * d; P[n].contact.position.x = d * -232 + GAP * k * d; if (k) P[n].contact.material.opacity *= 1 - up / 130; } } lid.rotation.x = -THREE.MathUtils.degToRad(lidV.v); turn += dt * .0034 * spin.v; for (const j of jogs) j.rotation.y = -turn; cable();
    for (const [n, f] of Object.entries(paint)) { f(D[n].x, D[n].c, t); D[n].t.needsUpdate = true; } for (const d of Object.values(D)) d.m.emissiveIntensity = 1.15 * d.light.v;
    const a = calm.matches ? 0 : 1; cam.position.set(C.px.v + mouse.sx * 150 * a, C.py.v - mouse.sy * 90 * a, C.pz.v); cam.fov = C.f.v * Math.max(1, 1.62 / cam.aspect); const W = canvas.clientWidth, H = canvas.clientHeight; cam.setViewOffset(W, H, W > 900 ? -W * .145 : -W * .1, 0, W, H); cam.lookAt(C.tx.v, C.ty.v, C.tz.v);
    r.render(scene, cam);
    const g = Math.max(...Object.values(P).map(p => p.line.v)); if (g > .01) {
      // mask: first everything that stands in front, black, then the missing part, white. The line runs around what is left
      const vis = new Map(); for (const p of Object.values(P)) for (const o of p.ghosts) { vis.set(o, o.visible); o.visible = false; } const fl = floor.visible; floor.visible = false; for (const p of Object.values(P)) p.contact.visible = false;
      r.shadowMap.autoUpdate = false; r.setRenderTarget(mask); r.setClearColor(0, 1); r.clear(); const solid = Object.values(P).filter(p => p.solid.v < .5).map(p => p.meshes).flat(); for (const o of solid) o.material.visible = false;
      scene.overrideMaterial = BLACK; const off = solid.map(o => [o, o.layers.mask]); for (const o of solid) o.layers.mask = 0; r.render(scene, cam); for (const [o, m] of off) o.layers.mask = m;
      for (const p of Object.values(P)) for (const o of p.ghosts) o.visible = vis.get(o) && p.line.v > .01; cam.layers.set(1); scene.overrideMaterial = WHITE; r.autoClear = false; r.render(scene, cam); r.autoClear = true;
      r.setRenderTarget(null); r.setClearColor(0, 0); scene.overrideMaterial = null; cam.layers.set(0); r.shadowMap.autoUpdate = true; floor.visible = fl; for (const [o, v] of vis) o.visible = v; for (const p of Object.values(P)) p.contact.visible = true;
      lineM.uniforms.t.value = calm.matches ? .6 : t / 1000; lineM.uniforms.a.value = g; r.autoClear = false; r.render(scene2, cam2); r.autoClear = true; }
    frames++;
  }
  requestAnimationFrame(loop);
  function tune(m) { m.envMapIntensity = 1; const n = m.name; if (n === 'glas' || n === 'BILD') { m.roughness = .08; } if (n === 'vinyl') { m.color.setRGB(.012, .012, .013); m.roughness = .52; m.anisotropy = 0; m.envMapIntensity = .5; } if (n === 'seite') { m.color.setRGB(.045, .045, .048); m.roughness = .5; } if (n === 'ring') { m.emissive = new THREE.Color(.5, .5, .5); m.emissiveIntensity = .35; } }
  function blob(w, h, soft) { const c = document.createElement('canvas'), k = 256 / Math.max(w, h); c.width = Math.ceil(w * k); c.height = Math.ceil(h * k); const x = c.getContext('2d'); x.filter = `blur(${soft * k}px)`; x.fillStyle = '#000'; const p = soft * 2.1 * k; x.fillRect(p, p, c.width - 2 * p, c.height - 2 * p); return new THREE.CanvasTexture(c); }
  return { P, D, swap, view, plug, lid: lidV, spin, paint, at, wake, calm, info: () => ({ frames, tris: r.info.render.triangles, vals: vals.size }), THREE, cam, size };
}
