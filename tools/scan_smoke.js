// Smoke test for ANALYSIS › Options positioning (#scan) without the desktop engine.
// 1) Engine: runs collector.mjs's optScan against a mock Tradier (quotes, expirations, chains with greeks, calendars) in a
//    sandbox, twice on two sessions, and checks the flag rule, the side, the companies, the next-day open-interest check
//    and that it stays under one request a second. 2) Page: feeds the engine's {t:'opt'} to the page and checks the tiles,
//    filters, sort, the company panel, #scan/<ticker>, the S key and the slim shared copy, with no console errors.
// Usage: node tools/scan_smoke.js [outDir]   (needs Playwright + Chromium; serves on port 8799)
const fs = require('fs'), path = require('path'), os = require('os'), http = require('http');
const { chromium } = require('playwright');
const root = path.resolve(__dirname, '..'), out = path.resolve(process.argv[2] || path.join(os.tmpdir(), 'scan-smoke'));
const fail = [], ok = (c, m) => { if (!c) fail.push(m); };
// ---------- 1) engine in a sandbox ----------
const src = fs.readFileSync(path.join(root, 'collector.mjs'), 'utf8');
// the real code, with the 1 s gap shortened to 50 ms so the test runs in seconds
const blk = src.slice(src.indexOf('const OPT_GAP'), src.indexOf('function startOpt')).replace(/^const OPT_GAP = \d+/, 'const OPT_GAP = 50').replace(/OPT_GAP_T = \d+/, 'OPT_GAP_T = 50');
ok(blk.length > 2000, 'optScan block found in collector.mjs');
let seed = 7; const rnd = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };
const SYMS = Array.from({ length: 30 }, (_, i) => 'T' + String(i).padStart(2, '0'));
const PX = Object.fromEntries(SYMS.map((s, i) => [s, 50 + i * 10])); PX.SPY = 600;
const EXP = ['2027-01-08', '2027-01-15', '2027-02-19', '2027-03-19', '2027-04-16', '2027-06-18', '2027-09-17', '2027-12-17', '2028-01-21', '2028-06-16'];
let day = 0, calls = 0; const tms = [];
function chain(s, e) {
  const S0 = PX[s], L = [];
  for (let k = 0.6; k <= 1.41; k += 0.05) for (const t of ['call', 'put']) {
    const K = Math.round(S0 * k * 100) / 100, otm = t === 'call' ? K / S0 - 1 : 1 - K / S0, dl = t === 'call' ? Math.max(0.02, 0.5 - otm * 2) : -Math.max(0.02, 0.5 - otm * 2);
    const px = Math.max(0.2, S0 * 0.06 * (1 - Math.max(otm, 0) * 2.5)), bid = Math.round(px * 0.95 * 100) / 100, ask = Math.round(px * 1.05 * 100) / 100;
    const o = { symbol: `${s}${e.replace(/-/g, '').slice(2)}${t[0].toUpperCase()}${String(Math.round(K * 1000)).padStart(8, '0')}`, option_type: t, strike: K, bid, ask, last: Math.round(px * 100) / 100, volume: Math.round(rnd() * 40), open_interest: 500 + Math.round(rnd() * 3000), greeks: { delta: dl, mid_iv: 0.35 + rnd() * 0.1 } };
    // the planted bets: T03 far calls bought (Mar), T07 far puts bought (Jun), T11 big far calls sold (Apr); T03 opens for real next day
    if (s === 'T03' && t === 'call' && e === '2027-03-19' && Math.abs(k - 1.25) < 0.01) { if (day === 0) { o.volume = 4000; o.open_interest = 300; o.last = ask; } else { o.volume = 50; o.open_interest = 3900; } }
    if (s === 'T07' && t === 'put' && e === '2027-06-18' && Math.abs(k - 0.8) < 0.01) { o.volume = day ? 20 : 2500; o.open_interest = day ? 700 : 600; o.last = ask; }
    if (s === 'T11' && t === 'call' && e === '2027-04-16' && Math.abs(k - 1.15) < 0.01) { o.volume = day ? 10 : 6000; o.open_interest = 1000; o.last = bid; }
    // T05: a structural bull book, far calls held on the long expiries (≥ 90 days), dearer calls, and more of them on day 2
    if (s === 'T05' && e >= '2027-04-16') { if (t === 'call' && otm >= 0.1) { o.open_interest = (day ? 30000 : 20000) + Math.round(rnd() * 100); o.greeks.mid_iv = 0.55; } if (t === 'call' && Math.abs(otm) < 0.11) o.greeks.mid_iv = 0.5; if (t === 'put') o.greeks.mid_iv = 0.3; }
    if (s === 'T12' && t === 'call' && e === '2027-03-19' && Math.abs(k - 1.05) < 0.01) { o.volume = 9000; o.open_interest = 100; } // near the money: never a flag
    L.push(o);
  }
  return L;
}
const mockFetch = async (u, o) => {
  calls++; tms.push(Date.now()); const U = new URL(u), q = Object.fromEntries(U.searchParams); let j;
  ok(/^Bearer test-token$/.test(o.headers.Authorization), 'token sent as a Bearer header');
  if (U.pathname === '/v1/markets/quotes') { const sy = decodeURIComponent(new URLSearchParams(o.body).get('symbols')).split(','); j = { quotes: { quote: sy.map((s) => ({ symbol: s, last: PX[s], change_percentage: 1.2, average_volume: 2e6, description: s + ' Inc' })) } }; }
  else if (U.pathname === '/v1/markets/options/expirations') j = { expirations: { date: EXP } };
  else if (U.pathname === '/v1/markets/options/chains') j = { options: { option: chain(q.symbol, q.expiration) } };
  else if (U.pathname === '/beta/markets/fundamentals/calendars') j = [{ request: q.symbols, results: [{ tables: { corporate_calendars: q.symbols === 'T07' ? [{ begin_date_time: '2027-02-04', event: 'Q4 2026 Earnings Release', event_type: 8 }] : null } }] }];
  else return { status: 404, ok: false, headers: new Map(), text: async () => 'nf' };
  return { status: 200, ok: true, headers: { get: (h) => (h === 'x-ratelimit-available' ? '100' : null) }, text: async () => JSON.stringify(j) };
};
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'opt-'));
const outs = [], sts = [];
const env = { createHash: require('crypto').createHash, getJSON: async () => { throw new Error('no getJSON'); }, CFG: { tradierKey: 'test-token', optN: 30, optBanks: false }, BK: { list: [] }, DIR: tmp, path, fs, sleep: (ms) => new Promise((r) => setTimeout(r, ms)), nfetch: mockFetch, status: (a, b, c) => sts.push([a, b, c]), out: (m) => outs.push(m),
  SW: { univ: SYMS.map((s) => ({ s, n: 'Company ' + s, sec: 'Technology', mc: 12.3 })), earn: new Map([['T03', [{ d: '2027-05-01' }]]]) }, etNow: () => ({ d: day ? '2026-12-30' : '2026-12-29', hm: 16 * 60 + 30, wk: true }) };
const run = new Function(...Object.keys(env), blk + '\nreturn { optScan, OPT };')(...Object.values(env));
(async () => {
  const t0 = Date.now();
  run.OPT.last = 0; await run.optScan('close');
  const d0 = outs.filter((m) => m.t === 'opt').pop();
  ok(d0 && d0.n === 30, 'day 1: 30 stocks scanned (' + d0?.n + ')');
  const R = new Map((d0?.rows || []).map((r) => [r.s, r]));
  ok(R.has('T03') && R.get('T03').dir > 0.4 && R.get('T03').top[0].sd === 'buy' && R.get('T03').top[0].cp === 'C', 'T03: far calls bought, bullish');
  ok(R.has('T07') && R.get('T07').dir < -0.4 && R.get('T07').top[0].cp === 'P', 'T07: far puts bought, bearish');
  ok(R.has('T11') && R.get('T11').top[0].sd === 'sell' && R.get('T11').dir < 0, 'T11: far calls sold read as bearish');
  ok(!R.has('T12'), 'near-the-money volume is not a flag');
  ok(R.get('T07')?.er === '2027-02-04' && R.get('T03')?.er === '2027-05-01', 'catalyst dates from the Tradier calendar, then Nasdaq');
  ok(d0.rows.every((r) => r.top.every((f) => f.dte >= 30 && f.mny >= 7 && f.v >= f.oi && f.prem >= 5e4)), 'every flag follows the rule');
  ok(calls === d0.req && calls < 30 * 12, 'requests counted, ≤ 7 + 3 LEAPS expiries per stock (' + calls + ')');
  ok(d0.rows.some((r) => r.top.some((f) => f.e === '2028-06-16')) || d0.st.rows.some((r) => r.kc.some((k) => k.e >= '2028-01-21')), 'LEAPS expiries read');
  const gaps = tms.slice(1).map((t, i) => t - tms[i]); ok(Math.min(...gaps) >= 48 && /^const OPT_GAP = 1000,/m.test(src) && /OPT_GAP_T = 750/.test(src), 'requests spaced by OPT_GAP (1 s; Tradier 750 ms in the engine) (min gap ' + Math.min(...gaps) + ' ms)');
  ok(fs.existsSync(path.join(tmp, 'opt', 'days', '2026-12-29.json')), 'day file written');
  ok(d0.st?.rows?.[0]?.s === 'T05' && d0.st.rows[0].sc >= 70, 'structural: T05 the most bullish long-dated book (' + d0.st?.rows?.slice(0, 3).map((r) => r.s + ' ' + r.sc).join(', ') + ')');
  ok(d0.st.rows[0].nd > 0 && d0.st.rows[0].cw > 0 && d0.st.rows[0].rr > 0 && d0.st.rows[0].kc[0].m >= 10, 'structural: T05 parts (calls vs puts, call − put IV, skew, largest far call)');
  ok(d0.st.rows.every((r) => r.g5 == null) && fs.existsSync(path.join(tmp, 'opt', 'struct', '2026-12-29.json')), 'structural: no build on the first scan, OI by expiry saved');
  const k0 = d0.trk; ok(k0?.days === 1 && k0.rows.some((r) => r.s === 'T05' && r.px0 === 100 && r.rank === 1) && !k0.rows.some((r) => r.s === 'SPY'), 'ranking record: day 1 frozen, T05 entered at 100, SPY only the benchmark');
  ok(fs.existsSync(path.join(tmp, 'opt', 'rank.ndjson')), 'rank.ndjson written');
  PX.T05 = 110; PX.SPY = 606;
  day = 1; await run.optScan('close');
  const d1 = outs.filter((m) => m.t === 'opt').pop(), C = new Map((d1.conf || []).map((c) => [c.s, c]));
  const k1 = d1.trk, e5 = k1?.rows.find((r) => r.s === 'T05');
  ok(k1.days === 2 && e5 && Math.abs(e5.r - 0.1) < 1e-3 && Math.abs(e5.ex - 0.09) < 1e-3 && k1.rows.filter((r) => r.s === 'T05').length === 1, 'ranking record day 2: T05 +10 %, SPY +1 %, +9 % vs SPY, not entered twice');
  { const L = fs.readFileSync(path.join(tmp, 'opt', 'rank.ndjson'), 'utf8').trim().split('\n').map((l) => JSON.parse(l)); const H = require('crypto').createHash;
    ok(L.every((x, i) => x.prev === (i ? L[i - 1].h : '') && x.h === H('sha256').update(x.prev + JSON.stringify((({ h, ...b }) => b)(x))).digest('hex')), 'rank.ndjson hash chain holds'); }
  await run.optScan('close'); ok(outs.filter((m) => m.t === 'opt').pop().trk.days === 2, 'a second scan the same day does not refreeze the ranking');
  const t5 = d1.st.rows.find((r) => r.s === 'T05'); ok(t5?.g5 > 0.3 && t5.p.g5 >= 90, 'structural day 2: T05 far-call OI built (' + t5?.g5 + ')');
  ok(C.get('T03')?.r >= 0.5 && C.get('T07')?.r <= 0.1, 'day 2: T03 opened (OI +3,600 on 4,000), T07 closed or day trade');
  // the same detector on Cboe's delayed chain (no token): one request per stock, every expiry in one answer
  const cb = []; let cbCalls = 0;
  const cbJSON = async (u, o) => { cbCalls++; ok(/cdn\.cboe\.com\/api\/global\/delayed_quotes\/options\/T\d\d\.json$/.test(u) && o.headers.Referer, 'Cboe URL and headers');
    const s = /options\/(T\d\d)\.json/.exec(u)[1]; day = 0;
    const opts = EXP.flatMap((e) => chain(s, e).map((x) => ({ option: x.symbol, bid: x.bid, ask: x.ask, last_trade_price: x.last, volume: x.volume, open_interest: x.open_interest, iv: x.greeks.mid_iv, delta: x.greeks.delta })));
    return { data: { symbol: s, current_price: PX[s], price_change_percent: -0.8, options: opts } }; };
  const env2 = { ...env, CFG: { optN: 30, optBanks: false }, DIR: fs.mkdtempSync(path.join(os.tmpdir(), 'optc-')), out: (m) => cb.push(m), getJSON: cbJSON, nfetch: async () => { throw new Error('Tradier must not be called'); } };
  const run2 = new Function(...Object.keys(env2), blk + '\nreturn { optScan, OPT };')(...Object.values(env2));
  await run2.optScan('close'); const dc = cb.filter((m) => m.t === 'opt').pop(), RC = new Map((dc?.rows || []).map((r) => [r.s, r]));
  ok(dc && /Cboe/.test(dc.src) && dc.n === 30 && cbCalls === 30, 'Cboe: 30 stocks, one request each (' + cbCalls + ')');
  ok(RC.get('T03')?.dir > 0.4 && RC.get('T07')?.dir < -0.4 && RC.get('T11')?.top[0].sd === 'sell' && !RC.has('T12'), 'Cboe: same flags as Tradier');
  ok(RC.get('T03')?.er === '2027-05-01', 'Cboe: catalyst from the Nasdaq calendar');
  // Alpaca: OI from the contracts endpoint, volume/quotes/greeks from the snapshots (two pages), stock price from the stock snapshots
  const al = []; let alCalls = 0; const today = '2026-12-29';
  const alFetch = async (u, o) => { alCalls++; const U = new URL(u); ok(o.headers['APCA-API-KEY-ID'] === 'PKTEST' && o.headers['APCA-API-SECRET-KEY'] === 'sec', 'Alpaca key headers');
    const H = { get: () => null }; let j; day = 0;
    if (U.pathname === '/v2/stocks/snapshots') { ok(U.host === 'data.alpaca.markets', 'stock snapshots host'); j = Object.fromEntries(U.searchParams.get('symbols').split(',').map((s) => [s, { latestTrade: { p: PX[s] }, prevDailyBar: { c: PX[s] / 1.01 } }])); }
    else if (U.pathname === '/v2/options/contracts') { ok(U.host === 'paper-api.alpaca.markets', 'PK keys use the paper trading host'); const s = U.searchParams.get('underlying_symbols');
      j = { option_contracts: EXP.flatMap((e) => chain(s, e).map((x) => ({ symbol: x.symbol, strike_price: String(x.strike), type: x.option_type, open_interest: String(x.open_interest), expiration_date: e }))), next_page_token: null }; }
    else if (/^\/v1beta1\/options\/snapshots\//.test(U.pathname)) { const s = U.pathname.split('/').pop(), all = EXP.flatMap((e) => chain(s, e)), pg = U.searchParams.get('page_token') ? 1 : 0, half = all.slice(pg ? all.length / 2 : 0, pg ? all.length : all.length / 2);
      j = { snapshots: Object.fromEntries(half.map((x) => [x.symbol, { latestTrade: { p: x.last }, latestQuote: { bp: x.bid, ap: x.ask }, dailyBar: { t: today + 'T05:00:00Z', v: x.volume }, greeks: { delta: x.greeks.delta }, impliedVolatility: x.greeks.mid_iv }])), next_page_token: pg ? null : 'p2' }; }
    else return { status: 404, ok: false, headers: H, text: async () => 'nf' };
    return { status: 200, ok: true, headers: H, json: async () => j, text: async () => JSON.stringify(j) }; };
  const env3 = { ...env, CFG: { optN: 30, optBanks: false, alpacaKey: 'PKTEST', alpacaSecret: 'sec' }, DIR: fs.mkdtempSync(path.join(os.tmpdir(), 'opta-')), out: (m) => al.push(m), nfetch: alFetch, etNow: () => ({ d: today, hm: 16 * 60 + 30, wk: true }) };
  const run3 = new Function(...Object.keys(env3), blk.replace(/ALP_GAP = \d+/, 'ALP_GAP = 20') + '\nreturn { optScan, OPT };')(...Object.values(env3));
  await run3.optScan('close'); const da = al.filter((m) => m.t === 'opt').pop(), RA = new Map((da?.rows || []).map((r) => [r.s, r]));
  ok(da && /Alpaca/.test(da.src) && da.n === 30, 'Alpaca: 30 stocks (' + da?.n + ', ' + alCalls + ' requests)');
  ok(RA.get('T03')?.dir > 0.4 && RA.get('T07')?.dir < -0.4 && RA.get('T11')?.top[0].sd === 'sell' && !RA.has('T12'), 'Alpaca: same flags as Tradier');
  console.log('engine: ' + calls + ' mock requests in ' + Math.round((Date.now() - t0) / 1000) + ' s');
  // ---------- 2) page ----------
  const site = fs.mkdtempSync(path.join(os.tmpdir(), 'site-'));
  for (const f of fs.readdirSync(root)) if (/\.(html|js|json|png)$/.test(f)) fs.copyFileSync(path.join(root, f), path.join(site, f));
  const ip = path.join(site, 'index.html'); const html = fs.readFileSync(ip, 'utf8'), hook = 'window.__term={handle,S};';
  if (!html.includes(hook)) { console.error('hook anchor not found'); process.exit(1); }
  fs.writeFileSync(ip, html.replace(hook, hook + 'window.__ev=x=>eval(x);'));
  fs.mkdirSync(out, { recursive: true });
  const types = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.png': 'image/png' };
  const srv = http.createServer((q, r) => { const f = path.join(site, decodeURIComponent(q.url.split('?')[0]).replace(/^\/+/, '') || 'index.html'); if (!f.startsWith(site) || !fs.existsSync(f)) { r.writeHead(404); r.end(); return; } r.writeHead(200, { 'Content-Type': types[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(r); }).listen(8799);
  // a bigger synthetic day for the page (engine shape), plus day 2's checks
  const big = JSON.parse(JSON.stringify(d1)); big.rows = d0.rows.slice();
  for (let i = 0; i < 140; i++) { const r = JSON.parse(JSON.stringify(d0.rows[i % d0.rows.length])); r.s = 'X' + String(i).padStart(3, '0'); r.n = 'Synthetic ' + i; r.sc = Math.round(rnd() * 900) / 100; r.tot = Math.round(rnd() * 5e6); r.dir = Math.round((rnd() * 2 - 1) * 100) / 100; r.er = i % 3 ? null : '2027-02-01'; big.rows.push(r); }
  big.rows.sort((a, b) => b.sc - a.sc);
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1500, height: 1000 }, deviceScaleFactor: 1 }); const errs = [];
  p.on('console', (m) => { if (m.type() === 'error') errs.push(m.text()); }); p.on('pageerror', (e) => errs.push('PAGEERR ' + e.message));
  const E = (c) => p.evaluate((c) => __ev(c), c);
  await p.goto('http://localhost:8799/index.html#scan'); await p.waitForTimeout(2500);
  ok(/Options positioning/.test(await p.locator('#op-head').innerText()), 'empty state before data');
  await p.evaluate((m) => __term.handle(m), { ...big, t: 'opt' }); await p.waitForTimeout(500);
  ok(/STRUCTURAL/.test(await p.locator('#op-tabs').innerText()) && /Most bullish now/.test(await p.locator('#op-head').innerText()), 'structural tab by default');
  ok(await p.locator('#op-tb tbody tr').first().getAttribute('data-ops') === 'T05', 'structural table: T05 first');
  ok(!/NaN|undefined|Infinity/.test(await p.locator('#v-scan').innerText()), 'structural screen shows NaN/undefined');
  await p.locator('#op-tb tbody tr').first().click(); await p.waitForTimeout(300);
  ok(/Bullish score/.test(await p.locator('#op-pan').innerText()) && await p.locator('#op-pan tbody tr').count() >= 4, 'structural panel with its parts and strikes');
  ok(/ranking record/i.test(await p.locator('#op-conf').innerText()) && /T05/.test(await p.locator('#op-conf').innerText()), 'ranking record table on the structural tab');
  await p.screenshot({ path: path.join(out, 'options-structural.png'), fullPage: true });
  await p.locator('#op-conf').screenshot({ path: path.join(out, 'options-record.png') });
  await p.locator('#op-list [data-oplf="bull"]').click(); await p.waitForTimeout(200);
  ok(await p.locator('#op-tb tbody tr').count() === big.st.rows.filter((r) => r.sc >= 70).length, 'structural filter score ≥ 70');
  await p.locator('#op-tb th[data-oplk="cw"]').click(); await p.waitForTimeout(200);
  await p.locator('#op-pan [data-opx]').click(); await p.locator('#op-tabs [data-optab="flow"]').click(); await p.waitForTimeout(300);
  const hd = await p.locator('#op-head').innerText();
  ok(/Companies flagged/.test(hd) && /Without a known catalyst/.test(hd), 'tiles and the no-catalyst read');
  ok(!/NaN|undefined|Infinity/.test(await p.locator('#v-scan').innerText()), 'screen shows NaN/undefined');
  ok(await p.locator('#op-tb tbody tr').count() === 80, 'table shows 80 companies first');
  ok(/opened/.test(await p.locator('#op-conf').innerText()), 'yesterday\'s flags table');
  await p.screenshot({ path: path.join(out, 'options.png'), fullPage: true });
  await p.locator('#op-list [data-opf="bull"]').click(); await p.waitForTimeout(200);
  const nb = big.rows.filter((r) => r.dir >= 0.4).length; ok(await p.locator('#op-tb tbody tr').count() === Math.min(80, nb), 'filter bullish');
  await p.locator('#op-list [data-opf="all"]').click(); await p.fill('#op-q', 'T0'); await p.waitForTimeout(400);
  ok(await p.locator('#op-tb tbody tr').count() === d0.rows.filter((r) => /^T0/.test(r.s)).length, 'search');
  await p.fill('#op-q', ''); await p.waitForTimeout(400);
  await p.locator('#op-tb th[data-opk="tot"]').click(); await p.waitForTimeout(200);
  const v = (await p.locator('#op-tb tbody tr td:nth-child(6)').allInnerTexts()).slice(0, 20).map((x) => parseFloat(x.replace(/,/g, '')) * (/M\$/.test(x) ? 1e6 : /k\$/.test(x) ? 1e3 : 1));
  ok(v.every((x, i) => !i || v[i - 1] >= x), 'sort by premium, descending');
  await p.locator('#op-tb [data-opmore]').click(); await p.waitForTimeout(200);
  ok(await p.locator('#op-tb tbody tr').count() > 80, 'show more');
  await p.evaluate(() => { location.hash = '#scan/T03'; }); await p.waitForTimeout(800);
  const pan = await p.locator('#op-pan').innerText();
  ok(/T03/.test(pan) && /bullish/.test(pan) && /opened/.test(pan), '#scan/T03 opens its panel with the next-day check');
  ok(await p.locator('#op-pan svg rect').count() >= 1, 'strike chart drawn');
  await p.locator('#op-pan').screenshot({ path: path.join(out, 'options-panel.png') });
  const slim = await E('JSON.stringify(slimOpt(S.opt)).length'); ok(slim < 235e3, 'slim copy < 235 KB (' + slim + ')');
  await p.evaluate(() => { location.hash = '#today'; }); await p.waitForTimeout(600); await p.keyboard.press('s'); await p.waitForTimeout(600);
  ok(/^#scan/.test(await p.evaluate(() => location.hash)), 'letter S opens the options screen');
  ok(!errs.length, 'console errors: ' + errs.slice(0, 5).join(' | '));
  await b.close(); srv.close();
  fail.forEach((f) => console.log('FAIL ' + f));
  console.log(fail.length ? `scan_smoke: ${fail.length} failures` : 'scan_smoke: PASS', '· screenshots in', out);
  process.exit(fail.length ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(1); });
