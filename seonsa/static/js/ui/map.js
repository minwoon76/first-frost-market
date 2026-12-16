"use strict";
// ── 지도 (서른두째 장 "지도를 그리다") ─────────────────────
// 다닌 곳은 늘 기억한다 (S.seen: 10m 칸, 이 사람 몫으로 localStorage). 지도(가죽에 그린 것)를 가지면 창으로 펼쳐 본다.
// 지도에서 누르면 그곳으로 걸어간다.
const MAP_CELL = 10, MAP_SEE = 32;
const MAPV = { seenKey: "", seen: null, n: 0, savedAt: 0, lastMark: 0, opened: 0, walks: 0 };
function mapLoad() {
  if (!S.me || !S.GN) return false;
  const key = "seonsa.seen." + S.me.id, N = Math.ceil(S.GN * S.cell / MAP_CELL);
  if (MAPV.seenKey === key && MAPV.seen) return true;
  MAPV.seenKey = key; MAPV.seen = new Uint8Array(N * N); MAPV.N = N; MAPV.n = 0; MAPV.homeMarked = false;
  try {
    const raw = localStorage.getItem(key);
    if (raw) { const b = atob(raw); for (let i = 0; i < Math.min(b.length, N * N); i++) { MAPV.seen[i] = b.charCodeAt(i); if (MAPV.seen[i]) MAPV.n++; } }
    const st = JSON.parse(localStorage.getItem(key + ".st") || "{}"); MAPV.opened = st.o || 0; MAPV.walks = st.w || 0;
  } catch (e) { /* 저장이 깨졌으면 새로 */ }
  return true;
}
function mapSave() {
  if (!MAPV.seen) return;
  try {
    let s = ""; for (let i = 0; i < MAPV.seen.length; i++) s += String.fromCharCode(MAPV.seen[i]);
    localStorage.setItem(MAPV.seenKey, btoa(s)); localStorage.setItem(MAPV.seenKey + ".st", JSON.stringify({ o: MAPV.opened, w: MAPV.walks }));
  } catch (e) { /* 꽉 찼으면 건너뛴다 */ }
}
function mapReveal(x, y, rad) {   // 산마루에서 내려다본 둘레를 한꺼번에 기억한다 (576장)
  if (!mapLoad()) return;
  const N = MAPV.N, cx = Math.floor(x / MAP_CELL), cy = Math.floor(y / MAP_CELL), r = Math.ceil(rad / MAP_CELL);
  for (let dy = -r; dy <= r; dy++) for (let dx = -r; dx <= r; dx++) {
    const gx = cx + dx, gy = cy + dy; if (gx < 0 || gy < 0 || gx >= N || gy >= N || dx * dx + dy * dy > r * r) continue;
    const i = gy * N + gx; if (!MAPV.seen[i]) { MAPV.seen[i] = 1; MAPV.n++; }
  }
  mapSave();
}
function mapTick(now) {   // 매 프레임: 0.5초마다 둘레를 기억한다
  if (!S.pos || !S.me || !S.me.alive || now - MAPV.lastMark < 500 || !mapLoad()) return;
  MAPV.lastMark = now;
  const N = MAPV.N, r = Math.ceil(MAP_SEE / MAP_CELL);
  const mark = (x, y) => { const cx = Math.floor(x / MAP_CELL), cy = Math.floor(y / MAP_CELL);
    for (let dy = -r; dy <= r; dy++) for (let dx = -r; dx <= r; dx++) {
      const gx = cx + dx, gy = cy + dy; if (gx < 0 || gy < 0 || gx >= N || gy >= N || dx * dx + dy * dy > r * r) continue;
      const i = gy * N + gx; if (!MAPV.seen[i]) { MAPV.seen[i] = 1; MAPV.n++; }
    } };
  if (!MAPV.homeMarked) { MAPV.homeMarked = true; for (const st of S.structs) if (st[4] === S.me.id) mark(st[2], st[3]); if (S.wreck) mark(S.wreck[0], S.wreck[1]); }   // 내가 지은 곳과 열차 칸은 이미 안다 (지도를 늦게 만든 사람도)
  mark(S.pos.x, S.pos.y);
  if (now - MAPV.savedAt > 10000) { MAPV.savedAt = now; mapSave(); }
  if (openPanel === "map" && now - (MAPV.drawnAt || 0) > 1000) drawMap();
}
const MAP_COL = { 0: "#6fa6c8", 1: "#cdb894", 2: "#5f8a4a", 3: "#9c978c", 4: "#a8c47a", 5: "#6b5f52" };
function renderMap() {
  const el = $("map"); mapLoad();
  if (!S.me || !S.me.inv["지도"]) {
    el.innerHTML = `<h3>지도</h3><p class="hint">지도가 없다. 가죽에 진흙 물감으로 다닌 곳을 그려 두면 펼쳐 볼 수 있다. (만들기: 가죽 1, 진흙 1, 나뭇가지 1)</p><p class="hint">다닌 곳은 머릿속에 남아 있다. 지금까지 ${MAPV.n}칸.</p>`;
    return;
  }
  MAPV.opened++; mapSave();
  el.innerHTML = `<h3>지도</h3><p class="hint">다닌 곳만 그려진다. 누르면 그곳으로 걸어간다.</p><canvas id="mapCv"></canvas><p class="hint" id="mapNote"></p>`;
  const cv = $("mapCv"); cv.style.width = "100%"; cv.style.touchAction = "none"; cv.style.borderRadius = "10px";
  cv.onpointerdown = (e) => {
    const r = cv.getBoundingClientRect(), v = MAPV.view; if (!v) return;
    const x = v.x0 + (e.clientX - r.left) / r.width * v.w, y = v.y0 + (e.clientY - r.top) / r.height * v.w;
    if (cellAt(x, y) === TERRAIN.w || cellAt(x, y) === TERRAIN.c) { $("mapNote").textContent = "물이나 절벽으로는 갈 수 없다."; return; }
    MAPV.walks++; mapSave(); setPanel(null); startAuto({ x, y, kind: "spot" });
  };
  drawMap();
}
function drawMap() {
  const cv = $("mapCv"); if (!cv || !MAPV.seen) return;
  MAPV.drawnAt = performance.now();
  const px = 360, dpr = Math.min(2, window.devicePixelRatio || 1); if (cv.width !== px * dpr) { cv.width = cv.height = px * dpr; }
  const g = cv.getContext("2d"); g.setTransform(dpr, 0, 0, dpr, 0, 0);
  // 보이는 넓이: 다닌 곳을 다 담되 집과 내 자리가 가운데쯤 (최소 300m)
  const N = MAPV.N; let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
  for (let i = 0; i < MAPV.seen.length; i++) if (MAPV.seen[i]) { const gx = i % N, gy = (i / N) | 0; x0 = Math.min(x0, gx); y0 = Math.min(y0, gy); x1 = Math.max(x1, gx + 1); y1 = Math.max(y1, gy + 1); }
  if (x0 > x1) { x0 = S.pos.x / MAP_CELL - 15; y0 = S.pos.y / MAP_CELL - 15; x1 = x0 + 30; y1 = y0 + 30; }
  let w = Math.max(30, x1 - x0, y1 - y0) * MAP_CELL + 40; const cx = (x0 + x1) / 2 * MAP_CELL, cy = (y0 + y1) / 2 * MAP_CELL;
  const v = MAPV.view = { x0: cx - w / 2, y0: cy - w / 2, w }, k = px / w;
  g.fillStyle = "#e8dcc0"; g.fillRect(0, 0, px, px);   // 가죽 바탕
  g.strokeStyle = "rgba(120,90,60,0.18)"; g.lineWidth = 1; for (let i = -px; i < px; i += 9) { g.beginPath(); g.moveTo(i, 0); g.lineTo(i + px, px); g.stroke(); }   // 안 가 본 곳은 빗금
  const cs = MAP_CELL * k + 0.6;
  for (let gy = Math.max(0, Math.floor(v.y0 / MAP_CELL)); gy < Math.min(N, Math.ceil((v.y0 + w) / MAP_CELL)); gy++)
    for (let gx = Math.max(0, Math.floor(v.x0 / MAP_CELL)); gx < Math.min(N, Math.ceil((v.x0 + w) / MAP_CELL)); gx++) {
      if (!MAPV.seen[gy * N + gx]) continue;
      const wx = gx * MAP_CELL + MAP_CELL / 2, wy = gy * MAP_CELL + MAP_CELL / 2;
      g.fillStyle = MAP_COL[cellAt(wx, wy)] || "#cdb894"; g.fillRect((gx * MAP_CELL - v.x0) * k, (gy * MAP_CELL - v.y0) * k, cs, cs);
    }
  const P = (x, y) => [(x - v.x0) * k, (y - v.y0) * k];
  const seenAt = (x, y) => { const gx = Math.floor(x / MAP_CELL), gy = Math.floor(y / MAP_CELL); return gx >= 0 && gy >= 0 && gx < N && gy < N && MAPV.seen[gy * N + gx]; };
  // 눈여겨본 것: 소금밭·주석돌·구리돌·벌집 (본 곳만)
  const MARK = { salt: ["#f6f4ee", "소금"], tin: ["#b9c3cc", "주석"], copper: ["#3fa38f", "구리"], hive: ["#e8a92a", "벌집"] }, marked = {};
  for (const r of S.res.values()) {
    const m = MARK[r.kind]; if (!m || !seenAt(r.x, r.y)) continue;
    const key = r.kind + Math.round(r.x / 40) + "," + Math.round(r.y / 40); if (marked[key]) continue; marked[key] = 1;
    const [mx, my] = P(r.x, r.y); g.fillStyle = m[0]; g.strokeStyle = "#3b2a1c"; g.lineWidth = 1.2; g.beginPath(); g.arc(mx, my, 3.5, 0, TAU); g.fill(); g.stroke();
  }
  if (seenAt(TIGER_DEN[0], TIGER_DEN[1])) { const [mx, my] = P(TIGER_DEN[0], TIGER_DEN[1]); g.fillStyle = "#a8322a"; g.font = "bold 13px sans-serif"; g.textAlign = "center"; g.fillText("✕ 호랑이 굴", mx, my + 4); }
  // 지은 것: 내 것은 진하게
  for (const st of S.structs) {
    if (!seenAt(st[2], st[3])) continue;
    const [mx, my] = P(st[2], st[3]), mine = S.me && st[4] === S.me.id, home = recipes[st[1]] && recipes[st[1]].home;
    g.fillStyle = mine ? (home ? "#a8322a" : "#5a3a22") : "rgba(90,58,34,0.45)"; g.fillRect(mx - (home ? 3.5 : 2), my - (home ? 3.5 : 2), home ? 7 : 4, home ? 7 : 4);
  }
  g.font = "bold 12px sans-serif"; g.textAlign = "center";
  for (const vl of S.villages || []) { if (!seenAt(vl[2], vl[3])) continue; const [mx, my] = P(vl[2], vl[3]); g.fillStyle = "#3b2a1c"; g.fillText("⚑ " + vl[1], mx, my - 6); }
  g.font = "italic bold 11px serif"; for (const pl of (S.wx && S.wx.places) || []) { const [mx, my] = P(pl[1], pl[2]); if (mx < 0 || my < 0 || mx > px || my > px) continue; g.fillStyle = "#6b3f1e"; g.fillText("◆ " + pl[3], mx, my - 4); }   // 484장 땅 이름
  g.font = "bold 12px sans-serif";
  if (S.wreck && seenAt(S.wreck[0], S.wreck[1])) { const [mx, my] = P(S.wreck[0], S.wreck[1]); g.fillStyle = "#3b2a1c"; g.fillText("열차", mx, my - 6); }
  for (const c of (S.me && S.me.cards) || []) {   // 명함 받은 사람 (456장): 어디 있는지 보인다
    const [mx, my] = P(c[2], c[3]); g.fillStyle = "#2e6fb0"; g.strokeStyle = "#fff"; g.lineWidth = 1.5; g.beginPath(); g.arc(mx, my, 4, 0, TAU); g.fill(); g.stroke();
    g.fillStyle = "#1f3f66"; g.font = "bold 11px sans-serif"; g.textAlign = "center"; g.fillText(c[1], mx, my - 7);
  }
  if (S.pos) {   // 나
    const [mx, my] = P(S.pos.x, S.pos.y); g.fillStyle = "#d8402e"; g.strokeStyle = "#fff"; g.lineWidth = 2; g.beginPath(); g.arc(mx, my, 5, 0, TAU); g.fill(); g.stroke();
  }
  g.strokeStyle = "#5a3a22"; g.lineWidth = 3; g.strokeRect(1.5, 1.5, px - 3, px - 3);
  const note = $("mapNote"); if (note) note.textContent = `다닌 곳 ${MAPV.n}칸 · 지도 폭 ${Math.round(w)}m`;
}
