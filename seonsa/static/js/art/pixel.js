"use strict";
// ── 픽셀 그림 도구 (견본) ─────────────────────────────
// 작은 버퍼에 픽셀을 찍고, 모양마다 빛(왼쪽 위)·그늘(오른쪽 아래)을 고른 색 계단으로 칠한 뒤
// 바깥에 "이웃 색을 어둡게 한" 외곽선을 자동으로 두른다 (손으로 찍은 픽셀아트의 sel-out 선).
// 사람·나무·집을 모두 이 도구로 그리고, 화면에서는 정수 배율로 키워 보인다.
const PX = (() => {
  // ── 색 ──
  const C = (h) => parseInt(h.slice(1), 16);
  const R = (c) => (c >> 16) & 255, G = (c) => (c >> 8) & 255, B = (c) => c & 255;
  const rgb = (r, g, b) => ((Math.max(0, Math.min(255, r | 0)) << 16) | (Math.max(0, Math.min(255, g | 0)) << 8) | Math.max(0, Math.min(255, b | 0)));
  const mix = (a, b, k) => rgb(R(a) + (R(b) - R(a)) * k, G(a) + (G(b) - G(a)) * k, B(a) + (B(b) - B(a)) * k);
  const INK = C("#1c130e");
  const dark = (c, k = 0.5) => mix(c, INK, k);
  const lite = (c, k = 0.3) => mix(c, C("#fff4dc"), k);
  // 색 계단: 어두운 것부터 밝은 것까지 (색조를 살짝 틀어 그늘은 차갑게, 빛은 따뜻하게)
  function ramp(base, n = 4) {
    const b = C(base), out = [];
    for (let i = 0; i < n; i++) {
      const k = i / (n - 1) - 0.55;
      out.push(k < 0 ? mix(b, C("#2a1e3a"), -k * 0.95) : mix(b, C("#fff0c8"), k * 0.75));
    }
    return out;
  }
  const BAYER = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5];
  const dith = (x, y) => (BAYER[(y & 3) * 4 + (x & 3)] + 0.5) / 16;

  // ── 난수·잡음 ──
  function rng(seed) { let s = (seed * 2654435761) >>> 0 || 1; return () => { s ^= s << 13; s >>>= 0; s ^= s >>> 17; s ^= s << 5; s >>>= 0; return s / 4294967296; }; }
  const hash = (x, y, s = 0) => { let h = (x * 374761393 + y * 668265263 + s * 982451653) >>> 0; h = ((h ^ (h >>> 13)) * 1274126177) >>> 0; return ((h ^ (h >>> 16)) >>> 0) / 4294967296; };
  function vnoise(x, y, s = 0) {
    const xi = Math.floor(x), yi = Math.floor(y), xf = x - xi, yf = y - yi;
    const u = xf * xf * (3 - 2 * xf), v = yf * yf * (3 - 2 * yf);
    const a = hash(xi, yi, s), b = hash(xi + 1, yi, s), c = hash(xi, yi + 1, s), d = hash(xi + 1, yi + 1, s);
    return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v;
  }
  const fbm = (x, y, s = 0) => vnoise(x, y, s) * 0.6 + vnoise(x * 2.1, y * 2.1, s + 7) * 0.28 + vnoise(x * 4.3, y * 4.3, s + 13) * 0.12;

  // ── 버퍼 ──
  class Buf {
    constructor(w, h, oy = 0) { this.w = w; this.h = h; this.oy = oy; this.d = new Int32Array(w * h).fill(-1); }
    set(x, y, c) { x |= 0; y = (y | 0) + this.oy; if (x < 0 || y < 0 || x >= this.w || y >= this.h || c == null) return; this.d[y * this.w + x] = c; }
    get(x, y) { x |= 0; y = (y | 0) + this.oy; if (x < 0 || y < 0 || x >= this.w || y >= this.h) return -1; return this.d[y * this.w + x]; }
    rect(x, y, w, h, c) { for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) this.set(x + i, y + j, typeof c === "function" ? c(x + i, y + j, i, j) : c); }
    // 빛 받는 둥근 덩어리: 법선과 빛 방향으로 색 계단을 고르고 경계는 디더링
    ball(cx, cy, rx, ry, rp, opt = {}) {
      const lx = opt.lx ?? -0.55, ly = opt.ly ?? -0.75, bias = opt.bias ?? 0;
      for (let y = Math.floor(cy - ry); y <= Math.ceil(cy + ry); y++) for (let x = Math.floor(cx - rx); x <= Math.ceil(cx + rx); x++) {
        const nx = (x + 0.5 - cx) / rx, ny = (y + 0.5 - cy) / ry, r2 = nx * nx + ny * ny;
        if (r2 > 1) continue;
        if (opt.clip && !opt.clip(x, y)) continue;
        const nz = Math.sqrt(1 - r2), l = Math.max(0, -(nx * lx + ny * ly) * 0.8 + nz * 0.45) + bias;
        const f = Math.max(0, Math.min(rp.length - 1, l * (rp.length - 0.4) + (dith(x, y) - 0.5) * 0.55));
        this.set(x, y, rp[Math.round(f)]);
      }
    }
    // 세로 원통(팔·다리·나무줄기): 가로 위치로 빛을 고른다
    tube(x, y, w, h, rp, opt = {}) {
      for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) {
        const n = w === 1 ? 0 : (i / (w - 1)) * 2 - 1, l = Math.max(0, 0.75 - (n + 0.55) * 0.55 - (opt.down ? j / h * 0.25 : 0));
        const f = Math.max(0, Math.min(rp.length - 1, l * (rp.length - 0.4) + (dith(x + i, y + j) - 0.5) * 0.55));
        this.set(x + i, y + j, rp[Math.round(f)]);
      }
    }
    line(x0, y0, x1, y1, c) {
      x0 |= 0; y0 |= 0; x1 |= 0; y1 |= 0;
      const dx = Math.abs(x1 - x0), dy = -Math.abs(y1 - y0), sx = x0 < x1 ? 1 : -1, sy = y0 < y1 ? 1 : -1; let e = dx + dy;
      for (;;) { this.set(x0, y0, c); if (x0 === x1 && y0 === y1) break; const e2 = 2 * e; if (e2 >= dy) { e += dy; x0 += sx; } if (e2 <= dx) { e += dx; y0 += sy; } }
    }
    // 바깥 외곽선: 빈 칸인데 옆에 그림이 있으면 그 색을 아주 어둡게 (아래쪽은 더 진하게)
    outline(k = 0.62) {
      const src = this.d.slice(), w = this.w, h = this.h;
      for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
        if (src[y * w + x] !== -1) continue;
        let nb = -1, below = false;
        for (const [dx, dy] of [[0, -1], [-1, 0], [1, 0], [0, 1]]) { const xx = x + dx, yy = y + dy; if (xx < 0 || yy < 0 || xx >= w || yy >= h) continue; const c = src[yy * w + xx]; if (c !== -1) { nb = c; if (dy === -1) below = true; } }
        if (nb !== -1) this.d[y * w + x] = dark(nb, below ? k + 0.12 : k);
      }
      return this;
    }
    // 그림 안쪽 경계(색이 크게 바뀌는 곳)에 한 톤 어두운 선
    inner(k = 0.25, th = 90) {
      const src = this.d.slice(), w = this.w;
      for (let y = 1; y < this.h; y++) for (let x = 0; x < w; x++) {
        const a = src[y * w + x], b = src[(y - 1) * w + x];
        if (a === -1 || b === -1) continue;
        const dd = Math.abs(R(a) - R(b)) + Math.abs(G(a) - G(b)) + Math.abs(B(a) - B(b));
        if (dd > th * 3 && (R(a) + G(a) + B(a)) < (R(b) + G(b) + B(b))) this.d[y * w + x] = dark(a, k);
      }
      return this;
    }
    flip() { const b = new Buf(this.w, this.h); for (let y = 0; y < this.h; y++) for (let x = 0; x < this.w; x++) b.d[y * this.w + x] = this.d[y * this.w + (this.w - 1 - x)]; return b; }
    blit(src, ox, oy, mask) { for (let y = 0; y < src.h; y++) for (let x = 0; x < src.w; x++) { const c = src.d[y * src.w + x]; if (c !== -1 && (!mask || mask(ox + x, oy + y))) this.set(ox + x, oy + y, c); } }
    shade(x, y, k, col = INK) { const c = this.get(x, y); if (c !== -1) this.set(x, y, mix(c, col, k)); }
  }

  // ── 사람 ──
  const SKIN = ["#f1c7a0", "#e0aa80", "#c98d62", "#9a6440"];
  const HAIR = ["#2a1c14", "#4a2e1c", "#6b4226", "#1a1614", "#8a5a30"];
  // o: { skin, hair, hairStyle, shirt, pants, shoes, job, face: "front"|"back", step }
  function person(o) {
    const b = new Buf(24, 40, 4), cx = 12, step = o.step || 0;
    const sk = ramp(o.skin, 4), hr = ramp(o.hair, 4), sh = ramp(o.shirt, 4), pa = ramp(o.pants, 4), so = ramp(o.shoes || "#3a2a20", 3);
    const back = o.face === "back";
    // 뒤에 메는 것
    if (o.job === "student" && !back) { b.ball(cx + 5, 21, 2.5, 4, ramp("#3d5a7a")); }
    if (o.job === "native") { b.line(cx + 8, 3, cx + 8, 33, C("#7a5230")); b.line(cx + 9, 4, cx + 9, 33, C("#5a3a20")); b.set(cx + 8, 2, C("#d8d0c0")); b.set(cx + 8, 1, C("#bfb6a6")); b.set(cx + 9, 2, C("#9a9080")); b.set(cx + 8, 0, C("#e8e2d6")); }
    // 다리
    const ly = 26, lh = 6;
    const legs = [[cx - 4, step > 0 ? -1 : 0], [cx + 1, step < 0 ? -1 : 0]];
    for (const [lx, lift] of legs) { b.tube(lx, ly + lift, 3, lh, pa); b.rect(lx - (lx < cx ? 1 : 0), ly + lh + lift, 4, 2, (x, y, i, j) => so[j === 0 ? 2 : i < 2 ? 1 : 0]); }
    if (o.job === "pe") for (const [lx, lift] of legs) for (let j = 0; j < lh; j++) b.set(lx + (lx < cx ? 0 : 2), ly + j + lift, C("#eef0e8"));
    // 엉덩이
    b.tube(cx - 5, 24, 10, 3, pa);
    // 몸통 (어깨 둥글게)
    for (let j = 0; j < 10; j++) { const w = j < 1 ? 8 : j < 2 ? 10 : 10; const x0 = cx - (w >> 1); b.tube(x0, 15 + j, w, 1, sh); }
    if (o.job === "native") { // 털옷: 결이 보이는 가죽에 털 끝단, 맨 팔
      for (let j = 0; j < 11; j++) for (let i = -5; i < 5; i++) if (b.get(cx + i, 15 + j) !== -1 && hash(cx + i, 15 + j, 3) < 0.25) b.shade(cx + i, 15 + j, 0.22);
      for (let i = -5; i < 5; i++) b.set(cx + i, 24 + ((i & 1)), C("#d8c39a"));
      b.set(cx - 2, 17, C("#efe6d2")); b.set(cx, 18, C("#efe6d2")); b.set(cx + 2, 17, C("#efe6d2"));   // 뼈 목걸이
    }
    // 옷 무늬
    if (!back) {
      if (o.job === "office") { for (let j = 0; j < 4; j++) { b.set(cx - 1 + (j >> 1), 15 + j, C("#f2efe6")); b.set(cx - (j >> 1), 15 + j, C("#f2efe6")); } b.set(cx - 1, 16, C("#c8402e")); b.set(cx, 16, C("#c8402e")); b.set(cx, 17, C("#a8301e")); b.set(cx - 1, 18, C("#c8402e")); b.set(cx, 19, C("#a8301e")); b.set(cx - 1, 20, C("#8a2414")); for (const y of [17, 20, 23]) b.set(cx + 2, y, C("#c8b070")); }
      if (o.job === "nurse") { b.set(cx - 3, 18, C("#e24a3a")); b.set(cx - 4, 18, C("#e24a3a")); b.set(cx - 2, 18, C("#e24a3a")); b.set(cx - 3, 17, C("#e24a3a")); b.set(cx - 3, 19, C("#e24a3a")); for (let i = -2; i <= 1; i++) b.set(cx + i, 15 + (Math.abs(i + 0.5) > 1 ? 0 : 1), dark(C(o.shirt), 0.3)); }
      if (o.job === "chef") { for (const y of [17, 20, 23]) { b.set(cx - 2, y, C("#b8b0a0")); b.set(cx + 1, y, C("#b8b0a0")); } b.rect(cx - 4, 15, 8, 1, C("#e8e2d4")); }
      if (o.job === "pe") { b.rect(cx - 1, 15, 2, 5, C("#eef0e8")); b.set(cx, 16, C("#b8b8b0")); }
      if (o.job === "student") { for (let i = -3; i <= 2; i++) b.set(cx + i, 15, dark(C(o.shirt), 0.2)); b.line(cx - 3, 16, cx - 2, 23, C("#3d5a7a")); b.line(cx + 3, 16, cx + 2, 23, C("#3d5a7a")); b.rect(cx - 2, 21, 4, 2, dark(C(o.shirt), 0.15)); }
    } else if (o.job === "student") b.ball(cx, 20, 4, 4.5, ramp("#3d5a7a"));
    // 팔과 손
    const armRp = o.job === "native" ? sk : sh, sw = step ? 1 : 0;
    for (const s of [-1, 1]) {
      const ax = s < 0 ? cx - 7 : cx + 5, ay = 16 + (s * step > 0 ? sw : 0);
      b.tube(ax, ay, 2, 7, armRp, { down: true });
      if (o.job === "pe") b.set(ax + (s < 0 ? 0 : 1), ay + 1, C("#eef0e8")), b.set(ax + (s < 0 ? 0 : 1), ay + 2, C("#eef0e8"));
      b.rect(ax, ay + 7, 2, 2, (x, y, i, j) => sk[j === 0 ? 2 : 1 + (i === 0 ? 1 : 0)]);
    }
    if (o.job === "office") { b.line(cx + 6, 24, cx + 9, 12, C("#7a5a30")); b.set(cx + 9, 11, C("#5a8a3a")); b.set(cx + 10, 12, C("#4a7a2a")); }
    // 목
    b.rect(cx - 1, 14, 3, 2, (x, y, i, j) => sk[j ? 0 : 1]);
    // 머리
    if (o.hairStyle === "ponytail" && !back) b.ball(cx + 6, 9, 2, 3.5, hr);
    b.ball(cx, 8, 6, 6, sk);
    if (!back) { // 귀
      b.set(cx - 6, 9, sk[1]); b.set(cx + 6, 9, sk[0]);
    }
    // 머리카락
    const cap = (cutY) => b.ball(cx, 7, 6.6, 6.2, hr, { clip: (x, y) => y < cutY(x) });
    if (back) cap(() => 14);
    else if (o.hairStyle === "bob") cap((x) => (x < cx - 4 || x > cx + 3) ? 11 : 5);
    else cap((x) => 5 + (((x * 7) % 3) === 0 ? 1 : 0));
    if (o.hairStyle === "spiky") { for (const [x, h] of [[-5, 2], [-3, 3], [-1, 4], [1, 3], [3, 3], [5, 2]]) for (let k = 0; k < h; k++) b.set(cx + x + (k > 1 ? 1 : 0), 1 + 2 - k + (h < 3 ? 1 : 0), hr[k > 1 ? 2 : 1]); if (!back) { b.set(cx - 2, 6, hr[1]); b.set(cx + 1, 6, hr[1]); b.set(cx + 2, 5, hr[2]); } }
    if (o.hairStyle === "curly") for (let k = 0; k < 9; k++) { const a = Math.PI * (1.05 + k / 8 * 0.9); b.ball(cx + Math.cos(a) * 6, 7 + Math.sin(a) * 5.5, 2, 2, hr); }
    if (o.hairStyle === "ponytail" && back) b.ball(cx, 15, 1.6, 3, hr);
    if (o.hairStyle === "sporty" || o.job === "pe") { for (let i = -6; i <= 6; i++) b.set(cx + i, 5, i < 2 ? C("#3fa052") : C("#2d7a3c")); }
    // 얼굴
    if (!back) {
      const ey = 9;
      for (const ex of [cx - 3, cx + 2]) { b.set(ex, ey, INK); b.set(ex, ey + 1, C("#3a2418")); b.set(ex + 1, ey, C("#3a2418")); b.set(ex + 1, ey + 1, INK); b.set(ex, ey - 1, C("#fff8ec")); }
      b.set(cx - 4, 11, mix(sk[2], C("#e88070"), 0.45)); b.set(cx + 4, 11, mix(sk[1], C("#e88070"), 0.4));   // 볼
      b.set(cx - 1, 12, sk[0]); b.set(cx, 12, sk[0]);   // 입
      if (o.beard) { for (let i = -4; i <= 4; i++) for (let j = 11; j <= 14; j++) { const nx = i / 4.5, ny = (j - 10) / 4; if (nx * nx + ny * ny <= 1 && !(j === 11 && Math.abs(i) < 3)) b.set(cx + i, j, hr[(i + j) & 1 ? 1 : 2]); } b.set(cx - 1, 12, INK); b.set(cx, 12, INK); }
      if (o.job === "student") { for (const ex of [cx - 4, cx + 1]) { b.rect(ex, 8, 4, 1, C("#4a4650")); b.rect(ex, 11, 4, 1, C("#4a4650")); b.set(ex, 9, C("#4a4650")); b.set(ex, 10, C("#4a4650")); b.set(ex + 3, 9, C("#4a4650")); b.set(ex + 3, 10, C("#4a4650")); } for (const ex of [cx - 3, cx + 2]) { b.set(ex, 9, INK); b.set(ex + 1, 9, C("#e4f2f6")); b.set(ex, 10, C("#a8c8d4")); b.set(ex + 1, 10, INK); } b.set(cx, 9, C("#4a4650")); }
    }
    // 모자
    if (o.job === "nurse") { b.rect(cx - 4, 1, 8, 3, (x, y, i, j) => j === 2 ? C("#d8d4cc") : C("#f6f4ee")); if (!back) { b.set(cx, 1, C("#e24a3a")); b.set(cx - 1, 2, C("#e24a3a")); b.set(cx, 2, C("#e24a3a")); b.set(cx + 1, 2, C("#e24a3a")); b.set(cx, 3, C("#e24a3a")); } }
    if (o.job === "chef") { b.ball(cx - 2, 0, 3.5, 3, ramp("#f4f2ec")); b.ball(cx + 2, 0, 3.5, 3, ramp("#f4f2ec")); b.ball(cx, -1, 3.5, 3, ramp("#f4f2ec")); b.tube(cx - 4, 1, 8, 3, ramp("#f4f2ec")); b.rect(cx - 5, 3, 10, 2, (x, y, i, j) => j ? C("#cfc8b8") : C("#f6f4ee")); }
    return b.inner().outline();
  }

  // ── 나무 ──
  function tree(seed, kind = "oak") {
    const r = rng(seed), b = new Buf(56, 70), cx = 28;
    const bark = ramp("#6b4a2e", 4);
    if (kind === "pine") {
      b.tube(cx - 2, 52, 4, 14, bark);
      const lv = ramp("#2f5e3a", 5);
      for (let k = 0; k < 5; k++) { const y = 14 + k * 9, w = 8 + k * 4.5; for (let j = 0; j < 12; j++) for (let i = -w; i <= w; i++) { const ww = w * (j / 12); if (Math.abs(i) > ww + (hash(i, j + k * 20, seed) < 0.3 ? 1 : 0)) continue; const n = i / (w + 1), l = 0.55 - n * 0.45 - j / 12 * 0.25 + (hash(cx + i, y + j, seed) - 0.5) * 0.3; b.set(cx + i, y + j, lv[Math.max(0, Math.min(4, Math.round(l * 4.6 + dith(i, j) - 0.5)))]); } }
      return b.outline(0.55);
    }
    b.tube(cx - 3, 44, 6, 22, bark);
    b.set(cx - 4, 64, bark[1]); b.set(cx + 3, 65, bark[0]); b.set(cx - 5, 65, bark[1]);   // 뿌리
    for (let j = 46; j < 64; j += 3) b.set(cx - 1 + ((j / 3) & 1), j, bark[0]);   // 껍질 결
    const lv = ramp(kind === "birch" ? "#6f9a3a" : "#3f7a35", 5);
    const blobs = [[0, -22, 16, 13], [-11, -14, 11, 9], [11, -14, 11, 9], [-6, -30, 10, 8], [7, -29, 10, 8], [0, -10, 13, 8]];
    for (const [dx, dy, rx, ry] of blobs) b.ball(cx + dx + (r() - 0.5) * 3, 50 + dy, rx, ry, lv, { bias: -0.05 });
    // 잎 덩어리 결: 작은 반달 잎뭉치
    for (let k = 0; k < 60; k++) { const x = cx + (r() - 0.5) * 40, y = 16 + r() * 34; const c = b.get(x, y); if (c === -1) continue; const lit = (x - cx) < 4 && y < 36; b.set(x, y, lit ? lv[4] : lv[1]); b.set(x + 1, y, lit ? lv[3] : lv[1]); b.set(x - 1, y + 1, lit ? lv[3] : lv[0]); }
    return b.outline(0.55);
  }
  function bush(seed, berry) {
    const b = new Buf(22, 14), lv = ramp("#477f36", 4), r = rng(seed);
    b.ball(11, 8, 9, 5.5, lv); b.ball(6, 7, 5, 4, lv); b.ball(15, 6, 5, 4, lv);
    if (berry) for (let k = 0; k < 6; k++) { const x = 3 + r() * 16, y = 4 + r() * 7; if (b.get(x, y) !== -1) { b.set(x, y, C("#8a3fb0")); b.set(x - 1, y - 1, C("#c88ae0")); } }
    return b.outline(0.55);
  }
  function rock(seed, w = 12, h = 8) {
    const b = new Buf(w + 2, h + 2), rp = ramp("#9a948a", 4);
    b.ball((w + 2) / 2, (h + 2) / 2 + 0.5, w / 2, h / 2, rp);
    for (let x = 2; x < w; x++) if (hash(x, seed) < 0.3) b.shade(x, h / 2 + 2, 0.25);
    return b.outline(0.55);
  }
  // ── 움막: 통나무 벽 위에 결이 보이는 이엉 고깔 ──
  function hut() {
    const b = new Buf(52, 50), cx = 26, wall = ramp("#8a6038", 4), th = ramp("#c9a058", 5);
    for (let i = -16; i <= 16; i++) { const h = 14; for (let j = 0; j < h; j++) { const n = i / 16, l = 0.6 - n * 0.45; const c = wall[Math.max(0, Math.min(3, Math.round(l * 3.6 + dith(i, j) - 0.5)))]; b.set(cx + i, 33 + j, (i + 16) % 5 === 0 ? dark(c, 0.35) : c); } }
    b.rect(cx - 4, 37, 8, 10, (x, y, i, j) => j < 2 && (i === 0 || i === 7) ? -1 : (i === 0 || i === 7 ? C("#3a2414") : C("#1e130c")));   // 문
    b.rect(cx - 5, 36, 10, 1, C("#5a3a20"));
    for (let j = 0; j < 30; j++) { const w = 3 + j * 0.72; for (let i = -Math.ceil(w); i <= Math.ceil(w); i++) { if (Math.abs(i) > w) continue; const n = i / (w + 0.5), stripe = ((i * 3 + j * 1) % 4 === 0) ? -0.25 : 0, l = 0.62 - n * 0.5 + stripe - (j > 26 ? 0.25 : 0); b.set(cx + i, 6 + j, th[Math.max(0, Math.min(4, Math.round(l * 4.6 + dith(i, j) - 0.5)))]); } }
    for (let i = -24; i <= 24; i += 2) b.set(cx + i, 36 + (hash(i, 9) < 0.5 ? 1 : 0), th[1]);   // 처마 끝 삐져나온 짚
    b.line(cx - 1, 2, cx - 3, 7, C("#6b4a2a")); b.line(cx + 1, 2, cx + 3, 7, C("#6b4a2a"));   // 꼭대기 장대
    return b.outline(0.6);
  }
  // ── 부서진 지하철 칸 (3/4 시점: 지붕 띠 + 옆면, 풀에 반쯤 묻힘, 깨진 창) ──
  function train() {
    const b = new Buf(150, 46), body = ramp("#b8bec4", 4), roof = ramp("#d8dce0", 3);
    for (let x = 4; x < 146; x++) for (let y = 4; y < 12; y++) { const n = (y - 4) / 8; b.set(x, y, roof[n < 0.3 ? 2 : n < 0.75 ? 1 : 0]); }
    for (let x = 2; x < 148; x++) for (let y = 12; y < 40; y++) { const l = 0.7 - (y - 12) / 28 * 0.5; b.set(x, y, body[Math.max(0, Math.min(3, Math.round(l * 3.6 + dith(x, y) - 0.5)))]); }
    b.rect(2, 30, 146, 3, (x, y, i, j) => j === 0 ? C("#4fc05a") : C("#2f8a3a"));   // 초록 띠
    for (let k = 0; k < 6; k++) { const wx = 8 + k * 23; b.rect(wx, 15, 15, 11, (x, y, i, j) => (i === 0 || j === 0) ? C("#2a3238") : (i + j) % 7 === 0 ? C("#a8cadc") : mix(C("#3a5462"), C("#6a8a9a"), j / 11)); if (k === 2 || k === 4) for (let q = 0; q < 14; q++) b.set(wx + 3 + (q * 5) % 11, 17 + (q * 3) % 8, C("#1a2228")); }   // 창(몇 개는 깨짐)
    for (const dx of [54, 102]) b.rect(dx - 2, 13, 3, 25, C("#8a9298"));   // 문 틈
    b.line(30, 12, 38, 26, C("#6a7278")); b.line(38, 26, 35, 34, C("#6a7278")); b.line(118, 14, 112, 30, C("#6a7278"));   // 금
    for (let x = 2; x < 148; x++) for (let y = 36; y < 46; y++) b.d[y * b.w + x] = -1;
    const gg = ramp("#5a8a38", 4); for (let x = 0; x < 150; x++) { const hgt = 4 + Math.round(vnoise(x * 0.25, 1, 4) * 6); for (let j = 0; j < hgt; j++) { const yy = 41 - j; if ((x + j) % 3 === 0 && j === hgt - 1) continue; b.d[yy * b.w + x] = gg[Math.min(3, Math.floor(j / hgt * 3.5 + ((x * 7 + j) % 3 === 0 ? 0.6 : 0)))]; } }   // 풀에 묻힘
    for (let k = 0; k < 40; k++) { const x = 3 + (k * 37) % 144, y0 = 6 + (k * 13) % 20; if (k % 3 === 0) for (let j = 0; j < 6; j++) b.set(x + (j % 2), y0 + j, j % 2 ? C("#3f7a35") : C("#5a9a42")); }   // 덩굴
    return b.outline(0.6);
  }
  function drying() {
    const b = new Buf(30, 24), w = C("#7a5230");
    b.line(2, 23, 4, 2, w); b.line(27, 23, 25, 2, w); b.line(3, 4, 26, 4, C("#9a6a3a"));
    for (let k = 0; k < 4; k++) { const x = 7 + k * 5; b.line(x, 5, x, 7, C("#c8b890")); const f = ramp("#8aa0b0", 3); for (let j = 0; j < 8; j++) for (let i = -1; i <= 1; i++) if (Math.abs(i) <= (j < 6 ? 1 : 0)) b.set(x + i, 8 + j, f[i < 0 ? 2 : i === 0 ? 1 : 0]); b.set(x - 1, 16, f[0]); b.set(x + 1, 16, f[0]); }
    return b.outline(0.55);
  }

  // ── 장면 ──
  function sampleScene(W, H) {
    const ground = new Buf(W, H), water = new Uint8Array(W * H), r = rng(7);
    const gr = ramp("#6a9a3e", 5), dirt = ramp("#a88a5a", 4), sand = ramp("#d6c08a", 3), wt = ramp("#3f7f9a", 4);
    const riverY = (x) => 30 + Math.sin(x * 0.018) * 10 + Math.sin(x * 0.05) * 3;
    const pathD = (x, y) => { const px = 205 + Math.sin(y * 0.03) * 22 - (225 - y) * 0.05; return Math.abs(x - px) - (9 + Math.sin(y * 0.2) * 1.5); };
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
      const ry = riverY(x), dw = y - ry;
      if (Math.abs(dw) < 11) { water[y * W + x] = 1; const deep = 1 - Math.abs(dw) / 11; ground.set(x, y, wt[Math.min(3, Math.round(deep * 2.6 + dith(x, y) * 0.8))]); continue; }
      if (Math.abs(dw) < 14 + fbm(x * 0.1, y * 0.1, 3) * 3) { ground.set(x, y, sand[Math.round(fbm(x * 0.3, y * 0.3, 4) * 2.2 + dith(x, y) * 0.6)]); continue; }
      const pd = pathD(x, y) + (fbm(x * 0.2, y * 0.2, 5) - 0.5) * 6;
      const fire = Math.hypot((x - 205) / 34, (y - 150) / 22) - 1 + (fbm(x * 0.15, y * 0.15, 6) - 0.5) * 0.5;
      if (pd < 0 || fire < 0) { const n = fbm(x * 0.12, y * 0.12, 8); ground.set(x, y, dirt[Math.max(0, Math.min(3, Math.round(n * 3.4 + (dith(x, y) - 0.5) * 0.4 - 0.2)))]); if (hash(x, y, 9) < 0.012) { ground.set(x, y, C("#cdbf9e")); ground.set(x + 1, y, C("#8a7a5a")); } continue; }
      const n = fbm(x * 0.05, y * 0.05, 1) * 0.7 + fbm(x * 0.25, y * 0.25, 2) * 0.3;
      ground.set(x, y, gr[Math.max(1, Math.min(4, Math.round(n * 3.6 + (dith(x, y) - 0.5) * 0.35)))]);
    }
    // 풀잎 다발·꽃
    for (let k = 0; k < 900; k++) { const x = r() * W | 0, y = r() * H | 0, c = ground.get(x, y); if (c === -1 || water[y * W + x] || pathD(x, y) < 2) continue; if (Math.hypot((x - 205) / 34, (y - 150) / 22) < 1.1) continue; if (r() < 0.07) { const fc = [C("#f2d04a"), C("#f6f2ea"), C("#d86a8a"), C("#9a7ad8")][k % 4]; ground.set(x, y, fc); ground.set(x, y + 1, gr[0]); continue; } ground.set(x, y, gr[4]); ground.set(x - 1, y + 1, gr[3]); ground.set(x + 1, y + 1, gr[3]); ground.set(x, y + 1, gr[1]); }
    // 갈대
    for (let k = 0; k < 70; k++) { const x = r() * W | 0, y = Math.round(riverY(x) + (r() < 0.5 ? -13 : 12)); for (let j = 0; j < 5; j++) ground.set(x + (j > 3 ? 1 : 0), y - j, j > 3 ? C("#8a6a3a") : C("#6a8a3a")); }

    const objs = [];
    const add = (buf, x, y, extra) => objs.push(Object.assign({ buf, x: Math.round(x - buf.w / 2), y: Math.round(y - buf.h), foot: y }, extra || {}));
    add(train(), 95, 112);
    add(hut(), 300, 128);
    add(drying(), 340, 134);
    // 나무 테두리
    const trees = [[18, 96, "oak"], [372, 92, "pine"], [392, 120, "oak"], [8, 170, "pine"], [30, 225, "oak"], [372, 225, "oak"], [395, 190, "pine"], [250, 98, "pine"], [130, 226, "pine"], [300, 230, "oak"]];
    trees.forEach(([x, y, k], i) => add(tree(i + 3, k), x, y));
    [[60, 140, 1], [150, 120, 0], [262, 120, 1], [330, 175, 0], [90, 190, 0], [250, 200, 1]].forEach(([x, y, b2], i) => add(bush(i + 11, b2), x, y));
    [[120, 160, 10, 7], [280, 165, 8, 6], [175, 98, 12, 8], [60, 112, 9, 6]].forEach(([x, y, w, h], i) => add(rock(i, w, h), x, y));
    // 사람 여섯: 모닥불 둘레
    const people = [
      { job: "office", skin: SKIN[0], hair: HAIR[0], hairStyle: "spiky", shirt: "#2d3a52", pants: "#26304a", shoes: "#4a2e1c", x: 176, y: 146 },
      { job: "nurse", skin: SKIN[1], hair: HAIR[1], hairStyle: "ponytail", shirt: "#7fbdd0", pants: "#6aa6ba", shoes: "#e8e4dc", x: 236, y: 144 },
      { job: "chef", skin: SKIN[2], hair: HAIR[3], hairStyle: "short", beard: true, shirt: "#f0ece2", pants: "#3a3a48", shoes: "#3a2a20", x: 186, y: 172 },
      { job: "pe", skin: SKIN[1], hair: HAIR[3], hairStyle: "sporty", shirt: "#3f8a4e", pants: "#3f8a4e", shoes: "#e8e4dc", x: 226, y: 174 },
      { job: "student", skin: SKIN[0], hair: HAIR[2], hairStyle: "curly", shirt: "#7a5b9a", pants: "#6b6448", shoes: "#d8d4cc", x: 150, y: 160 },
      { job: "native", skin: SKIN[3], hair: HAIR[0], hairStyle: "bob", shirt: "#8a6038", pants: "#6a4a2a", shoes: "#5a3a22", x: 262, y: 162 },
    ];
    for (const p of people) objs.push({ person: p, frames: [person(Object.assign({}, p, { step: 0 })), person(Object.assign({}, p, { step: 1 })), person(Object.assign({}, p, { face: "back" }))], x: p.x, y: p.y, foot: p.y });
    return { W, H, ground, water, objs, riverY };
  }

  let outCv = null, outCtx = null, outImg = null;
  function renderScene(sc, t) {
    const { W, H } = sc;
    if (!outCv) { outCv = document.createElement("canvas"); outCv.width = W; outCv.height = H; outCtx = outCv.getContext("2d"); outImg = outCtx.createImageData(W, H); }
    const f = new Buf(W, H); f.d.set(sc.ground.d);
    // 물결 반짝임
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) if (sc.water[y * W + x]) { const v = Math.sin(x * 0.35 + t * 2.2 + Math.sin(y * 0.6) * 2) + Math.sin(x * 0.11 - t * 1.3 + y * 0.4); if (v > 1.55) f.set(x, y, C("#cfeaf0")); else if (v > 1.25) f.set(x, y, C("#7ab8cc")); }
    // 그림자 (발밑 타원)
    const shadow = (cx, cy, rx, ry) => { for (let y = -ry; y <= ry; y++) for (let x = -rx; x <= rx; x++) if ((x * x) / (rx * rx) + (y * y) / (ry * ry) <= 1) f.shade(cx + x, cy + y, 0.32, C("#1a2a10")); };
    const list = sc.objs.slice().sort((a, b) => a.foot - b.foot);
    // 모닥불
    const fx = 205, fy = 152;
    for (const o of list) {
      if (o.person) {
        const bob = Math.floor((t * 1.6 + o.x) % 2) ? 0 : 1, fr = o.frames[0];
        shadow(o.x, o.foot - 1, 6, 2);
        f.blit(fr, o.x - 12, o.foot - 40 + bob);
      } else {
        if (o.buf.w > 40) shadow(o.x + o.buf.w / 2, o.foot - 2, Math.round(o.buf.w * 0.4), 4); else shadow(o.x + o.buf.w / 2, o.foot - 1, Math.round(o.buf.w * 0.45), 2);
        f.blit(o.buf, o.x, o.y);
      }
      if (o.foot > fy && !o.fireDone) { /* 불은 아래에서 그린다 */ }
    }
    // 불: 돌 둘레, 장작, 일렁이는 불꽃, 연기
    const stones = ramp("#8a847a", 3);
    for (let k = 0; k < 10; k++) { const a = k / 10 * Math.PI * 2, x = fx + Math.cos(a) * 9, y = fy + Math.sin(a) * 4.5; for (let j = -1; j <= 1; j++) for (let i = -2; i <= 1; i++) f.set(x + i, y + j, stones[j < 0 ? 2 : j === 0 ? 1 : 0]); }
    f.line(fx - 6, fy + 1, fx + 5, fy - 2, C("#5a3a20")); f.line(fx - 5, fy - 2, fx + 6, fy + 1, C("#6b4a2a"));
    const fl = [C("#c8341a"), C("#f0701e"), C("#ffb63a"), C("#fff0a0")];
    for (let y = 0; y < 16; y++) for (let x = -6; x <= 6; x++) { const w = 6 * (1 - y / 16) * (0.8 + 0.25 * Math.sin(t * 9 + y * 0.8 + x)); if (Math.abs(x) > w) continue; const heat = 1 - Math.abs(x) / (w + 0.01) * 0.6 - y / 22 + Math.sin(t * 12 + x * 2 + y) * 0.12; f.set(fx + x, fy - 1 - y, fl[Math.max(0, Math.min(3, Math.floor(heat * 3.6 + dith(x, y) * 0.6)))]); }
    for (let k = 0; k < 5; k++) { const ph = (t * 0.35 + k / 5) % 1, x = fx + Math.sin(ph * 6 + k) * 4 + ph * 10, y = fy - 18 - ph * 40, rr = 1 + ph * 3; for (let j = -rr; j <= rr; j++) for (let i = -rr; i <= rr; i++) if (i * i + j * j <= rr * rr && dith(i + k, j) < 0.7 - ph * 0.6) f.shade(x + i, y + j, 0.35, C("#d8d4cc")); }
    // 불빛: 둘레를 따뜻하게
    for (let y = fy - 50; y < fy + 40; y++) for (let x = fx - 70; x < fx + 70; x++) { const d = Math.hypot((x - fx) / 70, (y - fy) / 45); if (d < 1) f.shade(x, y, (1 - d) * 0.18 * (0.9 + 0.1 * Math.sin(t * 7)), C("#ffb050")); }
    // 해질녘 색: 화면 가장자리를 살짝 어둡게
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) { const v = Math.hypot((x - W / 2) / (W / 2), (y - H / 2) / (H / 2)); if (v > 0.75) f.shade(x, y, (v - 0.75) * 0.5, C("#20142a")); }
    const d = outImg.data;
    for (let i = 0; i < W * H; i++) { const c = f.d[i] === -1 ? 0 : f.d[i]; d[i * 4] = R(c); d[i * 4 + 1] = G(c); d[i * 4 + 2] = B(c); d[i * 4 + 3] = 255; }
    outCtx.putImageData(outImg, 0, 0);
    return outCv;
  }

  return { C, ramp, mix, dark, lite, Buf, person, tree, bush, rock, hut, train, drying, sampleScene, renderScene, SKIN, HAIR };
})();
