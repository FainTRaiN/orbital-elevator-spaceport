import * as THREE from 'three';
import { surfaceMaterial } from './surface.js';
import { nearest, floorAt } from './player.js';

const TALL = [1.70, 1.80, 1.76, 1.66, 1.78, 1.68, 1.64, 1.72, 1.82, 1.67, 1.77, 1.69].map((h) => h / 1.74), COOL = 12, WARM = 13, PORTER = 14, TRAVEL = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9], CREW = [10, 11];
const arc = (r, a0, a1, n = 24) => Array.from({ length: n + 1 }, (_, i) => { const a = a0 + (a1 - a0) * i / n; return [r * Math.sin(a), r * Math.cos(a)]; });
/** Out on the right of an open path and back on its left. */
const lane = (P, w) => { const o = P.map((p, i) => { const a = P[Math.max(i - 1, 0)], b = P[Math.min(i + 1, P.length - 1)], x = b[0] - a[0], y = b[1] - a[1], l = Math.hypot(x, y); return [y / l * w, -x / l * w]; }); return [...P.map((p, i) => [p[0] + o[i][0], p[1] + o[i][1]]), ...P.map((p, i) => [p[0] - o[i][0], p[1] - o[i][1]]).reverse()]; };

// Closed walks per room, in the room's own metres: [waypoints, who walks it, pace].
const WALKS = {
  terminal: () => [
    [[[-2, -43], [-3.8, -37], [-3.8, -26], [-6.5, -14], [-9.5, -2], [-8, 10], [-2, 15.5], [8, 15], [10.5, 4], [9.5, -8], [6, -18], [3.8, -26], [3.8, -37], [2, -43]], [1, 2, 3, 0, 5, 7], 1.25],
    [[[-44, 27], [-30, 30], [-14, 33], [0, 32], [14, 33], [30, 30], [44, 27], [40, 36], [24, 41.5], [8, 43.5], [-8, 43.5], [-24, 41], [-40, 36]], [4, 6, 9, 8, 2], 1.0],
    [[[33, -22], [38, -6], [37, 8], [31, 17.5], [25.5, 7.5], [17.5, 1], [17.5, -20], [24, -25]], [3, 5, COOL], 1.2],
    [[[-21, -26], [-23.5, -12], [-25.5, 2], [-27, 15], [-22, 24.5], [-13.5, 16.5], [-13, 4], [-12, -14], [-14, -24]], [9, 1, 7, PORTER], 1.15],
  ],
  garden: (s) => [[lane(s.areas[5].p, .8), [6, 8, 4], 1.0], [lane(s.areas[6].p, .8), [2, 9, 0], 1.05], [lane([[0, 2.5], [0, 12], [0, 22], [0, 32], [0, 37]], .72), [5, 7], .95], [lane(s.areas[7].p, .6), [3], .95], [[[4, -11], [9, -9], [9.6, -3], [5, 1.4], [.5, -1], [1, -7]], [COOL], .6]],
  gallery: () => [[lane(arc(83.5, -.95, .95), 1.3), [0, 4, 8, 6, COOL], 1.05], [lane(arc(88.5, -.5, 1.5), 1), [10, 2, 9], 1.1]],
  core: () => [[arc(23.2, 0, Math.PI * 2 * 39 / 40, 39), [4, 9, 8], .9], [arc(11, Math.PI * 2 * 39 / 40, 0, 39), [COOL, WARM], .5]],
  hangar: () => [[[[-40, -20], [-40, 16], [-37, 37], [-20, 40.5], [0, 41], [20, 40.5], [41, 36], [42, 10], [40, -20], [20, -34], [-10, -34], [-28, -32]], [...CREW, 10, 11, PORTER], 1.3], [[[-24, -12], [-18.5, 12], [-18.8, 27], [-12, 32], [-3, 32.6], [12, 32.5], [24, 10], [22, -14], [4, -24], [-14, -22]], [11, 10, PORTER], 1.2]],
  lounge: () => [
    [[[-10.6, -48], [-10.5, -20], [-11, 10], [-10.5, 40], [-8, 59], [8, 59], [10.5, 40], [11, 10], [10.5, -20], [10.6, -48], [5, -46], [-5, -46]], [1, 3, 4, 5, 0, 7, WARM, PORTER], 1.25],
    [[[-5, -25], [-5, -18], [-5, -4], [-5, 12], [-5, 26], [-4, 29], [0, 29.4], [4, 29], [5, 26], [5, 12], [5, -4], [5, -18], [5, -25], [3, -25.4], [-3, -25.4]], [2, 6, 8, 9], 1.1],
  ],
  ring: () => [[arc(31.1, 0, Math.PI * 2 * 39 / 40, 39), [6, 2, 8, 0], 1.1], [arc(32.5, Math.PI * 2 * 39 / 40, 0, 39), [4, 9, 7, COOL], 1.0]],
};

/** An evenly spaced closed track through the waypoints, eased away from furniture and kept on the floor. */
function track(P, set) {
  const c = new THREE.CatmullRomCurve3(P.map((p) => new THREE.Vector3(p[0], p[1], 0)), true, 'centripetal'), L = c.getLength(), n = Math.max(12, Math.round(L)); let Q = c.getSpacedPoints(n).slice(0, n).map((p) => [p.x, p.y]);
  for (let it = 0; it < 90; it++) {
    for (const q of Q) {
      for (const s of set.solids) {
        if (s.t === 'c') { const x = q[0] - s.x, y = q[1] - s.y, d = Math.hypot(x, y), m = s.r + .62; if (d < m && d > 1e-4) { q[0] += x / d * (m - d) * .6; q[1] += y / d * (m - d) * .6; } continue; }
        const C = Math.cos(s.a), S = Math.sin(s.a), x = q[0] - s.x, y = q[1] - s.y, u = x * C + y * S, v = -x * S + y * C, a = Math.abs(u) - s.hx - .55, b = Math.abs(v) - s.hy - .55; if (a >= 0 || b >= 0) continue; if (a > b) { const k = -a * .6 * Math.sign(u); q[0] += k * C; q[1] += k * S; } else { const k = -b * .6 * Math.sign(v); q[0] -= k * S; q[1] += k * C; }
      }
      let best = null; for (const a of set.areas) { const r = nearest(a, q[0], q[1]); if (!best || r[2] < best[2]) best = r; } if (best?.[2] > 0) { q[0] = best[0]; q[1] = best[1]; }
    }
    if (it < 84) Q = Q.map((q, i) => { const a = Q[(i + n - 1) % n], b = Q[(i + 1) % n]; return [q[0] * .7 + (a[0] + b[0]) * .15, q[1] * .7 + (a[1] + b[1]) * .15]; });
  }
  const at = [0]; for (let i = 0; i < n; i++) { const a = Q[i], b = Q[(i + 1) % n]; at.push(at[i] + Math.hypot(b[0] - a[0], b[1] - a[1])); } return { Q, at, n, L: at[n] };
}

/** The baked light people stand in, gathered from the clothes of the still figures on a 5 m grid. */
function lightMap(set, names) {
  const g = set.group.children.find((m) => m.isMesh && m.material === set.solid).geometry, P = g.attributes.position.array, A = g.attributes.aMat.array, E = g.attributes.aLight.array, id = names.indexOf('Cloth'), M = new Map(), all = [0, 0, 0, 0];
  for (let i = 0, n = g.attributes.position.count; i < n; i += 5) { if (A[i * 4] !== id) continue; const k = 2 ** (E[i * 4 + 3] / 8 - 12) / 255, key = `${Math.floor(P[i * 3] / 5)},${Math.floor(-P[i * 3 + 2] / 5)}`; let c = M.get(key); if (!c) M.set(key, (c = [0, 0, 0, 0])); for (let j = 0; j < 3; j++) { c[j] += E[i * 4 + j] * k; all[j] += E[i * 4 + j] * k; } c[3]++; all[3]++; }
  const mean = all.slice(0, 3).map((v) => v / Math.max(all[3], 1));
  return (x, y, out) => { const o = [mean[0] * .15, mean[1] * .15, mean[2] * .15, .15], cx = Math.floor(x / 5), cy = Math.floor(y / 5); for (let i = -2; i < 3; i++) for (let j = -2; j < 3; j++) { const c = M.get(`${cx + i},${cy + j}`); if (!c) continue; const w = 1 / (1 + ((cx + i + .5) * 5 - x) ** 2 / 9 + ((cy + j + .5) * 5 - y) ** 2 / 9) / c[3]; for (let q = 0; q < 3; q++) o[q] += c[q] * w; o[3] += w * c[3]; } return out.set(o[0] / o[3], o[1] / o[3], o[2] / o[3]); };
}

/** People and robots who cross each room on their own errands and give way to you. */
export class Crowd {
  constructor(world, player) {
    this.world = world; this.player = player; this.rooms = {}; const blob = new THREE.PlaneGeometry(1.1, 1.1).rotateX(-Math.PI / 2), shade = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, vertexShader: 'varying vec2 vUv; void main() { vUv = uv * 2. - 1.; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }', fragmentShader: 'varying vec2 vUv; void main() { gl_FragColor = vec4(vec3(0.), .42 * pow(max(0., 1. - length(vUv)), 1.6)); }' });
    for (const [k, make] of Object.entries(WALKS)) {
      const s = world.sets[k]; if (!s) continue; const { uSetInv, uSetRot, uProbe, uBox, uEnv } = s.solid.userData.u, list = [];
      for (const [P, who, pace] of make(s)) {
        const T = track(P, s); who.forEach((id, i) => {
          const m = surfaceMaterial({ boxed: true, turns: s.parent === 'rotor', walk: { uSetInv, uSetRot, uProbe, uBox, uEnv } }), mesh = new THREE.Mesh(world.people[id], m), b = new THREE.Mesh(blob, shade); b.renderOrder = 1; mesh.frustumCulled = true; s.group.add(mesh, b);
          m.userData.u.uTall.value = TALL[id] ?? 1; list.push({ mesh, b, u: m.userData.u, T, id, legs: id < COOL, s: T.L * ((i + .37 * Math.random()) / who.length), v: pace * (id < COOL ? .94 + .12 * ((id * .37) % 1) : .8), sp: pace, ph: Math.random() * 6, amp: 1, yaw: null, x: 0, y: 0, wait: 0, lit: Math.random() });
        });
      }
      for (const w of list) { const [x, y] = this.at(w, w.s); w.mesh.position.set(x, floorAt(s.areas, x, y), -y); w.b.position.copy(w.mesh.position); }
      this.rooms[k] = { s, list, light: lightMap(s, world.js.names) };
    }
  }

  at(w, s) { const { Q, at, n, L } = w.T, q = ((s % L) + L) % L; let a = 0, b = n; while (b - a > 1) { const m = (a + b) >> 1; if (at[m] <= q) a = m; else b = m; } const p = Q[a], r = Q[(a + 1) % n], t = (q - at[a]) / (at[a + 1] - at[a] || 1); return [p[0] + (r[0] - p[0]) * t, p[1] + (r[1] - p[1]) * t]; }

  update(dt, k) {
    const R = this.rooms[k], P = this.player; P.crowd = []; if (!R || !R.s.group.visible) return; const here = P.set === R.s;
    for (const w of R.list) {
      const [x, y] = this.at(w, w.s), [fx, fy] = this.at(w, w.s + .7), a = Math.atan2(fy - y, fx - x); w.x = x; w.y = y; w.yaw = w.yaw === null ? a : w.yaw + Math.atan2(Math.sin(a - w.yaw), Math.cos(a - w.yaw)) * (1 - Math.exp(-dt * 5)); const c = Math.cos(w.yaw), q = Math.sin(w.yaw); let go = w.v;
      const ahead = (ox, oy, far, side) => { const dx = ox - x, dy = oy - y, f = dx * c + dy * q; return f > .05 && f < far && Math.abs(-dx * q + dy * c) < side; };
      if (here && ahead(P.x, P.y, 1.7, .62)) go = 0; for (const o of R.list) if (o !== w && o.x && ahead(o.x, o.y, 1.25, .5) && (o.T === w.T || o.mesh.id < w.mesh.id)) go = Math.min(go, o.sp * .8);
      const belt = R.s.belts.find((b) => x > b.x0 && x < b.x1 && y > b.y0 && y < b.y1); if (belt && go > 0) go = Math.abs(belt.v); w.sp += (go - w.sp) * (1 - Math.exp(-dt * 5)); w.s += w.sp * dt; w.amp += ((belt ? 0 : Math.min(1, w.sp / 1.05)) - w.amp) * (1 - Math.exp(-dt * 6)); if (!belt) w.ph += w.sp * dt * 6.283 / (1.36 * w.u.uTall.value);
      const z = floorAt(R.s.areas, x, y); w.mesh.position.set(x, z + (w.legs || w.id === PORTER ? 0 : .012 * Math.sin(w.ph)), -y); w.mesh.rotation.y = w.yaw; w.b.position.set(x, z + .014, -y); w.b.scale.setScalar(w.id === PORTER ? 1.5 : 1); w.u.uPh.value = w.ph; w.u.uAmp.value = w.legs ? w.amp : 0;
      if ((w.lit -= dt) < 0) { w.lit = .4; w.want = R.light(x, y, w.want ?? new THREE.Vector3()); if (!w.set) { w.u.uAmb.value.copy(w.want); w.set = true; } } if (w.want) w.u.uAmb.value.lerp(w.want, 1 - Math.exp(-dt * 3));
      if (here && Math.abs(x - P.x) < 2 && Math.abs(y - P.y) < 2) P.crowd.push({ t: 'c', x, y, r: w.id === PORTER ? .5 : .24 });
    }
  }
}
