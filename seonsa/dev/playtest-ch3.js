// 셋째 장 안내 시험: 첫째·둘째 장을 끝낸 것으로 두고 안내를 따라간다
const { chromium } = require('playwright');
const OUT = '/tmp/claude-0/play/ch3'; require('fs').mkdirSync(OUT, { recursive: true });
(async () => {
  const b = await chromium.launch();
  const ctx = await b.newContext({ viewport: { width: 1280, height: 800 }, storageState: 'state.json' });
  const p = await ctx.newPage(); const errs = [];
  p.on('pageerror', e => errs.push('PAGEERR ' + e.message));
  await p.goto('http://127.0.0.1:8770/?mute=1'); await p.waitForTimeout(500);
  await p.evaluate(() => { localStorage.setItem('seonsa.guide.10555', JSON.stringify(GUIDE_STEPS.filter(s => (s.ch || 1) < 3).map(s => s.id))); });
  await p.click('#btnContinue');
  await p.waitForFunction(() => window.__seonsa.playing, null, { timeout: 30000 });
  await p.waitForTimeout(1500);
  const t0 = Date.now(); let last = null, shot = 0;
  while (Date.now() - t0 < 60000) {
    const st = await p.evaluate(() => ({ step: GUIDE.cur, target: GUIDE.target, craft: GUIDE.craft, act: __seonsa.me.act && __seonsa.me.act[0], auto: !!__seonsa.auto, inv: __seonsa.me.inv, html: document.querySelector('#guide') ? document.querySelector('#guide').innerText : '' }));
    if (st.step !== last) { console.log(Math.round((Date.now() - t0) / 1000), st.step, JSON.stringify(st.inv)); await p.screenshot({ path: `${OUT}/${shot++}-${st.step}.png` }); last = st.step; }
    if (!st.step) break;
    if (st.act) { await p.waitForTimeout(500); continue; }
    if (st.craft) {
      await p.evaluate(() => setPanel('craft')); await p.waitForTimeout(300);
      const btn = await p.$(`#craft button[data-r="${st.craft}"]`); if (btn) await btn.click({ force: true });
      await p.evaluate(() => setPanel(null)); await p.waitForTimeout(1500); continue;
    }
    if (st.target && !st.auto) await p.evaluate((t) => startAuto(t), st.target);
    else if (!st.target && !st.auto) { console.log('no target at', st.step); await p.waitForTimeout(2000); }
    await p.waitForTimeout(700);
  }
  console.log(errs.join('\n'));
  await b.close();
})();
