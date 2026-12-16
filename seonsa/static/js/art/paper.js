"use strict";
// ── 손그림 느낌 ─────────────────────────────────────
// 1) 종이 결: 화면 전체에 아주 옅은 종이 섬유와 얼룩을 깐다 (화면에 붙어 있어 종이에 그린 그림처럼 보인다).
// 2) 연필 덧선: 굵은 외곽선 옆에 가늘고 흐린 선을 한 번 더 그어, 사람이 손으로 두 번 그은 듯한 맛을 낸다.
// 세기는 THEME.paper 에서 바꾼다. 0 이면 끈다.
THEME.paper = Object.assign({ grain: 0.09, sketch: 0.32, sketchShift: 0.45 }, THEME.paper || {});

let paperPat = null;
function paperTile() {
  const N = 384, c = document.createElement("canvas"); c.width = c.height = N;
  const g = c.getContext("2d");
  // 큰 얼룩 (물감이 고르게 안 먹은 자리)
  for (let i = 0; i < 26; i++) {
    const x = hash(i, 11) * N, y = hash(i, 12) * N, r = 30 + hash(i, 13) * 90;
    const gr = g.createRadialGradient(x, y, 0, x, y, r);
    const dark = hash(i, 14) < 0.5;
    gr.addColorStop(0, dark ? "rgba(90,60,30,0.14)" : "rgba(255,240,200,0.10)"); gr.addColorStop(1, "rgba(0,0,0,0)");
    g.fillStyle = gr;
    for (const ox of [-N, 0, N]) for (const oy of [-N, 0, N]) { g.save(); g.translate(ox, oy); g.beginPath(); g.arc(x, y, r, 0, TAU); g.fill(); g.restore(); }
  }
  // 종이 섬유
  g.lineCap = "round";
  for (let i = 0; i < 520; i++) {
    const x = hash(i, 21) * N, y = hash(i, 22) * N, l = 3 + hash(i, 23) * 9, a = hash(i, 24) * TAU;
    g.strokeStyle = hash(i, 25) < 0.6 ? "rgba(70,45,20,0.35)" : "rgba(255,248,225,0.5)";
    g.lineWidth = 0.6 + hash(i, 26) * 0.6;
    g.beginPath(); g.moveTo(x, y); g.quadraticCurveTo(x + Math.cos(a + 0.6) * l * 0.5, y + Math.sin(a + 0.6) * l * 0.5, x + Math.cos(a) * l, y + Math.sin(a) * l); g.stroke();
  }
  // 고운 알갱이
  const id = g.getImageData(0, 0, N, N), d = id.data;
  for (let i = 0; i < d.length; i += 4) {
    const v = hash(i, 31);
    if (v < 0.12) { d[i] = 60; d[i + 1] = 40; d[i + 2] = 20; d[i + 3] = Math.max(d[i + 3], 70 * (1 - v / 0.12)); }
    else if (v > 0.93) { d[i] = 255; d[i + 1] = 250; d[i + 2] = 235; d[i + 3] = Math.max(d[i + 3], 60); }
  }
  g.putImageData(id, 0, 0);
  return c;
}
function drawPaper() {
  const k = THEME.paper.grain; if (!k) return;
  if (!paperPat) paperPat = ctx.createPattern(paperTile(), "repeat");
  ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0);
  ctx.globalAlpha = k * 2.2; ctx.globalCompositeOperation = "soft-light";
  ctx.fillStyle = paperPat; ctx.fillRect(0, 0, cv.width, cv.height);
  ctx.globalAlpha = k; ctx.globalCompositeOperation = "multiply";
  ctx.fillRect(0, 0, cv.width, cv.height);
  ctx.restore();
}

// inked() 를 손그림 붓질로 바꾼다 (kit.js 의 모든 외곽선 그림에 적용)
//  ① 칠하기 → ② 오른쪽 아래 그늘 + 연필 빗금 → ③ 왼쪽 위 밝은 테 → ④ 굵은 잉크선 → ⑤ 옆에 흐린 연필 덧선
THEME.paper = Object.assign({ shade: 0.17, hatch: 0.3, light: 0.16 }, THEME.paper);
let hatchPat = null, hatchCtx = null;
function hatchPattern(g) {
  if (hatchPat && hatchCtx === g) return hatchPat;
  const c = document.createElement("canvas"); c.width = c.height = 8;
  const h = c.getContext("2d"); h.strokeStyle = THEME.ink; h.lineWidth = 1.1; h.lineCap = "round";
  h.beginPath(); h.moveTo(-1, 9); h.lineTo(9, -1); h.moveTo(-1, 1); h.lineTo(1, -1); h.moveTo(7, 9); h.lineTo(9, 7); h.stroke();
  hatchPat = g.createPattern(c, "repeat"); hatchCtx = g;
  return hatchPat;
}
function crescent(g, path, dx, dy, style, alpha) {
  g.save();
  g.globalAlpha *= alpha;
  g.beginPath(); path(g); g.clip();
  g.translate(dx, dy);
  g.beginPath(); g.rect(-5000, -5000, 10000, 10000); path(g);
  g.fillStyle = style; g.fill("evenodd");
  g.restore();
}
inked = function (g, fill, lw, path) {
  const P = THEME.paper;
  g.beginPath(); path(g);
  if (fill) { g.fillStyle = fill; g.fill(); }
  if (fill && lw && lw > 1.1) {
    const o = lw * 1.25 * (P.k || 1); // P.k: 그늘 폭 배율 (사람은 손그림 그림과 맞추려고 넓게)
    if (P.shade) crescent(g, path, -o, -o * 0.9, "rgb(43,29,20)", P.shade);
    if (P.hatch && !(P.k > 1)) crescent(g, path, -o * 1.6, -o * 1.4, hatchPattern(g), P.hatch); // 넓은 그늘일 땐 빗금 없이 깔끔하게
    if (P.light) crescent(g, path, o * 0.8, o * 0.8, "rgb(255,250,235)", P.light);
  }
  if (lw) {
    g.beginPath(); path(g);
    g.strokeStyle = THEME.ink; g.lineWidth = lw; g.lineJoin = "round"; g.lineCap = "round"; g.stroke();
    const k = P.sketch;
    if (k) {
      const sh = lw * P.sketchShift;
      g.save();
      g.globalAlpha *= k; g.lineWidth = Math.max(0.8, lw * 0.42);
      g.translate(sh, -sh * 0.7); g.rotate(0.006);
      g.beginPath(); path(g); g.stroke();
      g.restore();
    }
  }
};
