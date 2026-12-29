/** Everything heard is synthesised: ventilation, room tone, steps, pod, chimes and spoken announcements. */
const TONE = { terminal: [.55, .30, 0, 0], garden: [.22, .06, .85, 0], gallery: [.42, .14, 0, .12], core: [.30, 0, 0, .95], hangar: [.95, .08, 0, 0], lounge: [.50, .32, 0, 0], ring: [.20, .22, .30, 0] };       // air, voices, water, core hum
const SAY = {
  terminal: ['안내 말씀 드립니다. 메리디안호가 여객 부두 이 일번 탑승구에서 탑승을 시작했습니다.', '제일 우주공항에 오신 것을 환영합니다. 지구 전망창은 도착 홀 앞쪽에 있습니다.'],
  lounge: ['달 게이트웨이로 가는 메리디안호 승객께서는 이 일번 탑승구로 와 주시기 바랍니다.', '화성 궤도로 가는 오로라호는 정시에 출발합니다.'],
};

export class Sound {
  constructor() { this.on = true; this.ctx = null; this.next = 0; this.k = 0; }

  start() {
    if (this.ctx) return; const C = window.AudioContext || window.webkitAudioContext; if (!C) return; const c = (this.ctx = new C()), out = (this.out = c.createGain()); out.gain.value = .0; out.connect(c.destination); out.gain.linearRampToValueAtTime(this.on ? .8 : 0, c.currentTime + 2.5);
    const len = c.sampleRate * 4, b = (this.noise = c.createBuffer(1, len, c.sampleRate)), d = b.getChannelData(0); let l = 0; for (let i = 0; i < len; i++) { const w = Math.random() * 2 - 1; l = .985 * l + .015 * w; d[i] = w * .35 + l * 4; }
    const rv = (this.rev = c.createConvolver()), ir = c.createBuffer(2, c.sampleRate * 2.6, c.sampleRate); for (let ch = 0; ch < 2; ch++) { const q = ir.getChannelData(ch); for (let i = 0; i < q.length; i++) q[i] = (Math.random() * 2 - 1) * Math.pow(1 - i / q.length, 3.2); } rv.buffer = ir; const rg = c.createGain(); rg.gain.value = .22; rv.connect(rg).connect(out);
    const bed = (type, f, q, g) => { const s = c.createBufferSource(); s.buffer = b; s.loop = true; const n = c.createBiquadFilter(); n.type = type; n.frequency.value = f; n.Q.value = q; const v = c.createGain(); v.gain.value = 0; s.connect(n).connect(v).connect(out); s.start(0, Math.random() * 3); return { v, n, g }; };
    this.air = bed('lowpass', 210, .4, .085); this.voice = bed('bandpass', 420, 1.1, .055); this.water = bed('bandpass', 1500, .5, .042); const lfo = c.createOscillator(), lg = c.createGain(); lfo.frequency.value = .23; lg.gain.value = 130; lfo.connect(lg).connect(this.voice.n.frequency); lfo.start();
    this.hum = c.createGain(); this.hum.gain.value = 0; this.hum.connect(out); this.hum.connect(rv); for (const [f, g] of [[55, .05], [82.6, .032], [110.4, .028], [164.9, .016], [220.6, .010]]) { const o = c.createOscillator(), v = c.createGain(); o.type = 'sine'; o.frequency.value = f; v.gain.value = g; const w = c.createOscillator(), wg = c.createGain(); w.frequency.value = .05 + f * .0007; wg.gain.value = g * .6; w.connect(wg).connect(v.gain); w.start(); o.connect(v).connect(this.hum); o.start(); }
    if (this.room) this.enter(this.room);
  }

  enter(k) { this.room = k; const c = this.ctx; if (!c) return; const t = TONE[k] ?? [.3, 0, 0, 0], at = c.currentTime + 1.6; [this.air, this.voice, this.water].forEach((b, i) => b.v.gain.linearRampToValueAtTime(b.g * t[i], at)); this.hum.gain.linearRampToValueAtTime(t[3], at); this.next = 14; }

  burst(f, q, g, dur, type = 'bandpass', wet = .5, to) { const c = this.ctx; if (!c || !this.on) return; const s = c.createBufferSource(), n = c.createBiquadFilter(), v = c.createGain(), t = c.currentTime; s.buffer = this.noise; n.type = type; n.frequency.setValueAtTime(f, t); if (to) n.frequency.exponentialRampToValueAtTime(to, t + dur); n.Q.value = q; v.gain.setValueAtTime(0, t); v.gain.linearRampToValueAtTime(g, t + Math.min(.02, dur * .3)); v.gain.exponentialRampToValueAtTime(.0001, t + dur); s.connect(n).connect(v); v.connect(this.out); const w = c.createGain(); w.gain.value = wet; v.connect(w).connect(this.rev); s.start(t, Math.random() * 3, dur + .05); }

  tone(f, at, dur, g) { const c = this.ctx, t = c.currentTime + at; for (const [m, k] of [[1, 1], [2.01, .3], [3.02, .12]]) { const o = c.createOscillator(), v = c.createGain(); o.frequency.value = f * m; v.gain.setValueAtTime(0, t); v.gain.linearRampToValueAtTime(g * k, t + .012); v.gain.exponentialRampToValueAtTime(.0001, t + dur); o.connect(v); v.connect(this.out); v.connect(this.rev); o.start(t); o.stop(t + dur + .05); } }

  step(run) { const soft = this.room === 'garden' || this.room === 'lounge'; this.burst(soft ? 240 : 520 + Math.random() * 160, .9, run ? .20 : .11, .10, 'lowpass', soft ? .1 : .55); if (!soft) this.burst(2300 + Math.random() * 500, 1.6, .018, .05); }

  play(n) { if (!this.ctx || !this.on) return; if (n === 'door') this.burst(900, .8, .10, .75, 'bandpass', .6, 260); else if (n === 'pod') { this.burst(120, .7, .55, 3.2, 'lowpass', .7, 900); this.tone(392, 0, .9, .05); this.tone(587, .14, 1.1, .05); } else if (n === 'arrive') { this.tone(587, 0, 1.1, .06); this.tone(784, .16, 1.3, .06); this.burst(700, .7, .16, 1.4, 'lowpass', .7, 140); } else if (n === 'ui') this.tone(880, 0, .16, .03); else if (n === 'spark') { this.burst(4200, .6, .035, .22, 'highpass', .9); this.burst(1700, 3, .04, .3, 'bandpass', 1); } }

  announce(text) {
    if (!this.ctx || !this.on) return; [523, 659, 784, 1047].forEach((f, i) => this.tone(f, i * .24, 1.5, .045)); const S = window.speechSynthesis; if (!S) return; const v = S.getVoices().find((q) => q.lang?.startsWith('ko')); if (!v) return; setTimeout(() => { if (!this.on) return; const u = new SpeechSynthesisUtterance(text); u.voice = v; u.lang = 'ko-KR'; u.volume = .5; u.rate = .95; S.speak(u); }, 1500);
  }

  toggle() { this.on = !this.on; if (this.ctx) this.out.gain.linearRampToValueAtTime(this.on ? .8 : 0, this.ctx.currentTime + .3); if (!this.on) window.speechSynthesis?.cancel(); return this.on; }

  update(dt) { if (!this.ctx) return; this.next -= dt; if (this.next > 0) return; this.next = 55 + Math.random() * 30; const L = SAY[this.room]; if (L) this.announce(L[this.k++ % L.length]); if (this.room === 'garden' || this.room === 'ring') { this.next = 2.5 + Math.random() * 7; const f = 2300 + Math.random() * 1500; for (let i = 0, n = 2 + Math.floor(Math.random() * 4); i < n; i++) this.tone(f * (1 + .06 * (i % 2)), i * .11, .09, .010); } }
}
