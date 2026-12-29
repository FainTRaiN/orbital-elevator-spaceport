import * as THREE from 'three';
import { EffectComposer, RenderPass, EffectPass, Effect, BloomEffect, ToneMappingEffect, ToneMappingMode, SMAAEffect } from 'postprocessing';
import { N8AOPostPass } from 'n8ao';

class GradeEffect extends Effect {
  constructor() {
    super('GradeEffect', 'uniform float uExposure; void mainImage(const in vec4 i, const in vec2 uv, out vec4 o) { vec2 q = uv - .5; float v = 1. - smoothstep(.40, 1., length(q * vec2(1., .84))) * .34; vec3 c = i.rgb; c = (c.r + c.g + c.b) < 1e6 ? c : vec3(0.); o = vec4(max(c, 0.) * uExposure * v, i.a); }', { uniforms: new Map([['uExposure', new THREE.Uniform(1)]]) });
  }
}

/** Display-referred finish: a touch of contrast, and grain that hides banding in the dark sky. */
class FinishEffect extends Effect {
  constructor() {
    super('FinishEffect', `uniform float uSeed, uFade; float fh(vec2 p) { vec3 a = fract(vec3(p.xyx) * .1031); a += dot(a, a.yzx + 33.33); return fract((a.x + a.y) * a.z); }
      void mainImage(const in vec4 i, const in vec2 uv, out vec4 o) { vec3 c = i.rgb; float l = dot(c, vec3(.2126, .7152, .0722)); c = max(mix(vec3(l), c, 1.14), 0.); c = mix(c, c * c * (3. - 2. * c), .30); float g = fh(gl_FragCoord.xy + uSeed) + fh(gl_FragCoord.xy + uSeed + 17.) - 1.; c += g * .0065 * (1. - .6 * l); o = vec4(c * uFade, i.a); }`, { uniforms: new Map([['uSeed', new THREE.Uniform(0)], ['uFade', new THREE.Uniform(1)]]) });
  }

  update() { this.uniforms.get('uSeed').value = (this.uniforms.get('uSeed').value + 13.7) % 997; }
}

export const QUALITY = { low: { pr: .72, msaa: 0, ao: false, shadow: 2048 }, medium: { pr: 1, msaa: 2, ao: false, shadow: 4096 }, high: { pr: 1, msaa: 4, ao: true, shadow: 4096 } };

export function createPost(renderer, outside, far, inside, near, q) {
  const composer = new EffectComposer(renderer, { frameBufferType: THREE.HalfFloatType, multisampling: q.msaa }); composer.addPass(new RenderPass(outside, far));
  const room = new RenderPass(inside, near); room.clearPass.setClearFlags(false, true, false); composer.addPass(room);
  if (q.ao) {
    const s = renderer.getDrawingBufferSize(new THREE.Vector2()), ao = new N8AOPostPass(inside, near, s.x, s.y); Object.assign(ao.configuration, { aoRadius: 1.1, distanceFalloff: .7, intensity: 2.3, gammaCorrection: false, aoSamples: 12, denoiseSamples: 6, denoiseRadius: 9, halfRes: true, depthAwareUpsampling: true }); ao.configuration.transparencyAware = false; ao.autoDetectTransparency = false; composer.addPass(ao);
  }
  const bloom = new BloomEffect({ mipmapBlur: true, intensity: .55, luminanceThreshold: 1.0, luminanceSmoothing: .5, radius: .72, levels: 7 }), grade = new GradeEffect(), finish = new FinishEffect();
  composer.addPass(new EffectPass(near, bloom, grade, new ToneMappingEffect({ mode: ToneMappingMode.AGX }), finish)); if (!q.msaa) composer.addPass(new EffectPass(near, new SMAAEffect()));
  return { composer, exposure: grade.uniforms.get('uExposure'), fade: finish.uniforms.get('uFade'), bloom };
}
