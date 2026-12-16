"use strict";
// ── 땅 그리기 ──────────────────────────────────────
// 땅은 위에서 내려다본 그림. 32m 조각을 미리 그려 두고 다시 쓴다.
// 강은 서버와 같은 식(riverX, riverW)으로 또렷한 카툰 물가를 그린다.
const CHUNK = 32;
const chunkCache = new Map();
function cellAt(x, y) {
  const gx = Math.floor(x / S.cell), gy = Math.floor(y / S.cell);
  if (gx < 0 || gy < 0 || gx >= S.GN || gy >= S.GN) return 5;
  return S.grid[gy * S.GN + gx];
}

function getChunk(cx, cy) {
  const key = cx + "," + cy + "," + S.scale;
  let c = chunkCache.get(key);
  if (c) return c;
  if (chunkCache.size > 90) chunkCache.delete(chunkCache.keys().next().value);
  const px = Math.ceil(CHUNK * S.scale);
  c = document.createElement("canvas"); c.width = c.height = px;
  const g = c.getContext("2d");
  const sc = S.scale, cs = S.cell * sc;
  const x0 = cx * CHUNK, y0 = cy * CHUNK;
  const T = THEME.ground, N = THEME.groundNoise;

  // 1) 바탕 색: 칸마다 칠하고 부드럽게 섞는다 (물칸은 강변 모래색으로 칠하고 강은 나중에 그린다)
  const tmp = document.createElement("canvas"); tmp.width = tmp.height = px + cs * 4;
  const tg = tmp.getContext("2d");
  for (let gy = -2; gy < CHUNK / S.cell + 2; gy++) {
    for (let gx = -2; gx < CHUNK / S.cell + 2; gx++) {
      const wx = x0 + gx * S.cell, wy = y0 + gy * S.cell;
      let t = cellAt(wx + 0.5, wy + 0.5);
      if (t === 0) t = 1;
      const col = T[t];
      const j = (hash(wx * 3, wy * 7) - 0.5) * N * 0.6;
      const big = (hash(Math.floor(wx / 10), Math.floor(wy / 10)) - 0.5) * N;
      tg.fillStyle = `rgb(${col[0] + j + big | 0},${col[1] + j + big | 0},${col[2] + (j + big) * 0.5 | 0})`;
      tg.fillRect((gx + 2) * cs, (gy + 2) * cs, cs + 1, cs + 1);
    }
  }
  if ("filter" in g) g.filter = `blur(${Math.max(2, sc * 0.55)}px)`;
  g.drawImage(tmp, -cs * 2, -cs * 2);
  g.filter = "none";

  // 1.5) 붓 자국: 물감이 고이고 번진 자리, 숲 바닥의 연필 빗금 (손으로 칠한 맛)
  for (let i = 0; i < CHUNK * CHUNK / 14; i++) {
    const wx = x0 + hash(i * 3 + 1, cx * 613 + cy * 7) * CHUNK, wy = y0 + hash(i * 5 + 2, cy * 619 + cx * 3) * CHUNK;
    const t = cellAt(wx, wy), h = hash(i, 77);
    const sx = (wx - x0) * sc, sy = (wy - y0) * sc;
    if (t === 4 || t === 2) {
      const r = sc * (0.5 + h * 1.0);
      g.fillStyle = h < 0.6 ? (t === 4 ? "rgba(70,120,40,0.10)" : "rgba(20,40,16,0.13)") : (t === 4 ? "rgba(214,236,140,0.07)" : "rgba(120,150,70,0.07)");
      g.beginPath(); g.ellipse(sx, sy, r, r * (0.45 + hash(i, 78) * 0.3), hash(i, 79) * 3, 0, TAU); g.fill();
      if (t === 2 && h > 0.55) { // 빗금
        g.strokeStyle = "rgba(24,36,16,0.22)"; g.lineWidth = Math.max(0.8, sc * 0.045); g.lineCap = "round";
        g.beginPath();
        for (let k = 0; k < 4; k++) { const ox = k * sc * 0.22; g.moveTo(sx + ox - sc * 0.3, sy + sc * 0.3); g.lineTo(sx + ox + sc * 0.25, sy - sc * 0.3); }
        g.stroke();
      }
    } else if (t === 1 && h > 0.6) {
      g.fillStyle = "rgba(160,130,90,0.16)"; const r = sc * (0.5 + h); g.beginPath(); g.ellipse(sx, sy, r, r * 0.5, h * 3, 0, TAU); g.fill();
    }
  }

  // 2) 무늬: 풀 포기, 꽃, 자갈, 낙엽, 바위 금
  const lw = Math.max(1, sc * 0.07);
  for (let i = 0; i < CHUNK * CHUNK / 2.2; i++) {
    const wx = x0 + hash(i, cx * 977 + cy) * CHUNK, wy = y0 + hash(i * 7, cy * 991 + cx) * CHUNK;
    const t = cellAt(wx, wy);
    const sx = (wx - x0) * sc, sy = (wy - y0) * sc;
    const h = hash(i, 13);
    if (t === 4 || t === 2) {
      // 풀 포기: 세 갈래 V
      g.strokeStyle = t === 4 ? (h < 0.5 ? "rgba(92,140,52,0.85)" : "rgba(176,210,104,0.8)") : "rgba(40,70,32,0.7)";
      g.lineWidth = lw; g.lineCap = "round";
      const s = sc * (0.22 + h * 0.18);
      g.beginPath();
      g.moveTo(sx - s * 0.5, sy - s); g.lineTo(sx, sy);
      g.lineTo(sx + s * 0.1, sy - s * 1.2); g.moveTo(sx, sy); g.lineTo(sx + s * 0.55, sy - s * 0.9);
      g.stroke();
      if (t === 4 && h > 0.93) { // 들꽃
        g.fillStyle = h > 0.965 ? "#fff3d6" : "#ffd25a";
        for (let k = 0; k < 4; k++) { g.beginPath(); g.arc(sx + Math.cos(k * 1.57) * sc * 0.09, sy - s - Math.sin(k * 1.57) * sc * 0.09, sc * 0.07, 0, TAU); g.fill(); }
        g.fillStyle = "#e0703a"; g.beginPath(); g.arc(sx, sy - s, sc * 0.05, 0, TAU); g.fill();
      } else if (t === 2 && h > 0.9) { // 낙엽
        g.fillStyle = h > 0.95 ? "rgba(196,128,52,0.8)" : "rgba(150,96,40,0.75)";
        g.beginPath(); g.ellipse(sx, sy, sc * 0.14, sc * 0.07, h * 6, 0, TAU); g.fill();
      }
    } else if (t === 1 || t === 0) {
      // 자갈: 작은 둥근 돌, 아래쪽에 그늘
      if (h < 0.55) continue;
      const r = sc * (0.06 + h * 0.1);
      g.fillStyle = "rgba(120,100,72,0.55)"; g.beginPath(); g.ellipse(sx, sy + r * 0.3, r * 1.1, r * 0.8, 0, 0, TAU); g.fill();
      g.fillStyle = h > 0.8 ? "#e9dcc0" : "#c9b48a"; g.beginPath(); g.ellipse(sx, sy, r, r * 0.75, 0, 0, TAU); g.fill();
    } else if (t === 3) {
      if (h < 0.6) continue;
      g.strokeStyle = "rgba(90,84,72,0.5)"; g.lineWidth = lw;
      g.beginPath(); g.moveTo(sx, sy); g.lineTo(sx + sc * 0.4, sy + sc * 0.1); g.lineTo(sx + sc * 0.6, sy - sc * 0.2); g.stroke();
    } else if (t === 5) {
      g.fillStyle = h < 0.5 ? "rgba(60,44,32,0.45)" : "rgba(150,124,96,0.35)";
      g.beginPath(); g.ellipse(sx, sy, sc * (0.3 + h * 0.4), sc * 0.18, 0, 0, TAU); g.fill();
    }
  }

  // 2.5) 손그림 꾸밈 (js/art/atlas.js, 그림 파일이 있을 때만)
  if (typeof artDecor === "function") artDecor(g, x0, y0, cx, cy, sc, CHUNK);

  // 3) 강: 젖은 모래 → 얕은 물 → 깊은 물 → 물가 거품선
  if (x0 < 760 && x0 + CHUNK > 440 && y0 < S.GN * S.cell - 20 && y0 + CHUNK > 20) {
    const ys = []; for (let y = y0 - 2; y <= y0 + CHUNK + 2; y += 0.5) ys.push(y);
    const band = (off, fill) => {
      const o = typeof off === "function" ? off : () => off;
      g.beginPath();
      ys.forEach((y, i) => { const x = riverX(y) - riverW(y) / 2 - o(y); i ? g.lineTo((x - x0) * sc, (y - y0) * sc) : g.moveTo((x - x0) * sc, (y - y0) * sc); });
      for (let i = ys.length - 1; i >= 0; i--) { const y = ys[i]; g.lineTo((riverX(y) + riverW(y) / 2 + o(y) - x0) * sc, (y - y0) * sc); }
      g.closePath(); g.fillStyle = fill; g.fill();
    };
    band(1.4, "rgba(150,122,84,0.45)");
    band(0, THEME.water.shore);
    band(-2.2, "#6fb4c4");
    band((y) => -riverW(y) * 0.28, THEME.water.deep);
    g.strokeStyle = THEME.water.foam; g.lineWidth = Math.max(1.5, sc * 0.12); g.lineJoin = "round";
    for (const side of [-1, 1]) {
      g.beginPath();
      ys.forEach((y, i) => { const x = riverX(y) + side * (riverW(y) / 2 - 0.25); i ? g.lineTo((x - x0) * sc, (y - y0) * sc) : g.moveTo((x - x0) * sc, (y - y0) * sc); });
      g.stroke();
    }
  }
  chunkCache.set(key, c);
  return c;
}

// 겨울: 강이 언다. 물결 대신 얼음판과 금 간 자국을 그린다 (눈 덮개 위에)
function drawRiverIce(top, vh, toX, toY, sc) {
  const ys = []; for (let y = Math.floor(top) - 2; y <= top + vh + 2; y += 1) ys.push(y);
  ctx.beginPath();
  ys.forEach((y, i) => { const x = riverX(y) - riverW(y) / 2 + 0.3; i ? ctx.lineTo(toX(x), toY(y)) : ctx.moveTo(toX(x), toY(y)); });
  for (let i = ys.length - 1; i >= 0; i--) { const y = ys[i]; ctx.lineTo(toX(riverX(y) + riverW(y) / 2 - 0.3), toY(y)); }
  ctx.closePath(); ctx.fillStyle = "rgba(190,222,240,0.55)"; ctx.fill();
  ctx.strokeStyle = "rgba(255,255,255,0.75)"; ctx.lineWidth = Math.max(1, sc * 0.06); ctx.lineCap = "round"; ctx.beginPath();
  for (let y = Math.floor(top / 6) * 6; y < top + vh; y += 6) {   // 얼음의 금: 자리마다 같은 모양
    const rx = riverX(y), rw = riverW(y), h = hash(7, y);
    const x0 = rx + (h - 0.5) * rw * 0.7, y0 = y + h * 3;
    ctx.moveTo(toX(x0), toY(y0)); ctx.lineTo(toX(x0 + 1.6 + h), toY(y0 + 0.8)); ctx.lineTo(toX(x0 + 2.4), toY(y0 + 0.2 + h));
    ctx.moveTo(toX(x0 + 1.6 + h), toY(y0 + 0.8)); ctx.lineTo(toX(x0 + 1.2), toY(y0 + 2));
  }
  ctx.stroke();
}
// 강물 위에 흐르는 물결 (매 프레임)
function drawRiverRipples(top, vh, toX, toY, sc, now) {
  ctx.strokeStyle = THEME.water.ripple; ctx.lineWidth = Math.max(1.2, sc * 0.09); ctx.lineCap = "round";
  const tt = now / 1000;
  ctx.beginPath();
  for (let y = Math.floor(top / 2.5) * 2.5; y < top + vh; y += 2.5) {
    const rx = riverX(y), rw = riverW(y);
    for (let k = -2; k <= 2; k++) {
      const ox = k * rw / 6 + Math.sin(y * 0.7 + k) * 1.2;
      const yy = y + ((tt * 1.4 + hash(k, y) * 3) % 2.5);
      const x = toX(rx + ox), yS = toY(yy), w = sc * 0.6;
      ctx.moveTo(x - w, yS); ctx.quadraticCurveTo(x, yS - sc * 0.25, x + w, yS);
    }
  }
  ctx.stroke();
}
