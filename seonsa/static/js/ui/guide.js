"use strict";
// ── 첫날 할 일 ───────────────────────────────────
// 처음 온 사람이 무엇을 할지 헤매지 않도록, 위쪽 안내판에 할 일 한 줄과 진행을 보여 주고
// 땅 위에서 다음에 갈 곳(풀, 나무, 돌, 불)을 화살표로 가리킨다.
// 단계는 아래 표만 고치면 된다. 한 번 끝낸 단계는 다시 돌아가지 않는다.
//   item/n: 가방에 이만큼 있으면 끝 · res: 가리킬 자원 종류 · craft: 만들기 창에서 만들 것
//   done(me): 따로 끝을 판정하는 식 · fire: "pit"(불 자리) "unlit"(꺼진 불) "lit"(타는 불)을 가리킨다
const GUIDE_STEPS = [
  { id: "grass", text: "마른풀 뜯기", item: "마른풀", n: 2, res: "grass", how: "노란 풀 다발을 누르거나 옆에서 E" },
  { id: "stick", text: "나뭇가지 꺾기", item: "나뭇가지", n: 4, res: "tree", how: "나무를 누르거나 옆에서 E" },
  { id: "stone", text: "돌 줍기", item: "돌", n: 3, res: "stone", how: "회색 돌을 누르거나 옆에서 E" },
  { id: "pit", text: "모닥불 자리 만들기", craft: "모닥불 자리", how: "만들기(C)에서 모닥불 자리", done: () => !!nearFire(40) },
  { id: "light", text: "불 붙이기", fire: "unlit", how: "불 자리 옆에서 E", done: () => !!nearFire(40, true) },
  { id: "wood", text: "장작더미에 나뭇가지 쌓기", res: "tree", fire: "lit", how: "가지를 모아 불 옆에서 E", done: () => { const f = nearFire(40, true); return f && pileCount(f) >= 4; } },
  { id: "torch", text: "횃불 만들기", item: "횃불", n: 1, craft: "횃불", how: "만들기(C)에서 횃불 (가지 1 + 풀 1)", done: (me) => me.torch > 0 },
  // 둘째 장: 사람과 도구와 발명
  { ch: 2, id: "greet", icon: "__wave", text: "누군가와 인사해 이름 알기", how: "사람 옆에서 G 또는 사람을 누르기", done: () => curPeople().some((p) => S.me && p[0] !== S.me.id && !/^낯선 /.test(p[5])) },
  { ch: 2, id: "rope", text: "끈 꼬기", item: "끈", n: 1, craft: "끈", how: "마른풀 3개로 끈 (넥타이도 끈 대신 된다)", done: (me) => (me.inv["넥타이"] || 0) > 0 && (me.inv["끈"] || 0) > 0 },
  { ch: 2, id: "blade", text: "돌날 깨기", item: "돌날", n: 1, craft: "돌날", how: "돌 2개를 부딪쳐 돌날" },
  { ch: 2, id: "spear", text: "돌창 만들기", item: "돌창", n: 1, craft: "돌창", how: "호랑이와 맞설 수 있는 첫 무기" },
  { ch: 2, id: "invent", icon: "__bulb", text: "기억 조각으로 발명하기", how: "만들기 창 위 초록 칸의 발명. 처음엔 실패해도 계속 해 본다", done: (me) => (me.mastered || []).length > 0 },
  { ch: 2, id: "dream", icon: "__moon", text: "밤에 불 곁에서 잠들어 꿈꾸기", how: "밤에 불 곁에서 E (눈 붙이기). 꿈에서 새 발명이 떠오른다", done: () => GUIDE.dreamt, night: true },
];
const GUIDE_TITLES = { 1: "첫날 할 일", 2: "둘째 날 할 일" };
// 재료 → 그 재료가 나는 자원
const ITEM_RES = { "마른풀": "grass", "나뭇가지": "tree", "돌": "stone", "부싯돌": "flint", "열매": "bush", "진흙": "clay", "조가비": "shell" };
function missingFor(name) {
  const r = recipes[name]; if (!r || !S.me) return [];
  return Object.entries(r.need).map(([it, n]) => [it, n, (S.me.inv[it] || 0) + (it === "끈" ? S.me.inv["넥타이"] || 0 : 0)]).filter(([, n, h]) => h < n);
}
// 불 붙이기에 모자란 것: 라이터·횃불이 없으면 부싯돌+돌(또는 활비비)과 불쏘시개(마른풀)가 있어야 한다
function lightMissing(me) {
  if (!me || me.torch > 0 || me.lighter > 0) return [];
  const inv = me.inv, out = [];
  if (!inv["마른풀"]) out.push(["마른풀", 1, 0]);
  if (inv["활비비"]) return out;
  if (me.job === "공대생" || (S.me && (me.knows || []).includes && (me.knows || []).includes("활비비"))) {
    if (missingFor("활비비").length === 0) return out.concat([["활비비", 1, 0]]);
  }
  if (!inv["부싯돌"]) out.push(["부싯돌", 1, 0]);
  if (!inv["돌"] && !inv["돌날"]) out.push(["돌", 1, 0]);
  return out;
}
// 발명 단계: 기억 조각 중 지금 가장 손쉬운 것을 고른다 (모자란 재료를 날것으로 따져 가장 적은 것)
const RAW_COST = { "끈": 3, "돌날": 2, "장작": 2, "가죽": 5, "생고기": 4, "토기": 6 };
function inventPick(me) {
  const cands = (S.memories || []).filter((n) => recipes[n] && !(me.mastered || []).includes(n) && (!recipes[n].job || recipes[n].job === me.job));
  let best = null, bc = 1e9;
  for (const n of cands) {
    let c = 0;
    for (const [it, k, h] of missingFor(n)) c += (k - h) * (RAW_COST[it] || 1) + (it === "장작" && !me.inv["돌도끼"] ? 8 : 0);
    for (const t of recipes[n].tools || []) if (!me.inv[t]) c += 6;
    if (c < bc) { bc = c; best = n; }
  }
  return best;
}
// 모자란 재료 하나를 얻는 다음 걸음: 자원으로 가거나(target) 먼저 만들 것(craft)
function nextStepFor(item, depth = 0) {
  const me = S.me; if (!me || depth > 3) return {};
  if (ITEM_RES[item]) return { target: nearestRes(ITEM_RES[item]) };
  if (item === "장작") return me.inv["돌도끼"] ? { target: nearestRes("tree") } : canCraft("돌도끼") ? { craft: "돌도끼" } : nextStepFor(missingFor("돌도끼")[0][0], depth + 1);
  if (recipes[item] && !recipes[item].place && !recipes[item].invent) {
    if (canCraft(item)) return { craft: item };
    const m = missingFor(item)[0]; if (m) return nextStepFor(m[0], depth + 1);
  }
  return {};
}
function nearFire(r, lit) {
  if (!S.pos) return null; let best = null, bd = r;
  for (const f of S.fires) { if (lit !== undefined && !!f[4] !== lit) continue; const d = dist(f[1], f[2], S.pos.x, S.pos.y); if (d < bd) { bd = d; best = f; } }
  return best;
}
function pileCount(f) { return Object.values(f[5] || {}).reduce((a, b) => a + b, 0); }

const GUIDE = { done: new Set(), cur: null, key: "", target: null, dreamt: false };
function guideLoad() {
  if (!S.me) return;
  const k = "seonsa.guide." + S.me.id;
  if (GUIDE.key === k) return;
  GUIDE.key = k; GUIDE.done = new Set();
  try { (JSON.parse(localStorage.getItem(k) || "[]")).forEach((id) => GUIDE.done.add(id)); } catch (e) { /* 저장소를 못 쓰면 처음부터 */ }
}
function guideSave() { try { localStorage.setItem(GUIDE.key, JSON.stringify([...GUIDE.done])); } catch (e) { /* 무시 */ } }

// 매번 HUD 갱신 때 부른다. 진행 중이면 안내판 HTML 을, 끝났으면 null 을 돌려준다.
function guideUpdate(m) {
  const me = m.me; guideLoad();
  let changed = false;
  for (let i = 0; i < GUIDE_STEPS.length; i++) {
    const st = GUIDE_STEPS[i]; if (GUIDE.done.has(st.id)) continue;
    let ok = st.done ? st.done(me) : false;
    if (!ok && st.item) ok = (me.inv[st.item] || 0) >= st.n;
    // 뒤 단계가 이미 이뤄졌으면 앞 재료 모으기도 끝난 셈 (예: 누가 불을 피워 뒀다)
    if (!ok && st.item && !st.done && GUIDE_STEPS.slice(i + 1).some((s2) => s2.done && !s2.item && s2.done(me))) ok = true;
    if (ok) { GUIDE.done.add(st.id); changed = true; if (S.playing && GUIDE.cur === st.id) guideCheer(st); }
  }
  if (changed) guideSave();
  const cur = GUIDE_STEPS.find((s) => !GUIDE.done.has(s.id));
  GUIDE.cur = cur ? cur.id : null;
  GUIDE.target = null; GUIDE.craft = null;
  if (me.act && me.act[0] === "sleep") { setCraftHint(null); return null; }
  const nightish = m.night || (m.dark || 0) > 0.6;   // 해질녘 어스름부터는 불이 먼저
  const litFire = nightish && nearFire(200, true);
  // 밤: 할 일보다 살아남기가 먼저. 타는 불이 있으면 그리로 (없으면 불 피우기 단계를 그대로 안내)
  if (litFire && (!cur || !cur.night)) {
    setCraftHint(null);
    if (["fire", "shelter", "wreck", "fence"].includes(me.safe)) return null;
    GUIDE.target = { x: litFire[1], y: litFire[2], kind: "fire" };
    return `<div class="gt" title="밤이다. 불빛 안으로 가자">${iconImg("__moon", "gic")}${iconImg("__fire", "gic")}</div>`;
  }
  if (!cur) { setCraftHint(null); return null; }
  // 가리킬 곳
  if (cur.fire === "unlit") { const f = nearFire(60, false); if (f) GUIDE.target = { x: f[1], y: f[2], kind: "fire" }; }
  else if (cur.res && !(cur.fire === "lit" && (me.inv["나뭇가지"] || 0) >= 4)) GUIDE.target = nearestRes(cur.res);
  else if (cur.fire === "lit") { const f = nearFire(60, true); if (f) GUIDE.target = { x: f[1], y: f[2], kind: "fire" }; }
  if (cur.id === "dream" && nightish && !["fire", "shelter", "wreck", "fence"].includes(me.safe)) { const f = nearFire(120, true); if (f) GUIDE.target = { x: f[1], y: f[2], kind: "fire" }; }
  if (cur.id === "greet" && S.pos) { // 가장 가까운 낯선 사람을 가리킨다
    let bd = 120; for (const q of curPeople()) { if (q[0] === me.id || !/^낯선 /.test(q[5]) || (q[4] & 2)) continue; const d = dist(q[1], q[2], S.pos.x, S.pos.y); if (d < bd) { bd = d; GUIDE.target = { x: q[1], y: q[2], kind: "person", pid: q[0] }; } }
  }
  const craftName = cur.id === "invent" ? inventPick(me) : cur.craft;
  const miss = craftName ? missingFor(craftName) : cur.id === "light" ? lightMissing(me) : [];
  let sub = null; // 재료를 먼저 만들어야 하면 그것 (예: 끈)
  if (craftName && miss.length) { const ns = nextStepFor(miss[0][0]); if (ns.target) GUIDE.target = ns.target; sub = ns.craft || null; }
  if (cur.id === "light" && miss.length) { const k = ITEM_RES[miss[0][0]]; GUIDE.target = k ? nearestRes(k) : null; }
  if (miss.length && !GUIDE.target) { const k = ITEM_RES[miss[0][0]]; if (k) GUIDE.target = nearestRes(k); }
  // 만들 수 있으면 만들기 버튼을 반짝인다
  setCraftHint(sub || (craftName && canCraft(craftName) ? craftName : null));
  GUIDE.craft = sub || (craftName && canCraft(craftName) ? craftName : null);
  const ch = cur.ch || 1, chSteps = GUIDE_STEPS.filter((s) => (s.ch || 1) === ch);
  const idx = chSteps.indexOf(cur);
  let prog = "";
  if (cur.item && cur.n > 1) prog = ` <span class="gp">${Math.min(me.inv[cur.item] || 0, cur.n)}/${cur.n}</span>`;
  if (cur.id === "wood") { const f = nearFire(40, true); prog = ` <span class="gp">${Math.min(f ? pileCount(f) : 0, 4)}/4</span>`; }
  let how = cur.how;
  if (craftName && canCraft(craftName)) how = `재료가 모였다! 만들기(${isTouch ? "위 버튼" : "C"})에서 ${craftName}`;
  else if (sub) how = `먼저 ${sub}부터 만들자 (만들기${isTouch ? "" : " C"})`;
  else if (cur.id === "light" && miss.length) how = (miss.some(([it]) => it === "활비비") ? "만들기에서 활비비를 만들자" : "불 붙일 도구가 없다. 부싯돌을 돌에 부딪쳐 불똥을 튀기자") + " · " + miss.map(([it]) => it).join(" · ");
  else if (miss.length) how = "재료 모으기: " + miss.map(([it, n, h]) => `${it} ${h}/${n}`).join(" · ");
  const dots = chSteps.map((s, i) => `<i class="${GUIDE.done.has(s.id) ? "on" : i === idx ? "now" : ""}"></i>`).join("");
  const gic = (cur.id === "invent" && craftName) || cur.icon || cur.item || cur.craft || (cur.fire ? "__fire" : RES_ITEM[cur.res]) || "__hand";
  const missI = miss.map(([it]) => iconImg(it, "gmi")).join("");
  return `<div class="gt" title="${esc(cur.text)} · ${esc(how)}">${iconImg(gic, "gic")}${prog}${missI ? `<span class="gmiss">${missI}</span>` : ""}</div><div class="gd">${dots}</div>`;
}
function nearestRes(kind) {
  if (!S.pos) return null; let best = null, bd = 80;
  const bx = S.pos.x / 20 | 0, by = S.pos.y / 20 | 0;
  for (let i = bx - 4; i <= bx + 4; i++) for (let j = by - 4; j <= by + 4; j++) for (const r of S.buckets.get(i + "," + j) || []) {
    if (r.kind !== kind || r.amt <= 0) continue; const d = dist(r.x, r.y, S.pos.x, S.pos.y); if (d < bd) { bd = d; best = r; }
  }
  return best ? { x: best.x, y: best.y, kind, id: best.id } : null;
}
// 처음 온 사람에게 조작법 한 줄 (한 번 움직이고 한 번 행동하면 사라진다)
const HOWTO = { moved: false, acted: false, shown: false };
function howtoUpdate() {
  const el = $("howto"); if (!el || !S.playing) return;
  let seen = false; try { seen = localStorage.getItem("seonsa.howto") === "1"; } catch (e) { /* 무시 */ }
  if (seen || (HOWTO.moved && HOWTO.acted)) { if (!el.classList.contains("hidden")) { el.classList.add("hidden"); try { localStorage.setItem("seonsa.howto", "1"); } catch (e) { /* 무시 */ } } return; }
  if (S.input.x || S.input.y || S.auto) HOWTO.moved = true;
  if (S.me && S.me.act) HOWTO.acted = true;
  const html = isTouch
    ? `<span class="${HOWTO.moved ? "ok" : ""}">${iconImg("__joy", "hic")}${iconImg("__walk", "hic")}</span><span class="${HOWTO.acted ? "ok" : ""}"><kbd>E</kbd>${iconImg("__hand", "hic")}</span>`
    : `<span class="${HOWTO.moved ? "ok" : ""}"><kbd>W</kbd><kbd>A</kbd><kbd>S</kbd><kbd>D</kbd>${iconImg("__walk", "hic")}</span><span class="${HOWTO.acted ? "ok" : ""}"><kbd>E</kbd>${iconImg("__hand", "hic")}</span>`;
  if (el.dataset.h !== html) { el.dataset.h = html; el.innerHTML = html; }
  el.classList.remove("hidden");
}
function guideCheer(st) { Snd.play && Snd.play("pick", 1); }
function setCraftHint(name) {
  const b = $("btnCraft"); if (!b) return;
  b.classList.toggle("nudge", !!name);
  if (name && !$("craft").classList.contains("hidden")) {
    const btn = $("craft").querySelector(`button[data-r="${name}"]`); if (btn) btn.classList.add("nudge");
  }
}

// 땅 위: 다음에 갈 곳에 작은 깃발 (대상 표시와 겹치면 안 그린다)
function drawGuideGround(toX, toY, sc, now) {
  const t = GUIDE.target; if (!t || !S.playing) return;
  const f = ctxActs[0] && ctxActs[0][3];
  if (f && dist(f.x, f.y, t.x, t.y) < 0.5) return;
  if (dist(t.x, t.y, S.pos.x, S.pos.y) < 2.2) return;
  const lift = t.kind === "tree" ? sc * 3.6 : t.kind === "fire" ? sc * 1.8 : t.kind === "person" ? sc * 2.8 : sc * 1.4;
  const x = toX(t.x), y = toY(t.y) - lift - Math.abs(Math.sin(now / 260)) * sc * 0.35;
  ctx.save();
  ctx.fillStyle = "#ffd36a"; ctx.strokeStyle = THEME.ink; ctx.lineWidth = 3; ctx.lineJoin = "round";
  ctx.beginPath(); ctx.moveTo(x, y + 12); ctx.lineTo(x - 11, y - 4); ctx.lineTo(x - 4, y - 4); ctx.lineTo(x - 4, y - 16); ctx.lineTo(x + 4, y - 16); ctx.lineTo(x + 4, y - 4); ctx.lineTo(x + 11, y - 4); ctx.closePath();
  ctx.fill(); ctx.stroke();
  ctx.restore();
}
// 화면 밖이면 가장자리에 방향 화살표
function drawGuideArrow(toX, toY, sc, now) {
  const t = GUIDE.target; if (!t || !S.playing) return;
  const sx = toX(t.x), sy = toY(t.y);
  if (sx > 40 && sx < W - 40 && sy > 60 && sy < H - 40) return;
  const a = Math.atan2(sy - H / 2, sx - W / 2), r = Math.min(W, H) / 2 - 46;
  const ax = W / 2 + Math.cos(a) * r, ay = H / 2 + Math.sin(a) * r;
  ctx.save(); ctx.translate(ax, ay); ctx.rotate(a);
  const bob = Math.sin(now / 200) * 3;
  ctx.fillStyle = "#ffd36a"; ctx.strokeStyle = THEME.ink; ctx.lineWidth = 3; ctx.lineJoin = "round";
  ctx.beginPath(); ctx.moveTo(16 + bob, 0); ctx.lineTo(-8 + bob, -12); ctx.lineTo(-3 + bob, 0); ctx.lineTo(-8 + bob, 12); ctx.closePath(); ctx.fill(); ctx.stroke();
  ctx.restore();
  const ic = iconCanvas(t.kind === "fire" ? "__fire" : t.kind === "person" ? "__wave" : RES_ITEM[t.kind] || "__hand", 64);
  if (ic) ctx.drawImage(ic, ax - Math.cos(a) * 36 - 15, ay - Math.sin(a) * 32 - 15, 30, 30);
}
