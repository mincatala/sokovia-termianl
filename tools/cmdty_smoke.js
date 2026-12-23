// Smoke test for COMMODITIES (curves, inventories, CFTC, who supplies) and FX › CARRY & VALUE / DOLLAR REGIME,
// Bonds › SUPPLY without the desktop engine. Feeds a synthetic {t:'cmdty'} message, BIS REER and TIPS series,
// Fed custody holdings and daily markets, opens every tab, checks for console errors and saves screenshots.
// Usage: node tools/cmdty_smoke.js [outDir]   (needs Playwright + Chromium; serves on port 8799)
const fs = require('fs'), path = require('path'), os = require('os'), http = require('http');
const { chromium } = require('playwright');
const root = path.resolve(__dirname, '..'), out = path.resolve(process.argv[2] || path.join(os.tmpdir(), 'cmdty-smoke'));
const site = fs.mkdtempSync(path.join(os.tmpdir(), 'site-'));
for (const f of fs.readdirSync(root)) if (/\.(html|js|json|png)$/.test(f)) fs.copyFileSync(path.join(root, f), path.join(site, f));
const ip = path.join(site, 'index.html'); const html = fs.readFileSync(ip, 'utf8');
const hook = 'window.__term={handle,S};';
if (!html.includes(hook)) { console.error('hook anchor not found'); process.exit(1); }
fs.writeFileSync(ip, html.replace(hook, hook + 'window.__ev=x=>eval(x);'));
fs.mkdirSync(out, { recursive: true });
const types = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.png': 'image/png' };
const srv = http.createServer((q, r) => { const f = path.join(site, decodeURIComponent(q.url.split('?')[0]).replace(/^\/+/, '') || 'index.html'); if (!f.startsWith(site) || !fs.existsSync(f)) { r.writeHead(404); r.end(); return; } r.writeHead(200, { 'Content-Type': types[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(r); }).listen(8799);
const fail = [], ok = (c, m) => { if (!c) fail.push(m); };
// synthetic data, built in the page
const FEED = `(()=>{let seed=7;const rnd=()=>{seed=(seed*16807)%2147483647;return seed/2147483647},gau=()=>Math.sqrt(-2*Math.log(rnd()))*Math.cos(2*Math.PI*rnd());
  const iso=t=>new Date(t).toISOString().slice(0,10);const days=[];let t=Date.UTC(2021,0,4);while(days.length<1500){const w=new Date(t).getUTCDay();if(w>0&&w<6)days.push(iso(t));t+=864e5}
  const syms=['^GSPC','GC=F','DX-Y.NYB','^VIX','EURUSD=X','JPY=X','AUDUSD=X',...FXP.map(p=>p[0])];const mkt={};
  for(const s of [...new Set(syms)]){let v=s==='GC=F'?1800:s==='^GSPC'?3800:s==='DX-Y.NYB'?95:s==='^VIX'?18:s==='JPY=X'?110:1;mkt[s]=days.map(d=>[d,Math.round((v*=Math.exp(gau()*.008+(s==='GC=F'?.0004:0)))*1e4)/1e4])}
  handle({t:'mkt',at:Date.now(),d:mkt});
  const ser=(id,base,vol,f)=>{const L=[];let v=base;for(let i=0;i<132;i++){v=Math.max(.1,v+gau()*vol);L.push(Math.round(v*100)/100)}S.macro.series[id]={id,n:id,a:'fx',t:'lvl',u:'index',f:f||'M',L0:'2016-01',L}};
  ['US','XM','JP','GB','CH','AU','NZ','CA','MX','CN'].forEach(c=>ser('RB'+c+'BIS',100,1.2));ser('DFII10',.5,.15,'D');
  const ym=n=>{const d=new Date();d.setUTCDate(1);d.setUTCMonth(d.getUTCMonth()+n);return d.toISOString().slice(0,7)};const last=iso(Date.now()-864e5);
  const crv={},hist={},cot={},names={CL:['WTI crude','$/bbl'],BZ:['Brent crude','$/bbl'],NG:['Natural gas (Henry Hub)','$/MMBtu'],GC:['Gold','$/oz'],SI:['Silver','$/oz'],HG:['Copper','$/lb'],ZC:['Corn','¢/bu'],ZS:['Soybeans','¢/bu'],ZW:['Wheat (SRW)','¢/bu']};
  Object.entries({CL:[70,-.6],BZ:[74,-.5],NG:[3.4,.9],GC:[2600,.35],SI:[31,.4],HG:[4.3,.25],ZC:[440,.8],ZS:[1000,.3],ZW:[540,1.1]}).forEach(([k,[p0,sl]])=>{
    const pts=Array.from({length:12},(_,i)=>[ym(i+1),Math.round(p0*(1+sl*i/100)*100)/100,Math.round(p0*.97*(1+sl*.8*i/100)*100)/100]);
    let v=p0;crv[k]={d:last,pts,f1:days.slice(-70).map(d=>[d,v*=Math.exp(gau()*.015)])};hist[k]=days.slice(-200).map(d=>[d,sl*12+gau(),-sl*12+gau()]);
    let mm=10,pm=-20;cot[k]=Array.from({length:200},(_,i)=>[iso(Date.UTC(2023,0,3)+i*7*864e5),mm+=gau()*2,pm+=gau()*2,gau()*5+5,300000])});
  const inv={},inames={crude:['US crude ex-SPR','mb'],cush:['Cushing crude','mb'],gaso:['Gasoline','mb'],dist:['Distillates','mb'],spr:['Strategic reserve (SPR)','mb'],gas:['Natural gas storage (L48)','bcf']};
  Object.entries({crude:[430000,8000],cush:[30000,4000],gaso:[230000,12000],dist:[120000,10000],spr:[380000,500],gas:[3000,900]}).forEach(([k,[b,a]])=>{inv[k]=Array.from({length:320},(_,i)=>{const d=iso(Date.UTC(2020,11,4)+i*7*864e5);return[d,Math.round(b+a*Math.sin(i/52*2*Math.PI)+gau()*a*.1)]})});
  handle({t:'cmdty',at:Date.now(),crv,hist,inv,cot,names,inames,eia:true});
  S.treas=S.treas||{};S.treas.cust=Array.from({length:160},(_,i)=>[iso(Date.UTC(2023,11,6)+i*7*864e5),2900-i*2+gau()*8]);
  S.treas.cot={TU:[],TY:[],US:[],ES:[],NQ:[],EC:[]};S.treas.names={};for(const k in S.treas.cot)S.treas.cot[k]=Array.from({length:60},(_,i)=>[iso(Date.UTC(2025,0,7)+i*7*864e5),gau()*10,gau()*10,gau()*10]);
  return Object.keys(crv).length})()`;
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1500, height: 1000 }, deviceScaleFactor: 1 }); const errs = [];
  p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); }); p.on('pageerror', e => errs.push('PAGEERR ' + e.message));
  const E = c => p.evaluate(c => __ev(c), c);
  await p.goto('http://localhost:8799/index.html#cmdty'); await p.waitForTimeout(3000);
  await E(`if(!S.macro)S.macro={series:{},at:Date.now()};0`);
  ok(await E(FEED) === 9, 'feed');
  const shots = [['cmdty/curve', '#cm-curve'], ['cmdty/inv', '#cm-inv'], ['cmdty/pos', '#cm-pos'], ['cmdty/supply', '#v-cmdty [data-sec="supply"]'], ['fx/rates', '#fx-rates'], ['fx/regime', '#fx-regime'], ['bonds/supply', '#v-bonds'], ['flow/cta', '#v-flow']];
  for (const [h, sel] of shots) {
    await p.evaluate(h => { location.hash = '#' + h; }, h); await p.waitForTimeout(1200);
    const loc = p.locator(sel).first(); const txt = (await loc.count()) ? await loc.innerText() : '';
    ok(txt.length > 150, h + ' is empty'); ok(!/NaN|undefined|Infinity/.test(txt), h + ' shows NaN/undefined');
    await p.screenshot({ path: path.join(out, h.replace('/', '-') + '.png'), fullPage: true });
  }
  await p.evaluate(() => { location.hash = '#fx/corr'; }); await p.waitForTimeout(800);
  ok(await p.evaluate(() => location.hash) === '#brain/xasset', '#fx/corr must redirect to Brain › CROSS-ASSET');
  errs.forEach(e => fail.push('console: ' + e));
  console.log(JSON.stringify({ screenshots: out }));
  await b.close(); srv.close(); fs.rmSync(site, { recursive: true, force: true });
  if (fail.length) { console.error('FAIL\n' + fail.join('\n')); process.exit(1); } console.log('PASS');
})().catch(e => { console.error(e); srv.close(); process.exit(1); });
