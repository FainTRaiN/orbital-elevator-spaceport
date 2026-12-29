import * as THREE from 'three';
import { U } from './surface.js';

const EQUI = /* glsl */ `
const float TAU = 6.28318530718;
vec4 equi(sampler2D t, vec3 d) {
  vec2 uv = vec2(.5 - atan(d.y, d.x) / TAU, .5 + atan(d.z, length(d.xy)) * 2. / TAU), a = dFdx(uv), b = dFdy(uv); a.x -= floor(a.x + .5); b.x -= floor(b.x + .5);
  return textureGrad(t, uv, a, b);
}`;

const load = (url, srgb = true) => new Promise((ok, no) => new THREE.TextureLoader().load(url, (t) => {
  t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.wrapS = THREE.RepeatWrapping; t.anisotropy = 8; ok(t);
}, undefined, no));

/**
 * Sky, catalogue stars, the Sun and an Earth of true angular size. Everything is drawn behind the station.
 * None of it is flagged transparent: three would then draw it after the opaque hull, on top of it.
 */
export async function createSpace(world) {
  const g = new THREE.Group(), E = world.earth, S = new THREE.Vector3(...world.sunEarth).normalize(), sun = new THREE.Vector3(...world.sun).normalize();
  const [sky, day, night, cloud, stars] = await Promise.all([load('data/sky.jpg'), load('data/earth_day.jpg'), load('data/earth_night.jpg', false), load('data/earth_clouds.jpg', false), fetch('data/stars.bin').then((r) => r.arrayBuffer())]);
  const back = { depthTest: false, depthWrite: false };

  const dome = new THREE.Mesh(new THREE.SphereGeometry(100, 48, 24), new THREE.ShaderMaterial({
    ...back, side: THREE.BackSide, uniforms: { tSky: { value: sky }, uL: { value: world.lst } },
    vertexShader: 'varying vec3 vD; void main() { vD = position; vec4 p = projectionMatrix * vec4(mat3(viewMatrix) * mat3(modelMatrix) * position, 1.); gl_Position = p.xyww; }',
    fragmentShader: EQUI + 'uniform sampler2D tSky; uniform float uL; varying vec3 vD; void main() { vec3 d = normalize(vec3(vD.x, -vD.z, vD.y)); float c = cos(uL), s = sin(uL); vec3 e = vec3(-d.x * s + d.z * c, d.x * c + d.z * s, d.y); gl_FragColor = vec4(equi(tSky, e).rgb * .30, 1.); }',
  }));
  dome.frustumCulled = false; dome.renderOrder = -30; g.add(dome);

  const f = new Float32Array(stars), n = f.length / 7, P = new Float32Array(n * 3), C = new Float32Array(n * 4);
  for (let i = 0; i < n; i++) { P.set(f.subarray(i * 7, i * 7 + 3), i * 3); C.set(f.subarray(i * 7 + 3, i * 7 + 7), i * 4); }
  const sg = new THREE.BufferGeometry(); sg.setAttribute('position', new THREE.BufferAttribute(P, 3)); sg.setAttribute('aStar', new THREE.BufferAttribute(C, 4));
  const pts = new THREE.Points(sg, new THREE.ShaderMaterial({
    ...back, blending: THREE.AdditiveBlending, uniforms: { uPx: { value: 1 } },
    vertexShader: 'attribute vec4 aStar; uniform float uPx; varying vec3 vC; void main() { vec4 p = projectionMatrix * vec4(mat3(viewMatrix) * mat3(modelMatrix) * position, 1.); gl_Position = p.xyww; float b = aStar.a; gl_PointSize = uPx * clamp(1.5 + .55 * log(1. + b), 1.4, 5.); vC = aStar.rgb * min(b, 14.) * .22; }',
    fragmentShader: 'varying vec3 vC; void main() { float d = length(gl_PointCoord - .5) * 2.; gl_FragColor = vec4(vC * exp(-d * d * 3.5) * (1. - smoothstep(.8, 1., d)), 1.); }',
  }));
  pts.frustumCulled = false; pts.renderOrder = -29; g.add(pts);

  const centre = new THREE.Vector3(0, -E.D, 0);
  const earth = new THREE.Mesh(new THREE.SphereGeometry(E.R, 160, 80), new THREE.ShaderMaterial({
    ...back, uniforms: { tDay: { value: day }, tNight: { value: night }, tCloud: { value: cloud }, uS: { value: S }, uLon: { value: E.lon } },
    vertexShader: 'varying vec3 vN, vW; void main() { vN = normalize(position); vec4 w = modelMatrix * vec4(position, 1.); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }',
    fragmentShader: EQUI + /* glsl */ `
      uniform sampler2D tDay, tNight, tCloud; uniform vec3 uS; uniform float uLon; varying vec3 vN, vW;
      vec3 geo(vec3 n) { vec3 v = vec3(n.x, -n.z, n.y); float c = cos(uLon), s = sin(uLon); return vec3(v.z * c - v.x * s, -(v.z * s + v.x * c), v.y); }
      void main() {
        vec3 n = normalize(vN), e = geo(n), v = normalize(cameraPosition - vW); float mu = dot(n, uS); vec3 day = equi(tDay, e).rgb; float cl = smoothstep(.10, .85, equi(tCloud, e).r), sh = smoothstep(.15, .9, equi(tCloud, geo(normalize(n + uS * .006))).r), nt = equi(tNight, e).r;
        float sea = smoothstep(0., .03, day.b - day.r * 1.25); vec3 alb = mix(vec3(dot(day, vec3(.3, .6, .1))), day, .92) * 1.35; alb = mix(alb, mix(alb, vec3(.012, .050, .120), .45), sea); alb = mix(alb, vec3(.004, .008, .016), sh * .55); alb = mix(alb, vec3(.86, .88, .90), cl);
        vec3 c = alb * (5.6 / 3.14159) * vec3(1., .97, .93) * max(mu, 0.); vec3 h = normalize(uS + v); c += sea * (1. - cl) * pow(max(dot(n, h), 0.), 60.) * vec3(1.5, 1.4, 1.2) * step(0., mu);
        c += mix(vec3(1., .50, .17), vec3(1., .80, .52), nt) * pow(nt, 1.15) * smoothstep(.06, -.10, mu) * (1. - .75 * cl) * 5.5;
        float rim = 1. - max(dot(n, v), 0.); c += mix(vec3(1., .40, .16), vec3(.22, .50, 1.), smoothstep(-.05, .13, mu)) * smoothstep(-.16, .34, mu) * (.035 + .42 * pow(rim, 4.5)) * 1.35; gl_FragColor = vec4(c, 1.);
      }`,
  }));
  earth.position.copy(centre); earth.renderOrder = -27; g.add(earth);

  const air = new THREE.Mesh(new THREE.SphereGeometry(E.R * 1.03, 160, 80), new THREE.ShaderMaterial({
    ...back, side: THREE.BackSide, blending: THREE.AdditiveBlending, uniforms: { uS: { value: S }, uC: { value: centre }, uR: { value: E.R } },
    vertexShader: 'varying vec3 vW; void main() { vec4 w = modelMatrix * vec4(position, 1.); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }',
    fragmentShader: `uniform vec3 uS, uC; uniform float uR; varying vec3 vW; void main() { vec3 d = normalize(vW - cameraPosition), q = uC - cameraPosition, m = q - d * dot(q, d); float b = length(m) / uR; vec3 n = normalize(-m); float mu = dot(n, uS); float k = b < 1. ? 0. : exp(-(b - 1.) / .0055) * .95; vec3 c = mix(vec3(1., .40, .16), mix(vec3(.22, .50, 1.), vec3(.10, .28, 1.), smoothstep(1., 1.02, b)), smoothstep(-.05, .13, mu)); gl_FragColor = vec4(c * k * smoothstep(-.16, .34, mu) * 1.35, 1.); }`,
  }));
  air.position.copy(centre); air.renderOrder = -26; g.add(air);

  // Sun disc with a soft veil; the bloom pass does the rest
  const disc = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.ShaderMaterial({
    ...back, blending: THREE.AdditiveBlending, uniforms: { uD: { value: sun } },
    vertexShader: 'uniform vec3 uD; varying vec2 vP; void main() { vP = position.xy * 2.; vec3 d = mat3(viewMatrix) * uD; vec3 x = normalize(cross(vec3(0., 1., .02), d)), y = cross(d, x); vec4 p = projectionMatrix * vec4(d + (x * vP.x + y * vP.y) * .16, 1.); gl_Position = p.xyww; }',
    fragmentShader: 'varying vec2 vP; void main() { float r = length(vP) * .16; float a = atan(vP.y, vP.x), ray = pow(abs(cos(a * 3. + .3)), 90.) * exp(-r / .030) * .9 + pow(abs(cos(a * 3. + 1.1)), 160.) * exp(-r / .018) * .6; float k = smoothstep(.0056, .0044, r) * 46. + (1.1 * exp(-r / .0085) + .16 * exp(-r / .035) + ray) * smoothstep(.16, .09, r); gl_FragColor = vec4(vec3(1., .94, .85) * k, 1.); }',
  }));
  disc.frustumCulled = false; disc.renderOrder = -28; g.add(disc);

  // the second elevator: a lit thread beyond the limb
  const B = THREE.MathUtils.degToRad(150), u = new THREE.Vector3(Math.sin(B), Math.cos(B), 0), a = centre.clone().addScaledVector(u, E.R), b = centre.clone().addScaledVector(u, E.D);
  const th = new THREE.Mesh(new THREE.CylinderGeometry(46, 26, a.distanceTo(b), 6, 1, true), new THREE.MeshBasicMaterial({ color: new THREE.Color(1, .86, .66).multiplyScalar(.55), ...back })); th.position.copy(a).lerp(b, .5); th.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), u); th.renderOrder = -28; g.add(th);
  const port = new THREE.Mesh(new THREE.SphereGeometry(150, 16, 8), new THREE.MeshBasicMaterial({ color: new THREE.Color(1, .9, .74).multiplyScalar(18), ...back })); port.position.copy(b); port.renderOrder = -28; g.add(port);
  U.uSunDir.value.copy(sun);
  return { group: g, setPixelRatio: (r, h) => { pts.material.uniforms.uPx.value = Math.max(1, r * h / 1080); }, sun };
}
