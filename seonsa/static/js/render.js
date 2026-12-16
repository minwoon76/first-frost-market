"use strict";

// ── 그리기 ─────────────────────────────────────
const dark = document.createElement("canvas"); const dctx = dark.getContext("2d");
let W = 0, H = 0, DPR = 1;
function resize() {
  DPR = Math.min(window.devicePixelRatio || 1, 2);
  W = innerWidth; H = innerHeight;
  cv.width = W * DPR; cv.height = H * DPR;
  dark.width = Math.ceil(W / 2); dark.height = Math.ceil(H / 2);
  const short = Math.min(W, H), s = clamp(short / (short < 600 ? THEME.viewMetersPhone : THEME.viewMeters), 16, 34);
  if (Math.abs(s - S.scale) > 0.5) { S.scale = s; chunkCache.clear(); }
}
addEventListener("resize", resize); resize();

let lastT = performance.now();
let ambT = 0;
function frame(now) {
  const dt = Math.min(0.05, (now - lastT) / 1000); lastT = now;
  requestAnimationFrame(frame);
  if (S.trainLeft != null && $("black").classList.contains("show") && $("black").classList.contains("train")) { drawTrainRide(now, dt, S.trainLeft); return; }
  if ($("intro").classList.contains("show")) { Snd.scene({ title: false, dead: true }); drawIntroScene(now, dt); return; }   // 열차 안 장면은 접속해도 끝까지
  if (!S.grid || !S.pos) {
    // 사고 장면은 음악 없이 (열차 소리만), 이름 고르기·죽음 화면은 잔잔한 곡
    Snd.scene({ title: !$("intro").classList.contains("show") && !$("title").classList.contains("show"), dead: $("intro").classList.contains("show") || $("title").classList.contains("show") });
    if ($("intro").classList.contains("show")) drawIntroScene(now, dt); else drawTitleScene(now, dt); return;
  }
  if (S.playing) { sendInput(now); predict(dt); renderContext(); if (typeof mapTick === "function") mapTick(now); }
  draw(now, dt);
  if (S.chgShow && now - S.chgShow.t < 5000) drawTangram(S.chgShow, now);   // 칠교 (612장): 모든 그림 위에
  if (S.bjrShow && now - S.bjrShow.t < 8000) drawStarChart(S.bjrShow, now);   // 별자리 (583장): 모든 그림 위에
  // 바탕 소리
  ambT -= dt;
  const snap = S.snaps[S.snaps.length - 1];
  if (Snd.ac && snap && ambT <= 0) {
    ambT = 0.4 + Math.random() * 1.2;
    if (snap.dark > 0.6) { if (Math.random() < 0.6) Snd.play("cricket", 0.5); } else if (Math.random() < 0.35) Snd.play("chirp", 0.6);
  }
  gameSounds(dt, snap);
  if (Snd.fireGain) {
    let near = 0; for (const f of S.fires) if (f[4]) near = Math.max(near, 1 - dist(f[1], f[2], S.pos.x, S.pos.y) / 25);
    const crack = near > 0 ? near * (0.05 + (Math.random() < 0.15 ? 0.25 : 0)) : 0;
    Snd.fireGain.gain.setTargetAtTime(crack, Snd.ac.currentTime, 0.02);
    Snd.fireRoar.gain.setTargetAtTime(near > 0 ? near * near * 0.25 : 0, Snd.ac.currentTime, 0.2);
    const c = cellAt(S.pos.x, S.pos.y); const rv = Math.abs(S.pos.x - riverX(S.pos.y));
    Snd.ambGain.gain.setTargetAtTime(0.02 + clamp(1 - rv / 60, 0, 1) * 0.12 + (c === 0 ? 0.05 : 0), Snd.ac.currentTime, 0.3);
  }
}
requestAnimationFrame(frame);

// 걸음·손일 소리와 음악 분위기
let stepAcc = 0, actT = 0, lastPos = null, owlT = 20;
function gameSounds(dt, snap) {
  const me = S.me;
  const act = me && me.act ? me.act[0] : null;
  if (act !== S.curAct) { if (act === "swing") Snd.play("swing"); if (S.curAct) S.lastAct = S.curAct; S.curAct = act; actT = 0; }
  if (act) S.lastAct = act;
  if (!Snd.ac) return;
  const deadNow = !me || !me.alive || !S.playing;
  Snd.scene({ night: snap && snap.night, duskSoon: snap && !snap.night && snap.dusk < 300, danger: dreadK, rain: S.wx && S.wx.w, sleep: act === "sleep", dead: deadNow && !(me && me.alive) });
  if (deadNow) return;
  // 걸음
  if (lastPos) {
    const d = dist(lastPos.x, lastPos.y, S.pos.x, S.pos.y);
    if (d < 2) { stepAcc += d; const stride = S.input.run ? 1.15 : 0.85; if (stepAcc > stride) { stepAcc = 0; Snd.step(cellAt(S.pos.x, S.pos.y), S.input.run); } }
  }
  lastPos = { x: S.pos.x, y: S.pos.y };
  // 손으로 하는 일: 일정한 박자로 소리
  if (act && act !== "sleep" && act !== "swing" && act !== "geune") {
    actT -= dt;
    if (actT <= 0) {
      let k = "knock", gap = 0.42;
      if (act === "gather") {
        const r = nearbyRes(2.8)[0], kind = r ? r.kind : "grass";
        k = { tree: "chop", stone: "clack", flint: "clack", grass: "rustle", bush: "rustle", clay: "dig", shell: "clack", copper: "clack", hemp: "rustle", wildrice: "rustle", herb: "rustle", tin: "clack", salt: "dig" }[kind] || "rustle";
        gap = k === "chop" ? 0.55 : k === "rustle" ? 0.32 : 0.45;
      } else if (act === "light") { k = Math.random() < 0.5 ? "rub" : "spark"; gap = 0.3; }
      else if (act === "revive" || act === "teach" || act === "steal") { k = "rustle"; gap = 0.6; }
      Snd.play(k, 0.75 + Math.random() * 0.25); actT = gap * (0.9 + Math.random() * 0.2);
    }
  }
  // 밤에 가끔 부엉이
  if (snap && snap.night) { owlT -= dt; if (owlT <= 0) { owlT = 25 + Math.random() * 40; Snd.play("owl", 0.8); } }
}

// 움직이는지 알아내기 (걷는 그림용)
const motion = new Map();
function isMoving(key, x, y, now) {
  let m = motion.get(key);
  if (!m) { m = { x, y, t: now, v: 0 }; motion.set(key, m); return false; }
  const dt = (now - m.t) / 1000;
  if (dt > 0) { const sp = dist(x, y, m.x, m.y) / dt; m.v = m.v * 0.7 + sp * 0.3; m.x = x; m.y = y; m.t = now; }
  if (motion.size > 400) motion.clear();
  return m.v > 0.4;
}

function draw(now, dt) {
  const sc = S.scale; const snap = S.snaps[S.snaps.length - 1];
  const darkness = snap ? snap.dark : 0;
  const { ps, ti } = interpolated();
  // 카메라 (사람 키의 절반만큼 위를 본다)
  let camX = S.pos.x, camY = S.pos.y - 0.8;
  if (S.shake > 0) { camX += (Math.random() - 0.5) * S.shake * 0.8; camY += (Math.random() - 0.5) * S.shake * 0.8; S.shake = Math.max(0, S.shake - dt * 2); }
  const vw = W / sc, vh = H / sc;
  const left = camX - vw / 2, top = camY - vh / 2;
  const toX = (x) => (x - left) * sc, toY = (y) => (y - top) * sc;
  CAM.left = left; CAM.top = top; CAM.sc = sc;
  ctx.setTransform(DPR, 0, 0, DPR, 0, 0);
  ctx.imageSmoothingEnabled = true;
  // 1) 땅
  const c0x = Math.floor(left / CHUNK), c0y = Math.floor(top / CHUNK), c1x = Math.floor((left + vw) / CHUNK), c1y = Math.floor((top + vh) / CHUNK);
  for (let cy = c0y; cy <= c1y; cy++) for (let cx = c0x; cx <= c1x; cx++) {
    const ch = getChunk(cx, cy);
    ctx.drawImage(ch, Math.floor(toX(cx * CHUNK)), Math.floor(toY(cy * CHUNK)), Math.ceil(CHUNK * sc) + 1, Math.ceil(CHUNK * sc) + 1);
  }
  if (S.wx.season !== "겨울") drawRiverRipples(top, vh, toX, toY, sc, now);
  if (S.wx.season === "겨울") { ctx.fillStyle = "rgba(248,251,255,0.58)"; ctx.fillRect(0, 0, ctx.canvas.width, ctx.canvas.height); drawRiverIce(top, vh, toX, toY, sc); }   // 겨울: 땅에 눈이 덮이고 강이 언다 (물건·사람은 그 위에 그린다)
  if (S.wx.flood > 0.2) drawFlood(top, vh, toX, toY, sc, now);
  if (S.ms && S.ms.length) drawSkips(S.ms, toX, toY, sc, now);
  if (S.yo && S.yo.length) drawSalmon(S.yo, toX, toY, sc, now);   // 강을 거슬러 뛰어오르는 연어 (187장)
  if (S.wx && S.wx.otter) drawOtters(S.wx.otter, toX, toY, sc, now);   // 수달 한 쌍 (257장)
  if (S.me && S.me.web) drawWeb(S.me.web, toX(S.me.web[0]), toY(S.me.web[1]), sc, now);   // 거미줄 (302장)
  if (S.me && S.me.ant) drawAnts(S.me.ant, toX(S.me.ant[0]), toY(S.me.ant[1]), sc, now);   // 개미 떼 (301장)
  if (S.me && S.me.yaksu) for (const [yx, yy] of S.me.yaksu) drawYaksu(yx, yy, toX(yx), toY(yy), sc, now);   // 약수터 (263장)
  if (S.pg && S.pg.length) drawTops(S.pg, toX, toY, sc, now);   // 얼음 위에서 도는 팽이 (175장)   // 물수제비 물결 (164장)
  if (S.fp && S.fp.length) drawFootprints(S.fp, toX, toY, sc);   // 눈 위 발자국 (157장)
  if (S.wx.seori === 2) drawFrost(left, top, vw, vh, toX, toY, sc, now);   // 서리 내린 아침: 하얀 서리꽃 (196장)
  if (S.wx.ice) drawIceSheen(left, top, vw, vh, toX, toY, sc, now);   // 빙판: 언 땅의 반들반들한 얼음막 (152장)
  if (S.me && S.me.ytnGrit) for (const [gx, gy] of S.me.ytnGrit) drawYtnGrit(gx, gy, toX(gx), toY(gy), sc);   // 연탄재 뿌린 길 (415장)
  if (S.me && S.me.lst && S.me.lst.at) drawLostPouch(toX(S.me.lst.at[0]), toY(S.me.lst.at[1]), sc, now);   // 분실물 (552장)
  if (S.me && S.me.mrs) drawSandbar(S.me.mrs, toX(S.me.mrs[0]), toY(S.me.mrs[1]), sc, now);   // 모래섬 (579장)
  if (S.me && S.me.smr) drawStoneSteps(S.me.smr, toX(S.me.smr[0]), toY(S.me.smr[1]), sc, now);   // 산마루 바윗길 (576장)
  if (S.me && S.me.pf) drawWaterfall(S.me.pf, toX(S.me.pf[0]), toY(S.me.pf[1]), sc, now);   // 폭포 (574장)
  if (S.me && S.me.srg) for (const b of S.me.srg.bogs) drawBog(b, toX(b[1]), toY(b[2]), sc, now, S.me.srg.wet);   // 수렁 (549장)
  if (S.me && S.me.agj) drawAgj(S.me.agj, toX(S.me.agj[0]), toY(S.me.agj[1]), sc, now);   // 아지랑이 (524장)
  if (S.wx.jangma && S.wx.season !== "겨울") drawPuddles(left, top, vw, vh, toX, toY, sc, now);   // 장마: 땅에 고인 웅덩이 (149장)
  else if (S.wx.mud) drawMud(left, top, vw, vh, toX, toY, sc);   // 비 온 뒤 진창 (226장)
  // 마을 경계 (땅에 그린 점선)
  for (const v of S.villages) {
    ctx.strokeStyle = "rgba(255,214,140,0.45)"; ctx.setLineDash([sc * 0.6, sc * 0.5]); ctx.lineWidth = Math.max(2, sc * 0.1);
    ctx.beginPath(); ctx.ellipse(toX(v[2]), toY(v[3]), 60 * sc, 60 * sc, 0, 0, TAU); ctx.stroke(); ctx.setLineDash([]);
  }
  drawFocusGround(toX, toY, sc, now);
  drawGuideGround(toX, toY, sc, now);
  // 2) 서 있는 것들을 모아 발밑 높이 순서로 그린다 (앞의 것이 뒤의 것을 가린다)
  const myId = S.me ? S.me.id : null;
  const meX = S.pos.x, meY = S.pos.y;
  const items = [];
  const add = (wy, fn) => items.push([wy, fn]);
  const res = [];
  const bx0 = Math.floor(left / 20) - 1, by0 = Math.floor(top / 20) - 1, bx1 = Math.floor((left + vw) / 20) + 1, by1 = Math.floor((top + vh) / 20) + 2;
  for (let i = bx0; i <= bx1; i++) for (let j = by0; j <= by1; j++) for (const r of S.buckets.get(i + "," + j) || []) res.push(r);
  // 집·창고를 지은 자리의 나무와 덤불은 터를 닦으며 베어 낸 셈 (지붕을 뚫고 나무가 솟지 않게)
  for (const r of res) {
    if (underBuilt(r)) continue;
    if (r.kind === "tree") {
      const behind = meY < r.y && meY > r.y - 5.5 && Math.abs(meX - r.x) < 2.4;
      add(r.y, () => drawTree(r, toX(r.x), toY(r.y), sc, behind));
    } else add(r.y, () => drawRes(r, toX(r.x), toY(r.y), sc, now));
  }
  if (S.wx && S.wx.yb) { const yb = S.wx.yb; for (let i = 0; i < 5; i++) { const f = yb[4] - i * 0.05, fx = yb[0] + (yb[2] - yb[0]) * f, fy = yb[1] + (yb[3] - yb[1]) * f; add(fy + 0.6, () => drawFoxBride(fx, fy, yb[2] >= yb[0] ? 1 : -1, i, sc, now, toX, toY)); } }   // 여우비 (582장): 여우 혼례 행렬
  for (const fo of (S.fo || [])) add(fo[2] + 0.6, () => drawFoxRaid(fo, sc, now, toX, toY));   // 여우: 닭장으로 살금살금
  for (const wl of (S.wl || [])) add(wl[2] + 0.5, () => drawWolves(wl, sc, now, toX, toY));   // 늑대 떼: 어둠 속에서 우리로 다가왔다가 물러간다
  for (const sp of (S.sp || [])) add(sp[2] + 0.2, () => drawSparrows(sp, toX(sp[1]), toY(sp[2]), sc, now));   // 참새 떼
  for (const gg of (S.gg || [])) add(gg[1] - gg[4] - 0.5, () => drawGangRing(gg, toX(gg[0]), toY(gg[1]), sc, now));   // 강강술래: 발자국 둥근 길과 노래
  for (const ct of (S.ct || [])) add(ct[2], () => drawCat(ct, toX(ct[1]), toY(ct[2]), sc, now));   // 고양이
  for (const sp of ((S.dk || [])[1] || [])) add(sp[2] - 0.5, () => drawDkSpot(sp, toX(sp[1]), toY(sp[2]), sc, now));   // 도깨비 자리: 푸른 빛이 스민 흙
  for (const wp of ((S.dk || [])[0] || [])) add(wp[2] + 3, () => drawWisp(wp, toX(wp[1]), toY(wp[2]), sc, now));   // 도깨비불
  for (const ls of (S.ls || [])) add(ls[1] - (ls[3] ? (ls[7] ? ls[2] : 0) : 50), () => drawSlide(ls, toX, toY, sc, now));   // 산사태: 경고 땐 위에, 무너진 뒤엔 흙더미
  for (const sn of (S.sn || [])) add(sn[2], () => drawSnake(sn, toX(sn[1]), toY(sn[2]), sc, now));
  for (const c of (S.jb || [])) add(c[2], () => drawJebiChick(c, toX, toY, sc, now));
  for (const d of (S.dr || [])) add(d[2] + 0.3, () => drawSquirrel(d, toX, toY, sc, now));   // 가을 다람쥐 (150장)
  if (S.me && (S.me.daramCaches || []).length) for (const c of S.me.daramCaches) add(c[1] - 0.2, () => drawDaramCache(c, toX(c[0]), toY(c[1]), sc, now));   // 떨어진 제비 새끼 (148장)   // 독사: 풀숲에서 고개를 쳐든 똬리
  for (const cv of (S.cv || [])) add(cv[2] - 1.5, () => drawCave(cv, toX(cv[1]), toY(cv[2]), sc, now));   // 굴 어귀: 벼랑 밑 시커먼 구멍
  for (const os of (S.os || [])) add(os[1] - 2.5, () => drawOnsen(os, toX(os[0]), toY(os[1]), sc, now));   // 온천: 바위에 둘러싸인 김 나는 샘
  for (const bt of (S.bt || [])) add(bt[2] + 0.05, () => drawBoltScar(bt, toX(bt[1]), toY(bt[2]), sc, now));   // 벼락 맞은 나무: 그을린 땅·갈라진 줄기·연기
  for (const lc of (S.lc || [])) add(lc[2] + 0.4, () => drawLocusts(lc, toX(lc[1]), toY(lc[2]), sc, now));   // 메뚜기 떼
  for (const f of (S.wf || [])) add(f[2] + 0.3, () => drawWildfire(f, toX(f[1]), toY(f[2]), sc, now));   // 산불: 나무를 감싼 불길과 연기
  const meInWreck = inWreck(meX, meY);
  XRAY = S.playing ? { x: toX(meX), y: toY(meY) - sc * 0.9, r: sc * 1.7 } : null;
  if (S.wreck) add(S.wreck[1], () => drawWreck(toX, toY, sc, meInWreck));
  for (const fl of (S.me && S.me.flares) || []) add(1e9, () => drawFlare(fl, toX, toY, sc, now));
  for (const hw of (S.me && S.me.hwm) || []) { const st = S.structs.find((q) => q[0] === hw[0]); if (st) { add(-1e9, () => drawHwmParty(st, hw, toX, toY, sc, now)); add(1e9, () => drawHwmParty(st, hw, toX, toY, sc, now, true)); } }   // 437장 집들이
  for (const o of (S.wx && S.wx.orgs) || []) add(1e9, () => drawOrgNotes(o, toX, toY, sc, now));   // 460장 오르골 가락
  for (const c of (S.wx && S.wx.coils) || []) add(c[2], () => drawCoil(c, toX, toY, sc, now));   // 457장 모기향
  if (S.wx && S.wx.whirl) { const wh = S.wx.whirl; add(wh[1], () => drawWhirl(wh, toX, toY, sc, now)); }   // 470장 회오리바람
  for (const d of (S.wx && S.wx.doves) || []) add(1e9 - 1, () => { const x = toX(d[1]), y = toY(d[2]) - sc * 2.2, s = sc * 0.8; ctx.fillStyle = "rgba(40,30,20,0.15)"; ctx.beginPath(); ctx.ellipse(x, toY(d[2]), s * 0.5, s * 0.15, 0, 0, TAU); ctx.fill(); ctx.save(); if (d[3]) { ctx.translate(x, y); ctx.scale(-1, 1); ctx.translate(-x, -y); } dovePose(ctx, x, y, s, Math.max(1, sc * 0.03), now, true, d[0]); ctx.restore(); });   // 469장 나는 비둘기
  for (const b of (S.wx && S.wx.balls) || []) add(b[2], () => drawBall(b, toX, toY, sc, now));
  for (const t of (S.me && S.me.hodu && S.me.hodu[0]) || []) if (!t[3]) add(t[2] + 0.05, () => drawHoduTree(toX(t[1]), toY(t[2]), sc, now, t[0]));   // 816장 호두
  if (S.me && S.me.cbn && S.me.cbn[2] && S.pos) add(S.pos.y + 0.5, () => { const x = toX(S.pos.x) + sc * 0.7, y = toY(S.pos.y) + sc * 0.15; ctx.save(); ctx.fillStyle = "rgba(0,0,0,0.18)"; ctx.beginPath(); ctx.ellipse(x, y, sc * 0.22, sc * 0.07, 0, 0, TAU); ctx.fill(); ctx.fillStyle = "#f6ecd6"; ctx.strokeStyle = "#5a4a32"; ctx.lineWidth = Math.max(1, sc * 0.02); ctx.beginPath(); ctx.ellipse(x, y - sc * 0.27, sc * 0.19, sc * 0.27, 0, 0, TAU); ctx.fill(); ctx.stroke(); ctx.restore(); if (Math.floor(now / 700) % 2) worldLabel("✦", x + sc * 0.3, y - sc * 0.65, sc * 0.4, "#fff6c8", false); });   // 851장 선 달걀
  if (S.me && S.me.jgi && S.pos) add(S.pos.y + 0.46, () => { const g = S.me.jgi, x = toX(S.pos.x) + sc * 0.12, y = toY(S.pos.y) - sc * 1.55, r = sc * (0.06 + g[0] / 100 * 0.07); ctx.save(); ctx.fillStyle = g[2] ? "#2a2420" : g[1] ? "#e8c050" : "#d0504a"; ctx.strokeStyle = "#7a2a22"; ctx.lineWidth = Math.max(1, sc * 0.02); ctx.beginPath(); ctx.arc(x, y, r, 0, TAU); ctx.fill(); ctx.stroke(); ctx.restore(); if (!g[2] && Math.floor(now / 1400) % 3 === 0) worldLabel("욱신", x + sc * 0.6, y - sc * 0.35, sc * 0.5, "#fff6c8", false); });   // 850장 종기
  if (S.me && S.me.dgn && S.me.dgn[0] && S.pos) add(1e9 - 2, () => { const g = S.me.dgn, x = toX(S.pos.x) + sc * 0.95, y = toY(S.pos.y) - sc * 1.25, r = sc * 0.5; ctx.save(); ctx.fillStyle = g[3] ? "#d9963a" : "#c27c2a"; ctx.strokeStyle = "#5a3a1a"; ctx.lineWidth = Math.max(1, sc * 0.03); ctx.beginPath(); ctx.ellipse(x, y, r, r * 0.8, 0, 0, TAU); ctx.fill(); ctx.stroke(); ctx.restore(); worldLabel({ 동그라미: "○", 세모: "△", 별: "☆", 우산: "☂" }[g[0]] || "○", x, y + sc * 0.12, sc * 0.6, "#fff3d0", false); worldLabel(`${g[1]}%`, x, y - sc * 0.7, sc * 0.55, "#fff6c8", false); });   // 849장 달고나
  for (const q of (S.me && S.me.jplAll) || []) add(q[2] + (q[5] ? 0.02 : 0.6), () => { const x = toX(q[1]), y = toY(q[2]), lift = q[3] * sc * 2.2 + (q[5] ? 0 : sc * 0.4), s = sc * 0.42, a = q[4], fx = Math.cos(a), fy = Math.sin(a) * 0.6; ctx.save(); ctx.fillStyle = "rgba(0,0,0,0.15)"; ctx.beginPath(); ctx.ellipse(x, y, s * 0.6, s * 0.18, 0, 0, TAU); ctx.fill(); ctx.translate(x, y - lift + (q[5] ? 0 : Math.sin(now / 160) * sc * 0.05)); ctx.strokeStyle = "#3a3428"; ctx.lineWidth = Math.max(1, sc * 0.025); ctx.fillStyle = "#fbf6e6"; ctx.beginPath(); ctx.moveTo(fx * s, fy * s); ctx.lineTo(-fx * s * 0.7 - fy * s * 0.6, -fy * s * 0.7 + fx * s * 0.6); ctx.lineTo(-fx * s * 0.35, -fy * s * 0.35 + s * 0.12); ctx.lineTo(-fx * s * 0.7 + fy * s * 0.6, -fy * s * 0.7 - fx * s * 0.6); ctx.closePath(); ctx.fill(); ctx.stroke(); ctx.beginPath(); ctx.moveTo(fx * s, fy * s); ctx.lineTo(-fx * s * 0.35, -fy * s * 0.35 + s * 0.12); ctx.stroke(); ctx.restore(); });   // 848장 종이비행기
  if (S.me && S.me.yot && S.pos) add(S.pos.y + 0.45, () => worldLabel(Math.floor(now / 900) % 2 ? "아이고 허리야…" : "끄응", toX(S.pos.x) + sc * 0.9, toY(S.pos.y) - sc * 2.1, sc * 0.75, "#fff6c8", false));   // 847장 허리
  if (S.me && S.me.jjg && S.me.jjg[0] != null) { const g = S.me.jjg; add(g[1], () => { const x = toX(g[0]), y = toY(g[1]); ctx.save(); ctx.strokeStyle = "#2e2a1a"; ctx.lineWidth = Math.max(1, sc * 0.03); ctx.fillStyle = "#b89a5a"; ctx.fillRect(x - sc * 0.6, y - sc * 0.1, sc * 1.2, sc * 0.3); ctx.strokeRect(x - sc * 0.6, y - sc * 0.1, sc * 1.2, sc * 0.3); ctx.fillStyle = "#e8e2d2"; ctx.beginPath(); ctx.ellipse(x, y - sc * 0.4, sc * 0.33, sc * 0.38, 0, 0, TAU); ctx.fill(); ctx.stroke(); ctx.fillStyle = "#e9c9a0"; ctx.beginPath(); ctx.arc(x, y - sc * 0.92, sc * 0.19, 0, TAU); ctx.fill(); ctx.stroke(); ctx.fillStyle = "#1c1a16"; ctx.fillRect(x - sc * 0.14, y - sc * 0.98, sc * 0.28, sc * 0.06); ctx.strokeStyle = "#6b4a2a"; ctx.lineWidth = Math.max(1, sc * 0.05); ctx.beginPath(); ctx.moveTo(x + sc * 0.38, y - sc * 1.15); ctx.lineTo(x + sc * 0.5, y + sc * 0.05); ctx.stroke(); ctx.restore(); worldLabel(Math.floor(now / 1500) % 2 ? "신수 보시오!" : "점쟁이", x, y - sc * 1.5, sc * 0.7, "#fff6c8", false); }); }   // 846장 점쟁이
  if (S.me && S.me.jsa && S.me.jsa[7]) { const g = S.me.jsa; add(g[2] + 0.6, () => { const x = toX(g[1]), y = toY(g[2] + 0.9); ctx.save(); ctx.strokeStyle = "#2e2a1a"; ctx.lineWidth = Math.max(1, sc * 0.03); ctx.fillStyle = "#6b4a2a"; ctx.fillRect(x - sc * 0.5, y - sc * 0.25, sc * 1.0, sc * 0.16); ctx.strokeRect(x - sc * 0.5, y - sc * 0.25, sc * 1.0, sc * 0.16); ctx.fillRect(x - sc * 0.42, y - sc * 0.09, sc * 0.06, sc * 0.2); ctx.fillRect(x + sc * 0.36, y - sc * 0.09, sc * 0.06, sc * 0.2); for (const [dx, c] of [[-0.28, "#c0503a"], [0, "#e8d8a8"], [0.28, "#8a6a3a"]]) { ctx.fillStyle = c; ctx.beginPath(); ctx.ellipse(x + dx * sc, y - sc * 0.3, sc * 0.1, sc * 0.07, 0, 0, TAU); ctx.fill(); ctx.stroke(); } const fl = 0.8 + Math.sin(now / 90) * 0.2; ctx.fillStyle = "#fff4c8"; ctx.fillRect(x - sc * 0.52, y - sc * 0.55, sc * 0.05, sc * 0.3); ctx.fillStyle = `rgba(255,180,60,${fl})`; ctx.beginPath(); ctx.ellipse(x - sc * 0.5, y - sc * 0.62, sc * 0.04, sc * 0.08, 0, 0, TAU); ctx.fill(); ctx.restore(); }); }   // 845장 제사상
  if (S.me && S.me.bmj) { const g = S.me.bmj; add(g[1], () => { const x = toX(g[0]), y = toY(g[1]); ctx.save(); ctx.fillStyle = "rgba(0,0,0,0.18)"; ctx.beginPath(); ctx.ellipse(x, y + sc * 0.05, sc * 0.42, sc * 0.13, 0, 0, TAU); ctx.fill(); ctx.strokeStyle = "#2e2a1a"; ctx.lineWidth = Math.max(1, sc * 0.03); ctx.fillStyle = "#7c5a8c"; ctx.beginPath(); ctx.moveTo(x - sc * 0.42, y); ctx.quadraticCurveTo(x, y - sc * 1.0, x + sc * 0.42, y); ctx.closePath(); ctx.fill(); ctx.stroke(); ctx.fillStyle = "#f1ece0"; ctx.beginPath(); ctx.ellipse(x, y - sc * 0.6, sc * 0.24, sc * 0.2, 0, 0, TAU); ctx.fill(); ctx.stroke(); ctx.fillStyle = "#e9c9a0"; ctx.beginPath(); ctx.arc(x, y - sc * 0.95, sc * 0.19, 0, TAU); ctx.fill(); ctx.stroke(); ctx.fillStyle = "#c0503a"; ctx.beginPath(); ctx.ellipse(x, y - sc * 1.28, sc * 0.34, sc * 0.17, 0, 0, TAU); ctx.fill(); ctx.stroke(); ctx.strokeStyle = "#e8c040"; ctx.beginPath(); ctx.moveTo(x - sc * 0.3, y - sc * 1.28); ctx.lineTo(x + sc * 0.3, y - sc * 1.28); ctx.stroke(); ctx.restore(); worldLabel(Math.floor(now / 1500) % 2 ? "방물 사려어~" : "방물장수", x, y - sc * 1.7, sc * 0.7, "#fff6c8", false); }); }   // 844장 방물장수
  if (S.me && S.me.gsr) { const g = S.me.gsr; add(g[1], () => { const x = toX(g[0]), y = toY(g[1]), hop = Math.abs(Math.sin(now / 220)) * sc * 0.12; ctx.save(); ctx.fillStyle = "rgba(0,0,0,0.18)"; ctx.beginPath(); ctx.ellipse(x, y + sc * 0.05, sc * 0.4, sc * 0.13, 0, 0, TAU); ctx.fill(); ctx.translate(0, -hop); ctx.strokeStyle = "#2e2a1a"; ctx.lineWidth = Math.max(1, sc * 0.03); ctx.fillStyle = "#8c7a5c"; ctx.beginPath(); ctx.ellipse(x, y - sc * 0.4, sc * 0.33, sc * 0.42, 0, 0, TAU); ctx.fill(); ctx.stroke(); ctx.fillStyle = "#b5a27a"; ctx.fillRect(x - sc * 0.18, y - sc * 0.55, sc * 0.14, sc * 0.14); ctx.fillStyle = "#6a8a5a"; ctx.fillRect(x + sc * 0.05, y - sc * 0.3, sc * 0.13, sc * 0.12); ctx.fillStyle = "#e9c9a0"; ctx.beginPath(); ctx.arc(x, y - sc * 0.98, sc * 0.2, 0, TAU); ctx.fill(); ctx.stroke(); ctx.fillStyle = "#c33"; ctx.beginPath(); ctx.arc(x - sc * 0.08, y - sc * 0.92, sc * 0.04, 0, TAU); ctx.arc(x + sc * 0.08, y - sc * 0.92, sc * 0.04, 0, TAU); ctx.fill(); ctx.fillStyle = "#aab0b4"; ctx.fillRect(x + sc * 0.3, y - sc * 0.62 + Math.sin(now / 150) * sc * 0.05, sc * 0.18, sc * 0.22); ctx.strokeRect(x + sc * 0.3, y - sc * 0.62 + Math.sin(now / 150) * sc * 0.05, sc * 0.18, sc * 0.22); ctx.restore(); worldLabel(Math.floor(now / 1200) % 2 ? "품바 품바!" : "각설이", x, y - sc * 1.55, sc * 0.7, "#fff6c8", false); }); }   // 843장 각설이
  if (S.me && S.me.jgs) { const g = S.me.jgs; add(g[1], () => { const x = toX(g[0]), y = toY(g[1]); ctx.save(); ctx.fillStyle = "rgba(0,0,0,0.18)"; ctx.beginPath(); ctx.ellipse(x, y + sc * 0.05, sc * 0.45, sc * 0.14, 0, 0, TAU); ctx.fill(); ctx.strokeStyle = "#2e2a1a"; ctx.lineWidth = Math.max(1, sc * 0.03); ctx.fillStyle = "#ece6d6"; ctx.beginPath(); ctx.ellipse(x, y - sc * 0.35, sc * 0.36, sc * 0.4, 0, 0, TAU); ctx.fill(); ctx.stroke(); ctx.fillStyle = "#e9c9a0"; ctx.beginPath(); ctx.arc(x, y - sc * 0.92, sc * 0.2, 0, TAU); ctx.fill(); ctx.stroke(); ctx.fillStyle = "#1c1a16"; ctx.beginPath(); ctx.ellipse(x, y - sc * 1.08, sc * 0.42, sc * 0.08, 0, 0, TAU); ctx.fill(); ctx.fillRect(x - sc * 0.12, y - sc * 1.38, sc * 0.24, sc * 0.3); const fl = Math.sin(now / 400) * 0.1; ctx.fillStyle = "#f8f2e0"; ctx.save(); ctx.translate(x, y - sc * 0.45); ctx.rotate(fl); ctx.fillRect(-sc * 0.3, -sc * 0.12, sc * 0.6, sc * 0.24); ctx.strokeRect(-sc * 0.3, -sc * 0.12, sc * 0.6, sc * 0.24); ctx.beginPath(); ctx.moveTo(0, -sc * 0.12); ctx.lineTo(0, sc * 0.12); ctx.stroke(); ctx.restore(); ctx.restore(); worldLabel(Math.floor(now / 1500) % 3 === 0 ? "에헴, 다음 대목은…" : "전기수", x, y - sc * 1.7, sc * 0.7, "#fff6c8", false); }); }   // 842장 전기수
  if (S.me && S.me.bhg && S.me.bhg[5] > 0 && S.pos) { add(S.pos.y + 0.47, () => { const x = toX(S.pos.x), y = toY(S.pos.y) - sc * 0.95; ctx.save(); ctx.strokeStyle = "rgba(150,40,50,0.7)"; ctx.fillStyle = "rgba(180,60,70,0.35)"; ctx.lineWidth = Math.max(1, sc * 0.025); for (const [dx, dy] of [[-0.12, 0], [0.12, 0], [-0.12, 0.2], [0.12, 0.2]]) { ctx.beginPath(); ctx.arc(x + dx * sc, y + dy * sc, sc * 0.065, 0, TAU); ctx.fill(); ctx.stroke(); } ctx.restore(); }); }   // 841장 부항 자국
  if (S.me && S.me.gbk && S.me.gbk[0] === 1 && S.pos) { add(S.pos.y + 0.5, () => { const x = toX(S.pos.x), y = toY(S.pos.y) - sc * 0.8 + Math.sin(now / 250) * sc * 0.04; ctx.save(); ctx.translate(x, y); ctx.scale(1.5, 1.5); ctx.translate(-x, -y); ctx.fillStyle = "#6f7a3a"; ctx.strokeStyle = "#2e2a1a"; ctx.lineWidth = Math.max(1, sc * 0.04); ctx.beginPath(); ctx.ellipse(x, y, sc * 0.75, sc * 0.5, 0, Math.PI, TAU); ctx.lineTo(x + sc * 0.75, y + sc * 0.08); ctx.lineTo(x - sc * 0.75, y + sc * 0.08); ctx.closePath(); ctx.fill(); ctx.stroke(); ctx.strokeStyle = "rgba(230,210,140,0.7)"; for (const dx of [-0.4, 0, 0.4]) { ctx.beginPath(); ctx.moveTo(x + dx * sc - sc * 0.15, y - sc * 0.12); ctx.lineTo(x + dx * sc, y - sc * 0.32); ctx.lineTo(x + dx * sc + sc * 0.15, y - sc * 0.12); ctx.stroke(); } ctx.fillStyle = "#8a9348"; ctx.beginPath(); ctx.ellipse(x + sc * 0.85, y - sc * 0.05, sc * 0.18, sc * 0.13, 0, 0, TAU); ctx.fill(); ctx.stroke(); ctx.fillStyle = "#111"; ctx.beginPath(); ctx.arc(x + sc * 0.9, y - sc * 0.08, sc * 0.03, 0, TAU); ctx.fill(); ctx.restore(); }); }   // 838장 거북 탈
  if (S.me && S.me.gmr && S.me.gmr[1] && S.pos) { const n = S.me.gmr[0]; add(S.pos.y + 0.46, () => { ctx.save(); for (let i = 0; i < Math.min(5, n); i++) { const lx = toX(S.pos.x) + sc * (-0.2 + (i % 2) * 0.35), ly = toY(S.pos.y) - sc * (0.25 + i * 0.09), wob = Math.sin(now / 300 + i) * sc * 0.03; ctx.fillStyle = "#2a2418"; ctx.beginPath(); ctx.ellipse(lx + wob, ly, sc * 0.07, sc * 0.16, 0.2, 0, TAU); ctx.fill(); ctx.fillStyle = "rgba(200,190,150,0.5)"; ctx.fillRect(lx + wob - sc * 0.01, ly - sc * 0.12, sc * 0.02, sc * 0.2); } ctx.restore(); }); }   // 837장 거머리
  if (S.me && S.me.ygn && S.me.ygn[1] && S.pos) add(S.pos.y + 0.45, () => worldLabel(Math.floor(now / 600) % 2 ? "끄응…" : "쉬 마렵다", toX(S.pos.x) + sc * 0.9, toY(S.pos.y) - sc * 2.1, sc * 0.8, "#fff6c8", false));   // 836장 요강
  if (S.me && S.me.gnpAll) for (const g of S.me.gnpAll) add(g[2] + 0.06, () => drawGanpan(toX(g[1]), toY(g[2]), sc, g[3]));   // 835장 간판
  if (S.me && S.me.sbk && S.me.sbk[0] != null) { const v = S.me.sbk; add(v[1] + 0.05, () => drawSubak(toX(v[0]), toY(v[1]), sc, now, v)); }   // 834장 수박
  if (S.me && S.me.ssr && S.me.ssr[0]) { const g = S.me.ssr; add(g[9] + 1.2, () => drawSsangryuk(toX(g[8]), toY(g[9]), sc, now, g)); }   // 833장 쌍륙
  if (S.me && S.me.pari && S.pos) { const f = S.me.pari; add(S.pos.y + 0.5, () => drawPari(toX(S.pos.x), toY(S.pos.y), sc, now, f)); }   // 832장 파리
  if (S.me && S.me.gmy && S.me.gmy[0]) { const g = S.me.gmy; add(g[7] + 50, () => drawGyeongmae(toX(g[6]), toY(g[7]), sc, now, g)); }   // 831장 경매
  if (S.me && S.me.jdl) { const j = S.me.jdl; if (j[1]) add(j[1][1] + 0.03, () => drawJdlNest(toX(j[1][0]), toY(j[1][1]), sc, now, j[1][2])); if (j[0] > 0 && S.pos) add(S.pos.y + 50, () => drawSkylark(toX(S.pos.x), toY(S.pos.y), sc, now)); }   // 827장 종달새
  if (S.me && S.me.jcg && S.me.jcg[3] < 1.8 && S.pos) add(S.pos.y + 0.4, () => { const k = S.me.jcg[3] / 1.8; ctx.save(); ctx.globalAlpha = 1 - k * 0.5; worldLabel("에취!", toX(S.pos.x) + sc * (0.8 + k * 0.4), toY(S.pos.y) - sc * (1.9 + k * 0.5), sc * (1.2 + k * 0.3), "#fff6d8", true); ctx.fillStyle = "rgba(255,240,170,0.55)"; for (let i = 0; i < 7; i++) { ctx.beginPath(); ctx.arc(toX(S.pos.x) + sc * (0.35 + k * 0.9 + (i % 3) * 0.15), toY(S.pos.y) - sc * (1.5 - (i - 3) * 0.08 * (1 + k)), sc * 0.04, 0, TAU); ctx.fill(); } ctx.restore(); });   // 826장 재채기
  if (S.me && S.me.csm) { const c = S.me.csm; if (c[0]) add(c[0][1] + 0.06, () => drawSquirrel(toX(c[0][0]), toY(c[0][1]) - sc * 1.3, sc * 1.25, now, false)); if (c[2] && S.pos) add(S.pos.y + 0.25, () => drawSquirrel(toX(S.pos.x) + sc * 0.45, toY(S.pos.y) - sc * 1.12, sc * 0.7, now, true)); }   // 825장 청설모
  for (const e of (S.me && S.me.egr && S.me.egr[0]) || []) add(e[2] + 0.02, () => drawEgret(toX(e[1]), toY(e[2]), sc, now, e[3], e[4]));   // 822장 백로
  if (S.me && S.me.sse && S.me.sse[0] != null) { const v = S.me.sse; add(v[1] + 0.05, () => drawSusemi(toX(v[0]), toY(v[1]), sc, now, v[2], v[3], v[5])); }   // 821장 수세미
  if (S.me && S.me.gyg && S.me.gyg[3] && S.pos) add(S.pos.y + 0.3, () => drawGayageum(toX(S.pos.x), toY(S.pos.y), sc, now));   // 820장 가야금
  if (S.me && S.me.msil) { const m = S.me.msil; add(m[1] + 0.05, () => drawMaesil(toX(m[0]), toY(m[1]), sc, now, m[2])); }   // 815장 매실
  for (const s of (S.me && S.me.sng) || []) if (s[3]) add(s[2] + 0.3, () => drawSongi(toX(s[1]), toY(s[2]), sc, now));   // 814장 송이
  if (S.me && S.me.jne && S.me.jne[0]) { const e = S.me.jne; add(e[2] + 0.2, () => drawJine(toX(e[1]), toY(e[2]), sc, now)); }   // 812장 지네
  if (S.me && S.me.ech && S.me.ech[0]) { const e = S.me.ech; add(e[5] + 6, () => drawEochi(toX(e[4]), toY(e[5]), sc, now)); }   // 809장 어치   // 475장 가죽 공
  for (const pl of (S.wx && S.wx.places) || []) if (S.pos && dist(pl[1], pl[2], S.pos.x, S.pos.y) < 45) add(pl[2], () => drawPlaceSign(pl, toX, toY, sc));   // 484장 땅 이름 팻말
  for (const sn of (S.wx && S.wx.suns) || []) add(sn[2], () => drawSun(sn, toX, toY, sc, now));   // 478장 해바라기
  if (S.wx && S.wx.nagne) { const ng = S.wx.nagne; add(ng[1], () => drawNagne(ng, toX, toY, sc, now)); }   // 473장 나그네
  if (S.wx && S.wx.mia) { const mm = S.wx.mia; add(mm[1], () => drawMia(mm, toX, toY, sc, now)); }   // 468장 길 잃은 아이
  for (const b of (S.wx && S.wx.pboats) || []) add(b[2] - 0.5, () => drawPaperBoat(b, toX, toY, sc, now));   // 466장 종이배
  for (const mt of (S.me && S.me.mats) || []) add(-1e9, () => drawDotjari(mt, toX, toY, sc, now));   // 453장 돗자리 (땅에 깔린다)
  for (const rc of (S.me && S.me.races) || []) add(rc[2], () => drawRaceGoal(rc, toX, toY, sc, now));   // 434장 운동회: 결승 테이프
  if (S.me && S.me.bdtWarn) add(S.me.bdtWarn[1], () => drawBandit(S.me.bdtWarn, toX, toY, sc, now));   // 439장 산적
  if (S.me && S.me.lynxWarn) add(1e9, () => drawLynxEyes(S.me.lynxWarn, toX, toY, sc, now));   // 432장 스라소니: 나뭇가지 위 노란 눈
  for (const pl of (S.me && S.me.pdLanterns) || []) add(1e9, () => drawPungdeung(pl, toX, toY, sc, now));   // 418장 풍등: 하늘에 떠서 맨 위에   // 405장 신호탄: 하늘에 떠서 맨 위에
  for (const rl of (S.me && S.me.rails) || []) add(-1e9, () => drawRailLine(rl, toX, toY, sc, left, top, vw, vh));   // 400장 철길: 땅에 깔린다
  for (const st of S.structs) {
    if (st[1] === "가시 울타리") { // 말뚝 하나하나를 따로 세워 앞뒤가 맞게 그린다
      const R = (S.balance && S.balance["village.fence_radius"]) || 5.5, n = Math.max(14, Math.round(R * 4.2));
      for (let i = 0; i < n; i++) {
        if (i % n === Math.floor(n * 0.25)) continue; // 문 (아래쪽 틈)
        const a = (i / n) * TAU, px = st[2] + Math.cos(a) * R, py = st[3] + Math.sin(a) * R * 0.92;
        add(py, () => drawStake(toX(px), toY(py), sc, st[0] * 31 + i, a));
      }
      continue;
    }
    if (st[1] === "도랑" && st[5] && st[5]["밭"]) { const f = S.structs.find((x) => x[0] === st[5]["밭"]); if (f) add(Math.min(st[3], f[3]) - 3, () => drawDitchLine(st, f, toX, toY, sc, now)); }   // 물길: 강에서 밭까지 땅에 붙어 흐른다
    if (st[1] === "징검다리") { add(st[3] - 3, () => drawJinggeom(st, toX, toY, sc, now, (S.wx && S.wx.flood) || 0)); continue; }   // 징검다리: 물 높이에 깔린 디딤돌
    if (st[1] === "다리") { add(st[3] - 3, () => drawStruct(st, toX(st[2]), toY(st[3]), sc, now, false)); continue; }   // 다리는 땅(물) 높이: 건너는 사람이 위에 보이게
    if (st[1] === "밭" || st[1] === "논" || st[1] === "멍석" || st[1] === "씨름판" || st[1] === "약초밭" || st[1] === "얼음 구멍" || st[1] === "함정" || st[1] === "돌길" || st[1] === "도랑") { add(st[3] - 1.4, () => { drawStruct(st, toX(st[2]), toY(st[3]), sc, now, false); if (st[1] === "밭" && st[5] && st[5]["노린재"]) drawStinkBugs(st, toX(st[2]), toY(st[3]), sc, now); if (st[1] === "밭" && st[5] && st[5]["쇠비름"]) drawPurslanePile(st, toX(st[2]), toY(st[3]), sc, now); if (st[1] === "밭" && st[5] && st[5]["보리익은날"] != null) drawShedBarley(st, toX(st[2]), toY(st[3]), sc); }); continue; }   // 밭은 땅에 붙어 있다: 위에 선 사람이 앞에 보이게
    const behind = recipes[st[1]] && recipes[st[1]].home && meY < st[3] + 0.5 && meY > st[3] - 4.5 && Math.abs(meX - st[2]) < 2.6;
    add(wreckSortKey(st[2], st[3]), () => { drawStruct(st, toX(st[2]), toY(st[3]), sc, now, behind); if (st[5] && st[5]["지붕"] < 60) drawRoofWear(st, toX(st[2]), toY(st[3]), sc, now); if (st[5] && st[5]["너와"]) drawRoofNeowa(st, toX(st[2]), toY(st[3]), sc, now); if (st[5] && st[5]["굴뚝"]) drawChimney(st, toX(st[2]), toY(st[3]), sc, now); if (st[5] && st[5]["눈"] >= 3) drawRoofSnow(st, toX(st[2]), toY(st[3]), sc, now); if (st[5] && st[5]["고드름"] >= 1) drawIcicles(st, toX(st[2]), toY(st[3]), sc, now); if (st[5] && st[5]["풍경"]) drawPunggyeong(st, toX(st[2]), toY(st[3]), sc, now); if (st[5] && st[5]["학병"] > 0) drawCraneString(st, toX(st[2]), toY(st[3]), sc, now); if (st[5] && st[5]["화분"]) drawHwabun(st, toX(st[2]), toY(st[3]), sc, now); if (st[5] && st[5]["이불"]) drawQuiltLine(st, toX(st[2]), toY(st[3]), sc, now); if (st[5] && st[5]["회벽"]) drawLimeWall(st, toX(st[2]), toY(st[3]), sc); if (st[5] && st[5]["키눈금"]) drawHeightMarks(st, toX(st[2]), toY(st[3]), sc); if (st[1] === "창고" && st[5] && st[5]["가마니"]) drawGamaniStack(st, toX(st[2]), toY(st[3]), sc); if (st[1] === "닭장" && st[5] && (st[5]["올무"] || st[5]["여우"])) drawCoopSnare(st, toX(st[2]), toY(st[3]), sc, now); if (st[5] && st[5]["동여맴"]) drawRoofRope(st, toX(st[2]), toY(st[3]), sc, now); if (st[5] && (st[5]["박넝쿨"] || st[5]["박"])) drawGourdVine(st, toX(st[2]), toY(st[3]), sc, now); if (st[5] && st[5]["제비집"]) drawJebiNest(st, toX(st[2]), toY(st[3]), sc, now); if (st[5] && (st[5]["두꺼비"] || st[5]["업"])) drawToad(st, toX(st[2]), toY(st[3]), sc, now); if (st[5] && (st[5]["금줄"] ?? -1) >= (S.clockDay || 0)) drawGeumjulRope(st, toX(st[2]), toY(st[3]), sc, now); if (st[5] && st[5]["엄나무"] != null) drawEomBranch(st, toX(st[2]), toY(st[3]), sc); if (st[5] && (st[5]["빈대"] || st[5]["빈대막이"] != null)) drawBedbugs(st, toX(st[2]), toY(st[3]), sc, now); if (st[1] === "물독" && st[5] && st[5]["불린볍씨"]) drawSoakedSeeds(st, toX(st[2]), toY(st[3]), sc, now); if (st[5] && st[5]["경칩흙"] != null && (S.clockDay || 0) - st[5]["경칩흙"] < 12) drawFreshPlaster(st, toX(st[2]), toY(st[3]), sc); if (st[1] === "창고" && st[5] && st[5]["업구렁이"] != null && S.wx && S.wx.season !== "겨울") drawYellowSnake(st, toX(st[2]) + sc * 2.4, toY(st[3]) + sc * 0.9, sc * 1.8, now, st[5]["업모심"]); if (st[5] && st[5]["노래기"]) drawMillipedes(st, toX(st[2]), toY(st[3]) + sc * 1.0, sc * 2.2, now, st[5]["노래기"]); if (st[5] && st[5]["향랑각시"] != null && (S.clockDay || 0) - st[5]["향랑각시"] < 18) drawHyangnangCharm(st, toX(st[2]), toY(st[3]), sc * 2.2); if (st[5] && st[5]["포쇄널"] != null) drawSunDrying(st, toX(st[2]) + sc * 1.6, toY(st[3]) + sc * 0.6, sc * 1.9, now); if (st[5] && S.me && st[5]["복조리"] === S.me.joriYear) drawBokjori(st, toX(st[2]), toY(st[3]), sc, now); if (st[5] && S.me && st[5]["입춘"] != null && st[5]["입춘"] >= S.me.ipchunNow) drawIpchun(st, toX(st[2]), toY(st[3]), sc, now); if (st[5] && (st[5]["고사"] ?? -1) >= (S.clockDay || 0)) drawGosaSiru(st, toX(st[2]), toY(st[3]), sc, now); if (st[1] === "닭장" && st[5] && (st[5]["덫"] || st[5]["족제비"] === (S.clockDay || 0))) drawWeaselSigns(st, toX(st[2]), toY(st[3]), sc, now); if (st[1] === "우물" && st[5] && st[5]["친날"] != null) drawWellMurk(st, toX(st[2]), toY(st[3]), sc, now, ((S.clockDay || 0) - st[5]["친날"]) / (st[5]["버들치"] != null ? ((S.balance || {})["bdc.slow"] ?? 2) : 1)); if (st[1] === "우물" && st[5] && st[5]["버들치"] != null) drawWellMinnow(st, toX(st[2]), toY(st[3]), sc, now); if (st[1] === "덕장" && st[5] && (st[5]["감"] || st[5]["곶감"] || st[5]["직박"] != null || st[5]["발"])) drawRackPersimmons(st, toX(st[2]), toY(st[3]), sc, now); if (st[5] && st[5]["문패"]) drawNameplate(st, toX(st[2]), toY(st[3]), sc); if (st[5] && st[5]["초단지"] != null) drawVinegarJar(st, toX(st[2]), toY(st[3]), sc, now); if (st[1] === "우물" && st[5] && st[5]["용알날"] != null && st[5]["용알날"] === (S.clockDay || 0)) drawWellStraw(st, toX(st[2]), toY(st[3]), sc, now); if (st[5] && st[5]["체걸이"]) drawHungSieve(st, toX(st[2]), toY(st[3]), sc, now, !!(S.me && S.me.ygg && S.me.ygg[5] && st[4] === S.me.id)); });
  }
  for (const g of S.graves) add(wreckSortKey(g[1], g[2]), () => drawGrave(g, toX(g[1]), toY(g[2]), sc));
  for (const a of S.animals) { const mv = isMoving("a" + a[0], a[2], a[3], now); add(wreckSortKey(a[2], a[3]), () => { drawAnimal(a, toX(a[2]), toY(a[3]), sc, now, mv); if ((S.dp || []).includes(a[0])) drawPoison(toX(a[2]), toY(a[3]), sc, now, a[0]); }); }
  for (const d of S.dogs || []) { const mv = isMoving("d" + d[0], d[1], d[2], now); add(wreckSortKey(d[1], d[2]), () => drawDog(d, toX(d[1]), toY(d[2]), sc, now, mv)); }
  if (S.me && S.me.seo && S.me.seo.lit.length) for (const w of S.me.seo.lit) add(w[1] - 0.5, () => drawGroundWord(w, sc, toX, toY));   // 글방 (600장): 글 깨친 이웃이 불가 땅바닥에 끄적인 글자
  if (S.me && S.me.goo && S.me.goo.nest) { const n = S.me.goo.nest; add(n[1], () => drawGooseNest(n, sc, now, toX, toY)); }   // 개리 둥지 (617장)
  if (S.me && S.me.slk) S.me.slk.all.forEach((s) => add(s[1] - 0.3, () => drawSaltRock(s, sc, toX, toY)));   // 소금 바위 (614장)
  if (S.me && S.me.eun) { const e = S.me.eun; add(e[1] - 3, () => drawRapids(e, sc, now, toX, toY)); }   // 은어 여울 (623장)
  if (S.me && S.me.mnr) { const m = S.me.mnr; add(m[1] - 1.2, () => drawWaterParsley(m, sc, now, toX, toY)); }   // 미나리꽝 (620장)
  if (S.me && S.me.eol) { const e = S.me.eol; add(e[1] - 1, () => drawIceValley(e, sc, now, toX, toY)); }   // 얼음골 (613장)
  if (S.me && S.me.nab && S.me.nab.on && S.pos) { if (S.me.nab.m) add(S.pos.y + 0.5, () => drawButterflies(S.pos.x, S.pos.y, 3, 7, sc, now, toX, toY)); S.me.nab.beds.forEach((b) => add(b[1] + 0.5, () => drawButterflies(b[0], b[1], 2, 2.2, sc, now, toX, toY))); }   // 나비 (611장)
  if (S.me && S.me.dew && S.pos) add(S.pos.y - 30, () => drawDewSparkles(sc, now, toX, toY));   // 이슬 (610장)
  if (S.me && S.me.jat) S.me.jat.forEach((t, i) => add(t[2] + 0.7, () => drawPineNutCones(t, i, sc * 1.4, now, toX, toY)));   // 잣 (609장)
  if (S.me && S.me.bje) { const e = S.me.bje; add(e[1], () => drawEelCrawl(e, sc, now, toX, toY)); }   // 뱀장어 (626장)
  if (S.me && S.me.ngr) { const n = S.me.ngr; add(n[1] + 0.2, () => drawRaccoonDog(n, sc * 1.3, now, toX, toY)); }   // 너구리 (608장)
  if (S.me && S.me.kko && S.pos) { const k = S.me.kko; add(S.pos.y + 30, () => drawSongNotes(k, sc, now, toX, toY)); if (k[3] != null) add(k[4] + 0.6, () => drawOriole(k, sc * 1.9, now, toX, toY)); }   // 꾀꼬리 (606장)
  if (S.me && S.me.syg && S.me.syg[2]) { const g = S.me.syg; add(g[1] + 0.5, () => drawGoral(g, sc * 1.6, now, toX, toY)); }   // 산양 (605장)
  if (S.me && S.me.her && S.me.her[2]) { const h = S.me.her; (h[6] || []).forEach((t, i) => add(t[1] + 0.6, () => drawHeronNest(i, t[0], t[1], sc * 1.4, now, toX, toY))); add(h[1] + 40, () => drawHeronNest(6, h[0], h[1], sc * 1.4, now, toX, toY)); }   // 왜가리 (604장)
  if (S.me && S.me.bat && S.me.bat[1]) { for (const c of S.me.bat[0]) if (c[2]) add(c[1] + 30, () => drawBatSwarm(c, sc, now, toX, toY)); if (S.pos && S.me.bat[0].some((c) => c[2] && c[3])) add(S.pos.y + 40, () => drawBatSwarm([S.pos.x + 3, S.pos.y + 12], sc * 0.9, now + 3100, toX, toY)); }   // 박쥐 (603장): 굴 어귀, 그리고 마을 하늘
  if (S.me && S.me.drn) { const d = S.me.drn; add(d[1] - 2.2, () => drawSpringPool(d, sc * 1.6, now, toX, toY)); }   // 도롱뇽 (602장)
  if (S.me && S.me.sch) { const b = S.me.sch; add(b[1] + 6.5, () => drawRockHoney(b, sc * 1.7, now, toX, toY)); }   // 석청 (596장)
  if (S.me && S.me.bch) { const b = S.me.bch; for (let i = 0; i < 22; i++) { const a = i * 2.399, r = Math.sqrt((i + 0.5) / 22) * 12, ox = Math.cos(a) * r, oy = Math.sin(a) * r * 0.8; add(b[1] + oy + 0.05, () => drawBirch(b, i, b[0] + ox, b[1] + oy, sc, now, toX, toY)); } }   // 자작나무 숲 (595장)
  if (S.me && S.me.umn && S.me.umn[0] != null) { const k = S.me.umn; add(k[1], () => drawKalopanax(ctx, toX(k[0]), toY(k[1]), sc * 1.3, now)); }   // 엄나무 (712장)
  if (S.me && S.me.nkh) for (const l of S.me.nkh) add(l[1] + 0.5, () => drawNakhwaLine(ctx, l, sc, now, toX, toY));   // 낙화놀이 (711장)
  if (S.me && S.me.jdw) for (const q of S.me.jdw[1]) add(q[1] + 0.9, () => drawStrawNest(ctx, toX(q[0]) + sc * 1.4, toY(q[1]) + sc * 0.7, sc * 1.3, now, q[2] > 0));   // 짚 둥우리 (750장)
  if (S.me && S.me.tks) for (const q of S.me.tks[1]) add(q[1] + 0.6, () => drawRedstart(ctx, toX(q[0]) + sc * 1.2, toY(q[1]) - sc * 0.3, sc * 2.0, now, Math.round(q[0] + q[1])));   // 딱새 (747장)
  if (S.me && S.me.srr) for (const q of S.me.srr[1]) add(q[1] - 1.3, () => drawHarrowLines(ctx, toX(q[0]), toY(q[1]), sc, now));   // 써레질한 논 (746장)
  if (S.me && S.me.bks) for (const b of S.me.bks[0]) add(b[1] + 1.0, () => drawNestBox(ctx, toX(b[0]), toY(b[1]), sc * 1.4, now, b[2], Math.round(b[0] * 7 + b[1])));   // 박새 둥지상자 (745장)
  if (S.me && S.me.kgj && S.me.kgj[0] >= 0) { const k = S.me.kgj; const sd = k[1] > riverX(k[2]) ? -1 : 1; add(k[2] + 3, () => drawLiftedStoneNest(ctx, toX(k[1]) + sd * sc * 1.1, toY(k[2]) + sc * 0.6, sc * 1.6, now)); }   // 꺽지 (744장)
  if (S.me && S.me.ddk && S.me.ddk.length > 2) { const d = S.me.ddk; add(d[3] + 0.2, () => drawDeodeokVine(ctx, toX(d[2]), toY(d[3]), sc * 1.8, now)); }   // 더덕 (758장)
  if (S.me && S.me.dsr && S.me.dsr[2] < 80) { const d = S.me.dsr; add(d[1] + 0.4, () => drawVultures(ctx, toX(d[0]), toY(d[1]), sc * 1.3, now, !!d[4])); }   // 독수리 (757장)
  if (S.me && S.me.bto && S.me.bto[7] && S.me.bto[4] != null) { const m = S.me.bto; add(m[5] + 0.2, () => drawBoktoHearth(ctx, toX(m[4]), toY(m[5]), sc)); }   // 복토 (776장)
  if (S.me && S.me.dbs && S.me.dbs[3] > 0) { const m = S.me.dbs; add(m[1] + 0.35, () => drawWhiteEyes(ctx, toX(m[0]), toY(m[1]), sc, now, m[3])); }   // 동박새 (775장)
  if (S.me && S.me.jwg && S.me.jwg[3]) { const m = S.me.jwg; add(m[1] + 0.45, () => drawJowangBowl(ctx, toX(m[0] + 1.0), toY(m[1] + 0.45), sc, now)); }   // 조왕신 정화수 (773장)
  if (S.me && S.me.gcu) for (const q of S.me.gcu.b) add(q[1] + 0.2, () => drawPepper(ctx, toX(q[0]), toY(q[1]), sc * 1.2, now, q[2]));   // 고추 (779장)
  if (S.me && S.me.jpk && S.me.jpk.lv >= 0) { const b = S.me.jpk; if (b.s) add(b.s[1] + 0.3, () => drawHollyhock(ctx, toX(b.s[0]), toY(b.s[1]), sc * 1.5, now, b.lv, 1)); for (const q of b.b || []) add(q[1] + 0.2, () => drawHollyhock(ctx, toX(q[0]), toY(q[1]), sc * 1.3, now, q[2] ? b.lv : Math.min(b.lv, 0), 0)); }   // 접시꽃 (768장)
  if (S.me && S.me.ssh) { const b = S.me.ssh; if (b.s) add(b.s[1] + 0.3, () => drawLycoris(ctx, toX(b.s[0]), toY(b.s[1]), sc * 1.5, now, b.st, 1)); for (const q of b.b || []) add(q[1] + 0.2, () => drawLycoris(ctx, toX(q[0]), toY(q[1]), sc * 1.6, now, q[2] ? 2 : (b.st === 1 ? 1 : 0), 0)); }   // 상사화 (766장)
  if (S.me && S.me.ggj) { const d = S.me.ggj; add(d[1] + 0.3, () => drawWolfberry(ctx, toX(d[0]), toY(d[1]), sc * 1.6, now)); }   // 구기자 (765장)
  if (S.me && S.me.bkt) { const b = S.me.bkt; if (b.s) add(b.s[1] + 0.3, () => drawFourOClock(ctx, toX(b.s[0]), toY(b.s[1]), sc * 1.5, now, 1, b.s[3])); for (const q of b.b || []) add(q[1] + 0.2, () => drawFourOClock(ctx, toX(q[0]), toY(q[1]), sc * 1.4, now, q[2], q[3])); }   // 분꽃 (764장)
  if (S.me && S.me.dbk) { const d = S.me.dbk; add(d[1] + 0.3, () => drawCamellia(ctx, toX(d[0]), toY(d[1]), sc * 2.0, now, d[3])); }   // 동백 (763장)
  if (S.me && S.me.gnr) { const g = S.me.gnr; if (g.s) add(g.s[1] + 0.3, () => drawForsythia(ctx, toX(g.s[0]), toY(g.s[1]), sc * 2.0, now, 2)); for (const h of g.h || []) add(h[1] + 0.2, () => drawForsythia(ctx, toX(h[0]), toY(h[1]), sc * 1.7, now, h[2])); }   // 개나리 (762장)
  if (S.me && S.me.ayk) { const d = S.me.ayk; add(d[1] + 0.3, () => drawMallow(ctx, toX(d[0]), toY(d[1]), sc * 1.7, now, d[3])); }   // 아욱 (760장)
  if (S.me && S.me.uey) { const d = S.me.uey; add(d[1] + 0.3, () => drawBurdock(ctx, toX(d[0]), toY(d[1]), sc * 1.4, now)); }   // 우엉 (752장)
  if (S.me && S.me.dmj) { const d = S.me.dmj; add(d[1] + 0.2, () => drawEveningPrimrose(ctx, toX(d[0]), toY(d[1]), sc * 1.3, now, d[2], d[3], d[4])); }   // 달맞이꽃 (743장)
  if (S.me && S.me.sby && S.me.sby[0].length) { const pts = S.me.sby[0]; add(Math.min(...pts.map((q) => q[1])) - 0.5, () => drawShrimpEyes(ctx, pts, toX, toY, sc * 1.6, now)); }   // 새뱅이 (741장)
  if (S.me && S.me.sgr) { const m = S.me.sgr; add(m[1] - 1.5, () => drawRockRapids(ctx, toX(m[0]), toY(m[1]), sc * 1.7, now, m[2])); }   // 쏘가리 여울 (740장)
  if (S.me && S.me.jcp && S.me.jcp[2] < 1.6 && S.pos) { const k = 1 - S.me.jcp[2] / 1.6; add(S.pos.y + 0.05, () => drawSandSwirl(ctx, toX(S.pos.x), toY(S.pos.y), sc * 1.3, now, k)); }   // 재첩 (739장)
  if (S.me && S.me.mjr) for (const k of S.me.mjr[2]) add(k[1] + 0.3, () => drawWaterBugDad(ctx, toX(k[0] + 1.0), toY(k[1] + 0.6), sc * 1.6, now));   // 물자라 (738장)
  if (S.me && S.me.gap) { const b = S.me.gap; add(b[1] + 0.1, () => drawTigerBeetle(ctx, toX(b[0]), toY(b[1]), sc * 1.8, now)); }   // 길앞잡이 (737장)
  if (S.me && S.me.gmc) for (const k of S.me.gmc) add(k[2] + 0.2, () => drawSnakehead(ctx, toX(k[1]), toY(k[2]), sc * 1.6, now, k[3], k[4]));   // 가물치 (736장)
  if (S.me && S.me.ipb) { const m = S.me.ipb; add(m[1], () => drawFringeTree(m[0], m[1], m[2], sc, now, toX, toY)); }   // 입하 이팝나무 (734장)
  if (S.me && S.me.bgg) for (const k of S.me.bgg[0]) { const o = ps.find((q) => q[0] === k[0]); const x = o ? o[1] : k[1], y = o ? o[2] : k[2]; add(y + 0.4, () => drawHungryBowl(ctx, toX(x), toY(y), sc * 1.8, now)); }   // 보릿고개 (733장)
  if (S.me && S.me.mjn) for (const k of S.me.mjn) add(k[2] + 0.5, () => drawGiantWaterBug(ctx, toX(k[1]) + sc * 0.6, toY(k[2]) + sc * 0.3, sc * 1.5, now, k[3]));   // 물장군 (732장)
  if (S.me && S.me.hgj && S.me.hgj[2] > 0) { const k = S.me.hgj; add(k[1] + 1.4, () => drawPumpkinStrips(ctx, toX(k[0]) + sc * 2.6, toY(k[1]) + sc * 1.4, sc * 1.6, k[2], k[3])); }   // 추분 호박고지 (731장)
  if (S.me && S.me.msnE) for (const k of S.me.msnE) add(k[1] + 0.4, () => drawRiceCakeBubble(ctx, toX(k[0]), toY(k[1]), sc * 1.8, now));   // 머슴날 (730장)
  if (S.me && S.me.inyS) { const k = S.me.inyS; add(k[1] + 0.5, () => drawCarpLeap(ctx, toX(k[0]), toY(k[1]), sc * 1.6, k)); }   // 놓아준 잉어 (729장)
  if (S.me && S.me.idg) { const k = S.me.idg; if (k[3]) add(k[2] + 0.6, () => drawChigyemiTray(ctx, toX(k[1]), toY(k[2]) + sc * 0.8, sc * 1.4, now)); else add(k[2] + 0.3, () => worldLabel("마을 어른 · 치계미", toX(k[1]), toY(k[2]) - sc * 3.0, sc, "#ffe7a8")); }   // 입동 (728장)
  if (S.me && S.me.hbs) { const k = S.me.hbs; add(k[1] + 0.1, () => drawRuddyKingfisher(ctx, toX(k[0]), toY(k[1]), sc * 1.5, now)); }   // 호반새 (724장)
  if (S.me && S.me.mtd && S.pos) { const k = S.me.mtd, near = dist(k[0], k[1], S.pos.x, S.pos.y) < 2.2; add(k[1] - 0.3, () => drawPloverNest(ctx, toX(k[0]), toY(k[1]), sc * 1.6, (k[3] || near) && !k[4], k[4], now)); if (k[2]) add(k[2][1], () => drawPlover(ctx, toX(k[2][0]), toY(k[2][1]), sc * 2.6, now, true)); else if (k[5] || (!k[4] && !k[3] && !near && dist(k[0], k[1], S.pos.x, S.pos.y) > ((S.balance || {})["mtd.alarm"] ?? 10))) add(k[1], () => drawPlover(ctx, toX(k[0]), toY(k[1]), sc * 2.6, now, false)); }   // 물떼새 (723장)
  if (S.me && S.me.ydu && S.me.ydu[0] && S.me.ydu[3] > 0 && S.pos) { add(S.pos.y + 0.05, () => drawHairWashSplash(ctx, toX(S.pos.x), toY(S.pos.y), sc, now)); for (const o of ps) if (o[0] !== myId && dist(o[1], o[2], S.pos.x, S.pos.y) <= 6) add(o[2] + 0.05, () => drawHairWashSplash(ctx, toX(o[1]), toY(o[2]), sc, now)); }   // 유두 (719장)
  if (S.me && S.me.hns && S.me.hns[0] != null) { const k = S.me.hns; add(k[1], () => drawLonghornBeetle(ctx, toX(k[0]), toY(k[1]), sc * 1.5, now, k[2] < 3)); }   // 하늘소 (718장)
  if (S.me && S.me.gnc && S.me.gnc[0] >= 0) { const k = S.me.gnc; add(k[5] + 0.2, () => drawPopcornPot(ctx, toX(k[4]), toY(k[5]), sc, k, now)); if (k[0] >= k[1]) { const txt = k[0] > k[3] ? "탄내가 난다!" : k[0] >= k[2] ? "...타닥" : (k[0] - k[1]) / Math.max(1, k[2] - k[1]) > 0.3 ? "타닥! 타다닥! 타닥!" : "타닥"; add(k[5] + 0.3, () => worldLabel(txt, toX(k[4]), toY(k[5]) - sc * 3.6, sc, k[0] > k[3] ? "#ffb0a0" : "#fff2c8")); } }   // 강냉이 (717장)
  if (S.me && S.me.dnm) { const k = S.me.dnm; if (k[0] != null) add(k[1] - 0.6, () => drawStonecrop(ctx, toX(k[0]), toY(k[1]), sc * 1.3, k[2] && !k[3] ? 1 : 0, now)); if (k[4] && k[5]) add(k[4][1] + 1.2, () => drawStonecrop(ctx, toX(k[4][0] + 1.6), toY(k[4][1] + 1.2), sc * (k[5] === 1 ? 0.5 : 0.75), k[2] && k[5] === 2 ? 1 : 0, now)); }   // 돌나물 (715장)
  if (S.me && S.me.chp) { const k = S.me.chp; add(k[1], () => drawChopiBush(ctx, toX(k[0]), toY(k[1]), sc * 1.7, k[2] ? (k[3] ? 1 : 2) : 0, now)); }   // 초피 (710장)
  if (S.me && S.me.jsb) { const k = S.me.jsb; for (const h of k[0]) if (h[3] || h[0] === k[1]) add(h[2] + 1.2, () => drawJisinMark(ctx, toX(h[1]), toY(h[2]), sc, now, h[3] ? 1 : k[2])); if (k[1] != null && S.pos) add(S.pos.y + 0.3, () => worldLabel(`쿵! 쿵! 지신아 눌러라 ${Math.round(k[2] * 100)}%`, toX(S.pos.x), toY(S.pos.y) - sc * 3.2, sc, "#ffe7a8")); }   // 지신밟기 (709장)
  if (S.me && S.me.gym && S.me.gym[0] != null) { const k = S.me.gym; add(k[1], () => drawGoyomTree(ctx, toX(k[0]), toY(k[1]), sc * 1.3, k[2] ? (k[3] ? 1 : 2) : 0, now)); }   // 고욤 (708장)
  if (S.me && S.me.dld) { const d = S.me.dld; add(d[1], () => drawLiftStone(ctx, toX(d[0]), toY(d[1]), sc * 1.4, d[3], d[4])); }   // 들돌 (707장)
  if (S.me && S.me.gkt) for (const t of S.me.gkt) add(t[2] + 0.4, () => drawFallenGamFlowers(ctx, toX(t[1]), toY(t[2]), sc, t[0], t[3] ? 4 : 18));   // 감꽃 (706장)
  if (S.me && S.me.inv && S.me.inv["감꽃 목걸이"] && S.pos) add(S.pos.y + 0.05, () => drawGamNecklace(ctx, toX(S.pos.x), toY(S.pos.y), sc, now));
  if (S.me && S.me.mdm && S.me.mdm[0] != null) { const k = S.me.mdm; add(k[1], () => drawCockscombPatch(ctx, toX(k[0]), toY(k[1]), sc * 1.4, now, k[2] ? 2 : 1, 9)); }   // 맨드라미 (705장)
  if (S.me && S.me.sbj) { const k = S.me.sbj; add(k[1], () => drawAsterPatch(k[0], k[1], k[2], k[3], sc, now, toX, toY)); }   // 쑥부쟁이 (704장)
  if (S.me && S.me.mbd) { const k = S.me.mbd; if (k[0] != null) add(k[1], () => drawTurtleDoves(k[0], k[1], k[2], sc, now, toX, toY)); if (k[5]) add(k[5][1], () => drawDoveNest(k[5][0], k[5][1], sc, now, toX, toY)); }   // 멧비둘기 (703장)
  if (S.me && S.me.gss && S.pos) { const g = S.me.gss; add(S.pos.y + 0.6, () => drawGoFight(g, sc, now, toX, toY)); }   // 고싸움 (702장)
  if (S.me && S.me.mru) { const m = S.me.mru; m[0].forEach((t, i) => add(t[1], () => drawPoplar(t[0], t[1], i, i === 0 ? m[1] : null, sc, now, toX, toY))); }   // 미루나무 (701장)
  if (S.me && S.me.tog && S.me.tog[2]) { const k = S.me.tog; add(k[1], () => drawCrestedIbis(k[0], k[1], sc, now, toX, toY)); }   // 따오기 (700장)
  if (S.me && S.me.cnr) { const k = S.me.cnr; add(k[1], () => drawTigerLily(k[0], k[1], 3, k[2], sc, now, toX, toY)); }   // 참나리 (698장)
  if (S.me && S.me.cnrB) for (const b of S.me.cnrB) add(b[1], () => drawTigerLily(b[0], b[1], b[2] ? 1 : 0, S.me.cnr ? S.me.cnr[2] : ((S.wx && S.wx.season) === "가을" ? 3 : (S.wx && S.wx.season) === "봄" ? 4 : 1), sc, now, toX, toY, b[3]));
  if (S.me && S.me.bmd) { const k = S.me.bmd; add(k[1], () => drawMockStrawberry(k, sc, now, toX, toY)); }   // 뱀딸기 (697장)
  if (S.me && S.me.wcr) { const k = S.me.wcr; add(k[1], () => drawDaylily(k, sc, now, toX, toY)); }   // 원추리 (696장)
  if (S.me && S.me.ttb) { const k = S.me.ttb; if (k[1]) add(k[1][1] - 0.1, () => drawGroundWasps(k[1][0], k[1][1], k[1][2], false, sc, now, toX, toY)); for (const m of k[3]) if (!k[1] || Math.hypot(m[0] - k[1][0], m[1] - k[1][1]) > 0.1) add(m[1] - 0.1, () => drawGroundWasps(m[0], m[1], 1, false, sc, now, toX, toY)); if (S.pos && (k[2] || k[0] > 0)) add(S.pos.y + 0.4, () => drawGroundWasps(S.pos.x, S.pos.y, 0, true, sc, now, toX, toY, k)); }   // 땅벌 (695장)
  if (S.me && S.me.kdg && S.me.kdg[0] === 1 && S.me.kdg[8]) { const e = S.me.kdg; add(e[8][1] + 0.6, () => drawPuppetShow(e, sc, now, toX, toY)); }   // 꼭두각시 (694장)
  if (S.me && S.me.sgs && S.me.sgs[0]) { const k = S.me.sgs; add(k[0][1] - 0.5, () => drawMinnows(k, sc, now, toX, toY)); if (S.pos) add(S.pos.y - 0.05, () => drawMyShadow(k, sc, toX, toY)); }   // 송사리 (693장)
  if (S.me && S.me.gcn && S.me.gcn[0] === 1) { const e = S.me.gcn; e[2].forEach((s2, i) => add(s2[1], () => drawTrainStation(s2, ["솔밭역", "냇가역", "바위역"][i], i === e[3], sc, now, toX, toY))); add(e[4][1], () => drawTrainStation([e[4][0], e[4][1], 0], "우리 마을역", e[3] === 3, sc, now, toX, toY)); e[1].forEach((c, i) => add(c[1], () => drawTrainCar(e, i, sc, now, toX, toY))); }   // 기차놀이 (692장)
  if (S.me && S.me.dmr && S.me.dmr[0]) { const m = S.me.dmr[0], k = S.me.dmr; add(m[1] + 0.02, () => drawLizard(m, k, sc, now, toX, toY)); }   // 도마뱀 (690장)
  if (S.me && S.me.dmr && S.me.dmr[3] > 0 && S.pos) { const k = S.me.dmr; add(S.pos.y + 0.3, () => drawLizardTail(k, sc, now, toX, toY)); }
  if (S.me && S.me.ujw && S.me.ujw[8] != null) { const e = S.me.ujw; add(e[9] - 2.5, () => drawUrijipLines(e, sc, now, toX, toY)); }   // 우리 집에 왜 왔니 (689장)
  if (S.me && S.me.smg && S.me.smg[0]) { const m = S.me.smg[0]; add(m[1] + 0.05, () => drawMantis(m, sc, now, toX, toY)); }   // 사마귀 (688장)
  if (S.me && S.me.sss && S.me.sss[1] != null) { const e = S.me.sss; add(e[2] + 0.1, () => drawClapPartner(e, sc, now, toX, toY)); }   // 쎄쎄쎄 (687장)
  if (S.me && S.me.tkg && S.me.tkg[1] != null) { const e = S.me.tkg; add(e[2] + 0.1, () => drawTaekkyeonFoe(e, sc, now, toX, toY)); }   // 택견 (685장)
  if (S.me && S.me.mbg && S.pos && (S.me.mbg[4] || S.me.mbg[5] || S.me.mbg[0] === 2)) { const m = S.me.mbg; add(S.pos.y + 0.8, () => drawBeetleBowl(m, toX(S.pos.x + 1.6), toY(S.pos.y + 0.9), sc, now)); }   // 물방개 (684장)
  if (S.me && S.me.dmn && S.me.dmn[1] != null) { const e = S.me.dmn; add(e[2] + 0.2, () => drawGateKids(e, sc, now, toX, toY)); }   // 동대문 놀이 (683장)
  if (S.me && S.me.htt) for (const f of S.me.htt[0]) add(f[1] + 0.9, () => drawHoopoe(f, sc, now, toX, toY));   // 후투티 (682장)
  if (S.me && S.me.sdk) { const e = S.me.sdk; add(e[1], () => drawNightjarNest(e, sc, now, toX, toY)); }   // 쏙독새 (681장)
  if (S.me && S.me.yss && S.me.yss[0] === 1 && S.me.yss[2] != null && S.pos) { const e = S.me.yss; add(S.pos.y + 200, () => drawRivalKite(e, sc, now, toX, toY)); }   // 연싸움 (679장)
  if (S.me && S.me.ltt && S.me.ltt[1] != null) { const e = S.me.ltt; add(e[2], () => drawIceTagKid(e[1], e[2], sc, now, toX, toY, 0, e[0] === 1)); if (e[3] != null) add(e[4], () => drawIceTagKid(e[3], e[4], sc, now, toX, toY, e[5] ? 2 : 1, true)); if (e[0] === 1 && S.pos) add(S.pos.y + 0.3, () => worldLabel(e[6] > 0 ? `얼음! ${Math.ceil(e[6])}` : `${Math.ceil(e[8])}초 · 얼음 ${e[7]}`, toX(S.pos.x), toY(S.pos.y) - sc * 2.6, sc, e[6] > 0 ? "#cfe9ff" : "#f3ead8")); }   // 얼음땡 (678장)
  if (S.me && S.me.chs) { const e = S.me.chs; add(e[1], () => drawPortulacaPatch(e[0], e[1], sc, toX, toY, now, e[2])); }   // 채송화 (677장)
  if (S.me && S.me.hwn) { const e = S.me.hwn; add(e[1] + 0.05, () => drawStorkNest(e, sc, now, toX, toY)); }   // 황새 (674장)
  if (S.me && S.me.pss && S.me.pss[6] != null) { const e = S.me.pss; add(e[7] + 0.1, () => drawGrassFight(e, sc, now, toX, toY)); }   // 풀싸움 (673장)
  if (S.me && S.me.yuy && S.me.yuy[0] != null) { const e = S.me.yuy; add(e[1], () => drawFoxKid(e, sc, now, toX, toY)); }   // 여우야 여우야 (672장)
  if (S.me && S.me.tjj) { const e = S.me.tjj; add(e[1], () => drawTrifoliate(e[0], e[1], sc, toX, toY, 1, e[2], 2.3)); for (const h of e[5]) { for (let k = 0; k < 18; k++) { const a = k / 18 * TAU, hx = h[0] + Math.cos(a) * 2.5, hy = h[1] + Math.sin(a) * 1.7; add(hy, () => drawTrifoliate(hx, hy, sc, toX, toY, h[2], h[3] && k % 3 === 0, 0.55)); } } }   // 탱자 (671장)
  if (S.me && S.me.ppk) { const e = S.me.ppk; add(e[1], () => drawBabsaeNest(e, sc, now, toX, toY)); }   // 뻐꾸기 (670장)
  if (S.me && S.me.kkj && S.me.kkj[5] === -1 && S.pos) { const k = S.me.kkj; drawTailLineTrail(k); add(k[1] - 6.5, () => drawTailGame(k, sc, toX, toY)); add(S.pos.y + 0.3, () => worldLabel(`${Math.ceil(k[4])}초`, toX(S.pos.x), toY(S.pos.y) - sc * 3.0, sc, "#fff4d6")); tailKids(k).forEach((d) => add(d[1], () => drawTailKid(ctx, toX(d[0]), toY(d[1]), sc * 2.1, lineW(sc), d[2], d[3], now / 1000, d[4]))); }   // 꼬리잡기 (669장)
  else if (S._kkjTrail) S._kkjTrail = null;
  if (S.me && S.me.kkj && S.me.kkj[5] >= 0 && S.pos) { const r = S.me.kkj[5]; add(S.pos.y + 0.2, () => worldLabel(r ? "잡았다!" : "놓쳤다…", toX(S.pos.x), toY(S.pos.y) - sc * 3.2, sc, r ? "#ffe7a8" : "#cfe8ff")); }
  if (S.me && S.me.bcj) { const e = S.me.bcj; add(e[1] - 0.05, () => drawWildCherry(e, sc, now, toX, toY)); if (e[8] != null) add(e[9], () => drawCherryPit(e, sc, toX, toY)); }   // 버찌 (668장)
  if (S.me && S.me.omj) { const e = S.me.omj; add(e[1] - 0.05, () => drawOmijaVine(e, sc, now, toX, toY)); }   // 오미자 (667장)
  if (S.me && S.me.mgw) { const e = S.me.mgw; add(e[1] - 0.05, () => drawQuinceTree(e, sc, now, toX, toY)); if (e[7] > 0 && e[5] != null) add(e[6] + 0.3, () => drawQuinceScent(e, sc, now, toX, toY)); }   // 모과 (666장)
  if (S.me && S.me.sso) { const e = S.me.sso; add(e[1] - 0.05, () => drawCornelTree(e, sc, now, toX, toY)); }   // 산수유 (665장)
  if (S.me && S.me.gni && !S.me.gni[6]) { const e = S.me.gni; add(e[1] - 0.5, () => drawSwans(e, sc, now, toX, toY)); }   // 고니 (664장)
  if (S.me && S.me.gni && S.me.gni[6] && S.pos) { add(S.pos.y + 60, () => drawSwanFlyover(toX, toY, sc, now)); }
  if (S.me && S.me.yci && S.me.yci[2] < 30) { const e = S.me.yci; add(e[1] + 0.3, () => drawKatydid(e, sc, now, toX, toY)); }   // 여치 (663장)
  if (S.me && S.me.csd && S.me.csd[0] != null) { const e = S.me.csd; add(e[1], () => drawSieveTrap(e, sc, now, toX, toY)); }   // 참새 덫 (662장)
  if (S.me && S.me.ckk) { const e = S.me.ckk; add(e[1], () => drawKudzu(e, sc, now, toX, toY)); }   // 칡꽃 (661장)
  if (S.me && S.me.kmj) { const e = S.me.kmj; add(e[1], () => drawNightshade(e, sc, now, toX, toY)); }   // 까마중 (660장)
  if (S.me && S.me.kmj && S.me.kmj[6] && S.pos) { add(S.pos.y + 0.5, () => drawPurpleTongue(toX, toY, sc, now)); }
  if (S.me && S.me.gub && S.me.gub[5]) { const e = S.me.gub; add(e[2] + 0.6, () => drawGrubs(e, sc, now, toX, toY)); }   // 굼벵이 (659장)
  if (S.me && S.me.slg) { const e = S.me.slg; add(e[2] + 40, () => drawKite(e, sc, now, toX, toY)); }   // 솔개 (658장)
  if (S.me && S.me.kwr && S.me.kwr[2]) { const e = S.me.kwr; add(e[1], () => drawGroundCherry(e, sc, now, toX, toY)); }   // 꽈리 덤불 (657장)
  if (S.me && S.me.kwr && S.me.kwr[7] && S.pos) { add(S.pos.y + 0.5, () => drawKwrPop(toX, toY, sc, now)); }
  if (S.me && S.me.hrs && S.me.hrs[1] && S.pos) { add(S.pos.y + 4, () => drawMayflies(toX, toY, sc, now)); }   // 하루살이 떼 (655장)
  if (S.me && S.me.sdu && S.me.sdu[0] != null && S.me.sdu[2]) { const e = S.me.sdu; add(e[1], () => drawHorsetail(e, sc, now, toX, toY)); }   // 쇠뜨기 (654장)
  if (S.me && S.me.mdb && S.me.mdb[3] && S.pos) { const m = S.me.mdb; add(S.pos.y + 3, () => drawMalttukPop(m, toX(S.pos.x), toY(S.pos.y), sc, now)); }   // 말뚝박기 (653장)
  if (S.me && S.me.dgr) { const e = S.me.dgr; add(e[1] + 1, () => drawSolomonSeal(e, sc, now, toX, toY)); }   // 둥굴레 (652장)
  if (S.me && S.me.ppb) { const e = S.me.ppb; add(e[1], () => drawCogonPatch(e, sc, now, toX, toY)); }   // 삐비 띠밭 (651장)
  if (S.me && S.me.gjb && S.me.gjb[1] > 0.6 && S.me.gjb[5] != null) { const b = S.me.gjb; add(b[6] + 0.2, () => { const x = toX(b[5]) + sc * 0.7, y = toY(b[6]) - sc * 3.3; if (onScreen(x, y, sc * 2)) drawVariedTit(x, y, sc * 1.6, now, -1); }); }   // 나무에서 엿보는 곤줄박이 (650장)
  if (S.me && S.me.hms) { const h = S.me.hms; add(h[1] + 1.5, () => drawWagtail(h, sc, now, toX, toY)); }   // 할미새 (649장)
  if (S.me && S.me.ekg) { const e = S.me.ekg; add(e[1], () => drawThistles(e, sc, now, toX, toY)); }   // 엉겅퀴 (648장)
  if (S.me && S.me.sgj && S.me.sgj[4]) { const q = S.me.sgj; add(q[1] - 0.5, () => drawWaterStriders(q, sc, now, toX, toY)); }   // 소금쟁이 (647장)
  if (S.me && S.me.gts && S.me.gts[2]) { const n = S.me.gts; add(n[1] + 0.8, () => drawWren(n, sc, now, toX, toY)); }   // 굴뚝새 (646장)
  if (S.me && S.me.jlg) for (const c of S.me.jlg) add(c[1] - 2, () => drawPlantain(c, sc, now, toX, toY));   // 질경이 (645장)
  if (S.me && S.me.gjc) { const n = S.me.gjc; add(n[1] - 1, () => drawGujeolcho(n, sc, now, toX, toY)); }   // 구절초 (643장)
  if (S.me && S.me.tkc) { const n = S.me.tkc; add(n[1] + 0.4, () => drawShrikeLarder(n, sc, now, toX, toY)); }   // 때까치 (642장)
  if (S.me && S.me.wng) { const n = S.me.wng; add(n[1] - 0.5, () => drawMandarinDucks(n, sc, now, toX, toY)); }   // 원앙 (641장)
  if (S.me && S.me.akh) { const n = S.me.akh; add(n[7] + 0.6, () => drawPetroglyphs(n, sc, now, toX, toY)); }   // 암각화 (640장)
  if (S.me && S.me.cgr) { const n = S.me.cgr; add(n[1] + 0.5, () => drawTreeFrog(n, sc, now, toX, toY)); }   // 청개구리 (639장)
  if (S.me && S.me.jdr) { const n = S.me.jdr; add(n[1] + 40, () => drawSkylark(n, sc, now, toX, toY)); }   // 종다리 (637장)
  if (S.me && S.me.nsg) { const n = S.me.nsg; add(n[1] - 0.3, () => drawBaskTurtle(n, sc, now, toX, toY)); }   // 남생이 (636장)
  if (S.me && S.me.nru) { const n = S.me.nru; add(n[1], () => drawFawn(n, sc, now, toX, toY)); }   // 노루 새끼 (634장)
  if (S.me && S.me.mkg && S.pos) { const m = S.me.mkg; mkgFrogs().forEach(([fx, fy], i) => add(fy, () => drawMaengkkong(i, fx, fy, m, sc, now, toX, toY))); }   // 맹꽁이 (633장)
  if (S.me && S.me.agw) for (const q of S.me.agw) add(q[3] === 2 ? q[2] + 0.5 : q[2] - 0.6, () => drawAntlionPit(q, sc, now, toX, toY));   // 개미귀신 (630장)
  if (S.me && S.me.hlm) { const e = S.me.hlm; for (let i = 0; i < 38; i++) { const a = i * 2.399, r = Math.sqrt((i + 0.5) / 38) * 5.5, ox = Math.cos(a) * r, oy = Math.sin(a) * r * 0.8; add(e[1] + oy + 0.05, () => drawPasqueFlower(e, i, e[0] + ox, e[1] + oy, sc, now, toX, toY)); } }   // 할미꽃 (628장)
  if (S.me && S.me.eok) { const e = S.me.eok; add(e[1] - 14, () => drawSilverGround(e, sc, toX, toY)); for (let i = 0; i < 140; i++) { const a = i * 2.399, r = Math.sqrt((i + 0.5) / 140) * 14, ox = Math.cos(a) * r, oy = Math.sin(a) * r * 0.8; add(e[1] + oy + 0.05, () => drawSilverGrass(e, i, e[0] + ox, e[1] + oy, sc, now, toX, toY)); } }   // 억새밭 (593장)
  if (S.me && S.me.ksf) { const k = S.me.ksf; add(k[1] + 0.3, () => drawKingfisher(k, sc, now, toX, toY)); }   // 물총새 (592장)
  if (S.me && S.me.osr) { const o = S.me.osr; for (const d of o.dens) add(d[1] + 0.2, () => drawBadgerDen(d, o.near === d[3] ? o.out : null, sc, now, toX, toY)); }   // 오소리 굴 (591장)
  if (S.me && S.me.mch) { const m = S.me.mch; add(m[1] + 0.1, () => drawQuailNest(m, sc, toX, toY)); }   // 메추라기 둥지 (587장)
  if (S.me && S.me.dru && S.me.dru[2]) { const d = S.me.dru; for (let i = 0; i < 7; i++) { const ox = ((i * 37) % 11) - 5, oy = ((i * 53) % 7) - 3; add(d[1] + oy + 0.5, () => drawCrane(d, i, d[0] + ox, d[1] + oy, sc, now, toX, toY)); } }   // 두루미 (586장)
  if (S.me && S.me.sdg) { const s = S.me.sdg; add(s[1] + 0.2, () => drawDungBeetle(s, sc, now, toX, toY)); }   // 쇠똥구리 (585장)
  if (S.me && S.me.onb) { const o = S.me.onb; add(o[2] - 1.5, () => drawLogBridge(o, sc, now, toX, toY)); }   // 외나무다리 (584장): 물 위라 앞쪽 것들보다 먼저
  if (S.me && S.me.hdb) { const h = S.me.hdb; add(wreckSortKey(h[0], h[1]), () => drawRockingStone(h, toX(h[0]), toY(h[1]), sc, now)); }   // 흔들바위 (580장)
  if (S.me && S.me.dsn) { const d = S.me.dsn; add(wreckSortKey(d[0], d[1]), () => drawDangsan(d, toX(d[0]), toY(d[1]), sc, now, dist(d[0], d[1], meX, meY) < 7)); }   // 당산나무 (575장)
  for (const f of S.fires) add(wreckSortKey(f[1], f[2]), () => drawFire(f, toX(f[1]), toY(f[2]), sc, now));
  for (const p of ps) {
    const isMe = p[0] === myId;
    const pp = isMe ? [...p] : p;
    if (isMe) { pp[1] = meX; pp[2] = meY; if (S.input.x || S.input.y) pp[3] = S.myFacing; }
    const mv = isMe ? !!(S.input.x || S.input.y) : isMoving("p" + p[0], p[1], p[2], now);
    if ((S.kk || []).includes(p[0]) && darkness < 0.5) add(pp[2] + 0.4, () => drawKkachi(pp, toX, toY, sc, now, mv));   // 단골 까치: 곁을 깡충거리거나 머리 위를 난다
    add(isMe && meInWreck ? S.wreck[1] + 0.02 : wreckSortKey(pp[1], pp[2]), () => {
      drawPerson(pp, toX(pp[1]), toY(pp[2]), sc, now, isMe, mv);
      if (isMe && S.me && S.me.gjb && (S.me.gjb[1] >= 0 || S.me.gjb[4])) drawTitHand(S.me.gjb, toX(pp[1]), toY(pp[2]), sc, now);   // 곤줄박이 (650장)
      if (isMe && S.me && S.me.dbn && S.me.dbn[0] > 0) drawBurrs(S.me.dbn[0], toX(pp[1]), toY(pp[2]), sc);   // 도깨비바늘 (629장)
      if ((S.jg || []).includes(pp[0])) drawJegi(pp, toX, toY, sc, now);
      if ((S.mk || []).includes(pp[0])) drawMukgam(pp, toX, toY, sc, now);   // 멱감기: 물보라와 물결 (160장)   // 제기차기: 발 위로 오르내리는 제기 (사람 앞에)
      if (pp[4] & 512) { const t = (now / 1400 + pp[0] * 0.37) % 1; if (t < 0.5) { const k = t / 0.5; ctx.fillStyle = `rgba(150,170,130,${0.55 * (1 - k)})`; for (let i = 0; i < 3; i++) { ctx.beginPath(); ctx.arc(toX(pp[1]) + sc * (0.35 + k * 0.6 + i * 0.12), toY(pp[2]) - sc * (1.55 + i * 0.1 - k * 0.1), sc * (0.08 + k * 0.12), 0, TAU); ctx.fill(); } } }   // 돌림병: 콜록 기침
      if (pp[4] & 4096) drawBoundRope(toX(pp[1]), toY(pp[2]), sc, now);   // 포승줄에 묶였다
      else if ((pp[4] & 2048) && !isMe) worldLabel("⚠ 도둑!", toX(pp[1]), toY(pp[2]) - sc * 3.0, sc, "#ff8f80");
    });
  }
  for (const t of ti) { const mv = isMoving("t" + t[0], t[1], t[2], now); add(wreckSortKey(t[1], t[2]), () => {
    if ((S.dp || []).includes(t[0])) drawPoison(toX(t[1]), toY(t[2]), sc, now, t[0]);   // 독화살 맞은 호랑이 (159장)
    if (t[4] !== "trapped") return drawTiger(t, toX(t[1]), toY(t[2]), sc, now, mv);
    const x = toX(t[1]) + Math.sin(now / 70) * sc * 0.08, y = toY(t[2]);   // 구덩이에 빠졌다: 허리 아래는 구멍 속, 몸부림친다
    ctx.save(); ctx.beginPath(); ctx.rect(x - sc * 3, y - sc * 4, sc * 6, sc * 4 - sc * 0.05); ctx.clip();
    drawTiger(t, x, y + sc * 0.6, sc, now, true); ctx.restore();
  }); }
  items.sort((a, b) => a[0] - b[0]);
  for (const it of items) it[1]();
  // 3) 효과
  drawParticles(toX, toY, sc, dt);
  for (const fx of S.fx) {
    const age = (now - fx.t) / 1000; if (age > 3) continue;
    if (fx.kind === "bubble") {   // 비눗방울 (450장): 대롱 끝에서 동글동글 떠올라 바람 따라 흐르다 톡 (겨울 맑은 날엔 서리꽃 얼음 방울)
      const life = fx.ice ? 2.9 : 2.6; if (age > life) continue;
      for (let i = 0; i < fx.n; i++) {
        const st = i * 0.12, a = age - st; if (a < 0 || a > life - (i % 4) * 0.35) continue;
        const r = sc * (0.2 + ((i * 37) % 10) / 28) * Math.min(1, a * 3 + 0.3), drift = Math.sin(a * 2 + i) * sc * 0.6 + a * sc * (1.3 + (i % 3) * 0.5), X = toX(fx.x) + sc * 0.7 + drift, Y = toY(fx.y) - sc * 1.7 - a * sc * (1.1 + (i % 5) * 0.25) - (i % 2) * sc * 0.3;
        ctx.fillStyle = fx.ice ? "rgba(225,240,255,0.45)" : "rgba(190,225,255,0.18)"; ctx.strokeStyle = fx.ice ? "rgba(140,180,220,0.9)" : "rgba(110,150,200,0.7)"; ctx.lineWidth = 1.5;
        ctx.beginPath(); ctx.arc(X, Y, r, 0, TAU); ctx.fill(); ctx.stroke();
        if (fx.sun && !fx.ice) { ctx.strokeStyle = `hsla(${(a * 120 + i * 40) % 360},85%,65%,0.6)`; ctx.lineWidth = 2; ctx.beginPath(); ctx.arc(X, Y, r * 0.82, 0.3, 1.9); ctx.stroke(); }
        if (fx.ice) { ctx.strokeStyle = "rgba(255,255,255,0.85)"; ctx.lineWidth = 1; ctx.beginPath(); for (let k = 0; k < 6; k++) { const t = k * Math.PI / 3 + i; ctx.moveTo(X, Y); ctx.lineTo(X + Math.cos(t) * r * 0.75, Y + Math.sin(t) * r * 0.75); } ctx.stroke(); }
        ctx.fillStyle = "rgba(255,255,255,0.9)"; ctx.beginPath(); ctx.arc(X - r * 0.38, Y - r * 0.38, r * 0.22, 0, TAU); ctx.fill();
      }
      continue;
    }
    if (fx.kind === "neol") {   // 널뛰기: 널 양 끝에서 두 사람이 번갈아 솟고 "쿵!" "덕!"
      if (age > 2.8) continue; const X = toX(fx.x), Y = toY(fx.y) - sc * 0.5, ph = age / 0.32;
      for (const e of [-1, 1]) {
        const up = Math.max(0, Math.sin(ph * Math.PI / 2 + (e > 0 ? Math.PI / 2 : 0))) * sc * (0.8 + fx.h * 0.6), px = X + e * sc * 1.55, py = Y - sc * 0.9 - up;
        ctx.fillStyle = "rgba(40,30,20,0.18)"; ctx.beginPath(); ctx.ellipse(px, Y + sc * 0.1, sc * 0.3, sc * 0.08, 0, 0, TAU); ctx.fill();
        ctx.fillStyle = e < 0 ? "#c0392b" : "#2e6fb0"; ctx.strokeStyle = THEME.ink; ctx.lineWidth = 2;
        ctx.beginPath(); ctx.moveTo(px - sc * 0.32, py + sc * 0.75); ctx.quadraticCurveTo(px, py - sc * 0.1, px + sc * 0.32, py + sc * 0.75); ctx.closePath(); ctx.fill(); ctx.stroke();   // 치마저고리
        ctx.fillStyle = "#f2d3b0"; ctx.beginPath(); ctx.arc(px, py - sc * 0.15, sc * 0.2, 0, TAU); ctx.fill(); ctx.stroke();
        ctx.fillStyle = THEME.ink; ctx.beginPath(); ctx.arc(px, py - sc * 0.24, sc * 0.17, Math.PI, 0); ctx.fill();
      }
      ctx.font = `bold ${Math.round(sc * 0.55)}px sans-serif`; ctx.textAlign = "center"; ctx.fillStyle = `rgba(60,40,20,${1 - age / 2.8})`;
      ctx.fillText(Math.floor(ph) % 2 ? "덕!" : "쿵!", X, Y - sc * (2.2 + fx.h * 0.4));
      continue;
    }
    if (fx.kind === "bureom") {   // 부럼 깨기 (168장): 입가에서 "딱!" 글씨가 튀고 껍데기 조각이 사방으로 흩어진다
      if (age > 1.8) continue; const X = toX(fx.x), Y = toY(fx.y) - sc * 1.9, k = age / 1.8;
      for (let i = 0; i < 8; i++) { const a = i * 0.785 + fx.t % 3, r = sc * (0.3 + k * 1.1), px = X + Math.cos(a) * r, py = Y + Math.sin(a) * r * 0.7 + k * k * sc * 1.2; ctx.globalAlpha = 1 - k; ctx.fillStyle = i % 2 ? "#7a3e1c" : "#c8a060"; ctx.beginPath(); ctx.moveTo(px, py - sc * 0.08); ctx.lineTo(px + sc * 0.08, py + sc * 0.06); ctx.lineTo(px - sc * 0.07, py + sc * 0.05); ctx.closePath(); ctx.fill(); }
      ctx.globalAlpha = 1; const s = 1 + Math.max(0, 0.4 - age) * 1.5; ctx.font = `bold ${Math.round(sc * 0.6 * s)}px sans-serif`; ctx.textAlign = "center"; ctx.lineWidth = 3; ctx.strokeStyle = `rgba(255,250,235,${1 - k})`; ctx.fillStyle = `rgba(120,60,20,${1 - k})`;
      ctx.strokeText("딱!", X + sc * 0.6, Y - sc * (0.4 + k * 0.6)); ctx.fillText("딱!", X + sc * 0.6, Y - sc * (0.4 + k * 0.6));
      continue;
    }
    if (fx.kind === "sebae") {   // 설날 세배: 절하는 쪽에서 "새해 복 많이 받으세요!" 글씨가 오르고 색동 꽃잎이 흩날린다
      if (age > 2.8) continue; const X = toX(fx.x), Y = toY(fx.y), k = age / 2.8, cols = ["#d8463a", "#f2c84b", "#3f7fc9", "#4ea25a", "#c560a8"];
      for (let i = 0; i < 12; i++) { const a = i * 0.52 + fx.t % 7, r = sc * (0.6 + k * 2.2), px = X + Math.cos(a) * r, py = Y - sc * 1.6 - Math.sin(a) * r * 0.6 + k * sc * 1.2; ctx.fillStyle = cols[i % 5]; ctx.globalAlpha = 1 - k; ctx.beginPath(); ctx.ellipse(px, py, sc * 0.09, sc * 0.05, a + age * 4, 0, TAU); ctx.fill(); }
      ctx.globalAlpha = 1; ctx.font = `bold ${Math.round(sc * 0.5)}px sans-serif`; ctx.textAlign = "center"; ctx.lineWidth = 3; ctx.strokeStyle = `rgba(255,250,235,${1 - k})`; ctx.fillStyle = `rgba(150,30,30,${1 - k})`;
      ctx.strokeText("새해 복 많이 받으세요!", X, Y - sc * (2.8 + k * 0.8)); ctx.fillText("새해 복 많이 받으세요!", X, Y - sc * (2.8 + k * 0.8));
      continue;
    }
    if (fx.kind === "jul") {   // 줄다리기: 깃발 앞 굵은 줄이 이쪽저쪽 출렁이고 "영차!" 글씨가 솟는다
      if (age > 2.8) continue; const X = toX(fx.x), Y = toY(fx.y) + sc * 2.2, len = sc * (2 + fx.n * 0.7), sway = Math.sin(age * 9) * sc * 0.35 * (1 - age / 2.8) + (fx.win ? -1 : 1) * sc * 0.6 * Math.min(1, age / 2.2);
      ctx.lineCap = "round"; ctx.strokeStyle = THEME.ink; ctx.lineWidth = sc * 0.24; ctx.beginPath(); ctx.moveTo(X - len + sway, Y); ctx.quadraticCurveTo(X + sway, Y + sc * 0.25, X + len + sway, Y); ctx.stroke();
      ctx.strokeStyle = "#c9a66b"; ctx.lineWidth = sc * 0.15; ctx.stroke();
      ctx.fillStyle = "#c0392b"; ctx.beginPath(); ctx.arc(X + sway, Y + sc * 0.12, sc * 0.16, 0, TAU); ctx.fill();
      ctx.font = `bold ${Math.round(sc * 0.55)}px sans-serif`; ctx.textAlign = "center"; ctx.fillStyle = `rgba(60,40,20,${1 - age / 2.8})`;
      ctx.fillText("영차!", X - len * 0.6, Y - sc * (0.8 + (age % 0.7) * 1.2)); ctx.fillText("영차!", X + len * 0.6, Y - sc * (0.8 + ((age + 0.35) % 0.7) * 1.2));
      continue;
    }
    if (fx.kind === "bolt") {   // 벼락: 하늘에서 나무로 내리꽂는 번개 줄기
      if (age > 0.5) continue; const X = toX(fx.x), Y = toY(fx.y) - sc * 1.4; let px = X + sc * 1.5, py = -20;
      ctx.lineCap = "round"; ctx.lineJoin = "round";
      for (const [lw, col] of [[10, "rgba(180,200,255,0.35)"], [4, "#fffbe6"]]) { ctx.strokeStyle = col; ctx.lineWidth = lw; ctx.beginPath(); ctx.moveTo(px, py); let s = 1; for (let i = 1; i <= 7; i++) { const k = i / 7; ctx.lineTo(lerp(px, X, k) + (i < 7 ? Math.sin(fx.t + i * 2.3) * sc * 0.7 * s : 0), lerp(py, Y, k)); s = -s; } ctx.stroke(); }
      continue;
    }
    if (fx.kind === "hawk") {   // 매: 높이 솟았다가 먹이로 내리꽂고 돌아온다
      if (age > 1.6) continue; const k = age < 0.8 ? age / 0.8 : 1 - (age - 0.8) / 0.8;
      const ax = lerp(fx.x, fx.x3, k), ay = lerp(fx.y, fx.y3, k), lift = sc * (1.4 + Math.sin(k * Math.PI) * 3.2), flap = Math.sin(now / 60) * 0.5;
      const X = toX(ax), Y = toY(ay) - lift, w = sc * 0.55;
      ctx.fillStyle = "#7a5a3a"; ctx.strokeStyle = THEME.ink; ctx.lineWidth = 2; ctx.beginPath();
      ctx.moveTo(X - w, Y - w * flap * 0.6); ctx.quadraticCurveTo(X - w * 0.4, Y - w * 0.3, X, Y); ctx.quadraticCurveTo(X + w * 0.4, Y - w * 0.3, X + w, Y - w * flap * 0.6); ctx.quadraticCurveTo(X + w * 0.3, Y + w * 0.1, X, Y + w * 0.25); ctx.quadraticCurveTo(X - w * 0.3, Y + w * 0.1, X - w, Y - w * flap * 0.6); ctx.fill(); ctx.stroke();
      continue;
    }
    if (fx.kind === "stone") {   // 돌팔매: 포물선으로 날아가는 작은 돌
      if (age > 0.45) continue; const k = age / 0.45;
      const ax = lerp(fx.x, fx.x3, k), ay = lerp(fx.y, fx.y3, k), lift = sc * (1.0 + Math.sin(k * Math.PI) * 1.4);
      ctx.fillStyle = "#8a8478"; ctx.strokeStyle = THEME.ink; ctx.lineWidth = 2; ctx.beginPath(); ctx.ellipse(toX(ax), toY(ay) - lift, sc * 0.12, sc * 0.09, 0, 0, TAU); ctx.fill(); ctx.stroke();
      continue;
    }
    if (fx.kind === "arrow") {
      if (age > 0.35) continue; const k = age / 0.35;
      const ax = lerp(fx.x, fx.x3, k), ay = lerp(fx.y, fx.y3, k), lift = sc * 1.1;
      ctx.strokeStyle = THEME.ink; ctx.lineWidth = 4; ctx.beginPath();
      ctx.moveTo(toX(ax), toY(ay) - lift); ctx.lineTo(toX(ax - (fx.x3 - fx.x) * 0.08), toY(ay - (fx.y3 - fx.y) * 0.08) - lift); ctx.stroke();
      ctx.strokeStyle = "#f0e0b8"; ctx.lineWidth = 2; ctx.stroke();
      continue;
    }
    ctx.strokeStyle = `rgba(255,255,255,${0.6 * (1 - age / 3)})`; ctx.lineWidth = 3; ctx.beginPath(); ctx.ellipse(toX(fx.x), toY(fx.y), sc * (6 + age * 10), sc * (3 + age * 5), 0, 0, TAU); ctx.stroke();
  }
  S.fx = S.fx.filter((fx) => now - fx.t < 3000);
  // 4) 어둠과 불빛
  if (S.rb) drawRainbow(S.rb, toX, toY, sc, now);
  if (S.sw && S.sw.length) drawSwarms(S.sw, toX, toY, sc, now);   // 분봉 벌 떼 (179장): 나뭇가지에 주렁주렁
  if (S.jj && S.jj.length) drawDragonflies(S.jj, toX, toY, sc, now);   // 고추잠자리 떼 (184장): 맑으면 높이, 비 오려면 낮게
  if (S.gr && S.gr.length) drawGeese(S.gr, toX, toY, sc, now);   // 기러기 떼 (174장): 땅에 ㅅ자 그림자, 하늘 높이 남쪽으로   // 무지개 (153장): 하늘에 걸리고 한쪽 끝이 땅에 닿는다
  if (S.wx && S.wx.crows && S.wx.crows.length && darkness < 0.6) drawCrowFlocks(toX, toY, sc, now);   // 까마귀 (221장): 무덤·고기 위를 맴돈다
  if (darkness > 0.3 && S.me && S.pos && S.wx && S.wx.season === "가을" && S.me.mukWater && (S.me.torch > 0 || (S.me.act && S.me.act[0] === "crab"))) drawCrabs(toX, toY, sc, now);   // 참게 (213장): 가을밤 불빛에 기어 나온다
  if (darkness > 0.01) drawDark(darkness, toX, toY, sc, now, ps);
  drawFireflies(S.ff, ps, toX, toY, sc, now, darkness);
  if (darkness > 0.3) drawOwlEyes(toX, toY, sc, now, darkness);   // 부엉이 눈이 어둠 속에 빛난다 (206장)
  if (darkness > 0.3 && S.me && S.me.sjTree) drawSojjeok(S.me.sjTree, toX, toY, sc, now, darkness);   // 소쩍새 (224장)
  if (S.wx && S.wx.ilsik > 0) drawEclipse(S.wx.ilsik, now);   // 불개와 일식 (216장): 하늘의 해가 검게 이지러진다
  if (S.wx && S.wx.yb) drawFoxShower(now);   // 여우비 (582장)
  if (S.me && S.me.cld) drawCloudShape(S.me.cld[0], now);   // 구름 구경 (581장)
  if (S.me && S.me.sbs && S.me.sbs[0]) drawMorningStar(now, darkness);   // 샛별 (644장)
  if (S.wx && S.wx.wsk > 0 && darkness > 0.4) drawBloodMoon(S.wx.wsk, now, darkness);   // 월식 (631장)
  if (S.me && S.me.hds && S.me.hds[4]) drawGlider(S.me.hds[4], sc, now, toX, toY);
  if (S.me && S.me.prs && S.me.prs[2]) drawBlueRoller(S.me.prs, sc, now, toX, toY);
  if (S.me && S.me.sdk && S.me.sdk[3]) drawNightjarEyes(S.me.sdk, sc, now, toX, toY);   // 쏙독새 밤 눈 (681장)   // 파랑새 (680장): 우듬지 위 하늘 층   // 하늘다람쥐 활강 (635장): 나뭇잎 위로 난다
  if (S.me && S.me.mkg && S.pos) { const m = S.me.mkg, grp = m[0] === "맹" ? 0 : 1, puff = Math.sin(Math.min(1, (1 - m[1]) * 1.3) * Math.PI); if (puff > 0.2) mkgFrogs().forEach(([fx, fy], i) => { if (i % 2 === grp) { ctx.save(); ctx.globalAlpha = Math.min(1, puff * 1.4); worldLabel(m[0], toX(fx), toY(fy) - sc * 0.9, sc, i % 2 ? "#cfe8ff" : "#ffe7a8", true); ctx.restore(); } }); }   // 맹꽁이 소리 (633장): 어둠 위에 보인다
  if (S.wx && S.wx.cmt && darkness > 0.45) drawComet(now, darkness);   // 살별 (578장)
  if (S.wx && S.wx.byeol && darkness > 0.5) drawMeteors(now, darkness);   // 별똥별 (279장)
  if (S.jy && S.jy.length) drawEveningSmoke(S.jy, toX, toY, sc, now, darkness);   // 저녁연기 (286장)
  if (S.wx && S.wx.ojak && darkness > 0.3) drawOjakgyo(now, darkness);   // 칠석 밤 은하수와 오작교 (183장)   // 반딧불이: 어둠 위에서 깜박인다
  // 5) 어둠 위에 보이는 것: 호랑이 눈, 이름, 말풍선
  for (const t of ti) {
    const d = dist(t[1], t[2], meX, meY);
    if (darkness > 0.4 && d < 40) {
      const a = clamp(1 - d / 40, 0.15, 1) * (0.6 + 0.4 * Math.sin(now / 300 + t[0]));
      const side = Math.cos(t[3]) < 0 ? -1 : 1;
      const ex = toX(t[1]) + side * sc * 1.2, ey = toY(t[2]) - sc * 1.25;
      ctx.fillStyle = `rgba(255,220,90,${a})`; ctx.shadowColor = "rgba(255,200,60,0.9)"; ctx.shadowBlur = 10;
      ctx.beginPath(); ctx.ellipse(ex, ey, sc * 0.1 + 1, sc * 0.07 + 1, 0, 0, TAU); ctx.ellipse(ex + side * sc * 0.22, ey + sc * 0.02, sc * 0.08 + 1, sc * 0.06 + 1, 0, 0, TAU); ctx.fill();
      ctx.shadowBlur = 0;
    }
  }
  const placed = [], bubbles = []; // 이름표가 겹치면 위로 비켜 쌓는다
  const placeLabel = (text, x, y) => {
    const w = String(text).length * 13 + 16, h = 22;
    for (let k = 0; k < 6; k++) {
      if (!placed.some((r) => Math.abs(r[0] - x) < (r[2] + w) / 2 && Math.abs(r[1] - y) < h)) break;
      y -= h;
    }
    placed.push([x, y, w]); return y;
  };
  for (const p of ps) {
    const isMe = p[0] === myId; const x = isMe ? meX : p[1], y = isMe ? meY : p[2];
    const visible = darkness < 0.6 || isMe || lightAt(x, y, ps) || dist(x, y, meX, meY) < 3;
    if (!visible) continue;
    const sx = toX(x), sy = toY(y) - headTop(sc);
    if (p[7] === "sleep" || (S.me && S.me.jkdZ && S.me.jkdZ.includes(p[0]))) drawZzz(sx - sc * 0.4, toY(y) - sc * 0.9, sc, now, p[0]);
    let ly = null;
    if (S.wx && S.wx.tag && S.wx.tag[0] === p[0]) { ctx.save(); ctx.font = `bold ${Math.max(11, Math.round(sc * 0.4))}px sans-serif`; ctx.textAlign = "center"; ctx.fillStyle = "#e0402a"; ctx.strokeStyle = "rgba(255,255,255,0.9)"; ctx.lineWidth = 3; const tx_ = S.wx.tag[2] > 0 ? `술래 ${Math.ceil(S.wx.tag[2])}` : "술래!"; ctx.strokeText(tx_, sx, sy - (isMe ? 10 : 34)); ctx.fillText(tx_, sx, sy - (isMe ? 10 : 34)); ctx.restore(); }   // 490장 술래 표시
    if (p[7] !== "sleep" && !isMe && (!/^낯선 /.test(p[5]) || p[4] & 2)) { const nk = S.wx && S.wx.nicks && S.wx.nicks[p[0]], lb = nk && !/^낯선 /.test(p[5]) ? `${nk} ${p[5]}` : p[5]; ly = placeLabel(lb, sx, sy - 8); worldLabel(lb, sx, ly, sc, p[4] & 2 ? "#ffb3a6" : nk ? "#ffe39a" : "#f6eedc"); }   // 485장 별명
    const bub = S.bubbles.get(p[0]);
    if (bub && bub.until > performance.now()) bubbles.push([bub.m, sx, ly != null ? ly - 14 : sy - (isMe ? 4 : 24)]);   // 말풍선은 이름표를 다 그린 뒤 위에
    if (isMe && S.me && S.me.act && S.me.act[0] !== "swing" && S.me.act[0] !== "geune" && S.me.act[0] !== "sleep") {
      const w = sc * 2.2, by = toY(y) + sc * 0.5;
      ctx.fillStyle = "rgba(34,24,16,0.8)"; ctx.beginPath(); rrect(ctx, sx - w / 2 - 2, by - 2, w + 4, 10, 5); ctx.fill();
      ctx.fillStyle = "#ffb347"; ctx.beginPath(); rrect(ctx, sx - w / 2, by, Math.max(6, w * clamp(S.me.act[1], 0, 1)), 6, 3); ctx.fill();
    }
  }
  for (const [m, bx, by] of bubbles) drawBubble(m, bx, by, sc);
  if (S.me && S.me.act && S.me.act[0] === "sleep") { ctx.fillStyle = "rgba(14,10,40,0.42)"; ctx.fillRect(0, 0, W, H); }
  drawFocusLabel(toX, toY, sc, now);
  // 6) 날씨, 화면 색
  drawWeather(dt);
  if (S.flash > 0) { ctx.fillStyle = `rgba(255,255,255,${S.flash})`; ctx.fillRect(0, 0, W, H); S.flash = Math.max(0, S.flash - dt * 0.6); }
  if (darkness > 0 && darkness < 1) { const d = THEME.duskTint; ctx.fillStyle = `rgba(${d[0]},${d[1]},${d[2]},${0.14 * Math.sin(darkness * Math.PI)})`; ctx.fillRect(0, 0, W, H); }
  drawPaper();
  drawVignette();
  drawDread(ti, meX, meY, darkness, now, dt);
  const ga = drawGuideArrow(toX, toY, sc, now);
  if (S.me && S.me.scoping) drawScopeView(meX, meY, toX, toY, ti);   // 망원경: 둥근 렌즈 테와 화면 밖 짐승
  // 화면 밖 모닥불 방향 (황사·눈보라엔 지남철이 있어야 보인다)
  const hasCompass = S.me && S.me.inv && S.me.inv["지남철"], lost = S.wx && S.wx.white && !hasCompass && !(S.me && S.me.nytDir);
  if (hasCompass) drawCompass(meX, meY, now);
  for (const f of S.fires) {
    if (!f[4] || lost) continue;
    const sx = toX(f[1]), sy = toY(f[2]);
    if (sx > 0 && sx < W && sy > 0 && sy < H) continue;
    const a = Math.atan2(sy - H / 2, sx - W / 2);
    const near = ga && Math.abs(Math.atan2(Math.sin(a - ga.a), Math.cos(a - ga.a))) < 0.35;
    if (near && ga.fire) continue;                         // 안내 화살표가 이미 이 불을 가리킨다
    const r = Math.min(W, H) / 2 - (near ? 110 : 34);      // 겹치면 안쪽으로 비켜 그린다
    const ax = W / 2 + Math.cos(a) * r, ay = H / 2 + Math.sin(a) * r;
    ctx.save(); ctx.translate(ax, ay); ctx.rotate(a);
    ctx.fillStyle = "#ffa64a"; ctx.strokeStyle = THEME.ink; ctx.lineWidth = 2.5; ctx.lineJoin = "round";
    ctx.beginPath(); ctx.moveTo(14, 0); ctx.lineTo(-7, -10); ctx.lineTo(-3, 0); ctx.lineTo(-7, 10); ctx.closePath(); ctx.fill(); ctx.stroke(); ctx.restore();
    worldLabel(`불 ${Math.round(dist(f[1], f[2], meX, meY))}m`, ax - Math.cos(a) * 30, ay - Math.sin(a) * 30, 22, "#ffd9a8");
  }
}

// 망원경: 화면 가장자리를 둥근 렌즈 테처럼 어둡게, 화면 밖 짐승은 테 안쪽에 쪽과 거리를 단다 (호랑이는 붉게)
function drawScopeView(mx, my, toX, toY, ti) {
  const R = Math.min(W, H) * 0.47;
  ctx.save();
  const vg = ctx.createRadialGradient(W / 2, H / 2, R * 0.82, W / 2, H / 2, R * 1.05);
  vg.addColorStop(0, "rgba(20,14,8,0)"); vg.addColorStop(1, "rgba(20,14,8,0.78)");
  ctx.fillStyle = vg; ctx.fillRect(0, 0, W, H);
  ctx.beginPath(); ctx.rect(0, 0, W, H); ctx.arc(W / 2, H / 2, R * 1.05, 0, TAU, true); ctx.fillStyle = "rgba(20,14,8,0.85)"; ctx.fill();
  ctx.strokeStyle = "#6b4a2c"; ctx.lineWidth = 6; ctx.beginPath(); ctx.arc(W / 2, H / 2, R * 1.05, 0, TAU); ctx.stroke();
  ctx.restore();
  const NM = { deer: "사슴", rabbit: "토끼", boar: "멧돼지", bear: "곰" };
  const marks = (S.animals || []).filter((a) => NM[a[1]]).map((a) => [a[2], a[3], NM[a[1]], a[1] === "bear" || a[1] === "boar" ? "#ffc8a0" : "#e8f4d8"]);
  for (const t of (ti || [])) marks.push([t[1], t[2], "호랑이", "#ff8a7a"]);
  for (const [x, y, nm, col] of marks) {
    const sx = toX(x), sy = toY(y);
    if (Math.hypot(sx - W / 2, sy - H / 2) < R * 0.9) continue;
    const a = Math.atan2(sy - H / 2, sx - W / 2), r = R * 0.9, ax = W / 2 + Math.cos(a) * r, ay = H / 2 + Math.sin(a) * r;
    ctx.save(); ctx.translate(ax, ay); ctx.rotate(a); ctx.fillStyle = col; ctx.strokeStyle = THEME.ink; ctx.lineWidth = 2;
    ctx.beginPath(); ctx.moveTo(10, 0); ctx.lineTo(-5, -7); ctx.lineTo(-5, 7); ctx.closePath(); ctx.fill(); ctx.stroke(); ctx.restore();
    worldLabel(`${nm} ${Math.round(dist(x, y, mx, my))}m`, ax - Math.cos(a) * 34, ay - Math.sin(a) * 22, 22, col);
  }
}
// 지남철: 화면 왼쪽 위(상태판 아래) 둥근 나무 판, 물에 뜬 바늘이 북을 가리키고 작은 집 표시가 집 쪽을 가리킨다
function drawCompass(mx, my, now) {
  const cx = 74, cy = 158, R = 34, g = ctx, h = homeStruct();
  g.save();
  g.fillStyle = "rgba(40,30,20,0.25)"; g.beginPath(); g.ellipse(cx + 3, cy + 5, R, R * 0.92, 0, 0, TAU); g.fill();
  g.fillStyle = "#b07a40"; g.strokeStyle = THEME.ink; g.lineWidth = 2.5; g.beginPath(); g.arc(cx, cy, R, 0, TAU); g.fill(); g.stroke();
  g.fillStyle = "#7fb3c8"; g.beginPath(); g.arc(cx, cy, R * 0.78, 0, TAU); g.fill(); g.lineWidth = 1.5; g.stroke();
  g.fillStyle = "rgba(255,255,255,0.35)"; g.beginPath(); g.ellipse(cx - R * 0.25, cy - R * 0.3, R * 0.3, R * 0.12, -0.5, 0, TAU); g.fill();
  g.font = "bold 12px sans-serif"; g.textAlign = "center"; g.textBaseline = "middle"; g.fillStyle = "#5a3a1a"; g.beginPath(); g.arc(cx, cy - R, 10, 0, TAU); g.fill(); g.lineWidth = 2; g.stroke(); g.fillStyle = "#fff4dc"; g.fillText("북", cx, cy - R + 1);
  const wob = Math.sin(now / 600) * 0.06;   // 물 위라 바늘이 살짝 흔들린다
  g.save(); g.translate(cx, cy); g.rotate(wob);
  g.fillStyle = "#c0392b"; g.beginPath(); g.moveTo(0, -R * 0.62); g.lineTo(4, 0); g.lineTo(-4, 0); g.closePath(); g.fill(); g.stroke();
  g.fillStyle = "#efe4cc"; g.beginPath(); g.moveTo(0, R * 0.62); g.lineTo(4, 0); g.lineTo(-4, 0); g.closePath(); g.fill(); g.stroke();
  g.restore();
  if (h) {
    const a = Math.atan2(h[3] - my, h[2] - mx), hx = cx + Math.cos(a) * (R + 12), hy = cy + Math.sin(a) * (R + 12);
    g.fillStyle = "#d9b66a"; g.beginPath(); g.moveTo(hx, hy - 9); g.lineTo(hx + 8, hy - 1); g.lineTo(hx + 6, hy + 7); g.lineTo(hx - 6, hy + 7); g.lineTo(hx - 8, hy - 1); g.closePath(); g.fill(); g.stroke();
    g.font = `11px ${THEME.font}`; g.fillStyle = "#fff4dc"; g.fillText(`${Math.round(dist(h[2], h[3], mx, my))}m`, cx, cy + R + 14);
  }
  g.textBaseline = "alphabetic"; g.restore();
}

// 호랑이가 노릴 때: 화면 가장자리가 붉게 뛰고 심장 소리가 빨라진다
let dreadK = 0, heartT = 0;
function drawDread(ti, mx, my, darkness, now, dt) {
  let want = 0;
  for (const t of ti) {
    const d = dist(t[1], t[2], mx, my);
    const st = t[4];
    if (st === "charge") want = Math.max(want, clamp(1 - d / 30, 0.5, 1));
    else if (st === "stalk" || st === "approach") want = Math.max(want, clamp(1 - d / 45, 0, 0.75));
  }
  if (S.me && S.me.safe && S.me.safe !== "group") want *= 0.35;
  dreadK += (want - dreadK) * Math.min(1, dt * 3);
  if (dreadK < 0.02) return;
  heartT -= dt;
  const bpm = 70 + dreadK * 90;
  if (heartT <= 0) { heartT = 60 / bpm; Snd.play("heart", 0.4 + dreadK * 0.6); }
  const beat = Math.pow(Math.max(0, Math.sin((1 - heartT / (60 / bpm)) * Math.PI)), 4);
  const a = dreadK * (0.35 + 0.25 * beat);
  const gr = ctx.createRadialGradient(W / 2, H / 2, Math.min(W, H) * 0.3, W / 2, H / 2, Math.max(W, H) * 0.72);
  gr.addColorStop(0, "rgba(120,0,0,0)"); gr.addColorStop(1, `rgba(140,10,0,${a})`);
  ctx.fillStyle = gr; ctx.fillRect(0, 0, W, H);
}

// 자는 사람 머리 위 z
function drawZzz(x, y, sc, now, id) {
  ctx.save(); ctx.textAlign = "center"; ctx.lineJoin = "round";
  for (let k = 0; k < 3; k++) {
    const t = ((now / 1400 + k / 3 + id * 0.13) % 1);
    ctx.globalAlpha = Math.sin(t * Math.PI);
    ctx.font = `${Math.round(sc * (0.4 + t * 0.35))}px ${THEME.fontBold}`;
    const zx = x + t * sc * 0.9 + Math.sin(t * 6) * sc * 0.1, zy = y - t * sc * 1.6;
    ctx.strokeStyle = THEME.ink; ctx.lineWidth = 3; ctx.strokeText("z", zx, zy);
    ctx.fillStyle = "#e9e4ff"; ctx.fillText("z", zx, zy);
  }
  ctx.restore();
}

// 화면 가장자리를 살짝 어둡게
let vignetteCv = null;
function drawVignette() {
  if (!vignetteCv || vignetteCv.width !== Math.ceil(W / 4)) {
    vignetteCv = document.createElement("canvas"); vignetteCv.width = Math.ceil(W / 4); vignetteCv.height = Math.ceil(H / 4);
    const g = vignetteCv.getContext("2d"), w = vignetteCv.width, h = vignetteCv.height;
    const gr = g.createRadialGradient(w / 2, h / 2, Math.min(w, h) * 0.35, w / 2, h / 2, Math.max(w, h) * 0.75);
    gr.addColorStop(0, "rgba(20,12,6,0)"); gr.addColorStop(1, "rgba(20,12,6,0.42)");
    g.fillStyle = gr; g.fillRect(0, 0, w, h);
  }
  ctx.drawImage(vignetteCv, 0, 0, W, H);
}

function lightAt(x, y, ps) {
  for (const f of S.fires) if (f[4] && dist(x, y, f[1], f[2]) < f[6] + 1) return true;
  for (const st of S.structs) if (st[1] === "봉화대" && ((st[5] || {})["타는"] || 0) > 0 && dist(x, y, st[2], st[3]) < 8) return true;
  for (const f of (S.wf || [])) if (dist(x, y, f[1], f[2]) < 7) return true;
  for (const st of S.structs) if ((st[1] === "횃대" || st[1] === "전등") && ((st[5] || {})["불"] || 0) > 0 && dist(x, y, st[2], st[3]) < ((S.balance || {})["torchpost.radius"] ?? 5) + 1) return true;
  for (const st of S.structs) if (st[1] === "연등" && ((st[5] || {})["기름"] || 0) > 0 && dist(x, y, st[2], st[3]) < ((S.balance || {})["deung.r"] ?? 4.5)) return true;   // 연등 (217장)
  for (const p of ps) if ((p[4] & 4 || p[4] & 8) && dist(x, y, p[1], p[2]) < 7) return true;
  for (const p of ps) if (((S.ff || [])[1] || []).includes(p[0]) && dist(x, y, p[1], p[2]) < ((S.balance || {})["fly.light"] ?? 4)) return true;   // 반딧불 주머니
  return false;
}

// 405장 신호탄: 처음엔 높이 솟았다가 타는 동안 천천히 내려온다 (fl = [x, y, 남은 초, 타는 초])
function pdY(pl, toY, sc) { return toY(pl[1]) - sc * Math.min(16, 1.5 + pl[2] * 0.35); }   // 418장 풍등: 천천히 오른다
function drawPungdeung(pl, toX, toY, sc, now) {
  const x = toX(pl[0]) + Math.sin(now / 900 + pl[0]) * sc * 0.3, y = pdY(pl, toY, sc), k = Math.max(0.35, 1 - Math.max(0, pl[2] - pl[3] + 8) / 8), fk = (0.9 + Math.sin(now / 110 + pl[1]) * 0.08) * k;
  ctx.save();
  const g = ctx.createRadialGradient(x, y, 0, x, y, sc * 2.6 * fk); g.addColorStop(0, "rgba(255,220,140,0.75)"); g.addColorStop(1, "rgba(255,160,60,0)");
  ctx.fillStyle = g; ctx.beginPath(); ctx.arc(x, y, sc * 2.6 * fk, 0, TAU); ctx.fill();
  ctx.fillStyle = `rgba(255,${200 + Math.floor(fk * 30)},140,0.95)`; ctx.strokeStyle = "#8a5a32"; ctx.lineWidth = Math.max(1, sc * 0.07);
  ctx.beginPath(); ctx.moveTo(x - sc * 0.45, y + sc * 0.55); ctx.quadraticCurveTo(x - sc * 0.75, y - sc * 0.4, x - sc * 0.4, y - sc * 0.85); ctx.quadraticCurveTo(x, y - sc * 1.05, x + sc * 0.4, y - sc * 0.85); ctx.quadraticCurveTo(x + sc * 0.75, y - sc * 0.4, x + sc * 0.45, y + sc * 0.55); ctx.closePath(); ctx.fill(); ctx.stroke();   // 한지 등
  ctx.strokeStyle = "rgba(138,90,50,0.6)"; ctx.lineWidth = Math.max(1, sc * 0.04); ctx.beginPath(); ctx.moveTo(x, y - sc * 1.0); ctx.lineTo(x, y + sc * 0.55); ctx.moveTo(x - sc * 0.62, y - sc * 0.2); ctx.quadraticCurveTo(x, y - sc * 0.05, x + sc * 0.62, y - sc * 0.2); ctx.stroke();   // 대나무 살
  ctx.fillStyle = "#fff6c8"; ctx.beginPath(); ctx.arc(x, y + sc * 0.45, sc * 0.14 * fk, 0, TAU); ctx.fill();   // 밀랍 불
  ctx.restore();
}
function flareY(fl, toY, sc) {
  const k = fl[3] > 0 ? Math.max(0, Math.min(1, fl[2] / fl[3])) : 0;
  return toY(fl[1]) - sc * (3.5 + 3.5 * k);
}
function drawHwmParty(st, hw, toX, toY, sc, now, top) {   // 437장 집들이: 집 앞 멍석 위 둥근 소반에 음식 그릇, 위로 떠오르는 음표와 웃음
  const x = toX(st[2]) - sc * 2.0, y = toY(st[3]) + sc * 2.6;
  ctx.save();
  if (top) {   // 음표·글은 맨 위에
    ctx.fillStyle = "#3a2418"; ctx.font = `${Math.round(sc * 0.6)}px sans-serif`; ctx.textAlign = "center";
    for (let k = 0; k < 3; k++) { const ph = (now / 1600 + k / 3) % 1; ctx.globalAlpha = 1 - ph; ctx.fillText(k % 2 ? "♪" : "♬", x + Math.sin(k * 2.1 + now / 500) * sc * 0.9, y - sc * 0.8 - ph * sc * 2.2); }
    ctx.globalAlpha = 1; ctx.fillStyle = "rgba(255,255,255,0.9)"; ctx.font = `bold ${Math.round(sc * 0.5)}px sans-serif`; ctx.fillText(`집들이 · 손님 ${hw[2]}명`, x, y + sc * 1.2);
    ctx.restore(); return;
  }
  ctx.fillStyle = "#c9a46a"; ctx.strokeStyle = "#7a5a32"; ctx.lineWidth = Math.max(1, sc * 0.06);
  ctx.beginPath(); ctx.ellipse(x, y, sc * 1.5, sc * 0.6, 0, 0, TAU); ctx.fill(); ctx.stroke();   // 멍석
  ctx.strokeStyle = "rgba(122,90,50,0.45)"; for (let i = -3; i <= 3; i++) { ctx.beginPath(); ctx.moveTo(x + i * sc * 0.4, y - sc * 0.55); ctx.lineTo(x + i * sc * 0.4, y + sc * 0.55); ctx.stroke(); }
  ctx.fillStyle = "#8b3a2a"; ctx.strokeStyle = "#3a2418"; ctx.beginPath(); ctx.ellipse(x, y - sc * 0.25, sc * 0.75, sc * 0.3, 0, 0, TAU); ctx.fill(); ctx.stroke();   // 소반
  ctx.fillRect(x - sc * 0.5, y - sc * 0.25, sc * 0.08, sc * 0.35); ctx.fillRect(x + sc * 0.42, y - sc * 0.25, sc * 0.08, sc * 0.35);
  for (const [dx, col] of [[-0.35, "#f3ead2"], [0, "#e05a3a"], [0.35, "#9bbf5a"]]) { ctx.fillStyle = "#e9e1cf"; ctx.beginPath(); ctx.ellipse(x + dx * sc, y - sc * 0.32, sc * 0.17, sc * 0.08, 0, 0, TAU); ctx.fill(); ctx.fillStyle = col; ctx.beginPath(); ctx.ellipse(x + dx * sc, y - sc * 0.36, sc * 0.12, sc * 0.06, 0, Math.PI, 0); ctx.fill(); }   // 그릇
  ctx.restore();
}
function drawOrgNotes(o, toX, toY, sc, now) {   // 460장 오르골: 품에 든 작은 상자에서 음표가 하늘하늘 피어오른다
  const me = S.me && o[0] === S.me.id && S.pos, px = me ? S.pos.x : o[1], py = me ? S.pos.y : o[2];
  const x = toX(px), y = toY(py) - sc * 1.9, g = ctx;
  g.save(); g.textAlign = "center"; g.textBaseline = "middle";
  for (let i = 0; i < 4; i++) {
    const t = ((now / 2600 + i / 4 + o[0] * 0.13) % 1), a = Math.sin(t * Math.PI);
    g.globalAlpha = 0.95 * a; g.strokeStyle = "rgba(255,255,255,0.85)"; g.lineWidth = Math.max(1.5, sc * 0.06); g.fillStyle = ["#c0392b", "#2e6fb0", "#3f8a3a", "#8e44ad"][i];
    g.font = `bold ${Math.round(sc * (0.55 + 0.2 * a))}px serif`;
    const nx = x + Math.sin(t * 6.3 + i) * sc * 0.6 + (i - 1.5) * sc * 0.25, ny = y - t * sc * 1.8;
    g.strokeText(i % 2 ? "♫" : "♪", nx, ny); g.fillText(i % 2 ? "♫" : "♪", nx, ny);
  }
  g.restore();
}
function drawWhirl(wh, toX, toY, sc, now) {   // 470장 회오리바람: 아래는 좁고 위로 넓어지는 흙먼지 깔때기, 빙빙 도는 줄무늬와 풀잎·흙 부스러기
  const g = ctx, x = toX(wh[0]), y = toY(wh[1]), Hh = sc * 5.5, t = now / 1000;
  g.fillStyle = "rgba(120,95,60,0.22)"; g.beginPath(); g.ellipse(x, y, sc * 1.8, sc * 0.55, 0, 0, TAU); g.fill();   // 바닥 흙먼지
  { const sw = Math.sin(t * 2.2 + 3) * sc * 0.35; g.fillStyle = "rgba(185,155,110,0.28)"; g.beginPath(); g.moveTo(x - sc * 0.35, y); g.quadraticCurveTo(x - sc * 0.6, y - Hh * 0.5, x - sc * 2.1 + sw, y - Hh); g.lineTo(x + sc * 2.1 + sw, y - Hh); g.quadraticCurveTo(x + sc * 0.6, y - Hh * 0.5, x + sc * 0.35, y); g.closePath(); g.fill(); }   // 흙먼지 깔때기 몸
  for (let i = 0; i < 14; i++) {   // 깔때기: 높이별 타원 고리
    const h = i / 13, r = sc * (0.35 + h * 1.8), cy = y - h * Hh, sway = Math.sin(t * 2.2 + h * 3) * sc * 0.35 * h;
    g.strokeStyle = `rgba(150,120,80,${0.8 - h * 0.4})`; g.lineWidth = Math.max(1.5, sc * (0.18 - h * 0.07));
    g.beginPath(); g.ellipse(x + sway, cy, r, r * 0.28, 0, Math.PI * (0.1 + ((t * 3 + i) % 2) * 0.05), Math.PI * (1.9 + ((t * 3 + i) % 2) * 0.05)); g.stroke();
  }
  g.strokeStyle = "rgba(110,85,55,0.7)"; g.lineWidth = Math.max(1.2, sc * 0.07);
  for (let k = 0; k < 4; k++) { g.beginPath(); for (let s = 0; s <= 20; s++) { const h = s / 20, ang = t * 6 + k * 1.57 + h * 9, r = sc * (0.3 + h * 1.7); const px = x + Math.cos(ang) * r + Math.sin(t * 2.2 + h * 3) * sc * 0.35 * h, py = y - h * Hh + Math.sin(ang) * r * 0.28; s ? g.lineTo(px, py) : g.moveTo(px, py); } g.stroke(); }   // 도는 줄무늬
  for (let k = 0; k < 8; k++) { const h = ((t * 0.35 + k / 8) % 1), ang = t * 7 + k * 2.3, r = sc * (0.4 + h * 1.9); const px = x + Math.cos(ang) * r, py = y - h * Hh + Math.sin(ang) * r * 0.28; g.fillStyle = k % 2 ? "#c9b26a" : "#7a5a36"; g.save(); g.translate(px, py); g.rotate(ang * 2); g.fillRect(-sc * 0.12, -sc * 0.03, sc * 0.24, sc * 0.06); g.restore(); }   // 풀잎·흙 부스러기
}
const _ballSpin = new Map();
function drawLostPouch(x, y, sc, now) {   // 552장 분실물: 풀숲의 작은 주머니, 반짝반짝
  const t = now / 1000, tw = 0.5 + 0.5 * Math.sin(t * 5);
  ctx.save();
  ctx.fillStyle = "rgba(40,30,20,0.2)"; ctx.beginPath(); ctx.ellipse(x, y + sc * 0.12, sc * 0.3, sc * 0.08, 0, 0, TAU); ctx.fill();
  inked(ctx, "#b0643a", Math.max(1, sc * 0.04), (c) => { c.moveTo(x - sc * 0.22, y + sc * 0.1); c.quadraticCurveTo(x - sc * 0.28, y - sc * 0.18, x - sc * 0.08, y - sc * 0.22); c.lineTo(x + sc * 0.08, y - sc * 0.22); c.quadraticCurveTo(x + sc * 0.28, y - sc * 0.18, x + sc * 0.22, y + sc * 0.1); c.closePath(); });
  ctx.strokeStyle = "#e8c860"; ctx.lineWidth = Math.max(1, sc * 0.04); ctx.beginPath(); ctx.moveTo(x - sc * 0.1, y - sc * 0.22); ctx.lineTo(x + sc * 0.1, y - sc * 0.22); ctx.stroke();
  const r = sc * (0.1 + 0.08 * tw); ctx.fillStyle = `rgba(255,245,180,${0.5 + 0.5 * tw})`;
  ctx.beginPath(); ctx.moveTo(x + sc * 0.25, y - sc * 0.4 - r); ctx.lineTo(x + sc * 0.25 + r * 0.3, y - sc * 0.4); ctx.lineTo(x + sc * 0.25, y - sc * 0.4 + r); ctx.lineTo(x + sc * 0.25 - r * 0.3, y - sc * 0.4); ctx.closePath(); ctx.fill();
  ctx.restore();
}

function drawGroundWord(w, u, toX, toY) {   // 600장 땅바닥 글씨: 나뭇가지로 긁은 삐뚤빼뚤한 한글, 옆에 놓인 가지
  const x = toX(w[0]), y = toY(w[1]); if (!onScreen(x, y, u * 3)) return;
  ctx.save(); ctx.translate(x, y); ctx.scale(1, 0.62); ctx.rotate(-0.06);
  ctx.font = `bold ${Math.round(u * 0.95)}px "Gaegu", "Nanum Pen Script", sans-serif`; ctx.textAlign = "center"; ctx.textBaseline = "middle";
  ctx.lineWidth = Math.max(1, u * 0.06); ctx.strokeStyle = "rgba(240,225,190,0.45)"; ctx.strokeText(w[2], u * 0.03, u * 0.04);
  ctx.fillStyle = "rgba(62,40,22,0.92)"; ctx.fillText(w[2], 0, 0);
  ctx.restore();
  ctx.save(); ctx.strokeStyle = "#8a5f36"; ctx.lineWidth = Math.max(1, u * 0.07); ctx.lineCap = "round"; ctx.beginPath(); ctx.moveTo(x + u * 0.9, y + u * 0.15); ctx.lineTo(x + u * 1.5, y - u * 0.05); ctx.stroke(); ctx.restore();
}
function drawGooseBody(x, y, u, f, now, k, wild) {   // 거위·개리 한 마리: 긴 목, 주황(개리는 검은) 부리, 흰(개리는 갈색) 몸
  const bob = Math.sin(now / 500 + k) * u * 0.04;
  ctx.save(); ctx.translate(x, y + bob); ctx.scale(f, 1);
  inked(ctx, wild ? "#a08a6a" : "#f7f5ef", lineW(u) * 0.3, (c) => c.ellipse(0, 0, u * 0.42, u * 0.25, -0.1, 0, TAU));
  inked(ctx, wild ? "#a08a6a" : "#f7f5ef", lineW(u) * 0.3, (c) => { c.moveTo(u * 0.25, -u * 0.08); c.quadraticCurveTo(u * 0.45, -u * 0.35, u * 0.36, -u * 0.62); c.lineTo(u * 0.48, -u * 0.62); c.quadraticCurveTo(u * 0.55, -u * 0.3, u * 0.38, u * 0.02); c.closePath(); });
  if (wild) { ctx.fillStyle = "#5a4630"; ctx.fillRect(u * 0.37, -u * 0.6, u * 0.1, u * 0.36); }
  ctx.fillStyle = wild ? "#2a2420" : "#f09a2a"; ctx.beginPath(); ctx.moveTo(u * 0.47, -u * 0.6); ctx.lineTo(u * 0.66, -u * 0.55); ctx.lineTo(u * 0.47, -u * 0.52); ctx.fill();
  if (!wild) { ctx.beginPath(); ctx.arc(u * 0.48, -u * 0.62, u * 0.05, 0, TAU); ctx.fill(); }
  ctx.fillStyle = "#111"; ctx.beginPath(); ctx.arc(u * 0.42, -u * 0.6, u * 0.025, 0, TAU); ctx.fill();
  ctx.restore();
}
function drawGooseNest(n, u, now, toX, toY) {   // 617장 개리 둥지: 갈대 둑 위 둥근 갈대 둥지에 큰 알, 곁에 목을 세운 개리 한 쌍
  const x = toX(n[0]), y = toY(n[1]), s = u * 1.5; if (!onScreen(x, y, s * 3)) return;
  ctx.save();
  inked(ctx, "#b89a5a", lineW(u) * 0.3, (c) => c.ellipse(x, y, s * 0.55, s * 0.25, 0, 0, TAU));
  ctx.strokeStyle = "#8a6e3a"; ctx.lineWidth = Math.max(1, u * 0.03); for (let k = 0; k < 10; k++) { const a = k / 10 * TAU; ctx.beginPath(); ctx.moveTo(x + Math.cos(a) * s * 0.3, y + Math.sin(a) * s * 0.12); ctx.lineTo(x + Math.cos(a + 0.5) * s * 0.55, y + Math.sin(a + 0.5) * s * 0.25); ctx.stroke(); }
  for (let k = 0; k < (n[2] ? 4 : 3); k++) { ctx.fillStyle = "#efe6cf"; ctx.beginPath(); ctx.ellipse(x + (k - 1.5) * s * 0.14, y - s * 0.03, s * 0.08, s * 0.1, 0, 0, TAU); ctx.fill(); }
  drawGooseBody(x - s * 0.9, y - s * 0.05, s, 1, now, 0, true);
  drawGooseBody(x + s * 0.85, y + s * 0.05, s, -1, now, 2, true);
  ctx.restore();
}
function drawSaltRock(s, u, toX, toY) {   // 614장 소금 바위: 납작한 너럭바위 위 하얀 소금 한 줌, 반짝이는 알갱이
  const x = toX(s[0]), y = toY(s[1]); if (!onScreen(x, y, u * 2)) return;
  ctx.save();
  inked(ctx, "#9a958b", lineW(u) * 0.3, (c) => c.ellipse(x, y, u * 0.9, u * 0.45, 0, 0, TAU));
  ctx.fillStyle = "#7d786f"; ctx.beginPath(); ctx.ellipse(x, y + u * 0.12, u * 0.9, u * 0.36, 0, 0, Math.PI); ctx.fill();
  inked(ctx, "#fbfbf7", lineW(u) * 0.2, (c) => { c.moveTo(x - u * 0.45, y); c.quadraticCurveTo(x, y - u * 0.5, x + u * 0.45, y); c.closePath(); });
  ctx.fillStyle = "#fff"; for (const [dx, dy] of [[-0.2, -0.12], [0.1, -0.2], [0.25, -0.05], [-0.05, -0.04]]) { ctx.fillRect(x + dx * u, y + dy * u, u * 0.06, u * 0.06); }
  ctx.restore();
}
function drawRapids(e, u, now, toX, toY) {   // 623장 은어 여울: 강 가운데로 자갈이 드러난 얕은 여울. 흰 물살이 돌을 타 넘고, 은어가 은빛으로 뛰어오른다
  const side = e[0] > riverX(e[1]) ? 1 : -1, x = toX(e[0]), y = toY(e[1]); if (!onScreen(x, y, u * 12)) return;
  ctx.save();
  const stones = [[-2.5, -1.2, 0.55], [-4.2, 0.3, 0.7], [-6.1, -0.6, 0.5], [-3.3, 1.6, 0.45], [-7.6, 0.9, 0.6], [-5.2, 2.2, 0.4], [-8.9, -1.0, 0.45]];
  for (let k = 0; k < stones.length; k++) {
    const [sx, sy, r] = stones[k], px = x + sx * side * u, py = y + sy * u;
    ctx.fillStyle = "rgba(255,255,255,0.55)"; ctx.beginPath(); ctx.ellipse(px, py + r * u * 0.5, r * u * 1.5, r * u * 0.45, 0, 0, TAU); ctx.fill();   // 돌 아래 흰 거품
    inked(ctx, k % 2 ? "#9a948a" : "#ada69a", lineW(u) * 0.3, (c) => c.ellipse(px, py, r * u, r * u * 0.6, 0.2, 0, TAU));
    ctx.fillStyle = "rgba(255,255,255,0.25)"; ctx.beginPath(); ctx.ellipse(px - r * u * 0.3, py - r * u * 0.2, r * u * 0.35, r * u * 0.15, -0.3, 0, TAU); ctx.fill();
  }
  ctx.strokeStyle = "rgba(255,255,255,0.8)"; ctx.lineWidth = Math.max(1.5, u * 0.07); ctx.lineCap = "round";
  for (let k = 0; k < 12; k++) {   // 흘러내리는 물살
    const f = ((now / 1400) + k / 12) % 1, sx = x - side * u * (1.8 + (k * 0.77 % 1) * 7.6), sy = y - u * 2.2 + f * u * 4.6;
    ctx.globalAlpha = Math.sin(f * Math.PI); ctx.beginPath(); ctx.moveTo(sx, sy); ctx.quadraticCurveTo(sx + u * 0.15, sy + u * 0.3, sx, sy + u * 0.6); ctx.stroke();
  }
  ctx.globalAlpha = 1;
  if (S.wx && S.wx.season === "여름") for (let k = 0; k < 2; k++) {   // 뛰어오르는 은어
    const per = 2600 + k * 900, f = ((now + k * 1300) % per) / per; if (f > 0.35) continue;
    const t = f / 0.35, fx = x - side * u * (3 + k * 2.5) + t * u * 1.2 * side, fy = y - u * 0.2 + k * u * 0.8 - Math.sin(t * Math.PI) * u * 1.1, a = Math.cos(t * Math.PI) * -0.8 * side;
    ctx.save(); ctx.translate(fx, fy); ctx.rotate(a); ctx.scale(side, 1);
    inked(ctx, "#d4e0e6", lineW(u) * 0.2, (c) => { c.moveTo(-u * 0.4, 0); c.quadraticCurveTo(0, -u * 0.17, u * 0.3, 0); c.lineTo(u * 0.45, -u * 0.14); c.lineTo(u * 0.43, u * 0.14); c.lineTo(u * 0.3, 0); c.quadraticCurveTo(0, u * 0.17, -u * 0.4, 0); c.closePath(); });
    ctx.fillStyle = "#f0c840"; ctx.beginPath(); ctx.ellipse(-u * 0.12, u * 0.03, u * 0.07, u * 0.03, 0, 0, TAU); ctx.fill();
    ctx.restore();
    if (t > 0.85) { ctx.strokeStyle = "rgba(255,255,255,0.8)"; ctx.lineWidth = Math.max(1, u * 0.05); ctx.beginPath(); ctx.ellipse(fx, fy + u * 0.1, u * 0.4, u * 0.12, 0, 0, TAU); ctx.stroke(); }
  }
  if (S.pos && e[2]) worldLabel(e[4] ? "여울 · 씨은어 있음" : "은어 여울", x, y - u * 2.4, u, "#f3ead8");
  ctx.restore();
}
function drawWaterParsley(m, u, now, toX, toY) {   // 620장 미나리꽝: 물가 얕은 물에 미나리 포기가 빽빽. 봄엔 연둣빛, 여름엔 진초록에 흰 꽃우산, 가을·겨울엔 물에 잠긴 밑동만
  const x = toX(m[0]), y = toY(m[1]); if (!onScreen(x, y, u * 6)) return;
  ctx.save();
  ctx.fillStyle = "rgba(90,130,120,0.35)"; ctx.beginPath(); ctx.ellipse(x, y + u * 0.3, u * 3.2, u * 1.3, 0, 0, TAU); ctx.fill();   // 얕은 물 그늘
  const cut = m[5], season = m[4], N = 26;
  for (let k = 0; k < N; k++) {
    const a = k * 2.399, r = Math.sqrt((k + 0.5) / N), px = x + Math.cos(a) * r * u * 2.8, py = y + Math.sin(a) * r * u * 1.1;
    const sway = Math.sin(now / 900 + k) * u * 0.06;
    if (!season) { ctx.fillStyle = "#6b7a52"; ctx.beginPath(); ctx.ellipse(px, py, u * 0.12, u * 0.05, 0, 0, TAU); ctx.fill(); continue; }
    const h = u * (cut && k % 3 ? 0.35 : 0.95 + (k % 4) * 0.15), leaf = season === 2 ? ["#8cc65a", "#78b84a"][k % 2] : ["#4f8a34", "#5c9a3c"][k % 2];
    ctx.strokeStyle = season === 2 ? "#9cc46a" : "#6f9a48"; ctx.lineWidth = Math.max(1, u * 0.05);
    for (const dx of [-0.12, 0, 0.12]) { ctx.beginPath(); ctx.moveTo(px + dx * u * 0.4, py); ctx.quadraticCurveTo(px + dx * u, py - h * 0.6, px + dx * u * 1.8 + sway, py - h); ctx.stroke(); }
    for (const dx of [-0.12, 0, 0.12]) { const lx = px + dx * u * 1.8 + sway, ly = py - h, q = u * 1.6; inked(ctx, leaf, lineW(u) * 0.18, (c) => { c.moveTo(lx - q * 0.13, ly); c.lineTo(lx - q * 0.05, ly - q * 0.12); c.lineTo(lx, ly - q * 0.05); c.lineTo(lx + q * 0.06, ly - q * 0.13); c.lineTo(lx + q * 0.14, ly); c.lineTo(lx, ly + q * 0.07); c.closePath(); }); }   // 톱니 잎
    if (season === 1 && !cut && k % 4 === 0) { ctx.fillStyle = "#f6f3e6"; for (let j = 0; j < 5; j++) { ctx.beginPath(); ctx.arc(px + sway + (j - 2) * u * 0.06, py - h - u * 0.2 - Math.abs(j - 2) * -u * 0.03, u * 0.04, 0, TAU); ctx.fill(); } }   // 꽃우산
  }
  ctx.strokeStyle = "rgba(220,240,245,0.55)"; ctx.lineWidth = Math.max(1, u * 0.04);
  for (let k = 0; k < 3; k++) { const f = ((now / 2400) + k / 3) % 1; ctx.beginPath(); ctx.ellipse(x - u * 2.2 + k * u * 1.8, y + u * 0.9, u * (0.2 + f * 0.6), u * (0.07 + f * 0.2), 0, 0, TAU); ctx.globalAlpha = 1 - f; ctx.stroke(); }   // 물결
  ctx.globalAlpha = 1;
  if (S.pos && m[2]) worldLabel(season ? "미나리꽝" : "미나리꽝 (봄에 다시)", x, y - u * 1.8, u, "#f3ead8");
  ctx.restore();
}
function drawIceValley(e, u, now, toX, toY) {   // 613장 얼음골: 너덜 들머리 돌 틈. 여름엔 서늘한 김이 아래로 흘러나오고 돌에 성에, 겨울엔 훈김이 위로 피어오른다
  const x = toX(e[0]), y = toY(e[1]); if (!onScreen(x, y, u * 6)) return;
  ctx.save();
  const rocks = [[-1.6, 0.2, 1.1, 0.7], [1.5, 0.1, 1.2, 0.8], [0, -0.7, 1.5, 0.9], [-0.7, 0.9, 0.7, 0.45], [0.9, 0.95, 0.8, 0.5]];
  for (const [rx, ry, rw, rh] of rocks) {
    inked(ctx, "#8d8a83", lineW(u) * 0.35, (c) => c.ellipse(x + rx * u, y + ry * u, rw * u, rh * u, 0, 0, TAU));
    ctx.fillStyle = "rgba(255,255,255,0.18)"; ctx.beginPath(); ctx.ellipse(x + rx * u - rw * u * 0.3, y + ry * u - rh * u * 0.35, rw * u * 0.4, rh * u * 0.25, -0.3, 0, TAU); ctx.fill();
    if (e[5] === 1) { ctx.strokeStyle = "rgba(240,250,255,1)"; ctx.lineWidth = Math.max(2, u * 0.09); ctx.beginPath(); ctx.ellipse(x + rx * u, y + ry * u, rw * u * 0.92, rh * u * 0.88, 0, Math.PI * 1.1, Math.PI * 1.9); ctx.stroke(); }   // 성에
  }
  ctx.fillStyle = "#2a2622"; ctx.beginPath(); ctx.ellipse(x, y + u * 0.15, u * 0.55, u * 0.3, 0, 0, TAU); ctx.fill();   // 돌 틈
  if (e[5]) {
    const cold = e[5] === 1;
    for (let k = 0; k < 6; k++) {
      const f = ((now / (cold ? 2600 : 2000)) + k / 6) % 1, sx = x + Math.sin(k * 2.1 + now / 900) * u * 0.5;
      const sy = cold ? y + u * 0.2 + f * u * 1.6 : y - f * u * 2.4, r = u * (0.25 + f * 0.6);
      ctx.fillStyle = cold ? `rgba(225,242,255,${0.75 * (1 - f)})` : `rgba(255,240,225,${0.4 * (1 - f)})`;
      ctx.beginPath(); ctx.ellipse(sx + (cold ? f * u * 1.2 : 0), sy, r * (cold ? 1.6 : 1), r * 0.6, 0, 0, TAU); ctx.fill();
    }
    if (cold) { ctx.fillStyle = "#e8f6ff"; for (const [ix, iy] of [[-0.3, 0.05], [0.25, 0.1], [0.05, 0.3]]) { ctx.beginPath(); ctx.moveTo(x + ix * u, y + iy * u); ctx.lineTo(x + ix * u + u * 0.06, y + iy * u + u * 0.22); ctx.lineTo(x + ix * u + u * 0.12, y + iy * u); ctx.fill(); } }   // 고드름 (여름에!)
  }
  ctx.restore();
}
function drawButterflies(cx, cy, n, R, u, now, toX, toY) {   // 611장 나비: 노랑·흰·호랑나비가 팔랑팔랑 맴돈다 (날개 접었다 폈다)
  const COLS = [["#f5d33b", "#b8901a"], ["#f8f6ee", "#9a978c"], ["#f2a93b", "#2b2620"]];
  for (let k = 0; k < n; k++) {
    const seed = (Math.floor(cx * 7 + cy * 13) + k * 31) % 97, sp = 0.00025 + (seed % 7) * 0.00004, a = now * sp * (k % 2 ? 1 : -1) + seed;
    const wx = cx + Math.cos(a) * R * (0.5 + 0.5 * Math.sin(a * 1.7)), wy = cy + Math.sin(a * 1.3) * R * 0.6;
    const x = toX(wx), y = toY(wy) - u * (1.1 + 0.3 * Math.sin(now / 300 + k)); if (!onScreen(x, y, u)) continue;
    const [fill, edge] = COLS[(seed + k) % 3], flap = 0.25 + 0.75 * Math.abs(Math.sin(now / 90 + k * 1.3)), s = u * 0.42;
    ctx.save(); ctx.translate(x, y); ctx.rotate(Math.sin(a * 2) * 0.4);
    for (const side of [-1, 1]) {
      ctx.save(); ctx.scale(side * flap, 1);
      inked(ctx, fill, lineW(u) * 0.18, (c) => { c.moveTo(0, 0); c.bezierCurveTo(s * 0.9, -s * 1.3, s * 1.6, -s * 0.5, s * 0.9, 0); c.bezierCurveTo(s * 1.3, s * 0.6, s * 0.5, s * 1.0, 0, s * 0.2); c.closePath(); });
      ctx.fillStyle = edge; ctx.beginPath(); ctx.arc(s * 0.8, -s * 0.55, s * 0.18, 0, TAU); ctx.fill();
      ctx.restore();
    }
    ctx.fillStyle = "#2b2620"; ctx.beginPath(); ctx.ellipse(0, s * 0.05, s * 0.09, s * 0.4, 0, 0, TAU); ctx.fill();
    ctx.strokeStyle = "#2b2620"; ctx.lineWidth = Math.max(1, u * 0.015); ctx.beginPath(); ctx.moveTo(0, -s * 0.3); ctx.lineTo(-s * 0.25, -s * 0.75); ctx.moveTo(0, -s * 0.3); ctx.lineTo(s * 0.25, -s * 0.75); ctx.stroke();
    ctx.restore();
  }
}
function drawDewSparkles(u, now, toX, toY) {   // 610장 이슬: 내 둘레 풀밭 풀잎 끝마다 맺힌 물방울이 반짝, 젖었으면 발치에 물방울이 떨어진다
  const d = S.me.dew, px = S.pos.x, py = S.pos.y, R = 22;
  ctx.save();
  for (let gx = Math.floor(px - R); gx <= px + R; gx += 1.3) for (let gy = Math.floor(py - R); gy <= py + R; gy += 1.3) {
    const h = Math.abs(Math.sin(gx * 12.9898 + gy * 78.233) * 43758.5453) % 1; if (h > 0.55) continue;
    const wx = gx + h * 1.1, wy = gy + ((h * 7.3) % 1) * 1.1; if (typeof cellAt === "function" && cellAt(wx, wy) !== 4) continue;
    const x = toX(wx), y = toY(wy); if (!onScreen(x, y, u)) continue;
    ctx.strokeStyle = "rgba(70,120,50,0.55)"; ctx.lineWidth = Math.max(1, u * 0.03); ctx.beginPath(); ctx.moveTo(x, y); ctx.quadraticCurveTo(x + u * 0.08, y - u * 0.2, x + u * 0.16, y - u * 0.32); ctx.stroke();
    const tw = 0.5 + 0.5 * Math.sin(now / 300 + h * 40), r = u * (0.07 + 0.045 * h);
    ctx.fillStyle = `rgba(215,240,255,${0.65 + 0.3 * tw})`; ctx.beginPath(); ctx.arc(x + u * 0.16, y - u * 0.3, r, 0, TAU); ctx.fill();
    if (tw > 0.93) { ctx.strokeStyle = "rgba(255,255,255,0.9)"; ctx.lineWidth = Math.max(1, u * 0.02); const s = u * 0.14; ctx.beginPath(); ctx.moveTo(x + u * 0.16 - s, y - u * 0.3); ctx.lineTo(x + u * 0.16 + s, y - u * 0.3); ctx.moveTo(x + u * 0.16, y - u * 0.3 - s); ctx.lineTo(x + u * 0.16, y - u * 0.3 + s); ctx.stroke(); }
  }
  if (d[3]) { const x = toX(px), y = toY(py); for (let k = 0; k < 3; k++) { const f = ((now / 700 + k / 3) % 1); ctx.fillStyle = `rgba(150,200,235,${0.8 * (1 - f)})`; ctx.beginPath(); ctx.ellipse(x + (k - 1) * u * 0.18, y - u * 0.25 + f * u * 0.3, u * 0.03, u * 0.05, 0, 0, TAU); ctx.fill(); } }
  ctx.restore();
}
function drawPineNutCones(t, i, u, now, toX, toY) {   // 609장 잣: 잣나무 우듬지에 달린 갈색 잣송이, 맨 가까운 나무엔 꼬리 북슬한 청설모가 송이를 노린다
  const x = toX(t[1]), y = toY(t[2]) - u * 2.6; if (!onScreen(x, y, u * 3)) return;
  ctx.save();
  for (let k = 0; k < Math.min(3, t[3]); k++) { const cx = x + (k - 1) * u * 0.45, cy = y + (k % 2) * u * 0.25; inked(ctx, "#7a5a32", lineW(u) * 0.3, (c) => c.ellipse(cx, cy, u * 0.17, u * 0.26, 0, 0, TAU)); ctx.strokeStyle = "#4a3418"; ctx.lineWidth = Math.max(1, u * 0.03); for (let r = -1; r <= 1; r++) { ctx.beginPath(); ctx.moveTo(cx - u * 0.15, cy + r * u * 0.09); ctx.lineTo(cx + u * 0.15, cy + r * u * 0.09 + u * 0.04); ctx.stroke(); } }
  if (i === 0) {   // 청설모: 잿빛 몸, 귀 끝 털, 북슬한 꼬리
    const sx = x + u * 0.95, sy = y - u * 0.35 + Math.sin(now / 400) * u * 0.05, f = -1, tw = Math.sin(now / 250) * 0.2;
    ctx.translate(sx, sy); ctx.scale(f, 1);
    inked(ctx, "#4b4540", lineW(u) * 0.3, (c) => { c.moveTo(-u * 0.1, u * 0.05); c.quadraticCurveTo(-u * 0.55, -u * (0.1 + tw), -u * 0.35, -u * 0.55); c.quadraticCurveTo(-u * 0.15, -u * 0.35, -u * 0.05, -u * 0.05); c.closePath(); });   // 꼬리
    inked(ctx, "#5a534c", lineW(u) * 0.3, (c) => c.ellipse(0, 0, u * 0.14, u * 0.2, 0.2, 0, TAU));
    ctx.fillStyle = "#e9e3d6"; ctx.beginPath(); ctx.ellipse(u * 0.05, u * 0.04, u * 0.06, u * 0.12, 0.2, 0, TAU); ctx.fill();
    inked(ctx, "#5a534c", lineW(u) * 0.3, (c) => c.arc(u * 0.08, -u * 0.22, u * 0.1, 0, TAU));
    ctx.fillStyle = "#2c2824"; for (const ex of [0.03, 0.13]) { ctx.beginPath(); ctx.moveTo(u * ex, -u * 0.3); ctx.lineTo(u * (ex + 0.02), -u * 0.42); ctx.lineTo(u * (ex + 0.05), -u * 0.3); ctx.fill(); }   // 귀 끝 털
    ctx.fillStyle = "#111"; ctx.beginPath(); ctx.arc(u * 0.13, -u * 0.23, u * 0.025, 0, TAU); ctx.fill();
  }
  ctx.restore();
}
function drawEelCrawl(e, u, now, toX, toY) {   // 626장 뱀장어: 젖은 풀밭을 S 자로 꿈틀꿈틀 기어간다. 몸이 비에 번들거린다
  const x = toX(e[0]), y = toY(e[1]); if (!onScreen(x, y, u * 4)) return;
  const L = u * 1.6, N = 14, pts = [];
  for (let i = 0; i <= N; i++) { const f = i / N; pts.push([x - L / 2 + f * L, y + Math.sin(f * 7 - now / 160) * u * 0.22 * (0.4 + f * 0.6)]); }
  ctx.save(); ctx.lineCap = "round"; ctx.lineJoin = "round";
  ctx.fillStyle = "rgba(0,0,0,0.18)"; ctx.beginPath(); ctx.ellipse(x, y + u * 0.18, L * 0.55, u * 0.12, 0, 0, TAU); ctx.fill();
  const line = (w, col) => { ctx.strokeStyle = col; ctx.lineWidth = w; ctx.beginPath(); pts.forEach(([px, py], i) => (i ? ctx.lineTo(px, py) : ctx.moveTo(px, py))); ctx.stroke(); };
  line(u * 0.3 + lineW(u) * 2, THEME.ink); line(u * 0.3, "#3d4a32"); line(u * 0.1, "#6a7a52");
  ctx.strokeStyle = "rgba(230,240,255,0.7)"; ctx.lineWidth = u * 0.04; ctx.beginPath(); pts.slice(3, 10).forEach(([px, py], i) => (i ? ctx.lineTo(px, py - u * 0.08) : ctx.moveTo(px, py - u * 0.08))); ctx.stroke();   // 번들
  const [hx, hy] = pts[N]; ctx.fillStyle = "#3d4a32"; ctx.strokeStyle = THEME.ink; ctx.lineWidth = lineW(u) * 0.6; ctx.beginPath(); ctx.ellipse(hx + u * 0.08, hy, u * 0.2, u * 0.15, 0, 0, TAU); ctx.fill(); ctx.stroke();
  ctx.fillStyle = "#e8e0a0"; ctx.beginPath(); ctx.arc(hx + u * 0.14, hy - u * 0.05, u * 0.045, 0, TAU); ctx.fill();
  if (e[2]) worldLabel("뱀장어!", x, y - u * 0.9, u, "#f3ead8");
  ctx.restore();
}
function drawRaccoonDog(n, u, now, toX, toY) {   // 608장 너구리: 눈가 검은 가면, 통통한 잿빛 몸, 짧은 다리로 뒤뚱뒤뚱. 죽은 척하면 벌렁 뒤집혀 혀를 빼문다 (기다리면 한쪽 눈을 슬쩍)
  const x = toX(n[0]), y = toY(n[1]); if (!onScreen(x, y, u * 3)) return;
  ctx.save(); ctx.translate(x, y);
  ctx.fillStyle = "rgba(0,0,0,0.2)"; ctx.beginPath(); ctx.ellipse(0, 0, u * 0.55, u * 0.15, 0, 0, TAU); ctx.fill();
  if (n[2] === 0) {
    const w = Math.sin(now / 140) * 0.12; ctx.rotate(w * 0.3);
    ctx.strokeStyle = "#2e2822"; ctx.lineWidth = Math.max(1, u * 0.1); ctx.lineCap = "round"; for (const lx of [-0.28, -0.12, 0.14, 0.3]) { ctx.beginPath(); ctx.moveTo(u * lx, -u * 0.25); ctx.lineTo(u * (lx + Math.sin(now / 140 + lx * 9) * 0.05), 0); ctx.stroke(); }
    inked(ctx, "#8a7c68", lineW(u) * 0.35, (c) => c.ellipse(0, -u * 0.4, u * 0.45, u * 0.26, 0, 0, TAU));
    inked(ctx, "#5a4f42", lineW(u) * 0.3, (c) => c.ellipse(-u * 0.5, -u * 0.42, u * 0.2, u * 0.1, 0.4, 0, TAU));   // 꼬리
    inked(ctx, "#a89a84", lineW(u) * 0.3, (c) => c.ellipse(u * 0.42, -u * 0.5, u * 0.22, u * 0.18, 0, 0, TAU));   // 머리
    ctx.fillStyle = "#2a241e"; ctx.beginPath(); ctx.ellipse(u * 0.46, -u * 0.5, u * 0.16, u * 0.07, 0, 0, TAU); ctx.fill();   // 눈가 가면
    ctx.fillStyle = "#f2ead8"; ctx.beginPath(); ctx.arc(u * 0.42, -u * 0.51, u * 0.03, 0, TAU); ctx.arc(u * 0.52, -u * 0.51, u * 0.03, 0, TAU); ctx.fill();
    ctx.fillStyle = "#1a1612"; ctx.beginPath(); ctx.arc(u * 0.63, -u * 0.46, u * 0.04, 0, TAU); ctx.fill();   // 코
    for (const ex of [0.32, 0.5]) { ctx.fillStyle = "#5a4f42"; ctx.beginPath(); ctx.moveTo(u * (ex - 0.06), -u * 0.64); ctx.lineTo(u * ex, -u * 0.76); ctx.lineTo(u * (ex + 0.06), -u * 0.64); ctx.fill(); }   // 귀
  } else {   // 죽은 척: 벌렁
    inked(ctx, "#cfc3ad", lineW(u) * 0.35, (c) => c.ellipse(0, -u * 0.22, u * 0.48, u * 0.24, 0, 0, TAU));   // 배
    ctx.strokeStyle = "#2e2822"; ctx.lineWidth = Math.max(1, u * 0.1); ctx.lineCap = "round"; const tw = Math.sin(now / 900) > 0.92 ? 0.05 : 0; for (const lx of [-0.3, -0.12, 0.12, 0.3]) { ctx.beginPath(); ctx.moveTo(u * lx, -u * 0.38); ctx.lineTo(u * (lx * 1.2), -u * (0.7 + tw)); ctx.stroke(); }   // 하늘로 쳐든 다리
    inked(ctx, "#5a4f42", lineW(u) * 0.3, (c) => c.ellipse(-u * 0.55, -u * 0.12, u * 0.2, u * 0.09, -0.2, 0, TAU));
    inked(ctx, "#a89a84", lineW(u) * 0.3, (c) => c.ellipse(u * 0.52, -u * 0.16, u * 0.2, u * 0.17, 0, 0, TAU));
    ctx.fillStyle = "#2a241e"; ctx.beginPath(); ctx.ellipse(u * 0.54, -u * 0.18, u * 0.15, u * 0.06, 0, 0, TAU); ctx.fill();
    ctx.strokeStyle = "#f2ead8"; ctx.lineWidth = Math.max(1, u * 0.03); for (const ex of [0.48, 0.6]) { ctx.beginPath(); ctx.moveTo(u * (ex - 0.03), -u * 0.2); ctx.lineTo(u * (ex + 0.03), -u * 0.16); ctx.moveTo(u * (ex + 0.03), -u * 0.2); ctx.lineTo(u * (ex - 0.03), -u * 0.16); ctx.stroke(); }   // X 눈
    if (n[3] > 0.6) { ctx.fillStyle = "#f2ead8"; ctx.beginPath(); ctx.arc(u * 0.6, -u * 0.18, u * 0.035, 0, TAU); ctx.fill(); ctx.fillStyle = "#111"; ctx.beginPath(); ctx.arc(u * 0.61, -u * 0.18, u * 0.018, 0, TAU); ctx.fill(); }   // 슬쩍 뜬 눈
    ctx.fillStyle = "#e07a86"; ctx.beginPath(); ctx.ellipse(u * 0.7, -u * 0.08, u * 0.05, u * 0.08, 0.4, 0, TAU); ctx.fill();   // 빼문 혀
  }
  ctx.restore();
}
function drawSongNotes(k, u, now, toX, toY) {   // 606장 꾀꼬리 소리: 들리는 쪽에서 음표가 팔랑팔랑 날아온다 (가까울수록 진하고 많다)
  const v = { "동": [1, 0], "남동": [0.7, 0.7], "남": [0, 1], "남서": [-0.7, 0.7], "서": [-1, 0], "북서": [-0.7, -0.7], "북": [0, -1], "북동": [0.7, -0.7] }[k[0]] || [0, -1];
  const n = 2 + k[1] * 2, a0 = 0.35 + k[1] * 0.25; ctx.save(); ctx.font = `bold ${Math.round(u * 0.9)}px serif`; ctx.textAlign = "center";
  for (let i = 0; i < n; i++) { const ph = ((now / 1600 + i / n) % 1), r = 7 - ph * 4.5, wx = S.pos.x + v[0] * r + Math.sin(now / 300 + i * 2) * 0.6, wy = S.pos.y + v[1] * r - 2.2 - ph * 1.2;
    ctx.globalAlpha = a0 * Math.sin(ph * Math.PI); ctx.fillStyle = i % 2 ? "#d9a51c" : "#7a5c12"; ctx.fillText(i % 3 === 1 ? "♫" : "♪", toX(wx), toY(wy)); }
  ctx.restore();
}
function drawOriole(k, u, now, toX, toY) {   // 606장 꾀꼬리: 잎 사이 샛노란 몸, 검은 눈띠·날개, 붉은 부리. 목청을 뽑을 때 고개를 젖힌다
  const x = toX(k[3]), y = toY(k[4]) - u * 2.4; if (!onScreen(x, y, u * 3)) return;
  const sing = Math.sin(now / 700) > 0.3, f = Math.sin(now / 5000) > 0 ? 1 : -1;
  ctx.save(); ctx.translate(x, y); ctx.scale(f, 1);
  ctx.strokeStyle = "#5e4329"; ctx.lineWidth = Math.max(1, u * 0.06); ctx.beginPath(); ctx.moveTo(-u * 0.6, u * 0.22); ctx.lineTo(u * 0.5, u * 0.18); ctx.stroke();   // 가지
  inked(ctx, "#f2c514", lineW(u) * 0.3, (c) => c.ellipse(0, 0, u * 0.26, u * 0.17, -0.2, 0, TAU));   // 몸
  ctx.fillStyle = "#1d1a14"; ctx.beginPath(); ctx.ellipse(-u * 0.05, -u * 0.02, u * 0.17, u * 0.08, -0.3, 0, TAU); ctx.fill();   // 검은 날개
  ctx.fillStyle = "#f2c514"; ctx.beginPath(); ctx.moveTo(-u * 0.22, u * 0.04); ctx.lineTo(-u * 0.45, u * 0.12); ctx.lineTo(-u * 0.24, u * 0.12); ctx.fill();   // 꽁지
  ctx.save(); ctx.translate(u * 0.22, -u * 0.12); ctx.rotate(sing ? -0.45 : 0);
  inked(ctx, "#f2c514", lineW(u) * 0.3, (c) => c.arc(0, 0, u * 0.12, 0, TAU));
  ctx.strokeStyle = "#1d1a14"; ctx.lineWidth = Math.max(1, u * 0.045); ctx.beginPath(); ctx.moveTo(-u * 0.1, -u * 0.02); ctx.lineTo(u * 0.08, -u * 0.01); ctx.stroke();   // 눈띠
  ctx.fillStyle = "#c8463a"; ctx.beginPath(); ctx.moveTo(u * 0.1, -u * 0.03); ctx.lineTo(u * 0.27, sing ? -u * 0.03 : 0); ctx.lineTo(u * 0.1, u * 0.03); ctx.fill();   // 부리
  ctx.restore(); ctx.restore();
}
function drawGoral(g, u, now, toX, toY) {   // 605장 산양: 벼랑 바위턱 위 잿빛 산양. 짧고 검은 뿔, 하얀 목, 가끔 고개를 돌려 내려다본다
  const x = toX(g[0]), y = toY(g[1]); if (!onScreen(x, y, u * 4)) return;
  ctx.save();
  for (const [ox, oy, rx, ry, col] of [[-0.9, 0.35, 0.7, 0.45, "#7d756a"], [0.8, 0.4, 0.75, 0.5, "#857d71"], [0, 0.05, 1.2, 0.42, "#9a9184"]]) blob(ctx, x + ox * u, y + oy * u, rx * u, ry * u, col, Math.max(1, lineW(u) * 0.45));   // 바위턱
  ctx.strokeStyle = "rgba(60,52,44,0.5)"; ctx.lineWidth = Math.max(1, u * 0.04); ctx.beginPath(); ctx.moveTo(x - u * 0.5, y + u * 0.05); ctx.lineTo(x - u * 0.2, y + u * 0.3); ctx.moveTo(x + u * 0.4, y - u * 0.05); ctx.lineTo(x + u * 0.6, y + u * 0.25); ctx.stroke();   // 금
  ctx.fillStyle = "rgba(0,0,0,0.18)"; ctx.beginPath(); ctx.ellipse(x, y - u * 0.15, u * 0.7, u * 0.12, 0, 0, TAU); ctx.fill();
  const look = Math.sin(now / 2300) > 0.4 ? 1 : 0, f = -1;
  ctx.translate(x, y - u * 0.2); ctx.scale(f, 1);
  ctx.strokeStyle = "#3a332b"; ctx.lineWidth = Math.max(1, u * 0.09); ctx.lineCap = "round";
  for (const lx of [-0.42, -0.25, 0.25, 0.4]) { ctx.beginPath(); ctx.moveTo(u * lx, -u * 0.55); ctx.lineTo(u * lx * 1.05, 0); ctx.stroke(); }   // 다리
  inked(ctx, "#6d655b", lineW(u) * 0.4, (c) => c.ellipse(0, -u * 0.75, u * 0.6, u * 0.32, 0, 0, TAU));   // 몸
  ctx.fillStyle = "#5a5249"; ctx.beginPath(); ctx.ellipse(-u * 0.05, -u * 0.95, u * 0.45, u * 0.1, 0, 0, TAU); ctx.fill();   // 등줄기 짙은 털
  ctx.save(); ctx.translate(u * 0.5, -u * 0.95); ctx.rotate(look ? 0.5 : -0.2);
  inked(ctx, "#6d655b", lineW(u) * 0.35, (c) => c.ellipse(u * 0.12, -u * 0.18, u * 0.17, u * 0.25, 0.4, 0, TAU));   // 목
  ctx.fillStyle = "#eeeae2"; ctx.beginPath(); ctx.ellipse(u * 0.18, -u * 0.05, u * 0.09, u * 0.14, 0.4, 0, TAU); ctx.fill();   // 하얀 멱
  inked(ctx, "#6d655b", lineW(u) * 0.35, (c) => c.ellipse(u * 0.3, -u * 0.42, u * 0.22, u * 0.13, 0.3, 0, TAU));   // 머리
  ctx.strokeStyle = "#1e1a16"; ctx.lineWidth = Math.max(1, u * 0.06); for (const hx of [0.18, 0.26]) { ctx.beginPath(); ctx.moveTo(u * hx, -u * 0.52); ctx.quadraticCurveTo(u * (hx - 0.05), -u * 0.72, u * (hx - 0.12), -u * 0.74); ctx.stroke(); }   // 짧은 뿔
  ctx.fillStyle = "#111"; ctx.beginPath(); ctx.arc(u * 0.36, -u * 0.46, u * 0.03, 0, TAU); ctx.fill();
  ctx.restore();
  ctx.fillStyle = "#4a433b"; ctx.beginPath(); ctx.ellipse(-u * 0.6, -u * 0.8, u * 0.08, u * 0.06, 0, 0, TAU); ctx.fill();   // 꼬리
  ctx.restore();
}
function drawHeronNest(i, wx, wy, u, now, toX, toY) {   // 604장 왜가리: 숲 우듬지 위 나뭇가지 둥지에 잿빛 왜가리. 몇은 긴 목을 접고 서 있고, 하나는 큰 날개로 강 쪽을 돈다
  const x = toX(wx), y = toY(wy) - u * 3.7; if (!onScreen(x, y, u * 6)) return;
  ctx.save();
  if (i === 6) {   // 나는 왜가리
    const t = now / 1000 * 0.35, fx = x + Math.cos(t) * u * 9, fy = y - u * 2 + Math.sin(t) * u * 4, dir = -Math.sin(t) >= 0 ? 1 : -1, fl = Math.sin(now / 260);
    ctx.translate(fx, fy); ctx.scale(dir, 1);
    ctx.fillStyle = "#7d8790"; for (const sg of [-1, 1]) { ctx.beginPath(); ctx.moveTo(-u * 0.35, 0); ctx.quadraticCurveTo(-u * 0.5, sg * u * (0.9 + fl * 0.3), -u * 0.1, sg * u * (1.3 + fl * 0.3)); ctx.quadraticCurveTo(u * 0.4, sg * u * (0.8 + fl * 0.3), u * 0.35, 0); ctx.fill(); }
    inked(ctx, "#a9b2ba", lineW(u) * 0.3, (c) => c.ellipse(0, 0, u * 0.55, u * 0.2, 0, 0, TAU));
    ctx.strokeStyle = "#a9b2ba"; ctx.lineWidth = u * 0.12; ctx.lineCap = "round"; ctx.beginPath(); ctx.moveTo(u * 0.45, -u * 0.05); ctx.quadraticCurveTo(u * 0.6, -u * 0.25, u * 0.8, -u * 0.1); ctx.stroke();   // S자로 접은 목
    ctx.fillStyle = "#d9a441"; ctx.beginPath(); ctx.moveTo(u * 0.85, -u * 0.13); ctx.lineTo(u * 1.25, -u * 0.08); ctx.lineTo(u * 0.85, -u * 0.04); ctx.fill();
    ctx.strokeStyle = "#5b5148"; ctx.lineWidth = u * 0.05; ctx.beginPath(); ctx.moveTo(-u * 0.5, 0); ctx.lineTo(-u * 1.1, u * 0.05); ctx.stroke();   // 뒤로 뻗은 다리
    ctx.restore(); return;
  }
  inked(ctx, "#7b5d3c", lineW(u) * 0.35, (c) => c.ellipse(x, y, u * 0.75, u * 0.28, 0, 0, TAU));   // 둥지
  ctx.strokeStyle = "#5e4329"; ctx.lineWidth = Math.max(1, u * 0.04); for (let k = 0; k < 7; k++) { const a = k * 0.9; ctx.beginPath(); ctx.moveTo(x + Math.cos(a) * u * 0.7, y + Math.sin(a) * u * 0.2); ctx.lineTo(x + Math.cos(a + 0.4) * u * 0.95, y + Math.sin(a + 0.4) * u * 0.32 - u * 0.05); ctx.stroke(); }
  if (i % 3 === 2) { ctx.restore(); return; }   // 빈 둥지(새끼만 꼼지락)
  const bob = Math.sin(now / 1300 + i * 2) * u * 0.05, f = i % 2 ? 1 : -1, s = u * 1.1;
  ctx.translate(x, y - u * 0.15 + bob); ctx.scale(f, 1);
  inked(ctx, "#a9b2ba", lineW(u) * 0.3, (c) => c.ellipse(0, -s * 0.35, s * 0.32, s * 0.4, -0.25, 0, TAU));   // 몸
  ctx.fillStyle = "#6f7880"; ctx.beginPath(); ctx.ellipse(-s * 0.08, -s * 0.3, s * 0.22, s * 0.32, -0.3, 0, TAU); ctx.fill();   // 날개
  ctx.strokeStyle = "#d8dde1"; ctx.lineWidth = s * 0.11; ctx.lineCap = "round"; ctx.beginPath(); ctx.moveTo(s * 0.1, -s * 0.7); ctx.quadraticCurveTo(s * 0.32, -s * 0.85, s * 0.18, -s * 1.05); ctx.stroke();   // 목
  ctx.fillStyle = "#eef0f2"; ctx.beginPath(); ctx.arc(s * 0.2, -s * 1.1, s * 0.11, 0, TAU); ctx.fill();
  ctx.strokeStyle = "#1f1f22"; ctx.lineWidth = s * 0.04; ctx.beginPath(); ctx.moveTo(s * 0.17, -s * 1.15); ctx.lineTo(-s * 0.15, -s * 1.12); ctx.stroke();   // 검은 댕기
  ctx.fillStyle = "#d9a441"; ctx.beginPath(); ctx.moveTo(s * 0.28, -s * 1.13); ctx.lineTo(s * 0.62, -s * 1.08); ctx.lineTo(s * 0.28, -s * 1.05); ctx.fill();   // 부리
  ctx.fillStyle = "#111"; ctx.beginPath(); ctx.arc(s * 0.22, -s * 1.12, s * 0.025, 0, TAU); ctx.fill();
  ctx.restore();
}
function drawBatSwarm(c, u, now, toX, toY) {   // 603장 박쥐: 해 질 녘 굴 어귀에서 까맣게 쏟아져 나와 너울너울 강 쪽으로 흩어지는 박쥐 떼
  const x = toX(c[0]), y = toY(c[1]) - u * 1.2; if (!onScreen(x, y, u * 40)) return;
  ctx.save();
  for (let i = 0; i < 46; i++) {
    const life = 7 + (i % 5), ph = ((now / 1000 + i * 0.37) % life) / life, a = -Math.PI / 2 + Math.sin(i * 2.1) * 1.3;
    const r = ph * u * (14 + (i % 7) * 3), wob = Math.sin(now / 260 + i * 1.7) * u * (0.4 + ph * 1.6);
    const bx = x + Math.cos(a) * r + Math.cos(a + Math.PI / 2) * wob, by = y + Math.sin(a) * r * 0.75 + Math.sin(a + Math.PI / 2) * wob;
    const s = u * (0.38 + ph * 0.22), fl = Math.sin(now / 55 + i * 3.1);
    ctx.globalAlpha = Math.min(1, (1 - ph) * 2.2);
    ctx.fillStyle = "#1e1a22"; ctx.beginPath(); ctx.ellipse(bx, by, s * 0.32, s * 0.42, 0, 0, TAU); ctx.fill();
    ctx.beginPath(); ctx.arc(bx - s * 0.13, by - s * 0.45, s * 0.1, 0, TAU); ctx.arc(bx + s * 0.13, by - s * 0.45, s * 0.1, 0, TAU); ctx.fill();   // 귀
    for (const sg of [-1, 1]) { ctx.beginPath(); ctx.moveTo(bx + sg * s * 0.25, by - s * 0.1); ctx.quadraticCurveTo(bx + sg * s * 1.0, by - s * (0.6 + fl * 0.6), bx + sg * s * 1.5, by - s * fl * 0.3);
      ctx.lineTo(bx + sg * s * 1.15, by + s * 0.15); ctx.lineTo(bx + sg * s * 0.85, by + s * 0.0); ctx.lineTo(bx + sg * s * 0.55, by + s * 0.25); ctx.closePath(); ctx.fill(); }   // 톱니 날개
  }
  ctx.globalAlpha = 1; ctx.restore();
}
function drawSpringPool(d, u, now, toX, toY) {   // 602장 도롱뇽: 돌로 둘린 맑은 샘물 웅덩이. 봄엔 돌 밑 투명한 알 주머니, 여름엔 꼬물대는 새끼 도롱뇽
  const x = toX(d[0]), y = toY(d[1]); if (!onScreen(x, y, u * 4)) return;
  ctx.save();
  inked(ctx, "#8fc7cf", lineW(u) * 0.45, (c) => c.ellipse(x, y, u * 1.9, u * 0.95, 0, 0, TAU));
  ctx.fillStyle = "rgba(60,120,110,0.35)"; ctx.beginPath(); ctx.ellipse(x + u * 0.2, y + u * 0.15, u * 1.3, u * 0.6, 0, 0, TAU); ctx.fill();
  ctx.fillStyle = "#b9b2a2"; for (let k = 0; k < 11; k++) { const a = k / 11 * TAU + 0.2; blob(ctx, x + Math.cos(a) * u * 2.0, y + Math.sin(a) * u * 1.02, u * (0.22 + (k % 3) * 0.06), u * (0.15 + (k % 2) * 0.04), k % 2 ? "#a8a090" : "#c2baa8", Math.max(1, u * 0.03)); }
  for (let i = 0; i < 3; i++) { const ph = ((now / 2600 + i / 3) % 1); ctx.strokeStyle = `rgba(240,250,255,${0.5 * (1 - ph)})`; ctx.lineWidth = Math.max(1, u * 0.03); ctx.beginPath(); ctx.ellipse(x - u * 0.9, y - u * 0.3, u * (0.1 + ph * 0.6), u * (0.05 + ph * 0.28), 0, 0, TAU); ctx.stroke(); }   // 샘 솟는 물결
  if (d[2] === 0 && d[3] > 0) {   // 봄: 알 주머니
    for (let i = 0; i < Math.min(6, d[3]); i++) { const ex = x + (i - (d[3] - 1) / 2) * u * 0.5, ey = y + u * 0.25 + (i % 2) * u * 0.2; ctx.save(); ctx.translate(ex, ey); ctx.rotate(0.4 + i * 0.5);
      ctx.fillStyle = "rgba(225,240,235,0.75)"; ctx.strokeStyle = "rgba(255,255,255,0.9)"; ctx.lineWidth = Math.max(1, u * 0.025); ctx.beginPath(); ctx.ellipse(0, 0, u * 0.32, u * 0.1, 0, 0, TAU); ctx.fill(); ctx.stroke();
      ctx.fillStyle = "#1b1b1b"; for (let k = 0; k < 5; k++) { ctx.beginPath(); ctx.arc((k - 2) * u * 0.12, 0, u * 0.03, 0, TAU); ctx.fill(); } ctx.restore(); }
  }
  if (d[2] === 1 && d[3] > 0) {   // 여름: 새끼 도롱뇽
    for (let i = 0; i < Math.min(8, d[3] * 2); i++) { const t = now / 1000 * (0.5 + (i % 3) * 0.15) + i * 1.7, sx = x + Math.cos(t) * u * (0.4 + (i % 4) * 0.25), sy = y + Math.sin(t * 1.3) * u * 0.4 + u * 0.1, a = t + Math.PI / 2;
      ctx.save(); ctx.translate(sx, sy); ctx.rotate(a); ctx.strokeStyle = "#5f5440"; ctx.lineWidth = Math.max(1, u * 0.07); ctx.lineCap = "round"; const w = Math.sin(now / 150 + i) * u * 0.06;
      ctx.beginPath(); ctx.moveTo(u * 0.18, 0); ctx.quadraticCurveTo(0, w, -u * 0.2, -w); ctx.stroke(); ctx.fillStyle = "#6b5f48"; ctx.beginPath(); ctx.ellipse(u * 0.17, 0, u * 0.07, u * 0.055, 0, 0, TAU); ctx.fill();
      ctx.strokeStyle = "rgba(230,120,120,0.8)"; ctx.lineWidth = Math.max(1, u * 0.02); for (const s of [-1, 1]) { ctx.beginPath(); ctx.moveTo(u * 0.14, s * u * 0.05); ctx.lineTo(u * 0.1, s * u * 0.12); ctx.stroke(); } ctx.restore(); }
  }
  ctx.restore();
}
function drawRockHoney(b, u, now, toX, toY) {   // 596장 석청: 벼랑 바위틈에 매달린 시커먼 벌집, 흘러내린 꿀 자국, 들락거리는 벌. 딴 철엔 빈 자리
  const x = toX(b[0]), y = toY(b[1] + 6.5); if (!onScreen(x, y, u * 4)) return;
  ctx.save();
  inked(ctx, "#6f6a64", lineW(u) * 0.4, (c) => { c.moveTo(x - u * 1.4, y + u * 0.2); c.lineTo(x - u * 1.0, y - u * 0.9); c.lineTo(x + u * 0.9, y - u * 1.0); c.lineTo(x + u * 1.3, y + u * 0.2); c.closePath(); });
  ctx.fillStyle = "#2b2622"; ctx.beginPath(); ctx.moveTo(x - u * 0.55, y - u * 0.75); ctx.lineTo(x + u * 0.5, y - u * 0.8); ctx.lineTo(x + u * 0.35, y - u * 0.55); ctx.lineTo(x - u * 0.45, y - u * 0.5); ctx.fill();
  if (b[2]) {
    inked(ctx, "#4a2510", lineW(u) * 0.35, (c) => { c.moveTo(x - u * 0.35, y - u * 0.62); c.lineTo(x + u * 0.3, y - u * 0.64); c.quadraticCurveTo(x + u * 0.35, y + u * 0.05, x, y + u * 0.15); c.quadraticCurveTo(x - u * 0.4, y + u * 0.05, x - u * 0.35, y - u * 0.62); });
    ctx.fillStyle = "rgba(214,138,43,0.85)"; ctx.beginPath(); ctx.ellipse(x + u * 0.12, y + u * 0.32 + Math.sin(now / 900) * u * 0.03, u * 0.05, u * 0.12, 0, 0, TAU); ctx.fill();
    ctx.fillStyle = "#1d1a16"; for (let k = 0; k < 7; k++) { const t = now / 600 + k * 1.3, bx = x + Math.cos(t) * u * (0.5 + (k % 3) * 0.2), by = y - u * 0.3 + Math.sin(t * 1.4) * u * 0.4; ctx.beginPath(); ctx.ellipse(bx, by, u * 0.05, u * 0.035, t, 0, TAU); ctx.fill(); }
  }
  ctx.restore();
}
function drawBirch(b, i, wx, wy, u, now, toX, toY) {   // 595장 자작나무: 가늘고 하얀 줄기에 검은 가로 무늬, 팔랑이는 껍질, 봄 연두·여름 초록·가을 노랑 잎, 겨울엔 빈 가지
  const x = toX(wx), y = toY(wy); if (!onScreen(x, y, u * 6)) return;
  const h = u * (4.2 + (i % 4) * 0.5), w = u * (0.36 + (i % 3) * 0.05), lean = ((i * 7) % 5 - 2) * u * 0.08, sea = b[2];
  ctx.save();
  ctx.fillStyle = "rgba(0,0,0,0.18)"; ctx.beginPath(); ctx.ellipse(x + u * 0.3, y + u * 0.05, u * 0.6, u * 0.18, 0, 0, TAU); ctx.fill();
  inked(ctx, "#f3f0e8", lineW(u) * 0.35, (c) => { c.moveTo(x - w / 2, y); c.lineTo(x - w / 2 + lean, y - h); c.lineTo(x + w / 2 + lean, y - h); c.lineTo(x + w / 2, y); c.closePath(); });
  ctx.fillStyle = "#2a2420"; for (let k = 0; k < 7; k++) { const t = ((k * 37 + i * 13) % 90) / 100 + 0.05, mx = x + lean * t, my = y - h * t, mw = w * (0.4 + ((k + i) % 3) * 0.2); ctx.fillRect(mx - mw / 2 + ((k % 2) ? w * 0.15 : -w * 0.15), my, mw, Math.max(1, u * 0.05)); }
  const flap = Math.sin(now / 400 + i) * u * 0.06; ctx.fillStyle = "#e9dcc6"; ctx.beginPath(); ctx.moveTo(x + w / 2 + lean * 0.4, y - h * 0.4); ctx.lineTo(x + w / 2 + lean * 0.4 + u * 0.22 + flap, y - h * 0.4 + u * 0.12); ctx.lineTo(x + w / 2 + lean * 0.4, y - h * 0.4 + u * 0.2); ctx.fill();
  ctx.strokeStyle = "#5a4a3e"; ctx.lineWidth = Math.max(1, u * 0.04);
  for (let k = 0; k < 4; k++) { const by = y - h * (0.62 + k * 0.1), s = (k % 2) ? 1 : -1; ctx.beginPath(); ctx.moveTo(x + lean * 0.8, by); ctx.lineTo(x + lean * 0.8 + s * u * (0.6 - k * 0.1), by - u * 0.4); ctx.stroke(); }
  if (sea !== 3) {
    const col = ["rgba(170,214,110,0.85)", "rgba(96,160,70,0.88)", "rgba(240,196,60,0.9)"][sea], sw = Math.sin(now / 900 + i * 0.7) * u * 0.08;
    ctx.fillStyle = col; for (let k = 0; k < 26; k++) { const rr = ((k * 53 + i * 17) % 100) / 100, aa = k * 2.399 + i, lx = x + lean + Math.cos(aa) * u * 1.0 * rr + sw, ly = y - h * 0.78 + Math.sin(aa) * u * 0.9 * rr; ctx.beginPath(); ctx.ellipse(lx, ly, u * 0.16, u * 0.11, aa, 0, TAU); ctx.fill(); }
  }
  ctx.restore();
}
function drawStork(g, x, y, s, lw, t, k, fly) {   // 황새 한 마리: 하얀 몸, 검은 날개깃, 붉은 다리, 검은 부리
  g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.4;
  if (fly) { const f = Math.sin(t * 4 + k) * 0.4; for (const sd of [-1, 1]) { g.fillStyle = "#fbfbf6"; g.beginPath(); g.moveTo(x, y); g.quadraticCurveTo(x + sd * s * 0.7, y - s * (0.6 + f), x + sd * s * 1.4, y - s * (0.2 + f)); g.lineTo(x + sd * s * 1.2, y - s * (0.05 + f * 0.5)); g.quadraticCurveTo(x + sd * s * 0.5, y + s * 0.05, x, y + s * 0.1); g.fill(); g.stroke(); g.fillStyle = "#1b1208"; g.beginPath(); g.moveTo(x + sd * s * 1.4, y - s * (0.2 + f)); g.lineTo(x + sd * s * 0.95, y - s * (0.35 + f * 0.8)); g.lineTo(x + sd * s * 1.05, y - s * (0.1 + f * 0.6)); g.fill(); } }
  g.fillStyle = "#fbfbf6"; g.beginPath(); g.ellipse(x, y - s * 0.35, s * 0.42, s * 0.25, -0.2, 0, TAU); g.fill(); g.stroke();   // 몸
  if (!fly) { g.fillStyle = "#1b1208"; g.beginPath(); g.ellipse(x + s * 0.22, y - s * 0.32, s * 0.25, s * 0.13, -0.3, 0, TAU); g.fill(); }   // 접은 검은 날개깃
  g.strokeStyle = "#fbfbf6"; g.lineWidth = s * 0.12; g.beginPath(); g.moveTo(x - s * 0.3, y - s * 0.45); g.quadraticCurveTo(x - s * 0.45, y - s * 0.8, x - s * 0.35, y - s * 1.0); g.stroke();
  g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.3; g.stroke();
  g.fillStyle = "#fbfbf6"; g.beginPath(); g.arc(x - s * 0.35, y - s * 1.02, s * 0.1, 0, TAU); g.fill(); g.stroke();
  const clap = !fly && k === 0 && Math.sin(t * 9) > 0 ? s * 0.06 : 0;
  g.strokeStyle = "#1b1208"; g.lineWidth = s * 0.05; g.beginPath(); g.moveTo(x - s * 0.42, y - s * 1.02); g.lineTo(x - s * 0.8, y - s * 0.98 - clap); g.moveTo(x - s * 0.42, y - s * 1.0); g.lineTo(x - s * 0.8, y - s * 0.96 + clap); g.stroke();   // 긴 부리 (딱딱)
  g.fillStyle = "#d8302a"; g.beginPath(); g.arc(x - s * 0.31, y - s * 1.0, s * 0.035, 0, TAU); g.fill();   // 붉은 눈가
  if (!fly) { g.strokeStyle = "#d8302a"; g.lineWidth = s * 0.05; g.beginPath(); g.moveTo(x - s * 0.05, y - s * 0.12); g.lineTo(x - s * 0.08, y + s * 0.05); g.moveTo(x + s * 0.08, y - s * 0.12); g.lineTo(x + s * 0.1, y + s * 0.05); g.stroke(); }
}
function drawStorkNest(e, u, now, toX, toY) {   // 674장 황새 둥지: 높은 구조물 꼭대기 나뭇가지 둥지, 철마다 짝·새끼
  const H = { "솟대": 4.2, "망루": 5.2, "전봇대": 5.6, "풍차": 5.4, "시계탑": 6.4, "등대": 7.0 }[e[5]] || 5;
  const cx = toX(e[0]), cy = toY(e[1]) - u * H; if (!onScreen(cx, cy, u * 5)) return;
  const g = ctx, lw = lineW(u), t = now / 1000, st = e[2], s = u * 1.6;
  g.save();
  g.fillStyle = "#8a6a44"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.5; g.beginPath(); g.ellipse(cx, cy, s * 1.1, s * 0.35, 0, 0, TAU); g.fill(); g.stroke();   // 둥지
  g.strokeStyle = "#5a4430"; g.lineWidth = s * 0.05; for (let k = 0; k < 12; k++) { const a = k / 12 * TAU; g.beginPath(); g.moveTo(cx + Math.cos(a) * s * 0.7, cy + Math.sin(a) * s * 0.22); g.lineTo(cx + Math.cos(a + 0.4) * s * 1.25, cy + Math.sin(a + 0.4) * s * 0.42); g.stroke(); }
  if (st === 2) for (let k = 0; k < 3; k++) { const x = cx - s * 0.1 + k * s * 0.3, y = cy - s * 0.42 - Math.abs(Math.sin(t * 2 + k)) * s * 0.12; g.fillStyle = "#e4e4da"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.3; g.beginPath(); g.arc(x, y, s * 0.17, 0, TAU); g.fill(); g.stroke(); g.fillStyle = "#1b1208"; g.beginPath(); g.moveTo(x - s * 0.1, y); g.lineTo(x - s * 0.3, y + s * 0.03); g.lineTo(x - s * 0.1, y + s * 0.05); g.fill(); }   // 솜털 새끼
  drawStork(g, cx + s * 0.6, cy - s * 0.05, s, lw, t, 0, false);
  if (st === 1) drawStork(g, cx - s * 0.55, cy - s * 0.05, s * 0.95, lw, t, 1, false);
  if (st === 3) drawStork(g, cx - s * 0.6 + Math.sin(t * 0.5) * s * 0.2, cy - s * 1.6 - Math.abs(Math.sin(t * 1.3)) * s * 0.4, s * 0.85, lw, t, 2, true);   // 날갯짓 익히는 새끼
  g.restore();
}
function drawGrassFight(e, u, now, toX, toY) {   // 673장 풀싸움: 엇걸린 두 꽃대, 끊어진 쪽 끝이 툭 떨어진다
  const x = toX(e[6]), y = toY(e[7]) - u * 1.6; if (!onScreen(x, y, u * 3)) return;
  const g = ctx, s = u * 2.0;
  g.save(); g.lineCap = "round";
  g.strokeStyle = "#5a8a34"; g.lineWidth = s * 0.07; g.beginPath(); g.moveTo(x - s, y + s * 0.3); g.quadraticCurveTo(x - s * 0.1, y - s * 0.3, x + s * 0.15, y); g.stroke();   // 내 꽃대
  g.strokeStyle = "#8a7a40"; g.beginPath(); g.moveTo(x + s, y + s * 0.3); g.quadraticCurveTo(x + s * 0.1, y - s * 0.3, x - s * 0.15, y); g.stroke();   // 이웃 꽃대
  const bx = e[8] ? x + s * 0.35 : x - s * 0.35; g.strokeStyle = e[8] ? "#8a7a40" : "#5a8a34"; g.beginPath(); g.moveTo(bx, y + s * 0.1); g.lineTo(bx + (e[8] ? 1 : -1) * s * 0.2, y + s * 0.6); g.stroke();   // 끊어진 끝
  g.restore();
  worldLabel(e[8] ? "이겼다!" : "뚝!", x, y - s * 0.8, u, e[8] ? "#ffe7a8" : "#cfe8ff");
}
function drawFoxKid(e, u, now, toX, toY) {   // 672장 술래 여우: 여우 귀 머리띠·꼬리를 단 아이. 묻는 동안엔 쪼그려 앉고, 살았다면 벌떡 일어나 쫓는다
  const x = toX(e[0]), y = toY(e[1]); if (!onScreen(x, y, u * 4)) return;
  const g = ctx, lw = lineW(u), t = now / 1000, st = e[2], crouch = st === 0 || st === 1, s = u * 2.1;
  g.save();
  if (crouch) { g.translate(x, y); g.scale(1, 0.72); g.translate(-x, -y); }
  drawTailKid(g, x, y, s, lw, "#d8742a", false, st === 2 ? t : 0, 9);
  const hy = y - s * 1.08;
  g.fillStyle = "#d8742a"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.4;
  for (const sd of [-1, 1]) { g.beginPath(); g.moveTo(x + sd * s * 0.08, hy - s * 0.15); g.lineTo(x + sd * s * 0.22, hy - s * 0.45); g.lineTo(x + sd * s * 0.26, hy - s * 0.1); g.closePath(); g.fill(); g.stroke(); }   // 여우 귀
  g.fillStyle = "#d8742a"; g.beginPath(); g.moveTo(x + s * 0.2, y - s * 0.35); g.quadraticCurveTo(x + s * 0.75, y - s * 0.55 + Math.sin(t * 4) * s * 0.05, x + s * 0.7, y - s * 0.15); g.quadraticCurveTo(x + s * 0.45, y - s * 0.2, x + s * 0.2, y - s * 0.25); g.fill(); g.stroke();   // 꼬리
  g.fillStyle = "#fff"; g.beginPath(); g.arc(x + s * 0.7, y - s * 0.17, s * 0.07, 0, TAU); g.fill();
  g.restore();
  const lab = st === 1 ? `죽었다! ${e[3].toFixed(1)}` : st === 2 ? `살았다!! ${e[3].toFixed(1)}` : st === 3 ? (e[4] ? "따돌렸다!" : "잡혔다!") : "뭐하니?";
  worldLabel(lab, x, y - s * 1.9, u, st === 1 ? "#cfe8ff" : st === 2 ? "#ffd0c0" : "#fff4d6");
}
function drawKalopanax(g, x, y, u, now) {   // 712장 엄나무: 곧은 잿빛 줄기에 굵은 원뿔 가시, 가지 끝마다 손바닥 같은 큰 잎 (겨울엔 맨 가지)
  if (!onScreen(x, y, u * 6)) return;
  const lw = lineW(u), ss = (S.wx && S.wx.season) || "", t = now / 1000;
  g.save(); g.lineCap = "round";
  g.fillStyle = "rgba(0,0,0,0.22)"; g.beginPath(); g.ellipse(x, y + u * 0.1, u * 1.6, u * 0.5, 0, 0, TAU); g.fill();
  g.fillStyle = "#8a8070"; g.strokeStyle = "#3a342a"; g.lineWidth = lw; g.beginPath(); g.moveTo(x - u * 0.26, y); g.lineTo(x - u * 0.14, y - u * 3.6); g.lineTo(x + u * 0.14, y - u * 3.6); g.lineTo(x + u * 0.26, y); g.closePath(); g.fill(); g.stroke();
  g.fillStyle = "#4a4236"; for (let i = 0; i < 14; i++) { const h = 0.3 + i * 0.24, s = i % 2 ? 1 : -1, w = 0.26 - h * 0.03, px = x + s * u * w, py = y - u * h; g.beginPath(); g.moveTo(px, py - u * 0.07); g.lineTo(px, py + u * 0.07); g.lineTo(px + s * u * 0.2, py + u * 0.02); g.closePath(); g.fill(); }   // 가시
  const br = [[-1.6, -4.2], [1.5, -4.4], [-0.4, -5.0], [0.7, -5.1], [-1.9, -3.6], [1.9, -3.7], [-1.0, -4.7], [1.1, -4.0], [0.1, -4.4]];
  g.strokeStyle = "#6a6050"; g.lineWidth = u * 0.12; for (const [bx, by] of br) { g.beginPath(); g.moveTo(x, y - u * 3.4); g.quadraticCurveTo(x + bx * u * 0.4, y + by * u * 0.85, x + bx * u, y + by * u); g.stroke(); }
  if (ss !== "겨울") { const col = ss === "가을" ? ["#d8a030", "#8a5a1a"] : ["#4a8a3a", "#24541c"];
    for (const [bx, by] of br) { const cx = x + bx * u, cy = y + by * u, sw = Math.sin(t * 0.9 + bx) * 0.08;
      g.fillStyle = col[0]; g.strokeStyle = col[1]; g.lineWidth = lw * 0.6; g.beginPath();
      for (let k = 0; k < 7; k++) { const a = -Math.PI / 2 + (k - 3) * 0.62 + sw, r = u * (k === 3 ? 1.0 : 0.85 - Math.abs(k - 3) * 0.08); g.moveTo(cx, cy); g.ellipse(cx + Math.cos(a) * r * 0.52, cy + Math.sin(a) * r * 0.52, r * 0.52, r * 0.24, a, Math.PI, Math.PI * 3); }
      g.fill(); g.stroke(); g.fillStyle = "rgba(255,255,255,0.12)"; g.beginPath(); g.ellipse(cx - u * 0.1, cy - u * 0.35, u * 0.3, u * 0.12, -0.3, 0, TAU); g.fill(); } }
  g.restore();
}
function drawNakhwaLine(g, l, u, now, toX, toY) {   // 711장 낙화놀이: 강가 말뚝 둘 사이 긴 줄에 매단 한지 주머니, 불 붙으면 숯불꽃이 꽃잎처럼 물로 떨어지고 물빛에 비친다
  const [wx, wy, n, frac, , side] = l, x0 = toX(wx + side * 0.5), y0 = toY(wy), x1 = toX(wx - side * 7), y1 = toY(wy), t = now / 1000, lit = frac > 0;
  if (!onScreen((x0 + x1) / 2, y0, u * 8)) return;
  const lw = lineW(u), hgt = u * 2.6, ox = -side * u * 0.0;
  g.save(); g.lineCap = "round";
  for (const [px, py] of [[x0, y0], [x1, y1]]) { g.strokeStyle = "#4a3624"; g.lineWidth = u * 0.14; g.beginPath(); g.moveTo(px, py + u * 0.2); g.lineTo(px, py - hgt); g.stroke(); }
  g.strokeStyle = "#8a7050"; g.lineWidth = lw * 0.9; g.beginPath(); g.moveTo(x0, y0 - hgt); g.quadraticCurveTo((x0 + x1) / 2, y0 - hgt + u * 1.2, x1, y1 - hgt); g.stroke();
  for (let i = 0; i < n; i++) { const f = (i + 1) / (n + 1), px = x0 + (x1 - x0) * f, py = y0 - hgt + u * 0.6 * 4 * f * (1 - f), bob = Math.sin(t * 1.5 + i) * u * 0.04;
    g.strokeStyle = "#7a6040"; g.lineWidth = lw * 0.4; g.beginPath(); g.moveTo(px, py); g.lineTo(px + bob, py + u * 0.35); g.stroke();
    if (lit) { const fl = 0.7 + 0.3 * Math.sin(t * 13 + i * 2.1); g.fillStyle = `rgba(255,${150 + Math.round(60 * fl)},60,0.95)`; g.beginPath(); g.ellipse(px + bob, py + u * 0.5, u * 0.17, u * 0.28, 0, 0, TAU); g.fill();
      const gl = g.createRadialGradient(px, py + u * 0.5, 0, px, py + u * 0.5, u * 0.9); gl.addColorStop(0, "rgba(255,180,80,0.45)"); gl.addColorStop(1, "rgba(255,140,40,0)"); g.fillStyle = gl; g.beginPath(); g.arc(px, py + u * 0.5, u * 0.9, 0, TAU); g.fill();
      for (let k = 0; k < 7; k++) { const ph = (t * 0.9 + k / 7 + i * 0.37) % 1, sx = px + Math.sin(k * 2.3 + i) * u * 0.35 * ph, sy = py + u * 0.6 + ph * (hgt - u * 0.4);
        g.fillStyle = `rgba(255,${200 - Math.round(80 * ph)},${90 - Math.round(60 * ph)},${(1 - ph * 0.8).toFixed(2)})`; g.beginPath(); g.arc(sx, sy, u * (0.09 - ph * 0.04), 0, TAU); g.fill(); }
      g.fillStyle = `rgba(255,170,70,${(0.25 + 0.15 * Math.sin(t * 7 + i)).toFixed(2)})`; g.beginPath(); g.ellipse(px, y0 + u * 0.15, u * 0.45, u * 0.1, 0, 0, TAU); g.fill(); }   // 물빛
    else { g.fillStyle = "#efe6d0"; g.strokeStyle = "#8a7a5a"; g.lineWidth = lw * 0.4; g.beginPath(); g.ellipse(px + bob, py + u * 0.5, u * 0.15, u * 0.26, 0, 0, TAU); g.fill(); g.stroke(); } }
  g.restore();
}
function drawChopiBush(g, x, y, u, ripe, now) {   // 710장 초피나무: 가시 돋은 가는 가지, 깃꼴 잔잎, 늦여름·가을엔 붉은 열매 송이 (ripe 2 = 가득, 1 = 딴 뒤)
  if (!onScreen(x, y, u * 4)) return;
  const lw = lineW(u), t = now / 1000, ss = (S.wx && S.wx.season) || "";
  g.save(); g.lineCap = "round";
  g.fillStyle = "rgba(0,0,0,0.2)"; g.beginPath(); g.ellipse(x, y + u * 0.08, u * 1.3, u * 0.4, 0, 0, TAU); g.fill();
  const st = [[-1.1, -1.7, -0.4], [-0.9, -2.0, -0.3], [-0.3, -2.5, -0.1], [0.4, -2.4, 0.15], [1.0, -1.9, 0.35], [1.2, -1.5, 0.45], [0.0, -1.6, 0], [-0.5, -1.3, -0.2]];
  for (const [ex, ey, b] of st) { const sw = Math.sin(t * 0.8 + ex) * u * 0.04;
    g.strokeStyle = "#5a4630"; g.lineWidth = u * 0.07; g.beginPath(); g.moveTo(x + ex * u * 0.15, y); g.quadraticCurveTo(x + ex * u * 0.5, y + ey * u * 0.5, x + ex * u + sw, y + ey * u); g.stroke();
    g.strokeStyle = "#3a2a1a"; g.lineWidth = u * 0.03; for (let k = 1; k <= 4; k++) { const f = k / 5, px = x + ex * u * f + sw * f, py = y + ey * u * f; g.beginPath(); g.moveTo(px, py); g.lineTo(px + u * 0.12 * (k % 2 ? 1 : -1), py - u * 0.05); g.stroke(); }   // 가시
    if (ss !== "겨울") { g.fillStyle = ss === "가을" ? "#b89a32" : "#4a8a34"; g.strokeStyle = ss === "가을" ? "#6a5a1a" : "#2a5a20"; g.lineWidth = lw * 0.3; for (let k = 0; k < 6; k++) { const f = 0.35 + k * 0.12, px = x + ex * u * f + sw, py = y + ey * u * f; for (const s of [-1, 1]) { g.beginPath(); g.ellipse(px + s * u * 0.2, py - u * 0.02, u * 0.2, u * 0.09, s * 0.4 + b, 0, TAU); g.fill(); g.stroke(); } } }
    if (ripe) { const n = ripe === 2 ? 9 : 2; for (let k = 0; k < n; k++) { const a = k * 0.9, fx = x + ex * u + Math.cos(a) * u * 0.16, fy = y + ey * u + u * 0.12 + Math.sin(a) * u * 0.1;
        g.fillStyle = "#c83a24"; g.strokeStyle = "#5a1408"; g.lineWidth = lw * 0.35; g.beginPath(); g.arc(fx, fy, u * 0.1, 0, TAU); g.fill(); g.stroke(); if (k % 2) { g.fillStyle = "#140c0a"; g.beginPath(); g.arc(fx + u * 0.03, fy - u * 0.02, u * 0.035, 0, TAU); g.fill(); } } } }
  g.restore();
}
function drawJisinMark(g, x, y, u, now, f) {   // 709장 지신밟기: 마당에 쿵쿵 밟은 발자국 고리와 흙먼지, 다 밟으면 대문에 짚 금줄 같은 복 표시
  if (!onScreen(x, y, u * 4)) return;
  const t = now / 1000, cy = y + u * 2.4, n = Math.max(1, Math.round(12 * f));
  g.save();
  for (let i = 0; i < n; i++) { const a = i / 12 * TAU + 0.3, fx = x + Math.cos(a) * u * 1.6, fy = cy + Math.sin(a) * u * 0.6; g.fillStyle = "rgba(70,46,22,0.62)"; g.beginPath(); g.ellipse(fx, fy, u * 0.2, u * 0.11, a + 1.57, 0, TAU); g.fill(); }
  if (f < 1) { for (let i = 0; i < 4; i++) { const k = (t * 1.3 + i * 0.25) % 1; g.fillStyle = `rgba(200,170,120,${(0.75 * (1 - k)).toFixed(2)})`; g.beginPath(); g.arc(x + Math.cos(t * 2 + i * 1.6) * u * 1.2, cy - k * u * 0.9, u * (0.3 + k * 0.4), 0, TAU); g.fill(); } }
  else { g.strokeStyle = "#c8a050"; g.lineWidth = lineW(u) * 1.2; g.beginPath(); g.moveTo(x - u * 1.1, y - u * 0.2); g.quadraticCurveTo(x, y + u * 0.15, x + u * 1.1, y - u * 0.2); g.stroke();
    g.fillStyle = "#d82a2a"; for (const dx of [-0.6, 0, 0.6]) { g.beginPath(); g.arc(x + dx * u, y - u * 0.02 + Math.abs(dx) * -0.15 * u + u * 0.12, u * 0.09, 0, TAU); g.fill(); } }   // 복 받은 집
  g.restore();
}
function drawGoyomTree(g, x, y, u, fruit, now) {   // 708장 고욤나무: 작달막한 감나무 꼴, 가을엔 잎 지고 까만 고욤이 다닥다닥 (fruit 2 = 가득, 1 = 주운 뒤 조금)
  if (!onScreen(x, y, u * 5)) return;
  const lw = lineW(u), ss = (S.wx && S.wx.season) || "";
  g.save(); g.lineCap = "round";
  g.fillStyle = "rgba(0,0,0,0.22)"; g.beginPath(); g.ellipse(x, y + u * 0.1, u * 1.6, u * 0.5, 0, 0, TAU); g.fill();
  g.strokeStyle = "#3a2a1c"; g.lineWidth = lw * 1.1; g.fillStyle = "#5a4230"; g.beginPath(); g.moveTo(x - u * 0.22, y); g.quadraticCurveTo(x - u * 0.12, y - u * 1.4, x - u * 0.05, y - u * 2.2); g.lineTo(x + u * 0.1, y - u * 2.2); g.quadraticCurveTo(x + u * 0.12, y - u * 1.3, x + u * 0.24, y); g.closePath(); g.fill(); g.stroke();
  const br = [[-1.3, -3.0], [1.2, -3.2], [-0.5, -3.7], [0.6, -3.9], [-1.6, -2.4], [1.5, -2.5], [-0.9, -3.5], [0.1, -4.1], [1.6, -3.0], [-1.8, -2.9]];
  g.strokeStyle = "#4a3624"; for (const [bx, by] of br) { g.lineWidth = u * 0.12; g.beginPath(); g.moveTo(x, y - u * 2.1); g.quadraticCurveTo(x + bx * u * 0.4, y + by * u * 0.8, x + bx * u, y + by * u); g.stroke();
    g.lineWidth = u * 0.05; for (const s of [-1, 1]) { g.beginPath(); g.moveTo(x + bx * u * 0.75, y + by * u * 0.92); g.lineTo(x + bx * u * 0.75 + s * u * 0.35, y + by * u * 0.92 - u * 0.4); g.stroke(); } }
  const bare = ss === "가을" || ss === "겨울";
  if (!bare) { g.fillStyle = "#4a8a3a"; g.strokeStyle = "#2a5a24"; g.lineWidth = lw * 0.8; g.beginPath(); for (const [bx, by] of br) g.ellipse(x + bx * u, y + by * u, u * 0.75, u * 0.55, 0, 0, TAU); g.fill(); g.stroke(); }
  else { g.fillStyle = "#c86a2a"; for (let i = 0; i < 9; i++) { const [bx, by] = br[i]; g.beginPath(); g.ellipse(x + bx * u * 0.9, y + by * u * 0.95 + u * 0.1, u * 0.14, u * 0.07, i, 0, TAU); g.fill(); } }   // 남은 단풍잎
  if (fruit) { const n = fruit === 2 ? 34 : 8; for (let i = 0; i < n; i++) { const [bx, by] = br[i % br.length], ox = (hash(i, 708) - 0.5) * 1.1, oy = (hash(i, 709) - 0.5) * 0.8, fx = x + (bx * 0.85 + ox) * u, fy = y + (by + oy) * u;
      g.fillStyle = "#2a1a2e"; g.strokeStyle = "#120a14"; g.lineWidth = lw * 0.4; g.beginPath(); g.arc(fx, fy, u * 0.16, 0, TAU); g.fill(); g.stroke(); g.fillStyle = "rgba(255,255,255,0.35)"; g.beginPath(); g.arc(fx - u * 0.04, fy - u * 0.04, u * 0.04, 0, TAU); g.fill(); } }
  g.restore();
}
function drawGraftTree(g, x, y, u, st, now) {   // 708장 집 곁 고욤나무: 1 어린 고욤나무, 3 접붙여 칡껍질 감은 묘목, 4 감 열린 어린 감나무
  const lw = lineW(u), h = st === 1 ? 1.0 : st === 3 ? 1.5 : 2.4;
  g.save(); g.lineCap = "round";
  g.fillStyle = "rgba(0,0,0,0.2)"; g.beginPath(); g.ellipse(x, y + u * 0.05, u * 0.6, u * 0.2, 0, 0, TAU); g.fill();
  g.fillStyle = "#6a5030"; g.beginPath(); g.ellipse(x, y, u * 0.45, u * 0.15, 0, 0, TAU); g.fill();   // 돋운 흙
  g.strokeStyle = "#5a4028"; g.lineWidth = u * (st === 4 ? 0.16 : 0.08); g.beginPath(); g.moveTo(x, y); g.lineTo(x, y - h * u); g.stroke();
  if (st >= 3) { g.strokeStyle = "#a88a5a"; g.lineWidth = u * 0.07; for (let i = 0; i < 3; i++) { g.beginPath(); g.moveTo(x - u * 0.1, y - u * (0.45 + i * 0.08)); g.lineTo(x + u * 0.1, y - u * (0.5 + i * 0.08)); g.stroke(); } }   // 접붙인 자리 칡껍질
  const ss = (S.wx && S.wx.season) || "", leaf = ss !== "겨울";
  if (leaf) { g.fillStyle = ss === "가을" ? "#c8782a" : "#5a9a3a"; g.strokeStyle = "#2a4a1c"; g.lineWidth = lw * 0.6; const n = st === 1 ? 3 : st === 3 ? 4 : 7;
    for (let i = 0; i < n; i++) { const a = -1.2 + i / Math.max(1, n - 1) * 2.4, lx = x + Math.sin(a) * u * (st === 4 ? 0.8 : 0.35), ly = y - h * u * (0.7 + 0.3 * Math.cos(a)); g.beginPath(); g.ellipse(lx, ly, u * 0.22, u * 0.12, a, 0, TAU); g.fill(); g.stroke(); } }
  if (st === 4) { g.fillStyle = "#f08a20"; g.strokeStyle = "#8a4a10"; g.lineWidth = lw * 0.6; for (const [dx, dy] of [[-0.5, -1.7], [0.45, -1.9], [0.1, -2.3], [-0.2, -2.0], [0.6, -1.5]]) { g.beginPath(); g.arc(x + dx * u, y + dy * u, u * 0.16, 0, TAU); g.fill(); g.stroke(); } }
  g.restore();
}
function drawLiftStone(g, x, y, u, pow, done) {   // 707장 들돌: 손때 묻어 반들반들한 둥근 화강암, 둘레 흙은 발길에 다져짐
  if (!onScreen(x, y, u * 3)) return;
  const lw = lineW(u);
  g.save();
  g.fillStyle = "rgba(120,96,60,0.35)"; g.beginPath(); g.ellipse(x, y + u * 0.15, u * 1.5, u * 0.55, 0, 0, TAU); g.fill();
  for (let i = 0; i < 9; i++) { const a = i * 0.7 + 0.3; g.fillStyle = "rgba(90,70,40,0.35)"; g.beginPath(); g.ellipse(x + Math.cos(a) * u * 1.15, y + u * 0.15 + Math.sin(a) * u * 0.4, u * 0.13, u * 0.07, a, 0, TAU); g.fill(); }   // 발자국
  g.fillStyle = "rgba(0,0,0,0.25)"; g.beginPath(); g.ellipse(x, y + u * 0.08, u * 0.62, u * 0.2, 0, 0, TAU); g.fill();
  const gr = g.createRadialGradient(x - u * 0.2, y - u * 0.6, u * 0.05, x, y - u * 0.35, u * 0.7);
  gr.addColorStop(0, "#d8d4cc"); gr.addColorStop(0.6, "#a8a49a"); gr.addColorStop(1, "#77736a");
  g.fillStyle = gr; g.strokeStyle = "#3a3832"; g.lineWidth = lw; g.beginPath(); g.ellipse(x, y - u * 0.35, u * 0.62, u * 0.48, 0, 0, TAU); g.fill(); g.stroke();
  g.fillStyle = "rgba(255,255,255,0.55)"; g.beginPath(); g.ellipse(x - u * 0.22, y - u * 0.6, u * 0.16, u * 0.08, -0.4, 0, TAU); g.fill();   // 손때 윤기
  g.fillStyle = "rgba(60,56,50,0.5)"; for (const [dx, dy] of [[0.2, -0.2], [-0.1, -0.15], [0.32, -0.45], [-0.35, -0.3], [0.05, -0.05]]) { g.beginPath(); g.arc(x + dx * u, y + dy * u, u * 0.03, 0, TAU); g.fill(); }   // 화강암 알갱이
  if (done) { g.strokeStyle = "#c8a040"; g.lineWidth = lw * 1.2; g.beginPath(); g.moveTo(x - u * 0.62, y - u * 0.35); g.quadraticCurveTo(x, y - u * 0.15, x + u * 0.62, y - u * 0.35); g.stroke(); }   // 든 사람 새끼줄
  g.restore();
}
function drawGamFlower(g, x, y, r, a) {
  g.save(); g.translate(x, y); g.rotate(a); g.fillStyle = "#f6eaa8"; g.strokeStyle = "#a8903a"; g.lineWidth = Math.max(0.6, r * 0.12); g.beginPath();
  for (let i = 0; i < 4; i++) { const b = i * Math.PI / 2; g.moveTo(0, 0); g.quadraticCurveTo(Math.cos(b - 0.55) * r * 1.1, Math.sin(b - 0.55) * r * 1.1, Math.cos(b) * r, Math.sin(b) * r); g.quadraticCurveTo(Math.cos(b + 0.55) * r * 1.1, Math.sin(b + 0.55) * r * 1.1, 0, 0); }
  g.fill(); g.stroke(); g.fillStyle = "#86a83a"; g.beginPath(); g.arc(0, 0, r * 0.28, 0, TAU); g.fill(); g.restore();
}
function drawFallenGamFlowers(g, x, y, u, id, n) {   // 706장 감꽃: 감나무 밑동 둘레에 밤새 떨어진 연노란 별 꽃
  if (!onScreen(x, y, u * 4)) return;
  for (let i = 0; i < n; i++) { const h1 = hash(id * 7 + i, 41), h2 = hash(id * 7 + i, 43), a = h1 * TAU, r = (0.9 + h2 * 2.1) * u;
    drawGamFlower(g, x + Math.cos(a) * r, y + Math.sin(a) * r * 0.5 + u * 0.2, u * 0.26, h2 * 3); }
}
function drawGamNecklace(g, x, y, u, now) {   // 감꽃 목걸이: 가슴께에 걸린 꽃 고리
  const cy = y - u * 0.95;
  g.save(); g.strokeStyle = "#8a6a3a"; g.lineWidth = Math.max(0.6, u * 0.03); g.beginPath(); g.ellipse(x, cy, u * 0.36, u * 0.26, 0, 0.1, Math.PI - 0.1); g.stroke();
  for (let i = 0; i < 7; i++) { const a = 0.25 + i / 6 * (Math.PI - 0.5); drawGamFlower(g, x + Math.cos(a) * u * 0.36, cy + Math.sin(a) * u * 0.26, u * 0.14, i); }
  g.restore();
}
function drawCockscombPatch(g, x, y, u, now, st, n) {   // 705장 맨드라미: 굵은 붉은 줄기, 닭 볏처럼 주름진 벨벳 꽃송이 (st 1 = 아직 잎만)
  if (!onScreen(x, y, u * 4)) return;
  const lw = lineW(u), t = now / 1000;
  g.save(); g.lineCap = "round";
  for (let i = 0; i < n; i++) { const a = i * 2.39, r = (0.15 + (i % 4) * 0.22) * u, bx = x + Math.cos(a) * r * 1.3, by = y + Math.sin(a) * r * 0.5, h = u * (0.7 + (i % 3) * 0.22), sw = Math.sin(t * 0.9 + i) * u * 0.03;
    g.strokeStyle = "#8a2a3a"; g.lineWidth = u * 0.07; g.beginPath(); g.moveTo(bx, by); g.lineTo(bx + sw, by - h); g.stroke();
    g.fillStyle = "#5a8a3a"; for (const s of [-1, 1]) { g.beginPath(); g.ellipse(bx + s * u * 0.14, by - h * 0.4, u * 0.16, u * 0.06, s * 0.5, 0, TAU); g.fill(); }
    if (st === 2) { const fx = bx + sw, fy = by - h; g.fillStyle = i % 3 ? "#d8203a" : "#c8183a"; g.strokeStyle = "#6a0a1a"; g.lineWidth = lw * 0.3; g.beginPath(); g.moveTo(fx - u * 0.22, fy + u * 0.05);
      for (let k = 0; k <= 6; k++) { const xx = fx - u * 0.22 + k * u * 0.073; g.quadraticCurveTo(xx - u * 0.03, fy - u * (0.18 + (k % 2) * 0.08), xx, fy - u * 0.1); }
      g.quadraticCurveTo(fx + u * 0.05, fy + u * 0.12, fx - u * 0.22, fy + u * 0.05); g.fill(); g.stroke(); } }
  g.restore();
}
function drawAsterPatch(wx, wy, st, picked, u, now, toX, toY) {   // 704장 쑥부쟁이: 가는 줄기 무리, 가을엔 노란 속 연보라 들국화, 봄엔 낮은 어린 순
  const x = toX(wx), y = toY(wy); if (!onScreen(x, y, u * 4)) return;
  u *= 1.5;
  const g = ctx, lw = lineW(u), t = now / 1000;
  g.save(); g.lineCap = "round";
  const n = st === 1 ? 9 : 14;
  for (let i = 0; i < n; i++) { const a = i * 2.39, r = (0.2 + (i % 5) * 0.22) * u, bx = x + Math.cos(a) * r * 1.4, by = y + Math.sin(a) * r * 0.5, h = st === 1 ? u * 0.3 : u * (0.9 + (i % 3) * 0.25), sw = Math.sin(t * 1.1 + i) * u * 0.06;
    g.strokeStyle = "#4e7a32"; g.lineWidth = u * 0.04; g.beginPath(); g.moveTo(bx, by); g.quadraticCurveTo(bx + sw * 0.5, by - h * 0.5, bx + sw, by - h); g.stroke();
    g.fillStyle = "#5e8a3a"; g.beginPath(); g.ellipse(bx + u * 0.08, by - h * 0.4, u * 0.12, u * 0.035, -0.5, 0, TAU); g.fill();
    if (st === 2 && !(picked && i % 3 === 0)) { const fx = bx + sw, fy = by - h;
      for (let k = 0; k < 12; k++) { const b = k / 12 * TAU; g.strokeStyle = k % 2 ? "#a898d8" : "#bcaee6"; g.lineWidth = u * 0.045; g.beginPath(); g.moveTo(fx, fy); g.lineTo(fx + Math.cos(b) * u * 0.17, fy + Math.sin(b) * u * 0.12); g.stroke(); }
      g.fillStyle = "#f0c830"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.2; g.beginPath(); g.arc(fx, fy, u * 0.06, 0, TAU); g.fill(); g.stroke(); } }
  g.restore();
}
function drawDove(g, x, y, u, lw, dir, t, ph) {   // 703장 멧비둘기 한 마리: 잿빛 몸, 비늘 같은 갈색 날개 무늬, 목옆 푸른 줄무늬, 고개 까딱
  const bob = Math.max(0, Math.sin(t * 3 + ph)) * u * 0.12;
  g.fillStyle = "#a89888"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.35; g.beginPath(); g.ellipse(x, y - u * 0.3, u * 0.42, u * 0.24, dir * -0.15, 0, TAU); g.fill(); g.stroke();
  g.fillStyle = "#8a6a50"; for (let k = 0; k < 5; k++) { g.beginPath(); g.ellipse(x - dir * u * (0.15 - k * 0.07), y - u * (0.36 - (k % 2) * 0.05), u * 0.07, u * 0.045, 0, 0, TAU); g.fill(); }   // 비늘 날개
  g.fillStyle = "#6a6a6a"; g.beginPath(); g.moveTo(x - dir * u * 0.38, y - u * 0.35); g.lineTo(x - dir * u * 0.7, y - u * 0.3); g.lineTo(x - dir * u * 0.38, y - u * 0.22); g.fill();   // 꽁지
  const hx = x + dir * u * 0.38, hy = y - u * 0.5 + bob;
  g.fillStyle = "#b8a898"; g.beginPath(); g.arc(hx, hy, u * 0.15, 0, TAU); g.fill(); g.stroke();
  g.fillStyle = "#3a5a7a"; g.fillRect(hx - dir * u * 0.12 - u * 0.04, hy + u * 0.08, u * 0.1, u * 0.05);   // 목 줄무늬
  g.fillStyle = "#3a2a20"; g.beginPath(); g.moveTo(hx + dir * u * 0.13, hy); g.lineTo(hx + dir * u * 0.24, hy + u * 0.03); g.lineTo(hx + dir * u * 0.13, hy + u * 0.05); g.fill();
  g.fillStyle = "#c04a2a"; g.beginPath(); g.arc(hx + dir * u * 0.05, hy - u * 0.03, u * 0.03, 0, TAU); g.fill();
  g.strokeStyle = "#c06a5a"; g.lineWidth = u * 0.035; for (const dx of [-0.08, 0.08]) { g.beginPath(); g.moveTo(x + dx * u, y - u * 0.1); g.lineTo(x + dx * u, y); g.stroke(); }
}
function drawTurtleDoves(wx, wy, alone, u, now, toX, toY) {   // 703장 한 쌍이 나란히 (혼자면 한 마리가 고개 숙이고 운다)
  const x = toX(wx), y = toY(wy); if (!onScreen(x, y, u * 3)) return;
  u *= 1.6;
  const g = ctx, lw = lineW(u), t = now / 1000;
  g.save(); g.lineCap = "round";
  g.fillStyle = "#e8d090"; for (let k = 0; k < 7; k++) { g.beginPath(); g.arc(x + Math.cos(k * 2.3) * u * 0.6, y + Math.sin(k * 1.7) * u * 0.15, u * 0.04, 0, TAU); g.fill(); }   // 낟알
  drawDove(g, x - u * 0.6, y, u, lw, 1, t, 0);
  if (!alone) drawDove(g, x + u * 0.65, y + u * 0.1, u, lw, -1, t, 1.7);
  else { g.fillStyle = "rgba(90,90,110,0.7)"; g.font = `${Math.round(u * 0.35)}px sans-serif`; g.fillText("구우…", x - u * 0.2, y - u * 1.0 - Math.sin(t) * u * 0.1); }
  g.restore();
}
function drawDoveNest(wx, wy, u, now, toX, toY) {   // 703장 집 곁 나뭇가지 둥지 (엉성하게 얹은 가지 위 한 쌍)
  const x = toX(wx), y = toY(wy) - u * 2.2; if (!onScreen(x, y, u * 3)) return;
  const g = ctx, lw = lineW(u), t = now / 1000;
  g.save(); g.strokeStyle = "#6a4a2a"; g.lineWidth = u * 0.06; for (let k = 0; k < 9; k++) { const a = k * 0.7; g.beginPath(); g.moveTo(x - u * 0.5 + Math.cos(a) * u * 0.1, y + Math.sin(a) * u * 0.05); g.lineTo(x + u * 0.5 - Math.cos(a) * u * 0.1, y + u * 0.05 - Math.sin(a * 1.3) * u * 0.06); g.stroke(); }
  drawDove(g, x - u * 0.2, y, u * 0.8, lw, 1, t, 0); drawDove(g, x + u * 0.25, y, u * 0.8, lw, -1, t, 2.1); g.restore();
}
function drawGoFight(gs, u, now, toX, toY) {   // 702장 고싸움: 내 발밑 동부 고(짚 고리 머리 + 꼬리 줄 + 메꾼 다리), 맞은편 서부 고가 기세 차이만큼 밀고 밀린다. 북 박에 둥 파문
  const px = toX(S.pos.x), py = toY(S.pos.y), g = ctx, lw = lineW(u), t = now / 1000;
  const lead = (gs[2] - gs[3]) * 0.35, gap = Math.max(0.6, 2.4 - gs[1] * 0.2) * u;   // 판이 갈수록 가까워진다
  const beatOn = gs[4] <= gs[10] || gs[9] - gs[4] <= gs[10];
  const drawGo = (cx, cy, dir, col, tilt) => {
    g.save(); g.translate(cx, cy); g.rotate(tilt);
    g.strokeStyle = "#7a5a2a"; g.lineWidth = u * 0.22; g.lineCap = "round"; g.beginPath(); g.moveTo(-dir * u * 0.4, u * 0.2); g.quadraticCurveTo(-dir * u * 1.8, u * 0.5, -dir * u * 3.2, u * 0.3); g.stroke();   // 꼬리 줄
    g.strokeStyle = THEME.ink; g.lineWidth = u * 0.62; g.beginPath(); g.ellipse(0, -u * 1.1, u * 1.05, u * 1.35, 0, 0, TAU); g.stroke();
    g.strokeStyle = col; g.lineWidth = u * 0.48; g.beginPath(); g.ellipse(0, -u * 1.1, u * 1.05, u * 1.35, 0, 0, TAU); g.stroke();   // 고 머리 (짚 고리)
    g.strokeStyle = "rgba(90,60,20,0.75)"; g.lineWidth = lw * 0.5; for (let k = 0; k < 22; k++) { const a = k / 22 * TAU; g.beginPath(); g.moveTo(Math.cos(a) * u * 0.85, -u * 1.1 + Math.sin(a) * u * 1.13); g.lineTo(Math.cos(a + 0.18) * u * 1.27, -u * 1.1 + Math.sin(a + 0.18) * u * 1.6); g.stroke(); }   // 새끼 꼰 결
    g.strokeStyle = "#5a3a1a"; g.lineWidth = u * 0.12; g.beginPath(); g.moveTo(-u * 0.9, u * 0.35); g.lineTo(u * 0.9, u * 0.35); g.stroke();   // 멜대
    for (let k = 0; k < 6; k++) { const lx = -u * 0.8 + k * u * 0.32, ph = Math.sin(t * 7 + k * 1.1) * u * 0.06; g.strokeStyle = "#3a2a20"; g.lineWidth = u * 0.08; g.beginPath(); g.moveTo(lx, u * 0.35); g.lineTo(lx + ph, u * 0.95); g.stroke();
      g.fillStyle = k % 2 ? "#e8e0d0" : "#c8b8a0"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.3; g.beginPath(); g.arc(lx, u * 0.2, u * 0.14, 0, TAU); g.fill(); g.stroke(); }   // 메꾼 머리·다리
    g.restore(); };
  const ox = px + u * 0.2 + lead * u, oy = py;
  drawGo(ox + gap + u * 0.6, oy - u * 0.2, -1, "#b89a5a", -0.08 - Math.max(0, lead) * 0.04);   // 서부 고
  drawGo(px - u * 0.15, py + u * 0.25, 1, "#d8b870", 0.06 + Math.max(0, -lead) * 0.04);   // 동부 고 (내가 탄 고)
  if (beatOn) { const k = 1 - Math.min(gs[4], gs[9] - gs[4]) / gs[10]; g.strokeStyle = `rgba(220,60,40,${0.5 * k})`; g.lineWidth = u * 0.1; g.beginPath(); g.arc(px, py - u * 1.2, u * (1.2 + (1 - k) * 1.5), 0, TAU); g.stroke(); }   // 둥!
  g.save(); g.font = `bold ${Math.round(u * 0.6)}px sans-serif`; g.textAlign = "center"; g.fillStyle = "#fff"; g.strokeStyle = THEME.ink; g.lineWidth = lw;
  const txt = `${gs[0]}판  동 ${gs[5]} : ${gs[6]} 서   기세 ${gs[2].toFixed(1)} / ${gs[3].toFixed(1)}`; g.strokeText(txt, px, py - u * 3.2); g.fillText(txt, px, py - u * 3.2); g.restore();
}
function drawPoplar(wx, wy, i, cloud, u, now, toX, toY) {   // 701장 미루나무: 곧게 솟은 희끗한 줄기, 길쭉한 빗자루 모양 우듬지, 바람에 짤랑이는 잎. 첫 나무 꼭대기에 조각구름
  const x = toX(wx), y = toY(wy); if (!onScreen(x, y - u * 8, u * 12)) return;
  const g = ctx, lw = lineW(u), t = now / 1000, season = (S.wx && S.wx.season) || "여름", H = u * (9 + (i % 2) * 1.2), sw = Math.sin(t * 0.7 + i) * u * 0.12;
  g.save(); g.lineCap = "round";
  g.fillStyle = "rgba(40,50,30,0.18)"; g.beginPath(); g.ellipse(x + u * 1.4, y + u * 0.15, u * 2.2, u * 0.45, 0.1, 0, TAU); g.fill();   // 그림자
  g.fillStyle = "#c8c4b0"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.5; g.beginPath(); g.moveTo(x - u * 0.22, y); g.lineTo(x - u * 0.08, y - H * 0.85); g.lineTo(x + u * 0.08, y - H * 0.85); g.lineTo(x + u * 0.22, y); g.closePath(); g.fill(); g.stroke();   // 줄기
  g.strokeStyle = "#6a6658"; g.lineWidth = lw * 0.3; for (let k = 1; k < 6; k++) { const yy = y - H * k * 0.13; g.beginPath(); g.moveTo(x - u * 0.12, yy); g.lineTo(x + u * 0.05, yy - u * 0.05); g.stroke(); }   // 껍질 눈
  const bare = season === "겨울", col = season === "가을" ? ["#d8b84a", "#c8a03a", "#e8c860"] : season === "봄" ? ["#a8d070", "#8ac058", "#b8e080"] : ["#5a9a3a", "#4a8a30", "#6aaa48"];
  if (bare) { g.strokeStyle = "#8a8474"; g.lineWidth = u * 0.06; for (let k = 0; k < 9; k++) { const yy = y - H * (0.35 + k * 0.07), s = k % 2 ? 1 : -1; g.beginPath(); g.moveTo(x, yy); g.lineTo(x + s * u * (0.6 - k * 0.04) + sw * 0.5, yy - u * 0.9); g.stroke(); } }
  else for (let k = 0; k < 40; k++) {   // 빗자루 모양 우듬지: 잎 덩이를 위로 좁게 쌓는다
    const f = k / 39, yy = y - H * (0.3 + f * 0.72), wdt = u * (1.45 - f * 1.1) * (0.55 + ((k * 37) % 10) / 22), ox = ((k * 53) % 11 - 5) / 5 * wdt + sw * f;
    const flick = Math.sin(t * 5 + k * 1.3) > 0.97 ? 1 : 0;   // 짤랑: 잎 뒷면이 번쩍
    g.fillStyle = flick ? "#c8d8b0" : col[k % 3]; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.25; g.beginPath(); g.ellipse(x + ox, yy, u * 0.6, u * 0.72, 0, 0, TAU); g.fill(); g.stroke(); }
  if (season === "봄" && (((S.clockDay || 1) - 1) % 6) >= 3) { g.fillStyle = "rgba(255,255,255,0.85)"; for (let k = 0; k < 10; k++) { const ph = (t * 0.15 + k * 0.17 + i * 0.3) % 1, fx = x + Math.sin(k * 2.1 + t * 0.6) * u * 2 + ph * u * 3, fy = y - H * (0.9 - ph * 0.85); g.beginPath(); g.arc(fx, fy, u * 0.07, 0, TAU); g.fill(); } }   // 솜털
  if (cloud != null) { const cx = x + Math.sin(t * 0.1) * u * 0.4, cy = y - H * 1.08; g.fillStyle = "rgba(255,255,255,0.92)"; g.strokeStyle = "rgba(150,170,190,0.6)"; g.lineWidth = lw * 0.4;
    for (const [dx, dy, r] of [[-0.9, 0.1, 0.55], [-0.2, -0.25, 0.75], [0.6, -0.05, 0.6], [1.2, 0.15, 0.4], [0.2, 0.25, 0.55]]) { g.beginPath(); g.arc(cx + dx * u, cy + dy * u, r * u, 0, TAU); g.fill(); g.stroke(); }
    g.fillStyle = "rgba(255,255,255,0.92)"; for (const [dx, dy, r] of [[-0.9, 0.1, 0.5], [-0.2, -0.25, 0.7], [0.6, -0.05, 0.55], [1.2, 0.15, 0.35], [0.2, 0.25, 0.5]]) { g.beginPath(); g.arc(cx + dx * u, cy + dy * u, r * u, 0, TAU); g.fill(); } }
  g.restore();
}
function drawFringeTree(wx, wy, full, u, now, toX, toY) {   // 734장 이팝나무: 둥글고 너른 우듬지, 입하엔 가지마다 쌀밥 같은 흰 꽃이 소복
  u *= 1.35;
  const x = toX(wx), y = toY(wy); if (!onScreen(x, y - u * 5, u * 9)) return;
  const g = ctx, lw = lineW(u), t = now / 1000, season = (S.wx && S.wx.season) || "여름", sw = Math.sin(t * 0.6) * u * 0.08;
  g.save(); g.lineCap = "round";
  g.fillStyle = "rgba(40,50,30,0.18)"; g.beginPath(); g.ellipse(x + u * 0.8, y + u * 0.2, u * 3.2, u * 0.7, 0, 0, TAU); g.fill();
  g.fillStyle = "#7a6248"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.5; g.beginPath(); g.moveTo(x - u * 0.38, y); g.quadraticCurveTo(x - u * 0.1, y - u * 2, x - u * 0.25, y - u * 3.4); g.lineTo(x + u * 0.25, y - u * 3.4); g.quadraticCurveTo(x + u * 0.15, y - u * 2, x + u * 0.38, y); g.closePath(); g.fill(); g.stroke();
  g.strokeStyle = "#6a5240"; g.lineWidth = u * 0.16; for (const s of [-1, 1]) { g.beginPath(); g.moveTo(x, y - u * 2.8); g.quadraticCurveTo(x + s * u * 1.1, y - u * 3.4, x + s * u * 1.8 + sw, y - u * 4.3); g.stroke(); }
  if (season === "겨울") { g.lineWidth = u * 0.06; for (let k = 0; k < 10; k++) { const s = k % 2 ? 1 : -1; g.beginPath(); g.moveTo(x + s * u * (0.4 + k * 0.12), y - u * (3.4 + k * 0.12)); g.lineTo(x + s * u * (0.9 + k * 0.15) + sw, y - u * (4.4 + k * 0.1)); g.stroke(); } g.restore(); return; }
  const col = season === "가을" ? ["#a89848", "#8a8038", "#c0a858"] : ["#4a8a3a", "#3e7a30", "#5c9a48"];
  const blobs = [];
  for (let k = 0; k < 34; k++) { const a = k * 2.399, r = Math.sqrt((k + 0.5) / 34); blobs.push([x + Math.cos(a) * r * u * 2.9 + sw, y - u * 5 + Math.sin(a) * r * u * 1.7]); }
  blobs.sort((a, b) => a[1] - b[1]);
  blobs.forEach(([bx, by], k) => { g.fillStyle = col[k % 3]; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.25; g.beginPath(); g.ellipse(bx, by, u * 0.78, u * 0.62, 0, 0, TAU); g.fill(); g.stroke(); });
  if (full > 0) {   // 쌀밥 같은 꽃송이: 소복할수록 많다
    const n = Math.round(10 + full * 60);
    for (let k = 0; k < n; k++) { const a = k * 2.399 + 0.7, r = Math.sqrt((k + 0.5) / n), bx = x + Math.cos(a) * r * u * 3.0 + sw, by = y - u * 5.1 + Math.sin(a) * r * u * 1.8;
      g.fillStyle = "#fdfdf6"; g.strokeStyle = "rgba(160,160,140,0.7)"; g.lineWidth = lw * 0.15;
      for (let q = 0; q < 4; q++) { g.beginPath(); g.ellipse(bx + Math.cos(q * 1.57 + k) * u * 0.14, by + Math.sin(q * 1.57 + k) * u * 0.08, u * 0.16, u * 0.07, q * 1.57 + k, 0, TAU); g.fill(); g.stroke(); } }
    g.fillStyle = "rgba(255,255,250,0.9)"; for (let k = 0; k < Math.round(full * 8); k++) { const ph = (t * 0.12 + k * 0.13) % 1; g.beginPath(); g.ellipse(x - u * 2 + k * u * 0.6 + ph * u * 1.5, y - u * 4 + ph * u * 4, u * 0.08, u * 0.04, ph * 6, 0, TAU); g.fill(); }   // 지는 꽃잎
  }
  g.restore();
}
function drawCrestedIbis(wx, wy, u, now, toX, toY) {   // 700장 따오기: 흰 몸에 분홍빛 날개 안쪽, 붉은 얼굴, 뒤통수 깃, 아래로 휜 검은 부리로 여울을 뒤진다
  const x = toX(wx), y = toY(wy); if (!onScreen(x, y, u * 4)) return;
  u *= 1.4;
  const g = ctx, lw = lineW(u), t = now / 1000, peck = (Math.sin(t * 1.7) + 1) / 2, dip = peck > 0.75 ? (peck - 0.75) * 4 : 0;
  g.save(); g.lineCap = "round";
  g.fillStyle = "rgba(160,200,220,0.35)"; g.beginPath(); g.ellipse(x, y + u * 0.05, u * 0.7, u * 0.16, 0, 0, TAU); g.fill();   // 물 그림자
  g.strokeStyle = "#c04a3a"; g.lineWidth = u * 0.05; for (const dx of [-0.08, 0.1]) { g.beginPath(); g.moveTo(x + dx * u, y); g.lineTo(x + dx * u * 0.8, y - u * 0.45); g.stroke(); }   // 다리
  const by = y - u * 0.7;
  g.fillStyle = "#faf4f0"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.4; g.beginPath(); g.ellipse(x, by, u * 0.48, u * 0.26, -0.1, 0, TAU); g.fill(); g.stroke();
  g.fillStyle = "rgba(244,170,160,0.75)"; g.beginPath(); g.ellipse(x - u * 0.12, by + u * 0.04, u * 0.3, u * 0.14, -0.15, 0, TAU); g.fill();   // 날개 안쪽 분홍
  const hx = x + u * 0.5, hy = by - u * 0.28 + dip * u * 0.5;
  g.strokeStyle = "#faf4f0"; g.lineWidth = u * 0.14; g.beginPath(); g.moveTo(x + u * 0.32, by - u * 0.08); g.quadraticCurveTo(x + u * 0.48, by - u * 0.15, hx, hy); g.stroke();   // 목
  g.fillStyle = "#faf4f0"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.4; g.beginPath(); g.arc(hx, hy, u * 0.13, 0, TAU); g.fill(); g.stroke();
  g.fillStyle = "#e0463a"; g.beginPath(); g.ellipse(hx + u * 0.06, hy + u * 0.02, u * 0.08, u * 0.07, 0, 0, TAU); g.fill();   // 붉은 얼굴
  g.strokeStyle = "#f0e0dc"; g.lineWidth = u * 0.04; for (let i = 0; i < 4; i++) { g.beginPath(); g.moveTo(hx - u * 0.05, hy - u * 0.08); g.lineTo(hx - u * (0.2 + i * 0.04), hy - u * (0.12 - i * 0.05)); g.stroke(); }   // 뒤통수 깃
  g.strokeStyle = "#2a2220"; g.lineWidth = u * 0.045; g.beginPath(); g.moveTo(hx + u * 0.12, hy + u * 0.02); g.quadraticCurveTo(hx + u * 0.38, hy + u * 0.05, hx + u * 0.42, hy + u * (0.3 + dip * 0.2)); g.stroke();   // 휜 부리
  g.fillStyle = "#1a1a1a"; g.beginPath(); g.arc(hx + u * 0.04, hy - u * 0.02, u * 0.02, 0, TAU); g.fill();
  g.strokeStyle = "#e8dcd8"; g.lineWidth = u * 0.05; g.beginPath(); g.moveTo(x - u * 0.42, by - u * 0.02); g.lineTo(x - u * 0.62, by + u * 0.08); g.stroke();   // 꽁지
  if (dip > 0.2) { g.strokeStyle = "rgba(255,255,255,0.7)"; g.lineWidth = lw * 0.3; g.beginPath(); g.ellipse(hx + u * 0.42, y - u * 0.05, u * 0.2 * dip, u * 0.06 * dip, 0, 0, TAU); g.stroke(); }   // 물결
  g.restore();
}
function drawTigerLily(wx, wy, n, st, u, now, toX, toY, mine) {   // 698장 참나리: n 포기(0=막 묻은 자리), 여름 주황 꽃 뒤로 말린 꽃잎·까만 점, 끝물엔 잎겨드랑이 까만 구슬눈, 가을 시든 줄기, 봄 새싹
  const x = toX(wx), y = toY(wy); if (!onScreen(x, y, u * 4)) return;
  u *= 1.3;
  const g = ctx, lw = lineW(u), t = now / 1000;
  g.save(); g.lineCap = "round";
  if (n === 0) { g.fillStyle = "#6a5030"; g.beginPath(); g.ellipse(x, y, u * 0.25, u * 0.1, 0, 0, TAU); g.fill(); g.strokeStyle = "#a0d070"; g.lineWidth = u * 0.05; g.beginPath(); g.moveTo(x, y); g.lineTo(x + u * 0.05, y - u * 0.18); g.stroke(); if (mine) { g.fillStyle = "#f08a2a"; g.beginPath(); g.arc(x + u * 0.3, y - u * 0.05, u * 0.04, 0, TAU); g.fill(); } g.restore(); return; }
  const stems = n === 3 ? [[-0.45, 1.9, -0.06], [0.05, 2.3, 0.03], [0.5, 1.7, 0.08]] : [[0, 2.0, 0.02]];
  for (const [dx, h0, lean] of stems) {
    const h = st === 4 ? h0 * 0.3 : st === 3 ? h0 * 0.85 : h0, sw = st === 3 ? 0 : Math.sin(t * 0.9 + dx * 5) * 0.04, bx = x + dx * u, tx = bx + (lean + sw) * u * h, ty = y - u * h;
    g.strokeStyle = st === 3 ? "#8a7048" : "#3e7a2a"; g.lineWidth = u * 0.07; g.beginPath(); g.moveTo(bx, y); g.quadraticCurveTo(bx, y - u * h * 0.5, tx, ty); g.stroke();
    const leaves = Math.round(h / 0.18);
    for (let i = 1; i < leaves; i++) { const f = i / leaves, lx = bx + (tx - bx) * f * f, ly = y + (ty - y) * f, s = i % 2 ? 1 : -1;   // 잎은 줄기를 따라 촘촘히
      g.strokeStyle = st === 3 ? "#9a8050" : "#4e8a32"; g.lineWidth = u * 0.045; g.beginPath(); g.moveTo(lx, ly); g.lineTo(lx + s * u * 0.32, ly + u * 0.04); g.stroke();
      if (st === 2 && i > 1) { g.fillStyle = "#1e1a18"; g.beginPath(); g.arc(lx + s * u * 0.05, ly + u * 0.02, u * 0.055, 0, TAU); g.fill(); } }   // 구슬눈
    if (st === 1 || st === 2) { for (let j = 0; j < (n === 3 ? 2 : 1); j++) { const fx = tx + (j ? -0.25 : 0.15) * u, fy = ty + (j ? 0.25 : 0.05) * u;   // 고개 숙인 꽃
        g.strokeStyle = "#3e7a2a"; g.lineWidth = u * 0.03; g.beginPath(); g.moveTo(tx, ty); g.quadraticCurveTo(fx, fy - u * 0.25, fx, fy); g.stroke();
        for (let k = 0; k < 6; k++) { const a = Math.PI / 2 + (k - 2.5) * 0.55; g.fillStyle = k % 2 ? "#f07a1e" : "#f48c2a"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.3;
          const px = fx + Math.cos(a) * u * 0.32, py = fy + Math.sin(a) * u * 0.12; g.beginPath(); g.moveTo(fx, fy); g.quadraticCurveTo(px, py + u * 0.15, px + Math.cos(a) * u * 0.05, py - u * 0.2); g.quadraticCurveTo(fx + Math.cos(a) * u * 0.1, fy, fx, fy); g.fill(); g.stroke();
          g.fillStyle = "#3a1a10"; g.beginPath(); g.arc(fx + Math.cos(a) * u * 0.17, fy + Math.sin(a) * u * 0.06 + u * 0.03, u * 0.025, 0, TAU); g.fill(); }
        g.strokeStyle = "#7a3a1a"; g.lineWidth = lw * 0.25; for (let k = 0; k < 5; k++) { g.beginPath(); g.moveTo(fx, fy); g.lineTo(fx + (k - 2) * u * 0.06, fy + u * 0.35); g.stroke(); } } }
  }
  g.restore();
}
function drawMockStrawberry(k, u, now, toX, toY) {   // 697장 뱀딸기: 땅을 기는 세 쪽 잎 덤불, 봄엔 노란 꽃, 여름엔 빨간 열매. 숨은 뱀이 있으면 풀이 살랑
  const x = toX(k[0]), y = toY(k[1]); if (!onScreen(x, y, u * 4)) return;
  const g = ctx, lw = lineW(u), t = now / 1000, st = k[2], hid = k[5] === 1;
  u *= 2;   // 덤불은 넓게 깔린다
  g.save();
  for (let i = 0; i < 11; i++) { const a = i * 2.39, r = 0.25 + (i % 4) * 0.28, lx = x + Math.cos(a) * r * u * 1.3, ly = y + Math.sin(a) * r * u * 0.6;
    const sh = hid ? Math.sin(t * 9 + i * 1.7) * u * 0.06 * (0.5 + 0.5 * Math.sin(t * 1.3)) : 0;
    for (let j = 0; j < 3; j++) { const b = -Math.PI / 2 + (j - 1) * 1.1; g.fillStyle = j === 1 ? "#5a9a3a" : "#4e8a32"; g.strokeStyle = "#2e5a1e"; g.lineWidth = lw * 0.25;
      g.beginPath(); g.ellipse(lx + sh + Math.cos(b) * u * 0.13, ly + Math.sin(b) * u * 0.09, u * 0.17, u * 0.1, b, 0, TAU); g.fill(); g.stroke(); } }
  if (st === 1) { for (let i = 0; i < 6; i++) { const a = i * 1.9 + 0.4, fx = x + Math.cos(a) * u * 0.7, fy = y + Math.sin(a) * u * 0.3 - u * 0.12; g.fillStyle = "#f6d23a"; for (let j = 0; j < 5; j++) { const b = j * 1.2566 + t * 0.1; g.beginPath(); g.arc(fx + Math.cos(b) * u * 0.07, fy + Math.sin(b) * u * 0.07, u * 0.06, 0, TAU); g.fill(); } g.fillStyle = "#c89a1a"; g.beginPath(); g.arc(fx, fy, u * 0.035, 0, TAU); g.fill(); } }
  else { const n = Math.min(8, k[3]); for (let i = 0; i < n; i++) { const a = i * 2.1 + 0.7, fx = x + Math.cos(a) * u * (0.35 + (i % 3) * 0.22), fy = y + Math.sin(a) * u * 0.3 - u * 0.1;
      g.fillStyle = "#e0302a"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.3; g.beginPath(); g.arc(fx, fy, u * 0.15, 0, TAU); g.fill(); g.stroke();
      g.fillStyle = "rgba(255,255,255,0.55)"; g.beginPath(); g.arc(fx - u * 0.035, fy - u * 0.04, u * 0.03, 0, TAU); g.fill(); g.fillStyle = "#ffe0a0"; for (let j = 0; j < 4; j++) { g.beginPath(); g.arc(fx + Math.cos(j * 1.6) * u * 0.06, fy + Math.sin(j * 1.6) * u * 0.06, u * 0.015, 0, TAU); g.fill(); } } }
  if (hid) { g.strokeStyle = "rgba(40,40,20,0.8)"; g.lineWidth = lw * 0.7; const s = Math.sin(t * 5); g.beginPath(); g.arc(x + u * 0.9 + s * u * 0.05, y - u * 0.35, u * 0.12, 3.6, 5.6); g.stroke(); g.beginPath(); g.arc(x + u * 1.15 - s * u * 0.05, y - u * 0.25, u * 0.08, 3.6, 5.6); g.stroke(); }   // 살랑 표시
  g.restore();
}
function drawDaylily(k, u, now, toX, toY) {   // 696장 원추리: 길쭉한 잎 무더기, 봄엔 연둣빛 새순, 여름엔 꽃대 끝 주황 하루꽃 (밤엔 오므린다)
  const x = toX(k[0]), y = toY(k[1]); if (!onScreen(x, y, u * 4)) return;
  const g = ctx, lw = lineW(u), t = now / 1000, st = k[2];
  g.save(); g.lineCap = "round";
  const n = st === 1 ? 7 : 15, len = st === 1 ? 0.6 : 1.9;
  for (let i = 0; i < n; i++) { const a = -Math.PI / 2 + (i - (n - 1) / 2) * 0.22, sw = Math.sin(t * 0.8 + i) * 0.05, bx = x + (i - (n - 1) / 2) * u * 0.08;
    g.strokeStyle = st === 1 ? "#a8d870" : st === 2 ? "#5a8a3a" : "#4e8a32"; g.lineWidth = u * (st === 1 ? 0.12 : 0.1);
    g.beginPath(); g.moveTo(bx, y); g.quadraticCurveTo(bx + Math.cos(a + sw) * u * len * 0.5, y + Math.sin(a) * u * len * 0.6, bx + Math.cos(a + sw + (a + Math.PI / 2) * 0.6) * u * len, y + Math.sin(a) * u * len * 0.7); g.stroke(); }
  if (st === 3 || st === 4) { const f = k[5] || [k[0] + 0.5, k[1]]; const fx = toX(f[0]), fy = toY(f[1]) - u * 1.6;
    for (const [dx, h] of [[-0.35, 1.3], [0.3, 1.45], [0.05, 1.2]]) { g.strokeStyle = "#5a8a3a"; g.lineWidth = u * 0.05; g.beginPath(); g.moveTo(x + dx * u, y); g.lineTo(x + dx * u * 1.2, y - u * h); g.stroke(); g.fillStyle = "#d8b060"; g.beginPath(); g.ellipse(x + dx * u * 1.2, y - u * h, u * 0.05, u * 0.12, 0.3, 0, TAU); g.fill(); }   // 봉오리
    g.strokeStyle = "#5a8a3a"; g.lineWidth = u * 0.06; g.beginPath(); g.moveTo(x, y); g.quadraticCurveTo(x + (fx - x) * 0.3, y - u * 0.8, fx, fy); g.stroke();
    if (st === 3) { g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.3; for (let i = 0; i < 6; i++) { const a = i * Math.PI / 3 + t * 0.05; g.fillStyle = i % 2 ? "#f08a2a" : "#f6a040"; g.beginPath(); g.ellipse(fx + Math.cos(a) * u * 0.3, fy + Math.sin(a) * u * 0.22, u * 0.32, u * 0.13, a, 0, TAU); g.fill(); g.stroke(); }
      g.fillStyle = "#c8501a"; g.beginPath(); g.arc(fx, fy, u * 0.09, 0, TAU); g.fill(); g.strokeStyle = "#f8e070"; g.lineWidth = lw * 0.3; for (let i = 0; i < 5; i++) { g.beginPath(); g.moveTo(fx, fy); g.lineTo(fx + Math.cos(-1.2 + i * 0.3) * u * 0.3, fy - Math.abs(Math.sin(-1.2 + i * 0.3)) * u * 0.3); g.stroke(); } }
    else { g.fillStyle = "#c8702a"; g.beginPath(); g.ellipse(fx, fy, u * 0.08, u * 0.2, 0.2, 0, TAU); g.fill(); } }   // 오므린 꽃
  g.restore();
}
function drawGroundWasps(wx, wy, mark, me, u, now, toX, toY, k) {   // 695장 땅벌: 풀숲 구멍 둘레를 맴도는 벌, 표시 나뭇가지, 쫓길 땐 내 둘레에 벌 떼, 가까우면 "윙윙"
  const x = toX(wx), y = toY(wy); if (!onScreen(x, y, u * 4)) return;
  const g = ctx, lw = lineW(u), t = now / 1000;
  if (me) { if (k[2]) { g.fillStyle = "#2a2010"; for (let i = 0; i < 16; i++) { const a = t * 7 + i * 0.9, r = u * (0.5 + (i % 4) * 0.25); g.beginPath(); g.ellipse(x + Math.cos(a) * r, y - u * 1.1 + Math.sin(a * 1.3) * r * 0.7, u * 0.07, u * 0.05, a, 0, TAU); g.fill(); } } if (k[0] > 0) worldLabel(k[2] ? "윙윙윙!!" : "윙윙…", x + u * 0.9, y - u * 2.2, u * (0.4 + k[0] * 0.4), `rgba(255,230,140,${0.35 + k[0] * 0.6})`); return; }
  g.save(); g.fillStyle = "#3a2a18"; g.beginPath(); g.ellipse(x, y, u * 0.4, u * 0.22, 0, 0, TAU); g.fill();   // 구멍
  g.fillStyle = "#e0b030"; g.strokeStyle = "#1a1408"; g.lineWidth = lw * 0.2;
  for (let i = 0; i < 4; i++) { const a = t * 3 + i * 1.6, bx = x + Math.cos(a) * u * 0.8, by = y - u * 0.4 + Math.sin(a * 1.7) * u * 0.3; g.beginPath(); g.ellipse(bx, by, u * 0.14, u * 0.09, a, 0, TAU); g.fill(); g.stroke(); }
  if (mark) { g.strokeStyle = "#7a5a2a"; g.lineWidth = lw * 0.8; g.beginPath(); g.moveTo(x + u * 0.45, y); g.lineTo(x + u * 0.5, y - u * 1.4); g.stroke(); g.fillStyle = "#d8c070"; g.beginPath(); g.moveTo(x + u * 0.5, y - u * 1.4); g.lineTo(x + u * 0.95, y - u * 1.2); g.lineTo(x + u * 0.5, y - u * 1.05); g.closePath(); g.fill(); }
  g.restore();
  if (mark) worldLabel("땅벌!", x + u * 0.6, y - u * 1.75, u * 0.5, "#ffe0a0");
}
function drawPuppetShow(e, u, now, toX, toY) {   // 694장 꼭두각시 놀음: 불 앞 인형이 끈에 매달려 덩실덩실, 마당에 따라 얼굴이 바뀌고 흥 막대가 오르내린다
  const x = toX(e[8][0] - 1.9), y = toY(e[8][1] + 0.6); if (!onScreen(x, y, u * 4)) return;   // 불 서쪽 곁 (불·놀리는 사람에 안 가리게)
  const g = ctx, lw = lineW(u), t = now / 1000, s = u * 1.6, act = e[3] ? e[3][0] : -1, fresh = e[3] && e[3][4] < 2.5, bob = Math.sin(t * (fresh ? 9 : 3)) * s * (fresh ? 0.12 : 0.05);
  g.save(); g.translate(x, y - s * 0.9 + bob);
  g.strokeStyle = "#6a4a2a"; g.lineWidth = lw * 0.9; g.beginPath(); g.moveTo(-s * 0.6, -s * 1.3); g.lineTo(s * 0.6, -s * 1.3); g.moveTo(0, -s * 1.5); g.lineTo(0, -s * 1.1); g.stroke();   // 놀리는 막대
  g.strokeStyle = "rgba(240,230,210,0.6)"; g.lineWidth = lw * 0.25; g.beginPath();
  const arm = Math.sin(t * (fresh ? 8 : 2.5)) * s * 0.18;
  for (const [ax, ay] of [[-s * 0.5, -s * 0.05 + arm], [s * 0.5, -s * 0.05 - arm], [0, -s * 0.55]]) { g.moveTo(Math.sign(ax) * s * 0.6, -s * 1.3); g.lineTo(ax, ay); } g.stroke();
  g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.4;
  g.fillStyle = act === 1 ? "#5a6a9a" : act === 2 ? "#3a3a4a" : "#c86a4a"; g.beginPath(); g.moveTo(-s * 0.25, -s * 0.15); g.lineTo(s * 0.25, -s * 0.15); g.lineTo(s * 0.35, s * 0.45); g.lineTo(-s * 0.35, s * 0.45); g.closePath(); g.fill(); g.stroke();   // 삼베 옷
  g.strokeStyle = "#8a5a2a"; g.lineWidth = s * 0.09; g.lineCap = "round"; g.beginPath(); g.moveTo(-s * 0.22, -s * 0.1); g.lineTo(-s * 0.5, -s * 0.05 + arm); g.moveTo(s * 0.22, -s * 0.1); g.lineTo(s * 0.5, -s * 0.05 - arm); g.moveTo(-s * 0.12, s * 0.45); g.lineTo(-s * 0.16 - arm * 0.5, s * 0.8); g.moveTo(s * 0.12, s * 0.45); g.lineTo(s * 0.16 + arm * 0.5, s * 0.8); g.stroke();
  g.fillStyle = act === 2 ? "#b8d0a0" : "#f1d2a8"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.4; g.beginPath(); g.arc(0, -s * 0.38, s * 0.2, 0, TAU); g.fill(); g.stroke();   // 얼굴
  g.fillStyle = "#1a1408"; g.beginPath(); g.arc(-s * 0.07, -s * 0.42, s * 0.025, 0, TAU); g.arc(s * 0.07, -s * 0.42, s * 0.025, 0, TAU); g.fill();
  g.strokeStyle = "#1a1408"; g.lineWidth = lw * 0.35; g.beginPath();
  if (act === 1) { g.arc(0, -s * 0.24, s * 0.07, Math.PI * 1.1, Math.PI * 1.9); g.stroke(); g.fillStyle = "#8ac8f0"; g.beginPath(); g.arc(-s * 0.08, -s * 0.33 + ((t * 1.5) % 1) * s * 0.2, s * 0.025, 0, TAU); g.fill(); }
  else if (act === 2) { g.arc(0, -s * 0.28, s * 0.06, 0, TAU); g.stroke(); g.fillStyle = "#e8d070"; g.beginPath(); g.moveTo(-s * 0.15, -s * 0.52); g.lineTo(-s * 0.1, -s * 0.7); g.lineTo(-s * 0.05, -s * 0.54); g.moveTo(s * 0.05, -s * 0.54); g.lineTo(s * 0.1, -s * 0.7); g.lineTo(s * 0.15, -s * 0.52); g.fill(); }   // 도깨비 뿔
  else { g.arc(0, -s * 0.33, s * 0.08, 0.2, Math.PI - 0.2); g.stroke(); g.fillStyle = "#e88a8a"; g.beginPath(); g.arc(-s * 0.12, -s * 0.34, s * 0.035, 0, TAU); g.arc(s * 0.12, -s * 0.34, s * 0.035, 0, TAU); g.fill(); }
  g.restore();
  const bw = u * 2.4, bx = x - bw / 2, by = y + u * 0.5, m = Math.max(0, Math.min(10, e[2])) / 10;   // 흥 막대
  g.save(); g.fillStyle = "rgba(30,20,10,0.55)"; g.fillRect(bx, by, bw, u * 0.22); g.fillStyle = m >= 0.65 ? "#f0c040" : "#c87a4a"; g.fillRect(bx, by, bw * m, u * 0.22); g.restore();
  worldLabel(`흥 ${Math.round(e[2])} · ${e[1]}/5마당`, x, by + u * 0.6, u * 0.5, "#f3ead8");
  if (fresh) worldLabel(e[3][3] ? "하아암~" : e[3][1] ? ["😆 하하하!", "😢 훌쩍…", "😱 꺅!"][e[3][0]] : "…", x, y - u * 3.2, u * 0.8, "#ffe9a8");
}
function drawMinnows(k, u, now, toX, toY) {   // 693장 송사리 떼: 얕은 물에 은빛 점들이 살랑, 흩어지면 사방으로 튄다
  const m = k[0], x = toX(m[0]), y = toY(m[1]); if (!onScreen(x, y, u * 5)) return;
  const g = ctx, t = now / 1000, sc2 = m[2] > 0 ? 2.8 : 1;
  g.save();
  g.fillStyle = "rgba(190,230,240,0.35)"; g.beginPath(); g.ellipse(x, y, u * 1.4 * sc2, u * 0.8 * sc2, 0, 0, TAU); g.fill();
  for (let i = 0; i < 14; i++) { const a = i * 2.39 + t * (m[2] > 0 ? 0 : 0.6), r = (0.25 + (i % 5) * 0.2) * u * sc2, fx = x + Math.cos(a) * r, fy = y + Math.sin(a) * r * 0.6, ang = a + Math.PI / 2;
    if (m[2] > 0 && Math.sin(t * 5 + i) > 0.3) continue;
    g.save(); g.translate(fx, fy); g.rotate(ang); g.fillStyle = Math.sin(t * 6 + i) > 0.6 ? "#f0faff" : "#4e6e78"; g.beginPath(); g.ellipse(0, 0, u * 0.16, u * 0.05, 0, 0, TAU); g.fill();
    g.beginPath(); g.moveTo(-u * 0.15, 0); g.lineTo(-u * 0.24, -u * 0.05); g.lineTo(-u * 0.24, u * 0.05); g.closePath(); g.fill(); g.restore(); }
  g.restore();
}
function drawMyShadow(k, u, toX, toY) {   // 693장 송사리 곁에선 해 반대쪽으로 드리운 내 그림자가 보인다 (그림자 끝이 떼에 닿으면 흩어진다)
  const sh = k[1], x = toX(S.pos.x), y = toY(S.pos.y), ex = toX(S.pos.x + sh[0]), ey = toY(S.pos.y + sh[1]), g = ctx;
  g.save(); g.strokeStyle = "rgba(20,30,40,0.28)"; g.lineWidth = u * 0.5; g.lineCap = "round"; g.beginPath(); g.moveTo(x, y); g.lineTo(ex, ey); g.stroke();
  g.fillStyle = "rgba(20,30,40,0.28)"; g.beginPath(); g.arc(ex, ey, u * 0.32, 0, TAU); g.fill(); g.restore();
}
function drawTrainStation(s, name, next, u, now, toX, toY) {   // 692장 기차놀이 역: 나뭇가지로 꽂은 푯말, 다음 역은 반짝
  const x = toX(s[0]), y = toY(s[1]); if (!onScreen(x, y, u * 4)) return;
  const g = ctx, lw = lineW(u), t = now / 1000;
  g.save(); g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.5;
  if (next) { g.strokeStyle = `rgba(255,230,140,${0.5 + 0.3 * Math.sin(t * 4)})`; g.lineWidth = lw * 0.8; g.setLineDash([u * 0.2, u * 0.2]); g.beginPath(); g.ellipse(x, y, u * 2.2, u * 1.3, 0, 0, TAU); g.stroke(); g.setLineDash([]); g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.5; }
  g.fillStyle = "#8a5a2a"; g.fillRect(x - u * 0.06, y - u * 1.3, u * 0.12, u * 1.3); g.strokeRect(x - u * 0.06, y - u * 1.3, u * 0.12, u * 1.3);
  g.fillStyle = s[2] ? "#c8b890" : "#e8d8a8"; g.beginPath(); g.rect(x - u * 0.9, y - u * 1.75, u * 1.8, u * 0.55); g.fill(); g.stroke();
  g.restore();
  worldLabel(name, x, y - u * 1.47, u * 0.5, s[2] ? "#7a6a4a" : "#3a2a10");
  if (s[2]) worldLabel("✓", x + u * 1.1, y - u * 1.6, u * 0.6, "#6aa04a");
}
function drawTrainCar(e, i, u, now, toX, toY) {   // 692장 기차놀이 객차 아이: 앞사람 어깨를 잡고 칙칙폭폭
  const c = e[1][i], x = toX(c[0]), y = toY(c[1]); if (!onScreen(x, y, u * 3)) return;
  const g = ctx, lw = lineW(u), t = now / 1000, s = u * 1.6, cols = ["#c86a4a", "#5a8ac8", "#6aa04a", "#d86a8a", "#a05ac8", "#c8a03a", "#4aa0a0"];
  const f = i === 0 ? (S.pos ? [S.pos.x, S.pos.y] : c) : e[1][i - 1], fx = toX(f[0]), fy = toY(f[1]);
  g.save(); g.strokeStyle = "#f1c9a0"; g.lineWidth = s * 0.09; g.lineCap = "round"; g.beginPath(); g.moveTo(x, y - s * 0.6); g.lineTo(fx, fy - s * 0.65); g.stroke(); g.restore();   // 앞사람 어깨 잡은 팔
  drawTailKid(g, x, y, s, lw, cols[i % cols.length], false, t + i * 0.4, i + 3);
  if (i === e[1].length - 1 && Math.sin(t * 3) > 0) worldLabel("칙칙폭폭", x, y - s * 1.5, u * 0.5, "#ffe9a8");
}
function drawLizard(m, k, u, now, toX, toY) {   // 690장 도마뱀: 볕 바른 돌 위에 납작 엎드린 갈색 도마뱀, 알아채는 둘레(점선), 새로 자라는 꼬리는 짤막하고 빛깔이 다르다
  const x = toX(m[0]), y = toY(m[1]); if (!onScreen(x, y, u * 4)) return;
  const g = ctx, lw = lineW(u), t = now / 1000, s = u * 1.35, a = m[4], warm = k[1], breath = Math.sin(t * (2 + warm * 3)) * 0.03;
  g.save();
  g.strokeStyle = `rgba(255,${Math.round(220 - warm * 120)},120,0.35)`; g.lineWidth = lw * 0.4; g.setLineDash([u * 0.18, u * 0.18]);
  g.beginPath(); g.ellipse(x, y, k[2] * u, k[2] * u * 0.62, 0, 0, TAU); g.stroke(); g.setLineDash([]);   // 알아채는 거리
  g.fillStyle = "#9a948a"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.4; g.beginPath(); g.ellipse(x, y + s * 0.1, s * 1.05, s * 0.5, 0, 0, TAU); g.fill(); g.stroke();   // 볕 바른 돌
  g.fillStyle = "rgba(255,255,255,0.25)"; g.beginPath(); g.ellipse(x - s * 0.25, y - s * 0.08, s * 0.4, s * 0.14, -0.2, 0, TAU); g.fill();
  g.translate(x, y - s * 0.05); g.scale(1, 0.8); g.rotate(a);
  const body = "#7a5a2a", belly = "#d8b070", tailLen = m[3] ? 0.35 : 0.9;
  g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.35;
  g.fillStyle = m[3] ? "#a8a070" : body; g.beginPath(); g.moveTo(-s * 0.32, -s * 0.06); g.quadraticCurveTo(-s * (0.32 + tailLen * 0.6), s * Math.sin(t * 0.7) * 0.12, -s * (0.32 + tailLen), s * 0.02); g.quadraticCurveTo(-s * (0.32 + tailLen * 0.6), s * 0.06, -s * 0.32, s * 0.06); g.closePath(); g.fill(); g.stroke();   // 꼬리
  g.fillStyle = body; g.beginPath(); g.ellipse(0, 0, s * 0.38, s * (0.14 + breath), 0, 0, TAU); g.fill(); g.stroke();   // 몸
  g.fillStyle = belly; g.beginPath(); g.ellipse(0, s * 0.02, s * 0.28, s * 0.05, 0, 0, TAU); g.fill();
  g.strokeStyle = "#f0dc98"; g.lineWidth = lw * 0.5; g.beginPath(); g.moveTo(-s * 0.3, -s * 0.02); g.lineTo(s * 0.3, -s * 0.02); g.stroke();   // 등 줄무늬
  g.fillStyle = body; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.35; g.beginPath(); g.ellipse(s * 0.46, 0, s * 0.14, s * 0.09, 0, 0, TAU); g.fill(); g.stroke();   // 머리
  g.fillStyle = "#1a1408"; g.beginPath(); g.arc(s * 0.5, -s * 0.05, s * 0.025, 0, TAU); g.arc(s * 0.5, s * 0.05, s * 0.025, 0, TAU); g.fill();
  g.strokeStyle = body; g.lineWidth = s * 0.06; g.lineCap = "round";
  for (const [px, k2] of [[0.22, 1], [0.22, -1], [-0.22, 1], [-0.22, -1]]) { g.beginPath(); g.moveTo(px * s, k2 * s * 0.08); g.lineTo(px * s + s * 0.08 * Math.sign(px), k2 * s * 0.24); g.stroke(); }   // 다리
  if (warm > 0.7) { g.strokeStyle = "rgba(255,240,200,0.5)"; g.lineWidth = lw * 0.25; for (let i = 0; i < 3; i++) { const yy = -s * 0.3 - i * s * 0.12; g.beginPath(); g.moveTo(-s * 0.2, yy); g.quadraticCurveTo(0, yy - s * 0.06 * Math.sin(t * 4 + i), s * 0.2, yy); g.stroke(); } }   // 아지랑이
  g.restore();
  if (m[3]) worldLabel("새 꼬리!", x, y - u * 1.2, u * 0.6, "#ffe9a8");
}
function drawLizardTail(k, u, now, toX, toY) {   // 690장 끊긴 꼬리가 손바닥에서 꿈틀
  const x = toX(S.pos.x) + u * 0.6, y = toY(S.pos.y) - u * 1.0, g = ctx, t = now / 1000, w = Math.min(1, k[3] / 10);
  g.save(); g.strokeStyle = "#8a6a3a"; g.lineWidth = u * 0.14; g.lineCap = "round"; g.beginPath(); g.moveTo(x - u * 0.35, y);
  for (let i = 1; i <= 6; i++) g.lineTo(x - u * 0.35 + i * u * 0.12, y + Math.sin(t * 14 + i) * u * 0.1 * w); g.stroke(); g.restore();
}
function drawUrijipLines(e, u, now, toX, toY) {   // 689장 우리 집에 왜 왔니: 두 줄로 손잡고 마주 서서 앞으로 뒤로, 고른 아이는 앞으로 나와 가위바위보
  const t = now / 1000, g = ctx, lw = lineW(u), s = u * 1.8, ph = e[1], sway = ph === 0 ? Math.sin(t * 3) * 0.6 : 0;
  const row = (list, wy, cols, dir) => { const n = list.length; list.forEach(([id, nm], i) => { const wx = e[8] + (i - (n - 1) / 2) * 1.3 + (dir < 0 ? 0.6 : 0), out = e[4] === id ? 1.2 : 0, x = toX(wx), y = toY(wy + dir * (sway + out)); if (!onScreen(x, y, u * 4)) return; drawTailKid(g, x, y, s, lw, cols[i % cols.length], false, ph === 0 ? t : 0, i + (dir < 0 ? 5 : 0)); worldLabel(nm, x, y - s * 1.45, u * 0.55, "#f3ead8"); if (i < n - 1) { g.strokeStyle = "#f1c9a0"; g.lineWidth = s * 0.08; g.lineCap = "round"; g.beginPath(); g.moveTo(x + s * 0.25, y - s * 0.55); g.lineTo(toX(wx + 1.3) - s * 0.25, y - s * 0.55); g.stroke(); } }); };
  if (e[0] === 1) { row(e[3], e[9] - 2.0, ["#c86a4a", "#a05ac8", "#4aa0a0", "#c8a03a"], 1); row(e[2], e[9] + 1.6, ["#5a8ac8", "#6aa04a", "#d86a8a"], -1); }
  const x = toX(e[8]), y = toY(e[9] - 0.2);
  if (e[0] === 1) worldLabel(ph === 0 ? "♪ 우리 집에 왜 왔니, 왜 왔니~" : ph === 1 ? "♪ 무슨 꽃을 찾으러 왔느냐~" : "가위바위보!", x, y - u * 0.4, u * 0.75, "#ffe9a8");
  if (e[0] === 1 && e[5] && e[5][2] < 2.5) { const H = ["✌ 가위", "✊ 바위", "✋ 보"]; worldLabel(`${H[e[5][0]]} : ${H[e[5][1]]}`, x, y + u * 0.6, u * 0.7, "#f3ead8"); }
  if (e[0] === 3) worldLabel(e[6] === 1 ? "우리가 이겼다!" : e[6] === 0 ? "끌려갔다!" : "비김", toX(e[8]), toY(e[9]) - u * 3, u * 0.9, "#f3ead8");
}
function drawMantis(m, u, now, toX, toY) {   // 688장 사마귀: 풀줄기 끝에 앉아 앞다리를 모은 초록 사마귀, 세모난 머리가 보는 쪽 (등 뒤면 초록 테, 앞이면 붉은 테)
  const x = toX(m[0]), y = toY(m[1]); if (!onScreen(x, y, u * 3)) return;
  const g = ctx, lw = lineW(u), t = now / 1000, s = u * 0.9, a = m[2], sway = Math.sin(t * 1.3 + m[0]) * 0.06;
  g.save();
  g.strokeStyle = "rgba(255,255,255,0.18)"; g.lineWidth = lw * 0.4; g.setLineDash([u * 0.15, u * 0.15]);
  g.beginPath(); g.moveTo(x, y - s * 0.6); g.arc(x, y - s * 0.6, u * 1.6, a - 0.9, a + 0.9); g.closePath(); g.stroke(); g.setLineDash([]);   // 보는 쪽 (부채꼴)
  g.strokeStyle = "#5e8a2e"; g.lineWidth = lw * 0.6; g.beginPath(); g.moveTo(x, y); g.quadraticCurveTo(x + s * 0.1, y - s * 0.4, x + s * sway, y - s * 0.55); g.stroke();   // 풀줄기
  g.translate(x + s * sway, y - s * 0.6); g.rotate(a + Math.PI / 2);
  g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.35;
  g.fillStyle = "#7ab84a"; g.beginPath(); g.ellipse(0, s * 0.35, s * 0.12, s * 0.42, 0, 0, TAU); g.fill(); g.stroke();   // 배
  g.fillStyle = "#8acb52"; g.beginPath(); g.ellipse(0, -s * 0.05, s * 0.06, s * 0.22, 0, 0, TAU); g.fill(); g.stroke();   // 가슴
  g.strokeStyle = "#4a7a2a"; g.lineWidth = s * 0.07; g.lineCap = "round";
  for (const k of [-1, 1]) { g.beginPath(); g.moveTo(k * s * 0.04, -s * 0.1); g.lineTo(k * s * 0.18, -s * 0.32); g.lineTo(k * s * 0.08, -s * 0.42 + Math.sin(t * 3) * s * 0.02); g.stroke(); }   // 모은 앞다리 (낫)
  for (const k of [-1, 1]) for (const yy of [0.15, 0.35]) { g.lineWidth = s * 0.04; g.beginPath(); g.moveTo(k * s * 0.08, yy * s); g.lineTo(k * s * 0.32, yy * s + s * 0.12); g.stroke(); }
  g.fillStyle = "#8acb52"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.3; g.beginPath(); g.moveTo(-s * 0.16, -s * 0.3); g.lineTo(s * 0.16, -s * 0.3); g.lineTo(0, -s * 0.48); g.closePath(); g.fill(); g.stroke();   // 세모 머리
  g.fillStyle = "#2a3a1a"; g.beginPath(); g.arc(-s * 0.11, -s * 0.33, s * 0.035, 0, TAU); g.arc(s * 0.11, -s * 0.33, s * 0.035, 0, TAU); g.fill();
  g.restore();
  if (S.pos && Math.hypot(S.pos.x - m[0], S.pos.y - m[1]) < 4) worldLabel(m[3] ? "등 뒤" : "앞이다!", x, y - u * 1.6, u * 0.6, m[3] ? "#b8f0a0" : "#ffb0a0");
}
function drawClapPartner(e, u, now, toX, toY) {   // 687장 쎄쎄쎄: 마주 앉은 이웃이 손뼉 장단을 보여 준다 (내 손 짝·마주 짝·무릎 탁), 내 손뼉엔 "짝!"
  const x = toX(e[1]), y = toY(e[2]); if (!onScreen(x, y, u * 4)) return;
  const g = ctx, lw = lineW(u), s = u * 2.0, cur = e[4], LY = ["아침", "바람", "찬바람에", "울고", "가는", "저기러기", "우리", "선생", "계실", "적에", "엽서", "한장"];
  drawTailKid(g, x, y, s, lw, "#d86a8a", false, 0, 4);
  const hand = (hx, hy) => { g.fillStyle = "#f1c9a0"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.35; g.beginPath(); g.arc(hx, hy, s * 0.1, 0, TAU); g.fill(); g.stroke(); };
  const cy = y - s * 0.62;
  if (cur === 0) { hand(x - s * 0.03, cy - s * 0.08); hand(x + s * 0.03, cy - s * 0.08); }   // 내 손 짝
  else if (cur === 1) { hand(x - s * 0.5, cy - s * 0.18); hand(x - s * 0.5, cy + s * 0.08); }   // 마주 짝 (내 쪽으로 쭉)
  else if (cur === 2) { hand(x - s * 0.18, y - s * 0.12); hand(x + s * 0.18, y - s * 0.12); }   // 무릎 탁
  else { hand(x - s * 0.3, cy); hand(x + s * 0.3, cy); }
  if (cur >= 0) worldLabel(["짝!", "마주 짝!", "탁!"][cur], x, y - s * 1.55, u * 0.8, ["#ffe066", "#ffb0c8", "#cfe9ff"][cur]);
  if (e[0] === 1 && e[11] >= 0) worldLabel(`♪ ${LY[e[11]]}`, x, y - s * 1.95, u * 0.7, "#f3ead8");
  if (e[0] === 1) worldLabel(e[3] === 0 ? `잘 봐! ${e[5]}박` : `내 차례 ${e[6]}/${e[5]}`, x, y + u * 0.9, u * 0.7, e[3] === 1 ? "#ffe066" : "#f3ead8");
  if (e[0] === 1 && e[9] >= 0 && e[10] < 0.45 && S.pos) worldLabel(["짝!", "마주 짝!", "탁!"][e[9]], toX(S.pos.x), toY(S.pos.y) - u * 2.6, u * 0.8, "#ffe066");
  if (e[0] === 3) worldLabel(e[7] === 1 ? `끝까지 불렀다! ${e[5]}박` : "꿀밤 콩!", x, y - s * 1.55, u * 0.85, "#f3ead8");
}
function drawTaekkyeonFoe(e, u, now, toX, toY) {   // 685장 택견 상대: 흰 바지저고리로 으쓱으쓱 품을 밟다 "이크!" 하고 발을 든다 (높은 발·낮은 발)
  const x = toX(e[1]), y = toY(e[2]); if (!onScreen(x, y, u * 5)) return;
  const g = ctx, lw = lineW(u), t = now / 1000, s = u * 2.5, on = e[0] === 1, atk = on ? e[5] : -1;
  const step = on && atk < 0 ? Math.sin(t * 5) : 0, bx = x + step * s * 0.12;
  g.save();
  if (atk >= 0) {   // 든 발: 얼마나 들었나(0~1)
    const up = Math.min(1, 1 - e[6] / Math.max(0.1, e[12])), fy = atk === 0 ? y - s * (0.3 + up * 0.85) : y - s * (0.08 + up * 0.1), fx = bx - s * (0.2 + up * 0.55);
    g.strokeStyle = THEME.ink; g.lineWidth = s * 0.16; g.lineCap = "round"; g.beginPath(); g.moveTo(bx, y - s * 0.4); g.quadraticCurveTo(bx - s * 0.1, (y - s * 0.4 + fy) / 2 + s * 0.1, fx, fy); g.stroke();
    g.strokeStyle = "#f2efe6"; g.lineWidth = s * 0.11; g.beginPath(); g.moveTo(bx, y - s * 0.4); g.quadraticCurveTo(bx - s * 0.1, (y - s * 0.4 + fy) / 2 + s * 0.1, fx, fy); g.stroke();
    g.fillStyle = "#5a4630"; g.beginPath(); g.ellipse(fx - s * 0.04, fy, s * 0.1, s * 0.06, 0, 0, TAU); g.fill();   // 짚신
  }
  drawTailKid(g, bx, y, s, lw, "#f2efe6", false, on ? t * 0.6 : 0, 3);
  g.strokeStyle = "#7a5a9a"; g.lineWidth = s * 0.05; g.beginPath(); g.moveTo(bx - s * 0.26, y - s * 0.45); g.lineTo(bx + s * 0.26, y - s * 0.45); g.stroke();   // 허리띠
  g.restore();
  const head = y - s * 1.6;
  if (on) worldLabel(`나 ${e[3]} : ${e[4]} ${S.me.tkg ? "상대" : ""}`, x, y + u * 0.9, u * 0.7, "#f3ead8");
  if (atk >= 0) worldLabel(atk === 0 ? "이크! ▲ 높은 발" : "에크! ▼ 낮은 발", x, head, u * 0.85, atk === 0 ? "#ffd0a8" : "#cfe9ff");
  else if (on && e[8] > 0) worldLabel("빈틈! 곁치기", x, head, u * 0.85, "#ffe066");
  else if (on) worldLabel("으쓱으쓱…", x, head, u * 0.7, "#f3ead8");
  if (e[0] === 3) worldLabel(e[9] === 1 ? `이겼다! ${e[3]}:${e[4]}` : `졌다 ${e[3]}:${e[4]}`, x, head, u * 0.9, "#f3ead8");
}
function drawBeetle(g, x, y, s, a, t) {   // 물방개 한 마리 (위에서 본 모습, a 쪽으로 헤엄)
  g.save(); g.translate(x, y); g.rotate(a + Math.PI / 2);
  const row = Math.sin(t * 16) * 0.5;
  g.strokeStyle = "#1a1a10"; g.lineWidth = s * 0.08; g.lineCap = "round";
  for (const k of [-1, 1]) { g.beginPath(); g.moveTo(k * s * 0.25, s * 0.2); g.lineTo(k * s * (0.7 + row * 0.15), s * (0.55 - row * 0.25)); g.stroke(); }   // 노 젓는 뒷다리
  g.fillStyle = "#c9a83a"; g.beginPath(); g.ellipse(0, 0, s * 0.34, s * 0.5, 0, 0, TAU); g.fill();
  g.fillStyle = "#2e3a22"; g.beginPath(); g.ellipse(0, s * 0.02, s * 0.27, s * 0.43, 0, 0, TAU); g.fill();
  g.fillStyle = "rgba(255,255,255,0.45)"; g.beginPath(); g.ellipse(-s * 0.1, -s * 0.08, s * 0.05, s * 0.16, 0.3, 0, TAU); g.fill();
  g.restore();
}
function drawBeetleBowl(m, x, y, u, now) {   // 684장 물방개 놀이: 물 담은 토기, 가장자리 네 칸(북·동·남·서), 헤엄치는 물방개 / 잡을 땐 물낯 동그라미
  if (!onScreen(x, y, u * 3)) return;
  const g = ctx, lw = lineW(u), t = now / 1000;
  if (!m[4] && !m[5]) { g.strokeStyle = "rgba(220,240,255,0.7)"; g.lineWidth = lw * 0.4; for (let k = 0; k < 3; k++) { const r = ((t * 0.6 + k / 3) % 1) * u * 1.2; g.globalAlpha = 1 - r / (u * 1.2); g.beginPath(); g.ellipse(x - u * 0.6, y - u * 0.2, r, r * 0.45, 0, 0, TAU); g.stroke(); } g.globalAlpha = 1; return; }
  const R = u * 1.6, ry = 0.62, names = ["북", "동", "남", "서"];
  g.save();
  g.fillStyle = "rgba(0,0,0,0.2)"; g.beginPath(); g.ellipse(x, y + R * ry * 0.35, R * 1.15, R * ry * 1.05, 0, 0, TAU); g.fill();
  g.fillStyle = "#a0603a"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.5; g.beginPath(); g.ellipse(x, y + R * 0.12, R * 1.12, R * ry * 1.12, 0, 0, Math.PI); g.lineTo(x - R * 1.12, y); g.ellipse(x, y, R * 1.12, R * ry * 1.12, 0, Math.PI, TAU); g.fill(); g.stroke();   // 토기 몸
  g.fillStyle = "#5e8fa8"; g.beginPath(); g.ellipse(x, y, R, R * ry, 0, 0, TAU); g.fill(); g.stroke();   // 물
  const my = m[4] ? m[4][0] : m[5][2], got = m[4] ? m[4][4] : m[5][1];
  for (let k = 0; k < 4; k++) {   // 칸 나눔 (대각선 막대) + 칸 이름
    const a = -Math.PI / 4 + k * Math.PI / 2; g.strokeStyle = "#e8d8b0"; g.lineWidth = lw * 0.6; g.beginPath(); g.moveTo(x + Math.cos(a) * R * 0.72, y + Math.sin(a) * R * ry * 0.72); g.lineTo(x + Math.cos(a) * R, y + Math.sin(a) * R * ry); g.stroke();
    const c = -Math.PI / 2 + k * Math.PI / 2, cx = x + Math.cos(c) * R * 0.86, cy = y + Math.sin(c) * R * ry * 0.86;
    if (k === my) { g.fillStyle = "rgba(255,220,90,0.45)"; g.beginPath(); g.ellipse(cx, cy, R * 0.2, R * ry * 0.2, 0, 0, TAU); g.fill(); }
    if (k === got) { g.strokeStyle = k === my ? "#ffe066" : "#ff8a6a"; g.lineWidth = lw * 0.6; g.beginPath(); g.ellipse(cx, cy, R * 0.24, R * ry * 0.24, 0, 0, TAU); g.stroke(); }
  }
  g.restore();
  const bx = m[4] ? m[4][1] : Math.cos(-Math.PI / 2 + m[5][1] * Math.PI / 2), by = m[4] ? m[4][2] : Math.sin(-Math.PI / 2 + m[5][1] * Math.PI / 2);
  const B0 = S._mbgPrev || (S._mbgPrev = { x: bx, y: by, a: 0 }); if (Math.hypot(bx - B0.x, by - B0.y) > 0.002) { B0.a = Math.atan2((by - B0.y) * ry, bx - B0.x); B0.x = bx; B0.y = by; }
  drawBeetle(ctx, x + bx * R * 0.82, y + by * R * ry * 0.82, u * 0.45, B0.a, m[4] ? t : 0);
  for (let k = 0; k < 4; k++) { const c = -Math.PI / 2 + k * Math.PI / 2; worldLabel(names[k], x + Math.cos(c) * R * 1.35, y + Math.sin(c) * R * ry * 1.5 + u * 0.15, u * 0.55, k === my ? "#ffe066" : "#f3ead8"); }
  if (m[5]) worldLabel(m[5][0] ? "맞혔다!" : "아깝다!", x, y - R * 1.1, u * 0.85, m[5][0] ? "#ffe066" : "#f3ead8");
}
function drawGateKids(e, u, now, toX, toY) {   // 683장 동대문 놀이: 나란히 마주 선 두 아이가 손을 높이 맞잡은 문(∩), 노래 끝에 팔이 툭
  const x = toX(e[1]), y = toY(e[2]); if (!onScreen(x, y, u * 5)) return;
  const g = ctx, lw = lineW(u), t = now / 1000, s = u * 1.9, ph = e[3], shut = ph === 4, dx = u * 1.25;
  const xa = x - dx, xb = x + dx;   // 왼쪽·오른쪽 아이 (문 길은 위아래)
  g.save();
  g.fillStyle = shut ? "rgba(120,90,60,0.12)" : ph === 3 ? "rgba(230,120,60,0.22)" : "rgba(250,230,160,0.2)"; g.beginPath(); g.ellipse(x, y, dx * 0.9, u * 0.8, 0, 0, TAU); g.fill();
  g.strokeStyle = "rgba(90,70,40,0.35)"; g.setLineDash([u * 0.25, u * 0.2]); g.lineWidth = lw * 0.4; g.beginPath(); g.moveTo(x, y - u * 2.4); g.lineTo(x, y + u * 2.4); g.stroke(); g.setLineDash([]);   // 지나가는 길
  const swing = ph === 3 ? Math.sin(t * 14) * s * 0.05 : 0, hy = shut ? y - s * 0.75 : y - s * 1.75 + swing, sh = y - s * 0.72;
  drawTailKid(g, xa, y, s, lw, "#5a8ac8", false, 0, 1);
  drawTailKid(g, xb, y, s, lw, "#c8a03a", false, 0, 2);
  for (const [cx, sd] of [[xa, 1], [xb, -1]]) {   // 어깨에서 가운데 손까지 둥근 팔
    const ex = x - sd * s * 0.06, mx = cx + sd * s * 0.1, my = shut ? sh : hy - s * 0.05;
    g.strokeStyle = THEME.ink; g.lineWidth = s * 0.16; g.lineCap = "round"; g.beginPath(); g.moveTo(cx + sd * s * 0.18, sh); g.quadraticCurveTo(mx, my, ex, hy); g.stroke();
    g.strokeStyle = "#f1c9a0"; g.lineWidth = s * 0.1; g.beginPath(); g.moveTo(cx + sd * s * 0.18, sh); g.quadraticCurveTo(mx, my, ex, hy); g.stroke();
  }
  g.fillStyle = "#f1c9a0"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.3; g.beginPath(); g.arc(x, hy, s * 0.1, 0, TAU); g.fill(); g.stroke();   // 맞잡은 손
  g.restore();
  const L = ["동동 동대문을 열어라 ♪", "남남 남대문을 열어라 ♪", "열두 시가 되면은…", "열두 시가 되면은…", "문을 닫는다!"];
  if (e[0] === 1) worldLabel(L[ph] || "", x, y - s * 2.3, u * 0.85, ph >= 3 ? "#ffd0a8" : "#f3ead8");
  if (e[0] === 1) worldLabel(`${e[4]}/${e[5]} · ${Math.ceil(e[6])}초`, x, y + u * 1.0, u * 0.7, "#f3ead8");
  if (e[0] === 3) worldLabel(e[7] === 1 ? "이겼다!" : e[7] === 0 ? "갇혔다!" : `${e[4]}번`, x, y - s * 2.3, u * 0.9, "#f3ead8");
}
function drawHoopoe(f, u, now, toX, toY) {   // 682장 후투티: 밭 흙을 긴 부리로 쿡쿡, 오렌지 머리깃을 접었다 폈다, 얼룩 날개
  const t = now / 1000, wx = f[0] + Math.sin(t * 0.3 + f[0]) * 1.2, x = toX(wx), y = toY(f[1] + 0.6); if (!onScreen(x, y, u * 3)) return;
  const g = ctx, lw = lineW(u), s = u * 1.3, peck = Math.max(0, Math.sin(t * 5)) ** 3, fan = (t * 0.4 + f[0]) % 1 < 0.2 ? 1 : 0, dir = Math.cos(t * 0.3 + f[0]) > 0 ? 1 : -1;
  g.save(); g.translate(x, y); g.scale(dir, 1);
  g.fillStyle = "rgba(0,0,0,0.18)"; g.beginPath(); g.ellipse(0, 0, s * 0.45, s * 0.12, 0, 0, TAU); g.fill();
  g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.4;
  g.fillStyle = "#d9a070"; g.beginPath(); g.ellipse(0, -s * 0.35, s * 0.36, s * 0.22, -0.15, 0, TAU); g.fill(); g.stroke();   // 살굿빛 몸
  for (let k = 0; k < 4; k++) { g.fillStyle = k % 2 ? "#f4efe2" : "#1e1a16"; g.beginPath(); g.ellipse(s * 0.05 + k * s * 0.08, -s * 0.36, s * 0.05, s * 0.15, 0.5, 0, TAU); g.fill(); }   // 흑백 줄무늬 날개
  g.fillStyle = "#1e1a16"; g.beginPath(); g.moveTo(s * 0.32, -s * 0.38); g.lineTo(s * 0.62, -s * 0.3); g.lineTo(s * 0.32, -s * 0.28); g.fill();   // 꽁지
  const hx = -s * 0.32, hy = -s * 0.55 + peck * s * 0.35;
  g.fillStyle = "#d9a070"; g.beginPath(); g.arc(hx, hy, s * 0.16, 0, TAU); g.fill(); g.stroke();   // 머리
  if (fan) for (let k = 0; k < 7; k++) { const a = -Math.PI * 0.95 + k * 0.17; g.fillStyle = "#e88a3a"; g.beginPath(); g.ellipse(hx + Math.cos(a) * s * 0.28, hy + Math.sin(a) * s * 0.28, s * 0.05, s * 0.14, a + Math.PI / 2, 0, TAU); g.fill(); g.fillStyle = "#1e1a16"; g.beginPath(); g.arc(hx + Math.cos(a) * s * 0.4, hy + Math.sin(a) * s * 0.4, s * 0.03, 0, TAU); g.fill(); }   // 부채 머리깃
  else { g.fillStyle = "#e88a3a"; g.beginPath(); g.moveTo(hx + s * 0.05, hy - s * 0.1); g.quadraticCurveTo(hx + s * 0.35, hy - s * 0.25, hx + s * 0.4, hy - s * 0.05); g.lineTo(hx + s * 0.1, hy); g.fill(); g.stroke(); }   // 접은 머리깃
  g.strokeStyle = "#1e1a16"; g.lineWidth = s * 0.05; g.lineCap = "round"; g.beginPath(); g.moveTo(hx - s * 0.14, hy); g.quadraticCurveTo(hx - s * 0.35, hy + s * 0.05, hx - s * 0.5, hy + s * 0.18); g.stroke();   // 긴 굽은 부리
  g.fillStyle = "#111"; g.beginPath(); g.arc(hx - s * 0.05, hy - s * 0.03, s * 0.03, 0, TAU); g.fill();
  g.strokeStyle = "#4a3a2a"; g.lineWidth = s * 0.04; g.beginPath(); g.moveTo(-s * 0.05, -s * 0.15); g.lineTo(-s * 0.07, 0); g.moveTo(s * 0.08, -s * 0.15); g.lineTo(s * 0.08, 0); g.stroke();
  g.restore();
  if (fan) worldLabel("훗훗훗", x, y - s * 1.3, u * 0.75, "#f3ead8");
}
function drawNightjarNest(e, u, now, toX, toY) {   // 681장 쏙독새: 맨땅에 가랑잎 빛 어미가 납작 엎드려 알(새끼)을 품는다. 밤엔 불빛에 눈이 빨갛게
  const x = toX(e[0]), y = toY(e[1]); if (!onScreen(x, y, u * 4)) return;
  const g = ctx, lw = lineW(u), t = now / 1000, s = u * 1.1, night = e[3];
  g.save();
  g.fillStyle = "rgba(120,96,60,0.35)"; g.beginPath(); g.ellipse(x, y, s * 0.9, s * 0.4, 0, 0, TAU); g.fill();   // 맨땅
  for (let k = 0; k < 5; k++) { g.fillStyle = ["#8a7454", "#a08a64", "#6e5a3c"][k % 3]; g.beginPath(); g.ellipse(x + (hash(k, 681) - 0.5) * s * 1.4, y + (hash(k, 682) - 0.5) * s * 0.5, s * 0.12, s * 0.07, k, 0, TAU); g.fill(); }   // 마른 잎 부스러기
  if (e[2] === 1) for (const dx of [-0.32, 0.3]) { g.fillStyle = "#e9e2cf"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.35; g.beginPath(); g.ellipse(x + dx * s, y + s * 0.15, s * 0.16, s * 0.11, 0.3, 0, TAU); g.fill(); g.stroke(); g.fillStyle = "#8a7a5c"; for (let k = 0; k < 4; k++) { g.beginPath(); g.arc(x + dx * s + (k - 1.5) * s * 0.06, y + s * 0.13 + (k % 2) * s * 0.05, s * 0.022, 0, TAU); g.fill(); } }   // 얼룩 알 둘
  else for (const dx of [-0.38, 0.38]) { const b = Math.sin(t * 3 + dx) * s * 0.02; g.fillStyle = "#c8b48a"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.35; g.beginPath(); g.arc(x + dx * s, y + s * 0.12 - b, s * 0.14, 0, TAU); g.fill(); g.stroke(); }   // 솜털 새끼
  g.fillStyle = "#7a6446"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.45; g.beginPath(); g.ellipse(x, y - s * 0.1, s * 0.55, s * 0.24, 0, 0, TAU); g.fill(); g.stroke();   // 납작 엎드린 어미
  g.strokeStyle = "#4a3a26"; g.lineWidth = s * 0.03; for (let k = 0; k < 6; k++) { g.beginPath(); g.moveTo(x - s * 0.4 + k * s * 0.15, y - s * 0.22); g.lineTo(x - s * 0.33 + k * s * 0.15, y - s * 0.02); g.stroke(); }   // 가랑잎 무늬
  g.fillStyle = "#7a6446"; g.beginPath(); g.ellipse(x - s * 0.5, y - s * 0.2, s * 0.17, s * 0.14, 0, 0, TAU); g.fill(); g.stroke();   // 머리
  g.fillStyle = "#1a140c"; g.beginPath(); g.arc(x - s * 0.56, y - s * 0.24, s * 0.03, 0, TAU); g.fill();
  g.restore();
}
function drawNightjarEyes(e, u, now, toX, toY) {   // 681장 밤: 어둠 위에 빨갛게 빛나는 쏙독새 눈과 울음 (하늘 층)
  const x = toX(e[0]), y = toY(e[1]), s = u * 1.1, t = now / 1000; if (!onScreen(x, y, u * 4)) return;
  const g = ctx;
  if (Math.sin(t * 0.9) > -0.95) { g.save(); g.fillStyle = "#ff3a2a"; g.shadowColor = "#ff5a3a"; g.shadowBlur = s * 0.5; g.beginPath(); g.arc(x - s * 0.56, y - s * 0.24, s * 0.06, 0, TAU); g.fill(); g.restore(); }
  if (Math.floor(t / 2.2) % 3 !== 2) worldLabel("쏙독쏙독쏙독", x, y - s * 1.3, u * 0.8, "#f3ead8");
}
function drawBlueRoller(e, u, now, toX, toY) {   // 680장 파랑새: 우듬지에 앉은 청록빛 새(붉은 부리·발). 지켜보면 공중제비를 돌며 날벌레를 낚아챈다
  const tx = toX(e[0]) + u * 0.5, ty = toY(e[1]) - u * 5.6; if (!onScreen(tx, ty, u * 6)) return;
  const g = ctx, lw = lineW(u), t = now / 1000, s = u * 0.95;
  let x = tx, y = ty, fly = false;
  const ph = e[5] ? (t * 0.6) % 1 : ((t * 0.08) % 1 > 0.85 ? ((t * 0.08) % 1 - 0.85) / 0.15 : -1);   // 지켜볼 땐 자주, 아니면 가끔 날아오른다
  if (ph >= 0) { const a = ph * TAU; x = tx + Math.sin(a) * u * 1.8; y = ty - u * 1.2 - (1 - Math.cos(a)) * u * 1.4; fly = true; }
  g.save(); g.translate(x, y);
  g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.45;
  if (fly) { const f = Math.sin(t * 22) * 0.6; for (const sd of [-1, 1]) { g.fillStyle = "#2a6fb0"; g.beginPath(); g.moveTo(0, -s * 0.3); g.quadraticCurveTo(sd * s * 0.7, -s * (0.9 + f), sd * s * 1.2, -s * (0.4 + f)); g.lineTo(sd * s * 0.3, -s * 0.15); g.closePath(); g.fill(); g.stroke(); g.fillStyle = "#cfe6f6"; g.beginPath(); g.arc(sd * s * 0.75, -s * (0.55 + f * 0.8), s * 0.09, 0, TAU); g.fill(); } }   // 날개 흰 점
  g.fillStyle = "#2c8a8a"; g.beginPath(); g.ellipse(0, -s * 0.3, s * 0.42, s * 0.28, -0.25, 0, TAU); g.fill(); g.stroke();   // 청록 몸
  if (!fly) { g.fillStyle = "#1f5aa0"; g.beginPath(); g.ellipse(s * 0.12, -s * 0.28, s * 0.3, s * 0.16, -0.3, 0, TAU); g.fill(); g.stroke(); g.fillStyle = "#1f5aa0"; g.beginPath(); g.moveTo(s * 0.35, -s * 0.2); g.lineTo(s * 0.75, s * 0.05); g.lineTo(s * 0.6, s * 0.1); g.closePath(); g.fill(); g.stroke(); }   // 접은 날개·꽁지
  g.fillStyle = "#3a3a44"; g.beginPath(); g.arc(-s * 0.38, -s * 0.52, s * 0.2, 0, TAU); g.fill(); g.stroke();   // 거무스름한 머리
  g.fillStyle = "#e0402a"; g.beginPath(); g.moveTo(-s * 0.52, -s * 0.58); g.lineTo(-s * 0.8, -s * 0.5); g.lineTo(-s * 0.52, -s * 0.44); g.closePath(); g.fill(); g.stroke();   // 붉은 부리
  g.fillStyle = "#fff"; g.beginPath(); g.arc(-s * 0.42, -s * 0.56, s * 0.05, 0, TAU); g.fill(); g.fillStyle = "#111"; g.beginPath(); g.arc(-s * 0.43, -s * 0.56, s * 0.025, 0, TAU); g.fill();
  if (!fly) { g.strokeStyle = "#e0402a"; g.lineWidth = s * 0.06; g.beginPath(); g.moveTo(-s * 0.05, -s * 0.05); g.lineTo(-s * 0.08, s * 0.1); g.moveTo(s * 0.08, -s * 0.05); g.lineTo(s * 0.06, s * 0.1); g.stroke(); }   // 붉은 발
  g.restore();
  if (e[5] && fly && ph > 0.4 && ph < 0.6) worldLabel("휙!", x, y - s * 1.4, u * 0.7, "#cfe6f6");
}
function drawRivalKite(e, u, now, toX, toY) {   // 679장 연싸움: 이웃 손에서 오른 방패연이 내 연줄에 걸려 맞선다. 내리꽂으면 아래로, 솟구치면 위로
  const g = ctx, lw = lineW(u), t = now / 1000, h = e[10] || 12, px = toX(S.pos.x), py = toY(S.pos.y);
  const mkx = px + u * (2 + h * 0.12), mky = py - u * (2.5 + h * 0.28);   // 내 연 (characters.js 와 같은 자리)
  const cue = e[7], dy = cue === 1 ? u * 1.2 * Math.min(1, (3 - e[8]) * 2) : cue === 2 ? -u * 1.2 * Math.min(1, (3 - e[8]) * 2) : Math.sin(t * 1.3) * u * 0.3;
  const kx = mkx + u * 1.3 + Math.sin(t * 2.1) * u * 0.2, ky = mky - u * 0.4 + dy, hx = toX(e[2]) - u * 0.3, hy = toY(e[3]) - u * 1.1;
  g.save();
  g.strokeStyle = "rgba(250,245,230,0.85)"; g.lineWidth = Math.max(1, u * 0.03); g.beginPath(); g.moveTo(hx, hy); g.quadraticCurveTo((hx + kx) / 2 - u * 0.8, (hy + ky) / 2 + u * 1.0, kx, ky); g.stroke();   // 이웃 연줄
  const kw = u * 0.6, kh = u * 0.78;
  inked(g, "#f4efe2", lw, (c) => c.rect(kx - kw, ky - kh, kw * 2, kh * 2));   // 방패연
  g.fillStyle = "#3a62a8"; g.beginPath(); g.arc(kx, ky, u * 0.26, 0, TAU); g.fill();   // 방구멍 둘레 태극 빛
  g.fillStyle = "#f4efe2"; g.beginPath(); g.arc(kx, ky, u * 0.14, 0, TAU); g.fill();
  g.fillStyle = "#d8302a"; g.beginPath(); g.moveTo(kx - kw, ky - kh); g.lineTo(kx + kw, ky - kh); g.lineTo(kx + kw, ky - kh * 0.7); g.lineTo(kx - kw, ky - kh * 0.7); g.closePath(); g.fill();   // 머리 띠
  g.strokeStyle = "rgba(90,60,30,0.6)"; g.lineWidth = Math.max(1, u * 0.03); g.beginPath(); g.moveTo(kx - kw, ky - kh); g.lineTo(kx + kw, ky + kh); g.moveTo(kx + kw, ky - kh); g.lineTo(kx - kw, ky + kh); g.stroke();
  const mx = (mkx + kx) / 2, my = (mky + ky) / 2 + u * 0.6;   // 두 줄이 엇걸린 자리: 사각사각 불티
  g.fillStyle = "rgba(255,240,180,0.9)"; for (let k = 0; k < 4; k++) { const a = t * 9 + k * 1.6; g.beginPath(); g.arc(mx + Math.cos(a) * u * 0.25, my + Math.sin(a) * u * 0.15, u * 0.05, 0, TAU); g.fill(); }
  g.restore();
  if (cue) worldLabel(cue === 1 ? "내리꽂는다! 감아라" : "솟구친다! 풀어라", kx, ky - kh - u * 0.6, u * 0.85, "#ffe7a8");
  worldLabel(`연싸움 ${e[5]} : ${e[6]}`, px, py - u * 2.6, u, "#f3ead8");
}
function drawIceTagKid(wx, wy, u, now, toX, toY, kind, moving) {   // 678장 얼음땡 아이: 0 술래(빨간 머리띠), 1 같은 편, 2 얼어붙은 같은 편(파란 얼음 빛)
  const x = toX(wx), y = toY(wy); if (!onScreen(x, y, u * 4)) return;
  const g = ctx, lw = lineW(u), t = now / 1000, s = u * 2.1;
  g.save();
  if (kind === 2) { g.fillStyle = "rgba(170,215,255,0.45)"; g.strokeStyle = "rgba(120,180,240,0.9)"; g.lineWidth = lw * 0.6; g.beginPath(); g.ellipse(x, y - s * 0.6, s * 0.42, s * 0.75, 0, 0, TAU); g.fill(); g.stroke(); }
  drawTailKid(g, x, y, s, lw, kind === 0 ? "#c8503a" : "#5a8ac8", false, moving && kind !== 2 ? t : 0, kind);
  if (kind === 0) { g.strokeStyle = "#d62c24"; g.lineWidth = s * 0.06; g.beginPath(); g.arc(x, y - s * 1.12, s * 0.21, Math.PI * 1.05, Math.PI * 1.95); g.stroke(); }   // 술래 머리띠
  if (kind === 2) { g.strokeStyle = "#2a5a9a"; g.lineWidth = s * 0.05; g.lineCap = "round"; g.beginPath(); g.moveTo(x - s * 0.2, y - s * 0.75); g.lineTo(x + s * 0.2, y - s * 0.45); g.moveTo(x + s * 0.2, y - s * 0.75); g.lineTo(x - s * 0.2, y - s * 0.45); g.stroke(); }   // X 로 모은 팔
  g.restore();
  worldLabel(kind === 0 ? "술래" : kind === 2 ? "얼음!" : "우리 편", x, y - s * 1.55, u * 0.8, kind === 2 ? "#cfe9ff" : "#f3ead8");
}
function drawPortulacaPatch(wx, wy, u, toX, toY, now, seeds) {   // 677장 채송화 풀밭: 볕 바른 땅에 낮게 깔린 다육 잎과 알록달록 홑꽃
  const x = toX(wx), y = toY(wy); if (!onScreen(x, y, u * 4)) return;
  const open = !(S.wx && (S.wx.w === "rain" || S.wx.w === "storm" || S.wx.w === "cloudy")) && ((S.snaps[S.snaps.length - 1] || {}).dark || 0) < 0.4;
  for (let k = 0; k < 22; k++) { const a = hash(k, 677) * TAU, r = Math.sqrt(hash(k, 678)) * u * 2.4; drawPortulaca(ctx, x + Math.cos(a) * r, y + Math.sin(a) * r * 0.55, u * 0.9, lineW(u), k, open, seeds && k % 4 === 0); }
}
function drawPortulaca(g, x, y, s, lw, k, open, pod) {   // 채송화 한 포기: 솔잎 같은 통통한 잎, 꽃은 해가 나면 활짝, 흐리면 오므림
  const cols = ["#e8304a", "#f7c531", "#f27bb0", "#f08a2a", "#fbf5e6", "#c2306a"], c = cols[k % cols.length];
  g.strokeStyle = "#5e8a2e"; g.lineWidth = s * 0.07; g.lineCap = "round";
  for (let i = 0; i < 5; i++) { const a = -Math.PI / 2 + (i - 2) * 0.55; g.beginPath(); g.moveTo(x, y); g.lineTo(x + Math.cos(a) * s * 0.32, y + Math.sin(a) * s * 0.2); g.stroke(); }
  g.strokeStyle = "#9a3a2a"; g.lineWidth = s * 0.04; g.beginPath(); g.moveTo(x, y); g.lineTo(x, y - s * 0.22); g.stroke();   // 붉은 줄기
  const fy = y - s * 0.25;
  if (open) { g.fillStyle = c; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.3; for (let i = 0; i < 5; i++) { const a = i / 5 * TAU + k; g.beginPath(); g.ellipse(x + Math.cos(a) * s * 0.09, fy + Math.sin(a) * s * 0.06, s * 0.08, s * 0.055, a, 0, TAU); g.fill(); g.stroke(); } g.fillStyle = "#f4d23a"; g.beginPath(); g.arc(x, fy, s * 0.04, 0, TAU); g.fill(); }
  else { g.fillStyle = c; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.3; g.beginPath(); g.ellipse(x, fy, s * 0.04, s * 0.08, 0, 0, TAU); g.fill(); g.stroke(); }   // 오므린 꽃봉
  if (pod) { g.fillStyle = "#b8c070"; g.beginPath(); g.arc(x + s * 0.12, y - s * 0.12, s * 0.04, 0, TAU); g.fill(); }
}
function drawTrifoliate(wx, wy, u, toX, toY, grow, fruit, sz) {   // 671장 탱자나무: 초록 가지에 길쭉한 가시, 세 쪽 잎, 가을엔 노란 탱자 (grow 0~1 = 울타리 자람)
  const cx = toX(wx), cy = toY(wy); if (!onScreen(cx, cy, u * 4)) return;
  const g = ctx, lw = lineW(u), s = u * sz * (0.35 + 0.65 * grow);
  g.save();
  g.fillStyle = "rgba(40,60,30,0.2)"; g.beginPath(); g.ellipse(cx, cy, s * 1.1, s * 0.35, 0, 0, TAU); g.fill();
  g.strokeStyle = "#3f7a2a"; g.lineWidth = Math.max(1, s * 0.09); g.lineCap = "round";
  const br = [[-0.9, -1.4], [-0.4, -1.9], [0.2, -2.0], [0.8, -1.5], [0.05, -1.2]];
  for (const [bx, by] of br) { g.beginPath(); g.moveTo(cx, cy); g.quadraticCurveTo(cx + bx * s * 0.3, cy + by * s * 0.6, cx + bx * s, cy + by * s); g.stroke(); }
  g.strokeStyle = "#e8e4c8"; g.lineWidth = Math.max(0.8, s * 0.035);   // 가시
  for (const [bx, by] of br) for (let k = 1; k <= 3; k++) { const f = k / 4, x = cx + bx * s * f, y = cy + by * s * f, sd = k % 2 ? 1 : -1; g.beginPath(); g.moveTo(x, y); g.lineTo(x + sd * s * 0.22, y - s * 0.12); g.stroke(); }
  if (grow > 0.3) for (let i = 0; i < 9; i++) { const [bx, by] = br[i % 5], f = 0.55 + (i % 3) * 0.2, x = cx + bx * s * f + (i % 2 ? 1 : -1) * s * 0.12, y = cy + by * s * f;   // 세 쪽 잎
    g.fillStyle = i % 2 ? "#4c8a35" : "#5f9c40"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.3;
    for (let j = -1; j <= 1; j++) { g.beginPath(); g.ellipse(x + j * s * 0.1, y - Math.abs(j) * -s * 0.03, s * 0.09, s * 0.16, j * 0.7, 0, TAU); g.fill(); g.stroke(); } }
  if (fruit) for (let i = 0; i < (sz > 1 ? 7 : 1); i++) { const [bx, by] = br[(i * 2) % 5], f = 0.7 + (i % 2) * 0.2, x = cx + bx * s * f, y = cy + by * s * f + s * 0.12;
    g.fillStyle = "#f0c832"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.35; g.beginPath(); g.arc(x, y, Math.max(2, s * 0.17), 0, TAU); g.fill(); g.stroke();
    g.fillStyle = "rgba(255,255,220,0.6)"; g.beginPath(); g.arc(x - s * 0.05, y - s * 0.05, Math.max(0.8, s * 0.05), 0, TAU); g.fill(); }
  g.restore();
}
function drawTinyBird(g, x, y, s, lw, body, t, k, fly) {   // 작은 새 한 마리 (뱁새: 갈색 둥근 몸, 긴 꼬리 / 뻐꾸기: 회색, 배 가로줄)
  g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.35; g.fillStyle = body;
  if (fly) { const f = Math.sin(t * 14 + k) * 0.5; for (const sd of [-1, 1]) { g.beginPath(); g.moveTo(x, y); g.quadraticCurveTo(x + sd * s * 0.5, y - s * (0.5 + f), x + sd * s, y - s * (0.1 + f)); g.lineTo(x, y + s * 0.1); g.fill(); g.stroke(); } }
  g.beginPath(); g.ellipse(x, y, s * 0.42, s * 0.32, 0, 0, TAU); g.fill(); g.stroke();
  g.beginPath(); g.moveTo(x + s * 0.35, y - s * 0.05); g.lineTo(x + s * 0.95, y - s * 0.25); g.lineTo(x + s * 0.9, y + s * 0.05); g.closePath(); g.fill(); g.stroke();   // 꼬리
  g.beginPath(); g.arc(x - s * 0.35, y - s * 0.25, s * 0.22, 0, TAU); g.fill(); g.stroke();
  g.fillStyle = "#1b1208"; g.beginPath(); g.arc(x - s * 0.42, y - s * 0.3, Math.max(0.6, s * 0.05), 0, TAU); g.fill();
  g.fillStyle = "#e8b030"; g.beginPath(); g.moveTo(x - s * 0.55, y - s * 0.27); g.lineTo(x - s * 0.72, y - s * 0.22); g.lineTo(x - s * 0.55, y - s * 0.17); g.fill();
}
function drawBabsaeNest(e, u, now, toX, toY) {   // 670장 뱁새 둥지: 덤불 속 밥그릇 둥지, 철마다 알·새끼·큰 뻐꾸기 새끼
  const cx = toX(e[0]), cy = toY(e[1]); if (!onScreen(cx, cy, u * 6)) return;
  const g = ctx, lw = lineW(u), t = now / 1000, st = e[2], rm = e[5]; u = u * 1.5;
  g.save();
  g.fillStyle = "rgba(40,60,30,0.25)"; g.beginPath(); g.ellipse(cx, cy, u * 1.6, u * 0.55, 0, 0, TAU); g.fill();
  for (let i = 0; i < 22; i++) { const a = i * 2.39, r = 0.2 + (i % 5) * 0.25, x = cx + Math.cos(a) * u * r * 1.1, y = cy - u * 0.75 + Math.sin(a) * u * r * 0.55;   // 덤불
    if (Math.abs(x - cx) < u * 0.45 && y < cy - u * 0.7) continue;   // 둥지 자리는 비워 둔다
    g.fillStyle = i % 2 ? "#3f6e2c" : "#55883a"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.4; g.beginPath(); g.ellipse(x, y, u * 0.28, u * 0.18, a, 0, TAU); g.fill(); g.stroke(); }
  const nx = cx, ny = cy - u * 0.9;
  g.fillStyle = "#a8865a"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.5; g.beginPath(); g.ellipse(nx, ny, u * 0.5, u * 0.26, 0, 0, Math.PI); g.lineTo(nx - u * 0.5, ny); g.fill(); g.stroke();   // 둥지 그릇
  g.fillStyle = "#5a4430"; g.beginPath(); g.ellipse(nx, ny, u * 0.42, u * 0.13, 0, 0, TAU); g.fill();
  g.strokeStyle = "#c8a878"; g.lineWidth = u * 0.025; for (let k = 0; k < 6; k++) { g.beginPath(); g.moveTo(nx - u * 0.5 + k * u * 0.18, ny + u * 0.02); g.lineTo(nx - u * 0.38 + k * u * 0.16, ny + u * 0.2); g.stroke(); }
  if (st === 2) { for (let k = 0; k < 4; k++) { g.fillStyle = "#9cd0e8"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.3; g.beginPath(); g.ellipse(nx - u * 0.27 + k * u * 0.15, ny - u * 0.02, u * 0.065, u * 0.085, 0, 0, TAU); g.fill(); g.stroke(); }
    if (!rm) { g.fillStyle = "#e8dcc8"; g.beginPath(); g.ellipse(nx + u * 0.3, ny - u * 0.06, u * 0.1, u * 0.13, 0.2, 0, TAU); g.fill(); g.stroke(); g.fillStyle = "#7a5a3a"; for (let k = 0; k < 6; k++) { g.beginPath(); g.arc(nx + u * (0.27 + (k % 3) * 0.03), ny - u * (0.13 - (k >> 1) * 0.05), u * 0.015, 0, TAU); g.fill(); }
      drawTinyBird(g, cx - u * 1.2, cy - u * 1.7 + Math.sin(t) * u * 0.05, u * 0.55, lw, "#8a8e98", t, 0, false); } }   // 근처 가지의 뻐꾸기
  if (st === 3 || st === 4) {
    if (rm) { for (let k = 0; k < 4; k++) { const open = Math.sin(t * 6 + k) > 0.3; g.fillStyle = st === 3 ? "#e8a090" : "#8a6a4a"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.3; const x = nx - u * 0.27 + k * u * 0.17, y = ny - u * 0.08; g.beginPath(); g.arc(x, y, u * 0.08, 0, TAU); g.fill(); g.stroke(); if (open) { g.fillStyle = "#f5d020"; g.beginPath(); g.moveTo(x - u * 0.05, y - u * 0.06); g.lineTo(x, y - u * 0.2); g.lineTo(x + u * 0.05, y - u * 0.06); g.fill(); } } }
    else { const big = st === 3 ? 0.18 : 0.34; g.fillStyle = st === 3 ? "#e8a090" : "#7a7e88"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.4; g.beginPath(); g.ellipse(nx, ny - u * big * 0.6, u * big * 1.2, u * big, 0, 0, TAU); g.fill(); g.stroke();
      if (st === 4) { g.strokeStyle = "rgba(60,55,50,0.6)"; g.lineWidth = u * 0.025; for (let k = 0; k < 4; k++) { g.beginPath(); g.moveTo(nx - u * 0.2 + k * u * 0.12, ny - u * 0.05); g.lineTo(nx - u * 0.15 + k * u * 0.12, ny - u * 0.3); g.stroke(); } }   // 깃 줄무늬
      const hx = nx - u * big * 0.55, hy = ny - u * big * 1.1, gape = 0.12 + 0.1 * Math.max(0, Math.sin(t * 5));
      g.fillStyle = "#fff"; g.beginPath(); g.arc(hx, hy, u * 0.06, 0, TAU); g.fill(); g.fillStyle = "#1b1208"; g.beginPath(); g.arc(hx - u * 0.01, hy, u * 0.035, 0, TAU); g.fill();   // 눈
      g.fillStyle = "#f08a20"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.35; g.beginPath(); g.moveTo(hx - u * 0.05, hy + u * 0.06); g.lineTo(hx - u * 0.32, hy + u * 0.02 - u * gape); g.lineTo(hx - u * 0.12, hy + u * 0.12); g.lineTo(hx - u * 0.32, hy + u * 0.2 + u * gape * 0.5); g.closePath(); g.fill(); g.stroke();   // 쩍 벌린 주황 입
      if (st === 3) { g.fillStyle = "#9cd0e8"; g.beginPath(); g.ellipse(nx + u * 0.75, cy - u * 0.1, u * 0.065, u * 0.085, 0.8, 0, TAU); g.fill(); g.stroke(); }   // 밀려 떨어진 알
      if (st === 4) drawTinyBird(g, nx + u * 0.55, ny - u * 0.5 + Math.sin(t * 3) * u * 0.05, u * 0.32, lw, "#a8724a", t, 1, false); }   // 작은 뱁새 어미가 먹이를
  }
  if (st === 5) { const n = rm ? 4 : 1; for (let k = 0; k < n; k++) { const ph = (t * 0.25 + k * 0.23) % 1; drawTinyBird(g, nx + ph * u * 4 - u * 0.5 + k * u * 0.3, ny - ph * u * 3 - k * u * 0.2, u * (rm ? 0.3 : 0.55), lw, rm ? "#a8724a" : "#8a8e98", t, k, true); } }
  g.restore();
}
function drawTailKid(g, x, y, u, lw, body, cloth, t, k) {   // 꼬리잡기 아이 한 명 (작은 사람)
  const b = Math.abs(Math.sin(t * 9 + k)) * u * 0.08;
  g.fillStyle = "rgba(0,0,0,0.18)"; g.beginPath(); g.ellipse(x, y, u * 0.35, u * 0.12, 0, 0, TAU); g.fill();
  g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.45;
  g.fillStyle = body; g.beginPath(); g.ellipse(x, y - u * 0.55 - b, u * 0.28, u * 0.38, 0, 0, TAU); g.fill(); g.stroke();
  g.fillStyle = "#f1c9a0"; g.beginPath(); g.arc(x, y - u * 1.08 - b, u * 0.22, 0, TAU); g.fill(); g.stroke();
  g.fillStyle = "#2a1c12"; g.beginPath(); g.arc(x, y - u * 1.15 - b, u * 0.2, Math.PI, TAU); g.fill();
  if (cloth) { g.fillStyle = "#d62c24"; g.beginPath(); g.moveTo(x - u * 0.1, y - u * 0.4 - b); g.quadraticCurveTo(x - u * 0.45, y - u * 0.25 + Math.sin(t * 12) * u * 0.08, x - u * 0.55, y - u * 0.05); g.lineTo(x - u * 0.35, y - u * 0.05); g.quadraticCurveTo(x - u * 0.3, y - u * 0.25, x + u * 0.05, y - u * 0.35 - b); g.fill(); g.stroke(); }
}
function drawTailLineTrail(k) {   // 669장 내 줄: 지나온 자리를 따라 이웃들이 허리를 잡고 온다 (화면만)
  const tr = S._kkjTrail || (S._kkjTrail = []), last = tr[tr.length - 1];
  if (!last || Math.hypot(last.x - S.pos.x, last.y - S.pos.y) > 0.25) { tr.push({ x: S.pos.x, y: S.pos.y }); if (tr.length > 40) tr.shift(); }
}
function tailKids(k) {   // 669장 [x, y, 옷색, 꼬리 수건, 번호]: 맞은편 줄 넷(0 이 꼬리) + 내 뒤 허리 잡은 이웃
  const r = (S.balance || {})["kkj.r"] ?? 6, out = [], cols = ["#5a8ac8", "#c8a040", "#6aa858", "#a86ac0"];
  for (let i = 0; i < 4; i++) { const a = k[2] + k[3] * i * 0.2; out.push([k[0] + Math.cos(a) * r, k[1] + Math.sin(a) * r, cols[i], i === 0, i]); }
  const tr = S._kkjTrail || [];
  for (let j = 1; j <= Math.min(k[6], 3); j++) { const p = tr[Math.max(0, tr.length - 1 - j * 4)]; if (p && Math.hypot(p.x - S.pos.x, p.y - S.pos.y) > 0.8 * j) out.push([p.x, p.y, ["#b86a4a", "#7a9a5a", "#8a7ab8"][j - 1], false, j + 4]); }
  return out;
}
function drawTailGame(k, u, toX, toY) {   // 669장 꼬리잡기: 맞은편 줄이 도는 둘레와 남은 초
  const g = ctx, r = (S.balance || {})["kkj.r"] ?? 6;
  g.save();
  g.strokeStyle = "rgba(255,255,255,0.35)"; g.setLineDash([u * 0.3, u * 0.3]); g.lineWidth = u * 0.06; g.beginPath(); g.ellipse(toX(k[0]), toY(k[1]), Math.abs(toX(k[0] + r) - toX(k[0])), Math.abs(toY(k[1] + r) - toY(k[1])), 0, 0, TAU); g.stroke(); g.setLineDash([]);   // 도는 길
  g.restore();
}
function drawWildCherry(e, u, now, toX, toY) {   // 668장 산벚나무: 가로줄 진 붉은 껍질, 늦봄엔 연분홍 꽃과 흩날리는 꽃잎, 초여름엔 까만 버찌
  const cx = toX(e[0]), cy = toY(e[1]); if (!onScreen(cx, cy, u * 10)) return;
  const g = ctx, lw = lineW(u), t = now / 1000, st = e[2]; u = u * 1.5;
  g.save();
  g.fillStyle = st === 1 ? "rgba(250,200,215,0.35)" : "rgba(40,60,30,0.22)"; g.beginPath(); g.ellipse(cx, cy, u * 2.4, u * 0.75, 0, 0, TAU); g.fill();   // 그늘 (꽃철엔 떨어진 꽃잎)
  g.fillStyle = "#7a4a3e"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.7;
  g.beginPath(); g.moveTo(cx - u * 0.3, cy); g.quadraticCurveTo(cx - u * 0.15, cy - u * 1.1, cx - u * 0.08, cy - u * 2.1); g.lineTo(cx + u * 0.12, cy - u * 2.1); g.quadraticCurveTo(cx + u * 0.14, cy - u * 1.0, cx + u * 0.32, cy); g.closePath(); g.fill(); g.stroke();
  g.strokeStyle = "rgba(220,190,170,0.8)"; g.lineWidth = u * 0.035; for (let k = 0; k < 6; k++) { const y = cy - u * (0.2 + k * 0.3); g.beginPath(); g.moveTo(cx - u * 0.18, y); g.lineTo(cx + u * 0.16, y); g.stroke(); }   // 가로 껍질눈
  g.strokeStyle = "#5a3a2e"; g.lineWidth = u * 0.09; g.lineCap = "round";
  for (const [bx, by] of [[-1.7, -2.7], [-0.8, -3.4], [0.2, -3.7], [1.1, -3.3], [1.8, -2.6]]) { g.beginPath(); g.moveTo(cx, cy - u * 2.0); g.quadraticCurveTo(cx + bx * u * 0.4, cy + by * u * 0.75, cx + bx * u, cy + by * u); g.stroke(); }
  for (let i = 0; i < 46; i++) { const a = i * 2.39, r = 0.15 + (i % 7) * 0.27, x = cx + Math.cos(a) * u * r * 1.15, y = cy - u * 3.0 + Math.sin(a) * u * r * 0.58;
    if (st === 1) { g.fillStyle = i % 3 ? "#fbe0e8" : "#f5c4d4"; g.strokeStyle = "rgba(180,120,140,0.6)"; g.lineWidth = lw * 0.3; g.beginPath(); g.arc(x, y, u * 0.24, 0, TAU); g.fill(); g.stroke(); }
    else { g.fillStyle = i % 2 ? "#4c7d35" : "#5f9440"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.4; g.beginPath(); g.ellipse(x, y, u * 0.3, u * 0.16, a, 0, TAU); g.fill(); g.stroke(); } }
  if (st === 1) { g.fillStyle = "#f7d0dc"; for (let k = 0; k < 14; k++) { const ph = (t * 0.12 + k / 14) % 1, x = cx + Math.sin(k * 7.3 + t * 0.7) * u * 2.2 + ph * u * 0.8, y = cy - u * 3.2 + ph * u * 3.6; g.globalAlpha = 1 - ph * 0.6; g.beginPath(); g.ellipse(x, y, u * 0.07, u * 0.04, t * 2 + k, 0, TAU); g.fill(); } g.globalAlpha = 1; }   // 꽃비
  if (st === 2) { for (let i = 0; i < 22; i++) { const a = i * 1.9, r = 0.4 + (i % 4) * 0.42, x = cx + Math.cos(a) * u * r, y = cy - u * 2.75 + Math.sin(a) * u * r * 0.5;
      g.strokeStyle = "#4f7f34"; g.lineWidth = u * 0.025; g.beginPath(); g.moveTo(x, y - u * 0.22); g.lineTo(x, y); g.stroke();
      g.fillStyle = i % 3 ? "#3a0e1a" : "#6a1a2a"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.3; g.beginPath(); g.arc(x, y, u * 0.08, 0, TAU); g.fill(); g.stroke();
      g.fillStyle = "rgba(255,255,255,0.5)"; g.beginPath(); g.arc(x - u * 0.025, y - u * 0.025, u * 0.022, 0, TAU); g.fill(); } }
  g.restore();
}
function drawCherryPit(e, u, toX, toY) {   // 668장 뱉은 버찌 씨가 떨어진 자리
  const x = toX(e[8]), y = toY(e[9]); if (!onScreen(x, y, u * 3)) return;
  ctx.save(); ctx.fillStyle = "#e8dcc0"; ctx.strokeStyle = THEME.ink; ctx.lineWidth = lineW(u) * 0.4; ctx.beginPath(); ctx.ellipse(x, y, u * 0.09, u * 0.07, 0, 0, TAU); ctx.fill(); ctx.stroke(); ctx.restore();
  worldLabel("씨!", x, y - u * 0.6, u, "#fff4d6");
}
function drawOmijaVine(e, u, now, toX, toY) {   // 667장 오미자: 어린 나무를 휘감은 덩굴, 가을엔 빨간 알이 포도송이처럼 늘어진다
  const cx = toX(e[0]), cy = toY(e[1]); if (!onScreen(cx, cy, u * 8)) return;
  const g = ctx, lw = lineW(u), t = now / 1000, ripe = e[2], picked = e[4]; u = u * 1.45;
  g.save();
  g.fillStyle = "rgba(40,60,30,0.22)"; g.beginPath(); g.ellipse(cx, cy, u * 1.4, u * 0.5, 0, 0, TAU); g.fill();
  g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.6; g.fillStyle = "#7a5a3a";   // 받침 나무
  g.beginPath(); g.moveTo(cx - u * 0.14, cy); g.lineTo(cx - u * 0.08, cy - u * 3.0); g.lineTo(cx + u * 0.08, cy - u * 3.0); g.lineTo(cx + u * 0.14, cy); g.closePath(); g.fill(); g.stroke();
  g.strokeStyle = "#5a6a2a"; g.lineWidth = u * 0.06; g.beginPath();   // 휘감은 덩굴
  for (let k = 0; k <= 40; k++) { const f = k / 40, y = cy - u * 0.1 - f * u * 3.0, x = cx + Math.sin(f * 14) * u * 0.25; k ? g.lineTo(x, y) : g.moveTo(x, y); }
  g.stroke();
  for (let i = 0; i < 16; i++) { const f = (i + 0.5) / 16, y = cy - u * 0.4 - f * u * 2.7, sd = i % 2 ? 1 : -1, x = cx + sd * u * (0.35 + (i % 3) * 0.12);   // 잎
    g.fillStyle = ripe ? (i % 3 ? "#8a9a3a" : "#b8a03a") : (i % 2 ? "#4c7d35" : "#5f9440"); g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.4;
    g.beginPath(); g.ellipse(x, y, u * 0.28, u * 0.16, sd * 0.5, 0, TAU); g.fill(); g.stroke(); }
  if (ripe) {
    const nc = picked ? 3 : 6;
    for (let c = 0; c < nc; c++) { const sd = c % 2 ? 1 : -1, bx = cx + sd * u * (0.25 + (c % 3) * 0.2), by = cy - u * (2.6 - c * 0.38), sw = Math.sin(t * 1.3 + c) * u * 0.03;
      g.strokeStyle = "#5a6a2a"; g.lineWidth = u * 0.03; g.beginPath(); g.moveTo(bx, by); g.lineTo(bx + sw, by + u * 0.7); g.stroke();
      for (let k = 0; k < 8; k++) { const x = bx + sw * (k / 8) + (k % 2 ? 1 : -1) * u * 0.07 * (1 - k / 10), y = by + u * 0.12 + k * u * 0.075;
        g.fillStyle = k % 3 ? "#d4232a" : "#b81a22"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.3; g.beginPath(); g.arc(x, y, u * 0.065, 0, TAU); g.fill(); g.stroke();
        g.fillStyle = "rgba(255,255,255,0.55)"; g.beginPath(); g.arc(x - u * 0.02, y - u * 0.02, u * 0.018, 0, TAU); g.fill(); } }
  }
  g.restore();
}
function drawQuince(g, x, y, s, lw) {   // 울퉁불퉁 노란 모과 한 알
  g.fillStyle = "#e8c63a"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.4;
  g.beginPath(); g.moveTo(x, y - s * 0.5); g.bezierCurveTo(x + s * 0.5, y - s * 0.55, x + s * 0.45, y + s * 0.15, x + s * 0.3, y + s * 0.45); g.bezierCurveTo(x + s * 0.1, y + s * 0.6, x - s * 0.35, y + s * 0.55, x - s * 0.4, y + s * 0.2); g.bezierCurveTo(x - s * 0.5, y - s * 0.2, x - s * 0.35, y - s * 0.45, x, y - s * 0.5); g.fill(); g.stroke();
  g.fillStyle = "rgba(255,250,200,0.6)"; g.beginPath(); g.ellipse(x - s * 0.15, y - s * 0.2, s * 0.1, s * 0.16, -0.4, 0, TAU); g.fill();
  g.fillStyle = "rgba(130,100,30,0.5)"; g.beginPath(); g.arc(x + s * 0.15, y + s * 0.2, s * 0.05, 0, TAU); g.arc(x - s * 0.2, y + s * 0.3, s * 0.04, 0, TAU); g.fill();
}
function drawQuinceTree(e, u, now, toX, toY) {   // 666장 모과나무: 얼룩덜룩 매끈한 줄기, 가을엔 노란 모과가 달리고 아래에도 떨어져 있다
  const cx = toX(e[0]), cy = toY(e[1]); if (!onScreen(cx, cy, u * 9)) return;
  const g = ctx, lw = lineW(u), t = now / 1000, ripe = e[2]; u = u * 1.5;
  g.save();
  g.fillStyle = "rgba(40,60,30,0.22)"; g.beginPath(); g.ellipse(cx, cy, u * 2.2, u * 0.7, 0, 0, TAU); g.fill();
  g.fillStyle = "#8a7258"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.7;
  g.beginPath(); g.moveTo(cx - u * 0.3, cy); g.bezierCurveTo(cx - u * 0.05, cy - u * 0.8, cx - u * 0.35, cy - u * 1.4, cx - u * 0.1, cy - u * 2.1); g.lineTo(cx + u * 0.15, cy - u * 2.1); g.bezierCurveTo(cx + u * 0.05, cy - u * 1.3, cx + u * 0.35, cy - u * 0.8, cx + u * 0.3, cy); g.closePath(); g.fill(); g.stroke();
  for (let k = 0; k < 6; k++) { g.fillStyle = k % 2 ? "#b3a07a" : "#6d8a5a"; g.beginPath(); g.ellipse(cx + ((k * 7) % 5 - 2) * u * 0.06, cy - u * (0.3 + k * 0.3), u * 0.09, u * 0.06, 0.4, 0, TAU); g.fill(); }   // 얼룩 껍질
  for (let i = 0; i < 52; i++) { const a = i * 2.39, r = 0.15 + (i % 7) * 0.24, x = cx + Math.cos(a) * u * r * 1.15, y = cy - u * 2.9 + Math.sin(a) * u * r * 0.6;
    g.fillStyle = ripe ? (i % 3 ? "#9a8a3a" : "#b8823a") : (i % 2 ? "#4c7d35" : "#5f9440"); g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.4; g.beginPath(); g.ellipse(x, y, u * 0.3, u * 0.17, a, 0, TAU); g.fill(); g.stroke(); }
  if (ripe) {
    for (let i = 0; i < 7; i++) { const a = i * 2.1 + 0.5, r = 0.5 + (i % 3) * 0.45; drawQuince(g, cx + Math.cos(a) * u * r * 1.1, cy - u * 2.6 + Math.sin(a) * u * r * 0.5 + Math.sin(t * 0.8 + i) * u * 0.02, u * 0.42, lw); }
    if (!e[4]) for (const [dx, dy] of [[-1.1, 0.2], [0.9, 0.35], [0.3, 0.55]]) drawQuince(g, cx + dx * u, cy + dy * u, u * 0.38, lw);   // 떨어진 모과
  }
  g.restore();
}
function drawQuinceScent(e, u, now, toX, toY) {   // 666장 머리맡 모과: 집 곁에 모과 한 알과 피어오르는 향 줄기
  const cx = toX(e[5]) + u * 1.9, cy = toY(e[6]) + u * 0.6; if (!onScreen(cx, cy, u * 4)) return;
  const g = ctx, lw = lineW(u), t = now / 1000;
  g.save(); drawQuince(g, cx, cy, u * 0.75, lw);
  g.strokeStyle = "rgba(232,198,58,0.85)"; g.lineWidth = u * 0.09; g.lineCap = "round";
  for (let k = 0; k < 3; k++) { const ph = (t * 0.35 + k / 3) % 1, x = cx + (k - 1) * u * 0.25, y = cy - u * 0.5 - ph * u * 2.4; g.globalAlpha = 1 - ph;
    g.beginPath(); g.moveTo(x, y); g.bezierCurveTo(x + u * 0.2, y - u * 0.15, x - u * 0.2, y - u * 0.3, x, y - u * 0.45); g.stroke(); }
  g.restore();
}
function drawCornelTree(e, u, now, toX, toY) {   // 665장 산수유: 껍질 일어난 늙은 줄기, 봄엔 노란 좁쌀꽃 구름, 가을·겨울엔 빨간 열매
  const cx = toX(e[0]), cy = toY(e[1]); if (!onScreen(cx, cy, u * 9)) return;
  const g = ctx, lw = lineW(u), t = now / 1000, st = e[2]; u = u * 1.5;
  g.save();
  g.fillStyle = "rgba(40,60,30,0.22)"; g.beginPath(); g.ellipse(cx, cy, u * 2.2, u * 0.7, 0, 0, TAU); g.fill();
  g.fillStyle = "#6b4f36"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.7;   // 줄기
  g.beginPath(); g.moveTo(cx - u * 0.28, cy); g.quadraticCurveTo(cx - u * 0.12, cy - u * 1.2, cx - u * 0.05, cy - u * 2.0); g.lineTo(cx + u * 0.12, cy - u * 2.0); g.quadraticCurveTo(cx + u * 0.12, cy - u * 1.1, cx + u * 0.3, cy); g.closePath(); g.fill(); g.stroke();
  g.fillStyle = "#a88a68"; for (let k = 0; k < 5; k++) { const y = cy - u * (0.25 + k * 0.33), x = cx + (k % 2 ? 0.05 : -0.12) * u; g.beginPath(); g.ellipse(x, y, u * 0.07, u * 0.12, 0.3, 0, TAU); g.fill(); }   // 일어난 껍질
  const br = [[-1.6, -2.6], [-0.9, -3.3], [0.1, -3.6], [1.0, -3.2], [1.7, -2.5], [-1.2, -2.1], [1.3, -2.0]];
  g.strokeStyle = "#5a3f2a"; g.lineWidth = u * 0.09; g.lineCap = "round";
  for (const [bx, by] of br) { g.beginPath(); g.moveTo(cx, cy - u * 1.9); g.quadraticCurveTo(cx + bx * u * 0.4, cy + by * u * 0.75, cx + bx * u, cy + by * u); g.stroke(); }
  if (st === 2 || st === 3) {   // 잎
    for (let i = 0; i < 26; i++) { const a = i * 2.39, r = 0.3 + (i % 5) * 0.32, x = cx + Math.cos(a) * u * r * 1.2, y = cy - u * 2.8 + Math.sin(a) * u * r * 0.6;
      g.fillStyle = st === 3 ? (i % 3 ? "#8a7a3a" : "#a8502e") : (i % 2 ? "#4c7d35" : "#5f9440"); g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.4; g.beginPath(); g.ellipse(x, y, u * 0.32, u * 0.17, a, 0, TAU); g.fill(); g.stroke(); }
  }
  if (st === 1) {   // 노란 꽃 구름
    for (let i = 0; i < 130; i++) { const a = i * 2.39, r = Math.sqrt(((i * 37) % 100) / 100) * 2.0, x = cx + Math.cos(a) * u * r, y = cy - u * 2.8 + Math.sin(a) * u * r * 0.55, tw = 0.8 + 0.2 * Math.sin(t * 2 + i);
      g.fillStyle = i % 3 ? "#f4cf2a" : "#ffe36a"; g.beginPath(); g.arc(x, y, u * 0.08 * tw, 0, TAU); g.fill(); }
  }
  if (st >= 2 && st <= 4) {   // 열매
    const red = st >= 3, shrink = st === 4 ? 0.8 : 1;
    for (let i = 0; i < 18; i++) { const a = i * 1.7, r = 0.4 + (i % 4) * 0.38, x = cx + Math.cos(a) * u * r, y = cy - u * 2.55 + Math.sin(a) * u * r * 0.5 + Math.sin(t + i) * u * 0.02;
      if (!red && i % 2) continue;
      g.fillStyle = red ? (i % 2 ? "#d42a24" : "#b81c1c") : "#8fb85a"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.35;
      g.beginPath(); g.ellipse(x, y, u * 0.08 * shrink, u * 0.13 * shrink, 0, 0, TAU); g.fill(); g.stroke();
      if (red) { g.fillStyle = "rgba(255,255,255,0.6)"; g.beginPath(); g.arc(x - u * 0.025, y - u * 0.05, u * 0.022, 0, TAU); g.fill(); } }
    if (st === 4) { g.fillStyle = "rgba(245,250,255,0.85)"; for (const [bx, by] of br) { g.beginPath(); g.ellipse(cx + bx * u * 0.9, cy + by * u * 0.95 - u * 0.05, u * 0.22, u * 0.05, 0, 0, TAU); g.fill(); } }   // 가지 위 서리·눈
  }
  g.restore();
}
function drawSwan(g, x, y, s, lw, t, k, fly) {   // 하얀 고니 한 마리: 떠 있으면 S자 목, 날면 크게 편 날개
  g.fillStyle = "#fbfbf6"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.5;
  if (fly) {
    const f = Math.sin(t * 5 + k) * 0.35;
    for (const sd of [-1, 1]) { g.beginPath(); g.moveTo(x, y); g.quadraticCurveTo(x + sd * s * 0.6, y - s * (0.5 + f), x + sd * s * 1.3, y - s * (0.1 + f)); g.quadraticCurveTo(x + sd * s * 0.6, y + s * 0.05, x, y + s * 0.1); g.fill(); g.stroke(); }
    g.beginPath(); g.ellipse(x, y, s * 0.16, s * 0.45, 0, 0, TAU); g.fill(); g.stroke();
    g.fillStyle = "#e8c23a"; g.beginPath(); g.ellipse(x, y - s * 0.55, s * 0.05, s * 0.09, 0, 0, TAU); g.fill();
    return;
  }
  const bob = Math.sin(t * 1.2 + k) * s * 0.03;
  g.fillStyle = "rgba(120,170,200,0.35)"; g.beginPath(); g.ellipse(x, y + s * 0.05, s * 0.6, s * 0.12, 0, 0, TAU); g.fill();   // 물결
  g.fillStyle = "#fbfbf6"; g.beginPath(); g.moveTo(x - s * 0.5, y - s * 0.05 + bob); g.quadraticCurveTo(x - s * 0.45, y - s * 0.4 + bob, x + s * 0.1, y - s * 0.35 + bob); g.quadraticCurveTo(x + s * 0.5, y - s * 0.3 + bob, x + s * 0.45, y + bob); g.quadraticCurveTo(x, y + s * 0.12 + bob, x - s * 0.5, y - s * 0.05 + bob); g.fill(); g.stroke();   // 몸
  g.lineWidth = s * 0.1; g.strokeStyle = THEME.ink; g.beginPath(); g.moveTo(x - s * 0.35, y - s * 0.25 + bob); g.bezierCurveTo(x - s * 0.55, y - s * 0.7 + bob, x - s * 0.2, y - s * 0.8 + bob, x - s * 0.35, y - s * 1.0 + bob); g.stroke();
  g.lineWidth = s * 0.07; g.strokeStyle = "#fbfbf6"; g.stroke();   // 목 (테두리 안 흰색)
  g.fillStyle = "#e8c23a"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.35; g.beginPath(); g.moveTo(x - s * 0.36, y - s * 1.02 + bob); g.lineTo(x - s * 0.55, y - s * 0.97 + bob); g.lineTo(x - s * 0.38, y - s * 0.93 + bob); g.closePath(); g.fill(); g.stroke();   // 노란 부리
  g.fillStyle = "#1b1208"; g.beginPath(); g.arc(x - s * 0.33, y - s * 1.0 + bob, Math.max(0.6, s * 0.025), 0, TAU); g.fill();
}
function drawSwans(e, u, now, toX, toY) {   // 664장 고니: 얼지 않는 여울목에 떠 있는 하얀 고니 떼, 얼음 사이 검푸른 물
  const cx = toX(e[0]), cy = toY(e[1]); if (!onScreen(cx, cy, u * 8)) return;
  const g = ctx, lw = lineW(u), t = now / 1000, s = u * 1.4;
  g.save();
  g.fillStyle = "rgba(40,80,110,0.55)"; g.beginPath(); g.ellipse(cx, cy, u * 4.2, u * 1.4, 0, 0, TAU); g.fill();   // 여울 물
  g.strokeStyle = "rgba(230,245,255,0.6)"; g.lineWidth = u * 0.05; for (let k = 0; k < 4; k++) { const ph = (t * 0.3 + k / 4) % 1; g.beginPath(); g.moveTo(cx - u * 3 + ph * u * 6, cy - u * 0.6 + k * u * 0.35); g.lineTo(cx - u * 2.4 + ph * u * 6, cy - u * 0.6 + k * u * 0.35); g.stroke(); }   // 물살
  const pos = [[-2.2, -0.3], [-0.9, 0.35], [0.4, -0.45], [1.6, 0.2], [2.6, -0.2]];
  pos.forEach(([dx, dy], k) => drawSwan(g, cx + dx * u + Math.sin(t * 0.2 + k) * u * 0.3, cy + dy * u, s * (k % 2 ? 0.9 : 1), lw, t, k, false));
  g.restore();
}
function drawSwanFlyover(toX, toY, u, now) {   // 664장 봄 작별: 머리 위를 V 자로 도는 고니 떼
  const g = ctx, t = now / 1000, cx = toX(S.pos.x), cy = toY(S.pos.y) - u * 6, lw = lineW(u), a = t * 0.8;
  g.save();
  for (let k = 0; k < 5; k++) { const off = (k - 2), r = u * 4 + Math.abs(off) * u * 0.6, aa = a - Math.abs(off) * 0.12; drawSwan(g, cx + Math.cos(aa) * r, cy + Math.sin(aa) * r * 0.4, u * 1.2, lw, t, k, true); }
  g.restore();
}
function drawKatydid(e, u, now, toX, toY) {   // 663장 여치: 풀숲 줄기에 매달린 초록 여치, 날개를 비비며 찌르르 (소리 물결)
  const cx = toX(e[0]), cy = toY(e[1]); if (!onScreen(cx, cy, u * 4)) return;
  const g = ctx, lw = lineW(u) * 1.4, t = now / 1000, sing = Math.sin(t * 2.2) > -0.3; u = u * 1.6; const s = u * 0.9;
  g.save();
  g.fillStyle = "rgba(255,250,200,0.18)"; g.beginPath(); g.ellipse(cx + u * 0.1, cy - u * 0.6, u * 0.9, u * 0.55, 0, 0, TAU); g.fill();
  g.strokeStyle = "#5a8a34"; g.lineWidth = lw * 0.6; for (const dx of [-0.25, 0.05, 0.3]) { g.beginPath(); g.moveTo(cx + dx * u, cy); g.quadraticCurveTo(cx + (dx + 0.1) * u, cy - u * 0.6, cx + (dx + 0.25) * u, cy - u * 1.1); g.stroke(); }   // 풀줄기
  const bx = cx + u * 0.12, by = cy - u * 0.62;
  g.fillStyle = "#4f8a2a"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.55; g.beginPath(); g.ellipse(bx, by, s * 0.42, s * 0.14, -0.25, 0, TAU); g.fill(); g.stroke();   // 몸
  g.fillStyle = "#6fae3e"; g.beginPath(); g.ellipse(bx + s * 0.05, by - s * 0.06, s * 0.36, s * 0.1, -0.25 + (sing ? Math.sin(t * 40) * 0.06 : 0), 0, TAU); g.fill(); g.stroke();   // 날개
  g.fillStyle = "#5a9a34"; g.beginPath(); g.arc(bx - s * 0.42, by + s * 0.08, s * 0.12, 0, TAU); g.fill(); g.stroke();   // 머리
  g.strokeStyle = "#3e6a22"; g.lineWidth = lw * 0.3; g.beginPath(); g.moveTo(bx - s * 0.48, by); g.quadraticCurveTo(bx - s * 0.2, by - s * 0.8, bx + s * 0.6, by - s * 0.85); g.moveTo(bx - s * 0.46, by - s * 0.02); g.quadraticCurveTo(bx, by - s * 0.6, bx + s * 0.7, by - s * 0.55); g.stroke();   // 긴 더듬이
  g.lineWidth = lw * 0.45; g.beginPath(); g.moveTo(bx + s * 0.15, by + s * 0.05); g.lineTo(bx + s * 0.4, by - s * 0.3); g.lineTo(bx + s * 0.55, by + s * 0.3); g.stroke();   // 뒷다리
  if (sing) { g.strokeStyle = "rgba(90,140,50,0.7)"; g.lineWidth = u * 0.04; for (let k = 0; k < 3; k++) { const ph = (t * 1.5 + k / 3) % 1, r = u * (0.4 + ph * 0.9); g.globalAlpha = 1 - ph; g.beginPath(); g.arc(bx, by, r, -1.2, -0.2); g.stroke(); } }
  g.restore();
}
function drawSieveTrap(e, u, now, toX, toY) {   // 662장 참새 덫: 나뭇가지로 비스듬히 받친 소쿠리, 밑에 흩은 낟알, 드나드는 참새, 숨은 사람 손까지 이어진 끈
  const cx = toX(e[0]), cy = toY(e[1]), g = ctx, lw = lineW(u), t = now / 1000;
  if (!onScreen(cx, cy, u * 16)) return;
  u = u * 1.7;
  g.save();
  if (e[3] !== 2 && S.pos) { g.strokeStyle = "rgba(200,170,120,0.9)"; g.lineWidth = Math.max(1, u * 0.03); g.beginPath(); g.moveTo(cx - u * 0.35, cy - u * 0.1); g.quadraticCurveTo((cx + toX(S.pos.x)) / 2, (cy + toY(S.pos.y)) / 2 + u * 0.4, toX(S.pos.x), toY(S.pos.y) - u * 0.6); g.stroke(); }   // 끈
  g.fillStyle = "#e9d9a8"; for (let k = 0; k < 9; k++) { g.beginPath(); g.arc(cx + Math.sin(k * 2.1) * u * 0.45, cy + Math.cos(k * 1.7) * u * 0.18, u * 0.035, 0, TAU); g.fill(); }   // 낟알
  const n = e[2] || 0;
  for (let k = 0; k < n; k++) {   // 참새
    const hop = Math.abs(Math.sin(t * 6 + k * 1.9)) * u * 0.08, x = cx + (k - (n - 1) / 2) * u * 0.32, y = cy + Math.sin(k * 3.3) * u * 0.1 - hop, f = k % 2 ? 1 : -1;
    g.fillStyle = "#9a6a3e"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.35; g.beginPath(); g.ellipse(x, y - u * 0.1, u * 0.12, u * 0.09, 0, 0, TAU); g.fill(); g.stroke();
    g.fillStyle = "#7a4f2a"; g.beginPath(); g.arc(x + f * u * 0.1, y - u * 0.18, u * 0.065, 0, TAU); g.fill(); g.stroke();
    g.fillStyle = "#1b1208"; g.beginPath(); g.arc(x + f * u * 0.12, y - u * 0.19, Math.max(0.6, u * 0.015), 0, TAU); g.fill();
    g.fillStyle = "#e0b030"; g.beginPath(); g.moveTo(x + f * u * 0.16, y - u * 0.2); g.lineTo(x + f * u * 0.22, y - u * 0.17); g.lineTo(x + f * u * 0.16, y - u * 0.15); g.fill();
    g.fillStyle = "#6a4224"; g.beginPath(); g.moveTo(x - f * u * 0.1, y - u * 0.12); g.lineTo(x - f * u * 0.22, y - u * 0.2); g.lineTo(x - f * u * 0.2, y - u * 0.08); g.fill();
  }
  g.strokeStyle = "#6a4a2a"; g.lineWidth = Math.max(1.5, u * 0.06); g.beginPath(); g.moveTo(cx - u * 0.35, cy); g.lineTo(cx - u * 0.35, cy - u * 0.55); g.stroke();   // 받친 나뭇가지
  g.save(); g.translate(cx + u * 0.05, cy - u * 0.3); g.rotate(-0.38);   // 비스듬한 소쿠리
  g.fillStyle = "#c9a35a"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.6; g.beginPath(); g.ellipse(0, 0, u * 0.75, u * 0.55, 0, Math.PI, 0); g.closePath(); g.fill(); g.stroke();
  g.strokeStyle = "rgba(110,80,30,0.6)"; g.lineWidth = lw * 0.35; for (let k = -3; k <= 3; k++) { g.beginPath(); g.moveTo(k * u * 0.21, 0); g.quadraticCurveTo(k * u * 0.17, -u * 0.42, k * u * 0.05, -u * 0.55); g.stroke(); }
  for (const r of [0.2, 0.38]) { g.beginPath(); g.ellipse(0, -u * r, u * 0.75 * Math.sqrt(1 - (r / 0.55) ** 2), u * 0.08, 0, 0, Math.PI); g.stroke(); }
  g.strokeStyle = "#8a6a30"; g.lineWidth = lw * 0.7; g.beginPath(); g.ellipse(0, 0, u * 0.75, u * 0.1, 0, 0, TAU); g.stroke();   // 테두리
  g.restore();
  g.restore();
}
function drawKudzu(e, u, now, toX, toY) {   // 661장 칡: 둔덕을 뒤덮은 넝쿨에 세 갈래 큰 잎, 늦여름엔 보랏빛 꽃송이가 곧추서고 벌이 윙윙
  const cx = toX(e[0]), cy = toY(e[1]); if (!onScreen(cx, cy, u * 7)) return;
  const g = ctx, lw = lineW(u), t = now / 1000; u = u * 1.3;
  g.save();
  g.fillStyle = "#3d6a2a"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.7; g.beginPath(); g.ellipse(cx, cy - u * 0.35, u * 2.4, u * 1.05, 0, Math.PI, 0); g.closePath(); g.fill(); g.stroke();   // 넝쿨 둔덕
  g.strokeStyle = "#6a4a2a"; g.lineWidth = lw * 0.5; for (let k = 0; k < 4; k++) { g.beginPath(); g.moveTo(cx - u * 2.2 + k * u * 1.2, cy - u * 0.3); g.bezierCurveTo(cx - u * 1.6 + k * u * 1.1, cy - u * 1.6, cx - u * 0.8 + k * u, cy - u * 0.2, cx - u * 0.4 + k * u * 0.9, cy - u * 1.1); g.stroke(); }   // 넝쿨 줄기
  for (let i = 0; i < 13; i++) {   // 세 갈래 잎
    const a = i * 2.4, x = cx + Math.cos(a) * u * (0.4 + (i % 4) * 0.45), y = cy - u * (0.45 + ((i * 3) % 5) * 0.17), r = u * 0.24;
    g.fillStyle = i % 2 ? "#4f8a34" : "#5d9a3e"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.45;
    for (const d of [-0.9, 0, 0.9]) { g.beginPath(); g.ellipse(x + Math.sin(d) * r * 0.9, y - Math.cos(d) * r * 0.7, r * 0.6, r * 0.42, d, 0, TAU); g.fill(); g.stroke(); }
  }
  if (e[2]) {
    for (let i = 0; i < 6; i++) {   // 곧추선 보랏빛 꽃송이
      const x = cx + (i - 2.5) * u * 0.7 + Math.sin(i * 3.7) * u * 0.15, y = cy - u * (1.0 + (i % 2) * 0.25), sw = Math.sin(t * 1.3 + i) * u * 0.04;
      for (let k = 0; k < 6; k++) { const yy = y - k * u * 0.13, w = u * (0.13 - k * 0.012); g.fillStyle = k % 2 ? "#8a4ab8" : "#a865d4"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.3; for (const s of [-1, 1]) { g.beginPath(); g.ellipse(x + sw * k / 5 + s * w * 0.6, yy, w * 0.55, u * 0.06, s * 0.4, 0, TAU); g.fill(); g.stroke(); } }
    }
    for (let k = 0; k < 2; k++) { const a = t * 1.8 + k * 3, bx = cx + Math.cos(a) * u * 1.6, by = cy - u * 1.6 + Math.sin(a * 1.7) * u * 0.4; g.fillStyle = "#f2c230"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.35; g.beginPath(); g.ellipse(bx, by, u * 0.1, u * 0.07, 0, 0, TAU); g.fill(); g.stroke(); g.fillStyle = "rgba(255,255,255,0.75)"; g.beginPath(); g.ellipse(bx, by - u * 0.08, u * 0.07, u * 0.04, Math.sin(t * 30) * 0.5, 0, TAU); g.fill(); }   // 벌
  }
  g.restore();
}
function drawNightshade(e, u, now, toX, toY) {   // 660장 까마중: 짙은 초록 덤불에 하얀 별꽃, 송이송이 까만(덜 익으면 초록) 열매
  const cx = toX(e[0]), cy = toY(e[1]); if (!onScreen(cx, cy, u * 6)) return;
  const g = ctx, lw = lineW(u), t = now / 1000, ripe = e[2] === 2 ? e[5] / 100 : 0; u = u * 1.35;
  g.save();
  g.fillStyle = "rgba(40,70,30,0.25)"; g.beginPath(); g.ellipse(cx, cy, u * 1.8, u * 0.7, 0, 0, TAU); g.fill();
  for (let i = 0; i < 16; i++) {   // 잎
    const f = i / 15, a = i * 2.4, x = cx + Math.cos(a) * u * (0.2 + (i % 4) * 0.32), y = cy - u * (1.15 - f * 0.95) + Math.sin(a) * u * 0.1;
    g.fillStyle = i % 2 ? "#3f6e2c" : "#4f8236"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.5;
    g.beginPath(); g.ellipse(x, y, u * 0.3, u * 0.18, a, 0, TAU); g.fill(); g.stroke();
  }
  for (let i = 0; i < 6; i++) {   // 열매 송이
    const sw = Math.sin(t * 1.2 + i) * u * 0.03, x = cx + (i - 2.5) * u * 0.42 + sw, y = cy - u * (0.35 + ((i * 5) % 4) * 0.22);
    for (let k = 0; k < 4; k++) {
      const bx = x + (k % 2 ? 1 : -1) * u * 0.08 * (1 + (k >> 1)), by = y + u * 0.08 * k, black = ((i * 4 + k) * 0.37) % 1 < ripe;
      g.fillStyle = e[2] === 2 ? (black ? "#1e1a2a" : "#8fbf5a") : "#8fbf5a"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.35;
      g.beginPath(); g.arc(bx, by, u * 0.075, 0, TAU); g.fill(); g.stroke();
      if (black) { g.fillStyle = "rgba(210,200,255,0.6)"; g.beginPath(); g.arc(bx - u * 0.025, by - u * 0.025, u * 0.02, 0, TAU); g.fill(); }
    }
  }
  for (let i = 0; i < 4; i++) { const x = cx + (i - 1.5) * u * 0.55 + u * 0.15, y = cy - u * (0.95 - (i % 2) * 0.3); g.fillStyle = "#fbfbf4"; for (let k = 0; k < 5; k++) { const a = k * TAU / 5 + 0.3; g.beginPath(); g.ellipse(x + Math.cos(a) * u * 0.06, y + Math.sin(a) * u * 0.06, u * 0.05, u * 0.025, a, 0, TAU); g.fill(); } g.fillStyle = "#f2c230"; g.beginPath(); g.arc(x, y, u * 0.03, 0, TAU); g.fill(); }   // 하얀 별꽃
  g.restore();
}
function drawPurpleTongue(toX, toY, u, now) {   // 660장 까마중 먹은 혀: 입가에 보랏빛 혀가 빼꼼
  const g = ctx, x = toX(S.pos.x) + u * 0.12, y = toY(S.pos.y) - u * 1.42, w = Math.sin(now / 300) > 0.6 ? 1 : 0;
  if (!w) return;
  g.save(); g.fillStyle = "#6a3a8a"; g.strokeStyle = THEME.ink; g.lineWidth = lineW(u) * 0.4; g.beginPath(); g.ellipse(x, y, u * 0.07, u * 0.09, 0, 0, TAU); g.fill(); g.stroke(); g.restore();
}
function drawGrubs(e, u, now, toX, toY) {   // 659장 굼벵이: 삭는 두엄에서 김이 모락모락, 헤집은 흙 틈으로 하얀 굼벵이가 꼼지락
  const cx = toX(e[1]), cy = toY(e[2]); if (!onScreen(cx, cy, u * 4)) return;
  const g = ctx, t = now / 1000, lw = lineW(u); u = u * 1.4;
  g.save();
  for (let k = 0; k < 3; k++) { const ph = (t * 0.25 + k / 3) % 1, x = cx + (k - 1) * u * 0.45 + Math.sin(t + k) * u * 0.12, y = cy - u * 0.9 - ph * u * 1.3; g.globalAlpha = 0.6 * (1 - ph); g.fillStyle = "#f4f1ea"; g.beginPath(); g.ellipse(x, y, u * (0.18 + ph * 0.25), u * (0.12 + ph * 0.15), 0, 0, TAU); g.fill(); }   // 김
  g.globalAlpha = 1;
  if (!e[4]) for (let k = 0; k < 3; k++) {
    const x = cx + (k - 1) * u * 0.5 + u * 0.1, y = cy + u * 0.25 + (k % 2) * u * 0.12, wig = Math.sin(t * 3 + k * 2) * 0.35;
    g.fillStyle = "#4a321a"; g.beginPath(); g.ellipse(x, y + u * 0.04, u * 0.22, u * 0.1, 0, 0, TAU); g.fill();   // 헤집힌 흙
    g.strokeStyle = "#f2ead2"; g.lineWidth = u * 0.11; g.lineCap = "round"; g.beginPath(); g.arc(x, y, u * 0.1, -2.6 + wig, 1.5 + wig); g.stroke();
    g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.3; g.beginPath(); g.arc(x, y, u * 0.155, -2.6 + wig, 1.5 + wig); g.stroke();
    g.fillStyle = "#c98a3a"; g.beginPath(); g.arc(x + Math.cos(-2.6 + wig) * u * 0.1, y + Math.sin(-2.6 + wig) * u * 0.1, u * 0.055, 0, TAU); g.fill();   // 머리
  }
  g.restore();
}
function drawKite(e, u, now, toX, toY) {   // 658장 솔개: 닭장 위를 빙빙 도는 갈색 맹금(갈라진 꽁지)과 땅 위 그림자. 쫓기면 높이 멀어지고, 채 가면 깃털이 흩날린다
  const cx = toX(e[1]), cy = toY(e[2]), t = now / 1000, g = ctx, lw = lineW(u);
  if (!onScreen(cx, cy, u * 12)) return;
  let a = t * 0.9, R = u * 2.6, hgt = u * 6.5, s = u * 1.6;
  if (e[5] === 1) { const k = (t % 6) / 6; R = u * (2.6 + k * 10); hgt = u * (6.5 + k * 6); s = u * 1.6 * (1 - k * 0.6); a = t * 0.5; }
  const bx = cx + Math.cos(a) * R, by = cy + Math.sin(a) * R * 0.45;
  g.save();
  if (e[5] !== 1) { g.fillStyle = "rgba(20,20,20,0.22)"; g.beginPath(); g.ellipse(bx, by, s * 0.9, s * 0.3, a + Math.PI / 2, 0, TAU); g.fill(); }   // 땅 그림자
  const x = bx, y = by - hgt, dir = a + Math.PI / 2, flap = Math.sin(t * (e[5] === 1 ? 9 : 2.2)) * 0.25;
  g.translate(x, y); g.rotate(dir);
  g.fillStyle = "#7a4f2a"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.6;
  for (const sd of [-1, 1]) { g.beginPath(); g.moveTo(0, -s * 0.1); g.quadraticCurveTo(sd * s * 0.6, -s * (0.35 + flap), sd * s * 1.15, -s * (0.05 + flap * 0.6)); g.lineTo(sd * s * 0.95, s * 0.12); g.quadraticCurveTo(sd * s * 0.5, s * 0.15, 0, s * 0.12); g.closePath(); g.fill(); g.stroke();
    g.strokeStyle = "#3a2410"; g.lineWidth = lw * 0.4; for (let k = 0; k < 3; k++) { g.beginPath(); g.moveTo(sd * s * (0.95 - k * 0.08), s * 0.1); g.lineTo(sd * s * (1.05 - k * 0.1), s * 0.22); g.stroke(); } g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.6; }   // 날개·날개 끝 깃
  g.fillStyle = "#8a5a30"; g.beginPath(); g.ellipse(0, s * 0.02, s * 0.14, s * 0.38, 0, 0, TAU); g.fill(); g.stroke();   // 몸
  g.beginPath(); g.moveTo(-s * 0.1, s * 0.32); g.lineTo(-s * 0.2, s * 0.7); g.lineTo(0, s * 0.58); g.lineTo(s * 0.2, s * 0.7); g.lineTo(s * 0.1, s * 0.32); g.closePath(); g.fill(); g.stroke();   // 갈라진 꽁지
  g.fillStyle = "#c9a878"; g.beginPath(); g.arc(0, -s * 0.36, s * 0.11, 0, TAU); g.fill(); g.stroke();   // 머리
  g.fillStyle = "#e0b030"; g.beginPath(); g.moveTo(-s * 0.04, -s * 0.45); g.lineTo(0, -s * 0.55); g.lineTo(s * 0.04, -s * 0.45); g.fill();   // 부리
  g.restore();
  if (e[5] === 2) { g.save(); for (let k = 0; k < 6; k++) { const ph = (t * 0.4 + k / 6) % 1, fx = cx + Math.sin(k * 2.3 + ph * 4) * u * 0.8, fy = cy - u * 2 + ph * u * 2.2; g.globalAlpha = 1 - ph; g.fillStyle = k % 2 ? "#f4ead8" : "#c98a3a"; g.beginPath(); g.ellipse(fx, fy, u * 0.12, u * 0.05, ph * 6 + k, 0, TAU); g.fill(); } g.restore(); }   // 흩날리는 깃털
}
function drawGroundCherry(e, u, now, toX, toY) {   // 657장 꽈리: 세모난 잎 사이로 등불 같은 꽃받침이 주렁주렁 (여름 초록, 가을 빨강)
  const cx = toX(e[0]), cy = toY(e[1]); if (!onScreen(cx, cy, u * 6)) return;
  const g = ctx, lw = lineW(u), t = now / 1000, red = e[2] === 2; u = u * 1.35;
  g.save();
  g.fillStyle = "rgba(50,80,40,0.25)"; g.beginPath(); g.ellipse(cx, cy, u * 1.9, u * 0.75, 0, 0, TAU); g.fill();
  for (let i = 0; i < 18; i++) {   // 잎 (뒤에서 앞으로 소복이)
    const f = i / 17, a = i * 2.4, x = cx + Math.cos(a) * u * (0.25 + (i % 4) * 0.33), y = cy - u * (1.25 - f * 1.0) + Math.sin(a) * u * 0.12;
    g.fillStyle = i % 2 ? "#4f7f34" : "#5f9440"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.5;
    g.beginPath(); g.moveTo(x, y + u * 0.32); g.quadraticCurveTo(x - u * 0.38, y, x, y - u * 0.3); g.quadraticCurveTo(x + u * 0.38, y, x, y + u * 0.32); g.fill(); g.stroke();
  }
  for (let i = 0; i < 7; i++) {   // 등불 꽃받침
    const sw = Math.sin(t * 1.1 + i) * u * 0.04, x = cx + (i - 3) * u * 0.36 + Math.sin(i * 5.3) * u * 0.1 + sw, y = cy - u * (0.35 + ((i * 3) % 4) * 0.27);
    g.strokeStyle = "#4a6a2a"; g.lineWidth = lw * 0.4; g.beginPath(); g.moveTo(x, y - u * 0.3); g.lineTo(x - sw, y - u * 0.42); g.stroke();
    g.fillStyle = red ? (i % 2 ? "#e2532c" : "#f06a3a") : (i % 2 ? "#8fbf5a" : "#a6cf6c"); g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.55;
    g.beginPath(); g.moveTo(x, y - u * 0.3); g.bezierCurveTo(x - u * 0.3, y - u * 0.2, x - u * 0.26, y + u * 0.16, x, y + u * 0.22); g.bezierCurveTo(x + u * 0.26, y + u * 0.16, x + u * 0.3, y - u * 0.2, x, y - u * 0.3); g.fill(); g.stroke();
    g.strokeStyle = red ? "rgba(140,40,15,0.6)" : "rgba(60,100,40,0.6)"; g.lineWidth = lw * 0.3; g.beginPath(); g.moveTo(x, y - u * 0.28); g.lineTo(x, y + u * 0.2); g.stroke();
    if (red) { g.fillStyle = "rgba(255,230,210,0.55)"; g.beginPath(); g.arc(x - u * 0.09, y - u * 0.06, u * 0.05, 0, TAU); g.fill(); }
  }
  g.restore();
}
function drawKwrPop(toX, toY, u, now) {   // 657장 꽈리 불기: 입가에 빨간 꽈리, 꽈르륵 소리 물결
  const g = ctx, t = now / 1000, x = toX(S.pos.x) + u * 0.22, y = toY(S.pos.y) - u * 1.55, p = 0.5 + 0.5 * Math.sin(t * 14);
  g.save();
  g.fillStyle = "#e2532c"; g.strokeStyle = THEME.ink; g.lineWidth = lineW(u) * 0.5; g.beginPath(); g.arc(x, y, u * (0.09 + 0.03 * p), 0, TAU); g.fill(); g.stroke();
  g.strokeStyle = "rgba(226,83,44,0.7)"; g.lineWidth = u * 0.04;
  for (let k = 0; k < 3; k++) { const r = u * (0.25 + ((t * 2 + k / 3) % 1) * 0.6); g.globalAlpha = 1 - ((t * 2 + k / 3) % 1); g.beginPath(); g.arc(x, y, r, -0.8, 0.8); g.stroke(); }
  g.restore();
}
function drawMayflies(toX, toY, u, now) {   // 655장 하루살이: 노을빛 강 위로 오르락내리락 춤추는 떼, 물고기가 튀어 오른 물결
  const g = ctx, t = now / 1000, y0 = S.pos.y, rx = riverX(y0), side = S.pos.x > rx ? 1 : -1, cx = toX(rx + side * (riverW(y0) / 2 - 2)), cy = toY(y0);
  if (!onScreen(cx, cy, u * 10)) return;
  g.save();
  const gl = g.createRadialGradient(cx, cy - u * 2.4, u * 0.3, cx, cy - u * 2.4, u * 4.2); gl.addColorStop(0, "rgba(255,214,150,0.38)"); gl.addColorStop(1, "rgba(255,214,150,0)");
  g.fillStyle = gl; g.beginPath(); g.ellipse(cx, cy - u * 2.4, u * 4.2, u * 3.2, 0, 0, TAU); g.fill();   // 노을빛 아지랑이
  for (let i = 0; i < 60; i++) {
    const s = i * 1.618, col = (i % 3) - 1, ph = t * (0.8 + (i % 5) * 0.12) + s;
    const x = cx + col * u * 1.4 + Math.sin(ph * 1.3 + s) * u * 0.8, y = cy - u * 1.0 - (Math.sin(ph) * 0.5 + 0.5) * u * 3.0 - (i % 4) * u * 0.25, up = Math.cos(ph) > 0;
    g.fillStyle = `rgba(255,248,225,${0.65 + 0.3 * Math.sin(ph * 2) ** 2})`;
    g.beginPath(); g.ellipse(x - u * 0.09, y - u * 0.07, u * 0.12, u * (up ? 0.05 : 0.08), -0.5, 0, TAU); g.ellipse(x + u * 0.09, y - u * 0.07, u * 0.12, u * (up ? 0.05 : 0.08), 0.5, 0, TAU); g.fill();   // 날개
    g.strokeStyle = "#5a3e24"; g.lineWidth = u * 0.05; g.lineCap = "round"; g.beginPath(); g.moveTo(x, y - u * 0.05); g.lineTo(x, y + u * 0.12); g.stroke();   // 몸
    g.strokeStyle = "rgba(90,62,36,0.6)"; g.lineWidth = u * 0.015; g.beginPath(); g.moveTo(x, y + u * 0.12); g.lineTo(x - u * 0.06, y + u * 0.34); g.moveTo(x, y + u * 0.12); g.lineTo(x + u * 0.06, y + u * 0.34); g.stroke();   // 꼬리털 둘
  }
  for (let k = 0; k < 3; k++) { const ph = (t * 0.45 + k * 0.37) % 1, fx = cx + (k - 1) * u * 2.2 + Math.sin(k * 7.1) * u, fy = cy + u * (0.4 + k * 0.5); g.strokeStyle = `rgba(230,245,255,${0.8 * (1 - ph)})`; g.lineWidth = u * 0.05; g.beginPath(); g.ellipse(fx, fy, u * (0.15 + ph * 0.9), u * (0.07 + ph * 0.4), 0, 0, TAU); g.stroke(); if (ph < 0.12) { g.fillStyle = "#9fb8c4"; g.beginPath(); g.ellipse(fx, fy - u * 0.3 * (1 - ph / 0.12), u * 0.18, u * 0.07, -0.6, 0, TAU); g.fill(); } }   // 물고기가 튀어 오른 물결
  g.restore();
}
function drawHorsetail(e, u, now, toX, toY) {   // 654장 쇠뜨기: 마디마디 푸른 줄기에 바늘 잎이 돌려나고, 이른 봄엔 갈색 붓 같은 뱀밥
  const cx = toX(e[0]), cy = toY(e[1]); if (!onScreen(cx, cy, u * 8)) return;
  const g = ctx, lw = lineW(u), t = now / 1000, early = e[2] === 1; u = u * 1.3;
  g.save();
  g.fillStyle = "rgba(60,90,60,0.25)"; g.beginPath(); g.ellipse(cx, cy, u * 2.8, u * 1.2, 0, 0, TAU); g.fill();
  for (let i = 0; i < 26; i++) {
    const a = i * 2.399, r = Math.sqrt((i + 0.5) / 26), x = cx + Math.cos(a) * r * u * 2.5, y = cy + Math.sin(a) * r * u * 1.0, h = u * (0.7 + (i % 4) * 0.15), sw = Math.sin(t * 1.3 + i) * u * 0.04;
    if (early) {
      g.strokeStyle = "#cdb88f"; g.lineWidth = lw * 0.8; g.beginPath(); g.moveTo(x, y); g.lineTo(x + sw, y - h * 0.8); g.stroke();
      g.strokeStyle = "#5a3e22"; g.lineWidth = lw * 0.3; for (let k = 1; k < 3; k++) { const yy = y - h * 0.8 * k / 3; g.beginPath(); g.moveTo(x - u * 0.06, yy); g.lineTo(x + u * 0.06, yy); g.stroke(); }
      g.fillStyle = "#8a6232"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.25; g.beginPath(); g.ellipse(x + sw, y - h * 0.8 - u * 0.15, u * 0.08, u * 0.17, 0, 0, TAU); g.fill(); g.stroke();   // 붓 같은 뱀밥
    } else {
      g.strokeStyle = "#3f7a2f"; g.lineWidth = lw * 0.75; g.beginPath(); g.moveTo(x, y); g.lineTo(x + sw, y - h * 1.2); g.stroke();
      for (let k = 1; k <= 4; k++) { const f = k / 5, yy = y - h * 1.2 * f, xx = x + sw * f, w = u * 0.32 * (1 - f * 0.55); g.strokeStyle = "#2a4e1e"; g.lineWidth = lw * 0.25; g.beginPath(); g.moveTo(xx - u * 0.04, yy); g.lineTo(xx + u * 0.04, yy); g.stroke(); g.strokeStyle = "#4f8f38"; g.lineWidth = lw * 0.38; for (const s of [-1, 1]) { g.beginPath(); g.moveTo(xx, yy); g.quadraticCurveTo(xx + s * w * 0.6, yy - u * 0.03, xx + s * w, yy + u * 0.1); g.stroke(); } }   // 마디·돌려난 바늘 잎
    }
  }
  g.restore();
}
function drawMalttukPop(m, x, y, u, now) {   // 653장 말뚝박기: 올라타면 "버텼다!", 무너지면 흙먼지 속 "와르르!"
  const g = ctx, t = now / 1000, fall = m[3] === 2;
  g.save();
  if (fall) for (let i = 0; i < 9; i++) { const a = i * 0.7 + t * 0.6, r = u * (0.8 + (i % 3) * 0.35) + Math.sin(t * 3 + i) * u * 0.1; g.fillStyle = `rgba(190,170,130,${0.35 + (i % 2) * 0.15})`; g.beginPath(); g.arc(x + Math.cos(a) * r, y - u * 0.2 + Math.sin(a) * r * 0.4, u * (0.28 + (i % 3) * 0.08), 0, TAU); g.fill(); }   // 흙먼지
  const wob = Math.sin(t * 9) * u * 0.06;
  g.font = `bold ${Math.round(u * 0.8)}px sans-serif`; g.textAlign = "center"; g.lineWidth = lineW(u) * 1.2; g.strokeStyle = "rgba(255,255,255,0.9)";
  const txt = fall ? "와르르!" : "버텼다!"; g.strokeText(txt, x + wob, y - u * 2.4); g.fillStyle = fall ? "#b0522c" : "#3a6a2a"; g.fillText(txt, x + wob, y - u * 2.4);
  g.restore();
}
function drawSolomonSeal(e, u, now, toX, toY) {   // 652장 둥굴레: 활처럼 휜 줄기에 어긋난 잎, 잎겨드랑이마다 하얀 종 꽃이 조롱조롱
  const cx = toX(e[0]), cy = toY(e[1]) + u * 1.2; if (!onScreen(cx, cy, u * 8)) return;
  u = u * 1.45;
  const g = ctx, lw = lineW(u), t = now / 1000, spring = !!(S.wx && S.wx.season === "봄");
  g.save();
  g.fillStyle = "rgba(40,60,30,0.25)"; g.beginPath(); g.ellipse(cx, cy, u * 2.4, u * 0.9, 0, 0, TAU); g.fill();
  const stems = [[-1.6, 0.1, -1], [-0.7, 0.3, 1], [0.2, 0, -1], [1.0, 0.35, 1], [1.8, 0.05, 1], [-0.2, 0.6, 1]];
  for (const [ox, oy, sd] of stems) {
    const x0 = cx + ox * u, y0 = cy + oy * u, sw = Math.sin(t * 1.1 + ox) * u * 0.05;
    const pts = []; for (let k = 0; k <= 6; k++) { const f = k / 6; pts.push([x0 + sd * f * u * 1.1 + sw * f, y0 - Math.sin(f * Math.PI * 0.75) * u * 1.3]); }
    g.strokeStyle = "#3a5e22"; g.lineWidth = lw * 0.6; g.beginPath(); g.moveTo(pts[0][0], pts[0][1]); for (const p of pts) g.lineTo(p[0], p[1]); g.stroke();   // 휜 줄기
    for (let k = 1; k <= 5; k++) {
      const [px, py] = pts[k], side = k % 2 ? 1 : -1;
      g.fillStyle = k % 2 ? "#3f7a2a" : "#4e8a34"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.25;
      g.beginPath(); g.ellipse(px + sd * u * 0.05, py + side * u * 0.12, u * 0.24, u * 0.1, sd * 0.25 + side * 0.4, 0, TAU); g.fill(); g.stroke();   // 잎
      if (spring && k >= 2) { const bx = px, by = py + u * 0.28 + Math.sin(t * 2 + k) * u * 0.02; g.strokeStyle = "#4f7a2f"; g.lineWidth = lw * 0.2; g.beginPath(); g.moveTo(px, py); g.lineTo(bx, by - u * 0.06); g.stroke(); g.fillStyle = "#f4f6ea"; g.strokeStyle = "rgba(90,110,70,0.9)"; g.beginPath(); g.ellipse(bx, by, u * 0.055, u * 0.1, 0, 0, TAU); g.fill(); g.stroke(); g.fillStyle = "#9cc47a"; g.beginPath(); g.arc(bx, by + u * 0.09, u * 0.025, 0, TAU); g.fill(); }   // 하얀 종 꽃 (끝이 연두)
    }
  }
  g.restore();
}
function drawCogonPatch(e, u, now, toX, toY) {   // 651장 띠밭: 가는 띠 잎 무리, 이른 봄엔 잎집 속 볼록한 연둣빛 삐비, 쇠면 하얀 비단 띠꽃
  const cx = toX(e[0]), cy = toY(e[1]); if (!onScreen(cx, cy, u * 9)) return;
  u = u * 1.3;
  const g = ctx, lw = lineW(u), t = now / 1000, late = e[2] === 2;
  g.save();
  g.fillStyle = "rgba(70,100,40,0.28)"; g.beginPath(); g.ellipse(cx, cy, u * 3.6, u * 1.7, 0, 0, TAU); g.fill();
  for (let i = 0; i < 34; i++) {
    const a = i * 2.399, r = Math.sqrt((i + 0.5) / 34), x = cx + Math.cos(a) * r * u * 3.3, y = cy + Math.sin(a) * r * u * 1.5, sw = Math.sin(t * 1.4 + i) * u * 0.08, h = u * (0.8 + (i % 4) * 0.12);
    g.strokeStyle = i % 3 ? "#3f6e25" : "#557f30"; g.lineWidth = lw * 0.6; g.lineCap = "round";
    for (const k of [-1, 0, 1]) { g.beginPath(); g.moveTo(x + k * u * 0.05, y); g.quadraticCurveTo(x + k * u * 0.15, y - h * 0.5, x + k * u * 0.25 + sw, y - h * (0.8 + (k === 0 ? 0.2 : 0))); g.stroke(); }   // 가는 띠 잎
    if (i % 2) continue;
    const tx = x + sw * 0.6, ty = y - h * 1.05;
    if (!late) { g.fillStyle = "#a7c66a"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.25; g.beginPath(); g.ellipse(tx, ty, u * 0.1, u * 0.3, 0, 0, TAU); g.fill(); g.stroke(); g.fillStyle = "rgba(245,240,225,0.9)"; g.beginPath(); g.ellipse(tx, ty - u * 0.18, u * 0.035, u * 0.07, 0, 0, TAU); g.fill(); }   // 볼록한 삐비
    else { g.strokeStyle = "#7f8a4a"; g.lineWidth = lw * 0.3; g.beginPath(); g.moveTo(x, y - h * 0.8); g.lineTo(tx, ty); g.stroke(); g.fillStyle = "rgba(250,250,245,0.92)"; g.beginPath(); g.ellipse(tx + sw * 0.3, ty - u * 0.2, u * 0.13, u * 0.38, sw / u * 0.5, 0, TAU); g.fill(); }   // 하얀 띠꽃
  }
  g.restore();
}
function drawVariedTit(x, y, s, now, dir) {   // 650장 곤줄박이: 검은 머리·흰 뺨·주황 배·청회색 날개, 고개를 갸웃
  const g = ctx, lw = lineW(s), tilt = Math.sin(now / 420) > 0.4 ? 0.25 : 0;
  g.save(); g.translate(x, y); g.scale(dir, 1);
  g.fillStyle = "#6f7f8c"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.35;
  g.beginPath(); g.moveTo(-s * 0.22, -s * 0.02); g.lineTo(-s * 0.46, s * 0.1); g.lineTo(-s * 0.42, s * 0.16); g.lineTo(-s * 0.18, s * 0.06); g.closePath(); g.fill(); g.stroke();   // 꽁지
  g.fillStyle = "#d9823b"; g.beginPath(); g.ellipse(0, 0, s * 0.25, s * 0.19, 0, 0, TAU); g.fill(); g.stroke();   // 주황 몸
  g.fillStyle = "#6f7f8c"; g.beginPath(); g.ellipse(-s * 0.06, -s * 0.04, s * 0.17, s * 0.11, -0.2, 0, TAU); g.fill(); g.stroke();   // 청회색 날개
  g.save(); g.translate(s * 0.2, -s * 0.16); g.rotate(tilt);
  g.fillStyle = "#1c1a18"; g.beginPath(); g.arc(0, 0, s * 0.14, 0, TAU); g.fill(); g.stroke();   // 검은 머리
  g.fillStyle = "#f5ecd6"; g.beginPath(); g.ellipse(s * 0.02, s * 0.02, s * 0.08, s * 0.07, 0, 0, TAU); g.fill();   // 크림 뺨
  g.fillStyle = "#e8c48a"; g.beginPath(); g.ellipse(0, -s * 0.09, s * 0.05, s * 0.025, 0, 0, TAU); g.fill();   // 이마 무늬
  g.fillStyle = "#fff"; g.beginPath(); g.arc(s * 0.06, -s * 0.03, s * 0.025, 0, TAU); g.fill(); g.fillStyle = "#000"; g.beginPath(); g.arc(s * 0.065, -s * 0.03, s * 0.014, 0, TAU); g.fill();
  g.fillStyle = "#2a2622"; g.beginPath(); g.moveTo(s * 0.13, -s * 0.02); g.lineTo(s * 0.22, 0); g.lineTo(s * 0.13, s * 0.03); g.fill();   // 부리
  g.restore();
  g.strokeStyle = "#5a4a3a"; g.lineWidth = lw * 0.3; g.beginPath(); g.moveTo(-s * 0.03, s * 0.17); g.lineTo(-s * 0.05, s * 0.27); g.moveTo(s * 0.06, s * 0.17); g.lineTo(s * 0.07, s * 0.27); g.stroke();
  g.restore();
}
function drawTitHand(b, x, y, u, now) {   // 650장: 내민 손바닥에 모이 한 알, 앉으면 곤줄박이가 손가락에
  const g = ctx, lw = lineW(u), hx = x + u * 0.6, hy = y - u * 0.95;
  g.save();
  g.fillStyle = "#f0c9a0"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.4;
  g.beginPath(); g.ellipse(hx, hy, u * 0.2, u * 0.09, 0, 0, TAU); g.fill(); g.stroke();   // 손바닥
  if (b[1] >= 0) { g.fillStyle = "#8a5a2b"; g.beginPath(); g.ellipse(hx, hy - u * 0.05, u * 0.05, u * 0.035, 0, 0, TAU); g.fill(); }   // 모이 한 알
  g.restore();
  if (b[4]) drawVariedTit(hx + u * 0.05, hy - u * 0.42, u * 1.4, now, 1);
  else if (b[1] >= 0) { g.fillStyle = "rgba(60,50,40,0.75)"; g.font = `${Math.round(u * 0.4)}px sans-serif`; g.textAlign = "center"; g.fillText("쉿…", hx, hy - u * 0.35); }
}
function drawWagtail(h, u, now, toX, toY) {   // 649장 할미새: 강가 돌 위 흑백 새가 꽁지를 n번 까딱하고 쉰다 (판마다 n)
  const friend = h[7], bx = friend ? h[2] - 0.9 : h[0], by = friend ? h[3] + 0.4 : h[1];
  const x = toX(bx), y = toY(by); if (!onScreen(x, y, u * 4)) return;
  const g = ctx, lw = lineW(u), s = u * 1.7, n = h[4], beat = 320, cyc = n * beat + 1700, ph = (now + h[5] * 977) % cyc;
  const k = ph < n * beat ? Math.floor(ph / beat) : -1, f = k >= 0 ? (ph % beat) / beat : 0, wag = k >= 0 ? Math.sin(f * Math.PI) : 0;
  g.save();
  g.fillStyle = "#8c877c"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.5; g.beginPath(); g.ellipse(x, y + s * 0.18, s * 0.55, s * 0.22, 0, 0, TAU); g.fill(); g.stroke();   // 돌
  g.fillStyle = "rgba(255,255,255,0.25)"; g.beginPath(); g.ellipse(x - s * 0.15, y + s * 0.1, s * 0.22, s * 0.07, 0, 0, TAU); g.fill();
  const tx = x - s * 0.28, ty = y - s * 0.1;
  g.strokeStyle = "#1c1a18"; g.lineWidth = lw * 0.9; g.lineCap = "round"; g.beginPath(); g.moveTo(tx, ty); g.lineTo(tx - s * 0.42, ty - s * (0.05 - wag * 0.32)); g.stroke();   // 긴 꽁지 (까딱)
  g.strokeStyle = "#f4f2ec"; g.lineWidth = lw * 0.3; g.beginPath(); g.moveTo(tx - s * 0.05, ty + lw * 0.2); g.lineTo(tx - s * 0.4, ty - s * (0.05 - wag * 0.32) + lw * 0.2); g.stroke();   // 꽁지 흰 테
  g.fillStyle = "#2a2724"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.4; g.beginPath(); g.ellipse(x, y - s * 0.14, s * 0.3, s * 0.15, -0.15, 0, TAU); g.fill(); g.stroke();   // 검은 등
  g.fillStyle = "#f3f1ea"; g.beginPath(); g.ellipse(x + s * 0.04, y - s * 0.07, s * 0.22, s * 0.08, -0.1, 0, Math.PI); g.fill();   // 흰 배
  g.fillStyle = "#f3f1ea"; g.strokeStyle = THEME.ink; g.beginPath(); g.arc(x + s * 0.3, y - s * 0.3, s * 0.13, 0, TAU); g.fill(); g.stroke();   // 흰 얼굴
  g.fillStyle = "#1c1a18"; g.beginPath(); g.arc(x + s * 0.3, y - s * 0.36, s * 0.13, Math.PI, TAU); g.fill();   // 검은 정수리
  g.beginPath(); g.arc(x + s * 0.35, y - s * 0.3, s * 0.025, 0, TAU); g.fill();
  g.beginPath(); g.moveTo(x + s * 0.42, y - s * 0.31); g.lineTo(x + s * 0.55, y - s * 0.29); g.lineTo(x + s * 0.42, y - s * 0.27); g.fill();   // 부리
  g.strokeStyle = "#3a3530"; g.lineWidth = lw * 0.3; g.beginPath(); g.moveTo(x - s * 0.02, y); g.lineTo(x - s * 0.04, y + s * 0.12); g.moveTo(x + s * 0.08, y); g.lineTo(x + s * 0.1, y + s * 0.12); g.stroke();   // 다리
  if (k >= 0 && !friend) { g.fillStyle = "rgba(40,35,30,0.85)"; g.font = `bold ${Math.round(u * 0.42)}px sans-serif`; g.textAlign = "center"; g.fillText("까딱", tx - s * 0.5, ty - s * 0.55); }
  if (friend) { g.fillStyle = "#d9534f"; g.font = `${Math.round(u * 0.5)}px sans-serif`; g.textAlign = "center"; g.fillText("♥", x + s * 0.3, y - s * 0.65); }
  g.restore();
}
function drawThistles(e, u, now, toX, toY) {   // 648장 엉겅퀴: 가시 돋친 잎 무리, 여름엔 보랏빛 꽃, 가을엔 하얀 갓털 (불면 날린다)
  const cx = toX(e[0]), cy = toY(e[1]); if (!onScreen(cx, cy, u * 7)) return;
  u = u * 1.25;
  const g = ctx, lw = lineW(u), t = now / 1000, fluff = e[2] === 2;
  const spots = [[0, 0], [-1.6, -0.6], [1.5, -0.4], [-0.8, 0.9], [0.9, 1.0], [-2.4, 0.5], [2.3, 0.6], [0.2, -1.3], [-1.3, -1.6]];
  g.save();
  for (const [ox, oy] of spots) {
    const x = cx + ox * u, y = cy + oy * u * 0.7, sw = Math.sin(t * 1.3 + ox * 2) * u * 0.05, h = u * (1.1 + ((ox * 7 + oy * 3) % 3 + 3) % 3 * 0.18);
    g.fillStyle = fluff ? "#7f8a4a" : "#557f36"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.35;
    for (const sd of [-1, 1]) { g.beginPath(); g.moveTo(x, y); for (let k = 1; k <= 4; k++) g.lineTo(x + sd * k * u * 0.15, y - k * u * 0.06 + (k % 2 ? -u * 0.1 : u * 0.05)); g.lineTo(x + sd * u * 0.7, y - u * 0.08); g.lineTo(x + sd * u * 0.2, y + u * 0.06); g.closePath(); g.fill(); g.stroke(); }   // 바닥 가시 잎
    g.strokeStyle = fluff ? "#6d6a3a" : "#4b6e2e"; g.lineWidth = lw * 0.5; g.beginPath(); g.moveTo(x, y); g.quadraticCurveTo(x + sw * 0.5, y - h * 0.5, x + sw, y - h); g.stroke();   // 줄기
    g.fillStyle = fluff ? "#7f8a4a" : "#5d8a3c"; g.beginPath(); g.moveTo(x + sw * 0.4, y - h * 0.45); g.lineTo(x + sw * 0.4 + u * 0.28, y - h * 0.6); g.lineTo(x + sw * 0.4 + u * 0.12, y - h * 0.5); g.closePath(); g.fill();   // 줄기 잎
    const hx = x + sw, hy = y - h;
    g.fillStyle = "#6f8f45"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.3; g.beginPath(); g.ellipse(hx, hy + u * 0.05, u * 0.17, u * 0.15, 0, 0, TAU); g.fill(); g.stroke();   // 꽃받침 공
    if (!fluff) { g.fillStyle = "#9b4fa6"; for (let k = 0; k < 9; k++) { const a = -Math.PI * (0.1 + 0.8 * k / 8); g.beginPath(); g.ellipse(hx + Math.cos(a) * u * 0.14, hy - u * 0.04 + Math.sin(a) * u * 0.16, u * 0.05, u * 0.12, a + Math.PI / 2, 0, TAU); g.fill(); } g.fillStyle = "#c27acb"; g.beginPath(); g.ellipse(hx, hy - u * 0.1, u * 0.1, u * 0.06, 0, 0, TAU); g.fill(); }   // 보랏빛 꽃술
    else { g.fillStyle = "rgba(250,250,245,0.92)"; g.beginPath(); g.arc(hx, hy - u * 0.14, u * 0.24, 0, TAU); g.fill(); g.strokeStyle = "rgba(200,200,190,0.8)"; g.lineWidth = lw * 0.2; for (let k = 0; k < 8; k++) { const a = k * TAU / 8; g.beginPath(); g.moveTo(hx, hy - u * 0.14); g.lineTo(hx + Math.cos(a) * u * 0.24, hy - u * 0.14 + Math.sin(a) * u * 0.24); g.stroke(); } }   // 하얀 갓털
  }
  if (fluff) { const n = e[6] ? 26 : 5; for (let i = 0; i < n; i++) { const s = i * 1.618, ph = (t * (e[6] ? 0.25 : 0.08) + s) % 1, fx = cx + (Math.sin(s * 3) * 2 + ph * 4) * u + Math.sin(t * 2 + s) * u * 0.2, fy = cy - u * 1.2 - ph * u * 4; g.fillStyle = `rgba(255,255,250,${0.9 * (1 - ph)})`; g.beginPath(); g.arc(fx, fy, u * 0.1, 0, TAU); g.fill(); g.strokeStyle = `rgba(255,255,250,${0.6 * (1 - ph)})`; g.lineWidth = lw * 0.2; g.beginPath(); g.moveTo(fx, fy); g.lineTo(fx, fy + u * 0.15); g.stroke(); } }   // 날리는 갓털
  g.restore();
}
function drawWaterStriders(q, u, now, toX, toY) {   // 647장 소금쟁이: 고인 물낯 위로 긴 다리 소금쟁이들이 미끄러지고, 톡톡 치면 물결 따라 몰려온다
  const cx = toX(q[0]), cy = toY(q[1]); if (!onScreen(cx, cy, u * 6)) return;
  u = u * 1.5;
  const g = ctx, lw = lineW(u), rx = u * 1.9, ry = u * 0.95, tap = q[7], t = now / 1000;
  g.save();
  g.fillStyle = "rgba(52,92,104,0.55)"; g.beginPath(); g.ellipse(cx, cy, rx, ry, 0, 0, TAU); g.fill();   // 고인 물
  g.strokeStyle = "rgba(230,240,235,0.35)"; g.lineWidth = lw * 0.4; g.beginPath(); g.ellipse(cx - rx * 0.25, cy - ry * 0.35, rx * 0.4, ry * 0.12, 0, 0, TAU); g.stroke();   // 하늘 비침
  g.strokeStyle = "rgba(90,120,60,0.8)"; g.lineWidth = lw * 0.5;
  for (let k = 0; k < 7; k++) { const a = -2.6 + k * 0.28, bx = cx + Math.cos(a) * rx * 1.02, by = cy + Math.sin(a) * ry * 1.02; g.beginPath(); g.moveTo(bx, by); g.lineTo(bx + Math.sin(k * 1.7) * u * 0.12, by - u * (0.35 + (k % 3) * 0.12)); g.stroke(); }   // 물가 풀
  if (tap) for (let k = 0; k < 3; k++) { const ph = ((t * 0.9 + k / 3) % 1); g.strokeStyle = `rgba(235,245,240,${0.7 * (1 - ph)})`; g.lineWidth = lw * 0.5; g.beginPath(); g.ellipse(cx + u * 0.3, cy, rx * 0.15 + ph * rx * 0.6, ry * 0.15 + ph * ry * 0.6, 0, 0, TAU); g.stroke(); }   // 톡톡 물결
  for (let i = 0; i < 6; i++) {
    const s = i * 2.39, wx = Math.sin(t * 0.35 + s) * 0.62 + Math.sin(t * 0.9 + s * 2) * 0.12, wy = Math.cos(t * 0.27 + s * 1.3) * 0.55;
    const k = tap ? 0.5 : 1, x = cx + u * 0.3 * (tap ? 1 : 0) + wx * rx * k, y = cy + wy * ry * k, h = Math.atan2(Math.cos(t * 0.35 + s) * 0.35, -Math.sin(t * 0.27 + s * 1.3) * 0.3), c = Math.cos(h), sn = Math.sin(h), L = u * 0.5;
    g.fillStyle = "rgba(255,255,255,0.35)";
    for (const [fx, fy] of [[0.9, 0.55], [0.9, -0.55], [-0.75, 0.7], [-0.75, -0.7]]) { const px = x + (fx * c - fy * sn) * L, py = y + (fx * sn + fy * c) * L * 0.6; g.beginPath(); g.ellipse(px, py, u * 0.06, u * 0.03, 0, 0, TAU); g.fill(); }   // 발 밑 오목한 물낯
    g.strokeStyle = "#2b2418"; g.lineWidth = lw * 0.4;
    for (const [fx, fy] of [[0.9, 0.55], [0.9, -0.55], [-0.75, 0.7], [-0.75, -0.7]]) { const kx = x + (fx * 0.45 * c - fy * 0.6 * sn) * L, ky = y + (fx * 0.45 * sn + fy * 0.6 * c) * L * 0.6 - u * 0.05; g.beginPath(); g.moveTo(x, y - u * 0.04); g.lineTo(kx, ky); g.lineTo(x + (fx * c - fy * sn) * L, y + (fx * sn + fy * c) * L * 0.6); g.stroke(); }   // 긴 다리
    g.fillStyle = "#3a3020"; g.beginPath(); g.ellipse(x, y - u * 0.04, u * 0.2, u * 0.055, h, 0, TAU); g.fill();   // 가는 몸
  }
  g.restore();
}
function drawWren(n, u, now, toX, toY) {   // 646장 굴뚝새: 집 처마 끝에 앉은 손가락만 한 갈색 새, 꼬리를 바짝 세우고 고개를 까딱
  const x = toX(n[0]) + u * 2.0, y = toY(n[1]) - u * 1.45; if (!onScreen(x, y, u * 3)) return;
  const g = ctx, lw = lineW(u), s = u * 1.1, bob = Math.sin(now / 260) > 0.6 ? u * 0.06 : 0, sing = Math.sin(now / 1900) > 0.5;
  g.save(); g.translate(0, bob);
  g.fillStyle = "#7a5636"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.45;
  g.beginPath(); g.moveTo(x - s * 0.2, y - s * 0.05); g.lineTo(x - s * 0.42, y - s * 0.6); g.lineTo(x - s * 0.28, y - s * 0.62); g.lineTo(x - s * 0.08, y - s * 0.1); g.closePath(); g.fill(); g.stroke();   // 바짝 선 꼬리
  g.beginPath(); g.ellipse(x, y, s * 0.3, s * 0.24, 0, 0, TAU); g.fill(); g.stroke();   // 동그란 몸
  g.strokeStyle = "rgba(40,25,10,0.5)"; g.lineWidth = lw * 0.3; for (let k = -1; k <= 1; k++) { g.beginPath(); g.moveTo(x + k * s * 0.1 - s * 0.05, y - s * 0.12); g.lineTo(x + k * s * 0.1 + s * 0.05, y - s * 0.02); g.stroke(); }   // 잔 줄무늬
  g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.45; g.fillStyle = "#86603d"; g.beginPath(); g.arc(x + s * 0.26, y - s * 0.16, s * 0.14, 0, TAU); g.fill(); g.stroke();   // 머리
  g.strokeStyle = "#e9dcc2"; g.lineWidth = lw * 0.35; g.beginPath(); g.moveTo(x + s * 0.18, y - s * 0.22); g.lineTo(x + s * 0.34, y - s * 0.22); g.stroke();   // 흰 눈썹
  g.fillStyle = "#1a1208"; g.beginPath(); g.arc(x + s * 0.3, y - s * 0.17, s * 0.03, 0, TAU); g.fill();
  g.beginPath(); g.moveTo(x + s * 0.39, y - s * 0.17); g.lineTo(x + s * 0.52, y - s * (sing ? 0.22 : 0.15)); g.lineTo(x + s * 0.39, y - s * 0.12); g.fill();   // 부리
  if (sing) { g.fillStyle = "rgba(60,45,30,0.85)"; g.font = `bold ${Math.round(u * 0.55)}px sans-serif`; g.textAlign = "left"; g.fillText("찌르르", x + s * 0.6, y - s * 0.4); }
  g.restore();
}
function drawPlantain(c, u, now, toX, toY) {   // 645장 질경이: 발길 잦은 4m 칸에 납작 엎드린 로제트 잎(무성할수록 여럿·크게), 여름이면 이삭 대
  const cx = toX(c[0]), cy = toY(c[1]); if (!onScreen(cx, cy, u * 3)) return;
  const g = ctx, n = 1 + c[2] * 2, summer = S.wx && S.wx.season === "여름";
  g.save();
  g.fillStyle = `rgba(140,112,72,${0.1 + 0.07 * c[2]})`; g.beginPath(); g.ellipse(cx, cy, u * 2.3, u * 1.5, 0, 0, TAU); g.fill();   // 밟혀 반들반들한 길바닥
  for (let i = 0; i < n; i++) {
    const hx = hash(Math.round(c[0] * 10) + i * 7, Math.round(c[1] * 10)), hy = hash(Math.round(c[1] * 10) + i * 13, Math.round(c[0] * 10) + 3);
    const x = cx + (hx - 0.5) * u * 3.2, y = cy + (hy - 0.5) * u * 2.4, s = u * (0.28 + c[2] * 0.08 + hx * 0.1), rot = hx * TAU;
    for (let k = 0; k < 6; k++) { const a = rot + k * TAU / 6; g.fillStyle = k % 2 ? "#5b8a36" : "#6c9c42"; g.beginPath(); g.ellipse(x + Math.cos(a) * s * 0.7, y + Math.sin(a) * s * 0.42, s * 0.72, s * 0.42, a, 0, TAU); g.fill(); }   // 넓적한 잎
    g.strokeStyle = "rgba(225,235,190,0.55)"; g.lineWidth = Math.max(0.6, u * 0.025); for (let k = 0; k < 6; k++) { const a = rot + k * TAU / 6; g.beginPath(); g.moveTo(x, y); g.lineTo(x + Math.cos(a) * s * 1.3, y + Math.sin(a) * s * 0.8); g.stroke(); }   // 잎맥
    if (summer && c[2] >= 2 && i % 2 === 0) { g.strokeStyle = "#7a6c3c"; g.lineWidth = Math.max(1, u * 0.05); const sw = Math.sin(now / 1100 + i) * u * 0.06; g.beginPath(); g.moveTo(x, y); g.lineTo(x + sw, y - u * 0.9); g.stroke(); g.lineWidth = Math.max(1.5, u * 0.09); g.beginPath(); g.moveTo(x + sw, y - u * 0.55); g.lineTo(x + sw, y - u * 0.9); g.stroke(); }   // 이삭 대
  }
  g.restore();
}
function drawGujeolcho(n, u, now, toX, toY) {   // 643장 구절초: 풀밭 한 무리. 가을이면 흰 꽃잎 끝 연분홍 들국화가 바람에 살랑, 아니면 깃 모양 잎만
  const cx = toX(n[0]), cy = toY(n[1]); if (!onScreen(cx, cy, u * 6)) return;
  const g = ctx, lw = lineW(u);
  g.save();
  for (let i = 0; i < 34; i++) {
    const h = hash(i * 31 + 7), a = h * TAU, r = Math.sqrt(hash(i * 17 + 3)) * u * 3.2, x = cx + Math.cos(a) * r, y = cy + Math.sin(a) * r * 0.55, sw = Math.sin(now / 900 + i) * u * 0.08, st = u * (0.55 + hash(i * 5 + 1) * 0.4);
    g.strokeStyle = "#5f8a3a"; g.lineWidth = lw * 0.5; g.beginPath(); g.moveTo(x, y); g.quadraticCurveTo(x + sw, y - st * 0.5, x + sw * 2, y - st); g.stroke();
    g.fillStyle = "#6f9a44"; g.beginPath(); g.ellipse(x + sw * 0.6 + u * 0.1, y - st * 0.35, u * 0.12, u * 0.05, 0.5, 0, TAU); g.fill();   // 깃 잎
    if (!n[2]) continue;
    const fx = x + sw * 2, fy = y - st, s = u * (0.2 + hash(i * 13 + 9) * 0.08);
    for (let k = 0; k < 10; k++) { const b = k * TAU / 10; g.fillStyle = k % 2 ? "#fbf6f4" : "#f6e2e8"; g.beginPath(); g.ellipse(fx + Math.cos(b) * s * 0.6, fy + Math.sin(b) * s * 0.42, s * 0.42, s * 0.13, b, 0, TAU); g.fill(); }
    g.fillStyle = "#e8b83a"; g.beginPath(); g.arc(fx, fy, s * 0.28, 0, TAU); g.fill();
  }
  g.restore();
}
function drawShrikeLarder(n, u, now, toX, toY) {   // 642장 때까치: 가시 끝에 꿴 메뚜기 꼬치(높이 = 올겨울 눈), 곁 가지에 앉은 때까치가 꼬리를 빙빙
  const x = toX(n[0]) + u * 1.4, y = toY(n[1]) + u * 0.3; if (!onScreen(x, y, u * 5)) return;
  const g = ctx, lw = lineW(u), hgt = [0.5, 1.2, 2.0][n[3] || 0];
  g.save(); g.translate(x, y); g.scale(1.6, 1.6); g.translate(-x, -y); g.strokeStyle = "#5a4630"; g.lineWidth = lw * 1.1; g.lineCap = "round";
  g.beginPath(); g.moveTo(x, y); g.lineTo(x + u * 0.1, y - u * 2.4); g.stroke();   // 가시 줄기
  g.lineWidth = lw * 0.6; for (let k = 0; k < 7; k++) { const yy = y - u * (0.3 + k * 0.32), sd = k % 2 ? 1 : -1; g.beginPath(); g.moveTo(x + u * 0.05, yy); g.lineTo(x + sd * u * 0.28, yy - u * 0.12); g.stroke(); }   // 가시
  const py = y - u * hgt;   // 꼬치
  g.fillStyle = "#b0903a"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.45; g.beginPath(); g.ellipse(x + u * 0.42, py, u * 0.36, u * 0.11, -0.4, 0, TAU); g.fill(); g.stroke();
  g.beginPath(); g.moveTo(x + u * 0.3, py + u * 0.02); g.lineTo(x + u * 0.2, py + u * 0.25); g.moveTo(x + u * 0.45, py); g.lineTo(x + u * 0.55, py + u * 0.25); g.stroke();   // 메뚜기 다리
  const bx = x - u * 0.45, by = y - u * 2.2, s = u * 0.75, wag = Math.sin(now / 300) * 0.5;   // 때까치
  g.fillStyle = "#a8714a"; g.beginPath(); g.ellipse(bx, by, s * 0.28, s * 0.2, 0, 0, TAU); g.fill(); g.stroke();
  g.fillStyle = "#e9d8b8"; g.beginPath(); g.ellipse(bx + s * 0.04, by + s * 0.08, s * 0.18, s * 0.1, 0, 0, TAU); g.fill();
  g.fillStyle = "#8a5a36"; g.beginPath(); g.arc(bx + s * 0.25, by - s * 0.15, s * 0.15, 0, TAU); g.fill(); g.stroke();   // 큰 머리
  g.fillStyle = "#1a1208"; g.beginPath(); g.moveTo(bx + s * 0.13, by - s * 0.2); g.lineTo(bx + s * 0.38, by - s * 0.17); g.lineTo(bx + s * 0.36, by - s * 0.12); g.lineTo(bx + s * 0.13, by - s * 0.14); g.fill();   // 검은 눈선
  g.beginPath(); g.moveTo(bx + s * 0.38, by - s * 0.15); g.lineTo(bx + s * 0.5, by - s * 0.1); g.lineTo(bx + s * 0.38, by - s * 0.08); g.fill();   // 갈고리 부리
  g.strokeStyle = "#5d4630"; g.lineWidth = lw * 1.0; g.beginPath(); g.moveTo(bx - s * 0.25, by); g.lineTo(bx - s * 0.6, by + s * (0.1 + wag * 0.4)); g.stroke();   // 빙빙 도는 꼬리
  g.restore();
}
function drawMandarinDucks(n, u, now, toX, toY) {   // 641장 원앙: 물가에 꼭 붙어 떠 있는 한 쌍. 수컷은 주황 돛깃·흰 눈썹, 암컷은 잿빛 갈색에 흰 눈테
  const cx = toX(n[0]), cy = toY(n[1]); if (!onScreen(cx, cy, u * 4)) return;
  const g = ctx, lw = lineW(u), s = u * 1.6, drift = Math.sin(now / 2600) * u * 0.4;
  g.save();
  [[1, -0.55], [0, 0.55]].forEach(([male, off], i) => {
    const x = cx + drift + off * s, y = cy + Math.sin(now / 700 + i * 1.7) * u * 0.06, dir = n[2] > n[0] ? 1 : -1;
    g.strokeStyle = `rgba(235,245,255,${0.5 + 0.2 * Math.sin(now / 500 + i)})`; g.lineWidth = lw * 0.5;
    g.beginPath(); g.ellipse(x, y + s * 0.12, s * 0.6, s * 0.16, 0, 0, TAU); g.stroke();   // 물결
    g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.5;
    g.fillStyle = male ? "#b8743a" : "#8a7d6e"; g.beginPath(); g.ellipse(x, y, s * 0.48, s * 0.26, 0, 0, TAU); g.fill(); g.stroke();   // 몸
    if (male) { g.fillStyle = "#f08a2a"; g.beginPath(); g.moveTo(x - dir * s * 0.05, y - s * 0.15); g.quadraticCurveTo(x - dir * s * 0.2, y - s * 0.6, x - dir * s * 0.38, y - s * 0.15); g.closePath(); g.fill(); g.stroke(); }   // 은행잎 돛깃
    const hx = x + dir * s * 0.38, hy = y - s * 0.32;
    g.fillStyle = male ? "#2f5d4a" : "#8a7d6e"; g.beginPath(); g.arc(hx, hy, s * 0.2, 0, TAU); g.fill(); g.stroke();   // 머리
    if (male) { g.fillStyle = "#f1ece0"; g.beginPath(); g.ellipse(hx - dir * s * 0.06, hy - s * 0.02, s * 0.14, s * 0.05, dir * 0.4, 0, TAU); g.fill(); g.fillStyle = "#d9893a"; g.beginPath(); g.ellipse(hx + dir * s * 0.02, hy + s * 0.12, s * 0.12, s * 0.06, 0, 0, TAU); g.fill(); }   // 흰 눈썹·주황 뺨
    else { g.strokeStyle = "#f1ece0"; g.lineWidth = lw * 0.4; g.beginPath(); g.arc(hx + dir * s * 0.05, hy - s * 0.03, s * 0.06, 0, TAU); g.moveTo(hx + dir * s * 0.05 - dir * s * 0.06, hy - s * 0.03); g.lineTo(hx - dir * s * 0.12, hy); g.stroke(); g.strokeStyle = THEME.ink; }   // 흰 눈테
    g.fillStyle = "#1a1208"; g.beginPath(); g.arc(hx + dir * s * 0.05, hy - s * 0.03, s * 0.035, 0, TAU); g.fill();
    g.fillStyle = male ? "#d23a2a" : "#6e6458"; g.beginPath(); g.moveTo(hx + dir * s * 0.17, hy); g.lineTo(hx + dir * s * 0.33, hy + s * 0.04); g.lineTo(hx + dir * s * 0.17, hy + s * 0.08); g.fill();   // 부리
  });
  g.restore();
}
function drawPetroglyphs(n, u, now, toX, toY) {   // 640장 암각화: 너른 바위 벽에 쪼아 새긴 그림들(사람·해·물고기·사슴·멧돼지·곰·집), 내 것은 갓 쪼아 밝게
  const x = toX(n[6]), y = toY(n[7]); if (!onScreen(x, y, u * 6)) return;
  const g = ctx, lw = lineW(u), W_ = u * 5.6, H_ = u * 3.2, top = y - H_ - u * 0.2;
  g.save();
  g.fillStyle = "rgba(0,0,0,0.18)"; g.beginPath(); g.ellipse(x, y + u * 0.1, W_ * 0.55, u * 0.4, 0, 0, TAU); g.fill();
  g.fillStyle = "#9a9184"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.7;
  g.beginPath(); g.moveTo(x - W_ / 2, y); g.lineTo(x - W_ / 2 + u * 0.2, top + u * 0.4); g.quadraticCurveTo(x - W_ * 0.2, top - u * 0.2, x + u * 0.3, top); g.quadraticCurveTo(x + W_ * 0.4, top - u * 0.1, x + W_ / 2, top + u * 0.5); g.lineTo(x + W_ / 2 - u * 0.1, y); g.closePath(); g.fill(); g.stroke();   // 바위 벽
  g.fillStyle = "rgba(255,255,255,0.12)"; g.beginPath(); g.ellipse(x - W_ * 0.15, top + u * 0.5, W_ * 0.3, u * 0.25, -0.1, 0, TAU); g.fill();
  g.strokeStyle = "rgba(60,50,40,0.35)"; g.lineWidth = lw * 0.4; g.beginPath(); g.moveTo(x + W_ * 0.25, top + u * 0.3); g.lineTo(x + W_ * 0.18, y - u * 0.6); g.stroke();   // 금
  const wall = n[4] || [], cols = 5, cw = (W_ - u * 0.8) / cols, ch = (H_ - u * 0.6) / 3;
  wall.slice(-15).forEach((w, i) => {
    const cx = x - W_ / 2 + u * 0.4 + cw * (i % cols + 0.5), cy = top + u * 0.45 + ch * (Math.floor(i / cols) + 0.5), s = Math.min(cw, ch) * 0.5;
    g.strokeStyle = w[2] ? "#f1e6cf" : "#5d554a"; g.fillStyle = g.strokeStyle; g.lineWidth = lw * (w[2] ? 0.75 : 0.6); g.lineCap = "round"; g.beginPath();
    const p = w[0];
    if (p === "사람") { g.arc(cx, cy - s * 0.6, s * 0.22, 0, TAU); g.moveTo(cx, cy - s * 0.38); g.lineTo(cx, cy + s * 0.3); g.moveTo(cx - s * 0.5, cy - s * 0.1); g.lineTo(cx + s * 0.5, cy - s * 0.2); g.moveTo(cx, cy + s * 0.3); g.lineTo(cx - s * 0.35, cy + s * 0.85); g.moveTo(cx, cy + s * 0.3); g.lineTo(cx + s * 0.35, cy + s * 0.85); }
    else if (p === "해") { g.arc(cx, cy, s * 0.35, 0, TAU); for (let k = 0; k < 8; k++) { const a = k * Math.PI / 4; g.moveTo(cx + Math.cos(a) * s * 0.5, cy + Math.sin(a) * s * 0.5); g.lineTo(cx + Math.cos(a) * s * 0.8, cy + Math.sin(a) * s * 0.8); } }
    else if (p === "물고기") { g.moveTo(cx - s * 0.7, cy); g.quadraticCurveTo(cx, cy - s * 0.6, cx + s * 0.5, cy); g.quadraticCurveTo(cx, cy + s * 0.6, cx - s * 0.7, cy); g.moveTo(cx + s * 0.5, cy); g.lineTo(cx + s * 0.85, cy - s * 0.35); g.lineTo(cx + s * 0.85, cy + s * 0.35); g.closePath(); }
    else if (p === "사슴") { g.moveTo(cx - s * 0.6, cy); g.lineTo(cx + s * 0.4, cy); g.moveTo(cx - s * 0.5, cy); g.lineTo(cx - s * 0.55, cy + s * 0.6); g.moveTo(cx + s * 0.3, cy); g.lineTo(cx + s * 0.35, cy + s * 0.6); g.moveTo(cx + s * 0.4, cy); g.lineTo(cx + s * 0.6, cy - s * 0.5); g.moveTo(cx + s * 0.6, cy - s * 0.5); g.lineTo(cx + s * 0.4, cy - s * 0.95); g.moveTo(cx + s * 0.6, cy - s * 0.5); g.lineTo(cx + s * 0.85, cy - s * 0.9); }
    else if (p === "멧돼지") { g.ellipse(cx, cy, s * 0.6, s * 0.35, 0, 0, TAU); g.moveTo(cx + s * 0.6, cy); g.lineTo(cx + s * 0.85, cy - s * 0.15); g.moveTo(cx - s * 0.35, cy + s * 0.3); g.lineTo(cx - s * 0.35, cy + s * 0.65); g.moveTo(cx + s * 0.3, cy + s * 0.3); g.lineTo(cx + s * 0.3, cy + s * 0.65); }
    else if (p === "곰") { g.ellipse(cx, cy + s * 0.1, s * 0.55, s * 0.45, 0, 0, TAU); g.moveTo(cx + s * 0.62, cy - s * 0.4); g.arc(cx + s * 0.4, cy - s * 0.4, s * 0.22, 0, TAU); }
    else if (p === "집") { g.moveTo(cx - s * 0.7, cy + s * 0.6); g.lineTo(cx - s * 0.7, cy); g.lineTo(cx, cy - s * 0.7); g.lineTo(cx + s * 0.7, cy); g.lineTo(cx + s * 0.7, cy + s * 0.6); g.closePath(); g.moveTo(cx - s * 0.15, cy + s * 0.6); g.lineTo(cx - s * 0.15, cy + s * 0.15); g.lineTo(cx + s * 0.15, cy + s * 0.15); g.lineTo(cx + s * 0.15, cy + s * 0.6); }
    g.stroke();
  });
  g.restore();
}
function drawTreeFrog(n, u, now, toX, toY) {   // 639장 청개구리: 잎사귀 위 손톱만 한 연두 개구리가 울음주머니를 부풀려 개굴개굴. 들었으면 남은 분
  const x = toX(n[0]), y = toY(n[1]) - u * 0.5; if (!onScreen(x, y, u * 3)) return;
  const g = ctx, lw = lineW(u), s = u * 1.25, puff = Math.max(0, Math.sin(now / 160)) * (Math.sin(now / 1700) > -0.2 ? 1 : 0);
  g.save();
  g.fillStyle = "#4f8f36"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.5;
  g.beginPath(); g.ellipse(x, y + s * 0.35, s * 0.9, s * 0.32, -0.2, 0, TAU); g.fill(); g.stroke();   // 넓은 잎
  g.strokeStyle = "rgba(255,255,255,0.35)"; g.beginPath(); g.moveTo(x - s * 0.8, y + s * 0.5); g.lineTo(x + s * 0.8, y + s * 0.2); g.stroke();
  g.strokeStyle = THEME.ink; g.fillStyle = "#8fd14f";
  for (const sd of [-1, 1]) { g.beginPath(); g.ellipse(x + sd * s * 0.3, y + s * 0.22, s * 0.16, s * 0.08, sd * 0.5, 0, TAU); g.fill(); g.stroke(); }   // 뒷다리
  g.beginPath(); g.ellipse(x, y, s * 0.32, s * 0.24, 0, 0, TAU); g.fill(); g.stroke();   // 몸
  if (puff > 0.05) { g.fillStyle = "rgba(240,235,190,0.95)"; g.beginPath(); g.arc(x, y + s * 0.1, s * (0.08 + puff * 0.16), 0, TAU); g.fill(); g.stroke(); }   // 울음주머니
  g.fillStyle = "#8fd14f"; for (const sd of [-1, 1]) { g.beginPath(); g.arc(x + sd * s * 0.15, y - s * 0.2, s * 0.09, 0, TAU); g.fill(); g.stroke(); g.fillStyle = "#1a1208"; g.beginPath(); g.arc(x + sd * s * 0.15, y - s * 0.2, s * 0.045, 0, TAU); g.fill(); g.fillStyle = "#8fd14f"; }   // 눈
  g.fillStyle = "#3b2a1a"; g.beginPath(); g.moveTo(x - s * 0.28, y - s * 0.05); g.lineTo(x - s * 0.4, y + s * 0.05); g.lineTo(x - s * 0.18, y + s * 0.02); g.fill();   // 눈 뒤 갈색 줄
  if (puff > 0.5) { g.fillStyle = "rgba(40,60,30,0.9)"; g.font = `bold ${Math.round(u * 0.7)}px sans-serif`; g.textAlign = "left"; g.fillText("개굴개굴", x + s * 0.55, y - s * 0.1); }
  if (n[2] && n[3] != null) { g.fillStyle = "rgba(30,50,80,0.85)"; g.font = `bold ${Math.round(u * 0.5)}px sans-serif`; g.textAlign = "center"; g.fillText(`☔ ${Math.max(1, Math.round(n[3] / 60))}분`, x, y - s * 0.9); }
  g.restore();
}
function drawSkylark(n, u, now, toX, toY) {   // 637장 종다리: 하늘 높이 떠 지지배배(날갯짓·음표) → 툭 내려앉아 풀끝만 살랑살랑 → 둥지(알 넷, 찾은 날만)
  const g = ctx, lw = lineW(u);
  g.save();
  if (n[2] === 0 && !n[9]) {
    const x = toX(n[0]), y = toY(n[1]) - u * (3.6 + Math.sin(now / 900) * 0.5) - u * 1.2 * Math.min(1, n[3] * 4), s = u * 1.05, f = Math.sin(now / 60);
    if (onScreen(x, y, u * 4)) {
      g.fillStyle = "rgba(0,0,0,0.12)"; g.beginPath(); g.ellipse(toX(n[0]), toY(n[1]), s * 0.5, s * 0.18, 0, 0, TAU); g.fill();   // 땅 그림자
      g.fillStyle = "#9b7f5c"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.5;
      for (const sd of [-1, 1]) { g.beginPath(); g.moveTo(x, y); g.quadraticCurveTo(x + sd * s * 0.6, y - s * (0.2 + f * 0.5), x + sd * s * 1.1, y - s * f * 0.4); g.quadraticCurveTo(x + sd * s * 0.6, y + s * 0.15, x, y + s * 0.1); g.fill(); g.stroke(); }   // 파닥이는 날개
      g.beginPath(); g.ellipse(x, y, s * 0.22, s * 0.38, 0, 0, TAU); g.fill(); g.stroke();   // 몸
      g.beginPath(); g.moveTo(x - s * 0.08, y - s * 0.45); g.lineTo(x, y - s * 0.72); g.lineTo(x + s * 0.08, y - s * 0.45); g.fill(); g.stroke();   // 머리깃
      g.fillStyle = "#5c4630"; g.beginPath(); g.moveTo(x - s * 0.12, y + s * 0.3); g.lineTo(x, y + s * 0.62); g.lineTo(x + s * 0.12, y + s * 0.3); g.fill();   // 꼬리
      g.fillStyle = "rgba(60,45,30,0.85)"; g.font = `bold ${Math.round(u * 0.75)}px sans-serif`; g.textAlign = "center";
      for (let k = 0; k < 3; k++) { const t = ((now / 1300) + k / 3) % 1; g.globalAlpha = 1 - t; g.fillText(k % 2 ? "♪" : "♫", x + (k - 1) * u * 0.9 + Math.sin(t * 6) * u * 0.2, y - u * 0.6 - t * u * 1.6); }   // 지지배배
      g.globalAlpha = 1;
    }
  } else if (n[2] === 1 && !n[9] && n[4] != null) {
    const x = toX(n[4]), y = toY(n[5]);
    if (onScreen(x, y, u * 2)) {
      g.strokeStyle = "#3f6b1f"; g.lineWidth = lw * 1.3; g.lineCap = "round";
      for (let k = -3; k <= 3; k++) { const sw = Math.sin(now / 110 + k) * u * 0.45; g.beginPath(); g.moveTo(x + k * u * 0.18, y); g.quadraticCurveTo(x + k * u * 0.2 + sw * 0.5, y - u * 0.7, x + k * u * 0.24 + sw, y - u * 1.3); g.stroke(); }   // 살랑이는 풀끝
      g.fillStyle = "rgba(255,255,255,0.55)"; for (let k = 0; k < 2; k++) { const t = ((now / 700) + k / 2) % 1; g.globalAlpha = 1 - t; g.beginPath(); g.arc(x + (k ? 1 : -1) * u * 0.5, y - u * (0.9 + t * 0.4), u * 0.06, 0, TAU); g.fill(); }
      g.globalAlpha = 1;
    }
  } else if (n[2] === 2 && n[8] && n[6] != null) {
    const x = toX(n[6]), y = toY(n[7]), s = u * 0.7;
    if (onScreen(x, y, u * 2)) {
      g.fillStyle = "#a88a55"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.5; g.beginPath(); g.ellipse(x, y, s * 0.6, s * 0.32, 0, 0, TAU); g.fill(); g.stroke();   // 오목한 풀 둥지
      g.fillStyle = "#6e5838"; g.beginPath(); g.ellipse(x, y - s * 0.02, s * 0.42, s * 0.2, 0, 0, TAU); g.fill();
      for (const [ex, ey] of [[-0.18, -0.04], [0.06, -0.08], [-0.04, 0.07], [0.2, 0.04]]) { g.fillStyle = "#d9cdb0"; g.beginPath(); g.ellipse(x + ex * s, y + ey * s, s * 0.11, s * 0.08, 0.3, 0, TAU); g.fill(); g.fillStyle = "#7a6648"; g.beginPath(); g.arc(x + ex * s + s * 0.03, y + ey * s, s * 0.022, 0, TAU); g.fill(); }   // 점박이 알 넷
    }
  }
  g.restore();
}
function drawBaskTurtle(n, u, now, toX, toY) {   // 636장 남생이: 강가 납작 바위 위에서 목을 쭉 빼고 볕을 쬔다. 도망갔으면 물결만
  const x = toX(n[0]), y = toY(n[1]); if (!onScreen(x, y, u * 3)) return;
  const g = ctx, lw = lineW(u), s = u * 1.15, d = n[2];
  g.save();
  g.fillStyle = "#8f8a80"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.6;
  g.beginPath(); g.ellipse(x - d * u * 0.4, y, u * 1.7, u * 0.7, 0, 0, TAU); g.fill(); g.stroke();   // 납작 바위
  g.fillStyle = "rgba(255,255,255,0.18)"; g.beginPath(); g.ellipse(x - d * u * 0.6, y - u * 0.15, u * 0.9, u * 0.25, 0, 0, TAU); g.fill();
  if (!n[3]) {   // 퐁당 물결
    const t = (now / 1400) % 1; g.strokeStyle = `rgba(230,245,255,${0.7 * (1 - t)})`; g.lineWidth = lw * 0.6;
    g.beginPath(); g.ellipse(x - d * u * 2.2, y + u * 0.2, u * (0.3 + t * 1.2), u * (0.12 + t * 0.45), 0, 0, TAU); g.stroke();
    g.restore(); return;
  }
  const bx = x - d * u * 0.4, by = y - u * 0.35, neck = 0.25 + Math.max(0, Math.sin(now / 2600)) * 0.12;
  g.fillStyle = "#4f5a3a"; for (const [lx, ly] of [[-0.55, 0.15], [0.55, 0.15], [-0.45, -0.25], [0.45, -0.25]]) { g.beginPath(); g.ellipse(bx + lx * s, by + ly * s, s * 0.16, s * 0.1, 0, 0, TAU); g.fill(); }   // 발
  g.beginPath(); g.ellipse(bx - d * s * (0.75 + neck), by - s * 0.15, s * 0.22, s * 0.15, 0, 0, TAU); g.fill(); g.stroke();   // 쭉 뺀 머리 (물 쪽)
  g.fillStyle = "#e8d05a"; g.beginPath(); g.arc(bx - d * s * (0.82 + neck), by - s * 0.2, s * 0.035, 0, TAU); g.fill();   // 노란 줄무늬 눈가
  g.fillStyle = "#4a5a32"; g.beginPath(); g.ellipse(bx, by - s * 0.15, s * 0.62, s * 0.4, 0, Math.PI, 0); g.lineTo(bx + s * 0.62, by); g.closePath(); g.fill(); g.stroke();   // 등딱지
  g.strokeStyle = "rgba(220,200,140,0.55)"; g.lineWidth = lw * 0.4; for (let k = -1; k <= 1; k++) { g.beginPath(); g.moveTo(bx + k * s * 0.3, by - s * 0.05); g.lineTo(bx + k * s * 0.2, by - s * 0.45); g.stroke(); } g.beginPath(); g.moveTo(bx - s * 0.5, by - s * 0.25); g.lineTo(bx + s * 0.5, by - s * 0.25); g.stroke();   // 비늘판
  g.fillStyle = "rgba(255,255,255,0.3)"; g.beginPath(); g.ellipse(bx - s * 0.15, by - s * 0.42, s * 0.18, s * 0.06, 0, 0, TAU); g.fill();   // 젖은 윤
  g.restore();
}
function drawGlider(gl, u, now, toX, toY) {   // 635장 하늘다람쥐 활강: 구멍 나무 위에서 저 나무로 보자기처럼 펼쳐 휘익 (2.5초, 땅엔 그림자)
  const k = Math.min(1, Math.max(0, (gl[4] - 0.3) / 2.5)); if (k <= 0 || k >= 1) return;
  const wx = gl[0] + (gl[2] - gl[0]) * k, wy = gl[1] + (gl[3] - gl[1]) * k, x = toX(wx), y = toY(wy), alt = u * (3.6 - 2.2 * k + Math.sin(k * Math.PI) * 0.6);
  const g = ctx, lw = lineW(u), a = Math.atan2(toY(gl[3]) - toY(gl[1]), toX(gl[2]) - toX(gl[0])), s = u * 0.95;
  g.save();
  g.fillStyle = "rgba(0,0,0,0.18)"; g.beginPath(); g.ellipse(x, y, s * 0.8, s * 0.3, 0, 0, TAU); g.fill();   // 땅 그림자
  g.translate(x, y - alt); g.rotate(a + Math.PI / 2);
  const P = [[-0.85, -0.45], [0.85, -0.45], [0.75, 0.45], [-0.75, 0.45]];   // 네 발끝
  g.fillStyle = "#b8a383"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.5;
  g.beginPath(); g.moveTo(P[0][0] * s, P[0][1] * s); g.quadraticCurveTo(0, -s * 0.2, P[1][0] * s, P[1][1] * s); g.quadraticCurveTo(s * 0.5, 0, P[2][0] * s, P[2][1] * s); g.quadraticCurveTo(0, s * 0.25, P[3][0] * s, P[3][1] * s); g.quadraticCurveTo(-s * 0.5, 0, P[0][0] * s, P[0][1] * s); g.closePath(); g.fill(); g.stroke();   // 보자기처럼 펼친 막
  g.fillStyle = "#e9dcc2"; g.beginPath(); g.ellipse(0, s * 0.02, s * 0.26, s * 0.4, 0, 0, TAU); g.fill();   // 흰 배
  g.fillStyle = "#6e5a40"; for (const [px, py] of P) { g.beginPath(); g.arc(px * s, py * s, s * 0.07, 0, TAU); g.fill(); }   // 발
  g.fillStyle = "#9c8566"; g.beginPath(); g.ellipse(0, s * 0.72, s * 0.17, s * 0.32, 0, 0, TAU); g.fill(); g.stroke();   // 납작 넓은 꼬리
  g.fillStyle = "#b8a383"; g.beginPath(); g.arc(0, -s * 0.5, s * 0.22, 0, TAU); g.fill(); g.stroke();   // 머리
  for (const sd of [-1, 1]) { g.beginPath(); g.ellipse(sd * s * 0.14, -s * 0.7, s * 0.06, s * 0.09, sd * 0.4, 0, TAU); g.fill(); g.stroke(); g.fillStyle = "#0e0905"; g.beginPath(); g.arc(sd * s * 0.09, -s * 0.52, s * 0.075, 0, TAU); g.fill(); g.fillStyle = "#fff"; g.beginPath(); g.arc(sd * s * 0.08, -s * 0.55, s * 0.025, 0, TAU); g.fill(); g.fillStyle = "#b8a383"; }   // 귀·왕눈
  g.restore();
}
function drawFawn(n, u, now, toX, toY) {   // 634장 노루 새끼: 풀숲에 동그랗게 웅크린 얼룩 새끼. 큰 귀를 쫑긋, 가끔 눈만 끔벅
  const x = toX(n[0]), y = toY(n[1]); if (!onScreen(x, y, u * 2)) return;
  const g = ctx, lw = lineW(u), s = u * 0.78, blink = Math.sin(now / 900 + n[0]) > 0.96;
  g.save();
  g.fillStyle = "rgba(60,90,40,0.3)"; g.beginPath(); g.ellipse(x, y, s * 1.6, s * 0.6, 0, 0, TAU); g.fill();
  g.fillStyle = "#a8743e"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.6;
  g.beginPath(); g.ellipse(x, y - s * 0.45, s * 1.15, s * 0.6, 0, 0, TAU); g.fill(); g.stroke();   // 웅크린 몸
  g.fillStyle = "#f3e6cc"; for (let k = 0; k < 9; k++) { const a = -2.6 + k * 0.32, r = s * (0.55 + (k % 2) * 0.2); g.beginPath(); g.arc(x + Math.cos(a) * r, y - s * 0.5 + Math.sin(a) * r * 0.45, s * 0.07, 0, TAU); g.fill(); }   // 흰 점무늬
  const hx = x + s * 0.95, hy = y - s * 0.75;
  g.fillStyle = "#a8743e"; g.beginPath(); g.ellipse(hx, hy, s * 0.36, s * 0.3, 0.3, 0, TAU); g.fill(); g.stroke();   // 머리
  for (const [dx, a] of [[-0.12, -0.6], [0.15, -0.2]]) { g.beginPath(); g.ellipse(hx + dx * s, hy - s * 0.35, s * 0.11, s * 0.24, a, 0, TAU); g.fill(); g.stroke(); }   // 큰 귀
  g.fillStyle = "#2a1c10"; g.beginPath(); g.arc(hx + s * 0.32, hy + s * 0.05, s * 0.06, 0, TAU); g.fill();   // 코
  if (blink) { g.strokeStyle = "#2a1c10"; g.beginPath(); g.moveTo(hx + s * 0.02, hy - s * 0.05); g.lineTo(hx + s * 0.16, hy - s * 0.05); g.stroke(); }
  else { g.fillStyle = "#1a120a"; g.beginPath(); g.arc(hx + s * 0.09, hy - s * 0.05, s * 0.08, 0, TAU); g.fill(); g.fillStyle = "#fff"; g.beginPath(); g.arc(hx + s * 0.07, hy - s * 0.08, s * 0.025, 0, TAU); g.fill(); }
  g.strokeStyle = "#5c8a34"; g.lineWidth = lw * 0.7; for (let k = 0; k < 7; k++) { const gx = x + (k - 3) * s * 0.35; g.beginPath(); g.moveTo(gx, y); g.quadraticCurveTo(gx + s * 0.1, y - s * 0.5, gx + s * 0.2 * ((k % 2) ? 1 : -1), y - s * (0.6 + (k % 3) * 0.15)); g.stroke(); }   // 앞을 가린 풀
  g.restore();
}
function mkgFrogs() {   // 633장 맹꽁이 여덟 마리 자리: 사람 곁 불빛 안 (10m 칸에 붙어 걸어도 덜 흔들린다)
  const gx = Math.round(S.pos.x / 3) * 3, gy = Math.round(S.pos.y / 3) * 3, out = [];
  for (let i = 0; i < 8; i++) { const a = i * 2.399 + 0.5, r = 1.6 + (i % 3) * 0.7; out.push([gx + Math.cos(a) * r, gy + Math.sin(a) * r * 0.8]); }
  return out;
}
function drawMaengkkong(i, wx, wy, m, u, now, toX, toY) {   // 633장 맹꽁이: 동글동글 누런 몸에 짧은 다리. 제 박이 오면 목 주머니를 부풀리며 "맹"/"꽁"
  const x = toX(wx), y = toY(wy); if (!onScreen(x, y, u * 2)) return;
  const g = ctx, lw = lineW(u), grp = i % 2, mine = (m[0] === "맹" ? 0 : 1) === grp, puff = mine ? Math.sin(Math.min(1, (1 - m[1]) * 1.3) * Math.PI) : 0, s = u * 0.38;
  g.save();
  g.fillStyle = "rgba(40,60,80,0.25)"; g.beginPath(); g.ellipse(x, y + s * 0.1, s * 1.5 + puff * s * 0.4, s * 0.5, 0, 0, TAU); g.fill();   // 물웅덩이 물결
  g.fillStyle = "#8a7a3a"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.5;
  g.beginPath(); g.ellipse(x, y - s * 0.55, s * 0.95, s * 0.7, 0, 0, TAU); g.fill(); g.stroke();   // 동그란 몸
  g.fillStyle = "#c9b866"; for (const [dx, dy] of [[-0.4, -0.7], [0.3, -0.85], [0.05, -0.45]]) { g.beginPath(); g.arc(x + dx * s, y + dy * s, s * 0.12, 0, TAU); g.fill(); }   // 노란 무늬
  if (puff > 0.05) { g.fillStyle = "rgba(235,225,190,0.95)"; g.beginPath(); g.ellipse(x, y - s * 0.12, s * (0.35 + puff * 0.35), s * (0.25 + puff * 0.3), 0, 0, TAU); g.fill(); g.stroke(); }   // 목 주머니
  g.strokeStyle = "rgba(60,50,20,0.6)"; g.lineWidth = lw * 0.6; g.beginPath(); g.moveTo(x - s * 0.5, y - s * 0.9); g.quadraticCurveTo(x, y - s * 1.15, x + s * 0.5, y - s * 0.9); g.stroke();   // 등 줄
  for (const sd of [-1, 1]) { g.fillStyle = "#8a7a3a"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.5; g.beginPath(); g.arc(x + sd * s * 0.42, y - s * 1.1, s * 0.2, 0, TAU); g.fill(); g.stroke(); g.fillStyle = "#151515"; g.beginPath(); g.arc(x + sd * s * 0.42, y - s * 1.1, s * 0.11, 0, TAU); g.fill(); g.fillStyle = "#fff"; g.beginPath(); g.arc(x + sd * s * 0.39, y - s * 1.14, s * 0.04, 0, TAU); g.fill(); }   // 툭 튀어나온 눈
  g.restore();
}
function drawAntlionPit(q, u, now, toX, toY) {   // 630장 개미귀신: 처마 밑 마른 흙의 깔때기 구멍. 가끔 개미가 미끄러져 모래가 튄다. 여름 끝엔 명주잠자리
  const x = toX(q[1]), y = toY(q[2]); if (!onScreen(x, y, u * 3)) return;
  const g = ctx, lw = lineW(u), h = q[0].length * 7 + q[0].charCodeAt(q[0].length - 1);
  g.save();
  if (q[3] === 2) {   // 명주잠자리: 가는 몸에 투명한 긴 날개, 하늘하늘
    const t = now / 1000 + h, fx = x + Math.sin(t * 0.7) * u * 0.9, fy = y - u * (1.6 + Math.sin(t * 1.3) * 0.3), fl = Math.abs(Math.sin(t * 9)) * 0.5 + 0.5;
    g.fillStyle = "rgba(235,245,250,0.55)"; g.strokeStyle = "rgba(90,100,110,0.6)"; g.lineWidth = lw * 0.3;
    for (const sd of [-1, 1]) for (const k of [0, 1]) { g.beginPath(); g.ellipse(fx + sd * u * 0.32, fy - u * 0.05 + k * u * 0.12, u * 0.34, u * 0.07 * fl, sd * (0.15 + k * 0.2), 0, TAU); g.fill(); g.stroke(); }
    g.strokeStyle = "#4a3f30"; g.lineWidth = lw * 0.8; g.lineCap = "round"; g.beginPath(); g.moveTo(fx, fy - u * 0.15); g.lineTo(fx, fy + u * 0.45); g.stroke();
    g.restore(); return;
  }
  g.fillStyle = "#dcc48e"; g.strokeStyle = "rgba(120,90,50,0.45)"; g.lineWidth = lw * 0.4; g.beginPath(); g.ellipse(x, y, u * 0.9, u * 0.55, 0, 0, TAU); g.fill(); g.stroke();   // 마른 흙
  for (let k = 3; k >= 1; k--) { g.fillStyle = `rgba(${170 - (3 - k) * 30},${135 - (3 - k) * 28},${85 - (3 - k) * 20},0.9)`; g.beginPath(); g.ellipse(x, y + u * 0.03 * (3 - k), u * 0.21 * k, u * 0.13 * k, 0, 0, TAU); g.fill(); }   // 깔때기
  g.strokeStyle = "rgba(120,95,60,0.5)"; g.lineWidth = lw * 0.3; for (let k = 0; k < 8; k++) { const a = k / 8 * TAU; g.beginPath(); g.moveTo(x + Math.cos(a) * u * 0.6, y + Math.sin(a) * u * 0.37); g.lineTo(x + Math.cos(a) * u * 0.15, y + Math.sin(a) * u * 0.09); g.stroke(); }
  g.fillStyle = "#3a2c1c"; g.beginPath(); g.arc(x, y + u * 0.03, u * 0.04, 0, TAU); g.fill();
  const c = ((now / 1000 + h * 0.37) % 6) / 6;   // 개미가 미끄러진다
  if (c < 0.45) { const k = c / 0.45, a = h % 7, ax = x + Math.cos(a) * u * 0.62 * (1 - k), ay = y + Math.sin(a) * u * 0.38 * (1 - k); g.fillStyle = "#1c1410"; for (let j = 0; j < 3; j++) { g.beginPath(); g.arc(ax + Math.cos(a) * j * u * 0.05, ay + Math.sin(a) * j * u * 0.03, u * (j === 1 ? 0.025 : 0.03), 0, TAU); g.fill(); } if (k > 0.75) { g.fillStyle = "rgba(200,170,120,0.9)"; for (let j = 0; j < 5; j++) { g.beginPath(); g.arc(x + (j - 2) * u * 0.05, y - u * (0.05 + ((j * 13) % 5) * 0.03) * (k - 0.75) * 4, u * 0.02, 0, TAU); g.fill(); } } }
  if (q[3] === 1) { g.strokeStyle = "#a8a060"; g.lineWidth = lw * 0.6; g.beginPath(); g.moveTo(x + u * 0.1, y); g.lineTo(x + u * 0.55, y - u * 0.4); g.stroke(); }   // 놀린 풀줄기가 꽂혀 있다
  g.restore();
}
function drawBurrs(n, x, y, u) {   // 629장 도깨비바늘: 바지·저고리에 까만 바늘 씨앗이 비스듬히 꽂혀 있다 (끝에 갈고리 두 가닥)
  const g = ctx, lw = Math.max(1, lineW(u) * 0.6);
  g.save(); g.lineCap = "round";
  for (let i = 0; i < Math.min(n, 15); i++) {
    const bx = x + (((i * 37) % 11) / 10 - 0.5) * u * 0.7, by = y - u * (0.2 + ((i * 53) % 13) / 12 * 1.0), a = (((i * 29) % 7) / 6 - 0.5) * 1.3, l = u * 0.34;
    g.save(); g.translate(bx, by); g.rotate(a);
    g.fillStyle = "#2a1d0e"; g.strokeStyle = "rgba(255,250,230,0.8)"; g.lineWidth = lw;
    g.beginPath(); g.ellipse(0, 0, u * 0.055, l / 2, 0, 0, TAU); g.stroke(); g.fill();
    g.strokeStyle = "#2a1d0e"; g.lineWidth = lw * 1.3;
    for (const sd of [-1, 1]) { g.beginPath(); g.moveTo(0, -l / 2); g.lineTo(sd * u * 0.1, -l / 2 - u * 0.12); g.stroke(); }
    g.restore();
  }
  g.restore();
}
function drawPasqueFlower(e, i, wx, wy, u, now, toX, toY) {   // 628장 할미꽃 한 포기: 솜털 잎 위로 고개 숙인 자줏빛 종 꽃. 흰 씨앗 철엔 깃털 머리가 바람에 하늘하늘
  const x = toX(wx), y = toY(wy); if (!onScreen(x, y, u * 2)) return;
  const g = ctx, lw = lineW(u), white = e[2], sway = Math.sin(now / 800 + i * 1.7) * u * (white ? 0.12 : 0.05), h = u * (white ? 1.25 : 0.8) * (0.85 + (i % 4) * 0.08);
  g.save(); g.lineCap = "round";
  for (let k = -3; k <= 3; k++) { g.fillStyle = k & 1 ? "#7f9866" : "#93a97a"; g.beginPath(); g.ellipse(x + k * u * 0.12, y - u * 0.08 - Math.abs(k) * u * 0.01, u * 0.2, u * 0.07, k * 0.45, 0, TAU); g.fill(); }   // 솜털 잎
  g.strokeStyle = "rgba(230,230,220,0.7)"; g.lineWidth = lw * 0.25; for (let k = -2; k <= 2; k++) { g.beginPath(); g.moveTo(x + k * u * 0.13 - u * 0.1, y - u * 0.1); g.lineTo(x + k * u * 0.13 + u * 0.1, y - u * 0.12); g.stroke(); }
  const tx = x + sway + (white ? 0 : u * 0.18), ty = y - h;
  g.strokeStyle = "#7d8a5e"; g.lineWidth = lw * 0.9; g.beginPath(); g.moveTo(x, y - u * 0.05); g.quadraticCurveTo(x + sway * 0.5, y - h * 0.75, tx, ty); g.stroke();
  g.strokeStyle = "rgba(240,240,232,0.8)"; g.lineWidth = lw * 1.6; g.globalAlpha = 0.35; g.stroke(); g.globalAlpha = 1;   // 줄기 솜털
  if (white) {   // 흰 깃털 씨앗 머리: 헝클어진 흰머리처럼 부스스
    g.fillStyle = "rgba(248,246,240,0.55)"; g.beginPath(); g.ellipse(tx, ty - u * 0.12, u * 0.34, u * 0.28, 0, 0, TAU); g.fill();
    for (let k = 0; k < 18; k++) { const a = k / 18 * TAU + Math.sin(now / 1500 + i) * 0.15, l = u * (0.28 + ((k * 7) % 5) * 0.04), cx = tx + Math.cos(a) * l, cy = ty - u * 0.12 + Math.sin(a) * l * 0.8; g.strokeStyle = "rgba(255,255,252,0.95)"; g.lineWidth = lw * 0.45; g.beginPath(); g.moveTo(tx, ty - u * 0.05); g.bezierCurveTo(tx + Math.cos(a + 0.8) * l * 0.5, ty - u * 0.1 + Math.sin(a + 0.8) * l * 0.4, cx - Math.cos(a - 0.6) * l * 0.2 + sway, cy, cx + sway, cy); g.stroke(); }
    g.fillStyle = "#d8d2c0"; g.beginPath(); g.arc(tx, ty - u * 0.05, u * 0.06, 0, TAU); g.fill();
  } else {   // 고개 숙인 종 꽃
    g.save(); g.translate(tx, ty); g.rotate(0.5 + sway / u * 0.3); g.scale(1.45, 1.45);
    g.fillStyle = "#6e2a6a"; g.strokeStyle = THEME.ink; g.lineWidth = lw * 0.5;
    g.beginPath(); g.moveTo(-u * 0.17, 0); g.quadraticCurveTo(-u * 0.22, u * 0.34, -u * 0.1, u * 0.42); g.lineTo(u * 0.1, u * 0.42); g.quadraticCurveTo(u * 0.22, u * 0.34, u * 0.17, 0); g.closePath(); g.fill(); g.stroke();
    g.fillStyle = "rgba(255,240,255,0.35)"; g.beginPath(); g.ellipse(-u * 0.08, u * 0.15, u * 0.04, u * 0.13, 0, 0, TAU); g.fill();   // 솜털 빛
    g.fillStyle = "#e8c43a"; g.beginPath(); g.arc(0, u * 0.44, u * 0.05, 0, TAU); g.fill();   // 노란 꽃술
    g.restore();
  }
  g.restore();
}
function drawSilverGround(e, u, toX, toY) {   // 593장 억새밭 바닥: 철빛 깔개
  const x = toX(e[0]), y = toY(e[1]); if (!onScreen(x, y, u * 18)) return;
  ctx.save(); ctx.fillStyle = ["rgba(140,190,90,0.25)", "rgba(80,140,60,0.3)", "rgba(200,185,130,0.35)", "rgba(170,150,100,0.35)"][e[2]];
  ctx.beginPath(); ctx.ellipse(x, y, u * 15, u * 12, 0, 0, TAU); ctx.fill(); ctx.restore();
}
function drawSilverGrass(e, i, wx, wy, u, now, toX, toY) {   // 593장 억새 한 포기: 가는 잎 여럿에 이삭. 봄 새순·여름 푸름·가을 은빛 이삭이 바람에 물결·겨울 누런 마른 대
  const x = toX(wx), y = toY(wy); if (!onScreen(x, y, u * 3)) return;
  const sea = e[2], h = u * (sea === 0 ? 0.8 : 2.1 + (i % 5) * 0.15), sway = Math.sin(now / 700 - wx * 0.35 + wy * 0.1) * u * (sea === 2 ? 0.3 : 0.12);
  const leaf = ["#8fc463", "#5c9a3e", "#b9b27a", "#b8a070"][sea];
  ctx.save(); ctx.lineCap = "round";
  ctx.strokeStyle = leaf; ctx.lineWidth = Math.max(1.2, u * 0.08);
  for (let k = -2; k <= 2; k++) { ctx.beginPath(); ctx.moveTo(x + k * u * 0.06, y); ctx.quadraticCurveTo(x + k * u * 0.22 + sway * 0.4, y - h * 0.5, x + k * u * 0.4 + sway * 0.8, y - h * (0.55 + (k & 1) * 0.15)); ctx.stroke(); }
  if (sea >= 1) {
    ctx.strokeStyle = sea === 3 ? "#9c8456" : "#a89c6a"; ctx.lineWidth = Math.max(1, u * 0.04);
    ctx.beginPath(); ctx.moveTo(x, y); ctx.quadraticCurveTo(x + sway * 0.5, y - h * 0.6, x + sway, y - h); ctx.stroke();
    if (sea >= 2) { const px = x + sway, py = y - h; ctx.fillStyle = sea === 2 ? "rgba(244,240,230,0.92)" : "rgba(214,198,160,0.85)"; for (let k = 0; k < 5; k++) { ctx.beginPath(); ctx.ellipse(px + sway * 0.3 + (k - 2) * u * 0.07, py + k * u * 0.09, u * 0.1, u * 0.3, 0.5 + sway / u * 0.8 + (k - 2) * 0.15, 0, TAU); ctx.fill(); } }
  }
  ctx.restore();
}
function drawKingfisher(k, u, now, toX, toY) {   // 592장 물총새: 둑에서 물 위로 뻗은 마른 가지 끝에 쪽빛 등·주황 배·긴 부리. 9초마다 물에 꽂혔다 돌아온다. 오늘 본 여울엔 물살 무늬
  const x = toX(k[0]), y = toY(k[1]); if (!onScreen(x, y, u * 4)) return;
  ctx.save();
  if (k[4]) { for (let i = 0; i < 3; i++) { const ph = ((now / 1800 + i / 3) % 1); ctx.strokeStyle = `rgba(220,240,255,${0.55 * (1 - ph)})`; ctx.lineWidth = Math.max(1, u * 0.05); ctx.beginPath(); ctx.ellipse(x - k[2] * u * 2, y + u * 0.6, u * (0.6 + ph * 2.4), u * (0.25 + ph * 1), 0, 0, TAU); ctx.stroke(); } }
  if (!k[6]) { ctx.restore(); return; }
  const bx = x + k[2] * u * 1.6, by = y - u * 1.0;   // 둑 쪽 가지 뿌리
  ctx.strokeStyle = "#5b4530"; ctx.lineWidth = Math.max(1.5, u * 0.12); ctx.lineCap = "round";
  ctx.beginPath(); ctx.moveTo(bx, by + u * 0.6); ctx.quadraticCurveTo(bx - k[2] * u * 0.6, by - u * 0.1, x, y - u * 0.55); ctx.stroke();
  ctx.lineWidth = Math.max(1, u * 0.05); ctx.beginPath(); ctx.moveTo(x + k[2] * u * 0.4, y - u * 0.45); ctx.lineTo(x + k[2] * u * 0.55, y - u * 0.8); ctx.stroke();
  const cyc = (now / 1000) % 9; let dy = 0, dive = false;
  if (cyc > 7 && cyc < 7.6) { dy = (cyc - 7) / 0.6 * u * 1.4; dive = true; } else if (cyc >= 7.6 && cyc < 8.4) { dy = (1 - (cyc - 7.6) / 0.8) * u * 1.4; dive = true; }
  if (cyc >= 7.5 && cyc < 8.3) { const ph = (cyc - 7.5) / 0.8; ctx.strokeStyle = `rgba(230,245,255,${0.8 * (1 - ph)})`; ctx.lineWidth = Math.max(1, u * 0.05); ctx.beginPath(); ctx.ellipse(x, y + u * 0.85, u * (0.2 + ph * 0.9), u * (0.08 + ph * 0.35), 0, 0, TAU); ctx.stroke(); }
  const px = x, py = y - u * 0.62 + dy, f = -k[2];
  ctx.translate(px, py); ctx.scale(2, 2); if (dive) ctx.rotate(f * 1.2);
  inked(ctx, "#1f78b4", lineW(u) * 0.35, (c) => c.ellipse(0, 0, u * 0.2, u * 0.13, 0, 0, TAU));
  ctx.fillStyle = "#e9813a"; ctx.beginPath(); ctx.ellipse(f * u * 0.02, u * 0.06, u * 0.13, u * 0.07, 0, 0, TAU); ctx.fill();
  ctx.fillStyle = "#2aa6d6"; ctx.beginPath(); ctx.ellipse(-f * u * 0.05, -u * 0.04, u * 0.1, u * 0.05, 0, 0, TAU); ctx.fill();
  inked(ctx, "#1f78b4", lineW(u) * 0.3, (c) => c.arc(f * u * 0.17, -u * 0.1, u * 0.09, 0, TAU));
  ctx.fillStyle = "#fff"; ctx.beginPath(); ctx.arc(f * u * 0.15, -u * 0.05, u * 0.03, 0, TAU); ctx.fill();
  ctx.fillStyle = "#111"; ctx.beginPath(); ctx.arc(f * u * 0.2, -u * 0.12, u * 0.022, 0, TAU); ctx.fill();
  ctx.fillStyle = "#222"; ctx.beginPath(); ctx.moveTo(f * u * 0.24, -u * 0.13); ctx.lineTo(f * u * 0.5, -u * 0.08); ctx.lineTo(f * u * 0.24, -u * 0.06); ctx.fill();
  ctx.fillStyle = "#16598a"; ctx.beginPath(); ctx.moveTo(-f * u * 0.16, -u * 0.02); ctx.lineTo(-f * u * 0.32, u * 0.04); ctx.lineTo(-f * u * 0.16, u * 0.06); ctx.fill();
  ctx.restore();
}
function drawBadgerDen(d, out, u, now, toX, toY) {   // 591장 오소리 굴: 파헤친 흙 둔덕에 검은 굴 어귀. 오소리가 있으면 어둠 속 두 눈, 연기 피우면 연기와 뛰쳐나온 오소리
  const x = toX(d[0]), y = toY(d[1]); if (!onScreen(x, y, u * 3)) return;
  ctx.save();
  inked(ctx, "#8b6a44", lineW(u) * 0.45, (c) => c.ellipse(x, y, u * 1.1, u * 0.5, 0, 0, TAU));
  ctx.fillStyle = "#a5835a"; for (let k = 0; k < 7; k++) { ctx.beginPath(); ctx.arc(x + Math.cos(k * 1.9) * u * 0.8, y + u * 0.15 + Math.sin(k * 1.3) * u * 0.25, u * (0.06 + (k % 3) * 0.03), 0, TAU); ctx.fill(); }
  ctx.fillStyle = "#1c140c"; ctx.beginPath(); ctx.ellipse(x, y - u * 0.08, u * 0.42, u * 0.26, 0, Math.PI, 0); ctx.lineTo(x + u * 0.42, y + u * 0.04); ctx.lineTo(x - u * 0.42, y + u * 0.04); ctx.fill();
  if (d[2] && out == null && Math.sin(now / 900 + d[3]) > -0.3) { ctx.fillStyle = "#f0d27a"; ctx.beginPath(); ctx.arc(x - u * 0.1, y - u * 0.12, u * 0.035, 0, TAU); ctx.arc(x + u * 0.1, y - u * 0.12, u * 0.035, 0, TAU); ctx.fill(); }
  if (out != null) {
    for (let k = 0; k < 5; k++) { const ph = ((now / 1400 + k / 5) % 1); ctx.fillStyle = `rgba(150,150,150,${0.45 * (1 - ph)})`; ctx.beginPath(); ctx.arc(x + Math.sin(ph * 6 + k) * u * 0.3, y - u * 0.2 - ph * u * 2.2, u * (0.2 + ph * 0.5), 0, TAU); ctx.fill(); }
    const bx = x + u * (0.9 + Math.sin(now / 160) * 0.08), by = y + u * 0.35;
    inked(ctx, "#5a5550", lineW(u) * 0.4, (c) => c.ellipse(bx, by, u * 0.55, u * 0.28, 0, 0, TAU));
    ctx.fillStyle = "#f2efe6"; ctx.beginPath(); ctx.ellipse(bx + u * 0.5, by - u * 0.05, u * 0.22, u * 0.15, 0, 0, TAU); ctx.fill();
    ctx.strokeStyle = "#1a1714"; ctx.lineWidth = u * 0.07; ctx.beginPath(); ctx.moveTo(bx + u * 0.34, by - u * 0.12); ctx.lineTo(bx + u * 0.7, by - u * 0.04); ctx.stroke();
    ctx.fillStyle = "#1a1714"; for (const fx of [-0.35, -0.1, 0.15, 0.35]) { ctx.fillRect(bx + fx * u, by + u * 0.2, u * 0.08, u * (0.12 + Math.abs(Math.sin(now / 90 + fx * 9)) * 0.08)); }
  }
  ctx.restore();
}
function drawQuailNest(m, u, toX, toY) {   // 587장 메추라기 둥지: 마른풀을 오목하게 깐 둥지에 얼룩 알
  const x = toX(m[0]), y = toY(m[1]); if (!onScreen(x, y, u * 2)) return;
  ctx.save();
  inked(ctx, "#b89a5e", lineW(u) * 0.45, (c) => c.ellipse(x, y, u * 0.55, u * 0.3, 0, 0, TAU));
  ctx.strokeStyle = "rgba(120,95,50,0.7)"; ctx.lineWidth = Math.max(1, u * 0.03); for (let k = 0; k < 8; k++) { const a = k * 0.8; ctx.beginPath(); ctx.moveTo(x + Math.cos(a) * u * 0.5, y + Math.sin(a) * u * 0.26); ctx.lineTo(x + Math.cos(a + 0.5) * u * 0.62, y + Math.sin(a + 0.5) * u * 0.34); ctx.stroke(); }
  ctx.fillStyle = "#6e5734"; ctx.beginPath(); ctx.ellipse(x, y, u * 0.38, u * 0.18, 0, 0, TAU); ctx.fill();
  for (let i = 0; i < Math.min(6, m[2]); i++) { const ex = x + ((i % 3) - 1) * u * 0.2, ey = y - u * 0.02 + Math.floor(i / 3) * u * 0.1 - u * 0.05; blob(ctx, ex, ey, u * 0.09, u * 0.11, "#eadfc4", Math.max(1, u * 0.02)); ctx.fillStyle = "#5a4632"; ctx.beginPath(); ctx.arc(ex + u * 0.02, ey - u * 0.02, u * 0.025, 0, TAU); ctx.arc(ex - u * 0.03, ey + u * 0.03, u * 0.02, 0, TAU); ctx.fill(); }
  ctx.restore();
}
function drawCrane(d, i, wx, wy, u, now, toX, toY) {   // 586장 두루미: 흰 몸, 검은 목·꽁지깃, 붉은 정수리. 숨어 기다리면(d[4]) 가까운 둘이 날개 펴고 춤춘다
  const x = toX(wx), y = toY(wy); if (!onScreen(x, y, u * 3)) return;
  const dance = i < 2 && (d[5] || d[4] >= 0.6), t = now / 1000 + i, face = i % 2 ? -1 : 1, s = u * 1.3;
  const hop = dance ? Math.abs(Math.sin(t * 3)) * s * 0.35 : 0, peck = !dance && Math.sin(t * 0.7 + i * 2) > 0.6;
  ctx.save(); ctx.translate(x, y); ctx.scale(face, 1);
  ctx.fillStyle = "rgba(0,0,0,0.18)"; ctx.beginPath(); ctx.ellipse(0, 0, s * 0.5, s * 0.12, 0, 0, TAU); ctx.fill();
  ctx.strokeStyle = "#3a3330"; ctx.lineWidth = Math.max(1, s * 0.05); ctx.beginPath(); ctx.moveTo(-s * 0.08, -hop); ctx.lineTo(-s * 0.08, -s * 0.85 - hop); ctx.moveTo(s * 0.1, -hop); ctx.lineTo(s * 0.1, -s * 0.85 - hop); ctx.stroke();   // 다리
  ctx.translate(0, -hop);
  if (dance) { const fl = Math.sin(t * 6) * 0.4; for (const sg of [-1, 1]) inked(ctx, "#f7f5ef", lineW(u) * 0.4, (c) => { c.moveTo(0, -s * 1.05); c.quadraticCurveTo(sg * s * 0.9, -s * (1.9 + fl), sg * s * 1.1, -s * (1.2 + fl)); c.quadraticCurveTo(sg * s * 0.5, -s * 1.0, 0, -s * 0.95); c.closePath(); }); }   // 편 날개
  inked(ctx, "#f7f5ef", lineW(u) * 0.45, (c) => c.ellipse(0, -s * 1.05, s * 0.42, s * 0.24, -0.1, 0, TAU));   // 몸
  ctx.fillStyle = "#2a2522"; ctx.beginPath(); ctx.moveTo(-s * 0.3, -s * 1.1); ctx.quadraticCurveTo(-s * 0.6, -s * 1.0, -s * 0.5, -s * 0.85); ctx.quadraticCurveTo(-s * 0.3, -s * 0.9, -s * 0.2, -s * 0.95); ctx.fill();   // 검은 꽁지깃
  const hx = peck ? s * 0.55 : s * 0.3, hy = peck ? -s * 0.75 : -s * 1.85;
  ctx.strokeStyle = "#2a2522"; ctx.lineWidth = Math.max(1.4, s * 0.09); ctx.lineCap = "round"; ctx.beginPath(); ctx.moveTo(s * 0.25, -s * 1.15); ctx.quadraticCurveTo(s * 0.35, -s * 1.5, hx, hy); ctx.stroke();   // 목
  ctx.fillStyle = "#2a2522"; ctx.beginPath(); ctx.arc(hx, hy, s * 0.08, 0, TAU); ctx.fill();
  ctx.fillStyle = "#d8323a"; ctx.beginPath(); ctx.arc(hx - s * 0.01, hy - s * 0.06, s * 0.04, 0, TAU); ctx.fill();   // 붉은 정수리
  ctx.strokeStyle = "#8b8a6a"; ctx.lineWidth = Math.max(1, s * 0.04); ctx.beginPath(); ctx.moveTo(hx + s * 0.06, hy); ctx.lineTo(hx + s * 0.3, hy + (peck ? s * 0.12 : s * 0.02)); ctx.stroke();   // 부리
  ctx.restore();
}
function drawDungBeetle(s, u, now, toX, toY) {   // 585장 쇠똥구리: 까맣게 반짝이는 딱정벌레가 물구나무서서 뒷발로 경단을 민다, 굴은 흙 둔덕에 구멍
  const hx = toX(s[2]), hy = toY(s[3]); ctx.save();
  inked(ctx, "#9a7650", lineW(u) * 0.5, (c) => c.ellipse(hx, hy, u * 0.55, u * 0.3, 0, 0, TAU)); ctx.fillStyle = "#2b1d12"; ctx.beginPath(); ctx.ellipse(hx, hy - u * 0.02, u * 0.2, u * 0.12, 0, 0, TAU); ctx.fill();   // 굴
  if (!s[4]) {
    const x = toX(s[0]), y = toY(s[1]), ang = Math.atan2(s[3] - s[1], s[2] - s[0]), roll = now / 300;
    const bx = x + Math.cos(ang) * u * 0.32, by = y + Math.sin(ang) * u * 0.32 * 0.8;
    ctx.fillStyle = "rgba(0,0,0,0.22)"; ctx.beginPath(); ctx.ellipse(bx, by + u * 0.05, u * 0.28, u * 0.08, 0, 0, TAU); ctx.fill();
    inked(ctx, "#6b4a2b", lineW(u) * 0.45, (c) => c.arc(bx, by - u * 0.2, u * 0.24, 0, TAU));   // 똥 경단
    ctx.strokeStyle = "rgba(40,25,10,0.55)"; ctx.lineWidth = Math.max(1, u * 0.03); for (let k = 0; k < 3; k++) { const a = roll + k * 2.1; ctx.beginPath(); ctx.arc(bx, by - u * 0.2, u * 0.15, a, a + 0.9); ctx.stroke(); }
    ctx.translate(x, y - u * 0.08); ctx.rotate(ang + Math.PI);
    inked(ctx, "#1e1a24", lineW(u) * 0.35, (c) => c.ellipse(0, 0, u * 0.17, u * 0.11, 0, 0, TAU));
    ctx.fillStyle = "rgba(160,170,220,0.55)"; ctx.beginPath(); ctx.ellipse(-u * 0.03, -u * 0.04, u * 0.08, u * 0.03, 0, 0, TAU); ctx.fill();   // 등 광택
    ctx.strokeStyle = "#1e1a24"; ctx.lineWidth = Math.max(1, u * 0.03); const st = Math.sin(now / 90) * u * 0.04;
    for (const sy of [-1, 1]) { ctx.beginPath(); ctx.moveTo(-u * 0.12, sy * u * 0.08); ctx.lineTo(-u * 0.26 + st, sy * u * 0.14); ctx.moveTo(u * 0.05, sy * u * 0.1); ctx.lineTo(u * 0.1 - st, sy * u * 0.2); ctx.stroke(); }
  }
  ctx.restore();
}
function drawLogBridge(o, u, now, toX, toY) {   // 584장 외나무다리: 둑에서 둑까지 걸친 껍질 거친 통나무, 끝은 나이테, 잔가지 그루터기·이끼, 밑으로 물살 흰 줄
  const x0 = toX(o[0] - 2.2), x1 = toX(o[1] + 2.2), y = toY(o[2]), r = u * 0.6, lw = lineW(u) * 0.7, t = now / 1000;
  if (!onScreen((x0 + x1) / 2, y, Math.abs(x1 - x0))) return;
  ctx.save();
  ctx.fillStyle = "rgba(0,0,0,0.2)"; ctx.beginPath(); ctx.ellipse((x0 + x1) / 2, y + r * 1.4, (x1 - x0) / 2, r * 0.5, 0, 0, TAU); ctx.fill();
  ctx.strokeStyle = "rgba(255,255,255,0.55)"; ctx.lineWidth = Math.max(1, u * 0.05); ctx.lineCap = "round";
  for (let k = 0; k < 6; k++) { const px = x0 + (x1 - x0) * (0.2 + k * 0.12), ph = (t * 1.6 + k * 0.7) % 1; ctx.globalAlpha = 1 - ph; ctx.beginPath(); ctx.moveTo(px - u * 0.3, y + r * (1.2 + ph)); ctx.quadraticCurveTo(px, y + r * (1.5 + ph), px + u * 0.3, y + r * (1.2 + ph)); ctx.stroke(); }   // 물살
  ctx.globalAlpha = 1;
  inked(ctx, "#8a6440", lw, (c) => { c.moveTo(x0, y - r); c.quadraticCurveTo((x0 + x1) / 2, y - r * 1.25, x1, y - r * 0.9); c.lineTo(x1, y + r * 0.9); c.quadraticCurveTo((x0 + x1) / 2, y + r * 0.75, x0, y + r); c.closePath(); });
  ctx.strokeStyle = "rgba(60,40,25,0.45)"; ctx.lineWidth = Math.max(1, u * 0.035);
  for (let k = 0; k < 9; k++) { const px = x0 + (x1 - x0) * (0.06 + k * 0.11); ctx.beginPath(); ctx.moveTo(px, y - r * 0.7); ctx.quadraticCurveTo(px + u * 0.25, y, px + u * 0.05, y + r * 0.6); ctx.stroke(); }   // 껍질 결
  ctx.fillStyle = "rgba(255,230,190,0.18)"; ctx.fillRect(x0 + r, y - r * 0.85, x1 - x0 - r * 2, r * 0.3);
  for (const [ex, ey] of [[x0, y], [x1, y - r * 0.05]]) { inked(ctx, "#d9b07a", lw * 0.8, (c) => c.ellipse(ex, ey, r * 0.45, r * 0.95, 0, 0, TAU)); ctx.strokeStyle = "rgba(120,80,40,0.6)"; ctx.beginPath(); ctx.ellipse(ex, ey, r * 0.25, r * 0.55, 0, 0, TAU); ctx.stroke(); }   // 나이테
  inked(ctx, "#7a5636", lw * 0.7, (c) => { const sx = x0 + (x1 - x0) * 0.62; c.moveTo(sx, y - r * 0.9); c.lineTo(sx + u * 0.15, y - r * 2.0); c.lineTo(sx + u * 0.32, y - r * 0.95); c.closePath(); });   // 잔가지 그루터기
  ctx.fillStyle = "#7f9a52"; for (const f of [0.18, 0.4, 0.78]) { ctx.beginPath(); ctx.ellipse(x0 + (x1 - x0) * f, y - r * 0.75, u * 0.22, u * 0.09, 0, 0, TAU); ctx.fill(); }   // 이끼
  if (S.wx && S.wx.season === "겨울") { ctx.fillStyle = "rgba(240,248,255,0.85)"; ctx.fillRect(x0 + r * 0.5, y - r * 1.05, x1 - x0 - r, r * 0.25); }
  ctx.restore();
}
function drawRockingStone(h, x, y, sc, now) {   // 580장 흔들바위: 납작한 너럭바위 위 집채만 한 둥근 바위, 밀면 흔들흔들 (S.hdbRock 부터 잦아든다)
  const lw = Math.max(1.4, sc * 0.06), since = S.hdbRock ? (now - S.hdbRock) / 1000 : 99;
  const wob = since < 5 ? Math.sin(since * 6) * 0.09 * Math.exp(-since * 0.7) : Math.sin(now / 1700) * 0.006;
  ctx.save();
  ctx.fillStyle = "rgba(0,0,0,0.18)"; ctx.beginPath(); ctx.ellipse(x + sc * 0.4, y + sc * 0.2, sc * 3.4, sc * 0.9, 0, 0, TAU); ctx.fill();
  inked(ctx, "#8d8a80", lw, (c) => { c.moveTo(x - sc * 3.1, y + sc * 0.1); c.quadraticCurveTo(x - sc * 3.0, y - sc * 0.9, x - sc * 1.2, y - sc * 1.0); c.lineTo(x + sc * 1.6, y - sc * 0.95); c.quadraticCurveTo(x + sc * 3.2, y - sc * 0.8, x + sc * 3.0, y + sc * 0.2); c.quadraticCurveTo(x, y + sc * 0.6, x - sc * 3.1, y + sc * 0.1); c.closePath(); });   // 너럭바위
  ctx.fillStyle = "rgba(255,255,255,0.18)"; ctx.fillRect(x - sc * 2.2, y - sc * 0.92, sc * 3.6, sc * 0.18);
  ctx.strokeStyle = "rgba(60,58,50,0.45)"; ctx.lineWidth = Math.max(1, sc * 0.03); ctx.beginPath(); ctx.moveTo(x - sc * 2.4, y - sc * 0.3); ctx.lineTo(x - sc * 1.6, y - sc * 0.1); ctx.moveTo(x + sc * 2.0, y - sc * 0.5); ctx.lineTo(x + sc * 2.5, y - sc * 0.2); ctx.stroke();
  ctx.translate(x, y - sc * 0.95); ctx.rotate(wob);   // 닿은 한 점을 축으로 흔들린다
  inked(ctx, "#a29d90", lw, (c) => { c.moveTo(-sc * 0.5, 0); c.bezierCurveTo(-sc * 2.6, -sc * 0.2, -sc * 2.5, -sc * 3.5, -sc * 0.3, -sc * 3.7); c.bezierCurveTo(sc * 1.9, -sc * 3.8, sc * 2.6, -sc * 1.4, sc * 1.6, -sc * 0.4); c.quadraticCurveTo(sc * 0.6, sc * 0.15, -sc * 0.5, 0); c.closePath(); });
  ctx.fillStyle = "rgba(255,255,255,0.22)"; ctx.beginPath(); ctx.ellipse(-sc * 0.8, -sc * 2.8, sc * 0.9, sc * 0.45, -0.4, 0, TAU); ctx.fill();
  ctx.fillStyle = "rgba(50,45,40,0.22)"; ctx.beginPath(); ctx.ellipse(sc * 0.7, -sc * 0.9, sc * 1.1, sc * 0.6, 0.3, 0, TAU); ctx.fill();
  ctx.fillStyle = "#7f9a52"; for (const [mx, my, r] of [[-1.6, -1.2, 0.25], [-1.3, -0.8, 0.18], [1.2, -2.6, 0.2]]) { ctx.beginPath(); ctx.arc(mx * sc, my * sc, r * sc, 0, TAU); ctx.fill(); }   // 이끼
  ctx.strokeStyle = "rgba(60,55,48,0.5)"; ctx.lineWidth = Math.max(1, sc * 0.035); ctx.beginPath(); ctx.moveTo(-sc * 0.2, -sc * 3.6); ctx.quadraticCurveTo(sc * 0.2, -sc * 2.9, -sc * 0.1, -sc * 2.3); ctx.stroke();   // 금
  if (since < 2.5) { ctx.fillStyle = `rgba(90,80,60,${0.5 * (1 - since / 2.5)})`; for (let k = 0; k < 5; k++) { ctx.beginPath(); ctx.arc((k - 2) * sc * 0.4 + Math.sin(k * 3) * sc * 0.2, sc * 0.1 - since * sc * 0.3, sc * 0.08, 0, TAU); ctx.fill(); } }   // 부스러기
  ctx.restore();
  if (h[4]) { ctx.strokeStyle = "#c33"; ctx.lineWidth = Math.max(1, sc * 0.05); ctx.beginPath(); ctx.moveTo(x - sc * 1.6, y - sc * 2.2); ctx.quadraticCurveTo(x, y - sc * 1.7, x + sc * 1.5, y - sc * 2.3); ctx.stroke(); }   // 소원 빈 뒤: 붉은 천 띠
}

function drawSandbar(m, x, y, sc, now) {   // 579장 모래섬: 강 한가운데 하얀 모래톱, 젖은 가장자리, 자갈·갈대, 여름엔 볕 쬐는 자라 (잠기면 물속 그림자, 겨울엔 눈)
  const rx = m[2] * sc, ry = m[3] * sc, up = m[4], winter = m[6], t = now / 1000, lw = Math.max(1.2, sc * 0.05);
  ctx.save();
  if (!up && !winter) { ctx.fillStyle = "rgba(200,185,140,0.25)"; ctx.beginPath(); ctx.ellipse(x, y, rx * 0.9, ry * 0.8, 0.1, 0, TAU); ctx.fill(); ctx.restore(); return; }
  ctx.fillStyle = "rgba(120,150,150,0.35)"; ctx.beginPath(); ctx.ellipse(x, y + ry * 0.15, rx * 1.12, ry * 1.2, 0.1, 0, TAU); ctx.fill();   // 젖은 가장자리
  inked(ctx, winter ? "#eef3f6" : "#ead9b0", lw, (c) => { c.moveTo(x - rx, y); c.bezierCurveTo(x - rx * 0.8, y - ry * 1.1, x + rx * 0.5, y - ry * 1.05, x + rx, y - ry * 0.15); c.bezierCurveTo(x + rx * 0.9, y + ry * 0.9, x - rx * 0.4, y + ry * 1.0, x - rx, y); c.closePath(); });
  ctx.fillStyle = winter ? "rgba(255,255,255,0.7)" : "rgba(255,248,225,0.55)"; ctx.beginPath(); ctx.ellipse(x - rx * 0.2, y - ry * 0.35, rx * 0.5, ry * 0.25, 0.1, 0, TAU); ctx.fill();
  if (!winter) {
    ctx.fillStyle = "rgba(150,120,80,0.35)"; for (let i = 0; i < 6; i++) { const a = i * 1.7, px = x + Math.cos(a) * rx * 0.55, py = y + Math.sin(a) * ry * 0.45; ctx.beginPath(); ctx.ellipse(px, py, sc * 0.12, sc * 0.07, a, 0, TAU); ctx.fill(); }   // 물결 자국
    for (const [dx, dy, r] of [[0.55, 0.2, 0.18], [0.62, 0.32, 0.13], [-0.65, 0.15, 0.15]]) inked(ctx, "#a39c8d", Math.max(1, sc * 0.03), (c) => c.ellipse(x + dx * rx, y + dy * ry, r * sc, r * sc * 0.7, 0, 0, TAU));   // 자갈
    ctx.strokeStyle = "#8a9a4a"; ctx.lineWidth = Math.max(1, sc * 0.05); ctx.lineCap = "round";
    for (let i = 0; i < 7; i++) { const bx = x + rx * (0.35 + i * 0.07), by = y - ry * (0.25 - i * 0.03), sw = Math.sin(t * 1.5 + i) * sc * 0.08; ctx.beginPath(); ctx.moveTo(bx, by); ctx.quadraticCurveTo(bx + sw, by - sc * 0.6, bx + sw * 2, by - sc * (1.0 + (i % 3) * 0.2)); ctx.stroke(); }   // 갈대
    if (S.wx && S.wx.season === "여름") { const tx = x - rx * 0.3, ty = y + ry * 0.1; blob(ctx, tx, ty, sc * 0.45, sc * 0.32, "#6b7d4a", lw); ctx.fillStyle = "rgba(40,55,25,0.35)"; for (let k = 0; k < 3; k++) { ctx.beginPath(); ctx.arc(tx - sc * 0.15 + k * sc * 0.15, ty - sc * 0.05, sc * 0.06, 0, TAU); ctx.fill(); } blob(ctx, tx + sc * 0.5 + Math.sin(t) * sc * 0.03, ty - sc * 0.05, sc * 0.14, sc * 0.11, "#7d8f58", lw * 0.8); }   // 볕 쬐는 자라
  }
  ctx.restore();
}

const BJR = [   // 583장 별자리 (byeoljari.ORDER 차례): s 별 자리(0~1), l 이은 줄, b 밝은 별, r 붉은 별
  { s: [[0.08, 0.3], [0.22, 0.27], [0.35, 0.33], [0.48, 0.42], [0.68, 0.36], [0.74, 0.62], [0.52, 0.66]], l: [[0, 1], [1, 2], [2, 3], [3, 4], [4, 5], [5, 6], [6, 3]] },
  { s: [[0.1, 0.35], [0.3, 0.62], [0.5, 0.4], [0.7, 0.65], [0.9, 0.38]], l: [[0, 1], [1, 2], [2, 3], [3, 4]] },
  { s: [[0.25, 0.25], [0.17, 0.38], [0.22, 0.52], [0.32, 0.6], [0.45, 0.55], [0.75, 0.5], [0.85, 0.7], [0.5, 0.72]], l: [[0, 1], [1, 2], [2, 3], [3, 4], [4, 5], [5, 6], [6, 7], [7, 4]], b: [3] },
  { s: [[0.5, 0.85], [0.4, 0.6], [0.42, 0.3], [0.55, 0.15], [0.65, 0.32], [0.6, 0.6]], l: [[0, 1], [1, 2], [2, 3], [3, 4], [4, 5], [5, 0]], b: [0], r: [0] },
  { s: [[0.25, 0.3], [0.78, 0.65], [0.72, 0.55], [0.85, 0.74]], l: [[2, 1], [1, 3]], b: [0, 1], milky: 1 },
  { s: [[0.2, 0.2], [0.28, 0.3], [0.35, 0.42], [0.42, 0.55], [0.5, 0.68], [0.62, 0.78], [0.75, 0.76], [0.82, 0.66], [0.78, 0.57]], l: [[0, 1], [1, 2], [2, 3], [3, 4], [4, 5], [5, 6], [6, 7], [7, 8]], b: [2], r: [2] },
  { s: [[0.25, 0.3], [0.7, 0.28], [0.72, 0.7], [0.28, 0.72], [0.1, 0.88]], l: [[0, 1], [1, 2], [2, 3], [3, 0], [3, 4]] },
  { s: [[0.15, 0.75], [0.35, 0.6], [0.55, 0.5], [0.78, 0.42], [0.45, 0.35]], l: [[0, 1], [1, 2], [2, 3], [1, 4]], smudge: [0.6, 0.22] },
  { s: [[0.42, 0.48], [0.5, 0.5], [0.58, 0.52], [0.3, 0.16], [0.7, 0.2], [0.32, 0.86], [0.72, 0.82]], l: [[0, 1], [1, 2], [3, 0], [4, 2], [0, 5], [2, 6]], b: [0, 1, 2, 3], r: [3] },
  { s: [[0.45, 0.4], [0.52, 0.35], [0.59, 0.41], [0.5, 0.5], [0.6, 0.52], [0.42, 0.53], [0.55, 0.6]], l: [[0, 1], [1, 2], [2, 4], [4, 6], [6, 3], [3, 0]] },
];
const TANGRAM = [[[0,0],[4,0],[2,2]],[[0,0],[2,2],[0,4]],[[4,2],[4,4],[2,4]],[[4,0],[4,2],[3,1]],[[3,1],[4,2],[3,3],[2,2]],[[2,2],[3,3],[1,3]],[[0,4],[1,3],[3,3],[2,4]]];
function drawTangram(sh, now) {   // 612장: 흩어진 일곱 조각이 빙글 돌며 모여 네모 칠교판이 된다 (맞추면 반짝, 못 맞추면 한 조각이 삐져나온다)
  const el = (now - sh.t) / 1000, fade = el < 0.4 ? el / 0.4 : el > 4.2 ? Math.max(0, 5 - el) / 0.8 : 1;
  const bw = Math.min(W * 0.42, 300), bh = bw * 0.9, bx = (W - bw) / 2, by = H * 0.08, cell = bw * 0.13, ox = bx + bw / 2 - 2 * cell, oy = by + bh * 0.12;
  const C = ["#d9534f", "#f0ad4e", "#5bc0de", "#5cb85c", "#f7e17a", "#9b7fd1", "#e07fae"];
  ctx.save(); ctx.globalAlpha = Math.max(0, Math.min(1, fade));
  ctx.fillStyle = "#f3e6c8"; ctx.strokeStyle = "#7a5a32"; ctx.lineWidth = 3;
  ctx.beginPath(); ctx.roundRect ? ctx.roundRect(bx, by, bw, bh, 14) : ctx.rect(bx, by, bw, bh); ctx.fill(); ctx.stroke();
  const k = Math.min(1, el / 1.8), ease = 1 - Math.pow(1 - k, 3);
  TANGRAM.forEach((pl, i) => {
    const cx = pl.reduce((a, p) => a + p[0], 0) / pl.length, cy = pl.reduce((a, p) => a + p[1], 0) / pl.length;
    const sx = Math.cos(i * 2.4 + (sh.s || 0)) * 3.2, sy = Math.sin(i * 2.4 + (sh.s || 0)) * 1.6, rot0 = (i % 2 ? 1 : -1) * (1.2 + i * 0.3);
    let e = ease; if (!sh.ok && i === 6) e = Math.min(ease, 0.75);
    const dx = (1 - e) * sx, dy = (1 - e) * sy, rot = (1 - e) * rot0 + (!sh.ok && i === 6 && k >= 1 ? Math.sin(now / 120) * 0.08 : 0);
    ctx.save(); ctx.translate(ox + (cx + dx) * cell, oy + (cy + dy) * cell); ctx.rotate(rot);
    inked(ctx, C[i], 2, (c) => { pl.forEach(([x, y], j) => { const X = (x - cx) * cell, Y = (y - cy) * cell; j ? c.lineTo(X, Y) : c.moveTo(X, Y); }); c.closePath(); });
    ctx.restore();
  });
  if (k >= 1 && sh.ok) { ctx.strokeStyle = `rgba(255,240,150,${0.5 + 0.5 * Math.sin(now / 150)})`; ctx.lineWidth = 4; ctx.strokeRect(ox - 4, oy - 4, 4 * cell + 8, 4 * cell + 8); }
  ctx.fillStyle = "#4a3418"; ctx.font = `bold ${Math.round(bw * 0.07)}px sans-serif`; ctx.textAlign = "center";
  ctx.fillText(k < 1 ? `${sh.nm} 맞추는 중…` : sh.ok ? `${sh.nm} 완성!` : "한 조각이 남는다… 아깝다", bx + bw / 2, by + bh * 0.93);
  ctx.restore();
}
function drawStarChart(sh, now) {   // 583장: 찾은 별자리가 화면 위쪽 밤하늘 창에 별 하나씩 켜지고 줄이 이어진다 (8초)
  let c = BJR[sh.i];
  if (!c) { let s = sh.seed || 7; const rnd = () => (s = (s * 9301 + 49297) % 233280) / 233280; const st = Array.from({ length: 5 }, () => [0.15 + rnd() * 0.7, 0.15 + rnd() * 0.7]); st.sort((a, b) => a[0] - b[0]); c = { s: st, l: [[0, 1], [1, 2], [2, 3], [3, 4]], b: [2] }; }
  const el = (now - sh.t) / 1000, fade = el < 0.6 ? el / 0.6 : el > 7 ? Math.max(0, 8 - el) : 1;
  const bw = Math.min(W * 0.5, 360), bh = bw * 0.6, bx = (W - bw) / 2, by = H * 0.08;
  ctx.save(); ctx.globalAlpha = fade;
  ctx.fillStyle = "#0e142c"; ctx.strokeStyle = "rgba(220,200,150,0.8)"; ctx.lineWidth = 2;
  ctx.beginPath(); ctx.roundRect ? ctx.roundRect(bx, by, bw, bh, 14) : ctx.rect(bx, by, bw, bh); ctx.fill(); ctx.stroke();
  ctx.fillStyle = "rgba(255,255,255,0.35)"; for (let k = 0; k < 40; k++) { ctx.beginPath(); ctx.arc(bx + ((k * 73) % 100) / 100 * bw, by + ((k * 37) % 100) / 100 * bh, 0.8, 0, TAU); ctx.fill(); }   // 잔별
  if (c.milky) { const gr = ctx.createLinearGradient(bx + bw * 0.3, by, bx + bw * 0.6, by + bh); gr.addColorStop(0, "rgba(200,210,255,0)"); gr.addColorStop(0.5, "rgba(200,210,255,0.22)"); gr.addColorStop(1, "rgba(200,210,255,0)"); ctx.fillStyle = gr; ctx.fillRect(bx, by, bw, bh); }   // 은하수
  if (c.smudge) { ctx.fillStyle = "rgba(220,220,255,0.3)"; ctx.beginPath(); ctx.ellipse(bx + c.smudge[0] * bw, by + c.smudge[1] * bh, 9, 4, -0.5, 0, TAU); ctx.fill(); }
  const P = (k) => [bx + bw * 0.08 + c.s[k][0] * bw * 0.84, by + bh * 0.06 + c.s[k][1] * bh * 0.72], shown = Math.min(c.s.length, Math.floor(el / 0.35) + 1);
  ctx.strokeStyle = "rgba(170,200,255,0.55)"; ctx.lineWidth = 1.4; ctx.setLineDash([4, 3]);
  for (const [a, b] of c.l) if (a < shown && b < shown) { const [x1, y1] = P(a), [x2, y2] = P(b); ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(x2, y2); ctx.stroke(); }
  ctx.setLineDash([]);
  for (let k = 0; k < shown; k++) { const [x, y] = P(k), big = (c.b || []).includes(k), red = (c.r || []).includes(k), tw = 0.75 + 0.25 * Math.sin(now / 300 + k * 2), r = (big ? 3.6 : 2.4) * tw;
    ctx.fillStyle = red ? "rgba(255,150,110,0.35)" : "rgba(255,245,200,0.3)"; ctx.beginPath(); ctx.arc(x, y, r * 2.6, 0, TAU); ctx.fill();
    ctx.fillStyle = red ? "#ffb08a" : "#fff8dc"; ctx.beginPath(); ctx.arc(x, y, r, 0, TAU); ctx.fill(); }
  ctx.fillStyle = "#f3e6c4"; ctx.font = `bold ${Math.round(bw * 0.055)}px sans-serif`; ctx.textAlign = "center"; ctx.fillText(sh.nm || "", bx + bw / 2, by + bh - bh * 0.07);
  ctx.restore();
}
function drawFoxBride(wx, wy, face, i, u, now, toX, toY) {   // 582장 여우 혼례: 다섯 마리가 줄지어, 셋째는 붉은 너울 쓴 새색시, 첫째는 초롱을 문다
  const x = toX(wx), y = toY(wy); if (!onScreen(x, y, u * 3)) return;
  const g = ctx, step = Math.sin(now / 140 + i) * u * 0.06;
  g.save(); g.translate(x, y); g.scale(face, 1); drawFoxBody(g, u, now + i * 90, false, step);
  if (i === 2) { inked(g, "#c8323a", lineW(u) * 0.4, (c) => { c.moveTo(0.35 * u, -0.95 * u); c.quadraticCurveTo(0.75 * u, -1.25 * u, 0.85 * u, -0.85 * u); c.quadraticCurveTo(0.4 * u, -0.6 * u, -0.25 * u, -0.6 * u); c.quadraticCurveTo(0, -0.95 * u, 0.35 * u, -0.95 * u); c.closePath(); }); g.fillStyle = "#f2c94c"; g.beginPath(); g.arc(0.62 * u, -1.05 * u, u * 0.06, 0, TAU); g.fill(); }   // 너울·꽃
  if (i === 0) { g.strokeStyle = "#5b4630"; g.lineWidth = Math.max(1, u * 0.04); g.beginPath(); g.moveTo(0.95 * u, -0.6 * u); g.lineTo(1.15 * u, -0.95 * u); g.stroke(); const gl = 0.7 + 0.3 * Math.sin(now / 200); g.fillStyle = `rgba(255,180,70,${gl})`; g.beginPath(); g.ellipse(1.15 * u, -0.8 * u, u * 0.12, u * 0.16, 0, 0, TAU); g.fill(); }   // 초롱
  g.restore();
}
function drawFoxShower(now) {   // 582장 여우비: 해 아래 반짝이는 금빛 빗줄기 (화면에 고정)
  const t = now / 1000, n = 70;
  ctx.save(); ctx.lineCap = "round";
  for (let k = 0; k < n; k++) {
    const sx = (k * 137) % W, sp = 380 + (k % 7) * 40, yy = ((t * sp + k * 53) % (H + 60)) - 30, xx = (sx + yy * 0.18) % W;
    ctx.strokeStyle = k % 4 === 0 ? "rgba(255,230,120,0.85)" : "rgba(235,245,255,0.65)"; ctx.lineWidth = k % 4 === 0 ? 2.2 : 1.5;
    ctx.beginPath(); ctx.moveTo(xx, yy); ctx.lineTo(xx + 4, yy + 20); ctx.stroke();
  }
  const gr = ctx.createRadialGradient(W * 0.85, -H * 0.1, 10, W * 0.85, -H * 0.1, H * 0.9); gr.addColorStop(0, "rgba(255,240,180,0.25)"); gr.addColorStop(1, "rgba(255,240,180,0)"); ctx.fillStyle = gr; ctx.fillRect(0, 0, W, H);
  ctx.restore();
}

const CLOUD_NAMES = ["토끼", "고래", "양", "거북이", "용", "지하철"];   // 581장 (gureum.SHAPES 와 같은 차례)
const CLOUD_SHAPES = [
  [[0, 0, 1.1, 0.8], [1.2, -0.5, 0.6, 0.55], [1.05, -1.4, 0.18, 0.55], [1.4, -1.35, 0.18, 0.5], [-1.15, 0.05, 0.35, 0.3], [0.6, 0.65, 0.4, 0.2], [-0.5, 0.65, 0.4, 0.2]],
  [[0, 0, 1.8, 0.8], [1.6, 0.1, 0.7, 0.6], [-1.9, -0.2, 0.35, 0.45], [-2.3, -0.6, 0.45, 0.2], [-2.3, 0.2, 0.45, 0.2], [1.4, -1.15, 0.13, 0.35], [1.15, -1.5, 0.22, 0.14], [1.65, -1.5, 0.22, 0.14]],
  [[0, 0, 1.0, 0.7], [-0.8, -0.3, 0.5, 0.5], [0, -0.6, 0.55, 0.5], [0.8, -0.3, 0.5, 0.5], [-0.9, 0.3, 0.45, 0.4], [0.9, 0.3, 0.45, 0.4], [1.55, -0.15, 0.4, 0.33], [-0.6, 0.85, 0.13, 0.35], [0.6, 0.85, 0.13, 0.35]],
  [[0, 0, 1.3, 0.7], [0, -0.35, 1.0, 0.55], [1.65, 0.05, 0.42, 0.33], [-1.45, 0.2, 0.28, 0.15], [0.85, 0.65, 0.32, 0.2], [-0.85, 0.65, 0.32, 0.2]],
  [...Array.from({ length: 10 }, (_, i) => [-2.6 + i * 0.55, Math.sin(i * 0.9) * 0.45, 0.42 - i * 0.015, 0.4 - i * 0.015]), [2.9, -0.35, 0.62, 0.42], [3.05, -0.95, 0.12, 0.32], [3.35, -0.85, 0.12, 0.28], [3.5, -0.2, 0.3, 0.12]],
  [[-1.75, 0, 0.92, 0.48], [0, 0, 0.92, 0.48], [1.75, 0, 0.92, 0.48], [2.65, 0.05, 0.35, 0.44], [-2.6, 0.05, 0.3, 0.42]],
];
function drawCloudShape(k, now) {   // 581장 구름 구경: 하늘 위쪽에 오늘의 뭉게구름이 천천히 흘러간다 (화면에 고정)
  const sh = CLOUD_SHAPES[k] || CLOUD_SHAPES[0], t = now / 1000, u = Math.min(W, H) * 0.065;
  const cx = W * 0.42 + Math.sin(t / 30) * W * 0.12, cy = H * 0.11 + Math.sin(t / 7) * u * 0.08;
  ctx.save();
  ctx.fillStyle = "rgba(150,165,185,0.2)"; for (const [x, y, rx, ry] of sh) { ctx.beginPath(); ctx.ellipse(cx + x * u, cy + (y + 0.18) * u, rx * u * 1.05, ry * u * 1.05, 0, 0, TAU); ctx.fill(); }
  ctx.fillStyle = "rgba(255,255,255,0.62)"; for (const [x, y, rx, ry] of sh) { ctx.beginPath(); ctx.ellipse(cx + x * u, cy + y * u, rx * u, ry * u, 0, 0, TAU); ctx.fill(); }
  ctx.fillStyle = "rgba(255,255,255,0.6)"; for (const [x, y, rx, ry] of sh) { ctx.beginPath(); ctx.ellipse(cx + (x - rx * 0.25) * u, cy + (y - ry * 0.35) * u, rx * u * 0.45, ry * u * 0.3, 0, 0, TAU); ctx.fill(); }
  if (k === 5) { ctx.fillStyle = "rgba(170,190,215,0.45)"; for (const x0 of [-1.75, 0, 1.75]) for (const dx of [-0.45, 0, 0.45]) ctx.fillRect(cx + (x0 + dx - 0.15) * u, cy - 0.22 * u, 0.3 * u, 0.25 * u); }   // 지하철 창문
  if (k === 0 || k === 1 || k === 3 || k === 4) { const eye = { 0: [1.4, -0.55], 1: [1.9, -0.05], 3: [1.8, -0.05], 4: [3.1, -0.45] }[k]; ctx.fillStyle = "rgba(140,155,175,0.55)"; ctx.beginPath(); ctx.arc(cx + eye[0] * u, cy + eye[1] * u, u * 0.07, 0, TAU); ctx.fill(); }
  ctx.restore();
}

function drawMorningStar(now, darkness) {   // 644장 샛별: 동틀 녘 오른쪽(동쪽) 하늘 낮게 또렷한 별 하나, 십자 빛살이 반짝
  const g = ctx, a = Math.max(0.35, Math.min(1, darkness * 1.6)), x = W * 0.84, y = H * 0.22, r = Math.min(W, H) * 0.012, tw = 0.85 + 0.15 * Math.sin(now / 420);
  g.save();
  const glow = g.createRadialGradient(x, y, 0, x, y, r * 4.5); glow.addColorStop(0, `rgba(255,250,225,${0.4 * a})`); glow.addColorStop(1, "rgba(255,250,225,0)");
  g.fillStyle = glow; g.beginPath(); g.arc(x, y, r * 4.5, 0, TAU); g.fill();
  const dawn = g.createRadialGradient(W, H * 0.2, 0, W, H * 0.2, W * 0.45); dawn.addColorStop(0, `rgba(130,160,215,${0.2 * a})`); dawn.addColorStop(1, "rgba(130,160,215,0)"); g.fillStyle = dawn; g.fillRect(W * 0.5, 0, W * 0.5, H * 0.7);   // 동녘이 희붐하다
  g.strokeStyle = `rgba(255,252,235,${0.8 * a})`; g.lineWidth = Math.max(1, r * 0.25); g.lineCap = "round";
  g.beginPath(); g.moveTo(x - r * 5 * tw, y); g.lineTo(x + r * 5 * tw, y); g.moveTo(x, y - r * 5 * tw); g.lineTo(x, y + r * 5 * tw); g.stroke();   // 빛살
  g.fillStyle = `rgba(255,255,245,${a})`; g.beginPath(); g.arc(x, y, r, 0, TAU); g.fill();
  g.fillStyle = `rgba(255,245,215,${0.85 * a})`; g.font = `bold ${Math.round(Math.max(12, r * 2.4))}px sans-serif`; g.textAlign = "center"; g.fillText("샛별", x, y + r * 7.5);
  g.restore();
}
function drawBloodMoon(depth, now, darkness) {   // 631장 월식: 하늘 왼쪽 위 보름달이 지구 그림자에 들어 구릿빛으로. 온 땅이 불그스름
  const g = ctx, a = Math.min(1, (darkness - 0.4) / 0.3), d = Math.max(0, Math.min(1, depth));
  if (a <= 0) return;
  g.save();
  g.fillStyle = `rgba(110,30,15,${0.16 * d * a})`; g.fillRect(0, 0, W, H);   // 붉은 기운
  const r = Math.min(W, H) * 0.055, mx = W * 0.2, my = H * 0.17;
  const glow = g.createRadialGradient(mx, my, r * 0.6, mx, my, r * 3.2); glow.addColorStop(0, `rgba(200,80,40,${0.35 * a})`); glow.addColorStop(1, "rgba(200,80,40,0)");
  g.fillStyle = glow; g.beginPath(); g.arc(mx, my, r * 3.2, 0, TAU); g.fill();
  g.fillStyle = `rgba(255,243,200,${a})`; g.beginPath(); g.arc(mx, my, r, 0, TAU); g.fill();   // 보름달
  g.save(); g.beginPath(); g.arc(mx, my, r, 0, TAU); g.clip();
  const off = (1 - d) * r * 2.1;   // 그림자가 왼쪽에서 들어와 가운데를 지난다
  const sh = g.createRadialGradient(mx - off, my, r * 0.2, mx - off, my, r * 1.35); sh.addColorStop(0, `rgba(150,40,20,${0.95 * a})`); sh.addColorStop(0.75, `rgba(185,70,35,${0.9 * a})`); sh.addColorStop(1, `rgba(120,40,30,${0.4 * a})`);
  g.fillStyle = sh; g.beginPath(); g.arc(mx - off, my, r * 1.35, 0, TAU); g.fill();
  g.fillStyle = `rgba(90,25,15,${0.35 * a})`; for (const [dx, dy, rr] of [[-0.3, -0.2, 0.22], [0.25, 0.15, 0.17], [-0.05, 0.35, 0.12]]) { g.beginPath(); g.arc(mx + dx * r, my + dy * r, rr * r, 0, TAU); g.fill(); }   // 바다 무늬
  g.restore();
  g.strokeStyle = `rgba(43,29,20,${0.8 * a})`; g.lineWidth = 2; g.beginPath(); g.arc(mx, my, r, 0, TAU); g.stroke();
  g.restore();
}
function drawComet(now, darkness) {   // 578장 살별: 하늘 오른쪽 위, 빛나는 머리와 휘어 흩어지는 긴 꼬리 (화면에 고정)
  const g = ctx, Wd = W, Hd = H;
  const a = Math.min(1, (darkness - 0.45) / 0.3), t = now / 1000;
  if (a <= 0) return;
  const hx = Wd * 0.72, hy = Hd * 0.16, len = Math.min(Wd, Hd) * 0.5;
  g.save(); g.globalCompositeOperation = "lighter";
  for (let k = 0; k < 3; k++) {   // 꼬리 세 가닥 (먼지 꼬리는 넓고 누렇게, 이온 꼬리는 곧고 푸르게)
    const bend = (k - 1) * 0.12, w = [0.16, 0.09, 0.05][k] * len, col = ["255,236,190", "200,225,255", "170,205,255"][k];
    const ex = hx - len * (1.0 + k * 0.08), ey = hy - len * (0.42 - bend);
    const grd = g.createLinearGradient(hx, hy, ex, ey); grd.addColorStop(0, `rgba(${col},${0.5 * a})`); grd.addColorStop(1, `rgba(${col},0)`);
    g.fillStyle = grd; g.beginPath(); g.moveTo(hx, hy - 3); g.quadraticCurveTo(hx - len * 0.5, hy - len * (0.15 - bend) - w * 0.4, ex, ey - w); g.lineTo(ex, ey + w * 0.6); g.quadraticCurveTo(hx - len * 0.5, hy - len * (0.15 - bend) + w * 0.3, hx, hy + 3); g.closePath(); g.fill();
  }
  for (let i = 0; i < 14; i++) { const ph = (t * 0.05 + i / 14) % 1, px = hx - len * ph * 0.95, py = hy - len * ph * 0.38 + Math.sin(i * 2.3) * len * 0.05 * ph; g.fillStyle = `rgba(255,250,230,${0.5 * a * (1 - ph)})`; g.beginPath(); g.arc(px, py, 1.2, 0, TAU); g.fill(); }   // 흩날리는 먼지
  const r = 5 + Math.sin(t * 2.2) * 0.8, gl = g.createRadialGradient(hx, hy, 0, hx, hy, r * 5);
  gl.addColorStop(0, `rgba(255,255,245,${a})`); gl.addColorStop(0.25, `rgba(220,240,255,${0.7 * a})`); gl.addColorStop(1, "rgba(180,210,255,0)");
  g.fillStyle = gl; g.beginPath(); g.arc(hx, hy, r * 5, 0, TAU); g.fill();
  g.restore();
}

function drawStoneSteps(m, x, y, sc, now) {   // 576장 산마루 바윗길: 벼랑으로 오르는 돌계단, 곁에 작은 돌무더기와 헝겊 표지
  const u = sc, lw = Math.max(1.2, u * 0.05);
  ctx.save();
  for (let k = 0; k < 8; k++) {   // 계단 돌: 벼랑 쪽(동쪽)으로 갈수록 높고 작게
    const sx = x + k * u * 1.15, sy = y + (k % 2 ? -0.3 : 0.25) * u - k * u * 0.22, w = u * (1.7 - k * 0.09), h = u * (0.75 - k * 0.04);
    inked(ctx, k % 2 ? "#a39b8b" : "#b4ac9b", lw, (c) => { c.moveTo(sx - w / 2, sy); c.lineTo(sx - w / 2 + u * 0.12, sy - h); c.lineTo(sx + w / 2 - u * 0.1, sy - h - u * 0.05); c.lineTo(sx + w / 2, sy); c.closePath(); });
    ctx.fillStyle = "rgba(255,255,255,0.2)"; ctx.fillRect(sx - w / 2 + u * 0.15, sy - h + u * 0.05, w * 0.5, u * 0.07);
  }
  const cx = x - u * 1.3, cy = y + u * 0.4;   // 돌무더기 (누가 쌓았나)
  for (const [dx, dy, r] of [[0, 0, 0.42], [0.45, 0.05, 0.34], [0.2, -0.38, 0.3], [0.25, -0.7, 0.2]]) inked(ctx, "#8e8778", lw, (c) => c.ellipse(cx + dx * u, cy + dy * u, r * u, r * u * 0.75, 0, 0, TAU));
  ctx.strokeStyle = "#6a4a2a"; ctx.lineWidth = Math.max(1.2, u * 0.07); ctx.beginPath(); ctx.moveTo(cx + u * 0.25, cy - u * 0.85); ctx.lineTo(cx + u * 0.25, cy - u * 2.0); ctx.stroke();   // 막대
  const t = now / 1000, sw = Math.sin(t * 3) * u * 0.08;
  inked(ctx, m[4] ? "#d9534a" : "#e8d8b0", Math.max(1, u * 0.03), (c) => { c.moveTo(cx + u * 0.25, cy - u * 2.0); c.lineTo(cx + u * 0.85 + sw, cy - u * 1.85); c.lineTo(cx + u * 0.25, cy - u * 1.65); });   // 헝겊 (오른 뒤엔 붉은 헝겊)
  ctx.restore();
}

function drawDangsan(d, x, y, sc, now, under) {   // 575장 당산나무: 아름드리 느티나무, 돌 제단, 금줄 (철 따라 잎 빛깔)
  const t = now / 1000, u = sc, season = (S.wx && S.wx.season) || "봄", winter = d[3], lw = Math.max(1.5, u * 0.07);
  ctx.save();
  ctx.fillStyle = "rgba(30,40,20,0.22)"; ctx.beginPath(); ctx.ellipse(x + u * 0.6, y + u * 0.2, u * 6.2, u * 2.4, 0, 0, TAU); ctx.fill();   // 그늘
  inked(ctx, "#a29a8a", lw, (c) => c.ellipse(x + u * 1.6, y + u * 0.35, u * 0.9, u * 0.42, 0, 0, TAU));   // 돌 제단
  ctx.fillStyle = "rgba(255,255,255,0.25)"; ctx.beginPath(); ctx.ellipse(x + u * 1.4, y + u * 0.22, u * 0.45, u * 0.15, 0, 0, TAU); ctx.fill();
  // 줄기: 굵고 울퉁불퉁, 밑동이 뿌리로 퍼진다
  inked(ctx, "#6b4a30", lw, (c) => { c.moveTo(x - u * 1.3, y + u * 0.2); c.quadraticCurveTo(x - u * 0.7, y - u * 0.2, x - u * 0.75, y - u * 1.6); c.quadraticCurveTo(x - u * 0.9, y - u * 3.2, x - u * 1.9, y - u * 4.2); c.lineTo(x - u * 1.2, y - u * 4.5); c.quadraticCurveTo(x - u * 0.2, y - u * 3.6, x, y - u * 3.4); c.quadraticCurveTo(x + u * 0.4, y - u * 4.0, x + u * 1.5, y - u * 4.6); c.lineTo(x + u * 2.0, y - u * 4.2); c.quadraticCurveTo(x + u * 0.9, y - u * 3.2, x + u * 0.75, y - u * 1.6); c.quadraticCurveTo(x + u * 0.7, y - u * 0.2, x + u * 1.4, y + u * 0.2); c.quadraticCurveTo(x, y + u * 0.45, x - u * 1.3, y + u * 0.2); c.closePath(); });
  ctx.strokeStyle = "rgba(40,25,15,0.45)"; ctx.lineWidth = Math.max(1, u * 0.05);
  for (const [a, b2, c2] of [[-0.35, -0.3, -2.6], [0.2, -0.4, -2.2], [-0.05, -1.4, -3.1]]) { ctx.beginPath(); ctx.moveTo(x + a * u, y + b2 * u); ctx.quadraticCurveTo(x + (a + 0.15) * u, y + (b2 + c2) * 0.5 * u, x + (a - 0.1) * u, y + c2 * u); ctx.stroke(); }   // 껍질 결
  ctx.fillStyle = "#3e2a1a"; ctx.beginPath(); ctx.ellipse(x + u * 0.15, y - u * 1.9, u * 0.22, u * 0.3, 0, 0, TAU); ctx.fill();   // 옹이 구멍
  if (d[2]) {   // 금줄: 새끼줄에 흰 종이
    ctx.strokeStyle = "#c9a96a"; ctx.lineWidth = Math.max(1.5, u * 0.1); ctx.beginPath(); ctx.moveTo(x - u * 0.82, y - u * 1.1); ctx.quadraticCurveTo(x, y - u * 0.85, x + u * 0.82, y - u * 1.1); ctx.stroke();
    for (let k = 0; k < 5; k++) { const px = x - u * 0.6 + k * u * 0.3, py = y - u * 1.0 + Math.abs(k - 2) * -u * 0.04, sw = Math.sin(t * 2 + k) * u * 0.04; inked(ctx, "#fbf8ef", Math.max(1, u * 0.03), (c) => { c.moveTo(px, py); c.lineTo(px + u * 0.1 + sw, py + u * 0.18); c.lineTo(px - u * 0.04 + sw, py + u * 0.3); c.lineTo(px + u * 0.08 + sw, py + u * 0.46); }); }
  }
  // 가지·잎
  if (winter) {
    ctx.strokeStyle = "#5a3e28"; ctx.lineCap = "round";
    for (const [bx, by, ex, ey] of [[-1.6, -4.3, -3.6, -5.6], [-1.6, -4.3, -1.2, -6.4], [1.8, -4.4, 3.8, -5.8], [1.8, -4.4, 1.4, -6.6], [0, -3.5, 0.2, -6.0]]) { ctx.lineWidth = Math.max(1, u * 0.12); ctx.beginPath(); ctx.moveTo(x + bx * u, y + by * u); ctx.lineTo(x + ex * u, y + ey * u); ctx.stroke(); ctx.lineWidth = Math.max(1, u * 0.05); ctx.beginPath(); ctx.moveTo(x + (bx + ex) / 2 * u, y + (by + ey) / 2 * u); ctx.lineTo(x + ((bx + ex) / 2 + 0.6) * u, y + ((by + ey) / 2 - 0.7) * u); ctx.stroke(); }
    ctx.restore(); return;
  }
  const P = { 봄: ["#7fbf5a", "#9fd36e", "#5e9e44"], 여름: ["#3f8a3a", "#58a04a", "#2f6e2e"], 가을: ["#d98a2b", "#e8b13a", "#b8641f"] }[season] || ["#58a04a", "#7fbf5a", "#3f8a3a"];
  if (under) ctx.globalAlpha = 0.5;   // 그늘 밑에 서 있으면 잎이 비친다
  const blobs = [[-3.4, -5.0, 2.0], [-1.6, -6.2, 2.3], [0.6, -6.7, 2.4], [2.8, -6.0, 2.2], [3.9, -4.8, 1.7], [-3.9, -3.9, 1.5], [0.2, -4.9, 2.2], [-1.9, -4.4, 1.8], [2.2, -4.3, 1.8]];
  for (let i = 0; i < blobs.length; i++) { const [bx, by, r] = blobs[i], sw = Math.sin(t * 0.8 + i) * u * 0.05; inked(ctx, P[i % 3 === 2 ? 2 : 0], lw, (c) => c.ellipse(x + bx * u + sw, y + by * u, r * u, r * u * 0.78, 0, 0, TAU)); }
  for (let i = 0; i < blobs.length; i++) { const [bx, by, r] = blobs[i]; ctx.fillStyle = P[1]; ctx.beginPath(); ctx.ellipse(x + (bx - r * 0.25) * u, y + (by - r * 0.3) * u, r * u * 0.5, r * u * 0.32, -0.3, 0, TAU); ctx.fill(); }   // 햇빛 받은 쪽
  if (season === "가을") for (let k = 0; k < 4; k++) { const ph = (t * 0.15 + k * 0.25) % 1, lx = x + Math.sin(k * 3.1 + t * 0.6) * u * 3, ly = y - u * 4 + ph * u * 4.3; ctx.globalAlpha = (under ? 0.5 : 1) * (1 - ph * 0.6); ctx.fillStyle = P[k % 3]; ctx.beginPath(); ctx.ellipse(lx, ly, u * 0.14, u * 0.08, t + k, 0, TAU); ctx.fill(); }   // 지는 잎
  ctx.restore();
}

function drawWaterfall(f, x, y, sc, now) {   // 574장 폭포: 강을 가로지른 바위 벼랑, 휘어 떨어지는 물줄기, 하얀 소용돌이 소·물보라·무지개 (겨울엔 고드름)
  const t = now / 1000, hw = (f[2] / 2 + 0.6) * sc, drop = sc * 3.0, lip = y - drop, frozen = f[6], lw = Math.max(1.5, sc * 0.06);
  ctx.save();
  // 위쪽 벼랑 바위: 둥근 바위 여럿을 겹쳐 쌓은 턱
  const rocks = [[-1.25, -0.2, 1.1], [-0.95, -0.55, 0.9], [-0.55, -0.75, 0.75], [-0.15, -0.85, 0.7], [0.25, -0.82, 0.72], [0.65, -0.7, 0.8], [1.0, -0.5, 0.95], [1.3, -0.15, 1.05]];
  for (const [rx, ry, rs] of rocks) { const bx = x + rx * hw, by = lip + ry * sc, r = rs * sc * 1.25; inked(ctx, "#7d7568", lw, (c) => c.ellipse(bx, by, r * 1.15, r * 0.8, 0, 0, TAU)); ctx.fillStyle = "rgba(255,255,255,0.16)"; ctx.beginPath(); ctx.ellipse(bx - r * 0.3, by - r * 0.3, r * 0.5, r * 0.25, -0.3, 0, TAU); ctx.fill(); ctx.fillStyle = "rgba(96,130,70,0.55)"; ctx.beginPath(); ctx.ellipse(bx + r * 0.1, by - r * 0.6, r * 0.55, r * 0.18, 0.1, 0, TAU); ctx.fill(); }   // 이끼
  // 벼랑 면 (물줄기 뒤 젖은 바위)
  inked(ctx, "#5d5850", lw, (c) => { c.moveTo(x - hw, lip); c.lineTo(x + hw, lip); c.lineTo(x + hw * 1.05, y); c.lineTo(x - hw * 1.05, y); c.closePath(); });
  // 아래쪽 양 옆 바위
  for (const [rx, rs] of [[-1.25, 1.0], [1.25, 1.1], [-0.95, 0.55], [1.0, 0.6]]) { const bx = x + rx * hw, by = y + sc * 0.3, r = rs * sc; inked(ctx, "#8a8274", lw, (c) => c.ellipse(bx, by, r * 1.2, r * 0.75, 0, 0, TAU)); ctx.fillStyle = "rgba(255,255,255,0.15)"; ctx.beginPath(); ctx.ellipse(bx - r * 0.35, by - r * 0.3, r * 0.45, r * 0.2, -0.3, 0, TAU); ctx.fill(); }
  if (frozen) {   // 빙폭: 고드름 기둥
    for (let k = 0; k < 11; k++) { const cx = x - hw * 0.85 + (hw * 1.7 * k) / 10, len = drop * (0.55 + 0.45 * ((k * 37) % 10) / 10), w2 = sc * (0.18 + ((k * 13) % 5) * 0.04); inked(ctx, k % 2 ? "#d8ecf6" : "#c4e0ee", Math.max(1, sc * 0.04), (c) => { c.moveTo(cx - w2, lip); c.lineTo(cx + w2, lip); c.lineTo(cx, lip + len); c.closePath(); }); ctx.fillStyle = "rgba(255,255,255,0.7)"; ctx.fillRect(cx - w2 * 0.4, lip + sc * 0.1, w2 * 0.25, len * 0.5); }
    inked(ctx, "#eef7fb", lw, (c) => c.ellipse(x, y + sc * 0.4, hw * 0.95, sc * 0.7, 0, 0, TAU));
    ctx.restore(); return;
  }
  // 물줄기: 턱 위로 불룩 넘쳐 곧게 떨어진다
  const g = ctx.createLinearGradient(0, lip - sc * 0.4, 0, y); g.addColorStop(0, "#6fb8dc"); g.addColorStop(0.4, "#a9daf0"); g.addColorStop(1, "#eef9fe");
  inked(ctx, g, lw, (c) => { c.moveTo(x - hw * 0.82, lip - sc * 0.15); c.quadraticCurveTo(x, lip - sc * 0.75, x + hw * 0.82, lip - sc * 0.15); c.lineTo(x + hw * 0.9, y); c.lineTo(x - hw * 0.9, y); c.closePath(); });
  ctx.lineCap = "round";
  for (let k = 0; k < 18; k++) { const cx = x - hw * 0.8 + (hw * 1.6 * k) / 17, ph = (t * 1.4 + k * 0.23) % 1, y0 = lip + ph * drop * 0.8, l = drop * (0.18 + 0.12 * ((k * 7) % 3)); ctx.strokeStyle = k % 3 ? "rgba(50,110,160,0.55)" : "rgba(255,255,255,0.95)"; ctx.lineWidth = Math.max(1, sc * (k % 3 ? 0.06 : 0.1)); ctx.beginPath(); ctx.moveTo(cx, y0); ctx.lineTo(cx + sc * 0.02, Math.min(y, y0 + l)); ctx.stroke(); }
  // 소: 하얗게 끓는 거품 테
  ctx.fillStyle = "rgba(255,255,255,0.85)"; ctx.beginPath(); ctx.ellipse(x, y + sc * 0.2, hw * 0.98, sc * 0.75, 0, 0, TAU); ctx.fill();
  for (let k = 0; k < 16; k++) { const ph = (t * 0.6 + k / 16) % 1, a = k * 2.4, fx = x + Math.cos(a) * hw * (0.4 + ph * 0.6), fy = y + sc * 0.2 + Math.sin(a) * sc * (0.3 + ph * 0.6); ctx.strokeStyle = `rgba(120,175,205,${0.6 * (1 - ph)})`; ctx.lineWidth = Math.max(1, sc * 0.05); ctx.beginPath(); ctx.ellipse(fx, fy, sc * (0.2 + ph * 0.3), sc * (0.08 + ph * 0.1), 0, 0, TAU); ctx.stroke(); }
  // 물보라 안개
  for (let k = 0; k < 12; k++) { const ph = (t * 0.45 + k / 12) % 1, fx = x + Math.sin(k * 2.1 + t * 0.5) * hw * 0.9, fr = sc * (0.35 + ph * 0.7); ctx.fillStyle = `rgba(255,255,255,${0.55 * (1 - ph)})`; ctx.beginPath(); ctx.arc(fx, y - ph * sc * 1.6, fr, 0, TAU); ctx.fill(); }
  if (f[5]) { const cols = ["#ff6b6b", "#ffb05a", "#ffe66b", "#7ad97a", "#6bb7ff", "#9a7aff"]; ctx.lineWidth = Math.max(1.5, sc * 0.1); for (let i = 0; i < cols.length; i++) { ctx.strokeStyle = cols[i]; ctx.globalAlpha = 0.38 + 0.08 * Math.sin(t * 1.3); ctx.beginPath(); ctx.arc(x, y + sc * 0.8, hw * 1.05 - i * sc * 0.11, Math.PI * 1.12, Math.PI * 1.88); ctx.stroke(); } ctx.globalAlpha = 1; }   // 무지개 (물보라 앞)
  ctx.restore();
}

function drawBog(b, x, y, sc, now, wet) {   // 549장 수렁: 젖은 진흙 웅덩이 (아는 수렁은 짙고 "수렁" 말뚝), 뽀글뽀글 거품
  const r = b[3] * sc, known = b[4], t = now / 1000, a = known ? 0.5 : (wet ? 0.28 : 0.16);
  ctx.save();
  ctx.fillStyle = `rgba(74,60,38,${a})`; ctx.beginPath(); ctx.ellipse(x, y, r, r * 0.62, 0, 0, TAU); ctx.fill();
  ctx.fillStyle = `rgba(52,44,28,${a * 0.9})`; ctx.beginPath(); ctx.ellipse(x + r * 0.12, y + r * 0.05, r * 0.62, r * 0.38, 0.2, 0, TAU); ctx.fill();
  ctx.strokeStyle = `rgba(140,150,110,${a * 0.6})`; ctx.lineWidth = Math.max(1, sc * 0.04); ctx.beginPath(); ctx.ellipse(x - r * 0.2, y - r * 0.1, r * 0.4, r * 0.16, 0, 0.3, 2.6); ctx.stroke();   // 물비늘
  for (let k = 0; k < 3; k++) { const ph = (t * 0.6 + k * 0.37 + b[0] * 0.13) % 1, bx = x + Math.sin(k * 2.3 + b[0]) * r * 0.45, by = y + Math.cos(k * 1.7) * r * 0.25; if (ph < 0.5) { ctx.strokeStyle = `rgba(200,190,160,${(0.5 - ph) * a * 1.6})`; ctx.beginPath(); ctx.arc(bx, by, sc * (0.05 + ph * 0.25), 0, TAU); ctx.stroke(); } }
  if (known) {   // 말뚝과 팻말
    const px = x + r * 0.85, py = y - r * 0.35;
    ctx.strokeStyle = "#6a4a2a"; ctx.lineWidth = Math.max(1.5, sc * 0.09); ctx.lineCap = "round"; ctx.beginPath(); ctx.moveTo(px, py); ctx.lineTo(px, py - sc * 1.3); ctx.stroke();
    inked(ctx, "#e8d8b0", Math.max(1, sc * 0.04), (c) => c.rect(px - sc * 0.5, py - sc * 1.45, sc * 1.0, sc * 0.4));
    ctx.fillStyle = "#7a2a1a"; ctx.font = `bold ${Math.max(9, Math.round(sc * 0.3))}px sans-serif`; ctx.textAlign = "center"; ctx.fillText("수렁", px, py - sc * 1.15);
  }
  ctx.restore();
}

function drawAgj(g, x, y, sc, now) {   // 524장 아지랑이: 일렁이는 열기 너머 희미한 빌딩 숲, 그 아래 반짝이는 옛 물건
  const t = now / 1000;
  ctx.save();
  const ghost = 0.2 + 0.08 * Math.sin(t * 0.7);
  ctx.fillStyle = `rgba(120,130,150,${ghost})`;
  const H_ = [3.2, 4.6, 2.6, 5.4, 3.8, 2.2, 4.2];
  for (let i = 0; i < H_.length; i++) { const bx = x + (i - 3.5) * sc * 0.9 + Math.sin(t * 2 + i) * sc * 0.06, bh = H_[i] * sc; ctx.fillRect(bx, y - sc * 1.2 - bh, sc * 0.75, bh); }
  ctx.strokeStyle = `rgba(255,250,230,${0.25 + 0.1 * Math.sin(t * 3)})`;
  ctx.lineWidth = Math.max(1, sc * 0.05);
  for (let k = 0; k < 4; k++) { ctx.beginPath(); const yy = y - sc * (0.4 + k * 0.5); for (let i = -6; i <= 6; i++) { const xx = x + i * sc * 0.5, w = Math.sin(t * 4 + i * 0.9 + k) * sc * 0.12; if (i === -6) ctx.moveTo(xx, yy + w); else ctx.lineTo(xx, yy + w); } ctx.stroke(); }
  const tw = 0.5 + 0.5 * Math.sin(t * 6), r = sc * (0.18 + 0.12 * tw);
  ctx.fillStyle = `rgba(255,240,170,${0.6 + 0.4 * tw})`;
  ctx.beginPath(); ctx.moveTo(x, y - r * 2); ctx.lineTo(x + r * 0.5, y - r * 0.5); ctx.lineTo(x + r * 2, y); ctx.lineTo(x + r * 0.5, y + r * 0.5); ctx.lineTo(x, y + r * 2); ctx.lineTo(x - r * 0.5, y + r * 0.5); ctx.lineTo(x - r * 2, y); ctx.lineTo(x - r * 0.5, y - r * 0.5); ctx.closePath(); ctx.fill();
  ctx.restore();
}

function drawSun(sn, toX, toY, sc, now) {   // 478장 해바라기: 자라는 줄기와 잎, 핀 꽃은 해를 따라 고개를 돌리고(아침 동쪽→저녁 서쪽, 밤엔 동쪽을 보고 기다림), 여물면 푹 숙인다
  const x = toX(sn[1]), y = toY(sn[2]), u = sc, lw = Math.max(1, sc * 0.035), g0 = sn[3], st = sn[4];
  const m = S.snaps[S.snaps.length - 1] || {}, tod = m.tod || 0, day = !m.night && tod < 2400, f = day ? Math.min(1, Math.max(0, tod / 2400)) : 0;
  const face = st === 2 ? 0 : (day ? Math.cos(f * Math.PI) : 0.85);   // +1 동쪽, -1 서쪽
  const h = u * (0.25 + 2.25 * g0), sway = Math.sin(now / 900 + sn[1]) * u * 0.05 * g0, tx = x + sway, ty = y - h;
  ctx.save(); ctx.lineCap = "round"; ctx.lineJoin = "round";
  ctx.fillStyle = "rgba(40,30,20,0.18)"; ctx.beginPath(); ctx.ellipse(x, y, u * (0.2 + 0.35 * g0), u * 0.1, 0, 0, TAU); ctx.fill();
  ctx.strokeStyle = "#3f6e32"; ctx.lineWidth = Math.max(lw, u * (0.05 + 0.07 * g0)); ctx.beginPath(); ctx.moveTo(x, y); ctx.quadraticCurveTo(x + sway * 0.3, y - h * 0.5, tx, ty); ctx.stroke();
  const leaves = Math.max(1, Math.round(g0 * 4));
  for (let i = 0; i < leaves; i++) { const ly = y - h * (0.18 + i * 0.2), s = i % 2 ? 1 : -1, lsz = u * (0.16 + 0.16 * g0);
    inked(ctx, "#5b8f45", lw * 0.8, (c) => { c.ellipse(x + sway * (ly - y) / -h + s * lsz * 0.9, ly - lsz * 0.15, lsz, lsz * 0.45, s * -0.5, 0, TAU); }); }
  if (st === 0 && g0 < 0.75) {   // 봉오리
    inked(ctx, "#6f9e4f", lw, (c) => { c.arc(tx, ty, u * (0.06 + 0.12 * g0), 0, TAU); }); ctx.restore(); return; }
  if (st === 0) { inked(ctx, "#7aa856", lw, (c) => { c.arc(tx, ty, u * 0.2, 0, TAU); }); ctx.fillStyle = "#f2c230"; for (let i = 0; i < 6; i++) { const a = i / 6 * TAU; ctx.beginPath(); ctx.ellipse(tx + Math.cos(a) * u * 0.2, ty + Math.sin(a) * u * 0.2, u * 0.06, u * 0.03, a, 0, TAU); ctx.fill(); } ctx.restore(); return; }
  const R0 = u * 0.36, droop = st === 2;
  const hx = tx + face * u * 0.12, hy = ty + (droop ? u * 0.32 : 0);
  if (droop) { ctx.strokeStyle = "#5e6e2e"; ctx.lineWidth = Math.max(lw, u * 0.1); ctx.beginPath(); ctx.moveTo(tx, ty + u * 0.05); ctx.quadraticCurveTo(tx + u * 0.18, ty - u * 0.12, hx, hy - R0 * 0.3); ctx.stroke(); }
  const sx = droop ? 0.75 : Math.max(0.35, Math.abs(face) < 0.2 ? 1 : 1 - Math.abs(face) * 0.45), sy = droop ? 0.55 : 1;   // 옆을 보면 납작한 타원
  ctx.translate(hx, hy); ctx.scale(sx, sy); if (droop) ctx.rotate(0.25);
  const petal = droop ? "#c89a2a" : "#f6c62e", n = 18;
  for (let i = 0; i < n; i++) { const a = i / n * TAU + (sn[0] % 7) * 0.1; ctx.fillStyle = i % 2 ? petal : (droop ? "#b5862a" : "#f0a81e"); ctx.beginPath(); ctx.ellipse(Math.cos(a) * R0 * 1.15, Math.sin(a) * R0 * 1.15, R0 * 0.5, R0 * 0.2, a, 0, TAU); ctx.fill(); }
  inked(ctx, droop ? "#3a2614" : "#5a3a1e", lw, (c) => { c.arc(0, 0, R0 * 0.78, 0, TAU); });
  ctx.fillStyle = droop ? "#22160c" : "#3a2412"; for (let k = 0; k < 22; k++) { const rr = Math.sqrt((k + 0.5) / 22) * R0 * 0.68, a = k * 2.399; ctx.beginPath(); ctx.arc(Math.cos(a) * rr, Math.sin(a) * rr, R0 * 0.055, 0, TAU); ctx.fill(); }   // 씨 무늬(해바라기 나선)
  ctx.restore();
}
function drawPlaceSign(pl, toX, toY, sc) {   // 484장 땅 이름 팻말: 나무 말뚝에 널빤지, 숯으로 쓴 이름
  const x = toX(pl[1]), y = toY(pl[2]), u = sc, lw = Math.max(1, sc * 0.035);
  ctx.save(); ctx.font = `bold ${Math.max(12, Math.round(u * 0.5))}px serif`; const tw = ctx.measureText(pl[3]).width, bw = tw + u * 0.6, bh = u * 0.72, by = y - u * 2.1;
  ctx.fillStyle = "rgba(40,30,20,0.2)"; ctx.beginPath(); ctx.ellipse(x, y, u * 0.3, u * 0.09, 0, 0, TAU); ctx.fill();
  inked(ctx, "#7a5634", lw, (c) => { c.rect(x - u * 0.07, by, u * 0.14, y - by); });
  inked(ctx, "#c9a06a", lw, (c) => { c.moveTo(x - bw / 2, by - bh / 2); c.lineTo(x + bw / 2 - u * 0.12, by - bh / 2); c.lineTo(x + bw / 2 + u * 0.08, by); c.lineTo(x + bw / 2 - u * 0.12, by + bh / 2); c.lineTo(x - bw / 2, by + bh / 2); c.closePath(); });
  ctx.strokeStyle = "rgba(110,70,30,0.35)"; ctx.lineWidth = lw * 0.6; ctx.beginPath(); ctx.moveTo(x - bw / 2 + u * 0.1, by - bh * 0.15); ctx.lineTo(x + bw / 2 - u * 0.2, by - bh * 0.2); ctx.stroke();
  ctx.fillStyle = "#2b1d12"; ctx.textAlign = "center"; ctx.textBaseline = "middle"; ctx.fillText(pl[3], x - u * 0.03, by + u * 0.02);
  ctx.restore();
}
function drawHoduTree(x, y, sc, now, id) {   // 816장 호두: 우듬지에 매달린 푸른 겉껍질 호두, 둘씩 셋씩
  const g = ctx, t = now / 1000;
  g.save();
  for (let i = 0; i < 12; i++) { const a = i * 2.39996 + id, r = sc * (0.5 + (i % 4) * 0.4), px = x + Math.cos(a) * r * 1.15, py = y - sc * 3.2 + Math.sin(a) * r * 0.5 + Math.sin(t * 1.2 + i) * sc * 0.03;
    for (let j = 0; j < 1 + (i % 2); j++) inked(g, j ? "#6f9a3a" : "#5f8a32", Math.max(1, sc * 0.03), (c) => c.ellipse(px + j * sc * 0.18, py + j * sc * 0.05, sc * 0.13, sc * 0.15, 0, 0, TAU));
    g.fillStyle = "rgba(230,240,200,0.5)"; g.beginPath(); g.arc(px - sc * 0.04, py - sc * 0.05, sc * 0.035, 0, TAU); g.fill(); }
  g.restore();
}
function drawGanpan(x, y, sc, name) {   // 835장 간판: 가판 위 두 기둥에 건 널빤지, 숯 글씨
  const s = sc, w = s * (0.62 * name.length + 0.9), h = s * 0.85, top = y - s * 3.3;
  ctx.save();
  ctx.fillStyle = "#6b4a2b"; ctx.fillRect(x - w / 2 + s * 0.15, top + h * 0.5, s * 0.12, s * 1.6); ctx.fillRect(x + w / 2 - s * 0.27, top + h * 0.5, s * 0.12, s * 1.6);
  ctx.fillStyle = "rgba(0,0,0,0.2)"; ctx.fillRect(x - w / 2 + s * 0.08, top + s * 0.1, w, h);
  ctx.fillStyle = "#d9b37a"; ctx.strokeStyle = "#5a3d22"; ctx.lineWidth = Math.max(1, s * 0.06); ctx.fillRect(x - w / 2, top, w, h); ctx.strokeRect(x - w / 2, top, w, h);
  ctx.strokeStyle = "rgba(120,80,40,0.35)"; ctx.lineWidth = Math.max(1, s * 0.03); for (const k of [0.3, 0.7]) { ctx.beginPath(); ctx.moveTo(x - w / 2 + s * 0.1, top + h * k); ctx.lineTo(x + w / 2 - s * 0.1, top + h * k + s * 0.03); ctx.stroke(); }
  ctx.fillStyle = "#1e1610"; ctx.font = `bold ${Math.round(s * 0.55)}px serif`; ctx.textAlign = "center"; ctx.textBaseline = "middle"; ctx.fillText(name, x, top + h * 0.52);
  ctx.restore();
}

function drawSubak(x, y, sc, now, v) {   // 834장 수박: 땅을 기는 덩굴, 갈라진 잎, 노란 꽃, 줄무늬 수박
  const g = Math.min(6, v[2]), s = sc * 1.5;
  ctx.save();
  ctx.strokeStyle = "#4f7a2a"; ctx.lineWidth = Math.max(1, s * 0.06); ctx.lineCap = "round";
  const tips = [];
  for (let i = 0; i < Math.max(1, g); i++) { const a = -0.6 + i * 1.05, len = s * (0.5 + Math.min(g, 4) * 0.28); const ex = x + Math.cos(a) * len, ey = y + Math.sin(a) * len * 0.45; ctx.beginPath(); ctx.moveTo(x, y); ctx.quadraticCurveTo((x + ex) / 2 + s * 0.15, (y + ey) / 2 - s * 0.2, ex, ey); ctx.stroke(); tips.push([ex, ey]); }
  for (const [lx, ly] of tips) for (let k = 0; k < 2; k++) { const px = lx + (k ? -1 : 1) * s * 0.2, py = ly - s * 0.08 * k; ctx.fillStyle = k ? "#5f9a33" : "#6faf3c"; ctx.beginPath(); ctx.moveTo(px, py); for (let j = 0; j < 5; j++) { const aa = j / 5 * TAU; ctx.lineTo(px + Math.cos(aa) * s * 0.2, py + Math.sin(aa) * s * 0.12); ctx.lineTo(px + Math.cos(aa + 0.6) * s * 0.11, py + Math.sin(aa + 0.6) * s * 0.07); } ctx.fill(); }
  if (g >= 2 && v[3] < 0) { ctx.fillStyle = "#f2d23a"; for (const [lx, ly] of tips.slice(0, 2)) { ctx.beginPath(); ctx.arc(lx, ly - s * 0.12, s * 0.07, 0, TAU); ctx.fill(); } }
  if (v[3] >= 0) {
    const k = 0.35 + v[3] * 0.65, rx = s * 0.55 * k, ry = s * 0.42 * k, mx = x + s * 0.35, my = y - ry * 0.6;
    ctx.fillStyle = "rgba(0,0,0,0.2)"; ctx.beginPath(); ctx.ellipse(mx, y + s * 0.05, rx, ry * 0.35, 0, 0, TAU); ctx.fill();
    ctx.fillStyle = "#3f8a2c"; ctx.strokeStyle = "#1f4a16"; ctx.lineWidth = Math.max(1, s * 0.04); ctx.beginPath(); ctx.ellipse(mx, my, rx, ry, 0, 0, TAU); ctx.fill(); ctx.stroke();
    ctx.strokeStyle = "#1d4d1a"; ctx.lineWidth = Math.max(1, s * 0.05 * k);
    for (let j = -2; j <= 2; j++) { ctx.beginPath(); ctx.moveTo(mx + j * rx * 0.33, my - ry * 0.95); for (let t = -0.9; t <= 0.9; t += 0.3) ctx.lineTo(mx + j * rx * 0.33 * Math.cos(t) * 1.05 + Math.sin(t * 6) * s * 0.02, my + t * ry); ctx.stroke(); }
    ctx.fillStyle = "rgba(255,255,255,0.25)"; ctx.beginPath(); ctx.ellipse(mx - rx * 0.35, my - ry * 0.4, rx * 0.25, ry * 0.15, -0.4, 0, TAU); ctx.fill();
  }
  ctx.restore();
  if (v[3] >= 0 && v[6] && v[5]) worldLabel(v[5] === 1 ? "딱딱" : v[5] === 2 ? "통통!" : "퍽퍽", x + s * 0.35, y - s * 1.3, s * 0.9, v[5] === 2 ? "#fff2a8" : "#e8e8e8", true);
}

function drawSsangryuk(x, y, sc, now, g) {   // 833장 쌍륙판: 칸 새긴 널빤지, 흰 말(나)·검은 말(상대), 주사위 둘
  const L = g[6], s = sc * 1.4, w = s * 4.2, h = s * 1.1, bx = x - w / 2, by = y + s * 0.45;
  ctx.save();
  ctx.fillStyle = "rgba(0,0,0,0.25)"; ctx.fillRect(bx + s * 0.08, by + s * 0.1, w, h);
  ctx.fillStyle = "#b8864e"; ctx.strokeStyle = "#5a3d22"; ctx.lineWidth = Math.max(1, s * 0.05); ctx.fillRect(bx, by, w, h); ctx.strokeRect(bx, by, w, h);
  const cw = w / (L + 1);
  ctx.strokeStyle = "rgba(70,44,20,0.55)"; ctx.lineWidth = Math.max(1, s * 0.025);
  for (let k = 1; k <= L; k++) { ctx.beginPath(); ctx.moveTo(bx + cw * k, by + h * 0.15); ctx.lineTo(bx + cw * k, by + h * 0.85); ctx.stroke(); }
  const cx = (k) => bx + cw * (k + 0.5);
  const stack = {};
  const piece = (k, top, col) => { const key = (top ? "a" : "b") + k; const n = stack[key] = (stack[key] || 0) + 1; const px = cx(k), py = by + (top ? h * 0.3 : h * 0.7) - (n - 1) * s * 0.12; ctx.fillStyle = col; ctx.strokeStyle = "#2a1a0a"; ctx.beginPath(); ctx.ellipse(px, py, cw * 0.44, s * 0.16, 0, 0, TAU); ctx.fill(); ctx.stroke(); };
  g[1].forEach((k) => piece(Math.min(L, k), true, k >= L ? "#fff8c0" : "#f4efe2"));
  g[2][0].forEach((k, i) => piece(Math.max(0, Math.min(L, k)), false, g[2][1][i] ? "#555" : "#2a2a30"));
  if (g[3]) {
    g[3].forEach((d, i) => { const dx = x + s * (2.5 + i * 0.62), dy = by + h * 0.5 + Math.sin(now / 200 + i) * s * 0.03, r = s * 0.24; ctx.fillStyle = "#f6f0e0"; ctx.strokeStyle = "#5a4a30"; ctx.beginPath(); ctx.rect(dx - r, dy - r, r * 2, r * 2); ctx.fill(); ctx.stroke(); ctx.fillStyle = d === 1 || d === 4 ? "#c0302a" : "#222"; const pts = { 1: [[0, 0]], 2: [[-1, -1], [1, 1]], 3: [[-1, -1], [0, 0], [1, 1]], 4: [[-1, -1], [1, -1], [-1, 1], [1, 1]], 5: [[-1, -1], [1, -1], [0, 0], [-1, 1], [1, 1]], 6: [[-1, -1], [1, -1], [-1, 0], [1, 0], [-1, 1], [1, 1]] }[d] || []; pts.forEach(([u, v]) => { ctx.beginPath(); ctx.arc(dx + u * r * 0.5, dy + v * r * 0.5, r * 0.16, 0, TAU); ctx.fill(); }); });
  }
  ctx.restore();
  worldLabel(g[4] ? "내 차례" : `${g[0]} 차례`, x - s * 2.6, by + h * 0.5, sc * 0.9, g[4] ? "#fff2a8" : "#e8e0d0", true);
  if (g[7]) worldLabel(g[7], x, by + h + s * 0.35, sc * 0.8, "#fff", false);
}

function drawPari(x, y, sc, now, f) {   // 832장 파리: 머리 둘레를 윙윙 맴도는 작은 파리들, 탁! 치면 납작
  const n = Math.min(14, f[0]);
  ctx.save();
  for (let i = 0; i < n; i++) {
    const ph = now / (380 + i * 37) + i * 2.4, r = sc * (0.55 + (i % 4) * 0.2);
    const fx = x + Math.cos(ph) * r + Math.sin(now / 90 + i) * sc * 0.05, fy = y - sc * (1.55 + (i % 3) * 0.2) + Math.sin(ph * 1.7) * r * 0.45;
    ctx.fillStyle = "rgba(220,230,240,0.55)"; const wv = Math.abs(Math.sin(now / 18 + i)) * sc * 0.08;
    ctx.beginPath(); ctx.ellipse(fx - sc * 0.04, fy - sc * 0.03, sc * 0.085, wv * 1.5 + sc * 0.025, -0.5, 0, TAU); ctx.ellipse(fx + sc * 0.04, fy - sc * 0.03, sc * 0.085, wv * 1.5 + sc * 0.025, 0.5, 0, TAU); ctx.fill();
    ctx.fillStyle = "#1c1c22"; ctx.beginPath(); ctx.ellipse(fx, fy, sc * 0.09, sc * 0.065, 0, 0, TAU); ctx.fill();
  }
  if (f[1] && Math.floor(now / 700) % 3 === 0) worldLabel("윙윙", x + sc * 1.0, y - sc * 2.4, sc * 0.95, "#f4f4ff", true);
  if (f[3] < 0.8) {
    const k = f[3] / 0.8;
    ctx.globalAlpha = 1 - k;
    ctx.strokeStyle = "#7a5228"; ctx.lineWidth = sc * 0.08; ctx.beginPath(); ctx.moveTo(x + sc * 0.3, y - sc * 1.0); ctx.lineTo(x + sc * 0.75, y - sc * 1.9); ctx.stroke();
    ctx.fillStyle = "#c8a860"; ctx.beginPath(); ctx.ellipse(x + sc * 0.8, y - sc * 2.05, sc * 0.22, sc * 0.17, -0.4, 0, TAU); ctx.fill();
    worldLabel(f[4] ? `탁! ${f[4]}` : "탁!", x + sc * 1.2, y - sc * (2.4 + k * 0.4), sc * 1.1, f[4] ? "#fff6d8" : "#d8d8d8", true);
  }
  ctx.restore();
}

function drawGyeongmae(x, y, sc, now, g) {   // 831장 경매: 말뚝에 건 널빤지(물건·값), 끝이 다가오면 방망이 땅땅
  const s = sc * 1.8;
  ctx.save();
  ctx.fillStyle = "rgba(0,0,0,0.18)"; ctx.beginPath(); ctx.ellipse(x + s * 1.9, y + s * 0.05, s * 0.5, s * 0.14, 0, 0, TAU); ctx.fill();
  ctx.fillStyle = "#6b4a2b"; ctx.fillRect(x + s * 1.83, y - s * 1.9, s * 0.13, s * 1.95);
  ctx.fillStyle = "#c9a26a"; ctx.strokeStyle = "#5a3d22"; ctx.lineWidth = Math.max(1, s * 0.05);
  ctx.beginPath(); ctx.rect(x + s * 1.0, y - s * 2.75, s * 1.8, s * 0.9); ctx.fill(); ctx.stroke();
  ctx.strokeStyle = "rgba(90,61,34,0.35)"; ctx.beginPath(); ctx.moveTo(x + s * 1.05, y - s * 2.3); ctx.lineTo(x + s * 2.75, y - s * 2.3); ctx.stroke();
  ctx.restore();
  worldLabel(g[0], x + s * 1.9, y - s * 2.42, s * 0.9, "#3a2412", true);
  worldLabel(`조가비 ${g[1]}`, x + s * 1.9, y - s * 2.0, s * 0.85, "#3a2412", true);
  if (g[2]) worldLabel(`${g[2]}${g[5] ? " (나)" : ""}`, x + s * 1.9, y - s * 3.0, s * 0.8, g[5] ? "#fff2a8" : "#ffe7c8", false);
  const left = g[3];
  if (left <= 8) {
    const k = (now / 260) % 1, up = k < 0.5;
    ctx.save(); ctx.translate(x + s * 0.7, y - s * 1.2); ctx.rotate(up ? -0.9 : 0.1);
    ctx.fillStyle = "#7a5230"; ctx.fillRect(0, -s * 0.04, s * 0.7, s * 0.08);
    ctx.fillStyle = "#9a6a3c"; ctx.fillRect(s * 0.6, -s * 0.16, s * 0.24, s * 0.32);
    ctx.restore();
    if (!up) worldLabel("땅!", x + s * 1.2, y - s * 1.8, s, "#fff6d8", true);
  } else worldLabel(`${left}초`, x + s * 1.9, y - s * 1.6, s * 0.7, "#fff", false);
}

function drawJdlNest(x, y, sc, now, left) {   // 827장 종달새 둥지: 보리 그루터기 사이 오목한 둥지, 얼룩 알 셋, 두었으면 말뚝
  const c = ctx;
  c.save();
  inked(c, "#a88a4a", Math.max(1, sc * 0.03), (p) => p.ellipse(x, y, sc * 0.4, sc * 0.2, 0, 0, TAU));
  c.fillStyle = "#6a5228"; c.beginPath(); c.ellipse(x, y - sc * 0.02, sc * 0.27, sc * 0.12, 0, 0, TAU); c.fill();
  for (const [ex, ey] of [[-0.1, -0.03], [0.08, -0.05], [0, 0.03]]) { inked(c, "#e8dcc0", Math.max(0.8, sc * 0.02), (p) => p.ellipse(x + ex * sc, y + ey * sc - sc * 0.04, sc * 0.075, sc * 0.06, 0, 0, TAU)); c.fillStyle = "#7a6a52"; c.beginPath(); c.arc(x + ex * sc + sc * 0.02, y + ey * sc - sc * 0.05, sc * 0.015, 0, TAU); c.fill(); }
  if (left) { c.strokeStyle = "#7a5a30"; c.lineWidth = Math.max(1.5, sc * 0.06); c.beginPath(); c.moveTo(x + sc * 0.5, y + sc * 0.05); c.lineTo(x + sc * 0.5, y - sc * 0.7); c.stroke(); c.fillStyle = "#c33"; c.fillRect(x + sc * 0.5, y - sc * 0.7, sc * 0.18, sc * 0.1); }
  c.restore();
}
function drawSkylark(x, y, sc, now) {   // 827장 종달새: 하늘 높이 제자리 날갯짓하며 지저귀는 작은 갈색 새
  const c = ctx, t = now / 1000, bx = x + Math.sin(t * 0.7) * sc * 1.2, by = y - sc * 5.2 + Math.sin(t * 1.3) * sc * 0.4, fl = Math.sin(t * 18) * sc * 0.25;
  c.save();
  inked(c, "#8a6a42", Math.max(1, sc * 0.03), (p) => { p.moveTo(bx - sc * 0.05, by); p.lineTo(bx - sc * 0.45, by - fl); p.lineTo(bx - sc * 0.1, by + sc * 0.08); p.closePath(); });
  inked(c, "#8a6a42", Math.max(1, sc * 0.03), (p) => { p.moveTo(bx + sc * 0.05, by); p.lineTo(bx + sc * 0.45, by - fl); p.lineTo(bx + sc * 0.1, by + sc * 0.08); p.closePath(); });
  inked(c, "#a5845a", Math.max(1, sc * 0.03), (p) => p.ellipse(bx, by + sc * 0.04, sc * 0.1, sc * 0.16, 0, 0, TAU));
  c.fillStyle = "#6a4e2e"; c.beginPath(); c.moveTo(bx - sc * 0.05, by - sc * 0.1); c.lineTo(bx, by - sc * 0.22); c.lineTo(bx + sc * 0.05, by - sc * 0.1); c.fill();
  c.font = `bold ${Math.round(sc * 0.5)}px serif`; c.textAlign = "center"; c.fillStyle = "#4a3a22";
  for (let k = 0; k < 3; k++) { const ph = (t / 1.4 + k / 3) % 1; c.globalAlpha = Math.sin(ph * Math.PI); c.fillText(k % 2 ? "♫" : "♪", bx + (k - 1) * sc * 0.5, by - sc * 0.3 - ph * sc * 0.9); }
  c.restore();
}
function drawSquirrel(x, y, sc, now, pet) {   // 825장 청설모: 회갈색 몸, 귀 끝 털, 몸보다 큰 복슬 꼬리, 갉작갉작
  const c = ctx, t = now / 1000, nib = Math.sin(t * 9) * sc * 0.02 * (Math.sin(t * 0.8) > 0 ? 1 : 0), tw = Math.sin(t * 2.2) * 0.12;
  c.save(); c.translate(x, y);
  if (!pet) { c.rotate(-1.35); }
  inked(c, "#5a5048", Math.max(1, sc * 0.03), (p) => { p.moveTo(-sc * 0.12, sc * 0.18); p.bezierCurveTo(-sc * 0.75, sc * 0.1 + tw * sc, -sc * 0.7, -sc * 0.75, -sc * 0.25, -sc * 0.6); p.bezierCurveTo(-sc * 0.5, -sc * 0.35, -sc * 0.35, -sc * 0.05, -sc * 0.05, sc * 0.08); p.closePath(); });
  c.strokeStyle = "rgba(160,150,140,0.6)"; c.lineWidth = Math.max(0.6, sc * 0.02); for (let i = 0; i < 4; i++) { c.beginPath(); c.moveTo(-sc * (0.25 + i * 0.1), -sc * (0.1 + i * 0.12)); c.lineTo(-sc * (0.4 + i * 0.1), -sc * (0.2 + i * 0.12)); c.stroke(); }
  inked(c, "#6a5c50", Math.max(1, sc * 0.03), (p) => p.ellipse(0, 0, sc * 0.16, sc * 0.22, 0.2, 0, TAU));
  inked(c, "#e8e0d0", Math.max(0.6, sc * 0.015), (p) => p.ellipse(sc * 0.05, sc * 0.04, sc * 0.07, sc * 0.13, 0.2, 0, TAU));
  inked(c, "#6a5c50", Math.max(1, sc * 0.03), (p) => p.ellipse(sc * 0.1, -sc * 0.24 + nib, sc * 0.11, sc * 0.1, 0, 0, TAU));
  c.fillStyle = "#4a4038"; for (const ex of [0.04, 0.15]) { c.beginPath(); c.moveTo(sc * ex, -sc * 0.3 + nib); c.lineTo(sc * (ex + 0.02), -sc * 0.46 + nib); c.lineTo(sc * (ex + 0.06), -sc * 0.31 + nib); c.fill(); }
  c.fillStyle = "#111"; c.beginPath(); c.arc(sc * 0.14, -sc * 0.26 + nib, Math.max(0.8, sc * 0.022), 0, TAU); c.fill();
  c.fillStyle = "#c9a066"; c.beginPath(); c.arc(sc * 0.19, -sc * 0.14 + nib, sc * 0.045, 0, TAU); c.fill();
  c.restore();
}
function drawEgret(x, y, sc, now, fly, ph) {   // 822장 백로: 긴 다리로 서서 S자 목을 뻗어 쪼기, 날 땐 큰 흰 날개를 천천히 퍼덕
  const c = ctx, t = now / 1000 + ph, u = sc * 1.25;
  c.save(); c.lineCap = "round"; c.lineJoin = "round";
  if (fly) {
    const fy = y - u * 2.2, fl = Math.sin(t * 6) * u * 0.55;
    c.fillStyle = "rgba(0,0,0,0.12)"; c.beginPath(); c.ellipse(x, y, u * 0.6, u * 0.15, 0, 0, TAU); c.fill();
    inked(c, "#fbfbf6", Math.max(1, sc * 0.03), (p) => { p.moveTo(x - u * 0.1, fy); p.quadraticCurveTo(x - u * 0.6, fy - fl - u * 0.2, x - u * 1.1, fy - fl); p.quadraticCurveTo(x - u * 0.5, fy + u * 0.1, x, fy + u * 0.08); p.quadraticCurveTo(x + u * 0.5, fy + u * 0.1, x + u * 1.1, fy - fl); p.quadraticCurveTo(x + u * 0.6, fy - fl - u * 0.2, x + u * 0.1, fy); p.closePath(); });
    inked(c, "#ffffff", Math.max(1, sc * 0.03), (p) => p.ellipse(x, fy + u * 0.05, u * 0.32, u * 0.12, 0, 0, TAU));
    c.strokeStyle = "#e8b820"; c.lineWidth = Math.max(1, sc * 0.05); c.beginPath(); c.moveTo(x - u * 0.3, fy); c.lineTo(x - u * 0.62, fy - u * 0.02); c.stroke();
    c.strokeStyle = "#222"; c.lineWidth = Math.max(1, sc * 0.03); c.beginPath(); c.moveTo(x + u * 0.3, fy + u * 0.06); c.lineTo(x + u * 0.75, fy + u * 0.1); c.stroke();
    c.restore(); return;
  }
  const peck = Math.max(0, Math.sin(t * 0.7)) ** 8, lift = Math.sin(t * 0.35) > 0.6;
  c.fillStyle = "rgba(0,0,0,0.13)"; c.beginPath(); c.ellipse(x, y, u * 0.35, u * 0.1, 0, 0, TAU); c.fill();
  c.strokeStyle = "#2a2a2a"; c.lineWidth = Math.max(1, sc * 0.035);
  c.beginPath(); c.moveTo(x - u * 0.05, y - u * 0.75); c.lineTo(x - u * 0.08, y); c.moveTo(x + u * 0.05, y - u * 0.75); if (lift) { c.lineTo(x + u * 0.12, y - u * 0.4); c.lineTo(x + u * 0.04, y - u * 0.32); } else c.lineTo(x + u * 0.1, y); c.stroke();
  inked(c, "#fbfbf6", Math.max(1, sc * 0.03), (p) => { p.moveTo(x - u * 0.35, y - u * 0.95); p.quadraticCurveTo(x, y - u * 1.25, x + u * 0.25, y - u * 1.05); p.quadraticCurveTo(x + u * 0.55, y - u * 0.7, x + u * 0.7, y - u * 0.62); p.quadraticCurveTo(x + u * 0.2, y - u * 0.62, x - u * 0.35, y - u * 0.95); });
  const hx = x - u * 0.35 - peck * u * 0.25, hy = y - u * 1.75 + peck * u * 1.2;
  c.strokeStyle = "#fbfbf6"; c.lineWidth = Math.max(2, sc * 0.1); c.beginPath(); c.moveTo(x - u * 0.3, y - u * 1.0); c.bezierCurveTo(x - u * 0.05, y - u * 1.3, x - u * 0.55, y - u * 1.45, hx, hy + u * 0.08); c.stroke();
  c.strokeStyle = "rgba(60,60,60,0.5)"; c.lineWidth = Math.max(0.7, sc * 0.015); c.stroke();
  inked(c, "#ffffff", Math.max(1, sc * 0.025), (p) => p.ellipse(hx, hy, u * 0.11, u * 0.08, 0, 0, TAU));
  c.strokeStyle = "#e8b820"; c.lineWidth = Math.max(1.2, sc * 0.045); c.beginPath(); c.moveTo(hx - u * 0.08, hy); c.lineTo(hx - u * 0.42, hy + u * 0.04 + peck * u * 0.12); c.stroke();
  c.fillStyle = "#222"; c.beginPath(); c.arc(hx - u * 0.02, hy - u * 0.02, Math.max(0.8, u * 0.022), 0, TAU); c.fill();
  if (peck > 0.6) { c.strokeStyle = "rgba(255,255,255,0.7)"; c.lineWidth = 1; c.beginPath(); c.ellipse(hx - u * 0.42, y - u * 0.02, u * 0.22, u * 0.06, 0, 0, TAU); c.stroke(); }
  c.restore();
}
function drawSusemi(x, y, sc, now, g, n, autumn) {   // 821장 수세미: 집 벽을 타고 오르는 덩굴, 넓은 잎, 노란 꽃, 대롱대롱 길쭉한 열매
  const c = ctx, t = now / 1000, FL = (S.balance || {})["sse.flower"] ?? 4, H = sc * Math.min(3.4, 0.35 + g * 0.55), sw = Math.sin(t * 0.8) * sc * 0.04;
  c.save(); c.lineCap = "round";
  c.strokeStyle = autumn ? "#8a7a3a" : "#4f7d2c"; c.lineWidth = Math.max(1.5, sc * 0.07);
  c.beginPath(); c.moveTo(x, y); for (let k = 1; k <= 12; k++) { const f = k / 12; c.lineTo(x + Math.sin(f * 9) * sc * 0.25 + sw * f, y - H * f); } c.stroke();
  if (g >= 2) { c.lineWidth = Math.max(1, sc * 0.04); c.beginPath(); c.moveTo(x, y - H * 0.5); c.quadraticCurveTo(x - sc * 0.6, y - H * 0.7, x - sc * 0.9 + sw, y - H * 0.95); c.stroke(); }
  const leaves = Math.min(10, 1 + g * 2);
  for (let i = 0; i < leaves; i++) { const f = (i + 0.5) / leaves, lx = x + Math.sin(f * 9) * sc * 0.25 + (i % 2 ? 1 : -1) * sc * 0.28 + sw * f, ly = y - H * f;
    inked(c, autumn ? (i % 3 ? "#b0a04a" : "#9a8a3a") : (i % 2 ? "#5f9a34" : "#4e8a2c"), Math.max(1, sc * 0.03), (p) => { p.moveTo(lx, ly + sc * 0.22); p.bezierCurveTo(lx - sc * 0.32, ly, lx - sc * 0.2, ly - sc * 0.3, lx, ly - sc * 0.22); p.bezierCurveTo(lx + sc * 0.2, ly - sc * 0.3, lx + sc * 0.32, ly, lx, ly + sc * 0.22); }); }
  if (g >= FL && !autumn) for (let i = 0; i < 4; i++) { const f = 0.35 + i * 0.17, fx = x + Math.sin(f * 9 + 1.3) * sc * 0.42 + (i % 2 ? sc * 0.3 : -sc * 0.3), fy = y - H * f;
    c.fillStyle = "#f5c925"; for (let k = 0; k < 5; k++) { const a = k * 1.2566 + t * 0.2; c.beginPath(); c.ellipse(fx + Math.cos(a) * sc * 0.09, fy + Math.sin(a) * sc * 0.09, sc * 0.08, sc * 0.05, a, 0, TAU); c.fill(); }
    c.fillStyle = "#d08a10"; c.beginPath(); c.arc(fx, fy, sc * 0.035, 0, TAU); c.fill(); }
  for (let i = 0; i < n; i++) { const f = 0.3 + i * 0.12, gx = x + (i % 2 ? sc * 0.75 : -sc * 0.65), gy = y - H * f, bob = Math.sin(t * 1.1 + i) * sc * 0.03;
    c.strokeStyle = "#4f7d2c"; c.lineWidth = Math.max(1, sc * 0.025); c.beginPath(); c.moveTo(gx, gy); c.lineTo(gx + bob, gy + sc * 0.12); c.stroke();
    inked(c, autumn ? "#d2b064" : "#9ccf55", Math.max(1, sc * 0.04), (p) => p.ellipse(gx + bob, gy + sc * 0.62, sc * 0.15, sc * 0.5, bob * 0.5, 0, TAU));
    c.strokeStyle = autumn ? "rgba(120,90,40,0.6)" : "rgba(40,80,20,0.45)"; c.beginPath(); c.moveTo(gx + bob, gy + sc * 0.2); c.lineTo(gx + bob, gy + sc * 0.9); c.stroke(); }
  c.restore();
}
function drawGayageum(x, y, sc, now) {   // 820장 가야금: 무릎 앞에 비스듬히 누운 울림통, 열두 줄, 떨리는 줄과 피어오르는 가락
  const g = ctx, t = now / 1000, L = sc * 1.5, bx = x + sc * 0.1, by = y - sc * 0.35;
  g.save(); g.translate(bx, by); g.rotate(-0.22); g.scale(1.9, 1.9);
  inked(g, "#9a6a3c", Math.max(1, sc * 0.04), (c) => { c.moveTo(-L * 0.55, -sc * 0.16); c.quadraticCurveTo(0, -sc * 0.24, L * 0.55, -sc * 0.14); c.lineTo(L * 0.55, sc * 0.14); c.quadraticCurveTo(0, sc * 0.2, -L * 0.55, sc * 0.16); c.closePath(); });
  g.fillStyle = "#6e4624"; g.fillRect(L * 0.47, -sc * 0.15, sc * 0.1, sc * 0.3);
  for (let i = 0; i < 12; i++) { const yy = -sc * 0.13 + i * sc * 0.024, w = Math.sin(t * 30 + i * 1.7) * sc * 0.012 * (i % 3 ? 1 : 2);
    g.strokeStyle = "rgba(250,240,210,0.85)"; g.lineWidth = Math.max(0.5, sc * 0.008); g.beginPath(); g.moveTo(-L * 0.5, yy); g.quadraticCurveTo(0, yy + w, L * 0.47, yy); g.stroke();
    const ax = -L * 0.1 + ((i * 37) % 11) * sc * 0.05; g.fillStyle = "#e8d7b0"; g.beginPath(); g.moveTo(ax - sc * 0.03, yy + sc * 0.012); g.lineTo(ax, yy - sc * 0.02); g.lineTo(ax + sc * 0.03, yy + sc * 0.012); g.fill(); }
  g.restore();
  g.save(); g.font = `bold ${Math.round(sc * 0.95)}px serif`; g.textAlign = "center"; g.fillStyle = "#3a2a14"; g.strokeStyle = "rgba(255,250,235,0.9)"; g.lineWidth = Math.max(1, sc * 0.08);
  for (let k = 0; k < 4; k++) { const ph = (t / 2.2 + k / 4) % 1; g.globalAlpha = Math.sin(ph * Math.PI); const nx = x + Math.sin(k * 1.9 + t) * sc * 1.4, ny = y - sc * 2.2 - ph * sc * 2.6; g.strokeText(k % 2 ? "♫" : "♪", nx, ny); g.fillText(k % 2 ? "♫" : "♪", nx, ny); }
  g.restore();
}
function drawMaesil(x, y, sc, now, full) {   // 815장 매실: 매화나무 가지마다 매달린 푸른 열매 (딴 해엔 몇 알만)
  const g = ctx, t = now / 1000, n = full ? 18 : 5;
  g.save();
  for (let i = 0; i < n; i++) { const a = i * 2.39996, r = sc * (0.6 + (i % 5) * 0.32), px = x + Math.cos(a) * r * 1.2, py = y - sc * 3.0 + Math.sin(a) * r * 0.55 + Math.sin(t * 1.5 + i) * sc * 0.03;
    g.strokeStyle = "#5a3a1a"; g.lineWidth = Math.max(1, sc * 0.025); g.beginPath(); g.moveTo(px, py - sc * 0.12); g.lineTo(px + sc * 0.02, py - sc * 0.2); g.stroke();
    inked(g, i % 3 ? "#7fae3a" : "#9cc24a", Math.max(1, sc * 0.03), (c) => c.arc(px, py, sc * 0.11, 0, TAU));
    g.fillStyle = "rgba(255,255,230,0.6)"; g.beginPath(); g.arc(px - sc * 0.035, py - sc * 0.035, sc * 0.03, 0, TAU); g.fill(); }
  g.restore();
}
function drawSongi(x, y, sc, now) {   // 814장 송이: 소나무 밑동 솔가리 사이로 고개 내민 갈색 갓 셋, 하얀 대
  x += sc * 1.1; y += sc * 0.2; sc *= 1.6;   // 밑동 곁 (줄기·가지에 가리지 않게)
  const g = ctx, t = now / 1000;
  g.save();
  g.fillStyle = "#a8743a"; for (let i = 0; i < 14; i++) { const a = i * 2.4, r = sc * (0.3 + (i % 4) * 0.12); g.save(); g.translate(x + Math.cos(a) * r, y + sc * 0.35 + Math.sin(a) * r * 0.35); g.rotate(a); g.fillRect(-sc * 0.14, -sc * 0.012, sc * 0.28, sc * 0.024); g.restore(); }   // 솔가리
  for (const [dx, h, s] of [[-0.28, 0.5, 0.9], [0.05, 0.75, 1.1], [0.32, 0.4, 0.8]]) {
    const bx = x + dx * sc, by = y + sc * 0.38, top = by - h * sc;
    inked(g, "#f2e8d6", Math.max(1, sc * 0.03), (c) => { c.moveTo(bx - sc * 0.07 * s, by); c.lineTo(bx - sc * 0.06 * s, top); c.lineTo(bx + sc * 0.06 * s, top); c.lineTo(bx + sc * 0.07 * s, by); c.closePath(); });   // 대
    inked(g, "#7a4a24", Math.max(1, sc * 0.03), (c) => { c.ellipse(bx, top, sc * 0.13 * s, sc * 0.1 * s, 0, Math.PI, 0); c.closePath(); });   // 갓
  }
  const tw = 0.5 + 0.5 * Math.sin(t * 3); g.fillStyle = `rgba(255,240,190,${0.35 + 0.4 * tw})`; g.beginPath(); g.arc(x + sc * 0.45, y - sc * 0.5, sc * (0.05 + 0.04 * tw), 0, TAU); g.fill();   // 솔향 반짝
  g.restore();
}
function drawJine(x, y, sc, now) {   // 812장 지네: 들춘 돌 곁에서 꿈틀대는 붉은 마디 몸, 노란 다리가 물결치듯
  const g = ctx, t = now / 1000, n = 14, seg = sc * 0.13;
  g.save();
  g.fillStyle = "rgba(60,45,30,0.25)"; g.beginPath(); g.ellipse(x, y + sc * 0.05, sc * 1.0, sc * 0.18, 0, 0, TAU); g.fill();
  const pts = []; for (let i = 0; i < n; i++) { const f = i / (n - 1); pts.push([x - sc * 0.9 + f * sc * 1.8, y - sc * 0.05 + Math.sin(t * 6 - i * 0.7) * sc * 0.12]); }
  g.strokeStyle = "#e8b030"; g.lineWidth = Math.max(1, sc * 0.03);
  for (let i = 1; i < n - 1; i++) { const [px, py] = pts[i], w = Math.sin(t * 14 + i * 1.3) * sc * 0.05; g.beginPath(); g.moveTo(px, py); g.lineTo(px - sc * 0.06 + w, py - sc * 0.16); g.moveTo(px, py); g.lineTo(px - sc * 0.06 - w, py + sc * 0.16); g.stroke(); }   // 다리
  for (let i = 0; i < n; i++) { const [px, py] = pts[i]; g.fillStyle = i === n - 1 ? "#2a1a10" : (i % 2 ? "#a8281c" : "#c23a24"); g.strokeStyle = "#3a1408"; g.lineWidth = Math.max(1, sc * 0.025); g.beginPath(); g.ellipse(px, py, seg * (i === n - 1 ? 1.1 : 0.8), seg * 0.75, 0, 0, TAU); g.fill(); g.stroke(); }   // 마디
  const [hx, hy] = pts[n - 1]; g.strokeStyle = "#e8b030"; g.lineWidth = Math.max(1, sc * 0.03); g.beginPath(); g.moveTo(hx + seg * 0.8, hy - seg * 0.3); g.quadraticCurveTo(hx + seg * 2.2, hy - seg * 1.5, hx + seg * 2.6, hy - seg * 0.6); g.moveTo(hx + seg * 0.8, hy + seg * 0.3); g.quadraticCurveTo(hx + seg * 2.2, hy + seg * 1.3, hx + seg * 2.6, hy + seg * 0.7); g.stroke();   // 더듬이
  g.restore();
}
function drawEochi(x, y, sc, now) {   // 809장 어치: 나뭇가지에 앉은 갈색 몸, 파란 줄무늬 날개깃, 검은 콧수염, 고개 갸웃
  const g = ctx, t = now / 1000, by = y - sc * 3.4; sc *= 1.9; const tilt = Math.sin(t * 1.7) * 0.25, hop = Math.abs(Math.sin(t * 3)) < 0.15 ? -sc * 0.08 : 0;
  g.save(); g.strokeStyle = "#5b4128"; g.lineWidth = Math.max(1.5, sc * 0.12); g.lineCap = "round";
  g.beginPath(); g.moveTo(x - sc * 0.9, by + sc * 0.28); g.quadraticCurveTo(x, by + sc * 0.18, x + sc * 0.8, by + sc * 0.36); g.stroke();   // 가지
  g.translate(x, by + hop);
  g.fillStyle = "#3b2f2a"; g.beginPath(); g.moveTo(-sc * 0.25, sc * 0.05); g.lineTo(-sc * 0.62, sc * 0.2); g.lineTo(-sc * 0.55, -sc * 0.02); g.closePath(); g.fill();   // 꽁지
  inked(g, "#b8957a", Math.max(1, sc * 0.04), (c) => c.ellipse(0, 0, sc * 0.3, sc * 0.2, -0.15, 0, TAU));   // 몸
  g.fillStyle = "#f2ece2"; g.beginPath(); g.ellipse(-sc * 0.18, sc * 0.02, sc * 0.08, sc * 0.06, 0, 0, TAU); g.fill();   // 흰 허리
  for (let i = 0; i < 5; i++) { g.fillStyle = i % 2 ? "#1d1d2a" : "#4a90e8"; g.fillRect(-sc * 0.12 + i * sc * 0.06, -sc * 0.1, sc * 0.06, sc * 0.14); }   // 파란 줄무늬 날개깃
  g.translate(sc * 0.26, -sc * 0.14); g.rotate(tilt);
  inked(g, "#c4a286", Math.max(1, sc * 0.04), (c) => c.arc(0, 0, sc * 0.14, 0, TAU));   // 머리
  g.fillStyle = "#e8e0d4"; g.beginPath(); g.arc(0, -sc * 0.05, sc * 0.08, Math.PI, 0); g.fill();   // 얼룩 정수리
  g.strokeStyle = "#111"; g.lineWidth = Math.max(1, sc * 0.035); g.beginPath(); g.moveTo(sc * 0.02, sc * 0.04); g.lineTo(sc * 0.12, sc * 0.1); g.stroke();   // 검은 콧수염
  g.fillStyle = "#111"; g.beginPath(); g.arc(sc * 0.05, -sc * 0.02, sc * 0.025, 0, TAU); g.fill();
  g.fillStyle = "#333"; g.beginPath(); g.moveTo(sc * 0.12, -sc * 0.02); g.lineTo(sc * 0.24, sc * 0.01); g.lineTo(sc * 0.12, sc * 0.03); g.closePath(); g.fill();   // 부리
  g.restore();
  if ((t % 1.4) < 0.7) { g.fillStyle = "#fff8"; g.font = `bold ${Math.max(10, sc * 0.32) | 0}px sans-serif`; g.fillText("깍!", x + sc * 0.55, by - sc * 0.4); }
}
function drawBall(b, toX, toY, sc, now) {   // 475장 가죽 공: 꿰맨 솔기, 구르면 솔기가 돈다, 그림자
  const x = toX(b[1]), y = toY(b[2]), r = sc * 0.46, lw = Math.max(1, sc * 0.035);
  const prev = _ballSpin.get(b[0]) || [b[1], b[2], 0]; const rot = prev[2] + (Math.hypot(b[1] - prev[0], b[2] - prev[1]) / 0.32) * Math.sign((b[1] - prev[0]) || 1); _ballSpin.set(b[0], [b[1], b[2], rot]);
  ctx.save(); ctx.fillStyle = "rgba(40,30,20,0.22)"; ctx.beginPath(); ctx.ellipse(x, y + r * 0.15, r * 1.05, r * 0.35, 0, 0, TAU); ctx.fill();
  const cy = y - r * 0.9 - (b[3] ? Math.abs(Math.sin(now / 120)) * r * 0.25 : 0);
  ctx.translate(x, cy); ctx.rotate(rot);
  ctx.fillStyle = "#a0623a"; ctx.strokeStyle = "#3b2414"; ctx.lineWidth = lw * 1.3; ctx.beginPath(); ctx.arc(0, 0, r, 0, TAU); ctx.fill(); ctx.stroke();
  ctx.strokeStyle = "#5a3418"; ctx.lineWidth = lw; ctx.beginPath(); ctx.moveTo(-r * 0.95, -r * 0.1); ctx.quadraticCurveTo(0, r * 0.35, r * 0.95, -r * 0.1); ctx.moveTo(-r * 0.05, -r); ctx.quadraticCurveTo(r * 0.4, 0, -r * 0.05, r); ctx.stroke();
  ctx.strokeStyle = "#f0d9b5"; ctx.lineWidth = lw * 0.7; for (let i = -3; i <= 3; i++) { const sx = i * r * 0.24, sy = -r * 0.1 + r * 0.24 * (1 - (i / 3.9) ** 2); ctx.beginPath(); ctx.moveTo(sx, sy - r * 0.08); ctx.lineTo(sx, sy + r * 0.08); ctx.stroke(); }
  ctx.rotate(-rot); ctx.fillStyle = "rgba(255,255,255,0.35)"; ctx.beginPath(); ctx.ellipse(-r * 0.35, -r * 0.4, r * 0.28, r * 0.16, -0.5, 0, TAU); ctx.fill();
  ctx.restore();
}
function drawNagne(ng, toX, toY, sc, now) {   // 473장 나그네: 삿갓, 잿빛 도포, 지팡이, 막대 끝 봇짐. 묵을 땐 봇짐 풀고 앉아 있다
  const x = toX(ng[0]), y = toY(ng[1]), u = sc * 0.95, lw = Math.max(1, sc * 0.04), walk = ng[2] === "come" || ng[2] === "follow" || ng[2] === "leave", sw = walk ? Math.sin(now / 160) : 0, sit = ng[2] === "stay";
  ctx.save(); ctx.lineJoin = "round"; ctx.lineCap = "round";
  ctx.fillStyle = "rgba(40,30,20,0.18)"; ctx.beginPath(); ctx.ellipse(x, y, u * 0.55, u * 0.16, 0, 0, TAU); ctx.fill();
  const by = sit ? u * 0.55 : 0;
  if (!sit) { ctx.strokeStyle = "#3d3a36"; ctx.lineWidth = u * 0.16; for (const s of [-1, 1]) { ctx.beginPath(); ctx.moveTo(x + s * u * 0.12, y - u * 0.9); ctx.lineTo(x + s * u * 0.12 + sw * s * u * 0.18, y - u * 0.05); ctx.stroke(); } }   // 다리
  inked(ctx, "#b9b3a6", lw, (c) => { c.moveTo(x - u * 0.38, y - u * 1.75 + by); c.lineTo(x + u * 0.38, y - u * 1.75 + by); c.lineTo(x + u * 0.5, y - u * 0.6 + by); c.lineTo(x - u * 0.5, y - u * 0.6 + by); c.closePath(); });   // 도포
  ctx.strokeStyle = "#6e5a44"; ctx.lineWidth = lw * 1.4; ctx.beginPath(); ctx.moveTo(x - u * 0.42, y - u * 1.2 + by); ctx.lineTo(x + u * 0.42, y - u * 1.2 + by); ctx.stroke();   // 띠
  inked(ctx, "#f1cfa8", lw, (c) => { c.arc(x, y - u * 2.0 + by, u * 0.26, 0, TAU); });   // 얼굴
  ctx.fillStyle = "#2b2420"; ctx.beginPath(); ctx.arc(x - u * 0.09, y - u * 1.98 + by, u * 0.03, 0, TAU); ctx.arc(x + u * 0.09, y - u * 1.98 + by, u * 0.03, 0, TAU); ctx.fill();
  ctx.strokeStyle = "#8a7f72"; ctx.lineWidth = lw; ctx.beginPath(); ctx.moveTo(x - u * 0.12, y - u * 1.86 + by); ctx.quadraticCurveTo(x, y - u * 1.72 + by, x + u * 0.12, y - u * 1.86 + by); ctx.stroke();   // 수염
  if (!sit) inked(ctx, "#d8b36a", lw, (c) => { c.moveTo(x - u * 0.72, y - u * 2.1); c.lineTo(x, y - u * 2.62); c.lineTo(x + u * 0.72, y - u * 2.1); c.closePath(); });   // 삿갓
  else inked(ctx, "#d8b36a", lw, (c) => { c.ellipse(x + u * 0.9, y - u * 0.15, u * 0.5, u * 0.16, 0, 0, TAU); });   // 벗어 둔 삿갓
  ctx.strokeStyle = "#7a5a34"; ctx.lineWidth = lw * 1.6;
  if (!sit) { ctx.beginPath(); ctx.moveTo(x + u * 0.55, y - u * 1.5); ctx.lineTo(x + u * 0.7 + sw * u * 0.1, y); ctx.stroke();   // 지팡이
    ctx.beginPath(); ctx.moveTo(x - u * 0.2, y - u * 1.6); ctx.lineTo(x - u * 0.95, y - u * 2.2); ctx.stroke(); inked(ctx, "#a4683c", lw, (c) => { c.arc(x - u * 1.0, y - u * 2.05, u * 0.3, 0, TAU); }); }   // 막대 끝 봇짐
  else inked(ctx, "#a4683c", lw, (c) => { c.arc(x - u * 0.85, y - u * 0.25, u * 0.3, 0, TAU); });   // 풀어 둔 봇짐
  if (ng[2] === "ask") { ctx.font = `${Math.max(11, sc * 0.38)}px sans-serif`; ctx.textAlign = "center"; ctx.lineWidth = 3; ctx.strokeStyle = "rgba(255,250,240,0.9)"; ctx.fillStyle = "#4a3a2a"; ctx.strokeText("하룻밤 묵어 갈 수 있겠소?", x, y - u * 3.0); ctx.fillText("하룻밤 묵어 갈 수 있겠소?", x, y - u * 3.0); }
  if (sit) { ctx.fillStyle = "rgba(90,80,70,0.7)"; ctx.font = `${Math.max(10, sc * 0.34)}px sans-serif`; ctx.textAlign = "center"; ctx.fillText("z", x + u * 0.4, y - u * 2.5 + Math.sin(now / 500) * u * 0.1); }
  ctx.restore();
}
function drawMia(m, toX, toY, sc, now) {   // 468장 길 잃은 아이: 작은 몸, 노란 저고리, 길을 잃었으면 눈물 뚝뚝·"엄마아", 손잡으면 방긋
  const g = ctx, u = sc * 0.8, x = toX(m[0]), y = toY(m[1]), lw = Math.max(1, sc * 0.04), lost = !m[2], hop = lost ? 0 : Math.abs(Math.sin(now / 160)) * u * 0.15;
  g.fillStyle = "rgba(40,30,20,0.2)"; g.beginPath(); g.ellipse(x, y, u * 0.7, u * 0.22, 0, 0, TAU); g.fill();
  const by = y - hop;
  g.strokeStyle = THEME.ink; g.lineWidth = lw * 1.4; g.lineCap = "round"; g.beginPath(); g.moveTo(x - u * 0.2, by - u * 0.1); g.lineTo(x - u * 0.22, by - u * 0.65); g.moveTo(x + u * 0.2, by - u * 0.1); g.lineTo(x + u * 0.22, by - u * 0.65); g.stroke();   // 다리
  inked(g, "#f2c94c", lw, (c) => { c.moveTo(x - u * 0.5, by - u * 0.6); c.lineTo(x + u * 0.5, by - u * 0.6); c.lineTo(x + u * 0.38, by - u * 1.55); c.lineTo(x - u * 0.38, by - u * 1.55); c.closePath(); });   // 저고리
  g.fillStyle = "#d9534f"; g.fillRect(x - u * 0.06, by - u * 1.45, u * 0.12, u * 0.5);   // 고름
  if (lost) { g.strokeStyle = THEME.ink; g.lineWidth = lw * 1.2; g.beginPath(); g.moveTo(x - u * 0.38, by - u * 1.45); g.lineTo(x - u * 0.55, by - u * 1.95); g.moveTo(x + u * 0.38, by - u * 1.45); g.lineTo(x + u * 0.55, by - u * 1.95); g.stroke(); }   // 눈 비비는 팔
  inked(g, "#f6d2b0", lw, (c) => { c.arc(x, by - u * 2.05, u * 0.55, 0, TAU); });   // 얼굴
  g.fillStyle = "#3b2a1e"; g.beginPath(); g.arc(x, by - u * 2.2, u * 0.56, Math.PI * 1.02, Math.PI * 1.98); g.fill();   // 머리
  g.beginPath(); g.arc(x, by - u * 2.75, u * 0.17, 0, TAU); g.fill();   // 상투머리
  g.strokeStyle = THEME.ink; g.lineWidth = lw; g.beginPath();
  if (lost) { g.moveTo(x - u * 0.28, by - u * 2.05); g.lineTo(x - u * 0.1, by - u * 2.0); g.moveTo(x + u * 0.28, by - u * 2.05); g.lineTo(x + u * 0.1, by - u * 2.0); g.moveTo(x - u * 0.15, by - u * 1.72); g.quadraticCurveTo(x, by - u * 1.85, x + u * 0.15, by - u * 1.72); }
  else { g.arc(x - u * 0.2, by - u * 2.05, u * 0.08, Math.PI, 0); g.moveTo(x + u * 0.28, by - u * 2.05); g.arc(x + u * 0.2, by - u * 2.05, u * 0.08, Math.PI, 0); g.moveTo(x - u * 0.18, by - u * 1.82); g.quadraticCurveTo(x, by - u * 1.65, x + u * 0.18, by - u * 1.82); }
  g.stroke();
  if (lost) {
    for (let k = 0; k < 2; k++) { const t = ((now / 700 + k * 0.5) % 1); g.fillStyle = `rgba(110,170,235,${0.9 * (1 - t)})`; for (const sx of [-1, 1]) { g.beginPath(); g.ellipse(x + sx * u * (0.33 + t * 0.15), by - u * 1.95 + t * u * 0.9, u * 0.07, u * 0.11, 0, 0, TAU); g.fill(); } }   // 눈물
    if (Math.sin(now / 900) > 0.2) { g.font = `bold ${Math.round(sc * 0.55)}px sans-serif`; g.textAlign = "center"; g.lineWidth = lw * 3; g.strokeStyle = "rgba(255,255,255,0.85)"; g.strokeText("엄마아~", x, by - u * 3.2); g.fillStyle = "#5a3b20"; g.fillText("엄마아~", x, by - u * 3.2); }
  }
}
function drawPaperBoat(b, toX, toY, sc, now) {   // 466장 종이배: 물결 위에 까딱이는 한지 배, 뒤로 잔물결
  const g = ctx, u = sc * 0.7, x = toX(b[1]), y0 = toY(b[2]), bob = Math.sin(now / 420 + b[0]) * u * 0.12, y = y0 + bob, lw = Math.max(1, sc * 0.05), tilt = Math.sin(now / 610 + b[0]) * 0.12;
  g.strokeStyle = "rgba(255,255,255,0.45)"; g.lineWidth = lw; g.beginPath(); g.ellipse(x, y0 + u * 0.45, u * 1.3, u * 0.28, 0, 0, TAU); g.stroke();   // 잔물결
  g.save(); g.translate(x, y); g.rotate(tilt);
  inked(g, "#f1e7cf", lw, (c) => { c.moveTo(-u, 0); c.lineTo(u, 0); c.lineTo(u * 0.6, u * 0.45); c.lineTo(-u * 0.6, u * 0.45); c.closePath(); });   // 배 밑
  inked(g, "#fbf6ea", lw, (c) => { c.moveTo(-u * 0.5, 0); c.lineTo(0, -u * 0.85); c.lineTo(u * 0.5, 0); c.closePath(); });   // 돛 접은 데
  g.strokeStyle = "rgba(60,60,90,0.6)"; g.lineWidth = lw * 0.6; g.beginPath(); g.moveTo(-u * 0.2, -u * 0.25); g.lineTo(u * 0.15, -u * 0.3); g.moveTo(-u * 0.15, -u * 0.12); g.lineTo(u * 0.2, -u * 0.15); g.stroke();   // 적은 글씨
  g.restore();
}
function drawCoil(c, toX, toY, sc, now) {   // 457장 모기향: 쇠 받침 위 초록 똬리, 타 들어간 만큼 재로 바뀌고, 끝엔 불씨와 가는 연기
  const x = toX(c[1]), y = toY(c[2]), g = ctx, lw = Math.max(1, sc * 0.03), left = c[3], turns = 3.2, R = sc * 0.55;
  g.save(); g.translate(x, y);
  g.fillStyle = "rgba(40,30,20,0.18)"; g.beginPath(); g.ellipse(0, sc * 0.04, R * 1.25, R * 0.42, 0, 0, TAU); g.fill();
  g.fillStyle = "#8b8b86"; g.strokeStyle = THEME.ink; g.lineWidth = lw; g.beginPath(); g.ellipse(0, 0, R * 1.12, R * 0.56, 0, 0, TAU); g.fill(); g.stroke();   // 받침
  const pt = (a) => { const r = R * (0.12 + 0.88 * a / (turns * TAU)); return [Math.cos(a) * r, Math.sin(a) * r * 0.5 - sc * 0.08]; };
  const end = turns * TAU, burnt = end * (1 - left);
  g.lineCap = "round"; g.lineWidth = sc * 0.1;
  g.strokeStyle = "#b9b4a8"; g.beginPath(); for (let a = 0; a <= burnt; a += 0.15) { const [px, py] = pt(end - a); a === 0 ? g.moveTo(px, py) : g.lineTo(px, py); } g.stroke();   // 재 (바깥부터 탄다)
  if (left > 0) {
    g.strokeStyle = "#3f6b3a"; g.beginPath(); for (let a = 0; a <= end - burnt; a += 0.15) { const [px, py] = pt(a); a === 0 ? g.moveTo(px, py) : g.lineTo(px, py); } g.stroke();
    const [tx, ty] = pt(end - burnt), fl = 0.7 + 0.3 * Math.sin(now / 160 + c[0]);
    g.fillStyle = `rgba(255,${110 + 60 * fl | 0},40,0.95)`; g.beginPath(); g.arc(tx, ty, sc * 0.08 * (0.8 + fl * 0.4), 0, TAU); g.fill();
    g.strokeStyle = "rgba(225,225,225,0.7)"; g.lineWidth = lw * 1.6; g.beginPath(); g.moveTo(tx, ty);
    for (let i = 1; i <= 7; i++) { const t = now / 700 + i * 0.7 + c[0]; g.lineTo(tx + Math.sin(t) * sc * 0.12 * (i / 4), ty - i * sc * 0.22); }
    g.stroke();
  }
  g.restore();
}
function drawDotjari(mt, toX, toY, sc, now) {   // 453장 돗자리: 땅에 비스듬히 깔린 짚 돗자리, 빨간 테두리, 위엔 작은 소반 (둘 이상이면 찻잔이 하나 더)
  const x = toX(mt[1]), y = toY(mt[2]), w = sc * 2.0, h = sc * 1.1, g = ctx, lw = Math.max(1, sc * 0.04);
  g.save(); g.translate(x, y + sc * 0.2);
  g.fillStyle = "rgba(40,30,20,0.15)"; g.beginPath(); g.ellipse(sc * 0.1, sc * 0.1, w * 1.05, h * 0.75, 0, 0, TAU); g.fill();
  g.beginPath(); g.moveTo(-w, -h * 0.15); g.lineTo(w * 0.35, -h * 0.75); g.lineTo(w, h * 0.15); g.lineTo(-w * 0.35, h * 0.75); g.closePath();
  g.fillStyle = "#dcc779"; g.fill(); g.strokeStyle = "#c0392b"; g.lineWidth = lw * 3; g.stroke(); g.strokeStyle = THEME.ink; g.lineWidth = lw; g.stroke();
  g.strokeStyle = "rgba(150,120,50,0.6)"; g.lineWidth = lw * 0.8; g.beginPath();
  for (let k = 1; k < 9; k++) { const t = k / 9; g.moveTo(-w + w * 0.65 * t, -h * 0.15 + h * 0.9 * t); g.lineTo(w * 0.35 + w * 0.65 * t, -h * 0.75 + h * 0.9 * t); }
  g.stroke();
  g.fillStyle = "#8a5a2b"; g.strokeStyle = THEME.ink; g.lineWidth = lw; g.beginPath(); g.ellipse(0, -sc * 0.05, sc * 0.45, sc * 0.2, 0, 0, TAU); g.fill(); g.stroke();
  for (let i = 0; i < Math.min(3, 1 + (mt[3] || 1)); i++) { const cx = (i - 1) * sc * 0.25, cy = -sc * 0.12; g.fillStyle = "#f4ecd8"; g.beginPath(); g.ellipse(cx, cy, sc * 0.09, sc * 0.05, 0, 0, TAU); g.fill(); g.stroke(); }
  g.restore();
}
function drawRaceGoal(rc, toX, toY, sc, now) {
  const x = toX(rc[1]), y = toY(rc[2]), h = sc * ((S.balance || {})["race.finish"] ?? 3);
  ctx.save();
  ctx.strokeStyle = "#7a5230"; ctx.lineWidth = Math.max(1, sc * 0.12); ctx.lineCap = "round";
  ctx.beginPath(); ctx.moveTo(x, y - h); ctx.lineTo(x, y - h - sc * 1.4); ctx.moveTo(x, y + h); ctx.lineTo(x, y + h - sc * 1.4); ctx.stroke();
  ctx.strokeStyle = "#e0453a"; ctx.lineWidth = Math.max(1, sc * 0.1); ctx.beginPath(); ctx.moveTo(x, y - h - sc * 1.0); ctx.quadraticCurveTo(x + Math.sin(now / 300) * sc * 0.2, y - sc * 1.0, x, y + h - sc * 1.0); ctx.stroke();   // 결승 테이프
  ctx.fillStyle = "rgba(255,255,255,0.8)"; ctx.font = `bold ${Math.round(sc * 0.55)}px sans-serif`; ctx.textAlign = "center"; ctx.fillText(`결승 ${rc[4]}/${rc[5]} · ${rc[3]}초`, x, y - h - sc * 1.7);
  ctx.restore();
}
function drawBandit(bw, toX, toY, sc, now) {   // 439장 산적: 누더기 도포에 검은 복면, 어깨에 멘 몽둥이, 다가올 땐 어깨를 들썩
  const u = sc * 1.1, x = toX(bw[0]), y = toY(bw[1]), bob = Math.abs(Math.sin(now / 180)) * u * 0.06, g = ctx, lw = Math.max(1.5, u * 0.07);
  g.save();
  groundShadow(g, x, y, u * 0.5, u * 0.15);
  g.strokeStyle = "#2a2018"; g.lineWidth = lw * 1.6; g.lineCap = "round"; g.beginPath(); g.moveTo(x - u * 0.15, y - u * 0.05); g.lineTo(x - u * 0.18, y - u * 0.55); g.moveTo(x + u * 0.15, y - u * 0.05); g.lineTo(x + u * 0.18, y - u * 0.55); g.stroke();   // 다리
  inked(g, "#5d5a4c", lw, (c) => { c.moveTo(x - u * 0.42, y - u * 0.45 - bob); c.lineTo(x - u * 0.32, y - u * 1.35 - bob); c.quadraticCurveTo(x, y - u * 1.5 - bob, x + u * 0.32, y - u * 1.35 - bob); c.lineTo(x + u * 0.42, y - u * 0.45 - bob); c.closePath(); });   // 누더기 도포
  g.strokeStyle = "#3b382e"; g.lineWidth = lw * 0.6; g.beginPath(); for (const k of [-0.3, -0.05, 0.2]) { g.moveTo(x + k * u, y - u * 0.45 - bob); g.lineTo(x + (k + 0.08) * u, y - u * 0.62 - bob); } g.stroke();   // 해진 자락
  g.strokeStyle = "#8a6a45"; g.lineWidth = lw; g.beginPath(); g.moveTo(x - u * 0.38, y - u * 1.0 - bob); g.lineTo(x + u * 0.38, y - u * 0.95 - bob); g.stroke();   // 새끼 허리띠
  inked(g, "#d9b48c", lw, (c) => c.arc(x, y - u * 1.72 - bob, u * 0.3, 0, TAU));   // 얼굴
  inked(g, "#1c1a18", lw * 0.8, (c) => { c.moveTo(x - u * 0.32, y - u * 1.78 - bob); c.lineTo(x + u * 0.32, y - u * 1.78 - bob); c.lineTo(x + u * 0.3, y - u * 1.5 - bob); c.quadraticCurveTo(x, y - u * 1.4 - bob, x - u * 0.3, y - u * 1.5 - bob); c.closePath(); });   // 복면
  g.fillStyle = "#1c1a18"; g.beginPath(); g.ellipse(x, y - u * 1.98 - bob, u * 0.3, u * 0.14, 0, Math.PI, 0); g.fill();   // 머리 수건
  g.fillStyle = "#fff"; g.beginPath(); g.arc(x - u * 0.1, y - u * 1.86 - bob, u * 0.04, 0, TAU); g.arc(x + u * 0.1, y - u * 1.86 - bob, u * 0.04, 0, TAU); g.fill();   // 째려보는 눈
  g.strokeStyle = "#6b4a2b"; g.lineWidth = lw * 2.2; g.beginPath(); g.moveTo(x + u * 0.3, y - u * 1.2 - bob); g.lineTo(x + u * 0.75, y - u * 2.2 - bob); g.stroke();   // 몽둥이
  g.fillStyle = "#6b4a2b"; g.beginPath(); g.arc(x + u * 0.78, y - u * 2.27 - bob, u * 0.14, 0, TAU); g.fill();
  g.fillStyle = "rgba(255,255,255,0.92)"; g.font = `bold ${Math.round(sc * 0.5)}px sans-serif`; g.textAlign = "center"; g.fillText(`산적! ${Math.ceil(bw[2])}초`, x, y - u * 2.6);
  g.restore();
}
function drawLynxEyes(lw, toX, toY, sc, now) {
  sc *= 1.6; const x = toX(lw[0]) + sc * 0.25, y = toY(lw[1]) - sc * 1.95, blink = (Math.sin(now / 700) > 0.93) ? 0.15 : 1;
  ctx.save();
  ctx.fillStyle = "rgba(255,214,80,0.22)"; ctx.beginPath(); ctx.ellipse(x, y, sc * 0.9, sc * 0.45, 0, 0, TAU); ctx.fill();
  ctx.fillStyle = "#ffd84a"; ctx.strokeStyle = "#3a2a10"; ctx.lineWidth = Math.max(1, sc * 0.05);
  for (const dx of [-0.28, 0.28]) { ctx.beginPath(); ctx.ellipse(x + dx * sc, y, sc * 0.16, sc * 0.11 * blink, dx > 0 ? -0.25 : 0.25, 0, TAU); ctx.fill(); ctx.stroke(); }
  ctx.fillStyle = "#1a1208"; for (const dx of [-0.28, 0.28]) { ctx.beginPath(); ctx.ellipse(x + dx * sc, y, sc * 0.035, sc * 0.09 * blink, 0, 0, TAU); ctx.fill(); }
  ctx.strokeStyle = "#3a2a10"; ctx.lineWidth = Math.max(1, sc * 0.07); ctx.beginPath(); ctx.moveTo(x - sc * 0.55, y - sc * 0.22); ctx.lineTo(x - sc * 0.5, y - sc * 0.5); ctx.moveTo(x + sc * 0.55, y - sc * 0.22); ctx.lineTo(x + sc * 0.5, y - sc * 0.5); ctx.stroke();   // 귀 끝 털
  ctx.restore();
}
function drawFlare(fl, toX, toY, sc, now) {
  const x = toX(fl[0]), y = flareY(fl, toY, sc), gy = toY(fl[1]);
  ctx.save();
  ctx.strokeStyle = "rgba(220,215,205,0.35)"; ctx.lineWidth = sc * 0.35; ctx.lineCap = "round";   // 솟아오른 연기 자국
  ctx.beginPath(); ctx.moveTo(x, gy); for (let i = 1; i <= 8; i++) { const t = i / 8; ctx.lineTo(x + Math.sin(t * 5 + fl[0]) * sc * 0.6 * t, gy + (y - gy) * t); } ctx.stroke();
  ctx.strokeStyle = "rgba(255,255,255,0.5)"; ctx.lineWidth = sc * 0.08; ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x, y - sc * 1.4); ctx.stroke();   // 낙하산 줄
  ctx.fillStyle = "#efe6d2"; ctx.strokeStyle = "#5a4a3a"; ctx.lineWidth = Math.max(1, sc * 0.08);
  ctx.beginPath(); ctx.ellipse(x, y - sc * 1.4, sc * 0.9, sc * 0.45, 0, Math.PI, 0); ctx.closePath(); ctx.fill(); ctx.stroke();
  const fk = 1 + Math.sin(now / 60) * 0.12 + Math.random() * 0.1, g = ctx.createRadialGradient(x, y, 0, x, y, sc * 1.6 * fk);
  g.addColorStop(0, "#fffbe8"); g.addColorStop(0.3, "#ff8a5a"); g.addColorStop(0.7, "rgba(230,40,30,0.55)"); g.addColorStop(1, "rgba(220,30,20,0)");
  ctx.fillStyle = g; ctx.beginPath(); ctx.arc(x, y, sc * 1.6 * fk, 0, TAU); ctx.fill();
  ctx.fillStyle = "#ffb070";   // 떨어지는 불티
  for (let i = 0; i < 6; i++) { const t = ((now / 900 + i / 6) % 1); ctx.globalAlpha = 1 - t; ctx.beginPath(); ctx.arc(x + Math.sin(i * 2.1 + fl[0]) * sc * 0.5 * t, y + sc * 3 * t, sc * 0.12, 0, TAU); ctx.fill(); }
  ctx.restore();
}

function drawDark(darkness, toX, toY, sc, now, ps) {
  const dw = dark.width, dh = dark.height, k = dw / W;
  dctx.globalCompositeOperation = "source-over";
  dctx.clearRect(0, 0, dw, dh);
  const N = THEME.night, moonLit = S.wx && S.wx.full && !["rain", "storm", "cloudy"].includes(S.wx.w) ? 0.72 : 1;   // 보름달 밤은 훤하다 (151장)
  dctx.fillStyle = `rgba(${N[0]},${N[1]},${N[2]},${THEME.nightMax * darkness * moonLit})`;
  dctx.fillRect(0, 0, dw, dh);
  dctx.globalCompositeOperation = "destination-out";
  const hole = (x, y, r, a = 1) => {
    const g = dctx.createRadialGradient(x * k, y * k, 0, x * k, y * k, r * k);
    g.addColorStop(0, `rgba(0,0,0,${a})`); g.addColorStop(0.55, `rgba(0,0,0,${a * 0.85})`); g.addColorStop(1, "rgba(0,0,0,0)");
    dctx.fillStyle = g; dctx.beginPath(); dctx.arc(x * k, y * k, r * k, 0, TAU); dctx.fill();
  };
  // 내 눈은 아주 조금 보인다
  hole(toX(S.pos.x), toY(S.pos.y), sc * (S.me && S.me.ggjEye ? 7.5 : (S.me && S.me.nbgEye ? 2.0 : 3.2)), S.me && S.me.ggjEye ? 0.8 : 0.55);   // 구기자차 밤눈 (765장)
  for (const f of S.fires) if (f[4]) { const fl = 1 + Math.sin(now / 90 + f[0]) * 0.03 + Math.random() * 0.03; hole(toX(f[1]), toY(f[2]) - sc * 0.6, sc * (f[6] + 2) * fl, 1); }
  for (const f of (S.wf || [])) hole(toX(f[1]), toY(f[2]) - sc * 2.5, sc * (7 + Math.random() * 0.5), 1);   // 산불: 멀리서도 붉게 보인다
  for (const st of S.structs) if ((st[1] === "횃대" || st[1] === "전등") && ((st[5] || {})["불"] || 0) > 0) hole(toX(st[2]), toY(st[3]) - sc * 1.8, sc * (((S.balance || {})["torchpost.radius"] ?? 5) + 1.5) * (1 + Math.sin(now / 80 + st[0]) * 0.03), 1);   // 횃대: 밤길을 밝힌다
  for (const t of (S.wx && S.wx.xmasTrees) || []) if (t[3]) { hole(toX(t[1]), toY(t[2]) - sc * 4.6, sc * (3.4 + Math.sin(now / 200 + t[0]) * 0.15), 0.9); hole(toX(t[1]), toY(t[2]) - sc * 8.2, sc * 1.3, 0.9); }   // 성탄 트리 촛불 (448장)
  for (const pl of (S.me && S.me.pdLanterns) || []) hole(toX(pl[0]), pdY(pl, toY, sc), sc * 3.2, 1);   // 풍등 (418장)
  if (S.me && S.me.lynxWarn) hole(toX(S.me.lynxWarn[0]) + sc * 0.4, toY(S.me.lynxWarn[1]) - sc * 3.1, sc * 0.9, 0.9);   // 스라소니 눈빛 (432장)
  for (const fl of (S.me && S.me.flares) || []) { const fy = flareY(fl, toY, sc); hole(toX(fl[0]), fy, sc * 9, 1); hole(toX(fl[0]), toY(fl[1]), sc * ((S.balance || {})["flr.r"] ?? 40) * 0.3, 0.75); }   // 신호탄 (405장): 붉은 빛이 둘레를 밝힌다
  for (const st of S.structs) if (st[1] === "등대" && (st[5] || {})["켜짐"]) { hole(toX(st[2]), toY(st[3]) - sc * 6.6, sc * 7, 1); const a = now / 1600 + st[0]; hole(toX(st[2]) + Math.cos(a) * sc * 16, toY(st[3]) - sc * 6.6 + Math.sin(a) * sc * 8, sc * 5, 0.7); }   // 등대 (388장): 등롱 빛과 도는 빛줄기 끝
  for (const st of S.structs) if (st[1] === "전기난로" && (st[5] || {})["달음"]) hole(toX(st[2]), toY(st[3]) - sc * 0.9, sc * (3 + Math.sin(now / 300 + st[0]) * 0.1), 0.8);   // 전기난로 (353장): 붉은 빛
  for (const st of S.structs) if (st[1] === "망루" && (st[5] || {})["비춤"]) {   // 탐조등 (352장): 도는 빛줄기 끝 둥근 빛 (drawTower 곁 그림과 같은 자리)
    const a = now / 1400, R = ((S.balance || {})["sl.range"] ?? 35) * sc * 0.55, hx = toX(st[2]), hy = toY(st[3]) - sc * 5.6;
    for (const k of [0.12, 0.35, 0.6, 0.85]) hole(hx + Math.cos(a) * R * k, hy + (Math.sin(a) * R * 0.55 + sc * 5) * k, sc * (0.8 + k * 1.6), 0.8);
    hole(hx + Math.cos(a) * R, hy + Math.sin(a) * R * 0.55 + sc * 5, sc * 3.2, 1);
  }
  for (const st of S.structs) if (st[1] === "연등" && ((st[5] || {})["기름"] || 0) > 0) hole(toX(st[2]) + sc * 0.6, toY(st[3]) - sc * 2.1, sc * (((S.balance || {})["deung.r"] ?? 4.5) + 0.5) * (1 + Math.sin(now / 140 + st[0]) * 0.02), 0.85);   // 연등: 은은한 등불
  for (const wp of ((S.dk || [])[0] || [])) hole(toX(wp[1]), toY(wp[2]) - sc * 2.2, sc * (3 + Math.sin(now / 90 + wp[0]) * 0.3), 0.55);   // 도깨비불: 어둠 속 푸른 불
  for (const sp of ((S.dk || [])[1] || [])) hole(toX(sp[1]), toY(sp[2]), sc * 2.2, 0.7);   // 도깨비 자리
  for (const sw of ((S.ff || [])[0] || [])) hole(toX(sw[1]), toY(sw[2]) - sc * 0.8, sc * 1.6, 0.3);   // 반딧불이 떼: 풀숲이 희미하게
  for (const p of ps) if (((S.ff || [])[1] || []).includes(p[0])) { const isMe = S.me && p[0] === S.me.id; hole(toX(isMe ? S.pos.x : p[1]), toY(isMe ? S.pos.y : p[2]) - sc * 0.7, sc * (4.2 + Math.sin(now / 300 + p[0]) * 0.3), 0.75); }   // 반딧불 주머니: 초롱처럼
  for (const st of S.structs) if (((st[5] || {})["숯불"] || 0) > 0 && (st[5] || {})["화로"]) hole(toX(st[2] + 1.3), toY(st[3] + 1.25) - sc * 0.4, sc * (2.6 + Math.sin(now / 260 + st[0]) * 0.1), 0.85);   // 화로 숯불 (193장)
  { const tnow = (S.snaps[S.snaps.length - 1] || {}).time || 0; for (const st of S.structs) if (st[1] === "달집" && ((st[5] || {})["탐"] || 0) > tnow) hole(toX(st[2]), toY(st[3]) - sc * 2.5, sc * (((S.balance || {})["daljip.r"] ?? 12) + Math.random() * 0.5), 1); }   // 달집: 대보름 밤을 붉게 밝힌다 (192장)
  for (const st of S.structs) if (st[1] === "봉화대" && ((st[5] || {})["타는"] || 0) > 0) hole(toX(st[2]), toY(st[3]) - sc * 3, sc * (10 + Math.random() * 0.4), 1);   // 봉화: 높이 솟은 불이라 멀리까지 밝다
  for (const p of ps) {
    const isMe = S.me && p[0] === S.me.id; const x = isMe ? S.pos.x : p[1], y = isMe ? S.pos.y : p[2];
    if (p[4] & 4) hole(toX(x), toY(y), sc * (7 + Math.random() * 0.3), 0.95);
    if ((p[9] || []).includes("jipeo")) { const f = isMe && (S.input.x || S.input.y) ? S.myFacing : p[3]; hole(toX(x + Math.cos(f) * 1.6), toY(y + Math.sin(f) * 1.6) - sc * 1.2, sc * 5.5, 0.9); }   // 집어등 (357장)
    if (p[4] & 8) { const f = isMe && (S.input.x || S.input.y) ? S.myFacing : p[3]; hole(toX(x + Math.cos(f) * 4), toY(y + Math.sin(f) * 4), sc * 6, 0.8); }
  }
  ctx.setTransform(1, 0, 0, 1, 0, 0);
  ctx.drawImage(dark, 0, 0, cv.width, cv.height);
  ctx.setTransform(DPR, 0, 0, DPR, 0, 0);
  // 따뜻한 불빛
  ctx.globalCompositeOperation = "lighter";
  for (const f of S.fires) if (f[4]) {
    const x = toX(f[1]), y = toY(f[2]) - sc * 0.6, r = sc * (f[6] + 1.5);
    const g = ctx.createRadialGradient(x, y, 0, x, y, r);
    const L = THEME.fireLight; g.addColorStop(0, `rgba(${L[0]},${L[1]},${L[2]},${0.34 * darkness})`); g.addColorStop(0.6, `rgba(${L[0]},${L[1] - 40},${L[2] - 30},${0.12 * darkness})`); g.addColorStop(1, "rgba(255,100,20,0)");
    ctx.fillStyle = g; ctx.beginPath(); ctx.arc(x, y, r, 0, TAU); ctx.fill();
  }
  for (const f of (S.wf || [])) {
    const x = toX(f[1]), y = toY(f[2]) - sc * 2.5, r = sc * 8, g = ctx.createRadialGradient(x, y, 0, x, y, r);
    g.addColorStop(0, `rgba(255,120,40,${0.4 * darkness})`); g.addColorStop(1, "rgba(255,80,20,0)");
    ctx.fillStyle = g; ctx.beginPath(); ctx.arc(x, y, r, 0, TAU); ctx.fill();
  }
  for (const st of S.structs) if ((st[1] === "횃대" || st[1] === "전등") && ((st[5] || {})["불"] || 0) > 0) {
    const x = toX(st[2]), y = toY(st[3]) - sc * 1.8, r = sc * (((S.balance || {})["torchpost.radius"] ?? 5) + 1), L = st[1] === "전등" ? [255, 226, 160] : THEME.fireLight, g = ctx.createRadialGradient(x, y, 0, x, y, r);
    g.addColorStop(0, `rgba(${L[0]},${L[1]},${L[2]},${0.3 * darkness})`); g.addColorStop(1, "rgba(255,100,20,0)");
    ctx.fillStyle = g; ctx.beginPath(); ctx.arc(x, y, r, 0, TAU); ctx.fill();
  }
  for (const st of S.structs) if (st[1] === "연등" && ((st[5] || {})["기름"] || 0) > 0) {   // 연등: 따스한 살구빛
    const x = toX(st[2]) + sc * 0.6, y = toY(st[3]) - sc * 2.1, r = sc * ((S.balance || {})["deung.r"] ?? 4.5), g = ctx.createRadialGradient(x, y, 0, x, y, r);
    g.addColorStop(0, `rgba(255,190,120,${0.28 * darkness})`); g.addColorStop(1, "rgba(255,150,80,0)");
    ctx.fillStyle = g; ctx.beginPath(); ctx.arc(x, y, r, 0, TAU); ctx.fill();
  }
  for (const st of S.structs) if (st[1] === "봉화대" && ((st[5] || {})["타는"] || 0) > 0) {
    const x = toX(st[2]), y = toY(st[3]) - sc * 3, r = sc * 11, L = THEME.fireLight, g = ctx.createRadialGradient(x, y, 0, x, y, r);
    g.addColorStop(0, `rgba(${L[0]},${L[1]},${L[2]},${0.4 * darkness})`); g.addColorStop(1, "rgba(255,100,20,0)");
    ctx.fillStyle = g; ctx.beginPath(); ctx.arc(x, y, r, 0, TAU); ctx.fill();
  }
  for (const fl of (S.me && S.me.flares) || []) {   // 신호탄: 붉게 물든 하늘과 땅
    const x = toX(fl[0]), y = flareY(fl, toY, sc), fk = 0.85 + Math.sin(now / 70) * 0.08 + Math.random() * 0.07;
    let g = ctx.createRadialGradient(x, y, 0, x, y, sc * 9 * fk); g.addColorStop(0, `rgba(255,90,60,${0.5 * darkness})`); g.addColorStop(1, "rgba(255,40,20,0)");
    ctx.fillStyle = g; ctx.beginPath(); ctx.arc(x, y, sc * 9 * fk, 0, TAU); ctx.fill();
    const gy = toY(fl[1]), gr = sc * ((S.balance || {})["flr.r"] ?? 40) * 0.3; g = ctx.createRadialGradient(x, gy, 0, x, gy, gr); g.addColorStop(0, `rgba(255,70,50,${0.22 * darkness * fk})`); g.addColorStop(1, "rgba(255,40,20,0)");
    ctx.fillStyle = g; ctx.beginPath(); ctx.ellipse(x, gy, gr, gr * 0.6, 0, 0, TAU); ctx.fill();
  }
  for (const sp of ((S.dk || [])[1] || [])) {   // 도깨비 자리: 흙 틈에서 새는 푸른 빛
    const x = toX(sp[1]), y = toY(sp[2]), r = sc * 1.8, g = ctx.createRadialGradient(x, y, 0, x, y, r);
    g.addColorStop(0, `rgba(70,140,255,${(0.35 + 0.15 * Math.sin(now / 500 + sp[0])) * darkness})`); g.addColorStop(1, "rgba(40,80,255,0)");
    ctx.fillStyle = g; ctx.beginPath(); ctx.ellipse(x, y, r, r * 0.55, 0, 0, TAU); ctx.fill();
  }
  for (const wp of ((S.dk || [])[0] || [])) {   // 도깨비불: 푸른 빛 번짐
    const x = toX(wp[1]), y = toY(wp[2]) - sc * 2.2, r = sc * 5, g = ctx.createRadialGradient(x, y, 0, x, y, r);
    g.addColorStop(0, `rgba(60,120,255,${0.3 * darkness})`); g.addColorStop(1, "rgba(40,80,255,0)");
    ctx.fillStyle = g; ctx.beginPath(); ctx.arc(x, y, r, 0, TAU); ctx.fill();
  }
  ctx.globalCompositeOperation = "source-over";
}

// 집·창고를 지은 자리의 나무와 덤불은 터를 닦으며 베어 낸 셈 (지붕을 뚫고 나무가 솟지 않게, 안내도 그리로 보내지 않는다)
function underBuilt(r) {
  if (r.kind !== "tree" && r.kind !== "bush") return false;
  for (const st of S.structs) {
    if (Math.abs(st[2] - r.x) >= 2.2 || Math.abs(st[3] - r.y) >= 2.2) continue;
    const rc = recipes[st[1]]; if (rc && rc.place && rc.place !== "fence" && rc.place !== "flag") return true;
  }
  return false;
}
