"use strict";
// ── 사고 장면 그림 ─────────────────────────────────
// 글이 한 줄씩 뜰 때마다 장면이 바뀐다 (INTRO 의 줄 순서와 같음):
//  0~1 꽉 찬 2호선 칸, 손잡이 흔들림, 창밖 터널 불빛  2 급정거: 흔들림·불꽃·조명 깜빡  3 하얗게  4 암전  5 물빛과 풀빛
// 사람·물건은 게임과 같은 손그림 도구(inked, blob)로 그린다.

const INTRO_SCENE = {
  passengers: [ // [x(칸 너비 비율), 앉음?, 옷 색, 머리 색, 조는 정도]
    [0.08, 1, "#5a6b7d", "#2a1d14", 1], [0.17, 1, "#8a5a44", "#1d1712", 0], [0.26, 1, "#c9a96a", "#3b2618", 1],
    [0.7, 1, "#3f7a4a", "#2a1d14", 0], [0.79, 1, "#7a5b8c", "#5a3a22", 1], [0.9, 1, "#b24a3a", "#1d1712", 1],
    [0.36, 0, "#2d3a4f", "#2a1d14", 0], [0.6, 0, "#7fb7c9", "#3b2618", 0], [0.66, 0, "#e9e4d8", "#1d1712", 1],
  ],
  me: 0.48,
};

let introStageOverride = null;
function introStage() {
  if (introStageOverride != null) return introStageOverride;
  const el = $("introText"); if (!el) return 0;
  return Math.max(0, el.querySelectorAll("span.on").length - 1);
}

let introT0 = 0, introLastStage = -1, introStageAt = 0;
function drawIntroScene(now, dt) {
  const st = introStage();
  if (st !== introLastStage) { introLastStage = st; introStageAt = now; if (st === 2) S.shake = 1.4; }
  const since = (now - introStageAt) / 1000;
  ctx.setTransform(DPR, 0, 0, DPR, 0, 0);
  if (st >= 4) { // 암전 → 물빛
    ctx.fillStyle = "#000"; ctx.fillRect(0, 0, W, H);
    if (st >= 5) drawIntroWake(now, since);
    drawPaper(); drawVignette();
    return;
  }
  // 칸 흔들림
  let shake = 0;
  if (S.shake > 0) { shake = S.shake; S.shake = Math.max(0, S.shake - dt * 0.5); }
  const sway = Math.sin(now / 700) * 2 + (Math.random() - 0.5) * shake * 18;
  const tilt = st >= 2 ? Math.min(0.06, since * 0.05) : 0;
  ctx.save();
  ctx.translate(W / 2, H / 2); ctx.rotate(tilt + (Math.random() - 0.5) * shake * 0.02); ctx.translate(-W / 2 + sway, -H / 2 + Math.sin(now / 430) * 1.5);
  paintCarriage(now, st, since);
  ctx.restore();
  // 조명 깜빡임
  if (st >= 2 && Math.random() < 0.35) { ctx.fillStyle = "rgba(0,0,0,0.55)"; ctx.fillRect(0, 0, W, H); }
  if (st === 2) { ctx.fillStyle = `rgba(255,60,30,${0.12 + 0.1 * Math.sin(now / 60)})`; ctx.fillRect(0, 0, W, H); }
  drawPaper(); drawVignette();
  if (st >= 3) { ctx.fillStyle = `rgba(255,252,240,${Math.min(1, since / 0.9)})`; ctx.fillRect(0, 0, W, H); }
}

function paintCarriage(now, st, since) {
  const g = ctx, u = Math.min(W / 16, H / 9), lw = Math.max(2, u * 0.07);
  const floorY = H * 0.78, ceilY = H * 0.1, winTop = H * 0.24, winBot = H * 0.5;
  // 벽
  const wall = g.createLinearGradient(0, ceilY, 0, floorY);
  wall.addColorStop(0, "#e9e6dc"); wall.addColorStop(1, "#cfcabd");
  g.fillStyle = "#2b2622"; g.fillRect(-40, -40, W + 80, H + 80);
  g.fillStyle = wall; g.fillRect(-40, ceilY, W + 80, floorY - ceilY);
  // 천장과 형광등
  g.fillStyle = "#f4f2ea"; g.fillRect(-40, -40, W + 80, ceilY + 40);
  for (let x = u; x < W; x += u * 4) inked(g, st >= 2 && Math.random() < 0.5 ? "#8a8a80" : "#fffbe6", lw, (c) => rrect(c, x, ceilY - u * 0.45, u * 2.6, u * 0.3, u * 0.12));
  // 광고판 줄
  for (let x = u * 0.5, i = 0; x < W; x += u * 3.2, i++) {
    inked(g, ["#ffd25a", "#9fd6dc", "#f4b8a8", "#cfe7a6"][i % 4], lw, (c) => rrect(c, x, ceilY + u * 0.25, u * 2.6, u * 0.8, u * 0.1));
    g.fillStyle = "rgba(43,29,20,0.5)"; g.fillRect(x + u * 0.3, ceilY + u * 0.5, u * 1.4, u * 0.1); g.fillRect(x + u * 0.3, ceilY + u * 0.7, u * 0.9, u * 0.08);
  }
  // 창 (터널 불빛이 흐른다)
  const speed = st >= 2 ? Math.max(0, 1 - since * 0.6) : 1;
  introT0 += speed * 22;
  for (let x = u * 0.6; x < W; x += u * 3.6) {
    const wx = x, ww = u * 2.9;
    inked(g, "#1d2630", lw * 1.2, (c) => rrect(c, wx, winTop, ww, winBot - winTop, u * 0.35));
    g.save(); g.beginPath(); rrect(g, wx, winTop, ww, winBot - winTop, u * 0.35); g.clip();
    for (let k = 0; k < 3; k++) {
      const lx = wx + ww - ((introT0 * 0.9 + k * 300 + x * 0.7) % (ww + 260));
      const gr = g.createLinearGradient(lx, 0, lx + 120, 0); gr.addColorStop(0, "rgba(255,210,120,0)"); gr.addColorStop(0.5, "rgba(255,220,140,0.55)"); gr.addColorStop(1, "rgba(255,210,120,0)");
      g.fillStyle = gr; g.fillRect(lx, winTop + (winBot - winTop) * 0.3, 120, u * 0.22);
    }
    // 창에 비친 사람들 (흐린 그림자)
    g.fillStyle = "rgba(255,255,255,0.06)"; g.beginPath(); g.ellipse(wx + ww * 0.5, winBot, ww * 0.3, u * 0.8, 0, 0, TAU); g.fill();
    if (st >= 2) { // 불꽃
      for (let s = 0; s < 6; s++) { g.fillStyle = Math.random() < 0.5 ? "#ffd65a" : "#ff8a3a"; g.fillRect(wx + Math.random() * ww, winTop + (winBot - winTop) * (0.6 + Math.random() * 0.4), 3, 3); }
    }
    g.restore();
  }
  // 손잡이 봉
  g.strokeStyle = THEME.ink; g.lineWidth = lw * 1.6; g.beginPath(); g.moveTo(-40, winTop - u * 0.35); g.lineTo(W + 40, winTop - u * 0.35); g.stroke();
  g.strokeStyle = "#c9ced3"; g.lineWidth = lw * 0.8; g.stroke();
  const swing = Math.sin(now / 700 + 0.6) * 0.12 + (st >= 2 ? Math.sin(now / 90) * 0.4 * Math.max(0, 1 - since) + 0.35 : 0);
  for (let x = u * 0.4; x < W; x += u * 1.1) {
    g.save(); g.translate(x, winTop - u * 0.35); g.rotate(swing);
    g.strokeStyle = THEME.ink; g.lineWidth = lw; g.beginPath(); g.moveTo(0, 0); g.lineTo(0, u * 0.6); g.stroke();
    inked(g, "#fbf6ee", lw, (c) => { c.moveTo(0, u * 0.55); c.lineTo(-u * 0.22, u * 0.95); c.lineTo(u * 0.22, u * 0.95); c.closePath(); });
    g.restore();
  }
  // 의자
  inked(g, "#4f8a6a", lw, (c) => rrect(c, -20, floorY - u * 1.55, W * 0.32, u * 0.55, u * 0.2));
  inked(g, "#4f8a6a", lw, (c) => rrect(c, W * 0.66, floorY - u * 1.55, W * 0.4, u * 0.55, u * 0.2));
  // 바닥
  g.fillStyle = "#7c766a"; g.fillRect(-40, floorY, W + 80, H);
  g.strokeStyle = "rgba(43,29,20,0.35)"; g.lineWidth = lw * 0.6;
  for (let x = -40; x < W + 40; x += u * 0.8) { g.beginPath(); g.moveTo(x, floorY + 4); g.lineTo(x - u * 0.6, H); g.stroke(); }
  // 사람들
  const ps = INTRO_SCENE.passengers.map((p) => [p[0] * W, ...p.slice(1)]);
  for (const [x, sit, cloth, hair, doze] of ps) paintPassenger(g, x, floorY, u, lw, sit, cloth, hair, doze, now, st, since, false);
  paintPassenger(g, INTRO_SCENE.me * W, floorY, u, lw, 0, THEME.jobs[S.job] ? THEME.jobs[S.job].shirt : "#2d3a4f", "#2a1d14", 1, now, st, since, true);
}

function paintPassenger(g, x, floorY, u, lw, sit, cloth, hair, doze, now, st, since, me) {
  const lean = st >= 2 ? Math.min(0.5, since * 1.2) * (me ? 1.3 : 1) : Math.sin(now / 900 + x) * 0.03;
  const h = sit ? u * 1.7 : u * 2.9;
  const baseY = sit ? floorY - u * 1.0 : floorY;
  g.save(); g.translate(x, baseY); g.rotate(lean);
  // 다리
  inked(g, "#3b3a4a", lw, (c) => rrect(c, -u * 0.28, -u * (sit ? 0.15 : 1.1), u * 0.24, u * (sit ? 0.9 : 1.1), u * 0.08));
  inked(g, "#3b3a4a", lw, (c) => rrect(c, u * 0.04, -u * (sit ? 0.15 : 1.1), u * 0.24, u * (sit ? 0.9 : 1.1), u * 0.08));
  // 몸
  const bodyTop = -h + u * 0.85;
  inked(g, cloth, lw, (c) => rrect(c, -u * 0.42, bodyTop, u * 0.84, u * 1.25, u * 0.3));
  // 팔 (서 있으면 손잡이를 잡는다)
  if (!sit) inked(g, cloth, lw, (c) => rrect(c, u * 0.18, bodyTop - u * 1.0, u * 0.22, u * 1.2, u * 0.1));
  else inked(g, cloth, lw, (c) => rrect(c, -u * 0.5, bodyTop + u * 0.3, u * 0.22, u * 0.8, u * 0.1));
  if (me) inked(g, "#c43a3a", lw * 0.7, (c) => { c.moveTo(0, bodyTop + u * 0.1); c.lineTo(-u * 0.08, bodyTop + u * 0.6); c.lineTo(0, bodyTop + u * 0.72); c.lineTo(u * 0.08, bodyTop + u * 0.6); c.closePath(); });
  // 머리 (조는 사람은 고개가 꺾인다)
  const nod = doze ? 0.25 + Math.sin(now / 1300 + x) * 0.08 : 0;
  g.save(); g.translate(0, bodyTop); g.rotate(nod);
  const skin = THEME.skin[(x | 0) % THEME.skin.length];
  blob(g, 0, -u * 0.38, u * 0.4, u * 0.42, skin, lw);
  inked(g, hair, lw, (c) => { c.ellipse(0, -u * 0.5, u * 0.42, u * 0.32, 0, Math.PI, TAU); c.closePath(); });
  g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.8; g.lineCap = "round";
  if (doze || st < 2) { g.beginPath(); g.moveTo(-u * 0.2, -u * 0.32); g.lineTo(-u * 0.08, -u * 0.32); g.moveTo(u * 0.08, -u * 0.32); g.lineTo(u * 0.2, -u * 0.32); g.stroke(); }
  else { g.fillStyle = THEME.ink; g.beginPath(); g.arc(-u * 0.13, -u * 0.34, u * 0.06, 0, TAU); g.arc(u * 0.13, -u * 0.34, u * 0.06, 0, TAU); g.fill(); }
  g.restore();
  g.restore();
  if (me && st < 2) worldLabel("나", x, floorY - h - u * 0.2, u, "#ffd36a");
  if (me && st < 2) { // 머리 위 피곤 표시
    const zx = x + u * 0.5, zy = floorY - h - u * 0.4 - ((now / 30) % 30);
    g.font = `${u * 0.35}px ${THEME.fontBold}`; g.fillStyle = `rgba(43,29,20,${0.7 - ((now / 30) % 30) / 45})`; g.fillText("z", zx, zy);
  }
}

// 물빛: 눈을 뜨기 직전 (초점 안 맞는 하늘과 풀빛, 물결)
function drawIntroWake(now, since) {
  const a = Math.min(1, since / 2.2);
  ctx.globalAlpha = a;
  const gr = ctx.createLinearGradient(0, 0, 0, H);
  gr.addColorStop(0, "#cfe9f0"); gr.addColorStop(0.55, "#a9d07a"); gr.addColorStop(1, "#5f8f3c");
  ctx.fillStyle = gr; ctx.fillRect(0, 0, W, H);
  // 흐릿한 풀잎
  for (let i = 0; i < 40; i++) {
    const x = hash(i, 5) * W, y = H * (0.6 + hash(i, 6) * 0.4), hgt = H * (0.15 + hash(i, 7) * 0.25);
    ctx.strokeStyle = i % 2 ? "rgba(60,110,40,0.5)" : "rgba(150,200,90,0.45)"; ctx.lineWidth = 6 + hash(i, 8) * 10; ctx.lineCap = "round";
    const sw = Math.sin(now / 900 + i) * 12;
    ctx.beginPath(); ctx.moveTo(x, H + 10); ctx.quadraticCurveTo(x + sw, y, x + sw * 2, y - hgt * 0.4); ctx.stroke();
  }
  // 햇빛 물결
  ctx.globalCompositeOperation = "lighter";
  for (let i = 0; i < 18; i++) {
    const x = (hash(i, 9) * W + now / 40 * (0.3 + hash(i, 10))) % (W + 200) - 100, y = H * hash(i, 11) * 0.6, r = 30 + hash(i, 12) * 70;
    const g2 = ctx.createRadialGradient(x, y, 0, x, y, r); g2.addColorStop(0, `rgba(255,250,220,${0.18 + 0.1 * Math.sin(now / 400 + i)})`); g2.addColorStop(1, "rgba(255,250,220,0)");
    ctx.fillStyle = g2; ctx.beginPath(); ctx.arc(x, y, r, 0, TAU); ctx.fill();
  }
  ctx.globalCompositeOperation = "source-over";
  // 눈꺼풀: 위아래에서 천천히 열린다
  const open = Math.min(1, since / 3) * (0.75 + 0.25 * Math.sin(now / 500));
  ctx.fillStyle = "#000"; ctx.fillRect(0, 0, W, H * 0.5 * (1 - open)); ctx.fillRect(0, H - H * 0.5 * (1 - open), W, H);
  ctx.globalAlpha = 1;
}

// 다음 열차를 기다리는 동안: 같은 칸이 달리다가, 마지막 몇 초에 급정거하고 하얗게 된다.
function drawTrainRide(now, dt, left) {
  introStageOverride = left > 2.6 ? 0 : left > 1.0 ? 2 : 3;
  drawIntroScene(now, dt);
  introStageOverride = null;
}
