import * as THREE from 'three';

const EYE = 1.66, R = 0.34, WALK = 2.3, RUN = 7.2;
const KEYS = { KeyW: 'f', ArrowUp: 'f', KeyS: 'b', ArrowDown: 'b', KeyA: 'l', ArrowLeft: 'l', KeyD: 'r', ArrowRight: 'r', ShiftLeft: 'run', ShiftRight: 'run' };
const clamp = (v, a, b) => Math.min(b, Math.max(a, v)), TAU = Math.PI * 2;

// Rooms are authored with x right, y ahead, so every helper below works in that plane.
export function nearest(a, x, y) {
  if (a.t === 'disc') { const dx = x - a.x, dy = y - a.y, l = Math.hypot(dx, dy); return l <= a.r ? [x, y, 0, a.z] : [a.x + dx / l * a.r, a.y + dy / l * a.r, l - a.r, a.z]; }
  if (a.t === 'rect') { const p = clamp(x, a.x0, a.x1), q = clamp(y, a.y0, a.y1); return [p, q, Math.hypot(x - p, y - q), a.z]; }
  if (a.t === 'ring') {
    const dx = x - a.x, dy = y - a.y; let l = Math.hypot(dx, dy), t = Math.atan2(-dx, dy); const full = a.a1 - a.a0 > TAU - 1e-3; l = clamp(l, a.r0, a.r1);
    if (!full) { const m = (a.a0 + a.a1) / 2; t = m + ((t - m + Math.PI) % TAU + TAU) % TAU - Math.PI; t = clamp(t, a.a0, a.a1); }
    const p = a.x - l * Math.sin(t), q = a.y + l * Math.cos(t), d = Math.hypot(x - p, y - q); return [p, q, d < 1e-6 ? 0 : d, a.z];
  }
  let best = [0, 0, 1e9, 0], run = 0, tot = 0; const P = a.p; for (let i = 1; i < P.length; i++) tot += Math.hypot(P[i][0] - P[i - 1][0], P[i][1] - P[i - 1][1]);
  for (let i = 1; i < P.length; i++) {
    const [ax, ay] = P[i - 1], vx = P[i][0] - ax, vy = P[i][1] - ay, L = Math.hypot(vx, vy), t = clamp(((x - ax) * vx + (y - ay) * vy) / (L * L), 0, 1), px = ax + vx * t, py = ay + vy * t, d = Math.hypot(x - px, y - py), over = Math.max(0, d - a.w);
    if (over < best[2] || (over === 0 && best[2] === 0 && d < best[4])) { const k = over > 0 ? a.w / d : 1; best = [px + (x - px) * k, py + (y - py) * k, over, a.z + (a.arch ? a.arch * Math.sin(Math.PI * (run + t * L) / tot) : 0), d]; }
    run += L;
  }
  return best;
}

/** Height of the floor under (x, y). */
export function floorAt(areas, x, y) { let z = -1e9; for (const a of areas) { const n = nearest(a, x, y); if (n[2] < .02) z = Math.max(z, n[3]); } return z < -1e8 ? 0 : z; }

export class Player {
  constructor(camera, canvas, emit) {
    Object.assign(this, { camera, canvas, emit, frame: null, set: null, x: 0, y: 0, vx: 0, vy: 0, yaw: 0, pitch: 0, ly: 0, lp: 0, eye: null, stride: 0, bob: 0, active: false, keys: new Set(), extra: [], blocks: [], crowd: [], reduced: matchMedia('(prefers-reduced-motion: reduce)') });
    addEventListener('keydown', (e) => { if (KEYS[e.code] && !e.ctrlKey && !e.altKey && !e.metaKey) { if (this.active && e.code.startsWith('Arrow')) e.preventDefault(); this.keys.add(e.code); } });
    addEventListener('keyup', (e) => this.keys.delete(e.code)); addEventListener('blur', () => this.keys.clear());
    document.addEventListener('mousemove', (e) => { if (this.active && document.pointerLockElement === canvas) this.turn(e.movementX, e.movementY, 0.0021); });
    let drag = null, stick = null; this.sx = this.sy = 0;
    canvas.addEventListener('pointerdown', (e) => { if (!this.active || document.pointerLockElement === canvas) return; const touch = e.pointerType === 'touch'; if (touch && e.clientX < innerWidth * .45) stick = { id: e.pointerId, x: e.clientX, y: e.clientY }; else drag = { id: e.pointerId, x: e.clientX, y: e.clientY, g: touch ? .0046 : .0034, m: 0, mouse: !touch }; canvas.setPointerCapture(e.pointerId); });
    canvas.addEventListener('pointermove', (e) => { if (drag?.id === e.pointerId && document.pointerLockElement !== canvas) { const dx = e.clientX - drag.x, dy = e.clientY - drag.y; drag.x = e.clientX; drag.y = e.clientY; drag.m += Math.abs(dx) + Math.abs(dy); this.turn(dx, dy, drag.g); } else if (stick?.id === e.pointerId) { this.sx = (e.clientX - stick.x) / 60; this.sy = (e.clientY - stick.y) / 60; } });
    const end = (e) => { if (stick?.id === e.pointerId) { stick = null; this.sx = this.sy = 0; } if (drag?.id === e.pointerId) { if (drag.mouse && drag.m < 5 && e.type === 'pointerup') this.lock(); drag = null; } }; canvas.addEventListener('pointerup', end); canvas.addEventListener('pointercancel', end);
  }

  lock() { try { this.canvas.requestPointerLock?.()?.catch?.(() => {}); } catch { /* drag-to-look still works */ } }

  turn(dx, dy, g) { this.ly -= dx * g; this.lp = clamp(this.lp - dy * g, -1.5, 1.5); }

  /** Stand in `set` at (x, y) looking along the authored heading (radians from +x). */
  place(set, frame, x, y, heading, pitch = 0) { Object.assign(this, { set, frame, x, y, vx: 0, vy: 0, eye: null }); if (heading !== undefined) { this.yaw = this.ly = heading - Math.PI / 2; this.pitch = this.lp = pitch; } }

  /** Swap reference frames without moving the eye or the view (yaw offset between frames about the shared up axis). */
  reframe(set, frame, x, y, turn) { Object.assign(this, { set, frame, x, y }); this.yaw += turn; this.ly += turn; const c = Math.cos(turn), s = Math.sin(turn); [this.vx, this.vy] = [this.vx * c - this.vy * s, this.vx * s + this.vy * c]; }

  areas() { return this.extra.length ? [...(this.set?.areas ?? []), ...this.extra] : (this.set?.areas ?? []); }

  settle() {
    for (let i = 0; i < 3; i++) {
      for (const list of [this.set?.solids ?? [], this.blocks, this.crowd]) for (const s of list) {
        if (s.t === 'c') { const dx = this.x - s.x, dy = this.y - s.y, d = Math.hypot(dx, dy), m = s.r + R; if (d < m && d > 1e-6) { this.x = s.x + dx / d * m; this.y = s.y + dy / d * m; } continue; }
        const c = Math.cos(s.a), q = Math.sin(s.a), dx = this.x - s.x, dy = this.y - s.y; if (Math.abs(dx) + Math.abs(dy) > s.hx + s.hy + 2) continue; let u = dx * c + dy * q, v = -dx * q + dy * c; const nu = clamp(u, -s.hx, s.hx), nv = clamp(v, -s.hy, s.hy), d = Math.hypot(u - nu, v - nv); if (d >= R) continue;
        if (d > 1e-6) { u = nu + (u - nu) / d * R; v = nv + (v - nv) / d * R; } else { const ex = [u + s.hx, s.hx - u, v + s.hy, s.hy - v], k = ex.indexOf(Math.min(...ex)); if (k === 0) u = -s.hx - R; else if (k === 1) u = s.hx + R; else if (k === 2) v = -s.hy - R; else v = s.hy + R; }
        this.x = s.x + u * c - v * q; this.y = s.y + u * q + v * c;
      }
      let best = null; for (const a of this.areas()) { const n = nearest(a, this.x, this.y); if (n[2] === 0) { best = null; break; } if (!best || n[2] < best[2]) best = n; } if (best && best[2] > 0) { this.x = best[0]; this.y = best[1]; }
    }
  }

  update(dt, held = false) {
    const look = 1 - Math.exp(-dt * 26); this.yaw += (this.ly - this.yaw) * look; this.pitch += (this.lp - this.pitch) * look; let moved = 0;
    if (dt > 0) {
      const on = (n) => [...this.keys].some((k) => KEYS[k] === n); let sx = 0, sf = 0; if (this.active && !held) { sx = on('r') - on('l') + this.sx; sf = on('f') - on('b') - this.sy; } const push = Math.hypot(sx, sf), run = on('run') || push > 1.9; if (push > 1) { sx /= push; sf /= push; } const v = run ? RUN : WALK, c = Math.cos(this.yaw), s = Math.sin(this.yaw), tx = (c * sx - s * sf) * v, ty = (s * sx + c * sf) * v, g = 1 - Math.exp(-dt * (push > .01 ? 8 : 10)); this.vx += (tx - this.vx) * g; this.vy += (ty - this.vy) * g; let bx = 0, by = 0;
      for (const b of this.set?.belts ?? []) if (this.x > b.x0 && this.x < b.x1 && this.y > b.y0 && this.y < b.y1) by = b.v;
      const X = this.x, Y = this.y, dx = this.vx * dt, dy = this.vy * dt, n = Math.max(1, Math.ceil(Math.hypot(dx, dy) / .15)); for (let i = 0; i < n; i++) { this.x += dx / n; this.y += dy / n; this.settle(); } moved = Math.hypot(this.x - X, this.y - Y); if (bx || by) { this.y += by * dt; this.settle(); }
      const pace = moved / dt; this.bob += (clamp(pace / WALK, 0, 1.25) - this.bob) * (1 - Math.exp(-dt * 8)); const k = Math.floor(this.stride); if (pace > .15) this.stride += moved / (.62 + .17 * pace); if (Math.floor(this.stride) > k) this.emit('step', pace > 4);
    }
    const z = floorAt(this.areas(), this.x, this.y) + EYE; this.eye = this.eye === null ? z : this.eye + (z - this.eye) * (1 - Math.exp(-dt * 10)); this.apply();
  }

  apply() {
    const cam = this.camera, calm = this.reduced.matches ? .2 : 1, ph = this.stride * Math.PI, dip = (Math.abs(Math.sin(ph)) - .64) * this.bob * calm, sway = Math.sin(ph) * this.bob * calm, c = Math.cos(this.yaw), s = Math.sin(this.yaw);
    cam.matrix.compose(new THREE.Vector3(this.x + c * sway * .014, this.eye + dip * .032, -(this.y + s * sway * .014)), new THREE.Quaternion().setFromEuler(new THREE.Euler(this.pitch + dip * .002, this.yaw, -sway * .0024, 'YXZ')), new THREE.Vector3(1, 1, 1)); if (this.frame) cam.matrix.premultiply(this.frame.matrixWorld);
    cam.matrixAutoUpdate = false; cam.matrix.decompose(cam.position, cam.quaternion, cam.scale); cam.matrixWorld.copy(cam.matrix); cam.matrixWorldInverse.copy(cam.matrixWorld).invert();
  }
}
