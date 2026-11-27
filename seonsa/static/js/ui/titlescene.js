"use strict";
// ── 시작 화면 그림: 해 진 강가, 부서진 2호선, 모닥불 곁 다섯 사람, 숲속 호랑이 눈 ──
// 게임과 같은 그림 도구로 그린다. 위치는 모닥불을 (0,0)으로 한 m 단위.

const TITLE_SCENE = {
  people: [
    ["회사원", -1.9, -0.2, 0], ["간호사", 1.9, -0.3, Math.PI], ["요리사", -1.1, 1.5, -Math.PI / 2],
    ["체육교사", 1.3, 1.6, -Math.PI / 2], ["공대생", 0.3, -1.8, Math.PI / 2],
  ],
  trees: [[-8, -6], [-10.5, -1], [-7.5, 3.5], [-12, 5], [9, 4.5], [12, 1], [5.5, 7.5], [-4, 8], [-14, -5], [15, 6]],
  bushes: [[-4.5, -3.2], [4.2, 3.2], [-5.5, 5.4]],
  grass: [[3, -2.6], [-3.2, 2.4], [6.5, -0.5], [-2, -4]],
  stones: [[2.6, 2.7], [-6, 0.4]],
  wreck: [8, -6.5, -0.32, 18, 3.2],
};
let titleGround = null;
function drawTitleScene(now, dt) {
  const sc = clamp(Math.min(W, H * 1.15) / 11, 26, 90);
  const ox = W * (W > 760 ? 0.64 : 0.5), oy = H * (W > 760 ? 0.66 : 0.72);
  const toX = (x) => ox + x * sc, toY = (y) => oy + y * sc;
  ctx.setTransform(DPR, 0, 0, DPR, 0, 0);
  // 땅
  if (!titleGround || titleGround.w !== W || titleGround.h !== H) {
    const c = document.createElement("canvas"); c.width = W; c.height = H; const g = c.getContext("2d");
    const G = THEME.ground[4]; g.fillStyle = `rgb(${G[0]},${G[1]},${G[2]})`; g.fillRect(0, 0, W, H);
    for (let i = 0; i < W * H / 900; i++) {
      const x = hash(i, 1) * W, y = hash(i, 2) * H, h = hash(i, 3);
      g.strokeStyle = h < 0.5 ? "rgba(92,140,52,0.8)" : "rgba(176,210,104,0.7)"; g.lineWidth = Math.max(1, sc * 0.05); g.lineCap = "round";
      const s = sc * (0.2 + h * 0.15); g.beginPath(); g.moveTo(x - s * 0.5, y - s); g.lineTo(x, y); g.lineTo(x + s * 0.1, y - s * 1.2); g.moveTo(x, y); g.lineTo(x + s * 0.5, y - s * 0.9); g.stroke();
    }
    // 강
    const rx = (y) => toX(-15 + Math.sin(y / 3) * 0.8) - (oy - y) * 0.25;
    g.fillStyle = THEME.ground[1].length ? `rgb(${THEME.ground[1].join(",")})` : "#d6be8a";
    g.beginPath(); for (let y = -20; y <= H + 20; y += 10) g.lineTo(rx(y) + sc * 3.2, y); for (let y = H + 20; y >= -20; y -= 10) g.lineTo(rx(y) - sc * 30, y); g.fill();
    g.fillStyle = THEME.water.deep; g.beginPath(); for (let y = -20; y <= H + 20; y += 10) g.lineTo(rx(y) + sc * 1.6, y); for (let y = H + 20; y >= -20; y -= 10) g.lineTo(rx(y) - sc * 30, y); g.fill();
    g.strokeStyle = THEME.water.foam; g.lineWidth = Math.max(2, sc * 0.1); g.beginPath(); for (let y = -20; y <= H + 20; y += 10) g.lineTo(rx(y) + sc * 1.6, y); g.stroke();
    titleGround = { cv: c, w: W, h: H };
  }
  ctx.drawImage(titleGround.cv, 0, 0, W, H);
  // 서 있는 것들
  const T = TITLE_SCENE, items = [];
  const savedPos = S.pos, savedWreck = S.wreck; S.pos = { x: -999, y: -999 };
  S.wreck = T.wreck;
  items.push([T.wreck[1], () => drawWreck(toX, toY, sc, false)]);
  T.trees.forEach(([x, y], i) => items.push([y, () => drawTree({ id: i + 3, x, y, amt: 0 }, toX(x), toY(y), sc, false)]));
  T.bushes.forEach(([x, y], i) => items.push([y, () => drawRes({ id: i, kind: "bush", x, y, amt: 2 }, toX(x), toY(y), sc, now)]));
  T.grass.forEach(([x, y], i) => items.push([y, () => drawRes({ id: i, kind: "grass", x, y, amt: 2 }, toX(x), toY(y), sc, now)]));
  T.stones.forEach(([x, y], i) => items.push([y, () => drawRes({ id: i, kind: "stone", x, y, amt: 1 }, toX(x), toY(y), sc, now)]));
  items.push([0, () => drawFire([1, 0, 0, 500, true, { "장작": 5 }], toX(0), toY(0), sc, now)]);
  T.people.forEach(([job, x, y, f], i) => {
    const col = (jobs[job] && jobs[job].color) || THEME.jobs[job].shirt;
    items.push([y, () => drawPerson([i + 1, x, y, f, i === 2 ? 16 : 0, job, col, null], toX(x), toY(y), sc, now, false, false)]);
  });
  items.sort((a, b) => a[0] - b[0]); for (const it of items) it[1]();
  S.wreck = savedWreck;
  drawParticles(toX, toY, sc, dt);
  S.pos = savedPos;
  // 밤: 모닥불 빛만 남긴다
  const dw = dark.width, dh = dark.height, k = dw / W;
  dctx.globalCompositeOperation = "source-over"; dctx.clearRect(0, 0, dw, dh);
  const N = THEME.night; dctx.fillStyle = `rgba(${N[0]},${N[1]},${N[2]},0.86)`; dctx.fillRect(0, 0, dw, dh);
  dctx.globalCompositeOperation = "destination-out";
  const fl = 1 + Math.sin(now / 90) * 0.03 + Math.random() * 0.02, R = sc * 6.5 * fl * k, fx = toX(0) * k, fy = toY(-0.6) * k;
  const gr = dctx.createRadialGradient(fx, fy, 0, fx, fy, R); gr.addColorStop(0, "rgba(0,0,0,1)"); gr.addColorStop(0.5, "rgba(0,0,0,0.85)"); gr.addColorStop(1, "rgba(0,0,0,0)");
  dctx.fillStyle = gr; dctx.beginPath(); dctx.arc(fx, fy, R, 0, TAU); dctx.fill();
  ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.drawImage(dark, 0, 0, cv.width, cv.height); ctx.setTransform(DPR, 0, 0, DPR, 0, 0);
  ctx.globalCompositeOperation = "lighter";
  const L = THEME.fireLight, g2 = ctx.createRadialGradient(toX(0), toY(-0.6), 0, toX(0), toY(-0.6), sc * 5);
  g2.addColorStop(0, `rgba(${L[0]},${L[1]},${L[2]},0.32)`); g2.addColorStop(1, "rgba(255,100,20,0)");
  ctx.fillStyle = g2; ctx.beginPath(); ctx.arc(toX(0), toY(-0.6), sc * 5, 0, TAU); ctx.fill();
  ctx.globalCompositeOperation = "source-over";
  // 숲속 눈빛
  const blinkCycle = (now / 1000) % 7;
  if (blinkCycle > 0.2) {
    const a = 0.55 + 0.35 * Math.sin(now / 500);
    const ex = toX(-9.3), ey = toY(1.2);
    ctx.fillStyle = `rgba(255,220,90,${a})`; ctx.shadowColor = "rgba(255,200,60,0.9)"; ctx.shadowBlur = 12;
    ctx.beginPath(); ctx.ellipse(ex, ey, sc * 0.11, sc * 0.07, 0.1, 0, TAU); ctx.ellipse(ex + sc * 0.42, ey + sc * 0.03, sc * 0.11, sc * 0.07, -0.1, 0, TAU); ctx.fill();
    ctx.shadowBlur = 0;
  }
  drawVignette();
}
