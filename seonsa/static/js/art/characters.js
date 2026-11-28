"use strict";
// ── 사람 (카툰, 서 있는 3/4 시점) ─────────────────────
// p = [id, x, y, 바라보는 각도, flags, 이름, 옷 색, 하는 일]
// flags: 1 달림, 2 쓰러짐, 4 횃불, 8 손전등, 16 일하는 중, 32 떨림, 64 다침

function facingDir(f) {
  const dx = Math.cos(f), dy = Math.sin(f);
  if (Math.abs(dy) > Math.abs(dx) * 0.9) return { d: dy > 0 ? "front" : "back", flip: dx < 0 };
  return { d: "side", flip: dx < 0 };
}

function drawPerson(p, x, y, sc, now, isMe, moving) {
  const [id, , , face, flags, , color, act, mood0, gear0] = p;
  const gear = gear0 || [], load = typeof gear[gear.length - 1] === "number" ? gear[gear.length - 1] : 0, has = (it) => gear.includes(it);
  const mood = mood0 || (flags & 64 ? "hurt" : flags & 32 ? "cold" : "calm");
  if (!artCtx && !onScreen(x, y)) return;
  const look = lookFor(color);
  const sleeping = act === "sleep";
  const downed = flags & 2 || sleeping;
  const lw = lineW(sc);
  const u = sc;
  const g = artCtx || ctx;
  THEME.paper.k = THEME.paper.personShade || 2.2; // 몸·얼굴 그늘을 넓게: 손그림 나무·집처럼 한 겹 그늘이 또렷하게
  g.save();
  g.translate(x + (flags & 32 ? (Math.random() - 0.5) * sc * 0.06 : 0), y);
  g.scale(THEME.personScale, THEME.personScale);
  // 살금살금: 몸을 낮추고 앞으로 살짝 숙인다
  if (isMe && moving && !downed && S.input && !S.input.run && Math.hypot(S.input.x, S.input.y) <= 0.5) { g.transform(1.06, 0, -(S.input.x || 0) * 0.15, 0.82, 0, 0); }
  if (downed) {
    if (sleeping) { // 마른풀 깔개
      inked(g, THEME.dryGrass, lineW(sc) * 0.7, (c) => c.ellipse(-u * 0.6, u * 0.02, u * 1.05, u * 0.42, 0, 0, TAU));
      g.strokeStyle = "rgba(120,90,40,0.6)"; g.lineWidth = Math.max(1, u * 0.04);
      g.beginPath(); for (let k = -4; k <= 4; k++) { g.moveTo(-u * 0.6 + k * u * 0.2, -u * 0.2); g.lineTo(-u * 0.6 + k * u * 0.2 + u * 0.12, u * 0.22); } g.stroke();
    } else { g.fillStyle = "rgba(150,24,24,0.45)"; g.beginPath(); g.ellipse(-u * 0.6, u * 0.05, u * 1.0, u * 0.45, 0, 0, TAU); g.fill(); }
    groundShadow(g, -u * 0.6, 0, u * 0.95, u * 0.3);
    g.translate(u * 0.25, -u * 0.18); g.rotate(-Math.PI / 2);
  } else {
    groundShadow(g, 0, 0, u * 0.42, u * 0.16);
  }
  const { d, flip } = facingDir(face);
  if (flip && d === "side") g.scale(-1, 1);
  const running = flags & 1;
  const ph = moving && !downed ? now / (running ? 75 : 120) + id : 0;
  const step = moving && !downed ? Math.sin(ph) : 0;
  const bob = moving && !downed ? -Math.abs(Math.sin(ph)) * u * 0.06 : Math.sin(now / 600 + id) * u * 0.012;
  const working = (flags & 16 || act) && act !== "swing" && !sleeping;
  const workBob = working ? Math.sin(now / 90) * u * 0.08 : 0;
  if (running && moving && d === "side") g.rotate(0.12);

  const skin = THEME.skin[id % THEME.skin.length], hair = THEME.hair[(id * 7) % THEME.hair.length];
  const shirt = look.shirt, shirtD = shade(shirt, -0.25);
  const headY = -1.42 * u + bob, headR = 0.37 * u;
  const bodyTop = -1.08 * u + bob, bodyBot = -0.28 * u + bob;

  // 등 뒤 물건 (앞·옆에서 볼 때는 몸 뒤에 먼저 그린다)
  const backGear = () => drawBackGear(g, u, lw, d, has, load, bodyTop, bodyBot, step, now);
  if (has("수레") && !downed) drawCart(g, u, lw, d, step);
  if (d !== "back") backGear();
  // 다리
  const leg = (lx, lift, swing) => inked(g, THEME.pants, lw, (c) => rrect(c, lx - u * 0.11 + swing, -u * 0.38 - lift, u * 0.22, u * 0.38 + lift * 0.2, u * 0.08));
  if (d === "side") { leg(0, 0, step * u * 0.14); leg(0, 0, -step * u * 0.14); }
  else { leg(-u * 0.14, Math.max(0, step) * u * 0.08, 0); leg(u * 0.14, Math.max(0, -step) * u * 0.08, 0); }

  // 팔 (뒤쪽)
  const arm = (ax, ay, sw, col) => inked(g, col, lw, (c) => c.ellipse(ax, ay + sw, u * 0.12, u * 0.25, 0, 0, TAU));
  const armSwing = step * u * 0.08;
  if (d === "side") arm(-u * 0.02, bodyTop + u * 0.36, -armSwing, shirtD);
  if (d === "back" && flags & 4) drawTorch(g, u * 0.36, bodyTop + u * 0.5, u, now, lw);

  // 몸통
  inked(g, shirt, lw, (c) => {
    const w = d === "side" ? 0.27 : 0.33;
    c.moveTo(-u * w, bodyBot); c.lineTo(-u * (w - 0.04), bodyTop + u * 0.12);
    c.quadraticCurveTo(0, bodyTop - u * 0.08, u * (w - 0.04), bodyTop + u * 0.12);
    c.lineTo(u * w, bodyBot); c.quadraticCurveTo(0, bodyBot + u * 0.08, -u * w, bodyBot);
  });
  // 옷 무늬
  if (d === "front") {
    if (look.acc === "tie") {
      g.fillStyle = look.trim; g.beginPath(); g.moveTo(-u * 0.12, bodyTop + u * 0.06); g.lineTo(0, bodyTop + u * 0.3); g.lineTo(u * 0.12, bodyTop + u * 0.06); g.fill();
      inked(g, "#c8443a", lw * 0.6, (c) => { c.moveTo(0, bodyTop + u * 0.12); c.lineTo(u * 0.06, bodyTop + u * 0.42); c.lineTo(0, bodyTop + u * 0.52); c.lineTo(-u * 0.06, bodyTop + u * 0.42); c.closePath(); });
    } else if (look.acc === "toque") {
      inked(g, "#ffffff", lw * 0.6, (c) => rrect(c, -u * 0.22, bodyTop + u * 0.22, u * 0.44, u * 0.52, u * 0.06));
    } else if (look.acc === "cap") {
      g.fillStyle = "#e0484a"; g.fillRect(-u * 0.04, bodyTop + u * 0.18, u * 0.08, u * 0.22); g.fillRect(-u * 0.11, bodyTop + u * 0.25, u * 0.22, u * 0.08);
    } else if (look.acc === "glasses") {
      g.strokeStyle = look.trim; g.lineWidth = lw * 0.8; g.beginPath(); g.moveTo(-u * 0.08, bodyTop + u * 0.08); g.lineTo(-u * 0.06, bodyTop + u * 0.36); g.moveTo(u * 0.08, bodyTop + u * 0.08); g.lineTo(u * 0.06, bodyTop + u * 0.36); g.stroke();
    }
  }
  if (look.acc === "stripes") {
    g.strokeStyle = look.trim; g.lineWidth = Math.max(1.5, u * 0.07);
    g.beginPath();
    if (d === "side") { g.moveTo(-u * 0.02, bodyTop + u * 0.1); g.lineTo(-u * 0.02, bodyBot - u * 0.02); }
    else { g.moveTo(-u * 0.26, bodyTop + u * 0.16); g.lineTo(-u * 0.29, bodyBot - u * 0.03); g.moveTo(u * 0.26, bodyTop + u * 0.16); g.lineTo(u * 0.29, bodyBot - u * 0.03); }
    g.stroke();
  }
  drawBodyGear(g, u, lw, d, has, look, bodyTop, bodyBot, now, flags);
  if (d === "back") backGear();
  if (look.acc === "glasses" && d !== "front") { // 후드
    inked(g, shade(shirt, 0.12), lw, (c) => c.ellipse(d === "side" ? -u * 0.22 : 0, bodyTop + u * 0.04, u * 0.24, u * 0.13, 0, 0, TAU));
  }

  // 팔 (앞쪽)
  if (d === "side") arm(u * 0.04, bodyTop + u * 0.36 + workBob, armSwing, shirt);
  else { arm(-u * 0.38, bodyTop + u * 0.34, armSwing, shirt); arm(u * 0.38, bodyTop + u * 0.34 + workBob, -armSwing, shirt); }
  // 손
  const hx = d === "side" ? u * 0.08 : u * 0.38, hy = bodyTop + u * 0.6 + (d === "side" ? armSwing : -armSwing) + workBob;
  blob(g, hx, hy, u * 0.09, u * 0.09, skin, lw * 0.7);
  if (d !== "back" && flags & 4) drawTorch(g, hx, hy, u, now, lw);
  if (flags & 8) { inked(g, "#20262c", lw * 0.6, (c) => rrect(c, hx - u * 0.07, hy - u * 0.2, u * 0.14, u * 0.22, u * 0.03)); g.fillStyle = "#dff2ff"; g.fillRect(hx - u * 0.04, hy - u * 0.17, u * 0.08, u * 0.12); }

  // 머리
  if (d === "back") {
    blob(g, 0, headY, headR, headR * 0.96, hair, lw);
    g.fillStyle = shade(hair, 0.15); g.beginPath(); g.ellipse(-headR * 0.3, headY - headR * 0.4, headR * 0.35, headR * 0.18, -0.4, 0, TAU); g.fill();
  } else {
    blob(g, d === "side" ? u * 0.04 : 0, headY, headR, headR * 0.96, skin, lw);
    // 머리카락
    g.fillStyle = hair; g.strokeStyle = THEME.ink; g.lineWidth = lw;
    g.beginPath();
    if (d === "side") { g.ellipse(-u * 0.04, headY - headR * 0.2, headR * 0.98, headR * 0.82, 0, Math.PI * 0.95, Math.PI * 2.08); g.lineTo(-headR * 0.2, headY + headR * 0.2); }
    else { const style = id % 3; g.ellipse(0, headY - headR * 0.18, headR * 1.02, headR * 0.86, 0, Math.PI * 1.0, Math.PI * 2.0); if (style === 1) { g.lineTo(headR * 0.95, headY + headR * 0.45); g.lineTo(headR * 0.7, headY); g.lineTo(-headR * 0.7, headY); g.lineTo(-headR * 0.95, headY + headR * 0.45); } else g.quadraticCurveTo(0, headY + headR * (style ? 0.1 : -0.1), -headR * 1.02, headY - headR * 0.18); }
    g.closePath(); g.fill(); g.stroke();
    // 얼굴
    const fx = d === "side" ? headR * 0.45 : 0, eyeY = headY + headR * 0.15;
    drawFace(g, downed ? (sleeping ? "sleep" : "down") : mood, d, fx, eyeY, headR, u, lw, now, id);
    if (look.acc === "glasses") {
      g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.7; g.beginPath();
      if (d === "side") g.arc(fx + u * 0.04, eyeY, u * 0.1, 0, TAU);
      else { g.arc(-u * 0.13, eyeY, u * 0.1, 0, TAU); g.moveTo(u * 0.23, eyeY); g.arc(u * 0.13, eyeY, u * 0.1, 0, TAU); g.moveTo(-u * 0.03, eyeY); g.lineTo(u * 0.03, eyeY); }
      g.stroke();
    }
  }
  // 모자
  if (look.acc === "toque") {
    inked(g, "#ffffff", lw, (c) => { c.moveTo(-headR * 0.6, headY - headR * 0.6); c.lineTo(-headR * 0.55, headY - headR * 1.25); c.arc(-headR * 0.3, headY - headR * 1.4, headR * 0.35, Math.PI, Math.PI * 1.9); c.arc(headR * 0.25, headY - headR * 1.45, headR * 0.38, Math.PI * 1.1, Math.PI * 2.05); c.lineTo(headR * 0.6, headY - headR * 0.6); c.closePath(); });
  } else if (look.acc === "cap") {
    inked(g, "#ffffff", lw, (c) => { c.moveTo(-headR * 0.7, headY - headR * 0.55); c.lineTo(-headR * 0.5, headY - headR * 1.05); c.lineTo(headR * 0.5, headY - headR * 1.05); c.lineTo(headR * 0.7, headY - headR * 0.55); c.closePath(); });
    if (d !== "back") { g.fillStyle = "#e0484a"; g.fillRect(-u * 0.03, headY - headR * 0.98, u * 0.06, headR * 0.36); g.fillRect(-u * 0.09, headY - headR * 0.85, u * 0.18, u * 0.05); }
  }
  // 휘두르기
  if (act === "swing") {
    g.strokeStyle = "rgba(255,250,230,0.85)"; g.lineWidth = u * 0.12; g.lineCap = "round";
    const k = (now / 800) % 1;
    g.beginPath(); g.arc(u * 0.1, bodyTop + u * 0.4, u * 1.1, -1.4 + k * 0.8, -0.2 + k * 0.8); g.stroke();
  }
  g.restore();
  THEME.paper.k = 1;
  // 내 캐릭터 표시: 발밑 고리
  if (isMe && !downed) {
    g.strokeStyle = "rgba(255,214,120,0.9)"; g.lineWidth = Math.max(1.5, sc * 0.07);
    g.beginPath(); g.ellipse(x, y, sc * 0.62, sc * 0.24, 0, 0, TAU); g.stroke();
  }
  // 일하는 중 표시
  if (working && !isMe) {
    g.fillStyle = "rgba(255,255,255,0.9)"; g.font = `${sc * 0.6}px ${THEME.fontBold}`; g.textAlign = "center";
    g.fillText("…", x, y - headTop(sc) - sc * 0.1);
  }
  // 급한 상태 말풍선: 머리 오른쪽 위에 작은 손그림 (평온·기쁨일 땐 없음)
  if (!artCtx && !downed && MOOD_BUBBLE[mood]) drawMoodBubble(g, mood, x + sc * 0.55, y - headTop(sc) + sc * 0.1, sc, now, id);
}

const MOOD_BUBBLE = { hurt: 1, scared: 1, cold: 1, hungry: 1, tired: 1 };
function drawMoodBubble(g, mood, x, y, sc, now, id) {
  const r = clamp(sc * 0.3, 7, 13), lw = Math.max(1.2, r * 0.13), bob = Math.sin(now / 400 + id) * r * 0.12;
  y += bob;
  g.save(); g.globalAlpha = 0.92;
  inked(g, "#fbf3df", lw, (c) => { c.ellipse(x, y, r, r * 0.9, 0, 0, TAU); c.moveTo(x - r * 0.55, y + r * 0.62); c.lineTo(x - r * 0.95, y + r * 1.15); c.lineTo(x - r * 0.15, y + r * 0.85); });
  g.strokeStyle = THEME.ink; g.fillStyle = THEME.ink; g.lineWidth = lw; g.lineCap = "round"; g.beginPath();
  const k = r * 0.5;
  if (mood === "cold") { for (let i = 0; i < 3; i++) { const a = i * Math.PI / 3; g.moveTo(x - Math.cos(a) * k, y - Math.sin(a) * k); g.lineTo(x + Math.cos(a) * k, y + Math.sin(a) * k); } g.strokeStyle = "#4a8fd8"; g.stroke(); }
  else if (mood === "hungry") { g.fillStyle = "#c98b4a"; g.beginPath(); g.ellipse(x - k * 0.15, y - k * 0.1, k * 0.7, k * 0.55, -0.5, 0, TAU); g.fill(); g.stroke(); g.beginPath(); g.moveTo(x + k * 0.35, y + k * 0.3); g.lineTo(x + k * 0.85, y + k * 0.8); g.lineWidth = lw * 1.6; g.strokeStyle = "#f4ead2"; g.stroke(); }
  else if (mood === "scared") { g.fillStyle = "#d8432f"; g.beginPath(); g.moveTo(x - k * 0.18, y - k * 0.95); g.lineTo(x + k * 0.18, y - k * 0.95); g.lineTo(x + k * 0.08, y + k * 0.3); g.lineTo(x - k * 0.08, y + k * 0.3); g.closePath(); g.fill(); g.beginPath(); g.arc(x, y + k * 0.7, k * 0.17, 0, TAU); g.fill(); }
  else if (mood === "hurt") { g.fillStyle = "#e05050"; g.beginPath(); g.moveTo(x, y + k * 0.85); g.bezierCurveTo(x - k * 1.1, y - k * 0.1, x - k * 0.5, y - k * 1.0, x, y - k * 0.35); g.bezierCurveTo(x + k * 0.5, y - k * 1.0, x + k * 1.1, y - k * 0.1, x, y + k * 0.85); g.fill(); g.strokeStyle = "#fbf3df"; g.lineWidth = lw * 1.2; g.beginPath(); g.moveTo(x - k * 0.1, y - k * 0.4); g.lineTo(x + k * 0.15, y); g.lineTo(x - k * 0.05, y + k * 0.15); g.lineTo(x + k * 0.1, y + k * 0.55); g.stroke(); }
  else if (mood === "tired") { g.font = `bold ${r * 0.95}px ${THEME.fontBold}`; g.textAlign = "center"; g.textBaseline = "middle"; g.fillStyle = "#6a5a9a"; g.fillText("z", x - k * 0.35, y + k * 0.25); g.font = `bold ${r * 0.7}px ${THEME.fontBold}`; g.fillText("z", x + k * 0.45, y - k * 0.4); }
  g.restore();
}

// ── 입은 것·든 것이 몸에 보인다 (items.json 의 wear) ──
function drawCart(g, u, lw, d, step) {
  const cx = d === "side" ? -u * 1.15 : u * 0.75, cy = d === "front" ? -u * 0.15 : 0;
  g.strokeStyle = THEME.ink; g.lineWidth = lw * 1.6; g.beginPath(); g.moveTo(cx + (d === "side" ? u * 0.5 : -u * 0.3), cy - u * 0.45); g.lineTo(d === "side" ? -u * 0.1 : u * 0.3, -u * 0.6); g.stroke();
  g.strokeStyle = "#a57a4a"; g.lineWidth = lw * 0.9; g.stroke();
  inked(g, "#a57a4a", lw, (c) => rrect(c, cx - u * 0.5, cy - u * 0.75, u * 1.0, u * 0.45, u * 0.06));
  g.strokeStyle = "rgba(60,36,16,0.6)"; g.lineWidth = lw * 0.5; g.beginPath(); g.moveTo(cx - u * 0.45, cy - u * 0.55); g.lineTo(cx + u * 0.45, cy - u * 0.55); g.stroke();
  const rot = step * 2;
  for (const wx of [-0.3, 0.3]) { blob(g, cx + wx * u, cy - u * 0.18, u * 0.2, u * 0.2, "#c9a368", lw); g.save(); g.translate(cx + wx * u, cy - u * 0.18); g.rotate(rot); g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.5; g.beginPath(); g.moveTo(-u * 0.14, 0); g.lineTo(u * 0.14, 0); g.moveTo(0, -u * 0.14); g.lineTo(0, u * 0.14); g.stroke(); g.restore(); }
}
function drawBackGear(g, u, lw, d, has, load, bodyTop, bodyBot, step, now) {
  const sx = d === "side" ? -u * 0.22 : 0, back = d === "back";
  // 창·활: 등에 비스듬히
  if (has("돌창")) {
    g.save(); g.translate(sx, bodyTop + u * 0.35); g.rotate(back ? 0.55 : -0.55);
    g.strokeStyle = THEME.ink; g.lineWidth = u * 0.07 + lw * 2; g.lineCap = "round"; g.beginPath(); g.moveTo(0, u * 0.55); g.lineTo(0, -u * 0.85); g.stroke();
    g.strokeStyle = THEME.trunk; g.lineWidth = u * 0.07; g.stroke();
    inked(g, "#8d939c", lw * 0.8, (c) => { c.moveTo(-u * 0.08, -u * 0.82); c.lineTo(0, -u * 1.12); c.lineTo(u * 0.08, -u * 0.82); c.closePath(); });
    g.restore();
  }
  if (has("활")) {
    g.save(); g.translate(sx + (back ? -u * 0.05 : u * 0.05), bodyTop + u * 0.35); g.rotate(back ? -0.5 : 0.5);
    g.strokeStyle = THEME.ink; g.lineWidth = u * 0.06 + lw * 2; g.lineCap = "round"; g.beginPath(); g.arc(-u * 0.25, 0, u * 0.55, -1.0, 1.0); g.stroke();
    g.strokeStyle = "#9a6a3e"; g.lineWidth = u * 0.06; g.stroke();
    g.strokeStyle = "#efe6d2"; g.lineWidth = Math.max(1, lw * 0.4); g.beginPath(); g.moveTo(-u * 0.25 + Math.cos(-1) * u * 0.55, Math.sin(-1) * u * 0.55); g.lineTo(-u * 0.25 + Math.cos(1) * u * 0.55, Math.sin(1) * u * 0.55); g.stroke();
    g.restore();
  }
  // 호랑이 가죽 망토
  if (has("호랑이 가죽")) {
    const sw = Math.sin(now / 300) * u * 0.04 + step * u * 0.05;
    inked(g, "#e0913a", lw, (c) => { c.moveTo(-u * 0.36, bodyTop + u * 0.05); c.quadraticCurveTo(0, bodyTop - u * 0.05, u * 0.36, bodyTop + u * 0.05); c.lineTo(u * 0.45 + sw, bodyBot + u * 0.12); c.quadraticCurveTo(0, bodyBot + u * 0.22, -u * 0.45 + sw, bodyBot + u * 0.12); c.closePath(); });
    g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.9; g.beginPath();
    for (let i = 0; i < 4; i++) { const yy = bodyTop + u * (0.2 + i * 0.17); g.moveTo(-u * 0.3, yy); g.quadraticCurveTo(-u * 0.18, yy + u * 0.05, -u * 0.08, yy - u * 0.02); g.moveTo(u * 0.3, yy + u * 0.03); g.quadraticCurveTo(u * 0.18, yy + u * 0.08, u * 0.08, yy); }
    g.stroke();
  }
  // 짐 보따리: 많이 들수록 커진다
  if (load > 0) {
    const r = u * (0.13 + load * 0.06), by = bodyTop + u * 0.28 - load * u * 0.05;
    const bx = d === "side" ? -u * 0.3 - r * 0.6 : back ? 0 : u * 0.05;
    if (back || d === "side" || load >= 2) {
      inked(g, "#b08850", lw, (c) => c.ellipse(bx, by, r * 1.05, r, 0, 0, TAU));
      g.strokeStyle = "#6a4a24"; g.lineWidth = lw * 0.9; g.beginPath(); g.moveTo(bx - r * 0.3, by - r * 0.95); g.lineTo(bx, by - r * 1.25); g.lineTo(bx + r * 0.3, by - r * 0.95); g.stroke();
      g.strokeStyle = "rgba(90,60,30,0.5)"; g.lineWidth = lw * 0.5; g.beginPath(); g.moveTo(bx - r * 0.6, by + r * 0.2); g.quadraticCurveTo(bx, by + r * 0.5, bx + r * 0.6, by + r * 0.2); g.stroke();
    }
  }
}
function drawBodyGear(g, u, lw, d, has, look, bodyTop, bodyBot, now, flags) {
  const w = d === "side" ? 0.27 : 0.33;
  if (has("가죽옷")) { // 가죽 조끼: 바느질 자국과 술
    inked(g, "#a5743f", lw, (c) => {
      if (d === "front") { c.moveTo(-u * w, bodyBot); c.lineTo(-u * (w - 0.04), bodyTop + u * 0.12); c.quadraticCurveTo(-u * 0.15, bodyTop, -u * 0.07, bodyTop + u * 0.06); c.lineTo(-u * 0.05, bodyBot + u * 0.04); c.closePath(); c.moveTo(u * w, bodyBot); c.lineTo(u * (w - 0.04), bodyTop + u * 0.12); c.quadraticCurveTo(u * 0.15, bodyTop, u * 0.07, bodyTop + u * 0.06); c.lineTo(u * 0.05, bodyBot + u * 0.04); c.closePath(); }
      else { c.moveTo(-u * w, bodyBot); c.lineTo(-u * (w - 0.04), bodyTop + u * 0.12); c.quadraticCurveTo(0, bodyTop - u * 0.04, u * (w - 0.04), bodyTop + u * 0.12); c.lineTo(u * w, bodyBot); c.closePath(); }
    });
    g.strokeStyle = "rgba(250,230,190,0.7)"; g.lineWidth = lw * 0.5; g.setLineDash([u * 0.05, u * 0.05]); g.beginPath(); g.moveTo(-u * (w - 0.08), bodyTop + u * 0.2); g.lineTo(-u * (w - 0.06), bodyBot - u * 0.05); g.moveTo(u * (w - 0.08), bodyTop + u * 0.2); g.lineTo(u * (w - 0.06), bodyBot - u * 0.05); g.stroke(); g.setLineDash([]);
    g.strokeStyle = "#7a5228"; g.lineWidth = lw * 0.7; g.beginPath(); for (let i = -3; i <= 3; i++) { g.moveTo(i * u * 0.09, bodyBot + u * 0.02); g.lineTo(i * u * 0.09 + u * 0.01, bodyBot + u * 0.13); } g.stroke();
  }
  if (has("넥타이") && look.acc !== "tie" && d === "front") inked(g, "#c8443a", lw * 0.6, (c) => { c.moveTo(0, bodyTop + u * 0.1); c.lineTo(u * 0.06, bodyTop + u * 0.4); c.lineTo(0, bodyTop + u * 0.5); c.lineTo(-u * 0.06, bodyTop + u * 0.4); c.closePath(); });
  // 허리띠에 찬 것
  const beltX = d === "side" ? u * 0.05 : -u * 0.26, beltY = bodyBot - u * 0.12;
  if (has("돌도끼") || has("돌날") || has("횃불")) { g.strokeStyle = "#5a3a1a"; g.lineWidth = lw * 1.1; g.beginPath(); g.moveTo(-u * w, bodyBot - u * 0.2); g.lineTo(u * w, bodyBot - u * 0.2); g.stroke(); }
  if (has("돌도끼")) { g.save(); g.translate(beltX, beltY); g.rotate(0.3); g.strokeStyle = THEME.ink; g.lineWidth = u * 0.06 + lw * 2; g.beginPath(); g.moveTo(0, -u * 0.1); g.lineTo(0, u * 0.35); g.stroke(); g.strokeStyle = THEME.trunk; g.lineWidth = u * 0.06; g.stroke(); inked(g, "#8d939c", lw * 0.7, (c) => { c.moveTo(-u * 0.03, -u * 0.15); c.lineTo(-u * 0.2, -u * 0.08); c.lineTo(-u * 0.17, u * 0.08); c.lineTo(-u * 0.02, u * 0.02); c.closePath(); }); g.restore(); }
  else if (has("횃불") && !(flags & 4)) { g.save(); g.translate(beltX, beltY); g.rotate(0.25); g.strokeStyle = THEME.ink; g.lineWidth = u * 0.07 + lw * 2; g.beginPath(); g.moveTo(0, -u * 0.12); g.lineTo(0, u * 0.3); g.stroke(); g.strokeStyle = THEME.trunk; g.lineWidth = u * 0.07; g.stroke(); blob(g, 0, -u * 0.15, u * 0.07, u * 0.06, "#4a3424", lw * 0.6); g.restore(); }
  else if (has("돌날")) inked(g, "#9aa0a8", lw * 0.6, (c) => { c.moveTo(beltX - u * 0.05, beltY - u * 0.05); c.lineTo(beltX + u * 0.06, beltY + u * 0.12); c.lineTo(beltX - u * 0.02, beltY + u * 0.14); c.closePath(); });
  // 손에 든 등잔
  if (has("등잔") && !(flags & 4) && d !== "back") {
    const hx = d === "side" ? u * 0.08 : -u * 0.38, hy = bodyTop + u * 0.62;
    inked(g, "#b06a3a", lw * 0.7, (c) => c.ellipse(hx, hy + u * 0.02, u * 0.13, u * 0.07, 0, 0, TAU));
    const fl = 1 + Math.sin(now / 90) * 0.15;
    g.fillStyle = "#ffcf5a"; g.beginPath(); g.ellipse(hx, hy - u * 0.08, u * 0.04 * fl, u * 0.09 * fl, 0, 0, TAU); g.fill();
  }
}

function drawTorch(g, hx, hy, u, now, lw) {
  inked(g, THEME.trunk, lw * 0.7, (c) => { c.moveTo(hx, hy + u * 0.05); c.lineTo(hx + u * 0.12, hy - u * 0.55); });
  const fl = Math.sin(now / 60) * 0.12;
  g.fillStyle = THEME.flame[1]; g.beginPath(); g.ellipse(hx + u * 0.13, hy - u * 0.68, u * 0.15, u * (0.24 + fl * 0.4), 0, 0, TAU); g.fill();
  g.fillStyle = THEME.flame[2]; g.beginPath(); g.ellipse(hx + u * 0.13, hy - u * 0.64, u * 0.08, u * 0.13, 0, 0, TAU); g.fill();
}

// 얼굴 표정: 기분 하나(서버가 정함)로 눈·눈썹·입·볼·땀을 그린다
const MOOD_FACE = {
  calm:   { eye: "dot", brow: null, mouth: "smile", cheek: "rgba(240,120,110,0.45)" },
  happy:  { eye: "arc", brow: null, mouth: "grin", cheek: "rgba(240,110,100,0.7)" },
  tired:  { eye: "lid", brow: "flat", mouth: "flat", cheek: "rgba(200,150,140,0.3)", extra: "bags" },
  hungry: { eye: "dot", brow: "sad", mouth: "wavy", cheek: "rgba(230,140,120,0.35)", extra: "drool" },
  cold:   { eye: "dot", brow: "sad", mouth: "teeth", cheek: "rgba(110,160,230,0.55)", extra: "frost" },
  scared: { eye: "wide", brow: "up", mouth: "o", cheek: "rgba(230,200,190,0.3)", extra: "sweat" },
  hurt:   { eye: "squeeze", brow: "angry", mouth: "frown", cheek: "rgba(240,100,100,0.5)", extra: "tear" },
  down:   { eye: "x", brow: null, mouth: "o", cheek: null },
  sleep:  { eye: "shut", brow: null, mouth: "smallo", cheek: "rgba(240,120,110,0.35)" },
};
function drawFace(g, mood, d, fx, eyeY, headR, u, lw, now, id) {
  const F = MOOD_FACE[mood] || MOOD_FACE.calm, side = d === "side";
  const xs = side ? [fx + u * 0.04] : [-u * 0.13, u * 0.13];
  const blink = (now / 1000 + id * 1.7) % 4 < 0.12;
  g.fillStyle = THEME.ink; g.strokeStyle = THEME.ink; g.lineCap = "round"; g.lineJoin = "round";
  // 볼
  if (F.cheek) { g.fillStyle = F.cheek; g.beginPath(); for (const cx of side ? [fx - u * 0.03] : [-u * 0.21, u * 0.21]) { g.moveTo(cx + u * 0.065, eyeY + u * 0.11); g.arc(cx, eyeY + u * 0.11, u * 0.065, 0, TAU); } g.fill(); }
  g.fillStyle = THEME.ink;
  // 눈
  for (const ex of xs) {
    const e = blink && (F.eye === "dot" || F.eye === "wide") ? "shut" : F.eye;
    g.lineWidth = lw * 0.75; g.beginPath();
    if (e === "dot") { g.ellipse(ex, eyeY, u * 0.045, u * 0.07, 0, 0, TAU); g.fill(); g.fillStyle = "#fff"; g.beginPath(); g.arc(ex + u * 0.015, eyeY - u * 0.025, u * 0.015, 0, TAU); g.fill(); g.fillStyle = THEME.ink; }
    else if (e === "arc") { g.arc(ex, eyeY + u * 0.03, u * 0.06, Math.PI * 1.1, Math.PI * 1.9); g.stroke(); }
    else if (e === "lid") { g.ellipse(ex, eyeY + u * 0.02, u * 0.045, u * 0.045, 0, 0, Math.PI); g.fill(); g.beginPath(); g.moveTo(ex - u * 0.065, eyeY + u * 0.01); g.lineTo(ex + u * 0.065, eyeY + u * 0.01); g.stroke(); }
    else if (e === "wide") { g.fillStyle = "#fffaf0"; g.beginPath(); g.ellipse(ex, eyeY, u * 0.07, u * 0.085, 0, 0, TAU); g.fill(); g.stroke(); g.fillStyle = THEME.ink; g.beginPath(); g.arc(ex, eyeY + u * 0.01, u * 0.027, 0, TAU); g.fill(); }
    else if (e === "squeeze") { const s = ex < 0 || side ? 1 : -1; g.moveTo(ex - u * 0.06 * s, eyeY - u * 0.05); g.lineTo(ex + u * 0.05 * s, eyeY); g.lineTo(ex - u * 0.06 * s, eyeY + u * 0.05); g.stroke(); }
    else if (e === "x") { g.moveTo(ex - u * 0.05, eyeY - u * 0.05); g.lineTo(ex + u * 0.05, eyeY + u * 0.05); g.moveTo(ex + u * 0.05, eyeY - u * 0.05); g.lineTo(ex - u * 0.05, eyeY + u * 0.05); g.stroke(); }
    else { g.arc(ex, eyeY - u * 0.01, u * 0.055, Math.PI * 0.15, Math.PI * 0.85); g.stroke(); } // shut
  }
  // 눈썹
  if (F.brow) {
    g.lineWidth = lw * 0.7; g.beginPath();
    for (const ex of xs) {
      const s = side ? 1 : ex < 0 ? 1 : -1, by = eyeY - u * 0.12;
      if (F.brow === "flat") { g.moveTo(ex - u * 0.06, by + u * 0.02); g.lineTo(ex + u * 0.06, by + u * 0.02); }
      else if (F.brow === "sad") { g.moveTo(ex - u * 0.06 * s, by + u * 0.03); g.lineTo(ex + u * 0.05 * s, by - u * 0.02); }
      else if (F.brow === "angry") { g.moveTo(ex - u * 0.06 * s, by - u * 0.02); g.lineTo(ex + u * 0.05 * s, by + u * 0.04); }
      else { g.moveTo(ex - u * 0.06, by - u * 0.02); g.quadraticCurveTo(ex, by - u * 0.08, ex + u * 0.06, by - u * 0.02); } // up
    }
    g.stroke();
  }
  // 입
  const mx = side ? fx + u * 0.02 : 0, my = eyeY + u * 0.2;
  g.lineWidth = lw * 0.65; g.beginPath();
  switch (F.mouth) {
    case "smile": g.arc(mx, my - u * 0.04, u * 0.05, Math.PI * 0.2, Math.PI * 0.8); g.stroke(); break;
    case "grin": g.moveTo(mx - u * 0.08, my - u * 0.02); g.quadraticCurveTo(mx, my + u * 0.12, mx + u * 0.08, my - u * 0.02); g.closePath(); g.fillStyle = "#7a2e22"; g.fill(); g.stroke(); break;
    case "flat": g.moveTo(mx - u * 0.04, my); g.lineTo(mx + u * 0.04, my); g.stroke(); break;
    case "wavy": g.moveTo(mx - u * 0.07, my); g.quadraticCurveTo(mx - u * 0.035, my - u * 0.035, mx, my); g.quadraticCurveTo(mx + u * 0.035, my + u * 0.035, mx + u * 0.07, my); g.stroke(); break;
    case "teeth": { const sh = Math.sin(now / 40 + id) * u * 0.01; g.moveTo(mx - u * 0.07, my + sh); for (let k = 0; k < 6; k++) g.lineTo(mx - u * 0.07 + (k + 1) * u * 0.0233, my + (k % 2 ? -1 : 1) * u * 0.02 + sh); g.stroke(); break; }
    case "o": g.fillStyle = "#5a2018"; g.ellipse(mx, my, u * 0.035, u * 0.045, 0, 0, TAU); g.fill(); g.stroke(); break;
    case "smallo": g.arc(mx, my, u * 0.02, 0, TAU); g.stroke(); break;
    case "frown": g.arc(mx, my + u * 0.05, u * 0.055, Math.PI * 1.2, Math.PI * 1.8); g.stroke(); break;
  }
  // 덧붙이는 표시: 땀, 눈물, 침, 서리, 다크서클
  const ex0 = xs[xs.length - 1];
  if (F.extra === "sweat") { const k = (now / 900 + id) % 1; g.fillStyle = "#9fd4ff"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.5; const sx = headR * 0.95, sy = eyeY - headR * 0.6 + k * headR * 0.5; g.beginPath(); g.moveTo(sx, sy - u * 0.08); g.quadraticCurveTo(sx + u * 0.06, sy, sx, sy + u * 0.04); g.quadraticCurveTo(sx - u * 0.06, sy, sx, sy - u * 0.08); g.fill(); g.stroke(); }
  if (F.extra === "tear") { const k = (now / 1400 + id) % 1; g.fillStyle = "rgba(140,200,255,0.9)"; g.beginPath(); g.ellipse(ex0 + u * 0.02, eyeY + u * 0.06 + k * u * 0.14, u * 0.022, u * 0.032, 0, 0, TAU); g.fill(); }
  if (F.extra === "drool") { const k = (Math.sin(now / 500 + id) + 1) / 2; g.fillStyle = "rgba(170,220,255,0.85)"; g.beginPath(); g.ellipse(mx + u * 0.05, my + u * 0.03 + k * u * 0.03, u * 0.015, u * 0.025 + k * u * 0.015, 0, 0, TAU); g.fill(); }
  if (F.extra === "bags") { g.strokeStyle = "rgba(90,70,110,0.5)"; g.lineWidth = lw * 0.5; g.beginPath(); for (const ex of xs) { g.moveTo(ex - u * 0.05, eyeY + u * 0.07); g.quadraticCurveTo(ex, eyeY + u * 0.1, ex + u * 0.05, eyeY + u * 0.07); } g.stroke(); }
  if (F.extra === "frost") { g.strokeStyle = "rgba(200,235,255,0.95)"; g.lineWidth = lw * 0.55; g.beginPath(); for (const s of [-1, 1]) { const x0 = s * headR * 1.15, y0 = eyeY - u * 0.02; g.moveTo(x0, y0 - u * 0.09); g.lineTo(x0 + s * u * 0.05, y0); g.lineTo(x0, y0 + u * 0.09); } g.stroke(); }
}

// 사람 머리 위 높이 (이름표, 말풍선 위치)
function headTop(sc) { return sc * (THEME.personHeight * THEME.personScale + 0.05); }

// 작은 캔버스에 사람 한 명 그리기 (직업 고르기 카드 등)
function paintPortrait(canvas, color, id, face = Math.PI / 2, flags = 0, now = 0, mood = null, gear = null) {
  const r = Math.min(devicePixelRatio || 1, 2), w = canvas.clientWidth || 96, h = canvas.clientHeight || 112;
  canvas.width = w * r; canvas.height = h * r;
  const g = canvas.getContext("2d"); g.setTransform(r, 0, 0, r, 0, 0); g.clearRect(0, 0, w, h);
  const sc = h / (THEME.personHeight * THEME.personScale + 0.9);
  artCtx = g;
  try { drawPerson([id, 0, 0, face, flags, "", color, null, mood, gear], w / 2, h - sc * 0.35, sc, now, false, false); } finally { artCtx = null; }
}
