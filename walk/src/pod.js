import * as THREE from 'three';
import { U, glassMaterial } from './surface.js';

const PR = 3.1, DOOR = 0.40, LIFT = 0.04, ease = (t) => t * t * (3 - 2 * t), clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const REVEAL = { terminal: 0, garden: 0.1, gallery: 0.60, core: 0.62, hangar: 0.42, lounge: 0.87, ring: 0 };       // share of the approach after which the room is drawn

/** One glass pod serves every landing, its floor LIFT above the paving so that the two never share a plane. It departs along the scenic approach, runs through a dark guideway, and arrives along the next approach. */
export class Pod {
  constructor(world, player, hooks) {
    Object.assign(this, { world, player, hooks, at: null, ride: null, open: 0, want: 0, inside: false }); this.g = world.pod;
    const m = glassMaterial(), geo = new THREE.CylinderGeometry(PR + .03, PR + .03, 3.1, 10, 1, true, Math.PI - DOOR, DOOR); geo.setAttribute('aMat', new THREE.BufferAttribute(new Uint8Array(geo.attributes.position.count * 4).fill(world.js.names.indexOf('IGlass')), 4)); this.doors = [new THREE.Mesh(geo, m), new THREE.Mesh(geo, m)];
    const edge = new THREE.Mesh(new THREE.BoxGeometry(.05, 3.05, .07), new THREE.MeshBasicMaterial({ color: new THREE.Color(.22, .72, 1).multiplyScalar(2.2) })); for (const [i, d] of this.doors.entries()) { d.position.y = 1.62; d.renderOrder = 8; const e = edge.clone(); const a = Math.PI - (i ? DOOR - .012 : .012); e.position.set(Math.sin(a) * (PR + .03), 0, Math.cos(a) * (PR + .03)); e.rotation.y = a; d.add(e); this.g.add(d); }
    this.tube = new THREE.Mesh(new THREE.CylinderGeometry(6.4, 6.4, 190, 40, 1, true), new THREE.ShaderMaterial({
      side: THREE.BackSide, transparent: true, uniforms: { uTime: U.uTime, uA: { value: 0 }, uV: { value: 1 } }, vertexShader: 'varying vec3 vP; void main() { vP = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
      fragmentShader: `uniform float uTime, uA, uV; varying vec3 vP; float h(float n) { return fract(sin(n) * 43758.5453); } void main() { float a = atan(vP.z, vP.x), y = vP.y + uTime * 52. * uV, f = exp(-abs(vP.y) / 42.), n = floor(y / 26.), q = (fract(y / 26.) - .5) * 26.; vec3 L = mix(vec3(.18, .60, 1.), vec3(1., .66, .36), step(.72, h(n))); float rib = smoothstep(.40, .48, abs(fract(y / 6.5) - .5)), pan = h(floor(a * 3.82) + 13. * floor(y / 6.5)); vec3 c = vec3(.013, .016, .022) * (.7 + .5 * pan + .9 * rib); c += L * (exp(-q * q / .8) * 1.7 + exp(-abs(q) / 5.5) * .055 * (.6 + .8 * pan)); float r = abs(fract(a * .9549) - .5); c += vec3(.42, .72, 1.) * (smoothstep(.022, .010, r) * .85 + exp(-r * 26.) * .10); gl_FragColor = vec4(c * f, uA); }`,
    })); this.tube.visible = false; this.tube.renderOrder = 2; this.g.add(this.tube); this.curves = {};
  }

  curve(k) { return (this.curves[k] ??= new THREE.CatmullRomCurve3(this.world.sets[k].path.map((p) => new THREE.Vector3(...p)), false, 'centripetal')); }

  pose(k, u) {          // u: 0 far end .. 1 docked
    const s = this.world.sets[k], q = new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().fromArray(s.M)).multiply(new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), s.dock.yaw)), m = new THREE.Matrix4().compose(this.curve(k).getPointAt(clamp(u, 0, 1)), q, new THREE.Vector3(1, 1, 1)).multiply(new THREE.Matrix4().makeTranslation(0, LIFT, 0)); if (s.parent === 'rotor') m.premultiply(this.world.spin.matrixWorld); this.g.matrix.copy(m); this.g.matrixWorld.copy(m); this.g.matrixWorldNeedsUpdate = true; this.g.updateMatrixWorld(true);
  }

  dockAt(k) { this.at = this.world.state.bound = k; this.pose(k, 1); this.g.visible = true; this.open = 0; this.want = 0; }

  /** Player position in pod coordinates while standing in a room. */
  local() { const d = this.world.sets[this.at].dock, dx = this.player.x - d.x, dy = this.player.y - d.y, c = Math.cos(d.yaw), s = Math.sin(d.yaw); return [dx * c + dy * s, -dx * s + dy * c]; }

  go(to) {
    if (this.ride || to === this.at) return; const from = this.at, L = (k) => clamp(this.curve(k).getLength() / 24, 5.5, 11); if (!this.ride) this.board(); this.ride = { from, to, t: 0, a: L(from), b: 2.8, c: L(to), phase: 'shut', swapped: false }; this.want = 0; this.hooks.sound('pod'); this.hooks.leave?.(to);
  }

  board() { const [x, y] = this.local(), d = this.world.sets[this.at].dock; this.player.extra = []; this.player.reframe({ areas: [{ t: 'disc', x: 0, y: 0, r: 2.02, z: 0 }], solids: [{ t: 'c', x: 1.95, y: 1.75, r: .30 }] }, this.g, x, y, -d.yaw); this.inside = true; }

  land(k) { const s = this.world.sets[k], d = s.dock, p = this.player, c = Math.cos(d.yaw), q = Math.sin(d.yaw), x = p.x, y = p.y; p.reframe(s, s.group, d.x + x * c - y * q, d.y + x * q + y * c, d.yaw); this.inside = false; }

  skip() { const r = this.ride; if (!r || r.phase === 'shut') return; if (!r.swapped) this.swap(r); r.phase = 'in'; r.t = r.c * .72; this.tube.visible = false; this.world.outside.visible = true; }

  swap(r) { r.swapped = true; this.world.sets[r.from].group.visible = false; this.at = this.world.state.bound = r.to; this.hooks.enter(r.to); }

  update(dt) {
    const w = this.world, r = this.ride; this.open += clamp(this.want - this.open, -dt / .8, dt / .8); const o = ease(this.open) * (DOOR + .02); this.doors[0].rotation.y = -o; this.doors[1].rotation.y = DOOR + o;
    if (!r) {
      if (!this.at || !this.g.visible) return; this.pose(this.at, 1); const [x, y] = this.local(), near = Math.hypot(x, y) < 11 && this.player.set === w.sets[this.at]; if (near && !this.want) { this.want = 1; this.hooks.sound('door'); } if (!near && this.want) { this.want = 0; this.hooks.sound('door'); } this.inside = Math.hypot(x, y) < 2.4 && this.player.set === w.sets[this.at];
      const d = w.sets[this.at].dock, vx = -Math.sin(d.yaw), vy = Math.cos(d.yaw); if (this.player.set === w.sets[this.at]) this.player.extra = this.open > .7 ? [{ t: 'disc', x: d.x, y: d.y, r: 2.02, z: LIFT }, { t: 'line', p: [[d.x + vx * 1.4, d.y + vy * 1.4], [d.x + vx * 5.6, d.y + vy * 5.6]], w: .72, arch: 0, z: LIFT }] : []; return;
    }
    r.t += dt; const set = (k, v) => { w.sets[k].group.visible = v; };
    if (r.phase === 'shut') { this.pose(r.from, 1); if (this.open < .01 && r.t > .9) { r.phase = 'out'; r.t = 0; } }
    if (r.phase === 'out') { const k = clamp(r.t / r.a, 0, 1), s = k * k * (1.55 - .55 * k); this.pose(r.from, 1 - s); set(r.from, 1 - s > REVEAL[r.from] * .8 || r.from === 'terminal'); if (r.t > r.a - .45) { this.tube.visible = true; this.tube.material.uniforms.uA.value = clamp((r.t - r.a + .45) / .4, 0, 1); } if (k >= 1) { r.phase = 'dark'; r.t = 0; this.tube.material.uniforms.uA.value = 1; w.outside.visible = false; set(r.from, false); } }
    else if (r.phase === 'dark') { if (!r.swapped && r.t > .9) this.swap(r); this.pose(r.swapped ? r.to : r.from, 0); if (r.swapped) set(r.to, false); if (r.t > r.b) { r.phase = 'in'; r.t = 0; w.outside.visible = true; } }
    else if (r.phase === 'in') { const k = clamp(r.t / r.c, 0, 1), q = 1 - k, s = 1 - q * q * (1.55 - .55 * q); this.pose(r.to, s); set(r.to, s >= REVEAL[r.to]); const f = clamp(1 - r.t / .5, 0, 1); this.tube.material.uniforms.uA.value = f; this.tube.visible = f > 0; if (k >= 1) { set(r.to, true); this.ride = null; this.land(r.to); this.want = 1; this.hooks.sound('arrive'); this.hooks.arrive(r.to); } }
  }
}
