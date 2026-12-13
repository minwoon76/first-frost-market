"use strict";
// ── 입력 ───────────────────────────────────────
const keys = new Set();
function chatOpen() { return !$("chatForm").classList.contains("hidden"); }
function openChat() { setPanel("chat"); }
$("chatForm").onsubmit = (e) => {
  e.preventDefault(); const v = $("chatInput").value.trim();
  const lt = v.match(/^편지\s+(\S+)\s+(.+)$/);   // "편지 이름 할 말": 한지 한 장에 써서 멀리 있는 아는 사람에게 (백스물넷째 장)
  if (lt) send({ t: "letter", name: lt[1], m: lt[2] });
  else if (v) send({ t: "chat", m: v });
  $("chatInput").value = ""; setPanel(null);
};
$("chatInput").addEventListener("keydown", (e) => { if (e.key === "Escape") setPanel(null); e.stopPropagation(); });
window.addEventListener("keydown", (e) => {
  if (e.target.tagName === "INPUT") return;
  if (!S.playing) return;
  const k = e.key.toLowerCase();
  if (k === "enter") { openChat(); e.preventDefault(); return; }
  keys.add(e.code);
  if (e.repeat) return;
  const menu = $("ctxMenu");
  if (menu && /^[1-9]$/.test(k)) { if (menu.ctxPick(+k - 1)) return; }
  if (menu && k === "escape") { ctxMenuClose(); return; }
  if (k === "e") { const a = ctxActs[0]; if (a && a[1]) a[1](); }
  else if (/^[1-9]$/.test(k)) { const v = ctxVis[+k - 1]; if (v && v[1]) { if (v.more) { const b = $("context").children[[...$("context").children].findIndex((c) => c.querySelector(".k") && c.querySelector(".k").textContent === k)] || $("context"); ctxMenuOpen(v, b); } else v[1](); } }
  else if (k === "c") toggleDrawer("craft");
  else if (k === "b" || k === "tab") { toggleBag(); e.preventDefault(); }
  else if (k === "m") toggleDrawer("memory");
  else if (k === "h" || k === "?") toggleDrawer("help");
  else if (k === "f") send({ t: "attack" });
  else if (k === "r") send({ t: "shoot" });
  else if (k === "k") toggleDrawer("records");
  else if (k === "n") toggleDrawer("map");
  else if (k === "l") { if (S.me && S.me.inv["휴대폰"]) send({ t: "use", item: "휴대폰" }); }
  else if (k === "escape") { if (openPanel) setPanel(null); else toggleDrawer("menu"); }
  else if (k === "x") { cancelAuto(); send({ t: "cancel" }); setPanel(null); }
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
  if (x || y) cancelAuto();               // 직접 움직이면 눌렀던 곳 가기는 그만
  else if (S.auto) { const st = autoSteer(); if (st) { x = st.x; y = st.y; } }
  const l = Math.hypot(x, y); if (l > 1) { x /= l; y /= l; }
  if (keys.has("ControlLeft") || keys.has("ControlRight") || (S.auto && S.auto.sneak)) { x *= 0.52; y *= 0.52; }   // 살금살금
  const run = (keys.has("ShiftLeft") || keys.has("ShiftRight") || touchRun || !!(S.auto && S.auto.run && S.me && S.me.stamina > 5)) && !(S.auto && S.auto.sneak);   // 안내가 뛰라고 한 걸음 (439장 산적, 434장 운동회)
  return { x, y, run };
}
function sendInput(now) {
  const inp = readInput();
  if (!S.me || !S.me.alive || S.me.downed) { inp.x = inp.y = 0; }
  S.input = inp;
  const stop = (inp.x || inp.y) && S.auto && S.auto.stopAt ? [+S.auto.stopAt.x.toFixed(2), +S.auto.stopAt.y.toFixed(2)] : null;   // 서버가 그 점에서 멈춘다
  const key = inp.x.toFixed(2) + "," + inp.y.toFixed(2) + "," + inp.run + "," + stop;
  if (key !== S.sentInput || (now - S.lastInputSent > 500 && (inp.x || inp.y))) {
    send(stop ? { t: "input", x: inp.x, y: inp.y, run: inp.run, stop } : { t: "input", x: inp.x, y: inp.y, run: inp.run });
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
    for (const f of S.fires) { const d = dist(S.pos.x, S.pos.y, f[1], f[2]); if (d < 0.85) { const k = 0.85 / Math.max(d, 0.01); S.pos.x = f[1] + (S.pos.x - f[1]) * k; S.pos.y = f[2] + (S.pos.y - f[2]) * k; } }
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
