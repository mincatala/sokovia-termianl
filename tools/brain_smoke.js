// Smoke test for Brain · REGIME, CROSS-ASSET and RISK without the desktop engine.
// Copies the site to a temp folder, exposes an eval hook in the main script's block scope, feeds a synthetic
// regime (macro.regime), five years of daily market series with a factor structure (mkt) and a long history (xhist),
// then opens the three tabs, checks for console errors and saves screenshots.
// Usage: node tools/brain_smoke.js [outDir]   (needs Playwright + Chromium; serves on port 8798)
const fs = require('fs'), path = require('path'), os = require('os'), http = require('http');
const { chromium } = require('playwright');
const root = path.resolve(__dirname, '..'), out = path.resolve(process.argv[2] || path.join(os.tmpdir(), 'brain-smoke'));
const site = fs.mkdtempSync(path.join(os.tmpdir(), 'site-'));
for (const f of fs.readdirSync(root)) if (/\.(html|js|json|png)$/.test(f)) fs.copyFileSync(path.join(root, f), path.join(site, f));
const ip = path.join(site, 'index.html'); const html = fs.readFileSync(ip, 'utf8');
const hook = 'window.__term={handle,S};';
if (!html.includes(hook)) { console.error('hook anchor not found'); process.exit(1); }
fs.writeFileSync(ip, html.replace(hook, hook + 'window.__ev=x=>eval(x);'));
fs.mkdirSync(out, { recursive: true });
const types = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.png': 'image/png' };
const srv = http.createServer((q, r) => { const f = path.join(site, decodeURIComponent(q.url.split('?')[0]).replace(/^\/+/, '') || 'index.html'); if (!f.startsWith(site) || !fs.existsSync(f)) { r.writeHead(404); r.end(); return; } r.writeHead(200, { 'Content-Type': types[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(r); }).listen(8798);
const fail = [], ok = (c, m) => { if (!c) fail.push(m); };
// synthetic data, built in the page
const FEED = `(()=>{let seed=11;const rnd=()=>{seed=(seed*16807)%2147483647;return seed/2147483647},gau=()=>Math.sqrt(-2*Math.log(rnd()))*Math.cos(2*Math.PI*rnd());
  const syms=[...new Set([...XA_U,'^GSPC','^NDX','^TNX','^VIX','ZN=F','GC=F','CL=F','HG=F','DX-Y.NYB','NZDUSD=X','CAD=X','^RUT'])];
  const beta=Object.fromEntries(syms.map(s=>[s,[/^X|SPY|QQQ|IWM|RSP|SMH|KRE|XHB|MTUM|EEM|STOXX|N225|GSPC|NDX|BTC|HYG/.test(s)?1:-.2,/TLT|IEF|LQD|ZN/.test(s)?1:0,/GLD|SI=|GC=|CPER|HG=|USO|CL=/.test(s)?1:0]]));
  const d=[];let t=new Date(Date.UTC(2021,11,1));while(d.length<1300){const w=t.getUTCDay();if(w>0&&w<6)d.push(t.toISOString().slice(0,10));t=new Date(+t+864e5)}
  const px=Object.fromEntries(syms.map(s=>[s,/\\^TNX/.test(s)?4:/\\^VIX/.test(s)?18:100])),mkt={};syms.forEach(s=>mkt[s]=[]);
  let co=0;for(const day of d){const f=[gau()*.01,gau()*.006,gau()*.008];co+=gau()*.002;for(const s of syms){const b=beta[s];if(/\\^TNX/.test(s))px[s]=Math.max(.5,px[s]+gau()*.05);else if(/\\^VIX/.test(s))px[s]=Math.max(9,px[s]*(1+gau()*.05));else{let r=b[0]*f[0]+b[1]*f[1]+b[2]*f[2]+gau()*.006;if(s==='SI=F')r=f[2]*1.1+co*0.3+gau()*.004;if(s==='GLD')r=f[2]+co*0.3+gau()*.002;px[s]*=Math.exp(r)}mkt[s].push([day,Math.round(px[s]*1e4)/1e4])}}
  handle({t:'mkt',at:Date.now(),d:mkt});
  // regime: persistent labels since 1999
  let st=0,lab='';for(let i=0;i<335;i++){if(rnd()<.06)st=Math.floor(rnd()*4);lab+='redx'[st]}
  const pf=[];for(let i=0;i<60;i++){const k='redx'.indexOf(lab[lab.length-60+i]),p=[.05,.05,.05,.05];p[k]=.85;pf.push(p)}
  const T=[[.9,.04,.02,.04],[.05,.85,.06,.04],[.02,.05,.88,.05],[.05,.02,.05,.88]];
  S.macro.regime={v:1,m0:'1999-01',last:'2026-11',n:335,lab,cur:RG_K['redx'.indexOf(lab.at(-1))],run:5,p:pf.at(-1),ps:pf.at(-1),ahead:{1:[.3,.2,.3,.2],3:[.3,.2,.3,.2],6:[.28,.22,.3,.2]},T,dur:T.map((r,i)=>1/(1-r[i])),freq:[.3,.15,.25,.3],mu:[[.3,-.4],[.4,.5],[-.6,.4],[-.5,-.4]],pf,x:[],ll:-500};
  // long history
  const mr={},sw={},win=[['gfc','Lehman to the low (2008-09)','2008-09-12','2009-03-09'],['covid','Covid crash (2020)','2020-02-19','2020-03-23'],['r22','Rates shock (2022)','2022-01-03','2022-10-12']];
  for(const s of syms){mr[s]=Array.from({length:335},(_,i)=>s==='BTC-USD'&&i<130?null:Math.round(gau()*400)/100);sw[s]=win.map((w,i)=>s==='BTC-USD'&&i===0?null:[Math.round(gau()*2000)/100,-Math.abs(Math.round(gau()*2000)/100)])}
  handle({t:'xhist',at:Date.now(),m0:'1999-01',n:335,win,mr,st:sw});return syms.length})()`;
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1500, height: 1000 }, deviceScaleFactor: 1 }); const errs = [];
  p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); }); p.on('pageerror', e => errs.push('PAGEERR ' + e.message));
  const E = c => p.evaluate(c => __ev(c), c);
  await p.goto('http://localhost:8798/index.html#brain/net'); await p.waitForTimeout(3000);
  await E(`if(!S.macro)S.macro={series:{},at:Date.now()};0`);
  ok(await E(FEED) > 40, 'feed');
  const t0 = Date.now();
  await p.evaluate(() => { location.hash = '#brain/tri'; }); await p.waitForTimeout(600);
  ok(await p.evaluate(() => location.hash) === '#brain/regime', '#brain/tri must redirect to #brain/regime');
  for (const k of ['regime', 'xasset', 'risk']) {
    await p.evaluate(k => { location.hash = '#brain/' + k; }, k); await p.waitForTimeout(1200);
    const txt = await p.locator('#br-' + k).innerText(); ok(txt.length > 200, k + ' tab is empty'); ok(!/NaN|undefined/.test(txt), k + ' shows NaN/undefined');
    await p.screenshot({ path: path.join(out, k + '.png'), fullPage: true });
    if (k === 'xasset') { // v58: systematic positioning replaces Relations
      const sy = await p.locator('#xa-sys').innerText().catch(() => ''); ok(/THE READ/.test(sy) && /Risk parity/i.test(sy) && /Next week/i.test(sy), 'systematic positioning block');
      ok(!/NaN|undefined|Infinity/.test(sy), 'systematic block shows NaN/undefined'); ok(await p.locator('#sys-ag path').count() > 0, 'systematic exposure chart drawn');
      ok(await p.locator('#xa-rel').count() === 0, 'Relations must be gone');
      ok(await p.locator('#xa-sys table').nth(1).locator('tbody tr').count() === 3, 'risk parity has 3 legs');
      await p.locator('#xa-sys').screenshot({ path: path.join(out, 'xasset-sys.png') });
    }
  }
  // v66: HEDGE TEAM — preview desk, then a synthetic record (two decisions, fills) for the books and the scoreboard
  await p.evaluate(() => { location.hash = '#brain/hedge'; }); await p.waitForTimeout(1500);
  let ht = await p.locator('#br-hedge').innerText(); ok(/Macro strategist/.test(ht) && /Risk chief/.test(ht) && /Devil/.test(ht) && /preview/i.test(ht), 'hedge desk preview'); ok(!/NaN|undefined|Infinity/.test(ht), 'hedge preview shows NaN/undefined');
  const hb = await E(`(()=>{const days=htSer('SPY').map(x=>x[0]);const d1=days.at(-60),d2=days.at(-30);const D=htDesk();if(!D)return 'no desk';
    const mkD=(day,w)=>({...D,day,ts:htClose('SPY',day)-36e5,act:'trade',tgt:w,h:'h'+day});const a=mkD(d1,{SPY:.3,TLT:.2,'BTC-USD':.1}),b=mkD(d2,{GLD:.25,QQQ:.25});
    const px=day=>Object.fromEntries(HT_U.map(([s])=>[s,htPx(s,day)]).filter(x=>x[1]));S.mkt.at=Date.now();
    HT.log=[a,{k:'fill',ref:a.h,F:d1,px:px(d1)},b,{k:'fill',ref:b.h,F:d2,px:px(d2)}];HT.src='engine';const B=htBook('team'),SP=htBook('spy');brainRender();
    return [B.started,B.n,Math.round(B.w.GLD*100),Math.round(SP.ret*1e4),B.trades].join(',')})()`);
  ok(/^true,60,[1-3]\d,-?\d+,[5-9]$/.test(hb), 'hedge book from a synthetic record: ' + hb);
  await p.waitForTimeout(800); ht = await p.locator('#br-hedge').innerText();
  ok(/scoreboard/i.test(ht), 'hedge scoreboard'); ok(/bought and held/.test(ht), 'hedge spy row'); ok(!/NaN|undefined|Infinity/.test(ht), 'hedge record NaN: '+(ht.match(/.{40}(NaN|undefined|Infinity).{20}/)||[''])[0]); ok(await p.locator('#ht-eq path').count() > 0, 'hedge equity chart drawn');
  await p.screenshot({ path: path.join(out, 'hedge.png'), fullPage: true });
  await E(`HT.log=[];0`);
  // v48: NETWORK and TRACK RECORD with a synthetic forecast history
  await E(`(()=>{const d=[];for(let i=0;i<120;i++){const k=new Date(Date.UTC(2016,i,1)).toISOString().slice(0,7),a=.2+Math.sin(i/5)*.1;d.push([k,a,a+.03,a-.05])}
    S.macro.fcst={at:Date.now(),m:{cpi:{f:.2,se:.18,n:230,from:'2005-02',rmse:.18,rmseN:.3,skill:.4,p:.001,hit:.6,naive:'last print',target:'2026-12',unit:'%'}}};handle({t:'fchist',at:Date.now(),oos:{cpi:{cols:['actual','forecast','naive'],d}},log:[]});return 1})()`);
  await p.evaluate(() => { location.hash = '#brain/net'; }); await p.waitForTimeout(1200);
  ok(await p.locator('#bn-svg [data-n]').count() === 14, 'network must have 14 nodes');
  await p.click('#bn-svg [data-n="infl"]'); await p.waitForTimeout(600);
  const pn = await p.locator('#bn-p').innerText(); ok(/What it is/i.test(pn) && !/Sokovia forecast/i.test(pn) && /Connected to/i.test(pn), 'node panel rows'); ok(!/NaN|undefined/.test(pn), 'node panel shows NaN/undefined');
  await p.screenshot({ path: path.join(out, 'net.png'), fullPage: true });
  // v60: RECORD moved to Edge › MODEL HONESTY; #brain/track redirects there
  await p.evaluate(() => { location.hash = '#brain/track'; }); await p.waitForTimeout(1200);
  ok(await p.evaluate(() => location.hash) === '#edge/honesty', '#brain/track must redirect to #edge/honesty');
  const tr = await p.locator('#edge-honesty').innerText(); ok(/Every Sokovia model/i.test(tr) && /Headline CPI/.test(tr), 'honesty scorecard'); ok(!/NaN|undefined/.test(tr), 'honesty shows NaN/undefined');
  await p.screenshot({ path: path.join(out, 'honesty.png'), fullPage: true });
  for (const k of ['mine']) {
    await p.evaluate(k => { location.hash = '#edge/' + k; }, k); await p.waitForTimeout(900);
    const t = await p.locator('#edge-' + k).innerText(); ok(t.length > 200, 'edge/' + k + ' empty'); ok(!/NaN|undefined/.test(t), 'edge/' + k + ' shows NaN/undefined');
    await p.screenshot({ path: path.join(out, 'edge-' + k + '.png'), fullPage: true });
  }
  ok(await p.locator('[data-sec="track"]').count() === 0, 'RECORD tab must be gone from Brain');
  const ms = await E(`(()=>{XA.c={};const t=performance.now();xaCalc();return Math.round(performance.now()-t)})()`);
  ok(ms < 4000, 'cross-asset calc too slow: ' + ms + ' ms');
  // edit the portfolio: add a market and change a weight
  await E(`RK.pf.push(['BTC-USD',5]);RK.pf[0][1]=50;brainX();0`); await p.waitForTimeout(300);
  ok(/Bitcoin/.test(await p.locator('#br-risk').innerText()), 'portfolio edit');
  ok(await E(`phaseAt('2026-11')===rgAt('2026-11')`), 'phaseAt must follow the regime model');
  errs.forEach(e => fail.push('console: ' + e));
  console.log(JSON.stringify({ xaMs: ms, screenshots: out, took: Date.now() - t0 }));
  await b.close(); srv.close(); fs.rmSync(site, { recursive: true, force: true });
  if (fail.length) { console.error('FAIL\n' + fail.join('\n')); process.exit(1); } console.log('PASS');
})().catch(e => { console.error(e); srv.close(); process.exit(1); });
