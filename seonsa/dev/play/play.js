// 할 일 안내를 사람처럼 따라가는 자동 플레이 (TESTTOK 사람으로 이어 하기).
// 환경변수: DONE_CH=8 (이 장까지 끝낸 셈) DONE_IDS=a,b (더 끝낸 단계) STOP=단계id (여기서 멈춤)
//           DUR=초 (최대 시간) OUT=스크린샷 폴더 SHOTS=1 (단계마다 찍기) SHOT_ACT=balloon (그 일 하는 동안 한 장) SHOT_IF="S.me.flares.length" (식이 처음 참일 때 한 장)
const { chromium } = require('playwright');
const OUT = process.env.OUT || '/tmp/claude-0/play/shots';
const DUR = +(process.env.DUR || 600), STOP = process.env.STOP || '';
(async () => {
  require('fs').mkdirSync(OUT, { recursive: true });
  const b = await chromium.launch();
  const ctx = await b.newContext({ viewport: { width: 1280, height: 800 }, deviceScaleFactor: 1 });
  const p = await ctx.newPage();
  const errs = [];
  p.on('pageerror', e => errs.push('PAGEERR ' + e.message));
  p.on('console', m => { if (m.type() === 'error') errs.push('CONSOLE ' + m.text()); });
  await p.goto(`http://127.0.0.1:${process.env.PORT || 8770}/?mute=1`);
  await p.evaluate(({ ch, ids }) => {
    localStorage.setItem('seonsa.token', 'TESTTOK'); localStorage.setItem('seonsa.name', '시험'); localStorage.setItem('seonsa.job', '요리사');
    localStorage.setItem('seonsa.howto', '1'); localStorage.setItem('seonsa.helpSeen', '1');
    window.__pre = { ch, ids };
  }, { ch: +(process.env.DONE_CH || 0), ids: (process.env.DONE_IDS || '').split(',').filter(Boolean) });
  await p.reload(); await p.waitForTimeout(600);
  if (process.env.NEW === '1') {   // 새 사람: 시작 → 이야기 넘기기 → 직업 고르고 열차 타기
    await p.evaluate(() => localStorage.removeItem('seonsa.token')); await p.reload(); await p.waitForTimeout(600);
    await p.click('#btnStart'); await p.waitForTimeout(500);
    for (let i = 0; i < 4; i++) { await p.click('#intro', { timeout: 1500 }).catch(() => {}); await p.waitForTimeout(300); }
    await p.waitForSelector('#setup.show', { timeout: 10000 });
    if (process.env.JOB) await p.click(`#jobs [data-job="${process.env.JOB}"]`, { timeout: 3000 }).catch(() => {});
    await p.click('#btnBoard');
    for (let i = 0; i < 3; i++) { await p.waitForTimeout(400); await p.click('#intro', { timeout: 1500 }).catch(() => {}); }   // 열차 안 사고 장면 넘기기 (고르기 다음으로 옮김)
  } else await p.click('#btnContinue');
  await p.waitForFunction(() => window.__seonsa && window.__seonsa.playing && window.__seonsa.me, null, { timeout: 30000 });
  await p.evaluate(({ ch, ids }) => {
    const done = GUIDE_STEPS.filter((s) => (s.ch || 1) <= ch).map((s) => s.id).concat(ids);
    localStorage.setItem('seonsa.guide.' + window.__seonsa.me.id, JSON.stringify(done)); GUIDE.key = '';
  }, { ch: +(process.env.DONE_CH || 0), ids: (process.env.DONE_IDS || '').split(',').filter(Boolean) });
  await p.waitForTimeout(1500);
  const t0 = Date.now(); let last = null, lastHow = '', shot = 0; const log = [];
  const T = () => ((Date.now() - t0) / 1000).toFixed(0) + 's';
  while (Date.now() - t0 < DUR * 1000) {
    const dead = await p.evaluate(() => document.querySelector('#death.show') ? (document.querySelector('#deathInfo') || {}).textContent || '죽음' : null);
    if (dead) {   // 죽었다: 기록하고 다음 열차로 (CARRY=1 이면 끝낸 단계를 새 사람에게 넘겨 이어 간다)
      log.push(`[${T()}] *** 죽음: ${dead}`);
      if (process.env.LIVE) require('fs').writeFileSync(process.env.LIVE, log.join('\n'));
      if (process.env.STOP_ON_DEATH) break;
      const prev = await p.evaluate(() => [...GUIDE.done]);
      await p.waitForTimeout(2000); await p.click('#btnRespawn').catch(() => {});
      await p.waitForFunction(() => window.__seonsa.playing && window.__seonsa.me && window.__seonsa.me.alive, null, { timeout: 120000 }).catch(() => {});
      if (process.env.CARRY) await p.evaluate((ids) => { localStorage.setItem('seonsa.guide.' + window.__seonsa.me.id, JSON.stringify(ids)); GUIDE.key = ''; }, prev);
      continue;
    }
    const st = await p.evaluate(() => {
      const S = window.__seonsa, me = S.me, g = document.querySelector('#goal .gt');
      const m = S.snaps[S.snaps.length - 1] || {};
      return { mapPick: GUIDE.mapPick || null, clock: typeof clockText === 'function' ? clockText() : '', hp: Math.round(me.hp), hunger: Math.round(me.hunger), step: GUIDE.cur, allDone: GUIDE_STEPS.every((x) => GUIDE.done.has(x.id)), how: g ? g.title : '', target: GUIDE.target, craft: GUIDE.craft, act: me.act && me.act[0], auto: !!S.auto, autoT: S.auto && { x: S.auto.x, y: S.auto.y, kind: S.auto.kind },
        inv: me.inv, mine: S.structs.filter((x) => x[4] === me.id).map((x) => x[1] + '@' + Math.round(x[2]) + ',' + Math.round(x[3])).join(' '), safe: me.safe, warm: Math.round(me.warmth || 0), pos: S.pos && [Math.round(S.pos.x), Math.round(S.pos.y)], day: S.clockDay, season: S.wx && S.wx.season, dark: (S.snaps[S.snaps.length - 1] || {}).dark, ti: (S.tigers || []).map((t) => [Math.round(t[1]), Math.round(t[2]), t[4]]) };
    });
    if (process.env.SHOT_IF && !global.__ifShot && await p.evaluate((e) => { try { return !!eval(e); } catch (_) { return false; } }, process.env.SHOT_IF)) { global.__ifShot = 1; await p.waitForTimeout(1500); await p.screenshot({ path: `${OUT}/if.png` }); }   // SHOT_IF=식 (처음 참이 될 때 한 장)
    if (process.env.SHOT_ACT && !global.__actShot && await p.evaluate((k) => !!(S.me && S.me.act && S.me.act[0] === k), process.env.SHOT_ACT)) { global.__actShot = 1; await p.waitForTimeout(1500); await p.screenshot({ path: `${OUT}/act-${process.env.SHOT_ACT}.png` }); }   // SHOT_ACT=일 이름: 그 일을 하는 동안 한 장
    if (st.step !== last) { log.push(`[${T()}] 단계 ${st.step} · 날 ${st.day} ${st.season} ${st.clock} 체력${st.hp} 배${st.hunger} · 가방 ${JSON.stringify(st.inv)}`); if (process.env.SHOTS) await p.screenshot({ path: `${OUT}/${String(shot++).padStart(2, '0')}-${st.step}.png` }); last = st.step; }
    if (process.env.INVLOG && Date.now() - (globalThis.lastBeat || 0) > +(process.env.BEAT || 15000)) { globalThis.lastBeat = Date.now(); log.push(`[${T()}]   ♥ ${st.clock} ${st.safe || '-'} 체온${st.warm} 체력${st.hp} 배${st.hunger} ${st.pos} ${st.act || ''}` + (process.env.BEAT ? ' auto=' + JSON.stringify(st.autoT) + ' ti=' + JSON.stringify(st.ti) : '')); }
    if (process.env.ACTLOG && globalThis.__lastHp !== undefined && st.hp <= globalThis.__lastHp - 5) log.push(`[${T()}]   다침 ${globalThis.__lastHp}→${st.hp}: ${await p.evaluate(() => [...document.querySelectorAll('#log > *')].slice(-3).map((e) => e.textContent).join(' / '))}`);   // 체력이 깎이면 왜인지 남긴다 (run34 187일째 봄 낮에 100→22)
    globalThis.__lastHp = st.hp;
    if (st.how !== lastHow) { log.push(`[${T()}]   ${st.how}` + (process.env.INVLOG ? ` · ${st.safe || '-'} 체온${st.warm} 체력${st.hp} ${st.pos} → ${st.target ? st.target.kind + '@' + Math.round(st.target.x) + ',' + Math.round(st.target.y) + (st.target.want ? '/' + st.target.want : '') : '-'} [${st.mine}] ` + JSON.stringify(st.inv) : '')); lastHow = st.how; if (process.env.ACTLOG) log.push(`[${T()}]     E목록: ${await p.evaluate(() => ctxActs.slice(0, 8).map((a) => a[0]).join(' | ') + ' · safe=' + S.me.safe + ' 사람6m=' + curPeople().filter((q) => q[0] !== S.me.id && dist(q[1], q[2], S.pos.x, S.pos.y) < 6).length)}`); }
    if ((!st.step && st.allDone) || (STOP && st.step === STOP)) break;
    if (process.env.LIVE) require('fs').writeFileSync(process.env.LIVE, log.join('\n') + `\n(지금 ${st.clock} 단계 ${st.step || '-'} ${st.pos})`);
    if (process.env.ACTLOG) { const acts = await p.evaluate(() => JSON.stringify([(typeof ctxActs !== 'undefined' ? ctxActs : []).map((a) => a[0]).slice(0, 6), S.auto && [S.auto.kind, Math.round(S.auto.x * 10) / 10, Math.round(S.auto.y * 10) / 10, S.auto.want], [Math.round(S.pos.x * 10) / 10, Math.round(S.pos.y * 10) / 10]])); if (acts !== globalThis.__lastActs) { globalThis.__lastActs = acts; log.push(`[${T()}]   ACT ${acts}`); } }   // ACTLOG=1: 눌 수 있는 일·자동 걸음 (막힐 때 찾기)
    if (st.safe !== globalThis.__lastSafe) { if (globalThis.__lastSafe !== undefined) log.push(`[${T()}]   안전 ${globalThis.__lastSafe || '-'}→${st.safe || '-'} ${st.pos} 걸음 ${st.autoT ? st.autoT.kind + '@' + Math.round(st.autoT.x) + ',' + Math.round(st.autoT.y) : '-'} 행동 ${st.act || '-'}`); globalThis.__lastSafe = st.safe; }   // 열차 칸·불빛 밖으로 나선 때를 남긴다 (run34: 막 깨어나 1분 만에 호랑이)
    if (!st.step) { await p.waitForTimeout(500); continue; }
    if (st.act) { await p.waitForTimeout(500); continue; }
    if (st.mapPick && !st.auto) {   // 지도를 펼쳐 그곳을 누른다 (사람처럼)
      await p.evaluate(() => setPanel('map')); await p.waitForTimeout(400);
      const pt = await p.evaluate((m) => { const cv = document.getElementById('mapCv'), v = MAPV.view; if (!cv || !v) return null; const r = cv.getBoundingClientRect(); return { x: r.left + (m.x - v.x0) / v.w * r.width, y: r.top + (m.y - v.y0) / v.w * r.height }; }, st.mapPick);
      if (pt) { await p.mouse.click(pt.x, pt.y); log.push(`[${T()}]   지도에서 누름 ${Math.round(st.mapPick.x)},${Math.round(st.mapPick.y)}`); } else log.push('지도 창 없음');
      await p.waitForTimeout(1500); continue;
    }
    if (st.craft) {
      await p.evaluate(() => setPanel('craft')); await p.waitForTimeout(250);
      const btn = await p.$(`#craft button[data-r="${st.craft}"]`);
      if (btn) await btn.click({ force: true, timeout: 3000 }).catch(async (e) => {   // 오래 켠 페이지에선 click 이 "navigations" 기다리다 3초를 넘긴다 (run34 322·331일째): DOM 에서 바로 누른다
        const ok = await p.evaluate((r) => { const b = document.querySelector(`#craft button[data-r="${r}"]`); if (!b) return false; b.click(); return true; }, st.craft).catch(() => false);
        log.push('만들기 실패 → DOM 누름 ' + (ok ? '됨' : '안 됨') + ' ' + e.message.split('\n')[0]);
      }); else log.push('만들기 단추 없음 ' + st.craft);
      await p.waitForTimeout(300); await p.evaluate(() => setPanel(null)); await p.waitForTimeout(1200); continue;
    }
    const moved = st.target && st.autoT && (st.autoT.kind !== st.target.kind || Math.hypot(st.autoT.x - st.target.x, st.autoT.y - st.target.y) > 15);   // 안내가 바뀌면 사람처럼 새 목표로
    if (st.target && (!st.auto || moved)) await p.evaluate((t) => startAuto(t), st.target);
    else if (!st.target && st.auto && ['shelter', 'wreck', 'fire'].includes(st.safe) && await p.evaluate(() => { const m = S.snaps[S.snaps.length - 1] || {}; return !!(m.night || (m.dark || 0) > 0.6); })) { await p.evaluate(() => cancelAuto()); log.push(`[${T()}]   밤 지붕·불빛 안: 옛 걸음 멈춤`); }   // run34 268일째: 안내가 멈추라는데 옛 목표로 계속 걸어 열차 칸을 나섰다 (사람은 그 자리에 선다)
    else if (!st.target && !st.auto) {
      const eat = ((st.how || '').match(/배가 고프다\. (.+?) 먹기 \(행동 단추\)/) || [])[1];   // run34 235일째: 먹으라는 안내에 마른풀 뜯기만 누르다 얼었다
      const did = await p.evaluate((eat) => { const a = (eat && ctxActs.find((a) => a[1] && a[0].startsWith(eat + " 먹기"))) || ctxActs.find((a) => a[1] && !/잠에서|물집 터뜨리기|어깨 주물러 주기:|슬쩍|머리 깎아 주기|남 탓하기|휘파람|민들레 홀씨|빌려주기|빌리기|따지기|구슬 그만하기|내리기|내려놓기|거두기 \(모은|눈 굴리기|눈뭉치 던지기|슬쩍|몰래 풀어|준비 운동|장작더미에서|무덤에서 짐|곡하기|빨간 버섯/.test(a[0])); if (a) { a[1](); return a[0]; } return null; }, eat);
      if (did) log.push(`[${T()}]   행동: ${did}`);
      await p.waitForTimeout(1500);
    }
    await p.waitForTimeout(600);
  }
  await p.screenshot({ path: `${OUT}/zz-end.png` });
  const fin = await p.evaluate(() => [...document.querySelectorAll('#log > *')].slice(-12).map((e) => e.textContent));
  console.log(log.join('\n')); console.log('--- 기록'); console.log(fin.join('\n')); console.log('--- 오류'); console.log(errs.join('\n') || '없음');
  await b.close();
})();
