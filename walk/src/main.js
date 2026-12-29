import * as THREE from 'three';
import { U } from './surface.js';
import { loadWorld, SunShadows, Probes, Traffic } from './world.js';
import { createSpace } from './space.js';
import { Player } from './player.js';
import { Pod } from './pod.js';
import { Screens } from './screens.js';
import { Extras } from './extras.js';
import { Crowd } from './crowd.js';
import { Sound } from './audio.js';
import { createPost, QUALITY } from './post.js';
import { Adaptive } from './adaptive.js';

const $ = (s) => document.querySelector(s), query = new URLSearchParams(location.search), show = (el, on) => el.classList.toggle('hide', !on), clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const EXPOSURE = { terminal: 1.0, garden: .92, gallery: 1.12, core: .88, hangar: 1.02, lounge: 1.0, ring: .78 };
const q = QUALITY[query.get('quality')] ?? QUALITY.high, canvas = $('#scene');
const renderer = new THREE.WebGLRenderer({ canvas, powerPreference: 'high-performance', antialias: false, stencil: false, depth: false }); renderer.toneMapping = THREE.NoToneMapping; renderer.info.autoReset = false; renderer.shadowMap.enabled = false;
const ratio = () => Number(query.get('pr')) || Math.min(devicePixelRatio, 1.5) * q.pr; renderer.setPixelRatio(ratio()); renderer.setSize(innerWidth, innerHeight);
const near = new THREE.PerspectiveCamera(66, innerWidth / innerHeight, .06, 900), far = new THREE.PerspectiveCamera(66, innerWidth / innerHeight, 2, 1.6e5); near.matrixWorldAutoUpdate = far.matrixWorldAutoUpdate = false; far.matrixAutoUpdate = false;

const sound = new Sound(), app = { started: false, time: 0, menu: false }; let world, space, player, pod, shadows, probes, traffic, screens, extras, crowd, post, adaptive, exposure = 1, card = null, cardT = 0, placeT = 0, hintT = 0;

const room = () => (pod.ride ? pod.ride.to : player.set?.key);
function sync() { far.fov = near.fov; far.aspect = near.aspect; far.updateProjectionMatrix(); for (const k of ['matrix', 'matrixWorld', 'matrixWorldInverse']) far[k].copy(near[k]); far.position.copy(near.position); far.quaternion.copy(near.quaternion); }

/** Light a room for the first time, or again after the sun has moved over it. */
function light(k) { const s = world.sets[k], v = s.group.visible; s.group.visible = true; world.open(); world.inside.updateMatrixWorld(true); shadows.room(s); if (!s.lit) { const p = world.pod.visible; world.pod.visible = false; probes.capture(world, s); world.pod.visible = p; } s.group.visible = v; world.open(); }

function enter(k, quiet) { light(k); extras.enter(k); sound.enter(k); if (!quiet) { $('#place h2').textContent = world.sets[k].title; $('#place span').textContent = world.sets[k].sub; } }
function announcePlace() { show($('#place'), true); placeT = 5.5; }

function stand(k, at = 'spawn', dock = true) { for (const s of Object.values(world.sets)) s.group.visible = s.key === k; const s = world.sets[k], [x, y, h, p] = s[at]; world.inside.updateMatrixWorld(true); player.extra = []; player.place(s, s.group, x, y, h, p); if (dock) pod.dockAt(k); world.outside.visible = true; enter(k); }

async function jump(k) { if (app.busy) return; app.busy = true; const f = $('#fade'); f.style.opacity = 1; await new Promise((r) => setTimeout(r, 620)); pod.ride = null; pod.tube.visible = false; stand(k, k === 'terminal' ? 'start' : 'spawn'); f.style.opacity = 0; announcePlace(); app.busy = false; }

function menu(open) {
  if (open === app.menu || (open && (!app.started || app.busy))) return; app.menu = open; show($('#map'), open); if (!open) { player.lock(); canvas.focus(); return; }
  document.exitPointerLock?.(); const inPod = pod.inside && !pod.ride; $('#map h2').textContent = inPod ? '캡슐 행선지' : '빠른 이동'; $('#map .s').textContent = inPod ? '번호 키를 누르거나 골라 주세요. 창밖 풍경을 보며 이동합니다.' : '번호 키를 누르거나 고르면 바로 그곳으로 갑니다.'; const L = $('#list'); L.replaceChildren();
  world.order.forEach((k, i) => { const s = world.sets[k], b = document.createElement('button'), here = k === player.set?.key || (inPod && k === pod.at); b.disabled = here && inPod; b.innerHTML = `<i>${i + 1}</i><span><strong></strong><small></small></span><em>${here ? '현재 위치' : ''}</em>`; b.querySelector('strong').textContent = s.title; b.querySelector('small').textContent = s.sub; b.onclick = () => pick(i); L.append(b); }); L.querySelector('button:not(:disabled)')?.focus({ preventScroll: true });
}
function pick(i) { const k = world.order[i]; if (!k || !app.menu) return; const inPod = pod.inside && !pod.ride; if (inPod && k === pod.at) return; menu(false); sound.play('ui'); inPod ? pod.go(k) : jump(k); }
function use() { if (pod.ride) return; if (pod.inside && pod.open > .5) menu(true); }

addEventListener('keydown', (e) => {
  if (!app.started || e.repeat || e.ctrlKey || e.altKey || e.metaKey) return; const n = /^(Digit|Numpad)([1-9])$/.exec(e.code);
  if (n && app.menu) pick(Number(n[2]) - 1); else if (e.code === 'KeyE') app.menu ? menu(false) : use(); else if (e.code === 'KeyM') menu(!app.menu); else if (e.code === 'Escape' && app.menu) menu(false); else if (e.code === 'KeyN') hint(sound.toggle() ? '소리를 켰습니다' : '소리를 껐습니다'); else if (e.code === 'Space' && pod.ride) { e.preventDefault(); pod.skip(); } else if (e.code === 'KeyF') document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen?.();
});
$('#ask').onclick = use; $('#map').addEventListener('pointerdown', (e) => { if (e.target === $('#map')) menu(false); });
document.addEventListener('pointerlockchange', () => { if (app.started && !document.pointerLockElement && !app.menu) hint('화면을 클릭하면 마우스로 다시 둘러볼 수 있습니다', 6); });
function hint(t, s = 3) { $('#hint').textContent = t; show($('#hint'), true); hintT = s; }

function interface_(dt) {
  if (placeT > 0 && (placeT -= dt) <= 0) show($('#place'), false); if (hintT > 0 && (hintT -= dt) <= 0) show($('#hint'), false); const ask = $('#ask'); let t = '';
  if (app.started && !app.menu && !app.busy) { if (pod.ride) { if (pod.ride.phase !== 'shut' && !(pod.ride.phase === 'in' && pod.ride.t > pod.ride.c * .7)) t = ['Space', `${world.sets[pod.ride.to].title}까지 건너뛰기`]; } else if (pod.inside && pod.open > .5) t = ['E', '행선지 고르기']; } show(ask, !!t); if (t) { ask.querySelector('kbd').textContent = t[0]; ask.querySelector('span').textContent = t[1]; }
  let c = null; if (app.started && !pod.ride && !pod.inside && player.set) for (const i of player.set.info) if (Math.hypot(player.x - i.x, player.y - i.y) < i.r) c = i; if (c !== card) { if (c) { $('#card h3').textContent = c.t; $('#card p').textContent = c.d; } card = c; cardT = 9; show($('#card'), !!c); } else if (c && cardT > 0 && (cardT -= dt) <= 0) show($('#card'), false);
}

function update(dt) {
  app.time += dt; U.uTime.value = app.time; traffic.update(dt); world.station.updateMatrixWorld(true); world.inside.updateMatrixWorld(true); pod.update(dt); world.open(); crowd.update(dt, room()); player.update(dt, app.menu || app.busy); world.sets.ring.group.visible && Probes.follow(world.sets.ring); shadows.update(dt, !!pod.ride); extras.update(dt, app.time, player); screens.update(app.time); sound.update(dt);
  const k = room(); if (k) { exposure += ((EXPOSURE[k] ?? 1) - exposure) * (1 - Math.exp(-dt * 2)); } post.exposure.value = exposure; interface_(dt);
}
function render() { sync(); renderer.info.reset(); post.composer.render(); }
function resize() { if (innerWidth < 32 || innerHeight < 32) return; near.aspect = innerWidth / innerHeight; near.fov = near.aspect < 1.2 ? 80 : 66; near.updateProjectionMatrix(); adaptive.setMax(ratio()); setResolution(ratio()); }
function setResolution(r) { renderer.setPixelRatio(r); renderer.setSize(innerWidth, innerHeight); post.composer.setSize(innerWidth, innerHeight); space.setPixelRatio(r, innerHeight); }

function begin() {
  if (app.started) return; app.started = true; sound.start(); show($('#title'), false); show($('#dot'), true); const f = $('#fade'); f.style.opacity = 1; player.lock(); canvas.focus();
  setTimeout(() => { player.active = true; stand('terminal'); extras.arrive(); f.style.opacity = 0; setTimeout(() => { announcePlace(); sound.play('door'); hint('W A S D로 걷고, 마우스로 둘러보세요. Shift를 누르면 달립니다', 9); }, 1500); setTimeout(() => sound.announce('승강차 공일이 제일 우주공항에 도착했습니다. 앞쪽 문으로 내려 주십시오.'), 900); }, 900);
}

async function start() {
  const bar = $('#bar i'); world = await loadWorld((p) => { bar.style.width = `${p * 82}%`; }, q); space = await createSpace(world.js); world.outside.add(space.group); bar.style.width = '88%';
  player = new Player(near, canvas, (n, a) => n === 'step' && sound.step(a)); shadows = new SunShadows(renderer, world, q.shadow); probes = new Probes(renderer); traffic = new Traffic(world); screens = new Screens(world, renderer); extras = new Extras(world, player, sound); crowd = new Crowd(world, player);
  pod = new Pod(world, player, { sound: (n) => sound.play(n), enter: (k) => enter(k), arrive: () => announcePlace() }); post = createPost(renderer, world.outside, far, world.inside, near, q); adaptive = new Adaptive(renderer, ratio(), setResolution);
  world.outside.updateMatrixWorld(true); world.inside.updateMatrixWorld(true); shadows.station(); bar.style.width = '91%'; renderer.setRenderTarget(probes.face); await Promise.all([screens.ready, renderer.compileAsync(world.outside, far), renderer.compileAsync(world.inside, near)]); renderer.setRenderTarget(null); bar.style.width = '96%'; stand('terminal', 'start'); resize(); addEventListener('resize', resize); update(0); render(); bar.style.width = '100%';
  if (!query.has('freeze')) { let last = performance.now(); renderer.setAnimationLoop((now) => { const dt = clamp((now - last) / 1000, 0, .1); last = now; if (innerWidth < 32) return; if (!app.started) { player.ly = .5 * Math.sin(app.time * .05); player.lp = .10 + .05 * Math.sin(app.time * .037); } adaptive.begin(); update(dt); render(); adaptive.end(dt); }); }
  $('#fade').style.opacity = 0; const go = $('#go'); go.disabled = false; go.textContent = '역에 들어가기'; $('#bar').style.visibility = 'hidden'; go.onclick = begin; if (query.has('auto')) begin();
}

window.__walk = {
  ready: start(), app, renderer, THREE,
  view(k, x, y, deg, pitch = 0, eye) { if (player.set?.key !== k || !world.sets[k].group.visible) stand(k); exposure = EXPOSURE[k] ?? 1; player.place(world.sets[k], world.sets[k].group, x, y, deg * Math.PI / 180, pitch * Math.PI / 180); update(0); if (eye !== undefined) { player.eye = eye; player.apply(); } render(); },
  step(s, fps = 30) { for (let t = 0; t < s; t += 1 / fps) update(1 / fps); render(); },
  state() { return { set: player.set?.key ?? 'pod', x: +player.x.toFixed(2), y: +player.y.toFixed(2), eye: player.eye, pod: pod.at, ride: pod.ride && { phase: pod.ride.phase, t: pod.ride.t }, open: pod.open, inside: pod.inside }; },
  go(k) { pod.go(k); }, jump, player: () => player, pod: () => pod, world: () => world, crowd: () => crowd, shadows: () => shadows, post: () => post, capture() { render(); return canvas.toDataURL('image/jpeg', .93); },
  perf(n = 60) { const gl = renderer.getContext(), px = new Uint8Array(4), sync_ = () => gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px); for (let i = 0; i < 4; i++) { update(1 / 60); render(); } sync_(); const t = performance.now(); for (let i = 0; i < n; i++) { update(1 / 60); render(); } sync_(); return (performance.now() - t) / n; },
  info() { const gl = renderer.getContext(), e = gl.getExtension('WEBGL_debug_renderer_info'), i = renderer.info; return { gpu: e && gl.getParameter(e.UNMASKED_RENDERER_WEBGL), calls: i.render.calls, tris: i.render.triangles, geometries: i.memory.geometries, programs: i.programs.length, size: renderer.getDrawingBufferSize(new THREE.Vector2()).toArray(), ms: adaptive?.ms, pr: renderer.getPixelRatio() }; },
};
window.__walk.ready.catch((e) => { console.error(e); $('#go').textContent = '역을 불러오지 못했습니다'; });
