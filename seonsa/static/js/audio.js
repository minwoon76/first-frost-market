"use strict";
// ── 소리 (전부 즉석 합성) ─────────────────────────
const Snd = {
  ac: null, master: null, noiseBuf: null, fireGain: null, nightGain: null,
  // 주소 뒤 ?mute=1 이면 소리를 아예 켜지 않는다 (자동 시험용). 게임 안 "소리" 버튼은 끄고 켜기.
  muted: (() => { try { return /[?&]mute=1/.test(location.search) || localStorage.getItem("seonsa.mute") === "1"; } catch (e) { return false; } })(),
  hardMute: /[?&]mute=1/.test(location.search),
  setMuted(m) {
    this.muted = m; try { localStorage.setItem("seonsa.mute", m ? "1" : "0"); } catch (e) { /* 무시 */ }
    if (this.master) this.master.gain.value = m ? 0 : 0.7;
    if (!m) this.init();
  },
  init() {
    if (this.ac || this.hardMute) return;
    try {
      this.ac = new (window.AudioContext || window.webkitAudioContext)();
    } catch (e) { return; }
    const ac = this.ac;
    this.master = ac.createGain(); this.master.gain.value = this.muted ? 0 : 0.7; this.master.connect(ac.destination);
    const len = ac.sampleRate * 2;
    this.noiseBuf = ac.createBuffer(1, len, ac.sampleRate);
    const d = this.noiseBuf.getChannelData(0);
    for (let i = 0; i < len; i++) d[i] = Math.random() * 2 - 1;
    // 강물·바람 바탕 소리
    const n = this.noise(true); const f = ac.createBiquadFilter(); f.type = "lowpass"; f.frequency.value = 500;
    this.ambGain = ac.createGain(); this.ambGain.gain.value = 0.05; n.connect(f).connect(this.ambGain).connect(this.master); n.start();
    // 모닥불 타닥 소리
    const n2 = this.noise(true); const f2 = ac.createBiquadFilter(); f2.type = "bandpass"; f2.frequency.value = 1800; f2.Q.value = 0.6;
    this.fireGain = ac.createGain(); this.fireGain.gain.value = 0; n2.connect(f2).connect(this.fireGain).connect(this.master); n2.start();
  },
  noise(loop) { const s = this.ac.createBufferSource(); s.buffer = this.noiseBuf; s.loop = !!loop; return s; },
  env(g, t, a, peak, dcy) { g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(peak, t + a); g.gain.exponentialRampToValueAtTime(0.0001, t + a + dcy); },
  play(kind, vol = 1) {
    if (!this.ac) return;
    const ac = this.ac, t = ac.currentTime;
    const out = ac.createGain(); out.gain.value = vol; out.connect(this.master);
    if (kind === "growl" || kind === "growl_far" || kind === "roar") {
      const far = kind === "growl_far";
      const o = ac.createOscillator(); o.type = "sawtooth";
      o.frequency.setValueAtTime(kind === "roar" ? 120 : 70, t);
      o.frequency.linearRampToValueAtTime(kind === "roar" ? 70 : 52, t + 1.4);
      const lfo = ac.createOscillator(); lfo.frequency.value = 18; const lg = ac.createGain(); lg.gain.value = 18;
      lfo.connect(lg).connect(o.frequency);
      const flt = ac.createBiquadFilter(); flt.type = "lowpass"; flt.frequency.value = far ? 260 : 600;
      const g = ac.createGain(); this.env(g, t, 0.25, far ? 0.25 : kind === "roar" ? 1.0 : 0.6, 1.4);
      o.connect(flt).connect(g).connect(out); o.start(t); lfo.start(t); o.stop(t + 2); lfo.stop(t + 2);
      const n = this.noise(); const nf = ac.createBiquadFilter(); nf.type = "lowpass"; nf.frequency.value = 400;
      const ng = ac.createGain(); this.env(ng, t, 0.2, far ? 0.1 : 0.4, 1.3); n.connect(nf).connect(ng).connect(out); n.start(t); n.stop(t + 2);
    } else if (kind === "heart") { // 두근: 낮은 두 박
      for (const [dt, v] of [[0, 1], [0.16, 0.7]]) {
        const o = ac.createOscillator(); o.type = "sine"; o.frequency.setValueAtTime(62, t + dt); o.frequency.exponentialRampToValueAtTime(38, t + dt + 0.18);
        const g = ac.createGain(); this.env(g, t + dt, 0.01, 0.9 * v, 0.2); o.connect(g).connect(out); o.start(t + dt); o.stop(t + dt + 0.3);
      }
    } else if (kind === "train") {
      for (const fr of [2300, 3100, 1700]) {
        const o = ac.createOscillator(); o.type = "square"; o.frequency.setValueAtTime(fr, t); o.frequency.linearRampToValueAtTime(fr * 0.8, t + 1.6);
        const g = ac.createGain(); this.env(g, t, 0.05, 0.05, 1.8); o.connect(g).connect(out); o.start(t); o.stop(t + 2);
      }
      const n = this.noise(); const g = ac.createGain(); this.env(g, t + 1.4, 0.02, 0.9, 1.6);
      const f = ac.createBiquadFilter(); f.type = "lowpass"; f.frequency.value = 700; n.connect(f).connect(g).connect(out); n.start(t); n.stop(t + 4);
    } else if (kind === "whistle") {
      const o = ac.createOscillator(); o.frequency.value = 2900; const g = ac.createGain(); this.env(g, t, 0.02, 0.35, 0.7);
      const lfo = ac.createOscillator(); lfo.frequency.value = 30; const lg = ac.createGain(); lg.gain.value = 60; lfo.connect(lg).connect(o.frequency);
      o.connect(g).connect(out); o.start(t); lfo.start(t); o.stop(t + 0.9); lfo.stop(t + 0.9);
    } else if (kind === "pick") {
      const o = ac.createOscillator(); o.type = "triangle"; o.frequency.setValueAtTime(520, t); o.frequency.exponentialRampToValueAtTime(880, t + 0.08);
      const g = ac.createGain(); this.env(g, t, 0.005, 0.12, 0.12); o.connect(g).connect(out); o.start(t); o.stop(t + 0.2);
    } else if (kind === "spark" || kind === "ignite") {
      const n = this.noise(); const f = ac.createBiquadFilter(); f.type = "highpass"; f.frequency.value = 3000;
      const g = ac.createGain(); this.env(g, t, 0.003, kind === "ignite" ? 0.5 : 0.3, kind === "ignite" ? 1.2 : 0.08);
      n.connect(f).connect(g).connect(out); n.start(t); n.stop(t + 1.5);
    } else if (kind === "hit" || kind === "scream") {
      const o = ac.createOscillator(); o.type = "sawtooth"; o.frequency.setValueAtTime(kind === "scream" ? 900 : 300, t);
      o.frequency.exponentialRampToValueAtTime(kind === "scream" ? 300 : 80, t + 0.6);
      const g = ac.createGain(); this.env(g, t, 0.01, 0.3, 0.6); o.connect(g).connect(out); o.start(t); o.stop(t + 0.8);
    } else if (kind === "dusk" || kind === "dawn") {
      const notes = kind === "dawn" ? [392, 494, 587, 784] : [440, 392, 330, 262];
      notes.forEach((fr, i) => {
        const o = ac.createOscillator(); o.type = "sine"; o.frequency.value = fr; const g = ac.createGain();
        this.env(g, t + i * 0.35, 0.05, 0.12, 1.2); o.connect(g).connect(out); o.start(t + i * 0.35); o.stop(t + i * 0.35 + 1.5);
      });
    } else if (kind === "chirp") {
      const o = ac.createOscillator(); o.type = "sine"; const base = 3500 + Math.random() * 1500;
      o.frequency.setValueAtTime(base, t); o.frequency.exponentialRampToValueAtTime(base * 1.3, t + 0.06);
      const g = ac.createGain(); this.env(g, t, 0.005, 0.03, 0.07); o.connect(g).connect(out); o.start(t); o.stop(t + 0.12);
    } else if (kind === "cricket") {
      for (let i = 0; i < 3; i++) {
        const o = ac.createOscillator(); o.type = "square"; o.frequency.value = 4400;
        const g = ac.createGain(); this.env(g, t + i * 0.07, 0.005, 0.012, 0.04); o.connect(g).connect(out); o.start(t + i * 0.07); o.stop(t + i * 0.07 + 0.06);
      }
    }
  },
};

