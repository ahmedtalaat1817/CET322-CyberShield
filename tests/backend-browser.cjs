// Integration tests against the real running Flask application. No successful
// result response is mocked. EXPECTED_STORAGE selects disabled or PostgreSQL mode.
const { chromium } = require(process.env.PLAYWRIGHT_PATH || 'playwright');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const storageEnabled = process.env.EXPECTED_STORAGE === 'postgresql';
const savedAttempts = [];
(async () => {
  const browser=await chromium.launch({channel:'msedge',headless:true});
  const page=await browser.newPage({viewport:{width:1440,height:1000}});
  const errors=[];
  page.on('pageerror',e=>errors.push(e.message));
  let postCount=0;
  let lastPayload;
  let lastResult;
  page.on('request',r=>{if(r.method()==='POST' && r.url().endsWith('/api/results')) {postCount++; lastPayload=r.postDataJSON();}});
  page.on('response',async r=>{if(r.request().method()==='POST' && r.url().endsWith('/api/results')) lastResult=await r.json();});
  await page.clock.install({time:new Date('2026-12-13T00:00:00Z')});
  await page.clock.pauseAt(new Date('2026-12-13T00:00:01Z'));
  async function start(name='Synthetic Learner') {
    await page.goto('http://127.0.0.1:5000/?phase=backend-test');
    await page.waitForFunction(()=>document.querySelector('#start-status').textContent==='');
    assert.equal(await page.locator('#start').isDisabled(),true);
    await page.locator('#user-name').fill(name); await page.locator('#start').click();
    assert.equal(await page.locator('#timer-value').textContent(),'02:00');
  }
  async function choose(value) {
    assert.equal(await page.locator('fieldset').count(),1);
    assert.equal(await page.locator('input[type=radio]').count(),4);
    await page.locator(`input[value="${value}"]`).check();
  }
  async function fill(choices) {
    for(let i=0;i<choices.length;i++) {
      await choose(choices[i]);
      if(i<choices.length-1) await page.locator('#next').click();
    }
  }
  async function checkResult(score) {
    await page.locator('#result-details').waitFor({state:'visible'});
    assert.equal(await page.locator('#score').textContent(),`${score} / 5`);
    assert.equal(await page.locator('#percentage').textContent(),`${score*20}%`);
    assert.equal(await page.locator('#result-mode').textContent(),'BACKEND RESULT');
    assert.match(await page.locator('#result-note').textContent(), storageEnabled ? /result was saved/ : /not saved/);
    assert.equal(lastResult.score,score);
    assert.equal(lastResult.percentage,score*20);
    assert.equal(lastResult.saved,storageEnabled);
    assert.equal(lastResult.storage,storageEnabled ? 'postgresql' : 'disabled');
    if (storageEnabled) {
      assert.equal(typeof lastResult.id, 'string');
      savedAttempts.push(lastResult);
      const stored = await page.request.get('http://127.0.0.1:5000/api/results/' + lastResult.id);
      assert.equal(stored.status(), 200);
      const record = await stored.json();
      assert.equal(record.score, score);
      assert.equal(record.created_at, lastResult.created_at);
    }
    assert.deepEqual(Object.keys(lastPayload),['answers']);
  }
  try {
    for(const [choices,expected] of [[[0,0,0,0,0],5],[[3,3,3,3,3],0],[[0,0,0,3,3],3],[[0,0,0,0,3],4]]) {
      await start(); await fill(choices);
      const before=postCount;
      await page.locator('#submit').click();
      await page.locator('#quiz-form').dispatchEvent('submit');
      await checkResult(expected);
      assert.equal(postCount,before+1);
      console.log(`PASS live Flask + browser: ${expected}/5, ${expected*20}%, one POST, name excluded, storage ${storageEnabled ? 'saved in PostgreSQL and retrieved' : 'disabled'}.`);
      if(expected===4) await page.screenshot({path:'.local/backend-real-4-of-5.png',fullPage:true,animations:'disabled'});
    }
    const literalName='<img src=x onerror=alert(1)>';
    await start(literalName); await fill([0,0]);
    const timeoutBefore=postCount;
    await page.clock.fastForward(90000);
    assert.equal(await page.locator('#timer-value').textContent(),'00:30');
    assert.equal(await page.locator('#timer').evaluate(e=>e.classList.contains('urgent')),true);
    await page.clock.fastForward(30000);
    await checkResult(2);
    assert.equal(postCount,timeoutBefore+1);
    assert.equal(Object.keys(lastPayload.answers).length,2);
    assert.match(await page.locator('#completion-reason').textContent(),/Time is up/);
    assert.equal(await page.locator('#result-name').textContent(),literalName);
    assert.equal(await page.locator('#result-name img').count(),0);
    console.log('PASS live partial timeout: two correct answers => 2/5, 40%; three omissions count wrong; actual automatic POST; safe local name.');
    await start(); const emptyBefore=postCount;
    await page.clock.fastForward(120000); await checkResult(0);
    assert.equal(postCount,emptyBefore+1);
    assert.deepEqual(lastPayload,{answers:{}});
    console.log('PASS live empty timeout: 0/5, 0%; empty answers accepted by actual backend.');
    await page.locator('#retry').click();
    assert.equal(await page.locator('#user-name').inputValue(),'');
    assert.equal(await page.locator('#start-screen').isVisible(),true);
    await start(); await fill([0,0,0,0,0]);
    await page.route('**/api/results',r=>r.abort());
    await page.locator('#submit').click();
    await page.locator('#result-status').filter({hasText:'No score is being displayed'}).waitFor();
    assert.equal(await page.locator('#result-details').isVisible(),false);
    assert.equal(await page.locator('#retry').isEnabled(),true);
    await page.unroute('**/api/results');
    console.log('PASS simulated network failure: error only, no fixed/demo score, Try Again available.');
    await page.setViewportSize({width:390,height:844});
    await start(); await fill([0,0,0,0,0]); await page.locator('#submit').click(); await checkResult(5);
    assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false);
    await page.screenshot({path:'.local/backend-real-mobile.png',fullPage:true,animations:'disabled'});
    assert.deepEqual(errors,[]);
    if (storageEnabled) {
      assert.equal(new Set(savedAttempts.map(record => record.id)).size, savedAttempts.length);
      fs.writeFileSync('.local/postgresql/browser-results.json', JSON.stringify(savedAttempts, null, 2));
    }
    console.log('PASS live mobile result: 5/5; no horizontal overflow or JavaScript runtime errors.');
  } finally { await browser.close(); }
})().catch(e=>{console.error(e);process.exitCode=1;});
