// The cables between the screens and the laptop, the hub and the adapters. guide.js says which way they go and which one is next, this file draws them.
// hub: both screens into a hub, the hub into the laptop. adapters: one adapter per screen. direct: one screen into the HDMI port of the laptop, one adapter.
// Where a port really sits is different on every laptop, so the words never name a place.
export default function wires({ THREE, mergeGeometries, Part, Val, P, first, socket, floor, wanted, wake }) {
  const at = (x, y, z) => new THREE.Vector3(x, y, z), low = floor + 3, mouth = floor + 8.5;
  const metal = new THREE.MeshStandardMaterial({ name: 'Hub', color: 0x626366, roughness: .42, metalness: .7 }), dark = new THREE.MeshStandardMaterial({ name: 'Socket', color: 0x060607, roughness: .7 });
  // a flat box with round corners and sockets in the front, standing on the table
  function box(x, z, w, d, h, holes) {
    const r = 7, s = new THREE.Shape(), a = w / 2 - 1, b = d / 2 - 1; s.moveTo(-a + r, -b); s.lineTo(a - r, -b); s.absarc(a - r, -b + r, r, -Math.PI / 2, 0); s.lineTo(a, b - r); s.absarc(a - r, b - r, r, 0, Math.PI / 2); s.lineTo(-a + r, b); s.absarc(-a + r, b - r, r, Math.PI / 2, Math.PI); s.lineTo(-a, -b + r); s.absarc(-a + r, -b + r, r, Math.PI, Math.PI * 1.5);
    const g = new THREE.ExtrudeGeometry(s, { depth: h - 2, bevelThickness: 1, bevelSize: 1, bevelSegments: 3, curveSegments: 8 }); g.rotateX(-Math.PI / 2); const o = new THREE.Group(); o.add(new THREE.Mesh(g, metal));
    o.add(new THREE.Mesh(mergeGeometries(holes.map(([hx, hw]) => { const k = new THREE.BoxGeometry(hw, 5.5, 1).toNonIndexed(); k.translate(hx, h / 2 - .6, d / 2); return k; })), dark)); o.position.set(x, floor + 1.4, z); o.updateMatrixWorld(true); return new Part([o], at(0, 70, -40), [x, z, w + 46, d + 46, 9]);
  }
  const HUB = [12, -146], AL = [-56, -150], AR = [82, -150];
  P.hub = box(...HUB, 118, 42, 14, [[-33, 15], [-9, 15], [16, 13], [38, 13]]); P.adapterL = box(...AL, 56, 26, 12, [[-14, 15], [13, 12]]); P.adapterR = box(...AR, 56, 26, 12, [[-13, 12], [14, 15]]);

  // ---- where each cable runs. from: the back of a screen, it follows the screen ----
  const back = (side, dx) => first.at[side].clone().add(P[side ? 'right' : 'left'].g.position).add(at(dx, -34, -26));
  const down = (a, ...more) => [a, a.clone().add(at(0, -34, -16)), at(a.x, low, -58), ...more], into = (x, z) => [at(x, low, z + 46), at(x, mouth, z + 27), at(x, mouth, z)];      // the last bit is straight, there the plug sits
  const port = (o, l) => { const p = socket(o), s = Math.sign(p.x); return [at(p.x + s * (62 + l), low + 1, p.z + 34), at(p.x + s * 30, p.y, p.z), p]; };
  const WAYS = {
    hub: { hdmiL: () => down(back(0, -14), at(-128, low, -76), ...into(HUB[0] - 33, HUB[1] + 21)), usbL: () => down(back(0, 16), at(-98, low, -68), ...into(HUB[0] + 16, HUB[1] + 21)), hdmiR: () => down(back(1, 14), at(150, low, -76), ...into(HUB[0] - 9, HUB[1] + 21)), usbR: () => down(back(1, -16), at(120, low, -68), ...into(HUB[0] + 38, HUB[1] + 21)),
      upL: () => [at(HUB[0] - 58, mouth, HUB[1]), at(HUB[0] - 86, low, HUB[1] - 2), at(-190, low, -166), at(-290, low, -230), ...port('Laptop_USBC_2', 0)] },
    adapters: { hdmiL: () => down(back(0, -14), ...into(AL[0] - 14, AL[1] + 13)), usbL: () => down(back(0, 14), ...into(AL[0] + 13, AL[1] + 13)), hdmiR: () => down(back(1, 14), ...into(AR[0] + 14, AR[1] + 13)), usbR: () => down(back(1, -14), ...into(AR[0] - 13, AR[1] + 13)),
      upL: () => [at(AL[0] - 27, mouth, AL[1]), at(AL[0] - 52, low, AL[1] - 4), at(-190, low, -166), at(-290, low, -230), at(-292, low, -330), ...port('Laptop_USBC_2', 0)], upR: () => [at(AR[0] + 27, mouth, AR[1]), at(AR[0] + 52, low, AR[1] - 4), at(214, low, -174), at(276, low, -240), at(270, low, -320), ...port('Laptop_USBC_rechts', 0)] },
  };
  WAYS.direct = { ...WAYS.adapters, upL: null, hdmiL: () => down(back(0, -14), at(-262, low, -120), at(-292, low, -230), at(-280, low, -320), ...port('Laptop_HDMI', 0)), usbL: () => down(back(0, 14), at(-246, low, -110), at(-272, low, -230), at(-300, low, -350), ...port('Laptop_USBC_1', 14)) };

  // ---- one cable: it grows out of the screen, its plug at the tip ----
  const plug = (l, w, h) => { const g = new THREE.BoxGeometry(w, h, l); g.translate(0, 0, -l / 2 - 2); return g; }, Z = at(0, 0, 1), tip = at(0, 0, 0), all = {};
  for (const [id, r, l, w, h] of [['hdmiL', 2.9, 30, 17, 9], ['hdmiR', 2.9, 30, 17, 9], ['usbL', 1.9, 22, 12, 7], ['usbR', 1.9, 22, 12, 7], ['upL', 2.2, 22, 11, 7], ['upR', 2.2, 22, 11, 7]]) {
    const mat = new THREE.MeshStandardMaterial({ color: 0x0b0b0c, roughness: .5 }), g = new THREE.Group(), line = new THREE.Mesh(new THREE.BufferGeometry(), mat), head = new THREE.Mesh(plug(l, w, h), mat), tail = id[0] === 'u' && id[1] === 'p' ? null : new THREE.Mesh(plug(l, w, h), mat);
    g.add(line, head); if (tail) g.add(tail); g.traverse(o => { o.castShadow = o.isMesh; }); g.visible = false; g.parent || P.laptop.g.parent.add(g); const k = new Val(0), hot = new Val(0); k.casts = true; all[id] = { g, line, head, tail, mat, k, hot, r, way: null, want: null };
  }
  const RING = 8, LONG = 90;
  function step() {
    for (const [id, c] of Object.entries(all)) {
      if (c.way !== c.want) { if (c.k.v > .002) { if (c.k.to) c.k.go(0, 240, 'inout'); } else { c.way = c.want; c.key = ''; } }
      if (c.way && c.way === c.want && c.on && !c.k.to) c.k.go(1, 1000, 'inout', c.wait || 0); if (!c.on && c.k.to) c.k.go(0, 260, 'inout');
      const k = c.k.v; c.g.visible = k > .004 && !!c.way; if (!c.g.visible) continue;
      const side = id.endsWith('R') ? 'right' : 'left', p = P[side].g.position, key = c.tail ? `${p.x.toFixed(1)} ${p.y.toFixed(1)} ${p.z.toFixed(1)}` : 'still';
      if (key !== c.key) { c.key = key; c.curve = new THREE.CatmullRomCurve3(c.way(), false, 'centripetal'); c.line.geometry.dispose(); c.line.geometry = new THREE.TubeGeometry(c.curve, LONG, c.r, RING); if (c.tail) { c.tail.position.copy(c.curve.getPointAt(0)); c.tail.quaternion.setFromUnitVectors(Z, c.curve.getTangentAt(0).negate()); } }
      const n = Math.max(1, Math.round(k * LONG)), u = Math.min(1, n / LONG); c.line.geometry.setDrawRange(0, n * RING * 6); c.head.position.copy(c.curve.getPointAt(u, tip)); c.head.quaternion.setFromUnitVectors(Z, c.curve.getTangentAt(u));
      const h = c.hot.v; c.mat.color.setRGB(.0033, .0033, .0036).lerp(wanted, h * .2); c.mat.emissive.copy(wanted).multiplyScalar(.8 * h); c.mat.envMapIntensity = 1 - .7 * h;
    }
  }
  // state: { hdmiL: 'in' | 'next' | undefined, ... } for the ways of this kind
  function set(kind, state) {
    const way = WAYS[kind]; for (const [id, c] of Object.entries(all)) { const s = way[id] && state[id]; if (s) c.want = way[id]; c.on = !!s; c.wait = id.endsWith('R') && s ? 90 : 0; c.hot.go(s === 'next' ? 1 : 0, 420, 'inout'); }
    const any = Object.values(state).some(Boolean); P.hub.show(any && kind === 'hub' ? 1 : 0); P.adapterL.show(any && kind === 'adapters' && (state.hdmiL || state.upL) ? 1 : 0); P.adapterR.show(any && kind !== 'hub' && (state.hdmiR || state.upR) ? 1 : 0); wake();
  }
  for (const n of ['hub', 'adapterL', 'adapterR']) P[n].show(0);
  return { set, step, ways: k => Object.keys(WAYS[k]).filter(i => WAYS[k][i]) };
}
