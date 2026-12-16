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
  if (has("tower")) y -= sc * 2.75;   // 망루 발판 위에 서 있다
  if (has("balloon") && !artCtx) {   // 열기구 (381장): 땅 그림자는 아래, 사람은 소쿠리에 타고 높이 떠 있다
    const g0 = ctx, sway = Math.sin(now / 900 + id) * sc * 0.15, lift = sc * (2.5 + Math.sin(now / 1300 + id) * 0.2);
    g0.fillStyle = "rgba(0,0,0,0.18)"; g0.beginPath(); g0.ellipse(x, y, sc * 1.6, sc * 0.4, 0, 0, Math.PI * 2); g0.fill();
    g0.save(); g0.translate(x + sway, y - lift + sc * 0.5); balloonArt(g0, sc * 1.4, lineW(sc), true); g0.restore();
    x += sway; y -= lift;
  }
  if (has("plane") && !artCtx) {   // 경비행기 (446장): 땅엔 비행기 그림자, 사람은 조종석에 앉아 높이 떠 간다
    const g0 = ctx; g0.fillStyle = "rgba(0,0,0,0.16)"; g0.beginPath(); g0.ellipse(x, y, sc * 2.6, sc * 0.35, 0, 0, Math.PI * 2); g0.ellipse(x, y, sc * 0.5, sc * 0.6, 0, 0, Math.PI * 2); g0.fill();
    y -= sc * (2.4 + Math.sin(now / 700 + id) * 0.15);
  }
  if (has("oxride") && !(flags & 2) && act !== "sleep") { drawRiddenOx(x, y, sc, now, moving, face); y -= sc * 1.05 * (THEME.personScale || 1); }   // 807장 소 등에 올라탔다
  if (has("oxcart") && !(flags & 2) && act !== "sleep") drawOxCart(x, y, sc, now, moving, face);   // 793장 소달구지: 소가 앞에서 끌고 사람은 곁에서 걷는다
  if (has("horse") && !(flags & 2) && act !== "sleep") { drawRiddenHorse(x, y, sc, now, moving, face, has("cart")); y -= sc * 1.15 * (THEME.personScale || 1); }   // 말 등에 올라탔다
  let look = color && typeof color === "object" ? color : lookFor(color);   // 손님(drawVisitor)은 겉모습을 통째로 넘긴다
  const dyed = gear.find((it) => typeof it === "string" && it.startsWith("dye:"));   // 물들인 윗옷 (직업 겉모습은 그대로)
  if (dyed) look = Object.assign({}, look, { shirt: dyed.slice(4) });
  const sleeping = act === "sleep";
  const downed = flags & 2 || sleeping;
  const lw = lineW(sc);
  const u = sc;
  const g = artCtx || ctx;
  THEME.paper.k = THEME.paper.personShade || 2.2; // 몸·얼굴 그늘을 넓게: 손그림 나무·집처럼 한 겹 그늘이 또렷하게
  g.save();
  g.translate(x + (flags & 32 ? (Math.random() - 0.5) * sc * 0.06 : 0), y);
  g.scale(THEME.personScale, THEME.personScale);
  if (has("drunk") && !downed) g.rotate(Math.sin(now / 420 + id) * 0.12);   // 막걸리에 취해 갈지자로 흔들흔들
  if (act === "geune" && !downed) { const ph = Math.sin(now / 520 + id); g.translate(ph * sc * 0.9, -Math.abs(ph) * sc * 0.55 - sc * 0.25); g.rotate(-ph * 0.25); }   // 그네: 앞뒤로 크게 흔들리며 오른다
  if (has("pray") && !downed) { const b = Math.max(0, Math.sin(now / 900 + id)); g.translate(0, b * sc * 0.08); g.scale(1, 1 - b * 0.12); }   // 기우제: 천천히 엎드려 절한다
  if (has("tal") && !downed) { g.translate(0, -Math.abs(Math.sin(now / 260 + id)) * sc * 0.12); g.rotate(Math.sin(now / 520 + id) * 0.16); }   // 탈춤: 덩실덩실 뛰며 어깨를 흔든다
  if (act === "climb" && !downed) {   // 412장 사다리로 나무 위: 기댄 사다리를 끌어올려 가지 위에 앉았다
    g.save(); g.translate(u * 0.55, -u * 0.2); g.rotate(-0.12);
    g.strokeStyle = "#8a5a2a"; g.lineWidth = lw * 1.1; g.beginPath(); g.moveTo(-u * 0.22, 0); g.lineTo(-u * 0.22, -u * 3.2); g.moveTo(u * 0.22, 0); g.lineTo(u * 0.22, -u * 3.2); g.stroke();
    g.lineWidth = lw * 0.8; g.beginPath(); for (let k = 1; k < 7; k++) { g.moveTo(-u * 0.22, -k * u * 0.45); g.lineTo(u * 0.22, -k * u * 0.45); } g.stroke();
    g.restore();
    g.translate(0, -u * 2.6);   // 가지 위
  }
  const jtgG = gear.find((it) => typeof it === "string" && it.startsWith("jtg:"));   // 476장 줄타기: 줄 높이로 올라서 기운 쪽으로 몸이 쏠리고, 손에 편 부채
  if (jtgG && !downed) { const sw = (+jtgG.slice(4) || 0) / 100; g.translate(0, -u * 1.65); g.rotate(sw * 0.45);
    g.save(); g.translate(-sw * u * 0.1 + u * 0.55, -u * 1.25); g.rotate(-0.6 - sw * 0.8); g.fillStyle = "#c0392b"; g.strokeStyle = "#5a1f17"; g.lineWidth = lw * 0.7; g.beginPath(); g.moveTo(0, 0); g.arc(0, 0, u * 0.45, -Math.PI * 0.85, -Math.PI * 0.15); g.closePath(); g.fill(); g.stroke(); g.strokeStyle = "rgba(255,240,200,0.7)"; g.lineWidth = lw * 0.4; for (let k = 1; k < 5; k++) { const a = -Math.PI * 0.85 + k * Math.PI * 0.7 / 5; g.beginPath(); g.moveTo(0, 0); g.lineTo(Math.cos(a) * u * 0.43, Math.sin(a) * u * 0.43); g.stroke(); } g.restore(); }
  if (has("stilts") && !downed) {   // 427장 죽마: 긴 대나무 두 대 위에 올라섰다. 걸을 때 번갈아 들린다
    const st = moving ? Math.sin(now / 160 + id) : 0;
    g.strokeStyle = "#7f9a48"; g.lineWidth = lw * 1.2; g.lineCap = "round"; g.beginPath();
    g.moveTo(-u * 0.2, -st * u * 0.12); g.lineTo(-u * 0.24, -u * 2.1); g.moveTo(u * 0.2, st * u * 0.12); g.lineTo(u * 0.24, -u * 2.1); g.stroke();
    g.strokeStyle = "#5c7434"; g.lineWidth = lw * 0.6; g.beginPath(); for (const y of [-0.5, -1.0, -1.5]) { g.moveTo(-u * 0.28, y * u); g.lineTo(-u * 0.12, y * u); g.moveTo(u * 0.12, y * u); g.lineTo(u * 0.28, y * u); } g.stroke();   // 마디
    g.fillStyle = "#a8743e"; g.fillRect(-u * 0.36, -u * 1.0 - st * u * 0.12, u * 0.18, u * 0.06); g.fillRect(u * 0.18, -u * 1.0 + st * u * 0.12, u * 0.18, u * 0.06);   // 발 디딤
    g.translate(0, -u * 1.0);   // 디딤 위로
  }
  if (has("ski") && !downed) {   // 428장 스키: 발밑에 앞코가 휜 긴 판 두 짝, 양손에 나뭇가지 폴. 미끄러질 땐 몸을 숙인다
    const sl = moving ? Math.sin(now / 240 + id) * u * 0.1 : 0;
    g.lineCap = "round";
    for (const [dx, o] of [[-0.18, sl], [0.18, -sl]]) {
      g.fillStyle = "#b98a4e"; g.strokeStyle = "#5a3d22"; g.lineWidth = lw * 0.7;
      g.beginPath(); g.moveTo(dx * u - u * 0.75 + o, u * 0.05); g.lineTo(dx * u + u * 0.6 + o, u * 0.05); g.quadraticCurveTo(dx * u + u * 0.82 + o, u * 0.05, dx * u + u * 0.86 + o, -u * 0.12); g.lineTo(dx * u + u * 0.72 + o, -u * 0.04); g.lineTo(dx * u - u * 0.75 + o, -u * 0.04); g.closePath(); g.fill(); g.stroke();
    }
    g.strokeStyle = "#6b4a2b"; g.lineWidth = lw * 0.55; g.beginPath(); g.moveTo(-u * 0.42, -u * 0.95); g.lineTo(-u * 0.62 - sl, u * 0.08); g.moveTo(u * 0.42, -u * 0.95); g.lineTo(u * 0.3 + sl, u * 0.08); g.stroke();   // 폴
    if (moving) g.rotate(0.1);
  }
  if (has("buried")) {   // 435장 눈사태: 눈 더미에 파묻혀 머리 꼭대기와 허우적대는 손만 보인다
    const t = now / 300 + id;
    g.fillStyle = "rgba(90,110,140,0.22)"; g.beginPath(); g.ellipse(u * 0.1, u * 0.05, u * 1.1, u * 0.3, 0, 0, TAU); g.fill();
    g.fillStyle = "#3a2a20"; g.beginPath(); g.ellipse(0, -u * 0.72, u * 0.26, u * 0.15, 0, Math.PI, 0); g.fill();   // 정수리
    g.strokeStyle = "#e7c9a4"; g.lineWidth = lw * 1.3; g.lineCap = "round"; g.beginPath(); g.moveTo(u * 0.38, -u * 0.6); g.lineTo(u * 0.5 + Math.sin(t) * u * 0.12, -u * 0.95); g.stroke();   // 허우적대는 손
    inked(g, "#f4f8fc", lw, (c) => { c.moveTo(-u * 0.95, u * 0.05); c.quadraticCurveTo(-u * 0.8, -u * 0.55, -u * 0.25, -u * 0.62); c.quadraticCurveTo(u * 0.05, -u * 0.8, u * 0.35, -u * 0.6); c.quadraticCurveTo(u * 0.9, -u * 0.5, u * 1.0, u * 0.05); c.closePath(); });
    g.fillStyle = "rgba(170,195,225,0.55)"; g.beginPath(); g.ellipse(u * 0.35, -u * 0.1, u * 0.45, u * 0.12, 0, 0, TAU); g.fill();   // 눈 그늘
    g.fillStyle = "#fff"; for (let k = 0; k < 3; k++) { const ph = (t * 0.3 + k / 3) % 1; g.globalAlpha = 1 - ph; g.beginPath(); g.arc(u * 0.5 + Math.sin(k * 2 + id) * u * 0.3, -u * 0.8 - ph * u * 0.4, u * 0.05, 0, TAU); g.fill(); }   // 흩날리는 눈가루
    g.globalAlpha = 1; g.restore(); THEME.paper.k = 1;
    return;
  }
  if (act === "dive" && !downed) {   // 410장 잠수: 물속에 잠겨 물결과 공기 방울만 보인다
    const t = now / 700 + id;
    g.fillStyle = "rgba(70,140,185,0.55)"; g.beginPath(); g.ellipse(0, -u * 0.1, u * 0.85, u * 0.32, 0, 0, TAU); g.fill();   // 잠긴 자리 물빛
    g.fillStyle = "#3a2a20"; g.beginPath(); g.ellipse(0, -u * 0.18, u * 0.28, u * 0.13, 0, Math.PI, 0); g.fill();   // 수면 위 정수리
    g.strokeStyle = "rgba(235,250,255,0.85)"; g.lineWidth = lw * 0.6;
    for (let k = 0; k < 3; k++) { const ph = ((t + k / 3) % 1); g.globalAlpha = 1 - ph; g.beginPath(); g.ellipse(0, -u * 0.1, u * (0.3 + ph * 0.9), u * (0.12 + ph * 0.35), 0, 0, TAU); g.stroke(); }
    g.globalAlpha = 1; g.fillStyle = "rgba(245,252,255,0.9)";
    for (let k = 0; k < 4; k++) { const ph = ((now / 500 + id + k / 4) % 1); g.beginPath(); g.arc(Math.sin(k * 2.3 + id) * u * 0.25, -u * 0.15 - ph * u * 0.9, u * (0.05 + 0.04 * (k % 2)), 0, TAU); g.fill(); }
    g.restore(); THEME.paper.k = 1;
    return;
  }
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
  const working = (flags & 16 || act) && act !== "swing" && act !== "geune" && !sleeping;
  const workBob = working ? Math.sin(now / 90) * u * 0.08 : 0;
  if (running && moving && d === "side") g.rotate(0.12);

  const skin = THEME.skin[id % THEME.skin.length], hair = THEME.hair[(id * 7) % THEME.hair.length];
  const hstyle = look.hair || ["spiky", "bob", "curly"][id % 3];
  const shirt = look.shirt, shirtD = shade(shirt, -0.25);
  const headY = -1.5 * u + bob, headR = 0.41 * u; // 머리 크게: 큰 눈과 머리 모양이 멀리서도 보이게
  const bodyTop = -1.08 * u + bob, bodyBot = -0.42 * u + bob; // 몸통은 엉덩이까지, 그 아래로 다리가 길게 보인다
  const pantsC = look.pants || THEME.pants;

  // 등 뒤 물건 (앞·옆에서 볼 때는 몸 뒤에 먼저 그린다)
  const backGear = () => drawBackGear(g, u, lw, d, has, load, bodyTop, bodyBot, step, now);
  if (has("수레") && !downed) drawCart(g, u, lw, d, step);
  if (d !== "back") backGear();
  // 다리
  // 다리: 엉덩이에서 발목까지 가늘어지는 바짓가랑이, 무릎이 살짝 앞으로 굽는다
  const leg = (lx, lift, swing, col) => {
    const hipY = bodyBot - u * 0.04, ax = lx + swing, ay = -lift * 0.8 - u * 0.1;
    const kx = (lx + ax) / 2 + (d === "side" ? u * 0.04 : 0), ky = (hipY + ay) / 2;
    inked(g, col || pantsC, lw, (c) => {
      c.moveTo(lx - u * 0.125, hipY); c.quadraticCurveTo(kx - u * 0.13, ky, ax - u * 0.09, ay);
      c.quadraticCurveTo(ax, ay + u * 0.05, ax + u * 0.09, ay); c.quadraticCurveTo(kx + u * 0.12, ky, lx + u * 0.125, hipY); c.closePath();
    });
    g.strokeStyle = "rgba(43,29,20,0.35)"; g.lineWidth = Math.max(1, lw * 0.45); g.beginPath(); g.moveTo(kx - u * 0.04, ky + u * 0.01); g.quadraticCurveTo(kx + u * 0.01, ky + u * 0.04, kx + u * 0.05, ky); g.stroke();   // 무릎 주름
    // 신발: 발끝이 살짝 앞으로 나온 어두운 덩어리 (손그림 그림처럼 발이 땅을 딛는 느낌)
    const fy = -lift * 0.8 - u * 0.04, fx = lx + swing + (d === "side" ? u * 0.04 : 0);
    if (has("가죽 장화") && !has("털신")) {   // 가죽 장화 (399장): 정강이까지 올라오는 검붉은 통가죽, 기름 먹은 윤기, 목에 끈 매듭
      inked(g, "#4a2e22", lw * 0.8, (c) => { c.ellipse(fx, fy, u * (d === "side" ? 0.17 : 0.14), u * 0.085, 0, 0, TAU); c.rect(fx - u * 0.12, fy - u * 0.3, u * 0.24, u * 0.3); });
      g.strokeStyle = "#7a5030"; g.lineWidth = lw * 0.5; g.beginPath(); g.moveTo(fx - u * 0.12, fy - u * 0.28); g.lineTo(fx + u * 0.12, fy - u * 0.28); g.stroke();
      g.fillStyle = "rgba(255,235,200,0.35)"; g.beginPath(); g.ellipse(fx - u * 0.05, fy - u * 0.15, u * 0.025, u * 0.09, 0, 0, TAU); g.fill();
    } else if (has("털신")) {   // 털신: 발목까지 덮는 가죽 신과 복슬한 털 테두리
      inked(g, "#9a6a3e", lw * 0.8, (c) => { c.ellipse(fx, fy, u * (d === "side" ? 0.17 : 0.14), u * 0.085, 0, 0, TAU); c.rect(fx - u * 0.12, fy - u * 0.16, u * 0.24, u * 0.16); });
      g.fillStyle = "#efe2c8"; g.beginPath(); for (let k = -2; k <= 2; k++) g.ellipse(fx + k * u * 0.055, fy - u * 0.16, u * 0.045, u * 0.035, 0, 0, TAU); g.fill();
    } else {   // 신: 둥근 앞코와 밑창, 윗면에 밝은 결
      const sw = u * (d === "side" ? 0.17 : 0.125), sx = fx + (d === "side" ? u * 0.03 : 0);
      inked(g, look.shoes || "#3b2a20", lw * 0.8, (c) => { c.moveTo(sx - sw, fy + u * 0.04); c.quadraticCurveTo(sx - sw, fy - u * 0.08, sx - sw * 0.2, fy - u * 0.08); c.quadraticCurveTo(sx + sw * 1.05, fy - u * 0.07, sx + sw, fy + u * 0.04); c.closePath(); });
      g.fillStyle = "rgba(255,245,225,0.28)"; g.beginPath(); g.ellipse(sx - sw * 0.1, fy - u * 0.045, sw * 0.45, u * 0.018, 0, 0, TAU); g.fill();
    }
    if (has("beoseon") && !has("털신")) inked(g, "#f6f2e8", lw * 0.6, (c) => rrect(c, fx - u * 0.1, fy - u * 0.13, u * 0.2, u * 0.09, u * 0.03));   // 버선목 (288장): 신 위로 하얀 버선
  };
  if (has("kkwaeng") && !downed) {   // 꽹과리 (307장): 왼손에 든 놋빛 꽹과리를 오른손 채로 깽깽, 머리 위로 장단 음표
    const kx = d === "side" ? u * 0.5 : -u * 0.48, ky = bodyTop + u * 0.15, hit = Math.abs(Math.sin(now / 110)), tt = now / 1000;
    g.save(); g.translate(kx, ky); g.rotate(d === "side" ? 0.2 : -0.25);
    inked(g, "#d8b04a", lw, (c) => c.ellipse(0, 0, u * 0.3, u * 0.3, 0, 0, TAU)); g.strokeStyle = "rgba(120,80,20,0.6)"; g.lineWidth = lw * 0.6; g.beginPath(); g.arc(0, 0, u * 0.2, 0, TAU); g.stroke();
    g.fillStyle = "rgba(255,250,220,0.7)"; g.beginPath(); g.ellipse(-u * 0.08, -u * 0.1, u * 0.08, u * 0.04, -0.5, 0, TAU); g.fill();
    g.strokeStyle = "#6b4a2a"; g.lineWidth = lw * 1.1; g.lineCap = "round"; g.beginPath(); g.moveTo(u * 0.42, u * 0.25 - hit * u * 0.15); g.lineTo(u * 0.1, -u * 0.02 - hit * u * 0.12); g.stroke();   // 채
    g.restore();
    g.fillStyle = THEME.ink; for (let i = 0; i < 2; i++) { const k = (tt * 0.8 + i * 0.5) % 1, nx = kx + (i ? 1 : -1) * u * (0.2 + k * 0.4), ny = bodyTop - u * (0.3 + k * 0.9); g.globalAlpha = 1 - k; g.beginPath(); g.ellipse(nx, ny, u * 0.07, u * 0.05, -0.4, 0, TAU); g.fill(); g.fillRect(nx + u * 0.05, ny - u * 0.25, Math.max(1, u * 0.025), u * 0.25); g.globalAlpha = 1; }
  }
  if (has("plane")) {   // 경비행기 (446장): 사람 밑에 붉은 동체, 넓은 날개, 코끝에서 도는 프로펠러, 땅엔 멀리 그림자
    g.save(); g.translate(0, -u * 0.25);
    const Wn = u * 2.6, side = d === "side";
    g.fillStyle = "#e3d3a8"; g.strokeStyle = THEME.ink; g.lineWidth = lw; g.beginPath(); g.ellipse(0, bodyBot - u * 0.05, Wn, u * 0.22, 0, 0, TAU); g.fill(); g.stroke();   // 날개
    g.fillStyle = "#c8402e"; g.beginPath(); g.ellipse(side ? u * 0.2 : 0, bodyBot + u * 0.05, side ? u * 1.3 : u * 0.45, u * 0.38, 0, 0, TAU); g.fill(); g.stroke();   // 동체
    const px = side ? u * 1.5 : 0, py = bodyBot + (side ? 0 : u * 0.35), sp = now / 40;
    g.strokeStyle = "rgba(90,60,30,0.85)"; g.lineWidth = lw * 1.2; g.beginPath(); g.moveTo(px + Math.cos(sp) * u * 0.5 * (side ? 0.25 : 1), py + Math.sin(sp) * u * 0.5); g.lineTo(px - Math.cos(sp) * u * 0.5 * (side ? 0.25 : 1), py - Math.sin(sp) * u * 0.5); g.stroke();   // 프로펠러
    g.restore();
  }
  if (has("glider")) {   // 행글라이더 (394장): 머리 위 대나무 세모 뼈대에 삼베 날개, 끈에 매달린 사람. 그림자는 땅에 멀리
    g.save(); g.translate(0, -u * 1.2 - Math.sin(now / 300) * u * 0.08);
    const W2 = u * 2.2;
    g.fillStyle = "#e9dcc0"; g.strokeStyle = THEME.ink; g.lineWidth = lw; g.beginPath(); g.moveTo(0, bodyTop - u * 0.9); g.lineTo(-W2, bodyTop - u * 0.1); g.quadraticCurveTo(0, bodyTop - u * 0.45, W2, bodyTop - u * 0.1); g.closePath(); g.fill(); g.stroke();   // 날개
    g.strokeStyle = "rgba(160,110,50,0.8)"; g.lineWidth = lw * 0.7; g.beginPath(); g.moveTo(0, bodyTop - u * 0.9); g.lineTo(0, bodyTop - u * 0.3); g.moveTo(-W2 * 0.55, bodyTop - u * 0.35); g.lineTo(W2 * 0.55, bodyTop - u * 0.35); g.stroke();   // 대나무 살
    g.strokeStyle = "#7a5530"; g.lineWidth = lw * 0.6; g.beginPath(); g.moveTo(-u * 0.25, bodyTop - u * 0.32); g.lineTo(-u * 0.12, bodyTop + u * 0.15); g.moveTo(u * 0.25, bodyTop - u * 0.32); g.lineTo(u * 0.12, bodyTop + u * 0.15); g.stroke();   // 끈
    g.restore();
  }
  if (has("train") && !downed) {   // 증기 기관차 (400장): 사람은 붉은 운전칸에 서 있고, 앞으로 초록 솥과 굴뚝, 발밑에 철길과 붉은 바퀴
    const side = d === "side", L = u * 1.5, rot = now / 70;
    g.strokeStyle = "#70777f"; g.lineWidth = lw * 1.1; g.beginPath(); g.moveTo(-L * 1.4, u * 0.1); g.lineTo(L * 1.4, u * 0.1); g.moveTo(-L * 1.4, u * 0.28); g.lineTo(L * 1.4, u * 0.28); g.stroke();
    g.fillStyle = "#3f6b4a"; g.strokeStyle = THEME.ink; g.lineWidth = lw; g.beginPath(); g.rect(side ? -L * 1.3 : -L * 1.1, -u * 0.95, L * 1.0, u * 0.75); g.fill(); g.stroke();   // 솥
    g.fillStyle = "#2f3236"; g.beginPath(); g.rect(side ? -L * 1.15 : -L * 0.95, -u * 1.55, u * 0.3, u * 0.6); g.fill(); g.stroke();   // 굴뚝
    for (let i = 0; i < 3; i++) { const t = (now / 600 + i / 3) % 1; g.fillStyle = `rgba(240,240,240,${0.6 * (1 - t)})`; g.beginPath(); g.arc((side ? -L * 1.15 : -L * 0.95) + u * 0.15 + t * u * 1.2, -u * (1.6 + t * 0.7), u * (0.15 + t * 0.25), 0, TAU); g.fill(); }
    g.fillStyle = "#7a3a2a"; g.beginPath(); g.rect(-u * 0.55, -u * 0.62, u * 1.1, u * 0.45); g.fill(); g.stroke();   // 운전칸 아래
    for (const wx of side ? [-L * 0.95, -L * 0.45, L * 0.2] : [-L * 0.8, L * 0.2]) { g.save(); g.translate(wx, u * 0.0); g.scale(side ? 1 : 0.45, 1); g.fillStyle = "#a8382a"; g.beginPath(); g.arc(0, 0, u * 0.28, 0, TAU); g.fill(); g.stroke(); g.strokeStyle = "rgba(40,20,10,0.7)"; g.lineWidth = lw * 0.45; g.beginPath(); g.moveTo(Math.cos(rot) * u * 0.25, Math.sin(rot) * u * 0.25); g.lineTo(-Math.cos(rot) * u * 0.25, -Math.sin(rot) * u * 0.25); g.stroke(); g.restore(); }
  }
  if (has("steamcar") && !downed) {   // 증기 자동차 (393장): 사람을 태운 나무 차체, 쇠 테 두른 바퀴 넷, 뒤에 쇠 솥과 굴뚝. 바퀴살이 돌고 굴뚝에서 김
    const side = d === "side", wr = u * 0.34, rot = now / 80, L = side ? u * 1.1 : u * 0.95;
    g.fillStyle = "#8a5a2e"; g.strokeStyle = THEME.ink; g.lineWidth = lw; g.beginPath(); g.rect(-L, -u * 0.62, L * 2, u * 0.5); g.fill(); g.stroke(); g.fillStyle = "#a0703c"; g.fillRect(-L + lw, -u * 0.6, L * 2 - lw * 2, u * 0.12);   // 차체
    g.fillStyle = "#6b6f76"; g.beginPath(); g.rect(side ? -L - u * 0.05 : L - u * 0.45, -u * 1.15, u * 0.5, u * 0.55); g.fill(); g.stroke();   // 솥
    g.fillStyle = "#3e4248"; g.beginPath(); g.rect(side ? -L + u * 0.08 : L - u * 0.3, -u * 1.65, u * 0.18, u * 0.5); g.fill(); g.stroke();   // 굴뚝
    for (let i = 0; i < 2; i++) { const t = (now / 700 + i / 2) % 1; g.fillStyle = `rgba(235,235,235,${0.6 * (1 - t)})`; g.beginPath(); g.arc((side ? -L + u * 0.17 : L - u * 0.21) - t * u * 0.4, -u * (1.6 + t * 0.9), u * (0.12 + t * 0.2), 0, TAU); g.fill(); }
    const wheels = side ? [[-L * 0.65, 0], [L * 0.65, 0]] : [[-L * 0.9, 0], [L * 0.9, 0]];
    for (const [cx, cy] of wheels) { g.save(); g.translate(cx, cy); g.scale(side ? 1 : 0.35, 1);
      g.strokeStyle = "#3b2a20"; g.lineWidth = lw * 1.8; g.beginPath(); g.arc(0, 0, wr, 0, TAU); g.stroke();
      g.strokeStyle = "#9aa3ab"; g.lineWidth = lw * 0.7; g.beginPath(); g.arc(0, 0, wr, 0, TAU); g.stroke();
      g.strokeStyle = "rgba(90,60,30,0.85)"; g.lineWidth = lw * 0.5; g.beginPath(); for (let k = 0; k < 3; k++) { const a = rot + k * Math.PI / 3; g.moveTo(Math.cos(a) * wr, Math.sin(a) * wr); g.lineTo(-Math.cos(a) * wr, -Math.sin(a) * wr); } g.stroke(); g.restore(); }
  }
  if (has("bike") && !downed) {   // 자전거 (329장): 발밑 나무 바퀴 둘, 쇠 뼈대, 가죽 안장. 바퀴살이 돈다
    const wr = u * 0.34, rot = now / 90, wx = d === "side" ? u * 0.62 : u * 0.18, wy = -u * 0.02 + wr * 0.1;
    const wheels = d === "side" ? [[-wx, wy], [wx, wy]] : [[0, wy - u * 0.1], [0, wy + u * 0.12]];
    for (const [cx, cy] of wheels) { g.save(); g.translate(cx, cy); g.scale(d === "side" ? 1 : 0.3, 1);
      g.strokeStyle = "#3b2a20"; g.lineWidth = lw * 1.7; g.beginPath(); g.arc(0, 0, wr, 0, TAU); g.stroke();
      g.strokeStyle = "#9aa3ab"; g.lineWidth = lw * 0.7; g.beginPath(); g.arc(0, 0, wr, 0, TAU); g.stroke();
      g.strokeStyle = "rgba(90,60,30,0.8)"; g.lineWidth = lw * 0.45; g.beginPath(); for (let k = 0; k < 3; k++) { const a = rot + k * Math.PI / 3; g.moveTo(Math.cos(a) * wr, Math.sin(a) * wr); g.lineTo(-Math.cos(a) * wr, -Math.sin(a) * wr); } g.stroke(); g.restore(); }
    if (d === "side") { g.strokeStyle = "#7d868e"; g.lineWidth = lw * 1.1; g.lineJoin = "round"; g.beginPath(); g.moveTo(-wx, wy); g.lineTo(-u * 0.1, -u * 0.4); g.lineTo(u * 0.45, -u * 0.4); g.lineTo(wx, wy); g.moveTo(-u * 0.1, -u * 0.4); g.lineTo(0, wy); g.lineTo(u * 0.45, -u * 0.4); g.lineTo(u * 0.4, -u * 0.7); g.stroke(); }
    else { g.strokeStyle = "#7d868e"; g.lineWidth = lw * 1.1; g.beginPath(); g.moveTo(0, wy - u * 0.1); g.lineTo(0, -u * 0.45); g.moveTo(-u * 0.32, -u * 0.62); g.lineTo(u * 0.32, -u * 0.62); g.stroke(); }
  }
  if (has("gulleong") && !downed) {   // 굴렁쇠 (292장): 앞에서 또르르 구르는 테와 손에서 뻗은 굴렁대
    const hx = d === "side" ? u * 0.85 : u * 0.62, hy = -u * 0.4, hr = u * 0.38, rot = now / 120;
    g.strokeStyle = "#3b2a20"; g.lineWidth = lw * 1.6; g.beginPath(); g.arc(hx, hy, hr, 0, TAU); g.stroke();
    g.strokeStyle = "#c39256"; g.lineWidth = lw * 0.9; g.beginPath(); g.arc(hx, hy, hr, 0, TAU); g.stroke();
    g.strokeStyle = "rgba(90,60,30,0.7)"; g.lineWidth = lw * 0.6; g.beginPath(); g.arc(hx, hy, hr, rot, rot + 0.5); g.stroke();   // 끈 매듭이 돈다
    g.strokeStyle = "#7a5530"; g.lineWidth = lw * 0.9; g.lineCap = "round"; g.beginPath(); g.moveTo(d === "side" ? u * 0.2 : u * 0.32, bodyTop + u * 0.45); g.lineTo(hx - hr * 0.55, hy + hr * 0.2); g.stroke();
  }
  if (d === "side") { leg(-u * 0.02, Math.max(0, -step) * u * 0.07, -step * u * 0.2, shade(pantsC, -0.18)); leg(u * 0.02, Math.max(0, step) * u * 0.07, step * u * 0.2); }
  else { leg(-u * 0.13, Math.max(0, step) * u * 0.09, 0); leg(u * 0.13, Math.max(0, -step) * u * 0.09, 0); }
  // 바지 엉덩이 (두 다리를 잇는다)
  inked(g, pantsC, lw, (c) => { const w = d === "side" ? 0.2 : 0.27; c.moveTo(-u * w, bodyBot - u * 0.1); c.lineTo(u * w, bodyBot - u * 0.1); c.quadraticCurveTo(u * (w + 0.01), bodyBot + u * 0.02, u * (w - 0.08), bodyBot + u * 0.04); c.lineTo(-u * (w - 0.08), bodyBot + u * 0.04); c.quadraticCurveTo(-u * (w + 0.01), bodyBot + u * 0.02, -u * w, bodyBot - u * 0.1); c.closePath(); });
  if (look.acc === "stripes" && d !== "side") { // 트레이닝 바지 옆줄
    g.strokeStyle = look.trim; g.lineWidth = Math.max(1, u * 0.045); g.beginPath();
    g.moveTo(-u * 0.24, bodyBot); g.lineTo(-u * 0.21, -u * 0.12); g.moveTo(u * 0.24, bodyBot); g.lineTo(u * 0.21, -u * 0.12); g.stroke();
  }

  // 팔 (뒤쪽)
  // 팔: 어깨에서 손목까지 가늘어지는 소매. ang 0 이면 똑바로 아래, + 면 앞(오른쪽)으로 흔든다. 손목 자리를 돌려준다
  const ARM = u * 0.5;
  // 팔: 어깨→팔꿈치→손목 두 마디 소매. ang 0 이면 똑바로 아래, + 면 앞(오른쪽)으로. bend 는 팔꿈치 굽힘. 손 자리를 돌려준다
  const arm = (sx, sy, ang, col, bend = 0) => {
    const L = ARM / 2, ex = sx + Math.sin(ang) * L, ey = sy + Math.cos(ang) * L, a2 = ang + bend, wx = ex + Math.sin(a2) * L, wy = ey + Math.cos(a2) * L;
    const w1 = u * 0.21, w2 = u * 0.17;
    g.lineCap = "round"; g.lineJoin = "round"; g.strokeStyle = THEME.ink;
    g.lineWidth = w1 + lw * 2; g.beginPath(); g.moveTo(sx, sy); g.lineTo(ex, ey); g.stroke();
    g.lineWidth = w2 + lw * 2; g.beginPath(); g.moveTo(ex, ey); g.lineTo(wx, wy); g.stroke();
    g.strokeStyle = col;
    g.lineWidth = w1; g.beginPath(); g.moveTo(sx, sy); g.lineTo(ex, ey); g.stroke();
    g.lineWidth = w2; g.beginPath(); g.moveTo(ex, ey); g.lineTo(wx, wy); g.stroke();
    g.strokeStyle = "rgba(43,29,20,0.2)"; g.lineWidth = w2 * 0.35; g.beginPath(); g.moveTo(sx + w1 * 0.3, sy + u * 0.03); g.lineTo(ex + w1 * 0.3, ey); g.lineTo(wx + w2 * 0.3, wy); g.stroke();   // 그늘 쪽
    g.strokeStyle = "rgba(255,250,235,0.25)"; g.lineWidth = w2 * 0.22; g.beginPath(); g.moveTo(sx - w1 * 0.28, sy + u * 0.03); g.lineTo(ex - w1 * 0.28, ey); g.stroke();   // 빛 받는 쪽
    return [wx + Math.sin(a2) * u * 0.07, wy + Math.cos(a2) * u * 0.07];
  };
  const hand = (x0, y0, col) => inked(g, col || skin, lw * 0.7, (c) => { c.ellipse(x0, y0, u * 0.085, u * 0.095, 0, 0, TAU); });
  const armSwing = step * u * 0.08, swA = step * 0.5;
  if (d === "side") { const [bx, by] = arm(-u * 0.04, bodyTop + u * 0.12, -swA, shirtD, 0.35); hand(bx, by, shade(skin, -0.12)); }
  if (d === "back" && flags & 4) (flags & 65536 ? drawFlash : drawTorch)(g, u * 0.36, bodyTop + u * 0.5, u, now, lw);

  // 몸통
  // 목
  if (!downed || sleeping) inked(g, shade(skin, -0.1), lw * 0.8, (c) => rrect(c, (d === "side" ? u * 0.02 : 0) - u * 0.08, headY + headR * 0.55, u * 0.16, bodyTop - headY - headR * 0.45, u * 0.05));
  inked(g, shirt, lw, (c) => {
    // 둥근 어깨에서 허리로 살짝 좁아졌다가 옷자락이 엉덩이를 덮는다 (멀리서도 씩씩해 보이게)
    const side = d === "side", w = side ? 0.24 : 0.28, hem = side ? 0.26 : 0.31, sh = side ? 0.27 : 0.36, wy = bodyTop + (bodyBot - bodyTop) * 0.62;
    c.moveTo(-u * hem, bodyBot); c.quadraticCurveTo(-u * w * 0.98, wy + u * 0.05, -u * w, wy);
    c.quadraticCurveTo(-u * sh * 1.02, bodyTop + u * 0.3, -u * sh, bodyTop + u * 0.12);
    c.quadraticCurveTo(-u * sh * 0.95, bodyTop - u * 0.02, -u * sh * 0.45, bodyTop - u * 0.03);
    c.quadraticCurveTo(0, bodyTop - u * 0.05, u * sh * 0.45, bodyTop - u * 0.03);
    c.quadraticCurveTo(u * sh * 0.95, bodyTop - u * 0.02, u * sh, bodyTop + u * 0.12);
    c.quadraticCurveTo(u * sh * 1.02, bodyTop + u * 0.3, u * w, wy);
    c.quadraticCurveTo(u * w * 0.98, wy + u * 0.05, u * hem, bodyBot); c.quadraticCurveTo(0, bodyBot + u * 0.07, -u * hem, bodyBot);
  });
  // 옷 주름과 목둘레: 손으로 그은 몇 가닥 (입체감)
  g.strokeStyle = "rgba(43,29,20,0.28)"; g.lineWidth = Math.max(1, lw * 0.45); g.lineCap = "round"; g.beginPath();
  if (d === "front") { g.moveTo(-u * 0.12, bodyTop - u * 0.01); g.quadraticCurveTo(0, bodyTop + u * 0.1, u * 0.12, bodyTop - u * 0.01); g.moveTo(u * 0.17, bodyBot - u * 0.2); g.quadraticCurveTo(u * 0.2, bodyBot - u * 0.1, u * 0.15, bodyBot - u * 0.02); }
  else if (d === "side") { g.moveTo(u * 0.06, bodyBot - u * 0.24); g.quadraticCurveTo(u * 0.12, bodyBot - u * 0.12, u * 0.08, bodyBot - u * 0.02); }
  else { g.moveTo(0, bodyTop + u * 0.15); g.lineTo(0, bodyBot - u * 0.1); }
  g.stroke();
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
  // 목 아래 그늘: 머리가 몸 위에 드리운 한 겹 그림자 (입체감)
  if (!downed) { g.fillStyle = "rgba(43,29,20,0.18)"; g.beginPath(); g.ellipse(d === "side" ? u * 0.02 : 0, bodyTop + u * 0.1, u * 0.24, u * 0.08, 0, 0, TAU); g.fill(); }
  drawBodyGear(g, u, lw, d, has, look, bodyTop, bodyBot, now, flags);
  if (d === "back") backGear();
  if (look.acc === "glasses" && d !== "front") { // 후드
    inked(g, shade(shirt, 0.12), lw, (c) => c.ellipse(d === "side" ? -u * 0.22 : 0, bodyTop + u * 0.04, u * 0.24, u * 0.13, 0, 0, TAU));
  }

  // 팔 (앞쪽)
  let hx, hy;
  if (d === "side") [hx, hy] = arm(u * 0.03, bodyTop + u * 0.12, swA * 0.9 + 0.05, shirt, working ? 1.1 : 0.35 + Math.max(0, swA) * 0.6);
  else {
    const [lx, ly] = arm(-u * 0.32, bodyTop + u * 0.12, -0.2, shirt, 0.22 + swA * 0.15); hand(lx, ly + armSwing * 0.5);
    [hx, hy] = arm(u * 0.32, bodyTop + u * 0.12, 0.2, shirt, -0.22 + swA * 0.15 - (working ? 0.5 : 0)); hy -= armSwing * 0.5;
  }
  hy += workBob;
  if (has("털장갑") && S.wx && S.wx.season === "겨울") { blob(g, hx, hy, u * 0.11, u * 0.12, "#9a6a3c", lw * 0.7); g.fillStyle = "#f1e6cf"; g.fillRect(hx - u * 0.1, hy - u * 0.12, u * 0.2, u * 0.05); }   // 털장갑: 겨울엔 벙어리장갑 낀 손
  else hand(hx, hy);
  if (has("nails") && d !== "back" && !(has("털장갑") && S.wx && S.wx.season === "겨울")) {   // 봉숭아물(205장): 손끝 손톱이 붉다
    g.fillStyle = "#d8432f";
    for (let k = -1; k <= 1; k++) { g.beginPath(); g.ellipse(hx + k * u * 0.045, hy + u * 0.065 - Math.abs(k) * u * 0.012, u * 0.028, u * 0.024, 0, 0, Math.PI * 2); g.fill(); }
    g.fillStyle = "rgba(255,210,190,0.7)"; g.beginPath(); g.arc(hx - u * 0.05, hy + u * 0.055, u * 0.007, 0, Math.PI * 2); g.fill();
  }
  if (d !== "back" && flags & 4) (flags & 65536 ? drawFlash : drawTorch)(g, hx, hy, u, now, lw);
  if (flags & 8) { inked(g, "#20262c", lw * 0.6, (c) => rrect(c, hx - u * 0.07, hy - u * 0.2, u * 0.14, u * 0.22, u * 0.03)); g.fillStyle = "#dff2ff"; g.fillRect(hx - u * 0.04, hy - u * 0.17, u * 0.08, u * 0.12); }

  if (sleeping && flags & 262144) {   // 침낭 (380장): 솜 누빈 쪽빛 자루가 발끝부터 턱까지 덮는다
    inked(g, "#3f6f8f", lw, (c) => { c.moveTo(-u * 0.42, u * 0.06); c.quadraticCurveTo(-u * 0.5, bodyTop - u * 0.05, -u * 0.38, headY + headR * 0.75); c.quadraticCurveTo(0, headY + headR * 0.45, u * 0.38, headY + headR * 0.75); c.quadraticCurveTo(u * 0.5, bodyTop - u * 0.05, u * 0.42, u * 0.06); c.quadraticCurveTo(0, u * 0.2, -u * 0.42, u * 0.06); });
    g.strokeStyle = "rgba(20,40,60,0.45)"; g.lineWidth = Math.max(1, lw * 0.5);
    g.beginPath(); for (const k of [0.25, 0.5, 0.75]) { const yy = u * 0.06 + (headY + headR * 0.7 - u * 0.06) * k; g.moveTo(-u * 0.44, yy); g.quadraticCurveTo(0, yy + u * 0.07, u * 0.44, yy); } g.stroke();   // 누빈 솔기
    g.fillStyle = "#8a5a32"; g.beginPath(); g.ellipse(0, u * 0.1, u * 0.36, u * 0.08, 0, 0, TAU); g.fill();   // 가죽 바닥
    g.fillStyle = "rgba(255,255,255,0.18)"; g.beginPath(); g.ellipse(-u * 0.2, bodyTop, u * 0.08, u * 0.3, 0, 0, TAU); g.fill();
  }
  // 머리
  if (d === "back") {
    for (const s of [-1, 1]) blob(g, s * headR * 0.98, headY + headR * 0.12, headR * 0.15, headR * 0.2, shade(skin, -0.08), lw * 0.7);   // 귀
    blob(g, 0, headY, headR, headR * 0.96, skin, lw);
    drawHair(g, hstyle, d, headY, headR, hair, lw, id, look);
  } else {
    if (hstyle === "ponytail") drawHair(g, "ponytail-tail", d, headY, headR, hair, lw, id, look);
    const R = headR, cx = d === "side" ? u * 0.04 : 0;
    if (d !== "side") for (const s of [-1, 1]) { blob(g, cx + s * R * 0.98, headY + R * 0.14, R * 0.16, R * 0.21, skin, lw * 0.7); g.fillStyle = "rgba(170,90,70,0.35)"; g.beginPath(); g.ellipse(cx + s * R * 1.0, headY + R * 0.16, R * 0.06, R * 0.1, 0, 0, TAU); g.fill(); }   // 귀
    inked(g, skin, lw, (c) => {
      if (d === "side") {   // 옆얼굴: 둥근 뒤통수, 앞으로 나온 코와 턱
        c.moveTo(cx, headY - R * 0.98); c.bezierCurveTo(cx + R * 0.82, headY - R * 0.98, cx + R * 1.02, headY - R * 0.45, cx + R * 1.0, headY + R * 0.05);
        c.quadraticCurveTo(cx + R * 1.17, headY + R * 0.24, cx + R * 0.99, headY + R * 0.36);
        c.quadraticCurveTo(cx + R * 0.96, headY + R * 0.9, cx + R * 0.35, headY + R * 0.96);
        c.bezierCurveTo(cx - R * 0.3, headY + R * 1.0, cx - R * 1.04, headY + R * 0.62, cx - R * 1.0, headY - R * 0.05);
        c.bezierCurveTo(cx - R * 0.98, headY - R * 0.8, cx - R * 0.6, headY - R * 0.98, cx, headY - R * 0.98);
      } else {   // 앞얼굴: 볼이 통통하고 턱이 둥근 달걀꼴
        c.moveTo(cx, headY - R * 0.98); c.bezierCurveTo(cx + R * 1.1, headY - R * 0.98, cx + R * 1.1, headY + R * 0.5, cx + R * 0.6, headY + R * 0.86);
        c.quadraticCurveTo(cx, headY + R * 1.12, cx - R * 0.6, headY + R * 0.86); c.bezierCurveTo(cx - R * 1.1, headY + R * 0.5, cx - R * 1.1, headY - R * 0.98, cx, headY - R * 0.98);
      }
    });
    drawHair(g, hstyle, d, headY, headR, hair, lw, id, look);
    if (d === "side" && hstyle !== "bob" && hstyle !== "ponytail") { g.fillStyle = shade(skin, -0.1); g.beginPath(); g.ellipse(cx - R * 0.4, headY + R * 0.3, R * 0.12, R * 0.17, 0.2, 0, TAU); g.fill(); g.strokeStyle = "rgba(120,60,40,0.55)"; g.lineWidth = Math.max(1, lw * 0.4); g.beginPath(); g.arc(cx - R * 0.4, headY + R * 0.3, R * 0.13, Math.PI * 0.6, Math.PI * 1.45); g.stroke(); }   // 옆에서 보이는 귀
    if (!downed) {   // 코: 앞에서는 작은 콧망울 그늘
      g.strokeStyle = "rgba(120,60,40,0.55)"; g.lineWidth = Math.max(1, lw * 0.45); g.lineCap = "round"; g.beginPath();
      if (d === "front") { g.moveTo(-R * 0.06, headY + R * 0.5); g.quadraticCurveTo(0, headY + R * 0.56, R * 0.07, headY + R * 0.48); }
      g.stroke();
    }
    // 얼굴
    const fx = d === "side" ? headR * 0.45 : 0, eyeY = headY + headR * 0.15;
    if (look.beard) { // 수염: 턱을 따라 짧게 다듬은 턱수염과 팔자 콧수염 (얼굴은 가리지 않는다)
      const R = headR, side = d === "side", bx = side ? R * 0.62 : 0, bc = shade(hair, 0.1);
      inked(g, bc, lw * 0.6, (c) => {
        if (side) { c.moveTo(R * 0.05, headY + R * 0.35); c.quadraticCurveTo(R * 0.2, headY + R * 0.95, R * 0.55, headY + R * 1.02); c.quadraticCurveTo(R * 0.95, headY + R * 0.98, R * 1.0, headY + R * 0.62); c.quadraticCurveTo(R * 0.6, headY + R * 0.82, R * 0.3, headY + R * 0.5); c.closePath(); }
        else { c.moveTo(-R * 0.82, headY + R * 0.3); c.quadraticCurveTo(-R * 0.7, headY + R * 0.95, 0, headY + R * 1.12); c.quadraticCurveTo(R * 0.7, headY + R * 0.95, R * 0.82, headY + R * 0.3); c.quadraticCurveTo(R * 0.55, headY + R * 0.78, 0, headY + R * 0.86); c.quadraticCurveTo(-R * 0.55, headY + R * 0.78, -R * 0.82, headY + R * 0.3); c.closePath(); }
      });
      // 팔자 콧수염
      g.fillStyle = bc; g.strokeStyle = THEME.ink; g.lineWidth = Math.max(1, lw * 0.45);
      for (const sgn of side ? [1] : [-1, 1]) { const mx0 = bx + (side ? R * 0.15 : 0); g.beginPath(); g.moveTo(mx0, headY + R * 0.6); g.quadraticCurveTo(mx0 + sgn * R * 0.22, headY + R * 0.52, mx0 + sgn * R * 0.34, headY + R * 0.66); g.quadraticCurveTo(mx0 + sgn * R * 0.18, headY + R * 0.7, mx0, headY + R * 0.68); g.closePath(); g.fill(); g.stroke(); }
    }
    drawFace(g, downed ? (sleeping ? "sleep" : "down") : mood, d, fx, eyeY, headR, u, lw, now, id);
    if (has("eosahwa") && !has("tal")) {   // 796장 백일장 장원: 머리 뒤로 휘어 늘어진 대오리에 종이꽃 (어사화)
      const hx = (d === "side" ? -headR * 0.2 : headR * 0.1), hy = headY - headR * 0.95, sw = Math.sin(now / 700 + id) * headR * 0.08;
      g.strokeStyle = "#6a8a3a"; g.lineWidth = lw * 1.3; g.beginPath(); g.moveTo(hx, hy); g.quadraticCurveTo(hx - headR * 0.6, hy - headR * 2.6, hx - headR * 2.0 + sw, hy + headR * 0.6); g.stroke();
      const cols = ["#e8505a", "#f2c84b", "#7aa8e8", "#f0f0f0", "#e8505a"];
      for (let k = 0; k < 5; k++) { const f = (k + 1.5) / 6.5, px = hx + (-headR * 0.6) * 2 * f * (1 - f) + (-headR * 2.0 + sw) * f * f, py = hy + (-headR * 2.6) * 2 * f * (1 - f) + headR * 0.6 * f * f; inked(g, cols[k], lw * 0.5, (c) => c.arc(px, py, headR * 0.2, 0, TAU)); }
    }
    if (has("hwangap")) {   // 환갑잔치 (290장): 머리 위 붉은 꽃 한 송이와 초록 잎
      const hx = (d === "side" ? headR * 0.1 : headR * 0.45), hy = headY - headR * 0.85;
      g.fillStyle = "#5f8f3a"; g.beginPath(); g.ellipse(hx - headR * 0.22, hy + headR * 0.08, headR * 0.2, headR * 0.08, -0.5, 0, TAU); g.fill();
      for (let k = 0; k < 5; k++) { const a = k / 5 * TAU + now / 4000; inked(g, "#d8423a", lw * 0.5, (c) => c.ellipse(hx + Math.cos(a) * headR * 0.13, hy + Math.sin(a) * headR * 0.13, headR * 0.12, headR * 0.09, a, 0, TAU)); }
      g.fillStyle = "#f2c84b"; g.beginPath(); g.arc(hx, hy, headR * 0.07, 0, TAU); g.fill();
    }
    if (has("안경") && look.acc !== "glasses" && !has("tal") && d !== "back") {   // 안경 (370장): 동그란 쇠테 유리알 둘과 콧등 다리, 옆모습이면 알 하나와 귀로 가는 다리
      g.strokeStyle = "#3a3632"; g.lineWidth = Math.max(1, lw * 0.55); g.fillStyle = "rgba(200,230,240,0.25)";
      const eyes = d === "side" ? [fx + headR * 0.25] : [fx - headR * 0.36, fx + headR * 0.36];
      for (const ex of eyes) { g.beginPath(); g.arc(ex, eyeY, headR * 0.24, 0, TAU); g.fill(); g.stroke(); }
      g.beginPath();
      if (d === "side") { g.moveTo(eyes[0] - headR * 0.24, eyeY); g.lineTo(eyes[0] - headR * 0.8, eyeY - headR * 0.08); }
      else { g.moveTo(eyes[0] + headR * 0.24, eyeY); g.quadraticCurveTo(0, eyeY - headR * 0.1, eyes[1] - headR * 0.24, eyeY); }
      g.stroke();
      g.strokeStyle = "rgba(255,255,255,0.7)"; g.lineWidth = Math.max(1, lw * 0.35); for (const ex of eyes) { g.beginPath(); g.arc(ex, eyeY, headR * 0.15, -2.4, -1.7); g.stroke(); }
    }
    if (has("brow") && d !== "back") {   // 그믐밤에 자서 하얗게 센 눈썹 (280장)
      g.strokeStyle = "#f4f2ec"; g.lineWidth = Math.max(1.5, u * 0.06); g.lineCap = "round";
      for (const ex of d === "side" ? [fx + headR * 0.25] : [fx - headR * 0.36, fx + headR * 0.36]) { g.beginPath(); g.moveTo(ex - headR * 0.2, eyeY - headR * 0.3); g.quadraticCurveTo(ex, eyeY - headR * 0.44, ex + headR * 0.2, eyeY - headR * 0.3); g.stroke(); }
    }
    if (has("nbg") && d !== "back") {   // 777장 눈병: 시뻘건 흰자위와 부은 눈두덩, 눈곱
      for (const ex of d === "side" ? [fx + headR * 0.25] : [fx - headR * 0.36, fx + headR * 0.36]) {
        g.fillStyle = "rgba(220,40,40,0.55)"; g.beginPath(); g.ellipse(ex, eyeY, headR * 0.2, headR * 0.15, 0, 0, TAU); g.fill();
        g.strokeStyle = "rgba(170,30,30,0.7)"; g.lineWidth = Math.max(1, u * 0.035); g.beginPath(); g.arc(ex, eyeY + headR * 0.02, headR * 0.21, Math.PI * 0.15, Math.PI * 0.85); g.stroke();
        g.fillStyle = "#e8d890"; g.beginPath(); g.arc(ex - headR * 0.16, eyeY + headR * 0.06, headR * 0.05, 0, TAU); g.fill();
      }
    }
    if (has("soot") && d !== "back") {   // 구운 콩 까먹은 숯검정 입가 (282장): 입 둘레 검댕과 볼에 손가락 자국
      const mx = d === "side" ? fx + u * 0.02 : 0, my = eyeY + u * 0.2;
      g.fillStyle = "rgba(38,32,28,0.62)"; g.beginPath(); g.ellipse(mx, my + u * 0.015, u * (d === "side" ? 0.1 : 0.16), u * 0.08, 0, 0, TAU); g.fill();
      g.strokeStyle = "rgba(38,32,28,0.5)"; g.lineWidth = Math.max(1, u * 0.035); g.lineCap = "round";
      for (const cx of d === "side" ? [fx + headR * 0.05] : [fx - headR * 0.5]) { g.beginPath(); g.moveTo(cx - headR * 0.12, eyeY + headR * 0.32); g.lineTo(cx + headR * 0.14, eyeY + headR * 0.38); g.stroke(); }
    }
    if (has("odi") && d !== "back") {   // 오디 물든 입가 (264장): 입 둘레 보랏빛 얼룩과 턱에 몇 방울
      const mx = d === "side" ? fx + u * 0.02 : 0, my = eyeY + u * 0.2;
      g.fillStyle = "rgba(112,28,104,0.68)"; g.beginPath(); g.ellipse(mx, my + u * 0.01, u * (d === "side" ? 0.09 : 0.14), u * 0.075, 0, 0, TAU); g.fill();
      g.fillStyle = "rgba(70,20,66,0.6)"; for (const [ox, oy, rr] of [[-0.06, 0.09, 0.022], [0.04, 0.11, 0.018], [0.09, 0.05, 0.014]]) { g.beginPath(); g.arc(mx + ox * u * (d === "side" ? 0.5 : 1), my + oy * u, rr * u, 0, TAU); g.fill(); }
    }
    if (has("tal") && d !== "back") {   // 탈: 얼굴을 덮는 붉은 웃는 나무 탈 (초승달 눈, 함지박 입, 볼연지)
      const mx = d === "side" ? headR * 0.3 : 0, mw = d === "side" ? headR * 0.72 : headR * 0.95;
      inked(g, "#e9d2b0", lw * 0.9, (c) => c.ellipse(mx, headY + headR * 0.12, mw, headR * 1.02, 0, 0, TAU));
      g.fillStyle = "#d0533f"; for (const cx of d === "side" ? [mx + mw * 0.35] : [mx - mw * 0.55, mx + mw * 0.55]) { g.beginPath(); g.ellipse(cx, headY + headR * 0.45, headR * 0.18, headR * 0.12, 0, 0, TAU); g.fill(); }
      g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.9; g.lineCap = "round";
      for (const ex of d === "side" ? [mx + mw * 0.3] : [mx - mw * 0.4, mx + mw * 0.4]) { g.beginPath(); g.arc(ex, headY + headR * 0.12, headR * 0.17, Math.PI * 1.1, Math.PI * 1.9); g.stroke(); g.beginPath(); g.arc(ex, headY - headR * 0.22, headR * 0.2, Math.PI * 1.15, Math.PI * 1.85); g.stroke(); }
      g.fillStyle = "#5a2418"; g.beginPath(); g.arc(mx + (d === "side" ? mw * 0.2 : 0), headY + headR * 0.55, headR * (d === "side" ? 0.25 : 0.42), 0.1, Math.PI - 0.1); g.closePath(); g.fill(); g.stroke();
    }
    if (look.acc === "glasses") {
      g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.7; g.beginPath();
      if (d === "side") g.arc(fx + u * 0.04, eyeY, u * 0.1, 0, TAU);
      else { g.arc(-u * 0.13, eyeY, u * 0.1, 0, TAU); g.moveTo(u * 0.23, eyeY); g.arc(u * 0.13, eyeY, u * 0.1, 0, TAU); g.moveTo(-u * 0.03, eyeY); g.lineTo(u * 0.03, eyeY); }
      g.stroke();
    }
    if (has("gamau") && !downed) {   // 가마우지 (294장): 매와 반대 어깨에 앉은 검은 물새, 갈고리 부리와 초록 눈, 목에 맨 끈
      const s = d === "side" ? 1 : -1, k = headR * 1.4, hx = -s * headR * 1.45, hy = headY + headR * 0.6, bob = Math.sin(now / 650 + id * 3) * k * 0.04;
      inked(g, "#1f2326", lw * 0.7, (c) => { c.moveTo(hx - s * k * 0.05, hy + bob + k * 0.4); c.lineTo(hx - s * k * 0.3, hy + bob + k * 0.85); c.lineTo(hx + s * k * 0.1, hy + bob + k * 0.5); c.closePath(); });
      inked(g, "#2a2f33", lw * 0.8, (c) => c.ellipse(hx, hy + bob, k * 0.3, k * 0.5, s * 0.2, 0, TAU));
      inked(g, "#2a2f33", lw * 0.7, (c) => { c.moveTo(hx + s * k * 0.05, hy + bob - k * 0.3); c.quadraticCurveTo(hx + s * k * 0.12, hy + bob - k * 0.7, hx + s * k * 0.05, hy + bob - k * 0.82); c.lineTo(hx - s * k * 0.12, hy + bob - k * 0.78); c.quadraticCurveTo(hx - s * k * 0.08, hy + bob - k * 0.5, hx - s * k * 0.15, hy + bob - k * 0.25); c.closePath(); });
      inked(g, "#e0b040", lw * 0.5, (c) => { c.moveTo(hx + s * k * 0.05, hy + bob - k * 0.82); c.lineTo(hx + s * k * 0.4, hy + bob - k * 0.76); c.quadraticCurveTo(hx + s * k * 0.44, hy + bob - k * 0.7, hx + s * k * 0.38, hy + bob - k * 0.68); c.lineTo(hx + s * k * 0.06, hy + bob - k * 0.7); c.closePath(); });
      g.fillStyle = "#7fd0a8"; g.beginPath(); g.arc(hx + s * k * 0.0, hy + bob - k * 0.76, k * 0.05, 0, TAU); g.fill();
      g.strokeStyle = "#c8a060"; g.lineWidth = lw * 0.7; g.beginPath(); g.ellipse(hx - s * k * 0.02, hy + bob - k * 0.45, k * 0.14, k * 0.05, 0, 0, TAU); g.stroke();
    }
    if (has("hawk") && !downed) {   // 매: 어깨 위 장갑에 앉은 갈색 매 (흰 가슴 줄무늬, 노란 부리, 꼬리깃)
      const s = d === "side" ? -1 : 1, k = headR * 1.55, hx = -s * headR * 1.5, hy = headY + headR * 0.55, bob = Math.sin(now / 700 + id) * k * 0.04;
      inked(g, "#4a3420", lw * 0.7, (c) => { c.moveTo(hx - s * k * 0.1, hy + bob + k * 0.45); c.lineTo(hx - s * k * 0.28, hy + bob + k * 0.95); c.lineTo(hx + s * k * 0.12, hy + bob + k * 0.55); c.closePath(); });
      inked(g, "#7a5a3a", lw * 0.8, (c) => c.ellipse(hx, hy + bob, k * 0.36, k * 0.52, s * 0.15, 0, TAU));
      g.fillStyle = "#efe4cc"; g.beginPath(); g.ellipse(hx + s * k * 0.08, hy + bob + k * 0.1, k * 0.18, k * 0.32, 0, 0, TAU); g.fill();
      g.strokeStyle = "#7a5a3a"; g.lineWidth = lw * 0.45; for (let i = 0; i < 3; i++) { g.beginPath(); g.moveTo(hx + s * k * (0.0), hy + bob + k * (i * 0.13 - 0.02)); g.lineTo(hx + s * k * 0.16, hy + bob + k * (i * 0.13 + 0.01)); g.stroke(); }
      inked(g, "#5e432a", lw * 0.6, (c) => { c.moveTo(hx - s * k * 0.05, hy + bob - k * 0.3); c.quadraticCurveTo(hx - s * k * 0.45, hy + bob, hx - s * k * 0.2, hy + bob + k * 0.4); c.quadraticCurveTo(hx - s * k * 0.1, hy + bob, hx - s * k * 0.05, hy + bob - k * 0.3); });   // 접은 날개
      inked(g, "#5e432a", lw * 0.8, (c) => c.arc(hx + s * k * 0.05, hy + bob - k * 0.55, k * 0.24, 0, TAU));
      inked(g, "#e2b23a", lw * 0.5, (c) => { c.moveTo(hx + s * k * 0.25, hy + bob - k * 0.62); c.quadraticCurveTo(hx + s * k * 0.46, hy + bob - k * 0.6, hx + s * k * 0.4, hy + bob - k * 0.44); c.lineTo(hx + s * k * 0.24, hy + bob - k * 0.47); c.closePath(); });
      g.fillStyle = "#f5d76e"; g.beginPath(); g.arc(hx + s * k * 0.13, hy + bob - k * 0.6, k * 0.075, 0, TAU); g.fill();
      g.fillStyle = THEME.ink; g.beginPath(); g.arc(hx + s * k * 0.14, hy + bob - k * 0.6, k * 0.04, 0, TAU); g.fill();
      g.strokeStyle = "#e2b23a"; g.lineWidth = lw * 0.5; g.beginPath(); g.moveTo(hx - k * 0.08, hy + bob + k * 0.5); g.lineTo(hx - k * 0.1, hy + bob + k * 0.6); g.moveTo(hx + k * 0.08, hy + bob + k * 0.5); g.lineTo(hx + k * 0.1, hy + bob + k * 0.6); g.stroke();
    }
    if (has("수건") && !has("tal") && d !== "back") {   // 수건: 코와 입을 가린 누런 삼베, 뒤로 묶은 매듭 끝이 바람에 날린다
      const mx = d === "side" ? headR * 0.35 : 0, mw = d === "side" ? headR * 0.7 : headR * 0.98, my = headY + headR * 0.42;
      inked(g, "#e8dcc0", lw * 0.8, (c) => { c.moveTo(mx - mw, my - headR * 0.3); c.quadraticCurveTo(mx, my - headR * 0.42, mx + mw, my - headR * 0.3); c.lineTo(mx + mw * 0.85, my + headR * 0.3); c.quadraticCurveTo(mx, my + headR * 0.62, mx - mw * 0.85, my + headR * 0.3); c.closePath(); });
      g.strokeStyle = "rgba(150,120,80,0.6)"; g.lineWidth = lw * 0.4; g.beginPath(); g.moveTo(mx - mw * 0.8, my - headR * 0.05); g.quadraticCurveTo(mx, my + headR * 0.05, mx + mw * 0.8, my - headR * 0.05); g.stroke();
      if (S.wx && S.wx.dust) { const fl = Math.sin(now / 150 + id) * headR * 0.15, sx = d === "side" ? -1 : 1; inked(g, "#e8dcc0", lw * 0.6, (c) => { c.moveTo(-sx * mw, my - headR * 0.2); c.quadraticCurveTo(-sx * (mw + headR * 0.5), my - headR * 0.1 + fl, -sx * (mw + headR * 0.75), my + headR * 0.15 + fl); c.lineTo(-sx * (mw + headR * 0.45), my + headR * 0.2); c.closePath(); }); }
    }
    if (has("물안경") && !has("tal") && !has("방독면") && d !== "back") {   // 물안경 (410장): 이마 위로 올려 쓴 동그란 유리 둘
      const sd = d === "side", gy = headY - headR * 0.62;
      g.strokeStyle = "#6b4a2a"; g.lineWidth = lw * 0.7; g.beginPath(); g.ellipse(0, gy, headR * 1.02, headR * 0.3, 0, Math.PI * 1.05, Math.PI * 1.95, true); g.stroke();
      for (const ex of sd ? [headR * 0.45] : [-headR * 0.36, headR * 0.36]) { inked(g, "#9ad0e0", lw * 0.6, (cc) => cc.ellipse(ex, gy, headR * 0.27, headR * 0.21, 0, 0, TAU)); g.fillStyle = "rgba(255,255,255,0.7)"; g.beginPath(); g.arc(ex - headR * 0.08, gy - headR * 0.06, headR * 0.06, 0, TAU); g.fill(); }
    }
    if (has("방독면") && !has("tal") && d !== "back") {   // 방독면 (406장): 가죽 얼굴 덮개, 유리 눈알 둘, 입 앞 숯 통
      const sd = d === "side", mx = sd ? headR * 0.3 : 0, mw = sd ? headR * 0.75 : headR * 0.95;
      inked(g, "#6b5a45", lw * 0.8, (c) => c.ellipse(mx, headY + headR * 0.05, mw, headR * 0.92, 0, 0, TAU));
      for (const ex of sd ? [mx + headR * 0.3] : [-headR * 0.38, headR * 0.38]) { inked(g, "#cfe6ee", lw * 0.7, (c) => c.arc(ex, headY - headR * 0.18, headR * 0.26, 0, TAU)); g.fillStyle = "rgba(255,255,255,0.7)"; g.beginPath(); g.arc(ex - headR * 0.08, headY - headR * 0.26, headR * 0.07, 0, TAU); g.fill(); }
      const cx = sd ? mx + headR * 0.55 : 0, cy = headY + headR * 0.55;
      inked(g, "#8a8f94", lw * 0.8, (c) => sd ? c.ellipse(cx, cy, headR * 0.32, headR * 0.26, 0, 0, TAU) : c.ellipse(cx, cy, headR * 0.3, headR * 0.34, 0, 0, TAU));
      g.strokeStyle = "rgba(40,40,40,0.55)"; g.lineWidth = lw * 0.4; g.beginPath(); for (const k of [-0.12, 0, 0.12]) { g.moveTo(cx - headR * 0.18, cy + headR * k); g.lineTo(cx + headR * 0.18, cy + headR * k); } g.stroke();
    }
    if (has("청동 투구") && !has("tal")) {   // 청동 투구: 머리를 덮는 둥근 청동 모자, 가운데 솟은 꼭지, 가장자리 띠
      inked(g, "#b0813c", lw, (c) => { c.moveTo(-headR * 1.08, headY - headR * 0.15); c.quadraticCurveTo(-headR * 1.1, headY - headR * 1.25, 0, headY - headR * 1.28); c.quadraticCurveTo(headR * 1.1, headY - headR * 1.25, headR * 1.08, headY - headR * 0.15); c.closePath(); });
      inked(g, "#8e6428", lw * 0.7, (c) => rrect(c, -headR * 1.12, headY - headR * 0.28, headR * 2.24, headR * 0.22, headR * 0.08));
      inked(g, "#c9973e", lw * 0.6, (c) => c.ellipse(0, headY - headR * 1.3, headR * 0.14, headR * 0.2, 0, 0, TAU));
      g.fillStyle = "rgba(255,240,200,0.35)"; g.beginPath(); g.ellipse(-headR * 0.45, headY - headR * 0.85, headR * 0.18, headR * 0.3, -0.5, 0, TAU); g.fill();
    }
    if (has("안전모") && !has("tal")) {   // 안전모 (395장): 쇠 바가지에 빙 두른 챙, 가운데 솟은 등줄, 가죽 턱끈과 징
      g.strokeStyle = "#6b4a2a"; g.lineWidth = lw * 0.55; g.beginPath(); g.moveTo(-headR * 0.85, headY - headR * 0.25); g.lineTo(-headR * 0.6, headY + headR * 0.65); g.moveTo(headR * 0.85, headY - headR * 0.25); g.lineTo(headR * 0.6, headY + headR * 0.65); g.stroke();
      inked(g, "#7d858e", lw, (c) => { c.moveTo(-headR * 1.02, headY - headR * 0.3); c.quadraticCurveTo(-headR * 1.05, headY - headR * 1.38, 0, headY - headR * 1.42); c.quadraticCurveTo(headR * 1.05, headY - headR * 1.38, headR * 1.02, headY - headR * 0.3); c.closePath(); });
      inked(g, "#646c75", lw * 0.8, (c) => c.ellipse(0, headY - headR * 0.28, headR * 1.38, headR * 0.2, 0, 0, TAU));
      inked(g, "#8c949d", lw * 0.6, (c) => rrect(c, -headR * 0.12, headY - headR * 1.4, headR * 0.24, headR * 1.05, headR * 0.1));
      g.fillStyle = "#3d4248"; for (const k of [-0.7, -0.35, 0.35, 0.7]) { g.beginPath(); g.arc(k * headR, headY - headR * 0.5, headR * 0.055, 0, TAU); g.fill(); }
      g.fillStyle = "rgba(255,255,255,0.35)"; g.beginPath(); g.ellipse(-headR * 0.5, headY - headR * 0.95, headR * 0.16, headR * 0.3, -0.5, 0, TAU); g.fill();
    }
    if (has("daenggi")) {   // 761장 댕기: 땋은 머리 한 가닥 끝에 쪽빛 댕기가 나풀나풀
      const sw = Math.sin(now / 380 + id) * headR * 0.14, back = d === "back", side = d === "side";
      const x0 = back ? 0 : side ? -headR * 0.75 : headR * 0.78, y0 = headY + headR * (back ? 0.4 : 0.55);
      const x1 = back ? sw * 0.4 : side ? -headR * 0.95 + sw * 0.4 : headR * 0.95 + sw * 0.3, y1 = headY + headR * (back ? 2.2 : 1.85);
      g.strokeStyle = THEME.ink; g.lineWidth = headR * 0.3 + lw * 1.6; g.lineCap = "round"; g.beginPath(); g.moveTo(x0, y0); g.quadraticCurveTo((x0 + x1) / 2 + headR * 0.1, (y0 + y1) / 2, x1, y1); g.stroke();
      g.strokeStyle = hair; g.lineWidth = headR * 0.3; g.stroke();
      g.strokeStyle = shade(hair, -0.3); g.lineWidth = lw * 0.5; g.beginPath(); for (let k = 1; k < 5; k++) { const t = k / 5, bx = x0 + (x1 - x0) * t + headR * 0.05, by = y0 + (y1 - y0) * t; g.moveTo(bx - headR * 0.13, by - headR * 0.06); g.lineTo(bx + headR * 0.13, by + headR * 0.06); } g.stroke();
      for (const s of [-1, 1]) inked(g, "#3a6ab8", lw * 0.6, (c) => { c.moveTo(x1, y1); c.quadraticCurveTo(x1 + s * headR * 0.35 + sw, y1 + headR * 0.4, x1 + s * headR * 0.2 + sw * 1.6, y1 + headR * 0.95); c.lineTo(x1 + s * headR * 0.02 + sw * 1.4, y1 + headR * 0.85); c.quadraticCurveTo(x1 + s * headR * 0.08 + sw * 0.6, y1 + headR * 0.35, x1, y1); });
      inked(g, "#4a7ac8", lw * 0.6, (c) => c.ellipse(x1, y1, headR * 0.16, headR * 0.11, 0, 0, TAU));
    }
    if (has("bdayhat") && !has("tal") && !has("안전모") && !has("청동 투구") && !has("삿갓")) {   // 438장 생일: 줄무늬 고깔모자에 방울
      inked(g, "#f2c94c", lw * 0.8, (c) => { c.moveTo(-headR * 0.55, headY - headR * 0.75); c.lineTo(headR * 0.15, headY - headR * 2.1); c.lineTo(headR * 0.6, headY - headR * 0.7); c.closePath(); });
      g.strokeStyle = "#e05a7a"; g.lineWidth = lw * 0.7; g.beginPath(); g.moveTo(-headR * 0.3, headY - headR * 1.1); g.lineTo(headR * 0.48, headY - headR * 1.05); g.moveTo(-headR * 0.05, headY - headR * 1.5); g.lineTo(headR * 0.36, headY - headR * 1.47); g.stroke();
      g.fillStyle = "#4fa3e0"; g.beginPath(); g.arc(headR * 0.15, headY - headR * 2.15, headR * 0.16, 0, TAU); g.fill();
    }
    if (has("삿갓") && !has("tal")) {   // 삿갓: 머리보다 훨씬 넓은 납작한 고깔, 풀잎 결, 턱끈
      g.strokeStyle = "#6b4a2a"; g.lineWidth = lw * 0.5; g.beginPath(); g.moveTo(-headR * 0.75, headY - headR * 0.3); g.lineTo(-headR * 0.55, headY + headR * 0.7); g.moveTo(headR * 0.75, headY - headR * 0.3); g.lineTo(headR * 0.55, headY + headR * 0.7); g.stroke();
      inked(g, "#cfae6a", lw, (c) => { c.moveTo(-headR * 1.85, headY - headR * 0.35); c.quadraticCurveTo(-headR * 0.6, headY - headR * 1.05, 0, headY - headR * 1.75); c.quadraticCurveTo(headR * 0.6, headY - headR * 1.05, headR * 1.85, headY - headR * 0.35); c.quadraticCurveTo(0, headY - headR * 0.12, -headR * 1.85, headY - headR * 0.35); c.closePath(); });
      g.strokeStyle = "rgba(120,85,40,0.55)"; g.lineWidth = lw * 0.45; g.beginPath(); for (let i = -3; i <= 3; i++) { g.moveTo(0, headY - headR * 1.7); g.lineTo(i * headR * 0.52, headY - headR * (0.3 + Math.abs(i) * 0.02)); } g.stroke();
    }
    if (look.hat === "gat") {   // 갓: 검은 말총 갓, 넓은 챙과 높은 원통 모자, 갓끈
      g.strokeStyle = "#1c1a16"; g.lineWidth = lw * 0.5; g.beginPath(); g.moveTo(-headR * 0.7, headY - headR * 0.35); g.lineTo(-headR * 0.45, headY + headR * 0.85); g.moveTo(headR * 0.7, headY - headR * 0.35); g.lineTo(headR * 0.45, headY + headR * 0.85); g.stroke();
      g.save(); g.globalAlpha = 0.85; inked(g, "#1c1a16", lw, (c) => c.ellipse(0, headY - headR * 0.62, headR * 1.7, headR * 0.32, 0, 0, TAU)); g.restore();
      inked(g, "#24211c", lw, (c) => { c.moveTo(-headR * 0.5, headY - headR * 0.6); c.lineTo(-headR * 0.45, headY - headR * 1.55); c.quadraticCurveTo(0, headY - headR * 1.68, headR * 0.45, headY - headR * 1.55); c.lineTo(headR * 0.5, headY - headR * 0.6); c.closePath(); });
      g.strokeStyle = "rgba(255,255,255,0.25)"; g.lineWidth = lw * 0.4; g.beginPath(); g.moveTo(-headR * 0.3, headY - headR * 0.75); g.lineTo(-headR * 0.28, headY - headR * 1.45); g.stroke();
    } else if (look.hat === "bundle") {   // 머리에 인 보따리: 똬리 위에 매듭 진 보자기
      inked(g, "#e8dcc0", lw * 0.7, (c) => c.ellipse(0, headY - headR * 0.92, headR * 0.6, headR * 0.16, 0, 0, TAU));
      inked(g, look.trim || "#c0503a", lw, (c) => { c.moveTo(-headR * 0.95, headY - headR * 1.0); c.quadraticCurveTo(-headR * 1.05, headY - headR * 1.75, 0, headY - headR * 1.8); c.quadraticCurveTo(headR * 1.05, headY - headR * 1.75, headR * 0.95, headY - headR * 1.0); c.quadraticCurveTo(0, headY - headR * 0.85, -headR * 0.95, headY - headR * 1.0); });
      g.strokeStyle = "#e8c040"; g.lineWidth = lw * 0.6; g.beginPath(); g.moveTo(-headR * 0.85, headY - headR * 1.35); g.quadraticCurveTo(0, headY - headR * 1.2, headR * 0.85, headY - headR * 1.35); g.stroke();
      inked(g, look.trim || "#c0503a", lw * 0.7, (c) => { c.ellipse(-headR * 0.18, headY - headR * 1.85, headR * 0.2, headR * 0.12, -0.5, 0, TAU); c.moveTo(headR * 0.38, headY - headR * 1.85); c.ellipse(headR * 0.18, headY - headR * 1.85, headR * 0.2, headR * 0.12, 0.5, 0, TAU); });
    } else if (look.hat === "paeraengi") {   // 패랭이: 대오리로 엮은 둥근 갓에 양옆 솜방울 (보부상)
      inked(g, "#c9a664", lw, (c) => c.ellipse(0, headY - headR * 0.6, headR * 1.45, headR * 0.3, 0, 0, TAU));
      inked(g, "#c9a664", lw, (c) => { c.moveTo(-headR * 0.75, headY - headR * 0.62); c.quadraticCurveTo(-headR * 0.7, headY - headR * 1.55, 0, headY - headR * 1.55); c.quadraticCurveTo(headR * 0.7, headY - headR * 1.55, headR * 0.75, headY - headR * 0.62); c.closePath(); });
      g.strokeStyle = "rgba(120,85,35,0.55)"; g.lineWidth = lw * 0.4; g.beginPath(); for (let i = -2; i <= 2; i++) { g.moveTo(i * headR * 0.3, headY - headR * 0.65); g.lineTo(i * headR * 0.15, headY - headR * 1.5); } g.stroke();
      for (const sx of [-1, 1]) blob(g, sx * headR * 0.85, headY - headR * 0.75, headR * 0.2, headR * 0.2, "#fbfaf5", lw * 0.5);
    } else if (look.hat === "beong") {   // 벙거지: 챙 좁은 둥근 털모자 (풍물패)
      inked(g, look.hatC || "#2a2a2a", lw, (c) => { c.ellipse(0, headY - headR * 0.55, headR * 1.2, headR * 0.25, 0, 0, TAU); });
      inked(g, look.hatC || "#2a2a2a", lw, (c) => { c.moveTo(-headR * 0.85, headY - headR * 0.6); c.quadraticCurveTo(-headR * 0.8, headY - headR * 1.4, 0, headY - headR * 1.42); c.quadraticCurveTo(headR * 0.8, headY - headR * 1.4, headR * 0.85, headY - headR * 0.6); c.closePath(); });
      blob(g, 0, headY - headR * 1.45, headR * 0.14, headR * 0.12, "#f2c84b", lw * 0.5);
    } else if (look.hat === "band") {   // 머리에 질끈 동여맨 수건
      inked(g, look.trim || "#c8b890", lw * 0.7, (c) => { c.moveTo(-headR * 1.02, headY - headR * 0.25); c.quadraticCurveTo(0, headY - headR * 0.6, headR * 1.02, headY - headR * 0.25); c.lineTo(headR * 1.0, headY - headR * 0.05); c.quadraticCurveTo(0, headY - headR * 0.38, -headR * 1.0, headY - headR * 0.05); c.closePath(); });
      inked(g, look.trim || "#c8b890", lw * 0.6, (c) => { c.moveTo(headR * 0.95, headY - headR * 0.15); c.lineTo(headR * 1.45, headY - headR * 0.4 + Math.sin(now / 200) * headR * 0.1); c.lineTo(headR * 1.35, headY - headR * 0.05); c.closePath(); });
    }
    if (has("토란잎") && S.wx && (S.wx.w === "rain" || S.wx.w === "storm")) {   // 토란잎 (191장): 비 올 때 줄기를 쥐고 머리 위에 우산처럼, 빗방울이 또르르
      const lx = headR * 0.35, ly = headY - headR * 1.9, sway = Math.sin(now / 500 + id) * headR * 0.06;
      g.strokeStyle = "#6a9a3a"; g.lineWidth = lw * 0.9; g.beginPath(); g.moveTo(headR * 1.1, headY + headR * 1.6); g.quadraticCurveTo(headR * 1.0, headY - headR * 0.6, lx + sway, ly + headR * 0.2); g.stroke();
      inked(g, "#5fa64a", lw, (c) => { c.moveTo(lx + sway - headR * 2.0, ly + headR * 0.45); c.quadraticCurveTo(lx + sway - headR * 1.6, ly - headR * 0.75, lx + sway, ly - headR * 0.6); c.quadraticCurveTo(lx + sway + headR * 1.6, ly - headR * 0.75, lx + sway + headR * 2.0, ly + headR * 0.45); c.quadraticCurveTo(lx + sway + headR * 0.5, ly + headR * 0.15, lx + sway, ly + headR * 0.35); c.quadraticCurveTo(lx + sway - headR * 0.5, ly + headR * 0.15, lx + sway - headR * 2.0, ly + headR * 0.45); c.closePath(); });
      g.strokeStyle = "rgba(220,245,200,0.7)"; g.lineWidth = lw * 0.45; g.beginPath(); for (const k of [-1.4, -0.7, 0, 0.7, 1.4]) { g.moveTo(lx + sway, ly - headR * 0.1); g.lineTo(lx + sway + k * headR, ly - headR * (0.45 - Math.abs(k) * 0.12)); } g.stroke();
      g.fillStyle = "rgba(220,240,255,0.95)"; for (let k = 0; k < 3; k++) { const t = ((now / 700 + k / 3 + id * 0.1) % 1), side = k % 2 ? 1 : -1; g.beginPath(); g.arc(lx + sway + side * headR * (1.9 + t * 0.1), ly + headR * (0.45 + t * 1.6), headR * 0.12, 0, TAU); g.fill(); }
    }
    if (has("jade")) {   // 옥 귀걸이: 귓불 아래 한쪽이 트인 푸른 옥 고리
      const ears = d === "side" ? [-headR * 0.15] : [-headR * 0.98, headR * 0.98];
      for (const ex of ears) {
        const ey = headY + headR * 0.45, r = u * 0.075;
        g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.9; g.beginPath(); g.arc(ex, ey, r, -1.2, 4.3); g.stroke();
        g.strokeStyle = "#6fb59a"; g.lineWidth = lw * 0.55; g.beginPath(); g.arc(ex, ey, r, -1.2, 4.3); g.stroke();
      }
    }
  }
  if (look.band) { // 머리띠
    inked(g, look.band, lw * 0.8, (c) => { c.moveTo(-headR * 1.0, headY - headR * 0.28); c.quadraticCurveTo(0, headY - headR * 0.52, headR * 1.0, headY - headR * 0.28); c.lineTo(headR * 0.98, headY - headR * 0.05); c.quadraticCurveTo(0, headY - headR * 0.3, -headR * 0.98, headY - headR * 0.05); c.closePath(); });
    if (d === "back") { inked(g, look.band, lw * 0.7, (c) => { c.moveTo(0, headY - headR * 0.2); c.lineTo(-headR * 0.35, headY + headR * 0.4); c.lineTo(-headR * 0.1, headY + headR * 0.45); c.closePath(); }); }
  }
  // 모자 (머리에 쓴 것이 있으면 직업 모자는 벗는다)
  const capOff = has("안전모") || has("청동 투구") || has("삿갓") || has("물안경") || has("bdayhat");
  if (capOff) { /* 안전모·투구·삿갓 */ } else if (look.acc === "toque") {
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
  if (!artCtx && has("canoe")) {   // 통나무배: 몸 아래로 길쭉한 통나무 배, 물결, 노
    const t = now / 600 + id;
    g.strokeStyle = "rgba(255,255,255,0.55)"; g.lineWidth = Math.max(1, sc * 0.04);
    for (const k of [0, 1]) { g.beginPath(); g.ellipse(x, y + sc * 0.05, sc * (1.5 + k * 0.35 + Math.sin(t) * 0.05), sc * (0.35 + k * 0.1), 0, 0, Math.PI); g.stroke(); }
    inked(g, "#7a5228", lw, (c) => { c.moveTo(x - sc * 1.4, y - sc * 0.35); c.quadraticCurveTo(x, y + sc * 0.35, x + sc * 1.4, y - sc * 0.35); c.quadraticCurveTo(x, y - sc * 0.15, x - sc * 1.4, y - sc * 0.35); c.closePath(); });
    g.strokeStyle = "#5a3a1e"; g.lineWidth = Math.max(1, sc * 0.06); g.beginPath(); g.moveTo(x - sc * 1.3, y - sc * 0.33); g.quadraticCurveTo(x, y - sc * 0.12, x + sc * 1.3, y - sc * 0.33); g.stroke();
    const oa = Math.sin(t * 2) * 0.5; g.strokeStyle = "#8a6237"; g.lineWidth = Math.max(1, sc * 0.06); g.beginPath(); g.moveTo(x + sc * 0.35, y - sc * 1.0); g.lineTo(x + sc * (0.9 + oa * 0.3), y + sc * 0.2); g.stroke();
  }
  if (!artCtx && has("plane")) {   // 경비행기 (446장): 조종석 앞 가리개가 다리를 가린다
    inked(g, "#c8402e", lw, (c) => c.ellipse(x, y - sc * 0.12, sc * 0.62, sc * 0.34, 0, 0, Math.PI * 2));
    g.fillStyle = "rgba(160,210,235,0.75)"; g.beginPath(); g.ellipse(x, y - sc * 0.32, sc * 0.4, sc * 0.1, 0, 0, Math.PI * 2); g.fill();
  }
  if (!artCtx && has("balloon")) {   // 열기구 (381장): 소쿠리 앞면이 다리를 가린다
    const l = lineW(sc), b = sc * 1.4; g.save(); g.translate(x, y + sc * 0.5);
    inked(g, "#b08850", l, (c) => { c.moveTo(-b * 0.75, -b * 0.85); c.lineTo(b * 0.75, -b * 0.85); c.lineTo(b * 0.6, 0); c.lineTo(-b * 0.6, 0); c.closePath(); });
    g.strokeStyle = "rgba(90,60,30,0.6)"; g.lineWidth = Math.max(1, l * 0.45); g.beginPath(); for (const k of [-0.6, -0.3]) { g.moveTo(-b * 0.7, k * b); g.lineTo(b * 0.7, k * b); } g.stroke();
    g.restore();
  }
  if (!artCtx && has("boatmotor")) {   // 모터배 (355장): 배 꼬리 구리 모터, 도는 대나무 프로펠러, 뒤로 길게 흰 물살
    const f = Math.cos(isMe && (S.input.x || S.input.y) ? S.myFacing : (face || 0)) >= 0 ? 1 : -1, mx = x - f * sc * 1.45, my = y - sc * 0.3;
    g.strokeStyle = "rgba(255,255,255,0.75)"; g.lineWidth = Math.max(1, sc * 0.05);
    if (moving) for (let i = 0; i < 4; i++) { const t = (now / 350 + i / 4) % 1, wx = mx - f * sc * (0.3 + t * 2.2), sp = sc * (0.12 + t * 0.5); g.globalAlpha = 1 - t; g.beginPath(); g.moveTo(wx, my + sc * 0.25 - sp); g.quadraticCurveTo(wx - f * sc * 0.2, my + sc * 0.25, wx, my + sc * 0.25 + sp); g.stroke(); } g.globalAlpha = 1;
    inked(g, "#c87a3e", lw, (c) => c.rect(mx - sc * 0.18, my - sc * 0.42, sc * 0.36, sc * 0.36));
    g.strokeStyle = "#8a4a1e"; g.lineWidth = Math.max(1, sc * 0.025); for (let i = 1; i < 4; i++) { g.beginPath(); g.moveTo(mx - sc * 0.18 + i * sc * 0.09, my - sc * 0.42); g.lineTo(mx - sc * 0.18 + i * sc * 0.09, my - sc * 0.06); g.stroke(); }
    g.strokeStyle = "#5a4a3a"; g.lineWidth = Math.max(1, sc * 0.05); g.beginPath(); g.moveTo(mx, my - sc * 0.06); g.lineTo(mx - f * sc * 0.1, my + sc * 0.3); g.stroke();
    const pa = moving ? now / 40 : 0.6; g.strokeStyle = "#d8c27a"; g.lineWidth = Math.max(1, sc * 0.06); g.beginPath(); g.moveTo(mx - f * sc * 0.1, my + sc * 0.3 - Math.cos(pa) * sc * 0.18); g.lineTo(mx - f * sc * 0.1, my + sc * 0.3 + Math.cos(pa) * sc * 0.18); g.stroke();
  }
  if (!artCtx && has("jipeo")) {   // 집어등 (357장): 앞으로 내민 장대 끝 쇠 갓 아래 하얀 유리 알, 물 위로 흰 빛 고리
    const f = Math.cos(isMe && (S.input.x || S.input.y) ? S.myFacing : (face || 0)) >= 0 ? 1 : -1, lx = x + f * sc * 1.3, ly = y - sc * 1.9, gl = 0.8 + Math.sin(now / 200 + id) * 0.1;
    g.strokeStyle = "#7a5228"; g.lineWidth = Math.max(1, sc * 0.06); g.beginPath(); g.moveTo(x + f * sc * 0.3, y - sc * 0.9); g.lineTo(lx, ly); g.stroke();
    const gr = g.createRadialGradient(lx, ly + sc * 0.25, 0, lx, ly + sc * 0.25, sc * 1.3); gr.addColorStop(0, `rgba(255,255,235,${0.55 * gl})`); gr.addColorStop(1, "rgba(255,255,235,0)"); g.fillStyle = gr; g.beginPath(); g.arc(lx, ly + sc * 0.25, sc * 1.3, 0, TAU); g.fill();
    inked(g, "#5a4a3a", lw * 0.7, (c) => { c.moveTo(lx - sc * 0.22, ly + sc * 0.05); c.lineTo(lx, ly - sc * 0.12); c.lineTo(lx + sc * 0.22, ly + sc * 0.05); c.closePath(); });
    g.fillStyle = `rgba(255,252,220,${gl})`; g.beginPath(); g.arc(lx, ly + sc * 0.2, sc * 0.14, 0, TAU); g.fill();
    g.strokeStyle = "rgba(255,255,235,0.45)"; g.lineWidth = Math.max(1, sc * 0.03); g.beginPath(); g.ellipse(lx, y + sc * 0.1, sc * (0.6 + Math.sin(now / 400) * 0.05), sc * 0.18, 0, 0, TAU); g.stroke();
  }
  if (!artCtx && has("sled")) {   // 개썰매: 몸 뒤로 나무 날 썰매와 짐 보따리
    const bx = x - sc * 1.0, by = y + sc * 0.05;
    g.strokeStyle = "#6b4a2a"; g.lineWidth = Math.max(1, sc * 0.07); g.lineCap = "round";
    g.beginPath(); g.moveTo(bx - sc * 0.7, by); g.lineTo(bx + sc * 0.5, by); g.quadraticCurveTo(bx + sc * 0.75, by, bx + sc * 0.7, by - sc * 0.25); g.stroke();
    inked(g, "#a57a4a", lw * 0.7, (c) => rrect(c, bx - sc * 0.65, by - sc * 0.32, sc * 1.1, sc * 0.18, sc * 0.05));
    inked(g, "#c9a777", lw * 0.7, (c) => c.ellipse(bx - sc * 0.1, by - sc * 0.5, sc * 0.4, sc * 0.22, 0, 0, TAU));
    g.strokeStyle = "rgba(90,60,30,0.6)"; g.lineWidth = Math.max(1, sc * 0.03); g.beginPath(); g.moveTo(bx + sc * 0.5, by - sc * 0.3); g.lineTo(x - sc * 0.15, y - sc * 0.6); g.stroke();
  }
  if (!artCtx && has("skate")) {   // 뼈 스케이트 (321장): 발밑 하얀 뼈 날 두 짝, 뒤로 얼음 긁힌 자국
    const t = now / 500 + id;
    g.strokeStyle = "rgba(255,255,255,0.6)"; g.lineWidth = Math.max(1, sc * 0.03); g.lineCap = "round";
    for (const k of [-1, 1]) { g.beginPath(); g.moveTo(x + k * sc * 0.15, y + sc * 0.08); g.quadraticCurveTo(x - sc * 0.8, y + sc * (0.1 + k * 0.08 + Math.sin(t) * 0.03), x - sc * 1.6, y + sc * (0.02 + k * 0.12)); g.stroke(); }
    for (const k of [-1, 1]) inked(g, "#efe6d2", lw * 0.6, (c) => { c.moveTo(x + k * sc * 0.15 - sc * 0.2, y + sc * 0.02); c.lineTo(x + k * sc * 0.15 + sc * 0.2, y + sc * 0.02); c.quadraticCurveTo(x + k * sc * 0.15 + sc * 0.28, y + sc * 0.06, x + k * sc * 0.15 + sc * 0.18, y + sc * 0.09); c.lineTo(x + k * sc * 0.15 - sc * 0.2, y + sc * 0.09); c.closePath(); });
  }
  const kite = !artCtx && gear.find((it) => typeof it === "string" && it.startsWith("kite:"));   // 연: 손에서 하늘로 처진 연줄, 마름모 연과 꼬리가 바람에 흔들린다
  if (kite) {
    const h = +kite.slice(5), kx = x + sc * (2 + h * 0.12) + Math.sin(now / 900 + id) * sc * 0.4, ky = y - sc * (2.5 + h * 0.28) + Math.cos(now / 700 + id) * sc * 0.25, hx = x + sc * 0.4, hy = y - sc * 1.1;
    g.strokeStyle = "rgba(250,245,230,0.8)"; g.lineWidth = Math.max(1, sc * 0.03); g.beginPath(); g.moveTo(hx, hy); g.quadraticCurveTo((hx + kx) / 2 + sc * 0.6, (hy + ky) / 2 + sc * 1.2, kx, ky); g.stroke();
    const kw = sc * 0.55, kh = sc * 0.75;
    inked(g, "#e8dcc0", lw, (c) => { c.moveTo(kx, ky - kh); c.lineTo(kx + kw, ky); c.lineTo(kx, ky + kh); c.lineTo(kx - kw, ky); c.closePath(); });
    g.fillStyle = "#b4483a"; g.beginPath(); g.arc(kx, ky, sc * 0.18, 0, TAU); g.fill();
    g.strokeStyle = "rgba(90,60,30,0.6)"; g.lineWidth = Math.max(1, sc * 0.03); g.beginPath(); g.moveTo(kx, ky - kh); g.lineTo(kx, ky + kh); g.moveTo(kx - kw, ky); g.lineTo(kx + kw, ky); g.stroke();
    g.strokeStyle = "#c2566b"; g.lineWidth = Math.max(1, sc * 0.05); g.beginPath(); g.moveTo(kx, ky + kh);
    for (let i = 1; i <= 5; i++) g.lineTo(kx + Math.sin(now / 250 + i) * sc * 0.25, ky + kh + i * sc * 0.3);
    g.stroke();
  }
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
  else if (mood === "sick") { g.strokeStyle = "#6aa24a"; g.lineWidth = lw * 1.4; g.lineCap = "round"; g.beginPath(); for (let i = 0; i <= 24; i++) { const a = i / 24 * Math.PI * 3.2, rr = k * 0.12 + i / 24 * k * 0.6; i ? g.lineTo(x + Math.cos(a) * rr, y + Math.sin(a) * rr) : g.moveTo(x + Math.cos(a) * rr, y + Math.sin(a) * rr); } g.stroke(); }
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
  if (has("baby")) {   // 아기 (447장): 등에 포대기로 업은 아기, 빼꼼 내민 얼굴
    const by = bodyTop + u * 0.25, bx = d === "side" ? -u * 0.35 : 0;
    inked(g, "#e8a0a8", lw * 0.8, (c) => c.ellipse(bx, by + u * 0.18, u * 0.36, u * 0.32, 0, 0, TAU));
    if (d !== "front") { inked(g, "#f4d2b0", lw * 0.7, (c) => c.arc(bx, by - u * 0.12, u * 0.17, 0, TAU)); g.fillStyle = "#2a2622"; g.beginPath(); g.arc(bx - u * 0.06, by - u * 0.13, u * 0.025, 0, TAU); g.arc(bx + u * 0.06, by - u * 0.13, u * 0.025, 0, TAU); g.fill(); }
    else { inked(g, "#f4d2b0", lw * 0.7, (c) => c.arc(bx + u * 0.3, bodyTop - u * 0.05, u * 0.14, 0, TAU)); }
    g.strokeStyle = "#c87080"; g.lineWidth = lw * 0.9; g.beginPath(); g.moveTo(-u * 0.3, bodyTop + u * 0.15); g.lineTo(u * 0.3, bodyTop + u * 0.45); g.stroke();
  }
  if (has("gun")) {   // 442장 엽총: 등에 멘 쇠 대롱, 나무 개머리. 쏜 직후엔 총구에서 화약 연기
    g.save(); g.translate(sx + (back ? u * 0.08 : -u * 0.08), bodyTop + u * 0.35); g.rotate(back ? -0.6 : 0.6);
    g.strokeStyle = THEME.ink; g.lineWidth = u * 0.07 + lw * 2; g.lineCap = "round"; g.beginPath(); g.moveTo(0, u * 0.2); g.lineTo(0, -u * 1.4); g.stroke();
    g.strokeStyle = "#55565c"; g.lineWidth = u * 0.06; g.stroke();
    inked(g, "#a8743e", lw * 0.8, (c) => { c.moveTo(-u * 0.07, u * 0.1); c.lineTo(u * 0.07, u * 0.1); c.lineTo(u * 0.12, u * 0.6); c.lineTo(-u * 0.1, u * 0.55); c.closePath(); });
    if (has("gunsmoke")) { const k = (now % 2000) / 2000; for (let i = 0; i < 3; i++) { g.fillStyle = `rgba(225,222,215,${0.7 - i * 0.18})`; g.beginPath(); g.arc(u * (0.05 + i * 0.12) * (1 + k), -u * (1.5 + i * 0.22) - k * u * 0.3, u * (0.12 + i * 0.07), 0, TAU); g.fill(); } }
    g.restore();
  }
  if (has("낚싯대")) {   // 낚싯대: 등 뒤로 길게, 끝에 낚싯줄이 늘어진다
    g.save(); g.translate(sx, bodyTop + u * 0.4); g.rotate(back ? 0.35 : -0.35);
    g.strokeStyle = THEME.ink; g.lineWidth = u * 0.05 + lw * 2; g.lineCap = "round"; g.beginPath(); g.moveTo(0, u * 0.5); g.lineTo(0, -u * 1.25); g.stroke();
    g.strokeStyle = "#b08850"; g.lineWidth = u * 0.05; g.stroke();
    g.strokeStyle = "rgba(240,235,220,0.9)"; g.lineWidth = Math.max(1, lw * 0.35); g.beginPath(); g.moveTo(0, -u * 1.25); g.quadraticCurveTo(u * 0.25, -u * 0.9, u * 0.18, -u * 0.55); g.stroke();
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
  // 지게: 등에 진 나무 틀, 짐이 많으면 장작 단이 얹힌다
  if (has("jige")) {
    const bx = d === "side" ? -u * 0.38 : 0, top = bodyTop - u * 0.45, bot = bodyBot + u * 0.25;
    for (const s of d === "side" ? [0] : [-1, 1]) { const x0 = bx + s * u * 0.26; g.strokeStyle = THEME.ink; g.lineWidth = u * 0.09 + lw * 2; g.lineCap = "round"; g.beginPath(); g.moveTo(x0, bot); g.lineTo(x0 * 0.9, top); g.stroke(); g.strokeStyle = "#8a6237"; g.lineWidth = u * 0.09; g.stroke(); }
    if (back || d === "side") { g.strokeStyle = "#7a5228"; g.lineWidth = u * 0.05; for (const t of [0.2, 0.55, 0.85]) { const yy = top + (bot - top) * t; g.beginPath(); g.moveTo(bx - u * 0.26, yy); g.lineTo(bx + u * 0.26, yy); g.stroke(); } }
    if (load >= 2) for (let i = 0; i < load + 1; i++) inked(g, "#9a6a3e", lw * 0.6, (c) => rrect(c, bx - u * 0.32, top - u * (0.12 + i * 0.13), u * 0.64, u * 0.12, u * 0.05));
  }
  // 삼베 자루: 등에 멘 큼직한 자루 (보따리 대신)
  if (has("삼베 자루")) {
    const r = u * (0.24 + load * 0.04), by = bodyTop + u * 0.3, bx = d === "side" ? -u * 0.32 - r * 0.5 : 0;
    if (back || d === "side") {
      inked(g, "#d2bf8c", lw, (c) => { c.moveTo(bx - r * 0.5, by - r * 1.1); c.quadraticCurveTo(bx - r * 1.2, by, bx - r * 0.9, by + r * 0.9); c.quadraticCurveTo(bx, by + r * 1.2, bx + r * 0.9, by + r * 0.9); c.quadraticCurveTo(bx + r * 1.2, by, bx + r * 0.5, by - r * 1.1); c.closePath(); });
      g.strokeStyle = "#7a5a30"; g.lineWidth = lw * 1.1; g.beginPath(); g.moveTo(bx - r * 0.55, by - r * 1.05); g.quadraticCurveTo(bx, by - r * 0.8, bx + r * 0.55, by - r * 1.05); g.stroke();
    } else { g.strokeStyle = "#7a5a30"; g.lineWidth = lw * 1.3; g.beginPath(); g.moveTo(-u * 0.2, bodyTop + u * 0.02); g.lineTo(-u * 0.24, bodyBot - u * 0.1); g.moveTo(u * 0.2, bodyTop + u * 0.02); g.lineTo(u * 0.24, bodyBot - u * 0.1); g.stroke(); }
  }
  // 망태기 (293장): 새끼 그물코가 보이는 멜빵 자루, 짐이 많으면 불룩하다
  if (has("mangtae")) {
    const r = u * (0.22 + Math.min(load, 4) * 0.035), by = bodyTop + u * 0.36, bx = d === "side" ? -u * 0.32 - r * 0.45 : 0;
    if (back || d === "side") {
      inked(g, "#c9a868", lw, (c) => { c.moveTo(bx - r * 0.7, by - r * 0.9); c.quadraticCurveTo(bx - r * 1.15, by + r * 0.5, bx - r * 0.5, by + r * 1.05); c.quadraticCurveTo(bx, by + r * 1.25, bx + r * 0.5, by + r * 1.05); c.quadraticCurveTo(bx + r * 1.15, by + r * 0.5, bx + r * 0.7, by - r * 0.9); c.closePath(); });
      g.save(); g.beginPath(); g.ellipse(bx, by + r * 0.15, r * 0.95, r * 1.0, 0, 0, TAU); g.clip();
      g.strokeStyle = "rgba(110,80,40,0.75)"; g.lineWidth = Math.max(1, lw * 0.5); g.beginPath();
      for (let k = -4; k <= 4; k++) { g.moveTo(bx + k * r * 0.32 - r, by - r); g.lineTo(bx + k * r * 0.32 + r, by + r * 1.3); g.moveTo(bx + k * r * 0.32 + r, by - r); g.lineTo(bx + k * r * 0.32 - r, by + r * 1.3); }
      g.stroke(); g.restore();
      g.strokeStyle = "#7a5a30"; g.lineWidth = lw * 1.1; g.beginPath(); g.moveTo(bx - r * 0.7, by - r * 0.9); g.quadraticCurveTo(bx, by - r * 0.6, bx + r * 0.7, by - r * 0.9); g.stroke();
    } else { g.strokeStyle = "#7a5a30"; g.lineWidth = lw * 1.2; g.beginPath(); g.moveTo(-u * 0.2, bodyTop + u * 0.02); g.lineTo(-u * 0.24, bodyBot - u * 0.12); g.moveTo(u * 0.2, bodyTop + u * 0.02); g.lineTo(u * 0.24, bodyBot - u * 0.12); g.stroke(); }
  }
  // 짐 보따리: 많이 들수록 커진다
  if (load > 0 && !has("삼베 자루") && !has("jige") && !has("mangtae")) {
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
  if (has("sokuri") && d !== "back") { // 소쿠리 (319장): 허리춤에 낀 얕은 대바구니
    const bx = d === "side" ? u * 0.12 : -u * 0.36, by = bodyBot - u * 0.16, r = u * 0.2;
    g.save(); g.translate(bx, by); g.rotate(d === "side" ? 0.08 : -0.12);
    inked(g, "#d8b979", lw, (c) => { c.moveTo(-r, -r * 0.2); c.quadraticCurveTo(-r * 0.9, r * 0.8, 0, r * 0.8); c.quadraticCurveTo(r * 0.9, r * 0.8, r, -r * 0.2); c.closePath(); });
    g.strokeStyle = "rgba(120,85,40,0.7)"; g.lineWidth = Math.max(1, lw * 0.45); g.beginPath();
    for (const k of [-0.55, -0.2, 0.15, 0.5]) { g.moveTo(k * r, -r * 0.1); g.lineTo(k * r * 0.8, r * 0.7); }
    g.moveTo(-r * 0.92, r * 0.25); g.quadraticCurveTo(0, r * 0.45, r * 0.92, r * 0.25); g.stroke();
    inked(g, "#b8924e", lw * 0.8, (c) => c.ellipse(0, -r * 0.2, r * 1.02, r * 0.22, 0, 0, TAU));
    g.restore();
  }
  if (has("wed") && !has("도롱이")) { // 짝: 허리에 매듭지어 늘어뜨린 청실홍실
    const bx = d === "side" ? u * 0.05 : u * 0.17, by = bodyBot - u * 0.12;
    g.lineCap = "round";
    for (const [col, ox] of [["#3d5f9e", -0.025], ["#c2403a", 0.025]]) { g.strokeStyle = col; g.lineWidth = lw * 0.9; g.beginPath(); g.moveTo(bx + u * ox, by); g.quadraticCurveTo(bx + u * (ox + 0.05), by + u * 0.12, bx + u * (ox - 0.01), by + u * 0.24); g.stroke(); }
    inked(g, "#c2403a", lw * 0.4, (c) => c.ellipse(bx, by, u * 0.05, u * 0.04, 0, 0, TAU));
  }
  if (has("도롱이")) { // 도롱이: 어깨에서 무릎 위까지 늘어진 마른풀 다발, 층층이 삐죽한 풀잎 끝
    for (let k = 0; k < 3; k++) {
      const y0 = bodyTop - u * 0.04 + k * u * 0.17, ww = w + 0.05 + k * 0.035, y1 = y0 + u * 0.24;
      inked(g, k % 2 ? "#b89552" : "#c9a764", lw * 0.7, (c) => { c.moveTo(-u * (ww - 0.04), y0); c.quadraticCurveTo(0, y0 - u * 0.05, u * (ww - 0.04), y0); c.lineTo(u * ww, y1); for (let i = 6; i >= -6; i--) c.lineTo(i * u * ww / 6, y1 + (i % 2 ? u * 0.05 : 0)); c.closePath(); });
    }
    g.strokeStyle = "rgba(110,80,35,0.5)"; g.lineWidth = lw * 0.4; g.beginPath(); for (let i = -5; i <= 5; i++) { g.moveTo(i * u * 0.06, bodyTop + u * 0.02); g.lineTo(i * u * 0.075, bodyTop + u * 0.5); } g.stroke();
  }
  if (has("박 구명조끼")) { // 박 구명조끼 (396장): 삼베 조끼 위 허리에 하얀 마른 박 셋, 꼭지를 꿴 끈
    inked(g, "#e6d9b8", lw * 0.7, (c) => rrect(c, -u * (w + 0.02), bodyTop + u * 0.04, u * (w + 0.02) * 2, u * 0.42, u * 0.08));
    g.strokeStyle = "#6b4a2a"; g.lineWidth = lw * 0.6; g.beginPath(); g.moveTo(-u * (w + 0.06), bodyTop + u * 0.3); g.lineTo(u * (w + 0.06), bodyTop + u * 0.3); g.stroke();
    const gs = d === "side" ? [0.0] : [-0.2, 0.2], back = d === "back";
    for (const gx of gs) {
      inked(g, back ? "#ddd3b0" : "#f4efdc", lw * 0.7, (c) => { c.ellipse(gx * u, bodyTop + u * 0.3, u * 0.13, u * 0.15, 0, 0, TAU); });
      inked(g, "#f4efdc", lw * 0.5, (c) => c.ellipse(gx * u, bodyTop + u * 0.13, u * 0.07, u * 0.06, 0, 0, TAU));
      g.strokeStyle = "#7a8a3a"; g.lineWidth = lw * 0.6; g.beginPath(); g.moveTo(gx * u, bodyTop + u * 0.08); g.lineTo(gx * u + u * 0.03, bodyTop + u * 0.03); g.stroke();
      g.fillStyle = "rgba(255,255,255,0.55)"; g.beginPath(); g.ellipse(gx * u - u * 0.05, bodyTop + u * 0.25, u * 0.03, u * 0.05, -0.4, 0, TAU); g.fill();
    }
  }
  if (has("방패")) { // 419장 방패: 팔에 낀 둥근 가죽 방패, 장작 결과 가운데 손잡이 테
    const sx = (d === "back" ? 1 : -1) * u * (w + 0.12), sy = bodyTop + u * 0.32, r = u * 0.3;
    inked(g, "#a8743e", lw * 0.8, (c) => c.arc(sx, sy, r, 0, TAU));
    g.strokeStyle = "rgba(90,58,30,0.55)"; g.lineWidth = lw * 0.45; g.beginPath(); for (const k of [-0.5, 0, 0.5]) { const h = Math.sqrt(1 - k * k) * r; g.moveTo(sx + k * r, sy - h); g.lineTo(sx + k * r, sy + h); } g.stroke();
    inked(g, "#c9a070", lw * 0.6, (c) => c.arc(sx, sy, r * 0.32, 0, TAU));
  }
  if (has("가죽 갑옷")) { // 가죽 갑옷: 몸통을 감싼 두꺼운 가죽 판 세 줄, 가죽끈으로 엮은 자국
    for (let k = 0; k < 3; k++) {
      const y0 = bodyTop + u * (0.06 + k * 0.17), ww = w + 0.03 - k * 0.01;
      inked(g, k % 2 ? "#8a5a2e" : "#9c6a38", lw * 0.8, (c) => rrect(c, -u * ww, y0, u * ww * 2, u * 0.18, u * 0.05));
    }
    g.strokeStyle = "#4a2e16"; g.lineWidth = lw * 0.6; g.beginPath(); for (let k = 0; k < 3; k++) { const yy = bodyTop + u * (0.15 + k * 0.17); g.moveTo(-u * 0.05, yy - u * 0.04); g.lineTo(u * 0.05, yy + u * 0.04); g.moveTo(u * 0.05, yy - u * 0.04); g.lineTo(-u * 0.05, yy + u * 0.04); } g.stroke();
  }
  if (has("곰가죽 옷")) { // 곰가죽 옷: 두툼한 검은 털옷, 가슴에 흰 반달, 털이 삐죽
    inked(g, "#2e2622", lw, (c) => { c.moveTo(-u * (w + 0.04), bodyBot + u * 0.06); c.lineTo(-u * (w + 0.01), bodyTop + u * 0.08); c.quadraticCurveTo(0, bodyTop - u * 0.08, u * (w + 0.01), bodyTop + u * 0.08); c.lineTo(u * (w + 0.04), bodyBot + u * 0.06); c.closePath(); });
    g.strokeStyle = "#2e2622"; g.lineWidth = lw * 0.9; g.beginPath(); for (let i = -4; i <= 4; i++) { g.moveTo(i * u * 0.075, bodyBot + u * 0.04); g.lineTo(i * u * 0.075 + u * 0.02, bodyBot + u * 0.12); } g.stroke();
    if (d === "front") inked(g, "#f3ecd8", lw * 0.5, (c) => { c.moveTo(-u * 0.14, bodyTop + u * 0.16); c.quadraticCurveTo(0, bodyTop + u * 0.34, u * 0.14, bodyTop + u * 0.16); c.quadraticCurveTo(0, bodyTop + u * 0.26, -u * 0.14, bodyTop + u * 0.16); c.closePath(); });
  }
  if (has("가죽옷")) { // 가죽 조끼: 바느질 자국과 술
    inked(g, "#a5743f", lw, (c) => {
      if (d === "front") { c.moveTo(-u * w, bodyBot); c.lineTo(-u * (w - 0.04), bodyTop + u * 0.12); c.quadraticCurveTo(-u * 0.15, bodyTop, -u * 0.07, bodyTop + u * 0.06); c.lineTo(-u * 0.05, bodyBot + u * 0.04); c.closePath(); c.moveTo(u * w, bodyBot); c.lineTo(u * (w - 0.04), bodyTop + u * 0.12); c.quadraticCurveTo(u * 0.15, bodyTop, u * 0.07, bodyTop + u * 0.06); c.lineTo(u * 0.05, bodyBot + u * 0.04); c.closePath(); }
      else { c.moveTo(-u * w, bodyBot); c.lineTo(-u * (w - 0.04), bodyTop + u * 0.12); c.quadraticCurveTo(0, bodyTop - u * 0.04, u * (w - 0.04), bodyTop + u * 0.12); c.lineTo(u * w, bodyBot); c.closePath(); }
    });
    g.strokeStyle = "rgba(250,230,190,0.7)"; g.lineWidth = lw * 0.5; g.setLineDash([u * 0.05, u * 0.05]); g.beginPath(); g.moveTo(-u * (w - 0.08), bodyTop + u * 0.2); g.lineTo(-u * (w - 0.06), bodyBot - u * 0.05); g.moveTo(u * (w - 0.08), bodyTop + u * 0.2); g.lineTo(u * (w - 0.06), bodyBot - u * 0.05); g.stroke(); g.setLineDash([]);
    g.strokeStyle = "#7a5228"; g.lineWidth = lw * 0.7; g.beginPath(); for (let i = -3; i <= 3; i++) { g.moveTo(i * u * 0.09, bodyBot + u * 0.02); g.lineTo(i * u * 0.09 + u * 0.01, bodyBot + u * 0.13); } g.stroke();
  }
  if ((has("삼베옷") || has("갈옷")) && !has("가죽옷")) { // 삼베 저고리: 옅은 베 빛, 앞섶과 고름 (갈옷은 감물 든 흙빛, 686장)
    inked(g, has("삼베옷") ? "#dccb9c" : "#8a5a32", lw, (c) => { c.moveTo(-u * w, bodyBot + u * 0.02); c.lineTo(-u * (w - 0.02), bodyTop + u * 0.1); c.quadraticCurveTo(0, bodyTop - u * 0.04, u * (w - 0.02), bodyTop + u * 0.1); c.lineTo(u * w, bodyBot + u * 0.02); c.closePath(); });
    g.strokeStyle = "rgba(120,100,60,0.35)"; g.lineWidth = Math.max(1, lw * 0.4); g.beginPath(); for (let i = 1; i < 5; i++) { const yy = bodyTop + (bodyBot - bodyTop) * i / 5; g.moveTo(-u * (w - 0.04), yy); g.lineTo(u * (w - 0.04), yy); } g.stroke();
    if (d === "front") { g.strokeStyle = "#8a6a3a"; g.lineWidth = lw * 1.1; g.beginPath(); g.moveTo(-u * 0.12, bodyTop + u * 0.06); g.lineTo(u * 0.08, bodyTop + u * 0.42); g.stroke(); g.beginPath(); g.moveTo(u * 0.08, bodyTop + u * 0.4); g.quadraticCurveTo(u * 0.2, bodyTop + u * 0.5, u * 0.16, bodyTop + u * 0.62); g.stroke(); }
  }
  if (has("두루마기")) {   // 두루마기: 반들반들한 흰 베 겉옷, 무릎까지 내려온 자락과 고름
    inked(g, "#ece4cc", lw, (c) => { c.moveTo(-u * (w + 0.04), bodyBot + u * 0.3); c.lineTo(-u * (w - 0.02), bodyTop + u * 0.1); c.quadraticCurveTo(0, bodyTop - u * 0.05, u * (w - 0.02), bodyTop + u * 0.1); c.lineTo(u * (w + 0.04), bodyBot + u * 0.3); c.closePath(); });
    g.strokeStyle = "rgba(255,255,255,0.55)"; g.lineWidth = Math.max(1, lw * 0.6); g.beginPath(); g.moveTo(-u * (w - 0.1), bodyTop + u * 0.2); g.lineTo(-u * (w - 0.05), bodyBot + u * 0.2); g.stroke();   // 반들한 윤기
    if (d === "front") { g.strokeStyle = "#8a7a5a"; g.lineWidth = lw * 0.9; g.beginPath(); g.moveTo(-u * 0.1, bodyTop + u * 0.05); g.lineTo(u * 0.06, bodyBot + u * 0.28); g.stroke(); g.strokeStyle = "#a33b32"; g.lineWidth = lw * 1.1; g.beginPath(); g.moveTo(u * 0.02, bodyTop + u * 0.35); g.quadraticCurveTo(u * 0.16, bodyTop + u * 0.45, u * 0.1, bodyTop + u * 0.62); g.stroke(); }
  }
  if (has("seolbim")) {   // 774장 설빔: 흰 저고리 몸판에 양옆 소매 자리를 오색 색동으로, 붉은 고름
    inked(g, "#f6eedc", lw, (c) => { c.moveTo(-u * w, bodyBot + u * 0.02); c.lineTo(-u * (w - 0.02), bodyTop + u * 0.1); c.quadraticCurveTo(0, bodyTop - u * 0.04, u * (w - 0.02), bodyTop + u * 0.1); c.lineTo(u * w, bodyBot + u * 0.02); c.closePath(); });
    const cols = ["#e0453a", "#f2c230", "#3a9a5a", "#3a6ac8", "#e878a8"], bh = (bodyBot - bodyTop - u * 0.12) / cols.length;
    for (let k = 0; k < cols.length; k++) { g.fillStyle = cols[k]; const yy = bodyTop + u * 0.12 + k * bh; g.fillRect(-u * w + lw * 0.5, yy, u * 0.09, bh); g.fillRect(u * w - u * 0.09 - lw * 0.5, yy, u * 0.09, bh); }
    if (d === "front") { g.strokeStyle = "#3a6ac8"; g.lineWidth = lw * 1.2; g.beginPath(); g.moveTo(-u * 0.12, bodyTop + u * 0.06); g.lineTo(u * 0.08, bodyTop + u * 0.36); g.stroke(); g.strokeStyle = "#d42a38"; g.lineWidth = lw * 1.3; g.beginPath(); g.moveTo(u * 0.08, bodyTop + u * 0.36); g.quadraticCurveTo(u * 0.22, bodyTop + u * 0.48, u * 0.14, bodyTop + u * 0.64); g.moveTo(u * 0.08, bodyTop + u * 0.36); g.quadraticCurveTo(u * 0.02, bodyTop + u * 0.5, u * 0.06, bodyTop + u * 0.62); g.stroke(); }
  }
  if (has("여우 목도리")) {   // 여우 목도리: 목에 두른 붉은 털과 앞으로 늘어진 꼬리 (끝이 희다)
    inked(g, "#d9682a", lw * 0.7, (c) => c.ellipse(0, bodyTop + u * 0.04, u * (w - 0.02), u * 0.13, 0, 0, TAU));
    if (d !== "back") { inked(g, "#d9682a", lw * 0.6, (c) => { c.moveTo(u * 0.06, bodyTop + u * 0.08); c.quadraticCurveTo(u * 0.2, bodyTop + u * 0.3, u * 0.12, bodyTop + u * 0.5); c.quadraticCurveTo(u * 0.0, bodyTop + u * 0.3, -u * 0.02, bodyTop + u * 0.1); c.closePath(); }); g.fillStyle = "#f6efe2"; g.beginPath(); g.ellipse(u * 0.12, bodyTop + u * 0.47, u * 0.045, u * 0.05, 0, 0, TAU); g.fill(); }
  }
  if (has("털목도리")) {   // 털목도리 (605장): 잿빛 산양 털을 엮은 목도리, 앞으로 늘어진 술
    inked(g, "#8f877c", lw * 0.7, (c) => c.ellipse(0, bodyTop + u * 0.04, u * (w - 0.02), u * 0.13, 0, 0, TAU));
    if (d !== "back") { inked(g, "#8f877c", lw * 0.6, (c) => { c.moveTo(u * 0.04, bodyTop + u * 0.08); c.lineTo(u * 0.16, bodyTop + u * 0.48); c.lineTo(u * 0.04, bodyTop + u * 0.5); c.lineTo(-u * 0.02, bodyTop + u * 0.1); c.closePath(); }); g.strokeStyle = "#c9c1b4"; g.lineWidth = Math.max(1, lw * 0.5); for (let k = 0; k < 2; k++) { g.beginPath(); g.moveTo(u * (0.04 + k * 0.03), bodyTop + u * (0.24 + k * 0.12)); g.lineTo(u * (0.13 + k * 0.03), bodyTop + u * (0.22 + k * 0.12)); g.stroke(); } }
  }
  if (has("넥타이") && look.acc !== "tie" && d === "front") inked(g, "#c8443a", lw * 0.6, (c) => { c.moveTo(0, bodyTop + u * 0.1); c.lineTo(u * 0.06, bodyTop + u * 0.4); c.lineTo(0, bodyTop + u * 0.5); c.lineTo(-u * 0.06, bodyTop + u * 0.4); c.closePath(); });
  // 허리띠에 찬 것
  const beltX = d === "side" ? u * 0.05 : -u * 0.26, beltY = bodyBot - u * 0.12;
  if (has("돌도끼") || has("돌날") || has("횃불")) { g.strokeStyle = "#5a3a1a"; g.lineWidth = lw * 1.1; g.beginPath(); g.moveTo(-u * w, bodyBot - u * 0.2); g.lineTo(u * w, bodyBot - u * 0.2); g.stroke(); }
  if (has("돌도끼")) { g.save(); g.translate(beltX, beltY); g.rotate(0.3); g.strokeStyle = THEME.ink; g.lineWidth = u * 0.06 + lw * 2; g.beginPath(); g.moveTo(0, -u * 0.1); g.lineTo(0, u * 0.35); g.stroke(); g.strokeStyle = THEME.trunk; g.lineWidth = u * 0.06; g.stroke(); inked(g, "#8d939c", lw * 0.7, (c) => { c.moveTo(-u * 0.03, -u * 0.15); c.lineTo(-u * 0.2, -u * 0.08); c.lineTo(-u * 0.17, u * 0.08); c.lineTo(-u * 0.02, u * 0.02); c.closePath(); }); g.restore(); }
  else if (has("횃불") && !(flags & 4)) { g.save(); g.translate(beltX, beltY); g.rotate(0.25); g.strokeStyle = THEME.ink; g.lineWidth = u * 0.07 + lw * 2; g.beginPath(); g.moveTo(0, -u * 0.12); g.lineTo(0, u * 0.3); g.stroke(); g.strokeStyle = THEME.trunk; g.lineWidth = u * 0.07; g.stroke(); blob(g, 0, -u * 0.15, u * 0.07, u * 0.06, "#4a3424", lw * 0.6); g.restore(); }
  else if (has("돌날")) inked(g, "#9aa0a8", lw * 0.6, (c) => { c.moveTo(beltX - u * 0.05, beltY - u * 0.05); c.lineTo(beltX + u * 0.06, beltY + u * 0.12); c.lineTo(beltX - u * 0.02, beltY + u * 0.14); c.closePath(); });
  if (has("청동 검")) {   // 청동 검: 허리 반대편에 칼집 없이 찬 누런 날
    const sx = d === "side" ? -u * 0.12 : u * 0.26;
    g.save(); g.translate(sx, beltY); g.rotate(-0.35);
    inked(g, "#c9a24e", lw * 0.6, (c) => { c.moveTo(-u * 0.035, u * 0.02); c.lineTo(u * 0.035, u * 0.02); c.lineTo(u * 0.025, u * 0.42); c.lineTo(0, u * 0.5); c.lineTo(-u * 0.025, u * 0.42); c.closePath(); });
    inked(g, "#7a5a32", lw * 0.6, (c) => c.rect(-u * 0.08, -u * 0.01, u * 0.16, u * 0.04));
    inked(g, "#5b4128", lw * 0.6, (c) => c.rect(-u * 0.025, -u * 0.16, u * 0.05, u * 0.15));
    g.restore();
  }
  // 손에 든 등잔
  if (has("등잔") && !(flags & 4) && d !== "back") {
    const hx = d === "side" ? u * 0.08 : -u * 0.38, hy = bodyTop + u * 0.62;
    inked(g, "#b06a3a", lw * 0.7, (c) => c.ellipse(hx, hy + u * 0.02, u * 0.13, u * 0.07, 0, 0, TAU));
    const fl = 1 + Math.sin(now / 90) * 0.15;
    g.fillStyle = "#ffcf5a"; g.beginPath(); g.ellipse(hx, hy - u * 0.08, u * 0.04 * fl, u * 0.09 * fl, 0, 0, TAU); g.fill();
  }
}

// 손전등 (375장): 쇠 통 끝에서 하얀 빛줄기
function drawFlash(g, hx, hy, u, now, lw) {
  g.save(); g.translate(hx, hy); g.rotate(-0.5);
  g.fillStyle = "rgba(255,250,205,0.32)"; g.beginPath(); g.moveTo(u * 0.05, -u * 0.34); g.lineTo(-u * 0.35, -u * 1.5); g.lineTo(u * 0.45, -u * 1.5); g.closePath(); g.fill();
  inked(g, "#5a5f66", lw * 0.6, (c) => c.rect(-u * 0.06, -u * 0.36, u * 0.12, u * 0.4));
  g.fillStyle = "#fff7c8"; g.fillRect(-u * 0.07, -u * 0.4, u * 0.14, u * 0.06);
  g.restore();
}
function drawTorch(g, hx, hy, u, now, lw) {
  inked(g, THEME.trunk, lw * 0.7, (c) => { c.moveTo(hx, hy + u * 0.05); c.lineTo(hx + u * 0.12, hy - u * 0.55); });
  const fl = Math.sin(now / 60) * 0.12;
  g.fillStyle = THEME.flame[1]; g.beginPath(); g.ellipse(hx + u * 0.13, hy - u * 0.68, u * 0.15, u * (0.24 + fl * 0.4), 0, 0, TAU); g.fill();
  g.fillStyle = THEME.flame[2]; g.beginPath(); g.ellipse(hx + u * 0.13, hy - u * 0.64, u * 0.08, u * 0.13, 0, 0, TAU); g.fill();
}

// 얼굴 표정: 기분 하나(서버가 정함)로 눈·눈썹·입·볼·땀을 그린다
const MOOD_FACE = {
  calm:   { eye: "dot", brow: "bold", mouth: "smile", cheek: "rgba(240,120,110,0.45)" },
  happy:  { eye: "arc", brow: null, mouth: "grin", cheek: "rgba(240,110,100,0.7)" },
  tired:  { eye: "lid", brow: "flat", mouth: "flat", cheek: "rgba(200,150,140,0.3)", extra: "bags" },
  hungry: { eye: "dot", brow: "sad", mouth: "wavy", cheek: "rgba(230,140,120,0.35)", extra: "drool" },
  cold:   { eye: "dot", brow: "sad", mouth: "teeth", cheek: "rgba(110,160,230,0.55)", extra: "frost" },
  scared: { eye: "wide", brow: "up", mouth: "o", cheek: "rgba(230,200,190,0.3)", extra: "sweat" },
  hurt:   { eye: "squeeze", brow: "angry", mouth: "frown", cheek: "rgba(240,100,100,0.5)", extra: "tear" },
  down:   { eye: "x", brow: null, mouth: "o", cheek: null },
  sleep:  { eye: "shut", brow: null, mouth: "smallo", cheek: "rgba(240,120,110,0.35)" },
  sick:   { eye: "lid", brow: "sad", mouth: "wavy", cheek: "rgba(140,190,110,0.55)", extra: "sweat" },
};
function drawFace(g, mood, d, fx, eyeY, headR, u, lw, now, id) {
  const F = MOOD_FACE[mood] || MOOD_FACE.calm, side = d === "side";
  const xs = side ? [fx + u * 0.05] : [-u * 0.15, u * 0.15];
  const blink = (now / 1000 + id * 1.7) % 4 < 0.12;
  g.fillStyle = THEME.ink; g.strokeStyle = THEME.ink; g.lineCap = "round"; g.lineJoin = "round";
  // 볼
  if (F.cheek) { g.fillStyle = F.cheek; g.beginPath(); for (const cx of side ? [fx - u * 0.03] : [-u * 0.21, u * 0.21]) { g.moveTo(cx + u * 0.065, eyeY + u * 0.11); g.arc(cx, eyeY + u * 0.11, u * 0.065, 0, TAU); } g.fill(); }
  g.fillStyle = THEME.ink;
  // 눈
  for (const ex of xs) {
    const e = blink && (F.eye === "dot" || F.eye === "wide") ? "shut" : F.eye;
    g.lineWidth = lw * 0.75; g.beginPath();
    if (e === "dot") { g.ellipse(ex, eyeY, u * 0.064, u * 0.094, 0, 0, TAU); g.fill(); g.fillStyle = "#fff"; g.beginPath(); g.arc(ex + u * 0.022, eyeY - u * 0.035, u * 0.026, 0, TAU); g.fill(); g.beginPath(); g.arc(ex - u * 0.02, eyeY + u * 0.04, u * 0.011, 0, TAU); g.fill(); g.fillStyle = THEME.ink; }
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
      else if (F.brow === "bold") { g.lineWidth = lw * 1.5; g.moveTo(ex - u * 0.075 * s, by - u * 0.01); g.lineTo(ex + u * 0.06 * s, by + u * 0.025); } // 자신 있는 짙은 눈썹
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

// 마을에 들른 손님 (전기수·각설이·방물장수·점쟁이 등): 사람과 같은 그림에 겉모습만 바꾼다
// look = { shirt, pants, shoes, trim, hair, beard, hat: "gat"|"bundle"|"band" }, o = { id, face, act, mood, gear, moving }
function drawVisitor(x, y, sc, now, look, o = {}) {
  if (o.g && o.g !== ctx) { const keep = artCtx; artCtx = o.g; try { drawVisitor(x, y, sc, now, look, Object.assign({}, o, { g: null })); } finally { artCtx = keep; } return; }   // 다른 캔버스(그림판)에 그릴 때
  drawPerson([o.id || 9000, 0, 0, o.face != null ? o.face : Math.PI / 2, o.flags || 0, "", look, o.act || null, o.mood || null, o.gear || []], x, y, sc, now, false, !!o.moving);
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


// 머리 모양 (직업마다 실루엣이 다르게): spiky 삐친 머리, bob 단발, curly 곱슬, ponytail 묶은 머리, sporty 짧은 운동 머리, short 짧은 머리
function drawHair(g, style, d, headY, headR, hair, lw, id, look) {
  const R = headR, Y = headY, side = d === "side", back = d === "back";
  const hx = side ? -R * 0.08 : 0;
  const gloss = () => { g.strokeStyle = shade(hair, 0.4); g.lineWidth = Math.max(1, R * 0.11); g.lineCap = "round"; g.beginPath(); g.arc(hx - R * 0.05, Y - R * 0.1, R * 0.72, Math.PI * 1.2, Math.PI * 1.45); g.stroke(); };
  if (style === "ponytail-tail") { // 얼굴 뒤로 늘어진 꽁지 (먼저 그린다)
    const tx = side ? -R * 0.95 : R * 0.95;
    inked(g, hair, lw, (c) => { c.moveTo(tx - R * 0.2, Y - R * 0.6); c.quadraticCurveTo(tx + R * 0.55, Y - R * 0.3, tx + R * 0.25, Y + R * 0.9); c.quadraticCurveTo(tx + R * 0.05, Y + R * 0.4, tx - R * 0.25, Y - R * 0.2); c.closePath(); });
    return;
  }
  // 머리 덮개(공통 바탕): 위쪽 반달
  const cap = (c, low) => { c.ellipse(hx, Y - R * 0.12, R * 1.05, R * 0.95, 0, Math.PI * 0.98, Math.PI * 2.02); if (low) c.lineTo(hx + R * 1.0, Y + R * low); };
  if (back) { // 뒤에서: 머리 전체를 덮고 스타일만 끝에 드러낸다
    inked(g, hair, lw, (c) => { c.ellipse(0, Y - R * 0.05, R * 1.04, R * (style === "bob" || style === "ponytail" ? 1.08 : 0.98), 0, 0, TAU); });
    if (style === "spiky") for (const a of [-2.2, -1.6, -1.0]) inked(g, hair, lw, (c) => { c.moveTo(Math.cos(a - 0.25) * R, Y + Math.sin(a - 0.25) * R); c.lineTo(Math.cos(a) * R * 1.35, Y + Math.sin(a) * R * 1.35); c.lineTo(Math.cos(a + 0.25) * R, Y + Math.sin(a + 0.25) * R); });
    if (style === "curly") for (let k = 0; k < 7; k++) { const a = Math.PI * (1.0 + k / 6); blob(g, Math.cos(a) * R * 0.95, Y + Math.sin(a) * R * 0.9, R * 0.3, R * 0.28, hair, lw * 0.8); }
    if (style === "ponytail") inked(g, hair, lw, (c) => { c.moveTo(-R * 0.2, Y + R * 0.2); c.quadraticCurveTo(R * 0.1, Y + R * 1.3, -R * 0.05, Y + R * 1.5); c.quadraticCurveTo(R * 0.35, Y + R * 1.0, R * 0.2, Y + R * 0.2); c.closePath(); });
    g.fillStyle = shade(hair, 0.18); g.beginPath(); g.ellipse(-R * 0.3, Y - R * 0.45, R * 0.38, R * 0.18, -0.4, 0, TAU); g.fill();
    return;
  }
  if (style === "spiky") { // 위로 뻗친 삐죽머리 + 이마에 흘러내린 앞머리
    inked(g, hair, lw, (c) => {
      c.moveTo(hx - R * 1.02, Y + R * 0.05);
      const tips = side ? [[-1.1, -0.5], [-0.95, -1.1], [-0.4, -1.35], [0.2, -1.4], [0.75, -1.05], [1.0, -0.55]] : [[-1.15, -0.55], [-0.85, -1.2], [-0.3, -1.45], [0.3, -1.42], [0.85, -1.15], [1.15, -0.5]];
      let px = -1.02;
      for (const [tx, ty] of tips) { c.lineTo(hx + R * (px + tx) / 2 * 0.9, Y - R * 0.75 + (ty + 0.5) * R * 0.15); c.lineTo(hx + R * tx, Y + R * ty); px = tx; }
      c.lineTo(hx + R * 1.02, Y + R * 0.05);
      // 앞머리: 이마 위 지그재그
      c.lineTo(hx + R * 0.7, Y - R * 0.3); c.lineTo(hx + R * 0.45, Y - R * 0.05); c.lineTo(hx + R * 0.2, Y - R * 0.35); c.lineTo(hx - R * 0.1, Y - R * 0.02); c.lineTo(hx - R * 0.35, Y - R * 0.32); c.lineTo(hx - R * 0.7, Y - R * 0.1);
      c.closePath();
    });
  } else if (style === "curly") { // 곱슬: 동글동글 송이
    inked(g, hair, lw, (c) => cap(c));
    const n = 8;
    for (let k = 0; k < n; k++) { const a = Math.PI * (0.95 + k / (n - 1) * 1.1); blob(g, hx + Math.cos(a) * R * 0.98, Y - R * 0.12 + Math.sin(a) * R * 0.92, R * 0.3, R * 0.27, hair, lw * 0.8); }
    for (const kx of [-0.45, 0, 0.45]) blob(g, hx + kx * R, Y - R * 0.42, R * 0.26, R * 0.2, hair, lw * 0.7);
  } else if (style === "ponytail") { // 앞은 가르마 앞머리
    inked(g, hair, lw, (c) => { cap(c); c.lineTo(hx + R * 1.0, Y + R * 0.35); c.quadraticCurveTo(hx + R * 0.7, Y - R * 0.25, hx + R * 0.1, Y - R * 0.42); c.quadraticCurveTo(hx - R * 0.5, Y - R * 0.2, hx - R * 0.95, Y + R * 0.2); c.closePath(); });
  } else if (style === "sporty") { // 짧게 친 운동 머리: 정수리만 살짝 솟음
    inked(g, hair, lw, (c) => { c.moveTo(hx - R * 1.0, Y - R * 0.05); c.quadraticCurveTo(hx - R * 1.05, Y - R * 1.05, hx - R * 0.2, Y - R * 1.12); c.lineTo(hx + R * 0.05, Y - R * 1.3); c.lineTo(hx + R * 0.25, Y - R * 1.1); c.quadraticCurveTo(hx + R * 1.05, Y - R * 1.0, hx + R * 1.0, Y - R * 0.05); c.quadraticCurveTo(hx + R * 0.5, Y - R * 0.5, hx, Y - R * 0.45); c.quadraticCurveTo(hx - R * 0.5, Y - R * 0.5, hx - R * 1.0, Y - R * 0.05); });
  } else if (style === "bob") { // 단발: 귀를 덮고 내려옴
    inked(g, hair, lw, (c) => { cap(c, 0.55); c.lineTo(hx + R * 0.72, Y + R * 0.55); c.lineTo(hx + R * 0.72, Y - R * 0.2); c.quadraticCurveTo(hx, Y - R * 0.45, hx - R * 0.72, Y - R * 0.2); c.lineTo(hx - R * 0.72, Y + R * 0.55); c.lineTo(hx - R * 1.0, Y + R * 0.55); c.closePath(); });
  } else { // short
    inked(g, hair, lw, (c) => { cap(c); c.quadraticCurveTo(hx, Y - R * 0.25, hx - R * 1.02, Y - R * 0.1); c.closePath(); });
  }
  gloss();
}
