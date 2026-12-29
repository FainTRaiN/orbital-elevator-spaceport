import * as THREE from 'three';

const SIZE = { board: [1664, 536], gates: [1664, 416], film: [1408, 600], car: [1200, 408], scale: [1920, 612], hangar: [1200, 480], core: [900, 396] }, EVERY = { board: .5, gates: .5, car: .5, scale: .2, hangar: .2, film: .1, core: .1 };          // seconds between redraws
const ROWS = 96;

/** Live displays, redrawn a few times a second and only while their room is shown. A worker draws them. Each has two textures: one is looked at while the other takes the new picture, a strip per frame, because uploading it whole drops frames. */
export class Screens {
  constructor(world, renderer) {
    this.r = renderer; this.list = []; this.busy = null; this.worker = new Worker(new URL('./screens.worker.js', import.meta.url), { type: 'module' });
    for (const s of Object.values(world.sets)) for (const d of s.screens) {
      const [w, h] = SIZE[d.kind], tx = [0, 1].map(() => { const x = Object.assign(new THREE.DataTexture(null, w, h), { colorSpace: THREE.SRGBColorSpace, anisotropy: 8, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter, generateMipmaps: true }); x.repeat.y = -1; x.offset.y = 1; return x; });
      const m = new THREE.Mesh(new THREE.PlaneGeometry(d.w, d.h), new THREE.MeshBasicMaterial({ map: tx[0], color: new THREE.Color(1.5, 1.5, 1.5) })); m.position.set(d.x, d.z, -d.y); m.rotation.y = d.yaw; s.group.add(m); this.list.push({ s, w, h, m, tx, kind: d.kind, strip: new THREE.DataTexture(null, w, ROWS), px: null, next: 0, row: 0 });
    }
    /** Every display has its first picture, so reflections captured from now on show it. */
    this.ready = new Promise((done) => {
      let left = this.list.length; this.worker.onerror = (e) => { console.error('screens', e.message); done(); };          // dark displays are no reason to keep the station shut
      this.worker.onmessage = ({ data: { id, px } }) => { const q = this.list[id]; if (left) { for (const x of q.tx) { x.image = { data: px, width: q.w, height: q.h }; x.needsUpdate = true; renderer.initTexture(x); } if (!--left) done(); } else { q.px = px; q.row = 0; } };
    });
    this.list.forEach((q) => this.ask(q, 3));          // three seconds in, the film has faded up
  }

  ask(q, t) { this.worker.postMessage({ id: this.list.indexOf(q), kind: q.kind, w: q.w, h: q.h, t }); }

  update(t) {
    const q = this.busy; if (!q) { for (const o of this.list) if (o.s.group.visible && t >= o.next && (!this.busy || o.next < this.busy.next)) this.busy = o; if (this.busy) this.ask(this.busy, t); return; }
    if (!q.px) return; const { w, h, tx } = q, n = Math.min(ROWS, h - q.row); q.strip.image = { data: q.px.subarray(q.row * w * 4, (q.row + n) * w * 4), width: w, height: n }; tx[1].generateMipmaps = q.row + n === h; this.r.copyTextureToTexture(q.strip, tx[1], null, new THREE.Vector2(0, q.row)); q.row += n;
    if (q.row === h) { q.px = null; q.next = t + EVERY[q.kind]; tx.reverse(); q.m.material.map = tx[0]; this.busy = null; }
  }
}
