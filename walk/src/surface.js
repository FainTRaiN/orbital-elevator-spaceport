import * as THREE from 'three';

/** Last mip of a room probe: PMREMGenerator keeps levels down to 8 px faces. */
export const PROBE_SIZE = 512, ENV_LOD = (Math.log2(PROBE_SIZE) - 3).toFixed(1);

/** Uniforms shared by every surface: sunlight, its shadow maps (the still station, the turning ring, the room you are in), and time. */
export const U = {
  uTime: { value: 0 },
  uSunDir: { value: new THREE.Vector3(0, 1, 0) },
  uSunCol: { value: new THREE.Color(8.2, 7.7, 7.1) },
  uFarMap: { value: null }, uFarMat: { value: new THREE.Matrix4() }, uFarTexel: { value: 1 },
  uRingMap: { value: null }, uRingMat: { value: new THREE.Matrix4() }, uRingTexel: { value: 1 },
  uNearMap: { value: null }, uNearMat: { value: new THREE.Matrix4() }, uNearTexel: { value: 1 }, uNearOn: { value: 0 },
  uTable: { value: null }, uLeaf: { value: null }, uCut: { value: .5 }, uN2: { value: null }, uN3: { value: null },
  uSpark: { value: [new THREE.Vector4(), new THREE.Vector4()] },          // welding arcs: world position, strength. A three.js light would recompile every room when it appears
};

/** What stands on the ring looks up its shadow maps through matrices that turn along. */
export const TURNING = { uRingMat: { value: new THREE.Matrix4() }, uNearMat: { value: new THREE.Matrix4() } };

/** Random lattice for value noise. Hashing it in the shader made every program take four seconds to compile. */
function lattice(n, dim) {
  const a = new Uint8Array(n ** dim); let s = 48271; for (let i = 0; i < a.length; i++) { s = (s * 16807) % 2147483647; a[i] = s / 2147483647 * 256; }
  const t = dim === 3 ? new THREE.Data3DTexture(a, n, n, n) : new THREE.DataTexture(a, n, n); t.format = THREE.RedFormat; t.minFilter = t.magFilter = THREE.LinearFilter; t.wrapS = t.wrapT = t.wrapR = THREE.RepeatWrapping; t.unpackAlignment = 1; t.needsUpdate = true; return t;
}

/** Four twigs of leaves, drawn once at start-up: shade in r, tint in g, coverage in a. */
function leafAtlas() {
  const S = 512, [ink, mask] = [0, 1].map(() => { const c = document.createElement('canvas'); c.width = c.height = S * 2; return c.getContext('2d', { willReadFrequently: true }); }); let s = 7; const rnd = () => ((s = (s * 16807) % 2147483647) / 2147483647);
  ink.fillStyle = 'rgb(150,90,0)'; ink.fillRect(0, 0, S * 2, S * 2); mask.fillStyle = '#000'; mask.fillRect(0, 0, S * 2, S * 2);
  const leaf = (x, y, a, L, W, k) => {
    for (const c of [ink, mask]) {
      c.save(); c.translate(x, y); c.rotate(a); const half = (w) => { c.beginPath(); c.moveTo(0, 0); c.bezierCurveTo(w * .95, -L * .18, w * .85, -L * .66, 0, -L); c.lineTo(0, 0); c.fill(); };
      if (c === mask) { c.fillStyle = '#fff'; half(W); half(-W); } else { const g = Math.round(40 + 170 * rnd()); c.fillStyle = `rgb(${k * 255 | 0},${g},0)`; half(W); c.fillStyle = `rgb(${k * 205 | 0},${g},0)`; half(-W); c.strokeStyle = `rgb(${Math.min(255, k * 300) | 0},${g},0)`; c.lineWidth = L * .018; c.beginPath(); c.moveTo(0, 0); c.lineTo(0, -L * .94); c.stroke(); }
      c.restore();
    }
  };
  [[13, .34, .115], [19, .27, .085], [17, .37, .058], [14, .25, .135]].forEach(([n, L, W], v) => {
    const ox = (v % 2) * S, oy = (v >> 1) * S, at = (t) => [ox + S * (.5 + .07 * Math.sin(t * 3 + v)), oy + S * (.97 - .66 * t)];
    for (const c of [ink, mask]) { c.save(); c.beginPath(); c.rect(ox + 3, oy + 3, S - 6, S - 6); c.clip(); c.strokeStyle = c === ink ? 'rgb(90,40,0)' : '#fff'; c.lineWidth = S * .011; c.beginPath(); for (let t = 0; t <= 1; t += .1) c.lineTo(...at(t)); c.stroke(); }
    for (let i = 0; i < n; i++) { const t = i / (n - 1), side = i % 2 ? 1 : -1, l = S * L * (.82 + .36 * rnd()) * (1 - .22 * t); leaf(...at(t * .98), i === n - 1 ? .1 : side * (1.42 - .72 * t + .5 * (rnd() - .5)), l, S * W * (.85 + .3 * rnd()), .52 + .48 * rnd()); }
    ink.restore(); mask.restore();
  });
  const p = ink.getImageData(0, 0, S * 2, S * 2), m = mask.getImageData(0, 0, S * 2, S * 2).data; for (let i = 0; i < m.length; i += 4) p.data[i + 3] = m[i];
  const t = new THREE.DataTexture(new Uint8Array(p.data.buffer), S * 2, S * 2); t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.generateMipmaps = true; t.anisotropy = 4; t.needsUpdate = true; return t;
}

export function setTable(mats) {
  const w = mats.length, a = new Float32Array(w * 4 * 4);
  mats.forEach((m, i) => {
    a.set([...m.c, m.r], i * 4);
    a.set([...m.e.map((v) => v * m.s), m.m], (w + i) * 4);
    a.set(m.p, (2 * w + i) * 4);
    a.set([...m.q.slice(0, 3), m.t + (m.q[3] ? 0.5 : 0)], (3 * w + i) * 4);
  });
  const t = new THREE.DataTexture(a, w, 4, THREE.RGBAFormat, THREE.FloatType);
  t.needsUpdate = true;
  U.uTable.value = t; U.uLeaf.value = leafAtlas(); U.uN2.value = lattice(256, 2); U.uN3.value = lattice(64, 3);
}

// Coverage of a twig card: q is the card's own uv, r picks the twig. Mips are re-sharpened so crowns do not thin out with distance.
const CARD = /* glsl */ `
vec4 card(sampler2D t, vec2 q, float r) {
  vec2 k = floor(vec2(fract(r * 91.3), fract(r * 47.9)) * 2.), p = (vec2(q.x, 1. - q.y) * .98 + .01 + k) * .5, a = dFdx(p) * 1024., b = dFdy(p) * 1024.; vec4 c = texture(t, p);
  c.a *= 1. + max(0., .5 * log2(max(dot(a, a), dot(b, b)))) * .24; c.a = clamp((c.a - .5) / max(fwidth(c.a), 1e-3) + .5, 0., 1.); return c;
}`;

const VERT_HEAD = /* glsl */ `
attribute vec4 aMat;
attribute vec4 aLight;
flat varying int vId;
varying float vRnd;
varying vec2 vTex, vCard;
varying vec3 vObj;
varying vec3 vWorld;
varying vec3 vLit;
`;
const VERT_BODY = /* glsl */ `
vId = int(aMat.x + 0.5); vRnd = aMat.y / 255.0; vTex = uv; vCard = aMat.zw / 255.0; vObj = transformed;
vLit = aLight.rgb * exp2(aLight.a * 255.0 / 8.0 - 12.0);
vWorld = (modelMatrix * vec4(transformed, 1.0)).xyz;
`;

// Walking people: aMat.z names the limb, uPh is the gait phase, uAmp fades to standing. Metres, x ahead, y up.
const GAIT = /* glsl */ `
uniform float uPh, uAmp, uTall; uniform vec3 uAmb;
void turn(inout vec3 p, inout vec3 n, vec2 c, float a) { float C = cos(a), S = sin(a); vec2 q = p.xy - c; p.xy = c + vec2(q.x * C - q.y * S, q.x * S + q.y * C); n.xy = vec2(n.x * C - n.y * S, n.x * S + n.y * C); }
void gait(inout vec3 p, inout vec3 n) {
  float k = floor(aMat.z + .5), H = uTall, A = .37 * uAmp, S = sin(uPh); if (k > 4.5) return;
  if (k == 1. || k == 2.) {
    float f = uPh + (k == 1. ? 0. : 3.14159265), th = A * sin(f), kn = uAmp * (.05 + .95 * pow(max(0., cos(f + .35)), 2.2)), lo = smoothstep(.53 * H, .43 * H, p.y), ft = smoothstep(.115 * H, .075 * H, p.y);
    turn(p, n, vec2(-.01, .088) * H, -(th - kn) * .72 * ft); turn(p, n, vec2(.02, .48) * H, -kn * lo); turn(p, n, vec2(0., .93) * H, th);
  } else if (k == 3. || k == 4.) {
    float s = k == 3. ? -1. : 1., a = s * .42 * uAmp * S; turn(p, n, vec2(-.006, 1.15) * H, (.24 + .20 * max(0., s * S)) * uAmp * smoothstep(1.20 * H, 1.10 * H, p.y)); turn(p, n, vec2(-.004, 1.415) * H, a);
  } else { float g = max(0., .90 * H - p.y); p.x *= 1. + .95 * g * abs(S) * uAmp; p.x += g * .10 * sin(uPh * 2.) * uAmp; float w = .055 * uAmp * S * smoothstep(.95 * H, 1.35 * H, p.y), C = cos(w), Q = sin(w); p.xz = vec2(p.x * C - p.z * Q, p.x * Q + p.z * C); n.xz = vec2(n.x * C - n.z * Q, n.x * Q + n.z * C); }
  p.y += .93 * H * (cos(A * S) - 1.); p.z += .011 * cos(uPh) * uAmp;
}
`;

// Share of the sun that reaches a point: the room's own map where it covers it, else what the station and the ring leave of it.
const SUNLIGHT = /* glsl */ `
uniform vec3 uSunDir;
uniform mat4 uFarMat, uRingMat, uNearMat;
uniform float uFarTexel, uRingTexel, uNearTexel, uNearOn;
uniform highp sampler2DShadow uFarMap;
uniform highp sampler2DShadow uRingMap;
uniform highp sampler2DShadow uNearMap;
float pcf(highp sampler2DShadow m, vec3 p) {
  if (any(lessThan(p, vec3(0.))) || any(greaterThan(p, vec3(1.)))) return 1.;
  vec2 s = 1. / vec2(textureSize(m, 0)); float v = 0.;
  v += texture(m, vec3(p.xy + s * vec2(-.7, -.3), p.z)); v += texture(m, vec3(p.xy + s * vec2(.3, -.7), p.z)); v += texture(m, vec3(p.xy + s * vec2(.7, .3), p.z)); v += texture(m, vec3(p.xy + s * vec2(-.3, .7), p.z)); v += texture(m, vec3(p.xy + s * vec2(1.7, -1.4), p.z)); v += texture(m, vec3(p.xy + s * vec2(-1.7, 1.4), p.z)); v += texture(m, vec3(p.xy, p.z)) * 2.;
  return v / 8.;
}
float sunlight(vec3 w, vec3 n) {
  float k = clamp(1. - dot(n, uSunDir), 0., 1.); vec3 q;
  if (uNearOn > .5) { q = (uNearMat * vec4(w + n * uNearTexel * (1. + 2.5 * k), 1.)).xyz; if (all(greaterThan(q, vec3(.002))) && all(lessThan(q, vec3(.998)))) return pcf(uNearMap, q); }
  q = (uRingMat * vec4(w + n * uRingTexel * (.8 + 2.2 * k), 1.)).xyz; float v = pcf(uRingMap, q); if (v == 0.) return 0.;
  q = (uFarMat * vec4(w + n * uFarTexel * (.8 + 2.2 * k), 1.)).xyz; return min(v, pcf(uFarMap, q));
}
`;

const FRAG_HEAD = /* glsl */ `
flat varying int vId;
varying float vRnd;
varying vec2 vTex, vCard;
varying vec3 vObj;
varying vec3 vWorld;
varying vec3 vLit;
uniform sampler2D uTable, uLeaf, uN2; uniform highp sampler3D uN3;
uniform float uTime, uObjScale, uLitGain, uCut;
uniform vec3 uSunCol;
${SUNLIGHT}
#ifdef BOXED
uniform mat4 uSetInv; uniform mat3 uSetRot; uniform vec3 uProbe, uBox; uniform samplerCube uEnv; uniform vec4 uSpark[2];
#endif
vec3 sEmit; float sRough, sMetal, sAlpha, sLeaf; vec2 sGrad;
${CARD}
float h1(float n) { return fract(sin(n) * 43758.5453); }
float h2(vec2 p) { vec3 q = fract(vec3(p.xyx) * .1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
float h3(vec3 p) { p = fract(p * .1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y) * p.z); }
float n2(vec2 p) { vec2 i = floor(p), f = fract(p); return textureLod(uN2, (i + f * f * (3. - 2. * f) + .5) / 256., 0.).r; }
float n3(vec3 p) { vec3 i = floor(p), f = fract(p); return textureLod(uN3, (i + f * f * (3. - 2. * f) + .5) / 64., 0.).r; }
float fbm3(vec3 p) { return .5 * n3(p) + .27 * n3(p * 2.1 + 7.) + .15 * n3(p * 4.3 + 3.) + .08 * n3(p * 8.7); }
// joint coverage of a grid line, faded out once the line is thinner than a pixel
float joint(float x, float per, float w) { float f = abs(fract(x / per + .5) - .5) * per, aa = fwidth(x); return (1. - smoothstep(w * .5, w * .5 + max(aa, 1e-5), f)) * clamp(w / max(aa, 1e-5), 0., 1.); }
float dfade(float per) { return 1. - smoothstep(.25, .9, max(fwidth(vTex.x), fwidth(vTex.y)) / per); }

vec3 pal(int k, float r) {
  float i = floor(r * 7.999); int j = int(i); float v = fract(r * 7.999);
  if (k == 0) return j == 0 ? vec3(.72, .73, .72) : j == 1 ? vec3(.55, .10, .035) : j == 2 ? vec3(.72, .30, .05) : j == 3 ? vec3(.045, .16, .24) : j == 4 ? vec3(.10, .12, .14) : j == 5 ? vec3(.62, .62, .58) : j == 6 ? vec3(.035, .22, .20) : vec3(.75, .52, .12);
  if (k == 1) return (j == 0 ? vec3(.022, .036, .078) : j == 1 ? vec3(.048, .051, .058) : j == 2 ? vec3(.45, .42, .36) : j == 3 ? vec3(.17, .040, .044) : j == 4 ? vec3(.27, .28, .30) : j == 5 ? vec3(.045, .095, .105) : j == 6 ? vec3(.62, .61, .58) : vec3(.23, .155, .095)) * (.86 + .28 * v);
  if (k == 2) return (j == 0 ? vec3(.055, .115, .125) : j == 1 ? vec3(.34, .115, .055) : j == 2 ? vec3(.40, .36, .30) : j == 3 ? vec3(.050, .070, .115) : j == 4 ? vec3(.36, .22, .075) : j == 5 ? vec3(.13, .15, .115) : j == 6 ? vec3(.46, .44, .41) : vec3(.10, .095, .09));
  if (k == 3) { vec3 a = mix(vec3(.028, .070, .014), vec3(.075, .155, .028), smoothstep(0., .4, r)); a = mix(a, vec3(.165, .215, .045), smoothstep(.45, .72, r)); return mix(a, vec3(.60, .24, .27), smoothstep(.76, .84, r)) * (.8 + .4 * h1(r * 917.)); }
  if (k == 4) return j < 2 ? vec3(.86, .84, .78) : j == 2 ? vec3(.80, .22, .30) : j == 3 ? vec3(.82, .52, .10) : j == 4 ? vec3(.42, .22, .62) : j == 5 ? vec3(.85, .55, .62) : j == 6 ? vec3(.78, .12, .06) : vec3(.30, .38, .80);
  if (k == 5) return j == 0 ? vec3(.055, .060, .068) : j == 1 ? vec3(.40, .41, .42) : j == 2 ? vec3(.055, .16, .20) : j == 3 ? vec3(.44, .15, .055) : j == 4 ? vec3(.58, .55, .49) : j == 5 ? vec3(.10, .115, .18) : j == 6 ? vec3(.46, .32, .07) : vec3(.22, .055, .055);
  if (k == 6) return j < 3 ? vec3(.035, .085, .040) : j == 3 ? vec3(.30, .13, .03) : j == 4 ? vec3(.42, .43, .40) : j == 5 ? vec3(.14, .025, .02) : vec3(.05, .09, .12);
  if (k == 7) return mix(vec3(.62, .42, .31), vec3(.20, .105, .062), pow(r, 1.7));
  if (k == 8) return j < 4 ? vec3(.016, .013, .012) : j < 6 ? vec3(.055, .032, .018) : j == 6 ? vec3(.16, .095, .045) : vec3(.26, .25, .24);
  vec3 a = mix(vec3(.035, .085, .018), vec3(.07, .15, .03), smoothstep(0., .45, r)); a = mix(a, vec3(.14, .20, .045), smoothstep(.45, .8, r)); return mix(a, vec3(.50, .26, .26), smoothstep(.88, .95, r));
}

vec3 surface() {
  vec4 A = texelFetch(uTable, ivec2(vId, 0), 0), E = texelFetch(uTable, ivec2(vId, 1), 0), P = texelFetch(uTable, ivec2(vId, 2), 0), Q = texelFetch(uTable, ivec2(vId, 3), 0);
  int t = int(floor(Q.w)); bool opt = fract(Q.w) > .25; vec3 c = A.rgb; sRough = A.a; sMetal = E.a; sEmit = vec3(0.); sGrad = vec2(0.); sAlpha = 1.; sLeaf = 0.; vec2 uv = vTex; vec3 o = vObj * uObjScale;
  if (t == 0) c *= 1. + P.x * (vRnd * 2. - 1.);
  else if (t == 1) {
    vec2 g = uv / P.xy; float row = floor(g.y); g.x += .37 * mod(row, 2.); vec2 id = vec2(floor(g.x), row); float k = max(joint(uv.x + .37 * mod(row, 2.) * P.x, P.x, .024), joint(uv.y, P.y, .024));
    vec2 s = uv / (P.xy * vec2(.27, .25)); s.x += .5 * mod(floor(s.y), 2.); float r = h2(floor(s) + 17. * floor(vRnd * 50.)), f = dfade(P.x * .27); float hatch = step(.90, r) * f;
    float tone = (1. - P.w + 2. * P.w * vRnd) * (fract(vRnd * 17.31) > Q.x ? 1. : Q.y) * mix(.90, 1.06, smoothstep(.25, .75, n3(o * .045))) * mix(1., .955, h2(id)) * (1. - .24 * hatch + .10 * step(.80, r) * step(r, .84) * f);
    c *= tone * mix(1., P.z, k); sRough += -.11 + .22 * fract(vRnd * 7.77);
  } else if (t == 2) {
    vec2 g = uv / P.xy, i = floor(g), f = abs(fract(g) - .5); float aa = max(fwidth(g.x), fwidth(g.y)), fd = 1. - smoothstep(.35, 1.1, aa); vec2 e = fwidth(g) + 1e-4; vec2 mm = 1. - smoothstep(.5 - Q.xy - e * .5, .5 - Q.xy + e * .5, f); float m = mix((1. - 2. * Q.x) * (1. - 2. * Q.y), mm.x * mm.y, fd);
    float ob = floor(vRnd * 30.), a = h2(i + ob), b = h2(i.yx + 31. + ob), z = h2(floor(i / vec2(7., 1.)) + 5. + ob); float on = step(a, (.45 + 1.1 * z) * P.z), br = .05 + on * (.18 + .95 * pow(b, 1.7)); br *= .55 + .65 * fract(g.y); br = mix(.30 * P.z, br, fd);
    if (opt) br *= mix(.45, 1.1, smoothstep(.32, .68, n2(uv * vec2(.9, 1.3)))) * (1. - .55 * step(fract(g.y * 3.), .12) * fd);
    vec3 col = fract(a * 91.7) < Q.z ? vec3(.55, .78, 1.) * dot(E.rgb, vec3(.34)) * 1.3 : mix(E.rgb, E.rgb * vec3(1.05, 1.3, 1.9), fract(b * 37.)); sEmit = col * m * br; c = mix(vec3(.30, .31, .33), c, m); sRough = mix(.45, .08, m);
  } else if (t == 3) { float f = P.x > .5 ? .12 + .88 * step(fract(uTime * .5), .27) : 1.; sEmit = E.rgb * f; c = vec3(0.); sRough = 1.; }
  else if (t == 4) { float k = max(joint(uv.x, .6, .03), joint(uv.y, .6, .03)), k2 = max(joint(uv.x, .12, .012), joint(uv.y, .2, .01)); c = mix(vec3(.010, .022, .070), vec3(.020, .030, .105), vRnd); c = mix(c, vec3(.10, .13, .20), k2 * .35); c = mix(c, vec3(.45), k); }
  else if (t == 5) { float k = max(joint(uv.x, .5, .018), joint(uv.y, .5, .018)), n = fbm3(o * .12); c *= mix(.78, 1.22, vRnd) * mix(.85, 1.12, smoothstep(.3, .7, n)); c = mix(c, vec3(.04), k * .5); sRough = mix(.36, .62, n); }
  else if (t == 6) {
    float n = opt || P.x > .5 ? fbm3(o * .35) : fbm3(o * .55), q = n3(o * (P.x > .5 ? 5. : 3.)); c = mix(vec3(.030, .078, .017), vec3(.055, .130, .028), smoothstep(.32, .5, n)); c = mix(c, vec3(.105, .155, .042), smoothstep(.5, .68, n)); c = mix(c, vec3(.17, .145, .075), smoothstep(.66, .82, n)); c *= mix(.62, 1.15, q); if (P.x > .5) c *= .78 + .5 * n2(uv * 38.) * dfade(.05);
    else c *= mix(1., .56 + .88 * (.55 * n3(vObj * 1.15) + .45 * n3(vObj * 3.3)), clamp(1.25 - length(fwidth(vObj)) * 1.1, 0., 1.));          // tufts, once they are wider than a pixel
  } else if (t == 7) {
    int k = int(P.x + .5); c = pal(k, vRnd); if (P.y > .5 && P.y < 1.5) { float w = abs(fract(uv.x * 5.) - .5), d = dfade(.2); c *= 1. - .30 * smoothstep(.36, .5, w) * d; }
    if (P.y > 1.5 && P.y < 2.5) { float d = dfade(.012); c *= 1. + d * .22 * (sin(uv.x * 520.) * sin(uv.y * 520.)); }
    if (P.y > 2.5) { sRough = .5; sLeaf = 1.; }
    if (P.z > .5) { vec4 l = card(uLeaf, vCard, vRnd); sAlpha = l.a; if (sAlpha < uCut) discard; c *= .30 + 1.05 * l.r; c = mix(c, c * vec3(1.45, 1.18, .62), l.g * .55); }
    if (k == 9) { float d = clamp(1.5 - length(fwidth(o)) * 14., 0., 1.), n = n3(o * 13.) * .55 + n3(o * 29.) * .45; c *= mix(1., .22 + 1.55 * n * n * 1.6, d); sGrad = d * .9 * vec2(n3(o * 13. + 5.) - .5, n3(o * 13. + 11.) - .5); }
  } else if (t == 8) { vec3 q = normalize(vObj) * 4.2 + vec3(0., uTime * .05, 0.); float a = 9., b = 9.; vec3 i = floor(q); for (int x = -1; x < 2; x++) for (int y = -1; y < 2; y++) for (int z = -1; z < 2; z++) { vec3 g = i + vec3(x, y, z); vec3 w = g + .5 + .42 * sin(uTime * .35 + 6.28 * vec3(h3(g), h3(g + 7.), h3(g + 13.))); float d = length(w - q); if (d < a) { b = a; a = d; } else b = min(b, d); } float k = 1. - smoothstep(0., .10, b - a); k = max(k, .35 * (1. - smoothstep(0., .12, abs(n3(q * 3.) - .5)))); sEmit = mix(vec3(.015, .19, 1.) * 1.5, vec3(.42, .80, 1.) * 11., k * (.75 + .25 * sin(uTime * 1.3 + a * 5.))); c = vec3(0.); }
  else if (t == 9) { vec2 i = floor(uv / P.x); float k = max(joint(uv.x, P.x, P.y), joint(uv.y, P.x, P.y)), r = h2(i + 3.); float sp = n2(uv * 90.) * .6 + n2(uv * 37.) * .4, d = dfade(.03), v = dfade(P.x); c *= 1. + P.w * (r * 2. - 1.) * v + P.z * (sp - .5) * 2. * d + P.z * .5 * (fbm3(vec3(uv * .7, 3.)) - .5); c *= 1. - .45 * k; sRough = clamp(sRough + .10 * (r - .5) * sRough * 4. * v + .06 * (sp - .5) * d + .25 * k, .03, 1.); }
  else if (t == 10) { vec2 q = uv; float s = 0., k = 0.; if (P.x > 0.) { s = floor(q.y / P.x); k = joint(q.y, P.x, P.y); } float r = h1(s * 17.3 + floor(vRnd * 97.)); float g = n2(vec2(q.x * 1.6 + r * 40., q.y * 26.)) * .6 + n2(vec2(q.x * 6. + r * 9., q.y * 90.)) * .4 * dfade(.03); c *= 1. + P.w * (r * 2. - 1.) + .34 * (g - .5); c = mix(c, c * vec3(1.12, .96, .80), r * .5); c *= 1. - .82 * k; sRough += .14 * (g - .5); }
  else if (t == 11) { float k = joint(uv.x, P.x, P.x * P.y); c *= mix(1., P.z, k); if (P.w > .5) c *= .8 + .4 * mix(.5, step(.5, fract((uv.y + uTime * 1.3 * sign(vObj.x)) * 3.)), dfade(.33)); }          // the lounge's two walkways run opposite ways
  else if (t == 12) { vec2 q = uv * 1.6; float g = max(joint(q.x, .11, .006), joint(q.y, .11, .006)), d = length(vec2(fract(q.x) - .5, q.y - 1.1)); float ring = 1. - smoothstep(.02, .05, abs(fract(d * 5. - uTime * .08) - .5) * .5), dt = step(.965, h2(floor(q * 14.) + floor(uTime * .4))); sEmit = mix(vec3(.10, .50, 1.), vec3(1., .62, .22), dt) * (.06 + .16 * g + .30 * ring + 1.2 * dt); }
  else if (t == 13) { vec2 q = uv * (uObjScale > .5 ? .9 : 6.); sGrad = .10 * vec2(n2(q + uTime * vec2(.5, .1)) - n2(q + vec2(.12, 0.) + uTime * vec2(.5, .1)), n2(q * 1.3 - uTime * vec2(.12, .4)) - n2(q * 1.3 + vec2(0., .12) - uTime * vec2(.12, .4))) * 4.; }
  else if (t == 14) { float n = fbm3(o * P.x); c *= 1. + P.y * (n - .5) * 2.4; sRough += .15 * (n - .5); }
  else if (t == 15) { vec2 g = uv / P.xy; float k = max(joint(uv.x, P.x, P.z), joint(uv.y, P.y, P.z)); c *= 1. + P.w * (h2(floor(g) + 9.) * 2. - 1.); c *= 1. - .62 * k; sRough += .06 * (h2(floor(g)) - .5); }
  else if (t == 16) { float d = dfade(.02), s = n2(uv * 210.) * d + (1. - d) * .5; c *= .78 + .44 * s; float w = uv.y * .42 + .55 * sin(uv.x * .55 + 1.3 * sin(uv.y * .21)) + .22 * sin(uv.x * 1.31 - uv.y * .37), aa = max(fwidth(w), 1e-4), l = (1. - smoothstep(.030, .030 + aa * 1.5, abs(fract(w) - .5))) * clamp(.06 / aa, 0., 1.); c = mix(c, vec3(.105, .215, .265), l * .60); c *= 1. + P.w * 2. * (h2(floor(uv / P.x)) - .5); }
  else if (t == 18) {          // lit rooms: the view ray is followed into a box behind every pane
    vec2 g = uv / P.xy, i = floor(g), f = g - i, e = fwidth(g) + 1e-4; float fd = 1. - smoothstep(.25, .8, max(e.x, e.y)), ob = floor(vRnd * 30.), a = h2(i + ob), b = h2(i.yx + 31. + ob), k = h2(i + ob + 71.);
    vec2 w = smoothstep(Q.xy - e * .5, Q.xy + e * .5, .5 - abs(f - .5)); float m = mix((1. - 2. * Q.x) * (1. - 2. * Q.y), w.x * w.y, fd);
    vec3 X = dFdx(vWorld), Y = dFdy(vWorld), V = vWorld - cameraPosition; vec2 p = dFdx(uv), q = dFdy(uv); float D = p.x * q.y - p.y * q.x; D = abs(D) < 1e-12 ? 1e-12 : D; vec3 T = (X * q.y - Y * p.y) / D, B = (Y * p.x - X * q.x) / D;
    vec3 r = vec3(dot(V, T) / dot(T, T), dot(V, B) / dot(B, B), abs(dot(V, normalize(cross(T, B)))) / length(T)) + 1e-6, s = vec3(f * P.xy, 0.), l = (vec3(r.x > 0. ? P.x : 0., r.y > 0. ? P.y : 0., P.w) - s) / r; float n = min(l.x, min(l.y, l.z)); vec3 h = (s + r * n) / vec3(P.xy, P.w), L = vec3(.66 - .24 * h.z);
    if (n == l.z) { L = vec3(.50 + .34 * h.y); L *= 1. - .68 * step(h.y, .15 + .20 * k) * step(abs(h.x - .3 - .4 * b), .13 + .17 * a); L *= 1. - .45 * step(abs(h.y - .60), .11) * step(abs(h.x - .82 + .6 * b), .10 + .07 * k); }
    else if (n == l.y) L = r.y > 0. ? vec3(.72 + 1.9 * smoothstep(.17, .11, length((h.xz - .5) * vec2(1., P.w / P.x)))) : vec3(.34, .24, .16) * (.85 + .3 * h2(floor(vec2(h.x * 9., h.z * 2.) + a * 50.)));
    float cw = k < .42 ? .14 + .30 * fract(k * 37.) : 0.; if (min(f.x, 1. - f.x) < cw) L = vec3(.62 + .16 * sin(f.x * 70.));
    vec3 col = fract(a * 91.7) < Q.z ? vec3(.55, .78, 1.) * dot(E.rgb, vec3(.34)) * 1.3 : mix(E.rgb, E.rgb * vec3(1.05, 1.3, 1.9), fract(b * 37.)); sEmit = col * m * mix(vec3(.36 * P.z), L * (.03 + step(a, P.z) * (.30 + pow(b, 1.6))), fd); c = mix(c, vec3(.02, .028, .04), m); sRough = mix(sRough, .05, m);
  }
  else { float s = step(.5, fract((uv.x + uv.y) * 1.1)); c = mix(vec3(.03), c, s); }
  return max(c, 0.);
}
`;

/** Table-driven PBR surface. boxed: reflections come from a parallax-corrected room probe. turns: it stands on the ring. */
export function surfaceMaterial({ boxed = false, scale = 1, gain = 1, side = THREE.FrontSide, cover = false, walk = null, turns = false } = {}) {
  const m = new THREE.MeshStandardMaterial({ color: 0xffffff, side, alphaToCoverage: cover });
  const own = { uObjScale: { value: scale }, uLitGain: { value: gain }, ...(turns ? TURNING : {}) };
  if (boxed) Object.assign(own, { uSetInv: { value: new THREE.Matrix4() }, uSetRot: { value: new THREE.Matrix3() }, uProbe: { value: new THREE.Vector3() }, uBox: { value: new THREE.Vector3(50, 50, 50) }, uEnv: { value: null } });
  if (walk) Object.assign(own, walk, { uPh: { value: 0 }, uAmp: { value: 0 }, uTall: { value: 1 }, uAmb: { value: new THREE.Vector3(.5, .5, .5) } });          // walk: the room's own probe uniforms
  m.userData.u = own;
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, U, own);
    s.vertexShader = VERT_HEAD + s.vertexShader.replace('#include <project_vertex>', '#include <project_vertex>\n' + VERT_BODY);
    if (walk) s.vertexShader = s.vertexShader.replace('void main() {', `${GAIT}\nvoid main() {`).replace('#include <beginnormal_vertex>', '#include <beginnormal_vertex>\nvec3 gp = position; gait(gp, objectNormal);').replace('#include <begin_vertex>', 'vec3 transformed = gp;').replace('vObj = transformed;', 'vObj = position;').replace(/vLit = [^;]+;/, 'vLit = uAmb * (.84 + .28 * normalize(mat3(modelMatrix) * objectNormal).y);');
    let f = FRAG_HEAD + s.fragmentShader;
    if (boxed) f = `#define BOXED\n#define ENV_LOD ${ENV_LOD}\n` + f;
    f = f.replace('#include <map_fragment>', 'diffuseColor = vec4(surface(), 1.); diffuseColor.a = sAlpha;')
      .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = clamp(sRough, .035, 1.);')
      .replace('#include <metalnessmap_fragment>', 'float metalnessFactor = sMetal;')
      .replace('#include <normal_fragment_begin>', 'vec3 normal = normalize(vNormal), nonPerturbedNormal = normal;')          // a leaf is shaded by the crown it belongs to, whichever side you see
      .replace('#include <normal_fragment_maps>', 'if (sGrad != vec2(0.)) normal = normalize(normal + (viewMatrix * vec4(sGrad.x, 0., sGrad.y, 0.)).xyz);')
      .replace('#include <emissivemap_fragment>', 'totalEmissiveRadiance = sEmit;')
      .replace('#include <lights_fragment_maps>', /* glsl */ `
        vec3 litE = vLit * uLitGain; irradiance += litE * PI;
        { vec3 wn = inverseTransformDirection(geometryNormal, viewMatrix); float nl = dot(wn, uSunDir);
          if (sLeaf > .5) irradiance += uSunCol * vec3(.95, 1.05, .55) * sunlight(vWorld, wn) * (.30 + .70 * abs(nl)) * .85;          // light through thin leaves
          if (nl > 0.) { IncidentLight sl; sl.direction = normalize((viewMatrix * vec4(uSunDir, 0.)).xyz); sl.color = uSunCol * sunlight(vWorld, wn); sl.visible = true; RE_Direct(sl, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight); }
          vec3 r = reflect(-geometryViewDir, geometryNormal); r = normalize(mix(r, geometryNormal, material.roughness * material.roughness)); r = inverseTransformDirection(r, viewMatrix);
          float lum = dot(litE, vec3(.3, .59, .11));
          #ifdef BOXED
            for (int i = 0; i < 2; i++) if (uSpark[i].w > 0.) { vec3 d = uSpark[i].xyz - vWorld; float q = dot(d, d), e = max(0., 1. - q / 676.); irradiance += vec3(.67, .83, 1.) * uSpark[i].w * e * e * max(dot(wn, d), 0.) / (sqrt(q) * (q + .2)); }
            vec3 lr = uSetRot * r, lp = (uSetInv * vec4(vWorld, 1.)).xyz; vec3 a = (uBox - lp) / lr, b = (-uBox - lp) / lr, mx = max(a, b); float d = min(min(mx.x, mx.y), mx.z); vec3 q = d > 0. ? lp + lr * d - uProbe : lr;
            vec3 ec = textureLod(uEnv, q, ENV_LOD * material.roughness * (2. - material.roughness)).rgb; radiance += ec * mix(clamp(lum * 1.8 + .18, 0., 1.), 1., smoothstep(.5, .12, material.roughness));
          #else
            radiance += litE * .9 + vec3(.006, .009, .016);
          #endif
        }`);
    s.fragmentShader = f;
  };
  m.customProgramCacheKey = () => `surface-${boxed}-${!!walk}`;
  return m;
}

/** Depth for the sun maps; twig cards keep their gaps, and the ring's slender glazing bars (hull with q.z set) throw nothing. */
export const depthMaterial = () => new THREE.ShaderMaterial({
  side: THREE.DoubleSide, uniforms: { uTable: U.uTable, uLeaf: U.uLeaf },
  vertexShader: 'uniform sampler2D uTable; attribute vec4 aMat; varying vec2 vCard; varying float vRnd; flat varying int vId; void main() { vId = int(aMat.x + .5); vRnd = aMat.y / 255.; vCard = aMat.zw / 255.; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); vec4 Q = texelFetch(uTable, ivec2(vId, 3), 0); if (int(Q.w) == 1 && Q.z > .5) gl_Position = vec4(0., 0., 2., 1.); }',
  fragmentShader: `uniform sampler2D uTable, uLeaf; varying vec2 vCard; varying float vRnd; flat varying int vId; ${CARD} void main() { vec4 P = texelFetch(uTable, ivec2(vId, 2), 0); if (P.y > 2.5 && P.z > .5 && int(floor(texelFetch(uTable, ivec2(vId, 3), 0).w)) == 7 && card(uLeaf, vCard, vRnd).a < .5) discard; gl_FragColor = vec4(1.); }`,
});

/** Thin glazing: tint, room reflection and sun glint, no refraction. */
export function glassMaterial({ boxed = false, turns = false } = {}) {
  const own = { uTint: { value: new THREE.Color(0.72, 0.86, 1.0) }, uEnv: { value: null }, uSetInv: { value: new THREE.Matrix4() }, uSetRot: { value: new THREE.Matrix3() }, uProbe: { value: new THREE.Vector3() }, uBox: { value: new THREE.Vector3(50, 50, 50) }, uHas: { value: boxed ? 1 : 0 } };
  const m = new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: { ...U, ...(turns ? TURNING : {}), ...own },
    vertexShader: /* glsl */ `attribute vec4 aMat; varying vec3 vW, vN; flat varying int vId; void main() { vId = int(aMat.x + .5); vec4 w = modelMatrix * vec4(position, 1.); vW = w.xyz; vN = mat3(modelMatrix) * normal; gl_Position = projectionMatrix * viewMatrix * w; }`,
    fragmentShader: /* glsl */ `
      #include <common>
      ${SUNLIGHT}
      uniform vec3 uTint, uProbe, uBox; uniform samplerCube uEnv; uniform sampler2D uTable; uniform mat4 uSetInv; uniform mat3 uSetRot; uniform float uHas; varying vec3 vW, vN; flat varying int vId;
      void main() {
        vec3 v = normalize(cameraPosition - vW), n = normalize(vN); if (dot(n, v) < 0.) n = -n; float c = clamp(dot(n, v), 0., 1.); vec2 k = texelFetch(uTable, ivec2(vId, 2), 0).xy; float fr = k.x + (1. - k.x) * pow(1. - c, 5.) * .85 * (1. - k.y); vec3 r = reflect(-v, n), e = vec3(.02, .035, .06);
        if (uHas > .5) { vec3 lr = uSetRot * r, lp = (uSetInv * vec4(vW, 1.)).xyz; vec3 mx = max((uBox - lp) / lr, (-uBox - lp) / lr); float d = min(min(mx.x, mx.y), mx.z); vec3 q = d > 0. ? lp + lr * d - uProbe : lr; e = textureLod(uEnv, q, 1.2).rgb; }
        float s = pow(max(dot(r, uSunDir), 0.), 900.) * 60.; if (s > .01) s *= sunlight(vW, uSunDir); vec3 col = min(e, vec3(6.)) * uTint * fr + vec3(1., .94, .86) * s * fr; gl_FragColor = vec4(col, fr * .55 + .012);
      }`,
    blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor,
  });
  m.userData.u = own;
  return m;
}

/** Light drawn on air: holograms (cls a) and exhaust plumes (cls p). */
export function glowMaterial(plume = false) {
  return new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, side: THREE.FrontSide, blending: THREE.AdditiveBlending, uniforms: { uTable: U.uTable, uTime: U.uTime }, defines: plume ? { PLUME: '' } : {},
    vertexShader: /* glsl */ `attribute vec4 aMat; varying vec3 vW, vN; varying vec2 vUv; flat varying int vId; void main() { vId = int(aMat.x + .5); vUv = uv; vec4 w = modelMatrix * vec4(position, 1.); vW = w.xyz; vN = normalize(mat3(modelMatrix) * normal); gl_Position = projectionMatrix * viewMatrix * w; }`,
    fragmentShader: /* glsl */ `uniform sampler2D uTable; uniform float uTime; varying vec3 vW, vN; varying vec2 vUv; flat varying int vId;
      void main() { vec3 e = texelFetch(uTable, ivec2(vId, 1), 0).rgb; float c = abs(dot(normalize(cameraPosition - vW), normalize(vN)));
      #ifdef PLUME
        float ax = pow(clamp(1. - vUv.y, 0., 1.), 2.4); e = mix(e, vec3(.8, .92, 1.) * 14., ax) * pow(c, 2.2) * ax * (.92 + .08 * sin(uTime * 41. + vW.x));
      #else
        e *= .82 + .10 * sin(vW.y * 90. - uTime * 6.) + .08 * sin(uTime * 23. + vW.x);
      #endif
        gl_FragColor = vec4(e, 1.); }`,
  });
}
