"use strict";
// ── 소리 ─────────────────────────
// 2026-12-16 사장님 "소리가 다 이상하다" → 실제 녹음(CC0, static/sound/SOURCES.md)을 먼저 쓰고, 녹음이 없는 것만 즉석 합성.
// 녹음은 static/sound/sounds.json 의 이름(kind)별로 여러 개: 칠 때마다 하나를 골라 높낮이를 살짝 바꿔 같은 소리가 덜 반복되게.
// 길: 효과음(sfx)·바탕(amb)·음악(mus) → 합침(bus) → 눌러 고르기(comp) → 스피커
// 울림(rev)은 음악과 효과음이 조금씩 나눠 쓴다.
// 주소 뒤 ?mute=1 이면 소리를 아예 켜지 않는다 (자동 시험용). 메뉴의 소리·음악 버튼은 끄고 켜기.
const Snd = {
  ac: null, master: null, noiseBuf: null, fireGain: null, ambGain: null,
  muted: (() => { try { return /[?&]mute=1/.test(location.search) || localStorage.getItem("seonsa.mute") === "1"; } catch (e) { return false; } })(),
  musicOn: (() => { try { return localStorage.getItem("seonsa.music") !== "0"; } catch (e) { return true; } })(),
  hardMute: /[?&]mute=1/.test(location.search),
  VOL: { master: 0.85, sfx: 0.9, amb: 0.8, mus: 0.45 },
  setMuted(m) {
    this.muted = m; try { localStorage.setItem("seonsa.mute", m ? "1" : "0"); } catch (e) { /* 무시 */ }
    if (this.master) this.master.gain.setTargetAtTime(m ? 0 : this.VOL.master, this.ac.currentTime, 0.05);
    if (!m) { this.init(); this.resume(); }
  },
  setMusic(on) {
    this.musicOn = on; try { localStorage.setItem("seonsa.music", on ? "1" : "0"); } catch (e) { /* 무시 */ }
    if (this.mus) this.mus.gain.setTargetAtTime(on ? this.VOL.mus : 0, this.ac.currentTime, 0.4);
  },
  resume() { if (this.ac && this.ac.state === "suspended") this.ac.resume().catch(() => {}); },
  init() {
    if (this.ac || this.hardMute) return;
    try { this.ac = new (window.AudioContext || window.webkitAudioContext)({ latencyHint: "interactive" }); } catch (e) { return; }
    const ac = this.ac;
    const comp = ac.createDynamicsCompressor();
    comp.threshold.value = -16; comp.knee.value = 10; comp.ratio.value = 4; comp.attack.value = 0.004; comp.release.value = 0.2;
    comp.connect(ac.destination);
    this.master = ac.createGain(); this.master.gain.value = this.muted ? 0 : this.VOL.master; this.master.connect(comp);
    this.sfx = ac.createGain(); this.sfx.gain.value = this.VOL.sfx; this.sfx.connect(this.master);
    this.amb = ac.createGain(); this.amb.gain.value = this.VOL.amb; this.amb.connect(this.master);
    this.mus = ac.createGain(); this.mus.gain.value = this.musicOn ? this.VOL.mus : 0; this.mus.connect(this.master);
    // 울림: 지어낸 방 울림 (2.6초)
    this.rev = ac.createConvolver(); this.rev.buffer = this.impulse(2.6, 2.4);
    this.revOut = ac.createGain(); this.revOut.gain.value = 0.9; this.rev.connect(this.revOut).connect(this.master);
    this.musRev = ac.createGain(); this.musRev.gain.value = 0.55; this.musRev.connect(this.rev);
    this.sfxRev = ac.createGain(); this.sfxRev.gain.value = 0.18; this.sfxRev.connect(this.rev);
    const len = ac.sampleRate * 2;
    this.noiseBuf = ac.createBuffer(1, len, ac.sampleRate);
    const d = this.noiseBuf.getChannelData(0);
    for (let i = 0; i < len; i++) d[i] = Math.random() * 2 - 1;
    // 강물·바람 바탕 소리
    const n = this.noise(true); const f = ac.createBiquadFilter(); f.type = "lowpass"; f.frequency.value = 500;
    this.ambGain = ac.createGain(); this.ambGain.gain.value = 0.05; n.connect(f).connect(this.ambGain).connect(this.amb); n.start(); this._synthAmb = { water: f };
    // 바람: 필터가 천천히 흔들린다
    const nw = this.noise(true); const fw = ac.createBiquadFilter(); fw.type = "bandpass"; fw.frequency.value = 420; fw.Q.value = 1.2;
    const wl = ac.createOscillator(); wl.frequency.value = 0.07; const wlg = ac.createGain(); wlg.gain.value = 260; wl.connect(wlg).connect(fw.frequency); wl.start();
    this.windGain = ac.createGain(); this.windGain.gain.value = 0.02; nw.connect(fw).connect(this.windGain).connect(this.amb); nw.start(); this._synthAmb.wind = fw;
    // 비
    const nr = this.noise(true); const fr = ac.createBiquadFilter(); fr.type = "highpass"; fr.frequency.value = 1400;
    const fr2 = ac.createBiquadFilter(); fr2.type = "lowpass"; fr2.frequency.value = 7000;
    this.rainGain = ac.createGain(); this.rainGain.gain.value = 0; nr.connect(fr).connect(fr2).connect(this.rainGain).connect(this.amb); nr.start(); this._synthAmb.rain = fr2;
    // 모닥불 타닥 소리
    const n2 = this.noise(true); const f2 = ac.createBiquadFilter(); f2.type = "bandpass"; f2.frequency.value = 1800; f2.Q.value = 0.6;
    this.fireGain = ac.createGain(); this.fireGain.gain.value = 0; n2.connect(f2).connect(this.fireGain).connect(this.amb); n2.start(); this._synthAmb.fire = f2;
    const nf = this.noise(true); const ff = ac.createBiquadFilter(); ff.type = "lowpass"; ff.frequency.value = 260;
    this.fireRoar = ac.createGain(); this.fireRoar.gain.value = 0; nf.connect(ff).connect(this.fireRoar).connect(this.amb); nf.start();
    // 휴대폰: 앱을 내리면 소리를 쉬고, 돌아오면 다시
    document.addEventListener("visibilitychange", () => { if (!this.ac) return; if (document.hidden) this.ac.suspend().catch(() => {}); else this.resume(); });
    Music.start(this);
    this.loadSamples();
  },
  // ── 녹음 불러오기 ──
  buf: {},
  loadSamples() {
    const ac = this.ac;
    const get = (name) => fetch("sound/" + name).then((r) => r.arrayBuffer()).then((ab) => new Promise((ok, no) => ac.decodeAudioData(ab, ok, no)));
    fetch("sound/sounds.json").then((r) => r.json()).then((man) => {
      // 효과음은 한 파일(sprite)에 이어 붙여 한 번에 받는다 (작은 파일 백여 개를 따로 받으면 서버가 바쁘다)
      get(man.sprite).then((b) => { for (const [kind, segs] of Object.entries(man.kinds)) this.buf[kind] = segs.map(([off, dur]) => ({ b, off, dur })); }).catch(() => {});
      for (const [kind, name] of Object.entries(man.loops)) get(name).then((b) => this.useLoop(kind.slice(5), b)).catch(() => {});
    }).catch(() => {});
  },
  // 즉석 합성 바탕 소리를 녹음 되풀이로 바꾼다 (같은 크기 손잡이 ambGain·windGain·rainGain·fireGain 을 그대로 쓴다)
  useLoop(name, b) {
    const ac = this.ac, dest = { water: this.ambGain, wind: this.windGain, rain: this.rainGain, fire: this.fireGain }[name];
    if (!dest) return;
    const boost = { water: 4, wind: 5, rain: 2.6, fire: 3 }[name];
    const src = ac.createBufferSource(); src.buffer = b; src.loop = true;
    src.loopStart = Math.min(0.06, b.duration / 4); src.loopEnd = b.duration - 0.03;   // mp3 앞뒤 빈틈 건너뛰기
    const g = ac.createGain(); g.gain.value = boost;
    src.connect(g).connect(dest); src.start(ac.currentTime, Math.random() * b.duration * 0.5);
    const old = this._synthAmb && this._synthAmb[name];
    if (old) { try { old.disconnect(); } catch (e) { /* 이미 끊김 */ } }
  },
  // 녹음 하나 치기: 없으면 false
  sample(kind, vol = 1, opt = {}) {
    const list = this.buf[kind]; if (!list || !list.length || !this.ac) return false;
    const ac = this.ac, it = list[Math.random() * list.length | 0], t = ac.currentTime + Math.max(0, opt.delay || 0);
    const src = ac.createBufferSource(); src.buffer = it.b;
    src.playbackRate.value = (opt.rate || 1) * (opt.exact ? 1 : 0.93 + Math.random() * 0.14);
    let node = src;
    if (opt.lowpass) { const f = ac.createBiquadFilter(); f.type = "lowpass"; f.frequency.value = opt.lowpass; node.connect(f); node = f; }
    const g = ac.createGain(); g.gain.value = vol; node.connect(g).connect(opt.dest || this._bus(1, opt.rev || 0.2));
    src.start(t, it.off, it.dur + 0.03); return src;
  },
  SAMPLE_OF: { step_grass: ["step_grass", 0.4], step_forest: ["step_forest", 0.4], step_gravel: ["step_gravel", 0.35], step_snow: ["step_snow", 0.4], step_water: ["step_water", 0.35], growl_far: ["growl", 0.45, { lowpass: 700, rate: 0.85 }], pick_berry: ["pick_berry", 0.7], chop: ["chop", 0.9], ui_tap: ["ui_tap", 0.5], ui_open: ["ui_open", 0.5], ui_close: ["ui_close", 0.45], fail: ["fail", 0.5] },
  // ── 지하철 칸 (열차 안 장면): 덜컹덜컹 바퀴, 낮은 웅웅, 급정거 쇳소리, 부딪힘, 귀 울림 ──
  // 녹음이 없는 지하철 소리는 실제 소리 결을 흉내 내 합성하고, 부딪힘·유리·쇠붙이는 녹음을 쓴다.
  intro() { this.init(); this.resume(); this.stopTrain(); this.introStage(0); },
  introStage(st) {
    if (!this.ac || this.muted) return;
    const ac = this.ac, t = ac.currentTime;
    if (st === 0 || st === 1) {
      if (this.ride) return;
      const out = ac.createGain(); out.gain.setValueAtTime(0.0001, t); out.gain.exponentialRampToValueAtTime(1, t + 1.2); out.connect(this.sfx);
      const nodes = [];
      // 바닥을 타고 오는 낮은 웅웅 (갈색 소음 비슷하게: 저역만)
      const n1 = this.noise(true), l1 = ac.createBiquadFilter(); l1.type = "lowpass"; l1.frequency.value = 110; const g1 = ac.createGain(); g1.gain.value = 0.9;
      n1.connect(l1).connect(g1).connect(out); n1.start(); nodes.push(n1);
      // 바람 가르는 굴 소리 (가운데 소리, 천천히 일렁임)
      const n2 = this.noise(true), b2 = ac.createBiquadFilter(); b2.type = "bandpass"; b2.frequency.value = 380; b2.Q.value = 0.8; const g2 = ac.createGain(); g2.gain.value = 0.16;
      const lf = ac.createOscillator(); lf.frequency.value = 0.23; const lg = ac.createGain(); lg.gain.value = 90; lf.connect(lg).connect(b2.frequency); lf.start(); nodes.push(lf);
      n2.connect(b2).connect(g2).connect(out); n2.start(); nodes.push(n2);
      // 전동기 윙 소리 (낮은 두 음이 맥놀이)
      for (const [fq, v] of [[118, 0.035], [121.5, 0.03], [236, 0.012]]) { const o = ac.createOscillator(); o.type = "triangle"; o.frequency.value = fq; const g = ac.createGain(); g.gain.value = v; o.connect(g).connect(out); o.start(); nodes.push(o); }
      // 덜컹-덜컹: 레일 이음매를 앞바퀴·뒷바퀴가 차례로 지나간다
      const clack = (when, v) => {
        this._osc("sine", 70, 42, when, 0.16, 0.5 * v, out, 0.004);
        this._nz("bandpass", 900, 1.2, when, 0.05, 0.22 * v, out, 0.002);
        if (this.buf.metal_hit) this.sample("metal_hit", 0.08 * v, { delay: when - ac.currentTime, rate: 0.55, lowpass: 1400, dest: out });
      };
      let next = t + 0.6;
      const tick = () => {
        if (!this.ride) return;
        while (next < ac.currentTime + 0.6) { clack(next, 1); clack(next + 0.13, 0.8); clack(next + 0.95, 0.9); clack(next + 1.08, 0.7); next += 1.9 + Math.random() * 0.2; }
      };
      this.ride = { out, nodes, timer: setInterval(tick, 250) }; tick();
      return;
    }
    if (st === 2 && this.ride && !this.ride.braking) {   // 끼이이익: 쇠바퀴가 레일을 긁는 높은 소리 여러 겹
      this.ride.braking = true;
      const out = this.ride.out, sq = ac.createGain(); sq.gain.setValueAtTime(0.0001, t); sq.gain.exponentialRampToValueAtTime(0.12, t + 0.35); sq.gain.setValueAtTime(0.12, t + 1.6); sq.gain.exponentialRampToValueAtTime(0.0001, t + 2.4);
      const hp = ac.createBiquadFilter(); hp.type = "highpass"; hp.frequency.value = 1500; sq.connect(hp).connect(this.sfx);
      for (const fq of [2870, 3420, 4110, 5230]) {
        const o = ac.createOscillator(); o.type = "sawtooth"; o.frequency.setValueAtTime(fq, t); o.frequency.linearRampToValueAtTime(fq * 0.9, t + 2.2);
        const v = ac.createOscillator(); v.frequency.value = 5 + Math.random() * 4; const vg = ac.createGain(); vg.gain.value = fq * 0.012; v.connect(vg).connect(o.frequency);
        const g = ac.createGain(); g.gain.value = 0.25; o.connect(g).connect(sq); o.start(t); o.stop(t + 2.5); v.start(t); v.stop(t + 2.5);
      }
      this._nz("bandpass", 3200, 2, t, 2.2, 0.25, sq, 0.2);   // 불꽃 튀는 쉭 소리
      out.gain.setTargetAtTime(1.6, t, 0.2);   // 칸이 덜덜 떨린다
      for (let i = 0; i < 8; i++) this._osc("sine", 60 + Math.random() * 30, 35, t + 0.2 + i * 0.22 + Math.random() * 0.08, 0.14, 0.5, out, 0.003);
      this.sample("metal_hit", 0.5, { delay: 0.9, rate: 0.8 });
      this.sample("body_fall", 0.6, { delay: 1.3 });
      this.sample("metal_fall", 0.45, { delay: 1.6 });
      return;
    }
    if (st === 3 && this.ride && !this.ride.crashed) {   // 쾅 — 그리고 귀가 먹먹하다
      this.ride.crashed = true;
      this._osc("sine", 62, 28, t, 1.6, 0.95, this.sfx, 0.004);
      this._nz("lowpass", 1800, 0.7, t, 0.9, 0.9, this.sfx, 0.002, 300);
      this.sample("glass", 0.8, { rev: 0.6 }); this.sample("glass", 0.5, { delay: 0.12, rev: 0.6 });
      this.sample("metal_fall", 0.7, { delay: 0.05, rev: 0.5 }); this.sample("metal_hit", 0.8, { rate: 0.7, rev: 0.6 });
      this.stopTrain(0.15);
      const ring = ac.createOscillator(); ring.frequency.value = 6400; const rg = ac.createGain(); rg.gain.setValueAtTime(0.0001, t + 0.2); rg.gain.exponentialRampToValueAtTime(0.03, t + 0.8); rg.gain.exponentialRampToValueAtTime(0.0001, t + 5.5);
      ring.connect(rg).connect(this.master); ring.start(t + 0.2); ring.stop(t + 5.6);
      return;
    }
    if (st >= 5 && !this._woke) {   // 물소리와 새소리로 깨어난다
      this._woke = true;
      if (this.ambGain) { this.ambGain.gain.cancelScheduledValues(t); this.ambGain.gain.setValueAtTime(0.0001, t); this.ambGain.gain.exponentialRampToValueAtTime(0.14, t + 3); }
      for (let i = 0; i < 4; i++) setTimeout(() => this.play("chirp", 0.5), 1200 + i * 900 + Math.random() * 500);
    }
  },
  stopTrain(fade = 0.6) {
    const r = this.ride; this.ride = null; this._woke = false;
    if (!r || !this.ac) return;
    clearInterval(r.timer);
    const t = this.ac.currentTime; r.out.gain.cancelScheduledValues(t); r.out.gain.setTargetAtTime(0.0001, t, fade / 3);
    setTimeout(() => { for (const n of r.nodes) { try { n.stop(); } catch (e) { /* 이미 멈춤 */ } } try { r.out.disconnect(); } catch (e) { /* 무시 */ } }, fade * 1000 + 400);
  },
  impulse(sec, decay) {
    const ac = this.ac, n = Math.floor(ac.sampleRate * sec), b = ac.createBuffer(2, n, ac.sampleRate);
    for (let c = 0; c < 2; c++) { const d = b.getChannelData(c); for (let i = 0; i < n; i++) d[i] = (Math.random() * 2 - 1) * Math.pow(1 - i / n, decay); }
    return b;
  },
  noise(loop) { const s = this.ac.createBufferSource(); s.buffer = this.noiseBuf; s.loop = !!loop; if (!loop) s.loopStart = 0; return s; },
  env(g, t, a, peak, dcy) { g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(Math.max(peak, 0.0002), t + a); g.gain.exponentialRampToValueAtTime(0.0001, t + a + dcy); },
  // 작은 조각들
  _osc(type, f0, f1, t, dur, peak, out, a = 0.005) {
    const ac = this.ac, o = ac.createOscillator(); o.type = type; o.frequency.setValueAtTime(f0, t);
    if (f1 && f1 !== f0) o.frequency.exponentialRampToValueAtTime(f1, t + dur);
    const g = ac.createGain(); this.env(g, t, a, peak, dur); o.connect(g).connect(out); o.start(t); o.stop(t + a + dur + 0.05); return o;
  },
  _nz(type, freq, q, t, dur, peak, out, a = 0.003, f1) {
    const ac = this.ac, s = this.noise(); const f = ac.createBiquadFilter(); f.type = type; f.frequency.setValueAtTime(freq, t); f.Q.value = q;
    if (f1) f.frequency.exponentialRampToValueAtTime(f1, t + a + dur);
    const g = ac.createGain(); this.env(g, t, a, peak, dur);
    s.connect(f).connect(g).connect(out); s.start(t, Math.random() * 1.5); s.stop(t + a + dur + 0.05); return g;
  },
  _bus(vol, rev = 0) {
    const out = this.ac.createGain(); out.gain.value = vol; out.connect(this.sfx);
    if (rev) { const r = this.ac.createGain(); r.gain.value = rev; out.connect(r).connect(this.sfxRev); }
    return out;
  },
  play(kind, vol = 1) {
    if (!this.ac || this.muted) return;
    { const m = this.SAMPLE_OF[kind]; const k = m ? m[0] : kind;
      if (this.buf[k] && this.sample(k, vol * (m ? m[1] : 0.8), (m && m[2]) || { rev: /roar|growl|bell|drum|scream/.test(k) ? 0.6 : 0.15 })) return; }
    const ac = this.ac, t = ac.currentTime + 0.005, R = Math.random;
    const out = this._bus(vol, /dawn|dusk|craft|invent|death|roar|growl|whistle|train|coin|bell/.test(kind) ? 1 : 0.3);
    const o = (...a) => this._osc(...a.slice(0, 6), out, a[6]), nz = (...a) => this._nz(...a.slice(0, 6), out, a[6], a[7]);
    switch (kind) {
      case "growl": case "growl_far": case "roar": {
        const far = kind === "growl_far", big = kind === "roar";
        const osc = ac.createOscillator(); osc.type = "sawtooth";
        osc.frequency.setValueAtTime(big ? 120 : 72, t); osc.frequency.linearRampToValueAtTime(big ? 62 : 50, t + 1.5);
        const sub = ac.createOscillator(); sub.type = "sine"; sub.frequency.setValueAtTime(big ? 60 : 36, t); sub.frequency.linearRampToValueAtTime(30, t + 1.5);
        const lfo = ac.createOscillator(); lfo.frequency.value = 16 + R() * 6; const lg = ac.createGain(); lg.gain.value = 16; lfo.connect(lg).connect(osc.frequency);
        const flt = ac.createBiquadFilter(); flt.type = "lowpass"; flt.frequency.setValueAtTime(far ? 240 : big ? 900 : 520, t); flt.frequency.linearRampToValueAtTime(far ? 180 : 300, t + 1.5); flt.Q.value = 3;
        const g = ac.createGain(); this.env(g, t, big ? 0.08 : 0.3, far ? 0.22 : big ? 0.6 : 0.5, 1.5);
        osc.connect(flt).connect(g).connect(out); sub.connect(g);
        for (const x of [osc, sub, lfo]) { x.start(t); x.stop(t + 2.1); }
        nz("lowpass", far ? 300 : 520, 1, t, 1.3, far ? 0.08 : 0.35, 0.2);
        break;
      }
      case "bell": // 댕- 댕-: 배음이 겹친 긴 쇠 울림 세 번
        for (const dt of [0, 0.9, 1.8]) for (const [f, v] of [[392, 0.5], [784 * 1.01, 0.22], [1176 * 0.99, 0.12], [196, 0.18]]) o("sine", f, f * 0.995, t + dt, 1.6, v, 0.003);
        break;
      case "haul": // 영차: 낮은 돌 긁히는 소리와 굴림목 덜컹
        nz("lowpass", 260, 1.2, t, 0.7, 0.6, 0.08, 120); for (const dt of [0.1, 0.45]) o("sine", 120, 80, t + dt, 0.1, 0.35);
        break;
      case "bark": // 멍멍: 짧게 꺾이는 두 소리
        for (const [dt, f] of [[0, 520], [0.22, 470]]) { o("sawtooth", f, f * 0.55, t + dt, 0.12, 0.35, 0.004); nz("bandpass", 900, 2, t + dt, 0.1, 0.25, 0.003); }
        break;
      case "heart": // 두근: 낮은 두 박
        for (const [dt, v] of [[0, 1], [0.16, 0.7]]) o("sine", 64, 38, t + dt, 0.2, 0.9 * v, 0.01);
        break;
      case "train": {
        for (const fr of [2300, 3100, 1700]) {
          const x = ac.createOscillator(); x.type = "square"; x.frequency.setValueAtTime(fr, t); x.frequency.linearRampToValueAtTime(fr * 0.8, t + 1.6);
          const g = ac.createGain(); this.env(g, t, 0.05, 0.045, 1.8); x.connect(g).connect(out); x.start(t); x.stop(t + 2);
        }
        nz("lowpass", 700, 0.7, t + 1.4, 1.6, 0.9, 0.02);
        nz("lowpass", 160, 0.7, t, 3.2, 0.5, 0.6);
        break;
      }
      case "gorani": {   // 고라니 (270장): 끼에에엑- 찢어지는 비명
        o("sawtooth", 1500, 700, t, 0.55, 0.22); o("square", 1180, 520, t + 0.02, 0.5, 0.08); nz("bandpass", 1800, 4, t, 0.45, 0.25);
        o("sawtooth", 1350, 600, t + 0.75, 0.4, 0.16);
        break;
      }
      case "yaho": {   // 야호 (281장): 멀리서 길게 끄는 사람 목소리 "야-호-"
        o("triangle", 520, 560, t, 0.35, 0.14); o("triangle", 700, 620, t + 0.38, 0.6, 0.14); nz("bandpass", 900, 3, t, 0.9, 0.04);
        o("triangle", 690, 610, t + 1.1, 0.5, 0.05);   // 메아리처럼 여린 끝
        break;
      }
      case "reel": {   // 영사기 (350장): 찰칵찰칵 필름 넘어가는 소리
        for (let i = 0; i < 10; i++) { const tt = t + i * 0.09; nz("bandpass", 2600 + R() * 600, 6, tt, 0.03, 0.35); o("square", 140, 120, tt, 0.02, 0.03); }
        break;
      }
      case "ding": {   // 전기밥솥 (347장): 띠리리- 다 됐다는 가락
        [880, 1109, 1319, 1760].forEach((f, i) => o("sine", f, f, t + i * 0.13, 0.22, 0.08)); nz("highpass", 3000, 1, t + 0.55, 0.5, 0.12);
        break;
      }
      case "gram": {   // 축음기 (392장): 지직- 하고 흐르는 짧은 가락
        nz("bandpass", 3200, 1.5, t, 0.35, 0.08);
        [523, 659, 784, 659, 587, 523].forEach((f, i) => o("triangle", f, f, t + 0.3 + i * 0.22, 0.2, 0.07));
        break;
      }
      case "steam": {   // 증기기관 (387장): 칙- 폭- 김 빠지는 소리 둘
        for (const s0 of [0, 0.32]) { nz("highpass", 2200, 0.8, t + s0, 0.22, 0.35); o("sine", 70, 50, t + s0, 0.12, 0.08); }
        break;
      }
      case "saw": {   // 전기톱 (346장): 부우우웅-
        o("sawtooth", 95, 150, t, 0.9, 0.12); o("square", 190, 300, t + 0.05, 0.8, 0.05); nz("bandpass", 2400, 2, t + 0.1, 0.7, 0.18);
        break;
      }
      case "spray": {   // 소화기 (373장): 치이익- 가루를 뿜는 소리
        nz("highpass", 2600, 0.7, t, 1.1, 0.5); nz("bandpass", 900, 1, t + 0.05, 0.9, 0.25); o("sine", 90, 60, t, 0.2, 0.05);
        break;
      }
      case "ring": {   // 전화기 (363장): 따르르릉- 쇠 종 두 개가 번갈아
        for (const s0 of [0, 0.7]) for (let i = 0; i < 10; i++) o("triangle", i % 2 ? 1180 : 1320, null, t + s0 + i * 0.045, 0.05, 0.12);
        break;
      }
      case "zap": {   // 전기 울타리 (327장): 파직-
        nz("highpass", 4200, 1, t, 0.05, 0.7); nz("bandpass", 1800, 2, t + 0.03, 0.08, 0.4); o("sawtooth", 120, 60, t, 0.12, 0.08);
        break;
      }
      case "rattle": {   // 조가비 딸랑이 줄 (270장)
        for (let i = 0; i < 7; i++) { const tt = t + i * 0.07 + R() * 0.03; nz("bandpass", 3200 + R() * 900, 8, tt, 0.05, 0.5); o("triangle", 2100 + R() * 500, 1700, tt, 0.06, 0.05); }
        break;
      }
      case "whistle": {
        const x = ac.createOscillator(); x.frequency.value = 2900; const g = ac.createGain(); this.env(g, t, 0.02, 0.32, 0.7);
        const lfo = ac.createOscillator(); lfo.frequency.value = 30; const lg = ac.createGain(); lg.gain.value = 60; lfo.connect(lg).connect(x.frequency);
        x.connect(g).connect(out); x.start(t); lfo.start(t); x.stop(t + 0.9); lfo.stop(t + 0.9);
        break;
      }
      // 줍기: 물건마다 다른 손맛
      case "pick": o("triangle", 520, 880, t, 0.12, 0.12); o("sine", 180, 90, t, 0.08, 0.15); break;
      case "pick_wood": o("sine", 300 + R() * 40, 160, t, 0.09, 0.5); nz("bandpass", 950, 3, t, 0.06, 0.35); o("triangle", 640, 980, t + 0.05, 0.1, 0.08); break;
      case "pick_stone": nz("bandpass", 2600, 6, t, 0.035, 0.6); nz("bandpass", 3300, 6, t + 0.06, 0.03, 0.4); o("sine", 210, 140, t, 0.06, 0.2); break;
      case "pick_grass": nz("bandpass", 3200, 1.2, t, 0.16, 0.22, 0.03); nz("bandpass", 2200, 1.5, t + 0.07, 0.12, 0.15, 0.02); break;
      case "pick_berry": o("sine", 620, 1240, t, 0.07, 0.35); o("sine", 900, 1500, t + 0.07, 0.07, 0.2); break;
      case "pick_shell": for (let i = 0; i < 3; i++) o("sine", 2400 + i * 520 + R() * 200, null, t + i * 0.05, 0.18, 0.12); break;
      case "pick_clay": nz("lowpass", 520, 2, t, 0.14, 0.6, 0.01, 260); o("sine", 120, 70, t, 0.1, 0.3); break;
      case "dadum": {   // 다듬이: 똑딱똑딱 나무 방망이 두 짝이 엇갈려 두드린다
        for (let i = 0; i < 8; i++) { const tt = t + i * 0.16 + (i % 2 ? 0.02 : 0); nz("bandpass", i % 2 ? 1500 : 1250, 7, tt, 0.04, 0.35); o("sine", i % 2 ? 420 : 380, 300, tt, 0.05, 0.15); }
        break;
      }
      case "flute": {   // 흙피리: 오음계 가락 열두 음, 숨결 섞인 부드러운 소리
        const PENTA = [523, 587, 659, 784, 880, 1046, 1175], seq = []; let k = 2 + (R() * 3 | 0);
        for (let i = 0; i < 12; i++) { k = Math.max(0, Math.min(PENTA.length - 1, k + [-2, -1, -1, 0, 1, 1, 2][R() * 7 | 0])); seq.push(PENTA[k]); }
        let tt = t; seq.forEach((f, i) => { const d = i % 4 === 3 ? 0.7 : 0.36; o("sine", f, f * 0.998, tt, d + 0.08, 0.22, 0.05); o("triangle", f * 2, null, tt, d, 0.03, 0.05); nz("bandpass", f * 2, 4, tt, 0.06, 0.05, 0.02); tt += d; });
        break;
      }
      case "drum": {   // 가죽 북: 둥 둥 둥 따닥, 낮게 울리는 가죽 소리와 테 두드리는 소리
        const pat = [[0, 1], [0.42, 1], [0.84, 1], [1.12, 0], [1.26, 0], [1.68, 1], [2.1, 1], [2.38, 0], [2.52, 1]];
        for (const [d, big] of pat) { if (big) { o("sine", 95 + R() * 6, 52, t + d, 0.45, 0.7, 0.005); nz("lowpass", 380, 1, t + d, 0.12, 0.35, 0.003); } else { nz("bandpass", 2100 + R() * 400, 5, t + d, 0.035, 0.7); o("sine", 700, 500, t + d, 0.03, 0.12); } }
        break;
      }
      case "chime": for (let i = 0; i < 4; i++) o("sine", 1320 + i * 330, null, t + i * 0.06, 0.5, 0.12); break;   // 거울 번쩍: 맑게 흩어지는 쇳소리
      case "coin": o("sine", 1760, null, t, 0.25, 0.2); o("sine", 2349, null, t + 0.08, 0.35, 0.22); break;
      // 손으로 하는 일의 소리
      case "chop": o("sine", 140 + R() * 30, 70, t, 0.12, 0.6); nz("bandpass", 700 + R() * 200, 1.6, t, 0.09, 0.7); nz("highpass", 4000, 1, t, 0.02, 0.2); break;
      case "clack": nz("bandpass", 2400 + R() * 800, 4, t, 0.03, 1.6); nz("bandpass", 1600, 3, t + 0.012, 0.05, 0.9); o("sine", 900 + R() * 300, 600, t, 0.03, 0.12); break;
      case "rustle": nz("bandpass", 2600 + R() * 1400, 1, t, 0.18 + R() * 0.1, 0.25, 0.04); break;
      case "dig": nz("lowpass", 700, 1.5, t, 0.2, 0.7, 0.02, 220); o("sine", 90, 60, t, 0.12, 0.35); break;
      case "knock": o("sine", 210 + R() * 120, 150, t, 0.07, 0.5); nz("bandpass", 1400, 3, t, 0.04, 0.35); break;
      case "rub": nz("bandpass", 1300 + R() * 300, 2, t, 0.22, 0.15, 0.08, 2300); break;
      case "swing": nz("bandpass", 600, 1.4, t, 0.2, 0.4, 0.05, 2200); break;
      case "step_grass": nz("bandpass", 1500 + R() * 500, 1.2, t, 0.05, 0.07, 0.004); o("sine", 90, 60, t, 0.04, 0.05); break;
      case "step_forest": nz("bandpass", 2600, 2, t, 0.03, 0.16); nz("bandpass", 1800, 2, t + 0.03, 0.04, 0.12); o("sine", 90, 60, t, 0.04, 0.05); break;
      case "step_gravel": for (let i = 0; i < 3; i++) nz("bandpass", 3000 + R() * 2000, 3, t + i * 0.012, 0.025, 0.3); break;
      case "step_water": nz("lowpass", 1400, 1, t, 0.18, 0.28, 0.01, 500); o("sine", 300, 600, t + 0.04, 0.06, 0.05); break;
      case "eat": for (let i = 0; i < 3; i++) nz("bandpass", 1800 + R() * 900, 2, t + i * 0.13, 0.06, 0.8); break;
      case "spark": nz("highpass", 3000, 1, t, 0.08, 0.3); nz("bandpass", 5000, 8, t + 0.03, 0.04, 0.2); break;
      case "ignite":
        nz("lowpass", 200, 0.8, t, 0.8, 1.1, 0.15, 3000); o("sine", 110, 70, t, 0.5, 0.25, 0.05);
        for (let i = 0; i < 6; i++) nz("highpass", 3000, 1, t + 0.2 + R() * 0.7, 0.03, 0.25);
        break;
      case "thunder": nz("highpass", 2200, 1, t, 0.18, 0.9); nz("lowpass", 900, 0.8, t + 0.02, 0.5, 1.0, 0.01, 200); nz("lowpass", 160, 0.7, t + 0.15, 2.8, 1.2, 0.25, 60); o("sine", 55, 35, t + 0.1, 2.0, 0.6, 0.2); break;
      case "hit": o("sine", 170, 55, t, 0.18, 0.9); nz("bandpass", 900, 1, t, 0.08, 0.6); break;
      case "scream": {
        const x = ac.createOscillator(); x.type = "sawtooth"; x.frequency.setValueAtTime(700, t); x.frequency.exponentialRampToValueAtTime(320, t + 0.6);
        const v = ac.createOscillator(); v.frequency.value = 7; const vg = ac.createGain(); vg.gain.value = 18; v.connect(vg).connect(x.frequency);
        const g = ac.createGain(); this.env(g, t, 0.02, 0.35, 0.6);
        for (const fq of [800, 1250]) { const bp = ac.createBiquadFilter(); bp.type = "bandpass"; bp.frequency.value = fq; bp.Q.value = 5; x.connect(bp).connect(g); }
        g.connect(out); x.start(t); v.start(t); x.stop(t + 0.8); v.stop(t + 0.8);
        break;
      }
      // 알림 소리 (음악과 같은 악기)
      case "craft": Music.arp(t, [62, 66, 69, 74], 0.085, 0.5, out); this.play("knock", 0.6 * vol); break;
      case "invent": Music.arp(t, [62, 66, 69, 74, 78, 81], 0.09, 0.6, out); Music.shimmer(t + 0.5, out); break;
      case "fail": o("triangle", 220, 200, t, 0.16, 0.18); o("triangle", 185, 170, t + 0.13, 0.22, 0.16); break;
      case "ui_open": nz("bandpass", 900, 1.2, t, 0.1, 0.4, 0.02, 2600); o("sine", 880, 1320, t + 0.02, 0.07, 0.1); break;
      case "ui_close": nz("bandpass", 2200, 1.2, t, 0.09, 0.35, 0.01, 800); o("sine", 990, 660, t, 0.06, 0.08); break;
      case "ui_tap": o("sine", 420, 300, t, 0.05, 0.22); nz("bandpass", 1600, 4, t, 0.02, 0.12); break;
      case "greet": o("triangle", 392, null, t, 0.14, 0.2, 0.03); o("triangle", 523, null, t + 0.13, 0.2, 0.2, 0.03); break;
      case "dawn": Music.arp(t, [62, 66, 69, 74, 78], 0.22, 0.55, out); Music.shimmer(t + 0.9, out); break;
      case "dusk": Music.flutePhrase(t, [69, 67, 64, 62], 0.5, 0.5, out); o("sine", 73.4, null, t, 3.5, 0.35, 0.4); break;
      case "death":
        Music.pad(t, [50, 53, 57], 3.5, 0.6, out);
        o("sine", 80, 40, t, 1.4, 0.9, 0.01); nz("lowpass", 240, 1, t, 0.8, 0.6);
        break;
      case "chirp": {
        const base = 3200 + R() * 1800;
        for (let i = 0; i < (R() < 0.5 ? 2 : 3); i++) o("sine", base, base * (1.25 + R() * 0.2), t + i * 0.09, 0.06, 0.035);
        break;
      }
      case "cricket":
        for (let i = 0; i < 3; i++) o("square", 4400, null, t + i * 0.07, 0.04, 0.01);
        break;
      case "owl": o("sine", 420, 380, t, 0.35, 0.06, 0.08); o("sine", 400, 360, t + 0.5, 0.5, 0.06, 0.08); break;
    }
  },
  // 걸음: 땅에 따라
  step(cell, run) {
    const snowy = S.snaps && S.snaps.length && S.snaps[S.snaps.length - 1].wx && S.snaps[S.snaps.length - 1].wx.snowDeep > 0;
    const k = cell === 0 ? "step_water" : snowy && this.buf.step_snow ? "step_snow" : cell === 2 ? "step_forest" : cell === 3 || cell === 4 ? "step_gravel" : "step_grass";
    this.play(k, run ? 1.1 : 0.75);
  },
  // 장면 (매 그림마다 부른다): 음악 분위기, 비, 바람
  scene(st) {
    if (!this.ac) return;
    Music.want(st);
    const now = this.ac.currentTime;
    const rain = st.rain === "storm" ? 0.32 : st.rain === "rain" ? 0.16 : 0;
    this.rainGain.gain.setTargetAtTime(rain, now, 1.2);
    this.windGain.gain.setTargetAtTime(0.02 + (st.rain === "storm" ? 0.06 : 0) + (st.night ? 0.015 : 0), now, 1.5);
  },
};

// ── 음악: 박자에 맞춰 조금씩 지어 연주한다 ─────────────────────────
// 분위기마다 음계·빠르기·악기가 다르다. 위험할 땐 북과 낮은 소리가 겹쳐 들어온다.
// 한 곡(16마디)을 치고 나면 몇 마디 쉬어 귀가 지치지 않게 한다.
const MOODS = {
  title: { bpm: 72, root: 60, scale: [0, 2, 4, 7, 9], chords: [0, -3, 5, -5], lead: "kalimba", pad: 0.5, drum: 0, density: 0.45, bass: 0.5 },
  day:   { bpm: 92, root: 62, scale: [0, 2, 4, 7, 9], chords: [0, -3, 5, 7], lead: "kalimba", pad: 0.35, drum: 0.6, density: 0.55, bass: 0.6 },
  dusk:  { bpm: 76, root: 57, scale: [0, 3, 5, 7, 10], chords: [0, -4, 3, -2], lead: "flute", pad: 0.55, drum: 0.2, density: 0.4, bass: 0.6 },
  night: { bpm: 58, root: 50, scale: [0, 2, 3, 7, 8], chords: [0, 0, -4, -5], lead: "flute", pad: 0.6, drum: 0, density: 0.25, bass: 0.8 },
};
const mtof = (m) => 440 * Math.pow(2, (m - 69) / 12);
const Music = {
  S: null, cur: "title", next: "title", step: 0, t0: 0, nextT: 0, danger: 0, phrase: null, rest: 0, timer: null, seed: 1,
  start(snd) {
    this.S = snd; const ac = snd.ac;
    this.out = ac.createGain(); this.out.gain.value = 1; this.out.connect(snd.mus);
    this.layer = ac.createGain(); this.layer.gain.value = 1; this.layer.connect(this.out);
    this.dangerG = ac.createGain(); this.dangerG.gain.value = 0; this.dangerG.connect(this.out);
    const rv = ac.createGain(); rv.gain.value = 1; this.out.connect(rv).connect(snd.musRev);
    this.nextT = ac.currentTime + 0.2;
    this.timer = setInterval(() => this.tick(), 50);
  },
  want(st) {
    if (!this.S) return;
    let m = st.title ? "title" : st.night ? "night" : st.duskSoon ? "dusk" : "day";
    if (st.dead) m = "silent";
    this.next = m;
    const now = this.S.ac.currentTime;
    this.danger += ((st.danger || 0) - this.danger) * 0.05;
    this.dangerG.gain.setTargetAtTime(Math.min(1, this.danger * 1.3), now, 0.3);
    // 위험하면 평소 음악은 낮춘다. 잠들면 아주 작게.
    this.layer.gain.setTargetAtTime(m === "silent" ? 0 : (1 - this.danger * 0.7) * (st.sleep ? 0.45 : 1), now, m === "silent" ? 0.8 : 0.5);
  },
  rng() { this.seed = (this.seed * 16807) % 2147483647; return (this.seed - 1) / 2147483646; },
  // 두 마디짜리 가락: 박자 자리와 음계 자리
  makePhrase(md) {
    const notes = []; let deg = 2 + Math.floor(this.rng() * 3);
    for (let s = 0; s < 16; s++) {
      const strong = s % 4 === 0, p = strong ? md.density + 0.25 : s % 2 === 0 ? md.density : md.density * 0.35;
      if (this.rng() < p) {
        deg += [-2, -1, -1, 0, 1, 1, 2][Math.floor(this.rng() * 7)];
        deg = Math.max(0, Math.min(9, deg));
        const len = md.lead === "flute" ? (strong ? 4 : 2) : 1;
        notes.push([s, deg, len]);
        if (md.lead === "flute") s += len - 1;
      }
    }
    if (notes.length) notes[notes.length - 1][1] = Math.round(notes[notes.length - 1][1] / 5) * 5;   // 끝은 으뜸음 쪽으로
    return notes;
  },
  degToMidi(md, deg, off = 0) { const n = md.scale.length; return md.root + 12 + off + md.scale[((deg % n) + n) % n] + 12 * Math.floor(deg / n); },
  tick() {
    const ac = this.S.ac; if (!ac || ac.state !== "running") { if (ac) this.nextT = ac.currentTime + 0.1; return; }
    if (this.nextT < ac.currentTime - 0.5) this.nextT = ac.currentTime + 0.05;
    while (this.nextT < ac.currentTime + 0.3) { this.play8(this.step, this.nextT); const md = MOODS[this.cur] || MOODS.day; this.nextT += 60 / md.bpm / 2; this.step++; }
  },
  // 8분음표 한 칸
  play8(step, t) {
    const bar = Math.floor(step / 8) % 16, s8 = step % 8;
    if (step % 128 === 0 || (this.next !== this.cur && step % 16 === 0)) {    // 곡 시작이나 두 마디 경계에서 분위기 바꾸기
      if (this.next !== this.cur) { this.cur = this.next; this.rest = 0; this.step = step = 0; }
      if (this.cur !== "silent") { this.seed = 1 + Math.floor(Math.random() * 100000); const md = MOODS[this.cur]; this.phrases = [this.makePhrase(md), this.makePhrase(md)]; }
    }
    const md = MOODS[this.cur];
    // 위험 북은 분위기와 상관없이
    if (this.danger > 0.05) this.dangerStep(step, t, md || MOODS.night);
    if (!md) return;
    if (this.rest > 0) { if (s8 === 0 && --this.rest === 0) this.step = -1; return; }   // 쉼이 끝나면 첫 마디부터
    const chordRoot = md.root + md.chords[Math.floor(bar / 2) % md.chords.length];
    const L = this.layer;
    // 바탕 화음 (두 마디마다)
    if (bar % 2 === 0 && s8 === 0 && md.pad) {
      const third = md.scale.includes(4) ? 4 : 3;
      this.pad(t, [chordRoot, chordRoot + 7, chordRoot + 12 + third], 60 / md.bpm * 8 * 0.98, md.pad * 0.4, L);
    }
    // 베이스
    if (s8 === 0 && md.bass) this.bass(t, chordRoot - 12, 60 / md.bpm * 3.5, md.bass * 0.55, L);
    // 가락: A A' B A 꼴
    if (bar >= 2 && bar < 14) {
      const sec = Math.floor((bar - 2) / 2) % 4, ph = this.phrases[sec === 2 ? 1 : 0];
      const pos = ((bar - 2) % 2) * 8 + s8;
      for (const [s, deg, len] of ph) if (s === pos) {
        const shift = sec === 1 && pos >= 12 ? 1 : 0;
        const m = this.degToMidi(md, deg + shift);
        if (md.lead === "flute") this.flute(t, mtof(m), 60 / md.bpm / 2 * len * 0.95, 0.32, L);
        else this.kalimba(t, mtof(m), 0.5, L);
      }
      // 낮에는 칼림바 메아리가 한 옥타브 아래로 받친다
      if (md.lead === "kalimba" && s8 % 4 === 2 && Math.random() < 0.35) this.kalimba(t, mtof(chordRoot + 12 + md.scale[Math.floor(Math.random() * 3) * 2 % md.scale.length]), 0.18, L);
    }
    // 손북·흔들개
    if (md.drum && bar >= 1 && bar < 15) {
      if (s8 === 0 || (s8 === 5 && Math.random() < 0.6)) this.handDrum(t, md.drum * (s8 === 0 ? 0.55 : 0.35), s8 === 0 ? 1 : 1.35, L);
      if (s8 % 2 === 1 && md.drum > 0.4) this.shaker(t, md.drum * 0.12, L);
    }
    // 밤: 아주 가끔 먼 북 한 번
    if (this.cur === "night" && s8 === 0 && bar % 4 === 3 && Math.random() < 0.5) this.handDrum(t, 0.35, 0.6, L);
    // 곡이 끝나면 쉰다
    if (bar === 15 && s8 === 7) this.rest = this.cur === "night" ? 6 : 4 + Math.floor(Math.random() * 4);
  },
  dangerStep(step, t, md) {
    const s8 = step % 8, k = Math.min(1, this.danger * 1.3), D = this.dangerG;
    if (s8 === 0 || s8 === 3 || (k > 0.6 && s8 === 6)) this.taiko(t, s8 === 0 ? 0.9 : 0.6, D);
    if (k > 0.3 && s8 % 2 === 1) this.taiko(t, 0.18, D, 1.8);
    // 낮은 반음 오가기 (D–Eb)
    const r = md.root - 12, m = s8 < 4 ? r : r + 1;
    this.ostinato(t, mtof(m), 0.22, 0.35 + k * 0.3, 260 + k * 1400, D);
  },
  // ── 악기 ──
  kalimba(t, f, v, dest) {
    const ac = this.S.ac;
    for (const [mul, a, dcy, type] of [[1, 1, 1.6, "sine"], [2.01, 0.18, 0.4, "triangle"], [5.4, 0.12, 0.09, "sine"]]) {
      const o = ac.createOscillator(); o.type = type; o.frequency.value = f * mul; const g = ac.createGain();
      g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(v * a * 0.5, t + 0.004); g.gain.exponentialRampToValueAtTime(0.0001, t + dcy);
      o.connect(g).connect(dest); o.start(t); o.stop(t + dcy + 0.05);
    }
  },
  flute(t, f, dur, v, dest) {
    const ac = this.S.ac, o = ac.createOscillator(); o.type = "triangle"; o.frequency.value = f;
    const vib = ac.createOscillator(); vib.frequency.value = 5; const vg = ac.createGain(); vg.gain.setValueAtTime(0, t); vg.gain.linearRampToValueAtTime(f * 0.009, t + Math.min(0.5, dur * 0.6)); vib.connect(vg).connect(o.frequency);
    const lp = ac.createBiquadFilter(); lp.type = "lowpass"; lp.frequency.value = Math.min(3200, f * 3);
    const g = ac.createGain(); const a = Math.min(0.14, dur * 0.3);
    g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(v * 0.45, t + a); g.gain.setValueAtTime(v * 0.4, t + Math.max(a, dur - 0.12)); g.gain.exponentialRampToValueAtTime(0.0001, t + dur + 0.2);
    o.connect(lp).connect(g).connect(dest); o.start(t); vib.start(t); o.stop(t + dur + 0.25); vib.stop(t + dur + 0.25);
    // 숨소리
    const n = this.S.noise(); const bp = ac.createBiquadFilter(); bp.type = "bandpass"; bp.frequency.value = f * 2; bp.Q.value = 3;
    const ng = ac.createGain(); ng.gain.setValueAtTime(0.0001, t); ng.gain.exponentialRampToValueAtTime(v * 0.05, t + a); ng.gain.exponentialRampToValueAtTime(0.0001, t + dur + 0.1);
    n.connect(bp).connect(ng).connect(dest); n.start(t, Math.random()); n.stop(t + dur + 0.2);
  },
  pad(t, midis, dur, v, dest) {
    const ac = this.S.ac, lp = ac.createBiquadFilter(); lp.type = "lowpass"; lp.frequency.value = 900; lp.Q.value = 0.5;
    const g = ac.createGain(); g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(v * 0.12, t + Math.min(1.4, dur * 0.4)); g.gain.setValueAtTime(v * 0.12, t + dur * 0.7); g.gain.exponentialRampToValueAtTime(0.0001, t + dur + 1.2);
    lp.connect(g).connect(dest);
    for (const m of midis) for (const det of [-7, 7]) {
      const o = ac.createOscillator(); o.type = "sawtooth"; o.frequency.value = mtof(m); o.detune.value = det; o.connect(lp); o.start(t); o.stop(t + dur + 1.3);
    }
  },
  bass(t, m, dur, v, dest) {
    const ac = this.S.ac, o = ac.createOscillator(); o.type = "sine"; o.frequency.value = mtof(m);
    const o2 = ac.createOscillator(); o2.type = "triangle"; o2.frequency.value = mtof(m) * 2; const g2 = ac.createGain(); g2.gain.value = 0.15;
    const g = ac.createGain(); g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(v * 0.5, t + 0.05); g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    o.connect(g); o2.connect(g2).connect(g); g.connect(dest); o.start(t); o2.start(t); o.stop(t + dur + 0.05); o2.stop(t + dur + 0.05);
  },
  handDrum(t, v, pitch, dest) {
    const S = this.S; S._osc("sine", 190 * pitch, 75 * pitch, t, 0.22, v, dest, 0.002); S._nz("bandpass", 1100 * pitch, 2, t, 0.03, v * 0.35, dest, 0.001);
  },
  shaker(t, v, dest) { this.S._nz("highpass", 6500, 1, t, 0.05, v, dest, 0.01); },
  taiko(t, v, dest, pitch = 1) {
    const S = this.S; S._osc("sine", 95 * pitch, 42 * pitch, t, 0.7 / pitch, v, dest, 0.003); S._nz("lowpass", 380 * pitch, 1, t, 0.25 / pitch, v * 0.5, dest, 0.002);
  },
  ostinato(t, f, dur, v, cut, dest) {
    const ac = this.S.ac, o = ac.createOscillator(); o.type = "sawtooth"; o.frequency.value = f;
    const lp = ac.createBiquadFilter(); lp.type = "lowpass"; lp.frequency.value = cut; lp.Q.value = 4;
    const g = ac.createGain(); this.S.env(g, t, 0.01, v * 0.3, dur);
    o.connect(lp).connect(g).connect(dest); o.start(t); o.stop(t + dur + 0.05);
  },
  // 알림용 짧은 가락
  arp(t, midis, gap, v, dest) { midis.forEach((m, i) => this.kalimba(t + i * gap, mtof(m), v, dest)); },
  flutePhrase(t, midis, gap, v, dest) { midis.forEach((m, i) => this.flute(t + i * gap, mtof(m), gap * 1.1, v, dest)); },
  shimmer(t, dest) { for (let i = 0; i < 8; i++) this.kalimba(t + i * 0.06, mtof(86 + [0, 4, 7, 12][i % 4]), 0.12, dest); },
};
// 휴대폰 브라우저는 손가락이 닿아야 소리를 연다
addEventListener("pointerdown", () => Snd.resume(), { passive: true });
