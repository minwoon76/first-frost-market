"use strict";
// ── 화면 전환 ──────────────────────────────────
function show(id) {
  for (const s of document.querySelectorAll(".screen")) s.classList.toggle("show", s.id === id);
}
function typeLines(el, lines, gap, done) {
  el.innerHTML = "";
  const spans = lines.map((l) => { const s = document.createElement("span"); s.textContent = l; el.appendChild(s); return s; });
  let i = 0, timer = null, finished = false;
  const next = () => {
    if (i < spans.length) { spans[i++].classList.add("on"); timer = setTimeout(next, gap); }
    else { finished = true; timer = setTimeout(() => done && done(), 1600); }
  };
  next();
  return () => { clearTimeout(timer); if (!finished) { spans.forEach((s) => s.classList.add("on")); i = spans.length; finished = true; timer = setTimeout(() => done && done(), 500); } else { done && done(); done = null; } };
}

const INTRO = [
  "오전 7시 42분. 2호선, 사람으로 꽉 찬 칸.",
  "어젯밤도 야근이었다. 손잡이를 잡은 채 눈을 감았다.",
  "끼이이이익—",
  "몸이 붕 떴고, 모든 게 하얘졌다.",
  "...",
  "물소리. 풀냄새. 차가운 흙.",
];

function buildJobs(el, onPick, small) {
  el.innerHTML = "";
  const names = Object.keys(jobs).length ? Object.keys(jobs) : ["회사원", "간호사", "요리사", "체육교사", "공대생"];
  names.forEach((j, i) => {
    const info = jobs[j] || DEFAULT_JOBS[j];
    const d = document.createElement("div");
    d.className = "job" + (j === S.job ? " sel" : "");
    d.tabIndex = 0; d.setAttribute("role", "button");
    d.innerHTML = `<canvas></canvas><b>${j}</b><p>${info.talent}<br><span class="pk">주머니: ${info.pocket}</span></p>`;
    const pick = () => { S.job = j; for (const x of el.children) x.classList.remove("sel"); d.classList.add("sel"); onPick && onPick(j); };
    d.onclick = pick; d.onkeydown = (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); pick(); } };
    el.appendChild(d);
    requestAnimationFrame(() => paintPortrait(d.querySelector("canvas"), info.color, i + 1));
  });
}
const DEFAULT_JOBS = {
  "회사원": { color: "#2d3a4f", talent: "야근으로 단련돼 추위를 조금 더 버틴다", pocket: "휴대폰(배터리 3%), 사원증" },
  "간호사": { color: "#7fb7c9", talent: "쓰러진 사람을 두 배 빨리 일으킨다", pocket: "반창고 2장" },
  "요리사": { color: "#e8e2d4", talent: "열매를 먹어도 배가 더 부르다", pocket: "라이터(가스 조금)" },
  "체육교사": { color: "#3f7a4a", talent: "더 빠르고 오래 달린다", pocket: "호루라기" },
  "공대생": { color: "#7a5b8c", talent: "활비비(나무 비벼 불 피우기)를 기억한다", pocket: "볼펜" },
};
const RANDOM_NAMES = ["김민준", "이서연", "박지훈", "최수빈", "정현우", "강지민", "조영숙", "윤정호", "장미경", "임상철", "한은지", "오동현"];

// 순서: 출근하기 → 누구였나 고르기 → 열차 안 (사고는 딱 한 번) → 강가에서 눈뜸.
// 예전엔 사고 장면 → 고르기 → 열차 기다림에서 사고가 또 나서 두 번 났다 (2026-12-16 사장님 지적).
$("btnStart").onclick = () => { Snd.init(); show("setup"); };
function playIntro() {
  S.introPlaying = true; S.firstBoard = true;
  introLastStage = -1;
  show("intro");
  const finish = () => {
    if (!S.introPlaying) return;
    S.introPlaying = false;
    Snd.stopTrain && Snd.stopTrain();
    if (S.me && S.me.alive && !S.me.waiting) { startPlaying(false); return; }
    show("black"); $("black").classList.remove("train");
    typeLines($("blackText"), ["...", "누군가 어깨를 흔든다."], 900);
  };
  const skip = typeLines($("introText"), INTRO, 1700, finish);
  $("intro").onclick = () => skip();
  Snd.intro && Snd.intro();
}
if (S.token) {   // 다시 온 사람: 이어서 하기가 큰 단추 (재미 시험: 큰 "출근하기"를 누르면 새 사람이 되어 집·가방을 잃는다)
  const c = $("btnContinue"), st = $("btnStart");
  c.classList.remove("hidden", "ghost"); c.classList.add("big");
  st.classList.remove("big"); st.classList.add("ghost"); st.textContent = "새 사람으로 출근하기";
  st.parentNode.insertBefore(c, st);
}
$("btnContinue").onclick = () => { Snd.init(); S.pendingNew = false; S.resuming = true; connect(); show("black"); $("blackText").textContent = "다시 그 강가로..."; };
$("nameInput").value = S.name || RANDOM_NAMES[Math.random() * RANDOM_NAMES.length | 0];
buildJobs($("jobs"));
$("btnBoard").onclick = () => {
  S.name = $("nameInput").value.trim() || RANDOM_NAMES[0];
  localStorage.setItem("seonsa.name", S.name); localStorage.setItem("seonsa.job", S.job);
  S.pendingNew = true;
  connect();      // 열차 안 장면이 도는 동안 서버에서는 새 사람이 열차를 기다린다
  playIntro();
};
