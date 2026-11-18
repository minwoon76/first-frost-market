const assert = require('node:assert/strict');
const { chromium } = require('playwright');
const { spawn } = require('node:child_process');
const { mkdtempSync, rmSync } = require('node:fs');
const { tmpdir } = require('node:os');
const { join } = require('node:path');
const { once } = require('node:events');

async function test() {
  const dir = mkdtempSync(join(tmpdir(), 'frost-'));
  const server = spawn('python3', ['server.py'], {
    cwd: __dirname,
    env: {...process.env, FROST_DB: join(dir, 'test.sqlite'), FROST_PORT: '0'},
    stdio: ['ignore', 'pipe', 'ignore'],
  });
  let browser;
  try {
    const [line] = await once(server.stdout, 'data');
    const base = String(line).match(/http:\/\/\S+/)[0];
    browser = await chromium.launch({executablePath: process.env.CHROMIUM_BIN || '/usr/bin/chromium'});
    async function player(name) {
      const context = await browser.newContext();
      const page = await context.newPage();
      await page.goto(base);
      await page.locator('#name').fill(name);
      await click(page, '입장');
      return page;
    }
    async function click(page, label, status = '완료했습니다.') {
      await page.locator('#message').evaluate(element => { element.textContent = ''; });
      await page.getByRole('button', {name: label, exact: true}).click();
      await page.getByRole('status').getByText(status, {exact: true}).waitFor({timeout: 5000});
    }
    const requester = await player('주문 주민');
    const maker = await player('재봉 주민');
    for (const page of [requester, maker]) {
      await click(page, '숲');
      await click(page, '채집');
      if (page === maker) await click(page, '채집');
      await click(page, '물가');
      if (page === maker) {
        await click(page, '가죽집');
        await click(page, '채집');
        await click(page, '채집');
        await click(page, '재봉 작업대');
        await click(page, '갯벌화 · 발목 감싸기');
        await click(page, '갯벌화 받기');
      }
      await click(page, '장터');
    }
    await click(requester, '주문 올리기');
    assert.match(await requester.locator('#bag').innerText(), /비었습니다/);
    await maker.getByRole('button', {name: '수락', exact: true}).waitFor({timeout: 12000});
    assert.equal(await maker.locator('#message').innerText(), '완료했습니다.');
    await click(maker, '수락');
    const delivery = maker.getByRole('button', {name: '납품', exact: true});
    assert.equal(await delivery.isDisabled(), true);
    assert.match(await maker.locator('#orders').innerText(), /납품 가능 0\/1개.*품질 부족/);
    await click(maker, '재봉 작업대');
    await click(maker, '갯벌화 · 물 빠짐 틈');
    await click(maker, '갯벌화 받기');
    await click(maker, '장터');
    assert.equal(await delivery.isEnabled(), true);
    assert.match(await maker.locator('#orders').innerText(), /납품 가능 1\/1개/);
    const token = await maker.evaluate(() => sessionStorage.getItem('frost-resident'));
    const id = 1;
    const deliver = () => fetch(base + 'action', {
      method: 'POST', body: JSON.stringify({command: 'deliver_order', id, token}),
    });
    const results = await Promise.all([deliver(), deliver()]);
    assert.deepEqual(results.map(result => result.status).sort(), [200, 400]);
    await requester.reload();
    await requester.locator('#bag').getByText('갯벌화 1 (품질 90)', {exact: true}).waitFor();
    await maker.reload();
    await maker.locator('#bag').getByText(/갯벌화 1 \(품질 55\).*나무 1|나무 1.*갯벌화 1 \(품질 55\)/).waitFor();
    for (const label of ['갯벌화 신기','물가','숲','채집','모닥불','갈대 둑','갯벌','갈대 둑','모닥불','장터','재봉 작업대']) {
      await click(requester, label);
    }
    assert.match(await requester.locator('#survival').innerText(), /상태 90%/);
    await click(requester, '신발과 보상 맡기기');
    for (const label of ['물가','가죽집','채집','재봉 작업대']) {
      await click(maker, label);
    }
    await click(maker, '수선하기 · 가죽 1');
    await requester.reload();
    await requester.locator('#bag').getByText('갯벌화 1 (품질 90)', {exact: true}).waitFor();
    await click(requester, '갯벌화 신기');
    assert.match(await requester.locator('#survival').innerText(), /상태 100%/);
    console.log('Two isolated Chromium sessions completed quality delivery and footwear repair.');
  } finally {
    if (browser) await browser.close();
    server.kill();
    if (server.exitCode === null && server.signalCode === null) await once(server, 'exit');
    rmSync(dir, {recursive: true, force: true});
  }
}
test().catch(error => { console.error(error); process.exitCode = 1; });
