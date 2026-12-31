// Smoke test for the Charts canvas without the desktop engine.
// Copies the site to a temp folder, exposes an eval hook inside the main script's block scope,
// feeds synthetic Hyperliquid-shaped candles and checks the view model, then saves screenshots.
// Usage: node tools/charts_smoke.js [outDir]   (needs Playwright + Chromium; serves on port 8799)
// CS52ONLY=1 runs only the v52 pools / candles part; CS52SHOTS=<dir> copies its named screenshots there once at the end
const fs = require('fs'), path = require('path'), os = require('os'), http = require('http');
const { chromium } = require('playwright');
const root = path.resolve(__dirname, '..'), out = path.resolve(process.argv[2] || path.join(os.tmpdir(), 'charts-smoke'));
const site = fs.mkdtempSync(path.join(os.tmpdir(), 'site-'));
for (const f of fs.readdirSync(root)) if (/\.(html|js|json|png)$/.test(f)) fs.copyFileSync(path.join(root, f), path.join(site, f));
const ip = path.join(site, 'index.html'); let html = fs.readFileSync(process.env.CSHTML ? path.resolve(process.env.CSHTML) : ip, 'utf8');// CSHTML=<file>: test another page (the before / after pair)
const hook = 'window.__term={handle,S};';
if (!html.includes(hook)) { console.error('hook anchor not found'); process.exit(1); }
fs.writeFileSync(ip, html.replace(hook, hook + 'window.__ev=x=>eval(x);'));
fs.mkdirSync(out, { recursive: true });
const types = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.png': 'image/png' };
const srv = http.createServer((q, r) => { const f = path.join(site, decodeURIComponent(q.url.split('?')[0].split('#')[0]).replace(/^\/+/, '') || 'index.html'); if (!f.startsWith(site) || !fs.existsSync(f)) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'content-type': types[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(r); }).listen(8799);
const fail = [];
const ok = (c, m) => { if (!c) fail.push(m); };
// v67 tick stability: fire 60 synthetic hlk ticks on the last bar and diff the base canvas device pixel by device pixel after each one.
// Allowed to change: the live candle column (± half a bar), its volume bar and the 20-bar MA's last segment, the «Vol …» read-out, the region right of the last bar
// (halo, live pool run-on), the last-price tag row on the axis, and the rows of a pool the live bar actually consumed. Everything else counts as «out».
const TICK = (mode, nT, keep) => `(async()=>{const raf=()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));const cv=$('#gc-cv'),g=cv.getContext('2d',{willReadFrequently:true});
  GV.ys=null;GV.right=null;GV.sp=6;gcDraw();if('${mode}'==='free'){const Q=GV.q,r=Q.fb-Q.fa;GV.ys={sc:Q.sc,a:Q.fa-r*.06,b:Q.fb+r*.04};gcDraw()}await raf();
  let seed=5;const R=()=>{seed=(seed*16807)%2147483647;return seed/2147483647};const c=S.hlc[gcKey()].c,n=c.length;
  const Q0=GV.q;let vlo=Infinity,vhi=-Infinity;for(let j=0;j<Q0.ser.length-1;j++){if(Q0.X(j)<0)continue;const k=Q0.ser[j];vlo=Math.min(vlo,k[3]);vhi=Math.max(vhi,k[2])}const stp=(vhi-vlo)*.004;
  const W=cv.width,H=cv.height,d=W/Q0.W;let prev=g.getImageData(0,0,W,H).data;const st=()=>JSON.stringify([GV.q.fa,GV.q.fb]),lk=()=>(typeof LMC!=='undefined'?LMC.k:'')+'#'+(typeof LMZC!=='undefined'?LMZC.k:''),cut=()=>JSON.stringify(GV.lmCut||null),pil=()=>JSON.stringify((GV.lmPills||[]).map(p=>[p.y,p.x,p.w,p.z.usd]));
  const tot={out:0,live:0,right:0,tag:0,vtxt:0,cons:0},sub={header:0,plot:0,strip:0,axis:0,volpane:0,volaxis:0,time:0},ev={refit:0,grid:0,cut:0,pills:0,vmax:0,consTicks:0,draws:0,skipped:0},per=[],frames=[],bad=[];
  const d0=gcDraw.n||0,k0=GV.tkSkip||0;
  for(let t=0;t<${nT};t++){const L=c[n-1],Q=GV.q;let px=L[4]+(R()-.5)*2*stp;const u=R();if(u<.08)px=L[2]+stp*.5;else if(u<.16)px=L[3]-stp*.5;px=Math.max(vlo+stp,Math.min(vhi-stp,px));
    const k=[L[0],L[1],Math.max(L[2],px),Math.min(L[3],px),px,(L[5]||0)*(1+.002*R())];
    const zl=(GV.lmZD||[]).filter(z=>z.live).map(z=>[z.p0,z.p1]),cons=zl.filter(([a,b])=>k[2]>=a&&k[3]<=b&&!(L[2]>=a&&L[3]<=b));if(cons.length)ev.consTicks++;
    const s0=st(),l0=lk(),c0=cut(),p0=pil(),v0=GV.vmax,y0=Q.Y(L[4]);
    onHlk({coin:gcCoin(),interval:GC.iv,k});await raf();const Q1=GV.q;
    if(st()!==s0)ev.refit++;if(lk()!==l0)ev.grid++;if(cut()!==c0)ev.cut++;if(pil()!==p0)ev.pills++;if(GV.vmax!==v0)ev.vmax++;
    const cur=g.getImageData(0,0,W,H).data,iL=Q1.ser.length-1,xL=Q1.X(iL),hw=Q1.step/2+1.5,xP=Q1.X(iL-1),y1=Q1.Y(k[4]),ta=Math.min(y0,y1)-9-9,tb=Math.max(y0,y1)+21+9;
    const cy=cons.map(([a,b])=>[Math.min(Q1.Y(a),Q1.Y(b))-3,Math.max(Q1.Y(a),Q1.Y(b))+3]),cs=[],M1=GV.lmM,hb=M1?Math.abs(Q1.Y(M1.k0*M1.bs)-Q1.Y((M1.k0+1)*M1.bs))*d:0,ex=M1?((hb>0&&hb<2?Math.ceil(2/hb):1)+1)*hb/d+2:3;if(k[2]>L[2])cs.push([Q1.Y(k[2])-ex,Q1.Y(L[2])+ex]);if(k[3]<L[3])cs.push([Q1.Y(L[3])-ex,Q1.Y(k[3])+ex]);const o={out:0},img=${keep?1:0}&&t>=20&&t<30?new Uint8ClampedArray(cur):null;
    for(let i=0,p=0;i<W*H;i++,p+=4){if(cur[p]===prev[p]&&cur[p+1]===prev[p+1]&&cur[p+2]===prev[p+2])continue;const x=(i%W)/d,y=Math.floor(i/W)/d;let r;
      if(x<Q1.PW&&Math.abs(x-xL)<=hw&&y>=Q1.TOP&&y<=Q1.HB)r='live';else if(x<Q1.PW&&y>Q1.PH+8&&y<=Q1.HB&&x>=xP-1&&x<=xL+hw)r='live';else if(x<Q1.PW&&y>Q1.PH+8&&y<Q1.PH+27&&x<420)r='vtxt';
      else if(x>xL+hw&&x<Q1.PW-(typeof LMSW!=='undefined'&&GV.lmZD?LMSW:0)&&y>=Q1.TOP&&y<=Q1.PH)r='right';else if(x>=Q1.PW&&y>=ta&&y<=tb&&y<Q1.HB)r='tag';else if(x<Q1.PW&&cy.some(([a,b])=>y>=a&&y<=b))r='cons';else if(x>=Q1.PW-LMSW&&x<Q1.PW&&cs.some(([a,b])=>y>=a&&y<=b))r='cons';
      else{r='out';const sb=y<Q1.TOP?'header':y>=Q1.HB?'time':x>=Q1.PW?(y>Q1.PH+8?'volaxis':'axis'):y>Q1.PH+8?'volpane':x>=Q1.PW-LMSW?'strip':'plot';sub[sb]++;o.out++;if(bad.length<6)bad.push([t,sb,Math.round(x),Math.round(y)])}
      tot[r]++;if(img){img[p]=255;img[p+1]=0;img[p+2]=0;img[p+3]=255}}
    per.push(o.out);if(img){const oc=new OffscreenCanvas(W,H),og=oc.getContext('2d');const id=new ImageData(new Uint8ClampedArray(cur),W,H);og.putImageData(id,0,0);const f1=await oc.convertToBlob({type:'image/png'});og.putImageData(new ImageData(img,W,H),0,0);const f2=await oc.convertToBlob({type:'image/png'});
      const b64=async bb=>{const a=new Uint8Array(await bb.arrayBuffer());let s='';for(let i=0;i<a.length;i+=32768)s+=String.fromCharCode.apply(null,a.subarray(i,i+32768));return btoa(s)};frames.push([await b64(f1),await b64(f2)])}
    prev=cur}
  ev.draws=(gcDraw.n||0)-d0;ev.skipped=(GV.tkSkip||0)-k0;
  // the same candle again: nothing on the base changes, so no base redraw at all (overlay only)
  {const L=c[n-1],dn=gcDraw.n;onHlk({coin:gcCoin(),interval:GC.iv,k:L.slice()});await raf();ev.sameSkip=gcDraw.n===dn?1:0}
  // Auto hysteresis: a new high inside the held range keeps the range, one above it refits; the volume scale ignores the live bar
  if('${mode}'==='auto'){const L=c[n-1],Q=GV.q,s0=JSON.stringify([Q.fa,Q.fb]),top=Q.Yinv(Q.TOP),v0=GV.vmax;const hIn=Q.hiC+(top-Q.hiC)*.4;
    onHlk({coin:gcCoin(),interval:GC.iv,k:[L[0],L[1],hIn,L[3],hIn,(L[5]||0)*50]});await raf();ev.holdIn=JSON.stringify([GV.q.fa,GV.q.fb])===s0?1:0;ev.vmaxHold=GV.vmax===v0?1:0;
    // a live pool the bar in progress trades into ends at that bar (no run-on, no pill) without rebuilding the grid
    {const L=c[n-1],P=L[4],Za=(GV.lmZD||[]).filter(z=>z.live&&z.p0>P).sort((a,b)=>a.p0-b.p0),z=Za.find(z=>GV.lmPills.some(p=>p.z===z))||Za[0];if(z){const k0=LMC.k;const h=z.p0+(z.p1-z.p0)*.3;onHlk({coin:gcCoin(),interval:GC.iv,k:[L[0],L[1],Math.max(L[2],h),L[3],h,L[5]]});await raf();ev.consume=JSON.stringify({ended:!z.live&&z.live0===1,noPill:!GV.lmPills.some(p=>p.z===z),noRebuild:LMC.k===k0,still:GV.lmZD.includes(z)})}else ev.consume='no pool with a pill above'}
    const L2=c[n-1],hOut=top+(top-Q.hiC)*.5;onHlk({coin:gcCoin(),interval:GC.iv,k:[L2[0],L2[1],hOut,L2[3],hOut,L2[5]]});await raf();ev.refitOut=GV.q.Yinv(GV.q.TOP)>=hOut?1:0}return JSON.stringify({mode:'${mode}',dpr:devicePixelRatio,tot,sub,ev,per,bad,frames,geo:{PW:GV.q.PW,TOP:GV.q.TOP,PH:GV.q.PH,HB:GV.q.HB,W:GV.q.W,xL:GV.q.X(GV.q.ser.length-1),d}})})()`;
async function tickSuite(b, LIQ52) {
  const rep = [], keepDir = process.env.CSTICKOUT;
  for (const dpr of [1, 1.25, 1.5, 2]) for (const mode of ['auto', 'free']) {
    const q = await b.newPage({ viewport: { width: 1500, height: 900 }, deviceScaleFactor: dpr }); const er = [];
    q.on('console', m => { if (m.type() === 'error') er.push(m.text()); }); q.on('pageerror', e => er.push('PAGEERR ' + e.message));
    await q.addInitScript(() => { localStorage.setItem('thm3', 'bbg'); localStorage.setItem('uip', JSON.stringify({ font: 'sys', zoom: 100, f40: 1 })) });
    await q.goto('http://localhost:8799/index.html#studio'); await q.waitForTimeout(1500);
    const F = c => q.evaluate(c => __ev(c), c);
    await F(LIQ52); await F(`GC.side=0;gcSide();gcLayout();$('#toast')?.classList.remove('show')`); await q.mouse.move(2, 2); await q.waitForTimeout(250);
    const keep = !!keepDir && dpr === 1;
    const r = JSON.parse(await F(TICK(mode, 60, keep)));
    if (keep) { fs.mkdirSync(keepDir, { recursive: true }); r.frames.forEach(([a, dd], i) => { fs.writeFileSync(path.join(keepDir, `${mode}-f${i}.png`), Buffer.from(a, 'base64')); fs.writeFileSync(path.join(keepDir, `${mode}-d${i}.png`), Buffer.from(dd, 'base64')); }); fs.writeFileSync(path.join(keepDir, `${mode}-geo.json`), JSON.stringify(r.geo)); }
    if (keep && mode === 'free') { await F(`(()=>{GV.right=null;GV.sp=6;GV.ys=null;gcDraw();const Q=GV.q,r=Q.fb-Q.fa;GV.ys={sc:Q.sc,a:Q.fa-r*1.2,b:Q.fb+r*1.2};gcDraw();GV.mx=null;gcCross()})()`); await q.waitForTimeout(100); await q.locator('#gc-cv').screenshot({ path: path.join(keepDir, 'thin-pools.png') }); }
    delete r.frames; rep.push(r);
    console.log('tick', JSON.stringify({ dpr, mode, out: r.tot.out, sub: r.sub, live: r.tot.live, right: r.tot.right, tag: r.tot.tag, vtxt: r.tot.vtxt, cons: r.tot.cons, ev: r.ev, ticksWithOut: r.per.filter(x => x).length, bad: r.bad }));
    ok(r.tot.out === 0, `tick stability (dpr ${dpr}, ${mode} scale): ${r.tot.out} device px changed outside the live areas ` + JSON.stringify({ sub: r.sub, ev: r.ev, bad: r.bad }));
    ok(r.tot.live > 0, `tick stability (dpr ${dpr}, ${mode}): the live candle must move`);
    ok(r.ev.grid === 0 && r.ev.cut === 0 && r.ev.vmax === 0 && (mode !== 'auto' || r.ev.refit === 0), `tick stability (dpr ${dpr}, ${mode}): ticks inside the range must not rebuild pools, recolour tiers, rescale volume or refit: ` + JSON.stringify(r.ev));
    ok(r.ev.sameSkip === 1, `tick stability (dpr ${dpr}, ${mode}): a tick that changes nothing drawn must not redraw the base`);
    if (mode === 'auto') ok(r.ev.consume === JSON.stringify({ ended: true, noPill: true, noRebuild: true, still: true }), `live bar into a pool (dpr ${dpr}): the pool must end there, lose its pill and keep its tier, with no grid rebuild: ` + r.ev.consume);
    if (mode === 'auto') ok(r.ev.holdIn === 1 && r.ev.refitOut === 1 && r.ev.vmaxHold === 1, `Auto hysteresis (dpr ${dpr}): hold inside the range, refit outside, volume scale from closed bars: ` + JSON.stringify(r.ev));
    er.forEach(e => fail.push(`console (tick dpr ${dpr} ${mode}): ` + e)); await q.close();
  }
  return rep;
}
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1500, height: 900 }, deviceScaleFactor: 1.25 }); const errs = [];
  p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); }); p.on('pageerror', e => errs.push('PAGEERR ' + e.message));
  const E = c => p.evaluate(c => __ev(c), c);
  await p.goto('http://localhost:8799/index.html#studio'); await p.waitForTimeout(2500);
  const feed = (sym, iv, n, wk) => E(`(()=>{const ms=GCIVMS['${iv}'];let px=2400;const c=[],arr=[];let t=Math.floor(Date.now()/ms)*ms;while(arr.length<${n}){const d=new Date(t);if(!${wk}||d.getUTCDay()%6)arr.push(t);t-=ms}arr.reverse();
    for(const ts of arr){const o=px;px=o+(Math.random()-.5)*px*.004;c.push([ts,o,Math.max(o,px)+2,Math.min(o,px)-2,px,1e5*Math.random()])}
    S.hlc['GC|${sym}|${iv}']={c,at:Date.now()};GC.iv='${iv}';GC.hm=0;GC.mc=0;gcSet('${sym}');return c.length})()`);
  let perf = {};
  if (!process.env.CS52ONLY && !process.env.CSTICK) {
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
  perf = JSON.parse(await E(`(()=>{let t=performance.now();for(let i=0;i<20;i++)gcDraw();const base=(performance.now()-t)/20;t=performance.now();for(let i=0;i<200;i++){GV.mx=200+i;GV.my=300;gcCross()}return JSON.stringify({base,ov:(performance.now()-t)/200})})()`));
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
  for (const [dpr, zoom, th] of [[1, 100, 'bbg'], [1.25, 100, 'bbg'], [1.5, 100, 'bbg'], [2, 100, 'bbg'], [1.25, 115, 'frost'], [1.5, 85, 'swiss']]) {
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
  // ---- v51: liquidation heatmap (OI × leverage by exchange), order-flow patterns, crisp rendering at dpr 1 / 1.25 / 2, dark and light
  const LIQSET = `(()=>{const ms=6e4,n=1500;let px=60000;const c=[];let t=Math.floor(Date.now()/ms)*ms-(n-1)*ms;let seed=7;const R=()=>{seed=(seed*16807)%2147483647;return seed/2147483647};
    for(let i=0;i<n;i++,t+=ms){const o=px;let ch=(R()-.5)*px*.0016+px*.00002+Math.sin(i/90)*px*.0002;if(i>=n-450&&i<n-140)ch=(R()-.5)*px*.0008+(c[n-451]?.[4]-px||0)*.05;if(i===n-140)ch=-px*.028;if(i===n-139)ch=-px*.004;px=o+ch;const h=Math.max(o,px)+px*.0004*R(),l=Math.min(o,px)-px*.0004*R()-(i===n-140?px*.004:0);c.push([t,o,h,l,px,2e6*(.5+R())*(i===n-140?12:1)])}
    S.hlc['GC|BTC|1m']={c,at:Date.now()};const T0=c[0][0];
    // OI: Binance and Bybit every 5 min (coarser than the bar), Hyperliquid every minute for the last 600 bars, OKX empty with an error
    const mk=(step,from,base)=>{const a=[];let oi=base;for(let i=from;i<n;i+=step){const k=c[i];oi*=1+(R()-.45)*.004+(i>=n-450&&i<n-140?.0015*step:0);if(i>=n-141&&i<=n-139)oi*=.95;a.push([k[0]+ms-1,oi])}return a};
    // v69: Gate (history every 5 min), Deribit (inverse, own 1-minute record), Bitget still recording; Binance taker buy/sell every 5 min, account long share (Binance, Bybit), HL max leverage
    const tk=[],ls=[],lb=[];for(let i=0;i<n;i+=5){const k=c[i];tk.push([k[0],Math.round(1e3*(.8+.4*R())),Math.round(1e3*(.8+.4*R()))]);ls.push([k[0],+(.55+.1*R()).toFixed(4)]);lb.push([k[0],+(.45+.1*R()).toFixed(4)])}
    onOih({t:'oih',rid:'BTC|1m',coin:'BTC',interval:'1m',p:3e5,venues:{Binance:mk(5,0,8e9),Bybit:mk(5,2,5e9),OKX:[],Gate:mk(5,1,2.5e9),Deribit:mk(1,n-600,1.2e9),Hyperliquid:mk(1,n-600,2e9)},err:{OKX:'HTTP 403 (synthetic)',Bitget:'recording since the engine started'},taker:{Binance:tk},lsr:{Binance:ls,Bybit:lb},maxlev:{Hyperliquid:40}});
    // flow by exchange and liquidations (aggregate + by venue), with a spike on the drop bar
    const fv={},lq=[],lv={Binance:[],Bybit:[],OKX:[]};for(const v of ['Binance futures','Bybit futures','Hyperliquid','Binance spot'])fv[v]=c.map(k=>[k[0],Math.round(1e6*R()),Math.round(1e6*R())]);
    c.forEach((k,i)=>{const sp=i===n-140?40:1,L=i===n-140?2e6:Math.round(2e4*R()*sp*(R()<.3?1:0)),Sh=Math.round(1e4*R()*(R()<.3?1:0));if(!L&&!Sh)return;lq.push([k[0],L,Sh,k[3],k[2]]);lv.Binance.push([k[0],L*.6,Sh*.6,k[3],k[2]]);lv.Bybit.push([k[0],L*.3,Sh*.3,k[3],k[2]]);lv.OKX.push([k[0],L*.1,Sh*.1,k[3],k[2]])});
    onCflow({t:'cflow',coin:'BTC',inc:false,venues:fv,liq:lq,liqv:lv,walls:null,hm:[],big:[]});
    GC.iv='1m';GC.hm=0;GC.mc=0;GC.lm=1;GC.lmMode='heat';GC.lb=1;GC.ofp=1;GC.side=1;GC.lmv={Binance:1,Bybit:1,OKX:1,Hyperliquid:1};GC.ema={20:1,50:0};GC.type='c';GC.scale='lin';gcSet('BTC');GV.sp=6;gcLayout();gcDraw();$('#toast')?.classList.remove('show');return n})()`;
  for (const [dpr, th] of [[1, 'bbg'], [2, 'bbg'], [1, 'frost'], [2, 'frost'], [1.25, 'bbg']]) {
    const q = await b.newPage({ viewport: { width: 1500, height: 900 }, deviceScaleFactor: dpr }); const er = [];
    q.on('console', m => { if (m.type() === 'error') er.push(m.text()); }); q.on('pageerror', e => er.push('PAGEERR ' + e.message));
    await q.addInitScript(([t]) => { localStorage.setItem('thm3', t); localStorage.setItem('uip', JSON.stringify({ font: 'sys', zoom: 100, f40: 1 })) }, [th]);
    await q.goto('http://localhost:8799/index.html#studio'); await q.waitForTimeout(1500);
    const F = c => q.evaluate(c => __ev(c), c);
    await F(LIQSET); await q.waitForTimeout(300);
    const st = JSON.parse(await F(`(()=>{const M=GV.lmM,R=GV.ofr;const ts=[];for(let i=0;i<5;i++){LMC.k='';const t=performance.now();gcLiqGrid(GV.all);ts.push(performance.now()-t)}
      // consistency: the crosshair read-out (level list) equals the grid cell
      let bad=0,chk=0;for(let s=0;s<300;s++){const i=M.st+Math.floor(Math.random()*M.n),b=Math.floor(Math.random()*M.B);const g=M.G[(i-M.st)*M.B+b],o=lmAt(M,i,M.k0+b);chk++;if(Math.abs((o?.t||0)-g)>Math.max(1,g*1e-3))bad++}
      // live levels are all on the right side of the closed price path since they were born (the bar in progress consumes at draw time: lmLiveSet / lmLiveK)
      let wrong=0;for(let x=0;x<M.nl;x++){if(M.Le[x]<M.n)continue;const p=(M.Lk[x]+M.k0+.5)*M.bs,j=M.Lj[x];for(let k=j+1;k<M.n-1;k++){const c=GV.all[M.st+k];if(M.Ls[x]?c[2]>=p+M.bs:c[3]<=p-M.bs){wrong++;break}}if(x>4000)break}
      let ov=performance.now();for(let i=0;i<200;i++){GV.mx=300+i;GV.my=200+i%50;gcCross()}ov=(performance.now()-ov)/200;let base=performance.now();for(let i=0;i<10;i++)gcDraw();base=(performance.now()-base)/10;
      GV.mx=GV.q.PW-12;GV.my=GV.q.Y((GV.liqm||[])[0]?.p||GV.all.at(-1)[4]);gcCross();gcSide();
      // v69: both sides open the full OI increase (Σ positive ΔOI of the records inside the window), the venue cap, the exact liquidation prices (equity = maintenance at the price)
      const O=S.oih['BTC|1m'],T0=GV.all[M.st][0],TN=GV.all.at(-1)[0]+2*GCIVMS[GC.iv];let up=0;for(const v of M.VN){const a=O.venues[v];for(let k=1;k<a.length;k++)if(a[k][0]>=T0&&a[k][0]<TN&&a[k][1]>a[k-1][1])up+=a[k][1]-a[k-1][1]}
      let fe=0;for(const L of [2,5,25,50,125])for(const m of [.0045,.0055,.0105]){const e=1e4,pl=e*lmLF(L,m,0,0),ps=e*lmLF(L,m,0,1),il=e*lmLF(L,m,1,0),is=e*lmLF(L,m,1,1);
        fe=Math.max(fe,Math.abs(e/L+pl-e-m*pl)/e,Math.abs(e/L+e-ps-m*ps)/e,Math.abs((1/(e*L)+1/e-1/il)-m/il)*e,Math.abs((1/(e*L)+1/is-1/e)-m/is)*e)}
      const mxs=[40,50,75,125].map(x=>{const X=lmMixes(x);return[X.T.at(-1),X.A.reduce((a,b)=>a+b,0),X.P.reduce((a,b)=>a+b,0),X.A[X.T.indexOf(Math.min(25,x))]>X.P[X.T.indexOf(Math.min(25,x))]]});
      const lq=$('#gc-side section[data-k="lq"]')?.textContent||'';
      return JSON.stringify({build:Math.min(...ts),buildMax:Math.max(...ts),fallback:M.fallback,VN:M.VN,levels:M.nl,B:M.B,bad,chk,wrong,casc:R.casc.length,sweep:R.sweep.length,regOn:GV.regOn,ov,base,clusters:(GV.liqm||[]).length,read:!!GV.lmH,side:!!$('#gc-side section[data-k="lq"]'),sq:lq.includes('forced orders ±3'),
        tot:M.tot,up,fe,mxs,vp:M.VP,src:M.src,cal:(lq.match(/Model vs real liquidations:[^)]*\\)/)||[''])[0],rec:/Recording, not in the pools yet: Bitget/.test(lq),hasRho:/Model vs real liquidations: ρ -?\\d\\.\\d\\d over \\d+ bars · model\\/real ×[\\d.,]+/.test(lq)})})()`));
    ok(st.build < 80, `liq grid build must be < 80 ms (dpr ${dpr}): ` + st.build.toFixed(1));
    ok(!st.fallback && st.VN.join() === 'Binance,Bybit,Gate,Deribit,Hyperliquid', 'OI venues with data must be used (incl. Gate, Deribit), the empty one skipped: ' + st.VN);
    ok(st.tot[0] > 0 && Math.abs(st.tot[0] / st.tot[1] - 1) < 1e-9 && Math.abs(st.tot[0] / st.up - 1) < 1e-6, 'every OI increase must open a long AND a short of the full size: ' + JSON.stringify({ tot: st.tot, up: st.up }));
    ok(st.fe < 1e-12, 'liquidation prices (linear and inverse) must leave equity = maintenance: ' + st.fe);
    ok(st.vp.Deribit?.inv && !st.vp.Binance.inv && st.vp.Deribit.mx === 50 && st.vp.Deribit.T.at(-1) === 50 && st.vp.Hyperliquid.mx === 40 && st.vp.Hyperliquid.T.at(-1) === 40 && st.vp.Binance.T.at(-1) === 125 && Math.abs(st.vp.Hyperliquid.m - (1 / 80 + .0005)) < 1e-12 && Math.abs(st.vp.Binance.m - .0045) < 1e-12, 'venue caps, maintenance and inverse flag: ' + JSON.stringify(st.vp));
    ok(st.mxs.every(([t, a, p, k], i) => t === [40, 50, 75, 125][i] && Math.abs(a - 1) < 1e-9 && Math.abs(p - 1) < 1e-9 && k), 'leverage mixes: capped at the venue maximum, renormalised, aggressive above passive at 25x: ' + JSON.stringify(st.mxs));
    ok(st.src.b.Binance.own > 1000 && st.src.b.Gate.bn > 1000 && st.src.a.Bybit.own > 1000 && st.src.a.Deribit.bn > 400, 'taker side and account share sources per venue: ' + JSON.stringify(st.src));
    ok(st.hasRho, 'calibration line vs real liquidations must render: ' + st.cal);
    ok(st.rec, 'a venue still recording must be named in the method text');
    ok(st.bad === 0, `crosshair read-out must match the grid (${st.bad}/${st.chk})`);
    ok(st.wrong === 0, 'a level still alive must never have been traded through: ' + st.wrong);
    ok(st.casc >= 1 && st.sweep >= 1, 'the synthetic drop must flag a cascade and a sweep: ' + JSON.stringify({ c: st.casc, s: st.sweep }));
    ok(st.regOn, 'OI × price regime strip must draw');
    ok(st.ov < st.base && st.ov < 4, `overlay must stay cheap with the liq heatmap on: ov ${st.ov.toFixed(2)} ms vs base ${st.base.toFixed(2)} ms`);
    ok(st.clusters >= 1 && st.read && st.side && st.sq, 'clusters, crosshair read-out and LIQUIDATION FUEL panel expected: ' + JSON.stringify(st));
    if (dpr === 1 && th === 'bbg') console.log('liq', JSON.stringify(st));
    await q.screenshot({ path: path.join(out, `liq-dpr${dpr}-${th}.png`) });
    for (const k of ['lq', 'op']) await q.locator(`#gc-side section[data-k="${k}"]`).screenshot({ path: path.join(out, `side-${k}-dpr${dpr}-${th}.png`) }).catch(e => fail.push('side screenshot ' + k + ': ' + e.message));
    // no OI: volume model, said in the legend
    if (dpr === 1 && th === 'bbg') { const fb = await F(`(()=>{delete S.oih['BTC|1m'];LMC.k='';GV.mx=null;gcDraw();return GV.lmM.fallback&&$('#gc-leg').textContent.includes('model on volume · no OI')})()`); ok(fb, 'without OI the heatmap must fall back to volume and say so'); await q.screenshot({ path: path.join(out, 'liq-fallback.png') }); }
    // the engine request: once a minute per coin|interval
    if (dpr === 1 && th === 'bbg') { const rq = await F(`(()=>{const W=[],P=proc;proc={stdin:{write:s=>W.push(JSON.parse(s))}};try{for(const k in OIHT)delete OIHT[k];gcDraw();gcDraw();return JSON.stringify(W.filter(w=>w.cmd==='oih'))}finally{proc=P}})()`); ok(JSON.parse(rq).length === 1 && JSON.parse(rq)[0].rid === 'BTC|1m', 'oih must be requested once: ' + rq); }
    // book heatmap: one snapshot per minute, drawn as one image (hard-edged cells, no seams)
    if (dpr === 1.25) { const bk = JSON.parse(await F(`(()=>{const c=GV.all,H=[];for(let i=c.length-400;i<c.length;i++){const m=c[i][4],lv=[];for(let k=-60;k<=60;k++){const p=m*(1+k*.0006);lv.push([p,k<0?3e5*Math.random()*(k%7?1:6):0,k>0?3e5*Math.random()*(k%9?1:6):0])}H.push([c[i][0]+30e3,m,lv])}S.cfhm.BTC=H;GC.hm=1;GC.lm=0;GC.ofp=0;GV.mx=null;gcDraw();let t=performance.now();for(let i=0;i<10;i++)gcDraw();return JSON.stringify({ms:(performance.now()-t)/10,img:!!GCOC.hm})})()`));
      ok(bk.img && bk.ms < 25, 'book heatmap must paint through the offscreen image and stay cheap: ' + JSON.stringify(bk)); await q.screenshot({ path: path.join(out, 'book-heatmap-dpr1.25.png') }); }
    er.forEach(e => fail.push(`console (liq dpr ${dpr} ${th}): ` + e)); await q.close();
  }
  }
  // ---- v52: liquidation POOLS (zones, tiers, labels, profile strip, hover, pin), TradingView candle widths, defaults and migration
  // LIQ52: 1h BTC with a range at ~62.5k, a cascade to ~60k, a range there and a bounce: pools above and below, some swept (realistic enough to compare with the reference)
  const LIQ52 = `(()=>{const ms=36e5,n=1500;let seed=11;const R=()=>{seed=(seed*16807)%2147483647;return seed/2147483647},N=()=>{let u=0;for(let k=0;k<6;k++)u+=R();return(u-3)/1.2};
    const K=[[0,48000],[400,53000],[700,51500],[1000,57000],[1150,61500],[1250,60800],[1330,62600],[1404,62500],[1410,60100],[1440,60000],[1462,60500],[1478,61350],[1499,61150]],tg=i=>{let k=0;while(k<K.length-2&&i>K[k+1][0])k++;const[a,va]=K[k],[b,vb]=K[k+1];return va+(vb-va)*Math.min(1,Math.max(0,(i-a)/(b-a)))};
    let px=48000;const c=[];let t=Math.floor(Date.now()/ms)*ms-(n-1)*ms;const oi={Binance:8e9,Bybit:5e9,Gate:2.5e9,Deribit:1.2e9,Hyperliquid:2.2e9},O={Binance:[],Bybit:[],Gate:[],Deribit:[],Hyperliquid:[]},lq=[],lv={Binance:[],Bybit:[],OKX:[]};
    for(let i=0;i<n;i++,t+=ms){const o=px,drop=i>1404&&i<=1410;px=o+(tg(i)-o)*(drop?.45:.12)+N()*o*(drop?.004:.0022);const r=px/o-1,h=Math.max(o,px)*(1+Math.abs(N())*.0012),l=Math.min(o,px)*(1-Math.abs(N())*.0012-(drop?.004:0));
      c.push([t,o,h,l,px,1e8*(.6+R())*(1+Math.abs(r)*300)]);for(const v in oi){oi[v]*=Math.abs(r)<.004?1+.0011+N()*.0006:r<-.006?.965:1-.0008;O[v].push([t+ms-1,oi[v]])}
      if(drop||R()<.15){const L=drop?6e7*(1+R()):3e5*R(),Sh=drop?4e6*R():3e5*R();lq.push([t,L,Sh,l,h]);lv.Binance.push([t,L*.5,Sh*.5,l,h]);lv.Bybit.push([t,L*.3,Sh*.3,l,h]);lv.OKX.push([t,L*.2,Sh*.2,l,h])}}
    S.hlc['GC|BTC|1h']={c,at:Date.now()};onOih({t:'oih',rid:'BTC|1h',coin:'BTC',interval:'1h',p:3e5,venues:{...O,OKX:[]},err:{OKX:'HTTP 403 (synthetic)',Bitget:'recording since the engine started'},taker:{Binance:c.map(k=>[k[0],1e3*(.8+.4*R()),1e3*(.8+.4*R())])},lsr:{Binance:c.map(k=>[k[0],.6])},maxlev:{Hyperliquid:40}});
    onCflow({t:'cflow',coin:'BTC',inc:false,venues:{},liq:lq,liqv:lv,walls:null,hm:[],big:[]});
    GC.iv='1h';GC.mc=0;GC.side=1;GC.lmv={Binance:1,Bybit:1,OKX:1,Hyperliquid:1};GC.ema={20:0,50:0,200:0};GC.type='c';GC.scale='lin';GC.sub='vol';GC.lmPin={};gcSet('BTC');GV.sp=6;gcLayout();gcDraw();$('#toast')?.classList.remove('show');return n})()`;
  const shots52 = {};
  // ---- v67: tick stability. A live tick (hlk) may only change the live candle, its volume bar and MA segment, the live volume read-out, the halo / live pool column right of
  // the last bar and the last-price tag row; everything else on the base canvas must stay pixel-identical (TradingView: the candle moves, the chart does not)
  await tickSuite(b, LIQ52);
  if (!process.env.CSTICK) {
  for (const [dpr, th] of [[1, 'bbg'], [2, 'bbg'], [1, 'frost'], [1.25, 'bbg'], [1.5, 'swiss']]) {
    const q = await b.newPage({ viewport: { width: 1500, height: 900 }, deviceScaleFactor: dpr }); const er = [];
    q.on('console', m => { if (m.type() === 'error') er.push(m.text()); }); q.on('pageerror', e => er.push('PAGEERR ' + e.message));
    await q.addInitScript(([t]) => { localStorage.setItem('thm3', t); localStorage.setItem('uip', JSON.stringify({ font: 'sys', zoom: 100, f40: 1 })) }, [th]);
    await q.goto('http://localhost:8799/index.html#studio'); await q.waitForTimeout(1500);
    const F = c => q.evaluate(c => __ev(c), c), tag = `(v52 dpr ${dpr} ${th})`;
    // defaults for a user with no saved settings: candles + pools; signals, patterns, bubbles and the book heatmap off
    if (dpr === 1 && th === 'bbg') ok(await F(`GC.lm===1&&GC.lmMode==='pools'&&!GC.sig&&!GC.ofp&&!GC.lb&&!GC.hm&&GC.v52===1`), 'v52 defaults: pools on, sig/ofp/lb/hm off: ' + await F(`JSON.stringify({lm:GC.lm,m:GC.lmMode,sig:GC.sig,ofp:GC.ofp,lb:GC.lb,hm:GC.hm})`));
    await F(LIQ52); await q.waitForTimeout(250); await F(`gcSide()`);
    const st = JSON.parse(await F(`(()=>{const ts=[];for(let i=0;i<5;i++){LMC.k='';LMZC.k='';const t=performance.now();const M=gcLiqGrid(GV.all);lmZones(M,GV.all);ts.push(performance.now()-t)}gcDraw();
      const Z=GV.lmZ,Q=GV.q,P=Z.P,live=Z.z.filter(z=>z.live),pl=GV.lmPills||[];let ov=performance.now();for(let i=0;i<200;i++){GV.mx=200+i*2;GV.my=120+i%300;gcCross()}ov=(performance.now()-ov)/200;let base=performance.now();for(let i=0;i<10;i++)gcDraw();base=(performance.now()-base)/10;
      const ys=pl.map(p=>p.y+p.h/2).sort((a,b)=>a-b);return JSON.stringify({build:Math.min(...ts),zones:Z.z.length,up:live.filter(z=>z.mid>P).length,dn:live.filter(z=>z.mid<P).length,swept:Z.z.filter(z=>!z.live&&z.hit).length,drawn:(GV.lmZD||[]).length,
        tiers:[0,1,2].map(t=>(GV.lmZD||[]).filter(z=>z.t===t).length),pills:pl.length,pu:pl.filter(p=>p.z.mid>P).length,pd:pl.filter(p=>p.z.mid<P).length,onAxis:pl.filter(p=>p.x+p.w>Q.PW-LMSW).length,minGap:ys.slice(1).reduce((m,y,i)=>Math.min(m,y-ys[i]),99),
        prof:GV.lmProf,liqm:GV.liqm.length,ov,base,zms:GV.lmZMs,cut:GV.lmCut,leg:$('#gc-leg').textContent,PW:Q.PW})})()`));
    ok(st.build < 80, `grid + zones rebuild must be < 80 ms ${tag}: ` + st.build.toFixed(1));
    ok(st.zones >= 6 && st.up >= 2 && st.dn >= 2 && st.swept >= 1, `zones must be built: live above, below and swept ones ${tag}: ` + JSON.stringify(st));
    ok(st.drawn >= 4 && st.tiers[2] >= 1 && st.tiers[0] >= 1, `zones drawn in 3 tiers ${tag}: ` + JSON.stringify(st.tiers));
    ok(st.pills >= 2 && st.pills <= 6 && st.pu <= 3 && st.pd <= 3, `at most 3 + 3 pool labels ${tag}: ` + JSON.stringify(st));
    ok(st.onAxis === 0, `no pool label on the axis or the profile strip ${tag}`);
    ok(st.minGap >= 18, `pool labels ≥ 18 px apart ${tag}: ` + st.minGap);
    ok(st.prof > 5, `profile strip drawn ${tag}: ` + st.prof);
    ok(st.liqm >= 1, 'GV.liqm (Monte Carlo, SOKO) must be fed from the zones');
    ok(st.ov < 4, `overlay must stay < 4 ms with pools on ${tag}: ` + st.ov.toFixed(2));
    ok(st.base < 30, `a full redraw with pools on must stay < 30 ms ${tag}: ` + st.base.toFixed(2));
    ok(/LIQ POOLS \(est\.\)/.test(st.leg) && !/Est\. liq ≈/.test(st.leg), `one-line pools legend ${tag}: ` + st.leg);
    ok(!/Liquidations|Flow signals|Order-flow patterns/.test(st.leg), `defaults: no bubbles / signals / patterns in the legend ${tag}`);
    if (dpr === 1 && th === 'bbg') console.log('pools', JSON.stringify(st));
    await F(`GV.mx=null;gcCross()`);
    const nm = th === 'frost' ? 'pools-light-dpr1' : th === 'bbg' && (dpr === 1 || dpr === 2) ? 'pools-dark-dpr' + dpr : `pools-${th}-dpr${dpr}`;
    await q.screenshot({ path: path.join(out, nm + '.png') }); shots52[nm] = 1;
    // hover a zone: border + tooltip, read from the overlay only
    const hz = JSON.parse(await F(`(()=>{const Q=GV.q,D=GV.lmZD.filter(z=>z.live&&Q.Y(z.mid)>Q.TOP+60&&Q.Y(z.mid)<Q.PH-60);const z=D.sort((a,b)=>b.usd-a.usd)[0];const j=Math.min(z.j1,Q.first+Q.ser.length-1),x=Q.X(j-Q.first),y=Q.Y(z.mid);const r=$('#gc-cv').getBoundingClientRect(),k=GZ($('#gc-cv'));return JSON.stringify({x:r.left+x*k,y:r.top+y*k,p0:z.p0})})()`));
    await q.mouse.move(hz.x, hz.y); await q.waitForTimeout(120);
    const hv = JSON.parse(await F(`JSON.stringify({hov:!!GV.lmHov,p0:GV.lmHov?.p0,tip:GV.lmTip,mx:GV.mx,my:GV.my,hit:!!lmHit(GV.mx,GV.my),zd:GV.lmZD?.length})`));
    ok(hv.hov && hv.tip && hv.tip.w > 100, `hovering a pool must show its tooltip ${tag}: ` + JSON.stringify(hv));
    if (dpr === 1 && th === 'bbg') { await q.screenshot({ path: path.join(out, 'pools-hover.png') }); shots52['pools-hover'] = 1; }
    if (dpr === 1 && th === 'bbg') {
      // drag must pan, not pin
      const r0 = await F(`GV.right`); await q.mouse.down(); await q.mouse.move(hz.x - 60, hz.y + 5, { steps: 4 }); await q.mouse.up(); await q.waitForTimeout(60);
      ok(await F(`!GC.lmPin.BTC&&GV.right!==${r0}`), 'dragging over a pool must pan the chart and not pin it');
      await F(`GV.right=${r0};gcDraw()`); await q.waitForTimeout(60);
      // a drawing tool keeps its click
      await F(`GV.tool='h';gcTools()`); const nd0 = await F(`(GDRAW.BTC||[]).length`); await q.mouse.click(hz.x, hz.y); await q.waitForTimeout(60);
      ok(await F(`!GC.lmPin.BTC&&(GDRAW.BTC||[]).length===${nd0}+1`), 'with a drawing tool on, a click on a pool must draw, not pin');
      await F(`GDRAW.BTC.pop();gdSave();GV.tool=null;gcTools();gcDraw()`);
      // click without moving pins; price entering fires one notice; Esc clears
      await q.mouse.click(hz.x, hz.y); await q.waitForTimeout(80);
      ok(await F(`!!GC.lmPin.BTC&&Math.abs(GC.lmPin.BTC.p0-${hz.p0})<1e-6`), 'a click on a pool must pin it');
      ok(await F(`JSON.parse(localStorage.getItem('gc')).lmPin.BTC!=null`), 'the pin must persist per coin');
      await q.mouse.move(hz.x - 200, hz.y + 120); await q.waitForTimeout(80); await q.screenshot({ path: path.join(out, 'pools-pinned.png') }); shots52['pools-pinned'] = 1;
      const tz = await F(`(()=>{const c=S.hlc[gcKey()].c,L=c.at(-1),p=GC.lmPin.BTC,iv=GCIVMS[GC.iv];if(!p)return '{}';$('#toast').classList.remove('show');c.push([L[0]+iv,L[4],Math.max(L[4],p.p0+(p.p1-p.p0)/2),Math.min(L[4],p.p0+(p.p1-p.p0)/2),p.p0+(p.p1-p.p0)/2,1e8]);gcDraw();const a=$('#toast').classList.contains('show')&&/Liquidation pool reached/.test($('#toast').textContent);$('#toast').classList.remove('show');gcDraw();const b=$('#toast').classList.contains('show');c.pop();return JSON.stringify({a,b})})()`);
      ok(JSON.parse(tz).a && !JSON.parse(tz).b, 'price entering a pinned pool must toast once: ' + tz);
      await q.keyboard.press('Escape'); await q.waitForTimeout(40); ok(await F(`!GC.lmPin.BTC`), 'Esc must clear the pin');
      // side panel: list of the 6 nearest pools, one line on top, RATIO gone, method and real liquidations folded, OKX (no data) hidden
      const sd = JSON.parse(await F(`(()=>{LMC.k='';gcDraw();gcSide();const s=$('#gc-side section[data-k="lq"]');return JSON.stringify({rows:s.querySelectorAll('tr[data-lp]').length,top:/Nearest: .*↑.*·.*↓/.test(s.textContent),ratio:/Ratio/i.test(s.querySelector('thead')?.textContent||''),det:s.querySelectorAll('details').length,open:s.querySelectorAll('details[open]').length,nia:(s.textContent.match(/Not investment advice/g)||[]).length})})()`));
      ok(sd.rows >= 2 && sd.rows <= 6 && sd.top && !sd.ratio && sd.det === 2 && !sd.open && sd.nia === 1, 'LIQUIDATION FUEL must be a list of pools: ' + JSON.stringify(sd));
      await F(`$('#gc-side section[data-k="lq"] tr[data-lp]').click()`); ok(await F(`!!GC.lmPin.BTC`), 'a click on a panel row must pin that pool');
      await F(`gcDraw();gcSide()`); await q.locator('#gc-side section[data-k="lq"]').screenshot({ path: path.join(out, 'side-pools.png') }); shots52['side-pools'] = 1;
      await q.keyboard.press('Escape');
      const mn = await F(`(()=>{GDD='of';gcHead();const t=$('#gdd').textContent,v=[...$('#gdd').querySelectorAll('[data-lmv]')].map(b=>b.dataset.lmv);GDD=null;gcHead();return JSON.stringify({okx:v.includes('OKX'),bg:v.includes('Bitget')&&/recording since the engine started/.test(t),gd:v.includes('Gate')&&v.includes('Deribit'),v,pools:/Pools/.test(t)&&/Heat/.test(t)})})()`);
      ok(!JSON.parse(mn).okx && JSON.parse(mn).bg && JSON.parse(mn).gd && JSON.parse(mn).pools, 'Order flow menu: venues with no data hidden, Pools / Heat switch: ' + mn);
      // old smear still there as an option, same view: the before / after pair is taken from here
      await F(`GC.lmMode='heat';gcDraw()`); ok(await F(`!GV.lmZ&&!!GCOC.lm`), 'Heat mode must paint the v51 heatmap'); await F(`GC.lmMode='pools';GV.right=null;GV.sp=6;gcDraw();gcSide()`); await q.mouse.move(2, 2); await F(`GV.mx=null;gcCross();$('#toast').classList.remove('show')`); await q.waitForTimeout(80);
      await q.screenshot({ path: path.join(out, 'after-v52.png') }); shots52['after-v52'] = 1;
    }
    // candle widths: TradingView steps, wick dead centre (pixel check on the canvas), 1 px darker border only on bodies ≥ 3 px
    const cw = JSON.parse(await F(`(()=>{const d=devicePixelRatio,bad=[];for(let i=0;i<400;i++){const sp=.05+Math.random()*90,{bw,wd}=gcBodyW(sp,d),px=sp*d;if((bw-wd)%2)bad.push(['par',sp]);if(sp>3&&px-bw<Math.max(1,Math.round(d))-1e-9)bad.push(['gap',sp]);if(sp>8&&px-bw<2*Math.max(1,Math.round(d))-1e-9)bad.push(['gap8',sp]);if(sp<=3&&bw!==wd)bad.push(['line',sp]);if(wd!==(d>=2?2:1))bad.push(['wick',d])}
      // pixels: random zooms, find bodies with a wick above them and compare centres
      const cv=$('#gc-cv'),g=cv.getContext('2d'),C=gcCandle(),hx=h=>[1,3,5].map(i=>parseInt(h.slice(i,i+2),16)),cs=[C.up,C.dn,gcDark(C.up),gcDark(C.dn)].map(hx),isC=(D,o)=>cs.some(c=>Math.abs(D[o]-c[0])<3&&Math.abs(D[o+1]-c[1])<3&&Math.abs(D[o+2]-c[2])<3);
      const lm0=GC.lm;GC.lm=0;let chk=0;for(const sp of [3.5,4,5,6.5,7,9,12.3,17,25,40]){GV.sp=sp;GV.right=null;gcDraw();const Q=GV.q,s=GV.q.ser;for(let j=s.length-30;j<s.length;j++){const c=s[j];if(!c)continue;const x=Q.X(j),yt=Q.Y(Math.max(c[1],c[4])),yb=Q.Y(Math.min(c[1],c[4])),yh=Q.Y(c[2]);if(yb-yt<8||yt-yh<4||x<20||x>Q.PW-LMSW-20)continue;
        const row=y=>{const Y=Math.round(y*d),X0=Math.round((x-sp)*d),W=Math.round(2*sp*d),D=g.getImageData(X0,Y,W,1).data;let a=-1,b=-1;const m=Math.round(x*d)-X0;let l=m,r=m;while(l>0&&isC(D,(l-1)*4))l--;while(r<W-1&&isC(D,(r+1)*4))r++;return isC(D,m*4)?[l+X0,r+X0]:null};
        const B=row((yt+yb)/2),Wk=row((yh+yt)/2);if(!B||!Wk)continue;chk++;if(B[0]+B[1]!==Wk[0]+Wk[1])bad.push(['centre',sp,j,B,Wk])}}GC.lm=lm0;GV.sp=6;GV.right=null;gcDraw();return JSON.stringify({bad:bad.slice(0,6),n:bad.length,chk})})()`));
    ok(cw.n === 0 && cw.chk >= 10, `candle widths / centred wick ${tag}: ` + JSON.stringify(cw));
    if (dpr === 1.25) { await F(`GV.sp=14;GV.right=null;gcDraw()`); await q.screenshot({ path: path.join(out, 'candles-125-zoom.png') }); shots52['candles-125-zoom'] = 1; await F(`GV.sp=6;gcDraw()`); }
    er.forEach(e => fail.push(`console ${tag}: ` + e)); await q.close();
  }
  // migration: saved v51 settings (everything on) are moved once to the v52 defaults; a saved v52 choice is kept
  for (const [saved, want, name] of [[{ sig: 1, ofp: 1, lb: 1, hm: 1, lm: 0 }, { lm: 1, sig: 0, ofp: 0, lb: 0, hm: 0, lmMode: 'pools' }, 'v51 settings'], [{ sig: 1, ofp: 0, lb: 0, hm: 0, lm: 1, lmMode: 'heat', v52: 1 }, { sig: 1, lmMode: 'heat' }, 'v52 settings']]) {
    const q = await b.newPage({ viewport: { width: 1200, height: 800 } }); await q.addInitScript(s => localStorage.setItem('gc', s), JSON.stringify(saved));
    await q.goto('http://localhost:8799/index.html#studio'); await q.waitForTimeout(900);
    const got = JSON.parse(await q.evaluate(() => __ev(`JSON.stringify(GC)`))); ok(Object.entries(want).every(([k, v]) => got[k] === v), `migration (${name}): ` + JSON.stringify(Object.fromEntries(Object.keys(want).map(k => [k, got[k]])))); await q.close();
  }
  }
  if (process.env.CS52SHOTS) { fs.mkdirSync(process.env.CS52SHOTS, { recursive: true }); for (const k of Object.keys(shots52)) fs.copyFileSync(path.join(out, k + '.png'), path.join(process.env.CS52SHOTS, k + '.png')); }
  console.log(JSON.stringify({ perf, screenshots: out }));
  await b.close(); srv.close(); fs.rmSync(site, { recursive: true, force: true });
  if (fail.length) { console.error('FAIL\n' + fail.join('\n')); process.exit(1); } console.log('PASS');
})().catch(e => { console.error(e); srv.close(); process.exit(1); });
