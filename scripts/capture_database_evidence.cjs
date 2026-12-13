// Screenshot of actual psql output, not a mock database or a pgAdmin screenshot.
const {chromium} = require(process.env.PLAYWRIGHT_PATH || 'playwright');
const {execFileSync} = require('node:child_process');
const fs = require('node:fs');
const path = require('node:path');
const stage = process.argv[2];
if (!['before-restarts', 'after-postgres-restart', 'final'].includes(stage)) throw new Error('Unknown capture stage');
const root = path.resolve(__dirname, '..');
const output = execFileSync(path.join(root, '.venv', 'Scripts', 'python.exe'),
  [path.join(root, 'scripts', 'local_postgres.py'), 'inspect'], {cwd:root, encoding:'utf8', windowsHide:true});
const evidence = path.join(root, '.local', 'postgresql', 'evidence');
fs.mkdirSync(evidence, {recursive:true});
fs.writeFileSync(path.join(evidence, stage+'.txt'), output);
(async()=>{
  const browser=await chromium.launch({channel:'msedge', headless:true});
  try {
    const page=await browser.newPage({viewport:{width:1600,height:1000},deviceScaleFactor:1});
    await page.setContent(`<!doctype html><html lang="en"><head><meta charset="utf-8"><title>CyberShield database evidence</title><style>
      body{background:#0b1421;color:#dce8f7;margin:0;padding:32px;font:15px/1.5 Consolas,monospace}
      header{border-bottom:1px solid #35516d;padding-bottom:18px;margin-bottom:24px}h1{color:#54e4e0;font:600 25px system-ui;margin:0 0 8px}
      p{font:13px system-ui;color:#afc3da;margin:8px 0}pre{margin:0;white-space:pre-wrap;overflow-wrap:anywhere}
    </style></head><body><header><h1>CyberShield | PostgreSQL evidence</h1><p id="stage"></p><p>Actual psql SELECT output from the local PostgreSQL server. Static transcript snapshot; no mock data. Passwords are not included.</p></header><pre></pre></body></html>`);
    await page.locator('#stage').evaluate((e,value)=>{e.textContent=value;},stage);
    await page.locator('pre').evaluate((e,value)=>{e.textContent=value;},output);
    await page.screenshot({path:path.join(evidence,stage+'.png'),fullPage:true});
    fs.writeFileSync(path.join(evidence,stage+'.html'),await page.content());
    console.log('Captured genuine psql transcript: .local/postgresql/evidence/'+stage+'.png');
  } finally {await browser.close();}
})().catch(e=>{console.error(e.message);process.exitCode=1;});
