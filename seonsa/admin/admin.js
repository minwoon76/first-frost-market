"use strict";
// 선사시대 운영실 화면. 서버 /admin/api/* 와 이야기한다. 라이브러리 없이 동작.

const $ = (id) => document.getElementById(id);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const fmt = (v) => (typeof v === "number" ? (Number.isInteger(v) ? String(v) : String(+v.toFixed(4))) : JSON.stringify(v));

const S = { cfg: null, pending: {}, table: "recipes", entry: null, draft: null, timer: null };

const TABLE_NAMES = { recipes: "제작", items: "물건", jobs: "직업", animals: "동물", resources: "채집 자원", world: "세계" };
const FIELD = {
  desc: "설명", fuel: ["땔감", "불에 넣으면 타는 초"], food: "음식 효과", hunger: ["배부름", "먹으면 차는 양"], warmth: ["체온", "먹으면 오르는 양"],
  sick_chance: ["배탈 확률", "0~1"], sick_damage: "배탈 피해", sick_cause: "배탈 사인", sick_msg: "배탈 문구", msg: "먹을 때 문구",
  heal: ["체력 회복", "쓰면 차는 체력"], counts_as: ["대신 쓰는 재료", "이 물건으로 대신할 재료 이름"],
  need: ["재료", "물건 이름과 개수"], tools: ["도구", "있어야 하고 닳지 않음"], time: ["시간", "초"], yield: ["나오는 개수", ""],
  hint: "힌트 문구", fail: "실패 문구", place: ["짓는 것", "fire/shelter/store/flag"], invent: ["발명", "기억·배움이 있어야 만듦"],
  after: ["먼저 알아야 할 발명", ""], job: ["이 직업만", ""], stage: ["개발 단계", ""],
  clothes: "옷차림", color: "색", pocket: ["주머니", "처음 가진 현대 물건"], talent: "재능 설명", memories: ["발명 기억", "쉼표로 구분"],
  perks: ["재능 값", "밸런스 값을 이 직업만 다르게"], food_bonus: ["음식 보너스", "음식별 배부름 추가"],
  hp: "체력", speed: ["도망 속도", "m/초"], notice_walk: ["걷는 사람 알아채는 거리", "m"], notice_run: ["뛰는 사람 알아채는 거리", "m"],
  meat: "고기", hide: "가죽", pop: ["사는 수", "골짜기 전체"], name: "이름",
  item: "얻는 물건", max: ["한 자리 최대량", ""], regrow: ["다시 자라는 시간", "초"], label: "이름",
};

// ── 서버와 이야기 ──
async function api(path, body) {
  const opt = body === undefined ? {} : { method: "POST", headers: { "Content-Type": "application/json", "X-Admin": "1" }, body: JSON.stringify(body) };
  const r = await fetch("api/" + path, { credentials: "same-origin", ...opt });
  let data = {};
  try { data = await r.json(); } catch (e) { /* 빈 응답 */ }
  if (r.status === 401 && path !== "login") { showLogin(); throw new Error("로그인이 필요합니다"); }
  if (!r.ok) throw new Error(data.error || `오류 ${r.status}`);
  return data;
}
function toast(msg, bad) {
  const t = document.createElement("div");
  t.className = "toast" + (bad ? " bad" : "");
  t.textContent = msg;
  $("toasts").appendChild(t);
  setTimeout(() => t.remove(), bad ? 7000 : 3500);
}
function ask(text) {
  return new Promise((res) => {
    $("modalText").textContent = text;
    $("modal").hidden = false;
    const done = (v) => { $("modal").hidden = true; $("modalYes").onclick = $("modalNo").onclick = null; res(v); };
    $("modalYes").onclick = () => done(true);
    $("modalNo").onclick = () => done(false);
  });
}

// ── 로그인 ──
function showLogin() { $("app").hidden = true; $("login").hidden = false; $("pw").focus(); clearInterval(S.timer); }
$("loginForm").onsubmit = async (e) => {
  e.preventDefault();
  $("loginErr").textContent = "";
  try {
    const r = await api("login", { password: $("pw").value });
    $("pw").value = "";
    $("pwWarn").hidden = !r.default_password;
    start();
  } catch (err) { $("loginErr").textContent = err.message; }
};
$("logout").onclick = async () => { await api("logout", {}).catch(() => {}); showLogin(); };

// ── 탭 ──
function route() {
  const tab = (location.hash || "#status").slice(1);
  for (const a of document.querySelectorAll("#tabs a")) a.classList.toggle("on", a.dataset.tab === tab);
  for (const s of document.querySelectorAll(".tab")) s.hidden = s.id !== "tab-" + tab;
  if (tab === "history") loadHistory();
  if (tab === "status") { loadState(); loadMetrics(); }
}
window.addEventListener("hashchange", route);

async function start() {
  $("login").hidden = true;
  $("app").hidden = false;
  await loadConfig();
  route();
  clearInterval(S.timer);
  S.timer = setInterval(() => { if (!document.hidden && !$("tab-status").hidden) loadState(); }, 3000);
}

// ── 현황 ──
const WEATHER = { clear: "맑음", cloudy: "흐림", rain: "비", storm: "폭우" };
const ROLE = { keeper: "AI 불지기", thief: "AI 밤도둑", explorer: "AI 탐험가", timid: "AI 겁쟁이" };
function clock(sec) { const m = Math.floor(sec / 60); return m >= 60 ? `${Math.floor(m / 60)}시간 ${m % 60}분` : `${m}분 ${sec % 60}초`; }
async function loadState() {
  let st;
  try { st = await api("state"); $("liveDot").className = "dot on"; } catch (e) { $("liveDot").className = "dot off"; return; }
  const humans = st.people.filter((p) => !p.bot && p.online && p.alive).length;
  const animals = Object.entries(st.animals).map(([k, n]) => `${{ rabbit: "토끼", deer: "사슴" }[k] || k} ${n}`).join(", ");
  const cards = [
    ["접속한 사람", `${st.online}`, `최대 ${st.max_players}명 · 지금 살아 있는 사람 ${humans}`],
    ["세계", `${st.day}일째`, `${st.season} · ${WEATHER[st.weather] || st.weather}${st.flood > 0.5 ? ` · 강 ${st.flood}m 넘침` : ""}`],
    [st.night ? "밤" : "낮", st.night ? "🌙" : "☀️", st.started ? (st.night ? "새벽까지 버티는 중" : `해 질 때까지 ${clock(st.until_dusk)}`) : "첫 사람을 기다리는 중"],
    ["타는 불", `${st.fires}`, `모닥불 자리 ${st.fire_spots}`],
    ["호랑이", `${st.tigers.length}`, st.tigers.map((t) => t[2]).join(", ") || "굴에서 자는 중"],
    ["동물", `${Object.values(st.animals).reduce((a, b) => a + b, 0)}`, animals],
    ["마을·건물", `${st.villages.length} / ${st.structs}`, st.villages.map((v) => v[0]).join(", ")],
    ["서버", clock(st.uptime), `밸런스 v${st.config_version}`],
  ];
  $("stats").innerHTML = cards.map(([k, v, s]) => `<div class="stat"><div class="k">${esc(k)}</div><div class="v">${esc(v)}</div><div class="s">${esc(s)}</div></div>`).join("");
  const rows = st.people.slice().sort((a, b) => (a.bot ? 1 : 0) - (b.bot ? 1 : 0) || b.lived - a.lived);
  $("peopleCount").textContent = `${rows.length}명`;
  $("people").innerHTML = `<tr><th>이름</th><th>직업</th><th>상태</th><th>체력</th><th>배부름</th><th>체온</th><th>산 시간</th><th>밤</th><th>마을</th><th>위치</th></tr>` +
    rows.map((p) => {
      const state = !p.alive ? `<span class="pill dead">죽음</span>` : p.waiting ? `<span class="pill">열차 기다림</span>` : p.downed ? `<span class="pill down">쓰러짐</span>`
        : !p.online ? `<span class="pill">접속 끊김</span>` : p.bot ? `<span class="pill bot">${esc(ROLE[p.bot] || p.bot)}</span>` : `<span class="pill">접속 중</span>`;
      return `<tr><td>${esc(p.name)}</td><td>${esc(p.job)}</td><td>${state}</td><td>${p.hp}</td><td>${p.hunger}</td><td>${p.warmth}</td><td>${clock(p.lived)}</td><td>${p.nights}</td><td>${esc(p.village || "")}</td><td>${p.x}, ${p.y}</td></tr>`;
    }).join("");
  const inv = st.inventions.map((i) => `<li>${esc(i.name)} · ${esc(i.by)}(${esc(i.job)}) · ${i.day}일째 ${esc(i.season)}</li>`).join("") || "<li class='muted'>아직 없음</li>";
  const dead = st.lives.map((l) => `<li>${esc(l.name)}(${esc(l.job)}) · ${clock(l.lived)} · ${esc(l.cause)}${l.bot ? " · AI" : ""}</li>`).join("") || "<li class='muted'>아직 없음</li>";
  $("legend").innerHTML = `<b>발명</b><ul>${inv}</ul><b>먼저 간 사람들</b><ul>${dead}</ul>`;
}
async function loadMetrics() {
  let m;
  try { m = await api("metrics"); } catch (e) { return; }
  const pct = (v, n) => (v === null ? "—" : `${v}%`) ;
  const cards = [
    ["다녀간 사람", `${m.players}`, `오늘 ${m.today}명`],
    ["다음 날 다시 옴 (D1)", pct(m.d1), m.d1_base ? `${m.d1_base}명 중` : "아직 하루가 안 지남"],
    ["7일 뒤 다시 옴 (D7)", pct(m.d7), m.d7_base ? `${m.d7_base}명 중` : "아직 7일이 안 지남"],
    ["한 번 접속 평균", m.avg_session_min === null ? "—" : `${m.avg_session_min}분`, ""],
    ["한 사람 총 플레이", m.avg_play_min === null ? "—" : `${m.avg_play_min}분`, "평균"],
    ["첫 캐릭터 첫 밤 생존", pct(m.first_night_survival), m.first_night_base ? `${m.first_night_base}명 중` : "아직 죽은 사람 없음"],
    ["사람 사인", m.deaths.slice(0, 3).map((d) => `${d[0]} ${d[1]}`).join(", ") || "—", ""],
  ];
  $("metrics").innerHTML = cards.map(([k, v, s]) => `<div class="stat"><div class="k">${esc(k)}</div><div class="v">${esc(v)}</div><div class="s">${esc(s)}</div></div>`).join("");
  const days = m.daily.filter((d) => d[1] || d[2]);
  $("daily").innerHTML = days.length ? `<tr><th>날짜</th><th>접속한 사람</th><th>처음 온 사람</th></tr>` + days.reverse().map((d) => `<tr><td>${d[0]}</td><td>${d[1]}</td><td>${d[2]}</td></tr>`).join("") : "";
}
$("announceForm").onsubmit = async (e) => {
  e.preventDefault();
  const text = $("announceText").value.trim();
  if (!text) return;
  try { await api("announce", { text }); $("announceText").value = ""; toast("공지를 보냈습니다."); } catch (err) { toast(err.message, true); }
};
for (const b of document.querySelectorAll("[data-weather]")) {
  b.onclick = async () => {
    try { await api("weather", { weather: b.dataset.weather }); toast(`날씨를 ${b.textContent}(으)로 바꿨습니다.`); loadState(); } catch (err) { toast(err.message, true); }
  };
}
$("saveNow").onclick = async () => { try { await api("save", {}); toast("세계를 저장했습니다."); } catch (err) { toast(err.message, true); } };
$("restart").onclick = async () => {
  if (!(await ask("세계를 저장하고 서버를 다시 켭니다. 접속한 사람은 몇 초 끊겼다가 이어집니다. 할까요?"))) return;
  try { await api("restart", {}); toast("다시 켜는 중입니다. 10초쯤 뒤 새로 고침 하세요."); } catch (err) { toast(err.message, true); }
};

// ── 밸런스 ──
async function loadConfig() {
  S.cfg = await api("config");
  $("verBadge").textContent = "v" + S.cfg.version;
  const rs = S.cfg.needs_restart;
  $("restartWarn").hidden = !rs.length;
  if (rs.length) $("restartWarn").textContent = `다시 켜야 적용되는 값이 바뀌었습니다: ${rs.map((k) => labelOf(k)).join(", ")}. 현황 탭에서 "저장하고 서버 다시 켜기"를 누르세요.`;
  renderBalance();
  renderTableTabs();
}
function labelOf(key) {
  for (const g of S.cfg.groups) for (const it of g.items) if (it.key === key) return it.label;
  return key;
}
function itemOf(key) {
  for (const g of S.cfg.groups) for (const it of g.items) if (it.key === key) return it;
  return null;
}
function perksFor(key) {
  const out = [];
  for (const [job, j] of Object.entries(S.cfg.tables.jobs)) if (j.perks && key in j.perks) out.push(`${job} ${fmt(j.perks[key])}`);
  return out;
}
function renderBalance() {
  const q = $("balSearch").value.trim();
  const onlyChanged = $("balChanged").checked;
  const html = [];
  for (const g of S.cfg.groups) {
    const rows = [];
    for (const it of g.items) {
      const cur = it.key in S.pending ? S.pending[it.key] : S.cfg.values[it.key];
      const changed = cur !== it.default;
      if (onlyChanged && !changed && !(it.key in S.pending)) continue;
      if (q && !(it.label + it.desc + g.name + it.key).includes(q)) continue;
      const perks = perksFor(it.key);
      rows.push(`<div class="param ${it.key in S.pending ? "pending" : changed ? "changed" : ""}" data-key="${esc(it.key)}">
        <div class="info"><div class="name">${esc(it.label)}${it.live === false ? '<span class="tag restart">재시작 필요</span>' : ""}${perks.length ? `<span class="tag perk" title="직업 재능">재능: ${esc(perks.join(", "))}</span>` : ""}</div>
          ${it.desc ? `<div class="desc">${esc(it.desc)}</div>` : ""}<div class="meta">기본 ${fmt(it.default)}${it.unit ? " " + esc(it.unit) : ""} · ${fmt(it.min)}~${fmt(it.max)}</div></div>
        <div class="slider"><input type="range" min="${it.min}" max="${it.max}" step="${it.step}" value="${cur}" aria-label="${esc(it.label)}"></div>
        <input type="number" min="${it.min}" max="${it.max}" step="${it.step}" value="${cur}" aria-label="${esc(it.label)} 값">
        <button class="btn small ghost reset" ${changed || it.key in S.pending ? "" : "disabled"} title="기본값으로">기본값</button>
      </div>`);
    }
    if (rows.length) html.push(`<div class="card group"><h2>${esc(g.name)} <span class="muted small">${rows.length}개</span></h2>${rows.join("")}</div>`);
  }
  $("balGroups").innerHTML = html.join("") || `<p class="muted">맞는 값이 없습니다.</p>`;
}
function setPending(key, v) {
  const it = itemOf(key);
  if (!it) return;
  if (Number.isInteger(it.default)) v = Math.round(v);
  v = Math.min(it.max, Math.max(it.min, v));
  if (v === S.cfg.values[key]) delete S.pending[key];
  else S.pending[key] = v;
  renderPending();
}
$("balGroups").addEventListener("input", (e) => {
  const row = e.target.closest(".param");
  if (!row || !(e.target.type === "range" || e.target.type === "number")) return;
  const v = parseFloat(e.target.value);
  if (Number.isNaN(v)) return;
  const other = row.querySelector(e.target.type === "range" ? "input[type=number]" : "input[type=range]");
  other.value = v;
  setPending(row.dataset.key, v);
  row.classList.toggle("pending", row.dataset.key in S.pending);
  row.querySelector(".reset").disabled = false;
});
$("balGroups").addEventListener("click", (e) => {
  if (!e.target.classList.contains("reset")) return;
  const key = e.target.closest(".param").dataset.key;
  const it = itemOf(key);
  if (S.cfg.values[key] === it.default) delete S.pending[key];
  else S.pending[key] = it.default;
  renderPending();
  renderBalance();
});
$("balSearch").oninput = renderBalance;
$("balChanged").onchange = renderBalance;

function renderPending() {
  const keys = Object.keys(S.pending);
  $("pending").hidden = !keys.length;
  $("pendingSummary").textContent = `적용 안 한 변경 ${keys.length}개`;
  $("pendingList").innerHTML = keys.map((k) => `<li>${esc(labelOf(k))}: <span class="muted">${fmt(S.cfg.values[k])}</span> → <b>${fmt(S.pending[k])}</b></li>`).join("");
}
$("discard").onclick = () => { S.pending = {}; renderPending(); renderBalance(); };
$("apply").onclick = async () => {
  const balance = { ...S.pending };
  $("apply").disabled = true;
  try {
    const r = await api("config", { balance, memo: $("memo").value.trim() });
    S.pending = {};
    $("memo").value = "";
    S.cfg = r.config;
    renderPending();
    await loadConfig();
    toast(`v${r.version} 적용. 서버를 끄지 않고 게임에 바로 들어갔습니다.`);
  } catch (err) { toast(err.message, true); }
  $("apply").disabled = false;
};

// ── 데이터 표 ──
function renderTableTabs() {
  $("tableTabs").innerHTML = Object.entries(TABLE_NAMES).map(([t, n]) => `<button data-t="${t}" class="${t === S.table ? "on" : ""}">${n}</button>`).join("");
  renderEntryList();
  if (S.entry) renderEditor();
}
$("tableTabs").onclick = (e) => {
  const t = e.target.dataset.t;
  if (!t) return;
  S.table = t; S.entry = null; S.draft = null;
  renderTableTabs();
  $("entryEditor").innerHTML = `<p class="muted">왼쪽에서 항목을 고르세요.</p>`;
};
function renderEntryList() {
  const tab = S.cfg.tables[S.table];
  const over = new Set(S.cfg.table_overridden[S.table] || []);
  $("entryList").innerHTML = Object.keys(tab).map((name) => `<button data-n="${esc(name)}" class="${name === S.entry ? "on" : ""}"><span>${esc(name)}</span>${over.has(name) ? '<span class="cdot" title="기본값과 다름"></span>' : ""}</button>`).join("");
}
$("entryList").onclick = (e) => {
  const b = e.target.closest("button");
  if (!b) return;
  S.entry = b.dataset.n;
  S.draft = JSON.parse(JSON.stringify(S.cfg.tables[S.table][S.entry]));
  renderEntryList();
  renderEditor();
};
function fieldLabel(k) {
  const f = FIELD[k];
  if (!f) return esc(k);
  return Array.isArray(f) ? `${esc(f[0])}${f[1] ? `<small>${esc(f[1])}</small>` : ""}` : esc(f);
}
// 값 모양에 맞는 입력칸을 만든다 (숫자/글자/참거짓/이름→숫자 표/목록/묶음)
function editorFor(value, path, def) {
  const p = esc(JSON.stringify(path));
  if (typeof value === "number") return `<input type="number" step="any" data-path="${p}" data-kind="num" value="${value}">`;
  if (typeof value === "boolean") return `<label class="check"><input type="checkbox" data-path="${p}" data-kind="bool" ${value ? "checked" : ""}> 예</label>`;
  if (typeof value === "string") return value.length > 40 ? `<textarea data-path="${p}" data-kind="str">${esc(value)}</textarea>` : `<input type="text" data-path="${p}" data-kind="str" value="${esc(value)}">`;
  if (Array.isArray(value)) {
    if (value.every((x) => typeof x === "string")) return `<input type="text" data-path="${p}" data-kind="list" value="${esc(value.join(", "))}"><small class="muted">쉼표로 구분</small>`;
    return `<textarea class="code" data-path="${p}" data-kind="json">${esc(JSON.stringify(value, null, 1))}</textarea>`;
  }
  if (value && typeof value === "object") {
    const nums = Object.values(value).every((x) => typeof x === "number");
    if (nums && !["food", "perks"].includes(path[path.length - 1])) {
      const rows = Object.entries(value).map(([k, v]) => `<div class="kv"><input type="text" value="${esc(k)}" data-kv="k"><input type="number" step="any" value="${v}" data-kv="v"><button class="btn small ghost" data-kv="del" type="button">빼기</button></div>`).join("");
      return `<div data-path="${p}" data-kind="kv">${rows}<button class="btn small" data-kv="add" type="button">더하기</button></div>`;
    }
    return `<div class="nested">${Object.entries(value).map(([k, v]) => fieldRow(k, v, path.concat(k), def && typeof def === "object" ? def[k] : undefined)).join("")}</div>`;
  }
  return `<textarea class="code" data-path="${p}" data-kind="json">${esc(JSON.stringify(value))}</textarea>`;
}
function fieldRow(k, v, path, def) {
  const changed = def !== undefined && JSON.stringify(def) !== JSON.stringify(v);
  const isNew = def === undefined && path.length === 1;
  return `<div class="field ${changed || isNew ? "changed" : ""}"><div class="fname">${fieldLabel(k)}${changed ? `<small>기본: ${esc(typeof def === "object" ? JSON.stringify(def) : String(def))}</small>` : ""}</div><div>${editorFor(v, path, def)}</div></div>`;
}
function renderEditor() {
  const def = (S.cfg.defaults[S.table] || {})[S.entry];
  const over = (S.cfg.table_overridden[S.table] || []).includes(S.entry);
  const d = S.draft;
  const body = S.table === "world" && !Array.isArray(d) && typeof d !== "object" ? editorFor(d, [], def)
    : typeof d === "object" && !Array.isArray(d) ? Object.entries(d).map(([k, v]) => fieldRow(k, v, [k], def ? def[k] : undefined)).join("") : editorFor(d, [], def);
  $("entryEditor").innerHTML = `<h2><span>${esc(TABLE_NAMES[S.table])} · ${esc(S.entry)}</span>
      <span class="row" style="margin:0"><button class="btn small ghost" id="entryReset" ${over ? "" : "disabled"}>기본값으로</button><button class="btn small" id="entryJson">JSON으로 고치기</button></span></h2>
    <div id="entryFields">${body}</div>
    <div class="row" style="margin-top:14px"><input id="entryMemo" maxlength="200" placeholder="왜 바꾸나요? (이력에 남습니다)"><button class="btn primary" id="entrySave">게임에 적용</button></div>
    <p class="muted small">물건 이름은 다른 표에서 이름으로 이어져 있어 여기서는 바꾸지 않습니다. 새 항목은 저장소 data 폴더에 추가합니다.</p>`;
  $("entryJson").onclick = () => {
    readDraft();
    $("entryFields").innerHTML = `<textarea class="code" id="rawJson">${esc(JSON.stringify(S.draft, null, 2))}</textarea>`;
    $("entryJson").disabled = true;
  };
  $("entryReset").onclick = async () => {
    if (!(await ask(`${S.entry}을(를) 기본값으로 되돌릴까요?`))) return;
    await saveEntry(null, `${S.entry} 기본값으로`);
  };
  $("entrySave").onclick = async () => {
    try { readDraft(); } catch (err) { toast("JSON 모양이 틀렸습니다: " + err.message, true); return; }
    await saveEntry(S.draft, $("entryMemo").value.trim());
  };
}
function setPath(obj, path, v) {
  if (!path.length) return v;
  let o = obj;
  for (let i = 0; i < path.length - 1; i++) o = o[path[i]];
  o[path[path.length - 1]] = v;
  return obj;
}
function readDraft() {
  const raw = $("rawJson");
  if (raw) { S.draft = JSON.parse(raw.value); return; }
  let d = JSON.parse(JSON.stringify(S.draft));
  for (const el of $("entryFields").querySelectorAll("[data-path]")) {
    const path = JSON.parse(el.dataset.path);
    let v;
    switch (el.dataset.kind) {
      case "num": v = parseFloat(el.value); if (Number.isNaN(v)) throw new Error("숫자 칸이 비었습니다"); break;
      case "bool": v = el.checked; break;
      case "str": v = el.value; break;
      case "list": v = el.value.split(",").map((x) => x.trim()).filter(Boolean); break;
      case "json": v = JSON.parse(el.value); break;
      case "kv": v = {}; for (const r of el.querySelectorAll(".kv")) { const k = r.querySelector("[data-kv=k]").value.trim(); const n = parseFloat(r.querySelector("[data-kv=v]").value); if (k && !Number.isNaN(n)) v[k] = n; } break;
      default: continue;
    }
    d = setPath(d, path, v);
  }
  S.draft = d;
}
$("entryEditor").addEventListener("click", (e) => {
  const kv = e.target.dataset.kv;
  if (kv === "del") e.target.closest(".kv").remove();
  if (kv === "add") {
    const row = document.createElement("div");
    row.className = "kv";
    row.innerHTML = `<input type="text" placeholder="이름" data-kv="k"><input type="number" step="any" value="1" data-kv="v"><button class="btn small ghost" data-kv="del" type="button">빼기</button>`;
    e.target.before(row);
  }
});
async function saveEntry(entry, memo) {
  try {
    const r = await api("config", { tables: { [S.table]: { [S.entry]: entry } }, memo });
    S.cfg = r.config;
    $("verBadge").textContent = "v" + S.cfg.version;
    S.draft = JSON.parse(JSON.stringify(S.cfg.tables[S.table][S.entry]));
    renderEntryList();
    renderEditor();
    renderBalance();
    toast(`v${r.version} 적용. 접속한 사람 화면에도 바로 보냈습니다.`);
  } catch (err) { toast(err.message, true); }
}

// ── 이력 ──
function changeText(c) {
  if (typeof c.from === "number" || typeof c.to === "number") return `${esc(c.label)}: <span class="from">${fmt(c.from)}</span> → <span class="to">${fmt(c.to)}</span>`;
  const [t, name] = c.path.split("/");
  const keys = [];
  if (c.from && c.to && typeof c.from === "object") {
    for (const k of new Set([...Object.keys(c.from), ...Object.keys(c.to)])) if (JSON.stringify(c.from[k]) !== JSON.stringify(c.to[k])) keys.push(`${FIELD[k] ? (Array.isArray(FIELD[k]) ? FIELD[k][0] : FIELD[k]) : k} ${short(c.from[k])} → ${short(c.to[k])}`);
  }
  return `${esc(TABLE_NAMES[t] || t)} · ${esc(name)}${keys.length ? ": " + esc(keys.join(", ")) : " 바뀜"}`;
}
function short(v) { if (v === undefined) return "없음"; const s = typeof v === "string" ? v : JSON.stringify(v); return s.length > 40 ? s.slice(0, 40) + "…" : s; }
async function loadHistory() {
  const h = await api("history");
  $("historyList").innerHTML = h.history.map((e) => `<div class="card hist"><div class="hist-head"><b>v${e.v}${e.v === h.version ? ' <span class="tag">지금</span>' : ""}</b><span class="muted small">${esc(e.ts ? new Date(e.ts * 1000).toLocaleString("ko-KR") : e.at)} · ${esc(e.who)}</span></div>
      ${e.memo ? `<div>${esc(e.memo)}</div>` : ""}<ul>${e.changes.map((c) => `<li>${changeText(c)}</li>`).join("")}</ul>
      ${e.v !== h.version ? `<div class="row end" style="margin:10px 0 0"><button class="btn small" data-rb="${e.v}">v${e.v} 상태로 되돌리기</button></div>` : ""}</div>`).join("")
    || `<p class="muted">아직 바꾼 적이 없습니다.</p>`;
}
async function rollback(v) {
  if (!(await ask(v === 0 ? "운영 중 바꾼 값을 모두 지우고 기본값으로 되돌릴까요?" : `v${v} 상태로 되돌릴까요? (되돌린 것도 새 버전으로 남습니다)`))) return;
  try { const r = await api("rollback", { version: v }); toast(`v${r.version}: 되돌렸습니다.`); await loadConfig(); loadHistory(); } catch (err) { toast(err.message, true); }
}
$("historyList").onclick = (e) => { if (e.target.dataset.rb) rollback(+e.target.dataset.rb); };
$("rollbackZero").onclick = () => rollback(0);

// ── 백업 ──
$("exportBtn").onclick = async () => {
  const data = await api("export");
  const blob = new Blob([JSON.stringify(data, null, 1)], { type: "application/json" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = `seonsa-balance-v${data.version}.json`;
  a.click();
  URL.revokeObjectURL(a.href);
};
$("importFile").onchange = async (e) => {
  const f = e.target.files[0];
  if (!f) return;
  try {
    const data = JSON.parse(await f.text());
    if (!(await ask(`${f.name} (v${data.version ?? "?"}) 상태로 바꿀까요?`))) return;
    const r = await api("import", { overrides: data.overrides, memo: `${f.name}에서 가져옴` });
    toast(`v${r.version}: 가져왔습니다.`);
    await loadConfig();
  } catch (err) { toast(err.message, true); }
  e.target.value = "";
};
$("resetAll").onclick = async () => {
  if (!(await ask("운영 중 바꾼 값을 모두 지우고 기본 테이블로 돌아갈까요?"))) return;
  try { const r = await api("reset", {}); toast(`v${r.version}: 모두 기본값입니다.`); await loadConfig(); } catch (err) { toast(err.message, true); }
};

// ── 설정 ──
$("pwForm").onsubmit = async (e) => {
  e.preventDefault();
  try { await api("password", { old: $("pwOld").value, new: $("pwNew").value }); toast("비밀번호를 바꿨습니다."); $("pwOld").value = $("pwNew").value = ""; $("pwWarn").hidden = true; }
  catch (err) { toast(err.message, true); }
};

// 처음: 이미 로그인돼 있으면 바로 들어간다
api("config").then(() => start()).catch(() => showLogin());
