"use strict";
// ── 짐승 (옆에서 본 카툰, 발밑 기준) ─────────────────

function legsSide(g, u, xs, top, len, ph, col, lw, amp) {
  xs.forEach((lx, i) => {
    const sw = Math.sin(ph + (i % 2 ? Math.PI : 0) + (i > 1 ? 0.6 : 0)) * u * amp;
    inked(g, col, lw, (c) => rrect(c, lx - u * 0.09 + sw * 0.5, top, u * 0.18, len, u * 0.08));
  });
}

// 호랑이: t = [id, x, y, 각도, 상태]
function drawTiger(t, x, y, sc, now, moving) {
  const [id, , , face, state] = t;
  if (!onScreen(x, y, 120)) return;
  if (artHas("tiger:walk0")) { // 손그림 그림: 걸음 두 장을 번갈아, 웅크림·덮침은 따로 (js/art/atlas.js)
    const step = moving ? now / (state === "charge" ? 90 : 210) + id : 0;
    const key = state === "charge" ? "tiger:charge" : state === "stalk" ? "tiger:stalk" : moving && Math.sin(step * Math.PI) > 0 ? "tiger:walk0" : "tiger:walk1";
    const bob = moving ? Math.abs(Math.sin(step * Math.PI)) * sc * (state === "charge" ? 0.25 : 0.05) : 0;
    if (artDraw(key, x, y - bob, sc, 1, Math.cos(face) < 0)) return;
  }
  const T = THEME.tiger, u = sc, lw = lineW(sc), g = ctx;
  const charge = state === "charge";
  const ph = moving ? now / (charge ? 55 : 150) + id : 0;
  g.save(); g.translate(x, y);
  groundShadow(g, 0, 0, u * 1.25, u * 0.3);
  if (Math.cos(face) < 0) g.scale(-1, 1);
  const crouch = state === "stalk" ? 0.18 : 0;
  g.translate(0, crouch * u);
  const bob = moving ? Math.sin(ph * 2) * u * 0.04 : 0;
  // 꼬리
  const tw = Math.sin(now / 260 + id) * 0.3;
  g.strokeStyle = THEME.ink; g.lineCap = "round";
  g.lineWidth = u * 0.2 + lw * 2; g.beginPath(); g.moveTo(-u * 0.95, -u * 0.85); g.quadraticCurveTo(-u * 1.5, -u * (1.0 + tw), -u * 1.55, -u * (1.45 + tw)); g.stroke();
  g.strokeStyle = T.fur; g.lineWidth = u * 0.2; g.stroke();
  g.fillStyle = T.stripe; g.beginPath(); g.arc(-u * 1.55, -u * (1.45 + tw), u * 0.1, 0, TAU); g.fill();
  // 다리 (뒤)
  legsSide(g, u, [-u * 0.7, u * 0.55], -u * 0.62 + bob, u * 0.62, ph, T.dark, lw, 0.35);
  // 몸통
  blob(g, 0, -u * 0.85 + bob, u * 1.05, u * 0.42, T.fur, lw);
  g.fillStyle = T.belly; g.beginPath(); g.ellipse(u * 0.1, -u * 0.6 + bob, u * 0.75, u * 0.17, 0, 0, Math.PI); g.fill();
  // 줄무늬
  g.fillStyle = T.stripe;
  for (let i = -3; i <= 3; i++) {
    const sx = i * u * 0.26;
    g.beginPath(); g.moveTo(sx - u * 0.08, -u * 1.25 + bob); g.quadraticCurveTo(sx + u * 0.08, -u * 1.0 + bob, sx - u * 0.02, -u * 0.78 + bob); g.lineTo(sx + u * 0.05, -u * 1.0 + bob); g.quadraticCurveTo(sx, -u * 1.15 + bob, sx + u * 0.04, -u * 1.25 + bob); g.fill();
  }
  // 다리 (앞)
  legsSide(g, u, [-u * 0.55, u * 0.72], -u * 0.62 + bob, u * 0.62, ph + Math.PI / 2, T.fur, lw, 0.35);
  // 머리
  const hx = u * 1.05, hy = -u * 1.15 + bob + (state === "stalk" ? u * 0.15 : 0);
  blob(g, hx - u * 0.18, hy - u * 0.38, u * 0.14, u * 0.14, T.fur, lw); // 귀
  blob(g, hx + u * 0.18, hy - u * 0.4, u * 0.14, u * 0.14, T.fur, lw);
  blob(g, hx, hy, u * 0.46, u * 0.4, T.fur, lw);
  blob(g, hx + u * 0.3, hy + u * 0.14, u * 0.26, u * 0.19, T.belly, lw * 0.8);
  g.fillStyle = T.stripe;
  g.beginPath(); g.ellipse(hx + u * 0.46, hy + u * 0.05, u * 0.08, u * 0.06, 0, 0, TAU); g.fill(); // 코
  for (const k of [-1, 0, 1]) { g.beginPath(); g.ellipse(hx - u * 0.05 + k * u * 0.13, hy - u * 0.3, u * 0.035, u * 0.1, k * 0.3, 0, TAU); g.fill(); }
  // 눈
  const angry = charge || state === "stalk" || state === "approach";
  g.fillStyle = T.eye; g.beginPath(); g.ellipse(hx + u * 0.18, hy - u * 0.08, u * 0.09, u * 0.07, 0, 0, TAU); g.fill();
  g.fillStyle = THEME.ink; g.beginPath(); g.ellipse(hx + u * 0.2, hy - u * 0.08, u * 0.03, u * 0.06, 0, 0, TAU); g.fill();
  if (angry) { g.strokeStyle = THEME.ink; g.lineWidth = lw; g.beginPath(); g.moveTo(hx + u * 0.04, hy - u * 0.22); g.lineTo(hx + u * 0.3, hy - u * 0.15); g.stroke(); }
  if (charge) { // 이빨
    g.fillStyle = "#fff"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.6;
    g.beginPath(); g.moveTo(hx + u * 0.3, hy + u * 0.26); g.lineTo(hx + u * 0.36, hy + u * 0.42); g.lineTo(hx + u * 0.42, hy + u * 0.26); g.fill(); g.stroke();
  }
  g.restore();
}

// 사슴·토끼: a = [id, 종류, x, y, 각도]
function drawAnimal(a, x, y, sc, now, moving) {
  const [id, kind, , , face] = a;
  if (!onScreen(x, y)) return;
  if (artHas(kind === "rabbit" ? "rabbit:sit" : "deer:walk0")) { // 손그림 그림 두 장을 번갈아
    const ph2 = now / (kind === "rabbit" ? 160 : 200) + id, on = moving && Math.sin(ph2 * Math.PI) > 0;
    const key = kind === "rabbit" ? (on ? "rabbit:hop" : "rabbit:sit") : (on ? "deer:walk0" : "deer:walk1");
    const bob = moving ? Math.abs(Math.sin(ph2 * Math.PI)) * sc * (kind === "rabbit" ? 0.12 : 0.03) : 0;
    if (artDraw(key, x, y - bob, sc, 1, Math.cos(face) < 0)) return;
  }
  const u = sc, lw = lineW(sc), g = ctx;
  const ph = moving ? now / 90 + id : 0;
  g.save(); g.translate(x, y);
  if (Math.cos(face) < 0) g.scale(-1, 1);
  if (kind === "rabbit") {
    const R = THEME.rabbit, hop = moving ? -Math.abs(Math.sin(ph)) * u * 0.25 : 0;
    groundShadow(g, 0, 0, u * 0.32, u * 0.1);
    g.translate(0, hop);
    blob(g, -u * 0.28, -u * 0.3, u * 0.1, u * 0.1, R.tail, lw * 0.7);
    blob(g, 0, -u * 0.28, u * 0.3, u * 0.22, R.fur, lw);
    blob(g, u * 0.06, -u * 0.86, u * 0.07, u * 0.22, R.fur, lw, -0.25);
    blob(g, u * 0.2, -u * 0.84, u * 0.07, u * 0.22, R.fur, lw, 0.2);
    g.fillStyle = R.ear; g.beginPath(); g.ellipse(u * 0.2, -u * 0.84, u * 0.03, u * 0.14, 0.2, 0, TAU); g.fill();
    blob(g, u * 0.24, -u * 0.5, u * 0.18, u * 0.16, R.fur, lw);
    g.fillStyle = THEME.ink; g.beginPath(); g.arc(u * 0.3, -u * 0.54, u * 0.035, 0, TAU); g.fill();
    g.fillStyle = "#e88a8a"; g.beginPath(); g.arc(u * 0.41, -u * 0.47, u * 0.03, 0, TAU); g.fill();
  } else {
    const D = THEME.deer, bob = moving ? Math.sin(ph * 2) * u * 0.04 : 0;
    groundShadow(g, 0, 0, u * 0.8, u * 0.22);
    legsSide(g, u, [-u * 0.5, u * 0.42], -u * 0.85 + bob, u * 0.85, ph, D.dark, lw, 0.3);
    blob(g, -u * 0.62, -u * 1.15 + bob, u * 0.1, u * 0.08, D.spot, lw * 0.7);
    blob(g, 0, -u * 1.05 + bob, u * 0.7, u * 0.33, D.fur, lw);
    g.fillStyle = D.spot; for (let i = 0; i < 5; i++) { g.beginPath(); g.arc(-u * 0.35 + i * u * 0.16, -u * 1.18 + bob + (i % 2) * u * 0.08, u * 0.045, 0, TAU); g.fill(); }
    legsSide(g, u, [-u * 0.38, u * 0.55], -u * 0.85 + bob, u * 0.85, ph + 1.6, D.fur, lw, 0.3);
    // 목·머리
    inked(g, D.fur, lw, (c) => { c.moveTo(u * 0.45, -u * 1.25 + bob); c.lineTo(u * 0.62, -u * 1.75 + bob); c.lineTo(u * 0.85, -u * 1.7 + bob); c.lineTo(u * 0.7, -u * 1.05 + bob); c.closePath(); });
    // 뿔
    g.strokeStyle = THEME.ink; g.lineWidth = u * 0.07 + lw * 2; g.lineCap = "round";
    const antler = () => { g.beginPath(); g.moveTo(u * 0.7, -u * 1.95 + bob); g.lineTo(u * 0.55, -u * 2.4 + bob); g.moveTo(u * 0.6, -u * 2.2 + bob); g.lineTo(u * 0.4, -u * 2.3 + bob); g.moveTo(u * 0.8, -u * 1.95 + bob); g.lineTo(u * 0.95, -u * 2.35 + bob); g.stroke(); };
    antler(); g.strokeStyle = D.antler; g.lineWidth = u * 0.07; antler();
    blob(g, u * 0.82, -u * 1.85 + bob, u * 0.24, u * 0.17, D.fur, lw, 0.3);
    blob(g, u * 0.58, -u * 2.0 + bob, u * 0.1, u * 0.06, D.dark, lw * 0.7, -0.6);
    g.fillStyle = THEME.ink; g.beginPath(); g.arc(u * 0.86, -u * 1.9 + bob, u * 0.04, 0, TAU); g.arc(u * 1.04, -u * 1.8 + bob, u * 0.035, 0, TAU); g.fill();
  }
  g.restore();
}
