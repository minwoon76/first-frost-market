"use strict";
// ── 손에 닿는 것: 대상 표시, 눌러서 하기, 주운 물건 날아가기 ──────────
// 1) E 키로 할 행동의 대상(풀, 나무, 사람, 불...)에 발밑 테두리와 "E 행동" 표를 띄운다.
// 2) 땅 위 물건·사람·불을 누르면(마우스, 손가락) 그쪽으로 걸어가서 그 일을 한다.
// 3) 주운 물건 그림이 가방 칸으로 날아간다.

const INTERACT = {
  reach: 1.9,        // 이만큼 가까워지면 눌렀던 일을 한다 (m)
  pickRadius: 1.6,   // 누른 곳에서 이 거리 안의 것을 고른다 (m)
  giveUp: 12,        // 이 초 안에 못 닿으면 그만둔다
  bowShoot: 10,      // 활이 있으면 짐승과 이만큼 떨어져 멈춰 쏜다 (가까울수록 잘 맞는다, 겨울 사슴은 8m 넘게서 알아챈다)
};

// 지금 화면의 카메라 (render.js 가 매 장면 채운다)
const CAM = { left: 0, top: 0, sc: 16 };

// ── 1) 대상 표시 ──
function focusTarget() {
  const a = ctxActs[0];
  return a && a[3] && a[1] ? a : null;
}
// 땅에 그린다 (서 있는 것들보다 먼저)
function drawFocusGround(toX, toY, sc, now) {
  const tgts = [];
  const a = focusTarget(); if (a) tgts.push([a[3], 1]);
  if (S.auto && (!a || dist(a[3].x, a[3].y, S.auto.x, S.auto.y) > 0.4)) tgts.push([S.auto, 0.7]);
  for (const [t, k] of tgts) {
    const x = toX(t.x), y = toY(t.y), pulse = 1 + Math.sin(now / 220) * 0.06;
    const rx = sc * (t.kind === "tree" ? 1.15 : t.kind === "fire" ? 1.3 : t.kind === "person" ? 0.75 : 0.8) * pulse;
    ctx.save();
    ctx.globalAlpha = k;
    ctx.lineWidth = Math.max(2.5, sc * 0.12); ctx.strokeStyle = "rgba(43,29,20,0.55)";
    ctx.beginPath(); ctx.ellipse(x, y + 1.5, rx, rx * 0.42, 0, 0, TAU); ctx.stroke();
    ctx.strokeStyle = "#ffd36a"; ctx.setLineDash([sc * 0.35, sc * 0.22]); ctx.lineDashOffset = -now / 60;
    ctx.beginPath(); ctx.ellipse(x, y, rx, rx * 0.42, 0, 0, TAU); ctx.stroke();
    ctx.restore();
  }
}
// 이름표처럼 맨 위에 그린다
function drawFocusLabel(toX, toY, sc, now) {
  const a = focusTarget(); if (!a || !S.playing) return;
  const t = a[3];
  const lift = t.kind === "tree" ? sc * 3.4 : t.kind === "person" ? sc * 2.9 : t.kind === "fire" ? sc * 1.9 : sc * 1.5;
  const x = toX(t.x), y = toY(t.y) - lift + Math.sin(now / 300) * 2;
  const key = isTouch ? "누르기" : "E";
  const text = a[0];
  ctx.save();
  ctx.font = `15px ${THEME.fontBold}`;
  const kw = ctx.measureText(key).width + 12, tw = ctx.measureText(text).width;
  const w = kw + tw + 16, h = 28, x0 = x - w / 2, y0 = y - h;
  ctx.fillStyle = "rgba(43,29,20,0.92)"; ctx.strokeStyle = "#2b1d14"; ctx.lineWidth = 3;
  ctx.beginPath(); rrect(ctx, x0, y0, w, h, 10); ctx.fill(); ctx.stroke();
  // 꼬리
  ctx.beginPath(); ctx.moveTo(x - 6, y0 + h - 1); ctx.lineTo(x, y0 + h + 7); ctx.lineTo(x + 6, y0 + h - 1); ctx.fill();
  ctx.fillStyle = "#ffd36a"; ctx.beginPath(); rrect(ctx, x0 + 5, y0 + 4, kw, h - 8, 6); ctx.fill();
  ctx.fillStyle = "#2b1d14"; ctx.textBaseline = "middle"; ctx.textAlign = "center"; ctx.fillText(key, x0 + 5 + kw / 2, y0 + h / 2 + 1);
  ctx.fillStyle = "#fff4dc"; ctx.textAlign = "left"; ctx.fillText(text, x0 + kw + 11, y0 + h / 2 + 1);
  ctx.restore();
}

// ── 2) 눌러서 하기 ──
// 화면의 한 점 → 땅 위 대상 찾기
function pickAt(sx, sy) {
  const wx = CAM.left + sx / CAM.sc, wy = CAM.top + sy / CAM.sc;
  let best = null, bd = INTERACT.pickRadius;
  const consider = (x, y, kind, h, extra) => {
    // 서 있는 것은 발밑에서 위로 h 만큼 높이가 있다: 그 세로 막대와 누른 점 사이 거리
    const dy = wy > y ? wy - y : wy < y - h ? (y - h) - wy : 0;
    const d = Math.hypot(wx - x, dy * 0.8);
    if (d < bd) { bd = d; best = Object.assign({ x, y, kind }, extra || {}); }
  };
  for (const p of curPeople()) if (!S.me || p[0] !== S.me.id) consider(p[1], p[2], "person", 2.2, { pid: p[0] });
  for (const f of S.fires) consider(f[1], f[2], "fire", 1.2);
  for (const st of S.structs) consider(st[2], st[3], "struct", 2.2);
  for (const g of S.graves) consider(g[1], g[2], "grave", 1);
  for (const a of S.animals) consider(a[2], a[3], "animal", 1.2, { aid: a[0] });
  const bx = Math.floor(wx / 20), by = Math.floor(wy / 20);
  for (let i = bx - 1; i <= bx + 1; i++) for (let j = by - 1; j <= by + 2; j++) for (const r of S.buckets.get(i + "," + j) || []) {
    if (r.amt <= 0) continue;
    consider(r.x, r.y, r.kind, r.kind === "tree" ? 4 : r.kind === "bush" ? 1.4 : 0.9, { id: r.id });
  }
  return best;
}
function startAuto(t) {
  // 이미 그 자리에서 하고 있는 일을 다시 눌러도 처음부터 다시 하지 않는다
  if (S.me && S.me.act && S.pos && dist(t.x, t.y, S.pos.x, S.pos.y) <= INTERACT.reach) return;
  S.auto = Object.assign({ since: performance.now() }, t);
  Snd.play && Snd.play("pick", 0.3);
}
function cancelAuto() { S.auto = null; }
// 매 장면: 눌렀던 대상으로 걸어가는 방향 (readInput 이 쓴다)
function autoSteer() {
  const a = S.auto; if (!a || !S.pos) return null;
  if (performance.now() - a.since > INTERACT.giveUp * (a.kind === "animal" ? 4 : 1) * 1000) {
    if (a.kind === "animal" && a.aid != null) { S.wary = S.wary || {}; S.wary[a.aid] = performance.now() + 60000; }   // 놓친 짐승은 한동안 다른 짐승을 노린다
    S.auto = null; return null;
  }   // 짐승 쫓기는 더 오래
  if (a.kind === "animal") { // 짐승은 움직인다: 따라가며, 가까우면 살금살금, 닿으면 찌른다
    const an = a.aid != null ? S.animals.find((x) => x[0] === a.aid) : null;
    if (an) { a.x = an[2]; a.y = an[3]; }
    const da = dist(a.x, a.y, S.pos.x, S.pos.y);
    if (an && an[1] === "horse" && S.me.inv["콩"] && !S.me.inv["말"]) {   // 들말: 콩을 쥐고 살금살금 다가가 건넨다 (찌르거나 쏘지 않는다)
      a.sneak = da < 14;
      if (da <= ((S.balance || {})["horse.reach"] ?? 3) - 0.4) { send({ t: "horse_feed", id: an[0] }); S.auto = null; return null; }
      return { x: (a.x - S.pos.x) / da, y: (a.y - S.pos.y) / da };
    }
    const bow = S.me.inv["활"] && (S.me.inv["화살"] || S.me.inv["깃 화살"]);
    a.sneak = da < (bow ? 16 : 10);   // 사슴은 걸어서 6m, 토끼는 3.5m 에서 알아챈다 (겨울엔 더 멀리서. 지연을 생각해 넉넉히)
    if (da <= (S.me.inv["돌창"] || S.me.inv["청동 검"] ? 2.8 : 2.0) && (S.me.inv["돌창"] || S.me.inv["돌도끼"] || S.me.inv["청동 검"])) { send({ t: "attack" }); S.auto = null; return null; }
    if (bow && an && da <= INTERACT.bowShoot) { send({ t: "shoot", id: an[0] }); S.auto = null; return null; }   // 활이 있으면 맞히기 좋은 거리에서 멈춰 쏜다
    if (da < 0.8) { S.auto = null; return null; }
    return { x: (a.x - S.pos.x) / da, y: (a.y - S.pos.y) / da };
  }
  if (a.kind === "tiger") {   // 구덩이 속 호랑이: 창 끝이 닿는 거리(앞발 밖)에 서서 찌른다. 활이면 멀찍이서 쏜다
    const tg = (S.tigers || []).find((t) => t[0] === a.tid && t[4] === "trapped"); if (!tg) { S.auto = null; return null; }
    a.x = tg[1]; a.y = tg[2];
    const dt = dist(a.x, a.y, S.pos.x, S.pos.y), spear = S.me.inv["돌창"] || S.me.inv["청동 검"], bow = S.me.inv["활"] && (S.me.inv["화살"] || S.me.inv["깃 화살"]);
    if (bow && !spear && dt <= INTERACT.bowShoot) { send({ t: "shoot" }); S.auto = null; return null; }
    const stand = spear ? 2.7 : 2.0;
    if (spear && dt < 2.25) return { x: (S.pos.x - a.x) / Math.max(dt, 0.01), y: (S.pos.y - a.y) / Math.max(dt, 0.01) };   // 앞발이 닿는 거리: 한 걸음 물러선다
    if (dt <= stand + 0.2) { if (spear || S.me.inv["돌도끼"]) send({ t: "attack" }); S.auto = null; return null; }
    { const ux = (S.pos.x - a.x) / Math.max(dt, 0.01), uy = (S.pos.y - a.y) / Math.max(dt, 0.01); a.stopAt = { x: a.x + ux * stand, y: a.y + uy * stand }; }   // 창 끝 자리에서 서버가 멈춘다 (화면이 느려도 앞발 안으로 넘어가지 않게)
    a.sneak = dt < stand + 6;   // 창 끝 거리 가까이에선 살금살금 (빠른 배속 시험에서 서버 쪽 걸음이 앞질러 앞발 안으로 들어가던 것) (한 걸음에 앞발 안으로 넘어 들어가지 않게, 느린 연결·빠른 배속에서도)
    return { x: (a.x - S.pos.x) / dt, y: (a.y - S.pos.y) / dt };
  }
  if (a.kind === "person" && a.pid != null) { const q = curPeople().find((q) => q[0] === a.pid); if (q) { a.x = q[1]; a.y = q[2]; } }   // 사람도 움직인다
  if (a.kind === "dog" && a.did != null) { const dg = (S.dogs || []).find((d) => d[0] === a.did); if (dg) { a.x = dg[1]; a.y = dg[2]; a.sneak = !dg[4] && dist(dg[1], dg[2], S.pos.x, S.pos.y) < 10; } }   // 강아지는 움직인다: 가까우면 살금살금 (뛰면 달아난다)
  if (a.sneakR != null) a.sneak = dist(a.x, a.y, S.pos.x, S.pos.y) < a.sneakR;   // 여치(663장) 처럼 다가가면 달아나는 것은 가까이서 살금살금
  const d = dist(a.x, a.y, S.pos.x, S.pos.y);
  if (d <= (a.kind === "spot" && a.strict && !a.want ? 0.7 : INTERACT.reach)) {   /* 재미 시험 121: 짓는 빈 자리(strict spot)에 1.9m 앞에서 멈춰 곁 지은 것 4m 안 → "여기엔 못 짓는다" (장독 자리↔빈 자리) */
    // 닿았다: 이 대상에 맞는 첫 행동을 한다
    // 돈이 드는 일(가판에서 사기)은 닿자마자 하지 않는다. 가서 고르게 한다
    const here = (c) => c[1] && c[3] && (dist(c[3].x, c[3].y, a.x, a.y) < 0.5 || (a.kind === "river" && c[3].kind === "river")) && !/ 사기 · /.test(c[0]);   // 강가는 어디서든 긷는다
    const act = (a.want && ctxActs.find((c) => (here(c) || (a.kind === "spot" && c[1] && !c[3])) && c[0].includes(a.want))) || (a.strict ? null : ctxActs.find(here) || ctxActs.find((c) => c[1] && c[3] && c[3].kind === a.kind && c[3].id != null && dist(c[3].x, c[3].y, S.pos.x, S.pos.y) <= INTERACT.reach + 0.5));   // 같은 종류 자원이 곁에 있으면 그것이라도 (run34 210일째: 겨울 아침 풀 곁에 서서 단추를 못 찾고 세 시간 얼어 죽음)   // strict: 가기만 한다 (만들러 불가에 갈 때)   // 안내가 바라는 일(예: 장작 패기)이 먼저
    if (act) act[1]();
    else if (a.kind === "person" && a.pid) send({ t: "greet", id: a.pid });
    S.auto = null; return null;
  }
  a.stopAt = { x: a.x, y: a.y };   // 사람·개도 지금 선 자리로 (run34 193일째: 화면이 멈춘 사이 낡은 방향으로 이웃을 지나쳐 50m 어둠 속으로 걸어 나갔다)   // 서 있는 대상: 서버가 그 점으로 곧게 몰고 거기서 멈춘다 (늦은 화면에서 불가 둘레를 빙빙 돌던 것, run34 186일째)   // 자리로 갈 땐 서버가 그 점에서 멈춘다 (빠른 배속·느린 화면에서 좁은 열차 칸을 지나쳐 어둠으로 나가지 않게, run34 175일째)
  const ux = (a.x - S.pos.x) / d, uy = (a.y - S.pos.y) / d;
  // 재미 시험 67: r34 92일째 소나기 뒤 불어난 강을 곧장 건너 집에 가다 물살에 휩쓸려 체력 86→74 → 불어난 강물 앞에서는 멈춘다 (낮에만: 밤엔 강가에 서 있는 게 더 위험하다. 뗏목·통나무배가 있으면 그대로. 서버 물살은 다리 위도 휩쓴다)
  if (typeof floodedAt === "function" && (GUIDE.darkNow || 0) < 0.45 && ((S.wx && S.wx.flood) || 0) > 0.5 && floodedAt(S.pos.x, S.pos.y, 0) && ux * (S.pos.x < riverX(S.pos.y) ? -1 : 1) < 0.2 && !(S.me && (S.me.inv["떼배"] || S.me.inv["통나무배"]))) return { x: S.pos.x < riverX(S.pos.y) ? -1 : 1, y: 0 };   // 이미 물살 속이면 강 쪽으로는 한 걸음도 들이지 말고 곧장 물 밖으로
  if (typeof floodedAt === "function" && (GUIDE.darkNow || 0) < 0.45 && ((S.wx && S.wx.flood) || 0) > 0.5 && !floodedAt(S.pos.x, S.pos.y, 0) && floodedAt(S.pos.x + ux * 2, S.pos.y + uy * 2, 0) && !(S.me && (S.me.inv["떼배"] || S.me.inv["통나무배"]))) {
    if (!(S.floodStopT > performance.now()) && typeof toast === "function") toast("강물이 불었다. 물이 빠질 때까지 건너지 말자", "warn");
    S.floodStopT = performance.now() + 20000;
    const away = S.pos.x < riverX(S.pos.y) ? -1 : 1;   // 물이 아직 차오르면 물가에 붙어 서지 말고 몇 걸음 물러선다
    if (floodedAt(S.pos.x - away * 6, S.pos.y, 0)) { a.stopAt = null; return { x: away, y: 0 }; }   // stopAt 이 있으면 서버가 그 점으로 곧게 몬다 → 비켜 걸을 땐 지운다
    S.auto = null; return null;
  }
  // 재미 시험 134: r34 234일째 겨울 첫날 들벼로 가는 곧은 길이 굽은 강 살얼음을 밟아 열 번 넘게 빠지고 쓰러졌다 → 장대 없으면 살얼음 위로는 들어서지 않고 강둑을 따라 돈다
  if (S.wx && S.wx.thinIce && !(S.me && S.me.inv["장대"])) {
    const onIce = (x, y) => Math.abs(x - riverX(y)) < riverW(y) / 2 + 0.5 && !S.structs.some((st) => st[1] === "다리" && Math.abs(y - st[3]) < ((S.balance || {})["bridge.half"] ?? 1.6) - 0.3 && Math.abs(x - riverX(st[3])) < riverW(st[3]) / 2 + 2.5);   /* 서버 on_bridge 와 같게 (넓게 잡으면 다리 곁 얼음을 밟는다) */   /* 재미 시험: r34 330일째 다리 가운데 8m 밖(넓은 강)은 얼음으로 쳐서 다리 머리에서 "장대 없이 건너지 말자" 147번 → 다리 줄 위 전체 */
    const tSide = a.x < riverX(a.y) ? -1 : 1;
    {   /* 다리 위에선 건너편 뭍에 닿을 때까지 다리 줄을 따라 곧게 (비스듬히 가면 다리 곁 얼음을 밟는다) */
      const hb = (S.balance || {})["bridge.half"] ?? 1.6, onB = S.structs.find((st) => st[1] === "다리" && Math.abs(S.pos.y - st[3]) < hb + 1 && Math.abs(S.pos.x - riverX(st[3])) < riverW(st[3]) / 2 + 0.5);
      if (onB && (S.pos.x - riverX(onB[3])) * tSide < riverW(onB[3]) / 2 + 0.5 && Math.abs(a.x - riverX(a.y)) > riverW(a.y) / 2) { const vy = Math.max(-0.7, Math.min(0.7, (onB[3] - S.pos.y) * 1.2)), n = Math.hypot(1, vy); a.stopAt = null; return { x: tSide / n, y: vy / n }; }
    }
    if (!onIce(a.x, a.y)) {
      if (onIce(S.pos.x, S.pos.y)) { a.stopAt = null; return { x: S.pos.x < riverX(S.pos.y) ? -1 : 1, y: 0 }; }   // 이미 얼음 위면 가까운 뭍으로 곧장
      if (onIce(S.pos.x + ux * 2.5, S.pos.y + uy * 2.5)) {
        const side = S.pos.x < riverX(S.pos.y) ? -1 : 1;
        if (side !== tSide) {   /* 재미 시험: r34 397일째 집이 살얼음 건너편, 20m 곁에 다리가 있는데 멈춰 서서 반나절 → 다리가 있으면 다리로 돌아 건넌다 */
          const half = (S.balance || {})["bridge.half"] ?? 1.6, br = S.structs.filter((st) => st[1] === "다리" && dist(st[2], st[3], S.pos.x, S.pos.y) < 400).sort((p, q) => Math.abs(p[3] - S.pos.y) + Math.abs(p[3] - a.y) - Math.abs(q[3] - S.pos.y) - Math.abs(q[3] - a.y))[0];
          if (br) { const w = riverW(br[3]) / 2 + 2.5, my = { x: riverX(br[3]) + side * w, y: br[3] }, d0 = dist(my.x, my.y, S.pos.x, S.pos.y); a.stopAt = null; if (d0 < 1.5 || (Math.abs(S.pos.y - br[3]) < half + 1 && Math.abs(S.pos.x - riverX(br[3])) < w)) { const vy = Math.max(-0.7, Math.min(0.7, (br[3] - S.pos.y) * 0.8)), n = Math.hypot(1, vy); return { x: tSide / n, y: vy / n }; } return d0 < 1.5 ? { x: tSide, y: 0 } : { x: (my.x - S.pos.x) / d0, y: (my.y - S.pos.y) / d0 }; }
          if (typeof toast === "function") toast("강 얼음이 얇다. 장대 없이 건너지 말자", "warn"); S.auto = null; return null;
        }
        const sy = Math.sign(uy) || 1;   // 강둑을 따라 위아래로 (물에서 한 걸음 떨어져)
        a.stopAt = null;
        return onIce(S.pos.x, S.pos.y + sy * 2.5) ? { x: side, y: sy * 0.5 } : { x: 0, y: sy };
      }
    }
  }
  {   /* 재미 시험 119: r34 359일째 같은 강가 위쪽 구리돌(500m)로 가는 곧은 길이 굽은 강물 가장자리를 밟아 "물에서 나오자" 12번, 체온 75→40 → 건널 일 없으면 물에 안 들어서고 강둑을 따라 걷는다 */
    const frozen = S.wx && S.wx.season === "겨울" && !S.wx.thinIce, boat = S.me && (S.me.inv["떼배"] || S.me.inv["통나무배"]);
    const inRiv = (x, y) => Math.abs(x - riverX(y)) < riverW(y) / 2 + 0.3 && !S.structs.some((st) => (st[1] === "다리" || st[1] === "징검다리") && (dist(st[2], st[3], x, y) < 8 || (st[1] === "다리" && Math.abs(y - st[3]) < ((S.balance || {})["bridge.half"] ?? 1.6) + 1 && Math.abs(x - riverX(st[3])) < riverW(st[3]) / 2 + 5)));   /* 재미 시험: r34 389일째 넓은 강(23m) 다리 끝 쪽을 강물로 쳐 비켜 걷다 다리 위 568,639 에서 2시간 → 살얼음 onIce 처럼 다리 줄 위 전체 */
    if (!frozen && !boat && !inRiv(a.x, a.y) && (a.x < riverX(a.y)) === (S.pos.x < riverX(S.pos.y))) {
      const side = S.pos.x < riverX(S.pos.y) ? -1 : 1;
      if (inRiv(S.pos.x, S.pos.y)) { a.stopAt = null; return { x: side, y: 0 }; }
      if (inRiv(S.pos.x + ux * 2.5, S.pos.y + uy * 2.5)) { const sy = Math.sign(uy) || 1; a.stopAt = null; return inRiv(S.pos.x, S.pos.y + sy * 2.5) ? { x: side, y: sy * 0.5 } : { x: 0, y: sy }; }
    }
  }
  return { x: ux, y: uy };
}
cv.addEventListener("pointerdown", (e) => {
  if (!S.playing || !S.me || !S.me.alive) return;
  if (e.pointerType === "mouse" && e.button !== 0) return;
  const t = pickAt(e.clientX, e.clientY);
  if (t) startAuto(t);
  else if (e.pointerType === "mouse") { // 빈 땅: 그곳으로 걸어간다
    startAuto({ x: CAM.left + e.clientX / CAM.sc, y: CAM.top + e.clientY / CAM.sc, kind: "spot" });
  }
});
cv.addEventListener("pointermove", (e) => {
  if (!S.playing || e.pointerType !== "mouse") return;
  cv.style.cursor = pickAt(e.clientX, e.clientY) ? "pointer" : "default";
});

// ── 3) 주운 물건이 가방으로 날아간다 ──
function flyToBag(item) {
  if (!S.pos) return;
  const slot = [...document.querySelectorAll("#inv .slot")].find((d) => d.querySelector(".nm") && d.querySelector(".nm").textContent === item) || $("inv");
  const r = slot.getBoundingClientRect();
  const sx = (S.pos.x - CAM.left) * CAM.sc, sy = (S.pos.y - 1.4 - CAM.top) * CAM.sc;
  const el = document.createElement("div"); el.className = "fly"; el.innerHTML = iconImg(item);
  el.style.left = sx + "px"; el.style.top = sy + "px";
  document.body.appendChild(el);
  const tx = r.left + r.width / 2 - sx, ty = r.top + r.height / 2 - sy;
  el.animate([
    { transform: "translate(-50%,-50%) scale(0.6)", opacity: 0 },
    { transform: `translate(calc(-50% + ${tx * 0.15}px), calc(-50% + ${ty * 0.15 - 40}px)) scale(1.25)`, opacity: 1, offset: 0.3 },
    { transform: `translate(calc(-50% + ${tx}px), calc(-50% + ${ty}px)) scale(0.7)`, opacity: 0.9 },
  ], { duration: 650, easing: "cubic-bezier(.4,.1,.5,1)" }).onfinish = () => {
    el.remove();
    const s2 = [...document.querySelectorAll("#inv .slot")].find((d) => d.querySelector(".nm") && d.querySelector(".nm").textContent === item);
    if (s2) { s2.classList.remove("bump"); void s2.offsetWidth; s2.classList.add("bump"); }
  };
}
