// Real browser tests. Mocked success responses are explicitly UI-only evidence.
const { chromium } = require(process.env.PLAYWRIGHT_PATH || 'playwright');
const assert = require('node:assert/strict');
(async () => {
  const browser = await chromium.launch({channel: 'msedge', headless: true});
  try {
    const page = await browser.newPage({viewport: {width: 1440, height: 1080}});
    const errors = [];
    page.on('pageerror', e => errors.push(e.message));
    let navigations = 0;
    page.on('framenavigated', frame => {if (frame === page.mainFrame()) navigations++;});
    await page.goto('http://127.0.0.1:5000');
    await page.waitForSelector('input[type=radio]');
    const ids = ['phishing', 'passwords', 'mfa', 'updates', 'data'];
    const choices = [1, 2, 0, 1, 2];
    async function checkQuestion(number) {
      assert.equal(await page.locator('fieldset').count(), 1);
      assert.equal(await page.locator('input[type=radio]').count(), 4);
      assert.equal(await page.locator('#progress').textContent(), `Question ${number} of 5`);
    }
    await checkQuestion(1);
    assert.equal(await page.locator('#previous').isDisabled(), true);
    assert.equal(await page.locator('#next').isDisabled(), true);
    assert.equal(await page.locator('#submit').isVisible(), false);
    await page.locator('input[value="1"]').check();
    assert.equal(await page.locator('#progress-bar').getAttribute('value'), '1');
    await page.locator('#next').click();
    await checkQuestion(2);
    await page.locator('input[value="2"]').check();
    await page.locator('#previous').click();
    assert.equal(await page.locator('input[value="1"]').isChecked(), true);
    await page.locator('input[value="3"]').check();
    await page.locator('#next').click();
    assert.equal(await page.locator('input[value="2"]').isChecked(), true);
    await page.locator('#previous').click();
    assert.equal(await page.locator('input[value="3"]').isChecked(), true);
    await page.locator('input[value="1"]').check();
    await page.screenshot({path: '.local/gui-v2-desktop.png', fullPage: true, animations: 'disabled'});
    for (let index = 1; index < 5; index++) {
      await page.locator('#next').click();
      await checkQuestion(index + 1);
      await page.locator(`input[value="${choices[index]}"]`).check();
    }
    assert.equal(await page.locator('#next').isVisible(), false);
    assert.equal(await page.locator('#submit').isVisible(), true);
    assert.equal(await page.locator('#progress-bar').getAttribute('value'), '5');
    await page.locator('#submit').click();
    await page.locator('#status').filter({hasText: 'Results storage is unavailable'}).waitFor();
    assert.equal(await page.locator('#result').isVisible(), false);
    assert.equal(await page.locator('#submit').isEnabled(), true);
    await page.locator('#previous').click();
    assert.equal(await page.locator('input[value="1"]').isChecked(), true);
    await page.locator('#next').click();
    assert.equal(await page.locator('input[value="2"]').isChecked(), true);
    const mock = {id: '11111111-1111-4111-8111-111111111111', score: 5, total: 5, created_at: '2026-12-12T12:00:00+00:00'};
    let submissions = 0;
    await page.route('**/api/results', async route => {
      submissions++;
      assert.deepEqual(route.request().postDataJSON(), {answers: Object.fromEntries(ids.map((id, i) => [id, choices[i]]))});
      await new Promise(resolve => setTimeout(resolve, 250));
      await route.fulfill({status: 201, json: mock});
    });
    await page.locator('#submit').click();
    assert.equal(await page.locator('#previous').isDisabled(), true);
    await page.locator('#result').waitFor({state: 'visible'});
    assert.equal(submissions, 1);
    assert.equal(await page.locator('#score').textContent(), '5 / 5');
    assert.equal(await page.locator('#result-reference').inputValue(), mock.id);
    assert.equal(await page.locator('#quiz-form').isVisible(), false);
    await page.screenshot({path: '.local/gui-v2-result-mocked.png', fullPage: true});
    await page.route('**/api/results/' + mock.id, route => route.fulfill({json: mock}));
    await page.locator('#lookup-form button').click();
    await page.locator('#lookup-status').filter({hasText: 'Saved score: 5 / 5'}).waitFor();
    await page.locator('#retry').click();
    await checkQuestion(1);
    assert.equal(await page.locator('input:checked').count(), 0);
    assert.equal(await page.locator('#progress-bar').getAttribute('value'), '0');
    assert.equal(navigations, 1, 'Question navigation must not reload the page');
    await page.reload();
    await page.waitForSelector('input[type=radio]');
    for (const width of [390, 320, 768]) {
      await page.setViewportSize({width, height: 844});
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth > innerWidth), false, `Overflow at ${width}`);
      await page.locator('input[value="1"]').check();
      await page.locator('#next').click();
      await page.locator('#previous').click();
      assert.equal(await page.locator('input[value="1"]').isChecked(), true);
      if (width === 390) await page.screenshot({path: '.local/gui-v2-mobile.png', fullPage: true, animations: 'disabled'});
    }
    await page.emulateMedia({reducedMotion: 'reduce'});
    await page.locator('#next').click();
    await checkQuestion(2);
    assert.deepEqual(errors, []);
    console.log('PASS (live app): one question, four options, question labels, progress, selection/change retention, Next/Previous boundaries, no reload, real storage outage and preserved answers, responsive 320/390/768px, reduced motion, no JS errors.');
    console.log('PASS (mock API, UI only): full five-answer request, single submission, busy navigation lock, final score/reference, retrieval, retry/reset. PostgreSQL is not tested.');
  } finally { await browser.close(); }
})().catch(error => {console.error(error); process.exitCode = 1;});
