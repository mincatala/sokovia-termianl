// Smoke test for ANALYSIS › Stock scanner (#scan) without the desktop engine.
// Copies the site to a temp folder, exposes an eval hook in the main script's block scope, feeds a synthetic {t:'swu'}
// table (600 stocks, five setups, 141 sessions of counts) and a {t:'swbar'} candle set, then checks the Brain read,
// the filters, sorting, the detail panel, the Brain › MOVES line and the slim shared copy, with no console errors.
// Usage: node tools/scan_smoke.js [outDir]   (needs Playwright + Chromium; serves on port 8799)
const fs = require('fs'), path = require('path'), os = require('os'), http = require('http');
const { chromium } = require('playwright');
const root = path.resolve(__dirname, '..'), out = path.resolve(process.argv[2] || path.join(os.tmpdir(), 'scan-smoke'));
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
// synthetic table in the engine's shape (collector.mjs swCompute)
let seed = 7; const rnd = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };
const SET = ['brk', 'ep', 'vcp', 'pb', 'bd'], D = 141, days = [];
for (let t = Date.UTC(2026, 5, 1); days.length < D; t += 864e5) { const w = new Date(t).getUTCDay(); if (w > 0 && w < 6) days.push(new Date(t).toISOString().slice(0, 10)); }
const asof = days[D - 1], secs = ['Technology', 'Health Care', 'Industrials', 'Finance', 'Energy', 'Consumer Discretionary'];
const cnt = Object.fromEntries(SET.map((k, j) => [k, days.map((_, i) => Math.round(4 + 6 * rnd() + (k === 'brk' && i === D - 1 ? 30 : 0) + (j === 3 ? 10 : 0)))]));
const norm = Object.fromEntries(SET.map((k) => { const a = cnt[k].slice(0, -1).sort((x, y) => x - y); return [k, { med: a[a.length >> 1], mean: 7, sd: 2, p90: a[Math.floor(a.length * 0.9)] }]; }));
const st = (m) => ({ n: 300, days: 120, mean: m, med: m - 0.2, hit: 52, ex: m / 2, t: 1.1 });
const stats = Object.fromEntries(SET.map((k, j) => [k, { all: st(0.4 * (j - 1)), rg: st(0.3 * (j - 1)) }]));
const rows = [], cand = Object.fromEntries(SET.map((k) => [k, []]));
for (let i = 0; i < 600; i++) {
  const s = 'T' + String(i).padStart(3, '0'), c = Math.round((10 + rnd() * 300) * 100) / 100, rs = 1 + Math.floor(rnd() * 99), sts = [];
  if (i < 34) sts.push('brk'); else if (i < 40) sts.push('ep'); else if (i < 48) sts.push('vcp'); else if (i < 60) sts.push('pb'); else if (i < 66) sts.push('bd');
  const L = {}; sts.forEach((k) => { L[k] = k === 'bd' ? [c * 0.99, c * 1.05, c * 0.87] : [c * 1.01, c * 0.95, c * 1.13, c * 0.9]; });
  const er = i % 9 === 0 ? days[D - 3] : i % 7 === 0 ? '2027-01-04' : null;
  rows.push({ s, n: 'Synthetic company ' + i, sec: secs[i % secs.length], ind: 'Industry ' + (i % 13), mc: Math.round(10 + rnd() * 900) / 10, c, ch: Math.round((rnd() - 0.5) * 600) / 100, gap: Math.round((rnd() - 0.4) * 80) / 10, rv: Math.round(rnd() * 40) / 10, rs, h52: -Math.round(rnd() * 400) / 10, atr: Math.round(rnd() * 60) / 10, adr: 3.2, rsi2: Math.round(rnd() * 100), rng: 9.5, tt: i % 3 ? 0 : 1, a50: i % 2, a200: i % 4 ? 1 : 0, dv: Math.round(5 + rnd() * 900), r1: 2.1, r3: -4.2, r6: 12.5, st: sts, L, nb: 400, ...(er ? { er, et: 'amc' } : {}) });
  sts.forEach((k) => cand[k].push({ s, sc: Math.round(rnd() * 1000) / 10, k: Array.from({ length: 60 }, (_, j) => Math.round((c * (0.85 + 0.15 * j / 59 + (rnd() - 0.5) * 0.04)) * 100) / 100) }));
}
SET.forEach((k) => { cand[k].sort((a, b) => b.sc - a.sc); cand[k] = cand[k].slice(0, 12); cand[k].slice(8).forEach((x) => delete x.k); });
const SWU = { t: 'swu', asof, at: Date.now(), univ: 600, n: rows.length, fwd: 10, days, spy: days.map((_, i) => 600 + i), b50: days.map(() => 55), b200: days.map(() => 61), cnt, norm, stats, cand, rg: { c: 740.2, s200: 700.1, up: 1, kf: 1 }, rows };
const bars = []; { let p = 100; for (let i = 0; i < 130; i++) { const o = p, cl = p * (1 + (rnd() - 0.48) * 0.04); bars.push([days[Math.max(0, D - 130 + i)], o, Math.max(o, cl) * 1.01, Math.min(o, cl) * 0.99, cl, 1e6]); p = cl; } }
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1500, height: 1000 }, deviceScaleFactor: 1 }); const errs = [];
  p.on('console', (m) => { if (m.type() === 'error') errs.push(m.text()); }); p.on('pageerror', (e) => errs.push('PAGEERR ' + e.message));
  const E = (c) => p.evaluate((c) => __ev(c), c);
  await p.goto('http://localhost:8799/index.html#scan'); await p.waitForTimeout(2500);
  ok(/Stock scanner/.test(await p.locator('#sw-brain').innerText()), 'empty state before data');
  await p.evaluate((m) => __term.handle(m), SWU); await p.waitForTimeout(500);
  const br = await p.locator('#sw-brain').innerText();
  ok(/setup of the day/i.test(br) && /Breakout to a 52-week high/.test(br), 'Brain picks the breakout (34 stocks, far above its median)');
  ok(/Risk-on tape/.test(br), 'tape line');
  ok(!/NaN|undefined|Infinity/.test(br), 'Brain block shows NaN/undefined');
  ok(await p.locator('#sw-brain table').first().locator('tbody tr').count() === 5, 'five setups in the Brain table');
  ok(await p.locator('#sw-brain table').nth(1).locator('tbody tr').count() === 8, 'eight candidates of the setup of the day');
  ok(await p.locator('#sw-tbl tbody tr').count() === 120, 'scanner shows 120 rows first');
  await p.screenshot({ path: path.join(out, 'scan.png'), fullPage: true });
  // filters, search, sort, more
  await p.locator('#sw-list [data-swf="ep"]').click(); await p.waitForTimeout(200);
  ok(await p.locator('#sw-tbl tbody tr').count() === 6, 'filter: earnings or news gap = 6 rows');
  await p.locator('#sw-list [data-swf="all"]').click(); await p.waitForTimeout(200);
  await p.fill('#sw-q', 'T01'); await p.waitForTimeout(400);
  ok(await p.locator('#sw-tbl tbody tr').count() === 10, 'search T01 = 10 rows');
  await p.fill('#sw-q', ''); await p.waitForTimeout(400);
  await p.locator('#sw-tbl th[data-swk="c"]').click(); await p.waitForTimeout(200);
  const px = await p.locator('#sw-tbl tbody tr td:nth-child(4)').allInnerTexts(); const v = px.slice(0, 20).map((x) => +x.replace(/,/g, ''));
  ok(v.every((x, i) => !i || v[i - 1] >= x), 'sort by price, descending');
  await p.locator('#sw-tb [data-swmore]').click(); await p.waitForTimeout(200);
  ok(await p.locator('#sw-tbl tbody tr').count() === 320, 'show more adds 200');
  // detail panel, then candles from the engine
  await p.locator('#sw-brain [data-sws]').first().click(); await p.waitForTimeout(300);
  const pan = await p.locator('#sw-pan').innerText();
  ok(/Trigger/.test(pan) && /Stop/.test(pan) && /2R target/.test(pan), 'panel shows the scenario levels');
  const sel = await E('SWV.sel');
  await p.evaluate(([s, b]) => __term.handle({ t: 'swbar', s, b }), [sel, bars]); await p.waitForTimeout(300);
  ok(await p.locator('#sw-pan svg rect').count() >= 100, 'panel draws the daily candles');
  ok(!/NaN|undefined/.test(await p.locator('#sw-pan').innerText()), 'panel shows NaN/undefined');
  await p.locator('#sw-pan').screenshot({ path: path.join(out, 'scan-panel.png') });
  // the shared copy stays under the database limit, and the Brain › MOVES line links here
  const slim = await E('JSON.stringify(slimSwu(S.swu)).length'); ok(slim < 235e3, 'slim copy < 235 KB (' + slim + ')');
  await p.evaluate(() => { location.hash = '#brain/moves'; }); await p.waitForTimeout(1500);
  ok(/Stock scanner ›/.test(await p.locator('#br-mvq').innerText()), 'Brain › MOVES line to the scanner');
  await p.evaluate(() => { location.hash = '#scan/T005'; }); await p.waitForTimeout(800);
  ok(/T005/.test(await p.locator('#sw-pan').innerText()), '#scan/<ticker> opens its panel');
  await p.keyboard.press('Escape'); await p.evaluate(() => { location.hash = '#today'; }); await p.waitForTimeout(600); await p.keyboard.press('s'); await p.waitForTimeout(600);
  ok(await p.evaluate(() => location.hash) === '#scan', 'letter S opens the scanner');
  // «Fits the regime» (SW1): risk-on tape, sector scores stubbed → the 24 long signals in XLK / XLI / XLE sectors
  await E("(SWV._ssk = (S.sect?.at || 0) + '|' + (S.macro?.at || 0) + '|' + (S.mkt?.at || 0), SWV._ss = { XLK: 0.3, XLV: -0.2, XLI: 0.1, XLF: -0.4, XLE: 0, XLY: -0.1 }, swRender(), 1)");
  await p.locator('#sw-list [data-swfit]').click(); await p.waitForTimeout(300);
  ok(await p.locator('#sw-tbl tbody tr').count() === 24, 'fit filter: 24 rows');
  ok(/Fits the regime: 24 of 54 stocks/.test(await p.locator('#sw-brain').innerText()), 'fit line in the Brain block');
  const cs = await p.locator('#sw-brain table').nth(1).locator('tbody tr td:first-child b').allInnerTexts();
  ok(cs.length > 0 && cs.every((t) => [0, 2, 4].includes(+t.slice(1) % 6)), 'fit filter: candidates only from fitting sectors');
  ok(await p.evaluate(() => localStorage.getItem('swfit')) === '1', 'fit filter remembered');
  await p.locator('#sw-tbl tbody tr').first().click(); await p.waitForTimeout(300);
  ok(/Regime: fits/.test(await p.locator('#sw-pan').innerText()), 'panel says the stock fits');
  await p.screenshot({ path: path.join(out, 'scan-fit.png'), fullPage: true });
  await p.locator('#sw-list [data-swfit]').click(); await p.waitForTimeout(300);
  ok(await p.locator('#sw-tbl tbody tr').count() === 120, 'fit filter off: back to 120 rows');
  ok(!errs.length, 'console errors: ' + errs.slice(0, 5).join(' | '));
  await b.close(); srv.close();
  fail.forEach((f) => console.log('FAIL ' + f));
  console.log(fail.length ? `scan_smoke: ${fail.length} failures` : 'scan_smoke: PASS', '· screenshots in', out);
  process.exit(fail.length ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(1); });
