"use strict";
// ── 손그림 그림 파일 갈아 끼우기 ─────────────────────────────
// art/manifest.json 에 적힌 그림 파일이 있으면, 코드로 그리던 같은 이름의 그림(cachedSprite 키) 대신 그 파일을 쓴다.
// 파일이 없거나 아직 안 받아졌으면 지금처럼 코드로 그린다 (그래서 그림을 하나씩 바꿔 넣어도 게임이 깨지지 않는다).
//
// manifest.json 예:
//   { "tree0": { "src": "trees/oak.webp", "w": 4.5, "h": 7.5, "ox": 2.25, "oy": 7.2 } }
//   w, h  : 그림이 땅 위에서 차지하는 크기 (미터)
//   ox, oy: 그림 왼쪽 위에서 발밑(기준점)까지 거리 (미터). 빠지면 아래 가운데.
// 주소에 ?art=0 을 붙이면 그림 파일을 끄고 코드 그림만 본다 (전후 비교용).
const ART = { list: {}, img: {}, ready: false, off: /[?&]art=0\b/.test(location.search),
  base: (document.currentScript && document.currentScript.src || "").replace(/js\/art\/atlas\.js.*$/, "art/") || "art/" };

function artLoad() {
  if (ART.off) return;
  fetch(ART.base + "manifest.json", { cache: "no-cache" }).then((r) => (r.ok ? r.json() : {})).then((m) => {
    ART.list = m || {};
    for (const [key, a] of Object.entries(ART.list)) {
      if (!a || !a.src || key.startsWith("_")) continue;
      const im = new Image();
      im.decoding = "async";
      im.onload = () => {
        ART.img[key] = im; spriteCache.clear();
        if (key.startsWith("icon:") && typeof iconCache !== "undefined") { iconCache.clear(); iconCanvasCache.clear(); if (typeof lastHud !== "undefined") lastHud = ""; }
      };
      im.src = ART.base + a.src;
    }
    ART.ready = true;
  }).catch(() => {});
}

// cachedSprite 가 부른다: 그림 파일이 있으면 그것으로 칠하고 true
function artPaint(key, g, sc, wM, hM, oxM, oyM) {
  const im = ART.img[key];
  if (!im) return null;
  const a = ART.list[key];
  const w = a.w || wM, h = a.h || hM, ox = a.ox != null ? a.ox : w / 2, oy = a.oy != null ? a.oy : h;
  if (a.shadow !== 0) groundShadow(g, 0, 0, sc * w * (a.shadow || 0.36), sc * w * (a.shadow || 0.36) * 0.32);
  g.drawImage(im, -ox * sc, -oy * sc, w * sc, h * sc);
  return { w, h, ox, oy };
}

// 서 있는 그림 하나를 바로 그린다 (캐시 없이, 움직이는 것용). 없으면 false
function artDraw(key, x, y, sc, alpha = 1, flip = false) {
  const im = ART.img[key];
  if (!im) return false;
  const a = ART.list[key], w = a.w, h = a.h, ox = a.ox != null ? a.ox : w / 2, oy = a.oy != null ? a.oy : h;
  if (alpha < 1) ctx.globalAlpha = alpha;
  if (flip) { ctx.save(); ctx.translate(x, y); ctx.scale(-1, 1); ctx.drawImage(im, -ox * sc, -oy * sc, w * sc, h * sc); ctx.restore(); }
  else ctx.drawImage(im, x - ox * sc, y - oy * sc, w * sc, h * sc);
  if (alpha < 1) ctx.globalAlpha = 1;
  return true;
}
function artHas(key) { return !!ART.img[key]; }

artLoad();
