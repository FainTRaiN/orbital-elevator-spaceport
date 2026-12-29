import * as THREE from 'three';
import { U } from './surface.js';

const v3 = (p) => new THREE.Vector3(p[0], p[2], -p[1]);

/** Small live details: the arrival door, the air curtains of the hangar, the core deck and the pod gates, welding sparks. */
export class Extras {
  constructor(world, player, sound) {
    Object.assign(this, { world, player, sound, door: 0, want: 0, spark: 0 });
    const T = world.sets.terminal, H = world.sets.hangar, C = world.sets.core;
    if (C?.veil) {
      const m = new THREE.Mesh(new THREE.SphereGeometry(1, 72, 28, 0, Math.PI * 2, 0, Math.PI / 2), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, uniforms: { uTime: U.uTime }, vertexShader: 'varying vec3 vP, vW, vN; void main() { vP = position; vec4 w = modelMatrix * vec4(position, 1.); vW = w.xyz; vN = normalize(mat3(modelMatrix) * (position / vec3(1., .78, 1.))); gl_Position = projectionMatrix * viewMatrix * w; }',
        fragmentShader: 'uniform float uTime; varying vec3 vP, vW, vN; void main() { float c = abs(dot(normalize(cameraPosition - vW), normalize(vN))), f = pow(1. - c, 3.), a = atan(vP.z, vP.x), w = sin(vP.y * 26. - uTime * 1.1 + sin(a * 5. + uTime * .4) * 1.4) * .5 + .5; float k = .010 + .10 * f + .012 * w * w + .30 * exp(-vP.y * 34.); gl_FragColor = vec4(vec3(.16, .56, 1.) * k, 1.); }' }));
      m.scale.set(C.veil.r, C.veil.h, C.veil.r); m.renderOrder = 9; C.group.add(m);
    }
    if (T?.door) {
      const d = T.door, mat = new THREE.MeshStandardMaterial({ color: 0xd8d8d4, roughness: .3, metalness: .1, emissive: 0x9aa4ad, emissiveIntensity: .30 }), line = new THREE.MeshBasicMaterial({ color: new THREE.Color(.22, .72, 1).multiplyScalar(3) }); this.leaves = [-1, 1].map((s) => { const g = new THREE.Group(), a = new THREE.Mesh(new THREE.BoxGeometry(d.w / 2, d.h, .12), mat), b = new THREE.Mesh(new THREE.BoxGeometry(.03, d.h - .3, .14), line); b.position.x = -s * (d.w / 4 - .06); g.add(a, b); g.position.set(s * d.w / 4, d.h / 2, -d.y); g.userData.s = s; T.group.add(g); return g; }); this.block = { t: 'b', x: d.x, y: d.y, hx: d.w / 2, hy: .2, a: 0 };
    }
    for (const s of Object.values(world.sets)) for (const f of s.fields) {
      const w = f.r ? f.r * 2 : f.w, h = f.r ? w : f.h, m = new THREE.Mesh(f.r ? new THREE.CircleGeometry(f.r, 72) : new THREE.PlaneGeometry(w, h), new THREE.ShaderMaterial({ defines: f.r ? { ROUND: '' } : {}, transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, uniforms: { uTime: U.uTime, uS: { value: new THREE.Vector2(w, h) } }, vertexShader: 'varying vec2 vUv; void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
        fragmentShader: 'uniform float uTime; uniform vec2 uS; varying vec2 vUv; float h(vec2 p) { return fract(sin(dot(p, vec2(12.9, 78.2))) * 43758.5); } void main() { vec2 p = vUv * uS, e = min(p, uS - p);\n#ifdef ROUND\nfloat edge = .55 * exp(-(uS.x * .5 - length(p - uS * .5)) / .55) + .05,\n#else\nfloat edge = exp(-min(e.x, e.y) / 2.2),\n#endif\nw = sin(p.y * 1.4 - uTime * 2.2 + sin(p.x * .22 + uTime * .6) * 2.) * .5 + .5; vec2 q = p / vec2(1.732, 1.); vec2 a = fract(q) - .5, b = fract(q + .5) - .5; vec2 g = dot(a, a) < dot(b, b) ? a : b; float hx = smoothstep(.40, .49, max(abs(g.x) * 1.5 + abs(g.y) * .5, abs(g.y)) ); float c = .010 + .016 * w * w + .012 * hx + .55 * edge; gl_FragColor = vec4(vec3(.16, .58, 1.) * c, 1.); }' })); m.position.copy(v3(f.c ?? [f.x, f.y, f.z])); if (f.n) m.quaternion.setFromUnitVectors(new THREE.Vector3(0, 0, 1), v3(f.n)); m.renderOrder = 9; s.group.add(m);
    }
    if (H?.sparks) {
      const n = 90, g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(n * 3), 3)); g.setAttribute('aS', new THREE.BufferAttribute(new Float32Array(Array.from({ length: n * 3 }, () => Math.random())), 3)); this.sparks = H.sparks.map((p, i) => { const m = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { uTime: U.uTime, uOn: { value: 0 }, uK: { value: innerHeight } }, vertexShader: 'attribute vec3 aS; uniform float uTime, uOn, uK; varying float vL; void main() { float t = fract(uTime * (.9 + aS.x) + aS.y), a = aS.z * 6.283 + aS.y * 40.; vec3 v = vec3(cos(a), .9 + aS.x * 1.6, sin(a)) * (1.2 + 2.6 * aS.x), p = v * t + vec3(0., -5.2, 0.) * t * t; vL = uOn * (1. - t); vec4 q = modelViewMatrix * vec4(p, 1.); gl_Position = projectionMatrix * q; gl_PointSize = clamp(uK * .030 / -q.z, 1., 9.); }', fragmentShader: 'varying float vL; void main() { float d = length(gl_PointCoord - .5) * 2.; gl_FragColor = vec4(mix(vec3(1., .35, .06), vec3(1., .92, .75), vL) * vL * 7. * exp(-d * d * 3.), 1.); }' }), o = new THREE.Points(g, m); o.position.copy(v3(p)); o.frustumCulled = false; o.renderOrder = 9;
        const f = new THREE.Points(new THREE.BufferGeometry().setAttribute('position', new THREE.BufferAttribute(new Float32Array(3), 3)), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { uOn: m.uniforms.uOn, uK: m.uniforms.uK }, vertexShader: 'uniform float uK; void main() { vec4 q = modelViewMatrix * vec4(position, 1.); gl_Position = projectionMatrix * q; gl_PointSize = clamp(uK * 1.1 / -q.z, 2., 240.); }', fragmentShader: 'uniform float uOn; void main() { float d = length(gl_PointCoord - .5) * 2.; gl_FragColor = vec4(vec3(.62, .82, 1.) * uOn * (9. * exp(-d * d * 60.) + .55 * exp(-d * 5.)) * max(0., 1. - d), 1.); }' })); f.frustumCulled = false; f.renderOrder = 9; o.add(f); H.group.add(o);
        const L = U.uSpark.value[i]; L.copy(new THREE.Vector4(o.position.x, o.position.y + .3, o.position.z, 1).applyMatrix4(H.group.matrix)).w = 0; return { m, L, on: 0, t: i * 1.7 }; });
    }
    this.door = 0; this.lock();
  }

  lock() { this.player.blocks = this.block && this.door < .8 ? [this.block] : []; }

  arrive() { this.door = 0; this.want = 0; setTimeout(() => { this.want = 1; }, 1700); }

  enter(k) { if (k !== 'terminal') this.want = 1; }

  update(dt) {
    if (this.leaves) { this.door += Math.min(Math.max(this.want - this.door, -dt / 1.5), dt / 1.5); const e = this.door * this.door * (3 - 2 * this.door); for (const l of this.leaves) l.position.x = l.userData.s * (this.world.sets.terminal.door.w / 4 + e * (this.world.sets.terminal.door.w / 2 - .12)); this.player.blocks = this.player.set?.key === 'terminal' && this.block && this.door < .75 ? [this.block] : []; }
    if (this.sparks && this.world.sets.hangar.group.visible) for (const s of this.sparks) { s.t -= dt; if (s.t < 0) { s.on = s.on ? 0 : 1; s.t = s.on ? .5 + Math.random() * 1.4 : .7 + Math.random() * 3.2; if (s.on) this.sound.play('spark'); } s.m.uniforms.uOn.value += (s.on - s.m.uniforms.uOn.value) * Math.min(1, dt * 14); s.L.w = s.on * (240 + 420 * Math.random()); }
  }
}
