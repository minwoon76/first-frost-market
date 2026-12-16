// 사람처럼 첫날·둘째 날 할 일 안내를 따라가며 화면을 찍는 시험 (로컬 서버 127.0.0.1:8770).
// 쓰기: node seonsa/dev/playtest.js  (OUT=폴더 VW/VH=화면 크기 MOBILE=1 SECS=초)
const { chromium } = require('playwright');
const OUT = process.env.OUT || '/tmp/claude-0/play/shots';
const W = +(process.env.VW||1280), H = +(process.env.VH||800), MOBILE = process.env.MOBILE==='1';
const SECS = +(process.env.SECS||240);
(async () => {
  require('fs').mkdirSync(OUT, { recursive: true });
  const b = await chromium.launch();
  const ctx = await b.newContext({ viewport: { width: W, height: H }, hasTouch: MOBILE, isMobile: MOBILE, deviceScaleFactor: 1 });
  const p = await ctx.newPage();
  const errs = [];
  p.on('pageerror', e => errs.push('PAGEERR ' + e.message));
  p.on('console', m => { if (m.type()==='error') errs.push('CONSOLE ' + m.text()); });
  await p.goto('http://127.0.0.1:8770/?mute=1');
  await p.waitForTimeout(800);
  await p.screenshot({ path: OUT + '/00-title.png' });
  await p.click('#btnStart'); await p.waitForTimeout(500);
  for (let i=0;i<3;i++){ await p.click('#intro').catch(()=>{}); await p.waitForTimeout(300);} 
  await p.waitForSelector('#setup.show', {timeout: 8000});
  await p.screenshot({ path: OUT + '/01-setup.png' });
  await p.click('#btnBoard');
  await p.waitForFunction(() => window.__seonsa.playing, null, {timeout: 30000});
  await p.waitForTimeout(3000);
  await p.screenshot({ path: OUT + '/02-arrive.png' });
  const t0 = Date.now(); let lastStep = null, shot = 3; const log = [];
  while (Date.now() - t0 < SECS*1000) {
    const st = await p.evaluate(() => {
      const S = window.__seonsa; const me = S.me;
      const r = { step: GUIDE.cur, target: GUIDE.target, act: me && me.act && me.act[0], inv: me && me.inv, hunger: me&&me.hunger, auto: !!S.auto, panel: typeof openPanel!=='undefined'?openPanel:null, acts: ctxActs.map(a=>a[0]).slice(0,4), canCraft: null };
      const s = GUIDE_STEPS.find(x=>x.id===GUIDE.cur);
      r.lmiss = lightMissing(me).length; if (GUIDE.craft) r.canCraft = true, r.craft = GUIDE.craft;
      return r;
    });
    if (st.step !== lastStep) { log.push(`[${((Date.now()-t0)/1000).toFixed(0)}s] step=${st.step} inv=${JSON.stringify(st.inv)}`); await p.screenshot({ path: `${OUT}/${String(shot++).padStart(2,'0')}-${st.step}.png` }); lastStep = st.step; }
    if (!st.step) break;
    if (st.act) { await p.waitForTimeout(400); continue; }
    if (st.craft && st.canCraft) {
      // 사람처럼: 만들기 버튼 누르고 그 레시피 누름
      await p.evaluate(() => setPanel('craft'));
      await p.waitForTimeout(300);
      const btn = await p.$(`#craft button[data-r="${st.craft}"]`);
      if (btn) await btn.click({force:true, timeout:3000}).catch(e=>log.push('craft click fail '+e.message)); else log.push('no craft btn '+st.craft);
      await p.waitForTimeout(400);
      await p.evaluate(() => setPanel(null));
      await p.waitForTimeout(1500); continue;
    }
    if ((st.step === 'light' && !st.lmiss) || st.step==='wood') {
      const done = await p.evaluate(() => { const a = ctxActs.find(a=>a[1] && /불 붙이기|장작더미에 나뭇가지|넣기/.test(a[0])); if (a) { a[1](); return a[0]; } return null; });
      if (done) { log.push('do '+done); await p.waitForTimeout(2500); continue; }
    }
    if (st.target && !st.auto) {
      await p.evaluate((t) => startAuto(t), st.target);
    } else if (!st.target && !st.auto) {
      // 다른 단계: 사람에게 인사 등
      const did = st.step==='greet' ? null : st.step==='dream' ? await p.evaluate(() => { const a = ctxActs.find(a=>/눈 붙이기|잠에서/.test(a[0])); if (a && !/잠에서/.test(a[0])) { a[1](); return a[0]; } return a?'sleeping':null; }) : await p.evaluate(() => { const a = ctxActs.find(a=>a[1]); if (a) { a[1](); return a[0]; } return null; });
      if (did) log.push('ctx '+did);
      else {
        const pp = await p.evaluate(() => { const me=window.__seonsa.me; const ps=curPeople().filter(q=>q[0]!==me.id); ps.sort((a,b)=>dist(a[1],a[2],window.__seonsa.pos.x,window.__seonsa.pos.y)-dist(b[1],b[2],window.__seonsa.pos.x,window.__seonsa.pos.y)); return ps[0]? {x:ps[0][1],y:ps[0][2],kind:'person',pid:ps[0][0]}:null;});
        if (pp && st.step==='greet') await p.evaluate(t=>startAuto(t), pp);
        else { log.push('stuck at '+st.step+' acts='+JSON.stringify(st.acts)); await p.waitForTimeout(3000); }
      }
    }
    await p.waitForTimeout(700);
  }
  await p.screenshot({ path: `${OUT}/99-end.png` });
  const fin = await p.evaluate(() => ({ log: [...document.querySelectorAll('#log > *')].slice(-15).map(e=>e.textContent), toasts:[...document.querySelectorAll('.toast')].map(e=>e.textContent), clock: clockText() }));
  console.log(log.join('\n')); console.log(JSON.stringify(fin,null,1)); console.log(errs.join('\n'));
  await b.close();
})();
