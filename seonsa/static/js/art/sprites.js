"use strict";
// ── 물건과 식물 (카툰, 서 있는 3/4 시점, 발밑 기준) ─────────

// 나무: 미리 그려 둔 4가지 모양을 크기만 바꿔 쓴다 (0~2 활엽수, 3 소나무)
// 손그림 느낌: 뿌리가 퍼진 줄기와 나무껍질 결, 잎 덩어리마다 비늘 같은 잎 붓질, 아래쪽 그늘 빗금
function treeSprite(v, fall) {   // fall: 가을 단풍 (185장)
  const R = 1.55 + v * 0.22;
  return cachedSprite("tree" + v + (fall === "g" ? "g" : fall ? "f" : ""), R * 2 + 1.4, R * 2 + 4.6, R + 0.7, R * 2 + 3.9, (g, u) => {
    const lw = lineW(u), rnd = (i, k) => hash(i * 31 + v * 7, k);
    groundShadow(g, u * 0.2, 0, u * R * 0.9, u * R * 0.36);
    // 줄기와 뿌리
    const trunkTop = v === 3 ? -u * 3.6 : -u * 2.4;
    inked(g, THEME.trunk, lw, (c) => {
      c.moveTo(-u * 0.5, u * 0.02); c.quadraticCurveTo(-u * 0.26, -u * 0.1, -u * 0.22, -u * 0.6);
      c.lineTo(-u * 0.17, trunkTop); c.lineTo(u * 0.17, trunkTop); c.lineTo(u * 0.24, -u * 0.6);
      c.quadraticCurveTo(u * 0.28, -u * 0.1, u * 0.55, u * 0.04); c.quadraticCurveTo(u * 0.15, u * 0.0, u * 0.05, u * 0.1);
      c.quadraticCurveTo(-u * 0.1, u * 0.0, -u * 0.5, u * 0.02);
    });
    g.strokeStyle = shade(THEME.trunk, -0.35); g.lineWidth = lw * 0.55; g.lineCap = "round";
    g.beginPath();
    for (let i = 0; i < 4; i++) { const x0 = (-0.1 + i * 0.07) * u; g.moveTo(x0, -u * (0.25 + rnd(i, 1) * 0.3)); g.quadraticCurveTo(x0 + u * 0.05, trunkTop * 0.55, x0 - u * 0.02, trunkTop * (0.75 + rnd(i, 2) * 0.2)); }
    g.stroke();
    g.fillStyle = shade(THEME.trunk, -0.4); g.beginPath(); g.ellipse(u * 0.04, trunkTop * 0.45, u * 0.06, u * 0.1, 0, 0, TAU); g.fill(); // 옹이
    if (v === 3) { pineCrown(g, u, lw, R, trunkTop); return; }
    const cy = -u * (2.4 + R * 0.75);
    // 잎 덩어리: 나무마다 조금씩 다른 모양
    const lobes = [[0, 0, 1]];
    const n = 6 + v;
    for (let i = 0; i < n; i++) { const a = -Math.PI * 0.05 + (i / n) * TAU, d = 0.5 + rnd(i, 3) * 0.12; lobes.push([Math.cos(a) * d, Math.sin(a) * d * 0.72, 0.5 + rnd(i, 4) * 0.22]); }
    const L = fall === "g" ? "#f2c42e" : fall ? ["#c8452e", "#dca23a", "#d6702a"][v % 3] : THEME.leaf[v % 3], LD = shade(L, -0.28);
    const crown = (c, k = 0.72, dy = 0) => { for (const [lx, ly, r] of lobes) { c.moveTo(lx * u * R + r * u * R * k, cy + ly * u * R + dy); c.arc(lx * u * R, cy + ly * u * R + dy, r * u * R * k, 0, TAU); } };
    // 안쪽 가지 (잎 사이로 보이는)
    g.beginPath(); crown(g); g.strokeStyle = THEME.ink; g.lineWidth = lw * 2; g.stroke();
    g.fillStyle = LD; g.fill();
    g.save(); g.beginPath(); crown(g); g.clip();
    g.strokeStyle = shade(THEME.trunk, -0.2); g.lineWidth = lw * 1.1;
    g.beginPath(); g.moveTo(0, trunkTop); g.quadraticCurveTo(-u * 0.2, cy + u * R * 0.3, -u * R * 0.45, cy + u * R * 0.05); g.moveTo(0, trunkTop); g.quadraticCurveTo(u * 0.25, cy + u * R * 0.35, u * R * 0.5, cy + u * R * 0.12); g.stroke();
    // 밝은 위쪽 덩어리
    g.fillStyle = L; g.beginPath(); crown(g, 0.6, -u * 0.18); g.fill();
    // 잎 붓질: 작은 반달 비늘을 덩어리 위에 촘촘히
    const leafN = Math.round(70 + R * 20);
    for (let i = 0; i < leafN; i++) {
      const [lx, ly, r] = lobes[i % lobes.length];
      const a = rnd(i, 5) * TAU, d = Math.sqrt(rnd(i, 6)) * r * R * 0.62;
      const x = lx * u * R + Math.cos(a) * d * u, y = cy + ly * u * R + Math.sin(a) * d * u * 0.85;
      const up = y < cy + ly * u * R - u * 0.1;
      g.strokeStyle = up ? shade(L, 0.28) : shade(L, -0.42); g.globalAlpha = up ? 0.85 : 0.6;
      g.lineWidth = Math.max(1, u * 0.055);
      const s = u * (0.13 + rnd(i, 7) * 0.08);
      g.beginPath(); g.arc(x, y, s, Math.PI * 0.15, Math.PI * 0.85); g.stroke();
    }
    g.globalAlpha = 1;
    // 아래쪽 그늘 빗금
    g.strokeStyle = "rgba(20,32,12,0.35)"; g.lineWidth = Math.max(1, u * 0.04);
    g.beginPath();
    for (let i = 0; i < 26; i++) { const x = (-R + (i / 25) * R * 2) * u, y = cy + u * R * (0.25 + rnd(i, 8) * 0.25); g.moveTo(x, y + u * 0.3); g.lineTo(x + u * 0.28, y - u * 0.05); }
    g.stroke();
    g.restore();
    // 반짝이는 잎 끝 몇 개
    g.fillStyle = fall === "g" ? "#fff0a0" : fall ? "#f6c76a" : THEME.leafLight;
    for (let i = 0; i < 5; i++) { const [lx, ly, r] = lobes[1 + i % (lobes.length - 1)]; g.beginPath(); g.ellipse(lx * u * R - r * u * R * 0.15, cy + ly * u * R - r * u * R * 0.42, u * 0.16, u * 0.08, -0.5, 0, TAU); g.fill(); }
  });
}
// 소나무: 층층이 쌓인 바늘잎 삼각형
function pineCrown(g, u, lw, R, trunkTop) {
  const tiers = 4, base = trunkTop + u * 0.9, top = trunkTop - u * R * 1.9;
  for (let t = 0; t < tiers; t++) {
    const k = t / tiers, y0 = lerp(base, top + u * 0.6, k), w = u * R * (1.0 - k * 0.62), hgt = u * R * 0.95;
    const L = THEME.leaf[0], LD = shade(L, -0.3);
    const path = (c) => {
      c.moveTo(-w, y0); for (let i = 1; i <= 6; i++) c.lineTo(-w + (2 * w * i) / 6, y0 + (i % 2 ? u * 0.18 : 0));
      c.lineTo(0, y0 - hgt); c.closePath();
    };
    inked(g, LD, lw, path);
    g.save(); g.beginPath(); path(g); g.clip();
    g.fillStyle = L; g.beginPath(); g.moveTo(0, y0 - hgt); g.lineTo(-w * 0.9, y0); g.lineTo(-w * 0.1, y0); g.closePath(); g.fill();
    g.strokeStyle = shade(L, 0.25); g.lineWidth = Math.max(1, u * 0.05); g.globalAlpha = 0.8;
    g.beginPath(); for (let i = 0; i < 14; i++) { const x = -w + (i / 13) * w * 2, y = y0 - hgt * 0.2 - hash(i, t) * hgt * 0.5; g.moveTo(x, y); g.lineTo(x + (x < 0 ? -1 : 1) * u * 0.18, y + u * 0.2); } g.stroke();
    g.globalAlpha = 1; g.restore();
  }
}
function drawGinkgoCarpet(r, x, y, u) {   // 은행나무 밑: 부채꼴 노란 잎이 깔리고, 말랑한 열매가 몇 알
  const g = ctx;
  g.fillStyle = "rgba(242,196,46,0.55)"; g.beginPath(); g.ellipse(x + u * 0.2, y + u * 0.15, u * 2.0, u * 0.7, 0, 0, TAU); g.fill();
  for (let i = 0; i < 22; i++) { const a = hash(r.id, 50 + i) * TAU, d = Math.sqrt(hash(r.id, 80 + i)), lx = x + u * 0.2 + Math.cos(a) * d * u * 2.1, ly = y + u * 0.15 + Math.sin(a) * d * u * 0.72, rot = hash(r.id, 110 + i) * TAU;
    g.fillStyle = i % 3 ? "#f5cf3c" : "#e6ac24"; g.beginPath(); g.moveTo(lx, ly); g.arc(lx, ly, u * 0.16, rot, rot + 1.6); g.closePath(); g.fill(); }
  if (r.amt > 0) for (let i = 0; i < 5; i++) { const fx = x + u * (-0.9 + hash(r.id, 140 + i) * 2.0), fy = y + u * (0.05 + hash(r.id, 150 + i) * 0.45);
    inked(g, "#e0a93a", lineW(u) * 0.5, (c) => c.arc(fx, fy, u * 0.09, 0, TAU)); }
}

function drawRime(r, x, y, u, v) {   // 598장 상고대: 잎 덩어리 위로 하얀 얼음꽃이 소복이 (위쪽일수록 촘촘), 가는 바늘 결정과 반짝임
  const R = 1.55 + v * 0.22, pine = v === 3, cy = y - u * (pine ? 3.4 : 2.4 + R * 0.75), rx = u * (pine ? 1.5 : R * 1.05), ry = u * (pine ? 2.0 : R * 0.85), now = performance.now();
  ctx.save();
  for (let i = 0; i < 170; i++) {
    const a = hash(r.id, 400 + i) * TAU, d = Math.sqrt(hash(r.id, 520 + i)), px = x + Math.cos(a) * d * rx * (pine ? 1 - (Math.sin(a) * -0.5 + 0.5) * 0.45 : 1), py = cy + Math.sin(a) * d * ry;
    const up = (cy + ry - py) / (2 * ry); if (hash(r.id, 640 + i) > 0.35 + up * 0.75) continue;
    ctx.fillStyle = `rgba(250,253,255,${0.7 + hash(r.id, 760 + i) * 0.3})`; ctx.beginPath(); ctx.ellipse(px, py, u * (0.08 + hash(r.id, 880 + i) * 0.08), u * 0.06, 0, 0, TAU); ctx.fill();
  }
  ctx.strokeStyle = "rgba(255,255,255,0.95)"; ctx.lineWidth = Math.max(1, u * 0.03); ctx.lineCap = "round";
  for (let i = 0; i < 18; i++) { const a = hash(r.id, 1000 + i) * TAU, d = Math.sqrt(hash(r.id, 1030 + i)) * 0.95, px = x + Math.cos(a) * d * rx, py = cy + Math.sin(a) * d * ry, s = u * 0.1; ctx.beginPath(); ctx.moveTo(px - s, py); ctx.lineTo(px + s, py); ctx.moveTo(px, py - s); ctx.lineTo(px, py + s); ctx.moveTo(px - s * 0.7, py - s * 0.7); ctx.lineTo(px + s * 0.7, py + s * 0.7); ctx.stroke(); }
  for (let i = 0; i < 6; i++) { const tw = Math.sin(now / 300 + i * 1.9 + r.id); if (tw < 0.6) continue; const a = hash(r.id, 460 + i) * TAU, d = hash(r.id, 470 + i) * 0.8, px = x + Math.cos(a) * d * rx, py = cy + Math.sin(a) * d * ry; ctx.fillStyle = `rgba(255,255,255,${(tw - 0.6) * 2.5})`; ctx.beginPath(); ctx.moveTo(px, py - u * 0.22); ctx.lineTo(px + u * 0.05, py); ctx.lineTo(px, py + u * 0.22); ctx.lineTo(px - u * 0.05, py); ctx.fill(); ctx.beginPath(); ctx.moveTo(px - u * 0.22, py); ctx.lineTo(px, py + u * 0.05); ctx.lineTo(px + u * 0.22, py); ctx.lineTo(px, py - u * 0.05); ctx.fill(); }
  ctx.restore();
}
function drawTree(r, x, y, sc, behind) {
  if (!onScreen(x, y, 120)) return;
  const v = Math.floor(hash(r.id, 3) * 4);
  const fall = v !== 3 && S.wx && S.wx.season === "가을", gold = fall && isEunhaeng(r);
  if (gold && !behind) drawGinkgoCarpet(r, x, y, sc);   // 은행나무 (207장): 밑에 노란 잎 융단과 열매
  if (isDeadTree(r)) { drawDeadTree(r, x, y, sc, behind); return; }   // 고사목 (299장)
  if (S.me && S.me.mae && S.me.mae[0] === r.id) { ctx.save(); if (behind) ctx.globalAlpha = 0.45; drawPlumTree(r, x, y, sc * 1.25, S.me.mae[7]); ctx.restore(); return; }   // 매화 (622장): 꽃 필 땐 늙은 매화나무로 그린다
  blit(treeSprite(v, gold ? "g" : fall), x, y, behind ? 0.42 : 1);
  if (fall && !behind) drawFallingLeaves(r, x, y, sc, v);   // 단풍잎이 팔랑팔랑 (185장)
  if (!behind && S.wx && S.wx.rime) drawRime(r, x, y, sc, v);   // 상고대 (598장)
  if (v === 3 && !behind && S.wx && (S.wx.season === "가을" || S.wx.season === "겨울") && r.amt > 0) drawPineCones(r, x, y, sc);   // 솔방울 (156장)
  if (v === 1 && !behind && S.wx && S.wx.season === "가을" && r.amt > 0) drawChestnutBurrs(r, x, y, sc);   // 밤송이 (163장)
  if (!behind && Math.floor(hash(r.id, 7) * 5) === 2) drawChikVine(r, x, y, sc, v);   // 칡넝쿨 (167장)
  if (!behind && Math.floor(hash(r.id, 13) * 7) === 3 && Math.floor(hash(r.id, 7) * 5) !== 2) drawBamboo(r, x, y, sc);   // 대숲 (172장)
  if (!behind && S.wx && S.wx.season === "여름" && isMaemiTree(r)) drawCicada(r, x, y, sc);   // 매미 (180장)
  if (!behind && waspActive(r)) drawWaspNest(r, x, y, sc, performance.now());   // 말벌집 (204장)
  if (!behind && isDarae(r)) drawDaraeVine(r, x, y, sc);   // 다래·머루 덩굴 (218장)
  if (!behind && isOt(r)) drawOtScore(r, x, y, sc);   // 옻나무 칼금 (225장)
  if (!behind && isWillow(r)) drawWillow(r, x, y, sc);   // 물가 버드나무 (265장)
  if (!behind && isDaechu(r)) drawDaechu(r, x, y, sc);   // 대추나무 (237장)
  if (!behind && isPeach(r) && r.amt > 0) drawPeachTree(r, x, y, sc);   // 복숭아나무 (615장)
  if (!behind && S.wx && S.wx.season === "가을" && isGamTree(r)) drawPersimmons(r, x, y, sc);   // 감나무 (625장)
  if (!behind && S.wx && S.wx.season !== "겨울" && r.amt > 0 && isEureum(r)) drawAkebia(r, x, y, sc);   // 으름 (627장)
  if (!behind && r.amt > 0 && isHds(r)) drawSquirrelHole(r, x, y, sc);   // 하늘다람쥐 구멍 (635장)
  if (v === 3 && !behind && S.wx && S.wx.xmasTrees && S.wx.xmasTrees.length) { const t = S.wx.xmasTrees.find((q) => q[0] === r.id); if (t) drawXmasTree(r, x, y, sc, t[3]); }   // 성탄 트리 (448장)
  if (dist(r.x, r.y, S.pos.x, S.pos.y) < 3 && r.amt > 0) { // 주울 수 있는 가지
    ctx.strokeStyle = THEME.ink; ctx.lineCap = "round";
    for (let i = 0; i < r.amt; i++) {
      const a = i * 1.7 + v, bx = x + Math.cos(a) * sc * 0.9, by = y + Math.sin(a) * sc * 0.35 + sc * 0.2;
      ctx.lineWidth = sc * 0.14 + 2; ctx.strokeStyle = THEME.ink; ctx.beginPath(); ctx.moveTo(bx - sc * 0.35, by); ctx.lineTo(bx + sc * 0.35, by - sc * 0.08); ctx.stroke();
      ctx.lineWidth = sc * 0.14; ctx.strokeStyle = "#a57a4a"; ctx.stroke();
    }
  }
}

function drawRes(r, x, y, sc, now) {
  if (!onScreen(x, y)) return;
  const empty = r.amt <= 0, h = hash(r.id, 7), u = sc, lw = lineW(sc), g = ctx;
  if (r.kind === "bush") {
    const s = cachedSprite("bush" + (h * 3 | 0), 2.4, 2.0, 1.2, 1.7, (c, uu) => {
      const l = lineW(uu);
      groundShadow(c, 0, 0, uu * 0.95, uu * 0.3);
      c.beginPath(); for (const [bx, by, br] of [[-0.45, -0.45, 0.48], [0.45, -0.45, 0.48], [0, -0.8, 0.55]]) { c.moveTo(bx * uu + br * uu, by * uu); c.arc(bx * uu, by * uu, br * uu, 0, TAU); }
      c.strokeStyle = THEME.ink; c.lineWidth = l * 2; c.stroke(); c.fillStyle = THEME.leaf[1]; c.fill();
      c.fillStyle = THEME.leafLight; c.globalAlpha = 0.7; c.beginPath(); c.ellipse(-uu * 0.15, -uu * 1.05, uu * 0.25, uu * 0.12, -0.3, 0, TAU); c.fill(); c.globalAlpha = 1;
    });
    blit(s, x, y, empty ? 0.65 : 1);
    if (S.wx && S.wx.season === "봄" && Math.floor(hash(r.id, 17) * 3) === 1) for (let i = 0; i < 13; i++) {   // 진달래 덤불 (177장): 봄이면 분홍 꽃이 다닥다닥
      const fx = x + (hash(r.id, 30 + i) - 0.5) * u * 1.7, fy = y - u * (0.3 + hash(r.id, 50 + i) * 0.95) - Math.max(0, 0.5 - Math.abs(hash(r.id, 30 + i) - 0.5)) * u * 0.5, fs = u * 0.11;
      g.fillStyle = i % 3 ? "#e86fa8" : "#f29cc4"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.45;
      for (let k = 0; k < 5; k++) { const a = k * TAU / 5 + i; g.beginPath(); g.ellipse(fx + Math.cos(a) * fs, fy + Math.sin(a) * fs * 0.8, fs * 0.75, fs * 0.55, a, 0, TAU); g.fill(); g.stroke(); }
      g.fillStyle = "#b8336f"; g.beginPath(); g.arc(fx, fy, fs * 0.35, 0, TAU); g.fill();
    }
    if (isDurup(r)) {   // 두릅나무 (621장): 가시 돋친 회갈색 줄기가 덤불 위로 삐죽. 봄엔 가지 끝마다 붓끝 같은 새순
      const picked = S.me && S.me.drp && S.me.drp.some((q) => q[0] === r.id && q[3]), spring = S.wx && S.wx.season === "봄";
      for (let i = 0; i < 5; i++) {
        const bx = x + (i - 2) * u * 0.38 + (hash(r.id, 300 + i) - 0.5) * u * 0.15, top = y - u * (1.35 + hash(r.id, 310 + i) * 0.5), lean = (i - 2) * u * 0.12;
        g.strokeStyle = THEME.ink; g.lineWidth = lw * 1.9; g.lineCap = "round"; g.beginPath(); g.moveTo(bx, y - u * 0.5); g.lineTo(bx + lean, top); g.stroke();
        g.strokeStyle = "#8a7766"; g.lineWidth = lw * 1.1; g.stroke();
        g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.5;
        for (let k = 1; k < 4; k++) { const f = k / 4, sx = bx + lean * f, sy = y - u * 0.5 + (top - y + u * 0.5) * f, sd = k % 2 ? 1 : -1; g.beginPath(); g.moveTo(sx, sy); g.lineTo(sx + sd * u * 0.1, sy - u * 0.04); g.stroke(); }   // 가시
        if (spring && !picked) {
          const tx = bx + lean, ty = top, q = u * 1.7, sw = Math.sin(performance.now() / 1100 + i) * q * 0.02;
          g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.6;
          g.fillStyle = "#a0523e"; g.beginPath(); g.ellipse(tx, ty + q * 0.02, q * 0.08, q * 0.1, 0, 0, TAU); g.fill(); g.stroke();   // 불그스름한 턱잎
          g.fillStyle = i % 2 ? "#79b33a" : "#8cc447"; g.beginPath(); g.moveTo(tx - q * 0.12, ty); g.quadraticCurveTo(tx - q * 0.11 + sw, ty - q * 0.3, tx + sw, ty - q * 0.42); g.quadraticCurveTo(tx + q * 0.11 + sw, ty - q * 0.3, tx + q * 0.12, ty); g.closePath(); g.fill(); g.stroke();
          g.strokeStyle = "#5a8a2a"; g.lineWidth = lw * 0.5; for (const sd of [-1, 1]) { g.beginPath(); g.moveTo(tx, ty - q * 0.05); g.quadraticCurveTo(tx + sd * q * 0.07, ty - q * 0.2, tx + sw + sd * q * 0.02, ty - q * 0.36); g.stroke(); }   // 겹친 잎 결
          g.strokeStyle = "rgba(255,255,230,0.6)"; g.lineWidth = lw * 0.4; g.beginPath(); g.moveTo(tx - q * 0.03, ty - q * 0.08); g.lineTo(tx - q * 0.02 + sw, ty - q * 0.3); g.stroke();
        } else if (spring && picked) { g.fillStyle = "#c9b48a"; g.beginPath(); g.arc(bx + lean, top, u * 0.05, 0, TAU); g.fill(); }   // 딴 자리
      }
    }
    if (S.wx && S.wx.season === "가을" && isGaeam(r) && !empty) for (let i = 0; i < 7; i++) {   // 개암나무 (231장): 가을이면 잎자루에 싸인 동그란 갈색 개암
      const fx = x + (hash(r.id, 210 + i) - 0.5) * u * 1.7, fy = y - u * (0.35 + hash(r.id, 230 + i) * 0.9), fs = u * 0.1;
      g.fillStyle = "#8fa04a"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.4; g.beginPath(); g.moveTo(fx - fs * 1.2, fy - fs * 0.3); g.quadraticCurveTo(fx, fy - fs * 2.2, fx + fs * 1.2, fy - fs * 0.3); g.closePath(); g.fill(); g.stroke();
      g.fillStyle = "#9a6a34"; g.beginPath(); g.arc(fx, fy, fs, 0, TAU); g.fill(); g.stroke(); g.fillStyle = "rgba(255,230,190,0.5)"; g.beginPath(); g.arc(fx - fs * 0.35, fy - fs * 0.35, fs * 0.3, 0, TAU); g.fill();
    }
    if (S.wx && S.wx.season === "가을" && isGukhwa(r)) for (let i = 0; i < 8; i++) {   // 들국화 덤불 (208장): 가을이면 노란 국화가 송이송이
      const fx = x + (hash(r.id, 160 + i) - 0.5) * u * 1.8, fy = y - u * (0.25 + hash(r.id, 180 + i) * 0.95), fs = u * 0.17;
      g.fillStyle = i % 3 ? "#f2c230" : "#f7d860"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.4;
      for (let k = 0; k < 8; k++) { const a = k * TAU / 8 + i * 0.4; g.beginPath(); g.ellipse(fx + Math.cos(a) * fs * 0.62, fy + Math.sin(a) * fs * 0.5, fs * 0.48, fs * 0.26, a, 0, TAU); g.fill(); g.stroke(); }
      g.fillStyle = "#c98a1c"; g.beginPath(); g.arc(fx, fy, fs * 0.32, 0, TAU); g.fill();
    }
    if (S.wx && S.wx.ddalgi && Math.floor(hash(r.id, 31) * 4) === 3) {   // 산딸기 덤불 (199장): 여름 첫머리 가시 줄기에 빨간 알이 송이송이
      g.strokeStyle = "#8a3a2a"; g.lineWidth = lw * 0.9; g.lineCap = "round";
      for (let i = 0; i < 4; i++) { const a = -2.6 + i * 0.55, sx = x + (i - 1.5) * u * 0.35; g.beginPath(); g.moveTo(sx, y - u * 0.2); g.quadraticCurveTo(sx + Math.cos(a) * u * 0.5, y - u * 1.1, sx + Math.cos(a) * u * 0.85, y - u * 0.9); g.stroke();
        g.lineWidth = lw * 0.5; for (let t = 0.3; t < 0.9; t += 0.2) { const tx = sx + Math.cos(a) * u * 0.85 * t, ty = y - u * (0.2 + 0.85 * Math.sin(t * Math.PI * 0.9)); g.beginPath(); g.moveTo(tx, ty); g.lineTo(tx + u * 0.06, ty - u * 0.07); g.stroke(); } g.lineWidth = lw * 0.9; }
      for (let i = 0; i < 9; i++) { const fx = x + (hash(r.id, 70 + i) - 0.5) * u * 1.8, fy = y - u * (0.35 + hash(r.id, 90 + i) * 0.85), fs = u * 0.075;
        for (const [dx, dy] of [[0, -1], [-0.9, -0.3], [0.9, -0.3], [-0.6, 0.7], [0.6, 0.7], [0, 0]]) { g.fillStyle = dy > 0 ? "#b81e34" : "#e0384e"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.35; g.beginPath(); g.arc(fx + dx * fs, fy + dy * fs, fs, 0, TAU); g.fill(); g.stroke(); }
        g.fillStyle = "rgba(255,255,255,0.8)"; g.beginPath(); g.arc(fx - fs * 0.6, fy - fs * 1.1, fs * 0.4, 0, TAU); g.fill(); }
    }
    for (let i = 0; i < r.amt; i++) {
      const bx = x + Math.cos(i * 2.1 + h * 6) * u * 0.5, by = y - u * 0.65 + Math.sin(i * 2.1 + h * 6) * u * 0.3;
      blob(g, bx, by, u * 0.13, u * 0.13, THEME.berry, lw * 0.7);
      g.fillStyle = "rgba(255,255,255,0.7)"; g.beginPath(); g.arc(bx - u * 0.04, by - u * 0.04, u * 0.035, 0, TAU); g.fill();
    }
  } else if (r.kind === "grass") {
    // 마른풀 다발: 가는 잎이 부채꼴로 퍼지고 끝에 이삭
    groundShadow(g, x, y, u * 0.55, u * 0.15);
    const hgt = empty ? 0.3 : 1.05, blades = empty ? 6 : 13;
    const pts = [];
    for (let i = 0; i < blades; i++) {
      const a = (i - (blades - 1) / 2) / ((blades - 1) / 2) * 0.6, sway = Math.sin(now / 800 + r.id + i * 0.7) * 0.06;
      const len = hgt * (0.7 + 0.3 * hash(r.id, i));
      pts.push([x + a * u * 0.1, x + Math.sin(a + sway) * u * len * 0.8, y - Math.cos(a) * u * len, a + sway, i % 3 === 0]);
    }
    g.lineCap = "round";
    for (const back of [true, false]) {
      g.beginPath();
      for (const [bx, tx, ty, , isBack] of pts) { if (isBack !== back) continue; g.moveTo(bx, y); g.quadraticCurveTo(bx + (tx - bx) * 0.2, y - (y - ty) * 0.6, tx, ty); }
      g.strokeStyle = THEME.inkSoft; g.lineWidth = u * 0.06 + lw * 0.9; g.stroke();
      g.strokeStyle = empty ? "#a8955a" : back ? shade(THEME.dryGrass, -0.18) : THEME.dryGrass; g.lineWidth = u * 0.06; g.stroke();
    }
    if (!empty) for (const [, tx, ty, a] of pts) { g.fillStyle = "#f4dc8e"; g.beginPath(); g.ellipse(tx, ty, u * 0.045, u * 0.11, a, 0, TAU); g.fill(); }
    if (!empty) inked(g, "#a57a4a", lw * 0.6, (c) => rrect(c, x - u * 0.16, y - u * 0.32, u * 0.32, u * 0.1, u * 0.04));
    if (S.wx && S.wx.season === "봄") drawNamulSprouts(g, x, y, u, lw, r.id);   // 봄: 풀 밑에 냉이·달래 (147장)
    if (dorajiOk(r)) for (let i = 0; i < 4; i++) {   // 도라지 (211장): 가는 꽃대 끝에 보랏빛·흰 별꽃, 하나는 풍선 봉오리
      const a = (i - 1.5) * 0.35, fx = x + Math.sin(a) * u * 0.55 + (hash(r.id, 240 + i) - 0.5) * u * 0.2, fy = y - u * (1.15 + hash(r.id, 250 + i) * 0.35), white = Math.floor(hash(r.id, 260) * 3) === 0 ? i % 2 === 0 : i === 3;
      g.strokeStyle = "#5f8f3a"; g.lineWidth = Math.max(1, u * 0.03); g.beginPath(); g.moveTo(x + a * u * 0.2, y - u * 0.2); g.quadraticCurveTo(fx, y - u * 0.7, fx, fy); g.stroke();
      const col = white ? "#f4f2fa" : "#8a64c8", dk = white ? "#c8c0dc" : "#5e3e98";
      if (i === 1) { inked(g, col, lw * 0.5, (c) => c.ellipse(fx, fy, u * 0.13, u * 0.16, 0, 0, TAU)); g.strokeStyle = dk; g.lineWidth = Math.max(1, u * 0.015); g.beginPath(); for (const k of [-1, 0, 1]) { g.moveTo(fx + k * u * 0.04, fy - u * 0.1); g.lineTo(fx + k * u * 0.05, fy + u * 0.1); } g.stroke(); continue; }   // 풍선 봉오리
      g.fillStyle = col; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.4; g.beginPath(); for (let k = 0; k < 5; k++) { const t1 = k * TAU / 5 - Math.PI / 2, t2 = t1 + TAU / 10; g.lineTo(fx + Math.cos(t1) * u * 0.24, fy + Math.sin(t1) * u * 0.2); g.lineTo(fx + Math.cos(t2) * u * 0.11, fy + Math.sin(t2) * u * 0.09); } g.closePath(); g.fill(); g.stroke();
      g.strokeStyle = dk; g.lineWidth = Math.max(1, u * 0.012); g.beginPath(); for (let k = 0; k < 5; k++) { const t1 = k * TAU / 5 - Math.PI / 2; g.moveTo(fx, fy); g.lineTo(fx + Math.cos(t1) * u * 0.18, fy + Math.sin(t1) * u * 0.15); } g.stroke();
      g.fillStyle = "#f2e6a0"; g.beginPath(); g.arc(fx, fy, u * 0.035, 0, TAU); g.fill();
    }
  } else if (r.kind === "stone" && isCoalRock(r)) {   // 328장 석탄: 까만 바위에 반짝이는 결
    const s = cachedSprite("coalrock" + (h * 3 | 0), 1.6, 1.2, 0.8, 0.9, (c, uu) => {
      const l = lineW(uu);
      groundShadow(c, uu * 0.05, 0, uu * 0.62, uu * 0.2);
      inked(c, "#2f2c2e", l, (p) => { p.moveTo(-uu * 0.55, 0); p.lineTo(-uu * 0.5, -uu * 0.45); p.lineTo(-uu * 0.15, -uu * 0.64); p.lineTo(uu * 0.3, -uu * 0.55); p.lineTo(uu * 0.56, -uu * 0.1); p.quadraticCurveTo(0, uu * 0.12, -uu * 0.55, 0); });
      c.fillStyle = "#4a4648"; c.beginPath(); c.moveTo(-uu * 0.45, -uu * 0.42); c.lineTo(-uu * 0.15, -uu * 0.58); c.lineTo(uu * 0.25, -uu * 0.5); c.lineTo(-uu * 0.05, -uu * 0.32); c.closePath(); c.fill();
      c.fillStyle = "#cfd6e0"; for (const [sx, sy] of [[-0.25, -0.45], [0.1, -0.4], [0.3, -0.25], [-0.1, -0.2]]) { c.beginPath(); c.arc(sx * uu, sy * uu, uu * 0.025, 0, TAU); c.fill(); }
    });
    blit(s, x, y, empty ? 0.5 : 1);
  } else if (r.kind === "stone") {
    const s = cachedSprite("stone" + (h * 3 | 0), 1.6, 1.2, 0.8, 0.9, (c, uu) => {
      const l = lineW(uu);
      groundShadow(c, uu * 0.05, 0, uu * 0.62, uu * 0.2);
      inked(c, THEME.stone, l, (p) => { p.moveTo(-uu * 0.55, 0); p.quadraticCurveTo(-uu * 0.6, -uu * 0.55, -uu * 0.1, -uu * 0.62); p.quadraticCurveTo(uu * 0.55, -uu * 0.6, uu * 0.56, -uu * 0.05); p.quadraticCurveTo(0, uu * 0.12, -uu * 0.55, 0); });
      c.fillStyle = THEME.stoneTop; c.beginPath(); c.ellipse(-uu * 0.08, -uu * 0.42, uu * 0.32, uu * 0.14, -0.1, 0, TAU); c.fill();
    });
    blit(s, x, y, empty ? 0.5 : 1);
    if (r.amt > 1) { blit(s, x + u * 0.5, y + u * 0.15, 0.95); }
  } else if (r.kind === "wildrice") {   // 들벼: 물가 습지의 가는 줄기 다발, 고개 숙인 누런 이삭. 훑고 나면 줄기만
    const s = cachedSprite("wildrice" + (h * 3 | 0) + (empty ? "e" : ""), 1.8, 2.0, 0.9, 1.8, (c, uu) => {
      const l = lineW(uu);
      c.fillStyle = "rgba(92,138,160,0.45)"; c.beginPath(); c.ellipse(0, 0, uu * 0.75, uu * 0.2, 0, 0, TAU); c.fill();   // 발목까지 물
      for (let i = -3; i <= 3; i++) {
        const bx = i * uu * 0.13, tx = bx + i * uu * 0.08, ty = -uu * (1.25 + (i % 2) * 0.15);
        c.strokeStyle = THEME.ink; c.lineWidth = l + uu * 0.04; c.lineCap = "round"; c.beginPath(); c.moveTo(bx, 0); c.quadraticCurveTo(bx, ty * 0.6, tx, ty); c.stroke();
        c.strokeStyle = "#9fb050"; c.lineWidth = uu * 0.05; c.stroke();
        if (!empty && i % 2 === 0) inked(c, "#e2c25a", l * 0.6, (p) => p.ellipse(tx + uu * 0.12, ty + uu * 0.15, uu * 0.07, uu * 0.2, 0.7, 0, TAU));
      }
    });
    blit(s, x, y);
  } else if (r.kind === "hemp") {   // 삼: 키 큰 줄기 서너 대, 손바닥 모양 잎. 다 베면 그루터기만
    const s = cachedSprite("hemp" + (h * 3 | 0) + (empty ? "e" : ""), 1.8, 3.2, 0.9, 3.0, (c, uu) => {
      const l = lineW(uu);
      groundShadow(c, 0, 0, uu * 0.6, uu * 0.18);
      const stalks = [[-0.35, 2.4, -0.12], [0.05, 2.8, 0.04], [0.38, 2.2, 0.15]];
      for (const [bx, ht, lean] of stalks) {
        const top = empty ? 0.35 : ht;
        c.strokeStyle = THEME.ink; c.lineWidth = l + uu * 0.1; c.lineCap = "round";
        c.beginPath(); c.moveTo(bx * uu, 0); c.lineTo((bx + lean * top) * uu, -top * uu); c.stroke();
        c.strokeStyle = empty ? "#b49a62" : "#6f8f3a"; c.lineWidth = uu * 0.1;
        c.beginPath(); c.moveTo(bx * uu, 0); c.lineTo((bx + lean * top) * uu, -top * uu); c.stroke();
        if (empty) continue;
        for (const k of [0.55, 0.8, 1.0]) {   // 손바닥 잎
          const lx = (bx + lean * ht * k) * uu, ly = -ht * k * uu;
          for (let j = -2; j <= 2; j++) {
            const a = -Math.PI / 2 + j * 0.5;
            inked(c, k === 1.0 ? "#8fb352" : "#7aa046", l * 0.7, (p) => { p.ellipse(lx + Math.cos(a) * uu * 0.22, ly + Math.sin(a) * uu * 0.22, uu * 0.24, uu * 0.07, a, 0, TAU); });
          }
        }
      }
    });
    blit(s, x, y);
  } else if (r.kind === "herb") {   // 약초: 나무 그늘의 낮은 풀포기, 톱니 잎과 자잘한 흰 꽃. 다 캐면 흙 자국만
    const s = cachedSprite("herb" + (h * 3 | 0) + (empty ? "e" : ""), 1.6, 1.4, 0.8, 1.1, (c, uu) => {
      const l = lineW(uu);
      groundShadow(c, 0, 0, uu * 0.55, uu * 0.16);
      if (empty) { inked(c, "#8a6a44", l * 0.7, (p) => p.ellipse(0, -uu * 0.05, uu * 0.35, uu * 0.12, 0, 0, TAU)); return; }
      for (let j = 0; j < 7; j++) {   // 톱니 잎 로제트
        const a = -Math.PI + j * Math.PI / 6, lx = Math.cos(a) * uu * 0.32, ly = -uu * 0.15 + Math.sin(a) * uu * 0.18;
        inked(c, j % 2 ? "#5f8f4a" : "#6fa257", l * 0.7, (p) => p.ellipse(lx, ly, uu * 0.28, uu * 0.11, a, 0, TAU));
      }
      c.strokeStyle = "#4f7a3a"; c.lineWidth = Math.max(1, uu * 0.05); c.beginPath(); c.moveTo(0, -uu * 0.15); c.lineTo(uu * 0.05, -uu * 0.75); c.stroke();
      for (const [fx, fy] of [[0.05, -0.8], [-0.12, -0.68], [0.2, -0.66]]) { c.fillStyle = "#fbf6e4"; c.beginPath(); c.arc(fx * uu, fy * uu, uu * 0.08, 0, TAU); c.fill(); c.fillStyle = "#e8c84a"; c.beginPath(); c.arc(fx * uu, fy * uu, uu * 0.03, 0, TAU); c.fill(); }
    });
    blit(s, x, y);
  } else if (r.kind === "acorn") {   // 도토리: 참나무 밑 낙엽 위에 흩어진 갈색 도토리, 모자를 쓴 채로
    const s = cachedSprite("acorn" + (empty ? "e" : ""), 1.6, 1.0, 0.8, 0.7, (c, uu) => {
      const l = lineW(uu);
      for (const [lx, ly, a] of [[-0.45, -0.1, 0.4], [0.35, -0.05, -0.6], [0.0, -0.22, 1.2]]) inked(c, "#c48a3e", l * 0.5, (p) => p.ellipse(lx * uu, ly * uu, uu * 0.2, uu * 0.1, a, 0, TAU));   // 낙엽
      if (empty) return;
      for (const [ax, ay] of [[-0.2, -0.15], [0.12, -0.08], [0.32, -0.22], [-0.05, -0.32]]) {
        inked(c, "#8a5a2a", l * 0.6, (p) => p.ellipse(ax * uu, ay * uu, uu * 0.09, uu * 0.12, 0, 0, TAU));
        inked(c, "#6b4a2a", l * 0.5, (p) => p.ellipse(ax * uu, (ay - 0.09) * uu, uu * 0.1, uu * 0.05, 0, 0, TAU));
      }
    });
    blit(s, x, y);
  } else if (r.kind === "mulberry") {   // 뽕나무: 둥근 잎이 우거진 키 작은 나무, 잎을 다 따면 가지만
    const ripe = S.wx && S.wx.season === "여름";   // 264장: 여름엔 까맣게 익은 오디가 조롱조롱, 밑에 떨어진 오디
    const s = cachedSprite("mulberry" + (empty ? "e" : "") + (ripe ? "r" : ""), 3.0, 3.6, 1.5, 3.4, (c, uu) => {
      const l = lineW(uu);
      groundShadow(c, 0, 0, uu * 1.0, uu * 0.25);
      inked(c, "#6e4a2a", l * 0.7, (p) => { p.moveTo(-uu * 0.12, 0); p.lineTo(-uu * 0.08, -uu * 1.5); p.lineTo(uu * 0.08, -uu * 1.5); p.lineTo(uu * 0.12, 0); p.closePath(); });
      c.strokeStyle = "#6e4a2a"; c.lineWidth = uu * 0.07; c.lineCap = "round"; c.beginPath(); c.moveTo(0, -uu * 1.3); c.lineTo(-uu * 0.6, -uu * 2.1); c.moveTo(0, -uu * 1.4); c.lineTo(uu * 0.6, -uu * 2.2); c.moveTo(0, -uu * 1.5); c.lineTo(0, -uu * 2.4); c.stroke();
      if (empty) return;
      for (const [lx, ly, rr, col] of [[-0.6, -2.2, 0.62, "#5f9a52"], [0.6, -2.3, 0.62, "#4f8a4a"], [0, -2.7, 0.7, "#6aa85a"], [-0.2, -2.05, 0.5, "#57914c"]]) inked(c, col, l * 0.7, (p) => p.arc(lx * uu, ly * uu, rr * uu, 0, TAU));
      c.fillStyle = "#4a2240"; for (const [bx, by] of [[-0.5, -2.0], [0.4, -2.1], [0.1, -2.5], [-0.15, -2.35]]) { c.beginPath(); c.arc(bx * uu, by * uu, uu * 0.07, 0, TAU); c.fill(); }
      if (ripe) {
        for (const [bx, by] of [[-0.85, -2.25], [-0.3, -1.85], [0.75, -2.05], [0.35, -2.6], [-0.4, -2.75], [0.6, -2.45], [-0.7, -1.9], [0.15, -2.0], [0.9, -2.35]]) {
          inked(c, "#3a1636", uu * 0.02, (p) => p.ellipse(bx * uu, by * uu, uu * 0.07, uu * 0.1, 0, 0, TAU));
          c.fillStyle = "rgba(255,255,255,0.4)"; c.beginPath(); c.arc((bx - 0.025) * uu, (by - 0.04) * uu, uu * 0.022, 0, TAU); c.fill();
        }
        c.fillStyle = "#6a2a5e"; for (const [bx, by] of [[-0.55, 0.08], [0.4, 0.12], [0.75, -0.02], [-0.2, 0.16]]) { c.beginPath(); c.ellipse(bx * uu, by * uu, uu * 0.08, uu * 0.04, 0, 0, TAU); c.fill(); }   // 떨어져 땅을 물들인 오디
      }
    });
    blit(s, x, y);
  } else if (r.kind === "ginseng") {   // 산삼: 다섯 갈래 손바닥 잎 서너 줄기, 여름엔 가운데 빨간 열매 송이. 캐면 흙만
    const summer = S.wx && S.wx.season === "여름";
    const s = cachedSprite("ginseng" + (empty ? "e" : "") + (summer ? "s" : ""), 1.6, 1.6, 0.8, 1.3, (c, uu) => {
      const l = lineW(uu);
      inked(c, "#6e5434", l * 0.4, (p) => p.ellipse(0, 0, uu * 0.35, uu * 0.12, 0, 0, TAU));
      if (empty) return;
      c.strokeStyle = "#5a7a3a"; c.lineWidth = uu * 0.04; c.beginPath(); for (const a of [-0.9, -0.3, 0.3, 0.9]) { c.moveTo(0, 0); c.lineTo(Math.sin(a) * uu * 0.45, -uu * 0.7); } c.stroke();
      for (const a of [-0.9, -0.3, 0.3, 0.9]) { const lx = Math.sin(a) * uu * 0.45, ly = -uu * 0.7; for (let k = 0; k < 5; k++) { const b = -Math.PI / 2 + (k - 2) * 0.5; inked(c, k % 2 ? "#5f9a52" : "#4f8a44", l * 0.35, (p) => p.ellipse(lx + Math.cos(b) * uu * 0.17, ly + Math.sin(b) * uu * 0.17, uu * 0.16, uu * 0.06, b, 0, TAU)); } }
      if (summer) { c.fillStyle = "#d02a20"; for (const [bx, by] of [[0, -1.0], [0.06, -1.06], [-0.06, -1.05], [0, -1.12], [0.05, -0.98]]) { c.beginPath(); c.arc(bx * uu, by * uu, uu * 0.05, 0, TAU); c.fill(); } }
    });
    blit(s, x, y);
  } else if (r.kind === "jade") {   // 옥돌: 자갈 사이 푸르스름하게 빛나는 매끈한 돌
    const s = cachedSprite("jade" + (empty ? "e" : ""), 1.4, 1.0, 0.7, 0.8, (c, uu) => {
      const l = lineW(uu);
      for (const [px, py, rr] of [[-0.35, 0.05, 0.16], [0.38, 0.1, 0.13], [0.05, 0.2, 0.12]]) inked(c, "#a39d90", l * 0.5, (p) => p.ellipse(px * uu, py * uu, rr * uu, rr * 0.7 * uu, 0, 0, TAU));
      if (empty) return;
      inked(c, "#7fae96", l * 0.8, (p) => p.ellipse(0, -0.12 * uu, 0.28 * uu, 0.2 * uu, -0.2, 0, TAU));
      c.fillStyle = "rgba(255,255,255,0.55)"; c.beginPath(); c.ellipse(-0.08 * uu, -0.2 * uu, 0.1 * uu, 0.04 * uu, -0.3, 0, TAU); c.fill();
    });
    blit(s, x, y);
  } else if (r.kind === "indigo") {   // 쪽: 길쭉한 잎이 모여난 포기, 끝에 자잘한 붉은 꽃이삭
    const s = cachedSprite("indigo" + (empty ? "e" : ""), 1.8, 1.8, 0.9, 1.6, (c, uu) => {
      const l = lineW(uu);
      const n = empty ? 3 : 7;
      for (let j = 0; j < n; j++) { const a = -Math.PI / 2 + (j - (n - 1) / 2) * 0.32, len = uu * (empty ? 0.35 : 0.6 + (j % 2) * 0.15); inked(c, j % 2 ? "#3f6e4a" : "#4f7f55", l * 0.6, (p) => p.ellipse(Math.cos(a) * len * 0.5, -uu * 0.05 + Math.sin(a) * len * 0.5, len * 0.5, uu * 0.09, a, 0, TAU)); }
      if (empty) return;
      for (const [fx, fy] of [[-0.25, -0.95], [0.05, -1.1], [0.3, -0.9]]) { c.fillStyle = "#c2566b"; for (let k = 0; k < 3; k++) { c.beginPath(); c.arc(fx * uu, (fy + k * 0.08) * uu, uu * 0.045, 0, TAU); c.fill(); } }
    });
    blit(s, x, y);
  } else if (r.kind === "mushroom" || r.kind === "toadstool") {   // 버섯: 갈색 갓 셋 (나무 그늘 이끼 위) / 독버섯: 빨간 갓에 흰 점, 더 곱다
    const toad = r.kind === "toadstool";
    const s = cachedSprite(r.kind + (empty ? "e" : ""), 1.4, 1.2, 0.7, 1.0, (c, uu) => {
      const l = lineW(uu);
      inked(c, "#5d7f45", l * 0.4, (p) => p.ellipse(0, -0.05 * uu, uu * 0.5, uu * 0.14, 0, 0, TAU));   // 이끼
      if (empty) return;
      const caps = toad ? [[-0.12, -0.05, 0.22], [0.22, -0.02, 0.15]] : [[-0.22, -0.02, 0.16], [0.05, -0.08, 0.2], [0.28, 0.0, 0.12]];
      for (const [mx, my, rr] of caps) {
        const h = rr * 1.5;
        inked(c, "#f1e7cf", l * 0.6, (p) => rrect(p, (mx - rr * 0.3) * uu, (my - h) * uu, rr * 0.6 * uu, h * uu, rr * 0.2 * uu));   // 대
        inked(c, toad ? "#d4372a" : "#9a6a3e", l * 0.7, (p) => { p.moveTo((mx - rr) * uu, (my - h) * uu); p.quadraticCurveTo(mx * uu, (my - h - rr * 1.5) * uu, (mx + rr) * uu, (my - h) * uu); p.closePath(); });   // 갓
        if (toad) { c.fillStyle = "#fbf6ea"; for (const [dx, dy] of [[-0.45, -0.2], [0.1, -0.55], [0.5, -0.25]]) { c.beginPath(); c.arc((mx + dx * rr) * uu, (my - h + dy * rr) * uu, rr * 0.15 * uu, 0, TAU); c.fill(); } }
        else { c.fillStyle = "rgba(255,235,200,0.35)"; c.beginPath(); c.ellipse((mx - rr * 0.35) * uu, (my - h - rr * 0.4) * uu, rr * 0.25 * uu, rr * 0.12 * uu, -0.4, 0, TAU); c.fill(); }
      }
    });
    blit(s, x, y);
  } else if (r.kind === "hive") {   // 벌집: 나뭇가지에 매달린 갈색 물방울꼴 벌집, 겹겹 띠. 꿀이 남았으면 벌이 붕붕 난다
    const s = cachedSprite("hive" + (empty ? "e" : ""), 1.6, 3.0, 0.8, 2.9, (c, uu) => {
      const l = lineW(uu);
      c.strokeStyle = "#6b4a2a"; c.lineWidth = uu * 0.1; c.beginPath(); c.moveTo(-uu * 0.7, -uu * 2.75); c.lineTo(uu * 0.6, -uu * 2.6); c.stroke();   // 가지
      if (empty) { inked(c, "#8a6a44", l * 0.7, (p) => p.ellipse(0, -uu * 2.3, uu * 0.25, uu * 0.3, 0, 0, TAU)); return; }
      inked(c, "#b98a3e", l, (p) => { p.moveTo(0, -uu * 2.7); p.bezierCurveTo(uu * 0.75, -uu * 2.5, uu * 0.65, -uu * 1.3, 0, -uu * 1.15); p.bezierCurveTo(-uu * 0.65, -uu * 1.3, -uu * 0.75, -uu * 2.5, 0, -uu * 2.7); p.closePath(); });
      c.strokeStyle = "rgba(90,60,20,0.55)"; c.lineWidth = Math.max(1, uu * 0.05);
      for (const yy of [-2.3, -1.95, -1.6]) { c.beginPath(); c.ellipse(0, yy * uu, uu * 0.55, uu * 0.1, 0, 0.15, Math.PI - 0.15); c.stroke(); }
      c.fillStyle = "#3a2a18"; c.beginPath(); c.ellipse(0, -uu * 1.45, uu * 0.12, uu * 0.08, 0, 0, TAU); c.fill();   // 드나드는 구멍
      c.fillStyle = "rgba(255,240,200,0.35)"; c.beginPath(); c.ellipse(-uu * 0.25, -uu * 2.2, uu * 0.08, uu * 0.3, 0.2, 0, TAU); c.fill();
    });
    blit(s, x, y);
    if (!empty) for (let k = 0; k < 4; k++) {   // 벌
      const a = now / (260 + k * 40) + k * 1.7, bx = x + Math.cos(a) * u * (0.6 + k * 0.12), by = y - u * (1.7 + Math.sin(a * 1.3) * 0.5);
      g.fillStyle = "#f2c230"; g.beginPath(); g.ellipse(bx, by, u * 0.07, u * 0.05, 0, 0, TAU); g.fill();
      g.fillStyle = "#2b2420"; g.fillRect(bx - u * 0.01, by - u * 0.05, u * 0.025, u * 0.1);
      g.fillStyle = "rgba(255,255,255,0.7)"; g.beginPath(); g.ellipse(bx, by - u * 0.06, u * 0.05, u * 0.03, 0, 0, TAU); g.fill();
    }
  } else if (r.kind === "copper") {   // 구리돌: 회색 바위에 푸른 줄무늬, 가끔 초록빛이 반짝
    const s = cachedSprite("copper" + (h * 3 | 0), 1.8, 1.3, 0.9, 1.0, (c, uu) => {
      const l = lineW(uu);
      groundShadow(c, uu * 0.05, 0, uu * 0.7, uu * 0.22);
      inked(c, "#7d7a72", l, (p) => { p.moveTo(-uu * 0.62, 0); p.lineTo(-uu * 0.5, -uu * 0.55); p.lineTo(-uu * 0.05, -uu * 0.78); p.lineTo(uu * 0.48, -uu * 0.5); p.lineTo(uu * 0.62, -uu * 0.02); p.closePath(); });
      c.strokeStyle = "#3fa38f"; c.lineWidth = uu * 0.1; c.lineCap = "round";
      c.beginPath(); c.moveTo(-uu * 0.42, -uu * 0.2); c.quadraticCurveTo(-uu * 0.1, -uu * 0.48, uu * 0.3, -uu * 0.36); c.stroke();
      c.strokeStyle = "#5cc7ae"; c.lineWidth = uu * 0.06; c.beginPath(); c.moveTo(-uu * 0.2, -uu * 0.6); c.lineTo(uu * 0.1, -uu * 0.12); c.stroke();
      c.fillStyle = "#c97a45"; c.beginPath(); c.arc(uu * 0.2, -uu * 0.58, uu * 0.07, 0, TAU); c.fill();
    });
    blit(s, x, y, empty ? 0.45 : 1);
    if (!empty && Math.sin(now / 420 + r.id) > 0.85) sparkle(g, u * 0.8, x / (u * 0.8) - 0.1, y / (u * 0.8) - 0.75);
  } else if (r.kind === "salt") {   // 소금밭: 마른 땅에 하얗게 앉은 소금 꽃, 다 긁으면 거무스름한 흙만
    const s = cachedSprite("salt" + (h * 3 | 0) + (empty ? "e" : ""), 2.2, 1.2, 1.1, 0.8, (c, uu) => {
      const l = lineW(uu);
      inked(c, empty ? "#a89478" : "#e9e4d6", l * 0.7, (p) => p.ellipse(0, -uu * 0.12, uu * 0.95, uu * 0.32, 0, 0, TAU));
      if (empty) return;
      c.fillStyle = "#fbfaf4";
      for (const [fx, fy, rr] of [[-0.5, -0.18, 0.18], [0.1, -0.28, 0.22], [0.55, -0.1, 0.16], [-0.1, -0.02, 0.14]]) { c.beginPath(); c.ellipse(fx * uu, fy * uu, rr * uu, rr * 0.55 * uu, 0, 0, TAU); c.fill(); }
      c.strokeStyle = "rgba(150,140,120,0.5)"; c.lineWidth = Math.max(1, uu * 0.03); c.beginPath(); c.moveTo(-uu * 0.7, -uu * 0.05); c.lineTo(-uu * 0.3, -uu * 0.2); c.moveTo(uu * 0.3, -uu * 0.3); c.lineTo(uu * 0.7, -uu * 0.15); c.stroke();
    });
    blit(s, x, y);
    if (!empty && Math.sin(now / 500 + r.id * 2.3) > 0.9) sparkle(g, u * 0.7, x / (u * 0.7), y / (u * 0.7) - 0.5);
  } else if (r.kind === "tin") {   // 주석돌: 희끗한 은회색 덩이들, 하얀 결정이 반짝
    const s = cachedSprite("tin" + (h * 3 | 0), 1.8, 1.3, 0.9, 1.0, (c, uu) => {
      const l = lineW(uu);
      groundShadow(c, uu * 0.05, 0, uu * 0.72, uu * 0.22);
      inked(c, "#a7a9a6", l, (p) => { p.moveTo(-uu * 0.66, 0); p.lineTo(-uu * 0.56, -uu * 0.42); p.lineTo(-uu * 0.18, -uu * 0.62); p.lineTo(uu * 0.12, -uu * 0.46); p.lineTo(uu * 0.2, 0); p.closePath(); });
      inked(c, "#bfc2bd", l, (p) => { p.moveTo(uu * 0.02, 0); p.lineTo(uu * 0.1, -uu * 0.38); p.lineTo(uu * 0.42, -uu * 0.5); p.lineTo(uu * 0.66, -uu * 0.22); p.lineTo(uu * 0.6, 0); p.closePath(); });
      c.fillStyle = "rgba(255,255,255,0.85)";
      for (const [fx, fy, rr] of [[-0.35, -0.38, 0.07], [-0.15, -0.22, 0.05], [0.38, -0.3, 0.06], [0.22, -0.14, 0.04]]) { c.beginPath(); c.moveTo(fx * uu, (fy - rr) * uu); c.lineTo((fx + rr * 0.6) * uu, fy * uu); c.lineTo(fx * uu, (fy + rr) * uu); c.lineTo((fx - rr * 0.6) * uu, fy * uu); c.closePath(); c.fill(); }
      c.strokeStyle = "rgba(90,92,88,0.5)"; c.lineWidth = Math.max(1, uu * 0.04); c.beginPath(); c.moveTo(-uu * 0.5, -uu * 0.1); c.lineTo(-uu * 0.3, -uu * 0.3); c.stroke();
    });
    blit(s, x, y, empty ? 0.45 : 1);
    if (!empty && Math.sin(now / 380 + r.id * 1.7) > 0.88) sparkle(g, u * 0.8, x / (u * 0.8) + 0.2, y / (u * 0.8) - 0.7);
  } else if (r.kind === "flint") {
    if (artDraw("res:flint", x, y, u, empty ? 0.45 : 1)) { if (!empty && Math.sin(now / 350 + r.id) > 0.8) sparkle(g, u * 0.8, x / (u * 0.8) + 0.12, y / (u * 0.8) - 0.7); return; }
    groundShadow(g, x, y, u * 0.4, u * 0.13);
    inked(g, empty ? "#6d7685" : THEME.flint, lw, (c) => { c.moveTo(x - u * 0.32, y); c.lineTo(x - u * 0.18, y - u * 0.55); c.lineTo(x + u * 0.05, y - u * 0.7); c.lineTo(x + u * 0.3, y - u * 0.3); c.lineTo(x + u * 0.28, y); c.closePath(); });
    g.fillStyle = "rgba(170,200,235,0.6)"; g.beginPath(); g.moveTo(x - u * 0.14, y - u * 0.5); g.lineTo(x + u * 0.04, y - u * 0.62); g.lineTo(x + u * 0.02, y - u * 0.3); g.fill();
    if (!empty && Math.sin(now / 350 + r.id) > 0.8) { // 반짝
      g.fillStyle = "#fff"; const sx = x + u * 0.02, sy = y - u * 0.62, k = u * 0.18;
      g.beginPath(); g.moveTo(sx, sy - k); g.lineTo(sx + k * 0.2, sy); g.lineTo(sx, sy + k); g.lineTo(sx - k * 0.2, sy); g.fill();
      g.beginPath(); g.moveTo(sx - k, sy); g.lineTo(sx, sy + k * 0.2); g.lineTo(sx + k, sy); g.lineTo(sx, sy - k * 0.2); g.fill();
    }
  } else if (r.kind === "shell") { // 조개껍데기: 부채꼴에 골 무늬
    if (!empty && artDraw("res:shell", x, y, u * (r.amt > 1 ? 1 : 0.8))) return;
    for (const [dx, dy, s, rot] of empty ? [] : [[-0.18, 0, 1, -0.4], [0.2, 0.06, 0.8, 0.5]].slice(0, Math.max(1, r.amt))) {
      const sx = x + dx * u, sy = y + dy * u, k = u * 0.3 * s;
      groundShadow(g, sx, sy + k * 0.1, k * 0.9, k * 0.3);
      g.save(); g.translate(sx, sy); g.rotate(rot);
      inked(g, "#f1dcc4", lw * 0.8, (c) => { c.moveTo(0, k * 0.35); c.lineTo(-k * 0.9, -k * 0.35); c.quadraticCurveTo(0, -k * 1.15, k * 0.9, -k * 0.35); c.closePath(); });
      g.strokeStyle = "rgba(170,110,80,0.75)"; g.lineWidth = lw * 0.5; g.beginPath();
      for (const a of [-0.6, -0.3, 0, 0.3, 0.6]) { g.moveTo(0, k * 0.3); g.lineTo(Math.sin(a) * k * 0.85, -k * 0.75 * Math.cos(a * 0.8)); }
      g.stroke(); g.fillStyle = "#d9a07a"; g.fillRect(-k * 0.18, k * 0.22, k * 0.36, k * 0.16);
      g.restore();
    }
    if (empty) { g.fillStyle = "rgba(240,220,196,0.5)"; g.beginPath(); g.ellipse(x, y, u * 0.12, u * 0.06, 0, 0, TAU); g.fill(); }
  } else if (r.kind === "clay") {
    if (artDraw("res:clay", x, y, u, empty ? 0.45 : 1)) return;
    groundShadow(g, x, y, u * 0.65, u * 0.18);
    inked(g, empty ? "#7a6450" : THEME.clay, lw, (c) => { c.moveTo(x - u * 0.62, y); c.quadraticCurveTo(x - u * 0.4, y - u * 0.45, x, y - u * 0.42); c.quadraticCurveTo(x + u * 0.5, y - u * 0.4, x + u * 0.62, y); c.quadraticCurveTo(x, y + u * 0.1, x - u * 0.62, y); });
    if (!empty) { g.fillStyle = "rgba(255,230,200,0.5)"; g.beginPath(); g.ellipse(x - u * 0.15, y - u * 0.3, u * 0.16, u * 0.05, -0.2, 0, TAU); g.fill(); }
  }
}

// 모닥불: f = [id, x, y, 연료(초), 켜짐, 장작더미]
function drawFire(f, x, y, sc, now) {
  const [id, fx, fy, fuel, lit, pile] = f;
  if (!onScreen(x, y)) return;
  const u = sc, lw = lineW(sc), g = ctx;
  if (lit && (S.sm || []).includes(id)) for (let k = 0; k < 5; k++) {   // 쑥 연기: 푸르스름한 연기가 느릿느릿 감겨 오른다
    const t = ((now / 3200 + k / 5 + id * 0.13) % 1), sx = x + Math.sin(now / 900 + k * 1.7) * u * (0.4 + t), sy = y - u * (1.4 + t * 4);
    g.fillStyle = `rgba(170,200,170,${0.45 * (1 - t)})`; g.beginPath(); g.ellipse(sx, sy, u * (0.5 + t * 1.3), u * (0.35 + t * 0.9), 0, 0, TAU); g.fill();
  }
  const stones = 9;
  const stone = (i) => { const a = i / stones * TAU; blob(g, x + Math.cos(a) * u * 0.85, y + Math.sin(a) * u * 0.4 - u * 0.12, u * 0.24, u * 0.17, i % 2 ? "#9b958b" : "#b3ada3", lw * 0.8); };
  g.fillStyle = lit ? "rgba(60,30,10,0.55)" : "rgba(50,40,30,0.4)"; g.beginPath(); g.ellipse(x, y - u * 0.1, u * 0.75, u * 0.34, 0, 0, TAU); g.fill();
  for (let i = 0; i < stones; i++) if (Math.sin(i / stones * TAU) < 0) stone(i);
  // 장작
  for (const [a, col] of [[0.35, "#7a5232"], [-0.35, "#8c6038"], [Math.PI / 2 + 0.1, "#6a4428"]]) {
    g.save(); g.translate(x, y - u * 0.18); g.rotate(a); inked(g, lit ? shade(col, -0.25) : col, lw * 0.8, (c) => rrect(c, -u * 0.6, -u * 0.1, u * 1.2, u * 0.2, u * 0.08)); g.restore();
  }
  if (lit) {
    const size = 0.65 + Math.min(fuel, 600) / 600 * 0.7;
    const F = THEME.flame;
    for (let i = 0; i < 4; i++) {
      const fl = Math.sin(now / 70 + i * 2.1 + id) * 0.12, fl2 = Math.sin(now / 53 + i);
      const w = u * (0.62 - i * 0.13) * size, h = u * (1.5 - i * 0.28) * size * (1 + fl);
      const bx = x + fl2 * u * 0.04, by = y - u * 0.2;
      g.fillStyle = F[i];
      g.beginPath(); g.moveTo(bx - w, by); g.quadraticCurveTo(bx - w * 1.05, by - h * 0.55, bx + fl2 * w * 0.3, by - h);
      g.quadraticCurveTo(bx + w * 1.05, by - h * 0.55, bx + w, by); g.quadraticCurveTo(bx, by + w * 0.4, bx - w, by); g.fill();
    }
    if (Math.random() < 0.35) S.particles.push({ x: fx + (Math.random() - 0.5) * 0.6, y: fy - 0.8, vx: (Math.random() - 0.5) * 0.4, vy: -1.2 - Math.random(), life: 1.3, max: 1.3, spark: true });
  }
  for (let i = 0; i < stones; i++) if (Math.sin(i / stones * TAU) >= 0) stone(i);
  // 장작더미: 옆에 쌓인 통나무
  const n = Object.values(pile).reduce((a, b) => a + b, 0);
  if (n > 0) {
    const px = x + u * 1.7, py = y + u * 0.15;
    groundShadow(g, px, py, u * 0.7, u * 0.18);
    const k = Math.min(n, 10);
    for (let i = 0; i < k; i++) {
      const row = i < 4 ? 0 : i < 7 ? 1 : i < 9 ? 2 : 3, inRow = i < 4 ? i : i < 7 ? i - 4 : i < 9 ? i - 7 : 0, cnt = [4, 3, 2, 1][row];
      const lx = px + (inRow - (cnt - 1) / 2) * u * 0.3, ly = py - u * 0.14 - row * u * 0.25;
      blob(g, lx, ly, u * 0.15, u * 0.14, "#9a6a3e", lw * 0.7);
      g.fillStyle = "#d9b27a"; g.beginPath(); g.arc(lx, ly, u * 0.07, 0, TAU); g.fill();
    }
  }
}

// 무덤과 떨어진 짐: g = [id, x, y, 이름, 직업, 산 시간, 사인]
function drawGrave(gr, x, y, sc) {
  if (!onScreen(x, y)) return;
  const u = sc, lw = lineW(sc), g = ctx;
  if (gr[6] === "drop") { // 보따리
    groundShadow(g, x, y, u * 0.4, u * 0.12);
    blob(g, x, y - u * 0.28, u * 0.36, u * 0.3, "#b08850", lw);
    inked(g, "#b08850", lw, (c) => { c.moveTo(x - u * 0.12, y - u * 0.55); c.lineTo(x, y - u * 0.75); c.lineTo(x + u * 0.12, y - u * 0.55); });
    g.strokeStyle = "#6a4a24"; g.lineWidth = lw; g.beginPath(); g.moveTo(x - u * 0.15, y - u * 0.55); g.lineTo(x + u * 0.15, y - u * 0.55); g.stroke();
    return;
  }
  if (!artDraw("grave", x, y, u)) {
  inked(g, "#7a6046", lw, (c) => c.ellipse(x, y, u * 1.0, u * 0.42, 0, Math.PI, TAU));
  g.fillStyle = "#7a6046"; g.beginPath(); g.ellipse(x, y, u * 1.0, u * 0.2, 0, 0, Math.PI); g.fill();
  inked(g, "#b8b1a4", lw, (c) => { c.moveTo(x - u * 0.32, y - u * 0.2); c.lineTo(x - u * 0.32, y - u * 1.05); c.quadraticCurveTo(x, y - u * 1.35, x + u * 0.32, y - u * 1.05); c.lineTo(x + u * 0.32, y - u * 0.2); c.closePath(); });
  g.strokeStyle = "rgba(60,50,40,0.6)"; g.lineWidth = lw * 0.7; g.beginPath(); g.moveTo(x, y - u * 1.0); g.lineTo(x, y - u * 0.5); g.moveTo(x - u * 0.15, y - u * 0.82); g.lineTo(x + u * 0.15, y - u * 0.82); g.stroke();
  g.fillStyle = "#ffd25a"; g.beginPath(); g.arc(x + u * 0.55, y - u * 0.12, u * 0.08, 0, TAU); g.fill();
  }
  if (gr[10]) {   // 꽃상여로 보낸 무덤 (304장 상여): 봉분 위에 알록달록한 종이꽃과 흰 만장 한 자락
    const cols = ["#e8505b", "#f7c04a", "#f2f2f2", "#5aa0d8", "#e98ac0", "#9ad06a"];
    for (let i = 0; i < 9; i++) { const fx = x + (i - 4) * u * 0.2, fy = y - u * 0.3 - Math.sin((i + 0.5) / 9 * Math.PI) * u * 0.18; g.fillStyle = cols[i % cols.length]; for (let k = 0; k < 5; k++) { const a = k / 5 * TAU; g.beginPath(); g.arc(fx + Math.cos(a) * u * 0.06, fy + Math.sin(a) * u * 0.05, u * 0.05, 0, TAU); g.fill(); } g.fillStyle = "#fff6c8"; g.beginPath(); g.arc(fx, fy, u * 0.03, 0, TAU); g.fill(); }
    const sx = x + u * 0.8, sw = Math.sin(performance.now() / 900 + gr[0]) * u * 0.06;
    g.strokeStyle = "#7a5a34"; g.lineWidth = lw * 0.8; g.beginPath(); g.moveTo(sx, y + u * 0.05); g.lineTo(sx, y - u * 1.7); g.stroke();
    inked(g, "#f6f3ea", lw * 0.6, (c) => { c.moveTo(sx, y - u * 1.65); c.lineTo(sx + u * 0.3 + sw, y - u * 1.6); c.lineTo(sx + u * 0.28 + sw * 1.6, y - u * 0.75); c.lineTo(sx, y - u * 0.8); c.closePath(); });   // 만장
  }
  const notes = gr[8] || [];
  if (notes.length) { // 새김 말뚝: 죽은 이가 알던 발명이 그림으로 새겨져 있다
    const px = x - u * 0.85, top = y - u * 1.25;
    const unread = notes.some((n) => !S.memories.includes(n));
    if (unread) { const a = 0.25 + 0.15 * Math.sin(performance.now() / 500); g.fillStyle = `rgba(255,220,130,${a})`; g.beginPath(); g.ellipse(px, y - u * 0.65, u * 0.38, u * 0.75, 0, 0, TAU); g.fill(); }
    inked(g, "#9a7448", lw, (c) => { c.moveTo(px - u * 0.13, y - u * 0.05); c.lineTo(px - u * 0.13, top + u * 0.1); c.lineTo(px, top - u * 0.05); c.lineTo(px + u * 0.13, top + u * 0.1); c.lineTo(px + u * 0.13, y - u * 0.05); c.closePath(); });
    g.strokeStyle = "rgba(50,32,18,0.8)"; g.lineWidth = lw * 0.6; g.beginPath();
    for (let i = 0; i < Math.min(3, notes.length); i++) { // 칼로 판 작은 그림 (톱니·원·선)
      const cy = top + u * (0.3 + i * 0.28);
      if (i % 3 === 0) { g.moveTo(px - u * 0.07, cy); g.arc(px, cy, u * 0.07, Math.PI, TAU * 1.5); }
      else if (i % 3 === 1) { g.moveTo(px - u * 0.08, cy + u * 0.05); g.lineTo(px - u * 0.03, cy - u * 0.05); g.lineTo(px + u * 0.02, cy + u * 0.05); g.lineTo(px + u * 0.08, cy - u * 0.05); }
      else { g.moveTo(px - u * 0.08, cy); g.lineTo(px + u * 0.08, cy); g.moveTo(px, cy - u * 0.07); g.lineTo(px, cy + u * 0.07); }
    }
    g.stroke();
  }
  if (dist(gr[1], gr[2], S.pos.x, S.pos.y) < 6) {
    worldLabel(`${gr[3]} (${gr[4]}) · ${Math.floor(gr[5] / 60)}분 생존 · ${gr[6]}`, x, y - u * 1.6, sc, "#efe6d2");
  }
  if (gr[9]) {   // 돌보지 않아 풀이 덮였다 (성묘)
    g.strokeStyle = "#6f8a3a"; g.lineWidth = Math.max(1, lw * 0.8); g.beginPath();
    for (let k = 0; k < 14; k++) { const t = k / 13, bx = x - u * 1.0 + t * u * 2.0, h = u * (0.35 + ((k * 37) % 5) * 0.08); g.moveTo(bx, y + u * 0.05); g.quadraticCurveTo(bx + u * 0.08, y - h * 0.6, bx + u * ((k % 2) ? 0.15 : -0.1), y - h); }
    g.stroke();
  }
}

function rockAt(c, x, y, rx, ry, l) { inked(c, "#9c968c", l, (p) => p.ellipse(x, y, rx, ry, 0, 0, TAU)); c.fillStyle = "rgba(255,255,255,0.25)"; c.beginPath(); c.ellipse(x - rx * 0.25, y - ry * 0.35, rx * 0.5, ry * 0.3, 0, 0, TAU); c.fill(); }

// 가시 울타리 말뚝 하나: 깎은 끝, 묶은 끈, 바깥으로 삐친 가시
function drawStake(x, y, sc, seed, ang) {
  if (!onScreen(x, y, 40)) return;
  const u = sc, lw = lineW(sc), g = ctx, r = (k) => ((Math.sin(seed * 12.9898 + k * 78.233) * 43758.5453) % 1 + 1) % 1;
  const h = u * (1.25 + r(1) * 0.45), w = u * 0.2, lean = (r(2) - 0.5) * u * 0.18;
  groundShadow(g, x, y, u * 0.26, u * 0.08);
  inked(g, r(3) < 0.5 ? "#9a7046" : "#8a6440", lw, (c) => { c.moveTo(x - w / 2, y); c.lineTo(x - w / 2 + lean, y - h); c.lineTo(x + lean, y - h - u * 0.32); c.lineTo(x + w / 2 + lean, y - h); c.lineTo(x + w / 2, y); c.closePath(); });
  g.strokeStyle = "rgba(255,235,200,0.35)"; g.lineWidth = lw * 0.6; g.beginPath(); g.moveTo(x - w * 0.15 + lean * 0.9, y - h * 0.9); g.lineTo(x - w * 0.15, y - u * 0.15); g.stroke();
  g.strokeStyle = "#c9a76a"; g.lineWidth = lw; g.beginPath(); g.moveTo(x - w * 0.7 + lean * 0.5, y - h * 0.55); g.lineTo(x + w * 0.7 + lean * 0.5, y - h * 0.5); g.stroke();
  const out = Math.cos(ang) >= 0 ? 1 : -1;
  g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.8; g.beginPath();
  g.moveTo(x + lean * 0.7 + out * w * 0.4, y - h * 0.75); g.lineTo(x + lean * 0.7 + out * u * 0.32, y - h * 0.85);
  g.moveTo(x + lean * 0.3 + out * w * 0.4, y - h * 0.35); g.lineTo(x + lean * 0.3 + out * u * 0.28, y - h * 0.4);
  g.stroke();
}

// 움막·창고·마을 깃발: st = [id, 종류, x, y, 주인, 짐, 마을, 이름]
// 터: 지을 집이 흐린 밑그림으로 서 있고, 네 귀퉁이 말뚝과 새끼줄, 모인 재료 더미, 얼마나 모였는지 고리
function siteNeedTotal(st) {
  const r = recipes[st[7]]; if (!r) return [0, 0];
  const need = st[8] && r.upgrade_need ? r.upgrade_need : r.need;
  let tot = 0, got = 0;
  for (const [it, n] of Object.entries(need)) { tot += n; got += Math.min(n, st[5][it] || 0); }
  return [got, tot];
}
function drawSite(st, x, y, sc, now) {
  if (!onScreen(x, y, 160)) return;
  const u = sc, lw = lineW(sc), g = ctx, name = st[7];
  const upgrading = !!st[8];
  // 밑그림 (고쳐 짓는 터는 집이 이미 서 있으니 생략)
  if (!upgrading && recipes[name]) {
    g.save(); g.globalAlpha = 0.28 + 0.06 * Math.sin(now / 600);
    drawStruct([0, name, 0, 0, st[4], {}, null, ""], x, y - u * 1.0, sc, now, false);
    g.restore();
  }
  // 말뚝과 줄
  const pts = [[-1.6, -1.6], [1.6, -1.6], [1.6, 0.3], [-1.6, 0.3]].map(([a, b]) => [x + a * u, y - u * 1.0 + b * u * 0.8]);
  if (!upgrading) {
    g.save(); g.strokeStyle = "#d9c08a"; g.lineWidth = Math.max(1, u * 0.05); g.setLineDash([u * 0.18, u * 0.1]);
    g.beginPath(); pts.forEach((p, i) => (i ? g.lineTo(p[0], p[1] - u * 0.35) : g.moveTo(p[0], p[1] - u * 0.35))); g.closePath(); g.stroke(); g.restore();
    for (const [px, py] of pts) {
      g.lineCap = "round"; g.strokeStyle = THEME.ink; g.lineWidth = u * 0.16 + lw * 2;
      g.beginPath(); g.moveTo(px, py); g.lineTo(px, py - u * 0.5); g.stroke();
      g.strokeStyle = THEME.trunk; g.lineWidth = u * 0.16; g.stroke();
    }
  }
  // 재료 더미: 모인 것들의 그림을 겹쳐 쌓는다
  const items = Object.entries(st[5]).filter(([, n]) => n > 0);
  let k = 0;
  for (const [it, n] of items) {
    const ic = iconCanvas(it, 64); if (!ic) continue;
    for (let i = 0; i < Math.min(3, Math.ceil(n / 3)); i++, k++) {
      const a = k * 2.399, r = u * 0.25 * Math.sqrt(k);
      g.drawImage(ic, x + Math.cos(a) * r - u * 0.45, y + Math.sin(a) * r * 0.5 - u * 0.75, u * 0.9, u * 0.9);
    }
  }
  if (!k) groundShadow(g, x, y, u * 0.6, u * 0.18);
  // 고리: 모인 만큼 채운다
  const [got, tot] = siteNeedTotal(st), cx = x + u * 1.6, cy = y - u * 2.6, R = u * 0.42;
  g.save();
  g.fillStyle = "#fff4da"; g.strokeStyle = THEME.ink; g.lineWidth = lw;
  g.beginPath(); g.arc(cx, cy, R, 0, TAU); g.fill(); g.stroke();
  g.strokeStyle = "#e88a2a"; g.lineWidth = R * 0.42; g.lineCap = "round";
  if (got > 0) { g.beginPath(); g.arc(cx, cy, R * 0.62, -Math.PI / 2, -Math.PI / 2 + TAU * (got / Math.max(1, tot))); g.stroke(); }
  const ic = iconCanvas(name, 64); if (ic) g.drawImage(ic, cx - R * 0.55, cy - R * 0.55, R * 1.1, R * 1.1);
  g.restore();
}
// 밭: 갈아엎은 흙 이랑, 뿌린 포기만큼 조(또는 콩)가 자란다 (inv = {"씨앗"|"콩": 포기, "자람": 0~100, "물": 0~100, "땅심"})
// 젖은 흙은 짙고, 마른 흙은 허옇게 갈라진다. 목마른 싹은 축 늘어진다.
// 논: 흙둑을 두른 네모난 물판. 물꼬가 트이면 물이 반짝이고 둑 한쪽이 터져 있다. 벼는 초록 모 → 누렇게 고개 숙인 이삭
function drawPaddy(st, x, y, u, lw, g, now) {
  const fd = st[5] || {}, n = fd["볍씨"] || 0, gr = Math.min(100, fd["자람"] || 0), wet = fd["물"] ?? 50, open = !!fd["물꼬"], winter = S.wx && S.wx.season === "겨울";
  const W2 = 2.1 * u, H2 = 1.3 * u;
  g.save();
  g.fillStyle = "rgba(40,24,10,0.25)"; g.beginPath(); g.ellipse(x, y + H2 * 0.2, W2 * 1.15, H2 * 1.1, 0, 0, TAU); g.fill();
  const bank = (c) => { c.moveTo(x - W2, y - H2); c.lineTo(x + W2, y - H2 * 1.05); c.lineTo(x + W2 * 1.04, y + H2); c.lineTo(x - W2 * 0.98, y + H2 * 1.02); c.closePath(); };
  inked(g, "#8a6a3e", lw, bank);   // 흙둑
  const k = Math.max(0, Math.min(1, wet / 100)), inset = u * 0.28;
  g.beginPath(); g.moveTo(x - W2 + inset, y - H2 + inset); g.lineTo(x + W2 - inset, y - H2 * 1.05 + inset); g.lineTo(x + W2 * 1.04 - inset, y + H2 - inset); g.lineTo(x - W2 * 0.98 + inset, y + H2 * 1.02 - inset); g.closePath();
  g.fillStyle = winter ? "#cfe3ee" : k > 0.5 ? `rgba(92,138,160,${0.6 + k * 0.35})` : k > 0.15 ? "#6e5a3a" : "#9a8460"; g.fill();
  if (!winter && k > 0.5) {   // 물결 반짝임
    g.strokeStyle = "rgba(255,255,255,0.45)"; g.lineWidth = Math.max(1, u * 0.04);
    for (let i = 0; i < 3; i++) { const t = (now / 1400 + i / 3) % 1, wx = x - W2 * 0.6 + i * W2 * 0.55, wy = y - H2 * 0.4 + ((i * 37) % 3) * H2 * 0.35; g.globalAlpha = 0.3 + 0.5 * Math.sin(t * Math.PI); g.beginPath(); g.moveTo(wx - u * 0.25, wy); g.quadraticCurveTo(wx, wy - u * 0.06, wx + u * 0.25, wy); g.stroke(); }
    g.globalAlpha = 1;
  }
  g.restore();
  if (fd["두렁콩"] != null) drawDikeBeans(st, (S.clockDay || 0) - fd["두렁콩"], x, y, u, lw, g, now, W2, H2);   // 두렁콩 (754장)
  if (!winter && (fd["개구리밥"] || 0) > 0) drawDuckweed(st, fd["개구리밥"], x, y, u, g, W2, H2);   // 개구리밥 (742장)
  if (fd["개구리"]) drawFrogs(st, fd["개구리"], x, y, u, lw, g, now, W2, H2);   // 개구리 (169장)
  if (fd["미꾸라지"] && S.wx && S.wx.season === "가을" && !fieldCrop(fd)) for (let i = 0; i < Math.min(5, fd["미꾸라지"]); i++) {   // 미꾸라지 (203장): 빈 논 진흙에 꿈틀대는 몸
    const a = st[0] * 3.1 + i * 2.3, mx = x + Math.sin(a) * W2 * 0.65, my = y + Math.cos(a * 1.3) * H2 * 0.55, ph = now / 260 + i * 1.7, L2 = u * 0.42;
    g.lineCap = "round";
    for (const [c2, w2] of [[THEME.ink, u * 0.09 + lw * 1.2], ["#7a6a3a", u * 0.09]]) { g.strokeStyle = c2; g.lineWidth = w2; g.beginPath(); for (let k = 0; k <= 8; k++) { const t = k / 8, px = mx - L2 / 2 + t * L2, py = my + Math.sin(ph + t * 6) * u * 0.06; k ? g.lineTo(px, py) : g.moveTo(px, py); } g.stroke(); }
    g.fillStyle = "#1a140c"; g.beginPath(); g.arc(mx + L2 / 2 - u * 0.04, my + Math.sin(ph + 6) * u * 0.06 - u * 0.015, u * 0.018, 0, TAU); g.fill();
  }
  if (fd["김"]) drawKimWeeds(fd["김"], x, y, u, lw, g, now, W2, H2, st[0] * 7);   // 논 피 (188장)
  if (fd["오리"] && !winter) for (let i = 0; i < Math.min(3, fd["오리"]); i++) {   // 논오리 (214장): 벼 포기 사이를 헤엄치며 고개를 박고 쫀다
    const t = now / 7000 + i * 2.4 + st[0] * 0.7, dx = Math.cos(t * 1.1), ox = x + Math.sin(t) * W2 * 0.6, oy = y + Math.cos(t * 0.8 + i) * H2 * 0.45;
    drawPaddyDuck(g, ox, oy, u * 0.55, lw, now + i * 900, dx > 0 ? 1 : -1, i);
  }
  if ((fd["알"] || 0) > 0) for (let i = 0; i < Math.min(4, fd["알"]); i++) inked(g, "#d8e4da", lw * 0.5, (c) => c.ellipse(x + W2 * 0.82 + (i % 2) * u * 0.16, y - H2 * 0.6 + i * u * 0.1, u * 0.09, u * 0.065, 0.3, 0, TAU));   // 논둑 오리알
  if (fd["우렁이"] && !winter) for (let i = 0; i < 3; i++) {   // 우렁이 (189장): 논바닥을 느릿느릿 기어 다닌다
    const t = now / 9000 + i * 2.1 + st[0], dir = Math.cos(t * 1.3) > 0 ? 1 : -1;
    drawUrungSnail(g, x + Math.sin(t) * W2 * 0.6, y + Math.cos(t * 1.3 + i) * H2 * 0.5, u * 0.32, lw, now + i * 400, dir);
  }
  if (open) {   // 트인 물꼬: 강 쪽 둑에 물길
    const side = st[2] > riverX(st[3]) ? -1 : 1, mx = x + side * W2;
    g.fillStyle = "#5c8aa0"; g.beginPath(); g.ellipse(mx, y, u * 0.28, u * 0.2, 0, 0, TAU); g.fill();
  }
  for (let i = 0; i < n; i++) {   // 벼 포기: 모 → 키 큰 줄기 → 누런 이삭이 고개를 숙인다
    const rows = fd["모내기"] ? 2 : 3, row = i % rows, col = Math.floor(i / rows), cols = Math.max(1, Math.ceil(n / rows));   // 모 낸 논 (195장): 두 줄로 반듯하게
    const px = x + (cols > 1 ? (col / (cols - 1) - 0.5) * W2 * 1.2 : 0) + (fd["모내기"] ? 0 : row % 2 ? u * 0.25 : -u * 0.1), py = fd["모내기"] ? y - H2 * 0.3 + row * H2 * 0.6 : y - H2 * 0.5 + row * H2 * 0.5;
    const h = u * (0.25 + gr / 100 * 0.85), ripe = gr >= 100, sway = Math.sin(now / 900 + i) * u * 0.05;
    for (const dx of [-0.12, 0, 0.12]) for (const [c2, w2] of [[THEME.ink, u * 0.05 + lw * 1.1], [ripe ? "#c8b45a" : gr > 60 ? "#8fb848" : "#74b64a", u * 0.05]]) {
      g.strokeStyle = c2; g.lineWidth = w2; g.lineCap = "round"; g.beginPath(); g.moveTo(px + dx * u, py); g.quadraticCurveTo(px + dx * u * 2, py - h * 0.6, px + dx * u * 3 + sway, py - h); g.stroke();
    }
    if (gr >= 70) blob(g, px + sway + u * 0.18, py - h + u * (ripe ? 0.2 : 0.05), u * 0.08, u * 0.22, ripe ? "#e2c25a" : "#b7c860", lw * 0.5, ripe ? 0.9 : 0.3);
  }
  if (fd["뜸부기"] && n) drawRailBird(st, x, y, u, lw, g, now, W2, H2);   // 뜸부기 (675장)
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 8) worldLabel(n ? (gr >= 100 ? "논 · 벼가 여물었다" : `논 · 벼 ${Math.floor(gr)}%`) : open ? "논 · 물이 찼다" : "논", x, y - u * 2.2, u, "#f3ead8");
}
function drawField(st, x, y, u, lw, g, now) {
  const fd = st[5] || {}, cab = !fd["씨앗"] && !fd["콩"] && fd["배추씨"] > 0, cot = !fd["씨앗"] && !fd["콩"] && !fd["배추씨"] && fd["목화씨"] > 0, mel = !fd["씨앗"] && !fd["콩"] && !fd["배추씨"] && !fd["목화씨"] && fd["참외씨"] > 0, hob = !fd["씨앗"] && !fd["콩"] && !fd["배추씨"] && !fd["목화씨"] && !fd["참외씨"] && fd["호박씨"] > 0, mem = !fd["씨앗"] && !fd["콩"] && !fd["배추씨"] && !fd["목화씨"] && !fd["참외씨"] && !fd["호박씨"] && fd["메밀"] > 0, bor = !fd["씨앗"] && !fd["콩"] && !fd["배추씨"] && !fd["목화씨"] && !fd["참외씨"] && !fd["호박씨"] && !fd["메밀"] && fd["보리"] > 0, okc = !fd["씨앗"] && !fd["콩"] && !fd["배추씨"] && !fd["목화씨"] && !fd["참외씨"] && !fd["호박씨"] && !fd["메밀"] && !fd["보리"] && fd["옥수수씨"] > 0, gam = !fd["씨앗"] && !fd["콩"] && !fd["배추씨"] && !fd["목화씨"] && !fd["참외씨"] && !fd["호박씨"] && !fd["메밀"] && !fd["보리"] && !fd["옥수수씨"] && fd["감자"] > 0, deul = !fd["씨앗"] && !fd["콩"] && !fd["배추씨"] && !fd["목화씨"] && !fd["참외씨"] && !fd["호박씨"] && !fd["메밀"] && !fd["보리"] && !fd["옥수수씨"] && !fd["감자"] && fd["들깨"] > 0, mu = !fd["씨앗"] && !fd["콩"] && !fd["배추씨"] && !fd["목화씨"] && !fd["참외씨"] && !fd["호박씨"] && !fd["메밀"] && !fd["보리"] && !fd["옥수수씨"] && !fd["감자"] && !fd["들깨"] && fd["무씨"] > 0, gog = !fd["씨앗"] && !fd["콩"] && !fd["배추씨"] && !fd["목화씨"] && !fd["참외씨"] && !fd["호박씨"] && !fd["메밀"] && !fd["보리"] && !fd["옥수수씨"] && !fd["감자"] && !fd["들깨"] && !fd["무씨"] && fd["고구마"] > 0, bean = (!fd["씨앗"] && fd["콩"] > 0) || cab || cot || mel || hob, n = fd["씨앗"] || fd["콩"] || fd["배추씨"] || fd["목화씨"] || fd["참외씨"] || fd["호박씨"] || fd["메밀"] || fd["보리"] || fd["옥수수씨"] || fd["감자"] || fd["들깨"] || fd["무씨"] || fd["고구마"] || 0, gr = Math.min(100, fd["자람"] || 0), winter = S.wx && S.wx.season === "겨울";
  const wet = fd["물"] ?? 70, dryK = Math.max(0, Math.min(1, (40 - wet) / 40)), wilt = n && wet <= 0 ? 1 : n && wet < 25 ? 0.5 : 0;
  const mixC = (a, b, k) => { const pa = parseInt(a.slice(1), 16), pb = parseInt(b.slice(1), 16); const ch = (sh) => Math.round(((pa >> sh) & 255) * (1 - k) + ((pb >> sh) & 255) * k); return `rgb(${ch(16)},${ch(8)},${ch(0)})`; };
  const W2 = 1.9 * u, H2 = 1.2 * u, rows = 3, seed = st[0] * 7;
  // 갈아엎은 흙: 가장자리가 울퉁불퉁한 흙더미 (판자처럼 보이지 않게 굵은 선 없이)
  g.save(); g.fillStyle = "rgba(40,24,10,0.25)"; g.beginPath(); g.ellipse(x + u * 0.1, y + H2 * 0.15, W2 * 1.05, H2 * 1.0, 0, 0, TAU); g.fill();
  g.fillStyle = mixC(wet > 70 ? "#5e3a1f" : "#7a4c2a", "#b39570", dryK); g.beginPath();
  for (let i = 0; i <= 24; i++) { const a = (i / 24) * TAU, r = 1 + 0.06 * Math.sin(a * 5 + seed) + 0.04 * Math.sin(a * 9 + seed * 2); const px = x + Math.cos(a) * W2 * r, py = y + Math.sin(a) * H2 * r; i ? g.lineTo(px, py) : g.moveTo(px, py); }
  g.closePath(); g.fill(); g.strokeStyle = THEME.ink; g.globalAlpha = 0.5; g.lineWidth = Math.max(1, lw * 0.8); g.stroke(); g.restore();
  for (let i = 0; i < rows; i++) {   // 이랑: 볼록한 흙줄(밝게)과 고랑(어둡게), 손으로 그은 듯 살짝 굽게
    const ry = y - H2 * 0.55 + i * H2 * 0.55, half = W2 * (0.82 - Math.abs(i - 1) * 0.08);
    g.lineCap = "round";
    g.strokeStyle = mixC("#a8743f", "#d2bc94", dryK); g.lineWidth = u * 0.28; g.beginPath(); g.moveTo(x - half, ry); g.quadraticCurveTo(x, ry - u * 0.12, x + half, ry + u * 0.03); g.stroke();
    g.strokeStyle = "rgba(50,28,10,0.6)"; g.lineWidth = Math.max(1, u * 0.07); g.beginPath(); g.moveTo(x - half, ry + u * 0.22); g.quadraticCurveTo(x, ry + u * 0.12, x + half, ry + u * 0.25); g.stroke();
  }
  if (fd["갈이"]) {   // 말 쟁기로 깊이 간 밭: 이랑 사이에 짙은 고랑이 하나씩 더, 뒤집힌 흙덩이가 점점이
    g.lineCap = "round";
    for (let i = 0; i < rows - 1; i++) {
      const ry = y - H2 * 0.27 + i * H2 * 0.55, half = W2 * 0.74;
      g.strokeStyle = "rgba(38,20,8,0.7)"; g.lineWidth = Math.max(1, u * 0.11); g.beginPath(); g.moveTo(x - half, ry); g.quadraticCurveTo(x, ry - u * 0.08, x + half, ry + u * 0.04); g.stroke();
    }
    g.fillStyle = "#4a2c14";
    for (let k = 0; k < 9; k++) { const cx = x + Math.sin(seed * 0.7 + k * 1.9) * W2 * 0.7, cy = y + Math.cos(seed + k * 2.3) * H2 * 0.6; g.beginPath(); g.ellipse(cx, cy, u * 0.09, u * 0.06, k, 0, TAU); g.fill(); }
  }
  if (fd["쥐불"] && S.me && fd["쥐불"] === S.me.jwibulYear) {   // 쥐불 놓은 밭둑: 그을린 테두리와 잿빛 얼룩, 갓 태웠으면 남은 불씨가 깜빡인다
    g.save(); g.strokeStyle = "rgba(30,22,18,0.55)"; g.lineWidth = u * 0.32; g.beginPath();
    for (let i = 0; i <= 24; i++) { const a = (i / 24) * TAU, r = 1.02 + 0.05 * Math.sin(a * 7 + seed); const px = x + Math.cos(a) * W2 * r, py = y + Math.sin(a) * H2 * r; i ? g.lineTo(px, py) : g.moveTo(px, py); }
    g.closePath(); g.stroke();
    g.fillStyle = "rgba(160,150,140,0.35)";
    for (let k = 0; k < 6; k++) { const a = seed + k * 1.05; g.beginPath(); g.ellipse(x + Math.cos(a) * W2 * 0.95, y + Math.sin(a) * H2 * 0.95, u * 0.22, u * 0.1, a, 0, TAU); g.fill(); }
    const dk = (S.snaps[S.snaps.length - 1] || {}).dark || 0;
    if (dk > 0.4) { for (let k = 0; k < 4; k++) { const a = seed * 1.7 + k * 1.6, fl = 0.5 + 0.5 * Math.sin(now / 180 + k * 2); g.fillStyle = `rgba(255,${120 + 60 * fl | 0},40,${0.35 + 0.4 * fl})`; g.beginPath(); g.arc(x + Math.cos(a) * W2, y + Math.sin(a) * H2, u * (0.06 + 0.05 * fl), 0, TAU); g.fill(); } }
    g.restore();
  }
  if (dryK > 0.4) {   // 갈라진 흙
    g.strokeStyle = "rgba(90,60,30,0.55)"; g.lineWidth = Math.max(1, u * 0.04); g.beginPath();
    for (let k = 0; k < 5; k++) { const cx = x + Math.sin(seed + k * 2.1) * W2 * 0.6, cy = y + Math.cos(seed * 1.3 + k) * H2 * 0.5; g.moveTo(cx - u * 0.2, cy); g.lineTo(cx, cy + u * 0.08); g.lineTo(cx + u * 0.18, cy - u * 0.05); }
    g.stroke();
  }
  if (cab) {   // 배추: 땅에 붙은 둥근 포기, 자랄수록 겉잎이 벌어지고 속이 노랗게 찬다
    for (let i = 0; i < n; i++) {
      const row = i % rows, col = Math.floor(i / rows), cols = Math.ceil(n / rows);
      const px = x + (cols > 1 ? (col / (cols - 1) - 0.5) * W2 * 1.15 : 0) + (row % 2 ? u * 0.3 : -u * 0.1), py = y - H2 * 0.55 + row * H2 * 0.55;
      const r = u * (0.12 + gr / 100 * 0.3) * (1 - wilt * 0.25), ripe = gr >= 100, lc = wilt ? "#9aa64a" : "#5f9f38";
      for (const [dx, rot] of [[-0.75, -0.7], [0.75, 0.7], [-0.35, -0.3], [0.35, 0.3]]) blob(g, px + dx * r, py - r * 0.55 + wilt * r * 0.3, r * 0.7, r * 0.95, lc, lw * 0.6, rot);
      blob(g, px, py - r * 0.75, r * 0.62, r * 0.85, gr >= 60 ? "#d9e7a0" : "#8cc85a", lw * 0.6, 0);
      if (ripe) blob(g, px, py - r * 0.95, r * 0.35, r * 0.4, "#f2e7a8", lw * 0.4, 0);
    }
  }
  if (mel) {   // 참외 (171장): 땅을 기는 넝쿨에 넓은 잎, 꽃 진 자리에 줄무늬 참외가 굵어지며 노랗게 익는다
    for (let i = 0; i < n; i++) {
      const row = i % rows, col = Math.floor(i / rows), cols = Math.ceil(n / rows);
      const px = x + (cols > 1 ? (col / (cols - 1) - 0.5) * W2 * 1.0 : 0) + (row % 2 ? u * 0.3 : -u * 0.1), py = y - H2 * 0.35 + row * H2 * 0.55;
      const sp = u * (0.25 + gr / 100 * 0.85) * (1 - wilt * 0.2), lc = wilt ? "#9aa64a" : "#5f9f38", lr = u * (0.1 + gr / 100 * 0.11), sway = Math.sin(now / 900 + i) * u * 0.03;
      const arms = [[-1, -0.35], [1, -0.2], [-0.45, 0.45], [0.6, 0.5]];
      for (const [c2, w2] of [[THEME.ink, u * 0.05 + lw * 1.2], ["#6a9a3a", u * 0.05]]) { g.strokeStyle = c2; g.lineWidth = w2; g.lineCap = "round"; g.beginPath(); for (const [ax, ay] of arms) { g.moveTo(px, py); g.quadraticCurveTo(px + ax * sp * 0.5, py + ay * sp * 0.2 - u * 0.15, px + ax * sp + sway, py + ay * sp * 0.45); } g.stroke(); }
      for (const [ax, ay] of arms) for (const f of [0.55, 1]) blob(g, px + ax * sp * f + sway, py + ay * sp * 0.45 * f - lr * 0.5, lr * 1.15, lr * 0.85, lc, lw * 0.55, ax * 0.5);
      blob(g, px, py - lr * 0.6, lr * 1.1, lr * 0.9, lc, lw * 0.55, 0);
      if (gr >= 30 && gr < 60) for (const [ax, ay] of [arms[0], arms[1]]) blob(g, px + ax * sp * 0.8, py + ay * sp * 0.36 - lr * 1.1, u * 0.07, u * 0.07, "#f6d84a", lw * 0.4, 0);
      if (gr >= 45) for (const [ax, ay] of [arms[2], arms[3]]) {
        const ms = u * (0.13 + (gr - 45) / 55 * 0.17), mx = px + ax * sp * 0.75, my = py + ay * sp * 0.34 + ms * 0.3, ripe = gr >= 100, mc = ripe ? "#f2c63a" : "#a8c85a";
        blob(g, mx, my, ms * 1.3, ms, mc, lw * 0.7, ax * 0.3);
        g.strokeStyle = ripe ? "rgba(255,250,225,0.9)" : "rgba(80,120,45,0.7)"; g.lineWidth = Math.max(1, ms * 0.17); g.beginPath();
        for (const k of [-0.5, 0, 0.5]) { g.moveTo(mx + k * ms * 1.2, my - ms * 0.85); g.quadraticCurveTo(mx + k * ms * 1.5, my, mx + k * ms * 1.2, my + ms * 0.85); } g.stroke();
        if (ripe) { g.fillStyle = "rgba(255,255,255,0.55)"; g.beginPath(); g.ellipse(mx - ms * 0.5, my - ms * 0.45, ms * 0.28, ms * 0.14, -0.4, 0, TAU); g.fill(); }
      }
    }
  }
  if (hob) {   // 호박 (182장): 굵은 넝쿨이 밭을 덮고 손바닥 같은 큰 잎, 노란 나팔꽃, 골이 진 둥근 호박이 푸르다 누렇게 익는다
    const k = Math.max(1, Math.ceil(n / 2));
    for (let i = 0; i < k; i++) {
      const px = x + (k > 1 ? (i / (k - 1) - 0.5) * W2 * 1.1 : 0), py = y - H2 * 0.1 + (i % 2 ? H2 * 0.3 : -H2 * 0.25);
      const sp = u * (0.3 + gr / 100 * 1.0) * (1 - wilt * 0.2), lc = wilt ? "#9aa64a" : "#4f8f34", lr = u * (0.12 + gr / 100 * 0.14), sway = Math.sin(now / 1000 + i) * u * 0.03;
      const arms = [[-1, -0.3], [1, -0.15], [-0.5, 0.5], [0.7, 0.45], [0.1, -0.6]];
      for (const [c2, w2] of [[THEME.ink, u * 0.07 + lw * 1.2], ["#5f8f30", u * 0.07]]) { g.strokeStyle = c2; g.lineWidth = w2; g.lineCap = "round"; g.beginPath(); for (const [ax, ay] of arms) { g.moveTo(px, py); g.quadraticCurveTo(px + ax * sp * 0.4, py + ay * sp * 0.25 + u * 0.12, px + ax * sp + sway, py + ay * sp * 0.45); } g.stroke(); }
      for (const [ax, ay] of arms) for (const f of [0.5, 1]) { const lx = px + ax * sp * f + sway, ly = py + ay * sp * 0.45 * f - lr * 0.5;
        blob(g, lx, ly, lr * 1.3, lr * 1.0, lc, lw * 0.55, ax * 0.4); g.strokeStyle = "rgba(220,240,200,0.6)"; g.lineWidth = Math.max(1, lr * 0.08); g.beginPath(); for (const a of [-0.9, 0, 0.9]) { g.moveTo(lx, ly + lr * 0.3); g.lineTo(lx + Math.sin(a) * lr * 0.9, ly - Math.cos(a) * lr * 0.6); } g.stroke(); }
      if (gr >= 25 && gr < 70) for (const [ax, ay] of [arms[0], arms[3]]) { const fx = px + ax * sp * 0.75, fy = py + ay * sp * 0.34 - lr * 1.2, fs = u * 0.1; g.fillStyle = "#f6c632"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.5; g.beginPath(); for (let q = 0; q < 5; q++) { const a = q / 5 * TAU - Math.PI / 2; g.lineTo(fx + Math.cos(a) * fs * 1.2, fy + Math.sin(a) * fs * 1.2); g.lineTo(fx + Math.cos(a + 0.63) * fs * 0.6, fy + Math.sin(a + 0.63) * fs * 0.6); } g.closePath(); g.fill(); g.stroke(); g.fillStyle = "#e08a1a"; g.beginPath(); g.arc(fx, fy, fs * 0.3, 0, TAU); g.fill(); }
      if (gr >= 40) for (const [ax, ay] of [arms[2], arms[1]]) {
        const ps = u * (0.14 + (gr - 40) / 60 * 0.26), mx = px + ax * sp * 0.7, my = py + ay * sp * 0.32 + ps * 0.35, ripe = gr >= 100, t = Math.min(1, (gr - 40) / 60), pc = ripe ? "#e8962a" : mixC("#7fa64a", "#d9a03a", t);
        for (const dx of [-0.55, 0.55, 0]) blob(g, mx + dx * ps, my, ps * (dx ? 0.62 : 0.7), ps * 0.78, pc, lw * 0.7, 0);
        g.strokeStyle = ripe ? "rgba(150,70,10,0.6)" : "rgba(70,100,40,0.5)"; g.lineWidth = Math.max(1, ps * 0.09); g.beginPath(); for (const dx of [-0.3, 0.3]) { g.moveTo(mx + dx * ps, my - ps * 0.7); g.quadraticCurveTo(mx + dx * ps * 1.4, my, mx + dx * ps, my + ps * 0.72); } g.stroke();
        g.strokeStyle = THEME.ink; g.lineWidth = lw * 1.6; g.beginPath(); g.moveTo(mx, my - ps * 0.7); g.lineTo(mx + ps * 0.12, my - ps * 1.0); g.stroke(); g.strokeStyle = "#6a7a2a"; g.lineWidth = lw * 0.9; g.stroke();
        if (ripe) { g.fillStyle = "rgba(255,240,200,0.55)"; g.beginPath(); g.ellipse(mx - ps * 0.35, my - ps * 0.35, ps * 0.2, ps * 0.1, -0.4, 0, TAU); g.fill(); }
      }
    }
  }
  if (bean && !cab && !mel && !hob) {   // 콩: 둥근 잎이 덤불처럼 퍼지고, 여물면 꼬투리가 달린다
    for (let i = 0; i < n; i++) {
      const row = i % rows, col = Math.floor(i / rows), cols = Math.ceil(n / rows);
      const px = x + (cols > 1 ? (col / (cols - 1) - 0.5) * W2 * 1.15 : 0) + (row % 2 ? u * 0.3 : -u * 0.1), py = y - H2 * 0.55 + row * H2 * 0.55;
      const h = u * (0.2 + gr / 100 * 0.8) * (1 - wilt * 0.35), ripe = gr >= 100, sway = Math.sin(now / 800 + i) * u * 0.04;
      for (const [c2, w2] of [[THEME.ink, u * 0.08 + lw * 1.4], ["#5f9f38", u * 0.08]]) { g.strokeStyle = c2; g.lineWidth = w2; g.lineCap = "round"; g.beginPath(); g.moveTo(px, py); g.lineTo(px + sway, py - h); g.stroke(); }
      const lc = wilt ? "#9aa64a" : ripe ? "#a3b04a" : "#6fb444", r = u * (0.12 + gr / 100 * 0.16);
      for (const [dx, dy, rot] of [[-0.7, 0.35, -0.6], [0.7, 0.35, 0.6], [0, -0.1, 0]]) blob(g, px + sway + dx * r * 1.4, py - h + dy * r * 1.4 + wilt * r * 0.6, r, r * 0.75, lc, lw * 0.6, rot + wilt * 0.5 * Math.sign(dx || 1));
      if (cot && gr >= 55) for (const [dx, dy] of [[-0.3, -0.15], [0.32, -0.05], [0.02, -0.55]]) { const rr = u * (gr >= 100 ? 0.17 : 0.1); if (gr >= 100) { for (const [ox, oy] of [[-0.5, 0], [0.5, 0], [0, -0.55], [0, 0.3]]) blob(g, px + sway + dx * u + ox * rr, py - h * 0.75 + dy * u + oy * rr, rr * 0.75, rr * 0.7, "#fbfaf4", lw * 0.45, 0); } else blob(g, px + sway + dx * u, py - h * 0.75 + dy * u, rr * 0.7, rr, "#9cc05a", lw * 0.5, dx); }   // 목화: 초록 다래가 터지면 하얀 솜송이 (161장)
      else if (gr >= 60) for (const dx of [-0.25, 0.3]) blob(g, px + dx * u, py - h * 0.45, u * 0.06, u * 0.2, ripe ? "#c9b25a" : "#8cc85a", lw * 0.5, dx);
    }
  }
  if (okc) for (let i = 0; i < n; i++) {   // 옥수수 (201장): 키 큰 대 하나에 긴 잎이 늘어지고, 여물면 수염 난 이삭과 꼭대기 개꼬리
    const row = i % rows, col = Math.floor(i / rows), cols = Math.ceil(n / rows);
    const px = x + (cols > 1 ? (col / (cols - 1) - 0.5) * W2 * 1.15 : 0) + (row % 2 ? u * 0.3 : -u * 0.1), py = y - H2 * 0.55 + row * H2 * 0.55;
    const h = u * (0.3 + gr / 100 * 2.1) * (1 - wilt * 0.25), ripe = gr >= 100, sway = Math.sin(now / 900 + i * 1.3) * u * 0.05, tx = px + sway, ty = py - h;
    const sc = ripe ? "#b9a24a" : wilt ? "#9aa64a" : "#5f9f38";
    g.lineCap = "round";
    for (const [c2, w2] of [[THEME.ink, u * 0.12 + lw * 1.4], [sc, u * 0.12]]) { g.strokeStyle = c2; g.lineWidth = w2; g.beginPath(); g.moveTo(px, py); g.quadraticCurveTo(px, py - h * 0.5, tx, ty); g.stroke(); }
    for (let k = 0; k < 3; k++) { const ly = py - h * (0.3 + k * 0.22), side = k % 2 ? 1 : -1, lx = px + sway * (0.3 + k * 0.2);
      inked(g, ripe ? "#c8b45a" : "#6fb444", lw * 0.6, (c) => { c.moveTo(lx, ly); c.quadraticCurveTo(lx + side * u * 0.45, ly - u * 0.3, lx + side * u * 0.7, ly + u * 0.12 + wilt * u * 0.2); c.quadraticCurveTo(lx + side * u * 0.4, ly - u * 0.08, lx, ly + u * 0.05); }); }
    if (gr >= 60) { const cx2 = px + sway * 0.5 + u * 0.12, cy2 = py - h * 0.55;   // 이삭: 초록 껍질에 붉은 수염
      blob(g, cx2, cy2, u * 0.11, u * 0.28, ripe ? "#d6c06a" : "#8cc85a", lw * 0.7, 0.25);
      if (ripe) { g.fillStyle = "#f2c63a"; g.beginPath(); g.ellipse(cx2 + u * 0.03, cy2 - u * 0.05, u * 0.06, u * 0.17, 0.25, 0, TAU); g.fill(); }
      g.strokeStyle = ripe ? "#7a4a26" : "#c0605a"; g.lineWidth = Math.max(1, u * 0.025); g.beginPath(); for (const a of [-0.3, 0, 0.3]) { g.moveTo(cx2 + u * 0.06, cy2 - u * 0.26); g.lineTo(cx2 + u * (0.12 + a * 0.3), cy2 - u * 0.42); } g.stroke(); }
    if (gr >= 45) { g.strokeStyle = ripe ? "#a88a3a" : "#c9b86a"; g.lineWidth = Math.max(1, u * 0.035); g.beginPath(); for (const a of [-0.6, -0.2, 0.2, 0.6]) { g.moveTo(tx, ty); g.quadraticCurveTo(tx + a * u * 0.2, ty - u * 0.25, tx + a * u * 0.35, ty - u * 0.1); } g.stroke(); }   // 개꼬리
  }
  if (gam) for (let i = 0; i < n; i++) {   // 감자 (210장): 낮게 퍼진 둥근 잎 포기, 자라면 흰·보랏빛 꽃, 여물면 잎이 누렇고 흙 위로 감자알이 빼꼼
    const row = i % rows, col = Math.floor(i / rows), cols = Math.ceil(n / rows);
    const px = x + (cols > 1 ? (col / (cols - 1) - 0.5) * W2 * 1.15 : 0) + (row % 2 ? u * 0.3 : -u * 0.1), py = y - H2 * 0.55 + row * H2 * 0.55;
    const ripe = gr >= 100, r = u * (0.1 + gr / 100 * 0.2), lc = ripe ? "#b8a850" : wilt ? "#9aa64a" : "#4f9a3a", sway = Math.sin(now / 1100 + i) * u * 0.02;
    for (const [dx, dy] of [[-0.55, 0.1], [0.55, 0.1], [-0.3, -0.35], [0.3, -0.35], [0, -0.1]]) blob(g, px + sway + dx * r * 1.5, py - r * 0.6 + dy * r * 1.5, r * 0.7, r * 0.55, lc, lw * 0.55, dx);
    if (ripe) for (const [dx, dy] of [[-0.32, 0.2], [0.3, 0.22], [0.0, 0.3]]) inked(g, "#d8b47a", lw * 0.5, (c) => c.ellipse(px + dx * u, py + dy * u, u * 0.15, u * 0.11, dx, 0, TAU));   // 흙 위로 빼꼼한 감자알
    if (gr >= 55 && !ripe) for (const [dx, dy] of [[-0.2, -0.9], [0.25, -0.8]]) { const fx = px + sway + dx * u, fy = py + dy * r * 1.5 - r * 0.6; g.fillStyle = i % 2 ? "#f4f0f8" : "#c8a8e0"; for (let k = 0; k < 5; k++) { const a = k * TAU / 5; g.beginPath(); g.arc(fx + Math.cos(a) * u * 0.04, fy + Math.sin(a) * u * 0.04, u * 0.035, 0, TAU); g.fill(); } g.fillStyle = "#f2c63a"; g.beginPath(); g.arc(fx, fy, u * 0.02, 0, TAU); g.fill(); }
  }
  if (deul) for (let i = 0; i < n; i++) {   // 들깨 (215장): 곧은 네모 줄기에 넓은 톱니 깻잎이 마주 나고, 여물면 잎이 누렇고 끝에 갈색 씨송이
    const row = i % rows, col = Math.floor(i / rows), cols = Math.ceil(n / rows);
    const px = x + (cols > 1 ? (col / (cols - 1) - 0.5) * W2 * 1.15 : 0) + (row % 2 ? u * 0.3 : -u * 0.1), py = y - H2 * 0.55 + row * H2 * 0.55;
    const ripe = gr >= 100, h = u * (0.25 + gr / 100 * 0.75), sway = Math.sin(now / 1200 + i * 1.3) * u * 0.03, lc = ripe ? "#b8a24a" : wilt ? "#8fa04a" : "#3f8a3a";
    g.strokeStyle = ripe ? "#7a6a3a" : "#4a7a34"; g.lineWidth = Math.max(1, u * 0.05); g.beginPath(); g.moveTo(px, py); g.lineTo(px + sway, py - h); g.stroke();
    const pairs = Math.max(1, Math.round(gr / 30));
    for (let k = 0; k < pairs; k++) { const ly = py - h * (0.25 + k * 0.22), lr = u * (0.27 - k * 0.035) * (0.6 + gr / 250);
      for (const sd of [-1, 1]) inked(g, lc, lw * 0.5, (c) => { const bx = px + sway * (0.3 + k * 0.2), tipx = bx + sd * lr * 1.6, tipy = ly - lr * 0.4; c.moveTo(bx, ly); c.quadraticCurveTo(bx + sd * lr * 0.8, ly - lr * 0.9, tipx, tipy); c.lineTo(tipx - sd * lr * 0.2, tipy + lr * 0.15); c.lineTo(tipx - sd * lr * 0.1, tipy + lr * 0.3); c.quadraticCurveTo(bx + sd * lr * 0.8, ly + lr * 0.5, bx, ly); }); }
    if (gr >= 60) { const tx = px + sway, ty = py - h; inked(g, ripe ? "#8a6a3a" : "#d8e0c8", lw * 0.5, (c) => c.ellipse(tx, ty - u * 0.1, u * 0.06, u * 0.16, 0, 0, TAU)); if (!ripe) { g.fillStyle = "#f4f0ff"; for (let k = 0; k < 4; k++) { g.beginPath(); g.arc(tx + (k % 2 ? 1 : -1) * u * 0.05, ty - u * (0.04 + k * 0.06), u * 0.025, 0, TAU); g.fill(); } } }
  }
  if (gog) for (let i = 0; i < n; i++) {   // 고구마 (276장): 땅을 기는 자줏빛 덩굴에 하트꼴 잎, 다 들면 잎이 누렇고 흙 위로 붉은 알이 빼꼼
    const row = i % rows, col = Math.floor(i / rows), cols = Math.ceil(n / rows);
    const px = x + (cols > 1 ? (col / (cols - 1) - 0.5) * W2 * 1.15 : 0) + (row % 2 ? u * 0.3 : -u * 0.1), py = y - H2 * 0.55 + row * H2 * 0.55;
    const ripe = gr >= 100, len = u * (0.2 + gr / 100 * 0.7), lc = ripe ? "#c0a84a" : wilt ? "#8fa04a" : "#3f8a3a", sway = Math.sin(now / 1300 + i) * u * 0.02, dir = i % 2 ? 1 : -1;
    g.strokeStyle = "#7a3a5a"; g.lineWidth = Math.max(1, u * 0.045); g.lineCap = "round"; g.beginPath(); g.moveTo(px, py); g.quadraticCurveTo(px + dir * len * 0.5, py - u * 0.25, px + dir * len + sway, py - u * 0.05); g.stroke();
    const leaves = Math.max(2, Math.round(2 + gr / 30));
    for (let k = 0; k < leaves; k++) { const t = (k + 0.5) / leaves, lx = px + dir * len * t + sway * t, ly = py - u * 0.2 * Math.sin(t * Math.PI) - u * 0.08, lr = u * (0.12 + gr / 100 * 0.06);
      inked(g, lc, lw * 0.5, (c) => { c.moveTo(lx, ly + lr); c.bezierCurveTo(lx - lr * 1.3, ly, lx - lr * 0.6, ly - lr * 1.1, lx, ly - lr * 0.45); c.bezierCurveTo(lx + lr * 0.6, ly - lr * 1.1, lx + lr * 1.3, ly, lx, ly + lr); }); }
    if (ripe) for (const [dx, dy] of [[-0.25, 0.22], [0.28, 0.2]]) inked(g, "#b0405a", lw * 0.5, (c) => c.ellipse(px + dx * u, py + dy * u, u * 0.2, u * 0.1, dx * 1.5, 0, TAU));   // 흙 위로 빼꼼한 붉은 고구마
  }
  if (mu) for (let i = 0; i < n; i++) {   // 무 (244장): 땅에서 하얀 어깨가 솟고 위로 푸른 무청이 부채처럼 퍼진다
    const row = i % rows, col = Math.floor(i / rows), cols = Math.ceil(n / rows);
    const px = x + (cols > 1 ? (col / (cols - 1) - 0.5) * W2 * 1.15 : 0) + (row % 2 ? u * 0.3 : -u * 0.1), py = y - H2 * 0.55 + row * H2 * 0.55;
    const k = gr / 100, sway = Math.sin(now / 1200 + i * 1.7) * u * 0.03, lc = wilt ? "#8fa04a" : "#3f8f3a";
    if (gr >= 35) inked(g, "#f2f0e4", lw * 0.55, (c) => c.ellipse(px, py - u * 0.05, u * (0.08 + k * 0.1), u * (0.06 + k * 0.12), 0, 0, TAU));   // 흙 위로 솟은 무 어깨
    if (gr >= 35) { g.fillStyle = "rgba(140,190,90,0.7)"; g.beginPath(); g.ellipse(px, py - u * (0.1 + k * 0.08), u * (0.06 + k * 0.07), u * 0.035, 0, 0, TAU); g.fill(); }
    const L = u * (0.2 + k * 0.5);
    for (const a of [-0.9, -0.45, 0, 0.45, 0.9]) inked(g, lc, lw * 0.5, (c) => { const bx = px, by = py - u * (0.05 + k * 0.15), tx = bx + Math.sin(a) * L + sway, ty = by - Math.cos(a) * L; c.moveTo(bx, by); c.quadraticCurveTo((bx + tx) / 2 - Math.cos(a) * u * 0.08, (by + ty) / 2 - u * 0.04, tx, ty); c.quadraticCurveTo((bx + tx) / 2 + Math.cos(a) * u * 0.08, (by + ty) / 2 + u * 0.04, bx, by); });
  }
  for (let i = 0; i < (bean || okc || gam || deul || mu ? 0 : n); i++) {   // 포기: 줄기 세 대가 부채처럼, 뒷줄부터
    const row = i % rows, col = Math.floor(i / rows), cols = Math.ceil(n / rows);
    const px = x + (cols > 1 ? (col / (cols - 1) - 0.5) * W2 * 1.15 : 0) + (row % 2 ? u * 0.3 : -u * 0.1), py = y - H2 * 0.55 + row * H2 * 0.55;
    const h = u * (0.3 + gr / 100 * 1.3) * (1 - wilt * 0.3), ripe = gr >= 100;
    for (let k = -1; k <= 1; k++) {
      const sway = Math.sin(now / 700 + i * 1.7 + k) * u * 0.06 + wilt * k * u * 0.25, tx = px + k * u * 0.22 + sway, ty = py - h * (k ? 0.85 : 1);
      g.lineCap = "round";
      for (const [c2, w2] of [[THEME.ink, u * 0.1 + lw * 1.4], [mem ? (ripe ? "#8a4a3a" : gr >= 30 ? "#c0605a" : "#7aa848") : bor ? (ripe ? "#c9a84a" : "#4f9a3a") : ripe ? "#b8a24a" : wilt ? "#9aa64a" : "#5f9f38", u * 0.1]]) { g.strokeStyle = c2; g.lineWidth = w2; g.beginPath(); g.moveTo(px + k * u * 0.05, py); g.quadraticCurveTo(px + k * u * 0.1, py - h * 0.5, tx, ty); g.stroke(); }
      if (!ripe && gr < 70) blob(g, tx + k * u * 0.12, ty + h * 0.25, u * 0.2, u * 0.07, "#7cbc48", lw * 0.6, k * 0.7 || 0.4);
      if (mem) {   // 메밀 (190장): 붉은 줄기 끝에 하얀 꽃송이가 소복, 여물면 세모난 까만 낟알
        if (gr >= 30 && !ripe) { for (const [ox, oy] of [[0, 0], [-0.13, 0.08], [0.13, 0.06], [0, -0.1], [-0.07, -0.05], [0.08, -0.04]]) { g.fillStyle = gr < 95 ? "#fbfaf4" : "#e8e0d0"; g.strokeStyle = "rgba(120,100,90,0.6)"; g.lineWidth = lw * 0.35; g.beginPath(); g.arc(tx + ox * u, ty + oy * u, u * 0.075, 0, TAU); g.fill(); g.stroke(); } g.fillStyle = "#f2a0b0"; g.beginPath(); g.arc(tx, ty, u * 0.03, 0, TAU); g.fill(); }
        else if (ripe) { g.fillStyle = "#3a2a22"; for (const [ox, oy] of [[0, 0], [-0.13, 0.08], [0.13, 0.06], [0, -0.12]]) { g.beginPath(); g.moveTo(tx + ox * u, ty + oy * u - u * 0.11); g.lineTo(tx + ox * u + u * 0.1, ty + oy * u + u * 0.07); g.lineTo(tx + ox * u - u * 0.1, ty + oy * u + u * 0.07); g.closePath(); g.fill(); } }
      } else if (bor && gr >= 55) {   // 보리 (197장): 통통한 이삭에 긴 까끄라기가 비죽비죽
        const hx = tx + (ripe ? u * 0.08 * (k || 1) : 0), hy = ty - u * 0.12, col = ripe ? "#e2c25a" : "#9cc65a";
        blob(g, hx, hy, u * 0.1, u * 0.26, col, lw * 0.7, ripe ? 0.35 * (k || 1) : 0.05 * k);
        g.strokeStyle = ripe ? "rgba(150,120,50,0.9)" : "rgba(90,140,60,0.9)"; g.lineWidth = Math.max(1, u * 0.025); g.beginPath();
        for (let a = -2; a <= 2; a++) { g.moveTo(hx + a * u * 0.04, hy - u * 0.18); g.lineTo(hx + a * u * 0.09 + (ripe ? u * 0.1 * (k || 1) : 0), hy - u * 0.6); }
        g.stroke();
      } else if (gr >= 55) {   // 이삭: 여물수록 누렇게, 고개를 숙인다
        const hx = tx + (ripe ? u * 0.16 * (k || 1) : 0), hy = ty + (ripe ? u * 0.1 : -u * 0.12);
        blob(g, hx, hy, u * 0.12, u * (ripe ? 0.32 : 0.22), ripe ? "#e7bf45" : "#a9c25a", lw * 0.7, ripe ? 0.8 * (k || 1) : 0.1 * k);
      }
    }
  }
  if (fd["덮개"]) {   // 거적: 네 귀퉁이 말뚝에 걸친 누런 풀 깔개, 엮은 줄이 비스듬히 지나고 가운데가 살짝 처진다
    const cw = W2 * 0.92, ch = H2 * 0.78, lift = u * 0.42;
    g.save();
    for (const [sx, sy] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) { g.strokeStyle = THEME.ink; g.lineWidth = lw; g.beginPath(); g.moveTo(x + sx * cw, y + sy * ch); g.lineTo(x + sx * cw, y + sy * ch - lift); g.stroke(); }
    g.beginPath();
    g.moveTo(x - cw, y - ch - lift); g.quadraticCurveTo(x, y - ch - lift * 0.55, x + cw, y - ch - lift);
    g.quadraticCurveTo(x + cw * 1.03, y, x + cw, y + ch - lift);
    g.quadraticCurveTo(x, y + ch - lift * 0.5, x - cw, y + ch - lift);
    g.quadraticCurveTo(x - cw * 1.03, y, x - cw, y - ch - lift); g.closePath();
    g.fillStyle = "rgba(214,180,104,0.88)"; g.fill(); g.strokeStyle = THEME.ink; g.lineWidth = lw; g.stroke();
    g.clip();
    g.strokeStyle = "rgba(140,104,48,0.6)"; g.lineWidth = Math.max(1, u * 0.04); g.beginPath();
    for (let k = -6; k <= 6; k++) { const ox = x + k * cw / 4; g.moveTo(ox - ch, y - ch - lift); g.lineTo(ox + ch, y + ch); }
    g.stroke();
    g.strokeStyle = "rgba(255,240,190,0.45)"; g.beginPath();
    for (let k = -2; k <= 2; k++) { g.moveTo(x - cw, y + k * ch / 2.6 - lift * 0.7); g.quadraticCurveTo(x, y + k * ch / 2.6 - lift * 0.4, x + cw, y + k * ch / 2.6 - lift * 0.7); }
    g.stroke(); g.restore();
    if (S.wx && S.wx.hail) { g.fillStyle = "rgba(245,250,255,0.95)"; for (let k = 0; k < 7; k++) { const a = seed + k * 2.3; g.beginPath(); g.arc(x + Math.sin(a) * cw * 0.8, y + Math.cos(a * 1.4) * ch * 0.7 - lift * 0.6, u * 0.06, 0, TAU); g.fill(); } }
  }
  if (fd["김"]) drawKimWeeds(fd["김"], x, y, u, lw, g, now, W2, H2, seed);   // 김 (188장)
  if (fd["진딧물"] || (fd["무당벌레"] ?? -1) >= (S.clockDay || 0)) {   // 진딧물 낀 잎의 검은 점들과 잎을 기어다니는 빨간 무당벌레 (308장)
    const t = now / 1000;
    if (fd["진딧물"]) { g.fillStyle = "rgba(40,45,25,0.75)"; for (let k = 0; k < 26; k++) { const a = seed * 3 + k * 1.91; g.beginPath(); g.arc(x + Math.sin(a) * W2 * 0.8, y + Math.cos(a * 1.3) * H2 * 0.7 - u * 0.25, Math.max(0.8, u * 0.028), 0, TAU); g.fill(); } }
    if ((fd["무당벌레"] ?? -1) >= (S.clockDay || 0)) for (let k = 0; k < 3; k++) { const a = seed + k * 2.1 + t * 0.3, lx = x + Math.sin(a) * W2 * 0.6, ly = y + Math.cos(a * 1.2) * H2 * 0.5 - u * 0.25;
      g.fillStyle = "#d8352a"; g.beginPath(); g.ellipse(lx, ly, u * 0.07, u * 0.055, a, 0, TAU); g.fill(); g.fillStyle = "#1b1b1b"; g.beginPath(); g.arc(lx + Math.cos(a) * u * 0.06, ly + Math.sin(a) * u * 0.05, u * 0.03, 0, TAU); g.fill(); for (const o of [-1, 1]) { g.beginPath(); g.arc(lx + o * u * 0.025, ly + u * 0.01, u * 0.012, 0, TAU); g.fill(); } }
  }
  if (fd["부추포기"]) for (let k = 0; k < fd["부추포기"]; k++) drawChives(g, x - W2 * 0.85 + k * u * 0.38, y - H2 * 0.55 + k * u * 0.05, u * 0.6, lw * 0.7, 1, now / 1000 + k);   // 밭가 부추 (567장)
  if (fd["고슴도치"] || fd["고슴도치집"]) {   // 고슴도치와 마른풀 잠자리 (565장)
    const hx = x + W2 * 0.72, hy = y + H2 * 0.55;
    if (fd["고슴도치집"]) { g.fillStyle = "#c9a85c"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.6; g.beginPath(); g.ellipse(hx, hy, u * 0.6, u * 0.36, 0, Math.PI, 0); g.closePath(); g.fill(); g.stroke(); g.strokeStyle = "rgba(120,90,40,0.7)"; g.lineWidth = lw * 0.4; g.beginPath(); for (let k = -3; k <= 3; k++) { g.moveTo(hx + k * u * 0.14, hy); g.lineTo(hx + k * u * 0.17, hy - u * 0.3 + Math.abs(k) * u * 0.05); } g.stroke(); }
    if (fd["고슴도치"] === 1) { const t = now / 1000, a = seed + t * 0.12; drawHedgehog(g, x + Math.sin(a) * W2 * 0.55, y + Math.cos(a * 1.3) * H2 * 0.45, u * 0.7, lw * 0.9, Math.cos(a) > 0 ? 1 : -1, false); }
    else if (fd["고슴도치"] === 2) drawHedgehog(g, hx, hy - u * 0.12, u * 0.45, lw * 0.8, 1, true);
  }
  if (fd["땅강아지길"]) drawMoleCricketTrail(x, y, u, lw, g, now, W2, H2, seed);   // 땅강아지 길 (656장)
  if (fd["두더지"] || fd["바람개비"]) drawMoleField(fd, x, y, u, lw, g, now, W2, H2, seed);   // 두더지 흙더미·바람개비 (162장)
  if (bor && fd["들뜸"]) {   // 들뜬 보리밭: 얼어 부푼 흙덩이 (197장)
    g.fillStyle = "#8a6a48"; g.strokeStyle = "rgba(60,40,20,0.6)"; g.lineWidth = lw * 0.5;
    for (let k = 0; k < 3 + fd["들뜸"] * 3; k++) { const a = seed + k * 2.1; g.beginPath(); g.ellipse(x + Math.sin(a) * W2 * 0.75, y + Math.cos(a * 1.7) * H2 * 0.6, u * 0.16, u * 0.1, a, 0, TAU); g.fill(); g.stroke(); }
  }
  if (winter && n && !fd["온실"]) { g.fillStyle = bor ? "rgba(240,246,255,0.22)" : "rgba(240,246,255,0.45)"; g.beginPath(); g.ellipse(x, y, W2, H2, 0, 0, TAU); g.fill(); }
  if (fd["온실"]) {   // 유리 온실: 나무틀 박공 지붕에 유리를 끼웠다. 볕이 번쩍이고, 겨울엔 지붕 끝에 눈, 안은 김이 서린다
    const cw = W2 * 1.02, ch = H2 * 0.9, hgt = u * 1.0, rid = u * 1.9;
    const P = (px, py, up) => [x + px * cw, y + py * ch - up];
    const fl = P(-1, 1, 0), fr = P(1, 1, 0), bl = P(-1, -1, 0), br = P(1, -1, 0);
    const ftl = P(-1, 1, hgt), ftr = P(1, 1, hgt), btl = P(-1, -1, hgt), btr = P(1, -1, hgt), rl = P(-1, 0, hgt + rid), rr = P(1, 0, hgt + rid);
    g.save();
    const pane = (pts, a) => { g.beginPath(); g.moveTo(pts[0][0], pts[0][1]); for (const q of pts.slice(1)) g.lineTo(q[0], q[1]); g.closePath(); g.fillStyle = `rgba(200,235,245,${a})`; g.fill(); g.strokeStyle = "#7a5228"; g.lineWidth = Math.max(1.5, lw * 0.9); g.stroke(); };
    pane([bl, br, btr, btl], 0.16); pane([btl, btr, rr, rl], 0.22);   // 뒷벽·뒷지붕
    pane([fl, fr, ftr, ftl], 0.2); pane([ftl, ftr, rr, rl], 0.42);   // 앞벽·앞지붕
    pane([fl, bl, btl, rl, ftl], 0.14); pane([fr, br, btr, rr, ftr], 0.18);   // 옆벽
    g.strokeStyle = "#7a5228"; g.lineWidth = Math.max(1, lw * 0.6); g.beginPath();   // 유리 칸 나무살
    for (let k = 1; k < 4; k++) { const t = k / 4, ax = fl[0] + (fr[0] - fl[0]) * t; g.moveTo(ax, fl[1]); g.lineTo(ax, ftl[1]); g.lineTo(rl[0] + (rr[0] - rl[0]) * t, rl[1]); }
    g.stroke();
    const sh = (now / 3000) % 1;   // 지나가는 볕
    g.strokeStyle = "rgba(255,255,255,0.75)"; g.lineWidth = Math.max(2, u * 0.08); g.beginPath();
    const sx = ftl[0] + (ftr[0] - ftl[0]) * sh; g.moveTo(sx, ftl[1] - u * 0.05); g.lineTo(sx + u * 0.4, rl[1] + u * 0.1); g.stroke();
    if (winter) { g.fillStyle = "rgba(250,253,255,0.95)"; g.beginPath(); g.moveTo(rl[0], rl[1]); g.lineTo(rr[0], rr[1]); g.lineTo(rr[0] - u * 0.1, rr[1] + u * 0.22); g.lineTo(rl[0] + u * 0.1, rl[1] + u * 0.22); g.closePath(); g.fill();
      g.fillStyle = "rgba(255,255,255,0.18)"; g.beginPath(); g.ellipse(x, y - hgt * 0.6, cw * 0.8, ch * 0.9, 0, 0, TAU); g.fill(); }
    g.restore();
  }
  if (n && gr < 100 && S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 9) {   // 가까이 오면 자란 만큼 고리
    const cx = x + W2 + u * 0.2, cy = y - H2 - u * 0.2, r = u * 0.32;
    g.lineWidth = Math.max(2, u * 0.09); g.strokeStyle = "rgba(0,0,0,0.35)"; g.beginPath(); g.arc(cx, cy, r, 0, TAU); g.stroke();
    g.strokeStyle = "#f2d16a"; g.beginPath(); g.arc(cx, cy, r, -Math.PI / 2, -Math.PI / 2 + TAU * gr / 100); g.stroke();
    if (wet < 25 && !winter) { const im = iconCanvas("__water"); if (im) { g.globalAlpha = 0.6 + 0.4 * Math.sin(now / 250); g.drawImage(im, cx - r * 0.7, cy - r * 0.8, r * 1.4, r * 1.6); g.globalAlpha = 1; } }   // 목마르다: 물방울이 깜빡인다
  }
}
// 물독: 땅에 반쯤 묻은 큰 독. 물이 찬 만큼 입구에 물이 보인다 (inv = {"물": 0~200})
function drawJar(st, x, y, u, lw, g, now) {
  const wv = (st[5] || {})["물"] || 0, k = Math.min(1, wv / 200);
  groundShadow(g, x + u * 0.1, y, u * 0.95, u * 0.3);
  g.save(); g.translate(x, y);
  inked(g, "#a8683a", lw, (c) => { c.moveTo(-u * 0.45, -u * 1.55); c.quadraticCurveTo(-u * 1.05, -u * 1.0, -u * 0.8, -u * 0.25); c.quadraticCurveTo(-u * 0.6, u * 0.12, 0, u * 0.12); c.quadraticCurveTo(u * 0.6, u * 0.12, u * 0.8, -u * 0.25); c.quadraticCurveTo(u * 1.05, -u * 1.0, u * 0.45, -u * 1.55); c.closePath(); });
  g.fillStyle = "rgba(255,230,190,0.25)"; g.beginPath(); g.ellipse(-u * 0.4, -u * 0.95, u * 0.14, u * 0.3, -0.3, 0, TAU); g.fill();
  g.strokeStyle = "rgba(70,36,14,0.55)"; g.lineWidth = Math.max(1, u * 0.05); g.beginPath(); g.moveTo(-u * 0.85, -u * 0.75); g.quadraticCurveTo(0, -u * 0.6, u * 0.85, -u * 0.75); g.stroke();
  blob(g, 0, -u * 1.55, u * 0.55, u * 0.17, "#8a4a26", lw);
  blob(g, 0, -u * 1.53, u * 0.42, u * 0.11, k > 0.02 ? (k > 0.5 ? "#5aa6d6" : "#7cb6d2") : "#4a2a14", 0);
  if (k > 0.02) { g.fillStyle = "rgba(255,255,255,0.6)"; g.beginPath(); g.ellipse(-u * 0.12, -u * 1.56, u * 0.12, u * 0.03, 0, 0, TAU); g.fill(); }
  if ((st[5] || {})["메기"]) {   // 메기 독 (303장): 물 위로 넓적한 머리와 긴 수염. 땅이 흔들리려 하면 퍼덕퍼덕 물을 튀긴다
    const qk = S.wx && S.wx.quake, sh = qk ? Math.sin(now / 60) * u * 0.08 : Math.sin(now / 1800 + st[0]) * u * 0.05, hx = u * 0.08 + sh, hy = -u * 1.55 - (qk ? Math.abs(Math.sin(now / 90)) * u * 0.12 : 0);
    g.fillStyle = "#4b4a3e"; g.beginPath(); g.ellipse(hx, hy, u * 0.2, u * 0.08, 0, Math.PI, TAU); g.fill();
    g.fillStyle = "#f2efe2"; g.beginPath(); g.arc(hx - u * 0.1, hy - u * 0.03, u * 0.025, 0, TAU); g.fill(); g.beginPath(); g.arc(hx + u * 0.1, hy - u * 0.03, u * 0.025, 0, TAU); g.fill();
    g.strokeStyle = "#2f2e26"; g.lineWidth = Math.max(0.8, u * 0.022); for (const sd of [-1, 1]) { const w0 = Math.sin(now / 400 + sd) * u * 0.05; g.beginPath(); g.moveTo(hx + sd * u * 0.13, hy); g.quadraticCurveTo(hx + sd * u * 0.32, hy - u * 0.02 + w0, hx + sd * u * 0.42, hy + u * 0.08 + w0); g.stroke(); }
    if (qk) { g.fillStyle = "rgba(190,225,245,0.9)"; for (let i = 0; i < 5; i++) { const a = now / 120 + i * 1.3; g.beginPath(); g.arc(hx + Math.cos(a) * u * 0.35, hy - Math.abs(Math.sin(a * 1.7)) * u * 0.35, u * 0.035, 0, TAU); g.fill(); } }
  }
  if ((st[5] || {})["우렁이"]) { const a = Math.sin(now / 5000 + st[0]) * 0.5; drawUrungSnail(g, Math.cos(a) * u * 0.42, -u * 1.62 + Math.sin(a) * u * 0.06, u * 0.32, lw, now, Math.cos(a) > 0 ? 1 : -1); }   // 우렁각시 (189장)
  g.restore();
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 9) worldLabel(`물독 ${Math.round(wv)}`, x, y - u * 2.2, u, "#cfe8ff");
}
// 잔칫상: 돌 받침 위 통나무 상. 올린 음식이 그릇째 보이고, 잔치가 열리면 줄에 단 천 조각이 나부끼고 김이 오른다
function drawFeastTable(st, x, y, u, lw, g, now) {
  const fi = st[5] || {}, on = (fi["잔치"] || 0) > 0;
  const dishes = Object.entries(fi).filter(([k, n]) => k !== "잔치" && n > 0).sort((a, b) => b[1] - a[1]);
  const s = cachedSprite("feastTable", 4.4, 2.4, 2.2, 2.0, (c, uu) => {
    const l = lineW(uu);
    groundShadow(c, uu * 0.1, 0, uu * 2.0, uu * 0.45);
    for (const bx of [-1.45, 1.45]) rockAt(c, bx * uu, -uu * 0.15, uu * 0.42, uu * 0.3, l);
    inked(c, "#b9864e", l, (p) => rrect(p, -uu * 1.95, -uu * 0.85, uu * 3.9, uu * 0.5, uu * 0.18));
    c.strokeStyle = "rgba(90,56,24,0.55)"; c.lineWidth = l * 0.6; c.beginPath(); c.moveTo(-uu * 1.8, -uu * 0.62); c.quadraticCurveTo(0, -uu * 0.55, uu * 1.8, -uu * 0.64); c.stroke();
    for (const ex of [-1.95, 1.95]) blob(c, ex * uu, -uu * 0.6, uu * 0.1, uu * 0.24, "#d9a86a", l * 0.7);   // 통나무 나이테
  });
  blit(s, x, y);
  dishes.slice(0, 5).forEach(([it, n], i) => {   // 그릇과 음식
    const bx = x + u * (-1.45 + i * 0.72), by = y - u * 0.95;
    blob(g, bx, by + u * 0.05, u * 0.3, u * 0.12, "#a8683a", lw * 0.7);
    const im = iconCanvas(it); if (im) g.drawImage(im, bx - u * 0.28, by - u * 0.5, u * 0.56, u * 0.56);
    if (n > 1) { g.fillStyle = "rgba(0,0,0,0.5)"; g.font = `bold ${Math.round(u * 0.26)}px ${THEME.fontBold}`; g.textAlign = "center"; g.fillText(n, bx + u * 0.25, by - u * 0.45); }
  });
  if (on) {
    g.strokeStyle = THEME.ink; g.lineWidth = Math.max(1, lw * 0.7);   // 장대와 줄
    for (const px of [-2.2, 2.2]) { g.beginPath(); g.moveTo(x + px * u, y); g.lineTo(x + px * u, y - u * 2.4); g.stroke(); }
    g.beginPath(); g.moveTo(x - 2.2 * u, y - u * 2.3); g.quadraticCurveTo(x, y - u * 1.7, x + 2.2 * u, y - u * 2.3); g.stroke();
    const cols = ["#d9534f", "#f0c24b", "#5aa6d6", "#6dbb5a", "#e88ab4"];
    for (let i = 0; i < 9; i++) {   // 줄에 단 천 조각이 나부낀다
      const t = (i + 0.5) / 9, fx = x + (-2.2 + 4.4 * t) * u, fy = y - u * 2.3 + Math.sin(t * Math.PI) * u * 0.6 * 0.5 * 2 * (1 - 0.5);
      const sw = Math.sin(now / 260 + i) * u * 0.06;
      g.fillStyle = cols[i % cols.length]; g.beginPath(); g.moveTo(fx - u * 0.14, fy); g.lineTo(fx + u * 0.14, fy); g.lineTo(fx + sw, fy + u * 0.32); g.closePath(); g.fill();
    }
    g.strokeStyle = "rgba(255,255,255,0.55)"; g.lineWidth = Math.max(1, u * 0.05);   // 김
    for (let i = 0; i < 3; i++) { const sx = x + u * (-0.9 + i * 0.9), t = (now / 1400 + i * 0.3) % 1; g.globalAlpha = 1 - t; g.beginPath(); g.moveTo(sx, y - u * 1.3 - t * u * 0.8); g.quadraticCurveTo(sx + u * 0.15, y - u * 1.5 - t * u * 0.8, sx, y - u * 1.75 - t * u * 0.8); g.stroke(); }
    g.globalAlpha = 1;
    worldLabel("잔치!", x, y - u * 2.75, u, "#ffe3b0", true);
  } else if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 9) worldLabel("잔칫상", x, y - u * 1.9, u, "#f3ead8");
}
// 가마: 진흙을 둥글게 쌓은 굴뚝 가마. 구리를 굽는 동안 아가리가 주황빛으로 달아오르고 굴뚝에서 연기가 오른다.
// 다 구워져 꺼낼 구리가 있으면 아가리 앞에 붉은 덩이가 보인다 (inv: 굽는 = 남은 초, 구리 = 꺼낼 수)
function drawKiln(st, x, y, u, lw, g, now) {
  const fi = st[5] || {}, hot = (fi["굽는"] || 0) > 0;
  const s = cachedSprite("kiln", 3.2, 3.6, 1.6, 3.0, (c, uu) => {
    const l = lineW(uu);
    groundShadow(c, 0, 0, uu * 1.4, uu * 0.4);
    inked(c, "#b9784a", l, (p) => { p.moveTo(-uu * 1.25, 0); p.quadraticCurveTo(-uu * 1.35, -uu * 1.7, 0, -uu * 1.85); p.quadraticCurveTo(uu * 1.35, -uu * 1.7, uu * 1.25, 0); p.closePath(); });
    c.fillStyle = "rgba(255,230,190,0.25)"; c.beginPath(); c.ellipse(-uu * 0.45, -uu * 1.25, uu * 0.45, uu * 0.25, -0.4, 0, TAU); c.fill();
    c.strokeStyle = "rgba(90,50,25,0.45)"; c.lineWidth = l * 0.6;   // 진흙 덧바른 자국
    for (const [a, b] of [[-0.9, -0.6], [0.4, -1.1], [0.8, -0.5], [-0.3, -1.45]]) { c.beginPath(); c.moveTo(a * uu, b * uu); c.quadraticCurveTo((a + 0.2) * uu, (b - 0.08) * uu, (a + 0.4) * uu, b * uu); c.stroke(); }
    inked(c, "#9c6238", l, (p) => rrect(p, uu * 0.35, -uu * 2.75, uu * 0.45, uu * 1.1, uu * 0.1));   // 굴뚝
    inked(c, "#3a2416", l, (p) => { p.moveTo(-uu * 0.45, 0); p.quadraticCurveTo(-uu * 0.45, -uu * 0.75, 0, -uu * 0.78); p.quadraticCurveTo(uu * 0.45, -uu * 0.75, uu * 0.45, 0); p.closePath(); });   // 아가리
  });
  blit(s, x, y);
  if (hot) {
    const fl = 0.75 + Math.sin(now / 90) * 0.12 + Math.sin(now / 37) * 0.06;
    const gr = g.createRadialGradient(x, y - u * 0.35, u * 0.05, x, y - u * 0.35, u * 0.55);
    gr.addColorStop(0, `rgba(255,236,150,${fl})`); gr.addColorStop(0.6, `rgba(255,140,40,${fl * 0.8})`); gr.addColorStop(1, "rgba(200,60,20,0)");
    g.fillStyle = gr; g.beginPath(); g.ellipse(x, y - u * 0.3, u * 0.42, u * 0.5, 0, 0, TAU); g.fill();
    for (let i = 0; i < 3; i++) {   // 굴뚝 연기
      const t = ((now / 1600) + i / 3) % 1;
      g.fillStyle = `rgba(120,115,110,${0.45 * (1 - t)})`; g.beginPath(); g.arc(x + u * 0.58 + Math.sin(t * 5 + i) * u * 0.2, y - u * 2.8 - t * u * 1.6, u * (0.18 + t * 0.3), 0, TAU); g.fill();
    }
  }
  if (fi["구리"]) { const im = iconCanvas("구리"); if (im) g.drawImage(im, x - u * 1.1, y - u * 0.55, u * 0.6, u * 0.6); }
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 8) worldLabel(hot ? `가마 · ${Math.ceil(fi["굽는"])}초` : fi["구리"] ? "가마 · 구리!" : "가마", x, y - u * 3.0, u, "#f3ead8");
}
// 물레: 나무 바퀴와 가락. 도는 동안 바퀴살이 돌고 가락에 실이 감긴다 (inv: 잣는 = 남은 초, 실 = 꺼낼 타래)
function drawSpin(st, x, y, u, lw, g, now) {
  const fi = st[5] || {}, on = (fi["잣는"] || 0) > 0;
  const s = cachedSprite("spinbase", 3.0, 2.6, 1.5, 2.3, (c, uu) => {
    const l = lineW(uu);
    groundShadow(c, 0, 0, uu * 1.3, uu * 0.3);
    inked(c, "#8a6237", l, (p) => rrect(p, -uu * 1.3, -uu * 0.35, uu * 2.6, uu * 0.3, uu * 0.08));   // 받침
    for (const px of [-0.55, -0.35]) inked(c, "#8a6237", l, (p) => rrect(p, px * uu, -uu * 1.6, uu * 0.14, uu * 1.3, uu * 0.05));   // 바퀴 기둥
    inked(c, "#8a6237", l, (p) => rrect(p, uu * 0.85, -uu * 0.8, uu * 0.14, uu * 0.5, uu * 0.05));   // 가락 기둥
    c.fillStyle = "#7d7a72"; c.beginPath(); c.arc(uu * 1.15, -uu * 0.2, uu * 0.14, 0, TAU); c.fill();   // 돌 추
  });
  blit(s, x, y);
  const cx = x - u * 0.45, cy = y - u * 1.45, R = u * 0.85, rot = on ? now / 160 : 0.3;
  g.strokeStyle = THEME.ink; g.lineWidth = lw + u * 0.12; g.beginPath(); g.arc(cx, cy, R, 0, TAU); g.stroke();
  g.strokeStyle = "#b08a55"; g.lineWidth = u * 0.12; g.beginPath(); g.arc(cx, cy, R, 0, TAU); g.stroke();
  g.strokeStyle = "#8a6237"; g.lineWidth = u * 0.07;
  for (let k = 0; k < 6; k++) { const a = rot + k * Math.PI / 3; g.beginPath(); g.moveTo(cx, cy); g.lineTo(cx + Math.cos(a) * R, cy + Math.sin(a) * R); g.stroke(); }
  g.fillStyle = "#6b4a2a"; g.beginPath(); g.arc(cx, cy, u * 0.12, 0, TAU); g.fill();
  g.strokeStyle = "rgba(240,225,180,0.9)"; g.lineWidth = Math.max(1, u * 0.03);   // 바퀴 → 가락 실
  g.beginPath(); g.moveTo(cx, cy - R); g.lineTo(x + u * 0.92, y - u * 0.75); g.stroke();
  const sp = Math.min(1, ((fi["실"] || 0) * 0.4) + (on ? 0.3 : 0));
  if (sp > 0) { inked(g, "#e9dcb0", lw * 0.6, (c) => c.ellipse(x + u * 0.92, y - u * 0.62, u * (0.1 + sp * 0.12), u * (0.14 + sp * 0.12), 0, 0, TAU)); }
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 8) worldLabel(on ? `물레 · ${Math.ceil(fi["잣는"])}초` : fi["실"] ? "물레 · 실!" : "물레", x, y - u * 2.7, u, "#f3ead8");
}
// 다리: 강을 가로지르는 굴림목 널빤지, 양쪽 둑의 돌 받침, 밧줄 난간. 바람에 난간이 살짝 출렁인다
function drawBridge(st, x, y, u, lw, g, now) {
  const L = (riverW(st[3]) / 2 + 2.5) * u, H = ((S.balance || {})["bridge.half"] ?? 1.6) * u;
  g.fillStyle = "rgba(20,40,60,0.25)"; g.fillRect(x - L, y - H + u * 0.35, L * 2, H * 2);   // 물에 비친 그림자
  for (const sx of [-1, 1]) inked(g, "#8d8a82", lw, (c) => c.ellipse(x + sx * (L - u * 0.9), y + H * 0.2, u * 1.1, H * 1.25, 0, 0, TAU));   // 돌 받침
  const n = Math.max(6, Math.round(L * 2 / (u * 0.55)));
  for (let i = 0; i < n; i++) {   // 굴림목 널빤지
    const x0 = x - L + i * (L * 2 / n);
    inked(g, i % 2 ? "#a77b4a" : "#b8895a", lw * 0.6, (c) => rrect(c, x0, y - H, L * 2 / n - u * 0.05, H * 2, u * 0.08));
  }
  const sway = Math.sin(now / 900) * u * 0.06;
  for (const sy of [-H, H]) {   // 밧줄 난간과 말뚝
    for (let i = 0; i <= 4; i++) { const px = x - L + i * L / 2; inked(g, "#7a5228", lw * 0.6, (c) => rrect(c, px - u * 0.07, y + sy - u * 0.75, u * 0.14, u * 0.8, u * 0.04)); }
    g.strokeStyle = THEME.ink; g.lineWidth = lw + u * 0.05; g.beginPath(); g.moveTo(x - L, y + sy - u * 0.65);
    for (let i = 1; i <= 4; i++) { const px = x - L + i * L / 2; g.quadraticCurveTo(px - L / 4, y + sy - u * 0.4 + sway, px, y + sy - u * 0.65); } g.stroke();
    g.strokeStyle = "#c8a86a"; g.lineWidth = u * 0.05; g.stroke();
  }
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < L / u + 4 && Math.abs(st[3] - S.pos.y) > H / u) worldLabel("다리", x, y - H - u * 1.2, u, "#f3ead8");
}
// 물레방아: 강 쪽으로 큰 나무 바퀴(물살에 돈다), 뭍 쪽에 디딜 공이와 돌확. 찧는 동안 공이가 오르내린다 (inv: 곡식·가루)
function drawMill(st, x, y, u, lw, g, now) {
  const fi = st[5] || {}, frozen = S.wx && S.wx.season === "겨울", side = riverX(st[3]) > st[2] ? 1 : -1;
  const wx = x + side * u * 1.6, wy = y - u * 1.3, R = u * 1.35, rot = frozen ? 0.2 : now / 700 * side;
  const base = cachedSprite("millbase" + side, 4.6, 3.4, 2.3, 3.2, (c, uu) => {
    const l = lineW(uu);
    groundShadow(c, 0, 0, uu * 1.6, uu * 0.35);
    inked(c, "#8a6237", l, (p) => rrect(p, -uu * 1.5, -uu * 0.35, uu * 3.0, uu * 0.3, uu * 0.08));   // 받침
    inked(c, "#7d7a72", l, (p) => p.ellipse(-side * uu * 0.8, -uu * 0.35, uu * 0.42, uu * 0.2, 0, 0, TAU));   // 돌확
    c.fillStyle = "#3e3026"; c.beginPath(); c.ellipse(-side * uu * 0.8, -uu * 0.38, uu * 0.25, uu * 0.1, 0, 0, TAU); c.fill();
    for (const px of [-0.25, 0.25]) inked(c, "#8a6237", l, (p) => rrect(p, (px - 0.07) * uu, -uu * 2.4, uu * 0.14, uu * 2.1, uu * 0.04));   // 굴대 기둥
    inked(c, "#c9a368", l * 0.8, (p) => { p.moveTo(-uu * 0.6, -uu * 2.4); p.lineTo(0, -uu * 3.0); p.lineTo(uu * 0.6, -uu * 2.4); p.closePath(); });   // 짚 지붕
  });
  blit(base, x, y);
  // 물보라
  if (!frozen) { g.fillStyle = "rgba(220,240,250,0.75)"; for (let k = 0; k < 4; k++) { const a = now / 200 + k * 1.7; g.beginPath(); g.arc(wx + Math.cos(a) * u * 0.9, y - u * 0.15 + Math.sin(a * 1.3) * u * 0.1, u * 0.12, 0, TAU); g.fill(); } }
  // 바퀴: 테와 물받이 판
  g.strokeStyle = THEME.ink; g.lineWidth = lw + u * 0.16; g.beginPath(); g.arc(wx, wy, R, 0, TAU); g.stroke();
  g.strokeStyle = "#9a7044"; g.lineWidth = u * 0.16; g.beginPath(); g.arc(wx, wy, R, 0, TAU); g.stroke();
  for (let k = 0; k < 8; k++) {
    const a = rot + k * Math.PI / 4, ex = wx + Math.cos(a) * R, ey = wy + Math.sin(a) * R;
    g.strokeStyle = "#7a5228"; g.lineWidth = u * 0.07; g.beginPath(); g.moveTo(wx, wy); g.lineTo(ex, ey); g.stroke();
    g.save(); g.translate(ex, ey); g.rotate(a); inked(g, "#b08a55", lw * 0.6, (c) => rrect(c, -u * 0.05, -u * 0.22, u * 0.32, u * 0.44, u * 0.04)); g.restore();
  }
  inked(g, "#6b4a2a", lw * 0.6, (c) => c.arc(wx, wy, u * 0.18, 0, TAU));
  // 굴대와 공이: 찧는 동안 오르내린다
  const busy = (fi["곡식"] || 0) > 0 && !frozen, lift = busy ? Math.max(0, Math.sin(now / 180)) * u * 0.45 : 0;
  g.strokeStyle = "#6b4a2a"; g.lineWidth = u * 0.1; g.beginPath(); g.moveTo(wx, wy); g.lineTo(x, y - u * 1.9); g.stroke();
  const px = x - side * u * 0.8;
  inked(g, "#8a6237", lw * 0.7, (c) => rrect(c, px - u * 0.09, y - u * 1.45 - lift, u * 0.18, u * 1.0, u * 0.05));
  inked(g, "#8a6237", lw * 0.7, (c) => { c.moveTo(px, y - u * 1.4 - lift); c.lineTo(x + side * u * 0.2, y - u * 1.85); c.lineTo(x + side * u * 0.2, y - u * 1.7); c.lineTo(px, y - u * 1.25 - lift); c.closePath(); });
  if (fi["가루"]) { inked(g, "#f3ecd8", lw * 0.5, (c) => c.ellipse(px, y - u * 0.42, u * 0.22, u * 0.08, 0, 0, TAU)); }
  if (frozen) { g.fillStyle = "rgba(225,240,250,0.85)"; g.beginPath(); g.ellipse(wx, y - u * 0.1, u * 1.2, u * 0.25, 0, 0, TAU); g.fill(); }
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 9) worldLabel(fi["가루"] ? `물레방아 · 가루 ${fi["가루"]}되!` : busy ? `물레방아 · 쿵덕 (${fi["곡식"]}되)` : frozen ? "물레방아 · 얼었다" : "물레방아", x, y - u * 3.3, u, "#f3ead8");
}
// 베틀: 기둥 둘과 가로대, 팽팽한 날실. 짜는 동안 북이 오가고 아래에서부터 삼베가 차오른다 (inv: 짜는 = 남은 초, 삼베 = 꺼낼 필)
function drawSnare(st, x, y, u, lw, g, now) {   // 올가미: 작은 말뚝에 묶인 끈 고리. 미끼 열매, 걸리면 하얀 토끼가 버둥
  const fi = st[5] || {};
  const s = cachedSprite("snare", 2.0, 1.6, 1.0, 1.3, (c, uu) => {
    const l = lineW(uu);
    groundShadow(c, 0, 0, uu * 0.6, uu * 0.15);
    inked(c, "#7a5228", l, (p) => rrect(p, -uu * 0.62, -uu * 0.9, uu * 0.14, uu * 0.9, uu * 0.04));   // 말뚝
    c.strokeStyle = THEME.ink; c.lineWidth = l + uu * 0.04; c.beginPath(); c.moveTo(-uu * 0.55, -uu * 0.75); c.quadraticCurveTo(-uu * 0.1, -uu * 0.6, 0, -uu * 0.2); c.stroke();
    c.strokeStyle = "#c8a86a"; c.lineWidth = uu * 0.05; c.stroke();
    c.strokeStyle = THEME.ink; c.lineWidth = l + uu * 0.04; c.beginPath(); c.ellipse(uu * 0.2, -uu * 0.15, uu * 0.32, uu * 0.12, 0, 0, TAU); c.stroke();
    c.strokeStyle = "#c8a86a"; c.lineWidth = uu * 0.05; c.stroke();   // 고리
  });
  blit(s, x, y);
  if (fi["미끼"]) { g.fillStyle = "#c0304a"; for (const [bx, by] of [[0.15, -0.16], [0.28, -0.12]]) { g.beginPath(); g.arc(x + bx * u, y + by * u, u * 0.08, 0, TAU); g.fill(); } }
  if (fi["토끼"]) { const hop = Math.abs(Math.sin(now / 160)) * u * 0.12; inked(g, "#f3efe6", lw, (c) => c.ellipse(x + u * 0.2, y - u * 0.3 - hop, u * 0.3, u * 0.22, 0, 0, TAU)); inked(g, "#f3efe6", lw * 0.8, (c) => { c.ellipse(x + u * 0.38, y - u * 0.62 - hop, u * 0.06, u * 0.2, 0.3, 0, TAU); c.ellipse(x + u * 0.26, y - u * 0.64 - hop, u * 0.06, u * 0.2, -0.1, 0, TAU); }); g.fillStyle = THEME.ink; g.beginPath(); g.arc(x + u * 0.34, y - u * 0.36 - hop, u * 0.03, 0, TAU); g.fill(); }
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 8) worldLabel(fi["토끼"] ? "올가미 · 토끼가 걸렸다!" : fi["미끼"] ? "올가미 · 미끼" : "올가미", x, y - u * 1.3, u, "#f3ead8");
}
function drawLevee(st, x, y, u, lw, g, now) {   // 둑: 강을 따라 길게 쌓은 돌 둔덕, 진흙으로 메운 틈. 깎이면 돌이 빠진 자리가 보인다
  const hp = (st[5] || {})["튼튼"] ?? 100, key = "levee" + Math.round(hp / 25);
  const s = cachedSprite(key, 2.4, 4.6, 1.2, 2.6, (c, uu) => {
    const l = lineW(uu);
    groundShadow(c, 0, 0, uu * 1.0, uu * 2.1);
    inked(c, "#8a6a48", l * 0.7, (p) => p.ellipse(0, -uu * 0.15, uu * 0.85, uu * 2.1, 0, 0, TAU));   // 진흙 둔덕
    const cols = ["#9c978c", "#a8a397", "#8f8a80", "#b3ad9f"], miss = Math.round((100 - hp) / 25);
    let k = 0;
    for (let j = -4; j <= 4; j++) for (const sx of [-0.35, 0.3]) {
      k++; if (miss && (k * 7) % 9 < miss) continue;
      inked(c, cols[k % 4], l * 0.6, (p) => p.ellipse(sx * uu, (j * 0.45 - 0.3) * uu, uu * 0.3, uu * 0.2, (k % 3 - 1) * 0.15, 0, TAU));
    }
  });
  blit(s, x, y);
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 8) worldLabel(`둑 · 튼튼함 ${Math.round(hp)}`, x, y - u * 2.6, u, "#f3ead8");
}
function drawGrainJar(st, x, y, u, lw, g, now) {   // 곡식 독: 땅에 반쯤 묻힌 빗살무늬 독 둘, 넓적한 뚜껑돌. 빗금이 비스듬히
  const s = cachedSprite("grainjar", 2.8, 2.0, 1.4, 1.6, (c, uu) => {
    const l = lineW(uu);
    groundShadow(c, 0, 0, uu * 1.3, uu * 0.35);
    inked(c, "#8a6a48", l * 0.6, (p) => p.ellipse(0, -uu * 0.05, uu * 1.25, uu * 0.35, 0, 0, TAU));   // 메운 흙
    for (const [jx, jw] of [[-0.5, 0.5], [0.55, 0.42]]) {
      inked(c, "#b07a52", l, (p) => { p.moveTo((jx - jw) * uu, -uu * 0.1); p.quadraticCurveTo((jx - jw * 1.1) * uu, -uu * 0.9, (jx - jw * 0.45) * uu, -uu * 1.05); p.lineTo((jx + jw * 0.45) * uu, -uu * 1.05); p.quadraticCurveTo((jx + jw * 1.1) * uu, -uu * 0.9, (jx + jw) * uu, -uu * 0.1); p.closePath(); });
      c.strokeStyle = "rgba(80,45,25,0.55)"; c.lineWidth = Math.max(1, uu * 0.035);
      for (let r = 0; r < 3; r++) for (let k = -3; k <= 3; k++) { const yy = -uu * (0.3 + r * 0.22), xx = (jx + k * jw * 0.25) * uu; c.beginPath(); c.moveTo(xx - uu * 0.06, yy); c.lineTo(xx + uu * 0.06, yy - uu * 0.12); c.stroke(); }
      inked(c, "#9c978c", l * 0.7, (p) => p.ellipse(jx * uu, -uu * 1.08, jw * 0.65 * uu, uu * 0.14, 0.05, 0, TAU));   // 뚜껑돌
    }
  });
  blit(s, x, y);
  const fi = st[5] || {}, n = Object.entries(fi).reduce((a, [k, v]) => a + (["조", "콩", "쌀", "도토리", "도토리 가루", "가루", "볍씨", "씨앗"].includes(k) ? v : 0), 0);
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 8) worldLabel(`곡식 독 · ${n}줌`, x, y - u * 1.8, u, "#f3ead8");
}
function drawTarget(st, x, y, u, lw, g, now) {   // 과녁: 나무 다리 셋 위에 둥근 짚단, 가운데 진흙 점. 꽂힌 화살이 보인다
  const n = Math.min(8, (st[5] || {})["화살"] || 0);
  const s = cachedSprite("target", 2.4, 3.0, 1.2, 2.8, (c, uu) => {
    const l = lineW(uu);
    groundShadow(c, 0, 0, uu * 0.9, uu * 0.25);
    for (const [bx, tx] of [[-0.6, -0.2], [0.6, 0.2], [0.05, 0.0]]) { c.strokeStyle = "#7a5228"; c.lineWidth = uu * 0.1; c.lineCap = "round"; c.beginPath(); c.moveTo(bx * uu, 0); c.lineTo(tx * uu, -uu * 1.2); c.stroke(); }
    inked(c, "#d9c07a", l, (p) => p.ellipse(0, -uu * 1.7, uu * 0.85, uu * 0.85, 0, 0, TAU));
    c.strokeStyle = "rgba(140,100,40,0.55)"; c.lineWidth = uu * 0.05;
    for (const r of [0.62, 0.4]) { c.beginPath(); c.ellipse(0, -uu * 1.7, uu * r, uu * r, 0, 0, TAU); c.stroke(); }
    c.fillStyle = "#8a4a2a"; c.beginPath(); c.arc(0, -uu * 1.7, uu * 0.17, 0, TAU); c.fill();
    c.strokeStyle = "rgba(120,90,40,0.4)"; c.lineWidth = uu * 0.03; for (let i = 0; i < 10; i++) { const a = i * 0.63; c.beginPath(); c.moveTo(Math.cos(a) * uu * 0.7, -uu * 1.7 + Math.sin(a) * uu * 0.7); c.lineTo(Math.cos(a) * uu * 0.82, -uu * 1.7 + Math.sin(a) * uu * 0.82); c.stroke(); }
  });
  blit(s, x, y);
  for (let i = 0; i < n; i++) {   // 꽂힌 화살: 깃이 바깥으로 튀어나온다
    const a = i * 2.39, r = u * (0.12 + (i % 3) * 0.18), ax = x + Math.cos(a) * r, ay = y - u * 1.7 + Math.sin(a) * r;
    g.strokeStyle = "#6b4a2a"; g.lineWidth = Math.max(1, u * 0.05); g.beginPath(); g.moveTo(ax, ay); g.lineTo(ax + u * 0.25, ay + u * 0.18); g.stroke();
    g.fillStyle = "#e9e4d8"; g.beginPath(); g.moveTo(ax + u * 0.22, ay + u * 0.15); g.lineTo(ax + u * 0.36, ay + u * 0.12); g.lineTo(ax + u * 0.3, ay + u * 0.26); g.closePath(); g.fill();
  }
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 22) worldLabel(n ? `과녁 · 화살 ${n}` : "과녁", x, y - u * 2.8, u, "#f3ead8");
}
function drawCairn(st, x, y, u, lw, g, now) {   // 돌탑: 쌓인 돌 수만큼 둥근 돌이 층층이, 위로 갈수록 좁아진다. 돌마다 색이 조금씩 다르다
  const n = Math.min(80, (st[5] || {})["돌"] || 0), key = "cairn" + Math.min(n, 80);
  const tall = Math.min(4.2, 0.5 + n * 0.07);
  const s = cachedSprite(key, 2.6, tall + 0.6, 1.3, tall + 0.3, (c, uu) => {
    const l = lineW(uu);
    groundShadow(c, 0, 0, uu * 1.1, uu * 0.3);
    const cols = ["#9c978c", "#a8a397", "#8f8a80", "#b3ad9f", "#979184"];
    let y0 = -uu * 0.1, k = 0;
    for (let i = 0; i < n; ) {
      const row = Math.max(1, Math.round(4 - (y0 / -uu) * 1.0)), wid = Math.max(0.25, 1.0 - (-y0 / uu) * 0.2) * uu;
      for (let j = 0; j < row && i < n; j++, i++, k++) {
        const sx = row === 1 ? 0 : -wid + (2 * wid) * (j + 0.5) / row, rw = wid / row * 0.95 + uu * 0.08, rh = Math.min(uu * 0.22, rw * 0.55);
        inked(c, cols[k % cols.length], l * 0.6, (p) => p.ellipse(sx, y0 - rh, rw, rh, (k % 3 - 1) * 0.08, 0, TAU));
      }
      y0 -= uu * 0.3;
    }
  });
  blit(s, x, y);
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 8) worldLabel(`돌탑 · 돌 ${n}개`, x, y - u * (tall + 0.5), u, "#f3ead8");
}
function drawTower(st, x, y, u, lw, g, now) {   // 망루: 끈으로 묶은 네 기둥 위 발판과 짚 지붕, 기댄 사다리. 바람에 작은 깃발이 펄럭
  const frame = cachedSprite("tower", 3.4, 5.4, 1.7, 5.0, (c, uu) => {
    const l = lineW(uu);
    groundShadow(c, 0, 0, uu * 1.2, uu * 0.3);
    for (const [bx, tx] of [[-1.0, -0.75], [1.0, 0.75], [-0.55, -0.45], [0.55, 0.45]]) { c.strokeStyle = THEME.ink; c.lineWidth = uu * 0.2; c.lineCap = "round"; c.beginPath(); c.moveTo(bx * uu, 0); c.lineTo(tx * uu, -uu * 2.6); c.stroke(); c.strokeStyle = "#7a5228"; c.lineWidth = uu * 0.13; c.beginPath(); c.moveTo(bx * uu, 0); c.lineTo(tx * uu, -uu * 2.6); c.stroke(); }
    c.strokeStyle = "#8a6237"; c.lineWidth = uu * 0.07; c.beginPath(); c.moveTo(-0.9 * uu, -uu * 1.0); c.lineTo(0.85 * uu, -uu * 1.9); c.moveTo(0.9 * uu, -uu * 1.0); c.lineTo(-0.85 * uu, -uu * 1.9); c.stroke();
    c.fillStyle = "#c9b48a"; for (const yy of [-1.0, -1.9]) for (const xx of [-0.92, 0.88]) { c.beginPath(); c.arc(xx * uu, yy * uu, uu * 0.07, 0, TAU); c.fill(); }
    inked(c, "#9a7346", l * 0.8, (p) => rrect(p, -uu * 1.0, -uu * 2.75, uu * 2.0, uu * 0.22, uu * 0.05));
    for (const sx of [-0.85, 0.85]) inked(c, "#7a5228", l * 0.5, (p) => rrect(p, sx * uu - uu * 0.05, -uu * 3.9, uu * 0.1, uu * 1.2, uu * 0.03));
    inked(c, "#d9c07a", l * 0.8, (p) => { p.moveTo(-uu * 1.2, -uu * 3.75); p.lineTo(0, -uu * 4.6); p.lineTo(uu * 1.2, -uu * 3.75); p.closePath(); });
    c.strokeStyle = "#6e4a2a"; c.lineWidth = uu * 0.06; c.beginPath(); c.moveTo(uu * 1.25, 0); c.lineTo(uu * 0.7, -uu * 2.6); c.moveTo(uu * 1.55, 0); c.lineTo(uu * 1.0, -uu * 2.6); for (let k = 1; k < 7; k++) { const t = k / 7; c.moveTo(uu * (1.25 - 0.55 * t), -uu * 2.6 * t); c.lineTo(uu * (1.55 - 0.55 * t), -uu * 2.6 * t); } c.stroke();
  });
  blit(frame, x, y);
  const wv = Math.sin(now / 260) * u * 0.08;
  g.strokeStyle = THEME.ink; g.lineWidth = Math.max(1, u * 0.04); g.beginPath(); g.moveTo(x, y - u * 4.6); g.lineTo(x, y - u * 5.1); g.stroke();
  inked(g, "#c2566b", lw * 0.5, (c) => { c.moveTo(x, y - u * 5.1); c.quadraticCurveTo(x + u * 0.25, y - u * 5.0 + wv, x + u * 0.5, y - u * 4.95 + wv); c.lineTo(x, y - u * 4.85); c.closePath(); });
}
function drawSotdae(st, x, y, u, lw, g, now) {   // 솟대: 돌무더기에 꽂은 장대 셋, 끝마다 나무로 깎은 오리가 하늘을 본다. 가운데 장대가 가장 높다
  const frame = cachedSprite("sotdae", 2.6, 6.2, 1.3, 5.9, (c, uu) => {
    const l = lineW(uu);
    groundShadow(c, 0, 0, uu * 0.9, uu * 0.25);
    const poles = [[-0.45, 3.6, -1], [0.0, 5.0, 1], [0.45, 4.1, 1]];
    for (const [px, h] of poles) { const lean = px * 0.12; c.strokeStyle = THEME.ink; c.lineWidth = uu * 0.15; c.lineCap = "round"; c.beginPath(); c.moveTo(px * uu, 0); c.lineTo((px + lean) * uu, -h * uu); c.stroke(); c.strokeStyle = "#8a6237"; c.lineWidth = uu * 0.09; c.beginPath(); c.moveTo(px * uu, 0); c.lineTo((px + lean) * uu, -h * uu); c.stroke(); c.strokeStyle = "rgba(60,35,15,0.45)"; c.lineWidth = uu * 0.025; for (let k = 1; k < 5; k++) { const yy = -h * uu * k / 5; c.beginPath(); c.moveTo((px + lean * k / 5) * uu - uu * 0.04, yy); c.lineTo((px + lean * k / 5) * uu + uu * 0.04, yy - uu * 0.05); c.stroke(); } }
    for (const [px, h, dir] of poles) {   // 나무 오리: 통통한 몸, 동그란 머리, 앞으로 내민 부리
      const bx = (px + px * 0.12) * uu, by = -h * uu - uu * 0.12;
      inked(c, "#c9a46a", l * 0.6, (p) => p.ellipse(bx, by, uu * 0.34, uu * 0.14, 0, 0, TAU));
      inked(c, "#c9a46a", l * 0.6, (p) => p.arc(bx + dir * uu * 0.27, by - uu * 0.17, uu * 0.11, 0, TAU));
      inked(c, "#b7742e", l * 0.4, (p) => { p.moveTo(bx + dir * uu * 0.36, by - uu * 0.2); p.lineTo(bx + dir * uu * 0.52, by - uu * 0.16); p.lineTo(bx + dir * uu * 0.36, by - uu * 0.13); p.closePath(); });
      c.fillStyle = THEME.ink; c.beginPath(); c.arc(bx + dir * uu * 0.3, by - uu * 0.2, uu * 0.022, 0, TAU); c.fill();
      inked(c, "#b08a52", l * 0.4, (p) => { p.moveTo(bx - dir * uu * 0.3, by - uu * 0.02); p.lineTo(bx - dir * uu * 0.45, by - uu * 0.14); p.lineTo(bx - dir * uu * 0.26, by + uu * 0.06); p.closePath(); });
    }
    for (const [sx, sy, r] of [[-0.55, -0.1, 0.22], [0.5, -0.08, 0.2], [0.0, -0.18, 0.25], [-0.25, -0.05, 0.18], [0.28, -0.02, 0.17]]) inked(c, "#9c968a", l * 0.5, (p) => p.ellipse(sx * uu, sy * uu, r * uu, r * 0.65 * uu, 0, 0, TAU));
  });
  blit(frame, x, y);
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 8) worldLabel("솟대", x, y - u * 5.8, u, "#f3ead8");
}
function drawWildfire(f, x, y, u, now) {   // 산불: 나무 둘레를 핥는 불길 여러 갈래, 위로 피어오르는 잿빛 연기, 튀는 불똥
  const g = ctx, lw = lineW(u), seed = f[0] * 1.7;
  for (let k = 0; k < 4; k++) {   // 연기
    const t = ((now / 2600 + k / 4 + seed) % 1), sx = x + Math.sin(seed + k * 2.1 + t * 3) * u * 0.8, sy = y - u * (3.2 + t * 4.5);
    g.fillStyle = `rgba(80,74,70,${0.5 * (1 - t)})`; g.beginPath(); g.ellipse(sx, sy, u * (0.9 + t * 1.6), u * (0.7 + t * 1.2), 0, 0, TAU); g.fill();
  }
  for (const [dx, dy, s] of [[-0.7, -0.6, 0.8], [0.6, -0.9, 0.9], [0, -1.8, 1.1], [-0.4, -2.6, 0.8], [0.5, -2.4, 0.75], [0, 0, 0.7]]) {
    const fl = 1 + Math.sin(now / 75 + seed + dx * 5) * 0.15 + Math.sin(now / 41 + dy) * 0.07;
    blob(g, x + dx * u, y + dy * u - u * 0.4 * s * fl, u * 0.52 * s, u * 0.9 * s * fl, "#e2541f", lw * 0.4, Math.sin(now / 200 + dx) * 0.2);
    blob(g, x + dx * u, y + dy * u - u * 0.25 * s, u * 0.3 * s, u * 0.52 * s * fl, "#ffc94a", 0, Math.sin(now / 150 + dy) * 0.2);
  }
  g.fillStyle = "#ffd36a"; for (let k = 0; k < 5; k++) { const t = ((now / 900 + k / 5 + seed) % 1); g.globalAlpha = 1 - t; g.beginPath(); g.arc(x + Math.sin(k * 3 + seed) * u * 1.2 * t, y - u * (1 + t * 3.5), u * 0.05, 0, TAU); g.fill(); } g.globalAlpha = 1;
}
function drawTorchpost(st, x, y, u, lw, g, now) {   // 횃대: 돌무더기에 꽂은 장대, 끝에 관솔 묶음. 타면 흔들리는 불꽃
  const fi = st[5] || {}, lit = (fi["불"] || 0) > 0;
  const frame = cachedSprite("torchpost", 1.6, 3.2, 0.8, 2.9, (c, uu) => {
    const l = lineW(uu);
    for (const [dx, dy, r] of [[-0.35, 0, 0.26], [0.32, 0.02, 0.24], [0, 0.1, 0.28], [-0.12, -0.18, 0.22], [0.18, -0.16, 0.2]]) inked(c, r > 0.24 ? THEME.stone : THEME.stoneTop, l * 0.6, (p) => p.ellipse(dx * uu, dy * uu, r * uu, r * 0.7 * uu, 0, 0, TAU));
    inked(c, "#7a5228", l * 0.7, (p) => rrect(p, -0.06 * uu, -2.2 * uu, 0.12 * uu, 2.2 * uu, 0.04 * uu));
    inked(c, "#5a3a1c", l * 0.6, (p) => p.ellipse(0, -2.25 * uu, 0.2 * uu, 0.28 * uu, 0, 0, TAU));
    c.strokeStyle = "#c9a86a"; c.lineWidth = l * 0.8; for (const yy of [-2.1, -2.35]) { c.beginPath(); c.moveTo(-0.2 * uu, yy * uu); c.lineTo(0.2 * uu, (yy + 0.05) * uu); c.stroke(); }
  });
  blit(frame, x, y);
  if (lit) {
    const fx = x, fy = y - u * 2.45, fl = 1 + Math.sin(now / 70 + st[0]) * 0.12 + Math.sin(now / 37) * 0.06;
    blob(g, fx, fy - u * 0.15 * fl, u * 0.24, u * 0.38 * fl, "#e8762a", lw * 0.5, Math.sin(now / 160) * 0.15);
    blob(g, fx, fy - u * 0.05, u * 0.13, u * 0.22 * fl, "#ffd36a", 0, Math.sin(now / 120) * 0.2);
  }
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 8) worldLabel(lit ? `횃대 · ${Math.round((fi["불"] || 0) / 60)}분` : "횃대", x, y - u * 3.2, u, "#f3ead8");
}
function drawScarecrow(st, x, y, u, lw, g, now) {   // 허수아비: 열십자 장대에 짚 몸통, 헌 옷 팔이 바람에 펄럭. 삿갓을 쓰면 영락없는 사람
  const fi = st[5] || {}, sway = Math.sin(now / 900 + st[0]) * 0.06;
  const frame = cachedSprite("scarecrow", 2.6, 3.4, 1.3, 3.1, (c, uu) => {
    const l = lineW(uu);
    c.fillStyle = "rgba(40,24,10,0.25)"; c.beginPath(); c.ellipse(0, 0, uu * 0.5, uu * 0.16, 0, 0, TAU); c.fill();
    inked(c, "#7a5228", l * 0.7, (p) => rrect(p, -0.06 * uu, -2.3 * uu, 0.12 * uu, 2.3 * uu, 0.04 * uu));   // 기둥
    inked(c, "#7a5228", l * 0.7, (p) => rrect(p, -1.15 * uu, -1.75 * uu, 2.3 * uu, 0.12 * uu, 0.04 * uu));   // 팔 장대
    inked(c, "#c9a764", l, (p) => { p.moveTo(-0.38 * uu, -1.85 * uu); p.quadraticCurveTo(-0.5 * uu, -1.0 * uu, -0.3 * uu, -0.65 * uu); p.lineTo(0.3 * uu, -0.65 * uu); p.quadraticCurveTo(0.5 * uu, -1.0 * uu, 0.38 * uu, -1.85 * uu); p.closePath(); });   // 짚 몸통
    inked(c, "#9a6b4b", l * 0.8, (p) => { p.moveTo(-0.4 * uu, -1.9 * uu); p.lineTo(0.4 * uu, -1.9 * uu); p.lineTo(0.45 * uu, -1.2 * uu); p.lineTo(-0.45 * uu, -1.2 * uu); p.closePath(); });   // 헌 저고리
    c.strokeStyle = "#a88a50"; c.lineWidth = l * 0.6; c.beginPath(); for (let i = -3; i <= 3; i++) { c.moveTo(i * 0.08 * uu, -0.7 * uu); c.lineTo(i * 0.11 * uu, -0.5 * uu); } c.stroke();   // 삐져나온 짚
    inked(c, "#d8c090", l, (p) => p.ellipse(0, -2.2 * uu, 0.3 * uu, 0.32 * uu, 0, 0, TAU));   // 짚 얼굴
    c.fillStyle = THEME.ink; c.beginPath(); c.arc(-0.1 * uu, -2.22 * uu, 0.04 * uu, 0, TAU); c.arc(0.1 * uu, -2.22 * uu, 0.04 * uu, 0, TAU); c.fill();
    c.strokeStyle = THEME.ink; c.lineWidth = l * 0.5; c.beginPath(); c.arc(0, -2.12 * uu, 0.1 * uu, 0.2, Math.PI - 0.2); c.stroke();
  });
  g.save(); g.translate(x, y); g.rotate(sway); blit(frame, 0, 0);
  for (const s of [-1, 1]) {   // 펄럭이는 소매 끝
    const fl = Math.sin(now / 220 + s + st[0]) * 0.12;
    blob(g, s * u * 1.0, -u * 1.62 + fl * u, u * 0.18, u * 0.14, "#9a6b4b", lw * 0.5, fl);
  }
  if (fi["삿갓"]) inked(g, "#cfae6a", lw, (c) => { c.moveTo(-0.6 * u, -2.3 * u); c.quadraticCurveTo(-0.2 * u, -2.45 * u, 0, -2.85 * u); c.quadraticCurveTo(0.2 * u, -2.45 * u, 0.6 * u, -2.3 * u); c.quadraticCurveTo(0, -2.2 * u, -0.6 * u, -2.3 * u); c.closePath(); });
  g.restore();
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 8) worldLabel(fi["삿갓"] ? "허수아비 · 삿갓" : "허수아비", x, y - u * 3.2, u, "#f3ead8");
}
function drawWolves(wl, u, now, toX, toY) {   // 늑대 떼 셋: 우리(wl[1],wl[2])로 어둠 속에서 다가온다. 지켜지면 멈칫하다 물러가고, 아니면 덮친 뒤 달아난다
  const g = ctx, left = wl[3], res = wl[4];   // left: 덮치기까지 남은 초 (음수면 지난 뒤)
  for (let i = 0; i < 3; i++) {
    const a = (wl[0] * 1.3 + i * 0.5) % TAU, back = res === 1 ? Math.max(0, -left) * 1.6 : res === 2 ? Math.max(0, -left) * 2.2 : 0;
    const d = Math.max(res === 2 ? 0.8 : 4.5, Math.min(26, left * 1.2 + 4.5)) + back + i * 1.2;
    const wx = toX(wl[1] + Math.cos(a) * d), wy = toY(wl[2] + Math.sin(a) * d * 0.8), face = Math.cos(a) > 0 !== (back > 0) ? -1 : 1, step = Math.sin(now / 90 + i * 2) * u * 0.06;
    g.save(); g.translate(wx, wy); g.scale(face, 1);
    g.fillStyle = "rgba(0,0,0,0.25)"; g.beginPath(); g.ellipse(0, u * 0.05, u * 0.9, u * 0.2, 0, 0, TAU); g.fill();
    inked(g, "#5d5a58", lineW(u) * 0.6, (c) => { c.moveTo(-0.8 * u, -0.55 * u); c.quadraticCurveTo(-0.2 * u, -0.85 * u, 0.45 * u, -0.7 * u); c.lineTo(0.9 * u, -0.95 * u); c.lineTo(1.0 * u, -0.7 * u); c.lineTo(0.7 * u, -0.45 * u); c.quadraticCurveTo(0, -0.35 * u, -0.8 * u, -0.45 * u); c.quadraticCurveTo(-1.25 * u, -0.6 * u, -1.35 * u, -0.35 * u); c.closePath(); });   // 몸·꼬리·머리
    g.strokeStyle = "#4a4746"; g.lineWidth = Math.max(1, u * 0.1); g.lineCap = "round"; g.beginPath();
    for (const lx of [-0.55, -0.35, 0.35, 0.55]) { g.moveTo(lx * u, -0.45 * u); g.lineTo(lx * u + (lx > 0 ? step : -step), 0); } g.stroke();
    g.fillStyle = "#4a4746"; g.beginPath(); g.moveTo(0.72 * u, -0.92 * u); g.lineTo(0.78 * u, -1.15 * u); g.lineTo(0.88 * u, -0.95 * u); g.fill();   // 귀
    g.fillStyle = `rgba(255,220,90,${0.7 + 0.3 * Math.sin(now / 200 + i)})`; g.beginPath(); g.arc(0.85 * u, -0.8 * u, u * 0.05, 0, TAU); g.fill();   // 번뜩이는 눈
    g.restore();
  }
}
function drawPigpen(st, x, y, u, lw, g, now) {   // 돼지우리: 말뚝 울 안에 진흙 바닥, 통통한 분홍빛 돼지와 줄무늬 새끼, 나무 구유
  const fi = st[5] || {}, grown = Math.min(4, fi["돼지"] || 0), young = Math.min(4, fi["새끼"] || 0), t = now / 1000;
  inked(g, "#8a6d48", lw * 0.4, (c) => c.ellipse(x, y, u * 1.7, u * 0.9, 0, 0, TAU));
  inked(g, "#7a5228", lw * 0.5, (c) => rrect(c, x + u * 0.6, y + u * 0.2, u * 0.8, u * 0.22, u * 0.05));   // 구유
  if (fi["먹이"] >= 1) { g.fillStyle = "#c9b27a"; g.beginPath(); g.ellipse(x + u * 1.0, y + u * 0.25, u * 0.32, u * 0.06, 0, 0, TAU); g.fill(); }
  for (let i = 0; i < grown; i++) { const px = x - u * 0.8 + i * u * 0.5, py = y - u * 0.15 + (i % 2) * u * 0.3, bob = Math.sin(t * 2 + i) * u * 0.03;
    inked(g, "#d9a28c", lw * 0.6, (c) => c.ellipse(px, py + bob, u * 0.38, u * 0.22, 0, 0, TAU)); inked(g, "#d9a28c", lw * 0.5, (c) => c.ellipse(px + u * 0.33, py - u * 0.04 + bob, u * 0.15, u * 0.13, 0, 0, TAU)); inked(g, "#c4806a", lw * 0.4, (c) => c.ellipse(px + u * 0.46, py - u * 0.02 + bob, u * 0.06, u * 0.05, 0, 0, TAU)); }
  for (let i = 0; i < young; i++) { const px = x - u * 0.5 + i * u * 0.35, py = y + u * 0.35, run = Math.sin(t * 4 + i * 2) * u * 0.1;
    inked(g, "#8a6a4a", lw * 0.4, (c) => c.ellipse(px + run, py, u * 0.18, u * 0.1, 0, 0, TAU)); g.strokeStyle = "#e8d8b8"; g.lineWidth = Math.max(1, u * 0.025); g.beginPath(); g.moveTo(px + run - u * 0.12, py - u * 0.02); g.lineTo(px + run + u * 0.1, py - u * 0.02); g.stroke(); }
  const R = 1.7, n = 16;
  for (let i = 0; i < n; i++) { if (i === 12) continue; const a = (i / n) * TAU, sx = x + Math.cos(a) * u * R, sy = y + Math.sin(a) * u * R * 0.55; inked(g, "#7a5228", lw * 0.4, (c) => rrect(c, sx - u * 0.05, sy - u * 0.5, u * 0.1, u * 0.5, u * 0.03)); }
  g.strokeStyle = "#a07a46"; g.lineWidth = Math.max(1, lw * 0.5); g.beginPath(); g.ellipse(x, y - u * 0.3, u * R, u * R * 0.55, 0, 0, TAU); g.stroke();
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 8) worldLabel("돼지우리", x, y - u * 1.5, u, "#f3ead8");
}
function drawSign(st, x, y, u, lw, g, now) {   // 표지 장대: 곧은 장대 끝에 매듭 지은 끈 몇 가닥이 바람에 흔들린다
  const k = ((st[5] || {})["뜻"] || 0) - 1, sw = Math.sin(now / 700 + st[0]) * 0.08;
  groundShadow(g, x, y, u * 0.35, u * 0.1);
  inked(g, "#8a6236", lw * 0.6, (c) => rrect(c, x - u * 0.06, y - u * 2.0, u * 0.12, u * 2.0, u * 0.04));
  inked(g, "#6a4a24", lw * 0.5, (c) => rrect(c, x - u * 0.45, y - u * 1.9, u * 0.9, u * 0.09, u * 0.03));
  const cols = ["#c0533a", "#3a7fb0", "#d8a43a", "#e0e0d0", "#5a9a4a", "#9a6a3a"];
  if (k >= 0) for (let i = 0; i < 4; i++) {
    const sx = x + (-0.35 + i * 0.23) * u, len = u * (0.6 + (i % 2) * 0.25);
    g.strokeStyle = cols[k] || "#d8c49a"; g.lineWidth = Math.max(1, u * 0.06); g.beginPath(); g.moveTo(sx, y - u * 1.85); g.quadraticCurveTo(sx + sw * u * 3, y - u * 1.85 + len * 0.5, sx + sw * u * 4, y - u * 1.85 + len); g.stroke();
    for (let j = 1; j <= 1 + ((k + i) % 3); j++) { const ty = y - u * 1.85 + len * j / 4; inked(g, cols[k] || "#d8c49a", lw * 0.3, (c) => c.arc(sx + sw * u * 4 * j / 4, ty, u * 0.07, 0, TAU)); }
  }
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 10) worldLabel(k >= 0 ? `'${SIGN_WORDS[k]}'` : "표지 장대", x, y - u * 2.3, u, k === 0 ? "#f2b8a0" : "#f3ead8");
}
function drawLocusts(lc, x, y, u, now) {   // 메뚜기 떼: 누런 점들이 소용돌이친다. 내려앉으면(lc[4]) 땅 가까이 낮게 들썩인다
  const g = ctx, n = Math.max(6, Math.round(lc[3] / 3)), land = lc[4], t = now / 1000;
  if (!land) { g.fillStyle = "rgba(160,140,60,0.10)"; g.beginPath(); g.ellipse(x, y - u * 1.6, u * 2.4, u * 1.2, 0, 0, TAU); g.fill(); }
  for (let i = 0; i < n; i++) {
    const a = i * 2.39996 + lc[0] + t * (0.8 + (i % 5) * 0.15) * (i % 2 ? 1 : -1), r = u * (0.4 + ((i * 53) % 17) / 17 * (land ? 1.6 : 2.2));
    const px = x + Math.cos(a) * r, py = y - (land ? u * (0.1 + Math.abs(Math.sin(t * 6 + i)) * 0.25) : u * (1.6 + Math.sin(t * 2 + i) * 0.6)) + Math.sin(a) * r * 0.45;
    g.fillStyle = i % 3 ? "#8a7a2a" : "#b8a046"; g.beginPath(); g.ellipse(px, py, u * 0.09, u * 0.04, a, 0, TAU); g.fill();
    if (!land && i % 2) { g.strokeStyle = "rgba(240,230,190,0.55)"; g.lineWidth = Math.max(1, u * 0.02); g.beginPath(); g.moveTo(px - u * 0.06, py); g.lineTo(px - u * 0.02, py - u * 0.07 * Math.abs(Math.sin(t * 30 + i))); g.stroke(); }
  }
}
function drawSparrows(sp, x, y, u, now) {   // 참새 떼: 밭에 내려앉아 쪼거나(0), 놀라 흩어져 날아간다(1)
  const g = ctx, n = 7;
  for (let i = 0; i < n; i++) {
    const a = i * 2.4 + sp[0], ph = (now / 1000 + i * 0.37) % 1;
    let bx = x + Math.cos(a) * u * 1.4, by = y + Math.sin(a) * u * 0.7, up = 0, flap = 0;
    if (sp[3]) { const t = ((now / 1000 + i * 0.1) % 2) / 2; bx += Math.cos(a) * u * 6 * t; by -= u * 4 * t + Math.sin(t * 9 + i) * u * 0.3; flap = Math.sin(now / 50 + i) ; up = 1; }
    else { by += (ph < 0.2 ? -Math.sin(ph / 0.2 * Math.PI) * u * 0.25 : 0); }
    g.fillStyle = "#7a5534"; g.beginPath(); g.ellipse(bx, by, u * 0.14, u * 0.09, 0, 0, TAU); g.fill();
    g.fillStyle = "#5a3a22"; g.beginPath(); g.arc(bx + u * 0.12, by - u * 0.05, u * 0.065, 0, TAU); g.fill();
    if (up) { g.strokeStyle = "#5a3a22"; g.lineWidth = Math.max(1, u * 0.04); g.beginPath(); g.moveTo(bx - u * 0.12, by - u * 0.1 * flap); g.lineTo(bx, by); g.lineTo(bx + u * 0.08, by - u * 0.12 * flap); g.stroke(); }
  }
}
function drawHerbbed(st, x, y, u, lw, g, now) {   // 약초밭: 돌로 테를 두른 작은 두둑, 잎이 갈라진 약초 포기들 (자란 만큼 많이·크게)
  const fi = st[5] || {}, n = Math.min(5, fi["약초"] || 0), grow = Math.min(1, (fi["자람"] || 0) / ((S.balance || {})["herbbed.grow"] ?? 200));
  const frame = cachedSprite("herbbed", 3.2, 2.0, 1.6, 1.0, (c, uu) => {
    const l = lineW(uu);
    c.fillStyle = "#6e4a2a"; c.beginPath(); c.ellipse(0, 0, uu * 1.35, uu * 0.6, 0, 0, TAU); c.fill();
    c.fillStyle = "#83593a"; c.beginPath(); c.ellipse(-uu * 0.1, -uu * 0.08, uu * 1.1, uu * 0.42, 0, 0, TAU); c.fill();
    for (let i = 0; i < 14; i++) { const a = (i / 14) * TAU; inked(c, i % 2 ? THEME.stone : THEME.stoneTop, l * 0.5, (p) => p.ellipse(Math.cos(a) * uu * 1.38, Math.sin(a) * uu * 0.62, uu * 0.14, uu * 0.09, 0, 0, TAU)); }
  });
  blit(frame, x, y);
  const spots = [[-0.7, -0.1], [0.0, -0.2], [0.7, -0.05], [-0.35, 0.2], [0.4, 0.22]];
  for (let i = 0; i < 5; i++) {
    const [dx, dy] = spots[i], k = i < n ? 1 : (i === n ? 0.35 + grow * 0.45 : 0.25), px = x + dx * u, py = y + dy * u, sway = Math.sin(now / 900 + i) * u * 0.03;
    g.strokeStyle = "#4f7f2e"; g.lineWidth = Math.max(1, u * 0.04); g.beginPath(); g.moveTo(px, py); g.lineTo(px + sway, py - u * 0.45 * k); g.stroke();
    for (const [a, s] of [[-0.9, 1], [0.9, 1], [-0.4, 0.8], [0.4, 0.8], [0, 0.9]]) blob(g, px + sway + Math.sin(a) * u * 0.2 * k, py - u * (0.3 + 0.15 * s) * k - Math.cos(a) * u * 0.05, u * 0.1 * k * s, u * 0.05 * k, i < n ? "#5d9a3a" : "#7fae58", lw * 0.4, a);
    if (i < n) { g.fillStyle = "#f3ead8"; g.beginPath(); g.arc(px + sway, py - u * 0.52, u * 0.04, 0, TAU); g.fill(); }   // 흰 꽃
  }
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 8) worldLabel(n ? `약초밭 · 약초 ${n}포기` : "약초밭", x, y - u * 1.0, u, "#f3ead8");
}
function drawCoop(st, x, y, u, lw, g, now) {   // 닭장: 나뭇가지를 엮은 둥근 우리, 마른풀 지붕, 앞에 쪼아 먹는 닭들과 둥지의 알
  const fi = st[5] || {}, birds = Math.min(4, fi["닭"] || 0), eggs = Math.min(4, fi["알"] || 0);
  const frame = cachedSprite("coop", 3.2, 2.8, 1.6, 2.3, (c, uu) => {
    const l = lineW(uu);
    groundShadow(c, 0, 0, uu * 1.4, uu * 0.35);
    inked(c, "#a5814f", l, (p) => { p.moveTo(-uu * 1.3, 0); p.quadraticCurveTo(-uu * 1.4, -uu * 1.3, 0, -uu * 1.35); p.quadraticCurveTo(uu * 1.4, -uu * 1.3, uu * 1.3, 0); p.closePath(); });
    c.strokeStyle = "rgba(70,45,20,0.55)"; c.lineWidth = uu * 0.04; c.beginPath();   // 엮은 가지 결
    for (let k = -5; k <= 5; k++) { c.moveTo(k * uu * 0.23, 0); c.quadraticCurveTo(k * uu * 0.2, -uu * 0.7, k * uu * 0.12, -uu * 1.3); }
    for (const yy of [-0.35, -0.7, -1.0]) { c.moveTo(-uu * 1.25, yy * uu); c.quadraticCurveTo(0, (yy - 0.1) * uu, uu * 1.25, yy * uu); }
    c.stroke();
    c.fillStyle = "#3a2614"; c.beginPath(); c.ellipse(uu * 0.3, -uu * 0.3, uu * 0.32, uu * 0.3, 0, Math.PI, TAU); c.fill(); c.fillRect(uu * -0.02, -uu * 0.3, uu * 0.64, uu * 0.3);   // 문
    inked(c, "#d8bf7a", l * 0.8, (p) => { p.moveTo(-uu * 1.5, -uu * 1.05); p.quadraticCurveTo(-uu * 0.6, -uu * 2.1, 0, -uu * 2.15); p.quadraticCurveTo(uu * 0.6, -uu * 2.1, uu * 1.5, -uu * 1.05); p.quadraticCurveTo(0, -uu * 1.35, -uu * 1.5, -uu * 1.05); p.closePath(); });
  });
  blit(frame, x, y);
  for (let i = 0; i < eggs; i++) inked(g, "#f3ead8", lw * 0.4, (c) => c.ellipse(x - u * 0.9 + i * u * 0.18, y + u * 0.15, u * 0.08, u * 0.1, 0, 0, TAU));
  for (let i = 0; i < birds; i++) {   // 닭: 동그란 몸, 붉은 볏, 콕콕 쪼는 고개
    const bx = x - u * 0.4 + i * u * 0.55 + Math.sin(now / 900 + i * 2) * u * 0.1, by = y + u * 0.45 + (i % 2) * u * 0.15, peck = Math.max(0, Math.sin(now / 300 + i * 1.7)) * u * 0.1;
    inked(g, i % 2 ? "#b8743a" : "#e8dcc4", lw * 0.6, (c) => c.ellipse(bx, by - u * 0.18, u * 0.2, u * 0.15, 0, 0, TAU));
    inked(g, i % 2 ? "#b8743a" : "#e8dcc4", lw * 0.5, (c) => c.arc(bx + u * 0.16, by - u * 0.32 + peck, u * 0.09, 0, TAU));
    g.fillStyle = "#d0402f"; g.beginPath(); g.arc(bx + u * 0.17, by - u * 0.42 + peck, u * 0.04, 0, TAU); g.fill();
    g.fillStyle = "#e0a030"; g.beginPath(); g.moveTo(bx + u * 0.24, by - u * 0.33 + peck); g.lineTo(bx + u * 0.32, by - u * 0.3 + peck); g.lineTo(bx + u * 0.24, by - u * 0.27 + peck); g.fill();
  }
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 8) worldLabel(fi["품는 알"] ? `닭장 · 알 ${fi["품는 알"]}개를 품는 중` : fi["닭"] ? `닭장 · 닭 ${fi["닭"]}마리${fi["알"] ? ` · 알 ${fi["알"]}` : ""}` : "닭장", x, y - u * 2.3, u, "#f3ead8");
}
function drawSwing(st, x, y, u, lw, g, now) {   // 그네: 머리 위 굵은 가지에 맨 두 가닥 동아줄과 널빤지. 아무도 안 타면 바람에 살랑
  const top = y - u * 4.2, rider = curPeople().find((q) => q[7] === "swing" && dist(q[1], q[2], st[2], st[3]) < 3.6);
  const ph = rider ? Math.sin(now / 520 + rider[0]) : Math.sin(now / 1500) * 0.08, sx = x + ph * u * 0.9, sy = y - u * 0.55 - Math.abs(ph) * u * 0.55;
  g.lineCap = "round";
  for (const [c, w] of [[THEME.ink, 0.2], ["#7a5228", 0.13]]) { g.strokeStyle = c; g.lineWidth = u * w; g.beginPath(); g.moveTo(x - u * 1.6, top + u * 0.15); g.quadraticCurveTo(x, top - u * 0.2, x + u * 1.6, top + u * 0.05); g.stroke(); }   // 굵은 가지
  g.fillStyle = "#5f9f38"; for (const [dx, dy, r] of [[-1.5, 0.0, 0.35], [1.5, -0.1, 0.3], [-1.0, -0.2, 0.25]]) { g.beginPath(); g.arc(x + dx * u, top + dy * u, r * u, 0, TAU); g.fill(); }
  g.strokeStyle = "#c9a46a"; g.lineWidth = Math.max(1, u * 0.06);
  for (const s of [-1, 1]) { g.beginPath(); g.moveTo(x + s * u * 0.45, top + u * 0.05); g.lineTo(sx + s * u * 0.4, sy); g.stroke(); }
  inked(g, "#9c6a3a", lw * 0.8, (c) => rrect(c, sx - u * 0.5, sy - u * 0.06, u * 1.0, u * 0.14, u * 0.04));   // 널빤지
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 8) worldLabel("그네", x, top - u * 0.4, u, "#f3ead8");
}
function drawDambiMarks(st, x, y, u, g) {   // 607장 담비: 매단 벌통은 위로 밧줄, 털린 벌통 둘레엔 작은 발자국과 뜯긴 밀랍
  const fi = st[5] || {};
  if (fi["매달림"]) { g.strokeStyle = "#a88a55"; g.lineWidth = Math.max(1, u * 0.06); g.beginPath(); g.moveTo(x - u * 0.15, y - u * 3.7); g.lineTo(x - u * 0.25, y - u * 5.0); g.moveTo(x + u * 0.15, y - u * 3.7); g.lineTo(x + u * 0.25, y - u * 5.0); g.stroke(); g.strokeStyle = "#5e4329"; g.lineWidth = Math.max(1.5, u * 0.16); g.beginPath(); g.moveTo(x - u * 1.6, y - u * 4.8); g.quadraticCurveTo(x, y - u * 5.2, x + u * 1.7, y - u * 5.05); g.stroke(); g.lineWidth = Math.max(1, u * 0.08); g.beginPath(); g.moveTo(x + u * 0.9, y - u * 5.1); g.lineTo(x + u * 1.2, y - u * 5.6); g.stroke(); }
  if (fi["담비"] != null && (S.clockDay || 0) - fi["담비"] <= 1) {
    g.fillStyle = "rgba(70,50,30,0.55)"; for (let k = 0; k < 7; k++) { const px = x + (k - 3) * u * 0.32, py = y + u * (0.35 + (k % 2) * 0.22); g.beginPath(); g.ellipse(px, py, u * 0.06, u * 0.08, 0, 0, TAU); g.fill(); for (let t = -1; t <= 1; t++) { g.beginPath(); g.arc(px + t * u * 0.05, py - u * 0.1, u * 0.022, 0, TAU); g.fill(); } }
    g.fillStyle = "#e3c46a"; for (let k = 0; k < 5; k++) { g.beginPath(); g.ellipse(x + Math.cos(k * 2.3) * u * 0.7, y + u * 0.1 + Math.sin(k * 1.7) * u * 0.2, u * 0.07, u * 0.045, k, 0, TAU); g.fill(); }
  }
}
function drawBeebox(st, x, y, u, lw, g, now) {   // 벌통: 돌 받침 위에 세운 속 파낸 통나무, 마른풀 고깔 지붕, 아래쪽 작은 드나드는 구멍. 벌이 들면 주위를 벌이 맴돈다
  const fi = st[5] || {};
  const frame = cachedSprite("beebox", 2.0, 2.8, 1.0, 2.5, (c, uu) => {
    const l = lineW(uu);
    groundShadow(c, 0, 0, uu * 0.7, uu * 0.22);
    inked(c, THEME.stone, l * 0.6, (p) => p.ellipse(0, -uu * 0.08, uu * 0.6, uu * 0.18, 0, 0, TAU));
    inked(c, "#9c6a3a", l, (p) => rrect(p, -uu * 0.42, -uu * 1.6, uu * 0.84, uu * 1.48, uu * 0.18));
    c.strokeStyle = "rgba(60,35,15,0.5)"; c.lineWidth = uu * 0.035; c.beginPath(); for (const yy of [-1.25, -0.85, -0.45]) { c.moveTo(-uu * 0.4, yy * uu); c.quadraticCurveTo(0, (yy + 0.06) * uu, uu * 0.4, yy * uu); } c.stroke();   // 나이테 결
    c.fillStyle = "#2a1a10"; c.beginPath(); c.ellipse(0, -uu * 0.35, uu * 0.1, uu * 0.06, 0, 0, TAU); c.fill();   // 드나드는 구멍
    inked(c, "#d8bf7a", l * 0.8, (p) => { p.moveTo(-uu * 0.62, -uu * 1.5); p.quadraticCurveTo(-uu * 0.2, -uu * 2.4, 0, -uu * 2.5); p.quadraticCurveTo(uu * 0.2, -uu * 2.4, uu * 0.62, -uu * 1.5); p.closePath(); });   // 마른풀 고깔
    c.strokeStyle = "rgba(150,110,50,0.7)"; c.lineWidth = uu * 0.03; c.beginPath(); for (let k = -3; k <= 3; k++) { c.moveTo(k * uu * 0.08, -uu * 2.35); c.lineTo(k * uu * 0.17, -uu * 1.55); } c.stroke();
  });
  blit(frame, x, y);
  if (fi["벌"]) for (let i = 0; i < 5; i++) { const a = now / 500 + i * 1.3, bx = x + Math.cos(a) * u * (0.6 + 0.2 * Math.sin(a * 1.7 + i)), by = y - u * 0.9 + Math.sin(a * 1.3) * u * 0.5; g.fillStyle = "#e8b830"; g.beginPath(); g.ellipse(bx, by, u * 0.06, u * 0.045, 0, 0, TAU); g.fill(); g.fillStyle = THEME.ink; g.fillRect(bx - u * 0.01, by - u * 0.04, u * 0.02, u * 0.08); }
  if (fi["꿀"] > 0) { g.fillStyle = "rgba(230,170,40,0.9)"; g.beginPath(); g.ellipse(x, y - u * 0.25, u * 0.12, u * 0.07, 0, 0, TAU); g.fill(); }   // 구멍 아래 꿀 방울
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 8) worldLabel(!fi["벌"] ? "벌통 · 벌을 기다린다" : fi["꿀"] > 0 ? `벌통 · 꿀 ${fi["꿀"]}덩이` : "벌통 · 윙윙", x, y - u * 2.7, u, "#f3ead8");
}
function drawSot(st, x, y, u, lw, g, now) {   // 가마솥: 돌로 쌓은 낮은 아궁이 위에 배불뚝이 청동 솥, 두툼한 뚜껑과 꼭지, 귀 둘. 불이 곁에 있으면 김이 모락모락
  const frame = cachedSprite("sot", 3.0, 2.6, 1.5, 2.2, (c, uu) => {
    const l = lineW(uu);
    groundShadow(c, 0, 0, uu * 1.3, uu * 0.35);
    for (const [sx, sy, r] of [[-1.0, -0.15, 0.3], [-0.5, 0.02, 0.28], [0.05, 0.08, 0.3], [0.6, 0.0, 0.28], [1.05, -0.15, 0.27]]) inked(c, THEME.stone, l * 0.6, (p) => p.ellipse(sx * uu, sy * uu, r * uu, r * 0.7 * uu, 0, 0, TAU));
    c.fillStyle = "#2a1a10"; c.beginPath(); c.ellipse(0, -uu * 0.2, uu * 0.55, uu * 0.18, 0, 0, TAU); c.fill();   // 아궁이 입
    inked(c, "#4a4038", l, (p) => { p.moveTo(-uu * 0.95, -uu * 0.95); p.quadraticCurveTo(-uu * 1.05, -uu * 0.2, -uu * 0.35, -uu * 0.12); p.lineTo(uu * 0.35, -uu * 0.12); p.quadraticCurveTo(uu * 1.05, -uu * 0.2, uu * 0.95, -uu * 0.95); p.closePath(); });   // 솥 배
    c.fillStyle = "rgba(255,230,180,0.18)"; c.beginPath(); c.ellipse(-uu * 0.45, -uu * 0.6, uu * 0.18, uu * 0.28, -0.3, 0, TAU); c.fill();
    inked(c, "#5c5046", l * 0.8, (p) => p.ellipse(0, -uu * 0.95, uu * 1.12, uu * 0.18, 0, 0, TAU));   // 솥전
    for (const s of [-1, 1]) inked(c, "#5c5046", l * 0.6, (p) => rrect(p, s * uu * 1.12 - uu * 0.12, -uu * 1.02, uu * 0.24, uu * 0.12, uu * 0.04));   // 귀
    inked(c, "#6b5e52", l * 0.8, (p) => { p.ellipse(0, -uu * 1.05, uu * 0.92, uu * 0.32, 0, Math.PI, TAU); p.closePath(); });   // 뚜껑
    inked(c, "#4a4038", l * 0.6, (p) => p.ellipse(0, -uu * 1.38, uu * 0.14, uu * 0.08, 0, 0, TAU));   // 꼭지
  });
  blit(frame, x, y);
  const hot = S.fires.some((f) => f[4] && dist(f[1], f[2], st[2], st[3]) <= ((S.balance || {})["sot.fire"] ?? 4) + 1);
  if (hot) for (let i = 0; i < 4; i++) { const t = (now / 1800 + i / 4) % 1; g.fillStyle = `rgba(250,250,245,${0.5 * (1 - t)})`; g.beginPath(); g.arc(x + Math.sin(t * 6 + i * 2) * u * 0.3 + (i - 1.5) * u * 0.2, y - u * 1.45 - t * u * 1.6, u * (0.12 + t * 0.25), 0, TAU); g.fill(); }
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 8) worldLabel(hot ? "가마솥 · 설설 끓는다" : "가마솥 · 불이 곁에 있어야 끓는다", x, y - u * 2.2, u, "#f3ead8");
}
function drawJangseung(st, x, y, u, lw, g, now) {   // 장승 한 쌍: 통나무 기둥 꼭대기에 관모 쓴 얼굴(부릅뜬 눈·주먹코·드러낸 이), 몸통엔 숯으로 쓴 글씨 줄
  const frame = cachedSprite("jangseung", 3.0, 3.6, 1.5, 3.4, (c, uu) => {
    const l = lineW(uu);
    groundShadow(c, 0, 0, uu * 1.2, uu * 0.3);
    for (const [px, h, hat, cheek] of [[-0.55, 2.9, "#3a2f28", "#d0533f"], [0.55, 2.55, "#6b4a2e", "#e07a6a"]]) {
      const w = 0.27 * uu, cx = px * uu;
      inked(c, "#b48a5c", l, (p) => { p.moveTo(cx - w, 0); p.lineTo(cx - w * 0.92, -h * uu + uu * 0.5); p.quadraticCurveTo(cx, -h * uu + uu * 0.2, cx + w * 0.92, -h * uu + uu * 0.5); p.lineTo(cx + w, 0); p.closePath(); });
      c.strokeStyle = "rgba(90,60,30,0.35)"; c.lineWidth = uu * 0.025; c.beginPath(); c.moveTo(cx - w * 0.5, -uu * 0.1); c.lineTo(cx - w * 0.45, -h * uu + uu * 1.3); c.stroke();   // 나뭇결
      inked(c, hat, l * 0.8, (p) => { p.moveTo(cx - w * 1.15, -h * uu + uu * 0.42); p.lineTo(cx + w * 1.15, -h * uu + uu * 0.42); p.lineTo(cx + w * 0.7, -h * uu + uu * 0.05); p.quadraticCurveTo(cx, -h * uu - uu * 0.15, cx - w * 0.7, -h * uu + uu * 0.05); p.closePath(); });   // 관모
      const ey = -h * uu + uu * 0.68;
      for (const s of [-1, 1]) { inked(c, "#f3ead8", l * 0.5, (p) => p.arc(cx + s * w * 0.45, ey, uu * 0.085, 0, TAU)); c.fillStyle = THEME.ink; c.beginPath(); c.arc(cx + s * w * 0.45, ey, uu * 0.04, 0, TAU); c.fill(); c.strokeStyle = THEME.ink; c.lineWidth = uu * 0.04; c.beginPath(); c.moveTo(cx + s * w * 0.15, ey - uu * 0.12); c.lineTo(cx + s * w * 0.75, ey - uu * 0.2); c.stroke(); c.fillStyle = cheek; c.beginPath(); c.ellipse(cx + s * w * 0.62, ey + uu * 0.22, uu * 0.06, uu * 0.04, 0, 0, TAU); c.fill(); }
      inked(c, "#a07448", l * 0.5, (p) => p.ellipse(cx, ey + uu * 0.2, uu * 0.08, uu * 0.11, 0, 0, TAU));   // 주먹코
      inked(c, "#f3ead8", l * 0.6, (p) => rrect(p, cx - w * 0.55, ey + uu * 0.36, w * 1.1, uu * 0.13, uu * 0.04));   // 드러낸 이
      c.strokeStyle = THEME.ink; c.lineWidth = uu * 0.02; c.beginPath(); for (let k = 1; k < 4; k++) { c.moveTo(cx - w * 0.55 + w * 1.1 * k / 4, ey + uu * 0.36); c.lineTo(cx - w * 0.55 + w * 1.1 * k / 4, ey + uu * 0.49); } c.stroke();
      c.strokeStyle = "#2a2018"; c.lineWidth = uu * 0.05; c.lineCap = "round"; c.beginPath();   // 숯 글씨: 굵은 획 몇 줄
      for (let k = 0; k < 4; k++) { const yy = -h * uu + uu * (1.45 + k * 0.32); c.moveTo(cx - w * 0.35, yy); c.lineTo(cx + w * 0.35, yy + uu * 0.02); if (k % 2) { c.moveTo(cx, yy - uu * 0.1); c.lineTo(cx, yy + uu * 0.12); } }
      c.stroke();
    }
    for (const [sx, r] of [[-0.95, 0.18], [0.95, 0.16], [0, 0.14]]) inked(c, "#9c968a", l * 0.5, (p) => p.ellipse(sx * uu, -uu * 0.04, r * uu, r * 0.6 * uu, 0, 0, TAU));
  });
  blit(frame, x, y);
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 8) worldLabel("장승 · 천하대장군 지하여장군", x, y - u * 3.3, u, "#f3ead8");
}
function drawIcehouse(st, x, y, u, lw, g, now) {   // 얼음 굴: 반쯤 묻힌 돌 둔덕 위에 두툼한 짚 지붕, 앞에 나무 문. 얼음이 있으면 문틈으로 푸른 냉기
  const fi = st[5] || {}, ice = fi["얼음덩이"] || 0;
  const frame = cachedSprite("icehouse", 4.0, 2.8, 2.0, 2.5, (c, uu) => {
    const l = lineW(uu);
    groundShadow(c, 0, 0, uu * 1.8, uu * 0.35);
    inked(c, "#8f8a80", l, (p) => { p.moveTo(-uu * 1.7, 0); p.quadraticCurveTo(-uu * 1.6, -uu * 1.0, 0, -uu * 1.1); p.quadraticCurveTo(uu * 1.6, -uu * 1.0, uu * 1.7, 0); p.closePath(); });
    for (const [sx, sy] of [[-1.2, -0.3], [-0.6, -0.6], [0.6, -0.65], [1.2, -0.3], [0, -0.85]]) inked(c, "#a39d90", l * 0.4, (p) => p.ellipse(sx * uu, sy * uu, uu * 0.22, uu * 0.13, 0, 0, TAU));
    inked(c, "#d9c07a", l, (p) => { p.moveTo(-uu * 1.85, -uu * 0.75); p.quadraticCurveTo(0, -uu * 2.4, uu * 1.85, -uu * 0.75); p.quadraticCurveTo(0, -uu * 1.15, -uu * 1.85, -uu * 0.75); p.closePath(); });
    c.strokeStyle = "rgba(140,105,45,0.55)"; c.lineWidth = uu * 0.035; for (let k = -4; k <= 4; k++) { c.beginPath(); c.moveTo(k * uu * 0.38, -uu * (1.05 + 0.6 * (1 - Math.abs(k) / 5))); c.lineTo(k * uu * 0.42, -uu * 0.85); c.stroke(); }
    inked(c, "#7a5228", l * 0.7, (p) => rrect(p, -uu * 0.35, -uu * 0.7, uu * 0.7, uu * 0.7, uu * 0.08));
    c.strokeStyle = "#5a3a1c"; c.lineWidth = uu * 0.04; c.beginPath(); c.moveTo(0, -uu * 0.68); c.lineTo(0, 0); c.stroke();
  });
  blit(frame, x, y);
  if (ice) { const a = 0.35 + Math.sin(now / 600) * 0.12; g.fillStyle = `rgba(170,215,255,${a})`; g.beginPath(); g.ellipse(x, y - u * 0.05, u * 0.55, u * 0.12, 0, 0, TAU); g.fill(); }
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 8) worldLabel(`얼음 굴 · 얼음 ${ice}`, x, y - u * 2.5, u, "#f3ead8");
}
function drawCharKiln(st, x, y, u, lw, g, now) {   // 숯가마: 진흙을 두껍게 바른 둥근 무덤 모양, 뜸 들일 땐 꼭대기 구멍에서 가는 연기, 다 되면 아가리 앞 까만 숯
  const fi = st[5] || {}, burning = (fi["굽는"] || 0) > 0;
  const frame = cachedSprite("charkiln", 3.4, 2.6, 1.7, 2.3, (c, uu) => {
    const l = lineW(uu);
    groundShadow(c, 0, 0, uu * 1.5, uu * 0.35);
    inked(c, "#9a7a5a", l, (p) => { p.moveTo(-uu * 1.45, 0); p.quadraticCurveTo(-uu * 1.4, -uu * 1.9, 0, -uu * 2.0); p.quadraticCurveTo(uu * 1.4, -uu * 1.9, uu * 1.45, 0); p.closePath(); });
    c.fillStyle = "rgba(255,255,255,0.18)"; c.beginPath(); c.ellipse(-uu * 0.55, -uu * 1.25, uu * 0.35, uu * 0.6, -0.3, 0, TAU); c.fill();
    for (const [sx, sy] of [[-0.9, -0.35], [0.85, -0.5], [-0.3, -0.25], [0.4, -0.95], [-0.6, -1.1]]) inked(c, "#8a8478", l * 0.4, (p) => p.ellipse(sx * uu, sy * uu, uu * 0.17, uu * 0.11, 0, 0, TAU));
    inked(c, "#3a2a1e", l * 0.7, (p) => { p.moveTo(-uu * 0.38, 0); p.quadraticCurveTo(-uu * 0.38, -uu * 0.6, 0, -uu * 0.62); p.quadraticCurveTo(uu * 0.38, -uu * 0.6, uu * 0.38, 0); p.closePath(); });
    inked(c, "#5a4a3a", l * 0.5, (p) => p.ellipse(0, -uu * 1.98, uu * 0.18, uu * 0.07, 0, 0, TAU));
  });
  blit(frame, x, y);
  if (burning) {
    g.fillStyle = `rgba(255,${120 + Math.sin(now / 200) * 40 | 0},40,0.55)`; g.beginPath(); g.ellipse(x, y - u * 0.2, u * 0.25, u * 0.15, 0, 0, TAU); g.fill();
    for (let i = 0; i < 3; i++) { const k = ((now / 2200) + i / 3) % 1, sx = x + Math.sin(k * 6 + i) * u * 0.25 * k, sy = y - u * (2.1 + k * 1.6); g.fillStyle = `rgba(200,200,200,${0.45 * (1 - k)})`; g.beginPath(); g.arc(sx, sy, u * (0.12 + k * 0.25), 0, TAU); g.fill(); }
  }
  if (fi["숯"]) for (let i = 0; i < Math.min(4, fi["숯"]); i++) inked(g, "#26221f", lw * 0.5, (c) => rrect(c, x + (i - 1.5) * u * 0.28 - u * 0.11, y + u * 0.15, u * 0.22, u * 0.14, u * 0.04));
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 8) worldLabel(fi["숯"] ? "숯가마 · 숯이 다 되었다!" : burning ? `숯가마 · 뜸 들이는 중 ${Math.ceil(fi["굽는"] / 60)}분` : "숯가마 · 비었다", x, y - u * 2.6, u, "#f3ead8");
}
function drawSilkTray(st, x, y, u, lw, g, now) {   // 누에 채반: 다리 넷 달린 둥근 채반, 뽕잎 위 꼬물대는 누에, 다 자라면 하얀 고치
  const fi = st[5] || {}, worms = fi["누에"] || 0, leaves = fi["뽕잎"] || 0, coc = fi["고치"] || 0;
  const frame = cachedSprite("silktray", 3.0, 2.0, 1.5, 1.6, (c, uu) => {
    const l = lineW(uu);
    groundShadow(c, 0, 0, uu * 1.3, uu * 0.3);
    for (const sx of [-0.95, 0.95]) inked(c, "#7a5228", l * 0.6, (p) => rrect(p, sx * uu - uu * 0.06, -uu * 0.75, uu * 0.12, uu * 0.75, uu * 0.04));
    inked(c, "#b8915a", l * 0.8, (p) => p.ellipse(0, -uu * 0.85, uu * 1.3, uu * 0.45, 0, 0, TAU));
    c.strokeStyle = "rgba(110,75,35,0.5)"; c.lineWidth = uu * 0.03;
    for (let k = -3; k <= 3; k++) { c.beginPath(); c.moveTo(k * uu * 0.3, -uu * 1.22); c.lineTo(k * uu * 0.3, -uu * 0.48); c.stroke(); }
    c.beginPath(); c.ellipse(0, -uu * 0.85, uu * 1.0, uu * 0.32, 0, 0, TAU); c.stroke();
  });
  blit(frame, x, y);
  for (let i = 0; i < Math.min(5, leaves); i++) { const a = i * 1.3, lx = x + Math.cos(a) * u * 0.6, ly = y - u * 0.85 + Math.sin(a) * u * 0.18; inked(g, i % 2 ? "#4f8a4a" : "#5f9a52", lw * 0.5, (c) => c.ellipse(lx, ly, u * 0.28, u * 0.13, a, 0, TAU)); }
  for (let i = 0; i < Math.min(6, worms); i++) { const wx = x + (-0.7 + 1.4 * (i + 0.5) / Math.min(6, worms)) * u, wy = y - u * (0.8 + (i % 2) * 0.12), wig = Math.sin(now / 300 + i * 2) * u * 0.04;
    g.strokeStyle = THEME.ink; g.lineWidth = u * 0.13; g.lineCap = "round"; g.beginPath(); g.moveTo(wx - u * 0.14, wy); g.quadraticCurveTo(wx, wy + wig, wx + u * 0.14, wy); g.stroke();
    g.strokeStyle = "#f2eee2"; g.lineWidth = u * 0.08; g.beginPath(); g.moveTo(wx - u * 0.14, wy); g.quadraticCurveTo(wx, wy + wig, wx + u * 0.14, wy); g.stroke(); }
  for (let i = 0; i < Math.min(6, coc); i++) { const cx = x + (-0.7 + 1.4 * (i + 0.5) / Math.min(6, coc)) * u, cy = y - u * (0.88 + (i % 2) * 0.1); inked(g, "#fbf7ea", lw * 0.6, (c) => c.ellipse(cx, cy, u * 0.16, u * 0.1, 0.3, 0, TAU)); }
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 8) worldLabel(coc ? "누에 채반 · 고치!" : worms ? `누에 ${worms} · ${Math.floor(fi["자람"] || 0)}%${leaves ? "" : " · 잎이 없다"}` : "누에 채반", x, y - u * 1.8, u, "#f3ead8");
}
function drawDitchLine(st, f, toX, toY, u, now) {   // 강에서 밭까지 구불구불 판 고랑. 물이 흐르면 반짝이가 흘러간다
  const g = ctx, x0 = toX(st[2]), y0 = toY(st[3]), x1 = toX(f[2]), y1 = toY(f[3]), clog = (st[5] || {})["메움"], frozen = S.wx && S.wx.season === "겨울";
  const n = Math.max(6, Math.round(Math.hypot(x1 - x0, y1 - y0) / (u * 1.5))), pts = [];
  for (let i = 0; i <= n; i++) { const t = i / n, w = Math.sin(t * Math.PI) * Math.sin(t * 9 + st[0]) * u * 0.6; const nx = -(y1 - y0), ny = x1 - x0, L = Math.hypot(nx, ny) || 1; pts.push([x0 + (x1 - x0) * t + nx / L * w, y0 + (y1 - y0) * t + ny / L * w]); }
  const path = () => { g.beginPath(); g.moveTo(pts[0][0], pts[0][1]); for (const q of pts.slice(1)) g.lineTo(q[0], q[1]); };
  g.lineCap = "round"; g.lineJoin = "round";
  path(); g.strokeStyle = "#6e5434"; g.lineWidth = u * 0.55; g.stroke();
  path(); g.strokeStyle = clog ? "#8a6d48" : frozen ? "#cfe3ee" : "#5b8fb0"; g.lineWidth = u * 0.32; g.stroke();
  if (!clog && !frozen) { g.setLineDash([u * 0.15, u * 0.9]); g.lineDashOffset = -(now / 60) % (u * 1.05); path(); g.strokeStyle = "rgba(235,245,255,0.75)"; g.lineWidth = u * 0.1; g.stroke(); g.setLineDash([]); }
}
function drawDitch(st, x, y, u, lw, g, now) {   // 도랑 어귀: 돌로 괸 물 드는 입. 메워지면 흙무더기
  const clog = (st[5] || {})["메움"];
  inked(g, "#6e5434", lw * 0.5, (c) => c.ellipse(x, y, u * 0.9, u * 0.45, 0, 0, TAU));
  inked(g, clog ? "#8a6d48" : "#5b8fb0", lw * 0.4, (c) => c.ellipse(x, y, u * 0.6, u * 0.28, 0, 0, TAU));
  for (let i = 0; i < 6; i++) { const a = (i / 6) * TAU; inked(g, THEME.stone, lw * 0.4, (c) => c.ellipse(x + Math.cos(a) * u * 0.85, y + Math.sin(a) * u * 0.42, u * 0.17, u * 0.11, a, 0, TAU)); }
  if (clog) inked(g, "#8a6d48", lw * 0.5, (c) => c.ellipse(x, y - u * 0.12, u * 0.45, u * 0.25, 0, 0, TAU));
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 7) worldLabel(clog ? "도랑 · 메워졌다" : "도랑", x, y - u * 0.9, u, "#f3ead8");
}
function drawTongbal(st, x, y, u, lw, g, now) {   // 통발: 가지로 엮은 길쭉한 통이 물에 반쯤 잠겼다. 위로 끈 한 가닥이 말뚝에 매여 있다. 들면 물이 일렁인다
  const fi = st[5] || {}, n = (fi["물고기"] || 0) + (fi["가재"] || 0);
  g.fillStyle = "rgba(90,140,170,0.35)"; g.beginPath(); g.ellipse(x, y + u * 0.15, u * 1.0, u * 0.35, 0, 0, TAU); g.fill();
  inked(g, "#a07a46", lw * 0.6, (c) => { c.moveTo(x - u * 0.75, y - u * 0.25); c.lineTo(x + u * 0.45, y - u * 0.38); c.lineTo(x + u * 0.75, y - u * 0.05); c.lineTo(x + u * 0.45, y + u * 0.25); c.lineTo(x - u * 0.75, y + u * 0.12); c.closePath(); });
  g.strokeStyle = "rgba(70,45,20,0.7)"; g.lineWidth = Math.max(1, lw * 0.4); g.beginPath();
  for (let i = 0; i < 5; i++) { const t = -0.6 + i * 0.27; g.moveTo(x + t * u, y - u * (0.28 + i * 0.02)); g.lineTo(x + t * u, y + u * (0.14 + i * 0.02)); }
  g.stroke();
  inked(g, "#5a3d1e", lw * 0.5, (c) => c.ellipse(x - u * 0.75, y - u * 0.06, u * 0.12, u * 0.2, 0, 0, TAU));   // 입구
  inked(g, "#7a5228", lw * 0.5, (c) => rrect(c, x + u * 0.85, y - u * 0.9, u * 0.09, u * 0.9, u * 0.03));   // 말뚝
  g.strokeStyle = "#d8c49a"; g.lineWidth = Math.max(1, lw * 0.35); g.beginPath(); g.moveTo(x + u * 0.6, y - u * 0.2); g.quadraticCurveTo(x + u * 0.8, y - u * 0.5, x + u * 0.9, y - u * 0.7); g.stroke();
  if (n) { const k = Math.sin(now / 300) * 0.5 + 0.5; g.strokeStyle = `rgba(230,240,250,${0.35 + 0.3 * k})`; g.lineWidth = Math.max(1, lw * 0.4); g.beginPath(); g.ellipse(x, y + u * 0.1, u * (0.5 + 0.3 * k), u * (0.18 + 0.1 * k), 0, 0, TAU); g.stroke(); }
  if (fi["미끼"] && S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 6) worldLabel(n ? `통발 · ${n}` : "통발", x, y - u * 1.1, u, "#f3ead8");
  else if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 6) worldLabel("통발 · 미끼 없음", x, y - u * 1.1, u, "#e8c9a0");
}
function drawRoad(st, x, y, u, lw, g, now) {   // 돌길: 진흙 바탕에 손으로 고른 납작한 돌 다섯 장. 돌마다 크기·기울기가 조금씩 다르다
  const sd = (st[0] * 9301 + 49297) % 233280;
  inked(g, "#9c8058", lw * 0.4, (c) => c.ellipse(x, y, u * 1.25, u * 0.62, 0, 0, TAU));
  const P = [[-0.55, -0.12, 0.42], [0.1, -0.22, 0.38], [0.6, 0.02, 0.36], [-0.2, 0.22, 0.4], [0.38, 0.3, 0.3]];
  for (let i = 0; i < P.length; i++) {
    const [dx, dy, r] = P[i], j = ((sd >> i) & 7) / 7 - 0.5;
    inked(g, i % 2 ? THEME.stone : THEME.stoneTop, lw * 0.5, (c) => c.ellipse(x + (dx + j * 0.08) * u, y + dy * u, r * u, r * 0.55 * u, j * 0.6, 0, TAU));
  }
}
function drawSundial(st, x, y, u, lw, g, now) {   // 해시계: 판판한 둥근 돌에 금, 곧은 막대. 낮엔 해 따라 그림자가 돈다
  const snap = S.snaps[S.snaps.length - 1] || {}, dk = snap.dark || 0, tod = S.wx && S.wx.tod != null ? S.wx.tod : ((now / 60000) % 1);
  inked(g, THEME.stone, lw, (c) => c.ellipse(x, y, u * 1.0, u * 0.55, 0, 0, TAU));
  inked(g, THEME.stoneTop, lw * 0.6, (c) => c.ellipse(x, y - u * 0.08, u * 0.85, u * 0.44, 0, 0, TAU));
  g.strokeStyle = "rgba(60,50,40,0.55)"; g.lineWidth = Math.max(1, lw * 0.5); g.beginPath();
  for (let i = 0; i <= 6; i++) { const a = Math.PI + i * Math.PI / 6; g.moveTo(x + Math.cos(a) * u * 0.25, y - u * 0.08 + Math.sin(a) * u * 0.13); g.lineTo(x + Math.cos(a) * u * 0.75, y - u * 0.08 + Math.sin(a) * u * 0.38); }
  g.stroke();
  if (dk < 0.5) { const a = Math.PI + (((Date.now() / 20000) % 1)) * Math.PI; g.strokeStyle = `rgba(30,25,20,${0.45 * (1 - dk * 2)})`; g.lineWidth = Math.max(1, u * 0.08); g.beginPath(); g.moveTo(x, y - u * 0.08); g.lineTo(x + Math.cos(a) * u * 0.7, y - u * 0.08 + Math.sin(a) * u * 0.36); g.stroke(); }   // 그림자
  inked(g, "#7a5228", lw * 0.6, (c) => rrect(c, x - u * 0.05, y - u * 0.95, u * 0.1, u * 0.9, u * 0.03));   // 막대
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 8) worldLabel("해시계", x, y - u * 1.2, u, "#f3ead8");
}
function drawCompost(st, x, y, u, lw, g, now) {   // 두엄 더미: 나뭇가지 테 안에 쌓인 풀더미. 많이 쌓일수록 높고, 삭는 중엔 김이 오른다. 거름은 검은 흙무더기
  const fi = st[5] || {}, n = Math.min(12, fi["삭는"] || 0), h = 0.3 + n * 0.06, ripe = fi["거름"] || 0;
  g.fillStyle = "rgba(40,24,10,0.25)"; g.beginPath(); g.ellipse(x, y + u * 0.1, u * 1.2, u * 0.45, 0, 0, TAU); g.fill();
  if (n) inked(g, "#8f7a45", lw, (c) => { c.moveTo(x - u * 1.0, y); c.quadraticCurveTo(x - u * 0.8, y - u * h * 1.6, x, y - u * h * 1.9); c.quadraticCurveTo(x + u * 0.8, y - u * h * 1.6, x + u * 1.0, y); c.closePath(); });
  if (n) { g.strokeStyle = "#c9a764"; g.lineWidth = Math.max(1, lw * 0.5); g.beginPath(); for (let i = 0; i < 7; i++) { const px = x + (i - 3) * u * 0.25; g.moveTo(px, y - u * h * (1.2 + (i % 2) * 0.3)); g.lineTo(px + u * 0.12, y - u * h * (1.4 + (i % 3) * 0.2)); } g.stroke(); }
  for (let i = 0; i < Math.min(3, ripe); i++) inked(g, "#3d2a1a", lw * 0.7, (c) => c.ellipse(x + u * (0.9 + i * 0.3), y + u * 0.15, u * 0.28, u * 0.16, 0, 0, TAU));
  g.strokeStyle = "#7a5228"; g.lineWidth = Math.max(1, lw * 0.9); g.beginPath(); for (let i = 0; i < 8; i++) { const a = Math.PI * (0.05 + i * 0.13); g.moveTo(x - Math.cos(a) * u * 1.15, y + Math.sin(a) * u * 0.1); g.lineTo(x - Math.cos(a) * u * 1.15, y - u * 0.35); } g.stroke();   // 앞쪽 나뭇가지 테
  if (n >= 3) for (let i = 0; i < 3; i++) { const t = ((now / 2200) + i / 3) % 1; g.fillStyle = `rgba(235,235,225,${0.3 * (1 - t)})`; g.beginPath(); g.arc(x + (i - 1) * u * 0.35 + Math.sin(t * 6 + i) * u * 0.1, y - u * h * 1.9 - t * u * 1.4, u * (0.12 + t * 0.2), 0, TAU); g.fill(); }   // 김
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 8) worldLabel(ripe ? `두엄 · 거름 ${ripe}` : n ? `두엄 · 삭는 중 ${n}` : "두엄 더미", x, y - u * 1.6, u, "#f3ead8");
}
function drawRack(st, x, y, u, lw, g, now) {   // 덕장: 갈림 기둥 둘에 가로대, 줄줄이 걸린 물고기·고기. 마를수록 색이 짙어지고 바람에 살랑
  const fi = st[5] || {}, raw = (fi["물고기"] || 0) + (fi["생고기"] || 0) + (fi["삶은 고사리"] || 0) + (fi["무청"] || 0), dry = (fi["말린 생선"] || 0) + (fi["육포"] || 0) + (fi["말린 고사리"] || 0) + (fi["시래기"] || 0) + (fi["황태"] || 0);
  const frame = cachedSprite("rack", 3.6, 3.0, 1.8, 2.8, (c, uu) => {
    const l = lineW(uu);
    groundShadow(c, 0, 0, uu * 1.5, uu * 0.35);
    for (const sx of [-1.3, 1.3]) {
      inked(c, "#7a5228", l * 0.7, (p) => rrect(p, sx * uu - uu * 0.08, -uu * 2.2, uu * 0.16, uu * 2.2, uu * 0.05));
      c.strokeStyle = "#7a5228"; c.lineWidth = uu * 0.1; c.lineCap = "round"; c.beginPath(); c.moveTo(sx * uu, -uu * 2.1); c.lineTo(sx * uu - uu * 0.2, -uu * 2.45); c.moveTo(sx * uu, -uu * 2.1); c.lineTo(sx * uu + uu * 0.2, -uu * 2.45); c.stroke();
    }
    inked(c, "#8a6237", l * 0.7, (p) => rrect(p, -uu * 1.55, -uu * 2.25, uu * 3.1, uu * 0.14, uu * 0.05));   // 가로대
  });
  blit(frame, x, y);
  const items = [];
  for (const [k, n] of Object.entries(fi)) if (["물고기", "생고기", "말린 생선", "육포", "삶은 고사리", "말린 고사리", "무청", "시래기", "황태"].includes(k)) for (let i = 0; i < n; i++) items.push(k);
  const N = Math.min(8, items.length);
  for (let i = 0; i < N; i++) {
    const k = items[i], fx = x + (-1.1 + 2.2 * (i + 0.5) / N) * u, sway = Math.sin(now / 700 + i * 1.3) * u * 0.05, top = y - u * 2.1;
    g.strokeStyle = "#c9b48a"; g.lineWidth = Math.max(1, u * 0.03); g.beginPath(); g.moveTo(fx, top); g.lineTo(fx + sway, top + u * 0.2); g.stroke();
    if (k === "무청" || k === "시래기") {   // 무청·시래기 엮음 (274장): 잎이 넓게 늘어진 다발. 마르면 누렇게
      const cx = fx + sway, col = k === "시래기" ? "#8a7a3a" : "#4f8a3a"; g.lineWidth = lw * 0.8;
      for (const dx of [-0.16, -0.05, 0.06, 0.16]) { g.fillStyle = col; g.strokeStyle = THEME.ink; g.beginPath(); g.moveTo(cx, top + u * 0.2); g.quadraticCurveTo(cx + dx * u * 2.4, top + u * 0.5, cx + dx * u * 1.2, top + u * 1.0); g.quadraticCurveTo(cx + dx * u * 0.6, top + u * 0.55, cx, top + u * 0.2); g.fill(); g.stroke(); }
      g.fillStyle = "#c9b48a"; g.fillRect(cx - u * 0.07, top + u * 0.18, u * 0.14, u * 0.06);
      continue;
    }
    if (k === "삶은 고사리" || k === "말린 고사리") {   // 고사리 다발 (220장): 줄기 여럿이 늘어진 묶음
      const cx = fx + sway, col = k === "말린 고사리" ? "#6a4a2a" : "#6f8a3a"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 1.1;
      for (const dx of [-0.08, 0, 0.08]) { g.beginPath(); g.moveTo(cx, top + u * 0.2); g.quadraticCurveTo(cx + dx * u * 2, top + u * 0.5, cx + dx * u * 1.4, top + u * 0.85); g.stroke(); }
      g.strokeStyle = col; g.lineWidth = lw * 0.6; for (const dx of [-0.08, 0, 0.08]) { g.beginPath(); g.moveTo(cx, top + u * 0.2); g.quadraticCurveTo(cx + dx * u * 2, top + u * 0.5, cx + dx * u * 1.4, top + u * 0.85); g.stroke(); }
      g.fillStyle = "#c9b48a"; g.fillRect(cx - u * 0.07, top + u * 0.18, u * 0.14, u * 0.06);
      continue;
    }
    const fish = k === "물고기" || k === "말린 생선" || k === "황태", dried = k === "말린 생선" || k === "육포" || k === "황태";
    const col = k === "황태" ? "#e0bc5a" : k === "물고기" && fi["얼녹"] ? "#b8cfe0" : fish ? (dried ? "#a88b5c" : "#7d94a8") : (dried ? "#7a3a22" : "#c0574a");   // 황태(800장): 노랗게, 얼어 있는 물고기는 허옇게
    if (fish) inked(g, col, lw * 0.6, (c) => { const cx = fx + sway, cy = top + u * 0.55; c.moveTo(cx, cy - u * 0.35); c.quadraticCurveTo(cx + u * 0.16, cy, cx, cy + u * 0.3); c.lineTo(cx + u * 0.12, cy + u * 0.45); c.lineTo(cx - u * 0.12, cy + u * 0.45); c.lineTo(cx, cy + u * 0.3); c.quadraticCurveTo(cx - u * 0.16, cy, cx, cy - u * 0.35); c.closePath(); });
    else inked(g, col, lw * 0.6, (c) => rrect(c, fx + sway - u * 0.1, top + u * 0.2, u * 0.2, u * 0.5, u * 0.06));
  }
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 8) worldLabel(dry ? "덕장 · 다 말랐다!" : raw && fi["얼녹"] != null && (S.wx || {}).season === "겨울" ? `덕장 · 얼었다 녹았다 ${fi["얼녹"]}/${(S.balance || {})["htae.nights"] ?? 3}밤` : raw ? `덕장 · 마르는 중 ${Math.ceil((fi["말림"] || 0) / 60)}분` : "덕장 · 비었다", x, y - u * 3.0, u, "#f3ead8");
}
function drawHutch(st, x, y, u, lw, g, now) {   // 토끼 우리: 나뭇가지를 엮은 둥근 울, 마른풀 바닥. 토끼 수만큼 하얀 토끼가 깡충
  const fi = st[5] || {}, n = Math.min(8, fi["토끼"] || 0);
  const back = cachedSprite("hutchb", 3.4, 2.2, 1.7, 1.6, (c, uu) => {
    const l = lineW(uu);
    groundShadow(c, 0, 0, uu * 1.5, uu * 0.45);
    inked(c, "#d9c07a", l * 0.6, (p) => p.ellipse(0, -uu * 0.2, uu * 1.35, uu * 0.5, 0, 0, TAU));   // 마른풀 바닥
    for (let i = 0; i <= 10; i++) { const a = Math.PI + i * Math.PI / 10, px = Math.cos(a) * uu * 1.4, py = -uu * 0.2 + Math.sin(a) * uu * 0.52; inked(c, "#7a5228", l * 0.6, (p) => rrect(p, px - uu * 0.05, py - uu * 0.8, uu * 0.1, uu * 0.85, uu * 0.03)); }
  });
  blit(back, x, y);
  for (let i = 0; i < n; i++) {
    const a = i * 2.4 + 0.5, rx = x + Math.cos(a) * u * 0.8 * ((i % 3) / 3 + 0.35), ry = y - u * 0.2 + Math.sin(a) * u * 0.3, hop = Math.max(0, Math.sin(now / 200 + i * 1.7)) * u * 0.15;
    inked(g, i % 3 === 2 ? "#cdb59a" : "#f3efe6", lw * 0.8, (c) => c.ellipse(rx, ry - u * 0.15 - hop, u * 0.22, u * 0.15, 0, 0, TAU));
    inked(g, i % 3 === 2 ? "#cdb59a" : "#f3efe6", lw * 0.6, (c) => c.ellipse(rx + u * 0.12, ry - u * 0.38 - hop, u * 0.05, u * 0.14, 0.2, 0, TAU));
  }
  const front = cachedSprite("hutchf", 3.4, 2.2, 1.7, 1.6, (c, uu) => {   // 앞쪽 울타리 (토끼 앞에)
    const l = lineW(uu);
    for (let i = 0; i <= 10; i++) { const a = i * Math.PI / 10, px = Math.cos(a) * uu * 1.4, py = -uu * 0.2 + Math.sin(a) * uu * 0.52; inked(c, "#8a6237", l * 0.6, (p) => rrect(p, px - uu * 0.05, py - uu * 0.65, uu * 0.1, uu * 0.7, uu * 0.03)); }
    c.strokeStyle = "#6b4a2a"; c.lineWidth = uu * 0.07; c.beginPath(); c.ellipse(0, -uu * 0.62, uu * 1.4, uu * 0.52, 0, 0, Math.PI); c.stroke();
  });
  blit(front, x, y);
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 8) worldLabel(`토끼 우리 · ${fi["토끼"] || 0}마리` + ((fi["토끼"] || 0) && !(fi["먹이"] > 0) ? " · 배고프다!" : ""), x, y - u * 1.8, u, "#f3ead8");
}
function drawOndol(st, x, y, u, lw, g, now) {   // 구들: 집 곁 낮은 돌 아궁이와 흙 굴뚝. 데워지면 아궁이에 잉걸불, 굴뚝에 흰 연기
  const left = (st[5] || {})["데움"] || 0, on = left > 0;
  const s = cachedSprite("ondol", 3.2, 3.6, 1.6, 3.3, (c, uu) => {
    const l = lineW(uu);
    groundShadow(c, 0, 0, uu * 1.3, uu * 0.32);
    inked(c, "#9a9184", l, (p) => rrect(p, -uu * 1.25, -uu * 0.75, uu * 2.5, uu * 0.75, uu * 0.18));   // 돌로 쌓은 아궁이 둔덕
    c.strokeStyle = "rgba(60,55,50,0.4)"; c.lineWidth = Math.max(1, uu * 0.04);
    for (const xx of [-0.7, 0.05, 0.75]) { c.beginPath(); c.moveTo(xx * uu, -uu * 0.75); c.lineTo(xx * uu, -uu * 0.38); c.stroke(); }
    c.beginPath(); c.moveTo(-uu * 1.2, -uu * 0.38); c.lineTo(uu * 1.2, -uu * 0.38); c.stroke();
    c.fillStyle = "#2b2420"; c.beginPath(); c.moveTo(-uu * 0.45, 0); c.lineTo(-uu * 0.45, -uu * 0.3); c.arc(-uu * 0.05, -uu * 0.3, uu * 0.4, Math.PI, 0); c.lineTo(uu * 0.35, 0); c.closePath(); c.fill();   // 아궁이 입
    inked(c, "#a0714a", l, (p) => { p.moveTo(uu * 0.7, -uu * 0.7); p.lineTo(uu * 0.78, -uu * 3.0); p.lineTo(uu * 1.18, -uu * 3.0); p.lineTo(uu * 1.2, -uu * 0.7); p.closePath(); });   // 흙 굴뚝
    inked(c, "#8a5f3c", l * 0.8, (p) => rrect(p, uu * 0.66, -uu * 3.15, uu * 0.6, uu * 0.2, uu * 0.05));
  });
  blit(s, x, y);
  if (on) {
    const fl = 0.6 + Math.sin(now / 140) * 0.25;   // 잉걸불
    g.fillStyle = `rgba(255,140,50,${fl})`; g.beginPath(); g.ellipse(x - u * 0.05, y - u * 0.12, u * 0.3, u * 0.12, 0, 0, TAU); g.fill();
    g.fillStyle = `rgba(255,210,110,${fl * 0.8})`; g.beginPath(); g.ellipse(x - u * 0.05, y - u * 0.15, u * 0.15, u * 0.06, 0, 0, TAU); g.fill();
    for (let i = 0; i < 5; i++) { const t = (now / 2600 + i / 5) % 1; g.fillStyle = `rgba(240,240,235,${0.6 * (1 - t)})`; g.beginPath(); g.arc(x + u * 0.98 + Math.sin(t * 4 + i) * u * 0.25 + t * u * 0.6, y - u * 3.2 - t * u * 3.5, u * (0.22 + t * 0.5), 0, TAU); g.fill(); }
  }
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 8) worldLabel(on ? `구들 · 따끈 ${Math.ceil(left / 60)}분` : "구들 · 식음", x, y - u * 3.5, u, "#f3ead8");
}
function drawWell(st, x, y, u, lw, g, now) {   // 우물: 돌을 둥글게 쌓은 우물 둔덕, 나무 기둥 둘과 가로대에 두레박 줄. 물이 찰랑
  const s = cachedSprite("well", 3.4, 4.0, 1.7, 3.6, (c, uu) => {
    const l = lineW(uu);
    groundShadow(c, 0, 0, uu * 1.5, uu * 0.4);
    inked(c, "#8f8a80", l, (p) => { p.moveTo(-uu * 1.2, -uu * 0.9); p.lineTo(-uu * 1.2, 0); p.quadraticCurveTo(0, uu * 0.45, uu * 1.2, 0); p.lineTo(uu * 1.2, -uu * 0.9); p.closePath(); });
    c.strokeStyle = "rgba(60,55,50,0.45)"; c.lineWidth = Math.max(1, uu * 0.04);
    for (let r = 0; r < 2; r++) { const yy = -uu * (0.3 + r * 0.35); c.beginPath(); c.moveTo(-uu * 1.2, yy); c.quadraticCurveTo(0, yy + uu * 0.4, uu * 1.2, yy); c.stroke(); for (let k = -2; k <= 2; k++) { const xx = (k + (r % 2) * 0.5) * uu * 0.45; c.beginPath(); c.moveTo(xx, yy + uu * 0.2); c.lineTo(xx, yy + uu * 0.52); c.stroke(); } }
    inked(c, "#a29c90", l, (p) => p.ellipse(0, -uu * 0.9, uu * 1.2, uu * 0.38, 0, 0, TAU));   // 아가리 테
    c.fillStyle = "#2c3a44"; c.beginPath(); c.ellipse(0, -uu * 0.9, uu * 0.92, uu * 0.26, 0, 0, TAU); c.fill();   // 깊은 물
    for (const px of [-1.0, 1.0]) inked(c, "#7a5228", l, (p) => rrect(p, (px - 0.09) * uu, -uu * 3.1, uu * 0.18, uu * 2.3, uu * 0.05));   // 기둥
    inked(c, "#8a6237", l, (p) => rrect(p, -uu * 1.25, -uu * 3.25, uu * 2.5, uu * 0.22, uu * 0.06));   // 가로대
    c.strokeStyle = "#c8a86a"; c.lineWidth = Math.max(1, uu * 0.06); c.beginPath(); c.moveTo(uu * 0.1, -uu * 3.05); c.lineTo(uu * 0.1, -uu * 1.75); c.stroke();   // 두레박 줄
    inked(c, "#8a5532", l * 0.8, (p) => rrect(p, -uu * 0.12, -uu * 1.8, uu * 0.44, uu * 0.36, uu * 0.08));   // 두레박
  });
  blit(s, x, y);
  g.fillStyle = "rgba(220,240,255,0.55)"; g.beginPath(); g.ellipse(x - u * 0.3 + Math.sin(now / 700) * u * 0.15, y - u * 0.92, u * 0.28, u * 0.05, 0, 0, TAU); g.fill();   // 물빛
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 8) worldLabel("우물", x, y - u * 3.6, u, "#f3ead8");
}
function drawCarving(st, x, y, u, lw, g, now) {   // 새김 바위: 비스듬히 누운 너른 바위, 새긴 발명마다 쪼아 낸 작은 그림
  const carved = Object.keys(st[5] || {}).filter((k) => recipes[k] && recipes[k].invent);
  const s = cachedSprite("carving", 4.0, 2.8, 2.0, 2.5, (c, uu) => {
    const l = lineW(uu);
    groundShadow(c, 0, 0, uu * 1.9, uu * 0.4);
    inked(c, "#9b958a", l, (p) => { p.moveTo(-uu * 1.85, 0); p.lineTo(-uu * 1.6, -uu * 1.9); p.quadraticCurveTo(0, -uu * 2.35, uu * 1.6, -uu * 1.95); p.lineTo(uu * 1.85, 0); p.closePath(); });
    c.fillStyle = "rgba(255,250,235,0.18)"; c.beginPath(); c.moveTo(-uu * 1.5, -uu * 1.8); c.quadraticCurveTo(0, -uu * 2.2, uu * 1.5, -uu * 1.85); c.lineTo(uu * 1.4, -uu * 1.6); c.quadraticCurveTo(0, -uu * 1.95, -uu * 1.4, -uu * 1.55); c.fill();
    c.strokeStyle = "rgba(70,62,52,0.35)"; c.lineWidth = Math.max(1, uu * 0.04); c.beginPath(); c.moveTo(uu * 0.9, -uu * 0.2); c.lineTo(uu * 1.2, -uu * 0.9); c.stroke();
  });
  blit(s, x, y);
  // 그림: 사람·사슴·고래 대신 발명 모양을 붉은 흙으로 (작은 아이콘을 바위에)
  carved.slice(0, 8).forEach((k, i) => {
    const cx = x + (-1.2 + (i % 4) * 0.8) * u, cy = y - (1.45 - Math.floor(i / 4) * 0.7) * u;
    const ic = iconCanvas(k, 48), w = u * 0.62; g.save(); g.globalAlpha = 0.85; g.globalCompositeOperation = "multiply"; g.filter = "grayscale(1) sepia(1) saturate(5) hue-rotate(-28deg) brightness(0.85)"; g.drawImage(ic, cx - w / 2, cy - w / 2, w, w); g.restore();   // 붉은 흙을 바른 듯 바위에 스민다
  });
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 8) worldLabel(carved.length ? `새김 바위 · ${carved.length}가지` : "새김 바위", x, y - u * 2.8, u, "#f3ead8");
}
function drawBeacon(st, x, y, u, lw, g, now) {   // 봉화대: 바위 언덕에 돌을 둥글게 쌓은 굴뚝. 타면 낮엔 흰 연기 기둥, 밤엔 불꽃
  const fi = st[5] || {}, on = (fi["타는"] || 0) > 0, night = ((S.snaps[S.snaps.length - 1] || {}).dark || 0) > 0.45;
  const s = cachedSprite("beacon", 3.2, 4.2, 1.6, 3.9, (c, uu) => {
    const l = lineW(uu);
    groundShadow(c, 0, 0, uu * 1.4, uu * 0.36);
    inked(c, "#8f8a80", l, (p) => { p.moveTo(-uu * 1.25, 0); p.lineTo(-uu * 0.8, -uu * 3.2); p.lineTo(uu * 0.8, -uu * 3.2); p.lineTo(uu * 1.25, 0); p.closePath(); });
    c.strokeStyle = "rgba(60,55,50,0.45)"; c.lineWidth = Math.max(1, uu * 0.04);
    for (let r = 0; r < 6; r++) { const yy = -uu * (0.5 + r * 0.5), half = uu * (1.2 - r * 0.075); c.beginPath(); c.moveTo(-half, yy); c.lineTo(half, yy); c.stroke(); for (let k = -2; k <= 2; k++) { const xx = (k + (r % 2) * 0.5) * half * 0.4; c.beginPath(); c.moveTo(xx, yy); c.lineTo(xx, yy + uu * 0.5); c.stroke(); } }
    inked(c, "#3a332c", l * 0.8, (p) => p.ellipse(0, -uu * 3.2, uu * 0.8, uu * 0.22, 0, 0, TAU));   // 아궁이 입
    c.fillStyle = "#2b2420"; c.beginPath(); c.arc(0, -uu * 0.45, uu * 0.3, Math.PI, 0); c.fill();   // 아래 불 넣는 구멍
  });
  blit(s, x, y);
  if (on) {
    const top = y - u * 3.25;
    if (night) {   // 불꽃
      for (let i = 0; i < 3; i++) { const fl = Math.sin(now / (110 + i * 30) + i) * u * 0.12; inked(g, i === 1 ? "#ffd166" : "#ff8a3d", lw * 0.6, (c) => { c.moveTo(-u * (0.55 - i * 0.15), top); c.quadraticCurveTo(-u * 0.2 + fl, top - u * (1.4 - i * 0.3), fl, top - u * (2.0 - i * 0.4)); c.quadraticCurveTo(u * 0.2 + fl, top - u * (1.3 - i * 0.3), u * (0.55 - i * 0.15), top); c.closePath(); }); }
    } else {   // 흰 연기 기둥: 멀리서도 보이게 높이 오른다
      for (let i = 0; i < 9; i++) { const t = (now / 2200 + i / 9) % 1, r = u * (0.4 + t * 1.0), sx = x + Math.sin(t * 5 + i) * u * 0.3 + t * u * 0.8; g.fillStyle = `rgba(245,245,240,${0.75 * (1 - t)})`; g.beginPath(); g.arc(sx, top - u * 0.3 - t * u * 9, r, 0, TAU); g.fill(); }
    }
  }
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 9) worldLabel(on ? `봉화 · ${Math.ceil(fi["타는"])}초` : "봉화대", x, y - u * 4.4, u, "#f3ead8");
}
function drawSsireum(st, x, y, u, lw, g, now) {   // 씨름판: 마른풀을 두껍게 깐 둥근 모래판, 둘레엔 둥근 돌을 손으로 놓은 듯 띄엄띄엄
  const s = cachedSprite("ssireum", 5.2, 3.0, 2.6, 1.5, (c, uu) => {
    const l = lineW(uu), R = uu * 2.3, r = uu * 1.15;
    c.fillStyle = "rgba(40,24,10,0.18)"; c.beginPath(); c.ellipse(uu * 0.08, uu * 0.1, R * 1.04, r * 1.04, 0, 0, TAU); c.fill();
    c.fillStyle = "#e2c98f"; c.beginPath();
    for (let i = 0; i <= 28; i++) { const a = (i / 28) * TAU, k = 1 + 0.035 * Math.sin(a * 6) + 0.02 * Math.sin(a * 11); const px = Math.cos(a) * R * k, py = Math.sin(a) * r * k; i ? c.lineTo(px, py) : c.moveTo(px, py); }
    c.closePath(); c.fill(); c.strokeStyle = THEME.ink; c.globalAlpha = 0.45; c.lineWidth = l * 0.8; c.stroke(); c.globalAlpha = 1;
    c.fillStyle = "#efdcaa"; c.beginPath(); c.ellipse(-uu * 0.3, -uu * 0.2, R * 0.55, r * 0.45, 0, 0, TAU); c.fill();   // 밟혀 반들거리는 가운데
    c.strokeStyle = "rgba(150,110,50,0.55)"; c.lineWidth = Math.max(1, uu * 0.04); c.lineCap = "round"; c.beginPath();   // 깔아 둔 마른풀 결
    for (let k = 0; k < 16; k++) { const px = Math.sin(k * 2.7) * R * 0.75, py = Math.cos(k * 1.9) * r * 0.7; c.moveTo(px - uu * 0.18, py); c.lineTo(px + uu * 0.18, py - uu * 0.04); }
    c.stroke();
    for (let i = 0; i < 18; i++) { const a = (i / 18) * TAU + 0.1, px = Math.cos(a) * R * 1.02, py = Math.sin(a) * r * 1.02, rr = uu * (0.17 + 0.05 * Math.sin(i * 3.1)); inked(c, i % 3 ? THEME.stone : THEME.stoneTop, l * 0.6, (p) => p.ellipse(px, py, rr * 1.2, rr * 0.8, 0, 0, TAU)); }
  });
  blit(s, x, y);
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 9) worldLabel("씨름판", x, y - u * 1.6, u, "#f3ead8");
}
function drawPungcha(st, x, y, u, lw, g, now) {   // 315장 풍차: 돌 받침 위 나무 기둥, 삼베를 씌운 날개 넷. 바람 부는 날엔 날개가 돈다
  const fi = st[5] || {}, busy = (fi["곡식"] || 0) > 0, windy = !!(S.wx && ["cloudy", "rain", "storm", "snow"].includes(S.wx.w));
  const base = cachedSprite("pungcha", 3.0, 5.6, 1.5, 5.2, (c, uu) => {
    const l = lineW(uu);
    groundShadow(c, 0, 0, uu * 1.1, uu * 0.3);
    inked(c, "#8f8a80", l, (p) => p.ellipse(0, -uu * 0.12, uu * 0.95, uu * 0.3, 0, 0, TAU));   // 돌 받침
    inked(c, "#8a6237", l, (p) => { p.moveTo(-uu * 0.32, -uu * 0.2); p.lineTo(-uu * 0.15, -uu * 4.0); p.lineTo(uu * 0.15, -uu * 4.0); p.lineTo(uu * 0.32, -uu * 0.2); p.closePath(); });   // 기둥
    c.strokeStyle = "rgba(60,35,15,0.35)"; c.lineWidth = uu * 0.04; for (const k of [1.0, 2.0, 3.0]) { c.beginPath(); c.moveTo(-uu * (0.3 - k * 0.045), -uu * k); c.lineTo(uu * (0.3 - k * 0.045), -uu * k); c.stroke(); }
    inked(c, "#c9b48a", l * 0.7, (p) => rrect(p, -uu * 0.35, -uu * 0.55, uu * 0.7, uu * 0.38, uu * 0.06));   // 확
  });
  blit(base, x, y);
  const hx = x, hy = y - u * 4.0, a = (windy ? now / (S.wx && S.wx.w === "storm" ? 260 : 520) : 0.35);
  for (let i = 0; i < 4; i++) {
    const t = a + i * Math.PI / 2, cx = Math.cos(t), cy = Math.sin(t) * 0.85;
    g.strokeStyle = THEME.ink; g.lineWidth = u * 0.1; g.lineCap = "round"; g.beginPath(); g.moveTo(hx, hy); g.lineTo(hx + cx * u * 2.1, hy + cy * u * 2.1); g.stroke();
    g.strokeStyle = "#7a5228"; g.lineWidth = u * 0.05; g.stroke();
    const px = -Math.sin(t), py = Math.cos(t) * 0.85;
    inked(g, i % 2 ? "#efe2c2" : "#d6c193", lw * 0.7, (c) => { c.moveTo(hx + cx * u * 0.35, hy + cy * u * 0.35); c.lineTo(hx + cx * u * 2.05, hy + cy * u * 2.05); c.lineTo(hx + cx * u * 2.05 + px * u * 0.55, hy + cy * u * 2.05 + py * u * 0.55); c.lineTo(hx + cx * u * 0.35 + px * u * 0.4, hy + cy * u * 0.35 + py * u * 0.4); c.closePath(); });
  }
  blob(g, hx, hy, u * 0.17, u * 0.17, "#5a3e22", lw);
  if (fi["가루"]) { g.fillStyle = "#f3ecd8"; g.beginPath(); g.ellipse(x + u * 0.6, y - u * 0.2, u * 0.3, u * 0.09, 0, 0, TAU); g.fill(); }
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 9) worldLabel(fi["가루"] ? `풍차 · 가루 ${fi["가루"]}되!` : busy ? (windy ? `풍차 · 찧는 중 ${fi["곡식"]}되` : "풍차 · 바람을 기다린다") : "풍차", x, y - u * 6.4, u, "#f3ead8");
}
function drawDynamo(st, x, y, u, lw, g, now) {   // 333장 물레 발전기: 강가 둑의 작은 물레(돈다)와 구리 줄 감은 통, 위로 늘인 구리 줄. 전지가 차면 통 위에 노란 불꽃
  const fi = st[5] || {}, n = fi["전지"] || 0, run = !(S.wx && S.wx.season === "겨울"), rot = run ? now / 400 : 0;
  g.fillStyle = "rgba(40,30,20,0.16)"; g.beginPath(); g.ellipse(x, y + u * 0.1, u * 1.2, u * 0.3, 0, 0, TAU); g.fill();
  const wx = x - u * 0.55, wy = y - u * 0.75, wr = u * 0.7;
  g.strokeStyle = THEME.ink; g.lineWidth = lw * 1.4; g.fillStyle = "#8a5a2e"; g.beginPath(); g.arc(wx, wy, wr, 0, TAU); g.stroke();
  g.strokeStyle = "#a8743e"; g.lineWidth = lw * 0.9; g.beginPath(); g.arc(wx, wy, wr, 0, TAU); g.stroke();
  for (let k = 0; k < 6; k++) { const a = rot + k * Math.PI / 3, ex = wx + Math.cos(a) * wr, ey = wy + Math.sin(a) * wr; g.strokeStyle = "#6b4a2a"; g.lineWidth = lw * 0.8; g.beginPath(); g.moveTo(wx, wy); g.lineTo(ex, ey); g.stroke(); inked(g, "#9a6a36", lw * 0.6, (c) => c.rect(ex - u * 0.08, ey - u * 0.08, u * 0.16, u * 0.16)); }
  inked(g, "#5a3a1c", lw * 0.6, (c) => c.arc(wx, wy, u * 0.1, 0, TAU));
  g.strokeStyle = "#4a3020"; g.lineWidth = lw; g.beginPath(); g.moveTo(wx, wy); g.lineTo(x + u * 0.35, y - u * 0.75); g.stroke();   // 굴대
  inked(g, "#c87a3e", lw, (c) => c.rect(x + u * 0.1, y - u * 1.05, u * 0.6, u * 0.6));   // 구리 줄 감은 통
  g.strokeStyle = "rgba(120,60,20,0.7)"; g.lineWidth = Math.max(1, lw * 0.4); g.beginPath(); for (let i = 1; i < 6; i++) { const yy = y - u * 1.05 + i * u * 0.1; g.moveTo(x + u * 0.1, yy); g.lineTo(x + u * 0.7, yy); } g.stroke();
  g.strokeStyle = "#c87a3e"; g.lineWidth = Math.max(1, lw * 0.5); g.beginPath(); g.moveTo(x + u * 0.6, y - u * 1.05); g.quadraticCurveTo(x + u * 1.0, y - u * 1.9, x + u * 1.3, y - u * 1.6); g.stroke();   // 늘인 구리 줄
  if (n > 0 && Math.sin(now / 160) > 0.2) { g.strokeStyle = "#fff27a"; g.lineWidth = Math.max(1, lw * 0.6); g.beginPath(); g.moveTo(x + u * 0.4, y - u * 1.1); g.lineTo(x + u * 0.48, y - u * 1.3); g.lineTo(x + u * 0.36, y - u * 1.32); g.lineTo(x + u * 0.46, y - u * 1.5); g.stroke(); }
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 8) worldLabel(run ? `물레 발전기 · 전지 ${n}` : "물레 발전기 · 강이 얼어 멈췄다", x, y - u * 2.0, u, "#f3ead8");
}
function drawMailbox(st, x, y, u, lw, g, now) {   // 330장 우체통: 나무 기둥 위 지붕 달린 빨간 통, 앞에 편지 구멍. 편지가 들었으면 흰 귀퉁이가 삐죽
  const fi = st[5] || {}, n = fi["편지"] || 0;
  const frame = cachedSprite("mailbox", 1.6, 2.6, 0.8, 2.4, (c, uu) => {
    const l = lineW(uu);
    groundShadow(c, 0, 0, uu * 0.45, uu * 0.15);
    inked(c, "#6b4a2a", l, (p) => p.rect(-uu * 0.07, -uu * 1.2, uu * 0.14, uu * 1.2));
    inked(c, "#c8452f", l, (p) => p.rect(-uu * 0.42, -uu * 2.0, uu * 0.84, uu * 0.85));
    c.fillStyle = "rgba(255,255,255,0.18)"; c.fillRect(-uu * 0.36, -uu * 1.95, uu * 0.12, uu * 0.72);
    inked(c, "#8a2e22", l, (p) => { p.moveTo(-uu * 0.52, -uu * 1.98); p.lineTo(0, -uu * 2.3); p.lineTo(uu * 0.52, -uu * 1.98); p.closePath(); });
    inked(c, "#2c1c14", l * 0.6, (p) => p.rect(-uu * 0.26, -uu * 1.72, uu * 0.52, uu * 0.08));   // 편지 구멍
    c.strokeStyle = "#f3ead8"; c.lineWidth = l * 0.6; c.beginPath(); c.moveTo(-uu * 0.18, -uu * 1.45); c.lineTo(uu * 0.18, -uu * 1.45); c.moveTo(-uu * 0.12, -uu * 1.35); c.lineTo(uu * 0.12, -uu * 1.35); c.stroke();
  });
  blit(frame, x, y);
  if (n > 0) { g.fillStyle = "#f6f0e0"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.5; g.save(); g.translate(x + u * 0.05, y - u * 1.72); g.rotate(-0.15 + Math.sin(now / 500) * 0.04); g.fillRect(-u * 0.16, -u * 0.18, u * 0.32, u * 0.2); g.strokeRect(-u * 0.16, -u * 0.18, u * 0.32, u * 0.2); g.restore(); }
  const mine = S.me && (S.me.mailIn || 0) > 0;
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 8) worldLabel(mine ? `우체통 · 내 편지 ${S.me.mailIn}통` : "우체통", x, y - u * 2.5, u, "#f3ead8");
}
function drawJeongi(st, x, y, u, lw, g, now) {   // 327장 전기 울타리: 말뚝 셋, 머리에 마른 나무 토막, 쇠줄 두 겹. 전기가 흐르면 줄이 파르르 떨고 가끔 불꽃이 튄다
  const fi = st[5] || {}, on = (fi["전기"] || 0) > 0;
  g.fillStyle = "rgba(40,30,20,0.16)"; g.beginPath(); g.ellipse(x, y + u * 0.1, u * 1.7, u * 0.3, 0, 0, TAU); g.fill();
  const frame = cachedSprite("jeongi", 3.8, 1.9, 1.9, 1.7, (c, uu) => {
    const l = lineW(uu);
    for (const s of [-1, 0, 1]) { inked(c, "#6b4a2a", l, (p) => p.rect(s * 1.5 * uu - 0.07 * uu, -1.35 * uu, 0.14 * uu, 1.4 * uu)); inked(c, "#c9b48a", l * 0.7, (p) => p.rect(s * 1.5 * uu - 0.1 * uu, -1.5 * uu, 0.2 * uu, 0.18 * uu)); }   // 말뚝·나무 토막
    inked(c, "#c87a3e", l * 0.8, (p) => p.rect(-1.5 * uu - 0.32 * uu, -0.5 * uu, 0.22 * uu, 0.3 * uu));   // 구리 단자
  });
  blit(frame, x, y);
  const amp = on ? Math.sin(now / 35 + st[0]) * 0.02 * u : 0;
  g.lineWidth = Math.max(1, lw * 0.6);
  for (const yy of [1.15, 0.6]) { g.strokeStyle = on ? "#c8d2da" : "#8d949a"; g.beginPath(); g.moveTo(x - 1.5 * u, y - yy * u); g.quadraticCurveTo(x - 0.75 * u, y - yy * u + 0.06 * u + amp, x, y - yy * u); g.quadraticCurveTo(x + 0.75 * u, y - yy * u + 0.06 * u - amp, x + 1.5 * u, y - yy * u); g.stroke(); }
  if (on && (now / 90 + hash(st[0], 3) * 40) % 40 < 1.5) { const sx = x + (hash(st[0], Math.floor(now / 3600)) - 0.5) * 2.4 * u, sy = y - 1.15 * u; g.strokeStyle = "#fff27a"; g.lineWidth = Math.max(1, lw * 0.6); g.beginPath(); g.moveTo(sx, sy); g.lineTo(sx + 0.1 * u, sy - 0.18 * u); g.lineTo(sx - 0.04 * u, sy - 0.22 * u); g.lineTo(sx + 0.08 * u, sy - 0.4 * u); g.stroke(); }   // 파직
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 8) worldLabel(on ? `전기 울타리 · ${Math.round((fi["전기"] || 0) / 60)}분${fi["찌릿"] ? ` · ${fi["찌릿"]}번 쫓음` : ""}` : "전기 울타리 · 전지를 잇자", x, y - u * 1.9, u, "#f3ead8");
}
function drawYeongsa(st, x, y, u, lw, g, now) {   // 350장 영사기: 쇠 상자에 필름 바퀴 둘, 앞 렌즈. 6m 앞 삼베 막. 틀면 빛줄기와 막에 떠나온 세상의 그림이 흐른다
  const fi = st[5] || {}, on = !!fi["상영"];
  const base = cachedSprite("yeongsa350", 9.0, 5.0, 1.5, 4.4, (c, uu) => {
    const l = lineW(uu);
    groundShadow(c, 0, 0, uu * 0.7, uu * 0.2);
    for (const lx of [-0.45, 0.45]) inked(c, "#6e4a26", l * 0.7, (p) => { p.moveTo(lx * uu, 0); p.lineTo(lx * uu * 0.4, -uu * 0.8); p.lineTo(lx * uu * 0.4 + uu * 0.05, -uu * 0.8); p.lineTo(lx * uu + uu * 0.05, 0); p.closePath(); });   // 다리
    inked(c, "#5f6b70", l, (p) => p.rect(-uu * 0.55, -uu * 1.35, uu * 1.0, uu * 0.6));
    for (const rx of [-0.3, 0.2]) { inked(c, "#3a2a20", l * 0.8, (p) => p.arc(rx * uu, -uu * 1.62, uu * 0.27, 0, TAU)); inked(c, "#8a8580", l * 0.5, (p) => p.arc(rx * uu, -uu * 1.62, uu * 0.07, 0, TAU)); }
    inked(c, "#9aa4a8", l, (p) => p.rect(uu * 0.45, -uu * 1.2, uu * 0.25, uu * 0.3));
    inked(c, "#bfe6f2", l * 0.6, (p) => p.ellipse(uu * 0.72, -uu * 1.05, uu * 0.06, uu * 0.13, 0, 0, TAU));
    for (const px of [4.0, 7.0]) inked(c, "#6e4a26", l, (p) => p.rect(uu * px - uu * 0.07, -uu * 4.0, uu * 0.14, uu * 4.0));   // 막 기둥
    inked(c, "#efe7d2", l, (p) => p.rect(uu * 4.05, -uu * 3.85, uu * 2.9, uu * 2.0));   // 삼베 막
    c.strokeStyle = "rgba(150,130,100,0.35)"; c.lineWidth = l * 0.4; for (let i = 1; i < 6; i++) { c.beginPath(); c.moveTo(uu * 4.05, -uu * (3.85 - i * 0.33)); c.lineTo(uu * 6.95, -uu * (3.85 - i * 0.33)); c.stroke(); }
  });
  blit(base, x, y);
  if (!on) { if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 8) worldLabel("영사기 · 밤에 틀자", x, y - u * 2.3, u, "#f3ead8"); return; }
  const L = x + u * 4.05, T = y - u * 3.85, Wd = u * 2.9, Hd = u * 2.0, reel = (fi["필름"] || 0) % 6, fl = 0.85 + Math.sin(now / 70) * 0.08;
  g.save(); g.globalAlpha = 0.18 * fl; g.fillStyle = "#fff5c8"; g.beginPath(); g.moveTo(x + u * 0.72, y - u * 1.05); g.lineTo(L, T); g.lineTo(L, T + Hd); g.closePath(); g.fill(); g.restore();
  g.save(); g.beginPath(); g.rect(L, T, Wd, Hd); g.clip(); g.globalAlpha = fl;
  g.fillStyle = ["#7aa0c8", "#6c7a8a", "#f0c6d8", "#1c2440", "#e8c890", "#f6e2c0"][reel]; g.fillRect(L, T, Wd, Hd);
  const ph = (now / 2600) % 1;
  g.fillStyle = "rgba(40,30,30,0.85)";
  if (reel === 0) { const tx = L - Wd + ph * Wd * 2; g.fillRect(tx, T + Hd * 0.45, Wd * 0.9, Hd * 0.3); g.fillStyle = "#ffe9a0"; for (let i = 0; i < 6; i++) g.fillRect(tx + Wd * (0.05 + i * 0.14), T + Hd * 0.5, Wd * 0.08, Hd * 0.1); g.fillStyle = "#3aa055"; g.fillRect(tx, T + Hd * 0.66, Wd * 0.9, Hd * 0.03); }   // 2호선
  else if (reel === 1) { for (let i = 0; i < 7; i++) { const h = Hd * (0.35 + ((i * 37) % 5) * 0.1); g.fillRect(L + i * Wd * 0.15, T + Hd - h, Wd * 0.12, h); } g.strokeStyle = "rgba(220,230,255,0.6)"; g.lineWidth = 1; for (let i = 0; i < 14; i++) { const rx = L + ((i * 53 + now / 8) % Wd), ry = T + ((i * 29 + now / 4) % Hd); g.beginPath(); g.moveTo(rx, ry); g.lineTo(rx - 2, ry + 6); g.stroke(); } }   // 비 오는 빌딩 숲
  else if (reel === 2) { const cx = L + Wd / 2, cy = T + Hd * 0.55; g.fillRect(cx - Wd * 0.3, cy - Hd * 0.35, Wd * 0.6, Hd * 0.08); for (let i = 0; i < 4; i++) { const a = now / 500 + i * 1.57, hx = cx + Math.cos(a) * Wd * 0.25; g.fillRect(hx - 3, cy - Hd * 0.27, 2, Hd * 0.35 + Math.sin(a * 2) * 3); g.beginPath(); g.ellipse(hx, cy + Hd * 0.1 + Math.sin(a * 2) * 3, Wd * 0.05, Hd * 0.06, 0, 0, TAU); g.fill(); } }   // 회전목마
  else if (reel === 3) { for (let i = 0; i < 3; i++) { const k = (ph * 3 + i / 3) % 1, fx = L + Wd * (0.25 + i * 0.25), fy = T + Hd * 0.35; g.strokeStyle = ["#ff7a6a", "#ffe27a", "#9ad8ff"][i]; g.lineWidth = 1.5; for (let j = 0; j < 10; j++) { const a = j * 0.628; g.beginPath(); g.moveTo(fx + Math.cos(a) * k * Wd * 0.04, fy + Math.sin(a) * k * Wd * 0.04); g.lineTo(fx + Math.cos(a) * k * Wd * 0.12, fy + Math.sin(a) * k * Wd * 0.12); g.stroke(); } } g.fillStyle = "rgba(10,15,30,0.9)"; g.fillRect(L, T + Hd * 0.82, Wd, Hd * 0.18); }   // 한강 불꽃
  else if (reel === 4) { g.fillStyle = "#555"; g.fillRect(L, T + Hd * 0.55, Wd, Hd * 0.3); for (let i = 0; i < 6; i++) { g.fillStyle = ["#d04040", "#4060c0", "#e0e0e0"][i % 3]; g.fillRect(L + ((i * Wd * 0.18 + ph * Wd * 0.2) % Wd), T + Hd * (0.6 + (i % 2) * 0.12), Wd * 0.1, Hd * 0.08); } }   // 귀성길
  else { g.fillStyle = "#e05030"; g.beginPath(); g.ellipse(L + Wd / 2, T + Hd * 0.62, Wd * 0.25, Hd * 0.16, 0, 0, TAU); g.fill(); g.fillStyle = "#f6f0e0"; for (let i = 0; i < 5; i++) g.fillRect(L + Wd * (0.36 + i * 0.06), T + Hd * 0.55, Wd * 0.03, Hd * 0.12); g.strokeStyle = "rgba(255,255,255,0.6)"; for (let i = 0; i < 3; i++) { g.beginPath(); g.moveTo(L + Wd * (0.42 + i * 0.08), T + Hd * 0.45); g.quadraticCurveTo(L + Wd * (0.46 + i * 0.08), T + Hd * (0.3 - ph * 0.1), L + Wd * (0.42 + i * 0.08), T + Hd * 0.15); g.stroke(); } }   // 떡볶이
  g.restore();
}
function drawBapsot(st, x, y, u, lw, g, now) {   // 347장 전기밥솥: 돌 받침 위 둥근 쇠 겉솥, 뚜껑 손잡이, 빨간 불. 전기가 들면 김이 오른다
  const fi = st[5] || {}, bl = S.balance || {}, on = cookerLiveC(st);
  const base = cachedSprite("bapsot347", 2.6, 2.6, 1.3, 2.3, (c, uu) => {
    const l = lineW(uu);
    groundShadow(c, 0, 0, uu * 0.8, uu * 0.22);
    inked(c, "#8a8580", l, (p) => p.rect(-uu * 0.75, -uu * 0.35, uu * 1.5, uu * 0.33));   // 돌 받침
    inked(c, "#e8e2d4", l, (p) => p.ellipse(0, -uu * 0.9, uu * 0.7, uu * 0.6, 0, 0, TAU));   // 겉솥
    inked(c, "#aeb6ba", l, (p) => p.ellipse(0, -uu * 1.35, uu * 0.6, uu * 0.24, 0, 0, TAU));   // 뚜껑
    inked(c, "#6e4a26", l * 0.8, (p) => p.rect(-uu * 0.14, -uu * 1.68, uu * 0.28, uu * 0.16));
    c.strokeStyle = "#b8743a"; c.lineWidth = l * 0.8; c.beginPath(); c.moveTo(uu * 0.65, -uu * 0.7); c.quadraticCurveTo(uu * 1.1, -uu * 0.5, uu * 1.0, -uu * 0.1); c.stroke();   // 구리 줄
  });
  blit(base, x, y);
  g.fillStyle = on ? "#ff5a40" : "#6a4a40"; g.beginPath(); g.arc(x + u * 0.32, y - u * 0.75, u * 0.07, 0, TAU); g.fill();
  if (on) { g.fillStyle = "rgba(255,255,255,0.45)"; for (let i = 0; i < 3; i++) { const ph = (now / 1600 + i / 3 + hash(st[0], 2)) % 1; g.beginPath(); g.arc(x + Math.sin(ph * 6 + i) * u * 0.15, y - u * (1.7 + ph * 1.2), u * (0.1 + ph * 0.18), 0, TAU); g.fill(); } }
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 6) worldLabel(on ? `전기밥솥 · ${fi["전기"] ? `${Math.floor(fi["전기"] / (bl["cook.cost"] ?? 120))}번` : "전봇대 전기"} · 불 없이 밥을 짓는다` : "전기밥솥 · 전기를 잇자", x, y - u * 2.2, u, "#f3ead8");
}
function coopLitC(st) { const r = (S.balance || {})["clamp.range"] ?? 7; return gridNearC(st[2], st[3]) || S.structs.some((o) => o[1] === "전등" && ((o[5] || {})["불"] || 0) > 0 && dist(o[2], o[3], st[2], st[3]) <= r); }   // 닭장 전등 (351장)
function gridNearC(x, y) { const wire = (S.balance || {})["dyn.wire"] ?? 12; return S.structs.some((o) => ((o[1] === "전봇대" && (o[5] || {})["전기"]) || o[1] === "물레 발전기" || ((o[1] === "바람 발전기" || o[1] === "증기기관") && (o[5] || {})["돈다"])) && dist(o[2], o[3], x, y) <= wire); }   // 서버 grid_near 어림 (343장 전봇대)
function cookerLiveC(st) { return ((st[5] || {})["전기"] || 0) >= ((S.balance || {})["cook.cost"] ?? 120) || gridNearC(st[2], st[3]); }
function drawRailLine(rl, toX, toY, u, left, top, vw, vh) {   // 400장 철길: 정거장 둘 사이 침목과 쇠 철길 두 줄 (화면 안 몫만)
  const g = ctx, [ax, ay, bx, by] = rl, L = Math.hypot(bx - ax, by - ay) || 1, ux = (bx - ax) / L, uy = (by - ay) / L, nx = -uy, ny = ux;
  let t0 = 0, t1 = L;   // 화면 상자에 잘라 넣기
  const cx = left + vw / 2, cy = top + vh / 2, along = (cx - ax) * ux + (cy - ay) * uy, half = Math.hypot(vw, vh) * 0.6;
  t0 = Math.max(0, along - half); t1 = Math.min(L, along + half);
  if (t1 <= t0) return;
  g.fillStyle = "#6b4a2a";
  for (let t = Math.ceil(t0 / 0.9) * 0.9; t <= t1; t += 0.9) {
    const px = ax + ux * t, py = ay + uy * t;
    g.beginPath(); g.moveTo(toX(px + nx * 0.55 - ux * 0.12), toY(py + ny * 0.55 - uy * 0.12)); g.lineTo(toX(px + nx * 0.55 + ux * 0.12), toY(py + ny * 0.55 + uy * 0.12)); g.lineTo(toX(px - nx * 0.55 + ux * 0.12), toY(py - ny * 0.55 + uy * 0.12)); g.lineTo(toX(px - nx * 0.55 - ux * 0.12), toY(py - ny * 0.55 - uy * 0.12)); g.closePath(); g.fill();
  }
  g.strokeStyle = "#70777f"; g.lineWidth = Math.max(1.5, u * 0.09); g.lineCap = "butt";
  for (const s of [-0.36, 0.36]) { g.beginPath(); g.moveTo(toX(ax + ux * t0 + nx * s), toY(ay + uy * t0 + ny * s)); g.lineTo(toX(ax + ux * t1 + nx * s), toY(ay + uy * t1 + ny * s)); g.stroke(); }
}

function drawJjimjil(st, x, y, u, lw, g, now) {   // 413장 찜질방: 진흙을 두껍게 바른 둥근 황토 가마방, 아치 문, 옆 아궁이와 굴뚝. 데워지면 김이 오른다
  const base = cachedSprite("jjimjil413", 5.0, 4.2, 2.5, 3.9, (c, uu) => {
    const l = lineW(uu);
    groundShadow(c, 0, 0, uu * 2.2, uu * 0.5);
    inked(c, "#c98e5a", l, (p) => { p.moveTo(-uu * 2.0, 0); p.quadraticCurveTo(-uu * 2.1, -uu * 2.9, 0, -uu * 3.0); p.quadraticCurveTo(uu * 2.1, -uu * 2.9, uu * 2.0, 0); p.closePath(); });   // 황토 돔
    c.strokeStyle = "rgba(120,70,40,0.35)"; c.lineWidth = l * 0.5; c.beginPath(); for (const k of [0.8, 1.6, 2.3]) { c.moveTo(-uu * (2.0 - k * 0.25), -uu * k); c.quadraticCurveTo(0, -uu * (k + 0.25), uu * (2.0 - k * 0.25), -uu * k); } c.stroke();
    c.fillStyle = "rgba(255,240,210,0.25)"; c.beginPath(); c.ellipse(-uu * 0.9, -uu * 2.1, uu * 0.5, uu * 0.3, -0.5, 0, TAU); c.fill();
    inked(c, "#4a2a18", l, (p) => { p.moveTo(-uu * 0.5, 0); p.lineTo(-uu * 0.5, -uu * 1.1); p.quadraticCurveTo(0, -uu * 1.6, uu * 0.5, -uu * 1.1); p.lineTo(uu * 0.5, 0); p.closePath(); });   // 아치 문
    inked(c, "#e8d8b0", l * 0.6, (p) => p.rect(-uu * 0.45, -uu * 0.95, uu * 0.9, uu * 0.18));   // 문 가림천
    inked(c, "#8a8478", l, (p) => p.rect(uu * 1.25, -uu * 3.0, uu * 0.42, uu * 1.4));   // 굴뚝
    inked(c, "#7a7268", l, (p) => { p.moveTo(uu * 1.4, 0); p.lineTo(uu * 1.4, -uu * 0.55); p.quadraticCurveTo(uu * 1.75, -uu * 0.8, uu * 2.1, -uu * 0.55); p.lineTo(uu * 2.1, 0); p.closePath(); });   // 아궁이
    c.fillStyle = "#2a1a10"; c.beginPath(); c.arc(uu * 1.75, -uu * 0.2, uu * 0.18, Math.PI, 0); c.fill();
  });
  blit(base, x, y);
  const heat = (st[5] || {})["열"] || 0;
  if (heat > 0) {
    g.fillStyle = "rgba(255,140,60,0.9)"; g.beginPath(); g.arc(x + u * 1.75, y - u * 0.25, u * 0.13 * (1 + Math.sin(now / 90) * 0.2), 0, TAU); g.fill();   // 아궁이 불씨
    for (let k = 0; k < 4; k++) { const t = ((now / 1600 + k / 4 + st[0] * 0.13) % 1); g.fillStyle = `rgba(245,245,245,${0.55 * (1 - t)})`; g.beginPath(); g.arc(x + u * 1.46 + Math.sin(t * 6 + k) * u * 0.25, y - u * 3.1 - t * u * 1.8, u * (0.18 + t * 0.35), 0, TAU); g.fill(); }   // 김
  }
}
function drawSaejip(st, x, y, u, lw, g, now) {   // 480장 새집: 장대 위 나무 상자·뾰족 지붕·동그란 구멍. 새가 살면 구멍에서 박새가 고개를 내밀고, 새끼가 있으면 노란 부리, 어미가 들락날락
  const b = ((S.wx && S.wx.bhs) || []).find((v) => v[0] === st[0]) || [0, 0, 0, 0, 0], live = b[1], eggs = b[2], kids = b[3], H = u * 2.1, bw = u * 0.62, bh = u * 0.62, bx = x, by = y - H;
  g.fillStyle = "rgba(40,30,20,0.2)"; g.beginPath(); g.ellipse(x, y, u * 0.35, u * 0.1, 0, 0, TAU); g.fill();
  inked(g, "#7a5634", lw, (c) => { c.rect(x - u * 0.06, by + bh * 0.4, u * 0.12, H - bh * 0.4); });   // 장대
  inked(g, "#b9854f", lw, (c) => { c.rect(bx - bw / 2, by - bh / 2, bw, bh); });   // 상자
  g.strokeStyle = "rgba(90,55,25,0.5)"; g.lineWidth = lw * 0.6; for (let i = 1; i < 3; i++) { g.beginPath(); g.moveTo(bx - bw / 2, by - bh / 2 + i * bh / 3); g.lineTo(bx + bw / 2, by - bh / 2 + i * bh / 3); g.stroke(); }
  inked(g, "#8a5a32", lw, (c) => { c.moveTo(bx - bw * 0.72, by - bh * 0.42); c.lineTo(bx, by - bh * 1.12); c.lineTo(bx + bw * 0.72, by - bh * 0.42); c.closePath(); });   // 지붕
  g.fillStyle = "#24170e"; g.beginPath(); g.arc(bx, by - bh * 0.05, bw * 0.17, 0, TAU); g.fill();   // 구멍
  inked(g, "#7a5634", lw * 0.8, (c) => { c.rect(bx - u * 0.025, by + bh * 0.18, u * 0.05, u * 0.16); });   // 횃대
  if (!live) return;
  const peek = (Math.sin(now / 1300 + st[0]) + 1) / 2;
  if (kids) { for (let k = 0; k < Math.min(3, kids); k++) { const ox = (k - 1) * bw * 0.09, op = Math.abs(Math.sin(now / 140 + k * 1.7)); g.fillStyle = "#f5d33a"; g.beginPath(); g.moveTo(bx + ox - u * 0.035, by - bh * 0.05); g.lineTo(bx + ox, by - bh * 0.05 - u * 0.05 * (0.4 + op)); g.lineTo(bx + ox + u * 0.035, by - bh * 0.05); g.closePath(); g.fill(); } }
  else if (peek > 0.5 || eggs) { const hy = by - bh * 0.05; g.fillStyle = "#1e1e22"; g.beginPath(); g.arc(bx, hy, bw * 0.13, Math.PI, 0); g.fill(); g.fillStyle = "#f4f1ea"; g.beginPath(); g.arc(bx + bw * 0.05, hy + bw * 0.02, bw * 0.06, 0, TAU); g.fill(); g.fillStyle = "#111"; g.beginPath(); g.arc(bx + bw * 0.08, hy - bw * 0.03, bw * 0.025, 0, TAU); g.fill(); }
  const t = ((now / 1000 + st[0] * 0.37) % 9);   // 어미가 먹이를 물고 날아든다
  if (t < 3) { const f = t / 3, fx = bx + (1 - f) * u * 2.2 * (st[0] % 2 ? 1 : -1), fy = by - bh * 0.05 - Math.sin(f * Math.PI) * u * 0.9 + (1 - f) * u * 0.4, dir = st[0] % 2 ? -1 : 1, wing = Math.sin(now / 50) * u * 0.1;
    g.fillStyle = "#e9e2c8"; g.beginPath(); g.ellipse(fx, fy, u * 0.11, u * 0.08, 0, 0, TAU); g.fill();   // 배
    g.fillStyle = "#5a7a6a"; g.beginPath(); g.moveTo(fx - dir * u * 0.02, fy - u * 0.03); g.lineTo(fx - dir * u * 0.16, fy - u * 0.05 - wing); g.lineTo(fx - dir * u * 0.12, fy + u * 0.03); g.closePath(); g.fill();   // 날개
    g.fillStyle = "#1e1e22"; g.beginPath(); g.arc(fx + dir * u * 0.08, fy - u * 0.05, u * 0.06, 0, TAU); g.fill(); g.fillStyle = "#f4f1ea"; g.beginPath(); g.arc(fx + dir * u * 0.09, fy - u * 0.04, u * 0.03, 0, TAU); g.fill();
    g.strokeStyle = "#1e1e22"; g.lineWidth = lw * 0.7; g.beginPath(); g.moveTo(fx - dir * u * 0.1, fy); g.lineTo(fx - dir * u * 0.2, fy + u * 0.02); g.stroke(); }
}
function drawEohang(st, x, y, u, lw, g, now) {   // 479장 어항: 토기 받침 위 둥근 유리, 물 높이·흐림, 헤엄치는 주황 물고기, 먹인 날엔 먹이 부스러기, 반짝이는 유리
  const a = ((S.wx && S.wx.aqs) || []).find((b) => b[0] === st[0]) || [0, 0, 0, 0], n = a[1], wl = Math.min(1, a[2]), R0 = u * 0.78, cx = x, cy = y - u * 1.12;
  g.fillStyle = "rgba(40,30,20,0.2)"; g.beginPath(); g.ellipse(x, y, u * 0.6, u * 0.16, 0, 0, TAU); g.fill();
  inked(g, "#9a6a40", lw, (c) => { c.moveTo(x - u * 0.42, y); c.lineTo(x - u * 0.3, y - u * 0.38); c.lineTo(x + u * 0.3, y - u * 0.38); c.lineTo(x + u * 0.42, y); c.closePath(); });   // 받침
  g.strokeStyle = "#7a4e2a"; g.lineWidth = lw * 0.7; g.beginPath(); g.moveTo(x - u * 0.36, y - u * 0.15); g.lineTo(x + u * 0.36, y - u * 0.15); g.stroke();
  g.save(); g.beginPath(); g.arc(cx, cy, R0, 0, TAU); g.clip();
  g.fillStyle = "rgba(210,235,245,0.35)"; g.fillRect(cx - R0, cy - R0, R0 * 2, R0 * 2);   // 빈 유리
  if (wl > 0) { const top = cy + R0 - R0 * 1.7 * Math.max(0.15, wl), murk = Math.max(0, 1 - a[2] * 1.4);
    g.fillStyle = `rgba(${Math.round(90 + 60 * murk)},${Math.round(170 - 30 * murk)},${Math.round(215 - 90 * murk)},0.62)`; g.fillRect(cx - R0, top, R0 * 2, R0 * 2);
    g.strokeStyle = "rgba(255,255,255,0.55)"; g.lineWidth = lw * 0.6; g.beginPath(); g.moveTo(cx - R0, top); for (let i = 0; i <= 8; i++) g.lineTo(cx - R0 + i * R0 / 4, top + Math.sin(now / 400 + i) * u * 0.015); g.stroke();
    g.fillStyle = "#6f8a4a"; for (let i = -2; i <= 2; i++) { g.beginPath(); g.moveTo(cx + i * u * 0.12, cy + R0 * 0.95); g.quadraticCurveTo(cx + i * u * 0.12 + Math.sin(now / 600 + i) * u * 0.08, cy + R0 * 0.55, cx + i * u * 0.12 + u * 0.03, cy + R0 * (0.3 + 0.1 * (i & 1))); g.lineTo(cx + i * u * 0.12 + u * 0.05, cy + R0 * 0.95); g.fill(); }   // 물풀
    g.fillStyle = "#c9b48a"; for (let i = 0; i < 7; i++) { g.beginPath(); g.arc(cx - R0 * 0.6 + i * R0 * 0.2, cy + R0 * 0.93, u * 0.04, 0, TAU); g.fill(); }   // 자갈
    for (let k = 0; k < n; k++) { const t = now / 1000 * (0.5 + k * 0.17) + k * 2.1 + st[0], fx = cx + Math.sin(t) * R0 * 0.55, fy = Math.max(top + u * 0.12, cy + Math.sin(t * 1.7 + k) * R0 * 0.35), dir = Math.cos(t) >= 0 ? 1 : -1, fl = Math.sin(now / 110 + k) * 0.35;
      g.fillStyle = k % 3 === 1 ? "#f3f0e6" : k % 3 === 2 ? "#e8442a" : "#f07a2a"; g.beginPath(); g.ellipse(fx, fy, u * 0.14, u * 0.075, 0, 0, TAU); g.fill();
      g.beginPath(); g.moveTo(fx - dir * u * 0.1, fy); g.lineTo(fx - dir * u * 0.24, fy - u * (0.08 + fl * 0.05)); g.lineTo(fx - dir * u * 0.24, fy + u * (0.08 - fl * 0.05)); g.closePath(); g.fill();
      g.fillStyle = "#1e1a16"; g.beginPath(); g.arc(fx + dir * u * 0.07, fy - u * 0.015, u * 0.018, 0, TAU); g.fill(); }
    if (a[3] && n) { g.fillStyle = "#b08a4a"; for (let i = 0; i < 4; i++) { g.beginPath(); g.arc(cx - u * 0.2 + i * u * 0.13, top + u * 0.03 + ((now / 30 + i * 17) % 20) / 20 * u * 0.05, u * 0.018, 0, TAU); g.fill(); } }
    if (n) for (let i = 0; i < 2; i++) { const bt = ((now / 1600 + i * 0.5) % 1), bx = cx + R0 * (0.25 - i * 0.4), by = cy + R0 * 0.8 - bt * (cy + R0 * 0.8 - top); g.strokeStyle = "rgba(255,255,255,0.7)"; g.lineWidth = lw * 0.5; g.beginPath(); g.arc(bx, by, u * 0.03, 0, TAU); g.stroke(); }   // 물방울
  }
  g.restore();
  g.strokeStyle = "rgba(60,90,105,0.9)"; g.lineWidth = lw; g.beginPath(); g.arc(cx, cy, R0, -0.62 * Math.PI, -0.38 * Math.PI, true); g.stroke();   // 유리 테 (윗입은 열림)
  g.strokeStyle = "rgba(40,70,85,0.8)"; g.beginPath(); g.ellipse(cx, cy - R0 * 0.93, R0 * 0.37, R0 * 0.08, 0, 0, TAU); g.stroke();
  g.fillStyle = "rgba(255,255,255,0.55)"; g.beginPath(); g.ellipse(cx - R0 * 0.5, cy - R0 * 0.35, R0 * 0.1, R0 * 0.32, 0.5, 0, TAU); g.fill();
}
function drawKkotbat(st, x, y, u, lw, g, now) {   // 477장 꽃밭: 둥근 돌 두렁, 고른 흙, 심은 꽃(진달래 분홍·봉숭아 빨강·국화 노랑), 핀 철엔 나비가 팔랑
  const fi = st[5] || {}, bl = (((S.wx && S.wx.fbeds) || []).find((b) => b[0] === st[0]) || [0, 0, 0, 0, 1])[4], winter = S.wx && S.wx.season === "겨울";
  inked(g, "#6b4f33", lw, (c) => { c.ellipse(x, y, u * 1.25, u * 0.62, 0, 0, TAU); });   // 흙
  g.fillStyle = "rgba(255,255,255,0.08)"; g.beginPath(); g.ellipse(x - u * 0.2, y - u * 0.12, u * 0.8, u * 0.3, 0, 0, TAU); g.fill();
  for (let i = 0; i < 16; i++) { const a = i / 16 * TAU, sx = x + Math.cos(a) * u * 1.3, sy = y + Math.sin(a) * u * 0.66; inked(g, i % 3 ? "#a8a59c" : "#8f8c84", lw * 0.7, (c) => { c.ellipse(sx, sy, u * 0.2, u * 0.13, a, 0, TAU); }); }   // 돌 두렁
  const plan = [], kinds = [["진달래", "#e86aa6", "#c94d8a"], ["봉숭아꽃", "#e8443a", "#b52a22"], ["국화", "#f2c230", "#c99a12"]];
  for (const [f, c1, c2] of kinds) for (let k = 0; k < (fi[f] || 0); k++) plan.push([c1, c2]);
  const spots = [[-0.7, -0.05], [-0.25, -0.25], [0.25, -0.2], [0.7, 0], [-0.4, 0.22], [0.15, 0.25], [0.55, 0.3], [-0.05, 0.0], [-0.75, 0.3], [0.85, -0.25]];
  plan.forEach(([c1, c2], i) => { const [sx, sy] = spots[i % spots.length], px = x + sx * u, py = y + sy * u, sway = Math.sin(now / 700 + i) * u * 0.04, h = u * 0.55;
    g.strokeStyle = "#3f6e32"; g.lineWidth = lw * 0.9; g.beginPath(); g.moveTo(px, py); g.quadraticCurveTo(px + sway, py - h * 0.5, px + sway * 2, py - h); g.stroke();
    g.fillStyle = "#5b8f45"; g.beginPath(); g.ellipse(px - u * 0.08, py - h * 0.35, u * 0.1, u * 0.05, -0.6, 0, TAU); g.ellipse(px + u * 0.08, py - h * 0.5, u * 0.1, u * 0.05, 0.6, 0, TAU); g.fill();
    if (winter) return;
    const fx = px + sway * 2, fy = py - h;
    g.fillStyle = c1; for (let k = 0; k < 5; k++) { const a = k / 5 * TAU + i; g.beginPath(); g.ellipse(fx + Math.cos(a) * u * 0.1, fy + Math.sin(a) * u * 0.1, u * 0.1, u * 0.065, a, 0, TAU); g.fill(); }
    g.fillStyle = c2; g.beginPath(); g.arc(fx, fy, u * 0.06, 0, TAU); g.fill(); g.fillStyle = "#fff3b0"; g.beginPath(); g.arc(fx - u * 0.015, fy - u * 0.015, u * 0.025, 0, TAU); g.fill(); });
  if (bl && plan.length && !winter) for (let b = 0; b < Math.min(2, Math.ceil(plan.length / 3)); b++) {   // 나비
    const t = now / 1000 + b * 2.3 + st[0], bx = x + Math.sin(t * 0.7) * u * 1.1, by = y - u * 1.0 + Math.sin(t * 1.3) * u * 0.35, fl = Math.abs(Math.sin(now / 90 + b)) * 0.9 + 0.1;
    g.fillStyle = b % 2 ? "#f5f0e0" : "#f3c94a"; g.strokeStyle = "#3b2a1e"; g.lineWidth = lw * 0.5;
    for (const s of [-1, 1]) { g.beginPath(); g.ellipse(bx + s * u * 0.09 * fl, by, u * 0.09 * fl, u * 0.11, s * 0.4, 0, TAU); g.fill(); g.stroke(); }
    g.fillStyle = "#3b2a1e"; g.fillRect(bx - u * 0.015, by - u * 0.07, u * 0.03, u * 0.14); }
}
function drawJultagi(st, x, y, u, lw, g, now) {   // 476장 줄타기 줄: 동서 두 기둥(버팀줄), 팽팽한 줄, 기둥 끝 오색 천
  const L = (S.balance || {})["jtg.len"] ?? 8, h = L / 2, top = u * 2.0;
  for (const s of [-1, 1]) {
    const px = x + s * h * u;
    groundShadow(g, px, y + u * 0.05, u * 0.5, u * 0.16);
    g.strokeStyle = "#5a3b20"; g.lineWidth = lw * 2.4; g.lineCap = "round"; g.beginPath(); g.moveTo(px, y); g.lineTo(px, y - top - u * 0.3); g.stroke();   // 기둥
    g.strokeStyle = "#6b4a2a"; g.lineWidth = lw * 1.4; g.beginPath(); g.moveTo(px - s * u * 0.7, y); g.lineTo(px, y - top * 0.7); g.stroke();   // 버팀목
    g.strokeStyle = "rgba(120,100,70,0.8)"; g.lineWidth = lw * 0.7; g.beginPath(); g.moveTo(px, y - top); g.lineTo(px + s * u * 1.3, y + u * 0.1); g.stroke();   // 버팀줄
    const cols = ["#c0392b", "#f1c40f", "#2e86c1", "#27ae60", "#ecf0f1"];
    for (let i = 0; i < 5; i++) { const fl = Math.sin(now / 260 + i + st[0]) * u * 0.12; g.strokeStyle = cols[i]; g.lineWidth = lw * 1.1; g.beginPath(); g.moveTo(px, y - top - u * 0.3); g.quadraticCurveTo(px + s * u * 0.25, y - top - u * 0.1 + fl, px + s * u * (0.2 + i * 0.06), y - top + u * (0.2 + i * 0.08) + fl); g.stroke(); }   // 오색 천
  }
  g.strokeStyle = "#3b2a1e"; g.lineWidth = lw * 1.5; g.beginPath(); g.moveTo(x - h * u, y - top); g.quadraticCurveTo(x, y - top + u * 0.12, x + h * u, y - top); g.stroke();   // 줄 그림자 테
  g.strokeStyle = "#e3cfa3"; g.lineWidth = lw * 0.9; g.beginPath(); g.moveTo(x - h * u, y - top); g.quadraticCurveTo(x, y - top + u * 0.12, x + h * u, y - top); g.stroke();   // 줄
  g.fillStyle = "rgba(40,30,20,0.12)"; g.beginPath(); g.ellipse(x, y + u * 0.1, h * u, u * 0.18, 0, 0, TAU); g.fill();   // 줄 그림자
}
function drawButak(st, x, y, u, lw, g, now) {   // 472장 부탁판: 기둥 둘, 널빤지, 작은 지붕, 붙은 쪽지가 바람에 팔랑
  const n = (((S.wx && S.wx.bt) || []).find((b) => b[0] === st[0]) || [0, 0])[1];
  groundShadow(g, x, y + u * 0.05, u * 1.3, u * 0.25);
  g.strokeStyle = "#5a3b20"; g.lineWidth = lw * 2.4; g.lineCap = "round";
  for (const sx of [-1.05, 1.05]) { g.beginPath(); g.moveTo(x + sx * u, y); g.lineTo(x + sx * u, y - u * 2.9); g.stroke(); }   // 기둥
  inked(g, "#c89a5c", lw, (c) => { c.rect(x - u * 1.3, y - u * 2.75, u * 2.6, u * 1.55); });   // 널
  g.strokeStyle = "rgba(90,59,32,0.35)"; g.lineWidth = lw * 0.6; for (const k of [0.33, 0.66]) { g.beginPath(); g.moveTo(x - u * 1.3, y - u * (2.75 - 1.55 * k)); g.lineTo(x + u * 1.3, y - u * (2.75 - 1.55 * k)); g.stroke(); }   // 널 결
  inked(g, "#8a5a32", lw, (c) => { c.moveTo(x - u * 1.6, y - u * 2.7); c.lineTo(x, y - u * 3.35); c.lineTo(x + u * 1.6, y - u * 2.7); c.closePath(); });   // 지붕
  const spots = [[-0.85, -2.45, -0.08], [-0.05, -2.55, 0.06], [0.75, -2.4, -0.04], [-0.45, -1.85, 0.05], [0.4, -1.9, -0.07], [1.0, -1.85, 0.03]];
  for (let i = 0; i < Math.min(n, spots.length); i++) { const [sx, sy, rot] = spots[i], flap = Math.sin(now / 400 + i * 1.7 + st[0]) * 0.06; g.save(); g.translate(x + sx * u, y + sy * u); g.rotate(rot + flap); inked(g, "#f4ecd8", lw * 0.6, (c) => { c.rect(-u * 0.22, 0, u * 0.44, u * 0.5); }); g.strokeStyle = "rgba(60,40,30,0.55)"; g.lineWidth = Math.max(1, lw * 0.4); for (let j = 0; j < 3; j++) { g.beginPath(); g.moveTo(-u * 0.14, u * (0.12 + j * 0.12)); g.lineTo(u * (0.14 - j * 0.04), u * (0.12 + j * 0.12)); g.stroke(); } g.fillStyle = "#b03a2e"; g.beginPath(); g.arc(0, u * 0.03, u * 0.04, 0, TAU); g.fill(); g.restore(); }   // 쪽지와 압정 대신 붉은 가시
}
function dovePose(g, x, y, s, lw, now, fly, seed) {   // 비둘기 한 마리: 회색 몸, 무지갯빛 목, 날면 날개를 퍼덕
  const flap = fly ? Math.sin(now / 70 + seed) : 0;
  inked(g, "#9aa0a8", lw, (c) => { c.ellipse(x, y, s * 0.55, s * 0.32, 0, 0, TAU); });   // 몸
  g.fillStyle = "#6f8f86"; g.beginPath(); g.ellipse(x + s * 0.38, y - s * 0.18, s * 0.2, s * 0.16, 0, 0, TAU); g.fill();   // 목 깃
  inked(g, "#b5bac1", lw, (c) => { c.arc(x + s * 0.5, y - s * 0.32, s * 0.2, 0, TAU); });   // 머리
  g.fillStyle = "#d9534f"; g.beginPath(); g.arc(x + s * 0.56, y - s * 0.36, s * 0.04, 0, TAU); g.fill();   // 눈
  g.fillStyle = "#e0a05a"; g.beginPath(); g.moveTo(x + s * 0.68, y - s * 0.32); g.lineTo(x + s * 0.82, y - s * 0.28); g.lineTo(x + s * 0.68, y - s * 0.25); g.fill();   // 부리
  inked(g, "#7d848d", lw, (c) => { if (fly) { c.moveTo(x - s * 0.1, y - s * 0.1); c.lineTo(x - s * 0.5, y - s * (0.2 + 0.7 * flap)); c.lineTo(x + s * 0.25, y - s * 0.12); c.closePath(); } else { c.ellipse(x - s * 0.08, y - s * 0.02, s * 0.38, s * 0.18, -0.2, 0, TAU); } });   // 날개
}
function drawDovecote(st, x, y, u, lw, g, now) {   // 469장 비둘기장: 장대 위 작은 나무 집, 둥근 문 둘, 깃든 비둘기가 지붕·횃대에 앉아 고개를 까딱
  const fi = st[5] || {}, n = fi["비둘기"] || 0;
  groundShadow(g, x, y + u * 0.05, u * 0.6, u * 0.2);
  g.strokeStyle = "#5a3b20"; g.lineWidth = lw * 2.2; g.lineCap = "round"; g.beginPath(); g.moveTo(x, y); g.lineTo(x, y - u * 2.6); g.stroke();   // 장대
  inked(g, "#c89a5c", lw, (c) => { c.rect(x - u * 0.85, y - u * 3.6, u * 1.7, u * 1.05); });   // 집
  inked(g, "#9c6f3c", lw, (c) => { c.moveTo(x - u * 1.05, y - u * 3.55); c.lineTo(x, y - u * 4.35); c.lineTo(x + u * 1.05, y - u * 3.55); c.closePath(); });   // 지붕
  g.fillStyle = "#3b2a1e"; for (const sx of [-0.4, 0.4]) { g.beginPath(); g.arc(x + sx * u, y - u * 3.05, u * 0.2, 0, TAU); g.fill(); }   // 둥근 문
  g.strokeStyle = "#6b4a2a"; g.lineWidth = lw * 1.2; g.beginPath(); g.moveTo(x - u * 0.95, y - u * 2.62); g.lineTo(x + u * 0.95, y - u * 2.62); g.stroke();   // 횃대
  const spots = [[-0.55, -2.8], [0.45, -2.8], [0.1, -4.45]];
  for (let i = 0; i < Math.min(n, 3); i++) { const [sx, sy] = spots[i], bob = Math.sin(now / 300 + i * 2 + st[0]) > 0.7 ? u * 0.05 : 0; dovePose(g, x + sx * u, y + sy * u + bob, u * 0.55, lw * 0.8, now, false, i); }
  if ((fi["모이"] || 0) > 0) { g.fillStyle = "#e6c35c"; for (let i = 0; i < 9; i++) { g.beginPath(); g.arc(x + Math.sin(i * 7.3) * u * 0.9, y + u * 0.3 + Math.cos(i * 3.1) * u * 0.2, u * 0.05, 0, TAU); g.fill(); } }   // 뿌린 모이
}
function drawSiso(st, x, y, u, lw, g, now) {   // 465장 시소: 둥근 돌 받침 위 긴 널, 양 끝 손잡이. 둘이 타면 콩닥 오르내리고, 꿈쩍 않으면 한쪽에 쿵
  const on = ((S.wx && S.wx.seesaw) || []).find((e) => e[0] === st[0]), state = on ? on[1] : 0;
  const ang = state === 1 ? Math.sin(now / 480 + st[0]) * 0.3 : state === 2 ? 0.34 : 0.3;
  groundShadow(g, x, y + u * 0.1, u * 1.6, u * 0.35);
  const py = y - u * 0.55;
  inked(g, "#8d8a84", lw, (c) => { c.ellipse(x, y - u * 0.25, u * 0.42, u * 0.32, 0, 0, TAU); });   // 받침 돌
  g.fillStyle = "rgba(255,255,255,0.25)"; g.beginPath(); g.ellipse(x - u * 0.12, y - u * 0.38, u * 0.14, u * 0.07, 0, 0, TAU); g.fill();
  g.save(); g.translate(x, py); g.rotate(ang);
  inked(g, "#c89a5c", lw, (c) => { c.rect(-u * 1.6, -u * 0.14, u * 3.2, u * 0.24); });   // 널
  g.strokeStyle = "rgba(90,58,30,0.5)"; g.lineWidth = lw * 0.5; g.beginPath(); g.moveTo(-u * 1.5, u * 0.0); g.lineTo(u * 1.5, u * 0.0); g.stroke();   // 나뭇결
  g.strokeStyle = "#5a3b20"; g.lineWidth = lw * 1.4; g.lineCap = "round"; g.beginPath();
  for (const sx of [-1.25, 1.25]) { g.moveTo(sx * u, -u * 0.14); g.lineTo(sx * u, -u * 0.5); g.moveTo(sx * u - u * 0.16, -u * 0.5); g.lineTo(sx * u + u * 0.16, -u * 0.5); }
  g.stroke();   // 손잡이
  g.restore();
  if (state === 1 && Math.sin(now / 480 + st[0]) > 0.9) { g.fillStyle = "rgba(255,255,255,0.8)"; g.font = `bold ${Math.round(u * 0.45)}px sans-serif`; g.fillText("콩!", x + u * 1.3, y - u * 0.2); }
}
function drawPyeongsang(st, x, y, u, lw, g, now) {   // 441장 평상: 네 다리 위 널찍한 나무 마루, 널빤지 이음, 비스듬히 본 윗면과 앞 테
  groundShadow(g, x, y + u * 0.1, u * 1.5, u * 0.4);
  g.strokeStyle = "#5a3b20"; g.lineWidth = lw * 1.6; g.lineCap = "round"; g.beginPath();
  for (const [dx, dy] of [[-1.25, 0.05], [1.25, 0.05], [-1.05, -0.55], [1.05, -0.55]]) { g.moveTo(x + dx * u, y + dy * u - u * 0.45); g.lineTo(x + dx * u, y + dy * u); }
  g.stroke();   // 다리
  inked(g, "#c89a5c", lw, (c) => { c.moveTo(x - u * 1.4, y - u * 0.45); c.lineTo(x - u * 1.15, y - u * 1.05); c.lineTo(x + u * 1.15, y - u * 1.05); c.lineTo(x + u * 1.4, y - u * 0.45); c.closePath(); });   // 윗면
  inked(g, "#9c6f3c", lw, (c) => { c.moveTo(x - u * 1.4, y - u * 0.45); c.lineTo(x + u * 1.4, y - u * 0.45); c.lineTo(x + u * 1.4, y - u * 0.3); c.lineTo(x - u * 1.4, y - u * 0.3); c.closePath(); });   // 앞 테
  g.strokeStyle = "rgba(90,58,30,0.55)"; g.lineWidth = lw * 0.5; g.beginPath();
  for (let i = 1; i < 6; i++) { const k = i / 6; g.moveTo(x - u * 1.4 + k * u * 2.8, y - u * 0.45); g.lineTo(x - u * 1.15 + k * u * 2.3, y - u * 1.05); }
  g.stroke();   // 널 이음
  g.fillStyle = "rgba(255,240,200,0.22)"; g.beginPath(); g.ellipse(x - u * 0.35, y - u * 0.8, u * 0.55, u * 0.1, 0, 0, TAU); g.fill();   // 윤기
  if (((S.snaps[S.snaps.length - 1] || {}).dark || 0) > 0.3 && S.wx && S.wx.season === "여름") {   // 여름밤: 모깃불 연기 한 줄
    g.strokeStyle = "rgba(220,220,220,0.35)"; g.lineWidth = lw * 0.9; g.beginPath();
    const t = now / 900; g.moveTo(x + u * 1.7, y - u * 0.1);
    for (let i = 1; i <= 5; i++) g.lineTo(x + u * 1.7 + Math.sin(t + i) * u * 0.18, y - u * 0.1 - i * u * 0.35);
    g.stroke();
  }
}
function drawCapsule(st, x, y, u, lw, g, now) {   // 436장 타임캡슐: 봉하기 전엔 구덩이 속 토기 항아리, 봉한 뒤엔 흙 둔덕과 끈 맨 말뚝, 열 날이 되면 반짝
  const fi = st[5] || {}, sealed = (fi["봉"] || 0) > 0;
  if (!sealed) {
    g.fillStyle = "#4a3524"; g.beginPath(); g.ellipse(x, y, u * 0.95, u * 0.42, 0, 0, TAU); g.fill();   // 구덩이
    blob(g, x + u * 1.0, y - u * 0.05, u * 0.45, u * 0.22, "#8a6a45", lw * 0.7, 0.3);   // 파낸 흙
    inked(g, "#b8744a", lw, (c) => { c.moveTo(x - u * 0.38, y - u * 0.05); c.quadraticCurveTo(x - u * 0.48, y - u * 0.6, x - u * 0.2, y - u * 0.75); c.lineTo(x + u * 0.2, y - u * 0.75); c.quadraticCurveTo(x + u * 0.48, y - u * 0.6, x + u * 0.38, y - u * 0.05); c.closePath(); });   // 항아리
    g.fillStyle = "#2e2118"; g.beginPath(); g.ellipse(x, y - u * 0.75, u * 0.2, u * 0.07, 0, 0, TAU); g.fill();
    const n = Object.keys(fi).filter((k) => k.startsWith("물건:")).length;
    for (let i = 0; i < n; i++) { g.fillStyle = ["#e8d9a8", "#9ec6e0", "#e7a0a0", "#b5d39a", "#d9b8e6"][i % 5]; g.beginPath(); g.arc(x - u * 0.12 + i * u * 0.07, y - u * 0.8 - (i % 2) * u * 0.05, u * 0.06, 0, TAU); g.fill(); }   // 넣은 것들이 살짝 보인다
    return;
  }
  groundShadow(g, x, y, u * 0.9, u * 0.25);
  inked(g, "#8a6a45", lw, (c) => { c.moveTo(x - u * 0.9, y + u * 0.1); c.quadraticCurveTo(x - u * 0.5, y - u * 0.45, x, y - u * 0.48); c.quadraticCurveTo(x + u * 0.55, y - u * 0.42, x + u * 0.9, y + u * 0.1); c.closePath(); });   // 흙 둔덕
  g.fillStyle = "rgba(255,255,255,0.18)"; g.beginPath(); g.ellipse(x - u * 0.25, y - u * 0.25, u * 0.3, u * 0.08, -0.2, 0, TAU); g.fill();
  g.strokeStyle = "#6b4a2b"; g.lineWidth = lw * 1.2; g.lineCap = "round"; g.beginPath(); g.moveTo(x + u * 0.15, y - u * 0.35); g.lineTo(x + u * 0.2, y - u * 1.5); g.stroke();   // 말뚝
  g.strokeStyle = "#c8443a"; g.lineWidth = lw * 0.8; g.beginPath(); g.moveTo(x + u * 0.18, y - u * 1.25); g.quadraticCurveTo(x + u * 0.45, y - u * 1.2 + Math.sin(now / 400) * u * 0.05, x + u * 0.5, y - u * 0.95); g.stroke();   // 붉은 끈
  if ((S.clockDay || 0) >= fi["봉"]) { const k = 0.5 + 0.5 * Math.sin(now / 200); g.fillStyle = `rgba(255,230,120,${0.4 + 0.5 * k})`; for (let i = 0; i < 4; i++) { const a = now / 600 + i * 1.57; g.beginPath(); g.arc(x + Math.cos(a) * u * 0.6, y - u * 0.4 + Math.sin(a) * u * 0.2 - k * u * 0.2, u * 0.07, 0, TAU); g.fill(); } }   // 열 날이 되었다
}
function drawCheongbaek(st, x, y, u, lw, g, now) {   // 434장 청백기: 장대 둘에 파랑·하양 깃발, 바람에 펄럭
  groundShadow(g, x, y, u * 0.9, u * 0.25);
  for (const [dx, col] of [[-0.45, "#3d6fb0"], [0.45, "#f3efe4"]]) {
    const px = x + dx * u, wv = Math.sin(now / 260 + dx * 4) * u * 0.12;
    g.strokeStyle = "#7a5230"; g.lineWidth = lw * 1.1; g.lineCap = "round"; g.beginPath(); g.moveTo(px, y); g.lineTo(px, y - u * 2.6); g.stroke();
    inked(g, col, lw * 0.8, (p) => { p.moveTo(px, y - u * 2.55); p.quadraticCurveTo(px + u * 0.45, y - u * 2.45 + wv, px + u * 0.9, y - u * 2.3 + wv); p.lineTo(px + u * 0.9, y - u * 1.75 + wv); p.quadraticCurveTo(px + u * 0.45, y - u * 1.9 + wv, px, y - u * 1.95); p.closePath(); });
  }
  g.strokeStyle = "rgba(255,255,255,0.85)"; g.lineWidth = lw * 1.4; g.setLineDash([u * 0.3, u * 0.2]); g.beginPath(); g.moveTo(x - u * 1.2, y + u * 0.3); g.lineTo(x + u * 1.2, y + u * 0.3); g.stroke(); g.setLineDash([]);   // 출발선
}
function drawSetakgi(st, x, y, u, lw, g, now) {   // 433장 세탁기: 쇠테 두른 나무 통, 구리 축, 돌 때 덜컹 흔들리고 거품
  const fi = st[5] || {}, run = (fi["돎"] || 0) > 0, sh = run ? Math.sin(now / 45) * u * 0.05 : 0;
  groundShadow(g, x, y, u * 1.0, u * 0.3);
  g.save(); g.translate(x + sh, y);
  inked(g, "#a8763e", lw, (p) => { p.moveTo(-u * 0.8, 0); p.lineTo(-u * 0.9, -u * 1.6); p.lineTo(u * 0.9, -u * 1.6); p.lineTo(u * 0.8, 0); p.closePath(); });   // 나무 통
  g.strokeStyle = "#6a6e72"; g.lineWidth = lw * 1.2; g.beginPath(); for (const yy of [-0.3, -1.3]) { g.moveTo(-u * 0.86, yy * u); g.lineTo(u * 0.86, yy * u); } g.stroke();   // 쇠테
  g.strokeStyle = "rgba(90,60,30,0.6)"; g.lineWidth = lw * 0.5; g.beginPath(); for (const xx of [-0.45, 0, 0.45]) { g.moveTo(xx * u, -u * 0.05); g.lineTo(xx * u * 1.05, -u * 1.55); } g.stroke();   // 널 이음
  inked(g, "#5a4030", lw * 0.8, (p) => p.ellipse(0, -u * 1.6, u * 0.9, u * 0.28, 0, 0, TAU));   // 아가리
  if (fi["물"] || run) { g.fillStyle = run ? "#d8e8f0" : "#7fb0cf"; g.beginPath(); g.ellipse(0, -u * 1.6, u * 0.78, u * 0.2, 0, 0, TAU); g.fill(); }
  if (run) { g.fillStyle = "rgba(255,255,255,0.9)"; for (let i = 0; i < 5; i++) { const a = now / 300 + i * 1.3; g.beginPath(); g.arc(Math.cos(a) * u * 0.5, -u * 1.7 - Math.abs(Math.sin(a * 1.3)) * u * 0.25, u * 0.12, 0, TAU); g.fill(); } }   // 거품
  inked(g, "#c07a3a", lw * 0.8, (p) => p.rect(u * 0.85, -u * 1.0, u * 0.45, u * 0.18));   // 구리 축
  g.fillStyle = "#c07a3a"; g.beginPath(); g.arc(u * 1.35, -u * 0.91, u * 0.16, 0, TAU); g.fill();
  g.restore();
}
function drawGoatpen(st, x, y, u, lw, g, now) {   // 425장 염소 우리: 나뭇가지 울, 꼴 구유, 안에 흰 염소들 (수만큼, 고개를 까딱)
  const base = cachedSprite("goatpen425", 5.2, 3.4, 2.6, 2.9, (c, uu) => {
    const l = lineW(uu);
    groundShadow(c, 0, 0, uu * 2.4, uu * 0.5);
    c.fillStyle = "rgba(150,120,70,0.35)"; c.beginPath(); c.ellipse(0, -uu * 0.2, uu * 2.2, uu * 0.75, 0, 0, TAU); c.fill();   // 밟힌 흙
    inked(c, "#8a5a2e", l, (p) => p.rect(uu * 1.0, -uu * 0.55, uu * 0.9, uu * 0.35));   // 구유
  });
  blit(base, x, y);
  const fi = st[5] || {}, n = Math.min(4, fi["염소"] || 0);
  if (fi["꼴"]) { g.fillStyle = "#c9b064"; g.beginPath(); g.ellipse(x + u * 1.45, y - u * 0.58, u * 0.4, u * 0.1, 0, 0, TAU); g.fill(); }
  for (let i = 0; i < n; i++) {
    const k = 1.45, gx = x + (-1.5 + i * 1.0) * u, gy = y - u * (0.15 + (i % 2) * 0.3), bob = Math.sin(now / 400 + i * 1.7) * u * k * 0.05;
    g.fillStyle = "#f4f1e8"; g.strokeStyle = "rgba(60,48,36,0.8)"; g.lineWidth = lw * 0.5;
    g.beginPath(); g.ellipse(gx, gy - u * k * 0.35, u * k * 0.36, u * k * 0.22, 0, 0, TAU); g.fill(); g.stroke();   // 몸
    g.beginPath(); g.ellipse(gx + u * k * 0.34, gy - u * k * 0.58 + bob, u * k * 0.15, u * k * 0.13, 0, 0, TAU); g.fill(); g.stroke();   // 머리
    g.strokeStyle = "#5a4a3a"; g.lineWidth = lw * 0.6; g.beginPath();
    for (const dx of [-0.22, -0.08, 0.12, 0.24]) { g.moveTo(gx + dx * u, gy - u * k * 0.18); g.lineTo(gx + dx * u, gy); }
    g.moveTo(gx + u * k * 0.3, gy - u * k * 0.68 + bob); g.lineTo(gx + u * k * 0.24, gy - u * k * 0.8 + bob); g.moveTo(gx + u * k * 0.4, gy - u * k * 0.68 + bob); g.lineTo(gx + u * k * 0.44, gy - u * k * 0.8 + bob); g.stroke();   // 다리·뿔
  }
  g.strokeStyle = "#8a5a2e"; g.lineWidth = lw * 1.1; g.beginPath();   // 앞 울 (염소 앞에)
  for (let k = 0; k <= 8; k++) { const px = x + (-2.2 + k * 0.55) * u; g.moveTo(px, y + u * 0.15); g.lineTo(px, y - u * 0.75); }
  g.moveTo(x - u * 2.3, y - u * 0.25); g.lineTo(x + u * 2.3, y - u * 0.25); g.moveTo(x - u * 2.3, y - u * 0.6); g.lineTo(x + u * 2.3, y - u * 0.6); g.stroke();
}
function drawTupyo(st, x, y, u, lw, g, now) {   // 424장 투표함: 나무 궤짝, 뚜껑 틈, 한지에 먹 글씨. 선거 중엔 한지 쪽지가 꽂혀 있고 작은 깃발이 선다
  const base = cachedSprite("tupyo424", 2.6, 2.6, 1.3, 2.3, (c, uu) => {
    const l = lineW(uu);
    groundShadow(c, 0, 0, uu * 1.0, uu * 0.3);
    inked(c, "#a8743e", l, (p) => p.rect(-uu * 0.8, -uu * 1.2, uu * 1.6, uu * 1.2));   // 앞면
    inked(c, "#c48d52", l, (p) => { p.moveTo(-uu * 0.8, -uu * 1.2); p.lineTo(-uu * 0.5, -uu * 1.55); p.lineTo(uu * 1.05, -uu * 1.55); p.lineTo(uu * 0.8, -uu * 1.2); p.closePath(); });   // 뚜껑
    inked(c, "#8a5a2e", l, (p) => { p.moveTo(uu * 0.8, -uu * 1.2); p.lineTo(uu * 1.05, -uu * 1.55); p.lineTo(uu * 1.05, -uu * 0.35); p.lineTo(uu * 0.8, 0); p.closePath(); });   // 옆면
    c.fillStyle = "#2a1a10"; c.fillRect(-uu * 0.05, -uu * 1.42, uu * 0.55, uu * 0.07);   // 틈
    inked(c, "#f4ecd8", l * 0.6, (p) => p.rect(-uu * 0.55, -uu * 0.95, uu * 1.1, uu * 0.6));   // 한지
    c.fillStyle = "#2a1a10"; c.font = `bold ${Math.round(uu * 0.3)}px sans-serif`; c.textAlign = "center"; c.textBaseline = "middle"; c.fillText("투표함", 0, -uu * 0.65);
  });
  blit(base, x, y);
  if ((st[5] || {})["투표"]) {
    g.fillStyle = "#f4ecd8"; g.strokeStyle = "rgba(40,30,20,0.6)"; g.lineWidth = lw * 0.4;
    g.beginPath(); g.rect(x + u * 0.1, y - u * 1.75, u * 0.28, u * 0.32); g.fill(); g.stroke();   // 꽂힌 쪽지
    g.strokeStyle = "#5a3a1e"; g.lineWidth = lw * 0.6; g.beginPath(); g.moveTo(x - u * 0.9, y); g.lineTo(x - u * 0.9, y - u * 2.3); g.stroke();
    const wv = Math.sin(now / 300) * u * 0.06;
    g.fillStyle = "#d8452a"; g.beginPath(); g.moveTo(x - u * 0.9, y - u * 2.3); g.lineTo(x - u * 0.3, y - u * 2.15 + wv); g.lineTo(x - u * 0.9, y - u * 2.0); g.closePath(); g.fill();   // 선거 중 깃발
  }
}
function drawGoban(st, x, y, u, lw, g, now) {   // 422장 바둑판: 다리 달린 통나무 판, 숯 줄, 돌 통 둘. 대국 중이면 돌이 하나씩 늘어난다
  const base = cachedSprite("goban422", 3.2, 2.4, 1.6, 2.0, (c, uu) => {
    const l = lineW(uu);
    groundShadow(c, 0, 0, uu * 1.4, uu * 0.35);
    inked(c, "#8a5a2e", l, (p) => { p.rect(-uu * 1.05, -uu * 0.45, uu * 0.22, uu * 0.45); p.rect(uu * 0.83, -uu * 0.45, uu * 0.22, uu * 0.45); });   // 다리
    inked(c, "#b8873e", l, (p) => { p.moveTo(-uu * 1.2, -uu * 0.45); p.lineTo(uu * 1.2, -uu * 0.45); p.lineTo(uu * 1.2, -uu * 0.75); p.lineTo(-uu * 1.2, -uu * 0.75); p.closePath(); });   // 옆면
    inked(c, "#e2bf74", l, (p) => { p.moveTo(-uu * 1.2, -uu * 0.75); p.lineTo(uu * 1.2, -uu * 0.75); p.lineTo(uu * 0.95, -uu * 1.6); p.lineTo(-uu * 0.95, -uu * 1.6); p.closePath(); });   // 윗면 (비스듬히)
    c.strokeStyle = "rgba(40,28,16,0.6)"; c.lineWidth = l * 0.35; c.beginPath();
    for (let k = 0; k <= 8; k++) { const t = k / 8; const y0 = -uu * (0.82 + t * 0.72), hw = uu * (1.1 - t * 0.22); c.moveTo(-hw, y0); c.lineTo(hw, y0); const xb = -uu * 1.1 + t * uu * 2.2, xt = -uu * 0.88 + t * uu * 1.76; c.moveTo(xb, -uu * 0.82); c.lineTo(xt, -uu * 1.54); }
    c.stroke();
    inked(c, "#6a4424", l * 0.8, (p) => p.ellipse(-uu * 1.45, -uu * 0.15, uu * 0.22, uu * 0.14, 0, 0, TAU));   // 돌 통
    inked(c, "#6a4424", l * 0.8, (p) => p.ellipse(uu * 1.45, -uu * 0.15, uu * 0.22, uu * 0.14, 0, 0, TAU));
    c.fillStyle = "#26221e"; c.beginPath(); c.arc(-uu * 1.45, -uu * 0.2, uu * 0.08, 0, TAU); c.fill();
    c.fillStyle = "#f4efe4"; c.beginPath(); c.arc(uu * 1.45, -uu * 0.2, uu * 0.08, 0, TAU); c.fill();
  });
  blit(base, x, y);
  const left = (st[5] || {})["대국"] || 0, total = ((S.balance || {})["go.secs"] ?? 45), n = left > 0 ? Math.min(24, 3 + Math.floor((total - left) / total * 22)) : 4;
  for (let i = 0; i < n; i++) {   // 판 위 돌 (자리는 늘 같게)
    const a = Math.sin(st[0] * 7.3 + i * 12.9898) * 43758.5453, b = Math.sin(st[0] * 3.1 + i * 78.233) * 12543.123;
    const tx = (a - Math.floor(a)), ty = (b - Math.floor(b)), gx = Math.round(tx * 8) / 8, gy = Math.round(ty * 8) / 8;
    const py = y - u * (0.82 + gy * 0.72), hw = u * (1.1 - gy * 0.22), px = x - hw + gx * hw * 2;
    g.fillStyle = i % 2 ? "#f4efe4" : "#26221e"; g.strokeStyle = "rgba(20,14,8,0.6)"; g.lineWidth = lw * 0.3;
    g.beginPath(); g.ellipse(px, py, u * 0.085, u * 0.055, 0, 0, TAU); g.fill(); g.stroke();
  }
}
function drawPachulso(st, x, y, u, lw, g, now) {   // 420장 파출소: 돌담에 진흙 바른 작은 집, 파란 지붕, 문 위 나무 현판, 처마 등불
  const base = cachedSprite("pachulso420", 4.8, 4.6, 2.4, 4.3, (c, uu) => {
    const l = lineW(uu);
    groundShadow(c, 0, 0, uu * 2.1, uu * 0.45);
    inked(c, "#cdbb98", l, (p) => p.rect(-uu * 1.8, -uu * 2.3, uu * 3.6, uu * 2.3));   // 진흙 벽
    c.strokeStyle = "rgba(110,90,60,0.4)"; c.lineWidth = l * 0.45; c.beginPath(); for (const [a, b] of [[-1.4, -0.5], [0.9, -0.8], [-0.6, -1.7], [1.3, -1.9]]) { c.ellipse(uu * a, uu * b, uu * 0.22, uu * 0.13, 0, 0, TAU); } c.stroke();   // 돌 자국
    inked(c, "#3d6aa8", l, (p) => { p.moveTo(-uu * 2.25, -uu * 2.2); p.lineTo(-uu * 1.5, -uu * 3.4); p.lineTo(uu * 1.5, -uu * 3.4); p.lineTo(uu * 2.25, -uu * 2.2); p.closePath(); });   // 파란 지붕
    c.strokeStyle = "rgba(255,255,255,0.25)"; c.lineWidth = l * 0.5; c.beginPath(); for (const k of [-1, -0.3, 0.4, 1.1]) { c.moveTo(uu * k * 1.4, -uu * 2.25); c.lineTo(uu * k, -uu * 3.35); } c.stroke();
    inked(c, "#5a3a1e", l, (p) => p.rect(-uu * 0.42, -uu * 1.4, uu * 0.84, uu * 1.4));   // 문
    inked(c, "#f0e2b8", l * 0.8, (p) => p.rect(-uu * 0.9, -uu * 2.05, uu * 1.8, uu * 0.42));   // 현판
    c.fillStyle = "#3a2a1a"; c.font = `bold ${Math.round(uu * 0.32)}px sans-serif`; c.textAlign = "center"; c.textBaseline = "middle"; c.fillText("파출소", 0, -uu * 1.84);
    inked(c, "#9fc0e0", l * 0.7, (p) => p.rect(uu * 0.75, -uu * 1.5, uu * 0.75, uu * 0.6));   // 창
  });
  blit(base, x, y);
  const dark = (S.snaps[S.snaps.length - 1] || {}).dark || 0, fk = 0.85 + Math.sin(now / 120 + st[0]) * 0.1;   // 처마 등불
  g.fillStyle = "#5a3a1e"; g.fillRect(x - u * 1.55, y - u * 2.2, u * 0.05, u * 0.3);
  g.fillStyle = dark > 0.3 ? `rgba(255,205,90,${0.95 * fk})` : "#e8b860"; g.beginPath(); g.arc(x - u * 1.53, y - u * 1.8, u * 0.17, 0, TAU); g.fill();
  if (dark > 0.3) { const gr = g.createRadialGradient(x - u * 1.53, y - u * 1.8, 0, x - u * 1.53, y - u * 1.8, u * 1.6); gr.addColorStop(0, `rgba(255,200,90,${0.35 * dark})`); gr.addColorStop(1, "rgba(255,200,90,0)"); g.fillStyle = gr; g.beginPath(); g.arc(x - u * 1.53, y - u * 1.8, u * 1.6, 0, TAU); g.fill(); }
}
function drawPpeong(st, x, y, u, lw, g, now) {   // 417장 뻥튀기 기계: 돌 아궁이 위에 눕힌 까만 쇠통, 옆 손잡이, 앞에 철망 자루. 달구는 동안 손잡이가 돌고 불씨가 붉다
  const base = cachedSprite("ppeong417", 4.4, 3.4, 2.2, 3.1, (c, uu) => {
    const l = lineW(uu);
    groundShadow(c, 0, 0, uu * 2.0, uu * 0.45);
    inked(c, "#9a9284", l, (p) => { p.moveTo(-uu * 1.3, 0); p.lineTo(-uu * 1.3, -uu * 0.9); p.lineTo(uu * 1.1, -uu * 0.9); p.lineTo(uu * 1.1, 0); p.closePath(); });   // 돌 아궁이
    c.strokeStyle = "rgba(70,62,54,0.55)"; c.lineWidth = l * 0.45; c.beginPath(); for (const [a, b] of [[-0.5, -0.45], [0.3, -0.45], [-0.1, -0.9]]) { c.moveTo(uu * a, uu * b); c.lineTo(uu * a, uu * (b + 0.45)); } c.moveTo(-uu * 1.3, -uu * 0.45); c.lineTo(uu * 1.1, -uu * 0.45); c.stroke();
    c.fillStyle = "#2a1a10"; c.beginPath(); c.arc(-uu * 0.1, -uu * 0.05, uu * 0.32, Math.PI, 0); c.fill();   // 아궁이 구멍
    inked(c, "#5a4632", l, (p) => p.rect(-uu * 1.25, -uu * 2.1, uu * 0.22, uu * 1.25));   // 기둥
    inked(c, "#5a4632", l, (p) => p.rect(uu * 0.85, -uu * 2.1, uu * 0.22, uu * 1.25));
    inked(c, "#2e2c2a", l, (p) => { p.moveTo(-uu * 1.0, -uu * 1.95); p.lineTo(uu * 0.8, -uu * 1.95); p.quadraticCurveTo(uu * 1.15, -uu * 1.55, uu * 0.8, -uu * 1.15); p.lineTo(-uu * 1.0, -uu * 1.15); p.quadraticCurveTo(-uu * 1.35, -uu * 1.55, -uu * 1.0, -uu * 1.95); p.closePath(); });   // 쇠통
    c.fillStyle = "rgba(255,255,255,0.22)"; c.fillRect(-uu * 0.9, -uu * 1.88, uu * 1.6, uu * 0.12);
    c.strokeStyle = "#1a1816"; c.lineWidth = l * 0.6; c.beginPath(); for (const a of [-0.4, 0.2]) { c.moveTo(uu * a, -uu * 1.95); c.lineTo(uu * a, -uu * 1.15); } c.stroke();   // 쇠테
    inked(c, "#c8b48a", l * 0.7, (p) => { p.moveTo(-uu * 2.1, -uu * 1.8); p.lineTo(-uu * 1.2, -uu * 1.75); p.lineTo(-uu * 1.2, -uu * 1.3); p.lineTo(-uu * 2.1, -uu * 0.6); p.closePath(); });   // 철망 자루
    c.strokeStyle = "rgba(90,70,40,0.6)"; c.lineWidth = l * 0.35; c.beginPath(); for (let k = 1; k < 4; k++) { c.moveTo(-uu * (2.1 - k * 0.22), -uu * (1.8 - k * 0.0)); c.lineTo(-uu * (2.1 - k * 0.22), -uu * (0.6 + k * 0.17)); } c.stroke();
  });
  const t = (st[5] || {})["돎"] || 0, on = t > 0;
  const sh = on && t < 3 ? Math.sin(now / 30) * u * 0.05 : 0;
  blit(base, x + sh, y);
  const a = on ? now / 220 : 0.6, cx = x + u * 1.25 + sh, cy = y - u * 1.55;   // 손잡이
  g.strokeStyle = "#3a2a1a"; g.lineWidth = lw * 1.1; g.beginPath(); g.moveTo(cx - u * 0.2, cy); g.lineTo(cx, cy); g.lineTo(cx + Math.cos(a) * u * 0.45, cy + Math.sin(a) * u * 0.45); g.stroke();
  g.fillStyle = "#8a5a32"; g.beginPath(); g.arc(cx + Math.cos(a) * u * 0.45, cy + Math.sin(a) * u * 0.45, u * 0.09, 0, TAU); g.fill();
  if (on) {
    g.fillStyle = `rgba(255,${120 + Math.floor(Math.sin(now / 80) * 30)},50,0.9)`; g.beginPath(); g.arc(x - u * 0.1, y - u * 0.12, u * 0.2, Math.PI, 0); g.fill();   // 불씨
    for (let k = 0; k < 3; k++) { const q = ((now / 1300 + k / 3 + st[0] * 0.17) % 1); g.fillStyle = `rgba(120,110,100,${0.4 * (1 - q)})`; g.beginPath(); g.arc(x + u * 0.9 + Math.sin(q * 5 + k) * u * 0.2, y - u * 0.9 - q * u * 1.6, u * (0.12 + q * 0.25), 0, TAU); g.fill(); }
  }
  if ((st[5] || {})["뻥튀기"]) { g.fillStyle = "#f4ecd8"; for (let k = 0; k < 7; k++) { g.beginPath(); g.arc(x - u * 1.75 + hash(st[0], k) * u * 0.5, y - u * 0.75 - hash(st[0], k + 9) * u * 0.6, u * 0.11, 0, TAU); g.fill(); } }   // 자루 속 뻥튀기
}
function drawGeumgo(st, x, y, u, lw, g, now) {   // 407장 금고: 돌로 두껍게 쌓은 작은 집, 쇠문에 둥근 다이얼과 자물쇠, 처마 밑 현판
  const base = cachedSprite("geumgo407", 4.2, 4.6, 2.1, 4.3, (c, uu) => {
    const l = lineW(uu);
    groundShadow(c, 0, 0, uu * 1.9, uu * 0.42);
    inked(c, "#b3ab9c", l, (p) => p.rect(-uu * 1.6, -uu * 2.6, uu * 3.2, uu * 2.6));   // 돌벽
    c.strokeStyle = "rgba(80,72,62,0.5)"; c.lineWidth = l * 0.45; c.beginPath();
    for (let k = 1; k < 5; k++) { const yy = -k * uu * 0.52; c.moveTo(-uu * 1.6, yy); c.lineTo(uu * 1.6, yy); for (let j = -3; j <= 3; j++) { const xx = (j + (k % 2 ? 0.5 : 0)) * uu * 0.55; if (Math.abs(xx) < uu * 1.55) { c.moveTo(xx, yy); c.lineTo(xx, yy + uu * 0.52); } } }
    c.stroke();
    inked(c, "#4a4f55", l, (p) => { p.moveTo(-uu * 1.95, -uu * 2.55); p.lineTo(-uu * 1.5, -uu * 3.35); p.lineTo(uu * 1.5, -uu * 3.35); p.lineTo(uu * 1.95, -uu * 2.55); p.closePath(); });   // 검은 기와 지붕
    c.strokeStyle = "rgba(255,255,255,0.18)"; c.lineWidth = l * 0.5; c.beginPath(); for (let j = -5; j <= 5; j++) { c.moveTo(j * uu * 0.32, -uu * 2.58); c.lineTo(j * uu * 0.27, -uu * 3.3); } c.stroke();
    inked(c, "#5a3a1c", l * 0.8, (p) => p.rect(-uu * 0.75, -uu * 3.15, uu * 1.5, uu * 0.5));   // 현판
    c.fillStyle = "#f2e2b0"; c.font = `bold ${uu * 0.36}px sans-serif`; c.textAlign = "center"; c.textBaseline = "middle"; c.fillText("금고", 0, -uu * 2.9);
    inked(c, "#6f767c", l, (p) => p.rect(-uu * 0.62, -uu * 1.95, uu * 1.24, uu * 1.95));   // 쇠문
    c.strokeStyle = "rgba(30,30,30,0.5)"; c.lineWidth = l * 0.5; c.beginPath(); c.moveTo(-uu * 0.62, -uu * 1.3); c.lineTo(uu * 0.62, -uu * 1.3); c.moveTo(-uu * 0.62, -uu * 0.6); c.lineTo(uu * 0.62, -uu * 0.6); c.stroke();
    c.fillStyle = "#3a3d40"; for (const [rx, ry] of [[-0.5, -1.8], [0.5, -1.8], [-0.5, -0.15], [0.5, -0.15]]) { c.beginPath(); c.arc(rx * uu, ry * uu, uu * 0.05, 0, TAU); c.fill(); }   // 징
    inked(c, "#c9a24a", l * 0.7, (p) => p.arc(-uu * 0.12, -uu * 1.05, uu * 0.26, 0, TAU));   // 다이얼
    c.strokeStyle = "#5a4520"; c.lineWidth = l * 0.4; c.beginPath(); for (let k = 0; k < 8; k++) { const a = k / 8 * TAU; c.moveTo(-uu * 0.12 + Math.cos(a) * uu * 0.17, -uu * 1.05 + Math.sin(a) * uu * 0.17); c.lineTo(-uu * 0.12 + Math.cos(a) * uu * 0.24, -uu * 1.05 + Math.sin(a) * uu * 0.24); } c.stroke();
    inked(c, "#8a6a2a", l * 0.6, (p) => { p.rect(uu * 0.3, -uu * 1.0, uu * 0.2, uu * 0.24); });   // 자물쇠
    c.strokeStyle = "#8a6a2a"; c.lineWidth = l * 0.5; c.beginPath(); c.arc(uu * 0.4, -uu * 1.0, uu * 0.08, Math.PI, 0); c.stroke();
    inked(c, "#8a8478", l * 0.7, (p) => p.rect(-uu * 0.9, -uu * 0.12, uu * 1.8, uu * 0.12));   // 댓돌
  });
  blit(base, x, y);
}
function drawSigyetap(st, x, y, u, lw, g, now) {   // 403장 시계탑: 돌을 쌓은 네모난 탑, 꼭대기 둥근 시계판(유리), 지붕 위 구리 종. 바늘은 이 땅의 시각을 가리킨다
  const base = cachedSprite("sigyetap403", 5.0, 11.0, 2.5, 10.6, (c, uu) => {
    const l = lineW(uu);
    groundShadow(c, 0, 0, uu * 1.9, uu * 0.45);
    inked(c, "#a9a397", l, (p) => { p.moveTo(-uu * 1.6, 0); p.lineTo(-uu * 1.25, -uu * 7.0); p.lineTo(uu * 1.25, -uu * 7.0); p.lineTo(uu * 1.6, 0); p.closePath(); });   // 탑
    c.strokeStyle = "rgba(80,72,62,0.55)"; c.lineWidth = l * 0.45; c.beginPath();
    for (let k = 1; k < 10; k++) { const yy = -k * uu * 0.7, w = 1.6 - (1.6 - 1.25) * k / 10; c.moveTo(-uu * w, yy); c.lineTo(uu * w, yy); for (let j = -1; j <= 1; j++) { const xx = (j + (k % 2 ? 0.5 : 0)) * uu * 0.9; if (Math.abs(xx) < uu * w) { c.moveTo(xx, yy); c.lineTo(xx, yy + uu * 0.7); } } }
    c.stroke();
    inked(c, "#5a3a1c", l, (p) => p.rect(-uu * 0.45, -uu * 1.4, uu * 0.9, uu * 1.4));   // 문
    inked(c, "#8a8478", l, (p) => p.rect(-uu * 1.45, -uu * 8.7, uu * 2.9, uu * 1.8));   // 시계칸
    inked(c, "#6b3a2a", l, (p) => { p.moveTo(-uu * 1.75, -uu * 8.6); p.lineTo(0, -uu * 10.0); p.lineTo(uu * 1.75, -uu * 8.6); p.closePath(); });   // 지붕
    inked(c, "#c8843a", l * 0.8, (p) => { p.moveTo(-uu * 0.32, -uu * 9.15); p.quadraticCurveTo(-uu * 0.3, -uu * 9.65, 0, -uu * 9.7); p.quadraticCurveTo(uu * 0.3, -uu * 9.65, uu * 0.32, -uu * 9.15); p.closePath(); });   // 구리 종
  });
  blit(base, x, y);
  const cx = x, cy = y - u * 7.8, R = u * 0.82;
  g.fillStyle = "#f4efdc"; g.strokeStyle = THEME.ink; g.lineWidth = Math.max(1, lw); g.beginPath(); g.arc(cx, cy, R, 0, TAU); g.fill(); g.stroke();
  g.strokeStyle = "#5a3a1c"; g.lineWidth = Math.max(1, lw * 0.5); g.beginPath(); for (let k = 0; k < 12; k++) { const a = k * TAU / 12; g.moveTo(cx + Math.cos(a) * R * 0.8, cy + Math.sin(a) * R * 0.8); g.lineTo(cx + Math.cos(a) * R * 0.93, cy + Math.sin(a) * R * 0.93); } g.stroke();
  const m = S.snaps[S.snaps.length - 1], mins = m ? (m.tod / 3600) * 1440 + 360 : 0, hA = ((mins / 60) % 12) / 12 * TAU - TAU / 4, mA = (mins % 60) / 60 * TAU - TAU / 4;
  g.strokeStyle = "#2a1e14"; g.lineCap = "round"; g.lineWidth = Math.max(1.5, lw * 1.1); g.beginPath(); g.moveTo(cx, cy); g.lineTo(cx + Math.cos(hA) * R * 0.48, cy + Math.sin(hA) * R * 0.48); g.stroke();
  g.lineWidth = Math.max(1, lw * 0.7); g.beginPath(); g.moveTo(cx, cy); g.lineTo(cx + Math.cos(mA) * R * 0.75, cy + Math.sin(mA) * R * 0.75); g.stroke();
  g.fillStyle = "rgba(255,255,255,0.35)"; g.beginPath(); g.ellipse(cx - R * 0.35, cy - R * 0.4, R * 0.22, R * 0.12, -0.6, 0, TAU); g.fill();   // 유리 반짝
}

function drawGicha(st, x, y, u, lw, g, now) {   // 400장 정거장: 돌 승강장, 침목 위 쇠 철길 두 줄, 그 위에 작은 증기 기관차(초록 솥, 붉은 바퀴, 굴뚝 김)
  const base = cachedSprite("gicha400", 8.4, 5.4, 4.2, 4.6, (c, uu) => {
    const l = lineW(uu);
    groundShadow(c, 0, 0, uu * 3.6, uu * 0.5);
    inked(c, "#a9a397", l, (p) => p.rect(-uu * 3.8, -uu * 0.05, uu * 7.6, uu * 0.45));   // 승강장 돌
    c.strokeStyle = "rgba(80,70,60,0.5)"; c.lineWidth = l * 0.45; c.beginPath(); for (let i = -3; i <= 3; i++) { c.moveTo(i * uu * 1.05, -uu * 0.05); c.lineTo(i * uu * 1.05, uu * 0.4); } c.stroke();
    c.fillStyle = "#6b4a2a"; for (let i = -7; i <= 7; i++) c.fillRect(i * uu * 0.5 - uu * 0.09, -uu * 0.42, uu * 0.18, uu * 0.42);   // 침목
    c.strokeStyle = "#70777f"; c.lineWidth = l * 1.1; c.beginPath(); c.moveTo(-uu * 4.0, -uu * 0.36); c.lineTo(uu * 4.0, -uu * 0.36); c.moveTo(-uu * 4.0, -uu * 0.1); c.lineTo(uu * 4.0, -uu * 0.1); c.stroke();   // 철길
    inked(c, "#3f6b4a", l, (p) => { p.rect(-uu * 1.9, -uu * 1.75, uu * 2.4, uu * 1.05); });   // 솥 몸통
    inked(c, "#36583f", l * 0.8, (p) => p.ellipse(-uu * 1.9, -uu * 1.22, uu * 0.22, uu * 0.52, 0, 0, TAU));   // 솥 앞
    inked(c, "#7a3a2a", l, (p) => p.rect(uu * 0.45, -uu * 2.45, uu * 1.35, uu * 1.75));   // 운전칸
    inked(c, "#cfe3ea", l * 0.6, (p) => p.rect(uu * 0.7, -uu * 2.2, uu * 0.85, uu * 0.55));   // 창
    inked(c, "#2f3236", l, (p) => p.rect(uu * 0.3, -uu * 2.62, uu * 1.65, uu * 0.2));   // 지붕
    inked(c, "#2f3236", l, (p) => { p.moveTo(-uu * 1.55, -uu * 1.75); p.lineTo(-uu * 1.7, -uu * 2.6); p.lineTo(-uu * 1.1, -uu * 2.6); p.lineTo(-uu * 1.25, -uu * 1.75); p.closePath(); });   // 굴뚝
    c.strokeStyle = "#c8a040"; c.lineWidth = l * 0.7; c.beginPath(); c.moveTo(-uu * 1.9, -uu * 1.55); c.lineTo(uu * 0.45, -uu * 1.55); c.stroke();   // 놋쇠 띠
    inked(c, "#c8a040", l * 0.6, (p) => p.ellipse(-uu * 0.4, -uu * 1.9, uu * 0.18, uu * 0.14, 0, 0, TAU));   // 기적
  });
  blit(base, x, y);
  const rot = now / 900;
  for (const wx of [-1.45, -0.55, 0.9]) {   // 바퀴
    g.fillStyle = "#a8382a"; g.strokeStyle = THEME.ink; g.lineWidth = Math.max(1, lw * 0.8); g.beginPath(); g.arc(x + wx * u, y - u * 0.62, u * 0.34, 0, TAU); g.fill(); g.stroke();
    g.strokeStyle = "rgba(40,20,10,0.7)"; g.lineWidth = Math.max(1, lw * 0.4); g.beginPath(); for (let k = 0; k < 2; k++) { const a = rot + k * Math.PI / 2; g.moveTo(x + wx * u + Math.cos(a) * u * 0.3, y - u * 0.62 + Math.sin(a) * u * 0.3); g.lineTo(x + wx * u - Math.cos(a) * u * 0.3, y - u * 0.62 - Math.sin(a) * u * 0.3); } g.stroke();
  }
  for (let i = 0; i < 3; i++) { const t = (now / 1400 + i / 3) % 1; g.fillStyle = `rgba(240,240,240,${0.55 * (1 - t)})`; g.beginPath(); g.arc(x - u * 1.4 - t * u * 0.8, y - u * (2.75 + t * 1.4), u * (0.2 + t * 0.35), 0, TAU); g.fill(); }
}

function drawDwitgan(st, x, y, u, lw, g, now) {   // 397장 뒷간: 돌을 두른 낮은 받침, 거적 벽 세 면, 앞은 거적 문발, 위로 이엉 고깔 지붕. 똥이 차면 파리가 맴돈다
  const fi = st[5] || {}, dung = fi["똥"] || 0;
  const base = cachedSprite("dwitgan397", 4.6, 5.6, 2.3, 5.2, (c, uu) => {
    const l = lineW(uu);
    groundShadow(c, 0, 0, uu * 1.6, uu * 0.35);
    for (let i = -3; i <= 3; i++) inked(c, i % 2 ? "#9a968c" : "#b3aea2", l * 0.7, (p) => p.ellipse(i * uu * 0.42, -uu * 0.05 + Math.abs(i) * uu * 0.02, uu * 0.26, uu * 0.17, 0, 0, TAU));   // 돌 받침
    inked(c, "#c9a96a", l, (p) => p.rect(-uu * 1.25, -uu * 2.55, uu * 2.5, uu * 2.35));   // 거적 벽
    c.strokeStyle = "rgba(120,85,40,0.55)"; c.lineWidth = l * 0.45; c.beginPath(); for (let k = 1; k < 7; k++) { c.moveTo(-uu * 1.25, -uu * 0.2 - k * uu * 0.33); c.lineTo(uu * 1.25, -uu * 0.2 - k * uu * 0.33); } c.stroke();
    inked(c, "#8a6a38", l * 0.8, (p) => p.rect(-uu * 0.5, -uu * 2.15, uu * 1.0, uu * 1.95));   // 문발
    c.strokeStyle = "rgba(70,45,20,0.6)"; c.lineWidth = l * 0.45; c.beginPath(); for (let k = -2; k <= 2; k++) { c.moveTo(k * uu * 0.2, -uu * 2.15); c.lineTo(k * uu * 0.2, -uu * 0.22); } c.stroke();
    c.strokeStyle = "#5a3a1c"; c.lineWidth = l * 1.1; c.beginPath(); c.moveTo(-uu * 1.3, -uu * 0.2); c.lineTo(-uu * 1.3, -uu * 2.6); c.moveTo(uu * 1.3, -uu * 0.2); c.lineTo(uu * 1.3, -uu * 2.6); c.stroke();   // 기둥
    inked(c, "#d8bb72", l, (p) => { p.moveTo(-uu * 1.85, -uu * 2.4); p.quadraticCurveTo(-uu * 0.7, -uu * 3.3, 0, -uu * 4.6); p.quadraticCurveTo(uu * 0.7, -uu * 3.3, uu * 1.85, -uu * 2.4); p.quadraticCurveTo(0, -uu * 2.2, -uu * 1.85, -uu * 2.4); p.closePath(); });   // 이엉 지붕
    c.strokeStyle = "rgba(130,95,40,0.6)"; c.lineWidth = l * 0.45; c.beginPath(); for (let i = -3; i <= 3; i++) { c.moveTo(0, -uu * 4.5); c.lineTo(i * uu * 0.55, -uu * (2.35 + Math.abs(i) * 0.02)); } c.stroke();
    c.strokeStyle = "#6b4a2a"; c.lineWidth = l * 0.8; c.beginPath(); c.moveTo(-uu * 0.15, -uu * 4.55); c.lineTo(uu * 0.05, -uu * 4.95); c.stroke();   // 꼭지
  });
  blit(base, x, y);
  if (dung >= ((S.balance || {})["dg.per"] ?? 2)) {   // 파리
    g.fillStyle = "#1e1a16";
    for (let k = 0; k < 3; k++) { const a = now / (260 + k * 70) + k * 2.1; g.beginPath(); g.arc(x + u * (1.4 + Math.cos(a) * 0.45), y - u * (1.2 + Math.sin(a * 1.3) * 0.35), Math.max(1, u * 0.06), 0, TAU); g.fill(); }
  }
}

function drawChugeum(st, x, y, u, lw, g, now) {   // 392장 축음기: 낮은 나무 다리 탁자 위 나무 상자, 위에 토기 판, 옆으로 굽은 구리 나팔. 돌면 판이 돌고 음표가 떠오른다
  const fi = st[5] || {}, on = (fi["돎"] || 0) > 0;
  const base = cachedSprite("chugeum392", 4.4, 4.6, 2.0, 4.2, (c, uu) => {
    const l = lineW(uu);
    groundShadow(c, 0, 0, uu * 1.4, uu * 0.3);
    c.strokeStyle = "#5a3a1c"; c.lineWidth = l * 1.2; c.beginPath(); c.moveTo(-uu * 0.9, 0); c.lineTo(-uu * 0.8, -uu * 0.9); c.moveTo(uu * 0.9, 0); c.lineTo(uu * 0.8, -uu * 0.9); c.stroke();   // 다리
    inked(c, "#8a5a2e", l, (p) => p.rect(-uu * 1.1, -uu * 1.9, uu * 2.2, uu * 1.0));   // 상자
    c.strokeStyle = "rgba(60,35,15,0.5)"; c.lineWidth = l * 0.5; c.beginPath(); c.rect(-uu * 0.9, -uu * 1.75, uu * 1.8, uu * 0.7); c.stroke();
    c.strokeStyle = "#c8a040"; c.lineWidth = l * 0.9; c.beginPath(); c.moveTo(uu * 1.1, -uu * 1.4); c.lineTo(uu * 1.45, -uu * 1.4); c.stroke();   // 태엽 손잡이
  });
  blit(base, x, y);
  const da = on ? now / 220 : 0;
  g.fillStyle = "#2c2622"; g.strokeStyle = "#1a1512"; g.lineWidth = Math.max(1, lw * 0.6); g.beginPath(); g.ellipse(x - u * 0.15, y - u * 1.98, u * 0.85, u * 0.28, 0, 0, TAU); g.fill(); g.stroke();   // 판
  g.strokeStyle = "rgba(200,190,170,0.5)"; g.beginPath(); g.moveTo(x - u * 0.15, y - u * 1.98); g.lineTo(x - u * 0.15 + Math.cos(da) * u * 0.7, y - u * 1.98 + Math.sin(da) * u * 0.22); g.stroke();   // 판의 빛 (돈다)
  g.fillStyle = "#b5432e"; g.beginPath(); g.ellipse(x - u * 0.15, y - u * 1.98, u * 0.18, u * 0.07, 0, 0, TAU); g.fill();
  g.strokeStyle = "#8a6a30"; g.lineWidth = Math.max(1, lw * 1.1); g.beginPath(); g.moveTo(x + u * 0.55, y - u * 1.95); g.quadraticCurveTo(x + u * 0.8, y - u * 2.7, x + u * 0.2, y - u * 3.0); g.stroke();   // 나팔 목
  g.fillStyle = "#d09a48"; g.strokeStyle = "#5a3a1c"; g.beginPath(); g.moveTo(x + u * 0.2, y - u * 3.0); g.lineTo(x - u * 0.9, y - u * 3.9); g.quadraticCurveTo(x - u * 1.25, y - u * 3.1, x - u * 0.55, y - u * 2.5); g.closePath(); g.fill(); g.stroke();   // 구리 나팔
  g.fillStyle = "rgba(90,50,20,0.55)"; g.beginPath(); g.ellipse(x - u * 0.85, y - u * 3.25, u * 0.22, u * 0.62, -0.7, 0, TAU); g.fill();
  if (on) for (let i = 0; i < 3; i++) { const t = (now / 1500 + i / 3) % 1; g.fillStyle = `rgba(60,40,30,${0.8 * (1 - t)})`; g.font = `${Math.round(u * (0.7 + t * 0.3))}px sans-serif`; g.fillText(i % 2 ? "♪" : "♫", x - u * (1.2 + t * 0.9) + Math.sin(t * 6 + i) * u * 0.3, y - u * (3.6 + t * 2.0)); }   // 음표
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 9) worldLabel(`축음기 · ${on ? `노래가 흐른다 ${Math.ceil((fi["돎"] || 0) / 60)}분` : "조용하다"}`, x, y - u * 4.4, u, "#f3ead8");
}
function drawRadiator(st, x, y, u, lw, g, now) {   // 391장 라디에이터: 돌 받침 위 주름진 쇠 관 여섯 골, 옆으로 구리 관이 땅으로 들어간다. 달아오르면 붉은 기와 아지랑이
  const on = !!(st[5] || {})["따뜻"];
  const base = cachedSprite("radiator391", 4.2, 3.6, 2.1, 3.3, (c, uu) => {
    const l = lineW(uu);
    groundShadow(c, 0, 0, uu * 1.7, uu * 0.35);
    inked(c, "#9a9488", l * 0.8, (p) => p.rect(-uu * 1.5, -uu * 0.35, uu * 3.0, uu * 0.4));   // 돌 받침
    for (let k = 0; k < 6; k++) inked(c, "#6f777f", l * 0.8, (p) => { const x0 = -uu * 1.3 + k * uu * 0.45; p.moveTo(x0, -uu * 0.35); p.lineTo(x0, -uu * 2.3); p.quadraticCurveTo(x0 + uu * 0.18, -uu * 2.55, x0 + uu * 0.36, -uu * 2.3); p.lineTo(x0 + uu * 0.36, -uu * 0.35); p.closePath(); });   // 주름 골
    c.strokeStyle = "rgba(255,255,255,0.25)"; c.lineWidth = l * 0.5; c.beginPath(); for (let k = 0; k < 6; k++) { const x0 = -uu * 1.2 + k * uu * 0.45; c.moveTo(x0, -uu * 0.5); c.lineTo(x0, -uu * 2.15); } c.stroke();
    c.strokeStyle = "#b87333"; c.lineWidth = l * 1.4; c.beginPath(); c.moveTo(uu * 1.4, -uu * 0.9); c.lineTo(uu * 1.85, -uu * 0.9); c.lineTo(uu * 1.85, uu * 0.05); c.stroke();   // 구리 관
  });
  blit(base, x, y);
  if (on) {
    const a = 0.18 + Math.sin(now / 500 + st[0]) * 0.06; g.fillStyle = `rgba(230,80,40,${a})`; g.fillRect(x - u * 1.3, y - u * 2.35, u * 2.6, u * 2.0);
    g.strokeStyle = "rgba(255,230,200,0.35)"; g.lineWidth = Math.max(1, lw * 0.6); g.beginPath(); for (let k = 0; k < 3; k++) { const t = (now / 900 + k / 3) % 1, xx = x - u * 0.8 + k * u * 0.8; g.moveTo(xx, y - u * (2.5 + t)); g.quadraticCurveTo(xx + u * 0.2, y - u * (2.8 + t), xx, y - u * (3.1 + t)); } g.stroke();   // 아지랑이
  }
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 9) worldLabel(`라디에이터 · ${on ? "뜨끈하다" : "식어 있다 (증기기관이 돌아야)"}`, x, y - u * 3.6, u, "#f3ead8");
}
function drawNakyeop(st, x, y, u, lw, g, now) {   // 813장 낙엽 더미: 쌓을수록 높아지는 울긋불긋 잎 무더기, 꼭대기 잎이 바람에 팔랑
  const n = ((st[5] || {})["낙엽"]) || 0, k = Math.min(1, n / 30), R = u * (0.9 + 1.1 * k), H = u * (0.35 + 1.2 * k), t = now / 1000;
  groundShadow(g, x, y, R * 1.1, R * 0.3);
  inked(g, "#9a5a24", lw * 0.8, (c) => { c.moveTo(x - R, y); c.quadraticCurveTo(x - R * 0.6, y - H * 1.1, x, y - H); c.quadraticCurveTo(x + R * 0.6, y - H * 1.1, x + R, y); c.closePath(); });   // 더미 몸
  const C = ["#d8433a", "#e8902a", "#f0c040", "#b8641e", "#c0392b", "#d9a032"], m = 10 + Math.round(26 * k);
  for (let i = 0; i < m; i++) { const a = ((i * 37) % 100) / 100, b2 = ((i * 61) % 100) / 100, px = x - R * 0.9 + a * R * 1.8, top = H * (1 - Math.pow((px - x) / R, 2)), py = y - b2 * top * 0.95, rot = i * 1.7 + (b2 > 0.8 ? Math.sin(t * 3 + i) * 0.4 : 0);
    g.save(); g.translate(px, py); g.rotate(rot); g.fillStyle = C[i % C.length]; g.beginPath(); g.ellipse(0, 0, u * 0.17, u * 0.08, 0, 0, TAU); g.fill(); g.strokeStyle = "rgba(80,40,10,0.5)"; g.lineWidth = Math.max(0.6, lw * 0.4); g.beginPath(); g.moveTo(-u * 0.15, 0); g.lineTo(u * 0.15, 0); g.stroke(); g.restore(); }
  for (let i = 0; i < 3; i++) { const ph = (t * 0.4 + i / 3) % 1, px = x + Math.sin(t * 1.3 + i * 2) * R * 0.6, py = y - H - u * 0.2 - ph * u * 1.2; g.save(); g.globalAlpha = 1 - ph; g.translate(px, py); g.rotate(t * 2 + i); g.fillStyle = C[i + 1]; g.beginPath(); g.ellipse(0, 0, u * 0.15, u * 0.07, 0, 0, TAU); g.fill(); g.restore(); }   // 팔랑이는 잎
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 8) worldLabel(`낙엽 더미 (${n})`, x, y - H - u * 1.6, u, "#f3ead8");
}
function drawCheolbong(st, x, y, u, lw, g, now) {   // 854장 철봉: 기둥 둘에 쇠막대, 매달리면 막대 아래 사람 손
  const w = u * 1.4, h = u * 2.6;
  groundShadow(g, x, y, w * 1.1, u * 0.18);
  for (const sx of [x - w, x + w]) inked(g, "#7a5430", lw, (c) => c.rect(sx - u * 0.12, y - h, u * 0.24, h));
  g.strokeStyle = "#2e2a26"; g.lineWidth = Math.max(2, u * 0.16); g.lineCap = "round"; g.beginPath(); g.moveTo(x - w, y - h + u * 0.15); g.lineTo(x + w, y - h + u * 0.15); g.stroke();
  g.strokeStyle = "rgba(220,225,230,0.6)"; g.lineWidth = Math.max(1, u * 0.05); g.beginPath(); g.moveTo(x - w * 0.9, y - h + u * 0.1); g.lineTo(x + w * 0.9, y - h + u * 0.1); g.stroke();
  g.lineCap = "butt";
}
function drawIjeongpyo(st, x, y, u, lw, g, now) {   // 853장 이정표: 말뚝에 판자 팔, 가리키는 쪽으로 뾰족, 곁이면 이름·거리
  const q = ((S.me && S.me.ijp) || []).find((q) => q[0] === st[0]), arms = q ? q[1] : [];
  groundShadow(g, x, y, u * 0.35, u * 0.12);
  inked(g, "#7a5430", lw, (c) => c.rect(x - u * 0.1, y - u * 2.3, u * 0.2, u * 2.3));
  inked(g, "#9a7448", lw * 0.7, (c) => c.ellipse(x, y - u * 2.3, u * 0.1, u * 0.05, 0, 0, TAU));
  const near = S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 10;
  (arms.length ? arms : [["", 0, 0]]).forEach((a, i) => {
    const ay = y - u * (2.0 - i * 0.45), dir = Math.cos(a[1]) >= 0 ? 1 : -1, L = u * 1.1, h = u * 0.32;
    inked(g, i % 2 ? "#c8a678" : "#d6b688", lw * 0.8, (c) => { c.moveTo(x - dir * u * 0.1, ay - h / 2); c.lineTo(x + dir * L, ay - h / 2); c.lineTo(x + dir * (L + h * 0.6), ay); c.lineTo(x + dir * L, ay + h / 2); c.lineTo(x - dir * u * 0.1, ay + h / 2); c.closePath(); });
    g.strokeStyle = "#3a2a1a"; g.lineWidth = Math.max(1, u * 0.04); g.beginPath(); for (let k = 0; k < 4; k++) { const sx = x + dir * u * (0.15 + k * 0.22); g.moveTo(sx, ay - h * 0.2); g.lineTo(sx + dir * u * 0.1, ay + h * 0.15); } g.stroke();   // 먹 글씨 자국
    if (near && a[0]) worldLabel(`${a[0]} ${a[2] >= 1000 ? (a[2] / 1000).toFixed(1) + "km" : a[2] + "m"}`, x + dir * (L + u * 1.3), ay + u * 0.1, u * 0.8, "#f3ead8");
  });
}
function drawSeonang(st, x, y, u, lw, g, now) {   // 811장 서낭당: 얹을수록 커지는 원뿔 돌무더기, 곁 나무에 매단 오색 끈이 바람에 나부낌
  u *= 1.35; const n = Math.max(8, ((st[5] || {})["돌"]) || 8), k = Math.min(1, (n - 8) / 52), R = u * (0.9 + 0.8 * k), H = u * (1.0 + 1.1 * k), t = now / 1000;
  groundShadow(g, x, y, R * 1.15, R * 0.32);
  const tx = x + R * 0.9;   // 곁 나무 (휜 가지)
  inked(g, "#6a4424", lw, (c) => { c.moveTo(tx - u * 0.12, y); c.quadraticCurveTo(tx - u * 0.2, y - u * 1.6, tx + u * 0.05, y - u * 2.9); c.lineTo(tx + u * 0.2, y - u * 2.85); c.quadraticCurveTo(tx + u * 0.05, y - u * 1.6, tx + u * 0.14, y); c.closePath(); });
  g.strokeStyle = "#6a4424"; g.lineWidth = lw * 1.6; g.beginPath(); g.moveTo(tx, y - u * 2.2); g.quadraticCurveTo(tx - u * 0.8, y - u * 2.6, tx - u * 1.4, y - u * 2.4); g.moveTo(tx + u * 0.1, y - u * 2.5); g.quadraticCurveTo(tx + u * 0.6, y - u * 2.9, tx + u * 1.0, y - u * 2.8); g.stroke();
  g.strokeStyle = "#8a6a40"; g.lineWidth = lw * 0.6; g.beginPath(); g.moveTo(tx - u * 1.3, y - u * 2.35); g.quadraticCurveTo(tx - u * 0.3, y - u * 2.0, tx + u * 0.9, y - u * 2.7); g.stroke();   // 맨 끈
  const C = ["#d8433a", "#f0c040", "#3a78c8", "#f4f0e6", "#3a9a5a"];
  for (let i = 0; i < 7; i++) { const f = i / 6, ax = tx - u * 1.3 + f * u * 2.2, ay = y - u * (2.35 - f * 0.35) + Math.sin(f * 3.1) * u * 0.18, sw = Math.sin(t * 2.4 + i * 1.3) * u * 0.16;
    g.strokeStyle = C[i % 5]; g.lineWidth = Math.max(1.5, u * 0.11); g.beginPath(); g.moveTo(ax, ay); g.quadraticCurveTo(ax + sw, ay + u * 0.35, ax + sw * 1.6 + u * 0.08, ay + u * 0.7); g.stroke(); }   // 오색 천 조각
  const rows = 3 + Math.round(3 * k);
  for (let r = 0; r < rows; r++) {   // 아래에서 위로 좁아지는 돌 켜
    const f = r / rows, w = R * (1 - f * 0.82), cy = y - H * f, m = Math.max(2, Math.round(w / (u * 0.36)));
    for (let j = 0; j < m; j++) { const sx = x - w + (j + 0.5) * (2 * w / m), h = ((r * 7 + j * 13) % 5) / 5, sz = u * (0.22 + 0.08 * h);
      inked(g, h > 0.5 ? "#a8a094" : "#8e877c", lw * 0.7, (c) => c.ellipse(sx, cy - sz * 0.5, sz * 1.15, sz * 0.75, (h - 0.5) * 0.6, 0, TAU)); }
  }
  inked(g, "#b4ada0", lw * 0.7, (c) => c.ellipse(x, y - H - u * 0.08, u * 0.2, u * 0.16, 0.3, 0, TAU));   // 꼭대기 돌
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 9) worldLabel(`서낭당 (돌 ${n})`, x, y - u * 3.4, u / 1.35, "#f3ead8");
}
function drawOeyanggan(st, x, y, u, lw, g, now) {   // 785장 외양간: 기둥 넷에 이엉 지붕, 앞에 통나무 구유, 안에 누렁소(송아지)
  const fi = st[5] || {}, cow = fi["소"] || 0, dung = fi["거름"] || 0;
  const base = cachedSprite("oeyang785", 6.0, 5.4, 3.0, 5.0, (c, uu) => {
    const l = lineW(uu);
    groundShadow(c, 0, 0, uu * 2.6, uu * 0.5);
    inked(c, "#d8c088", l * 0.6, (p) => p.rect(-uu * 2.3, -uu * 0.5, uu * 4.6, uu * 0.6));   // 짚 깐 바닥
    for (const lx of [-2.3, 2.1]) inked(c, "#7a5028", l, (p) => p.rect(uu * lx, -uu * 3.2, uu * 0.22, uu * 3.2));   // 기둥
    inked(c, "#c9a25a", l, (p) => { p.moveTo(-uu * 2.8, -uu * 3.0); p.quadraticCurveTo(0, -uu * 4.9, uu * 2.8, -uu * 3.0); p.lineTo(uu * 2.6, -uu * 2.7); p.lineTo(-uu * 2.6, -uu * 2.7); p.closePath(); });   // 이엉
    c.strokeStyle = "rgba(90,60,20,0.5)"; c.lineWidth = l * 0.5; c.beginPath(); for (let k = -4; k <= 4; k++) { c.moveTo(uu * k * 0.55, -uu * (3.9 - Math.abs(k) * 0.2)); c.lineTo(uu * k * 0.6, -uu * 2.8); } c.stroke();
    inked(c, "#8a5a2e", l, (p) => { p.moveTo(-uu * 1.6, -uu * 0.1); p.lineTo(uu * 0.4, -uu * 0.1); p.lineTo(uu * 0.3, uu * 0.35); p.lineTo(-uu * 1.5, uu * 0.35); p.closePath(); });   // 구유
  });
  blit(base, x, y);
  if (cow) {   // 안의 소: 꼬리를 흔들고 고개를 까딱
    const s = cow === 2 ? 1 : 0.7, bx = x + u * 0.5, by = y - u * 0.55, nod = Math.sin(now / 900) * u * 0.06 * s, tail = Math.sin(now / 400) * 0.4;
    g.save(); g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.8;
    g.fillStyle = cow === 2 ? "#b0702e" : "#c8904a";
    for (const lx of [-0.7, -0.35, 0.35, 0.7]) { g.fillRect(bx + lx * u * s - u * 0.08 * s, by, u * 0.16 * s, u * 0.55 * s); }
    g.beginPath(); g.ellipse(bx, by - u * 0.1 * s, u * 1.0 * s, u * 0.55 * s, 0, 0, TAU); g.fill(); g.stroke();
    g.beginPath(); g.moveTo(bx + u * 0.95 * s, by - u * 0.3 * s); g.quadraticCurveTo(bx + u * 1.3 * s, by + u * 0.1 * s, bx + u * (1.2 + tail * 0.2) * s, by + u * 0.4 * s); g.stroke();
    g.beginPath(); g.ellipse(bx - u * 1.05 * s, by - u * 0.45 * s + nod, u * 0.42 * s, u * 0.34 * s, -0.2, 0, TAU); g.fill(); g.stroke();
    g.fillStyle = "#f0d8b8"; g.beginPath(); g.ellipse(bx - u * 1.32 * s, by - u * 0.32 * s + nod, u * 0.16 * s, u * 0.13 * s, 0, 0, TAU); g.fill();
    g.fillStyle = THEME.ink; g.beginPath(); g.arc(bx - u * 1.05 * s, by - u * 0.55 * s + nod, u * 0.05 * s, 0, TAU); g.fill();
    if (cow === 2) { g.strokeStyle = "#e8d8b0"; g.lineWidth = lw * 1.4; g.beginPath(); g.moveTo(bx - u * 1.2 * s, by - u * 0.72 * s + nod); g.quadraticCurveTo(bx - u * 1.45 * s, by - u * 1.05 * s + nod, bx - u * 1.35 * s, by - u * 1.15 * s + nod); g.moveTo(bx - u * 0.85 * s, by - u * 0.72 * s + nod); g.quadraticCurveTo(bx - u * 0.75 * s, by - u * 1.05 * s + nod, bx - u * 0.62 * s, by - u * 1.12 * s + nod); g.stroke();
      g.fillStyle = "#e8c070"; g.beginPath(); g.arc(bx - u * 0.85 * s, by - u * 0.12 * s + nod, u * 0.1 * s, 0, TAU); g.fill(); }   // 뿔과 워낭
    g.restore();
  }
  if (dung > 0) { g.fillStyle = "#6a4a28"; for (let k = 0; k < Math.min(dung, 6); k++) { g.beginPath(); g.ellipse(x + u * (1.7 - k * 0.25), y - u * 0.05, u * 0.16, u * 0.08, 0, 0, TAU); g.fill(); } }
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 9) worldLabel("외양간", x, y - u * 5.0, u, "#f3ead8");
}
function drawPunggu(st, x, y, u, lw, g, now) {   // 783장 풍구: 네 다리 위 둥근 날개 통, 위 깔때기, 옆 바람 구멍, 돌아가는 손잡이
  const base = cachedSprite("punggu783", 4.4, 4.0, 2.2, 3.7, (c, uu) => {
    const l = lineW(uu);
    groundShadow(c, 0, 0, uu * 1.7, uu * 0.4);
    for (const lx of [-1.2, -0.6, 0.6, 1.2]) inked(c, "#7a5028", l, (p) => p.rect(uu * lx - uu * 0.1, -uu * 1.2, uu * 0.2, uu * 1.2));   // 다리
    inked(c, "#a8783e", l, (p) => p.rect(-uu * 1.5, -uu * 2.0, uu * 2.4, uu * 0.9));   // 몸통 상자
    inked(c, "#b88a4a", l, (p) => p.arc(-uu * 0.6, -uu * 2.1, uu * 0.95, 0, Math.PI * 2));   // 날개 통
    inked(c, "#c89a5a", l, (p) => { p.moveTo(uu * 0.3, -uu * 3.4); p.lineTo(uu * 1.3, -uu * 3.4); p.lineTo(uu * 0.95, -uu * 2.4); p.lineTo(uu * 0.65, -uu * 2.4); p.closePath(); });   // 깔때기
    inked(c, "#5a3a1c", l, (p) => p.rect(uu * 0.9, -uu * 1.95, uu * 0.75, uu * 0.55));   // 바람 구멍
    c.fillStyle = "#e8c860"; for (const [dx, dy] of [[1.75, -1.7], [1.95, -1.55], [2.1, -1.8]]) { c.beginPath(); c.ellipse(uu * dx, uu * dy, uu * 0.07, uu * 0.04, 0.4, 0, Math.PI * 2); c.fill(); }   // 날리는 쭉정이
  });
  blit(base, x, y);
  const a = now / 260, hx = x - u * 0.6, hy = y - u * 2.1;
  g.save(); g.strokeStyle = "#4a2e14"; g.lineWidth = lw * 1.4; g.lineCap = "round";
  g.beginPath(); g.moveTo(hx, hy); g.lineTo(hx + Math.cos(a) * u * 0.55, hy + Math.sin(a) * u * 0.55); g.stroke();
  g.fillStyle = "#6a4420"; g.beginPath(); g.arc(hx + Math.cos(a) * u * 0.55, hy + Math.sin(a) * u * 0.55, u * 0.1, 0, Math.PI * 2); g.fill();
  g.restore();
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 9) worldLabel("풍구", x, y - u * 3.8, u, "#f3ead8");
}
function drawSinmun(st, x, y, u, lw, g, now) {   // 389장 인쇄기: 나무 틀 두 기둥 위 들보, 가운데 쇠 나사와 손잡이, 아래 누름판과 먹 묻은 활자판, 곁에 마르는 신문 한 장
  const base = cachedSprite("sinmun389", 4.6, 5.0, 2.3, 4.6, (c, uu) => {
    const l = lineW(uu);
    groundShadow(c, 0, 0, uu * 1.9, uu * 0.4);
    inked(c, "#8a5a2e", l, (p) => p.rect(-uu * 1.5, -uu * 3.6, uu * 0.32, uu * 3.6));
    inked(c, "#8a5a2e", l, (p) => p.rect(uu * 1.18, -uu * 3.6, uu * 0.32, uu * 3.6));   // 기둥
    inked(c, "#7a4e26", l, (p) => p.rect(-uu * 1.65, -uu * 3.95, uu * 3.3, uu * 0.45));   // 들보
    inked(c, "#7a4e26", l, (p) => p.rect(-uu * 1.4, -uu * 1.25, uu * 2.8, uu * 0.5));   // 판대
    inked(c, "#2c2622", l * 0.7, (p) => p.rect(-uu * 0.9, -uu * 1.42, uu * 1.8, uu * 0.18));   // 먹 묻은 활자판
    c.strokeStyle = "#6b6f76"; c.lineWidth = l * 1.3; c.beginPath(); c.moveTo(0, -uu * 3.5); c.lineTo(0, -uu * 2.15); c.stroke();
    c.strokeStyle = "rgba(40,40,45,0.6)"; c.lineWidth = l * 0.5; c.beginPath(); for (let k = 0; k < 6; k++) { c.moveTo(-uu * 0.12, -uu * (3.4 - k * 0.2)); c.lineTo(uu * 0.12, -uu * (3.3 - k * 0.2)); } c.stroke();   // 나사 골
    inked(c, "#9aa0a8", l, (p) => p.rect(-uu * 0.95, -uu * 2.15, uu * 1.9, uu * 0.3));   // 누름판
    c.strokeStyle = "#5a3a1c"; c.lineWidth = l * 1.1; c.beginPath(); c.moveTo(-uu * 0.9, -uu * 3.0); c.lineTo(uu * 0.9, -uu * 2.85); c.stroke();   // 손잡이
    inked(c, "#f1ead8", l * 0.6, (p) => { p.moveTo(uu * 1.6, -uu * 0.15); p.lineTo(uu * 2.2, -uu * 0.3); p.lineTo(uu * 2.15, -uu * 1.15); p.lineTo(uu * 1.55, -uu * 1.0); p.closePath(); });   // 마르는 신문
    c.strokeStyle = "rgba(40,30,25,0.6)"; c.lineWidth = l * 0.35; c.beginPath(); for (let k = 0; k < 4; k++) { c.moveTo(uu * 1.65, -uu * (0.95 - k * 0.18)); c.lineTo(uu * 2.08, -uu * (1.05 - k * 0.18)); } c.stroke();
  });
  blit(base, x, y);
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 9) worldLabel("인쇄기 · 「선사 일보」", x, y - u * 4.6, u, "#f3ead8");
}
function drawDeungdae(st, x, y, u, lw, g, now) {   // 388장 등대: 아래가 넓은 둥근 돌탑, 흰 띠 둘, 꼭대기 유리 등롱과 고깔 지붕. 켜지면 등롱이 노랗게 빛나고 빛줄기가 빙빙 돈다
  const fi = st[5] || {}, on = !!fi["켜짐"];
  const base = cachedSprite("deungdae388", 4.0, 8.6, 2.0, 8.2, (c, uu) => {
    const l = lineW(uu);
    groundShadow(c, 0, 0, uu * 1.6, uu * 0.4);
    inked(c, "#a49c8e", l, (p) => { p.moveTo(-uu * 1.3, 0); p.lineTo(-uu * 0.75, -uu * 6.0); p.lineTo(uu * 0.75, -uu * 6.0); p.lineTo(uu * 1.3, 0); p.quadraticCurveTo(0, uu * 0.35, -uu * 1.3, 0); });   // 돌탑
    c.strokeStyle = "rgba(70,60,50,0.4)"; c.lineWidth = l * 0.5; c.beginPath();
    for (let r = 1; r < 6; r++) { const w0 = 1.3 - r * 0.092; c.moveTo(-uu * w0, -uu * r); c.quadraticCurveTo(0, -uu * (r - 0.2), uu * w0, -uu * r); for (let k = -1; k <= 1; k++) { const xx = (k + (r % 2) * 0.5) * uu * 0.55; c.moveTo(xx, -uu * r); c.lineTo(xx, -uu * (r - 1)); } }
    c.stroke();
    c.fillStyle = "#efe8da"; for (const r of [1.8, 3.9]) { const w0 = 1.3 - r * 0.092; c.beginPath(); c.moveTo(-uu * w0, -uu * r); c.lineTo(uu * w0, -uu * r); c.lineTo(uu * (w0 - 0.05), -uu * (r + 0.55)); c.lineTo(-uu * (w0 - 0.05), -uu * (r + 0.55)); c.closePath(); c.fill(); }   // 흰 띠
    inked(c, "#3a2a22", l * 0.8, (p) => p.rect(-uu * 0.18, -uu * 0.95, uu * 0.36, uu * 0.8));   // 문
    inked(c, "#6e4a26", l, (p) => p.rect(-uu * 0.95, -uu * 6.25, uu * 1.9, uu * 0.28));   // 난간
    inked(c, "rgba(190,220,230,0.55)", l * 0.8, (p) => p.rect(-uu * 0.55, -uu * 7.15, uu * 1.1, uu * 0.9));   // 유리 등롱
    inked(c, "#8a3a2a", l, (p) => { p.moveTo(-uu * 0.75, -uu * 7.15); p.lineTo(0, -uu * 8.0); p.lineTo(uu * 0.75, -uu * 7.15); p.closePath(); });   // 고깔 지붕
  });
  blit(base, x, y);
  const ly = y - u * 6.7;
  if (on) {
    const a = now / 1600 + st[0], bx = Math.cos(a), by = Math.sin(a) * 0.5;
    const gr = g.createLinearGradient(x, ly, x + bx * u * 16, ly + by * u * 16); gr.addColorStop(0, "rgba(255,240,170,0.55)"); gr.addColorStop(1, "rgba(255,240,170,0)");
    g.fillStyle = gr; g.beginPath(); g.moveTo(x, ly); g.lineTo(x + (bx - by * 0.25) * u * 16, ly + (by + bx * 0.12) * u * 16); g.lineTo(x + (bx + by * 0.25) * u * 16, ly + (by - bx * 0.12) * u * 16); g.closePath(); g.fill();   // 빛줄기
    g.fillStyle = "rgba(255,236,150,0.95)"; g.beginPath(); g.arc(x, ly, u * 0.36, 0, TAU); g.fill();
  } else { g.fillStyle = "rgba(90,80,60,0.6)"; g.beginPath(); g.arc(x, ly, u * 0.22, 0, TAU); g.fill(); }
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 12) { const n = fi["전지"] || 0; worldLabel(`등대 · ${on ? "불빛이 돈다" : "꺼짐"}${n ? ` · 전지 ${n}` : ""}`, x, y - u * 8.6, u, "#f3ead8"); }
}
function drawJeunggi(st, x, y, u, lw, g, now) {   // 387장 증기기관: 돌 아궁이 위 누운 쇠 솥, 굴뚝, 옆으로 피스톤 막대와 구리 줄 감은 큰 바퀴. 돌면 아궁이가 붉고 바퀴가 돌며 김이 뿜어 오른다
  const fi = st[5] || {}, run = !!fi["돈다"];
  const base = cachedSprite("jeunggi387", 6.4, 5.6, 3.0, 5.0, (c, uu) => {
    const l = lineW(uu);
    groundShadow(c, uu * 0.3, 0, uu * 2.6, uu * 0.45);
    for (const [sx, sy, r] of [[-1.7, -0.35, 0.5], [-0.8, -0.3, 0.55], [0.1, -0.32, 0.5], [-1.3, -0.95, 0.45], [-0.35, -0.95, 0.48]]) inked(c, "#9a9488", l * 0.8, (p) => p.ellipse(sx * uu, sy * uu, r * uu, r * 0.62 * uu, 0, 0, TAU));   // 돌 아궁이
    inked(c, "#2a1e18", l * 0.7, (p) => p.ellipse(-0.8 * uu, -0.55 * uu, 0.32 * uu, 0.24 * uu, 0, 0, TAU));   // 아궁이 입
    inked(c, "#5d6670", l, (p) => { p.moveTo(-2.0 * uu, -1.3 * uu); p.lineTo(0.5 * uu, -1.3 * uu); p.quadraticCurveTo(0.95 * uu, -1.95 * uu, 0.5 * uu, -2.6 * uu); p.lineTo(-2.0 * uu, -2.6 * uu); p.quadraticCurveTo(-2.45 * uu, -1.95 * uu, -2.0 * uu, -1.3 * uu); });   // 누운 쇠 솥
    c.strokeStyle = "rgba(255,255,255,0.25)"; c.lineWidth = l * 0.6; c.beginPath(); c.moveTo(-1.8 * uu, -2.35 * uu); c.lineTo(0.3 * uu, -2.35 * uu); c.stroke();
    c.fillStyle = "#3e4248"; for (const k of [-1.4, -0.6, 0.2]) { c.beginPath(); c.arc(k * uu, -1.95 * uu, uu * 0.07, 0, TAU); c.fill(); }   // 리벳
    inked(c, "#4a4e55", l, (p) => p.rect(-1.75 * uu, -3.9 * uu, 0.42 * uu, 1.35 * uu));   // 굴뚝
    inked(c, "#6b6f76", l * 0.8, (p) => p.rect(0.55 * uu, -2.25 * uu, 0.9 * uu, 0.5 * uu));   // 실린더
    inked(c, "#7a5228", l, (p) => p.rect(1.75 * uu, -1.2 * uu, 0.28 * uu, 1.2 * uu));   // 바퀴 기둥
  });
  blit(base, x, y);
  const wx = x + u * 1.9, wy = y - u * 2.0, R = u * 1.05, ang = run ? now / 260 : 0.4;
  if (run) { const a = 0.55 + Math.sin(now / 120) * 0.2; g.fillStyle = `rgba(255,${120 + Math.floor(Math.sin(now / 90) * 30)},40,${a})`; g.beginPath(); g.ellipse(x - u * 0.8, y - u * 0.55, u * 0.26, u * 0.18, 0, 0, TAU); g.fill(); }
  g.strokeStyle = "#3a2a22"; g.lineWidth = Math.max(1, lw * 1.1); g.fillStyle = "#b87333"; g.beginPath(); g.arc(wx, wy, R, 0, TAU); g.stroke();   // 큰 바퀴
  g.beginPath(); g.arc(wx, wy, R * 0.34, 0, TAU); g.fill(); g.stroke();   // 구리 줄 감은 굴대
  g.beginPath(); for (let k = 0; k < 6; k++) { const t = ang + k / 6 * TAU; g.moveTo(wx + Math.cos(t) * R * 0.34, wy + Math.sin(t) * R * 0.34); g.lineTo(wx + Math.cos(t) * R, wy + Math.sin(t) * R); } g.stroke();
  const cx = wx + Math.cos(ang) * R * 0.7, cy = wy + Math.sin(ang) * R * 0.7;   // 크랭크
  g.strokeStyle = "#8a9098"; g.lineWidth = Math.max(1, lw * 1.3); g.beginPath(); g.moveTo(x + u * 1.2, y - u * 2.0); g.lineTo(cx, cy); g.stroke();   // 피스톤 막대
  g.fillStyle = "#3a2a22"; g.beginPath(); g.arc(cx, cy, u * 0.1, 0, TAU); g.fill();
  if (run) for (let i = 0; i < 3; i++) { const t = (now / 1100 + i / 3) % 1; g.fillStyle = `rgba(235,235,235,${0.55 * (1 - t)})`; g.beginPath(); g.arc(x - u * 1.55 + Math.sin(t * 5 + i) * u * 0.3 + t * u * 0.6, y - u * (4.0 + t * 2.0), u * (0.22 + t * 0.4), 0, TAU); g.fill(); }   // 김
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 10) { const n = fi["전지"] || 0, f = Math.round((fi["땔감"] || 0) / 60); worldLabel(`증기기관 · ${run ? `칙칙폭폭 · 땔감 ${f}분` : "아궁이가 식었다"}${n ? ` · 전지 ${n}` : ""}`, x + u * 0.3, y - u * 6.3, u, "#f3ead8"); }
}
function drawTaeyang(st, x, y, u, lw, g, now) {   // 386장 태양열 조리기: 세 발 받침 위 오목한 구리 접시, 가운데 그을린 토기 냄비. 맑은 낮이면 눈부신 반짝임과 김
  const base = cachedSprite("taeyang386", 4.4, 3.8, 2.2, 3.5, (c, uu) => {
    const l = lineW(uu);
    groundShadow(c, 0, 0, uu * 1.7, uu * 0.35);
    c.strokeStyle = "#6e4a26"; c.lineWidth = l * 1.2; c.beginPath(); c.moveTo(-uu * 1.0, 0); c.lineTo(-uu * 0.2, -uu * 1.2); c.moveTo(uu * 1.0, 0); c.lineTo(uu * 0.2, -uu * 1.2); c.moveTo(0, uu * 0.15); c.lineTo(0, -uu * 1.2); c.stroke();   // 세 발
    inked(c, "#c8843a", l, (p) => { p.moveTo(-uu * 2.0, -uu * 2.9); p.quadraticCurveTo(0, -uu * 0.3, uu * 2.0, -uu * 2.9); p.quadraticCurveTo(0, -uu * 2.2, -uu * 2.0, -uu * 2.9); });   // 오목 구리 접시
    c.strokeStyle = "rgba(120,60,20,0.45)"; c.lineWidth = l * 0.5; c.beginPath(); for (const k of [-1.2, -0.4, 0.4, 1.2]) { c.moveTo(k * uu, -uu * 2.4 + Math.abs(k) * uu * 0.25); c.lineTo(k * uu * 0.4, -uu * 1.35); } c.stroke();   // 두드린 결
    c.strokeStyle = "#5a4630"; c.lineWidth = l * 0.6; c.beginPath(); c.moveTo(0, -uu * 1.35); c.lineTo(0, -uu * 2.1); c.stroke();
    inked(c, "#3a2a22", l * 0.8, (p) => p.ellipse(0, -uu * 2.2, uu * 0.42, uu * 0.3, 0, 0, TAU));   // 그을린 냄비
    c.fillStyle = "rgba(200,230,240,0.5)"; c.beginPath(); c.ellipse(0, -uu * 2.42, uu * 0.38, uu * 0.1, 0, 0, TAU); c.fill();   // 유리 뚜껑
  });
  blit(base, x, y);
  if (S.me && S.me.solLive) {
    const a = 0.35 + Math.abs(Math.sin(now / 400)) * 0.35; g.fillStyle = `rgba(255,250,210,${a})`; g.beginPath(); g.arc(x, y - u * 2.2, u * 0.55, 0, TAU); g.fill();
    g.strokeStyle = `rgba(255,255,240,${a})`; g.lineWidth = Math.max(1, lw * 0.6); g.beginPath(); for (let k = 0; k < 6; k++) { const t = k / 6 * TAU + now / 2000; g.moveTo(x + Math.cos(t) * u * 0.7, y - u * 2.2 + Math.sin(t) * u * 0.5); g.lineTo(x + Math.cos(t) * u * 1.05, y - u * 2.2 + Math.sin(t) * u * 0.75); } g.stroke();
    for (let i = 0; i < 2; i++) { const t = (now / 1400 + i / 2) % 1; g.fillStyle = `rgba(255,255,255,${0.45 * (1 - t)})`; g.beginPath(); g.arc(x + Math.sin(t * 6 + i) * u * 0.2, y - u * (2.6 + t * 1.2), u * (0.12 + t * 0.15), 0, TAU); g.fill(); }   // 김
  }
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 9) worldLabel("태양열 조리기", x, y - u * 3.4, u, "#f3ead8");
}
function drawBuljong(st, x, y, u, lw, g, now) {   // 385장 불종: 기둥 둘에 맞배 지붕, 가운데 구리 종, 들보에 매단 물동이. 울릴 때는 종이 흔들리고 붉은 빛
  const ring = !!(st[5] || {})["울림"], jars = (st[5] || {})["토기"] || 0;
  const base = cachedSprite("buljong385", 4.4, 6.2, 2.2, 5.8, (c, uu) => {
    const l = lineW(uu);
    groundShadow(c, 0, 0, uu * 1.9, uu * 0.35);
    inked(c, "#7a5228", l, (p) => { p.rect(-uu * 1.5, -uu * 4.3, uu * 0.24, uu * 4.3); p.rect(uu * 1.26, -uu * 4.3, uu * 0.24, uu * 4.3); });   // 기둥
    inked(c, "#6e4a26", l, (p) => p.rect(-uu * 1.7, -uu * 4.5, uu * 3.4, uu * 0.26));   // 들보
    inked(c, "#8a6a4a", l, (p) => { p.moveTo(-uu * 2.1, -uu * 4.4); p.lineTo(0, -uu * 5.6); p.lineTo(uu * 2.1, -uu * 4.4); p.closePath(); });   // 지붕
    c.strokeStyle = "rgba(60,40,20,0.5)"; c.lineWidth = l * 0.5; c.beginPath(); for (let k = 1; k < 6; k++) { c.moveTo(-uu * 2.1 + k * uu * 0.35, -uu * 4.4 - k * uu * 0.2); c.lineTo(-uu * 2.1 + k * uu * 0.7, -uu * 4.4); } c.stroke();
  });
  blit(base, x, y);
  const sw = ring ? Math.sin(now / 90) * 0.35 : 0;
  g.save(); g.translate(x, y - u * 4.25); g.rotate(sw);
  g.strokeStyle = "#5a4630"; g.lineWidth = Math.max(1, lw * 0.6); g.beginPath(); g.moveTo(0, 0); g.lineTo(0, u * 0.35); g.stroke();
  inked(g, "#c8843a", lw, (c) => { c.moveTo(-u * 0.5, u * 1.45); c.quadraticCurveTo(-u * 0.45, u * 0.35, 0, u * 0.32); c.quadraticCurveTo(u * 0.45, u * 0.35, u * 0.5, u * 1.45); c.closePath(); });   // 구리 종
  g.fillStyle = "rgba(255,240,200,0.35)"; g.beginPath(); g.ellipse(-u * 0.2, u * 0.8, u * 0.08, u * 0.3, 0, 0, TAU); g.fill();
  g.fillStyle = "#5a3a1e"; g.beginPath(); g.arc(0, u * 1.45, u * 0.09, 0, TAU); g.fill();
  g.restore();
  for (const [i, sx] of [[0, -0.95], [1, 0.95]]) { if (jars <= i) continue; const jx = x + sx * u, jy = y - u * 2.0; g.strokeStyle = "#5a4630"; g.lineWidth = Math.max(1, lw * 0.5); g.beginPath(); g.moveTo(jx, y - u * 4.3); g.lineTo(jx, jy - u * 0.36); g.stroke(); inked(g, "#a8643a", lw * 0.8, (c) => c.ellipse(jx, jy, u * 0.28, u * 0.36, 0, 0, TAU)); }   // 들보에 매단 물동이
  if (jars >= 3) { inked(g, "#a8643a", lw * 0.8, (c) => c.ellipse(x + u * 1.75, y - u * 0.3, u * 0.28, u * 0.34, 0, 0, TAU)); }   // 셋째 물동이는 기둥 밑에
  if (ring) { const a = 0.25 + Math.abs(Math.sin(now / 180)) * 0.3; g.fillStyle = `rgba(230,80,40,${a})`; g.beginPath(); g.arc(x, y - u * 3.2, u * 2.2, 0, TAU); g.fill(); }
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 9) worldLabel(ring ? "불종 · 땡땡땡!" : "불종", x, y - u * 5.8, u, "#f3ead8");
}
function balloonArt(c, uu, l, glow) {   // 381장 열기구 그림 한 벌: 쪽빛·삼베빛 띠 주머니, 밧줄, 쇠 화로, 소쿠리 (0,0 = 소쿠리 밑)
  c.strokeStyle = "#5a4630"; c.lineWidth = Math.max(1, l * 0.5);
  c.beginPath(); for (const k of [-0.55, -0.2, 0.2, 0.55]) { c.moveTo(k * uu, -uu * 0.75); c.lineTo(k * uu * 1.9, -uu * 2.35); } c.stroke();   // 밧줄
  inked(c, "#e7d6ae", l, (p) => { p.moveTo(-uu * 0.75, -uu * 2.3); p.bezierCurveTo(-uu * 2.6, -uu * 3.2, -uu * 2.4, -uu * 6.6, 0, -uu * 6.7); p.bezierCurveTo(uu * 2.4, -uu * 6.6, uu * 2.6, -uu * 3.2, uu * 0.75, -uu * 2.3); p.closePath(); });   // 주머니
  c.save(); c.clip(); c.fillStyle = "#3f6f8f";
  for (const k of [-1.5, -0.5, 0.5, 1.5]) { c.beginPath(); c.ellipse(k * uu, -uu * 4.6, uu * 0.32, uu * 2.4, k * 0.08, 0, TAU); c.fill(); }   // 쪽빛 띠
  c.fillStyle = "#b8452f"; c.fillRect(-uu * 2.6, -uu * 3.3, uu * 5.2, uu * 0.3);   // 붉은 허리띠
  c.fillStyle = "rgba(255,255,255,0.28)"; c.beginPath(); c.ellipse(-uu * 0.9, -uu * 5.3, uu * 0.35, uu * 0.9, -0.3, 0, TAU); c.fill(); c.restore();
  if (glow) { const gr = c.createRadialGradient(0, -uu * 1.95, 0, 0, -uu * 1.95, uu * 0.8); gr.addColorStop(0, "rgba(255,190,80,0.95)"); gr.addColorStop(1, "rgba(255,120,40,0)"); c.fillStyle = gr; c.beginPath(); c.arc(0, -uu * 1.95, uu * 0.8, 0, TAU); c.fill(); }   // 화로 불꽃
  inked(c, "#4a4a4a", l * 0.8, (p) => p.rect(-uu * 0.22, -uu * 1.75, uu * 0.44, uu * 0.3));   // 쇠 화로
  inked(c, "#b08850", l, (p) => { p.moveTo(-uu * 0.75, -uu * 0.85); p.lineTo(uu * 0.75, -uu * 0.85); p.lineTo(uu * 0.6, 0); p.lineTo(-uu * 0.6, 0); p.closePath(); });   // 소쿠리
  c.strokeStyle = "rgba(90,60,30,0.6)"; c.lineWidth = Math.max(1, l * 0.45); c.beginPath(); for (const k of [-0.6, -0.3, 0, 0.3]) { c.moveTo(-uu * 0.7, k * uu); c.lineTo(uu * 0.7, k * uu); } c.stroke();
}
function drawYeolgi(st, x, y, u, lw, g, now) {   // 381장 열기구: 말뚝에 매어 둔 열기구. 떠 있는 동안은 사람 쪽에서 그린다
  if ((st[5] || {})["날음"]) return;
  const base = cachedSprite("yeolgi381", 6.0, 7.4, 3.0, 7.0, (c, uu) => {
    const l = lineW(uu);
    groundShadow(c, 0, 0, uu * 1.6, uu * 0.35);
    c.strokeStyle = "#5a4630"; c.lineWidth = Math.max(1, l * 0.5); c.beginPath(); c.moveTo(uu * 0.6, -uu * 0.2); c.lineTo(uu * 1.6, uu * 0.1); c.stroke();   // 매어 둔 줄
    inked(c, "#7a5228", l * 0.8, (p) => p.rect(uu * 1.5, -uu * 0.35, uu * 0.18, uu * 0.5));   // 말뚝
    balloonArt(c, uu, l, false);
  });
  blit(base, x, y);
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 9) worldLabel("열기구", x, y - u * 7.0, u, "#f3ead8");
}
function drawChilpan(st, x, y, u, lw, g, now) {   // 379장 칠판: 두 다리에 세운 널빤지, 숯검정 판에 하얀 분필 글씨, 밑 받침에 분필 토막
  const base = cachedSprite("chilpan379", 4.0, 3.6, 2.0, 3.3, (c, uu) => {
    const l = lineW(uu);
    groundShadow(c, 0, 0, uu * 1.6, uu * 0.3);
    inked(c, "#6e4a26", l, (p) => { p.rect(-uu * 1.5, -uu * 2.2, uu * 0.18, uu * 2.2); p.rect(uu * 1.32, -uu * 2.2, uu * 0.18, uu * 2.2); });   // 다리
    inked(c, "#8a6a4a", l, (p) => p.rect(-uu * 1.7, -uu * 3.0, uu * 3.4, uu * 1.9));   // 나무 테
    c.fillStyle = "#2f4a3a"; c.fillRect(-uu * 1.55, -uu * 2.87, uu * 3.1, uu * 1.64);   // 숯검정 판
    c.strokeStyle = "rgba(244,239,226,0.9)"; c.lineWidth = l * 0.6;
    c.beginPath(); c.moveTo(-uu * 1.3, -uu * 2.55); c.lineTo(-uu * 0.3, -uu * 2.55); c.moveTo(-uu * 1.3, -uu * 2.2); c.lineTo(uu * 0.6, -uu * 2.2); c.moveTo(-uu * 1.3, -uu * 1.85); c.lineTo(uu * 0.1, -uu * 1.85); c.stroke();
    c.beginPath(); c.arc(uu * 0.95, -uu * 2.25, uu * 0.35, 0, TAU); c.stroke();   // 동그라미 그림
    inked(c, "#7a5a36", l * 0.8, (p) => p.rect(-uu * 1.6, -uu * 1.2, uu * 3.2, uu * 0.14));   // 분필 받침
    c.fillStyle = "#f4efe2"; c.fillRect(uu * 0.6, -uu * 1.3, uu * 0.32, uu * 0.08);
  });
  blit(base, x, y);
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 9) worldLabel("칠판", x, y - u * 3.3, u, "#f3ead8");
}
function drawPiroe(st, x, y, u, lw, g, now) {   // 378장 피뢰침: 돌 받침에 박은 긴 장대, 끝에 구리 촉, 장대를 감고 내려와 땅에 박힌 구리 줄. 찬 전지는 받침 곁에
  const base = cachedSprite("piroe378", 2.4, 7.2, 1.2, 6.8, (c, uu) => {
    const l = lineW(uu);
    groundShadow(c, 0, 0, uu * 0.8, uu * 0.22);
    inked(c, "#9a958a", l, (p) => p.ellipse(0, -uu * 0.15, uu * 0.6, uu * 0.25, 0, 0, TAU));   // 돌 받침
    inked(c, "#8a6a4a", l, (p) => p.rect(-uu * 0.11, -uu * 6.0, uu * 0.22, uu * 5.9));   // 장대
    inked(c, "#c8803a", l, (p) => { p.moveTo(0, -uu * 6.7); p.lineTo(uu * 0.16, -uu * 6.0); p.lineTo(-uu * 0.16, -uu * 6.0); p.closePath(); });   // 구리 촉
    c.strokeStyle = "#b8743a"; c.lineWidth = l * 0.7; c.beginPath(); c.moveTo(0, -uu * 6.0); for (let i = 0; i < 12; i++) c.lineTo((i % 2 ? 0.14 : -0.14) * uu, -uu * (5.6 - i * 0.45)); c.lineTo(uu * 0.5, -uu * 0.05); c.stroke();   // 감아 내린 구리 줄
  });
  blit(base, x, y);
  const n = (st[5] || {})["전지"] || 0;
  for (let i = 0; i < n; i++) { g.fillStyle = "#3a3a3a"; g.fillRect(x + u * (0.5 + i * 0.28), y - u * 0.45, u * 0.22, u * 0.36); g.fillStyle = "#c8803a"; g.fillRect(x + u * (0.55 + i * 0.28), y - u * 0.5, u * 0.12, u * 0.06); }
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 9) worldLabel(`피뢰침${n ? ` · 전지 ${n}` : ""}`, x, y - u * 7.0, u, "#f3ead8");
}
function drawSudo(st, x, y, u, lw, g, now) {   // 376장 수도: 돌 받침에 박은 대나무 관, 쇠 꼭지와 붉은 손잡이, 밑에 물받이 돌확
  const base = cachedSprite("sudo376", 2.6, 3.0, 1.3, 2.6, (c, uu) => {
    const l = lineW(uu);
    groundShadow(c, 0, 0, uu * 0.9, uu * 0.25);
    inked(c, "#9a958a", l, (p) => p.ellipse(uu * 0.35, -uu * 0.15, uu * 0.6, uu * 0.24, 0, 0, TAU));   // 돌확
    c.fillStyle = "#6f9fc4"; c.beginPath(); c.ellipse(uu * 0.35, -uu * 0.17, uu * 0.42, uu * 0.14, 0, 0, TAU); c.fill();
    inked(c, "#8fb56a", l, (p) => p.rect(-uu * 0.5, -uu * 1.9, uu * 0.3, uu * 1.85));   // 대나무 관
    c.strokeStyle = "#5f7d40"; c.lineWidth = l * 0.5; for (const yy of [-1.4, -0.8]) { c.beginPath(); c.moveTo(-uu * 0.5, yy * uu); c.lineTo(-uu * 0.2, yy * uu); c.stroke(); }
    inked(c, "#7e8488", l, (p) => { p.moveTo(-uu * 0.22, -uu * 1.7); p.lineTo(uu * 0.5, -uu * 1.7); p.lineTo(uu * 0.5, -uu * 1.35); p.lineTo(uu * 0.32, -uu * 1.35); p.lineTo(uu * 0.32, -uu * 1.52); p.lineTo(-uu * 0.22, -uu * 1.52); p.closePath(); });   // 쇠 꼭지
    c.fillStyle = "#c8392a"; c.fillRect(-uu * 0.05, -uu * 2.0, uu * 0.1, uu * 0.3); c.fillRect(-uu * 0.25, -uu * 2.05, uu * 0.5, uu * 0.09);   // 손잡이
  });
  blit(base, x, y);
  const pump = S.structs.find((o) => o[1] === "양수기" && dist(o[2], o[3], st[2], st[3]) <= ((S.balance || {})["tap.pipe"] ?? 60));
  if (pump) { g.save(); g.strokeStyle = "rgba(90,70,40,0.25)"; g.setLineDash([u * 0.3, u * 0.4]); g.lineWidth = u * 0.12; g.beginPath(); g.moveTo(x, y); g.lineTo(x + (pump[2] - st[2]) * u, y + (pump[3] - st[3]) * u); g.stroke(); g.restore(); }   // 땅에 묻은 관 자국
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 9) worldLabel(`수도${pump ? "" : " · 양수기가 멀다"}`, x, y - u * 2.4, u, "#f3ead8");
}
function drawYangsu(st, x, y, u, lw, g, now) {   // 345장 양수기: 쇠 몸통 전동기, 구리 감개, 위로 솟은 관에서 대나무 홈통이 비스듬히 뻗는다. 돌면 물이 흐른다
  const fi = st[5] || {}, on = !!fi["돈다"];
  const base = cachedSprite("yangsu345", 5.0, 3.4, 2.0, 3.0, (c, uu) => {
    const l = lineW(uu);
    groundShadow(c, 0, 0, uu * 1.0, uu * 0.25);
    inked(c, "#5f6b70", l, (p) => p.rect(-uu * 0.9, -uu * 1.0, uu * 1.3, uu * 0.98));   // 쇠 몸통
    inked(c, "#b8743a", l, (p) => p.ellipse(-uu * 0.25, -uu * 0.5, uu * 0.34, uu * 0.3, 0, 0, TAU));   // 구리 감개
    c.strokeStyle = "#8a4f22"; c.lineWidth = l * 0.6; for (let i = -2; i <= 2; i++) { c.beginPath(); c.moveTo(-uu * 0.25 + i * uu * 0.1, -uu * 0.78); c.lineTo(-uu * 0.25 + i * uu * 0.1, -uu * 0.22); c.stroke(); }
    inked(c, "#4c5559", l, (p) => p.rect(uu * 0.25, -uu * 2.0, uu * 0.22, uu * 1.1));   // 솟은 관
    inked(c, "#8fb56a", l, (p) => { p.moveTo(uu * 0.36, -uu * 2.0); p.lineTo(uu * 2.6, -uu * 1.35); p.lineTo(uu * 2.6, -uu * 1.1); p.lineTo(uu * 0.36, -uu * 1.72); p.closePath(); });   // 대나무 홈통
    c.strokeStyle = "#5f7d40"; c.lineWidth = l * 0.5; for (const t of [0.35, 0.7]) { const xx = uu * (0.36 + t * 2.24), yy = -uu * (2.0 - t * 0.65); c.beginPath(); c.moveTo(xx, yy); c.lineTo(xx, yy + uu * 0.26); c.stroke(); }
    inked(c, "#6e4a26", l * 0.8, (p) => p.rect(uu * 2.35, -uu * 1.15, uu * 0.12, uu * 1.13));   // 홈통 받침
  });
  const fld = S.structs.filter((o) => (o[1] === "밭" || o[1] === "논") && dist(o[2], o[3], st[2], st[3]) <= ((S.balance || {})["pump.range"] ?? 15)).sort((a, b) => dist(a[2], a[3], st[2], st[3]) - dist(b[2], b[3], st[2], st[3]))[0], flip = !!fld && fld[2] < st[2];   // 홈통은 가까운 밭 쪽으로
  g.save(); if (flip) { g.translate(x, 0); g.scale(-1, 1); g.translate(-x, 0); }
  blit(base, x, y);
  if (on) {   // 홈통 끝에서 물이 쏟아진다
    g.fillStyle = "rgba(110,184,224,0.85)";
    for (let i = 0; i < 4; i++) { const ph = (now / 500 + i / 4) % 1; g.beginPath(); g.arc(x + u * (2.62 + ph * 0.15), y - u * (1.2 - ph * 1.1), u * 0.07, 0, TAU); g.fill(); }
    const r = u * (0.25 + ((now / 900) % 1) * 0.35); g.strokeStyle = "rgba(110,184,224,0.5)"; g.lineWidth = Math.max(1, u * 0.04); g.beginPath(); g.ellipse(x + u * 2.7, y - u * 0.05, r, r * 0.35, 0, 0, TAU); g.stroke();
    const sh = Math.sin(now / 40) * u * 0.02; g.fillStyle = "rgba(255,240,150,0.5)"; g.beginPath(); g.arc(x - u * 0.25 + sh, y - u * 0.5, u * 0.1, 0, TAU); g.fill();
  }
  g.restore();
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 8) worldLabel(on ? `양수기 · 물을 댄다${fi["전기"] ? ` · ${Math.round(fi["전기"] / 60)}분` : " · 전봇대 전기"}` : "양수기 · 전기를 잇자", x, y - u * 2.5, u, "#f3ead8");
}
function drawNaengjang(st, x, y, u, lw, g, now) {   // 344장 냉장고: 진흙·마른풀로 싼 쇠 궤짝, 문 둘, 뒤로 구불구불한 구리 관. 돌면 찬 김이 스민다
  const fi = st[5] || {}, cold = !!fi["찬"];
  const base = cachedSprite("naengjang344", 3.0, 4.0, 1.5, 3.6, (c, uu) => {
    const l = lineW(uu);
    groundShadow(c, 0, 0, uu * 1.0, uu * 0.26);
    c.strokeStyle = "#b8743a"; c.lineWidth = l * 1.4; c.beginPath(); c.moveTo(uu * 0.55, -uu * 0.3);
    for (let i = 0; i < 5; i++) { c.lineTo(uu * (i % 2 ? 0.55 : 0.95), -uu * (0.5 + i * 0.5)); } c.stroke();
    inked(c, "#9a7b55", l, (p) => p.rect(-uu * 0.85, -uu * 3.0, uu * 1.5, uu * 2.98));   // 진흙 바른 옆면
    inked(c, "#d8d0bd", l, (p) => p.rect(-uu * 0.75, -uu * 2.9, uu * 1.3, uu * 2.8));
    c.strokeStyle = "#3a2a20"; c.lineWidth = l; c.beginPath(); c.moveTo(-uu * 0.75, -uu * 1.95); c.lineTo(uu * 0.55, -uu * 1.95); c.stroke();
    inked(c, "#6b5130", l * 0.7, (p) => p.rect(uu * 0.32, -uu * 2.7, uu * 0.09, uu * 0.5));
    inked(c, "#6b5130", l * 0.7, (p) => p.rect(uu * 0.32, -uu * 1.75, uu * 0.09, uu * 0.7));
    c.strokeStyle = "rgba(120,100,60,0.55)"; c.lineWidth = l * 0.5;   // 마른풀 띠
    for (const yy of [-2.98, -0.12]) { c.beginPath(); c.moveTo(-uu * 0.85, uu * yy); c.lineTo(uu * 0.65, uu * yy); c.stroke(); }
  });
  blit(base, x, y);
  if (cold) {   // 찬 김이 문틈으로 스민다
    g.fillStyle = "rgba(200,235,250,0.35)";
    for (let i = 0; i < 3; i++) { const ph = ((now / 1400 + i / 3 + hash(st[0], 5)) % 1), r = u * (0.12 + ph * 0.25); g.beginPath(); g.arc(x - u * 0.9 - ph * u * 0.5, y - u * (1.9 - ph * 0.6), r, 0, TAU); g.fill(); }
    g.fillStyle = "#7fd0ff"; g.beginPath(); g.arc(x - u * 0.55, y - u * 2.65, u * 0.08, 0, TAU); g.fill();
  }
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 8) { const food = (fi["생고기"] || 0) + (fi["물고기"] || 0); worldLabel(`냉장고 · ${cold ? (fi["전기"] ? `${Math.round(fi["전기"] / 60)}분` : "전봇대 전기") : "전기를 잇자"} · 고기 ${food}${fi["얼음덩이"] ? ` · 얼음 ${fi["얼음덩이"]}` : ""}${!cold && food ? " · 상한다!" : ""}`, x, y - u * 3.5, u, "#f3ead8"); }
}
function drawJeonbong(st, x, y, u, lw, g, now) {   // 343장 전봇대: 통나무 기둥, 가로대, 흰 사기 애자. 전기가 든 이웃 전봇대·발전기로 전깃줄이 처져 걸린다
  const fi = st[5] || {}, on = !!fi["전기"], H = u * 4.2;
  const base = cachedSprite("jeonbong", 2.4, 4.8, 1.2, 4.6, (c, uu) => {
    const l = lineW(uu);
    groundShadow(c, 0, 0, uu * 0.45, uu * 0.14);
    inked(c, "#6e4a26", l, (p) => p.rect(-uu * 0.12, -uu * 4.2, uu * 0.24, uu * 4.18));
    inked(c, "#7a5228", l, (p) => p.rect(-uu * 0.9, -uu * 3.95, uu * 1.8, uu * 0.16));
    for (const sx of [-0.7, 0, 0.7]) inked(c, "#f1ece0", l * 0.7, (p) => p.ellipse(sx * uu, -uu * 4.02, uu * 0.08, uu * 0.11, 0, 0, TAU));
  });
  blit(base, x, y);
  if (on) {
    const span = (S.balance || {})["pole.span"] ?? 20;
    g.strokeStyle = "rgba(40,30,25,0.75)"; g.lineWidth = Math.max(1, u * 0.035);
    for (const o of S.structs) {
      if (o === st || dist(o[2], o[3], st[2], st[3]) > span) continue;
      const pole = o[1] === "전봇대" && (o[5] || {})["전기"] && o[0] < st[0], dyn = o[1] === "물레 발전기" || ((o[1] === "바람 발전기" || o[1] === "증기기관") && (o[5] || {})["돈다"]);
      if (!pole && !dyn) continue;
      const ox = x + (o[2] - st[2]) * u, oy = y + (o[3] - st[3]) * u - (pole ? H - u * 0.1 : u * 1.4);
      for (const dx of pole ? [-0.7, 0.7] : [0]) { const ax = x + dx * u, ay = y - H + u * 0.12, bx = ox + dx * u, sag = Math.min(u * 1.2, dist(ax, ay, bx, oy) * 0.08); g.beginPath(); g.moveTo(ax, ay); g.quadraticCurveTo((ax + bx) / 2, (ay + oy) / 2 + sag, bx, oy); g.stroke(); }
    }
  }
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 6) worldLabel(on ? "전봇대 · 전기가 든다" : "전봇대 · 발전기나 전기 든 전봇대에서 멀다", x, y - H - u * 0.5, u, "#f3ead8");
}
function drawTent(st, x, y, u, lw, g, now) {   // 342장 텐트: 대나무 활대 둘이 엇갈린 주황 돔, 앞 지퍼 문이 살짝 열렸다
  const s = cachedSprite("tent342", 5.2, 3.6, 2.6, 3.2, (c, uu) => {
    const l = lineW(uu);
    groundShadow(c, 0, 0, uu * 2.3, uu * 0.55);
    inked(c, "#e07a2e", l, (p) => { p.moveTo(-uu * 2.1, 0); p.bezierCurveTo(-uu * 1.9, -uu * 2.9, uu * 1.9, -uu * 2.9, uu * 2.1, 0); p.closePath(); });
    c.fillStyle = "rgba(255,255,255,0.18)"; c.beginPath(); c.moveTo(-uu * 1.6, -uu * 0.3); c.bezierCurveTo(-uu * 1.4, -uu * 2.2, -uu * 0.2, -uu * 2.4, uu * 0.2, -uu * 2.2); c.lineTo(-uu * 0.4, -uu * 2.0); c.bezierCurveTo(-uu * 1.0, -uu * 1.8, -uu * 1.2, -uu * 0.9, -uu * 1.6, -uu * 0.3); c.fill();
    c.strokeStyle = "#c9b27a"; c.lineWidth = uu * 0.07; c.beginPath(); c.moveTo(-uu * 2.0, 0); c.quadraticCurveTo(uu * 0.3, -uu * 3.2, uu * 1.4, 0); c.moveTo(uu * 2.0, 0); c.quadraticCurveTo(-uu * 0.3, -uu * 3.2, -uu * 1.4, 0); c.stroke();   // 대나무 활대
    inked(c, "#3a2a20", l * 0.8, (p) => { p.moveTo(-uu * 0.55, 0); p.quadraticCurveTo(0, -uu * 1.6, uu * 0.55, 0); p.closePath(); });   // 문
    c.strokeStyle = "#e07a2e"; c.lineWidth = uu * 0.06; c.beginPath(); c.moveTo(uu * 0.05, -uu * 1.15); c.lineTo(uu * 0.4, -uu * 0.1); c.stroke();   // 젖힌 문자락
    c.strokeStyle = THEME.ink; c.lineWidth = l * 0.6; for (const sx of [-1, 1]) { c.beginPath(); c.moveTo(sx * uu * 1.6, -uu * 1.3); c.lineTo(sx * uu * 2.5, uu * 0.15); c.stroke(); }   // 당김 줄
  });
  blit(s, x, y);
}
function drawGyeongbo(st, x, y, u, lw, g, now) {   // 336장 경보기: 나무 기둥 위 붉은 쇠 종, 구리 줄 망치, 둘레 말뚝에 늘인 끈. 울리면 종이 흔들리고 소리 물결
  const fi = st[5] || {}, armed = (fi["전기"] || 0) > 0, tnow = (S.snaps[S.snaps.length - 1] || {}).time || 0, ring = fi["울림"] != null && tnow - fi["울림"] < 4;
  const base = cachedSprite("gyeongbo", 2.4, 3.0, 1.2, 2.8, (c, uu) => {
    const l = lineW(uu);
    groundShadow(c, 0, 0, uu * 0.5, uu * 0.16);
    for (const [px, py] of [[-1.0, 0.25], [1.0, 0.25]]) { inked(c, "#7a5228", l * 0.8, (p) => p.rect(px * uu - uu * 0.04, py * uu - uu * 0.45, uu * 0.08, uu * 0.45)); }
    c.strokeStyle = "#d8c8a0"; c.lineWidth = uu * 0.03; c.beginPath(); c.moveTo(-1.0 * uu, -0.05 * uu); c.lineTo(0, -0.12 * uu); c.lineTo(1.0 * uu, -0.05 * uu); c.stroke();   // 끈
    inked(c, "#7a5228", l, (p) => p.rect(-uu * 0.07, -uu * 1.9, uu * 0.14, uu * 1.88));
    c.strokeStyle = "#c87a3e"; c.lineWidth = uu * 0.025; c.beginPath(); c.moveTo(uu * 0.05, -uu * 0.15); c.quadraticCurveTo(uu * 0.22, -uu * 1.0, uu * 0.06, -uu * 1.85); c.stroke();   // 구리 줄
  });
  blit(base, x, y);
  const sh = ring ? Math.sin(now / 35) * 0.25 : 0, bx = x, by = y - u * 2.05;
  g.save(); g.translate(bx, by); g.rotate(sh);
  inked(g, armed ? "#c0392b" : "#8a5a50", lw * 0.8, (c) => { c.arc(0, 0, u * 0.28, Math.PI, 0); c.lineTo(u * 0.28, u * 0.08); c.lineTo(-u * 0.28, u * 0.08); c.closePath(); });
  g.fillStyle = "#3a2a20"; g.beginPath(); g.arc(0, u * 0.12, u * 0.06, 0, TAU); g.fill();
  g.restore();
  if (armed) { g.fillStyle = Math.floor(now / 700) % 2 ? "#7dff8a" : "#2f7a3a"; g.beginPath(); g.arc(x + u * 0.14, y - u * 1.45, u * 0.05, 0, TAU); g.fill(); }   // 켜짐 불
  if (ring) { g.strokeStyle = "rgba(255,240,200,0.8)"; g.lineWidth = Math.max(1, u * 0.03); for (let i = 0; i < 3; i++) { const t = (now / 500 + i / 3) % 1; g.globalAlpha = 1 - t; g.beginPath(); g.arc(bx, by, u * (0.4 + t * 1.2), -Math.PI * 0.9, -Math.PI * 0.1); g.stroke(); } g.globalAlpha = 1; }
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 8) worldLabel(armed ? `경보기 · 밤 ${Math.round((fi["전기"] || 0) / 60)}분` : "경보기 · 전지를 잇자", x, y - u * 2.7, u, "#f3ead8");
}
function drawUiwon(st, x, y, u, lw, g, now) {   // 368장 진료소: 흙벽 맞배지붕 집, 문에 흰 삼베 휘장과 붉은 십자, 처마에 말린 약초 다발
  const base = cachedSprite("uiwon", 4.4, 3.8, 2.2, 3.4, (c, uu) => {
    const l = lineW(uu);
    groundShadow(c, 0, 0, uu * 2.0, uu * 0.45);
    inked(c, "#c9a27a", l, (p) => p.rect(-uu * 1.8, -uu * 1.8, uu * 3.6, uu * 1.8));   // 흙벽
    inked(c, "#8a6a4a", l, (p) => { p.moveTo(-uu * 2.1, -uu * 1.7); p.lineTo(0, -uu * 3.2); p.lineTo(uu * 2.1, -uu * 1.7); p.closePath(); });   // 지붕
    c.strokeStyle = "rgba(60,40,20,0.4)"; c.lineWidth = l * 0.5; for (let i = -3; i <= 3; i++) { c.beginPath(); c.moveTo(i * uu * 0.28, -uu * (3.1 - Math.abs(i) * 0.2)); c.lineTo(i * uu * 0.6, -uu * 1.75); c.stroke(); }
    inked(c, "#f1ece0", l * 0.8, (p) => p.rect(-uu * 0.5, -uu * 1.35, uu * 1.0, uu * 1.35));   // 삼베 휘장
    c.fillStyle = "#c8392a"; c.fillRect(-uu * 0.08, -uu * 1.15, uu * 0.16, uu * 0.6); c.fillRect(-uu * 0.3, -uu * 0.93, uu * 0.6, uu * 0.16);   // 붉은 십자
    c.strokeStyle = "#6a8a3a"; c.lineWidth = l * 0.8; for (const dx of [-1.4, -1.1, 1.1, 1.4]) { c.beginPath(); c.moveTo(dx * uu, -uu * 1.75); c.lineTo(dx * uu, -uu * 1.35); c.stroke(); c.beginPath(); c.arc(dx * uu, -uu * 1.32, uu * 0.08, 0, TAU); c.stroke(); }   // 약초 다발
  });
  blit(base, x, y);
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 9) worldLabel(`진료소${gridNearC(st[2], st[3]) ? " · 불이 환하다" : ""}`, x, y - u * 3.5, u, "#f3ead8");
}
function drawObeun(st, x, y, u, lw, g, now) {   // 365장 전기 오븐: 진흙 화덕(둥근 지붕) 앞에 쇠 문, 문 유리창 너머 열선이 달아오르면 주홍빛
  const fi = st[5] || {}, live = ((fi["전기"] || 0) >= ((S.balance || {})["oven.cost"] ?? 300)) || gridNearC(st[2], st[3]);
  const base = cachedSprite("obeun", 2.4, 2.4, 1.2, 2.2, (c, uu) => {
    const l = lineW(uu);
    groundShadow(c, 0, 0, uu * 1.0, uu * 0.28);
    inked(c, "#b98a5e", l, (p) => { p.moveTo(-uu * 1.0, 0); p.lineTo(-uu * 1.0, -uu * 1.0); p.quadraticCurveTo(0, -uu * 2.1, uu * 1.0, -uu * 1.0); p.lineTo(uu * 1.0, 0); p.closePath(); });   // 진흙 화덕
    c.strokeStyle = "rgba(90,55,25,0.45)"; c.lineWidth = l * 0.5; for (const yy of [-0.35, -0.7, -1.05]) { c.beginPath(); c.moveTo(-uu * 0.95, uu * yy); c.lineTo(uu * 0.95, uu * yy); c.stroke(); }   // 벽돌 줄
    inked(c, "#5a5450", l, (p) => p.rect(-uu * 0.6, -uu * 1.15, uu * 1.2, uu * 0.95));   // 쇠 문
    inked(c, "#2a2420", l * 0.7, (p) => p.rect(-uu * 0.45, -uu * 1.0, uu * 0.9, uu * 0.5));   // 유리창
    c.fillStyle = "#c9b06a"; c.fillRect(-uu * 0.3, -uu * 0.4, uu * 0.6, uu * 0.07);   // 손잡이
  });
  blit(base, x, y);
  if (live) { const k = 0.6 + 0.4 * Math.sin(now / 300); g.fillStyle = `rgba(255,${120 + Math.round(40 * k)},40,${0.55 + 0.3 * k})`; g.fillRect(x - u * 0.42, y - u * 0.97, u * 0.84, u * 0.44); g.strokeStyle = "#ffd070"; g.lineWidth = Math.max(1, u * 0.04); for (const yy of [-0.9, -0.62]) { g.beginPath(); g.moveTo(x - u * 0.4, y + u * yy); for (let i = 1; i <= 8; i++) g.lineTo(x - u * 0.4 + i * u * 0.1, y + u * (yy + (i % 2 ? -0.04 : 0.04))); g.stroke(); } }
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 8) worldLabel(`전기 오븐 · ${live ? "달궈졌다" : "식었다"}`, x, y - u * 2.2, u, "#f3ead8");
}
function drawJeonhwa(st, x, y, u, lw, g, now) {   // 363장 전화기: 나무 기둥 위 나무 상자, 위에 놋쇠 종 둘, 옆에 걸린 검은 수화기와 돌리는 손잡이. 이어져 있으면 종이 이따금 떨린다
  const base = cachedSprite("jeonhwa", 1.6, 2.6, 0.8, 2.4, (c, uu) => {
    const l = lineW(uu);
    groundShadow(c, 0, 0, uu * 0.5, uu * 0.16);
    inked(c, "#7a5030", l, (p) => p.rect(-uu * 0.1, -uu * 1.1, uu * 0.2, uu * 1.1));   // 기둥
    inked(c, "#9a6a3a", l, (p) => p.rect(-uu * 0.45, -uu * 2.0, uu * 0.9, uu * 0.95));   // 상자
    c.strokeStyle = "rgba(60,35,15,0.5)"; c.lineWidth = l * 0.5; c.beginPath(); c.moveTo(-uu * 0.38, -uu * 1.35); c.lineTo(uu * 0.38, -uu * 1.35); c.stroke();
    inked(c, "#2a2622", l * 0.8, (p) => p.rect(-uu * 0.62, -uu * 1.85, uu * 0.14, uu * 0.55));   // 수화기
    c.strokeStyle = "#2a2622"; c.lineWidth = l * 0.7; c.beginPath(); c.moveTo(-uu * 0.55, -uu * 1.3); c.quadraticCurveTo(-uu * 0.7, -uu * 1.0, -uu * 0.45, -uu * 1.15); c.stroke();   // 줄
    c.beginPath(); c.moveTo(uu * 0.45, -uu * 1.5); c.lineTo(uu * 0.62, -uu * 1.5); c.lineTo(uu * 0.62, -uu * 1.35); c.stroke();   // 손잡이
  });
  blit(base, x, y);
  const fi = st[5] || {}, live = gridNearC(st[2], st[3]) || (fi["전기"] || 0) > 0, n = typeof telLinesC === "function" ? telLinesC(st).length : 0;
  const shake = live && n && Math.floor(now / 1800) % 4 === 0 ? Math.sin(now / 40) * u * 0.03 : 0;
  for (const dx of [-0.2, 0.2]) { g.fillStyle = "#d8b860"; g.strokeStyle = "#5a4520"; g.lineWidth = Math.max(1, lw * 0.7); g.beginPath(); g.arc(x + dx * u + shake, y - u * 2.0, u * 0.15, Math.PI, 0); g.closePath(); g.fill(); g.stroke(); }
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 8) worldLabel(`전화기 · ${!n ? "이어진 데 없음" : live ? `저쪽 ${n}대와 이어짐` : `저쪽 ${n}대와 이어짐 · 받기만`}`, x, y - u * 2.6, u, "#f3ead8");
}
function drawMogyok(st, x, y, u, lw, g, now) {   // 362장 목욕통: 통나무 널을 둥글게 짠 큰 통, 쇠 테 둘. 물이 있으면 찰랑, 데워지면 김이 오른다
  const fi = st[5] || {}, water = fi["물"] || 0, hot = water > 0 && (gridNearC(st[2], st[3]) || (fi["전기"] || 0) >= ((S.balance || {})["bath.cost"] ?? 300));
  const base = cachedSprite("mogyok", 2.6, 2.2, 1.3, 1.9, (c, uu) => {
    const l = lineW(uu);
    groundShadow(c, 0, 0, uu * 1.1, uu * 0.3);
    inked(c, "#9a6a3a", l, (p) => { p.moveTo(-uu * 1.0, -uu * 1.1); p.lineTo(-uu * 0.9, -uu * 0.1); p.quadraticCurveTo(0, uu * 0.2, uu * 0.9, -uu * 0.1); p.lineTo(uu * 1.0, -uu * 1.1); p.closePath(); });
    c.strokeStyle = "rgba(60,35,15,0.6)"; c.lineWidth = l * 0.6; for (let i = -3; i <= 3; i++) { c.beginPath(); c.moveTo(i * uu * 0.27, -uu * 1.05); c.lineTo(i * uu * 0.25, -uu * 0.05); c.stroke(); }   // 널빤지 결
    c.strokeStyle = "#5a5450"; c.lineWidth = uu * 0.07; for (const yy of [-0.85, -0.35]) { c.beginPath(); c.moveTo(-uu * 0.98, uu * yy); c.quadraticCurveTo(0, uu * (yy + 0.22), uu * 0.98, uu * yy); c.stroke(); }   // 쇠 테
    inked(c, "#b88850", l, (p) => p.ellipse(0, -uu * 1.1, uu * 1.0, uu * 0.3, 0, 0, TAU));   // 통 아가리
    c.fillStyle = "#3a2414"; c.beginPath(); c.ellipse(0, -uu * 1.1, uu * 0.86, uu * 0.22, 0, 0, TAU); c.fill();
  });
  blit(base, x, y);
  if (water > 0) { g.fillStyle = hot ? "#7fb6c4" : "#5f8ea0"; g.beginPath(); g.ellipse(x, y - u * 1.1, u * 0.84, u * 0.2, 0, 0, TAU); g.fill(); g.strokeStyle = "rgba(255,255,255,0.5)"; g.lineWidth = Math.max(1, u * 0.03); g.beginPath(); g.ellipse(x + Math.sin(now / 500) * u * 0.1, y - u * 1.1, u * 0.4, u * 0.08, 0, 0, TAU); g.stroke(); }
  if (hot) { g.strokeStyle = "rgba(255,255,255,0.55)"; g.lineWidth = Math.max(1, u * 0.05); for (let i = 0; i < 3; i++) { const t = (now / 1500 + i / 3) % 1, hx = x + (i - 1) * u * 0.4, hy = y - u * (1.2 + t * 1.3); g.globalAlpha = 1 - t; g.beginPath(); g.moveTo(hx, hy); g.quadraticCurveTo(hx + u * 0.18, hy - u * 0.2, hx, hy - u * 0.42); g.stroke(); } g.globalAlpha = 1; }
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 8) worldLabel(`목욕통 · ${!water ? "비었다" : hot ? "김이 모락모락" : "물이 차다"}`, x, y - u * 2.0, u, "#f3ead8");
}
function drawJaebong(st, x, y, u, lw, g, now) {   // 361장 재봉틀: 나무 상판 위 검은 쇠 몸통(굽은 팔), 오른쪽 구리 바퀴, 왼쪽 끝 뼈 바늘. 전기가 들면 바늘이 오르내리고 바퀴가 돈다
  const fi = st[5] || {}, live = ((fi["전기"] || 0) >= ((S.balance || {})["sew.cost"] ?? 300)) || gridNearC(st[2], st[3]);
  const base = cachedSprite("jaebong", 2.0, 2.4, 1.0, 2.2, (c, uu) => {
    const l = lineW(uu);
    groundShadow(c, 0, 0, uu * 0.8, uu * 0.2);
    c.strokeStyle = "#5a3a1c"; c.lineWidth = uu * 0.08; c.beginPath(); c.moveTo(-uu * 0.6, -uu * 0.05); c.lineTo(-uu * 0.55, -uu * 0.85); c.moveTo(uu * 0.6, -uu * 0.05); c.lineTo(uu * 0.55, -uu * 0.85); c.stroke();   // 다리
    inked(c, "#a87c44", l, (p) => p.rect(-uu * 0.8, -uu * 1.0, uu * 1.6, uu * 0.18));   // 상판
    inked(c, "#2e2a28", l, (p) => { p.moveTo(-uu * 0.55, -uu * 1.0); p.lineTo(-uu * 0.55, -uu * 1.45); p.quadraticCurveTo(-uu * 0.5, -uu * 1.75, -uu * 0.1, -uu * 1.75); p.lineTo(uu * 0.45, -uu * 1.75); p.lineTo(uu * 0.45, -uu * 1.0); p.lineTo(uu * 0.2, -uu * 1.0); p.lineTo(uu * 0.2, -uu * 1.5); p.lineTo(-uu * 0.3, -uu * 1.5); p.lineTo(-uu * 0.3, -uu * 1.0); p.closePath(); });   // 굽은 쇠 팔
    c.strokeStyle = "#d8b35a"; c.lineWidth = uu * 0.03; c.beginPath(); c.moveTo(-uu * 0.05, -uu * 1.68); c.lineTo(uu * 0.35, -uu * 1.68); c.stroke();   // 금빛 줄무늬
  });
  blit(base, x, y);
  const t = live ? now / 70 : 0, ny = y - u * 1.42 + (live ? Math.abs(Math.sin(t)) * u * 0.14 : 0);
  g.strokeStyle = "#f0e8d8"; g.lineWidth = Math.max(1, u * 0.035); g.beginPath(); g.moveTo(x - u * 0.45, ny); g.lineTo(x - u * 0.45, ny + u * 0.3); g.stroke();   // 뼈 바늘
  const wx = x + u * 0.62, wy = y - u * 1.35, wa = live ? now / 120 : 0.3;
  inked(g, "#c87a3e", lw * 0.8, (c) => c.arc(wx, wy, u * 0.22, 0, TAU));
  g.strokeStyle = "#8a4a1e"; g.lineWidth = Math.max(1, u * 0.03); g.beginPath(); g.moveTo(wx, wy); g.lineTo(wx + Math.cos(wa) * u * 0.2, wy + Math.sin(wa) * u * 0.2); g.stroke();
  inked(g, "#c9b48a", lw * 0.6, (c) => c.rect(x - u * 0.75, y - u * 1.06, u * 0.5, u * 0.06));   // 천 조각
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 8) worldLabel(live ? `재봉틀 · 드르륵${(fi["전기"] || 0) > 0 && !gridNearC(st[2], st[3]) ? ` (옷 ${Math.floor(fi["전기"] / ((S.balance || {})["sew.cost"] ?? 300))}벌)` : ""}` : "재봉틀 · 전지를 잇자", x, y - u * 2.3, u, "#f3ead8");
}
function drawBaram(st, x, y, u, lw, g, now) {   // 358장 바람 발전기: 돌무더기 받침에 키 큰 장대, 꼭대기 구리 감은 굴대 통과 대나무 날개 셋. 돌면 날개가 빙빙, 멈추면 비스듬히 선다
  const fi = st[5] || {}, spin = !!fi["돈다"];
  const base = cachedSprite("baram", 2.4, 7.2, 1.2, 6.9, (c, uu) => {
    const l = lineW(uu);
    groundShadow(c, uu * 0.3, 0, uu * 0.8, uu * 0.22);
    inked(c, "#8f8a80", l, (p) => { p.ellipse(-uu * 0.25, -uu * 0.1, uu * 0.35, uu * 0.2, 0, 0, TAU); p.ellipse(uu * 0.25, -uu * 0.08, uu * 0.32, uu * 0.18, 0, 0, TAU); });
    inked(c, "#7a5228", l, (p) => { p.moveTo(-uu * 0.12, -uu * 0.1); p.lineTo(-uu * 0.06, -uu * 5.4); p.lineTo(uu * 0.06, -uu * 5.4); p.lineTo(uu * 0.12, -uu * 0.1); p.closePath(); });
    c.strokeStyle = "#5a3a1c"; c.lineWidth = uu * 0.04; c.beginPath(); c.moveTo(-uu * 0.6, -uu * 0.15); c.lineTo(-uu * 0.05, -uu * 3.2); c.moveTo(uu * 0.6, -uu * 0.15); c.lineTo(uu * 0.05, -uu * 3.2); c.stroke();   // 버팀 끈
    inked(c, "#c87a3e", l, (p) => p.ellipse(uu * 0.05, -uu * 5.55, uu * 0.32, uu * 0.2, 0, 0, TAU));   // 구리 감은 굴대 통
    c.strokeStyle = "#8a4a1e"; c.lineWidth = uu * 0.025; for (let i = -2; i <= 2; i++) { c.beginPath(); c.moveTo(uu * (0.05 + i * 0.1), -uu * 5.72); c.lineTo(uu * (0.05 + i * 0.1), -uu * 5.38); c.stroke(); }
    inked(c, "#7a5228", l * 0.8, (p) => { p.moveTo(uu * 0.35, -uu * 5.6); p.lineTo(uu * 0.9, -uu * 5.75); p.lineTo(uu * 0.9, -uu * 5.4); p.closePath(); });   // 꼬리 날개
  });
  blit(base, x, y);
  const hx = x - u * 0.3, hy = y - u * 5.55, a0 = spin ? now / 140 : 0.5;
  for (let i = 0; i < 3; i++) { const a = a0 + i * TAU / 3, ex = hx + Math.cos(a) * u * 1.5, ey = hy + Math.sin(a) * u * 1.5; inked(g, "#d8c27a", lw * 0.8, (c) => { c.moveTo(hx + Math.cos(a + 0.25) * u * 0.15, hy + Math.sin(a + 0.25) * u * 0.15); c.lineTo(ex + Math.cos(a + Math.PI / 2) * u * 0.3, ey + Math.sin(a + Math.PI / 2) * u * 0.3); c.lineTo(ex, ey); c.lineTo(hx + Math.cos(a - 0.25) * u * 0.15, hy + Math.sin(a - 0.25) * u * 0.15); c.closePath(); }); }
  if (spin) { g.strokeStyle = "rgba(255,255,255,0.35)"; g.lineWidth = Math.max(1, u * 0.04); g.beginPath(); g.arc(hx, hy, u * 1.35, 0, TAU); g.stroke(); }
  inked(g, "#5a4a3a", lw * 0.6, (c) => c.arc(hx, hy, u * 0.13, 0, TAU));
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 10) { const n = fi["전지"] || 0; worldLabel(`바람 발전기 · ${spin ? "휘잉-" : "바람이 잔잔하다"}${n ? ` · 전지 ${n}` : ""}`, x, y - u * 7.4, u, "#f3ead8"); }
}
function drawGeonjo(fi, x, y, u, lw, g, now, id) {   // 356장 건조기: 덕장 발치 진흙 상자, 앞에 구리 줄, 위로 대나무 날개. 돌면 줄이 붉고 더운 바람이 위로 일렁인다
  const bx = x + u * 0.9, by = y + u * 0.35, on = !!fi["바람"];
  inked(g, "#b9824f", lw, (c) => c.rect(bx - u * 0.42, by - u * 0.55, u * 0.84, u * 0.55));
  g.strokeStyle = on ? "#ff7a30" : "#c87a3e"; g.lineWidth = Math.max(1, u * 0.045);
  for (let r = 0; r < 2; r++) { const yy = by - u * (0.4 - r * 0.2); g.beginPath(); for (let i = 0; i <= 8; i++) { const xx = bx - u * 0.32 + u * 0.64 * i / 8; i ? g.lineTo(xx, yy + (i % 2 ? u * 0.04 : -u * 0.04)) : g.moveTo(xx, yy); } g.stroke(); }
  const a0 = on ? now / 50 : 0.4; g.strokeStyle = "#d8c27a"; g.lineWidth = Math.max(1, u * 0.05);
  for (let i = 0; i < 2; i++) { const a = a0 + i * Math.PI; g.beginPath(); g.moveTo(bx - Math.cos(a) * u * 0.3, by - u * 0.62); g.lineTo(bx + Math.cos(a) * u * 0.3, by - u * 0.62); g.stroke(); }
  if (on) { g.strokeStyle = "rgba(255,210,160,0.55)"; g.lineWidth = Math.max(1, u * 0.035); for (let i = 0; i < 3; i++) { const t = (now / 900 + i / 3) % 1, hx = bx + (i - 1) * u * 0.25, hy = by - u * (0.7 + t * 1.6); g.globalAlpha = 1 - t; g.beginPath(); g.moveTo(hx, hy); g.quadraticCurveTo(hx + u * 0.12, hy - u * 0.15, hx, hy - u * 0.3); g.stroke(); } g.globalAlpha = 1; }
}
function drawPulmu(fi, x, y, u, lw, g, now, id) {   // 354장 전기 풀무: 가마 오른쪽 아궁이에 붙은 가죽 통과 구리 감은 굴대. 바람이 들면 날개가 돌고 바람 줄이 아궁이로 빨려 든다
  const bx = x + u * 1.7, by = y - u * 0.15, on = !!fi["바람"];
  inked(g, "#8a5a32", lw, (c) => c.ellipse(bx, by - u * 0.35, u * 0.42, u * 0.32, 0, 0, TAU));   // 가죽 통
  inked(g, "#c87a3e", lw, (c) => c.rect(bx + u * 0.3, by - u * 0.62, u * 0.34, u * 0.5));   // 구리 감은 전동기
  g.strokeStyle = "#8a4a1e"; g.lineWidth = Math.max(1, u * 0.025); for (let i = 1; i < 4; i++) { g.beginPath(); g.moveTo(bx + u * (0.3 + i * 0.085), by - u * 0.62); g.lineTo(bx + u * (0.3 + i * 0.085), by - u * 0.12); g.stroke(); }
  inked(g, "#5a4a3a", lw * 0.8, (c) => c.rect(bx - u * 0.75, by - u * 0.42, u * 0.36, u * 0.12));   // 아궁이로 가는 관
  const a0 = on ? now / 50 : 0.3; g.strokeStyle = "#d8c27a"; g.lineWidth = Math.max(1, u * 0.05);
  for (let i = 0; i < 3; i++) { const a = a0 + i * TAU / 3; g.beginPath(); g.moveTo(bx, by - u * 0.35); g.lineTo(bx + Math.cos(a) * u * 0.26, by - u * 0.35 + Math.sin(a) * u * 0.2); g.stroke(); }
  if (on) { g.strokeStyle = "rgba(255,255,255,0.65)"; g.lineWidth = Math.max(1, u * 0.03); for (let i = 0; i < 3; i++) { const t = (now / 500 + i / 3) % 1, wx = bx - u * (0.8 + t * 0.7), wy = by - u * (0.42 + i * 0.06); g.globalAlpha = 1 - t; g.beginPath(); g.moveTo(wx, wy); g.lineTo(wx - u * 0.25, wy); g.stroke(); } g.globalAlpha = 1; }
}
function drawNanro(st, x, y, u, lw, g, now) {   // 353장 전기난로: 구운 진흙 판에 구리 줄 꼬불꼬불, 앞엔 쇠 갓 살. 켜지면 줄이 빨갛게 달아오르고 아지랑이가 인다
  const fi = st[5] || {}, on = !!fi["달음"];
  const base = cachedSprite("nanro", 1.9, 2.2, 0.95, 2.0, (c, uu) => {
    const l = lineW(uu);
    groundShadow(c, 0, 0, uu * 0.6, uu * 0.18);
    inked(c, "#6e6458", l, (p) => { p.rect(-uu * 0.42, -uu * 0.16, uu * 0.1, uu * 0.14); p.rect(uu * 0.32, -uu * 0.16, uu * 0.1, uu * 0.14); });   // 쇠 다리
    inked(c, "#b9824f", l, (p) => p.rect(-uu * 0.5, -uu * 1.5, uu * 1.0, uu * 1.36));   // 구운 진흙 몸통
    inked(c, "#7c4a28", l * 0.8, (p) => p.rect(-uu * 0.38, -uu * 1.36, uu * 0.76, uu * 1.0));   // 안쪽 판
    c.fillStyle = "rgba(255,240,210,0.25)"; c.fillRect(-uu * 0.44, -uu * 1.46, uu * 0.12, uu * 1.2);   // 왼쪽 밝은 면
  });
  blit(base, x, y);
  const top = y - u * 1.36, h = u * 1.0, w = u * 0.76, glow = on ? 0.75 + Math.sin(now / 300 + st[0]) * 0.15 : 0;
  if (on) { const gr = g.createRadialGradient(x, top + h / 2, 0, x, top + h / 2, u * 1.4); gr.addColorStop(0, `rgba(255,120,40,${0.45 * glow})`); gr.addColorStop(1, "rgba(255,120,40,0)"); g.fillStyle = gr; g.beginPath(); g.arc(x, top + h / 2, u * 1.4, 0, TAU); g.fill(); }
  g.strokeStyle = on ? `rgb(255,${Math.round(90 + 60 * glow)},40)` : "#c87a3e"; g.lineWidth = Math.max(1, u * (on ? 0.06 : 0.045));
  for (let r = 0; r < 4; r++) { const yy = top + h * (0.18 + r * 0.22); g.beginPath(); for (let i = 0; i <= 12; i++) { const xx = x - w * 0.4 + (w * 0.8) * i / 12; const oy = Math.sin(i * Math.PI) * u * 0.05; i ? g.lineTo(xx, yy + (i % 2 ? oy + u * 0.05 : -u * 0.05)) : g.moveTo(xx, yy); } g.stroke(); }
  g.strokeStyle = "#4a4038"; g.lineWidth = Math.max(1, u * 0.035); for (let i = 0; i < 5; i++) { const xx = x - w * 0.4 + w * 0.2 * i; g.beginPath(); g.moveTo(xx, top); g.lineTo(xx, top + h); g.stroke(); }   // 쇠 갓 살
  if (on) { g.strokeStyle = "rgba(255,230,200,0.35)"; g.lineWidth = Math.max(1, u * 0.03); for (let i = 0; i < 3; i++) { const t = (now / 1400 + i / 3) % 1, hx = x + (i - 1) * u * 0.28, hy = top - t * u * 0.9; g.globalAlpha = 1 - t; g.beginPath(); g.moveTo(hx, hy); g.quadraticCurveTo(hx + u * 0.12, hy - u * 0.15, hx, hy - u * 0.3); g.stroke(); } g.globalAlpha = 1; }   // 아지랑이
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 8) { const left = Math.round((fi["전기"] || 0) / 60), wired = typeof gridNearC === "function" && gridNearC(st[2], st[3]); worldLabel(on ? `전기난로 · 따끈${left > 0 && !wired ? ` ${left}분` : ""}` : (left > 0 || wired) ? `전기난로${left > 0 ? ` · ${left}분` : ""} (추운 밤·겨울에 켜진다)` : "전기난로 · 전지를 잇자", x, y - u * 2.0, u, "#f3ead8"); }
}
function drawSeonpung(st, x, y, u, lw, g, now) {   // 335장 선풍기: 돌 받침에 나무 기둥, 구리 감은 굴대 통, 대나무 날개 넷. 돌면 날개가 번지고 바람 줄이 인다
  const fi = st[5] || {}, spin = !!fi["돈다"];
  const base = cachedSprite("seonpung", 1.8, 2.6, 0.9, 2.4, (c, uu) => {
    const l = lineW(uu);
    groundShadow(c, 0, 0, uu * 0.55, uu * 0.18);
    inked(c, "#8f8a80", l, (p) => p.ellipse(0, -uu * 0.08, uu * 0.45, uu * 0.16, 0, 0, TAU));
    inked(c, "#7a5228", l, (p) => p.rect(-uu * 0.07, -uu * 1.45, uu * 0.14, uu * 1.4));
    inked(c, "#c87a3e", l, (p) => p.ellipse(0, -uu * 1.6, uu * 0.26, uu * 0.2, 0, 0, TAU));   // 구리 감은 전동기
    c.strokeStyle = "#8a4a1e"; c.lineWidth = uu * 0.025; for (let i = -2; i <= 2; i++) { c.beginPath(); c.moveTo(i * uu * 0.08, -uu * 1.78); c.lineTo(i * uu * 0.08, -uu * 1.42); c.stroke(); }
  });
  blit(base, x, y);
  const cx = x, cy = y - u * 1.6, a0 = spin ? now / 60 : 0.4;
  if (spin) { g.fillStyle = "rgba(225,232,200,0.35)"; g.beginPath(); g.arc(cx, cy, u * 0.72, 0, TAU); g.fill(); }
  else for (let i = 0; i < 4; i++) { const a = a0 + i * Math.PI / 2; inked(g, "#d8c27a", lw * 0.7, (c) => c.ellipse(cx + Math.cos(a) * u * 0.4, cy + Math.sin(a) * u * 0.4 * 0.8, u * 0.3, u * 0.1, a, 0, TAU)); }
  inked(g, "#5a4a3a", lw * 0.6, (c) => c.arc(cx, cy, u * 0.08, 0, TAU));
  if (spin) { g.strokeStyle = "rgba(255,255,255,0.7)"; g.lineWidth = Math.max(1, u * 0.03); for (let i = 0; i < 3; i++) { const t = ((now / 700 + i / 3) % 1), wx = cx + u * (0.8 + t * 1.6), wy = cy - u * 0.3 + i * u * 0.3; g.globalAlpha = 1 - t; g.beginPath(); g.moveTo(wx, wy); g.quadraticCurveTo(wx + u * 0.3, wy - u * 0.12, wx + u * 0.6, wy); g.stroke(); } g.globalAlpha = 1; }
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 8) worldLabel(spin ? `선풍기 · 윙-${(fi["전기"] || 0) > 0 ? ` ${Math.round(fi["전기"] / 60)}분` : ""}` : (fi["전기"] || 0) > 0 ? `선풍기 · ${Math.round(fi["전기"] / 60)}분 (여름 더위·밤에 돈다)` : "선풍기 · 전지를 끼우자", x, y - u * 2.6, u, "#f3ead8");
}
function drawJeondeung(st, x, y, u, lw, g, now) {   // 326장 전등: 돌 받침 장대 끝 구리 갓 아래 유리 알. 켜지면 필라멘트가 주황빛으로 달아오른다
  const fi = st[5] || {}, on = (fi["불"] || 0) > 0;
  const base = cachedSprite("jeondeung", 1.6, 3.6, 0.8, 3.4, (c, uu) => {
    const l = lineW(uu);
    groundShadow(c, 0, 0, uu * 0.6, uu * 0.2);
    inked(c, "#8f8a80", l, (p) => p.ellipse(0, -uu * 0.08, uu * 0.5, uu * 0.18, 0, 0, TAU));
    inked(c, "#7a5228", l, (p) => p.rect(-uu * 0.07, -uu * 2.9, uu * 0.14, uu * 2.85));
    inked(c, "#7a5228", l * 0.8, (p) => { p.moveTo(0, -uu * 2.85); p.lineTo(uu * 0.55, -uu * 2.85); p.lineTo(uu * 0.55, -uu * 2.75); p.lineTo(0, -uu * 2.75); p.closePath(); });
    c.strokeStyle = "#c87a3e"; c.lineWidth = uu * 0.03; c.beginPath(); c.moveTo(uu * 0.05, -uu * 0.4); c.quadraticCurveTo(uu * 0.25, -uu * 1.6, uu * 0.08, -uu * 2.7); c.stroke();   // 구리 줄
    inked(c, "#c87a3e", l * 0.8, (p) => { p.moveTo(uu * 0.3, -uu * 2.75); p.lineTo(uu * 0.8, -uu * 2.75); p.lineTo(uu * 0.66, -uu * 2.55); p.lineTo(uu * 0.44, -uu * 2.55); p.closePath(); });   // 구리 갓
  });
  blit(base, x, y);
  const bx = x + u * 0.55, by = y - u * 2.32;
  if (on) { const gl = g.createRadialGradient(bx, by, 0, bx, by, u * 0.9); gl.addColorStop(0, "rgba(255,230,150,0.75)"); gl.addColorStop(1, "rgba(255,200,100,0)"); g.fillStyle = gl; g.beginPath(); g.arc(bx, by, u * 0.9, 0, TAU); g.fill(); }
  inked(g, on ? "rgba(255,244,200,0.95)" : "rgba(220,235,245,0.6)", lw * 0.7, (c) => c.ellipse(bx, by, u * 0.2, u * 0.24, 0, 0, TAU));
  g.strokeStyle = on ? "#ff9a30" : "#5a4a3a"; g.lineWidth = Math.max(1, u * 0.03); g.beginPath(); g.moveTo(bx - u * 0.08, by + u * 0.08); g.quadraticCurveTo(bx, by - u * 0.14, bx + u * 0.08, by + u * 0.08); g.stroke();
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 8) worldLabel(on ? `전등 · ${Math.round((fi["불"] || 0) / 60)}분` : "전등 · 전지를 끼우자", x, y - u * 3.6, u, "#f3ead8");
}
function drawDuiju(st, x, y, u, lw, g, now) {   // 323장 나눔 뒤주: 네 발 달린 나무 뒤주, 가운데 둥근 마개. 먹을 것이 들면 뚜껑 틈으로 쌀알
  const fi = st[5] || {}, n = Object.entries(fi).reduce((a, [k, v]) => a + (foods.includes(k) ? v : 0), 0);
  const base = cachedSprite("duiju", 1.6, 2.2, 0.6, 1.9, (c, uu) => {
    const l = lineW(uu);
    groundShadow(c, 0, 0, uu * 0.95, uu * 0.28);
    for (const x0 of [-0.62, 0.62]) inked(c, "#6e4a26", l, (p) => p.rect((x0 - 0.08) * uu, -uu * 0.35, uu * 0.16, uu * 0.37));   // 다리
    inked(c, "#a5733f", l, (p) => p.rect(-uu * 0.8, -uu * 1.25, uu * 1.6, uu * 0.92));   // 몸통
    c.strokeStyle = "rgba(70,40,15,0.35)"; c.lineWidth = uu * 0.03; for (const yy of [-1.0, -0.75, -0.55]) { c.beginPath(); c.moveTo(-uu * 0.78, yy * uu); c.lineTo(uu * 0.78, yy * uu); c.stroke(); }
    inked(c, "#8a5a2e", l, (p) => { p.moveTo(-uu * 0.9, -uu * 1.25); p.lineTo(-uu * 0.78, -uu * 1.48); p.lineTo(uu * 0.78, -uu * 1.48); p.lineTo(uu * 0.9, -uu * 1.25); p.closePath(); });   // 뚜껑
    inked(c, "#c99a5e", l * 0.8, (p) => p.rect(-uu * 0.24, -uu * 1.1, uu * 0.48, uu * 0.42));   // 마개 널
    c.fillStyle = "#3a2410"; c.beginPath(); c.arc(0, -uu * 0.89, uu * 0.06, 0, TAU); c.fill();
  });
  blit(base, x, y);
  if (n > 0) { g.fillStyle = "#fbf8ef"; for (let i = 0; i < Math.min(5, n); i++) { g.beginPath(); g.ellipse(x + u * (-0.5 + i * 0.25), y - u * 1.5, u * 0.05, u * 0.03, i, 0, TAU); g.fill(); } }
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 9) worldLabel(n > 0 ? `나눔 뒤주 · 누구든 열 수 있다 (${n})` : "나눔 뒤주 · 텅 비었다", x, y - u * 2.2, u, "#f3ead8");
}
function drawYeonja(st, x, y, u, lw, g, now) {   // 연자방아: 넓은 둥근 돌판 위에 세운 맷돌 바퀴, 가운데 굴대와 말에 멜 채. 돌 땐 바퀴가 돌판을 따라 빙글
  const fi = st[5] || {}, busy = (fi["곡식"] || 0) > 0, horse = busy && curPeople().some((q) => (q[9] || []).includes("horse") && dist(q[1], q[2], st[2], st[3]) <= ((S.balance || {})["yeonja.horse"] ?? 8));
  const base = cachedSprite("yeonja", 4.2, 2.2, 2.1, 1.7, (c, uu) => {
    const l = lineW(uu);
    groundShadow(c, 0, 0, uu * 1.9, uu * 0.45);
    inked(c, "#8f8a80", l, (p) => p.ellipse(0, -uu * 0.25, uu * 1.8, uu * 0.55, 0, 0, TAU));
    inked(c, "#a39d90", l * 0.6, (p) => p.ellipse(0, -uu * 0.38, uu * 1.55, uu * 0.45, 0, 0, TAU));
    c.strokeStyle = "rgba(255,255,255,0.18)"; c.lineWidth = uu * 0.05; c.beginPath(); c.ellipse(0, -uu * 0.38, uu * 1.2, uu * 0.33, 0, Math.PI * 1.1, Math.PI * 1.7); c.stroke();
  });
  blit(base, x, y);
  const a = horse ? now / 900 : 0.6, wx = x + Math.cos(a) * u * 0.9, wy = y - u * 0.4 + Math.sin(a) * u * 0.25;
  g.strokeStyle = THEME.ink; g.lineWidth = u * 0.12; g.lineCap = "round"; g.beginPath(); g.moveTo(x, y - u * 0.9); g.lineTo(wx, wy - u * 0.55); g.stroke();
  g.strokeStyle = "#8a6237"; g.lineWidth = u * 0.07; g.beginPath(); g.moveTo(x, y - u * 0.9); g.lineTo(wx + Math.cos(a) * u * 0.9, wy - u * 0.55 + Math.sin(a) * u * 0.25); g.stroke();   // 채
  inked(g, "#7a5228", lw * 0.8, (c) => rrect(c, x - u * 0.09, y - u * 1.1, u * 0.18, u * 0.75, u * 0.05));   // 굴대
  inked(g, "#9c968a", lw, (c) => c.ellipse(wx, wy - u * 0.55, u * 0.22 + Math.abs(Math.sin(a)) * u * 0.25, u * 0.55, 0, 0, TAU));   // 둥근 돌 바퀴
  g.strokeStyle = "rgba(60,55,50,0.4)"; g.lineWidth = Math.max(1, u * 0.03); g.beginPath(); g.ellipse(wx, wy - u * 0.55, u * 0.08, u * 0.2, 0, 0, TAU); g.stroke();
  if (fi["가루"]) { g.fillStyle = "#f3ecd8"; g.beginPath(); g.ellipse(x - u * 0.9, y - u * 0.35, u * 0.35, u * 0.1, 0, 0, TAU); g.fill(); }
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 8) worldLabel(fi["가루"] ? `연자방아 · 가루 ${fi["가루"]}되!` : busy ? (horse ? `연자방아 · 찧는 중 ${fi["곡식"]}되` : "연자방아 · 말이 곁에 있어야 돈다") : "연자방아", x, y - u * 1.9, u, "#f3ead8");
}
function drawWheel(st, x, y, u, lw, g, now) {   // 돌림판: 낮은 통나무 받침 위 넓적한 돌판, 위에 빚다 만 흙 그릇. 돌판 무늬가 천천히 돈다
  const s = cachedSprite("wheel", 2.4, 1.8, 1.2, 1.5, (c, uu) => {
    const l = lineW(uu);
    groundShadow(c, 0, 0, uu * 0.9, uu * 0.25);
    inked(c, "#8a6237", l, (p) => rrect(p, -uu * 0.28, -uu * 0.55, uu * 0.56, uu * 0.55, uu * 0.08));   // 굴대 받침
    c.strokeStyle = "rgba(60,35,15,0.45)"; c.lineWidth = uu * 0.03; c.beginPath(); c.ellipse(0, -uu * 0.3, uu * 0.18, uu * 0.05, 0, 0, Math.PI); c.stroke();
    inked(c, "#9c968a", l, (p) => p.ellipse(0, -uu * 0.62, uu * 0.85, uu * 0.26, 0, 0, TAU));   // 돌판
    c.fillStyle = "rgba(255,255,255,0.18)"; c.beginPath(); c.ellipse(-uu * 0.3, -uu * 0.68, uu * 0.3, uu * 0.08, 0, 0, TAU); c.fill();
  });
  blit(s, x, y);
  const a = now / 500;
  g.strokeStyle = "rgba(70,60,50,0.45)"; g.lineWidth = Math.max(1, u * 0.03);
  for (let i = 0; i < 3; i++) { const t = a + i * 2.1; g.beginPath(); g.moveTo(x + Math.cos(t) * u * 0.25, y - u * 0.62 + Math.sin(t) * u * 0.07); g.lineTo(x + Math.cos(t) * u * 0.7, y - u * 0.62 + Math.sin(t) * u * 0.2); g.stroke(); }
  inked(g, "#b07a4a", lw * 0.8, (c) => { c.moveTo(x - u * 0.3, y - u * 0.66); c.quadraticCurveTo(x - u * 0.36, y - u * 1.05, x - u * 0.2, y - u * 1.15); c.lineTo(x + u * 0.2, y - u * 1.15); c.quadraticCurveTo(x + u * 0.36, y - u * 1.05, x + u * 0.3, y - u * 0.66); c.closePath(); });   // 빚는 그릇
  g.strokeStyle = "rgba(255,240,220,0.35)"; g.lineWidth = Math.max(1, u * 0.03); g.beginPath(); g.moveTo(x - u * 0.28, y - u * 0.85 + Math.sin(a) * u * 0.02); g.lineTo(x + u * 0.28, y - u * 0.85 + Math.sin(a) * u * 0.02); g.stroke();
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 6) worldLabel("돌림판 · 곁에서 토기를 빚으면 두 개", x, y - u * 1.6, u, "#f3ead8");
}
function drawBrewJar(st, x, y, u, lw, g, now) {   // 술독: 짚으로 허리를 감싼 뽀얀 질그릇 독, 괴는 중이면 거품이 뽀글, 다 익으면 용수가 꽂혀 있다
  const fi = st[5] || {}, on = (fi["익음"] || 0) > 0, ripe = !!fi["막걸리"];
  const s = cachedSprite("brewjar", 2.6, 2.6, 1.3, 2.3, (c, uu) => {
    const l = lineW(uu);
    groundShadow(c, 0, 0, uu * 0.95, uu * 0.26);
    inked(c, "#b9a283", l, (p) => { p.moveTo(-uu * 0.42, -uu * 1.45); p.bezierCurveTo(-uu * 1.05, -uu * 1.25, -uu * 0.95, -uu * 0.05, -uu * 0.45, 0); p.lineTo(uu * 0.45, 0); p.bezierCurveTo(uu * 0.95, -uu * 0.05, uu * 1.05, -uu * 1.25, uu * 0.42, -uu * 1.45); p.closePath(); });
    c.fillStyle = "rgba(255,250,235,0.35)"; c.beginPath(); c.ellipse(-uu * 0.42, -uu * 0.9, uu * 0.12, uu * 0.36, 0.2, 0, TAU); c.fill();
    inked(c, "#d9c07a", l * 0.7, (p) => { p.moveTo(-uu * 0.98, -uu * 0.85); p.quadraticCurveTo(0, -uu * 0.62, uu * 0.98, -uu * 0.85); p.lineTo(uu * 0.95, -uu * 0.55); p.quadraticCurveTo(0, -uu * 0.32, -uu * 0.95, -uu * 0.55); p.closePath(); });   // 짚 띠
    c.strokeStyle = "rgba(140,105,45,0.6)"; c.lineWidth = uu * 0.03; for (let k = -6; k <= 6; k++) { c.beginPath(); c.moveTo(k * uu * 0.14, -uu * (0.75 - Math.abs(k) * 0.008)); c.lineTo(k * uu * 0.15 + uu * 0.04, -uu * (0.45 - Math.abs(k) * 0.008)); c.stroke(); }
    inked(c, "#8f7a5c", l, (p) => p.ellipse(0, -uu * 1.45, uu * 0.45, uu * 0.13, 0, 0, TAU));
  });
  blit(s, x, y);
  if (on) { g.fillStyle = "rgba(250,246,230,0.85)"; for (let i = 0; i < 3; i++) { const t = (now / 900 + i / 3) % 1; g.globalAlpha = 1 - t; g.beginPath(); g.arc(x + (i - 1) * u * 0.18, y - u * 1.5 - t * u * 0.35, u * (0.05 + t * 0.04), 0, TAU); g.fill(); } g.globalAlpha = 1; }
  if (ripe) { inked(g, "#c9a46a", lw * 0.6, (c) => { c.moveTo(x - u * 0.12, y - u * 1.4); c.lineTo(x - u * 0.16, y - u * 2.1); c.lineTo(x + u * 0.16, y - u * 2.1); c.lineTo(x + u * 0.12, y - u * 1.4); c.closePath(); }); }   // 용수
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 8) worldLabel(ripe ? `술독 · 막걸리 ${fi["막걸리"]}사발!` : on ? `술독 · ${Math.floor(fi["익음"])}%` : "술독", x, y - u * 2.4, u, "#f3ead8");
}
function drawCrock(st, x, y, u, lw, g, now) {   // 장독: 배부른 갈색 독에 둥근 뚜껑, 볕을 받아 반들반들. 익는 중이면 김이 살짝, 다 익으면 뚜껑이 들썩
  const fi = st[5] || {}, on = (fi["익음"] || 0) > 0, ripe = !!fi["된장"];
  const s = cachedSprite("crock", 2.6, 2.6, 1.3, 2.3, (c, uu) => {
    const l = lineW(uu);
    groundShadow(c, 0, 0, uu * 1.0, uu * 0.28);
    for (const [ox, oy] of [[-0.9, -0.05], [0.85, 0.02], [0, 0.12]]) inked(c, "#8d8a80", l * 0.7, (p) => p.ellipse(ox * uu, oy * uu, uu * 0.28, uu * 0.14, 0, 0, TAU));   // 받침돌
    inked(c, "#7a4a2a", l, (p) => { p.moveTo(-uu * 0.45, -uu * 1.55); p.bezierCurveTo(-uu * 1.15, -uu * 1.35, -uu * 1.05, -uu * 0.05, -uu * 0.5, 0); p.lineTo(uu * 0.5, 0); p.bezierCurveTo(uu * 1.05, -uu * 0.05, uu * 1.15, -uu * 1.35, uu * 0.45, -uu * 1.55); p.closePath(); });
    c.fillStyle = "rgba(255,230,200,0.35)"; c.beginPath(); c.ellipse(-uu * 0.45, -uu * 0.95, uu * 0.14, uu * 0.42, 0.2, 0, TAU); c.fill();   // 볕 받은 윤
    c.strokeStyle = "rgba(60,35,20,0.45)"; c.lineWidth = Math.max(1, uu * 0.04); c.beginPath(); c.ellipse(0, -uu * 0.75, uu * 0.85, uu * 0.12, 0, 0.1, Math.PI - 0.1); c.stroke();   // 띠
    inked(c, "#6a3f24", l, (p) => p.ellipse(0, -uu * 1.55, uu * 0.5, uu * 0.14, 0, 0, TAU));   // 아가리
  });
  blit(s, x, y);
  const lift = ripe ? Math.abs(Math.sin(now / 300)) * u * 0.08 : 0;
  if (fi["열림"]) {   // 285장: 뚜껑 열고 볕 쬐는 장독 (뚜껑은 곁에 비스듬히 기대 둔다, 아가리에 장 빛)
    g.fillStyle = fi["젖음"] ? "#5a4a3a" : "#4a2a14"; g.beginPath(); g.ellipse(x, y - u * 1.55, u * 0.44, u * 0.11, 0, 0, TAU); g.fill();
    g.fillStyle = "rgba(255,230,160,0.45)"; g.beginPath(); g.ellipse(x - u * 0.12, y - u * 1.57, u * 0.16, u * 0.04, 0, 0, TAU); g.fill();
    inked(g, "#8a5532", lw, (c) => c.ellipse(x + u * 0.95, y - u * 0.45, u * 0.17, u * 0.55, 0.35, 0, TAU));
  } else {
  inked(g, "#8a5532", lw, (c) => c.ellipse(x, y - u * 1.62 - lift, u * 0.58, u * 0.17, 0, 0, TAU));   // 뚜껑
  inked(g, "#8a5532", lw * 0.7, (c) => c.ellipse(x, y - u * 1.75 - lift, u * 0.12, u * 0.07, 0, 0, TAU));
  }
  if (on || ripe) {   // 구수한 김
    g.strokeStyle = ripe ? "rgba(240,225,190,0.75)" : "rgba(240,235,220,0.4)"; g.lineWidth = Math.max(1, u * 0.05); g.lineCap = "round";
    for (let i = 0; i < (ripe ? 3 : 1); i++) { const t = (now / 1400 + i / 3) % 1, sx = x + (i - 1) * u * 0.25; g.globalAlpha = 1 - t; g.beginPath(); g.moveTo(sx, y - u * 1.9 - t * u * 0.9); g.quadraticCurveTo(sx + u * 0.15, y - u * 2.1 - t * u * 0.9, sx, y - u * 2.3 - t * u * 0.9); g.stroke(); } g.globalAlpha = 1;
  }
  if (Object.keys(fi).some((key) => key.startsWith("박이:"))) {   // 699장: 장아찌 박은 장독 — 뚜껑 위 누름돌
    const ly = y - u * (fi["열림"] ? 1.55 : 1.8);
    inked(g, "#9a9a92", lw, (c) => c.ellipse(x + u * 0.08, ly - u * 0.06, u * 0.26, u * 0.15, -0.15, 0, TAU));
    g.fillStyle = "rgba(255,255,255,0.35)"; g.beginPath(); g.ellipse(x - u * 0.02, ly - u * 0.12, u * 0.09, u * 0.04, -0.15, 0, TAU); g.fill();
  }
  if (fi["채송화"] != null) {   // 677장: 장독대 둘레 채송화 (싹 → 여름·가을 꽃)
    const open = !(S.wx && (S.wx.w === "rain" || S.wx.w === "storm" || S.wx.w === "cloudy")) && ((S.snaps[S.snaps.length - 1] || {}).dark || 0) < 0.4;
    for (let k = 0; k < 12; k++) { const a = Math.PI * (0.05 + 0.9 * k / 11), px = x + Math.cos(a) * u * 1.25, py = y + Math.sin(a) * u * 0.42 + u * 0.05; if (fi["채송화꽃"]) drawPortulaca(g, px, py, u * 1.1, lw, k + st[0], open, false); else { g.strokeStyle = "#6a9a3a"; g.lineWidth = u * 0.05; g.beginPath(); g.moveTo(px, py); g.lineTo(px - u * 0.05, py - u * 0.12); g.moveTo(px, py); g.lineTo(px + u * 0.05, py - u * 0.12); g.stroke(); } }
  }
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 8) worldLabel(ripe ? "장독 · 된장!" : on ? `장독 · ${Math.floor(fi["익음"])}%` : "장독", x, y - u * 2.6, u, "#f3ead8");
}
function drawLoom(st, x, y, u, lw, g, now) {
  const fi = st[5] || {}, on = (fi["짜는"] || 0) > 0, T = (S.balance || {})["loom.time"] ?? 120;
  const s = cachedSprite("loombase", 3.4, 3.6, 1.7, 3.3, (c, uu) => {
    const l = lineW(uu);
    groundShadow(c, 0, 0, uu * 1.5, uu * 0.32);
    inked(c, "#8a6237", l, (p) => rrect(p, -uu * 1.4, -uu * 0.3, uu * 2.8, uu * 0.28, uu * 0.08));   // 앉는 받침
    for (const px of [-1.15, 1.0]) inked(c, "#8a6237", l, (p) => rrect(p, px * uu, -uu * 3.0, uu * 0.17, uu * 2.8, uu * 0.05));   // 기둥
    inked(c, "#9a7044", l, (p) => rrect(p, -uu * 1.3, -uu * 3.1, uu * 2.6, uu * 0.2, uu * 0.06));   // 위 가로대
    inked(c, "#9a7044", l, (p) => rrect(p, -uu * 1.2, -uu * 0.75, uu * 2.4, uu * 0.17, uu * 0.05));   // 천 감는 대
    c.strokeStyle = "rgba(235,222,180,0.95)"; c.lineWidth = Math.max(1, uu * 0.035); c.beginPath();
    for (let i = 0; i < 11; i++) { const xx = -uu * 0.9 + i * uu * 0.18; c.moveTo(xx, -uu * 2.9); c.lineTo(xx, -uu * 0.75); } c.stroke();   // 날실
    for (const [xx, yy] of [[-0.95, -2.95], [0.95, -2.95]]) { c.fillStyle = "#6f6b64"; c.beginPath(); c.arc(xx * uu, yy * uu + uu * 0.35, uu * 0.12, 0, TAU); c.fill(); }   // 돌 추
  });
  blit(s, x, y);
  const prog = on ? 1 - Math.min(1, fi["짜는"] / T) : fi["삼베"] ? 1 : 0;
  if (prog > 0) {   // 짜인 삼베
    const h = u * 2.0 * prog, top = y - u * 0.75 - h;
    inked(g, "#dccb9c", lw * 0.7, (c) => rrect(c, x - u * 0.95, top, u * 1.9, h, u * 0.04));
    g.strokeStyle = "rgba(120,100,60,0.35)"; g.lineWidth = Math.max(1, u * 0.03); g.beginPath();
    for (let yy = top + u * 0.12; yy < y - u * 0.8; yy += u * 0.12) { g.moveTo(x - u * 0.9, yy); g.lineTo(x + u * 0.9, yy); } g.stroke();
  }
  if (on) {   // 북이 오간다
    const sx = x + Math.sin(now / 260) * u * 0.85, sy = y - u * 0.85 - u * 2.0 * prog;
    inked(g, "#b08a55", lw * 0.6, (c) => c.ellipse(sx, sy, u * 0.28, u * 0.08, 0, 0, TAU));
  }
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 8) worldLabel(on ? `베틀 · ${Math.ceil(fi["짜는"])}초` : fi["삼베"] ? "베틀 · 삼베!" : "베틀", x, y - u * 3.6, u, "#f3ead8");
}
// 그물: 강가 말뚝 두 개 사이 늘어진 그물코. 걸린 물고기가 은빛으로 퍼덕인다 (inv: 물고기, 질김)
function drawNet(st, x, y, u, lw, g, now) {
  const fi = st[5] || {}, n = fi["물고기"] || 0, worn = (fi["질김"] ?? 100) < 30;
  const x0 = x - u * 1.3, x1 = x + u * 1.3, top = y - u * 1.5;
  groundShadow(g, x, y, u * 1.4, u * 0.25);
  for (const px of [x0, x1]) inked(g, "#7a5530", lw, (c) => rrect(c, px - u * 0.09, top - u * 0.2, u * 0.18, u * 1.75, u * 0.05));
  g.strokeStyle = worn ? "rgba(200,185,150,0.75)" : "rgba(235,222,185,0.9)"; g.lineWidth = Math.max(1, u * 0.04);
  const sag = (t) => top + Math.sin(t * Math.PI) * u * 0.25;
  for (let i = 0; i <= 4; i++) { const yy = i * u * 0.3; g.beginPath(); for (let k = 0; k <= 10; k++) { const t = k / 10; const px = x0 + (x1 - x0) * t; k ? g.lineTo(px, sag(t) + yy) : g.moveTo(px, sag(t) + yy); } g.stroke(); }
  for (let k = 0; k <= 8; k++) { if (worn && k % 3 === 1) continue; const t = k / 8, px = x0 + (x1 - x0) * t; g.beginPath(); g.moveTo(px, sag(t)); g.lineTo(px, sag(t) + u * 1.2); g.stroke(); }
  for (let i = 0; i < Math.min(n, 6); i++) {
    const fx = x0 + u * (0.5 + (i % 3) * 0.75), fy = top + u * (0.45 + Math.floor(i / 3) * 0.45), wig = Math.sin(now / 140 + i * 2) * 0.25;
    inked(g, "#b9c6cf", lw * 0.6, (c) => c.ellipse(fx, fy, u * 0.22, u * 0.09, wig, 0, TAU));
    g.fillStyle = "#8fa2b0"; g.beginPath(); g.moveTo(fx + Math.cos(wig) * u * 0.2, fy + Math.sin(wig) * u * 0.2); g.lineTo(fx + Math.cos(wig) * u * 0.34 - Math.sin(wig) * u * 0.1, fy + Math.sin(wig) * u * 0.34 + u * 0.1); g.lineTo(fx + Math.cos(wig) * u * 0.34 + Math.sin(wig) * u * 0.1, fy + Math.sin(wig) * u * 0.34 - u * 0.1); g.fill();
  }
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 9) worldLabel(n ? `그물 · 물고기 ${n}` : "그물", x, y - u * 2.1, u, "#f3ead8");
}
// 큰 돌: 집채만 한 둥그스름한 바위 (주인 없음). 끄는 중이면 밑에 굴림목, 앞으로 밧줄이 팽팽하다
function drawBigStone(st, x, y, u, lw, g, now) {
  const fi = st[5] || {}, led = fi["앞잡이"] != null;
  if (led || fi["닿음"]) for (const dx of [-1.1, 0, 1.1]) inked(g, "#9c7446", lw * 0.7, (c) => c.ellipse(x + dx * u + (led ? Math.sin(now / 300 + dx) * u * 0.08 : 0), y - u * 0.05, u * 0.18, u * 0.16, 0, 0, TAU));
  const s = cachedSprite("bigstone" + (st[0] % 3), 4.2, 3.2, 2.1, 2.9, (c, uu) => {
    const l = lineW(uu), k = 1 + (st[0] % 3) * 0.06;
    groundShadow(c, 0, 0, uu * 1.9, uu * 0.45);
    inked(c, "#8d8a80", l, (p) => { p.moveTo(-uu * 1.8 * k, -uu * 0.1); p.quadraticCurveTo(-uu * 1.9 * k, -uu * 1.3, -uu * 0.9, -uu * 1.9); p.quadraticCurveTo(uu * 0.3, -uu * 2.4, uu * 1.3 * k, -uu * 1.7); p.quadraticCurveTo(uu * 1.95 * k, -uu * 0.9, uu * 1.7 * k, -uu * 0.05); p.quadraticCurveTo(0, uu * 0.25, -uu * 1.8 * k, -uu * 0.1); });
    c.fillStyle = "#a8a498"; c.beginPath(); c.ellipse(-uu * 0.25, -uu * 1.75, uu * 1.0, uu * 0.32, -0.12, 0, TAU); c.fill();   // 납작한 윗면
    c.strokeStyle = "rgba(60,55,50,0.4)"; c.lineWidth = l * 0.6;
    for (const [a, b, d] of [[-1.2, -0.9, 0.5], [0.6, -1.0, 0.4], [0.1, -0.5, 0.6]]) { c.beginPath(); c.moveTo(a * uu, b * uu); c.lineTo((a + d) * uu, (b + 0.12) * uu); c.stroke(); }
    c.fillStyle = "#7a9a52"; for (const [a, b] of [[-1.5, -0.25], [1.35, -0.3]]) { c.beginPath(); c.ellipse(a * uu, b * uu, uu * 0.28, uu * 0.1, 0, 0, TAU); c.fill(); }   // 이끼
  });
  blit(s, x, y);
  if (led) {   // 밧줄: 돌에서 앞잡이 쪽으로
    const snap = S.snaps && S.snaps[S.snaps.length - 1], who = snap && snap.ps && snap.ps.find((p) => p[0] === fi["앞잡이"]), me = S.me && S.me.id === fi["앞잡이"];
    const tx = me && S.pos ? S.pos.x : who ? who[1] : null, ty = me && S.pos ? S.pos.y : who ? who[2] : null;
    if (tx != null && dist(tx, ty, st[2], st[3]) < 6) { const ex = x + (tx - st[2]) * u, ey = y + (ty - st[3]) * u; g.strokeStyle = THEME.ink; g.lineWidth = Math.max(2.5, u * 0.13); g.beginPath(); g.moveTo(x, y - u * 1.0); g.quadraticCurveTo((x + ex) / 2, Math.max(y - u * 1.0, ey - u * 0.9) + u * 0.25, ex, ey - u * 0.9); g.stroke(); g.strokeStyle = "#c8a86a"; g.lineWidth = Math.max(1.5, u * 0.08); g.stroke(); }
  }
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 10) worldLabel(fi["닿음"] ? "큰 돌 · 받침을 괴자" : led ? "큰 돌 · 영차!" : "큰 돌", x, y - u * 3.0, u, "#f3ead8");
}
// 고인돌: 받침돌 둘 위에 넓적한 덮개돌. 제사를 지낸 날엔 앞에 음식 그릇과 은은한 빛
function drawDolmen(st, x, y, u, lw, g, now) {
  const fi = st[5] || {}, ward = fi["지킴"] != null;
  const s = cachedSprite("dolmen", 5.0, 3.8, 2.5, 3.4, (c, uu) => {
    const l = lineW(uu);
    groundShadow(c, 0, 0, uu * 2.2, uu * 0.5);
    for (const px of [-1.15, 1.0]) inked(c, "#86837a", l, (p) => { p.moveTo(px * uu - uu * 0.4, 0); p.lineTo(px * uu - uu * 0.32, -uu * 1.6); p.lineTo(px * uu + uu * 0.35, -uu * 1.65); p.lineTo(px * uu + uu * 0.42, 0); p.closePath(); });
    c.fillStyle = "rgba(40,35,30,0.55)"; c.fillRect(-uu * 0.75, -uu * 1.55, uu * 1.4, uu * 1.5);   // 돌방 그늘
    inked(c, "#9a968b", l, (p) => { p.moveTo(-uu * 2.3, -uu * 1.6); p.quadraticCurveTo(-uu * 2.2, -uu * 2.5, -uu * 0.6, -uu * 2.65); p.quadraticCurveTo(uu * 1.4, -uu * 2.75, uu * 2.3, -uu * 2.2); p.quadraticCurveTo(uu * 2.4, -uu * 1.6, uu * 1.9, -uu * 1.5); p.quadraticCurveTo(0, -uu * 1.35, -uu * 2.3, -uu * 1.6); });
    c.fillStyle = "#b3afa3"; c.beginPath(); c.ellipse(-uu * 0.1, -uu * 2.4, uu * 1.7, uu * 0.22, -0.05, 0, TAU); c.fill();
    c.strokeStyle = "rgba(60,55,50,0.45)"; c.lineWidth = l * 0.7;   // 새긴 홈 (별자리 같은 구멍)
    for (const [a, b] of [[-1.2, -2.35], [-0.6, -2.45], [0.2, -2.4], [0.9, -2.3]]) { c.beginPath(); c.arc(a * uu, b * uu, uu * 0.06, 0, TAU); c.stroke(); }
  });
  if (ward) { const a = 0.18 + Math.sin(now / 700) * 0.06; const gr = g.createRadialGradient(x, y - u, u * 0.3, x, y - u, u * 4); gr.addColorStop(0, `rgba(255,236,180,${a})`); gr.addColorStop(1, "rgba(255,236,180,0)"); g.fillStyle = gr; g.beginPath(); g.arc(x, y - u, u * 4, 0, TAU); g.fill(); }
  blit(s, x, y);
  if (ward) { inked(g, "#b9784a", lw * 0.6, (c) => c.ellipse(x, y + u * 0.35, u * 0.35, u * 0.12, 0, 0, TAU)); g.fillStyle = "#e8c070"; g.beginPath(); g.ellipse(x, y + u * 0.28, u * 0.22, u * 0.08, 0, 0, TAU); g.fill(); }
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 10) worldLabel(ward ? "고인돌 · 조상이 지켜 준다" : "고인돌", x, y - u * 3.2, u, "#f3ead8");
}
// 마을 종: 장대 두 개에 가로대, 가운데 구리 종. 가까이 가면 이름표
function drawBell(st, x, y, u, lw, g, now) {
  const s = cachedSprite("bell", 2.8, 3.8, 1.4, 3.4, (c, uu) => {
    const l = lineW(uu);
    groundShadow(c, 0, 0, uu * 1.1, uu * 0.3);
    for (const px of [-0.9, 0.9]) inked(c, "#8a6237", l, (p) => rrect(p, px * uu - uu * 0.1, -uu * 3.0, uu * 0.2, uu * 3.0, uu * 0.06));
    inked(c, "#8a6237", l, (p) => rrect(p, -uu * 1.15, -uu * 3.15, uu * 2.3, uu * 0.24, uu * 0.08));
    c.strokeStyle = THEME.ink; c.lineWidth = l; c.beginPath(); c.moveTo(0, -uu * 2.92); c.lineTo(0, -uu * 2.6); c.stroke();
    inked(c, "#c97a45", l, (p) => { p.moveTo(-uu * 0.18, -uu * 2.62); p.quadraticCurveTo(-uu * 0.5, -uu * 2.4, -uu * 0.58, -uu * 1.75); p.lineTo(uu * 0.58, -uu * 1.75); p.quadraticCurveTo(uu * 0.5, -uu * 2.4, uu * 0.18, -uu * 2.62); p.closePath(); });
    c.fillStyle = "rgba(255,220,170,0.6)"; c.beginPath(); c.ellipse(-uu * 0.22, -uu * 2.25, uu * 0.08, uu * 0.28, 0.2, 0, TAU); c.fill();
    c.fillStyle = "#6b3f1f"; c.beginPath(); c.arc(0, -uu * 1.7, uu * 0.1, 0, TAU); c.fill();
  });
  blit(s, x, y);
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 8) worldLabel("마을 종", x, y - u * 3.5, u, "#f3ead8");
}
// 함정: 나뭇가지를 엇갈려 덮고 마른풀을 흩은 구덩이. 미끼가 있으면 위에 고기가 얹혀 있다.
// 호랑이가 빠지면 덮개가 무너져 시커먼 구멍이 드러나고 흙먼지가 튄다 (호랑이는 creatures 가 그 위에 그린다)
function drawTrap(st, x, y, u, lw, g, now) {
  const fi = st[5] || {}, caught = (S.tigers || []).some((t) => t[4] === "trapped" && dist(t[1], t[2], st[2], st[3]) < 1.5);
  blob(g, x, y, u * 1.25, u * 0.62, "#6b4a2b", lw);   // 파낸 흙 둔덕
  blob(g, x, y + u * 0.04, u * 1.0, u * 0.48, caught ? "#1d140c" : "#3b2a1a", lw * 0.8);
  if (!caught) {
    g.strokeStyle = "#8a6237"; g.lineCap = "round";
    for (let i = 0; i < 6; i++) {   // 엇갈린 나뭇가지
      const a = (i / 6) * Math.PI + 0.3, r = u * 0.95;
      g.lineWidth = Math.max(1.5, u * 0.09); g.beginPath(); g.moveTo(x - Math.cos(a) * r, y - Math.sin(a) * r * 0.46); g.lineTo(x + Math.cos(a) * r, y + Math.sin(a) * r * 0.46); g.stroke();
    }
    g.strokeStyle = "#d8c27a"; g.lineWidth = Math.max(1, u * 0.05);
    for (let i = 0; i < 14; i++) {   // 흩은 마른풀
      const a = i * 2.4, r = u * (0.2 + (i % 5) * 0.16), px = x + Math.cos(a) * r, py = y + Math.sin(a) * r * 0.45;
      g.beginPath(); g.moveTo(px, py); g.lineTo(px + u * 0.12, py - u * 0.14); g.stroke();
    }
    if (fi["미끼"]) { const im = iconCanvas("생고기"); if (im) g.drawImage(im, x - u * 0.35, y - u * 0.55, u * 0.7, u * 0.7); }
  } else {
    g.fillStyle = "rgba(120,90,60,0.55)";   // 튀는 흙먼지
    for (let i = 0; i < 6; i++) { const t = ((now / 700) + i / 6) % 1, a = i * 1.05; g.globalAlpha = 1 - t; g.beginPath(); g.arc(x + Math.cos(a) * u * (0.8 + t), y - u * 0.2 - t * u * 0.6, u * 0.12, 0, TAU); g.fill(); }
    g.globalAlpha = 1;
  }
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 8) worldLabel(fi["미끼"] ? "함정 · 미끼" : "함정", x, y - u * 1.1, u, "#f3ead8");
}
// 얼음 구멍: 깨진 얼음 조각이 둘레에 흩어진 검은 물구멍. 다시 얼어 갈수록 가장자리에 살얼음이 낀다 (inv = {"남은": 초})
function drawIceHole(st, x, y, u, lw, g, now) {
  const left = (st[5] || {})["남은"] || 0, k = Math.max(0, Math.min(1, left / ((S.balance || {})["fish.hole_life"] || 600)));
  g.save(); g.translate(x, y);
  for (let i = 0; i < 7; i++) {   // 깨 낸 얼음 조각
    const a = i * 0.9 + st[0] * 0.37, r = u * (0.95 + (i % 3) * 0.12);
    inked(g, "#eef6fb", lw * 0.6, (c) => { const cx = Math.cos(a) * r, cy = Math.sin(a) * r * 0.55; c.moveTo(cx - u * 0.14, cy); c.lineTo(cx, cy - u * 0.1); c.lineTo(cx + u * 0.16, cy + u * 0.02); c.lineTo(cx + u * 0.02, cy + u * 0.09); c.closePath(); });
  }
  blob(g, 0, 0, u * 0.75, u * 0.42, "#cfe3ee", lw);
  const ir = 0.25 + 0.4 * k;   // 남은 시간만큼 물구멍이 크다
  blob(g, 0, u * 0.02, u * ir, u * ir * 0.55, "#24404f", 0);
  g.strokeStyle = "rgba(150,200,230,0.6)"; g.lineWidth = Math.max(1, u * 0.04);
  const t = (now / 900) % 1; g.beginPath(); g.ellipse(0, u * 0.02, u * ir * (0.4 + t * 0.5), u * ir * 0.55 * (0.4 + t * 0.5), 0, 0, TAU); g.globalAlpha = 1 - t; g.stroke(); g.globalAlpha = 1;   // 물결
  g.restore();
}
function drawBoundRope(x, y, u, now) {   // 포승줄: 몸통을 세 번 감은 굵은 새끼줄과 등 뒤 매듭, 늘어진 끝
  const g = ctx; g.save(); g.lineCap = "round";
  for (let i = 0; i < 3; i++) {
    const yy = y - u * (0.55 + i * 0.28);
    for (const [c, w] of [[THEME.ink, 0.16], ["#c9a66b", 0.09]]) { g.strokeStyle = c; g.lineWidth = u * w; g.beginPath(); g.ellipse(x, yy, u * 0.34, u * 0.09, 0, 0, Math.PI); g.stroke(); }
  }
  const sw = Math.sin(now / 500) * u * 0.08;
  for (const [c, w] of [[THEME.ink, 0.14], ["#c9a66b", 0.07]]) { g.strokeStyle = c; g.lineWidth = u * w; g.beginPath(); g.moveTo(x + u * 0.3, y - u * 0.8); g.quadraticCurveTo(x + u * 0.7 + sw, y - u * 0.4, x + u * 0.55 + sw, y + u * 0.05); g.stroke(); }
  g.fillStyle = "#c9a66b"; g.strokeStyle = THEME.ink; g.lineWidth = u * 0.05; g.beginPath(); g.arc(x + u * 0.3, y - u * 0.8, u * 0.11, 0, TAU); g.fill(); g.stroke();
  g.restore();
}
function drawCat(ct, x, y, u, now) {   // 고양이: 얼룩 치즈 고양이. 걸을 땐 꼬리를 세우고, 밤엔 몸을 동그랗게 말고 잔다. 내 고양이는 빨간 목줄
  const g = ctx, lw = lineW(u) * 0.8, id = ct[0], mine = S.me && ct[3] === S.me.id, sleep = ct[5], k = u * 0.6;
  if (!onScreen(x, y, 60)) return;
  const prev = (S.catPrev || (S.catPrev = {}))[id], face = prev && Math.abs(ct[1] - prev) > 0.01 ? (ct[1] < prev ? -1 : 1) : (S.catFace || (S.catFace = {}))[id] || 1;
  S.catFace[id] = face; S.catPrev[id] = ct[1];
  g.save(); g.translate(x, y);
  groundShadow(g, 0, 0, k * 1.3, k * 0.35);
  const fur = "#e7a65a", dark = "#b8743a";
  if (sleep) {
    blob(g, 0, -k * 0.45, k * 1.1, k * 0.6, fur, lw);
    g.strokeStyle = dark; g.lineWidth = Math.max(1, k * 0.12); g.lineCap = "round"; g.beginPath(); g.arc(0, -k * 0.45, k * 0.75, 0.3, 2.3); g.stroke();
    blob(g, face * k * 0.65, -k * 0.55, k * 0.45, k * 0.38, fur, lw);
    for (const e of [-1, 1]) inked(g, fur, lw * 0.7, (c) => { c.moveTo(face * k * 0.65 + e * k * 0.32, -k * 0.75); c.lineTo(face * k * 0.65 + e * k * 0.18, -k * 1.05); c.lineTo(face * k * 0.65 + e * k * 0.02, -k * 0.82); c.closePath(); });
    g.strokeStyle = THEME.ink; g.lineWidth = Math.max(1, k * 0.07); for (const e of [-1, 1]) { g.beginPath(); g.arc(face * k * 0.65 + e * k * 0.16, -k * 0.58, k * 0.08, 0.2, Math.PI - 0.2); g.stroke(); }
    const zt = (now / 1500 + id) % 1; g.font = `bold ${Math.round(k * 0.6)}px sans-serif`; g.fillStyle = `rgba(80,80,120,${1 - zt})`; g.textAlign = "center"; g.fillText("z", face * k * 0.9, -k * (1.3 + zt * 0.8));
  } else {
    const step = Math.sin(now / 120 + id), tail = Math.sin(now / 400 + id) * 0.4;
    g.strokeStyle = THEME.ink; g.lineWidth = lw * 1.8; g.lineCap = "round"; g.beginPath(); g.moveTo(-face * k * 0.75, -k * 0.75); g.quadraticCurveTo(-face * k * (1.3 + tail * 0.3), -k * 1.2, -face * k * (1.0 + tail), -k * 1.9); g.stroke();
    g.strokeStyle = fur; g.lineWidth = lw * 1.0; g.stroke();
    for (const lx of [-0.45, 0.45]) { g.strokeStyle = THEME.ink; g.lineWidth = lw * 1.6; g.beginPath(); g.moveTo(lx * k, -k * 0.5); g.lineTo(lx * k + step * k * 0.1 * Math.sign(lx), -k * 0.05); g.stroke(); g.strokeStyle = fur; g.lineWidth = lw * 0.8; g.stroke(); }
    blob(g, 0, -k * 0.7, k * 0.85, k * 0.42, fur, lw);
    g.fillStyle = dark; for (const sx of [-0.3, 0, 0.3]) { g.beginPath(); g.ellipse(sx * k, -k * 0.95, k * 0.08, k * 0.16, 0.2, 0, TAU); g.fill(); }
    const hx = face * k * 0.75, hy = -k * 1.15;
    for (const e of [-1, 1]) inked(g, fur, lw * 0.7, (c) => { c.moveTo(hx + e * k * 0.32, hy - k * 0.2); c.lineTo(hx + e * k * 0.22, hy - k * 0.62); c.lineTo(hx + e * k * 0.02, hy - k * 0.33); c.closePath(); });
    blob(g, hx, hy, k * 0.42, k * 0.36, fur, lw);
    g.fillStyle = THEME.ink; for (const e of [-1, 1]) { g.beginPath(); g.ellipse(hx + e * k * 0.15 + face * k * 0.05, hy - k * 0.04, k * 0.05, k * 0.08, 0, 0, TAU); g.fill(); }
    g.fillStyle = "#e88b8b"; g.beginPath(); g.arc(hx + face * k * 0.08, hy + k * 0.1, k * 0.05, 0, TAU); g.fill();
    g.strokeStyle = "rgba(60,40,20,0.6)"; g.lineWidth = 1; g.beginPath(); for (const e of [-1, 1]) { g.moveTo(hx + e * k * 0.2, hy + k * 0.12); g.lineTo(hx + e * k * 0.55, hy + k * 0.08); } g.stroke();
    if (mine) { g.strokeStyle = "#c0392b"; g.lineWidth = Math.max(1.5, k * 0.1); g.beginPath(); g.arc(hx - face * k * 0.05, hy + k * 0.05, k * 0.3, 0.6, 2.5); g.stroke(); }
  }
  g.restore();
  if (S.pos && dist(ct[1], ct[2], S.pos.x, S.pos.y) < 6) worldLabel(mine ? "우리 고양이" : ct[4] > 0 ? `들고양이 (${ct[4]}/${(S.balance || {})["cat.tame"] ?? 3})` : "들고양이", x, y - u * 1.3, u, "#ffe2b8");
}
function drawOnsen(os, x, y, u, now) {   // 온천: 둥근 바위가 둘러싼 옥빛 샘, 보글보글 거품, 하늘로 오르는 굵은 김 (멀리서도 보인다)
  const g = ctx, seed = Math.round(os[0] * 3 + os[1]);
  if (!onScreen(x, y - u * 4, 260)) return;
  const winter = S.wx && S.wx.season === "겨울";
  g.save();
  g.fillStyle = "rgba(60,50,40,0.25)"; g.beginPath(); g.ellipse(x, y + u * 0.2, u * 2.6, u * 1.1, 0, 0, TAU); g.fill();
  inked(g, "#7fa9a0", lineW(u), (c) => c.ellipse(x, y, u * 2.1, u * 0.9, 0, 0, TAU));
  const gr = g.createRadialGradient(x - u * 0.3, y - u * 0.15, u * 0.1, x, y, u * 2.0); gr.addColorStop(0, "#c9f0e6"); gr.addColorStop(1, "#4f9c96");
  g.fillStyle = gr; g.beginPath(); g.ellipse(x, y, u * 1.85, u * 0.72, 0, 0, TAU); g.fill();
  for (let i = 0; i < 5; i++) { const t = ((now / 900) + i * 0.21 + seed * 0.07) % 1, bx = x + Math.sin(seed + i * 1.7) * u * 1.1, by = y + Math.cos(seed * 0.5 + i) * u * 0.35; g.strokeStyle = `rgba(255,255,255,${0.7 * (1 - t)})`; g.lineWidth = Math.max(1, u * 0.04); g.beginPath(); g.ellipse(bx, by, u * (0.08 + t * 0.25), u * (0.04 + t * 0.1), 0, 0, TAU); g.stroke(); }
  for (let i = 0; i < 9; i++) {   // 둘레 바위
    const a = i / 9 * TAU + seed * 0.3, rx = x + Math.cos(a) * u * 2.15, ry = y + Math.sin(a) * u * 0.95, r = u * (0.32 + 0.14 * Math.abs(Math.sin(seed + i * 2.1)));
    blob(g, rx, ry, r * 1.15, r * 0.8, i % 3 ? "#9a948a" : "#857f76", lineW(u) * 0.8, a);
    if (winter) { g.fillStyle = "#f6fbff"; g.beginPath(); g.ellipse(rx, ry - r * 0.45, r * 0.8, r * 0.3, 0, 0, TAU); g.fill(); }
  }
  for (let i = 0; i < 7; i++) {   // 김: 뭉게뭉게 솟아 흩어진다
    const t = ((now / 2600) + i / 7) % 1, sx = x + Math.sin(i * 2.3 + seed) * u * 0.8 + Math.sin(now / 1300 + i) * u * 0.4 * t, sy = y - u * 0.3 - t * u * 6.5, r = u * (0.5 + t * 1.4);
    g.fillStyle = `rgba(255,255,255,${(winter ? 0.55 : 0.4) * Math.sin(t * Math.PI)})`; g.beginPath(); g.arc(sx, sy, r, 0, TAU); g.fill();
  }
  g.restore();
  if (S.pos && dist(os[0], os[1], S.pos.x, S.pos.y) < 9) worldLabel("온천", x, y - u * 1.6, u, "#e8fff8");
}
function drawSlide(ls, toX, toY, u, now) {   // 산사태: 경고 땐 벼랑에서 자갈이 통통 굴러 내리고 묻힐 자리에 붉은 점선, 무너진 뒤엔 바위 섞인 흙더미
  const g = ctx, x = toX(ls[0]), y = toY(ls[1]), r = ls[2] * u, cx = toX(ls[5]), cy = toY(ls[6]);
  if (!onScreen(x, y, r + 200)) return;
  g.save();
  if (ls[7]) {   // 435장 눈사태: 경고 땐 벼랑에서 하얀 눈가루가 흘러내리고 푸른 점선, 무너진 뒤엔 뭉게뭉게 눈 더미
    if (!ls[3]) {
      const pulse = 0.5 + 0.5 * Math.sin(now / 160);
      g.strokeStyle = `rgba(60,110,190,${0.45 + 0.4 * pulse})`; g.lineWidth = Math.max(2, u * 0.1); g.setLineDash([u * 0.5, u * 0.35]);
      g.beginPath(); g.ellipse(x, y, r, r * 0.55, 0, 0, TAU); g.stroke(); g.setLineDash([]);
      g.fillStyle = "rgba(80,130,210,0.08)"; g.beginPath(); g.ellipse(x, y, r, r * 0.55, 0, 0, TAU); g.fill();
      for (let i = 0; i < 12; i++) {   // 흘러내리는 눈덩이
        const k = ((now / 700 + i * 0.29) % 1), bx = cx + (x - cx) * k + Math.sin(i * 3.1) * u * 1.4, by = cy + (y - cy) * k - Math.abs(Math.sin(k * 7 + i)) * u * 0.5;
        inked(g, "#f6f9fc", Math.max(1, u * 0.04), (c) => c.arc(bx, by, u * (0.15 + (i % 3) * 0.08), 0, TAU));
      }
      g.fillStyle = "rgba(240,246,252,0.35)"; for (let i = 0; i < 6; i++) { g.beginPath(); g.arc(cx + Math.sin(now / 300 + i) * u * 1.3, cy - u * 0.35 * i, u * (0.7 + i * 0.18), 0, TAU); g.fill(); }   // 눈보라 가루
    } else {
      inked(g, "#f4f8fc", lineW(u), (c) => { c.moveTo(x - r, y + r * 0.15); c.quadraticCurveTo(x - r * 0.75, y - r * 0.35, x - r * 0.35, y - r * 0.4); c.quadraticCurveTo(x, y - r * 0.62, x + r * 0.35, y - r * 0.42); c.quadraticCurveTo(x + r * 0.8, y - r * 0.35, x + r, y + r * 0.15); c.quadraticCurveTo(x, y + r * 0.45, x - r, y + r * 0.15); });
      g.fillStyle = "rgba(150,180,220,0.35)"; g.beginPath(); g.ellipse(x + r * 0.3, y + r * 0.02, r * 0.55, r * 0.16, 0, 0, TAU); g.fill();   // 푸른 그늘
      g.fillStyle = "#ffffff"; for (let i = 0; i < 6; i++) { g.beginPath(); g.arc(x + Math.sin(i * 2.3) * r * 0.55, y - r * 0.2 + Math.cos(i * 1.7) * r * 0.15, u * (0.3 + (i % 3) * 0.12), 0, TAU); g.fill(); }
    }
    g.restore();
    return;
  }
  if (!ls[3]) {
    const pulse = 0.5 + 0.5 * Math.sin(now / 160);
    g.strokeStyle = `rgba(200,60,40,${0.45 + 0.4 * pulse})`; g.lineWidth = Math.max(2, u * 0.1); g.setLineDash([u * 0.5, u * 0.35]);
    g.beginPath(); g.ellipse(x, y, r, r * 0.55, 0, 0, TAU); g.stroke(); g.setLineDash([]);
    g.fillStyle = "rgba(200,60,40,0.08)"; g.beginPath(); g.ellipse(x, y, r, r * 0.55, 0, 0, TAU); g.fill();
    for (let i = 0; i < 9; i++) {   // 굴러 내리는 자갈
      const k = ((now / 900 + i * 0.37) % 1), bx = cx + (x - cx) * k + Math.sin(i * 3.1) * u * 1.2, by = cy + (y - cy) * k - Math.abs(Math.sin(k * 9 + i)) * u * 0.6;
      inked(g, i % 2 ? "#8a8070" : "#a39886", Math.max(1, u * 0.04), (c) => c.ellipse(bx, by, u * (0.18 + (i % 3) * 0.06), u * 0.14, k * 6, 0, TAU));
    }
    g.fillStyle = "rgba(150,120,80,0.25)"; for (let i = 0; i < 5; i++) { g.beginPath(); g.arc(cx + Math.sin(now / 400 + i) * u, cy - u * 0.3 * i, u * (0.6 + i * 0.15), 0, TAU); g.fill(); }   // 흙먼지
  } else {
    inked(g, "#8a6a45", lineW(u), (c) => { c.moveTo(x - r, y + r * 0.15); c.quadraticCurveTo(x - r * 0.6, y - r * 0.45, x, y - r * 0.5); c.quadraticCurveTo(x + r * 0.7, y - r * 0.4, x + r, y + r * 0.15); c.quadraticCurveTo(x, y + r * 0.45, x - r, y + r * 0.15); });
    g.fillStyle = "rgba(60,40,20,0.18)"; g.beginPath(); g.ellipse(x + r * 0.3, y, r * 0.5, r * 0.2, 0, 0, TAU); g.fill();
    for (let i = 0; i < 7; i++) { const bx = x + Math.sin(i * 2.3) * r * 0.6, by = y - r * 0.15 + Math.cos(i * 1.7) * r * 0.2; inked(g, "#9a917f", lineW(u) * 0.7, (c) => c.ellipse(bx, by, u * (0.35 + (i % 3) * 0.15), u * 0.25, 0, 0, TAU)); }
  }
  g.restore();
}
function drawSnake(sn, x, y, u, now) {   // 독사: 똬리 튼 몸에 S자로 쳐든 고개, 날름거리는 붉은 혀, 등의 마름모 무늬
  if (!onScreen(x, y, 60)) return;
  u *= 1.6;   // 풀숲에서도 눈에 띄게
  const g = ctx, sway = Math.sin(now / 260 + sn[0]) * u * 0.08, flick = (now / 120 + sn[0]) % 6 < 1;
  groundShadow(g, x, y + u * 0.05, u * 0.55, u * 0.16);
  for (const [rx, ry, col] of [[0.5, 0.2, "#5b6b2e"], [0.36, 0.14, "#6f7f36"]]) inked(g, col, lineW(u), (c) => c.ellipse(x, y - u * 0.05, rx * u, ry * u, 0, 0, TAU));   // 똬리
  g.strokeStyle = THEME.ink; g.lineWidth = Math.max(4, u * 0.2); g.lineCap = "round"; g.lineJoin = "round";
  const neck = (c) => { c.beginPath(); c.moveTo(x - u * 0.1, y - u * 0.12); c.bezierCurveTo(x - u * 0.45 + sway, y - u * 0.45, x + u * 0.35 + sway, y - u * 0.6, x + u * 0.05 + sway, y - u * 0.95); };
  neck(g); g.stroke(); g.strokeStyle = "#6f7f36"; g.lineWidth = Math.max(2.5, u * 0.13); neck(g); g.stroke();
  g.fillStyle = "#3e4a1e"; for (let i = 0; i < 4; i++) { const a = i * 1.5 + 0.4; g.beginPath(); g.moveTo(x + Math.cos(a) * u * 0.42, y - u * 0.05 + Math.sin(a) * u * 0.16 - u * 0.05); g.lineTo(x + Math.cos(a) * u * 0.42 + u * 0.06, y - u * 0.05 + Math.sin(a) * u * 0.16); g.lineTo(x + Math.cos(a) * u * 0.42, y - u * 0.05 + Math.sin(a) * u * 0.16 + u * 0.05); g.lineTo(x + Math.cos(a) * u * 0.42 - u * 0.06, y - u * 0.05 + Math.sin(a) * u * 0.16); g.closePath(); g.fill(); }   // 마름모 무늬
  const hx = x + u * 0.05 + sway, hy = y - u * 0.98;
  inked(g, "#5b6b2e", lineW(u), (c) => { c.moveTo(hx - u * 0.17, hy + u * 0.02); c.quadraticCurveTo(hx - u * 0.12, hy - u * 0.16, hx + u * 0.05, hy - u * 0.14); c.quadraticCurveTo(hx + u * 0.26, hy - u * 0.08, hx + u * 0.22, hy + u * 0.04); c.quadraticCurveTo(hx, hy + u * 0.12, hx - u * 0.17, hy + u * 0.02); });   // 세모 머리
  g.fillStyle = "#f2d14a"; g.beginPath(); g.arc(hx + u * 0.05, hy - u * 0.06, u * 0.045, 0, TAU); g.fill(); g.fillStyle = THEME.ink; g.fillRect(hx + u * 0.04, hy - u * 0.1, u * 0.02, u * 0.08);   // 노란 눈
  if (flick) { g.strokeStyle = "#d0302a"; g.lineWidth = Math.max(1.2, u * 0.035); g.beginPath(); g.moveTo(hx + u * 0.22, hy); g.lineTo(hx + u * 0.38, hy + u * 0.02); g.lineTo(hx + u * 0.44, hy - u * 0.04); g.moveTo(hx + u * 0.38, hy + u * 0.02); g.lineTo(hx + u * 0.44, hy + u * 0.07); g.stroke(); }   // 날름
}
function drawCave(cv, x, y, u, now) {   // 굴 어귀: 울퉁불퉁한 바위 무더기에 아치 모양 시커먼 입, 안쪽에서 찬 김, 가끔 박쥐가 들락인다
  if (!onScreen(x, y - u * 3, 160)) return;
  const g = ctx, seed = cv[0] * 13 + 3, lw = lineW(u);
  g.save();
  g.fillStyle = "rgba(40,30,20,0.25)"; g.beginPath(); g.ellipse(x, y + u * 0.2, u * 3.4, u * 1.0, 0, 0, TAU); g.fill();
  for (let i = 0; i < 7; i++) {   // 바위 무더기 (뒤에서 앞으로)
    const a = Math.PI * (1.05 + i * 0.15), rx = x + Math.cos(a) * u * 2.4, ry = y - u * 1.4 + Math.sin(a) * u * 1.6, r = u * (0.9 + 0.35 * Math.abs(Math.sin(seed + i * 1.9)));
    blob(g, rx, ry, r * 1.1, r * 0.85, i % 2 ? "#8f897f" : "#7d776e", lw, a);
  }
  blob(g, x, y - u * 2.4, u * 2.0, u * 1.2, "#958f84", lw, 0.1);
  inked(g, "#1a1612", lw, (c) => { c.moveTo(x - u * 1.25, y + u * 0.05); c.quadraticCurveTo(x - u * 1.35, y - u * 2.2, x, y - u * 2.35); c.quadraticCurveTo(x + u * 1.35, y - u * 2.2, x + u * 1.25, y + u * 0.05); c.closePath(); });   // 굴 입
  const gr = g.createRadialGradient(x, y - u * 0.6, u * 0.1, x, y - u * 0.9, u * 1.5); gr.addColorStop(0, "rgba(0,0,0,0.9)"); gr.addColorStop(1, "rgba(40,34,28,0.3)");
  g.fillStyle = gr; g.beginPath(); g.ellipse(x, y - u * 0.9, u * 1.05, u * 1.2, 0, 0, TAU); g.fill();
  for (let i = 0; i < 3; i++) {   // 찬 김
    const t = ((now / 2400) + i / 3) % 1; g.fillStyle = `rgba(220,225,235,${0.22 * Math.sin(t * Math.PI)})`; g.beginPath(); g.arc(x + Math.sin(i * 2 + seed) * u * 0.4, y - u * 0.8 - t * u * 1.6, u * (0.3 + t * 0.6), 0, TAU); g.fill();
  }
  const bt = (now / 1800 + seed) % 6;   // 박쥐
  if (bt < 1) { const bx = x + (bt - 0.5) * u * 4, by = y - u * 2.6 - Math.sin(bt * Math.PI) * u * 1.4, f = Math.sin(now / 40) * u * 0.18; g.fillStyle = "#2a2420"; g.beginPath(); g.moveTo(bx, by); g.quadraticCurveTo(bx - u * 0.3, by - u * 0.2 - f, bx - u * 0.45, by + f * 0.5); g.quadraticCurveTo(bx - u * 0.2, by - u * 0.05, bx, by + u * 0.08); g.quadraticCurveTo(bx + u * 0.2, by - u * 0.05, bx + u * 0.45, by + f * 0.5); g.quadraticCurveTo(bx + u * 0.3, by - u * 0.2 - f, bx, by); g.fill(); }
  g.restore();
  if (S.pos && dist(cv[1], cv[2], S.pos.x, S.pos.y) < 10) worldLabel("굴", x, y - u * 4.0, u, "#e8e2d6");
}
function drawWisp(wp, x, y, u, now) {   // 도깨비불: 땅 위에 둥실 떠서 흔들리는 푸른 불꽃, 꼬리처럼 끌리는 작은 불티
  if (!onScreen(x, y, 120)) return;
  const g = ctx, seed = wp[0] * 1.7, fl = 0.75 + 0.25 * Math.sin(now / 90 + seed) * Math.sin(now / 230), bob = Math.sin(now / 420 + seed) * u * 0.35;
  const cx = x + Math.sin(now / 700 + seed) * u * 0.4, cy = y - u * 2.2 + bob;
  g.save();
  g.fillStyle = "rgba(40,60,120,0.18)"; g.beginPath(); g.ellipse(x, y, u * 0.7, u * 0.25, 0, 0, TAU); g.fill();
  g.globalCompositeOperation = "lighter";
  const halo = g.createRadialGradient(cx, cy, 0, cx, cy, u * 3.2); halo.addColorStop(0, `rgba(80,150,255,${0.22 * fl})`); halo.addColorStop(1, "rgba(40,80,255,0)");
  g.fillStyle = halo; g.beginPath(); g.arc(cx, cy, u * 3.2, 0, TAU); g.fill();
  for (let i = 0; i < 5; i++) {   // 꼬리 불티
    const t = ((now / 600) + i / 5) % 1, tx = cx - Math.sin(now / 700 + seed - t * 2) * u * 0.6 * t, ty = cy + u * (0.2 + t * 1.2);
    g.fillStyle = `rgba(140,220,255,${0.6 * (1 - t)})`; g.beginPath(); g.arc(tx, ty, u * 0.16 * (1 - t) + 1, 0, TAU); g.fill();
  }
  g.globalCompositeOperation = "source-over";
  g.fillStyle = `rgba(60,130,240,${0.9 * fl})`; g.beginPath();   // 불꽃 몸: 위로 갈라진 혀
  g.moveTo(cx, cy - u * 1.1 * fl); g.quadraticCurveTo(cx + u * 0.65, cy - u * 0.1, cx, cy + u * 0.45); g.quadraticCurveTo(cx - u * 0.65, cy - u * 0.1, cx, cy - u * 1.1 * fl); g.fill();
  g.fillStyle = `rgba(150,215,255,${0.85 * fl})`; g.beginPath(); g.moveTo(cx, cy - u * 0.6 * fl); g.quadraticCurveTo(cx + u * 0.35, cy + u * 0.05, cx, cy + u * 0.3); g.quadraticCurveTo(cx - u * 0.35, cy + u * 0.05, cx, cy - u * 0.6 * fl); g.fill();
  g.fillStyle = `rgba(235,250,255,${0.9 * fl})`; g.beginPath(); g.ellipse(cx, cy + u * 0.05, u * 0.12, u * 0.18, 0, 0, TAU); g.fill();
  g.restore();
}
function drawDkSpot(sp, x, y, u, now) {   // 도깨비 자리: 흙이 볼록하고 틈으로 푸른 빛이 새어 나온다
  if (!onScreen(x, y, 80)) return;
  const g = ctx, p = 0.6 + 0.4 * Math.sin(now / 500 + sp[0]);
  g.save();
  blob(g, x, y, u * 0.9, u * 0.45, "#6e5a44", lineW(u) * 0.8, 0.3);
  g.globalCompositeOperation = "lighter";
  const gl = g.createRadialGradient(x, y - u * 0.1, 0, x, y, u * 1.6); gl.addColorStop(0, `rgba(110,190,255,${0.55 * p})`); gl.addColorStop(1, "rgba(40,90,255,0)");
  g.fillStyle = gl; g.beginPath(); g.ellipse(x, y, u * 1.6, u * 0.8, 0, 0, TAU); g.fill();
  g.strokeStyle = `rgba(170,230,255,${0.8 * p})`; g.lineWidth = Math.max(1, u * 0.06); g.beginPath();
  g.moveTo(x - u * 0.45, y - u * 0.05); g.lineTo(x - u * 0.1, y + u * 0.08); g.lineTo(x + u * 0.15, y - u * 0.1); g.lineTo(x + u * 0.45, y + u * 0.05); g.stroke();
  g.restore();
  if (S.pos && dist(sp[1], sp[2], S.pos.x, S.pos.y) < 9) worldLabel("도깨비 자리", x, y - u * 1.0, u, "#cfe8ff");
}
function drawRoofRope(st, x, y, u, now) {   // 태풍 대비: 지붕 위로 엇갈려 던진 새끼 밧줄 셋, 처마 밑 말뚝에 묶였다. 바람이 불면 팽팽히 떨린다
  if (!onScreen(x, y, 140)) return;
  const g = ctx, big = st[1] !== "움막" && st[1] !== "풀 천막", pk = big ? 5.05 : 4.55, w = u * (big ? 2.1 : 1.5), eave = y - u * (big ? 2.35 : 2.0), peak = y - u * pk;
  const blow = S.wx && S.wx.typhoon === 2 ? Math.sin(now / 60) * u * 0.06 : 0;
  g.save(); g.lineCap = "round";
  for (const [a, b] of [[-1, 0.75], [1, -0.75], [-0.35, 0.4]]) {
    const x0 = x + a * w, x1 = x + b * w, mx = (x0 + x1) / 2 + blow, my = 2 * (peak + u * 0.35) - eave;
    for (const [c, lw] of [[THEME.ink, Math.max(2.5, u * 0.13)], ["#c9a45e", Math.max(1.5, u * 0.08)]]) {
      g.strokeStyle = c; g.lineWidth = lw; g.beginPath(); g.moveTo(x0, eave + u * 0.35); g.quadraticCurveTo(mx, my, x1, eave + u * 0.35); g.stroke();
    }
  }
  for (const s of [-1, 1]) inked(g, "#7a5228", Math.max(1.5, u * 0.05), (c) => rrect(c, x + s * w - u * 0.08, eave + u * 0.2, u * 0.16, u * 0.55, u * 0.04));   // 말뚝
  g.restore();
}
function drawQuiltLine(st, x, y, u, now) {   // 이불: 낮엔 집 곁 빨랫줄에 널어 둔 조각보 깃털 이불 (바람에 살랑), 밤엔 걷는다
  if (!onScreen(x, y, 160) || ((S.snaps[S.snaps.length - 1] || {}).dark || 0) > 0.5) return;
  const big = st[1] !== "움막" && st[1] !== "풀 천막", ox = x - u * (big ? 4.6 : 3.2);
  u *= 1.5;   // 집 그림이 크다: 빨랫줄도 넉넉히
  const g = ctx, x0 = ox, x1 = x0 - u * 2.2, top = y - u * 1.9, sway = Math.sin(now / 700 + st[0]) * u * 0.08;
  for (const px of [x0, x1]) inked(g, "#7a5228", Math.max(1.4, u * 0.05), (c) => rrect(c, px - u * 0.07, top, u * 0.14, u * 1.95, u * 0.04));   // 장대
  g.strokeStyle = "#c9a45e"; g.lineWidth = Math.max(1.2, u * 0.05); g.beginPath(); g.moveTo(x0, top + u * 0.1); g.quadraticCurveTo((x0 + x1) / 2, top + u * 0.3, x1, top + u * 0.1); g.stroke();   // 줄
  const qx = x1 + u * 0.25, qw = (x0 - x1) - u * 0.5, qy = top + u * 0.2, qh = u * 1.15;
  inked(g, "#8c5a3a", lineW(u), (c) => { c.moveTo(qx, qy); c.lineTo(qx + qw, qy); c.lineTo(qx + qw + sway, qy + qh); c.quadraticCurveTo(qx + qw / 2 + sway, qy + qh + u * 0.12, qx + sway, qy + qh); c.closePath(); });
  const cols = ["#c7493a", "#e2b04a", "#4f86b8", "#6aa15a"];
  for (let i = 0; i < 3; i++) for (let j = 0; j < 2; j++) {   // 조각보
    const cx = qx + u * 0.12 + i * (qw - u * 0.24) / 3 + sway * (j + 0.5) / 2, cy = qy + u * 0.12 + j * (qh - u * 0.24) / 2;
    g.fillStyle = cols[(i + j * 2 + st[0]) % 4]; g.fillRect(cx, cy, (qw - u * 0.24) / 3 - u * 0.05, (qh - u * 0.24) / 2 - u * 0.05);
  }
  g.fillStyle = "#f4ead2"; for (let i = 0; i < 4; i++) { g.beginPath(); g.ellipse(qx + qw * (0.2 + i * 0.2) + sway, qy + qh + u * 0.15, u * 0.06, u * 0.12, 0.5, 0, TAU); g.fill(); }   // 삐져나온 깃털
}
function drawLimeWall(st, x, y, u) {   // 회벽: 집 모퉁이에 회반죽 통과 흙손, 바닥에 튄 흰 자국 (회칠한 집 표시)
  if (!onScreen(x, y, 140)) return;
  const g = ctx, big = st[1] !== "움막" && st[1] !== "풀 천막", bx = x + u * (big ? 2.55 : 1.45), by = y + u * 0.35;
  g.save();
  g.fillStyle = "rgba(246,243,232,0.85)";
  for (let i = 0; i < 5; i++) { g.beginPath(); g.ellipse(bx - u * (0.5 + i * 0.32), by + u * (0.05 + (i % 2) * 0.1), u * 0.09, u * 0.04, 0, 0, TAU); g.fill(); }   // 바닥에 튄 회
  inked(g, "#9a6a3a", Math.max(1.4, u * 0.05), (c) => { c.moveTo(bx - u * 0.32, by - u * 0.55); c.lineTo(bx + u * 0.32, by - u * 0.55); c.lineTo(bx + u * 0.26, by); c.lineTo(bx - u * 0.26, by); c.closePath(); });   // 통
  g.strokeStyle = "rgba(70,40,15,0.6)"; g.lineWidth = Math.max(1, u * 0.035); g.beginPath(); g.moveTo(bx - u * 0.3, by - u * 0.32); g.lineTo(bx + u * 0.3, by - u * 0.32); g.stroke();   // 테
  inked(g, "#f6f3e8", Math.max(1.2, u * 0.04), (c) => c.ellipse(bx, by - u * 0.56, u * 0.3, u * 0.1, 0, 0, TAU));   // 하얀 반죽
  g.strokeStyle = "#6b4a2a"; g.lineWidth = Math.max(1.5, u * 0.07); g.lineCap = "round"; g.beginPath(); g.moveTo(bx + u * 0.05, by - u * 0.6); g.lineTo(bx + u * 0.4, by - u * 1.0); g.stroke();   // 흙손 자루
  inked(g, "#b9bcc0", Math.max(1.2, u * 0.04), (c) => { c.moveTo(bx - u * 0.2, by - u * 0.58); c.lineTo(bx + u * 0.12, by - u * 0.66); c.lineTo(bx + u * 0.18, by - u * 0.56); c.lineTo(bx - u * 0.12, by - u * 0.5); c.closePath(); });   // 흙손 날
  g.restore();
}
function drawRoofNeowa(st, x, y, u, now) {   // 너와집 (305장): 초가 고깔 위에 잿빛 밤색 널빤지를 비늘처럼 겹쳐 덮고 둥근 누름돌을 얹었다
  if (!onScreen(x, y, 140)) return;
  const g = ctx, big = st[1] !== "움막" && st[1] !== "풀 천막", pk = big ? 5.05 : 4.55, wk = big ? 1.4 : 1.0, seed = st[0] * 11;
  const peak = y - u * pk, yb = y - u * (pk - 0.85 - (big ? 1.5 : 1.25) * 0.85), w = u * (0.45 + 1.05 * 0.85) * wk;
  g.save();
  g.beginPath(); g.moveTo(x - u * 0.12, peak); g.quadraticCurveTo(x - w * 0.45, peak + (yb - peak) * 0.35, x - w, yb); g.quadraticCurveTo(x, yb + u * 0.35, x + w, yb); g.quadraticCurveTo(x + w * 0.45, peak + (yb - peak) * 0.35, x + u * 0.12, peak); g.closePath();
  g.fillStyle = "#8d7b63"; g.fill(); g.strokeStyle = THEME.ink; g.lineWidth = lineW(u) * 0.9; g.stroke();
  g.save(); g.clip();
  const rows = 5;
  for (let r = 0; r < rows; r++) { const t = (r + 1) / (rows + 0.5), ry = peak + (yb - peak) * t + u * 0.12 * t, rw = w * (0.25 + 0.8 * t);
    g.strokeStyle = "rgba(50,38,26,0.55)"; g.lineWidth = Math.max(1, u * 0.035); g.beginPath(); g.moveTo(x - rw, ry); g.quadraticCurveTo(x, ry + u * 0.18 * t, x + rw, ry); g.stroke();   // 줄눈
    const n = 3 + r * 2; for (let i = 0; i <= n; i++) { const px = x - rw + (2 * rw) * i / n + ((r % 2) ? rw / n : 0); g.beginPath(); g.moveTo(px, ry - u * 0.32 * (1 - t * 0.3)); g.lineTo(px + u * 0.02, ry + u * 0.04); g.stroke(); }   // 널 사이 금
    g.fillStyle = r % 2 ? "rgba(255,240,210,0.08)" : "rgba(40,30,20,0.08)"; g.fillRect(x - rw, ry - u * 0.3, rw * 2, u * 0.3); }
  g.restore();
  for (let i = 0; i < 5; i++) { const t = 0.35 + (i % 3) * 0.22, px = x + (i - 2) * w * 0.32, py = peak + (yb - peak) * t + u * 0.1 + Math.sin(seed + i) * u * 0.05; blob(g, px, py, u * 0.17, u * 0.12, i % 2 ? "#9a968c" : "#8a867d", lineW(u) * 0.6); }   // 누름돌
  g.restore();
}
function drawHeightMarks(st, x, y, u) {   // 571장 키 재기: 문설주 곁에 층층이 그은 키 금 (금 수만큼, 위로 갈수록 촘촘)
  if (!onScreen(x, y, 140)) return;
  const n = Math.min(12, st[5]["키눈금"] | 0), g = ctx, px = x - u * (st[1] === "움막" || st[1] === "풀 천막" ? 1.15 : 1.62);
  g.save(); g.lineCap = "round";
  g.strokeStyle = "rgba(110,80,50,0.55)"; g.lineWidth = Math.max(1, u * 0.05); g.beginPath(); g.moveTo(px, y - u * 0.1); g.lineTo(px, y - u * 1.7); g.stroke();   // 기둥 결
  for (let i = 0; i < n; i++) { const hy = y - u * (0.75 + i * 0.16);
    g.strokeStyle = "#3a2a1c"; g.lineWidth = Math.max(1.2, u * 0.06); g.beginPath(); g.moveTo(px - u * 0.2, hy); g.lineTo(px + u * 0.2, hy); g.stroke();
    g.strokeStyle = "rgba(255,235,200,0.6)"; g.lineWidth = Math.max(1, u * 0.025); g.beginPath(); g.moveTo(px - u * 0.14, hy + u * 0.03); g.lineTo(px + u * 0.14, hy + u * 0.03); g.stroke(); }
  g.restore();
}
function drawRoofSnow(st, x, y, u, now) {   // 지붕 눈: 꼭대기부터 덮은 흰 고깔. 많이 쌓일수록 처마 쪽으로 내려오고, 무거우면 고드름과 삐걱 표시
  const sn = st[5]["눈"] || 0, k = Math.min(1, sn / 100), g = ctx, seed = st[0] * 7;
  if (!onScreen(x, y, 140) || sn < 3) return;
  const big = st[1] !== "움막" && st[1] !== "풀 천막", pk = big ? 5.05 : 4.55, wk = big ? 1.4 : 1.0;   // 둥근 초가는 꼭대기가 높고 품이 넓다
  const peak = y - u * pk, yb = y - u * (pk - 0.85 - (big ? 1.5 : 1.25) * k), w = u * (0.45 + 1.05 * k) * wk, sag = u * (big ? 0.3 : 0.12);
  g.save();
  g.beginPath(); g.moveTo(x - u * 0.12, peak);
  g.quadraticCurveTo(x - w * 0.45, peak + (yb - peak) * 0.35, x - w, yb);
  for (let i = 0; i <= 10; i++) { const t = i / 10, bx = x - w + t * 2 * w, by = yb + Math.sin(t * Math.PI) * sag + Math.sin(seed + i * 2.3) * u * 0.07; g.quadraticCurveTo(bx - w / 10, by + u * 0.1, bx, by); }
  g.quadraticCurveTo(x + w * 0.45, peak + (yb - peak) * 0.35, x + u * 0.12, peak);
  g.closePath(); g.fillStyle = "#f6fbff"; g.fill(); g.strokeStyle = "rgba(120,150,180,0.85)"; g.lineWidth = Math.max(1.2, u * 0.05); g.stroke();
  g.fillStyle = "rgba(170,200,230,0.45)"; g.beginPath(); g.moveTo(x + u * 0.1, peak + u * 0.1); g.quadraticCurveTo(x + w * 0.5, peak + (yb - peak) * 0.5, x + w * 0.8, yb); g.quadraticCurveTo(x + w * 0.4, yb + sag * 0.6, x + w * 0.1, yb + sag * 0.8); g.closePath(); g.fill();   // 그늘진 쪽
  if (k > 0.55) {   // 고드름
    g.fillStyle = "rgba(220,240,255,0.95)"; g.strokeStyle = "rgba(120,160,200,0.8)"; g.lineWidth = 1;
    for (let i = 0; i < 6; i++) { const t = (i + 0.5) / 6, px = x - w * 0.9 + t * w * 1.8, py = yb + Math.sin(t * Math.PI) * sag, len = u * (0.2 + 0.35 * k) * (0.6 + 0.4 * Math.abs(Math.sin(seed + i))); g.beginPath(); g.moveTo(px - u * 0.06, py); g.lineTo(px, py + len); g.lineTo(px + u * 0.06, py); g.closePath(); g.fill(); g.stroke(); }
  }
  if (k >= 0.7) { const sh = Math.sin(now / 90) * u * 0.03; g.strokeStyle = "rgba(160,40,30,0.75)"; g.lineWidth = Math.max(1.5, u * 0.06); g.lineCap = "round"; g.beginPath(); g.moveTo(x - w - u * 0.15 + sh, yb - u * 0.3); g.lineTo(x - w - u * 0.4 + sh, yb - u * 0.5); g.moveTo(x + w + u * 0.15 - sh, yb - u * 0.3); g.lineTo(x + w + u * 0.4 - sh, yb - u * 0.5); g.stroke(); }   // 삐걱 표시
  g.restore();
}
function drawChimney(st, x, y, u, now) {   // 338장 굴뚝: 지붕 오른쪽 뒤로 솟은 돌 굴뚝. 집 안 불이 타면 연기가 몽글몽글
  if (!onScreen(x, y, 140)) return;
  const g = ctx, lw = lineW(u), cx = x + u * 1.15, top = y - u * 4.1;
  inked(g, "#9a9488", lw, (c) => c.rect(cx - u * 0.28, top, u * 0.56, u * 1.5));
  g.strokeStyle = "rgba(90,80,70,0.6)"; g.lineWidth = Math.max(1, u * 0.03);
  for (let i = 1; i < 4; i++) { const yy = top + i * u * 0.36; g.beginPath(); g.moveTo(cx - u * 0.28, yy); g.lineTo(cx + u * 0.28, yy); g.stroke(); g.beginPath(); g.moveTo(cx + (i % 2 ? -0.05 : 0.1) * u, yy - u * 0.36); g.lineTo(cx + (i % 2 ? -0.05 : 0.1) * u, yy); g.stroke(); }
  inked(g, "#7d776c", lw, (c) => c.rect(cx - u * 0.34, top - u * 0.12, u * 0.68, u * 0.16));
  const lit = S.fires.some((f) => f[4] && dist(f[1], f[2], st[2], st[3]) < 4);
  if (lit) for (let i = 0; i < 4; i++) { const t = ((now / 2400) + i / 4) % 1, r = u * (0.18 + t * 0.45); g.fillStyle = `rgba(200,198,192,${0.55 * (1 - t)})`; g.beginPath(); g.arc(cx + Math.sin(t * 5 + i) * u * 0.25 + t * u * 0.6, top - u * 0.2 - t * u * 2.2, r, 0, TAU); g.fill(); }
}
function drawRoofWear(st, x, y, u, now) {   // 삭은 지붕: 거뭇한 얼룩과 뚫린 구멍, 비 오면 처마로 물이 뚝뚝
  const roof = st[5]["지붕"], k = Math.max(0, Math.min(1, (60 - roof) / 60)), g = ctx, seed = st[0] * 13;
  if (!onScreen(x, y, 140)) return;
  g.save();
  for (let i = 0; i < 3 + Math.round(k * 5); i++) {
    const px = x + Math.sin(seed + i * 2.3) * u * 1.6, py = y - u * (2.2 + Math.cos(seed * 0.7 + i * 1.7) * 0.6);
    g.fillStyle = `rgba(70,55,35,${0.25 + 0.35 * k})`; g.beginPath(); g.ellipse(px, py, u * (0.25 + 0.15 * (i % 2)), u * 0.14, 0.3, 0, TAU); g.fill();
    if (k > 0.5 && i % 3 === 0) { g.fillStyle = "rgba(25,18,12,0.75)"; g.beginPath(); g.ellipse(px, py, u * 0.12, u * 0.07, 0.3, 0, TAU); g.fill(); }   // 뚫린 구멍
  }
  if (S.wx && (S.wx.w === "rain" || S.wx.w === "storm")) {
    g.fillStyle = "rgba(150,190,230,0.8)";
    for (let i = 0; i < 3; i++) { const t = ((now / 700) + i * 0.33) % 1, px = x + (i - 1) * u * 1.1; g.beginPath(); g.ellipse(px, y - u * 1.2 + t * u * 1.2, u * 0.05, u * 0.09, 0, 0, TAU); g.fill(); }
  }
  g.restore();
}
function drawStruct(st, x, y, sc, now, behind) {
  const [id, kind, sx, sy, owner, inv, vid, name] = st;
  if (kind === "터") return drawSite(st, x, y, sc, now);
  if (!onScreen(x, y, 140)) return;
  const u = sc, lw = lineW(sc), g = ctx;
  if ((inv || {})["고욤나무"] != null) { const bb = S.balance || {}, cd = S.clockDay || 0, gd = inv["접감"], ss = (S.wx && S.wx.season) || ""; const st = gd == null ? 1 : (ss === "가을" && cd - gd >= (bb["gym.bear"] ?? 6) && inv["접감딴해"] !== Math.floor((cd - 1) / 24) ? 4 : (cd - gd >= (bb["gym.bear"] ?? 6) ? 4.5 : 3)); drawGraftTree(g, x - u * 2.8, y + u * 0.6, u, st === 4.5 ? 4 : st, now); }   // 집 곁 고욤나무·접감 (708장)
  if ((inv || {})["맨드라미"] != null) { const d0 = inv["맨드라미"], ss = (S.wx && S.wx.season) || "", bloom = (S.clockDay || 0) - d0 >= ((S.balance || {})["mdm.grow"] ?? 4) && (ss === "가을" || (ss === "여름" && (((S.clockDay || 1) - 1) % 6) >= 3)); drawCockscombPatch(g, x + u * 2.9, y + u * 0.5, u * 0.9, now, bloom ? 2 : 1, 6); }   // 집 앞 맨드라미 (705장)
  if ((inv || {})["화로"]) drawHwaro(inv, x, y, u, lw, g, now, id);   // 화로 (193장)
  if ((inv || {})["전기 풀무"]) drawPulmu(inv, x, y, u, lw, g, now, id);   // 전기 풀무 (354장)
  if ((inv || {})["건조기"]) drawGeonjo(inv, x, y, u, lw, g, now, id);   // 전기 건조기 (356장)
  if (kind === "움막") {
    const s = cachedSprite("hut", 6, 5.4, 3, 4.8, (c, uu) => {
      const l = lineW(uu);
      groundShadow(c, uu * 0.3, 0, uu * 2.6, uu * 0.7);
      // 장대
      c.strokeStyle = THEME.ink; c.lineWidth = uu * 0.12 + l * 2; c.lineCap = "round";
      const poles = () => { c.beginPath(); c.moveTo(-uu * 0.5, -uu * 4.4); c.lineTo(0, -uu * 3.6); c.moveTo(uu * 0.5, -uu * 4.4); c.lineTo(0, -uu * 3.6); c.moveTo(0, -uu * 4.5); c.lineTo(0, -uu * 3.6); c.stroke(); };
      poles(); c.strokeStyle = THEME.trunk; c.lineWidth = uu * 0.12; poles();
      // 가죽 덮개
      inked(c, "#c69a5c", l, (p) => { p.moveTo(-uu * 2.4, 0); p.quadraticCurveTo(-uu * 1.2, -uu * 1.6, -uu * 0.15, -uu * 3.7); p.lineTo(uu * 0.15, -uu * 3.7); p.quadraticCurveTo(uu * 1.2, -uu * 1.6, uu * 2.4, 0); p.quadraticCurveTo(0, uu * 0.45, -uu * 2.4, 0); });
      c.fillStyle = "#a87c44"; c.beginPath(); c.moveTo(uu * 0.15, -uu * 3.7); c.quadraticCurveTo(uu * 1.2, -uu * 1.6, uu * 2.4, 0); c.quadraticCurveTo(uu * 1.4, uu * 0.3, uu * 0.9, uu * 0.32); c.quadraticCurveTo(uu * 0.9, -uu * 1.8, uu * 0.15, -uu * 3.7); c.fill();
      // 꿰맨 자국
      c.strokeStyle = "rgba(80,50,20,0.7)"; c.lineWidth = l * 0.7; c.setLineDash([uu * 0.12, uu * 0.12]);
      c.beginPath(); c.moveTo(-uu * 1.4, -uu * 1.2); c.quadraticCurveTo(-uu * 0.3, -uu * 1.0, uu * 1.4, -uu * 1.2); c.moveTo(-uu * 0.6, -uu * 2.5); c.quadraticCurveTo(0, -uu * 2.35, uu * 0.6, -uu * 2.5); c.stroke(); c.setLineDash([]);
      // 입구
      inked(c, "#3a2414", l, (p) => { p.moveTo(-uu * 0.55, uu * 0.28); p.quadraticCurveTo(-uu * 0.5, -uu * 1.5, 0, -uu * 1.7); p.quadraticCurveTo(uu * 0.5, -uu * 1.5, uu * 0.55, uu * 0.28); p.closePath(); });
    });
    blit(s, x, y, behind ? 0.4 : 1);
  } else if (kind === "풀 천막") {
    const s = cachedSprite("tent", 4.6, 3.6, 2.3, 3.2, (c, uu) => {
      const l = lineW(uu);
      groundShadow(c, uu * 0.2, 0, uu * 2.0, uu * 0.5);
      // 기대 세운 가지
      for (const [x0, x1] of [[-1.7, 0.25], [1.7, -0.25], [-0.9, 0.35], [0.9, -0.35]]) {
        c.strokeStyle = THEME.ink; c.lineWidth = uu * 0.1 + l * 2; c.lineCap = "round"; c.beginPath(); c.moveTo(x0 * uu, 0); c.lineTo(x1 * uu, -uu * 2.9); c.stroke();
        c.strokeStyle = THEME.trunk; c.lineWidth = uu * 0.1; c.stroke();
      }
      // 풀 덮개: 결을 따라 그은 풀잎
      inked(c, "#c9b46a", l, (p) => { p.moveTo(-uu * 1.6, 0); p.quadraticCurveTo(-uu * 0.6, -uu * 1.4, 0, -uu * 2.5); p.quadraticCurveTo(uu * 0.6, -uu * 1.4, uu * 1.6, 0); p.quadraticCurveTo(0, uu * 0.3, -uu * 1.6, 0); });
      c.strokeStyle = "rgba(110,90,40,0.6)"; c.lineWidth = l * 0.6; c.beginPath();
      for (let i = 0; i < 16; i++) { const t = i / 15, bx = (-1.5 + t * 3) * uu, by = -Math.abs(t - 0.5) * uu * 0.2; c.moveTo(bx, by); c.lineTo(bx * 0.55, by - uu * (1.2 + Math.sin(i * 2.3) * 0.25)); }
      c.stroke();
      inked(c, "#2d2216", l, (p) => { p.moveTo(-uu * 0.45, uu * 0.18); p.quadraticCurveTo(0, -uu * 1.3, uu * 0.45, uu * 0.18); p.closePath(); });
    });
    blit(s, x, y, behind ? 0.4 : 1);
  } else if (kind === "흙집") {
    const s = cachedSprite("mudhouse", 6.4, 5.2, 3.2, 4.4, (c, uu) => {
      const l = lineW(uu);
      groundShadow(c, uu * 0.4, 0, uu * 2.9, uu * 0.7);
      // 둥근 흙벽: 손바닥 자국과 짚 섞인 결
      inked(c, "#b98a5a", l, (p) => { p.moveTo(-uu * 2.3, 0); p.lineTo(-uu * 2.2, -uu * 1.9); p.quadraticCurveTo(0, -uu * 2.25, uu * 2.2, -uu * 1.9); p.lineTo(uu * 2.3, 0); p.quadraticCurveTo(0, uu * 0.35, -uu * 2.3, 0); });
      c.fillStyle = "#a27648"; c.beginPath(); c.moveTo(uu * 1.0, -uu * 2.05); c.quadraticCurveTo(uu * 1.9, -uu * 2.0, uu * 2.2, -uu * 1.9); c.lineTo(uu * 2.3, 0); c.quadraticCurveTo(uu * 1.6, uu * 0.2, uu * 1.0, uu * 0.25); c.fill();
      c.fillStyle = "rgba(255,230,190,0.25)";
      for (let i = 0; i < 9; i++) { c.beginPath(); c.ellipse((-1.8 + (i % 5) * 0.75) * uu, (-0.5 - Math.floor(i / 5) * 0.8) * uu, uu * 0.22, uu * 0.14, 0.3, 0, TAU); c.fill(); }
      c.strokeStyle = "rgba(240,210,140,0.55)"; c.lineWidth = l * 0.5; c.beginPath();
      for (let i = 0; i < 14; i++) { const bx = (-2 + (i * 0.31) % 4) * uu, by = -(0.3 + (i * 0.47) % 1.5) * uu; c.moveTo(bx, by); c.lineTo(bx + uu * 0.2, by - uu * 0.05); }
      c.stroke();
      // 초가 지붕
      inked(c, "#d8bf72", l, (p) => { p.moveTo(-uu * 2.8, -uu * 1.6); p.quadraticCurveTo(-uu * 1.4, -uu * 3.9, 0, -uu * 4.0); p.quadraticCurveTo(uu * 1.4, -uu * 3.9, uu * 2.8, -uu * 1.6); p.quadraticCurveTo(0, -uu * 1.95, -uu * 2.8, -uu * 1.6); });
      c.strokeStyle = "rgba(120,95,40,0.6)"; c.lineWidth = l * 0.6; c.beginPath();
      for (let i = 0; i < 18; i++) { const t = i / 17, bx = (-2.6 + t * 5.2) * uu; c.moveTo(bx, -uu * (1.7 + Math.sin(t * Math.PI) * 0.15)); c.lineTo(bx * 0.75, -uu * (2.6 + Math.sin(t * Math.PI) * 1.0)); }
      c.stroke();
      c.strokeStyle = "#7a5a2a"; c.lineWidth = l * 1.2; c.beginPath(); c.moveTo(-uu * 2.0, -uu * 2.6); c.quadraticCurveTo(0, -uu * 3.1, uu * 2.0, -uu * 2.6); c.stroke();
      // 문과 작은 창
      inked(c, "#3a2414", l, (p) => rrect(p, -uu * 0.45, -uu * 1.45, uu * 0.9, uu * 1.5, uu * 0.35));
      inked(c, "#ffd98a", l * 0.8, (p) => rrect(p, uu * 1.05, -uu * 1.35, uu * 0.55, uu * 0.45, uu * 0.08));
      c.strokeStyle = THEME.ink; c.lineWidth = l * 0.6; c.beginPath(); c.moveTo(uu * 1.325, -uu * 1.35); c.lineTo(uu * 1.325, -uu * 0.9); c.stroke();
    });
    blit(s, x, y, behind ? 0.4 : 1);
  } else if (kind === "나무집") {
    const s = cachedSprite("woodhouse", 8, 6.4, 4, 5.4, (c, uu) => {
      const l = lineW(uu);
      groundShadow(c, uu * 0.5, 0, uu * 3.6, uu * 0.85);
      // 주춧돌
      for (const bx of [-2.7, -0.9, 0.9, 2.7]) rockAt(c, bx * uu, uu * 0.05, uu * 0.42, uu * 0.22, l);
      // 통나무 벽: 한 줄씩 쌓은 통나무, 끝마구리
      for (let i = 0; i < 5; i++) {
        const yy = -uu * (0.35 + i * 0.5);
        inked(c, i % 2 ? "#a8743f" : "#b5804a", l, (p) => rrect(p, -uu * 3.0, yy - uu * 0.25, uu * 6.0, uu * 0.5, uu * 0.25));
        for (const ex of [-3.0, 3.0]) blob(c, ex * uu, yy, uu * 0.2, uu * 0.24, "#e0b880", l * 0.7);
        c.strokeStyle = "rgba(70,40,15,0.45)"; c.lineWidth = l * 0.5; c.beginPath(); c.moveTo(-uu * 2.6, yy + uu * 0.05); c.lineTo(-uu * 1.2, yy + uu * 0.02); c.moveTo(uu * 0.4, yy - uu * 0.05); c.lineTo(uu * 2.2, yy - uu * 0.02); c.stroke();
      }
      // 기와 지붕: 처마가 살짝 들린 곡선
      inked(c, "#7b5a4a", l, (p) => { p.moveTo(-uu * 3.8, -uu * 2.4); p.quadraticCurveTo(-uu * 3.3, -uu * 2.75, -uu * 2.6, -uu * 2.8); p.lineTo(-uu * 1.3, -uu * 4.6); p.lineTo(uu * 1.3, -uu * 4.6); p.lineTo(uu * 2.6, -uu * 2.8); p.quadraticCurveTo(uu * 3.3, -uu * 2.75, uu * 3.8, -uu * 2.4); p.quadraticCurveTo(0, -uu * 2.95, -uu * 3.8, -uu * 2.4); });
      c.strokeStyle = "rgba(30,20,15,0.55)"; c.lineWidth = l * 0.7; c.beginPath();
      for (let i = 0; i < 4; i++) { const yy = -uu * (3.0 + i * 0.4), w = 2.7 - i * 0.35; c.moveTo(-w * uu, yy); c.quadraticCurveTo(0, yy - uu * 0.1, w * uu, yy); }
      for (let i = -6; i <= 6; i++) { c.moveTo(i * 0.42 * uu, -uu * 2.85); c.lineTo(i * 0.2 * uu, -uu * 4.5); }
      c.stroke();
      inked(c, "#5a4036", l, (p) => rrect(p, -uu * 1.45, -uu * 4.85, uu * 2.9, uu * 0.3, uu * 0.12));
      // 문, 창호
      inked(c, "#6a4528", l, (p) => rrect(p, -uu * 0.55, -uu * 1.9, uu * 1.1, uu * 1.95, uu * 0.06));
      c.strokeStyle = THEME.ink; c.lineWidth = l * 0.6; c.beginPath(); c.moveTo(0, -uu * 1.9); c.lineTo(0, 0); c.stroke();
      for (const wx of [-2.0, 1.4]) {
        inked(c, "#f4e2b8", l * 0.8, (p) => rrect(p, wx * uu, -uu * 1.9, uu * 0.75, uu * 0.75, uu * 0.04));
        c.strokeStyle = "rgba(90,60,30,0.8)"; c.lineWidth = l * 0.5; c.beginPath();
        for (let k = 1; k < 3; k++) { c.moveTo((wx + k * 0.25) * uu, -uu * 1.9); c.lineTo((wx + k * 0.25) * uu, -uu * 1.15); c.moveTo(wx * uu, -uu * (1.9 - k * 0.25)); c.lineTo((wx + 0.75) * uu, -uu * (1.9 - k * 0.25)); }
        c.stroke();
      }
      // 굴뚝 연기
      inked(c, "#8a8077", l, (p) => rrect(p, uu * 1.7, -uu * 4.4, uu * 0.45, uu * 0.9, uu * 0.06));
    });
    blit(s, x, y, behind ? 0.4 : 1);
    const t = now / 1000;
    for (let i = 0; i < 3; i++) { const k = (t * 0.35 + i / 3) % 1; g.fillStyle = `rgba(230,225,215,${0.45 * (1 - k)})`; g.beginPath(); g.arc(x + u * (1.93 + Math.sin(t + i) * 0.3 * k), y - u * (4.5 + k * 2.2), u * (0.2 + k * 0.35), 0, TAU); g.fill(); }
  } else if (kind === "기와집") {   // 기와집: 주춧돌 위 흰 회벽과 나무 기둥, 처마 끝이 버선코처럼 들린 검은 기와 지붕, 앞엔 낮은 돌담
    const s = cachedSprite("giwahouse", 9.2, 7.0, 4.6, 6.0, (c, uu) => {
      const l = lineW(uu);
      groundShadow(c, uu * 0.5, 0, uu * 4.2, uu * 0.95);
      for (const bx of [-3.0, -1.0, 1.0, 3.0]) rockAt(c, bx * uu, uu * 0.05, uu * 0.45, uu * 0.24, l);
      inked(c, "#f2ede0", l, (p) => rrect(p, -uu * 3.2, -uu * 2.6, uu * 6.4, uu * 2.55, uu * 0.08));   // 회벽
      for (const px of [-3.2, -1.1, 1.1, 3.2]) inked(c, "#8a5a32", l * 0.8, (p) => rrect(p, (px - 0.14) * uu, -uu * 2.7, uu * 0.28, uu * 2.7, uu * 0.04));   // 기둥
      inked(c, "#8a5a32", l * 0.8, (p) => rrect(p, -uu * 3.3, -uu * 2.8, uu * 6.6, uu * 0.25, uu * 0.04));   // 도리
      // 기와 지붕: 양 끝이 들린 곡선, 골마다 기와줄
      inked(c, "#3e4548", l, (p) => { p.moveTo(-uu * 4.4, -uu * 2.9); p.quadraticCurveTo(-uu * 3.9, -uu * 3.0, -uu * 3.3, -uu * 3.15); p.lineTo(-uu * 1.6, -uu * 5.1); p.lineTo(uu * 1.6, -uu * 5.1); p.lineTo(uu * 3.3, -uu * 3.15); p.quadraticCurveTo(uu * 3.9, -uu * 3.0, uu * 4.4, -uu * 2.9); p.quadraticCurveTo(0, -uu * 3.5, -uu * 4.4, -uu * 2.9); });
      c.strokeStyle = "rgba(200,205,210,0.35)"; c.lineWidth = l * 0.6; c.beginPath();
      for (let i = -8; i <= 8; i++) { c.moveTo(i * 0.42 * uu, -uu * 3.25); c.lineTo(i * 0.19 * uu, -uu * 5.0); }
      c.stroke();
      c.strokeStyle = "rgba(15,15,20,0.6)"; c.lineWidth = l * 0.6; c.beginPath();
      for (let i = 0; i < 4; i++) { const yy = -uu * (3.4 + i * 0.42), w = 3.2 - i * 0.42; c.moveTo(-w * uu, yy); c.quadraticCurveTo(0, yy - uu * 0.12, w * uu, yy); }
      c.stroke();
      inked(c, "#2e3436", l, (p) => { p.moveTo(-uu * 1.9, -uu * 5.0); p.quadraticCurveTo(0, -uu * 5.3, uu * 1.9, -uu * 5.0); p.lineTo(uu * 2.05, -uu * 5.35); p.quadraticCurveTo(0, -uu * 5.55, -uu * 2.05, -uu * 5.35); p.closePath(); });   // 용마루
      // 창호와 문: 문살
      for (const [wx, wy, ww, wh] of [[-2.6, -2.2, 1.1, 1.1], [-0.6, -2.35, 1.2, 2.3], [1.5, -2.2, 1.1, 1.1]]) {
        inked(c, "#f7ead0", l * 0.7, (p) => rrect(p, wx * uu, wy * uu, ww * uu, wh * uu, uu * 0.03));
        c.strokeStyle = "rgba(110,70,35,0.85)"; c.lineWidth = l * 0.45; c.beginPath();
        for (let k = 1; k < 4; k++) { c.moveTo((wx + ww * k / 4) * uu, wy * uu); c.lineTo((wx + ww * k / 4) * uu, (wy + wh) * uu); }
        for (let k = 1; k < (wh > 1.5 ? 6 : 4); k++) { const yy = wy + wh * k / (wh > 1.5 ? 6 : 4); c.moveTo(wx * uu, yy * uu); c.lineTo((wx + ww) * uu, yy * uu); }
        c.stroke();
      }
      // 앞 돌담 (가운데는 트였다)
      for (const [a, b] of [[-4.4, -1.3], [1.3, 4.4]]) for (let x0 = a; x0 < b; x0 += 0.55) rockAt(c, (x0 + 0.27) * uu, uu * 0.85, uu * 0.3, uu * 0.2, l * 0.7);
    });
    blit(s, x, y, behind ? 0.4 : 1);
  } else if (kind === "가판") {
    const s = cachedSprite("stall", 4.2, 3.6, 2.1, 3.1, (c, uu) => {
      const l = lineW(uu);
      groundShadow(c, uu * 0.2, 0, uu * 1.9, uu * 0.45);
      for (const bx of [-1.5, 1.5]) { inked(c, "#8a6440", l, (p) => rrect(p, (bx - 0.09) * uu, -uu * 2.6, uu * 0.18, uu * 2.6, uu * 0.05)); }
      rockAt(c, -uu * 1.0, -uu * 0.05, uu * 0.35, uu * 0.25, l); rockAt(c, uu * 1.0, -uu * 0.05, uu * 0.35, uu * 0.25, l);
      inked(c, "#c08a52", l, (p) => rrect(p, -uu * 1.75, -uu * 0.85, uu * 3.5, uu * 0.42, uu * 0.06));
      c.strokeStyle = "rgba(80,50,20,0.55)"; c.lineWidth = l * 0.5; c.beginPath(); c.moveTo(-uu * 1.6, -uu * 0.62); c.lineTo(uu * 1.6, -uu * 0.65); c.stroke();
      // 가죽 차양: 줄무늬
      inked(c, "#e7d2a6", l, (p) => { p.moveTo(-uu * 1.9, -uu * 2.2); p.lineTo(-uu * 1.6, -uu * 2.9); p.lineTo(uu * 1.6, -uu * 2.9); p.lineTo(uu * 1.9, -uu * 2.2); p.closePath(); });
      c.fillStyle = "#c0533a";
      for (let i = 0; i < 4; i++) { c.beginPath(); const a = -1.9 + i * 0.95; c.moveTo((a + 0.05) * uu, -uu * 2.2); c.lineTo((a * 0.85 + 0.1) * uu, -uu * 2.9); c.lineTo((a * 0.85 + 0.5) * uu, -uu * 2.9); c.lineTo((a + 0.5) * uu, -uu * 2.2); c.fill(); }
      for (let i = 0; i < 5; i++) blob(c, (-1.7 + i * 0.85) * uu, -uu * 2.2, uu * 0.24, uu * 0.14, i % 2 ? "#c0533a" : "#e7d2a6", l * 0.7);
    });
    blit(s, x, y);
    const goods = Object.keys(inv).filter((k) => k !== "조가비").slice(0, 4);
    goods.forEach((it, i) => { const im = iconCanvas(it); if (im) g.drawImage(im, x + u * (-1.4 + i * 0.75), y - u * 1.45, u * 0.7, u * 0.7); });
    if (inv["조가비"]) { g.fillStyle = "#f1dcc4"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.6; for (let i = 0; i < Math.min(4, inv["조가비"]); i++) { g.beginPath(); g.ellipse(x + u * (1.2 + i * 0.12), y - u * (0.95 + i * 0.05), u * 0.12, u * 0.09, 0, 0, TAU); g.fill(); g.stroke(); } }
    if (dist(sx, sy, S.pos.x, S.pos.y) < 9) worldLabel(name || "가판", x, y - u * 3.3, sc, "#ffe3b0", true);
  } else if (kind === "밭") {
    drawField(st, x, y, u, lw, g, now);
  } else if (kind === "논") {
    drawPaddy(st, x, y, u, lw, g, now);
  } else if (kind === "물독") {
    drawJar(st, x, y, u, lw, g, now);
  } else if (kind === "잔칫상") {
    drawFeastTable(st, x, y, u, lw, g, now);
  } else if (kind === "가마") {
    drawKiln(st, x, y, u, lw, g, now);
  } else if (kind === "마을 종") {
    drawBell(st, x, y, u, lw, g, now);
  } else if (kind === "큰 돌") {
    drawBigStone(st, x, y, u, lw, g, now);
  } else if (kind === "고인돌") {
    drawDolmen(st, x, y, u, lw, g, now);
  } else if (kind === "물레") {
    drawSpin(st, x, y, u, lw, g, now);
  } else if (kind === "다리") {
    drawBridge(st, x, y, u, lw, g, now);
  } else if (kind === "물레방아") {
    drawMill(st, x, y, u, lw, g, now);
  } else if (kind === "베틀") {
    drawLoom(st, x, y, u, lw, g, now);
    if ((st[5] || {})["전동기"]) {   // 전동기 (348장): 베틀 옆 구리 모터, 돌면 굴대가 반짝 돈다
      const mx = x + u * 1.35, my = y - u * 0.45, run = ((st[5] || {})["짜는"] || 0) > 0 && (((st[5] || {})["전기"] || 0) > 0 || gridNearC(st[2], st[3]));
      inked(g, "#b8743a", lw, (c) => c.ellipse(mx, my, u * 0.32, u * 0.26, 0, 0, TAU));
      g.strokeStyle = "#8a4f22"; g.lineWidth = Math.max(1, lw * 0.5); for (let i = -2; i <= 2; i++) { g.beginPath(); g.moveTo(mx + i * u * 0.1, my - u * 0.22); g.lineTo(mx + i * u * 0.1, my + u * 0.22); g.stroke(); }
      const a = run ? now / 60 : 0; g.strokeStyle = "#5f6b70"; g.lineWidth = Math.max(1, lw); g.beginPath(); g.moveTo(mx - u * 0.45, my); g.lineTo(mx - u * 0.32, my); g.stroke();
      g.strokeStyle = run ? "#ffe27a" : "#6a7478"; g.beginPath(); g.moveTo(mx + Math.cos(a) * u * 0.12, my + Math.sin(a) * u * 0.12); g.lineTo(mx - Math.cos(a) * u * 0.12, my - Math.sin(a) * u * 0.12); g.stroke();
    }
  } else if (kind === "올가미") {
    drawSnare(st, x, y, u, lw, g, now);
  } else if (kind === "토끼 우리") {
    drawHutch(st, x, y, u, lw, g, now);
  } else if (kind === "둑") {
    drawLevee(st, x, y, u, lw, g, now);
  } else if (kind === "곡식 독") {
    drawGrainJar(st, x, y, u, lw, g, now);
  } else if (kind === "과녁") {
    drawTarget(st, x, y, u, lw, g, now);
  } else if (kind === "돌탑") {
    drawCairn(st, x, y, u, lw, g, now);
  } else if (kind === "망루") {
    drawTower(st, x, y, u, lw, g, now);
    const tfi = st[5] || {};
    if (tfi["탐조등"]) {   // 탐조등 (352장): 망루 꼭대기 쇠 테 렌즈. 밤에 켜지면 빛줄기가 빙빙 돈다
      const hx = x, hy = y - u * 5.6;
      inked(g, "#5f6b70", lw, (c) => c.rect(hx - u * 0.35, hy - u * 0.3, u * 0.7, u * 0.5));
      inked(g, "#fff2b0", lw * 0.6, (c) => c.ellipse(hx + u * 0.35, hy - u * 0.05, u * 0.08, u * 0.2, 0, 0, TAU));
      if (tfi["비춤"]) {
        const a = now / 1400, R = ((S.balance || {})["sl.range"] ?? 35) * u * 0.55;
        g.save(); g.globalCompositeOperation = "lighter"; g.globalAlpha = 0.16; g.fillStyle = "#fff4c0";
        g.beginPath(); g.moveTo(hx, hy); g.lineTo(hx + Math.cos(a - 0.12) * R, hy + Math.sin(a - 0.12) * R * 0.55 + u * 5); g.lineTo(hx + Math.cos(a + 0.12) * R, hy + Math.sin(a + 0.12) * R * 0.55 + u * 5); g.closePath(); g.fill();
        g.globalAlpha = 0.22; g.beginPath(); g.ellipse(hx + Math.cos(a) * R, hy + Math.sin(a) * R * 0.55 + u * 5, u * 2.2, u * 1.1, 0, 0, TAU); g.fill(); g.restore();
      }
    }
  } else if (kind === "솟대") {
    drawSotdae(st, x, y, u, lw, g, now);
  } else if (kind === "얼음 굴") {
    drawIcehouse(st, x, y, u, lw, g, now);
  } else if (kind === "숯가마") {
    drawCharKiln(st, x, y, u, lw, g, now);
  } else if (kind === "누에 채반") {
    drawSilkTray(st, x, y, u, lw, g, now);
  } else if (kind === "돼지우리") {
    drawPigpen(st, x, y, u, lw, g, now);
  } else if (kind === "표지 장대") {
    drawSign(st, x, y, u, lw, g, now);
  } else if (kind === "도랑") {
    drawDitch(st, x, y, u, lw, g, now);
  } else if (kind === "통발") {
    drawTongbal(st, x, y, u, lw, g, now);
  } else if (kind === "나루터") {
    drawNaru(st, x, y, u, lw, g, now);
  } else if (kind === "주막") {
    drawJumak(st, x, y, u, lw, g, now);
  } else if (kind === "널") {
    drawNeol(st, x, y, u, lw, g, now);
  } else if (kind === "책꽂이") {
    drawBookshelf(st, x, y, u, lw, g, now);
  } else if (kind === "첨성대") {
    drawCheomseong(st, x, y, u, lw, g, now);
  } else if (kind === "지동의") {
    drawJidong(st, x, y, u, lw, g, now);
  } else if (kind === "돌길") {
    drawRoad(st, x, y, u, lw, g, now);
  } else if (kind === "해시계") {
    drawSundial(st, x, y, u, lw, g, now);
  } else if (kind === "두엄 더미") {
    drawCompost(st, x, y, u, lw, g, now);
  } else if (kind === "덕장") {
    drawRack(st, x, y, u, lw, g, now);
  } else if (kind === "구들") {
    drawOndol(st, x, y, u, lw, g, now);
  } else if (kind === "우물") {
    drawWell(st, x, y, u, lw, g, now);
  } else if (kind === "새김 바위") {
    drawCarving(st, x, y, u, lw, g, now);
  } else if (kind === "봉화대") {
    drawBeacon(st, x, y, u, lw, g, now);
  } else if (kind === "풍차") {
    drawPungcha(st, x, y, u, lw, g, now);
  } else if (kind === "진료소") {
    drawUiwon(st, x, y, u, lw, g, now);
  } else if (kind === "전기 오븐") {
    drawObeun(st, x, y, u, lw, g, now);
  } else if (kind === "전화기") {
    drawJeonhwa(st, x, y, u, lw, g, now);
  } else if (kind === "목욕통") {
    drawMogyok(st, x, y, u, lw, g, now);
  } else if (kind === "재봉틀") {
    drawJaebong(st, x, y, u, lw, g, now);
  } else if (kind === "바람 발전기") {
    drawBaram(st, x, y, u, lw, g, now);
  } else if (kind === "물레 발전기") {
    drawDynamo(st, x, y, u, lw, g, now);
  } else if (kind === "우체통") {
    drawMailbox(st, x, y, u, lw, g, now);
  } else if (kind === "전기 울타리") {
    drawJeongi(st, x, y, u, lw, g, now);
  } else if (kind === "영사기") {
    drawYeongsa(st, x, y, u, lw, g, now);
  } else if (kind === "전기밥솥") {
    drawBapsot(st, x, y, u, lw, g, now);
  } else if (kind === "찜질방") {
    drawJjimjil(st, x, y, u, lw, g, now);
  } else if (kind === "새집") {
    drawSaejip(st, x, y, u, lw, g, now);
  } else if (kind === "어항") {
    drawEohang(st, x, y, u, lw, g, now);
  } else if (kind === "갈옷 널기") {
    drawGalotSpread(st, x, y, u, lw, g, now);
  } else if (kind === "둠벙") {
    drawDumbeong(st, x, y, u, lw, g, now);
  } else if (kind === "돌담") {
    drawStoneWall(st, x, y, u, lw, g);
  } else if (kind === "꽃밭") {
    drawKkotbat(st, x, y, u, lw, g, now);
  } else if (kind === "줄타기 줄") {
    drawJultagi(st, x, y, u, lw, g, now);
  } else if (kind === "부탁판") {
    drawButak(st, x, y, u, lw, g, now);
  } else if (kind === "비둘기장") {
    drawDovecote(st, x, y, u, lw, g, now);
  } else if (kind === "시소") {
    drawSiso(st, x, y, u, lw, g, now);
  } else if (kind === "평상") {
    drawPyeongsang(st, x, y, u, lw, g, now);
  } else if (kind === "타임캡슐") {
    drawCapsule(st, x, y, u, lw, g, now);
  } else if (kind === "청백기") {
    drawCheongbaek(st, x, y, u, lw, g, now);
  } else if (kind === "세탁기") {
    drawSetakgi(st, x, y, u, lw, g, now);
  } else if (kind === "염소 우리") {
    drawGoatpen(st, x, y, u, lw, g, now);
  } else if (kind === "투표함") {
    drawTupyo(st, x, y, u, lw, g, now);
  } else if (kind === "바둑판") {
    drawGoban(st, x, y, u, lw, g, now);
  } else if (kind === "파출소") {
    drawPachulso(st, x, y, u, lw, g, now);
  } else if (kind === "뻥튀기 기계") {
    drawPpeong(st, x, y, u, lw, g, now);
  } else if (kind === "금고") {
    drawGeumgo(st, x, y, u, lw, g, now);
  } else if (kind === "시계탑") {
    drawSigyetap(st, x, y, u, lw, g, now);
  } else if (kind === "정거장") {
    drawGicha(st, x, y, u, lw, g, now);
  } else if (kind === "뒷간") {
    drawDwitgan(st, x, y, u, lw, g, now);
  } else if (kind === "축음기") {
    drawChugeum(st, x, y, u, lw, g, now);
  } else if (kind === "라디에이터") {
    drawRadiator(st, x, y, u, lw, g, now);
  } else if (kind === "낙엽 더미") {
    drawNakyeop(st, x, y, u, lw, g, now);
  } else if (kind === "철봉") {
    drawCheolbong(st, x, y, u, lw, g, now);
  } else if (kind === "이정표") {
    drawIjeongpyo(st, x, y, u, lw, g, now);
  } else if (kind === "서낭당") {
    drawSeonang(st, x, y, u, lw, g, now);
  } else if (kind === "외양간") {
    drawOeyanggan(st, x, y, u, lw, g, now);
  } else if (kind === "풍구") {
    drawPunggu(st, x, y, u, lw, g, now);
  } else if (kind === "인쇄기") {
    drawSinmun(st, x, y, u, lw, g, now);
  } else if (kind === "등대") {
    drawDeungdae(st, x, y, u, lw, g, now);
  } else if (kind === "증기기관") {
    drawJeunggi(st, x, y, u, lw, g, now);
  } else if (kind === "태양열 조리기") {
    drawTaeyang(st, x, y, u, lw, g, now);
  } else if (kind === "불종") {
    drawBuljong(st, x, y, u, lw, g, now);
  } else if (kind === "열기구") {
    drawYeolgi(st, x, y, u, lw, g, now);
  } else if (kind === "칠판") {
    drawChilpan(st, x, y, u, lw, g, now);
  } else if (kind === "피뢰침") {
    drawPiroe(st, x, y, u, lw, g, now);
  } else if (kind === "수도") {
    drawSudo(st, x, y, u, lw, g, now);
  } else if (kind === "양수기") {
    drawYangsu(st, x, y, u, lw, g, now);
  } else if (kind === "냉장고") {
    drawNaengjang(st, x, y, u, lw, g, now);
  } else if (kind === "전봇대") {
    drawJeonbong(st, x, y, u, lw, g, now);
  } else if (kind === "텐트") {
    drawTent(st, x, y, u, lw, g, now);
  } else if (kind === "경보기") {
    drawGyeongbo(st, x, y, u, lw, g, now);
  } else if (kind === "전기난로") {
    drawNanro(st, x, y, u, lw, g, now);
  } else if (kind === "선풍기") {
    drawSeonpung(st, x, y, u, lw, g, now);
  } else if (kind === "전등") {
    drawJeondeung(st, x, y, u, lw, g, now);
  } else if (kind === "나눔 뒤주") {
    drawDuiju(st, x, y, u, lw, g, now);
  } else if (kind === "연자방아") {
    drawYeonja(st, x, y, u, lw, g, now);
  } else if (kind === "횃대") {
    drawTorchpost(st, x, y, u, lw, g, now);
  } else if (kind === "허수아비") {
    drawScarecrow(st, x, y, u, lw, g, now);
  } else if (kind === "원두막") {
    drawWondu(st, x, y, u, lw, g, now);
  } else if (kind === "눈사람") {
    drawSnowman(st, x, y, u, lw, g, now);
  } else if (kind === "부엉이 집") {
    drawOwlBox(st, x, y, u, lw, g, now);
  } else if (kind === "별똥돌") {   // 별똥별 (279장): 그을린 구덩이 한가운데 까만 돌, 밤엔 잉걸처럼 은은히 빛난다
    g.save(); g.fillStyle = "rgba(40,28,18,0.45)"; g.beginPath(); g.ellipse(x, y + u * 0.1, u * 1.3, u * 0.6, 0, 0, TAU); g.fill();
    g.strokeStyle = "rgba(90,70,50,0.7)"; g.lineWidth = Math.max(1, lw * 0.8); g.beginPath(); g.ellipse(x, y + u * 0.1, u * 1.15, u * 0.5, 0, 0, TAU); g.stroke(); g.restore();
    inked(g, "#2e2a2a", lw, (c) => { c.moveTo(x - u * 0.45, y); c.quadraticCurveTo(x - u * 0.4, y - u * 0.5, x, y - u * 0.55); c.quadraticCurveTo(x + u * 0.5, y - u * 0.45, x + u * 0.45, y); c.quadraticCurveTo(x, y + u * 0.2, x - u * 0.45, y); });
    const glow = 0.35 + 0.25 * Math.sin(now / 600 + st[0]); g.fillStyle = `rgba(255,140,60,${glow})`; for (const [dx, dy] of [[-0.15, -0.25], [0.18, -0.15], [0.02, -0.4]]) { g.beginPath(); g.arc(x + dx * u, y + dy * u, u * 0.05, 0, TAU); g.fill(); }
  } else if (kind === "보부상") {
    drawPeddler(st, x, y, u, lw, g, now);
  } else if (kind === "남사당패") {
    drawNamsadang(st, x, y, u, lw, g, now);
  } else if (kind === "약장수") {
    drawYakjangsu(st, x, y, u, lw, g, now);
  } else if (kind === "엿장수") {
    drawYeotjangsu(st, x, y, u, lw, g, now);
  } else if (kind === "투호 항아리") {
    drawTuhoPot(st, x, y, u, lw, g, now);
  } else if (kind === "어린 나무") {
    drawSapling(st, x, y, u, lw, g, now);
  } else if (kind === "멍석") {
    drawMat(st, x, y, u, lw, g, now);
  } else if (kind === "측우기") {
    drawRainGauge(st, x, y, u, lw, g, now);
  } else if (kind === "딸랑이 줄") {
    drawRattle(st, x, y, u, lw, g, now);
  } else if (kind === "갈대발") {
    drawReedBlind(st, x, y, u, lw, g, now);
  } else if (kind === "젓독") {
    drawJeotdok(st, x, y, u, lw, g, now);
  } else if (kind === "연등") {
    drawLantern(st, x, y, u, lw, g, now);
  } else if (kind === "기름틀") {
    drawOilPress(st, x, y, u, lw, g, now);
  } else if (kind === "연못") {
    drawPond(st, x, y, u, lw, g, now);
  } else if (kind === "표고목") {
    drawPyogo(st, x, y, u, lw, g, now);
  } else if (kind === "수액 받이") {
    drawSapTap(st, x, y, u, lw, g, now);
  } else if (kind === "모판") {
    drawMopan(st, x, y, u, lw, g, now);
  } else if (kind === "떡판") {
    drawTtokpan(st, x, y, u, lw, g, now);
  } else if (kind === "달집") {
    drawDaljip(st, x, y, u, lw, g, now);
  } else if (kind === "약초밭") {
    drawHerbbed(st, x, y, u, lw, g, now);
  } else if (kind === "닭장") {
    drawCoop(st, x, y, u, lw, g, now);
    const geese = (st[5] || {})["거위"] || 0; for (let k = 0; k < geese; k++) drawGooseBody(x + u * (1.2 + k * 0.9), y + u * (0.4 + k * 0.2), u * 1.4, k ? -1 : 1, now, k, false);   // 거위 (617장)
  } else if (kind === "그네") {
    drawSwing(st, x, y, u, lw, g, now);
  } else if (kind === "벌통") {
    const hung = (st[5] || {})["매달림"] ? u * 1.4 : 0;   // 담비 (607장): 매단 벌통은 들려 있다
    if (hung) { g.fillStyle = "rgba(0,0,0,0.15)"; g.beginPath(); g.ellipse(x, y, u * 0.5, u * 0.15, 0, 0, TAU); g.fill(); }
    drawBeebox(st, x, y - hung, u, lw, g, now);
    drawDambiMarks(st, x, y, u, g);
  } else if (kind === "가마솥") {
    drawSot(st, x, y, u, lw, g, now);
  } else if (kind === "장승") {
    drawJangseung(st, x, y, u, lw, g, now);
  } else if (kind === "씨름판") {
    drawSsireum(st, x, y, u, lw, g, now);
  } else if (kind === "돌림판") {
    drawWheel(st, x, y, u, lw, g, now);
  } else if (kind === "술독") {
    drawBrewJar(st, x, y, u, lw, g, now);
  } else if (kind === "장독") {
    drawCrock(st, x, y, u, lw, g, now);
  } else if (kind === "그물") {
    drawNet(st, x, y, u, lw, g, now);
  } else if (kind === "함정") {
    drawTrap(st, x, y, u, lw, g, now);
  } else if (kind === "얼음 구멍") {
    drawIceHole(st, x, y, u, lw, g, now);
  } else if (kind === "창고") {
    const s = cachedSprite("store", 3, 2.6, 1.5, 2.2, (c, uu) => {
      const l = lineW(uu);
      groundShadow(c, uu * 0.15, 0, uu * 1.3, uu * 0.35);
      inked(c, "#9a6a3e", l, (p) => rrect(p, -uu * 1.1, -uu * 1.1, uu * 2.2, uu * 1.1, uu * 0.08));
      inked(c, "#b88450", l, (p) => { p.moveTo(-uu * 1.1, -uu * 1.1); p.lineTo(-uu * 0.85, -uu * 1.7); p.lineTo(uu * 1.35, -uu * 1.7); p.lineTo(uu * 1.1, -uu * 1.1); p.closePath(); });
      c.strokeStyle = "rgba(60,36,16,0.7)"; c.lineWidth = l * 0.7; c.beginPath();
      for (let i = 1; i < 3; i++) { c.moveTo(-uu * 1.1, -uu * 1.1 + i * uu * 0.37); c.lineTo(uu * 1.1, -uu * 1.1 + i * uu * 0.37); }
      c.stroke();
      inked(c, "#6a4a2a", l * 0.8, (p) => rrect(p, -uu * 0.2, -uu * 0.85, uu * 0.4, uu * 0.3, uu * 0.05));
    });
    blit(s, x, y);
    if (vid) { g.fillStyle = "#c0392b"; g.beginPath(); g.moveTo(x + u * 0.9, y - u * 1.7); g.lineTo(x + u * 0.9, y - u * 2.4); g.lineTo(x + u * 1.4, y - u * 2.2); g.lineTo(x + u * 0.9, y - u * 2.0); g.fill(); }
    // 글씨 대신 그림: 많이 넣은 물건이 문 앞에 쌓이고, 가득할수록 자루가 늘어난다
    const n = Object.values(inv).reduce((a, b) => a + b, 0);
    const sacks = Math.min(4, Math.ceil(n / 8));
    for (let i = 0; i < sacks; i++) {
      const bx = x + u * (1.35 + (i % 2) * 0.38), by = y - u * (0.05 + Math.floor(i / 2) * 0.42);
      inked(g, i % 2 ? "#c49a62" : "#b08850", lw * 0.8, (c) => c.ellipse(bx, by - u * 0.2, u * 0.22, u * 0.24, 0, 0, TAU));
      g.strokeStyle = "#6a4a24"; g.lineWidth = lw * 0.7; g.beginPath(); g.moveTo(bx - u * 0.07, by - u * 0.44); g.lineTo(bx, by - u * 0.52); g.lineTo(bx + u * 0.07, by - u * 0.44); g.stroke();
    }
    const top = Object.entries(inv).filter(([, c]) => c > 0).sort((a, b) => b[1] - a[1]).slice(0, 3);
    top.forEach(([it], i) => { const im = iconCanvas(it); if (im) g.drawImage(im, x + u * (-0.9 + i * 0.62), y - u * (2.3 - (i % 2) * 0.12), u * 0.78, u * 0.78); });
  } else if (kind === "마을 깃발") {
    groundShadow(g, x, y, u * 0.4, u * 0.12);
    inked(g, THEME.trunk, lw, (c) => rrect(c, x - u * 0.08, y - u * 3.4, u * 0.16, u * 3.4, u * 0.06));
    const t = now / 300;
    inked(g, "#d2412f", lw, (c) => {
      c.moveTo(x + u * 0.08, y - u * 3.3);
      c.bezierCurveTo(x + u * 0.6, y - u * (3.3 + Math.sin(t) * 0.15), x + u * 1.0, y - u * (3.2 - Math.sin(t + 1) * 0.15), x + u * 1.6, y - u * (3.2 + Math.sin(t + 2) * 0.12));
      c.lineTo(x + u * 1.6, y - u * (2.4 + Math.sin(t + 2) * 0.12));
      c.bezierCurveTo(x + u * 1.0, y - u * (2.4 - Math.sin(t + 1) * 0.15), x + u * 0.6, y - u * (2.5 + Math.sin(t) * 0.15), x + u * 0.08, y - u * 2.5);
      c.closePath();
    });
    g.fillStyle = "#ffd25a"; g.beginPath(); g.arc(x + u * 0.8, y - u * 2.88, u * 0.17, 0, TAU); g.fill();
    blob(g, x, y - u * 3.45, u * 0.13, u * 0.13, "#ffd25a", lw * 0.8);
    worldLabel(name || "", x, y + u * 0.7, sc, "#ffe3b0", true);
  }
}

// 열차 칸: 땅에 놓인 상자를 위로 세워 입체로 그린다
function drawWreck(toX, toY, sc, inside) {
  const [x, y, ang, len, wid] = S.wreck;
  const T = THEME.train, u = sc, lw = lineW(sc), g = ctx, Hp = 2.3 * u;
  const ax = Math.cos(ang), ay = Math.sin(ang), nx = -ay, ny = ax;
  const P = (a, n) => [toX(x + ax * a + nx * n), toY(y + ay * a + ny * n)];
  const c = [P(-len / 2, -wid / 2), P(len / 2, -wid / 2), P(len / 2, wid / 2), P(-len / 2, wid / 2)];
  const up = (p) => [p[0], p[1] - Hp];
  // 그림자
  g.fillStyle = THEME.shadow; g.beginPath(); c.forEach((p, i) => (i ? g.lineTo(p[0] + u * 0.6, p[1] + u * 0.3) : g.moveTo(p[0] + u * 0.6, p[1] + u * 0.3))); g.closePath(); g.fill();
  const alpha = inside ? 0.35 : 1;
  g.globalAlpha = alpha;
  // 보이는 옆면 (카메라 쪽으로 향한 면)
  const cxS = (c[0][0] + c[2][0]) / 2, cyS = (c[0][1] + c[2][1]) / 2;
  for (let i = 0; i < 4; i++) {
    const p0 = c[i], p1 = c[(i + 1) % 4];
    const mx = (p0[0] + p1[0]) / 2 - cxS, my = (p0[1] + p1[1]) / 2 - cyS;
    if (my <= 0.01) continue;
    const longSide = i % 2 === 0;
    const at = (s, t) => [p0[0] + (p1[0] - p0[0]) * s, p0[1] + (p1[1] - p0[1]) * s - Hp * t];
    const quad = (s0, s1, t0, t1, fill, stroke) => {
      const q = [at(s0, t0), at(s1, t0), at(s1, t1), at(s0, t1)];
      g.beginPath(); q.forEach((p, k) => (k ? g.lineTo(p[0], p[1]) : g.moveTo(p[0], p[1]))); g.closePath();
      if (fill) { g.fillStyle = fill; g.fill(); }
      if (stroke) { g.strokeStyle = THEME.ink; g.lineWidth = stroke; g.stroke(); }
    };
    quad(0, 1, 0, 1, mx > 0 ? T.side : T.body, lw);
    quad(0, 1, 0.38, 0.5, T.stripe);
    if (longSide) {
      const nWin = 6;
      for (let k = 0; k < nWin; k++) {
        const s0 = 0.05 + k / nWin * 0.92, s1 = s0 + 0.09;
        quad(s0, s1, 0.56, 0.86, T.window, lw * 0.6);
        quad(s0 + 0.01, s0 + 0.04, 0.62, 0.84, T.glass);
        if (k % 2 === 0) quad(s0 + 0.105, s0 + 0.14, 0.05, 0.86, shade(T.side, -0.15), lw * 0.6); // 문
      }
      const lab = at(0.2, 0.2); g.fillStyle = "#fff"; g.font = `${u * 0.8}px ${THEME.fontBold}`; g.textAlign = "center";
      g.beginPath(); g.arc(lab[0], lab[1] - u * 0.3, u * 0.45, 0, TAU); g.fillStyle = T.stripe; g.fill(); g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.6; g.stroke();
      g.fillStyle = "#fff"; g.fillText("2", lab[0], lab[1] - u * 0.02);
    }
    // 찌그러진 자국과 녹
    quad(0.6, 0.75, 0, 0.18, "rgba(140,80,40,0.45)");
  }
  // 지붕
  const r = c.map(up);
  g.beginPath(); r.forEach((p, i) => (i ? g.lineTo(p[0], p[1]) : g.moveTo(p[0], p[1]))); g.closePath();
  g.fillStyle = T.roof; g.fill(); g.strokeStyle = THEME.ink; g.lineWidth = lw; g.stroke();
  g.strokeStyle = "rgba(120,128,136,0.6)"; g.lineWidth = lw * 0.8;
  for (let k = 1; k < 8; k++) { const a = -len / 2 + len * k / 8; const p0 = up(P(a, -wid * 0.3)), p1 = up(P(a, wid * 0.3)); g.beginPath(); g.moveTo(p0[0], p0[1]); g.lineTo(p1[0], p1[1]); g.stroke(); }
  g.globalAlpha = 1;
}

// 열차 칸과 겹치는 것의 앞뒤 순서: 열차의 긴 축보다 카메라 쪽이면 앞
function wreckSortKey(wx, wy) {
  if (!S.wreck) return wy;
  const [x, y, ang, len] = S.wreck;
  if (dist(wx, wy, x, y) > len / 2 + 4) return wy;
  if (inWreck(wx, wy, 0)) return Math.min(wy, y - 0.01); // 칸 안: 지붕 아래
  const nx = -Math.sin(ang), ny = Math.cos(ang), s = ny >= 0 ? 1 : -1;
  const side = ((wx - x) * nx + (wy - y) * ny) * s;
  return side > 0 ? Math.max(wy, y + 0.01) : Math.min(wy, y - 0.01);
}
function inWreck(wx, wy, margin = 0.6) {
  if (!S.wreck) return false;
  const [x, y, ang, len, wid] = S.wreck;
  const dx = wx - x, dy = wy - y;
  const a = dx * Math.cos(ang) + dy * Math.sin(ang), n = -dx * Math.sin(ang) + dy * Math.cos(ang);
  return Math.abs(a) < len / 2 + margin && Math.abs(n) < wid / 2 + margin;
}

// 땅 위 글씨표 (둥근 종이 띠)
function worldLabel(text, x, y, sc, color = "#f3ead8", bold) {
  if (!text) return;
  const g = ctx;
  g.font = `${clamp(sc * 0.52, 12, 15)}px ${bold ? THEME.fontBold : THEME.font}`; g.textAlign = "center"; g.textBaseline = "middle";
  const tw = g.measureText(text).width, h = clamp(sc * 0.8, 18, 22);
  g.fillStyle = "rgba(34,24,16,0.72)"; g.beginPath(); rrect(g, x - tw / 2 - 8, y - h / 2, tw + 16, h, h / 2); g.fill();
  g.fillStyle = color; g.fillText(text, x, y + 1);
  g.textBaseline = "alphabetic";
}

function drawBoltScar(bt, x, y, u, now) {   // 벼락 맞은 나무: 밑동 둘레 그을음, 줄기를 타고 내린 검은 금과 불씨, 피어오르는 연기
  const g = ctx;
  g.fillStyle = "rgba(30,24,18,0.42)"; g.beginPath(); g.ellipse(x, y + u * 0.1, u * 1.5, u * 0.55, 0, 0, TAU); g.fill();
  g.fillStyle = "rgba(30,24,18,0.3)"; for (let i = 0; i < 5; i++) { const a = i * 1.3 + bt[0]; g.beginPath(); g.ellipse(x + Math.cos(a) * u * 1.6, y + u * 0.1 + Math.sin(a) * u * 0.6, u * 0.22, u * 0.1, a, 0, TAU); g.fill(); }
  const pts = [[0.06, -0.02], [-0.16, -0.55], [0.12, -1.0], [-0.1, -1.5], [0.08, -1.95]];
  g.lineCap = "round"; g.lineJoin = "round";
  for (const [col, lw] of [["#1c1612", Math.max(3, u * 0.16)], ["#e8742a", Math.max(1.5, u * 0.05)]]) { g.strokeStyle = col; g.lineWidth = lw; g.beginPath(); pts.forEach(([dx, dy], i) => (i ? g.lineTo : g.moveTo).call(g, x + dx * u, y + dy * u)); g.stroke(); }
  const glow = 0.5 + 0.5 * Math.sin(now / 300 + bt[0]); g.fillStyle = `rgba(255,170,70,${0.5 * glow})`; g.beginPath(); g.arc(x - u * 0.16, y - u * 0.55, u * 0.12, 0, TAU); g.fill();
  for (let i = 0; i < 3; i++) {
    const k = ((now / 2600 + i / 3 + bt[0] * 0.13) % 1), sx = x + Math.sin(k * 6 + i) * u * 0.3, sy = y - u * (1.9 + k * 2.0);
    g.fillStyle = `rgba(110,105,100,${0.45 * (1 - k)})`; g.beginPath(); g.arc(sx, sy, u * (0.22 + k * 0.4), 0, TAU); g.fill();
  }
}

function drawGangRing(gg, x, y, u, now) {   // 강강술래: 밟아 다진 둥근 길, 달빛 고리, 떠오르는 노랫말
  const g = ctx, R = gg[4] * u, ry = R * 0.62;
  g.save(); g.fillStyle = "rgba(255,244,210,0.12)"; g.beginPath(); g.ellipse(x, y, R * 1.35, ry * 1.35, 0, 0, TAU); g.fill();
  g.strokeStyle = "rgba(120,90,50,0.45)"; g.lineWidth = u * 0.35; g.beginPath(); g.ellipse(x, y, R, ry, 0, 0, TAU); g.stroke();
  g.strokeStyle = "rgba(255,240,190,0.55)"; g.lineWidth = Math.max(1, u * 0.06); g.setLineDash([u * 0.25, u * 0.2]); g.lineDashOffset = -now / 60; g.beginPath(); g.ellipse(x, y, R, ry, 0, 0, TAU); g.stroke(); g.setLineDash([]);
  const words = ["강강~", "술래~"];
  for (let i = 0; i < 2; i++) { const k = ((now / 1800 + i * 0.5) % 1); g.font = `bold ${Math.round(u * 0.45)}px sans-serif`; g.textAlign = "center"; g.fillStyle = `rgba(255,236,180,${0.85 * (1 - k)})`; g.fillText(words[i], x + (i ? R * 0.5 : -R * 0.5), y - u * (2.4 + k * 1.4)); }
  g.restore();
}

function drawJumak(st, x, y, u, lw, g, now) {   // 주막: 낮은 흙벽 초가, 앞에 평상과 차린 그릇, 장대에 매단 '酒' 깃발이 나부낀다
  const inv = st[5] || {}, dishes = Object.keys(inv).filter((k) => k !== "조가비" && k !== "손님").reduce((a, k) => a + inv[k], 0);
  groundShadow(g, x, y + u * 0.1, u * 2.6, u * 0.6);
  inked(g, "#c49a64", lw, (c) => rrect(c, x - u * 1.9, y - u * 1.6, u * 3.4, u * 1.6, u * 0.12));   // 흙벽
  g.fillStyle = "rgba(120,80,40,0.35)"; for (let i = 0; i < 6; i++) { g.beginPath(); g.ellipse(x - u * 1.5 + i * u * 0.6, y - u * 0.9 + (i % 2) * u * 0.35, u * 0.14, u * 0.08, 0, 0, TAU); g.fill(); }
  inked(g, "#5a3a1a", lw * 0.8, (c) => rrect(c, x - u * 0.45, y - u * 1.25, u * 0.75, u * 1.25, u * 0.06));   // 문
  inked(g, "#d9b66a", lw, (c) => { c.moveTo(x - u * 2.35, y - u * 1.45); c.quadraticCurveTo(x - u * 0.2, y - u * 3.2, x + u * 1.95, y - u * 1.45); c.quadraticCurveTo(x - u * 0.2, y - u * 1.75, x - u * 2.35, y - u * 1.45); });   // 초가지붕
  g.strokeStyle = "rgba(140,100,40,0.6)"; g.lineWidth = Math.max(1, u * 0.04); g.beginPath(); for (let i = 0; i < 9; i++) { const t = i / 8; g.moveTo(x - u * 2.2 + t * u * 4.0, y - u * 1.5); g.lineTo(x - u * 0.2 + (t - 0.5) * u * 1.2, y - u * 2.7); } g.stroke();
  // 평상과 그릇
  inked(g, "#a67c4a", lw * 0.8, (c) => rrect(c, x + u * 0.6, y - u * 0.35, u * 1.9, u * 0.45, u * 0.05));
  for (const lx of [0.75, 2.3]) inked(g, "#6b4a2a", lw * 0.5, (c) => rrect(c, x + lx * u, y + u * 0.05, u * 0.12, u * 0.35, u * 0.03));
  for (let i = 0; i < Math.min(5, dishes); i++) { blob(g, x + u * (0.9 + i * 0.33), y - u * 0.4, u * 0.14, u * 0.07, "#f2ead8", lw * 0.5); g.fillStyle = "rgba(255,255,255,0.6)"; g.beginPath(); g.arc(x + u * (0.9 + i * 0.33), y - u * (0.55 + 0.1 * Math.sin(now / 400 + i)), u * 0.05, 0, TAU); g.fill(); }
  // 깃대와 깃발
  g.strokeStyle = THEME.ink; g.lineWidth = Math.max(2, u * 0.08); g.beginPath(); g.moveTo(x - u * 2.5, y + u * 0.1); g.lineTo(x - u * 2.5, y - u * 3.3); g.stroke();
  const wv = Math.sin(now / 300 + st[0]) * u * 0.1;
  inked(g, "#f7f0dc", lw * 0.7, (c) => { c.moveTo(x - u * 2.5, y - u * 3.25); c.quadraticCurveTo(x - u * 2.05, y - u * 3.2 + wv, x - u * 1.65, y - u * 3.25 + wv); c.lineTo(x - u * 1.65, y - u * 2.35 + wv); c.quadraticCurveTo(x - u * 2.05, y - u * 2.3, x - u * 2.5, y - u * 2.35); c.closePath(); });
  g.fillStyle = "#b03a2e"; g.font = `bold ${Math.round(u * 0.55)}px serif`; g.textAlign = "center"; g.textBaseline = "middle"; g.fillText("酒", x - u * 2.07, y - u * 2.8 + wv * 0.6); g.textBaseline = "alphabetic";
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 9) worldLabel(`주막${inv["조가비"] ? ` · 돈궤 ${inv["조가비"]}` : ""}`, x, y - u * 3.6, u, "#ffe9c0");
}
function drawCheomseong(st, x, y, u, lw, g, now) {   // 첨성대: 호리병처럼 불룩한 돌탑, 돌 줄눈, 허리에 네모 창, 꼭대기 井 자 돌. 밤엔 꼭대기 위로 별이 반짝
  const H = u * 4.2, rB = u * 1.15, rT = u * 0.5;
  groundShadow(g, x, y + u * 0.1, u * 1.4, u * 0.35);
  inked(g, "#cbbf9f", lw, (c) => rrect(c, x - u * 1.25, y - u * 0.35, u * 2.5, u * 0.45, u * 0.06));   // 기단
  const prof = (t) => t > 0.82 ? rT : rT + (rB - rT) * Math.pow(1 - t / 0.82, 2.2) + Math.sin(Math.min(1, t / 0.82) * Math.PI) * u * 0.12;   // 아래는 불룩, 위는 곧은 목   // t=0 바닥 → 1 꼭대기
  inked(g, "#d9ceb0", lw, (c) => { c.moveTo(x - prof(0), y - u * 0.3); for (let i = 1; i <= 12; i++) { const t = i / 12; c.lineTo(x - prof(t), y - u * 0.3 - t * H); } for (let i = 12; i >= 0; i--) { const t = i / 12; c.lineTo(x + prof(t), y - u * 0.3 - t * H); } c.closePath(); });
  g.fillStyle = "rgba(120,100,70,0.16)"; g.beginPath(); g.moveTo(x + u * 0.15, y - u * 0.3); for (let i = 0; i <= 12; i++) { const t = i / 12; g.lineTo(x + prof(t), y - u * 0.3 - t * H); } g.lineTo(x + u * 0.1, y - u * 0.3 - H); g.closePath(); g.fill();   // 그늘진 오른쪽
  g.strokeStyle = "rgba(110,90,60,0.55)"; g.lineWidth = Math.max(1, lw * 0.45); g.beginPath();
  for (let i = 1; i < 12; i++) { const t = i / 12, yy = y - u * 0.3 - t * H, r = prof(t); g.moveTo(x - r, yy); g.quadraticCurveTo(x, yy + u * 0.08, x + r, yy); for (let k = -2; k <= 2; k++) { const xx = x + (k + (i % 2) * 0.5) * r * 0.38; if (Math.abs(xx - x) < r - u * 0.05) { g.moveTo(xx, yy); g.lineTo(xx, yy + H / 12); } } }
  g.stroke();
  inked(g, "#3a2d22", lw * 0.8, (c) => rrect(c, x - u * 0.22, y - u * 0.3 - H * 0.52, u * 0.44, u * 0.44, u * 0.04));   // 허리 창
  const ty = y - u * 0.3 - H;
  inked(g, "#c6b994", lw, (c) => rrect(c, x - u * 0.75, ty - u * 0.22, u * 1.5, u * 0.22, u * 0.03));   // 井 자 돌
  inked(g, "#c6b994", lw, (c) => rrect(c, x - u * 0.62, ty - u * 0.42, u * 1.24, u * 0.2, u * 0.03));
  if ((S.snaps[S.snaps.length - 1] || {}).dark > 0.5) {   // 밤: 별
    for (let i = 0; i < 5; i++) { const a = now / 900 + i * 1.3, tw = 0.5 + 0.5 * Math.sin(now / 300 + i * 2); g.fillStyle = `rgba(255,244,190,${0.4 + 0.6 * tw})`; const sx = x + Math.cos(a) * u * (0.6 + i * 0.2), sy = ty - u * (0.9 + (i % 3) * 0.45); g.beginPath(); for (let k = 0; k < 8; k++) { const rr = k % 2 ? u * 0.05 : u * 0.14 * (0.7 + 0.3 * tw), aa = k * Math.PI / 4; k ? g.lineTo(sx + Math.cos(aa) * rr, sy + Math.sin(aa) * rr) : g.moveTo(sx + rr, sy); } g.closePath(); g.fill(); }
  }
}
function drawBookshelf(st, x, y, u, lw, g, now) {   // 책꽂이: 장작으로 짠 세 칸 선반, 실로 엮은 한지 책이 꽂힌 만큼, 위엔 한지 덧문 처마
  const books = Object.keys(st[5] || {}), n = books.length, w = u * 1.5, h = u * 2.1;
  groundShadow(g, x, y + u * 0.1, u * 1.3, u * 0.3);
  inked(g, "#9a6b3c", lw, (c) => rrect(c, x - w / 2, y - h, w, h, u * 0.08));
  g.fillStyle = "#5e3f22"; g.fillRect(x - w / 2 + u * 0.12, y - h + u * 0.15, w - u * 0.24, h - u * 0.3);
  g.strokeStyle = "#9a6b3c"; g.lineWidth = Math.max(2, u * 0.1);
  for (let k = 1; k < 3; k++) { const sy = y - h + h * k / 3; g.beginPath(); g.moveTo(x - w / 2 + u * 0.1, sy); g.lineTo(x + w / 2 - u * 0.1, sy); g.stroke(); }
  const per = 5;
  for (let i = 0; i < Math.min(n, 15); i++) {   // 책: 누르스름한 한지 등, 실 매듭
    const row = Math.floor(i / per), col = i % per, bx = x - w / 2 + u * 0.18 + col * u * 0.23, by = y - u * 0.18 - row * h / 3, bh = u * (0.42 + ((i * 7) % 3) * 0.05);
    g.fillStyle = i % 3 === 0 ? "#efe2c4" : i % 3 === 1 ? "#e6d3aa" : "#f4ead2"; g.fillRect(bx, by - bh, u * 0.19, bh);
    g.strokeStyle = THEME.ink; g.lineWidth = Math.max(1, lw * 0.5); g.strokeRect(bx, by - bh, u * 0.19, bh);
    g.strokeStyle = "#b0503a"; g.beginPath(); g.moveTo(bx, by - bh * 0.7); g.lineTo(bx + u * 0.19, by - bh * 0.7); g.stroke();
  }
  inked(g, "#7a5228", lw, (c) => { c.moveTo(x - w / 2 - u * 0.2, y - h + u * 0.05); c.lineTo(x, y - h - u * 0.35); c.lineTo(x + w / 2 + u * 0.2, y - h + u * 0.05); c.closePath(); });   // 처마
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 8) worldLabel(n ? `책꽂이 · 책 ${n}권` : "책꽂이 · 빈 칸", x, y - h - u * 0.7, u, "#f3ead8");
}
function drawJidong(st, x, y, u, lw, g, now) {   // 지동의: 돌 받침 위 볼록한 청동 항아리, 둘레의 용 머리가 구슬을 물고, 아래엔 입 벌린 두꺼비
  const q = S.wx && S.wx.quake, jig = q ? Math.sin(now / 40) * u * (q === 2 ? 0.08 : 0.03) : 0;
  groundShadow(g, x, y + u * 0.1, u * 1.3, u * 0.35);
  blob(g, x, y - u * 0.05, u * 1.0, u * 0.3, THEME.stone, lw, 0.2);   // 돌 받침
  for (let i = 0; i < 4; i++) {   // 두꺼비
    const a = Math.PI * (0.15 + i * 0.23), tx = x + Math.cos(a) * u * 0.95 - u * 0.5, ty = y + u * 0.08;
    blob(g, tx + u * 0.5 * (i - 1.5) * 0.15, ty, u * 0.14, u * 0.1, "#6f7f4a", lw * 0.6, 0);
  }
  g.save(); g.translate(x + jig, y - u * 1.1);
  inked(g, "#8c6a3a", lw, (c) => { c.moveTo(-u * 0.35, u * 0.85); c.quadraticCurveTo(-u * 0.95, u * 0.2, -u * 0.55, -u * 0.55); c.lineTo(u * 0.55, -u * 0.55); c.quadraticCurveTo(u * 0.95, u * 0.2, u * 0.35, u * 0.85); c.closePath(); });
  inked(g, "#9c7b46", lw * 0.8, (c) => c.ellipse(0, -u * 0.6, u * 0.6, u * 0.16, 0, 0, TAU));   // 뚜껑
  inked(g, "#7d5e30", lw * 0.6, (c) => c.arc(0, -u * 0.8, u * 0.12, 0, TAU));
  g.strokeStyle = "rgba(70,110,90,0.7)"; g.lineWidth = Math.max(1, u * 0.04); g.beginPath(); g.moveTo(-u * 0.75, -u * 0.05); g.quadraticCurveTo(0, u * 0.1, u * 0.75, -u * 0.05); g.stroke();   // 푸른 녹 띠
  for (const s of [-1, 0, 1]) {   // 용 머리와 구슬
    const hx = s * u * 0.62, hy = -u * 0.2 + Math.abs(s) * u * 0.05;
    blob(g, hx, hy, u * 0.13, u * 0.1, "#6e8a5c", lw * 0.5, 0);
    const drop = q === 2 && s === 0;
    g.fillStyle = "#e9d27a"; g.beginPath(); g.arc(hx, hy + u * 0.14 + (drop ? u * 0.5 : 0), u * 0.06, 0, TAU); g.fill();
  }
  g.restore();
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 8) worldLabel("지동의", x, y - u * 2.6, u, "#f3ead8");
}
function drawNeol(st, x, y, u, lw, g, now) {   // 널: 짚단 받침 위 긴 널빤지. 누가 뛰면(fx) 시소처럼 끄덕인다
  const fx = (S.fx || []).find((f) => f.kind === "neol" && Math.abs(f.x - st[2]) < 0.5 && Math.abs(f.y - st[3]) < 0.5 && now - f.t < 3000);
  const tilt = fx ? Math.sin((now - fx.t) / 160) * 0.22 : 0.12;
  groundShadow(g, x, y + u * 0.1, u * 1.9, u * 0.35);
  blob(g, x, y - u * 0.18, u * 0.42, u * 0.3, "#d9b66a", lw);   // 짚단 받침
  g.strokeStyle = "rgba(140,100,40,0.7)"; g.lineWidth = Math.max(1, u * 0.04); g.beginPath();
  for (let k = -2; k <= 2; k++) { g.moveTo(x + k * u * 0.12, y - u * 0.42); g.lineTo(x + k * u * 0.15, y + u * 0.05); }
  g.stroke();
  g.strokeStyle = "#7a5228"; g.lineWidth = Math.max(1.5, u * 0.07); g.beginPath(); g.ellipse(x, y - u * 0.2, u * 0.43, u * 0.1, 0, 0, Math.PI); g.stroke();   // 새끼줄
  g.save(); g.translate(x, y - u * 0.5); g.rotate(tilt);
  inked(g, "#c99a5e", lw, (c) => rrect(c, -u * 1.8, -u * 0.12, u * 3.6, u * 0.24, u * 0.06));
  g.strokeStyle = "rgba(120,80,40,0.55)"; g.lineWidth = Math.max(1, u * 0.03); g.beginPath(); g.moveTo(-u * 1.7, 0); g.lineTo(u * 1.7, 0); g.stroke();
  for (const e of [-1, 1]) blob(g, e * u * 1.55, -u * 0.02, u * 0.12, u * 0.08, "#b07a40", lw * 0.5);   // 발 디딤 자국
  g.restore();
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 7) worldLabel("널", x, y - u * 1.3, u, "#f3ead8");
}
function drawNaru(st, x, y, u, lw, g, now) {   // 나루터: 물 쪽으로 뻗은 널다리, 말뚝 넷, 밧줄에 매인 작은 나룻배가 출렁인다
  const d = st[2] > riverX(st[3]) ? -1 : 1, bob = Math.sin(now / 700 + st[0]) * u * 0.06;
  g.fillStyle = "rgba(40,30,20,0.25)"; g.beginPath(); g.ellipse(x + d * u * 0.9, y + u * 0.25, u * 1.9, u * 0.5, 0, 0, TAU); g.fill();
  for (const [px, py] of [[-0.2, -0.35], [-0.2, 0.35], [1.6, -0.35], [1.6, 0.35]]) inked(g, "#6b4a2a", lw * 0.6, (c) => rrect(c, x + d * px * u - u * 0.08, y + py * u - u * 0.5, u * 0.16, u * 0.75, u * 0.04));
  for (let i = 0; i < 6; i++) { const px = x + d * (i * 0.32 - 0.1) * u; inked(g, i % 2 ? "#b88a52" : "#c99a5e", lw * 0.5, (c) => rrect(c, Math.min(px, px + d * u * 0.3), y - u * 0.42, u * 0.3, u * 0.84, u * 0.05)); }
  const bx = x + d * u * 2.5, by = y + u * 0.15 + bob;   // 나룻배
  g.fillStyle = "rgba(220,235,245,0.35)"; g.beginPath(); g.ellipse(bx, by + u * 0.28, u * 1.0, u * 0.18, 0, 0, TAU); g.fill();
  inked(g, "#8a5a2e", lw * 0.8, (c) => { c.moveTo(bx - u * 0.95, by - u * 0.12); c.quadraticCurveTo(bx, by + u * 0.55, bx + u * 0.95, by - u * 0.12); c.lineTo(bx + u * 0.75, by - u * 0.2); c.lineTo(bx - u * 0.75, by - u * 0.2); c.closePath(); });
  g.strokeStyle = "#5a3a1a"; g.lineWidth = Math.max(1, lw * 0.4); g.beginPath(); g.moveTo(bx - u * 0.6, by - u * 0.05); g.lineTo(bx + u * 0.6, by - u * 0.05); g.stroke();
  g.strokeStyle = "#7a5228"; g.lineWidth = Math.max(2, u * 0.07); g.lineCap = "round"; g.beginPath(); g.moveTo(bx + d * u * 0.2, by - u * 0.15); g.lineTo(bx - d * u * 0.5, by - u * 0.9); g.stroke();   // 노
  g.strokeStyle = "#d8c49a"; g.lineWidth = Math.max(1, lw * 0.35); g.beginPath(); g.moveTo(x + d * u * 1.6, y - u * 0.55); g.quadraticCurveTo(x + d * u * 2.0, y - u * 0.2, bx - d * u * 0.8, by - u * 0.15); g.stroke();   // 배를 맨 밧줄
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 7) worldLabel("나루터", x, y - u * 1.2, u, "#f3ead8");
}

function drawCrowFlocks(toX, toY, u, now) {   // 까마귀 떼 (221장): 무덤·고기 위 하늘을 빙빙 도는 검은 새들. 호랑이가 곁에 있으면 더 빠르고 어지럽게
  const g = ctx, lw = lineW(u);
  for (const c of S.wx.crows) {
    const cx = toX(c[1]), cy = toY(c[2]) - u * 5.5, loud = c[3], n = loud ? 7 : 5, sp = loud ? 520 : 900;
    if (cx < -u * 8 || cy < -u * 8 || cx > W + u * 8 || cy > H + u * 12) continue;
    for (let i = 0; i < n; i++) {
      const a = now / sp + i * TAU / n + (c[0] % 7), r = u * (1.4 + (i % 3) * 0.45), bx = cx + Math.cos(a) * r, by = cy + Math.sin(a) * r * 0.45 + Math.sin(now / 300 + i) * u * 0.15;
      const flap = Math.sin(now / (loud ? 70 : 110) + i * 1.7), wy = u * 0.22 * flap, s = u * 0.32, dir = Math.sin(a) > 0 ? -1 : 1;
      g.fillStyle = "#1d1a22"; g.strokeStyle = "rgba(20,18,24,0.9)"; g.lineWidth = lw * 0.9;
      g.beginPath(); g.moveTo(bx - s, by - wy); g.quadraticCurveTo(bx - s * 0.4, by - s * 0.3 - wy * 0.3, bx, by); g.quadraticCurveTo(bx + s * 0.4, by - s * 0.3 - wy * 0.3, bx + s, by - wy); g.stroke();
      g.beginPath(); g.ellipse(bx, by + u * 0.02, u * 0.1, u * 0.06, 0, 0, TAU); g.fill();
      g.beginPath(); g.arc(bx + dir * u * 0.1, by - u * 0.02, u * 0.045, 0, TAU); g.fill();
    }
  }
}
function drawCrabs(toX, toY, sc, now) {   // 참게 (213장): 횃불 둘레 강가 쪽으로 옆걸음 치는 털 집게 참게
  const px = S.pos.x, py = S.pos.y, side = px > riverX(py) ? -1 : 1, catching = S.me.act && S.me.act[0] === "crab";
  const n = catching ? 4 : 2;
  for (let i = 0; i < n; i++) {
    const ph = (now / 1000 * (0.35 + i * 0.07) + i * 0.37) % 2, sway = ph < 1 ? ph : 2 - ph;
    const wx = px + side * (1.2 + i * 0.6) + (sway - 0.5) * 1.6 * (i % 2 ? 1 : -1), wy = py + (i - n / 2) * 0.9 + 0.6;
    const x = toX(wx), y = toY(wy), u = sc * 0.5, step = Math.sin(now / 90 + i * 2);
    ctx.save(); ctx.translate(x, y);
    ctx.fillStyle = "rgba(0,0,0,0.25)"; ctx.beginPath(); ctx.ellipse(0, u * 0.35, u * 0.6, u * 0.18, 0, 0, TAU); ctx.fill();
    ctx.strokeStyle = "#5a2e1c"; ctx.lineWidth = Math.max(1, u * 0.08); ctx.beginPath();
    for (const s of [-1, 1]) for (let k = 0; k < 3; k++) { const lx = s * u * 0.35, ly = u * (-0.05 + k * 0.12); ctx.moveTo(lx, ly); ctx.lineTo(s * u * (0.65 + 0.05 * k), ly + u * 0.12 + step * u * 0.05 * (k % 2 ? 1 : -1)); ctx.lineTo(s * u * (0.75 + 0.05 * k), ly + u * 0.3); }
    ctx.stroke();
    ctx.fillStyle = "#8a4a2a"; ctx.strokeStyle = "#3a1c10"; ctx.lineWidth = Math.max(1, u * 0.07);
    ctx.beginPath(); ctx.ellipse(0, 0, u * 0.45, u * 0.32, 0, 0, TAU); ctx.fill(); ctx.stroke();   // 등딱지
    ctx.fillStyle = "rgba(255,200,150,0.35)"; ctx.beginPath(); ctx.ellipse(-u * 0.1, -u * 0.1, u * 0.2, u * 0.09, -0.2, 0, TAU); ctx.fill();   // 불빛 반사
    for (const s of [-1, 1]) {   // 집게 + 털
      const cx = s * u * 0.5, cy = -u * 0.32 - (catching ? Math.abs(step) * u * 0.08 : 0);
      ctx.fillStyle = "#9a5030"; ctx.beginPath(); ctx.ellipse(cx, cy, u * 0.17, u * 0.13, s * 0.5, 0, TAU); ctx.fill(); ctx.stroke();
      ctx.fillStyle = "#4a3a2a"; ctx.beginPath(); ctx.ellipse(cx - s * u * 0.04, cy + u * 0.08, u * 0.12, u * 0.07, 0, 0, TAU); ctx.fill();   // 털 뭉치
    }
    ctx.fillStyle = "#1a0e08"; for (const s of [-1, 1]) { ctx.beginPath(); ctx.arc(s * u * 0.12, -u * 0.3, u * 0.05, 0, TAU); ctx.fill(); }   // 눈자루
    ctx.restore();
  }
}

function drawOwlEyes(toX, toY, u, now, darkness) {   // 부엉이 집 (206장): 밤엔 횃대에 앉은 부엉이 두 눈이 어둠 위로 노랗게
  const g = ctx; g.save(); g.globalCompositeOperation = "lighter";
  for (const st of S.structs) {
    if (st[1] !== "부엉이 집" || !(st[5] || {})["부엉이"]) continue;
    const bob = Math.sin(now / 900 + st[0]) * u * 0.02, ox = toX(st[2]) + u * 0.05, oy = toY(st[3]) - u * 3.05 + bob;
    if (!onScreen(ox, oy, u * 2) || (now / 1000 + st[0] * 0.37) % 5 < 0.15) continue;
    for (const s of [-1, 1]) { const x = ox + s * u * 0.1, gr = g.createRadialGradient(x, oy, 0, x, oy, u * 0.16); gr.addColorStop(0, `rgba(255,220,90,${0.9 * darkness})`); gr.addColorStop(0.4, `rgba(255,190,60,${0.35 * darkness})`); gr.addColorStop(1, "rgba(255,170,40,0)"); g.fillStyle = gr; g.beginPath(); g.arc(x, oy, u * 0.16, 0, TAU); g.fill(); }
  }
  g.restore();
}

function drawSojjeok(t, toX, toY, u, now, darkness) {   // 소쩍새 (224장): 봄밤 나무 위 작은 두 눈, 울음소리가 글씨로 떠오른다
  const g = ctx, ox = toX(t[0]) + u * 0.3, oy = toY(t[1]) - u * 3.4; if (!onScreen(ox, oy, u * 4)) return;
  g.save(); g.globalCompositeOperation = "lighter";
  if ((now / 1000 + t[0] * 0.13) % 6 > 0.2) for (const s of [-1, 1]) { const x = ox + s * u * 0.07, gr = g.createRadialGradient(x, oy, 0, x, oy, u * 0.11); gr.addColorStop(0, `rgba(255,200,80,${0.85 * darkness})`); gr.addColorStop(1, "rgba(255,170,40,0)"); g.fillStyle = gr; g.beginPath(); g.arc(x, oy, u * 0.11, 0, TAU); g.fill(); }
  g.restore();
  const ph = (now / 1000) % 4.2; if (ph > 2.4) return;
  const a = Math.min(1, ph * 3) * Math.min(1, (2.4 - ph) * 1.5), word = t[2] ? "솥적다 솥적다" : "소쩍… 소탱…";
  g.save(); g.globalAlpha = 0.85 * a; g.font = `${Math.max(11, u * 0.42)}px serif`; g.textAlign = "center"; g.fillStyle = "#f3e6c0"; g.fillText(word, ox, oy - u * 0.5 - ph * u * 0.35); g.restore();
}

function drawFireflies(ff, ps, toX, toY, u, now, darkness) {   // 반딧불이: 풀숲 위를 맴도는 연둣빛 점, 주머니 든 사람 곁엔 한지 초롱
  if (!ff) return;
  const g = ctx, glow = (x, y, r, a) => { const gr = g.createRadialGradient(x, y, 0, x, y, r); gr.addColorStop(0, `rgba(230,255,140,${a})`); gr.addColorStop(0.35, `rgba(190,240,90,${a * 0.45})`); gr.addColorStop(1, "rgba(160,220,60,0)"); g.fillStyle = gr; g.beginPath(); g.arc(x, y, r, 0, TAU); g.fill(); };
  const vis = Math.max(0.35, darkness || 0);
  g.save(); g.globalCompositeOperation = "lighter";
  for (const sw of (ff[0] || [])) {
    const cx = toX(sw[1]), cy = toY(sw[2]) - u * 0.9; if (!onScreen(cx, cy, u * 4)) continue;
    const n = sw[3] * 3;
    for (let i = 0; i < n; i++) {
      const ph = sw[0] * 7.3 + i * 2.39, t = now / 1000;
      const x = cx + Math.sin(t * (0.5 + (i % 3) * 0.17) + ph) * u * 1.6 + Math.cos(t * 0.31 + ph * 1.7) * u * 0.5;
      const y = cy + Math.cos(t * (0.4 + (i % 4) * 0.13) + ph * 0.7) * u * 0.8 - Math.abs(Math.sin(t * 0.7 + ph)) * u * 0.6;
      const blink = Math.max(0, Math.sin(t * (1.6 + (i % 5) * 0.35) + ph * 3));
      if (blink < 0.05) continue;
      glow(x, y, u * 0.45, 0.55 * blink * vis);
      g.fillStyle = `rgba(250,255,200,${0.9 * blink})`; g.beginPath(); g.arc(x, y, Math.max(1, u * 0.06), 0, TAU); g.fill();
    }
  }
  g.restore();
  for (const p of (ps || [])) {
    if (!(ff[1] || []).includes(p[0])) continue;
    const isMe = S.me && p[0] === S.me.id, x = toX(isMe ? S.pos.x : p[1]) + u * 0.45, y = toY(isMe ? S.pos.y : p[2]) - u * 0.75;
    if (!onScreen(x, y, u * 3)) continue;
    const fl = 0.85 + Math.sin(now / 260 + p[0]) * 0.1;
    g.save(); g.globalCompositeOperation = "lighter"; glow(x, y, u * 1.4, 0.5 * fl * vis); g.restore();
    g.save(); g.translate(x, y);   // 한지 주머니: 끈에 매단 둥근 초롱
    g.strokeStyle = "#5b4630"; g.lineWidth = Math.max(1, u * 0.04); g.beginPath(); g.moveTo(0, -u * 0.32); g.lineTo(-u * 0.05, -u * 0.55); g.stroke();
    g.fillStyle = `rgba(236,248,190,${0.75 + 0.2 * fl})`; g.strokeStyle = "#6d5a3c"; g.beginPath(); g.ellipse(0, 0, u * 0.2, u * 0.27, 0, 0, TAU); g.fill(); g.stroke();
    g.strokeStyle = "rgba(120,100,60,0.5)"; g.beginPath(); g.moveTo(-u * 0.2, 0); g.quadraticCurveTo(0, u * 0.06, u * 0.2, 0); g.stroke();
    for (let i = 0; i < 3; i++) { const a = now / 400 + i * 2.1 + p[0]; g.fillStyle = "rgba(200,255,90,0.95)"; g.beginPath(); g.arc(Math.cos(a) * u * 0.08, Math.sin(a * 1.3) * u * 0.12, Math.max(1, u * 0.035), 0, TAU); g.fill(); }
    g.restore();
  }
}

function drawGamaniStack(st, x, y, u) {   // 가마니: 창고 옆벽에 기대 쌓은 짚 자루 (깐 장수만큼)
  const n = Math.min(3, (st[5] || {})["가마니"] || 0); if (!n || !onScreen(x, y, u * 4)) return;
  const g = ctx, pos = [[1.5, 0.45], [2.15, 0.55], [1.82, -0.25]];
  for (let i = 0; i < n; i++) {
    const [dx, dy] = pos[i], cx = x + dx * u, cy = y + dy * u - u * 0.3, w = u * 0.36, h = u * 0.78;
    if (i < 2) groundShadow(g, cx, cy + h * 0.55, w * 1.1, u * 0.12, 0.6);
    inked(g, i === 2 ? "#cfae66" : "#d8b870", Math.max(1, u * 0.05), (c) => { c.moveTo(cx - w, cy - h * 0.4); c.quadraticCurveTo(cx, cy - h * 0.62, cx + w, cy - h * 0.4); c.quadraticCurveTo(cx + w * 1.12, cy + h * 0.1, cx + w * 0.9, cy + h * 0.55); c.quadraticCurveTo(cx, cy + h * 0.68, cx - w * 0.9, cy + h * 0.55); c.quadraticCurveTo(cx - w * 1.12, cy + h * 0.1, cx - w, cy - h * 0.4); c.closePath(); });
    g.strokeStyle = "rgba(140,105,50,0.55)"; g.lineWidth = Math.max(0.8, u * 0.025);
    for (let k = -1; k <= 1; k++) { g.beginPath(); g.moveTo(cx + k * w * 0.45, cy - h * 0.45); g.lineTo(cx + k * w * 0.48, cy + h * 0.58); g.stroke(); }
    for (let k = 0; k < 3; k++) { const yy = cy - h * 0.15 + k * h * 0.25; g.beginPath(); g.moveTo(cx - w * 0.9, yy); g.lineTo(cx + w * 0.9, yy); g.stroke(); }
    g.strokeStyle = "#7a5228"; g.lineWidth = Math.max(1, u * 0.04); g.beginPath(); g.moveTo(cx - w * 0.85, cy - h * 0.33); g.quadraticCurveTo(cx, cy - h * 0.22, cx + w * 0.85, cy - h * 0.33); g.stroke();
    g.strokeStyle = "#b8944e"; g.lineWidth = Math.max(1, u * 0.035); for (let k = -2; k <= 2; k++) { g.beginPath(); g.moveTo(cx + k * w * 0.18, cy - h * 0.48); g.lineTo(cx + k * w * 0.3, cy - h * 0.66); g.stroke(); }   // 묶은 아가리에 삐져나온 짚
  }
}

function drawFoxBody(g, u, now, sitting, step) {   // 여우 한 마리 (오른쪽을 본다): 붉은 몸, 흰 턱·꼬리 끝, 검은 발
  const lw = lineW(u) * 0.55;
  g.fillStyle = "rgba(0,0,0,0.22)"; g.beginPath(); g.ellipse(0, u * 0.04, u * 0.7, u * 0.15, 0, 0, TAU); g.fill();
  const sw = Math.sin(now / 260) * 0.15;
  inked(g, "#d9682a", lw, (c) => { c.moveTo(-0.5 * u, -0.42 * u); c.quadraticCurveTo(-1.05 * u, -0.6 * u + sw * u, -1.15 * u, -0.2 * u); c.quadraticCurveTo(-0.95 * u, -0.05 * u, -0.5 * u, -0.28 * u); c.closePath(); });   // 꼬리
  g.fillStyle = "#f6efe2"; g.beginPath(); g.ellipse(-1.08 * u, -0.22 * u, u * 0.1, u * 0.09, 0, 0, TAU); g.fill();
  if (sitting) inked(g, "#d9682a", lw, (c) => c.ellipse(-0.1 * u, -0.45 * u, u * 0.42, u * 0.38, -0.3, 0, TAU));
  else inked(g, "#d9682a", lw, (c) => c.ellipse(-0.05 * u, -0.45 * u, u * 0.55, u * 0.24, 0, 0, TAU));
  g.strokeStyle = "#3b2a22"; g.lineWidth = Math.max(1, u * 0.08); g.lineCap = "round"; g.beginPath();
  for (const lx of sitting ? [0.12, 0.25] : [-0.4, -0.25, 0.25, 0.4]) { g.moveTo(lx * u, -0.3 * u); g.lineTo(lx * u + (lx > 0 ? step : -step), 0); } g.stroke();
  inked(g, "#d9682a", lw, (c) => { c.moveTo(0.35 * u, -0.55 * u); c.quadraticCurveTo(0.5 * u, -0.85 * u, 0.7 * u, -0.78 * u); c.lineTo(0.98 * u, -0.6 * u); c.quadraticCurveTo(0.75 * u, -0.45 * u, 0.45 * u, -0.42 * u); c.closePath(); });   // 머리·주둥이
  g.fillStyle = "#f6efe2"; g.beginPath(); g.moveTo(0.55 * u, -0.5 * u); g.lineTo(0.95 * u, -0.6 * u); g.quadraticCurveTo(0.7 * u, -0.42 * u, 0.5 * u, -0.43 * u); g.fill();   // 흰 턱
  g.fillStyle = "#2c1d16"; g.beginPath(); g.arc(0.98 * u, -0.6 * u, u * 0.035, 0, TAU); g.fill();
  inked(g, "#c75a20", lw * 0.8, (c) => { c.moveTo(0.5 * u, -0.75 * u); c.lineTo(0.52 * u, -1.0 * u); c.lineTo(0.64 * u, -0.8 * u); c.closePath(); });   // 귀
  g.fillStyle = `rgba(255,214,90,${0.75 + 0.25 * Math.sin(now / 170)})`; g.beginPath(); g.arc(0.74 * u, -0.7 * u, u * 0.04, 0, TAU); g.fill();   // 번뜩이는 눈
}
function drawFoxRaid(fo, u, now, toX, toY) {   // 여우: 닭장(fo[1],fo[2])으로 풀숲에서 살금살금, 개가 짖으면 달아나고, 물면 알·닭을 물고 뛴다
  const left = fo[3], res = fo[4]; if (res === 3) return;   // 올무에 걸린 건 닭장 그림이 그린다
  const a = (fo[0] * 2.1) % TAU, back = res ? Math.max(0, -left) * (res === 2 ? 2.6 : 2.2) : 0;
  const d = Math.max(res ? 0.9 : 1.2, Math.min(18, left * 0.6 + 1.2)) + back;
  const x = toX(fo[1] + Math.cos(a) * d), y = toY(fo[2] + Math.sin(a) * d * 0.8); if (!onScreen(x, y, u * 3)) return;
  const face = (Math.cos(a) > 0) !== (back > 0) ? -1 : 1, step = Math.sin(now / (back ? 60 : 140)) * u * 0.06;
  const g = ctx; g.save(); g.translate(x, y); g.scale(face * 0.95, 0.95); drawFoxBody(g, u, now, false, step);
  if (res === 2 && back > 0) { inked(g, "#f3ecd8", lineW(u) * 0.4, (c) => c.ellipse(1.02 * u, -0.48 * u, u * 0.13, u * 0.1, 0.3, 0, TAU)); }   // 물고 가는 알
  g.restore();
}
function drawCoopSnare(st, x, y, u, now) {   // 닭장 개구멍 앞 올무(끈 고리와 말뚝), 걸린 여우는 앉아서 버둥
  const g = ctx, sx = x + u * 1.25, sy = y + u * 0.55; if (!onScreen(sx, sy, u * 3)) return;
  g.strokeStyle = "#5b4630"; g.lineWidth = Math.max(1.5, u * 0.07); g.lineCap = "round"; g.beginPath(); g.moveTo(sx + u * 0.45, sy + u * 0.05); g.lineTo(sx + u * 0.45, sy - u * 0.45); g.stroke();   // 말뚝
  g.strokeStyle = "#b08a4a"; g.lineWidth = Math.max(1, u * 0.045); g.beginPath(); g.moveTo(sx + u * 0.45, sy - u * 0.35); g.quadraticCurveTo(sx + u * 0.2, sy - u * 0.2, sx, sy - u * 0.12); g.stroke();
  if ((st[5] || {})["여우"]) { g.save(); g.translate(sx - u * 0.15, sy + u * 0.1); g.rotate(Math.sin(now / 150) * 0.06); g.scale(-0.85, 0.85); drawFoxBody(g, u, now, true, 0); g.restore(); }
  else { g.beginPath(); g.ellipse(sx, sy - u * 0.1, u * 0.2, u * 0.12, 0, 0, TAU); g.stroke(); }
}

function drawKkachi(pp, toX, toY, u, now, moving) {   // 까치: 검은 머리·등, 흰 배와 어깨, 푸른 윤기 긴 꽁지. 서 있으면 발치를 깡충, 걸으면 머리 위를 따라 난다
  const g = ctx, t = now / 1000, id = pp[0];
  let x, y, fly = moving;
  if (fly) { x = toX(pp[1]) + Math.cos(t * 1.3 + id) * u * 1.1; y = toY(pp[2]) - u * 2.6 + Math.sin(t * 2.6 + id) * u * 0.25; }
  else { const hop = Math.abs(Math.sin(t * 3 + id)) * u * 0.18, sx = Math.sin(t * 0.4 + id) * u * 0.6; x = toX(pp[1]) + u * 0.9 + sx; y = toY(pp[2]) + u * 0.35 - hop; }
  if (!onScreen(x, y, u * 3)) return;
  const face = fly ? (Math.sin(t * 1.3 + id) > 0 ? -1 : 1) : (Math.cos(t * 0.4 + id) > 0 ? 1 : -1), lw = Math.max(1, lineW(u) * 0.45);
  if (!fly) { g.fillStyle = "rgba(0,0,0,0.18)"; g.beginPath(); g.ellipse(toX(pp[1]) + u * 0.9 + Math.sin(t * 0.4 + id) * u * 0.6, toY(pp[2]) + u * 0.37, u * 0.22, u * 0.06, 0, 0, TAU); g.fill(); }
  g.save(); g.translate(x, y); g.scale(face * u * 0.8, u * 0.8);
  inked(g, "#2a3550", lw / (u * 0.8), (c) => { c.moveTo(-0.3, -0.35); c.lineTo(-1.15, -0.55); c.lineTo(-1.1, -0.38); c.lineTo(-0.3, -0.2); c.closePath(); });   // 꽁지
  inked(g, "#1d1f24", lw / (u * 0.8), (c) => c.ellipse(0, -0.35, 0.42, 0.24, -0.15, 0, TAU));   // 몸
  g.fillStyle = "#f4f2ea"; g.beginPath(); g.ellipse(0.05, -0.25, 0.26, 0.13, -0.15, 0, TAU); g.fill();   // 흰 배
  inked(g, "#1d1f24", lw / (u * 0.8), (c) => c.arc(0.38, -0.6, 0.17, 0, TAU));   // 머리
  g.fillStyle = "#3a3a3a"; g.beginPath(); g.moveTo(0.52, -0.62); g.lineTo(0.72, -0.57); g.lineTo(0.52, -0.54); g.fill();   // 부리
  g.fillStyle = "#fff"; g.beginPath(); g.arc(0.43, -0.64, 0.035, 0, TAU); g.fill();
  if (fly) { const flap = Math.sin(t * 14 + id) * 0.5; inked(g, "#1d1f24", lw / (u * 0.8), (c) => { c.moveTo(-0.1, -0.45); c.quadraticCurveTo(0.1, -0.9 - flap, 0.3, -0.45); c.closePath(); }); g.fillStyle = "#f4f2ea"; g.beginPath(); g.ellipse(0.1, -0.55 - flap * 0.5, 0.1, 0.05, 0, 0, TAU); g.fill(); }
  else { g.fillStyle = "#f4f2ea"; g.beginPath(); g.ellipse(-0.08, -0.42, 0.16, 0.07, -0.3, 0, TAU); g.fill(); g.strokeStyle = "#333"; g.lineWidth = 0.05; g.beginPath(); g.moveTo(0, -0.12); g.lineTo(-0.03, 0); g.moveTo(0.1, -0.12); g.lineTo(0.12, 0); g.stroke(); }   // 어깨 흰 깃, 다리
  g.restore();
}

function drawJinggeom(st, toX, toY, u, now, flood) {   // 징검다리: 강을 가로지르는 넓적한 디딤돌 줄, 돌 둘레에 물살 고리. 큰물엔 잠겨 물결만
  const g = ctx, rx = riverX(st[3]), rw = riverW(st[3]), n = Math.max(4, Math.round(rw / 1.6)), sub = flood >= (((S.balance || {})["jing.flood"]) ?? 0.8);
  if (!onScreen(toX(rx), toY(st[3]), rw * u)) return;
  for (let i = 0; i < n; i++) {
    const wx = rx - rw / 2 + (i + 0.5) * rw / n, wy = st[3] + Math.sin(i * 2.3 + st[0]) * 0.25, x = toX(wx), y = toY(wy), w = u * (0.55 + ((i * 37 + st[0]) % 5) * 0.04), h = w * 0.55;
    g.strokeStyle = `rgba(235,245,250,${0.55 + 0.25 * Math.sin(now / 300 + i)})`; g.lineWidth = Math.max(1, u * 0.05);
    g.beginPath(); g.ellipse(x - u * 0.1, y + h * 0.3, w * 1.25, h * 0.9, 0, Math.PI * 0.1, Math.PI * 1.1); g.stroke();   // 물살 고리
    if (sub) continue;
    g.fillStyle = "rgba(0,0,0,0.18)"; g.beginPath(); g.ellipse(x, y + h * 0.35, w, h * 0.6, 0, 0, TAU); g.fill();
    inked(g, i % 2 ? "#9c968a" : "#a8a294", lineW(u) * 0.55, (c) => c.ellipse(x, y, w, h, 0.1 * Math.sin(i), 0, TAU));
    g.fillStyle = "rgba(255,255,255,0.25)"; g.beginPath(); g.ellipse(x - w * 0.3, y - h * 0.3, w * 0.35, h * 0.25, -0.3, 0, TAU); g.fill();   // 젖은 윗면 빛
  }
}

// 147장 봄나물: 마른풀 밑동에 돋은 냉이 로제트(흰 꽃대)와 달래 줄기
function drawNamulSprouts(g, x, y, u, lw, id) {
  for (let k = 0; k < 2; k++) {
    const side = k ? 1 : -1, bx = x + side * u * (0.5 + hash(id, 40 + k) * 0.15), by = y + u * (0.04 + hash(id, 50 + k) * 0.06);
    groundShadow(g, bx, by + u * 0.02, u * 0.26, u * 0.07);
    for (let i = 0; i < 7; i++) {   // 냉이: 땅에 납작 붙은 톱니 잎
      const a = i / 7 * TAU + hash(id, 60 + i) * 0.4;
      g.save(); g.translate(bx, by); g.scale(1, 0.55); g.rotate(a);
      g.beginPath(); g.moveTo(0, 0);
      g.quadraticCurveTo(u * 0.1, -u * 0.09, u * 0.27, -u * 0.02); g.lineTo(u * 0.21, u * 0.01); g.lineTo(u * 0.25, u * 0.045); g.lineTo(u * 0.15, u * 0.04); g.quadraticCurveTo(u * 0.07, u * 0.06, 0, 0);
      g.fillStyle = i % 2 ? "#7dbb4f" : "#94cf63"; g.fill(); g.strokeStyle = "#3f6e2c"; g.lineWidth = lw * 0.35; g.stroke();
      g.restore();
    }
    g.strokeStyle = "#5f9a3e"; g.lineWidth = u * 0.03; g.lineCap = "round"; g.beginPath(); g.moveTo(bx, by); g.lineTo(bx + side * u * 0.03, by - u * 0.28); g.stroke();   // 꽃대
    for (let f = 0; f < 3; f++) { g.fillStyle = "#ffffff"; g.strokeStyle = "#8a9a7a"; g.lineWidth = lw * 0.25; g.beginPath(); g.arc(bx + side * u * 0.03 + (f - 1) * u * 0.045, by - u * (0.3 + (f % 2) * 0.04), u * 0.032, 0, TAU); g.fill(); g.stroke(); }
  }
  g.strokeStyle = "#4f8a36"; g.lineWidth = u * 0.03; g.lineCap = "round"; g.beginPath();   // 달래: 가는 줄기 몇 가닥
  for (let i = 0; i < 4; i++) { const sx = x + u * (0.16 + i * 0.045); g.moveTo(sx, y + u * 0.08); g.quadraticCurveTo(sx + u * 0.03, y - u * 0.12, sx + u * (0.05 + i * 0.025), y - u * (0.24 + (i % 2) * 0.06)); }
  g.stroke();
}

// 148장 제비와 박씨: 처마 밑 진흙 둥지와 드나드는 제비, 지붕을 타는 박 넝쿨과 하얀 박, 땅에 떨어진 새끼
function drawSwallow(g, x, y, u, flap, dir) {   // 제비 한 마리: 검푸른 등, 흰 배, 제비 꼬리
  g.save(); g.translate(x, y); g.scale(dir, 1);
  const L = Math.max(1, u * 0.035);
  g.fillStyle = "#1f2a44"; g.strokeStyle = "#101626"; g.lineWidth = L;
  g.beginPath(); g.moveTo(-u * 0.22, 0); g.lineTo(-u * 0.42, -u * 0.08); g.lineTo(-u * 0.3, u * 0.01); g.lineTo(-u * 0.44, u * 0.1); g.closePath(); g.fill(); g.stroke();   // 갈래 꼬리
  g.beginPath(); g.ellipse(0, 0, u * 0.24, u * 0.1, 0, 0, TAU); g.fill(); g.stroke();
  g.fillStyle = "#f4efe2"; g.beginPath(); g.ellipse(u * 0.03, u * 0.04, u * 0.15, u * 0.05, 0, 0, TAU); g.fill();
  g.fillStyle = "#b8452f"; g.beginPath(); g.arc(u * 0.2, u * 0.01, u * 0.04, 0, TAU); g.fill();   // 붉은 턱
  g.fillStyle = "#1f2a44"; g.beginPath(); g.moveTo(-u * 0.05, -u * 0.02); g.quadraticCurveTo(-u * 0.02, -u * (0.18 + 0.2 * flap), u * 0.12, -u * (0.3 * flap + 0.05)); g.lineTo(u * 0.08, -u * 0.02); g.closePath(); g.fill(); g.stroke();   // 날개
  g.fillStyle = "#fff"; g.beginPath(); g.arc(u * 0.16, -u * 0.03, u * 0.02, 0, TAU); g.fill();
  g.restore();
}
function drawToad(st, x, y, u, now) {   // 두꺼비 (209장): 문턱에 웅크린 우둘투둘한 두꺼비. 업두꺼비는 해 질 녘·밤에만 마루 밑에서 고개를 내민다
  if (!onScreen(x, y, 160)) return;
  const fi = st[5] || {}, visit = fi["두꺼비"], dark = (S.snaps[S.snaps.length - 1] || {}).dark || 0;
  if (!visit && dark < 0.25) return;
  const g = ctx, lw = lineW(u), big = st[1] !== "움막" && st[1] !== "풀 천막", k = visit ? 1.45 : 1;
  const tx = x - u * (big ? 0.35 : 0.2), ty = y + u * (visit ? 0.75 : 0.25), breathe = 1 + Math.sin(now / 700 + st[0]) * 0.04, blink = (now / 1000 + st[0] * 0.3) % 4 < 0.12;
  if (visit) groundShadow(g, tx, ty + u * 0.05, u * 0.42 * k, u * 0.12);
  inked(g, "#8a7a4a", lw * 0.8, (c) => { c.ellipse(tx, ty - u * 0.2 * k, u * 0.42 * k, u * 0.28 * k * breathe, 0, Math.PI, 0); c.quadraticCurveTo(tx + u * 0.4 * k, ty, tx, ty + u * 0.02); c.quadraticCurveTo(tx - u * 0.4 * k, ty, tx - u * 0.42 * k, ty - u * 0.2 * k); });
  g.fillStyle = "#6e6236"; for (let i = 0; i < 9; i++) { g.beginPath(); g.arc(tx + (hash(st[0], 200 + i) - 0.5) * u * 0.6 * k, ty - u * (0.1 + hash(st[0], 220 + i) * 0.3) * k, u * 0.035 * k, 0, TAU); g.fill(); }   // 우둘투둘
  g.fillStyle = "#d8c88a"; g.beginPath(); g.ellipse(tx, ty - u * 0.06 * k, u * 0.22 * k, u * 0.07 * k, 0, 0, TAU); g.fill();   // 턱 밑
  for (const s of [-1, 1]) { inked(g, "#a8964e", lw * 0.6, (c) => c.arc(tx + s * u * 0.2 * k, ty - u * 0.42 * k, u * 0.09 * k, 0, TAU));
    g.fillStyle = "#e8b830"; g.beginPath(); g.arc(tx + s * u * 0.2 * k, ty - u * 0.43 * k, u * 0.055 * k, 0, TAU); g.fill();
    g.fillStyle = "#1a120a"; if (blink) g.fillRect(tx + s * u * 0.2 * k - u * 0.06 * k, ty - u * 0.44 * k, u * 0.12 * k, u * 0.02); else g.fillRect(tx + s * u * 0.2 * k - u * 0.04 * k, ty - u * 0.445 * k, u * 0.08 * k, u * 0.025 * k); }
  if (visit) { g.strokeStyle = "#6e6236"; g.lineWidth = lw * 0.9; g.lineCap = "round"; g.beginPath(); for (const s of [-1, 1]) { g.moveTo(tx + s * u * 0.3, ty - u * 0.08); g.lineTo(tx + s * u * 0.42, ty + u * 0.04); } g.stroke(); }
  if (S.pos && visit && dist(st[2], st[3], S.pos.x, S.pos.y) < 7) worldLabel("두꺼비", tx, ty - u * 1.0, u, "#f3ead8");
}

function drawJebiNest(st, x, y, u, now) {
  if (!onScreen(x, y, 160)) return;
  const g = ctx, big = st[1] !== "움막" && st[1] !== "풀 천막", nx = x + u * (big ? 1.55 : 1.05), ny = y - u * (big ? 2.55 : 2.2);
  g.save();
  g.beginPath(); g.moveTo(nx - u * 0.32, ny - u * 0.05); g.quadraticCurveTo(nx - u * 0.3, ny + u * 0.3, nx, ny + u * 0.32); g.quadraticCurveTo(nx + u * 0.3, ny + u * 0.3, nx + u * 0.32, ny - u * 0.05); g.closePath();
  g.fillStyle = "#9a7650"; g.fill(); g.strokeStyle = THEME.ink; g.lineWidth = Math.max(1, u * 0.04); g.stroke();
  g.fillStyle = "#7a5a3a"; for (let i = 0; i < 7; i++) { g.beginPath(); g.arc(nx + Math.sin(i * 2.1) * u * 0.2, ny + u * (0.05 + (i % 3) * 0.08), u * 0.035, 0, TAU); g.fill(); }
  const day = (S.snaps[S.snaps.length - 1] || {}).dark < 0.5;
  for (let i = 0; i < 2; i++) { g.fillStyle = "#f2d24a"; g.beginPath(); g.moveTo(nx - u * 0.1 + i * u * 0.18, ny - u * 0.06); g.lineTo(nx - u * 0.04 + i * u * 0.18, ny - u * 0.18 - Math.abs(Math.sin(now / 200 + i)) * u * 0.06); g.lineTo(nx + i * u * 0.18, ny - u * 0.06); g.closePath(); g.fill(); }   // 입 벌린 새끼들
  if (day) {   // 어미 제비: 처마 곁을 크게 돌며 드나든다
    const t = now / 1400 + st[0], fx = nx + Math.cos(t) * u * 2.2, fy = ny - u * 0.8 + Math.sin(t * 2) * u * 0.5;
    drawSwallow(g, fx, fy, u * 1.35, Math.abs(Math.sin(now / 90)), -Math.sin(t) >= 0 ? 1 : -1);
  }
  g.restore();
}
function drawGourdVine(st, x, y, u, now) {
  if (!onScreen(x, y, 160)) return;
  const g = ctx, fd = st[5] || {}, big = st[1] !== "움막" && st[1] !== "풀 천막", grow = Math.min(1, (fd["박넝쿨"] || 0) / ((S.balance || {})["jebi.grow"] ?? 3) + 0.25), ripe = fd["박"] || 0;
  const bx = x - u * (big ? 1.7 : 1.2), by = y + u * 0.1, px = x - u * 0.25, py = y - u * (big ? 4.6 : 4.1);
  const tx = bx + (px - bx) * (ripe ? 1 : grow), ty = by + (py - by) * (ripe ? 1 : grow);
  g.save(); g.lineCap = "round";
  g.strokeStyle = "#3f6e2c"; g.lineWidth = Math.max(1.5, u * 0.07); g.beginPath(); g.moveTo(bx, by);
  const cx = bx - u * 0.3, cy = (by + ty) / 2; g.quadraticCurveTo(cx, cy, tx, ty); g.stroke();
  for (let i = 1; i <= 6; i++) {   // 넓은 박잎
    const k = i / 6.5; if (k > (ripe ? 1 : grow)) break;
    const lx = (1 - k) * (1 - k) * bx + 2 * (1 - k) * k * cx + k * k * tx, ly = (1 - k) * (1 - k) * by + 2 * (1 - k) * k * cy + k * k * ty;
    blob(g, lx + (i % 2 ? u * 0.18 : -u * 0.18), ly, u * 0.2, u * 0.16, i % 2 ? "#6fae46" : "#5f9a3e", Math.max(1, u * 0.03));
  }
  if (!ripe && grow > 0.7) { g.fillStyle = "#fffdf2"; g.beginPath(); g.arc(tx + u * 0.1, ty + u * 0.15, u * 0.09, 0, TAU); g.fill(); }   // 박꽃
  for (let i = 0; i < Math.min(3, ripe); i++) {   // 지붕 위 하얀 박
    const gx = px + (i - (ripe - 1) / 2) * u * 1.15 + u * 0.3, gy = py + u * (0.55 + (i % 2) * 0.25);
    groundShadow(g, gx, gy + u * 0.42, u * 0.52, u * 0.13);
    blob(g, gx, gy, u * 0.54, u * 0.45, "#f6f1dc", Math.max(1.2, u * 0.05));
    g.fillStyle = "rgba(190,180,140,0.3)"; g.beginPath(); g.ellipse(gx + u * 0.15, gy + u * 0.15, u * 0.3, u * 0.24, 0, 0, TAU); g.fill();
    g.fillStyle = "rgba(255,255,255,0.85)"; g.beginPath(); g.ellipse(gx - u * 0.18, gy - u * 0.18, u * 0.15, u * 0.08, -0.5, 0, TAU); g.fill();
    g.strokeStyle = "#3f6e2c"; g.lineWidth = Math.max(1, u * 0.05); g.beginPath(); g.moveTo(gx, gy - u * 0.42); g.lineTo(gx + u * 0.07, gy - u * 0.58); g.stroke();
  }
  g.restore();
}
function drawJebiChick(c, toX, toY, uu, now) {
  const x = toX(c[1]), y = toY(c[2]), g = ctx, u = uu * 1.6;
  if (!onScreen(x, y, 60)) return;
  const sh = Math.sin(now / 120) * u * 0.02;
  g.save();
  groundShadow(g, x, y + u * 0.05, u * 0.22, u * 0.06);
  blob(g, x + sh, y - u * 0.14, u * 0.2, u * 0.16, "#7d8596", Math.max(1, u * 0.035));
  g.fillStyle = "#e9e4d6"; g.beginPath(); g.ellipse(x + sh + u * 0.04, y - u * 0.1, u * 0.11, u * 0.07, 0, 0, TAU); g.fill();
  g.fillStyle = "#f2c94c"; g.beginPath(); g.moveTo(x + sh + u * 0.16, y - u * 0.2); g.lineTo(x + sh + u * 0.3, y - u * 0.16); g.lineTo(x + sh + u * 0.16, y - u * 0.12); g.closePath(); g.fill();
  g.fillStyle = "#111"; g.beginPath(); g.arc(x + sh + u * 0.1, y - u * 0.2, u * 0.025, 0, TAU); g.fill();
  g.strokeStyle = "#c0392b"; g.lineWidth = Math.max(1, u * 0.035); g.beginPath(); g.moveTo(x - u * 0.06, y - u * 0.02); g.lineTo(x - u * 0.12, y + u * 0.04); g.stroke();   // 다친 다리
  g.fillStyle = "rgba(255,255,255,0.9)"; g.font = `bold ${Math.round(u * 0.28)}px sans-serif`; g.fillText("짹", x + u * 0.25, y - u * 0.45 - Math.abs(Math.sin(now / 300)) * u * 0.1);
  g.restore();
}

// 149장 장마: 땅 곳곳에 고인 흙탕 웅덩이, 빗방울이 떨어져 동심원이 번진다
function drawPuddles(left, top, vw, vh, toX, toY, u, now) {
  const g = ctx, cell = 6, x0 = Math.floor(left / cell) - 1, y0 = Math.floor(top / cell) - 1, x1 = Math.floor((left + vw) / cell) + 1, y1 = Math.floor((top + vh) / cell) + 1;
  g.save();
  for (let i = x0; i <= x1; i++) for (let j = y0; j <= y1; j++) {
    if (hash(i * 3 + 11, j * 5 + 7) < 0.42) continue;
    const wx = (i + hash(i, j * 2 + 1)) * cell, wy = (j + hash(i * 2 + 3, j)) * cell;
    if (Math.abs(wx - riverX(wy)) < riverW(wy) / 2 + 3) continue;
    const x = toX(wx), y = toY(wy), rx = u * (0.6 + hash(i + 5, j + 9) * 0.9), ry = rx * 0.38;
    g.fillStyle = "rgba(92,74,52,0.35)"; g.beginPath(); g.ellipse(x, y + ry * 0.15, rx * 1.12, ry * 1.25, 0, 0, TAU); g.fill();   // 젖은 흙 테두리
    g.fillStyle = "rgba(120,150,170,0.55)"; g.beginPath(); g.ellipse(x, y, rx, ry, 0, 0, TAU); g.fill();
    g.fillStyle = "rgba(220,235,245,0.4)"; g.beginPath(); g.ellipse(x - rx * 0.35, y - ry * 0.3, rx * 0.35, ry * 0.18, 0, 0, TAU); g.fill();   // 하늘빛
    g.strokeStyle = "rgba(235,245,255,0.7)"; g.lineWidth = Math.max(1, u * 0.03);
    for (let k = 0; k < 2; k++) {   // 빗방울 동심원
      const ph = ((now / 900 + hash(i * 7 + k, j * 3)) % 1), cx = x + (hash(i + k, j) - 0.5) * rx, cy = y + (hash(i, j + k) - 0.5) * ry;
      g.globalAlpha = 1 - ph; g.beginPath(); g.ellipse(cx, cy, rx * 0.4 * ph + 1, ry * 0.4 * ph + 0.5, 0, 0, TAU); g.stroke();
    }
    g.globalAlpha = 1;
  }
  g.restore();
}

// 226장 진창: 비 온 뒤 땅 곳곳이 질척한 흙탕, 발자국이 패어 있다
function drawMud(left, top, vw, vh, toX, toY, u) {
  const g = ctx, cell = 7, x0 = Math.floor(left / cell) - 1, y0 = Math.floor(top / cell) - 1, x1 = Math.floor((left + vw) / cell) + 1, y1 = Math.floor((top + vh) / cell) + 1;
  g.save();
  for (let i = x0; i <= x1; i++) for (let j = y0; j <= y1; j++) {
    if (hash(i * 5 + 3, j * 7 + 1) < 0.55) continue;
    const wx = (i + hash(i, j * 3 + 2)) * cell, wy = (j + hash(i * 3 + 1, j)) * cell;
    if (Math.abs(wx - riverX(wy)) < riverW(wy) / 2 + 2) continue;
    const x = toX(wx), y = toY(wy), rx = u * (0.7 + hash(i + 2, j + 4) * 1.1), ry = rx * 0.4;
    g.fillStyle = "rgba(88,62,38,0.55)"; g.beginPath(); g.ellipse(x, y, rx, ry, hash(i, j) - 0.5, 0, TAU); g.fill();
    g.fillStyle = "rgba(70,50,30,0.35)"; for (let k = 0; k < 3; k++) { const fx = x + (hash(i + k, j * 2) - 0.5) * rx * 1.2, fy = y + (hash(i * 2, j + k) - 0.5) * ry; g.beginPath(); g.ellipse(fx, fy, u * 0.07, u * 0.11, 0.3, 0, TAU); g.fill(); }
    g.fillStyle = "rgba(200,190,170,0.25)"; g.beginPath(); g.ellipse(x - rx * 0.3, y - ry * 0.25, rx * 0.3, ry * 0.15, 0, 0, TAU); g.fill();
  }
  g.restore();
}

// 150장 다람쥐: 도토리 자리 곁을 쪼르르 오가는 다람쥐 (볼이 불룩), 봐 둔 굴은 낙엽 둔덕과 발자국
function drawSquirrel(d, toX, toY, u, now) {
  const t = now / 1000 + d[0] * 1.7, cyc = t % 6, g = ctx; u *= 1.7;
  let ox = 0, oy = 0, hop = 0, dir = 1;
  if (cyc < 2) { ox = cyc * 1.2; hop = Math.abs(Math.sin(cyc * 9)) * 0.25; dir = 1; }
  else if (cyc < 3) { ox = 2.4; }
  else if (cyc < 5) { ox = 2.4 - (cyc - 3) * 1.2; hop = Math.abs(Math.sin(cyc * 9)) * 0.25; dir = -1; }
  const x = toX(d[1] + 0.9 + ox), y = toY(d[2] + 0.6 + oy);
  if (!onScreen(x, y, 60)) return;
  const s = u * 0.55, L = Math.max(1, u * 0.035), up = hop * u;
  g.save(); g.translate(x, y); groundShadow(g, 0, 0, s * 0.4, s * 0.12); g.translate(0, -up); g.scale(dir, 1);
  g.lineWidth = L; g.strokeStyle = THEME.ink;
  g.fillStyle = "#b0662e"; g.beginPath(); g.moveTo(-s * 0.25, -s * 0.2); g.bezierCurveTo(-s * 0.9, -s * 0.3, -s * 0.85, -s * 1.15, -s * 0.35, -s * 1.0); g.bezierCurveTo(-s * 0.6, -s * 0.75, -s * 0.5, -s * 0.4, -s * 0.15, -s * 0.35); g.closePath(); g.fill(); g.stroke();   // 꼬리
  g.fillStyle = "#c17a3a"; g.beginPath(); g.ellipse(0, -s * 0.28, s * 0.3, s * 0.24, -0.3, 0, TAU); g.fill(); g.stroke();   // 몸
  g.strokeStyle = "#5a3418"; g.lineWidth = s * 0.05; g.beginPath(); g.moveTo(-s * 0.2, -s * 0.38); g.lineTo(s * 0.12, -s * 0.46); g.stroke(); g.strokeStyle = "#f1dfb8"; g.beginPath(); g.moveTo(-s * 0.2, -s * 0.3); g.lineTo(s * 0.12, -s * 0.38); g.stroke();   // 줄무늬
  g.lineWidth = L; g.strokeStyle = THEME.ink; g.fillStyle = "#c17a3a"; g.beginPath(); g.arc(s * 0.3, -s * 0.5, s * 0.17, 0, TAU); g.fill(); g.stroke();   // 머리
  g.fillStyle = "#e9cfa0"; g.beginPath(); g.arc(s * 0.38, -s * 0.44, s * 0.1, 0, TAU); g.fill();   // 불룩한 볼
  g.fillStyle = "#c17a3a"; g.beginPath(); g.moveTo(s * 0.2, -s * 0.62); g.lineTo(s * 0.24, -s * 0.78); g.lineTo(s * 0.3, -s * 0.64); g.closePath(); g.fill(); g.stroke();   // 귀
  g.fillStyle = "#111"; g.beginPath(); g.arc(s * 0.36, -s * 0.54, s * 0.03, 0, TAU); g.fill();
  if (cyc >= 2 && cyc < 3) { g.fillStyle = "#8a5a2e"; g.beginPath(); g.ellipse(s * 0.5, -s * 0.38, s * 0.07, s * 0.09, 0, 0, TAU); g.fill(); g.stroke(); }   // 앞발에 든 도토리
  g.restore();
}
function drawDaramCache(c, x, y, u, now) {
  if (!onScreen(x, y, 60)) return;
  u *= 1.6; const g = ctx, L = Math.max(1, u * 0.03);
  g.save();
  blob(g, x, y, u * 0.38, u * 0.14, "#8a6a3e", L);   // 파헤친 흙 둔덕
  for (const [dx, dy, col, a] of [[-0.15, -0.06, "#d08a2e", 0.4], [0.12, -0.08, "#b5532a", -0.6], [0.02, 0.02, "#e2b04a", 1.2]]) { g.save(); g.translate(x + dx * u, y + dy * u); g.rotate(a); g.fillStyle = col; g.beginPath(); g.ellipse(0, 0, u * 0.12, u * 0.06, 0, 0, TAU); g.fill(); g.restore(); }   // 낙엽
  g.fillStyle = "rgba(70,45,25,0.55)"; for (let i = 0; i < 3; i++) { const px = x + u * (0.45 + i * 0.22), py = y + u * (0.05 - i * 0.04); for (const k of [-1, 1]) { g.beginPath(); g.arc(px, py + k * u * 0.04, u * 0.025, 0, TAU); g.fill(); } }   // 발자국
  const b = Math.abs(Math.sin(now / 500)) * u * 0.08; g.fillStyle = "#fff3c4"; g.strokeStyle = THEME.ink; g.lineWidth = L; g.beginPath(); g.ellipse(x, y - u * 0.45 - b, u * 0.09, u * 0.11, 0, 0, TAU); g.fill(); g.stroke();   // 도토리 표시
  g.fillStyle = "#8a5a2e"; g.beginPath(); g.ellipse(x, y - u * 0.53 - b, u * 0.1, u * 0.045, 0, 0, TAU); g.fill();
  g.restore();
}

// 152장 빙판: 눈 덮인 땅 위로 푸르스름한 얼음막, 반들거리는 빛 줄기와 반짝임
function drawFrost(left, top, vw, vh, toX, toY, u, now) {   // 서리 (196장): 땅이 희끗희끗, 풀잎 끝에 서리꽃이 반짝
  const g = ctx, cell = 2.2, x0 = Math.floor(left / cell) - 1, y0 = Math.floor(top / cell) - 1, x1 = Math.floor((left + vw) / cell) + 1, y1 = Math.floor((top + vh) / cell) + 1;
  g.save();
  g.fillStyle = "rgba(226,236,248,0.42)"; g.fillRect(0, 0, g.canvas.width, g.canvas.height);
  for (let i = x0; i <= x1; i++) for (let j = y0; j <= y1; j++) {
    const h = hash(i * 13 + 1, j * 5 + 9); if (h < 0.3) continue;
    const x = toX((i + hash(i, j + 7)) * cell), y = toY((j + hash(i + 3, j)) * cell), r = u * (0.08 + h * 0.12);
    g.strokeStyle = "rgba(255,255,255,0.75)"; g.lineWidth = Math.max(1, u * 0.03); g.lineCap = "round"; g.beginPath();
    for (let k = 0; k < 3; k++) { const a = k * Math.PI / 3 + h; g.moveTo(x - Math.cos(a) * r, y - Math.sin(a) * r * 0.5); g.lineTo(x + Math.cos(a) * r, y + Math.sin(a) * r * 0.5); }   // 작은 서리꽃 (눈송이 모양)
    g.stroke();
    const tw = Math.sin(now / 350 + i * 1.7 + j * 2.3); if (tw > 0.85) { g.fillStyle = "#fff"; g.beginPath(); g.arc(x, y, u * 0.05, 0, TAU); g.fill(); }
  }
  g.restore();
}

// 415장 연탄재: 언 길에 부숴 뿌린 잿빛 부스러기 (자리마다 같은 무늬)
function drawYtnGrit(wx, wy, x, y, sc) {
  const r = ((S.balance || {})["ytn.grit_r"] ?? 6) * 0.8, k = Math.round(wx * 7 + wy * 13);
  ctx.save();
  for (let i = 0; i < 110; i++) {
    const a = hash(k, i) * Math.PI * 2, d = Math.sqrt(hash(k, i + 100)) * r, s = (0.1 + hash(k, i + 200) * 0.18) * sc;
    ctx.fillStyle = i % 5 === 0 ? "rgba(70,62,56,0.55)" : "rgba(190,182,170,0.75)";
    ctx.beginPath(); ctx.ellipse(x + Math.cos(a) * d * sc, y + Math.sin(a) * d * sc * 0.6, s, s * 0.7, a, 0, Math.PI * 2); ctx.fill();
  }
  ctx.restore();
}
function drawIceSheen(left, top, vw, vh, toX, toY, u, now) {
  const g = ctx, cell = 5, x0 = Math.floor(left / cell) - 1, y0 = Math.floor(top / cell) - 1, x1 = Math.floor((left + vw) / cell) + 1, y1 = Math.floor((top + vh) / cell) + 1;
  g.save();
  g.fillStyle = "rgba(170,210,235,0.18)"; g.fillRect(0, 0, g.canvas.width, g.canvas.height);
  for (let i = x0; i <= x1; i++) for (let j = y0; j <= y1; j++) {
    const h = hash(i * 7 + 3, j * 11 + 5); if (h < 0.5) continue;
    const x = toX((i + hash(i, j + 2)) * cell), y = toY((j + hash(i + 4, j)) * cell), rx = u * (0.9 + h * 1.6), ry = rx * 0.32;
    g.fillStyle = "rgba(205,232,250,0.5)"; g.strokeStyle = "rgba(120,170,205,0.55)"; g.lineWidth = Math.max(1, u * 0.025);
    g.beginPath(); g.ellipse(x, y, rx, ry, -0.12, 0, TAU); g.fill(); g.stroke();
    g.strokeStyle = "rgba(255,255,255,0.85)"; g.lineWidth = Math.max(1, u * 0.04); g.lineCap = "round";   // 반들한 빛 줄기
    g.beginPath(); g.moveTo(x - rx * 0.55, y - ry * 0.1); g.lineTo(x - rx * 0.1, y - ry * 0.45); g.moveTo(x - rx * 0.05, y - ry * 0.05); g.lineTo(x + rx * 0.2, y - ry * 0.3); g.stroke();
    const tw = Math.sin(now / 300 + i * 1.3 + j * 2.1); if (tw > 0.7) { const s = u * 0.12 * (tw - 0.7) / 0.3; g.fillStyle = "#fff"; g.beginPath(); g.moveTo(x + rx * 0.4, y - ry - s); g.lineTo(x + rx * 0.4 + s * 0.3, y - ry); g.lineTo(x + rx * 0.4, y - ry + s); g.lineTo(x + rx * 0.4 - s * 0.3, y - ry); g.closePath(); g.fill(); }   // 반짝
  }
  g.restore();
}

// 153장 무지개: 비 갠 하늘에 일곱 빛깔 띠. 한쪽 끝이 땅에 닿은 자리엔 빛이 고이고 반짝인다
function drawRainbow(rb, toX, toY, u, now) {
  const g = ctx, fx = toX(rb[0]), fy = toY(rb[1]), R = u * 34, tilt = rb[3] || 0;
  const cx = fx + R * Math.cos(tilt), cy = fy + R * Math.sin(tilt) * 0.3;
  const cols = ["#e8473c", "#f08a2e", "#f4d03f", "#5dbb4a", "#3d8fd6", "#3b4fb0", "#8a4fb8"];
  g.save(); g.globalAlpha = 0.42; g.lineCap = "butt";
  for (let i = 0; i < cols.length; i++) {
    g.strokeStyle = cols[i]; g.lineWidth = u * 0.75;
    g.beginPath(); g.ellipse(cx, cy, R - i * u * 0.72, (R - i * u * 0.72) * 0.85, 0, Math.PI, TAU); g.stroke();
  }
  g.globalAlpha = 1;
  const gl = g.createRadialGradient(fx, fy, 0, fx, fy, u * 2.4); gl.addColorStop(0, "rgba(255,250,210,0.85)"); gl.addColorStop(1, "rgba(255,250,210,0)");   // 땅에 닿은 끝
  g.fillStyle = gl; g.beginPath(); g.ellipse(fx, fy, u * 2.4, u * 1.1, 0, 0, TAU); g.fill();
  for (let i = 0; i < 6; i++) { const a = now / 600 + i * 1.05, r = u * (0.6 + (i % 3) * 0.35), sx = fx + Math.cos(a) * r, sy = fy - u * 0.3 + Math.sin(a) * r * 0.4, s = u * 0.14 * (0.6 + 0.4 * Math.sin(now / 200 + i));
    g.fillStyle = cols[i % 7]; g.beginPath(); g.moveTo(sx, sy - s); g.lineTo(sx + s * 0.35, sy); g.lineTo(sx, sy + s); g.lineTo(sx - s * 0.35, sy); g.closePath(); g.fill(); }
  g.restore();
}

function drawJegi(pp, toX, toY, u, now) {   // 제기차기: 발등 위로 오르내리는 한지 제기 (술이 팔랑), 차는 발이 살짝 들린다
  const g = ctx, t = now / 1000 + pp[0] * 0.7, x0 = toX(pp[1]) + u * 0.4, y0 = toY(pp[2]);
  if (!onScreen(x0, y0, u * 4)) return;
  const ph = (t * 1.6) % 1, h = Math.sin(ph * Math.PI);   // 한 번 차 올렸다 떨어지는 동안
  const side = Math.floor(t * 1.6) % 2 ? 1 : -1, x = x0 + side * u * 0.18 + Math.sin(t * 2.3) * u * 0.06, y = y0 - u * 0.25 - h * u * 2.6;
  const lw = Math.max(1, lineW(u) * 0.45);
  if (ph < 0.18) {   // 발끝이 제기를 툭 친다
    g.strokeStyle = "rgba(255,255,255,0.75)"; g.lineWidth = lw; g.beginPath(); g.arc(x0 + side * u * 0.18, y0 - u * 0.2, u * (0.2 + ph * 1.5), Math.PI * 1.1, Math.PI * 1.9); g.stroke();
  }
  g.fillStyle = `rgba(0,0,0,${0.16 * (1 - h * 0.6)})`; g.beginPath(); g.ellipse(x0 + side * u * 0.18, y0 + u * 0.32, u * 0.16 * (1 - h * 0.4), u * 0.05, 0, 0, TAU); g.fill();
  g.save(); g.translate(x, y); g.rotate(Math.sin(t * 5) * 0.25);
  const cols = ["#d8463a", "#f2c84b", "#3f7fc9", "#f4efe2", "#4ea25a"], flut = (ph < 0.5 ? 1 : -0.6);
  g.lineCap = "round";
  for (let i = 0; i < 7; i++) {   // 술: 오를 땐 아래로 늘어지고 떨어질 땐 위로 퍼진다
    const a = (i - 3) * 0.22, len = u * 0.42;
    g.strokeStyle = cols[i % cols.length]; g.lineWidth = Math.max(1, u * 0.06);
    g.beginPath(); g.moveTo(0, 0); g.quadraticCurveTo(Math.sin(a) * len * 0.6 + Math.sin(t * 9 + i) * u * 0.03, -flut * len * 0.5, Math.sin(a) * len, -flut * len * Math.cos(a)); g.stroke();
  }
  inked(g, "#f4efe2", lw, (c) => c.ellipse(0, u * 0.03, u * 0.13, u * 0.07, 0, 0, TAU));   // 한지로 싼 조가비
  g.restore();
}

function drawHwabun(st, x, y, u, now) {   // 문가 화분 (451장): 자람만큼 줄기가 오르고, 꽃이 피면 분홍 꽃송이. 목마르면 잎이 처진다
  if (!onScreen(x, y, 140)) return;
  const g = ctx, inv = st[5] || {}, big = st[1] !== "움막" && st[1] !== "풀 천막", px = x + u * (big ? 1.3 : 0.9), py = y + u * 0.3, lw = Math.max(1, u * 0.05);
  u *= 1.45;
  const grow = Math.min(1, ((inv["화분자람"] || 0) + 1) / (((S.balance || {})["hwa.grow"] ?? 4) + 1)), dry = (S.clockDay || 0) - (inv["화분물"] || 0), droop = dry >= 2 ? 0.6 : 0, flower = inv["화분꽃"];
  g.fillStyle = "rgba(40,30,20,0.18)"; g.beginPath(); g.ellipse(px, py + u * 0.02, u * 0.3, u * 0.08, 0, 0, TAU); g.fill();
  const sh = u * (0.25 + grow * 0.6), sway = Math.sin(now / 1100 + st[0]) * 0.05;
  g.strokeStyle = dry >= 2 ? "#8a8a3a" : "#4f8a3a"; g.lineWidth = lw * 1.6; g.lineCap = "round"; g.beginPath(); g.moveTo(px, py - u * 0.3); g.quadraticCurveTo(px + u * (sway + droop * 0.2), py - u * 0.3 - sh * 0.6, px + u * (sway * 2 + droop * 0.35), py - u * 0.3 - sh * (1 - droop * 0.3)); g.stroke();
  const tx = px + u * (sway * 2 + droop * 0.35), ty = py - u * 0.3 - sh * (1 - droop * 0.3);
  for (const s of [-1, 1]) { g.fillStyle = dry >= 2 ? "#a8a04a" : "#7cb84e"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.8; g.beginPath(); g.ellipse(px + s * u * 0.17, py - u * 0.3 - sh * 0.45 + droop * u * 0.1, u * 0.17, u * 0.07, s * (-0.5 + droop), 0, TAU); g.fill(); g.stroke(); }
  if (flower) { for (let k = 0; k < 5; k++) { const a = k * TAU / 5 + now / 4000; g.fillStyle = "#e86fa8"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.6; g.beginPath(); g.ellipse(tx + Math.cos(a) * u * 0.1, ty + Math.sin(a) * u * 0.1, u * 0.09, u * 0.06, a, 0, TAU); g.fill(); g.stroke(); } g.fillStyle = "#f7d860"; g.beginPath(); g.arc(tx, ty, u * 0.05, 0, TAU); g.fill(); }
  else if (grow > 0.5) { g.fillStyle = "#9cc86a"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.6; g.beginPath(); g.ellipse(tx, ty, u * 0.06, u * 0.1, 0, 0, TAU); g.fill(); g.stroke(); }
  g.fillStyle = "#b86a3e"; g.strokeStyle = THEME.ink; g.lineWidth = lw; g.beginPath(); g.moveTo(px - u * 0.24, py - u * 0.32); g.lineTo(px + u * 0.24, py - u * 0.32); g.lineTo(px + u * 0.18, py); g.lineTo(px - u * 0.18, py); g.closePath(); g.fill(); g.stroke();
  g.fillStyle = dry >= 1 ? "#a88a5a" : "#5a3a22"; g.beginPath(); g.ellipse(px, py - u * 0.32, u * 0.22, u * 0.05, 0, 0, TAU); g.fill();
}
function drawCraneString(st, x, y, u, now) {   // 461장 종이학: 처마 반대쪽 끝에 실에 꿴 색색 종이학이 줄줄이 (모인 수만큼 길어진다)
  if (!onScreen(x, y, 140)) return;
  const g = ctx, big = st[1] !== "움막" && st[1] !== "풀 천막", px = x - u * (big ? 2.4 : 1.4), py = y - u * (big ? 2.8 : 2.1), lw = Math.max(1, u * 0.035);
  const goal = (S.balance || {})["crane.goal"] ?? 100, n = Math.max(1, Math.min(7, Math.ceil(st[5]["학병"] / goal * 7)));
  const cols = ["#e9637a", "#f2b134", "#5aa3d6", "#7cc46b", "#b57ad6", "#f07f3c", "#ffffff"];
  const sw = Math.sin(now / 700 + st[0]) * 0.12;
  g.save(); g.translate(px, py); g.scale(1.7, 1.7); g.rotate(sw); g.strokeStyle = "rgba(60,50,40,0.8)"; g.lineWidth = lw; g.beginPath(); g.moveTo(0, 0); g.lineTo(0, u * (0.25 + n * 0.28)); g.stroke();
  for (let i = 0; i < n; i++) {
    const cy = u * (0.32 + i * 0.28), flap = Math.sin(now / 300 + i + st[0]) * 0.25;
    g.fillStyle = cols[i % cols.length]; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.7;
    g.beginPath(); g.moveTo(-u * 0.2, cy); g.lineTo(0, cy + u * 0.06); g.lineTo(u * 0.08, cy - u * (0.16 + flap * 0.1)); g.lineTo(u * 0.05, cy + u * 0.07); g.lineTo(u * 0.2, cy - u * 0.04); g.lineTo(u * 0.07, cy + u * 0.12); g.lineTo(-u * 0.07, cy + u * 0.12); g.closePath(); g.fill(); g.stroke();
  }
  g.restore();
}
function drawPunggyeong(st, x, y, u, now) {   // 처마 풍경 (449장): 처마 끝 청동 종, 추 끝 물고기 바람판이 바람 따라 흔들린다 (폭우·태풍엔 세차게)
  if (!onScreen(x, y, 140)) return;
  const g = ctx, big = st[1] !== "움막" && st[1] !== "풀 천막", px = x + u * (big ? 2.5 : 1.5), py = y - u * (big ? 2.85 : 2.15), lw = Math.max(1, u * 0.04);
  const wind = S.wx && (S.wx.w === "storm" || S.wx.typhoon) ? 1 : S.wx && (S.wx.w === "rain" || S.wx.w === "cloudy") ? 0.55 : 0.2;
  const sw = Math.sin(now / (wind > 0.9 ? 120 : 420) + st[0]) * 0.35 * wind + Math.sin(now / 900 + st[0] * 3) * 0.08;
  g.save(); g.translate(px, py); g.scale(1.5, 1.5); g.rotate(sw * 0.4);
  g.strokeStyle = THEME.ink; g.lineWidth = lw; g.beginPath(); g.moveTo(0, 0); g.lineTo(0, u * 0.3); g.stroke();
  g.fillStyle = "#5f9a86"; g.beginPath(); g.moveTo(-u * 0.08, u * 0.3); g.quadraticCurveTo(-u * 0.24, u * 0.34, -u * 0.24, u * 0.62); g.lineTo(u * 0.24, u * 0.62); g.quadraticCurveTo(u * 0.24, u * 0.34, u * 0.08, u * 0.3); g.closePath(); g.fill(); g.stroke();
  g.fillStyle = "rgba(200,240,225,0.6)"; g.fillRect(-u * 0.16, u * 0.38, u * 0.05, u * 0.18);
  g.translate(0, u * 0.62); g.rotate(sw * 1.4);
  g.beginPath(); g.moveTo(0, 0); g.lineTo(0, u * 0.3); g.stroke();
  g.fillStyle = "#d8b25a"; g.beginPath(); g.moveTo(-u * 0.14, u * 0.42); g.quadraticCurveTo(0, u * 0.28, u * 0.14, u * 0.42); g.lineTo(u * 0.24, u * 0.34); g.lineTo(u * 0.24, u * 0.52); g.lineTo(u * 0.14, u * 0.44); g.quadraticCurveTo(0, u * 0.56, -u * 0.14, u * 0.42); g.closePath(); g.fill(); g.stroke();
  g.restore();
  if (wind > 0.5 && Math.sin(now / 160 + st[0]) > 0.6) { g.strokeStyle = "rgba(60,60,60,0.5)"; g.lineWidth = lw; for (const k of [1, 2]) { g.beginPath(); g.arc(px, py + u * 0.5, u * 0.3 * k, -0.5, 0.5); g.stroke(); } }   // 쨍그랑
}
function drawIcicles(st, x, y, u, now) {   // 처마 고드름: 처마 끝을 따라 길고 짧은 얼음 송곳이 주렁주렁, 볕에 녹은 물방울이 똑똑
  const n = Math.min(12, Math.floor(st[5]["고드름"] || 0)), g = ctx, seed = st[0] * 11;
  if (n < 1 || !onScreen(x, y, 140)) return;
  const big = st[1] !== "움막" && st[1] !== "풀 천막", ey = y - u * (big ? 2.55 : 2.2), w = u * (big ? 2.3 : 1.65), sag = u * (big ? 0.35 : 0.15);
  const slots = 9, lw = Math.max(1, u * 0.04);
  g.save();
  for (let i = 0; i < slots; i++) {
    if (((i * 5 + seed) % slots) >= n * slots / 8) continue;   // 고드름 수만큼 자리를 채운다
    const t = (i + 0.5) / slots, px = x - w + t * 2 * w, py = ey + Math.sin(t * Math.PI) * sag, len = u * (0.35 + 0.55 * Math.abs(Math.sin(seed + i * 1.7))) * Math.min(1.3, 0.5 + n / 8), wd = u * (0.07 + 0.03 * Math.abs(Math.cos(seed + i)));
    const gr = g.createLinearGradient(px, py, px, py + len); gr.addColorStop(0, "rgba(235,248,255,0.97)"); gr.addColorStop(1, "rgba(170,215,245,0.9)");
    g.fillStyle = gr; g.strokeStyle = "rgba(90,135,175,0.9)"; g.lineWidth = lw;
    g.beginPath(); g.moveTo(px - wd, py); g.quadraticCurveTo(px - wd * 0.4, py + len * 0.55, px, py + len); g.quadraticCurveTo(px + wd * 0.4, py + len * 0.55, px + wd, py); g.closePath(); g.fill(); g.stroke();
    g.strokeStyle = "rgba(255,255,255,0.9)"; g.beginPath(); g.moveTo(px - wd * 0.35, py + len * 0.1); g.lineTo(px - wd * 0.12, py + len * 0.6); g.stroke();   // 반짝이는 결
    const ph = ((now / 1000) * 0.6 + i * 0.37 + seed * 0.13) % 1;   // 물방울
    if (ph > 0.75 && i % 3 === 0) { const k = (ph - 0.75) / 0.25; g.fillStyle = `rgba(160,205,240,${0.9 * (1 - k)})`; g.beginPath(); g.ellipse(px, py + len + k * u * 1.8, u * 0.035, u * 0.055, 0, 0, TAU); g.fill(); }
  }
  g.restore();
}

function drawPineCones(r, x, y, u) {   // 소나무 밑 솔방울: 비늘이 층층인 갈색 방울 두세 개
  const g = ctx, lw = Math.max(1, u * 0.035), n = 2 + Math.floor(hash(r.id, 9) * 2);
  for (let i = 0; i < n; i++) {
    const a = hash(r.id, 11 + i) * TAU, d = u * (0.7 + hash(r.id, 21 + i) * 0.6), cx = x + Math.cos(a) * d, cy = y + u * 0.3 + Math.sin(a) * d * 0.35, s = u * 0.24, rot = (hash(r.id, 31 + i) - 0.5) * 1.6;
    g.save(); g.translate(cx, cy); g.rotate(rot);
    g.fillStyle = "rgba(0,0,0,0.16)"; g.beginPath(); g.ellipse(0, s * 0.7, s * 1.1, s * 0.35, 0, 0, TAU); g.fill();
    g.fillStyle = "#8a5a2b"; g.strokeStyle = THEME.ink; g.lineWidth = lw; g.beginPath(); g.ellipse(0, 0, s * 0.75, s * 1.15, 0, 0, TAU); g.fill(); g.stroke();
    g.strokeStyle = "#5e3a18"; g.lineWidth = lw * 0.8;
    for (let k = -2; k <= 2; k++) { g.beginPath(); g.moveTo(-s * 0.6, k * s * 0.4); g.quadraticCurveTo(0, k * s * 0.4 + s * 0.28, s * 0.6, k * s * 0.4); g.stroke(); }
    g.fillStyle = "#c08a50"; for (let k = -1; k <= 1; k++) { g.beginPath(); g.arc(k * s * 0.3, -s * 0.2 + Math.abs(k) * s * 0.3, s * 0.12, 0, TAU); g.fill(); }
    g.restore();
  }
}

function drawFootprints(fp, toX, toY, u) {   // 눈 위 발자국: 짐승마다 생김새가 다른 오목한 자국 (오래될수록 옅어진다)
  const g = ctx;
  for (const q of fp) {
    const x = toX(q[0]), y = toY(q[1]);
    if (!onScreen(x, y, u * 2)) continue;
    const kind = q[2], a = q[3], fade = 1 - q[4] * 0.85;
    const k_ = kind === "tiger" || kind === "bear" ? 2.2 : 1.7; g.save(); g.translate(x, y); g.scale(k_, k_ * 0.55); g.rotate(a + Math.PI / 2);   // 위가 가는 쪽 (눕혀 땅에 붙인다)
    g.globalAlpha = fade;
    const dent = (px, py, rx, ry, rot = 0) => { g.fillStyle = "rgba(85,100,125,0.62)"; g.beginPath(); g.ellipse(px * u, py * u, rx * u, ry * u, rot, 0, TAU); g.fill(); g.fillStyle = "rgba(255,255,255,0.35)"; g.beginPath(); g.ellipse(px * u + rx * u * 0.25, py * u + ry * u * 0.3, rx * u * 0.6, ry * u * 0.5, rot, 0, TAU); g.fill(); };
    if (kind === "tiger" || kind === "bear") {   // 큰 발바닥 + 발가락 (곰은 다섯, 호랑이는 넷)
      const big = kind === "tiger" ? 1.0 : 1.1, toes = kind === "tiger" ? 4 : 5;
      for (const s of [-1, 1]) { const ox = s * 0.32, oy = s * 0.25; dent(ox, oy + 0.08, 0.17 * big, 0.14 * big); for (let i = 0; i < toes; i++) { const t = (i - (toes - 1) / 2) * 0.55; dent(ox + Math.sin(t) * 0.22 * big, oy - 0.12 * big - Math.cos(t) * 0.08, 0.055 * big, 0.065 * big); } }
    } else if (kind === "rabbit") { dent(-0.1, -0.25, 0.07, 0.16); dent(0.1, -0.25, 0.07, 0.16); dent(0, 0.12, 0.05, 0.06); dent(0.03, 0.3, 0.05, 0.06); }
    else if (kind === "deer" || kind === "boar") { for (const s of [-1, 1]) { const ox = s * 0.18, oy = s * 0.22; dent(ox - 0.045, oy, 0.04, 0.1, 0.15); dent(ox + 0.045, oy, 0.04, 0.1, -0.15); if (kind === "boar") { dent(ox - 0.08, oy + 0.15, 0.025, 0.03); dent(ox + 0.08, oy + 0.15, 0.025, 0.03); } } }
    else if (kind === "horse") { for (const s of [-1, 1]) { const ox = s * 0.22, oy = s * 0.25; g.strokeStyle = "rgba(120,140,165,0.6)"; g.lineWidth = u * 0.05; g.beginPath(); g.arc(ox * u, oy * u, 0.12 * u, Math.PI * 0.15, Math.PI * 2.85 - Math.PI); g.stroke(); } }
    else if (kind === "pheasant") { g.strokeStyle = "rgba(120,140,165,0.6)"; g.lineWidth = u * 0.03; g.lineCap = "round"; for (const s of [-1, 1]) { const ox = s * 0.1, oy = s * 0.18; g.beginPath(); g.moveTo(ox * u, oy * u + 0.08 * u); g.lineTo(ox * u, oy * u - 0.1 * u); g.moveTo(ox * u, oy * u); g.lineTo(ox * u - 0.07 * u, oy * u - 0.09 * u); g.moveTo(ox * u, oy * u); g.lineTo(ox * u + 0.07 * u, oy * u - 0.09 * u); g.stroke(); } }
    else { for (const s of [-1, 1]) { const ox = s * 0.14, oy = s * 0.28; dent(ox, oy - 0.06, 0.07, 0.13); dent(ox, oy + 0.12, 0.055, 0.06); } }   // 사람: 짚신 자국
    g.restore();
  }
}

function drawPoison(x, y, u, now, id) {   // 독 오른 짐승: 머리 위로 보랏빛·초록 독 거품이 보글보글 오르고, 비틀거린다는 표시
  if (!onScreen(x, y, u * 4)) return;
  const g = ctx, t = now / 1000 + id * 0.37;
  for (let i = 0; i < 5; i++) {
    const k = (t * 0.7 + i / 5) % 1, bx = x + Math.sin(t * 2 + i * 1.7) * u * 0.5, by = y - u * (1.4 + k * 1.4), r = u * (0.1 + 0.1 * (1 - k));
    g.fillStyle = i % 2 ? `rgba(140,80,200,${0.95 - 0.6 * k})` : `rgba(100,175,60,${0.95 - 0.6 * k})`; g.strokeStyle = `rgba(40,30,50,${0.6 * (1 - k)})`; g.lineWidth = Math.max(1, u * 0.025);
    g.beginPath(); g.arc(bx, by, r, 0, TAU); g.fill(); g.stroke();
  }
}

function drawMukgam(pp, toX, toY, u, now) {   // 멱감기: 허리까지 물에 잠긴 듯 물결 고리가 퍼지고 물보라가 튄다
  const g = ctx, x = toX(pp[1]), y = toY(pp[2]), t = now / 1000 + pp[0] * 0.53;
  if (!onScreen(x, y, u * 4)) return;
  g.save();
  g.fillStyle = "rgba(110,170,215,0.55)"; g.beginPath(); g.ellipse(x, y - u * 0.15, u * 0.75, u * 0.28, 0, 0, TAU); g.fill();   // 몸 둘레 물
  g.strokeStyle = "rgba(240,250,255,0.9)"; g.lineWidth = Math.max(1, u * 0.05);
  g.beginPath(); g.ellipse(x, y - u * 0.15, u * 0.75, u * 0.28, 0, Math.PI * 1.05, Math.PI * 1.95); g.stroke();
  for (let i = 0; i < 3; i++) { const k = (t * 0.6 + i / 3) % 1; g.strokeStyle = `rgba(235,248,255,${0.8 * (1 - k)})`; g.beginPath(); g.ellipse(x, y - u * 0.1, u * (0.8 + k * 1.3), u * (0.3 + k * 0.45), 0, 0, TAU); g.stroke(); }   // 퍼지는 물결
  for (let i = 0; i < 7; i++) { const k = (t * 1.3 + i / 7) % 1, a = -Math.PI / 2 + (i - 3) * 0.35, r = u * (0.4 + k * 0.9); g.fillStyle = `rgba(200,232,255,${0.95 * (1 - k)})`; g.beginPath(); g.arc(x + Math.cos(a) * r, y - u * 0.9 + Math.sin(a) * r * 0.9 + k * k * u * 1.2, u * 0.1 * (1.2 - k), 0, TAU); g.fill(); }   // 물보라
  g.restore();
}

// 땅강아지 (656장): 비 그친 밭에 흙이 실처럼 들떠 구불구불 난 굴 자국 둘, 끝에서 가끔 땅강아지가 삽 같은 앞다리로 흙을 헤치며 빼꼼
function drawMoleCricketTrail(x, y, u, lw, g, now, W2, H2, seed) {
  g.save();
  const t = now / 1000;
  for (let k = 0; k < 2; k++) {
    const x0 = x + (k ? 0.1 : -0.7) * W2, y0 = y + (k ? -0.45 : 0.25) * H2, len = W2 * (k ? 0.75 : 0.9), pts = [];
    for (let i = 0; i <= 14; i++) { const f = i / 14; pts.push([x0 + f * len, y0 + Math.sin(f * 7 + seed + k * 2) * u * 0.22]); }
    g.strokeStyle = "#5a3a1c"; g.lineWidth = Math.max(2, u * 0.13); g.lineCap = "round"; g.beginPath(); pts.forEach(([px, py], i) => i ? g.lineTo(px, py) : g.moveTo(px, py)); g.stroke();   // 들뜬 흙 그림자
    g.strokeStyle = "#a57a4c"; g.lineWidth = Math.max(1.4, u * 0.08); g.beginPath(); pts.forEach(([px, py], i) => i ? g.lineTo(px, py - u * 0.04) : g.moveTo(px, py - u * 0.04)); g.stroke();   // 부푼 흙 등성이
    g.fillStyle = "#c49a66"; for (let i = 1; i < 14; i += 2) { const [px, py] = pts[i]; g.beginPath(); g.arc(px + Math.sin(i * 3.1) * u * 0.06, py - u * 0.09, Math.max(0.8, u * 0.035), 0, TAU); g.fill(); }   // 갈라진 흙알
    const [ex, ey] = pts[14], peek = Math.max(0, Math.sin(t * 1.4 + k * 2.5));
    g.fillStyle = "#6a4223"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.6; g.beginPath(); g.ellipse(ex, ey - u * 0.03, u * 0.18, u * 0.1, 0, Math.PI, 0); g.closePath(); g.fill(); g.stroke();   // 끝 흙더미
    if (peek > 0.35) {
      const hx = ex + u * 0.05, hy = ey - u * 0.06 - peek * u * 0.12, dig = Math.sin(t * 14) * u * 0.04;
      g.fillStyle = "#7a5430"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.5; g.beginPath(); g.ellipse(hx, hy, u * 0.12, u * 0.09, -0.3, 0, TAU); g.fill(); g.stroke();   // 머리·가슴
      g.strokeStyle = "#3e2810"; g.lineWidth = Math.max(1, u * 0.035);
      for (const s of [-1, 1]) { g.beginPath(); g.moveTo(hx + s * u * 0.08, hy + u * 0.02); g.lineTo(hx + s * (u * 0.2 + dig), hy - u * 0.04); g.lineTo(hx + s * (u * 0.24 + dig), hy + u * 0.03); g.stroke(); }   // 삽 같은 앞다리
      g.fillStyle = "#1b1208"; g.beginPath(); g.arc(hx - u * 0.04, hy - u * 0.03, Math.max(0.7, u * 0.018), 0, TAU); g.arc(hx + u * 0.04, hy - u * 0.03, Math.max(0.7, u * 0.018), 0, TAU); g.fill();
    }
  }
  g.restore();
}
// 두더지 (162장): 밭 두둑에 봉긋 솟은 흙더미 셋과 그 사이 들뜬 굴 자국, 가끔 흙이 들썩이며 코끝이 빼꼼. 바람개비는 막대 끝에서 팔랑팔랑 돈다
function drawMoleField(fd, x, y, u, lw, g, now, W2, H2, seed) {
  g.save();
  if (fd["두더지"]) {
    const hills = [[-0.55, 0.15], [0.1, -0.35], [0.6, 0.3]];
    g.strokeStyle = "rgba(60,36,16,0.55)"; g.lineWidth = Math.max(1.5, u * 0.07); g.setLineDash([u * 0.12, u * 0.1]); g.beginPath();   // 땅속 굴: 흙이 들뜬 줄
    hills.forEach(([hx, hy], i) => { const px = x + hx * W2, py = y + hy * H2; i ? g.quadraticCurveTo(px - u * 0.3, py + u * 0.25, px, py) : g.moveTo(px, py); });
    g.stroke(); g.setLineDash([]);
    hills.forEach(([hx, hy], i) => {
      const px = x + hx * W2, py = y + hy * H2, r = u * (0.32 + 0.06 * ((seed + i) % 3)), bob = i === Math.floor(now / 1700) % 3 ? Math.max(0, Math.sin(now / 180)) * u * 0.08 : 0;
      g.fillStyle = "#6a4223"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.8; g.beginPath();
      g.moveTo(px - r, py); g.quadraticCurveTo(px - r * 0.6, py - r * 0.95 - bob, px, py - r * 0.9 - bob); g.quadraticCurveTo(px + r * 0.65, py - r * 0.9 - bob, px + r, py); g.closePath(); g.fill(); g.stroke();
      g.fillStyle = "rgba(160,110,64,0.7)"; for (let k = 0; k < 4; k++) { g.beginPath(); g.arc(px + (k - 1.5) * r * 0.35, py - r * (0.45 + 0.2 * (k % 2)) - bob, u * 0.04, 0, TAU); g.fill(); }   // 부슬부슬 흙알
      if (bob > u * 0.05) { g.fillStyle = "#f2a0a0"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.5; g.beginPath(); g.ellipse(px, py - r * 0.95 - bob, u * 0.07, u * 0.05, 0, 0, TAU); g.fill(); g.stroke(); }   // 분홍 코끝
    });
  }
  if (fd["바람개비"]) {
    const px = x + W2 * 0.95, py = y - H2 * 0.55, top = py - u * 1.5, spin = now / 160;
    g.strokeStyle = "#7a5228"; g.lineWidth = Math.max(2, u * 0.08); g.beginPath(); g.moveTo(px, py); g.lineTo(px, top); g.stroke();
    const cols = ["#d9534f", "#f2d16a", "#5b9bd5", "#7ac06a"];
    for (let k = 0; k < 4; k++) {
      const a = spin + k * Math.PI / 2, a2 = a + 0.9, L = u * 0.5;
      g.fillStyle = cols[k]; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.6; g.beginPath(); g.moveTo(px, top);
      g.lineTo(px + Math.cos(a) * L, top + Math.sin(a) * L); g.lineTo(px + Math.cos(a2) * L * 0.55, top + Math.sin(a2) * L * 0.55); g.closePath(); g.fill(); g.stroke();
    }
    g.fillStyle = THEME.ink; g.beginPath(); g.arc(px, top, u * 0.05, 0, TAU); g.fill();
  }
  g.restore();
}

// 밤송이 (163장): 밤나무 밑에 떨어진 가시 송이. 벌어진 틈으로 반들반들한 알밤이 보인다
function drawChestnutBurrs(r, x, y, u) {
  const g = ctx, lw = Math.max(1, u * 0.035), n = 2 + Math.floor(hash(r.id, 19) * 2);
  for (let i = 0; i < n; i++) {
    const a = hash(r.id, 41 + i) * TAU, d = u * (0.95 + hash(r.id, 51 + i) * 0.6), cx = x + Math.cos(a) * d, cy = y + u * 0.35 + Math.sin(a) * d * 0.35, s = u * 0.42, open = hash(r.id, 61 + i) > 0.2;
    g.save(); g.translate(cx, cy);
    g.fillStyle = "rgba(0,0,0,0.16)"; g.beginPath(); g.ellipse(0, s * 0.75, s * 1.2, s * 0.35, 0, 0, TAU); g.fill();
    g.strokeStyle = "#7a6a2a"; g.lineWidth = lw * 0.8; g.beginPath();   // 가시
    for (let k = 0; k < 22; k++) { const t = (k / 22) * TAU, rr = s * (0.95 + 0.1 * (k % 2)); g.moveTo(Math.cos(t) * s * 0.75, Math.sin(t) * s * 0.7); g.lineTo(Math.cos(t) * (rr + s * 0.35), Math.sin(t) * (rr + s * 0.3)); }
    g.stroke();
    g.fillStyle = open ? "#9a8a3a" : "#a7b04a"; g.strokeStyle = THEME.ink; g.lineWidth = lw; g.beginPath(); g.ellipse(0, 0, s * 0.85, s * 0.78, 0, 0, TAU); g.fill(); g.stroke();
    if (open) {   // 벌어진 틈의 알밤 둘
      g.fillStyle = "#e8d6a8"; g.beginPath(); g.ellipse(0, -s * 0.05, s * 0.55, s * 0.42, 0, 0, TAU); g.fill();
      for (const ox of [-0.24, 0.24]) { g.fillStyle = "#7a3e1c"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.8; g.beginPath(); g.moveTo(ox * s - s * 0.22, s * 0.15); g.quadraticCurveTo(ox * s - s * 0.2, -s * 0.38, ox * s, -s * 0.42); g.quadraticCurveTo(ox * s + s * 0.2, -s * 0.38, ox * s + s * 0.22, s * 0.15); g.closePath(); g.fill(); g.stroke();
        g.fillStyle = "rgba(255,230,190,0.6)"; g.beginPath(); g.ellipse(ox * s - s * 0.07, -s * 0.15, s * 0.05, s * 0.12, -0.3, 0, TAU); g.fill(); }
    }
    g.restore();
  }
}

// 물수제비 (164장): 던진 쪽 물낯에 튄 자리마다 동그란 물결이 차례로 번지고, 돌이 통통 뛰어 나간다
function drawSkips(ms, toX, toY, u, now) {
  const g = ctx;
  for (const [sx, sy, dx, dy, n, age0] of ms) {
    const age = age0, step = 2.0, hop = 0.22;   // 튈수록 간격이 좁아진다
    let d = 0;
    for (let k = 0; k < Math.max(1, n); k++) {
      const gap = step * Math.pow(0.88, k), t0 = k * hop, x = toX(sx + dx * (d + gap)), y = toY(sy + dy * (d + gap));
      d += gap;
      if (n === 0) { const a = age; if (a < 2.5) { g.strokeStyle = `rgba(235,248,255,${0.8 * (1 - a / 2.5)})`; g.lineWidth = Math.max(1.5, u * 0.06); g.beginPath(); g.ellipse(toX(sx + dx), toY(sy + dy), u * (0.2 + a * 0.5), u * (0.1 + a * 0.25), 0, 0, TAU); g.stroke(); } break; }
      const a = age - t0;
      if (a < 0) { if (k > 0 && a > -hop) { const k2 = 1 + a / hop, px = lerp(toX(sx + dx * (d - gap)), x, k2), py = lerp(toY(sy + dy * (d - gap)), y, k2) - Math.sin(k2 * Math.PI) * u * 0.5 * Math.pow(0.85, k); g.fillStyle = "#8a8578"; g.strokeStyle = THEME.ink; g.lineWidth = Math.max(1, u * 0.03); g.beginPath(); g.ellipse(px, py, u * 0.16, u * 0.1, 0, 0, TAU); g.fill(); g.stroke(); } break; }
      if (a > 3) continue;
      for (const ring of [0, 0.35]) { const ra = a - ring; if (ra < 0) continue; g.strokeStyle = `rgba(235,248,255,${0.85 * (1 - ra / 3)})`; g.lineWidth = Math.max(1.5, u * 0.06 * (1 - ra / 3.5)); g.beginPath(); g.ellipse(x, y, u * (0.18 + ra * 0.6), u * (0.09 + ra * 0.3), 0, 0, TAU); g.stroke(); }
      if (a < 0.25) { g.fillStyle = "rgba(255,255,255,0.9)"; for (let j = 0; j < 4; j++) { g.beginPath(); g.arc(x + (j - 1.5) * u * 0.08, y - u * (0.1 + 0.15 * Math.sin((a / 0.25) * Math.PI)) - (j % 2) * u * 0.05, u * 0.035, 0, TAU); g.fill(); } }
    }
  }
}

// 칡넝쿨 (167장): 나무 밑동을 감고 오르는 굵은 넝쿨. 여름엔 세 갈래 큰 잎이 무성하고, 잎 진 철엔 갈색 줄기만, 밑동엔 불룩한 뿌리 혹
function drawChikVine(r, x, y, u, v) {
  const g = ctx, lw = Math.max(1.5, u * 0.07), leafy = S.wx && (S.wx.season === "여름" || S.wx.season === "봄"), hgt = u * (v === 3 ? 1.5 : 2.1);
  g.save(); g.lineCap = "round";
  g.strokeStyle = leafy ? "#4f6b2a" : "#7a5a32"; g.lineWidth = lw * 1.6; g.beginPath();
  for (let k = 0; k <= 24; k++) { const t = k / 24, yy = y - t * hgt, xx = x + Math.sin(t * Math.PI * 3.2 + r.id) * u * 0.34; k ? g.lineTo(xx, yy) : g.moveTo(xx - u * 0.35, y + u * 0.05); }
  g.stroke();
  g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.5; g.globalAlpha = 0.5; g.stroke(); g.globalAlpha = 1;
  if (leafy) for (let k = 1; k < 6; k++) { const t = k / 6, yy = y - t * hgt, xx = x + Math.sin(t * Math.PI * 3.2 + r.id) * u * 0.34, s = u * 0.24, side = k % 2 ? 1 : -1;
    for (const a of [-0.7, 0, 0.7]) { g.fillStyle = "#6f9a3a"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.5; g.beginPath(); g.ellipse(xx + side * s * 1.1 + Math.sin(a) * s, yy - Math.cos(a) * s * 0.6, s * 0.55, s * 0.35, a + side * 0.4, 0, TAU); g.fill(); g.stroke(); } }
  g.fillStyle = "#8a6238"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.7; g.beginPath(); g.ellipse(x - u * 0.38, y + u * 0.08, u * 0.2, u * 0.1, -0.3, 0, TAU); g.fill(); g.stroke();   // 뿌리 혹
  g.restore();
}

// 개구리 (169장): 논두렁 가장자리에 앉은 초록 개구리들. 밤이면 볼주머니가 부풀며 "개굴" 소리가 번갈아 오른다
function drawRailBird(st, x, y, u, lw, g, now, W2, H2) {   // 675장 뜸부기: 벼 포기 사이로 잿빛 머리·붉은 이마가 언뜻, 우는 때엔 "뜸북"
  const tb = S.me && S.me.tbg && S.me.tbg[0] === st[0] ? S.me.tbg : null, calling = tb && tb[3], t = now / 1000;
  const cyc = (t * 0.35 + hash(st[0], 81)) % 1, peek = calling ? Math.max(0, Math.sin(cyc * TAU)) : Math.max(0, Math.sin(cyc * TAU) - 0.85) * 6;
  const bx = x + (hash(st[0], 82) - 0.5) * W2 * 0.9, by = y + (hash(st[0], 83) - 0.3) * H2 * 0.5, s = u * 0.85, up = peek * s * 0.55;
  g.save(); g.translate(bx, by);
  g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.5;
  g.fillStyle = "#5a5a58"; g.beginPath(); g.ellipse(0, -s * 0.15, s * 0.55, s * 0.3, -0.15, 0, TAU); g.fill(); g.stroke();   // 등 (벼 속에 잠김)
  for (const k of [-0.3, 0, 0.3]) { g.strokeStyle = "#3e3a32"; g.lineWidth = s * 0.05; g.beginPath(); g.moveTo(k * s - s * 0.15, -s * 0.3); g.lineTo(k * s + s * 0.1, -s * 0.05); g.stroke(); }   // 등 깃 무늬
  g.strokeStyle = THEME.ink; g.lineWidth = s * 0.24; g.lineCap = "round"; g.beginPath(); g.moveTo(-s * 0.25, -s * 0.2); g.lineTo(-s * 0.35, -s * 0.45 - up); g.stroke();
  g.strokeStyle = "#6b6a66"; g.lineWidth = s * 0.17; g.stroke(); g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.5;   // 목
  g.fillStyle = "#6b6a66"; g.beginPath(); g.ellipse(-s * 0.35, -s * 0.45 - up, s * 0.24, s * 0.2, 0, 0, TAU); g.fill(); g.stroke();   // 머리
  g.fillStyle = "#c8322a"; g.beginPath(); g.ellipse(-s * 0.42, -s * 0.6 - up, s * 0.12, s * 0.07, -0.3, 0, TAU); g.fill(); g.stroke();   // 붉은 이마판
  g.fillStyle = "#e8c23a"; g.beginPath(); g.moveTo(-s * 0.52, -s * 0.47 - up); g.lineTo(-s * 0.78, -s * 0.42 - up + (calling && Math.sin(t * 8) > 0 ? s * 0.04 : 0)); g.lineTo(-s * 0.52, -s * 0.38 - up); g.closePath(); g.fill(); g.stroke();   // 노란 부리
  g.fillStyle = "#111"; g.beginPath(); g.arc(-s * 0.38, -s * 0.48 - up, s * 0.04, 0, TAU); g.fill();
  g.strokeStyle = "#5d9a3e"; g.lineWidth = u * 0.06; g.lineCap = "round";   // 앞을 가리는 벼 잎
  for (const dx of [-0.6, -0.1, 0.35, 0.7]) { g.beginPath(); g.moveTo(dx * s, s * 0.15); g.quadraticCurveTo(dx * s - s * 0.1, -s * 0.4, dx * s + s * 0.15, -s * 0.75); g.stroke(); }
  g.restore();
  if (calling && Math.sin(t * 3) > -0.2) worldLabel("뜸북, 뜸북", bx, by - s * 2.3 - up, u * 0.8, "#f3ead8");
}
function drawFrogs(st, n, x, y, u, lw, g, now, W2, H2) {
  const dark = ((S.snaps[S.snaps.length - 1] || {}).dark || 0) > 0.5, m = Math.min(n, 5);
  for (let i = 0; i < m; i++) {
    const a = hash(st[0], 70 + i) * TAU, fx = x + Math.cos(a) * W2 * 0.92, fy = y + Math.sin(a) * H2 * 0.88, s = u * 0.32, hop = (Math.floor(now / 2300 + i * 1.7) % 5 === 0) ? Math.abs(Math.sin(now / 160)) * u * 0.18 : 0;
    g.save(); g.translate(fx, fy - hop);
    g.fillStyle = "rgba(0,0,0,0.18)"; g.beginPath(); g.ellipse(0, s * 0.55 + hop, s * 0.9, s * 0.3, 0, 0, TAU); g.fill();
    g.fillStyle = "#5f9a3a"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.6;
    g.beginPath(); g.ellipse(0, 0, s * 0.85, s * 0.6, 0, 0, TAU); g.fill(); g.stroke();   // 몸
    for (const e of [-1, 1]) { g.beginPath(); g.ellipse(e * s * 0.75, s * 0.35, s * 0.35, s * 0.2, e * 0.4, 0, TAU); g.fill(); g.stroke(); }   // 뒷다리
    for (const e of [-1, 1]) { g.fillStyle = "#7bb84e"; g.beginPath(); g.arc(e * s * 0.35, -s * 0.5, s * 0.22, 0, TAU); g.fill(); g.stroke(); g.fillStyle = THEME.ink; g.beginPath(); g.arc(e * s * 0.35, -s * 0.52, s * 0.09, 0, TAU); g.fill(); }   // 툭 튀어나온 눈
    const croak = dark && (Math.floor(now / 600) + i) % m === 0;
    if (croak) { g.fillStyle = "#e8e0a8"; g.beginPath(); g.arc(0, s * 0.15, s * (0.3 + 0.12 * Math.sin(now / 90)), 0, TAU); g.fill(); g.stroke(); }
    g.restore();
    if (croak && dist(st[2], st[3], S.pos.x, S.pos.y) < 14) { g.font = `bold ${Math.round(u * 0.32)}px sans-serif`; g.textAlign = "center"; g.fillStyle = "rgba(230,240,200,0.9)"; g.fillText("개굴", fx, fy - u * 0.5 - ((now % 600) / 600) * u * 0.3); }
  }
}

// 원두막 (171장): 네 기둥 위 마루와 마른풀 지붕. 사다리가 걸쳐 있고, 마루엔 돗자리와 부채
function drawWondu(st, x, y, u, lw, g, now) {
  const W = u * 1.5, D = u * 0.75, H = u * 1.5, R = u * 1.3;
  groundShadow(g, x + u * 0.2, y + u * 0.1, W * 1.25, D * 0.9);
  g.save(); g.lineCap = "round";
  for (const [sx, sy] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) { g.strokeStyle = THEME.ink; g.lineWidth = u * 0.16; g.beginPath(); g.moveTo(x + sx * W, y + sy * D); g.lineTo(x + sx * W, y + sy * D - H - R * 0.3); g.stroke(); g.strokeStyle = "#8a5a2a"; g.lineWidth = u * 0.1; g.stroke(); }   // 기둥
  g.fillStyle = "#b98a52"; g.strokeStyle = THEME.ink; g.lineWidth = lw; g.beginPath(); g.moveTo(x - W, y - D - H); g.lineTo(x + W, y - D - H); g.lineTo(x + W, y + D - H); g.lineTo(x - W, y + D - H); g.closePath(); g.fill(); g.stroke();   // 마루
  g.fillStyle = "#8a6a3a"; g.beginPath(); g.moveTo(x - W, y + D - H); g.lineTo(x + W, y + D - H); g.lineTo(x + W, y + D - H + u * 0.18); g.lineTo(x - W, y + D - H + u * 0.18); g.closePath(); g.fill(); g.stroke();
  g.strokeStyle = "rgba(90,60,30,0.5)"; g.lineWidth = lw * 0.5; g.beginPath(); for (let k = -3; k <= 3; k++) { g.moveTo(x + k * W / 4, y - D - H); g.lineTo(x + k * W / 4, y + D - H); } g.stroke();
  g.fillStyle = "#d9c58a"; g.beginPath(); g.ellipse(x - W * 0.2, y - H, W * 0.45, D * 0.55, 0, 0, TAU); g.fill();   // 돗자리
  g.strokeStyle = "#7a5228"; g.lineWidth = u * 0.07; g.beginPath(); for (const s of [-1, 1]) { g.moveTo(x + W * 0.95 + s * u * 0.18, y + D); g.lineTo(x + W * 0.75 + s * u * 0.18, y + D - H); } for (let k = 1; k < 4; k++) { const t = k / 4; g.moveTo(x + W * 0.95 - u * 0.18 - W * 0.2 * t, y + D - H * t); g.lineTo(x + W * 0.95 + u * 0.18 - W * 0.2 * t, y + D - H * t); } g.stroke();   // 사다리
  const top = y - H - R * 1.6, ey = y - H - R * 0.25;   // 마른풀 지붕
  g.fillStyle = "#d6b468"; g.strokeStyle = THEME.ink; g.lineWidth = lw; g.beginPath(); g.moveTo(x - W * 1.3, ey); g.quadraticCurveTo(x - W * 0.5, top + R * 0.2, x, top); g.quadraticCurveTo(x + W * 0.5, top + R * 0.2, x + W * 1.3, ey); g.quadraticCurveTo(x, ey + R * 0.25, x - W * 1.3, ey); g.closePath(); g.fill(); g.stroke();
  g.strokeStyle = "rgba(140,104,48,0.6)"; g.lineWidth = lw * 0.6; g.beginPath(); for (let k = -4; k <= 4; k++) { g.moveTo(x + k * W * 0.08, top + R * 0.1); g.lineTo(x + k * W * 0.3, ey + R * 0.05); } g.stroke();
  const sway = Math.sin(now / 700) * u * 0.05; g.strokeStyle = "rgba(255,240,190,0.6)"; g.lineWidth = lw * 0.6; g.beginPath(); for (let k = -3; k <= 3; k++) { g.moveTo(x + k * W * 0.4, ey + R * 0.1); g.lineTo(x + k * W * 0.4 + sway, ey + R * 0.3); } g.stroke();   // 처마 끝 풀이 바람에 살랑
  g.restore();
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 8) worldLabel("원두막", x, top - u * 0.4, u, "#f3ead8");
}

// 대숲 (172장): 나무 곁에 마디진 대나무 다섯 대, 끝에 가는 잎이 바람에 흔들린다. 봄엔 발치에 뾰족한 죽순
function drawBamboo(r, x, y, u) {
  const g = ctx, lw = Math.max(1.5, u * 0.07), now = performance.now(), winter = S.wx && S.wx.season === "겨울";
  g.save(); g.lineCap = "round";
  const n = 6, bx = x + u * 1.7, by = y + u * 0.15;
  g.fillStyle = "rgba(0,0,0,0.16)"; g.beginPath(); g.ellipse(bx + u * 0.1, by + u * 0.08, u * 1.3, u * 0.38, 0, 0, TAU); g.fill();
  for (let i = 0; i < n; i++) {
    const ox = (i - (n - 1) / 2) * u * 0.42 + (hash(r.id, 40 + i) - 0.5) * u * 0.12, oy = (i % 2) * u * 0.14, h = u * (3.2 + hash(r.id, 50 + i) * 1.4), sw = Math.sin(now / 1300 + i * 0.9 + r.id) * u * 0.09;
    const x0 = bx + ox, y0 = by + oy, x1 = x0 + sw + (i - 2) * u * 0.08, y1 = y0 - h, w = u * 0.2;
    const col = i % 2 ? "#6f9a3a" : "#7fae45";
    g.strokeStyle = THEME.ink; g.lineWidth = w + lw * 1.2; g.beginPath(); g.moveTo(x0, y0); g.lineTo(x1, y1); g.stroke();
    g.strokeStyle = col; g.lineWidth = w; g.beginPath(); g.moveTo(x0, y0); g.lineTo(x1, y1); g.stroke();
    g.strokeStyle = "rgba(255,255,230,0.35)"; g.lineWidth = w * 0.3; g.beginPath(); g.moveTo(x0 - w * 0.2, y0); g.lineTo(x1 - w * 0.2, y1); g.stroke();
    g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.7;   // 마디
    for (let k = 1; k < 6; k++) { const t = k / 6, mx = x0 + (x1 - x0) * t, my = y0 + (y1 - y0) * t; g.beginPath(); g.moveTo(mx - w * 0.7, my); g.lineTo(mx + w * 0.7, my); g.stroke(); }
    const lc = winter ? "#8a9a5a" : "#5e9438";
    for (let k = 0; k < 5; k++) {   // 가는 잎 다발
      const t = 0.5 + k * 0.11, mx = x0 + (x1 - x0) * t, my = y0 + (y1 - y0) * t, side = (k + i) % 2 ? 1 : -1;
      for (const a of [0.35, 0.75]) { const ang = side > 0 ? -a : Math.PI + a, L = u * 0.62, ex = mx + Math.cos(ang + sw / u) * L, ey = my - Math.sin(a) * L * 0.35 + L * 0.25;
        g.fillStyle = lc; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.45; g.beginPath(); g.moveTo(mx, my); g.quadraticCurveTo((mx + ex) / 2, (my + ey) / 2 - u * 0.1, ex, ey); g.quadraticCurveTo((mx + ex) / 2, (my + ey) / 2 + u * 0.04, mx, my); g.fill(); g.stroke(); }
    }
  }
  if (S.wx && S.wx.season === "봄") for (let i = 0; i < 3; i++) {   // 죽순
    const sx = bx + (i - 1) * u * 0.75 + u * 0.15, sy = by + u * 0.42 + (i % 2) * u * 0.1, s = u * (0.32 + hash(r.id, 60 + i) * 0.16);
    g.fillStyle = "#b08a4a"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.6;
    g.beginPath(); g.moveTo(sx - s * 0.5, sy); g.quadraticCurveTo(sx - s * 0.35, sy - s * 1.2, sx, sy - s * 1.9); g.quadraticCurveTo(sx + s * 0.35, sy - s * 1.2, sx + s * 0.5, sy); g.closePath(); g.fill(); g.stroke();
    g.strokeStyle = "#7a5a2e"; g.lineWidth = lw * 0.45; g.beginPath(); for (const t of [0.35, 0.75, 1.15]) { g.moveTo(sx - s * 0.42 * (1 - t / 2), sy - s * t); g.lineTo(sx + s * 0.1, sy - s * (t + 0.25)); } g.stroke();
    g.fillStyle = "#9cc05a"; g.beginPath(); g.arc(sx, sy - s * 1.9, s * 0.12, 0, TAU); g.fill();
  }
  g.restore();
}

// 기러기 (174장): 가을 하늘을 ㅅ자로 남쪽(화면 아래)으로 가는 떼. 땅엔 옅은 그림자, 날개를 천천히 친다
function drawGeese(gr, toX, toY, u, now) {
  const g = ctx;
  for (const [id, fx, fy, n] of gr) {
    const bx = toX(fx), by = toY(fy), lift = u * 5.5;
    const pos = []; for (let i = 0; i < n; i++) { const rank = Math.ceil(i / 2), side = i % 2 ? 1 : -1; pos.push([side * rank * u * 1.1, -rank * u * 0.85]); }
    g.save(); g.fillStyle = "rgba(20,30,20,0.13)";
    for (const [ox, oy] of pos) { g.beginPath(); g.ellipse(bx + ox, by + oy, u * 0.45, u * 0.16, 0, 0, TAU); g.fill(); }
    g.lineCap = "round"; g.lineJoin = "round";
    pos.forEach(([ox, oy], i) => {
      const x = bx + ox, y = by + oy - lift, s = u * 0.55, fl = Math.sin(now / 260 + i * 0.7 + id), wy = fl * s * 0.55;
      for (const [c, w] of [[THEME.ink, s * 0.32], ["#6d6358", s * 0.18]]) {
        g.strokeStyle = c; g.lineWidth = w; g.beginPath();
        g.moveTo(x - s * 1.3, y - wy - s * 0.15); g.quadraticCurveTo(x - s * 0.55, y - s * 0.35 - wy * 0.4, x, y); g.quadraticCurveTo(x + s * 0.55, y - s * 0.35 - wy * 0.4, x + s * 1.3, y - wy - s * 0.15); g.stroke();
      }
      g.fillStyle = "#5a5148"; g.strokeStyle = THEME.ink; g.lineWidth = Math.max(1, s * 0.12);
      g.beginPath(); g.ellipse(x, y + s * 0.05, s * 0.2, s * 0.42, 0, 0, TAU); g.fill(); g.stroke();
      g.fillStyle = "#2e2a26"; g.beginPath(); g.ellipse(x, y + s * 0.55, s * 0.11, s * 0.17, 0, 0, TAU); g.fill();   // 목과 머리 (남쪽을 향함)
      g.fillStyle = "#e8e2d2"; g.beginPath(); g.arc(x, y + s * 0.5, s * 0.05, 0, TAU); g.fill();
    });
    g.restore();
  }
}

// 팽이 (175장): 얼음 위에서 윙윙 도는 나무 팽이. 빨강·파랑 띠가 돌며 번지고, 다 돌아 가면 비틀거린다. 발밑엔 얼음 긁힌 동그라미
function drawTops(pg, toX, toY, u, now) {
  const g = ctx, lw = Math.max(1.2, u * 0.06);
  for (const [x0, y0, left] of pg) {
    const x = toX(x0), y = toY(y0), s = u * 0.7, wob = left < 2 ? (2 - left) * 0.25 : 0.03, tilt = Math.sin(now / 90) * wob, spin = now / 35;
    g.save();
    g.strokeStyle = "rgba(255,255,255,0.55)"; g.lineWidth = lw; g.beginPath(); g.ellipse(x, y + s * 0.05, s * 1.1, s * 0.4, 0, 0, TAU); g.stroke();
    g.fillStyle = "rgba(0,0,0,0.18)"; g.beginPath(); g.ellipse(x, y + s * 0.05, s * 0.55, s * 0.2, 0, 0, TAU); g.fill();
    g.translate(x, y); g.rotate(tilt);
    g.fillStyle = "#c9a06a"; g.strokeStyle = THEME.ink; g.lineWidth = lw;
    g.beginPath(); g.moveTo(0, 0); g.lineTo(-s * 0.75, -s * 0.85); g.lineTo(s * 0.75, -s * 0.85); g.closePath(); g.fill(); g.stroke();   // 뾰족한 몸통
    g.beginPath(); g.ellipse(0, -s * 0.85, s * 0.75, s * 0.28, 0, 0, TAU); g.fill(); g.stroke();   // 평평한 윗면
    for (let k = 0; k < 4; k++) { const a = spin + k * Math.PI / 2; g.fillStyle = k % 2 ? "#c8453a" : "#3f6fb0"; g.beginPath(); g.moveTo(0, -s * 0.85); g.ellipse(0, -s * 0.85, s * 0.68, s * 0.24, 0, a, a + 0.9); g.closePath(); g.fill(); }
    g.strokeStyle = "rgba(255,255,255,0.6)"; g.lineWidth = lw * 0.8; g.beginPath(); g.ellipse(0, -s * 0.85, s * 0.35, s * 0.12, 0, spin, spin + 2); g.stroke();
    if (left > 2) { g.strokeStyle = "rgba(255,255,255,0.5)"; g.lineWidth = lw * 0.7; for (const e of [-1, 1]) { g.beginPath(); g.arc(e * s * 1.0, -s * 0.5, s * 0.35, e > 0 ? -0.8 : Math.PI - 0.8, e > 0 ? 0.8 : Math.PI + 0.8); g.stroke(); } }   // 윙윙 도는 결
    g.restore();
  }
}

// 분봉 (179장): 나뭇가지에 주렁주렁 매달린 벌 떼 덩어리. 겉은 꿈틀거리고 주위로 벌이 윙윙 맴돈다
function drawSwarms(sw, toX, toY, u, now) {
  const g = ctx, lw = Math.max(1.2, u * 0.05);
  for (const [id, sx, sy] of sw) {
    const x = toX(sx), y = toY(sy) - u * 2.2, s = u * 0.55;
    g.save();
    g.strokeStyle = THEME.ink; g.lineWidth = lw * 1.6; g.lineCap = "round"; g.beginPath(); g.moveTo(x - s * 1.6, y - s * 1.1); g.quadraticCurveTo(x, y - s * 1.35, x + s * 1.4, y - s * 0.9); g.stroke();
    g.strokeStyle = "#7a5230"; g.lineWidth = lw * 0.9; g.stroke();
    g.fillStyle = "#6b4a1e"; g.strokeStyle = THEME.ink; g.lineWidth = lw;
    g.beginPath(); g.moveTo(x - s * 0.6, y - s * 1.15); g.bezierCurveTo(x - s * 1.0, y - s * 0.2, x - s * 0.5, y + s * 1.1, x, y + s * 1.2); g.bezierCurveTo(x + s * 0.5, y + s * 1.1, x + s * 1.0, y - s * 0.2, x + s * 0.6, y - s * 1.15); g.closePath(); g.fill(); g.stroke();
    for (let k = 0; k < 26; k++) {   // 겉에 붙은 벌: 노랑·검정 점이 꿈틀
      const a = hash(id, k) * TAU, rr = hash(id, 40 + k), bx = x + Math.cos(a) * s * 0.6 * rr + Math.sin(now / 300 + k) * u * 0.03, by = y + (hash(id, 80 + k) - 0.35) * s * 1.9;
      g.fillStyle = k % 3 ? "#e8b830" : "#2e2418"; g.beginPath(); g.ellipse(bx, by, u * 0.07, u * 0.045, a, 0, TAU); g.fill();
    }
    for (let k = 0; k < 9; k++) {   // 맴도는 벌
      const t = now / 500 + k * 0.7, bx = x + Math.cos(t * (1 + k * 0.13)) * s * (1.4 + 0.3 * Math.sin(t * 2)), by = y + Math.sin(t * 1.3 + k) * s * 1.1;
      g.fillStyle = "#e8b830"; g.beginPath(); g.ellipse(bx, by, u * 0.08, u * 0.055, 0, 0, TAU); g.fill();
      g.fillStyle = "rgba(255,255,255,0.7)"; g.beginPath(); g.ellipse(bx, by - u * 0.06, u * 0.06, u * 0.03, Math.sin(now / 40 + k), 0, TAU); g.fill();
    }
    g.restore();
  }
}

function drawPeachTree(r, x, y, u) {   // 615장 복숭아나무: 봄엔 잎을 덮는 연분홍 복사꽃 송이와 날리는 꽃잎, 여름엔 발그레한 복숭아
  const g = ctx, lw = lineW(u), season = S.wx && S.wx.season, now = performance.now();
  if (season === "봄") {
    for (let i = 0; i < 46; i++) { const a = hash(r.id, 200 + i) * TAU, rr = (0.2 + hash(r.id, 240 + i) * 1.6) * u, cx = x + Math.cos(a) * rr, cy = y - u * 3.8 + Math.sin(a) * rr * 0.6;
      g.fillStyle = i % 4 ? "#f8c6d2" : "#fbe3ea"; for (let k = 0; k < 5; k++) { const b = k / 5 * TAU; g.beginPath(); g.arc(cx + Math.cos(b) * u * 0.1, cy + Math.sin(b) * u * 0.1, u * 0.09, 0, TAU); g.fill(); }
      g.fillStyle = "#e0708a"; g.beginPath(); g.arc(cx, cy, u * 0.04, 0, TAU); g.fill(); }
    for (let k = 0; k < 4; k++) { const f = ((now / 3800) + hash(r.id, 300 + k)) % 1, px = x + (hash(r.id, 310 + k) - 0.5) * u * 3 + Math.sin(f * 9 + k) * u * 0.4, py = y - u * 3 + f * u * 3;
      g.fillStyle = `rgba(248,190,205,${1 - f})`; g.beginPath(); g.ellipse(px, py, u * 0.08, u * 0.05, f * 6, 0, TAU); g.fill(); }
  } else if (season === "여름") {
    for (let i = 0; i < 7; i++) { const a = hash(r.id, 260 + i) * TAU, rr = (0.4 + hash(r.id, 280 + i) * 1.3) * u, cx = x + Math.cos(a) * rr, cy = y - u * 3.6 + Math.sin(a) * rr * 0.6;
      g.fillStyle = "#f6a088"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.5; g.beginPath(); g.arc(cx, cy, u * 0.2, 0, TAU); g.fill(); g.stroke();
      g.fillStyle = "rgba(225,70,85,0.55)"; g.beginPath(); g.arc(cx + u * 0.06, cy + u * 0.02, u * 0.12, 0, TAU); g.fill(); }
  }
}
function drawSquirrelHole(r, x, y, u) {   // 635장 하늘다람쥐: 줄기의 동그란 구멍. 해 질 녘 기다리는 사람이 있으면 구멍에서 큰 눈이 빼꼼
  const g = ctx, lw = lineW(u), hx = x + u * 0.05, hy = y - u * 1.55, h = S.me && S.me.hds, peek = h && !h[4] && !h[5] && Math.abs(h[0] - r.x) < 0.2 && Math.abs(h[1] - r.y) < 0.2 && h[2] >= h[3] * 0.5;
  g.save();
  g.fillStyle = "#5a3a20"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.5; g.beginPath(); g.ellipse(hx, hy, u * 0.2, u * 0.24, 0, 0, TAU); g.fill(); g.stroke();
  g.fillStyle = "#1a100a"; g.beginPath(); g.ellipse(hx, hy + u * 0.02, u * 0.13, u * 0.17, 0, 0, TAU); g.fill();
  if (peek) {   // 빼꼼
    g.fillStyle = "#b9a58a"; g.beginPath(); g.ellipse(hx, hy + u * 0.02, u * 0.12, u * 0.11, 0, 0, TAU); g.fill();
    for (const sd of [-1, 1]) { g.fillStyle = "#0e0905"; g.beginPath(); g.arc(hx + sd * u * 0.055, hy, u * 0.045, 0, TAU); g.fill(); g.fillStyle = "#fff"; g.beginPath(); g.arc(hx + sd * u * 0.05, hy - u * 0.015, u * 0.013, 0, TAU); g.fill(); }
  }
  g.restore();
}
function drawAkebia(r, x, y, u) {   // 627장 으름: 줄기를 휘감아 오른 덩굴이 잎 덮개 가장자리로 늘어진다. 가을엔 보랏빛 열매 송이, 벌면 하얀 속살과 까만 씨
  const g = ctx, lw = lineW(u), q = S.me && S.me.eur && S.me.eur.find((e) => e[0] === r.id), picked = q && q[3], cut = q && q[4], fall = S.wx.season === "가을", open = S.me && S.me.eurOpen;
  const leafC = fall ? "#a7963c" : "#5f8f34";
  const vine = (pts) => { for (const [c, w] of [[THEME.ink, 1.7], ["#6b5a2c", 0.9]]) { g.strokeStyle = c; g.lineWidth = lw * w; g.beginPath(); pts.forEach(([px, py], i) => i ? g.lineTo(px, py) : g.moveTo(px, py)); g.stroke(); } };
  const leaf5 = (lx, ly, k) => { for (let j = 0; j < 5; j++) { const a = j / 5 * TAU + k; g.fillStyle = leafC; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.35; g.beginPath(); g.ellipse(lx + Math.cos(a) * u * 0.16, ly + Math.sin(a) * u * 0.11, u * 0.15, u * 0.07, a, 0, TAU); g.fill(); g.stroke(); } };
  g.lineCap = "round"; g.lineJoin = "round";
  const n = cut ? 1 : 2, top = y - u * 2.3;
  for (let k = 0; k < n; k++) { const pts = []; for (let i = 0; i <= 16; i++) { const t = i / 16; pts.push([x + Math.sin(t * 10 + k * 2.2) * u * 0.3, y - t * u * 2.3]); } vine(pts); }
  if (cut) { g.strokeStyle = "#e3d3a2"; g.lineWidth = lw * 0.9; g.beginPath(); g.moveTo(x - u * 0.25, y - u * 0.9); g.lineTo(x + u * 0.2, y - u * 0.75); g.stroke(); }   // 끊은 자국
  const drapes = [];
  for (let i = 0; i < 4; i++) {   // 덮개 가장자리로 늘어진 덩굴 줄기
    const side = i % 2 ? 1 : -1, ex = x + side * u * (0.9 + hash(r.id, 750 + i) * 0.8), ey = y - u * (2.1 + hash(r.id, 755 + i) * 0.5);
    const pts = []; for (let j = 0; j <= 10; j++) { const t = j / 10; pts.push([x + (ex - x) * t, top - Math.sin(t * Math.PI) * u * 0.55 + (ey - top) * t]); }
    vine(pts); drapes.push([ex, ey]);
    leaf5(x + (ex - x) * 0.45, top - u * 0.5 + (ey - top) * 0.45, i);
  }
  for (let i = 0; i < 4; i++) { const t = 0.25 + i * 0.2; leaf5(x + Math.sin(t * 10 + i) * u * 0.3 + (i % 2 ? u * 0.28 : -u * 0.28), y - t * u * 2.3, i); }
  if (!fall || picked) return;
  drapes.forEach(([ex, ey], i) => {   // 열매 송이 (둘셋)
    const m = 2 + (hash(r.id, 790 + i) > 0.5 ? 1 : 0);
    for (let k = 0; k < m; k++) {
      const s = u * 0.3, fx = ex + (k - (m - 1) / 2) * s * 1.05, fy = ey + s * 1.3 + (k % 2) * s * 0.25, a = (k - (m - 1) / 2) * 0.35;
      g.strokeStyle = "#6b5a2c"; g.lineWidth = lw * 0.6; g.beginPath(); g.moveTo(ex, ey); g.lineTo(fx, fy - s * 0.9); g.stroke();
      g.save(); g.translate(fx, fy); g.rotate(a);
      g.fillStyle = "#7a4f9e"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.5;
      g.beginPath(); g.ellipse(0, 0, s * 0.55, s * 1.0, 0, 0, TAU); g.fill(); g.stroke();
      if (open) { g.fillStyle = "#f6efe2"; g.beginPath(); g.ellipse(0, s * 0.08, s * 0.27, s * 0.75, 0, 0, TAU); g.fill(); g.fillStyle = "#222"; for (let j = 0; j < 4; j++) { g.beginPath(); g.arc((j % 2 ? 0.08 : -0.08) * s, (-0.4 + j * 0.27) * s, s * 0.07, 0, TAU); g.fill(); } }
      else { g.fillStyle = "rgba(255,255,255,0.3)"; g.beginPath(); g.ellipse(-s * 0.22, -s * 0.35, s * 0.1, s * 0.3, 0, 0, TAU); g.fill(); }
      g.restore();
    }
  });
}
function drawPersimmons(r, x, y, u) {   // 625장 감나무: 가을 가지마다 주황 감. 늦가을엔 붉은 홍시. 딴 나무엔 꼭대기 까치밥 하나와 쪼아 먹는 까치
  const g = ctx, lw = lineW(u), now = performance.now(), picked = S.me && S.me.gmt && S.me.gmt.some((q) => q[0] === r.id && q[3]), soft = S.me && S.me.gmtSoft;
  const n = picked ? 1 : 14;
  for (let i = 0; i < n; i++) {
    const a = picked ? -Math.PI / 2 : hash(r.id, 700 + i) * TAU, rr = picked ? u * 1.55 : (0.35 + hash(r.id, 720 + i) * 1.4) * u, cx = x + Math.cos(a) * rr, cy = y - u * 3.8 + Math.sin(a) * rr * 0.62, s = u * 0.26;
    g.fillStyle = soft ? "#d9481c" : "#f08a24"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.5;
    g.beginPath(); g.ellipse(cx, cy, s, s * 0.88, 0, 0, TAU); g.fill(); g.stroke();
    g.fillStyle = soft ? "rgba(255,200,160,0.6)" : "rgba(255,230,170,0.6)"; g.beginPath(); g.ellipse(cx - s * 0.35, cy - s * 0.3, s * 0.3, s * 0.18, -0.4, 0, TAU); g.fill();
    g.fillStyle = "#4e6a26"; g.beginPath(); g.ellipse(cx, cy - s * 0.8, s * 0.45, s * 0.18, 0, 0, TAU); g.fill();   // 꼭지
  }
  if (picked) {   // 까치가 까치밥을 쪼아 먹는다
    const cx = x, cy = y - u * 3.8 - u * 1.55 * 0.62, peck = Math.max(0, Math.sin(now / 260)) * u * 0.08, bx = cx + u * 0.42, by = cy - u * 0.18 + peck;
    g.fillStyle = "#1c1c22"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.5;
    g.beginPath(); g.moveTo(bx + u * 0.15, by); g.lineTo(bx + u * 0.75, by - u * 0.12); g.lineTo(bx + u * 0.72, by + u * 0.05); g.closePath(); g.fill();   // 긴 꼬리
    g.beginPath(); g.ellipse(bx, by, u * 0.24, u * 0.16, -0.2, 0, TAU); g.fill(); g.stroke();
    g.fillStyle = "#f4f4f4"; g.beginPath(); g.ellipse(bx + u * 0.04, by + u * 0.05, u * 0.12, u * 0.07, -0.2, 0, TAU); g.fill();   // 흰 배
    g.fillStyle = "#1c1c22"; g.beginPath(); g.arc(bx - u * 0.2, by - u * 0.1, u * 0.1, 0, TAU); g.fill();
    g.fillStyle = "#3a3a3a"; g.beginPath(); g.moveTo(bx - u * 0.29, by - u * 0.1); g.lineTo(bx - u * 0.4, by - u * 0.06 + peck * 0.3); g.lineTo(bx - u * 0.29, by - u * 0.05); g.fill();
  }
}
function drawPlumTree(r, x, y, u, snow) {   // 622장 매화: 잎 없는 늙은 매화나무. 구불구불한 검은 가지마다 하얀 꽃, 붉은 꽃받침. 겨울엔 가지에 눈이 얹혀 설중매
  const g = ctx, lw = lineW(u), now = performance.now();
  groundShadow(g, x, y, u * 1.6, u * 0.45);
  g.lineCap = "round"; g.lineJoin = "round";
  const trunk = (w, col) => { g.strokeStyle = col; g.lineWidth = w; g.beginPath(); g.moveTo(x - u * 0.1, y); g.bezierCurveTo(x + u * 0.5, y - u * 0.8, x - u * 0.6, y - u * 1.4, x + u * 0.05, y - u * 2.2); g.stroke(); };
  trunk(lw * 2 + u * 0.55, THEME.ink); trunk(u * 0.5, "#3f2c22");
  g.strokeStyle = "rgba(255,255,255,0.12)"; g.lineWidth = u * 0.1; g.beginPath(); g.moveTo(x + u * 0.05, y - u * 0.3); g.bezierCurveTo(x + u * 0.35, y - u * 0.9, x - u * 0.4, y - u * 1.4, x + u * 0.05, y - u * 2.0); g.stroke();
  const tips = [];
  for (let i = 0; i < 7; i++) {   // 구불구불한 늙은 가지
    const a = -Math.PI / 2 + (i - 3) * 0.5, len = u * (1.5 + hash(r.id, 400 + i) * 0.9), bx = x + u * 0.05, by = y - u * 2.1;
    const mx = bx + Math.cos(a) * len * 0.5 + (hash(r.id, 410 + i) - 0.5) * u * 0.6, my = by + Math.sin(a) * len * 0.5, ex = bx + Math.cos(a) * len, ey = by + Math.sin(a) * len;
    for (const [w, col] of [[lw * 2 + u * 0.16, THEME.ink], [u * 0.16, "#3f2c22"]]) { g.strokeStyle = col; g.lineWidth = w; g.beginPath(); g.moveTo(bx, by); g.lineTo(mx, my); g.lineTo(ex, ey); g.stroke(); }
    const tx = ex + (hash(r.id, 450 + i) - 0.5) * u * 0.7, ty = ey - u * 0.35;
    for (const [w, col] of [[lw * 1.4 + u * 0.06, THEME.ink], [u * 0.06, "#3f2c22"]]) { g.strokeStyle = col; g.lineWidth = w; g.beginPath(); g.moveTo(mx, my); g.lineTo((mx + ex) / 2 + (tx - ex), (my + ey) / 2 - u * 0.2); g.moveTo(ex, ey); g.lineTo(tx, ty); g.stroke(); }
    tips.push([mx, my], [ex, ey], [tx, ty], [(mx + ex) / 2 + (tx - ex), (my + ey) / 2 - u * 0.2]);
    if (snow) { g.strokeStyle = "#fbfdff"; g.lineWidth = u * 0.1; g.beginPath(); g.moveTo(mx, my - u * 0.08); g.lineTo((mx + ex) / 2, (my + ey) / 2 - u * 0.08); g.stroke(); }
  }
  for (let i = 0; i < 46; i++) {
    const [px, py] = tips[i % tips.length], cx = px + (hash(r.id, 420 + i) - 0.5) * u * 0.7, cy = py + (hash(r.id, 470 + i) - 0.5) * u * 0.45, fs = u * 0.1;
    g.fillStyle = i % 5 ? "#fdf6f4" : "#f7d6de"; g.strokeStyle = "rgba(90,40,40,0.55)"; g.lineWidth = lw * 0.3;
    for (let k = 0; k < 5; k++) { const b = k / 5 * TAU + i; g.beginPath(); g.arc(cx + Math.cos(b) * fs, cy + Math.sin(b) * fs, fs * 0.85, 0, TAU); g.fill(); g.stroke(); }
    g.fillStyle = "#c2314f"; g.beginPath(); g.arc(cx, cy, fs * 0.4, 0, TAU); g.fill();
    g.fillStyle = "#f2d04a"; for (let k = 0; k < 3; k++) { const b = k * 2.1 + i; g.beginPath(); g.arc(cx + Math.cos(b) * fs * 0.55, cy + Math.sin(b) * fs * 0.55, fs * 0.16, 0, TAU); g.fill(); }
  }
  for (let k = 0; k < 6; k++) { const f = ((now / 4200) + hash(r.id, 520 + k)) % 1, px = x + (hash(r.id, 530 + k) - 0.5) * u * 3.4 + Math.sin(f * 8 + k) * u * 0.4, py = y - u * 3.6 + f * u * 3.6;
    g.fillStyle = `rgba(253,240,242,${1 - f})`; g.beginPath(); g.ellipse(px, py, u * 0.09, u * 0.055, f * 6, 0, TAU); g.fill(); }   // 날리는 꽃잎
  if (S.pos && dist(r.x, r.y, S.pos.x, S.pos.y) < 8) worldLabel(snow ? "설중매" : "매화", x, y - u * 4.6, u, "#fbe3ea");
}
function drawGalotSpread(st, x, y, u, lw, g, now) {   // 686장 갈옷 널기: 풀밭에 활짝 편 저고리, 볕을 먹을수록 살구빛 → 짙은 흙빛, 비 맞으면 얼룩
  const fi = st[5] || {}, need = (S.balance || {})["gml.need"] ?? 4, k = Math.max(0, Math.min(1, (fi["볕"] || 0) / need));
  const c0 = [226, 178, 128], c1 = [122, 74, 38], col = `rgb(${c0.map((v, i) => Math.round(v + (c1[i] - v) * k)).join(",")})`;
  g.fillStyle = "rgba(0,0,0,0.12)"; g.beginPath(); g.ellipse(x, y + u * 0.1, u * 2.3, u * 0.85, 0, 0, TAU); g.fill();
  g.save(); g.translate(x, y); g.scale(1.45, 0.8);   // 땅에 눕힌 저고리
  g.fillStyle = col; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.5;
  g.beginPath(); g.moveTo(-u * 1.5, -u * 0.55); g.lineTo(-u * 0.45, -u * 0.9); g.lineTo(u * 0.45, -u * 0.9); g.lineTo(u * 1.5, -u * 0.55); g.lineTo(u * 1.35, -u * 0.05); g.lineTo(u * 0.65, -u * 0.2); g.lineTo(u * 0.7, u * 0.95); g.lineTo(-u * 0.7, u * 0.95); g.lineTo(-u * 0.65, -u * 0.2); g.lineTo(-u * 1.35, -u * 0.05); g.closePath(); g.fill(); g.stroke();
  g.strokeStyle = "rgba(60,36,18,0.6)"; g.lineWidth = lw * 0.35; g.beginPath(); g.moveTo(-u * 0.45, -u * 0.9); g.lineTo(u * 0.08, u * 0.1); g.lineTo(u * 0.45, -u * 0.9); g.stroke();   // 깃
  for (let i = 0; i < 5; i++) { g.fillStyle = `rgba(90,55,25,${0.1 + k * 0.15})`; g.beginPath(); g.ellipse((hash(st[0], i) - 0.5) * u * 1.6, (hash(st[0], i + 9) - 0.4) * u * 1.2, u * 0.25, u * 0.15, 0, 0, TAU); g.fill(); }   // 고르지 않은 물 빛
  g.restore();
  for (let i = 0; i < 4; i++) { g.fillStyle = "#8a8a7a"; g.beginPath(); g.ellipse(x + [-1.9, 1.9, -0.9, 0.9][i] * u, y + [-0.35, -0.35, 0.7, 0.7][i] * u, u * 0.16, u * 0.1, 0, 0, TAU); g.fill(); }   // 바람에 안 날리게 누른 돌
  if (k >= 1) worldLabel("다 들었다!", x, y - u * 1.0, u * 0.7, "#ffe066");
  else if (fi["뒤집"] !== S.clockDay && (S.snaps[S.snaps.length - 1] || {}).dark < 0.3) worldLabel(`볕 ${Math.round((fi["볕"] || 0) * 10) / 10}/${need}`, x, y - u * 1.0, u * 0.6, "#f3ead8");
}
function drawDumbeong(st, x, y, u, lw, g, now) {   // 624장 둠벙: 돌을 두른 작은 웅덩이. 물 높이만큼 차오르고, 살아나면 개구리밥·부들·개구리
  const fi = st[5] || {}, bl = S.balance || {}, cap = bl["dbg.cap"] ?? 300, w = Math.min(1, (fi["물"] || 0) / cap), alive = (fi["산 지"] || 0) >= (bl["dbg.days"] ?? 3) && (fi["물"] || 0) >= (bl["dbg.life"] ?? 60);
  const winter = S.wx && S.wx.season === "겨울", R = u * 2.5, r = u * 1.4;
  g.fillStyle = "#6e5a3e"; g.beginPath(); g.ellipse(x, y, R, r, 0, 0, TAU); g.fill();   // 파낸 흙 바닥
  g.fillStyle = "#5a4630"; g.beginPath(); g.ellipse(x, y + u * 0.1, R * 0.9, r * 0.85, 0, 0, TAU); g.fill();
  if (w > 0.02) {
    const k = 0.45 + 0.5 * w;
    g.fillStyle = winter ? "#cfe3ea" : "#4f8796"; g.beginPath(); g.ellipse(x, y + u * 0.08, R * 0.88 * k + R * 0.05, r * 0.82 * k + r * 0.05, 0, 0, TAU); g.fill();
    g.fillStyle = winter ? "rgba(255,255,255,0.6)" : "rgba(255,255,255,0.28)"; g.beginPath(); g.ellipse(x - R * 0.3 * k, y - r * 0.2 * k, R * 0.35 * k, r * 0.12 * k, -0.2, 0, TAU); g.fill();
    if (!winter) { g.strokeStyle = "rgba(255,255,255,0.45)"; g.lineWidth = lw * 0.5; for (let j = 0; j < 2; j++) { const f = ((now / 2600) + j / 2) % 1; g.globalAlpha = 1 - f; g.beginPath(); g.ellipse(x + (j ? u * 0.5 : -u * 0.4), y + u * 0.2, u * (0.1 + f * 0.5), u * (0.04 + f * 0.18), 0, 0, TAU); g.stroke(); } g.globalAlpha = 1; }
  }
  for (let k = 0; k < 14; k++) {   // 가장자리 돌
    const a = k / 14 * TAU, sx = x + Math.cos(a) * R, sy = y + Math.sin(a) * r, h = hash(st[0], 600 + k);
    g.fillStyle = ["#9a948a", "#ada69a", "#8d877d"][Math.floor(h * 3)]; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.6;
    g.beginPath(); g.ellipse(sx, sy, u * (0.26 + h * 0.08), u * (0.18 + h * 0.05), a, 0, TAU); g.fill(); g.stroke();
  }
  if (alive && !winter) {
    g.fillStyle = "#7cba3e"; for (let k = 0; k < 9; k++) { const a = hash(st[0], 620 + k) * TAU, d = 0.2 + hash(st[0], 640 + k) * 0.5; g.beginPath(); g.ellipse(x + Math.cos(a) * R * d, y + u * 0.08 + Math.sin(a) * r * d, u * 0.09, u * 0.06, 0, 0, TAU); g.fill(); }   // 개구리밥
    for (let k = 0; k < 4; k++) { const bx = x + R * (0.75 + k * 0.06), by = y - r * 0.2 + k * u * 0.15; g.strokeStyle = "#5f8a34"; g.lineWidth = lw * 0.9; g.beginPath(); g.moveTo(bx, by); g.lineTo(bx + u * 0.05, by - u * 1.1); g.stroke(); g.fillStyle = "#6a4426"; g.beginPath(); g.ellipse(bx + u * 0.05, by - u * 1.0, u * 0.06, u * 0.18, 0, 0, TAU); g.fill(); }   // 부들
    const hop = Math.max(0, Math.sin(now / 700)) ** 8, fx = x - R * 0.55, fy = y - r * 0.55 - hop * u * 0.5;
    g.fillStyle = "#5c9a3a"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.5; g.beginPath(); g.ellipse(fx, fy, u * 0.2, u * 0.14, 0, 0, TAU); g.fill(); g.stroke();   // 개구리
    g.fillStyle = "#fff"; for (const dx of [-0.08, 0.08]) { g.beginPath(); g.arc(fx + dx * u, fy - u * 0.12, u * 0.05, 0, TAU); g.fill(); g.stroke(); }
    g.fillStyle = THEME.ink; for (const dx of [-0.08, 0.08]) { g.beginPath(); g.arc(fx + dx * u, fy - u * 0.12, u * 0.022, 0, TAU); g.fill(); }
  }
  for (let k = 0; k < Math.min(3, fi["장어"] || 0); k++) {   // 뱀장어 (626장): 물속 검은 그림자가 꿈틀
    const cx = x + (k - 1) * u * 0.8, cy = y + u * 0.15 + (k % 2) * u * 0.25; g.strokeStyle = "rgba(30,40,30,0.75)"; g.lineWidth = u * 0.13; g.lineCap = "round";
    g.beginPath(); for (let i = 0; i <= 8; i++) { const f = i / 8, px = cx - u * 0.5 + f * u, py = cy + Math.sin(f * 6 + now / 220 + k * 2) * u * 0.1; i ? g.lineTo(px, py) : g.moveTo(px, py); } g.stroke();
  }
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 6) worldLabel(`둠벙 ${Math.round(w * 100)}%${fi["장어"] ? " · 장어!" : alive ? " · 개구리" : ""}`, x, y - u * 1.6, u, "#f3ead8");
}
function drawStoneWall(st, x, y, u, lw, g) {   // 618장 돌담: 둥근 돌을 얼기설기 쌓은 담. 쌓은 돌 수만큼 줄이 올라간다 (한 줄 10개, 넷째 줄까지)
  u = u * 1.7; const n = Math.max(6, (st[5] || {})["쌓은"] || 6), C = ["#8f8a80", "#a39d91", "#7b766d", "#98938a"];
  g.fillStyle = "rgba(0,0,0,0.15)"; g.beginPath(); g.ellipse(x, y + u * 0.1, u * 2.4, u * 0.3, 0, 0, TAU); g.fill();
  let k = 0;
  for (let row = 0; row < 4 && k < n; row++) for (let i = 0; i < 10 && k < n; i++, k++) {
    const h = hash(st[0], 400 + k), sx = x - u * 2.1 + i * u * 0.46 + (row % 2) * u * 0.23, sy = y - row * u * 0.34 - u * 0.15;
    g.fillStyle = C[Math.floor(h * 4)]; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.6;
    g.beginPath(); g.ellipse(sx, sy, u * (0.22 + h * 0.05), u * (0.17 + h * 0.04), h * 0.6 - 0.3, 0, TAU); g.fill(); g.stroke();
    g.fillStyle = "rgba(255,255,255,0.22)"; g.beginPath(); g.ellipse(sx - u * 0.06, sy - u * 0.06, u * 0.07, u * 0.04, -0.3, 0, TAU); g.fill();
  }
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 6) worldLabel(`돌담 ${Math.min(n, (S.balance || {})["dam.full"] ?? 40)}/${(S.balance || {})["dam.full"] ?? 40}`, x, y - u * 1.8, u, "#f3ead8");
}
function drawDaechu(r, x, y, u) {   // 대추나무: 가을엔 잎 사이 반들반들 붉은 대추, 시집보낸 나무는 가지 틈에 돌이 끼어 있다
  const g = ctx, lw = lineW(u), season = S.wx && S.wx.season;
  if ((S.me && (S.me.daechuWed || []).includes(r.id))) { const fx = x + u * 0.02, fy = y - u * 1.05;
    g.strokeStyle = THEME.ink; g.lineWidth = lw * 1.6; g.beginPath(); g.moveTo(fx, fy + u * 0.25); g.lineTo(fx - u * 0.2, fy - u * 0.12); g.moveTo(fx, fy + u * 0.25); g.lineTo(fx + u * 0.22, fy - u * 0.1); g.stroke();
    g.fillStyle = "#9a948a"; g.lineWidth = lw * 0.7; g.beginPath(); g.ellipse(fx, fy + u * 0.08, u * 0.12, u * 0.09, 0.2, 0, TAU); g.fill(); g.stroke();
    g.fillStyle = "rgba(255,255,255,0.45)"; g.beginPath(); g.ellipse(fx - u * 0.04, fy + u * 0.05, u * 0.04, u * 0.025, 0.2, 0, TAU); g.fill(); }
  if (season !== "가을" || r.amt < 1) return;
  for (let i = 0; i < 9; i++) { const a = hash(r.id, 100 + i) * TAU, rr = (0.25 + hash(r.id, 120 + i) * 0.45) * u, cx = x + Math.cos(a) * rr, cy = y - u * 1.45 + Math.sin(a) * rr * 0.6;
    g.fillStyle = i % 3 ? "#b0281e" : "#c8742a"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.5; g.beginPath(); g.ellipse(cx, cy, u * 0.055, u * 0.075, 0.3, 0, TAU); g.fill(); g.stroke();
    g.fillStyle = "rgba(255,230,210,0.6)"; g.beginPath(); g.arc(cx - u * 0.018, cy - u * 0.025, u * 0.017, 0, TAU); g.fill(); }
}

function isCoalRock(r) { return r.kind === "stone" && hash(r.id, 17) < ((S.balance || {})["coal.share"] ?? 0.12); }   // 검은 바위 (328장, seoktan.py is_coal)
function isDeadTree(r) { const v = Math.floor(hash(r.id, 3) * 4); return r.kind === "tree" && (v === 0 || v === 2) && hash(r.id, 11) < ((S.balance || {})["dd.dead"] ?? 0.08); }   // 고사목 (299장, ddakttagu.py is_dead)
function drawDeadTree(r, x, y, u, behind) {   // 고사목: 잎 없이 껍질 벗겨진 회갈색 줄기와 앙상한 가지, 딱따구리 구멍. 딱따구리 소리가 나는 나무엔 붉은 머리 딱따구리가 붙어 쫀다
  const g = ctx; g.save(); if (behind) g.globalAlpha = 0.42;
  g.fillStyle = "rgba(40,30,20,0.18)"; g.beginPath(); g.ellipse(x, y + u * 0.05, u * 0.9, u * 0.25, 0, 0, TAU); g.fill();
  const lw = Math.max(1.5, u * 0.06), top = y - u * 3.1;
  inked(g, "#8d8174", lw, (c) => { c.moveTo(x - u * 0.28, y); c.quadraticCurveTo(x - u * 0.2, y - u * 1.6, x - u * 0.1, top); c.lineTo(x + u * 0.12, top + u * 0.1); c.quadraticCurveTo(x + u * 0.2, y - u * 1.6, x + u * 0.3, y); c.closePath(); });
  g.strokeStyle = "rgba(90,75,60,0.6)"; g.lineWidth = lw * 0.6; for (const k of [0.3, 0.55, 0.8]) { g.beginPath(); g.moveTo(x - u * 0.12, y - u * 3 * k); g.lineTo(x + u * 0.05, y - u * 3 * k - u * 0.25); g.stroke(); }
  g.strokeStyle = "#7a6e62"; g.lineCap = "round";
  for (const [k, s, len, w] of [[0.55, -1, 1.0, 0.11], [0.7, 1, 0.9, 0.1], [0.85, -1, 0.7, 0.08], [0.95, 1, 0.55, 0.07]]) {
    const bx = x + s * u * 0.05, by = y - u * 3 * k; g.lineWidth = u * w + lw; g.strokeStyle = THEME.ink; g.beginPath(); g.moveTo(bx, by); g.quadraticCurveTo(bx + s * u * len * 0.6, by - u * 0.2, bx + s * u * len, by - u * 0.55); g.stroke();
    g.lineWidth = u * w; g.strokeStyle = "#8d8174"; g.stroke();
    g.lineWidth = u * w * 0.6 + lw; g.strokeStyle = THEME.ink; g.beginPath(); g.moveTo(bx + s * u * len * 0.6, by - u * 0.25); g.lineTo(bx + s * u * len * 0.75, by - u * 0.75); g.stroke(); g.lineWidth = u * w * 0.6; g.strokeStyle = "#8d8174"; g.stroke(); }
  for (const [hx, hy] of [[0.0, 1.3], [0.05, 2.1]]) { g.fillStyle = "#3a2e24"; g.beginPath(); g.ellipse(x + hx * u, y - hy * u, u * 0.07, u * 0.09, 0, 0, TAU); g.fill(); }   // 딱따구리 구멍
  if (!behind && S.me && S.me.ddTree && S.me.ddTree[0] === r.id) {   // 쪼는 딱따구리
    const now = performance.now(), peck = Math.sin(now / 55) > 0.3 ? u * 0.05 : 0, bx = x + u * 0.28 + peck, by = y - u * 1.75;
    inked(g, "#2a2a2a", lw * 0.6, (c) => c.ellipse(bx + u * 0.12, by + u * 0.05, u * 0.12, u * 0.24, -0.15, 0, TAU));
    g.fillStyle = "#f4f0e6"; g.beginPath(); g.ellipse(bx + u * 0.08, by + u * 0.1, u * 0.05, u * 0.12, -0.15, 0, TAU); g.fill();
    inked(g, "#2a2a2a", lw * 0.6, (c) => c.arc(bx + u * 0.08, by - u * 0.2, u * 0.09, 0, TAU));
    g.fillStyle = "#d8342a"; g.beginPath(); g.arc(bx + u * 0.1, by - u * 0.27, u * 0.06, 0, TAU); g.fill();
    g.strokeStyle = "#5a4a30"; g.lineWidth = lw * 0.8; g.beginPath(); g.moveTo(bx + u * 0.01, by - u * 0.2); g.lineTo(bx - u * 0.12, by - u * 0.18); g.stroke();
    if (Math.sin(now / 900) > 0.2) { g.fillStyle = "rgba(60,50,40,0.75)"; g.font = `bold ${Math.round(u * 0.32)}px sans-serif`; g.fillText("또르르륵", bx + u * 0.3, by - u * 0.4); }
  }
  g.restore();
  if (dist(r.x, r.y, S.pos.x, S.pos.y) < 3 && r.amt > 0) { ctx.strokeStyle = THEME.ink; ctx.lineCap = "round"; for (let i = 0; i < r.amt; i++) { const a = i * 1.7, bx = x + Math.cos(a) * u * 0.9, by = y + Math.sin(a) * u * 0.35 + u * 0.2; ctx.lineWidth = u * 0.14 + 2; ctx.strokeStyle = THEME.ink; ctx.beginPath(); ctx.moveTo(bx - u * 0.35, by); ctx.lineTo(bx + u * 0.35, by - u * 0.08); ctx.stroke(); ctx.lineWidth = u * 0.14; ctx.strokeStyle = "#8d8174"; ctx.stroke(); } }
}
function drawXmasTree(r, x, y, u, lit) {   // 성탄 트리 (448장): 층층 소나무에 한지 고리 사슬, 빨강·금빛 방울, 꼭대기 별. 촛불을 달면 밤에 반짝인다
  const g = ctx, lw = Math.max(1, u * 0.04), now = performance.now(), R = 2.21, base = -2.7, top = -7.2, snap = S.snaps && S.snaps[S.snaps.length - 1], dark = snap ? snap.dark : 0;
  for (let t = 0; t < 4; t++) {   // 층마다 처진 고리 사슬
    const k = t / 4, y0 = y + u * lerp(base, top, k) - u * 0.25, w = u * R * (1 - k * 0.62) * 0.85;
    g.strokeStyle = THEME.ink; g.lineWidth = lw * 2.6; g.beginPath(); g.moveTo(x - w, y0 - u * 0.5); g.quadraticCurveTo(x, y0 + u * 0.15, x + w, y0 - u * 0.75); g.stroke();
    const n = 5 + (3 - t) * 2;
    for (let i = 0; i <= n; i++) { const s = i / n, px = x - w + 2 * w * s, py = (1 - s) * (1 - s) * (y0 - u * 0.5) + 2 * (1 - s) * s * (y0 + u * 0.15) + s * s * (y0 - u * 0.75);
      g.fillStyle = ["#f4ecd8", "#e8c44a", "#d9534a"][(i + t) % 3]; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.6; g.beginPath(); g.ellipse(px, py, u * 0.11, u * 0.08, (i % 2 ? 0.6 : -0.6), 0, TAU); g.fill(); g.stroke(); }
    for (let i = 0; i < 3 - (t > 1 ? 1 : 0); i++) {   // 방울
      const bx = x + (hash(r.id, 400 + t * 7 + i) - 0.5) * w * 1.4, by = y0 - u * (0.75 + hash(r.id, 420 + t * 7 + i) * 0.9), bs = u * 0.17;
      g.fillStyle = i % 2 ? "#e0b030" : "#c8302e"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.8; g.beginPath(); g.arc(bx, by, bs, 0, TAU); g.fill(); g.stroke();
      g.fillStyle = "rgba(255,255,255,0.75)"; g.beginPath(); g.arc(bx - bs * 0.35, by - bs * 0.35, bs * 0.3, 0, TAU); g.fill();
    }
    if (lit) for (let i = 0; i < 3; i++) {   // 촛불
      const cx = x + (i - 1) * w * 0.6, cy = y0 - u * (0.3 + (i === 1 ? 0.35 : 0)), fl = 0.75 + 0.25 * Math.sin(now / 130 + r.id + i * 2 + t);
      if (dark > 0.25) { const gr = g.createRadialGradient(cx, cy - u * 0.25, 0, cx, cy - u * 0.25, u * 0.9 * fl); gr.addColorStop(0, `rgba(255,220,130,${0.55 * dark})`); gr.addColorStop(1, "rgba(255,200,100,0)"); g.fillStyle = gr; g.beginPath(); g.arc(cx, cy - u * 0.25, u * 0.9 * fl, 0, TAU); g.fill(); }
      g.fillStyle = "#f6efe0"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.6; g.fillRect(cx - u * 0.05, cy - u * 0.12, u * 0.1, u * 0.22); g.strokeRect(cx - u * 0.05, cy - u * 0.12, u * 0.1, u * 0.22);
      g.fillStyle = "#ffcf4a"; g.beginPath(); g.ellipse(cx, cy - u * 0.2, u * 0.05, u * 0.1 * fl, 0, 0, TAU); g.fill();
    }
  }
  const sy = y - u * 8.2, ss = u * (0.42 + (lit && dark > 0.25 ? 0.05 * Math.sin(now / 300) : 0));   // 꼭대기 한지 별
  if (dark > 0.25 && lit) { const gr = g.createRadialGradient(x, sy, 0, x, sy, ss * 3); gr.addColorStop(0, `rgba(255,236,150,${0.6 * dark})`); gr.addColorStop(1, "rgba(255,236,150,0)"); g.fillStyle = gr; g.beginPath(); g.arc(x, sy, ss * 3, 0, TAU); g.fill(); }
  g.fillStyle = "#f2c83a"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 1.2; g.beginPath();
  for (let i = 0; i < 10; i++) { const a = -Math.PI / 2 + i * Math.PI / 5, rr = i % 2 ? ss * 0.45 : ss; g.lineTo(x + Math.cos(a) * rr, sy + Math.sin(a) * rr); }
  g.closePath(); g.fill(); g.stroke();
}
function isWillow(r) { return r.kind === "tree" && Math.floor(hash(r.id, 3) * 4) !== 3 && Math.abs(r.x - riverX(r.y)) - riverW(r.y) / 2 <= ((S.balance || {})["bd.river"] ?? 25); }
function drawWillow(r, x, y, u) {   // 물가 버드나무 (265장): 가지 끝에서 낭창낭창 늘어진 실가지. 봄엔 연둣빛 새순, 여름 초록, 가을 노랑, 겨울엔 잎 없는 갈색 실
  const g = ctx, lw = lineW(u), se = S.wx && S.wx.season, now = performance.now();
  const col = se === "봄" ? "#b8d860" : se === "여름" ? "#6f9a3a" : se === "가을" ? "#d8b84a" : "#8a6e4e";
  const n = 12;
  for (let i = 0; i < n; i++) {
    const k = i / (n - 1), sx = x + (k - 0.5) * u * 3.4, top = y - u * (2.3 + 0.9 * Math.sin(k * Math.PI)), len = u * (1.5 + 0.8 * hash(r.id, 30 + i)) * (0.75 + 0.25 * Math.sin(k * Math.PI));
    const sway = Math.sin(now / 900 + i * 0.7 + r.id) * u * 0.08;
    g.strokeStyle = "rgba(40,30,20,0.55)"; g.lineWidth = lw * 1.3; g.beginPath(); g.moveTo(sx, top); g.quadraticCurveTo(sx + sway * 0.5, top + len * 0.5, sx + sway, top + len); g.stroke();
    g.strokeStyle = col; g.lineWidth = lw * 0.8; g.beginPath(); g.moveTo(sx, top); g.quadraticCurveTo(sx + sway * 0.5, top + len * 0.5, sx + sway, top + len); g.stroke();
    if (se !== "겨울") { g.fillStyle = col; for (let j = 1; j <= 3; j++) { const f = j / 4, lx = sx + sway * f * f, ly = top + len * f; g.beginPath(); g.ellipse(lx + (j % 2 ? u * 0.04 : -u * 0.04), ly, u * 0.035, u * 0.09, j % 2 ? 0.5 : -0.5, 0, TAU); g.fill(); } }
    if (se === "봄" && i % 3 === 1) { g.fillStyle = "#f4f0d8"; g.beginPath(); g.arc(sx + sway, top + len + u * 0.04, u * 0.05, 0, TAU); g.fill(); }   // 버들강아지
  }
}
function drawOtScore(r, x, y, u) {   // 옻나무: 줄기에 비스듬한 칼금 여럿, 금마다 우윳빛·검은 옻진이 맺혀 흘러내린다
  const g = ctx, lw = lineW(u), summer = S.wx && S.wx.season === "여름";
  for (let i = 0; i < 4; i++) { const cy = y - u * (0.35 + i * 0.3), cx = x + (i % 2 ? 0.04 : -0.04) * u;
    g.strokeStyle = THEME.ink; g.lineWidth = lw * 1.1; g.beginPath(); g.moveTo(cx - u * 0.14, cy - u * 0.05); g.lineTo(cx + u * 0.14, cy + u * 0.05); g.stroke();
    g.strokeStyle = "#e9dcc0"; g.lineWidth = lw * 0.5; g.beginPath(); g.moveTo(cx - u * 0.12, cy - u * 0.03); g.lineTo(cx + u * 0.12, cy + u * 0.05); g.stroke();
    if (summer) { g.fillStyle = i % 2 ? "#2a1a14" : "#efe6cf"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.4; g.beginPath(); g.ellipse(cx + u * 0.1, cy + u * 0.12, u * 0.035, u * 0.07, 0, 0, TAU); g.fill(); g.stroke(); } }
}

function drawDaraeVine(r, x, y, u) {   // 줄기를 휘감아 오르는 덩굴, 가지 끝에서 늘어진 줄기와 하트꼴 잎. 가을엔 검붉은 머루 송이와 연둣빛 다래가 매달린다
  const g = ctx, lw = lineW(u), autumn = S.wx && S.wx.season === "가을", winter = S.wx && S.wx.season === "겨울", vine = winter ? "#7a6248" : "#4f6e26";
  g.strokeStyle = THEME.ink; g.lineWidth = lw * 2.2; const coil = () => { g.beginPath(); g.moveTo(x - u * 0.22, y + u * 0.02); for (let i = 1; i <= 6; i++) { const k = i / 6, s = (i % 2 ? 1 : -1); g.quadraticCurveTo(x + s * u * 0.36, y - u * (k - 0.08) * 1.7, x - s * u * 0.2, y - u * k * 1.7); } g.stroke(); };
  coil(); g.strokeStyle = vine; g.lineWidth = lw * 1.3; coil();
  const strands = [[-0.85, -2.0, -0.95], [0.9, -2.05, -0.85], [0.35, -2.1, -1.0]];
  for (const [dx, top, end] of strands) {   // 가지 끝에서 늘어진 덩굴
    const sx = x + dx * u; g.strokeStyle = THEME.ink; g.lineWidth = lw * 1.6; g.beginPath(); g.moveTo(sx, y + top * u); g.quadraticCurveTo(sx + u * 0.12, y + (top + end) / 2 * u, sx - u * 0.04, y + end * u); g.stroke();
    g.strokeStyle = vine; g.lineWidth = lw * 0.9; g.beginPath(); g.moveTo(sx, y + top * u); g.quadraticCurveTo(sx + u * 0.12, y + (top + end) / 2 * u, sx - u * 0.04, y + end * u); g.stroke();
    if (!winter) for (const f of [0.3, 0.7]) { const lx = sx + u * (f < 0.5 ? 0.13 : -0.1), ly = y + (top + (end - top) * f) * u; g.fillStyle = autumn ? "#c08a2a" : "#6f9a3a"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.6; g.beginPath(); g.ellipse(lx, ly, u * 0.14, u * 0.1, f < 0.5 ? 0.5 : -0.5, 0, TAU); g.fill(); g.stroke(); }
  }
  if (!winter) for (const [dx, dy, a] of [[0.3, -0.45, 0.4], [-0.32, -0.85, -0.5], [0.3, -1.2, 0.6]]) { const lx = x + dx * u, ly = y + dy * u; g.fillStyle = autumn ? "#c08a2a" : "#6f9a3a"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.6; g.beginPath(); g.ellipse(lx, ly, u * 0.15, u * 0.1, a, 0, TAU); g.fill(); g.stroke(); }
  if (!autumn) return;
  const grape = (cx, cy) => { for (const [ox, oy] of [[-0.08, 0.04], [0.08, 0.04], [0, 0.13], [-0.09, 0.2], [0.08, 0.2], [0, 0.29], [0, 0.38]]) { g.fillStyle = "#3e2347"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.45; g.beginPath(); g.arc(cx + ox * u, cy + oy * u, u * 0.075, 0, TAU); g.fill(); g.stroke(); g.fillStyle = "rgba(255,255,255,0.4)"; g.beginPath(); g.arc(cx + ox * u - u * 0.025, cy + oy * u - u * 0.025, u * 0.02, 0, TAU); g.fill(); } };
  const kiwi = (cx, cy) => { for (const [ox, oy] of [[-0.07, 0], [0.08, 0.04]]) { g.fillStyle = "#a6c860"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.5; g.beginPath(); g.ellipse(cx + ox * u, cy + oy * u, u * 0.08, u * 0.11, 0, 0, TAU); g.fill(); g.stroke(); } };
  grape(x - 0.89 * u, y - 0.95 * u); grape(x + 0.31 * u, y - 1.0 * u); kiwi(x + 0.86 * u, y - 0.8 * u); kiwi(x - 0.75 * u, y - 1.55 * u); grape(x + 0.95 * u, y - 1.5 * u);
}
function drawWaspNest(r, x, y, u, now) {   // 가지에 매달린 회색 종이 말벌집, 겹겹 무늬, 아래 구멍, 낮엔 말벌이 맴돈다
  const g = ctx, lw = lineW(u), nx = x + u * 0.55, ny = y - u * 1.9; u *= 1.45;
  g.strokeStyle = THEME.ink; g.lineWidth = lw; g.beginPath(); g.moveTo(nx, ny - u * 0.55); g.lineTo(nx - u * 0.05, ny - u * 0.8); g.stroke();
  inked(g, "#b9b2a2", lw, (c) => { c.moveTo(nx, ny - u * 0.55); c.bezierCurveTo(nx + u * 0.45, ny - u * 0.5, nx + u * 0.42, ny + u * 0.35, nx, ny + u * 0.42); c.bezierCurveTo(nx - u * 0.42, ny + u * 0.35, nx - u * 0.45, ny - u * 0.5, nx, ny - u * 0.55); });
  g.strokeStyle = "rgba(110,100,85,0.75)"; g.lineWidth = Math.max(1, u * 0.03); g.beginPath();
  for (const k of [-0.3, -0.1, 0.1, 0.27]) { const w = u * 0.38 * Math.sqrt(Math.max(0.1, 1 - (k / 0.5) ** 2)); g.moveTo(nx - w, ny + k * u); g.quadraticCurveTo(nx, ny + k * u + u * 0.08, nx + w, ny + k * u); }
  g.stroke();
  g.fillStyle = "#3a2e22"; g.beginPath(); g.ellipse(nx, ny + u * 0.36, u * 0.08, u * 0.04, 0, 0, TAU); g.fill();
  if (((S.snaps[S.snaps.length - 1] || {}).dark || 0) < 0.35) for (let i = 0; i < 4; i++) { const t = now / 380 + i * 1.6, bx = nx + Math.cos(t) * u * (0.55 + 0.1 * i), by = ny + Math.sin(t * 1.3) * u * 0.35;
    g.fillStyle = "#e0a21a"; g.strokeStyle = THEME.ink; g.lineWidth = Math.max(1, u * 0.02); g.beginPath(); g.ellipse(bx, by, u * 0.07, u * 0.04, t, 0, TAU); g.fill(); g.stroke();
    g.fillStyle = "rgba(255,255,255,0.75)"; g.beginPath(); g.ellipse(bx, by - u * 0.05, u * 0.05, u * 0.025, 0, 0, TAU); g.fill(); }
}

function drawCicada(r, x, y, u) {   // 여름 나무줄기에 붙은 매미 + 맴맴 소리결, 밑동엔 허물
  const g = ctx, lw = Math.max(1, u * 0.04), t = performance.now() / 1000, cx = x + u * 0.3, cy = y - u * (1.25 + hash(r.id, 23) * 0.4), s = u * 0.46;
  g.save(); g.translate(cx, cy);
  g.fillStyle = "rgba(205,225,232,0.8)"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 1.1;   // 투명한 날개 둘
  for (const sd of [-1, 1]) { g.beginPath(); g.ellipse(sd * s * 0.32, s * 0.55, s * 0.28, s * 0.85, sd * 0.18, 0, TAU); g.fill(); g.stroke();
    g.strokeStyle = "rgba(60,50,40,0.45)"; g.beginPath(); g.moveTo(sd * s * 0.25, s * 0.0); g.lineTo(sd * s * 0.42, s * 1.2); g.moveTo(sd * s * 0.3, s * 0.4); g.lineTo(sd * s * 0.55, s * 0.9); g.stroke(); g.strokeStyle = THEME.ink; }
  g.lineWidth = lw * 1.3; g.fillStyle = "#3a2c18"; g.beginPath(); g.ellipse(0, s * 0.25, s * 0.3, s * 0.62, 0, 0, TAU); g.fill(); g.stroke();   // 몸통
  g.fillStyle = "#5e4a2a"; g.beginPath(); g.ellipse(0, -s * 0.38, s * 0.36, s * 0.22, 0, 0, TAU); g.fill(); g.stroke();   // 머리
  g.fillStyle = "#9fc070"; for (const sd of [-1, 1]) { g.beginPath(); g.arc(sd * s * 0.3, -s * 0.42, s * 0.09, 0, TAU); g.fill(); }   // 겹눈
  g.strokeStyle = "#e8d8a0"; g.lineWidth = lw * 0.6; g.beginPath(); for (let k = 0; k < 3; k++) { g.moveTo(-s * 0.2, s * (0.15 + k * 0.2)); g.lineTo(s * 0.2, s * (0.15 + k * 0.2)); } g.stroke();   // 배 마디
  g.restore();
  const sn = S.snaps && S.snaps[S.snaps.length - 1];
  if (!(sn && sn.night)) {   // 맴맴: 떨리는 소리결 (밤엔 조용)
    const k = (t * 1.6 + r.id * 0.37) % 1;
    g.save(); g.strokeStyle = THEME.ink; g.lineCap = "round";
    for (let i = 0; i < 3; i++) { const q = (k + i / 3) % 1, rad = u * (0.6 + q * 1.1); g.globalAlpha = 0.7 * (1 - q); g.lineWidth = lw * 2.2; g.beginPath(); g.arc(cx + u * 0.2, cy - u * 0.05, rad, -0.8, 0.3); g.stroke(); }
    g.restore();
  }
  if (hash(r.id, 29) < 0.6) {   // 밑동 허물: 등이 갈라진 호박색 빈 껍데기
    const hx = x - u * 0.42, hy = y - u * 0.35, hs = u * 0.24;
    g.save(); g.fillStyle = "rgba(196,140,60,0.85)"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.6; g.beginPath(); g.ellipse(hx, hy, hs * 0.7, hs * 1.1, 0.2, 0, TAU); g.fill(); g.stroke();
    g.strokeStyle = "#7a4e1e"; g.beginPath(); g.moveTo(hx, hy - hs); g.lineTo(hx + hs * 0.1, hy); g.stroke(); g.restore();
  }
}

// 칠석 (183장): 밤하늘 위쪽을 가로지르는 은하수, 그 위에 까막까치가 날개를 맞대어 놓은 무지개 모양 다리, 양 끝에 견우성·직녀성
function drawEclipse(depth, now) {   // 일식 (216장): 화면 위 하늘에 해, 검은 불개 그림자가 해를 덮어 가고, 가장 깊으면 해무리가 번진다
  const g = ctx, cx = W * 0.5, cy = H * 0.13, r = Math.min(W, H) * 0.06;
  g.save();
  const glow = g.createRadialGradient(cx, cy, r * 0.8, cx, cy, r * (2.2 + depth * 1.4));
  glow.addColorStop(0, `rgba(255,240,200,${0.55 + depth * 0.3})`); glow.addColorStop(1, "rgba(255,240,200,0)");
  g.fillStyle = glow; g.beginPath(); g.arc(cx, cy, r * (2.2 + depth * 1.4), 0, TAU); g.fill();
  g.fillStyle = "#ffd25a"; g.strokeStyle = "#7a4a10"; g.lineWidth = Math.max(2, r * 0.06);
  g.beginPath(); g.arc(cx, cy, r, 0, TAU); g.fill(); g.stroke();
  const off = (1 - depth) * r * 1.9;
  g.fillStyle = "#1c1410"; g.beginPath(); g.arc(cx + off, cy - off * 0.25, r * 0.98, 0, TAU); g.fill();   // 불개가 문 자리
  if (depth > 0.75) { g.strokeStyle = `rgba(255,250,230,${(depth - 0.75) * 3})`; g.lineWidth = Math.max(1, r * 0.05); for (let k = 0; k < 16; k++) { const a = k * TAU / 16 + now / 4000; g.beginPath(); g.moveTo(cx + Math.cos(a) * r * 1.08, cy + Math.sin(a) * r * 1.08); g.lineTo(cx + Math.cos(a) * r * (1.4 + 0.25 * Math.sin(now / 300 + k)), cy + Math.sin(a) * r * (1.4 + 0.25 * Math.sin(now / 300 + k))); g.stroke(); } }
  // 불개: 그림자 위에 작은 개 얼굴 실루엣 (두 귀와 빛나는 눈)
  const dx = cx + off, dy = cy - off * 0.25;
  g.fillStyle = "#1c1410"; for (const s of [-1, 1]) { g.beginPath(); g.moveTo(dx + s * r * 0.45, dy - r * 0.75); g.lineTo(dx + s * r * 0.75, dy - r * 1.25); g.lineTo(dx + s * r * 0.85, dy - r * 0.6); g.fill(); }
  g.beginPath(); g.ellipse(dx - r * 0.78, dy + r * 0.12, r * 0.42, r * 0.26, -0.15, 0, TAU); g.fill();   // 주둥이: 해를 무는 쪽
  g.fillStyle = "#fff6e0"; for (const k of [0, 1, 2]) { const tx = dx - r * (1.0 - k * 0.16); g.beginPath(); g.moveTo(tx, dy + r * 0.2); g.lineTo(tx + r * 0.06, dy + r * 0.34); g.lineTo(tx + r * 0.12, dy + r * 0.2); g.fill(); }   // 이빨
  g.fillStyle = `rgba(255,90,40,${0.5 + 0.4 * Math.sin(now / 200)})`; for (const s of [-1, 1]) { g.beginPath(); g.arc(dx + s * r * 0.3 - r * 0.15, dy - r * 0.2, r * 0.08, 0, TAU); g.fill(); }
  g.font = `bold ${Math.round(r * 0.42)}px sans-serif`; g.textAlign = "center"; g.fillStyle = "#fff3d8"; g.strokeStyle = "rgba(40,20,10,0.8)"; g.lineWidth = 4;
  g.strokeText("불개가 해를 물었다!", cx, cy + r * 2.0); g.fillText("불개가 해를 물었다!", cx, cy + r * 2.0);
  g.restore();
}

function drawEveningSmoke(list, toX, toY, u, now, darkness) {   // 저녁연기 (286장): 집 곁 불에서 노을빛 연기가 하늘로 가늘게 피어오른다
  const g = ctx, H = u * 26, W = ctx.canvas.width;
  g.save(); g.lineCap = "round";
  for (const [sx, sy] of list) {
    const bx = toX(sx), by = toY(sy) - u * 0.6;
    if (bx < -u * 12 || bx > W + u * 12 || by < -u * 2 || by - H > ctx.canvas.height) continue;
    const seed = (sx * 13.1 + sy * 7.7) % 6.28;
    for (let k = 0; k < 14; k++) {
      const t = ((now / 2600 + k / 14) % 1), y = by - t * H, sway = Math.sin(seed + t * 4 + now / 1700) * u * (0.3 + t * 2.4) + t * t * u * 4;
      const r = u * (0.35 + t * 1.6), al = (1 - t) * (0.32 - darkness * 0.12);
      if (al <= 0) continue;
      g.fillStyle = `rgba(${200 + Math.round(30 * (1 - t))},${190 + Math.round(10 * t)},${185 + Math.round(20 * t)},${al.toFixed(3)})`;
      g.beginPath(); g.ellipse(bx + sway, y, r, r * 0.75, 0, 0, TAU); g.fill();
    }
  }
  g.restore();
}
function drawMeteors(now, darkness) {   // 별똥별 (279장): 밤하늘을 금빛 줄이 비스듬히 긋고 사라진다
  const g = ctx, a = Math.min(1, (darkness - 0.5) / 0.3);
  if (a <= 0) return;
  g.save(); g.globalCompositeOperation = "lighter"; g.lineCap = "round";
  for (let i = 0; i < 6; i++) {
    const period = 1800 + hash(i, 91) * 2600, ph = ((now + hash(i, 92) * period) % period) / period;
    if (ph > 0.35) continue;
    const k = ph / 0.35, sx = hash(Math.floor((now + hash(i, 92) * period) / period), 93 + i) * W, sy = H * (0.05 + hash(Math.floor((now + hash(i, 92) * period) / period), 97 + i) * 0.3);
    const len = Math.min(W, H) * 0.22, hx = sx - len * k * 1.2, hy = sy + len * k * 0.7;
    const grd = g.createLinearGradient(hx + len * 0.6, hy - len * 0.35, hx, hy);
    grd.addColorStop(0, "rgba(255,230,160,0)"); grd.addColorStop(1, `rgba(255,240,200,${0.9 * a * (1 - k * 0.6)})`);
    g.strokeStyle = grd; g.lineWidth = 2; g.beginPath(); g.moveTo(hx + len * 0.6, hy - len * 0.35); g.lineTo(hx, hy); g.stroke();
    g.fillStyle = `rgba(255,250,230,${a * (1 - k * 0.5)})`; g.beginPath(); g.arc(hx, hy, 2.2, 0, TAU); g.fill();
  }
  g.restore();
}
function drawOjakgyo(now, darkness) {
  const g = ctx, a = Math.min(1, (darkness - 0.3) / 0.4), w = W, top = H * 0.16, band = H * 0.09;
  g.save(); g.globalAlpha = a;
  const yAt = (x) => top + band * 1.2 + (x / w - 0.5) * band * 0.6;
  g.globalCompositeOperation = "lighter";
  for (let k = 0; k < 3; k++) { g.fillStyle = `rgba(160,180,240,${0.13 - k * 0.035})`; g.beginPath(); g.moveTo(0, yAt(0) - band * (1 + k * 0.5)); g.lineTo(w, yAt(w) - band * (1 + k * 0.5)); g.lineTo(w, yAt(w) + band * (1 + k * 0.5)); g.lineTo(0, yAt(0) + band * (1 + k * 0.5)); g.closePath(); g.fill(); }
  for (let i = 0; i < 160; i++) { const x = hash(i, 71) * w, y = yAt(x) + (hash(i, 72) - 0.5) * band * 2.4, tw = 0.55 + 0.45 * Math.sin(now / (400 + hash(i, 73) * 900) + i); g.fillStyle = `rgba(235,240,255,${0.65 * tw})`; g.fillRect(x, y, 1 + hash(i, 74) * 1.6, 1 + hash(i, 74) * 1.6); }
  const x0 = w * 0.3, x1 = w * 0.7, star = (x, y, c) => { const r = 9; const gr = g.createRadialGradient(x, y, 0, x, y, r * 2.4); gr.addColorStop(0, c); gr.addColorStop(1, "rgba(0,0,0,0)"); g.fillStyle = gr; g.beginPath(); g.arc(x, y, r * 2.4, 0, TAU); g.fill(); g.fillStyle = "#fffef0"; g.beginPath(); for (let q = 0; q < 8; q++) { const ang = q / 8 * TAU, rr = q % 2 ? r * 0.35 : r; g.lineTo(x + Math.cos(ang) * rr, y + Math.sin(ang) * rr); } g.closePath(); g.fill(); };
  star(x0, yAt(x0) + band * 0.55, "rgba(255,230,160,0.8)");   // 견우성
  star(x1, yAt(x1) - band * 0.55, "rgba(190,220,255,0.8)");   // 직녀성
  g.globalCompositeOperation = "source-over";
  const n = 17, ax = x0 + 14, bx = x1 - 14, ay = yAt(x0) + band * 0.55, by = yAt(x1) - band * 0.55, arc = band * 0.9;
  for (let i = 0; i < n; i++) {
    const t = (i + 0.5) / n, x = ax + (bx - ax) * t, y = ay + (by - ay) * t - Math.sin(t * Math.PI) * arc, s = 7 + Math.sin(t * Math.PI) * 2, fl = Math.sin(now / 220 + i * 0.9) * s * 0.35, magpie = i % 3 !== 1;
    g.lineCap = "round"; g.lineJoin = "round";
    for (const [c, lw] of [["#1a1712", s * 0.5], [magpie ? "#2c3440" : "#24211d", s * 0.28]]) { g.strokeStyle = c; g.lineWidth = lw; g.beginPath(); g.moveTo(x - s * 1.25, y - fl); g.quadraticCurveTo(x - s * 0.5, y - s * 0.45, x, y); g.quadraticCurveTo(x + s * 0.5, y - s * 0.45, x + s * 1.25, y - fl); g.stroke(); }
    g.fillStyle = "#1e1b18"; g.beginPath(); g.ellipse(x, y + s * 0.1, s * 0.28, s * 0.45, 0, 0, TAU); g.fill();
    if (magpie) { g.fillStyle = "#f4f4f0"; g.beginPath(); g.ellipse(x, y + s * 0.2, s * 0.16, s * 0.24, 0, 0, TAU); g.fill(); g.strokeStyle = "rgba(240,240,236,0.9)"; g.lineWidth = s * 0.14; g.beginPath(); g.moveTo(x - s * 0.95, y - fl * 0.8 - s * 0.05); g.lineTo(x - s * 0.55, y - s * 0.3); g.moveTo(x + s * 0.95, y - fl * 0.8 - s * 0.05); g.lineTo(x + s * 0.55, y - s * 0.3); g.stroke(); }
  }
  g.restore();
}

// 고추잠자리 (184장): 빨간 가는 몸통에 투명한 날개 넷, 멈칫멈칫 맴돈다. 비가 오려면 풀끝에 닿을 듯 낮게
function drawDragonflies(jj, toX, toY, u, now) {
  const g = ctx;
  for (const [id, fx, fy, n, low] of jj) {
    const bx = toX(fx), by = toY(fy); if (!onScreen(bx, by, u * 6)) continue;
    for (let i = 0; i < n; i++) {
      const t = now / 1000, ph = id * 1.7 + i * 2.3, hop = Math.floor(t * 0.8 + hash(id, i)), jx = (hash(hop, i * 7 + id) - 0.5), jy = (hash(hop, i * 7 + id + 3) - 0.5);
      const ox = Math.cos(ph + t * 0.25) * u * 2.2 + jx * u * 1.4, oy = Math.sin(ph * 1.3 + t * 0.2) * u * 1.0 + jy * u * 0.7, lift = u * (low ? 0.6 : 3.2) + Math.sin(t * 2 + ph) * u * 0.12;
      const x = bx + ox, y = by + oy - lift, s = u * 0.42, ang = Math.atan2(Math.sin(ph + t * 0.25 + 1.57), Math.cos(ph + t * 0.25 + 1.57)) * 0.3 + (jx - 0.0) * 0.8;
      g.save(); g.fillStyle = "rgba(20,30,20,0.12)"; g.beginPath(); g.ellipse(bx + ox, by + oy, s * 0.7, s * 0.22, 0, 0, TAU); g.fill(); g.restore();
      g.save(); g.translate(x, y); g.rotate(ang);
      const fl = Math.sin(now / 35 + i) * 0.25;
      g.fillStyle = "rgba(230,240,245,0.6)"; g.strokeStyle = "rgba(40,40,40,0.55)"; g.lineWidth = Math.max(0.6, s * 0.05);
      for (const [wx, wy, rot] of [[-0.55, -0.18, -0.25 + fl], [-0.5, 0.2, 0.25 - fl], [0.55, -0.18, 0.25 - fl], [0.5, 0.2, -0.25 + fl]]) { g.beginPath(); g.ellipse(wx * s, wy * s, s * 0.55, s * 0.13, rot, 0, TAU); g.fill(); g.stroke(); }
      g.strokeStyle = THEME.ink; g.lineWidth = s * 0.2; g.lineCap = "round"; g.beginPath(); g.moveTo(0, -s * 0.2); g.lineTo(0, s * 1.1); g.stroke();
      g.strokeStyle = "#d8342a"; g.lineWidth = s * 0.12; g.stroke();
      g.fillStyle = "#c22a22"; g.strokeStyle = THEME.ink; g.lineWidth = Math.max(0.6, s * 0.06); g.beginPath(); g.ellipse(0, -s * 0.05, s * 0.13, s * 0.22, 0, 0, TAU); g.fill(); g.stroke();
      g.fillStyle = "#8a1e18"; g.beginPath(); g.arc(0, -s * 0.3, s * 0.14, 0, TAU); g.fill(); g.stroke();
      g.restore();
    }
  }
}

// 단풍 (185장): 물든 나무에서 잎 몇 장이 팔랑이며 떨어지고, 발치에 낙엽이 깔린다
function drawFallingLeaves(r, x, y, u, v) {
  const g = ctx, t = performance.now() / 1000, cols = isEunhaeng(r) ? ["#f2c42e", "#f5d24a", "#e6ac24", "#f2c42e"] : ["#c8452e", "#e0a83a", "#d6702a", "#b83a28"], R = 1.55 + v * 0.22;
  for (let i = 0; i < 7; i++) {   // 발치 낙엽
    const a = hash(r.id, 40 + i) * TAU, d = u * (0.5 + hash(r.id, 50 + i) * R * 0.9);
    g.fillStyle = cols[i % 4]; g.globalAlpha = 0.85; g.beginPath(); g.ellipse(x + Math.cos(a) * d, y + u * 0.15 + Math.sin(a) * d * 0.35, u * 0.13, u * 0.07, a, 0, TAU); g.fill();
  }
  g.globalAlpha = 1;
  for (let i = 0; i < 3; i++) {   // 떨어지는 잎
    const per = 4 + hash(r.id, 60 + i) * 3, k = ((t + hash(r.id, 70 + i) * per) % per) / per, sx = x + (hash(r.id, 80 + i) - 0.5) * u * R * 1.6;
    const lx = sx + Math.sin(k * 9 + i) * u * 0.5, ly = y - u * (2.4 + R * 0.6) * (1 - k) + u * 0.1, s = u * 0.16, rot = Math.sin(k * 12 + i) * 1.2;
    g.save(); g.translate(lx, ly); g.rotate(rot); g.globalAlpha = k > 0.9 ? (1 - k) * 10 : 1;
    g.fillStyle = cols[(i + r.id) % 4]; g.strokeStyle = THEME.ink; g.lineWidth = Math.max(0.6, u * 0.025);
    g.beginPath(); g.moveTo(0, -s); g.quadraticCurveTo(s * 0.9, -s * 0.2, 0, s); g.quadraticCurveTo(-s * 0.9, -s * 0.2, 0, -s); g.fill(); g.stroke();
    g.restore();
  }
}

// 눈사람 (186장): 큰 몸통 위에 작은 머리, 돌 눈·숯 같은 입, 나뭇가지 팔, 짚 목도리. 삐뚤빼뚤 웃는다
function drawSnowman(st, x, y, u, lw, g, now) {
  groundShadow(g, x + u * 0.15, y + u * 0.05, u * 0.9, u * 0.35);
  const tilt = (hash(st[0], 3) - 0.5) * 0.15, wave = Math.sin(now / 900 + st[0]) * 0.06;
  g.save(); g.translate(x, y); g.rotate(tilt);
  g.lineCap = "round";
  for (const sd of [-1, 1]) {   // 나뭇가지 팔
    g.strokeStyle = THEME.ink; g.lineWidth = lw * 2.6; g.beginPath(); g.moveTo(sd * u * 0.45, -u * 1.15); g.lineTo(sd * u * 1.15, -u * (1.6 + (sd > 0 ? wave : 0) * 3)); g.stroke();
    g.strokeStyle = "#7a5228"; g.lineWidth = lw * 1.3; g.stroke();
    g.beginPath(); g.moveTo(sd * u * 0.95, -u * 1.5); g.lineTo(sd * u * 1.1, -u * 1.85); g.stroke();
  }
  blob(g, 0, -u * 0.55, u * 0.72, u * 0.6, "#f6f8fc", lw, 0);   // 몸통
  g.fillStyle = "rgba(160,180,210,0.35)"; g.beginPath(); g.ellipse(u * 0.2, -u * 0.35, u * 0.45, u * 0.35, 0, 0, TAU); g.fill();
  blob(g, 0, -u * 1.45, u * 0.48, u * 0.44, "#fbfcff", lw, 0);   // 머리
  g.fillStyle = "rgba(160,180,210,0.3)"; g.beginPath(); g.ellipse(u * 0.15, -u * 1.33, u * 0.28, u * 0.22, 0, 0, TAU); g.fill();
  inked(g, "#c49a52", lw * 0.8, (c) => { c.moveTo(-u * 0.42, -u * 1.08); c.quadraticCurveTo(0, -u * 0.92, u * 0.42, -u * 1.08); c.lineTo(u * 0.4, -u * 0.98); c.quadraticCurveTo(0, -u * 0.82, -u * 0.4, -u * 0.98); c.closePath(); });   // 짚 목도리
  inked(g, "#c49a52", lw * 0.8, (c) => { c.moveTo(u * 0.25, -u * 1.0); c.lineTo(u * 0.38, -u * 0.62); c.lineTo(u * 0.22, -u * 0.64); c.closePath(); });
  g.fillStyle = "#3a3a3a"; for (const sd of [-1, 1]) { g.beginPath(); g.arc(sd * u * 0.16, -u * 1.55, u * 0.06, 0, TAU); g.fill(); }   // 돌 눈
  g.strokeStyle = "#3a3a3a"; g.lineWidth = lw * 1.1; g.beginPath(); g.arc(0, -u * 1.47, u * 0.18, 0.3, Math.PI - 0.3); g.stroke();   // 웃는 입
  g.fillStyle = "#3a3a3a"; for (const yy of [-0.75, -0.5]) { g.beginPath(); g.arc(0, u * yy, u * 0.05, 0, TAU); g.fill(); }   // 단추
  g.restore();
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 6) worldLabel("눈사람", x, y - u * 2.2, u, "#f3ead8");
}

// 연어 (187장): 강물 위로 은빛 연어가 상류 쪽으로 펄떡 뛰어오르고, 떨어진 자리에 물보라 동그라미
function drawWeb(wb, x, y, u, now) {   // 거미줄 (302장): 나무·덤불 사이 둥근 거미줄에 이슬방울이 햇살에 반짝이고 가운데 거미 한 마리
  if (!onScreen(x, y, u * 4)) return;
  const g = ctx, t = now / 1000, cx = x, cy = y - u * 1.3, R = u * 0.75, n = 8;
  g.save(); g.strokeStyle = "rgba(245,245,240,0.85)"; g.lineWidth = Math.max(0.8, u * 0.025);
  for (let i = 0; i < n; i++) { const a = i / n * TAU; g.beginPath(); g.moveTo(cx, cy); g.lineTo(cx + Math.cos(a) * R * 1.25, cy + Math.sin(a) * R * 1.1); g.stroke(); }   // 날실
  for (let k = 1; k <= 4; k++) { const rr = R * k / 4; g.beginPath(); for (let i = 0; i <= n; i++) { const a = i / n * TAU, px = cx + Math.cos(a) * rr, py = cy + Math.sin(a) * rr * 0.9; if (i) g.quadraticCurveTo(cx + Math.cos(a - Math.PI / n) * rr * 0.86, cy + Math.sin(a - Math.PI / n) * rr * 0.78, px, py); else g.moveTo(px, py); } g.stroke(); }   // 씨실 (안으로 처진 곡선)
  for (let i = 0; i < 14; i++) { const a = i * 2.4, rr = R * (0.3 + (i * 37 % 10) / 14), px = cx + Math.cos(a) * rr, py = cy + Math.sin(a) * rr * 0.9, tw = 0.5 + 0.5 * Math.sin(t * 2.5 + i * 1.7);
    g.fillStyle = `rgba(200,235,255,${0.55 + 0.4 * tw})`; g.beginPath(); g.arc(px, py, u * 0.045, 0, TAU); g.fill(); if (tw > 0.85) { g.fillStyle = "rgba(255,255,255,0.95)"; g.beginPath(); g.arc(px - u * 0.012, py - u * 0.012, u * 0.02, 0, TAU); g.fill(); } }   // 이슬
  g.fillStyle = "#2a2520"; g.beginPath(); g.ellipse(cx, cy + u * 0.03, u * 0.07, u * 0.09, 0, 0, TAU); g.fill(); g.beginPath(); g.arc(cx, cy - u * 0.08, u * 0.045, 0, TAU); g.fill();   // 거미
  g.strokeStyle = "#2a2520"; g.lineWidth = Math.max(0.8, u * 0.02); for (const sd of [-1, 1]) for (const k of [-0.06, 0, 0.06]) { g.beginPath(); g.moveTo(cx, cy + k * u); g.lineTo(cx + sd * u * 0.16, cy + (k - 0.05) * u); g.lineTo(cx + sd * u * 0.2, cy + (k + 0.04) * u); g.stroke(); }
  g.restore();
  if (S.pos && dist(wb[0], wb[1], S.pos.x, S.pos.y) < 6) worldLabel(wb[2] ? "거미줄 · 오늘은 맑다" : "이슬 거미줄", x, y - u * 2.3, u, "#f3ead8");
}

function drawAnts(a, x, y, u, now) {   // 개미 떼 (301장): 흙 둔덕 구멍에서 개미가 줄지어 나온다. 큰비면 흰 알을 물고 한쪽 높은 데로, 보통 비면 구멍 어귀로 흙 알갱이를 물어 나른다
  if (!onScreen(x, y, u * 4)) return;
  const g = ctx, lw = lineW(u), t = now / 1000, storm = !!a[2];
  groundShadow(g, x, y + u * 0.05, u * 0.75, u * 0.2);
  inked(g, "#a07a4a", lw * 0.7, (c) => { c.moveTo(x - u * 0.7, y); c.quadraticCurveTo(x - u * 0.3, y - u * 0.45, x, y - u * 0.42); c.quadraticCurveTo(x + u * 0.35, y - u * 0.45, x + u * 0.7, y); c.closePath(); });   // 흙 둔덕
  g.fillStyle = "#3b2a1a"; g.beginPath(); g.ellipse(x, y - u * 0.3, u * 0.1, u * 0.06, 0, 0, TAU); g.fill();   // 구멍
  g.fillStyle = "rgba(120,90,55,0.7)"; for (const [dx, dy] of [[-0.5, -0.08], [0.45, -0.1], [-0.2, 0.05], [0.25, 0.04], [0.6, 0.02]]) { g.beginPath(); g.arc(x + dx * u, y + dy * u, u * 0.035, 0, TAU); g.fill(); }   // 흙 알갱이
  const n = 9, len = storm ? u * 3.2 : u * 1.6;
  for (let i = 0; i < n; i++) {
    const k = ((t * (storm ? 0.22 : 0.35) + i / n) % 1), s = storm ? k : (i % 2 ? k : 1 - k);
    const px = x + (storm ? s * len * 0.8 : Math.cos(i * 2.1) * s * len * 0.5), py = y - u * 0.3 - (storm ? s * len * 0.55 : Math.sin(i * 2.1) * s * len * 0.25 - s * u * 0.2) + Math.sin(k * 40 + i) * u * 0.03;
    g.fillStyle = "#1f1712"; for (const o of [-0.06, 0, 0.06]) { g.beginPath(); g.arc(px + o * u, py, u * 0.032, 0, TAU); g.fill(); }   // 머리·가슴·배
    if (storm && i % 2 === 0) { g.fillStyle = "#f4efe2"; g.beginPath(); g.ellipse(px + u * 0.12, py - u * 0.02, u * 0.05, u * 0.035, 0, 0, TAU); g.fill(); }   // 흰 알
    else if (!storm && i % 3 === 0) { g.fillStyle = "#8a6a44"; g.beginPath(); g.arc(px + u * 0.1, py, u * 0.03, 0, TAU); g.fill(); }   // 흙 알갱이
  }
  if (S.pos && dist(a[0], a[1], S.pos.x, S.pos.y) < 6) worldLabel(storm && a[3] ? "개미 떼 · 큰비 온다" : a[3] ? "개미 떼 · 곧 비" : "개미 떼", x, y - u * 1.0, u, "#f3ead8");
}

function drawYaksu(wx, wy, x, y, u, now) {   // 약수터 (263장): 이끼 낀 바위 더미 틈의 대롱에서 맑은 물이 졸졸, 아래 돌확에 고여 넘치고 바가지가 걸려 있다
  if (!onScreen(x, y, u * 4)) return;
  const g = ctx, lw = lineW(u), t = now / 1000;
  groundShadow(g, x, y + u * 0.1, u * 1.7, u * 0.45);
  inked(g, "#8f8a80", lw, (c) => { c.moveTo(-u * 1.5 + x, y); c.quadraticCurveTo(-u * 1.6 + x, -u * 1.3 + y, -u * 0.5 + x, -u * 1.7 + y); c.quadraticCurveTo(u * 0.4 + x, -u * 2.1 + y, u * 1.1 + x, -u * 1.4 + y); c.quadraticCurveTo(u * 1.6 + x, -u * 0.6 + y, u * 1.3 + x, y); c.closePath(); });   // 큰 바위
  inked(g, "#a39e93", lw * 0.8, (c) => c.ellipse(x - u * 0.9, y - u * 0.35, u * 0.55, u * 0.4, -0.3, 0, TAU));
  g.fillStyle = "#5f7a34"; for (const [dx, dy, r] of [[-0.8, -1.5, 0.25], [-0.4, -1.75, 0.2], [0.6, -1.55, 0.22], [1.15, -0.9, 0.18], [-1.35, -0.6, 0.16]]) { g.beginPath(); g.arc(x + dx * u, y + dy * u, r * u, 0, TAU); g.fill(); }   // 이끼
  inked(g, "#7d9a4a", lw * 0.6, (c) => rrect(c, x - u * 0.05, y - u * 1.15, u * 0.75, u * 0.14, u * 0.05));   // 대나무 대롱
  const sx = x + u * 0.7, sy = y - u * 1.08;
  g.strokeStyle = "rgba(170,215,235,0.9)"; g.lineWidth = Math.max(1, u * 0.09); g.beginPath(); g.moveTo(sx, sy); g.quadraticCurveTo(sx + u * 0.15, sy + u * 0.3, sx + u * 0.12, y - u * 0.25); g.stroke();   // 떨어지는 물줄기
  g.fillStyle = "rgba(255,255,255,0.85)"; for (let i = 0; i < 3; i++) { const k = ((t * 1.6 + i / 3) % 1); g.beginPath(); g.arc(sx + u * 0.12, sy + k * (y - u * 0.25 - sy), u * 0.04, 0, TAU); g.fill(); }
  inked(g, "#9c978c", lw, (c) => c.ellipse(sx + u * 0.15, y - u * 0.12, u * 0.55, u * 0.22, 0, 0, TAU));   // 돌확
  g.fillStyle = "#8fc6dc"; g.beginPath(); g.ellipse(sx + u * 0.15, y - u * 0.14, u * 0.42, u * 0.14, 0, 0, TAU); g.fill();
  g.strokeStyle = "rgba(255,255,255,0.7)"; g.lineWidth = Math.max(1, u * 0.03); const q = (t * 0.8) % 1; g.beginPath(); g.ellipse(sx + u * 0.12, y - u * 0.14, u * 0.4 * q, u * 0.12 * q, 0, 0, TAU); g.stroke();   // 물결
  inked(g, "#d9b56a", lw * 0.7, (c) => { c.ellipse(x - u * 0.35, y - u * 0.55, u * 0.22, u * 0.15, 0.3, 0, Math.PI); });   // 바가지
  g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.5; g.beginPath(); g.moveTo(x - u * 0.15, y - u * 0.62); g.lineTo(x + u * 0.05, y - u * 0.95); g.stroke();
  if (S.pos && dist(wx, wy, S.pos.x, S.pos.y) < 10) worldLabel(S.me && S.me.yaksuDone ? "약수터 · 오늘 마셨다" : "약수터", x, y - u * 2.5, u, "#f3ead8");
}

function drawOtters(ot, toX, toY, u, now) {   // 수달 (257장): 여울에서 둥글게 헤엄치는 한 쌍. 물 위로 동그란 머리와 수염, 뒤로 물살 V자. 봄엔 둑에 물고기를 죽 늘어놓는다 (달제어)
  const g = ctx, t = now / 1000, [ox, oy, side] = ot, cx = toX(ox), cy = toY(oy);
  if (!onScreen(cx, cy, u * 8)) return;
  if (S.wx && S.wx.season === "봄" && S.me && S.me.otterPickOpen) {   // 둑 위에 가지런히 놓인 물고기
    const bx = toX(ox + side * 3.0), by = toY(oy);
    for (let i = 0; i < 5; i++) { const fx = bx + side * u * 0.15 * (i % 2), fy = by - u * 1.0 + i * u * 0.5, s = u * 0.42;
      g.save(); g.translate(fx, fy); g.rotate(side > 0 ? 0.08 : Math.PI - 0.08);
      inked(g, i % 2 ? "#9fb0b8" : "#b7c3c9", Math.max(1, u * 0.04), (c) => { c.moveTo(-s, 0); c.quadraticCurveTo(0, -s * 0.38, s * 0.8, 0); c.quadraticCurveTo(0, s * 0.38, -s, 0); });
      inked(g, "#8a9aa4", Math.max(1, u * 0.035), (c) => { c.moveTo(-s * 0.95, 0); c.lineTo(-s * 1.3, -s * 0.25); c.lineTo(-s * 1.3, s * 0.25); c.closePath(); });
      g.fillStyle = THEME.ink; g.beginPath(); g.arc(s * 0.5, -s * 0.05, s * 0.06, 0, TAU); g.fill(); g.restore(); }
  }
  for (let k = 0; k < 2; k++) {
    const ph = t * 0.55 + k * 2.6, rx = u * (1.4 + k * 0.6), x = cx + Math.cos(ph) * rx, y = cy + Math.sin(ph) * rx * 0.55, dx = -Math.sin(ph), dy = Math.cos(ph) * 0.55, dl = Math.hypot(dx, dy) || 1;
    const dive = (Math.sin(t * 0.9 + k * 1.7) + 1) / 2; if (dive < 0.06) {   // 잠깐 자맥질: 물방울만
      g.strokeStyle = "rgba(255,255,255,0.7)"; g.lineWidth = Math.max(1, u * 0.05); g.beginPath(); g.ellipse(x, y, u * 0.4, u * 0.15, 0, 0, TAU); g.stroke(); continue; }
    const nx = dx / dl, ny = dy / dl, s = u * 0.55;
    g.strokeStyle = "rgba(255,255,255,0.65)"; g.lineWidth = Math.max(1, u * 0.05); g.beginPath();   // 물살 V
    g.moveTo(x - nx * s * 3.2 - ny * s * 1.4, y - ny * s * 3.2 + nx * s * 1.4); g.lineTo(x - nx * s * 0.6, y - ny * s * 0.6); g.lineTo(x - nx * s * 3.2 + ny * s * 1.4, y - ny * s * 3.2 - nx * s * 1.4); g.stroke();
    g.fillStyle = "rgba(60,40,25,0.55)"; g.beginPath(); g.ellipse(x - nx * s * 1.3, y - ny * s * 1.3, s * 1.2, s * 0.55, Math.atan2(ny, nx), 0, TAU); g.fill();   // 물에 잠긴 몸
    inked(g, "#6b4a2e", Math.max(1, u * 0.05), (c) => { c.arc(x, y - s * 0.2, s, 0, TAU); });   // 머리
    g.fillStyle = "#c9a57a"; g.beginPath(); g.ellipse(x + nx * s * 0.45, y - s * 0.05 + ny * s * 0.3, s * 0.5, s * 0.36, 0, 0, TAU); g.fill();   // 주둥이
    g.fillStyle = THEME.ink; for (const e of [-1, 1]) { g.beginPath(); g.arc(x + nx * s * 0.25 - ny * e * s * 0.42, y - s * 0.4 + nx * e * s * 0.2, s * 0.12, 0, TAU); g.fill(); }
    g.beginPath(); g.arc(x + nx * s * 0.8, y - s * 0.05 + ny * s * 0.5, s * 0.13, 0, TAU); g.fill();   // 코
    g.strokeStyle = "rgba(255,255,255,0.8)"; g.lineWidth = Math.max(0.6, u * 0.02);
    for (const e of [-1, 1]) { g.beginPath(); g.moveTo(x + nx * s * 0.7, y + ny * s * 0.4); g.lineTo(x + nx * s * 0.9 - ny * e * s * 0.9, y + ny * s * 0.5 + nx * e * s * 0.5 + s * 0.1); g.stroke(); }   // 수염
    g.fillStyle = "#6b4a2e"; for (const e of [-1, 1]) { g.beginPath(); g.arc(x - ny * e * s * 0.8, y - s * 0.85, s * 0.2, 0, TAU); g.fill(); }   // 작은 귀
  }
}

function drawSalmon(yo, toX, toY, u, now) {
  const g = ctx, t = now / 1000;
  for (const [fx, fy, ph] of yo) {
    const bx = toX(fx), by = toY(fy); if (!onScreen(bx, by, u * 3)) continue;
    const per = 2.2 + (ph % 7) * 0.25, k = ((t + ph * 0.37) % per) / per;
    if (k < 0.42) {   // 뛰어오름
      const q = k / 0.42, x = bx - u * 0.9 + q * u * 1.8, y = by - Math.sin(q * Math.PI) * u * 1.3, ang = Math.atan2(-Math.cos(q * Math.PI) * 1.3 * Math.PI, 1.8) * 0.9, s = u * 0.8;
      g.save(); g.translate(x, y); g.rotate(ang);
      g.fillStyle = "rgba(255,255,255,0.0)";
      inked(g, "#c9d2d8", Math.max(1, u * 0.05), (c) => { c.moveTo(-s, 0); c.quadraticCurveTo(-s * 0.2, -s * 0.42, s * 0.7, -s * 0.05); c.quadraticCurveTo(s * 0.95, 0, s * 0.7, s * 0.08); c.quadraticCurveTo(-s * 0.2, s * 0.38, -s, 0); });
      g.fillStyle = "#d86a4a"; g.beginPath(); g.ellipse(-s * 0.05, s * 0.08, s * 0.5, s * 0.1, 0, 0, TAU); g.fill();   // 붉은 혼인색
      inked(g, "#8a9aa4", Math.max(1, u * 0.04), (c) => { c.moveTo(-s * 0.95, 0); c.lineTo(-s * 1.35, -s * 0.3); c.lineTo(-s * 1.25, 0); c.lineTo(-s * 1.35, s * 0.3); c.closePath(); });   // 꼬리
      g.fillStyle = THEME.ink; g.beginPath(); g.arc(s * 0.5, -s * 0.06, s * 0.05, 0, TAU); g.fill();
      g.restore();
      g.fillStyle = "rgba(255,255,255,0.7)"; for (let i = 0; i < 3; i++) { g.beginPath(); g.arc(x - u * 0.3 - i * u * 0.15, y + u * 0.2 + i * u * 0.1, u * 0.05, 0, TAU); g.fill(); }
    } else {   // 물보라 동그라미
      const q = (k - 0.42) / 0.58, x = bx + u * 0.9;
      g.strokeStyle = `rgba(255,255,255,${0.75 * (1 - q)})`; g.lineWidth = Math.max(1, u * 0.06);
      for (const m of [1, 0.6]) { g.beginPath(); g.ellipse(x, by, u * (0.2 + q * 0.9) * m, u * (0.08 + q * 0.35) * m, 0, 0, TAU); g.stroke(); }
    }
  }
}

// 김 (188장): 밭고랑 사이사이 제멋대로 돋은 잡초 덤불. 단계마다 늘고, 바랭이 이삭이 삐죽, 개망초 꽃이 하얗게 핀다
function drawKimWeeds(lv, x, y, u, lw, g, now, W2, H2, seed) {
  const n = Math.min(18, lv * 5), R = (i, k) => { const v = Math.sin((seed + i * 12.9898 + k * 78.233)) * 43758.5453; return v - Math.floor(v); };
  g.save(); g.lineCap = "round";
  for (let i = 0; i < n; i++) {
    const a = R(i, 1) * TAU, rr = Math.sqrt(R(i, 2)) * 0.88, px = x + Math.cos(a) * W2 * rr, py = y + Math.sin(a) * H2 * rr;
    const h = u * (0.22 + 0.15 * R(i, 3) + 0.06 * lv), blades = 5 + Math.floor(R(i, 4) * 3), sway = Math.sin(now / 800 + i * 1.3) * u * 0.05;
    const col = R(i, 5) > 0.5 ? "#3d6b2c" : "#9aa83a";
    g.fillStyle = "rgba(30,40,10,0.18)"; g.beginPath(); g.ellipse(px, py + u * 0.04, u * 0.28, u * 0.08, 0, 0, TAU); g.fill();
    for (let b = 0; b < blades; b++) {
      const t = (b / (blades - 1) - 0.5) * 1.6, tx = px + t * u * 0.5 + sway * (1 + Math.abs(t)), ty = py - h * (1 - Math.abs(t) * 0.55);
      for (const [c2, w2] of [[THEME.ink, u * 0.07 + lw * 0.9], [col, u * 0.07]]) { g.strokeStyle = c2; g.lineWidth = w2; g.beginPath(); g.moveTo(px + t * u * 0.05, py); g.quadraticCurveTo(px + t * u * 0.12, py - h * 0.55, tx, ty); g.stroke(); }
    }
    const kind = R(i, 6);
    if (kind > 0.55 && lv >= 2) {   // 개망초: 흰 꽃잎에 노란 가운데
      const fx = px + sway * 1.5, fy = py - h * 1.12;
      g.fillStyle = "#fbfaf2"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.4;
      for (let k = 0; k < 6; k++) { const aa = k / 6 * TAU; g.beginPath(); g.ellipse(fx + Math.cos(aa) * u * 0.07, fy + Math.sin(aa) * u * 0.07, u * 0.05, u * 0.03, aa, 0, TAU); g.fill(); g.stroke(); }
      g.fillStyle = "#f2c94c"; g.beginPath(); g.arc(fx, fy, u * 0.04, 0, TAU); g.fill();
    } else if (kind > 0.25) {   // 바랭이: 가는 이삭 셋이 손가락처럼 벌어진다
      const fx = px + sway * 1.5, fy = py - h * 1.05;
      g.strokeStyle = "#7a5a2a"; g.lineWidth = Math.max(1.5, u * 0.05);
      for (const d of [-0.5, 0, 0.5]) { g.beginPath(); g.moveTo(fx, fy); g.quadraticCurveTo(fx + d * u * 0.12, fy - u * 0.15, fx + d * u * 0.22, fy - u * 0.08); g.stroke(); }
    }
  }
  g.restore();
}

// 우렁이 (189장): 소용돌이 무늬 둥근 껍데기에 말랑한 몸, 더듬이 둘이 까딱까딱. dir 1이면 오른쪽을 본다
function drawPaddyDuck(g, x, y, r, lw, now, dir, i) {   // 논오리 (214장): 물 위 갈색 몸, 초록 머리(수컷)·갈색 머리, 주황 부리, 가끔 고개 박기
  const dip = (now / 1000 + i * 1.7) % 6 < 0.8, bob = Math.sin(now / 500 + i) * r * 0.04;
  g.save(); g.translate(x, y + bob); g.scale(dir, 1);
  g.strokeStyle = "rgba(220,240,245,0.5)"; g.lineWidth = Math.max(1, r * 0.06); g.beginPath(); g.ellipse(-r * 0.1, r * 0.18, r * 0.95, r * 0.22, 0, 0, TAU); g.stroke();   // 물결
  inked(g, i % 2 ? "#9a7a52" : "#8a6a48", lw * 0.6, (c) => { c.moveTo(-r * 0.85, -r * 0.05); c.quadraticCurveTo(-r * 0.7, -r * 0.55, r * 0.2, -r * 0.45); c.quadraticCurveTo(r * 0.7, -r * 0.35, r * 0.6, r * 0.1); c.quadraticCurveTo(0, r * 0.25, -r * 0.85, -r * 0.05); });   // 몸
  g.fillStyle = "rgba(60,40,20,0.35)"; g.beginPath(); g.ellipse(-r * 0.15, -r * 0.2, r * 0.4, r * 0.13, -0.15, 0, TAU); g.fill();   // 날개
  if (dip) { g.fillStyle = "#e8a040"; g.beginPath(); g.moveTo(-r * 0.85, -r * 0.1); g.lineTo(-r * 1.05, -r * 0.35); g.lineTo(-r * 0.75, -r * 0.2); g.fill(); }   // 고개 박으면 꼬리만
  else {
    inked(g, i % 2 ? "#8a6a48" : "#2f6a3a", lw * 0.6, (c) => c.ellipse(r * 0.5, -r * 0.62, r * 0.24, r * 0.22, 0, 0, TAU));   // 머리
    if (!(i % 2)) { g.fillStyle = "#f4f0e0"; g.fillRect(r * 0.32, -r * 0.44, r * 0.3, r * 0.05); }   // 흰 목테
    g.fillStyle = "#e8a040"; g.beginPath(); g.moveTo(r * 0.7, -r * 0.62); g.quadraticCurveTo(r * 1.0, -r * 0.6, r * 0.98, -r * 0.5); g.lineTo(r * 0.7, -r * 0.52); g.fill();   // 부리
    g.fillStyle = "#1a120a"; g.beginPath(); g.arc(r * 0.56, -r * 0.68, r * 0.04, 0, TAU); g.fill();
  }
  g.restore();
}

function drawUrungSnail(g, x, y, r, lw, now, dir) {
  g.save(); g.translate(x, y); g.scale(dir || 1, 1);
  const wig = Math.sin(now / 260) * r * 0.08;
  g.fillStyle = "rgba(0,0,0,0.18)"; g.beginPath(); g.ellipse(0, r * 0.55, r * 1.25, r * 0.28, 0, 0, TAU); g.fill();
  g.fillStyle = "#c9b48a"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.6; g.beginPath();   // 몸
  g.moveTo(-r * 0.9, r * 0.45); g.quadraticCurveTo(r * 0.2, r * 0.62, r * 1.05, r * 0.38); g.quadraticCurveTo(r * 1.2, r * 0.05, r * 0.75, r * 0.05); g.lineTo(-r * 0.6, r * 0.2); g.closePath(); g.fill(); g.stroke();
  g.lineCap = "round";
  for (const [dx, dy] of [[0.95, -0.45], [1.2, -0.25]]) { g.strokeStyle = THEME.ink; g.lineWidth = Math.max(1, r * 0.09); g.beginPath(); g.moveTo(r * 0.85, r * 0.12); g.quadraticCurveTo(r * (dx - 0.05), r * (dy + 0.2), r * dx + wig, r * dy); g.stroke(); }
  g.fillStyle = "#5b4a2a"; g.beginPath(); g.ellipse(-r * 0.1, -r * 0.1, r * 0.78, r * 0.68, -0.25, 0, TAU); g.fill(); g.stroke();   // 껍데기
  g.strokeStyle = "#a88f5a"; g.lineWidth = Math.max(1, r * 0.11); g.beginPath();   // 소용돌이
  for (let k = 0; k <= 26; k++) { const a = k / 26 * TAU * 1.7, rr = r * (0.58 - k / 26 * 0.5); const px = -r * 0.1 + Math.cos(a) * rr, py = -r * 0.1 + Math.sin(a) * rr * 0.88; k ? g.lineTo(px, py) : g.moveTo(px, py); }
  g.stroke();
  g.fillStyle = "rgba(255,255,255,0.35)"; g.beginPath(); g.ellipse(-r * 0.4, -r * 0.42, r * 0.18, r * 0.09, -0.6, 0, TAU); g.fill();
  g.restore();
}

// 달집 (192장): 생솔가지·짚을 원뿔로 쌓아 새끼로 동이고 꼭대기에 달 모양 한지. 대보름 밤 불이 붙으면 불길이 치솟고 불티가 별처럼 오른다
function drawMallet(g, cx, cy, u, lw, ang) {   // 떡메: (cx,cy)가 손잡이 끝, ang 만큼 기울인 자루와 둥근 메 머리
  const L = u * 1.25, hx = cx + Math.sin(ang) * L, hy = cy - Math.cos(ang) * L;
  g.strokeStyle = THEME.ink; g.lineWidth = u * 0.11 + lw * 2; g.lineCap = "round"; g.beginPath(); g.moveTo(cx, cy); g.lineTo(hx, hy); g.stroke();
  g.strokeStyle = "#b08850"; g.lineWidth = u * 0.11; g.stroke();
  g.save(); g.translate(hx, hy); g.rotate(ang);   // 메 머리는 자루와 직각
  inked(g, "#a0703e", lw, (c) => rrect(c, -u * 0.36, -u * 0.2, u * 0.72, u * 0.4, u * 0.14));
  g.strokeStyle = "rgba(90,55,25,0.55)"; g.lineWidth = lw * 0.6; g.beginPath(); g.ellipse(-u * 0.36, 0, u * 0.06, u * 0.18, 0, 0, TAU); g.ellipse(u * 0.36, 0, u * 0.06, u * 0.18, 0, 0, TAU); g.stroke();
  g.restore();
}

function drawPeddler(st, x, y, u, lw, g, now) {   // 보부상 (256장): 패랭이에 솜방울 단 장사꾼이 지게 등짐을 내려놓고, 앞 자리에 소금 자루·씨앗 주머니를 늘어놓았다
  u *= 1.5;
  const bob = Math.sin(now / 900 + st[0]) * u * 0.03;
  g.fillStyle = "rgba(40,30,20,0.2)"; g.beginPath(); g.ellipse(x, y + u * 0.1, u * 1.5, u * 0.35, 0, 0, TAU); g.fill();
  inked(g, "#c9a664", lw, (c) => c.rect(x - u * 1.3, y + u * 0.05, u * 1.2, u * 0.45));   // 펼친 자리
  g.strokeStyle = "rgba(120,85,35,0.6)"; g.lineWidth = lw * 0.4; for (let i = 1; i < 6; i++) { g.beginPath(); g.moveTo(x - u * 1.3 + i * u * 0.2, y + u * 0.05); g.lineTo(x - u * 1.3 + i * u * 0.2, y + u * 0.5); g.stroke(); }
  inked(g, "#f0ece4", lw, (c) => { c.moveTo(x - u * 1.15, y + u * 0.35); c.quadraticCurveTo(x - u * 1.2, y - u * 0.15, x - u * 0.95, y - u * 0.2); c.quadraticCurveTo(x - u * 0.7, y - u * 0.15, x - u * 0.75, y + u * 0.35); c.closePath(); });   // 소금 자루
  for (const [dx, col] of [[-0.5, "#8a6a3a"], [-0.3, "#a8783e"]]) inked(g, col, lw * 0.8, (c) => c.ellipse(x + dx * u, y + u * 0.22, u * 0.1, u * 0.12, 0, 0, TAU));   // 씨앗 주머니
  inked(g, "#7a7468", lw, (c) => c.rect(x - u * 0.2, y + u * 0.18, u * 0.16, u * 0.12));   // 쇳덩이
  // 지게와 등짐
  g.strokeStyle = THEME.ink; g.lineWidth = lw * 1.6; for (const sx of [0.55, 1.05]) { g.beginPath(); g.moveTo(x + sx * u, y + u * 0.1); g.lineTo(x + (sx + 0.1) * u, y - u * 1.7); g.stroke(); }
  g.strokeStyle = "#a8783e"; g.lineWidth = lw * 0.8; for (const sx of [0.55, 1.05]) { g.beginPath(); g.moveTo(x + sx * u, y + u * 0.1); g.lineTo(x + (sx + 0.1) * u, y - u * 1.7); g.stroke(); }
  inked(g, "#6a7a9a", lw, (c) => c.ellipse(x + u * 0.85, y - u * 1.1, u * 0.45, u * 0.55, 0.05, 0, TAU));   // 보따리
  g.strokeStyle = "#3a4a6a"; g.lineWidth = lw * 0.6; g.beginPath(); g.moveTo(x + u * 0.45, y - u * 1.3); g.quadraticCurveTo(x + u * 0.85, y - u * 0.9, x + u * 1.25, y - u * 1.3); g.stroke();
  // 사람
  const px = x + u * 0.05, py = y + bob;
  inked(g, "#e8e0cc", lw, (c) => { c.moveTo(px - u * 0.32, py); c.quadraticCurveTo(px - u * 0.38, py - u * 0.75, px, py - u * 0.85); c.quadraticCurveTo(px + u * 0.38, py - u * 0.75, px + u * 0.32, py); c.closePath(); });   // 두루마기
  inked(g, "#e8c49a", lw, (c) => c.arc(px, py - u * 1.08, u * 0.24, 0, TAU));   // 얼굴
  g.fillStyle = THEME.ink; for (const ex of [-0.08, 0.08]) { g.beginPath(); g.arc(px + ex * u, py - u * 1.1, u * 0.025, 0, TAU); g.fill(); }
  g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.6; g.beginPath(); g.arc(px, py - u * 1.02, u * 0.08, 0.2, Math.PI - 0.2); g.stroke();
  inked(g, "#c9a664", lw, (c) => c.ellipse(px, py - u * 1.3, u * 0.42, u * 0.1, 0, 0, TAU));   // 패랭이 챙
  inked(g, "#c9a664", lw, (c) => { c.moveTo(px - u * 0.2, py - u * 1.32); c.quadraticCurveTo(px, py - u * 1.62, px + u * 0.2, py - u * 1.32); c.closePath(); });
  for (const sx of [-1, 1]) { g.fillStyle = "#fbfaf5"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.5; g.beginPath(); g.arc(px + sx * u * 0.3, py - u * 1.33, u * 0.08, 0, TAU); g.fill(); g.stroke(); }   // 솜방울
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 12) worldLabel("보부상 · 장날에만 온다", x, y - u * 2.2, u, "#f3ead8");
}
function drawNamsadang(st, x, y, u, lw, g, now) {   // 남사당패 (802장): 줄 위 어름사니, 버나 접시 돌리는 재비, 꽹과리, 오색 깃발
  u *= 1.8;
  const fi = st[5] || {}, act = fi["마당"] || "풍물", beat = Math.abs(Math.sin(now / 180));
  g.fillStyle = "rgba(40,30,20,0.2)"; g.beginPath(); g.ellipse(x, y + u * 0.15, u * 2.3, u * 0.45, 0, 0, TAU); g.fill();
  for (const sx of [-1.9, 1.9]) { g.strokeStyle = "#6a4a2a"; g.lineWidth = lw * 1.3; g.beginPath(); g.moveTo(x + sx * u, y + u * 0.1); g.lineTo(x + sx * u * 0.8, y - u * 2.1); g.moveTo(x + sx * u, y + u * 0.1); g.lineTo(x + sx * u * 1.2, y - u * 2.1); g.stroke(); }   // 가위 기둥
  const sag = Math.sin(now / 500) * u * 0.06, ry = y - u * 2.05;
  g.strokeStyle = "#e8dcc0"; g.lineWidth = lw * 0.8; g.beginPath(); g.moveTo(x - u * 1.9, ry); g.quadraticCurveTo(x, ry + u * 0.18 + sag, x + u * 1.9, ry); g.stroke();   // 줄
  const fx = x + Math.sin(now / 1600 + st[0]) * u * 1.2, hop = act === "어름" ? Math.max(0, Math.sin(now / 300)) * u * 0.25 : 0, fy = ry + u * 0.09 - hop;   // 어름사니
  inked(g, "#f2f0ea", lw * 0.7, (c) => { c.moveTo(fx - u * 0.16, fy); c.lineTo(fx, fy - u * 0.5); c.lineTo(fx + u * 0.16, fy); c.closePath(); });
  inked(g, "#e8c49a", lw * 0.6, (c) => c.arc(fx, fy - u * 0.62, u * 0.13, 0, TAU));
  inked(g, "#2a2a2a", lw * 0.5, (c) => c.ellipse(fx, fy - u * 0.74, u * 0.2, u * 0.04, 0, 0, TAU));
  const fan = Math.sin(now / 260) * 0.4; g.save(); g.translate(fx + u * 0.22, fy - u * 0.4); g.rotate(fan); inked(g, "#d8504a", lw * 0.5, (c) => { c.moveTo(0, 0); c.arc(0, 0, u * 0.22, -Math.PI * 0.9, -Math.PI * 0.2); c.closePath(); }); g.restore();   // 부채
  const bx = x - u * 0.7, by = y + Math.sin(now / 600) * u * 0.02;   // 버나재비
  inked(g, "#e8e4da", lw, (c) => { c.moveTo(bx - u * 0.3, by); c.quadraticCurveTo(bx - u * 0.34, by - u * 0.7, bx, by - u * 0.8); c.quadraticCurveTo(bx + u * 0.34, by - u * 0.7, bx + u * 0.3, by); c.closePath(); });
  g.strokeStyle = "#3a5aa8"; g.lineWidth = lw * 1.4; g.beginPath(); g.moveTo(bx - u * 0.3, by - u * 0.45); g.lineTo(bx + u * 0.3, by - u * 0.55); g.stroke();   // 쾌자 띠
  inked(g, "#e8c49a", lw, (c) => c.arc(bx, by - u * 1.0, u * 0.21, 0, TAU));
  g.fillStyle = THEME.ink; for (const ex of [-0.07, 0.07]) { g.beginPath(); g.arc(bx + ex * u, by - u * 1.02, u * 0.022, 0, TAU); g.fill(); }
  inked(g, "#c8402e", lw * 0.6, (c) => c.ellipse(bx, by - u * 1.2, u * 0.24, u * 0.08, 0, 0, TAU));   // 벙거지
  const sk = act === "버나" ? u * 0.25 : 0, tx = bx + u * 0.35, ty = by - u * 1.55 - sk;
  g.strokeStyle = "#7a5a3a"; g.lineWidth = lw * 0.8; g.beginPath(); g.moveTo(bx + u * 0.2, by - u * 0.6); g.lineTo(tx, ty); g.stroke();   // 막대
  const sp = now / 90; inked(g, "#f0ead8", lw * 0.6, (c) => c.ellipse(tx, ty - u * 0.04, u * 0.3, u * 0.08, 0, 0, TAU));   // 접시
  g.strokeStyle = "#b03a2a"; g.lineWidth = lw * 0.6; g.beginPath(); g.ellipse(tx, ty - u * 0.04, u * 0.3, u * 0.08, 0, sp % TAU, sp % TAU + 1.2); g.stroke();
  const kx = x + u * 0.8, ky = y;   // 꽹과리 치는 상쇠
  inked(g, "#f2f0ea", lw, (c) => { c.moveTo(kx - u * 0.3, ky); c.quadraticCurveTo(kx - u * 0.34, ky - u * 0.7, kx, ky - u * 0.8); c.quadraticCurveTo(kx + u * 0.34, ky - u * 0.7, kx + u * 0.3, ky); c.closePath(); });
  inked(g, "#e8c49a", lw, (c) => c.arc(kx, ky - u * 1.0, u * 0.21, 0, TAU));
  inked(g, "#2a2a2a", lw * 0.6, (c) => c.ellipse(kx, ky - u * 1.2, u * 0.24, u * 0.08, 0, 0, TAU));
  const ang = now / 250; g.strokeStyle = "#f2f0ea"; g.lineWidth = lw * 0.6; g.beginPath(); g.moveTo(kx, ky - u * 1.25); g.quadraticCurveTo(kx + Math.cos(ang) * u * 0.6, ky - u * 1.6 + Math.sin(ang) * u * 0.2, kx + Math.cos(ang) * u * 1.0, ky - u * 1.3 + Math.sin(ang) * u * 0.35); g.stroke();   // 상모
  inked(g, "#d8b84a", lw * 0.6, (c) => c.arc(kx - u * 0.38, ky - u * 0.55, u * 0.16, 0, TAU));   // 꽹과리
  if (beat > 0.9) { g.fillStyle = "rgba(60,50,40,0.8)"; g.font = `bold ${Math.round(u * 0.24)}px sans-serif`; g.fillText("깨갱", kx - u * 0.95, ky - u * 0.8); }
  const cols = ["#d8504a", "#f2c84b", "#3a8a4a", "#3a5aa8", "#f2f0ea"];
  g.strokeStyle = "#6a4a2a"; g.lineWidth = lw; g.beginPath(); g.moveTo(x + u * 2.25, y + u * 0.1); g.lineTo(x + u * 2.25, y - u * 1.6); g.stroke();
  for (let i = 0; i < 5; i++) { const wy = y - u * (1.55 - i * 0.14), w2 = Math.sin(now / 300 + i) * u * 0.06; g.fillStyle = cols[i]; g.fillRect(x + u * 2.25, wy, u * 0.5 + w2, u * 0.13); }   // 오색 깃발
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 16) worldLabel(`남사당패 · ${act}`, x, y - u * 2.5, u, "#f3ead8");
}
function drawYakjangsu(st, x, y, u, lw, g, now) {   // 약장수 (547장): 멍석 위 약병들, 북 치는 약장수, "만병통치" 깃발
  u *= 1.5;
  const beat = Math.abs(Math.sin(now / 220)), bob = Math.sin(now / 700 + st[0]) * u * 0.03;
  g.fillStyle = "rgba(40,30,20,0.2)"; g.beginPath(); g.ellipse(x, y + u * 0.1, u * 1.6, u * 0.35, 0, 0, TAU); g.fill();
  inked(g, "#c9a96a", lw, (c) => c.rect(x - u * 1.5, y - u * 0.25, u * 1.3, u * 0.4));   // 멍석
  g.strokeStyle = "rgba(120,90,40,0.5)"; g.lineWidth = lw * 0.4; for (let i = 1; i < 6; i++) { g.beginPath(); g.moveTo(x - u * 1.5 + i * u * 0.22, y - u * 0.25); g.lineTo(x - u * 1.5 + i * u * 0.22, y + u * 0.15); g.stroke(); }
  for (let i = 0; i < 5; i++) { const bx = x - u * (1.35 - i * 0.24), by = y - u * 0.1; inked(g, i % 2 ? "#6a8a5a" : "#8a5a3a", lw * 0.6, (c) => rrect(c, bx - u * 0.07, by - u * 0.28, u * 0.14, u * 0.28, u * 0.04)); inked(g, "#e8dcc0", lw * 0.4, (c) => c.rect(bx - u * 0.04, by - u * 0.36, u * 0.08, u * 0.08)); }   // 약병
  g.strokeStyle = "#6a4a2a"; g.lineWidth = lw * 1.1; g.beginPath(); g.moveTo(x - u * 1.6, y + u * 0.1); g.lineTo(x - u * 1.6, y - u * 1.9); g.stroke();   // 깃대
  inked(g, "#f2e8d0", lw * 0.8, (c) => { c.moveTo(x - u * 1.6, y - u * 1.85); c.lineTo(x - u * 0.95, y - u * 1.75 + Math.sin(now / 400) * u * 0.05); c.lineTo(x - u * 0.95, y - u * 1.05); c.lineTo(x - u * 1.6, y - u * 1.15); c.closePath(); });
  g.fillStyle = "#a33"; g.font = `bold ${Math.round(u * 0.2)}px sans-serif`; g.fillText("만병", x - u * 1.52, y - u * 1.55); g.fillText("통치", x - u * 1.52, y - u * 1.28);
  const px = x + u * 0.55, py = y + bob;
  inked(g, "#b8c4d0", lw, (c) => { c.moveTo(px - u * 0.34, py); c.quadraticCurveTo(px - u * 0.4, py - u * 0.75, px, py - u * 0.85); c.quadraticCurveTo(px + u * 0.4, py - u * 0.75, px + u * 0.34, py); c.closePath(); });   // 두루마기
  inked(g, "#e8c49a", lw, (c) => c.arc(px, py - u * 1.08, u * 0.24, 0, TAU));   // 얼굴
  g.fillStyle = THEME.ink; for (const ex of [-0.08, 0.08]) { g.beginPath(); g.arc(px + ex * u, py - u * 1.1, u * 0.025, 0, TAU); g.fill(); }
  g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.7; g.beginPath(); g.moveTo(px - u * 0.12, py - u * 0.98); g.quadraticCurveTo(px, py - u * 0.93, px + u * 0.12, py - u * 0.98); g.stroke();   // 능청 웃음
  g.beginPath(); g.moveTo(px - u * 0.1, py - u * 1.0); g.lineTo(px - u * 0.18, py - u * 0.96); g.moveTo(px + u * 0.1, py - u * 1.0); g.lineTo(px + u * 0.18, py - u * 0.96); g.stroke();   // 팔자수염
  inked(g, "#2a2a2a", lw * 0.8, (c) => { c.ellipse(px, py - u * 1.3, u * 0.36, u * 0.07, 0, 0, TAU); });   // 갓 챙
  inked(g, "#2a2a2a", lw * 0.8, (c) => c.rect(px - u * 0.13, py - u * 1.52, u * 0.26, u * 0.22));
  const dx = px - u * 0.55, dy = py - u * 0.45;   // 북
  inked(g, "#b0402e", lw, (c) => c.ellipse(dx, dy, u * 0.22, u * 0.3, 0, 0, TAU));
  inked(g, "#efe2c4", lw * 0.6, (c) => c.ellipse(dx - u * 0.06, dy, u * 0.12, u * 0.27, 0, 0, TAU));
  g.strokeStyle = "#6a4a2a"; g.lineWidth = lw * 1.1; g.lineCap = "round"; g.beginPath(); g.moveTo(px - u * 0.2, py - u * 0.6); g.lineTo(dx + u * 0.05 + beat * u * 0.15, dy - u * 0.15 - beat * u * 0.25); g.stroke();   // 북채
  if (beat > 0.85) { g.fillStyle = "rgba(60,50,40,0.8)"; g.font = `bold ${Math.round(u * 0.28)}px sans-serif`; g.fillText("둥", dx - u * 0.6, dy - u * 0.45); }
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 12) worldLabel("약장수 · 만병통치약", x, y - u * 2.2, u, "#f3ead8");
}
function drawYeotjangsu(st, x, y, u, lw, g, now) {   // 엿장수 (295장): 엿판을 얹은 나무 수레 곁에서 큰 가위를 철컥철컥, 고물 자루
  u *= 1.5;
  const bob = Math.sin(now / 800 + st[0]) * u * 0.03, clack = Math.abs(Math.sin(now / 160)) * 0.35;
  g.fillStyle = "rgba(40,30,20,0.2)"; g.beginPath(); g.ellipse(x, y + u * 0.1, u * 1.5, u * 0.35, 0, 0, TAU); g.fill();
  // 수레와 엿판
  for (const wx of [-1.15, -0.25]) { inked(g, "#6a4a2a", lw, (c) => c.arc(x + wx * u, y + u * 0.05, u * 0.22, 0, TAU)); g.strokeStyle = "#a8783e"; g.lineWidth = lw * 0.5; g.beginPath(); g.moveTo(x + wx * u - u * 0.2, y + u * 0.05); g.lineTo(x + wx * u + u * 0.2, y + u * 0.05); g.moveTo(x + wx * u, y - u * 0.15); g.lineTo(x + wx * u, y + u * 0.25); g.stroke(); }
  inked(g, "#a8783e", lw, (c) => c.rect(x - u * 1.45, y - u * 0.4, u * 1.5, u * 0.3));   // 수레 바닥
  inked(g, "#8a6232", lw, (c) => c.rect(x - u * 1.35, y - u * 0.62, u * 1.3, u * 0.22));   // 엿판
  const left = (S.me && S.me.yj && S.me.yj.id === st[0]) ? S.me.yj.left : 10;
  for (let i = 0; i < Math.min(6, Math.ceil(left / 3)); i++) inked(g, "#f6eedc", lw * 0.5, (c) => rrect(c, x - u * (1.28 - i * 0.2), y - u * 0.7, u * 0.16, u * 0.14, u * 0.04));   // 하얀 엿가락
  inked(g, "#9a8a6a", lw, (c) => { c.moveTo(x - u * 1.55, y - u * 0.35); c.quadraticCurveTo(x - u * 1.85, y - u * 0.1, x - u * 1.7, y + u * 0.2); c.lineTo(x - u * 1.4, y + u * 0.2); c.closePath(); });   // 고물 자루
  // 사람
  const px = x + u * 0.55, py = y + bob;
  inked(g, "#d8cdb6", lw, (c) => { c.moveTo(px - u * 0.32, py); c.quadraticCurveTo(px - u * 0.38, py - u * 0.75, px, py - u * 0.85); c.quadraticCurveTo(px + u * 0.38, py - u * 0.75, px + u * 0.32, py); c.closePath(); });   // 저고리
  inked(g, "#e8c49a", lw, (c) => c.arc(px, py - u * 1.08, u * 0.24, 0, TAU));   // 얼굴
  g.fillStyle = THEME.ink; for (const ex of [-0.08, 0.08]) { g.beginPath(); g.arc(px + ex * u, py - u * 1.1, u * 0.025, 0, TAU); g.fill(); }
  g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.6; g.beginPath(); g.arc(px, py - u * 1.0, u * 0.1, 0.1, Math.PI - 0.1); g.stroke();   // 함박웃음
  inked(g, "#f2efe6", lw * 0.7, (c) => { c.ellipse(px, py - u * 1.28, u * 0.27, u * 0.09, 0, 0, TAU); });   // 머리 수건
  // 큰 가위 (철컥철컥)
  const gx = px - u * 0.45, gy = py - u * 0.6;
  g.strokeStyle = "#5a5f66"; g.lineWidth = lw * 1.3; g.lineCap = "round";
  for (const sg of [-1, 1]) { g.beginPath(); g.moveTo(gx, gy); g.lineTo(gx - u * 0.45, gy + sg * u * clack * 0.5 - u * 0.15); g.stroke(); }
  g.strokeStyle = "#3a3f46"; g.lineWidth = lw * 0.9; for (const sg of [-1, 1]) { g.beginPath(); g.arc(gx + u * 0.12, gy + sg * u * 0.1, u * 0.07, 0, TAU); g.stroke(); }
  if (clack > 0.3) { g.fillStyle = "rgba(60,50,40,0.8)"; g.font = `bold ${Math.round(u * 0.28)}px sans-serif`; g.fillText("철컥", gx - u * 0.75, gy - u * 0.35); }
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 12) worldLabel("엿장수 · 고물 삽니다", x, y - u * 2.0, u, "#f3ead8");
}
function drawTuhoPot(st, x, y, u, lw, g, now) {   // 투호 (251장): 돌로 괸 목 긴 항아리, 오늘 들어간 살이 주둥이에 꽂혀 있다
  const fi = st[5] || {}, today = fi["오늘"] === (S.clockDay || 0), n = today ? Math.min(6, Math.max(0, fi["최고"] || 0)) : 0;
  const frame = cachedSprite("tuhopot", 1.6, 2.4, 0.8, 2.1, (c, uu) => {
    const l = lineW(uu);
    groundShadow(c, 0, 0, uu * 0.6, uu * 0.18);
    for (const sx of [-0.42, 0.42]) inked(c, "#8d877c", l, (p) => p.ellipse(sx * uu, -0.05 * uu, 0.18 * uu, 0.12 * uu, 0, 0, TAU));   // 괸 돌
    inked(c, "#a8643a", l, (p) => { p.moveTo(-0.16 * uu, -1.75 * uu); p.quadraticCurveTo(-0.2 * uu, -1.2 * uu, -0.5 * uu, -0.85 * uu); p.quadraticCurveTo(-0.62 * uu, -0.3 * uu, -0.3 * uu, -0.05 * uu); p.lineTo(0.3 * uu, -0.05 * uu); p.quadraticCurveTo(0.62 * uu, -0.3 * uu, 0.5 * uu, -0.85 * uu); p.quadraticCurveTo(0.2 * uu, -1.2 * uu, 0.16 * uu, -1.75 * uu); p.closePath(); });
    inked(c, "#7a4428", l, (p) => p.ellipse(0, -1.75 * uu, 0.2 * uu, 0.07 * uu, 0, 0, TAU));
    c.strokeStyle = "rgba(255,230,190,0.35)"; c.lineWidth = l * 1.2; c.beginPath(); c.moveTo(-0.38 * uu, -0.75 * uu); c.quadraticCurveTo(-0.45 * uu, -0.45 * uu, -0.3 * uu, -0.25 * uu); c.stroke();
    c.strokeStyle = "rgba(60,30,15,0.5)"; c.lineWidth = l * 0.6; c.beginPath(); c.moveTo(-0.5 * uu, -0.6 * uu); c.quadraticCurveTo(0, -0.5 * uu, 0.5 * uu, -0.6 * uu); c.stroke();
  });
  blit(frame, x, y);
  for (let i = 0; i < n; i++) { const a = (i - (n - 1) / 2) * 0.16, tx = x + Math.sin(a) * u * 0.9, ty = y - u * 1.75 - Math.cos(a) * u * 0.9;
    g.strokeStyle = THEME.ink; g.lineWidth = lw * 1.1; g.beginPath(); g.moveTo(x + a * u * 0.1, y - u * 1.72); g.lineTo(tx, ty); g.stroke(); g.strokeStyle = "#d8bf7a"; g.lineWidth = lw * 0.55; g.stroke();
    g.fillStyle = i % 2 ? "#b8322a" : "#3a6aa8"; g.beginPath(); g.ellipse(tx, ty, u * 0.05, u * 0.1, a, 0, TAU); g.fill(); }
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 8) worldLabel(today && fi["최고이"] ? `투호 · 오늘 으뜸 ${fi["최고이"]} ${fi["최고"]}점` : "투호 항아리", x, y - u * 2.9, u, "#f3ead8");
}
function drawSapling(st, x, y, u, lw, g, now) {   // 한식 나무 심기 (250장): 버팀목에 묶인 어린 나무가 날마다 자라 다 크면 제 나무가 된다
  const fi = st[5] || {}, need = (S.balance || {})["sik.days"] ?? 6, k = Math.min(1, (fi["자람"] || 0) / need);
  if (fi["다 큼"]) { const v = Math.floor(hash(st[0], 3) * 3), fall = S.wx && S.wx.season === "가을"; blit(treeSprite(v, fall), x, y, 1);
    if (fi["친 날"] === (S.clockDay || 0)) { g.strokeStyle = THEME.ink; g.lineCap = "round"; for (let i = 0; i < 3; i++) { const bx = x + (i - 1) * u * 0.5, by = y + u * 0.35 + (i % 2) * u * 0.1; g.lineWidth = lw * 1.6; g.strokeStyle = THEME.ink; g.beginPath(); g.moveTo(bx - u * 0.25, by); g.lineTo(bx + u * 0.25, by - u * 0.06); g.stroke(); g.lineWidth = lw * 0.9; g.strokeStyle = "#a57a4a"; g.stroke(); } }
    return; }
  const h = u * (0.7 + 1.5 * k), sway = Math.sin(now / 1300 + st[0]) * u * 0.04 * (1 + k);
  g.fillStyle = "rgba(40,30,20,0.2)"; g.beginPath(); g.ellipse(x, y + u * 0.05, u * (0.4 + 0.3 * k), u * 0.14, 0, 0, TAU); g.fill();
  g.fillStyle = "#6e5233"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.6; g.beginPath(); g.ellipse(x, y, u * 0.38, u * 0.12, 0, 0, TAU); g.fill(); g.stroke();   // 북돋운 흙
  g.strokeStyle = THEME.ink; g.lineWidth = lw * 1.4; g.beginPath(); g.moveTo(x + u * 0.22, y); g.lineTo(x + u * 0.22, y - u * 1.05); g.stroke(); g.strokeStyle = "#c9a664"; g.lineWidth = lw * 0.7; g.stroke();   // 버팀목
  g.strokeStyle = THEME.ink; g.lineWidth = lw * (1.2 + k); g.beginPath(); g.moveTo(x, y); g.quadraticCurveTo(x - u * 0.05, y - h * 0.5, x + sway, y - h); g.stroke(); g.strokeStyle = "#8a6238"; g.lineWidth = lw * (0.6 + k * 0.6); g.stroke();   // 줄기
  g.strokeStyle = "#d8bf7a"; g.lineWidth = lw * 0.6; g.beginPath(); g.moveTo(x - u * 0.02, y - u * 0.62); g.lineTo(x + u * 0.24, y - u * 0.66); g.stroke();   // 묶은 끈
  const n = 3 + Math.round(k * 5);
  for (let i = 0; i < n; i++) { const t = 0.45 + 0.55 * (i / Math.max(1, n - 1)), side = i % 2 ? 1 : -1, lx = x + sway * t + side * u * (0.12 + 0.25 * k) * (1.1 - t), ly = y - h * t;
    g.fillStyle = i % 3 ? THEME.leaf[1] : THEME.leafLight; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.5; g.beginPath(); g.ellipse(lx, ly, u * (0.14 + 0.1 * k), u * (0.08 + 0.05 * k), side * 0.6, 0, TAU); g.fill(); g.stroke(); }
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 5) worldLabel(`어린 나무 · ${fi["자람"] || 0}/${need}일`, x, y - h - u * 0.4, u, "#f3ead8");
}
function drawMat(st, x, y, u, lw, g, now) {   // 멍석 (246장): 마당에 편 누런 짚 자리, 날줄 무늬. 오늘 널었으면 노란 낟알이 고루 깔려 있다
  const fi = st[5] || {}, spread = fi["널은 날"] === (S.clockDay || 0);
  const frame = cachedSprite("mat", 3.2, 2.0, 1.6, 1.0, (c, uu) => {
    const l = lineW(uu);
    inked(c, "#d2b36e", l, (p) => { p.moveTo(-1.45 * uu, -0.55 * uu); p.lineTo(1.4 * uu, -0.62 * uu); p.lineTo(1.5 * uu, 0.6 * uu); p.lineTo(-1.4 * uu, 0.65 * uu); p.closePath(); });
    c.strokeStyle = "rgba(130,95,40,0.55)"; c.lineWidth = l * 0.5; for (let i = 1; i < 12; i++) { const xx = -1.42 * uu + i * 2.9 * uu / 12; c.beginPath(); c.moveTo(xx, -0.58 * uu); c.lineTo(xx + 0.05 * uu, 0.62 * uu); c.stroke(); }
    c.strokeStyle = "rgba(160,120,60,0.35)"; for (let j = 1; j < 5; j++) { const yy = -0.58 * uu + j * 1.2 * uu / 5; c.beginPath(); c.moveTo(-1.42 * uu, yy); c.lineTo(1.46 * uu, yy); c.stroke(); }
    inked(c, "#b8954e", l * 0.8, (p) => p.ellipse(1.45 * uu, 0, 0.12 * uu, 0.62 * uu, 0, 0, TAU));   // 말아 둔 끝
  });
  blit(frame, x, y);
  if (spread) { g.fillStyle = "#e8c84a"; for (let i = 0; i < 40; i++) { const px = x + (hash(st[0], 200 + i) - 0.5) * u * 2.4, py = y + (hash(st[0], 300 + i) - 0.5) * u * 0.95; g.beginPath(); g.arc(px, py, u * 0.035, 0, TAU); g.fill(); } }
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 6) worldLabel(spread ? "멍석 · 곡식 말리는 중" : "멍석", x, y - u * 0.9, u, "#f3ead8");
}
function drawStonecrop(g, x, y, u, lush, now) {   // 715장 돌나물: 이끼 낀 둥근 돌 몇 개, 그 틈에 별꼴 통통한 잎이 기어 퍼진다 (lush 0 억셈·1 연함)
  const t = now / 1000;
  g.save();
  const rocks = [[-0.9, 0.1, 0.55], [0.3, -0.15, 0.7], [1.1, 0.2, 0.45], [-0.2, 0.45, 0.4]];
  for (const [rx, ry, r] of rocks) { g.fillStyle = "rgba(0,0,0,0.18)"; g.beginPath(); g.ellipse(x + rx * u, y + ry * u + r * u * 0.35, r * u, r * u * 0.35, 0, 0, TAU); g.fill();
    g.fillStyle = "#9a958a"; g.strokeStyle = "#4a463e"; g.lineWidth = lineW(u) * 0.5; g.beginPath(); g.ellipse(x + rx * u, y + ry * u - r * u * 0.2, r * u, r * u * 0.75, 0, 0, TAU); g.fill(); g.stroke();
    g.fillStyle = "#b8b3a6"; g.beginPath(); g.ellipse(x + (rx - r * 0.25) * u, y + (ry - r * 0.25) * u, r * u * 0.45, r * u * 0.22, -0.3, 0, TAU); g.fill(); }
  for (let i = 0; i < 34; i++) { const h1 = hash(i * 3.1, 7), h2 = hash(i, 11.7), px = x + (h1 - 0.5) * u * 2.8, py = y + (h2 - 0.4) * u * 1.0, sw = Math.sin(t * 0.7 + i) * u * 0.01;
    g.fillStyle = lush ? (i % 3 ? "#6aa83a" : "#9ad058") : "#7a8a40"; g.strokeStyle = "#3a5a1a"; g.lineWidth = lineW(u) * 0.2;
    for (let k = 0; k < 5; k++) { const a = k * 1.2566 + h1 * 3; g.beginPath(); g.ellipse(px + Math.cos(a) * u * 0.13 + sw, py + Math.sin(a) * u * 0.08, u * 0.12, u * 0.065, a, 0, TAU); g.fill(); g.stroke(); }
    if (!lush && i % 4 === 0) { g.fillStyle = "#e8c838"; g.beginPath(); g.arc(px, py - u * 0.02, u * 0.06, 0, TAU); g.fill(); } }
  g.restore();
}
function drawDeodeokVine(g, x, y, u, now) {   // 758장 더덕: 덤불에 감긴 가는 덩굴, 종 모양 자줏빛 꽃, 향이 피어오르는 물결
  g.save();
  g.fillStyle = "rgba(40,60,20,0.25)"; g.beginPath(); g.ellipse(x, y + u * 0.05, u * 0.7, u * 0.2, 0, 0, TAU); g.fill();
  g.strokeStyle = THEME.ink; g.lineWidth = Math.max(0.5, u * 0.025);
  for (const [bx, by, r, c] of [[-0.35, -0.2, 0.32, "#4e7a30"], [0.32, -0.18, 0.3, "#5a8a36"], [0, -0.38, 0.36, "#669a3c"]]) { g.fillStyle = c; g.beginPath(); g.arc(x + bx * u, y + by * u, r * u, 0, TAU); g.fill(); g.stroke(); }
  g.strokeStyle = "#4a7a2a"; g.lineWidth = Math.max(0.8, u * 0.05);
  g.beginPath(); g.moveTo(x, y); for (let i = 1; i <= 12; i++) { const t = i / 12; g.lineTo(x + Math.sin(t * 9 + 1) * u * 0.35, y - t * u * 1.6); } g.stroke();
  g.fillStyle = "#6aa040"; g.strokeStyle = THEME.ink; g.lineWidth = Math.max(0.5, u * 0.02);
  for (let i = 0; i < 6; i++) { const t = (i + 1) / 7, lx = x + Math.sin(t * 9 + 1) * u * 0.35, ly = y - t * u * 1.6; g.beginPath(); g.ellipse(lx + (i % 2 ? 0.14 : -0.14) * u, ly, u * 0.13, u * 0.07, i % 2 ? 0.5 : -0.5, 0, TAU); g.fill(); g.stroke(); }
  for (const [bx, by] of [[0.2, -1.1], [-0.2, -1.45]]) { g.fillStyle = "#8a6aa0"; g.beginPath(); g.moveTo(x + bx * u - u * 0.1, y + by * u); g.quadraticCurveTo(x + bx * u, y + (by - 0.25) * u, x + bx * u + u * 0.1, y + by * u); g.closePath(); g.fill(); g.stroke(); }
  g.strokeStyle = "rgba(200,180,230,0.55)"; g.lineWidth = Math.max(0.8, u * 0.04);
  for (let i = 0; i < 3; i++) { const t = ((now / 1600) + i / 3) % 1, wy = y - u * (0.8 + t * 1.6), wx = x + (i - 1) * u * 0.35; g.globalAlpha = 1 - t; g.beginPath(); g.moveTo(wx, wy); g.quadraticCurveTo(wx + u * 0.15, wy - u * 0.15, wx, wy - u * 0.3); g.quadraticCurveTo(wx - u * 0.15, wy - u * 0.45, wx, wy - u * 0.6); g.stroke(); }
  g.restore();
}
function drawVultures(g, x, y, u, now, carcass) {   // 757장 독수리: 눈밭에 쓰러진 짐승, 그 위 하늘을 빙빙 도는 커다란 검은 새들
  g.save();
  if (carcass) {
    g.fillStyle = "rgba(60,40,30,0.25)"; g.beginPath(); g.ellipse(x, y + u * 0.1, u * 1.0, u * 0.3, 0, 0, TAU); g.fill();
    g.fillStyle = "#8a6a48"; g.strokeStyle = THEME.ink; g.lineWidth = Math.max(0.6, u * 0.03);
    g.beginPath(); g.ellipse(x, y - u * 0.15, u * 0.8, u * 0.3, 0.05, 0, TAU); g.fill(); g.stroke();
    g.beginPath(); g.ellipse(x + u * 0.75, y - u * 0.28, u * 0.26, u * 0.17, -0.3, 0, TAU); g.fill(); g.stroke();
    g.strokeStyle = "#5a4028"; g.lineWidth = Math.max(0.8, u * 0.06);
    for (const [lx, ly] of [[-0.45, 0.05], [-0.15, 0.1], [0.2, 0.08], [0.45, 0.05]]) { g.beginPath(); g.moveTo(x + lx * u, y + ly * u - u * 0.05); g.lineTo(x + (lx + 0.12) * u, y + u * 0.32); g.stroke(); }
    g.fillStyle = "rgba(255,255,255,0.85)"; g.beginPath(); g.ellipse(x - u * 0.2, y - u * 0.36, u * 0.45, u * 0.1, 0, 0, TAU); g.fill();
    for (let i = 0; i < 2; i++) {   // 땅에 앉은 독수리
      const vx = x + (i ? 1.3 : -1.2) * u, vy = y + (i ? -0.1 : 0.2) * u, hop = Math.abs(Math.sin(now / 500 + i * 2)) * u * 0.05;
      g.fillStyle = "#3a3028"; g.strokeStyle = THEME.ink; g.lineWidth = Math.max(0.6, u * 0.03);
      g.beginPath(); g.ellipse(vx, vy - u * 0.4 - hop, u * 0.3, u * 0.38, 0, 0, TAU); g.fill(); g.stroke();
      g.fillStyle = "#c8b8a0"; g.beginPath(); g.ellipse(vx + (i ? -0.12 : 0.12) * u, vy - u * 0.82 - hop, u * 0.13, u * 0.12, 0, 0, TAU); g.fill(); g.stroke();
      g.fillStyle = "#d8c060"; g.beginPath(); g.moveTo(vx + (i ? -0.22 : 0.22) * u, vy - u * 0.84 - hop); g.lineTo(vx + (i ? -0.34 : 0.34) * u, vy - u * 0.78 - hop); g.lineTo(vx + (i ? -0.2 : 0.2) * u, vy - u * 0.76 - hop); g.fill();
    }
  }
  for (let i = 0; i < 4; i++) {   // 하늘을 도는 독수리
    const a = now / (5200 + i * 700) * TAU + i * 1.6, r = u * (2.6 + i * 0.7), bx = x + Math.cos(a) * r, by = y - u * (6.5 + i * 0.6) + Math.sin(a) * r * 0.35, flap = Math.sin(now / 900 + i) * 0.15;
    g.fillStyle = "rgba(40,32,26,0.92)"; g.beginPath(); g.moveTo(bx - u * 0.9, by - u * (0.08 + flap)); g.quadraticCurveTo(bx - u * 0.4, by - u * 0.28, bx, by); g.quadraticCurveTo(bx + u * 0.4, by - u * 0.28, bx + u * 0.9, by - u * (0.08 + flap)); g.quadraticCurveTo(bx + u * 0.4, by - u * 0.06, bx, by + u * 0.12); g.quadraticCurveTo(bx - u * 0.4, by - u * 0.06, bx - u * 0.9, by - u * (0.08 + flap)); g.fill();
  }
  g.restore();
}
function drawDikeBeans(st, age, x, y, u, lw, g, now, W2, H2) {   // 754장 논두렁 콩: 둑 위로 줄지어 선 콩 포기. 자라면 잎이 무성, 가을엔 누런 꼬투리
  const autumn = S.wx && S.wx.season === "가을", k = Math.max(0.25, Math.min(1, (age + 1) / 8)), ripe = autumn && age >= ((S.balance || {})["drk.days"] ?? 6);
  g.save();
  for (const [ey, sl] of [[-H2 * 1.02, -0.025], [H2 * 1.01, 0.01]]) {
    for (let i = 0; i < 6; i++) {
      const t = (i + 0.5) / 6, px = x - W2 * 0.92 + t * W2 * 1.84, py = y + ey + t * sl * W2, sway = Math.sin(now / 1100 + i * 1.7) * u * 0.03, h = u * 0.8 * k;
      g.strokeStyle = ripe ? "#8a7038" : "#4a7a2a"; g.lineWidth = Math.max(0.8, u * 0.05); g.beginPath(); g.moveTo(px, py); g.lineTo(px + sway, py - h); g.stroke();
      g.fillStyle = ripe ? "#c8a050" : "#6aa040"; g.strokeStyle = THEME.ink; g.lineWidth = Math.max(0.5, lw * 0.4);
      for (const [dx, dy, r] of [[-0.12, -0.75, -0.5], [0.12, -0.9, 0.5], [0, -1.05, 0]]) { g.beginPath(); g.ellipse(px + sway + dx * u * k * 2.2, py + dy * h, u * 0.17 * k + 0.6, u * 0.11 * k + 0.4, r, 0, TAU); g.fill(); g.stroke(); }
      if (ripe) { g.fillStyle = "#a07a30"; for (const dy of [-0.5, -0.7]) { g.beginPath(); g.ellipse(px + sway + u * 0.08, py + dy * h, u * 0.06, u * 0.17, 0.3, 0, TAU); g.fill(); } }
    }
  }
  g.restore();
}
function drawRackPersimmons(st, x, y, u, now) {   // 753장: 덕장에 줄줄이 꿴 감(주황)·곶감(분 핀 갈색), 내려앉은 직박구리 떼, 둘러친 새막이 발
  const g = ctx, fi = st[5] || {}, gam = fi["감"] || 0, got = fi["곶감"] || 0, n = gam + got, top = y - u * 2.1;
  g.save();
  const strands = Math.min(5, Math.ceil(n / 4));
  let k = 0;
  for (let s = 0; s < strands; s++) {
    const sx = x + (-0.95 + 1.9 * (s + 0.5) / strands) * u + u * 0.12, sway = Math.sin(now / 800 + s) * u * 0.04;
    g.strokeStyle = "#c9b48a"; g.lineWidth = Math.max(1, u * 0.03); g.beginPath(); g.moveTo(sx, top); g.lineTo(sx + sway, top + u * 1.35); g.stroke();
    for (let j = 0; j < 4 && k < n; j++, k++) {
      const dried = k >= gam, cx = sx + sway * (j + 1) / 4, cy = top + u * (0.25 + j * 0.3);
      g.fillStyle = dried ? "#a8582a" : "#f08a2a"; g.strokeStyle = THEME.ink; g.lineWidth = Math.max(0.6, u * 0.025);
      g.beginPath(); g.ellipse(cx, cy, u * (dried ? 0.11 : 0.13), u * (dried ? 0.1 : 0.12), 0, 0, TAU); g.fill(); g.stroke();
      if (dried) { g.fillStyle = "rgba(255,250,235,0.55)"; g.beginPath(); g.ellipse(cx - u * 0.03, cy - u * 0.02, u * 0.06, u * 0.05, 0, 0, TAU); g.fill(); }
      g.fillStyle = "#4a6a2a"; g.fillRect(cx - u * 0.04, cy - u * 0.14, u * 0.08, u * 0.04);
    }
  }
  if (fi["직박"] != null) {   // 직박구리: 잿빛 몸, 볼에 밤색 점, 삐죽한 머리깃, 긴 꼬리
    for (let i = 0; i < 3; i++) {
      const bx = x + (-0.9 + i * 0.85) * u, hop = Math.abs(Math.sin(now / 260 + i * 2)) * u * 0.06, by = top - u * 0.12 - hop, dir = i % 2 ? -1 : 1, peck = Math.sin(now / 180 + i) > 0.6 ? 0.35 : 0;
      g.save(); g.translate(bx, by); g.scale(dir, 1);
      g.fillStyle = "#7a7e86"; g.strokeStyle = THEME.ink; g.lineWidth = Math.max(0.6, u * 0.025);
      g.beginPath(); g.moveTo(-u * 0.18, -u * 0.02); g.lineTo(-u * 0.42, u * 0.1); g.lineTo(-u * 0.4, u * 0.02); g.lineTo(-u * 0.16, -u * 0.08); g.closePath(); g.fill(); g.stroke();
      g.beginPath(); g.ellipse(0, -u * 0.08, u * 0.2, u * 0.13, -0.2, 0, TAU); g.fill(); g.stroke();
      g.save(); g.rotate(peck); g.beginPath(); g.arc(u * 0.17, -u * 0.2, u * 0.1, 0, TAU); g.fill(); g.stroke();
      g.beginPath(); g.moveTo(u * 0.12, -u * 0.28); g.lineTo(u * 0.06, -u * 0.38); g.lineTo(u * 0.18, -u * 0.3); g.fill();
      g.fillStyle = "#8a4a2a"; g.beginPath(); g.arc(u * 0.17, -u * 0.17, u * 0.04, 0, TAU); g.fill();
      g.fillStyle = "#222"; g.beginPath(); g.moveTo(u * 0.26, -u * 0.22); g.lineTo(u * 0.36, -u * 0.2); g.lineTo(u * 0.26, -u * 0.17); g.fill();
      g.beginPath(); g.arc(u * 0.2, -u * 0.22, Math.max(0.6, u * 0.02), 0, TAU); g.fill(); g.restore();
      g.restore();
    }
    if (Math.sin(now / 400) > 0) { g.fillStyle = "#3a3a3a"; g.font = `bold ${Math.max(9, u * 0.32)}px sans-serif`; g.textAlign = "center"; g.fillText("삐이익!", x, top - u * 0.6); }
  }
  if (fi["발"]) {   // 새막이 발: 덕장 앞을 가린 성긴 대발
    g.globalAlpha = 0.72; g.fillStyle = "#d8c088"; g.strokeStyle = "#6a5228"; g.lineWidth = Math.max(0.6, u * 0.025);
    g.fillRect(x - u * 1.45, top - u * 0.15, u * 2.9, u * 1.9); g.strokeRect(x - u * 1.45, top - u * 0.15, u * 2.9, u * 1.9);
    g.strokeStyle = "rgba(106,82,40,0.6)";
    for (let i = 1; i < 18; i++) { const xx = x - u * 1.45 + i * u * 2.9 / 18; g.beginPath(); g.moveTo(xx, top - u * 0.15); g.lineTo(xx, top + u * 1.75); g.stroke(); }
    g.globalAlpha = 1; g.strokeStyle = "#5a3a18"; g.lineWidth = Math.max(0.8, u * 0.04);
    for (const yy of [0.25, 1.35]) { g.beginPath(); g.moveTo(x - u * 1.45, top + yy * u); g.lineTo(x + u * 1.45, top + yy * u); g.stroke(); }
  }
  g.restore();
}
function drawBoktoHearth(g, x, y, sc) {   // 776장 복토: 부뚜막(불 왼쪽 돌) 위에 꾹꾹 바른 흙덩이와 손자국
  g.save();
  const bx = x - sc * 1.35, by = y + sc * 0.5, s = sc * 0.5;
  g.fillStyle = "#7a5030"; g.strokeStyle = THEME.ink; g.lineWidth = Math.max(0.6, sc * 0.03);
  g.beginPath(); g.moveTo(bx - s, by + s * 0.35); g.quadraticCurveTo(bx - s * 0.7, by - s * 0.55, bx, by - s * 0.6); g.quadraticCurveTo(bx + s * 0.75, by - s * 0.5, bx + s, by + s * 0.35); g.closePath(); g.fill(); g.stroke();
  g.strokeStyle = "#5a381e"; g.lineWidth = Math.max(0.5, sc * 0.025);
  for (let i = -1; i <= 1; i++) { g.beginPath(); g.moveTo(bx + i * s * 0.28, by - s * 0.35); g.lineTo(bx + i * s * 0.3, by + s * 0.1); g.stroke(); }
  g.fillStyle = "#e8c050"; g.beginPath(); g.arc(bx + s * 0.55, by - s * 0.55, s * 0.13, 0, TAU); g.fill();
  g.restore();
}
function drawWhiteEyes(g, x, y, sc, now, n) {   // 775장 동박새: 동백 우듬지에 매달린 연둣빛 작은 새들, 눈가에 흰 테
  g.save();
  for (let i = 0; i < n; i++) {
    const a = i * 2.39 + 0.7, r = 0.35 + (i % 3) * 0.3, hop = Math.max(0, Math.sin(now / 260 + i * 1.3)) * sc * 0.08;
    const bx = x + Math.cos(a) * r * sc * 1.6, by = y - sc * 3.0 + Math.sin(a) * r * sc * 1.0 - hop, s = sc * 0.26, f = (i % 2) ? 1 : -1;
    g.fillStyle = "#9cc040"; g.strokeStyle = THEME.ink; g.lineWidth = Math.max(0.5, sc * 0.02);
    g.beginPath(); g.ellipse(bx, by, s, s * 0.7, f * 0.3, 0, TAU); g.fill(); g.stroke();
    g.fillStyle = "#e8e0a0"; g.beginPath(); g.ellipse(bx - f * s * 0.1, by + s * 0.3, s * 0.6, s * 0.3, 0, 0, TAU); g.fill();
    g.fillStyle = "#9cc040"; g.beginPath(); g.arc(bx + f * s * 0.8, by - s * 0.4, s * 0.5, 0, TAU); g.fill(); g.stroke();
    g.fillStyle = "#ffffff"; g.beginPath(); g.arc(bx + f * s * 0.95, by - s * 0.45, s * 0.22, 0, TAU); g.fill();
    g.fillStyle = THEME.ink; g.beginPath(); g.arc(bx + f * s * 0.95, by - s * 0.45, s * 0.1, 0, TAU); g.fill();
    g.strokeStyle = THEME.ink; g.lineWidth = Math.max(0.6, sc * 0.025); g.beginPath(); g.moveTo(bx + f * s * 1.25, by - s * 0.4); g.lineTo(bx + f * s * 1.6, by - s * 0.3); g.stroke();
    g.strokeStyle = "#6a8a30"; g.beginPath(); g.moveTo(bx - f * s * 0.9, by + s * 0.1); g.lineTo(bx - f * s * 1.4, by + s * 0.35); g.stroke();
  }
  g.restore();
}
function drawJowangBowl(g, x, y, sc, now) {   // 773장 조왕중발: 부뚜막 돌 위 하얀 사발에 맑은 물
  const u = sc * 0.55;
  g.save();
  g.fillStyle = "#8a8070"; g.strokeStyle = THEME.ink; g.lineWidth = Math.max(0.6, sc * 0.025); g.beginPath(); g.ellipse(x, y, u * 0.6, u * 0.25, 0, 0, TAU); g.fill(); g.stroke();
  g.fillStyle = "#f4f0e4"; g.beginPath(); g.moveTo(x - u * 0.38, y - u * 0.45); g.quadraticCurveTo(x - u * 0.35, y - u * 0.05, x, y - u * 0.02); g.quadraticCurveTo(x + u * 0.35, y - u * 0.05, x + u * 0.38, y - u * 0.45); g.closePath(); g.fill(); g.stroke();
  g.fillStyle = "#bfe0f0"; g.beginPath(); g.ellipse(x, y - u * 0.45, u * 0.38, u * 0.1, 0, 0, TAU); g.fill(); g.stroke();
  const t = (now / 1800) % 1; g.fillStyle = `rgba(255,255,255,${0.8 * (1 - t)})`; g.beginPath(); g.arc(x + u * 0.12, y - u * 0.47, u * 0.04 + t * u * 0.06, 0, TAU); g.fill();
  g.restore();
}
function drawWellStraw(st, x, y, sc, now) {   // 772장 용알 뜨기: 먼저 뜬 사람이 띄운 지푸라기가 우물 물에 동동
  const g = ctx, cx = x, cy = y - sc * 0.9;
  g.save();
  g.strokeStyle = "#e8c860"; g.lineWidth = Math.max(1, sc * 0.05); g.lineCap = "round";
  for (let i = 0; i < 3; i++) { const a = now / 3000 + i * 2.1, r = sc * 0.35, px = cx + Math.cos(a) * r, py = cy + Math.sin(a) * r * 0.3; g.beginPath(); g.moveTo(px - sc * 0.28, py); g.quadraticCurveTo(px, py - sc * 0.05, px + sc * 0.28, py + sc * 0.03); g.stroke(); }
  g.fillStyle = "rgba(255,250,220,0.55)"; g.beginPath(); g.ellipse(cx, cy, sc * 0.1, sc * 0.05, 0, 0, TAU); g.fill();
  g.restore();
}
function drawHungSieve(st, x, y, sc, now, ghost) {   // 771장 체: 집 왼쪽 벽에 걸린 둥근 체. 설날 밤엔 야광귀가 그 앞에서 구멍을 센다
  const g = ctx, cx = x - sc * 1.55, cy = y - sc * 0.6, r = sc * 0.48;
  g.save();
  g.strokeStyle = "#4a3018"; g.lineWidth = Math.max(0.5, sc * 0.02); g.beginPath(); g.moveTo(cx, cy - r); g.lineTo(cx, cy - r - sc * 0.12); g.stroke();
  g.fillStyle = "rgba(200,170,120,0.35)"; g.beginPath(); g.arc(cx, cy, r, 0, TAU); g.fill();
  g.save(); g.beginPath(); g.arc(cx, cy, r * 0.92, 0, TAU); g.clip();
  g.strokeStyle = "rgba(90,60,30,0.7)"; g.lineWidth = Math.max(0.4, sc * 0.012);
  for (let k = -4; k <= 4; k++) { const o = k * r * 0.22; g.beginPath(); g.moveTo(cx + o, cy - r); g.lineTo(cx + o, cy + r); g.moveTo(cx - r, cy + o); g.lineTo(cx + r, cy + o); g.stroke(); }
  g.restore();
  g.strokeStyle = "#8a6030"; g.lineWidth = Math.max(1, sc * 0.07); g.beginPath(); g.arc(cx, cy, r, 0, TAU); g.stroke();
  g.strokeStyle = THEME.ink; g.lineWidth = Math.max(0.5, sc * 0.02); g.beginPath(); g.arc(cx, cy, r + sc * 0.035, 0, TAU); g.stroke();
  if (ghost) {   // 야광귀: 푸르스름하게 빛나는 작은 도깨비가 손가락으로 구멍을 짚는다
    const gx = cx - sc * 0.75, gy = cy + sc * 0.6 + Math.sin(now / 500) * sc * 0.05, s = sc * 0.6;
    g.fillStyle = "rgba(150,220,255,0.25)"; g.beginPath(); g.arc(gx, gy - s * 0.6, s * 1.3, 0, TAU); g.fill();
    g.fillStyle = "#bfe8f8"; g.strokeStyle = THEME.ink; g.lineWidth = Math.max(0.6, sc * 0.025);
    g.beginPath(); g.moveTo(gx - s * 0.45, gy); g.quadraticCurveTo(gx - s * 0.55, gy - s * 1.3, gx, gy - s * 1.45); g.quadraticCurveTo(gx + s * 0.55, gy - s * 1.3, gx + s * 0.45, gy); g.quadraticCurveTo(gx, gy + s * 0.15, gx - s * 0.45, gy); g.fill(); g.stroke();
    g.fillStyle = "#f8f0a0"; g.beginPath(); g.moveTo(gx - s * 0.1, gy - s * 1.4); g.lineTo(gx, gy - s * 1.75); g.lineTo(gx + s * 0.1, gy - s * 1.4); g.fill();
    g.fillStyle = THEME.ink; for (const d of [-1, 1]) { g.beginPath(); g.arc(gx + d * s * 0.16, gy - s * 0.95, s * 0.06, 0, TAU); g.fill(); }
    g.strokeStyle = "#bfe8f8"; g.lineWidth = Math.max(1, sc * 0.06); g.lineCap = "round"; g.beginPath(); g.moveTo(gx + s * 0.35, gy - s * 0.7); g.lineTo(cx - r * 0.5 + Math.sin(now / 300) * r * 0.3, cy + r * 0.2); g.stroke();
    g.fillStyle = "#e8f8ff"; g.font = `bold ${Math.max(7, sc * 0.26)}px sans-serif`; g.textAlign = "center"; g.fillText(["하나", "둘", "셋", "어라?"][Math.floor(now / 900) % 4], gx, gy - s * 2.0);
  }
  g.restore();
}
function drawVinegarJar(st, x, y, sc, now) {   // 769장 초단지: 집 앞 부뚜막 곁 배부른 단지, 삼베 덮개, 시큼한 김
  const g = ctx, jx = x + sc * 1.8, jy = y + sc * 0.45, u = sc * 0.85;
  g.save();
  g.fillStyle = "rgba(40,30,20,0.25)"; g.beginPath(); g.ellipse(jx, jy + u * 0.05, u * 0.55, u * 0.18, 0, 0, TAU); g.fill();
  g.fillStyle = "#7a5030"; g.strokeStyle = THEME.ink; g.lineWidth = Math.max(0.7, sc * 0.035);
  g.beginPath(); g.moveTo(jx - u * 0.25, jy); g.quadraticCurveTo(jx - u * 0.62, jy - u * 0.5, jx - u * 0.3, jy - u * 0.95); g.lineTo(jx + u * 0.3, jy - u * 0.95); g.quadraticCurveTo(jx + u * 0.62, jy - u * 0.5, jx + u * 0.25, jy); g.closePath(); g.fill(); g.stroke();
  g.fillStyle = "rgba(255,230,190,0.35)"; g.beginPath(); g.ellipse(jx - u * 0.2, jy - u * 0.55, u * 0.08, u * 0.2, 0.2, 0, TAU); g.fill();
  g.fillStyle = "#e8dcc0"; g.beginPath(); g.ellipse(jx, jy - u * 0.97, u * 0.36, u * 0.12, 0, 0, TAU); g.fill(); g.stroke();
  g.strokeStyle = "#8a6a48"; g.lineWidth = Math.max(0.5, sc * 0.02); g.beginPath(); g.moveTo(jx - u * 0.33, jy - u * 0.9); g.lineTo(jx + u * 0.33, jy - u * 0.9); g.stroke();
  g.strokeStyle = "rgba(220,230,200,0.6)"; g.lineWidth = Math.max(0.6, sc * 0.025);
  for (let i = 0; i < 2; i++) { const t = ((now / 2200 + i * 0.5) % 1), wy = jy - u * (1.1 + t * 0.6), wx = jx + Math.sin(t * 6 + i) * u * 0.12; g.globalAlpha = 1 - t; g.beginPath(); g.moveTo(wx, wy); g.quadraticCurveTo(wx + u * 0.1, wy - u * 0.1, wx, wy - u * 0.2); g.stroke(); }
  g.restore();
}
function drawPepper(g, x, y, u, now, st) {   // 779장 고추 포기: 지주에 묶인 덤불, 0 잎, 1 풋고추, 2 붉은 고추
  g.save();
  g.fillStyle = "rgba(40,30,20,0.25)"; g.beginPath(); g.ellipse(x, y + u * 0.04, u * 0.42, u * 0.16, 0, 0, TAU); g.fill();
  g.fillStyle = "#8a6a3a"; g.beginPath(); g.ellipse(x, y, u * 0.3, u * 0.1, 0, 0, TAU); g.fill();   // 북돋운 흙
  g.strokeStyle = "#a08050"; g.lineWidth = Math.max(1, u * 0.05); g.lineCap = "round"; g.beginPath(); g.moveTo(x + u * 0.12, y); g.lineTo(x + u * 0.12, y - u * 1.0); g.stroke();   // 지주
  const sw = Math.sin(now / 1400 + x * 0.1) * u * 0.03, H = u * (st > 0 ? 0.85 : 0.55);
  g.strokeStyle = "#4a7a2a"; g.lineWidth = Math.max(0.8, u * 0.04); g.beginPath(); g.moveTo(x, y); g.lineTo(x + sw, y - H); g.stroke();
  const leaves = [[-0.22, 0.3, -0.6], [0.2, 0.42, 0.6], [-0.18, 0.6, -0.4], [0.16, 0.72, 0.5], [0, 0.92, 0]];
  g.strokeStyle = THEME.ink; g.lineWidth = Math.max(0.4, u * 0.015);
  for (const [lx, ly, a] of leaves) { const yy = y - H * ly; g.fillStyle = "#5a9a3a"; g.beginPath(); g.ellipse(x + lx * u + sw * ly, yy, u * 0.16, u * 0.07, a, 0, TAU); g.fill(); g.stroke(); }
  if (st > 0) {
    const col = st === 2 ? "#d02a1a" : "#3a8a2a", hi = st === 2 ? "#f07060" : "#7ac05a";
    for (const [px, py, a] of [[-0.16, 0.38, 0.25], [0.18, 0.5, -0.2], [-0.1, 0.66, 0.15], [0.12, 0.28, -0.1], [0.02, 0.56, 0.05]]) {
      const cx = x + px * u + sw * py, cy = y - H * py;
      g.save(); g.translate(cx, cy); g.rotate(a);
      g.fillStyle = col; g.beginPath(); g.moveTo(-u * 0.04, 0); g.quadraticCurveTo(-u * 0.05, u * 0.2, u * 0.01, u * 0.28); g.quadraticCurveTo(u * 0.05, u * 0.16, u * 0.04, 0); g.closePath(); g.fill(); g.stroke();
      g.fillStyle = hi; g.beginPath(); g.ellipse(-u * 0.012, u * 0.08, u * 0.01, u * 0.05, 0, 0, TAU); g.fill();
      g.fillStyle = "#3a6a1a"; g.fillRect(-u * 0.03, -u * 0.035, u * 0.06, u * 0.04);
      g.restore();
    }
  } else { g.fillStyle = "#f8f8f0"; for (const [px, py] of [[-0.1, 0.7], [0.1, 0.5]]) { g.beginPath(); g.arc(x + px * u, y - H * py, u * 0.035, 0, TAU); g.fill(); } }
  g.restore();
}
function drawHollyhock(g, x, y, u, now, lv, wild) {   // 768장 접시꽃: 키 큰 꽃대에 접시 같은 꽃이 아래서부터 피어 오른다 (lv 0 잎, 0.15~1 꽃 높이, 2 씨꼬투리)
  g.save();
  g.fillStyle = "rgba(40,30,20,0.25)"; g.beginPath(); g.ellipse(x, y + u * 0.05, u * (wild ? 0.8 : 0.4), u * 0.2, 0, 0, TAU); g.fill();
  const n = wild ? 4 : 1, cols = ["#e85a8a", "#f4a0c0", "#c8344a", "#f8e0e8"];
  for (let i = 0; i < n; i++) {
    const dx = n === 1 ? 0 : (i / (n - 1) * 2 - 1) * u * 0.55, bx = x + dx, sw = Math.sin(now / 1600 + i * 1.7) * u * 0.04;
    for (const s of [-1, 1]) { g.fillStyle = "#5a9a3a"; g.strokeStyle = THEME.ink; g.lineWidth = Math.max(0.5, u * 0.02); g.beginPath(); g.ellipse(bx + s * u * 0.2, y - u * 0.06, u * 0.2, u * 0.12, s * 0.3, 0, TAU); g.fill(); g.stroke(); }
    if (lv <= 0) continue;
    const H = u * (2.4 + (i % 2) * 0.4), tx = bx + sw;
    g.strokeStyle = lv >= 2 ? "#8a7048" : "#4a7a2a"; g.lineWidth = Math.max(1, u * 0.06); g.lineCap = "round"; g.beginPath(); g.moveTo(bx, y); g.quadraticCurveTo(bx, y - H * 0.5, tx, y - H); g.stroke();
    const K = 7;
    for (let k = 0; k < K; k++) {
      const t = (k + 0.5) / K, fx = bx + (tx - bx) * t + (k % 2 ? 1 : -1) * u * 0.1, fy = y - H * t;
      if (lv >= 2) { g.fillStyle = "#a08858"; g.beginPath(); g.arc(fx, fy, u * 0.07, 0, TAU); g.fill(); continue; }
      if (t <= lv) { const r = u * (0.2 - t * 0.06); g.fillStyle = cols[(i + k) % cols.length]; g.strokeStyle = THEME.ink; g.lineWidth = Math.max(0.4, u * 0.015);
        g.beginPath(); for (let q = 0; q < 5; q++) { const a = q / 5 * TAU + i; g.ellipse(fx + Math.cos(a) * r * 0.45, fy + Math.sin(a) * r * 0.35, r * 0.55, r * 0.45, a, 0, TAU); } g.fill(); g.stroke();
        g.fillStyle = "#f8e878"; g.beginPath(); g.arc(fx, fy, r * 0.25, 0, TAU); g.fill(); }
      else { g.fillStyle = "#7aaa4a"; g.beginPath(); g.ellipse(fx, fy, u * 0.06, u * 0.09, 0, 0, TAU); g.fill(); }
    }
  }
  g.restore();
}
function drawNameplate(st, x, y, sc) {   // 767장 문패: 문간 기둥에 걸린 나무판, 숯으로 쓴 이름
  const g = ctx, name = String(st[5]["문패"]).slice(0, 6), px = x + sc * 1.05, py = y - sc * 0.7, w = sc * (0.6 + name.length * 0.3), h = sc * 0.55;
  g.save();
  g.strokeStyle = "#5a3a20"; g.lineWidth = Math.max(0.6, sc * 0.03); g.beginPath(); g.moveTo(px - w * 0.3, py - h * 0.5); g.lineTo(px, py - h * 0.95); g.lineTo(px + w * 0.3, py - h * 0.5); g.stroke();
  g.fillStyle = "rgba(40,30,20,0.25)"; g.fillRect(px - w / 2 + sc * 0.05, py - h / 2 + sc * 0.06, w, h);
  g.fillStyle = "#c8a070"; g.strokeStyle = THEME.ink; g.lineWidth = Math.max(0.7, sc * 0.04); g.beginPath(); g.rect(px - w / 2, py - h / 2, w, h); g.fill(); g.stroke();
  g.strokeStyle = "rgba(120,80,40,0.45)"; g.lineWidth = Math.max(0.4, sc * 0.015); for (const k of [-0.25, 0.2]) { g.beginPath(); g.moveTo(px - w / 2 + sc * 0.05, py + h * k); g.quadraticCurveTo(px, py + h * (k + 0.08), px + w / 2 - sc * 0.05, py + h * k); g.stroke(); }
  g.fillStyle = "#2a2018"; g.beginPath(); g.arc(px, py - h * 0.5, sc * 0.035, 0, TAU); g.fill();
  g.fillStyle = "#22180f"; g.font = `bold ${Math.max(8, sc * 0.4)}px sans-serif`; g.textAlign = "center"; g.textBaseline = "middle"; g.fillText(name, px, py + sc * 0.02);
  g.restore();
}
function drawLycoris(g, x, y, u, now, st, wild) {   // 766장 상사화: 봄엔 길쭉한 잎 무더기, 늦여름엔 잎 없이 맨 꽃대 끝에 연분홍 나팔꽃 송이
  g.save();
  g.fillStyle = "rgba(40,30,20,0.25)"; g.beginPath(); g.ellipse(x, y + u * 0.05, u * (wild ? 0.8 : 0.4), u * 0.2, 0, 0, TAU); g.fill();
  if (st === 0) { g.fillStyle = "#8a6a48"; g.beginPath(); g.ellipse(x, y, u * 0.25, u * 0.08, 0, 0, TAU); g.fill(); g.restore(); return; }
  const n = wild ? 6 : 3;
  for (let i = 0; i < n; i++) {
    const t = n === 1 ? 0.5 : i / (n - 1), dx = (t * 2 - 1) * u * (wild ? 0.6 : 0.25), sw = Math.sin(now / 1400 + i) * u * 0.03;
    if (st === 1) { for (const s of [-1, 1]) { g.strokeStyle = "#4a8a32"; g.lineWidth = Math.max(1, u * 0.08); g.lineCap = "round"; g.beginPath(); g.moveTo(x + dx, y); g.quadraticCurveTo(x + dx + s * u * 0.25, y - u * 0.4, x + dx + s * u * 0.45 + sw, y - u * 0.55); g.stroke(); } continue; }
    const top = y - u * (1.2 + (i % 2) * 0.2);
    g.strokeStyle = "#5a8a3a"; g.lineWidth = Math.max(0.8, u * 0.04); g.beginPath(); g.moveTo(x + dx, y); g.lineTo(x + dx + sw, top); g.stroke();
    for (let k = 0; k < 5; k++) { const a = -Math.PI / 2 + (k - 2) * 0.55, fx = x + dx + sw + Math.cos(a) * u * 0.18, fy = top + Math.sin(a) * u * 0.12 + u * 0.05;
      g.fillStyle = "#f2a8c0"; g.strokeStyle = THEME.ink; g.lineWidth = Math.max(0.4, u * 0.015); g.beginPath(); g.ellipse(fx, fy, u * 0.14, u * 0.06, a, 0, TAU); g.fill(); g.stroke(); }
    g.fillStyle = "#e07898"; g.beginPath(); g.arc(x + dx + sw, top, u * 0.06, 0, TAU); g.fill();
  }
  g.restore();
}
function drawWolfberry(g, x, y, u, now) {   // 765장 구기자: 활처럼 휜 가시 가지, 가는 잎, 가을엔 길쭉한 빨간 열매가 조롱조롱
  g.save();
  g.fillStyle = "rgba(30,40,10,0.22)"; g.beginPath(); g.ellipse(x, y + u * 0.08, u * 0.95, u * 0.28, 0, 0, TAU); g.fill();
  for (let i = 0; i < 8; i++) {
    const t = i / 7, dir = t * 2 - 1, sw = Math.sin(now / 1500 + i) * u * 0.03;
    const tx = x + dir * u * 1.0 + sw, ty = y - u * (0.25 + (1 - Math.abs(dir)) * 0.5), cx = x + dir * u * 0.35, cy = y - u * (1.0 + (1 - Math.abs(dir)) * 0.4);
    g.strokeStyle = THEME.ink; g.lineWidth = Math.max(0.8, u * 0.045); g.beginPath(); g.moveTo(x + dir * u * 0.08, y); g.quadraticCurveTo(cx, cy, tx, ty); g.stroke();
    g.strokeStyle = "#8a7a5a"; g.lineWidth = Math.max(0.5, u * 0.028); g.stroke();
    for (let k = 1; k <= 5; k++) {
      const s = 0.2 + k * 0.15, a = 1 - s, bx = a * a * (x + dir * u * 0.08) + 2 * a * s * cx + s * s * tx, by = a * a * y + 2 * a * s * cy + s * s * ty;
      g.fillStyle = k % 2 ? "#6a9a44" : "#5a8a3a"; g.beginPath(); g.ellipse(bx + (k % 2 ? 1 : -1) * u * 0.07, by - u * 0.02, u * 0.1, u * 0.03, k % 2 ? 0.6 : -0.6, 0, TAU); g.fill();
      if ((i + k) % 2 === 0) { g.fillStyle = "#e0303a"; g.strokeStyle = THEME.ink; g.lineWidth = Math.max(0.3, u * 0.012); g.beginPath(); g.ellipse(bx, by + u * 0.07, u * 0.045, u * 0.075, 0.2, 0, TAU); g.fill(); g.stroke(); g.fillStyle = "rgba(255,255,255,0.6)"; g.beginPath(); g.arc(bx - u * 0.012, by + u * 0.05, u * 0.012, 0, TAU); g.fill(); }
    }
  }
  g.restore();
}
function drawFourOClock(g, x, y, u, now, grown, open) {   // 764장 분꽃: 동그랗게 퍼진 덤불, 해 질 녘이면 나팔꽃 닮은 진분홍·노랑 꽃이 활짝, 낮엔 오므린 봉오리
  g.save();
  g.fillStyle = "rgba(30,40,10,0.22)"; g.beginPath(); g.ellipse(x, y + u * 0.08, u * (grown ? 0.85 : 0.35), u * 0.25, 0, 0, TAU); g.fill();
  if (!grown) { g.strokeStyle = "#4a7a2a"; g.lineWidth = Math.max(0.8, u * 0.05); g.beginPath(); g.moveTo(x, y); g.lineTo(x, y - u * 0.35); g.stroke(); for (const s of [-1, 1]) { g.fillStyle = "#6aa848"; g.beginPath(); g.ellipse(x + s * u * 0.12, y - u * 0.3, u * 0.13, u * 0.06, s * 0.4, 0, TAU); g.fill(); } g.restore(); return; }
  g.strokeStyle = THEME.ink; g.lineWidth = Math.max(0.5, u * 0.02);
  for (const [bx, by, r] of [[-0.45, -0.3, 0.36], [0.45, -0.32, 0.36], [0, -0.55, 0.42], [-0.2, -0.2, 0.32], [0.22, -0.18, 0.3]]) { g.fillStyle = "#4e8a34"; g.beginPath(); g.arc(x + bx * u, y + by * u, r * u, 0, TAU); g.fill(); g.stroke(); }
  g.fillStyle = "rgba(200,240,170,0.35)"; for (let i = 0; i < 8; i++) { const a = i * 2.3; g.beginPath(); g.ellipse(x + Math.cos(a) * u * 0.45, y - u * 0.4 + Math.sin(a) * u * 0.2, u * 0.1, u * 0.045, a, 0, TAU); g.fill(); }
  const cols = ["#e03a8a", "#f2c83a", "#e03a8a", "#f08ab0", "#e03a8a", "#f2c83a", "#e03a8a"];
  for (let i = 0; i < 7; i++) {
    const a = i * 2.6 + 0.3, fx = x + Math.cos(a) * u * (0.25 + (i % 3) * 0.15), fy = y - u * (0.45 + Math.sin(a) * 0.22), c = cols[i];
    g.fillStyle = c; g.strokeStyle = THEME.ink; g.lineWidth = Math.max(0.4, u * 0.015);
    if (open) { g.beginPath(); for (let k = 0; k < 5; k++) { const q = k * 1.2566 + now / 4000; g.lineTo(fx + Math.cos(q) * u * 0.13, fy + Math.sin(q) * u * 0.1); g.lineTo(fx + Math.cos(q + 0.63) * u * 0.1, fy + Math.sin(q + 0.63) * u * 0.08); } g.closePath(); g.fill(); g.stroke(); g.fillStyle = "rgba(255,255,255,0.75)"; g.beginPath(); g.arc(fx, fy, u * 0.03, 0, TAU); g.fill(); }
    else { g.beginPath(); g.ellipse(fx, fy - u * 0.04, u * 0.035, u * 0.09, 0.2, 0, TAU); g.fill(); g.stroke(); }
  }
  g.restore();
}
function drawCamellia(g, x, y, u, now, st) {   // 763장 동백: 반질반질 짙은 늘푸른 잎, 겨울엔 새빨간 꽃과 발치에 통째로 떨어진 꽃, 가을엔 동그란 열매
  g.save();
  g.fillStyle = "rgba(20,30,10,0.25)"; g.beginPath(); g.ellipse(x, y + u * 0.08, u * 1.0, u * 0.3, 0, 0, TAU); g.fill();
  if (st === 2) { for (const [fx, fy] of [[-0.7, 0.05], [0.55, 0.12], [-0.2, 0.22], [0.9, -0.02]]) { g.fillStyle = "#d42a38"; g.strokeStyle = THEME.ink; g.lineWidth = Math.max(0.4, u * 0.015); g.beginPath(); g.arc(x + fx * u, y + fy * u, u * 0.1, 0, TAU); g.fill(); g.stroke(); g.fillStyle = "#f2d040"; g.beginPath(); g.arc(x + fx * u, y + fy * u, u * 0.035, 0, TAU); g.fill(); } }
  inked(g, THEME.trunk, Math.max(0.6, u * 0.03), (c) => rrect(c, x - u * 0.09, y - u * 0.9, u * 0.18, u * 0.9, u * 0.05));
  const blobs = [[0, -1.55, 0.6], [-0.45, -1.25, 0.48], [0.45, -1.25, 0.48], [-0.2, -1.9, 0.42], [0.25, -1.95, 0.4], [0, -1.15, 0.5]];
  for (const [bx, by, r] of blobs) { g.fillStyle = "#2a5a30"; g.strokeStyle = THEME.ink; g.lineWidth = Math.max(0.6, u * 0.025); g.beginPath(); g.arc(x + bx * u, y + by * u, r * u, 0, TAU); g.fill(); g.stroke(); }
  g.fillStyle = "rgba(200,240,190,0.35)"; for (let i = 0; i < 9; i++) { const a = i * 2.4, r = 0.25 + (i % 3) * 0.15; g.beginPath(); g.ellipse(x + Math.cos(a) * r * u, y - u * 1.5 + Math.sin(a) * r * u * 0.7, u * 0.09, u * 0.04, a, 0, TAU); g.fill(); }
  if (st === 2 || st === 1) {
    for (let i = 0; i < 16; i++) {
      const a = i * 2.39 + 0.4, r = 0.12 + (i % 4) * 0.16, fx = x + Math.cos(a) * r * u * 1.35, fy = y - u * 1.5 + Math.sin(a) * r * u * 0.95;
      if (st === 2) { g.fillStyle = "#d42a38"; g.strokeStyle = THEME.ink; g.lineWidth = Math.max(0.4, u * 0.015); g.beginPath(); g.arc(fx, fy, u * 0.13, 0, TAU); g.fill(); g.stroke(); g.fillStyle = "#f2d040"; g.beginPath(); g.arc(fx, fy, u * 0.04, 0, TAU); g.fill(); }
      else { g.fillStyle = "#a8743a"; g.strokeStyle = THEME.ink; g.lineWidth = Math.max(0.4, u * 0.015); g.beginPath(); g.arc(fx, fy, u * 0.08, 0, TAU); g.fill(); g.stroke(); }
    }
  }
  g.restore();
}
function drawForsythia(g, x, y, u, now, st) {   // 762장 개나리: 활처럼 휘어 늘어진 가지, 봄엔 노란 종꽃이 가지마다. st 0 갓 꽂은 가지, 1 뿌리 내린 덤불, 2 큰 덤불
  g.save();
  const season = S.wx && S.wx.season, spring = season === "봄", winter = season === "겨울";
  if (st === 0) {
    g.fillStyle = "rgba(60,40,20,0.3)"; g.beginPath(); g.ellipse(x, y, u * 0.25, u * 0.08, 0, 0, TAU); g.fill();
    g.strokeStyle = THEME.ink; g.lineWidth = Math.max(1, u * 0.07); g.lineCap = "round"; g.beginPath(); g.moveTo(x, y); g.lineTo(x + u * 0.2, y - u * 0.75); g.stroke();
    g.strokeStyle = "#8a7a4a"; g.lineWidth = Math.max(0.6, u * 0.045); g.stroke();
    g.fillStyle = spring ? "#f2d03a" : "#7aa848"; for (const t of [0.5, 0.8]) { g.beginPath(); g.arc(x + u * 0.2 * t + u * 0.06, y - u * 0.75 * t, u * 0.06, 0, TAU); g.fill(); }
    g.restore(); return;
  }
  const n = st === 2 ? 11 : 7, span = st === 2 ? 1.25 : 0.85;
  g.fillStyle = "rgba(30,40,10,0.22)"; g.beginPath(); g.ellipse(x, y + u * 0.1, u * span, u * span * 0.3, 0, 0, TAU); g.fill();
  for (let i = 0; i < n; i++) {
    const t = i / (n - 1), dir = t * 2 - 1, sw = Math.sin(now / 1300 + i) * u * 0.03;
    const tx = x + dir * u * span * 1.05 + sw, ty = y - u * (0.15 + (1 - Math.abs(dir)) * 0.2), cx = x + dir * u * span * 0.4, cy = y - u * (0.9 + (1 - Math.abs(dir)) * 0.6) * (st === 2 ? 1.2 : 0.9);
    g.strokeStyle = THEME.ink; g.lineWidth = Math.max(0.8, u * 0.05); g.beginPath(); g.moveTo(x + dir * u * 0.1, y); g.quadraticCurveTo(cx, cy, tx, ty); g.stroke();
    g.strokeStyle = winter ? "#8a7058" : "#7a8a48"; g.lineWidth = Math.max(0.5, u * 0.03); g.stroke();
    for (let k = 1; k <= 5; k++) {
      const s = 0.25 + k * 0.14, a = 1 - s, bx = a * a * (x + dir * u * 0.1) + 2 * a * s * cx + s * s * tx, by = a * a * y + 2 * a * s * cy + s * s * ty;
      if (spring) { g.fillStyle = "#f6d23a"; g.strokeStyle = "#b08a10"; g.lineWidth = Math.max(0.3, u * 0.012); for (const q of [-1, 1]) { g.beginPath(); g.ellipse(bx + q * u * 0.06, by + u * 0.03, u * 0.08, u * 0.045, q * 0.6, 0, TAU); g.fill(); g.stroke(); } }
      else if (!winter) { g.fillStyle = k % 2 ? "#6a9a3e" : "#5a8a34"; g.beginPath(); g.ellipse(bx + (k % 2 ? 1 : -1) * u * 0.06, by, u * 0.08, u * 0.035, (k % 2 ? 0.5 : -0.5), 0, TAU); g.fill(); }
    }
  }
  g.restore();
}
function drawMallow(g, x, y, u, now, full) {   // 760장 아욱: 둥근 부채꼴 잎이 소복한 무더기, 잎겨드랑이 연분홍 잔꽃. 베고 나면 새순만 짧게
  g.save();
  g.fillStyle = "rgba(30,40,10,0.22)"; g.beginPath(); g.ellipse(x, y + u * 0.12, u * 0.95, u * 0.3, 0, 0, TAU); g.fill();
  g.strokeStyle = THEME.ink; g.lineWidth = Math.max(0.6, u * 0.025);
  const tall = full ? 1 : 0.45;
  const leaves = [[-0.55, -0.05], [0.55, -0.02], [-0.3, -0.35], [0.3, -0.38], [0, -0.6], [0, -0.05], [-0.62, -0.42], [0.62, -0.45]];
  for (let i = 0; i < leaves.length; i++) {
    const [lx, ly0] = leaves[i], ly = ly0 * tall, r = u * (full ? 0.27 : 0.17), sw = Math.sin(now / 1500 + i) * 0.05;
    if (!full && i > 5) continue;
    const cx = x + lx * u * (full ? 1 : 0.7), cy = y + ly * u;
    g.strokeStyle = "#4a6a28"; g.beginPath(); g.moveTo(x + lx * u * 0.2, y); g.lineTo(cx, cy); g.stroke();
    g.save(); g.translate(cx, cy); g.rotate(sw + lx * 0.4);
    g.fillStyle = i % 2 ? "#6aa84a" : "#5a9a3e"; g.strokeStyle = THEME.ink; g.beginPath();
    for (let k = 0; k <= 10; k++) { const a = Math.PI * (1.05 + k * 0.09), rr = r * (1 + 0.12 * Math.cos(k * 3.2)); g.lineTo(Math.cos(a) * rr, Math.sin(a) * rr * 0.9 + r * 0.25); }
    g.closePath(); g.fill(); g.stroke();
    g.strokeStyle = "rgba(40,70,20,0.55)"; for (let k = 0; k < 5; k++) { const a = Math.PI * (1.15 + k * 0.18); g.beginPath(); g.moveTo(0, r * 0.25); g.lineTo(Math.cos(a) * r * 0.8, Math.sin(a) * r * 0.75 + r * 0.25); g.stroke(); }
    g.restore();
  }
  if (full) { g.fillStyle = "#f4c8d8"; g.strokeStyle = THEME.ink; g.lineWidth = Math.max(0.4, u * 0.015); for (const [fx, fy] of [[-0.2, -0.2], [0.18, -0.25], [-0.42, -0.25], [0.4, -0.22], [0.05, -0.42]]) { g.beginPath(); g.arc(x + fx * u, y + fy * u, u * 0.06, 0, TAU); g.fill(); g.stroke(); } }
  g.restore();
}
function drawBurdock(g, x, y, u, now) {   // 752장 우엉: 넓은 하트꼴 잎 덤불, 가을엔 보랏빛 끝의 동글동글 가시 열매
  g.save();
  g.fillStyle = "rgba(30,40,10,0.22)"; g.beginPath(); g.ellipse(x, y + u * 0.15, u * 1.0, u * 0.32, 0, 0, TAU); g.fill();
  const autumn = S.wx && S.wx.season === "가을";
  g.strokeStyle = THEME.ink; g.lineWidth = Math.max(0.6, u * 0.025);
  const leaves = [[-0.55, -0.1, -0.5], [0.5, -0.05, 0.5], [-0.15, -0.35, -0.15], [0.2, -0.4, 0.25], [0, 0.05, 0]];
  for (const [lx, ly, rot] of leaves) {
    g.save(); g.translate(x + lx * u, y + ly * u); g.rotate(rot + Math.sin(now / 1400 + lx) * 0.04);
    g.fillStyle = autumn ? "#8a9a48" : "#5e9a3e"; g.beginPath(); g.moveTo(0, u * 0.12); g.bezierCurveTo(-u * 0.5, -u * 0.05, -u * 0.35, -u * 0.6, 0, -u * 0.45); g.bezierCurveTo(u * 0.35, -u * 0.6, u * 0.5, -u * 0.05, 0, u * 0.12); g.fill(); g.stroke();
    g.strokeStyle = "rgba(40,60,20,0.6)"; g.beginPath(); g.moveTo(0, u * 0.1); g.lineTo(0, -u * 0.4); g.stroke(); g.strokeStyle = THEME.ink;
    g.restore();
  }
  if (autumn) {
    g.strokeStyle = "#5a4a28"; g.lineWidth = Math.max(0.6, u * 0.03);
    for (const [sx, top] of [[-0.25, -1.25], [0.15, -1.4], [0.45, -1.1]]) { g.beginPath(); g.moveTo(x + sx * u, y - u * 0.2); g.quadraticCurveTo(x + (sx + 0.05) * u, y + top * u * 0.6, x + sx * u, y + top * u); g.stroke(); }
    for (const [bx, by] of [[-0.25, -1.25], [-0.15, -1.1], [0.15, -1.4], [0.25, -1.28], [0.45, -1.1], [0.36, -0.98]]) {
      g.fillStyle = "#8a6a3a"; g.beginPath(); g.arc(x + bx * u, y + by * u, u * 0.09, 0, TAU); g.fill(); g.stroke();
      g.fillStyle = "#9a5a9a"; g.beginPath(); g.arc(x + bx * u, y + (by - 0.08) * u, u * 0.045, 0, TAU); g.fill();
    }
  }
  g.restore();
}
function drawWellMinnow(st, x, y, u, now) {   // 751장 버들치: 우물물 속에서 꼬리 치며 맴도는 작은 물고기 둘
  const g = ctx, cy = y - u * 0.9;
  g.save();
  for (let i = 0; i < 2; i++) {
    const a = now / (900 + i * 300) + i * 3.1, fx = x + Math.cos(a) * u * 0.42, fy = cy + Math.sin(a) * u * 0.14, dir = -Math.sin(a) >= 0 ? 1 : -1, wag = Math.sin(now / 90 + i) * 0.25;
    g.fillStyle = "#c8c08a"; g.strokeStyle = "rgba(30,30,20,0.8)"; g.lineWidth = Math.max(0.5, u * 0.022);
    g.beginPath(); g.ellipse(fx, fy, u * 0.24, u * 0.08, 0, 0, TAU); g.fill(); g.stroke();
    g.beginPath(); g.moveTo(fx - dir * u * 0.17, fy); g.lineTo(fx - dir * u * 0.3, fy - u * (0.08 + wag * 0.1)); g.lineTo(fx - dir * u * 0.3, fy + u * (0.08 - wag * 0.1)); g.closePath(); g.fill();
    g.strokeStyle = "#2a2a20"; g.beginPath(); g.moveTo(fx - dir * u * 0.14, fy); g.lineTo(fx + dir * u * 0.12, fy); g.stroke();
    g.fillStyle = "#111"; g.beginPath(); g.arc(fx + dir * u * 0.13, fy - u * 0.015, Math.max(0.6, u * 0.022), 0, TAU); g.fill();
  }
  g.restore();
}
function drawStrawNest(g, x, y, u, now, fresh) {   // 750장 짚 둥우리: 닭장 곁 둥글게 엮은 짚 바구니, 폭신하면 알 하나가 보인다
  g.save();
  g.fillStyle = "rgba(40,30,10,0.2)"; g.beginPath(); g.ellipse(x, y + u * 0.1, u * 0.42, u * 0.16, 0, 0, TAU); g.fill();
  g.fillStyle = fresh ? "#e0c068" : "#a89060"; g.strokeStyle = THEME.ink; g.lineWidth = Math.max(0.6, u * 0.025);
  g.beginPath(); g.ellipse(x, y, u * 0.38, u * (fresh ? 0.2 : 0.13), 0, 0, TAU); g.fill(); g.stroke();
  g.strokeStyle = fresh ? "#9a7a30" : "#7a6a40"; g.lineWidth = Math.max(0.5, u * 0.018);
  for (let i = 0; i < 3; i++) { g.beginPath(); g.ellipse(x, y + u * 0.02, u * (0.3 + i * 0.03), u * (0.13 + i * 0.02), 0, 0.2, Math.PI - 0.2); g.stroke(); }
  g.fillStyle = "#7a5a2a"; g.beginPath(); g.ellipse(x, y - u * 0.03, u * 0.22, u * 0.08, 0, 0, TAU); g.fill();
  if (fresh) { g.fillStyle = "#f6efe0"; g.strokeStyle = "#8a7a60"; g.beginPath(); g.ellipse(x + u * 0.05, y - u * 0.07, u * 0.07, u * 0.09, -0.3, 0, TAU); g.fill(); g.stroke(); }
  g.restore();
}
function drawRedstart(g, x, y, u, now, seed) {   // 747장 딱새: 집 벽 바가지 둥지 곁, 주황 배·검은 얼굴·날개 흰 점, 꽁지를 까딱까딱
  const t = now / 1000, hop = Math.floor(t / 2.3 + seed) % 3, bx = x + (hop - 1) * u * 0.35, by = y, tail = Math.sin(t * 9) > 0.3 ? -0.18 : 0.05;
  g.save();
  g.fillStyle = "#c8a060"; g.strokeStyle = THEME.ink; g.lineWidth = Math.max(0.6, u * 0.025); g.beginPath(); g.ellipse(x + u * 0.55, y + u * 0.1, u * 0.22, u * 0.16, 0, 0, Math.PI); g.closePath(); g.fill(); g.stroke();
  g.strokeStyle = "#7a5a30"; g.lineWidth = Math.max(0.7, u * 0.04); g.beginPath(); g.moveTo(bx - u * 0.12, by + u * 0.09); g.lineTo(bx + u * 0.12, by + u * 0.09); g.stroke();
  g.fillStyle = "#d86a2a"; g.beginPath(); g.moveTo(bx - u * 0.1, by); g.lineTo(bx - u * 0.3, by + tail * u); g.lineTo(bx - u * 0.26, by + (tail + 0.08) * u); g.closePath(); g.fill();
  g.fillStyle = "#d8782e"; g.strokeStyle = THEME.ink; g.lineWidth = Math.max(0.5, u * 0.02); g.beginPath(); g.ellipse(bx, by - u * 0.04, u * 0.13, u * 0.1, 0, 0, TAU); g.fill(); g.stroke();
  g.fillStyle = "#3a3a3a"; g.beginPath(); g.ellipse(bx - u * 0.02, by - u * 0.09, u * 0.1, u * 0.05, 0, Math.PI, TAU); g.fill();
  g.fillStyle = "#2a2a2a"; g.beginPath(); g.arc(bx + u * 0.09, by - u * 0.12, u * 0.065, 0, TAU); g.fill();
  g.fillStyle = "#c8c8c8"; g.beginPath(); g.arc(bx + u * 0.08, by - u * 0.17, u * 0.035, Math.PI, TAU); g.fill();
  g.fillStyle = "#ffffff"; g.beginPath(); g.arc(bx - u * 0.02, by - u * 0.05, u * 0.025, 0, TAU); g.fill();
  g.fillStyle = "#e8c040"; g.beginPath(); g.moveTo(bx + u * 0.14, by - u * 0.12); g.lineTo(bx + u * 0.2, by - u * 0.11); g.lineTo(bx + u * 0.14, by - u * 0.1); g.fill();
  g.restore();
}
function drawHarrowLines(g, x, y, u, now) {   // 746장 써레질한 논: 판판한 물낯에 써레 이빨 자국이 나란히, 거울처럼 하늘이 비친다
  g.save();
  g.beginPath(); g.rect(x - u * 1.7, y - u * 1.0, u * 3.4, u * 2.0); g.clip();
  g.fillStyle = "rgba(220,235,245,0.18)"; g.fillRect(x - u * 1.7, y - u * 1.0, u * 3.4, u * 2.0);
  g.strokeStyle = "rgba(70,50,30,0.35)"; g.lineWidth = Math.max(0.6, u * 0.025);
  for (let i = -6; i <= 6; i++) { const yy = y + i * u * 0.15; g.beginPath(); g.moveTo(x - u * 1.65, yy); for (let k = 1; k <= 8; k++) g.lineTo(x - u * 1.65 + k * u * 0.41, yy + Math.sin(k * 1.7 + i) * u * 0.015); g.stroke(); }
  g.strokeStyle = "rgba(255,255,255,0.35)"; g.lineWidth = Math.max(0.6, u * 0.02); const sh = (now / 3000) % 1;
  g.beginPath(); g.moveTo(x - u * 1.5 + sh * u * 2.4, y - u * 0.7); g.lineTo(x - u * 1.1 + sh * u * 2.4, y + u * 0.7); g.stroke();
  g.restore();
}
function drawNestBox(g, x, y, u, now, live, seed) {   // 745장 박새 둥지상자: 나무 줄기에 매단 나무 상자, 박새가 구멍을 들락날락
  const t = now / 1000, bx = x + u * 0.05, by = y - u * 0.75;
  g.save();
  g.strokeStyle = "#c8b080"; g.lineWidth = Math.max(1, u * 0.03); g.beginPath(); g.moveTo(bx - u * 0.2, by - u * 0.05); g.lineTo(bx + u * 0.2, by - u * 0.05); g.stroke();
  g.fillStyle = "#b08850"; g.strokeStyle = THEME.ink; g.lineWidth = Math.max(0.7, u * 0.03);
  g.beginPath(); g.moveTo(bx - u * 0.2, by - u * 0.12); g.lineTo(bx, by - u * 0.3); g.lineTo(bx + u * 0.2, by - u * 0.12); g.lineTo(bx + u * 0.2, by + u * 0.28); g.lineTo(bx - u * 0.2, by + u * 0.28); g.closePath(); g.fill(); g.stroke();
  g.fillStyle = "#7a5a30"; g.fillRect(bx - u * 0.25, by - u * 0.16, u * 0.5, u * 0.05);
  g.fillStyle = "#2a1a0a"; g.beginPath(); g.arc(bx, by + u * 0.03, u * 0.055, 0, TAU); g.fill();
  if (live) {   // 박새: 까만 머리, 흰 뺨, 배에 까만 넥타이 줄
    const ph = (t * 0.25 + (seed % 7) * 0.13) % 1, out = ph < 0.55, k = out ? Math.sin(ph / 0.55 * Math.PI) : 0;
    const px = bx + (out ? u * (0.15 + k * 0.9) : u * 0.05), py = by + u * 0.04 - (out ? k * u * 0.5 : 0);
    if (out || ph < 0.7) {
      g.fillStyle = "#8aa060"; g.strokeStyle = THEME.ink; g.lineWidth = Math.max(0.5, u * 0.02); g.beginPath(); g.ellipse(px, py, u * 0.1, u * 0.07, 0, 0, TAU); g.fill(); g.stroke();
      g.fillStyle = "#f2efe6"; g.beginPath(); g.ellipse(px + u * 0.01, py + u * 0.025, u * 0.06, u * 0.04, 0, 0, TAU); g.fill();
      g.strokeStyle = "#1a1a1a"; g.lineWidth = Math.max(0.6, u * 0.02); g.beginPath(); g.moveTo(px + u * 0.01, py - u * 0.01); g.lineTo(px + u * 0.01, py + u * 0.06); g.stroke();
      g.fillStyle = "#1a1a1a"; g.beginPath(); g.arc(px + u * 0.08, py - u * 0.04, u * 0.05, 0, TAU); g.fill();
      g.fillStyle = "#ffffff"; g.beginPath(); g.arc(px + u * 0.085, py - u * 0.03, u * 0.022, 0, TAU); g.fill();
      if (out) { g.strokeStyle = "#5a4a30"; g.lineWidth = Math.max(0.6, u * 0.02); const fl = Math.sin(t * 30) * u * 0.06; g.beginPath(); g.moveTo(px - u * 0.04, py - u * 0.02); g.lineTo(px - u * 0.08, py - u * 0.1 - fl); g.stroke(); }
    }
  }
  g.restore();
}
function drawLiftedStoneNest(g, x, y, u, now) {   // 744장 꺽지: 들춘 돌 밑 노란 알과 지느러미 세운 아빠 꺽지
  const t = now / 1000;
  g.save();
  g.fillStyle = "rgba(90,130,150,0.55)"; g.beginPath(); g.ellipse(x, y, u * 0.9, u * 0.45, 0, 0, TAU); g.fill();
  g.fillStyle = "#f2d24a"; g.strokeStyle = "rgba(140,100,20,0.8)"; g.lineWidth = Math.max(0.5, u * 0.015);
  for (let i = 0; i < 26; i++) { const a = i * 2.4, r = (0.08 + (i % 6) * 0.07) * u; g.beginPath(); g.arc(x - u * 0.15 + Math.cos(a) * r, y + Math.sin(a) * r * 0.5, u * 0.05, 0, TAU); g.fill(); g.stroke(); }
  const fx = x + u * 0.35 + Math.sin(t * 1.5) * u * 0.08, fy = y + u * 0.05;
  g.fillStyle = "#6a6a3a"; g.strokeStyle = THEME.ink; g.lineWidth = Math.max(0.6, u * 0.025);
  g.beginPath(); g.ellipse(fx, fy, u * 0.32, u * 0.11, -0.1, 0, TAU); g.fill(); g.stroke();
  g.beginPath(); g.moveTo(fx + u * 0.28, fy); g.lineTo(fx + u * 0.45, fy - u * 0.1); g.lineTo(fx + u * 0.45, fy + u * 0.1); g.closePath(); g.fill(); g.stroke();
  g.fillStyle = "#4a4a28"; for (let k = 0; k < 5; k++) { g.beginPath(); g.moveTo(fx - u * 0.15 + k * u * 0.08, fy - u * 0.09); g.lineTo(fx - u * 0.12 + k * u * 0.08, fy - u * (0.24 + Math.sin(t * 6 + k) * 0.02)); g.lineTo(fx - u * 0.08 + k * u * 0.08, fy - u * 0.09); g.fill(); }
  g.fillStyle = "#2a2a10"; for (let k = 0; k < 4; k++) { g.beginPath(); g.arc(fx - u * 0.15 + k * u * 0.11, fy + (k % 2 ? 0.02 : -0.03) * u, u * 0.03, 0, TAU); g.fill(); }
  g.fillStyle = "#c02020"; g.beginPath(); g.arc(fx - u * 0.24, fy - u * 0.02, u * 0.025, 0, TAU); g.fill();
  g.restore();
}
function drawEveningPrimrose(g, x, y, u, now, st, still, moth) {   // 743장 달맞이꽃: 키 큰 꽃대에 노란 꽃 — 낮엔 오므린 봉오리, 해 질 녘 지켜보면 톡톡 벌어진다. 박각시가 벌새처럼 떠서 꿀을 빤다
  const t = now / 1000, open = st === 2 ? 1 : st === 1 ? Math.min(1, still / 20) : 0;
  g.save();
  g.fillStyle = "rgba(40,30,10,0.18)"; g.beginPath(); g.ellipse(x, y + u * 0.1, u * 1.6, u * 0.45, 0, 0, TAU); g.fill();
  const stems = [[-1.1, 0.1, 1.5], [-0.5, -0.15, 1.9], [0.1, 0.05, 1.6], [0.7, -0.1, 2.0], [1.2, 0.12, 1.4]];
  stems.forEach(([dx, dy, h], i) => {
    const bx = x + dx * u, by = y + dy * u, sw = Math.sin(t * 0.8 + i) * u * 0.05, tx = bx + sw, ty = by - h * u;
    g.strokeStyle = "#3e6a24"; g.lineWidth = Math.max(1, u * 0.06); g.beginPath(); g.moveTo(bx, by); g.quadraticCurveTo(bx - u * 0.05, by - h * u * 0.5, tx, ty); g.stroke();
    g.fillStyle = "#5a8a32"; for (let k = 1; k <= 3; k++) { const ly = by - h * u * k / 4.2; g.beginPath(); g.ellipse(bx + (k % 2 ? u * 0.14 : -u * 0.14), ly, u * 0.16, u * 0.05, k % 2 ? 0.5 : -0.5, 0, TAU); g.fill(); }
    const o = Math.max(0, Math.min(1, open * 1.6 - i * 0.15));
    if (o < 0.15) { g.fillStyle = "#c8b860"; g.strokeStyle = THEME.ink; g.lineWidth = Math.max(0.6, u * 0.025); g.beginPath(); g.ellipse(tx, ty - u * 0.08, u * 0.07, u * 0.16, 0, 0, TAU); g.fill(); g.stroke(); return; }
    const r = u * (0.12 + o * 0.16);
    g.fillStyle = "#f6dc3a"; g.strokeStyle = "#8a6a10"; g.lineWidth = Math.max(0.6, u * 0.025);
    for (let k = 0; k < 4; k++) { const a = k * Math.PI / 2 + 0.4; g.beginPath(); g.ellipse(tx + Math.cos(a) * r * 0.55, ty - u * 0.05 + Math.sin(a) * r * 0.42, r * 0.55, r * 0.42, a, 0, TAU); g.fill(); g.stroke(); }
    g.fillStyle = "#e8b820"; g.beginPath(); g.arc(tx, ty - u * 0.05, r * 0.2, 0, TAU); g.fill();
  });
  if (moth && st === 2) {   // 박각시: 회갈색 통통한 몸, 날개가 흐릿하게 떨린다
    const mx = x + u * 0.95 + Math.sin(t * 1.3) * u * 0.2, my = y - u * 2.2 + Math.sin(t * 2.1) * u * 0.08, U = u * 2.2;
    g.fillStyle = "rgba(150,130,110,0.35)"; for (const s of [-1, 1]) { g.beginPath(); g.ellipse(mx + s * U * 0.2, my - U * 0.05, U * 0.24, U * 0.1, s * (0.3 + Math.sin(t * 40) * 0.25), 0, TAU); g.fill(); }
    g.fillStyle = "#7a6a58"; g.strokeStyle = THEME.ink; g.lineWidth = Math.max(0.6, U * 0.025); g.beginPath(); g.ellipse(mx, my, U * 0.08, U * 0.2, 0.2, 0, TAU); g.fill(); g.stroke();
    g.strokeStyle = "#f2e8d0"; g.lineWidth = Math.max(0.5, U * 0.02); for (let k = 0; k < 3; k++) { g.beginPath(); g.moveTo(mx - U * 0.07, my + U * (k * 0.07 - 0.02)); g.lineTo(mx + U * 0.07, my + U * (k * 0.07 - 0.04)); g.stroke(); }
    g.strokeStyle = "#3a2a1a"; g.lineWidth = Math.max(0.5, U * 0.015); g.beginPath(); g.moveTo(mx - U * 0.02, my - U * 0.18); g.quadraticCurveTo(mx - U * 0.2, my - U * 0.1, mx - U * 0.3, my + U * 0.05); g.stroke();
  }
  g.restore();
}
function drawDuckweed(st, c, x, y, u, g, W2, H2) {   // 742장 개구리밥: 논물에 동글동글 뜬 연두 잎 — 덮인 몫만큼 무리가 번진다
  const k = Math.min(100, c) / 100, dark = c >= 80, n = Math.round(20 + k * 110);
  g.save();
  g.beginPath(); g.rect(x - W2 * 0.86, y - H2 * 0.8, W2 * 1.72, H2 * 1.6); g.clip();
  for (let cl = 0; cl < 4; cl++) {   // 무리 바탕: 덮인 몫만큼 넓어지는 연두 얼룩
    const cx = x + (hash(st[0], 700 + cl) - 0.5) * W2 * 1.1, cy = y + (hash(st[0], 710 + cl) - 0.5) * H2 * 0.9, r = (0.25 + k * 0.85) * W2 * 0.55;
    g.fillStyle = dark ? "rgba(84,138,40,0.75)" : "rgba(124,186,62,0.6)"; g.beginPath(); g.ellipse(cx, cy, r, r * 0.62, 0, 0, TAU); g.fill(); }
  for (let i = 0; i < n; i++) { const a = hash(st[0], 900 + i), b = hash(st[0], 1900 + i), cl = Math.floor(hash(st[0], 2900 + i) * 4);
    const cx = x + (hash(st[0], 700 + cl) - 0.5) * W2 * 1.1, cy = y + (hash(st[0], 710 + cl) - 0.5) * H2 * 0.9, r = (0.3 + k * 0.9) * W2 * 0.55;
    const ang = a * TAU, d = Math.sqrt(b), px = cx + Math.cos(ang) * r * d, py = cy + Math.sin(ang) * r * 0.62 * d;
    g.fillStyle = dark ? (i % 3 ? "#6aa834" : "#4d8424") : (i % 3 ? "#9ad456" : "#7cba3e"); g.strokeStyle = "rgba(40,70,20,0.55)"; g.lineWidth = Math.max(0.5, u * 0.012);
    g.beginPath(); g.ellipse(px, py, u * 0.11, u * 0.085, a * 3, 0, TAU); g.fill(); g.stroke();
    if (i % 3 === 0) { g.fillStyle = "rgba(255,255,220,0.55)"; g.beginPath(); g.arc(px - u * 0.03, py - u * 0.025, u * 0.028, 0, TAU); g.fill(); } }
  g.restore();
}
function drawShrimpEyes(g, pts, toX, toY, u, now) {   // 741장 새뱅이: 횃불에 비친 물풀 사이 새우 눈 — 빨간 점 두 개씩 깜빡
  const t = now / 1000;
  g.save();
  pts.forEach(([wx, wy], i) => { const x = toX(wx), y = toY(wy), a = 0.55 + 0.45 * Math.sin(t * 3 + i * 1.7); if (a < 0.2) return;
    g.fillStyle = `rgba(255,60,40,${0.25 * a})`; g.beginPath(); g.arc(x, y, u * 0.18, 0, TAU); g.fill();
    g.fillStyle = `rgba(255,70,50,${a})`; for (const dx of [-0.05, 0.05]) { g.beginPath(); g.arc(x + dx * u, y, u * 0.035, 0, TAU); g.fill(); }
    g.strokeStyle = `rgba(200,230,220,${0.35 * a})`; g.lineWidth = u * 0.015; g.beginPath(); g.moveTo(x - u * 0.05, y); g.quadraticCurveTo(x - u * 0.2, y - u * 0.15, x - u * 0.3, y - u * 0.1); g.stroke(); });
  g.restore();
}
function drawRockRapids(g, x, y, u, now, frozen) {   // 740장 쏘가리 여울: 강물 속 바위 너덧, 그 둘레로 하얗게 부서지는 물살
  const t = now / 1000;
  g.save(); g.lineCap = "round";
  const rocks = [[-1.2, -0.3, 0.55], [0.1, 0.2, 0.7], [1.3, -0.1, 0.5], [-0.3, 1.0, 0.45], [0.9, 1.1, 0.4]];
  if (!frozen) for (const [dx, dy, r] of rocks) for (let i = 0; i < 3; i++) { const ph = (t * 1.4 + i / 3 + dx) % 1; g.strokeStyle = `rgba(255,255,255,${0.75 * (1 - ph)})`; g.lineWidth = u * 0.06; g.beginPath(); g.arc(x + dx * u, y + dy * u + ph * u * 0.5, u * (r + ph * 0.5), Math.PI * 0.15, Math.PI * 0.85); g.stroke(); }
  for (const [dx, dy, r] of rocks) { g.fillStyle = "#7a7468"; g.strokeStyle = THEME.ink; g.lineWidth = lineW(u) * 0.3; g.beginPath(); g.ellipse(x + dx * u, y + dy * u, u * r, u * r * 0.6, 0, 0, TAU); g.fill(); g.stroke(); g.fillStyle = "rgba(255,255,255,0.25)"; g.beginPath(); g.ellipse(x + dx * u - u * r * 0.25, y + dy * u - u * r * 0.2, u * r * 0.4, u * r * 0.2, 0, 0, TAU); g.fill(); }
  if (!frozen) { g.fillStyle = "rgba(255,255,255,0.85)"; for (let i = 0; i < 10; i++) { const ph = (t * 0.9 + i * 0.1) % 1; g.beginPath(); g.arc(x + (i % 5 - 2) * u * 0.6 + Math.sin(i + t) * u * 0.1, y - u * 0.6 + ph * u * 2.2, u * 0.06 * (1 - ph), 0, TAU); g.fill(); } }
  g.restore();
}
function drawSandSwirl(g, x, y, u, now, k) {   // 739장 재첩: 발로 모래를 비빌 때 발치에 뿌옇게 이는 모래 구름
  const t = now / 1000;
  g.save();
  for (let i = 0; i < 9; i++) { const a = t * 2.5 + i * 0.7, r = u * (0.25 + (i % 3) * 0.18) * (0.6 + k * 0.4); g.fillStyle = `rgba(200,180,140,${0.35 * k})`; g.beginPath(); g.ellipse(x + Math.cos(a) * r, y + Math.sin(a) * r * 0.4, u * 0.22, u * 0.1, a, 0, TAU); g.fill(); }
  g.strokeStyle = `rgba(255,255,255,${0.6 * k})`; g.lineWidth = u * 0.03; g.beginPath(); g.ellipse(x, y, u * 0.7, u * 0.25, 0, 0, TAU); g.stroke();
  g.restore();
}
function drawWaterBugDad(g, x, y, u, now) {   // 738장 물자라: 논물 위를 헤엄치는 아빠 물자라, 등에 업은 노란 알, 둘레에 새끼들
  const t = now / 1000;
  g.save(); g.lineCap = "round";
  for (let i = 0; i < 2; i++) { const r = (t * 0.5 + i * 0.5) % 1; g.strokeStyle = `rgba(255,255,255,${0.5 * (1 - r)})`; g.lineWidth = u * 0.03; g.beginPath(); g.ellipse(x, y, u * (0.35 + r * 0.6), u * (0.15 + r * 0.25), 0, 0, TAU); g.stroke(); }
  const sx = x + Math.sin(t * 0.4) * u * 0.3;
  g.translate(sx, y); g.rotate(Math.sin(t * 0.4) * 0.4 + 1.3);
  g.strokeStyle = "#2a1a08"; g.lineWidth = u * 0.045;
  for (const s of [-1, 1]) { g.beginPath(); g.moveTo(s * u * 0.12, -u * 0.18); g.lineTo(s * u * 0.25, -u * 0.32); g.stroke(); g.beginPath(); g.moveTo(s * u * 0.15, u * 0.08); g.lineTo(s * u * (0.4 + Math.sin(t * 6) * 0.05), u * 0.26); g.stroke(); }
  g.fillStyle = "#7a6040"; g.lineWidth = lineW(u) * 0.3; g.beginPath(); g.ellipse(0, 0, u * 0.2, u * 0.3, 0, 0, TAU); g.fill(); g.stroke();
  g.fillStyle = "#f4e4a0"; g.strokeStyle = "#8a7040"; g.lineWidth = u * 0.012; for (let r = 0; r < 4; r++) for (let c = 0; c < 3; c++) { g.beginPath(); g.arc((c - 1) * u * 0.09, (r - 1.2) * u * 0.09, u * 0.042, 0, TAU); g.fill(); g.stroke(); }
  g.restore();
  g.save(); g.fillStyle = "#6a5030"; for (let i = 0; i < 5; i++) { const a = t * 0.7 + i * 1.26, r = u * (0.8 + (i % 2) * 0.25); g.beginPath(); g.ellipse(x + Math.cos(a) * r, y + Math.sin(a) * r * 0.45, u * 0.05, u * 0.08, a, 0, TAU); g.fill(); } g.restore();   // 새끼들
}
function drawTigerBeetle(g, x, y, u, now) {   // 737장 길앞잡이: 무지갯빛 초록 등에 흰 점, 긴 다리, 큰 턱. 반짝반짝, 가끔 고개를 돌린다
  const t = now / 1000, turn = Math.sin(t * 1.3) * 0.5;
  g.save(); g.translate(x, y - u * 0.05); g.rotate(turn); g.lineCap = "round";
  g.fillStyle = "rgba(0,0,0,0.18)"; g.beginPath(); g.ellipse(u * 0.04, u * 0.12, u * 0.32, u * 0.1, 0, 0, TAU); g.fill();
  g.strokeStyle = "#2a3a20"; g.lineWidth = u * 0.03;
  for (const s of [-1, 1]) for (const k of [-0.12, 0.02, 0.15]) { g.beginPath(); g.moveTo(k * u, s * u * 0.08); g.lineTo(k * u + u * 0.08, s * u * 0.22); g.lineTo(k * u + u * 0.14 * (k > 0 ? 1 : -1), s * u * 0.3); g.stroke(); }
  const sh = (Math.sin(t * 3) + 1) / 2;
  const grd = g.createLinearGradient(-u * 0.2, -u * 0.1, u * 0.2, u * 0.1); grd.addColorStop(0, "#1f8a5a"); grd.addColorStop(0.5 + sh * 0.3, "#6ad0a0"); grd.addColorStop(1, "#1a5a8a");
  g.fillStyle = grd; g.strokeStyle = "#10301c"; g.lineWidth = u * 0.025; g.beginPath(); g.ellipse(-u * 0.04, 0, u * 0.2, u * 0.12, 0, 0, TAU); g.fill(); g.stroke();
  g.fillStyle = "#2a6a8a"; g.beginPath(); g.ellipse(u * 0.2, 0, u * 0.08, u * 0.08, 0, 0, TAU); g.fill(); g.stroke();   // 머리
  g.strokeStyle = "#e8e0c0"; g.lineWidth = u * 0.025; for (const s of [-1, 1]) { g.beginPath(); g.moveTo(u * 0.27, s * u * 0.03); g.quadraticCurveTo(u * 0.34, s * u * 0.06, u * 0.32, s * u * 0.0); g.stroke(); }   // 큰 턱
  g.fillStyle = "#f8f4e0"; for (const [dx, dy] of [[-0.12, -0.06], [-0.12, 0.06], [0.0, -0.07], [0.0, 0.07], [-0.2, 0]]) { g.beginPath(); g.arc(dx * u, dy * u, u * 0.022, 0, TAU); g.fill(); }
  g.restore();
  g.fillStyle = `rgba(255,255,220,${0.5 + 0.5 * Math.sin(t * 6)})`; for (let i = 0; i < 3; i++) { const a = t * 2 + i * 2.1; g.beginPath(); g.arc(x + Math.cos(a) * u * 0.45, y - u * 0.25 + Math.sin(a) * u * 0.2, u * 0.03, 0, TAU); g.fill(); }   // 반짝
}
function drawSnakehead(g, x, y, u, now, up, next) {   // 736장 가물치: 둠벙 물 위로 뱀 같은 머리를 내밀고 뻐끔. 가라앉았을 땐 물방울만 보글
  const t = now / 1000;
  g.save(); g.lineCap = "round";
  if (!up) {
    g.fillStyle = "rgba(230,240,255,0.75)";
    for (let i = 0; i < 4; i++) { const r = (t * 0.5 + i / 4) % 1; g.beginPath(); g.arc(x + Math.sin(i * 2.3) * u * 0.25, y - r * u * 0.25, u * 0.05 * (1 - r) + u * 0.01, 0, TAU); g.fill(); }
    if (next < 3) { g.strokeStyle = "rgba(40,40,20,0.35)"; g.lineWidth = u * 0.04; g.beginPath(); g.ellipse(x, y, u * 0.5 * (1 - next / 3) + u * 0.1, u * 0.2 * (1 - next / 3) + u * 0.05, 0, 0, TAU); g.stroke(); }   // 곧 올라온다: 물낯이 둥글게 일렁
    g.restore(); return;
  }
  for (let i = 0; i < 2; i++) { const r = (t * 0.9 + i * 0.5) % 1; g.strokeStyle = `rgba(255,255,255,${0.7 * (1 - r)})`; g.lineWidth = u * 0.04; g.beginPath(); g.ellipse(x, y, u * (0.5 + r * 0.9), u * (0.2 + r * 0.35), 0, 0, TAU); g.stroke(); }
  g.fillStyle = "#34342a"; g.strokeStyle = "#141408"; g.lineWidth = lineW(u) * 0.35;
  g.beginPath(); g.moveTo(x + u * 0.9, y + u * 0.02); g.quadraticCurveTo(x + u * 0.3, y - u * 0.28, x - u * 0.25, y - u * 0.2); g.quadraticCurveTo(x - u * 0.55, y - u * 0.15, x - u * 0.6, y); g.quadraticCurveTo(x - u * 0.1, y + u * 0.08, x + u * 0.9, y + u * 0.02); g.fill(); g.stroke();   // 등과 납작한 머리
  g.fillStyle = "#5a5a40"; for (let i = 0; i < 3; i++) { g.beginPath(); g.ellipse(x + u * (0.1 + i * 0.22), y - u * 0.12, u * 0.07, u * 0.04, 0, 0, TAU); g.fill(); }   // 얼룩
  g.fillStyle = "#f0e090"; g.beginPath(); g.arc(x - u * 0.35, y - u * 0.13, u * 0.045, 0, TAU); g.fill(); g.fillStyle = "#141408"; g.beginPath(); g.arc(x - u * 0.35, y - u * 0.13, u * 0.022, 0, TAU); g.fill();
  const gulp = (Math.sin(t * 8) + 1) / 2;
  g.strokeStyle = "#141408"; g.lineWidth = u * 0.03; g.beginPath(); g.ellipse(x - u * 0.6, y - u * 0.03, u * 0.05, u * 0.03 + gulp * u * 0.04, 0, 0, TAU); g.stroke();   // 뻐끔
  g.fillStyle = "rgba(240,248,255,0.85)"; const b = (t * 1.2) % 1; g.beginPath(); g.arc(x - u * 0.7, y - u * (0.15 + b * 0.5), u * 0.05 * (1 - b * 0.5), 0, TAU); g.fill();
  g.restore();
  worldLabel("뻐끔!", x + u * 1.3, y - u * 0.35, u * 0.7, "#fff4c0");
}
function drawHungryBowl(g, x, y, u, now) {   // 733장 보릿고개: 굶는 이웃 머리 위 빈 그릇, "꼬르륵"
  const t = now / 1000, by = y - u * 2.55 + Math.sin(t * 1.5) * u * 0.05;
  g.save();
  g.fillStyle = "rgba(255,252,240,0.92)"; g.strokeStyle = "#7a6a50"; g.lineWidth = lineW(u) * 0.35;
  g.beginPath(); g.ellipse(x, by, u * 0.55, u * 0.36, 0, 0, TAU); g.fill(); g.stroke();
  g.beginPath(); g.moveTo(x - u * 0.1, by + u * 0.32); g.lineTo(x, by + u * 0.55); g.lineTo(x + u * 0.1, by + u * 0.32); g.closePath(); g.fill(); g.stroke();
  g.fillStyle = "#a8683a"; g.strokeStyle = "#4a2a14"; g.beginPath(); g.moveTo(x - u * 0.3, by - u * 0.05); g.quadraticCurveTo(x - u * 0.3, by + u * 0.22, x, by + u * 0.22); g.quadraticCurveTo(x + u * 0.3, by + u * 0.22, x + u * 0.3, by - u * 0.05); g.closePath(); g.fill(); g.stroke();
  g.fillStyle = "#5a3a1e"; g.beginPath(); g.ellipse(x, by - u * 0.05, u * 0.3, u * 0.07, 0, 0, TAU); g.fill();
  g.restore();
  if ((t % 2.4) < 1.0) worldLabel("꼬르륵…", x + u * 0.9, by - u * 0.35, u * 0.7, "#ffe0c0");
}
function drawGiantWaterBug(g, x, y, u, now, up) {   // 732장 물장군: 논물 위로 떠오른 넓적한 갈색 물벌레, 집게 앞발. 떠오르지 않았으면 물방울만
  const t = now / 1000;
  g.save(); g.lineCap = "round";
  if (!up) { g.fillStyle = "rgba(220,235,255,0.7)"; for (let i = 0; i < 3; i++) { const r = ((t * 0.6 + i / 3) % 1); g.beginPath(); g.arc(x + (i - 1) * u * 0.15, y - r * u * 0.3, u * 0.04 * (1 - r), 0, TAU); g.fill(); } g.restore(); return; }
  for (let i = 0; i < 2; i++) { const r = ((t * 0.7 + i * 0.5) % 1); g.strokeStyle = `rgba(255,230,160,${0.6 * (1 - r)})`; g.lineWidth = u * 0.04; g.beginPath(); g.ellipse(x, y, u * (0.4 + r), u * (0.15 + r * 0.4), 0, 0, TAU); g.stroke(); }
  const wig = Math.sin(t * 5) * 0.15;
  g.translate(x, y); g.rotate(-0.4);
  g.strokeStyle = "#2a2010"; g.lineWidth = u * 0.07;
  for (const s of [-1, 1]) { g.beginPath(); g.moveTo(s * u * 0.1, -u * 0.3); g.quadraticCurveTo(s * u * (0.4 + wig), -u * 0.45, s * u * 0.25, -u * 0.65); g.stroke(); g.beginPath(); g.moveTo(s * u * 0.2, u * 0.1); g.lineTo(s * u * (0.5 + wig), u * 0.32); g.stroke(); }
  g.fillStyle = "#6a5a3a"; g.lineWidth = lineW(u) * 0.35; g.beginPath(); g.ellipse(0, 0.05 * u, u * 0.28, u * 0.42, 0, 0, TAU); g.fill(); g.stroke();
  g.strokeStyle = "rgba(40,30,10,0.6)"; g.lineWidth = u * 0.025; g.beginPath(); g.moveTo(0, -u * 0.18); g.lineTo(0, u * 0.45); g.stroke();
  g.fillStyle = "#2a2010"; g.beginPath(); g.arc(0, -u * 0.33, u * 0.1, 0, TAU); g.fill();
  g.restore();
}
function drawPumpkinStrips(g, x, y, u, n, dry) {   // 731장 추분 호박고지: 마당 멍석 위 얇게 돌려 깎은 호박 띠, 마를수록 쪼그라들고 짙어진다
  g.save(); g.lineCap = "round";
  g.fillStyle = "#c8a868"; g.strokeStyle = "#6a5030"; g.lineWidth = lineW(u) * 0.3;
  g.beginPath(); g.moveTo(x - u * 1.0, y); g.lineTo(x + u * 0.4, y - u * 0.35); g.lineTo(x + u * 1.2, y + u * 0.2); g.lineTo(x - u * 0.2, y + u * 0.55); g.closePath(); g.fill(); g.stroke();
  const col = dry > 0.95 ? "#b8781c" : dry > 0.5 ? "#d8962a" : "#f0b840", w = u * (0.1 - dry * 0.04);
  for (let i = 0; i < n * 4; i++) { const a = i / (n * 4), cx = x - u * 0.7 + a * u * 1.6 + Math.sin(i * 2.3) * u * 0.1, cy = y - u * 0.05 + Math.sin(i * 1.7) * u * 0.15 + (a - 0.5) * u * 0.2;
    g.strokeStyle = "#7a4a10"; g.lineWidth = w + u * 0.03; g.beginPath(); g.arc(cx, cy, u * 0.16, 0.3 + i, 4.6 + i); g.stroke();
    g.strokeStyle = col; g.lineWidth = w; g.beginPath(); g.arc(cx, cy, u * 0.16, 0.3 + i, 4.6 + i); g.stroke(); }
  g.restore();
}
function drawRiceCakeBubble(g, x, y, u, now) {   // 730장 머슴날: 나이떡 얻어먹은 이웃 머리 위 말풍선에 떡 세 개, 오물오물
  const t = now / 1000, by = y - u * 2.55 + Math.sin(t * 2) * u * 0.06;
  g.save();
  g.fillStyle = "rgba(255,252,240,0.95)"; g.strokeStyle = "#7a6a50"; g.lineWidth = lineW(u) * 0.35;
  g.beginPath(); g.ellipse(x, by, u * 0.62, u * 0.38, 0, 0, TAU); g.fill(); g.stroke();
  g.beginPath(); g.moveTo(x - u * 0.12, by + u * 0.34); g.lineTo(x - u * 0.02, by + u * 0.6); g.lineTo(x + u * 0.1, by + u * 0.34); g.closePath(); g.fill(); g.stroke();
  for (const [dx, dy, c] of [[-0.24, 0.06, "#f2ead6"], [0.24, 0.06, "#d8e8c0"], [0, -0.1, "#f0d8e0"]]) { g.fillStyle = c; g.strokeStyle = "#8a7a5a"; g.lineWidth = u * 0.025; const cx = x + dx * u, cy = by + dy * u;
    g.beginPath(); g.moveTo(cx - u * 0.17, cy + u * 0.05); g.quadraticCurveTo(cx, cy - u * 0.2, cx + u * 0.17, cy + u * 0.05); g.quadraticCurveTo(cx, cy + u * 0.12, cx - u * 0.17, cy + u * 0.05); g.fill(); g.stroke(); }
  g.restore();
  if ((t % 1.6) < 0.8) worldLabel("오물오물", x + u * 0.9, by - u * 0.3, u * 0.7, "#fff2c8");
}
function drawCarpLeap(g, x, y, u, k) {   // 729장 놓아준 잉어: 물 위로 황금빛 잉어가 펄쩍 — 꼬리로 물을 세 번 치고 사라진다. 물결 동그라미
  const s = k[2], hop = Math.floor(s / 1.2), ph = (s % 1.2) / 1.2;
  g.save(); g.lineCap = "round";
  for (let i = 0; i < 3; i++) { const r = (ph + i * 0.33) % 1; g.strokeStyle = `rgba(230,245,255,${0.7 * (1 - r)})`; g.lineWidth = u * 0.05; g.beginPath(); g.ellipse(x, y, u * (0.3 + r * 1.4), u * (0.12 + r * 0.5), 0, 0, TAU); g.stroke(); }
  if (hop < 3) { const h = Math.sin(ph * Math.PI) * u * 1.1, fx = x + (ph - 0.5) * u * 0.9, fy = y - h, a = (ph - 0.5) * 1.6;
    g.translate(fx, fy); g.rotate(a);
    g.fillStyle = "#e8a830"; g.strokeStyle = "#6a3a0a"; g.lineWidth = lineW(u) * 0.4;
    g.beginPath(); g.ellipse(0, 0, u * 0.5, u * 0.2, 0, 0, TAU); g.fill(); g.stroke();
    g.fillStyle = "#c04a20"; g.beginPath(); g.moveTo(-u * 0.45, 0); g.lineTo(-u * 0.78, -u * 0.24); g.lineTo(-u * 0.74, u * 0.24); g.closePath(); g.fill(); g.stroke();
    g.strokeStyle = "rgba(120,60,10,0.6)"; g.lineWidth = u * 0.025; for (let i = 0; i < 3; i++) { g.beginPath(); g.arc(-u * 0.2 + i * u * 0.16, 0, u * 0.1, -1.1, 1.1); g.stroke(); }
    g.fillStyle = "#1a1a1a"; g.beginPath(); g.arc(u * 0.32, -u * 0.05, u * 0.035, 0, TAU); g.fill(); }
  g.restore();
  if (hop < 3 && ph > 0.8) worldLabel(["탁!", "탁!!", "탁!!!"][hop], x, y - u * 1.6, u * 0.8, "#e8f6ff");
}
function drawChigyemiTray(g, x, y, u, now) {   // 728장 입동 치계미: 어른 앞에 놓인 둥근 소반, 김 나는 그릇과 붉은 떡
  const t = now / 1000;
  g.save(); g.lineCap = "round";
  g.fillStyle = "rgba(0,0,0,0.18)"; g.beginPath(); g.ellipse(x, y + u * 0.32, u * 0.62, u * 0.18, 0, 0, TAU); g.fill();
  g.strokeStyle = "#4a2c14"; g.lineWidth = u * 0.07; g.beginPath(); g.moveTo(x - u * 0.35, y + u * 0.05); g.lineTo(x - u * 0.42, y + u * 0.3); g.moveTo(x + u * 0.35, y + u * 0.05); g.lineTo(x + u * 0.42, y + u * 0.3); g.stroke();
  g.fillStyle = "#9a5a2a"; g.strokeStyle = "#4a2c14"; g.lineWidth = lineW(u) * 0.35; g.beginPath(); g.ellipse(x, y, u * 0.6, u * 0.24, 0, 0, TAU); g.fill(); g.stroke();
  g.fillStyle = "#b8743a"; g.beginPath(); g.ellipse(x, y - u * 0.03, u * 0.5, u * 0.18, 0, 0, TAU); g.fill();
  g.fillStyle = "#e8e0d0"; g.strokeStyle = "#7a6a50"; g.beginPath(); g.ellipse(x - u * 0.2, y - u * 0.1, u * 0.16, u * 0.07, 0, 0, TAU); g.fill(); g.stroke();
  g.fillStyle = "#a83a2a"; g.beginPath(); g.ellipse(x + u * 0.2, y - u * 0.08, u * 0.17, u * 0.08, 0, 0, TAU); g.fill(); g.stroke();
  g.fillStyle = "#f0e8d8"; for (let i = 0; i < 3; i++) { g.beginPath(); g.arc(x + u * (0.12 + i * 0.08), y - u * 0.12, u * 0.03, 0, TAU); g.fill(); }
  g.strokeStyle = "rgba(255,255,255,0.55)"; g.lineWidth = u * 0.03;
  for (let i = 0; i < 2; i++) { const ox = x - u * (0.26 - i * 0.12), oy = y - u * 0.2 - ((t * 0.5 + i * 0.5) % 1) * u * 0.4; g.beginPath(); g.moveTo(ox, oy); g.quadraticCurveTo(ox + u * 0.06, oy - u * 0.1, ox, oy - u * 0.2); g.stroke(); }
  g.restore();
}
function drawYellowSnake(st, x, y, u, now, kept) {   // 727장 업구렁이: 창고 밑 돌 틈에 똬리 튼 누런 구렁이, 혀를 날름. 모시면 알 하나가 놓여 있다
  const g = ctx, t = now / 1000, cx = x - u * 0.9, cy = y + u * 0.15;
  g.save(); g.lineCap = "round"; g.lineJoin = "round";
  g.fillStyle = "#8a8478"; g.strokeStyle = "#4a463e"; g.lineWidth = lineW(u) * 0.3;
  [[-0.55, 0.05, 0.28], [0.5, 0.0, 0.24], [0.0, -0.22, 0.22]].forEach(([dx, dy, r]) => { g.beginPath(); g.ellipse(cx + dx * u, cy + dy * u, r * u, r * u * 0.7, 0, 0, TAU); g.fill(); g.stroke(); });
  g.strokeStyle = "#5a4418"; g.lineWidth = u * 0.17; g.beginPath();
  for (let a = 0; a <= TAU * 2.2; a += 0.15) { const r = u * (0.08 + a * 0.045), px = cx + Math.cos(a) * r, py = cy + u * 0.1 + Math.sin(a) * r * 0.55; a ? g.lineTo(px, py) : g.moveTo(px, py); } g.stroke();
  g.strokeStyle = "#c8a040"; g.lineWidth = u * 0.12; g.stroke();
  g.strokeStyle = "rgba(90,60,20,0.6)"; g.lineWidth = u * 0.02; g.setLineDash([u * 0.05, u * 0.07]); g.stroke(); g.setLineDash([]);
  const a = TAU * 2.2, hr = u * (0.08 + a * 0.045), hx = cx + Math.cos(a) * hr, hy = cy + u * 0.1 + Math.sin(a) * hr * 0.55 - u * 0.12 + Math.sin(t * 1.3) * u * 0.03;
  g.fillStyle = "#c8a040"; g.strokeStyle = "#5a4418"; g.lineWidth = lineW(u) * 0.3; g.beginPath(); g.ellipse(hx, hy, u * 0.13, u * 0.09, -0.3, 0, TAU); g.fill(); g.stroke();
  g.fillStyle = "#1a1408"; g.beginPath(); g.arc(hx + u * 0.04, hy - u * 0.03, u * 0.02, 0, TAU); g.fill();
  if ((t % 2) < 0.5) { g.strokeStyle = "#d02020"; g.lineWidth = u * 0.02; g.beginPath(); g.moveTo(hx + u * 0.12, hy); g.lineTo(hx + u * 0.24, hy + u * 0.01); g.lineTo(hx + u * 0.28, hy - u * 0.03); g.moveTo(hx + u * 0.24, hy + u * 0.01); g.lineTo(hx + u * 0.28, hy + u * 0.05); g.stroke(); }
  if (kept) { g.fillStyle = "#f6efe0"; g.strokeStyle = "#8a7a60"; g.lineWidth = lineW(u) * 0.2; g.beginPath(); g.ellipse(cx + u * 0.6, cy + u * 0.4, u * 0.09, u * 0.12, 0, 0, TAU); g.fill(); g.stroke(); }
  g.restore();
}
function drawMillipedes(st, x, y, u, now, lv) {   // 726장 노래기: 집 벽 밑을 기어가는 검붉은 마디 벌레, 단계만큼. 노린내 김
  const g = ctx, t = now / 1000, n = 1 + lv * 2;
  g.save(); g.lineCap = "round";
  for (let i = 0; i < n; i++) { const h1 = hash(st[0] + i, 3.3), ph = (t * 0.08 + h1) % 1, bx = x - u * 1.2 + ph * u * 2.4, by = y + u * (0.1 + h1 * 0.35), dir = h1 > 0.5 ? 1 : -1;
    for (let k = 0; k < 8; k++) { const sx = bx - dir * k * u * 0.1, sy = by + Math.sin(t * 6 + k * 0.9 + i) * u * 0.025;
      g.fillStyle = k === 0 ? "#2a1408" : (k % 2 ? "#5a2410" : "#7a3418"); g.strokeStyle = "#f0d8a8"; g.lineWidth = u * 0.015; g.beginPath(); g.arc(sx, sy, u * 0.065, 0, TAU); g.fill(); g.stroke();
      g.strokeStyle = "#c89060"; g.lineWidth = u * 0.008; g.beginPath(); g.moveTo(sx, sy + u * 0.03); g.lineTo(sx + Math.sin(t * 12 + k) * u * 0.02, sy + u * 0.07); g.stroke(); } }
  g.strokeStyle = "rgba(150,170,90,0.45)"; g.lineWidth = u * 0.04;
  for (let i = 0; i < lv; i++) { const ox = x - u * 0.6 + i * u * 0.6, oy = y - u * 0.2 - ((t * 0.4 + i * 0.3) % 1) * u * 0.6; g.beginPath(); g.moveTo(ox, oy); g.bezierCurveTo(ox + u * 0.1, oy - u * 0.1, ox - u * 0.1, oy - u * 0.2, ox, oy - u * 0.3); g.stroke(); }
  g.restore();
}
function drawHyangnangCharm(st, x, y, u) {   // 726장 향랑각시 부적: 기둥에 거꾸로 붙인 한지, 먹 글씨 (뒤집힌 글자)
  const g = ctx, px = x + u * 0.75, py = y - u * 1.5;
  g.save(); g.translate(px, py); g.rotate(Math.PI + 0.04);
  g.fillStyle = "#f4ecd6"; g.strokeStyle = "#8a7a5a"; g.lineWidth = lineW(u) * 0.25; g.fillRect(-u * 0.16, -u * 0.32, u * 0.32, u * 0.64); g.strokeRect(-u * 0.16, -u * 0.32, u * 0.32, u * 0.64);
  g.fillStyle = "#1a1410"; g.font = `bold ${Math.round(u * 0.13)}px serif`; g.textAlign = "center";
  ["香", "娘", "閣", "氏"].forEach((c, i) => g.fillText(c, 0, -u * 0.18 + i * u * 0.14));
  g.restore();
}
function drawSunDrying(st, x, y, u, now) {   // 725장 처서 포쇄: 집 앞 장대 두 개 사이 빨랫줄에 옷가지·이불, 땅엔 멍석에 펼친 살림. 바람에 살랑
  const g = ctx, t = now / 1000, bx = x + u * 1.6, by = y + u * 0.6;
  g.save(); g.lineCap = "round";
  g.fillStyle = "#c8a868"; g.strokeStyle = "#6a5030"; g.lineWidth = lineW(u) * 0.3;
  g.beginPath(); g.moveTo(bx - u * 0.9, by + u * 0.1); g.lineTo(bx + u * 0.5, by - u * 0.15); g.lineTo(bx + u * 1.3, by + u * 0.35); g.lineTo(bx - u * 0.1, by + u * 0.6); g.closePath(); g.fill(); g.stroke();
  g.strokeStyle = "rgba(106,80,48,0.45)"; for (let i = 1; i < 6; i++) { const f = i / 6; g.beginPath(); g.moveTo(bx - u * 0.9 + u * 0.8 * f, by + u * 0.1 + u * 0.5 * f); g.lineTo(bx + u * 0.5 + u * 0.8 * f, by - u * 0.15 + u * 0.5 * f); g.stroke(); }
  for (let i = 0; i < 4; i++) { g.fillStyle = ["#e8dcc0", "#a8885a", "#d8c8a0", "#8a9a6a"][i]; g.beginPath(); g.ellipse(bx - u * 0.35 + i * u * 0.35, by + u * 0.15 + (i % 2) * u * 0.1, u * 0.16, u * 0.08, -0.3, 0, TAU); g.fill(); }
  const p1 = x - u * 1.4, p2 = x + u * 1.2, py = y - u * 1.9;
  g.strokeStyle = "#5a4430"; g.lineWidth = u * 0.08; g.beginPath(); g.moveTo(p1, y + u * 0.3); g.lineTo(p1, py); g.moveTo(p2, y + u * 0.3); g.lineTo(p2, py); g.stroke();
  g.strokeStyle = "#7a6a50"; g.lineWidth = u * 0.025; g.beginPath(); g.moveTo(p1, py + u * 0.05); g.quadraticCurveTo((p1 + p2) / 2, py + u * 0.25, p2, py + u * 0.05); g.stroke();
  const cl = [["#f0e6cc", 0.55, 0.75], ["#c8b080", 0.4, 0.6], ["#e0a8a0", 0.7, 0.9], ["#d8d0b8", 0.45, 0.55]];
  let cx = p1 + u * 0.15;
  g.strokeStyle = "#4a3828"; g.lineWidth = lineW(u) * 0.3;
  for (const [col, w, h] of cl) { const sw = Math.sin(t * 2 + cx) * u * 0.05, top = py + u * 0.05 + Math.sin(((cx - p1) / (p2 - p1)) * Math.PI) * u * 0.18;
    g.fillStyle = col; g.beginPath(); g.moveTo(cx, top); g.lineTo(cx + w * u, top); g.lineTo(cx + w * u + sw, top + h * u); g.lineTo(cx + sw, top + h * u); g.closePath(); g.fill(); g.stroke();
    g.strokeStyle = "rgba(74,56,40,0.35)"; g.beginPath(); g.moveTo(cx + w * u * 0.5, top); g.lineTo(cx + w * u * 0.5 + sw, top + h * u); g.stroke(); g.strokeStyle = "#4a3828";
    cx += w * u + u * 0.08; }
  g.fillStyle = "rgba(255,240,180,0.8)"; for (let i = 0; i < 3; i++) { const a = t * 1.5 + i * 2.1; g.beginPath(); g.arc(x + Math.cos(a) * u * 0.8, py - u * 0.3 + Math.sin(a * 1.3) * u * 0.15, u * 0.04, 0, TAU); g.fill(); }
  g.restore();
}
function drawRuddyKingfisher(g, x, y, u, now) {   // 724장 호반새: 가로 뻗은 마른 가지 위, 온몸이 불그레한 새, 커다란 새빨간 부리. 울 때 목을 빼고 부리를 벌린다
  const t = now / 1000, sing = (t % 5) < 1.2, by = y - u * 2.4;
  g.save(); g.lineCap = "round";
  g.strokeStyle = "#5a4430"; g.lineWidth = u * 0.12; g.beginPath(); g.moveTo(x - u * 1.0, by + u * 0.25); g.quadraticCurveTo(x, by + u * 0.15, x + u * 0.9, by + u * 0.32); g.stroke();
  g.strokeStyle = "#4a3828"; g.lineWidth = u * 0.06; g.beginPath(); g.moveTo(x + u * 0.5, by + u * 0.26); g.lineTo(x + u * 0.75, by - u * 0.05); g.stroke();
  g.fillStyle = "#b8442a"; g.strokeStyle = "#5a1a0a"; g.lineWidth = lineW(u) * 0.35;
  g.beginPath(); g.moveTo(x + u * 0.05, by + u * 0.05); g.lineTo(x + u * 0.35, by + u * 0.45); g.lineTo(x + u * 0.18, by + u * 0.45); g.closePath(); g.fill(); g.stroke();   // 꽁지
  g.fillStyle = "#d0603a"; g.beginPath(); g.ellipse(x, by - u * 0.05, u * 0.2, u * 0.26, 0.25, 0, TAU); g.fill(); g.stroke();
  g.fillStyle = "#e88a5a"; g.beginPath(); g.ellipse(x - u * 0.06, by + u * 0.02, u * 0.1, u * 0.16, 0.2, 0, TAU); g.fill();
  const hx = x - u * 0.1, hy = by - u * (sing ? 0.42 : 0.34);
  g.fillStyle = "#d0603a"; g.beginPath(); g.arc(hx, hy, u * 0.15, 0, TAU); g.fill(); g.stroke();
  g.fillStyle = "#e01818"; g.beginPath(); g.moveTo(hx - u * 0.1, hy - u * 0.03); g.lineTo(hx - u * 0.5, hy + (sing ? -u * 0.08 : u * 0.02)); g.lineTo(hx - u * 0.1, hy + u * 0.05); g.closePath(); g.fill(); g.stroke();
  if (sing) { g.beginPath(); g.moveTo(hx - u * 0.1, hy + u * 0.04); g.lineTo(hx - u * 0.45, hy + u * 0.12); g.lineTo(hx - u * 0.1, hy + u * 0.07); g.closePath(); g.fill(); g.stroke(); }
  g.fillStyle = "#1a1a1a"; g.beginPath(); g.arc(hx - u * 0.03, hy - u * 0.04, u * 0.03, 0, TAU); g.fill();
  if (sing) { g.fillStyle = "rgba(255,250,230,0.9)"; g.font = `${Math.round(u * 0.32)}px sans-serif`; g.fillText("쿄로로로~", hx - u * 1.6, hy - u * 0.4); }
  g.restore();
}
function drawPloverNest(g, x, y, u, eggs, chicks, now) {   // 723장 물떼새 둥지: 자갈 사이 오목한 자리, 자갈 무늬 알 넷 (또는 종종 뛰는 새끼)
  const t = now / 1000;
  g.save();
  for (let i = 0; i < 16; i++) { const a = i * 2.399, r = u * (0.3 + (i % 5) * 0.16); g.fillStyle = ["#a89c88", "#c4b8a2", "#8a8070"][i % 3]; g.beginPath(); g.ellipse(x + Math.cos(a) * r, y + Math.sin(a) * r * 0.45, u * 0.09, u * 0.06, a, 0, TAU); g.fill(); }
  if (eggs) { g.fillStyle = "rgba(90,70,50,0.25)"; g.beginPath(); g.ellipse(x, y, u * 0.3, u * 0.14, 0, 0, TAU); g.fill();
    for (const [ex, ey, a] of [[-0.1, -0.04, -0.6], [0.1, -0.04, 0.6], [-0.1, 0.06, -2.5], [0.1, 0.06, 2.5]]) { g.save(); g.translate(x + ex * u, y + ey * u); g.rotate(a); g.fillStyle = "#d8ccb0"; g.strokeStyle = "#6a5a40"; g.lineWidth = lineW(u) * 0.2; g.beginPath(); g.ellipse(0, 0, u * 0.06, u * 0.085, 0, 0, TAU); g.fill(); g.stroke(); g.fillStyle = "#3a2a1a"; for (let k = 0; k < 4; k++) { g.beginPath(); g.arc(Math.cos(k * 2.1) * u * 0.03, Math.sin(k * 1.7) * u * 0.05, u * 0.012, 0, TAU); g.fill(); } g.restore(); } }
  if (chicks) for (let i = 0; i < 3; i++) { const ph = t * 0.8 + i * 2.1, cx = x + Math.sin(ph) * u * 0.9, cy = y + Math.cos(ph * 0.7) * u * 0.35; g.fillStyle = "#c8b896"; g.beginPath(); g.ellipse(cx, cy - u * 0.12, u * 0.09, u * 0.08, 0, 0, TAU); g.fill(); g.strokeStyle = "#5a4a30"; g.lineWidth = lineW(u) * 0.3; g.beginPath(); g.moveTo(cx - u * 0.03, cy - u * 0.04); g.lineTo(cx - u * 0.04, cy + Math.abs(Math.sin(ph * 9)) * u * 0.03); g.moveTo(cx + u * 0.03, cy - u * 0.04); g.lineTo(cx + u * 0.04, cy); g.stroke(); }
  g.restore();
}
function drawPlover(g, x, y, u, now, broken) {   // 723장 꼬마물떼새: 갈색 등, 흰 배, 까만 목띠·노란 눈테. broken 이면 한쪽 날개를 펴 질질 끌며 비틀
  const t = now / 1000, wob = broken ? Math.sin(t * 9) * 0.18 : 0;
  g.save(); g.translate(x, y); g.rotate(wob);
  g.fillStyle = "rgba(0,0,0,0.2)"; g.beginPath(); g.ellipse(0, u * 0.03, u * 0.22, u * 0.07, 0, 0, TAU); g.fill();
  g.strokeStyle = "#d8a040"; g.lineWidth = u * 0.025; g.beginPath(); g.moveTo(-u * 0.04, -u * 0.08); g.lineTo(-u * 0.05, 0); g.moveTo(u * 0.04, -u * 0.08); g.lineTo(u * 0.05, 0); g.stroke();
  if (broken) { g.fillStyle = "#8a6a44"; g.beginPath(); g.moveTo(u * 0.05, -u * 0.16); g.quadraticCurveTo(u * 0.38, -u * 0.1 + Math.sin(t * 12) * u * 0.05, u * 0.42, u * 0.02); g.lineTo(u * 0.08, -u * 0.08); g.closePath(); g.fill(); }
  g.fillStyle = "#f4f0e6"; g.beginPath(); g.ellipse(0, -u * 0.15, u * 0.14, u * 0.09, 0, 0, TAU); g.fill();
  g.fillStyle = "#8a6a44"; g.beginPath(); g.ellipse(-u * 0.02, -u * 0.19, u * 0.14, u * 0.06, -0.1, Math.PI, TAU); g.fill();
  g.fillStyle = "#f4f0e6"; g.beginPath(); g.arc(-u * 0.13, -u * 0.25, u * 0.07, 0, TAU); g.fill();
  g.fillStyle = "#8a6a44"; g.beginPath(); g.arc(-u * 0.13, -u * 0.27, u * 0.065, Math.PI, TAU); g.fill();
  g.fillStyle = "#1a1a1a"; g.fillRect(-u * 0.2, -u * 0.215, u * 0.13, u * 0.03); g.beginPath(); g.arc(-u * 0.16, -u * 0.26, u * 0.018, 0, TAU); g.fill();
  g.strokeStyle = "#f0c020"; g.lineWidth = u * 0.01; g.beginPath(); g.arc(-u * 0.16, -u * 0.26, u * 0.027, 0, TAU); g.stroke();
  g.fillStyle = "#1a1a1a"; g.beginPath(); g.moveTo(-u * 0.19, -u * 0.25); g.lineTo(-u * 0.25, -u * 0.245); g.lineTo(-u * 0.19, -u * 0.235); g.fill();
  g.restore();
}
function drawShedBarley(st, x, y, u) {   // 722장 망종: 베지 않고 둔 보리 — 고랑에 쏟아진 낟알, 비 맞으면 이삭에 푸른 싹
  const inv = st[5] || {}, B2 = S.balance || {}, over = (S.clockDay || 0) - inv["보리익은날"] - (B2["mjg.ok"] ?? 2), g = ctx;
  if (over <= 0 && !inv["보리싹"]) return;
  g.save();
  const n = Math.min(60, 10 + over * 12);
  for (let i = 0; i < n; i++) { const px = x + (hash(st[0] + i, 2.3) - 0.5) * u * 2.6, py = y + (hash(i, st[0] + 1.7) - 0.4) * u * 1.0;
    g.fillStyle = i % 3 ? "#c8a040" : "#b08a30"; g.beginPath(); g.ellipse(px, py, u * 0.075, u * 0.042, hash(i, 5) * 3, 0, TAU); g.fill(); }
  if (inv["보리싹"]) { g.strokeStyle = "#4aa82a"; g.lineWidth = u * 0.045; g.lineCap = "round"; for (let i = 0; i < 14; i++) { const px = x + (hash(st[0] + i, 7.7) - 0.5) * u * 2.2, py = y - u * (0.6 + hash(i, 3.3) * 0.5); g.beginPath(); g.moveTo(px, py); g.quadraticCurveTo(px + u * 0.05, py - u * 0.08, px + u * 0.02, py - u * 0.14); g.stroke(); } }
  g.restore();
}
function drawSoakedSeeds(st, x, y, u, now) {   // 721장 곡우: 물독 아가리에 뜬 볍씨, 싹 트면 하얀 싹눈, 썩으면 거품
  const inv = st[5] || {}, age = (S.clockDay || 0) - (inv["불린날"] ?? (S.clockDay || 0)), g = ctx, t = now / 1000, B2 = S.balance || {};
  const sprout = age >= (B2["gwu.days"] ?? 2), rot = age > (B2["gwu.rot"] ?? 5);
  g.save();
  const cy = y - u * 1.6;
  for (let i = 0; i < 12; i++) { const a = i * 2.399, r = Math.sqrt((i + 0.5) / 12) * u * 0.42, px = x + Math.cos(a) * r, py = cy + Math.sin(a) * r * 0.3 + Math.sin(t * 1.5 + i) * u * 0.01;
    g.fillStyle = rot ? "#8a7a40" : "#d8b860"; g.strokeStyle = "#6a4a18"; g.lineWidth = lineW(u) * 0.2; g.beginPath(); g.ellipse(px, py, u * 0.075, u * 0.04, a, 0, TAU); g.fill(); g.stroke();
    if (sprout && !rot) { g.strokeStyle = "#fbf8ea"; g.lineWidth = u * 0.035; g.lineCap = "round"; g.beginPath(); g.moveTo(px, py); g.quadraticCurveTo(px + u * 0.03, py - u * 0.09, px + u * 0.01, py - u * 0.15); g.stroke(); } }
  if (rot) { for (let i = 0; i < 5; i++) { const ph = (t * 0.5 + i / 5) % 1; g.strokeStyle = `rgba(200,210,160,${(0.8 * (1 - ph)).toFixed(2)})`; g.lineWidth = lineW(u) * 0.3; g.beginPath(); g.arc(x + (i - 2) * u * 0.12, cy - ph * u * 0.12, u * (0.03 + ph * 0.03), 0, TAU); g.stroke(); } }
  g.restore();
}
function drawFreshPlaster(st, x, y, u) {   // 720장 경칩 흙벽: 벽 아랫도리에 새로 메운 진흙 자국 (손바닥 결)
  const g = ctx;
  g.save();
  for (let i = 0; i < 7; i++) { const h1 = hash(st[0] + i, 9.1), px = x - u * 1.1 + i * u * 0.36 + (h1 - 0.5) * u * 0.1, py = y - u * (1.0 + hash(i, st[0]) * 0.9);
    g.fillStyle = i % 2 ? "#6a4428" : "#7a5032"; g.strokeStyle = "#5a4028"; g.lineWidth = lineW(u) * 0.25; g.beginPath(); g.ellipse(px, py, u * 0.28, u * 0.17, (h1 - 0.5) * 0.6, 0, TAU); g.fill(); g.stroke(); g.fillStyle = "rgba(255,240,210,0.35)"; g.beginPath(); g.ellipse(px - u * 0.08, py - u * 0.06, u * 0.1, u * 0.04, -0.3, 0, TAU); g.fill();
    g.strokeStyle = "rgba(60,40,20,0.5)"; g.beginPath(); for (let k = -1; k <= 1; k++) { g.moveTo(px - u * 0.12, py + k * u * 0.035); g.quadraticCurveTo(px, py + k * u * 0.035 - u * 0.03, px + u * 0.12, py + k * u * 0.035); } g.stroke(); }
  g.restore();
}
function drawHairWashSplash(g, x, y, u, now) {   // 719장 유두: 머리 감는 이 둘레로 튀는 물방울과 물결
  const t = now / 1000;
  g.save();
  for (let i = 0; i < 3; i++) { const k = (t * 0.6 + i / 3) % 1; g.strokeStyle = `rgba(120,180,230,${(0.9 * (1 - k)).toFixed(2)})`; g.lineWidth = lineW(u) * 1.1; g.beginPath(); g.ellipse(x, y + u * 0.1, u * (0.4 + k * 1.2), u * (0.15 + k * 0.45), 0, 0, TAU); g.stroke(); }
  for (let i = 0; i < 14; i++) { const ph = (t * 1.4 + i * 0.13) % 1, a = i * 0.8 + 0.3, dx = Math.cos(a) * u * (0.3 + ph * 0.8), dy = -Math.sin(ph * Math.PI) * u * 1.2;
    g.fillStyle = `rgba(90,160,225,${(0.95 * (1 - ph * 0.6)).toFixed(2)})`; g.beginPath(); g.ellipse(x + dx, y - u * 1.2 + dy, u * 0.08, u * 0.12, 0, 0, TAU); g.fill(); g.strokeStyle = "rgba(255,255,255,0.8)"; g.lineWidth = lineW(u) * 0.25; g.stroke(); }
  g.restore();
}
function drawLonghornBeetle(g, x, y, u, now, flying) {   // 718장 하늘소: 흰 점 박힌 새까만 등, 제 몸보다 긴 마디 더듬이, 가끔 더듬이를 휘젓는다
  const t = now / 1000, w = Math.sin(t * 2.3) * 0.25;
  g.save(); g.translate(x, y - (flying ? u * 0.6 + Math.sin(t * 9) * u * 0.05 : 0));
  if (!flying) { g.fillStyle = "rgba(0,0,0,0.22)"; g.beginPath(); g.ellipse(0, u * 0.05, u * 0.3, u * 0.1, 0, 0, TAU); g.fill(); }
  g.strokeStyle = "#16161a"; g.lineWidth = u * 0.03; g.lineCap = "round";
  for (const s of [-1, 1]) { g.beginPath(); g.moveTo(s * u * 0.05, -u * 0.28); g.quadraticCurveTo(s * u * (0.35 + w * s), -u * 0.75, s * u * (0.75 + w * 0.3), -u * (0.35 - w * 0.2)); g.stroke();
    for (let k = 1; k < 6; k++) { const f = k / 6; g.fillStyle = k % 2 ? "#e8e8ee" : "#16161a"; g.beginPath(); g.arc(s * u * (0.05 + 0.7 * f), -u * (0.28 + 0.35 * Math.sin(f * Math.PI)), u * 0.022, 0, TAU); g.fill(); }
    for (const k of [-0.1, 0.02, 0.14]) { g.beginPath(); g.moveTo(s * u * 0.1, k * u); g.lineTo(s * u * 0.26, (k + 0.06) * u); g.lineTo(s * u * 0.3, (k + 0.14) * u); g.stroke(); } }
  if (flying) { g.fillStyle = "rgba(220,220,230,0.4)"; for (const s of [-1, 1]) { g.beginPath(); g.ellipse(s * u * 0.25, -u * 0.05, u * 0.25, u * 0.1, s * (0.4 + Math.sin(t * 40) * 0.3), 0, TAU); g.fill(); } }
  g.fillStyle = "#121216"; g.strokeStyle = "#000"; g.lineWidth = lineW(u) * 0.3; g.beginPath(); g.ellipse(0, 0, u * 0.13, u * 0.26, 0, 0, TAU); g.fill(); g.stroke();
  g.beginPath(); g.arc(0, -u * 0.27, u * 0.08, 0, TAU); g.fill();
  g.fillStyle = "#f4f4f8"; for (const [px, py] of [[-0.06, -0.12], [0.05, -0.05], [-0.05, 0.05], [0.06, 0.13], [-0.03, 0.18], [0.02, -0.17]]) { g.beginPath(); g.arc(px * u, py * u, u * 0.025, 0, TAU); g.fill(); }
  g.restore();
}
function drawPopcornPot(g, x, y, u, k, now) {   // 717장 강냉이: 불 위 토기, 뚜껑이 들썩이고 하얀 강냉이가 튀어 오른다 (튀는 세기는 지난 초로)
  const e = k[0], first = k[1], ready = k[2], burn = k[3], t = now / 1000;
  const rate = e < first ? 0 : e < ready ? Math.sin(Math.PI * (e - first) / Math.max(1, ready - first)) * 0.9 + 0.1 : 0.04;
  g.save();
  g.fillStyle = "#8a5a32"; g.strokeStyle = "#3a2414"; g.lineWidth = lineW(u) * 0.6; g.beginPath(); g.moveTo(x - u * 0.55, y - u * 0.75); g.quadraticCurveTo(x - u * 0.62, y - u * 0.15, x, y - u * 0.12); g.quadraticCurveTo(x + u * 0.62, y - u * 0.15, x + u * 0.55, y - u * 0.75); g.closePath(); g.fill(); g.stroke();
  const hop = rate > 0.3 ? Math.abs(Math.sin(t * 22)) * u * 0.08 * rate : 0;
  g.fillStyle = "#9a6a3e"; g.beginPath(); g.ellipse(x, y - u * 0.78 - hop, u * 0.6, u * 0.16, Math.sin(t * 17) * 0.08 * rate, 0, TAU); g.fill(); g.stroke();
  g.fillStyle = "#6a4024"; g.beginPath(); g.arc(x, y - u * 0.9 - hop, u * 0.08, 0, TAU); g.fill();
  for (let i = 0; i < Math.round(rate * 9); i++) { const ph = (t * 1.6 + i * 0.37) % 1, sx = x + (hash(i, Math.floor(t * 1.6 + i * 0.37)) - 0.5) * u * 1.6, sy = y - u * 0.9 - Math.sin(ph * Math.PI) * u * 1.5;
    g.fillStyle = "#fbf4dc"; g.strokeStyle = "#a88a4a"; g.lineWidth = lineW(u) * 0.2; g.beginPath(); g.arc(sx + (ph - 0.5) * u * 0.3, sy, u * 0.11, 0, TAU); g.fill(); g.stroke(); }
  if (e > burn) { for (let i = 0; i < 4; i++) { const ph = (t * 0.4 + i / 4) % 1; g.fillStyle = `rgba(60,50,45,${(0.5 * (1 - ph)).toFixed(2)})`; g.beginPath(); g.arc(x + Math.sin(t + i) * u * 0.2, y - u * 1.1 - ph * u * 1.6, u * (0.2 + ph * 0.35), 0, TAU); g.fill(); } }
  g.restore();
}
function drawPurslanePile(st, x, y, u, now) {   // 716장 쇠비름: 고랑에 뽑혀 나뒹구는 붉은 줄기·통통한 잎 무더기 (줌만큼)
  const n = (st[5] || {})["쇠비름"] || 0, g = ctx;
  g.save(); g.lineCap = "round";
  for (let i = 0; i < n * 2; i++) { const h1 = hash(st[0] + i * 5.3, 3.7), h2 = hash(i * 1.9, st[0]), px = x + (h1 - 0.5) * u * 2.4, py = y + (h2 - 0.3) * u * 0.9;
    for (let k = 0; k < 4; k++) { const a = k * 1.57 + h1 * 4, ex = px + Math.cos(a) * u * 0.48, ey = py + Math.sin(a) * u * 0.24;
      g.strokeStyle = "#a8423a"; g.lineWidth = u * 0.075; g.beginPath(); g.moveTo(px, py); g.quadraticCurveTo((px + ex) / 2, (py + ey) / 2 - u * 0.06, ex, ey); g.stroke();
      g.fillStyle = k % 2 ? "#5a9a3a" : "#6aaa44"; g.strokeStyle = "#2a4a1a"; g.lineWidth = lineW(u) * 0.2; g.beginPath(); g.ellipse(ex, ey, u * 0.15, u * 0.09, a, 0, TAU); g.fill(); g.stroke();
      g.beginPath(); g.ellipse((px + ex) / 2, (py + ey) / 2 - u * 0.03, u * 0.11, u * 0.07, a, 0, TAU); g.fill(); } }
  g.restore();
}
function drawStinkBugs(st, x, y, u, now) {   // 714장 노린재: 콩대에 붙은 방패꼴 초록갈색 벌레 (단계만큼)
  const lv = (st[5] || {})["노린재"] || 0, g = ctx, t = now / 1000;
  g.save();
  for (let i = 0; i < lv * 4; i++) { const h = hash(st[0] * 7 + i, i * 13), bx = x + (h - 0.5) * u * 2.6, by = y - u * 0.9 + (hash(i, st[0]) - 0.5) * u * 1.2 + Math.sin(t * 0.8 + i) * u * 0.03, a = h * 6;
    g.translate(bx, by); g.rotate(a); g.scale(2.6, 2.6); g.fillStyle = i % 3 ? "#4a3018" : "#5a2a14"; g.strokeStyle = "#f0e0a0"; g.lineWidth = lineW(u) * 0.15;
    g.beginPath(); g.moveTo(0, -u * 0.13); g.lineTo(u * 0.11, -u * 0.04); g.lineTo(u * 0.06, u * 0.12); g.lineTo(-u * 0.06, u * 0.12); g.lineTo(-u * 0.11, -u * 0.04); g.closePath(); g.fill(); g.stroke(); g.fillStyle = "#e8c850"; g.beginPath(); g.arc(0, u * 0.01, u * 0.025, 0, TAU); g.fill(); g.strokeStyle = "#2a1a08";
    g.beginPath(); g.moveTo(-u * 0.05, -u * 0.12); g.lineTo(-u * 0.1, -u * 0.2); g.moveTo(u * 0.05, -u * 0.12); g.lineTo(u * 0.1, -u * 0.2); g.stroke(); g.setTransform(1, 0, 0, 1, 0, 0); }
  g.restore();
}
function drawBedbugs(st, x, y, u, now) {   // 713장 빈대: 문지방·벽 틈을 기는 납작한 적갈색 벌레 (단계만큼), 빈대막이 날엔 쑥 연기 한 가닥
  const inv = st[5] || {}, lv = inv["빈대"] || 0, g = ctx, t = now / 1000;
  g.save();
  for (let i = 0; i < lv * 4; i++) { const ph = (t * 0.15 + i * 0.137) % 1, a = i * 2.1 + ph * 2, bx = x - u * 0.5 + Math.cos(a) * u * (0.6 + (i % 3) * 0.25), by = y - u * 0.35 + Math.sin(a) * u * 0.25;
    g.fillStyle = "#8a2e1a"; g.strokeStyle = "#2a0a04"; g.lineWidth = lineW(u) * 0.35; g.beginPath(); g.ellipse(bx, by, u * 0.12, u * 0.085, a, 0, TAU); g.fill(); g.stroke(); g.fillStyle = "rgba(255,200,170,0.5)"; g.beginPath(); g.ellipse(bx - u * 0.03, by - u * 0.03, u * 0.04, u * 0.025, a, 0, TAU); g.fill(); g.beginPath(); for (const s of [-1, 1]) for (const k of [-1, 0, 1]) { g.moveTo(bx + s * u * 0.08, by + k * u * 0.04); g.lineTo(bx + s * u * 0.16, by + k * u * 0.07 - u * 0.02); } g.stroke(); }
  if (inv["빈대막이"] === (S.clockDay || 0)) { for (let i = 0; i < 4; i++) { const k = (t * 0.3 + i / 4) % 1; g.fillStyle = `rgba(200,210,190,${(0.45 * (1 - k)).toFixed(2)})`; g.beginPath(); g.arc(x - u * 0.5 + Math.sin(t + i) * u * 0.3, y - u * 1.2 - k * u * 1.8, u * (0.25 + k * 0.4), 0, TAU); g.fill(); } }
  g.restore();
}
function drawEomBranch(st, x, y, u) {   // 712장 문 위에 가로 건 엄나무 가지 (올해 것만): 굵은 가시 돋은 잿빛 가지, 양끝을 새끼로 묶음
  const inv = st[5] || {}; if (inv["엄나무"] == null || inv["엄나무"] !== Math.floor(((S.clockDay || 1) - 1) / 24)) return;
  const g = ctx, lw = lineW(u), cx = x - u * 0.5, yy = y - u * 1.85, x0 = cx - u * 1.0, x1 = cx + u * 1.0;
  g.save(); g.lineCap = "round";
  g.strokeStyle = THEME.ink; g.lineWidth = u * 0.24; g.beginPath(); g.moveTo(x0, yy + u * 0.06); g.lineTo(x1, yy - u * 0.06); g.stroke();
  g.strokeStyle = "#8a7c68"; g.lineWidth = u * 0.15; g.stroke();
  g.fillStyle = THEME.ink; for (let i = 0; i < 11; i++) { const px = x0 + u * 0.1 + i * u * 0.18, py = yy + u * 0.06 - (px - x0) / (x1 - x0) * u * 0.12, s = i % 2 ? 1 : -1; g.beginPath(); g.moveTo(px - u * 0.06, py); g.lineTo(px + u * 0.06, py); g.lineTo(px + u * 0.03, py + s * u * 0.26); g.closePath(); g.fill(); }
  g.strokeStyle = "#d8bf7a"; g.lineWidth = lw * 0.9; for (const ex of [x0 + u * 0.08, x1 - u * 0.08]) { g.beginPath(); g.moveTo(ex, yy - u * 0.2); g.lineTo(ex, yy + u * 0.2); g.stroke(); }
  g.restore();
}
function drawGeumjulRope(st, x, y, u, now) {   // 금줄 (236장): 집 앞을 가로지른 왼새끼, 사이사이 검은 숯과 푸른 솔가지가 대롱대롱
  const g = ctx, lw = lineW(u), x0 = x - u * 1.25, x1 = x + u * 1.25, y0 = y - u * 1.55, sag = u * 0.3, sw = Math.sin(now / 900 + st[0]) * u * 0.03;
  const at = (t) => [x0 + (x1 - x0) * t, y0 + sag * 4 * t * (1 - t)];
  g.strokeStyle = THEME.ink; g.lineWidth = lw * 2.2; g.beginPath(); g.moveTo(x0, y0); g.quadraticCurveTo(x, y0 + sag * 2, x1, y0); g.stroke();
  g.strokeStyle = "#d8bf7a"; g.lineWidth = lw * 1.2; g.stroke();
  g.strokeStyle = "rgba(120,90,40,0.7)"; g.lineWidth = lw * 0.45; for (let i = 1; i < 14; i++) { const [px, py] = at(i / 14); g.beginPath(); g.moveTo(px - u * 0.04, py - u * 0.04); g.lineTo(px + u * 0.04, py + u * 0.04); g.stroke(); }
  for (let i = 1; i <= 5; i++) { const [px, py] = at(i / 6), hx = px + sw;
    g.strokeStyle = "#6a5a3a"; g.lineWidth = lw * 0.5; g.beginPath(); g.moveTo(px, py); g.lineTo(hx, py + u * 0.16); g.stroke();
    if (i % 2) { g.fillStyle = "#26221e"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.5; g.beginPath(); g.ellipse(hx, py + u * 0.24, u * 0.08, u * 0.09, 0.3, 0, TAU); g.fill(); g.stroke(); }
    else { g.strokeStyle = "#3e7a3a"; g.lineWidth = lw * 0.6; for (const a of [-0.45, 0, 0.45]) { g.beginPath(); g.moveTo(hx, py + u * 0.14); g.lineTo(hx + Math.sin(a) * u * 0.14, py + u * 0.14 + Math.cos(a) * u * 0.2); g.stroke(); } } }
}
function drawWellMurk(st, x, y, u, now, days) {   // 우물 치기 (258장): 흐려지는 우물물. 날이 갈수록 물빛이 탁해지고 낙엽·이끼가 뜬다. 친 날엔 맑은 물에 반짝임
  const g = ctx, dirty = ((S.balance || {})["uchi.dirty"] ?? 6), k = Math.min(1, days / dirty), cy = y - u * 0.9;
  if (days <= 0) { const t = now / 600; g.fillStyle = "rgba(255,255,255,0.8)"; for (let i = 0; i < 3; i++) { const a = t + i * 2.1, s = (Math.sin(a * 1.7) + 1) * u * 0.05; g.beginPath(); g.arc(x + Math.cos(a) * u * 0.5, cy + Math.sin(a) * u * 0.12, s, 0, TAU); g.fill(); } return; }
  g.fillStyle = `rgba(92,104,48,${0.25 + 0.55 * k})`; g.beginPath(); g.ellipse(x, cy, u * 0.92, u * 0.26, 0, 0, TAU); g.fill();   // 탁한 물빛
  const n = Math.min(7, Math.floor(days * 7 / dirty)), lw = Math.max(1, u * 0.03);
  for (let i = 0; i < n; i++) { const a = i * 2.39 + (st[0] % 7), r = 0.25 + (i % 3) * 0.22, lx = x + Math.cos(a) * u * 0.75 * r, ly = cy + Math.sin(a) * u * 0.2 * r, rot = a * 1.3;   // 뜬 낙엽
    g.save(); g.translate(lx, ly); g.rotate(rot); g.fillStyle = ["#b0702a", "#c99a3a", "#7d5a2a"][i % 3]; g.strokeStyle = THEME.ink; g.lineWidth = lw;
    g.beginPath(); g.ellipse(0, 0, u * 0.13, u * 0.06, 0, 0, TAU); g.fill(); g.stroke(); g.restore(); }
  if (k >= 1) { g.fillStyle = "#5f7a34"; for (const [dx, dy] of [[-1.05, -0.75], [-0.6, -0.62], [0.85, -0.78], [1.1, -0.45]]) { g.beginPath(); g.arc(x + dx * u, y + dy * u, u * 0.1, 0, TAU); g.arc(x + (dx + 0.1) * u, y + (dy + 0.04) * u, u * 0.08, 0, TAU); g.fill(); }   // 테에 낀 이끼
    const t = now / 400; g.fillStyle = THEME.ink; for (let i = 0; i < 2; i++) { g.beginPath(); g.arc(x + Math.cos(t + i * 3) * u * 0.6, cy - u * 0.5 + Math.sin(t * 1.7 + i) * u * 0.15, u * 0.04, 0, TAU); g.fill(); } }   // 날파리
}

function drawWeaselSigns(st, x, y, u, now) {   // 족제비 (249장): 닭장 곁 가지 통덫, 털린 날 아침엔 흙에 찍힌 작은 발자국과 흩어진 깃털
  const g = ctx, lw = lineW(u), fi = st[5] || {};
  if (fi["덫"]) { const tx = x + u * 0.95, ty = y + u * 0.3;
    g.fillStyle = "rgba(40,30,20,0.2)"; g.beginPath(); g.ellipse(tx, ty + u * 0.05, u * 0.32, u * 0.1, 0, 0, TAU); g.fill();
    g.fillStyle = "#9a7448"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.7; g.beginPath(); g.rect(tx - u * 0.28, ty - u * 0.22, u * 0.56, u * 0.24); g.fill(); g.stroke();
    g.strokeStyle = "rgba(70,45,20,0.7)"; g.lineWidth = lw * 0.4; for (let i = 1; i < 5; i++) { g.beginPath(); g.moveTo(tx - u * 0.28 + i * u * 0.112, ty - u * 0.22); g.lineTo(tx - u * 0.28 + i * u * 0.112, ty + u * 0.02); g.stroke(); }
    g.fillStyle = "#8d877c"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.6; g.beginPath(); g.ellipse(tx - u * 0.18, ty - u * 0.3, u * 0.12, u * 0.08, -0.4, 0, TAU); g.fill(); g.stroke();   // 누름돌
    g.strokeStyle = "#6a4a28"; g.lineWidth = lw * 0.5; g.beginPath(); g.moveTo(tx - u * 0.28, ty - u * 0.22); g.lineTo(tx - u * 0.36, ty - u * 0.44); g.stroke(); }
  if (fi["족제비"] === (S.clockDay || 0)) {
    g.fillStyle = "rgba(70,50,30,0.55)"; for (let i = 0; i < 6; i++) { const px = x - u * (0.4 + i * 0.32), py = y + u * (0.45 + (i % 2) * 0.12 + i * 0.05);
      g.beginPath(); g.ellipse(px, py, u * 0.08, u * 0.055, 0, 0, TAU); g.fill(); for (const d of [-1, 0, 1]) { g.beginPath(); g.arc(px - u * 0.09, py + d * u * 0.05, u * 0.022, 0, TAU); g.fill(); } }
    for (const [fx, fy, a] of [[-0.3, 0.2, 0.6], [0.25, 0.4, -0.9], [-0.7, 0.55, 1.8]]) { g.save(); g.translate(x + fx * u, y + fy * u); g.rotate(a + Math.sin(now / 700 + fx) * 0.08); g.fillStyle = "#e8dcc4"; g.strokeStyle = "rgba(60,45,30,0.7)"; g.lineWidth = lw * 0.4; g.beginPath(); g.ellipse(0, 0, u * 0.16, u * 0.05, 0, 0, TAU); g.fill(); g.stroke(); g.restore(); }
  }
}
function drawGosaSiru(st, x, y, u, now) {   // 고사 (248장): 문 앞 짚 방석 위 시루째 놓인 붉은 팥시루떡, 김이 모락모락
  const g = ctx, lw = lineW(u), cx = x - u * 0.95, cy = y + u * 0.35;
  g.fillStyle = "rgba(40,30,20,0.2)"; g.beginPath(); g.ellipse(cx, cy + u * 0.05, u * 0.5, u * 0.16, 0, 0, TAU); g.fill();
  g.fillStyle = "#d2b36e"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.7; g.beginPath(); g.ellipse(cx, cy, u * 0.46, u * 0.15, 0, 0, TAU); g.fill(); g.stroke();   // 짚 방석
  g.fillStyle = "#a8643a"; g.beginPath(); g.moveTo(cx - u * 0.3, cy - u * 0.02); g.lineTo(cx - u * 0.36, cy - u * 0.42); g.lineTo(cx + u * 0.36, cy - u * 0.42); g.lineTo(cx + u * 0.3, cy - u * 0.02); g.closePath(); g.fill(); g.stroke();   // 시루
  g.strokeStyle = "rgba(70,35,15,0.6)"; g.lineWidth = lw * 0.5; for (const sx of [-0.18, 0, 0.18]) { g.beginPath(); g.moveTo(cx + sx * u, cy - u * 0.3); g.lineTo(cx + sx * u * 0.9, cy - u * 0.08); g.stroke(); }
  g.fillStyle = "#8c2f26"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.7; g.beginPath(); g.ellipse(cx, cy - u * 0.44, u * 0.37, u * 0.1, 0, 0, TAU); g.fill(); g.stroke();   // 팥고물 떡
  g.fillStyle = "rgba(240,225,200,0.6)"; for (const sx of [-0.2, -0.05, 0.12, 0.24]) { g.beginPath(); g.arc(cx + sx * u, cy - u * 0.45, u * 0.025, 0, TAU); g.fill(); }
  for (let i = 0; i < 3; i++) { const ph = (now / 1600 + i / 3 + hash(st[0], 9)) % 1; g.strokeStyle = `rgba(255,255,255,${0.5 * (1 - ph)})`; g.lineWidth = lw * 0.8; g.beginPath(); const bx = cx + (i - 1) * u * 0.15, by = cy - u * 0.55 - ph * u * 0.7; g.moveTo(bx, by); g.quadraticCurveTo(bx + u * 0.08, by - u * 0.1, bx, by - u * 0.2); g.stroke(); }
}
function drawIpchun(st, x, y, u0, now) {   // 입춘첩 (252장): 대문 양쪽 기둥에 붙인 흰 한지 두 장, 먹 글씨 넉 자씩
  const g = ctx, u = u0 * 1.35, lw = lineW(u0);
  for (const s of [-1, 1]) { const px = x + s * u0 * 0.66, py = y - u0 * 1.45, w = u * 0.2, h = u * 0.72;
    g.save(); g.translate(px, py); g.rotate(s * 0.06);
    g.fillStyle = "#f6f0e0"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.6; g.beginPath(); g.rect(-w / 2, 0, w, h); g.fill(); g.stroke();
    g.strokeStyle = "#b8322a"; g.lineWidth = lw * 0.35; g.strokeRect(-w / 2 + u * 0.025, u * 0.025, w - u * 0.05, h - u * 0.05);
    g.fillStyle = "#1e1a16"; for (let k = 0; k < 4; k++) { const cy = u * (0.1 + k * 0.155); g.fillRect(-w * 0.28, cy, w * 0.56, u * 0.022); g.fillRect(-u * 0.012, cy - u * 0.035, u * 0.024, u * 0.1); g.fillRect(-w * 0.22, cy + u * 0.06, w * 0.44, u * 0.018); }
    g.restore(); }
}
function drawBokjori(st, x, y, u0, now) {   // 복조리 (247장): 대문 기둥 위 붉은 실로 묶은 조리 한 쌍, 바람에 살랑
  const u = u0 * 1.4, g = ctx, lw = lineW(u0), hx = x + u0 * 1.1, hy = y - u0 * 1.85, sw = Math.sin(now / 1100 + st[0]) * 0.08;
  g.strokeStyle = "#b8322a"; g.lineWidth = lw * 0.7; g.beginPath(); g.moveTo(hx, hy - u * 0.12); g.lineTo(hx, hy + u * 0.12); g.stroke();
  for (const s of [-1, 1]) { g.save(); g.translate(hx, hy + u * 0.1); g.rotate(s * 0.32 + sw);
    g.strokeStyle = THEME.ink; g.lineWidth = lw * 1.1; g.beginPath(); g.moveTo(0, 0); g.lineTo(0, u * 0.32); g.stroke();
    g.strokeStyle = "#c9a664"; g.lineWidth = lw * 0.6; g.stroke();   // 손잡이
    g.fillStyle = "#d8b878"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.7; g.beginPath(); g.ellipse(0, u * 0.5, u * 0.15, u * 0.2, 0, 0, TAU); g.fill(); g.stroke();   // 바가지 몸
    g.strokeStyle = "rgba(120,85,35,0.75)"; g.lineWidth = lw * 0.35; for (let i = -2; i <= 2; i++) { g.beginPath(); g.moveTo(i * u * 0.05, u * 0.33); g.lineTo(i * u * 0.06, u * 0.68); g.stroke(); }
    for (let k = 0; k < 3; k++) { const yy = u * (0.4 + k * 0.1), w = u * 0.14 * Math.sqrt(1 - ((yy - u * 0.5) / (u * 0.2)) ** 2); g.beginPath(); g.moveTo(-w, yy); g.lineTo(w, yy); g.stroke(); }
    g.restore(); }
  g.fillStyle = "#b8322a"; g.beginPath(); g.arc(hx, hy + u * 0.1, u * 0.05, 0, TAU); g.fill();   // 매듭
}
function drawRainGauge(st, x, y, u, lw, g, now) {   // 측우기 (239장): 넓적한 돌 받침 위 곧은 원통 토기, 안에 고인 빗물 높이가 눈금으로 보인다. 비 오면 물방울이 똑똑
  const fi = st[5] || {}, mm = fi["물"] || 0, lvl = Math.min(1, mm / 60);
  g.fillStyle = "rgba(40,30,20,0.18)"; g.beginPath(); g.ellipse(x, y + u * 0.1, u * 0.7, u * 0.22, 0, 0, TAU); g.fill();
  const frame = cachedSprite("raingauge", 1.6, 2.2, 0.8, 1.9, (c, uu) => {
    const l = lineW(uu);
    inked(c, "#9a948a", l, (p) => { p.moveTo(-0.62 * uu, 0); p.lineTo(-0.5 * uu, -0.38 * uu); p.lineTo(0.5 * uu, -0.38 * uu); p.lineTo(0.62 * uu, 0); p.closePath(); });   // 돌 받침
    inked(c, "#b3aca0", l, (p) => p.ellipse(0, -0.38 * uu, 0.5 * uu, 0.13 * uu, 0, 0, TAU));
    inked(c, "#b8774a", l, (p) => p.rect(-0.26 * uu, -1.6 * uu, 0.52 * uu, 1.22 * uu));   // 원통
    c.strokeStyle = "rgba(80,40,20,0.6)"; c.lineWidth = l * 0.5; for (let i = 1; i < 6; i++) { const yy = -0.38 * uu - i * 0.2 * uu; c.beginPath(); c.moveTo(0.14 * uu, yy); c.lineTo(0.26 * uu, yy); c.stroke(); }   // 눈금
    inked(c, "#8a4f2e", l, (p) => p.ellipse(0, -1.6 * uu, 0.26 * uu, 0.08 * uu, 0, 0, TAU));
  });
  blit(frame, x, y);
  if (lvl > 0) { g.fillStyle = "rgba(90,150,210,0.75)"; const top = y - u * 0.4 - lvl * u * 1.15; g.fillRect(x - u * 0.2, top, u * 0.24, y - u * 0.4 - top); }
  if (S.wx && (S.wx.w === "rain" || S.wx.w === "storm")) { const ph = (now / 500 + hash(st[0], 5)) % 1; g.fillStyle = "rgba(150,200,240,0.9)"; g.beginPath(); g.ellipse(x, y - u * (2.4 - ph * 0.8), u * 0.04, u * 0.07, 0, 0, TAU); g.fill(); }
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 6) worldLabel(`측우기 · ${mm}mm`, x, y - u * 2.2, u, "#f3ead8");
}
function drawRattle(st, x, y, u, lw, g, now) {   // 조가비 딸랑이 줄 (270장): 나뭇가지 말뚝 둘 사이 무릎 높이 끈에 흰 조가비가 줄줄이. 바람에 달랑달랑
  g.fillStyle = "rgba(40,30,20,0.16)"; g.beginPath(); g.ellipse(x, y + u * 0.1, u * 1.5, u * 0.3, 0, 0, TAU); g.fill();
  const frame = cachedSprite("rattle", 3.4, 1.8, 1.7, 1.6, (c, uu) => {
    const l = lineW(uu);
    for (const s of [-1, 1]) inked(c, "#6b4a2a", l, (p) => { p.moveTo(s * 1.35 * uu - 0.06 * uu, 0.05 * uu); p.lineTo(s * 1.35 * uu - 0.04 * uu, -1.2 * uu); p.lineTo(s * 1.35 * uu + 0.05 * uu, -1.2 * uu); p.lineTo(s * 1.35 * uu + 0.07 * uu, 0.05 * uu); p.closePath(); });   // 말뚝
    c.strokeStyle = "#a8875a"; c.lineWidth = l * 0.7; c.beginPath(); c.moveTo(-1.35 * uu, -1.0 * uu); c.quadraticCurveTo(0, -0.62 * uu, 1.35 * uu, -1.0 * uu); c.stroke();   // 끈
  });
  blit(frame, x, y);
  const sway = Math.sin(now / 420 + hash(st[0], 9) * 6) * 0.05 * u;
  for (let i = -4; i <= 4; i++) { const t = (i + 4) / 8, sx = x + (t - 0.5) * 2.7 * u, sy = y - u * (1.0 - 4 * t * (1 - t) * 0.38) + 0.18 * u;
    g.strokeStyle = "rgba(120,90,50,0.8)"; g.lineWidth = lw * 0.4; g.beginPath(); g.moveTo(sx, sy - 0.16 * u); g.lineTo(sx + sway, sy); g.stroke();
    g.fillStyle = "#f2e6d2"; g.strokeStyle = "#5a4630"; g.lineWidth = lw * 0.5; g.beginPath(); g.ellipse(sx + sway, sy + 0.08 * u, 0.09 * u, 0.12 * u, sway / u * 3, 0, TAU); g.fill(); g.stroke(); }
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 6) worldLabel(`딸랑이 줄${(st[5] || {})["울림"] ? ` · 고라니 ${(st[5] || {})["울림"]}번 쫓음` : ""}`, x, y - u * 1.9, u, "#f3ead8");
}
function drawReedBlind(st, x, y, u, lw, g, now) {   // 갈대발 (228장): 기둥 둘 사이에 건 누런 갈대 발, 아래로 옅은 그늘. 바람에 살랑
  g.fillStyle = "rgba(40,30,20,0.18)"; g.beginPath(); g.ellipse(x, y + u * 0.5, u * 1.4, u * 0.6, 0, 0, TAU); g.fill();
  const frame = cachedSprite("reedblind", 3.0, 2.8, 1.5, 2.5, (c, uu) => {
    const l = lineW(uu);
    for (const s of [-1, 1]) inked(c, "#7a5230", l, (p) => p.rect(s * 1.15 * uu - 0.07 * uu, -2.2 * uu, 0.14 * uu, 2.2 * uu));   // 기둥
    inked(c, "#cfb47a", l, (p) => p.rect(-1.05 * uu, -2.05 * uu, 2.1 * uu, 1.5 * uu));   // 발
    c.strokeStyle = "rgba(120,90,40,0.55)"; c.lineWidth = l * 0.5; for (let i = 1; i < 18; i++) { const xx = -1.05 * uu + i * 2.1 * uu / 18; c.beginPath(); c.moveTo(xx, -2.05 * uu); c.lineTo(xx, -0.55 * uu); c.stroke(); }
    c.strokeStyle = "#6a4a28"; c.lineWidth = l * 0.8; for (const yy of [-1.75, -1.3, -0.85]) { c.beginPath(); c.moveTo(-1.05 * uu, yy * uu); c.lineTo(1.05 * uu, yy * uu); c.stroke(); }   // 엮은 끈
    inked(c, "#bfa064", l, (p) => p.ellipse(0, -2.12 * uu, 1.12 * uu, 0.12 * uu, 0, 0, TAU));   // 말아 올린 윗단
  });
  blit(frame, x, y);
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 6) worldLabel("갈대발 · 그늘", x, y - u * 2.7, u, "#f3ead8");
}
function drawJeotdok(st, x, y, u, lw, g, now) {   // 젓독 (219장): 땅에 반쯤 묻은 배부른 옹기, 넓적한 돌 뚜껑. 다 삭으면 짭조름한 김이 아른
  const fi = st[5] || {}, ripe = (fi["젓"] || 0) > 0, busy = (fi["삭힘"] || 0) > 0;
  const frame = cachedSprite("jeotdok", 1.8, 1.8, 0.9, 1.25, (c, uu) => {
    const l = lineW(uu);
    inked(c, "#6b4a2c", l * 0.6, (p) => p.ellipse(0, 0.05 * uu, 0.85 * uu, 0.32 * uu, 0, 0, TAU));   // 파낸 흙
    inked(c, "#7a4a2a", l, (p) => { p.moveTo(-0.6 * uu, 0); p.bezierCurveTo(-0.78 * uu, -0.55 * uu, -0.5 * uu, -0.92 * uu, -0.32 * uu, -0.95 * uu); p.lineTo(0.32 * uu, -0.95 * uu); p.bezierCurveTo(0.5 * uu, -0.92 * uu, 0.78 * uu, -0.55 * uu, 0.6 * uu, 0); p.quadraticCurveTo(0, 0.12 * uu, -0.6 * uu, 0); });   // 옹기 몸
    c.strokeStyle = "rgba(240,210,160,0.35)"; c.lineWidth = l * 0.8; c.beginPath(); c.moveTo(-0.45 * uu, -0.35 * uu); c.quadraticCurveTo(-0.5 * uu, -0.65 * uu, -0.3 * uu, -0.82 * uu); c.stroke();   // 윤
    c.strokeStyle = "rgba(60,30,15,0.5)"; c.lineWidth = l * 0.5; c.beginPath(); c.moveTo(-0.62 * uu, -0.45 * uu); c.quadraticCurveTo(0, -0.38 * uu, 0.62 * uu, -0.45 * uu); c.stroke();   // 손 무늬
    inked(c, THEME.stoneTop, l * 0.8, (p) => p.ellipse(0.02 * uu, -1.0 * uu, 0.46 * uu, 0.16 * uu, -0.05, 0, TAU));   // 돌 뚜껑
  });
  blit(frame, x, y);
  if (ripe) for (let i = 0; i < 3; i++) { const t = (now / 1400 + i / 3) % 1, wx = x + Math.sin(t * 6 + i) * u * 0.12 + (i - 1) * u * 0.18, wy = y - u * (1.15 + t * 0.7); g.strokeStyle = `rgba(250,240,220,${0.55 * (1 - t)})`; g.lineWidth = lw * 0.7; g.beginPath(); g.moveTo(wx, wy); g.quadraticCurveTo(wx + u * 0.08, wy - u * 0.1, wx, wy - u * 0.2); g.stroke(); }
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 8) worldLabel(ripe ? `젓독 · 젓갈 ${fi["젓"]}` : busy ? "젓독 · 삭는 중" : "젓독", x, y - u * 1.6, u, "#f3ead8");
}
function drawLantern(st, x, y, u, lw, g, now) {   // 연등 (217장): 대나무 장대 끝 가지에 매단 둥근 한지 등. 켜지면 속불이 은은히 비친다
  const fi = st[5] || {}, oil = (fi["기름"] || 0) > 0, lit = oil && ((S.snaps[S.snaps.length - 1] || {}).dark || 0) > ((S.balance || {})["deung.dark"] ?? 0.35);
  const frame = cachedSprite("lantern", 2.0, 3.6, 1.0, 3.3, (c, uu) => {
    const l = lineW(uu);
    for (const [dx, dy, r] of [[-0.28, 0, 0.22], [0.26, 0.03, 0.2], [0, 0.1, 0.24]]) inked(c, r > 0.21 ? THEME.stone : THEME.stoneTop, l * 0.6, (p) => p.ellipse(dx * uu, dy * uu, r * uu, r * 0.7 * uu, 0, 0, TAU));
    inked(c, "#8fae5a", l * 0.7, (p) => rrect(p, -0.06 * uu, -2.75 * uu, 0.12 * uu, 2.75 * uu, 0.04 * uu));   // 대나무 장대
    c.strokeStyle = "#5f7d36"; c.lineWidth = l * 0.6; for (const yy of [-0.7, -1.45, -2.2]) { c.beginPath(); c.moveTo(-0.07 * uu, yy * uu); c.lineTo(0.07 * uu, yy * uu); c.stroke(); }   // 마디
    c.strokeStyle = "#7a9a4a"; c.lineWidth = l * 0.8; c.beginPath(); c.moveTo(0, -2.7 * uu); c.quadraticCurveTo(0.35 * uu, -2.95 * uu, 0.62 * uu, -2.78 * uu); c.stroke();   // 가지
    c.strokeStyle = "#c9a86a"; c.lineWidth = l * 0.5; c.beginPath(); c.moveTo(0.6 * uu, -2.78 * uu); c.lineTo(0.6 * uu, -2.55 * uu); c.stroke();   // 끈
  });
  blit(frame, x, y);
  const sw = Math.sin(now / 900 + st[0]) * 0.06, lx = x + u * (0.6 + sw * 0.4), ly = y - u * 2.15;
  g.save(); g.translate(lx, ly - u * 0.4); g.rotate(sw); g.translate(-lx, -(ly - u * 0.4));
  if (lit) {   // 속불이 비치는 등
    const fl = 1 + Math.sin(now / 140 + st[0]) * 0.05;
    const gr = g.createRadialGradient(lx, ly, 0, lx, ly, u * 1.1 * fl); gr.addColorStop(0, "rgba(255,214,140,0.55)"); gr.addColorStop(1, "rgba(255,170,80,0)");
    g.fillStyle = gr; g.beginPath(); g.arc(lx, ly, u * 1.1 * fl, 0, TAU); g.fill();
  }
  blob(g, lx, ly, u * 0.36, u * 0.42, lit ? "#ffcf86" : "#e9dcc0", lw * 0.6, 0);   // 한지 등
  g.strokeStyle = lit ? "rgba(214,120,50,0.6)" : "rgba(150,120,80,0.55)"; g.lineWidth = lw * 0.4;
  for (const k of [-0.2, 0, 0.2]) { g.beginPath(); g.ellipse(lx, ly, Math.abs(u * 0.36 * Math.cos(k * 4)), u * 0.41, 0, -Math.PI / 2, Math.PI / 2); g.stroke(); }   // 살
  g.fillStyle = "#b8452f"; g.fillRect(lx - u * 0.22, ly - u * 0.48, u * 0.44, u * 0.09); g.fillRect(lx - u * 0.22, ly + u * 0.39, u * 0.44, u * 0.09);   // 붉은 테
  g.strokeStyle = "#b8452f"; g.lineWidth = lw * 0.5; for (const k of [-0.1, 0.1]) { g.beginPath(); g.moveTo(lx + k * u, ly + u * 0.48); g.lineTo(lx + k * u * 1.4, ly + u * 0.78); g.stroke(); }   // 술
  if (lit) blob(g, lx, ly + u * 0.05, u * 0.09, u * 0.14, "#fff2c0", 0, 0);
  g.restore();
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 8) worldLabel(oil ? `연등 · ${Math.round((fi["기름"] || 0) / 60)}분` : "연등", x, y - u * 3.5, u, "#f3ead8");
}
function drawOilPress(st, x, y, u, lw, g, now) {   // 기름틀 (215장): 통나무 받침 위 두 짝 판 사이에 누름돌, 아래 토기로 기름이 똑똑
  const drip = (now / 700 + st[0]) % 1;
  groundShadow(g, x, y, u * 1.0, u * 0.25);
  for (const sx of [-0.7, 0.7]) inked(g, "#7a5530", lw, (c) => rrect(c, x + sx * u - u * 0.12, y - u * 0.9, u * 0.24, u * 0.95, u * 0.05));   // 기둥
  inked(g, "#9a6e3e", lw, (c) => rrect(c, x - u * 0.95, y - u * 0.55, u * 1.9, u * 0.22, u * 0.06));   // 아래 판
  inked(g, "#a87a48", lw, (c) => rrect(c, x - u * 0.85, y - u * 0.85, u * 1.7, u * 0.2, u * 0.06));   // 위 판
  g.strokeStyle = "rgba(60,40,20,0.45)"; g.lineWidth = Math.max(1, u * 0.02); g.beginPath(); for (const xx of [-0.5, 0, 0.5]) { g.moveTo(x + xx * u, y - u * 0.83); g.lineTo(x + xx * u + u * 0.1, y - u * 0.67); } g.stroke();
  inked(g, "#8d877c", lw, (c) => c.ellipse(x, y - u * 1.08, u * 0.42, u * 0.26, 0, 0, TAU));   // 누름돌
  g.fillStyle = "rgba(255,255,255,0.3)"; g.beginPath(); g.ellipse(x - u * 0.12, y - u * 1.16, u * 0.16, u * 0.07, -0.2, 0, TAU); g.fill();
  inked(g, "#b0703a", lw * 0.8, (c) => { c.moveTo(x - u * 0.22, y - u * 0.2); c.quadraticCurveTo(x - u * 0.26, y + u * 0.05, x, y + u * 0.06); c.quadraticCurveTo(x + u * 0.26, y + u * 0.05, x + u * 0.22, y - u * 0.2); c.closePath(); });   // 받이 토기
  g.fillStyle = "#c89a2a"; g.beginPath(); g.ellipse(x, y - u * 0.2, u * 0.2, u * 0.05, 0, 0, TAU); g.fill();   // 고인 기름
  g.fillStyle = "#e0b040"; g.beginPath(); g.ellipse(x, y - u * 0.33 + drip * u * 0.12, u * 0.03, u * 0.045, 0, 0, TAU); g.fill();   // 똑똑
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 6) worldLabel("기름틀", x, y - u * 1.55, u, "#f3ead8");
}

function drawPond(st, x, y, u, lw, g, now) {   // 연못 (212장): 돌 두른 둥근 물, 자라면 둥근 연잎이 뜨고 여름엔 분홍 연꽃, 가을엔 시든 잎과 연밥, 겨울엔 언 물
  const fi = st[5] || {}, has = fi["연"], gr = has ? (fi["자람"] || 0) : 0, sea = S.wx && S.wx.season, rx = u * 1.35, ry = u * 0.62;
  const frozen = sea === "겨울";
  inked(g, "#6e5a44", lw, (c) => c.ellipse(x, y, rx + u * 0.12, ry + u * 0.1, 0, 0, TAU));   // 진흙 둑
  const wg = g.createLinearGradient(x, y - ry, x, y + ry);
  wg.addColorStop(0, frozen ? "#cfe2ea" : "#4f8fa0"); wg.addColorStop(1, frozen ? "#a9c6d2" : "#2f6274");
  g.fillStyle = wg; g.beginPath(); g.ellipse(x, y, rx, ry, 0, 0, TAU); g.fill();
  g.save(); g.beginPath(); g.ellipse(x, y, rx, ry, 0, 0, TAU); g.clip();
  if (frozen) { g.strokeStyle = "rgba(255,255,255,0.7)"; g.lineWidth = Math.max(1, u * 0.025); g.beginPath(); g.moveTo(x - rx * 0.5, y - ry * 0.2); g.lineTo(x - rx * 0.1, y + ry * 0.1); g.lineTo(x + rx * 0.3, y - ry * 0.05); g.moveTo(x - rx * 0.1, y + ry * 0.1); g.lineTo(x, y + ry * 0.5); g.stroke(); }
  else { g.strokeStyle = "rgba(220,240,245,0.45)"; g.lineWidth = Math.max(1, u * 0.02); for (let i = 0; i < 3; i++) { const ph = ((now / 2600 + i / 3 + st[0] * 0.13) % 1), cx = x + (hash(st[0], 70 + i) - 0.5) * rx, cy = y + (hash(st[0], 80 + i) - 0.5) * ry * 0.8; g.globalAlpha = 1 - ph; g.beginPath(); g.ellipse(cx, cy, u * (0.08 + ph * 0.3), u * (0.03 + ph * 0.12), 0, 0, TAU); g.stroke(); } g.globalAlpha = 1;
    g.fillStyle = "rgba(255,255,255,0.25)"; g.beginPath(); g.ellipse(x - rx * 0.35, y - ry * 0.45, rx * 0.35, ry * 0.12, -0.1, 0, TAU); g.fill(); }
  if (!frozen && (fi["붕어"] || 0) > 0) {   // 317장 붕어: 물속을 맴도는 거무스름한 붕어 그림자
    for (let i = 0; i < Math.min(5, fi["붕어"]); i++) { const ph = now / (2600 + i * 450) + hash(st[0], 90 + i) * TAU, rr = 0.35 + hash(st[0], 95 + i) * 0.4, fx = x + Math.cos(ph) * rx * rr, fy = y + Math.sin(ph) * ry * rr, dir = ph + Math.PI / 2;
      g.save(); g.translate(fx, fy); g.rotate(Math.atan2(Math.sin(dir) * ry, Math.cos(dir) * rx)); g.fillStyle = i % 2 ? "rgba(60,50,30,0.55)" : "rgba(150,110,50,0.55)";
      g.beginPath(); g.ellipse(0, 0, u * 0.17, u * 0.07, 0, 0, TAU); g.fill(); g.beginPath(); g.moveTo(-u * 0.15, 0); g.lineTo(-u * 0.27, -u * 0.07); g.lineTo(-u * 0.27, u * 0.07); g.closePath(); g.fill(); g.restore(); }
  }
  g.restore();
  if (has && !frozen) {
    const pads = Math.max(1, Math.round(gr / 100 * 7)), wither = sea === "가을";
    const spots = [];
    for (let i = 0; i < pads; i++) { const a = hash(st[0], 10 + i) * TAU, r = 0.2 + hash(st[0], 20 + i) * 0.62, px = x + Math.cos(a) * rx * r, py = y + Math.sin(a) * ry * r, s = u * (0.2 + hash(st[0], 30 + i) * 0.13) * (0.5 + gr / 200); spots.push([px, py, s]);
      const nick = hash(st[0], 40 + i) * TAU;
      inked(g, wither ? "#9a8a4a" : "#5f9a3e", lw * 0.6, (c) => { c.moveTo(px, py); c.ellipse(px, py, s, s * 0.5, 0, nick + 0.35, nick + TAU - 0.05); c.closePath(); });   // 둥근 연잎 (한쪽 홈)
      g.strokeStyle = wither ? "rgba(90,70,30,0.6)" : "rgba(200,235,160,0.6)"; g.lineWidth = Math.max(1, u * 0.015); g.beginPath(); for (let k = 0; k < 5; k++) { const aa = nick + 0.6 + k * 1.15; g.moveTo(px, py); g.lineTo(px + Math.cos(aa) * s * 0.8, py + Math.sin(aa) * s * 0.4); } g.stroke(); }
    if (gr >= 100 && sea === "여름") {   // 연꽃: 꽃대 위로 분홍 꽃잎
      for (let i = 0; i < Math.min(3, spots.length); i++) { const [px, py] = spots[i], fx = px + u * 0.1, fy = py - u * (0.45 + 0.1 * i), sw = Math.sin(now / 1400 + i * 2 + st[0]) * u * 0.02;
        g.strokeStyle = "#4e7a34"; g.lineWidth = Math.max(1, u * 0.03); g.beginPath(); g.moveTo(px + u * 0.05, py); g.quadraticCurveTo(fx - u * 0.05, (py + fy) / 2, fx + sw, fy); g.stroke();
        if (i === 2) { inked(g, "#e58aa8", lw * 0.6, (c) => { c.moveTo(fx + sw, fy - u * 0.32); c.quadraticCurveTo(fx + sw + u * 0.16, fy - u * 0.08, fx + sw, fy); c.quadraticCurveTo(fx + sw - u * 0.16, fy - u * 0.08, fx + sw, fy - u * 0.32); }); continue; }   // 봉오리
        for (const [a, col] of [[-1.0, "#f2a9c0"], [1.0, "#f2a9c0"], [-0.5, "#f7c4d4"], [0.5, "#f7c4d4"], [0, "#fbe0e8"]]) {
          inked(g, col, lw * 0.5, (c) => { const tx = fx + sw + Math.sin(a) * u * 0.3, ty = fy - Math.cos(a) * u * 0.34; c.moveTo(fx + sw, fy); c.quadraticCurveTo(fx + sw + Math.sin(a - 0.5) * u * 0.27, fy - Math.cos(a - 0.5) * u * 0.18, tx, ty); c.quadraticCurveTo(fx + sw + Math.sin(a + 0.5) * u * 0.27, fy - Math.cos(a + 0.5) * u * 0.18, fx + sw, fy); });
          g.strokeStyle = "rgba(200,60,110,0.5)"; g.lineWidth = Math.max(1, u * 0.012); g.beginPath(); g.moveTo(fx + sw, fy); g.lineTo(fx + sw + Math.sin(a) * u * 0.2, fy - Math.cos(a) * u * 0.24); g.stroke(); }
        g.fillStyle = "#f0d050"; g.beginPath(); g.ellipse(fx + sw, fy - u * 0.06, u * 0.07, u * 0.04, 0, 0, TAU); g.fill(); }
    } else if (wither && gr >= 100) {   // 가을: 고개 숙인 연밥
      for (let i = 0; i < Math.min(2, spots.length); i++) { const [px, py] = spots[i], fx = px + u * 0.15, fy = py - u * 0.4;
        g.strokeStyle = "#7a6a3a"; g.lineWidth = Math.max(1, u * 0.03); g.beginPath(); g.moveTo(px, py); g.quadraticCurveTo(px, fy, fx, fy + u * 0.05); g.stroke();
        inked(g, "#8a7040", lw * 0.6, (c) => c.ellipse(fx + u * 0.05, fy + u * 0.08, u * 0.11, u * 0.08, 0.5, 0, TAU));
        g.fillStyle = "#4a3820"; for (let k = 0; k < 4; k++) { g.beginPath(); g.arc(fx + u * (0.01 + (k % 2) * 0.07), fy + u * (0.05 + (k >> 1) * 0.05), u * 0.018, 0, TAU); g.fill(); } }
    }
  }
  for (let i = 0; i < 12; i++) { const a = i / 12 * TAU + hash(st[0], i) * 0.2, sx = x + Math.cos(a) * (rx + u * 0.1), sy = y + Math.sin(a) * (ry + u * 0.08), sr = u * (0.13 + hash(st[0], 50 + i) * 0.07);   // 둘레 돌
    inked(g, i % 3 ? "#9a948a" : "#857f74", lw * 0.6, (c) => c.ellipse(sx, sy, sr, sr * 0.65, a, 0, TAU));
    g.fillStyle = "rgba(255,255,255,0.25)"; g.beginPath(); g.ellipse(sx - sr * 0.25, sy - sr * 0.25, sr * 0.35, sr * 0.18, 0, 0, TAU); g.fill(); }
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 6) worldLabel(!has ? "연못 · 연근을 묻자" : gr < 100 ? `연못 · 연잎 ${Math.floor(gr)}%` : sea === "여름" ? "연못 · 연꽃" : "연못", x, y - u * 1.6, u, "#f3ead8");
}

function drawOwlBox(st, x, y, u, lw, g, now) {   // 부엉이 집 (206장): 기둥 위 나무 상자, 둥근 구멍. 밤엔 부엉이가 구멍 밖에 앉아 눈이 빛나고, 밑엔 잿빛 덩이
  const fi = st[5] || {}, owl = fi["부엉이"], n = fi["펠릿"] || 0, dark = (S.snaps[S.snaps.length - 1] || {}).dark || 0;
  groundShadow(g, x, y, u * 0.5, u * 0.15);
  inked(g, "#7a5530", lw, (c) => rrect(c, x - u * 0.1, y - u * 1.6, u * 0.2, u * 1.65, u * 0.04));   // 기둥
  g.strokeStyle = "#c9a36a"; g.lineWidth = Math.max(1, u * 0.04); g.beginPath(); g.moveTo(x - u * 0.12, y - u * 1.45); g.lineTo(x + u * 0.12, y - u * 1.4); g.moveTo(x - u * 0.12, y - u * 1.35); g.lineTo(x + u * 0.12, y - u * 1.3); g.stroke();   // 끈
  inked(g, "#9a6e3e", lw, (c) => rrect(c, x - u * 0.38, y - u * 2.4, u * 0.76, u * 0.85, u * 0.05));   // 상자
  inked(g, "#6e4a28", lw, (c) => { c.moveTo(x - u * 0.5, y - u * 2.35); c.lineTo(x, y - u * 2.7); c.lineTo(x + u * 0.5, y - u * 2.35); c.closePath(); });   // 지붕
  g.strokeStyle = "rgba(60,40,20,0.5)"; g.lineWidth = Math.max(1, u * 0.02); g.beginPath(); for (const yy of [-2.15, -1.9]) { g.moveTo(x - u * 0.36, y + yy * u); g.lineTo(x + u * 0.36, y + yy * u); } g.stroke();
  g.fillStyle = "#2a1c10"; g.beginPath(); g.arc(x, y - u * 2.05, u * 0.15, 0, TAU); g.fill();   // 구멍
  if (owl && dark >= 0.3) {   // 밤: 부엉이가 상자 앞 횃대에
    const bob = Math.sin(now / 900 + st[0]) * u * 0.02, ox = x + u * 0.05, oy = y - u * 2.95 + bob;
    inked(g, "#8a6a48", lw, (c) => c.ellipse(ox, oy, u * 0.26, u * 0.32, 0, 0, TAU));
    inked(g, "#c9a87c", lw * 0.6, (c) => c.ellipse(ox, oy + u * 0.08, u * 0.15, u * 0.2, 0, 0, TAU));
    g.fillStyle = "#5a4430"; for (const s of [-1, 1]) { g.beginPath(); g.moveTo(ox + s * u * 0.12, oy - u * 0.24); g.lineTo(ox + s * u * 0.22, oy - u * 0.42); g.lineTo(ox + s * u * 0.04, oy - u * 0.28); g.fill(); }   // 귀깃
    const blink = (now / 1000 + st[0] * 0.37) % 5 < 0.15;
    for (const s of [-1, 1]) { g.fillStyle = "#ffcf3a"; g.beginPath(); g.arc(ox + s * u * 0.1, oy - u * 0.1, u * 0.075, 0, TAU); g.fill(); g.fillStyle = "#1a120a"; if (blink) g.fillRect(ox + s * u * 0.1 - u * 0.075, oy - u * 0.11, u * 0.15, u * 0.02); else { g.beginPath(); g.arc(ox + s * u * 0.1, oy - u * 0.1, u * 0.035, 0, TAU); g.fill(); } }
    g.fillStyle = "#e0b040"; g.beginPath(); g.moveTo(ox - u * 0.03, oy - u * 0.02); g.lineTo(ox + u * 0.03, oy - u * 0.02); g.lineTo(ox, oy + u * 0.05); g.fill();
  } else if (owl) {   // 낮: 구멍 속에 잠든 눈
    g.strokeStyle = "#c9a87c"; g.lineWidth = Math.max(1, u * 0.025); g.beginPath(); for (const s of [-1, 1]) { g.moveTo(x + s * u * 0.09 - u * 0.04, y - u * 2.06); g.quadraticCurveTo(x + s * u * 0.09, y - u * 2.02, x + s * u * 0.09 + u * 0.04, y - u * 2.06); } g.stroke();
  }
  for (let i = 0; i < n; i++) inked(g, "#8d8678", lw * 0.5, (c) => c.ellipse(x + u * (0.25 + i * 0.16), y + u * 0.02 - (i % 2) * u * 0.05, u * 0.09, u * 0.05, 0.3, 0, TAU));   // 펠릿
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 6) worldLabel(owl ? `부엉이 집 · 부엉이${n ? ` · 덩이 ${n}` : ""}` : "부엉이 집 · 빈 상자", x, y - u * 3.4, u, "#f3ead8");
}

function drawPyogo(st, x, y, u, lw, g, now) {   // 표고목 (200장): 비스듬히 기대 세운 참나무 토막 둘, 균사는 흰 점, 돋은 표고는 갈색 갓
  const fi = st[5] || {}, gr = fi["자람"] || 0, n = fi["표고"] || 0;
  groundShadow(g, x, y, u * 0.9, u * 0.22);
  inked(g, "#7a5530", lw, (c) => { c.moveTo(x - u * 0.15, y - u * 1.35); c.lineTo(x + u * 0.05, y - u * 1.4); c.lineTo(x + u * 0.05, y + u * 0.05); c.lineTo(x - u * 0.15, y + u * 0.08); c.closePath(); });   // 받침 말뚝
  const logs = [[-0.55, 0.0, -0.32], [0.5, 0.05, 0.3]];
  for (let k = 0; k < 2; k++) { const [ox, oy, a] = logs[k];
    g.save(); g.translate(x + ox * u, y + oy * u); g.rotate(a);
    inked(g, "#8a6238", lw, (c) => rrect(c, -u * 0.2, -u * 1.25, u * 0.4, u * 1.3, u * 0.08));   // 껍질
    g.strokeStyle = "rgba(60,40,20,0.6)"; g.lineWidth = Math.max(1, u * 0.025); g.beginPath(); for (const yy of [-1.05, -0.75, -0.45, -0.15]) { g.moveTo(-u * 0.17, yy * u); g.quadraticCurveTo(0, (yy + 0.06) * u, u * 0.17, yy * u); } g.stroke();
    inked(g, "#d8b27a", lw * 0.7, (c) => c.ellipse(0, -u * 1.25, u * 0.2, u * 0.08, 0, 0, TAU));   // 나이테 단면
    g.fillStyle = "rgba(255,255,250,0.9)"; const dots = Math.floor(gr / 12); for (let i = 0; i < dots; i++) { g.beginPath(); g.arc((hash(st[0] + k, i) - 0.5) * u * 0.3, -u * (0.1 + hash(st[0] + k, 20 + i) * 1.0), u * 0.035, 0, TAU); g.fill(); }   // 균사
    const caps = Math.ceil(n / 2) - (k === 1 && n % 2 ? 1 : 0);
    for (let i = 0; i < caps; i++) { const cy = -u * (0.35 + i * 0.35), side = i % 2 ? 1 : -1;
      inked(g, "#e9d8b8", lw * 0.5, (c) => c.rect(side > 0 ? u * 0.17 : -u * 0.27, cy - u * 0.02, u * 0.1, u * 0.08));
      inked(g, "#7a4a26", lw * 0.8, (c) => { c.ellipse(side * u * 0.36, cy, u * 0.27, u * 0.17, 0, Math.PI, 0); c.quadraticCurveTo(side * u * 0.36, cy + u * 0.05, side * u * 0.36 - u * 0.27, cy); });
      g.strokeStyle = "rgba(240,225,200,0.9)"; g.lineWidth = Math.max(1, u * 0.025); g.beginPath(); g.moveTo(side * u * 0.24, cy - u * 0.07); g.lineTo(side * u * 0.32, cy - u * 0.12); g.moveTo(side * u * 0.4, cy - u * 0.13); g.lineTo(side * u * 0.48, cy - u * 0.07); g.stroke(); }
    g.restore(); }
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 6) worldLabel(gr < 100 ? `표고목 · 균사 ${Math.floor(gr)}%` : `표고목 · 표고 ${n}`, x, y - u * 1.8, u, "#f3ead8");
}

function drawSapTap(st, x, y, u, lw, g, now) {   // 수액 받이 (198장): 나무 쪽으로 비스듬히 꽂힌 대나무 대롱, 밑에 받친 토기, 고이면 물방울이 똑똑
  const fi = st[5] || {}, v = fi["수액"] || 0, cap = (S.balance || {})["sap.cap"] ?? 6, flowing = S.wx && S.wx.sap;
  const px = x - u * 0.2, py = y;
  groundShadow(g, px, py, u * 0.5, u * 0.16);
  g.lineCap = "round";
  for (const [c2, w2] of [[THEME.ink, u * 0.14 + lw * 2], ["#9cbc5a", u * 0.14]]) { g.strokeStyle = c2; g.lineWidth = w2; g.beginPath(); g.moveTo(x - u * 0.9, y - u * 1.05); g.lineTo(px + u * 0.05, py - u * 0.75); g.stroke(); }   // 대롱
  g.strokeStyle = "rgba(60,90,30,0.7)"; g.lineWidth = Math.max(1, u * 0.03); g.beginPath(); g.moveTo(x - u * 0.5, y - u * 0.93); g.lineTo(x - u * 0.45, y - u * 0.83); g.stroke();   // 마디
  inked(g, "#b9784a", lw, (c) => { c.moveTo(px - u * 0.38, py - u * 0.42); c.quadraticCurveTo(px - u * 0.42, py + u * 0.05, px, py + u * 0.08); c.quadraticCurveTo(px + u * 0.42, py + u * 0.05, px + u * 0.38, py - u * 0.42); c.closePath(); });   // 토기
  inked(g, v > 0.2 ? "#cfe4ee" : "#6a4428", lw * 0.7, (c) => c.ellipse(px, py - u * 0.42, u * 0.36, u * 0.11, 0, 0, TAU));   // 고인 수액
  if (v >= cap - 0.01) { g.fillStyle = "rgba(255,255,255,0.7)"; g.beginPath(); g.ellipse(px - u * 0.1, py - u * 0.45, u * 0.12, u * 0.03, 0, 0, TAU); g.fill(); }
  if (flowing) { const t = (now / 700 + st[0] * 0.37) % 1, dy = t * u * 0.33; g.fillStyle = "rgba(200,230,245,0.95)"; g.strokeStyle = "rgba(80,120,150,0.8)"; g.lineWidth = Math.max(1, u * 0.02); g.beginPath(); g.ellipse(px + u * 0.05, py - u * 0.75 + dy, u * 0.045, u * 0.065, 0, 0, TAU); g.fill(); g.stroke(); }   // 똑똑
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 6) worldLabel(`수액 받이 · ${Math.floor(v)}/${cap}`, x, y - u * 1.6, u, "#f3ead8");
}

function drawMopan(st, x, y, u, lw, g, now) {   // 모판 (195장): 진흙을 편 낮은 판, 촘촘한 어린 모
  const fi = st[5] || {}, W2 = u * 1.1, H2 = u * 0.55, ready = (fi["모"] || 0) > 0, gr = ready ? 100 : fi["볍씨"] ? (fi["모자람"] || 0) : -1;
  groundShadow(g, x, y + H2 * 0.3, W2 * 1.1, H2 * 0.7);
  inked(g, "#9a7a4a", lw, (c) => { c.moveTo(x - W2, y - H2); c.lineTo(x + W2, y - H2); c.lineTo(x + W2 * 1.05, y + H2); c.lineTo(x - W2 * 1.05, y + H2); c.closePath(); });   // 흙테
  g.fillStyle = "#5e4a30"; g.beginPath(); g.moveTo(x - W2 + u * 0.15, y - H2 + u * 0.12); g.lineTo(x + W2 - u * 0.15, y - H2 + u * 0.12); g.lineTo(x + W2 * 1.05 - u * 0.15, y + H2 - u * 0.12); g.lineTo(x - W2 * 1.05 + u * 0.15, y + H2 - u * 0.12); g.closePath(); g.fill();
  if (gr < 0) { g.strokeStyle = "rgba(200,180,110,0.7)"; g.lineWidth = lw * 0.6; g.beginPath(); for (let i = 0; i < 6; i++) { const a = i * 1.7 + st[0]; g.moveTo(x + Math.cos(a) * W2 * 0.6, y + Math.sin(a * 1.3) * H2 * 0.5); g.lineTo(x + Math.cos(a) * W2 * 0.6 + u * 0.25, y + Math.sin(a * 1.3) * H2 * 0.5 - u * 0.05); } g.stroke(); return; }   // 빈 판: 덮은 짚
  const h = u * (0.08 + 0.42 * gr / 100), col = gr < 30 ? "#a8d468" : "#6fb444";
  for (let r = 0; r < 4; r++) for (let c = 0; c < 7; c++) {
    const px = x - W2 * 0.8 + c * W2 * 0.27 + (r % 2) * W2 * 0.12, py = y - H2 * 0.6 + r * H2 * 0.4, sw = Math.sin(now / 800 + r + c) * u * 0.03;
    g.strokeStyle = col; g.lineWidth = Math.max(1, u * 0.05); g.lineCap = "round"; g.beginPath();
    for (const dx of [-0.05, 0, 0.05]) { g.moveTo(px + dx * u, py); g.lineTo(px + dx * u * 2.2 + sw, py - h); }
    g.stroke();
  }
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 6) worldLabel(ready ? `모판 · 모 ${fi["모"]}포기 다 자람` : `모판 · 모 ${Math.floor(gr)}%`, x, y - u * 1.4, u, "#f3ead8");
}

function drawTtokpan(st, x, y, u, lw, g, now) {   // 떡판 (194장): 돌에 괸 넓적한 통나무 판, 쌀밥 반죽, 떡메
  const inv = st[5] || {}, id = st[0], w = u * 1.5, h = u * 0.5, top = y - u * 0.45;
  groundShadow(g, x, y, w * 1.1, u * 0.35);
  for (const dx of [-0.95, 0.95]) inked(g, "#9a958a", lw * 0.8, (c) => c.ellipse(x + dx * w, y - u * 0.08, u * 0.3, u * 0.18, 0, 0, TAU));   // 괸 돌
  inked(g, "#8a5a30", lw, (c) => { c.moveTo(x - w, top); c.lineTo(x - w, top + u * 0.28); c.quadraticCurveTo(x, top + h + u * 0.28, x + w, top + u * 0.28); c.lineTo(x + w, top); c.closePath(); });   // 판 두께
  inked(g, "#c8935a", lw, (c) => c.ellipse(x, top, w, h, 0, 0, TAU));   // 판 윗면
  g.strokeStyle = "rgba(120,75,35,0.45)"; g.lineWidth = lw * 0.6; g.beginPath();
  for (const k of [0.35, 0.6, 0.82]) g.ellipse(x, top, w * k, h * k, 0, 0, TAU);   // 나이테
  g.stroke();
  const pounders = inv["치는중"] || 0, rice = inv["밥"] || 0;
  let squash = 0;
  if (pounders) {   // 떡메가 번갈아 오르내린다
    const sp = 620;
    for (let k = 0; k < Math.min(2, pounders); k++) {
      const t = ((now / sp + k * 0.5 + id * 0.13) % 1), up = Math.sin(t * Math.PI);   // 0→1→0
      const side = k ? 1 : -1, ang = -side * (1.25 - 1.15 * up);   // 쉬면 메 머리가 반죽 위, 들면 곧추선다
      drawMallet(g, x + side * u * 1.35, top - u * 0.1, u, lw, ang);
      if (up < 0.12) squash = Math.max(squash, 1 - up / 0.12);
    }
  }
  if (rice) {   // 쌀밥 반죽: 칠수록 매끈하게 늘어난다
    const hits = inv["메"] || 0, smooth = Math.min(1, hits / 6), rw = u * (0.55 + 0.25 * smooth) * (1 + squash * 0.15), rh = u * (0.32 - 0.08 * smooth) * (1 - squash * 0.3);
    inked(g, "#fbf8ee", lw, (c) => c.ellipse(x, top - rh * 0.4, rw, rh, 0, 0, TAU));
    if (smooth < 1) { g.fillStyle = "rgba(200,195,180,0.8)"; for (let k = 0; k < 9 * (1 - smooth); k++) { const a = k * 2.4 + id, rr = 0.6 * (k % 3) / 3; g.beginPath(); g.ellipse(x + Math.cos(a) * rw * rr, top - rh * 0.5 + Math.sin(a) * rh * rr, u * 0.05, u * 0.03, a, 0, TAU); g.fill(); } }
    g.strokeStyle = "rgba(235,235,235,0.5)"; g.lineWidth = Math.max(1, u * 0.04); g.beginPath(); const t = now / 900 + id; g.moveTo(x, top - rh); g.bezierCurveTo(x + Math.sin(t) * u * 0.2, top - u * 0.8, x - Math.sin(t * 1.2) * u * 0.2, top - u * 1.1, x, top - u * 1.4); g.stroke();   // 김
    if (squash > 0.3) { g.fillStyle = `rgba(60,40,20,${0.8 * squash})`; g.font = `bold ${Math.round(u * 0.5)}px sans-serif`; g.textAlign = "center"; g.fillText("쿵!", x, top - u * 1.6); }
  }
  if (!pounders) drawMallet(g, x + w * 0.95, y - u * 0.05, u, lw, -0.45);   // 기대 놓은 떡메
}

function drawDaljip(st, x, y, u, lw, g, now) {
  const snap = S.snaps[S.snaps.length - 1] || {}, end = (st[5] || {})["탐"] || 0, burning = end > (snap.time || 0);
  const left = burning ? Math.max(0, Math.min(1, (end - (snap.time || 0)) / ((S.balance || {})["daljip.burn"] ?? 240))) : 1;
  const H = u * (3.6 * (burning ? 0.45 + 0.55 * left : 1)), W = u * 1.5;
  groundShadow(g, x + u * 0.2, y, W * 1.25, u * 0.45);
  g.save();
  inked(g, "#8a6a3e", lw, (c) => { c.moveTo(x - W, y); c.quadraticCurveTo(x - W * 0.5, y - H * 0.55, x, y - H); c.quadraticCurveTo(x + W * 0.5, y - H * 0.55, x + W, y); c.quadraticCurveTo(x, y + u * 0.3, x - W, y); c.closePath(); });
  for (let i = 0; i < 9; i++) {   // 생솔가지 결
    const t = i / 8, bx = x - W * 0.9 + t * W * 1.8;
    g.strokeStyle = i % 2 ? "#4f7a3a" : "#c9a45a"; g.lineWidth = Math.max(1.5, u * 0.09); g.beginPath(); g.moveTo(bx, y - u * 0.05); g.quadraticCurveTo((bx + x) / 2, y - H * 0.5, x + (t - 0.5) * u * 0.2, y - H * 0.95); g.stroke();
  }
  for (const [px, py] of [[-0.75, -0.2], [0.7, -0.3], [-0.4, -0.55], [0.35, -0.6], [0, -0.35]]) blob(g, x + px * W, y + py * H, u * 0.32, u * 0.18, "#5e8c42", lw * 0.6, px);   // 솔가지 뭉치
  g.strokeStyle = "#b8935a"; g.lineWidth = Math.max(1.5, u * 0.07); g.beginPath();   // 새끼줄
  for (const k of [0.25, 0.5]) { const yy = y - H * k, ww = W * (1 - k) * 0.95; g.moveTo(x - ww, yy + u * 0.1); g.quadraticCurveTo(x, yy + u * 0.35, x + ww, yy + u * 0.1); }
  g.stroke();
  if (!burning) {   // 달 모양 한지
    inked(g, "#f6efd8", lw * 0.7, (c) => c.arc(x, y - H - u * 0.35, u * 0.32, 0, TAU));
    g.fillStyle = "rgba(240,200,90,0.6)"; g.beginPath(); g.arc(x, y - H - u * 0.35, u * 0.22, 0, TAU); g.fill();
    for (const [dx, c] of [[-0.5, "#d9534f"], [0.45, "#5b9bd5"], [-0.2, "#f2d16a"]]) { g.fillStyle = c; g.fillRect(x + dx * W * 0.6, y - H * 0.42, u * 0.1, u * 0.45); }   // 소원 쪽지
  } else {   // 불길
    const F = u * (2.2 + 1.6 * left), t = now / 120;
    for (let k = 0; k < 7; k++) {
      const fx = x + (k - 3) * W * 0.22, h = F * (0.55 + 0.45 * Math.abs(Math.sin(t * 0.7 + k * 1.9))), w2 = u * (0.45 + 0.1 * (k % 3));
      for (const [c, s2] of [["rgba(230,80,30,0.85)", 1], ["rgba(250,170,40,0.9)", 0.7], ["rgba(255,240,150,0.95)", 0.4]]) {
        g.fillStyle = c; g.beginPath(); g.moveTo(fx - w2 * s2, y - H * 0.35); g.quadraticCurveTo(fx - w2 * s2 * 0.6, y - H * 0.35 - h * s2 * 0.6, fx + Math.sin(t + k) * u * 0.2, y - H * 0.35 - h * s2 * 1.4); g.quadraticCurveTo(fx + w2 * s2 * 0.6, y - H * 0.35 - h * s2 * 0.6, fx + w2 * s2, y - H * 0.35); g.closePath(); g.fill();
      }
    }
    g.globalCompositeOperation = "lighter"; const gr = g.createRadialGradient(x, y - H * 0.6, u, x, y - H * 0.6, u * 9); gr.addColorStop(0, "rgba(255,150,60,0.35)"); gr.addColorStop(1, "rgba(255,120,40,0)"); g.fillStyle = gr; g.beginPath(); g.arc(x, y - H * 0.6, u * 9, 0, TAU); g.fill(); g.globalCompositeOperation = "source-over";
    for (let k = 0; k < 14; k++) { const p = (now / 1800 + k / 14) % 1, sx = x + Math.sin(k * 7.3 + p * 6) * u * (0.6 + p * 2.2), sy = y - H * 0.5 - p * u * 9; g.fillStyle = `rgba(255,${200 - p * 120 | 0},80,${1 - p})`; g.beginPath(); g.arc(sx, sy, u * 0.07 * (1 - p * 0.5), 0, TAU); g.fill(); }   // 불티
  }
  g.restore();
  if (S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 8) worldLabel(burning ? "달집 · 활활" : "달집", x, y - H - u * 1.0, u, "#f3ead8");
}

// 화로 (193장): 집 앞 문간에 놓인 둥근 흙 화로. 숯불이 남았으면 발갛게 달아 깜빡이고 실연기가 오른다
function drawHwaro(inv, x, y, u, lw, g, now, id) {
  const lit = (inv["숯불"] || 0) > 0, cx = x + u * 1.3, cy = y + u * 1.25, r = u * 0.42;
  groundShadow(g, cx, cy, r * 1.3, r * 0.4);
  inked(g, "#9a5a34", lw, (c) => { c.moveTo(cx - r, cy - r * 0.55); c.quadraticCurveTo(cx - r * 1.05, cy + r * 0.45, cx, cy + r * 0.5); c.quadraticCurveTo(cx + r * 1.05, cy + r * 0.45, cx + r, cy - r * 0.55); c.closePath(); });
  for (const dx of [-0.55, 0.55]) inked(g, "#7a4424", lw * 0.6, (c) => c.ellipse(cx + dx * r, cy + r * 0.5, r * 0.16, r * 0.1, 0, 0, TAU));   // 다리
  inked(g, "#6a3a1e", lw * 0.8, (c) => c.ellipse(cx, cy - r * 0.55, r, r * 0.3, 0, 0, TAU));
  if (lit) {
    const fl = 0.75 + 0.25 * Math.sin(now / 260 + id);
    for (const [dx, dy, rr] of [[-0.35, 0, 0.2], [0.1, -0.05, 0.24], [0.42, 0.02, 0.18], [-0.05, 0.06, 0.16]]) { g.fillStyle = `rgba(${230 + 25 * fl | 0},${90 + 60 * fl | 0},40,0.95)`; g.beginPath(); g.ellipse(cx + dx * r, cy - r * 0.55 + dy * r, rr * r, rr * r * 0.55, 0, 0, TAU); g.fill(); }
    g.globalCompositeOperation = "lighter"; const gr = g.createRadialGradient(cx, cy - r * 0.6, 0, cx, cy - r * 0.6, u * 1.6); gr.addColorStop(0, `rgba(255,140,60,${0.35 * fl})`); gr.addColorStop(1, "rgba(255,120,40,0)"); g.fillStyle = gr; g.beginPath(); g.arc(cx, cy - r * 0.6, u * 1.6, 0, TAU); g.fill(); g.globalCompositeOperation = "source-over";
    g.strokeStyle = "rgba(220,220,220,0.45)"; g.lineWidth = Math.max(1, u * 0.05); g.beginPath(); const t = now / 900 + id; g.moveTo(cx, cy - r * 0.7); g.bezierCurveTo(cx + Math.sin(t) * u * 0.3, cy - u * 0.8, cx - Math.sin(t * 1.3) * u * 0.3, cy - u * 1.2, cx + Math.sin(t * 0.7) * u * 0.2, cy - u * 1.6); g.stroke();
  } else { g.fillStyle = "#8a8a86"; g.beginPath(); g.ellipse(cx, cy - r * 0.55, r * 0.75, r * 0.2, 0, 0, TAU); g.fill(); }   // 식은 재
}
