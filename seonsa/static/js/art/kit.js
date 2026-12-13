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
  const a = typeof ART !== "undefined" && ART.img[key] && ART.list[key];
  if (a) { // 손그림 그림 파일이 있으면 그 크기로 (js/art/atlas.js)
    wM = a.w || wM; hM = a.h || hM; oxM = a.ox != null ? a.ox : wM / 2; oyM = a.oy != null ? a.oy : hM;
    const p0 = paint; paint = (g, u) => artPaint(key, g, u, wM, hM, oxM, oyM) || p0(g, u);
  }
  const cv2 = document.createElement("canvas");
  cv2.width = Math.ceil(wM * sc * DPR); cv2.height = Math.ceil(hM * sc * DPR);
  const g = cv2.getContext("2d"); g.scale(DPR, DPR); g.translate(oxM * sc, oyM * sc);
  paint(g, sc);
  s = { cv: cv2, ox: oxM * sc, oy: oyM * sc, w: wM * sc, h: hM * sc };
  spriteCache.set(k, s);
  return s;
}
// 내 캐릭터가 지붕·나무 뒤에 가려질 때: 그림 전체를 흐리게 하지 않고 내 둘레만 둥글게 비춰 본다
let XRAY = null;            // {x, y, r} 화면 좌표, render 가 매 장면 정한다
let xrayCv = null;
function blit(s, x, y, alpha = 1) {
  // 가림(behind)일 때만 구멍을 뚫는다: 0.45 아래 + 내 둘레가 그림에 닿을 때 (빈 덤불처럼 옅게만 그리는 것은 그대로)
  if (alpha < 0.45 && XRAY && XRAY.x > x - s.ox - XRAY.r && XRAY.x < x - s.ox + s.w + XRAY.r && XRAY.y > y - s.oy - XRAY.r && XRAY.y < y - s.oy + s.h + XRAY.r) return blitHole(s, x, y, alpha);
  if (alpha < 1) ctx.globalAlpha = alpha;
  ctx.drawImage(s.cv, x - s.ox, y - s.oy, s.w, s.h);
  if (alpha < 1) ctx.globalAlpha = 1;
}
function blitHole(s, x, y, alpha) {
  if (!xrayCv) xrayCv = document.createElement("canvas");
  const c = xrayCv;
  if (c.width < s.cv.width || c.height < s.cv.height) { c.width = Math.max(c.width, s.cv.width); c.height = Math.max(c.height, s.cv.height); }
  const g = c.getContext("2d");
  g.setTransform(1, 0, 0, 1, 0, 0); g.globalCompositeOperation = "source-over";
  g.clearRect(0, 0, s.cv.width, s.cv.height);
  g.drawImage(s.cv, 0, 0);
  // 구멍: 가장자리는 부드럽게, 가운데는 거의 다 비친다
  const k = s.cv.width / s.w, hx = (XRAY.x - (x - s.ox)) * k, hy = (XRAY.y - (y - s.oy)) * k, r = XRAY.r * k;
  const grd = g.createRadialGradient(hx, hy, r * 0.45, hx, hy, r);
  grd.addColorStop(0, "rgba(0,0,0,0.88)"); grd.addColorStop(1, "rgba(0,0,0,0)");
  g.globalCompositeOperation = "destination-out"; g.fillStyle = grd;
  g.beginPath(); g.arc(hx, hy, r, 0, Math.PI * 2); g.fill();
  g.globalCompositeOperation = "source-over";
  ctx.drawImage(c, 0, 0, s.cv.width, s.cv.height, x - s.ox, y - s.oy, s.w, s.h);
  // 구멍 테두리에 손으로 그린 듯한 점선 고리 (내가 여기 있다)
  if (XRAY.ring) return; XRAY.ring = true;
  ctx.save(); ctx.strokeStyle = "rgba(255,233,170,0.55)"; ctx.lineWidth = Math.max(1, XRAY.r * 0.05); ctx.setLineDash([XRAY.r * 0.12, XRAY.r * 0.1]);
  ctx.beginPath(); ctx.arc(XRAY.x, XRAY.y, XRAY.r * 0.8, 0, Math.PI * 2); ctx.stroke(); ctx.restore();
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

// 고슴도치 (565장): 둥근 가시 등, 뾰족한 주둥이, 까만 코. face 1 오른쪽 / -1 왼쪽 / 0 앞모습(그림), sleep 이면 동그랗게 말림
function drawHedgehog(g, x, y, s, lw, face, sleep) {
  const f = face || 1;
  g.save(); g.translate(x, y);
  if (face === -1) g.scale(-1, 1);
  if (sleep) {
    g.fillStyle = "#6b4f36"; g.strokeStyle = "#3a2a1c"; g.lineWidth = lw;
    g.beginPath(); for (let k = 0; k < 18; k++) { const a = (k / 18) * Math.PI * 2, r = k % 2 ? s * 0.42 : s * 0.55; g.lineTo(Math.cos(a) * r, Math.sin(a) * r * 0.8); } g.closePath(); g.fill(); g.stroke();
    g.fillStyle = "rgba(255,240,200,0.35)"; g.beginPath(); g.ellipse(-s * 0.15, -s * 0.18, s * 0.16, s * 0.08, -0.4, 0, Math.PI * 2); g.fill();
    g.restore(); return;
  }
  g.fillStyle = "#e8cfa4"; g.strokeStyle = "#3a2a1c"; g.lineWidth = lw;
  g.beginPath(); g.moveTo(s * 0.2, s * 0.05); g.quadraticCurveTo(s * 0.62, s * 0.02, s * 0.72, s * 0.18); g.quadraticCurveTo(s * 0.5, s * 0.34, s * 0.12, s * 0.3); g.closePath(); g.fill(); g.stroke();
  g.fillStyle = "#1b1b1b"; g.beginPath(); g.arc(s * 0.72, s * 0.17, s * 0.06, 0, Math.PI * 2); g.fill();
  g.beginPath(); g.arc(s * 0.42, s * 0.11, s * 0.04, 0, Math.PI * 2); g.fill();
  g.fillStyle = "rgba(0,0,0,0.22)"; g.beginPath(); g.ellipse(0, s * 0.34, s * 0.62, s * 0.1, 0, 0, Math.PI * 2); g.fill();
  g.fillStyle = "#4b4038";
  g.beginPath(); g.moveTo(s * 0.3, s * 0.3);
  for (let k = 0; k <= 14; k++) { const a = Math.PI * (0.05 + 0.95 * k / 14), r = k % 2 ? s * 0.42 : s * 0.56; g.lineTo(-s * 0.08 + Math.cos(a) * r * 0.95, s * 0.28 - Math.sin(a) * r * 0.85); }
  g.closePath(); g.fill(); g.stroke();
  g.strokeStyle = "rgba(245,235,215,0.8)"; g.lineWidth = lw * 0.7; g.beginPath();
  for (let k = 0; k < 5; k++) { const a = Math.PI * (0.25 + k * 0.13); g.moveTo(-s * 0.08 + Math.cos(a) * s * 0.18, s * 0.26 - Math.sin(a) * s * 0.16); g.lineTo(-s * 0.08 + Math.cos(a) * s * 0.4, s * 0.26 - Math.sin(a) * s * 0.36); }
  g.stroke();
  g.fillStyle = "#3a2a1c"; for (const fx of [-0.25, 0.15]) { g.beginPath(); g.ellipse(fx * s, s * 0.33, s * 0.07, s * 0.04, 0, 0, Math.PI * 2); g.fill(); }
  g.restore();
}

// 방아깨비 (568장): 길쭉한 풀빛 몸, 뾰족한 원뿔 머리, 긴 뒷다리. bow 0~1 이면 몸을 숙인다
function drawGrasshopper(g, x, y, s, lw, bow = 0) {
  g.save(); g.translate(x, y); g.rotate(-0.35 + bow * 0.5); g.lineCap = "round"; g.lineJoin = "round";
  g.fillStyle = "rgba(0,0,0,0.18)"; g.beginPath(); g.ellipse(0, s * 0.28, s * 0.6, s * 0.07, 0, 0, Math.PI * 2); g.fill();
  g.strokeStyle = "#2e4a1c"; g.lineWidth = lw;
  g.beginPath(); g.moveTo(-s * 0.05, s * 0.05); g.lineTo(-s * 0.32, -s * 0.22); g.lineTo(-s * 0.62, s * 0.22); g.stroke();   // 뒷다리
  g.beginPath(); g.moveTo(s * 0.25, s * 0.06); g.lineTo(s * 0.2, s * 0.24); g.moveTo(s * 0.4, s * 0.05); g.lineTo(s * 0.45, s * 0.23); g.stroke();
  g.fillStyle = "#7fb446"; g.beginPath(); g.moveTo(-s * 0.7, s * 0.02); g.quadraticCurveTo(-s * 0.1, -s * 0.12, s * 0.5, -s * 0.08);
  g.lineTo(s * 0.82, -s * 0.02); g.lineTo(s * 0.5, s * 0.1); g.quadraticCurveTo(-s * 0.1, s * 0.12, -s * 0.7, s * 0.02); g.closePath(); g.fill(); g.stroke();
  g.fillStyle = "#5d8f30"; g.beginPath(); g.moveTo(-s * 0.55, -s * 0.0); g.quadraticCurveTo(-s * 0.05, -s * 0.14, s * 0.35, -s * 0.07); g.quadraticCurveTo(-s * 0.05, -s * 0.03, -s * 0.55, s * 0.0); g.fill();   // 날개
  g.fillStyle = "#e8f0c8"; g.beginPath(); g.ellipse(s * 0.6, -s * 0.05, s * 0.05, s * 0.035, 0, 0, Math.PI * 2); g.fill();
  g.fillStyle = "#1b1b1b"; g.beginPath(); g.arc(s * 0.61, -s * 0.05, s * 0.02, 0, Math.PI * 2); g.fill();
  g.strokeStyle = "#4b6a2a"; g.lineWidth = lw * 0.7; g.beginPath(); g.moveTo(s * 0.78, -s * 0.03); g.lineTo(s * 0.98, -s * 0.12); g.stroke();   // 더듬이
  g.restore();
}

// 부추 한 포기 (567장): 가늘고 납작한 잎 다발, 끝이 살짝 휜다
function drawChives(g, x, y, s, lw, grow, t = 0) {
  g.save(); g.lineCap = "round";
  for (let i = -3; i <= 3; i++) {
    const sw = Math.sin(t * 1.3 + i) * 0.04 * s, tx = x + i * 0.09 * s + sw + i * 0.05 * s, ty = y - s * (0.75 + (3 - Math.abs(i)) * 0.06) * grow;
    g.strokeStyle = "#2f5a22"; g.lineWidth = lw * 2.6; g.beginPath(); g.moveTo(x + i * 0.03 * s, y); g.quadraticCurveTo(x + i * 0.05 * s, (y + ty) / 2, tx, ty); g.stroke();
    g.strokeStyle = i % 2 ? "#5f9a3c" : "#73ad46"; g.lineWidth = lw * 1.6; g.beginPath(); g.moveTo(x + i * 0.03 * s, y); g.quadraticCurveTo(x + i * 0.05 * s, (y + ty) / 2, tx, ty); g.stroke();
  }
  g.restore();
}
