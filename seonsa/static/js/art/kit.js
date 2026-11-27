"use strict";
// ── 카툰 그림 도구 ─────────────────────────────────
// 모든 그림은 "발밑"을 기준점으로 서 있는 모습(3/4 시점)으로 그린다.

// 그림을 그릴 곳 (보통은 게임 화면. 직업 카드 그림처럼 다른 곳에 그릴 때 잠시 바꾼다)
let artCtx = null;

// 굵은 외곽선 모양 칠하기: path(g) 로 모양을 만들고 채운 뒤 테두리
function inked(g, fill, lw, path) {
  g.beginPath(); path(g);
  if (fill) { g.fillStyle = fill; g.fill(); }
  if (lw) { g.strokeStyle = THEME.ink; g.lineWidth = lw; g.lineJoin = "round"; g.lineCap = "round"; g.stroke(); }
}
function blob(g, x, y, rx, ry, fill, lw, rot = 0) { inked(g, fill, lw, (c) => c.ellipse(x, y, rx, ry, rot, 0, TAU)); }
function groundShadow(g, x, y, rx, ry, a = 1) {
  g.fillStyle = THEME.shadow; g.globalAlpha *= a;
  g.beginPath(); g.ellipse(x, y, rx, ry, 0, 0, TAU); g.fill();
  g.globalAlpha /= a;
}
function rrect(g, x, y, w, h, r) {
  if (g.roundRect) g.roundRect(x, y, w, h, r);
  else { g.moveTo(x + r, y); g.arcTo(x + w, y, x + w, y + h, r); g.arcTo(x + w, y + h, x, y + h, r); g.arcTo(x, y + h, x, y, r); g.arcTo(x, y, x + w, y, r); g.closePath(); }
}
// 색을 밝게/어둡게 (#rrggbb, -1..1)
function shade(hex, k) {
  const n = parseInt(hex.slice(1), 16); let r = n >> 16, gg = (n >> 8) & 255, b = n & 255;
  const t = k < 0 ? 0 : 255, p = Math.abs(k);
  r = Math.round((t - r) * p + r); gg = Math.round((t - gg) * p + gg); b = Math.round((t - b) * p + b);
  return `rgb(${r},${gg},${b})`;
}
function lineW(sc) { return Math.max(1.2, sc * THEME.outline); }

// 미리 그려 두는 그림 (나무·덤불처럼 많이 나오는 것)
const spriteCache = new Map();
function cachedSprite(key, wM, hM, oxM, oyM, paint) {
  const sc = S.scale, k = key + "@" + sc.toFixed(1) + "@" + DPR;
  let s = spriteCache.get(k);
  if (s) return s;
  if (spriteCache.size > 300) spriteCache.clear();
  const cv2 = document.createElement("canvas");
  cv2.width = Math.ceil(wM * sc * DPR); cv2.height = Math.ceil(hM * sc * DPR);
  const g = cv2.getContext("2d"); g.scale(DPR, DPR); g.translate(oxM * sc, oyM * sc);
  paint(g, sc);
  s = { cv: cv2, ox: oxM * sc, oy: oyM * sc, w: wM * sc, h: hM * sc };
  spriteCache.set(k, s);
  return s;
}
function blit(s, x, y, alpha = 1) {
  if (alpha < 1) ctx.globalAlpha = alpha;
  ctx.drawImage(s.cv, x - s.ox, y - s.oy, s.w, s.h);
  if (alpha < 1) ctx.globalAlpha = 1;
}

// 서버가 주는 옷 색으로 예전 직업 겉모습 찾기
function lookFor(color) {
  for (const [job, l] of Object.entries(THEME.jobs)) {
    const sv = jobs[job] && jobs[job].color;
    if (sv === color || l.shirt === color || (typeof DEFAULT_JOBS !== "undefined" && DEFAULT_JOBS[job] && DEFAULT_JOBS[job].color === color)) return l;
  }
  return { shirt: color || "#8a7a6a", trim: "#e9e4d8", acc: null };
}
// 화면 안에 있는지
function onScreen(x, y, m = 80) { return x > -m && y > -m && x < W + m && y < H + m * 2; }
