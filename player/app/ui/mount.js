// The mount: only its outer shape, drawn here and not made from the files it is printed with. A frame around the screen, leaning back, on two short arms that hold on to the rear edge.
// scene.js also works without this file and then shows two plain feet.
export default function mount(THREE, mergeGeometries) {
  const box = (w, h, r) => { const p = new THREE.Shape(), x = w / 2, y = h / 2; p.moveTo(r - x, -y); p.lineTo(x - r, -y); p.absarc(x - r, r - y, r, -Math.PI / 2, 0); p.lineTo(x, y - r); p.absarc(x - r, y - r, r, 0, Math.PI / 2); p.lineTo(r - x, y); p.absarc(r - x, y - r, r, Math.PI / 2, Math.PI); p.lineTo(-x, r - y); p.absarc(r - x, r - y, r, Math.PI, Math.PI * 1.5); return p; };
  const solid = (p, d, b, z, at = [0, 0, 0]) => { const g = new THREE.ExtrudeGeometry(p, { depth: d, bevelEnabled: b > 0, bevelThickness: b, bevelSize: b, bevelOffset: -b, bevelSegments: 2, curveSegments: 8 }); g.translate(at[0], at[1], z + at[2]); return g; };
  const rim = box(188, 128, 11); rim.holes.push(box(161, 101, 3)); const lean = -Math.atan2(25.2456, 34.7474), g = [solid(rim, 15, 4, -13.5), solid(box(180, 120, 8), 5, 0, -16)];
  for (const x of [-46, 46]) { const k = new THREE.CylinderGeometry(9, 9, 20, 28); k.rotateZ(Math.PI / 2); k.translate(x, -55, -25); g.push(k); }
  for (const o of g) o.rotateX(lean);
  const hinge = new THREE.Vector3(0, -55, -25).applyAxisAngle(new THREE.Vector3(1, 0, 0), lean);
  return { hinge, make(top, rear) { const all = g.map(o => o.clone());      // top and rear: the edge of the controller, seen from the middle of the screen
    for (const x of [-46, 46]) { const h = hinge.y - top, a = new THREE.BoxGeometry(13, h + 6, 10); a.translate(x, top + h / 2, hinge.z); const l = Math.abs(rear - hinge.z) + 14, b = new THREE.BoxGeometry(15, 5, l); b.translate(x, top + 2.5, (rear + hinge.z) / 2); const c = new THREE.BoxGeometry(15, 34, 5); c.translate(x, top - 12, rear - 4); all.push(a, b, c); }
    const one = mergeGeometries(all.map(o => { const f = o.index ? o.toNonIndexed() : o; f.deleteAttribute('uv'); return f; })); one.setIndex([...Array(one.attributes.position.count).keys()]); return one; } };
}
