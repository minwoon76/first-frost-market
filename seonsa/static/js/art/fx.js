"use strict";
// ── 효과: 홍수, 비·눈, 말풍선, 불티 ─────────────────
function drawFlood(top, vh, toX, toY, sc, now) {
  ctx.fillStyle = "rgba(70,110,140,0.75)";
  ctx.beginPath();
  const y0 = Math.floor(top) - 2, y1 = top + vh + 2;
  for (let y = y0; y <= y1; y += 2) { const x = riverX(y) - riverW(y) / 2 - S.wx.flood; y === y0 ? ctx.moveTo(toX(x), toY(y)) : ctx.lineTo(toX(x), toY(y)); }
  for (let y = y1; y >= y0; y -= 2) ctx.lineTo(toX(riverX(y) + riverW(y) / 2 + S.wx.flood), toY(y));
  ctx.fill();
  ctx.strokeStyle = "rgba(220,235,255,0.35)"; ctx.lineWidth = 2;
  for (let y = y0; y <= y1; y += 4) { const off = ((now / 300 + y) % 4); ctx.beginPath(); ctx.moveTo(toX(riverX(y) - riverW(y) / 2 - S.wx.flood + 1), toY(y + off)); ctx.lineTo(toX(riverX(y) - riverW(y) / 2 - S.wx.flood + 2.5), toY(y + off + 0.6)); ctx.stroke(); }
}
function drawWeather(dt) {
  const w = S.wx.w, snow = S.wx.season === "겨울";
  if (S.wx.season === "겨울") { ctx.fillStyle = "rgba(220,230,255,0.10)"; ctx.fillRect(0, 0, W, H); }
  else if (S.wx.season === "가을") { ctx.fillStyle = "rgba(255,140,40,0.05)"; ctx.fillRect(0, 0, W, H); }
  if (w === "cloudy" || w === "rain" || w === "storm") { ctx.fillStyle = `rgba(20,25,35,${w === "storm" ? 0.3 : w === "rain" ? 0.2 : 0.1})`; ctx.fillRect(0, 0, W, H); }
  const want = w === "storm" ? 420 : w === "rain" ? 220 : snow ? 70 : 0;   // 겨울엔 맑은 날에도 눈발이 조금 날린다
  while (S.rain.length < want) S.rain.push({ x: Math.random() * W, y: Math.random() * H, v: 0.7 + Math.random() * 0.6 });
  if (S.rain.length > want) S.rain.length = want;
  if (want) {
  ctx.strokeStyle = snow ? "rgba(255,255,255,0.8)" : "rgba(180,200,230,0.45)"; ctx.fillStyle = "rgba(255,255,255,0.85)"; ctx.lineWidth = 1;
  ctx.beginPath();
  for (const d of S.rain) {
    if (snow) { d.y += 60 * d.v * dt; d.x += Math.sin(d.y / 30) * 0.5; ctx.moveTo(d.x + 1.5, d.y); ctx.arc(d.x, d.y, 1.5, 0, TAU); }
    else { d.y += 900 * d.v * dt; d.x -= 120 * dt; ctx.moveTo(d.x, d.y); ctx.lineTo(d.x - 3, d.y + 14); }
    if (d.y > H) { d.y = -10; d.x = Math.random() * (W + 100); }
  }
  snow ? ctx.fill() : ctx.stroke();
  }
  if (S.me && S.me.jnk && S.me.jnk[0] && !snow) {   // 691장 진눈깨비: 빗줄기 사이로 허연 눈송이가 비스듬히, 땅에 닿으면 질척하게 녹는다
    if (!S.sleet) S.sleet = Array.from({ length: 110 }, () => ({ x: Math.random() * W, y: Math.random() * H, v: 0.6 + Math.random() * 0.7, r: 2.2 + Math.random() * 2.2 }));
    ctx.fillStyle = "rgba(248,250,255,0.92)"; ctx.strokeStyle = "rgba(90,110,140,0.45)"; ctx.lineWidth = 0.8; ctx.beginPath();
    for (const d of S.sleet) { d.y += 260 * d.v * dt; d.x -= 70 * dt + Math.sin(d.y / 40) * 0.4; ctx.moveTo(d.x + d.r, d.y); ctx.ellipse(d.x, d.y, d.r, d.r * 0.8, 0, 0, TAU); if (d.y > H) { d.y = -10; d.x = Math.random() * (W + 100); } }
    ctx.fill(); ctx.stroke();
    ctx.fillStyle = "rgba(190,200,220,0.14)"; ctx.fillRect(0, 0, W, H);
  } else if (S.sleet) S.sleet = null;
  if (S.me && S.me.jnk && S.me.jnk[1] > 0.15) { const a = Math.min(0.45, 0.1 + S.me.jnk[1] * 0.35); const g2 = ctx.createRadialGradient(W / 2, H / 2, Math.min(W, H) * 0.35, W / 2, H / 2, Math.max(W, H) * 0.7); g2.addColorStop(0, "rgba(120,150,190,0)"); g2.addColorStop(1, `rgba(120,150,190,${a})`); ctx.fillStyle = g2; ctx.fillRect(0, 0, W, H); }   // 젖은 옷: 화면 가장자리가 시리게 푸르다
  if (S.wx.typhoon === 2) {   // 태풍: 비가 거의 옆으로 날리고, 찢긴 잎사귀가 소용돌이치며 지나간다
    ctx.strokeStyle = "rgba(190,210,235,0.35)"; ctx.lineWidth = 1.2; ctx.beginPath();
    for (const d of S.rain) { d.x -= 700 * dt; if (d.x < -20) d.x = W + 20; ctx.moveTo(d.x, d.y); ctx.lineTo(d.x + 26, d.y + 6); }
    ctx.stroke();
    if (!S.leaves) S.leaves = Array.from({ length: 40 }, () => ({ x: Math.random() * W, y: Math.random() * H, v: 0.6 + Math.random(), a: Math.random() * TAU }));
    for (const d of S.leaves) {
      d.x -= 520 * d.v * dt; d.y += Math.sin(d.a + d.x / 80) * 90 * dt; d.a += 6 * dt; if (d.x < -10) { d.x = W + 10; d.y = Math.random() * H; }
      ctx.save(); ctx.translate(d.x, d.y); ctx.rotate(d.a); ctx.fillStyle = d.v > 1.2 ? "#7c9a3c" : "#a8913a"; ctx.beginPath(); ctx.ellipse(0, 0, 6, 2.6, 0, 0, TAU); ctx.fill(); ctx.restore();
    }
  } else if (S.leaves) S.leaves = null;
  if (S.wx.heat) {   // 불볕더위: 누런 햇살 기운, 한낮엔 아지랑이가 바닥에서 일렁인다
    const hot = S.wx.heat === 2;
    ctx.fillStyle = hot ? "rgba(255,170,60,0.2)" : "rgba(255,200,120,0.08)"; ctx.fillRect(0, 0, W, H);
    if (hot) { const gl = ctx.createRadialGradient(W * 0.8, -H * 0.1, 0, W * 0.8, -H * 0.1, Math.max(W, H) * 0.9); gl.addColorStop(0, "rgba(255,250,210,0.45)"); gl.addColorStop(1, "rgba(255,230,160,0)"); ctx.fillStyle = gl; ctx.fillRect(0, 0, W, H); }   // 내리쬐는 햇살
    if (hot) {
      const tt = performance.now() / 1000;
      ctx.strokeStyle = "rgba(255,245,220,0.22)"; ctx.lineWidth = 2; ctx.lineCap = "round";
      for (let i = 0; i < 22; i++) {
        const x0 = ((i * 97.3) % 1) * W + ((i * 211) % W), y0 = H - ((tt * 40 + i * 53) % (H * 0.9));
        ctx.beginPath(); for (let k = 0; k <= 6; k++) { const yy = y0 - k * 8, xx = x0 % W + Math.sin(tt * 3 + i + k * 0.9) * 5; k ? ctx.lineTo(xx, yy) : ctx.moveTo(xx, yy); } ctx.stroke();
      }
    }
  }
  if (S.wx.ggot) {   // 꽃샘추위 (165장): 시린 푸른 기운, 찬바람에 분홍 꽃잎이 비스듬히 휘날리고, 가장자리에 서리가 낀다
    ctx.fillStyle = "rgba(170,200,240,0.13)"; ctx.fillRect(0, 0, W, H);
    const fr = ctx.createRadialGradient(W / 2, H / 2, Math.min(W, H) * 0.35, W / 2, H / 2, Math.max(W, H) * 0.75);
    fr.addColorStop(0, "rgba(235,245,255,0)"); fr.addColorStop(1, "rgba(235,245,255,0.42)"); ctx.fillStyle = fr; ctx.fillRect(0, 0, W, H);
    if (!S.petals) S.petals = Array.from({ length: 46 }, () => ({ x: Math.random() * W, y: Math.random() * H, v: 0.6 + Math.random() * 0.9, a: Math.random() * TAU, s: 6 + Math.random() * 5 }));
    for (const d of S.petals) {
      d.x -= 260 * d.v * dt; d.y += (40 + Math.sin(d.a * 1.3) * 60) * dt; d.a += 5 * d.v * dt;
      if (d.x < -10 || d.y > H + 10) { d.x = W + 10 + Math.random() * 80; d.y = Math.random() * H * 0.9 - 20; }
      ctx.save(); ctx.translate(d.x, d.y); ctx.rotate(d.a); ctx.scale(1, 0.4 + 0.6 * Math.abs(Math.sin(d.a)));
      ctx.fillStyle = d.v > 1.1 ? "#f7c6d6" : "#f2a9c2"; ctx.beginPath(); ctx.moveTo(0, -d.s); ctx.quadraticCurveTo(d.s, 0, 0, d.s); ctx.quadraticCurveTo(-d.s * 0.6, 0, 0, -d.s); ctx.fill();
      ctx.restore();
    }
    ctx.strokeStyle = "rgba(255,255,255,0.35)"; ctx.lineWidth = 1.4; ctx.lineCap = "round"; ctx.beginPath();   // 찬바람 줄기
    const tt = performance.now() / 1000;
    for (let i = 0; i < 9; i++) { const y = ((i * 131 + tt * 30) % H), x = W - ((tt * 420 + i * 377) % (W + 300)); ctx.moveTo(x, y); ctx.quadraticCurveTo(x + 60, y - 8, x + 140, y + 2); }
    ctx.stroke();
  } else if (S.petals) S.petals = null;
  if (S.wx.typhoon === 1) { ctx.fillStyle = "rgba(190,70,40,0.08)"; ctx.fillRect(0, 0, W, H); }   // 징조: 하늘이 붉다
  if (S.wx.fog) {   // 안개: 뽀얀 젖빛이 화면을 덮고, 내 곁 몇 걸음만 트인다. 안개 덩이가 천천히 흘러간다
    const gr = ctx.createRadialGradient(W / 2, H / 2, Math.min(W, H) * 0.12, W / 2, H / 2, Math.min(W, H) * 0.48);
    gr.addColorStop(0, "rgba(232,236,236,0.12)"); gr.addColorStop(1, "rgba(226,231,232,0.86)"); ctx.fillStyle = gr; ctx.fillRect(0, 0, W, H);
    if (!S.fogPuffs) S.fogPuffs = Array.from({ length: 18 }, () => ({ x: Math.random() * W, y: Math.random() * H, r: 90 + Math.random() * 160, v: 6 + Math.random() * 14, a: 0.12 + Math.random() * 0.14 }));
    for (const f of S.fogPuffs) {
      f.x += f.v * dt; if (f.x - f.r > W) { f.x = -f.r; f.y = Math.random() * H; }
      const g2 = ctx.createRadialGradient(f.x, f.y, 0, f.x, f.y, f.r); g2.addColorStop(0, `rgba(245,247,247,${f.a})`); g2.addColorStop(1, "rgba(245,247,247,0)");
      ctx.fillStyle = g2; ctx.beginPath(); ctx.arc(f.x, f.y, f.r, 0, TAU); ctx.fill();
    }
  } else if (S.fogPuffs) S.fogPuffs = null;
  if (S.wx.dust) {   // 황사: 화면 전체에 누런 흙안개, 가장자리는 더 짙고, 먼지 알갱이가 옆으로 흐른다
    ctx.fillStyle = "rgba(205,160,80,0.42)"; ctx.fillRect(0, 0, W, H);
    const gr = ctx.createRadialGradient(W / 2, H / 2, Math.min(W, H) * 0.25, W / 2, H / 2, Math.max(W, H) * 0.7);
    gr.addColorStop(0, "rgba(190,150,80,0)"); gr.addColorStop(1, "rgba(165,115,50,0.7)"); ctx.fillStyle = gr; ctx.fillRect(0, 0, W, H);
    if (!S.dust) S.dust = Array.from({ length: 160 }, () => ({ x: Math.random() * W, y: Math.random() * H, v: 0.5 + Math.random(), r: 0.8 + Math.random() * 1.6 }));
    ctx.fillStyle = "rgba(120,90,45,0.45)";
    for (const d of S.dust) { d.x += 160 * d.v * dt; d.y += Math.sin((d.x + d.y) / 60) * 12 * dt; if (d.x > W + 5) { d.x = -5; d.y = Math.random() * H; } ctx.beginPath(); ctx.arc(d.x, d.y, d.r, 0, TAU); ctx.fill(); }
  } else if (S.dust) S.dust = null;
  if (S.wx.hail) {   // 우박: 하얀 얼음 알갱이가 비보다 굵게 떨어지고, 땅에 닿으면 튀어 오른다
    if (!S.hail) S.hail = [];
    while (S.hail.length < 140) S.hail.push({ x: Math.random() * W, y: Math.random() * H, v: 0.8 + Math.random() * 0.5, b: 0, r: 1.8 + Math.random() * 1.6 });
    ctx.fillStyle = "rgba(250,252,255,0.95)"; ctx.strokeStyle = "rgba(120,140,170,0.7)"; ctx.lineWidth = 1;
    for (const d of S.hail) {
      if (d.b > 0) { d.b -= dt; d.y -= 60 * dt; d.x += 30 * dt; if (d.b <= 0) { d.y = -10; d.x = Math.random() * (W + 100); } }
      else { d.y += 700 * d.v * dt; d.x -= 90 * dt; if (d.y > H * (0.35 + 0.65 * ((d.x * 7) % 1 + 1) % 1)) d.b = 0.12; }
      ctx.beginPath(); ctx.arc(d.x, d.y, d.r, 0, TAU); ctx.fill(); ctx.stroke();
    }
  } else if (S.hail) S.hail = null;
}
function drawBubble(text, x, y, sc) {
  const g = ctx;
  g.font = `${clamp(sc * 0.55, 13, 16)}px ${THEME.font}`;
  const t = text.length > 34 ? text.slice(0, 33) + "…" : text;
  const w = g.measureText(t).width + 18, h = clamp(sc * 0.95, 24, 28);
  const tx = x; x = clamp(x, w / 2 + 8, W - w / 2 - 8);   // 화면 밖으로 잘리지 않게 (꼬리는 말하는 사람 쪽)
  g.fillStyle = "#fffaf0"; g.strokeStyle = THEME.ink; g.lineWidth = 2; g.lineJoin = "round";
  g.beginPath(); rrect(g, x - w / 2, y - h, w, h, h / 2);
  const kx = clamp(tx, x - w / 2 + 12, x + w / 2 - 12);
  g.moveTo(kx - 6, y - 1); g.lineTo(kx - 2, y + 7); g.lineTo(kx + 6, y - 1);
  g.fill(); g.stroke();
  g.fillStyle = "#fffaf0"; g.fillRect(kx - 5, y - 3, 10, 3);
  g.fillStyle = THEME.ink; g.textAlign = "center"; g.textBaseline = "middle"; g.fillText(t, x, y - h / 2 + 1); g.textBaseline = "alphabetic";
}

function sparks(x, y, n) { for (let i = 0; i < n; i++) S.particles.push({ x, y, vx: (Math.random() - 0.5) * 4, vy: (Math.random() - 0.5) * 4, life: 0.5, max: 0.5, spark: true }); }
function drawParticles(toX, toY, sc, dt) {
  for (const p of S.particles) {
    p.life -= dt; p.x += p.vx * dt; p.y += p.vy * dt;
    const a = clamp(p.life / p.max, 0, 1);
    if (p.text) { ctx.fillStyle = `rgba(255,230,160,${a})`; ctx.font = `${clamp(sc * 0.6, 13, 18)}px ${THEME.fontBold}`; ctx.textAlign = "center"; ctx.fillText(p.text, toX(p.x), toY(p.y)); }
    else { ctx.fillStyle = `rgba(255,${150 + a * 80 | 0},60,${a})`; ctx.beginPath(); ctx.arc(toX(p.x), toY(p.y), 1 + a * 1.6, 0, TAU); ctx.fill(); }
  }
  S.particles = S.particles.filter((p) => p.life > 0);
  if (S.particles.length > 400) S.particles.splice(0, S.particles.length - 400);
}
