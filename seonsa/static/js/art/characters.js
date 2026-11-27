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
  const [id, , , face, flags, , color, act, mood0] = p;
  const mood = mood0 || (flags & 64 ? "hurt" : flags & 32 ? "cold" : "calm");
  if (!artCtx && !onScreen(x, y)) return;
  const look = lookFor(color);
  const sleeping = act === "sleep";
  const downed = flags & 2 || sleeping;
  const lw = lineW(sc);
  const u = sc;
  const g = artCtx || ctx;
  g.save();
  g.translate(x + (flags & 32 ? (Math.random() - 0.5) * sc * 0.06 : 0), y);
  g.scale(THEME.personScale, THEME.personScale);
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
function paintPortrait(canvas, color, id, face = Math.PI / 2, flags = 0, now = 0, mood = null) {
  const r = Math.min(devicePixelRatio || 1, 2), w = canvas.clientWidth || 96, h = canvas.clientHeight || 112;
  canvas.width = w * r; canvas.height = h * r;
  const g = canvas.getContext("2d"); g.setTransform(r, 0, 0, r, 0, 0); g.clearRect(0, 0, w, h);
  const sc = h / (THEME.personHeight * THEME.personScale + 0.9);
  artCtx = g;
  try { drawPerson([id, 0, 0, face, flags, "", color, null, mood], w / 2, h - sc * 0.35, sc, now, false, false); } finally { artCtx = null; }
}
