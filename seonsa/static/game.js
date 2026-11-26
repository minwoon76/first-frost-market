// 선사시대 · 첫날 밤 — 브라우저 화면
// 서버가 모든 판정을 한다. 이 파일은 그리기, 입력, 소리만 맡는다.
"use strict";

const $ = (id) => document.getElementById(id);
const cv = $("cv");
const ctx = cv.getContext("2d");
const TAU = Math.PI * 2;
const clamp = (v, a, b) => (v < a ? a : v > b ? b : v);
const lerp = (a, b, t) => a + (b - a) * t;
const dist = (ax, ay, bx, by) => Math.hypot(ax - bx, ay - by);
const isTouch = matchMedia("(pointer: coarse)").matches;
if (isTouch) document.body.classList.add("touch");

const ICON = {
  "나뭇가지": "🪵", "장작": "🪓", "마른풀": "🌾", "돌": "🪨", "부싯돌": "💎", "열매": "🫐", "끈": "🧶",
  "돌날": "🔪", "돌도끼": "🪓", "돌창": "🗡️", "횃불": "🔥", "활비비": "🏹", "휴대폰": "📱", "사원증": "🪪",
  "반창고": "🩹", "라이터": "🔥", "호루라기": "📯", "볼펜": "🖊️", "초코바": "🍫", "넥타이": "👔", "이어폰": "🎧",
  "우산": "☂️", "교통카드": "💳", "호랑이 가죽": "🐯",
  "진흙": "🟫", "생고기": "🥩", "구운 고기": "🍖", "가죽": "🟤", "토기": "🏺", "고기 국": "🍲", "활": "🏹", "화살": "➶",
  "가죽옷": "🧥", "떼배": "🛶", "움막": "⛺", "창고": "📦", "마을 깃발": "🚩",
};
const TERRAIN = { w: 0, g: 1, f: 2, r: 3, m: 4, c: 5 };
const TCOL = [[46, 92, 120], [150, 140, 118], [52, 74, 40], [118, 112, 102], [104, 128, 64], [70, 56, 44]];

// ── 상태 ─────────────────────────────────────────
const S = {
  ws: null, token: localStorage.getItem("seonsa.token") || "", you: null, world: null,
  grid: null, GN: 0, cell: 2, res: new Map(), buckets: new Map(), wreck: null,
  snaps: [], me: null, fires: [], graves: [], tigers: [], people: [],
  pos: null, input: { x: 0, y: 0, run: false }, lastInputSent: 0, sentInput: "",
  playing: false, joined: false, pendingNew: false, mem: [], log: [], selItem: null,
  job: localStorage.getItem("seonsa.job") || "회사원", name: localStorage.getItem("seonsa.name") || "",
  bubbles: new Map(), particles: [], deathShown: false, waitingTrain: false, flash: 0, shake: 0,
  firstNight: true, scale: 16, connectedOnce: false, fx: [],
  animals: [], structs: [], villages: [], wx: { w: "clear", flood: 0, season: "여름" }, memories: [], records: null, rain: [],
};
let recipes = {}, itemInfo = {}, jobs = {};

// ── 강 모양 (서버와 같은 식) ──────────────────────
const riverX = (y) => 610 + 110 * Math.sin(y / 190) + 35 * Math.sin(y / 61 + 1.3);
const riverW = (y) => 18 + 7 * Math.sin(y / 95 + 0.4);
function hash(x, y) {
  let h = (Math.imul(x | 0, 374761393) + Math.imul(y | 0, 668265263)) | 0;
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  return ((h ^ (h >>> 16)) >>> 0) / 4294967295;
}

// ── 소리 (전부 즉석 합성) ─────────────────────────
const Snd = {
  ac: null, master: null, noiseBuf: null, fireGain: null, nightGain: null,
  init() {
    if (this.ac) return;
    try {
      this.ac = new (window.AudioContext || window.webkitAudioContext)();
    } catch (e) { return; }
    const ac = this.ac;
    this.master = ac.createGain(); this.master.gain.value = 0.7; this.master.connect(ac.destination);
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

// ── 지형 그리기 (32m 조각을 미리 그려 둔다) ─────────────
const CHUNK = 32;
const chunkCache = new Map();
function cellAt(x, y) {
  const gx = Math.floor(x / S.cell), gy = Math.floor(y / S.cell);
  if (gx < 0 || gy < 0 || gx >= S.GN || gy >= S.GN) return 5;
  return S.grid[gy * S.GN + gx];
}
function getChunk(cx, cy) {
  const key = cx + "," + cy + "," + S.scale;
  let c = chunkCache.get(key);
  if (c) return c;
  if (chunkCache.size > 80) chunkCache.delete(chunkCache.keys().next().value);
  const px = Math.ceil(CHUNK * S.scale);
  c = document.createElement("canvas"); c.width = c.height = px;
  const g = c.getContext("2d");
  const sc = S.scale, cs = S.cell * sc;
  const x0 = cx * CHUNK, y0 = cy * CHUNK;
  // 바탕: 칸을 조금 겹쳐 그리고 흐리게 섞는다
  const tmp = document.createElement("canvas"); tmp.width = tmp.height = px + cs * 4;
  const tg = tmp.getContext("2d");
  for (let gy = -2; gy < CHUNK / S.cell + 2; gy++) {
    for (let gx = -2; gx < CHUNK / S.cell + 2; gx++) {
      const wx = x0 + gx * S.cell, wy = y0 + gy * S.cell;
      const t = cellAt(wx + 0.5, wy + 0.5);
      const col = TCOL[t];
      const j = (hash(wx * 3, wy * 7) - 0.5) * 18;
      const big = (hash(Math.floor(wx / 8), Math.floor(wy / 8)) - 0.5) * 14;
      tg.fillStyle = `rgb(${col[0] + j + big | 0},${col[1] + j + big | 0},${col[2] + j * 0.6 | 0})`;
      tg.fillRect((gx + 2) * cs, (gy + 2) * cs, cs + 1, cs + 1);
    }
  }
  if ("filter" in g) g.filter = `blur(${Math.max(2, sc * 0.45)}px)`;
  g.drawImage(tmp, -cs * 2, -cs * 2);
  g.filter = "none";
  // 잔디·자갈 무늬
  for (let i = 0; i < CHUNK * CHUNK / 3; i++) {
    const wx = x0 + hash(i, cx * 977 + cy) * CHUNK, wy = y0 + hash(i * 7, cy * 991 + cx) * CHUNK;
    const t = cellAt(wx, wy);
    const sx = (wx - x0) * sc, sy = (wy - y0) * sc;
    if (t === 4 || t === 2) {
      g.strokeStyle = t === 4 ? "rgba(150,170,80,0.45)" : "rgba(30,50,25,0.5)";
      g.lineWidth = Math.max(1, sc * 0.06);
      g.beginPath(); g.moveTo(sx, sy); g.lineTo(sx + (hash(i, 3) - 0.5) * sc * 0.4, sy - sc * 0.35); g.stroke();
    } else if (t === 1 || t === 3) {
      g.fillStyle = t === 1 ? "rgba(90,85,75,0.5)" : "rgba(70,66,60,0.45)";
      g.beginPath(); g.arc(sx, sy, sc * (0.08 + hash(i, 5) * 0.12), 0, TAU); g.fill();
    } else if (t === 5) {
      g.fillStyle = "rgba(30,22,16,0.35)";
      g.fillRect(sx, sy, sc * 0.9, sc * 0.18);
    }
  }
  chunkCache.set(key, c);
  return c;
}

// ── 화면 전환 ──────────────────────────────────
function show(id) {
  for (const s of document.querySelectorAll(".screen")) s.classList.toggle("show", s.id === id);
}
function typeLines(el, lines, gap, done) {
  el.innerHTML = "";
  const spans = lines.map((l) => { const s = document.createElement("span"); s.textContent = l; el.appendChild(s); return s; });
  let i = 0, timer = null, finished = false;
  const next = () => {
    if (i < spans.length) { spans[i++].classList.add("on"); timer = setTimeout(next, gap); }
    else { finished = true; timer = setTimeout(() => done && done(), 1600); }
  };
  next();
  return () => { clearTimeout(timer); if (!finished) { spans.forEach((s) => s.classList.add("on")); i = spans.length; finished = true; timer = setTimeout(() => done && done(), 500); } else { done && done(); done = null; } };
}

const INTRO = [
  "오전 7시 42분. 2호선, 사람으로 꽉 찬 칸.",
  "어젯밤도 야근이었다. 손잡이를 잡은 채 눈을 감았다.",
  "끼이이이익—",
  "몸이 붕 떴고, 모든 게 하얘졌다.",
  "...",
  "물소리. 풀냄새. 차가운 흙.",
];

function buildJobs(el, onPick, small) {
  el.innerHTML = "";
  const names = Object.keys(jobs).length ? Object.keys(jobs) : ["회사원", "간호사", "요리사", "체육교사", "공대생"];
  for (const j of names) {
    const info = jobs[j] || DEFAULT_JOBS[j];
    const d = document.createElement("div");
    d.className = "job" + (j === S.job ? " sel" : "");
    d.innerHTML = `<b><span class="swatch" style="background:${info.color}"></span>${j}</b><p>${info.talent}<br><span style="opacity:.75">주머니: ${info.pocket}</span></p>`;
    d.onclick = () => { S.job = j; for (const x of el.children) x.classList.remove("sel"); d.classList.add("sel"); onPick && onPick(j); };
    el.appendChild(d);
  }
}
const DEFAULT_JOBS = {
  "회사원": { color: "#2d3a4f", talent: "야근으로 단련돼 추위를 조금 더 버틴다", pocket: "휴대폰(배터리 3%), 사원증" },
  "간호사": { color: "#7fb7c9", talent: "쓰러진 사람을 두 배 빨리 일으킨다", pocket: "반창고 2장" },
  "요리사": { color: "#e8e2d4", talent: "열매를 먹어도 배가 더 부르다", pocket: "라이터(가스 조금)" },
  "체육교사": { color: "#3f7a4a", talent: "더 빠르고 오래 달린다", pocket: "호루라기" },
  "공대생": { color: "#7a5b8c", talent: "활비비(나무 비벼 불 피우기)를 기억한다", pocket: "볼펜" },
};
const RANDOM_NAMES = ["김민준", "이서연", "박지훈", "최수빈", "정현우", "강지민", "조영숙", "윤정호", "장미경", "임상철", "한은지", "오동현"];

$("btnStart").onclick = () => {
  Snd.init();
  show("intro");
  const skip = typeLines($("introText"), INTRO, 1500, () => { show("setup"); });
  $("intro").onclick = () => skip();
  setTimeout(() => Snd.play("train", 0.6), 1500 * 2);
};
if (S.token) $("btnContinue").classList.remove("hidden");
$("btnContinue").onclick = () => { Snd.init(); S.pendingNew = false; connect(); show("black"); $("blackText").textContent = "다시 그 강가로..."; };
$("nameInput").value = S.name || RANDOM_NAMES[Math.random() * RANDOM_NAMES.length | 0];
buildJobs($("jobs"));
$("btnBoard").onclick = () => {
  S.name = $("nameInput").value.trim() || RANDOM_NAMES[0];
  localStorage.setItem("seonsa.name", S.name); localStorage.setItem("seonsa.job", S.job);
  S.pendingNew = true;
  show("black");
  typeLines($("blackText"), ["...", "누군가 어깨를 흔든다."], 900);
  connect();
};

// ── 접속 ───────────────────────────────────────
let reconnectDelay = 500;
function connect() {
  if (S.ws && S.ws.readyState <= 1) return;
  const ws = new WebSocket((location.protocol === "https:" ? "wss://" : "ws://") + location.host + "/ws");
  S.ws = ws;
  ws.onopen = () => {
    reconnectDelay = 500;
    ws.send(JSON.stringify({ t: "join", token: S.token, name: S.name, job: S.job, new: S.pendingNew }));
    S.pendingNew = false;
  };
  ws.onmessage = (e) => onMsg(JSON.parse(e.data));
  ws.onclose = () => {
    if (S.joined) toast("서버와 연결이 끊겼다. 다시 잇는 중...", "warn");
    setTimeout(connect, reconnectDelay);
    reconnectDelay = Math.min(5000, reconnectDelay * 2);
  };
}
function send(m) { if (S.ws && S.ws.readyState === 1) S.ws.send(JSON.stringify(m)); }

function decodeTerrain(rows, GN) {
  const g = new Uint8Array(GN * GN);
  rows.forEach((row, y) => {
    let x = 0; const re = /(\d+)([a-z])/g; let m;
    while ((m = re.exec(row))) { const n = +m[1], v = TERRAIN[m[2]]; g.fill(v, y * GN + x, y * GN + x + n); x += n; }
  });
  return g;
}

function onMsg(m) {
  if (m.t === "full") { show("black"); $("blackText").textContent = m.m; return; }
  if (m.t === "token") { S.token = m.token; localStorage.setItem("seonsa.token", m.token); return; }
  if (m.t === "welcome") {
    S.you = m.you; S.world = m; S.cell = m.cell; S.GN = Math.round(m.W / m.cell);
    S.grid = decodeTerrain(m.terrain, S.GN); chunkCache.clear();
    recipes = m.recipes; itemInfo = m.items; jobs = {};
    for (const [k, v] of Object.entries(m.jobs)) jobs[k] = { ...v, pocket: DEFAULT_JOBS[k] ? DEFAULT_JOBS[k].pocket : "" };
    S.res.clear(); S.buckets.clear();
    for (const [id, kind, x, y, amt] of m.res) {
      const r = { id, kind, x, y, amt }; S.res.set(id, r);
      const k = (x / 20 | 0) + "," + (y / 20 | 0);
      if (!S.buckets.has(k)) S.buckets.set(k, []); S.buckets.get(k).push(r);
    }
    S.wreck = m.wreck; S.joined = true; S.memories = m.memories || [];
    return;
  }
  if (m.t === "s") onSnap(m);
}

function onSnap(m) {
  m.at = performance.now();
  S.snaps.push(m);
  if (S.snaps.length > 4) S.snaps.shift();
  if (m.r) for (const [id, amt] of m.r) { const r = S.res.get(id); if (r) r.amt = amt; }
  if (m.g) S.graves = m.g;
  if (m.st) S.structs = m.st;
  if (m.vl) S.villages = m.vl;
  if (m.wx) S.wx = m.wx;
  if (m.an) S.animals = m.an;
  S.fires = m.fi; S.tigers = m.ti;
  const me = m.me;
  const prev = S.me;
  S.me = me;
  if (me) {
    const mine = m.ps.find((p) => p[0] === me.id);
    if (mine && (!S.pos || !prev || prev.id !== me.id || prev.waiting)) S.pos = { x: mine[1], y: mine[2] };
    if (mine) S.serverPos = { x: mine[1], y: mine[2] };
    if (me.alive && !me.waiting && !S.playing && !S.arriving) startPlaying(prev && prev.id === me.id);
    if (!me.alive && !S.deathShown && S.playing) { /* dead 사건에서 처리 */ }
    if (me.alive && me.waiting) {
      show("black");
      $("blackText").textContent = `열차가 달리는 중...\n${Math.max(0, Math.ceil(m.train))}초`;
    }
    if (!me.alive && S.deathShown) {
      $("trainWait").textContent = S.waitingTrain ? `다음 열차까지 ${Math.max(0, Math.ceil(m.train))}초` : `다음 열차는 ${Math.max(0, Math.ceil(m.train))}초 뒤 출발`;
    }
  }
  if (m.ev) for (const e of m.ev) onEvent(e);
  updateHud(m);
}

function startPlaying(resumed) {
  S.playing = true; S.deathShown = false; S.waitingTrain = false;
  show(null);
  $("hud").classList.remove("hidden");
  if (!resumed) {
    S.flash = 1;
    const sn = S.snaps[S.snaps.length - 1];
    banner("...눈을 떴다", sn && sn.night ? "부서진 지하철 칸. 낯선 강가. 사방이 캄캄하다." : "부서진 지하철 칸. 낯선 강가. 해가 기울고 있다.");
    if (!localStorage.getItem("seonsa.helpSeen")) { setTimeout(() => toggleDrawer("help", true), 2500); localStorage.setItem("seonsa.helpSeen", "1"); }
  }
}

// ── 사건 ───────────────────────────────────────
// "토기을(를)" 같은 조사를 받침에 맞게 고친다
const JOSA = { "이(가)": ["이", "가"], "을(를)": ["을", "를"], "은(는)": ["은", "는"], "과(와)": ["과", "와"], "와(과)": ["과", "와"], "으로(로)": ["으로", "로"] };
function josa(text) {
  return String(text).replace(/(이\(가\)|을\(를\)|은\(는\)|과\(와\)|와\(과\)|으로\(로\))/g, (m, _g, off, all) => {
    const before = all.slice(Math.max(0, off - 12), off);
    const hs = before.match(/[가-힣]/g);
    if (!hs) return m;
    const code = hs[hs.length - 1].charCodeAt(0) - 0xac00;
    const jong = code % 28;
    if (m === "으로(로)") return jong === 0 || jong === 8 ? "로" : "으로";
    return JOSA[m][jong ? 0 : 1];
  });
}
function onEvent(e) {
  const k = e.k;
  if (e.m) e.m = josa(e.m);
  if (e.snd) Snd.play(e.snd, k === "growl_far" ? 0.7 : 1);
  switch (k) {
    case "chat": {
      addLog(`<span class="who">${esc(e.name)}</span>: ${esc(e.m)}`);
      S.bubbles.set(e.who, { m: e.m, until: performance.now() + 6000 });
      break;
    }
    case "greet": addLog(`<span class="who">${esc(e.m)}</span>`); S.bubbles.set(e.who, { m: e.m.split(": ").slice(1).join(": ").replace(/"/g, ""), until: performance.now() + 6000 }); break;
    case "memory": S.mem.unshift({ m: e.m, t: clockText() }); if (S.mem.length > 60) S.mem.pop(); addLog(`<span class="mem">기억: ${esc(e.m)}</span>`); renderMemory(); break;
    case "got": Snd.play("pick", 0.8); floatText("+" + e.item); break;
    case "eat": toast(e.m, "info"); break;
    case "arrive": if (S.me && S.me.alive) S.flash = 1; break;
    case "train": addLog(`<span class="sys">${esc(e.m)}</span>`); S.fx.push({ kind: "train", x: e.x2, y: e.y2, t: performance.now() }); break;
    case "dead": onDeath(e); break;
    case "survived":
      Snd.play("dawn");
      banner(S.firstNight ? "첫날 밤을 버텼다" : "또 하룻밤을 버텼다", `${e.n}번째 밤. 동이 튼다.`);
      S.firstNight = false;
      break;
    case "dusk": banner("해가 졌다", "불빛 밖으로 나가지 마라."); addLog(`<span class="sys">${esc(e.m)}</span>`); break;
    case "dawn": addLog(`<span class="sys">${esc(e.m)}</span>`); break;
    case "fx":
      if (e.fx === "spark") { Snd.play("spark"); sparks(e.x, e.y, 10); }
      if (e.fx === "arrow") { Snd.play("pick", 0.5); S.fx.push({ kind: "arrow", x: e.x, y: e.y, x3: e.x3, y3: e.y3, t: performance.now() }); }
      break;
    case "records": S.records = e.data; renderRecords(); break;
    case "weather": case "season": toast(e.m, "warn"); addLog(`<span class="sys">${esc(e.m)}</span>`); break;
    case "death": addLog(`<span class="sys">${esc(e.m)}</span>`); break;
    case "legend": banner("전설", e.m); toast(e.m, "legend"); break;
    case "fire": addLog(`<span class="sys">${esc(e.m)}</span>`); break;
    case "good": if (/불을 붙였다/.test(e.m)) Snd.play("ignite"); toast(e.m, k); break;
    case "hurt": S.shake = 1; toast(e.m, k); break;
    default:
      if (e.m) toast(e.m, k);
      if (["growl", "alarm", "danger", "scream", "attack", "fireout", "sound", "growl_far"].includes(k)) addLog(`<span class="sys">${esc(e.m)}</span>`);
  }
}

function onDeath(e) {
  S.playing = false; S.deathShown = true;
  $("hud").classList.add("hidden");
  const h = Math.floor(e.lived / 3600), mi = Math.floor((e.lived % 3600) / 60);
  $("deathName").textContent = `${e.name} (${e.job})`;
  $("deathInfo").innerHTML = `사인: <b>${esc(e.m)}</b><br>${h ? h + "시간 " : ""}${mi}분 살았다 · 넘긴 밤 ${e.nights}번`;
  $("nameInput2").value = RANDOM_NAMES[Math.random() * RANDOM_NAMES.length | 0];
  buildJobs($("jobs2"), null, true);
  $("btnRespawn").disabled = false;
  setTimeout(() => show("death"), 1800);
  S.shake = 1;
}
$("btnRespawn").onclick = () => {
  S.waitingTrain = true; $("btnRespawn").disabled = true;
  send({ t: "respawn", job: S.job, name: $("nameInput2").value.trim() });
};

// ── HUD ───────────────────────────────────────
function esc(s) { return String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c])); }
function addLog(html) {
  const d = document.createElement("div"); d.innerHTML = html; $("log").appendChild(d);
  while ($("log").children.length > 8) $("log").firstChild.remove();
  setTimeout(() => { d.style.opacity = "0.35"; }, 14000);
}
function toast(m, kind = "info") {
  const d = document.createElement("div"); d.className = "toast " + kind; d.textContent = m; $("toast").appendChild(d);
  while ($("toast").children.length > 3) $("toast").firstChild.remove();
  setTimeout(() => { d.style.opacity = "0"; setTimeout(() => d.remove(), 700); }, kind === "danger" || kind === "alarm" ? 5000 : 3200);
}
function banner(title, sub) {
  const b = $("banner"); b.innerHTML = `<h2>${esc(title)}</h2><p>${esc(sub)}</p>`; b.classList.remove("hidden");
  b.style.animation = "none"; void b.offsetWidth; b.style.animation = "";
  clearTimeout(banner.t); banner.t = setTimeout(() => b.classList.add("hidden"), 4500);
}
function floatText(t) { if (S.pos) S.particles.push({ x: S.pos.x, y: S.pos.y - 1, vx: 0, vy: -1.2, life: 1.2, max: 1.2, text: t }); }
function clockText() {
  const m = S.snaps[S.snaps.length - 1]; if (!m) return "";
  const mins = Math.floor((m.tod / 3600) * 24 * 60) + 6 * 60; // 낮 시작 = 오전 6시
  const hh = Math.floor(mins / 60) % 24, mm = mins % 60;
  return `${m.dayNo}일째 ${String(hh).padStart(2, "0")}:${String(mm).padStart(2, "0")}`;
}
function fmtMin(s) { const m = Math.floor(s / 60); return m >= 1 ? `${m}분` : `${Math.max(0, Math.floor(s))}초`; }

let lastHud = "";
function updateHud(m) {
  const me = m.me; if (!me || !S.playing) return;
  // 시계
  let line;
  if (m.night) line = `<span class="big night">밤</span> · 동트기까지 ${fmtMin(3600 - m.tod)}`;
  else if (m.dusk < 300) line = `<span class="big dusk">해질녘</span> · 해 지기까지 ${fmtMin(m.dusk)}`;
  else line = `<span class="big">낮</span> · 해 지기까지 ${fmtMin(m.dusk)}`;
  const WXN = { clear: "", cloudy: " · 흐림", rain: S.wx.season === "겨울" ? " · 눈" : " · 비", storm: " · 폭우" };
  line += ` <span style="color:var(--dim)">· ${m.dayNo}일째 ${S.wx.season}${WXN[S.wx.w] || ""}${S.wx.flood > 1 ? " · 홍수!" : ""}</span>`;
  const lived = me.lived, lh = Math.floor(lived / 3600), lm = Math.floor((lived % 3600) / 60);
  $("clock").innerHTML = `${line}<br><span style="color:var(--dim)">${esc(me.name)} · ${esc(me.job)} · ${lh ? lh + "시간 " : ""}${lm}분 생존</span>`;
  // 몸
  const bar = (label, v, col) => `<div class="bar"><span>${label}</span><i><b style="width:${clamp(v, 0, 100)}%;background:${col}"></b></i></div>`;
  let state = [];
  if (me.hunger < 20) state.push("배가 고파 힘이 없다");
  if (me.warmth < 25) state.push("몸이 덜덜 떨린다");
  if (me.hp < 35) state.push("피를 많이 흘렸다");
  if (me.inv["가죽옷"]) state.push("가죽옷을 입었다");
  if (me.safe === "shelter") state.push("움막 안: 바람이 막힌다");
  if (me.safe === "fire") state.push("불 곁은 따뜻하다");
  else if (me.safe === "wreck") state.push("열차 칸 안: 맹수는 못 들어온다");
  else if (me.safe === "group") state.push("사람들 곁이라 덜 무섭다");
  let extra = "";
  if (me.torch > 0) extra += `<div class="bar"><span>횃불</span><i><b style="width:${me.torch / 2.4}%;background:#ff9a3c"></b></i></div>`;
  if (me.phoneOn) extra += `<div class="bar"><span>폰</span><i><b style="width:${me.phone / 1.8}%;background:#8fd3ff"></b></i></div>`;
  $("body").innerHTML = bar("체력", me.hp, "#e05a4a") + bar("배", me.hunger, "#d9a441") + bar("체온", me.warmth, me.warmth < 25 ? "#7fb2ff" : "#ff8f5a") +
    bar("기력", me.stamina, "#cfcfcf") + extra + `<div class="state">${state.join(" · ")}</div>`;
  // 쓰러짐
  if (me.downed) { $("downed").classList.remove("hidden"); $("downed").innerHTML = `<b>${Math.ceil(me.downedLeft)}</b>쓰러졌다. 누군가 일으켜 주길...<br><small>말하기(Enter)로 도움을 청할 수 있다</small>`; }
  else $("downed").classList.add("hidden");
  // 목표 안내
  $("goal").textContent = goalText(m);
  // 가방
  const invKey = JSON.stringify(me.inv) + me.torch + (S.selItem || "") + me.phoneOn;
  if (invKey !== lastHud) { lastHud = invKey; renderInv(me); }
  if (!$("craft").classList.contains("hidden")) renderCraft();
}

function myFire(radius = 4) {
  if (!S.pos) return null;
  let best = null, bd = radius;
  for (const f of S.fires) { const d = dist(f[1], f[2], S.pos.x, S.pos.y); if (d < bd) { best = f; bd = d; } }
  return best;
}
function goalText(m) {
  const me = m.me;
  if (me.downed) return "";
  const lit = S.fires.filter((f) => f[4]);
  const anyFire = S.fires.length > 0;
  const nearLit = lit.find((f) => dist(f[1], f[2], S.pos.x, S.pos.y) < f[6]);
  if (m.night) {
    if (nearLit) return nearLit[3] < 150 ? "불이 약해진다! 나뭇가지나 장작을 넣어라" : "불을 꺼뜨리지 말고 날이 밝을 때까지 버텨라";
    if (me.safe === "wreck") return "열차 칸 안은 안전하지만 춥다. 날이 밝을 때까지 버텨라";
    if (me.torch > 0) return "횃불이 꺼지기 전에 불빛으로 돌아가라";
    return lit.length ? "어둠 속은 위험하다. 불빛 쪽으로 가라" : "불이 없다. 열차 칸으로 숨거나 불을 피워라";
  }
  if (!anyFire) {
    if (m.dusk < 600) return "해가 지기 전에 돌 3개, 나뭇가지 4개로 모닥불 자리를 만들자 (C)";
    return "주변을 살펴보자. 나뭇가지, 돌, 마른풀을 모으고 사람들에게 인사해 보자";
  }
  if (!lit.length) return "모닥불에 불을 붙이자: 라이터, 부싯돌+돌날(마른풀 필요), 또는 활비비";
  if (m.dusk < 240) return "곧 해가 진다. 땔감을 챙겨 불 곁으로 가라";
  if (!(me.inv["횃불"] || me.torch)) return "밤에 쓸 땔감을 장작더미에 모으자. 횃불도 하나 만들어 두면 좋다";
  return "땔감을 모아 두자. 해가 지면 불빛 밖은 위험하다";
}

function renderInv(me) {
  const el = $("inv"); el.innerHTML = "";
  const items = Object.entries(me.inv);
  if (me.torch > 0) items.unshift(["__torch", 1]);
  for (const [item, n] of items) {
    const d = document.createElement("div");
    if (item === "__torch") {
      d.className = "slot lit"; d.innerHTML = `<span class="ic">🔥</span>타는 횃불`;
      d.title = "들고 있는 횃불. 맹수가 덮치지 못한다.";
    } else {
      d.className = "slot" + (S.selItem === item ? " sel" : "") + (item === "휴대폰" && me.phoneOn ? " lit" : "");
      d.innerHTML = `<span class="ic">${ICON[item] || "•"}</span>${esc(item)}${n > 1 ? `<span class="n">${n}</span>` : ""}`;
      d.onclick = () => { S.selItem = S.selItem === item ? null : item; lastHud = ""; renderItemMenu(); };
    }
    el.appendChild(d);
  }
  if (!items.length) el.innerHTML = `<div class="slot" style="width:auto;padding:0 14px;color:var(--dim)">빈손</div>`;
  renderItemMenu();
}
function renderItemMenu() {
  const el = $("itemMenu"); const item = S.selItem; const me = S.me;
  if (!item || !me || !me.inv[item]) { el.classList.add("hidden"); S.selItem = null; return; }
  el.classList.remove("hidden");
  const btns = [];
  if (item === "열매" || item === "초코바") btns.push(["먹기", () => send({ t: "use", item })]);
  if (item === "반창고") btns.push(["붙이기", () => send({ t: "use", item })]);
  if (item === "휴대폰") btns.push([me.phoneOn ? "손전등 끄기" : `손전등 켜기 (${me.phone}초)`, () => send({ t: "use", item })]);
  if (item === "호루라기") btns.push([`불기 (${me.whistle}번)`, () => send({ t: "use", item })]);
  const near = nearestPerson(3.5);
  if (near) btns.push([`${near[5]}에게 건네기`, () => send({ t: "give", id: near[0], item })]);
  const f = myFire(3.5);
  if (f && ["나뭇가지", "장작", "마른풀"].includes(item)) btns.push(["불에 넣기", () => send({ t: "fuel", id: f[0], item })]);
  btns.push(["내려놓기", () => { send({ t: "drop", item }); S.selItem = null; }]);
  el.innerHTML = `<p><b>${esc(item)}</b> ${me.inv[item] > 1 ? "× " + me.inv[item] : ""} · ${esc(itemInfo[item] || "")}</p><div class="row"></div>`;
  const row = el.querySelector(".row");
  for (const [label, fn] of btns) { const b = document.createElement("button"); b.textContent = label; b.onclick = () => { fn(); setTimeout(renderItemMenu, 150); }; row.appendChild(b); }
}

function canCraft(name) {
  const me = S.me; const r = recipes[name]; if (!me || !r) return false;
  if (r.job && me.job !== r.job) return false;
  for (const [item, n] of Object.entries(r.need)) {
    let have = me.inv[item] || 0; if (item === "끈") have += me.inv["넥타이"] || 0;
    if (have < n) return false;
  }
  return true;
}
function knowsRecipe(name) {
  const me = S.me, r = recipes[name];
  if (r.invent) return (me.knows || []).includes(name);
  if (r.after) return (me.knows || []).includes(r.after) || !!me.inv[r.after];
  return true;
}
function renderCraft() {
  const me = S.me; if (!me) return;
  let html = `<h3>만들기</h3><p class="hint" style="margin:0 0 6px">현대의 기억을 더듬는다. 재료가 있으면 만들 수 있다.</p>`;
  const mem = S.memories.filter((n) => !(me.mastered || []).includes(n));
  if (mem.length) html += `<p class="hint" style="margin:0 0 6px">💭 <b>기억 조각</b> (${esc(me.job)}): ${mem.map((n) => `<b>${n}</b>`).join(", ")}. 처음 만들 땐 자주 실패한다. 할수록 손에 익는다.</p>`;
  for (const [name, r] of Object.entries(recipes)) {
    if (r.job && me.job !== r.job) continue;
    if (!knowsRecipe(name)) continue;
    const need = Object.entries(r.need).map(([it, n]) => {
      let have = me.inv[it] || 0; if (it === "끈") have += me.inv["넥타이"] || 0;
      return `<span class="${have >= n ? "" : "miss"}">${it} ${have}/${n}</span>`;
    }).join(" · ");
    const ok = canCraft(name);
    const tools = (r.tools || []).map((t) => `<span class="${me.inv[t] ? "" : "miss"}">도구 ${t}</span>`).join(" · ");
    const tags = [r.fire ? "불 곁에서" : "", r.place ? "그 자리에 짓기" : "", r.invent && !(me.mastered || []).includes(name) ? "시제품 (실패할 수 있음)" : "", r.yield > 1 ? `${r.yield}개` : ""].filter(Boolean).join(" · ");
    const flagInput = name === "마을 깃발" ? `<input id="flagName" maxlength="12" placeholder="마을 이름" style="grid-column:1/-1;font:inherit;padding:6px 8px;border-radius:8px;border:1px solid var(--line);background:rgba(255,255,255,0.06);color:var(--ink)">` : "";
    html += `<div class="recipe"><div><b>${ICON[name] || (r.place ? "🔥" : "")} ${name}</b>${tags ? ` <small style="color:var(--ember)">${tags}</small>` : ""}<div class="need">${need}${tools ? " · " + tools : ""}</div></div>
      <button data-r="${name}" ${ok ? "" : "disabled"}>만들기</button><p class="hint">"${esc(r.hint)}"</p>${flagInput}</div>`;
  }
  const key = html;
  if ($("craft").dataset.key !== key && document.activeElement !== $("flagName")) {
    $("craft").innerHTML = html; $("craft").dataset.key = key;
    for (const b of $("craft").querySelectorAll("button[data-r]")) b.onclick = () => send({ t: "craft", r: b.dataset.r, name: $("flagName") ? $("flagName").value.trim() : "" });
  }
}
function renderMemory() {
  const el = $("memory");
  el.innerHTML = `<h3>기억</h3><p class="hint" style="margin:0 0 6px">눈으로 본 일만 기억한다. 누가 무엇을 했는지는 당신이 판단한다.</p>` +
    (S.mem.length ? S.mem.map((x) => `<div class="mem-item"><small>${esc(x.t)}</small>${esc(x.m)}</div>`).join("") : `<p class="hint">아직 본 것이 없다.</p>`);
}
function renderRecords() {
  const r = S.records; const el = $("records");
  if (!r) { el.innerHTML = `<h3>기록</h3><p class="hint">불러오는 중...</p>`; return; }
  const dur = (s) => { const h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60); return (h ? h + "시간 " : "") + m + "분"; };
  el.innerHTML = `<h3>이 땅의 기록</h3>
    <p class="hint" style="margin:4px 0">살아 있는 사람 (오래 산 순)</p>${r.alive.map((a, i) => `<div class="mem-item"><small>${i + 1}</small><b>${esc(a[0])}</b> (${esc(a[1])}) · ${dur(a[2])} · 밤 ${a[3]}번</div>`).join("") || "<p class='hint'>없음</p>"}
    <p class="hint" style="margin:10px 0 4px">발명</p>${r.inventions.map((v) => `<div class="mem-item">🏺 <b>${esc(v.name)}</b> · ${v.day}일째 ${esc(v.season)} · ${esc(v.by)}(${esc(v.job)}) 발명</div>`).join("") || "<p class='hint'>아직 아무도 발명하지 못했다.</p>"}
    <p class="hint" style="margin:10px 0 4px">마을</p>${r.villages.map((v) => `<div class="mem-item">🚩 <b>${esc(v[0])}</b> · ${esc(josa(v[1] + "이(가)"))} ${v[3]}일째 세움 · ${v[2]}명</div>`).join("") || "<p class='hint'>아직 마을이 없다.</p>"}
    <p class="hint" style="margin:10px 0 4px">먼저 간 사람들</p>${r.dead.map((d) => `<div class="mem-item">🪦 <b>${esc(d.name)}</b> (${esc(d.job)}) · ${dur(d.lived)} · ${esc(d.cause)}</div>`).join("") || "<p class='hint'>아직 없다.</p>"}`;
}
function renderHelp() {
  $("help").innerHTML = `<h3>살아남는 법</h3>
  <p><b>목표:</b> 해가 지기 전에 불을 피우고, 호랑이가 도는 첫날 밤을 버텨라. 죽으면 그 캐릭터는 끝이고, 다음 열차로 새 사람이 되어 온다.</p>
  <p><b>이동</b> WASD/방향키 · <b>달리기</b> Shift<br><b>줍기·행동</b> E (오른쪽 아래 목록은 1~9)<br>
  <b>만들기</b> C · <b>기억</b> M · <b>기록</b> K · <b>말하기</b> Enter · <b>휘두르기</b> F · <b>활 쏘기</b> R · <b>휴대폰 손전등</b> L</p>
  <p><b>발명:</b> 예전 직업마다 기억 조각이 있다(만들기 창 위쪽). 처음 만들 땐 자주 실패하지만 할수록 손에 익는다. 이 땅에서 처음 만든 사람의 이름이 기록에 남는다. 남이 만드는 걸 옆에서 보거나, 손에 익힌 사람이 가르쳐 주면 나도 만들 수 있다.</p>
  <p><b>마을:</b> 가죽이 있으면 마을 깃발을 꽂아 마을을 세운다. 마을 사람만 그 마을 창고를 연다. 세운 사람은 사람을 받아들이거나 쫓아낼 수 있다. 움막 안은 덜 춥고 맹수가 못 들어온다.</p>
  <p><b>날씨:</b> 하늘이 흐려지면 곧 비가 온다. 폭우 때는 강물이 불어나 강가의 불과 집을 쓸어 간다. 계절이 바뀌고 겨울은 춥다.</p>
  <p><b>불 피우기:</b> 돌 3 + 나뭇가지 4로 모닥불 자리 → 라이터, 또는 부싯돌+돌날(마른풀 필요), 또는 활비비로 불을 붙인다. 불은 땔감을 넣지 않으면 꺼진다. 나뭇가지 1분, 장작 4분.</p>
  <p><b>밤:</b> 불빛 안, 횃불을 든 사람, 열차 칸 안, 셋 이상 모인 곳은 호랑이가 덮치지 못한다. 어둠 속에서 숨소리가 들리면 바로 불빛으로 뛰어라. 돌창이 있으면 맞설 수 있다.</p>
  <p><b>사람:</b> 처음엔 서로 이름을 모른다. 가까이 가서 인사(G)하면 이름을 알려 준다. 건네기, 훔치기, 쓰러진 사람 일으키기도 할 수 있다. 같이 온 사람들이 모두 좋은 사람은 아닐 수 있다.</p>
  <button id="helpClose">알겠다</button>`;
  $("helpClose").onclick = () => toggleDrawer("help", false);
}
function toggleDrawer(id, force) {
  for (const d of ["craft", "memory", "help", "records"]) {
    const el = $(d);
    const want = d === id ? (force !== undefined ? force : el.classList.contains("hidden")) : false;
    el.classList.toggle("hidden", !want);
  }
  if (id === "craft") { $("craft").dataset.key = ""; renderCraft(); }
  if (id === "memory") renderMemory();
  if (id === "help") renderHelp();
  if (id === "records" && !$("records").classList.contains("hidden")) { send({ t: "records" }); renderRecords(); }
}
$("btnCraft").onclick = () => toggleDrawer("craft");
$("btnMemory").onclick = () => toggleDrawer("memory");
$("btnHelp").onclick = () => toggleDrawer("help");
$("btnRecords").onclick = () => toggleDrawer("records");
$("btnChat").onclick = () => openChat();

// ── 주변 행동 목록 ─────────────────────────────
function curPeople() { const m = S.snaps[S.snaps.length - 1]; return m ? m.ps : []; }
function nearestPerson(r) {
  if (!S.pos || !S.me) return null;
  let best = null, bd = r;
  for (const p of curPeople()) { if (p[0] === S.me.id) continue; const d = dist(p[1], p[2], S.pos.x, S.pos.y); if (d < bd) { best = p; bd = d; } }
  return best;
}
function nearbyRes(r) {
  const out = []; if (!S.pos) return out;
  const bx = S.pos.x / 20 | 0, by = S.pos.y / 20 | 0;
  for (let i = bx - 1; i <= bx + 1; i++) for (let j = by - 1; j <= by + 1; j++) {
    for (const res of S.buckets.get(i + "," + j) || []) { const d = dist(res.x, res.y, S.pos.x, S.pos.y); if (d <= r) out.push([d, res]); }
  }
  return out.sort((a, b) => a[0] - b[0]).map((e) => e[1]);
}
const RES_NAME = { tree: ["나무", "나뭇가지 꺾기"], bush: ["덤불", "열매 따기"], grass: ["풀", "마른풀 뜯기"], stone: ["돌", "돌 줍기"], flint: ["부싯돌", "부싯돌 줍기"], clay: ["진흙", "진흙 파기"] };

function contextActions() {
  const me = S.me; const acts = [];
  if (!me || !me.alive || me.downed || !S.pos) return acts;
  const inv = me.inv;
  // 사람
  const pp = nearestPerson(3.2);
  if (pp) {
    const nm = pp[5];
    if (pp[4] & 2) acts.push([`${nm} 일으켜 세우기`, () => send({ t: "revive", id: pp[0] }), "G"]);
    else {
      acts.push([`${nm}에게 인사하기`, () => send({ t: "greet", id: pp[0] }), "G"]);
      if (dist(pp[1], pp[2], S.pos.x, S.pos.y) < 2.2) acts.push([`${nm}의 주머니 슬쩍하기`, () => send({ t: "steal", id: pp[0] })]);
      const v = S.villages.find((v) => v[0] === me.village);
      if (v && !v[5].includes(pp[0])) acts.push([josa(`${nm}을(를) '${v[1]}'에 받아들이기`), () => send({ t: "invite", id: pp[0] })]);
      if (v && v[4] === me.id && v[5].includes(pp[0])) acts.push([josa(`${nm}을(를) 마을에서 쫓아내기`), () => send({ t: "kick", id: pp[0] })]);
      for (const r of (me.mastered || []).slice(0, 2)) acts.push([`${nm}에게 ${r} 만드는 법 가르치기`, () => send({ t: "teach", id: pp[0], r })]);
    }
  }
  // 불
  const f = myFire(3.5);
  if (f) {
    const [fid, , , fuel, lit, pile] = f;
    if (!lit && fuel > 0) {
      const how = me.torch > 0 ? "횃불로" : me.lighter > 0 ? "라이터로" : inv["활비비"] ? "활비비로" : inv["부싯돌"] && (inv["돌날"] || inv["돌"]) ? "부싯돌로" : null;
      if (how) acts.push([`${how} 불 붙이기`, () => send({ t: "light", id: fid })]);
      else acts.push(["불 붙이기 (도구가 없다)", () => send({ t: "light", id: fid })]);
    }
    if (lit && inv["횃불"]) acts.push(["횃불에 불 옮기기", () => send({ t: "torch", id: fid })]);
    for (const it of ["장작", "나뭇가지"]) if (inv[it]) acts.push([`불에 ${it} 넣기 (${inv[it]})`, () => send({ t: "fuel", id: fid, item: it })]);
    for (const it of ["장작", "나뭇가지"]) if (inv[it] > 0) acts.push([`장작더미에 ${it} 모두 두기`, () => send({ t: "pile_put", id: fid, item: it, n: inv[it] })]);
    for (const it of Object.keys(pile)) acts.push([`장작더미에서 ${it} 가져오기 (${pile[it]})`, () => send({ t: "pile_take", id: fid, item: it, n: 1 })]);
  }
  // 불 곁 요리
  if (f && f[4] && inv["생고기"]) acts.push(["고기 굽기", () => send({ t: "craft", r: "구운 고기" })]);
  if (f && f[4] && inv["생고기"] && inv["열매"] && inv["토기"]) acts.push(["토기에 고기 국 끓이기", () => send({ t: "craft", r: "고기 국" })]);
  // 창고
  for (const st of S.structs) {
    if (st[1] !== "창고" || dist(st[2], st[3], S.pos.x, S.pos.y) > 3.2) continue;
    const sid = st[0];
    for (const it of Object.keys(st[5]).slice(0, 4)) acts.push([`창고에서 ${it} 꺼내기 (${st[5][it]})`, () => send({ t: "store_take", id: sid, item: it, n: 1 })]);
    if (S.selItem && inv[S.selItem]) { const it = S.selItem; acts.push([`창고에 ${it} 모두 넣기`, () => send({ t: "store_put", id: sid, item: it, n: inv[it] })]); }
    else acts.push(["창고에 넣기: 가방에서 물건을 먼저 고르세요", null]);
    break;
  }
  // 활
  if (inv["활"] && inv["화살"]) {
    let near = null, bd = 20;
    for (const a of S.animals) { const d = dist(a[2], a[3], S.pos.x, S.pos.y); if (d < bd) { bd = d; near = a; } }
    if (near) acts.push([`활 쏘기: ${near[1] === "deer" ? "사슴" : "토끼"} ${Math.round(bd)}m`, () => send({ t: "shoot" }), "R"]);
  }
  // 무덤·짐
  for (const g of S.graves) {
    if (dist(g[1], g[2], S.pos.x, S.pos.y) < 2.8 && Object.keys(g[7]).length) {
      acts.push([g[3] ? `${g[3]}의 무덤에서 짐 챙기기` : "떨어진 물건 줍기", () => send({ t: "loot", id: g[0] })]);
      break;
    }
  }
  // 자원
  const rs = nearbyRes(2.6).filter((r) => r.amt > 0);
  const seen = new Set();
  for (const r of rs) {
    if (seen.has(r.kind)) continue; seen.add(r.kind);
    acts.push([(RES_NAME[r.kind] || [r.kind, r.kind + " 줍기"])[1], () => send({ t: "gather", id: r.id })]);
    if (r.kind === "tree" && inv["돌도끼"] && r.amt >= 2) acts.push(["장작 패기 (돌도끼)", () => send({ t: "gather", id: r.id, mode: "log" })]);
  }
  if (!rs.length && !acts.length) { const empty = nearbyRes(2.6)[0]; if (empty) acts.push([`${RES_NAME[empty.kind][0]}: 지금은 남은 게 없다`, null]); }
  // 먹기
  if (me.hunger < 60) for (const it of ["열매", "초코바"]) if (inv[it]) { acts.push([`${it} 먹기`, () => send({ t: "use", item: it })]); break; }
  return acts;
}
let ctxActs = [];
let ctxKey = "";
function renderContext() {
  const acts = contextActions();
  ctxActs = acts;
  const key = acts.map((a) => a[0]).join("|") + (S.me && S.me.act ? "busy" : "");
  if (key === ctxKey) return;
  ctxKey = key;
  const el = $("context"); el.innerHTML = "";
  if (S.me && S.me.act && S.me.act[0] !== "swing") {
    const b = document.createElement("button"); b.innerHTML = `<span class="k">X</span> 하던 일 멈추기`; b.onclick = () => send({ t: "cancel" }); el.appendChild(b);
  }
  acts.slice(0, 9).forEach(([label, fn, hot], i) => {
    const b = document.createElement("button");
    b.className = i === 0 ? "primary" : "";
    b.innerHTML = `<span class="k">${i === 0 ? "E" : i + 1}</span> ${esc(label)}${hot ? ` <kbd>${hot}</kbd>` : ""}`;
    if (fn) b.onclick = () => fn(); else b.disabled = true;
    el.appendChild(b);
  });
}

// ── 입력 ───────────────────────────────────────
const keys = new Set();
function chatOpen() { return !$("chatForm").classList.contains("hidden"); }
function openChat() { $("chatForm").classList.remove("hidden"); $("chatInput").focus(); }
$("chatForm").onsubmit = (e) => {
  e.preventDefault(); const v = $("chatInput").value.trim();
  if (v) send({ t: "chat", m: v });
  $("chatInput").value = ""; $("chatForm").classList.add("hidden"); $("chatInput").blur();
};
$("chatInput").addEventListener("keydown", (e) => { if (e.key === "Escape") { $("chatForm").classList.add("hidden"); e.target.blur(); } e.stopPropagation(); });
window.addEventListener("keydown", (e) => {
  if (e.target.tagName === "INPUT") return;
  if (!S.playing) return;
  const k = e.key.toLowerCase();
  if (k === "enter") { openChat(); e.preventDefault(); return; }
  keys.add(e.code);
  if (e.repeat) return;
  if (k === "e") { const a = ctxActs[0]; if (a && a[1]) a[1](); }
  else if (/^[1-9]$/.test(k)) { const a = ctxActs[+k - 1]; if (a && a[1]) a[1](); }
  else if (k === "c") toggleDrawer("craft");
  else if (k === "m") toggleDrawer("memory");
  else if (k === "h" || k === "?") toggleDrawer("help");
  else if (k === "f") send({ t: "attack" });
  else if (k === "r") send({ t: "shoot" });
  else if (k === "k") toggleDrawer("records");
  else if (k === "l") { if (S.me && S.me.inv["휴대폰"]) send({ t: "use", item: "휴대폰" }); }
  else if (k === "x" || k === "escape") { send({ t: "cancel" }); toggleDrawer("none"); S.selItem = null; renderItemMenu(); }
  else if (k === "g") { const p = nearestPerson(3.2); if (p) send({ t: p[4] & 2 ? "revive" : "greet", id: p[0] }); }
});
window.addEventListener("keyup", (e) => keys.delete(e.code));
window.addEventListener("blur", () => keys.clear());

// 터치 조이스틱
const joy = { id: null, x: 0, y: 0, cx: 0, cy: 0 };
let touchRun = false;
$("joy").addEventListener("pointerdown", (e) => {
  joy.id = e.pointerId; const r = $("joy").getBoundingClientRect(); joy.cx = r.left + r.width / 2; joy.cy = r.top + r.height / 2;
  $("joy").setPointerCapture(e.pointerId); moveJoy(e);
});
$("joy").addEventListener("pointermove", (e) => { if (e.pointerId === joy.id) moveJoy(e); });
const endJoy = (e) => { if (e.pointerId === joy.id) { joy.id = null; joy.x = joy.y = 0; $("joyKnob").style.transform = ""; } };
$("joy").addEventListener("pointerup", endJoy); $("joy").addEventListener("pointercancel", endJoy);
function moveJoy(e) {
  let dx = e.clientX - joy.cx, dy = e.clientY - joy.cy; const l = Math.hypot(dx, dy), max = 50;
  if (l > max) { dx = dx / l * max; dy = dy / l * max; }
  joy.x = dx / max; joy.y = dy / max; $("joyKnob").style.transform = `translate(${dx}px,${dy}px)`;
}
$("mRun").onclick = () => { touchRun = !touchRun; $("mRun").classList.toggle("on", touchRun); };
$("mAct").onclick = () => { const a = ctxActs[0]; if (a && a[1]) a[1](); };

function readInput() {
  let x = 0, y = 0;
  if (!chatOpen()) {
    if (keys.has("KeyW") || keys.has("ArrowUp")) y -= 1;
    if (keys.has("KeyS") || keys.has("ArrowDown")) y += 1;
    if (keys.has("KeyA") || keys.has("ArrowLeft")) x -= 1;
    if (keys.has("KeyD") || keys.has("ArrowRight")) x += 1;
  }
  if (joy.id !== null && Math.hypot(joy.x, joy.y) > 0.2) { x = joy.x; y = joy.y; }
  const l = Math.hypot(x, y); if (l > 1) { x /= l; y /= l; }
  const run = keys.has("ShiftLeft") || keys.has("ShiftRight") || touchRun;
  return { x, y, run };
}
function sendInput(now) {
  const inp = readInput();
  if (!S.me || !S.me.alive || S.me.downed) { inp.x = inp.y = 0; }
  S.input = inp;
  const key = inp.x.toFixed(2) + "," + inp.y.toFixed(2) + "," + inp.run;
  if (key !== S.sentInput || (now - S.lastInputSent > 500 && (inp.x || inp.y))) {
    send({ t: "input", x: inp.x, y: inp.y, run: inp.run });
    S.sentInput = key; S.lastInputSent = now;
  }
}

// ── 예측 이동 ──────────────────────────────────
function mySpeed() {
  const me = S.me; let base = 3.6;
  if (S.input.run && me.stamina > 1) base = me.job === "체육교사" ? 6.6 : 6.0;
  const c = cellAt(S.pos.x, S.pos.y);
  if (c === 0) base *= 0.45; else if (c === 2) base *= 0.9;
  if (me.hunger < 20) base *= 0.85; if (me.warmth < 25) base *= 0.8; if (me.hp < 30) base *= 0.85;
  return base;
}
function predict(dt) {
  if (!S.pos || !S.me || !S.me.alive || S.me.downed || S.me.waiting) return;
  const { x, y } = S.input;
  if (x || y) {
    const sp = mySpeed();
    const nx = S.pos.x + x * sp * dt, ny = S.pos.y + y * sp * dt;
    if (cellAt(nx, S.pos.y) !== 5) S.pos.x = nx;
    if (cellAt(S.pos.x, ny) !== 5) S.pos.y = ny;
    S.myFacing = Math.atan2(y, x);
  }
  if (S.serverPos) {
    const err = dist(S.pos.x, S.pos.y, S.serverPos.x, S.serverPos.y);
    if (err > 4) { S.pos.x = S.serverPos.x; S.pos.y = S.serverPos.y; }
    else { const k = x || y ? 0.04 : 0.15; S.pos.x = lerp(S.pos.x, S.serverPos.x, k); S.pos.y = lerp(S.pos.y, S.serverPos.y, k); }
  }
}

// ── 보간 ───────────────────────────────────────
function interpolated() {
  const n = S.snaps.length; if (!n) return { ps: [], ti: [] };
  const renderAt = performance.now() - 110;
  let a = S.snaps[n - 1], b = null;
  for (let i = n - 1; i > 0; i--) { if (S.snaps[i - 1].at <= renderAt) { a = S.snaps[i - 1]; b = S.snaps[i]; break; } }
  if (!b) return { ps: S.snaps[n - 1].ps, ti: S.snaps[n - 1].ti };
  const t = clamp((renderAt - a.at) / Math.max(1, b.at - a.at), 0, 1.2);
  const mix = (la, lb) => {
    const map = new Map(la.map((e) => [e[0], e]));
    return lb.map((e) => { const o = map.get(e[0]); if (!o) return e; const c = e.slice(); c[1] = lerp(o[1], e[1], t); c[2] = lerp(o[2], e[2], t); return c; });
  };
  return { ps: mix(a.ps, b.ps), ti: mix(a.ti, b.ti) };
}

// ── 그리기 ─────────────────────────────────────
const dark = document.createElement("canvas"); const dctx = dark.getContext("2d");
let W = 0, H = 0, DPR = 1;
function resize() {
  DPR = Math.min(window.devicePixelRatio || 1, 2);
  W = innerWidth; H = innerHeight;
  cv.width = W * DPR; cv.height = H * DPR;
  dark.width = Math.ceil(W / 2); dark.height = Math.ceil(H / 2);
  const s = clamp(Math.min(W, H) / 30, 14, 30);
  if (Math.abs(s - S.scale) > 0.5) { S.scale = s; chunkCache.clear(); }
}
addEventListener("resize", resize); resize();

let lastT = performance.now();
let ambT = 0;
function frame(now) {
  const dt = Math.min(0.05, (now - lastT) / 1000); lastT = now;
  requestAnimationFrame(frame);
  if (!S.grid || !S.pos) { ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.fillStyle = "#000"; ctx.fillRect(0, 0, cv.width, cv.height); return; }
  if (S.playing) { sendInput(now); predict(dt); renderContext(); }
  draw(now, dt);
  // 바탕 소리
  ambT -= dt;
  const snap = S.snaps[S.snaps.length - 1];
  if (Snd.ac && snap && ambT <= 0) {
    ambT = 0.4 + Math.random() * 1.2;
    if (snap.dark > 0.6) { if (Math.random() < 0.6) Snd.play("cricket", 0.5); } else if (Math.random() < 0.35) Snd.play("chirp", 0.6);
  }
  if (Snd.fireGain) {
    let near = 0; for (const f of S.fires) if (f[4]) near = Math.max(near, 1 - dist(f[1], f[2], S.pos.x, S.pos.y) / 25);
    const crack = near > 0 ? near * (0.05 + (Math.random() < 0.15 ? 0.25 : 0)) : 0;
    Snd.fireGain.gain.setTargetAtTime(crack, Snd.ac.currentTime, 0.02);
    const c = cellAt(S.pos.x, S.pos.y); const rv = Math.abs(S.pos.x - riverX(S.pos.y));
    Snd.ambGain.gain.setTargetAtTime(0.02 + clamp(1 - rv / 60, 0, 1) * 0.12 + (c === 0 ? 0.05 : 0), Snd.ac.currentTime, 0.3);
  }
}
requestAnimationFrame(frame);

function draw(now, dt) {
  const sc = S.scale; const snap = S.snaps[S.snaps.length - 1];
  const darkness = snap ? snap.dark : 0;
  const { ps, ti } = interpolated();
  // 카메라
  let camX = S.pos.x, camY = S.pos.y;
  if (S.shake > 0) { camX += (Math.random() - 0.5) * S.shake * 0.8; camY += (Math.random() - 0.5) * S.shake * 0.8; S.shake = Math.max(0, S.shake - dt * 2); }
  const vw = W / sc, vh = H / sc;
  const left = camX - vw / 2, top = camY - vh / 2;
  const toX = (x) => (x - left) * sc, toY = (y) => (y - top) * sc;
  ctx.setTransform(DPR, 0, 0, DPR, 0, 0);
  ctx.imageSmoothingEnabled = true;
  // 지형
  const c0x = Math.floor(left / CHUNK), c0y = Math.floor(top / CHUNK), c1x = Math.floor((left + vw) / CHUNK), c1y = Math.floor((top + vh) / CHUNK);
  for (let cy = c0y; cy <= c1y; cy++) for (let cx = c0x; cx <= c1x; cx++) {
    const ch = getChunk(cx, cy);
    ctx.drawImage(ch, Math.floor(toX(cx * CHUNK)), Math.floor(toY(cy * CHUNK)), Math.ceil(CHUNK * sc) + 1, Math.ceil(CHUNK * sc) + 1);
  }
  // 강물 물결
  ctx.strokeStyle = "rgba(200,230,255,0.18)"; ctx.lineWidth = Math.max(1, sc * 0.08);
  const tt = now / 1000;
  for (let y = Math.floor(top / 3) * 3; y < top + vh; y += 3) {
    const rx = riverX(y), rw = riverW(y);
    for (let k = -2; k <= 2; k++) {
      const ox = k * rw / 5 + Math.sin(y * 0.7 + k) * 1.2;
      const phase = ((tt * 1.6 + hash(k, y) * 3) % 3);
      const yy = y + phase;
      ctx.beginPath(); ctx.moveTo(toX(rx + ox), toY(yy)); ctx.lineTo(toX(rx + ox + 0.2), toY(yy + 1.1)); ctx.stroke();
    }
  }
  // 열차 잔해
  if (S.wreck) drawWreck(toX, toY, sc);
  // 자원
  const res = [];
  const bx0 = Math.floor(left / 20) - 1, by0 = Math.floor(top / 20) - 1, bx1 = Math.floor((left + vw) / 20) + 1, by1 = Math.floor((top + vh) / 20) + 1;
  for (let i = bx0; i <= bx1; i++) for (let j = by0; j <= by1; j++) for (const r of S.buckets.get(i + "," + j) || []) res.push(r);
  for (const r of res) if (r.kind !== "tree") drawRes(r, toX, toY, sc, now);
  // 홍수
  if (S.wx.flood > 0.2) drawFlood(top, vh, toX, toY, sc, now);
  // 마을 경계와 건물
  for (const v of S.villages) {
    ctx.strokeStyle = "rgba(255,200,120,0.25)"; ctx.setLineDash([8, 8]); ctx.lineWidth = 2;
    ctx.beginPath(); ctx.arc(toX(v[2]), toY(v[3]), 60 * sc, 0, TAU); ctx.stroke(); ctx.setLineDash([]);
  }
  for (const st of S.structs) drawStruct(st, toX, toY, sc, now);
  // 무덤
  for (const g of S.graves) drawGrave(g, toX, toY, sc);
  // 동물
  for (const a of S.animals) drawAnimal(a, toX, toY, sc, now);
  // 불
  for (const f of S.fires) drawFire(f, toX, toY, sc, now);
  // 사람
  const myId = S.me ? S.me.id : null;
  for (const p of ps) {
    const pp = p[0] === myId ? [...p] : p;
    if (p[0] === myId) { pp[1] = S.pos.x; pp[2] = S.pos.y; if (S.input.x || S.input.y) pp[3] = S.myFacing; }
    drawPerson(pp, toX, toY, sc, now, p[0] === myId);
  }
  // 호랑이
  for (const t of ti) drawTiger(t, toX, toY, sc, now);
  // 나무 (사람 위에 덮인다. 가까우면 반투명)
  for (const r of res) if (r.kind === "tree") drawTree(r, toX, toY, sc);
  // 효과
  drawParticles(toX, toY, sc, dt);
  for (const fx of S.fx) {
    const age = (now - fx.t) / 1000; if (age > 3) continue;
    if (fx.kind === "arrow") {
      if (age > 0.35) continue; const k = age / 0.35;
      ctx.strokeStyle = "#e8d8b0"; ctx.lineWidth = 2; ctx.beginPath();
      const ax = lerp(fx.x, fx.x3, k), ay = lerp(fx.y, fx.y3, k);
      ctx.moveTo(toX(ax), toY(ay)); ctx.lineTo(toX(ax - (fx.x3 - fx.x) * 0.08), toY(ay - (fx.y3 - fx.y) * 0.08)); ctx.stroke();
      continue;
    }
    ctx.fillStyle = `rgba(255,255,255,${0.5 * (1 - age / 3)})`; ctx.beginPath(); ctx.arc(toX(fx.x), toY(fx.y), sc * (6 + age * 10), 0, TAU); ctx.fill();
  }
  S.fx = S.fx.filter((fx) => now - fx.t < 3000);
  // 어둠
  if (darkness > 0.01) drawDark(darkness, toX, toY, sc, now, ps);
  // 어둠 위에 보이는 것: 호랑이 눈, 사람 이름, 말풍선
  for (const t of ti) {
    const d = dist(t[1], t[2], S.pos.x, S.pos.y);
    if (darkness > 0.4 && d < 40) {
      const a = clamp(1 - d / 40, 0.15, 1) * (0.6 + 0.4 * Math.sin(now / 300 + t[0]));
      const ex = toX(t[1] + Math.cos(t[3]) * 0.9), ey = toY(t[2] + Math.sin(t[3]) * 0.9);
      const px = -Math.sin(t[3]) * sc * 0.22, py = Math.cos(t[3]) * sc * 0.22;
      ctx.fillStyle = `rgba(255,220,90,${a})`; ctx.shadowColor = "rgba(255,200,60,0.9)"; ctx.shadowBlur = 8;
      ctx.beginPath(); ctx.arc(ex + px, ey + py, sc * 0.09 + 1, 0, TAU); ctx.arc(ex - px, ey - py, sc * 0.09 + 1, 0, TAU); ctx.fill();
      ctx.shadowBlur = 0;
    }
  }
  for (const p of ps) {
    const isMe = p[0] === myId; const x = isMe ? S.pos.x : p[1], y = isMe ? S.pos.y : p[2];
    const visible = darkness < 0.6 || isMe || lightAt(x, y, ps) || dist(x, y, S.pos.x, S.pos.y) < 3;
    if (!visible) continue;
    ctx.font = `${clamp(sc * 0.5, 11, 14)}px sans-serif`;
    ctx.textAlign = "center";
    if (!isMe) {
      ctx.fillStyle = "rgba(0,0,0,0.5)"; const tw = ctx.measureText(p[5]).width;
      ctx.fillRect(toX(x) - tw / 2 - 4, toY(y) - sc * 1.4 - 12, tw + 8, 16);
      ctx.fillStyle = p[4] & 2 ? "#ff8a7a" : "#f3ead8"; ctx.fillText(p[5], toX(x), toY(y) - sc * 1.4);
    }
    const bub = S.bubbles.get(p[0]);
    if (bub && bub.until > performance.now()) drawBubble(bub.m, toX(x), toY(y) - sc * (isMe ? 1.2 : 1.4) - (isMe ? 0 : 18), sc);
    if (isMe && S.me && S.me.act && S.me.act[0] !== "swing") {
      const w = sc * 2.2; ctx.fillStyle = "rgba(0,0,0,0.6)"; ctx.fillRect(toX(x) - w / 2, toY(y) + sc * 1.1, w, 5);
      ctx.fillStyle = "#ff9a3c"; ctx.fillRect(toX(x) - w / 2, toY(y) + sc * 1.1, w * clamp(S.me.act[1], 0, 1), 5);
    }
  }
  // 비·눈
  drawWeather(dt);
  // 도착 섬광
  if (S.flash > 0) { ctx.fillStyle = `rgba(255,255,255,${S.flash})`; ctx.fillRect(0, 0, W, H); S.flash = Math.max(0, S.flash - dt * 0.6); }
  // 해질녘 색
  if (darkness > 0 && darkness < 1) { ctx.fillStyle = `rgba(255,120,40,${0.12 * Math.sin(darkness * Math.PI)})`; ctx.fillRect(0, 0, W, H); }
  // 방향 안내: 화면 밖 모닥불
  for (const f of S.fires) {
    if (!f[4]) continue;
    const sx = toX(f[1]), sy = toY(f[2]);
    if (sx > 0 && sx < W && sy > 0 && sy < H) continue;
    const a = Math.atan2(sy - H / 2, sx - W / 2);
    const r = Math.min(W, H) / 2 - 30;
    const ax = W / 2 + Math.cos(a) * r, ay = H / 2 + Math.sin(a) * r;
    ctx.save(); ctx.translate(ax, ay); ctx.rotate(a);
    ctx.fillStyle = "rgba(255,154,60,0.85)"; ctx.beginPath(); ctx.moveTo(12, 0); ctx.lineTo(-6, -8); ctx.lineTo(-6, 8); ctx.fill(); ctx.restore();
    ctx.fillStyle = "rgba(255,200,150,0.8)"; ctx.font = "12px sans-serif"; ctx.textAlign = "center";
    ctx.fillText(`불 ${Math.round(dist(f[1], f[2], S.pos.x, S.pos.y))}m`, ax - Math.cos(a) * 22, ay - Math.sin(a) * 22 + 4);
  }
}

function lightAt(x, y, ps) {
  for (const f of S.fires) if (f[4] && dist(x, y, f[1], f[2]) < f[6] + 1) return true;
  for (const p of ps) if ((p[4] & 4 || p[4] & 8) && dist(x, y, p[1], p[2]) < 7) return true;
  return false;
}

function drawDark(darkness, toX, toY, sc, now, ps) {
  const dw = dark.width, dh = dark.height, k = dw / W;
  dctx.globalCompositeOperation = "source-over";
  dctx.clearRect(0, 0, dw, dh);
  dctx.fillStyle = `rgba(4,6,18,${0.94 * darkness})`;
  dctx.fillRect(0, 0, dw, dh);
  dctx.globalCompositeOperation = "destination-out";
  const hole = (x, y, r, a = 1) => {
    const g = dctx.createRadialGradient(x * k, y * k, 0, x * k, y * k, r * k);
    g.addColorStop(0, `rgba(0,0,0,${a})`); g.addColorStop(0.55, `rgba(0,0,0,${a * 0.85})`); g.addColorStop(1, "rgba(0,0,0,0)");
    dctx.fillStyle = g; dctx.beginPath(); dctx.arc(x * k, y * k, r * k, 0, TAU); dctx.fill();
  };
  // 내 눈은 아주 조금 보인다
  hole(toX(S.pos.x), toY(S.pos.y), sc * 3.2, 0.55);
  for (const f of S.fires) if (f[4]) { const fl = 1 + Math.sin(now / 90 + f[0]) * 0.03 + Math.random() * 0.03; hole(toX(f[1]), toY(f[2]), sc * (f[6] + 2) * fl, 1); }
  for (const p of ps) {
    const isMe = S.me && p[0] === S.me.id; const x = isMe ? S.pos.x : p[1], y = isMe ? S.pos.y : p[2];
    if (p[4] & 4) hole(toX(x), toY(y), sc * (7 + Math.random() * 0.3), 0.95);
    if (p[4] & 8) { const f = isMe && (S.input.x || S.input.y) ? S.myFacing : p[3]; hole(toX(x + Math.cos(f) * 4), toY(y + Math.sin(f) * 4), sc * 6, 0.8); }
  }
  ctx.setTransform(1, 0, 0, 1, 0, 0);
  ctx.drawImage(dark, 0, 0, cv.width, cv.height);
  ctx.setTransform(DPR, 0, 0, DPR, 0, 0);
  // 따뜻한 불빛
  ctx.globalCompositeOperation = "lighter";
  for (const f of S.fires) if (f[4]) {
    const x = toX(f[1]), y = toY(f[2]), r = sc * (f[6] + 1);
    const g = ctx.createRadialGradient(x, y, 0, x, y, r);
    g.addColorStop(0, `rgba(255,140,40,${0.28 * darkness})`); g.addColorStop(1, "rgba(255,100,20,0)");
    ctx.fillStyle = g; ctx.beginPath(); ctx.arc(x, y, r, 0, TAU); ctx.fill();
  }
  ctx.globalCompositeOperation = "source-over";
}

function drawWreck(toX, toY, sc) {
  const [x, y, ang, len, wid] = S.wreck;
  ctx.save(); ctx.translate(toX(x), toY(y)); ctx.rotate(ang);
  const L = len * sc, Wd = wid * sc;
  ctx.fillStyle = "rgba(0,0,0,0.3)"; ctx.fillRect(-L / 2 + sc * 0.4, -Wd / 2 + sc * 0.5, L, Wd);
  ctx.fillStyle = "#8b9196"; ctx.fillRect(-L / 2, -Wd / 2, L, Wd);
  ctx.fillStyle = "#3aa04a"; ctx.fillRect(-L / 2, -Wd * 0.12, L, Wd * 0.24); // 2호선 초록 띠
  ctx.fillStyle = "#6e7479";
  for (let i = 0; i < 6; i++) ctx.fillRect(-L / 2 + L * (0.06 + i * 0.16), -Wd / 2 + sc * 0.3, L * 0.1, Wd - sc * 0.6);
  ctx.fillStyle = "rgba(90,60,35,0.75)"; // 흙에 묻힌 앞부분
  ctx.beginPath(); ctx.ellipse(L / 2 - sc, 0, sc * 4, Wd * 0.75, 0, 0, TAU); ctx.fill();
  ctx.fillStyle = "rgba(140,70,30,0.35)"; ctx.fillRect(-L / 2, Wd / 2 - sc * 0.6, L * 0.7, sc * 0.6);
  ctx.fillStyle = "#fff"; ctx.font = `bold ${sc * 0.9}px sans-serif`; ctx.textAlign = "center"; ctx.fillText("2", -L * 0.32, sc * 0.3);
  ctx.restore();
}

function drawRes(r, toX, toY, sc, now) {
  const x = toX(r.x), y = toY(r.y); const empty = r.amt <= 0;
  if (x < -40 || y < -40 || x > W + 40 || y > H + 40) return;
  const h = hash(r.id, 7);
  ctx.globalAlpha = empty ? 0.45 : 1;
  if (r.kind === "bush") {
    ctx.fillStyle = "rgba(0,0,0,0.25)"; ctx.beginPath(); ctx.ellipse(x + sc * 0.2, y + sc * 0.3, sc * 0.9, sc * 0.6, 0, 0, TAU); ctx.fill();
    ctx.fillStyle = "#2f5a2a"; ctx.beginPath(); ctx.arc(x, y, sc * 0.8, 0, TAU); ctx.fill();
    ctx.fillStyle = "#3d7334"; ctx.beginPath(); ctx.arc(x - sc * 0.2, y - sc * 0.2, sc * 0.5, 0, TAU); ctx.fill();
    for (let i = 0; i < r.amt; i++) { ctx.fillStyle = "#4a3a9a"; ctx.beginPath(); ctx.arc(x + Math.cos(i * 2.1 + h * 6) * sc * 0.45, y + Math.sin(i * 2.1 + h * 6) * sc * 0.45, sc * 0.14, 0, TAU); ctx.fill(); }
  } else if (r.kind === "grass") {
    ctx.strokeStyle = empty ? "#6b6a40" : "#c9b56a"; ctx.lineWidth = Math.max(1, sc * 0.09);
    for (let i = 0; i < 7; i++) { const a = -Math.PI / 2 + (i - 3) * 0.25; ctx.beginPath(); ctx.moveTo(x, y + sc * 0.2); ctx.lineTo(x + Math.cos(a) * sc * (empty ? 0.3 : 0.75), y + Math.sin(a) * sc * (empty ? 0.3 : 0.75)); ctx.stroke(); }
  } else if (r.kind === "stone") {
    ctx.fillStyle = "rgba(0,0,0,0.25)"; ctx.beginPath(); ctx.ellipse(x + sc * 0.1, y + sc * 0.15, sc * 0.5, sc * 0.35, 0, 0, TAU); ctx.fill();
    ctx.fillStyle = "#9a958c"; ctx.beginPath(); ctx.ellipse(x, y, sc * 0.45, sc * 0.33, h * 3, 0, TAU); ctx.fill();
    if (r.amt > 1) { ctx.fillStyle = "#87827a"; ctx.beginPath(); ctx.ellipse(x + sc * 0.35, y + sc * 0.1, sc * 0.28, sc * 0.2, h, 0, TAU); ctx.fill(); }
  } else if (r.kind === "flint") {
    ctx.fillStyle = "#3b4656"; ctx.beginPath(); ctx.moveTo(x, y - sc * 0.4); ctx.lineTo(x + sc * 0.35, y + sc * 0.1); ctx.lineTo(x - sc * 0.05, y + sc * 0.35); ctx.lineTo(x - sc * 0.35, y); ctx.fill();
    if (!empty && Math.sin(now / 400 + r.id) > 0.7) { ctx.fillStyle = "rgba(220,240,255,0.9)"; ctx.fillRect(x - 1, y - sc * 0.2, 2, 2); }
  }
  ctx.globalAlpha = 1;
}

function drawTree(r, toX, toY, sc) {
  const x = toX(r.x), y = toY(r.y);
  if (x < -60 || y < -60 || x > W + 60 || y > H + 60) return;
  const h = hash(r.id, 3); const R = sc * (1.7 + h * 0.8);
  const near = dist(r.x, r.y, S.pos.x, S.pos.y) < 2.6;
  ctx.fillStyle = "rgba(0,0,0,0.22)"; ctx.beginPath(); ctx.ellipse(x + sc * 0.6, y + sc * 0.8, R, R * 0.7, 0, 0, TAU); ctx.fill();
  ctx.globalAlpha = near ? 0.45 : 0.97;
  const g = 60 + h * 25 | 0;
  ctx.fillStyle = `rgb(28,${g},30)`; ctx.beginPath(); ctx.arc(x, y, R, 0, TAU); ctx.fill();
  ctx.fillStyle = `rgb(40,${g + 18},38)`; ctx.beginPath(); ctx.arc(x - R * 0.25, y - R * 0.25, R * 0.6, 0, TAU); ctx.fill();
  ctx.fillStyle = `rgba(90,${g + 50},70,0.35)`; ctx.beginPath(); ctx.arc(x - R * 0.35, y - R * 0.35, R * 0.28, 0, TAU); ctx.fill();
  ctx.globalAlpha = 1;
  if (near) { // 줍을 수 있는 가지 수
    ctx.strokeStyle = "#7a5a34"; ctx.lineWidth = Math.max(1.5, sc * 0.12);
    for (let i = 0; i < r.amt; i++) { const a = i * 1.7 + h * 5; ctx.beginPath(); ctx.moveTo(x + Math.cos(a) * sc * 0.4, y + Math.sin(a) * sc * 0.4); ctx.lineTo(x + Math.cos(a) * sc * 1.1, y + Math.sin(a) * sc * 1.1); ctx.stroke(); }
  }
}

function drawGrave(g, toX, toY, sc) {
  const x = toX(g[1]), y = toY(g[2]);
  if (g[6] === "drop") {
    ctx.fillStyle = "#a07a4a"; ctx.beginPath(); ctx.arc(x, y, sc * 0.35, 0, TAU); ctx.fill();
    ctx.strokeStyle = "#5a4020"; ctx.lineWidth = 1.5; ctx.stroke();
    return;
  }
  ctx.fillStyle = "#5a4630"; ctx.beginPath(); ctx.ellipse(x, y, sc * 1.1, sc * 0.6, 0, 0, TAU); ctx.fill();
  ctx.fillStyle = "#9a958c"; ctx.fillRect(x - sc * 0.25, y - sc * 0.9, sc * 0.5, sc * 0.6);
  if (dist(g[1], g[2], S.pos.x, S.pos.y) < 6) {
    ctx.fillStyle = "rgba(0,0,0,0.6)"; ctx.font = `${clamp(sc * 0.5, 11, 14)}px sans-serif`; ctx.textAlign = "center";
    const t = `${g[3]} (${g[4]}) · ${Math.floor(g[5] / 60)}분 생존 · ${g[6]}`;
    const tw = ctx.measureText(t).width; ctx.fillRect(x - tw / 2 - 4, y - sc * 1.9 - 12, tw + 8, 16);
    ctx.fillStyle = "#ddd"; ctx.fillText(t, x, y - sc * 1.9);
  }
}

function drawFire(f, toX, toY, sc, now) {
  const [id, fx, fy, fuel, lit, pile] = f; const x = toX(fx), y = toY(fy);
  for (let i = 0; i < 8; i++) { const a = i / 8 * TAU; ctx.fillStyle = "#77736c"; ctx.beginPath(); ctx.arc(x + Math.cos(a) * sc * 0.9, y + Math.sin(a) * sc * 0.9, sc * 0.25, 0, TAU); ctx.fill(); }
  ctx.strokeStyle = lit ? "#3a2412" : "#6b4a2a"; ctx.lineWidth = sc * 0.22;
  for (let i = 0; i < 4; i++) { const a = i * 0.8 + 0.3; ctx.beginPath(); ctx.moveTo(x - Math.cos(a) * sc * 0.6, y - Math.sin(a) * sc * 0.6); ctx.lineTo(x + Math.cos(a) * sc * 0.6, y + Math.sin(a) * sc * 0.6); ctx.stroke(); }
  if (lit) {
    const size = 0.5 + Math.min(fuel, 600) / 600;
    for (let i = 0; i < 3; i++) {
      const fl = Math.sin(now / 70 + i * 2) * 0.15;
      ctx.fillStyle = ["#ff6a1a", "#ffa63a", "#ffe28a"][i];
      ctx.beginPath(); ctx.ellipse(x, y - sc * 0.15 * i, sc * (0.7 - i * 0.18) * size * (1 + fl), sc * (0.9 - i * 0.2) * size * (1 - fl), 0, 0, TAU); ctx.fill();
    }
    if (Math.random() < 0.3) S.particles.push({ x: fx + (Math.random() - 0.5) * 0.6, y: fy, vx: (Math.random() - 0.5) * 0.3, vy: -1 - Math.random(), life: 1.2, max: 1.2, spark: true });
  }
  // 장작더미
  const n = Object.values(pile).reduce((a, b) => a + b, 0);
  if (n > 0) {
    ctx.strokeStyle = "#7a5a34"; ctx.lineWidth = Math.max(2, sc * 0.16);
    for (let i = 0; i < Math.min(n, 12); i++) { const yy = y + sc * 1.6 - (i % 4) * sc * 0.18, xx = x + sc * 1.4 + Math.floor(i / 4) * sc * 0.25; ctx.beginPath(); ctx.moveTo(xx - sc * 0.5, yy); ctx.lineTo(xx + sc * 0.5, yy - sc * 0.1); ctx.stroke(); }
  }
  if (dist(fx, fy, S.pos.x, S.pos.y) < 8) {
    ctx.font = `${clamp(sc * 0.5, 11, 14)}px sans-serif`; ctx.textAlign = "center"; ctx.fillStyle = "rgba(255,220,180,0.85)";
    const pileTxt = n ? ` · 장작더미 ${Object.entries(pile).map(([k, v]) => k + " " + v).join(", ")}` : "";
    ctx.fillText(lit ? `불 ${Math.floor(fuel / 60)}분 ${Math.floor(fuel % 60)}초 남음${pileTxt}` : `꺼진 모닥불 자리${pileTxt}`, x, y + sc * 2.6);
  }
}

function drawPerson(p, toX, toY, sc, now, isMe) {
  const [id, px, py, face, flags, , color, act] = p;
  const x = toX(px), y = toY(py);
  if (x < -40 || y < -40 || x > W + 40 || y > H + 40) return;
  const downed = flags & 2;
  ctx.save(); ctx.translate(x, y);
  ctx.fillStyle = "rgba(0,0,0,0.28)"; ctx.beginPath(); ctx.ellipse(sc * 0.12, sc * 0.2, sc * 0.55, sc * 0.4, 0, 0, TAU); ctx.fill();
  ctx.rotate(face + (downed ? 1.2 : 0));
  const walk = act ? 0 : Math.sin(now / 110 + id) * 0.12;
  const shiver = flags & 32 ? (Math.random() - 0.5) * sc * 0.06 : 0;
  ctx.translate(shiver, 0);
  if (downed) { ctx.fillStyle = "rgba(140,20,20,0.5)"; ctx.beginPath(); ctx.arc(0, 0, sc * 0.9, 0, TAU); ctx.fill(); }
  // 팔
  ctx.fillStyle = color;
  ctx.beginPath(); ctx.ellipse(sc * (0.05 + walk), -sc * 0.42, sc * 0.18, sc * 0.14, 0, 0, TAU); ctx.fill();
  ctx.beginPath(); ctx.ellipse(sc * (0.05 - walk), sc * 0.42, sc * 0.18, sc * 0.14, 0, 0, TAU); ctx.fill();
  // 몸
  ctx.fillStyle = color; ctx.beginPath(); ctx.ellipse(0, 0, sc * 0.32, sc * 0.46, 0, 0, TAU); ctx.fill();
  ctx.strokeStyle = "rgba(0,0,0,0.35)"; ctx.lineWidth = 1; ctx.stroke();
  // 머리
  ctx.fillStyle = "#e3b98f"; ctx.beginPath(); ctx.arc(sc * 0.08, 0, sc * 0.25, 0, TAU); ctx.fill();
  ctx.fillStyle = "#2a1d14"; ctx.beginPath(); ctx.arc(sc * 0.0, 0, sc * 0.24, Math.PI * 0.55, Math.PI * 1.45); ctx.fill();
  // 횃불
  if (flags & 4) {
    ctx.strokeStyle = "#6b4a2a"; ctx.lineWidth = sc * 0.1; ctx.beginPath(); ctx.moveTo(sc * 0.2, sc * 0.45); ctx.lineTo(sc * 0.7, sc * 0.6); ctx.stroke();
    ctx.fillStyle = "#ffb347"; ctx.beginPath(); ctx.arc(sc * 0.75, sc * 0.62, sc * (0.18 + Math.random() * 0.05), 0, TAU); ctx.fill();
  }
  if (flags & 8) { ctx.fillStyle = "#cfe8ff"; ctx.fillRect(sc * 0.35, -sc * 0.5, sc * 0.18, sc * 0.1); }
  if (act === "swing") { ctx.strokeStyle = "rgba(255,255,255,0.6)"; ctx.lineWidth = 2; ctx.beginPath(); ctx.arc(0, 0, sc * 1.4, -0.8, 0.8); ctx.stroke(); }
  ctx.restore();
  if (isMe) { ctx.strokeStyle = "rgba(255,200,120,0.5)"; ctx.lineWidth = 1.5; ctx.beginPath(); ctx.arc(x, y, sc * 0.75, 0, TAU); ctx.stroke(); }
  if (act && act !== "swing" && !isMe) { ctx.fillStyle = "rgba(255,255,255,0.7)"; ctx.font = `${sc * 0.6}px sans-serif`; ctx.textAlign = "center"; ctx.fillText("…", x, y - sc * 0.9); }
}

function drawAnimal(a, toX, toY, sc, now) {
  const [id, kind, ax, ay, face] = a; const x = toX(ax), y = toY(ay);
  if (x < -40 || y < -40 || x > W + 40 || y > H + 40) return;
  ctx.save(); ctx.translate(x, y); ctx.rotate(face);
  if (kind === "rabbit") {
    ctx.fillStyle = "rgba(0,0,0,0.25)"; ctx.beginPath(); ctx.ellipse(sc * 0.05, sc * 0.1, sc * 0.35, sc * 0.22, 0, 0, TAU); ctx.fill();
    ctx.fillStyle = "#a08870"; ctx.beginPath(); ctx.ellipse(0, 0, sc * 0.32, sc * 0.2, 0, 0, TAU); ctx.fill();
    ctx.beginPath(); ctx.arc(sc * 0.3, 0, sc * 0.14, 0, TAU); ctx.fill();
    ctx.fillStyle = "#c9b49a"; ctx.beginPath(); ctx.ellipse(sc * 0.22, -sc * 0.1, sc * 0.16, sc * 0.05, -0.4, 0, TAU); ctx.ellipse(sc * 0.22, sc * 0.1, sc * 0.16, sc * 0.05, 0.4, 0, TAU); ctx.fill();
    ctx.fillStyle = "#eee"; ctx.beginPath(); ctx.arc(-sc * 0.32, 0, sc * 0.07, 0, TAU); ctx.fill();
  } else {
    ctx.fillStyle = "rgba(0,0,0,0.25)"; ctx.beginPath(); ctx.ellipse(sc * 0.15, sc * 0.2, sc * 0.9, sc * 0.4, 0, 0, TAU); ctx.fill();
    ctx.fillStyle = "#a8743e"; ctx.beginPath(); ctx.ellipse(0, 0, sc * 0.85, sc * 0.36, 0, 0, TAU); ctx.fill();
    ctx.fillStyle = "#e8d8c0"; ctx.beginPath(); ctx.arc(-sc * 0.8, 0, sc * 0.12, 0, TAU); ctx.fill();
    ctx.fillStyle = "#9a6834"; ctx.beginPath(); ctx.arc(sc * 0.95, 0, sc * 0.24, 0, TAU); ctx.fill();
    ctx.strokeStyle = "#5a4024"; ctx.lineWidth = Math.max(1, sc * 0.06);
    for (const sgn of [-1, 1]) { ctx.beginPath(); ctx.moveTo(sc * 0.95, sgn * sc * 0.1); ctx.lineTo(sc * 0.8, sgn * sc * 0.5); ctx.lineTo(sc * 0.6, sgn * sc * 0.55); ctx.moveTo(sc * 0.85, sgn * sc * 0.35); ctx.lineTo(sc * 1.05, sgn * sc * 0.5); ctx.stroke(); }
  }
  ctx.restore();
}
function drawStruct(st, toX, toY, sc, now) {
  const [id, kind, sx, sy, owner, inv, vid, name] = st; const x = toX(sx), y = toY(sy);
  if (x < -80 || y < -80 || x > W + 80 || y > H + 80) return;
  if (kind === "움막") {
    const R = sc * 2.6;
    ctx.fillStyle = "rgba(0,0,0,0.3)"; ctx.beginPath(); ctx.arc(x + sc * 0.4, y + sc * 0.5, R, 0, TAU); ctx.fill();
    const near = dist(sx, sy, S.pos.x, S.pos.y) < 2.6;
    ctx.globalAlpha = near ? 0.4 : 1;
    for (let i = 0; i < 3; i++) { ctx.fillStyle = ["#8a6a3a", "#a5834a", "#c19a58"][i]; ctx.beginPath(); ctx.arc(x, y, R * (1 - i * 0.3), 0, TAU); ctx.fill(); }
    ctx.strokeStyle = "rgba(60,40,20,0.6)"; ctx.lineWidth = 1.2;
    for (let i = 0; i < 12; i++) { const a = i / 12 * TAU; ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x + Math.cos(a) * R, y + Math.sin(a) * R); ctx.stroke(); }
    ctx.globalAlpha = 1;
  } else if (kind === "창고") {
    ctx.fillStyle = "rgba(0,0,0,0.3)"; ctx.fillRect(x - sc * 1.1 + 4, y - sc * 0.8 + 5, sc * 2.2, sc * 1.6);
    ctx.fillStyle = "#7a5a34"; ctx.fillRect(x - sc * 1.1, y - sc * 0.8, sc * 2.2, sc * 1.6);
    ctx.strokeStyle = "#4a3418"; ctx.lineWidth = 2; for (let i = 0; i < 5; i++) { ctx.beginPath(); ctx.moveTo(x - sc * 1.1, y - sc * 0.8 + i * sc * 0.4); ctx.lineTo(x + sc * 1.1, y - sc * 0.8 + i * sc * 0.4); ctx.stroke(); }
    const n = Object.values(inv).reduce((a, b) => a + b, 0);
    if (dist(sx, sy, S.pos.x, S.pos.y) < 6) { ctx.fillStyle = "rgba(255,230,190,0.9)"; ctx.font = `${clamp(sc * 0.5, 11, 14)}px sans-serif`; ctx.textAlign = "center"; ctx.fillText(`창고 · ${n}개${vid ? " · 마을 창고" : ""}`, x, y + sc * 1.7); }
  } else if (kind === "마을 깃발") {
    ctx.strokeStyle = "#5a4024"; ctx.lineWidth = sc * 0.15; ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x, y - sc * 2.6); ctx.stroke();
    const wave = Math.sin(now / 300) * sc * 0.15;
    ctx.fillStyle = "#c0392b"; ctx.beginPath(); ctx.moveTo(x, y - sc * 2.6); ctx.lineTo(x + sc * 1.4, y - sc * 2.3 + wave); ctx.lineTo(x, y - sc * 1.9); ctx.fill();
    ctx.fillStyle = "rgba(0,0,0,0.6)"; ctx.font = `bold ${clamp(sc * 0.55, 12, 15)}px sans-serif`; ctx.textAlign = "center";
    const tw = ctx.measureText(name || "").width; ctx.fillRect(x - tw / 2 - 5, y + sc * 0.5, tw + 10, 18);
    ctx.fillStyle = "#ffe3b0"; ctx.fillText(name || "", x, y + sc * 0.5 + 13);
  }
}
function drawFlood(top, vh, toX, toY, sc, now) {
  ctx.fillStyle = "rgba(70,110,140,0.75)";
  ctx.beginPath();
  const y0 = Math.floor(top) - 2, y1 = top + vh + 2;
  for (let y = y0; y <= y1; y += 2) { const x = riverX(y) - riverW(y) / 2 - S.wx.flood; y === y0 ? ctx.moveTo(toX(x), toY(y)) : ctx.lineTo(toX(x), toY(y)); }
  for (let y = y1; y >= y0; y -= 2) ctx.lineTo(toX(riverX(y) + riverW(y) / 2 + S.wx.flood), toY(y));
  ctx.fill();
  ctx.strokeStyle = "rgba(220,235,255,0.35)"; ctx.lineWidth = 2;
  for (let y = y0; y <= y1; y += 4) { const off = ((now / 300 + y) % 4); ctx.beginPath(); ctx.moveTo(toX(riverX(y) - riverW(y) / 2 - S.wx.flood + 1), toY(y + off)); ctx.lineTo(toX(riverX(y) - riverW(y) / 2 - S.wx.flood + 2.5), toY(y + off + 0.6)); ctx.stroke(); }
}
function drawWeather(dt) {
  const w = S.wx.w, snow = S.wx.season === "겨울";
  if (S.wx.season === "겨울") { ctx.fillStyle = "rgba(220,230,255,0.10)"; ctx.fillRect(0, 0, W, H); }
  else if (S.wx.season === "가을") { ctx.fillStyle = "rgba(255,140,40,0.05)"; ctx.fillRect(0, 0, W, H); }
  if (w === "cloudy" || w === "rain" || w === "storm") { ctx.fillStyle = `rgba(20,25,35,${w === "storm" ? 0.3 : w === "rain" ? 0.2 : 0.1})`; ctx.fillRect(0, 0, W, H); }
  const want = w === "storm" ? 420 : w === "rain" ? 220 : 0;
  while (S.rain.length < want) S.rain.push({ x: Math.random() * W, y: Math.random() * H, v: 0.7 + Math.random() * 0.6 });
  if (S.rain.length > want) S.rain.length = want;
  if (!want) return;
  ctx.strokeStyle = snow ? "rgba(255,255,255,0.8)" : "rgba(180,200,230,0.45)"; ctx.fillStyle = "rgba(255,255,255,0.85)"; ctx.lineWidth = 1;
  ctx.beginPath();
  for (const d of S.rain) {
    if (snow) { d.y += 60 * d.v * dt; d.x += Math.sin(d.y / 30) * 0.5; ctx.moveTo(d.x + 1.5, d.y); ctx.arc(d.x, d.y, 1.5, 0, TAU); }
    else { d.y += 900 * d.v * dt; d.x -= 120 * dt; ctx.moveTo(d.x, d.y); ctx.lineTo(d.x - 3, d.y + 14); }
    if (d.y > H) { d.y = -10; d.x = Math.random() * (W + 100); }
  }
  snow ? ctx.fill() : ctx.stroke();
}
function drawTiger(t, toX, toY, sc, now) {
  const [id, tx, ty, face, state] = t; const x = toX(tx), y = toY(ty);
  if (x < -80 || y < -80 || x > W + 80 || y > H + 80) return;
  ctx.save(); ctx.translate(x, y); ctx.rotate(face);
  const L = sc * 2.4, Wd = sc * 0.9; const gait = Math.sin(now / (state === "charge" ? 60 : 160)) * 0.15;
  ctx.fillStyle = "rgba(0,0,0,0.3)"; ctx.beginPath(); ctx.ellipse(sc * 0.2, sc * 0.3, L * 0.55, Wd * 0.7, 0, 0, TAU); ctx.fill();
  ctx.strokeStyle = "#c46a1e"; ctx.lineWidth = sc * 0.18; ctx.beginPath(); ctx.moveTo(-L * 0.45, 0); ctx.quadraticCurveTo(-L * 0.75, Wd * gait * 3, -L * 0.9, Wd * 0.5); ctx.stroke();
  ctx.fillStyle = "#d9782a"; ctx.beginPath(); ctx.ellipse(0, 0, L * 0.5, Wd * 0.55, 0, 0, TAU); ctx.fill();
  ctx.fillStyle = "#1c1209";
  for (let i = -3; i <= 3; i++) { ctx.beginPath(); ctx.ellipse(i * L * 0.11, 0, sc * 0.06, Wd * 0.45, 0, 0, TAU); ctx.fill(); }
  ctx.fillStyle = "#e08a35"; ctx.beginPath(); ctx.arc(L * 0.52, 0, sc * 0.48, 0, TAU); ctx.fill();
  ctx.fillStyle = "#f3e3c8"; ctx.beginPath(); ctx.arc(L * 0.7, 0, sc * 0.2, 0, TAU); ctx.fill();
  ctx.fillStyle = "#d9782a"; ctx.beginPath(); ctx.arc(L * 0.42, -sc * 0.38, sc * 0.14, 0, TAU); ctx.arc(L * 0.42, sc * 0.38, sc * 0.14, 0, TAU); ctx.fill();
  ctx.restore();
}

function drawBubble(text, x, y, sc) {
  ctx.font = `${clamp(sc * 0.55, 12, 15)}px sans-serif`;
  const t = text.length > 34 ? text.slice(0, 33) + "…" : text;
  const w = ctx.measureText(t).width + 14, h = 22;
  ctx.fillStyle = "rgba(250,245,235,0.94)";
  ctx.beginPath(); if (ctx.roundRect) ctx.roundRect(x - w / 2, y - h, w, h, 8); else ctx.rect(x - w / 2, y - h, w, h); ctx.fill();
  ctx.beginPath(); ctx.moveTo(x - 5, y); ctx.lineTo(x + 5, y); ctx.lineTo(x, y + 6); ctx.fill();
  ctx.fillStyle = "#222"; ctx.textAlign = "center"; ctx.fillText(t, x, y - h / 2 + 5);
}

function sparks(x, y, n) { for (let i = 0; i < n; i++) S.particles.push({ x, y, vx: (Math.random() - 0.5) * 4, vy: (Math.random() - 0.5) * 4, life: 0.5, max: 0.5, spark: true }); }
function drawParticles(toX, toY, sc, dt) {
  for (const p of S.particles) {
    p.life -= dt; p.x += p.vx * dt; p.y += p.vy * dt;
    const a = clamp(p.life / p.max, 0, 1);
    if (p.text) { ctx.fillStyle = `rgba(255,230,160,${a})`; ctx.font = `bold ${clamp(sc * 0.55, 12, 16)}px sans-serif`; ctx.textAlign = "center"; ctx.fillText(p.text, toX(p.x), toY(p.y)); }
    else { ctx.fillStyle = `rgba(255,${150 + a * 80 | 0},60,${a})`; ctx.fillRect(toX(p.x), toY(p.y), 2, 2); }
  }
  S.particles = S.particles.filter((p) => p.life > 0);
  if (S.particles.length > 400) S.particles.splice(0, S.particles.length - 400);
}

// 디버그·자동 시험용
window.__seonsa = S;
