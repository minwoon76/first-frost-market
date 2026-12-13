// 선사시대 · 첫날 밤 — 브라우저 화면
// 서버가 모든 판정을 한다. 이 파일은 그리기, 입력, 소리만 맡는다.
"use strict";

const $ = (id) => document.getElementById(id);
const cv = $("cv");
const ctx = cv.getContext("2d");
const TAU = Math.PI * 2;
const clamp = (v, a, b) => (v < a ? a : v > b ? b : v);
const lerp = (a, b, t) => a + (b - a) * t;
const dist = (ax, ay, bx, by) => Math.hypot(ax - bx, ay - by);
const isTouch = matchMedia("(pointer: coarse)").matches;
if (isTouch) document.body.classList.add("touch");

const TERRAIN = { w: 0, g: 1, f: 2, r: 3, m: 4, c: 5 };

// ── 상태 ─────────────────────────────────────────
const S = {
  ws: null, token: localStorage.getItem("seonsa.token") || "", you: null, world: null,
  grid: null, GN: 0, cell: 2, res: new Map(), buckets: new Map(), wreck: null,
  snaps: [], me: null, fires: [], graves: [], tigers: [], people: [],
  pos: null, input: { x: 0, y: 0, run: false }, lastInputSent: 0, sentInput: "",
  playing: false, joined: false, pendingNew: false, mem: [], log: [], selItem: null,
  job: localStorage.getItem("seonsa.job") || "회사원", name: localStorage.getItem("seonsa.name") || "",
  bubbles: new Map(), particles: [], deathShown: false, waitingTrain: false, flash: 0, shake: 0,
  firstNight: true, scale: 16, connectedOnce: false, fx: [],
  animals: [], structs: [], villages: [], wx: { w: "clear", flood: 0, season: "여름" }, memories: [], records: null, rain: [],
};
let recipes = {}, itemInfo = {}, jobs = {}, prices = {}, market = { price_mult: 1, specialty_mult: 1.5 }, foods = ["열매", "초코바", "구운 고기", "고기 국"], foodRisky = [], foodVal = { "열매": 12, "초코바": 35, "구운 고기": 35, "고기 국": 60, "생고기": 10 }, dayHunger = 125;

// ── 강 모양 (서버와 같은 식) ──────────────────────
const riverX = (y) => 610 + 110 * Math.sin(y / 190) + 35 * Math.sin(y / 61 + 1.3);
const riverW = (y) => 18 + 7 * Math.sin(y / 95 + 0.4);
function hash(x, y) {
  let h = (Math.imul(x | 0, 374761393) + Math.imul(y | 0, 668265263)) | 0;
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  return ((h ^ (h >>> 16)) >>> 0) / 4294967295;
}

window.__seonsa = S; // 디버그·자동 시험용
