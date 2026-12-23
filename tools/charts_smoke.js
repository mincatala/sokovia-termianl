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
  // history merge (CH-1): a 300-candle reply (ALL TF strip) must not shrink a 1500 cache; a missed candle triggers one refetch whose reply fills the gap
  const mg = JSON.parse(await E(`(()=>{const k=gcKey(),iv=GCIVMS[GC.iv],W=[],P=proc;const cp=a=>a.map(x=>x.slice());const n0=S.hlc[k].c.length;
    onHlc({rid:k,coin:'BTC',interval:GC.iv,c:cp(S.hlc[k].c.slice(-300))});const n1=S.hlc[k].c.length;
    const full=cp(S.hlc[k].c),L=full.at(-1);const fut=[1,2,3].map(j=>[L[0]+j*iv,L[4],L[4]+1,L[4]-1,L[4],1]);
    proc={stdin:{write:s=>W.push(JSON.parse(s))}};try{delete HLWAIT[k];GV.gapT={};onHlk({coin:'BTC',interval:GC.iv,k:fut[2]});onHlk({coin:'BTC',interval:GC.iv,k:fut[2]});
      const re=W.filter(w=>w.cmd==='hlc'&&w.rid===k).length;onHlc({rid:k,coin:'BTC',interval:GC.iv,c:cp([...full.slice(-50),...fut])});
      const c=S.hlc[k].c,cont=c.slice(-60).every((x,i,a)=>!i||x[0]-a[i-1][0]===iv);W.length=0;GV.sub='';gcLoad();const sw=W.some(w=>w.cmd==='hlc'&&w.rid===k&&w.n===1500);
      return JSON.stringify({n0,n1,re,n2:c.length,cont,sw})}finally{proc=P;delete HLWAIT[k];gcDraw()}})()`));
  ok(mg.n1 === mg.n0, 'a 300-candle reply must merge into the cache, not shrink it: ' + JSON.stringify(mg));
  ok(mg.re === 1, 'a missed candle must trigger exactly one refetch: ' + JSON.stringify(mg));
  ok(mg.n2 === mg.n0 + 3 && mg.cont, 'the refetch must backfill the gap: ' + JSON.stringify(mg));
  ok(mg.sw, 'coming back to a symbol must refetch 1500 candles');
  // low-price market (CH-3): even tick ladder, axis wide enough for the tags, legend change with the price's decimals
  await E(`(()=>{const ms=GCIVMS['1h'];let px=0.0000109;const c=[];let t=Math.floor(Date.now()/ms)*ms-599*ms;for(let i=0;i<600;i++,t+=ms){const o=px;px=o*(1+(Math.random()-.5)*.004);c.push([t,o,Math.max(o,px)*1.0005,Math.min(o,px)*.9995,px,1e5*Math.random()])}GC.iv='1h';GC.ema={20:1,50:1};gcSet('kPEPE');S.hlc[gcKey()]={c,at:Date.now()};GV.sp=6;gcDraw()})()`);
  await p.screenshot({ path: path.join(out, 'low-price.png') });
  const lp = JSON.parse(await E(`(()=>{const Q=GV.q,T=gcPriceTicks(Q.sc,Q.Yinv(Q.PH),Q.Yinv(Q.TOP),Q.Y,Q.TOP,Q.PH,Q.base).map(t=>t.t);const v=T.map(Number),d=v.slice(1).map((x,i)=>x-v[i]);const L=$('#gc-leg .lg-m').textContent;return JSON.stringify({RA:Q.RA,T,even:d.every(x=>Math.abs(x-d[0])<Math.abs(d[0])*1e-6),L})})()`));
  ok(lp.RA > 74 && lp.even, 'low price: axis must widen and ticks must be evenly spaced: ' + JSON.stringify(lp));
  ok(await E(`(()=>{const c=GV.q.ser.at(-1),f=GV.q.fmtP,dd=v=>(v.split('.')[1]||'').length;return dd(gcChg(c,f))===Math.max(dd(f(c[1])),dd(f(c[4])))})()`), 'low price: legend change must use the price decimals: ' + lp.L);
  await feed('BTC', '1h', 1500, false); ok(await E(`GV.q.RA===74`), 'BTC must keep the 74 px axis: ' + await E(`GV.q.RA`));
  await feed('xyz:SP500', '5m', 800, true); await E(`GV.sp=2;gcDraw()`); await p.screenshot({ path: path.join(out, 'session.png') });
  ok(await E(`gcSessOn()`), 'session shading should be on for xyz:SP500 5m');
  const perf = JSON.parse(await E(`(()=>{let t=performance.now();for(let i=0;i<20;i++)gcDraw();const base=(performance.now()-t)/20;t=performance.now();for(let i=0;i<200;i++){GV.mx=200+i;GV.my=300;gcCross()}return JSON.stringify({base,ov:(performance.now()-t)/200})})()`));
  ok(perf.ov < perf.base, 'a mouse move (overlay) must cost less than a full redraw');
  await E(`gcSet('DGS10 ; DFII10')`); await p.waitForTimeout(500); await p.screenshot({ path: path.join(out, 'formula.png') });
  // no data: both layers sized alike (the overlay used to stay 300x150)
  await E(`gcSet('NODATA')`); ok(await E(`(()=>{const a=$('#gc-cv'),b=$('#gc-ov');return a.width===b.width&&a.height===b.height})()`), 'with no data the overlay must be sized like the base');
  // themes: candles + EMAs on each one; the watermark follows the theme ink, the chart background stays the theme's
  const pal = await E(`(()=>{const o={};const t0=UIP.thm;for(const k of ['bbg','sok','nomura','graphite','phosphor','ledger','aurora','obsidian','swiss','cockpit','frost','frostd']){UIP.thm=k;applyUI();o[k]=[cssv('--ink'),gcCandle().bg]}UIP.thm=t0;applyUI();return JSON.stringify(o)})()`);
  await feed('BTC', '1h', 1500, false); await E(`GC.ema={20:1,50:1};GC.type='c';GC.scale='lin';GV.sp=7;gcDraw()`);
  for (const th of ['bbg', 'sok', 'nomura', 'graphite', 'phosphor', 'ledger', 'aurora', 'obsidian', 'swiss', 'cockpit', 'frost', 'frostd']) {
    await E(`UIP.thm='${th}';applyColors();applyUI();route()`); await p.waitForTimeout(60);
    ok(await E(`WM.k.startsWith(cssv('--ink'))`), th + ': watermark must be rebuilt with the theme ink');
    await p.screenshot({ path: path.join(out, 'theme-' + th + '.png') });
  }
  ok(Object.entries(JSON.parse(pal)).every(([k, [ink, bg]]) => { const L = h => { const m = h.replace('#', ''); const v = m.length === 3 ? m.split('').map(c => c + c) : m.match(/../g); return v.slice(0, 3).reduce((a, x) => a + parseInt(x, 16), 0) / 765 }; return Math.abs(L(ink) - L(bg)) > .5 }), 'axis ink must contrast with the chart background in every theme: ' + pal);
  await E(`UIP.thm='bbg';applyUI();route()`);
  errs.forEach(e => fail.push('console: ' + e));
  // device pixel ratio 1 / 1.5 and Look › Size 115 %: fresh pages, candles screenshot each
  for (const [dpr, zoom, th] of [[1, 100, 'bbg'], [1.5, 100, 'bbg'], [1.25, 115, 'frost'], [1.5, 85, 'swiss']]) {
    const q = await b.newPage({ viewport: { width: 1500, height: 900 }, deviceScaleFactor: dpr }); const er = [];
    q.on('console', m => { if (m.type() === 'error') er.push(m.text()); }); q.on('pageerror', e => er.push('PAGEERR ' + e.message));
    await q.addInitScript(([z, t]) => { localStorage.setItem('thm3', t); localStorage.setItem('uip', JSON.stringify({ font: 'sys', zoom: z, f40: 1 })) }, [zoom, th]);
    await q.goto('http://localhost:8799/index.html#studio'); await q.waitForTimeout(1500);
    const F = c => q.evaluate(c => __ev(c), c);
    await F(`(()=>{const ms=GCIVMS['15m'];let px=2400;const c=[];let t=Math.floor(Date.now()/ms)*ms-1499*ms;for(let i=0;i<1500;i++,t+=ms){const o=px;px=o+(Math.sin(i/37)+(Math.random()-.5))*px*.002;c.push([t,o,Math.max(o,px)+1.5,Math.min(o,px)-1.5,px,1e5*Math.random()])}S.hlc['GC|BTC|15m']={c,at:Date.now()};GC.iv='15m';GC.hm=0;GC.mc=0;GC.ema={20:1,50:1};GC.type='c';gcSet('BTC');GV.sp=6;gcDraw();$('#toast').classList.remove('show')})()`);
    const bx = await q.locator('#gc-cv').boundingBox(); await q.mouse.move(bx.x + bx.width * .6, bx.y + bx.height * .4); await q.waitForTimeout(80);
    ok(await F(`(()=>{const a=$('#gc-cv'),o=$('#gc-ov');return a.width===o.width&&a.height===o.height&&Math.abs(a.width-parseFloat(a.style.width)*devicePixelRatio*(UIP.zoom/100))<1.01})()`), `dpr ${dpr} zoom ${zoom}: canvas bitmap must match its box in device pixels`);
    ok(await F(`(()=>{const s=$('#gc-scl');return [...s.children].every(b=>b.scrollWidth<=b.clientWidth+1)})()`), `dpr ${dpr} zoom ${zoom}: % LOG AUTO must fit`);
    await q.screenshot({ path: path.join(out, `dpr${dpr}-z${zoom}-${th}.png`) });
    er.forEach(e => fail.push(`console (dpr ${dpr} zoom ${zoom}): ` + e)); await q.close();
  }
  console.log(JSON.stringify({ perf, screenshots: out }));
  await b.close(); srv.close(); fs.rmSync(site, { recursive: true, force: true });
  if (fail.length) { console.error('FAIL\n' + fail.join('\n')); process.exit(1); } console.log('PASS');
})().catch(e => { console.error(e); srv.close(); process.exit(1); });
