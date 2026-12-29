import * as THREE from 'three';
import { U, TURNING, PROBE_SIZE, setTable, surfaceMaterial, glassMaterial, glowMaterial, depthMaterial } from './surface.js';

/** world.bin arrives as gzipped slices of `step` bytes each, cut by tools/pack.mjs. */
async function binary({ size, step, parts }, onProgress) {
  const out = new Uint8Array(size); let n = 0;
  await Promise.all(parts.map(async (name, i) => {
    const r = await fetch(`data/${name}`); if (!r.ok) throw new Error(`${name}: ${r.status}`);
    const rd = r.body.pipeThrough(new DecompressionStream('gzip')).getReader(); let at = i * step;
    for (;;) { const { done, value } = await rd.read(); if (done) break; out.set(value, at); at += value.length; n += value.length; onProgress?.(n / size); }
  }));
  return out.buffer;
}

/** The same surface in blocks of `size` metres seen in plan: what lies behind you is skipped, and near leaves are drawn before the ones they hide. */
function blocks(whole, size) {
  const P = whole.attributes.position.array, I = whole.index.array, n = I.length / 3, cell = (i) => (Math.floor(P[3 * I[3 * i]] / size) + 512) * 1024 + Math.floor(P[3 * I[3 * i] + 2] / size) + 512, count = new Map(); for (let i = 0; i < n; i++) { const k = cell(i); count.set(k, (count.get(k) ?? 0) + 3); }
  const at = new Map(), all = new Uint32Array(I.length), out = []; let s = 0; for (const [k, c] of count) { at.set(k, s); s += c; }
  for (let i = 0; i < n; i++) { const k = cell(i), o = at.get(k); all[o] = I[3 * i]; all[o + 1] = I[3 * i + 1]; all[o + 2] = I[3 * i + 2]; at.set(k, o + 3); }
  for (const [k, c] of count) {
    const own = all.subarray(at.get(k) - c, at.get(k)), b = new THREE.BufferGeometry(), box = new THREE.Box3(), v = new THREE.Vector3(); for (const a in whole.attributes) b.setAttribute(a, whole.attributes[a]); for (const i of own) box.expandByPoint(v.fromArray(P, 3 * i));
    b.setIndex(new THREE.BufferAttribute(own, 1)); b.boundingBox = box; b.boundingSphere = box.getBoundingSphere(new THREE.Sphere()); out.push(b);
  }
  return out;
}

const CAST = 1, WHEEL = 2;          // layers of what throws a sun shadow: things that stand still, things that ride on the ring

export async function loadWorld(onProgress, { msaa = 4 } = {}) {
  const js = await fetch('data/world.json').then((r) => r.json()), bin = await binary(js.bin, onProgress);
  setTable(js.mats); U.uCut.value = msaa ? .06 : .5;
  const cache = {};
  const geometry = (name) => {
    if (cache[name]) return cache[name];
    const g = js.geos[name], n = g.n, at = {
      position: new THREE.BufferAttribute(new Float32Array(bin, g.p, n * 3), 3), normal: new THREE.BufferAttribute(new Int16Array(bin, g.nm, n * 4), 4, true), uv: new THREE.BufferAttribute(new Float32Array(bin, g.uv, n * 2), 2),
      aMat: new THREE.BufferAttribute(new Uint8Array(bin, g.a, n * 4), 4), aLight: new THREE.BufferAttribute(new Uint8Array(bin, g.l, n * 4), 4, true),
    }, box = new THREE.Box3(new THREE.Vector3(...g.lo), new THREE.Vector3(...g.hi)), out = {};
    for (const [k, [o, c]] of Object.entries(g.parts)) {
      const b = new THREE.BufferGeometry(); for (const a in at) b.setAttribute(a, at[a]);
      b.setIndex(new THREE.BufferAttribute(new Uint32Array(bin, o, c), 1)); b.boundingBox = box; b.boundingSphere = box.getBoundingSphere(new THREE.Sphere()); out[k] = b;
    }
    return (cache[name] = out);
  };

  // ---- the station outside -------------------------------------------------
  const outside = new THREE.Scene(), station = new THREE.Group(), node = {}; outside.add(station);
  const hull = surfaceMaterial({ scale: 0.1 }), wheel = surfaceMaterial({ scale: 0.1, turns: true }), shore = surfaceMaterial({ boxed: true, scale: 0.1, cover: msaa > 0, turns: true }), free = surfaceMaterial({ scale: 0.1, gain: 0.22 }), glass = glassMaterial(), glow = glowMaterial(), plume = glowMaterial(true);
  const skin = { g: glass, a: glow, p: plume };
  const mount = (obj, geo, solid, cast = CAST) => {
    for (const [k, b] of Object.entries(geometry(geo))) {
      const m = new THREE.Mesh(b, k === 'o' ? solid : skin[k]); m.matrixAutoUpdate = false; if (k === 'o' && cast) m.layers.enable(cast); if (k !== 'o') m.renderOrder = k === 'g' ? 5 : 6; obj.add(m);
    }
  };
  for (const d of js.nodes) {
    const o = new THREE.Group(); o.name = d.name; o.matrix.fromArray(d.M); o.matrix.decompose(o.position, o.quaternion, o.scale); o.matrixAutoUpdate = false; node[d.name] = o; if (d.inside) continue;
    const moving = /^(FLIGHT|HALO|FLAGSHIP|RAIL_Courier$)/.test(d.name), rides = d.parent === 'RING_ROTOR'; mount(o, d.geo, moving ? free : d.show === 'ring' ? shore : rides ? wheel : hull, rides ? d.name !== 'RING_Cables' && WHEEL : !moving && !/^(CROWN_Gimbal|CLIMBER)/.test(d.name) && CAST);          // the sun's disc swallows the shadow of a cable
  }
  const rotor = new THREE.Group(); rotor.name = 'RING_ROTOR'; rotor.matrix.fromArray(js.rotor); rotor.matrix.decompose(rotor.position, rotor.quaternion, rotor.scale); station.add(rotor); node.RING_ROTOR = rotor;
  for (const d of js.nodes) if (!d.inside) (d.parent ? node[d.parent] : station).add(node[d.name]);

  // ---- the rooms inside ------------------------------------------------------
  const inside = new THREE.Scene(), spin = new THREE.Group(); inside.add(spin); const sets = {}, lend = (m, from) => { for (const k of ['uSetInv', 'uSetRot', 'uProbe', 'uBox', 'uEnv']) m.userData.u[k] = from.userData.u[k]; return m; };          // lend: reflect the same room
  for (const d of js.sets) {
    const g = new THREE.Group(); g.name = d.key; g.matrix.fromArray(d.M); g.matrixAutoUpdate = false; (d.parent === 'rotor' ? spin : inside).add(g); g.visible = false;
    const rides = d.parent === 'rotor', solid = surfaceMaterial({ boxed: true, cover: msaa > 0, turns: rides }), leaf = lend(surfaceMaterial({ boxed: true, cover: msaa > 0, turns: rides, side: THREE.DoubleSide }), solid), pane = glassMaterial({ boxed: true, turns: rides });
    for (const [k, whole] of Object.entries(geometry('set_' + d.key))) for (const b of 'otn'.includes(k) ? blocks(whole, 32) : [whole]) { const m = new THREE.Mesh(b, { o: solid, t: leaf, n: leaf, g: pane, a: glow, p: plume }[k]); m.matrixAutoUpdate = false; if (k === 'o' || k === 't') m.layers.enable(rides ? WHEEL : CAST); else if (k !== 'n') m.renderOrder = k === 'g' ? 5 : 6; g.add(m); }
    sets[d.key] = { ...d, group: g, solid, leaf, pane, lit: false };
  }
  lend(shore, sets.ring.solid);          // the city around the deck mirrors what the deck does
  for (const d of js.nodes) if (d.inside) {                  // a ship standing in a room is lit and reflected by that room
    mount(node[d.name], d.geo, lend(surfaceMaterial({ boxed: true, scale: 0.1, cover: msaa > 0 }), sets[d.show].solid)); inside.add(node[d.name]);
  }
  const podGroup = new THREE.Group(); podGroup.matrixAutoUpdate = false; podGroup.visible = false; const podMat = surfaceMaterial({ gain: 1 });
  for (const [k, b] of Object.entries(geometry('pod'))) { const m = new THREE.Mesh(b, { o: podMat, g: glass, a: glow }[k]); m.matrixAutoUpdate = false; m.frustumCulled = false; if (k !== 'o') m.renderOrder = 7; podGroup.add(m); }
  inside.add(podGroup);
  const swap = js.nodes.filter((d) => d.show || d.hide).map((d) => ({ o: node[d.name], k: d.show ?? d.hide, on: !!d.show }));
  /** The model outside is whole, except where the room you are in opens it up. */
  const state = { bound: null }, open = () => { for (const s of swap) s.o.visible = ((sets[s.k]?.group.visible ?? false) || (s.k === 'core' && state.bound === 'core')) === s.on; };          // the core is opened before the pod leaves its tunnel
  const people = []; for (let i = 0; js.geos[`walk_${i}`]; i++) people.push(geometry(`walk_${i}`).o);
  open(); return { people, state, js, outside, station, inside, spin, rotor, node, sets, pod: podGroup, podMat, open, order: js.sets.map((s) => s.key) };
}

// ---- sunlight shadow maps ------------------------------------------------------
function shadowTarget(n) {
  const t = new THREE.WebGLRenderTarget(n, n, { depthBuffer: true }); const d = new THREE.DepthTexture(n, n, THREE.UnsignedIntType); d.compareFunction = THREE.LessEqualCompare; d.minFilter = d.magFilter = THREE.LinearFilter; t.depthTexture = d; return t;
}
const BIAS = new THREE.Matrix4().set(.5, 0, 0, .5, 0, .5, 0, .5, 0, 0, .5, .5, 0, 0, 0, 1);

export class SunShadows {
  constructor(renderer, world, size) {
    this.r = renderer; this.w = world; this.far = shadowTarget(size); this.wheel = shadowTarget(size); this.near = shadowTarget(size); this.cam = new THREE.OrthographicCamera(); U.uFarMap.value = this.far.depthTexture; U.uRingMap.value = this.wheel.depthTexture; U.uNearMap.value = this.near.depthTexture; this.size = size; this.depth = depthMaterial(); this.set = null; this.held = { ring: new THREE.Matrix4(), near: new THREE.Matrix4() }; this.age = { ring: 0, near: 0 };
  }

  draw(target, c, radius, scenes, mat, texel, depth, layers = [CAST], tall = radius) {
    const { cam, r } = this, s = U.uSunDir.value; cam.layers.disableAll(); for (const l of layers) cam.layers.enable(l); cam.position.copy(c).addScaledVector(s, depth); cam.up.set(0, 1, 0); cam.lookAt(c); Object.assign(cam, { left: -radius, right: radius, top: tall, bottom: -tall, near: 1, far: depth * 2 }); cam.updateProjectionMatrix(); cam.updateMatrixWorld();
    const old = r.getRenderTarget(), auto = r.autoClear; r.setRenderTarget(target); r.autoClear = false; r.clear(true, true, false);
    for (const sc of scenes) { const o = sc.overrideMaterial; sc.overrideMaterial = this.depth; r.render(sc, cam); sc.overrideMaterial = o; }
    r.setRenderTarget(old); r.autoClear = auto; mat.value.multiplyMatrices(BIAS, cam.projectionMatrix).multiply(cam.matrixWorldInverse); texel.value = 2 * radius / this.size;
  }

  station() { this.draw(this.far, new THREE.Vector3(0, 60, 0), 1500, [this.w.outside], U.uFarMat, U.uFarTexel, 2600); this.ring(); }

  /** The turning ring, seen flat from the sun: 1.4 km wide, 240 m thick. */
  ring() { const s = U.uSunDir.value.y; this.draw(this.wheel, this.w.rotor.position, 1405, [this.w.outside], U.uRingMat, U.uRingTexel, 2600, [WHEEL], 1405 * s + 125 * Math.sqrt(1 - s * s)); this.held.ring.multiplyMatrices(U.uRingMat.value, this.w.rotor.matrixWorld); this.age.ring = 0; this.carry(); }

  /** Turn the lookups on the ring by as much as it has turned since its maps were drawn. */
  carry() { const back = new THREE.Matrix4().copy(this.w.rotor.matrixWorld).invert(); TURNING.uRingMat.value.multiplyMatrices(this.held.ring, back); if (this.set?.parent === 'rotor') TURNING.uNearMat.value.multiplyMatrices(this.held.near, back); else TURNING.uNearMat.value.copy(U.uNearMat.value); }

  room(set) {
    U.uNearOn.value = 0; this.set = set; this.age.near = 0; if (!set?.sun) return;
    const rides = set.parent === 'rotor', c = new THREE.Vector3(set.probe[0] * .3, 4, -set.probe[1] * .3).applyMatrix4(set.group.matrixWorld), rad = { terminal: 78, garden: 74, gallery: 128, core: 62, lounge: 78, ring: 170 }[set.key] ?? 80, off = (set.unshade ?? []).map((n) => this.w.node[n]).filter(Boolean); for (const o of off) o.visible = false; this.draw(this.near, c, rad, [this.w.outside, this.w.inside], U.uNearMat, U.uNearTexel, rides ? 2800 : 900, rides ? [CAST, WHEEL] : [CAST]); for (const o of off) o.visible = true; this.held.near.multiplyMatrices(U.uNearMat.value, this.w.rotor.matrixWorld); this.carry(); U.uNearOn.value = 1;
  }

  /** Turning things would slide out from under a still map, so theirs are carried along between redraws: the deck's 30 times a second, the whole ring's four. */
  update(dt, riding) {
    const s = this.set, a = this.age; a.ring += dt; a.near += dt; this.carry(); if (a.ring > .25) this.ring(); else if (s?.parent === 'rotor' ? a.near > .025 : s?.dynamic && !riding && a.near > .05) this.room(s);
  }
}

// ---- reflections captured in place, once per room ---------------------------------
export class Probes {
  constructor(renderer) {
    this.r = renderer; this.pm = new THREE.PMREMGenerator(renderer); this.rt = new THREE.WebGLCubeRenderTarget(PROBE_SIZE, { type: THREE.HalfFloatType, generateMipmaps: false, depthBuffer: false }); this.a = new THREE.CubeCamera(2, 2e5, this.rt); this.b = new THREE.CubeCamera(.1, 900, this.rt);
    // cube faces cannot be multisampled, so each one is drawn flat first and copied over
    this.face = new THREE.WebGLRenderTarget(PROBE_SIZE, PROBE_SIZE, { type: THREE.HalfFloatType, samples: 4 });
    this.copy = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({ depthTest: false, depthWrite: false, uniforms: { t: { value: this.face.texture } }, vertexShader: 'varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4(position.xy, 0., 1.); }', fragmentShader: 'uniform sampler2D t; varying vec2 vUv; void main() { gl_FragColor = texture2D(t, vUv); }' })); this.copy.frustumCulled = false;
  }

  capture(world, set) {
    const { r, rt } = this, inv = new THREE.Matrix4().copy(set.group.matrixWorld).invert(), M = set.group.matrixWorld, p = new THREE.Vector3(set.probe[0], set.probe[2], -set.probe[1]);
    for (const c of [this.a, this.b]) { if (c.coordinateSystem !== r.coordinateSystem) { c.coordinateSystem = r.coordinateSystem; c.updateCoordinateSystem(); } c.matrixAutoUpdate = false; c.matrix.copy(M).multiply(new THREE.Matrix4().setPosition(p)); c.matrixWorld.copy(c.matrix); for (const k of c.children) { k.updateMatrix(); k.matrixWorld.multiplyMatrices(c.matrixWorld, k.matrix); k.matrixWorldInverse.copy(k.matrixWorld).invert(); k.matrixWorldAutoUpdate = false; } }
    // on a polished floor the crown nearest the probe would stand for the whole wall behind it
    const auto = r.autoClear, crowns = set.key === 'garden' || set.key === 'ring' ? [] : set.group.children.filter((m) => m.material === set.leaf); r.autoClear = false; for (const m of crowns) m.visible = false;
    for (let i = 0; i < 6; i++) { r.setRenderTarget(this.face); r.clear(true, true, false); r.render(world.outside, this.a.children[i]); r.clearDepth(); r.render(world.inside, this.b.children[i]); r.setRenderTarget(rt, i); r.render(this.copy, this.b.children[i]); }
    for (const m of crowns) m.visible = true; r.setRenderTarget(null); r.autoClear = auto; const env = this.pm.fromCubemap(rt.texture), rot = new THREE.Matrix3().setFromMatrix4(inv);
    set.env?.dispose(); set.env = env; const b = new THREE.Vector3(set.pbox[0], set.pbox[2], set.pbox[1]);
    for (const m of [set.solid, set.pane]) { const u = m.userData.u; u.uSetInv.value.copy(inv); u.uSetRot.value.copy(rot); u.uProbe.value.copy(p); u.uBox.value.copy(b); u.uEnv.value = env.texture; }
    set.lit = true;
  }

  /** The ring turns, so its room frame has to be refreshed every frame. */
  static follow(set) { const inv = new THREE.Matrix4().copy(set.group.matrixWorld).invert(), rot = new THREE.Matrix3().setFromMatrix4(inv); for (const m of [set.solid, set.pane]) { m.userData.u.uSetInv.value.copy(inv); m.userData.u.uSetRot.value.copy(rot); } }
}

// ---- things that move ----------------------------------------------------------------
export class Traffic {
  constructor(world) {
    const { node, js } = world; this.w = world; this.q = new THREE.Quaternion(); this.m = new THREE.Matrix4(); this.t = 0; this.gim = [1, 2, 3].map((i) => node[`CROWN_Gimbal_${i}`]).filter(Boolean).map((o) => ({ o, q: o.quaternion.clone() }));
    this.lanes = Object.fromEntries(Object.entries(js.lanes).map(([k, l]) => { const n = l.p.length, s = l.len / (n - 1); return [k, { ...l, s, v: l.p.map((p) => new THREE.Vector3(...p)) }]; }));
    this.flights = Object.values(node).filter((o) => /^FLIGHT_[a-z]+_\d+$/.test(o.name)).map((o, i) => {
      const L = this.lanes[o.name.split('_')[1]]; let b = 0, d = 1e18; L.v.forEach((p, k) => { const e = p.distanceToSquared(o.position); if (e < d) { d = e; b = k; } }); const f = this.dir(L, b), q0 = this.look(f).invert().multiply(o.quaternion);
      return { o, L, x0: b * L.s, off: o.position.clone().sub(L.v[b]), q0, v: { arrive: 46, depart: 58, loop: 34, south: 40, under: 44 }[o.name.split('_')[1]] * (.85 + .3 * ((i * .618) % 1)), s: o.scale.clone() };
    });
    this.climb = Object.values(node).filter((o) => /^CLIMBER_\d$/.test(o.name)).map((o, i) => ({ o, y: o.position.y, v: [0, 26, -34, 40][i], a: [0, -1500, -5200, -9000][i], b: [0, -900, -1100, -1500][i] })); this.fl = node.FLAGSHIP_Explorer; this.flp = this.fl?.position.clone(); this.courier = node.RAIL_Courier; this.cx = this.courier?.position.clone();
  }

  dir(L, i) { return L.v[Math.min(i + 2, L.v.length - 1)].clone().sub(L.v[Math.max(i - 2, 0)]).normalize(); }

  look(d) { const y = new THREE.Vector3(0, 1, 0), z = new THREE.Vector3().crossVectors(d, y).normalize(); return new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(d, new THREE.Vector3().crossVectors(z, d), z)); }

  put(o) { o.matrix.compose(o.position, o.quaternion, o.scale); o.matrixWorldNeedsUpdate = true; }

  update(dt) {
    this.t += dt; const { node, rotor, spin } = this.w, t = this.t, Y = new THREE.Vector3(0, 1, 0), X = new THREE.Vector3(1, 0, 0); rotor.rotation.y += dt * .0869; rotor.updateMatrix(); spin.quaternion.copy(rotor.quaternion); spin.updateMatrix();
    this.gim.forEach(({ o, q }, i) => { o.quaternion.copy(q).multiply(this.q.setFromAxisAngle(X, t * [.157, -.244, .366][i])); this.put(o); });
    for (const [n, w] of [['CROWN_Core', .10], ['CROWN_Shell', -.07], ['CROWN_Filaments', -.07], ['FX_DroneHalo', .021]]) { const o = node[n]; if (o) { o.quaternion.setFromAxisAngle(Y, t * w); this.put(o); } }
    if (node.FLAGSHIP_SpinRing) { node.FLAGSHIP_SpinRing.quaternion.setFromAxisAngle(X, t * .23); this.put(node.FLAGSHIP_SpinRing); }
    for (const f of this.flights) {
      const { L, o } = f, x = ((f.x0 + f.v * t) % L.len + L.len) % L.len, i = Math.min(Math.floor(x / L.s), L.v.length - 2), k = x / L.s - i, e = Math.min(1, x / 260, (L.len - x) / 260); o.position.lerpVectors(L.v[i], L.v[i + 1], k).add(f.off); o.quaternion.copy(this.look(this.dir(L, i).lerp(this.dir(L, i + 1), k).normalize())).multiply(f.q0); o.scale.copy(f.s).multiplyScalar(Math.max(e, .001)); this.put(o);
    }
    for (const c of this.climb) if (c.v) { const L = c.b - c.a; c.o.position.y = c.a + ((c.y - c.a + c.v * t) % L + L) % L; this.put(c.o); }
    if (this.fl) { const s = (t * 3.2) % 1500; this.fl.position.copy(this.flp).addScaledVector(X.clone().applyQuaternion(this.fl.quaternion), s); this.put(this.fl); }
    if (this.courier) { const c = t % 46, a = Math.max(0, c - 20); this.courier.position.copy(this.cx); this.courier.position.x += c < 20 ? -860 + 0 * c : -860 + 21 * a * a; this.courier.scale.setScalar(c < 1 || this.courier.position.x > 9000 ? .001 : 1); this.put(this.courier); }
  }
}
