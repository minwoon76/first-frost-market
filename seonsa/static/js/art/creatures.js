"use strict";
// ── 짐승 (옆에서 본 카툰, 발밑 기준) ─────────────────

function legsSide(g, u, xs, top, len, ph, col, lw, amp) {
  xs.forEach((lx, i) => {
    const sw = Math.sin(ph + (i % 2 ? Math.PI : 0) + (i > 1 ? 0.6 : 0)) * u * amp;
    inked(g, col, lw, (c) => rrect(c, lx - u * 0.09 + sw * 0.5, top, u * 0.18, len, u * 0.08));
  });
}

// 말: 밤색 몸, 검은 갈기·꼬리, 긴 다리. 오른쪽을 본다 (부르는 쪽에서 뒤집는다). saddle 이면 등에 담요
function drawHorseShape(g, u, lw, ph, moving, saddle) {
  const run = moving ? 1 : 0, bob = run ? Math.abs(Math.sin(ph * 1.4)) * u * 0.08 : 0, C = "#8a5a32", D = "#2a1d14";
  groundShadow(g, 0, 0, u * 1.0, u * 0.22);
  legsSide(g, u, [-u * 0.6, u * 0.5], -u * 0.95 + bob, u * 0.95, ph * 1.4, "#6e4626", lw, run ? 0.5 : 0.05);
  inked(g, D, lw * 0.8, (c) => { c.moveTo(-u * 0.85, -u * 1.35 + bob); c.quadraticCurveTo(-u * 1.3, -u * 1.0 + bob + Math.sin(ph) * u * 0.08, -u * 1.15, -u * 0.55 + bob); c.quadraticCurveTo(-u * 1.05, -u * 1.0 + bob, -u * 0.8, -u * 1.2 + bob); c.closePath(); });   // 꼬리
  blob(g, -u * 0.05, -u * 1.25 + bob, u * 0.9, u * 0.38, C, lw);
  if (saddle) { inked(g, "#c2566b", lw * 0.6, (c) => rrect(c, -u * 0.45, -u * 1.62 + bob, u * 0.7, u * 0.3, u * 0.08)); g.strokeStyle = "#f3ead8"; g.lineWidth = u * 0.03; g.beginPath(); g.moveTo(-u * 0.4, -u * 1.38 + bob); g.lineTo(u * 0.2, -u * 1.38 + bob); g.stroke(); }
  legsSide(g, u, [-u * 0.4, u * 0.7], -u * 0.95 + bob, u * 0.95, ph * 1.4 + 1.6, C, lw, run ? 0.5 : 0.05);
  inked(g, C, lw, (c) => { c.moveTo(u * 0.55, -u * 1.45 + bob); c.lineTo(u * 0.95, -u * 2.1 + bob); c.quadraticCurveTo(u * 1.15, -u * 2.25 + bob, u * 1.45, -u * 1.85 + bob); c.quadraticCurveTo(u * 1.5, -u * 1.7 + bob, u * 1.35, -u * 1.65 + bob); c.lineTo(u * 1.0, -u * 1.75 + bob); c.lineTo(u * 0.8, -u * 1.15 + bob); c.closePath(); });   // 목과 머리
  inked(g, D, lw * 0.7, (c) => { c.moveTo(u * 0.55, -u * 1.5 + bob); c.quadraticCurveTo(u * 0.65, -u * 2.0 + bob, u * 0.95, -u * 2.2 + bob); c.lineTo(u * 0.9, -u * 1.95 + bob); c.quadraticCurveTo(u * 0.75, -u * 1.75 + bob, u * 0.7, -u * 1.45 + bob); c.closePath(); });   // 갈기
  g.fillStyle = THEME.ink; g.beginPath(); g.arc(u * 1.12, -u * 2.0 + bob, u * 0.04, 0, TAU); g.fill();
  inked(g, C, lw * 0.6, (c) => { c.moveTo(u * 0.98, -u * 2.18 + bob); c.lineTo(u * 1.02, -u * 2.38 + bob); c.lineTo(u * 1.1, -u * 2.2 + bob); c.closePath(); });   // 귀
}
function drawCartShape(g, u, lw, now, moving) {   // 달구지: 말 뒤에 끌리는 널빤지 짐칸과 통나무 바퀴, 짐 더미
  const spin = moving ? now / 160 : 0;
  g.strokeStyle = "#6e4626"; g.lineWidth = u * 0.07; g.lineCap = "round"; g.beginPath(); g.moveTo(-u * 0.8, -u * 1.05); g.lineTo(-u * 1.6, -u * 0.8); g.stroke();   // 끌채
  inked(g, "#a07a4a", lw, (c) => rrect(c, -u * 3.0, -u * 1.15, u * 1.5, u * 0.45, u * 0.06));
  for (const [bx, r] of [[-2.85, 0.3], [-2.55, 0.25], [-2.2, 0.28], [-1.85, 0.22]]) inked(g, "#c9a46a", lw * 0.6, (c) => c.ellipse(bx * u, -u * 1.25, r * u, r * 0.6 * u, 0, 0, TAU));   // 짐 더미
  inked(g, "#7a5228", lw, (c) => c.arc(-u * 2.25, -u * 0.45, u * 0.45, 0, TAU));
  g.strokeStyle = "#4a3018"; g.lineWidth = u * 0.05; for (let k = 0; k < 3; k++) { const a = spin + k * Math.PI / 3; g.beginPath(); g.moveTo(-u * 2.25 + Math.cos(a) * u * 0.4, -u * 0.45 + Math.sin(a) * u * 0.4); g.lineTo(-u * 2.25 - Math.cos(a) * u * 0.4, -u * 0.45 - Math.sin(a) * u * 0.4); g.stroke(); }
}
function drawOxShape(g, u, lw, now, moving) {   // 793장: 오른쪽을 보고 걷는 누렁소 (뿔·워낭)
  const ph = moving ? now / 260 : 0, nod = Math.sin(now / (moving ? 300 : 900)) * u * 0.05, tail = Math.sin(now / 400) * 0.4;
  g.save(); g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.8; g.fillStyle = "#b0702e";
  for (const [lx, o] of [[-0.6, 0], [-0.3, Math.PI], [0.35, Math.PI], [0.65, 0]]) { const sw = Math.sin(ph + o) * u * 0.1; g.beginPath(); g.rect(lx * u - u * 0.08 + sw, -u * 0.6, u * 0.16, u * 0.6); g.fill(); g.stroke(); }
  g.beginPath(); g.ellipse(0, -u * 0.75, u * 0.95, u * 0.45, 0, 0, TAU); g.fill(); g.stroke();
  g.beginPath(); g.moveTo(-u * 0.9, -u * 0.95); g.quadraticCurveTo(-u * 1.2, -u * 0.6, -u * (1.1 + tail * 0.15), -u * 0.3); g.stroke();
  g.beginPath(); g.ellipse(u * 1.0, -u * 1.0 + nod, u * 0.38, u * 0.3, 0.2, 0, TAU); g.fill(); g.stroke();
  g.fillStyle = "#f0d8b8"; g.beginPath(); g.ellipse(u * 1.25, -u * 0.88 + nod, u * 0.15, u * 0.12, 0, 0, TAU); g.fill();
  g.fillStyle = THEME.ink; g.beginPath(); g.arc(u * 1.02, -u * 1.08 + nod, u * 0.045, 0, TAU); g.fill();
  g.strokeStyle = "#e8d8b0"; g.lineWidth = lw * 1.4; g.beginPath(); g.moveTo(u * 0.85, -u * 1.25 + nod); g.quadraticCurveTo(u * 0.75, -u * 1.55 + nod, u * 0.62, -u * 1.6 + nod); g.moveTo(u * 1.15, -u * 1.25 + nod); g.quadraticCurveTo(u * 1.35, -u * 1.55 + nod, u * 1.28, -u * 1.65 + nod); g.stroke();
  g.fillStyle = "#e8c070"; g.beginPath(); g.arc(u * 0.8, -u * 0.7 + nod, u * 0.09, 0, TAU); g.fill();
  g.restore();
}
function drawOxCart(x, y, sc, now, moving, face) {   // 793장 소달구지: 사람 앞에 소, 뒤에 달구지 (사람은 곁에서 걷는다)
  const g = artCtx || ctx; g.save(); g.translate(x, y); g.scale(THEME.personScale || 1, THEME.personScale || 1); if (Math.cos(face) < 0) g.scale(-1, 1);
  drawCartShape(g, sc, lineW(sc), now, moving);
  g.save(); g.translate(sc * 0.9, sc * 0.15); drawOxShape(g, sc * 0.9, lineW(sc), now, moving); g.restore();
  g.strokeStyle = "#6e4626"; g.lineWidth = sc * 0.06; g.beginPath(); g.moveTo(-sc * 1.5, -sc * 0.85); g.lineTo(sc * 0.4, -sc * 0.8); g.stroke();   // 멍에 줄
  g.restore();
}
function drawRiddenOx(x, y, sc, now, moving, face) {   // 807장: 사람이 올라탄 누렁소
  const g = artCtx || ctx; g.save(); g.translate(x, y); g.scale(THEME.personScale || 1, THEME.personScale || 1); if (Math.cos(face) < 0) g.scale(-1, 1);
  groundShadow(g, 0, 0, sc * 1.1, sc * 0.28); g.translate(-sc * 0.05, 0); drawOxShape(g, sc * 1.0, lineW(sc), now, moving);
  g.restore();
}
function drawRiddenHorse(x, y, sc, now, moving, face, cart) {
  const g = artCtx || ctx; g.save(); g.translate(x, y); g.scale(THEME.personScale || 1, THEME.personScale || 1); if (Math.cos(face) < 0) g.scale(-1, 1);
  if (cart) drawCartShape(g, sc, lineW(sc), now, moving);
  drawHorseShape(g, sc, lineW(sc), now / 90, moving, true); g.restore();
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
// 개: 늑대 강아지 (회갈색, 뾰족 귀, 말린 꼬리). 길든 개는 붉은 목끈. 짖으면 입을 벌리고 '멍!' 글자, 배고프면 귀가 처진다
// d = [id, x, y, 바라보는 쪽, 주인, 믿음, 상태(1 짖음 2 배고픔 4 기다려 8 배부름), 이름]
function drawDog(d, x, y, sc, now, moving) {
  const [id, , , face, owner, trust, st, name] = d;
  if (!onScreen(x, y)) return;
  const u = sc * (owner ? 0.95 : 0.75), lw = lineW(sc), g = ctx, ph = moving ? now / 85 + id : 0;
  const fur = owner ? "#a08868" : "#8e8a82", belly = "#e8dcc6", barking = st & 1, hungry = st & 2, sitting = (st & 4) && !moving;
  g.save(); g.translate(x, y);
  if (Math.cos(face) < 0) g.scale(-1, 1);
  groundShadow(g, 0, 0, u * 0.6, u * 0.16);
  const bob = moving ? -Math.abs(Math.sin(ph)) * u * 0.08 : 0;
  if (!sitting) legsSide(g, u, [-u * 0.35, u * 0.3], -u * 0.5 + bob, u * 0.5, ph, shade(fur, -0.2), lw, 0.35);
  // 꼬리: 기분 좋으면 살랑살랑
  const wag = (owner && !hungry ? Math.sin(now / 90) : Math.sin(now / 400) * 0.3) * 0.5;
  g.save(); g.translate(-u * 0.5, -u * 0.72 + bob); g.rotate(-0.9 + wag);
  inked(g, fur, lw, (c) => { c.moveTo(0, 0); c.quadraticCurveTo(-u * 0.25, -u * 0.25, -u * 0.05, -u * 0.5); c.quadraticCurveTo(u * 0.05, -u * 0.25, u * 0.12, 0); c.closePath(); });
  g.restore();
  blob(g, 0, (sitting ? -u * 0.45 : -u * 0.68) + bob, u * 0.55, u * 0.28, fur, lw, sitting ? -0.5 : 0);
  g.fillStyle = belly; g.beginPath(); g.ellipse(u * 0.05, (sitting ? -u * 0.38 : -u * 0.55) + bob, u * 0.3, u * 0.1, 0, 0, TAU); g.fill();
  if (!sitting) legsSide(g, u, [-u * 0.22, u * 0.42], -u * 0.5 + bob, u * 0.5, ph + 1.6, fur, lw, 0.35);
  // 머리
  const hx = u * 0.55, hy = (sitting ? -u * 1.0 : -u * 0.95) + bob;
  const ear = hungry ? 0.7 : 0;   // 배고프면 귀가 처진다
  for (const ex of [-0.12, 0.12]) inked(g, shade(fur, -0.1), lw, (c) => { c.moveTo(hx + (ex - 0.1) * u, hy - u * 0.12); c.lineTo(hx + (ex + 0.02) * u + ear * u * 0.25, hy - u * (0.48 - ear * 0.3)); c.lineTo(hx + (ex + 0.12) * u, hy - u * 0.1); c.closePath(); });
  blob(g, hx, hy, u * 0.3, u * 0.25, fur, lw);
  inked(g, belly, lw * 0.8, (c) => c.ellipse(hx + u * 0.25, hy + u * 0.07, u * 0.17, u * (barking ? 0.13 : 0.1), 0, 0, TAU));
  g.fillStyle = THEME.ink; g.beginPath(); g.arc(hx + u * 0.4, hy + u * 0.02, u * 0.055, 0, TAU); g.fill();   // 코
  if (hungry) { g.strokeStyle = THEME.ink; g.lineWidth = Math.max(1, u * 0.04); g.beginPath(); g.arc(hx + u * 0.08, hy - u * 0.02, u * 0.05, Math.PI * 1.1, Math.PI * 1.9); g.stroke(); }
  else { g.beginPath(); g.arc(hx + u * 0.08, hy - u * 0.04, u * 0.045, 0, TAU); g.fill(); }
  if (barking) { g.fillStyle = "#c0392b"; g.beginPath(); g.ellipse(hx + u * 0.3, hy + u * 0.15, u * 0.08, u * 0.05, 0, 0, TAU); g.fill(); }
  if (owner) { g.strokeStyle = "#c0392b"; g.lineWidth = Math.max(1.5, u * 0.07); g.beginPath(); g.moveTo(hx - u * 0.25, hy + u * 0.08); g.quadraticCurveTo(hx - u * 0.1, hy + u * 0.28, hx + u * 0.05, hy + u * 0.22); g.stroke(); }
  g.restore();
  if (st & 16) {   // 벼룩 (569장): 털 위로 까만 점이 톡톡 튀고, 가끔 벅벅 긁는다
    g.save(); g.fillStyle = THEME.ink;
    for (let k = 0; k < 4; k++) { const ph2 = (now / 260 + k * 1.7 + id) % 3; if (ph2 > 1) continue; const fx = x + (Math.sin(k * 2.3 + id) * 0.4) * sc, fy = y - sc * (0.8 + 0.25 * Math.sin(k)) - Math.sin(ph2 * Math.PI) * sc * 0.35; g.beginPath(); g.arc(fx, fy, Math.max(1, sc * 0.035), 0, TAU); g.fill(); }
    if ((now / 1000 + id) % 4 < 1.2) { g.font = `bold ${Math.round(sc * 0.4)}px ${THEME.fontBold}`; g.textAlign = "center"; g.fillStyle = "#fff"; g.strokeStyle = THEME.ink; g.lineWidth = Math.max(2, sc * 0.06); const by = y - sc * 1.6 + Math.sin(now / 60) * sc * 0.04; g.strokeText("벅벅", x - sc * 0.4, by); g.fillText("벅벅", x - sc * 0.4, by); }
    g.restore();
  }
  if (barking) { g.save(); g.font = `bold ${Math.round(sc * 0.55)}px ${THEME.fontBold}`; g.textAlign = "center"; g.fillStyle = "#fff"; g.strokeStyle = THEME.ink; g.lineWidth = Math.max(2, sc * 0.08); const by = y - sc * 2.15 - Math.abs(Math.sin(now / 120)) * sc * 0.15; g.strokeText("멍!", x + sc * 0.3, by); g.fillText("멍!", x + sc * 0.3, by); g.restore(); }
  if (S.pos && dist(d[1], d[2], S.pos.x, S.pos.y) < 9) {
    if (owner && name) worldLabel(name, x, y - sc * 1.55, sc, "#ffe3b0");
    else if (!owner && trust > 0) worldLabel(`믿음 ${trust}%`, x, y - sc * 1.3, sc, "#ffd2d2");
  }
}
function drawAnimal(a, x, y, sc, now, moving) {
  const [id, kind, , , face] = a;
  if (!onScreen(x, y)) return;
  if ((kind === "deer" || kind === "rabbit") && artHas(kind === "rabbit" ? "rabbit:sit" : "deer:walk0")) { // 손그림 그림 두 장을 번갈아
    const ph2 = now / (kind === "rabbit" ? 160 : 200) + id, on = moving && Math.sin(ph2 * Math.PI) > 0;
    const key = kind === "rabbit" ? (on ? "rabbit:hop" : "rabbit:sit") : (on ? "deer:walk0" : "deer:walk1");
    const bob = moving ? Math.abs(Math.sin(ph2 * Math.PI)) * sc * (kind === "rabbit" ? 0.12 : 0.03) : 0;
    if (artDraw(key, x, y - bob, sc, 1, Math.cos(face) < 0)) return;
  }
  const u = sc, lw = lineW(sc), g = ctx;
  const ph = moving ? now / 90 + id : 0;
  g.save(); g.translate(x, y);
  if (Math.cos(face) < 0) g.scale(-1, 1);
  if (kind === "horse") { drawHorseShape(g, u, lw, ph, moving, false); g.restore(); return; }
  if (kind === "bear") {   // 반달곰: 크고 둥근 검은 몸, 가슴에 흰 반달, 둥근 귀. 겨울잠이면 웅크리고 Zz
    const asleep = !!a[5], bob = moving ? Math.abs(Math.sin(ph * 1.2)) * u * 0.06 : 0, B2 = "#2a2420", B3 = "#3a322c";
    groundShadow(g, 0, 0, u * 1.1, u * 0.28);
    if (asleep) {
      blob(g, 0, -u * 0.55, u * 1.0, u * 0.55, B2, lw);
      blob(g, u * 0.75, -u * 0.45, u * 0.38, u * 0.3, B2, lw, 0.2);
      blob(g, u * 0.6, -u * 0.78, u * 0.12, u * 0.12, B3, lw * 0.7);
      inked(g, "#8a6a52", lw * 0.7, (c) => c.ellipse(u * 1.05, -u * 0.38, u * 0.14, u * 0.11, 0, 0, TAU));
      g.strokeStyle = THEME.ink; g.lineWidth = u * 0.03; g.beginPath(); g.moveTo(u * 0.82, -u * 0.5); g.quadraticCurveTo(u * 0.88, -u * 0.46, u * 0.94, -u * 0.5); g.stroke();   // 감은 눈
      g.restore();
      const zt = (now / 1600) % 1; g.save(); g.globalAlpha = 1 - zt; g.font = `bold ${Math.round(sc * (0.35 + zt * 0.2))}px ${THEME.fontBold}`; g.fillStyle = "#f3ead8"; g.strokeStyle = THEME.ink; g.lineWidth = Math.max(2, sc * 0.06); g.strokeText("z", x + u * 0.9 + zt * u * 0.4, y - u * 1.3 - zt * u * 0.8); g.fillText("z", x + u * 0.9 + zt * u * 0.4, y - u * 1.3 - zt * u * 0.8); g.restore();
      return;
    }
    legsSide(g, u, [-u * 0.6, u * 0.45], -u * 0.6 + bob, u * 0.6, ph, "#1e1a17", lw, 0.5);
    blob(g, -u * 0.05, -u * 1.0 + bob, u * 0.95, u * 0.58, B2, lw);
    g.strokeStyle = "rgba(255,255,255,0.08)"; g.lineWidth = u * 0.04; for (let i = 0; i < 6; i++) { g.beginPath(); g.moveTo(-u * 0.7 + i * u * 0.25, -u * 1.45 + bob); g.lineTo(-u * 0.75 + i * u * 0.25, -u * 1.3 + bob); g.stroke(); }   // 털결
    legsSide(g, u, [-u * 0.4, u * 0.65], -u * 0.6 + bob, u * 0.6, ph + 1.6, "#2a2420", lw, 0.5);
    inked(g, "#f3ecd8", lw * 0.6, (c) => { c.moveTo(u * 0.45, -u * 1.25 + bob); c.quadraticCurveTo(u * 0.7, -u * 0.95 + bob, u * 0.6, -u * 0.7 + bob); c.quadraticCurveTo(u * 0.62, -u * 0.95 + bob, u * 0.45, -u * 1.25 + bob); c.closePath(); });   // 가슴 반달
    blob(g, u * 0.95, -u * 1.25 + bob, u * 0.38, u * 0.33, B2, lw, 0.15);   // 머리
    inked(g, "#8a6a52", lw * 0.7, (c) => c.ellipse(u * 1.25, -u * 1.15 + bob, u * 0.15, u * 0.12, 0, 0, TAU));   // 주둥이
    g.fillStyle = THEME.ink; g.beginPath(); g.arc(u * 1.36, -u * 1.18 + bob, u * 0.045, 0, TAU); g.fill();
    for (const ex of [0.72, 1.02]) blob(g, u * ex, -u * 1.58 + bob, u * 0.12, u * 0.12, B3, lw * 0.7);   // 둥근 귀
    g.fillStyle = "#e8d070"; g.beginPath(); g.arc(u * 1.08, -u * 1.32 + bob, u * 0.04, 0, TAU); g.fill(); g.fillStyle = THEME.ink; g.beginPath(); g.arc(u * 1.09, -u * 1.32 + bob, u * 0.02, 0, TAU); g.fill();
  } else if (kind === "boar") {   // 멧돼지: 낮고 땅딸막한 검갈색 몸, 등 갈기, 흰 엄니. 달리면 다리가 바쁘다
    const bob = moving ? Math.abs(Math.sin(ph * 1.6)) * u * 0.05 : 0;
    groundShadow(g, 0, 0, u * 0.75, u * 0.2);
    legsSide(g, u, [-u * 0.45, u * 0.35], -u * 0.5 + bob, u * 0.5, ph, "#3b2a20", lw, 0.4);
    blob(g, -u * 0.05, -u * 0.75 + bob, u * 0.72, u * 0.38, "#5a4232", lw);
    g.strokeStyle = "#2b1e16"; g.lineWidth = u * 0.06; g.lineCap = "round";
    for (let i = 0; i < 7; i++) { const bx = -u * 0.5 + i * u * 0.15; g.beginPath(); g.moveTo(bx, -u * 1.08 + bob); g.lineTo(bx - u * 0.05, -u * 1.24 + bob); g.stroke(); }   // 갈기
    legsSide(g, u, [-u * 0.3, u * 0.5], -u * 0.5 + bob, u * 0.5, ph + 1.6, "#4a3628", lw, 0.4);
    blob(g, u * 0.7, -u * 0.72 + bob, u * 0.3, u * 0.24, "#5a4232", lw, 0.2);   // 머리
    inked(g, "#6b4f3c", lw, (c) => c.ellipse(u * 0.98, -u * 0.66 + bob, u * 0.1, u * 0.12, 0, 0, TAU));   // 코
    g.fillStyle = THEME.ink; g.beginPath(); g.arc(u * 0.96, -u * 0.66 + bob, u * 0.025, 0, TAU); g.arc(u * 1.0, -u * 0.62 + bob, u * 0.025, 0, TAU); g.fill();
    inked(g, "#f3ecd8", lw * 0.7, (c) => { c.moveTo(u * 0.86, -u * 0.58 + bob); c.quadraticCurveTo(u * 0.95, -u * 0.42 + bob, u * 1.02, -u * 0.5 + bob); c.lineTo(u * 0.9, -u * 0.55 + bob); c.closePath(); });   // 엄니
    blob(g, u * 0.6, -u * 0.98 + bob, u * 0.08, u * 0.11, "#4a3628", lw * 0.7, -0.3);   // 귀
    g.fillStyle = "#e8d070"; g.beginPath(); g.arc(u * 0.78, -u * 0.8 + bob, u * 0.04, 0, TAU); g.fill(); g.fillStyle = THEME.ink; g.beginPath(); g.arc(u * 0.79, -u * 0.8 + bob, u * 0.02, 0, TAU); g.fill();
    g.strokeStyle = "#3b2a20"; g.lineWidth = u * 0.04; g.beginPath(); g.moveTo(-u * 0.75, -u * 0.8 + bob); g.quadraticCurveTo(-u * 0.92, -u * 0.7 + bob, -u * 0.85, -u * 0.58 + bob); g.stroke();   // 꼬리
  } else if (kind === "pheasant") {   // 꿩: 붉은 얼굴, 초록 목, 흰 목테, 구릿빛 몸에 긴 꽁지깃. 달리면 종종걸음
    const bob = moving ? Math.abs(Math.sin(ph * 1.8)) * u * 0.06 : 0;
    groundShadow(g, 0, 0, u * 0.4, u * 0.1);
    g.strokeStyle = "#8a5a2a"; g.lineWidth = u * 0.05; g.lineCap = "round";
    for (const [lx, k] of [[-u * 0.05, 0], [u * 0.12, 1.6]]) { const sw = moving ? Math.sin(ph * 1.8 + k) * u * 0.08 : 0; g.beginPath(); g.moveTo(lx, -u * 0.32 + bob); g.lineTo(lx + sw, 0); g.stroke(); }
    inked(g, "#8a5a2a", lw * 0.7, (c) => { c.moveTo(-u * 0.25, -u * 0.5 + bob); c.quadraticCurveTo(-u * 0.8, -u * 0.62 + bob, -u * 1.15, -u * 0.48 + bob); c.lineTo(-u * 1.1, -u * 0.42 + bob); c.quadraticCurveTo(-u * 0.75, -u * 0.5 + bob, -u * 0.25, -u * 0.38 + bob); c.closePath(); });   // 꽁지
    g.strokeStyle = "rgba(40,25,10,0.6)"; g.lineWidth = u * 0.02; for (let i = 1; i < 5; i++) { const t = i / 5; g.beginPath(); g.moveTo(-u * (0.3 + 0.8 * t), -u * (0.47 + 0.08 * t) + bob); g.lineTo(-u * (0.33 + 0.8 * t), -u * (0.42 + 0.05 * t) + bob); g.stroke(); }
    blob(g, 0, -u * 0.5 + bob, u * 0.32, u * 0.2, "#b06a32", lw);
    g.fillStyle = "rgba(60,35,15,0.45)"; for (const [sx, sy] of [[-0.12, -0.52], [0.05, -0.45], [-0.02, -0.58], [0.15, -0.55]]) { g.beginPath(); g.ellipse(sx * u, sy * u + bob, u * 0.04, u * 0.025, 0, 0, TAU); g.fill(); }
    inked(g, "#2f6a52", lw * 0.7, (c) => { c.moveTo(u * 0.2, -u * 0.6 + bob); c.quadraticCurveTo(u * 0.3, -u * 0.9 + bob, u * 0.32, -u * 0.95 + bob); c.lineTo(u * 0.42, -u * 0.92 + bob); c.quadraticCurveTo(u * 0.36, -u * 0.7 + bob, u * 0.3, -u * 0.55 + bob); c.closePath(); });   // 초록 목
    g.strokeStyle = "#f3ecd8"; g.lineWidth = u * 0.04; g.beginPath(); g.moveTo(u * 0.22, -u * 0.64 + bob); g.lineTo(u * 0.34, -u * 0.62 + bob); g.stroke();   // 흰 목테
    blob(g, u * 0.38, -u * 0.98 + bob, u * 0.1, u * 0.09, "#2f6a52", lw * 0.7);
    g.fillStyle = "#c8372a"; g.beginPath(); g.ellipse(u * 0.41, -u * 0.98 + bob, u * 0.05, u * 0.06, 0, 0, TAU); g.fill();   // 붉은 얼굴
    g.fillStyle = "#e8c860"; g.beginPath(); g.moveTo(u * 0.47, -u * 0.99 + bob); g.lineTo(u * 0.55, -u * 0.96 + bob); g.lineTo(u * 0.47, -u * 0.94 + bob); g.closePath(); g.fill();
    g.fillStyle = THEME.ink; g.beginPath(); g.arc(u * 0.42, -u * 1.0 + bob, u * 0.018, 0, TAU); g.fill();
  } else if (kind === "rabbit") {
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
