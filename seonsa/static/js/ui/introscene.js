"use strict";
// ── 사고 장면 그림 ─────────────────────────────────
// 글이 한 줄씩 뜰 때마다 장면이 바뀐다 (INTRO 의 줄 순서와 같음):
//  0~1 꽉 찬 2호선 칸, 손잡이 흔들림, 창밖 터널 불빛  2 급정거: 흔들림·불꽃·조명 깜빡  3 하얗게  4 암전  5 물빛과 풀빛
// 사람·물건은 게임과 같은 손그림 도구(inked, blob)로 그린다.

const INTRO_SCENE = {   // z: 눈에서 떨어진 거리(m), side: 왼쪽 -1 / 오른쪽 1 의자, x: 서 있는 사람의 가로 자리
  passengers: [
    { sit: 1, side: -1, z: 2.7, cloth: "#5a6b7d", hair: "#2a1d14", doze: 1, bag: 1 }, { sit: 1, side: -1, z: 5.6, cloth: "#8a5a44", hair: "#1d1712", doze: 0 },
    { sit: 1, side: -1, z: 6.6, cloth: "#c9a96a", hair: "#3b2618", doze: 1 }, { sit: 1, side: -1, z: 11.2, cloth: "#3f7a4a", hair: "#2a1d14", doze: 0 },
    { sit: 1, side: -1, z: 12.6, cloth: "#b24a3a", hair: "#5a3a22", doze: 1 }, { sit: 1, side: -1, z: 17.5, cloth: "#7a5b8c", hair: "#1d1712", doze: 1 },
    { sit: 1, side: 1, z: 2.6, cloth: "#7a5b8c", hair: "#5a3a22", doze: 1 }, { sit: 1, side: 1, z: 5.2, cloth: "#2d3a4f", hair: "#2a1d14", doze: 1, bag: 1 },
    { sit: 1, side: 1, z: 7.4, cloth: "#e9e4d8", hair: "#1d1712", doze: 0 }, { sit: 1, side: 1, z: 11.8, cloth: "#5a6b7d", hair: "#3b2618", doze: 1 },
    { sit: 1, side: 1, z: 13.4, cloth: "#b07a3a", hair: "#2a1d14", doze: 0 }, { sit: 1, side: 1, z: 18.2, cloth: "#3f7a4a", hair: "#1d1712", doze: 1 },
    { sit: 0, x: -0.55, z: 4.2, cloth: "#2d3a4f", hair: "#2a1d14", doze: 0, bag: 1 }, { sit: 0, x: 0.5, z: 6.2, cloth: "#7fb7c9", hair: "#3b2618", doze: 0 },
    { sit: 0, x: -0.45, z: 9.6, cloth: "#6a4a3a", hair: "#1d1712", doze: 1 }, { sit: 0, x: 0.55, z: 10.5, cloth: "#c94a6a", hair: "#2a1d14", doze: 0 },
    { sit: 0, x: 0.1, z: 14.5, cloth: "#4a5a3a", hair: "#3b2618", doze: 0 },
  ],
  me: { x: 0.42, z: 3.3 },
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
  if (st !== introLastStage) { introLastStage = st; introStageAt = now; if (st === 2) S.shake = 1.4; Snd.introStage(st); }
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

// 2호선 칸을 안쪽에서 길게 바라본 모습 (한 점 원근). 단위는 m, 눈높이(Y=0)는 바닥에서 1.45m.
// 사장님 지적 (2026-12-16): 예전 칸은 천장이 높고, 위에 알 수 없는 네모가 쭉 있고, 창이 세로로 길어 지하철 같지 않았다.
// → 낮은 천장, 가로로 긴 창, 긴 의자, 문·노선도, 손잡이·봉으로 누가 봐도 지하철 칸이 되게.
const CAR = { HW: 1.42, FL: 1.45, CE: -0.82, Z0: 0.7, Z1: 21, doors: [[3.1, 4.4], [8.9, 10.2], [14.7, 16]], seat: 0.42, seatTop: 1.0, winTop: -0.48, winBot: 0.12 };
function carProj() {
  const f = W < H ? W * 0.95 : Math.min(W * 0.58, H * 1.0), cx = W / 2, cy = H * 0.44;   // 휴대폰 세로: 칸이 화면을 꽉 채우게
  return { f, P: (X, Y, Z) => [cx + X * f / Z, cy + Y * f / Z] };
}
function carPoly(g, pts, fill, lw) { inked(g, fill, lw, (c) => { c.moveTo(pts[0][0], pts[0][1]); for (let i = 1; i < pts.length; i++) c.lineTo(pts[i][0], pts[i][1]); c.closePath(); }); }
function carSegs() {   // 문 사이사이 의자·창 구간
  const out = []; let z = CAR.Z0;
  for (const [a, b] of CAR.doors) { out.push([z, a]); z = b; }
  out.push([z, CAR.Z1]); return out;
}

function paintCarriage(now, st, since) {
  const g = ctx, { f, P } = carProj(), C = CAR, lw = Math.max(1.4, f * 0.0035);
  const broken = st >= 2, flick = broken && Math.random() < 0.5;
  g.fillStyle = "#1c1916"; g.fillRect(-60, -60, W + 120, H + 120);
  // 바닥
  carPoly(g, [P(-C.HW, C.FL, C.Z0), P(C.HW, C.FL, C.Z0), P(C.HW, C.FL, C.Z1), P(-C.HW, C.FL, C.Z1)], "#a59b88", 0);
  g.strokeStyle = "rgba(60,48,36,0.25)"; g.lineWidth = lw * 0.6;
  for (let z = 1; z < C.Z1; z += 1.2) { const a = P(-C.HW, C.FL, z), b = P(C.HW, C.FL, z); g.beginPath(); g.moveTo(a[0], a[1]); g.lineTo(b[0], b[1]); g.stroke(); }
  for (const x of [-0.35, 0.35]) { const a = P(x, C.FL, C.Z0), b = P(x, C.FL, C.Z1); g.beginPath(); g.moveTo(a[0], a[1]); g.lineTo(b[0], b[1]); g.stroke(); }
  // 천장: 가운데는 평평, 양옆은 비스듬히 벽으로
  const CW = 1.0, coveY = -0.6;
  carPoly(g, [P(-CW, C.CE, C.Z0), P(CW, C.CE, C.Z0), P(CW, C.CE, C.Z1), P(-CW, C.CE, C.Z1)], flick ? "#8f8b80" : "#f2efe6", 0);
  for (const s of [-1, 1]) carPoly(g, [P(s * CW, C.CE, C.Z0), P(s * C.HW, coveY, C.Z0), P(s * C.HW, coveY, C.Z1), P(s * CW, C.CE, C.Z1)], flick ? "#7f7b71" : "#e4e0d4", 0);
  // 형광등 두 줄
  for (const x of [-0.45, 0.45]) for (let z = 1.2; z < C.Z1 - 0.5; z += 1.5) {
    const off = broken && hash(z * 10 | 0, x > 0 ? 1 : 2) < 0.5 && Math.random() < 0.6;
    carPoly(g, [P(x - 0.13, C.CE + 0.005, z), P(x + 0.13, C.CE + 0.005, z), P(x + 0.13, C.CE + 0.005, z + 1.2), P(x - 0.13, C.CE + 0.005, z + 1.2)], off ? "#6f6c64" : "#fffdf0", lw * 0.5);
  }
  // 맨 끝 벽과 건너 칸으로 가는 문
  carPoly(g, [P(-C.HW, coveY, C.Z1), P(-CW, C.CE, C.Z1), P(CW, C.CE, C.Z1), P(C.HW, coveY, C.Z1), P(C.HW, C.FL, C.Z1), P(-C.HW, C.FL, C.Z1)], "#d9d3c4", lw);
  carPoly(g, [P(-0.42, -0.55, C.Z1), P(0.42, -0.55, C.Z1), P(0.42, C.FL, C.Z1), P(-0.42, C.FL, C.Z1)], "#b9b4a8", lw);
  carPoly(g, [P(-0.3, -0.42, C.Z1), P(0.3, -0.42, C.Z1), P(0.3, 0.2, C.Z1), P(-0.3, 0.2, C.Z1)], "#e9e2c6", lw * 0.8);
  // 양쪽 벽: 창 띠, 의자, 문
  const travel = (introT0 += (broken ? Math.max(0, 1 - since * 0.7) : 1) * 0.9);
  for (const s of [-1, 1]) {
    const X = s * C.HW;
    carPoly(g, [P(X, coveY, C.Z0), P(X, coveY, C.Z1), P(X, C.FL, C.Z1), P(X, C.FL, C.Z0)], "#e8e3d6", 0);
    for (const [z0, z1] of carSegs()) {
      // 창 (가로로 긴 창, 바깥은 캄캄한 굴과 지나가는 불빛)
      for (let z = z0 + 0.25; z < z1 - 0.3; z += 1.6) {
        const za = z, zb = Math.min(z1 - 0.25, z + 1.35);
        const win = [P(X, C.winTop, za), P(X, C.winTop, zb), P(X, C.winBot, zb), P(X, C.winBot, za)];
        carPoly(g, win, "#161b22", lw);
        g.save(); g.beginPath(); g.moveTo(win[0][0], win[0][1]); for (const q of win.slice(1)) g.lineTo(q[0], q[1]); g.closePath(); g.clip();
        for (let k = 0; k < 14; k++) {   // 굴 벽 불빛: 칸이 달리는 쪽으로 흘러간다
          const lz = C.Z0 + ((k * 3.1 - travel * 0.6) % 40 + 40) % 40;
          if (lz < za - 1 || lz > zb + 1) continue;
          const a = P(s * (C.HW + 0.5), -0.15, lz), b = P(s * (C.HW + 0.5), -0.15, lz + 0.9);
          g.strokeStyle = "rgba(255,214,140,0.8)"; g.lineWidth = Math.max(2, f * 0.012 / lz); g.beginPath(); g.moveTo(a[0], a[1]); g.lineTo(b[0], b[1]); g.stroke();
        }
        if (broken) for (let n = 0; n < 5; n++) { const q = P(X, C.winBot - Math.random() * 0.25, za + Math.random() * (zb - za)); g.fillStyle = Math.random() < 0.5 ? "#ffd65a" : "#ff8a3a"; g.fillRect(q[0], q[1], 3, 3); }
        g.fillStyle = "rgba(255,255,255,0.07)"; const r = P(X, C.winTop + 0.05, za + 0.2), r2 = P(X, C.winTop + 0.05, za + 0.6); g.beginPath(); g.moveTo(r[0], r[1]); g.lineTo(r2[0], r2[1]); g.lineTo(r2[0], r2[1] + (r2[1] - r[1]) + f * 0.03 / za); g.closePath(); g.fill();
        g.restore();
      }
      // 등받이와 긴 의자 (초록 방석)
      const sx = X - s * C.seat;
      carPoly(g, [P(X, C.winBot + 0.12, z0 + 0.05), P(X, C.winBot + 0.12, z1 - 0.05), P(X, C.seatTop, z1 - 0.05), P(X, C.seatTop, z0 + 0.05)], "#4e7f73", lw * 0.8);
      carPoly(g, [P(X, C.seatTop, z0 + 0.05), P(X, C.seatTop, z1 - 0.05), P(sx, C.seatTop, z1 - 0.05), P(sx, C.seatTop, z0 + 0.05)], "#5f9a8a", lw * 0.8);
      carPoly(g, [P(sx, C.seatTop, z0 + 0.05), P(sx, C.seatTop, z1 - 0.05), P(sx, C.seatTop + 0.12, z1 - 0.05), P(sx, C.seatTop + 0.12, z0 + 0.05)], "#3f6b60", lw * 0.8);
      carPoly(g, [P(X, C.seatTop + 0.12, z0 + 0.05), P(X, C.seatTop + 0.12, z1 - 0.05), P(X, C.FL, z1 - 0.05), P(X, C.FL, z0 + 0.05)], "#8e8778", 0);
      g.strokeStyle = "rgba(30,50,44,0.55)"; g.lineWidth = lw * 0.6;   // 자리 나눔 줄
      for (let z = z0 + 0.5; z < z1 - 0.3; z += 0.48) { const a = P(X, C.seatTop, z), b = P(sx, C.seatTop, z); g.beginPath(); g.moveTo(a[0], a[1]); g.lineTo(b[0], b[1]); g.stroke(); }
      // 선반 (그물 선반)
      carPoly(g, [P(X, C.winTop - 0.08, z0 + 0.1), P(X, C.winTop - 0.08, z1 - 0.1), P(X - s * 0.3, C.winTop - 0.06, z1 - 0.1), P(X - s * 0.3, C.winTop - 0.06, z0 + 0.1)], "rgba(170,175,180,0.85)", lw * 0.6);
    }
    // 문: 은색, 창, 노란 발판 줄, 위에 2호선 노선도
    for (const [z0, z1] of C.doors) {
      const zm = (z0 + z1) / 2;
      for (const [a, b] of [[z0, zm], [zm, z1]]) {
        carPoly(g, [P(X, -0.58, a), P(X, -0.58, b), P(X, C.FL, b), P(X, C.FL, a)], "#c8ccd0", lw);
        carPoly(g, [P(X, -0.42, a + 0.12), P(X, -0.42, b - 0.12), P(X, 0.25, b - 0.12), P(X, 0.25, a + 0.12)], "#161b22", lw * 0.7);
      }
      carPoly(g, [P(X, C.FL - 0.02, z0), P(X, C.FL - 0.02, z1), P(X - s * 0.25, C.FL, z1), P(X - s * 0.25, C.FL, z0)], "#e8c23a", 0);
      const m0 = P(X, -0.68, z0 + 0.05), m1 = P(X, -0.68, z1 - 0.05), m2 = P(X, -0.6, z1 - 0.05), m3 = P(X, -0.6, z0 + 0.05);
      carPoly(g, [m0, m1, m2, m3], "#f8f6ef", lw * 0.6);
      const la = P(X, -0.64, z0 + 0.12), lb = P(X, -0.64, z1 - 0.12);
      g.strokeStyle = "#3cb44a"; g.lineWidth = Math.max(1.5, f * 0.02 / zm); g.beginPath(); g.moveTo(la[0], la[1]); g.lineTo(lb[0], lb[1]); g.stroke();
      for (let k = 0; k <= 6; k++) { const q = P(X, -0.64, z0 + 0.12 + (z1 - z0 - 0.24) * k / 6); g.fillStyle = k === 3 ? "#e04030" : "#fff"; g.strokeStyle = "#3cb44a"; g.lineWidth = Math.max(1, f * 0.006 / zm); g.beginPath(); g.arc(q[0], q[1], Math.max(1.5, f * 0.018 / zm), 0, TAU); g.fill(); g.stroke(); }
    }
  }
  // 앞뒤로 서 있는 것들: 봉, 손잡이 줄, 사람 — 먼 것부터
  const items = [];
  for (const s of [-1, 1]) for (const [z0, z1] of C.doors) for (const z of [z0 - 0.08, z1 + 0.08]) items.push([z, () => {   // 문 곁 세로 봉
    const a = P(s * (C.HW - C.seat - 0.02), C.FL, z), b = P(s * (C.HW - C.seat - 0.02), C.CE, z);
    g.strokeStyle = THEME.ink; g.lineWidth = Math.max(2, f * 0.05 / z); g.beginPath(); g.moveTo(a[0], a[1]); g.lineTo(b[0], b[1]); g.stroke();
    g.strokeStyle = "#dfe3e6"; g.lineWidth = Math.max(1, f * 0.028 / z); g.stroke();
  }]);
  const swing = Math.sin(now / 700 + 0.6) * 0.1 + (broken ? Math.sin(now / 90) * 0.35 * Math.max(0, 1 - since) - 0.45 : 0);
  for (const s of [-1, 1]) for (let z = C.Z0 + 1.3; z < C.Z1; z += 0.62) {
    if (C.doors.some(([a, b]) => z > a && z < b)) continue;
    items.push([z - 0.01, () => {   // 손잡이: 가로 봉에 매달린 세모 고리
      const top = P(s * 0.78, -0.66, z), u = f / z;
      g.save(); g.translate(top[0], top[1]); g.rotate(swing * (s > 0 ? 1 : 1));
      g.strokeStyle = "#ece6d8"; g.lineWidth = Math.max(1, u * 0.03); g.beginPath(); g.moveTo(0, 0); g.lineTo(0, u * 0.22); g.stroke();
      inked(g, "#fbf6ee", Math.max(1, u * 0.012), (c) => { c.moveTo(0, u * 0.2); c.lineTo(-u * 0.07, u * 0.33); c.lineTo(u * 0.07, u * 0.33); c.closePath(); });
      g.restore();
    }]);
  }
  for (const s of [-1, 1]) items.push([C.Z1 - 0.1, () => {   // 가로 손잡이 봉 (긴 줄)
    const a = P(s * 0.78, -0.66, C.Z0 + 0.2), b = P(s * 0.78, -0.66, C.Z1);
    g.strokeStyle = THEME.ink; g.lineWidth = Math.max(2, f * 0.045 / (C.Z0 + 0.2)); g.beginPath(); g.moveTo(a[0], a[1]); g.lineTo(b[0], b[1]); g.stroke();
    g.strokeStyle = "#cfd3d6"; g.lineWidth = Math.max(1, f * 0.02 / (C.Z0 + 0.2)); g.stroke();
  }]);
  for (const p of INTRO_SCENE.passengers) items.push([p.z, () => {
    const X = p.sit ? p.side * (C.HW - C.seat * 0.55) : p.x, base = P(X, C.FL, p.z), u = f / p.z * 0.6;
    paintPassenger(g, base[0], base[1], u, Math.max(1, lw * 1.6 / p.z), p.sit, p.cloth, p.hair, p.doze, now, st, since, false, p.bag);
  }]);
  items.push([INTRO_SCENE.me.z, () => {
    const m = INTRO_SCENE.me, base = P(m.x, C.FL, m.z), u = f / m.z * 0.6;
    paintPassenger(g, base[0], base[1], u, Math.max(1.2, lw * 1.6 / m.z), 0, THEME.jobs[S.job] ? THEME.jobs[S.job].shirt : "#2d3a4f", "#2a1d14", 1, now, st, since, true, 1);
  }]);
  items.sort((a, b) => b[0] - a[0]);
  for (const it of items) it[1]();
}

function paintPassenger(g, x, floorY, u, lw, sit, cloth, hair, doze, now, st, since, me, bag) {
  const lean = st >= 2 ? Math.min(0.5, since * 1.2) * (me ? 1.3 : 1) : Math.sin(now / 900 + x) * 0.03;
  const h = sit ? u * 1.7 : u * 2.9;
  const baseY = sit ? floorY - u * 0.78 : floorY;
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
  if (bag && sit) inked(g, "#4a3a2a", lw, (c) => rrect(c, -u * 0.45, bodyTop + u * 0.75, u * 0.9, u * 0.5, u * 0.08));   // 무릎 위 가방
  if (bag && !sit) inked(g, "#3a3a44", lw, (c) => rrect(c, -u * 0.62, bodyTop + u * 0.2, u * 0.28, u * 0.75, u * 0.1));   // 멘 가방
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
