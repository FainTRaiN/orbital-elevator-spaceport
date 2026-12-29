/** Trades render resolution against measured GPU time, so walking stays smooth. Inactive where the browser has no GPU timer. */
export class Adaptive {
  constructor(renderer, max, apply) { this.gl = renderer.getContext(); this.ext = this.gl.getExtension('EXT_disjoint_timer_query_webgl2'); this.apply = apply; this.pending = []; this.samples = []; this.wait = 1.5; this.setMax(max); }

  setMax(max) { this.max = max; this.min = max * .58; this.ratio = max; }

  begin() { if (!this.ext || this.pending.length > 4) return; this.q = this.gl.createQuery(); this.gl.beginQuery(this.ext.TIME_ELAPSED_EXT, this.q); }

  end(dt) {
    const { gl, ext } = this; if (!ext) return; if (this.q) { gl.endQuery(ext.TIME_ELAPSED_EXT); this.pending.push(this.q); this.q = null; }
    if (gl.getParameter(ext.GPU_DISJOINT_EXT)) { for (const q of this.pending.splice(0)) gl.deleteQuery(q); this.samples.length = 0; }
    while (this.pending.length && gl.getQueryParameter(this.pending[0], gl.QUERY_RESULT_AVAILABLE)) { const q = this.pending.shift(); this.samples.push(gl.getQueryParameter(q, gl.QUERY_RESULT) / 1e6); gl.deleteQuery(q); }
    this.wait -= dt; if (this.samples.length < 24) return; this.ms = this.samples.splice(0).sort((a, b) => a - b)[17]; if (this.wait > 0 || (this.ms > 11.5 && this.ms < 15.2)) return;
    const n = Math.min(this.max, Math.max(this.min, this.ratio * Math.min(1.12, Math.max(.8, Math.sqrt(13.8 / this.ms))))); if (n === this.ratio || (n !== this.max && n !== this.min && Math.abs(n / this.ratio - 1) < .03)) return; this.ratio = n; this.wait = 1.5; this.apply(n);
  }
}
