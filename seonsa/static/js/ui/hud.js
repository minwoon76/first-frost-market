"use strict";
const SIGN_WORDS = ["호랑이 조심", "물 있음", "먹을 것 나눠요", "도와주세요", "이쪽에 마을", "여기 내 밭"];   // signpost.py SIGNS 와 같은 차례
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
  if (e.m && /다 낚였나 보다/.test(e.m)) GUIDE.fishShift = (GUIDE.fishShift || 0) + 30;   // 이 언저리 물고기가 바닥났다: 낚시 자리를 옮긴다
  if (e.snd) Snd.play(e.snd, k === "growl_far" ? 0.7 : 1);
  switch (k) {
    case "chat": {
      addLog(`<span class="who">${esc(e.name)}</span>: ${esc(e.m)}`);
      S.bubbles.set(e.who, { m: e.m, until: performance.now() + 6000 });
      break;
    }
    case "greet": Snd.play("greet"); addLog(`<span class="who">${esc(e.m)}</span>`); S.bubbles.set(e.who, { m: e.m.split(": ").slice(1).join(": ").replace(/"/g, ""), until: performance.now() + 6000 }); break;
    case "ask": S.ask = S.ask || {}; S.ask[e.who + ":" + e.r] = e.res; S.askHelp = e.res === "help" ? e.who : null; S.askHint = e.hint ? { pid: e.hint, x: e.hx, y: e.hy, r: e.r } : null; break;
    case "memory": S.mem.unshift({ m: e.m, t: clockText() }); if (S.mem.length > 60) S.mem.pop(); addLog(`<span class="mem">기억: ${esc(e.m)}</span>`); renderMemory(); break;
    case "got": Snd.play(gotSound(e.item), 0.9); floatText("+" + e.item); flyToBag(e.item); break;
    case "eat": Snd.play("eat"); toast(e.m, "info"); break;
    case "arrive": if (S.me && S.me.alive) S.flash = 1; S.auto = null; break;   // 열차 칸에서 깨어나면 옛 걸음은 잊는다
    case "train": addLog(`<span class="sys">${esc(e.m)}</span>`); S.fx.push({ kind: "train", x: e.x2, y: e.y2, t: performance.now() }); break;
    case "dead": onDeath(e); break;
    case "survived":
      Snd.play("dawn");
      banner(S.firstNight ? "첫날 밤을 버텼다" : "또 하룻밤을 버텼다", `${e.n}번째 밤. 동이 튼다.`);
      S.firstNight = false;
      break;
    case "away": {   // 다시 들어왔다: 그동안 있었던 일 (away.py)
      const lines = e.lines || [];
      setTimeout(() => { banner(e.m, lines[0] || ""); Snd.play("dawn", 0.5); }, 1200);
      for (const ln of lines) addLog(`<span class="sys">그동안: ${esc(josa(ln))}</span>`);
      break;
    }
    case "chg": S.chgShow = { s: e.s, nm: e.nm, ok: e.ok, t: performance.now() }; break;   // 칠교 (612장)
    case "bjr": S.bjrShow = { i: e.i, nm: e.nm, seed: e.seed || 0, t: performance.now() }; Snd.play("dawn", 0.35); break;   // 별자리 (583장)
    case "hdbrock": S.hdbRock = performance.now(); Snd.play("pick_stone", 0.7); break;   // 흔들바위 (580장)
    case "treetop": {   // 나무 타기 (599장): 우듬지에서 본 둘레가 지도에 그려진다
      if (typeof mapReveal === "function") mapReveal(e.x, e.y, e.r || 120);
      banner("우듬지", "숲 지붕 너머가 보인다. 지도에 그려졌다.");
      break;
    }
    case "peak": {   // 산마루 (576장): 내려다본 골짜기가 지도에 그려진다
      if (typeof mapReveal === "function") mapReveal(e.x, e.y, e.r || 300);
      banner(e.sun ? "산마루의 해돋이" : "산마루", e.sun ? "산 너머로 해가 솟는다. 골짜기가 지도에 그려졌다." : "골짜기가 한눈에 보인다. 지도에 그려졌다.");
      Snd.play("dawn", 0.6);
      break;
    }
    case "story": {   // 살아온 이야기 (550장)
      const lines = e.lines || [];
      banner(e.m, lines[0] || "");
      for (const ln of lines) addLog(`<span class="sys">지난날: ${esc(josa(ln))}</span>`);
      break;
    }
    case "dusk": banner("해가 졌다", "불빛 밖으로 나가지 마라."); addLog(`<span class="sys">${esc(e.m)}</span>`); break;
    case "dawn": addLog(`<span class="sys">${esc(e.m)}</span>`); break;
    case "fx":
      if (e.fx === "spark") { Snd.play("spark"); sparks(e.x, e.y, 10); }
      if (e.fx === "arrow") { Snd.play("pick", 0.5); S.fx.push({ kind: "arrow", x: e.x, y: e.y, x3: e.x3, y3: e.y3, t: performance.now() }); }
      if (e.fx === "jumak") { S.particles.push({ x: e.x + 1, y: e.y - 1, vx: 0, vy: -0.8, life: 2.2, max: 2.2, text: "+조가비" }); }
      if (e.fx === "neol") { S.fx.push({ kind: "neol", x: e.x, y: e.y, h: e.h || 1, t: performance.now() }); }
      if (e.fx === "bubble") { S.fx.push({ kind: "bubble", x: e.x, y: e.y, n: e.n || 12, ice: e.ice, sun: e.sun, t: performance.now() }); }
      if (e.fx === "jul") { S.fx.push({ kind: "jul", x: e.x, y: e.y, n: e.n || 4, win: e.win, t: performance.now() }); }
      if (e.fx === "bolt") { S.flash = 0.85; S.fx.push({ kind: "bolt", x: e.x, y: e.y, t: performance.now() }); }
      if (e.fx === "hawk") { Snd.play("pick", 0.3); S.fx.push({ kind: "hawk", x: e.x, y: e.y, x3: e.x3, y3: e.y3, t: performance.now() }); }
      if (e.fx === "stone") { Snd.play("pick", 0.4); S.fx.push({ kind: "stone", x: e.x, y: e.y, x3: e.x3, y3: e.y3, t: performance.now() }); }
      break;
    case "records": S.records = e.data; renderRecords(); break;
    case "dream":
      GUIDE.dreamt = true;
      addLog(`<span class="mem">${esc(e.m)}</span>`);
      if (e.item) { if (!S.memories.includes(e.item)) S.memories.push(e.item); banner("꿈에서 떠올랐다", e.item); Snd.play("dawn", 0.6); }
      else toast(e.m, "info");
      break;
    case "inherit":
      addLog(`<span class="mem">${esc(e.m)}</span>`);
      if (!S.memories.includes(e.item)) S.memories.push(e.item);
      banner("먼저 간 사람에게 배웠다", e.item); Snd.play("dawn", 0.6);
      break;
    case "weather": case "season": toast(e.m, "warn"); addLog(`<span class="sys">${esc(e.m)}</span>`); break;
    case "death": addLog(`<span class="sys">${esc(e.m)}</span>`); break;
    case "legend": banner("전설", e.m); toast(e.m, "legend"); Snd.play("invent"); break;
    case "fire": addLog(`<span class="sys">${esc(e.m)}</span>`); break;
    case "good":
      if (/만드는 법을 가르쳤다/.test(e.m) && !/에게/.test(e.m)) GUIDE.taught = true;   // 내가 가르친 것만 (본 사람에게 가는 소식은 빼고)
      if (/불을 붙였다/.test(e.m)) Snd.play("ignite");
      else if (/지었다|만들었다|가르쳤다/.test(e.m)) Snd.play("craft");
      else if (/조가비|팔렸다/.test(e.m)) Snd.play("coin");
      else if (/일으켜|받아들였다|잡았다|꽂혔다/.test(e.m)) Snd.play("craft", 0.7);
      toast(e.m, k); break;
    case "hurt": S.shake = 1; Snd.play("hit"); toast(e.m, k); break;
    case "warn": Snd.play("fail", 0.8); toast(e.m, k); break;
    default:
      if (e.m) toast(e.m, k);
      if (["growl", "alarm", "danger", "scream", "attack", "fireout", "sound", "growl_far"].includes(k)) addLog(`<span class="sys">${esc(e.m)}</span>`);
  }
}

// 가방에 들어온 물건마다 다른 손맛. 방금 만들던 것이면 다 만든 소리.
const GOT_SND = { "나뭇가지": "pick_wood", "장작": "pick_wood", "돌": "pick_stone", "부싯돌": "pick_stone", "돌날": "pick_stone", "마른풀": "pick_grass", "열매": "pick_berry", "조가비": "pick_shell", "진흙": "pick_clay" };
function gotSound(item) {
  if (S.lastAct === "craft" && recipes[item]) return "craft";
  return GOT_SND[item] || "pick";
}
function onDeath(e) {
  Snd.play("death"); setPanel(null); S.auto = null;   // 다음 생의 몸이 옛 걸음을 이어 걷지 않게
  S.playing = false; S.deathShown = true;
  $("hud").classList.add("hidden");
  const h = Math.floor(e.lived / 3600), mi = Math.floor((e.lived % 3600) / 60);
  $("deathName").textContent = `${e.name} (${e.job})`;
  $("deathInfo").innerHTML = `사인: <b>${esc(e.m)}</b><br>${h ? h + "시간 " : ""}${mi}분 살았다 · 넘긴 밤 ${e.nights}번`;
  const left = Object.entries(e.left || {}), notes = e.notes || [];
  $("deathLegacy").innerHTML =
    (left.length ? `<div class="legacy-row"><span class="legacy-k">무덤에 남은 짐</span>${left.map(([k, n]) => `<span class="legacy-it">${iconImg(k, "ric")}${esc(k)}${n > 1 ? " " + n : ""}</span>`).join("")}</div>` : "") +
    (notes.length ? `<div class="legacy-row"><span class="legacy-k">무덤 곁에 새긴 그림</span>${notes.map((k) => `<span class="legacy-it">${iconImg(k, "ric")}${esc(k)}</span>`).join("")}</div><p class="fine">다음 사람이 이 무덤을 찾으면 만드는 법을 배울 수 있다. 다음 생의 당신이라도.</p>` : "");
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
  // 같은 줄(숫자만 다른 것 포함)이 최근 세 줄 안에 있으면 새로 쌓지 않고 ×n 으로 센다
  const key = html.replace(/\d+/g, "#");
  for (const d of [...$("log").children].slice(-3)) {
    if (d.dataset.key !== key) continue;
    const n = (+d.dataset.n || 1) + 1; d.dataset.n = n; d.innerHTML = html + ` <b class="xn">×${n}</b>`;
    d.style.opacity = ""; $("log").appendChild(d); clearTimeout(d._fade); d._fade = setTimeout(() => { d.style.opacity = "0.35"; }, 14000);
    return;
  }
  const d = document.createElement("div"); d.innerHTML = html; d.dataset.key = key; $("log").appendChild(d);
  while ($("log").children.length > 8) $("log").firstChild.remove();
  d._fade = setTimeout(() => { d.style.opacity = "0.35"; }, 14000);
}
const TOAST_KINDS = new Set(["danger", "alarm", "attack", "scream"]);   // 글씨는 급할 때만
// 재미 시험 10: 동틀 녘 알림 네댓 개가 한꺼번에 와 앞의 것(장마 소식)이 바로 밀려 사라졌다 → 줄 세워 하나씩, 같은 말은 한 번만
const TOASTQ = [];
function toast(m, kind = "info") {
  if (!TOAST_KINDS.has(kind)) return;
  const now = Date.now(); toast.seen = toast.seen || new Map();
  if (now - (toast.seen.get(m) || 0) < 6000) return; toast.seen.set(m, now);
  if (toast.seen.size > 200) toast.seen.clear();
  const urgent = kind === "danger" || kind === "alarm";
  if (urgent) TOASTQ.unshift([m, kind]); else TOASTQ.push([m, kind]);
  while (TOASTQ.length > 6) { const i = TOASTQ.findLastIndex((q) => q[1] !== "danger" && q[1] !== "alarm"); TOASTQ.splice(i < 0 ? TOASTQ.length - 1 : i, 1); }
  toastPump();
}
function toastPump() {
  if (toastPump.t || !TOASTQ.length) return;
  const [m, kind] = TOASTQ.shift();
  const d = document.createElement("div"); d.className = "toast " + kind; d.textContent = m; $("toast").appendChild(d);
  while ($("toast").children.length > 3) $("toast").firstChild.remove();
  setTimeout(() => { d.style.opacity = "0"; setTimeout(() => d.remove(), 700); }, kind === "danger" || kind === "alarm" ? 5000 : 3200);
  toastPump.t = setTimeout(() => { toastPump.t = null; toastPump(); }, 900);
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
  // 시계: 해·달이 하늘 반원을 따라 움직인다
  let phase, cls, left;
  if (m.night) { phase = "밤"; cls = "night"; left = `동트기까지 ${fmtMin(3600 - m.tod)}`; }
  else if (m.dusk < 300) { phase = "해질녘"; cls = "dusk"; left = `해 지기까지 ${fmtMin(m.dusk)}`; }
  else { phase = "낮"; cls = "day"; left = `해 지기까지 ${fmtMin(m.dusk)}`; }
  const WXN = { rain: S.wx.season === "겨울" ? "눈" : S.wx.jangma ? "장마" : "비", clear: S.wx.ice ? "빙판" : "맑음", cloudy: S.wx.ice ? "흐림 · 빙판" : "흐림", storm: S.wx.jangma ? "장마 폭우" : "폭우" };
  const k = m.night ? clamp((m.tod - 2400) / 1200, 0, 1) : clamp(m.tod / 2400, 0, 1);
  const ang = Math.PI * (1 - k), sx = 30 + Math.cos(ang) * 22, sy = 30 - Math.sin(ang) * 22;
  const orb = m.night
    ? (S.wx.halo ? `<circle cx="${sx}" cy="${sy}" r="12" fill="none" stroke="rgba(235,230,210,0.55)" stroke-width="2.4"/>${S.wx.halo > 1 ? `<circle cx="${sx}" cy="${sy}" r="15.5" fill="none" stroke="rgba(235,230,210,0.35)" stroke-width="1.8"/>` : ""}` : "") + (S.wx.full ? `<circle cx="${sx}" cy="${sy}" r="8.5" fill="#fff3c0" stroke="#2b1d14" stroke-width="2"/><circle cx="${sx - 2.5}" cy="${sy - 1.5}" r="1.6" fill="#e8d9a0"/><circle cx="${sx + 2}" cy="${sy + 2}" r="1.2" fill="#e8d9a0"/>` : `<circle cx="${sx}" cy="${sy}" r="7" fill="#f3ecd2" stroke="#2b1d14" stroke-width="2"/><circle cx="${sx + 3}" cy="${sy - 2}" r="5.5" fill="#33405e"/>`)
    : `<circle cx="${sx}" cy="${sy}" r="7.5" fill="${cls === "dusk" ? "#ff8a3a" : "#ffd25a"}" stroke="#2b1d14" stroke-width="2"/>`;
  const dial = `<svg class="dial ${cls}" viewBox="0 0 60 36" aria-hidden="true"><path d="M6 30 A24 24 0 0 1 54 30" fill="none" stroke="currentColor" stroke-width="3" stroke-dasharray="2 4" stroke-linecap="round"/><line x1="2" y1="31" x2="58" y2="31" stroke="#2b1d14" stroke-width="3" stroke-linecap="round"/>${orb}</svg>`;
  const lived = me.lived, lh = Math.floor(lived / 3600), lm = Math.floor((lived % 3600) / 60);
  $("clock").className = "panel clock " + cls;
  const ck = dial + `<i class="daydots">${"<b></b>".repeat(Math.min(7, m.dayNo))}</i>`;
  if ($("clock").dataset.h !== ck) { $("clock").dataset.h = ck; $("clock").innerHTML = ck; $("clock").title = `${phase} · ${left} · ${m.dayNo}일째${S.wx && S.wx.seol ? " · 설날" : ""}`; }
  // 몸
  const GI = { "더위": "부채", "체력": "__hp", "배": "__food", "체온": "__warm", "기력": "__stam", "횃불": "횃불", "폰": "휴대폰" };
  const bar = (label, v, col, warn) => `<div class="bar gauge${warn ? " warn" : ""}" title="${label}">${iconImg(GI[label] || label, "gic")}<i><b style="width:${clamp(v, 0, 100)}%;background:${col}"></b></i></div>`;
  let state = [];
  if (me.hunger < 20) state.push("배가 고파 힘이 없다");
  if (me.warmth < 25) state.push("몸이 덜덜 떨린다");
  if ((me.heat || 0) >= 70) state.push("땡볕에 머리가 지끈거린다");
  if (me.hp < 35) state.push("피를 많이 흘렸다");
  if (me.inv["가죽옷"]) state.push("가죽옷을 입었다");
  if (me.inv["모시옷"] && S.wx && S.wx.season === "여름") state.push("모시옷을 입었다: 바람이 숭숭, 더위가 덜하다");   // 253장
  if (me.dwSold && S.wx && S.wx.season === "여름") state.push("대보름에 더위를 팔았다: 땡볕이 덜 괴롭다");   // 229장
  if ((me.dwBought || 0) > 0 && S.wx && (S.wx.season === "봄" || S.wx.season === "여름")) state.push(`대보름에 더위를 ${me.dwBought}번 샀다: 올여름 더위가 더하다`);
  if (me.iceCrack) state.push("쩌억! 발밑 얼음이 갈라진다. 어서 뭍으로!"); else if (S.wx && S.wx.thinIce) state.push(me.inv["장대"] ? "강 얼음이 얇다 (장대를 지녔다)" : "강 얼음이 얇다: 살얼음 조심");   // 234장
  if (S.wx && S.wx.mud) state.push(me.inv["나막신"] ? "진창: 나막신을 신었다 (딸깍딸깍)" : "진창: 발이 푹푹 빠져 걸음이 무겁다");   // 226장
  if (me.lynxWarn) state.push(`나뭇가지 위 노란 눈! 스라소니가 노린다 (${Math.ceil(me.lynxWarn[2])}초)`);   // 432장
  if (S.wx && S.wx.hanpa) state.push(S.wx.hanpa === 2 ? "한파! 불 곁을 떠나지 말자" : "내일 한파 · 장작을 넉넉히");   // 431장
  if (S.wx && (S.wx.snowDeep || 0) >= ((S.balance || {})["seolpi.deep_from"] ?? 30)) state.push(me.inv["설피"] ? `눈이 ${S.wx.snowDeep >= 70 ? "허리께까지" : "무릎께까지"} 쌓였다: 설피 덕에 빠지지 않는다` : `눈이 ${S.wx.snowDeep >= 70 ? "허리께까지" : "무릎께까지"} 쌓였다: 걸음마다 푹푹 빠진다 (설피를 엮자)`);   // 260장
  if (me.tickItch) state.push("어딘가 근질근질하다: 진드기가 붙었나? 몸을 살피자");   // 262장
  if (me.jySmoke) state.push(`저녁연기: ${me.jySmoke[2]}쪽 ${Math.round(me.jySmoke[3] / 10) * 10}m (사람 사는 곳)`);   // 286장
  if ((me.fresh || 0) > 0) state.push(`빨래한 옷: 뽀송하다 (${Math.ceil(me.fresh / 60)}분)`);   // 284장
  if ((me.sirFull || 0) > 0) state.push(`시래깃국: 든든하다 (${Math.ceil(me.sirFull / 60)}분)`);   // 274장
  if (S.wx && S.wx.halo) state.push(me.haloDone ? "달무리: 내일 비가 온다. 비 채비를 하자" : "달 둘레에 무리가 졌다. 밖에서 올려다보자");   // 272장
  if (me.newcomer && !(me.majungGot > 0)) state.push("갓 왔다: 먼저 온 사람에게 인사하면 먹을 것을 나눠 받기도 한다");   // 271장
  if ((me.majungBuff || 0) > 0) state.push(`마중 받았다: 한동안 허기가 덜하다 (${Math.ceil(me.majungBuff / 60)}분)`);
  if (me.gorSaved) state.push(`딸랑이 줄: 고라니를 ${me.gorSaved}번 쫓았다`);   // 270장
  if (me.dapDone) state.push("다리밟기: 올해 다리가 튼튼하다. 걸음이 가볍고 뱀독에 덜 붓는다");   // 269장
  else if (me.dapOpen && me.dapNow) state.push(`다리밟기: 오늘 밤 ${me.dapNow}번 건넜다`);
  if (me.gwiDone) state.push("귀밝이술: 올해 귀가 밝다. 불빛 밖에서 호랑이 기척을 멀리서 듣는다");   // 267장
  if (me.ogokLuck) state.push("대보름 오곡밥을 세 집과 나눴다: 올해 곡식이 넉넉하다");   // 266장
  if ((me.odiLips || 0) > 0) state.push("오디 물로 입가가 보랏빛이다. 이웃이 보면 웃음이 터진다");   // 264장
  if ((me.odiCool || 0) > 0) state.push(`오디청 기운: 더위를 덜 탄다 (${Math.ceil(me.odiCool / 60)}분)`);
  if ((me.nok || 0) > 0) state.push(`녹각탕 기운: 추위를 덜 탄다 (${Math.ceil(me.nok / 60)}분)`);   // 259장
  if (S.wx && S.wx.suse) state.push(me.suseSlept ? "섣달그믐 밤: 깜빡 잠들었다... 아침에 눈썹이 세겠다" : "섣달그믐 밤: 자면 눈썹이 센다! 불가에서 묵은해를 지키자");   // 280장
  if (me.suseLuck) state.push("새해 복: 그믐밤을 새웠다. 설날 일이 손에 착착 붙는다");
  if (me.gye && me.gye.m) state.push(`계: 계원 ${me.gye.m.length}명 · 모인 곗돈 ${me.gye.pot} · 다음 차례 ${me.gye.mine ? "나" : me.gye.turn}${me.gyeDue ? " · 오늘 장날, 곗돈을 붓자" : ""}`);   // 278장
  if (me.dong) state.push(`동상: 손발이 얼어 걸음도 손도 굼뜨다 · 따뜻하게 지내면 풀린다 (${Math.round(100 * (me.dongHeal || 0) / ((S.balance || {})["dong.heal"] ?? 600))}%)`);   // 277장
  if ((me.goyak || 0) > 0) state.push(`고약을 붙였다: 상처가 빨리 아문다 (${Math.ceil(me.goyak / 60)}분)`);   // 254장
  if (S.wx && S.wx.otter && S.pos) { const o = S.wx.otter, d = dist(o[0], o[1], S.pos.x, S.pos.y);   // 수달 (257장)
    if (d <= ((S.balance || {})["otter.r"] ?? 15)) state.push("수달이 노는 여울: 물고기가 잘 문다"); else if (d < 120) { const dx = o[0] - S.pos.x, dy = o[1] - S.pos.y, dw = Math.abs(dx) > Math.abs(dy) * 2 ? (dx > 0 ? "동" : "서") : Math.abs(dy) > Math.abs(dx) * 2 ? (dy > 0 ? "남" : "북") : (dy > 0 ? "남" : "북") + (dx > 0 ? "동" : "서"); state.push(`${dw}쪽 ${Math.round(d)}m 여울에 수달이 논다 (물고기가 많은 곳)`); } }
  if ((me.otItch || 0) > 0) state.push(`옻이 올라 근질근질하다 (${Math.ceil(me.otItch / 60)}분)`);   // 225장
  if (S.wx && S.wx.crows && S.wx.crows.length && S.pos) {   // 까마귀 (221장): 멀리 맴도는 떼
    const c = S.wx.crows.slice().sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0], d = dist(c[1], c[2], S.pos.x, S.pos.y);
    if (d > 12 && d < 250) { const dx = c[1] - S.pos.x, dy = c[2] - S.pos.y, dw = Math.abs(dx) > Math.abs(dy) * 2 ? (dx > 0 ? "동" : "서") : Math.abs(dy) > Math.abs(dx) * 2 ? (dy > 0 ? "남" : "북") : (dy > 0 ? "남" : "북") + (dx > 0 ? "동" : "서"); state.push(`${dw}쪽 ${Math.round(d)}m 하늘에 까마귀 떼가 맴돈다${c[3] ? " (유난히 시끄럽다. 호랑이가 곁에 있다!)" : ""}`); }
  }
  if (me.ilsikSoon === 0) state.push("별자리로 보니 오늘 한낮에 불개가 해를 문다 (일식)"); else if (me.ilsikSoon === 1) state.push("별자리로 보니 내일 한낮에 일식이 든다");
  if (me.safe === "shelter") state.push("지붕 아래: 바람이 막힌다");
  if (me.safe === "fire") state.push("불 곁은 따뜻하다");
  else if (me.safe === "wreck") state.push("열차 칸 안: 맹수는 못 들어온다");
  else if (me.safe === "fence") state.push("울타리 안: 호랑이가 못 들어온다");
  else if (me.safe === "group") state.push("사람들 곁이라 덜 무섭다");
  let extra = "";
  if (me.thermo != null) extra += `<div class="bar thermo" title="온도계: ${me.thermo > 0 ? "몸이 데워지는 중" : me.thermo === 0 ? "체온이 그대로다" : `이대로면 ${-me.thermo}분 뒤 얼어 쓰러진다`}" style="font-size:11px;font-weight:700;display:flex;align-items:center;gap:2px;color:${me.thermo > 0 ? "#ffb070" : me.thermo === 0 ? "#e8dcc0" : -me.thermo < 60 ? "#ff6a5a" : "#9cc8ff"}">${iconImg("온도계", "gic")}${me.thermo > 0 ? "▲ 데워짐" : me.thermo === 0 ? "━ 그대로" : `▼ ${-me.thermo}분`}</div>`;   // 온도계 (398장)
  if ((me.heat || 0) > 0) extra += bar("더위", me.heat, "#ff6a2a", me.heat >= 70);   // 불볕더위 (heat.py)
  if (me.torch > 0) extra += me.flashOn ? bar("손전등", me.torch / (((S.balance || {})["flash.time"] ?? 900) / 100), "#f4f0c0") : bar("횃불", me.torch / 2.4, "#ff9a3c");
  if (me.phoneOn) extra += bar("폰", me.phone / 1.8, "#8fd3ff");
  drawMoodBadge(me);
  $("bodyBars").innerHTML = bar("체력", me.hp, "#e8574a", me.hp < 35) + bar("배", me.hunger, "#e7b23e", me.hunger < 20) + bar("체온", me.warmth, me.warmth < 25 ? "#7fb2ff" : "#ff8f5a", me.warmth < 25) +
    bar("기력", me.stamina, "#b9d97a") + extra;
  // 쓰러짐
  if (me.downed) { $("downed").classList.remove("hidden"); $("downed").innerHTML = `<b>${Math.ceil(me.downedLeft)}</b>쓰러졌다. 누군가 일으켜 주길...<br><small>${me.inv && me.inv["붕대"] ? "붕대가 있다. 곁에 맹수가 없으면 이를 악물고 동여맨다..." : "말하기(Enter)로 도움을 청할 수 있다"}</small>`; }   // 붕대 (331장)
  else $("downed").classList.add("hidden");
  // 목표 안내
  const gh = (() => { const g = guideUpdate(m); duskTripNote(m, g); fetchRoom(); nightIdle(m, g); return (g && floodHold(m)) || g; })();
  howtoUpdate();
  const goalHtml = (gh && gh.includes("(") ? josa(gh) : gh) || esc(goalText(m));   // 안내 글의 을(를)·이(가)도 고른다
  if ($("goal").dataset.h !== goalHtml) { $("goal").dataset.h = goalHtml; $("goal").innerHTML = goalHtml; $("goal").classList.toggle("guide", !!gh); }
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
// 계절에 맞춘 큰 목표 (안내 마지막 장 "봄을 기다리며"와 다 마친 뒤에 쓴다)
function seasonGoal(m, short) {
  const sd = (S.balance && S.balance["time.season_days"]) || 6, ssn = (S.wx && S.wx.season) || "", dy = ((m.dayNo || 1) - 1) % (sd * 4) + 1, left = sd * 2 + 1 - dy;   // 한 해: 여름·가을·겨울·봄
  if (ssn === "겨울" && short) return `봄까지 ${Math.max(1, sd * 3 + 1 - dy)}일`;
  if (ssn === "겨울") return `겨울이다. 봄까지 ${Math.max(1, sd * 3 + 1 - dy)}일. 불을 꺼뜨리지 말고 창고의 먹을거리로 버티자. 이웃이 쓰러지면 일으켜 주자`;
  if (ssn === "봄") return "살아남았다! 이제 새 발명을 꿈꾸고, 이웃을 모아 마을을 키우자";
  if (left > 0) return short ? `겨울까지 ${left}일` : `겨울까지 ${left}일. 창고에 먹을거리를, 장작더미에 땔감을 채워 두자`;
  return "곧 겨울이다. 창고와 장작더미를 채우자";
}
function goalText(m) {
  const me = m.me;
  if (me.downed) return "";
  const lit = S.fires.filter((f) => f[4]);
  const anyFire = S.fires.length > 0;
  const nearLit = lit.find((f) => dist(f[1], f[2], S.pos.x, S.pos.y) < f[6]);
  if (me.act && me.act[0] === "sleep" && me.inv["침낭"] && !["fire", "shelter", "wreck", "fence"].includes(me.safe)) return "침낭 속 바깥잠. 호랑이 기척이 가까이 오면 소스라쳐 깬다";
  if (me.act && me.act[0] === "sleep") return "잠든 사이 꿈에서 예전 세상이 떠오른다. 불이 꺼지면 위험하다";
  if (m.night) {
    if (nearLit && nearLit[3] >= 150) return "불 곁은 안전하다. 땔감을 넣고, 졸리면 눈을 붙여라 (꿈에서 발명이 떠오른다)";
    if (nearLit) return nearLit[3] < 150 ? "불이 약해진다! 나뭇가지나 장작을 넣어라" : "불을 꺼뜨리지 말고 날이 밝을 때까지 버텨라";
    if (me.safe === "wreck") return "열차 칸 안은 안전하지만 춥다. 날이 밝을 때까지 버텨라";
    if (me.torch > 0) return "횃불이 꺼지기 전에 불빛으로 돌아가라";
    return lit.length ? "어둠 속은 위험하다. 불빛 쪽으로 가라" : "불이 없다. 열차 칸으로 숨거나 불을 피워라";
  }
  if (!GUIDE.cur && GUIDE.done && GUIDE.done.size >= GUIDE_STEPS.length) return seasonGoal(m);   // 안내를 다 마쳤다: 계절에 맞춘 큰 목표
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
  const el = $("inv"), menu = $("itemMenu"); el.innerHTML = "";
  const items = Object.entries(me.inv);
  if (me.torch > 0) items.unshift(["__torch", 1]);
  for (const [item, n] of items) {
    const d = document.createElement("div");
    if (item === "__torch") {
      d.className = "slot lit"; d.innerHTML = `${iconImg(me.flashOn ? "손전등" : "__torch")}`;
      d.title = me.flashOn ? "켜 둔 손전등. 맹수가 불빛을 꺼린다. 몸은 데워 주지 않는다." : "들고 있는 횃불. 맹수가 덮치지 못한다.";
    } else {
      d.className = "slot" + (S.selItem === item ? " sel" : "") + (item === "휴대폰" && me.phoneOn ? " lit" : "");
      d.innerHTML = `${iconImg(item)}${n > 1 ? `<span class="n">${n}</span>` : ""}`; d.title = `${item} · ${itemInfo[item] || ""}`;
      d.onclick = () => { S.selItem = S.selItem === item ? null : item; lastHud = ""; renderItemMenu(); };
    }
    el.appendChild(d);
  }
  if (!items.length) el.innerHTML = `<div class="slot empty">${iconImg("__bagopen")}</div>`;
  const cnt = Object.entries(me.inv).reduce((a, [k, b]) => a + (k === "조가비" ? 0 : b), 0), cap = me.cap || 30;
  $("btnBag").innerHTML = `${iconImg(S.bagOpen ? "__bagopen" : "__bag", "bic")}<i class="fill" style="height:${clamp(cnt / cap * 100, 0, 100)}%"></i>`;
  $("btnBag").classList.toggle("full", cnt >= cap);
  el.classList.toggle("open", !!S.bagOpen);
  el.appendChild(menu);   // 고른 물건으로 할 일은 가방 안 아래쪽에
  renderItemMenu();
}
function renderItemMenu() {
  const el = $("itemMenu"); const item = S.selItem; const me = S.me;
  if (!item || !me || !me.inv[item]) { el.classList.add("hidden"); S.selItem = null; return; }
  el.classList.remove("hidden");
  const btns = [];
  if (foods.includes(item)) btns.push(["먹기", () => send({ t: "use", item })]);
  if (item === "산삼") btns.push(["먹기", () => send({ t: "use", item })]);
  if (item === "반창고") btns.push(["붙이기", () => send({ t: "use", item })]);
  if (item === "휴대폰") btns.push([me.phoneOn ? "손전등 끄기" : `손전등 켜기 (${me.phone}초)`, () => send({ t: "use", item })]);
  if (item === "민들레 홀씨") btns.push(["후— 불기", () => send({ t: "use", item })]);   // 516장
  if (item === "진주") btns.push(["곁 사람에게 선물하기", () => send({ t: "use", item })]);   // 410장
  if (item === "방독면") btns.push([(me.maskLeft || 0) < ((S.balance || {})["mask.filter"] ?? 900) * 0.5 && inv["숯"] ? "숯 통 갈아 끼우기" : `숯 통 ${Math.round((me.maskLeft || 0) * 100 / ((S.balance || {})["mask.filter"] ?? 900))}% 남음`, () => send({ t: "use", item })]);   // 406장
  if (item === "텐트") btns.push(["앞에 펴기", () => send({ t: "use", item })]);   // 342장
  if (item === "보온병") btns.push([(me.flask || 0) > 0 ? `한 잔 마시기 (${me.flask}잔)` : "불 곁에서 끓인 물 채우기", () => send({ t: "use", item })]);   // 341장
  if (item === "굴뚝") btns.push(["내 집 지붕에 올리기", () => send({ t: "use", item })]);   // 338장
  if (item === "확성기") btns.push([`"다들 모여요!" 외치기 (${me.megaLeft || 0}번${!(me.megaLeft > 0) && me.inv["전지"] ? " · 전지 끼우기" : ""})`, () => send({ t: "use", item })]);   // 337장
  if (item === "호루라기") btns.push([`불기 (${me.whistle}번)`, () => send({ t: "use", item })]);
  const near = nearestPerson(3.5);
  if (near) btns.push([`${near[5]}에게 건네기`, () => send({ t: "give", id: near[0], item })]);
  const f = myFire(3.5);
  if (f && ["나뭇가지", "장작", "마른풀", "숯", "솔방울", "석탄"].includes(item)) btns.push(["불에 넣기", () => send({ t: "fuel", id: f[0], item })]);
  btns.push(["내려놓기", () => { send({ t: "drop", item }); (GUIDE.dropped = GUIDE.dropped || {})[item] = Date.now() + 180000; S.selItem = null; }]);
  el.innerHTML = `<p title="${esc(itemInfo[item] || "")}">${iconImg(item, "ric")}${me.inv[item] > 1 ? `<b>×${me.inv[item]}</b>` : ""}</p><div class="row"></div>`;
  const row = el.querySelector(".row");
  const MI = { "먹기": "__eat", "붙이기": "반창고", "불에 넣기": "__fire", "내려놓기": "__drop" };
  for (const [label, fn] of btns) { const b = document.createElement("button"); b.title = label; const k = Object.keys(MI).find((x) => label.startsWith(x)); b.innerHTML = k ? iconImg(MI[k], "aic") : /건네기/.test(label) ? iconImg("__give", "aic") : /손전등|불기/.test(label) ? iconImg(S.selItem, "aic") : esc(label); b.onclick = () => { fn(); setTimeout(renderItemMenu, 150); }; row.appendChild(b); }
}

// 고쳐 짓기: 가까이에 내(또는 우리 마을) 아랫단 집이 있으면 그 집을 고쳐 짓는다
function upgradeTarget(name) {
  const r = recipes[name]; if (!r || !r.upgrade_from || !S.me) return null;
  const near = (st) => st[1] === r.upgrade_from && dist(st[2], st[3], S.pos.x, S.pos.y) < 4;
  return S.structs.find((st) => near(st) && st[4] === S.me.id) || S.structs.find((st) => near(st) && st[6]) || null;   // 내 집이 먼저
}
function recipeNeed(name) {
  const r = recipes[name];
  return r.upgrade_need && (upgradeTarget(name) || (S.me && S.structs.some((st) => st[1] === r.upgrade_from && st[4] === S.me.id))) ? r.upgrade_need : r.need;   // 재미 시험 114: 집에서 멀리 나와 있으면 새로 짓는 재료(가지 8·풀 6·끈 2)를 모으다 가방이 차 마른풀을 내려놓고 줍기를 되풀이 → 내 집이 있으면 고쳐 짓는 재료로 센다
}
// 가판: 직업마다 파는 물건과 값
function stallGoods(st) { const j = jobs[st[8]]; return (j && j.stall && j.stall.goods) || ["*"]; }
function stallSells(st, it) { const g = stallGoods(st); return it !== "조가비" && (g.includes("*") || g.includes(it)); }
function stallPrice(st, it) {
  let v = (prices[it] ?? 1) * market.price_mult;
  if (!stallGoods(st).includes("*")) v *= market.specialty_mult;
  if (S.me && (S.me.scaleStalls || []).includes(st[0])) v *= (S.balance || {})["scale.mult"] ?? 1.25;   // 저울로 다는 가판 (416장)
  return Math.max(1, Math.floor(v + 0.5));
}
// 내 얼굴: 지금 기분이 크게 보이는 작은 얼굴 그림
const MOOD_TEXT = { calm: "괜찮다", happy: "기분이 좋다", tired: "지쳤다", hungry: "배고프다", cold: "춥다", scared: "무섭다", hurt: "아프다", down: "쓰러졌다", sleep: "자는 중" };
let moodPaintAt = 0, moodLast = "";
function drawMoodBadge(me) {
  const mine = curPeople().find((p) => p[0] === me.id); if (!mine) return;
  const mood = mine[8] || "calm", now = performance.now();
  if (mood === moodLast && now - moodPaintAt < 250) return;
  moodPaintAt = now;
  if (mood !== moodLast) { moodLast = mood; $("moodText").textContent = MOOD_TEXT[mood] || ""; $("moodText").className = "m-" + mood; }
  const cv = $("moodCv"); paintPortrait(cv, mine[6], mine[0], Math.PI / 2, mine[4] & ~(4 | 8 | 2), now, mood === "down" || mood === "sleep" ? "hurt" : mood);
}
// 땅에 짓는 것(집·울타리)은 곁의 장작더미와 내 창고에 둔 재료도 쓴다 (서버 build_supplies 와 같은 규칙)
// plan: 안내가 재료를 셀 때는 지금 선 자리가 아니라 내 집 둘레로 센다 (집에 돌아가서 지으면 되니까)
function buildSupply(name, plan) {
  const r = recipes[name], out = {}; if (!r || !r.place || r.place === "fire" || !S.pos) return out;
  const B_ = S.balance || {}, rng = B_["craft.build_supply_range"] ?? 10, rs = Math.max(rng, B_["craft.store_supply_range"] ?? 80), add = (inv) => { for (const [k, v] of Object.entries(inv || {})) out[k] = (out[k] || 0) + v; };
  const home = (r.upgrade_from && S.structs.find((st) => st[4] === S.me.id && st[1] === r.upgrade_from)) || (plan && homeStruct());   // 고쳐 짓기는 집 자리에서 하니 집 둘레로 센다
  const cx = home ? home[2] : S.pos.x, cy = home ? home[3] : S.pos.y;
  if (r.place !== "trap") for (const f of S.fires) if (dist(f[1], f[2], cx, cy) <= rng) add(f[5]);   // 함정은 불에서 떨어져 파니 불 곁 장작더미가 안 닿는다 (재미 시험: 집 장작더미를 셈에 넣어 집↔함정 자리를 반나절 오감)
  for (const st of S.structs) if (st[1] === "창고" && st[4] === S.me.id && dist(st[2], st[3], r.place === "trap" ? S.pos.x : cx, r.place === "trap" ? S.pos.y : cy) <= rs) add(st[5]);
  return out;
}
function leveeShields(x, y) {   // 서버 levee_shields 와 같은 규칙
  const sh = (S.balance || {})["levee.shield"] ?? 14;
  return S.structs.find((st) => st[1] === "둑" && Math.abs(y - st[3]) <= sh && (x > riverX(y)) === (st[2] > riverX(st[3])) && Math.abs(x - riverX(y)) >= Math.abs(st[2] - riverX(st[3])) - 1);
}
// 탈 나기 쉬운 날것(날고사리·날생선·토란…)은 먹기 안내·단추에서 뺀다. 아주 굶주렸을 때 배가 꽤 차는 것만 (재미 시험 108: r34 열째 사람이 배고플 때마다 날고사리(배 2, 배탈 반)를 먹어 배탈 세 번)
function riskyBite(it, me) { return (foodRisky.includes(it) && !(me.hunger < 15 && (foodVal[it] || 0) >= 6)) || (typeof GUIDE !== "undefined" && me.hunger >= 10 && ((it === "약탕" && (GUIDE.cur === "tend" || GUIDE.cur === "medkit" || (me.inv["약탕"] || 0) <= 2)) || (it === "된장" && (GUIDE.cur === "soup" || GUIDE.cur === "jangshare")))); }   // 재미 시험: r34 열여섯째 아픈 이웃에게 건넬 약탕을 배고프다며 먹어 버리고 다시 달였다
function homeStruct() { return S.me && S.structs.find((st) => st[4] === S.me.id && recipes[st[1]] && recipes[st[1]].home); }
function canCraft(name) {
  const me = S.me; const r = recipes[name]; if (!me || !r) return false;
  if (r.job && me.job !== r.job) return false;
  for (const t of r.tools || []) if (!me.inv[t]) return false;
  const sup = buildSupply(name);
  for (const [item, n] of Object.entries(recipeNeed(name))) {
    let have = (me.inv[item] || 0) + (sup[item] || 0); if (item === "끈") have += me.inv["넥타이"] || 0;
    if (have < n) return false;
  }
  return true;
}
function knowsRecipe(name) {
  const me = S.me, r = recipes[name];
  if (r.invent) return (me.knows || []).includes(name);
  if (r.after && r.upgrade_from && S.structs.some((st) => st[4] === me.id && st[1] === r.upgrade_from)) return true;   // 고쳐 지을 집이 있으면 안다
  if (r.after_or && (!!me.inv[r.after_or] || (me.held || []).includes(r.after_or))) return true;   // 793장 소달구지: 말 대신 소
  if (r.after) return (me.knows || []).includes(r.after) || !!me.inv[r.after] || (me.held || []).includes(r.after);   // 쥐어 본 앞 재료 (crafting.note_held)
  return true;
}
// 만들기 창: 글씨 대신 그림 카드. 카드 = 만들 것 그림 + 이름 + 재료 그림과 개수.
// 만들 수 있으면 카드가 밝고, 누르면 바로 만든다. 못 만들면 눌렀을 때 무엇이 모자란지 알려 준다.
function craftWhy(name, blocked) {
  const r = recipes[name], me = S.me;
  if (blocked) return placeBlocked(name) || "여기엔 못 짓는다";
  const miss = Object.entries(recipeNeed(name)).map(([it, n]) => { let h = me.inv[it] || 0; if (it === "끈") h += me.inv["넥타이"] || 0; return h < n ? `${it} ${n - h}` : null; }).filter(Boolean);
  const tools = (r.tools || []).filter((t) => !me.inv[t]).map((t) => `도구 ${t}`);
  return "모자람: " + miss.concat(tools).join(", ");
}
// 지을 자리가 막혔는가 (서버 check_place 와 같은 규칙: 4m 안에 지은 것이 있으면 못 짓는다. 고쳐 짓기는 예외)
function cookerNear(name) {   // 전기밥솥 (347장): 곁에 전기 든 밥솥이 있으면 먹을 것은 불 없이 짓는다
  if (!S.pos || !foods.includes(name)) return null;
  const bl = S.balance || {}, wire = bl["dyn.wire"] ?? 12;
  return S.structs.find((st) => st[1] === "전기밥솥" && dist(st[2], st[3], S.pos.x, S.pos.y) <= (bl["cook.reach"] ?? 3) && (((st[5] || {})["전기"] || 0) >= (bl["cook.cost"] ?? 120) || S.structs.some((o) => ((o[1] === "전봇대" && (o[5] || {})["전기"]) || o[1] === "물레 발전기" || ((o[1] === "바람 발전기" || o[1] === "증기기관") && (o[5] || {})["돈다"])) && dist(o[2], o[3], st[2], st[3]) <= wire))) || null;
}
function solarNear(name) {   // 태양열 조리기 (386장): 맑은 낮 곁이면 먹을 것은 불 없이 짓는다
  if (!S.pos || !foods.includes(name) || !(S.me && S.me.solLive)) return null;
  return S.structs.find((st) => st[1] === "태양열 조리기" && dist(st[2], st[3], S.pos.x, S.pos.y) <= ((S.balance || {})["sol.reach"] ?? 3)) || null;
}
function ovenNear() {   // 전기 오븐 (365장): 곁에 달궈진 오븐
  if (!S.pos) return null;
  const bl = S.balance || {};
  return S.structs.find((st) => st[1] === "전기 오븐" && dist(st[2], st[3], S.pos.x, S.pos.y) <= (bl["oven.reach"] ?? 3) && (((st[5] || {})["전기"] || 0) >= (bl["oven.cost"] ?? 300) || gridNearC(st[2], st[3]))) || null;
}
// 큰물(폭우) 때 잠기는 강가인가: 서버 weather.flooded 와 같은 폭 + 넉넉히 1.5m, 둑 뒤는 괜찮다 (재미 시험 107: r34 열째 사람 흙집·창고·울타리를 강가 9m 에 지었다가 폭우 한 번에 다 쓸려 감)
function floodRisk(x, y) {
  const B_ = S.balance || {}, rx = riverX(y);
  if (Math.abs(x - rx) - riverW(y) / 2 >= (B_["weather.flood_max"] ?? 11) + 1.5) return false;
  return !S.structs.some((st) => st[1] === "둑" && Math.abs(y - st[3]) <= (B_["levee.shield"] ?? 14) && (x > rx) === (st[2] > riverX(st[3])) && Math.abs(x - rx) < Math.abs(st[2] - riverX(st[3])) - 1);
}
function placeBlocked(name) {   // 못 짓는 까닭(글), 지을 수 있으면 ""
  const r = recipes[name];
  if (r && r.oven && S.pos && !ovenNear()) return "달궈진 전기 오븐 곁에서만 굽는다";
  if (r && r.fire && S.pos && !cookerNear(name) && !solarNear(name) && !S.fires.some((f) => f[4] && f[3] > 0 && dist(f[1], f[2], S.pos.x, S.pos.y) < (f[6] || 0) + 3)) return "불 곁에서만 할 수 있다. 타는 불 곁으로 가자";
  if (!r || !r.place || !S.pos) return "";
  if (r.place === "fire") {   // 서버 _start_craft 와 같은 규칙
    const c = cellAt(S.pos.x, S.pos.y);
    if (c === TERRAIN.w || c === TERRAIN.g || c === TERRAIN.c) return "강가 자갈밭은 너무 축축하다. 풀밭으로 올라가자";
    if (inWreck(S.pos.x, S.pos.y)) return "열차 칸 안에서는 불을 못 피운다";
    if (S.fires.some((f) => dist(f[1], f[2], S.pos.x, S.pos.y) < 8)) return "가까이에 이미 모닥불 자리가 있다";
    return "";
  }
  if (r.place === "fence") {   // 서버 check_place 와 같게: 울타리는 4m 규칙 없이, 울타리끼리만 반지름 둘만큼 떨어진다 (재미 시험 71)
    const fr = (S.balance || {})["village.fence_radius"] ?? 5.5;
    return S.structs.some((st) => recipes[st[1]] && recipes[st[1]].place === "fence" && dist(st[2], st[3], S.pos.x, S.pos.y) < fr * 2) ? "가까이에 이미 울타리가 있다" : "";
  }
  if (upgradeTarget(name)) return "";
  if (name === "가마솥" && !S.fires.some((f) => dist(f[1], f[2], S.pos.x, S.pos.y) <= ((S.balance || {})["sot.fire"] ?? 5) - 0.3)) return `가마솥은 모닥불 곁(${(S.balance || {})["sot.fire"] ?? 5}m 안)에 걸어야 끓는다`;   /* 서버 sot_check_place 와 같게 (재미 시험: 빈 자리 틀이 불 8m 밖을 골라 57번 거절) */
  { const B_ = S.balance || {}, edge = Math.abs(S.pos.x - riverX(S.pos.y)) - riverW(S.pos.y) / 2;   /* 서버 check_place 와 같게 (그네·횃대·양수기·발전기 — 빈 자리 틀이 못 짓는 자리를 고르지 않게) */
    if (r.place === "swing" && !nearbyRes((B_["swing.tree"] ?? 5) - 0.3).some((q) => q.kind === "tree")) return `그네는 큰 나무 가지에 맨다. 나무 곁(${B_["swing.tree"] ?? 5}m 안)으로 가자`;
    if (r.place === "torchpost" && S.structs.some((st) => st[1] === "횃대" && dist(st[2], st[3], S.pos.x, S.pos.y) < (B_["torchpost.gap"] ?? 6))) return "곁에 이미 횃대가 있다. 조금 떨어져 세우자";
    if (r.place === "pump" && edge > (B_["pump.bank"] ?? 6) - 0.3 && !S.structs.some((st) => st[1] === "우물" && dist(st[2], st[3], S.pos.x, S.pos.y) <= 7.7)) return "양수기는 강가나 우물 곁에 세운다";
    if (r.place === "dynamo" && S.wx && S.wx.season === "겨울") return "강이 꽁꽁 얼었다. 물레는 얼음이 녹은 뒤에 담그자";
    if (r.place === "dynamo" && edge > (B_["dyn.bank"] ?? 4) - 0.3) return "발전기 물레는 강물에 닿는 강가에 세워야 한다"; }
  if (r.place === "tap" && !S.structs.some((st) => st[1] === "양수기" && dist(st[2], st[3], S.pos.x, S.pos.y) <= ((S.balance || {})["tap.pipe"] ?? 60))) return "수도는 양수기 곁(관을 묻을 수 있는 거리)에 놓는다";   // 수도 (376장)
  if (r.place === "trap" && S.wreck && dist(S.wreck[0], S.wreck[1], S.pos.x, S.pos.y) < ((S.balance || {})["trap.light_gap"] ?? 12) + 6) return "열차 칸 곁은 호랑이가 돌아 다니지 않는다. 숲 쪽 길목에 파자";
  if (r.place === "flag") { const gap = (S.balance || {})["village.min_gap"] ?? 120, v = (S.villages || []).find((v) => dist(v[2], v[3], S.pos.x, S.pos.y) < gap); if (v) return `가까이에 이미 '${v[1]}'이(가) 있다. 그 마을에 들어가거나 더 멀리 가자`; }
  if (r.place === "paddy" && Math.abs(S.pos.x - riverX(S.pos.y)) - riverW(S.pos.y) / 2 > ((S.balance || {})["farm.paddy_reach"] ?? 7)) return "논은 강물을 끌어 댈 수 있는 강가에 일구자";
  if (r.place === "levee") {
    const B_ = S.balance || {}, edge = Math.abs(S.pos.x - riverX(S.pos.y)) - riverW(S.pos.y) / 2, side = S.pos.x > riverX(S.pos.y);
    if (edge > (B_["levee.bank"] ?? 6)) return "둑은 강가에 쌓는다. 물가로 가자";
    if (edge < 0.5) return "물속에는 쌓을 수 없다";
    if (S.structs.some((st) => st[1] === "둑" && Math.abs(st[3] - S.pos.y) < (B_["levee.gap"] ?? 16) && (st[2] > riverX(st[3])) === side)) return "가까이에 이미 둑이 있다";
  }
  if (r.place === "net") {
    if (S.wx && S.wx.season === "겨울") return "강이 꽁꽁 얼었다. 그물은 봄에 치자";
    if (Math.abs(S.pos.x - riverX(S.pos.y)) - riverW(S.pos.y) / 2 > ((S.balance || {})["net.bank"] ?? 3.5)) return "그물은 강가에 쳐야 한다. 물가로 가자";
    if (S.structs.some((st) => st[1] === "그물" && Math.abs(st[3] - S.pos.y) < ((S.balance || {})["net.gap"] ?? 20))) return "곁에 이미 그물이 있다. 강을 따라 더 가서 치자";
  }
  if (r.place === "snare") {
    if (cellAt(S.pos.x, S.pos.y) !== TERRAIN.m) return "올가미는 토끼가 뛰노는 풀밭에 놓자";
    if (S.fires.some((f) => dist(f[1], f[2], S.pos.x, S.pos.y) < ((S.balance || {})["snare.fire_gap"] ?? 12))) return "불 곁엔 토끼가 오지 않는다. 불에서 멀리 떨어진 풀밭에 놓자";
  }
  if (r.place === "ondol") {
    const near = (S.balance || {})["ondol.near"] ?? 3;
    const h = S.structs.find((st) => st[4] === S.me.id && recipes[st[1]] && recipes[st[1]].home && dist(st[2], st[3], S.pos.x, S.pos.y) < (recipes[st[1]].home.radius || 2) + near);
    if (!h) return "구들은 내 집 바로 곁에 놓아야 방바닥이 데워진다";
    if (S.structs.some((st) => st[1] === "구들" && dist(st[2], st[3], h[2], h[3]) < (recipes[h[1]].home.radius || 2) + near)) return "이 집엔 이미 구들이 있다";
    return S.structs.some((st) => st !== h && !(recipes[st[1]] && recipes[st[1]].place === "shelter") && dist(st[2], st[3], S.pos.x, S.pos.y) < 2.5) ? "곁에 다른 것이 있어 아궁이를 낼 수 없다" : "";
  }
  if (r.place === "well") {
    if (Math.abs(S.pos.x - riverX(S.pos.y)) - riverW(S.pos.y) / 2 < ((S.balance || {})["well.river_gap"] ?? 30)) return "강에서 멀리 떨어진 곳에 파야 우물이 쓸모 있다";
    if (S.structs.some((st) => st[1] === "우물" && dist(st[2], st[3], S.pos.x, S.pos.y) < ((S.balance || {})["well.gap"] ?? 40))) return "가까이에 이미 우물이 있다";
  }
  if (r.place === "carving" && cellAt(S.pos.x, S.pos.y) !== TERRAIN.r) return "새김 바위는 바위 언덕(회색 땅)의 너른 바위에 다듬자";
  if (r.place === "beacon") {
    if (cellAt(S.pos.x, S.pos.y) !== TERRAIN.r) return "봉화대는 멀리서 보이는 바위 언덕(회색 땅)에 쌓자";
    if (S.structs.some((st) => st[1] === "봉화대" && dist(st[2], st[3], S.pos.x, S.pos.y) < ((S.balance || {})["beacon.gap"] ?? 150))) return "가까이에 이미 봉화대가 있다";
  }
  if (r.place === "bridge") {
    if (Math.abs(S.pos.x - riverX(S.pos.y)) - riverW(S.pos.y) / 2 > ((S.balance || {})["bridge.bank"] ?? 3)) return "다리는 강가에서 놓는다. 물가로 가자";
    if (name === "징검다리" && riverW(S.pos.y) > ((S.balance || {})["jing.max_w"] ?? 16)) return "징검다리는 강폭이 좁은 여울에 놓는다. 강이 좁아지는 곳을 찾자";
    if (riverW(S.pos.y) > ((S.balance || {})["bridge.max_width"] ?? 30)) return "여기는 강폭이 너무 넓다. 강이 좁아지는 곳을 찾자";
    if (S.structs.some((st) => st[1] === "다리" && Math.abs(st[3] - S.pos.y) < ((S.balance || {})["bridge.gap"] ?? 60))) return "가까이에 이미 다리가 있다";
  }
  if (r.place === "mill") {
    if (S.wx && S.wx.season === "겨울") return "강이 꽁꽁 얼었다. 물레방아는 얼음이 녹은 뒤에 세우자";
    if (Math.abs(S.pos.x - riverX(S.pos.y)) - riverW(S.pos.y) / 2 > ((S.balance || {})["mill.bank"] ?? 3)) return "물레방아는 강물이 바퀴를 돌리는 강가에 세우자";
    if (S.structs.some((st) => st[1] === "물레방아" && dist(st[2], st[3], S.pos.x, S.pos.y) < ((S.balance || {})["mill.gap"] ?? 40))) return "가까이에 이미 물레방아가 있다";
  }
  if (r.place === "trap" && S.fires.some((f) => dist(f[1], f[2], S.pos.x, S.pos.y) < ((S.balance || {})["trap.light_gap"] ?? 12))) return "함정은 불에서 멀리, 호랑이가 다니는 길목에 파야 한다";
  if (r.place === "ditch") {
    if (Math.abs(S.pos.x - riverX(S.pos.y)) - riverW(S.pos.y) / 2 > ((S.balance || {})["ditch.bank"] ?? 5)) return "도랑은 강가에서 판다. 물가로 가자";
    const fed = new Set(S.structs.filter((st) => st[1] === "도랑").map((st) => (st[5] || {})["밭"]));
    if (!S.structs.some((st) => st[1] === "밭" && st[4] === S.me.id && !fed.has(st[0]) && dist(st[2], st[3], S.pos.x, S.pos.y) <= ((S.balance || {})["ditch.reach"] ?? 90))) return "가까이에 물길을 댈 내 밭이 없다 (밭마다 도랑 하나)";
  }
  if (r.place === "naru") {   // 나루터: 강가, 같은 강가엔 떨어져서
    const bl = S.balance || {}, side = S.pos.x > riverX(S.pos.y) ? 1 : -1;
    if (Math.abs(S.pos.x - riverX(S.pos.y)) - riverW(S.pos.y) / 2 > (bl["naru.bank"] ?? 5)) return "나루터는 강가에 짓는다. 물가로 가자";
    if (S.structs.some((st) => st[1] === "나루터" && (st[2] > riverX(st[3]) ? 1 : -1) === side && dist(st[2], st[3], S.pos.x, S.pos.y) < (bl["naru.gap"] ?? 40))) return "이쪽 강가엔 곁에 이미 나루터가 있다";
  }
  if (r.place === "tongbal") {
    if (Math.abs(S.pos.x - riverX(S.pos.y)) - riverW(S.pos.y) / 2 > ((S.balance || {})["tongbal.bank"] ?? 5)) return "통발은 강가에 담근다. 물가로 가자";
    if (S.structs.some((st) => st[1] === "통발" && Math.abs(st[3] - S.pos.y) < ((S.balance || {})["tongbal.gap"] ?? 12))) return "곁에 이미 통발이 있다. 강을 따라 더 가서 담그자";
  }
  if (r.place === "road") {   // 돌길: 4m 규칙 없이 발밑에 이어 깐다
    if (S.structs.some((st) => st[1] === "돌길" && dist(st[2], st[3], S.pos.x, S.pos.y) < ((S.balance || {})["road.gap"] ?? 1.8))) return "바로 곁에 돌길이 있다. 한 걸음 더 가서 잇자";
    return S.structs.some((st) => st[1] !== "돌길" && dist(st[2], st[3], S.pos.x, S.pos.y) < 1.2) ? "지은 것 바로 위에는 길을 깔 수 없다" : "";
  }
  if ((r.home || name === "창고") && floodRisk(S.pos.x, S.pos.y)) return "여긴 큰비에 강물이 넘쳐 들어오는 강가다. 강에서 조금 더 떨어져 짓자";
  return S.structs.some((st) => st[1] !== "돌길" && dist(st[2], st[3], S.pos.x, S.pos.y) < 4) ? `가까이 지은 것이 있어 여기엔 못 짓는다${r.upgrade_from ? `. ${r.upgrade_from} 곁에서 고쳐 짓자` : ""}` : "";
}
// 막혔으면 가까운 빈 땅 (4m 안에 아무것도 없는 곳)
function nearFireAt(x, y, r) { let best = null, bd = r; for (const f of S.fires) { const d = dist(f[1], f[2], x, y); if (d <= bd) { bd = d; best = f; } } return best; }
function freeSpotNear(fire, cx, cy, ok) {
  if (!S.pos) return null;
  if (cx == null) { cx = S.pos.x; cy = S.pos.y; }
  for (let r = 5; r <= 25; r += 2.5) for (let k = 0; k < 12; k++) {
    const a = (k / 12) * TAU, x = cx + Math.cos(a) * r, y = cy + Math.sin(a) * r;
    const c = S.grid ? S.grid[(y / S.cell | 0) * S.GN + (x / S.cell | 0)] : 1;
    if (fire && (c === TERRAIN.g || S.fires.some((f) => dist(f[1], f[2], x, y) < 8))) continue;
    if (c !== TERRAIN.w && c !== TERRAIN.c && !S.structs.some((st) => dist(st[2], st[3], x, y) < 5) && !inWreck(x, y) && !floodRisk(x, y) && (!ok || ok(x, y))) return { x, y, kind: "spot" };
  }
  return null;
}
function renderCraft() {
  const me = S.me; if (!me) return;
  let html = `<h3>${iconImg("__craft", "hic")} 만들기</h3>`;
  const mem = S.memories.filter((n) => !(me.mastered || []).includes(n));
  if (mem.length) html += `<div class="memchip" title="${esc(me.job)} 시절 기억. 처음 만들 땐 자주 실패한다. 할수록 손에 익는다.">${iconImg("__bulb", "hic")}<span class="memlbl">${esc(me.job)} 시절 기억</span>${mem.map((n) => `<span class="memit">${iconImg(n, "mic")}<i>${esc(n)}</i></span>`).join("")}</div>`;
  const cards = [];
  Object.entries(recipes).forEach(([name, r], i) => {
    if (r.job && me.job !== r.job) return;
    if (!knowsRecipe(name)) return;
    const up = upgradeTarget(name);
    const blocked = placeBlocked(name);
    const ok = canCraft(name) && !blocked;
    const need = Object.entries(recipeNeed(name)).map(([it, n]) => {
      let have = me.inv[it] || 0; if (it === "끈") have += me.inv["넥타이"] || 0;
      return `<span class="ing${have >= n ? "" : " miss"}">${iconImg(it, "iic")}<i>${n}</i></span>`;
    }).join("") + (r.tools || []).map((t) => `<span class="ing tool${me.inv[t] ? "" : " miss"}">${iconImg(t, "iic")}</span>`).join("");
    const badges = [r.fire ? iconImg("__fire", "bdg") : "", r.invent && !(me.mastered || []).includes(name) ? iconImg("__bulb", "bdg") : "",
      up ? `<span class="up">▲</span>` : "", r.home ? `<span class="tier">${"●".repeat(r.home.tier)}</span>` : "", r.yield > 1 ? `<span class="yl">×${r.yield}</span>` : ""].join("");
    const title = `${name}${up ? ` (${r.upgrade_from} 고쳐 짓기)` : ""} · "${r.hint}"${ok ? "" : " · " + craftWhy(name, blocked)}`;
    const flag = name === "마을 깃발" && ok ? `<input id="flagName" maxlength="12" placeholder="마을 이름">` : "";
    cards.push([ok ? 0 : 1, i, `<button class="rcard${ok ? " can" : ""}${blocked ? " blocked" : ""}" data-r="${name}" data-ok="${ok ? 1 : 0}" title="${esc(title)}">
      <span class="badges">${badges}</span>${iconImg(name, "ric")}<b>${name}</b><span class="ings">${need}</span></button>${flag}`]);
  });
  cards.sort((x, y) => x[0] - y[0] || x[1] - y[1]);
  html += `<p class="rwhy" id="craftWhy"></p><div class="rgrid">${cards.map((c) => c[2]).join("")}</div>`;
  if (me.hrm) html += `<h4 class="tearh">곁에 있는 내 것 헐기 <small>지을 때 든 재료 반을 거둔다 · 두 번 눌러 헌다</small></h4><div class="tearl">${me.hrm.map(([id, k, back, full]) => `<button class="tearbtn" data-tear="${id}"${full ? " disabled" : ""}>${iconImg(k, "iic")}<b>${esc(k)}</b><small>${full ? "안에 물건이 있다. 먼저 비우자" : back.map(([i, n]) => `${esc(i)} ${n}`).join(", ") || "건질 것 없음"}</small></button>`).join("")}</div>`;   // 헐기 (heolgi.py)
  const key = html;
  if ($("craft").dataset.key !== key && document.activeElement !== $("flagName")) {
    const why = $("craftWhy") ? $("craftWhy").innerHTML : "";
    $("craft").innerHTML = html; $("craft").dataset.key = key; $("craftWhy").innerHTML = why;
    for (const b of $("craft").querySelectorAll("button[data-tear]")) b.onclick = () => {   // 헐기: 한 번 누르면 묻고, 또 누르면 헌다
      if (b.dataset.arm) { send({ t: "hrm_tear", id: +b.dataset.tear }); return; }
      b.dataset.arm = "1"; b.classList.add("arm"); const sm = b.querySelector("small"), was = sm.textContent; sm.textContent = "정말 헐까? 한 번 더 누르면 헐린다";
      setTimeout(() => { delete b.dataset.arm; b.classList.remove("arm"); sm.textContent = was; }, 4000);
    };
    for (const b of $("craft").querySelectorAll("button[data-r]")) b.onclick = () => {
      const name = b.dataset.r, r = recipes[name];
      if (b.dataset.ok !== "1") {
        const siteable = ["shelter", "store", "stall", "fence"].includes(r.place) && !b.classList.contains("blocked") && !(r.tools || []).some((t) => !S.me.inv[t]);
        $("craftWhy").innerHTML = `${iconImg(name, "hic")} <b>${esc(name)}</b> · ${esc(craftWhy(name, b.classList.contains("blocked")))}<br><small>"${esc(r.hint)}"</small>` +
          (siteable ? `<br><button class="sitebtn" id="siteBtn">${iconImg("__hand", "hic")} 여기에 터 잡기 <small>재료는 나중에, 누구든 보탤 수 있다</small></button>` : "");
        if (siteable) $("siteBtn").onclick = () => { send({ t: "site_start", r: name }); setPanel(null); };
        Snd.play && Snd.play("pick", 0.2); return;
      }
      $("craftWhy").innerHTML = `<small>"${esc(r.hint)}"</small>`;
      send({ t: "craft", r: name, name: $("flagName") ? $("flagName").value.trim() : "" });
    };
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
    <p class="hint" style="margin:10px 0 4px">발명</p>${r.inventions.map((v) => `<div class="mem-item">${iconImg(v.name, "ric")}<b>${esc(v.name)}</b> · ${v.day}일째 ${esc(v.season)} · ${esc(v.by)}(${esc(v.job)}) 발명</div>`).join("") || "<p class='hint'>아직 아무도 발명하지 못했다.</p>"}
    <p class="hint" style="margin:10px 0 4px">마을</p>${r.villages.map((v) => `<div class="mem-item">${iconImg("마을 깃발", "ric")}<b>${esc(v[0])}</b> · ${esc(josa(v[1] + "이(가)"))} ${v[3]}일째 세움 · ${v[2]}명</div>`).join("") || "<p class='hint'>아직 마을이 없다.</p>"}
    <p class="hint" style="margin:10px 0 4px">먼저 간 사람들</p>${r.dead.map((d) => `<div class="mem-item">${iconImg("__grave", "ric")}<b>${esc(d.name)}</b> (${esc(d.job)}) · ${dur(d.lived)} · ${esc(d.cause)}</div>`).join("") || "<p class='hint'>아직 없다.</p>"}`;
}
function renderHelp() {
  $("help").innerHTML = `<h3>살아남는 법</h3>
  <p><b>목표:</b> 해가 지기 전에 불을 피우고, 호랑이가 도는 첫날 밤을 버텨라. 죽으면 그 캐릭터는 끝이고, 다음 열차로 새 사람이 되어 온다.</p>
  <p><b>이동</b> WASD/방향키 · <b>달리기</b> Shift<br><b>줍기·행동</b> E (오른쪽 아래 목록은 1~9)<br>
  <b>만들기</b> C · <b>기억</b> M · <b>기록</b> K · <b>말하기</b> Enter · <b>휘두르기</b> F · <b>활 쏘기</b> R · <b>휴대폰 손전등</b> L</p>
  <p><b>발명:</b> 예전 직업마다 기억 조각이 있다(만들기 창 위쪽). 처음 만들 땐 자주 실패하지만 할수록 손에 익는다. 이 땅에서 처음 만든 사람의 이름이 기록에 남는다. 남이 만드는 걸 옆에서 보거나, 손에 익힌 사람이 가르쳐 주면 나도 만들 수 있다.</p>
  <p><b>마을:</b> 가죽이 있으면 마을 깃발을 꽂아 마을을 세운다. 마을 사람만 그 마을 창고를 연다. 세운 사람은 사람을 받아들이거나 쫓아낼 수 있다. 움막 안은 덜 춥고 맹수가 못 들어온다.</p>
  <p><b>집:</b> 풀 천막 → 움막 → 흙집 → 나무집. 내 집 곁에서 윗단 집을 만들면 그 자리에서 고쳐 짓는다 (재료가 덜 든다). 좋은 집일수록 따뜻하고 잠이 깊다. 풀 천막은 폭우에 무너질 수 있다.</p>
  <p><b>활과 겨울 사냥:</b> 활을 들고 짐승을 누르면 열 걸음쯤에서 멈춰 쏜다 (R). 겨울 짐승은 겁이 많아 창으로는 다가가기 어렵다. 빗나간 화살은 땅에 꽂히니 주워 다시 쓴다.</p>
  <p><b>농사:</b> 마른풀을 비벼 강아지풀 씨앗을 모으고, 봄에 돌괭이로 밭을 갈아 씨를 뿌린다. 비가 오면 빨리 자라고 겨울엔 멈춘다. 울타리 밖 밭은 토끼가 갉아먹으니 곁을 지키자. 거둔 조는 토기에 끓여 조 죽.</p>
  <p><b>한여름 밭:</b> 밭은 마른다. 여름 땡볕엔 훨씬 빨리. 마른 밭은 더디 자라고 바싹 마르면 포기가 시든다. 빈 토기를 들고 강가에서 물을 길어 밭에 붓자. 밭 곁(7m 안)에 물독을 놓으면 빗물을 모았다가 밭이 마를 때 스스로 댄다. 조를 거두면 땅심이 줄어 다음엔 덜 거둔다. 여름 덤불에서 찾은 콩을 심으면 땅이 되살아난다. 조와 콩을 함께 지으면 콩조밥.</p>
  <p><b>가을걷이:</b> 생고기는 금방 상한다 (여름에 가장 빨리, 겨울엔 얼어서 멀쩡). 불 연기에 말린 육포와 조·콩 같은 곡식은 상하지 않는다. 겨울이 오면 첫서리에 덜 여문 밭은 얼어 죽으니 가을에 거두자. 내년 봄에 뿌릴 씨앗과 콩은 먹지 말고 창고에 갈무리하자.</p>
  <p><b>물고기와 언 강:</b> 짐승을 잡으면 뼈가 나온다. 뼈로 바늘을 깎아 털신을 꿰매고(덜 춥다), 낚싯바늘을 깎아 낚싯대를 만든다. 강가에서 낚싯줄을 드리우면 물고기가 문다. 한곳에서 너무 많이 낚으면 입질이 끊기니 자리를 옮기자. 겨울엔 강이 꽁꽁 얼어 걸어서 건널 수 있다. 돌도끼로 얼음에 구멍을 뚫고 낚자. 구멍은 시간이 지나면 다시 언다. 물고기는 금방 상하지만 겨울엔 얼어서 멀쩡하다. 배고파 보이는 이웃에게 먹을 것을 나눠 주자.</p>
  <p><b>가판:</b> 직업마다 파는 물건이 다르다 (요리사 밥집, 체육교사 무기점...). 강가 자갈밭에서 주운 조가비가 돈이다. 가방에서 물건을 고르고 내 가판 앞에서 E로 올린다. 내가 없어도 가판은 장사를 한다.</p>
  <p><b>날씨:</b> 하늘이 흐려지면 곧 비가 온다. 폭우 때는 강물이 불어나 강가의 불과 집을 쓸어 간다. 계절이 바뀌고 겨울은 춥다.</p>
  <p><b>불 피우기:</b> 돌 3 + 나뭇가지 4로 모닥불 자리 → 라이터, 또는 부싯돌+돌날(마른풀 필요), 또는 활비비로 불을 붙인다. 불은 땔감을 넣지 않으면 꺼진다. 나뭇가지 1분, 장작 4분.</p>
  <p><b>밤:</b> 불빛 안, 횃불을 든 사람, 열차 칸 안, 셋 이상 모인 곳은 호랑이가 덮치지 못한다. 어둠 속에서 숨소리가 들리면 바로 불빛으로 뛰어라. 돌창이 있으면 맞설 수 있다.</p>
  <p><b>사람:</b> 처음엔 서로 이름을 모른다. 가까이 가서 인사(G)하면 이름을 알려 준다. 건네기, 훔치기, 쓰러진 사람 일으키기도 할 수 있다. 같이 온 사람들이 모두 좋은 사람은 아닐 수 있다.</p>
  <button id="helpClose">알겠다</button>`;
  $("helpClose").onclick = () => toggleDrawer("help", false);
}
// ── 메뉴·창: 한 번에 하나만 연다 ─────────────────────
// 다른 것을 열면 앞의 것은 닫히고, 바탕(scrim)을 누르면 닫힌다.
const PANEL_DRAWERS = ["craft", "memory", "help", "records", "map"];
let openPanel = null;
function setPanel(id) {
  if (id === "none") id = null;
  const was = openPanel; openPanel = id;
  for (const d of PANEL_DRAWERS) $(d).classList.toggle("hidden", d !== id);
  $("menu").classList.toggle("hidden", id !== "menu");
  $("btnMenu").classList.toggle("on", id === "menu");
  $("btnCraft").classList.toggle("on", id === "craft");
  const bag = id === "bag";
  if (S.bagOpen !== bag) { S.bagOpen = bag; if (!bag) S.selItem = null; lastHud = ""; if (S.me) renderInv(S.me); }
  const chat = id === "chat";
  $("chatForm").classList.toggle("hidden", !chat);
  if (chat) $("chatInput").focus(); else if (document.activeElement === $("chatInput")) $("chatInput").blur();
  $("scrim").classList.toggle("hidden", !id);
  document.body.classList.toggle("panel-open", !!id);
  if (id !== was) Snd.play(id ? "ui_open" : "ui_close", 0.8);
  if (id === "craft") { $("craft").dataset.key = ""; renderCraft(); }
  if (id === "memory") renderMemory();
  if (id === "help") renderHelp();
  if (id === "records") { send({ t: "records" }); renderRecords(); }
  if (id === "map") renderMap();
}
function toggleDrawer(id, force) {
  const want = force !== undefined ? force : openPanel !== id;
  if (want) setPanel(id); else if (openPanel === id || id === "none") setPanel(null);
}
function toggleBag(force) { toggleDrawer("bag", force); }
$("scrim").addEventListener("pointerdown", (e) => { e.preventDefault(); setPanel(null); });
$("btnMenu").onclick = () => toggleDrawer("menu");
$("btnCraft").onclick = () => toggleDrawer("craft");
$("btnBag").onclick = () => toggleBag();
$("btnMemory").onclick = () => toggleDrawer("memory");
$("btnHelp").onclick = () => toggleDrawer("help");
$("btnRecords").onclick = () => toggleDrawer("records");
$("btnMap").onclick = () => toggleDrawer("map");
$("btnChat").onclick = () => openChat();
function syncSoundBtn() {
  $("btnSound").innerHTML = iconImg(Snd.muted ? "__mute" : "__sound", "bic"); $("btnSound").classList.toggle("off", Snd.muted);
  $("btnMusic").innerHTML = iconImg("__music", "bic"); $("btnMusic").classList.toggle("off", !Snd.musicOn || Snd.muted);
}
// 버튼은 그림만 (글씨는 마우스를 올리면)
for (const [id, ic] of [["btnMenu", "__menu"], ["btnCraft", "__craft"], ["btnMemory", "__bulb"], ["btnRecords", "__scroll"], ["btnMap", "지도"], ["btnChat", "__chat"], ["btnHelp", "__help"]]) $(id).innerHTML = iconImg(ic, "bic");
$("mRun").innerHTML = iconImg("__run", "aic");
$("mAct").innerHTML = iconImg("__hand", "aic");
$("btnSound").onclick = () => { Snd.setMuted(!Snd.muted); syncSoundBtn(); Snd.play("ui_tap"); };
$("btnMusic").onclick = () => { if (Snd.muted) Snd.setMuted(false); Snd.setMusic(!Snd.musicOn); syncSoundBtn(); Snd.play("ui_tap"); };
syncSoundBtn();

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
    for (const res of S.buckets.get(i + "," + j) || []) { const d = dist(res.x, res.y, S.pos.x, S.pos.y); if (d <= r && !underBuilt(res)) out.push([d, res]); }
  }
  return out.sort((a, b) => a[0] - b[0]).map((e) => e[1]);
}
const RES_NAME = { tree: ["나무", "나뭇가지 꺾기"], bush: ["덤불", "열매 따기"], grass: ["풀", "마른풀 뜯기"], stone: ["돌", "돌 줍기"], flint: ["부싯돌", "부싯돌 줍기"], clay: ["진흙", "진흙 파기"], copper: ["구리돌", "구리돌 캐기"], hemp: ["삼", "삼 베기"], wildrice: ["들벼", "들벼 이삭 훑기"], herb: ["약초", "약초 캐기"], tin: ["주석돌", "주석돌 캐기"], salt: ["소금밭", "소금 흙 긁기"], hive: ["벌집", "벌집에서 꿀 따기"], acorn: ["도토리", "도토리 줍기"], mushroom: ["버섯", "버섯 따기"], toadstool: ["독버섯", "빨간 버섯 따기"], indigo: ["쪽", "쪽 잎 뜯기"], jade: ["옥돌", "옥돌 줍기"], mulberry: ["뽕나무", "뽕잎 따기"], ginseng: ["산삼", "산삼 캐기"], shell: ["조개껍데기", "조가비 줍기"] };

// 행동 하나 = [글자, 실행, 단축키, 대상 위치 {x,y}, 우선순위(작을수록 먼저)]
// E 키는 우선순위가 가장 높은 행동을 한다. 대상 위치는 화면에 테두리와 안내로 보인다.
const ACT_PRI = { revive: 0, dig: 1, light: 1, cook: 2, loot: 3, gather: 4, fuel: 5, store: 5, shoot: 5, stab: 4, sneak: 6, join: 6, eat: 6, greet: 7, teach: 8, greetKnown: 9, story: 8, village: 9, steal: 10, sell: 10, give: 9, drink: 10, none: 11, setting: 12 };   // setting: 자세 바꾸기 같은 설정은 E 맨 뒤 (재미 시험 94)
// 밭 짐 읽기: 심은 것 ["조"|"콩", 포기], 물기, 땅심
function fieldCrop(fd) { return fd["씨앗"] ? ["조", fd["씨앗"]] : fd["콩"] ? ["콩", fd["콩"]] : fd["볍씨"] ? ["벼", fd["볍씨"]] : fd["배추씨"] ? ["배추", fd["배추씨"]] : fd["참외씨"] ? ["참외", fd["참외씨"]] : fd["목화씨"] ? ["목화", fd["목화씨"]] : fd["호박씨"] ? ["호박", fd["호박씨"]] : fd["메밀"] ? ["메밀", fd["메밀"]] : fd["보리"] ? ["보리", fd["보리"]] : fd["옥수수씨"] ? ["옥수수", fd["옥수수씨"]] : fd["감자"] ? ["감자", fd["감자"]] : fd["들깨"] ? ["들깨", fd["들깨"]] : fd["무씨"] ? ["무", fd["무씨"]] : fd["고구마"] ? ["고구마", fd["고구마"]] : null; }
function fieldWater(fd) { return fd["물"] ?? 70; }
function fieldSoil(fd) { return fd["땅심"] ?? 100; }
function nearRiver(x, y, pad = 2.6) { return Math.abs(x - riverX(y)) < riverW(y) / 2 + pad; }
const GIFTS = ["열매", "구운 고기", "생고기", "장작", "나뭇가지", "마른풀"]; // 거들어 달라고 할 때 건넬 만한 것
const FEAST_DISHES = ["쌀밥", "된장국", "떡", "콩조밥", "고기 국", "구운 물고기", "구운 고기", "조 죽", "육포"];   // 잔칫상에 올릴 익힌 음식 (서버 feast.py 와 같게)
const DOG_FOODS = ["구운 물고기", "구운 고기", "육포", "생고기", "물고기", "뼈"];   // 개에게 줄 것 (길들일 땐 뒤에서부터)
const ANIMAL_NM = { deer: "사슴", rabbit: "토끼", boar: "멧돼지", pheasant: "꿩", bear: "반달곰", horse: "들말" };
function shareFood(inv) { const raw = ["생고기", "물고기"], keep = ["씨앗", "콩", "조"]; return foods.filter((k) => inv[k] && !raw.includes(k) && !keep.includes(k)).sort((a, b) => (foodVal[b] || 0) - (foodVal[a] || 0))[0] || raw.find((k) => inv[k]) || null; }
function contextActions() {
  const me = S.me; const acts = [];
  if (!me || !me.alive || me.downed || !S.pos) return acts;
  const inv = me.inv;
  const A = (label, fn, hot, tgt, pri) => acts.push([label.includes("(") ? josa(label) : label, fn, hot, tgt, ACT_PRI[pri] ?? 6, pri]);   // "구운 고기을(를)" 같은 조사를 고른다   // [5] = 종류 (그림을 고른다)
  // 사람
  // 눌러서 찾아가는 사람(또는 안내가 가리키는 사람)이 곁에 있으면, 더 가까운 다른 사람보다 그 사람에게 한다
  const fpid = (S.auto && S.auto.kind === "person" && S.auto.pid) || (GUIDE.target && GUIDE.target.kind === "person" && GUIDE.target.pid);
  const fp = fpid && curPeople().find((q) => q[0] === fpid && dist(q[1], q[2], S.pos.x, S.pos.y) < 3.2);
  const pp = fp || nearestPerson(3.2);
  if (pp) {
    const nm = pp[5], at = { x: pp[1], y: pp[2], kind: "person" };
    if (pp[4] & 2) A(inv["제세동기"] && ((me.aedLeft || 0) > 0 || inv["전지"]) ? `${nm} 제세동기로 일으키기 (쿵!)` : `${nm} 일으켜 세우기`, () => send({ t: "revive", id: pp[0] }), "G", at, "revive");
    else {
      const stranger = /^낯선 /.test(nm);
      if (me.wedOffer === pp[0]) A(`${nm}의 청혼 받아들이기`, () => send({ t: "wed_accept", id: pp[0] }), null, at, "join");
      else if (inv["청실홍실"] && !(me.spouse && me.spouse[2])) A(`${nm}에게 청실홍실 내밀며 청혼하기`, () => send({ t: "wed_propose", id: pp[0] }), null, at, "join");
      if (inv["침"] && (pp[4] & (128 | 1024)) && dist(pp[1], pp[2], S.pos.x, S.pos.y) <= ((S.balance || {})["chim.reach"] ?? 2.5)) A(`${nm}에게 침 놓기 (${pp[4] & 128 ? "앓는다" : "다쳤다"})`, () => send({ t: "chim", id: pp[0] }), "E", at, "revive");
      if (S.wx && S.wx.seol && !(me.seolBowed || []).includes(pp[0]) && dist(pp[1], pp[2], S.pos.x, S.pos.y) <= ((S.balance || {})["seol.reach"] ?? 3) - 0.2) A(`${nm}에게 세배하기 (새해 복 많이 받으세요)`, () => send({ t: "sebae", id: pp[0] }), GUIDE.cur === "sebae" ? "E" : null, at, "join");   // 설날 (158장)
      { const bm = me.bmw && me.bmw.find((b) => b[0] === pp[0] && !b[2]); if (bm && dist(pp[1], pp[2], S.pos.x, S.pos.y) <= ((S.balance || {})["bmw.reach"] ?? 3) - 0.2) A(`${nm} 병문안 (${bm[1]}, 먹을 것 들고)`, () => send({ t: "bmw_visit", id: pp[0] }), GUIDE.cur === "bmwvisit" ? "E" : null, at, "join"); }   // 830장
      if (inv["청진기"] && dist(pp[1], pp[2], S.pos.x, S.pos.y) <= ((S.balance || {})["cjg.reach"] ?? 3) - 0.2) A(`${nm} 가슴 듣기 (청진기)`, () => send({ t: "cjg_listen", id: pp[0] }), GUIDE.cur === "cjglisten" ? "E" : null, at, "join");   // 829장
      if (me.gwj && me.gwj[0] >= ((S.balance || {})["gwj.low"] ?? 15) && inv["귀이개"] && dist(pp[1], pp[2], S.pos.x, S.pos.y) <= ((S.balance || {})["gwj.reach"] ?? 3) - 0.2) A(`${nm} 무릎 베고 귀 맡기기`, () => send({ t: "gwj_lap", id: pp[0] }), null, at, "join");   // 828장
      if (me.bkl && me.bkl[0] && (inv["백설기"] || inv["팥경단"]) && !me.bkl[1].includes(pp[0]) && dist(pp[1], pp[2], S.pos.x, S.pos.y) <= ((S.balance || {})["bkl.reach"] ?? 3) - 0.2) A(`${nm}에게 백일떡 나누기 (${inv["백설기"] ? "백설기" : "팥경단"})`, () => send({ t: "bkl_share", id: pp[0] }), GUIDE.cur === "bklshare" ? "E" : null, at, "join");   // 824장
      if (inv["바구니"] && me.bkReady && dist(pp[1], pp[2], S.pos.x, S.pos.y) <= ((S.balance || {})["bk.reach"] ?? 2.5)) A(`${nm}에게 바구니째 나누기`, () => send({ t: "bk_share", id: pp[0] }), null, at, "join");   // 482장
      A(stranger ? `${nm}에게 인사하기` : `${nm}에게 인사`, () => send({ t: "greet", id: pp[0] }), "G", at, stranger ? "greet" : "greetKnown");
      if (dist(pp[1], pp[2], S.pos.x, S.pos.y) < 2.2) A(`${nm}의 주머니 슬쩍하기`, () => send({ t: "steal", id: pp[0] }), null, at, "steal");
      const v = S.villages.find((v) => v[0] === me.village);
      if (v && !v[5].includes(pp[0])) A(josa(`${nm}을(를) '${v[1]}'에 받아들이기`), () => send({ t: "invite", id: pp[0] }), null, at, "village");
      if (pp[8] === "hungry" || GUIDE.cur === "share" || GUIDE.cur === "sotshare" || GUIDE.cur === "wedfriend" || GUIDE.cur === "dubushare") {   // 배고파 보이는 이웃에게 먹을 것 나누기 (익힌 것, 든든한 것부터)
        const food = ((GUIDE.cur === "sotshare" || GUIDE.cur === "dubushare") && GUIDE.share && inv[GUIDE.share]) ? GUIDE.share : shareFood(inv);
        if (food) A(`${nm}에게 ${food} 나눠 주기${pp[8] === "hungry" ? " · 배고파 보인다" : ""}`, () => send({ t: "give", id: pp[0], item: food }), null, at, "join");
      }
      if ((inv["꿀"] || inv["꿀떡"]) && GUIDE.cur === "honeyshare") { const hn = inv["꿀떡"] ? "꿀떡" : "꿀"; A(`${nm}에게 ${hn} 나눠 주기`, () => send({ t: "give", id: pp[0], item: hn }), null, at, "join"); }
      if (inv["꽃다발"]) A(`${nm}에게 꽃다발 건네기${me.spouse && me.spouse[0] === pp[0] ? " (짝)" : ""}`, () => send({ t: "give", id: pp[0], item: "꽃다발" }), null, at, "join");   // 454장
      { const dy = ["쪽물", "열매물"].find((k) => inv[k]); if (dy && GUIDE.cur === "dyegift") A(`${nm}에게 ${dy} 건네기 · 옷을 물들여 준다`, () => send({ t: "give", id: pp[0], item: dy }), null, at, "join"); }
      if (me.smithOrder && me.smithOrder[0] === pp[0] && inv[me.smithOrder[2]]) A(`${nm}에게 ${me.smithOrder[2]} 건네기 · 부탁한 것 (조가비 ${me.smithOrder[3]})`, () => send({ t: "give", id: pp[0], item: me.smithOrder[2] }), "E", at, "join");
      if (inv["곶감"] && GUIDE.cur === "gotgamshare") A(`${nm}에게 곶감 건네기 · 달다`, () => send({ t: "give", id: pp[0], item: "곶감" }), null, at, "join");
      if (inv["얼음덩이"] && GUIDE.cur === "icesummer") A(`${nm}에게 얼음덩이 건네기 · 시원하다`, () => send({ t: "give", id: pp[0], item: "얼음덩이" }), null, at, "join");
      if (inv["명주옷"] && GUIDE.cur === "silkgift") A(`${nm}에게 명주옷 지어 주기`, () => send({ t: "give", id: pp[0], item: "명주옷" }), null, at, "join");
      if (!(pp[4] & 2) && S.structs.some((st) => st[1] === "씨름판" && dist(st[2], st[3], S.pos.x, S.pos.y) <= ((S.balance || {})["ssireum.ring"] ?? 10))) { const rs = ((S.me.ssireumRest || {})[pp[0]] || 0); A(rs > 0 ? `${nm}와(과) 씨름: 숨 돌리는 중 (${rs}초)` : `${nm}와(과) 씨름 한 판 (샅바 잡기)`, rs > 0 ? null : () => send({ t: "ssireum", id: pp[0] }), null, at, rs > 0 ? "none" : "join"); }
      if ((inv["엿"] || 0) >= 2 && !(pp[4] & 2)) { const yr = ((S.me.yeotRest || {})[pp[0]] || 0); A(yr > 0 ? `${nm}와(과) 엿치기: 엿 녹이는 중 (${yr}초)` : `${nm}와(과) 엿치기 (엿 ${inv["엿"]}가락)`, yr > 0 ? null : () => send({ t: "yeotchigi", id: pp[0] }), null, at, yr > 0 ? "none" : "join"); }
      if ((pp[4] & 2048) && !(pp[4] & 4096)) A(inv["포승줄"] ? `도둑 ${nm}을(를) 포승줄로 묶기` : `${nm}은(는) 수배된 도둑이다 · 포승줄(밧줄 2)이 있으면 묶는다`, inv["포승줄"] ? () => { if (dist(pp[1], pp[2], S.pos.x, S.pos.y) > ((S.balance || {})["rope.reach"] ?? 2.5) - 0.3) startAuto({ x: pp[1], y: pp[2], kind: "person", pid: pp[0], want: "포승줄" }); else send({ t: "rope_bind", id: pp[0] }); } : null, inv["포승줄"] ? "E" : null, at, inv["포승줄"] ? "revive" : "none");
      if ((pp[4] & 4096) && me.trialJudge && !(me.trials || []).some((t) => t[0] === pp[0]) && dist(pp[1], pp[2], S.pos.x, S.pos.y) <= ((S.balance || {})["trial.reach"] ?? 4)) A(`${nm}의 재판 열기 · 마을 사람들이 죄를 가린다`, () => send({ t: "trial_open", pid: pp[0] }), GUIDE.cur === "trialopen" ? "E" : null, null, "village");   // 429장
      if (inv["윷"] && !(pp[4] & 2) && !(me.yutRest > 0)) A(`${nm}와(과) 윷놀이 한 판`, () => send({ t: "yut_play", id: pp[0] }), null, at, "join");
      if (me.hunger < ((S.balance || {})["hs.hungry"] ?? 40) && !(me.hsToday || []).includes(pp[0]) && !(pp[4] & 2)) A(`${nm}에게 "밥 한 술만…" 청하기`, () => send({ t: "hs_ask", id: pp[0] }), GUIDE.cur === "hsask" ? "E" : null, at, "join");   // 287장
      if ((me.hwGrudge || []).includes(pp[0])) { const so = (me.stolen || []).find((k) => inv[k]) || (inv["막걸리"] ? "막걸리" : shareFood(inv)); A(me.hwRest > 0 ? `${nm}에게 사과: 조금 있다가 (${me.hwRest}초)` : so && so !== "생고기" ? `${nm}에게 고개 숙여 사과하기 (${so} 내밀기)` : `${nm}이(가) 나를 언짢아한다 · 먹을 것이나 술을 들고 사과하자`, me.hwRest > 0 || !so || so === "생고기" ? null : () => send({ t: "hw_sorry", id: pp[0], item: so }), GUIDE.cur === "hwsorry" ? "E" : null, at, "join"); }   // 289장
      if (!(pp[4] & 2) && !me.sb && ((S.snaps[S.snaps.length - 1] || {}).dark || 0) < 0.6) A(me.sbRest > 0 ? `${nm}와(과) 숨바꼭질: 숨 돌리는 중 (${me.sbRest}초)` : `${nm}와(과) 숨바꼭질 하자 (${nm} 술래)`, me.sbRest > 0 ? null : () => send({ t: "sumba", id: pp[0] }), GUIDE.cur === "sbask" || GUIDE.cur === "sbhide" ? "E" : null, at, me.sbRest > 0 ? "none" : "join");   // 291장
      if (inv["강정"] && S.wx && S.wx.seol && !(pp[4] & 2) && !(me.gangTo || []).includes(pp[0])) A(`${nm}에게 설날 강정 건네기 (올 한 해 달콤하게)`, () => send({ t: "give", id: pp[0], item: "강정" }), GUIDE.cur === "ganggift" ? "E" : null, at, "join");   // 297장
      if (inv["버선"] && me.dongji && !(pp[4] & 2)) A(`${nm}에게 동지 버선 지어 드리기 (오래 사시라고)`, () => send({ t: "give", id: pp[0], item: "버선" }), GUIDE.cur === "bsgift" ? "E" : null, at, "join");   // 288장
      if ((me.hsOwe || []).includes(pp[0]) && !(me.pumasiOwe || []).includes(pp[0])) { const food = shareFood(inv); if (food && food !== "생고기") A(`${nm}에게 ${food} 건네 밥 한 술 은혜 갚기`, () => send({ t: "give", id: pp[0], item: food }), GUIDE.cur === "hsrepay" ? "E" : null, at, "join"); }
      if ((me.pumasiOwe || []).includes(pp[0])) { const food = shareFood(inv); if (food) A(`${nm}에게 ${food} 건네 품 갚기`, () => send({ t: "give", id: pp[0], item: food }), null, at, "join"); }
      if (inv["토기"] && GUIDE.cur === "potgift") A(`${nm}에게 토기 하나 건네기`, () => send({ t: "give", id: pp[0], item: "토기" }), null, at, "join");
      if (me.dwOpen && !me.dwSold) A(`${nm}에게 더위 팔기 ("내 더위 사 가라!")`, () => send({ t: "dw_sell", id: pp[0] }), null, at, "join");   // 229장
      if (inv["물 토기"] && S.wx && S.wx.season === "여름" ) A(`${nm}에게 등목해 주기 (찬물 쫙!)`, () => { if (dist(pp[1], pp[2], S.pos.x, S.pos.y) > ((S.balance || {})["dm.reach"] ?? 2.5) - 0.3) startAuto({ x: pp[1], y: pp[2], kind: "person", pid: pp[0], want: "등목" }); else send({ t: "dm_give", id: pp[0] }); }, GUIDE.cur === "dmgive" ? "E" : null, at, "join");   // 241장
      if (inv["새참"]) { const fr = (S.balance || {})["sc.field"] ?? 10, atF = S.structs.some((st) => (st[1] === "밭" || st[1] === "논") && dist(st[2], st[3], pp[1], pp[2]) <= fr); A(`${nm}에게 새참 건네기${atF ? " · 밭둑에서 먹고 힘낸다" : ""}`, () => send({ t: "give", id: pp[0], item: "새참" }), GUIDE.cur === "scgive" ? "E" : null, at, "join"); }   // 238장
      if (inv["오곡밥"] && ((S.wx && S.wx.daebo) || GUIDE.cur === "ogokshare")) A(`${nm}에게 오곡밥 나누기${(me.ogokTo || []).includes(pp[0]) ? " (벌써 나눔)" : ` (${(me.ogokTo || []).length}/3집)`}`, () => send({ t: "give", id: pp[0], item: "오곡밥" }), null, at, "join");   // 266장
      if (me.tkOpen && me.safe !== "shelter" && dist(pp[1], pp[2], S.pos.x, S.pos.y) <= ((S.balance || {})["tk.r"] ?? 12) - 0.5) A(me.tkRest > 0 ? `토끼몰이: 숨 돌리는 중 (${me.tkRest}초)` : `${nm}와(과) 토끼몰이 ("워어이-!")`, me.tkRest > 0 ? null : () => send({ t: "tokki_drive" }), GUIDE.cur === "tokki" && !(me.tkRest > 0) ? "E" : null, at, me.tkRest > 0 ? "none" : "join");   // 275장
      if (dist(pp[1], pp[2], S.pos.x, S.pos.y) <= ((S.balance || {})["gye.r"] ?? 4) - 0.3 && !(me.gye && (me.gye.m || []).includes(pp[0])) && (GUIDE.cur === "gyejoin" || (me.gye && (me.gye.inv || []).includes(pp[0])))) A((me.gye && (me.gye.inv || []).includes(pp[0])) ? `${nm}와(과) 계 들기 (저쪽이 청했다)` : `${nm}에게 계 들자고 하기`, () => send({ t: "gye_join", id: pp[0] }), GUIDE.cur === "gyejoin" ? "E" : null, at, "join");   // 278장
      if (S.wx && S.wx.suse && pp[7] === "sleep" && dist(pp[1], pp[2], S.pos.x, S.pos.y) <= ((S.balance || {})["suse.reach"] ?? 2) - 0.2) { const fl = ["가루", "메밀가루", "도토리 가루"].find((f) => inv[f]); if (fl) A(`잠든 ${nm} 눈썹에 ${fl} 바르기 (그믐밤 장난)`, () => send({ t: "suse_flour", id: pp[0] }), null, at, "join"); }   // 280장
      if ((pp[4] & 16384) && dist(pp[1], pp[2], S.pos.x, S.pos.y) <= ((S.balance || {})["dong.rub_r"] ?? 3) - 0.3) A(`${nm}의 언 손 비벼 주기 (동상)`, () => send({ t: "dong_rub", id: pp[0] }), "E", at, "join");   // 277장
      if ((pp[4] & 8192) && !me.newcomer && !(me.majungTo || []).includes(pp[0])) { const food = shareFood(inv); if (food && food !== "생고기") A(`${nm} 마중: ${food} 건네기 · 갓 왔다`, () => send({ t: "give", id: pp[0], item: food }), GUIDE.cur === "majung" ? "E" : null, at, "join"); }   // 271장
      if (inv["키"] && me.kiiMorn && !(me.kiiSaltRest > 0) && dist(pp[1], pp[2], S.pos.x, S.pos.y) <= ((S.balance || {})["kii.r"] ?? 4) - 0.3) A(`키 쓰고 ${nm}에게 소금 얻기`, () => send({ t: "kii_salt", id: pp[0] }), null, at, "join");   // 300장 키질
      if (inv["물총"] && S.wx && S.wx.season === "여름" && dist(pp[1], pp[2], S.pos.x, S.pos.y) <= ((S.balance || {})["mc.r"] ?? 7) - 0.3) A((me.mcRest || 0) > 0 ? `물총 채우는 중 (${me.mcRest}초)` : `${nm}에게 물총 쏘기 (찍!)`, () => send({ t: "mc_shoot", id: pp[0] }), GUIDE.cur === "mcshoot" ? "E" : null, at, "join");   // 313장
      if ((me.odiLips || 0) > 0) A(`${nm}에게 보랏빛 입가 보여 주기`, () => send({ t: "odi_show", id: pp[0] }), GUIDE.cur === "odilaugh" ? "E" : null, at, "join");   // 264장 오디
      if (inv["부채"] && (me.dano || GUIDE.cur === "buchaegift")) A(`${nm}에게 부채 건네기${me.dano ? " (단오선)" : ""}`, () => send({ t: "give", id: pp[0], item: "부채" }), null, at, "join");   // 261장
      if (inv["약과"]) A(`${nm}에게 약과 건네기`, () => send({ t: "give", id: pp[0], item: "약과" }), null, at, "join");   // 227장
      if (inv["막걸리"]) A(`${nm}에게 막걸리 한 사발 건네기`, () => send({ t: "give", id: pp[0], item: "막걸리" }), null, at, "join");
      if (inv["옥 귀걸이"] >= 2 && GUIDE.cur === "jadepledge") A(`${nm}에게 옥 귀걸이 한 짝 건네기 · 벗을 맺는다`, () => send({ t: "give", id: pp[0], item: "옥 귀걸이" }), null, at, "join");
      if (inv["짚신"] && GUIDE.cur === "shoegift") A(`${nm}에게 짚신 한 켤레 삼아 주기`, () => send({ t: "give", id: pp[0], item: "짚신" }), null, at, "join");
      if (inv["말린 생선"] && GUIDE.cur === "dryshare") A(`${nm}에게 말린 생선 나눠 주기`, () => send({ t: "give", id: pp[0], item: "말린 생선" }), null, at, "join");
      if (inv["도토리묵"] && GUIDE.cur === "mukshare") A(`${nm}에게 도토리묵 나눠 주기`, () => send({ t: "give", id: pp[0], item: "도토리묵" }), null, at, "join");
      if (inv["생고기"] && GUIDE.cur === "boarshare") A(`${nm}에게 멧돼지 고기 나눠 주기`, () => send({ t: "give", id: pp[0], item: "생고기" }), null, at, "join");
      if (inv["소금"] && GUIDE.cur === "saltshare") A(`${nm}에게 소금 나눠 주기`, () => send({ t: "give", id: pp[0], item: "소금" }), null, at, "join");
      if (inv["된장"] && GUIDE.cur === "jangshare") A(`${nm}에게 된장 나눠 주기`, () => send({ t: "give", id: pp[0], item: "된장" }), null, at, "join");
      if (inv["떡"] && GUIDE.cur === "tteokshare") A(`${nm}에게 떡 나눠 주기`, () => send({ t: "give", id: pp[0], item: "떡" }), null, at, "join");
      if (pp[4] & 256) A(`${nm}에게 독버섯이라고 알려 주기 · 빨간 버섯을 들었다`, () => send({ t: "mush_warn", id: pp[0] }), null, at, "revive");
      if ((pp[4] & 128) && inv["약탕"]) A(`${nm}에게 약탕 건네기 · ${pp[4] & 512 ? "돌림병을 앓는다" : "아파 보인다"}`, () => send({ t: "give", id: pp[0], item: "약탕" }), null, at, "revive");
      if (inv["삼베옷"] && (GUIDE.cur === "clothgift" || inv["삼베옷"] >= 2)) A(`${nm}에게 삼베옷 지어 주기`, () => send({ t: "give", id: pp[0], item: "삼베옷" }), null, at, "join");
      const gift = S.askHelp === pp[0] && GIFTS.find((it) => inv[it]);
      if (gift) A(`${nm}에게 ${gift} 건네며 거들기`, () => { send({ t: "give", id: pp[0], item: gift }); S.askHelp = null; if (S.ask && GUIDE.learn) delete S.ask[pp[0] + ":" + GUIDE.learn]; }, null, at, "join");
      else if (GUIDE.learn && !(S.ask && S.ask[pp[0] + ":" + GUIDE.learn] === "no")) A(`${nm}에게 ${GUIDE.learn} 만드는 법 물어보기`, () => send({ t: "ask_teach", id: pp[0], r: GUIDE.learn }), null, at, "join");
      const ov = !me.village && S.villages.find((v) => v[5].includes(pp[0]));
      const ja = (S.joinAsks || {})[pp[0]];   /* 재미 시험: r34 335일째 받아 주지 않는 주민에게 2초마다 졸라 "방금 말했다" 345번 → 말한 뒤 25초는 단추 감춤 */
      if (ov && !(ja && Date.now() - ja.t < 25000)) A(`'${ov[1]}'에 들어가고 싶다고 말하기`, () => { const o = (S.joinAsks = S.joinAsks || {})[pp[0]]; S.joinAsks[pp[0]] = { t: Date.now(), n: (o && Date.now() - o.t < 600000 ? o.n : 0) + 1 }; send({ t: "ask_join", id: pp[0] }); }, null, at, "join");
      if (v && v[4] === me.id && v[5].includes(pp[0])) A(josa(`${nm}을(를) 마을에서 쫓아내기`), () => send({ t: "kick", id: pp[0] }), null, at, "village");
      const taught = S.taught || (S.taught = {});   // 한 번 가르친(또는 이미 아는) 사람에게는 다시 내밀지 않는다
      if (!(me.teachAll || []).includes(pp[0])) for (const r of (me.mastered || []).filter((r) => !taught[pp[0] + ":" + r]).slice(0, 2)) A(`${nm}에게 ${r} 만드는 법 가르치기`, () => { taught[pp[0] + ":" + r] = 1; send({ t: "teach", id: pp[0], r }); }, null, at, "teach");
    }
  }
  // 불
  const f = myFire(3.5);
  if (f) {
    const [fid, fx, fy, fuel, lit, pile] = f; const at = { x: fx, y: fy, kind: "fire" };
    if (!lit && fuel > 0) {
      const dk_ = (S.snaps[S.snaps.length - 1] || {}).dark || 0, wx_ = S.wx || {};
      const sunny = inv["돋보기"] && inv["마른풀"] && dk_ < ((S.balance || {})["glass.sun_dark"] ?? 0.2) && !["rain", "storm", "snow"].includes(wx_.w) && !wx_.dust && !wx_.white;
      const how = me.torch > 0 && !me.flashOn ? "횃불로" : sunny ? "돋보기로 볕을 모아" : me.lighter > 0 ? "라이터로" : inv["성냥"] ? "성냥으로" : inv["활비비"] ? "활비비로" : inv["부싯돌"] && (inv["돌날"] || inv["돌"] || inv["돌도끼"]) ? "부싯돌로" : null;
      const tinder = (me.torch > 0 && !me.flashOn) || me.lighter > 0 || inv["성냥"] || inv["마른풀"] || inv["솔방울"] || inv["낙엽"] || inv["솔가리"] || inv["자작나무 껍질"];   // 서버 pine_tinder 와 같게 (run34 541~544일째: 낙엽만 든 채 "불쏘시개가 없다"에 막혀 종 곁 불을 못 붙였다)
      if (how && !tinder) A("불 붙이기 (불쏘시개 마른풀이 없다)", null, null, at, "none");
      else if (how) A(`${how} 불 붙이기${!(me.torch > 0 || me.lighter > 0 || sunny) && inv["솔방울"] ? " · 솔방울 불쏘시개" : ""}`, () => send({ t: "light", id: fid }), null, at, "light");
      else A("불 붙이기 (도구가 없다)", () => send({ t: "light", id: fid }), null, at, "none");
    }
    if (lit && inv["등잔"] && !inv["횃불"]) A(inv["들기름"] ? "등잔에 들기름 붓고 불 붙이기" : "등잔에 불 붙이기", () => send({ t: "torch", id: fid }), null, at, "fuel");
    if (lit && inv["밀초"] && !inv["횃불"]) A("밀초에 불 붙이기", () => send({ t: "torch", id: fid }), null, at, "fuel");
    if (lit && inv["횃불"]) A("횃불에 불 옮기기", () => send({ t: "torch", id: fid }), null, at, "fuel");
    if (lit && inv["쑥 다발"]) A((S.sm || []).includes(fid) ? "쑥 다발 더 얹기 (연기를 늘린다)" : "불에 쑥 다발 얹어 연기 피우기", () => send({ t: "smudge", id: fid }), null, at, "fuel");
    // 불이 약하면 넣기가 먼저, 넉넉하면 장작더미에 쌓기가 먼저
    const weak = lit && fuel < 150;
    for (const it of ["장작", "나뭇가지", "숯", "솔방울", "석탄", "연탄"]) if (inv[it]) A(`불에 ${it} 넣기 (${inv[it]})${it === "연탄" && me.ytn && me.ytn[0] === fid ? " · 다 탄 것은 꺼낸다" : ""}`, () => send({ t: "fuel", id: fid, item: it }), it === "연탄" && GUIDE.cur === "ytnburn" ? "E" : null, at, weak ? "light" : "fuel");
    for (const it of ["장작", "나뭇가지", "석탄", "연탄"]) if (inv[it] > 0) A(`장작더미에 ${it} 모두 두기`, () => send({ t: "pile_put", id: fid, item: it, n: inv[it] }), null, at, "fuel");
    for (const it of Object.keys(pile)) A(`장작더미에서 ${it} 가져오기 (${pile[it]})`, () => send({ t: "pile_take", id: fid, item: it, n: 1 }), null, at, "store");
    if (lit && inv["생고기"]) A("고기 굽기", () => send({ t: "craft", r: "구운 고기" }), null, at, "cook");
    if (lit && inv["물고기"]) A("물고기 굽기", () => send({ t: "craft", r: "구운 물고기" }), null, at, "cook");
    if (lit && (inv["생고기"] || 0) >= 2 && inv["마른풀"]) A("연기에 육포 말리기 (상하지 않는다)", () => send({ t: "craft", r: "육포" }), null, at, "cook");
    if (lit && inv["생고기"] && inv["열매"] && inv["토기"]) A("토기에 고기 국 끓이기", () => send({ t: "craft", r: "고기 국" }), null, at, "cook");
    if (lit && (inv["조"] || 0) >= 3 && inv["토기"]) A("토기에 조 죽 쑤기", () => send({ t: "craft", r: "조 죽" }), null, at, "cook");
  }
  // 가판
  for (const st of S.structs) {
    if (st[1] !== "가판" || dist(st[2], st[3], S.pos.x, S.pos.y) > 3.2) continue;
    const sid = st[0], at = { x: st[2], y: st[3], kind: "struct" }, goods = Object.keys(st[5]).filter((k) => k !== "조가비");
    if (st[4] === S.me.id) {
      if (goods.length && me.jangnalToday) A((me.jangnalRest || 0) > 0 ? `장날: 목이 쉬었다 (${me.jangnalRest}초)` : "장날! 손님 부르기", (me.jangnalRest || 0) > 0 ? null : () => send({ t: "jangnal_call", id: sid }), (me.jangnalRest || 0) > 0 ? null : "E", at, (me.jangnalRest || 0) > 0 ? "none" : "give");
      if (st[5]["조가비"]) A(`판 돈 챙기기 (조가비 ${st[5]["조가비"]})`, () => send({ t: "stall_collect", id: sid }), null, at, "loot");
      if (S.selItem && inv[S.selItem] && stallSells(st, S.selItem)) { const it = S.selItem; A(`가판에 ${it} 올리기 (하나에 조가비 ${stallPrice(st, it)})`, () => send({ t: "stall_put", id: sid, item: it, n: inv[it] }), null, at, "store"); }
      else if (S.selItem && inv[S.selItem]) A(`${S.selItem}은(는) 내 가판에서 못 판다`, null, null, at, "none");
      else { // 고르지 않았으면 팔 수 있는 물건 두 가지를 바로 올리게 한다
        const can = Object.keys(inv).filter((it) => inv[it] > 0 && stallSells(st, it) && it !== "휴대폰");
        for (const it of can.slice(0, 2)) A(`가판에 ${it} 올리기 (하나에 조가비 ${stallPrice(st, it)})`, () => send({ t: "stall_put", id: sid, item: it, n: inv[it] }), null, at, "store");
        if (!can.length) A("가판에 올릴 물건이 없다 (내 직업 물건만 판다)", null, null, at, "none");
      }
      for (const it of goods.slice(0, 3)) A(`가판에서 ${it} 내리기 (${st[5][it]})`, () => send({ t: "stall_take", id: sid, item: it }), null, at, "store");
    } else {
      for (const it of goods.slice(0, 4)) {
        const pr = stallPrice(st, it), have = inv["조가비"] || 0;
        A(`${it} 사기 · 조가비 ${pr}${(me.scaleStalls || []).includes(sid) ? " · 저울로 단다" : ""}${have < pr ? " (모자람)" : ""}`, () => send({ t: "stall_buy", id: sid, item: it }), null, at, have >= pr ? "store" : "none");
      }
      if (!goods.length) A(`${st[7] || "가판"}: 아직 올린 물건이 없다`, null, null, at, "none");
    }
    break;
  }
  // 쥐불놀이: 겨울·봄 밤, 불 붙은 횃불로 빈 밭둑을 태운다
  if (S.wx && ["겨울", "봄"].includes(S.wx.season) && ((S.snaps[S.snaps.length - 1] || {}).dark || 0) >= ((S.balance || {})["jwibul.dark"] ?? 0.4)) {
    for (const st of S.structs) {
      if ((st[1] !== "밭" && st[1] !== "논") || st[4] !== S.me.id || dist(st[2], st[3], S.pos.x, S.pos.y) > 3.8) continue;
      const fd = st[5] || {};
      if (fieldCrop(fd) || fd["쥐불"] === me.jwibulYear) continue;
      if (me.torch > 0) A(`${st[1]}둑에 쥐불 놓기 (땅심 +${(S.balance || {})["jwibul.soil"] ?? 20}, 쥐가 덜 꾄다)`, () => send({ t: "jwibul", id: st[0] }), "E", { x: st[2], y: st[3], kind: "struct" }, "gather");
      else A("쥐불을 놓으려면 불 붙은 횃불이 있어야 한다", null, null, { x: st[2], y: st[3], kind: "struct" }, "none");
      break;
    }
  }
  // 밭: 씨 뿌리기, 물 주기, 자라는 모습, 거두기
  for (const st of S.structs) {
    if (st[1] !== "밭" || dist(st[2], st[3], S.pos.x, S.pos.y) > 3.4) continue;
    const sid = st[0], at = { x: st[2], y: st[3], kind: "struct" }, fd = st[5] || {}, mine = st[4] === S.me.id, use = mine || (me.spouse && me.spouse[0] != null && me.spouse[0] === st[4]) || (st[6] ? st[6] === me.village : true);   // 서버 may_use 와 같게 (재미 시험 116: 남의 마을 밭에 "조 씨 뿌리기"가 떠 "남의 밭이다" 8번)
    const crop = fieldCrop(fd), wet = fieldWater(fd), soil = fieldSoil(fd);
    const soilTxt = soil < 60 ? ` · 땅심 ${Math.round(soil)} (지친 땅)` : "";
    if (mine && crop && !me.gosureDone) { const gf = ["떡", "쌀밥", "보리밥", "콩조밥", "조 죽", "열매", "도토리묵", "쑥떡", "약과", "개암"].find((k) => inv[k]); if (gf) A(`고수레 (${gf} 한 술 던지기) · 까마귀가 씨를 안 쫀다`, () => send({ t: "gosure", id: sid }), GUIDE.cur === "gosure" ? "E" : null, at, "give"); }   // 232장
    if (!mine && fd["콩"] > 1 && (fd["자람"] || 0) >= ((S.balance || {})["ks.ripe"] ?? 60) && me.ksOpen) A("콩서리 (몰래 콩대 뽑기 · 임자가 곁에 있으면 들킨다)", () => send({ t: "kongseori", id: sid }), GUIDE.cur === "kongseori" ? "E" : null, at, "gather");   // 282장
    if (inv["용두레"] && wet < 95 && nearRiver(st[2], st[3], (S.balance || {})["yd.bank"] ?? 8)) A(`용두레로 강물 퍼 대기 (물기 ${Math.round(wet)})`, () => send({ t: "yd_scoop", id: sid }), GUIDE.cur === "ydscoop" ? "E" : null, at, "gather");   // 314장
    if (inv["물 토기"] && wet < 90) A(`${mine ? "" : "이웃 "}밭에 물 주기 (물기 ${Math.round(wet)})`, () => send({ t: "water", id: sid }), crop && wet < 25 ? "E" : null, at, "gather");
    if ((inv["지렁이"] || 0) >= ((S.balance || {})["jiren.put"] ?? 2) && soil < 100 && mine) A(`밭에 지렁이 놓아주기 (땅심 ${Math.round(soil)} → ${Math.min(100, Math.round(soil + ((S.balance || {})["jiren.soil"] ?? 10)))})`, () => send({ t: "jiren_put", id: sid }), GUIDE.cur === "jirenput" ? "E" : null, at, "gather");   // 240장
    if (inv["거름"] && soil < 100 && mine) A(`밭에 거름 뿌리기 (땅심 ${Math.round(soil)} → ${Math.min(100, Math.round(soil + ((S.balance || {})["compost.soil"] ?? 25)))})`, () => send({ t: "manure", id: sid }), soil < 60 ? "E" : null, at, "gather");
    if (!crop && inv["경운기"] && (inv["전지"] || (me.tillLeft || 0) > 0) && !fd["갈이"] && mine) A(`경운기로 밭 갈기 (곁 빈 밭까지 · 땅심 +${(S.balance || {})["plow.soil"] ?? 10})`, () => send({ t: "plow", id: sid }), "E", at, "gather");   // 경운기 (359장)
    else if (!crop && inv["쟁기"] && (inv["말"] || inv["소"]) && !fd["갈이"] && mine) A(`${inv["말"] ? "말" : "소"} 쟁기로 밭 갈기 (땅심 +${(S.balance || {})["plow.soil"] ?? 10}, 더 거둔다)`, () => send({ t: "plow", id: sid }), "E", at, "gather");
    if (!crop && use) {
      const tired = soil < 60 && inv["콩"];
      if (inv["콩"]) A(`밭에 콩 심기 (콩 ${Math.min(inv["콩"], 6)})${tired ? " · 땅을 살린다" : ""}`, () => send({ t: "sow", id: sid, crop: "콩" }), tired || !inv["씨앗"] ? "E" : null, at, "gather");
      if (inv["씨앗"]) A(`밭에 조 씨 뿌리기 (씨앗 ${Math.min(inv["씨앗"], 6)})${soilTxt}`, () => send({ t: "sow", id: sid, crop: "씨앗" }), tired ? null : "E", at, "gather");
      if (inv["배추씨"]) A(`밭에 배추씨 뿌리기 (배추씨 ${Math.min(inv["배추씨"], 6)})`, () => send({ t: "sow", id: sid, crop: "배추씨" }), (GUIDE.cur === "baechusow" || GUIDE.cur === "ipcsow") ? "E" : null, at, "gather");
      if (inv["목화씨"]) A(`밭에 목화씨 심기 (목화씨 ${Math.min(inv["목화씨"], 6)})`, () => send({ t: "sow", id: sid, crop: "목화씨" }), GUIDE.cur === "cottonsow" ? "E" : null, at, "gather");   // 목화 (161장)
      if (inv["참외씨"]) A(`밭에 참외씨 심기 (참외씨 ${Math.min(inv["참외씨"], 6)})`, () => send({ t: "sow", id: sid, crop: "참외씨" }), GUIDE.cur === "melonsow" ? "E" : null, at, "gather");   // 참외 (171장)
      if (inv["호박씨"]) A(`밭에 호박씨 심기 (호박씨 ${Math.min(inv["호박씨"], 6)})`, () => send({ t: "sow", id: sid, crop: "호박씨" }), GUIDE.cur === "hobaksow" ? "E" : null, at, "gather");   // 호박 (182장)
      if (inv["메밀"]) A(`밭에 메밀 흩뿌리기 (메밀 ${Math.min(inv["메밀"], 6)}) · 빨리 여문다`, () => send({ t: "sow", id: sid, crop: "메밀" }), GUIDE.cur === "memilsow" ? "E" : null, at, "gather");   // 메밀 (190장)
      if (inv["보리"] && S.wx && ["가을", "겨울"].includes(S.wx.season)) A(`밭에 보리 뿌리기 (보리 ${Math.min(inv["보리"], 6)}) · 겨울을 난다`, () => send({ t: "sow", id: sid, crop: "보리" }), GUIDE.cur === "borisow" ? "E" : null, at, "gather");   // 보리 (197장)
      if (inv["옥수수씨"] && S.wx && ["봄", "여름"].includes(S.wx.season)) A(`밭에 옥수수씨 심기 (옥수수씨 ${Math.min(inv["옥수수씨"], 6)})`, () => send({ t: "sow", id: sid, crop: "옥수수씨" }), GUIDE.cur === "oksusow" ? "E" : null, at, "gather");   // 옥수수 (201장)
      if (inv["감자"] && S.wx && ["봄", "가을"].includes(S.wx.season)) A(`밭에 감자 묻기 (감자 ${Math.min(inv["감자"], 6)})`, () => send({ t: "sow", id: sid, crop: "감자" }), GUIDE.cur === "gamjasow" ? "E" : null, at, "gather");   // 감자 (210장)
      if (inv["무씨"] && S.wx && ["여름", "가을"].includes(S.wx.season)) A(`밭에 무씨 뿌리기 (무씨 ${Math.min(inv["무씨"], 6)})`, () => send({ t: "sow", id: sid, crop: "무씨" }), (GUIDE.cur === "musow" || (GUIDE.cur === "ipcsow" && !inv["배추씨"])) ? "E" : null, at, "gather");   // 무 (244장)
      if (inv["고구마"] && S.wx && ["봄", "여름"].includes(S.wx.season)) A(`밭에 고구마 묻기 (고구마 ${Math.min(inv["고구마"], 6)})`, () => send({ t: "sow", id: sid, crop: "고구마" }), GUIDE.cur === "ggsow" ? "E" : null, at, "gather");   // 고구마 (276장)
      if (inv["들깨"] && S.wx && ["봄", "여름"].includes(S.wx.season)) A(`밭에 들깨 뿌리기 (들깨 ${Math.min(inv["들깨"], 6)})`, () => send({ t: "sow", id: sid, crop: "들깨" }), GUIDE.cur === "deulsow" ? "E" : null, at, "gather");   // 들깨 (215장)
      if (!inv["콩"] && !inv["씨앗"] && !inv["배추씨"] && !inv["목화씨"] && !inv["참외씨"] && !inv["호박씨"] && !inv["메밀"] && !inv["보리"] && !inv["옥수수씨"] && !inv["감자"] && !inv["들깨"] && !inv["무씨"] && !inv["고구마"]) A(`빈 밭: 씨앗이나 콩을 구해 오자${soilTxt}`, null, null, at, "none");
    } else if (!crop) { /* 남의 빈 밭: 할 것이 없다 */ }
    else if (fd["자람"] >= 100 && use) A(`${crop[0]} 거두기 (${crop[1]}포기)`, () => send({ t: "harvest", id: sid }), "E", at, "loot");
    else A(`${mine ? "내 " : ""}${crop[0]} 밭: ${S.wx && S.wx.season === "겨울" ? "언 땅, 봄을 기다린다" : `${Math.floor(fd["자람"] || 0)}% 자람`} · ${crop[1]}포기 · ${wet <= 0 ? "바싹 말랐다!" : wet < 25 ? "목마르다" : "물기 " + Math.round(wet)}`, null, null, at, "none");
    break;
  }
  // 논: 물꼬 트기·막기, 볍씨 뿌리기, 거두기
  for (const st of S.structs) {
    if (st[1] !== "논" || dist(st[2], st[3], S.pos.x, S.pos.y) > 3.6) continue;
    const sid = st[0], at = { x: st[2], y: st[3], kind: "struct" }, fd = st[5] || {}, crop = fieldCrop(fd), wet = fieldWater(fd), open = !!fd["물꼬"];
    const storm = S.wx && S.wx.w === "storm";
    if (crop && fd["자람"] >= 100) A(`벼 거두기 (${crop[1]}포기)`, () => send({ t: "harvest", id: sid }), "E", at, "loot");
    if (open && storm) A("폭우다! 물꼬 막기 (벼가 쓸려 간다)", () => send({ t: "sluice", id: sid }), "E", at, "revive");   // 맑을 땐 막기 단추를 감춘다 (E를 누르다 물꼬를 막지 않게)
    else if (!open) A(`물꼬 트기 (강물 대기 · 물기 ${Math.round(wet)})`, () => send({ t: "sluice", id: sid }), !storm && (!crop || wet < 60) ? "E" : null, at, "gather");
    if (!crop) { if (inv["볍씨"]) A(`논에 볍씨 뿌리기 (볍씨 ${Math.min(inv["볍씨"], 6)})`, () => send({ t: "sow", id: sid, crop: "볍씨" }), open || wet >= 60 ? "E" : null, at, "gather"); else A("빈 논: 강 하류 습지의 들벼에서 볍씨를 훑어 오자", null, null, at, "none"); }
    else if (fd["자람"] < 100) A(`논: 벼 ${Math.floor(fd["자람"] || 0)}% 자람 · ${crop[1]}포기 · ${open ? "물이 찰랑인다" : wet < 60 ? "물이 모자라다" : "물기 " + Math.round(wet)}`, null, null, at, "none");
    break;
  }
  // 둑: 깎였으면 돌로 메우기
  for (const st of S.structs) {
    if (st[1] !== "둑" || dist(st[2], st[3], S.pos.x, S.pos.y) > 3.4) continue;
    const hp = (st[5] || {})["튼튼"] ?? 100, at = { x: st[2], y: st[3], kind: "struct" };
    if (hp < 100 && (inv["돌"] || 0) >= 2) A(`둑 메우기 (돌 2, 튼튼함 ${Math.round(hp)})`, () => send({ t: "levee_fix", id: st[0] }), "E", at, "village");
    else A(`둑 · 튼튼함 ${Math.round(hp)}`, null, null, at, "none");
    break;
  }
  // 곡식 독: 곡식 넣기 (쥐가 못 든다)
  for (const st of S.structs) {
    if (st[1] !== "곡식 독" || dist(st[2], st[3], S.pos.x, S.pos.y) > 3.4) continue;
    const at = { x: st[2], y: st[3], kind: "struct" }, GR = ["조", "콩", "쌀", "도토리", "도토리 가루", "가루", "볍씨", "씨앗"], fi = st[5] || {};
    const mine = GR.reduce((a, k) => a + (inv[k] || 0), 0), inJar = GR.reduce((a, k) => a + (fi[k] || 0), 0);
    if (mine && inJar < ((S.balance || {})["grainjar.cap"] ?? 60)) A(`곡식 독에 곡식 붓기 (${mine}줌)`, () => send({ t: "grainjar_put", id: st[0] }), "E", at, "store");
    if (me.hunger < 30) { const k = GR.find((x) => fi[x] && foods.includes(x)); if (k) A(`곡식 독에서 ${k} 꺼내기`, () => send({ t: "grainjar_take", id: st[0], item: k, n: 2 }), null, at, "store"); }
    A(`곡식 독 · ${inJar}줌`, null, null, at, "none");
    break;
  }
  // 연: 띄우기 / 내리기
  if (inv["연"]) { if (me.kiteH > 0) A(`연 내리기 (높이 ${Math.round(me.kiteH)}m)`, () => send({ t: "kite_fly" }), null, null, "none"); else if (S.wx && !/rain|storm/.test(S.wx.w || "")) A("연 띄우기", () => send({ t: "kite_fly" }), null, null, "none"); }
  // 과녁: 곁에선 화살 뽑기, 6~20m 떨어져선 쏘기
  for (const st of S.structs) {
    if (st[1] !== "과녁") continue;
    const d = dist(st[2], st[3], S.pos.x, S.pos.y), at = { x: st[2], y: st[3], kind: "struct" }, B_ = S.balance || {}, n = (st[5] || {})["화살"] || 0;
    if (d <= 3.4 && n) A(`과녁에서 화살 뽑기 (${n})`, () => send({ t: "target_pull", id: st[0] }), "E", at, "loot");
    else if (d >= (B_["archery.min_dist"] ?? 6) && d <= (B_["hunt.bow_range"] ?? 20) && inv["활"] && inv["화살"]) A(`과녁 쏘기 (${Math.round(d)}m, 화살 ${inv["화살"]})`, () => send({ t: "target_shoot", id: st[0] }), "E", null, "gather");
    else continue;
    break;
  }
  // 물감: 내 윗옷 물들이기 (이웃에게 줄 것은 남긴다)
  { const dy = ["쪽물", "열매물"].find((k) => inv[k]); if (dy && GUIDE.cur !== "dyegift") A(`${dy}로 윗옷 물들이기`, () => send({ t: "use", item: dy }), null, null, "none"); }
  // 돌탑: 돌 얹고 소원 빌기
  for (const st of S.structs) {
    if (st[1] !== "돌탑" || dist(st[2], st[3], S.pos.x, S.pos.y) > 3.4) continue;
    const n = (st[5] || {})["돌"] || 0, at = { x: st[2], y: st[3], kind: "struct" };
    if (inv["돌"]) A(me.wishedToday ? `돌탑에 돌 얹기 (${n}개)` : `돌탑에 돌 얹고 소원 빌기 (${n}개)`, () => send({ t: "cairn_add", id: st[0] }), "E", at, "store");
    else A(`돌탑 · 돌 ${n}개 · 얹을 돌이 없다`, null, null, at, "none");
    break;
  }
  // 솟대: 하루 한 번 빌기
  for (const st of S.structs) {
    if (st[1] !== "솟대" || dist(st[2], st[3], S.pos.x, S.pos.y) > 3.2) continue;
    const at = { x: st[2], y: st[3], kind: "struct" };
    if (me.prayedToday) A("솟대 · 오늘은 이미 빌었다", null, null, at, "none");
    else A("솟대 아래에서 빌기", () => send({ t: "sotdae_pray", id: st[0] }), "E", at, "village");
    break;
  }
  // 첨성대: 맑은 밤 별 보기
  for (const st of S.structs) {
    if (st[1] !== "첨성대" || dist(st[2], st[3], S.pos.x, S.pos.y) > ((S.balance || {})["cheom.reach"] ?? 3.5)) continue;
    const at = { x: st[2], y: st[3], kind: "struct" }, dk = (S.snaps[S.snaps.length - 1] || {}).dark || 0;
    if (me.starTonight) A("첨성대 · 오늘 밤 하늘은 다 읽었다", null, null, at, "none");
    else if (dk < ((S.balance || {})["cheom.dark"] ?? 0.6)) A("첨성대 · 밤이 되면 별을 읽는다", null, null, at, "none");
    else if (S.wx && ["rain", "storm", "snow", "cloudy"].includes(S.wx.w)) A("첨성대 · 구름이 껴 별이 안 보인다", null, null, at, "none");
    else A("첨성대에 올라 별 보기 (내일 재앙을 미리 읽는다)", () => send({ t: "star_gaze", id: st[0] }), "E", at, "village");
    break;
  }
  // 비누: 불 곁 재 긁기, 물가에서 씻기
  if (me.ashNear > 0 && (GUIDE.done.has("ash") || GUIDE.cur === "ash" || GUIDE.cur === "jangmadry" || GUIDE.cur === "nrgash" || (inv["재"] || 0) > 0)) { const f = nearFireAt(S.pos.x, S.pos.y, (S.balance || {})["soap.reach"] ?? 3.5); A(`재 긁어 담기 (${me.ashNear})`, () => send({ t: "ash_take", id: f ? f[0] : undefined }), GUIDE.cur === "ash" || GUIDE.cur === "jangmadry" ? "E" : null, null, "gather"); }   // 재는 137장부터 (재미 시험: 첫날 불가에서 재만 긁어 가방이 찼다)
  if (inv["비누"] && me.washWater && !(me.clean > 60)) A("비누로 씻기 (배탈·돌림병이 덜 든다)", () => send({ t: "soap_wash" }), GUIDE.cur === "wash" ? "E" : null, null, "gather");
  // 불볕더위: 물 토기 마시기
  if ((me.heat || 0) >= 30 && inv["물 토기"]) A("물 토기 마시기 (더위 식히기)", () => send({ t: "use", item: "물 토기" }), "E", null, "gather");
  // 까치밥: 나무 가지 끝에 감·열매를 남긴다
  if ((inv["감"] || (inv["열매"] || 0) >= 2) && (me.kkachi || 0) < 1200 && nearestRes("tree", 0, (S.balance || {})["kkachi.reach"] ?? 3)) A(`나무에 까치밥 남기기 (${inv["감"] ? "감 1" : "열매 2"})`, () => send({ t: "kkachi_feed" }), GUIDE.cur === "kkachifeed" ? "E" : null, null, "gather");
  // 반딧불이: 주머니에 담기
  if (inv["반딧불 주머니"] && (me.flies || 0) < ((S.balance || {})["fly.cap"] ?? 12)) {
    const sw = ((S.ff || [])[0] || []).filter((q) => dist(q[1], q[2], S.pos.x, S.pos.y) <= ((S.balance || {})["fly.reach"] ?? 2.5)).sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0];
    if (sw) A(`반딧불이 담기 (주머니 ${me.flies || 0}마리)`, () => send({ t: "fly_catch", i: sw[0] }), "E", null, "gather");
  }
  // 독사: 지팡이로 잡기 (없으면 물러서라는 표시)
  for (const sn of (S.sn || [])) {
    if (dist(sn[1], sn[2], S.pos.x, S.pos.y) > ((S.balance || {})["snake.catch"] ?? 3)) continue;
    const at = { x: sn[1], y: sn[2], kind: "spot" };
    if (inv["지팡이"]) A("지팡이로 독사 잡기", () => send({ t: "snake_catch", i: sn[0] }), "E", at, "gather");
    else A("독사다! 뒤로 물러서자 (지팡이가 있으면 잡는다)", null, null, at, "none");
    break;
  }
  // 동굴: 횃불을 들고 굴 속 살피기
  for (const cv of (S.cv || [])) {
    if (dist(cv[1], cv[2], S.pos.x, S.pos.y) > ((S.balance || {})["cave.reach"] ?? 3.5)) continue;
    const at = { x: cv[1], y: cv[2], kind: "spot" }, done = (me.caveToday || []).includes(cv[0]);
    if (done) A("굴 · 오늘은 이미 샅샅이 뒤졌다", null, null, at, "none");
    else if (me.torch > 0) A("횃불 들고 굴 속 살피기 (박쥐똥·수정)" + (S.wx && S.wx.season === "겨울" ? " · 겨울잠 자는 곰 조심" : ""), () => send({ t: "cave_explore" }), "E", at, "gather");
    else A("굴 · 칠흑이다. 횃불을 붙여 들고 오자", null, null, at, "none");
    break;
  }
  // 태풍: 집 지붕을 밧줄로 동여매기 (징조가 보이거나 안내 중일 때)
  if ((S.wx && S.wx.typhoon) || GUIDE.cur === "taepungtie") for (const st of S.structs) {
    const B_ = S.balance || {}, need = B_["taepung.rope"] ?? 2;
    if (!(recipes[st[1]] || {}).home || (st[5] || {})["동여맴"] || dist(st[2], st[3], S.pos.x, S.pos.y) > (B_["taepung.reach"] ?? 4)) continue;
    const mine = st[4] === me.id, ok = (inv["밧줄"] || 0) >= need;
    A(ok ? `${mine ? "" : "이웃 "}지붕 밧줄로 동여매기 (밧줄 ${need})${S.wx && S.wx.typhoon ? " · 태풍이 온다!" : ""}` : `지붕 동여매기 · 밧줄 ${need}개가 있어야`, ok ? () => send({ t: "taepung_tie", id: st[0] }) : null, ok ? "E" : null, { x: st[2], y: st[3], kind: "struct" }, ok ? (S.wx && S.wx.typhoon ? "revive" : "build") : "none");
    break;
  }
  // 책꽂이: 손에 익힌 것을 책으로 쓰고, 모르는 것을 읽는다
  for (const st of S.structs) {
    const B_ = S.balance || {};
    if (st[1] !== "책꽂이" || dist(st[2], st[3], S.pos.x, S.pos.y) > (B_["book.reach"] ?? 3.5)) continue;
    const at = { x: st[2], y: st[3], kind: "struct" }, shelf = st[5] || {}, known = new Set(me.knows || []);
    for (const r of Object.keys(shelf).filter((r) => !known.has(r)).slice(0, 3)) A(`'${r}' 책 읽기 (만드는 법을 배운다)`, () => send({ t: "book_read", id: st[0], r }), GUIDE.cur === "bookread" ? "E" : null, at, "teach");
    const can = (inv["한지"] || 0) >= (B_["book.paper"] ?? 2) && inv["먹"] && (inv["붓"] || inv["황모붓"] || inv["타자기"]);   // 781장 타자기
    for (const r of (me.mastered || []).filter((r) => !(r in shelf)).slice(0, can ? 2 : 1)) A(can ? `'${r}' 만드는 법을 책으로 쓰기` : `'${r}' 책 쓰기 · 한지 ${B_["book.paper"] ?? 2}, 먹, 붓이 있어야`, can ? () => send({ t: "book_write", id: st[0], r }) : null, can && (GUIDE.cur === "bookwrite" || GUIDE.cur === "tpwbook") ? "E" : null, at, can ? "teach" : "none");
    break;
  }
  // 망원경: 선 자리에서 멀리 보기
  if (inv["망원경"]) A(me.scoping ? "망원경에서 눈 떼기" : `망원경으로 멀리 보기${me.onTower ? " (망루 위라 더 멀리)" : ""}`, () => send({ t: "scope_look" }), GUIDE.cur === "scopelook" && !me.scoping ? "E" : null, { x: S.pos.x, y: S.pos.y, kind: "spot" }, me.scoping ? "none" : "village");
  // 망루: 올라가 멀리 살피기
  for (const st of S.structs) {
    if (st[1] !== "망루" || dist(st[2], st[3], S.pos.x, S.pos.y) > ((S.balance || {})["tower.reach"] ?? 2.5)) continue;
    const at = { x: st[2], y: st[3], kind: "struct" };
    A(me.onTower ? "망루에서 내려오기" : "망루에 올라 멀리 살피기", () => send({ t: "tower_climb", id: st[0] }), "E", at, me.onTower ? "none" : "village");
    break;
  }
  // 얼음 굴: 얼음덩이·생고기·물고기 넣기, 꺼내기
  for (const st of S.structs) {
    if (st[1] !== "얼음 굴" || dist(st[2], st[3], S.pos.x, S.pos.y) > 3.4) continue;
    const fi = st[5] || {}, at = { x: st[2], y: st[3], kind: "struct" }, bl = S.balance || {}, food = (fi["생고기"] || 0) + (fi["물고기"] || 0);
    if ((inv["얼음덩이"] && (fi["얼음덩이"] || 0) < (bl["ice.cap"] ?? 12)) || ((inv["생고기"] || inv["물고기"]) && food < (bl["ice.food_cap"] ?? 20))) A(`얼음 굴에 ${inv["얼음덩이"] ? "얼음덩이" : ""}${inv["얼음덩이"] && (inv["생고기"] || inv["물고기"]) ? "·" : ""}${inv["생고기"] || inv["물고기"] ? "고기" : ""} 넣기`, () => send({ t: "ice_put", id: st[0] }), "E", at, "store");
    if (st[4] === S.me.id && !bagFull(me)) for (const it of ["생고기", "물고기"]) if (fi[it] && (me.hunger < 60 || GUIDE.cur === "icesummer")) A(`얼음 굴에서 ${it} 꺼내기 (${fi[it]})`, () => send({ t: "ice_take", id: st[0], item: it, n: 2 }), null, at, "store");
    if (st[4] === S.me.id && !bagFull(me) && fi["얼음덩이"] && GUIDE.cur === "icesummer") A(`얼음 굴에서 얼음덩이 꺼내기 (${fi["얼음덩이"]})`, () => send({ t: "ice_take", id: st[0], item: "얼음덩이", n: 1 }), null, at, "store");
    A(`얼음 굴 · 얼음 ${fi["얼음덩이"] || 0} · 고기 ${food}${!fi["얼음덩이"] && food ? " · 얼음이 없어 상한다!" : ""}`, null, null, at, "none");
  }
  // 숯가마: 장작 넣어 뜸 들이기, 숯 꺼내기
  for (const st of S.structs) {
    if (st[1] !== "숯가마" || dist(st[2], st[3], S.pos.x, S.pos.y) > 3.4) continue;
    const fi = st[5] || {}, at = { x: st[2], y: st[3], kind: "struct" }, cap = (S.balance || {})["char.cap"] ?? 8;
    if (fi["숯"]) A(`숯가마에서 숯 꺼내기 (${fi["숯"]})`, () => send({ t: "char_take", id: st[0] }), "E", at, "loot");
    else if (!fi["굽는"] && (inv["장작"] || 0) >= 2) A(`숯가마에 장작 ${Math.min(cap, inv["장작"])}개 넣고 뜸 들이기`, () => send({ t: "char_put", id: st[0] }), "E", at, "store");
    A(fi["숯"] ? "숯가마 · 숯이 다 되었다!" : fi["굽는"] ? `숯가마 · 뜸 들이는 중 (${Math.ceil(fi["굽는"] / 60)}분)` : "숯가마 · 비었다 (장작 둘 이상)", null, null, at, "none");
  }
  // 누에 채반: 누에·뽕잎 넣기, 고치 거두기
  for (const st of S.structs) {
    if (st[1] !== "누에 채반" || dist(st[2], st[3], S.pos.x, S.pos.y) > 3.4) continue;
    const fi = st[5] || {}, at = { x: st[2], y: st[3], kind: "struct" }, bl = S.balance || {}, cap = bl["silk.cap"] ?? 6, lcap = bl["silk.leaf_cap"] ?? 12;
    const worms = fi["누에"] || 0, leaves = fi["뽕잎"] || 0;
    if (fi["고치"]) A(`채반에서 고치 거두기 (${fi["고치"]})`, () => send({ t: "silk_take", id: st[0] }), "E", at, "loot");
    else if ((inv["누에"] && worms < cap) || (inv["뽕잎"] && (worms || inv["누에"]) && leaves < lcap)) A(`채반에 ${inv["누에"] && worms < cap ? "누에·" : ""}뽕잎 넣기 (잎 ${leaves}/${lcap})`, () => send({ t: "silk_put", id: st[0] }), "E", at, "store");
    A(worms ? `누에 채반 · ${worms}마리 ${Math.floor(fi["자람"] || 0)}% 자람 · 잎 ${leaves}${leaves ? "" : " · 배고프다!"}` : fi["고치"] ? "누에 채반 · 고치를 지었다!" : "누에 채반 · 비었다", null, null, at, "none");
  }
  // 해시계: 그림자 읽기
  for (const st of S.structs) {
    if (st[1] !== "해시계" || dist(st[2], st[3], S.pos.x, S.pos.y) > 3.4) continue;
    const at = { x: st[2], y: st[3], kind: "struct" }, dk = (S.snaps[S.snaps.length - 1] || {}).dark || 0;
    if (dk <= 0.3) A(me.seasonDay ? `해시계 그림자 읽기 · ${S.wx ? S.wx.season : ""} ${me.seasonDay[0]}일째, 다음 철까지 ${me.seasonDay[1]}일` : "해시계 그림자 읽기 (날을 셀 줄 알게 된다)", () => send({ t: "sundial_read", id: st[0] }), me.calendar ? null : "E", at, "story");
    else A("해시계 · 밤엔 그림자가 없다", null, null, at, "none");
    break;
  }
  // 도랑: 메워지면 쳐내기
  for (const st of S.structs) {
    if (st[1] !== "도랑" || dist(st[2], st[3], S.pos.x, S.pos.y) > 3.4) continue;
    const fi = st[5] || {}, at = { x: st[2], y: st[3], kind: "struct" }, f = S.structs.find((x) => x[0] === fi["밭"]);
    if (fi["메움"]) A(inv["돌괭이"] ? "도랑 쳐내기 (메워진 흙)" : "도랑이 메워졌다 · 돌괭이가 있어야 쳐낸다", inv["돌괭이"] ? () => send({ t: "ditch_clear", id: st[0] }) : null, inv["돌괭이"] ? "E" : null, at, inv["돌괭이"] ? "build" : "none");
    else A(f ? `도랑 · ${Math.round(dist(st[2], st[3], f[2], f[3]))}m 밖 밭에 물이 흐른다 (물기 ${Math.round((f[5] || {})["물"] ?? 0)})` : "도랑 · 물 댈 밭이 없다", null, null, at, "none");
    break;
  }
  // 통발: 미끼 넣기·건지기
  for (const st of S.structs) {
    if (st[1] !== "통발" || dist(st[2], st[3], S.pos.x, S.pos.y) > 3.4) continue;
    const fi = st[5] || {}, at = { x: st[2], y: st[3], kind: "struct" }, n = (fi["물고기"] || 0) + (fi["가재"] || 0), bait = ["열매", "비지", "뼈", "생고기"].find((k) => inv[k]), mine = st[4] === S.me.id;
    if (!mine) { A(`남의 통발${n ? ` · ${n}마리 들었다` : ""}`, null, null, at, "none"); break; }
    if (n) A(`통발 건지기 (${[fi["물고기"] ? `물고기 ${fi["물고기"]}` : "", fi["가재"] ? `가재 ${fi["가재"]}` : ""].filter(Boolean).join(" · ")})`, () => send({ t: "tongbal_take", id: st[0] }), "E", at, "loot");
    if (!fi["미끼"] && bait) A(`통발에 미끼 넣기 (${bait})`, () => send({ t: "tongbal_bait", id: st[0], item: bait }), n ? null : "E", at, "store");
    A(fi["미끼"] ? `통발 · 미끼 냄새가 퍼진다${n ? ` (${n}/${(S.balance || {})["tongbal.cap"] ?? 3})` : ""}` : bait ? "통발 · 미끼가 없다" : "통발 · 미끼가 없다 (열매·비지·뼈·생고기)", null, null, at, "none");
    break;
  }
  // 두엄 더미: 쌓기·거름 푸기
  for (const st of S.structs) {
    if (st[1] !== "두엄 더미" || dist(st[2], st[3], S.pos.x, S.pos.y) > 3.4) continue;
    const fi = st[5] || {}, at = { x: st[2], y: st[3], kind: "struct" }, cap = (S.balance || {})["compost.cap"] ?? 12, stuff = ["비지", "뼈", "독버섯", "짚", "마른풀"].filter((k) => inv[k]);
    if (fi["거름"] > 0) A(`두엄 더미에서 거름 푸기 (${fi["거름"]})`, () => send({ t: "compost_take", id: st[0] }), "E", at, "loot");
    if (stuff.length && (fi["삭는"] || 0) < cap) A(`두엄 더미에 ${stuff.slice(0, 2).join("·")} 쌓기 (${fi["삭는"] || 0}/${cap})`, () => send({ t: "compost_put", id: st[0] }), fi["거름"] ? null : "E", at, "store");
    A(fi["삭는"] ? `두엄 · 삭는 중 (${fi["삭는"]}개, ${Math.ceil((fi["익음"] || 0) / 60)}분)` : "두엄 더미 · 비었다", null, null, at, "none");
    break;
  }
  // 덕장: 물고기·생고기 걸기, 다 마르면 거두기
  for (const st of S.structs) {
    if (st[1] !== "덕장" || dist(st[2], st[3], S.pos.x, S.pos.y) > 3.4) continue;
    const fi = st[5] || {}, at = { x: st[2], y: st[3], kind: "struct" }, raw = (fi["물고기"] || 0) + (fi["생고기"] || 0) + (fi["감"] || 0) + (fi["삶은 고사리"] || 0) + (fi["무청"] || 0), dry = (fi["말린 생선"] || 0) + (fi["육포"] || 0) + (fi["곶감"] || 0) + (fi["말린 고사리"] || 0) + (fi["시래기"] || 0) + (fi["황태"] || 0), cap = (S.balance || {})["rack.cap"] ?? 6;
    if (inv["건조기"] && !fi["건조기"]) A("덕장에 건조기 달기", () => send({ t: "use", item: "건조기" }), "E", at, "build");   // 전기 건조기 (356장)
    if (fi["건조기"] && inv["전지"] && (fi["전기"] || 0) < 120 && !gridNearC(st[2], st[3])) A(`건조기에 전지 잇기${(fi["전기"] || 0) > 0 ? ` (${Math.round(fi["전기"] / 60)}분)` : ""}`, () => send({ t: "dry_on", id: st[0] }), "E", at, "light");
    if (dry) A(`덕장에서 마른 것 거두기 (${dry})`, () => send({ t: "rack_take", id: st[0] }), "E", at, "loot");
    else if ((inv["물고기"] || inv["생고기"] || inv["감"] || inv["삶은 고사리"] || inv["무청"]) && raw < cap) A(`덕장에 ${inv["물고기"] || inv["생고기"] ? "물고기·고기" : inv["감"] ? "감" : inv["무청"] ? "무청" : "고사리"} 걸기 (${raw}/${cap})`, () => send({ t: "rack_put", id: st[0] }), "E", at, "store");
    A(dry ? "덕장 · 다 말랐다" : raw ? `덕장 · 마르는 중 (${Math.ceil((fi["말림"] || 0) / 60)}분)` : "덕장 · 비었다", null, null, at, "none");
    break;
  }
  // 올가미와 토끼 우리
  for (const st of S.structs) {
    if ((st[1] !== "올가미" && st[1] !== "토끼 우리") || dist(st[2], st[3], S.pos.x, S.pos.y) > 3.4) continue;
    const fi = st[5] || {}, at = { x: st[2], y: st[3], kind: "struct" };
    if (st[1] === "올가미") {
      if (fi["토끼"]) A("올가미에서 산 토끼 꺼내기", () => send({ t: "snare_take", id: st[0] }), "E", at, "loot");
      else if (fi["미끼"]) A("올가미 · 미끼를 걸었다. 멀찍이 물러나 기다리자", null, null, at, "none");
      else if (inv["열매"] || inv["콩"] || inv["조"]) A("올가미에 미끼 걸기 (열매)", () => send({ t: "snare_bait", id: st[0] }), "E", at, "gather");
      else A("올가미 · 미끼로 걸 열매가 필요하다", null, null, at, "none");
    } else {
      const n = fi["토끼"] || 0, food = fi["먹이"] || 0;
      if (inv["산 토끼"]) A(`우리에 산 토끼 넣기 (${n}마리)`, () => send({ t: "hutch_put", id: st[0] }), "E", at, "store");
      if (n && (inv["마른풀"] || inv["열매"] || inv["콩"]) && food < ((S.balance || {})["hutch.food_cap"] ?? 6000) - 600) A(`우리에 먹이 주기 (${food > 0 ? "남은 먹이 " + Math.ceil(food / Math.max(1, n) / 60) + "분" : "먹이가 없다!"})`, () => send({ t: "hutch_feed", id: st[0] }), inv["산 토끼"] ? null : "E", at, "store");
      A(`토끼 우리 · ${n}마리${n && !(food > 0) ? " · 배고프다!" : ""}${n === 1 ? " · 한 마리 더 넣어야 새끼를 친다" : ""}`, null, null, at, "none");
      if (n >= 3) A(`우리 토끼 하나 잡기 (고기·가죽, 둘은 남긴다)`, () => send({ t: "hutch_take", id: st[0] }), null, at, "none");
    }
    break;
  }
  // 지도
  if (inv["지도"]) A("지도 펼쳐 보기 (N)", () => setPanel("map"), null, null, "none");
  // 흙피리 불기
  if (me.village != null && !me.pumasiToday && !(me.pumasiNope > 0)) { const near = curPeople().filter((q) => q[0] !== me.id && !(q[4] & 2) && dist(q[1], q[2], S.pos.x, S.pos.y) < ((S.balance || {})["pumasi.range"] ?? 60)).length; if (near) A(`품앗이 청하기 (이웃 ${near}명 곁에)`, () => send({ t: "pumasi_call" }), null, null, "village"); }
  if (inv["막걸리"]) A(me.drunk ? "막걸리 · 이미 취했다" : `막걸리 한 사발 마시기${me.tipsy > 0 ? " · 얼큰하다" : ""}`, me.drunk ? null : () => send({ t: "use", item: "막걸리" }), null, null, me.drunk ? "none" : "drink");
  if (inv["북"]) A(me.drumRest > 0 ? `북 · 팔을 쉬는 중 (${me.drumRest}초)` : "북 치기 (곁 사람들 흥이 난다)", me.drumRest > 0 ? null : () => send({ t: "drum_beat" }), null, null, me.drumRest > 0 ? "none" : "story");
  if (inv["탈"] && !(me.dancing > 0)) A(me.talchumRest > 0 ? `탈춤: 숨 고르는 중 (${me.talchumRest}초)` : "탈 쓰고 춤판 벌이기 (구경꾼이 모인다)", me.talchumRest > 0 ? null : () => send({ t: "talchum" }), null, null, me.talchumRest > 0 ? "none" : "story");
  if (inv["흙피리"] && !(me.fluting > 0)) A("흙피리 불기 (이웃이 모여든다)", () => send({ t: "flute_play" }), null, null, "story");
  else if (me.fluting > 0) A(`흙피리 가락이 퍼진다 (${me.fluting}초)`, null, null, null, "none");
  // 쇠부리: 강가 모래톱에서 사철 일기, 쇠부리 가마 지피기·꺼내기
  { const edge = Math.abs(S.pos.x - riverX(S.pos.y)) - riverW(S.pos.y) / 2;
    if ((inv["토기"] || inv["물 토기"]) && edge > -1 && edge < ((S.balance || {})["iron.bank"] ?? 3) && !(S.wx && S.wx.season === "겨울") && (inv["사철"] || recipes["쇠부리 가마"] && (GUIDE.cur === "sachul" || myStructs().some((st) => st[1] === "쇠부리 가마"))))
      A(`토기로 모래 일어 사철 거르기 (사철 ${inv["사철"] || 0})`, () => send({ t: "iron_pan" }), GUIDE.cur === "sachul" ? "E" : null, null, "gather"); }
  for (const st of S.structs) {
    if (st[1] !== "쇠부리 가마" || dist(st[2], st[3], S.pos.x, S.pos.y) > 3.4) continue;
    const fi = st[5] || {}, at = { x: st[2], y: st[3], kind: "struct" }, B_ = S.balance || {}, ore = B_["iron.ore"] ?? 4, coal = B_["iron.coal"] ?? 3;
    if (inv["전기 풀무"] && !fi["전기 풀무"]) A(`${st[1]}에 전기 풀무 달기`, () => send({ t: "use", item: "전기 풀무" }), "E", at, "build");   // 전기 풀무 (354장)
    if (fi["전기 풀무"] && inv["전지"] && (fi["전기"] || 0) < 120 && !gridNearC(st[2], st[3])) A(`전기 풀무에 전지 잇기${(fi["전기"] || 0) > 0 ? ` (${Math.round(fi["전기"] / 60)}분)` : ""}`, () => send({ t: "bf_on", id: st[0] }), "E", at, "light");
    if (fi["쇠"] > 0) A(`쇠부리 가마에서 쇠 꺼내기 (${fi["쇠"]}덩이)`, () => send({ t: "iron_take", id: st[0] }), "E", at, "loot");
    else if (fi["부리는"] > 0) A(`쇠가 녹는 중 · ${Math.ceil(fi["부리는"])}초 ${fi["바람"] ? "(전기 풀무가 바람을 넣는다)" : "(곁에서 풀무를 밟으면 빨라진다)"}`, null, null, at, "none");
    else if ((inv["사철"] || 0) >= ore && (inv["숯"] || 0) >= coal) A(`쇠부리 가마 지피기 (사철 ${ore}, 숯 ${coal})`, () => send({ t: "iron_smelt", id: st[0] }), "E", at, "fuel");
    else A(`쇠부리 가마 · 사철 ${inv["사철"] || 0}/${ore}, 숯 ${inv["숯"] || 0}/${coal}`, null, null, at, "none");
    break;
  }
  // 다듬잇돌: 방망이로 삼베 두드리기
  for (const st of S.structs) {
    if (st[1] !== "다듬잇돌" || dist(st[2], st[3], S.pos.x, S.pos.y) > 3.4) continue;
    const at = { x: st[2], y: st[3], kind: "struct" };
    if (inv["방망이"] && inv["삼베"]) A(`다듬잇돌에 삼베 두드리기 (삼베 ${inv["삼베"]})`, () => send({ t: "dadum", id: st[0] }), "E", at, "gather");
    else A(inv["방망이"] ? "다듬잇돌 · 두드릴 삼베가 없다" : "다듬잇돌 · 방망이가 있어야 한다", null, null, at, "none");
    break;
  }
  // 허수아비: 삿갓 씌우기
  for (const st of S.structs) {
    if (st[1] !== "허수아비" || dist(st[2], st[3], S.pos.x, S.pos.y) > 3.4) continue;
    const at = { x: st[2], y: st[3], kind: "struct" }, fi = st[5] || {};
    if (!fi["삿갓"] && inv["삿갓"]) A("허수아비에게 삿갓 씌우기 (참새가 더 잘 속는다)", () => send({ t: "scarecrow_dress", id: st[0] }), "E", at, "gather");
    else A(fi["삿갓"] ? "허수아비 · 삿갓을 쓰고 밭을 지킨다" : "허수아비 · 삿갓을 씌우면 더 잘 속는다", null, null, at, "none");
    break;
  }
  // 305장 너와집: 내 집 지붕에 너와를 얹는다
  if (inv["너와"]) for (const st of S.structs) {
    if (st[4] !== me.id || !(recipes[st[1]] && recipes[st[1]].home) || st[1] === "기와집" || (st[5] || {})["너와"] || dist(st[2], st[3], S.pos.x, S.pos.y) > ((S.balance || {})["neowa.reach"] ?? 5) - 0.4) continue;
    const B_ = S.balance || {}, nd = B_["neowa.need"] ?? 8, ns = B_["neowa.stones"] ?? 4, ok = (inv["너와"] || 0) >= nd && (inv["돌"] || 0) >= ns;
    A(ok ? `지붕에 너와 얹기 (너와집)` : `너와 지붕 · 너와 ${inv["너와"] || 0}/${nd}, 누름돌 ${inv["돌"] || 0}/${ns}`, ok ? () => send({ t: "neowa", id: st[0] }) : null, ok && GUIDE.cur === "neowaroof" ? "E" : null, { x: st[2], y: st[3], kind: "struct" }, ok ? "build" : "none");
    break;
  }
  // 이엉 잇기: 삭은 지붕에 새 이엉을 얹는다
  for (const st of S.structs) {
    if (st[4] !== me.id || !(recipes[st[1]] && recipes[st[1]].home) || dist(st[2], st[3], S.pos.x, S.pos.y) > 4.6) continue;
    const roof = (st[5] || {})["지붕"] ?? 100, B_ = S.balance || {}, at = { x: st[2], y: st[3], kind: "struct" };
    if (roof < (B_["thatch.full"] ?? 90)) {
      if (inv["이엉"]) A(`지붕에 이엉 잇기 (지붕 ${Math.round(roof)}${roof < (B_["thatch.leak"] ?? 40) ? " · 샌다!" : ""})`, () => send({ t: "thatch", id: st[0] }), roof < (B_["thatch.leak"] ?? 40) ? "E" : null, at, "fuel");
      else if (roof < (B_["thatch.leak"] ?? 40)) A(`지붕이 샌다 (${Math.round(roof)}) · 이엉(마른풀 6, 끈 1)을 엮자`, null, null, at, "none");
    }
    break;
  }
  // 이불: 집에 깃털 이불 펴기 (남의 집도)
  for (const st of S.structs) {
    if ((recipes[st[1]] || {}).place !== "shelter" || (st[5] || {})["이불"] || !inv["깃털 이불"] || dist(st[2], st[3], S.pos.x, S.pos.y) > ((S.balance || {})["ibul.reach"] ?? 4)) continue;
    A(`${st[1]}에 깃털 이불 펴기 (밤이 덜 춥고 푹 잔다)`, () => send({ t: "ibul_lay", id: st[0] }), GUIDE.cur === "ibullay" ? "E" : null, { x: st[2], y: st[3], kind: "struct" }, "build");
    break;
  }
  // 회벽: 집 벽에 회칠 (남의 집도 발라 줄 수 있다)
  for (const st of S.structs) {
    if ((recipes[st[1]] || {}).place !== "shelter" || (st[5] || {})["회벽"] || dist(st[2], st[3], S.pos.x, S.pos.y) > ((S.balance || {})["hoe.reach"] ?? 4)) continue;
    const need = (S.balance || {})["hoe.need"] ?? 3;
    if ((inv["회반죽"] || 0) >= need) A(`${st[1]} 벽에 회칠 (회반죽 ${need}, 덜 춥고 돌림병이 덜 든다)`, () => send({ t: "hoebyeok", id: st[0] }), GUIDE.cur === "hoebyeok" ? "E" : null, { x: st[2], y: st[3], kind: "struct" }, "build");
    break;
  }
  // 한지: 내 집에 창호 바르기
  for (const st of S.structs) {
    if (st[4] !== me.id || (recipes[st[1]] || {}).place !== "shelter" || (st[5] || {})["창호"] || dist(st[2], st[3], S.pos.x, S.pos.y) > ((S.balance || {})["hanji.reach"] ?? 4)) continue;
    const need = (S.balance || {})["hanji.need"] ?? 2;
    if ((inv["한지"] || 0) >= need) A(`${st[1]}에 창호지 바르기 (한지 ${need}, 집이 따뜻해진다)`, () => send({ t: "changho", id: st[0] }), GUIDE.cur === "changho" ? "E" : null, { x: st[2], y: st[3], kind: "struct" }, "build");
    break;
  }
  // 주막: 차림 올리기·돈 걷기
  for (const st of S.structs) {
    if (st[1] !== "주막" || st[4] !== me.id || dist(st[2], st[3], S.pos.x, S.pos.y) > ((S.balance || {})["jumak.reach"] ?? 4)) continue;
    const inv2 = st[5] || {}, at = { x: st[2], y: st[3], kind: "struct" }, MENU = ["막걸리", "고기 국", "구운 고기", "구운 물고기", "떡", "쌀밥", "된장국", "콩조밥", "조 죽", "도토리묵", "두부", "김치", "가재 구이"];
    const have = MENU.filter((m) => inv[m]).reduce((a, m) => a + inv[m], 0), stock = MENU.reduce((a, m) => a + (inv2[m] || 0), 0);
    if (inv2["조가비"]) A(`주막 돈궤에서 조가비 ${inv2["조가비"]}개 챙기기`, () => send({ t: "jumak_take", id: st[0] }), "E", at, "loot");
    if (have) A(`주막 상에 차림 올리기 (${have}그릇)`, () => send({ t: "jumak_stock", id: st[0] }), inv2["조가비"] ? null : "E", at, "village");
    else if (!inv2["조가비"]) A(`주막 · 차림 ${stock}그릇${stock ? " · 길손을 기다린다" : " · 익힌 음식이나 막걸리를 올리자"}`, null, null, at, "none");
    break;
  }
  // 고양이: 물고기·고기 건네기
  for (const ct of (S.ct || [])) {
    if (dist(ct[1], ct[2], S.pos.x, S.pos.y) > ((S.balance || {})["cat.reach"] ?? 3)) continue;
    if (ct[3] != null && ct[3] !== me.id) continue;
    const food = ["물고기", "구운 물고기", "생고기"].find((f) => inv[f]), mine = ct[3] === me.id;
    if (food) A(`${mine ? "우리 고양이" : "들고양이"}에게 ${food} 주기`, () => send({ t: "cat_feed", id: ct[0] }), mine ? null : "E", { x: ct[1], y: ct[2], kind: "spot" }, "join");
    else if (!mine) A("들고양이 · 물고기나 고기를 주면 마음을 연다", null, null, { x: ct[1], y: ct[2], kind: "spot" }, "none");
    break;
  }
  // 도깨비 자리: 돌괭이로 파기
  for (const sp of ((S.dk || [])[1] || [])) {
    if (dist(sp[1], sp[2], S.pos.x, S.pos.y) > ((S.balance || {})["dk.reach"] ?? 3)) continue;
    A(inv["돌괭이"] ? "도깨비 자리 파기" : "도깨비 자리 · 돌괭이가 있어야 판다", inv["돌괭이"] ? () => send({ t: "dk_dig", i: sp[0] }) : null, inv["돌괭이"] ? "E" : null, { x: sp[1], y: sp[2], kind: "spot" }, inv["돌괭이"] ? "story" : "none");
    break;
  }
  // 온천: 샘 곁에서 몸 담그기
  for (const os of (S.os || [])) {
    if (dist(os[0], os[1], S.pos.x, S.pos.y) > ((S.balance || {})["onsen.reach"] ?? 4)) continue;
    const sick = me.ill, cold = (me.warmth ?? 100) < 50;
    A(`온천에 몸 담그기${sick ? ` · ${me.ill}이(가) 낫는다` : cold ? " · 언 몸이 녹는다" : ""}`, () => send({ t: "onsen_bath" }), "E", { x: os[0], y: os[1], kind: "spot" }, sick || cold ? "revive" : "story");
    if (!me.hySulfurToday) A("바위에 핀 유황 긁기", () => send({ t: "hy_sulfur" }), GUIDE.cur === "hysulfur" ? "E" : null, { x: os[0], y: os[1], kind: "spot" }, "gather");   // 316장
    break;
  }
  { const jg = (S.balance || {})["jeolgu.grain"] ?? 2, g = ["쌀", "조"].find((k) => (me.inv[k] || 0) >= jg); if (me.inv["절구"] && g && !me.act) A(`절구에 ${g} 찧기 (${jg}되 → 가루)`, () => send({ t: "jeolgu" }), null, null, "gather"); }   // 310장
  if ((me.inv["돌"] || 0) >= 2 && (GUIDE.cur === "biplay" || (me.biBest || 0) > 0) && me.safe !== "shelter" && ((S.snaps[S.snaps.length - 1] || {}).dark || 0) < 0.6 && typeof cellAt === "function" && [TERRAIN.m, TERRAIN.g].includes(cellAt(S.pos.x, S.pos.y))) A(`비석치기 · ${typeof BI_STAGES !== "undefined" ? BI_STAGES[me.biStage || 0] : ""}`, () => send({ t: "biseok" }), null, null, "join");   // 298장
  if (me.inv["휴대폰"] && (me.phone || 0) >= ((S.balance || {})["photo.batt"] ?? 20)) A(`휴대폰으로 사진 찍기 (사진첩 ${(me.photos || []).length}장)`, () => send({ t: "photo_take" }), null, null, "join");   // 332장 사진첩
  if (me.dks) { const g = me.dks; A(`닭싸움: ${g[1]} (내 균형 ${g[2]} · 상대 ${g[3]}) ${g[1]}이(가) ${g[4]}`, null, null, null, "none"); ["내리찍기", "걷어올리기", "밀치기"].forEach((w, m) => A(w, () => send({ t: "dks_move", m }), null, null, "join")); }   // 509장
  else if (me.dksCan && S.pos) { const q = curPeople().find((q) => q[0] === me.dksCan && dist(q[1], q[2], S.pos.x, S.pos.y) <= ((S.balance || {})["dks.reach"] ?? 4)); if (q) A(`${q[5]}와(과) 닭싸움`, () => send({ t: "dks_open", id: q[0] }), null, { x: q[1], y: q[2], kind: "person" }, "greet"); }
  if (me.hic) { A(`딸꾹! (딸꾹질 ${me.hic}초)`, null, null, null, "none"); if (me.hicRest > 0) A(`숨 고르는 중 (${me.hicRest}초)`, null, null, null, "none"); else { A("숨 참기", () => send({ t: "hic_hold" }), null, null, "join"); if (me.hicWater) A("물 마시기 (딸꾹질)", () => send({ t: "hic_drink" }), null, null, "join"); } if (me.hicAsk && S.pos) { const q = curPeople().find((q) => q[0] === me.hicAsk); if (q && dist(q[1], q[2], S.pos.x, S.pos.y) <= ((S.balance || {})["hic.r"] ?? 3) + 0.5) A(`${q[5]}에게 놀래 달라기`, () => send({ t: "hic_ask", id: q[0] }), null, { x: q[1], y: q[2], kind: "person" }, "join"); } }   // 508장
  if (me.hicScare && S.pos) { const q = curPeople().find((q) => q[0] === me.hicScare); if (q && dist(q[1], q[2], S.pos.x, S.pos.y) <= ((S.balance || {})["hic.r"] ?? 3) + 0.5) A(`${q[5]} 놀래 주기 (딸꾹질)`, () => send({ t: "hic_scare", id: q[0] }), null, { x: q[1], y: q[2], kind: "person" }, "join"); }
  if (me.yksTo && S.pos) { const q = curPeople().find((q) => q[0] === me.yksTo); const yr = (S.balance || {})["yks.r"] ?? 3; if (q && dist(q[1], q[2], S.pos.x, S.pos.y) <= yr + 3) A(`${q[5]} 배 문질러 주기 (약손)`, () => { if (dist(q[1], q[2], S.pos.x, S.pos.y) > yr - 0.3) startAuto({ x: q[1], y: q[2], kind: "person", pid: q[0], want: "배 문질러" }); else send({ t: "yks_give", id: q[0] }); }, null, { x: q[1], y: q[2], kind: "person" }, "join"); }   // 507장
  if (me.yksAsk && S.pos) { const q = curPeople().find((q) => q[0] === me.yksAsk); if (q && dist(q[1], q[2], S.pos.x, S.pos.y) <= ((S.balance || {})["yks.r"] ?? 3) + 0.5) A(`${q[5]}에게 배 문질러 달라기`, () => send({ t: "yks_ask", id: q[0] }), null, { x: q[1], y: q[2], kind: "person" }, "greet"); }
  if (me.nytStump) A("나이테 세기", () => send({ t: "nyt_read" }), null, null, "join");   // 506장
  if (me.nytCan) A("나무 보고 방향 잡기", () => send({ t: "nyt_orient" }), null, null, "join");
  if (me.sokReady) A(`속담 한마디: "${me.sokReady[1]}"`, () => send({ t: "sok_say" }), null, null, "join");   // 505장
  if (me.mbl) { const g = me.mbl; A(`구슬 홀짝: ${g[1]} (${g[2]}/${g[3]}번, 주민 주머니 ${g[5]}알, ${g[8] >= 0 ? "+" : ""}${g[8]}알${g[7] ? `, 본 버릇 홀 ${g[6]}/${g[7]}` : ""})`, null, null, null, "none"); if (g[4] === 0) { A("홀이다!", () => send({ t: "mbl_guess", g: 1 }), null, null, "join"); A("짝이다!", () => send({ t: "mbl_guess", g: 0 }), null, null, "join"); } else { for (let n = 1; n <= Math.min((S.balance || {})["mbl.max"] ?? 3, me.inv["구슬"] || 0); n++) A(`구슬 ${n}알 쥐기`, () => send({ t: "mbl_hide", n }), null, null, "join"); } A("구슬 그만하기", () => send({ t: "mbl_stop" }), null, null, "none"); }   // 504장
  else if (me.mblBack && S.pos) { const q = curPeople().find((q) => q[0] === me.mblBack); if (q && dist(q[1], q[2], S.pos.x, S.pos.y) <= 8) A(`${q[5]}에게 딴 구슬 돌려주기`, () => send({ t: "mbl_back" }), null, { x: q[1], y: q[2], kind: "person" }, "greet"); }
  if (!me.mbl && me.mblCan && me.inv["구슬"] && S.pos) { const q = curPeople().find((q) => q[0] === me.mblCan && dist(q[1], q[2], S.pos.x, S.pos.y) <= ((S.balance || {})["mbl.reach"] ?? 4)); if (q) A(`${q[5]}와(과) 구슬치기`, () => send({ t: "mbl_open", id: q[0] }), null, { x: q[1], y: q[2], kind: "person" }, "greet"); }
  if (me.blisOn) { A(`손에 물집 (일이 굼뜨다${me.blisSore ? ", 덧나 욱신" : ""})`, null, null, null, "none"); if (inv["쑥"] && !me.blisWrap) A("쑥으로 물집 감싸기", () => send({ t: "blis_wrap" }), null, null, "join"); A("물집 터뜨리기 (씻지 않은 손이면 덧날 수도)", () => send({ t: "blis_pop" }), null, null, "join"); }   // 503장
  else if (me.blisSore) A("터뜨린 물집이 덧나 욱신거린다", null, null, null, "none");
  if (me.mgh) { const g = me.mgh, W_ = "무궁화꽃이피었습니다"; A(g[0] === "look" ? `${g[4]}이(가) 돌아본다! 꼼짝 마! (${g[5]}m)` : `${g[4]}: "${W_.slice(0, g[1])}…" (${g[5]}m)`, null, null, null, "none"); }   // 502장
  else if (me.mghCan) A(`무궁화 꽃이 피었습니다 하자 (이웃 ${me.mghCan}명)`, () => send({ t: "mgh_open" }), null, null, "join");
  if (me.sgd) { const g = me.sgd; A(`수건돌리기 ${g[0]}/${g[1]}바퀴 · 내 점수 ${g[2]} · 술래 ${g[4]}${g[5] ? " · 등 뒤에 발소리가…!" : ""}`, null, null, null, "none"); if (g[3] === "me_it") for (const d of g[6]) A(`수건 놓기: ${d[1]} 등 뒤`, () => send({ t: "sgd_drop", id: d[0] }), null, null, "join"); else A("뒤 돌아보기", () => send({ t: "sgd_look" }), null, null, "join"); }   // 501장
  else if (me.sgdCan) A(`수건돌리기 하자 (이웃 ${me.sgdCan}명)`, () => send({ t: "sgd_open" }), null, null, "join");
  if (me.chr) { A(`마을 연대기 (${me.chrN}줄)`, null, null, null, "none"); for (const e of me.chr) A(`${e[0]}일째 · ${e[1]}`, null, null, null, "none"); }   // 500장
  else if (me.chrHere && me.chrN > 0) A(`마을 연대기 읽기 (${me.chrN}줄)`, () => send({ t: "chr_read" }), null, null, "join");
  if (me.yetCan && S.pos) { const q = curPeople().find((q) => q[0] === me.yetCan[0] && dist(q[1], q[2], S.pos.x, S.pos.y) <= ((S.balance || {})["yet.reach"] ?? 3)); if (q) A(`${q[5]}에게 예전 이야기 듣기 (${me.yetCan[1]}/4${me.yetCan[2] ? "" : ", 아직 서먹"})`, () => send({ t: "yet_ask", id: q[0] }), null, { x: q[1], y: q[2], kind: "person" }, "greet"); }   // 499장
  if (me.swReady > 0) { ["토끼", "개", "새", "여우", "호랑이"].forEach((s, i) => A(`그림자: ${s} (${Math.round(((me.swOdds || [])[i] || 0) * 100)}%)`, () => send({ t: "sw_play", i }), null, null, "join")); }   // 498장
  if (me.wr) { const t = me.wr; A(`${t[1]}의 고민: "${t[2]}"`, null, null, null, "none"); ["위로하기", "조언하기", "웃겨 주기"].forEach((r, i) => A(`대답: ${r}${i === t[3] ? " ♥" : ""}`, () => send({ t: "wr_reply", r: i }), null, null, "join")); }   // 497장
  else if ((me.wrNear || []).length && S.pos) { for (const id of me.wrNear) { const q = curPeople().find((q) => q[0] === id && dist(q[1], q[2], S.pos.x, S.pos.y) <= ((S.balance || {})["wr.reach"] ?? 3)); if (q) { A(`${q[5]}의 고민 들어 주기 (한숨을 쉰다)`, () => send({ t: "wr_listen", id: q[0] }), null, { x: q[1], y: q[2], kind: "person" }, "greet"); break; } } }
  if (me.usWith && S.pos) { const q = curPeople().find((q) => q[0] === me.usWith && dist(q[1], q[2], S.pos.x, S.pos.y) <= 6); if (q) A(`${q[5]}와(과) 우산 같이 쓰기`, () => send({ t: "us_walk", id: q[0] }), null, { x: q[1], y: q[2], kind: "person" }, "join"); }   // 496장
  if (me.mnt && !me.mnt[5] && (me.mntGive || []).length && S.pos) { const q = curPeople().find((q) => q[0] === me.mnt[0] && dist(q[1], q[2], S.pos.x, S.pos.y) <= ((S.balance || {})["mnt.reach"] ?? 4)); if (q) for (const it of me.mntGive) A(`몰래 놓기: ${it}${it === me.mnt[2] ? " ♥" : ""} → ${q[5]}`, () => send({ t: "mnt_gift", item: it }), null, { x: q[1], y: q[2], kind: "person" }, "give"); }   // 495장
  if (me.sil) { const s = me.sil, MV = ["엄지로 걸어 뜨기", "새끼손가락으로 걸어 뜨기", "가위 손으로 집어 뒤집기"]; A(`실뜨기: ${s[1]}의 손에 '${s[2]}' (${s[3]}/${s[4]})`, null, null, null, "none"); MV.forEach((m, i) => A(`실 뜨기: ${m}${i === s[5] ? " ✓" : (s[6] || []).includes(i) ? " ✗" : ""}`, () => send({ t: "sil_take", m: i }), null, null, "join")); }   // 494장
  else if (me.silCan && S.pos) { const q = curPeople().find((q) => q[0] === me.silCan && dist(q[1], q[2], S.pos.x, S.pos.y) <= ((S.balance || {})["sil.reach"] ?? 3)); if (q) A(`${q[5]}와(과) 실뜨기`, () => send({ t: "sil_open", id: q[0] }), null, { x: q[1], y: q[2], kind: "person" }, "greet"); }
  if (me.ggm) { const g = me.ggm; A(`끝말잇기: ${g[1]} "${g[2]}" (${g[4]}개 이음)`, null, null, null, "none"); for (const w of g[3]) A(`말 잇기: ${w}`, () => send({ t: "ggm_say", w }), null, null, "join"); }   // 493장
  else if (me.ggmCan && S.pos) { const q = curPeople().find((q) => q[0] === me.ggmCan && dist(q[1], q[2], S.pos.x, S.pos.y) <= ((S.balance || {})["ggm.reach"] ?? 4)); if (q) A(`${q[5]}와(과) 끝말잇기`, () => send({ t: "ggm_open", id: q[0] }), null, { x: q[1], y: q[2], kind: "person" }, "greet"); }
  if (me.sgk) { const g = me.sgk; A(`승경도  나 ${g[1]} (${g[3]}/${g[5]}) · ${g[0]} ${g[2]} (${g[4]}/${g[5]})`, null, null, null, "none"); A("윤목 굴리기", () => send({ t: "sgk_roll" }), GUIDE.cur === "sgkplay" ? "E" : null, null, "join"); }   // 805장
  else if (me.sgkCan && S.pos) { const q = curPeople().find((q) => q[0] === me.sgkCan && dist(q[1], q[2], S.pos.x, S.pos.y) <= ((S.balance || {})["sgk.reach"] ?? 3)); if (q) A(`${q[5]}와(과) 승경도 놀이`, () => send({ t: "sgk_open", id: q[0] }), GUIDE.cur === "sgkplay" ? "E" : null, { x: q[1], y: q[2], kind: "person" }, "join"); }
  if (me.gonu) { const g = me.gonu, b = g[2], c = (i) => (b[i] === 1 ? "●" : b[i] === 2 ? "○" : "·"), NM = ["왼쪽 위", "오른쪽 위", "왼쪽 아래", "오른쪽 아래", "가운데"], e = b.indexOf(0); A(`고누판  ${c(0)}~우물~${c(1)} / ${c(4)} / ${c(2)}—${c(3)}  (나 ●, ${g[1]} ○)`, null, null, null, "none"); for (const f of g[3]) A(`말 옮기기: ${NM[f]} → ${NM[e]}`, () => send({ t: "gonu_move", f }), null, null, "join"); }   // 492장
  else if (me.gonuCan && S.pos) { const q = curPeople().find((q) => q[0] === me.gonuCan && dist(q[1], q[2], S.pos.x, S.pos.y) <= ((S.balance || {})["gonu.reach"] ?? 3)); if (q) A(`${q[5]}와(과) 고누 두기`, () => send({ t: "gonu_open", id: q[0] }), null, { x: q[1], y: q[2], kind: "person" }, "greet"); }
  if (me.arm) { const W_ = (S.balance || {})["arm.win"] ?? 10, k = Math.round((me.arm[2] + W_) / (2 * W_) * 10); A(`힘 주기! ${"■".repeat(Math.max(0, k))}${"□".repeat(Math.max(0, 10 - k))} (${me.arm[1]}, ${me.arm[3]}초)`, () => send({ t: "arm_push" }), null, null, "join"); }   // 491장
  else if (me.armCan && S.pos) { const q = curPeople().find((q) => q[0] === me.armCan), ar = (S.balance || {})["arm.reach"] ?? 2.5, qd = q ? dist(q[1], q[2], S.pos.x, S.pos.y) : 1e9;   // 재미 시험 89: 30m 밖 이웃에게도 단추가 떠 누르면 "팔씨름할 이웃이 곁에 없다"만 16번 → 곁(팔 닿는 데+3m)일 때만, 조금 멀면 다가가서
    if (q && qd <= ar + 3) A(`${q[5]}에게 팔씨름 청하기`, () => { if (dist(q[1], q[2], S.pos.x, S.pos.y) > ar - 0.3) startAuto({ x: q[1], y: q[2], kind: "person", pid: q[0], want: "팔씨름" }); else send({ t: "arm_open", id: q[0] }); }, null, { x: q[1], y: q[2], kind: "person" }, "greet"); }
  if (me.tagCan) A("술래잡기 하자 (곁의 이웃과)", () => send({ t: "tag_open" }), null, null, "none");
  if (me.kko && S.pos && !me.kko[2]) A(me.kko[1] >= 2 ? "꾀꼬리 찾기" : `꾀꼬리 소리 (${me.kko[0]}쪽 ${["멀리서", "가까이서"][me.kko[1]]})`, () => send({ t: "kko_find" }), null, null, "none");   // 606장
  if (me.syg && S.pos && me.syg[3] && me.syg[2] && !me.syg[4]) A("산양 지켜보기", () => send({ t: "syg_watch" }), null, null, "none");   // 605장
  if (me.syg && S.pos && me.syg[3] && me.syg[5]) A("산양 털 줍기", () => send({ t: "syg_fur" }), null, null, "none");
  if (me.her && S.pos && me.her[2] && me.her[4] && !me.her[5]) A("왜가리 구경", () => send({ t: "her_watch" }), null, null, "none");   // 604장
  if (me.bat && S.pos && me.bat[1] && !me.bat[2] && me.bat[0].some((c) => c[2] && c[3])) A("박쥐 구경", () => send({ t: "bat_watch" }), null, null, "none");   // 603장
  if (me.drn && S.pos && me.drn[4] && !me.drn[5]) A("웅덩이 들여다보기 (도롱뇽)", () => send({ t: "drn_look" }), null, null, "none");   // 602장
  if (me.drn && S.pos && me.drn[4] && me.drn[2] === 0 && me.drn[3] > 0 && !me.drn[6]) A(`도롱뇽 알 가져가기 (남은 ${me.drn[3]})`, () => send({ t: "drn_take" }), null, null, "none");
  if (S.pos && (me.inv || {})["쪽지"]) A(`쪽지 읽기 (${me.inv["쪽지"]})`, () => send({ t: "use", item: "쪽지" }), null, null, "none");   // 601장
  if (me.seo && S.pos) for (const c of me.seo.can) { const q = curPeople().find((qq) => qq[0] === c[0]); if (q && dist(q[1], q[2], S.pos.x, S.pos.y) <= ((S.balance || {})["seo.r"] ?? 3.5)) A(`글 가르치기: ${c[1]} (${c[4]}/${(S.balance || {})["seo.need"] ?? 5})`, () => send({ t: "seo_teach", id: c[0] }), null, { x: q[1], y: q[2], kind: "person" }, "greet"); }   // 600장
  if (me.rim && S.pos) { if (me.rim[1]) A("상고대 구경", () => send({ t: "rim_look" }), null, null, "none"); if (me.rim[2]) A("얼음꽃 가지 털기", () => send({ t: "rim_shake" }), null, null, "none"); }   // 598장
  if (me.gjj && S.pos && me.gjj[0] > 0) A(`돌 들추기 (가재) ${me.gjj[0]}`, () => send({ t: "gjj_lift" }), null, null, "none");   // 597장
  if (me.sch && S.pos && me.sch[4]) A(`석청 따기 (${me.sch[5]}%)`, () => send({ t: "sch_take" }), null, null, "none");   // 596장
  if (me.bch && S.pos && me.bch[4]) A("자작나무 껍질 벗기기", () => send({ t: "bch_peel" }), null, null, "none");   // 595장
  if (me.eok && S.pos) { if (me.eok[4]) A("억새밭 거닐기", () => send({ t: "eok_walk" }), null, null, "none"); if (me.eok[5]) A("억새 베기", () => send({ t: "eok_cut" }), null, null, "none"); }   // 593장
  if (me.ksf && S.pos && me.ksf[3]) A("물총새 지켜보기", () => send({ t: "ksf_watch" }), null, null, "none");   // 592장
  if (me.osr && S.pos) { const o = me.osr; if (o.out != null) A(`오소리 잡기 (${Math.ceil(o.out)}초)`, () => send({ t: "osr_catch" }), null, null, "none"); else if (o.can) A("굴에 연기 피우기", () => send({ t: "osr_smoke" }), null, null, "none"); }   // 591장
  if (me.brn && S.pos) { if (me.brn[1]) A("덴 데 찬물에 식히기", () => send({ t: "brn_cool" }), null, null, "none"); if (me.brn[2]) A("덴 데 꿀 바르기", () => send({ t: "brn_honey" }), null, null, "none"); if ((me.inv || {})["오소리 기름"]) A("덴 데 오소리 기름 바르기", () => send({ t: "use", item: "오소리 기름" }), null, null, "none"); }   // 590장
  if (me.hmn && S.pos) for (const h of me.hmn.who) A(`흉내 내기: ${h[1]} (닮음 ${h[2]}%${h[3] ? ", 곁에 있음" : ""})`, () => send({ t: "hmn_do", id: h[0] }), null, null, "none");   // 589장
  if (me.plm && S.pos) A(`손금 봐 주기 · ${me.plm[1]}`, () => send({ t: "plm_read", id: me.plm[0] }), null, { x: me.plm[2], y: me.plm[3], kind: "person" }, "none");   // 588장
  if (me.mch && S.pos) { if (me.mch[3]) A(`메추라기 둥지: 둘은 두고 줍기`, () => send({ t: "mch_take", leave: 1 }), null, null, "none"); A(`메추라기 둥지: 다 줍기 (${me.mch[2]}개)`, () => send({ t: "mch_take", leave: 0 }), null, null, "none"); }   // 587장
  if (me.dru && S.pos && me.dru[3]) A("엎드려 두루미 기다리기", () => send({ t: "dru_hide" }), null, null, "none");   // 586장
  if (me.druDance && S.pos) A("학춤 추기", () => send({ t: "dru_dance" }), null, null, "none");
  if (me.sdg && S.pos && me.sdg[4] && me.sdg[5]) A("쇠똥구리 굴 파 보기", () => send({ t: "sdg_dig" }), null, null, "none");   // 585장
  if (me.onb && S.pos && me.onb[3]) A(`외나무다리 건너기 (${me.onb[4]}%)`, () => send({ t: "onb_cross" }), null, null, "none");   // 584장
  if (me.bjr && S.pos) { if (me.bjr.look) A(`별자리 찾기 (${me.bjr.n}/${me.bjr.tot})`, () => send({ t: "bjr_look" }), null, null, "none"); if (me.bjr.name) A(`별에 이름 붙이기 · ${me.bjr.name[1]}자리`, () => send({ t: "bjr_name", id: me.bjr.name[0] }), null, null, "none"); }   // 583장
  if (me.yb && S.pos && me.yb[3]) A("여우 시집가는 것 구경하기", () => send({ t: "yb_watch" }), null, null, "none");   // 582장
  if (me.cld && S.pos) for (const i of me.cld[1]) A(`구름 구경: ${CLOUD_NAMES[i]}`, () => send({ t: "cld_look", shape: CLOUD_NAMES[i] }), null, null, "none");   // 581장
  if (me.hdb && S.pos && me.hdb[2]) A(`흔들바위 밀기 (${me.hdb[4] ? "소원 빎" : `${me.hdb[3]}/${me.hdb[5]}날`})`, () => send({ t: "hdb_push" }), null, null, "none");   // 580장
  if (me.mrs && S.pos && me.mrs[5]) A("모래섬 건너가기", () => send({ t: "mrs_cross" }), null, null, "none");   // 579장
  if (me.cmt && S.pos) { if (me.cmt.watch) A("살별 올려다보기", () => send({ t: "cmt_watch" }), null, null, "none"); const c = me.cmt.calm; if (c && c[4]) A(`살별 다독이기 · ${c[1]}`, () => send({ t: "cmt_calm", id: c[0] }), null, { x: c[2], y: c[3], kind: "person" }, "none"); }   // 578장
  if (me.hws && S.pos) { const h = me.hws; if (h.dig) A(`화석 캐기 (바위 쪼개기, 오늘 ${h.left}번)`, () => send({ t: "hws_dig" }), null, null, "none"); if (h.show && h.show[4]) A(`화석 보여 주기 · ${h.show[1]}`, () => send({ t: "hws_show", id: h.show[0] }), null, { x: h.show[2], y: h.show[3], kind: "person" }, "none"); }   // 577장
  if (me.smr && S.pos && me.smr[2]) A(me.smr[3] ? "산마루에 오르기 (해돋이)" : "산마루에 오르기", () => send({ t: "smr_climb" }), null, null, "none");   // 576장
  if (me.dsn && S.pos) { if (me.dsn[4]) A("당산나무 그늘에서 쉬기", () => send({ t: "dsn_rest" }), null, null, "none"); if (me.dsn[5] && me.dsn[6]) A("당산제 지내기 (제물 하나)", () => send({ t: "dsn_offer" }), null, null, "none"); }   // 575장
  if (me.pf && S.pos) { if (me.pf[3]) A("폭포 수련 (찬 물줄기 맞기)", () => send({ t: "pf_train" }), null, null, "none"); if (me.pf[4]) A("폭포 뒤 굴 뒤지기", () => send({ t: "pf_cave" }), null, null, "none"); }   // 574장
  if (me.jkd && S.pos) for (const t of me.jkd) if (t[4]) A(`잠꼬대 듣기 · ${t[1]}`, () => send({ t: "jkd_listen", id: t[0] }), null, { x: t[2], y: t[3], kind: "person" }, "none");   // 573장
  if (me.nbd && S.pos) { for (const t of me.nbd.today) if (t[4]) A(`생일 축하하기 · ${t[1]}`, () => send({ t: "nbd_wish", id: t[0] }), null, { x: t[2], y: t[3], kind: "person" }, "greet"); if (me.nbd.ask) { const a = me.nbd.ask; A(`생일 묻기 · ${a[1]}`, () => send({ t: "nbd_ask", id: a[0] }), null, { x: a[2], y: a[3], kind: "person" }, "none"); } }   // 572장
  if (me.kjg && me.kjg[3] && me.kjg[4] && S.pos) A(`키 재기 · ${me.kjg[7]} (집 기둥에 금 긋기)`, () => send({ t: "kjg_mark", id: me.kjg[0] }), null, null, "none");   // 571장
  if (me.cmw && me.cmw[1] && S.pos) for (const [w, n] of me.cmw[0]) A(`말 가르치기: "${w}"${n ? ` (${n}번)` : ""}`, () => send({ t: "cmw_teach", w }), null, null, "none");   // 570장
  if (me.fle && S.pos) { const f = me.fle; if (f[4]) A(`${f[1]} 씻기기 · 벼룩 털기`, () => send({ t: "fle_wash" }), null, null, "none"); if (f[5]) A(`쑥으로 ${f[1]} 문지르기`, () => send({ t: "fle_ssuk" }), null, null, "none"); }   // 569장
  if (me.bng && S.pos) { const b = me.bng; if (b[0] && !bagFull(me)) A("방아깨비 잡기 (풀숲)", () => send({ t: "bng_catch" }), null, null, "gather"); if (b[1]) { const m = b[2][0]; A(`방아깨비 놀이${m ? " · " + m[1] + " 곁" : ""}`, () => send({ t: "bng_play" }), null, m ? { x: m[2], y: m[3], kind: "person" } : null, "none"); } }   // 568장
  if (me.buc && S.pos) for (const b of me.buc) { const at = { x: b[1], y: b[2], kind: "field" }; if (b[5]) A(`부추 뿌리 심기 → 밭가 (${b[3]}포기)`, () => send({ t: "buc_plant", id: b[0] }), null, at, "none"); if (b[4]) A(`부추 베기 (${b[3]}포기)`, () => send({ t: "buc_cut", id: b[0] }), null, at, "gather"); }   // 567장
  if (me.jtu && me.jtu[2] && me.jtu[3] && S.pos) { const j = me.jtu, o = curPeople().find((q) => q[0] === j[0]), at = o ? { x: o[1], y: o[2], kind: "person" } : null; if (j[4]) A(`달래기: ${j[4]} 건네기 → ${j[1]}`, () => send({ t: "jtu_soothe", id: j[0], how: 0 }), null, at, "give"); A(`달래기: "너밖에 없어" → ${j[1]}`, () => send({ t: "jtu_soothe", id: j[0], how: 1 }), null, at, "none"); }   // 566장
  if (me.gsd && S.pos) { const g = me.gsd, R = (S.balance || {})["gsd.reach"] ?? 4; if (g.find) A("고슴도치 찾기 (덤불 밑)", () => send({ t: "gsd_find" }), null, null, "gather"); if (g.free && dist(g.free[1], g.free[2], S.pos.x, S.pos.y) <= R) A("고슴도치 놓아주기 → 내 밭", () => send({ t: "gsd_free", id: g.free[0] }), null, { x: g.free[1], y: g.free[2], kind: "field" }, "none"); if (g.bed && dist(g.bed[1], g.bed[2], S.pos.x, S.pos.y) <= R) A(`고슴도치 잠자리 깔기 (마른풀 ${g.hay})`, () => send({ t: "gsd_bed", id: g.bed[0] }), null, { x: g.bed[1], y: g.bed[2], kind: "field" }, "none"); }   // 565장
  if (me.pul && me.pul[0] && S.pos) A(`풀피리 불기 (소리 날 확률 ${me.pul[1]}%)`, () => send({ t: "pul_blow" }), null, null, "none");   // 564장
  if (me.gwd && S.pos) { const face = ["겁 많아 보임", "무덤덤", "담이 셈"], who = me.gwd.who.map((w) => `${w[1]}(${face[w[2]]})`).join(" "); ["오싹하게", "무섭게", "아주 무섭게"].forEach((t, lvl) => A(`무서운 이야기: ${t} — ${who}`, () => send({ t: "gwd_tell", lvl }), null, null, "none")); }   // 563장
  if (me.inv && me.inv["머위"] && (!(me.mwiAte > 0) || (me.che && me.che[0] > 0))) A(`머위 먹기 (${me.inv["머위"]})${me.che && me.che[0] > 0 ? " — 체한 속을 뚫자" : ""}`, () => send({ t: "use", item: "머위" }), null, null, "none");   // 562장
  if (me.anm && S.pos) { const a = me.anm.ask, g = me.anm.give; if (a && a[2]) { const q = curPeople().find((q) => q[0] === a[0]); if (q) A(`어깨 맡기: ${a[1]} (고단함 ${Math.round(me.fatigue || 0)})`, () => send({ t: "anm_ask", id: a[0] }), null, { x: q[1], y: q[2], kind: "person" }, "greet"); } if (g && g[2]) { const q = curPeople().find((q) => q[0] === g[0]); if (q) A(g[3] ? `어깨 빚 갚기: ${g[1]} 주물러 주기` : `어깨 주물러 주기: ${g[1]}`, () => send({ t: "anm_give", id: g[0] }), null, { x: q[1], y: q[2], kind: "person" }, "greet"); } }   // 561장
  if (me.isk && S.pos) { const f = me.isk.find((f) => dist(f[1], f[2], S.pos.x, S.pos.y) <= 3.4); if (f) A(`이삭 줍기: ${f[5]}네 밭 (${f[4]} ${f[3]}줌)`, () => send({ t: "isk_glean", id: f[0] }), null, null, "none"); }   // 560장
  if (me.hcut && S.pos) { const h = me.hcut; if (h[1] && h[3] && h[3][2]) { const q = curPeople().find((q) => q[0] === h[3][0]); if (q) A(`머리 맡기: ${h[3][1]} (${h[0]}일 자란 머리)`, () => send({ t: "hcut_ask", id: h[3][0] }), null, { x: q[1], y: q[2], kind: "person" }, "greet"); } if (h[1] && h[2]) A(`머리 깎기 (혼자, 돌날 · ${h[0]}일 자란 머리)`, () => send({ t: "hcut_self" }), null, null, "none"); if (h[4] && h[4][2]) { const q = curPeople().find((q) => q[0] === h[4][0]); if (q) A(`머리 깎아 주기: ${h[4][1]} (돌날)`, () => send({ t: "hcut_give", id: h[4][0] }), null, { x: q[1], y: q[2], kind: "person" }, "greet"); } }   // 559장
  if (me.nms && me.nms.mate && S.pos && me.nms.mate[2] && me.nms.mate[3]) { const v = me.nms.mate, q = curPeople().find((q) => q[0] === v[0]); if (q) A(`이름 새기기: ${v[1]}와(과) 나무에 (돌날)`, () => send({ t: "nms_carve", id: v[0] }), null, { x: q[1], y: q[2], kind: "person" }, "greet"); }   // 558장
  if (me.msl && S.pos && me.msl[2]) { const q = curPeople().find((q) => q[0] === me.msl[0]); if (q) A(`밤마실: ${me.msl[1]}와(과) 이야기`, () => send({ t: "msl_visit", id: me.msl[0] }), null, { x: q[1], y: q[2], kind: "person" }, "greet"); }   // 557장
  if (me.snl && S.pos) { const s = me.snl; if (s.race) { const bar = (v) => { const n = Math.min(20, Math.round(v / s.race[2] * 20)); return "·".repeat(n) + "🐌" + "·".repeat(20 - n) + "|"; }; A(`나 ${bar(s.race[0])}  ${s.race[4]} ${bar(s.race[1])}`, () => {}, null, null, "none"); if (s.race[3] > 0) A(`이슬 털기 (${s.race[3]}번 남음)${s.race[5] ? " — 멈췄다!" : ""}`, () => send({ t: "snl_dew" }), null, null, "none"); } else { if (s.find) A("달팽이 찾기 (젖은 잎 뒤)", () => send({ t: "snl_find" }), null, null, "none"); const q = s.have && s.rival && curPeople().find((q) => q[0] === s.rival[0] && dist(q[1], q[2], S.pos.x, S.pos.y) <= ((S.balance || {})["snl.r"] ?? 4) + 0.5); if (q) A(`달팽이 경주: 내 달팽이 (빠르기 ${s.have}) vs ${q[5]} (빠르기 ${s.rival[2]})`, () => send({ t: "snl_race", id: q[0] }), null, { x: q[1], y: q[2], kind: "person" }, "greet"); } }   // 556장
  if (me.eav && S.pos && me.eav[6]) A(`엿듣기: ${me.eav[1]}와(과) ${me.eav[3]}의 수다${me.eav[7] ? " (숨어서)" : " (들킬라)"}`, () => send({ t: "eav_listen", a: me.eav[0], b: me.eav[2] }), null, null, "none");   // 555장
  if (me.gtr && S.pos) { if (me.gtr[0]) A("귀뚜라미 잡기 (풀숲 덮치기)", () => send({ t: "gtr_catch" }), null, null, "none"); if (me.gtr[2]) A("귀뚜라미 울음 세기 (15초)", () => send({ t: "gtr_count" }), null, null, "none"); }   // 554장
  if (me.btl && S.pos) { const b = me.btl; if (b.search) A("벌레 찾기 (나무 틈 뒤지기)", () => send({ t: "btl_search" }), null, null, "none"); const q = b.rival && curPeople().find((q) => q[0] === b.rival[0] && dist(q[1], q[2], S.pos.x, S.pos.y) <= ((S.balance || {})["btl.r"] ?? 4) + 0.5); b.bugs.forEach((g, i) => { if (g[2] && me.inv && me.inv["열매"]) A(`먹이 주기: ${g[0]} (힘 ${g[1]})`, () => send({ t: "btl_feed", i }), null, null, "none"); if (q && g[3]) A(`벌레 씨름: ${g[0]} (힘 ${g[1]}) vs ${q[5]} (힘 ${b.rival[2]})`, () => send({ t: "btl_fight", i, id: q[0] }), null, { x: q[1], y: q[2], kind: "person" }, "greet"); }); }   // 553장
  if (me.lst && S.pos) { const l = me.lst; if (l.at && dist(l.at[0], l.at[1], S.pos.x, S.pos.y) <= 2.5 && !l.has) A("반짝이는 것 줍기", () => send({ t: "lst_take" }), null, { x: l.at[0], y: l.at[1], kind: "spot" }, "none"); if (l.has) { const q = curPeople().find((q) => q[0] === l.has[0] && dist(q[1], q[2], S.pos.x, S.pos.y) <= ((S.balance || {})["lst.r"] ?? 4) + 0.5); if (q) A(`${q[5]}에게 주머니 돌려주기`, () => send({ t: "lst_return", id: q[0] }), null, { x: q[1], y: q[2], kind: "person" }, "greet"); else A(`주운 주머니: ${l.has[1]} 것 (조가비 ${l.has[2]})`, null, null, null, "none"); A("주머니 슬쩍하기", () => send({ t: "lst_keep" }), null, null, "none"); } }   // 552장
  if (me.dgk && S.pos) { const d = me.dgk; A("등이 근질근질 (일이 굼뜨다)", null, null, null, "none"); if (d[0]) A("효자손으로 긁기", () => send({ t: "use", item: "효자손" }), null, null, "none"); if (d[1]) A("나무에 등 비비기", () => send({ t: "dgk_tree" }), null, null, "none"); if (d[2]) { const q = curPeople().find((q) => q[0] === d[2] && dist(q[1], q[2], S.pos.x, S.pos.y) <= ((S.balance || {})["dgk.r"] ?? 4) + 0.5); if (q) A(`${q[5]}에게 "등 좀 긁어 줘"`, () => send({ t: "dgk_ask", id: q[0] }), null, { x: q[1], y: q[2], kind: "person" }, "greet"); } A("혼자 등 긁기", () => send({ t: "dgk_self" }), null, null, "none"); }   // 551장
  if (me.lif && me.lif[0]) A(`지난날 돌아보기 (${me.lif[1]}일째)`, () => send({ t: "lif_tell" }), null, null, "none");   // 550장
  if (me.srg && me.srg.d > 0) { A(`수렁에 빠졌다 · 깊이 ${me.srg.d}${me.srg.d >= 100 ? " (꼼짝 못 함)" : ""}`, null, null, null, "none"); A(me.srg.lie ? "일어서기" : "몸 눕혀 기어 나가기", () => send({ t: "srg_lie" }), null, null, "none"); }   // 549장
  if (me.bgw) { const b = me.bgw; if (b[0] >= ((S.balance || {})["bgw.hold"] ?? 60)) { A(`뱃속이 부글부글 (${b[0]})${b[1] ? ` · 곁에 ${b[1]}명` : ""}`, null, null, null, "none"); A("몰래 뀌기", () => send({ t: "bgw_let" }), null, null, "none"); } for (const [id, nm] of b[2]) A(`남 탓하기: ${nm}`, () => send({ t: "bgw_blame", id }), null, null, "none"); }   // 548장
  if (me.igw && !me.igw[0] && S.pos) { const b = igwBamboo(((S.balance || {})["igw.reach"] ?? 3.5) - 0.3); if (b) { const L = ["부장님 잔소리 이제 안 들어도 된다!", "월요일 아침 지하철, 다시는 안 탄다!", "보고서… 사실 아직 안 썼어요!", "나 사실 여기가 더 좋아!", "엄마, 나 잘 지내고 있어!", "호랑이 무서워 죽겠다!"], i = me.igw[1] % L.length; A(`대숲에 외치기: "${L[i]}"`, () => send({ t: "igw_shout", id: b.id, i }), GUIDE.cur === "igwshout" ? "E" : null, { x: b.x, y: b.y, kind: "tree" }, "use"); } }   // 804장
  if (me.mmk) A(me.mmk[1] ? `메밀묵 사려~ (${me.mmk[1]}초 뒤)` : `"메밀묵 사려~" 외치기 (${me.mmk[0]}모)`, me.mmk[1] ? null : () => send({ t: "mmk_call" }), GUIDE.cur === "mmksell" && !me.mmk[1] ? "E" : null, null, "use");   // 803장
  if (me.nsd && S.pos) { const n = me.nsd, st = S.structs.find((s) => s[0] === n.id); if (st && dist(st[2], st[3], S.pos.x, S.pos.y) <= ((S.balance || {})["nsd.crowd"] ?? 10) - 0.5) { const at = { x: st[2], y: st[3], kind: "struct" };   // 802장 남사당패
    if (!n.tipped) A(`남사당 판에 행하 던지기 · 조가비 ${n.tip}`, (inv["조가비"] || 0) >= n.tip ? () => send({ t: "nsd_tip" }) : null, GUIDE.cur === "nsdtip" ? "E" : null, at, "join");
    else A("버나 돌려 보기", () => send({ t: "nsd_spin" }), GUIDE.cur === "nsdspin" ? "E" : null, at, "join"); } }
  if (me.ykj && S.pos) { const y = me.ykj, st = S.structs.find((s) => s[0] === y.id); if (st && dist(st[2], st[3], S.pos.x, S.pos.y) <= ((S.balance || {})["ykj.reach"] ?? 3.5) - 0.3) { const at = { x: st[2], y: st[3], kind: "struct" }; if (!y.knows) A("약 냄새 맡아 보기", () => send({ t: "ykj_sniff" }), null, at, "join"); A(`만병통치약 사기 · 조가비 ${y.price}`, () => send({ t: "ykj_buy" }), null, at, "join"); if (y.knows) A(`약장수 정체 밝히기${y.fooled ? ` (속아 산 이웃 ${y.fooled})` : ""}`, () => send({ t: "ykj_expose" }), null, at, "join"); } }   // 547장
  if (me.drl) { const d = me.drl; A(`눈에 다래끼 (${d[0]}일, 일이 굼뜨다)${d[3] ? " · 길가에 돌을 놓아 두었다" : ""}`, null, null, null, "none"); if (d[1]) A("따뜻한 찜질", () => send({ t: "drl_warm" }), null, null, "none"); if (d[2]) A("속눈썹 돌 놓기", () => send({ t: "drl_stone" }), null, null, "none"); }   // 546장
  if (me.gil) { const g = me.gil; A(`${g[1]}: "${g[2]} 가려면 어느 쪽이야?" (${g[5]}초)`, null, null, null, "none"); ["동쪽", "남동쪽", "남쪽", "남서쪽", "서쪽", "북서쪽", "북쪽", "북동쪽"].forEach((w, d) => A(`길 일러 주기: ${w}`, () => send({ t: "gil_tell", d }), null, null, "none")); A("잘 몰라", () => send({ t: "gil_tell", d: -1 }), null, null, "none"); }   // 545장
  if (me.sgg) { const g = me.sgg; A(`스무고개: ${g[1]} · ${g[2]}/${g[3]}고개 · 남은 것 ${g[5].length}개${g[4].length ? ` (${g[4].map((a) => a[0].replace(/\?$/, "") + (a[1] ? " 응" : " 아니")).slice(-3).join(", ")})` : ""}`, null, null, null, "none"); for (const q of g[6]) A(`묻기: ${q[1]}`, () => send({ t: "sgg_ask", q: q[0] }), null, null, "none"); if (g[5].length <= 4) for (const n of g[5]) A(`맞히기: ${n}`, () => send({ t: "sgg_guess", name: n }), null, null, "none"); }   // 544장
  else if (me.sggCan && S.pos) { const q = curPeople().find((q) => q[0] === me.sggCan && dist(q[1], q[2], S.pos.x, S.pos.y) <= ((S.balance || {})["sgg.reach"] ?? 4) + 0.5); if (q) A(`${q[5]}와(과) 스무고개`, () => send({ t: "sgg_open", id: q[0] }), null, { x: q[1], y: q[2], kind: "person" }, "greet"); }
  if (me.hpg && S.pos) { const h = me.hpg; const q = curPeople().find((q) => q[0] === h[0] && dist(q[1], q[2], S.pos.x, S.pos.y) <= ((S.balance || {})["hpg.r"] ?? 4) + 0.5); if (q) { const k = h[2][0][0]; const at = { x: q[1], y: q[2], kind: "person" }; A(`자랑하기 · 있는 그대로`, () => send({ t: "hpg_brag", id: h[0], k, size: 0 }), null, at, "greet"); A(`자랑하기 · 조금 부풀려 (${h[3][1]}%)`, () => send({ t: "hpg_brag", id: h[0], k, size: 1 }), null, at, "greet"); A(`자랑하기 · 허풍 (${h[3][2]}%)`, () => send({ t: "hpg_brag", id: h[0], k, size: 2 }), null, at, "greet"); } }   // 543장
  if (me.kgl && me.kgl[0] > 0) A(me.kgl[1] ? "바로 누워 자기" : "옆으로 누워 자기", () => send({ t: "kgl_side" }), null, null, "setting");   // 542장
  if (me.chj && me.chj[0]) A(`아침 체조${me.chj[1] ? ` (연속 ${me.chj[1]}일째 잇기)` : ""}`, () => send({ t: "chj_do" }), null, null, "none");   // 541장
  if (me.jwr) { if (me.jwr[0]) A("엄지발가락 당기기 (다리에 쥐!)", () => send({ t: "jwr_stretch" }), "E", null, "none"); for (const id of me.jwr[2]) { const q = curPeople().find((q) => q[0] === id); if (q) A(`${q[5]} 물에서 끌어내기 (다리에 쥐)`, () => send({ t: "jwr_help", id }), null, { x: q[1], y: q[2], kind: "person" }, "greet"); } if (!me.jwr[0] && !me.jwr[1] && S.wx && S.wx.season !== "겨울" && me.safe !== "shelter" && S.pos && Math.abs(S.pos.x - riverX(S.pos.y)) < riverW(S.pos.y) / 2 + 6 && Math.abs(S.pos.x - riverX(S.pos.y)) > riverW(S.pos.y) / 2) A("물에 들기 전 준비 운동", () => send({ t: "jwr_warm" }), null, null, "none"); }   // 540장
  if (me.cns && me.cns[0] === 0 && S.pos) { const q = curPeople().find((q) => q[0] === me.cns[1] && dist(q[1], q[2], S.pos.x, S.pos.y) <= ((S.balance || {})["cns.r"] ?? 4) + 0.5); if (q) A(`${q[5]}에게 첫눈 약속하기`, () => send({ t: "cns_promise", id: q[0] }), null, { x: q[1], y: q[2], kind: "person" }, "greet"); }   // 539장
  if (me.hjn && me.hjn[0] >= 1 && me.hjn[1]) A(`가죽옷 기우기 (닳음 ${me.hjn[0]})`, () => send({ t: "hjn_mend" }), null, null, "none");   // 538장
  if (me.prt && S.pos) { const q = curPeople().find((q) => q[0] === me.prt[0] && dist(q[1], q[2], S.pos.x, S.pos.y) <= ((S.balance || {})["prt.r"] ?? 4) + 0.5); if (q) A(`${q[5]} 얼굴 그려 주기 (솜씨 ${me.prt[2]})`, () => send({ t: "prt_draw", id: q[0] }), null, { x: q[1], y: q[2], kind: "person" }, "greet"); }   // 537장
  if (me.snm && S.pos) { const s = me.snm, q = curPeople().find((q) => q[0] === s[1] && dist(q[1], q[2], S.pos.x, S.pos.y) <= ((S.balance || {})["snm.r"] ?? 4) + 0.5); if (q) A(s[0] ? `${q[5]}에게 나눔 거두기 (${s[3]})` : `${q[5]}에게 ${s[3]} 나눠 주기`, () => send(s[0] ? { t: "snm_take", id: q[0] } : { t: "snm_give", id: q[0], item: s[3] }), null, { x: q[1], y: q[2], kind: "person" }, "greet"); }   // 536장
  if (me.sbr && S.pos) { const s = me.sbr, q = curPeople().find((q) => q[0] === s[1] && dist(q[1], q[2], S.pos.x, S.pos.y) <= ((S.balance || {})["sbr.r"] ?? 4) + 0.5); if (q) A(s[0] ? `${q[5]}에게 보따리 건네기` : `${q[5]}에게 심부름 거리 묻기`, () => send({ t: s[0] ? "sbr_give" : "sbr_ask", id: q[0] }), null, { x: q[1], y: q[2], kind: "person" }, "greet"); if (s[0] && !s[5]) A(`${s[3]}의 보따리 몰래 풀어 보기`, () => send({ t: "sbr_peek" }), null, null, "none"); }   // 535장
  if (me.sgw && S.pos) { const g = me.sgw, q = curPeople().find((q) => q[0] === g[0] && dist(q[1], q[2], S.pos.x, S.pos.y) <= ((S.balance || {})["sgw.r"] ?? 4) + 0.5); if (q) { const at = { x: q[1], y: q[2], kind: "person" }; if (g[4]) A(`${q[5]}에게 ${g[4]} 건네며 사과하기`, () => send({ t: "sgw_say", id: q[0], item: g[4] }), null, at, "greet"); A(`${q[5]}에게 사과하기`, () => send({ t: "sgw_say", id: q[0] }), null, at, "greet"); } }   // 532장
  if (S.pos && me.olBank && me.olBank[2] <= ((S.balance || {})["ol.bank"] ?? 3)) A("올챙이 뜨기", () => send({ t: "ol_scoop" }), null, null, "gather");   // 530장
  if (me.ol) { if (me.ol[2]) A("올챙이 들여다보기", () => send({ t: "ol_look" }), null, null, "look"); if (me.ol[3]) A(me.ol[3] === 2 ? "개구리 논에 놓아주기" : "개구리 놓아주기", () => send({ t: "ol_free" }), null, null, "gather"); }
  if (me.jeon && S.pos) { if (me.jeon[0] === 2) A("부침개 부치기", () => send({ t: "jeon_fry" }), null, null, "craft"); const js = me.jeon[1], q = js ? curPeople().find((q) => q[0] === js[0] && dist(q[1], q[2], S.pos.x, S.pos.y) <= ((S.balance || {})["jeon.r"] ?? 4) + 0.5) : null; if (q) A(`${q[5]}에게 부침개 나눠 주기`, () => send({ t: "jeon_share", id: q[0] }), null, { x: q[1], y: q[2], kind: "person" }, "greet"); }   // 529장
  if (me.dtm && me.dtm[4] && S.pos) { const nx = me.dtm[4], q = curPeople().find((q) => q[0] === nx[0] && dist(q[1], q[2], S.pos.x, S.pos.y) <= ((S.balance || {})["dtm.r"] ?? 4) + 0.5); if (q) A(nx[1] ? `${q[5]}에게 속마음 전하기` : `${q[5]}의 하소연 듣기`, () => send({ t: nx[1] ? "dtm_tell" : "dtm_listen", id: q[0] }), null, { x: q[1], y: q[2], kind: "person" }, "greet"); }   // 528장
  if (me.che) { A(`체했다! (걸어서 ${me.che[1]}/${me.che[2]}m · ${me.che[0]}초)`, null, null, null, "none"); if (me.che[3]) A("바늘로 손 따기", () => send({ t: "che_prick" }), null, null, "none"); if (me.chePat && S.pos) { const q = curPeople().find((q) => q[0] === me.chePat && dist(q[1], q[2], S.pos.x, S.pos.y) <= ((S.balance || {})["che.r"] ?? 3) + 0.5); if (q) A(`${q[5]}에게 등 두드려 달라기`, () => send({ t: "che_pat", id: q[0] }), null, { x: q[1], y: q[2], kind: "person" }, "greet"); } }   // 527장
  if (me.stlCan && S.pos) { const q = curPeople().find((q) => q[0] === me.stlCan && dist(q[1], q[2], S.pos.x, S.pos.y) <= ((S.balance || {})["stl.r"] ?? 4) + 0.5); if (q) A(`${q[5]}와(과) 고향 이야기 나누기`, () => send({ t: "stl_talk", id: q[0] }), null, { x: q[1], y: q[2], kind: "person" }, "greet"); }   // 526장
  if (me.stlGreet && S.pos) { const q = curPeople().find((q) => q[0] === me.stlGreet); if (q) A(`${q[5]}에게 고향 말로 인사하기`, () => send({ t: "stl_greet", id: q[0] }), null, { x: q[1], y: q[2], kind: "person" }, "greet"); }
  if (me.nolReady === 1) A("노을 보기", () => send({ t: "nol_watch" }), null, null, "none");   // 525장
  if (me.agj && S.pos) { if (me.agj[2] <= ((S.balance || {})["agj.r"] ?? 3)) A("반짝이던 자리 뒤지기", () => send({ t: "agj_dig" }), null, null, "none"); else A(`아지랑이 자리: ${me.agj[2]}m`, null, null, null, "none"); }   // 524장
  if (me.hyangBlue) { A(`고향 생각 ${me.hyang}`, null, null, null, "none"); for (const k of (me.hyangKeeps || []).slice(0, 2)) A(`옛 물건 보기: ${k}`, () => send({ t: "hyang_keep", item: k }), null, null, "none"); if (me.hyangTalk && S.pos) { const q = curPeople().find((q) => q[0] === me.hyangTalk && dist(q[1], q[2], S.pos.x, S.pos.y) <= ((S.balance || {})["hyang.r"] ?? 4) + 0.5); if (q) A(`${q[5]}와(과) 옛날 이야기 나누기`, () => send({ t: "hyang_talk", id: q[0] }), null, { x: q[1], y: q[2], kind: "person" }, "greet"); } }   // 523장
  if (me.cwiCan && S.pos) { const q = curPeople().find((q) => q[0] === me.cwiCan && dist(q[1], q[2], S.pos.x, S.pos.y) <= ((S.balance || {})["cwi.r"] ?? 4) + 0.5); if (q) A(`${q[5]}에게 뭘 좋아하는지 묻기`, () => send({ t: "cwi_ask", id: q[0] }), null, { x: q[1], y: q[2], kind: "person" }, "greet"); }   // 522장
  for (const c of (me.cwi || []).slice(0, 2)) { const q = curPeople().find((q) => q[0] === c[0]); if (q && (c[1] || c[2] || c[3])) A(`${q[5]}의 취향: ${c[1] ? "♥" + c[1] : ""}${c[3] ? " ★" + c[3] : ""}${c[2] ? " ✗" + c[2] : ""}`, null, null, null, "none"); }
  if (me.brwNear && S.pos) { const q = curPeople().find((q) => q[0] === me.brwNear && dist(q[1], q[2], S.pos.x, S.pos.y) <= ((S.balance || {})["brw.r"] ?? 4) - 0.3), b = me.brw || {}; if (q) { const at = { x: q[1], y: q[2], kind: "person" }; if (!(b.out || []).some((x) => x[0] === q[0])) for (const it of (me.brwLend || []).slice(0, 3)) A(`${it} 빌려주기 → ${q[5]}${inv["도장"] && (inv["한지"] || 0) >= ((S.balance || {})["djn.paper"] ?? 1) ? " (차용증에 도장)" : ""}`, () => send({ t: "brw_lend", id: q[0], item: it }), null, at, "give"); if ((b.out || []).some((x) => x[0] === q[0] && x[2] === 1)) A(`${q[5]}에게 빌려준 것 따지기${(me.djnOwe || []).includes(q[0]) ? " (차용증을 내밀며)" : ""}`, () => send({ t: "brw_back", id: q[0] }), null, at, "greet"); if (b.owe && b.owe[0] === q[0]) A(`${b.owe[1]} 돌려주기 → ${q[5]}${b.owe[3] ? " (늦음)" : ""}`, () => send({ t: "brw_return" }), null, at, "give"); else if (!b.owe) for (const it of (me.brwAsk || []).slice(0, 2)) A(`${it} 빌리기 ← ${q[5]}`, () => send({ t: "brw_ask", id: q[0], item: it }), null, at, "greet"); } }   // 521장
  if (me.brw && me.brw.owe) A(`빌린 ${me.brw.owe[1]}: 내일 해 지기 전 ${me.brw.owe[4]}에게 돌려주기${me.brw.owe[3] ? " (늦었다!)" : ""}`, null, null, null, "none");
  if (me.smnCan && S.pos) { const q = curPeople().find((q) => q[0] === me.smnCan && dist(q[1], q[2], S.pos.x, S.pos.y) <= ((S.balance || {})["somun.ask_r"] ?? 4) + 0.5); if (q) A(`${q[5]}에게 요즘 소문 묻기`, () => send({ t: "somun_ask", id: q[0] }), null, { x: q[1], y: q[2], kind: "person" }, "greet"); }   // 520장
  if (me.hdiReady === 1) A("해돋이 보기", () => send({ t: "hdi_watch" }), null, null, "none");   // 519장
  if (me.angPit) ["살살", "보통", "힘껏"].forEach((w, m) => A(`앵두씨 뱉기: ${w}`, () => send({ t: "ang_spit", m }), null, null, "join"));   // 518장
  else if (me.inv && me.inv["앵두"]) A(`앵두 먹기 (${me.inv["앵두"]})`, () => send({ t: "use", item: "앵두" }), null, null, "none");
  if (me.akc) { const g = me.akc, h = ["가위", "바위", "보"]; A(`잎 떼기: 내 잎 ${"🌿".repeat(Math.max(0, g[2]))} · ${g[1]} ${"🌿".repeat(Math.max(0, g[3]))}${g[4] >= 0 ? ` (지난번 ${g[1]}: ${h[g[4]]})` : ""}`, null, null, null, "none"); h.forEach((w, m) => A(`가위바위보: ${w}`, () => send({ t: "akc_rps", m }), null, null, "join")); }   // 517장
  else if (me.akcCan && S.pos) { const q = curPeople().find((q) => q[0] === me.akcCan && dist(q[1], q[2], S.pos.x, S.pos.y) <= ((S.balance || {})["akc.reach"] ?? 4)); if (q) A(`${q[5]}와(과) 아카시아 잎 떼기`, () => send({ t: "akc_open", id: q[0] }), null, { x: q[1], y: q[2], kind: "person" }, "greet"); }
  if (me.akcLuv && !me.akc) A("아카시아 잎 점치기 (좋아한다, 안 좋아한다…)", () => send({ t: "akc_luv" }), null, null, "none");
  if (me.inv && !me.jjrAte) for (const it of ["찔레순", "찔레 열매"]) if (me.inv[it]) A(`${it} 먹기 (${me.inv[it]})`, () => send({ t: "use", item: it }), null, null, "none");   // 531장
  if (me.inv && me.inv["민들레 홀씨"]) A(`민들레 홀씨 불기 (${me.inv["민들레 홀씨"]})`, () => send({ t: "use", item: "민들레 홀씨" }), null, null, "none");   // 516장
  if (me.tkpGive && S.pos) { const q = curPeople().find((q) => q[0] === me.tkpGive); if (q && dist(q[1], q[2], S.pos.x, S.pos.y) <= ((S.balance || {})["tkp.r"] ?? 3) + 0.5) A(`${q[5]}에게 꽃반지 끼워 주기`, () => send({ t: "tkp_give", id: q[0] }), null, { x: q[1], y: q[2], kind: "person" }, "join"); }   // 515장
  if (me.tkpLuck) A(`네잎클로버 행운 (${me.tkpLuck}초)`, null, null, null, "none");
  if (me.napOn) A(`쿨쿨… 낮잠 (${me.napOn}초)`, null, null, null, "none");   // 514장
  else if (me.napCan) A("그늘에서 낮잠 자기", () => send({ t: "nap_start" }), null, null, "none");
  if (me.hwpReady) A(`휘파람 불기 (솜씨 ${me.hwpSkill}%)`, () => send({ t: "hwp_blow" }), null, null, "none");   // 513장
  if (me.ddm) { const g = me.ddm, bd = g[2]; A(`땅따먹기: ${g[1]} (나 ${bd.split("A").length - 1}칸 · 상대 ${bd.split("B").length - 1}칸, ${g[4]}/${g[5]}번)`, null, null, null, "none"); for (let r = 0; r < 5; r++) A(bd.slice(r * 5, r * 5 + 5).replace(/A/g, "■").replace(/B/g, "□").replace(/\./g, "·").split("").join(" "), null, null, null, "none"); for (const o of g[3]) A(`땅 튕기기 ${Math.floor(o[0] / 5) + 1}-${o[0] % 5 + 1} (${o[1]}%${o[2] > 1 ? ", 두 칸" : ""})`, () => send({ t: "ddm_flick", c: o[0] }), null, null, "join"); }   // 512장
  else if (me.ddmCan && S.pos) { const q = curPeople().find((q) => q[0] === me.ddmCan && dist(q[1], q[2], S.pos.x, S.pos.y) <= ((S.balance || {})["ddm.reach"] ?? 4)); if (q) A(`${q[5]}와(과) 땅따먹기`, () => send({ t: "ddm_open", id: q[0] }), null, { x: q[1], y: q[2], kind: "person" }, "greet"); }
  if (me.sbg) { const g = me.sbg; A(`사방치기: ${g[0]}/${g[1]}번 칸${g[3] ? ` (${g[3]}와(과) 겨룸)` : ""}`, null, null, null, "none"); if (g[2] === 0) A(`납작돌 던지기 (${g[4]}%)`, () => send({ t: "sbg_toss" }), null, null, "join"); else A(`깨금발로 다녀오기 (${g[5]}%)`, () => send({ t: "sbg_hop" }), null, null, "join"); }   // 511장
  else if (me.sbgCan) A("사방치기 하자 (땅에 금 긋기)", () => send({ t: "sbg_open" }), null, null, "none");
  if (me.gsbCan) A("그림자밟기 하자 (곁의 이웃과)", () => send({ t: "tag_open", mode: "shadow" }), null, null, "none");   // 510장
  if (S.wx && S.wx.tag && S.wx.tag[4]) { const sv = S.wx.tag[4], ln = Math.hypot(sv[0], sv[1]); A(`그림자밟기: 그림자는 ${sv[0] > 0.5 ? "동쪽" : sv[0] < -0.5 ? "서쪽" : "북쪽"}으로 ${ln.toFixed(1)}m`, null, null, null, "none"); }   // 490장
  if (me.kkumCan && S.pos) { const R_ = (S.balance || {})["kkum.reach"] ?? 4, q = curPeople().filter((q) => q[0] !== me.id && !/^낯선 /.test(q[5] || "") && dist(q[1], q[2], S.pos.x, S.pos.y) <= R_).sort((a, b) => (b[0] === me.kkumCan) - (a[0] === me.kkumCan) || dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0]; if (q) A(`${q[5]}에게 꿈 이야기 하기 (해몽)`, () => send({ t: "kkum_ask", id: q[0] }), null, { x: q[1], y: q[2], kind: "person" }, "greet"); }   // 489장
  if (me.lullN > 0) A(`자장가 불러 주기 (잠든 이 ${me.lullN})`, () => send({ t: "lull_sing" }), null, null, "none");   // 488장
  if (me.gd) A(`${me.gd[1]}와(과) 헤어지기 (길동무 ${Math.ceil(me.gd[2] / 60)}분)`, () => send({ t: "gd_bye" }), null, null, "none");
  else if (me.gdCan && S.pos) { const R_ = (S.balance || {})["gd.reach"] ?? 4, q = curPeople().filter((q) => q[0] !== me.id && !/^낯선 /.test(q[5] || "") && dist(q[1], q[2], S.pos.x, S.pos.y) <= R_).sort((a, b) => (b[0] === me.gdCan) - (a[0] === me.gdCan) || dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0]; if (q) A(`${q[5]}에게 함께 가자고 청하기 (길동무)`, () => send({ t: "gd_ask", id: q[0] }), null, { x: q[1], y: q[2], kind: "person" }, "greet"); }   // 487장
  if (me.yak && !me.yak[6]) { A(`${me.yak[1]}와(과) 약속하기 (내일 한낮 '${me.yak[4]}')`, () => send({ t: "yak_ok" }), null, null, "join"); A("다음에 보자고 하기", () => send({ t: "yak_no" }), null, null, "none"); }   // 486장
  if ((me.nickChoices || []).length > 1) { const ch = me.nickChoices, i = (S.nickIdx || 0) % ch.length, nx = ch[i] === me.nick ? ch[(i + 1) % ch.length] : ch[i]; A(`'${nx}'(이)라 불러 달라기 (별명 ${ch.length}개)`, () => { send({ t: "nick_wear", i: ch.indexOf(nx) }); S.nickIdx = ch.indexOf(nx) + 1; }, null, null, "none"); }   // 485장
  if (me.plcSug && (GUIDE.cur === "plcname" || S.plcAsk)) { const i = (S.plcIdx || 0) % me.plcSug.length; A(`이 땅을 「${me.plcSug[i]}」(이)라 부르기`, () => { send({ t: "plc_name", i }); S.plcAsk = false; }, null, null, "join"); A("다른 이름 떠올리기", () => { S.plcIdx = (S.plcIdx || 0) + 1; }, null, null, "none"); }   // 484장
  if (inv["도감"] && (GUIDE.cur === "dgmread" || !((me.dgmReads || 0) > 0))) { const dg = me.dgm || [0, 0]; A(`도감 보기 · ${dg[0]}/${dg[1]}`, () => send({ t: "use", item: "도감" }), null, null, "none"); }   // 481장 (필요할 때만)
  if (S.pos) { const rr = (S.balance || {})["bh.reach"] ?? 2.5, c = (S.structs || []).find((st) => st[1] === "새집" && dist(st[2], st[3], S.pos.x, S.pos.y) <= rr), b = c && ((S.wx && S.wx.bhs) || []).find((x) => x[0] === c[0]); if (b && b[3] > 0 && !b[4] && ["지렁이", "조", "열매"].some((f) => inv[f])) A(`새끼 박새 먹이 주기 · ${b[3]}마리`, () => send({ t: "bh_feed", id: c[0] }), null, null, "join"); }   // 480장
  if (S.pos) { const rr = (S.balance || {})["aq.reach"] ?? 2.5, c = (S.structs || []).find((st) => st[1] === "어항" && dist(st[2], st[3], S.pos.x, S.pos.y) <= rr), a = c && ((S.wx && S.wx.aqs) || []).find((x) => x[0] === c[0]); if (a) { if (a[2] < 0.5 && inv["물 토기"]) A("어항에 물 붓기", () => send({ t: "aq_put", id: c[0] }), null, null, "none"); else if (a[2] > 0 && inv["물고기"] && a[1] < ((S.balance || {})["aq.max"] ?? 3)) A(`어항에 물고기 넣기 · ${a[1]}마리`, () => send({ t: "aq_put", id: c[0] }), null, null, "join"); if (a[1] > 0 && !a[3] && ["지렁이", "조", "쌀", "보리", "열매"].some((f) => inv[f])) A("어항 먹이 주기", () => send({ t: "aq_feed", id: c[0] }), null, null, "join"); } }   // 479장
  if (S.pos) { if (inv["해바라기씨"] && S.wx && (S.wx.season === "봄" || S.wx.season === "여름")) A("해바라기씨 심기", () => send({ t: "use", item: "해바라기씨" }), null, null, "none"); const rr = (S.balance || {})["sfl.reach"] ?? 2.5, sn = ((S.wx && S.wx.suns) || []).find((s) => s[4] === 2 && dist(s[1], s[2], S.pos.x, S.pos.y) <= rr); if (sn) A(`해바라기 씨 거두기 · ${sn[5]}알`, () => send({ t: "sfl_take", id: sn[0] }), null, null, "join"); }   // 478장
  if (S.pos) { const R_ = (S.balance || {})["fb.reach"] ?? 2.5, c = (S.structs || []).find((st) => st[1] === "꽃밭" && dist(st[2], st[3], S.pos.x, S.pos.y) <= R_); if (c) { const fi = c[5] || {}, n = ["진달래", "봉숭아꽃", "국화"].reduce((a, f) => a + (fi[f] || 0), 0), f = ["진달래", "봉숭아꽃", "국화"].find((f) => inv[f]); if (f && n < ((S.balance || {})["fb.max"] ?? 6)) A(`꽃 심기 (${f}) · ${n}/${(S.balance || {})["fb.max"] ?? 6}`, () => send({ t: "fb_plant", id: c[0], item: f }), null, null, "join"); if (n && inv["물 토기"] && fi["물준날"] !== S.clockDay && S.wx && S.wx.season === "여름") A("꽃밭에 물 주기", () => send({ t: "fb_water", id: c[0] }), null, null, "none"); } }   // 477장
  if (me.jtg) { A("← 부채를 왼쪽으로", () => send({ t: "jtg_lean", d: -1 }), null, null, "none"); A("부채를 오른쪽으로 →", () => send({ t: "jtg_lean", d: 1 }), null, null, "none"); } else if (S.pos) { const L = (S.balance || {})["jtg.len"] ?? 8, R_ = (S.balance || {})["jtg.reach"] ?? 2.5; const c = (S.structs || []).find((st) => st[1] === "줄타기 줄" && dist(st[2] - L / 2, st[3], S.pos.x, S.pos.y) <= R_); if (c) A("줄에 오르기 (줄타기)", () => send({ t: "jtg_on", id: c[0] }), null, null, "none"); }   // 476장
  if (inv["가죽 공"]) A("공 내려놓기 (공차기)", () => send({ t: "use", item: "가죽 공" }), null, null, "none"); if (S.pos) for (const b of (S.wx && S.wx.balls) || []) if (!b[3] && dist(b[1], b[2], S.pos.x, S.pos.y) <= ((S.balance || {})["ball.take"] ?? 1.5)) { A("공 줍기", () => send({ t: "ball_take", id: b[0] }), null, null, "none"); break; }   // 475장
  if (me.momSick) A(`몸살 · 고단함 ${me.fatigue} (쉬고, 자고, 따끈한 걸 먹자)`, null, null, null, "none"); else if ((me.fatigue || 0) >= ((S.balance || {})["mom.warn"] ?? 60)) A(`고단하다 · ${me.fatigue} (좀 쉬엄쉬엄)`, null, null, null, "none");   // 474장
  if (S.pos && me.nagne && (me.nagne[2] === "come" || me.nagne[2] === "ask") && dist(me.nagne[0], me.nagne[1], S.pos.x, S.pos.y) <= ((S.balance || {})["ng.reach"] ?? 4)) A("나그네 재워 주기", () => send({ t: "ng_host" }), null, null, "join");   // 473장
  if (S.pos && me.bt) { const c = (S.structs || []).find((st) => st[0] === me.bt[0]); if (c && dist(c[2], c[3], S.pos.x, S.pos.y) <= ((S.balance || {})["bt.reach"] ?? 3)) { let shown = 0; for (const r of me.bt[1]) { if (r[6]) A(`부탁 들어주기: ${r[1]}의 ${r[2]} ${r[3]} → 조가비 ${r[4]}`, () => send({ t: "bt_fill", id: r[0] }), null, null, "join"); else if (shown++ < 3) A(`쪽지 · ${r[1]}: ${r[2]} ${r[3]}개 구함 (조가비 ${r[4]})${r[5] ? " · 내 쪽지" : ""}`, null, null, null, "none"); } const lack = ["장작", "마른풀", "끈", "열매"].find((k) => (inv[k] || 0) < 2); if (lack && (inv["조가비"] || 0) >= 3 && !me.bt[1].some((r) => r[5] && r[2] === lack)) A(`부탁 쪽지 붙이기: ${lack} 4개 구함 (사례 조가비)`, () => send({ t: "bt_post", id: c[0], want: lack, n: 4 }), null, null, "none"); } }   // 472장
  if ((me.lonely || 0) >= ((S.balance || {})["lonely.sad"] ?? 60)) A(`외롭다 · ${me.lonely} (이웃 곁에 머물며 인사를 나누자)`, null, null, null, "none");   // 471장
  if (S.pos && S.wx && S.wx.whirl) { const d = Math.round(dist(S.wx.whirl[0], S.wx.whirl[1], S.pos.x, S.pos.y)); if (d < 45) A(`흙먼지 회오리바람 · ${d}m (휘말리면 짐이 날아간다. 비켜서자)`, null, null, null, "none"); }   // 470장
  if (S.pos) { const R_ = (S.balance || {})["dove.reach"] ?? 3, c = myStructs().find((st) => st[1] === "비둘기장" && dist(st[2], st[3], S.pos.x, S.pos.y) <= R_); if (c) { const fi = c[5] || {}, n = fi["비둘기"] || 0, seed = ["조", "쌀", "보리", "메밀"].find((k) => inv[k]); if (seed && (n === 0 || GUIDE.cur === "dovefeed")) A(n ? `비둘기에게 모이 뿌리기 (${seed})` : `비둘기장 앞에 모이 뿌리기 (${seed}) · ${fi["모이"] || 0}/${(S.balance || {})["dove.feeds"] ?? 3}`, () => send({ t: "dove_feed", id: c[0] }), null, null, "join"); if (n > 0) for (const [pid, nm] of me.doveTo || []) A(`비둘기 날리기 → ${nm}`, () => send({ t: "dove_send", id: c[0], to: pid }), null, null, "greet"); } }   // 469장
  if (me.mia) { const mm = me.mia; if (mm[0] === "follow") A(`${mm[1]}이(가) 손을 꼭 잡고 따라온다 · ${mm[2]}에게 데려다주자 (${mm[5]}m)`, null, null, null, "none"); else if (S.pos && dist(mm[3], mm[4], S.pos.x, S.pos.y) <= ((S.balance || {})["mia.reach"] ?? 2.5)) A(`우는 ${mm[1]}의 손잡아 주기 (${mm[2]}네 아이)`, () => send({ t: "mia_take" }), null, null, "greet"); else A(`${mm[6]}쪽 ${mm[5]}m에서 아이 울음소리 · ${mm[2]}네 ${mm[1]}`, null, null, null, "none"); }   // 468장
  if ((me.lice || 0) >= ((S.balance || {})["lice.itch"] ?? 30) && !inv["참빗"]) A(`머리가 근질근질하다 · 이 ${me.lice} (참빗으로 빗어 내자, 씻어도 준다)`, null, null, null, "none");   // 467장
  if (inv["참빗"] && (me.lice || 0) > 0) A(`참빗으로 머리 빗기 (이 ${me.lice})`, () => send({ t: "use", item: "참빗" }), null, null, "join");
  if (inv["참빗"] && (me.liceNear || []).length) { const q = curPeople().find((q) => q[0] === me.liceNear[0]); if (q) A(`${q[5]}의 머리를 참빗으로 빗겨 주기 (이가 들끓는다)`, () => send({ t: "lice_comb", id: q[0] }), null, null, "greet"); }
  if (inv["종이배"] && S.pos && S.wx && S.wx.season !== "겨울" && typeof riverX === "function" && Math.abs(S.pos.x - riverX(S.pos.y)) < riverW(S.pos.y) / 2 + 3) A("종이배 띄우기 (소원 적어 강물에)", () => send({ t: "use", item: "종이배" }), null, null, "join");   // 466장
  if (S.pos) { const R_ = (S.balance || {})["pb.reach"] ?? 9; for (const b of (S.wx && S.wx.pboats) || []) if (dist(b[1], b[2], S.pos.x, S.pos.y) <= R_) { A("떠내려오는 종이배 건지기", () => send({ t: "pb_catch", id: b[0] }), null, null, "join"); break; } }
  if (me.ss) A(me.ss[0] === 2 ? "시소가 꿈쩍 않는다 · 내리기 (짐을 줄이자)" : me.ss[0] === 1 ? `${me.ss[1]}와(과) 시소 타는 중 · 내리기` : "시소에서 기다리는 중 · 내리기", () => send({ t: "ss_ride" }), null, null, "join");   // 465장
  else if (S.pos) { const R_ = (S.balance || {})["ss.r"] ?? 3, b = (S.structs || []).find((st) => st[1] === "시소" && dist(st[2], st[3], S.pos.x, S.pos.y) <= R_); if (b) A("시소 타기", () => send({ t: "ss_ride" }), null, null, "join"); }
  if (me.riddle) { A(`수수께끼: ${me.riddle[1]} (${me.riddle[3]}초)`, null, null, null, "none"); me.riddle[2].forEach((o, i) => A(`답: ${o}`, () => send({ t: "rdl_answer", i }), null, null, "join")); }   // 464장
  else if (S.pos) { const R_ = (S.balance || {})["rdl.r"] ?? 3, q = curPeople().filter((q) => q[0] !== me.id && !(me.rdlToday || []).includes(q[0]) && dist(q[1], q[2], S.pos.x, S.pos.y) <= R_).sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0]; if (q) A(`${q[5]}에게 수수께끼 내 달라기`, () => send({ t: "rdl_ask", id: q[0] }), null, null, "greet"); }
  if (me.fright && !inv["곰인형"]) A("무서운 하루였다 · 오늘 밤 악몽을 꿀지도 (곰인형을 안고 자면 괜찮다)", null, null, null, "none");   // 463장
  if (me.sing) A(me.sing[4] ? `노래자랑 중 · 손뼉 치며 기다리기 (${me.sing[3]}초)` : `노래 부르기 (노래자랑 ${me.sing[3]}초)`, me.sing[4] ? null : () => send({ t: "sing_sing" }), null, null, me.sing[4] ? "none" : "join");   // 462장
  else if (inv["마이크"] && S.pos) { const R_ = (S.balance || {})["sing.r"] ?? 10, n = curPeople().filter((q) => q[0] !== me.id && dist(q[1], q[2], S.pos.x, S.pos.y) <= R_).length; if (n >= ((S.balance || {})["sing.min"] ?? 2)) A(`노래자랑 열기 (곁에 ${n}명)`, () => send({ t: "use", item: "마이크" }), null, null, "join"); }
  if (inv["종이학"] && S.pos) { const h = homeStruct(), R_ = (S.balance || {})["crane.reach"] ?? 4; if (h && dist(h[2], h[3], S.pos.x, S.pos.y) <= R_) A(`종이학 학병에 넣기 (${(me.craneJar || 0)}/${(S.balance || {})["crane.goal"] ?? 100}마리)`, () => send({ t: "use", item: "종이학" }), null, null, "gather"); }   // 461장
  if (inv["오르골"]) A(me.orgLeft > 0 ? `오르골 가락이 흐른다 (${me.orgLeft}초)` : "오르골 태엽 감기 (가락이 흐른다)", me.orgLeft > 0 ? null : () => send({ t: "use", item: "오르골" }), null, null, me.orgLeft > 0 ? "none" : "join");   // 460장
  if ((inv["딱지"] || inv["왕딱지"]) && S.pos) { const R_ = (S.balance || {})["ttak.r"] ?? 3, q = curPeople().filter((q) => q[0] !== me.id && dist(q[1], q[2], S.pos.x, S.pos.y) <= R_).sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0]; if (q) A(`딱지치기 (${q[5]}와(과) 한 판)`, () => send({ t: "ttak_play", id: q[0] }), null, null, "greet"); }   // 459장
  if (inv["손난로"] && !(me.handLeft > 0)) A("손난로 흔들기 (한동안 따끈하다)", () => send({ t: "use", item: "손난로" }), null, null, "fire");   // 458장
  if (me.handLeft > 0) { A(`손난로 따끈 (${Math.ceil(me.handLeft / 60)}분)`, null, null, null, "none"); if (!me.handShared && S.pos) { const R_ = (S.balance || {})["hand.r"] ?? 2.5, q = curPeople().filter((q) => q[0] !== me.id && dist(q[1], q[2], S.pos.x, S.pos.y) <= R_).sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0]; if (q) A(`${q[5]} 언 손 감싸 쥐기 (손난로)`, () => send({ t: "hand_share", id: q[0] }), null, null, "greet"); } }
  if (inv["모기향"] && !me.coilHere && !(S.wx && ["rain", "storm"].includes(S.wx.w))) A(me.coilCan ? "모기향 피우기 (곁에선 모기가 못 문다)" : "모기향 · 불씨가 있어야 붙인다", me.coilCan ? () => send({ t: "use", item: "모기향" }) : null, null, null, "fire");   // 457장
  if (me.coilHere && S.wx && S.wx.season === "여름") A("모기향 곁 · 모기가 못 문다", null, null, null, "none");
  if (inv["명함"] && S.pos) { const to = new Set(me.cardTo || []), R_ = (S.balance || {})["card.reach"] ?? 3.5; if (curPeople().some((q) => q[0] !== S.me.id && !to.has(q[0]) && dist(q[1], q[2], S.pos.x, S.pos.y) <= R_)) A("명함 건네기 (처음 뵙겠습니다)", () => send({ t: "use", item: "명함" }), null, null, "greet"); }   // 456장
  if (inv["보리 커피"]) A(me.cofAche ? "보리 커피 마시기 (머리가 지끈... 한 잔이면 낫는다)" : `보리 커피 마시기 (기력 · 잠이 달아난다${S.wx && S.wx.season === "겨울" ? " · 몸이 데워진다" : ""})`, () => send({ t: "use", item: "보리 커피" }), null, null, "eat");   // 455장
  if (me.cofAwake > 0 && ((S.snaps[S.snaps.length - 1] || {}).dark || 0) > 0.4) A(`커피 탓에 눈이 말똥말똥 (${me.cofAwake}초)`, null, null, null, "none");
  if (((inv["진달래"] || 0) + (inv["봉숭아꽃"] || 0) + (inv["국화"] || 0)) >= ((S.balance || {})["bq.flowers"] ?? 3) && (inv["끈"] || inv["넥타이"])) A("꽃다발 묶기 (꽃 셋 · 끈)", () => send({ t: "bq_make" }), null, null, "gather");   // 454장
  if (inv["돗자리"] && S.wx && S.wx.season !== "겨울" && !["rain", "storm"].includes(S.wx.w) && !(S.mats || me.mats || []).some((m) => m[0] === me.id)) A("돗자리 펴기 (앉아 쉬고 함께 먹기)", () => send({ t: "use", item: "돗자리" }), null, null, "gather");   // 453장
  if (me.matHere) A("돗자리에 앉아 쉬는 중 · 여기서 먹으면 배가 더 찬다", null, null, null, "none");
  if (inv["쌍가락지"] && me.spouse && me.spouse[2] && me.ringWith == null) { const q = curPeople().find((q) => q[0] === me.spouse[0]); if (q && dist(q[1], q[2], S.pos.x, S.pos.y) <= ((S.balance || {})["ring.reach"] ?? 3)) A("짝에게 가락지 끼워 주기", () => send({ t: "use", item: "쌍가락지" }), null, null, "gather"); }   // 452장
  if (me.ringWarn) { const [rx, ry, why, left] = me.ringWarn; A(`가락지가 조인다: 짝이 ${why} (${Math.round(dist(rx, ry, S.pos.x, S.pos.y))}m · ${left}초)`, () => { GUIDE.target = { x: rx, y: ry, kind: "spot" }; }, null, { x: rx, y: ry, kind: "spot" }, "join"); }
  { const hp = me.hwa, h = myStructs().find((st) => recipes[st[1]] && recipes[st[1]].home), R_ = (S.balance || {})["hwa.reach"] ?? 4;   // 화분 (451장)
    if (inv["화분"] && !hp && h && dist(h[2], h[3], S.pos.x, S.pos.y) <= R_) A("화분 놓기 (문가에)", () => send({ t: "use", item: "화분" }), null, null, "gather");
    const ps = (S.structs || []).find((st) => (st[5] || {})["화분"] && dist(st[2], st[3], S.pos.x, S.pos.y) <= R_);
    if (ps && inv["물 토기"] && (S.clockDay || 0) - ((ps[5] || {})["화분물"] || 0) >= 1) A(`화분에 물 주기${hp && hp[0] === ps[0] && hp[1] >= 2 ? ` (${hp[1]}일째 목마르다!)` : ""}`, () => send({ t: "hwa_water", id: ps[0] }), null, null, "gather"); }
  if (inv["비눗물"] && !(S.wx && ["rain", "storm"].includes(S.wx.w))) A("비눗방울 불기", () => send({ t: "use", item: "비눗물" }), null, null, "gather");   // 450장
  if (inv["풍경"] && !me.pgHung && myStructs().some((st) => recipes[st[1]] && recipes[st[1]].home && dist(st[2], st[3], S.pos.x, S.pos.y) <= ((S.balance || {})["pg.reach"] ?? 4))) A("처마 끝에 풍경 달기", () => send({ t: "use", item: "풍경" }), null, null, "gather");   // 449장
  if (S.wx && S.wx.season === "겨울" && S.pos && (inv["한지"] || inv["밀초"])) {   // 성탄 트리 (448장)
    const xt = S.wx.xmasTrees || [], reach = (S.balance || {})["xmas.reach"] ?? 3;
    const pine = nearbyRes(reach).filter((r) => r.kind === "tree" && isPineTree(r)).sort((a, b) => dist(a.x, a.y, S.pos.x, S.pos.y) - dist(b.x, b.y, S.pos.x, S.pos.y))[0];
    const cur = pine && xt.find((t) => t[0] === pine.id);
    if (pine && !cur && inv["한지"]) A(`트리 꾸미기 (한지${inv["밀초"] ? " · 밀초" : ""})`, () => send({ t: "xmas_deco", id: pine.id }), null, { x: pine.x, y: pine.y, kind: "tree", id: pine.id }, "gather");
    else if (pine && cur && !cur[3] && inv["밀초"]) A("트리에 촛불 달기 (밀초)", () => send({ t: "xmas_deco", id: pine.id }), null, { x: pine.x, y: pine.y, kind: "tree", id: pine.id }, "gather");
  }
  if (inv["선물 꾸러미"]) A("선물 꾸러미 풀기", () => send({ t: "use", item: "선물 꾸러미" }), null, null, "gather");   // 448장
  if (S.wx && S.wx.xmas === 2 && (me.xmasGifts || 0) === 0 && (S.wx.xmasTrees || []).length) A("오늘은 성탄절 · 트리 곁에서 자면 아침에 선물이", null, null, null, "none");
  if (me.baby) {   // 아기 (447장)
    const [nm, age, full, due, dol] = me.baby;
    if (!nm) A(`아기가 생겼다 · ${due > 0 ? due + "일 뒤에 만난다" : "곧 태어난다"}`, null, null, null, "none");
    else {
      const fd = ["우유", "조 죽", "호박죽", "쌀밥"].find((k) => inv[k]), cry = full < ((S.balance || {})["baby.cry"] ?? 25);
      if (me.babyNear && fd && full < 90) A(`${nm}에게 ${fd} 먹이기 (배 ${full}${cry ? " · 운다!" : ""})`, () => send({ t: "baby_feed" }), cry || GUIDE.cur === "babyfeed" ? "E" : null, null, "eat");
      else if (cry) A(`${nm}이(가) 배고파 운다! ${fd ? "집으로 가서 먹이자" : "우유나 죽을 마련하자"}`, null, null, null, "none");
      if (!dol && age >= (((S.balance || {})["time.season_days"] ?? 6) * 4) && me.babyNear) A(`${nm} 돌잔치 열기 (손님 둘 이상)`, () => send({ t: "baby_dol" }), null, null, "join");
    }
  }
  if (me.inv["경비행기"] && me.planeOk && (me.inv["전지"] || 0) >= ((S.balance || {})["plane.cells"] ?? 1)) {   // 경비행기 (446장): 집·열차 칸·마을 깃발·강 건너로
    const rng = ((S.balance || {})["plane.range"] ?? 500) - 5, h = homeStruct(), dests = [], put = (nm, x, y) => { const d = dist(x, y, S.pos.x, S.pos.y); if (d < 25) return; const k = Math.min(1, rng / d); dests.push([d <= rng ? nm : nm + " 쪽", S.pos.x + (x - S.pos.x) * k, S.pos.y + (y - S.pos.y) * k]); };
    if (h) put("집", h[2] + 4, h[3] + 6);
    if (S.wreck) put("열차 칸", S.wreck[0] + 8, S.wreck[1] + 8);
    for (const st of S.structs) if (st[1] === "마을 깃발" && !(h && dist(st[2], st[3], h[2], h[3]) < 60)) { put("이웃 마을", st[2] + 6, st[3] + 6); break; }
    { const rx = riverX(S.pos.y), off = S.pos.x - rx; put("강 건너 들판", rx - Math.sign(off || 1) * 120, S.pos.y); }
    let n = 0; for (const [nm, dx, dy] of dests.slice(0, 4)) { n++; A(`경비행기로 ${nm}까지 날기 (${Math.round(dist(dx, dy, S.pos.x, S.pos.y))}m · 전지 1)`, () => send({ t: "plane_fly", x: dx, y: dy }), n === 1 ? "E" : null, null, "travel"); }
  }
  if (me.inv["행글라이더"] && me.glOk) {   // 행글라이더 (394장): 망루 위·바위 끝에서 집 쪽이나 강 건너로
    const bl = S.balance || {}, rng = (bl["gl.range"] ?? 90) - 3, h = homeStruct(), dests = [];
    if (h) { const d = dist(h[2], h[3], S.pos.x, S.pos.y); if (d > 10) { const k = Math.min(1, rng / d); dests.push([d <= rng ? "집" : "집 쪽", S.pos.x + (h[2] + 3 - S.pos.x) * k, S.pos.y + (h[3] + 2 - S.pos.y) * k]); } }
    const rx = riverX(S.pos.y), off = S.pos.x - rx; if (Math.abs(off) < rng - 25) { const tx = rx - Math.sign(off || 1) * Math.min(rng - Math.abs(off) - 2, 25); dests.push(["강 건너", tx, S.pos.y + 6]); }
    let n = 0; for (const [nm, dx, dy] of dests) { const d = dist(dx, dy, S.pos.x, S.pos.y); if (d < 6) continue; n++; A(`행글라이더로 ${nm}까지 날기 (${Math.round(d)}m)`, () => send({ t: "glide", x: dx, y: dy }), n === 1 ? "E" : null, null, "travel"); }
  }
  if (me.inv["증기 자동차"] && (me.carOn || me.carFuel > 0 || me.inv["석탄"] || me.inv["장작"])) A(me.carOn ? `증기 자동차에서 내리기 (이번 ${me.carRun || 0}m · 땔감 ${me.carFuel || 0}m)` : "증기 자동차 몰기", () => send({ t: "car_drive" }), null, null, "join");   // 증기 자동차 (393장)
  if (me.inv["자전거"] && (me.bikeOn || ((S.snaps[S.snaps.length - 1] || {}).dark || 0) < 0.6)) A(me.bikeOn ? `자전거에서 내리기 (이번 ${me.bikeRun || 0}m)` : "자전거 타기", () => send({ t: "bike_ride" }), null, null, "join");   // 329장
  if (me.inv["굴렁쇠"] && (me.grOn || ((S.snaps[S.snaps.length - 1] || {}).dark || 0) < 0.6)) A(me.grOn ? `굴렁쇠 세우기 (이번 ${me.grRun || 0}m)` : "굴렁쇠 굴리기", () => send({ t: "gr_roll" }), null, null, "join");   // 292장
  if (me.sb) A(me.sb[2] === "hide" ? `숨바꼭질: 술래가 세는 중 ${me.sb[3]}초 · 멀리 덤불 뒤로` : `숨바꼭질: 술래가 찾는 중 ${me.sb[3]}초 · 꼼짝 말자`, null, null, null, "none");   // 291장
  // 환갑잔치 (290장): 불 곁에 이웃이 모이면
  if (me.hgDue && !me.hgDone) { const bl = S.balance || {}, gn = curPeople().filter((q) => q[0] !== me.id && !(q[4] & 2) && dist(q[1], q[2], S.pos.x, S.pos.y) <= (bl["hg.r"] ?? 10)).length, need = bl["hg.need"] ?? 3, fr = nearFire(6, true);
    A(`환갑잔치 열기 (이웃 ${gn}/${need}${fr ? "" : " · 불 곁에서"})`, gn >= need && fr ? () => send({ t: "hg_feast" }) : null, GUIDE.cur === "hgfeast" && gn >= need && fr ? "E" : null, null, "join"); }
  // 야호 (281장): 넓은 땅에서 서로를 찾는 소리
  if (inv["꽹과리"]) A(me.nongOn ? "꽹과리 그치기" : "꽹과리 치기 \"깽깽 깨갱깽\" (곁 들일이 빨라진다)", () => send({ t: "nong_play" }), GUIDE.cur === "nongplay" && !me.nongOn ? "E" : null, null, "join");   // 307장 농악
  if (inv["꿩피리"] && me.safe !== "shelter" && me.safe !== "wreck" && ((S.snaps[S.snaps.length - 1] || {}).dark || 0) < 0.5) A(me.kkwRest > 0 ? `꿩피리: 숨 고르는 중 (${me.kkwRest}초)` : "꿩피리 불기 \"꿩- 꿩-\" (꿩을 꾀어 온다)", me.kkwRest > 0 ? null : () => send({ t: "kkw_call" }), GUIDE.cur === "kkwcall" && !(me.kkwRest > 0) ? "E" : null, null, me.kkwRest > 0 ? "none" : "gather");   // 306장 꿩피리
  if (me.safe !== "shelter" && me.safe !== "wreck" && (GUIDE.cur === "yaho" || me.yahoHeard || !curPeople().some((q) => q[0] !== me.id && dist(q[1], q[2], S.pos.x, S.pos.y) < 40))) A(me.yahoRest > 0 ? `야호: 목이 칼칼하다 (${me.yahoRest}초)` : me.yahoHeard ? "\"야호-!\" 대답하기" : "\"야호-!\" 외치기 (멀리 있는 사람 찾기)", me.yahoRest > 0 ? null : () => send({ t: "yaho" }), GUIDE.cur === "yaho" && !(me.yahoRest > 0) ? "E" : null, null, me.yahoRest > 0 ? "none" : "join");
  // 별똥별 (279장): 맑은 여름·가을 밤 소원, 떨어진 별똥돌 줍기
  if (S.wx && S.wx.byeol && !me.byeolDone && me.safe !== "shelter") A("별똥별에 소원 빌기", () => send({ t: "byeol_wish" }), GUIDE.cur === "byeolwish" ? "E" : null, null, "join");
  for (const bs of (S.wx && S.wx.byeolStones) || []) if (dist(bs[1], bs[2], S.pos.x, S.pos.y) <= ((S.balance || {})["byeol.reach"] ?? 2.5) - 0.3) A("별똥돌 줍기 (하늘에서 떨어진 돌)", () => send({ t: "byeol_pick", id: bs[0] }), "E", { x: bs[1], y: bs[2], kind: "struct" }, "gather");
  // 엿장수 (295장): 고물을 엿으로
  if (me.yj) { const st = S.structs.find((s) => s[0] === me.yj.id);
    if (st && dist(st[2], st[3], S.pos.x, S.pos.y) <= ((S.balance || {})["yj.reach"] ?? 3.5) - 0.3) { const at = { x: st[2], y: st[3], kind: "struct" };
      for (const [it, n] of Object.entries(me.yj.take)) A(me.yj.left > 0 ? `엿장수에게 ${it} 주고 엿 바꾸기 · 엿 ${n}가락` : `엿장수: 엿판이 비었다`, me.yj.left > 0 ? () => send({ t: "yj_trade", id: st[0], item: it }) : null, GUIDE.cur === "yjtrade" ? "E" : null, at, "store");
    } }
  // 보부상 (256장): 장날 마을 어귀에 짐을 푼 장사꾼과 흥정
  if (me.bobu) { const st = S.structs.find((s) => s[0] === me.bobu.id);
    if (st && dist(st[2], st[3], S.pos.x, S.pos.y) <= ((S.balance || {})["bobu.reach"] ?? 3.5) - 0.3) { const at = { x: st[2], y: st[3], kind: "struct" };
      for (const [it, off] of Object.entries(me.bobu.buy)) A(`보부상에게 ${it} 팔기 · 조가비 ${off}${me.bobu.purse < off ? " (전대가 비었다)" : ""}`, me.bobu.purse >= off ? () => send({ t: "bobu_sell", id: st[0], item: it }) : null, GUIDE.cur === "bobusell" ? "E" : null, at, GUIDE.cur === "bobusell" ? "store" : "sell");   /* 재미 시험: r34 327일째 보부상 곁 E 한 번에 청동 거울을 팔아 22장 거울을 다시 만듦 → 팔기는 E 뒤쪽 */
      if (me.usj) A(`보부상에게 소 팔기 · 조가비 ${me.usj[1]}${me.usj[0] < me.usj[2] ? " (더 살찌우면 값이 오른다)" : ""}`, () => send({ t: "usj_sell", id: st[0] }), null, at, "sell");   // 795장 우시장
      if (me.oes) { const [owe, lim, due] = me.oes, money = inv["조가비"] || 0;   // 534장 외상
        if (owe > 0) A(`외상값 갚기 · 남은 조가비 ${owe}${due != null ? ` (${due > 0 ? `${due}일 남음` : "오늘까지"})` : ""}`, money > 0 ? () => send({ t: "oes_pay", id: st[0] }) : null, null, at, "store");
        for (const [it, [pr, n]] of Object.entries(me.bobu.sell)) if (n > 0 && pr > money && owe + pr <= lim) A(`${it} 외상 달기 · 조가비 ${pr}`, () => send({ t: "oes_buy", id: st[0], item: it }), null, at, "store"); }
      for (const [it, [pr, n]] of Object.entries(me.bobu.sell)) if (n > 0) { const h = (me.hgl || {})[it], money = inv["조가비"] || 0;   // 533장 흥정
        if (h && h[0]) A(`${it} 되부른 값 조가비 ${h[0]}에 사기`, money >= h[0] ? () => send({ t: "hgl_accept", id: st[0], item: it }) : null, null, at, "store");
        if (!(h && h[1])) for (const pc of [70, 80]) { const v = Math.ceil(pr * pc / 100); if (v < pr && money >= v) A(`${it} ${pc / 10}할에 달라기 · 조가비 ${v}`, () => send({ t: "hgl_offer", id: st[0], item: it, pct: pc }), null, at, "sell"); } }
      for (const [it, [pr, n]] of Object.entries(me.bobu.sell)) if (n > 0) A(`보부상에게 ${it} 사기 · 조가비 ${pr} (${n}개 남음)`, (inv["조가비"] || 0) >= pr ? () => send({ t: "bobu_buy", id: st[0], item: it }) : null, null, at, "store");
    } }
  // 공기놀이 (255장): 앉은자리에서, 비 오는 날에도
  if ((me.inv["공깃돌"] || 0) >= 5 && !me.act && (((S.snaps[S.snaps.length - 1] || {}).dark || 0) < 0.75 || me.safe === "fire")) {
    const rain = S.wx && ["rain", "storm"].includes(S.wx.w);
    A(`공기놀이${rain ? " (비 오는 날 놀거리)" : ""}${me.gonggiBest ? ` · 최고 ${me.gonggiBest}단` : ""}`, () => send({ t: "gonggi_play" }), GUIDE.cur === "gonggiplay" ? "E" : null, null, "story");
  }
  // 제기차기 (154장): 해 있을 때 집 밖에서
  if (me.inv["자치기 채"] && !me.act && ((S.snaps[S.snaps.length - 1] || {}).dark || 0) < 0.6 && !(S.wx && ["rain", "storm"].includes(S.wx.w)) && me.safe !== "shelter" && (me.stamina ?? 100) >= ((S.balance || {})["jc.stamina"] ?? 6)) { const jm = curPeople().find((q) => q[0] !== me.id && !(q[4] & 2) && dist(q[1], q[2], S.pos.x, S.pos.y) <= ((S.balance || {})["jc.r"] ?? 8)); A(`자치기${jm ? ` (${jm[5]}와(과) 겨루기)` : ""}${me.jcBest ? ` · 내 기록 ${me.jcBest}자` : ""}`, () => send({ t: "jachigi" }), GUIDE.cur === "jachiplay" ? "E" : null, null, "story"); }   // 283장
  if (me.inv["제기"] && ((S.snaps[S.snaps.length - 1] || {}).dark || 0) < 0.6 && !(S.wx && ["rain", "storm"].includes(S.wx.w)) && me.safe !== "shelter" && (me.stamina ?? 100) >= ((S.balance || {})["jegi.stamina"] ?? 8)) A(`제기차기${me.jegiBest ? ` (내 기록 ${me.jegiBest}번)` : ""}`, () => send({ t: "jegi_kick" }), GUIDE.cur === "jegikick" ? "E" : null, null, "story");
  // 무지개 (153장): 무지개 끝 파기
  if (S.rb && dist(S.rb[0], S.rb[1], S.pos.x, S.pos.y) < ((S.balance || {})["rain.bow_reach"] ?? 3)) A("무지개 끝 땅 파기 (보물이 묻혀 있다던데)", () => send({ t: "bow_dig" }), "E", null, "story");
  // 보름달 (151장): 밖에서 달맞이 소원
  if (S.wx && S.wx.chilseok && ((S.snaps[S.snaps.length - 1] || {}).dark || 0) >= 0.6 && !["rain", "storm", "cloudy"].includes(S.wx.w) && me.safe !== "shelter" && inv["뼈바늘"] && !me.geolgyoDone) A("칠석 걸교 빌기 (직녀성에 솜씨를)", () => send({ t: "geolgyo" }), "E", null, "gather");   // 183장
  if (S.wx && S.wx.full && ((S.snaps[S.snaps.length - 1] || {}).dark || 0) >= 0.6 && !["rain", "storm", "cloudy"].includes(S.wx.w) && me.safe !== "shelter" && !me.dalTonight) A("보름달에 소원 빌기 (달맞이)", () => send({ t: "dal_wish" }), GUIDE.cur === "dalwish" ? "E" : null, null, "story");
  // 다람쥐 (150장): 가을 도토리 곁 지켜보기, 봐 둔 굴 파기
  if (S.wx && S.wx.season === "가을" && !(me.daramRest > 0) && (me.daramCaches || []).length < ((S.balance || {})["daram.max"] ?? 4) && nearestRes("acorn", 0, (S.balance || {})["daram.reach"] ?? 5)) A("다람쥐가 도토리 묻는 자리 지켜보기", () => send({ t: "daram_watch" }), GUIDE.cur === "daramwatch" ? "E" : null, null, "gather");
  { const cs = me.daramCaches || [], R = (S.balance || {})["daram.dig"] ?? 2.5; for (let i = 0; i < cs.length; i++) if (dist(cs[i][0], cs[i][1], S.pos.x, S.pos.y) < R) { A(`다람쥐 굴에서 도토리 파기${S.wx && S.wx.season === "겨울" ? "" : " · 아직 덜 모았다"}`, () => send({ t: "daram_dig", i }), GUIDE.cur === "daramdig" || (S.wx && S.wx.season === "겨울") ? "E" : null, null, "gather"); break; } }
  // 장마 (149장): 내 창고에 숯·재를 넣어 눅눅함 막기
  { const B_ = S.balance || {}, ash = B_["jangma.ash"] ?? 2; for (const st of S.structs) {
    if (st[1] !== "창고" || st[4] !== me.id || dist(st[2], st[3], S.pos.x, S.pos.y) > 3.2) continue;
    const si = st[5] || {}, dry = (si["숯"] || 0) >= 1 || (si["재"] || 0) >= ash, at = { x: st[2], y: st[3], kind: "struct" };
    if (!dry && inv["숯"]) A(`창고에 숯 넣어 눅눅함 막기${S.wx && S.wx.jangma ? " · 장마다!" : ""}`, () => send({ t: "store_put", id: st[0], item: "숯", n: 1 }), GUIDE.cur === "jangmadry" || (S.wx && S.wx.jangma) ? "E" : null, at, "store");
    else if (!dry && (inv["재"] || 0) >= ash - (si["재"] || 0)) A(`창고에 재 ${ash - (si["재"] || 0)} 넣어 눅눅함 막기${S.wx && S.wx.jangma ? " · 장마다!" : ""}`, () => send({ t: "store_put", id: st[0], item: "재", n: ash - (si["재"] || 0) }), GUIDE.cur === "jangmadry" || (S.wx && S.wx.jangma) ? "E" : null, at, "store");
    break;
  } }
  // 제비와 박씨 (148장): 떨어진 새끼 다리 묶기, 박씨 심기, 지붕 박 따기
  for (const c of (S.jb || [])) if (dist(c[1], c[2], S.pos.x, S.pos.y) < 3) { A(`떨어진 제비 새끼 다리 묶어 주기${inv["끈"] ? " (끈 1)" : " · 끈이 없다"}`, inv["끈"] ? () => send({ t: "jebi_mend", id: c[0] }) : null, inv["끈"] ? "E" : null, null, inv["끈"] ? "story" : "none"); break; }   // 끈 없으면 누를 수 없게 (헛누르기 8번)
  { const h = homeStruct(); if (h && dist(h[2], h[3], S.pos.x, S.pos.y) < 3.5) {
    const fd = h[5] || {}, at = { x: h[2], y: h[3], kind: "struct" };
    if (inv["박씨"] && !("박넝쿨" in fd) && S.wx && S.wx.season !== "겨울") A("처마 밑에 박씨 심기", () => send({ t: "bak_plant", id: h[0] }), GUIDE.cur === "bakplant" ? "E" : null, at, "gather");
    if (fd["박"]) A(`지붕에 열린 박 따기 (${fd["박"]}통)`, () => send({ t: "bak_take", id: h[0] }), GUIDE.cur === "baktake" ? "E" : null, at, "gather");
  } }
  // 멱감기 (160장): 강물 곁, 해 있을 때 (겨울 빼고)
  if (inv["물안경"] && me.mukWater && S.wx && S.wx.season !== "겨울" && (S.wx.flood || 0) < ((S.balance || {})["muk.flood"] ?? 0.5) && ((S.snaps[S.snaps.length - 1] || {}).dark || 0) <= 0.6) A("물안경 쓰고 강바닥 잠수 (조가비·진주)", () => send({ t: "dive" }), GUIDE.cur === "divego" ? "E" : null, null, "gather");   // 410장
  if (me.mukWater && S.wx && (S.wx.season === "여름" || S.wx.season === "가을") && (S.wx.flood || 0) < ((S.balance || {})["muk.flood"] ?? 0.5)) { const dk = ((S.snaps[S.snaps.length - 1] || {}).dark || 0) > 0.6; if (!dk || me.torch > 0) A(dk ? "횃불 비춰 밤 다슬기 줍기 (많다)" : "돌 밑 다슬기 줍기", () => send({ t: "daseul_pick" }), GUIDE.cur === "daseulpick" ? "E" : null, null, "gather"); }   // 166장
  if (S.wx && S.wx.season === "봄" && inv["돌"]) {   // 대추나무 시집보내기 (237장): 봄, 가지 틈에 돌
    const wed = new Set(me.daechuWed || []); let tr = null; for (const [, rs] of S.buckets) { for (const r of rs) if (isDaechu(r) && !wed.has(r.id) && dist(r.x, r.y, S.pos.x, S.pos.y) <= ((S.balance || {})["daechu.reach"] ?? 2.5) - 0.3) { tr = r; break; } if (tr) break; }
    if (tr) A("대추나무 시집보내기 (가지 틈에 돌)", () => send({ t: "daechu_wed", id: tr.id }), GUIDE.cur === "daechuwed" ? "E" : null, { x: tr.x, y: tr.y, kind: "tree" }, "gather");
  }
  if (S.wx && (S.wx.season === "여름" || S.wx.season === "가을")) {   // 도라지 (211장): 꽃 핀 도라지 풀숲 곁
    let dr = null; for (const [, rs] of S.buckets) { for (const r of rs) if (dorajiOk(r) && dist(r.x, r.y, S.pos.x, S.pos.y) <= ((S.balance || {})["doraji.reach"] ?? 2.5) - 0.3) { dr = r; break; } if (dr) break; }
    if (dr) A(`도라지 캐기${inv["돌괭이"] ? " (돌괭이)" : ""}`, () => send({ t: "doraji_dig", id: dr.id }), "E", { x: dr.x, y: dr.y, kind: "grass" }, "gather");
  }
  if (inv["도라지청"] && (me.ill === "고뿔" || GUIDE.cur === "dorajicheong")) A("도라지청 마시기 (고뿔에 좋다)", () => send({ t: "use", item: "도라지청" }), "E", null, "gather");
  if (S.wx && S.wx.season === "가을") {   // 말벌집 (204장): 말벌집 나무 곁
    let wr = null; for (const [, rs] of S.buckets) { for (const r of rs) if (waspActive(r) && dist(r.x, r.y, S.pos.x, S.pos.y) <= ((S.balance || {})["wasp.reach"] ?? 3) - 0.3) { wr = r; break; } if (wr) break; }
    if (wr) { const dusk = ((S.snaps[S.snaps.length - 1] || {}).dark || 0) >= ((S.balance || {})["wasp.dusk"] ?? 0.35);
      if (me.torch > 0) A(`횃불로 말벌집 그슬리기${dusk ? "" : " (낮엔 한 방 쏘인다)"}`, () => send({ t: "wasp_burn", id: wr.id }), "E", { x: wr.x, y: wr.y, kind: "tree" }, "fire");
      else A("말벌집 · 불 붙인 횃불 연기로 쫓아야 한다", null, null, { x: wr.x, y: wr.y, kind: "tree" }, "none"); }
  }
  for (const st of S.structs) {   // 미꾸라지 잡기 (203장): 가을, 거둔 빈 논 진흙
    const fi = st[5] || {};
    if (st[1] !== "논" || !fi["미꾸라지"] || fieldCrop(fi) || !(S.wx && S.wx.season === "가을") || dist(st[2], st[3], S.pos.x, S.pos.y) > ((S.balance || {})["miku.reach"] ?? 3.5) - 0.3) continue;
    A(`진흙 뒤져 미꾸라지 잡기 (${fi["미꾸라지"]}마리)${inv["돌괭이"] ? "" : " · 돌괭이면 더"}`, () => send({ t: "miku_dig", id: st[0] }), GUIDE.cur === "mikudig" ? "E" : null, { x: st[2], y: st[3], kind: "struct" }, "gather");
    break;
  }
  for (const st of S.structs) {   // 개구리 잡기 (169장)
    if (st[1] !== "논" || !((st[5] || {})["개구리"] > 0) || dist(st[2], st[3], S.pos.x, S.pos.y) > ((S.balance || {})["frog.reach"] ?? 4) - 0.4) continue;
    const n = st[5]["개구리"], many = (S.balance || {})["frog.many"] ?? 3;
    A(`논의 개구리 잡기 (${n}마리${n <= many ? " · 더 잡으면 모기가 는다" : ""})`, () => send({ t: "frog_catch", id: st[0] }), GUIDE.cur === "frogcatch" ? "E" : null, { x: st[2], y: st[3], kind: "struct" }, "gather");
    break;
  }
  if (S.wx && S.wx.daebo && !me.bureomDone && ((inv["밤"] || 0) + (inv["도토리"] || 0) + (inv["개암"] || 0)) >= ((S.balance || {})["bureom.need"] ?? 2)) A("정월 대보름 부럼 깨물기 (한 해 부스럼 막기)", () => send({ t: "bureom" }), "E", null, "story");   // 168장
  if (inv["참외"] && (me.heat || 0) >= 40) A("참외 먹기 (아삭, 더위가 식는다)", () => send({ t: "use", item: "참외" }), null, null, "gather");   // 171장
  if (inv["국화차"] && (GUIDE.cur === "ghtea" || GUIDE.cur === "ghjungyang" || me.tipsy > 0 || (me.stamina || 100) < 40)) A(`국화차 마시기${S.wx && S.wx.jungyang && !me.ghDone ? " (중양절!)" : ""}`, () => send({ t: "use", item: "국화차" }), "E", null, "gather");   // 208장
  if (inv["국화전"] && (GUIDE.cur === "ghjungyang" || (me.stamina || 100) < 40)) A(`국화전 먹기${S.wx && S.wx.jungyang && !me.ghDone ? " (중양절!)" : ""}`, () => send({ t: "use", item: "국화전" }), "E", null, "eat");
  if (me.gyeDue) A(`곗돈 ${(S.balance || {})["gye.due"] ?? 5} 조가비 붓기 (모인 곗돈 ${me.gye ? me.gye.pot : 0})`, (inv["조가비"] || 0) >= ((S.balance || {})["gye.due"] ?? 5) ? () => send({ t: "gye_pay" }) : null, GUIDE.cur === "gyepay" ? "E" : null, null, "store");   // 278장
  if (inv["쑥물"] && me.dong) A("쑥물에 언 손발 담그기 (동상)", () => send({ t: "use", item: "쑥물" }), "E", null, "revive");   // 277장
  if (inv["군고구마"] && (GUIDE.cur === "ggroast" || me.hunger < 40 || (S.wx && S.wx.season === "겨울" && me.warmth < 60))) A("군고구마 먹기" + (curPeople().some((q) => q[0] !== me.id && dist(q[1], q[2], S.pos.x, S.pos.y) <= ((S.balance || {})["gg.share_r"] ?? 4)) ? " (반 갈라 나눠 먹기)" : ""), () => send({ t: "use", item: "군고구마" }), "E", null, "eat");   // 276장
  if (inv["구운 감자"] && (GUIDE.cur === "gamjaroast" || me.hunger < 40)) A("구운 감자 먹기", () => send({ t: "use", item: "구운 감자" }), "E", null, "eat");   // 210장
  if (me.mukWater && S.wx && (S.wx.season === "여름" || S.wx.season === "가을") && (GUIDE.cur === "toadsand" || !(me.toadSand > 0))) A("두껍아 두껍아 (모래집 짓기)", () => send({ t: "toad_sand" }), "E", null, "gather");   // 209장
  if (inv["은행 열매"] && me.mukWater && !(S.wx && S.wx.season === "겨울")) A("은행 씻기 (고린 겉껍질 벗기기)", () => send({ t: "eh_wash" }), "E", null, "gather");   // 207장
  if (inv["구운 은행"] && (GUIDE.cur === "ehroast" || (me.ehToday || 0) < ((S.balance || {})["eh.safe"] ?? 2))) A(`구운 은행 먹기${(me.ehToday || 0) >= ((S.balance || {})["eh.safe"] ?? 2) ? " (오늘은 그만! 은행 독)" : ""}`, () => send({ t: "use", item: "구운 은행" }), "E", null, "eat");
  if (inv["봉숭아물"] && inv["끈"] && (me.nailsLeft || 0) < 3) A("손톱에 봉숭아물 들이기", () => send({ t: "bongsua_dye" }), "E", null, "craft");   // 205장
  if (inv["추어탕"] && (GUIDE.cur === "chueotang" || (me.stamina || 100) < 40)) A("추어탕 먹기 (기운이 펄펄)", () => send({ t: "use", item: "추어탕" }), "E", null, "eat");   // 203장
  if (inv["숭늉"] && (GUIDE.cur === "sungnyung" || me.ill === "배탈" || me.warmth < 40)) A(me.ill === "배탈" ? "숭늉 마시기 (배탈이 가라앉는다)" : "숭늉 마시기 (속이 따뜻하다)", () => send({ t: "use", item: "숭늉" }), "E", null, "eat");   // 202장
  if (inv["구운 옥수수"] && (GUIDE.cur === "oksueat" || me.hunger < 50)) A("구운 옥수수 먹기", () => send({ t: "use", item: "구운 옥수수" }), "E", null, "eat");   // 201장
  if (inv["표고국"] && (GUIDE.cur === "pyogoguk" || me.warmth < 40)) A("표고국 먹기 (속이 뜨끈하다)", () => send({ t: "use", item: "표고국" }), "E", null, "eat");   // 200장
  if (inv["산딸기"] && (GUIDE.cur === "ddalgieat" || (me.stamina || 100) < 40)) A("산딸기 먹기 (무르기 전에)", () => send({ t: "use", item: "산딸기" }), "E", null, "eat");   // 199장
  if (inv["산딸기청"] && (me.heat || 0) >= 30) A("산딸기청 마시기 (더위가 가신다)", () => send({ t: "use", item: "산딸기청" }), "E", null, "gather");
  if (inv["식혜"] && (GUIDE.cur === "sikhye" || (me.heat || 0) >= 30 || me.tipsy > 0)) A("식혜 마시기 (더위·술기운이 가신다)", () => send({ t: "use", item: "식혜" }), "E", null, "gather");   // 170장
  if (S.wx && S.wx.yeoneo && inv["돌창"] && me.mukWater) A("돌창으로 연어 찌르기 (연어 철)", () => send({ t: "yeoneo_spear" }), GUIDE.cur === "salmon" ? "E" : null, null, "gather");   // 187장
  if (S.wx && S.wx.season === "겨울" && me.safe !== "shelter" && !bagFull(me)) A("눈 굴리기 (눈뭉치)", () => send({ t: "snow_roll" }), ["snowroll", "snowman"].includes(GUIDE.cur) || (GUIDE.cur === "snowfight" && !inv["눈뭉치"]) ? "E" : null, null, "gather");   // 186장
  if (inv["눈뭉치"]) { let who = null, bd = (S.balance || {})["nunsaram.throw_r"] ?? 8; for (const q of curPeople()) { if (q[0] === me.id || (q[4] & 2)) continue; const d = dist(q[1], q[2], S.pos.x, S.pos.y); if (d < bd) { bd = d; who = q; } } if (who) A("눈뭉치 던지기 (눈싸움)", () => send({ t: "snow_throw", pid: who[0] }), GUIDE.cur === "snowfight" ? "E" : null, null, "gather"); }   // 186장
  if (S.wx && S.wx.season === "가을" && !me.danpungToday && me.safe !== "shelter" && ((S.snaps[S.snaps.length - 1] || {}).dark || 0) < 0.3) { const R = (S.balance || {})["danpung.r"] ?? 12; let n = 0; for (const [, rs] of S.buckets) for (const r of rs) if (r.kind === "tree" && Math.floor(hash(r.id, 3) * 4) !== 3 && dist(r.x, r.y, S.pos.x, S.pos.y) < R) n++; if (n >= ((S.balance || {})["danpung.trees"] ?? 3)) A("단풍 구경 (붉게 물든 숲)", () => send({ t: "danpung_view" }), GUIDE.cur === "danpung" ? "E" : null, null, "gather"); }   // 185장
  { let jw = null, bd = 1e9; for (const q of (S.jj || [])) { const d = dist(q[1], q[2], S.pos.x, S.pos.y); if (d < bd) { bd = d; jw = q; } }   // 184장 고추잠자리
    if (jw && bd < ((S.balance || {})["jamjari.watch_r"] ?? 10) && !(S.me.jjWait > 0)) A(jw[4] ? "잠자리가 낮게 난다 · 날씨 읽기" : "잠자리 나는 높이로 날씨 읽기", () => send({ t: "jamjari_watch" }), GUIDE.cur === "jjwatch" ? "E" : null, null, "gather");
    if (jw && inv["매미채"] && bd < ((S.balance || {})["jamjari.reach"] ?? 3)) A("매미채로 잠자리 잡기", () => send({ t: "jamjari_catch", i: jw[0] }), "E", null, "gather"); }
  if (inv["매미채"] && S.wx && S.wx.season === "여름") { let mt = null; for (const [, rs] of S.buckets) { for (const r of rs) if (isMaemiTree(r) && dist(r.x, r.y, S.pos.x, S.pos.y) < ((S.balance || {})["maemi.reach"] ?? 3)) { mt = r; break; } if (mt) break; } if (mt) A("매미채로 매미 잡기 (물고기 미끼)", () => send({ t: "maemi_catch", id: mt.id }), "E", null, "gather"); }   // 180장
  if (inv["매미 허물"] && ["고뿔", "더위먹음", "학질"].includes(me.ill)) A("매미 허물 달여 먹기 (열을 내린다)", () => send({ t: "use", item: "매미 허물" }), "E", null, "gather");   // 180장
  for (const w of (S.sw || [])) if (dist(w[1], w[2], S.pos.x, S.pos.y) < ((S.balance || {})["bunbong.reach"] ?? 3)) { A("나무에 매달린 벌 떼 받기 (빈 벌통으로)", () => send({ t: "swarm_catch", i: w[0] }), "E", null, "gather"); break; }   // 179장
  if (inv["창포"] && me.mukWater && !(S.wx && S.wx.season === "겨울") && !(me.changpo > 0 && !(S.wx && S.wx.dano))) A(S.wx && S.wx.dano ? "단옷날 창포물에 머리 감기" : "창포물에 머리 감기 (더위·모기를 덜 탄다)", () => send({ t: "changpo_wash" }), "E", null, "gather");   // 178장
  if (inv["호박죽"] && (GUIDE.cur === "hobakjuk" || (S.wx && S.wx.season === "겨울" && me.warmth < 60))) A("호박죽 먹기 (겨울엔 몸이 더 데워진다)", () => send({ t: "use", item: "호박죽" }), "E", null, "gather");   // 182장
  if (inv["삼계탕"] && ((S.wx && S.wx.bok && !me.boknal) || (me.heat || 0) > 50)) A(S.wx && S.wx.bok ? `${S.wx.bok}날 삼계탕 먹기 (이열치열)` : "삼계탕 먹기 (더위를 이긴다)", () => send({ t: "use", item: "삼계탕" }), "E", null, "gather");   // 181장
  if (inv["팥죽"] && ((S.wx && S.wx.dongji && !me.patjuk) || me.warmth < 40)) A(S.wx && S.wx.dongji ? "동지 팥죽 먹기 (잡귀를 쫓는다)" : "팥죽 먹기 (속이 뜨끈하다)", () => send({ t: "use", item: "팥죽" }), "E", null, "gather");   // 176장
  if (me.paengiIce && inv["팽이"] && inv["팽이채"] && ((S.snaps[S.snaps.length - 1] || {}).dark || 0) < 0.6) A(`얼음 위에서 팽이 치기${me.paengiBest ? ` (기록 ${me.paengiBest}초)` : ""}`, () => send({ t: "paengi_spin" }), "E", null, "gather");   // 175장
  if (me.gireogiNear) A("하늘의 기러기 떼 올려다보기 (겨울이 며칠 남았나)", () => send({ t: "gireogi_watch" }), "E", null, "gather");   // 174장
  if (inv["목기러기"] && me.spouse && me.spouse[2] && !me.gireogiWed) A("짝에게 목기러기 건네기", () => send({ t: "gireogi_give" }), "E", null, "gather");
  if (inv["대통밥"] && (GUIDE.cur === "daetong" || (me.stamina ?? 100) < 30)) A("대통밥 먹기 (든든하고 기운이 솟는다)", () => send({ t: "use", item: "대통밥" }), "E", null, "gather");   // 172장
  if (inv["다슬기국"] && (GUIDE.cur === "daseulsoup" || (me.stamina ?? 100) < 30)) A("다슬기국 먹기 (기운이 돈다)", () => send({ t: "use", item: "다슬기국" }), "E", null, "gather");
  if (me.mukWater && me.inv["돌"] && S.wx && S.wx.season !== "겨울" && ((S.snaps[S.snaps.length - 1] || {}).dark || 0) < 0.6) A(`물수제비 뜨기${me.mulsuBest ? ` (내 기록 ${me.mulsuBest}번)` : ""}`, () => send({ t: "skip_stone" }), GUIDE.cur === "mulsu" ? "E" : null, null, "story");   // 164장
  if (me.mukWater && S.wx && S.wx.season !== "겨울" && ((S.snaps[S.snaps.length - 1] || {}).dark || 0) < 0.5) { const fl = (S.wx.flood || 0) >= ((S.balance || {})["muk.flood"] ?? 0.5), hot = S.wx.season === "여름" && (me.heat || 0) >= 50; A(fl ? "멱 감기 · 물이 불었다! 휩쓸린다" : `멱 감기${S.wx.season === "여름" ? " (더위가 싹 가신다)" : " · 물이 차다"}`, () => send({ t: "mukgam" }), !fl && (GUIDE.cur === "mukgam" || hot) ? "E" : null, null, fl ? "none" : "story"); }
  // 발자국 (157장): 곁 눈밭 발자국 살피기 (호랑이 발자국이면 먼저)
  if (S.fp && S.fp.length) { const R = (S.balance || {})["balja.reach"] ?? 3; let tiger = false, any = false; for (const q of S.fp) { if (dist(q[0], q[1], S.pos.x, S.pos.y) > R - 0.2 || (q[2] === "person" && (q[4] < 0.05 || q[5]))) continue; any = true; if (q[2] === "tiger") tiger = true; } if (any) A(tiger ? "커다란 발자국 살피기 (호랑이?!)" : "눈 위 발자국 살피기", () => send({ t: "balja_read" }), tiger || GUIDE.cur === "baljaread" ? "E" : null, null, tiger ? "revive" : "story"); }
  // 고드름 (155장): 처마 고드름 따기 (남의 집도)
  for (const st of S.structs) {
    const n = Math.floor((st[5] || {})["고드름"] || 0), B_ = S.balance || {}, rc = recipes[st[1]] || {};
    if (n < 1 || rc.place !== "shelter" || dist(st[2], st[3], S.pos.x, S.pos.y) > ((rc.home || {}).radius ?? 4) + (B_["godrum.reach"] ?? 2.5) - 0.3) continue;
    const stick = inv["나뭇가지"] || inv["장작"] || inv["지팡이"];
    A(`${st[4] === me.id ? "" : "이웃 "}처마 고드름 따기 (${n}개)${stick ? "" : " · 작대기가 없다"}`, stick ? () => send({ t: "godrum_knock", id: st[0] }) : null, stick && (GUIDE.cur === "godrumknock" || n >= 4) ? "E" : null, { x: st[2], y: st[3], kind: "struct" }, stick ? "gather" : "none");
    break;
  }
  // 폭설: 지붕 눈 쓸기 (남의 집도)
  for (const st of S.structs) {
    const sn = (st[5] || {})["눈"] || 0, B_ = S.balance || {};
    if (sn < 1 || !((recipes[st[1]] || {}).place === "shelter") || dist(st[2], st[3], S.pos.x, S.pos.y) > (B_["snow.reach"] ?? 4)) continue;
    const heavy = sn >= (B_["snow.warn"] ?? 70), mine = st[4] === me.id;
    A(`${mine ? "" : "이웃 "}지붕 눈 쓸기 (눈 ${Math.round(sn)}${heavy ? " · 서까래가 삐걱인다!" : ""})${inv["넉가래"] ? "" : " · 맨손"}`, () => send({ t: "snow_sweep", id: st[0] }), heavy || GUIDE.cur === "snowsweep" ? "E" : null, { x: st[2], y: st[3], kind: "struct" }, heavy ? "revive" : "gather");
    break;
  }
  // 구들: 아궁이에 불 때기
  for (const st of S.structs) {
    if (st[1] !== "구들" || dist(st[2], st[3], S.pos.x, S.pos.y) > 3.4) continue;
    const B_ = S.balance || {}, wood = B_["ondol.wood"] ?? 3, left = (st[5] || {})["데움"] || 0, at = { x: st[2], y: st[3], kind: "struct" };
    if (left < (B_["ondol.time"] ?? 900) * 1.5 && (inv["장작"] || 0) >= wood) A(`구들 불 때기 (장작 ${wood})${left > 0 ? " · 더 넣기" : ""}`, () => send({ t: "ondol_fire", id: st[0] }), left > 0 ? null : "E", at, "fuel");
    A(left > 0 ? `구들 · 방바닥이 따끈하다 (${Math.ceil(left / 60)}분)` : `구들 · 식었다 (장작 ${wood}개로 불을 때자)`, null, null, at, "none");
    break;
  }
  // 증기 기관차 (400장): 정거장 곁에서 이어진 정거장으로
  for (const r of me.rail || []) {
    const [sid, to, dir, d, coal, wood] = r;
    const fuel = (inv["석탄"] || 0) >= coal ? `석탄 ${coal}` : (inv["장작"] || 0) >= wood ? `장작 ${wood}` : null;
    if (!fuel) continue;
    const st = S.structs.find((x) => x[0] === sid);
    A(`기차 타고 ${dir}쪽 ${d}m 정거장으로 (${fuel})`, () => send({ t: "rail_go", id: sid, to }), "E", st ? { x: st[2], y: st[3], kind: "struct" } : null, "join");
  }
  // 화물칸 (402장): 승강장 짐 찾기, 가장 많은 짐을 이어진 정거장으로 부치기
  for (const st of S.structs) {
    if (st[1] !== "정거장" || dist(st[2], st[3], S.pos.x, S.pos.y) > ((S.balance || {})["rail.board"] ?? 4) - 0.2) continue;
    const at = { x: st[2], y: st[3], kind: "struct" };
    for (const [k, v] of Object.entries(st[5] || {})) if (k.startsWith("화물:") && v > 0) A(`승강장에서 ${k.slice(3)} ${v}개 찾기`, () => send({ t: "cargo_take", id: st[0], item: k.slice(3) }), "E", at, "loot");
    const r0 = (me.rail || [])[0];
    if (r0) {
      const no = new Set(["말", "매", "개", "송아지", "소", "당나귀", "돌도끼", "라이터", "돌괭이", "석탄", "장작"]), it = Object.keys(inv).filter((k) => !no.has(k) && !Object.values(recipes).some((r) => (r.tools || []).includes(k))).sort((a, b) => inv[b] - inv[a])[0];
      if (it && ((inv["석탄"] || 0) >= Math.ceil(r0[3] / (((S.balance || {})["rail.coal_m"] ?? 800) * 2)) || (inv["장작"] || 0) >= Math.ceil(r0[3] / (((S.balance || {})["rail.wood_m"] ?? 250) * 2)))) {
        const n = Math.min(inv[it], (S.balance || {})["cargo.max"] ?? 20);
        A(`화물칸에 ${it} ${n}개 실어 ${r0[2]}쪽 정거장으로 부치기`, () => send({ t: "cargo_send", id: r0[0], to: r0[1], item: it, n }), null, at, "join");
      }
    }
    break;
  }
  // 뒷간 (397장): 퍼내기
  for (const st of S.structs) {
    if (st[1] !== "뒷간" || dist(st[2], st[3], S.pos.x, S.pos.y) > 3.3) continue;
    const dung = (st[5] || {})["똥"] || 0, per = (S.balance || {})["dg.per"] ?? 2;
    if (dung >= per) A(`뒷간 퍼내기 (거름 ${Math.floor(dung / per)})`, () => send({ t: "dg_scoop", id: st[0] }), "E", { x: st[2], y: st[3], kind: "struct" }, "gather");
    break;
  }
  // 축음기 (392장): 태엽 감기
  for (const st of S.structs) {
    if (st[1] !== "축음기" || dist(st[2], st[3], S.pos.x, S.pos.y) > ((S.balance || {})["gram.reach"] ?? 3) - 0.2) continue;
    const left = (st[5] || {})["돎"] || 0;
    if (left <= ((S.balance || {})["gram.secs"] ?? 300) * 0.5) A(left > 0 ? "축음기 태엽 감기 (노래가 곧 끝난다)" : "축음기 태엽 감기 (노래 틀기)", () => send({ t: "gram_wind", id: st[0] }), "E", { x: st[2], y: st[3], kind: "struct" }, "join");
    break;
  }
  // 인쇄기 (389장): 신문 찍기
  for (const st of S.structs) {
    if (st[1] !== "인쇄기" || dist(st[2], st[3], S.pos.x, S.pos.y) > ((S.balance || {})["news.reach"] ?? 3) - 0.2) continue;
    if (inv["한지"] && inv["먹"]) A("신문 찍기 (한지 1, 먹 1 → 세 부)", () => send({ t: "news_print", id: st[0] }), "E", { x: st[2], y: st[3], kind: "struct" }, "give");
    break;
  }
  // 등대 (388장): 전지 넣기
  for (const st of S.structs) {
    if (st[1] !== "등대" || dist(st[2], st[3], S.pos.x, S.pos.y) > 3.2) continue;
    if (inv["전지"] && ((st[5] || {})["전지"] || 0) < ((S.balance || {})["lhs.cap"] ?? 4)) A("등대에 전지 넣기", () => send({ t: "lhs_charge", id: st[0] }), "E", { x: st[2], y: st[3], kind: "struct" }, "give");
    break;
  }
  // 증기기관 (387장): 아궁이에 석탄·장작 넣기
  for (const st of S.structs) {
    if (st[1] !== "증기기관" || dist(st[2], st[3], S.pos.x, S.pos.y) > 3.2) continue;
    const bl = S.balance || {}, fuel = (st[5] || {})["땔감"] || 0, fuelItem = inv["석탄"] ? "석탄" : inv["장작"] ? "장작" : null;
    if (fuelItem && fuel < (bl["stm.cap"] ?? 1500) - (fuelItem === "석탄" ? (bl["stm.coal"] ?? 300) : (bl["stm.wood"] ?? 90)) * 0.5) A(`증기기관 아궁이에 ${fuelItem} 넣기`, () => send({ t: "steam_feed", id: st[0] }), "E", { x: st[2], y: st[3], kind: "struct" }, "give");
    break;
  }
  // 불종 (385장): 곁에서 쳐서 이웃을 부른다
  for (const st of S.structs) {
    if (st[1] !== "불종" || dist(st[2], st[3], S.pos.x, S.pos.y) > 2.9) continue;
    A((st[5] || {})["울림"] ? "불종 · 땡땡땡! 산불이다" : "불종 치기 (이웃 부르기)", (st[5] || {})["울림"] ? null : () => send({ t: "bell_ring", id: st[0] }), null, { x: st[2], y: st[3], kind: "struct" }, (st[5] || {})["울림"] ? "none" : "join");
    break;
  }
  // 열기구 (381장): 내 열기구 곁에서 집·열차 칸·마을로 하늘을 건넌다
  for (const st of S.structs) {
    if (st[1] !== "열기구" || (st[5] || {})["날음"] || dist(st[2], st[3], S.pos.x, S.pos.y) > 2.9) continue;
    const at = { x: st[2], y: st[3], kind: "struct" }, bl = S.balance || {}, nw = bl["bal.wood"] ?? 4, nc = bl["bal.coal"] ?? 2, rng = bl["bal.range"] ?? 700;
    const dk = ((S.snaps[S.snaps.length - 1] || {}).dark || 0) > 0.5, wet = S.wx && (S.wx.w === "rain" || S.wx.w === "storm");
    if (dk || wet) { A(dk ? "열기구 · 날이 밝으면 띄운다" : "열기구 · 비바람엔 못 띄운다", null, null, at, "none"); break; }
    if ((me.inv["장작"] || 0) < nw && (me.inv["석탄"] || 0) < nc) { A(`열기구 · 장작 ${nw}개(석탄 ${nc}개)를 때야 뜬다`, null, null, at, "none"); break; }
    const dests = [], h = homeStruct();
    if (h) dests.push(["집", h[2] + 3, h[3] + 2]);
    if (S.wreck) dests.push(["열차 칸", S.wreck[0] + 6, S.wreck[1] + 6]);
    for (const v of S.villages || []) dests.push([String(v[1] || "").endsWith("마을") ? v[1] : `${v[1] || ""} 마을`, v[2] + 4, v[3] + 4]);
    let n = 0;
    for (const [nm, dx, dy] of dests) { const d = dist(dx, dy, st[2], st[3]); if (d < 60 || d > rng || n >= 3) continue; n++; A(`열기구로 ${nm}까지 날기 (${Math.round(d)}m)`, () => send({ t: "balloon_fly", id: st[0], x: dx, y: dy }), n === 1 ? "E" : null, at, "travel"); }
    if (!n) { const a = Math.random() * Math.PI * 2; A("열기구 띄워 멀리 둘러보기 (300m)", () => send({ t: "balloon_fly", id: st[0], x: st[2] + Math.cos(a) * 300, y: st[3] + Math.sin(a) * 300 }), "E", at, "travel"); }
    break;
  }
  // 칠판 (379장): 곁에 모인 사람 모두에게 한꺼번에 가르친다
  for (const st of S.structs) {
    if (st[1] !== "칠판" || dist(st[2], st[3], S.pos.x, S.pos.y) > 3.4) continue;
    const at = { x: st[2], y: st[3], kind: "struct" }, n = curPeople().filter((q) => q[0] !== me.id && !(q[4] & 2) && dist(q[1], q[2], st[2], st[3]) <= ((S.balance || {})["board.reach"] ?? 8)).length;
    if ((me.mastered || []).length) A(n ? `칠판으로 수업하기 (곁 ${n}명)` : "칠판 두드려 이웃 부르기", () => send({ t: "class_teach", id: st[0] }), "E", at, "teach");
    else A("칠판 · 내가 발명한 것이 있어야 가르친다", null, null, at, "none");
    break;
  }
  // 피뢰침 (378장): 벼락이 채운 전지 꺼내기
  for (const st of S.structs) {
    if (st[1] !== "피뢰침" || dist(st[2], st[3], S.pos.x, S.pos.y) > 3.4) continue;
    const n = (st[5] || {})["전지"] || 0, at = { x: st[2], y: st[3], kind: "struct" };
    if (n > 0) A(`피뢰침에서 전지 꺼내기 (${n})`, () => send({ t: "rod_take", id: st[0] }), "E", at, "store");
    else A("피뢰침 · 폭우에 벼락을 받으면 전지가 찬다", null, null, at, "none");
    break;
  }
  // 수도 (376장): 양수기에서 끌어온 꼭지
  for (const st of S.structs) {
    if (st[1] !== "수도" || dist(st[2], st[3], S.pos.x, S.pos.y) > 3.4) continue;
    const bl = S.balance || {}, pump = S.structs.find((o) => o[1] === "양수기" && dist(o[2], o[3], st[2], st[3]) <= (bl["tap.pipe"] ?? 60)), at = { x: st[2], y: st[3], kind: "struct" };
    const power = pump && (gridNearC(pump[2], pump[3]) || ((pump[5] || {})["전기"] || 0) >= (bl["tap.cost"] ?? 20));
    if (!pump) A("수도 · 이어진 양수기가 없다", null, null, at, "none");
    else if (!power) A("수도 · 양수기에 전기가 없다 (전지를 잇자)", null, null, at, "none");
    else if (inv["토기"]) A(`수도꼭지 틀어 물 받기${st[4] !== me.id ? " · 이웃의 수도" : ""}`, () => send({ t: "draw", id: st[0] }), "E", at, "store");
    else A("수도 · 빈 토기가 있으면 물을 받는다", null, null, at, "none");
    break;
  }
  // 우물: 마르지 않고 얼지 않는 물
  for (const st of S.structs) {
    if (st[1] !== "우물" || dist(st[2], st[3], S.pos.x, S.pos.y) > 3.4) continue;
    if (inv["토기"]) A(`우물물 긷기${st[4] !== me.id ? " · 이웃의 우물" : ""}`, () => send({ t: "draw", id: st[0] }), "E", { x: st[2], y: st[3], kind: "struct" }, "store");
    else A("우물 · 빈 토기가 있으면 물을 길을 수 있다", null, null, { x: st[2], y: st[3], kind: "struct" }, "none");
    A("우물물 마시기", () => send({ t: "well_drink", id: st[0] }), inv["토기"] ? null : "E", { x: st[2], y: st[3], kind: "struct" }, "eat");
    { const ud = st[5] && st[5]["친날"] != null ? (S.clockDay || 0) - st[5]["친날"] : 0, dirty = (S.balance || {})["uchi.dirty"] ?? 6;   // 우물 치기 (258장)
      if (ud >= 1) A(`우물 치기 · ${ud >= dirty ? "물이 흐려졌다! 배탈 조심" : `친 지 ${ud}일`}`, () => send({ t: "uchi_clean", id: st[0] }), GUIDE.cur === "uchiclean" || ud >= dirty ? "E" : null, { x: st[2], y: st[3], kind: "struct" }, "craft"); }
    break;
  }
  // 물독: 물 붓기, 물 긷기
  for (const st of S.structs) {
    if (st[1] !== "물독" || dist(st[2], st[3], S.pos.x, S.pos.y) > 3.4) continue;
    const sid = st[0], at = { x: st[2], y: st[3], kind: "struct" }, wv = Math.round((st[5] || {})["물"] || 0);
    if (inv["물 토기"]) A(`물독에 물 붓기 (${wv}/200)`, () => send({ t: "water", id: sid }), null, at, "store");
    if (inv["토기"] && wv >= 40) A(`물독에서 물 긷기 (${wv}/200)`, () => send({ t: "draw", id: sid }), "E", at, "store");
    else if (!inv["물 토기"]) A(`물독: 물 ${wv}/200 · 비가 오면 찬다`, null, null, at, "none");
    break;
  }
  // 개: 들개 강아지에게 먹이 주며 길들이기, 내 개에게 먹이·"기다려"·"따라와"
  {
    let dg = null, bd = 3.2; for (const d of S.dogs || []) { if (d[4] && d[4] !== me.id) continue; const dd = dist(d[1], d[2], S.pos.x, S.pos.y); if (dd < bd) { bd = dd; dg = d; } }
    if (dg) {
      const at = { x: dg[1], y: dg[2], kind: "dog", did: dg[0] }, nm = dg[7] || "개", full = dg[6] & 8;
      const food = (dg[4] ? DOG_FOODS : [...DOG_FOODS].reverse()).find((it) => inv[it]);   // 길들일 땐 뼈부터 (아까운 고기는 나중에)
      if (!dg[4]) {
        if (full) A(`강아지가 배불러 한다 · 믿음 ${dg[5]}% (조금 있다 다시)`, null, null, at, "none");
        else if (food) A(`늑대 강아지에게 ${food} 주기 · 믿음 ${dg[5]}%`, () => send({ t: "dog_feed", id: dg[0], item: food }), "E", at, "eat");
        else A("강아지에게 줄 뼈나 고기가 없다", null, null, at, "none");
      } else {
        if (food && !full) A(`${nm}에게 ${food} 주기${dg[6] & 2 ? " · 배고파 낑낑댄다" : ""}`, () => send({ t: "dog_feed", id: dg[0], item: food }), dg[6] & 2 ? "E" : null, at, dg[6] & 2 ? "eat" : "store");
        A(dg[6] & 4 ? `${nm}에게 "따라와!"` : `${nm}에게 "기다려" (이 자리를 지킨다)`, () => send({ t: "dog_stay", stay: !(dg[6] & 4) }), null, at, "setting");   // 켰다 껐다 하는 명령은 E 맨 뒤 (재미 시험: 기다리는 동안 E 가 개를 세웠다 불렀다)
      }
    }
  }
  // 잔칫상: 음식 올리기, 잔치 알리기, 손님은 한 그릇 얻어먹기
  /* 재미 시험: r34 스물두째 380일째 이웃 잔칫상 3m 곁에 내 상을 차리자 같은 글 "잔칫상에 콩조밥 올리기" 단추가 이웃 상 것만 남아 내 상 앞에서 멈춤 → 곁의 상은 하나만, 내 것 먼저 */
  const feastSt = S.structs.filter((st) => st[1] === "잔칫상" && dist(st[2], st[3], S.pos.x, S.pos.y) <= 3.4).sort((a, b) => (b[4] === me.id) - (a[4] === me.id) || dist(a[2], a[3], S.pos.x, S.pos.y) - dist(b[2], b[3], S.pos.x, S.pos.y)).slice(0, 1);
  for (const st of feastSt) {
    const sid = st[0], at = { x: st[2], y: st[3], kind: "struct" }, fi = st[5] || {}, on = (fi["잔치"] || 0) > 0, mine = st[4] === me.id;
    const dishes = Object.entries(fi).filter(([k, n]) => k !== "잔치" && n > 0), total = dishes.reduce((a, [, n]) => a + n, 0), need = (S.balance || {})["feast.min_dishes"] || 4;
    if (on && !mine) A("잔칫상에서 한 그릇 얻어먹기", () => send({ t: "feast_eat", id: sid }), "E", at, "eat");
    const put = FEAST_DISHES.filter((it) => inv[it]).slice(0, 2);
    for (const it of put) A(`잔칫상에 ${it} ${inv[it]}개 올리기`, () => send({ t: "feast_put", id: sid, item: it, n: inv[it] }), mine && !on ? "E" : null, at, "store");
    if (mine && !on && total >= need && dishes.length >= 2) A("잔치를 알리기! 사람들을 부른다", () => send({ t: "feast_call", id: sid }), "E", at, "join");
    else if (mine && !on && !put.length) A(`잔칫상: 음식 ${total}/${need}개 · ${dishes.length}가지 (익힌 음식 두 가지 넘게)`, null, null, at, "none");
    if (on && mine) A(`잔치가 한창이다 · 남은 음식 ${total}개`, null, null, at, "none");
    break;
  }
  // 큰 돌: 밧줄·굴림목으로 끌기 (누가 끌고 있으면 누구나 거든다), 집 곁에 닿으면 고인돌 세우기
  for (const st of S.structs) {
    if (st[1] !== "큰 돌" || dist(st[2], st[3], S.pos.x, S.pos.y) > ((S.balance || {})["dolmen.reach"] ?? 3.5)) continue;
    const at = { x: st[2], y: st[3], kind: "struct" }, fi = st[5] || {}, B_ = S.balance || {}, rl = B_["dolmen.rollers"] ?? 4, ns = B_["dolmen.stones"] ?? 6, nc = B_["dolmen.clay"] ?? 4;
    if (fi["닿음"]) {
      if ((inv["돌"] || 0) >= ns && (inv["진흙"] || 0) >= nc) A(`고인돌 세우기 (돌 ${ns} · 진흙 ${nc})`, () => send({ t: "dolmen_raise", id: st[0] }), "E", at, "craft");
      else A(`고인돌 받침: 돌 ${inv["돌"] || 0}/${ns} · 진흙 ${inv["진흙"] || 0}/${nc}`, null, null, at, "none");
    } else if (fi["앞잡이"] != null && fi["앞잡이"] !== S.me.id) A("함께 끌기 (영차!)", () => send({ t: "haul", id: st[0] }), "E", at, "craft");
    else if (inv["밧줄"] && (inv["굴림목"] || 0) >= rl) A(fi["앞잡이"] != null ? "큰 돌 끌기 (영차!) · 이웃이 거들면 빨라진다" : "큰 돌에 밧줄 걸고 집으로 끌기", () => send({ t: "haul", id: st[0] }), "E", at, "craft");
    else A(`큰 돌: 밧줄 ${inv["밧줄"] ? 1 : 0}/1 · 굴림목 ${inv["굴림목"] || 0}/${rl} 있어야 끈다`, null, null, at, "none");
    break;
  }
  // 고인돌: 하루 한 번 음식을 올려 제사
  for (const st of S.structs) {
    if (st[1] !== "고인돌" || dist(st[2], st[3], S.pos.x, S.pos.y) > 3.4) continue;
    const at = { x: st[2], y: st[3], kind: "struct" }, fi = st[5] || {}, food = ["쌀밥", "떡", "구운 물고기", "구운 고기", "콩조밥", "조 죽", "고기 국", "육포", "열매"].find((f) => inv[f]);
    if (fi["지킴"] != null) A("고인돌: 오늘은 조상님이 이 둘레를 지켜 준다", null, null, at, "none");
    else if (food) A(`고인돌 앞에 ${food} 올리고 제사 지내기`, () => send({ t: "dolmen_rite", id: st[0], item: food }), "E", at, "craft");
    else A("고인돌: 올릴 음식이 있으면 제사를 지낼 수 있다", null, null, at, "none");
    break;
  }
  // 물레: 삼 줄기를 걸어 실 잣기, 다 되면 실 감아 내기
  for (const st of S.structs) {
    if (st[1] !== "물레" || dist(st[2], st[3], S.pos.x, S.pos.y) > 3.4) continue;
    const at = { x: st[2], y: st[3], kind: "struct" }, fi = st[5] || {}, need = (S.balance || {})["spin.stalks"] ?? 3;
    if (fi["실"]) A(`물레에서 실 ${fi["실"]}타래 감아 내기`, () => send({ t: "spin_take", id: st[0] }), "E", at, "loot");
    if ((fi["잣는"] || 0) > 0) A(`물레가 돈다 · ${Math.ceil(fi["잣는"])}초 남음`, null, null, at, "none");
    else if ((inv["삼 줄기"] || 0) >= need) A(`물레에 삼 줄기 걸기 (삼 줄기 ${need})`, () => send({ t: "spin_put", id: st[0] }), "E", at, "cook");
    else if (!fi["실"]) A(`물레: 삼 줄기 ${inv["삼 줄기"] || 0}/${need} 있어야 실을 잣는다`, null, null, at, "none");
    break;
  }
  // 산불: 타는 나무에 물 끼얹기
  const wfNear = (S.wf || []).filter((f) => dist(f[1], f[2], S.pos.x, S.pos.y) < ((S.balance || {})["wildfire.heat"] ?? 2.5) + 1.4).sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0];
  if (wfNear) { const at = { x: wfNear[1], y: wfNear[2], kind: "fire" }; if (inv["물 토기"]) A("물을 끼얹어 불 끄기", () => send({ t: "douse", id: wfNear[0] }), "E", null, "light"); else A("산불! 물 토기가 없다 (강물을 길어 오자)", null, null, at, "none"); }
  // 기우제: 여름 가뭄에 불가·돌탑·솟대 곁에서 제물을 올리고 비를 빈다
  if (S.wx && S.wx.season === "여름" && S.wx.w !== "rain" && S.wx.w !== "storm" && ((S.snaps[S.snaps.length - 1] || {}).dark || 0) < 0.45) {
    const near = S.fires.some((f) => f[4] && dist(f[1], f[2], S.pos.x, S.pos.y) < 5) || S.structs.some((st) => ["돌탑", "솟대", "고인돌", "장승", "마을 깃발"].includes(st[1]) && dist(st[2], st[3], S.pos.x, S.pos.y) < 8);
    const off = ["떡", "막걸리", "구운 고기", "꿀떡", "쌀밥", "삶은 알", "구운 물고기"].find((k) => inv[k]);
    if (near && me.giujeing > 0) A(`기우제를 지내는 중 (${me.giujeing}초)`, null, null, null, "none");
    else if (near && off && !(me.giujeRest > 0)) A(`${off}을(를) 올리고 기우제 지내기`, () => send({ t: "giuje" }), null, null, "give");
  }
  // 보부상: 마을 깃발에 걸린 주문 채우기
  for (const o of (me.orders || [])) {
    if (dist(o[1], o[2], S.pos.x, S.pos.y) > ((S.balance || {})["order.range"] ?? 8) - 0.3) continue;
    const at = { x: o[1], y: o[2], kind: "struct" };
    if (o[7] > 0) A(`${o[6]}: 새 주문을 기다리는 중 (${o[7]}초)`, null, null, at, "none");
    else if ((inv[o[3]] || 0) >= o[4]) A(`${o[6]} 주문 채우기: ${o[3]} ${o[4]} → 조가비 ${o[5]}`, () => send({ t: "order_fill", id: o[0] }), "E", at, "give");
    else A(`${o[6]} 주문: ${o[3]} ${o[4]}개 (조가비 ${o[5]}) · ${inv[o[3]] || 0}/${o[4]}`, null, null, at, "none");
    break;
  }
  // 횃대: 불 붙이기 / 장작 더 묶기
  for (const st of S.structs) {
    if (st[1] !== "횃대" || dist(st[2], st[3], S.pos.x, S.pos.y) > 3.4) continue;
    const fi = st[5] || {}, at = { x: st[2], y: st[3], kind: "struct" }, left = Math.round((fi["불"] || 0) / 60), wood = (S.balance || {})["torchpost.wood"] ?? 1;
    const flame = S.me && (S.me.torch > 0 || inv["라이터"] || inv["부싯돌"] || inv["횃불"]) || S.fires.some((f) => f[4] && dist(f[1], f[2], S.pos.x, S.pos.y) < 6);
    if ((inv["장작"] || 0) < wood) A(fi["불"] > 0 ? `횃대: 타는 중 (${left}분)` : `횃대: 장작 ${wood}개가 있어야 불을 붙인다`, null, null, at, "none");
    else if (!flame) A("횃대: 불씨가 없다 (부싯돌·횃불, 모닥불 곁)", null, null, at, "none");
    else A(fi["불"] > 0 ? `횃대에 장작 더 묶기 (${left}분 남음)` : "횃대에 불 붙이기", () => send({ t: "torchpost_light", id: st[0] }), "E", at, "fuel");
    break;
  }
  // 약초밭: 자란 약초 캐기
  for (const st of S.structs) {
    if (st[1] !== "약초밭" || dist(st[2], st[3], S.pos.x, S.pos.y) > 3.4) continue;
    const fi = st[5] || {}, at = { x: st[2], y: st[3], kind: "struct" };
    if (fi["약초"] > 0) A(`약초밭에서 약초 캐기 (${fi["약초"]}포기)`, () => send({ t: "herbbed_take", id: st[0] }), "E", at, "gather");
    else A(S.wx && S.wx.season === "겨울" ? "약초밭: 겨울엔 자라지 않는다" : `약초밭: 약초가 자라는 중 (${Math.max(0, Math.round(((S.balance || {})["herbbed.grow"] ?? 200) - (fi["자람"] || 0)))}초)`, null, null, at, "none");
    break;
  }
  // 닭장: 꿩 알 품히기, 모이 주기, 알 거두기
  for (const st of S.structs) {
    if (st[1] !== "닭장" || dist(st[2], st[3], S.pos.x, S.pos.y) > 3.4) continue;
    const fi = st[5] || {}, at = { x: st[2], y: st[3], kind: "struct" }, B_ = S.balance || {}, feed = ["조", "씨앗", "볍씨", "콩"].find((k) => inv[k]);
    if (fi["여우"]) A("올무에 걸린 여우 거두기", () => send({ t: "fox_take", id: st[0] }), "E", at, "loot");
    if (!fi["올무"] && !fi["여우"] && (inv["끈"] || 0) >= (B_["fox.cord"] ?? 2)) A(`닭장 앞에 올무 놓기 (끈 ${B_["fox.cord"] ?? 2} · 여우를 잡는다)`, () => send({ t: "fox_snare", id: st[0] }), ["foxsnare", "foxcatch"].includes(GUIDE.cur) || (me.foxWarn || []).length ? "E" : null, at, "build");
    if ((fi["닭"] || 0) >= 2 && st[4] === me.id && (S.wx && S.wx.season === "여름" || ["dak", "samgye"].includes(GUIDE.cur))) A("닭 한 마리 잡기 (삼계탕)", () => send({ t: "dak_take", id: st[0] }), ["dak", "samgye", "boknal"].includes(GUIDE.cur) ? "E" : null, at, "loot");   // 181장
    if (fi["알"] > 0) A(`닭장에서 알 거두기 (${fi["알"]}개)`, () => send({ t: "coop_take", id: st[0] }), "E", at, "loot");
    if (inv["꿩 알"] && (fi["품는 알"] || 0) < (B_["coop.max_eggs"] ?? 3)) A(`닭장에 꿩 알 품히기 (${inv["꿩 알"]}개)`, () => send({ t: "coop_put", id: st[0] }), "E", at, "cook");
    if (fi["닭"] > 0 && feed && (fi["모이"] || 0) < 4) A(`닭장에 모이 주기 (${feed} · 남은 모이 ${fi["모이"] || 0})`, () => send({ t: "coop_feed", id: st[0], item: feed }), fi["모이"] ? null : "E", at, "cook");
    if (fi["품는 알"]) A(`닭장: 알 ${fi["품는 알"]}개를 품는 중 (${Math.max(0, Math.round((B_["coop.hatch"] ?? 240) - (fi["품음"] || 0)))}초)`, null, null, at, "none");
    else if (fi["닭"] > 0 && !(fi["알"] > 0)) A(`닭장: 닭 ${fi["닭"]}마리${fi["모이"] ? ` · 모이 ${fi["모이"]}` : " · 모이가 없다"}${coopLitC(st) ? " · 전등 아래 부지런하다" : ""}`, null, null, at, "none");
    else if (!fi["닭"] && !inv["꿩 알"]) A("빈 닭장: 봄·여름 풀숲에서 꿩 알을 찾아 오자", null, null, at, "none");
    break;
  }
  // 그네: 발을 굴러 높이 오르기
  for (const st of S.structs) {
    if (st[1] !== "그네" || dist(st[2], st[3], S.pos.x, S.pos.y) > 3.4) continue;
    A(`그네 타기${me.swingBest ? ` (최고 ${me.swingBest}m)` : ""}`, () => send({ t: "swing", id: st[0] }), GUIDE.cur && GUIDE.cur.startsWith("swing") ? "E" : null, { x: st[2], y: st[3], kind: "struct" }, "story");
    break;
  }
  if (me.gmt && S.pos) { const t = me.gmt.find((q) => !q[3] && dist(q[1], q[2], S.pos.x, S.pos.y) <= 3.4); if (t) A(me.gmtSoft ? `홍시 따기${(me.inv || {})["망태기"] ? " (망태기)" : ""}` : `감 따기${(me.inv || {})["장대"] ? " (장대)" : ""}`, () => send({ t: "gmt_pick", id: t[0] }), null, null, "none"); }   // 625장
  if (S.pos) { const bl = S.balance || {}, pd = myStructs().find((st) => st[1] === "둠벙" && dist(st[2], st[3], S.pos.x, S.pos.y) <= (bl["dbg.reach"] ?? 4.5)); if (pd) { const fi = pd[5] || {}; if (fi["장어"] || ((fi["산 지"] || 0) >= (bl["dbg.days"] ?? 3) && (fi["물"] || 0) >= (bl["dbg.life"] ?? 60) && fi["건진 날"] !== S.clockDay)) A(fi["장어"] ? "둠벙 건지기 (장어!)" : "둠벙 건지기 (미꾸라지)", () => send({ t: "dbg_scoop", id: pd[0] }), null, null, "none"); } }   // 624장
  if (S.pos) { const pd = myStructs().find((st) => st[1] === "연못" && (st[5] || {})["장어"] && dist(st[2], st[3], S.pos.x, S.pos.y) <= ((S.balance || {})["dbg.reach"] ?? 4.5)); if (pd) A("연못 건지기 (장어!)", () => send({ t: "dbg_scoop", id: pd[0] }), null, null, "none"); }   // 626장
  if (me.ddk && me.ddk[1]) A("더덕 캐기", () => send({ t: "ddk_dig" }), "E", null, "none");   // 758장
  if (me.dsr && me.dsr[3]) A("죽은 짐승 뒤지기", () => send({ t: "dsr_take" }), "E", null, "none");   // 757장
  if (me.drk && me.drk[0] && me.drk[1] === 1) A("논두렁에 콩 심기", () => send({ t: "drk_plant", id: me.drk[0] }), "E", null, "none");   // 754장
  if (me.drk && me.drk[0] && me.drk[1] === 2) A("두렁콩 거두기", () => send({ t: "drk_take", id: me.drk[0] }), "E", null, "none");   // 754장
  if (me.jbg && S.pos && me.jbg[0].some((r) => r[3] && dist(r[1], r[2], S.pos.x, S.pos.y) <= ((S.balance || {})["jbg.shoo"] ?? 15))) A("훠이! 직박구리 쫓기", () => send({ t: "jbg_shoo" }), "E", null, "none");   // 753장
  if (me.jbg && me.jbg[1]) A("새막이 발 치기", () => send({ t: "jbg_blind", id: me.jbg[1] }), "E", null, "none");   // 753장
  if (me.barn && me.barn[2] && me.barn[1] > 0) A(`외양간 치우기 (거름 ${me.barn[1]})`, () => send({ t: "barn_take", id: me.barn[0] }), GUIDE.cur === "barntake" ? "E" : null, null, "gather");   // 785장
  if (S.pos) { const st = S.structs.find((s) => s[1] === "이정표" && dist(s[2], s[3], S.pos.x, S.pos.y) <= 3.2); if (st) A("이정표 읽기", () => send({ t: "ijp_read", id: st[0] }), GUIDE.cur === "ijpread" ? "E" : null, { x: st[2], y: st[3], kind: "struct" }, "use"); }   // 853장
  if (me.jbo && me.jbo[0] && me.jbo[1] != null) A("무덤 주인 족보에 올리기", () => send({ t: "jbo_write", id: me.jbo[1] }), GUIDE.cur === "jbowrite" ? "E" : null, null, "use");   // 852장
  if (me.cbn && me.cbn[1] && !me.cbn[2]) A(me.cbn[3] ? `${me.cbn[1]} 달걀 세우기 (${me.cbn[3]}번째${me.cbn[5] ? "" : ", 숨 고르는 중"})` : `${me.cbn[1]} 달걀 세우기 (춘분)`, () => send({ t: "cbn_stand" }), GUIDE.cur === "cbnegg" ? "E" : null, null, "use");   // 851장
  if (me.jgi && !me.jgi[2]) { if (me.jgi[4] > 0) A("종기에 고약 붙이기", () => send({ t: "jgi_salve" }), GUIDE.cur === "jgicure" ? "E" : null, null, "use"); if (me.jgi[1]) A(me.jgi[3] ? "종기 짜기 (씻은 손)" : "종기 짜기 (손이 더럽다)", () => send({ t: "jgi_squeeze" }), GUIDE.cur === "jgicure" && !(me.jgi[4] > 0) ? "E" : null, null, "use"); }   // 850장
  if (me.dgn && me.dgn[0]) { A(`달고나 살살 긁기 (${me.dgn[0]} ${me.dgn[1]}%)`, () => send({ t: "dgn_pick" }), GUIDE.cur === "dgnpick" ? "E" : null, null, "use"); if (!me.dgn[2]) A("바늘 끝에 침 묻히기", () => send({ t: "dgn_lick" }), null, null, "use"); }   // 849장
  else if (me.dgn && me.dgn[4]) A(me.dgn[3] ? "달고나 만들기 (꿀 녹이고 재 한 꼬집)" : "달고나 만들기 (꿀 녹이기)", () => send({ t: "dgn_make" }), GUIDE.cur === "dgnmake" ? "E" : null, null, "use");   // 849장
  if (me.jpl && me.jpl[3] != null) A("떨어진 종이비행기 줍기", () => send({ t: "jpl_pick", id: me.jpl[3] }), GUIDE.cur === "jplfly" ? "E" : null, null, "use");   // 848장
  else if (me.jpl && me.jpl[0] > 0) A(me.jpl[1] ? `종이비행기 날리기 (가장 멀리 ${me.jpl[1]}m)` : "종이비행기 날리기", () => send({ t: "jpl_throw" }), GUIDE.cur === "jplfly" ? "E" : null, null, "use");   // 848장
  if (me.yot && me.yot[1] && !me.yot[3]) A(me.yot[2] ? "허리 찜질 (이웃이 주물러 줌)" : "허리 찜질 (달군 돌)", () => send({ t: "yot_warm" }), GUIDE.cur === "yotwarm" ? "E" : null, null, "use");   // 847장
  if (me.jjg && me.jjg[2] && !me.jjg[3] && (inv["조가비"] || 0) >= me.jjg[4]) A(`점쟁이에게 점 보기 (복채 조가비 ${me.jjg[4]})`, () => send({ t: "jjg_read" }), GUIDE.cur === "jjgread" ? "E" : null, null, "use");   // 846장
  if (me.jsa && me.jsa[6] && !me.jsa[7] && me.jsa[4]) A(me.jsa[5] >= me.jsa[8] ? `${me.jsa[3]} 기제사 지내기 (먹을거리 ${me.jsa[8]}가지)` : `제사상에 올릴 먹을거리가 모자란다 (${me.jsa[5]}/${me.jsa[8]})`, () => send({ t: "jsa_hold", id: me.jsa[0] }), GUIDE.cur === "jsahold" ? "E" : null, null, "use");   // 845장
  if (me.bmj && me.bmj[2]) { if (!me.bmj[4]) A("방물장수에게 중매 귀띔 듣기", () => send({ t: "bmj_ask" }), GUIDE.cur === "bmjask" ? "E" : null, null, "use"); for (const [k, pr] of me.bmj[3]) if ((inv["조가비"] || 0) >= pr) A(`방물장수에게 ${k} 사기 (조가비 ${pr})`, () => send({ t: "bmj_buy", item: k }), GUIDE.cur === "bmjbuy" && k === "노리개" ? "E" : null, null, "use"); }   // 844장
  if (me.gsr && me.gsr[4] && !me.gsr[2] && me.gsr[3]) A("각설이에게 먹을 것 건네기", () => send({ t: "gsr_give" }), GUIDE.cur === "gsrgive" ? "E" : null, null, "use");   // 843장
  if (me.jgs && me.jgs[8] && me.jgs[4] && me.jgs[6] > 0) A(`전기수 이야기 듣기 · ${me.jgs[4]} ${me.jgs[5]}대목` + (me.jgs[7] ? ` (조가비 ${me.jgs[7]})` : " (첫 대목 공짜)"), () => send({ t: "jgs_listen" }), GUIDE.cur === "jgslisten" ? "E" : null, null, "use");   // 842장
  if (me.bhg && me.bhg[1] >= 2 && me.bhg[2] && !me.bhg[4] && me.bhg[0] >= 50) A(me.bhg[3] ? "부항 뜨기 (이웃이 등에)" : "부항 뜨기 (혼자 종아리에)", () => send({ t: "bhg_cup" }), GUIDE.cur === "bhguse" ? "E" : null, null, "use");   // 841장
  if (me.shn && me.shn[0] === 2 && me.shn[1] && me.shn[3] && me.shn[5] && !me.shn[4]) A("볶은 콩 뿌리기 (해넘이 잡귀 쫓기)", () => send({ t: "shn_beans" }), GUIDE.cur === "shnbeans" ? "E" : null, null, "use");   // 840장
  if (me.snt && me.snt[1]) { if (me.snt[2]) A(`손톱 깎기 (돌날)`, () => send({ t: "snt_cut" }), GUIDE.cur === "sntcut" ? "E" : null, null, "use"); else A("손톱 물어뜯기", () => send({ t: "snt_bite" }), GUIDE.cur === "sntcut" ? "E" : null, null, "use"); }   // 839장
  if (me.snt && me.snt[3] && me.snt[4]) A(`깎은 손톱 불에 태우기 (${me.snt[3]})`, () => send({ t: "snt_burn" }), GUIDE.cur === "sntburn" ? "E" : null, null, "use");   // 839장
  if (me.gbk && me.gbk[0] === 0 && me.gbk[1] && inv["거북 탈"]) A("거북 탈 쓰고 거북놀이 열기", () => send({ t: "gbk_start" }), GUIDE.cur === "gbkplay" ? "E" : null, null, "use");   // 838장
  if (me.gmr && me.gmr[1] && !me.gmr[2]) { if (inv["소금"]) A(`거머리에 소금 뿌리기 (${me.gmr[0]}마리)`, () => send({ t: "gmr_salt" }), GUIDE.cur === "gmroff" ? "E" : null, null, "use"); A(`거머리 잡아떼기 (${me.gmr[0]}마리, 아프다)`, () => send({ t: "gmr_pull" }), GUIDE.cur === "gmroff" && !inv["소금"] ? "E" : null, null, "use"); }   // 837장
  if (me.ygn && me.ygn[1] && inv["요강"] && !me.ygn[2]) A("요강에 볼일 보기 (방 안에서)", () => send({ t: "ygn_use" }), GUIDE.cur === "ygnnight" ? "E" : null, null, "use");   // 836장
  if (S.pos && me.ygn && me.ygn[2] && (S.structs || []).some((st) => (st[1] === "두엄 더미" || st[1] === "뒷간") && dist(st[2], st[3], S.pos.x, S.pos.y) <= 3.3)) A("요강 비우기", () => send({ t: "ygn_empty" }), GUIDE.cur === "ygnempty" ? "E" : null, null, "use");   // 836장
  if (me.gnp && me.gnp[7]) { const g = me.gnp; if (g[2]) g[2].forEach((nm, i) => A(`간판 걸기: '${nm}'`, () => send({ t: "gnp_hang", i }), GUIDE.cur === "gnphang" && i === 0 ? "E" : null, null, "use")); if (g[3]) A(`손님 부르기: "골라 골라!"${g[1] ? "" : " (간판 없이)"}`, () => send({ t: "gnp_call" }), GUIDE.cur === "gnpcall" ? "E" : null, null, "use"); }   // 835장
  if (S.pos && me.sbk && me.sbk[0] != null) { const v = me.sbk, near = dist(v[0], v[1], S.pos.x, S.pos.y) <= ((S.balance || {})["sbk.reach"] ?? 3) - 0.3, at = { x: v[0], y: v[1] };
    if (near && !v[4] && inv["물 토기"]) A("수박 덩굴에 물 주기", () => send({ t: "sbk_water" }), GUIDE.cur === "sbkwater" ? "E" : null, at, "gather");
    if (near && v[3] >= 0 && !v[6]) A("수박 두드려 보기 (똑똑)", () => send({ t: "sbk_knock" }), GUIDE.cur === "sbkknock" ? "E" : null, at, "gather");
    if (near && v[3] >= 0) A(v[5] === 2 ? "수박 따기 (통통! 익었다)" : v[5] === 3 ? "수박 따기 (너무 익었다)" : "수박 따기", () => send({ t: "sbk_pick" }), GUIDE.cur === "sbkpick" ? "E" : null, at, "gather"); }   // 834장
  if (S.pos && inv["수박씨"] && !(me.sbk && me.sbk[0] != null)) { const hs = homeStruct(); if (hs && dist(hs[2], hs[3], S.pos.x, S.pos.y) <= ((S.balance || {})["sbk.home"] ?? 7) - 0.5) A("수박씨 심기 (집 곁 양지)", () => send({ t: "use", item: "수박씨" }), GUIDE.cur === "sbkplant" ? "E" : null, null, "use"); }   // 834장
  if (me.sbk && me.sbk[7]) A(`${inv["시원한 수박"] ? "시원한 수박" : "수박"} 쪼개 이웃과 나누기`, () => send({ t: "sbk_share" }), GUIDE.cur === "sbkshare" ? "E" : null, null, "use");   // 834장
  if (me.ssr && me.ssr[0] === null && inv["쌍륙판"]) A("쌍륙 한 판 두기 (이웃과 마주 앉아)", () => send({ t: "ssr_play" }), GUIDE.cur === "ssrplay" ? "E" : null, null, "use");   // 833장
  if (me.ssr && me.ssr[0] && me.ssr[4]) { const g = me.ssr; if (!g[3]) A(g[10] ? "쌍륙: 주사위 던지기" : "쌍륙: 주사위 던지기 (상대가 오는 중)", () => send({ t: "ssr_roll" }), GUIDE.cur === "ssrplay" && g[10] ? "E" : null, null, "use"); else g[5].forEach((o, k) => A(`쌍륙 ${o[1]}`, () => send({ t: "ssr_move", m: o[0] }), GUIDE.cur === "ssrplay" && k === 0 ? "E" : null, null, "use")); }   // 833장
  if (me.pari && me.pari[0] > 0 && inv["파리채"]) A(`파리채로 탁! (파리 ${me.pari[0]}마리)`, () => send({ t: "pari_swat" }), GUIDE.cur === "pariswat" ? "E" : null, null, "use");   // 832장
  if (me.gmy && me.gmy[0] === null) A(`경매 열기 (${me.gmy[2]})`, () => send({ t: "gmy_open", item: me.gmy[2] }), GUIDE.cur === "gmyopen" ? "E" : null, null, "use");   // 831장
  if (me.gmy && me.gmy[0] && !me.gmy[4] && !me.gmy[5]) { const nx = me.gmy[1] + (me.gmy[2] ? 1 : 0); if ((inv["조가비"] || 0) >= nx) A(`경매 값 부르기: ${me.gmy[0]} 조가비 ${nx}`, () => send({ t: "gmy_bid" }), null, null, "use"); }   // 831장
  if (me.cjg && !me.cjg[2]) A("청진기를 땅에 대고 듣기 (큰 짐승 발소리)", () => send({ t: "cjg_ground" }), GUIDE.cur === "cjgground" ? "E" : null, null, "use");   // 829장
  if (me.gwj && inv["귀이개"] && me.gwj[0] >= ((S.balance || {})["gwj.low"] ?? 15)) A(`귀이개로 귀 파기 (귀지 ${me.gwj[0]})`, () => send({ t: "gwj_dig" }), GUIDE.cur === "gwjdig" ? "E" : null, null, "use");   // 828장
  if (S.pos && me.jdl && me.jdl[1] && !me.jdl[1][2] && dist(me.jdl[1][0], me.jdl[1][1], S.pos.x, S.pos.y) <= ((S.balance || {})["jdl.reach"] ?? 3) - 0.2) { A("종달새 둥지 그대로 두기 (말뚝)", () => send({ t: "jdl_leave" }), GUIDE.cur === "jdlnest" ? "E" : null, null, "use"); A("종달새 알 가져가기", () => send({ t: "jdl_take" }), null, null, "gather"); }   // 827장
  if (me.jcg && me.jcg[0] && me.jcg[1] >= 1 && !me.jcg[2] && inv["꿀"]) A("꿀 한 숟갈 (꽃가루 재채기 달래기)", () => send({ t: "use", item: "꿀" }), GUIDE.cur === "jcghoney" ? "E" : null, null, "use");   // 826장
  if (me.csm && S.pos) { const c = me.csm, nut = ["도토리", "잣", "호두", "밤", "해바라기씨"].find((n) => inv[n]); if (nut && !c[4]) { if (c[2]) A(`어깨 위 청설모 먹이 주기 (${nut})`, () => send({ t: "csm_feed" }), GUIDE.cur === "csmpet" ? "E" : null, null, "use"); else if (c[0] && dist(c[0][0], c[0][1], S.pos.x, S.pos.y) <= ((S.balance || {})["csm.reach"] ?? 3) - 0.2) A(`청설모에게 ${nut} 내밀기 (정 ${c[1]})`, () => send({ t: "csm_feed" }), GUIDE.cur === "csmfeed" ? "E" : null, null, "use"); } }   // 825장
  if (me.mjm && me.mjm[0]) { if (me.mjm[3]) A("햇볕에 발 말리기 (무좀)", () => send({ t: "mjm_sun" }), GUIDE.cur === "mjmcure" ? "E" : null, null, "use"); if (inv["소금"] && inv["물 토기"]) A("소금물에 발 담그기 (무좀)", () => send({ t: "mjm_soak" }), GUIDE.cur === "mjmcure" && !me.mjm[3] ? "E" : null, null, "use"); }   // 823장
  if (S.pos && me.egr && !me.egr[1]) { const fl = (S.balance || {})["egr.flee"] ?? 5, wr = (S.balance || {})["egr.watch"] ?? 14, e = me.egr[0].find((e) => !e[3] && dist(e[1], e[2], S.pos.x, S.pos.y) > fl + 0.3 && dist(e[1], e[2], S.pos.x, S.pos.y) <= wr - 0.5); if (e) A("백로 바라보기 (멀찍이 가만히)", () => send({ t: "egr_watch", id: e[0] }), GUIDE.cur === "egrwatch" ? "E" : null, null, "use"); }   // 822장
  if (S.pos && me.sse && me.sse[0] != null) { const v = me.sse, near = dist(v[0], v[1], S.pos.x, S.pos.y) <= ((S.balance || {})["sse.reach"] ?? 3.5) - 0.3, at = { x: v[0], y: v[1] };
    if (near && !v[4] && inv["물 토기"]) A("수세미 덩굴에 물 주기", () => send({ t: "sse_water" }), GUIDE.cur === "ssewater" ? "E" : null, at, "gather");
    if (near && v[3] > 0) A(v[5] ? "수세미 따기 (늙은 수세미)" : "수세미 따기 (풋수세미)", () => send({ t: "sse_pick" }), GUIDE.cur === "ssepick" ? "E" : null, at, "gather"); }   // 821장
  if (S.pos && inv["수세미씨"] && !(me.sse && me.sse[0] != null)) { const hs = homeStruct(); if (hs && dist(hs[2], hs[3], S.pos.x, S.pos.y) <= ((S.balance || {})["sse.home"] ?? 6) - 0.5) A("수세미씨 심기 (집 벽 밑)", () => send({ t: "use", item: "수세미씨" }), GUIDE.cur === "sseplant" ? "E" : null, null, "use"); }
  if (inv["수세미"] && me.washWater && !(me.clean > 1800)) A("수세미로 때 밀기", () => send({ t: "use", item: "수세미" }), GUIDE.cur === "ssescrub" ? "E" : null, null, "gather");   // 821장
  if (me.gyg) { const g = me.gyg, PN = ["아리랑", "도라지 타령", "뱃노래", "가야금 산조"]; if (!g[0]) A("가야금 줄 고르기 (안족 옮기기)", () => send({ t: "gyg_tune" }), GUIDE.cur === "gygtune" ? "E" : null, null, "use");
    if (!g[5]) g[2].slice().reverse().forEach((i, k) => A(`가야금 타기: ${PN[i]}`, () => send({ t: "gyg_play", i }), GUIDE.cur === "gygplay" && k === 0 ? "E" : null, null, "use")); }   // 820장
  if (me.mlm && me.mlm[0] && inv["매실청"]) A("매실청 한 모금 (멀미 가라앉히기)", () => send({ t: "use", item: "매실청" }), GUIDE.cur === "mlmrest" ? "E" : null, null, "use");   // 819장
  if (me.chi && !me.chi[2] && (me.chi[1] > 0 || GUIDE.cur === "chibrush") && (inv["소금"] || inv["버들가지"])) A(inv["소금"] ? "이 닦기 (소금)" : "이 닦기 (버들가지)", () => send({ t: "chi_brush" }), GUIDE.cur === "chibrush" ? "E" : null, null, "use");   // 818장
  if (me.chi && me.chi[0] && inv["실"] && S.pos && S.structs.some((s) => s[4] === me.id && recipes[s[1]] && recipes[s[1]].home && dist(s[2], s[3], S.pos.x, S.pos.y) <= ((S.balance || {})["chi.reach"] ?? 5) - 0.3)) A("이 뽑기 (실을 문고리에)", () => send({ t: "chi_pull" }), GUIDE.cur === "chipull" ? "E" : null, null, "use");   // 818장
  if (me.ttd && me.ttd[0] && inv["메밀가루"]) A("땀띠에 메밀가루 뿌리기", () => send({ t: "ttd_powder" }), GUIDE.cur === "ttdcure" ? "E" : null, null, "use");   // 817장
  if (S.pos && me.hodu) { const R_ = ((S.balance || {})["hodu.reach"] ?? 3.5) - 0.3, t = me.hodu[0].find((t) => !t[3] && dist(t[1], t[2], S.pos.x, S.pos.y) <= R_); if (t) A(inv["장대"] ? "호두 털기 (장대)" : "호두 털기 (낮은 가지)", () => send({ t: "hodu_shake", id: t[0] }), GUIDE.cur === "hodushake" ? "E" : null, { x: t[1], y: t[2], kind: "spot" }, "gather");
    if (me.hodu[1] || (inv["호두"] || 0) >= 2) A(me.hodu[1] ? "호두 굴리기 멈추기" : "호두 두 알 굴리기 (딸깍딸깍)", () => send({ t: "hodu_roll" }), GUIDE.cur === "hoduroll" ? "E" : null, null, "use"); }   // 816장
  if (S.pos && me.msil && me.msil[2] && dist(me.msil[0], me.msil[1], S.pos.x, S.pos.y) <= ((S.balance || {})["msil.reach"] ?? 4) - 0.3) A("매실 따기", () => send({ t: "msil_pick" }), GUIDE.cur === "msilpick" ? "E" : null, { x: me.msil[0], y: me.msil[1], kind: "spot" }, "gather");   // 815장
  if (S.pos && me.sng) { const R_ = ((S.balance || {})["sng.reach"] ?? 2.5) - 0.2, sp = me.sng.find((s) => s[3] && dist(s[1], s[2], S.pos.x, S.pos.y) <= R_); if (sp) A("송이 따기 (솔가리 헤치기)", () => send({ t: "sng_pick", id: sp[0] }), GUIDE.cur === "sngpick" ? "E" : null, { x: sp[1], y: sp[2], kind: "spot" }, "gather"); }   // 814장
  if (S.pos && me.nky) { const b = S.balance || {}, R_ = (b["nky.reach"] ?? 3) - 0.3, pl = S.structs.find((s) => s[1] === "낙엽 더미" && dist(s[2], s[3], S.pos.x, S.pos.y) <= R_), n = pl ? ((pl[5] || {})["낙엽"] || 0) : 0, full = b["nky.full"] ?? 16;   // 813장
    if (me.nky[0] && n < (b["nky.max"] ?? 30)) A(pl ? `낙엽 그러모으기 (${n}/${full})` : "낙엽 그러모으기", () => send({ t: "nky_rake" }), GUIDE.cur === "nkyjump" && n < full ? "E" : null, null, "gather");
    if (pl && n >= full) A("낙엽 더미에 풍덩 뛰어들기", () => send({ t: "nky_jump", id: pl[0] }), GUIDE.cur === "nkyjump" ? "E" : null, { x: pl[2], y: pl[3], kind: "struct" }, "use");
    if (pl && n >= (b["nky.burn"] ?? 8)) A(inv["고구마"] ? "낙엽 태우기 (고구마 묻어 굽기)" : "낙엽 태우기", () => send({ t: "nky_burn", id: pl[0] }), GUIDE.cur === "nkyburn" ? "E" : null, { x: pl[2], y: pl[3], kind: "struct" }, "use"); }
  if (me.jne && me.jne[0]) A((inv["나뭇가지"] || 0) >= 2 ? "지네 잡기 (나뭇가지 젓가락)" : "지네 잡기 (맨손으로!)", () => send({ t: "jne_catch" }), GUIDE.cur === "jnecatch" ? "E" : null, null, "use");   // 812장
  if (me.jne && me.jne[3] && inv["된장"]) A("물린 데 된장 바르기", () => send({ t: "jne_cure" }), GUIDE.cur === "jnecure" ? "E" : null, null, "use");   // 812장
  if (S.pos && me.snh && !me.snh[2]) { const R_ = ((S.balance || {})["snh.reach"] ?? 3.5) - 0.3, st = S.structs.find((s) => s[1] === "서낭당" && dist(s[2], s[3], S.pos.x, S.pos.y) <= R_); if (st) A(inv["돌"] ? "서낭당에 돌 얹고 빌기" : "서낭당에 빌기 (돌 하나가 있어야)", () => send({ t: "snh_pray", id: st[0] }), GUIDE.cur === "snhpray" ? "E" : null, { x: st[2], y: st[3], kind: "struct" }, "use"); }   // 811장
  if (S.pos && me.ojm) { const R_ = ((S.balance || {})["ojm.reach"] ?? 3.5) - 0.3, st = me.ojm.find((s) => dist(s[1], s[2], S.pos.x, S.pos.y) <= R_), herb = inv["쑥"] || inv["창포"]; if (st && (st[3] || (herb && !st[4]))) A(st[3] ? (herb && !st[4] ? "옷좀 털고 쑥 넣어 두기" : "옷좀 털어 내기") : "옷 사이에 쑥 넣어 두기 (옷좀 막이)", () => send({ t: "ojm_guard", id: st[0] }), GUIDE.cur === "ojmshoo" ? "E" : null, { x: st[1], y: st[2], kind: "struct" }, "use"); }   // 810장
  if (me.ech && me.ech[0]) A("어치 소리 쪽 살피기", () => send({ t: "ech_look" }), GUIDE.cur === "echlook" ? "E" : null, null, "use");   // 809장
  if (me.srd && (me.srd[0] || me.srd[1])) A(me.srd[0] ? "소 등에서 내리기" : `소 등에 올라타기${me.srd[2] ? " (피리 불며)" : ""}`, () => send({ t: "srd_ride" }), GUIDE.cur === "srdride" ? "E" : null, null, "use");   // 807장
  if (me.dnk && !me.dnk[1]) A(`당나귀 먹이기 (마른풀 ${me.dnk[3]})`, (inv["마른풀"] || 0) >= me.dnk[3] ? () => send({ t: "dnk_feed" }) : null, GUIDE.cur === "dnkfeed" ? "E" : null, null, "none");   // 801장
  if (me.dnk && me.dnk[2]) A("고집부리는 당나귀 달래기 (한 줌)", inv["열매"] || inv["마른풀"] ? () => send({ t: "dnk_coax" }) : null, GUIDE.cur === "dnkcoax" ? "E" : null, null, "none");   // 801장
  if (me.cow && !me.cow[1]) { const need = me.cow[3] ?? (S.balance || {})["cow.feed"] ?? 3, mash = (inv["쇠죽"] || 0) > 0, ok = mash || (inv["마른풀"] || 0) >= need; A(`${me.cow[0] === 1 ? "송아지" : "소"} 여물 주기 (${mash ? "쇠죽 1" : "마른풀 " + need})`, ok ? () => send({ t: "cow_feed" }) : null, (GUIDE.cur === "cowfeed" || GUIDE.cur === "sjkcook") && ok ? "E" : null, null, "none"); }   // 784장, 794장 쇠죽   // 784장
  if (me.pgu && me.pgu[1]) A("풍구 돌려 바람 쐬기", () => send({ t: "pgu_cool", id: me.pgu[0] }), null, null, "none");   // 783장
  if (me.ssm && !me.ssm[0] && inv["소"]) A(`소싸움 나가기 (우리 소 힘 ${me.ssm[1]})`, me.cil ? null : () => send({ t: "ssm_fight" }), GUIDE.cur === "ssmfight" ? "E" : null, null, "use");   // 799장
  if (me.cil) A(`약초 달여 앓는 소 먹이기${inv["쇠죽"] ? " (쇠죽에 타서)" : ""}`, me.cil[1] ? () => send({ t: "cil_cure" }) : null, "E", null, "heal");   // 797장 소 앓이
  if (me.bij && !me.bij[1] && !me.bij[2]) A(`백일장 시 짓기 (시제: ${me.bij[0]})`, inv["붓"] && inv["먹"] && inv["한지"] ? () => send({ t: "bij_write" }) : null, GUIDE.cur === "bijwrite" ? "E" : null, null, "use");   // 796장
  if (me.wnn && !me.wnn[0] && me.wnn[1]) A("소 목에 워낭 달기", () => send({ t: "wnn_hang" }), GUIDE.cur === "wnnhang" ? "E" : null, null, "use");   // 792장
  if (me.ktr && !me.ktr[0] && me.ktr[1]) A("소에게 코뚜레 꿰기", () => send({ t: "ktr_fit" }), GUIDE.cur === "ktrfit" ? "E" : null, null, "use");   // 791장
  if (me.kpi) {   // 790장 코피
    if (me.kpi[2]) A("쑥 잎 비벼 코피 막기", () => send({ t: "kpi_plug" }), "E", null, "heal");
    if (!me.kpi[1]) A("고개 숙이고 콧등 누르기", () => send({ t: "kpi_press" }), me.kpi[2] ? null : "E", null, "heal");
    if (me.kpi[1]) A("콧등을 꾹 누르고 가만히 서 있다 (걸으면 다시 흐른다)", null, null, null, "none");   /* 재미 시험: 새 세계 28일째 누르는 동안 남은 단추가 '고개 젖히기'뿐이라 누르기↔젖히기 5번씩 (멎을 만하면 젖혀 배 47→27, 체력 100→85) */
    else A("고개 젖히기", () => send({ t: "kpi_tilt" }), null, null, "heal"); }
  if (inv["약식"] > 0 && S.pos && S.wx && S.wx.daebo) { const r = (S.balance || {})["yks.reach"] ?? 4, f = (S.structs || []).find((s) => (s[1] === "밭" || s[1] === "논") && s[4] === me.id && dist(s[2], s[3], S.pos.x, S.pos.y) <= r && !(me.yks && me.yks[0].includes(s[0])));   // 789장
    if (f) A("밭머리에 약식 놓아 까마귀 밥 주기", () => send({ t: "yks_offer", id: f[0] }), "E", null, "give"); }
  if (inv["콩국수"] > 0 && (GUIDE.cur === "kgseat" || (me.heat || 0) > 50 || me.hunger < 50)) A(inv["얼음덩이"] ? "얼음 띄운 콩국수 먹기" : "콩국수 먹기", () => send({ t: "use", item: "콩국수" }), GUIDE.cur === "kgseat" ? "E" : null, null, "eat");   // 788장
  if (inv["수정과"] > 0 && S.pos) { const r = (S.balance || {})["sjg.reach"] ?? 3.5, q = curPeople().filter((q) => q[0] !== me.id && dist(q[1], q[2], S.pos.x, S.pos.y) <= r).sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0];   // 787장
    if (q) A(`${q[5] || "이웃"}에게 수정과 대접`, () => send({ t: "sjg_serve", id: q[0] }), GUIDE.cur === "sjgserve" ? "E" : null, null, "give");
    if (me.che) A("수정과 마셔 체 내리기", () => send({ t: "use", item: "수정과" }), "E", null, "eat"); }
  if (inv["비빔밥"] && (GUIDE.cur === "bbmeat" || me.hunger < 60)) { const n = S.pos ? curPeople().filter((q) => q[0] !== me.id && dist(q[1], q[2], S.pos.x, S.pos.y) <= ((S.balance || {})["bbm.reach"] ?? 4)).length : 0;   // 780장
    const near = n > 0 || !S.pos || curPeople().some((q) => q[0] !== me.id && dist(q[1], q[2], S.pos.x, S.pos.y) < 120);
    A(n > 0 ? `양푼 비빔밥 나눠 먹기 (곁 ${n}명)` : "비빔밥 먹기", () => send({ t: "use", item: "비빔밥" }), GUIDE.cur === "bbmeat" && (n > 0 || !near) ? "E" : null, null, "eat"); }
  if (me.gcu && me.gcu.pk) A("고추 따기", () => send({ t: "gcu_pick" }), "E", null, "none");   // 779장
  if (me.gcu && me.gcu.pl) A("고추 심기", () => { const sp = me.gcu.sp, near = sp && S.pos && Math.hypot(sp[0] - S.pos.x, sp[1] - S.pos.y) <= 3; send(near ? { t: "gcu_plant", x: sp[0], y: sp[1] } : { t: "gcu_plant" }); }, "E", null, "none");   // 779장
  if (me.tjb && me.tjb[0]) A("토정비결 보기", () => send({ t: "tjb_ask" }), GUIDE.cur === "tjbask" ? "E" : null, null, "none");   // 778장
  if (me.nbg && me.nbg[1]) A("소금물로 눈 씻기", () => send({ t: "nbg_wash" }), GUIDE.cur === "nbgwash" ? "E" : null, null, "none");   // 777장
  if (me.bto && me.bto[2]) A("복토 뜨기", () => send({ t: "bto_take" }), GUIDE.cur === "btotake" ? "E" : null, null, "none");   // 776장
  if (me.bto && me.bto[6]) A("부뚜막에 복토 바르기", () => send({ t: "bto_put" }), GUIDE.cur === "btoput" ? "E" : null, null, "none");
  if (me.dbs && me.dbs[2]) A("동박새 먹이 걸기", () => send({ t: "dbs_feed" }), GUIDE.cur === "dbsfeed" ? "E" : null, null, "none");   // 775장
  if (me.jwg && me.jwg[2]) A("정화수 올리기", () => send({ t: "jwg_offer" }), GUIDE.cur === "jwgoffer" ? "E" : null, null, "none");   // 773장
  if (me.yal && me.yal[5]) A("용알 뜨기", () => send({ t: "yal_scoop", id: me.yal[2] }), "E", null, "none");   // 772장
  if ((me.inv || {})["용알 물"]) A("용알 물 마시기", () => send({ t: "use", item: "용알 물" }), null, null, "none");   // 772장
  if (me.ygg && me.ygg[1]) A("체 걸기", () => send({ t: "ygg_hang" }), "E", null, "none");   // 771장
  if (me.cho && me.cho[3]) A("초 앉히기", () => send({ t: "cho_set" }), "E", null, "none");   // 769장
  if (me.cho && me.cho[2]) A("초에게 말 걸기", () => send({ t: "cho_talk" }), null, null, "none");   // 769장
  if (me.cho && me.cho[1] && S.pos && Math.hypot(me.cho[4] - S.pos.x, me.cho[5] - S.pos.y) <= 3.5) A("초 뜨기", () => send({ t: "cho_take" }), null, null, "none");   // 769장
  if ((me.inv || {})["식초"] && ((me.fatigue || 0) >= 30 || (S.wx && S.wx.season === "여름" && (me.warmth || 0) > 85))) A("식초 물 마시기", () => send({ t: "use", item: "식초" }), null, null, "none");   // 769장
  if (me.jpk && me.jpk.s && me.jpk.s[2]) A("접시꽃 씨 받기", () => send({ t: "jpk_take" }), "E", null, "none");   // 768장
  if (me.jpk && me.jpk.pl) A("접시꽃 심기", () => { const sp = me.jpk.sp, near = sp && S.pos && Math.hypot(sp[0] - S.pos.x, sp[1] - S.pos.y) <= 3; send(near ? { t: "jpk_plant", x: sp[0], y: sp[1] } : { t: "jpk_plant" }); }, "E", null, "none");   // 768장
  if (me.mnp && me.mnp[1]) A("문패 달기", () => send({ t: "mnp_hang" }), "E", null, "none");   // 767장
  if (me.ssh && me.ssh.s && me.ssh.s[2]) A("상사화 알뿌리 캐기", () => send({ t: "ssh_dig" }), "E", null, "none");   // 766장
  if (me.ssh && me.ssh.pl) A("상사화 심기", () => { const sp = me.ssh.sp, near = sp && S.pos && Math.hypot(sp[0] - S.pos.x, sp[1] - S.pos.y) <= 3; send(near ? { t: "ssh_plant", x: sp[0], y: sp[1] } : { t: "ssh_plant" }); }, "E", null, "none");   // 766장
  if (me.ggj && me.ggj[2]) A("구기자 따기", () => send({ t: "ggj_pick" }), "E", null, "none");   // 765장
  if (me.bkt && me.bkt.s && me.bkt.s[2]) A("분꽃 씨 받기", () => send({ t: "bkt_seed" }), "E", null, "none");   // 764장
  if (me.bkt && me.bkt.pl) A("분꽃 심기", () => { const sp = me.bkt.sp, near = sp && S.pos && Math.hypot(sp[0] - S.pos.x, sp[1] - S.pos.y) <= 3; send(near ? { t: "bkt_plant", x: sp[0], y: sp[1] } : { t: "bkt_plant" }); }, "E", null, "none");   // 764장
  if (me.dbk && me.dbk[2]) A(me.dbk[3] === 2 ? "동백꽃 줍기" : "동백 열매 따기", () => send({ t: "dbk_pick" }), "E", null, "none");   // 763장
  if (S.pos && (me.inv || {})["동백기름"] && !(me.dbk && me.dbk[4])) A("머리에 동백기름 바르기", () => send({ t: "use", item: "동백기름" }), null, null, "none");   // 763장
  if (me.gnr && me.gnr.s && me.gnr.s[2]) A("개나리 가지 꺾기", () => send({ t: "gnr_cut" }), "E", null, "none");   // 762장
  if (me.gnr && me.gnr.pl) A("개나리 꺾꽂이", () => { const sp = me.gnr.sp, near = sp && S.pos && Math.hypot(sp[0] - S.pos.x, sp[1] - S.pos.y) <= 3; send(near ? { t: "gnr_plant", x: sp[0], y: sp[1] } : { t: "gnr_plant" }); }, "E", null, "none");   // 762장
  if (me.ayk && me.ayk[2]) A("아욱 베기", () => send({ t: "ayk_cut" }), "E", null, "none");   // 760장
  if (me.uey && me.uey[2] && (inv["돌괭이"] || 0) > 0) A("우엉 캐기", () => send({ t: "uey_dig" }), "E", null, "none");   // 752장
  if (me.bdc && me.bdc[0]) A("버들치 넣기", () => send({ t: "bdc_put", id: me.bdc[0] }), "E", null, "none");   // 751장
  else if (me.bdc && me.bdc[3] && me.bdc[1] > 0 && (inv["소쿠리"] || 0) > 0 && ((inv["토기"] || 0) > 0 || (inv["물 토기"] || 0) > 0)) A(`버들치 뜨기 (${me.bdc[1]})`, () => send({ t: "bdc_catch" }), null, null, "none");   // 751장
  if (me.jdw && me.jdw[0]) A("둥우리 깔기", () => send({ t: "jdw_put", id: me.jdw[0] }), "E", null, "none");   // 750장
  if (me.gdb && me.gdb[0] && me.gdb[1] === 0 && (inv["고들빼기"] || 0) > 0) A("고들빼기 우리기", () => send({ t: "gdb_soak" }), "E", null, "none");   // 748장
  if (me.gdb && me.gdb[0] && me.gdb[1] >= 2) A("우린 고들빼기 건지기", () => send({ t: "gdb_take" }), "E", null, "none");   // 748장
  if (me.tks && me.tks[0]) A("딱새 둥지 터 걸기", () => send({ t: "tks_hang", id: me.tks[0] }), "E", null, "none");   // 747장
  if (me.srr && me.srr[0]) A("써레질 (논 고르기)", () => send({ t: "srr_harrow", id: me.srr[0] }), "E", null, "none");   // 746장
  if (me.bks && me.bks[1] && (inv["박새 둥지상자"] || 0) > 0) A("둥지상자 걸기", () => send({ t: "bks_hang" }), "E", null, "none");   // 745장
  if (me.kgj && me.kgj[0] >= 0) { A(`돌 도로 덮어 주기 (${me.kgj[0]}초)`, () => send({ t: "kgj_back" }), "E", null, "none"); A("꺽지알 털어 가기", () => send({ t: "kgj_take" }), null, null, "none"); }   // 744장
  if (me.gkb && me.gkb[1]) { const q = me.gkb[0].find((r) => r[0] === me.gkb[1]); if (q && q[3] > 21) A("개구리밥 건지기", () => send({ t: "gkb_scoop", id: me.gkb[1] }), "E", null, "none"); }   // 742장
  if (me.gkb && me.gkb[2] && (inv["개구리밥"] || 0) >= 3) A("개구리밥 거름 묻기", () => send({ t: "gkb_spread", id: me.gkb[2] }), "E", null, "none");   // 742장
  if (me.sby && me.sby[1] && me.sby[0].length && (inv["소쿠리"] || 0) > 0) A("소쿠리로 새뱅이 뜨기", () => send({ t: "sby_scoop" }), "E", null, "none");   // 741장
  if (me.jcp && me.jcp[0]) A(me.jcp[1] >= 2 ? "발로 모래 비비기 (여긴 다 비볐다)" : "발로 모래 비비기 (재첩)", () => send({ t: "jcp_rub" }), "E", null, "none");   // 739장
  if (me.mjr && me.mjr[1]) A(`물자라 놓아주기 (알 마르기 ${me.mjr[0]}초 전)`, () => send({ t: "mjr_free" }), "E", null, "none");   // 738장
  if (me.gmc && S.pos) { const k = me.gmc.find((e) => dist(e[1], e[2], S.pos.x, S.pos.y) <= ((S.balance || {})["gmc.reach"] ?? 3) - 0.1); if (k) { if (k[3]) A("지금! 가물치 잡기", () => send({ t: "gmc_catch", id: k[0] }), "E", null, "none"); else A(`가물치 잡기 (가라앉음 · ${Math.ceil(k[4])}초 뒤 떠오름)`, () => send({ t: "gmc_catch", id: k[0] }), null, null, "none"); } }   // 736장
  if (me.ipb && S.pos) { const m = me.ipb, d = dist(m[0], m[1], S.pos.x, S.pos.y); if (m[2] >= 0 && !m[3] && d <= ((S.balance || {})["ipb.look"] ?? 10) - 0.2) A("이팝꽃 보기", () => send({ t: "ipb_look" }), "E", null, "none"); else if (S.wx && S.wx.season === "봄" && !m[4] && (inv["물 토기"] || 0) > 0 && d <= ((S.balance || {})["ipb.reach"] ?? 3) - 0.1) A("이팝나무에 물 주기", () => send({ t: "ipb_water" }), "E", null, "none"); }   // 734장
  if (me.bgg && S.pos && me.bgg[1]) { const k = me.bgg[0].find((e) => { const o = curPeople().find((q) => q[0] === e[0]); return o && dist(o[1], o[2], S.pos.x, S.pos.y) <= ((S.balance || {})["bgg.reach"] ?? 3) - 0.1; }); if (k) A(`먹을 것 나눠 주기 (${me.bgg[1]})`, () => send({ t: "bgg_give", id: k[0] }), "E", null, "none"); }   // 733장
  if (me.mjn && S.pos && (inv["소쿠리"] || 0) > 0) { const k = me.mjn.find((e) => e[3] && dist(e[1], e[2], S.pos.x, S.pos.y) <= ((S.balance || {})["mjn.r"] ?? 4) - 0.1); if (k) A("물장군 뜨기 (소쿠리)", () => send({ t: "mjn_catch", id: k[0] }), "E", null, "none"); }   // 732장
  if (me.hgj && S.pos && dist(me.hgj[0], me.hgj[1], S.pos.x, S.pos.y) <= ((S.balance || {})["hgj.r"] ?? 5) - 0.1) { const k = me.hgj; if (k[2] > 0 && k[3] >= 1) A(`호박고지 걷기 (${k[2] * ((S.balance || {})["hgj.per"] ?? 4)}줌)`, () => send({ t: "hgj_take" }), GUIDE.cur === "hgjdry" ? "E" : null, null, "none"); else if ((inv["호박"] || 0) > 0 && (inv["돌날"] || 0) > 0 && k[2] < ((S.balance || {})["hgj.max"] ?? 3)) A("호박고지 널기 (호박 깎기)", () => send({ t: "hgj_lay" }), GUIDE.cur === "hgjdry" && k[2] <= 0 ? "E" : null, null, "none"); }   // 731장
  if (me.msn && S.pos && me.msn[0] >= 0 && me.msn[3] > 0 && dist(me.msn[1], me.msn[2], S.pos.x, S.pos.y) <= ((S.balance || {})["msn.reach"] ?? 3) - 0.1) A("나이떡 건네기 (머슴날)", () => send({ t: "msn_feed", id: me.msn[0] }), GUIDE.cur === "msnfeed" ? "E" : null, null, "none");   // 730장
  if (me.iny && me.iny[1]) A("잉어 놓아주기 (은혜를 갚는다)", () => send({ t: "iny_free" }), GUIDE.cur === "inyfree" ? "E" : null, null, "none");   // 729장
  if (me.idg && S.pos && !me.idg[3] && me.idg[4] && dist(me.idg[1], me.idg[2], S.pos.x, S.pos.y) <= ((S.balance || {})["idg.reach"] ?? 3) - 0.1) A(`치계미 올리기 (${me.idg[4]})`, () => send({ t: "idg_offer" }), GUIDE.cur === "idgoffer" ? "E" : null, null, "none");   // 728장
  if (me.gry && S.pos && !me.gry[2] && dist(me.gry[0], me.gry[1], S.pos.x, S.pos.y) <= ((S.balance || {})["gry.r"] ?? 4) - 0.1) {
    if ((inv["알"] || 0) + (inv["막걸리"] || 0) > 0) A(`업구렁이 모시기 (${(inv["알"] || 0) > 0 ? "알" : "막걸리"} 바치기)`, () => send({ t: "gry_offer" }), GUIDE.cur === "gryoffer" ? "E" : null, null, "none");
    if (GUIDE.cur !== "gryoffer" && ((inv["돌창"] || 0) + (inv["돌도끼"] || 0) + (inv["구리 도끼"] || 0)) > 0) A("구렁이 잡기 (업이 나간다)", () => send({ t: "gry_kill" }), null, null, "none"); }   // 727장
  if (me.nrg && S.pos && dist(me.nrg[0], me.nrg[1], S.pos.x, S.pos.y) <= ((S.balance || {})["nrg.r"] ?? 5) - 0.1) { const k = me.nrg, ash = (S.balance || {})["nrg.ash"] ?? 2;
    if (k[2] > 0 && (inv["재"] || 0) >= ash) A(`노래기 쫓기 (재 ${ash}줌 뿌리기)`, () => send({ t: "nrg_ash" }), GUIDE.cur === "nrgash" ? "E" : null, null, "none");
    if (k[4] && !k[3] && ((inv["붓"] || 0) + (inv["황모붓"] || 0)) > 0 && (inv["한지"] || 0) > 0 && (inv["먹"] || 0) > 0) A("향랑각시 부적 거꾸로 붙이기", () => send({ t: "nrg_charm" }), null, null, "none"); }   // 726장
  if (me.cso && S.pos && (me.cso[2] === 0 || me.cso[2] === 2) && dist(me.cso[0], me.cso[1], S.pos.x, S.pos.y) <= ((S.balance || {})["cso.r"] ?? 5) - 0.1) A(me.cso[2] === 0 ? "포쇄: 옷가지 널기" : "포쇄: 걷어 들이기", () => send({ t: me.cso[2] === 0 ? "cso_lay" : "cso_take" }), null, null, "none");   // 725장
  if (me.hbs && S.pos && dist(me.hbs[0], me.hbs[1], S.pos.x, S.pos.y) <= ((S.balance || {})["hbs.see"] ?? 12) - 0.1) A("호반새 바라보기", () => send({ t: "hbs_look" }), null, null, "none");   // 724장
  if (me.mtd && S.pos && !me.mtd[4] && dist(me.mtd[0], me.mtd[1], S.pos.x, S.pos.y) <= ((S.balance || {})["mtd.find_r"] ?? 2.5) - 0.05) { if (!me.mtd[3]) A("자갈밭 살피기", () => send({ t: "mtd_find" }), null, null, "none"); else A("물떼새 알 줍기 (어미가 운다)", () => send({ t: "mtd_take" }), null, null, "none"); }   // 723장
  if (me.gwu && S.pos && dist(me.gwu[0], me.gwu[1], S.pos.x, S.pos.y) <= ((S.balance || {})["gwu.r"] ?? 3.5) - 0.1) { const k = me.gwu; if (k[2] === 0 && k[3] && k[4]) A("물독에 볍씨 담그기", () => send({ t: "gwu_soak" }), null, null, "none"); if (k[2] >= 2) A("불린 볍씨 건지기", () => send({ t: "gwu_take" }), null, null, "none"); }   // 721장
  if (me.gch && S.pos && !me.gch[2] && me.gch[3] >= ((S.balance || {})["gch.clay"] ?? 2) && dist(me.gch[0], me.gch[1], S.pos.x, S.pos.y) <= ((S.balance || {})["gch.r"] ?? 5) - 0.1) A("경칩 흙벽 바르기", () => send({ t: "gch_plaster" }), null, null, "none");   // 720장
  if (me.ydu && S.pos && !me.ydu[0] && Math.abs(S.pos.x - riverX(S.pos.y)) - riverW(S.pos.y) / 2 <= ((S.balance || {})["ydu.bank"] ?? 3) - 0.1) A("유두 머리 감기", () => send({ t: "ydu_wash" }), null, null, "none");   // 719장
  if (me.hns && S.pos && me.hns[0] != null && dist(me.hns[0], me.hns[1], S.pos.x, S.pos.y) <= ((S.balance || {})["hns.reach"] ?? 2.2) - 0.05) A("하늘소 잡기", () => send({ t: "hns_catch" }), null, null, "none");   // 718장
  if (me.gnc && S.pos && dist(me.gnc[4], me.gnc[5], S.pos.x, S.pos.y) <= ((S.balance || {})["gnc.fire"] ?? 3.5) - 0.05) { if (me.gnc[0] < 0) A("강냉이 튀기기", () => send({ t: "gnc_start" }), null, null, "none"); else A("강냉이 내리기", () => send({ t: "gnc_take" }), null, null, "none"); }   // 717장
  if (me.sbm && S.pos) { const rr = ((S.balance || {})["sbm.r"] ?? 4) - 0.1; const f = me.sbm[0].find((q) => dist(q[1], q[2], S.pos.x, S.pos.y) <= rr); if (f) A("고랑의 쇠비름 걷기", () => send({ t: "sbm_gather", id: f[0] }), null, null, "none"); }   // 716장
  if (me.dnm && S.pos) { const k = me.dnm, B2 = S.balance || {}; if (k[0] != null && k[2] && !k[3] && dist(k[0], k[1], S.pos.x, S.pos.y) <= (B2["dnm.reach"] ?? 3) - 0.05) A("돌나물 뜯기", () => send({ t: "dnm_pick" }), null, null, "none"); if (k[4] && dist(k[4][0], k[4][1], S.pos.x, S.pos.y) <= (B2["dnm.home_r"] ?? 5) - 0.1) { if (!k[5] && S.wx && S.wx.season === "봄" && (me.inv["돌나물"] || 0) >= (B2["dnm.cut"] ?? 2) && me.inv["돌"]) A("집 곁 돌 틈에 돌나물 꽂기", () => send({ t: "dnm_plant" }), null, null, "none"); if (k[5] === 2 && k[2]) A("집 곁 돌나물 뜯기", () => send({ t: "dnm_home" }), null, null, "none"); } }   // 715장
  if (me.nrj && S.pos) { const rr = ((S.balance || {})["nrj.r"] ?? 4) - 0.1; const f = me.nrj[0].find((q) => dist(q[1], q[2], S.pos.x, S.pos.y) <= rr); if (f) A(me.nrj[1] && me.nrj[2] ? "노린재 털기 (바가지 받쳐 툭툭)" : "노린재 털기 (맨손, 냄새 조심)", () => send({ t: "nrj_shake", id: f[0] }), null, null, "none"); }   // 714장
  if (me.bdd && S.pos && me.bdd[2] > 0 && dist(me.bdd[0], me.bdd[1], S.pos.x, S.pos.y) <= ((S.balance || {})["bdd.r"] ?? 5) - 0.1) { const k = me.bdd; if (me.inv["쑥 다발"]) A("쑥 연기로 빈대 잡기", () => send({ t: "bdd_smoke" }), null, null, "none"); if (k[4] && !k[5]) A("볕에 이불 널기 (빈대 말리기)", () => send({ t: "bdd_sun" }), null, null, "none"); if (me.torch > 0) A("횃불로 빈대 지지기 (지붕 조심!)", () => send({ t: "bdd_burn" }), null, null, "none"); }   // 713장
  if (me.umn && S.pos) { const k = me.umn; if (k[0] != null && k[5] && !k[2] && dist(k[0], k[1], S.pos.x, S.pos.y) <= ((S.balance || {})["umn.reach"] ?? 3) - 0.05) A("엄나무 가지 치기", () => send({ t: "umn_cut" }), null, null, "none"); if (me.inv["엄나무 가지"] && k[3] && !k[4] && dist(k[3][0], k[3][1], S.pos.x, S.pos.y) <= ((S.balance || {})["umn.home_r"] ?? 6) - 0.1) A("문 위에 엄나무 가지 걸기", () => send({ t: "umn_hang" }), null, null, "none"); }   // 712장
  if (S.pos && (S.wx || {}).season !== "겨울" && (me.inv["낙화봉"] || 0) >= ((S.balance || {})["nkh.need"] ?? 6) && !(me.nkh && me.nkh.some((l) => l[4]))) { const bk = Math.abs(S.pos.x - riverX(S.pos.y)) - riverW(S.pos.y) / 2; if (bk >= 0 && bk <= ((S.balance || {})["nkh.bank"] ?? 6) - 0.1) A("강가에 낙화 줄 걸기", () => send({ t: "nkh_hang" }), null, null, "none"); }   // 711장
  if (me.nkh && S.pos) { const l = me.nkh.find((q) => q[4] && q[3] < 0 && dist(q[0], q[1], S.pos.x, S.pos.y) <= ((S.balance || {})["nkh.reach"] ?? 5) - 0.1); if (l) A("낙화 줄에 불 붙이기", () => send({ t: "nkh_light" }), null, null, "none"); }
  if (me.chp && S.pos && me.chp[2] && !me.chp[3] && dist(me.chp[0], me.chp[1], S.pos.x, S.pos.y) <= ((S.balance || {})["chp.reach"] ?? 3) - 0.05) A("초피 따기", () => send({ t: "chp_pick" }), null, null, "none");   // 710장
  if (me.gym && S.pos) { const k = me.gym, bb = S.balance || {}, hr = (bb["gym.home_r"] ?? 6) - 0.1, nearHome = k[4] && dist(k[4][0], k[4][1], S.pos.x, S.pos.y) <= hr;
    if (k[0] != null && k[2] && !k[3] && dist(k[0], k[1], S.pos.x, S.pos.y) <= (bb["gym.reach"] ?? 3) - 0.05) A("고욤 줍기", () => send({ t: "gym_pick" }), null, null, "none");
    if (nearHome && me.inv["고욤 씨"] && !k[5] && (S.wx || {}).season !== "겨울") A("집 곁에 고욤 씨 심기", () => send({ t: "gym_plant" }), null, null, "none");
    if (k[7] && !me.inv["감나무 가지"] && dist(k[7][1], k[7][2], S.pos.x, S.pos.y) <= (bb["gym.reach"] ?? 3) - 0.05) A("감나무 가지 꺾기", () => send({ t: "gym_scion", id: k[7][0] }), null, null, "none");
    if (nearHome && k[5] === 2 && me.inv["감나무 가지"]) A("고욤나무에 접붙이기", () => send({ t: "gym_graft" }), null, null, "none");
    if (nearHome && k[5] === 4) A("접붙인 감나무 감 따기", () => send({ t: "gym_harvest" }), null, null, "none"); }   // 708장
  if (me.dld && S.pos && !me.dld[2] && dist(me.dld[0], me.dld[1], S.pos.x, S.pos.y) <= ((S.balance || {})["dld.reach"] ?? 2.5) - 0.05) A(me.dld[4] ? "들돌 들기 (번쩍)" : "들돌 들기", () => send({ t: "dld_lift" }), null, null, "none");   // 707장
  if (me.gkt && S.pos) { const t = me.gkt.find((q) => !q[3] && dist(q[1], q[2], S.pos.x, S.pos.y) <= ((S.balance || {})["gkt.reach"] ?? 3) - 0.05); if (t) A("감꽃 줍기", () => send({ t: "gkt_gather", id: t[0] }), null, null, "none"); }   // 706장
  if (me.gktNear != null && me.inv["감꽃 목걸이"]) A("감꽃 목걸이 걸어 주기", () => send({ t: "gkt_give", id: me.gktNear }), null, null, "none");
  if (me.mdm && S.pos) { const k = me.mdm; if (k[2] && !k[3] && k[0] != null && dist(k[0], k[1], S.pos.x, S.pos.y) <= ((S.balance || {})["mdm.r"] ?? 3) - 0.05) A("맨드라미 꺾기", () => send({ t: "mdm_pick" }), null, null, "none"); if (me.inv["맨드라미 씨"] && k[6] && !k[5] && dist(k[6][0], k[6][1], S.pos.x, S.pos.y) <= ((S.balance || {})["mdm.home_r"] ?? 6) - 0.1) A("집 앞에 맨드라미 심기", () => send({ t: "mdm_plant" }), null, null, "none"); }   // 705장
  if (me.sbj && !me.sbj[3] && S.pos && dist(me.sbj[0], me.sbj[1], S.pos.x, S.pos.y) <= ((S.balance || {})["sbj.pick_r"] ?? 3) - 0.05) A(me.sbj[2] === 1 ? "쑥부쟁이 순 뜯기" : "쑥부쟁이꽃 꺾기", () => send({ t: "sbj_pick" }), null, null, "none");   // 704장
  if (me.sbjNear != null && me.inv["쑥부쟁이꽃"]) A("꽃점 치기", () => send({ t: "sbj_fortune", id: me.sbjNear }), null, null, "none");
  if (me.mbd && me.mbd[0] != null && S.pos) { const k = me.mbd, d = dist(k[0], k[1], S.pos.x, S.pos.y); if (!k[2] && !k[3] && d <= ((S.balance || {})["mbd.r"] ?? 4) - 0.05 && ["조", "콩", "보리", "쌀", "메밀"].some((g) => me.inv[g])) A("멧비둘기 모이 주기", () => send({ t: "mbd_feed" }), null, null, "none"); if (!k[2] && d <= ((S.balance || {})["mbd.shot_r"] ?? 12) && (me.inv["활"] || me.inv["돌팔매"])) A("멧비둘기 잡기", () => send({ t: "mbd_hunt" }), null, null, "none"); }   // 703장
  if (me.gss) { const g = me.gss, nb = g[4], on = nb <= g[10] || g[9] - nb <= g[10]; if (!g[7] || !on) A(on ? "둥! 밀어라!" : "밀어라!", () => send({ t: "gss_push" }), null, null, "none"); }   // 702장
  else if ((me.gssCan || 0) >= ((S.balance || {})["gss.need"] ?? 2)) A("고싸움 하기", () => send({ t: "gss_start" }), null, null, "none");
  if (me.mru && me.mru[1] != null && !me.mru[2] && S.pos && me.mru[0].some((t) => dist(t[0], t[1], S.pos.x, S.pos.y) <= ((S.balance || {})["mru.r"] ?? 3) - 0.05)) A("미루나무 구름 보기", () => send({ t: "mru_gaze" }), null, null, "none");   // 701장
  if (me.tog && me.tog[2] && !me.tog[4] && S.pos && dist(me.tog[0], me.tog[1], S.pos.x, S.pos.y) <= ((S.balance || {})["tog.near"] ?? 30)) A("따오기 보기", () => send({ t: "tog_watch" }), null, null, "none");   // 700장
  if (me.jaj && me.jaj[6] && S.pos && dist(me.jaj[1], me.jaj[2], S.pos.x, S.pos.y) <= ((S.balance || {})["jaj.r"] ?? 3.5) - 0.05) { const k = me.jaj; if (!k[3] && (k[5] || me.inv["된장"]) && ["무", "도라지", "머위", "참외", "연근"].some((v) => me.inv[v])) A("장아찌 박기", () => send({ t: "jaj_put", id: k[0] }), null, null, "none"); if (k[3] > 0 && !k[4]) A("장아찌 꺼내기", () => send({ t: "jaj_take", id: k[0] }), null, null, "none"); }   // 699장
  if (me.cnr && S.pos) { const k = me.cnr, r = ((S.balance || {})["cnr.r"] ?? 2.5), dw = dist(k[0], k[1], S.pos.x, S.pos.y), bed = (me.cnrB || []).find((b) => dist(b[0], b[1], S.pos.x, S.pos.y) <= r - 0.05);
    if ((k[2] === 1 || k[2] === 2) && !k[4] && (dw <= r - 0.05 || (bed && bed[2]))) A("참나리꽃 보기", () => send({ t: "cnr_look" }), null, null, "none");
    if (k[2] === 2 && !k[3] && dw <= r - 0.05) A("구슬눈 따기", () => send({ t: "cnr_pick" }), null, null, "none");
    if ((k[2] === 2 || k[2] === 3) && me.inv["참나리 주아"] && dw > r + 0.05 && !(me.cnrB || []).some((b) => dist(b[0], b[1], S.pos.x, S.pos.y) < ((S.balance || {})["cnr.gap"] ?? 2))) A("구슬눈 묻기", () => send({ t: "cnr_plant" }), null, null, "none");
    if (k[2] === 3 && ((dw <= r - 0.05 && !k[5]) || (bed && bed[2] && bed[3] && !bed[4]))) A("나리 뿌리 캐기", () => send({ t: "cnr_dig" }), null, null, "none"); }   // 698장
  if (me.bmd && me.bmd[2] === 2 && S.pos && dist(me.bmd[0], me.bmd[1], S.pos.x, S.pos.y) <= ((S.balance || {})["bmd.r"] ?? 2.2) - 0.05) { if (!me.bmd[4] && (me.inv["지팡이"] || me.inv["나뭇가지"])) A("덤불 두드리기", () => send({ t: "bmd_tap" }), null, null, "none"); if (me.bmd[3] > 0) A("뱀딸기 따기", () => send({ t: "bmd_pick" }), null, null, "none"); }   // 697장
  if (me.wcr && S.pos && dist(me.wcr[0], me.wcr[1], S.pos.x, S.pos.y) <= ((S.balance || {})["wcr.r"] ?? 3) - 0.05) { if (me.wcr[2] === 1 && !me.wcr[3]) A("원추리 새순 따기", () => send({ t: "wcr_pick" }), null, null, "none"); if (me.wcr[2] === 3 && !me.wcr[4]) A("원추리꽃 보기", () => send({ t: "wcr_look" }), null, null, "none"); }   // 696장
  if (me.ttb && me.ttb[1] && !me.ttb[1][2] && me.inv["나뭇가지"]) A("땅벌 구멍 표시", () => send({ t: "ttb_mark" }), null, null, "none");   // 695장
  if (me.ttb && me.ttb[1] && me.ttb[4]) A(me.torch > 0 ? "땅벌집 캐기" : "땅벌집 캐기 (횃불 없음)", () => send({ t: "ttb_dig" }), null, null, "none");
  if (me.kdg && me.kdg[0] === -2 && me.kdg[8]) A("꼭두각시 놀음", () => send({ t: "kdg_start" }), null, null, "none");   // 694장
  if (me.kdg && me.kdg[0] === 1 && !(me.kdg[5] > 0) && !(me.kdg[9] > 0) && me.kdg[6] > 0) ["익살 마당", "서러움 마당", "도깨비 마당"].forEach((s, k) => A(s, () => send({ t: "kdg_act", k }), ["Q", "E", "R"][k], null, "none"));
  if (me.sgs && me.sgs[0] && !(me.sgs[0][2] > 0) && S.pos && dist(me.sgs[0][0], me.sgs[0][1], S.pos.x, S.pos.y) <= ((S.balance || {})["sgs.reach"] ?? 2.3) - 0.05) A(S.me.inv["소쿠리"] ? "송사리 뜨기 (소쿠리)" : "송사리 뜨기 (맨손)", () => send({ t: "sgs_scoop" }), null, null, "none");   // 693장
  if (me.gcn && me.gcn[0] === -2) A(`기차놀이 (이웃 ${me.gcn[8]}명)`, () => send({ t: "gcn_start" }), null, null, "none");   // 692장
  if (me.jnk && me.jnk[3]) A(`옷 짜기 (젖음 ${Math.round(me.jnk[1] * 100)}%)`, () => send({ t: "jnk_wring" }), null, null, "none");   // 691장
  if (me.dmr && me.dmr[0] && S.pos && dist(me.dmr[0][0], me.dmr[0][1], S.pos.x, S.pos.y) <= ((S.balance || {})["dmr.reach"] ?? 1.6) - 0.05) A("도마뱀 덮치기", () => send({ t: "dmr_grab" }), null, null, "none");   // 690장
  if (me.ujw && me.ujw[0] === -2) A(`우리 집에 왜 왔니 (이웃 ${me.ujw[10]}명)`, () => send({ t: "ujw_start" }), null, null, "none");   // 689장
  if (me.ujw && me.ujw[0] === 1 && me.ujw[1] === 1) for (const [id, nm] of me.ujw[3]) A(`${nm} 꽃 찾으러 왔단다`, () => send({ t: "ujw_call", id }), null, null, "none");
  if (me.ujw && me.ujw[0] === 1 && me.ujw[1] === 2) ["가위!", "바위!", "보!"].forEach((s, h) => A(s, () => send({ t: "ujw_hand", h }), ["Q", "E", "R"][h], null, "none"));
  if (me.smg && me.smg[0] && S.pos && dist(me.smg[0][0], me.smg[0][1], S.pos.x, S.pos.y) <= ((S.balance || {})["smg.reach"] ?? 1.8) - 0.05) A(me.smg[0][3] ? "사마귀 잡기 (등 뒤)" : "사마귀 잡기 (앞이다!)", () => send({ t: "smg_grab" }), null, null, "none");   // 688장
  if (me.smg && me.smg[1] && me.smg[2] && S.pos && dist(me.smg[2][1], me.smg[2][2], S.pos.x, S.pos.y) <= ((S.balance || {})["smg.field"] ?? 5) - 0.2) A("사마귀 밭에 풀어 주기", () => send({ t: "smg_put" }), null, null, "none");
  if (me.sss && me.sss[0] === -2) A("쎄쎄쎄 하자", () => send({ t: "sss_start" }), null, null, "none");   // 687장
  if (me.sss && me.sss[0] === 1 && me.sss[3] === 1) ["내 손 짝", "마주 짝", "무릎 탁"].forEach((s, k) => A(s, () => send({ t: "sss_hit", k }), ["Q", "E", "R"][k], null, "none"));
  if (me.gml && me.gml[0] && S.pos && dist(me.gml[0][1], me.gml[0][2], S.pos.x, S.pos.y) <= ((S.balance || {})["gml.reach"] ?? 3.5) - 0.2) A("땡감 따기", () => send({ t: "gml_pick" }), null, null, "none");   // 686장
  if (me.gml && me.gml[3] && !(S.wx && (S.wx.w === "rain" || S.wx.w === "storm"))) A("감물 들여 널기", () => send({ t: "gml_dye" }), null, null, "none");
  if (me.gml && me.gml[2] && S.pos && dist(me.gml[2][0], me.gml[2][1], S.pos.x, S.pos.y) <= ((S.balance || {})["gml.reach"] ?? 3.5) - 0.2) { if (!me.gml[2][4] && !me.gml[2][5]) A("널은 옷 뒤집기", () => send({ t: "gml_flip" }), null, null, "none"); if (me.gml[2][3] || (S.wx && (S.wx.w === "rain" || S.wx.w === "storm"))) A("널은 옷 걷기", () => send({ t: "gml_take" }), null, null, "none"); }
  if (me.tkg && me.tkg[0] === -2) A("택견 한판", () => send({ t: "tkg_start" }), null, null, "none");   // 685장
  if (me.tkg && me.tkg[0] === 1) { A("숙이기", () => send({ t: "tkg_duck" }), "Q", null, "none"); A("발 들기", () => send({ t: "tkg_lift" }), "E", null, "none"); A("곁치기", () => send({ t: "tkg_strike" }), "R", null, "none"); }
  if (me.mbg && me.mbg[0] === 1 && !me.mbg[4]) A("물방개 잡기", () => send({ t: "mbg_catch" }), null, null, "none");   // 684장
  if (me.mbg && me.mbg[3]) ["북", "동", "남", "서"].forEach((s, k) => A(`${s}쪽 칸에 걸기`, () => send({ t: "mbg_play", k }), null, null, "none"));
  if (me.mbg && me.mbg[4] && me.mbg[4][3] > 0 && me.mbg[4][4] < 0) A(`톡 두드리기 (${me.mbg[4][3]})`, () => send({ t: "mbg_tap" }), "E", null, "none");
  if (me.mbg && me.mbg[2] && me.mbg[6] && !me.mbg[4] && !me.mbg[3]) A("물방개 놓아주기", () => send({ t: "mbg_free" }), null, null, "none");
  if (me.dmn && me.dmn[0] === -2 && me.dmn[9] > 0) A(`동대문 놀이 하자 (이웃 ${me.dmn[8]}명)`, () => send({ t: "dmn_start" }), null, null, "none");   // 683장
  if (me.htt && me.htt[1]) A("후투티 멀찍이 지켜보기", () => send({ t: "htt_look" }), null, null, "none");   // 682장
  if (me.sdk && me.sdk[3] && me.sdk[4] && !me.sdk[5]) A("쏙독새 들여다보기", () => send({ t: "sdk_look" }), null, null, "none");   // 681장
  if (me.prs && me.prs[2] && me.prs[3] && !me.prs[4] && !me.prs[5]) A("파랑새 지켜보기 (가만히)", () => send({ t: "prs_watch" }), null, null, "none");   // 680장
  if (me.yss && me.yss[0] === -2 && me.yss[2] && S.pos) for (const o of me.yss[1]) if (dist(o[2], o[3], S.pos.x, S.pos.y) <= ((S.balance || {})["yss.r"] ?? 20) - 0.5) A(`연싸움 걸기: ${o[1]}`, () => send({ t: "yss_start", id: o[0] }), null, null, "none");   // 679장
  if (me.yss && me.yss[0] === 1 && me.yss[7]) { A("줄 감기!", () => send({ t: "yss_pull", how: "reel" }), "E", null, "none"); A("줄 풀기!", () => send({ t: "yss_pull", how: "let" }), null, null, "none"); }
  if (me.ltt && me.ltt[0] === -2 && me.ltt[11] > 0) A(`얼음땡 하자 (이웃 ${me.ltt[10]}명)`, () => send({ t: "ltt_start" }), null, null, "none");   // 678장
  if (me.ltt && me.ltt[0] === 1 && !(me.ltt[6] > 0) && me.ltt[7] > 0) A("얼음!", () => send({ t: "ltt_ice" }), "E", null, "none");
  if (me.ltt && me.ltt[0] === 1 && me.ltt[5] && S.pos && dist(me.ltt[3], me.ltt[4], S.pos.x, S.pos.y) <= ((S.balance || {})["ltt.touch"] ?? 1.8) - 0.2) A("땡!", () => send({ t: "ltt_ttaeng" }), null, null, "none");
  if (me.chs && me.chs[2] && me.chs[3] && !me.chs[4]) A("채송화 씨 받기", () => send({ t: "chs_pick" }), null, null, "none");   // 677장
  if (me.chs && me.chs[5] != null) A("장독대에 채송화 심기", () => send({ t: "chs_plant", id: me.chs[5] }), null, null, "none");
  if (me.chs && me.chs[6] != null) A("장독대 채송화 들여다보기", () => send({ t: "chs_look" }), null, null, "none");
  if (me.gkr && S.pos) for (const o of me.gkr) if (dist(o[2], o[3], S.pos.x, S.pos.y) <= ((S.balance || {})["gkr.r"] ?? 3.5) - 0.2) A(`달걀 꾸러미 건네기: ${o[1]}`, () => send({ t: "gkr_give", id: o[0] }), null, null, "none");   // 676장
  if (me.tbg && me.tbg[3] && !me.tbg[4] && !me.tbg[5] && S.pos && dist(me.tbg[1], me.tbg[2], S.pos.x, S.pos.y) <= ((S.balance || {})["tbg.reach"] ?? 8) - 0.4) A("뜸부기 소리 듣기 (가만히)", () => send({ t: "tbg_listen", id: me.tbg[0] }), null, null, "none");   // 675장
  if (me.hwn && me.hwn[3] && !me.hwn[4]) A("황새 둥지 올려다보기", () => send({ t: "hwn_look" }), null, null, "none");   // 674장
  if (me.pss && me.pss[5]) A("질경이 꽃대 뽑기", () => send({ t: "pss_pick" }), null, null, "none");   // 673장
  if (me.pss && me.pss[0] != null && me.pss[3] > 0 && me.pss[4] > 0) { const k = me.pss; [0, 1].forEach((h) => A(`풀싸움: ${h ? "천천히 당기기" : "확 잡아채기"}${k[2] >= 0 && k[2] !== h ? " (맞수!)" : ""}`, () => send({ t: "pss_fight", id: k[0], how: h }), null, null, "none")); }
  if (me.yuy && me.yuy[2] === -2 && me.yuy[6] > 0) A(`여우 놀이 하자 (이웃 ${me.yuy[5]}명)`, () => send({ t: "yuy_start" }), null, null, "none");   // 672장
  if (me.tjj && me.tjj[3] && me.tjj[2] && !me.tjj[4]) A("탱자 따기", () => send({ t: "tjj_pick" }), null, null, "none");   // 671장
  if (me.tjj && me.tjj[6] != null) A("밭에 탱자 울타리 심기", () => send({ t: "tjj_plant", id: me.tjj[6] }), null, null, "none");
  if (me.ppk && me.ppk[3] && !me.ppk[4]) A("뱁새 둥지 들여다보기", () => send({ t: "ppk_look" }), null, null, "none");   // 670장
  if (me.ppk && me.ppk[3] && me.ppk[2] === 2 && !me.ppk[5] && (me.ppkS || 0) > 0) A("뻐꾸기 알 꺼내기", () => send({ t: "ppk_remove" }), null, null, "none");
  if (me.kkj && me.kkj[5] === -2 && me.kkj[7] > 0) A(`꼬리잡기 하자 (이웃 ${me.kkj[6]}명)`, () => send({ t: "kkj_start" }), null, null, "none");   // 669장
  if (me.bcj && me.bcj[3] && me.bcj[2] === 1 && !me.bcj[4]) A("산벚꽃 꽃비 보기", () => send({ t: "bcj_look" }), null, null, "none");   // 668장
  if (me.bcj && me.bcj[3] && me.bcj[2] === 2 && !me.bcj[5]) A("버찌 따기", () => send({ t: "bcj_pick" }), null, null, "none");
  if (me.bcj && inv["버찌"]) { const bt = me.bcj[6], pk = (S.balance || {})["bcj.peak"] ?? 2; if (bt < 0 || bt > pk * 2.5) A("버찌 씨 뱉기: 숨 들이쉬기", () => send({ t: "bcj_breath" }), null, null, "none"); else A(`퉤! (${bt.toFixed(1)}초${Math.abs(bt - pk) < 0.25 ? " 지금!" : ""})`, () => send({ t: "bcj_spit" }), null, null, "none"); }
  if (me.omj && me.omj[3] && me.omj[2] && !me.omj[4]) A("오미자 따기", () => send({ t: "omj_pick" }), null, null, "none");   // 667장
  if (inv["오미자"] && (me.omjT || 0) < 5) A(`오미자 맛보기 (${me.omjT || 0}/5 맛)`, () => send({ t: "omj_taste" }), null, null, "none");
  if (me.mgw && me.mgw[3] && me.mgw[2] && !me.mgw[4]) A("모과 줍기", () => send({ t: "mgw_pick" }), null, null, "none");   // 666장
  if (me.mgw && me.mgw[8] && !me.mgw[7] && inv["모과"]) A("모과 머리맡에 두기", () => send({ t: "mgw_put" }), null, null, "none");
  if (me.sso && me.sso[3] && me.sso[2] === 1 && !me.sso[4]) A("산수유꽃 보기", () => send({ t: "sso_look" }), null, null, "none");   // 665장
  if (me.sso && me.sso[3] && me.sso[2] >= 3 && !me.sso[5]) A("산수유 따기", () => send({ t: "sso_pick" }), null, null, "none");
  if ((inv["산수유"] || 0) >= 3) A("산수유 씨 빼기 (셋에 과육 하나)", () => send({ t: "sso_seed" }), null, null, "none");
  if (me.gni && me.gni[3] && !me.gni[4] && ["조", "씨앗", "볍씨", "보리"].some((k) => inv[k])) A(me.gni[5] >= ((S.balance || {})["gni.trust"] ?? 3) - 1 ? "고니에게 손으로 모이 주기" : "고니에게 모이 던지기", () => send({ t: "gni_feed" }), null, null, "none");   // 664장
  if (me.yci && me.yci[2] <= ((S.balance || {})["yci.near"] ?? 8)) A(me.yci[4] ? "여치 잡기 (두 손으로 덮기)" : `숨죽이고 가만히… (${me.yci[3]}초)`, me.yci[4] ? () => send({ t: "yci_catch" }) : null, null, null, "none");   // 663장
  if (inv["여치"] && inv["여치집"]) A("여치를 여치집에 넣기", () => send({ t: "yci_put" }), null, null, "none");
  if (me.csd) { const c = me.csd; if (c[0] == null) { if (["조", "씨앗", "볍씨", "보리"].some((k) => inv[k]) && inv["나뭇가지"]) A("소쿠리 덫 놓기 (곡식 한 줌·나뭇가지)", () => send({ t: "csd_set" }), null, null, "none"); } else if (c[3] === 1) A(`줄 당기기 (소쿠리 밑 참새 ${c[2]}마리)`, () => send({ t: "csd_pull" }), null, null, "none"); else A(c[3] === 0 ? "덫에 너무 가깝다 · 참새가 안 온다 (멀찍이 숨자)" : "끈이 닿지 않는다 · 덫 쪽으로", null, null, null, "none"); }   // 662장
  if (me.ckk && me.ckk[2] && me.ckk[3] && !me.ckk[4]) A("칡꽃 따기", () => send({ t: "ckk_pick" }), null, null, "none");   // 661장
  if (me.kmj && me.kmj[3] && !me.kmj[4]) { if (me.kmj[2] === 2) A(`까마중 따기 (까맣게 익은 것 ${me.kmj[5]}%)`, () => send({ t: "kmj_pick" }), null, null, "none"); else A("까마중이 아직 꽃·풋열매뿐이다", null, null, null, "none"); }   // 660장
  if (me.gub && me.gub[3] && me.gub[5] && !me.gub[4]) A("두엄 헤집어 굼벵이 찾기", () => send({ t: "gub_dig", id: me.gub[0] }), null, null, "none");   // 659장
  if (me.slg && me.slg[5] === 0) { if (me.slg[4]) A("훠이! 솔개 쫓기", () => send({ t: "slg_shoo", id: me.slg[0] }), null, null, "none"); else A(`솔개가 닭장 위를 돈다! ${me.slg[3]}초 안에 닭장으로`, null, null, null, "none"); }   // 658장
  if (me.kwr && me.kwr[2] === 2 && me.kwr[3] && !me.kwr[4]) A("꽈리 따기", () => send({ t: "kwr_pick" }), null, null, "none");   // 657장
  if ((me.inv || {})["꽈리"]) { const f = me.kwr ? me.kwr[6] : -1; A(f === 2 ? "꽈리 살살 주무르기 (말랑말랑, 더 하면 터진다)" : f === 1 ? "꽈리 살살 주무르기 (조금 말랑)" : f === 0 ? "꽈리 살살 주무르기 (아직 단단)" : "꽈리 살살 주무르기", () => send({ t: "kwr_knead" }), null, null, "none"); if (me.kwr && me.kwr[5] > 0) A("꽈리 씨 빼기", () => send({ t: "kwr_seed" }), null, null, "none"); }
  if ((me.inv || {})["빈 꽈리"]) A("꽈리 불기", () => send({ t: "kwr_blow" }), null, null, "none");
  if (me.tgj && me.tgj[3]) A("땅강아지 잡기", () => send({ t: "tgj_catch", id: me.tgj[0] }), null, null, "none");   // 656장
  if ((me.inv || {})["땅강아지"]) A("땅강아지야, 너희 논 몇 마지기냐?", () => send({ t: "tgj_ask" }), null, null, "none");
  if (me.hrs && me.hrs[1] && !me.hrs[2]) A("하루살이 떼 바라보기", () => send({ t: "hrs_watch" }), null, null, "none");   // 655장
  if (me.sdu && me.sdu[3] && me.sdu[2] && !me.sdu[4]) A("쇠뜨기 뜯기", () => send({ t: "sdu_pick" }), null, null, "none");   // 654장
  if ((me.inv || {})["쇠뜨기"] && (me.inv || {})["토기"] && !(me.sdu && me.sdu[5] > 1800)) A("쇠뜨기로 그릇 닦기", () => send({ t: "use", item: "쇠뜨기" }), null, null, "none");
  if (me.mdb && me.mdb[1] > 0) A(`말뚝박기 (${me.mdb[2]}%)`, () => send({ t: "mdb_jump" }), null, null, "none");   // 653장
  if (me.dgr && me.dgr[2] && !me.dgr[3] && me.dgr[4]) A("둥굴레 캐기", () => send({ t: "dgr_dig" }), null, null, "none");   // 652장
  if (me.ppb && me.ppb[3] && me.ppb[2] === 1 && !me.ppb[4]) A("삐비 뽑기", () => send({ t: "ppb_pull" }), null, null, "none");   // 651장
  if (me.gjb && me.gjb[0] && me.gjb[1] < 0 && me.gjb[2] > 0 && ["잣", "도토리", "열매"].some(k => (me.inv || {})[k] > 0)) A("손바닥에 모이 올리기", () => send({ t: "gjb_hold" }), null, null, "none");   // 650장
  if (me.hms && me.hms[8] && !me.hms[7]) for (let n = 2; n <= 5; n++) A("까딱 " + n + "번", () => send({ t: "hms_bob", n }), null, null, "none");   // 649장
  if (me.ekg && me.ekg[3]) { if (!me.ekg[4]) A("엉겅퀴 잎 따기", () => send({ t: "ekg_pick" }), null, null, "none"); if (me.ekg[2] === 2 && !me.ekg[5]) A("엉겅퀴 갓털 불기", () => send({ t: "ekg_blow" }), null, null, "none"); }   // 648장
  if ((me.inv || {})["엉겅퀴 잎"] && (me.hp || 100) < 85) A("엉겅퀴 잎 붙이기", () => send({ t: "use", item: "엉겅퀴 잎" }), null, null, "none");
  if (me.sgj && me.sgj[4] && me.sgj[6] && me.sgj[5] > 0) A("소금쟁이 물 톡톡", () => send({ t: "sgj_tap" }), null, null, "none");   // 647장
  if (me.gts && me.gts[4] && !me.gts[3] && (me.inv || {})["열매"]) A("굴뚝새 모이 주기", () => send({ t: "gts_feed" }), null, null, "none");   // 646장
  if (me.jlg && S.pos && !me.jlgDay && me.jlg.length && dist(me.jlg[0][0], me.jlg[0][1], S.pos.x, S.pos.y) <= ((S.balance || {})["jlg.r"] ?? 3) - 0.2) A("질경이 뜯기", () => send({ t: "jlg_pick" }), null, null, "none");   // 645장
  if (me.sbs && me.sbs[0] && !me.sbs[1]) A("샛별 보기", () => send({ t: "sbs_look" }), null, null, "none");   // 644장
  if (me.gjc && S.pos && me.gjc[3] && dist(me.gjc[0], me.gjc[1], S.pos.x, S.pos.y) <= ((S.balance || {})["gjc.r"] ?? 4) - 0.2) A("구절초 꺾기", () => send({ t: "gjc_pick" }), null, null, "none");   // 643장
  if (me.tkc && S.pos && !me.tkc[4] && S.wx && S.wx.season === "가을" && dist(me.tkc[0], me.tkc[1], S.pos.x, S.pos.y) <= ((S.balance || {})["tkc.r"] ?? 3.5) - 0.2) A("때까치 꼬치 살피기", () => send({ t: "tkc_look" }), null, null, "none");   // 642장
  if (me.wng && S.pos && me.wng[4] && dist(me.wng[2], me.wng[3], S.pos.x, S.pos.y) <= ((S.balance || {})["wng.r"] ?? 6) - 0.2) A(me.wng[5] ? `원앙 구경하기 (${me.wng[5]}와 함께)` : "원앙 구경하기", () => send({ t: "wng_watch" }), null, null, "none");   // 641장
  if (me.akh && S.pos && me.akh[2] && dist(me.akh[0], me.akh[1], S.pos.x, S.pos.y) <= ((S.balance || {})["akh.r"] ?? 4) - 0.2) for (const pic of me.akh[3]) A(`바위에 새기기: ${pic}`, () => send({ t: "akh_carve", pic }), null, null, "none");   // 640장
  if (me.cgr && S.pos && !me.cgr[2] && dist(me.cgr[0], me.cgr[1], S.pos.x, S.pos.y) <= ((S.balance || {})["cgr.r"] ?? 3.5) - 0.2) A("청개구리 울음 듣기", () => send({ t: "cgr_listen" }), null, null, "none");   // 639장
  if (me.pgs && S.pos) for (const o of me.pgs) if (!o[2] && dist(o[3], o[4], S.pos.x, S.pos.y) <= ((S.balance || {})["pgs.r"] ?? 3.5) - 0.2) { A(`풀각시 소꿉놀이: ${o[1]}`, () => send({ t: "pgs_play", id: o[0] }), null, null, "none"); A(`풀각시 건네기: ${o[1]}`, () => send({ t: "pgs_give", id: o[0] }), null, null, "none"); }   // 638장
  if (me.jdr && S.pos && me.jdr[2] === 2 && !me.jdr[8] && !me.jdr[9]) { const n = me.jdr, r = (S.balance || {})["jdr.r"] ?? 3; if ((n[6] != null && dist(n[6], n[7], S.pos.x, S.pos.y) <= r - 0.2) || dist(n[0], n[1], S.pos.x, S.pos.y) <= r + 0.8) A("종다리 둥지 살피기", () => send({ t: "jdr_find" }), null, null, "none"); }   // 637장
  if (me.nru && S.pos && !me.nru[2] && dist(me.nru[0], me.nru[1], S.pos.x, S.pos.y) <= ((S.balance || {})["nru.reach"] ?? 2.5) - 0.2) A("노루 새끼 쓰다듬기", () => send({ t: "nru_pat" }), null, null, "none");   // 634장 (만지면 어미가 안 온다)
  if (me.mkg && S.pos && !me.mkg[4]) { A("맹!", () => send({ t: "mkg_call", s: "맹" }), null, null, "none"); A("꽁!", () => send({ t: "mkg_call", s: "꽁" }), null, null, "none"); }   // 633장 맹꽁이: 박자 맞춰 번갈아
  if (me.mso && S.pos && me.mso[0]) A(`미숫가루 한 사발 타 주기: ${me.mso[0][1]}`, () => send({ t: "mso_share", id: me.mso[0][0] }), null, null, "none");   // 632장
  if (me.wsk && S.pos) { if (me.wsk[1]) A("붉은 달 올려다보기 (월식)", () => send({ t: "wsk_watch" }), null, null, "none"); if (me.wsk[2]) A(`불빛에 그림자로 월식 보여 주기: ${me.wsk[2][1]}`, () => send({ t: "wsk_show", id: me.wsk[2][0] }), null, null, "none"); }   // 631장
  if (me.agw && S.pos) { const t = me.agw.find((q) => q[3] === 0 && dist(q[1], q[2], S.pos.x, S.pos.y) <= ((S.balance || {})["agw.r"] ?? 2.5) - 0.2); if (t) A("개미귀신 놀리기 (풀줄기)", () => send({ t: "agw_tease", i: t[0] }), null, null, "none"); }   // 630장
  if (me.dbn && S.pos) { const d = me.dbn; if (d[0] > d[1]) A(`도깨비바늘 떼기 (${d[0]})`, () => send({ t: "dbn_pick" }), null, null, "none"); if (d[2] && d[0] > 0) A(`등에 붙은 도깨비바늘 떼 달라기: ${d[2][1]}`, () => send({ t: "dbn_ask", id: d[2][0] }), null, null, "none"); if (d[3] && (d[0] > 0 || (me.inv || {})["도깨비바늘"])) A(`몰래 도깨비바늘 붙이기: ${d[3][1]}`, () => send({ t: "dbn_prank", id: d[3][0] }), null, null, "none"); }   // 629장
  if (me.hlm && S.pos && me.hlm[3]) { if (me.hlm[4]) A(me.hlm[2] ? "할미꽃 흰 씨앗 보기" : "할미꽃 들여다보기", () => send({ t: "hlm_look" }), null, null, "none"); if (me.hlm[5]) A("할미꽃 뿌리 캐기 (돌괭이)", () => send({ t: "hlm_dig" }), null, null, "none"); }   // 628장
  if (me.eur && S.pos) { const inv = me.inv || {}, near = me.eur.filter((q) => dist(q[1], q[2], S.pos.x, S.pos.y) <= 3.4); const pk = near.find((q) => !q[3]); if (pk && me.eurOpen) A("으름 따기", () => send({ t: "eur_pick", id: pk[0] }), null, null, "none"); const ct = near.find((q) => !q[4]); if (ct && (inv["돌날"] || inv["돌도끼"])) A("으름 덩굴 끊기", () => send({ t: "eur_vine", id: ct[0] }), null, null, "none"); }   // 627장
  if (me.bje && S.pos && me.bje[2]) A(`장어 잡기${(me.inv || {})["마른풀"] ? " (마른풀 감고)" : " (맨손)"}`, () => send({ t: "bje_grab" }), null, null, "none");   // 626장
  if (me.eun && S.pos && me.eun[3]) A(me.eun[4] ? `놀림낚시 (씨은어) ${me.eun[5]}` : `은어 잡기 (맨손) ${me.eun[5]}`, () => send({ t: "eun_fish" }), null, null, "none");   // 623장
  if (me.mae && S.pos) { const m = me.mae; if (m[4] && !m[5]) A("매화 구경", () => send({ t: "mae_look" }), null, null, "none"); if (m[6]) A("매화 가지 꺾기", () => send({ t: "mae_branch" }), null, null, "none"); for (const [id, nm] of m[8] || []) { A(`매화 가지 건네기: ${nm}`, () => send({ t: "mae_give", id }), null, null, "none"); break; } }   // 622장
  if (me.drp && S.pos) { const t = me.drp.find((q) => !q[3] && dist(q[1], q[2], S.pos.x, S.pos.y) <= 3.4); if (t) A("두릅 따기", () => send({ t: "drp_pick", id: t[0] }), null, null, "none"); }   // 621장
  if (me.mnr && S.pos && me.mnr[3]) A("미나리 베기 (물가)", () => send({ t: "mnr_cut" }), null, null, "none");   // 620장
  if (me.knm && S.pos) { if (me.knm[5]) A("콩나물 거두기 (시루)", () => send({ t: "knm_take" }), null, null, "none"); else if (me.knm[6]) A(`콩나물 물 주기 (${me.knm[2]}/${me.knm[3]})`, () => send({ t: "knm_water" }), null, null, "none"); }   // 619장
  else if (S.pos && (me.inv || {})["시루"] && ((me.inv || {})["콩"] || 0) >= ((S.balance || {})["knm.beans"] ?? 3)) A("시루에 콩나물 앉히기", () => send({ t: "knm_start" }), null, null, "none");
  if (me.dam && S.pos && (me.inv || {})["돌"]) for (const d of me.dam) if (d[3] < d[4]) { A(`돌담에 돌 얹기 (${d[3]}/${d[4]})`, () => send({ t: "dam_stack", id: d[0] }), null, null, "none"); break; }   // 618장
  if (me.goo && S.pos) { const g0 = me.goo; if (g0.nest && g0.nest[2] && dist(g0.nest[0], g0.nest[1], S.pos.x, S.pos.y) <= 3.6) A("개리 알 꺼내기 (어미가 쫀다)", () => send({ t: "goo_take" }), null, null, "none"); for (const c of g0.coops || []) { if (g0.egg && c[2] < 0 && c[1] < 2 && c[4] > 0) A("닭장 암탉에게 개리 알 품게 하기", () => send({ t: "goo_set", id: c[0] }), null, null, "none"); if (c[3] > 0) A(`거위알 꺼내기 (${c[3]})`, () => send({ t: "goo_eggs", id: c[0] }), null, null, "none"); } }   // 617장
  if (me.pil && S.pos && me.pil[2]) A("베개 속 갈기 (메밀)", () => send({ t: "pil_fill" }), null, null, "none");   // 616장
  if (me.pch && S.pos) { const t = me.pch[0]; if (dist(t[1], t[2], S.pos.x, S.pos.y) <= 3.2) { if (t[3] & 1) A("복사꽃 구경", () => send({ t: "pch_look", id: t[0] }), null, null, "none"); if (t[3] & 2) A("복숭아 따기", () => send({ t: "pch_pick", id: t[0] }), null, null, "none"); if (t[3] & 4) A("복숭아 가지 꺾기 (도깨비 막이)", () => send({ t: "pch_branch", id: t[0] }), null, null, "none"); } }   // 615장
  if (me.slk && S.pos && me.slk.can) A("소금 놓기 (사슴 꾀기)", () => send({ t: "slk_put" }), null, null, "none");   // 614장
  if (me.eol && S.pos && me.eol[3]) { if (me.eol[4]) A("얼음골 얼음 떼기", () => send({ t: "eol_ice" }), null, null, "none"); if (me.eol[6]) A(me.eol[5] === 1 ? "얼음골 바람 쐬며 쉬기" : "얼음골 훈김에 쉬기", () => send({ t: "eol_rest" }), null, null, "none"); }   // 613장
  if (me.chg && S.pos && me.chg[0] && me.chg[3] > 0) A(`칠교 놀이: ${me.chg[0]} (${me.chg[4]}%${me.chg[5] ? " · 빗소리" : ""})`, () => send({ t: "chg_play" }), null, null, "none");   // 612장
  if (me.nab && S.pos && me.nab.tell) for (const [id, nm] of me.nab.tell) A(`첫 나비 이야기: ${nm}`, () => send({ t: "nab_tell", id }), null, null, "none");   // 611장
  if (me.dew && S.pos && me.dew[1] && !me.dew[2]) A((me.inv || {})["토기"] ? "이슬 모으기 (토기)" : "이슬 모으기: 빈 토기가 있어야", (me.inv || {})["토기"] ? () => send({ t: "dew_gather" }) : null, null, null, "none");   // 610장
  if (S.pos && (me.inv || {})["이슬물"]) A(`이슬물 마시기 (${me.inv["이슬물"]})`, () => send({ t: "use", item: "이슬물" }), null, null, "none");
  if (me.jat && S.pos) { const t = me.jat[0]; if (dist(t[1], t[2], S.pos.x, S.pos.y) <= 3.2) A(me.inv["장대"] ? `잣송이 털기 (${t[3]}송이)` : "잣송이: 장대가 있어야 닿는다", me.inv["장대"] ? () => send({ t: "jat_knock", id: t[0] }) : null, null, null, "none"); }   // 609장
  if (S.pos && (me.inv || {})["잣송이"]) A(`잣송이 까기 (${me.inv["잣송이"]})`, () => send({ t: "use", item: "잣송이" }), null, null, "none");
  if (me.ngr && S.pos && me.ngr[2] === 1 && me.ngr[4]) {   // 너구리 (608장): 죽은 척
    if (me.ngr[3] > 0) A(`너구리: 숨죽이고 기다리는 중 (${Math.round(me.ngr[3] * 100)}%)`, null, null, null, "none");
    else A("너구리: 가만히 기다리기", () => send({ t: "ngr_wait" }), null, null, "none");
    A("너구리: 집어 들기", () => send({ t: "ngr_grab" }), null, null, "none");
    if ((me.inv["돌창"] || me.inv["활"])) A("너구리: 잡기", () => send({ t: "ngr_hunt" }), null, null, "none");
  }
  // 담비 (607장): 내 벌통을 밧줄로 높이 매달아 담비를 막는다
  for (const st of S.structs) {
    if (st[1] !== "벌통" || st[4] !== me.id || dist(st[2], st[3], S.pos.x, S.pos.y) > 3.4) continue;
    const fi = st[5] || {};
    if (!fi["매달림"] && (me.inv["밧줄"] || 0) > 0 && fi["벌"]) A(fi["담비"] != null ? "벌통 매달기 (밧줄) · 담비가 또 온다!" : "벌통 매달기 (밧줄) · 담비 막기", () => send({ t: "dmb_hang", id: st[0] }), null, { x: st[2], y: st[3], kind: "struct" }, "build");
    break;
  }
  // 벌통: 벌이 들기를 기다리고, 고인 꿀을 연기를 쐬며 뜬다
  for (const st of S.structs) {
    if (st[1] !== "벌통" || dist(st[2], st[3], S.pos.x, S.pos.y) > 3.4) continue;
    const fi = st[5] || {}, at = { x: st[2], y: st[3], kind: "struct" }, smoked = me.torch > 0 || S.fires.some((f) => f[4] && dist(f[1], f[2], S.pos.x, S.pos.y) < 5);
    if (!fi["벌"]) A(S.wx && S.wx.season === "겨울" ? "벌통: 겨울엔 벌이 오지 않는다" : `벌통: 벌 떼가 깃들기를 기다린다 (${Math.max(0, Math.round(((S.balance || {})["beebox.settle"] ?? 240) - (fi["벌집듦"] || 0)))}초)`, null, null, at, "none");
    else if (fi["꿀"] > 0) A(`벌통에서 꿀 뜨기 (${fi["꿀"]}덩이)${smoked ? " · 연기로 달랜다" : " · 연기 없이 뜨면 쏘인다!"}`, () => send({ t: "beebox_take", id: st[0] }), smoked ? "E" : null, at, "loot");
    else A("벌통: 윙윙, 꿀이 고이는 중", null, null, at, "none");
    break;
  }
  // 물레방아: 곡식을 부어 찧기, 다 되면 가루 퍼 담기 (남의 것이면 삯)
  for (const st of S.structs) {
    if ((st[1] !== "물레방아" && st[1] !== "연자방아" && st[1] !== "풍차") || dist(st[2], st[3], S.pos.x, S.pos.y) > 3.6) continue;
    const pc = st[1] === "풍차", windy = !!(S.wx && ["cloudy", "rain", "storm", "snow"].includes(S.wx.w));   // 315장 풍차
    const yj = st[1] === "연자방아", horseNear = yj && curPeople().some((q) => (q[9] || []).includes("horse") && dist(q[1], q[2], st[2], st[3]) <= ((S.balance || {})["yeonja.horse"] ?? 8));
    const at = { x: st[2], y: st[3], kind: "struct" }, fi = st[5] || {}, cap = (S.balance || {})["mill.cap"] ?? 6, mine = st[4] === me.id;
    if (fi["가루"]) A(`${st[1]}에서 가루 ${fi["가루"]}되 퍼 담기`, () => send({ t: "mill_take", id: st[0] }), "E", at, "loot");
    if (inv["전동기"] && !fi["전동기"]) A(`${st[1]}에 전동기 달기`, () => send({ t: "use", item: "전동기" }), "E", at, "build");   // 전기 방앗간 (349장)
    if (fi["전동기"] && inv["전지"] && (fi["전기"] || 0) < 300 && !gridNearC(st[2], st[3])) A(`${st[1]} 전동기에 전지 잇기`, () => send({ t: "motor_on", id: st[0] }), (fi["곡식"] || 0) > 0 ? "E" : null, at, "light");
    const motorOn = fi["전동기"] && ((fi["전기"] || 0) > 0 || gridNearC(st[2], st[3]));
    if ((fi["곡식"] || 0) > 0 && motorOn) A(`위잉- 전동기로 찧는 중 · 곡식 ${fi["곡식"]}되 남음`, null, null, at, "none");
    const g = ["쌀", "조"].find((k) => inv[k]);
    if (motorOn) { /* 전동기가 찧는다 */ } else if ((fi["곡식"] || 0) > 0 && pc) A(`${windy ? "날개가 삐걱삐걱 돈다" : "바람이 잔잔해 멈췄다 (흐리거나 비 오면 돈다)"} · 곡식 ${fi["곡식"]}되 남음`, null, null, at, "none");
    else if ((fi["곡식"] || 0) > 0) A(yj ? `빙글빙글 찧는 중 · 곡식 ${fi["곡식"]}되 남음${horseNear || me.inv["말"] ? "" : " (말이 곁에 있어야 돈다)"}` : `쿵덕쿵덕 찧는 중 · 곡식 ${fi["곡식"]}되 남음${S.wx && S.wx.season === "겨울" ? " (강이 얼어 멈췄다)" : ""}`, null, null, at, "none");
    if (g && (fi["곡식"] || 0) < cap) { const n = Math.min(inv[g], cap - (fi["곡식"] || 0)); A(`${st[1]}에 ${g} ${n}되 찧기${mine ? "" : ` · 삯 조가비 ${n * ((S.balance || {})["mill.fee"] ?? 1)}`}`, () => send({ t: "mill_put", id: st[0], item: g, n }), "E", at, "cook"); }
    else if (!g && !fi["가루"] && !(fi["곡식"] > 0)) A(`${st[1]}: 찧을 곡식(조·쌀)이 없다`, null, null, at, "none");
    break;
  }
  // 베틀: 실을 걸어 삼베 짜기, 다 되면 끊어 내기
  for (const st of S.structs) {
    if (st[1] !== "베틀" || dist(st[2], st[3], S.pos.x, S.pos.y) > 3.4) continue;
    const at = { x: st[2], y: st[3], kind: "struct" }, fi = st[5] || {}, need = (S.balance || {})["loom.threads"] ?? 3;
    if (fi["삼베"]) A(`베틀에서 삼베 ${fi["삼베"]}필 끊어 내기`, () => send({ t: "loom_take", id: st[0] }), "E", at, "loot");
    if (inv["전동기"] && !fi["전동기"]) A("베틀에 전동기 달기", () => send({ t: "use", item: "전동기" }), "E", at, "build");   // 전동기 (348장)
    if (fi["전동기"] && inv["전지"] && (fi["전기"] || 0) < 300 && !gridNearC(st[2], st[3])) A("베틀 전동기에 전지 잇기", () => send({ t: "motor_on", id: st[0] }), (fi["짜는"] || 0) > 0 ? "E" : null, at, "light");
    if ((fi["짜는"] || 0) > 0) A(`베를 짜는 중 · ${Math.ceil(fi["짜는"])}초 남음${fi["전동기"] && (fi["전기"] || gridNearC(st[2], st[3])) ? " · 전동기가 돈다" : ""}`, null, null, at, "none");
    else if ((inv["실"] || 0) >= need) A(`베틀에 실 걸기 (실 ${need})`, () => send({ t: "loom_put", id: st[0] }), "E", at, "cook");
    else if (!fi["삼베"]) A(`베틀: 실 ${inv["실"] || 0}/${need} 있어야 베를 짠다`, null, null, at, "none");
    break;
  }
  // 그물: 걸린 물고기 건지기
  for (const st of S.structs) {
    if (st[1] !== "그물" || dist(st[2], st[3], S.pos.x, S.pos.y) > 3.4) continue;
    const at = { x: st[2], y: st[3], kind: "struct" }, fi = st[5] || {};
    if (fi["물고기"]) A(`그물에서 물고기 ${fi["물고기"]}마리 건지기`, () => send({ t: "net_take", id: st[0] }), "E", at, "loot");
    else A(S.wx && S.wx.season === "겨울" ? "그물이 언 강에 갇혔다. 봄을 기다리자" : "그물이 비었다. 물고기가 걸리길 기다리자 (밤에 잘 걸린다)", null, null, at, "none");
    break;
  }
  // 가마: 구리돌·장작 넣고 지피기, 다 되면 구리 꺼내기
  for (const st of S.structs) {
    if (st[1] !== "가마" || dist(st[2], st[3], S.pos.x, S.pos.y) > 3.4) continue;
    const at = { x: st[2], y: st[3], kind: "struct" }, fi = st[5] || {}, B_ = S.balance || {}, ore = B_["kiln.ore"] ?? 2, wood = B_["kiln.wood"] ?? 3;
    if (inv["전기 풀무"] && !fi["전기 풀무"]) A(`${st[1]}에 전기 풀무 달기`, () => send({ t: "use", item: "전기 풀무" }), "E", at, "build");   // 전기 풀무 (354장)
    if (fi["전기 풀무"] && inv["전지"] && (fi["전기"] || 0) < 120 && !gridNearC(st[2], st[3])) A(`전기 풀무에 전지 잇기${(fi["전기"] || 0) > 0 ? ` (${Math.round(fi["전기"] / 60)}분)` : ""}`, () => send({ t: "bf_on", id: st[0] }), "E", at, "light");
    if (fi["청동"]) A(`가마에서 청동 ${fi["청동"]}덩이 꺼내기`, () => send({ t: "kiln_take", id: st[0] }), "E", at, "loot");
    if (fi["구리"]) A(`가마에서 구리 ${fi["구리"]}덩이 꺼내기`, () => send({ t: "kiln_take", id: st[0] }), "E", at, "loot");
    const cu = B_["bronze.copper"] ?? 1, tin = B_["bronze.tin"] ?? 1;
    if ((fi["굽는"] || 0) > 0) A(`${fi["붓는"] ? "청동을 붓는 중" : "가마가 달아올랐다"} · ${Math.ceil(fi["굽는"])}초 남음 (곁이 따뜻하다)`, null, null, at, "none");
    else if (inv["거푸집"] && (inv["구리"] || 0) >= cu && (inv["주석돌"] || 0) >= tin && (inv["장작"] || 0) >= wood) A(`청동 붓기 (구리 ${cu} · 주석돌 ${tin} · 장작 ${wood})`, () => send({ t: "kiln_cast", id: st[0] }), "E", at, "cook");
    else if ((inv["구리돌"] || 0) >= ore && (inv["장작"] || 0) >= wood) A(`가마 지피기 (구리돌 ${ore} · 장작 ${wood})`, () => send({ t: "kiln_smelt", id: st[0] }), "E", at, "cook");
    else if (!fi["구리"]) A(`가마: 구리돌 ${inv["구리돌"] || 0}/${ore} · 장작 ${inv["장작"] || 0}/${wood} 있어야 지핀다`, null, null, at, "none");
    break;
  }
  // 새김 바위: 아는 발명을 그림으로 새기고, 남이 새긴 것을 읽어 배운다
  for (const st of S.structs) {
    if (st[1] !== "새김 바위" || dist(st[2], st[3], S.pos.x, S.pos.y) > 3.4) continue;
    const at = { x: st[2], y: st[3], kind: "struct" }, carved = Object.keys(st[5] || {}).filter((k) => recipes[k] && recipes[k].invent), knows = me.knows || [];
    const unknown = carved.filter((k) => !knows.includes(k)), cap = (S.balance || {})["carve.cap"] ?? 8;
    if (unknown.length) A(`바위 그림 읽기 · ${unknown.join("·")}`, () => send({ t: "carve_read", id: st[0] }), "E", at, "loot");
    const can = (inv["돌날"] || inv["청동 검"]) && carved.length < cap ? knows.filter((k) => recipes[k] && recipes[k].invent && !carved.includes(k)).slice(0, 3) : [];
    can.forEach((k, i) => A(`바위에 ${k} 새기기`, () => send({ t: "carve", id: st[0], r: k }), !unknown.length && i === 0 ? "E" : null, at, "teach"));
    if (!unknown.length && !can.length) A(carved.length ? `새김 바위 · ${carved.join("·")}` : "새김 바위 · 아직 아무것도 없다", null, null, at, "none");
    break;
  }
  // 봉화대: 장작과 마른풀로 불을 올린다
  for (const st of S.structs) {
    if (st[1] !== "봉화대" || dist(st[2], st[3], S.pos.x, S.pos.y) > 3.4) continue;
    const at = { x: st[2], y: st[3], kind: "struct" }, fi = st[5] || {}, wood = (S.balance || {})["beacon.wood"] ?? 4;
    const spark = inv["라이터"] || inv["부싯돌"] || inv["횃불"];
    if ((fi["타는"] || 0) > 0) A(`봉화가 타오른다 · ${Math.ceil(fi["타는"])}초`, null, null, at, "none");
    else if ((inv["장작"] || 0) >= wood && inv["마른풀"] && spark) A(`봉화 올리기 (장작 ${wood} · 마른풀 1)`, () => send({ t: "beacon_light", id: st[0] }), "E", at, "light");
    else A(`봉화대: 장작 ${inv["장작"] || 0}/${wood} · 마른풀 ${inv["마른풀"] || 0}/1${spark ? "" : " · 불씨(부싯돌·라이터)"} 있어야 올린다`, null, null, at, "none");
    break;
  }
  // 술독: 쌀밥·누룩·물을 안치고, 다 익으면 막걸리를 뜬다
  for (const st of S.structs) {
    if (st[1] !== "술독" || dist(st[2], st[3], S.pos.x, S.pos.y) > 3.4) continue;
    const at = { x: st[2], y: st[3], kind: "struct" }, fi = st[5] || {};
    if (fi["막걸리"]) A(`술독에서 막걸리 ${fi["막걸리"]}사발 뜨기`, () => send({ t: "brew_take", id: st[0] }), "E", at, "loot");
    else if ((fi["익음"] || 0) >= ((S.balance || {})["ddj.lo"] ?? 85)) A(`밥알이 동동! 동동주 뜨기 (${Math.floor(fi["익음"])}%)`, () => send({ t: "ddj_scoop", id: st[0] }), "E", at, "loot");   // 806장
    else if ((fi["익음"] || 0) > 0) A(`술이 괴는 중 · ${Math.floor(fi["익음"])}%`, null, null, at, "none");
    else if ((inv["쌀밥"] || 0) >= 2 && inv["누룩"] && inv["물 토기"]) A("술 빚기 (쌀밥 2 · 누룩 1 · 물 토기 1)", () => send({ t: "brew_put", id: st[0] }), "E", at, "cook");
    else A(`술독: 쌀밥 ${inv["쌀밥"] || 0}/2 · 누룩 ${inv["누룩"] || 0}/1 · 물 토기 ${inv["물 토기"] || 0}/1`, null, null, at, "none");
    break;
  }
  // 장독: 메주와 물을 담그고, 다 익으면 된장을 푼다
  for (const st of S.structs) {
    if (st[1] !== "장독" || dist(st[2], st[3], S.pos.x, S.pos.y) > 3.4) continue;   // 장독: 담그기·뚜껑(285장)·푸기
    const at = { x: st[2], y: st[3], kind: "struct" }, fi = st[5] || {}, cap = (S.balance || {})["jang.cap"] ?? 3;
    const rainNow = S.wx && ["rain", "storm"].includes(S.wx.w), darkNow = ((S.snaps[S.snaps.length - 1] || {}).dark || 0) > 0.45;   // 285장 비설거지
    if (fi["열림"]) A(rainNow ? "비설거지! 장독 뚜껑 닫기" : `장독 뚜껑 닫기${darkNow ? " (밤이슬 막기)" : ""}${st[4] !== S.me.id ? " (이웃 장독)" : ""}`, () => send({ t: "jd_close", id: st[0] }), rainNow || darkNow || GUIDE.cur === "jdsun" ? "E" : null, at, "store");
    else if ((fi["익음"] || 0) > 0 && st[4] === S.me.id && !rainNow && !darkNow) A("장독 뚜껑 열어 볕 쬐기 (더 빨리 익는다)", () => send({ t: "jd_open", id: st[0] }), GUIDE.cur === "jdsun" ? "E" : null, at, "store");
    if (fi["된장"]) A(`장독에서 된장 ${fi["된장"]}덩이 푸기`, () => send({ t: "jang_take", id: st[0] }), "E", at, "loot");
    else if ((fi["익음"] || 0) > 0) A(`장이 익는 중 · ${Math.floor(fi["익음"])}% (메주 ${fi["메주"] || 0})`, null, null, at, "none");
    else if (inv["메주"] && inv["물 토기"]) A(`장 담그기 (메주 ${Math.min(inv["메주"], cap)} · 물 토기 1)`, () => send({ t: "jang_put", id: st[0] }), "E", at, "cook");
    else A(`장독: 메주 ${inv["메주"] || 0} · 물 토기 ${inv["물 토기"] || 0} 있어야 담근다`, null, null, at, "none");
    break;
  }
  // 마을 종: 치면 가까운 호랑이가 달아나고 잠든 이웃이 깬다
  for (const st of S.structs) {
    if (st[1] !== "마을 종" || dist(st[2], st[3], S.pos.x, S.pos.y) > 2.9) continue;
    const near = (S.tigers || []).some((t) => t[4] !== "trapped" && dist(t[1], t[2], st[2], st[3]) < ((S.balance || {})["bell.range"] ?? 70));
    A(near ? "마을 종 치기! 호랑이를 쫓는다" : "마을 종 치기", () => send({ t: "bell_ring", id: st[0] }), near ? "E" : null, { x: st[2], y: st[3], kind: "struct" }, near ? "revive" : "village");
    break;
  }
  // 함정: 생고기 미끼 놓기
  for (const st of S.structs) {
    if (st[1] !== "함정" || dist(st[2], st[3], S.pos.x, S.pos.y) > 3.4) continue;
    const at = { x: st[2], y: st[3], kind: "struct" }, fi = st[5] || {};
    if (!fi["미끼"] && inv["생고기"]) A("함정에 생고기 미끼 얹기", () => send({ t: "trap_bait", id: st[0] }), "E", at, "store");
    else if (!fi["미끼"]) A("함정: 미끼가 없다 (생고기를 얹어 두면 밤에 호랑이가 온다)", null, null, at, "none");
    else A("함정: 미끼가 놓여 있다. 밤엔 불가에서 기다리자", null, null, at, "none");
    break;
  }
  // 구덩이에 빠진 호랑이: 창 거리(앞발 밖)에서 찌르거나 활로
  { let tg = null, bd = 40; for (const t of S.tigers || []) { if (t[4] !== "trapped") continue; const d = dist(t[1], t[2], S.pos.x, S.pos.y); if (d < bd) { bd = d; tg = t; } }
    if (tg) {
      const at = { x: tg[1], y: tg[2], kind: "tiger", tid: tg[0] }, w = inv["청동 검"] ? "청동 검" : inv["돌창"] ? "돌창" : inv["돌도끼"] ? "돌도끼" : null;
      if (inv["활"] && (inv["화살"] || inv["깃 화살"]) && bd < 16) A(`활 쏘기: 구덩이 속 호랑이 ${Math.round(bd)}m`, () => send({ t: "shoot" }), "R", at, "shoot");
      if (w && bd <= (w !== "돌도끼" ? 3.0 : 2.2)) A(`${w}으로 구덩이 속 호랑이 찌르기`, () => send({ t: "attack" }), "F", at, "stab");
      else if (w || (inv["활"] && (inv["화살"] || inv["깃 화살"]))) A(`구덩이에 빠진 호랑이에게 다가가기 (${w === "돌도끼" ? "앞발 조심" : "앞발 거리 밖에서"})`, () => startAuto(at), null, at, "sneak");
    }
  }
  // 강가: 빈 토기에 물 긷기
  if (inv["숫돌"] && ["쇠도끼", "구리 도끼", "돌도끼", "청동 낫", "돌날"].some((b) => inv[b]) && (me.sutLeft || 0) < ((S.balance || {})["sut.again"] ?? 120) && (nearRiver(S.pos.x, S.pos.y) || inv["물 토기"])) A(`숫돌에 날 갈기${nearRiver(S.pos.x, S.pos.y) ? "" : " (물 토기)"}`, () => send({ t: "sut_sharpen" }), GUIDE.cur === "sutsharpen" ? "E" : null, null, "craft");   // 245장
  if (me.hmOpen && !me.hmDone && inv["돌괭이"] && nearRiver(S.pos.x, S.pos.y)) A("호미 씻어 걸기 (호미씻이)", () => send({ t: "hm_wash" }), GUIDE.cur === "hmwash" ? "E" : null, { x: S.pos.x, y: S.pos.y, kind: "river" }, "gather");   // 242장
  const potForCraft = !!(GUIDE.craftName && recipes[GUIDE.craftName] && ((recipes[GUIDE.craftName].need || {})["토기"] || (recipes[GUIDE.craftName].upgrade_need || {})["토기"]) && !(GUIDE.target && GUIDE.target.kind === "river"));   // 재미 시험 46: 나무집에 쓸 토기를 들고 강가 진흙이 다 떨어진 뒤 E → 강물을 길어 토기를 또 구웠다
  if (inv["토기"] && nearRiver(S.pos.x, S.pos.y) && !potForCraft) { const at = { x: S.pos.x, y: S.pos.y, kind: "river" }; A(inv["물지게"] && inv["토기"] >= 2 ? `물지게로 강물 긷기 (토기 ${Math.min(inv["토기"], (S.balance || {})["mulji.n"] ?? 2)}개)` : "토기에 강물 긷기", () => send({ t: "draw" }), "E", at, "gather"); }
  if (S.wx && S.wx.otter && me.otterPickOpen) { const o = S.wx.otter, bx = o[0] + o[2] * 3.0; if (dist(bx, o[1], S.pos.x, S.pos.y) <= ((S.balance || {})["otter.reach"] ?? 4) - 0.3) A("수달이 늘어놓은 물고기 하나 줍기 (달제어)", () => send({ t: "otter_pick" }), GUIDE.cur === "otterpick" ? "E" : null, { x: bx, y: o[1], kind: "river" }, "gather"); }   // 257장
  // 낚시: 여름·가을엔 강가에서, 겨울엔 언 강에 구멍을 뚫고
  if (nearRiver(S.pos.x, S.pos.y, 3)) {
    const at = { x: S.pos.x, y: S.pos.y, kind: "river" };
    if (S.wx && S.wx.season === "겨울") {
      let hole = null, bd = 2.6; for (const st of S.structs) { if (st[1] !== "얼음 구멍") continue; const d = dist(st[2], st[3], S.pos.x, S.pos.y); if (d < bd) { bd = d; hole = st; } }
      const tool = inv["돌도끼"] ? "돌도끼" : inv["돌창"] ? "돌창" : inv["돌"] ? "돌" : null;
      if (hole && inv["낚싯대"]) A("얼음 구멍에 낚싯줄 드리우기", () => send({ t: "fish", id: hole[0] }), "E", { x: hole[2], y: hole[3], kind: "struct" }, "gather");
      if (!hole && (inv["돌도끼"] || inv["구리 도끼"] || inv["쇠도끼"]) && GUIDE.cur === "icecut") A("도끼로 얼음을 깨 얼음덩이 떠내기", () => send({ t: "ice" }), "E", at, "gather");
      else if (!hole && tool && (inv["낚싯대"] || GUIDE.cur === "icefish")) A(`${tool}(으)로 얼음 깨서 구멍 뚫기`, () => send({ t: "ice" }), inv["낚싯대"] ? "E" : null, at, "gather");
      else if (!hole && inv["낚싯대"]) A("얼음을 깰 돌이나 도끼가 없다", null, null, at, "none");
    } else if (inv["낚싯대"] && !(S.wx && S.wx.wcc) && !me.wcToday && curPeople().some((q) => q[0] !== me.id && dist(q[1], q[2], S.pos.x, S.pos.y) < ((S.balance || {})["wc.call"] ?? 40))) { A("낚시 대회 열기 (가장 큰 놈이 이긴다)", () => send({ t: "wc_open" }), null, at, "join"); A("강에 낚싯줄 드리우기", () => send({ t: "fish" }), null, at, "gather"); }   // 483장
    else if (inv["낚싯대"]) A(inv["집어등"] && ((S.snaps[S.snaps.length - 1] || {}).dark || 0) > 0.5 ? "집어등 켜고 강에 낚싯줄 드리우기" : "강에 낚싯줄 드리우기", () => send({ t: "fish" }), null, at, "gather");   // 집어등 (357장)
  }
  // 터: 모자란 재료를 보탠다 (누구든)
  for (const st of S.structs) {
    if (st[1] !== "터" || dist(st[2], st[3], S.pos.x, S.pos.y) > 3.2) continue;
    const sid = st[0], at = { x: st[2], y: st[3], kind: "struct" }, r = recipes[st[7]];
    if (!r) break;
    const need = st[8] && r.upgrade_need ? r.upgrade_need : r.need;
    let any = false;
    for (const [it, n] of Object.entries(need)) {
      const left = n - (st[5][it] || 0); if (left <= 0) continue;
      const have = (inv[it] || 0) + (it === "끈" ? inv["넥타이"] || 0 : 0);
      if (have > 0) { any = true; A(`터에 ${it} 보태기 (${Math.min(have, left)}/${left})`, () => { send({ t: "site_give", id: sid, item: it, n: left }); if (st[4] !== S.me.id) GUIDE.helped = true; }, null, at, "store"); }
    }
    if (!any) A(`${st[7]} 터: ${Object.entries(need).filter(([it, n]) => (st[5][it] || 0) < n).map(([it, n]) => `${it} ${n - (st[5][it] || 0)}`).join(", ")} 모자람`, null, null, at, "none");
    if (st[4] === S.me.id) A("터 거두기 (모은 재료는 땅에 남는다)", () => send({ t: "site_cancel", id: sid }), null, at, "none");
    break;
  }
  // 창고: 곁에 둘이면 안내가 가리킨 것, 자리 남은 것, 가까운 것부터 (재미 시험 52: 붙어 선 꽉 찬 창고에 넣기를 눌러 아무것도 안 들어가고 하루를 서 있었다)
  const gtS = GUIDE.target && GUIDE.target.kind === "struct" ? GUIDE.target : null;
  const storeOpen = (st) => st[4] === me.id || (st[6] && st[6] === me.village) || (me.spouse && me.spouse[0] != null && me.spouse[0] === st[4]);   // 재미 시험: r34 186일째 죽은 앞사람의 잠긴 창고에 "망태기 꺼내 메기"를 띄워 "잠겨 있다" 11번 (서버 may_use 와 같게)
  const storesNear = S.structs.filter((st) => st[1] === "창고" && storeOpen(st) && dist(st[2], st[3], S.pos.x, S.pos.y) <= 3.2).map((st) => [st, (storeRoom(st) > 0 ? 0 : 2) + (gtS && dist(gtS.x, gtS.y, st[2], st[3]) < 0.5 ? 0 : 1) + dist(st[2], st[3], S.pos.x, S.pos.y) / 10]).sort((a, b) => a[1] - b[1]).map((e) => e[0]);
  for (const st of storesNear) {
    const sid = st[0], at = { x: st[2], y: st[3], kind: "struct" };
    if (["draw", "water", "beansow", "bap"].includes(GUIDE.cur)) for (const [it, k] of [["토기", 1], ["콩", 2], ["조", 2]]) if (st[5][it] && (inv[it] || 0) < k && !(it === "토기" && inv["물 토기"])) A(`창고에서 ${it} 꺼내기 (${st[5][it]})`, () => send({ t: "store_take", id: sid, item: it, n: Math.min(st[5][it], it === "토기" ? 1 : 6) }), null, at, "store");   // 한여름 밭에 쓸 것
    if (GUIDE.fetch && !bagFull(me) && st[4] === me.id && st[5][GUIDE.fetch[0]]) { const [it, n] = GUIDE.fetch; A(`창고에서 ${it} ${n}개 꺼내기 · 만들 재료`, () => send({ t: "store_take", id: sid, item: it, n }), null, at, "store"); }
    if (st[5]["씨앗"] && ["sow", "seed"].includes(GUIDE.cur)) A(`창고에서 씨앗 꺼내기 (${st[5]["씨앗"]})`, () => send({ t: "store_take", id: sid, item: "씨앗", n: st[5]["씨앗"] }), null, at, "store");
    // 재미 시험 72: 안내는 17시 반(tod 1650)부터 저녁거리를 꺼내라는데 단추는 어두워져야 떠서(또 열매 하나 들었으면 안 떠서), 창고 곁에서 엉뚱한 장작 꺼내기·넣기를 되풀이
    if (!bagFull(me) && !inv["수레"] && st[5]["수레"]) A(`창고에서 수레 꺼내 끌기 (가방 +${(S.balance || {})["tools.cart_bonus"] ?? 20}칸)`, () => send({ t: "store_take", id: sid, item: "수레", n: 1 }), null, at, "store");   // 재미 시험: r34 326일째 수레(+20칸)를 창고에 넣어 둔 채 봉화대 재료로 "더 들 수 없다" 72번
    if (!bagFull(me) && !inv["망태기"] && st[5]["망태기"]) A(`창고에서 망태기 꺼내 메기 (가방 +${(S.balance || {})["mt.cap"] ?? 6}칸)`, () => send({ t: "store_take", id: sid, item: "망태기", n: 1 }), null, at, "store");   // 재미 시험 81
    if (!bagFull(me) && (me.hunger < 30 || (me.hunger < 60 && (((S.snaps[S.snaps.length - 1] || {}).dark || 0) > 0.25 || GUIDE.eveKeep)))) { const readyN = foods.reduce((a, k) => a + (["콩", "조", "생고기", "씨앗"].includes(k) ? 0 : (inv[k] || 0)), 0), more = me.hunger + readyN * 25 < 75; const it = foods.find((k) => st[5][k] && (!inv[k] || more) && (!["콩", "조", "생고기"].includes(k) || me.hunger < 15)); if (it) A(`창고에서 ${it} 꺼내기 · ${me.hunger < 30 ? "배고플 때" : "밤에 먹을 것"} (${st[5][it]})`, () => send({ t: "store_take", id: sid, item: it, n: Math.min(2, st[5][it]) }), null, at, "store"); }
    { const gt = GUIDE.target, gw = gt && gt.kind === "struct" && dist(gt.x, gt.y, st[2], st[3]) < 1 && /^(\S+) 꺼내$/.exec(gt.want || ""), nightWood = !inv["장작"] && !inv["나뭇가지"] && ((S.snaps[S.snaps.length - 1] || {}).dark || 0) > 0.2;   // 재미 시험 121: 안내는 "나뭇가지 꺼내"(종 곁 불 땔감)인데 단추는 어두워져야 떠서 창고 앞에서 엉뚱한 넣기만 눌렀다
      if (gw && !bagFull(me) && st[5][gw[1]] && !foods.includes(gw[1]) && !(nightWood && ["장작", "나뭇가지"].includes(gw[1]))) { const it = gw[1]; A(`창고에서 ${it} 꺼내기 (${st[5][it]})`, () => send({ t: "store_take", id: sid, item: it, n: Math.min(it === "장작" ? 4 : 8, st[5][it]) }), null, at, "store"); } }
    if (!bagFull(me) && !inv["장작"] && !inv["나뭇가지"] && ((S.snaps[S.snaps.length - 1] || {}).dark || 0) > 0.2) for (const it of ["장작", "나뭇가지"]) if (st[5][it]) { A(`창고에서 ${it} 꺼내기 · 밤 땔감 (${st[5][it]})`, () => send({ t: "store_take", id: sid, item: it, n: Math.min(it === "장작" ? 4 : 8, st[5][it]) }), null, at, "store"); break; }
    { const jtm = (S.balance || {})["jt.max"] ?? 2; if ((st[5]["튕긴 쥐덫"] || 0) > 0) A(`튕긴 쥐덫 다시 세우기`, () => send({ t: "jt_set", id: sid }), "E", at, "store"); else if (inv["쥐덫"] && (st[5]["쥐덫"] || 0) < jtm) A(`창고에 쥐덫 놓기 (${st[5]["쥐덫"] || 0}/${jtm})`, () => send({ t: "jt_set", id: sid }), GUIDE.cur === "jtset" ? "E" : null, at, "store"); }   // 312장
    if (inv["가마니"] && (st[5]["가마니"] || 0) < ((S.balance || {})["gamani.max"] ?? 3)) A(`창고에 가마니 깔기 (칸 +${(S.balance || {})["gamani.room"] ?? 25}, ${st[5]["가마니"] || 0}장)`, () => send({ t: "gamani_lay", id: sid }), GUIDE.cur === "gamanilay" ? "E" : null, at, "store");
    if (!bagFull(me)) for (const it of Object.keys(st[5]).filter((k) => k !== "가마니").slice(0, 4)) A(`창고에서 ${it} 꺼내기 (${st[5][it]})`, () => send({ t: "store_take", id: sid, item: it, n: 1 }), null, at, "setting");   /* 재미 시험: r34 332일째 창고 앞 E 가 아무 짐(방아깨비·모시풀·우산)이나 하나씩 꺼내 가방을 채움 → 아무거나 꺼내기는 E 맨 뒤 */
    if (["grain", "seedkeep"].includes(GUIDE.cur)) for (const it of ["조", "콩", "씨앗"]) if (inv[it]) A(`창고에 ${it === "씨앗" || GUIDE.cur === "seedkeep" ? "씨앗 갈무리로" : "곡식으로"} ${it} ${inv[it]}개 넣기`, () => send({ t: "store_put", id: sid, item: it, n: inv[it] }), null, at, "store");
    const foodLater = [];
    if (["stock", "prep", "spring", "prep9", "icefish", "thaw"].includes(GUIDE.cur)) { let keep = GUIDE.eveKeep ? 2 : 0; for (const it of [...foods, "생고기"]) { if (!inv[it]) continue; const k = it === "생고기" ? 0 : Math.min(keep, inv[it]), n = inv[it] - k; keep -= k; if (n > 0) { const fa = () => A(`창고에 겨울 먹을거리로 ${it} ${n}개 넣기`, () => send({ t: "store_put", id: sid, item: it, n }), null, at, "store"); if (bagFull(me)) foodLater.push(fa); else fa(); } } }   // 재미 시험 50: 가방이 꽉 차 짐 풀러 왔는데 열매 하나만 넣고 돌아서기를 되풀이 → 꽉 찼으면 큰 짐 넣기가 먼저   // 재미 시험 49: 해 질 녘 밤에 먹을 열매를 꺼내면 곧장 겨울 먹을거리로 도로 넣기를 쉰 번 → 저물면 둘은 가방에 남긴다
    if (S.selItem && inv[S.selItem]) { const it = S.selItem; A(`창고에 ${it} 모두 넣기`, () => send({ t: "store_put", id: sid, item: it, n: inv[it] }), null, at, "store"); }
    else { // 고르지 않았으면 많이 든 재료부터 바로 넣게 한다 (손에 드는 도구는 빼고)
      const KEEP = ["망태기", "수레", "조가비", "말", "달구지", "지게", "곰가죽 옷", "북", "윷", "휴대폰", "사원증", "횃불", "돌창", "돌도끼", "활", "화살", "라이터", "호루라기", "씨앗", "돌괭이", "토기", "물 토기", "콩", "삼 줄기", "실", "구리", "구리 도끼", "쇠도끼", "쇠", "사철", "밧줄", "굴림목", "볍씨", "삼베", "삼베 자루", "삼베옷", "가죽옷", "털신", "나막신", "설피", "뼈바늘", "구리돌", "약탕", "부싯돌", "가루", "주석돌", "청동", "거푸집", "청동 검", "청동 거울", "메주", "된장", "소금", "소금 흙", "절인 고기", "자반", "짚신", "지도", "낚싯대", "흙피리"];
      const rc = GUIDE.craftName && recipes[GUIDE.craftName], need = (rc && (!rc.place || GUIDE.craftName === "물독" || ["beacon", "carving", "net", "paddy", "mill", "bridge"].includes(rc.place)) && rc.need) || (["beaconfuel", "beaconlight", "beaconcall"].includes(GUIDE.cur) ? { "장작": (S.balance || {})["beacon.wood"] ?? 4, "마른풀": 1 } : {});   // 집에서 먼 곳에 짓는 것(봉화대·물레방아 등)의 재료, 봉화 땔감도 들고 간다   // 지금 만들려는 것(수레 등)에 드는 만큼은 들고 있게
      const kc = GUIDE.keepCraft && GUIDE.keepCraft[0] === GUIDE.cur && recipes[GUIDE.keepCraft[1]];   // 지금 단계에서 만들려던 것의 재료도 남긴다
      const needK = Object.assign({}, need); for (const [k, v] of Object.entries(Object.assign(roofKeep(me), stepKeep()))) needK[k] = Math.max(needK[k] || 0, v); if (inv["부싯돌"] && !inv["돌날"] && !inv["돌도끼"]) needK["돌"] = Math.max(needK["돌"] || 0, 1); if (!me.torch && !me.lighter && !inv["성냥"] && !inv["솔방울"] && !inv["낙엽"] && !inv["솔가리"]) needK["마른풀"] = Math.max(needK["마른풀"] || 0, 1);   /* 재미 시험: r34 스물두째 379일째 "불쏘시개가 없다"로 창고 마른풀을 꺼내면 E 가 도로 넣기를 33번 → 불쏘시개 하나는 지닌다 (guide lightMissing 과 같게) */   /* 재미 시험 91: 불 칠 돌 하나를 넣었다 꺼냈다 되풀이 */ if (kc && kc.need) for (const [it, n] of Object.entries(kc.need)) needK[it] = Math.max(needK[it] || 0, n);   /* 이 줄은 앞 // 주석에 묻혀 안 돌던 것 */
      if (rc && rc.need) for (const [it, n] of Object.entries(rc.need)) if ((inv[it] || 0) < n && recipes[it] && recipes[it].need) for (const [s, k] of Object.entries(recipes[it].need)) needK[s] = Math.max(needK[s] || 0, k);   // run34 244일째: 모자란 재료(토기)를 만들 재료(진흙)를 꺼냈다 도로 넣기를 되풀이했다
      const roofTight = bagFull(me) && (roofKeep(me)["마른풀"] || 0) > (inv["마른풀"] || 0);   // run34 486일째: 지붕 고칠 마른풀 자리가 없으면 당장 안 쓰는 것은 창고로
      const KEEP_N = { "망태기": 1, "수레": 1, "삼베 자루": 1, "지게": 1, "돌도끼": 1, "구리 도끼": 1, "쇠도끼": 1, "돌괭이": 1, "활": 1, "가죽옷": 1, "횃불": 2, "부싯돌": 1, "콩": ["jangbean", "meju"].includes(GUIDE.cur) ? 12 : 4, "휴대폰": 1, "사원증": 1, "돌창": 1, "씨앗": 6, "볍씨": 6, "화살": 5 };   // run34 460~463일째: 화살 10개를 다 지니려 해 가방(24칸)이 지니는 것으로 꽉 차 "창고에 넣기" 앞에서 나흘 맴돎 → 화살은 다섯만   // 지니는 것이라도 이만큼 넘으면 창고로 (가방이 이것들로 꽉 차지 않게)   // 재미 시험 81: r34 127일째 망태기(가방 +칸)를 창고에 넣어 가방이 24칸으로 줄고, 남은 것(돌도끼 둘·가죽옷 둘·횃불 등)은 모두 '지니는 것'이라 "넣을 것이 없다"로 창고 앞에서 세 시간 → 망태기는 지니고, 도구·옷은 하나만 지닌다
      let eve = GUIDE.eveKeep ? 2 : 0; const eveK = {}; for (const it of foods) if (eve > 0 && inv[it] && !["생고기", "콩", "조", "씨앗"].includes(it) && !riskyBite(it, me)) { eveK[it] = Math.min(eve, inv[it]); eve -= eveK[it]; }   // 저녁에 꺼낸 밤참은 남긴다 (guide readyN 과 같게: 재미 시험 r34 315일째 씨콩 둘이 밤참 몫을 차지해 꺼낸 찔레순을 도로 넣기↔꺼내기 25번)
      const craftTight = bagFull(me) && ((rc && rc.need && Object.entries(rc.need).some(([it, n]) => (inv[it] || 0) < n)) || (typeof stepKeep === "function" && Object.entries(stepKeep()).some(([it, n]) => (inv[it] || 0) < n)));   // 고인돌 세우기(진흙 2/4)처럼 만들기 아닌 단계 재료도 (재미 시험: 꽉 찬 가방에 밧줄·굴림목을 쥔 채 창고 앞 40초)   // 재미 시험 128: r34 열두째 222일째 물독(진흙 8·마른풀 2)에 마른풀 한 칸이 모자라는데 지니는 것(콩 4·화살 4…)만으로 꽉 차 창고 앞에서 "넣을 것이 없다"로 멈춤
      if (roofTight || craftTight) for (const it of ["씨앗", "볍씨", "화살", "콩", "소금", "낚싯대", "뼈바늘", "삼 줄기", "실", "구리", "쇠", "사철", "밧줄", "굴림목", "구리돌", "주석돌", "가루"]) if (!needK[it]) KEEP_N[it] = 0;
      const keepOf = (it) => Math.max(needK[it] || 0, eveK[it] || 0, KEEP.includes(it) ? (KEEP_N[it] ?? Infinity) : 0);
      const put = Object.entries(inv).map(([it, n]) => [it, n - keepOf(it)]).filter(([, n]) => n > 0).sort((a, b) => b[1] - a[1]).slice(0, 2);
      { const all = Object.entries(inv).map(([it, n]) => [it, n - keepOf(it)]).filter(([, n]) => n > 0);   // 재미 시험 82: r34 수레 하나에 사흘 — 가방이 차면 한 가지만 넣고 다시 나갔다가 또 차서 돌아오기를 되풀이 → 가방이 차면 남는 것을 한 번에
        if (bagFull(me) && all.length > 1 && storeRoom(st) > 0) A(`창고에 남는 것 모두 넣기 (${all.length}가지)`, () => { let room = storeRoom(st); for (const [it] of all) { const k = Math.min(room, ((S.me && S.me.inv[it]) || 0) - keepOf(it)); if (k > 0) { send({ t: "store_put", id: sid, item: it, n: k }); room -= k; } if (room <= 0) break; } }, null, at, "store"); }   // 창고 자리만큼만 (재미 시험: 자리 몇 칸에 열두 가지를 보내 "창고가 가득 찼다" 열두 번)
      if (put.length && storeRoom(st) <= 0) A("창고가 가득 찼다 · 넣을 자리가 없다", null, null, at, "none");   /* 재미 시험: r34 스물두째 384일째 꽉 찬 창고에 "진흙 5개 넣기" 단추가 떠 25번 "창고가 가득 찼다" */
      else for (const [it, n] of put) A(`창고에 ${it} ${n > 1 ? n + "개 " : ""}넣기`, () => { const k = Math.min(n, ((S.me && S.me.inv[it]) || 0) - keepOf(it)); if (k > 0) send({ t: "store_put", id: sid, item: it, n: k }); }, null, at, "store");   // run34 245일째: 같은 단추를 두 번 눌러 남겨 둘 나뭇가지까지 넣고, 다시 꺼내 가방이 차기를 되풀이했다
      if (!put.length) A("창고에 넣을 것이 없다", null, null, at, "none");
    }
    for (const fa of foodLater) fa();
    break;
  }
  // 창·도끼로 짐승 찌르기 (멀면 살금살금 다가가는 법을 알려 준다)
  if (inv["돌창"] || inv["돌도끼"] || inv["청동 검"]) {
    let near = null, bd = 12;
    for (const a of S.animals) { const d = dist(a[2], a[3], S.pos.x, S.pos.y); if (d < bd) { bd = d; near = a; } }
    if (near) {
      const nm = ANIMAL_NM[near[1]] || "짐승", at = { x: near[2], y: near[3], kind: "animal", aid: near[0] }, w = inv["청동 검"] ? "청동 검" : inv["돌창"] ? "돌창" : "돌도끼";
      if (near[1] === "horse" && !inv["말"]) { if (bd <= ((S.balance || {})["horse.reach"] ?? 3)) { if (inv["콩"]) A("들말에게 콩 건네기 · 길들이기", () => send({ t: "horse_feed", id: near[0] }), "E", at, "cook"); } else if (inv["콩"]) A("들말에게 콩을 쥐고 살금살금 다가가기", () => startAuto(at), null, at, "sneak"); }
      if (near[1] === "horse" && !(GUIDE.cur || "").startsWith("hunt")) {} else if (bd <= (w !== "돌도끼" ? 3.2 : 2.4)) A(`${w}으로 ${nm} 찌르기`, () => send({ t: "attack" }), "F", at, "stab");
      else A(near[1] === "bear" ? (near[5] ? "반달곰 · 겨울잠을 잔다. 깨우지 말자" : "반달곰 · 가까이 가면 덮친다! 활로 멀리서") : near[1] === "boar" ? `멧돼지 · 가까이 가면 들이받는다! 다가가 찌르기` : `${nm}에게 살금살금 다가가기 (Ctrl·조이스틱 살짝)`, () => startAuto(at), null, at, "sneak");
    }
  }
  // 활
  if (inv["활"] && (inv["화살"] || inv["깃 화살"])) {
    let near = null, bd = ((S.balance || {})["hunt.bow_range"] ?? 20) * (inv["각궁"] ? ((S.balance || {})["gak.range"] ?? 1.5) : 1);
    for (const a of S.animals) { const d = dist(a[2], a[3], S.pos.x, S.pos.y); if (d < bd) { bd = d; near = a; } }
    if (near) { const aid = near[0]; A(`${inv["각궁"] ? "각궁" : "활"} 쏘기: ${ANIMAL_NM[near[1]] || "짐승"} ${Math.round(bd)}m`, () => send({ t: "shoot", id: aid }), "R", { x: near[2], y: near[3], kind: "animal", aid }, "shoot"); }
  }
  for (const it of ["나물무침", "나물"]) if (inv[it] && S.wx && S.wx.season === "봄" && (me.namul || 0) < 60 && me.hunger < 95) { A(`${it} 먹기 (춘곤이 가시고 일이 빨라진다)`, () => send({ t: "use", item: it }), GUIDE.cur === "namuleat" ? "E" : null, null, "eat"); break; }
  if (me.bmulHere) A("보물 파기 (여기다!)", () => send({ t: "bmul_dig" }), "E", null, "dig");   // 445장 보물찾기
  if (inv["보물쪽지"] && (inv["조가비"] || 0) >= ((S.balance || {})["bmul.shells"] ?? 5)) A(`보물 숨기기 (조가비 ${(S.balance || {})["bmul.shells"] ?? 5}개 묻고 쪽지 돌리기)`, () => send({ t: "use", item: "보물쪽지" }), GUIDE.cur === "bmulhide" ? "E" : null, null, "join");
  if (inv["줄넘기"]) { const jr = (S.balance || {})["jr.r"] ?? 5, crew = curPeople().filter((q) => q[0] !== me.id && dist(q[1], q[2], S.pos.x, S.pos.y) <= jr).length; if ((me.stamina || 0) >= ((S.balance || {})["jr.stamina"] ?? 15) && (crew >= 2 || GUIDE.cur === "jrjump" || (S.wx && S.wx.season === "겨울" && me.warmth < 50))) A(crew >= 2 ? `꼬마야 꼬마야 단체 줄넘기 (${crew + 1}명)` : `줄넘기 넘기${me.jrBest ? ` (최고 ${me.jrBest}번)` : ""}`, () => send({ t: "use", item: "줄넘기" }), GUIDE.cur === "jrjump" ? "E" : null, null, "join"); }   // 444장
  if (inv["도시락"] && (me.hunger < 70 || GUIDE.cur === "dosieat")) A(me.dosiOut && ((S.snaps[S.snaps.length - 1] || {}).dark || 0) < 0.3 ? "도시락 열기 (들밥!)" : "도시락 열기", () => send({ t: "use", item: "도시락" }), GUIDE.cur === "dosieat" && me.dosiOut ? "E" : null, null, "eat");   // 443장
  if (inv["엽총"] && inv["탄약"]) {   // 442장: 엽총 쏘기
    const gr = (S.balance || {})["gun.range"] ?? 25, near = (l, i, j) => (l || []).some((t) => dist(t[i], t[j], S.pos.x, S.pos.y) < gr);
    const tg = near(S.tigers, 1, 2), bd = me.bdtWarn && dist(me.bdtWarn[0], me.bdtWarn[1], S.pos.x, S.pos.y) < gr, an = near(S.animals, 2, 3);
    if (me.gunWait > 0) { if (tg || bd) A(`탄약 재는 중 (${Math.ceil(me.gunWait)}초)`, null, null, null, "none"); }
    else if (tg || bd || an || GUIDE.cur === "gunshoot") A(tg ? "엽총으로 호랑이 쏘기 (탕!)" : bd ? "엽총으로 산적 쫓기 (탕!)" : an ? "엽총으로 짐승 쏘기 (탕!)" : "엽총 쏘기 (탕!)", () => send({ t: "use", item: "엽총" }), tg || bd || (an && GUIDE.cur === "gunshoot") ? "E" : null, null, tg || bd ? "revive" : "stab");
  }
  if (inv["폭죽"]) { const hr = (S.balance || {})["hy.r"] ?? 45, tg = (S.tigers || []).find((t) => t[4] !== "trapped" && dist(t[1], t[2], S.pos.x, S.pos.y) < hr * 0.8), lit = (me.torch || 0) > 0 || (me.lighter || 0) > 0 || S.fires.some((f) => f[4] && dist(f[1], f[2], S.pos.x, S.pos.y) < 3); if (lit && (tg || (S.wx && (S.wx.seol || S.wx.daebo)) || GUIDE.cur === "hybang")) A(tg ? "폭죽 터뜨려 호랑이 쫓기 (펑!)" : "폭죽 터뜨리기 (펑!)", () => send({ t: "use", item: "폭죽" }), tg ? "E" : null, null, tg ? "revive" : "join"); }   // 316장
  if (inv["고약"] && me.hp < 80 && !(me.goyak > 0)) A(`고약 붙이기 (체력 ${Math.round(me.hp)} · 상처가 빨리 아문다)`, () => send({ t: "use", item: "고약" }), me.hp < 40 ? "E" : null, null, "revive");   // 254장
  if (inv["산삼"] && (me.hp < 50 || GUIDE.wantGinseng)) A(`산삼 먹기 (몸이 다 낫는다${me.hp < 50 ? ` · 체력 ${Math.round(me.hp)}` : ""})`, () => send({ t: "use", item: "산삼" }), null, null, "eat");
  // 돌팔매: 가까운 작은 짐승·참새 떼·메뚜기 떼
  if (inv["돌팔매"] && inv["돌"]) {
    const R = (S.balance || {})["sling.range"] ?? 12;
    let tgt = null, bd = R;
    for (const an of (S.animals || [])) { if (an[1] === "bear") continue; const d = dist(an[2], an[3], S.pos.x, S.pos.y); if (d < bd) { bd = d; tgt = ANIMAL_NM[an[1]] || "짐승"; } }
    for (const sp of (S.sp || [])) { const d = dist(sp[1], sp[2], S.pos.x, S.pos.y); if (!sp[3] && d < bd) { bd = d; tgt = "참새 떼"; } }
    for (const lc of (S.lc || [])) { const d = dist(lc[1], lc[2], S.pos.x, S.pos.y); if (d < bd) { bd = d; tgt = "메뚜기 떼"; } }
    if (tgt) A(`돌팔매: ${tgt} ${Math.round(bd)}m (돌 ${inv["돌"]})`, () => send({ t: "sling" }), null, null, "shoot");
  }
  // 벼락 맞은 나무: 부적 깎기
  for (const bt of (S.bt || [])) { if (dist(bt[1], bt[2], S.pos.x, S.pos.y) > ((S.balance || {})["bolt.reach"] ?? 3)) continue; const rid = bt[0]; A(inv["돌날"] || inv["청동 검"] ? "벼락부적 깎기 (벼락 맞은 나무)" : "벼락부적 깎기: 돌날이 있어야 한다", inv["돌날"] || inv["청동 검"] ? () => send({ t: "bolt_carve", rid }) : null, null, null, inv["돌날"] || inv["청동 검"] ? "story" : "none"); break; }
  // 매사냥: 나무 곁에서 부르기 · 먹이기 · 날리기
  {
    const bl = S.balance || {}, hfood = ["생고기", "고기", "구운 고기", "육포", "물고기"].find((k) => inv[k]);
    if (!inv["매"] && inv["매 장갑"] && hfood && typeof nearestRes === "function" && nearestRes("tree", 1, bl["hawk.tree"] ?? 5)) A(josa(`매 부르기 (${hfood}을(를) 흔든다)`), () => send({ t: "hawk_call" }), null, null, "story");
    const gmBank = S.pos && typeof riverX === "function" && Math.abs(S.pos.x - riverX(S.pos.y)) < riverW(S.pos.y) / 2 + (bl["gm.reach"] ?? 4) && !(S.wx && S.wx.season === "겨울");   // 가마우지 (294장)
    if (gmBank && !inv["가마우지"] && inv["물고기"]) A("가마우지 부르기 (물고기를 흔든다)", () => send({ t: "gm_call" }), GUIDE.cur === "gmcall" ? "E" : null, null, "gather");
    if (gmBank && inv["가마우지"]) A(me.gmRest > 0 ? `가마우지: 날개 말리는 중 (${me.gmRest}초)` : `가마우지 풀기 (고기잡이${inv["끈"] ? "" : " · 목에 맬 끈이 없다"})`, me.gmRest > 0 ? null : () => send({ t: "gm_fish" }), GUIDE.cur === "gmfish" && !(me.gmRest > 0) ? "E" : null, null, me.gmRest > 0 ? "none" : "gather");
    if (inv["매"] && hfood && me.hawkHungry) A(`매 먹이기 (${hfood})`, () => send({ t: "hawk_feed" }), null, null, "eat");
    if (inv["매"] && !me.hawkHungry && !me.hawkRest) {
      let an = null, bd = bl["hawk.range"] ?? 45;
      for (const a of (S.animals || [])) { if (a[1] !== "rabbit" && a[1] !== "pheasant") continue; const d = dist(a[2], a[3], S.pos.x, S.pos.y); if (d < bd) { bd = d; an = a; } }
      if (an) { const aid = an[0]; A(`매 날리기: ${ANIMAL_NM[an[1]] || "짐승"} ${Math.round(bd)}m`, () => send({ t: "hawk_fly", id: aid }), null, null, "shoot"); }
    }
  }
  // 돼지우리: 새끼 넣기·먹이 주기·잡기
  for (const st of S.structs) {
    if (st[1] !== "돼지우리" || dist(st[2], st[3], S.pos.x, S.pos.y) > 3.6) continue;
    const fi = st[5] || {}, at = { x: st[2], y: st[3], kind: "struct" }, bl = S.balance || {}, young = fi["새끼"] || 0, grown = fi["돼지"] || 0, food = Math.floor(fi["먹이"] || 0);
    const feed = ["비지", "도토리", "열매", "조", "콩", "버섯"].filter((k) => inv[k]);
    if (inv["멧돼지 새끼"] && young + grown < (bl["pig.cap"] ?? 6)) A(`우리에 새끼 넣기 (${inv["멧돼지 새끼"]})`, () => send({ t: "pig_put", id: st[0] }), "E", at, "store");
    if (feed.length && food < (bl["pig.feed_cap"] ?? 12) && young + grown) A(`구유에 ${feed.slice(0, 2).join("·")} 붓기 (먹이 ${food})`, () => send({ t: "pig_feed", id: st[0] }), inv["멧돼지 새끼"] ? null : "E", at, "store");
    if (grown) A(`돼지 잡기 (${grown}마리${grown <= 2 ? " · 한 쌍은 남겨야 새끼를 친다" : ""})`, () => send({ t: "pig_take", id: st[0] }), null, at, "loot");
    A(young + grown ? `돼지우리 · 돼지 ${grown} · 새끼 ${young}${young ? ` (${Math.floor(fi["자람"] || 0)}% 자람)` : ""} · 먹이 ${food}${food ? "" : " · 배고프다!"}` : "돼지우리 · 비었다 (봄·여름 멧돼지 곁 새끼)", null, null, at, "none");
    break;
  }
  // 표지 장대: 매듭 뜻 걸기 (내 것) · 읽기
  for (const st of S.structs) {
    if (st[1] !== "표지 장대" || dist(st[2], st[3], S.pos.x, S.pos.y) > 3.4) continue;
    const SG = SIGN_WORDS, cur = ((st[5] || {})["뜻"] || 0) - 1, at = { x: st[2], y: st[3], kind: "struct" };
    if (st[4] === S.me.id) { const nx = (cur + 1) % SG.length; A(`매듭 걸기: '${SG[nx]}'${cur >= 0 ? ` (지금 '${SG[cur]}')` : ""}`, () => send({ t: "sign_set", id: st[0], k: nx }), cur < 0 ? "E" : null, at, "build"); }
    else A(cur >= 0 ? `표지 · '${SG[cur]}'` : "표지 · 아직 매듭이 없다", null, null, at, "none");
    break;
  }
  // 유리 온실: 내 밭에 유리 지붕 씌우기
  for (const st of S.structs) {
    const B_ = S.balance || {};
    if ((st[1] !== "밭" && st[1] !== "논") || st[4] !== me.id || (st[5] || {})["온실"] || dist(st[2], st[3], S.pos.x, S.pos.y) > (B_["onsil.reach"] ?? 4)) continue;
    const g_ = B_["onsil.glass"] ?? 3, w_ = B_["onsil.wood"] ?? 4;
    if ((inv["유리"] || 0) >= g_ && (inv["장작"] || 0) >= w_) A(`밭에 유리 온실 씌우기 (유리 ${g_}, 장작 ${w_} · 겨울에도 자란다)`, () => send({ t: "onsil", id: st[0] }), GUIDE.cur === "onsil" ? "E" : null, { x: st[2], y: st[3], kind: "struct" }, "build");
    break;
  }
  // 우박: 내 밭에 거적 덮기/걷기
  for (const st of S.structs) {
    if ((st[1] !== "밭" && st[1] !== "논") || st[4] !== me.id || dist(st[2], st[3], S.pos.x, S.pos.y) > 3.4) continue;
    const fd = st[5] || {}, at = { x: st[2], y: st[3], kind: "struct" }, hail = S.wx && S.wx.hail;
    if (fd["덮개"]) { if (!hail) A("밭의 거적 걷기 (볕이 고스란히 든다)", () => send({ t: "hail_uncover", id: st[0] }), null, at, "none"); }
    else if (inv["거적"]) A(`밭에 거적 덮기${hail ? " · 우박이다! 서두르자" : " (우박을 막는다, 볕은 조금 덜)"}`, () => send({ t: "hail_cover", id: st[0] }), hail || GUIDE.cur === "hailcover" || GUIDE.cur === "ggotcover" ? "E" : null, at, hail ? "revive" : "build");
    break;
  }
  // 김매기: 김 돋은 밭·논 곁에서 (188장)
  for (const st of S.structs) {
    const B_ = S.balance || {};
    if ((st[1] !== "밭" && st[1] !== "논") || dist(st[2], st[3], S.pos.x, S.pos.y) > (B_["kim.reach"] ?? 3.5) - 0.4) continue;
    const fd = st[5] || {}, lv = fd["김"] || 0;
    if (!lv) continue;
    const mine = st[4] === me.id;
    A(`김매기${inv["돌괭이"] ? " (돌괭이)" : " (맨손)"} · 김 ${lv}단계${mine ? "" : " · 이웃 밭"}`, () => send({ t: "kim_weed", id: st[0] }), lv >= 2 || GUIDE.cur === "kimmae" ? "E" : null, { x: st[2], y: st[3], kind: "struct" }, "gather");
    break;
  }
  // 멍석: 볕 좋은 날 곡식 널기 (246장)
  for (const st of S.structs) {
    if (st[1] !== "멍석" || dist(st[2], st[3], S.pos.x, S.pos.y) > 3.2) continue;
    const at = { x: st[2], y: st[3], kind: "struct" }, wxw = S.wx && S.wx.w, dark = ((S.snaps[S.snaps.length - 1] || {}).dark || 0) >= 0.5;
    if ((st[5] || {})["널은 날"] === (S.clockDay || 0)) A("멍석 · 오늘 널어 말렸다", null, null, at, "none");
    else if (wxw === "rain" || wxw === "storm" || dark) A("멍석 · 볕이 나면 곡식을 넌다", null, null, at, "none");
    else if (!myStructs().some((s) => s[1] === "창고" && dist(s[2], s[3], st[2], st[3]) <= ((S.balance || {})["mung.r"] ?? 16))) A("멍석 · 곁에 내 창고가 없다", null, null, at, "none");
    else A("멍석에 곡식 널어 말리기", () => send({ t: "mung_spread", id: st[0] }), GUIDE.cur === "mungspread" ? "E" : null, at, "gather");
    break;
  }
  // 측우기: 고인 빗물 재기 (239장)
  for (const st of S.structs) {
    if (st[1] !== "측우기" || dist(st[2], st[3], S.pos.x, S.pos.y) > ((S.balance || {})["chuk.reach"] ?? 3) - 0.3) continue;
    const fi = st[5] || {}, at = { x: st[2], y: st[3], kind: "struct" };
    if (fi["읽은 날"] === (S.clockDay || 0)) A(`측우기 · 오늘 쟀다 (${fi["지난"] || 0}mm)`, null, null, at, "none");
    else A(`측우기 재기 (고인 물 ${fi["물"] || 0}mm)`, () => send({ t: "chuk_read", id: st[0] }), GUIDE.cur === "chukread" ? "E" : null, at, "gather");
    break;
  }
  // 입춘첩: 입춘 무렵 내 집 대문에 (252장)
  if (me.ipchunOpen && inv["한지"] && inv["먹"] && (inv["붓"] || inv["황모붓"])) for (const st of S.structs) {
    if (st[4] !== me.id || !(recipes[st[1]] && recipes[st[1]].place === "shelter") || dist(st[2], st[3], S.pos.x, S.pos.y) > ((S.balance || {})["ipchun.reach"] ?? 4) - 0.3) continue;
    if ((st[5] || {})["입춘"] === me.ipchunYear) A("입춘첩이 붙은 집 · 입춘대길", null, null, { x: st[2], y: st[3], kind: "struct" }, "none");
    else A("입춘첩 붙이기 (그해 이 집에서 자면 기운이 더 찬다)", () => send({ t: "ipchun_post", id: st[0] }), GUIDE.cur === "ipchun" ? "E" : null, { x: st[2], y: st[3], kind: "struct" }, "craft");
    break;
  }
  // 투호: 항아리에서 물러나 살 던지기 (251장)
  for (const st of S.structs) {
    if (st[1] !== "투호 항아리") continue;
    const d = dist(st[2], st[3], S.pos.x, S.pos.y), mn = (S.balance || {})["tuho.min"] ?? 2.5, mx = (S.balance || {})["tuho.max"] ?? 6, at = { x: st[2], y: st[3], kind: "struct" };
    if (d > mx) continue;
    if ((inv["투호 살"] || 0) < ((S.balance || {})["tuho.arrows"] ?? 4)) A("투호 항아리 · 투호 살 4개가 있어야 던진다", null, null, at, "none");
    else if (d < mn) A("투호 던지기 (두어 걸음 물러서서)", () => send({ t: "tuho_throw", id: st[0] }), GUIDE.cur === "tuhothrow" ? "E" : null, at, "story");
    else A(`투호 던지기 (${d.toFixed(1)}m${d >= mn + 2 ? " · 두 점" : ""})`, () => send({ t: "tuho_throw", id: st[0] }), GUIDE.cur === "tuhothrow" ? "E" : null, null, "story");   // 던질 자리에 섰다: 그 자리에서 (항아리로 걸어가지 않게)
    break;
  }
  // 심은 나무: 자람 보기·가지치기 (250장)
  for (const st of S.structs) {
    if (st[1] !== "어린 나무" || st[4] !== me.id || dist(st[2], st[3], S.pos.x, S.pos.y) > 3.2) continue;
    const fi = st[5] || {}, at = { x: st[2], y: st[3], kind: "struct" };
    if (!fi["다 큼"]) A(`어린 나무 · ${fi["자람"] || 0}/${(S.balance || {})["sik.days"] ?? 6}일 자람`, null, null, at, "none");
    else if (fi["친 날"] === (S.clockDay || 0)) A("심은 나무 · 오늘 가지를 쳤다", null, null, at, "none");
    else A("가지치기 (나뭇가지·장작)", () => send({ t: "sik_prune", id: st[0] }), null, at, "gather");
    break;
  }
  // 족제비 덫: 닭장 앞에 놓는다 (249장)
  for (const st of S.structs) {
    if (st[1] !== "닭장" || st[4] !== me.id || dist(st[2], st[3], S.pos.x, S.pos.y) > ((S.balance || {})["jjok.reach"] ?? 3.5) - 0.3) continue;
    const fi = st[5] || {}, at = { x: st[2], y: st[3], kind: "struct" };
    if (fi["족제비"] === (S.clockDay || 0) && !inv["족제비 덫"]) { A("닭장 · 밤새 족제비가 들었다 (덫을 놓자)", null, null, at, "none"); break; }
    if (!inv["족제비 덫"]) break;
    if (fi["덫"]) A("닭장 · 족제비 덫이 놓여 있다", null, null, at, "none");
    else A("족제비 덫 놓기 (밤에 든 족제비가 걸린다)", () => send({ t: "jjok_set", id: st[0] }), GUIDE.cur === "jjokset" ? "E" : null, at, "craft");
    break;
  }
  // 고사: 시루떡을 놓고 집·창고 앞에서 (248장)
  if (inv["시루떡"]) for (const st of S.structs) {
    const pl = recipes[st[1]] && recipes[st[1]].place;
    if (st[4] !== me.id || !(pl === "shelter" || pl === "store") || dist(st[2], st[3], S.pos.x, S.pos.y) > ((S.balance || {})["gosa.reach"] ?? 4) - 0.3) continue;
    if (((st[5] || {})["고사"] ?? -1) >= (S.clockDay || 0)) continue;
    A(`고사 지내기 (시루떡 · ${st[1]})`, () => send({ t: "gosa", id: st[0] }), GUIDE.cur === "gosa" ? "E" : null, { x: st[2], y: st[3], kind: "struct" }, "give");
    break;
  }
  // 복조리: 설날 무렵 내 집 대문에 건다 (247장)
  if (inv["조리"] && me.joriOpen) for (const st of S.structs) {
    if (st[4] !== me.id || !(recipes[st[1]] && recipes[st[1]].place === "shelter") || dist(st[2], st[3], S.pos.x, S.pos.y) > ((S.balance || {})["jori.reach"] ?? 4) - 0.3) continue;
    if ((st[5] || {})["복조리"] === me.joriYear) A("복조리가 걸린 집 · 올해 곡식이 소복하다", null, null, { x: st[2], y: st[3], kind: "struct" }, "none");
    else A("복조리 걸기 (올해 거두는 곡식이 소복해진다)", () => send({ t: "jori_hang", id: st[0] }), GUIDE.cur === "jorihang" ? "E" : null, { x: st[2], y: st[3], kind: "struct" }, "craft");
    break;
  }
  // 금줄: 내 집 대문에 건다 (236장)
  if (inv["금줄"]) for (const st of S.structs) {
    if (st[4] !== me.id || !(recipes[st[1]] && recipes[st[1]].place === "shelter") || dist(st[2], st[3], S.pos.x, S.pos.y) > ((S.balance || {})["gj.reach"] ?? 4) - 0.3) continue;
    if (((st[5] || {})["금줄"] ?? -1) >= (S.clockDay || 0)) A("금줄이 걸린 집", null, null, { x: st[2], y: st[3], kind: "struct" }, "none");
    else A("금줄 걸기 (이레 동안 돌림병을 막는다)", () => send({ t: "gj_hang", id: st[0] }), GUIDE.cur === "gjhang" ? "E" : null, { x: st[2], y: st[3], kind: "struct" }, "craft");
    break;
  }
  // 두꺼비: 문턱의 두꺼비 들이기 (209장)
  for (const st of S.structs) {
    if (!(st[5] || {})["두꺼비"] || st[4] !== me.id || dist(st[2], st[3], S.pos.x, S.pos.y) > ((S.balance || {})["toad.reach"] ?? 4) - 0.3) continue;
    A(`두꺼비 들이기${inv["열매"] ? " (열매 1)" : " · 열매가 없다"}`, inv["열매"] ? () => send({ t: "toad_keep", id: st[0] }) : null, inv["열매"] ? "E" : null, { x: st[2], y: st[3], kind: "struct" }, "give");
    break;
  }
  if (me.mukWater && !me.inRiver && S.wx && S.wx.season === "가을" && ((S.snaps[S.snaps.length - 1] || {}).dark || 0) >= ((S.balance || {})["crab.dark"] ?? 0.4)) {   // 참게잡이 (213장): 가을밤 강가에서 불빛 비추기
    if (me.torch > 0 || nearFire(((S.balance || {})["crab.fire"] ?? 6) - 0.5, true)) { if ((me.crabLeft ?? 1) > 0) A("불빛 비추며 참게 잡기", () => send({ t: "crab_catch" }), "E", null, "gather"); }
    else if (GUIDE.cur === "crabcatch") A("참게 잡기 · 횃불에 불을 붙이자", null, null, null, "none");
  }
  if (S.wx && S.wx.ilsik > 0 && (inv["북"] || inv["토기"])) A(`${inv["북"] ? "북" : "토기"} 두드려 불개 쫓기`, () => send({ t: "ilsik_bang" }), "E", null, "give");   // 불개와 일식 (216장)
  if (inv["고사리나물"] && (GUIDE.cur === "gosarinamul" || (me.stamina || 100) < 40)) A("고사리나물 먹기", () => send({ t: "use", item: "고사리나물" }), "E", null, "eat");   // 220장
  if (me.web && S.pos && dist(me.web[0], me.web[1], S.pos.x, S.pos.y) <= ((S.balance || {})["web.reach"] ?? 2.5) - 0.2) A(me.web[2] ? "이슬 거미줄 다시 살피기" : "이슬 거미줄 살피기 (맑음 징조)", () => send({ t: "web_look" }), me.web[2] ? null : "E", null, "gather");   // 302장 거미줄
  if (me.ant && S.pos && dist(me.ant[0], me.ant[1], S.pos.x, S.pos.y) <= ((S.balance || {})["ant.reach"] ?? 2) - 0.2) A(me.ant[3] ? "개미 떼 다시 들여다보기" : "개미 떼 들여다보기 (비 징조)", () => send({ t: "ant_watch" }), me.ant[3] ? null : "E", null, me.ant[3] ? "setting" : "gather");   /* 재미 시험: r34 389일째 본 개미 떼 다시 보기가 E 앞에 와 같은 말 24번 → 본 뒤엔 맨 뒤로 */   // 301장 개미 떼
  if (me.yaksu && me.yaksu.length && S.pos && !me.yaksuDone) { const ys = me.yaksu.map((s) => [s, dist(s[0], s[1], S.pos.x, S.pos.y)]).sort((a, b) => a[1] - b[1])[0];   // 263장
    if (ys[1] <= ((S.balance || {})["yaksu.reach"] ?? 3) - 0.3) A("약수 마시기", () => send({ t: "yaksu_drink" }), "E", { x: ys[0][0], y: ys[0][1], kind: "struct" }, "eat"); }
  if (me.tickItch || (GUIDE.cur === "tickcheck" && S.wx && S.wx.season === "여름")) A("몸 살피기 (진드기 떼기)", () => send({ t: "tick_check" }), me.tickItch ? "E" : null, null, "revive");   // 262장
  if (inv["횃불"] && ((inv["라이터"] && me.lighter > 0) || inv["성냥"]) && !(me.torch > 0) && (!nearFireAt(S.pos.x, S.pos.y, 4) || GUIDE.cur === "dapgyo")) A(me.lighter > 0 ? "라이터로 횃불 붙이기" : "성냥으로 횃불 붙이기", () => send({ t: "torch" }), null, null, "light");   // 라이터 가스가 다 되면 단추를 띄우지 않는다 (run34 222일째: 빈 라이터로 횃불 붙이기만 눌렀다)   // 곁에 불이 없을 때 (밤길)
  if (inv["구운 콩"] && (GUIDE.cur === "kongroast" || me.hunger < 40)) A("구운 콩 까먹기" + (curPeople().some((q) => q[0] !== me.id && (q[4] & 32768) && dist(q[1], q[2], S.pos.x, S.pos.y) <= ((S.balance || {})["ks.share_r"] ?? 4)) ? " (시커먼 입끼리 깔깔)" : " (입가가 숯검정이 된다)"), () => send({ t: "use", item: "구운 콩" }), "E", null, "eat");   // 282장
  if (inv["시래깃국"] && (GUIDE.cur === "sirsoup" || me.warmth < 50 || me.hunger < 50)) A("시래깃국 먹기 (속이 데워지고 든든하다)", () => send({ t: "use", item: "시래깃국" }), "E", null, "eat");   // 274장
  if (inv["빙어구이"] && (GUIDE.cur === "binggui" || me.warmth < 50 || me.hunger < 50)) A("빙어구이 먹기 (언 몸이 녹는다)", () => send({ t: "use", item: "빙어구이" }), "E", null, "eat");   // 268장
  if (me.prWater && !me.act && S.wx && S.wx.season !== "겨울" && !["rain", "storm"].includes(S.wx.w) && ((S.snaps[S.snaps.length - 1] || {}).dark || 0) < 0.6) { const pm = curPeople().some((q) => q[0] !== me.id && !(q[4] & 2) && dist(q[1], q[2], S.pos.x, S.pos.y) <= ((S.balance || {})["pr.r"] ?? 6)); A(`빨래하기${inv["빨래방망이"] ? " (방망이로 탕탕)" : ""}${inv["잿물"] ? " · 잿물 1" : ""}${pm ? " · 이웃과 수다" : ""}`, () => send({ t: "ppallae" }), GUIDE.cur === "prwash" ? "E" : null, null, "gather"); }   // 284장
  if (inv["족대"] && me.mukWater && S.wx && (S.wx.season === "여름" || S.wx.season === "가을") && (S.wx.flood || 0) < ((S.balance || {})["muk.flood"] ?? 0.5) && ((S.snaps[S.snaps.length - 1] || {}).dark || 0) < 0.5) A("족대로 물고기 뜨기 (곁에서 함께 뜨면 더 든다)", () => send({ t: "jokdae" }), GUIDE.cur === "jokscoop" ? "E" : null, null, "gather");   // 273장
  if (S.wx && S.wx.halo && !me.haloDone && me.safe !== "shelter") A(`달무리 보기${S.wx.halo > 1 ? " (두 겹)" : ""}`, () => send({ t: "halo_look" }), GUIDE.cur === "halolook" ? "E" : null, null, "join");   // 272장
  if (me.gwiOpen && inv["막걸리"] && !me.gwiDone) A("귀밝이술 마시기 (대보름 아침, 막걸리 한 모금)", () => send({ t: "gwi_drink" }), GUIDE.cur === "gwidrink" ? "E" : null, null, "eat");   // 267장
  if (inv["버들피리"]) A(`버들피리 불기${(me.bdRest || 0) > 0 ? " (숨 고르는 중)" : ""}`, (me.bdRest || 0) > 0 ? null : () => send({ t: "bd_play" }), GUIDE.cur === "bdplay" ? "E" : null, null, "story");   // 265장
  if (inv["오디"] && (GUIDE.cur === "odieat" || (GUIDE.cur === "odilaugh" && !(me.odiLips > 0)) || me.hunger < 50)) A("오디 먹기 (입가가 보랏빛으로)", () => send({ t: "use", item: "오디" }), "E", null, "eat");   // 264장
  if (inv["오디청"] && (GUIDE.cur === "odicheong" || (S.wx && S.wx.heat > 0) || (me.stamina ?? 100) < 30)) A("오디청 마시기 (더위가 가신다)", () => send({ t: "use", item: "오디청" }), "E", null, "eat");
  if (inv["녹각탕"] && (GUIDE.cur === "noktang" || me.warmth < 40 || (me.stamina ?? 100) < 30)) A("녹각탕 마시기 (추위를 덜 탄다)", () => send({ t: "use", item: "녹각탕" }), "E", null, "eat");   // 259장
  if (inv["뜸쑥"] && (GUIDE.cur === "ssuktteum" || me.ill === "배탈" || me.ill === "고뿔" || me.warmth < 30)) A(`뜸 뜨기 (뜸쑥${me.ill ? ` · ${me.ill}` : ""})`, () => send({ t: "use", item: "뜸쑥" }), "E", null, "revive");   // 222장
  if (inv["청국장찌개"] && (GUIDE.cur === "cgstew" || me.hunger < 60 || me.warmth < 40)) A(`청국장찌개 먹기${inv["김치"] ? " (김치 넣어)" : inv["두부"] ? " (두부 넣어)" : ""}`, () => send({ t: "use", item: "청국장찌개" }), "E", null, "eat");   // 223장
  if (inv["옻닭"] && (GUIDE.cur === "otdak" || me.hp < 50 || me.ill === "고뿔" || me.ill === "배탈")) A(`옻닭 먹기${me.otItch > 0 ? " (옻 오름!)" : ""}`, () => send({ t: "use", item: "옻닭" }), "E", null, "eat");   // 225장
  if (inv["갈대 빗자루"] && !me.galSwept && S.pos && myStructs().some((st) => ["풀 천막", "움막", "흙집", "나무집", "기와집", "창고"].includes(st[1]) && dist(st[2], st[3], S.pos.x, S.pos.y) <= ((S.balance || {})["gal.sweep_r"] ?? 8))) A("마당 쓸기 (갈대 빗자루)", () => send({ t: "gal_sweep" }), "E", null, "gather");   // 228장
  if (me.sjTree && !me.sjDone) A("소쩍새 울음 듣기", () => send({ t: "sj_listen" }), "E", null, "story");   // 224장
  // 젓갈 (219장): 젓 담그기·뜨기, 밥에 곁들이기
  for (const st of S.structs) {
    if (st[1] !== "젓독" || dist(st[2], st[3], S.pos.x, S.pos.y) > ((S.balance || {})["jeot.reach"] ?? 3) - 0.3) continue;
    const ji = st[5] || {}, at = { x: st[2], y: st[3], kind: "struct" };
    if ((ji["젓"] || 0) > 0) A(`젓갈 뜨기 (${ji["젓"]})`, () => send({ t: "jeot_take", id: st[0] }), "E", at, "gather");
    else if ((ji["삭힘"] || 0) > 0) A(`젓독 · 삭는 중`, null, null, at, "none");
    else if (inv["소금"] && ((inv["물고기"] || 0) >= 2 || (inv["다슬기"] || 0) >= 6 || (inv["참게"] || 0) >= 3)) A("젓 담그기 (소금에 절여)", () => send({ t: "jeot_put", id: st[0] }), "E", at, "craft");
    else A("젓독 · 소금 1과 물고기 2면 젓을 담근다", null, null, at, "none");
    break;
  }
  if (inv["젓갈"]) { const r = ["쌀밥", "보리밥", "콩조밥", "조 죽"].find((k) => inv[k]); if (r && (GUIDE.cur === "jeotrice" || me.hunger < 40)) A(`젓갈 곁들여 ${r} 먹기`, () => send({ t: "use", item: r }), "E", null, "eat"); }
  // 머루와 다래 (218장)
  if (inv["다래"] && (GUIDE.cur === "daraeeat" || (me.stamina || 100) < 40)) A("다래 먹기 (말랑하게 익었다)", () => send({ t: "use", item: "다래" }), "E", null, "eat");
  if (inv["대추차"] && (GUIDE.cur === "daechucha" || (S.wx && S.wx.season === "겨울" && (me.warmth || 100) < 40))) A("대추차 마시기 (기운이 돈다)", () => send({ t: "use", item: "대추차" }), "E", null, "eat");   // 237장
  if (inv["전지"] && inv["휴대폰"] && ((me.phone || 0) < ((S.balance || {})["jeonji.cap"] ?? 600))) A(`전지로 휴대폰 채우기 (${me.phone || 0}초)`, () => send({ t: "use", item: "전지" }), GUIDE.cur === "jj2charge" ? "E" : null, null, "eat");   // 전지 (325장)
  if (inv["수제비"] && GUIDE.cur === "sujebi") A("수제비 먹기 (뜨끈한 국물)", () => send({ t: "use", item: "수제비" }), "E", null, "eat");   // 수제비 (324장)
  if (inv["소주"] && (GUIDE.cur === "sojudrink" || (me.warmth || 100) < 35 || (me.hp || 100) < 60)) A("소주 마시기 (추위를 덜 타고 상처를 씻는다)", () => send({ t: "use", item: "소주" }), "E", null, "eat");   // 소주 (320장)
  if (inv["머루주"] && (GUIDE.cur === "meoruju" || (me.warmth || 100) < 35)) A("머루주 마시기 (속이 후끈)", () => send({ t: "use", item: "머루주" }), "E", null, "eat");
  // 연등: 기름 넣기 (217장)
  for (const st of S.structs) {
    if (st[1] !== "연등" || dist(st[2], st[3], S.pos.x, S.pos.y) > ((S.balance || {})["deung.reach"] ?? 3) - 0.3) continue;
    const at = { x: st[2], y: st[3], kind: "struct" }, left = Math.round(((st[5] || {})["기름"] || 0) / 60);
    if (inv["들기름"] || inv["밀초"]) A(`연등에 기름 넣기 (${inv["들기름"] ? "들기름" : "밀초"}${left ? ` · ${left}분 남음` : ""})`, () => send({ t: "deung_fill", id: st[0] }), "E", at, "fuel");
    else A(left ? `연등 · 기름 ${left}분어치` : "연등 · 들기름이나 밀초를 넣으면 밤에 밝힌다", null, null, at, "none");
    break;
  }
  // 기름틀: 들깨 짜기 (215장)
  for (const st of S.structs) {
    if (st[1] !== "기름틀" || dist(st[2], st[3], S.pos.x, S.pos.y) > ((S.balance || {})["deul.reach"] ?? 3) - 0.3) continue;
    const at = { x: st[2], y: st[3], kind: "struct" }, need = (S.balance || {})["deul.need"] ?? 4;
    if ((inv["들깨"] || 0) >= need) A(`들기름 짜기 (들깨 ${need}줌${nearFire(5, true) ? " · 곁불에 볶아 갑절" : ""})`, () => send({ t: "oil_press", id: st[0] }), "E", at, "craft");
    else A(`기름틀 · 들깨 ${need}줌이면 기름을 짠다`, null, null, at, "none");
    break;
  }
  // 논오리: 새끼오리 풀기·오리알 줍기 (214장)
  for (const st of S.structs) {
    if (st[1] !== "논" || st[4] !== me.id || dist(st[2], st[3], S.pos.x, S.pos.y) > ((S.balance || {})["duck.reach"] ?? 3.5) - 0.3) continue;
    const fi = st[5] || {}, at = { x: st[2], y: st[3], kind: "struct" };
    if ((fi["알"] || 0) > 0) A(`오리알 줍기 (${fi["알"]})`, () => send({ t: "duck_egg", id: st[0] }), "E", at, "gather");
    if (inv["새끼오리"] && (fi["물"] || 0) >= ((S.balance || {})["duck.wet"] ?? 30) && (fi["오리"] || 0) < ((S.balance || {})["duck.max"] ?? 3)) A("새끼오리 풀기", () => send({ t: "duck_set", id: st[0] }), "E", at, "give");
    break;
  }
  // 물레 발전기 (333장): 채워진 전지 꺼내기
  for (const st of S.structs) {
    if ((st[1] !== "물레 발전기" && st[1] !== "바람 발전기" && st[1] !== "증기기관") || dist(st[2], st[3], S.pos.x, S.pos.y) > 3.2) continue;   // 바람 발전기 (358장)도
    const n = (st[5] || {})["전지"] || 0;
    if (n > 0) A(`발전기에서 전지 꺼내기 (${n})`, () => send({ t: "dyn_take", id: st[0] }), "E", { x: st[2], y: st[3], kind: "struct" }, "loot");
    break;
  }
  // 염소 우리 (425장): 새끼 넣기·꼴 넣기·젖 짜기
  for (const st of S.structs) {
    if (st[1] !== "염소 우리" || dist(st[2], st[3], S.pos.x, S.pos.y) > ((S.balance || {})["goat.reach"] ?? 3.5)) continue;
    const fi = st[5] || {}, at = { x: st[2], y: st[3], kind: "struct" }, goats = fi["염소"] || 0;
    if (inv["새끼 염소"] && goats < ((S.balance || {})["goat.cap"] ?? 4)) A("새끼 염소를 우리에 넣기", () => send({ t: "goat_put", id: st[0] }), "E", at, "store");
    if (fi["우유"]) A(`염소 젖 짜기 (우유 ${fi["우유"]})`, () => send({ t: "goat_milk", id: st[0] }), "E", at, "loot");
    if (goats && (fi["꼴"] || 0) < ((S.balance || {})["goat.feed_cap"] ?? 12) && ["마른풀", "솔잎", "나물", "열매", "고사리"].some((k) => inv[k])) A(`구유에 꼴 넣기 (염소 ${goats} · 꼴 ${fi["꼴"] || 0})`, () => send({ t: "goat_feed", id: st[0] }), null, at, "fuel");
    break;
  }
  // 투표함 (424장): 이장 선거 열기·표 던지기
  for (const st of S.structs) {
    if (st[1] !== "투표함" || dist(st[2], st[3], S.pos.x, S.pos.y) > ((S.balance || {})["vote.reach"] ?? 3.5)) continue;
    const v = (S.villages || []).find((v) => v[0] === me.village && dist(v[2], v[3], st[2], st[3]) < 80);
    if (!v) break;
    if (!(st[5] || {})["투표"]) { if (v[10] == null || (S.clockDay || 0) - v[10] >= ((S.balance || {})["vote.gap"] ?? 6)) A(`'${v[1]}' 이장 선거 열기${v[9] ? ` · 지금 이장 ${v[9]}` : ""}`, () => send({ t: "vote_open", id: st[0] }), "E", { x: st[2], y: st[3], kind: "struct" }, "village"); break; }
    A("나를 이장으로 뽑기", () => send({ t: "vote_cast", id: st[0], pid: me.id }), GUIDE.cur === "votecast" ? "E" : null, { x: st[2], y: st[3], kind: "struct" }, "village");
    for (const pp of curPeople()) if (pp[0] !== me.id && (v[5] || []).includes(pp[0]) && dist(pp[1], pp[2], st[2], st[3]) < 15) A(`${pp[5] || "이웃"}을(를) 이장으로 뽑기`, () => send({ t: "vote_cast", id: st[0], pid: pp[0] }), null, { x: st[2], y: st[3], kind: "struct" }, "village");
    break;
  }
  // 마을 재판 (429장): 곁의 재판에 유죄·무죄 돌 놓기
  for (const tr of (me.trials || [])) {
    if (tr[8] || tr[0] === me.id) continue;
    const mine = tr[7] === 1 ? " · 내 표" : "", mine0 = tr[7] === 0 ? " · 내 표" : "";
    A(`재판: ${tr[1]} 유죄 (${tr[3]}표, ${tr[2]}초)${mine}`, () => send({ t: "trial_vote", pid: tr[0], guilty: true }), null, null, "village");
    A(`재판: ${tr[1]} 무죄 (${tr[4]}표)${mine0}`, () => send({ t: "trial_vote", pid: tr[0], guilty: false }), null, null, "village");
  }
  // 바둑판 (422장): 한 판 두기
  for (const st of S.structs) {
    if (st[1] !== "바둑판" || dist(st[2], st[3], S.pos.x, S.pos.y) > ((S.balance || {})["go.reach"] ?? 3)) continue;
    if (!(st[5] || {})["대국"]) A("바둑 한 판 두자고 하기", () => send({ t: "go_play", id: st[0] }), "E", { x: st[2], y: st[3], kind: "struct" }, "join");
    break;
  }
  // 파출소 (420장): 분실물 찾기
  for (const st of S.structs) {
    if (st[1] !== "파출소" || st[4] !== me.id || dist(st[2], st[3], S.pos.x, S.pos.y) > ((S.balance || {})["pol.reach"] ?? 3.5)) continue;
    const n = Object.values(st[5] || {}).reduce((a, b) => a + (typeof b === "number" ? b : 0), 0);
    if (n > 0) A(`파출소 분실물 찾기 (${n})`, () => send({ t: "pol_take", id: st[0] }), null, { x: st[2], y: st[3], kind: "struct" }, "store");
    break;
  }
  // 뻥튀기 기계 (417장): 낟알 넣기
  for (const st of S.structs) {
    if (st[1] !== "뻥튀기 기계" || dist(st[2], st[3], S.pos.x, S.pos.y) > ((S.balance || {})["pop.reach"] ?? 3)) continue;
    const t = (st[5] || {})["돎"] || 0, left = (st[5] || {})["뻥튀기"] || 0, gr = ["쌀", "옥수수", "콩", "보리", "조"].find((k) => inv[k]);
    if (t > 0) A(`뻥튀기 통 달구는 중 · ${Math.ceil(t)}초 뒤 펑! (귀 막기)`, null, null, { x: st[2], y: st[3], kind: "struct" }, "none");
    else if (gr && inv["장작"]) A(`뻥튀기 기계에 ${gr} 넣고 돌리기${left ? ` (자루 속 ${left}개 챙기기)` : ""}`, () => send({ t: "pop_load", id: st[0] }), GUIDE.cur === "popbang" ? "E" : null, { x: st[2], y: st[3], kind: "struct" }, "fuel");
    else if (left) A(`자루 속 뻥튀기 ${left}개 챙기기`, () => send({ t: "pop_load", id: st[0] }), null, { x: st[2], y: st[3], kind: "struct" }, "gather");
    break;
  }
  // 찜질방 (413장): 장작 때기
  for (const st of S.structs) {
    if (st[1] !== "찜질방" || dist(st[2], st[3], S.pos.x, S.pos.y) > ((S.balance || {})["sauna.reach"] ?? 3.5)) continue;
    const heat = (st[5] || {})["열"] || 0, n = (S.balance || {})["sauna.wood"] ?? 3;
    if ((inv["장작"] || 0) >= n && heat < 600) A(`찜질방 아궁이에 장작 ${n}개 때기${heat > 0 ? ` (남은 열 ${Math.round(heat / 60)}분)` : ""}`, () => send({ t: "sauna_fire", id: st[0] }), GUIDE.cur === "saunafire" || (me.hp < 60 && heat <= 0) ? "E" : null, { x: st[2], y: st[3], kind: "struct" }, "fuel");
    break;
  }
  // 금고 (407장): 조가비 맡기기·찾기
  for (const st of S.structs) {
    if (st[1] !== "금고" || dist(st[2], st[3], S.pos.x, S.pos.y) > ((S.balance || {})["vault.reach"] ?? 3)) continue;
    const at = { x: st[2], y: st[3], kind: "struct" }, keep = (S.balance || {})["vault.keep"] ?? 5, sh = inv["조가비"] || 0;
    if (sh > keep) A(`금고에 조가비 ${sh - keep}개 맡기기 (도둑 걱정 없이 이자가 붙는다)`, () => send({ t: "vault_put", id: st[0] }), GUIDE.cur === "vaultput" ? "E" : null, at, "store");
    if ((me.vault || 0) > 0) A(`금고에서 조가비 찾기 (맡긴 몫 ${me.vault}개)`, () => send({ t: "vault_take", id: st[0] }), null, at, "loot");
    break;
  }
  // 우체통 (330장): 편지 꺼내 읽기, 이름 아는 사람에게 부치기
  for (const st of S.structs) {
    if (st[1] !== "우체통" || dist(st[2], st[3], S.pos.x, S.pos.y) > 3.2) continue;
    const at = { x: st[2], y: st[3], kind: "struct" };
    if ((me.mailIn || 0) > 0) A(`우체통에서 편지 꺼내 읽기 (${me.mailIn}통)`, () => send({ t: "mail_read", id: st[0] }), "E", at, "loot");
    if (inv["편지"]) for (const [pid, nm] of (me.mailTo || []).slice(0, 3)) A(`${nm}에게 편지 부치기`, () => send({ t: "mail_post", id: st[0], to: pid }), null, at, "join");
    // 소포 (382장): 먹을거리(없으면 가장 많은 것)를 보자기에 싸서 부치고, 내게 온 소포를 찾는다
    if ((me.pclIn || 0) > 0) A(`우체통에서 소포 찾기 (${me.pclIn}개)`, () => send({ t: "parcel_take", id: st[0] }), "E", at, "loot");
    if (inv["소포 보자기"]) {
      const no = new Set(["말", "매", "개", "송아지", "소", "당나귀", "소포 보자기", "편지", "돌도끼", "라이터", "돌괭이"]), it = shareFood(inv) || Object.keys(inv).filter((k) => !no.has(k) && !Object.values(recipes).some((r) => (r.tools || []).includes(k))).sort((a, b) => inv[b] - inv[a])[0];
      if (it) { const n = Math.min(inv[it], (S.balance || {})["pcl.max"] ?? 10); for (const [pid, nm] of (me.mailTo || []).slice(0, 2)) A(`${nm}에게 ${it} ${n}개 소포 부치기`, () => send({ t: "parcel_post", id: st[0], to: pid, item: it }), null, at, "join"); }
    }
    break;
  }
  // 전기 울타리 (327장): 전지를 잇는다
  for (const st of S.structs) {
    if (st[1] !== "전기 울타리" || dist(st[2], st[3], S.pos.x, S.pos.y) > 3.2) continue;
    if (inv["전지"]) A(((st[5] || {})["전기"] || 0) > 0 ? `울타리에 전지 더 잇기 (${Math.round(((st[5] || {})["전기"] || 0) / 60)}분)` : "울타리에 전지 이어 전기 흘리기", () => send({ t: "ef_on", id: st[0] }), "E", { x: st[2], y: st[3], kind: "struct" }, "light");
    break;
  }
  // 텐트 (342장): 내 텐트를 걷어 가방에 넣는다
  for (const st of S.structs) {
    if (st[1] !== "텐트" || st[4] !== me.id || dist(st[2], st[3], S.pos.x, S.pos.y) > 3.8) continue;
    if (GUIDE.cur === "tentpack" || !(S.wx && ((S.snaps[S.snaps.length - 1] || {}).dark || 0) > 0.4)) A("텐트 걷어 가방에 넣기", () => send({ t: "tent_pack", id: st[0] }), GUIDE.cur === "tentpack" ? "E" : null, { x: st[2], y: st[3], kind: "struct" }, "build");
    break;
  }
  // 보온병 (341장): 불 곁에서 채우고, 추우면 마신다
  if (inv["보온병"]) {
    const ff = (S.balance || {})["flask.fire"] ?? 2.5, fl = me.flask || 0, nearLit = S.fires.some((f) => f[4] && dist(f[1], f[2], S.pos.x, S.pos.y) <= ff);
    if (nearLit && inv["물 토기"] && fl < ((S.balance || {})["flask.cups"] ?? 3)) A("보온병에 끓인 물 채우기", () => send({ t: "use", item: "보온병" }), GUIDE.cur === "flaskfill" ? "E" : null, null, "cook");
    else if (fl > 0 && (me.warmth < 40 || GUIDE.cur === "flaskdrink")) A(`보온병 한 잔 마시기 (체온 +${(S.balance || {})["flask.warm"] ?? 25}, ${fl}잔)`, () => send({ t: "use", item: "보온병" }), "E", null, "eat");
  }
  // 굴뚝 (338장): 집 안에서 지붕에 올린다
  const gulH = inv["굴뚝"] && homeStruct();
  if (gulH && dist(gulH[2], gulH[3], S.pos.x, S.pos.y) < ((recipes[gulH[1]].home || {}).radius || 3) - 0.3) A("굴뚝을 지붕에 올리기 (연기가 빠지고 장작이 덜 닳는다)", () => send({ t: "use", item: "굴뚝" }), GUIDE.cur === "gulset" ? "E" : null, null, "build");
  // 확성기 (337장): 모일 일이 있을 때 외친다
  if (inv["확성기"] && ((me.megaLeft || 0) > 0 || inv["전지"]) && (GUIDE.cur === "megacall" || (GUIDE.target && GUIDE.target.want === "확성기"))) A(`확성기로 "다들 모여요!" 외치기 (${me.megaLeft || 0}번)`, () => send({ t: "use", item: "확성기" }), "E", null, "talk");
  // 경보기 (336장): 전지를 잇는다
  for (const st of S.structs) {
    if (st[1] !== "경보기" || dist(st[2], st[3], S.pos.x, S.pos.y) > 3.2) continue;
    if (inv["전지"]) A(((st[5] || {})["전기"] || 0) > 0 ? `경보기에 전지 더 잇기 (밤 ${Math.round(((st[5] || {})["전기"] || 0) / 60)}분)` : "경보기에 전지 잇기", () => send({ t: "alarm_on", id: st[0] }), "E", { x: st[2], y: st[3], kind: "struct" }, "light");
    break;
  }
  // 구급상자 (377장): 곁 다친 이웃 먼저, 없으면 나
  if (inv["유언장"] && !me.willTo) for (const [pid, nm] of (me.mailTo || []).slice(0, 2)) A(`유언장에 ${nm}의 이름 적기 (내가 먼저 가면 짐을 남긴다)`, () => send({ t: "will_write", to: pid }), null, null, "none");   // 유언장 (384장)
  if (inv["신문"]) A(`신문 읽기 (「선사 일보」 ${inv["신문"]}부)`, () => send({ t: "use", item: "신문" }), null, null, "none");   // 신문 (389장)
  if (inv["자명종"] && !me.clkOn) A("자명종 맞추기 (불이 사그라들거나 동트면 깨운다)", () => send({ t: "use", item: "자명종" }), null, null, "none");   // 자명종 (383장)
  if (inv["구급상자"]) { const bl = S.balance || {}, hurtN = curPeople().find((q) => q[0] !== me.id && !(q[4] & 2) && dist(q[1], q[2], S.pos.x, S.pos.y) <= (bl["kit.reach"] ?? 3) && (q[4] & 131072));
    const ok = (me.kitLeft || 0) > 0 || ((inv["붕대"] || 0) >= (bl["kit.refill_band"] ?? 2) && (inv["약초"] || 0) >= (bl["kit.refill_herb"] ?? 2));
    if (ok && (hurtN || me.hp < 60 || (GUIDE.cur === "kituse" && me.hp < 100))) A(hurtN ? `구급상자로 ${hurtN[5] || "이웃"} 상처 싸매 주기` : `구급상자로 상처 싸매기 (체력 ${Math.round(me.hp)})`, () => send({ t: "use", item: "구급상자" }), GUIDE.cur === "kituse" ? "E" : null, null, "revive"); }
  // 손전등 (375장): 어두우면 켜고, 밝으면 꺼서 전지를 아낀다
  if (inv["손전등"]) { const dk = (S.snaps[S.snaps.length - 1] || {}).dark || 0;
    if (me.flashOn) { if (dk < 0.4 || GUIDE.cur === "flashoff") A(`손전등 끄기 (${Math.round(me.torch / 60)}분 남음)`, () => send({ t: "use", item: "손전등" }), GUIDE.cur === "flashoff" ? "E" : null, null, "light"); }
    else if (!(me.torch > 0) && ((me.flashLeft || 0) > 0 || inv["전지"]) && (dk >= 0.4 || GUIDE.cur === "flashon" || (GUIDE.target && GUIDE.target.want === "손전등 켜기"))) A(`손전등 켜기 (${(me.flashLeft || 0) > 0 ? Math.round(me.flashLeft / 60) + "분" : "전지 갈아 끼우기"})`, () => send({ t: "use", item: "손전등" }), "E", null, "light"); }
  // 통조림 (374장): 배가 출출하면 딴다 (빈 깡통은 돌아온다)
  for (const cn of ["통조림", "생선 통조림"]) if (inv[cn] && (GUIDE.cur === "tongeat" || me.hunger < 70)) { A(`${cn} 따 먹기`, () => send({ t: "use", item: cn }), GUIDE.cur === "tongeat" ? "E" : null, null, "eat"); break; }
  // 소화기 (373장): 닿는 거리 안에 타는 나무가 있으면 뿜는다
  if (inv["소화기"] && (S.wf || []).some((f) => dist(f[1], f[2], S.pos.x, S.pos.y) < ((S.balance || {})["shk.reach"] ?? 8))) A((me.shkLeft || 0) > 0 ? `소화기 뿜기 (남은 ${me.shkLeft}번)` : `소화기 채워 뿜기 (소금 ${(S.balance || {})["shk.salt"] ?? 2})`, () => send({ t: "use", item: "소화기" }), "E", null, "light");
  // 라면 (372장): 끓인 라면은 배가 덜 고파도 바로 먹는다 (식으면 불어 터진다)
  if (inv["사다리"] && me.ldrTree && !(me.act && me.act[0] === "climb")) { const tg = (S.tigers || []).find((t) => t[4] !== "trapped" && dist(t[1], t[2], S.pos.x, S.pos.y) < 40); if (tg || GUIDE.cur === "ldrclimb") A(tg ? "사다리 걸고 나무 위로 피하기!" : "사다리 걸고 나무 위에 올라가 보기", () => send({ t: "ldr_climb" }), tg || GUIDE.cur === "ldrclimb" ? "E" : null, null, tg ? "revive" : "join"); }   // 412장
  if (inv["풍등"] && ((S.snaps[S.snaps.length - 1] || {}).dark || 0) >= ((S.balance || {})["pd.dark"] ?? 0.35) && !(S.wx && ["rain", "storm"].includes(S.wx.w))) A("풍등에 소원 빌어 띄우기", () => send({ t: "use", item: "풍등" }), GUIDE.cur === "pdfly" ? "E" : null, null, "light");   // 418장
  if (inv["저울"] && !me.scaleDay && !me.act) A("저울에 제 몸 달아 보기", () => send({ t: "use", item: "저울" }), GUIDE.cur === "scaleweigh" ? "E" : null, null, "light");   // 416장
  if (me.ytn && !(inv["연탄"] && S.fires.some((f) => f[0] === me.ytn[0]))) A(`다 탄 연탄재 꺼내기 (${me.ytn[1]})`, () => send({ t: "ytn_ash", id: me.ytn[0] }), null, null, "gather");   // 415장
  if (inv["연탄재"] && S.wx && (S.wx.ice || GUIDE.cur === "ytngrit") && me.safe !== "shelter" && !(me.ytnGrit || []).some((g) => dist(g[0], g[1], S.pos.x, S.pos.y) < ((S.balance || {})["ytn.grit_r"] ?? 6) * 0.7)) A("언 길에 연탄재 부숴 뿌리기", () => send({ t: "use", item: "연탄재" }), GUIDE.cur === "ytngrit" ? "E" : null, null, "light");   // 415장
  if (inv["죽마"]) A(me.stiltOn ? "죽마에서 내리기" : "죽마에 오르기 (진창·눈·물 찬 길)", () => send({ t: "use", item: "죽마" }), GUIDE.cur === "stiltride" && !me.stiltOn ? "E" : null, null, "light");   // 427장
  if (inv["일기장"] && ((S.snaps[S.snaps.length - 1] || {}).dark || 0) >= ((S.balance || {})["diary.dark"] ?? 0.3)) A(me.diaryToday ? `오늘 일기는 썼다 (${me.diaryDays}일)` : `일기 쓰기${inv["먹"] ? "" : " · 먹이 없다"} (${me.diaryDays || 0}일)`, me.diaryToday || !inv["먹"] ? null : () => send({ t: "use", item: "일기장" }), GUIDE.cur === "diarywrite" && !me.diaryToday ? "E" : null, null, "none");   // 430장
  if (inv["스키"] && (me.skiOn || (S.wx && (S.wx.snowDeep || 0) >= ((S.balance || {})["seolpi.deep_from"] ?? 30)))) A(me.skiOn ? "스키 벗기" : "스키 신기 (깊은 눈을 미끄러져 간다)", () => send({ t: "use", item: "스키" }), GUIDE.cur === "skiride" && !me.skiOn ? "E" : null, null, "light");   // 428장
  if (inv["부목"] && (me.bone || 0) > 0 && !me.boneSplinted) A(`부러진 다리에 부목 대기 (${Math.ceil((me.bone || 0) / 60)}분 남음)`, () => send({ t: "use", item: "부목" }), "E", null, "revive");   // 426장
  if (inv["칫솔"] && ((me.teeth || 0) >= 10 || (me.ache || 0) > 0)) A(`칫솔로 이 닦기${inv["소금"] ? " (소금 찍어)" : ""}${(me.ache || 0) > 0 ? " · 이가 욱신거린다" : ""}`, () => send({ t: "use", item: "칫솔" }), GUIDE.cur === "brush" || (me.ache || 0) > 0 ? "E" : null, null, "eat");   // 423장
  if (inv["다리미"] && !((me.irn || 0) > 60) && ["가죽옷", "삼베옷", "명주옷", "곰가죽 옷", "솜옷"].some((k) => inv[k]) && S.fires.some((f) => f[4] && dist(f[1], f[2], S.pos.x, S.pos.y) < ((S.balance || {})["irn.fire"] ?? 3))) A(`다리미로 옷 다리기${inv["숯"] ? " (숯을 담아 오래)" : ""}`, () => send({ t: "use", item: "다리미" }), GUIDE.cur === "irnpress" ? "E" : null, null, "light");   // 421장
  if (inv["탕파"] && !((me.tpHot || 0) > 60) && S.fires.some((f) => f[4] && dist(f[1], f[2], S.pos.x, S.pos.y) < 3) && (GUIDE.cur === "tpfill" || ((S.snaps[S.snaps.length - 1] || {}).dark || 0) > 0.3 || (S.wx && S.wx.season === "겨울"))) A("탕파에 뜨거운 물 채우기 (안고 자면 덜 춥다)", () => send({ t: "use", item: "탕파" }), GUIDE.cur === "tpfill" ? "E" : null, null, "light");   // 409장
  if (inv["신호탄"]) { const fr = (S.balance || {})["flr.r"] ?? 40, tg = (S.tigers || []).find((t) => t[4] !== "trapped" && dist(t[1], t[2], S.pos.x, S.pos.y) < fr), lit = (me.torch || 0) > 0 || (me.lighter || 0) > 0 || S.fires.some((f) => f[4] && dist(f[1], f[2], S.pos.x, S.pos.y) < 3); if (lit && (tg || me.downed || GUIDE.cur === "flrfire") && !(me.flares || []).some((f) => dist(f[0], f[1], S.pos.x, S.pos.y) < fr * 0.5)) A(tg ? "신호탄 쏘아 호랑이 쫓기 (피융!)" : "신호탄 쏘아 올리기 (피융!)", () => send({ t: "use", item: "신호탄" }), tg || GUIDE.cur === "flrfire" ? "E" : null, null, tg ? "revive" : "light"); }   // 405장
  if (inv["김치찌개"] && (GUIDE.cur === "kjjeat" || me.hunger < 60 || (me.warmth || 100) < 50)) A(`김치찌개 먹기${curPeople().some((q) => q[0] !== me.id && dist(q[1], q[2], S.pos.x, S.pos.y) <= ((S.balance || {})["kjj.share"] ?? 3.5)) ? " (한 냄비 나눠)" : ""}`, () => send({ t: "use", item: "김치찌개" }), GUIDE.cur === "kjjeat" ? "E" : null, null, "eat");   // 414장
  if (inv["호떡"] && (GUIDE.cur === "htkeat" || me.hunger < 70 || (me.warmth || 100) < 50)) A("호떡 먹기 (호호 불어 가며)", () => send({ t: "use", item: "호떡" }), GUIDE.cur === "htkeat" ? "E" : null, null, "eat");   // 411장
  if (inv["만두"] && (GUIDE.cur === "mdueat" || me.hunger < 70 || (me.warmth || 100) < 50)) A(`만두 먹기${curPeople().some((q) => q[0] !== me.id && dist(q[1], q[2], S.pos.x, S.pos.y) <= ((S.balance || {})["mdu.share"] ?? 3)) ? " (한 접시 나눠)" : ""}`, () => send({ t: "use", item: "만두" }), GUIDE.cur === "mdueat" ? "E" : null, null, "eat");   // 404장
  if (inv["냉면"] && (GUIDE.cur === "nmeat" || (me.heat || 0) >= 30 || me.hunger < 60)) A("냉면 먹기 (후루룩, 더위가 식는다)", () => send({ t: "use", item: "냉면" }), GUIDE.cur === "nmeat" ? "E" : null, null, "eat");   // 404장
  if (inv["팥빙수"] && (GUIDE.cur === "bsueat" || (me.heat || 0) >= 30 || (S.wx && S.wx.season === "여름"))) A(`팥빙수 먹기${curPeople().some((q) => q[0] !== me.id && dist(q[1], q[2], S.pos.x, S.pos.y) <= ((S.balance || {})["bsu.share"] ?? 3)) ? " (숟가락 나눠)" : ""}`, () => send({ t: "use", item: "팥빙수" }), GUIDE.cur === "bsueat" ? "E" : null, null, "eat");   // 401장
  if (inv["라면"] && (GUIDE.cur === "racook" || me.hunger < 85)) A(`라면 먹기${inv["김치"] ? " (김치 곁들여)" : ""}`, () => send({ t: "use", item: "라면" }), GUIDE.cur === "racook" ? "E" : null, null, "eat");
  // 들것 (371장): 쓰러진 사람을 싣고 진료소로
  if (inv["들것"]) { if (me.deulOn) A("들것 내려놓기", () => send({ t: "use", item: "들것" }), null, null, "none"); else { const dn = curPeople().find((q) => q[0] !== me.id && (q[4] & 2) && dist(q[1], q[2], S.pos.x, S.pos.y) <= ((S.balance || {})["dgt.reach"] ?? 3)); if (dn) A(`${dn[5]} 들것에 싣기 (진료소로)`, () => send({ t: "use", item: "들것" }), null, { x: dn[1], y: dn[2], kind: "person" }, "revive"); } }
  // 백신 (369장): 곁에 안 맞은 사람이 있으면 그 사람에게, 없으면 나에게 (서버가 가린다)
  if (inv["백신"]) { const nb = curPeople().find((q) => q[0] !== me.id && !(q[4] & 2) && dist(q[1], q[2], S.pos.x, S.pos.y) <= ((S.balance || {})["vax.reach"] ?? 3)); if (nb) A(`${nb[5]}에게 백신 놓기`, () => send({ t: "use", item: "백신" }), me.vaxed ? "E" : null, { x: nb[1], y: nb[2], kind: "person" }, "join"); else if (!me.vaxed) A("팔뚝에 백신 놓기 (돌림병 평생 안 걸림)", () => send({ t: "use", item: "백신" }), "E", null, "eat"); }
  // 페니실린 (367장): 내가 앓으면 내가, 아니면 곁에 앓는 사람에게
  if (inv["페니실린"]) { if (me.ill) A(`페니실린 먹기 (${me.ill})`, () => send({ t: "use", item: "페니실린" }), "E", null, "eat"); else { const sick = curPeople().find((q) => q[0] !== me.id && (q[4] & 128) && dist(q[1], q[2], S.pos.x, S.pos.y) <= ((S.balance || {})["pen.reach"] ?? 3)); if (sick) A(`${sick[5]}에게 페니실린 먹이기`, () => send({ t: "use", item: "페니실린" }), "E", { x: sick[1], y: sick[2], kind: "person" }, "eat"); } }
  // 현미경 (366장): 밝은 데서 들여다본다. 곁 사람에게도 보여 준다
  if (inv["현미경"]) { const dark = ((S.snaps[S.snaps.length - 1] || {}).dark || 0) >= 0.5, lit = !dark || nearFire(((S.balance || {})["germ.light"] ?? 8) - 0.5, true), others = curPeople().filter((q) => q[0] !== me.id && dist(q[1], q[2], S.pos.x, S.pos.y) <= ((S.balance || {})["germ.show"] ?? 4)).length; if (lit && (!me.germKnown || others)) A(me.germKnown ? `현미경 보여 주기 (곁 ${others}명)` : "현미경으로 물 한 방울 들여다보기", () => send({ t: "use", item: "현미경" }), me.germKnown ? null : "E", null, "gather"); }
  // 전기 오븐 (365장): 전지 잇기
  for (const st of S.structs) {
    if (st[1] !== "전기 오븐" || dist(st[2], st[3], S.pos.x, S.pos.y) > 3.2) continue;
    const e = (st[5] || {})["전기"] || 0, cost = (S.balance || {})["oven.cost"] ?? 300;
    if (inv["전지"] && !gridNearC(st[2], st[3]) && e < cost * 2) A(e >= cost ? `전기 오븐에 전지 더 잇기 (${Math.floor(e / cost)}판)` : "전기 오븐에 전지 잇기", () => send({ t: "oven_on", id: st[0] }), e >= cost ? null : "E", { x: st[2], y: st[3], kind: "struct" }, "light");
    break;
  }
  // 전화기 (363장): 전지 잇기, 전화 걸기
  for (const st of S.structs) {
    if (st[1] !== "전화기" || dist(st[2], st[3], S.pos.x, S.pos.y) > 3.2) continue;
    const fi = st[5] || {}, at = { x: st[2], y: st[3], kind: "struct" }, grid = gridNearC(st[2], st[3]), n = telLinesC(st).length;
    if (!grid && !(fi["전기"] || 0)) A(inv["전지"] ? "전화기에 전지 잇기" : "전화기 · 전지를 잇거나 전기 길 곁에 두자", inv["전지"] ? () => send({ t: "tel_on", id: st[0] }) : null, inv["전지"] ? "E" : null, at, inv["전지"] ? "light" : "none");
    else if (n) A(`전화 걸기 · 따르릉 (저쪽 ${n}대${grid ? "" : `, 남은 ${fi["전기"]}번`})`, () => send({ t: "tel_ring", id: st[0] }), "E", at, "join");
    else A(`전화기 · 이어진 전화기가 없다 (${Math.round((S.balance || {})["tel.line"] ?? 300)}m 안에 한 대 더)`, null, null, at, "none");
    break;
  }
  // 목욕통 (362장): 물 붓기, 전지 잇기, 몸 담그기
  for (const st of S.structs) {
    if (st[1] !== "목욕통" || dist(st[2], st[3], S.pos.x, S.pos.y) > 3.2) continue;
    const fi = st[5] || {}, at = { x: st[2], y: st[3], kind: "struct" }, B_ = S.balance || {}, cost = B_["bath.cost"] ?? 300, hot = gridNearC(st[2], st[3]) || (fi["전기"] || 0) >= cost, water = fi["물"] || 0;
    if (water >= 1 && hot) A(`목욕통에 몸 담그기${me.ill === "고뿔" ? " · 고뿔이 낫는다" : me.warmth < 60 ? " · 언 몸이 녹는다" : ""}`, () => send({ t: "bath", id: st[0] }), "E", at, "rest");
    if (water < (B_["bath.water"] ?? 2) && inv["물 토기"]) A(`목욕통에 물 붓기 (${water}/${B_["bath.water"] ?? 2})`, () => send({ t: "bath_fill", id: st[0] }), water < 1 ? "E" : null, at, "gather");
    if (!hot && inv["전지"]) A("목욕통에 전지 잇기", () => send({ t: "bath_on", id: st[0] }), "E", at, "light");
    if (!water && !inv["물 토기"]) A("목욕통 · 물 토기로 물을 떠 와 붓자", null, null, at, "none");
    break;
  }
  // 재봉틀 (361장): 전지를 잇는다
  for (const st of S.structs) {
    if (st[1] !== "재봉틀" || dist(st[2], st[3], S.pos.x, S.pos.y) > 3.2) continue;
    if (inv["전지"] && !gridNearC(st[2], st[3])) A(((st[5] || {})["전기"] || 0) > 0 ? `재봉틀에 전지 더 잇기 (옷 ${Math.floor(((st[5] || {})["전기"] || 0) / ((S.balance || {})["sew.cost"] ?? 300))}벌)` : "재봉틀에 전지 잇기", () => send({ t: "sew_on", id: st[0] }), "E", { x: st[2], y: st[3], kind: "struct" }, "light");
    break;
  }
  // 전기난로 (353장): 전지를 잇는다
  for (const st of S.structs) {
    if (st[1] !== "전기난로" || dist(st[2], st[3], S.pos.x, S.pos.y) > 3.2) continue;
    if (inv["전지"] && !gridNearC(st[2], st[3])) A(((st[5] || {})["전기"] || 0) > 0 ? `전기난로에 전지 더 잇기 (${Math.round(((st[5] || {})["전기"] || 0) / 60)}분)` : "전기난로에 전지 잇기", () => send({ t: "heater_on", id: st[0] }), "E", { x: st[2], y: st[3], kind: "struct" }, "light");
    break;
  }
  // 탐조등 (352장): 망루에 달고 전지를 잇는다
  for (const st of S.structs) {
    if (st[1] !== "망루" || dist(st[2], st[3], S.pos.x, S.pos.y) > 3.4) continue;
    const fi = st[5] || {}, at = { x: st[2], y: st[3], kind: "struct" };
    if (inv["탐조등"] && !fi["탐조등"]) A("망루 꼭대기에 탐조등 달기", () => send({ t: "use", item: "탐조등" }), "E", at, "build");
    if (fi["탐조등"] && inv["전지"] && (fi["전기"] || 0) < 300 && !gridNearC(st[2], st[3])) A("탐조등에 전지 잇기", () => send({ t: "sl_on", id: st[0] }), "E", at, "light");
    break;
  }
  // 영사기 (350장): 밤에 튼다
  for (const st of S.structs) {
    if (st[1] !== "영사기" || dist(st[2], st[3], S.pos.x, S.pos.y) > 3.2) continue;
    const fi = st[5] || {}, dark = ((S.snaps[S.snaps.length - 1] || {}).dark || 0) > ((S.balance || {})["show.dark"] ?? 0.5), wired = gridNearC(st[2], st[3]);
    if (fi["상영"]) A("영사기가 돌아간다 · 다들 모여 본다", null, null, { x: st[2], y: st[3], kind: "struct" }, "none");
    else if (dark && (wired || inv["전지"])) A(`영사기 틀기${wired ? "" : " (전지 1)"} · 이웃이 모여든다`, () => send({ t: "show_on", id: st[0] }), "E", { x: st[2], y: st[3], kind: "struct" }, "talk");
    break;
  }
  // 전기밥솥 (347장): 전지를 잇는다
  for (const st of S.structs) {
    if (st[1] !== "전기밥솥" || dist(st[2], st[3], S.pos.x, S.pos.y) > 3.2) continue;
    const fi = st[5] || {};
    if (inv["전지"] && (fi["전기"] || 0) < ((S.balance || {})["cook.cost"] ?? 120) * 2) A((fi["전기"] || 0) > 0 ? `전기밥솥에 전지 더 잇기 (${Math.floor((fi["전기"] || 0) / ((S.balance || {})["cook.cost"] ?? 120))}번)` : "전기밥솥에 전지 잇기", () => send({ t: "cook_on", id: st[0] }), (fi["전기"] || 0) < ((S.balance || {})["cook.cost"] ?? 120) && !cookerNear("구운 고기") ? "E" : null, { x: st[2], y: st[3], kind: "struct" }, "light");
    break;
  }
  // 양수기 (345장): 전지를 잇는다
  for (const st of S.structs) {
    if (st[1] !== "양수기" || dist(st[2], st[3], S.pos.x, S.pos.y) > 3.2) continue;
    const fi = st[5] || {};
    if (inv["전지"] && (fi["전기"] || 0) < ((S.balance || {})["pump.charge"] ?? 1800)) A((fi["전기"] || 0) > 0 ? `양수기에 전지 더 잇기 (${Math.round((fi["전기"] || 0) / 60)}분)` : "양수기에 전지 잇기", () => send({ t: "pump_on", id: st[0] }), (fi["전기"] || 0) < 300 && !fi["돈다"] ? "E" : null, { x: st[2], y: st[3], kind: "struct" }, "light");
    break;
  }
  // 버킷리스트 (440장): 펼치기
  if (inv["버킷리스트"] && !(me.bucket || []).length) A("버킷리스트 펼쳐 꿈 적기", () => send({ t: "use", item: "버킷리스트" }), !(me.bucket || []).length && GUIDE.cur === "bucketread" ? "E" : null, null, "story");
  // 산적 (439장): 내주기, 맞서기
  if (me.bdtWarn) {
    const sh = inv["조가비"] || 0;
    if (sh > 0) A(`조가비 내주기 (${Math.max(1, Math.ceil(sh * ((S.balance || {})["bdt.toll"] ?? 0.5)))}개)`, () => send({ t: "bdt_pay" }), "E", null, "revive");
    if (["청동 검", "돌창", "쇠도끼", "구리 도끼", "돌도끼"].some((k) => inv[k])) A("산적과 맞서기", () => send({ t: "bdt_fight" }), sh > 0 ? "F" : "E", null, "stab");
  }
  // 생일 케이크 (438장): 생일날 촛불 불기
  if (inv["생일 케이크"] && (me.bdayToday || me.hunger < 30)) A(me.bdayToday ? "생일 케이크 먹기 (촛불 후~)" : "생일 케이크 먹기 (생일은 아니지만)", () => send({ t: "use", item: "생일 케이크" }), me.bdayToday && GUIDE.cur === "bdayblow" ? "E" : null, null, "eat");
  // 집들이 (437장): 내 집 안에서 잔치 열기
  { const hs = S.structs.find((st) => st[4] === me.id && recipes[st[1]] && recipes[st[1]].place === "shelter" && dist(st[2], st[3], S.pos.x, S.pos.y) < 3.5);
    if (hs && !(hs[5] || {})["집들이"]) {
      const need = (S.balance || {})["hwm.food"] ?? 3, have = (typeof foods !== "undefined" ? foods : []).reduce((a, k) => a + (inv[k] || 0), 0);
      A(have >= need ? `집들이 열기 (먹을 것 ${need}개로 상 차리기)` : `집들이 · 먹을 것 ${need}개가 있어야 상을 차린다 (${have})`, have >= need ? () => send({ t: "hwm_open", id: hs[0] }) : null, GUIDE.cur === "hwmopen" && have >= need ? "E" : null, null, "join");
    }
    const pt = (me.hwm || []).find((h) => hs && h[0] === hs[0]); if (pt) A(`집들이 잔치 중 · 손님 ${pt[2]}명 (${pt[1]}초)`, null, null, null, "none");
  }
  // 타임캡슐 (436장): 넣기, 봉하기, 열기
  for (const st of S.structs) {
    if (st[1] !== "타임캡슐" || dist(st[2], st[3], S.pos.x, S.pos.y) > ((S.balance || {})["cap.reach"] ?? 3)) continue;
    const at = { x: st[2], y: st[3], kind: "struct" }, fi = st[5] || {}, open = fi["봉"] || 0, mine = st[4] === me.id;
    if (!open) {
      if (!mine) continue;
      const n = Object.entries(fi).filter(([k]) => k.startsWith("물건:")).reduce((a, [, v]) => a + v, 0);
      const keep = (S.selItem && inv[S.selItem] && S.selItem !== "타임캡슐") ? S.selItem : ["사진", "편지", "진주", "조가비", "깃털", "솔방울", "낙엽", "돌", "나뭇가지"].find((k) => inv[k]);
      if (keep && n < ((S.balance || {})["cap.max"] ?? 5)) A(`타임캡슐에 ${keep} 넣기 (${n}/${(S.balance || {})["cap.max"] ?? 5})`, () => send({ t: "cap_put", id: st[0], item: keep }), GUIDE.cur === "capseal" && n < 1 ? "E" : null, at, "store");
      if (n > 0) A(`타임캡슐 봉하기 (${(S.balance || {})["cap.days"] ?? 12}일 뒤에 연다)`, () => send({ t: "cap_seal", id: st[0] }), GUIDE.cur === "capseal" ? "E" : null, at, "store");
    } else if ((S.clockDay || 0) >= open) A(mine ? "타임캡슐 열기 (그때의 나에게서)" : "먼저 간 이의 타임캡슐 열기", () => send({ t: "cap_open", id: st[0] }), "E", at, "loot");
    else if (mine) A(`타임캡슐 · ${open}일째에 연다 (${open - (S.clockDay || 0)}일 남음)`, null, null, at, "none");
  }
  // 눈사태 (435장): 파묻히면 눈 헤치기, 묻힌 이웃 파내기
  if ((me.avaBuried || 0) > 0) A(`눈 헤치기 (${me.avaBuried}초)`, () => send({ t: "ava_dig" }), "E", null, "dig");
  else for (const q of me.avaNear || []) {
    if (dist(q[2], q[3], S.pos.x, S.pos.y) > ((S.balance || {})["ava.reach"] ?? 3)) continue;
    A(inv["넉가래"] ? `${q[1]} 넉가래로 파내기` : `${q[1]} 맨손으로 파내기`, () => send({ t: "ava_dig", pid: q[0] }), "E", null, "dig");
  }
  // 청백기 (434장): 달리기 시합 열기
  for (const st of S.structs) {
    if (st[1] !== "청백기" || dist(st[2], st[3], S.pos.x, S.pos.y) > ((S.balance || {})["race.join"] ?? 8)) continue;
    const at = { x: st[2], y: st[3], kind: "struct" }, rc = (me.races || []).find((r) => r[0] === st[0]);
    if (rc) { A(`달리기 중! 동쪽 결승선까지 (${rc[3]}초)`, null, null, at, "none"); continue; }
    const n = curPeople().filter((q) => dist(q[1], q[2], st[2], st[3]) <= ((S.balance || {})["race.join"] ?? 8)).length;
    A(n >= 2 ? `달리기 시합 열기 (${n}명)` : "달리기 시합 · 함께 뛸 사람이 곁에 있어야 한다", n >= 2 ? () => send({ t: "race_open", id: st[0] }) : null, GUIDE.cur === "racerun" && n >= 2 ? "E" : null, at, "join");
  }
  // 세탁기 (433장): 물 붓기, 돌리기
  for (const st of S.structs) {
    if (st[1] !== "세탁기" || dist(st[2], st[3], S.pos.x, S.pos.y) > ((S.balance || {})["wash.reach"] ?? 3.2)) continue;
    const fi = st[5] || {}, at = { x: st[2], y: st[3], kind: "struct" }, need = (S.balance || {})["wash.water"] ?? 2;
    if ((fi["돎"] || 0) > 0) { A(`세탁기가 돈다 (${Math.ceil(fi["돎"])}초) · 곁에 있으면 함께 뽀송`, null, null, at, "none"); continue; }
    if ((fi["물"] || 0) < need) A(inv["물 토기"] ? `세탁기에 물 붓기 (${fi["물"] || 0}/${need})` : `세탁기에 물이 모자란다 (${fi["물"] || 0}/${need}) · 물 토기`, inv["물 토기"] ? () => send({ t: "wash_fill", id: st[0] }) : null, GUIDE.cur === "washrun" ? "E" : null, at, "store");
    else A(`세탁기 돌리기${inv["잿물"] ? " (잿물 넣어)" : ""}`, () => send({ t: "wash_run", id: st[0] }), GUIDE.cur === "washrun" ? "E" : null, at, "store");
  }
  // 냉장고 (344장): 전지 잇기, 고기 넣기, 고기·얼음 꺼내기
  for (const st of S.structs) {
    if (st[1] !== "냉장고" || dist(st[2], st[3], S.pos.x, S.pos.y) > 3.2) continue;
    const fi = st[5] || {}, at = { x: st[2], y: st[3], kind: "struct" }, food = (fi["생고기"] || 0) + (fi["물고기"] || 0);
    if (inv["전지"] && (fi["전기"] || 0) < ((S.balance || {})["fr.charge"] ?? 2400) && (!fi["찬"] || fi["전기"])) A((fi["전기"] || 0) > 0 ? `냉장고에 전지 더 잇기 (${Math.round((fi["전기"] || 0) / 60)}분)` : "냉장고에 전지 잇기", () => send({ t: "fr_on", id: st[0] }), (fi["전기"] || 0) < 300 ? "E" : null, at, "light");
    if ((inv["생고기"] || inv["물고기"]) && food < ((S.balance || {})["fr.cap"] ?? 12)) A(`냉장고에 고기 넣기 (${food})`, () => send({ t: "fr_put", id: st[0] }), "E", at, "store");
    if (st[4] === S.me.id && !bagFull(me)) for (const it of ["생고기", "물고기"]) if (fi[it] && (me.hunger < 60 || GUIDE.cur === "frtake")) A(`냉장고에서 ${it} 꺼내기 (${fi[it]})`, () => send({ t: "fr_take", id: st[0], item: it, n: 2 }), null, at, "store");
    if (!bagFull(me) && fi["얼음덩이"]) A(`냉장고에서 얼음덩이 꺼내기 (${fi["얼음덩이"]})`, () => send({ t: "fr_take", id: st[0], item: "얼음덩이", n: 1 }), GUIDE.cur === "frice" ? "E" : null, at, "store");
    break;
  }
  // 선풍기 (335장): 전지를 끼운다
  for (const st of S.structs) {
    if (st[1] !== "선풍기" || dist(st[2], st[3], S.pos.x, S.pos.y) > 3.2) continue;
    if (inv["전지"]) A(((st[5] || {})["전기"] || 0) > 0 ? `선풍기에 전지 더 끼우기 (${Math.round(((st[5] || {})["전기"] || 0) / 60)}분)` : "선풍기에 전지 끼우기", () => send({ t: "fan_on", id: st[0] }), "E", { x: st[2], y: st[3], kind: "struct" }, "light");
    break;
  }
  // 전등 (326장): 전지를 끼워 켠다
  for (const st of S.structs) {
    if (st[1] !== "전등" || dist(st[2], st[3], S.pos.x, S.pos.y) > 3.2) continue;
    if (inv["전지"]) A(((st[5] || {})["불"] || 0) > 0 ? `전등에 전지 더 잇기 (${Math.round(((st[5] || {})["불"] || 0) / 60)}분)` : "전등에 전지 끼워 켜기", () => send({ t: "jdg_on", id: st[0] }), "E", { x: st[2], y: st[3], kind: "struct" }, "light");
    break;
  }
  // 나눔 뒤주 (323장): 누구나 넣고, 배고프면 누구나 한 끼 꺼내 먹는다
  for (const st of S.structs) {
    if (st[1] !== "나눔 뒤주" || dist(st[2], st[3], S.pos.x, S.pos.y) > ((S.balance || {})["dj.reach"] ?? 2.5) - 0.3) continue;
    const fi = st[5] || {}, at = { x: st[2], y: st[3], kind: "struct" }, n = Object.entries(fi).reduce((a, [k, v]) => a + (foods.includes(k) ? v : 0), 0);
    if (n > 0 && (me.hunger ?? 100) < ((S.balance || {})["dj.hungry"] ?? 50)) A(`뒤주에서 한 끼 꺼내 먹기 (${n})`, () => send({ t: "dj_take", id: st[0] }), "E", at, "eat");
    const give = foods.filter((k) => inv[k] && k !== "초코바").sort((a, b) => (foodVal[b] || 0) - (foodVal[a] || 0))[0];
    if (give && n < ((S.balance || {})["dj.cap"] ?? 20)) A(`뒤주에 ${give} 넣기 (${n})`, () => send({ t: "dj_put", id: st[0], item: give }), GUIDE.cur === "djput" ? "E" : null, at, "give");
    break;
  }
  // 연못: 연근 묻기·연잎·연근 거두기 (212장)
  for (const st of S.structs) {
    if (st[1] !== "연못" || dist(st[2], st[3], S.pos.x, S.pos.y) > ((S.balance || {})["yeon.reach"] ?? 2.5) - 0.3) continue;
    const fi = st[5] || {}, at = { x: st[2], y: st[3], kind: "struct" }, mine = st[4] === me.id, g = fi["자람"] || 0, sea = S.wx && S.wx.season;
    { const bc = (S.balance || {})["bung.cap"] ?? 8, bn = fi["붕어"] || 0; if (inv["물고기"] && bn < bc) A(`연못에 붕어 풀어 주기 (${bn}마리)`, () => send({ t: "bung_put", id: st[0] }), GUIDE.cur === "bungput" ? "E" : null, at, "gather"); if (mine && bn > 2) A(`붕어 한 마리 건지기 (${bn}마리)`, () => send({ t: "bung_take", id: st[0] }), null, at, "gather"); }   // 317장
    if (mine && !fi["연"] && inv["연근"] && sea !== "겨울") A("연못에 연근 묻기", () => send({ t: "yeon_plant", id: st[0] }), "E", at, "gather");
    else if (mine && fi["연"] && g >= 100 && sea === "여름") A("연잎 따기", () => send({ t: "yeon_take", id: st[0] }), "E", at, "gather");
    else if (mine && fi["연"] && g >= 100 && sea === "가을") A("연근 캐기", () => send({ t: "yeon_take", id: st[0] }), "E", at, "gather");
    else A(`연못 · ${!fi["연"] ? "연근을 묻으면 연이 자란다" : g < 100 ? `연잎이 떠오르는 중 ${Math.floor(g)}%` : sea === "여름" ? "연꽃이 피었다" : "연이 쉰다"}`, null, null, at, "none");
    break;
  }
  // 부엉이 집: 밑에 쌓인 펠릿 줍기 (206장)
  for (const st of S.structs) {
    if (st[1] !== "부엉이 집" || dist(st[2], st[3], S.pos.x, S.pos.y) > ((S.balance || {})["owl.reach"] ?? 3) - 0.3) continue;
    const fi = st[5] || {}, n = fi["펠릿"] || 0, at = { x: st[2], y: st[3], kind: "struct" };
    if (n >= 1 && st[4] === me.id) A(`부엉이 집 밑 줍기 (덩이 ${n})`, () => send({ t: "owl_take", id: st[0] }), "E", at, "gather");
    else A(`부엉이 집 · ${fi["부엉이"] ? "부엉이가 산다" : "밤에 부엉이를 기다린다"}`, null, null, at, "none");
    break;
  }
  // 표고 골목: 표고목에서 따기 (200장)
  for (const st of S.structs) {
    if (st[1] !== "표고목" || dist(st[2], st[3], S.pos.x, S.pos.y) > ((S.balance || {})["pyogo.reach"] ?? 3) - 0.3) continue;
    const fi = st[5] || {}, n = fi["표고"] || 0, gr = fi["자람"] || 0, at = { x: st[2], y: st[3], kind: "struct" };
    if (n >= 1 && st[4] === me.id) A(`표고 따기 (${n}송이)`, () => send({ t: "pyogo_take", id: st[0] }), "E", at, "gather");
    else A(`표고목 · ${gr < 100 ? `균사 퍼지는 중 ${Math.floor(gr)}%` : (S.wx && S.wx.pyogoWet ? "표고가 돋는 중" : "비 온 뒤에 돋는다")}`, null, null, at, "none");
    break;
  }
  // 고로쇠: 수액 받이에서 따르기 (198장)
  for (const st of S.structs) {
    if (st[1] !== "수액 받이" || dist(st[2], st[3], S.pos.x, S.pos.y) > ((S.balance || {})["sap.reach"] ?? 3) - 0.3) continue;
    const v = (st[5] || {})["수액"] || 0, at = { x: st[2], y: st[3], kind: "struct" };
    if (v >= 1 && st[4] === me.id) A(`고로쇠물 따르기 (${Math.floor(v)}사발)`, () => send({ t: "sap_take", id: st[0] }), "E", at, "gather");
    else A(`수액 받이 · ${S.wx && S.wx.sap ? `똑똑 고이는 중 ${v.toFixed(1)}사발` : "늦겨울·이른 봄 낮에 고인다"}`, null, null, at, "none");
    break;
  }
  // 보리밟기: 들뜬 보리밭 밟기 (197장)
  for (const st of S.structs) {
    const fi = st[5] || {};
    if (st[1] !== "밭" || !fi["보리"] || !fi["들뜸"] || dist(st[2], st[3], S.pos.x, S.pos.y) > ((S.balance || {})["bori.reach"] ?? 3.5) - 0.3) continue;
    A(`보리밟기 (들뜸 ${fi["들뜸"]}단계)${st[4] === me.id ? "" : " · 이웃 밭"}`, () => send({ t: "bori_tread", id: st[0] }), fi["들뜸"] >= 2 || GUIDE.cur === "boritread" ? "E" : null, { x: st[2], y: st[3], kind: "struct" }, "gather");
    break;
  }
  // 모내기: 모판에 볍씨·모 찌기, 빈 논에 모내기 (195장)
  for (const st of S.structs) {
    if ((st[1] !== "모판" && st[1] !== "논") || dist(st[2], st[3], S.pos.x, S.pos.y) > ((S.balance || {})["mo.reach"] ?? 3.5) - 0.3) continue;
    const fi = st[5] || {}, at = { x: st[2], y: st[3], kind: "struct" }, season = S.wx && ["봄", "여름"].includes(S.wx.season);
    if (st[1] === "모판") {
      if (fi["모"]) A(`모 찌기 (${fi["모"]}포기)`, () => send({ t: "mo_pull", id: st[0] }), "E", at, "gather");
      else if (!fi["볍씨"] && inv["볍씨"] && season) A("모판에 볍씨 뿌리기", () => send({ t: "mo_seed", id: st[0] }), GUIDE.cur === "moseed" ? "E" : null, at, "farm");
      else continue;
    } else {
      if (!inv["모"] || st[4] !== me.id || ["씨앗", "콩", "볍씨", "배추씨", "목화씨", "참외씨", "호박씨", "메밀", "보리", "옥수수씨", "감자", "들깨", "무씨", "고구마"].some((c) => fi[c]) || !(fi["물꼬"] || (fi["물"] || 0) >= ((S.balance || {})["farm.paddy_wet"] ?? 40))) continue;
      A(`논에 모내기 (모 ${Math.min(inv["모"], (S.balance || {})["mo.max"] ?? 6)}포기)`, () => send({ t: "mo_plant", id: st[0] }), GUIDE.cur === "moplant" ? "E" : null, at, "farm");
    }
    break;
  }
  // 떡메치기: 떡판에서 쌀밥을 쳐 인절미 (194장)
  for (const st of S.structs) {
    if (st[1] !== "떡판" || dist(st[2], st[3], S.pos.x, S.pos.y) > ((S.balance || {})["ttok.reach"] ?? 3) - 0.3) continue;
    const fi = st[5] || {}, need = (S.balance || {})["ttok.rice"] ?? 2, hits = (S.balance || {})["ttok.hits"] ?? 6;
    if (!inv["떡메"] || (!fi["밥"] && (inv["쌀밥"] || 0) < need)) continue;
    A(fi["밥"] ? `떡메 치기 (메질 ${fi["메"] || 0}/${hits})${fi["치는중"] ? " · 함께 쿵덕쿵" : ""}` : `떡판에 쌀밥 ${need}그릇 올려 떡메 치기`, () => send({ t: "ttok_pound", id: st[0] }), GUIDE.cur === "ttokpound" || fi["치는중"] ? "E" : null, { x: st[2], y: st[3], kind: "struct" }, "craft");
    break;
  }
  // 화로: 내 집에 들이기·숯 묻기 (193장)
  for (const st of S.structs) {
    if (!(recipes[st[1]] && recipes[st[1]].home) || st[4] !== me.id || dist(st[2], st[3], S.pos.x, S.pos.y) > ((S.balance || {})["hwaro.reach"] ?? 4) - 0.4) continue;
    const fi = st[5] || {}, at = { x: st[2], y: st[3], kind: "struct" };
    if (!fi["화로"]) { if (inv["화로"]) A("집 안에 화로 들이기", () => send({ t: "hwaro_set", id: st[0] }), GUIDE.cur === "hwaroset" ? "E" : null, at, "build"); }
    else if ((inv["숯"] || inv["장작"]) && (fi["숯불"] || 0) < ((S.balance || {})["hwaro.cap"] ?? 3600) - 60) A(`화로에 ${inv["숯"] ? "숯" : "장작"} 묻기 (숯불 ${Math.round((fi["숯불"] || 0) / 150)}시간)`, () => send({ t: "hwaro_fill", id: st[0] }), GUIDE.cur === "hwarofill" || (S.wx && S.wx.season === "겨울" && !(fi["숯불"] > 0)) ? "E" : null, at, "fuel");
    else continue;
    break;
  }
  // 달집: 대보름 밤에 불 놓기 (192장)
  for (const st of S.structs) {
    if (st[1] !== "달집" || dist(st[2], st[3], S.pos.x, S.pos.y) > ((S.balance || {})["daljip.reach"] ?? 3.5) - 0.4) continue;
    const snap = S.snaps[S.snaps.length - 1] || {}, burning = ((st[5] || {})["탐"] || 0) > (snap.time || 0);
    if (burning) A("달집이 활활 탄다 · 소원 빌기", null, null, { x: st[2], y: st[3], kind: "struct" }, "none");
    else if (S.wx && S.wx.daebo && (snap.dark || 0) >= ((S.balance || {})["daljip.dark"] ?? 0.4)) A(`달집에 불 놓기${me.torch > 0 || me.lighter > 0 ? "" : " (불씨가 있어야 한다)"}`, () => send({ t: "daljip_light", id: st[0] }), "E", { x: st[2], y: st[3], kind: "struct" }, "light");
    else A(S.wx && S.wx.daebo ? "달집: 달이 뜨면 태운다" : "달집: 정월 대보름 밤에 태운다", null, null, { x: st[2], y: st[3], kind: "struct" }, "none");
    break;
  }
  // 메밀꽃: 꽃 핀 메밀밭 곁에서 바라보기 (190장)
  for (const st of S.structs) {
    const fd = st[5] || {}, gr = fd["자람"] || 0, B_ = S.balance || {};
    if (st[1] !== "밭" || !fd["메밀"] || gr < (B_["memil.bloom_from"] ?? 30) || gr >= (B_["memil.bloom_to"] ?? 95) || (S.wx && S.wx.season === "겨울") || dist(st[2], st[3], S.pos.x, S.pos.y) > (B_["memil.view_r"] ?? 5) - 0.4) continue;
    if (!me.memilToday) A("하얀 메밀꽃밭 바라보기", () => send({ t: "memil_view", id: st[0] }), GUIDE.cur === "memilview" ? "E" : null, { x: st[2], y: st[3], kind: "struct" }, "none");
    break;
  }
  // 우렁이: 물 찬 논·강가에서 줍기, 내 논에 풀기, 내 물독에 넣기 (189장)
  {
    const B_ = S.balance || {}, rr = (B_["urung.reach"] ?? 3.5) - 0.4, winter = S.wx && S.wx.season === "겨울";
    const pd = S.structs.find((st) => st[1] === "논" && ((st[5] || {})["물"] || 0) >= (B_["urung.wet"] ?? 50) && dist(st[2], st[3], S.pos.x, S.pos.y) <= rr);
    const dk = ((S.snaps[S.snaps.length - 1] || {}).dark || 0) > 0.6;
    if (!winter && (pd || me.mukWater) && (!dk || me.torch > 0)) A("진흙 더듬어 우렁이 줍기", () => send({ t: "urung_pick" }), GUIDE.cur === "urungpick" ? "E" : null, pd ? { x: pd[2], y: pd[3], kind: "struct" } : null, "gather");
    if (inv["메기"]) for (const st of S.structs) {   // 303장 메기 독
      if (st[4] !== me.id || st[1] !== "물독" || (st[5] || {})["메기"] || dist(st[2], st[3], S.pos.x, S.pos.y) > 3.2) continue;
      const wet = ((st[5] || {})["물"] || 0) >= ((S.balance || {})["megi.water"] ?? 20);
      A(wet ? "물독에 메기 넣기 (지진을 먼저 안다)" : "물독에 메기 넣기 · 물을 더 채우자", wet ? () => send({ t: "megi_jar", id: st[0] }) : null, GUIDE.cur === "megijar" && wet ? "E" : null, { x: st[2], y: st[3], kind: "struct" }, wet ? "build" : "none");
      break;
    }
    if (inv["우렁이"]) for (const st of S.structs) {
      if (st[4] !== me.id || (st[1] !== "논" && st[1] !== "물독") || (st[5] || {})["우렁이"] || dist(st[2], st[3], S.pos.x, S.pos.y) > rr) continue;
      const pad = st[1] === "논";
      A(pad ? "논에 우렁이 풀기 (김을 갉아 먹는다)" : "물독에 우렁이 넣기 (옛이야기처럼...)", () => send({ t: pad ? "urung_set" : "urung_jar", id: st[0] }), GUIDE.cur === (pad ? "urungset" : "urungjar") ? "E" : null, { x: st[2], y: st[3], kind: "struct" }, "build");
      break;
    }
  }
  if ((me.inv || {})["할미꽃 물"]) { const B_ = S.balance || {}, f = S.structs.find((st) => st[1] === "밭" && (st[5] || {})["진딧물"] && dist(st[2], st[3], S.pos.x, S.pos.y) <= (B_["aph.reach"] ?? 3.5) - 0.4); if (f) A("진딧물 낀 밭에 할미꽃 물 뿌리기", () => send({ t: "hlm_spray", id: f[0] }), "E", { x: f[2], y: f[3], kind: "struct" }, "revive"); }   // 할미꽃 물 (628장)
  // 진딧물: 재 뿌리기 / 무당벌레 놓기 (308장)
  for (const st of S.structs) {
    const B_ = S.balance || {};
    if (st[1] !== "밭" || dist(st[2], st[3], S.pos.x, S.pos.y) > (B_["aph.reach"] ?? 3.5) - 0.4) continue;
    const fd = st[5] || {}, at = { x: st[2], y: st[3], kind: "struct" }, guarded = (fd["무당벌레"] ?? -1) >= (S.clockDay || 0), ash = B_["aph.ash"] ?? 2;
    if (fd["진딧물"] && inv["무당벌레"]) A("밭에 무당벌레 놓아 주기 (진딧물을 먹는다)", () => send({ t: "aph_lady", id: st[0] }), "E", at, "revive");
    else if (fd["진딧물"] && (inv["재"] || 0) >= ash) A(`진딧물 낀 잎에 재 뿌리기 (재 ${ash})`, () => send({ t: "aph_ash", id: st[0] }), "E", at, "revive");
    else if (fd["진딧물"]) A(`진딧물이 꼈다 · 재 ${ash}줌이나 무당벌레가 있어야 한다`, null, null, at, "none");
    else if (inv["무당벌레"] && !guarded && st[4] === me.id) A("밭에 무당벌레 풀어 두기 (진딧물을 막는다)", () => send({ t: "aph_lady", id: st[0] }), null, at, "build");
    else continue;
    break;
  }
  // 두더지: 밭 곁에서 굴 파 잡기 / 바람개비 꽂기 (162장)
  for (const st of S.structs) {
    const B_ = S.balance || {};
    if (st[1] !== "밭" || dist(st[2], st[3], S.pos.x, S.pos.y) > (B_["mole.reach"] ?? 4) - 0.4) continue;
    const fd = st[5] || {}, at = { x: st[2], y: st[3], kind: "struct" }, mine = st[4] === me.id;
    if (fd["두더지"]) A(`두더지 굴 파서 잡기${inv["돌괭이"] ? " (돌괭이)" : " (맨손이라 잘 놓친다)"}${mine ? "" : " · 이웃 밭"}`, () => send({ t: "mole_catch", id: st[0] }), "E", at, "revive");
    else if (inv["바람개비"] && !fd["바람개비"] && mine) A("밭에 바람개비 꽂기 (두더지가 덜 온다)", () => send({ t: "pinwheel_set", id: st[0] }), GUIDE.cur === "pinwheel" ? "E" : null, at, "build");
    else continue;
    break;
  }
  // 널뛰기: 널 곁에서, 부르는 거리 안 사람과
  for (const st of S.structs) {
    const bl = S.balance || {};
    if (st[1] !== "널" || dist(st[2], st[3], S.pos.x, S.pos.y) > (bl["neol.reach"] ?? 2.5)) continue;
    const at = { x: st[2], y: st[3], kind: "struct" }, call = bl["neol.call"] ?? 12;
    let o = null, od = call; for (const q of curPeople()) { if (q[0] === me.id || (q[4] & 2)) continue; const d = dist(q[1], q[2], S.pos.x, S.pos.y); if (d < od) { od = d; o = q; } }
    if (!o) { A("널 · 맞은편에 올라설 사람이 곁에 있어야 한다", null, null, at, "none"); break; }
    const nm = o[5] || "이웃", r = ((me.neolRest || {})[o[0]] || 0);
    A(r > 0 ? `널뛰기: 숨 고르는 중 (${r}초)` : `${nm}와(과) 널뛰기 (몸이 후끈, 담 너머가 보인다)`, r > 0 ? null : () => send({ t: "neol_jump", id: o[0] }), r > 0 ? null : "E", at, r > 0 ? "none" : "story");
    break;
  }
  // 나루터: 맞은편 짝이 있으면 배로 건넌다
  for (const st of S.structs) {
    if (st[1] !== "나루터" || dist(st[2], st[3], S.pos.x, S.pos.y) > ((S.balance || {})["naru.reach"] ?? 3.5)) continue;
    const bl = S.balance || {}, side = st[2] > riverX(st[3]) ? 1 : -1, pair = S.structs.find((o) => o[1] === "나루터" && o[0] !== st[0] && (o[2] > riverX(o[3]) ? 1 : -1) !== side && Math.abs(o[3] - st[3]) <= (bl["naru.pair"] ?? 30));
    const v = (S.villages || []).find((v) => v[0] === me.village), free = st[4] === me.id || (v && (v[5] || []).includes(st[4])), fee = bl["naru.fee"] ?? 1, frozen = S.wx && S.wx.season === "겨울";
    if (!pair) A("나루터 · 맞은편에도 나루터가 있어야 배가 오간다", null, null, null, "none");
    else if (frozen) A("나루터 · 강이 얼면 배를 못 띄운다", null, null, null, "none");
    else A(`나룻배로 강 건너기${free ? "" : ` (뱃삯 조가비 ${fee})`}`, free || (inv["조가비"] || 0) >= fee ? () => send({ t: "naru_cross", id: st[0] }) : null, "E", { x: st[2], y: st[3], kind: "struct" }, free || (inv["조가비"] || 0) >= fee ? "story" : "none");
    break;
  }
  // 강강술래: 밤, 곁에 넷 넘게 모이면
  { const bl = S.balance || {}, dk = (S.snaps[S.snaps.length - 1] || {}).dark || 0;
    if (dk > 0.5 && !me.gangTonight && !me.ganging && !(S.wx && (S.wx.w === "rain" || S.wx.w === "storm"))) {
      const n = curPeople().filter((q) => !(q[4] & 2) && dist(q[1], q[2], S.pos.x, S.pos.y) <= (bl["gang.range"] ?? 10)).length, need = bl["gang.min"] ?? 4;
      if (n >= 2) A(n >= need ? `강강술래 열기 (${n}명이 손을 잡는다)` : `강강술래 · 손잡을 사람이 모자란다 (${n}/${need})`, n >= need ? () => send({ t: "ganggang" }) : null, null, null, n >= need ? "story" : "none");
    }
  }
  // 김장: 가을·겨울, 내 집 곁에서 (철마다 한 번)
  { const h = homeStruct(), bl = S.balance || {}, ssn = S.wx && S.wx.season;
    if (h && (ssn === "가을" || ssn === "겨울") && !me.gimjangDone && (inv["배추"] || 0) > 0 && dist(h[2], h[3], S.pos.x, S.pos.y) <= (bl["kimchi.home"] ?? 6)) {
      const nb = bl["kimchi.batch"] ?? 6, ns = bl["kimchi.salt"] ?? 2, ok = (inv["배추"] || 0) >= nb && (inv["소금"] || 0) >= ns && inv["토기"];
      const help = curPeople().filter((q) => q[0] !== me.id && !(q[4] & 2) && dist(q[1], q[2], S.pos.x, S.pos.y) <= (bl["kimchi.range"] ?? 10)).length;
      A(ok ? `김장하기 (배추 ${nb} · 소금 ${ns}${help ? ` · 이웃 ${help}명이 거든다` : ""})` : `김장 · 배추 ${nb}, 소금 ${ns}, 토기가 있어야 한다`, ok ? () => send({ t: "gimjang" }) : null, null, null, ok ? "story" : "none");
    }
  }
  // 줄다리기: 마을 깃발 앞에서 동아줄을 펼친다 (철마다 한 번)
  { const v = (S.villages || []).find((v) => v[0] === me.village), bl = S.balance || {};
    if (v && inv["동아줄"] && !me.julDone && dist(v[2], v[3], S.pos.x, S.pos.y) <= (bl["jul.reach"] ?? 8)) {
      const n = curPeople().filter((q) => !(q[4] & 2) && dist(q[1], q[2], v[2], v[3]) < (bl["jul.range"] ?? 30)).length + (curPeople().some((q) => q[0] === me.id) ? 0 : 1), need = bl["jul.min"] ?? 3;
      A(n >= need ? `줄다리기 (${n}명이 모였다)` : `줄다리기 · 사람이 모자란다 (${n}/${need})`, n >= need ? () => send({ t: "juldarigi" }) : null, null, null, n >= need ? "story" : "none");
    }
  }
  // 대동제: 마을 한가운데에서 (철마다 한 번)
  { const v = (S.villages || []).find((v) => v[0] === me.village), FD = ["쌀밥", "된장국", "떡", "고기 국", "콩조밥", "조 죽", "구운 고기", "구운 물고기", "육포", "말린 생선", "도토리묵", "꿀떡", "열매"];
    if (v && dist(v[2], v[3], S.pos.x, S.pos.y) <= ((S.balance || {})["daedong.reach"] ?? 15) && !me.daedongDone) {
      const need = (S.balance || {})["daedong.food"] ?? 6, st = S.structs.find((x) => x[1] === "창고" && x[4] === me.id && dist(x[2], x[3], S.pos.x, S.pos.y) < 15);
      const have = FD.reduce((a, f) => a + (inv[f] || 0) + (st ? ((st[5] || {})[f] || 0) : 0), 0);
      A(have >= need ? `'${v[1]}' 대동제 열기 (먹을거리 ${need}${inv["막걸리"] ? " · 막걸리" : ""})` : `대동제 · 먹을거리가 ${need}개 있어야 한다 (${have})`, have >= need ? () => send({ t: "daedong" }) : null, null, null, have >= need ? "story" : "none");
    }
  }
  // 메뚜기 떼: 곁에서 잡기
  { const lc = (S.lc || []).find((l) => dist(l[1], l[2], S.pos.x, S.pos.y) < 4); if (lc) A(`메뚜기 잡기 (떼 ${lc[3]})`, () => send({ t: "locust_catch" }), "E", null, "gather"); }
  // 성묘: 먼저 간 사람의 무덤 벌초 (하루 한 번)
  for (const g of S.graves) {
    if (!g[3] || g[6] === "drop" || dist(g[1], g[2], S.pos.x, S.pos.y) > 2.9) continue;
    if (!g[10]) {   // 304장 상여: 이웃이 모이면 상엿소리를 메겨 꽃상여로 보낸다
      const B_ = S.balance || {}, need = B_["sangyeo.need"] ?? 2, nn = curPeople().filter((q) => q[0] !== me.id && !(q[4] & 2) && dist(q[1], q[2], g[1], g[2]) <= (B_["sangyeo.r"] ?? 8) - 0.3).length;
      if (nn >= need) A(`상엿소리 메기기 · ${g[3]}을(를) 꽃상여로 보내기 (곁 ${nn}명)`, () => send({ t: "sangyeo", id: g[0] }), GUIDE.cur === "sangyeo" ? "E" : null, { x: g[1], y: g[2], kind: "grave" }, "join");
      else A(`곡하기 "아이고…" · 이웃을 불러 꽃상여로 보내자 (${nn}/${need})`, () => send({ t: "gok", id: g[0] }), GUIDE.cur === "sangyeo" ? "E" : null, { x: g[1], y: g[2], kind: "grave" }, "join");
    }
    const at = { x: g[1], y: g[2], kind: "grave" }, cut = ["청동 낫", "돌날", "쇠도끼"].find((k) => inv[k]), offer = ["떡", "꿀떡", "곶감", "구운 고기", "구운 물고기", "삶은 알", "두부", "콩조밥", "쌀밥", "도토리묵", "열매"].find((k) => inv[k]);
    if ((me.tendedToday || []).includes(g[0])) A(`${g[3]}의 무덤 · 오늘 벌초했다`, null, null, at, "none");
    else if (cut) A(`${g[3]}의 무덤 벌초하기${offer ? ` · ${offer} 올리기` : ""}${me.chuseok ? " (추석 성묘)" : ""}${g[9] ? " · 풀이 무성하다" : ""}`, () => send({ t: "grave_tend", id: g[0] }), g[9] ? "E" : null, at, "story");
    else A(`${g[3]}의 무덤${g[9] ? " · 풀이 무성하다" : ""} · 돌날이나 낫이 있어야 벌초한다`, null, null, at, "none");
    break;
  }
  // 무덤·짐 (안내가 가리키는 무덤·짐부터: 무덤 곁에 떨어진 짐이 무덤 단추에 가려 못 줍던 것, run34 201일째)
  const gRef = GUIDE.target && GUIDE.target.kind === "grave" ? GUIDE.target : S.pos;
  for (const g of S.graves.filter((g) => dist(g[1], g[2], S.pos.x, S.pos.y) <= 2.8).sort((a, b) => dist(a[1], a[2], gRef.x, gRef.y) - dist(b[1], b[2], gRef.x, gRef.y))) {
    const hasInv = Object.keys(g[7]).length, unread = g[3] && (g[8] || []).some((n) => !S.memories.includes(n) && !(me.knows || []).includes(n));   // 재미 시험: 읽은 뒤에도 S.memories(들어올 때만 받음)엔 없어 "무덤 곁 그림 살피기"가 남아 38번
    const want = GUIDE.target && GUIDE.target.kind === "grave" && GUIDE.target.item && g[7][GUIDE.target.item] && dist(GUIDE.target.x, GUIDE.target.y, g[1], g[2]) < 0.5 ? GUIDE.target.item : null;   // 재미 시험 11: 가방이 거의 차서 빗나간 화살 줍기 단추가 숨어 화살 곁에 8시간 서 있었다
    if (!g[3] && hasInv && bagFull(me) && !Object.keys(g[7]).every((k) => k === "조가비")) continue;   // 가방이 꽉 차면 떨어진 짐은 못 줍는다 (run31: 밤새 줍기만 되풀이)
    if (!g[3] && hasInv && Object.entries(me.inv).reduce((a, [k, b]) => a + (k === "조가비" ? 0 : b), 0) + Object.entries(g[7]).reduce((a, [k, b]) => a + (k === "조가비" ? 0 : b), 0) > (me.cap || 30) - 2 && !want && !Object.keys(g[7]).some((k) => k === "조가비" || (GUIDE.craftName && recipes[GUIDE.craftName] && (recipes[GUIDE.craftName].need || {})[k]))) continue;   // run34 337일째: 가방이 거의 찬 채 진흙을 캐러 가며 내려놓기와 곁 짐 줍기를 반나절 되풀이. 걸어가는 길엔 지금 쓸 것만 줍는다
    if (hasInv && g[11] && g[11] !== me.id) { A(`${g[3]}의 무덤 · 유언장에 다른 이에게 남긴 짐`, null, null, { x: g[1], y: g[2], kind: "grave" }, "none"); break; }   // 유언장 (384장)
    if (hasInv || unread) {
      const label = !g[3] ? "떨어진 물건 줍기" : hasInv && g[11] === me.id ? `${g[3]}이(가) 유언장에 남긴 짐 챙기기` : hasInv ? `${g[3]}의 무덤에서 짐 챙기기` : `${g[3]}의 무덤 곁 그림 살피기`;
      const justDropped = !g[3] && !want && Object.keys(g[7]).every((k) => (GUIDE.dropped || {})[k] > Date.now());   /* 재미 시험: r34 336일째 방금 내려놓은 짐을 E 가 곧바로 도로 주움 → 3분은 E 맨 뒤 */
      A(label, () => send({ t: "loot", id: g[0], first: want || undefined }), null, { x: g[1], y: g[2], kind: "grave" }, justDropped ? "setting" : "loot");
      break;
    }
  }
  // 자원 (가까운 것부터, 종류마다 하나)
  const rs = nearbyRes(2.6).filter((r) => r.amt > 0);
  const seen = new Set();
  for (const r of rs) {
    if (seen.has(r.kind)) continue; seen.add(r.kind);
    const at = { x: r.x, y: r.y, kind: r.kind, id: r.id };
    A((RES_NAME[r.kind] || [r.kind, r.kind + " 줍기"])[1] + (r.kind === "hive" && !(me.torch > 0) && !S.fires.some((f) => f[4] && dist(f[1], f[2], S.pos.x, S.pos.y) < 5) ? " (연기가 없으면 쏘인다!)" : "") + (bagFull(me) ? " · 가방이 꽉 찼다" : ""), () => send({ t: "gather", id: r.id }), null, at, bagFull(me) ? "none" : "gather");   /* 재미 시험: r34 336일째 꽉 찬 가방으로 E 맨 앞 '열매 따기' 94번 ("더 들 수 없다") → 꽉 차면 E 뒤쪽 */
    acts[acts.length - 1].basic = !bagFull(me);   // 그냥 줍기: 같은 자리의 곁다리 일(도라지 캐기 등)보다 E 가 먼저
    if (r.kind === "tree" && me.ntr && me.ntr[0] && r.amt >= ((S.balance || {})["ntr.big"] ?? 3) && !(typeof isPineTree === "function" && isPineTree(r))) A(`나무 타기 (${me.ntr[1]}%)`, () => send({ t: "ntr_climb", id: r.id }), null, at, "gather");   // 599장
    if (r.kind === "tree" && me.sgi && me.sgi[0] > 0 && typeof isPineTree === "function" && isPineTree(r) && !me.sgi.includes(r.id) && (inv["돌날"] || inv["돌도끼"])) A("송기 벗기기", () => send({ t: "sgi_peel", id: r.id }), null, at, "gather");   // 594장
    if (r.kind === "tree" && typeof isPineTree === "function" && isPineTree(r) && !(me.sgDone || []).includes(r.id) && !(S.wx && ["rain", "storm"].includes(S.wx.w))) A("솔가리 긁기 (불쏘시개)", () => send({ t: "sg_rake", id: r.id }), null, at, "gather");   // 296장
    if (r.kind === "tree" && (inv["돌도끼"] || inv["구리 도끼"] || inv["쇠도끼"]) && r.amt >= 2) A(`장작 패기 (${inv["전기톱"] && ((me.sawLeft || 0) > 0 || inv["전지"]) ? "전기톱" : inv["쇠도끼"] ? "쇠도끼" : inv["구리 도끼"] ? "구리 도끼" : "돌도끼"})` + (bagFull(me) ? " · 가방이 꽉 찼다" : ""), () => send({ t: "gather", id: r.id, mode: "log" }), null, at, bagFull(me) ? "none" : "gather");   /* 재미 시험: r34 398일째 꽉 찬 가방으로 E 장작 패기 24번 "더 들 수 없다" */
  }
  if (!rs.length && !acts.length) { const empty = nearbyRes(2.6)[0]; if (empty) A(`${RES_NAME[empty.kind][0]}: 지금은 남은 게 없다`, null, null, { x: empty.x, y: empty.y, kind: empty.kind }, "none"); }
  // 잠
  const snap = S.snaps[S.snaps.length - 1];
  // 불가 이야기: 밤, 타는 불 곁, 깨어 있는 사람이 곁에 있을 때
  if (snap && snap.dark > 0.45 && me.safe === "fire" && !(me.act && me.act[0] === "sleep")
      && curPeople().some((q) => q[0] !== me.id && dist(q[1], q[2], S.pos.x, S.pos.y) < 6)) {
    A(inv["호랑이 가죽"] ? "불가에서 호랑이 잡은 이야기하기" : "불가에서 예전 세상 이야기하기", () => send({ t: "story" }), null, null, "story");
  }
  if (me.act && me.act[0] === "sleep") A("잠에서 깨기", () => send({ t: "sleep", on: false }), null, null, "revive");
  else if (snap && snap.dark > 0.45 && (["fire", "shelter", "wreck", "fence"].includes(me.safe) || me.bagOk) && me.warmth >= ((S.balance || {})["sleep.wake_cold"] ?? 35) + 5) A("눈 붙이기 (꿈에서 기억이 떠오른다)", () => send({ t: "sleep", on: true }), null, null, "greetKnown");
  // 가방이 꽉 차서 안내가 바라는 재료를 못 들 때: 남는 것을 내려놓기
  if ((GUIDE.craftName || (GUIDE.target && GUIDE.target.want === "내려놓기")) && bagFull(me)) {   // 창고가 꽉 차 배고픈데 짐 둘 곳이 없을 때도
    const sp = bagSurplus(me);
    if (sp) A(`가방이 꽉 찼다: ${sp[0]} ${sp[1]}개 내려놓기`, () => { send({ t: "drop", item: sp[0], n: sp[1] }); (GUIDE.dropped = GUIDE.dropped || {})[sp[0]] = Date.now() + 180000; }, null, null, "store");
  }
  // 청동 거울: 해 있는 낮에 비추면 이웃이 기뻐하고 호랑이가 달아난다 (식는 동안 me.mirrorHot 은 단추 감춤 — 재미 시험: r34 "거울이 아직 뜨겁다" 27번)
  if (inv["청동 거울"] && !(S.me.mirrorHot > 0) && ((S.snaps[S.snaps.length - 1] || {}).dark || 0) < 0.3 && !(S.wx && ["rain", "storm", "snow"].includes(S.wx.w))) {
    const ppl = curPeople().filter((q) => q[0] !== S.me.id && dist(q[1], q[2], S.pos.x, S.pos.y) < ((S.balance || {})["mirror.range"] ?? 30)).length;
    A(ppl ? `청동 거울 비추기 · 이웃 ${ppl}명이 본다` : "청동 거울 비추기", () => send({ t: "mirror_flash" }), null, null, ppl ? "village" : "none");
  }
  // 앓으면 약탕부터
  if (me.ill && inv["약탕"]) A(`약탕 마시기 · ${me.ill}`, () => send({ t: "use", item: "약탕" }), null, null, "revive");
  // 먹기
  if (me.hunger < 60) for (const it of foods) if (inv[it] && it !== "생고기" && !riskyBite(it, me) && (me.hunger < 15 || !["조", "콩"].includes(it))) {
    const fv = (typeof foodVal !== "undefined" && foodVal[it]) || 0, fn = fv > 0 && fv < 30 ? Math.min(inv[it], Math.ceil((85 - me.hunger) / fv)) : 1;   // 재미 시험 66: r34 겨울 하루에 열매 하나씩 먹기를 열 번 넘게 눌렀다 → 작은 먹을거리는 한 번에 배불리
    if (fn >= 2) A(`${it} ${fn}개 배불리 먹기`, () => { for (let i = 0; i < fn; i++) send({ t: "use", item: it }); }, null, null, me.hunger < 30 ? "revive" : "eat");
    A(`${it} 먹기`, () => send({ t: "use", item: it }), null, null, me.hunger < 30 ? "revive" : "eat"); break; }
  if (me.hunger < 1 && me.hp < 70 && inv["생고기"] && !foods.some((it) => it !== "생고기" && inv[it]) && !nearFire(6, true)) A("생고기 그냥 먹기 (배탈이 날 수 있다)", () => send({ t: "use", item: "생고기" }), null, null, "revive");   // 굶어 죽게 됐는데 불이 없으면 날고기라도 (run34 171일째: 고기를 두고 밤에 덤불로 나섰다 호랑이)
  // 우선순위대로 (같으면 넣은 순서)
  const want = GUIDE.target && GUIDE.target.want;   // 안내가 바라는 일(예: 장작 패기)을 같은 대상의 다른 일보다 앞에
  // 풀·나무·덤불·돌 곁의 곁다리 일은 안내가 바라지 않으면 그냥 줍기 뒤로 (재미 시험: 마른풀을 뜯으려 E 를 누르면 도라지만 캐서 첫날 가방이 찼다)
  const pri = (a) => a[4] - (want && a[1] && a[0].includes(want) ? 0.5 : 0) + (!a.basic && a[3] && RES_ITEM[a[3].kind] && !(want && a[0].includes(want)) ? 0.25 : 0) + (a[3] && a[3].kind === "river" && !(GUIDE.target && GUIDE.target.kind === "river") ? 0.3 : 0);   // 재미 시험 46: 강가 진흙을 캐려고 E 를 눌렀는데 나무집에 쓸 토기에 강물을 길어 버려 토기를 또 구웠다
  return acts.map((a, i) => [a, i]).sort((x, y) => pri(x[0]) - pri(y[0]) || x[1] - y[1]).map((e) => e[0]);
}
let ctxActs = [];
let ctxVis = [];   // 단추로 보이는 일 (같은 머리말 "그림자: …" 여럿은 하나로 묶음) — 숫자 키는 이것을 따른다
let ctxKey = "";
// 같은 머리말 일이 여럿이면 단추 하나로 묶고, 누르면 고르는 작은 목록을 띄운다 (재미 시험: 불가에 그림자 단추 넷이 똑같은 깃발 그림으로 일곱 칸 중 넷을 차지)
function ctxGroupHead(label) { const m = /^([^:()]{1,10}): /.exec(label); return m ? m[1] : null; }
function ctxGroup(acts) {
  const out = [], seen = {};
  for (const a of acts) {
    const h = a[1] ? ctxGroupHead(a[0]) : null;
    if (h && seen[h]) { seen[h].more.push(a); continue; }
    const v = a.slice(); v.basic = a.basic; v.src = a;
    if (h) { v.more = [a]; seen[h] = v; }
    out.push(v);
  }
  for (const v of out) if (v.more && v.more.length < 2) v.more = null;
  return out;
}
document.addEventListener("pointerdown", (e) => { const m = document.getElementById("ctxMenu"); if (m && !m.contains(e.target) && !(e.target.closest && e.target.closest(".grp"))) ctxMenuClose(); });
function ctxMenuClose() { const m = $("ctxMenu"); if (m) m.remove(); }
function ctxMenuOpen(v, btn) {
  ctxMenuClose();
  const m = document.createElement("div"); m.id = "ctxMenu"; m.className = "ctxmenu";
  m.innerHTML = `<p>${esc(ctxGroupHead(v[0]))}</p>`;
  v.more.forEach((a, i) => {
    const b = document.createElement("button");
    b.innerHTML = `<span class="k">${i + 1}</span>${esc(a[0].slice(ctxGroupHead(a[0]).length + 2))}`;
    b.onclick = (e) => { e.stopPropagation(); ctxMenuClose(); a[1](); };
    m.appendChild(b);
  });
  document.body.appendChild(m);
  const r = btn.getBoundingClientRect();
  m.style.right = Math.max(8, innerWidth - r.left + 8) + "px";
  m.style.bottom = Math.max(8, innerHeight - r.bottom) + "px";
  m.ctxPick = (n) => { const a = v.more[n]; if (a) { ctxMenuClose(); a[1](); return true; } return false; };
}
// 깃발(마을·함께하기) 그림만 덩그러니 붙는 일은 말로 짐작해 그림을 고른다
const ACT_WORD_ICON = [[/노래|피리|장단|가락/, "__music"], [/이야기|속담|자랑|수수께끼|물어|묻기|말 걸|엿듣|흉내|고개/, "__chat"], [/사과|달래|위로|안아/, "__heart"], [/나눠|선물|건네|빌려|갚|대접/, "__give"], [/놀이|겨루|경주|내기|그림자|씨름|팔씨름|윷|술래/, "__joy"], [/주무르|긁|깎|쓰다듬|업어|손/, "__hand"], [/가르치|배우/, "__bulb"], [/찾아가|마실|따라가|데려/, "__walk"]];
function actIcon(label, kind) {
  if (kind === "join" || kind === "village" || !ACT_ICON[kind]) { for (const [re, ic] of ACT_WORD_ICON) if (re.test(label)) return ic; }
  return ACT_ICON[kind] || "__hand";
}
// 행동 그림: 무엇을 하는지(손·불·냄비…) + 무엇에 하는지(물건 그림)
const ACT_ICON = { revive: "__heart", light: "__fire", cook: "__pot", loot: "__bagopen", gather: "__hand", fuel: "__fire", store: "__box", shoot: "활", stab: "돌창", sneak: "가죽", join: "마을 깃발", eat: "__eat", greet: "__wave", teach: "__bulb", greetKnown: "__wave", story: "__chat", village: "마을 깃발", steal: "__grab", drink: "막걸리", none: "__hand" };
const RES_ITEM = { tree: "나뭇가지", bush: "열매", grass: "마른풀", stone: "돌", flint: "부싯돌", clay: "진흙", shell: "조가비" };
let itemNamesByLen = null;
function labelItem(label, tgt) {
  if (tgt && RES_ITEM[tgt.kind]) return RES_ITEM[tgt.kind];
  if (!itemNamesByLen || itemNamesByLen.n !== Object.keys(itemInfo).length) { itemNamesByLen = Object.keys(itemInfo).sort((a, b) => b.length - a.length); itemNamesByLen.n = itemNamesByLen.length; }
  return itemNamesByLen.find((n) => label.includes(n)) || null;
}
function renderContext() {
  const acts = contextActions();
  ctxActs = acts;
  const vis = ctxGroup(acts);
  ctxVis = vis;
  const key = acts.map((a) => a[0]).join("|") + (S.me && S.me.act ? "busy" : "");
  if (key === ctxKey) return;
  ctxKey = key;
  ctxMenuClose();
  const el = $("context"); el.innerHTML = "";
  // 휴대폰 큰 E 버튼에 할 일을 적는다
  const first = acts.find((a) => a[1]);
  const fi = first && labelItem(first[0], first[3]);
  $("mAct").innerHTML = first ? `${iconImg(actIcon(first[0], first[5]), "aic")}${fi ? iconImg(fi, "tic") : ""}` : iconImg("__hand", "aic");
  if (S.me && S.me.act && S.me.act[0] !== "swing" && S.me.act[0] !== "geune" && S.me.act[0] !== "sleep") {
    const b = document.createElement("button"); b.className = "ib"; b.title = "하던 일 멈추기"; b.innerHTML = `${iconImg("__stop", "aic")}<span class="k">X</span>`; b.onclick = () => send({ t: "cancel" }); el.appendChild(b);
  }
  vis.slice(0, isTouch ? (innerHeight < 700 ? 3 : 4) : 7).forEach((v, i) => {
    const [label, fn, hot, tgt, , pri] = v;
    if (!fn) return;   // 할 수 없는 일은 글씨로 알리지 않는다
    const b = document.createElement("button");
    b.className = "ib" + (i === 0 ? " primary" : "") + (v.more ? " grp" : "");
    b.title = v.more ? `${ctxGroupHead(label)} (${v.more.length}가지 — 눌러서 고르기)` : label;
    const item = labelItem(label, tgt);
    b.innerHTML = `${iconImg(actIcon(label, pri), "aic")}${item ? iconImg(item, "tic") : ""}<span class="k">${i === 0 ? "E" : hot || i + 1}</span>${v.more ? `<span class="more">${v.more.length}</span>` : ""}`;
    b.onclick = v.more ? (e) => { e.stopPropagation(); if ($("ctxMenu")) ctxMenuClose(); else ctxMenuOpen(v, b); } : () => fn();
    el.appendChild(b);
  });
}


function telLinesC(st) {   // 전화기 (363장): 구리 줄(tel.line m 안)이나 둘 다 전기 길 곁이면 이어진다
  const line = (S.balance || {})["tel.line"] ?? 300, g = gridNearC(st[2], st[3]);
  return (S.structs || []).filter((o) => o !== st && o[0] !== st[0] && o[1] === "전화기" && (dist(o[2], o[3], st[2], st[3]) <= line || (g && gridNearC(o[2], o[3]))));
}
