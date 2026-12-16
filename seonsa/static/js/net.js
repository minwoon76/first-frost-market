"use strict";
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
  if (m.t === "full") { show("black"); $("black").classList.remove("train"); $("blackText").textContent = m.m; return; }
  if (m.t === "token") { S.token = m.token; localStorage.setItem("seonsa.token", m.token); return; }
  if (m.t === "welcome") {
    S.you = m.you; S.world = m; S.cell = m.cell; S.GN = Math.round(m.W / m.cell);
    S.grid = decodeTerrain(m.terrain, S.GN); chunkCache.clear();
    recipes = m.recipes; itemInfo = m.items; if (m.foods) foods = m.foods; jobs = {};
    if (m.balance) S.balance = m.balance; if (m.food_val) foodVal = m.food_val; if (m.food_risky) foodRisky = m.food_risky; if (m.day_hunger) dayHunger = m.day_hunger;
    if (m.prices) prices = m.prices; if (m.market) market = m.market;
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
  if (m.t === "content") { // 관리자 화면에서 레시피·물건·직업을 바꿨을 때
    if (m.recipes) recipes = m.recipes;
    if (m.items) itemInfo = m.items;
    if (m.foods) foods = m.foods;
    if (m.balance) S.balance = m.balance; if (m.food_val) foodVal = m.food_val; if (m.food_risky) foodRisky = m.food_risky; if (m.day_hunger) dayHunger = m.day_hunger;
    if (m.prices) prices = m.prices; if (m.market) market = m.market;
    if (m.jobs) for (const [k, v] of Object.entries(m.jobs)) jobs[k] = { ...v, pocket: DEFAULT_JOBS[k] ? DEFAULT_JOBS[k].pocket : "" };
    lastHud = ""; ctxKey = ""; spriteCache.clear();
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
  if (m.wx) { S.wx = m.wx; if (m.wx.quake) S.shake = Math.max(S.shake || 0, m.wx.quake === 2 ? 1.4 : 0.25); if (m.wx.typhoon === 2) S.shake = Math.max(S.shake || 0, 0.12); }   // 지진: 땅울림·흔들림
  if (m.wf) S.wf = m.wf;
  if (m.sm) S.sm = m.sm;
  if (m.sp) S.sp = m.sp;
  if (m.lc) S.lc = m.lc;
  if (m.bt) S.bt = m.bt;
  if (m.os) S.os = m.os;
  if (m.ct) S.ct = m.ct;
  if (m.dk) S.dk = m.dk;
  if (m.cv) S.cv = m.cv;
  if (m.sn) S.sn = m.sn;
  if (m.ls) S.ls = m.ls;
  if (m.ff) S.ff = m.ff;
  if (m.fo) S.fo = m.fo;
  if (m.kk) S.kk = m.kk;
  if (m.jb) S.jb = m.jb;
  if (m.jg) S.jg = m.jg;
  if (m.fp) S.fp = m.fp;
  if (m.dp) S.dp = m.dp;
  if (m.mk) S.mk = m.mk;
  if (m.ms) S.ms = m.ms;
  if (m.dr) S.dr = m.dr;
  if ("rb" in m) S.rb = m.rb;
  if ("gr" in m) S.gr = m.gr;
  if ("pg" in m) S.pg = m.pg;
  if ("jy" in m) S.jy = m.jy;   // 저녁연기 (286장)
  if ("yo" in m) S.yo = m.yo;   // 연어 (187장)
  if ("jj" in m) S.jj = m.jj;   // 고추잠자리 (184장)
  if ("sw" in m) S.sw = m.sw;   // 분봉 벌 떼 (179장)   // 팽이 (175장)   // 기러기 떼 (174장)
  if (m.gg) S.gg = m.gg;
  if (m.wl) S.wl = m.wl;
  if (m.an) S.animals = m.an;
  if (m.an) { S.trail = m.tr || null; S.trailP = m.tp || null; S.trailB = m.tb || null; S.trailH = m.th || null; }
  if (m.dg) { S.dogs = m.dg; S.dogTrail = m.dt || null; }
  S.fires = m.fi; S.tigers = m.ti;
  const me = m.me;
  const prev = S.me;
  S.me = me;
  if (me) {
    const mine = m.ps.find((p) => p[0] === me.id);
    if (mine && (!S.pos || !prev || prev.id !== me.id || prev.waiting)) S.pos = { x: mine[1], y: mine[2] };
    if (mine) { S.serverPos = { x: mine[1], y: mine[2] }; if (S.playing && typeof reconcile === "function") { learnSpeed(me); reconcile(me, m.at); } }
    if (me.alive && !me.waiting && !S.playing && !S.arriving && !S.introPlaying) startPlaying(prev && prev.id === me.id);
    if (!me.alive && !S.deathShown && S.playing) { /* dead 사건에서 처리 */ }
    if (me.alive && me.waiting && S.firstBoard) {   // 처음 탄 열차: 사고 장면은 이미 보았다 (playIntro) — 다시 달리지 않는다
      if (!S.introPlaying && !$("black").classList.contains("show")) { show("black"); $("black").classList.remove("train"); }
    } else if (me.alive && me.waiting) {
      show("black"); $("black").classList.add("train");
      S.trainLeft = m.train;
      $("blackText").textContent = `열차가 달리는 중... ${Math.max(0, Math.ceil(m.train))}초`;
    }
    if (!me.alive && S.deathShown && S.waitingTrain) { // 다음 열차에 탔다: 같은 칸이 달리는 장면
      show("black"); $("black").classList.add("train");
      S.trainLeft = m.train;
      $("blackText").textContent = `열차가 달리는 중... ${Math.max(0, Math.ceil(m.train))}초`;
    } else if (!me.alive && S.deathShown) {
      $("trainWait").textContent = S.waitingTrain ? `다음 열차까지 ${Math.max(0, Math.ceil(m.train))}초` : `다음 열차는 ${Math.max(0, Math.ceil(m.train))}초 뒤 출발`;
    }
  }
  if (m.ev) for (const e of m.ev) onEvent(e);
  updateHud(m);
}

function startPlaying(resumed) {
  S.firstBoard = false; S.trainLeft = null; Snd.stopTrain();
  S.playing = true; S.deathShown = false; S.waitingTrain = false;
  if (S.resuming) { resumed = true; S.resuming = false; } // 이어 하기: 깨어나는 장면은 처음 한 번만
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
