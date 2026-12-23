// Smoke test for the Charts canvas without the desktop engine.
// Copies the site to a temp folder, exposes an eval hook inside the main script's block scope,
// feeds synthetic Hyperliquid-shaped candles and checks the view model, then saves screenshots.
// Usage: node tools/charts_smoke.js [outDir]   (needs Playwright + Chromium; serves on port 8799)
const fs = require('fs'), path = require('path'), os = require('os'), http = require('http');
const { chromium } = require('playwright');
const root = path.resolve(__dirname, '..'), out = path.resolve(process.argv[2] || path.join(os.tmpdir(), 'charts-smoke'));
const site = fs.mkdtempSync(path.join(os.tmpdir(), 'site-'));
for (const f of fs.readdirSync(root)) if (/\.(html|js|json|png)$/.test(f)) fs.copyFileSync(path.join(root, f), path.join(site, f));
const ip = path.join(site, 'index.html'); let html = fs.readFileSync(ip, 'utf8');
const hook = 'window.__term={handle,S};';
if (!html.includes(hook)) { console.error('hook anchor not found'); process.exit(1); }
fs.writeFileSync(ip, html.replace(hook, hook + 'window.__ev=x=>eval(x);'));
fs.mkdirSync(out, { recursive: true });
const types = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.png': 'image/png' };
const srv = http.createServer((q, r) => { const f = path.join(site, decodeURIComponent(q.url.split('?')[0].split('#')[0]).replace(/^\/+/, '') || 'index.html'); if (!f.startsWith(site) || !fs.existsSync(f)) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'content-type': types[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(r); }).listen(8799);
const fail = [];
const ok = (c, m) => { if (!c) fail.push(m); };
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1500, height: 900 }, deviceScaleFactor: 1.25 }); const errs = [];
  p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); }); p.on('pageerror', e => errs.push('PAGEERR ' + e.message));
  const E = c => p.evaluate(c => __ev(c), c);
  await p.goto('http://localhost:8799/index.html#studio'); await p.waitForTimeout(2500);
  const feed = (sym, iv, n, wk) => E(`(()=>{const ms=GCIVMS['${iv}'];let px=2400;const c=[],arr=[];let t=Math.floor(Date.now()/ms)*ms;while(arr.length<${n}){const d=new Date(t);if(!${wk}||d.getUTCDay()%6)arr.push(t);t-=ms}arr.reverse();
    for(const ts of arr){const o=px;px=o+(Math.random()-.5)*px*.004;c.push([ts,o,Math.max(o,px)+2,Math.min(o,px)-2,px,1e5*Math.random()])}
    S.hlc['GC|${sym}|${iv}']={c,at:Date.now()};GC.iv='${iv}';GC.hm=0;GC.mc=0;gcSet('${sym}');return c.length})()`);
  await feed('BTC', '1h', 1500, false);
  for (const ty of ['c', 'hc', 'b', 'l', 'a', 'h']) for (const sc of ['lin', 'log', 'pct']) { await E(`GC.type='${ty}';GC.scale='${sc}';gcDraw()`); }
  await E(`GC.type='c';GC.scale='lin';gcDraw()`); await p.screenshot({ path: path.join(out, 'candles.png') });
  const box = await p.locator('#gc-cv').boundingBox();
  await p.mouse.move(box.x + 500, box.y + 300); for (let i = 0; i < 30; i++) await p.mouse.wheel(0, 300);
  await p.waitForTimeout(300); await p.screenshot({ path: path.join(out, 'zoomed-out.png') });
  ok(await E(`GV.sp<1.5&&GV.lastVis`), 'zooming out while live should keep the last bar on screen');
  // refresh behaviour: past view stays, live view follows
  const r = JSON.parse(await E(`(()=>{const c=S.hlc[gcKey()].c,iv=GCIVMS[GC.iv];GV.sp=8;GV.right=c.length-300;gcDraw();const a=GV.right;c.push([c.at(-1)[0]+iv,...c.at(-1).slice(1)]);gcDraw();const b=GV.right;GV.right=null;gcDraw();const d=GV.right;c.push([c.at(-1)[0]+iv,...c.at(-1).slice(1)]);gcDraw();return JSON.stringify([a,b,d,GV.right])})()`));
  ok(r[0] === r[1], 'looking at the past: the view must stay'); ok(r[3] === r[2] + 1, 'live view must advance with the new bar');
  await feed('xyz:SP500', '5m', 800, true); await E(`GV.sp=2;gcDraw()`); await p.screenshot({ path: path.join(out, 'session.png') });
  ok(await E(`gcSessOn()`), 'session shading should be on for xyz:SP500 5m');
  const perf = JSON.parse(await E(`(()=>{let t=performance.now();for(let i=0;i<20;i++)gcDraw();const base=(performance.now()-t)/20;t=performance.now();for(let i=0;i<200;i++){GV.mx=200+i;GV.my=300;gcCross()}return JSON.stringify({base,ov:(performance.now()-t)/200})})()`));
  ok(perf.ov < perf.base, 'a mouse move (overlay) must cost less than a full redraw');
  await E(`gcSet('DGS10 ; DFII10')`); await p.waitForTimeout(500);
  errs.forEach(e => fail.push('console: ' + e));
  console.log(JSON.stringify({ perf, screenshots: out }));
  await b.close(); srv.close(); fs.rmSync(site, { recursive: true, force: true });
  if (fail.length) { console.error('FAIL\n' + fail.join('\n')); process.exit(1); } console.log('PASS');
})().catch(e => { console.error(e); srv.close(); process.exit(1); });
