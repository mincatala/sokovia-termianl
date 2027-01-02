// Terminal geomacro · motor en directo v3 (se ejecuta en tu ordenador con Node 22+)
// Emite una línea JSON por evento en stdout. La app de escritorio la pinta al momento.
// v45: + point-in-time recorder (db/raw) for the research database, see docs/RESEARCH.md.
// v43: + official macro straight from BLS, BEA, ECB and Eurostat (FRED as fallback).
// v43: + growth nowcasts (Atlanta Fed GDPNow, NY Fed Staff Nowcast) against a Sokovia bridge nowcast.
// v43: + on-chain liquidity (DefiLlama stablecoins, TVL and Aave rates; Coin Metrics MVRV; spot ETF flows).
// v4: + manual macro (FRED), históricos de Polymarket, resultados (Nasdaq + Polymarket), SEC EDGAR.
// Fuentes: Hyperliquid (precios 24/7, bloques, flujo), Polymarket (ballenas en cadena, probabilidades),
// bancos centrales y oficiales (RSS), Telegram público, Google News, GDELT, NASA FIRMS, aisstream.io, USGS, Ollama.
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import zlib from 'node:zlib';
import { createHash } from 'node:crypto';
import { fileURLToPath } from 'node:url';

process.stdout.on('error', () => process.exit(0));
const DIR = path.join(os.homedir(), '.terminal-geomacro');
fs.mkdirSync(DIR, { recursive: true });
let CFG = {};
try { CFG = JSON.parse(fs.readFileSync(path.join(DIR, 'config.json'), 'utf8')); } catch {}
const DEMO = process.argv.includes('--demo');
const LOG = path.join(DIR, 'wire.ndjson');
const STATE = path.join(DIR, 'state.json');
// the engine's own SHA-256, computed like tools/stamp.py computes COLLECTOR_SHA (raw bytes of this file):
// the page stores it with every shared copy (live/*.ver) so Today can say when the running engine is older than the page.
let VER = '';
try { VER = createHash('sha256').update(fs.readFileSync(fileURLToPath(import.meta.url))).digest('hex'); } catch {}

const out = (o) => { const e = { ts: Date.now(), ...o }; try { process.stdout.write(JSON.stringify(e) + '\n'); } catch {} rec(e); };
// v45: point-in-time recorder for the research database (docs/RESEARCH.md). Every event worth keeping is
// appended, with the time we knew it (tk), to db/raw/<type>/<UTC day>.ndjson.gz under DIR. Append only:
// each flush adds one gzip member (concatenated members are a valid .gz). Never leaves this PC.
// CFG.rec === false turns it off. Per-type minimum gap and change detection keep it to a few MB a day.
const RAW = path.join(DIR, 'db', 'raw');
const REC_ON = CFG.rec !== false && !process.argv.includes('--demo');
// type → [minimum gap per key in ms, key of the record, slim(o) → what to store or null]
const REC_T = {
  ctx: [5 * 60e3, (o) => o.k, (o) => ({ k: o.k, mark: o.mark, funding: o.funding, oi: o.oi, vol: o.vol, prev: o.prev })],
  hluniv: [60 * 60e3, () => '', (o) => ({ list: (o.list || []).map((r) => [r.c, r.d, r.px, r.v, r.p, r.f ?? null, r.oi ?? null]) })],
  cflow: [0, (o) => o.coin, (o) => ((o.liq || []).length ? { coin: o.coin, inc: o.inc, liq: o.liq } : null)],
  lev: [15 * 60e3, () => '', (o) => o],
  gex: [15 * 60e3, () => '', (o) => o],
  poly: [15 * 60e3, () => '', (o) => o],
  yq: [15 * 60e3, () => '', (o) => o],
  treas: [60 * 60e3, () => '', (o) => o],
  sect: [60 * 60e3, () => '', (o) => o],
  chain: [60 * 60e3, () => '', (o) => o],
  nowc: [0, () => '', (o) => o],
  ecal: [60 * 60e3, () => '', (o) => o],
  opt: [0, () => '', (o) => (o.cached ? null : { asof: o.asof, final: o.final, n: o.n, flag: (o.rows || []).flatMap((r) => r.top.map((f) => [f.o, f.v, f.oi, f.px, f.bid, f.ask, f.sd, f.iv, f.dl, f.rel])), conf: (o.conf || []).map((c) => [c.o, c.d, c.v, c.oi0, c.oi1]), sum: o.sum })],
  dots: [0, () => '', (o) => o],
  mkt: [6 * 3600e3, () => '', (o) => o],
  macro: [0, () => '', (o) => (o.cached ? null : o)],
  fchist: [0, () => '', (o) => o],
  g10: [6 * 3600e3, () => '', (o) => ({ asof: o.asof, zq: o.ccy?.USD?.zq, last: Object.fromEntries(Object.entries(o.ccy || {}).map(([c, x]) => [c, Object.fromEntries(Object.entries(x.k || {}).map(([k, p]) => [k, [p[0], p[1].reduce((a, b) => a + b, 0), p[2].at(-1)]]))])), fx: Object.fromEntries(Object.entries(o.fx || {}).map(([c, p]) => [c, p[2].at(-1)])) })],
};
const REC = { buf: {}, last: {}, hash: {}, bytes: 0 };
const hashOf = (s) => { let h = 2166136261; for (let i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 16777619); return (h >>> 0).toString(36) + s.length; };
function rec(o) {
  const spec = REC_ON && REC_T[o.t];
  if (!spec) return;
  try {
    const [gap, keyOf, slim] = spec, key = o.t + ':' + keyOf(o), now = o.ts || Date.now();
    if (gap && now - (REC.last[key] || 0) < gap) return;
    const body = slim(o);
    if (!body) return;
    const { t: _t, ts: _ts, ...rest } = body;
    const s = JSON.stringify(rest), h = hashOf(s);
    if (REC.hash[key] === h) return; // unchanged since the last record: nothing new was learnt
    REC.last[key] = now; REC.hash[key] = h;
    (REC.buf[o.t] ||= []).push(`{"tk":${now},${s.slice(1)}`);
    REC.bytes += s.length;
    if (REC.bytes > 4e6) recFlush();
  } catch {}
}
function recFlush() {
  const day = new Date().toISOString().slice(0, 10), buf = REC.buf;
  REC.buf = {}; REC.bytes = 0;
  for (const t in buf) {
    try {
      const dir = path.join(RAW, t);
      fs.mkdirSync(dir, { recursive: true });
      fs.appendFileSync(path.join(dir, day + '.ndjson.gz'), zlib.gzipSync(buf[t].join('\n') + '\n'));
    } catch {}
  }
}
if (REC_ON) { setInterval(recFlush, 60e3).unref?.(); process.on('exit', recFlush); for (const s of ['SIGINT', 'SIGTERM']) process.on(s, () => { recFlush(); process.exit(0); }); }
const status = (src, state, msg = '') => out({ t: 'status', src, state, msg: String(msg).slice(0, 180) });
const logLine = (o) => { try { if (fs.existsSync(LOG) && fs.statSync(LOG).size > 8e6) fs.renameSync(LOG, LOG + '.old'); fs.appendFileSync(LOG, JSON.stringify(o) + '\n'); } catch {} };
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const UA = { 'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131 Safari/537.36' };
// Node's fetch reports every network failure as «fetch failed»: name the cause (DNS, reset, TLS, timeout) instead.
const netErr = (e) => { const c = e?.cause; return e?.name === 'TimeoutError' ? new Error('timeout') : e?.message === 'fetch failed' ? new Error('network ' + (c?.code || c?.errno || c?.message || 'error').toString().slice(0, 60)) : e; };
const nfetch = (u, o) => fetch(u, o).catch((e) => { throw netErr(e); });
async function req(url, opt = {}) {
  const r = await nfetch(url, { ...opt, headers: { ...UA, ...(opt.headers || {}) }, signal: AbortSignal.timeout(opt.timeout || 15000) });
  if (!r.ok && r.status !== 304) throw new Error('HTTP ' + r.status);
  return r;
}
const getText = async (u, o) => (await req(u, o)).text();
const getJSON = async (u, o) => (await req(u, o)).json();
// Fuentes con límite de peticiones (Google News, GDELT, ForexFactory): reintento con Retry-After ante 429/5xx
// y, si sigue el 429, pausa del host con espera creciente (5, 10, 20… hasta 60 min) para no alargar el bloqueo.
const COOL = {};
async function politeReq(url, opt = {}) {
  const host = new URL(url).host, c = COOL[host];
  if (c && Date.now() < c.until) throw new Error(`HTTP 429: paused, retry in ${Math.ceil((c.until - Date.now()) / 60000)} min`);
  for (let a = 0; ; a++) {
    let r; try { r = await nfetch(url, { ...opt, headers: { ...UA, ...(opt.headers || {}) }, signal: AbortSignal.timeout(opt.timeout || 20000) }); }
    catch (e) { if (a < (opt.tries ?? 1)) { await sleep(10000); continue; } throw e; }
    if (r.ok) { delete COOL[host]; return r; }
    if ((r.status === 429 || r.status >= 500) && a < (opt.tries ?? 1)) { const ra = +r.headers.get('retry-after'); await sleep(Math.min(60, ra > 0 ? ra : 8 * 2 ** a) * 1000); continue; }
    if (r.status === 429) { const n = (c?.n || 0) + 1; COOL[host] = { n, until: Date.now() + Math.min(60, (opt.cool || 5) * 2 ** (n - 1)) * 60000 }; }
    throw new Error('HTTP ' + r.status);
  }
}
const politeText = async (u, o) => (await politeReq(u, o)).text();
function every(ms, fn, jitter = 0) {
  const run = async () => { try { await fn(); } catch {} setTimeout(run, ms + Math.random() * jitter); };
  setTimeout(run, Math.random() * Math.min(ms, 4000));
}
const fn = (x, d = 1) => Number(x).toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d });
const mean = (a) => a.reduce((x, y) => x + y, 0) / (a.length || 1);
const sd = (a) => { const m = mean(a); return Math.sqrt(mean(a.map((x) => (x - m) ** 2))) || 1e-9; };

// estado persistente (OI, monederos vistos) para sobrevivir a reinicios
let ST = { oi: {}, hlWhales: {}, pmWallets: {} };
try { ST = { ...ST, ...JSON.parse(fs.readFileSync(STATE, 'utf8')) }; } catch {}
setInterval(() => { try { fs.writeFileSync(STATE, JSON.stringify(ST)); } catch {} }, 60000);

/* =====================================================================
   1. TITULARES: clasificación, filtro de ruido y agrupación por historia
   ===================================================================== */
const PLACES = [
  ['strait of hormuz|hormuz|ormuz', 26.6, 56.3], ['bab el-mandeb|bab al-mandab', 12.6, 43.4], ['red sea|mar rojo', 20, 38.5], ['suez', 30.0, 32.55],
  ['houthi|hutí|yemen|sanaa|taiz', 15.4, 44.2], ['tehran|teherán', 35.7, 51.4], ['iran|irán|irgc', 32.4, 53.7], ['gaza|hamas', 31.45, 34.4],
  ['west bank|cisjordania', 31.9, 35.2], ['israel|idf|eisenkot|netanyahu', 31.8, 35.0], ['lebanon|líbano|hezbollah|beirut', 33.9, 35.6],
  ['syria|siria|damascus', 33.5, 36.3], ['iraq|irak|baghdad|basra', 33.3, 44.4], ['kuwait', 29.3, 47.9], ['qatar|catar|ras laffan', 25.3, 51.2],
  ['saudi|riyadh|riad|aramco|abqaiq', 24.7, 46.7], ['\\buae\\b|emirates|emiratos|dubai|abu dhabi|fujairah', 24.4, 54.4], ['oman|omán', 21.5, 56],
  ['egypt|egipto|cairo', 30.0, 31.2], ['turkey|türkiye|turquía|ankara|istanbul|erdogan', 39.9, 32.9], ['crimea', 45.0, 34.1], ['black sea|mar negro', 43.4, 34.0],
  ['kyiv|kiev|zelensk', 50.45, 30.5], ['ukrain|ucrania|kharkiv|odesa|zaporizh|donetsk', 49.0, 32.5], ['moscow|moscú|kremlin|putin|russia|rusia|novorossiysk', 55.75, 37.6],
  ['belarus|bielorrusia', 53.9, 27.6], ['poland|polonia', 52.2, 21.0], ['baltic|báltico|estonia|latvia|lithuania', 57, 22], ['germany|alemania|berlin|merz|bundesbank', 52.5, 13.4],
  ['\\becb\\b|\\bbce\\b|frankfurt|lagarde', 50.1, 8.7], ['france|francia|paris|macron', 48.9, 2.35], ['bank of england|\\bboe\\b|britain|\\buk\\b|london|starmer', 51.5, -0.1],
  ['spain|españa|madrid|feijóo|feijoo', 40.4, -3.7], ['italy|italia|rome|meloni', 41.9, 12.5], ['brussels|bruselas|european union|\\beu\\b|nato|otan', 50.85, 4.35],
  ['switzerland|suiza|\\bsnb\\b', 46.9, 7.4], ['norway|noruega', 59.9, 10.7], ['greenland|groenlandia', 64.2, -51.7], ['taiwan|taiwán|taipei|\\bpla\\b', 23.7, 121.0],
  ['beijing|pekín|china|chinese|xi jinping|pboc|yuan', 39.9, 116.4], ['hong kong', 22.3, 114.2], ['japan|japón|tokyo|tokio|\\bboj\\b|ueda|takaichi', 35.7, 139.7],
  ['north korea|corea del norte|pyongyang', 39.0, 125.7], ['south korea|corea del sur|seoul', 37.5, 127.0], ['india|new delhi|\\brbi\\b|modi', 28.6, 77.2],
  ['pakistan|pakistán', 33.7, 73.0], ['afghanistan|afganistán', 34.5, 69.2], ['philippines|filipinas|south china sea|mar de china', 14.6, 121.0],
  ['vietnam', 21.0, 105.8], ['indonesia|jakarta', -6.2, 106.8], ['malacca|singapore|singapur', 1.3, 103.8], ['australia|\\brba\\b', -35.3, 149.1],
  ['white house|casa blanca|washington|pentagon|pentágono|treasury|federal reserve|reserva federal|\\bfed\\b|fomc|powell|warsh|trump|congress|senate|hegseth|rubio|bessent', 38.9, -77.0],
  ['new york|wall street|nyse', 40.7, -74.0], ['canada|canadá|ottawa|carney', 45.4, -75.7], ['mexico|méxico|sheinbaum|cartel', 19.4, -99.1],
  ['cuba|havana', 23.1, -82.4], ['panama|panamá', 9.0, -79.5], ['venezuela|caracas|pdvsa', 10.5, -66.9], ['colombia', 4.7, -74.1],
  ['brazil|brasil|lula', -15.8, -47.9], ['argentina|buenos aires|milei', -34.6, -58.4], ['chile', -33.4, -70.6], ['peru|perú', -12.0, -77.0],
  ['sudan|sudán|khartoum|\\brsf\\b', 15.6, 32.5], ['libya|libia|tripoli', 32.9, 13.2], ['nigeria', 9.1, 7.5], ['congo|\\bdrc\\b', -4.3, 15.3],
  ['ethiopia|etiopía', 9.0, 38.7], ['somalia', 2.0, 45.3], ['south africa|sudáfrica', -25.7, 28.2], ['sahel|mali|niger\\b|burkina', 14, 0],
  ['kazakhstan|kazajistán', 51.2, 71.4], ['opec|opep', 48.2, 16.4],
].map(([k, lat, lon]) => [new RegExp('(' + k + ')', 'i'), lat, lon]);
const geo = (t) => { for (const [re, lat, lon] of PLACES) if (re.test(t)) return { lat, lon }; return null; };

const HOT = /(attack(ed|s)? on|strikes? (on|hit)|struck|missile|ballistic|drone (attack|strike)|explosion|blast|blockade|clos(e|es|ed|ure) (of )?(the )?strait|seiz(e|ed|es|ure)|invad|invasion|declares? war|coup|martial law|assassinat|nuclear test|emergency (meeting|rate|cut)|surprise (cut|hike|move)|unscheduled|intermeeting|default(s|ed)?\b|halts? (exports|production|output)|force majeure|ceasefire (agreed|collapses|deal|broken)|mine[sd]? (in|hit)|sank|sinks|shot down|derriba|ataque|misil|explosión|bloqueo|incauta|invasión|golpe de estado|alto el fuego|bombardeo|breaking|urgent|⚠|🚨|❗)/i;
const WARM = /(hormuz|ormuz|tanker|petrolero|opec|opep|\bfed\b|fomc|powell|warsh|\becb\b|\bbce\b|lagarde|\bboj\b|ueda|bank of england|\bboe\b|rate (cut|hike|decision)|tipos|interest rate|\bcpi\b|\bpce\b|inflation|inflación|payrolls|nóminas|\bgdp\b|\bpib\b|sanction|sanción|tariff|arancel|houthi|hutí|red sea|mar rojo|refiner|pipeline|oleoducto|\blng\b|ceasefire|troops|tropas|military|militar|taiwan|truce|tregua|embargo|export (ban|control)|crude|brent|\bwti\b|\bgold\b|\boro\b|treasury|yields|bond|bonos|yuan|\byen\b|devaluat|warship|navy|carrier|aircraft carrier|nuclear|uranium|enrich|election|resign|dimite|impeach|shutdown|debt ceiling|airspace|evacuat|naval|escalat)/i;
const NOISE = /(premier league|champions league|\bnba\b|\bnfl\b|\bmlb\b|nhl|tennis|golf\b|formula 1|\bf1\b|world cup|football|soccer|cricket|boxing|\bufc\b|celebrity|kardashian|oscar|grammy|movie|film review|box office|horoscope|recipe|weather forecast|lottery|giveaway|airdrop|subscribe|join our|promo code|vip signal)/i;
const CATS = [
  ['golfo', /(hormuz|ormuz|iran|irán|irgc|houthi|hutí|yemen|red sea|mar rojo|bab el|saudi|aramco|gulf|golfo|kuwait|qatar|emirat|oman)/i],
  ['oriente', /(israel|idf|gaza|hamas|hezbollah|lebanon|líbano|syria|siria|west bank)/i],
  ['banco', /(\bfed\b|fomc|powell|warsh|\becb\b|\bbce\b|lagarde|\bboj\b|ueda|bank of england|\bboe\b|central bank|banco central|rate (cut|hike|decision)|interest rate|\bsnb\b|pboc|\brba\b|bank of canada)/i],
  ['energia', /(opec|opep|crude|\boil\b|petróleo|brent|\bwti\b|refiner|\blng\b|natural gas|pipeline|oleoducto|barrel|barril)/i],
  ['comercio', /(tariff|arancel|trade (war|deal|truce)|export control|chips?\b|semiconductor|rare earth|tierras raras|\bwto\b|soybean)/i],
  ['sanciones', /(sanction|sanción|ofac|embargo|blacklist|asset freeze|shadow fleet|flota fantasma)/i],
  ['guerra', /(ukrain|ucrania|russia|rusia|taiwan|taiwán|\bpla\b|military|troops|\bwar\b|guerra|sudan|sudán|north korea|missile|misil|drone|nato|otan)/i],
  ['elecciones', /(election|elección|\bvote\b|votación|referendum|parliament|parlamento|coalition|prime minister|primer ministro)/i],
  ['empresa', /(earnings|quarterly results|resultados|guidance|beats? estimates|misses? estimates|revenue|ingresos|profit warning|contract (award|worth)|wins? .*contract|pentagon awards|acquisition|acquire[sd]?|merger|takeover|buyback|layoffs|despidos|ipo\b|chapter 11|bankruptcy|\b(nvidia|amd|micron|intel|tsmc|asml|broadcom|qualcomm|arm holdings|applied materials|lam research|exxon|chevron|conocophillips|occidental|schlumberger|slb|halliburton|lockheed|raytheon|rtx|northrop|general dynamics|l3harris|boeing|palantir)\b)/i],
  ['macro', /(\bcpi\b|\bpce\b|inflation|inflación|payrolls|\bgdp\b|\bpib\b|unemployment|jobless|\bpmi\b|retail sales|yields|treasury|bond|deficit|debt|deuda|recession|recesión)/i],
];
const cat = (t) => (CATS.find(([, re]) => re.test(t)) || ['macro'])[0];
const decode = (s) => String(s || '').replace(/<!\[CDATA\[([\s\S]*?)\]\]>/g, '$1').replace(/<br\s*\/?>/gi, ' ').replace(/<[^>]+>/g, '')
  .replace(/&amp;/g, '&').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"').replace(/&#39;|&apos;/g, "'").replace(/&nbsp;/g, ' ')
  .replace(/&#(\d+);/g, (_, n) => String.fromCodePoint(+n)).replace(/&#x([0-9a-f]+);/gi, (_, n) => String.fromCodePoint(parseInt(n, 16))).replace(/\s+/g, ' ').trim();
const STOP = new Set('the a an of to in on for and or is are was were be by with at from as that this it its after over says said will would could amid new us u.s. vs el la los las de del en y que por para con un una al se su sus'.split(' '));
const tokens = (s) => new Set(s.toLowerCase().replace(/\s+-\s+[^-]{2,40}$/, '').replace(/[^\p{L}\p{N} ]/gu, ' ').split(/\s+/).filter((w) => w.length > 2 && !STOP.has(w)));
const jacc = (a, b) => { let i = 0; for (const x of a) if (b.has(x)) i++; return i / (a.size + b.size - i || 1); };

const recent = []; // historias de las últimas 6 h
let warm = true;
setTimeout(() => (warm = false), 75000);
function emitNews({ title, url, src, tier, time, backfill, unverified }) {
  title = decode(title);
  if (!title || title.length < 14 || NOISE.test(title)) return;
  if (title.length > 260) title = title.slice(0, 257) + '…';
  const tk = tokens(title);
  if (tk.size < 3) return;
  const now = Date.now();
  while (recent.length && now - recent[0].seenAt > 6 * 3600e3) recent.shift();
  // ¿es la misma historia que otra reciente?
  let best = null, bs = 0;
  for (const r of recent) { const s = jacc(tk, r.tk); if (s > bs) { bs = s; best = r; } }
  if (best && bs >= 0.5) {
    if (!best.srcs.includes(src)) {
      best.srcs.push(src);
      const verified = best.unverified && !unverified;
      if (verified) best.unverified = false;
      const p = best.p < 3 && best.srcs.length >= 3 && HOT.test(best.title) ? 3 : best.p;
      const up = p !== best.p; best.p = p;
      out({ t: 'confirm', id: best.id, src, n: best.srcs.length, verified, p });
      if ((up || verified) && !best.old) ai(best);
    }
    return;
  }
  let p = HOT.test(title) ? 3 : WARM.test(title) ? 2 : 1;
  if (tier === 1 && p < 2) p = 2; // lo oficial nunca es ruido
  if (unverified && p === 3) p = 2; // Telegram sin confirmar no salta como urgente
  const g = geo(title);
  const item = {
    t: 'news', id: now.toString(36) + Math.random().toString(36).slice(2, 7), title, url: /^https?:\/\//.test(url || '') ? url : '', src, tier,
    cat: cat(title), p, time: time || now, seenAt: now, lat: g?.lat, lon: g?.lon, unverified: !!unverified,
    old: !!backfill || warm || (time && now - time > 3 * 3600e3), srcs: [src],
  };
  recent.push({ ...item, tk });
  out(item);
  logLine(item);
  if (item.p >= 2 && !item.old) ai(item);
}

/* ---- RSS / Atom (bancos centrales, oficiales, medios) ---- */
const FEEDS = [
  // bancos centrales y fuentes oficiales: nivel 1
  ['Fed · comunicados', 'https://www.federalreserve.gov/feeds/press_all.xml', 1], ['Fed · discursos', 'https://www.federalreserve.gov/feeds/speeches.xml', 1],
  ['BCE', 'https://www.ecb.europa.eu/rss/press.html', 1], ['Banco de Inglaterra', 'https://www.bankofengland.co.uk/rss/news', 1],
  ['Banco de Japón', 'https://www.boj.or.jp/en/rss/whatsnew.xml', 1], ['Banco de Canadá', 'https://www.bankofcanada.ca/content_type/press-releases/feed/', 1],
  ['RBA', 'https://www.rba.gov.au/rss/rss-cb-media-releases.xml', 1], ['BLS', 'https://www.bls.gov/feed/bls_latest.rss', 1],
  ['ONU', 'https://news.un.org/feed/subscribe/en/news/all/rss.xml', 1],
  // medios
  ['Al Jazeera', 'https://www.aljazeera.com/xml/rss/all.xml', 2], ['BBC', 'https://feeds.bbci.co.uk/news/world/rss.xml', 2],
  ['OilPrice', 'https://oilprice.com/rss/main', 2], ['gCaptain', 'https://gcaptain.com/feed/', 2],
  ['Defense News', 'https://www.defensenews.com/arc/outboundfeeds/rss/?outputType=xml', 2], ['CNBC', 'https://www.cnbc.com/id/100003114/device/rss/rss.html', 2],
];
const GNEWS = ['Strait of Hormuz', 'tanker attack', 'OPEC', 'Iran', 'Houthi', 'Ukraine refinery strike', 'Taiwan PLA', 'tariffs China', 'Federal Reserve Warsh',
  'ECB Lagarde', 'Bank of Japan', 'oil prices', 'gold price', 'Venezuela oil', 'Israel Lebanon', 'Sudan RSF', 'sanctions', 'Treasury yields',
  // empresas: energía, defensa y semiconductores
  'Lockheed Martin OR Northrop Grumman OR RTX OR General Dynamics OR L3Harris', 'Pentagon contract award billion', 'Exxon OR Chevron OR ConocoPhillips OR Occidental',
  'Nvidia OR TSMC OR ASML OR Micron OR Broadcom', 'chip export controls Nvidia China', 'semiconductor earnings guidance', 'oil major earnings', 'defense stocks Europe Rheinmetall'];
function parseFeed(xml) {
  const items = [];
  const blocks = xml.match(/<item[\s>][\s\S]*?<\/item>/gi) || xml.match(/<entry[\s>][\s\S]*?<\/entry>/gi) || [];
  for (const b of blocks.slice(0, 40)) {
    const title = (b.match(/<title[^>]*>([\s\S]*?)<\/title>/i) || [])[1];
    let link = (b.match(/<link[^>]*>([\s\S]*?)<\/link>/i) || [])[1];
    if (!link || !link.trim()) link = (b.match(/<link[^>]*href="([^"]+)"/i) || [])[1];
    const d = (b.match(/<(pubDate|updated|published|dc:date)[^>]*>([\s\S]*?)<\/\1>/i) || [])[2];
    const t = d ? Date.parse(decode(d)) : NaN;
    items.push({ title, url: decode(link), time: isNaN(t) ? null : t });
  }
  return items;
}
const etags = new Map();
async function pollFeed(name, url, tier, first) {
  const e = etags.get(url) || {};
  const h = {};
  if (e.etag) h['If-None-Match'] = e.etag;
  if (e.lm) h['If-Modified-Since'] = e.lm;
  const r = await req(url, { headers: h });
  if (r.status === 304) return status(name, 'ok', 'no changes');
  etags.set(url, { etag: r.headers.get('etag'), lm: r.headers.get('last-modified') });
  const items = parseFeed(await r.text());
  for (const it of items.reverse()) emitNews({ ...it, src: name, tier, backfill: first });
  status(name, 'ok', items.length + ' entries');
}
function startFeeds() {
  const feeds = [...FEEDS, ...((CFG.feeds || []).map((f) => [f.name, f.url, f.tier || 2]))];
  for (const [name, url, tier] of feeds) {
    let first = true;
    every(tier === 1 ? 20000 : 45000, async () => { try { await pollFeed(name, url, tier, first); first = false; } catch (e) { status(name, 'error', e.message); } }, 4000);
  }
  // Google News devuelve 429 con ~20 peticiones por minuto: se agrupan 4 búsquedas por petición con OR
  // y se recorren en serie, una cada 10 s, cada 5 min (≈1,4 peticiones por minuto).
  const qs = [...GNEWS, ...(CFG.googleNews || [])], groups = [];
  for (let i = 0; i < qs.length; i += 4) groups.push(qs.slice(i, i + 4).map((q) => '(' + q + ')').join(' OR '));
  let first = true;
  every(5 * 60000, async () => {
    let ok = 0, err = '';
    for (const q of groups) {
      try {
        const items = parseFeed(await politeText(`https://news.google.com/rss/search?q=${encodeURIComponent(q + ' when:1h')}&hl=en-US&gl=US&ceid=US:en`, { cool: 10 }));
        for (const it of items.reverse()) {
          const m = String(decode(it.title)).match(/\s-\s([^-]+)$/);
          emitNews({ ...it, title: decode(it.title).replace(/\s-\s[^-]+$/, ''), src: 'G.News · ' + (m ? m[1].slice(0, 26) : '?'), tier: 2, backfill: first });
        }
        ok++;
      } catch (e) { err = e.message; if (/429/.test(err)) break; }
      await sleep(10000);
    }
    first = false;
    if (ok) status('Google News', 'ok', `${qs.length} searches in ${groups.length} requests${err ? ` · ${groups.length - ok} failed: ${err}` : ''}`);
    else status('Google News', 'error', err);
  }, 30000);
}

/* ---- Telegram: canales públicos (lectura sin cuenta en t.me/s/) ---- */
const TG_DEFAULT = [
  ['FinancialJuice', 2, false], ['TreeNewsFeed', 2, false], ['bloomberg', 2, false], ['AJENews_Official', 2, false], ['kyivindependent_official', 2, false],
  ['idfofficial', 1, false], ['manniefabian', 2, false], ['clashreport', 3, true], ['warmonitors', 3, true], ['OSINTLive', 3, true],
  ['Middle_East_Spectator', 3, true], ['WatcherGuru', 3, true],
];
function startTelegram() {
  const extra = (CFG.telegram || []).filter((c) => !TG_DEFAULT.some(([n]) => n.toLowerCase() === c.toLowerCase())).map((c) => [c, 3, true]);
  const chans = CFG.telegramDefaults === false ? extra : [...TG_DEFAULT, ...extra];
  chans.forEach(([ch, tier, unv], i) => {
    let first = true, lastPost = 0;
    every(25000 + i * 700, async () => {
      try {
        const html = await getText(`https://t.me/s/${encodeURIComponent(ch)}`);
        const msgs = html.split('tgme_widget_message_wrap').slice(1);
        let n = 0;
        for (const m of msgs) {
          const post = (m.match(/data-post="[^/]+\/(\d+)"/) || [])[1];
          if (!post || +post <= lastPost) continue;
          lastPost = Math.max(lastPost, +post);
          const text = (m.match(/tgme_widget_message_text[^>]*>([\s\S]*?)<\/div>/) || [])[1];
          const dt = (m.match(/datetime="([^"]+)"/) || [])[1];
          if (!text) continue;
          const clean = decode(text).replace(/(https?:\/\/\S+)/g, '').replace(/@\w+/g, '').trim();
          emitNews({ title: clean.split(/(?<=[.!?])\s/)[0].slice(0, 240) || clean.slice(0, 240), url: `https://t.me/${ch}/${post}`, src: 'TG · ' + ch, tier, time: dt ? Date.parse(dt) : null, backfill: first, unverified: unv });
          n++;
        }
        first = false;
        status('Telegram', 'ok', chans.length + ' channels');
      } catch (e) { status('Telegram', 'error', ch + ': ' + e.message); }
    }, 3000);
  });
}

/* ---- GDELT: artículos y picos de atención ---- */
// GDELT exige paréntesis alrededor de los OR y rechaza palabras de menos de 3 letras ("pla"); pide como mucho 1 petición cada 5 s.
const GD_TOPICS = { Ormuz: '("strait of hormuz" OR hormuz)', 'Mar Rojo': '(houthi OR "red sea") shipping', OPEP: 'opec', Taiwán: 'taiwan (blockade OR drills OR "chinese military")',
  Ucrania: 'ukraine (strike OR refinery OR offensive)', Aranceles: 'tariffs (china OR trump)', 'Bancos centrales': '("rate hike" OR "rate cut")', Golpe: '(coup OR "martial law")', Venezuela: 'venezuela (oil OR military)' };
// GDELT contesta errores de consulta y de límite en texto plano con código 200: se muestra ese texto en lugar de «Unexpected token».
async function gdeltJSON(url) {
  const t = await politeText(url, { timeout: 30000, tries: 1, cool: 15 });
  try { return JSON.parse(t); } catch { throw new Error('GDELT: ' + (t.replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ').trim().slice(0, 140) || 'empty answer')); }
}
function startGdelt() {
  let first = true;
  every(15 * 60000, async () => {
    try {
      const q = encodeURIComponent('(hormuz OR tanker OR missile OR airstrike OR sanctions OR blockade OR coup OR "martial law" OR opec OR "rate decision") sourcelang:english');
      const j = await gdeltJSON(`https://api.gdeltproject.org/api/v2/doc/doc?query=${q}&mode=artlist&format=json&timespan=20min&maxrecords=60&sort=datedesc`);
      for (const a of (j.articles || []).reverse()) {
        const d = a.seendate ? Date.parse(a.seendate.replace(/(\d{4})(\d{2})(\d{2})T(\d{2})(\d{2})(\d{2})Z/, '$1-$2-$3T$4:$5:$6Z')) : null;
        emitNews({ title: a.title, url: a.url, src: 'GDELT · ' + (a.domain || ''), tier: 3, time: d, backfill: first });
      }
      first = false;
      status('GDELT', 'ok', (j.articles || []).length + ' articles');
    } catch (e) { status('GDELT', 'error', e.message); }
    let bad = 0; const badN = [];
    for (const [name, q] of Object.entries(GD_TOPICS)) {
      await sleep(6000);
      try {
        const u = `https://api.gdeltproject.org/api/v2/doc/doc?query=${encodeURIComponent(q)}&mode=timelinevolraw&format=json&timespan=48h`;
        const j = await gdeltJSON(u).catch(async (e) => { if (/429/.test(e.message)) throw e; await sleep(8000); return gdeltJSON(u); });
        const pts = (j.timeline?.[0]?.data || []).map((d) => +d.value).filter((v) => !isNaN(v));
        if (pts.length > 24) {
          const last = mean(pts.slice(-2)), base = pts.slice(0, -2);
          const z = (last - mean(base)) / sd(base);
          out({ t: 'attn', topic: name, z: +z.toFixed(2), ratio: +(last / (mean(base) || 1)).toFixed(2), series: pts.slice(-96) });
        }
      } catch (e) { bad++; badN.push(name + ': ' + e.message); if (/429/.test(e.message)) break; }
    }
    const nT = Object.keys(GD_TOPICS).length;
    if (bad >= nT || /429/.test(badN.at(-1) || '')) status('GDELT', 'error', badN.at(-1)); else status('GDELT', 'ok', `articles + ${nT - bad}/${nT} attention topics${bad ? ' · missed ' + badN.map((x) => x.split(':')[0]).join(', ') : ''}`);
  });
}

/* =====================================================================
   2. HYPERLIQUID: precios 24/7, bloques grandes, flujo y escáner swing
   ===================================================================== */
const HL = 'https://api.hyperliquid.xyz/info';
const hl = (body) => getJSON(HL, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
// Solo el despliegue xyz (trade.xyz), que es el líquido.
const WATCH = { 'xyz:CL': 'WTI', 'xyz:BRENTOIL': 'Brent', 'xyz:GOLD': 'Oro', 'xyz:SILVER': 'Plata', 'xyz:NATGAS': 'Gas natural', 'xyz:COPPER': 'Cobre',
  'xyz:SP500': 'S&P 500', 'xyz:XYZ100': 'Nasdaq 100', 'xyz:DXY': 'DXY', 'xyz:EUR': 'EURUSD', 'xyz:JPY': 'USDJPY', BTC: 'Bitcoin', ETH: 'Ether',
  // valores de energía, defensa y semiconductores que cotizan 24/7 en trade.xyz
  'xyz:NVDA': 'NVDA', 'xyz:AMD': 'AMD', 'xyz:MU': 'MU', 'xyz:INTC': 'INTC', 'xyz:TSM': 'TSM', 'xyz:ASML': 'ASML', 'xyz:AVGO': 'AVGO', 'xyz:QCOM': 'QCOM',
  'xyz:ARM': 'ARM', 'xyz:AMAT': 'AMAT', 'xyz:LRCX': 'LRCX', 'xyz:SMH': 'SMH', 'xyz:CVX': 'CVX', 'xyz:XLE': 'XLE', 'xyz:PLTR': 'PLTR' };
const EQUITY = new Set(['NVDA', 'AMD', 'MU', 'INTC', 'TSM', 'ASML', 'AVGO', 'QCOM', 'ARM', 'AMAT', 'LRCX', 'SMH', 'CVX', 'XLE', 'PLTR']);
const BLOCK = { WTI: 150e3, Brent: 150e3, Oro: 250e3, Plata: 100e3, 'Gas natural': 75e3, Cobre: 75e3, 'S&P 500': 400e3, 'Nasdaq 100': 400e3, DXY: 150e3, EURUSD: 200e3, USDJPY: 200e3, Bitcoin: 2e6, Ether: 1e6, NVDA: 500e3, MU: 300e3, AMD: 200e3, TSM: 150e3, INTC: 150e3, ASML: 100e3, AVGO: 100e3, QCOM: 75e3, ARM: 75e3, AMAT: 75e3, LRCX: 75e3, SMH: 75e3, CVX: 75e3, XLE: 75e3, PLTR: 100e3, ...(CFG.blocks || {}) };
const PX = {}; // k -> {px, prev, funding, oi, vol, candles:[[t,o,h,l,c,v]], flow:[[t,signedNotional]]}
const P = (k) => PX[k] || (PX[k] = { flow: [], candles: [] });
function startHyperliquid() {
  const map = new Map(Object.entries({ ...WATCH, ...(CFG.hlExtra || {}) }));
  const byDex = {};
  for (const coin of map.keys()) { const dex = coin.includes(':') ? coin.split(':')[0] : ''; (byDex[dex] ||= []).push(coin); }
  // precios cada 1,5 s
  every(1500, async () => {
    for (const [dex, coins] of Object.entries(byDex)) {
      try {
        const mids = await hl(dex ? { type: 'allMids', dex } : { type: 'allMids' });
        for (const c of coins) if (mids?.[c]) { const k = map.get(c); P(k).px = +mids[c]; out({ t: 'px', k, px: +mids[c], src: 'Hyperliquid ' + c }); }
        status('Hyperliquid', 'ok', '24/7 · ' + map.size + ' markets');
      } catch (e) { status('Hyperliquid', 'error', e.message); }
    }
  });
  // contexto: 24 h, financiación, posición abierta
  every(15000, async () => {
    for (const dex of Object.keys(byDex)) {
      try {
        const [meta, ctxs] = await hl(dex ? { type: 'metaAndAssetCtxs', dex } : { type: 'metaAndAssetCtxs' });
        meta.universe.forEach((u, i) => {
          const k = map.get(u.name), c = ctxs[i];
          if (!k || !c) return;
          const p = P(k);
          Object.assign(p, { prev: +c.prevDayPx, funding: +c.funding, oi: +c.openInterest * +c.markPx, vol: +c.dayNtlVlm });
          const arr = (ST.oi[k] ||= []);
          if (!arr.length || Date.now() - arr[arr.length - 1][0] > 10 * 60000) { arr.push([Date.now(), p.oi]); if (arr.length > 1100) arr.shift(); }
          out({ t: 'ctx', k, prev: p.prev, funding: p.funding, oi: p.oi, vol: p.vol, mark: +c.markPx });
        });
      } catch (e) { status('Hyperliquid', 'error', 'ctx ' + e.message); }
      await sleep(300);
    }
  });
  // velas horarias de 30 días (base estadística del escáner) y de 5 min para los gráficos
  const loadCandles = async () => {
    for (const [coin, k] of map) {
      try {
        const now = Date.now();
        const c = await hl({ type: 'candleSnapshot', req: { coin, interval: '1h', startTime: now - 30 * 864e5, endTime: now } });
        if (Array.isArray(c) && c.length) {
          P(k).candles = c.map((x) => [x.t, +x.o, +x.h, +x.l, +x.c, +x.v * +x.c]);
          out({ t: 'hist', k, pts: c.filter((x) => x.t > now - 48 * 3600e3).map((x) => [x.t, +x.c]) });
        }
      } catch {}
      await sleep(250);
    }
    status('Escáner', 'ok', '30-day candles loaded');
  };
  loadCandles();
  setInterval(loadCandles, 3600e3);
  // operaciones en directo: bloques grandes y flujo comprador/vendedor
  if (typeof WebSocket === 'undefined') return status('Bloques HL', 'error', 'needs Node 22+');
  const pend = new Map(); // agregación de barridos del mismo tomador
  const connect = () => {
    const ws = new WebSocket('wss://api.hyperliquid.xyz/ws');
    let ping;
    ws.onopen = () => {
      for (const coin of map.keys()) ws.send(JSON.stringify({ method: 'subscribe', subscription: { type: 'trades', coin } }));
      ping = setInterval(() => { try { ws.send(JSON.stringify({ method: 'ping' })); } catch {} }, 30000);
      status('Bloques HL', 'ok', 'live trades');
    };
    ws.onmessage = (m) => {
      let d; try { d = JSON.parse(m.data); } catch { return; }
      if (d.channel !== 'trades') return;
      for (const tr of d.data || []) {
        const k = map.get(tr.coin); if (!k) continue;
        const notional = +tr.px * +tr.sz, buy = tr.side === 'B';
        const taker = buy ? tr.users?.[0] : tr.users?.[1];
        P(k).flow.push([tr.time, buy ? notional : -notional]);
        const key = k + '|' + taker + '|' + tr.side;
        const g = pend.get(key) || { k, buy, taker, notional: 0, qty: 0, pxs: [], t0: tr.time, fills: 0 };
        g.notional += notional; g.qty += +tr.sz; g.pxs.push(+tr.px); g.fills++; g.t1 = tr.time;
        pend.set(key, g);
      }
    };
    ws.onclose = () => { clearInterval(ping); status('Bloques HL', 'error', 'reconectando'); setTimeout(connect, 3000); };
    ws.onerror = () => {};
  };
  connect();
  setInterval(() => {
    const now = Date.now();
    for (const [key, g] of pend) {
      if (now - g.t1 < 2500) continue; // espera a que termine el barrido
      pend.delete(key);
      if (g.notional < (BLOCK[g.k] || 250e3)) continue;
      const w = (ST.hlWhales[g.taker] ||= { n: 0, vol: 0, first: now });
      w.n++; w.vol += g.notional;
      const avg = g.pxs.reduce((a, b) => a + b, 0) / g.pxs.length;
      const slip = (Math.max(...g.pxs) / Math.min(...g.pxs) - 1) * 100;
      const blk = { t: 'block', k: g.k, side: g.buy ? 'BUY' : 'SELL', notional: Math.round(g.notional), px: avg, fills: g.fills, slip: +slip.toFixed(3), addr: g.taker, repeat: w.n, whaleVol: Math.round(w.vol) };
      out(blk);
      logLine(blk);
    }
    for (const k in PX) { const f = PX[k].flow; while (f.length && now - f[0][0] > 4 * 3600e3) f.shift(); }
  }, 1500);
}

// escáner estadístico de swing: z-scores de 4 h y 24 h frente a 30 días, rupturas, volumen, posición abierta, financiación, flujo
const alerted = {};
function scan() {
  const rows = [];
  const now = Date.now();
  for (const [k, p] of Object.entries(PX)) {
    const c = p.candles;
    if (!p.px || c.length < 200) continue;
    const closes = c.map((x) => x[4]);
    const logr = (h) => { const r = []; for (let i = h; i < closes.length; i++) r.push(Math.log(closes[i] / closes[i - h])); return r; };
    const r4s = logr(4), r24s = logr(24);
    const r4 = Math.log(p.px / closes[closes.length - 4]), r24 = Math.log(p.px / closes[closes.length - 24]);
    const z4 = (r4 - mean(r4s)) / sd(r4s), z24 = (r24 - mean(r24s)) / sd(r24s);
    const last20d = c.slice(-480, -1);
    const hi20 = Math.max(...last20d.map((x) => x[2])), lo20 = Math.min(...last20d.map((x) => x[3]));
    const brk = p.px > hi20 ? 1 : p.px < lo20 ? -1 : 0;
    const dayVol = []; for (let i = 24; i <= c.length; i += 24) dayVol.push(c.slice(i - 24, i).reduce((a, x) => a + x[5], 0));
    const vol24 = c.slice(-24).reduce((a, x) => a + x[5], 0);
    const volx = vol24 / (mean(dayVol.slice(0, -1)) || 1);
    const atr = mean(c.slice(-24 * 14).map((x) => (x[2] - x[3]) / x[4])), atrNow = mean(c.slice(-6).map((x) => (x[2] - x[3]) / x[4]));
    const oiArr = ST.oi[k] || [];
    const oiPrev = oiArr.find((x) => x[0] >= now - 24 * 3600e3);
    const oi24 = oiPrev && p.oi ? (p.oi / oiPrev[1] - 1) * 100 : null;
    const fundAnn = p.funding != null ? p.funding * 24 * 365 * 100 : null;
    const f1 = p.flow.filter((x) => now - x[0] < 3600e3);
    const buy = f1.filter((x) => x[1] > 0).reduce((a, x) => a + x[1], 0), sell = -f1.filter((x) => x[1] < 0).reduce((a, x) => a + x[1], 0);
    const imb = buy + sell > 0 ? (buy - sell) / (buy + sell) : null;
    const score = Math.max(Math.abs(z4), Math.abs(z24)) + (brk ? 1 : 0) + (volx > 1.8 ? 0.7 : 0) + (oi24 != null && Math.abs(oi24) > 15 ? 0.7 : 0) + (fundAnn != null && Math.abs(fundAnn) > 40 ? 0.5 : 0);
    const row = { k, px: p.px, r4: r4 * 100, z4, r24: r24 * 100, z24, brk, hi20, lo20, volx, atrx: atrNow / (atr || 1), oi24, fundAnn, imb, flow1h: buy - sell, score };
    rows.push(row);
    // alertas de swing (una por tipo y activo cada 4 h)
    const fire = (type, p, title) => { const key = k + type; if (now - (alerted[key] || 0) < 4 * 3600e3) return; alerted[key] = now; out({ t: 'alert', kind: 'escáner', p, title, k, src: 'Escáner' }); };
    if (Math.abs(z24) >= 2.5) fire('z24', Math.abs(z24) >= 3.2 ? 3 : 2, `${k} ${r24 >= 0 ? '+' : ''}${fn(r24 * 100, 2)}% en 24 h: ${fn(z24, 1)} standard deviations versus 30 days`);
    if (Math.abs(z4) >= 3) fire('z4', 3, `${k} ${r4 >= 0 ? "+" : ""}${fn(r4 * 100, 2)}% in 4 h: move of ${fn(z4, 1)} sigmas`);
    if (brk && volx >= 1.5) fire('brk' + brk, 2, `${k} breaks the ${brk > 0 ? 'high' : 'low'} 20-day (${fn(brk > 0 ? hi20 : lo20, 2)}) with volume ×${fn(volx, 1)}`);
    if (oi24 != null && Math.abs(oi24) >= 20) fire('oi', 2, `${k}: open interest ${oi24 >= 0 ? '+' : ''}${fn(oi24, 0)}% en 24 h (${oi24 > 0 ? 'new money in' : 'sale'})`);
    if (fundAnn != null && Math.abs(fundAnn) >= 60) fire('fund', 2, `${k}: extreme funding ${fn(fundAnn, 0)}% annualised (positioning ${fundAnn > 0 ? 'very long' : 'very short'})`);
  }
  rows.sort((a, b) => b.score - a.score);
  out({ t: 'scan', rows });
}

/* =====================================================================
   3. POLYMARKET: probabilidades, ballenas en cadena e indicios de información privilegiada
   ===================================================================== */
const PM_REL = /(iran|israel|gaza|hamas|hezbollah|leban|syria|yemen|houthi|hormuz|saudi|ukrain|russia|putin|zelensk|nato|china|taiwan|xi jinping|north korea|venezuela|maduro|cuba|military|strike|invade|invasion|war\b|ceasefire|troops|missile|nuclear|regime|coup|sanction|tariff|trade deal|trade war|fed\b|fomc|rate (cut|hike)|interest rate|ecb|boj|bank of japan|bank of england|recession|inflation|cpi|gdp|unemployment|jobs report|payroll|shutdown|debt ceiling|default|oil|crude|wti|brent|opec|gold|silver|natural gas|treasury|10-year|dollar|s&p|nasdaq|election|prime minister|president|parliament|blockade|airspace|embargo|greenland|panama|canal)/i;
const PM_NOISE = /(\bvs\.?\b|\bbo[1357]\b|counter-strike|league of legends|dota|valorant|\bnba\b|\bnfl\b|\bnhl\b|\bmlb\b|premier league|champions league|ufc|tennis|grand slam|tweets?\b|# tweets|elon musk #|mrbeast|youtube|spotify|box office|oscars?|grammy|eurovision|temperature in|highest temperature|bitcoin (up|down)|ethereum (up|down)|solana|xrp|dogecoin|price of .* on|up or down)/i;
const isRel = (t) => PM_REL.test(t || '') && !PM_NOISE.test(t || '');
const PM = { markets: new Map(), byCond: new Map(), seenTx: new Set(), wallets: new Map(), clusters: new Map() };
function startPolymarket() {
  const tags = CFG.polyTags || ['geopolitics', 'middle-east', 'oil', 'fed-rates', 'economy', 'trade-war', 'world', 'politics'];
  // mercados relevantes con su probabilidad y volumen
  every(30000, async () => {
    const items = [];
    for (const tag of tags) {
      try {
        const j = await getJSON(`https://gamma-api.polymarket.com/events?active=true&closed=false&order=volume24hr&ascending=false&limit=30&tag_slug=${encodeURIComponent(tag)}`);
        for (const ev of j || []) {
          const ms = (ev.markets || []).map((m) => { let pr = m.outcomePrices; try { pr = JSON.parse(pr); } catch {} let tk = m.clobTokenIds; try { tk = JSON.parse(tk); } catch {} return { m, p: +((pr || [])[0]), tk: (tk || [])[0] }; })
            .filter(({ m, p }) => !m.closed && p > 0.02 && p < 0.98 && isRel((m.question || '') + ' ' + ev.title))
            .sort((a, b) => +(b.m.volume24hr || 0) - +(a.m.volume24hr || 0)).slice(0, 3);
          for (const { m, p, tk } of ms) {
            let outs = m.outcomes; try { outs = JSON.parse(outs); } catch {}
            const it = { id: m.id, cond: m.conditionId, token: tk, q: m.question || ev.title, ev: ev.title, p, o: (outs || [])[0] || 'Yes', vol: +(m.volume24hr || 0), liq: +(m.liquidityNum || m.liquidity || 0), url: 'https://polymarket.com/event/' + ev.slug, tag, end: m.endDate };
            items.push(it);
            PM.markets.set(it.id, it);
            if (it.cond) PM.byCond.set(it.cond, it);
          }
        }
      } catch (e) { status('Polymarket', 'error', tag + ': ' + e.message); }
      await sleep(300);
    }
    const uniq = [...new Map(items.map((i) => [i.id, i])).values()].sort((a, b) => b.vol - a.vol).slice(0, 80);
    if (uniq.length) { out({ t: 'poly', items: uniq }); status('Polymarket', 'ok', uniq.length + ' relevant markets'); }
  });
  // las anomalías de probabilidad se calculan en startPmHistory (data-api v2)
  // operaciones en cadena: WebSocket en directo (todas) + REST de respaldo (solo grandes)
  const MIN = CFG.whaleMin || 5000;
  const onTrade = (tr) => {
    const tx = tr.transactionHash || tr.transaction_hash;
    const asset = tr.asset || tr.token_id;
    const key = tx + '|' + asset + '|' + (tr.proxyWallet || tr.proxy_wallet);
    if (!tx || PM.seenTx.has(key)) return;
    PM.seenTx.add(key); if (PM.seenTx.size > 50000) PM.seenTx.clear();
    const size = +tr.size, price = +tr.price, notional = size * price;
    const title = tr.title || '';
    if (notional < MIN || !isRel(title + ' ' + (tr.eventSlug || tr.event_slug || ''))) return;
    scoreWhale({
      wallet: tr.proxyWallet || tr.proxy_wallet, name: tr.name || tr.pseudonym || '', side: tr.side, outcome: tr.outcome, price, size, notional, title,
      slug: tr.eventSlug || tr.event_slug || tr.slug, cond: tr.conditionId || tr.condition_id, time: (+tr.timestamp || 0) * (String(tr.timestamp).length > 11 ? 1 : 1000), tx,
    });
  };
  let wsUp = false;
  if (typeof WebSocket !== 'undefined') {
    const connect = () => {
      const ws = new WebSocket('wss://ws-live-data.polymarket.com');
      let ping, lastMsg = Date.now();
      ws.onopen = () => {
        ws.send(JSON.stringify({ action: 'subscribe', subscriptions: [{ topic: 'activity', type: 'trades' }] }));
        ping = setInterval(() => { if (Date.now() - lastMsg > 60000) { try { ws.close(); } catch {} } }, 15000);
        wsUp = true; status('Polymarket cadena', 'ok', 'live trade flow');
      };
      ws.onmessage = (m) => { lastMsg = Date.now(); if (!m.data || m.data === 'PONG') return; try { const d = JSON.parse(m.data); if (d.payload) onTrade(d.payload); } catch {} };
      ws.onclose = () => { clearInterval(ping); wsUp = false; status('Polymarket cadena', 'error', 'reconnecting'); setTimeout(connect, 4000); };
      ws.onerror = () => {};
    };
    connect();
  }
  every(20000, async () => {
    try {
      let rows;
      try { rows = (await getJSON(`https://data-api.polymarket.com/v2/trades?limit=200&filter_type=CASH&filter_amount=${MIN}`, { timeout: 20000 })).data; }
      catch { const j = await getJSON(`https://data-api.polymarket.com/trades?limit=200&filterType=CASH&filterAmount=${MIN}`, { timeout: 20000 }); rows = Array.isArray(j) ? j : j.data; }
      for (const tr of (rows || []).slice().reverse()) onTrade(tr);
      if (!wsUp) status('Polymarket cadena', 'ok', 'trades every 20 s (REST; live socket reconnecting)');
    } catch (e) { if (!wsUp) status('Polymarket cadena', 'error', 'REST ' + e.message); }
  });
}
async function walletProfile(addr) {
  const c = PM.wallets.get(addr);
  if (c && Date.now() - c.at < 6 * 3600e3) return c;
  const prof = { at: Date.now(), n: null, firstTs: null, value: null };
  try {
    const j = await getJSON(`https://data-api.polymarket.com/v2/trades?user=${addr}&limit=100&taker_only=false`);
    const rows = j.data || [];
    prof.n = rows.length + (j.pagination?.has_more ? 100 : 0);
    if (rows.length) prof.firstTs = Math.min(...rows.map((r) => +r.timestamp)) * 1000;
    prof.markets = new Set(rows.map((r) => r.condition_id)).size;
  } catch {}
  try { const v = await getJSON(`https://data-api.polymarket.com/v2/value?user=${addr}`); prof.value = +v.data?.value || null; } catch {}
  PM.wallets.set(addr, prof);
  return prof;
}
async function scoreWhale(w) {
  const prof = await walletProfile(w.wallet);
  const mk = PM.byCond.get(w.cond);
  const ageDays = prof.firstTs ? (Date.now() - prof.firstTs) / 864e5 : null;
  const reasons = [];
  let s = Math.min(35, Math.log10(w.notional / 5000) * 25 + 10);
  if (w.side === 'BUY' && w.price <= 0.15) { s += 25; reasons.push(`bet against consensus at ${(w.price * 100).toFixed(0)}¢`); }
  else if (w.side === 'BUY' && w.price <= 0.3) { s += 14; reasons.push(`cheap buy at ${(w.price * 100).toFixed(0)}¢`); }
  else if (w.price >= 0.93) { s -= 20; }
  if (prof.n != null && prof.n < 10) { s += 25; reasons.push(`almost new wallet (${prof.n} trades)`); }
  else if (prof.n != null && prof.n < 30) { s += 10; reasons.push(`barely active wallet (${prof.n} trades)`); }
  if (ageDays != null && ageDays < 3 && prof.n < 100) { s += 15; reasons.push(`first trade ${ageDays < 1 ? Math.round(ageDays * 24) + ' h' : ageDays.toFixed(1) + ' days ago'}`); }
  if (prof.markets != null && prof.markets <= 2 && prof.n != null && prof.n < 100) { s += 8; reasons.push('concentrated in one or two markets'); }
  if (prof.value && w.notional / prof.value > 0.5) { s += 8; reasons.push('stakes more than half of its portfolio'); }
  if (mk && mk.vol && w.notional / mk.vol > 0.1) { s += 12; reasons.push(`${Math.round((w.notional / mk.vol) * 100)}% of the market's daily volume`); }
  // agrupación: varios monederos frescos en el mismo mercado y lado en 2 h
  const ck = w.cond + '|' + w.outcome + '|' + w.side;
  const cl = (PM.clusters.get(ck) || []).filter((x) => Date.now() - x.t < 2 * 3600e3);
  if (!cl.some((x) => x.wallet === w.wallet)) cl.push({ wallet: w.wallet, t: Date.now(), fresh: prof.n != null && prof.n < 30, notional: w.notional });
  PM.clusters.set(ck, cl);
  const freshN = cl.filter((x) => x.fresh).length;
  if (freshN >= 3) { s += 20; reasons.push(`${freshN} new wallets betting the same way within 2 h`); }
  s = Math.max(0, Math.min(100, Math.round(s)));
  const item = { t: 'whale', ...w, score: s, reasons, n: prof.n, ageDays, value: prof.value, mkP: mk?.p, mkUrl: mk?.url || (w.slug ? 'https://polymarket.com/event/' + w.slug : '') };
  out(item);
  logLine(item);
  const lim = CFG.insiderAlert || 60;
  if (s >= lim) out({ t: 'alert', kind: 'ballena', p: s >= 75 ? 3 : 2, title: `${w.side === 'BUY' ? 'Buy' : 'Sell'} of $${Math.round(w.notional).toLocaleString('en-US')} on «${w.outcome}» · ${w.title} (score ${s}: ${reasons.slice(0, 2).join('; ')})`, src: 'Polymarket', url: item.mkUrl });
  if (freshN === 3) out({ t: 'alert', kind: 'ballena', p: 3, title: `Coordinated flow: ${freshN} new wallets buy «${w.outcome}» in ${w.title}`, src: 'Polymarket', url: item.mkUrl });
}

/* =====================================================================
   4. SATÉLITE, MAR Y SISMOS
   ===================================================================== */
const ASSETS = [['Abqaiq', 25.94, 49.68], ['Ras Tanura', 26.64, 50.16], ['Ras Laffan', 25.91, 51.55], ['Kharg (Iran)', 29.24, 50.31], ['Bandar Abbas', 27.18, 56.27],
  ['Fujairah', 25.17, 56.36], ['Jebel Ali', 25.01, 55.06], ['Ruwais', 24.11, 52.73], ['Yanbu', 24.09, 38.06], ['Basra', 30.5, 47.8], ['Novorossiysk', 44.72, 37.79],
  ['Tuapse', 44.1, 39.08], ['Ust-Luga', 59.68, 28.4], ['Primorsk', 60.35, 28.67], ['Ryazan', 54.6, 39.7], ['Volgograd', 48.64, 44.44], ['Kirishi', 59.45, 32.02],
  ['Haifa', 32.8, 35.03], ['Ras Isa (Yemen)', 15.12, 42.6], ['Zueitina', 30.85, 20.12], ['Abadan', 30.34, 48.3], ['Asaluyeh', 27.48, 52.61]];
const hav = (a, b, c, d) => { const r = Math.PI / 180, x = Math.sin((c - a) * r / 2) ** 2 + Math.cos(a * r) * Math.cos(c * r) * Math.sin((d - b) * r / 2) ** 2; return 12742 * Math.asin(Math.sqrt(x)); };
function startFirms() {
  if (!CFG.firmsKey) return status('NASA FIRMS', 'off', 'add your free MAP_KEY in Sources');
  const boxes = { Golfo: '36,10,62,33', 'Rusia y mar Negro': '27,43,50,61', 'Levante y Libia': '18,28,37,36' };
  const done = new Set();
  every(20 * 60000, async () => {
    const fires = [];
    for (const bb of Object.values(boxes)) {
      try {
        const csv = await getText(`https://firms.modaps.eosdis.nasa.gov/api/area/csv/${CFG.firmsKey}/VIIRS_NOAA20_NRT/${bb}/1`, { timeout: 30000 });
        const [head, ...rows] = csv.trim().split('\n');
        const H = head.split(','), ix = (n) => H.indexOf(n);
        for (const r of rows) {
          const c = r.split(','); const lat = +c[ix('latitude')], lon = +c[ix('longitude')], frp = +c[ix('frp')];
          if (isNaN(lat)) continue;
          const near = ASSETS.map(([n, a, b]) => [n, hav(lat, lon, a, b)]).sort((x, y) => x[1] - y[1])[0];
          const f = { lat, lon, frp, when: c[ix('acq_date')] + ' ' + c[ix('acq_time')], asset: near[1] < 8 ? near[0] : null, km: +near[1].toFixed(1) };
          fires.push(f);
          if (f.asset && frp > 15 && !done.has(f.asset + f.when)) { done.add(f.asset + f.when); out({ t: 'alert', kind: 'satélite', p: 3, title: `Thermal hotspot ${f.km} km from ${f.asset} (FRP ${frp} MW, ${f.when} UTC)`, lat, lon, src: 'NASA FIRMS' }); }
        }
        status('NASA FIRMS', 'ok', fires.length + ' hotspots');
      } catch (e) { status('NASA FIRMS', 'error', e.message); }
    }
    out({ t: 'fires', items: fires.slice(0, 2500) });
  });
}
function startAis() {
  if (!CFG.aisKey) return status('AIS', 'off', 'add your free aisstream.io key in Sources');
  if (typeof WebSocket === 'undefined') return status('AIS', 'error', 'needs Node 22+');
  const zones = { Ormuz: [[25.3, 55.6], [27.2, 57.6]], 'Bab el-Mandeb': [[12.0, 42.6], [13.4, 44.0]], Suez: [[29.5, 32.2], [31.5, 32.8]], 'Estrechos daneses': [[54.8, 10.5], [56.2, 12.9]] };
  const seenZ = Object.fromEntries(Object.keys(zones).map((z) => [z, new Map()]));
  const hist = Object.fromEntries(Object.keys(zones).map((z) => [z, []]));
  const tanker = new Set();
  const zoneOf = (lat, lon) => Object.entries(zones).find(([, [[a, b], [c, d]]]) => lat >= a && lat <= c && lon >= b && lon <= d)?.[0];
  const connect = () => {
    const ws = new WebSocket('wss://stream.aisstream.io/v0/stream');
    ws.onopen = () => { ws.send(JSON.stringify({ APIKey: CFG.aisKey, BoundingBoxes: Object.values(zones), FilterMessageTypes: ['PositionReport', 'ShipStaticData'] })); status('AIS', 'ok', 'connected'); };
    ws.onmessage = async (m) => {
      try {
        const d = JSON.parse(typeof m.data === 'string' ? m.data : await m.data.text());
        if (d.error) return status('AIS', 'error', d.error);
        const md = d.MetaData || {};
        if (d.MessageType === 'ShipStaticData') { const ty = d.Message?.ShipStaticData?.Type; if (ty >= 80 && ty <= 89) tanker.add(md.MMSI); return; }
        const z = zoneOf(md.latitude, md.longitude);
        if (z) seenZ[z].set(md.MMSI, { t: Date.now(), lat: md.latitude, lon: md.longitude, sog: d.Message?.PositionReport?.Sog });
      } catch {}
    };
    ws.onclose = () => { status('AIS', 'error', 'reconectando'); setTimeout(connect, 8000); };
    ws.onerror = () => {};
  };
  connect();
  every(60000, async () => {
    const now = Date.now();
    for (const [z, m] of Object.entries(seenZ)) {
      for (const [k, v] of m) if (now - v.t > 3600e3) m.delete(k);
      const ships = [...m.entries()], tk = ships.filter(([k]) => tanker.has(k)).length;
      const h = hist[z]; h.push(ships.length); if (h.length > 24 * 60) h.shift();
      const base = h.length > 180 ? mean(h.slice(0, -60)) : null;
      out({ t: 'ais', zone: z, ships: ships.length, tankers: tk, base, pts: ships.slice(0, 400).map(([k, v]) => [v.lat, v.lon, tanker.has(k) ? 1 : 0]) });
      if (base && base > 15 && ships.length < base * 0.5) out({ t: 'alert', kind: 'mar', p: 3, title: `Traffic in ${z} at half of normal: ${ships.length} ships versus an average of ${Math.round(base)}`, src: 'AIS' });
    }
  });
}
function startUsgs() {
  const done = new Set();
  every(5 * 60000, async () => {
    try {
      const j = await getJSON('https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/4.5_day.geojson');
      const items = (j.features || []).map((f) => ({ id: f.id, mag: f.properties.mag, place: f.properties.place, time: f.properties.time, lon: f.geometry.coordinates[0], lat: f.geometry.coordinates[1], url: f.properties.url }));
      out({ t: 'quakes', items });
      for (const q of items) if (q.mag >= 6.3 && !done.has(q.id) && Date.now() - q.time < 3 * 3600e3) { done.add(q.id); out({ t: 'alert', kind: 'sismo', p: 2, title: `Earthquake M${q.mag} · ${q.place}`, lat: q.lat, lon: q.lon, src: 'USGS', url: q.url }); }
      status('USGS', 'ok', items.length + ' quakes 24 h');
    } catch (e) { status('USGS', 'error', e.message); }
  });
}

/* =====================================================================
   5. IA LOCAL (Ollama, opcional): traducción y puntuación de impacto
   ===================================================================== */
let OLLAMA = null;
const aiQ = [];
async function detectOllama() {
  if (CFG.ollama === false) return status('IA local', 'off', 'disabled');
  try {
    const j = await getJSON('http://127.0.0.1:11434/api/tags', { timeout: 3000 });
    const models = (j.models || []).map((m) => m.name);
    OLLAMA = CFG.ollamaModel && models.includes(CFG.ollamaModel) ? CFG.ollamaModel : models.find((m) => /qwen|llama|mistral|gemma|phi/i.test(m)) || models[0] || null;
    status('IA local', OLLAMA ? 'ok' : 'off', OLLAMA ? 'Ollama · ' + OLLAMA : 'Ollama: no models');
  } catch { status('IA local', 'off', 'open Ollama to translate and score (optional)'); setTimeout(detectOllama, 5 * 60000); }
}
function ai(item) { if (OLLAMA && aiQ.length < 40 && !aiQ.some((x) => x.id === item.id)) aiQ.push(item); }
async function aiLoop() {
  for (;;) {
    const it = aiQ.shift();
    if (!it || !OLLAMA) { await sleep(1200); continue; }
    try {
      const prompt = `You are a bank's macro strategist. Headline: "${it.title}"\nReply ONLY with JSON: {"es":"headline in English, max 140 characters","impacto":"affected assets and likely direction, max 90 characters","score":1-5 (5 = moves global markets today)}`;
      const r = await getJSON('http://127.0.0.1:11434/api/generate', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ model: OLLAMA, prompt, stream: false, format: 'json', options: { temperature: 0.1 } }), timeout: 60000 });
      const j = JSON.parse(r.response);
      out({ t: 'ai', id: it.id, es: String(j.es || '').slice(0, 180), impacto: String(j.impacto || '').slice(0, 140), score: +j.score || null });
    } catch {}
  }
}


/* =====================================================================
   9. MANUAL MACRO: series de la Fed (FRED, sin clave) · termómetro
   ===================================================================== */
// Núcleo del manual macro: catálogo de series FRED y cálculo. Se usa igual en el motor (Node) y para la semilla.
// s: área · t: transformación · k: escala · r: dirección de riesgo (+1 más alto = más riesgo, -1 más bajo = más riesgo, 0 neutro)
const MACRO_SERIES = [
  ['T10Y3M', '10y − 3m curve', 'regimen', 'lvl', 1, 'pp', -1],
  ['T10Y2Y', '10y − 2y curve', 'regimen', 'lvl', 1, 'pp', -1],
  ['SAHMREALTIME', 'Sahm rule', 'regimen', 'lvl', 1, 'pp', 1],
  ['RECPROUSM156N', 'Chauvet-Piger recession prob.', 'regimen', 'lvl', 1, '%', 1],
  ['GDPNOW', 'GDPNow (Atlanta Fed)', 'regimen', 'lvl', 1, '% annualised', -1],
  ['CFNAIMA3', 'Chicago Fed activity (CFNAI-MA3)', 'regimen', 'lvl', 1, 'index', -1],
  ['WEI', 'Weekly Economic Index', 'regimen', 'lvl', 1, '% YoY', -1],
  ['CPIAUCSL', 'Headline CPI', 'inflacion', 'yoy', 1, '% YoY', 1],
  ['CPILFESL', 'Core CPI', 'inflacion', 'yoy', 1, '% YoY', 1],
  ['PCEPILFE', 'Core PCE', 'inflacion', 'yoy', 1, '% YoY', 1],
  ['CORESTICKM159SFRBATL', 'Sticky CPI (Atlanta Fed)', 'inflacion', 'lvl', 1, '% YoY', 1],
  ['T5YIE', '5-year breakeven', 'inflacion', 'lvl', 1, '%', 1],
  ['T5YIFR', '5y5y forward breakeven', 'inflacion', 'lvl', 1, '%', 1],
  ['EXPINF1YR', '1-year expectation (Cleveland Fed)', 'inflacion', 'lvl', 1, '%', 1],
  ['MICH', '1-year expectation (Michigan)', 'inflacion', 'lvl', 1, '%', 1],
  ['DFF', 'Effective fed funds rate', 'fed', 'lvl', 1, '%', 0],
  ['DFEDTARU', 'Fed target (upper bound)', 'fed', 'lvl', 1, '%', 0],
  ['DGS2', '2-year Treasury', 'fed', 'lvl', 1, '%', 0],
  ['DGS10', '10-year Treasury', 'fed', 'lvl', 1, '%', 0],
  ['DFII10', '10-year real yield (TIPS)', 'fed', 'lvl', 1, '%', 1],
  ['THREEFYTP10', '10y term premium (Kim-Wright)', 'fed', 'lvl', 1, 'pp', 1],
  ['NROU', 'Natural unemployment rate (CBO)', 'fed', 'lvl', 1, '%', 0],
  ['WALCL', 'Fed balance sheet', 'liquidez', 'lvl', 1e-6, '$tn', -1],
  ['WRESBAL', 'Bank reserves', 'liquidez', 'lvl', 1e-6, '$tn', -1],
  ['RRPONTSYD', 'Reverse repo (ON RRP)', 'liquidez', 'lvl', 1, '$bn', 0],
  ['WTREGEN', 'Treasury General Account (TGA)', 'liquidez', 'lvl', 1e-3, '$bn', 1],
  ['TREAST', 'Treasuries held by the Fed', 'tesoro', 'lvl', 1e-6, '$tn', 0],
  ['WSHOMCB', 'MBS held by the Fed', 'tesoro', 'lvl', 1e-6, '$tn', 0],
  ['STLFSI4', 'St. Louis financial stress', 'estres', 'lvl', 1, 'index', 1],
  ['NFCI', 'Chicago financial conditions (NFCI)', 'estres', 'lvl', 1, 'index', 1],
  ['KCFSI', 'Kansas City financial stress', 'estres', 'lvl', 1, 'index', 1],
  ['BAMLH0A0HYM2', 'High yield spread', 'estres', 'lvl', 1, 'pp', 1],
  ['BAMLC0A0CM', 'Investment-grade spread', 'estres', 'lvl', 1, 'pp', 1],
  ['VIXCLS', 'VIX', 'estres', 'lvl', 1, 'points', 1],
  ['UNRATE', 'Unemployment rate', 'empleo', 'lvl', 1, '%', 1],
  ['PAYEMS', 'Nonfarm payrolls (change)', 'empleo', 'diff', 1, 'thousands', -1],
  ['ICSA', 'Initial jobless claims', 'empleo', 'lvl', 1e-3, 'thousands', 1],
  ['CCSA', 'Continuing claims', 'empleo', 'lvl', 1e-3, 'thousands', 1],
  ['JTSJOL', 'Job openings (JOLTS)', 'empleo', 'lvl', 1e-3, 'millions', -1],
  ['INDPRO', 'Industrial production', 'empleo', 'yoy', 1, '% YoY', -1],
  ['RSAFS', 'Retail sales', 'empleo', 'yoy', 1, '% YoY', -1],
  ['UMCSENT', 'Consumer sentiment (Michigan)', 'empleo', 'lvl', 1, 'index', -1],
  ['MTSDS133FMS', '12m federal deficit', 'fiscal', 'sum12', 1e-3, '$bn', -1],
  ['FYFSGDA188S', 'Federal balance / GDP (fiscal year)', 'fiscal', 'lvl', 1, '% GDP', -1],
  ['GFDEBTN', 'Total federal debt', 'fiscal', 'lvl', 1e-6, '$tn', 1],
  ['GFDEGDQ188S', 'Federal debt / GDP', 'fiscal', 'lvl', 1, '% GDP', 1],
  ['A091RC1Q027SBEA', 'Federal interest paid', 'fiscal', 'lvl', 1, '$bn ann.', 1],
  ['W006RC1Q027SBEA', 'Federal tax receipts', 'fiscal', 'lvl', 1, '$bn ann.', 0],
];

function parseFred(text) {
  const out = [];
  for (const line of String(text).trim().split('\n').slice(1)) {
    const [d, v] = line.split(',');
    const x = parseFloat(v);
    if (d && isFinite(x)) out.push([d, x]);
  }
  return out;
}

const r4m = (x) => (x == null || !isFinite(x) ? null : Math.abs(x) >= 1000 ? Math.round(x) : Math.abs(x) >= 100 ? Math.round(x * 10) / 10 : Math.abs(x) >= 10 ? Math.round(x * 100) / 100 : Math.round(x * 1000) / 1000);

function transform(obs, t) {
  if (t === 'lvl') return obs;
  const out = [];
  if (t === 'diff') { for (let i = 1; i < obs.length; i++) out.push([obs[i][0], obs[i][1] - obs[i - 1][1]]); return out; }
  if (t === 'yoy') {
    const map = new Map(obs.map(([d, v]) => [d, v]));
    for (const [d, v] of obs) { const p = map.get(String(+d.slice(0, 4) - 1) + d.slice(4)); if (p) out.push([d, (v / p - 1) * 100]); }
    return out;
  }
  if (t === 'sum12') { for (let i = 11; i < obs.length; i++) { let s = 0; for (let j = i - 11; j <= i; j++) s += obs[j][1]; out.push([obs[i][0], s]); } return out; }
  return obs;
}

function deciles(arr) { const a = arr.slice().sort((x, y) => x - y); if (!a.length) return null; return [0, .1, .2, .3, .4, .5, .6, .7, .8, .9, 1].map((p) => r4m(a[Math.min(a.length - 1, Math.round(p * (a.length - 1)))])); }
function monthly(obs) { // último dato de cada mes
  const m = new Map();
  for (const [d, v] of obs) m.set(d.slice(0, 7), v);
  return [...m.entries()];
}

function valueAt(obs, date) { let v = null; for (const [d, x] of obs) { if (d <= date) v = x; else break; } return v; }
function back(obs, days) {
  if (!obs.length) return null;
  const t = new Date(obs[obs.length - 1][0]); t.setDate(t.getDate() - days);
  return valueAt(obs, t.toISOString().slice(0, 10));
}

function seriesStats(id, raw, def, opts = {}) {
  const [, n, s, t, k, u, r] = def;
  const today = new Date().toISOString().slice(0, 10);
  let obs = transform(raw, t).map(([d, v]) => [d, v * k]);
  if (id === 'NROU') obs = obs.filter(([d]) => d <= today);
  if (!obs.length) return null;
  const last = obs[obs.length - 1];
  const vals = obs.filter(([d]) => d >= '2000-01-01').map((x) => x[1]).sort((a, b) => a - b);
  let below = 0; for (const v of vals) if (v < last[1]) below++;
  const pct = vals.length ? (below / vals.length) * 100 : null;
  const mon = monthly(obs);
  const nM = opts.months ?? 120;
  const mm = mon.slice(-nM);
  const rec = obs.slice(-(opts.recent ?? 0));
  const ch = (days) => { const b = back(obs, days); return b == null ? null : r4m(last[1] - b); };
  return {
    id, n, s, u, r, t, d: last[0], v: r4m(last[1]),
    c1m: ch(31), c3m: ch(92), c1a: ch(365), pct: pct == null ? null : Math.round(pct),
    m0: mm.length ? mm[0][0] : null, m: mm.map((x) => r4m(x[1])), q: deciles(mon.filter(([k]) => k >= '2000-01').map((x) => x[1])),
    rc: (opts.recent ?? 0) ? rec.map(([d, v]) => [d, r4m(v)]) : undefined,
  };
}

// Probabilidad de recesión a 12 meses del modelo de la Fed de Nueva York (Estrella y Mishkin; spread 10a-3m mensual medio)
const normCdf = (x) => { const t = 1 / (1 + 0.2316419 * Math.abs(x)); const d = 0.3989423 * Math.exp(-x * x / 2); const p = d * t * (0.3193815 + t * (-0.3565638 + t * (1.781478 + t * (-1.821256 + t * 1.330274)))); return x > 0 ? 1 - p : p; };

function derived(rawById, opts = {}) {
  const out = {};
  const sp = rawById.T10Y3M;
  if (sp && sp.length) {
    const avg = new Map();
    for (const [d, v] of sp) { const k = d.slice(0, 7); const a = avg.get(k) || [0, 0]; a[0] += v; a[1]++; avg.set(k, a); }
    const ser = [...avg.entries()].map(([k, [s, n]]) => [k, 100 * normCdf(-0.5333 - 0.6330 * (s / n))]);
    const mm = ser.slice(-(opts.months ?? 120));
    const vals = ser.filter(([k]) => k >= '2000-01').map((x) => x[1]).sort((a, b) => a - b);
    const last = ser[ser.length - 1];
    out.RECNYF = { id: 'RECNYF', n: '12-month recession prob. (NY Fed model)', s: 'regimen', u: '%', r: 1, d: last[0], v: r4m(last[1]), c1m: r4m(last[1] - (ser[ser.length - 2]?.[1] ?? last[1])), c3m: r4m(last[1] - (ser[ser.length - 4]?.[1] ?? last[1])), c1a: r4m(last[1] - (ser[ser.length - 13]?.[1] ?? last[1])), pct: Math.round((vals.filter((v) => v < last[1]).length / vals.length) * 100), m0: mm[0][0], m: mm.map((x) => r4m(x[1])), q: deciles(ser.filter(([k]) => k >= '2000-01').map((x) => x[1])) };
  }
  const W = rawById.WALCL, T = rawById.WTREGEN, R = rawById.RRPONTSYD;
  if (W && T && R && W.length) {
    const ser = W.map(([d, w]) => { const tg = valueAt(T, d), rr = valueAt(R, d); return tg == null || rr == null ? null : [d, w / 1e6 - tg / 1e6 - rr / 1e3]; }).filter(Boolean);
    const mon = monthly(ser), mm = mon.slice(-(opts.months ?? 120)), last = ser[ser.length - 1];
    const vals = ser.filter(([d]) => d >= '2003-01-01').map((x) => x[1]).sort((a, b) => a - b);
    const ch = (days) => { const b = back(ser, days); return b == null ? null : r4m(last[1] - b); };
    out.NETLIQ = { id: 'NETLIQ', n: 'Net liquidity (balance sheet − TGA − reverse repo)', s: 'liquidez', u: '$tn', r: -1, d: last[0], v: r4m(last[1]), c1m: ch(31), c3m: ch(92), c1a: ch(365), pct: Math.round((vals.filter((v) => v < last[1]).length / vals.length) * 100), m0: mm[0][0], m: mm.map((x) => r4m(x[1])), q: deciles(monthly(ser).map((x) => x[1])) };
  }
  const I = rawById.A091RC1Q027SBEA, Rc = rawById.W006RC1Q027SBEA;
  if (I && Rc && I.length) {
    const ser = I.map(([d, v]) => { const x = valueAt(Rc, d); return x ? [d, (v / x) * 100] : null; }).filter(Boolean);
    const last = ser[ser.length - 1], vals = ser.filter(([d]) => d >= '2000-01-01').map((x) => x[1]).sort((a, b) => a - b), mm = ser.slice(-40);
    out.INTREC = { id: 'INTREC', n: 'Federal interest / receipts', s: 'fiscal', u: '%', r: 1, d: last[0], v: r4m(last[1]), c1m: null, c3m: r4m(last[1] - (ser[ser.length - 2]?.[1] ?? last[1])), c1a: r4m(last[1] - (ser[ser.length - 5]?.[1] ?? last[1])), pct: Math.round((vals.filter((v) => v < last[1]).length / vals.length) * 100), m0: mm[0][0], m: mm.map((x) => r4m(x[1])), q: deciles(ser.filter(([d]) => d >= '2000-01-01').map((x) => x[1])), qt: 1 };
  }
  const U = rawById.USREC;
  if (U) { const rec = []; let st = null; for (const [d, v] of U) { if (d < '2000-01-01') continue; if (v && !st) st = d.slice(0, 7); if (!v && st) { rec.push([st, d.slice(0, 7)]); st = null; } } if (st) rec.push([st, 'abierta']); out.__rec = rec; }
  return out;
}

async function buildMacro(fetchText, opts = {}) {
  const raw = {}, series = {}, errors = [];
  const ids = [...MACRO_SERIES.map((x) => x[0]), 'USREC', 'DFEDTARL'];
  let i = 0;
  const worker = async () => {
    while (i < ids.length) {
      const id = ids[i++];
      try { raw[id] = parseFred(await fetchText(id)); if (!raw[id].length) throw new Error('empty'); }
      catch (e) { errors.push(id + ': ' + (e.message || e)); }
    }
  };
  await Promise.all([worker(), worker(), worker(), worker()]);
  for (const def of MACRO_SERIES) { const id = def[0]; if (raw[id]?.length) { const st = seriesStats(id, raw[id], def, opts); if (st) series[id] = st; } }
  const dv = derived(raw, opts); const rec = dv.__rec; delete dv.__rec;
  Object.assign(series, dv);
  if (raw.DFEDTARL?.length) series.DFEDTARL = { id: 'DFEDTARL', d: raw.DFEDTARL.at(-1)[0], v: raw.DFEDTARL.at(-1)[1] };
  return { at: Date.now(), series, errors, rec: rec || [['2001-04', '2001-12'], ['2008-01', '2009-07'], ['2020-03', '2020-05']] };
}





/* ---------- Gráficos de cualquier mercado de Hyperliquid (bajo demanda) ---------- */
const IVMS = { '1m': 6e4, '5m': 3e5, '15m': 9e5, '1h': 3.6e6, '4h': 1.44e7, '1d': 8.64e7, '1w': 6.048e8 };
async function hlUniverse() {
  const list = [];
  try {
    const [meta, ctx] = await hl({ type: 'metaAndAssetCtxs' });
    meta.universe.forEach((u, i) => { if (!u.isDelisted) list.push({ c: u.name, d: '', px: +ctx[i]?.markPx, v: Math.round(+ctx[i]?.dayNtlVlm || 0), p: +ctx[i]?.prevDayPx, f: +ctx[i]?.funding, oi: Math.round(+ctx[i]?.openInterest * +ctx[i]?.markPx || 0) }); });
  } catch (e) { status('Hyperliquid catálogo', 'error', e.message); }
  let dexes = [];
  try { dexes = (await hl({ type: 'perpDexs' })).filter(Boolean).map((d) => d.name); } catch {}
  for (const dex of dexes) {
    try {
      const [meta, ctx] = await hl({ type: 'metaAndAssetCtxs', dex });
      meta.universe.forEach((u, i) => { const v = Math.round(+ctx[i]?.dayNtlVlm || 0); if (!u.isDelisted) list.push({ c: u.name, d: dex, px: +ctx[i]?.markPx, v, p: +ctx[i]?.prevDayPx }); });
    } catch {}
    await sleep(150);
  }
  list.sort((a, b) => b.v - a.v);
  out({ t: 'hluniv', list });
  status('Hyperliquid catálogo', 'ok', `${list.length} markets (${dexes.length + 1} deployments)`);
}

/* ---------- vela en directo para el gráfico (WebSocket candle de Hyperliquid) ---------- */
const LIVEK = { ws: null, sub: null, last: 0, pend: null, ping: null };
function hlLive(coin, interval) {
  if (typeof WebSocket === 'undefined') return;
  const want = coin && interval ? { type: 'candle', coin, interval } : null;
  const send = (o) => { try { LIVEK.ws?.readyState === 1 && LIVEK.ws.send(JSON.stringify(o)); } catch {} };
  if (LIVEK.sub) send({ method: 'unsubscribe', subscription: LIVEK.sub });
  LIVEK.sub = want;
  if (!want) return;
  if (LIVEK.ws && LIVEK.ws.readyState <= 1) { if (LIVEK.ws.readyState === 1) send({ method: 'subscribe', subscription: want }); return; }
  const ws = new WebSocket('wss://api.hyperliquid.xyz/ws'); LIVEK.ws = ws;
  ws.onopen = () => { if (LIVEK.sub) send({ method: 'subscribe', subscription: LIVEK.sub }); clearInterval(LIVEK.ping); LIVEK.ping = setInterval(() => send({ method: 'ping' }), 30000); };
  ws.onmessage = (m) => {
    let d; try { d = JSON.parse(m.data); } catch { return; }
    if (d.channel !== 'candle' || !d.data) return;
    const k = d.data; if (!LIVEK.sub || k.s !== LIVEK.sub.coin || k.i !== LIVEK.sub.interval) return;
    LIVEK.pend = { t: 'hlk', coin: k.s, interval: k.i, k: [k.t, +k.o, +k.h, +k.l, +k.c, Math.round(+k.v * +k.c)], n: k.n };
    const now = Date.now();
    if (now - LIVEK.last > 200) { LIVEK.last = now; out(LIVEK.pend); LIVEK.pend = null; }
    else if (!LIVEK.tm) LIVEK.tm = setTimeout(() => { LIVEK.tm = null; if (LIVEK.pend) { LIVEK.last = Date.now(); out(LIVEK.pend); LIVEK.pend = null; } }, 220);
  };
  ws.onclose = () => { clearInterval(LIVEK.ping); LIVEK.ws = null; if (LIVEK.sub) setTimeout(() => LIVEK.sub && hlLive(LIVEK.sub.coin, LIVEK.sub.interval), 2000); };
  ws.onerror = () => {};
}
async function hlCandles(c) {
  const iv = IVMS[c.interval] ? c.interval : '1d';
  const n = Math.min(5000, Math.max(50, +c.n || 500));
  const end = Date.now(), start = end - n * IVMS[iv];
  const r = await hl({ type: 'candleSnapshot', req: { coin: c.coin, interval: iv, startTime: start, endTime: end } });
  out({ t: 'hlc', rid: c.rid, coin: c.coin, interval: iv, c: (r || []).map((k) => [k.t, +k.o, +k.h, +k.l, +k.c, Math.round(+k.v * +k.c)]) });
}
/* ---------- MACRO v2: catálogo de ~140 series con transformaciones, supercore y bajo demanda ---------- */
// Catálogo MACRO v2 (verificado en FRED el 16-dic-2026). Campos: id, n nombre, a pantalla, p padre, lv nivel, t transformación titular, k escala, u unidad, r riesgo, w peso IPC aprox. (BLS, importancia relativa dic-2024), f frecuencia, h titular de la pantalla
// t: yoy (índice de precios/volumen → % a/a) · mom_diff (variación mensual de un nivel) · sum12 · lvl
const C = (id, n, a, o = {}) => ({ id, n, a, t: 'lvl', k: 1, u: '', r: 0, f: 'M', lv: 0, ...o });
const MACRO_CAT = [
  // ---------- INFL · IPC desglosado
  C('CPIAUCSL', 'Headline CPI', 'infl', { t: 'yoy', u: '% YoY', r: 1, w: 100, h: 1, g: 'cpi' }),
  C('CPIUFDSL', 'Food', 'infl', { t: 'yoy', u: '% YoY', r: 1, w: 13.6, p: 'CPIAUCSL', lv: 1, g: 'cpi', c: 'food' }),
  C('CUSR0000SAF11', 'Food at home', 'infl', { t: 'yoy', u: '% YoY', r: 1, w: 8.0, p: 'CPIUFDSL', lv: 2, g: 'cpi' }),
  C('CUSR0000SEFV', 'Food away from home', 'infl', { t: 'yoy', u: '% YoY', r: 1, w: 5.6, p: 'CPIUFDSL', lv: 2, g: 'cpi' }),
  C('CPIENGSL', 'Energy', 'infl', { t: 'yoy', u: '% YoY', r: 1, w: 6.4, p: 'CPIAUCSL', lv: 1, g: 'cpi', c: 'energy' }),
  C('CUSR0000SETB01', 'Gasoline', 'infl', { t: 'yoy', u: '% YoY', r: 1, w: 3.0, p: 'CPIENGSL', lv: 2, g: 'cpi' }),
  C('CUSR0000SEHF01', 'Electricity', 'infl', { t: 'yoy', u: '% YoY', r: 1, w: 2.5, p: 'CPIENGSL', lv: 2, g: 'cpi' }),
  C('CUSR0000SEHF02', 'Utility gas', 'infl', { t: 'yoy', u: '% YoY', r: 1, w: 0.7, p: 'CPIENGSL', lv: 2, g: 'cpi' }),
  C('CPILFESL', 'Core CPI', 'infl', { t: 'yoy', u: '% YoY', r: 1, w: 80.0, p: 'CPIAUCSL', lv: 1, h: 1, g: 'cpi' }),
  C('CUSR0000SACL1E', 'Core goods', 'infl', { t: 'yoy', u: '% YoY', r: 1, w: 19.0, p: 'CPILFESL', lv: 2, g: 'cpi', c: 'cgoods' }),
  C('CUSR0000SETA01', 'New vehicles', 'infl', { t: 'yoy', u: '% YoY', r: 1, w: 4.3, p: 'CUSR0000SACL1E', lv: 3, g: 'cpi' }),
  C('CUSR0000SETA02', 'Used cars', 'infl', { t: 'yoy', u: '% YoY', r: 1, w: 1.9, p: 'CUSR0000SACL1E', lv: 3, g: 'cpi' }),
  C('CPIAPPSL', 'Apparel', 'infl', { t: 'yoy', u: '% YoY', r: 1, w: 2.5, p: 'CUSR0000SACL1E', lv: 3, g: 'cpi' }),
  C('CUSR0000SAH3', 'Household furnishings', 'infl', { t: 'yoy', u: '% YoY', r: 1, w: 3.5, p: 'CUSR0000SACL1E', lv: 3, g: 'cpi' }),
  C('CUSR0000SAM1', 'Medical care commodities', 'infl', { t: 'yoy', u: '% YoY', r: 1, w: 1.5, p: 'CUSR0000SACL1E', lv: 3, g: 'cpi' }),
  C('CUSR0000SASLE', 'Core services', 'infl', { t: 'yoy', u: '% YoY', r: 1, w: 61.0, p: 'CPILFESL', lv: 2, g: 'cpi' }),
  C('CUSR0000SAH1', 'Shelter', 'infl', { t: 'yoy', u: '% YoY', r: 1, w: 35.4, p: 'CUSR0000SASLE', lv: 3, g: 'cpi', c: 'shelter' }),
  C('CUSR0000SEHA', 'Rent', 'infl', { t: 'yoy', u: '% YoY', r: 1, w: 7.5, p: 'CUSR0000SAH1', lv: 4, g: 'cpi' }),
  C('CUSR0000SEHC', 'Owners\' equivalent rent (OER)', 'infl', { t: 'yoy', u: '% YoY', r: 1, w: 26.2, p: 'CUSR0000SAH1', lv: 4, g: 'cpi' }),
  C('CUSR0000SEHB', 'Hotels', 'infl', { t: 'yoy', u: '% YoY', r: 1, w: 1.4, p: 'CUSR0000SAH1', lv: 4, g: 'cpi' }),
  C('SUPERCORE', 'Supercore (services ex housing)', 'infl', { t: 'yoy', u: '% YoY', r: 1, w: 25.6, p: 'CUSR0000SASLE', lv: 3, g: 'cpi', c: 'supercore', h: 1, der: 1 }),
  C('CUSR0000SAS4', 'Transportation services', 'infl', { t: 'yoy', u: '% YoY', r: 1, w: 6.3, p: 'SUPERCORE', lv: 4, g: 'cpi' }),
  C('CUSR0000SETD', 'Vehicle maintenance', 'infl', { t: 'yoy', u: '% YoY', r: 1, w: 1.4, p: 'SUPERCORE', lv: 4, g: 'cpi' }),
  C('CUSR0000SETG01', 'Airline fares', 'infl', { t: 'yoy', u: '% YoY', r: 1, w: 0.9, p: 'SUPERCORE', lv: 4, g: 'cpi' }),
  C('CUSR0000SAM2', 'Medical services', 'infl', { t: 'yoy', u: '% YoY', r: 1, w: 6.8, p: 'SUPERCORE', lv: 4, g: 'cpi' }),
  // PCE
  C('PCEPI', 'Headline PCE', 'infl', { t: 'yoy', u: '% YoY', r: 1, g: 'pce' }),
  C('PCEPILFE', 'Core PCE', 'infl', { t: 'yoy', u: '% YoY', r: 1, g: 'pce', h: 1 }),
  C('IA001260M', 'PCE services ex energy & housing', 'infl', { t: 'yoy', u: '% YoY', r: 1, g: 'pce' }),
  C('DGDSRG3M086SBEA', 'PCE goods', 'infl', { t: 'yoy', u: '% YoY', r: 1, g: 'pce' }),
  C('DSERRG3M086SBEA', 'PCE services', 'infl', { t: 'yoy', u: '% YoY', r: 1, g: 'pce' }),
  C('DFXARG3M086SBEA', 'PCE food', 'infl', { t: 'yoy', u: '% YoY', r: 1, g: 'pce' }),
  C('DNRGRG3M086SBEA', 'PCE energy', 'infl', { t: 'yoy', u: '% YoY', r: 1, g: 'pce' }),
  // medidas alternativas (ya vienen como tasa)
  C('MEDCPIM158SFRBCLE', 'Median CPI (Cleveland Fed, monthly annualised)', 'infl', { u: '% ann.', r: 1, g: 'alt', h: 1 }),
  C('TRMMEANCPIM158SFRBCLE', '16% trimmed-mean CPI (Cleveland Fed, monthly annualised)', 'infl', { u: '% ann.', r: 1, g: 'alt' }),
  C('CORESTICKM159SFRBATL', 'Sticky core CPI (Atlanta Fed)', 'infl', { u: '% YoY', r: 1, g: 'alt' }),
  C('STICKCPIM159SFRBATL', 'Sticky CPI (Atlanta Fed)', 'infl', { u: '% YoY', r: 1, g: 'alt' }),
  C('FLEXCPIM159SFRBATL', 'Flexible CPI (Atlanta Fed)', 'infl', { u: '% YoY', r: 1, g: 'alt' }),
  C('COREFLEXCPIM159SFRBATL', 'Flexible core CPI (Atlanta Fed)', 'infl', { u: '% YoY', r: 1, g: 'alt' }),
  C('PCETRIM12M159SFRBDAL', 'Trimmed-mean PCE 12m (Dallas Fed)', 'infl', { u: '% YoY', r: 1, g: 'alt' }),
  C('PCETRIM1M158SFRBDAL', 'Trimmed-mean PCE 1m annualised (Dallas Fed)', 'infl', { u: '% ann.', r: 1, g: 'alt' }),
  // expectativas
  C('EXPINF1YR', '1-year expectation (Cleveland Fed)', 'infl', { u: '%', r: 1, g: 'exp' }),
  C('EXPINF2YR', '2-year expectation (Cleveland Fed)', 'infl', { u: '%', r: 1, g: 'exp' }),
  C('EXPINF3YR', '3-year expectation (Cleveland Fed)', 'infl', { u: '%', r: 1, g: 'exp' }),
  C('EXPINF5YR', '5-year expectation (Cleveland Fed)', 'infl', { u: '%', r: 1, g: 'exp' }),
  C('EXPINF7YR', '7-year expectation (Cleveland Fed)', 'infl', { u: '%', r: 1, g: 'exp' }),
  C('EXPINF10YR', '10-year expectation (Cleveland Fed)', 'infl', { u: '%', r: 1, g: 'exp' }),
  C('EXPINF20YR', '20-year expectation (Cleveland Fed)', 'infl', { u: '%', r: 1, g: 'exp' }),
  C('EXPINF30YR', '30-year expectation (Cleveland Fed)', 'infl', { u: '%', r: 1, g: 'exp' }),
  C('MICH', '1-year expectation (Michigan)', 'infl', { u: '%', r: 1, g: 'exp' }),
  C('T5YIE', '5-year breakeven', 'infl', { u: '%', r: 1, f: 'D', g: 'exp' }),
  C('T5YIFR', '5y5y forward breakeven', 'infl', { u: '%', r: 1, f: 'D', g: 'exp', h: 1 }),
  C('T10YIE', '10-year breakeven', 'infl', { u: '%', r: 1, f: 'D', g: 'exp' }),
  // costes: productor, importación, salarios
  C('PPIFIS', 'PPI final demand', 'infl', { t: 'yoy', u: '% YoY', r: 1, g: 'cost' }),
  C('PPICOR', 'Core PPI', 'infl', { t: 'yoy', u: '% YoY', r: 1, g: 'cost' }),
  C('IR', 'Import prices', 'infl', { t: 'yoy', u: '% YoY', r: 1, g: 'cost' }),
  C('CES0500000003', 'Average hourly earnings', 'infl', { t: 'yoy', u: '% YoY', r: 1, g: 'cost' }),
  C('FRBATLWGT3MMAUMHWGO', 'Atlanta Fed wage tracker (median, 3m)', 'infl', { u: '% YoY', r: 1, g: 'cost' }),
  C('ECIALLCIV', 'Employment Cost Index (ECI)', 'infl', { t: 'yoy', u: '% YoY', r: 1, f: 'Q', g: 'cost' }),
  C('ULCNFB', 'Unit labour costs', 'infl', { t: 'yoy', u: '% YoY', r: 1, f: 'Q', g: 'cost' }),
  C('OPHNFB', 'Output per hour', 'infl', { t: 'yoy', u: '% YoY', r: -1, f: 'Q', g: 'cost' }),
  // ---------- LABR
  C('PAYEMS', 'Nonfarm payrolls', 'labr', { t: 'mom_diff', u: 'thousands', r: -1, h: 1 }),
  C('USPRIV', 'Private payrolls', 'labr', { t: 'mom_diff', u: 'thousands', r: -1, p: 'PAYEMS', lv: 1 }),
  C('MANEMP', 'Manufacturing', 'labr', { t: 'mom_diff', u: 'thousands', r: -1, p: 'USPRIV', lv: 2 }),
  C('USCONS', 'Construction', 'labr', { t: 'mom_diff', u: 'thousands', r: -1, p: 'USPRIV', lv: 2 }),
  C('CES6562000001', 'Health care', 'labr', { t: 'mom_diff', u: 'thousands', r: -1, p: 'USPRIV', lv: 2 }),
  C('USLAH', 'Leisure and hospitality', 'labr', { t: 'mom_diff', u: 'thousands', r: -1, p: 'USPRIV', lv: 2 }),
  C('USGOVT', 'Government', 'labr', { t: 'mom_diff', u: 'thousands', r: 0, p: 'PAYEMS', lv: 1 }),
  C('UNRATE', 'Unemployment rate (U-3)', 'labr', { u: '%', r: 1, h: 1 }),
  C('U6RATE', 'Broad unemployment (U-6)', 'labr', { u: '%', r: 1 }),
  C('SAHMREALTIME', 'Sahm rule', 'labr', { u: 'pp', r: 1, h: 1 }),
  C('CIVPART', 'Participation rate', 'labr', { u: '%', r: -1 }),
  C('LNS12300060', 'Employment/population 25-54', 'labr', { u: '%', r: -1, h: 1 }),
  C('UNEMPLOY', 'Unemployed', 'labr', { k: 1e-3, u: 'millions', r: 1 }),
  C('JTSJOL', 'Job openings (JOLTS)', 'labr', { k: 1e-3, u: 'millions', r: -1 }),
  C('JTSHIL', 'Hires (JOLTS)', 'labr', { k: 1e-3, u: 'millions', r: -1 }),
  C('JTSQUR', 'Quits rate', 'labr', { u: '%', r: -1 }),
  C('JTSLDL', 'Layoffs (JOLTS)', 'labr', { k: 1e-3, u: 'millions', r: 1 }),
  C('ICSA', 'Initial jobless claims', 'labr', { k: 1e-3, u: 'thousands', r: 1, f: 'W', h: 1 }),
  C('CCSA', 'Continuing claims', 'labr', { k: 1e-3, u: 'thousands', r: 1, f: 'W' }),
  C('AWHAETP', 'Average weekly hours', 'labr', { u: 'hours', r: -1 }),
  // ---------- GROW
  C('GDPNOW', 'GDPNow (Atlanta Fed)', 'grow', { u: '% annualised', r: -1, f: 'Q', h: 1 }),
  C('A191RL1Q225SBEA', 'Real GDP (QoQ annualised)', 'grow', { u: '% annualised', r: -1, f: 'Q', h: 1 }),
  C('GDPC1', 'Real GDP', 'grow', { t: 'yoy', u: '% YoY', r: -1, f: 'Q' }),
  C('CFNAIMA3', 'Chicago Fed activity (CFNAI-MA3)', 'grow', { u: 'index', r: -1, h: 1 }),
  C('WEI', 'Weekly Economic Index (NY Fed)', 'grow', { u: '% YoY', r: -1, f: 'W' }),
  C('INDPRO', 'Industrial production', 'grow', { t: 'yoy', u: '% YoY', r: -1 }),
  C('IPMAN', 'Manufacturing output', 'grow', { t: 'yoy', u: '% YoY', r: -1, p: 'INDPRO', lv: 1 }),
  C('TCU', 'Capacity utilisation', 'grow', { u: '%', r: -1 }),
  C('RSAFS', 'Retail sales', 'grow', { t: 'yoy', u: '% YoY', r: -1, h: 1 }),
  C('RSXFS', 'Retail sales ex autos', 'grow', { t: 'yoy', u: '% YoY', r: -1, p: 'RSAFS', lv: 1 }),
  C('RSFSXMV', 'Retail sales ex motor vehicles & parts', 'grow', { t: 'yoy', u: '% YoY', r: -1, p: 'RSAFS', lv: 1 }),
  C('PCEC96', 'Real consumption', 'grow', { t: 'yoy', u: '% YoY', r: -1 }),
  C('DSPIC96', 'Real disposable income', 'grow', { t: 'yoy', u: '% YoY', r: -1 }),
  C('W875RX1', 'Real income ex transfers', 'grow', { t: 'yoy', u: '% YoY', r: -1 }),
  C('PSAVERT', 'Saving rate', 'grow', { u: '%', r: 0 }),
  C('DGORDER', 'Durable goods orders', 'grow', { t: 'yoy', u: '% YoY', r: -1 }),
  C('NEWORDER', 'Core capital goods (ex defence & aircraft)', 'grow', { t: 'yoy', u: '% YoY', r: -1, p: 'DGORDER', lv: 1 }),
  C('GACDISA066MSFRBNY', 'Empire State (NY Fed)', 'grow', { u: 'index', r: -1 }),
  C('GACDFSA066MSFRBPHI', 'Philly Fed manufacturing', 'grow', { u: 'index', r: -1 }),
  C('UMCSENT', 'Consumer sentiment (Michigan)', 'grow', { u: 'index', r: -1 }),
  C('TOTALSA', 'Vehicle sales', 'grow', { u: 'millions ann.', r: -1 }),
  C('BOPGSTB', 'Trade balance', 'grow', { k: 1e-3, u: '$bn', r: 0 }),
  C('RECPROUSM156N', 'Chauvet-Piger recession prob.', 'grow', { u: '%', r: 1 }),
  // ---------- HOUS
  C('HOUST', 'Housing starts', 'hous', { u: 'thousands ann.', r: -1, h: 1 }),
  C('PERMIT', 'Building permits', 'hous', { u: 'thousands ann.', r: -1, h: 1 }),
  C('HSN1F', 'New home sales', 'hous', { u: 'thousands ann.', r: -1 }),
  C('EXHOSLUSM495S', 'Existing home sales', 'hous', { k: 1e-6, u: 'millions ann.', r: -1 }),
  C('MSACSR', 'Months\' supply (new)', 'hous', { u: 'months', r: 1 }),
  C('CSUSHPISA', 'Case-Shiller home prices', 'hous', { t: 'yoy', u: '% YoY', r: 0, h: 1 }),
  C('MSPUS', 'Median sales price', 'hous', { t: 'yoy', u: '% YoY', r: 0, f: 'Q' }),
  C('MORTGAGE30US', '30-year fixed mortgage', 'hous', { u: '%', r: 1, f: 'W', h: 1 }),
  // ---------- FED
  C('DFF', 'Effective fed funds', 'fed', { u: '%', f: 'D', h: 1 }),
  C('DFEDTARU', 'Fed target (upper bound)', 'fed', { u: '%', f: 'D' }),
  C('DFEDTARL', 'Fed target (lower bound)', 'fed', { u: '%', f: 'D' }),
  C('IORB', 'Interest on reserves (IORB)', 'fed', { u: '%', f: 'D' }),
  C('SOFR', 'SOFR', 'fed', { u: '%', f: 'D' }),
  C('DTB3', '3-month bill', 'fed', { u: '%', f: 'D', g: 'curve', m_: 0.25 }),
  C('DGS1', '1-year Treasury', 'fed', { u: '%', f: 'D', g: 'curve', m_: 1 }),
  C('DGS2', '2-year Treasury', 'fed', { u: '%', f: 'D', g: 'curve', m_: 2, h: 1 }),
  C('DGS3', '3-year Treasury', 'fed', { u: '%', f: 'D', g: 'curve', m_: 3 }),
  C('DGS5', '5-year Treasury', 'fed', { u: '%', f: 'D', g: 'curve', m_: 5 }),
  C('DGS7', '7-year Treasury', 'fed', { u: '%', f: 'D', g: 'curve', m_: 7 }),
  C('DGS10', '10-year Treasury', 'fed', { u: '%', f: 'D', g: 'curve', m_: 10, h: 1 }),
  C('DGS20', '20-year Treasury', 'fed', { u: '%', f: 'D', g: 'curve', m_: 20 }),
  C('DGS30', '30-year Treasury', 'fed', { u: '%', f: 'D', g: 'curve', m_: 30 }),
  C('T10Y2Y', '10y − 2y curve', 'fed', { u: 'pp', r: -1, f: 'D' }),
  C('T10Y3M', '10y − 3m curve', 'fed', { u: 'pp', r: -1, f: 'D', h: 1 }),
  C('DFII5', '5-year real yield (TIPS)', 'fed', { u: '%', r: 1, f: 'D' }),
  C('DFII7', '7-year real yield (TIPS)', 'fed', { u: '%', r: 1, f: 'D' }),
  C('DFII10', '10-year real yield (TIPS)', 'fed', { u: '%', r: 1, f: 'D' }),
  C('DFII20', '20-year real yield (TIPS)', 'fed', { u: '%', r: 1, f: 'D' }),
  C('DFII30', '30-year real yield (TIPS)', 'fed', { u: '%', r: 1, f: 'D' }),
  C('THREEFYTP10', '10y term premium (Kim-Wright)', 'fed', { u: 'pp', r: 1, f: 'D' }),
  C('THREEFYTP2', '2y term premium (Kim-Wright)', 'fed', { u: 'pp', r: 1, f: 'D' }),
  C('GASREGW', 'Retail gasoline, regular ($/gal)', 'infl', { u: '$/gal', r: 1, f: 'W' }),
  C('ADPMNUSNERSA', 'ADP private payrolls', 'labr', { t: 'mom_diff', k: 1e-3, u: 'thousands', r: -1, p: 'PAYEMS', lv: 1 }),
  C('NROU', 'Natural unemployment rate (CBO)', 'fed', { u: '%', f: 'Q' }),
  // ---------- LIQ
  C('WALCL', 'Fed balance sheet', 'liq', { k: 1e-6, u: '$tn', r: -1, f: 'W', h: 1 }),
  C('TREAST', 'Treasuries held by the Fed', 'liq', { k: 1e-6, u: '$tn', f: 'W', p: 'WALCL', lv: 1 }),
  C('WSHOMCB', 'MBS held by the Fed', 'liq', { k: 1e-6, u: '$tn', f: 'W', p: 'WALCL', lv: 1 }),
  C('WRESBAL', 'Bank reserves', 'liq', { k: 1e-6, u: '$tn', r: -1, f: 'W' }),
  C('RRPONTSYD', 'Reverse repo (ON RRP)', 'liq', { u: '$bn', f: 'D' }),
  C('WTREGEN', 'Treasury General Account (TGA)', 'liq', { k: 1e-3, u: '$bn', r: 1, f: 'W' }),
  C('M2SL', 'M2 money supply', 'liq', { t: 'yoy', u: '% YoY', r: -1 }),
  C('BUSLOANS', 'Business loans (C&I)', 'liq', { t: 'yoy', u: '% YoY', r: -1 }),
  C('DRTSCILM', 'Credit tightening (SLOOS)', 'liq', { u: '% net', r: 1, f: 'Q' }),
  C('STLFSI4', 'St. Louis financial stress', 'liq', { u: 'index', r: 1, f: 'W', h: 1 }),
  C('NFCI', 'Chicago financial conditions (NFCI)', 'liq', { u: 'index', r: 1, f: 'W', h: 1 }),
  C('KCFSI', 'Kansas City financial stress', 'liq', { u: 'index', r: 1 }),
  C('BAMLH0A0HYM2', 'High yield spread', 'liq', { u: 'pp', r: 1, f: 'D', h: 1 }),
  C('BAMLC0A4CBBB', 'BBB spread', 'liq', { u: 'pp', r: 1, f: 'D' }),
  C('BAMLC0A0CM', 'Investment-grade spread', 'liq', { u: 'pp', r: 1, f: 'D' }),
  C('VIXCLS', 'VIX', 'liq', { u: 'points', r: 1, f: 'D' }),
  C('DTWEXBGS', 'Broad dollar (Fed)', 'liq', { u: 'index', r: 1, f: 'D' }),
  C('GDP', 'Nominal GDP', 'grow', { u: '$bn ann.', r: 0, f: 'Q' }),
  C('M2V', 'M2 velocity', 'liq', { u: 'ratio', r: 0, f: 'Q' }),
  C('IR3TIB01USM156N', '3-month interbank rate · United States', 'fx', { u: '%' }),
  C('IRLTLT01USM156N', '10-year government yield · United States', 'fx', { u: '%' }),
  C('IR3TIB01EZM156N', '3-month interbank rate · Euro area', 'fx', { u: '%' }),
  C('IRLTLT01DEM156N', '10-year government yield · Germany', 'fx', { u: '%' }),
  C('IR3TIB01JPM156N', '3-month interbank rate · Japan', 'fx', { u: '%' }),
  C('IRLTLT01JPM156N', '10-year government yield · Japan', 'fx', { u: '%' }),
  C('IR3TIB01GBM156N', '3-month interbank rate · United Kingdom', 'fx', { u: '%' }),
  C('IRLTLT01GBM156N', '10-year government yield · United Kingdom', 'fx', { u: '%' }),
  C('IR3TIB01AUM156N', '3-month interbank rate · Australia', 'fx', { u: '%' }),
  C('IRLTLT01AUM156N', '10-year government yield · Australia', 'fx', { u: '%' }),
  C('IR3TIB01CAM156N', '3-month interbank rate · Canada', 'fx', { u: '%' }),
  C('IRLTLT01CAM156N', '10-year government yield · Canada', 'fx', { u: '%' }),
  C('IR3TIB01CHM156N', '3-month interbank rate · Switzerland', 'fx', { u: '%' }),
  C('IRLTLT01CHM156N', '10-year government yield · Switzerland', 'fx', { u: '%' }),
  C('IR3TIB01NZM156N', '3-month interbank rate · New Zealand', 'fx', { u: '%' }),
  C('IRLTLT01NZM156N', '10-year government yield · New Zealand', 'fx', { u: '%' }),
  C('IR3TIB01MXM156N', '3-month interbank rate · Mexico', 'fx', { u: '%' }),
  C('IRLTLT01MXM156N', '10-year government yield · Mexico', 'fx', { u: '%' }),
  C('RBUSBIS', 'Real effective exchange rate (BIS) · United States', 'fx', { u: 'index' }),
  C('RBXMBIS', 'Real effective exchange rate (BIS) · Euro area', 'fx', { u: 'index' }),
  C('RBJPBIS', 'Real effective exchange rate (BIS) · Japan', 'fx', { u: 'index' }),
  C('RBGBBIS', 'Real effective exchange rate (BIS) · United Kingdom', 'fx', { u: 'index' }),
  C('RBAUBIS', 'Real effective exchange rate (BIS) · Australia', 'fx', { u: 'index' }),
  C('RBCABIS', 'Real effective exchange rate (BIS) · Canada', 'fx', { u: 'index' }),
  C('RBCHBIS', 'Real effective exchange rate (BIS) · Switzerland', 'fx', { u: 'index' }),
  C('RBNZBIS', 'Real effective exchange rate (BIS) · New Zealand', 'fx', { u: 'index' }),
  C('RBMXBIS', 'Real effective exchange rate (BIS) · Mexico', 'fx', { u: 'index' }),
  C('RBCNBIS', 'Real effective exchange rate (BIS) · China', 'fx', { u: 'index' }),
  C('DCOILWTICO', 'WTI crude', 'liq', { u: '$', f: 'D' }),
  // ---------- FISC
  C('MTSDS133FMS', '12m federal deficit', 'fisc', { t: 'sum12', k: 1e-3, u: '$bn', r: -1, h: 1 }),
  C('FYFSGDA188S', 'Federal balance / GDP (fiscal year)', 'fisc', { u: '% GDP', r: -1, f: 'A' }),
  C('GFDEBTN', 'Total federal debt', 'fisc', { k: 1e-6, u: '$tn', r: 1, f: 'Q' }),
  C('GFDEGDQ188S', 'Federal debt / GDP', 'fisc', { u: '% GDP', r: 1, f: 'Q', h: 1 }),
  C('A091RC1Q027SBEA', 'Federal interest paid', 'fisc', { u: '$bn ann.', r: 1, f: 'Q' }),
  C('W006RC1Q027SBEA', 'Federal tax receipts', 'fisc', { u: '$bn ann.', f: 'Q' }),
];

// Núcleo macro v2: estadísticas completas por serie (estilo Bloomberg ECST) a partir de un catálogo.
// Catálogo: {id, n, a (pantalla), s (subgrupo), u, f (D|W|M|Q|A), t (transformación de lectura), k (escala), r (dirección de riesgo), h (titular), w (peso aprox. en el índice padre), p (padre), lv (nivel jerárquico)}
// t: lvl | yoy (índice → % a/a) | mom_diff (cambio mensual de un nivel, p. ej. nóminas) | sum12 | ann (ya anualizado) | pct (ya en %)
const r42 = (x) => (x == null || !isFinite(x) ? null : Math.abs(x) >= 1000 ? Math.round(x) : Math.abs(x) >= 100 ? Math.round(x * 10) / 10 : Math.abs(x) >= 10 ? Math.round(x * 100) / 100 : Math.round(x * 1000) / 1000);
function parseFred2(text) { const out = []; for (const line of String(text).trim().split('\n').slice(1)) { const [d, v] = line.split(','); const x = parseFloat(v); if (d && isFinite(x)) out.push([d, x]); } return out; }
function dense2(a) { if (a.length < 2) return a; const out = [a[0]]; for (let i = 1; i < a.length; i++) { let k = out[out.length - 1][0]; for (;;) { const [y, m] = k.split('-').map(Number); k = m === 12 ? `${y + 1}-01` : `${y}-${String(m + 1).padStart(2, '0')}`; if (k >= a[i][0]) break; out.push([k, out[out.length - 1][1]]); } out.push(a[i]); } return out; }
function monthly2(obs, how = 'last') { const m = new Map(); for (const [d, v] of obs) { const k = d.slice(0, 7); if (how === 'avg') { const a = m.get(k) || [0, 0]; a[0] += v; a[1]++; m.set(k, a); } else m.set(k, v); } return [...m.entries()].map(([k, v]) => [k, how === 'avg' ? v[0] / v[1] : v]); }
function deciles2(arr) { const a = arr.filter((x) => x != null && isFinite(x)).sort((x, y) => x - y); if (!a.length) return null; return [0, .1, .2, .3, .4, .5, .6, .7, .8, .9, 1].map((p) => r42(a[Math.min(a.length - 1, Math.round(p * (a.length - 1)))])); }
const mk2 = (k, n) => { const [y, m] = k.split('-').map(Number); const d = new Date(Date.UTC(y, m - 1 + n, 1)); return d.toISOString().slice(0, 7); };
// transforma una serie mensual de niveles en la serie de lectura
function readT(mon, t, step) {
  const map = new Map(mon), out = [];
  const lag = (k, n) => map.get(mk2(k, -n));
  for (const [k, v] of mon) {
    let x = null;
    if (t === 'yoy') { const p = lag(k, 12); x = p ? (v / p - 1) * 100 : null; }
    else if (t === 'mom_diff') { const p = lag(k, step); x = p != null ? v - p : null; }
    else if (t === 'sum12') { let s = 0, ok = true; for (let i = 0; i < 12; i++) { const y = lag(k, i); if (y == null) { ok = false; break; } s += y; } x = ok ? s : null; }
    else x = v;
    if (x != null && isFinite(x)) out.push([k, x]);
  }
  return out;
}
function stats(def, raw) {
  const { id, t = 'lvl', k = 1, f = 'M' } = def;
  if (!raw?.length) return null;
  const today = new Date().toISOString().slice(0, 10);
  const obs = raw.filter(([d]) => d <= today).map(([d, v]) => [d, v * k]);
  if (!obs.length) return null;
  const step = f === 'Q' ? 3 : f === 'A' ? 12 : 1;
  const lvl0 = monthly2(obs, f === 'D' ? 'avg' : 'last'); const lvl = step === 1 ? dense2(lvl0) : lvl0; // monthly level, no gaps (keeps month index aligned)
  const rd = readT(lvl, t, step);
  if (!rd.length) return null;
  const isIdx = t === 'yoy';
  const L = lvl[lvl.length - 1], map = new Map(lvl);
  const ann = (n) => { const p = map.get(mk2(L[0], -n)); return isIdx && p ? (Math.pow(L[1] / p, 12 / n) - 1) * 100 : null; };
  const last = rd[rd.length - 1];
  const rmap = new Map(rd);
  const back = (n) => { const p = rmap.get(mk2(last[0], -n)); return p == null ? null : last[1] - p; };
  const hist = rd.filter(([kk]) => kk >= '2000-01').map((x) => x[1]);
  const q = deciles2(hist);
  const sorted = hist.slice().sort((a, b) => a - b);
  const pct = sorted.length ? Math.round(sorted.filter((v) => v < last[1]).length / sorted.length * 100) : null;
  const ten = rd.filter(([kk]) => kk >= mk2(last[0], -120)).map((x) => x[1]);
  const mu = ten.reduce((a, b) => a + b, 0) / (ten.length || 1), sdv = Math.sqrt(ten.reduce((a, b) => a + (b - mu) ** 2, 0) / (ten.length || 1)) || null;
  const m = rd.slice(-120);
  // para diarias/semanales: último dato nativo además del mensual
  const nat = obs[obs.length - 1];
  const o = {
    id, d: f === 'D' || f === 'W' ? nat[0] : (rd === lvl ? obs[obs.length - 1][0] : last[0] + '-01'),
    v: r42(f === 'D' || f === 'W' ? (t === 'lvl' ? nat[1] : last[1]) : last[1]),
    lvl: r42(L[1]),
    mom: isIdx ? r42((L[1] / (map.get(mk2(L[0], -step)) || NaN) - 1) * 100) : r42(back(step)),
    a3: r42(ann(3)), a6: r42(ann(6)),
    yoy1a: isIdx ? r42(rmap.get(mk2(last[0], -12))) : null,
    c1m: r42(back(1)), c3m: r42(back(3)), c1a: r42(back(12)),
    pct, z: sdv ? r42((last[1] - mu) / sdv) : null, q,
    m0: m[0][0], m: m.map((x) => r42(x[1])),
  };
  if (f === 'D' || f === 'W') o.rc = obs.slice(f === 'D' ? -780 : -260).map(([d, v]) => [d, r42(v)]);
  if (isIdx) { const mm = []; for (let i = Math.max(1, lvl.length - 37); i < lvl.length; i++) mm.push(r42((lvl[i][1] / lvl[i - 1][1] - 1) * 100)); o.mm = mm; } // últimos 36 MoM para el mapa de calor
  return o;
}
async function buildMacro2(CAT, fetchText, conc = 4) {
  const raw = {}, series = {}, errors = [];
  let i = 0;
  const ids = CAT.map((c) => c.id);
  const worker = async () => { while (i < ids.length) { const id = ids[i++]; try { raw[id] = parseFred2(await fetchText(id)); if (!raw[id].length) throw new Error('empty'); } catch (e) { errors.push(id + ': ' + (e.message || e)); } } };
  await Promise.all(Array.from({ length: conc }, worker));
  for (const c of CAT) { if (!raw[c.id]) continue; try { const s = stats(c, raw[c.id]); if (s) series[c.id] = s; } catch (e) { errors.push(c.id + ': ' + e.message); } }
  return { raw, series, errors };
}


const MRAW = {}; // niveles mensuales completos por serie (para el detalle bajo demanda)
function levels(def, raw) { const today = new Date().toISOString().slice(0, 10); const obs = raw.filter(([d]) => d <= today).map(([d, v]) => [d, v * (def.k || 1)]); const L = monthly2(obs, def.f === 'D' ? 'avg' : 'last'); return def.f === 'Q' || def.f === 'A' ? L : dense2(L); }
function deriveSupercore(rawS, rawH) {
  // supercore ≈ (61·Δservicios subyacentes − 35,4·Δvivienda) / 25,6 en tasas mensuales, encadenado como índice
  const S = new Map(monthly2(rawS)), H = new Map(monthly2(rawH)); const keys = [...S.keys()].filter((k) => H.has(k)).sort();
  const out = []; let idx = 100;
  for (let i = 0; i < keys.length; i++) { if (i) { const a = keys[i - 1], b = keys[i]; const ms = S.get(b) / S.get(a) - 1, mh = H.get(b) / H.get(a) - 1; idx *= 1 + (61 * ms - 35.4 * mh) / 25.6; } out.push([keys[i] + '-01', idx]); }
  return out;
}
// one FRED csv with the macro loader's patience: FRED answers 403 or 429 while it rate-limits
async function fredText(id, cosd) {
  for (let t = 0; ; t++) { try { return await getText(`https://fred.stlouisfed.org/graph/fredgraph.csv?id=${id}&cosd=${cosd}`, { timeout: 30000 }); }
    catch (e) { if (t >= 2 || !/403|429|network|timeout/.test(e.message)) throw e; await sleep(40000 * (t + 1)); } } }
async function fetchFredThrottled(ids) {
  const raw = {}, errors = [];
  let i = 0;
  const one = async (id) => {
    for (let t = 0; t < 3; t++) {
      try { return parseFred2(await getText(`https://fred.stlouisfed.org/graph/fredgraph.csv?id=${id}&cosd=1999-01-01`, { timeout: 30000 })); }
      catch (e) { if (/403|429/.test(e.message)) await sleep(45000 * (t + 1)); else if (t === 2) throw e; else await sleep(3000); }
    }
    throw new Error('FRED is rate-limiting requests (403)');
  };
  const worker = async () => { while (i < ids.length) { const id = ids[i++]; try { raw[id] = await one(id); if (!raw[id].length) throw new Error('empty'); } catch (e) { errors.push(id + ': ' + e.message); } await sleep(350); } };
  await Promise.all([worker(), worker()]);
  return { raw, errors };
}
/* =====================================================================
   SOKOVIA VIEW (v37): systematic forecasts, estimated on FRED history since 1999 and
   tested out of sample (expanding window; Diebold-Mariano against a naive benchmark).
   Methods follow published practice:
   - Inflation: Cleveland Fed-style nowcast (Knotek & Zaman): recent core + food + this month's retail gasoline.
   - PCE: bridge from the same month's CPI, which is published first.
   - Payrolls: bridge with trend, initial claims and ADP (Cajner et al., Fed).
   - Unemployment rate: flows through continuing and initial claims (Chicago Fed approach, simplified).
   - Fed path: 2-year yield minus the Kim-Wright term premium (risk-adjusted market path; Piazzesi-Swanson).
   - 5-year inflation: Cleveland Fed model vs breakeven, tested against realised CPI.
   - Recession: NY Fed term-spread probit, Brier score against the base rate.
   Caveat: tests use today's revised data, not the data as first published (real-time vintages).
   ===================================================================== */
const FX = {
  mk(k, n) { const [y, m] = k.split('-').map(Number); const d = new Date(Date.UTC(y, m - 1 + n, 1)); return d.getUTCFullYear() + '-' + String(d.getUTCMonth() + 1).padStart(2, '0'); },
  mon(obs, how = 'last') { const m = new Map(); for (const [d, v] of obs || []) { const k = d.slice(0, 7); if (how === 'avg') { const a = m.get(k) || [0, 0]; a[0] += v; a[1]++; m.set(k, a); } else m.set(k, v); } if (how === 'avg') for (const [k, a] of m) m.set(k, a[0] / a[1]); return m; },
  pct(m) { const o = new Map(); for (const [k, v] of m) { const p = m.get(FX.mk(k, -1)); if (p) o.set(k, (v / p - 1) * 100); } return o; },
  dif(m) { const o = new Map(); for (const [k, v] of m) { const p = m.get(FX.mk(k, -1)); if (p != null) o.set(k, v - p); } return o; },
  avgPrev(m, k, n) { let s = 0, c = 0; for (let i = 1; i <= n; i++) { const x = m.get(FX.mk(k, -i)); if (x != null) { s += x; c++; } } return c && n - c <= Math.floor(n / 6) ? s / c : null; }, // tolerates a missing month (e.g. Oct 2025, never published)
  mean: (a) => a.reduce((x, y) => x + y, 0) / a.length,
  sd(a) { const m = FX.mean(a); return Math.sqrt(a.reduce((x, y) => x + (y - m) ** 2, 0) / Math.max(1, a.length - 1)); },
  ncdf(x) { const t = 1 / (1 + .2316419 * Math.abs(x)), d = .3989423 * Math.exp(-x * x / 2), p = d * t * (.3193815 + t * (-.3565638 + t * (1.781478 + t * (-1.821256 + t * 1.330274)))); return x > 0 ? 1 - p : p; },
  ols(X, y) {
    const k = X[0].length + 1, A = Array.from({ length: k }, () => Array(k + 1).fill(0));
    for (let i = 0; i < y.length; i++) { const r = [1, ...X[i]]; for (let a = 0; a < k; a++) { for (let b = 0; b < k; b++) A[a][b] += r[a] * r[b]; A[a][k] += r[a] * y[i]; } }
    for (let c = 0; c < k; c++) { let p = c; for (let r = c + 1; r < k; r++) if (Math.abs(A[r][c]) > Math.abs(A[p][c])) p = r; [A[c], A[p]] = [A[p], A[c]]; if (Math.abs(A[c][c]) < 1e-12) return null; for (let r = 0; r < k; r++) { if (r === c) continue; const f = A[r][c] / A[c][c]; for (let j = c; j <= k; j++) A[r][j] -= f * A[c][j]; } }
    return A.map((r, i) => r[k] / r[i]);
  },
  pred: (b, x) => b[0] + x.reduce((a, v, i) => a + v * b[i + 1], 0),
  // Diebold-Mariano on squared errors with a Newey-West variance (lag h-1, at least 0)
  dm(e1, e2, h = 1) {
    const d = e1.map((e, i) => e * e - e2[i] * e2[i]), n = d.length, md = FX.mean(d);
    let v = d.reduce((a, x) => a + (x - md) ** 2, 0) / n;
    for (let l = 1; l < h; l++) { let c = 0; for (let i = l; i < n; i++) c += (d[i] - md) * (d[i - l] - md); v += 2 * (1 - l / h) * c / n; }
    const s = md / Math.sqrt(Math.max(v, 1e-18) / n); return { stat: s, p: 2 * (1 - FX.ncdf(Math.abs(s))) };
  },
  // value for the target month; if that month has no data yet, the latest month available (flagged)
  now(m, T) { if (m.has(T)) return m.get(T); const k = [...m.keys()].sort().at(-1); return k && k >= FX.mk(T, -2) ? m.get(k) : null; },
  r: (x, d = 3) => x == null || !isFinite(x) ? null : Math.round(x * 10 ** d) / 10 ** d,
};
const FC_SKIP = (k) => k >= '2020-03' && k <= '2021-06'; // pandemic months: excluded from estimation and tests (standard practice)
function fcRun(rows, xNow, o) {
  rows = rows.filter((r) => !FC_SKIP(r.k) && r.x.every(Number.isFinite) && Number.isFinite(r.y) && Number.isFinite(r.nv));
  const minT = o.minTrain || 60; if (rows.length < minT + 24 || !xNow || !xNow.every(Number.isFinite)) return null;
  const em = [], en = [], oos = [];
  for (let i = minT; i < rows.length; i++) { const tr = rows.slice(0, i); const b = FX.ols(tr.map((r) => r.x), tr.map((r) => r.y)); if (!b) continue; const ph = FX.pred(b, rows[i].x); em.push(rows[i].y - ph); en.push(rows[i].y - rows[i].nv); const ad = (o.addOf && o.addOf(rows[i])) || 0; oos.push([rows[i].d || rows[i].k, FX.r(rows[i].y + ad, 3), FX.r(ph + ad, 3), FX.r(rows[i].nv + ad, 3)]); } // [period, actual, forecast, naive]
  const b = FX.ols(rows.map((r) => r.x), rows.map((r) => r.y)); if (!b || em.length < 24) return null;
  const rm = Math.sqrt(FX.mean(em.map((e) => e * e))), rn = Math.sqrt(FX.mean(en.map((e) => e * e))), t = FX.dm(em, en, 1);
  const hit = em.filter((e, i) => Math.abs(e) < Math.abs(en[i])).length / em.length;
  return { f: FX.r(FX.pred(b, xNow) + (o.add || 0), 3), se: FX.r(rm, 3), n: em.length, from: rows[minT].k, rmse: FX.r(rm, 3), rmseN: FX.r(rn, 3), skill: FX.r(1 - rm / rn, 3), dm: FX.r(t.stat, 2), p: FX.r(t.p, 3), hit: FX.r(hit, 2), coef: b.map((x) => FX.r(x, 4)), target: o.target, unit: o.unit, method: o.method, naive: o.naive, src: o.src, oos: oos.slice(-(o.keep || 120)) };
}
/* =====================================================================
   MACRO REGIME (v41): 4-state Gaussian hidden Markov model (Hamilton 1989; Baum-Welch EM)
   on two monthly features since 1999, the same axes as the investment clock:
   - growth: Chicago Fed CFNAI-MA3 (0 = trend growth; INDPRO 12-month change as fallback);
   - inflation momentum: core CPI 6-month annualised minus its 12-month rate (inflation rising or easing).
   States are labelled by the signs of their means: rec (growth ↑ inflation ↓), exp (↑ ↑), est (↓ ↑), des (↓ ↓).
   Output: filtered probabilities (no look-ahead beyond parameter estimation), transition matrix,
   expected durations, 1/3/6-month-ahead probabilities. Caveat: revised data, not real-time vintages.
   ===================================================================== */
const RG_LAB = ['rec', 'exp', 'est', 'des'], RG_SIGN = [[1, -1], [1, 1], [-1, 1], [-1, -1]];
function rgFeatures(raw) {
  const M = (id, how) => FX.mon(raw[id], how);
  const cf = M('CFNAIMA3'), ip = M('INDPRO'), core = M('CPILFESL');
  const keys = [...core.keys()].filter((k) => k >= '1999-01').sort(), rows = [];
  for (const k of keys) {
    let g = cf.get(k);
    if (g == null) { const a = ip.get(k), b = ip.get(FX.mk(k, -12)); g = a != null && b ? ((a / b - 1) * 100 - 2) / 4 : null; }
    const c0 = core.get(k), c6 = core.get(FX.mk(k, -6)), c12 = core.get(FX.mk(k, -12));
    const p = c0 && c6 && c12 ? ((c0 / c6) ** 2 - 1) * 100 - (c0 / c12 - 1) * 100 : null;
    if (g != null && p != null && isFinite(g) && isFinite(p)) rows.push({ k, g, p });
  }
  return rows;
}
function rgFit(X, iters = 200) {
  const n = X.length, K = 4, d = 2, npdf = (x, m, v) => Math.exp(-((x - m) ** 2) / (2 * v)) / Math.sqrt(2 * Math.PI * v);
  let mu = RG_SIGN.map(([a, b]) => [a * .8, b * .8]), va = RG_SIGN.map(() => [.6, .6]), pi = [.25, .25, .25, .25];
  let A = Array.from({ length: K }, (_, i) => Array.from({ length: K }, (_, j) => (i === j ? .9 : .1 / 3)));
  let ll = -Infinity, alpha, gamma;
  const em = (x, k) => Math.max(1e-300, npdf(x[0], mu[k][0], va[k][0]) * npdf(x[1], mu[k][1], va[k][1]));
  for (let it = 0; it < iters; it++) {
    const B = X.map((x) => RG_LAB.map((_, k) => em(x, k)));
    alpha = []; const c = [];
    for (let t = 0; t < n; t++) {
      const a = []; for (let j = 0; j < K; j++) { let s = 0; if (t) for (let i = 0; i < K; i++) s += alpha[t - 1][i] * A[i][j]; else s = pi[j]; a.push(s * B[t][j]); }
      const z = a.reduce((x, y) => x + y, 0) || 1e-300; c.push(z); alpha.push(a.map((x) => x / z));
    }
    const beta = Array(n); beta[n - 1] = Array(K).fill(1);
    for (let t = n - 2; t >= 0; t--) { const b = []; for (let i = 0; i < K; i++) { let s = 0; for (let j = 0; j < K; j++) s += A[i][j] * B[t + 1][j] * beta[t + 1][j]; b.push(s / c[t + 1]); } beta[t] = b; }
    gamma = alpha.map((a, t) => { const g = a.map((x, i) => x * beta[t][i]); const z = g.reduce((x, y) => x + y, 0) || 1; return g.map((x) => x / z); });
    const xi = Array.from({ length: K }, () => Array(K).fill(0));
    for (let t = 0; t < n - 1; t++) { let z = 0; const m = []; for (let i = 0; i < K; i++) { m.push([]); for (let j = 0; j < K; j++) { const v = alpha[t][i] * A[i][j] * B[t + 1][j] * beta[t + 1][j]; m[i].push(v); z += v; } } for (let i = 0; i < K; i++) for (let j = 0; j < K; j++) xi[i][j] += m[i][j] / (z || 1); }
    pi = gamma[0].slice();
    A = xi.map((r) => { const z = r.reduce((x, y) => x + y, 0) || 1; return r.map((x) => Math.max(1e-6, x / z)); });
    for (let k = 0; k < K; k++) {
      const w = gamma.map((g) => g[k]), W = w.reduce((x, y) => x + y, 0) || 1e-9;
      for (let j = 0; j < d; j++) {
        const m = X.reduce((s, x, t) => s + w[t] * x[j], 0) / W; mu[k][j] = m;
        va[k][j] = Math.max(.05, X.reduce((s, x, t) => s + w[t] * (x[j] - m) ** 2, 0) / W);
      }
    }
    const nll = c.reduce((s, z) => s + Math.log(z), 0);
    if (Math.abs(nll - ll) < 1e-7) { ll = nll; break; } ll = nll;
  }
  return { mu, va, A, alpha, gamma, ll };
}
function rgPermute(mu) { // match fitted states to the four quadrants (best total sign agreement)
  const P = [[0, 1, 2, 3]]; const perm = (a) => a.length < 2 ? [a] : a.flatMap((x, i) => perm([...a.slice(0, i), ...a.slice(i + 1)]).map((r) => [x, ...r]));
  let best = null, bs = -Infinity;
  for (const p of perm([0, 1, 2, 3])) { const s = p.reduce((acc, st, q) => acc + RG_SIGN[q][0] * mu[st][0] + RG_SIGN[q][1] * mu[st][1], 0); if (s > bs) { bs = s; best = p; } }
  return best || P[0]; // best[q] = fitted state that plays quadrant q
}
function buildRegime(raw) {
  const rows = rgFeatures(raw);
  if (rows.length < 120) return null;
  const sd = (a) => { const m = FX.mean(a); return [m, FX.sd(a)]; };
  const [mg, sg] = sd(rows.map((r) => r.g)), [mp, sp] = sd(rows.map((r) => r.p));
  const cl = (x) => Math.max(-3, Math.min(3, x));
  const X = rows.map((r) => [cl((r.g - mg) / sg), cl((r.p - mp) / sp)]);
  const f = rgFit(X), q = rgPermute(f.mu);
  const reo = (v) => q.map((st) => v[st]);
  const A = q.map((i) => q.map((j) => f.A[i][j]));
  const filt = f.alpha.map(reo), smo = f.gamma.map(reo);
  const am = (p) => p.indexOf(Math.max(...p));
  const lab = filt.map((p) => 'redx'[am(p)]).join('');
  const now = filt.at(-1), mul = (p, M) => M[0].map((_, j) => p.reduce((s, x, i) => s + x * M[i][j], 0));
  const ahead = {}; let p = now; for (let h = 1; h <= 6; h++) { p = mul(p, A); if (h === 1 || h === 3 || h === 6) ahead[h] = p.map((x) => FX.r(x, 3)); }
  const r3 = (a) => a.map((x) => FX.r(x, 3));
  // spell of the current regime
  let run = 0; for (let i = lab.length - 1; i >= 0 && lab[i] === lab.at(-1); i--) run++;
  const freq = RG_LAB.map((_, i) => FX.r(lab.split('').filter((c) => c === 'redx'[i]).length / lab.length, 3));
  return {
    v: 1, m0: rows[0].k, last: rows.at(-1).k, n: rows.length, lab, cur: RG_LAB[am(now)], run,
    p: r3(now), ps: r3(smo.at(-1)), ahead, T: A.map(r3), dur: A.map((r, i) => FX.r(1 / Math.max(1e-6, 1 - r[i]), 1)), freq,
    mu: q.map((st) => [FX.r(f.mu[st][0] * sg + mg, 2), FX.r(f.mu[st][1] * sp + mp, 2)]),
    pf: filt.slice(-60).map(r3), x: rows.slice(-60).map((r) => [FX.r(r.g, 2), FX.r(r.p, 2)]), ll: FX.r(f.ll, 1),
    feat: ['CFNAIMA3', 'CPILFESL 6m ann. − 12m'],
  };
}
function buildForecasts(raw) {
  const M = (id, how) => FX.mon(raw[id], how), out = {}, errs = [];
  const safe = (k, f) => { try { const r = f(); if (r) out[k] = r; } catch (e) { errs.push(k + ': ' + e.message); } };
  const cpi = FX.pct(M('CPIAUCSL')), core = FX.pct(M('CPILFESL')), food = FX.pct(M('CPIUFDSL')), gasL = M('GASREGW', 'avg'), gas = FX.pct(gasL);
  const gW = raw.GASREGW || [];
  const gasNow = (T) => { if (gas.has(T)) return gas.get(T); const p = gasL.get(FX.mk(T, -1)), w = gW.at(-1); return p && w ? (w[1] / p - 1) * 100 : null; };
  const pce = FX.pct(M('PCEPI')), pcec = FX.pct(M('PCEPILFE'));
  const lastK = (m) => [...m.keys()].sort().at(-1);
  // headline CPI: Cleveland-style
  safe('cpi', () => { const rows = []; for (const [k, y] of cpi) { const x = [FX.avgPrev(core, k, 12), FX.avgPrev(food, k, 12), gas.get(k)]; if (x.every((v) => v != null)) rows.push({ k, x, y, nv: cpi.get(FX.mk(k, -1)) }); }
    rows.sort((a, b) => a.k < b.k ? -1 : 1); const T = FX.mk(lastK(cpi), 1); const xN = [FX.avgPrev(core, T, 12), FX.avgPrev(food, T, 12), gasNow(T)];
    return fcRun(rows, xN, { target: T, unit: '%', method: 'Core and food trend (12 m) + this month’s retail gasoline (weekly, month to date)', naive: 'last print', src: 'Knotek & Zaman, Cleveland Fed' }); });
  safe('corecpi', () => { const rows = []; for (const [k, y] of core) { const x = [FX.avgPrev(core, k, 12), FX.avgPrev(core, k, 3)]; if (x.every((v) => v != null)) rows.push({ k, x, y, nv: core.get(FX.mk(k, -1)) }); }
    rows.sort((a, b) => a.k < b.k ? -1 : 1); const T = FX.mk(lastK(core), 1);
    return fcRun(rows, [FX.avgPrev(core, T, 12), FX.avgPrev(core, T, 3)], { target: T, unit: '%', method: 'Core trend: 12-month and 3-month averages', naive: 'last print', src: 'Knotek & Zaman: core is hard to beat; consensus is competitive' }); });
  // when that month's CPI is not out yet, the bridge runs on the Sokovia CPI forecast for it (flagged, wider band)
  for (const [key, Y, X, nm, ck] of [['corepce', pcec, core, 'core ', 'corecpi'], ['pce', pce, cpi, '', 'cpi']]) safe(key, () => { const rows = []; for (const [k, y] of Y) { const x = [X.get(k), FX.avgPrev(Y, k, 12)]; if (x.every((v) => v != null)) rows.push({ k, x, y, nv: Y.get(FX.mk(k, -1)) }); }
    rows.sort((a, b) => a.k < b.k ? -1 : 1); const T = FX.mk(lastK(Y), 1), cf = out[ck], chain = !X.has(T) && cf?.target === T && cf.f != null;
    const r = fcRun(rows, [chain ? cf.f : X.get(T), FX.avgPrev(Y, T, 12)], { target: T, unit: '%', method: chain ? `${nm}CPI for this month is not out yet: bridge run on the Sokovia ${nm}CPI forecast + PCE 12-month trend` : `Same month’s ${nm}CPI (published first) + PCE 12-month trend`, naive: 'last print', src: 'CPI→PCE bridge (standard sell-side practice)' });
    if (r && chain) { r.chain = ck; r.se = FX.r(Math.sqrt(r.se ** 2 + (r.coef[1] * cf.rmse) ** 2), 3); }
    return r; });
  // payrolls (thousands)
  const nfp = FX.dif(M('PAYEMS')), ic = M('ICSA', 'avg'), icK = new Map([...ic].map(([k, v]) => [k, v / 1000])), adp = FX.dif(new Map([...M('ADPMNUSNERSA')].map(([k, v]) => [k, v / 1000])));
  safe('nfp', () => { const T = FX.mk(lastK(nfp), 1), useA = adp.has(T); const rows = [];
    for (const [k, y] of nfp) { const x = [FX.avgPrev(nfp, k, 3), (icK.get(k) ?? NaN) - (icK.get(FX.mk(k, -1)) ?? NaN)]; if (useA) x.push(adp.get(k) ?? NaN); rows.push({ k, x, y, nv: FX.avgPrev(nfp, k, 3) ?? NaN }); }
    rows.sort((a, b) => a.k < b.k ? -1 : 1); const icT = FX.now(icK, T), icT1 = icK.get(FX.mk(T, -1)); const xN = [FX.avgPrev(nfp, T, 3), icT != null && icT1 != null ? icT - icT1 : NaN]; if (useA) xN.push(adp.get(T));
    return fcRun(rows, xN, { target: T, unit: 'K', method: useA ? 'Bridge: 3-month trend + Δ initial claims + ADP private payrolls' : 'Bridge: 3-month trend + Δ initial claims (ADP for this month not out yet)', naive: '3-month average', src: 'Cajner et al. (Fed): ADP improves current-month accuracy', minTrain: 60 }); });
  // real GDP (v43): quarterly bridge equation on real PCE, industrial production and payrolls (quarterly averages,
  // q/q annualised). The quarter in progress uses the months published so far, the rest held at the last value
  // (Baffigi, Golinelli & Parigi; the same family as GDPNow's bridge block). Naive benchmark: last quarter's GDP.
  safe('gdp', () => {
    const gdp = new Map((raw.A191RL1Q225SBEA || []).map(([d, v]) => [d.slice(0, 7), v])); if (gdp.size < 60) return null;
    const ser = ['PCEC96', 'INDPRO', 'PAYEMS'].map((id) => M(id)); if (ser.some((m) => m.size < 60)) return null;
    const qAvg = (m, q, fill) => { let s = 0, n = 0, last = null; for (let i = 0; i < 3; i++) { const k = FX.mk(q, i); let v = m.get(k); if (v == null && fill) { const ks = [...m.keys()].filter((x) => x < k).sort(); v = last ?? (ks.length ? m.get(ks.at(-1)) : null); } if (v == null) return null; last = v; s += v; n++; } return s / n; };
    const qg = (m, q, fill) => { const a = qAvg(m, q, fill), b = qAvg(m, FX.mk(q, -3), false); return a && b ? ((a / b) ** 4 - 1) * 100 : null; };
    const qs = [...gdp.keys()].sort(), rows = [];
    for (let i = 1; i < qs.length; i++) { const q = qs[i]; if (q < '1999-04') continue; const x = ser.map((m) => qg(m, q, false)); if (x.every((v) => v != null)) rows.push({ k: q, x, y: gdp.get(q), nv: gdp.get(qs[i - 1]) }); }
    const T = FX.mk(qs.at(-1), 3), have = Math.max(...ser.map((m) => [0, 1, 2].filter((i) => m.has(FX.mk(T, i))).length));
    const r = fcRun(rows, ser.map((m) => qg(m, T, true)), { target: T, unit: '% SAAR', method: `Bridge: real PCE, industrial production and payrolls (quarterly averages, q/q annualised); ${have} of 3 months published, the rest held at the last value`, naive: 'last quarter', src: 'Bridge equations (Baffigi, Golinelli & Parigi 2004), as in GDPNow’s bridge block', minTrain: 40 });
    if (r) { r.q = `${T.slice(0, 4)}Q${Math.ceil(+T.slice(5, 7) / 3)}`; r.months = have; }
    return r; });
  // unemployment rate (change, then level)
  const ur = M('UNRATE'), cc = M('CCSA', 'avg'), dur = FX.dif(ur), ccp = FX.pct(cc), icp = FX.pct(ic);
  safe('ur', () => { const rows = []; for (const [k, y] of dur) rows.push({ k, x: [ccp.get(k) ?? NaN, icp.get(k) ?? NaN], y, nv: 0 }); rows.sort((a, b) => a.k < b.k ? -1 : 1);
    const L = lastK(ur), T = FX.mk(L, 1); return fcRun(rows, [FX.now(ccp, T), FX.now(icp, T)], { target: T, unit: '%', add: ur.get(L), addOf: (r) => ur.get(FX.mk(r.k, -1)), method: 'Flows: change in the rate on the change in continuing and initial claims', naive: 'no change', src: 'Chicago Fed flow approach (simplified)' }); });
  // weekly initial claims (thousands)
  safe('claims', () => { const r = (raw.ICSA || []).map((x) => [x[0], x[1] / 1000]); const rows = []; for (let i = 5; i < r.length; i++) rows.push({ k: r[i][0].slice(0, 7), d: r[i][0], x: [FX.mean(r.slice(i - 4, i).map((q) => q[1])), r[i - 1][1]], y: r[i][1], nv: r[i - 1][1] });
    const d = new Date(r.at(-1)[0]); d.setUTCDate(d.getUTCDate() + 7); return fcRun(rows, [FX.mean(r.slice(-4).map((q) => q[1])), r.at(-1)[1]], { target: d.toISOString().slice(0, 10), unit: 'K', method: 'Blend of the 4-week average and last week', naive: 'last week', src: 'time-series benchmark', minTrain: 260 }); });
  // retail sales
  for (const [key, id] of [['retail', 'RSAFS'], ['coreretail', 'RSXFS']]) safe(key, () => { const Y = FX.pct(M(id)); const rows = []; for (const [k, y] of Y) { const x = [FX.avgPrev(Y, k, 3), gas.get(k)]; if (x.every((v) => v != null)) rows.push({ k, x, y, nv: Y.get(FX.mk(k, -1)) }); }
    rows.sort((a, b) => a.k < b.k ? -1 : 1); const T = FX.mk(lastK(Y), 1); return fcRun(rows, [FX.avgPrev(Y, T, 3), gasNow(T)], { target: T, unit: '%', method: '3-month trend + gasoline price change (gas stations ≈ 8% of sales)', naive: 'last print', src: 'bridge equation' }); });

  // ---------- policy: horse races on realised outcomes ----------
  const ff = M('DFF', 'avg'), y2 = M('DGS2', 'avg'), tp2 = M('THREEFYTP2', 'avg'), be5 = M('T5YIE', 'avg'), e5 = M('EXPINF5YR'), cpiL = M('CPIAUCSL');
  safe('fed', () => { // average funds rate over the next 24 months
    const keys = [...ff.keys()].sort(); const eM = [], eA = [], eN = [], oos = []; let from = null;
    for (const k of keys) { if (k < '1999-06') continue; const fut = []; for (let i = 1; i <= 24; i++) { const v = ff.get(FX.mk(k, i)); if (v == null) break; fut.push(v); } if (fut.length < 24) continue;
      const a = FX.mean(fut), y = y2.get(k), t = tp2.get(k), f0 = ff.get(k); if ([y, t, f0].some((v) => v == null)) continue; from ||= k; eM.push(a - y); eA.push(a - (y - t)); eN.push(a - f0); oos.push([k, FX.r(a, 3), FX.r(y - t, 3), FX.r(f0, 3), FX.r(y, 3)]); }
    if (eA.length < 60) return null; const rm = (e) => Math.sqrt(FX.mean(e.map((x) => x * x)));
    const tA = FX.dm(eA, eM, 24), tN = FX.dm(eA, eN, 24); const L = lastK(y2);
    return { kind: 'path', from, n: eA.length, h: '24 m', rmseAdj: FX.r(rm(eA), 3), rmseRaw: FX.r(rm(eM), 3), rmseNo: FX.r(rm(eN), 3), biasRaw: FX.r(-FX.mean(eM), 3), biasAdj: FX.r(-FX.mean(eA), 3), pRaw: FX.r(tA.p, 3), pNo: FX.r(tN.p, 3), dmRaw: FX.r(tA.stat, 2), y2: FX.r(y2.get(L), 3), tp2: FX.r(tp2.get(lastK(tp2)), 3), tpAt: lastK(tp2), oos: oos.slice(-120), src: 'Kim-Wright term premium (Fed Board, FRED THREEFYTP2); Piazzesi-Swanson (2008)' }; });
  safe('infl5', () => { // realised CPI inflation over the next 5 years (annualised)
    const eB = [], eE = [], eT = [], oos = []; let from = null;
    for (const [k, c0] of cpiL) { const c5 = cpiL.get(FX.mk(k, 60)); if (c5 == null) continue; const real = ((c5 / c0) ** (1 / 5) - 1) * 100; const b = be5.get(k), e = e5.get(k); if (b == null || e == null) continue; from ||= k; eB.push(real - b); eE.push(real - e); eT.push(real - 2.3); oos.push([k, FX.r(real, 3), FX.r(e, 3), FX.r(b, 3)]); }
    if (eB.length < 36) return null; const rm = (e) => Math.sqrt(FX.mean(e.map((x) => x * x))); const t = FX.dm(eE, eB, 60);
    return { kind: 'infl5', from, n: eB.length, rmseModel: FX.r(rm(eE), 3), rmseBE: FX.r(rm(eB), 3), rmseTarget: FX.r(rm(eT), 3), p: FX.r(t.p, 3), oos: oos.slice(-120), note: 'Overlapping 5-year windows: few independent observations, so read the p-value with care.', src: 'Cleveland Fed inflation expectations model (FRED EXPINF5YR)' }; });
  safe('rec', () => { // v49: NBER recession within 12 months. Sokovia = average of the NY Fed term-spread probit (fixed published
    // coefficients) and a logit on the Chicago Fed activity index (CFNAI) re-estimated every month on labels already known.
    // Labels are known 24 months late (12-month horizon + NBER dating lag), so training never sees the future.
    // Benchmark: the base rate known at the time (expanding mean). 12 specifications were tried (term spread, near-term spread,
    // credit spread, Sahm rule, CFNAI and combinations); the p-value is Bonferroni-adjusted for them in the grade.
    const Lg = raw.__long || {}, LM = (id) => FX.mon(Lg[id] && Lg[id].length ? Lg[id] : raw[id], 'avg');
    const sp = M('T10Y3M', 'avg'), g10 = LM('GS10'), tb = LM('TB3MS'), rec = LM('USREC'), cf = LM('CFNAI');
    const spr = (k) => sp.get(k) ?? (g10.has(k) && tb.has(k) ? g10.get(k) - tb.get(k) : null);
    const lab = (k) => { let any = 0; for (let i = 1; i <= 12; i++) { const r = rec.get(FX.mk(k, i)); if (r == null) return null; if (r > 0) any = 1; } return any; };
    const pNY = (s) => FX.ncdf(-0.5333 - 0.6330 * s);
    const keys = [...rec.keys()].filter((k) => k >= '1967-03').sort(), rows = keys.map((k) => ({ k, y: lab(k), c: cf.get(k) })).filter((r) => r.y != null && r.c != null);
    const logit = (X, Y) => { let b0 = 0, b1 = 0; for (let it = 0; it < 60; it++) { let g0 = 0, g1 = 0, h00 = 1e-6, h01 = 0, h11 = 1e-6; for (let i = 0; i < X.length; i++) { const q = 1 / (1 + Math.exp(-(b0 + b1 * X[i]))), w = q * (1 - q) + 1e-9; g0 += Y[i] - q; g1 += (Y[i] - q) * X[i]; h00 += w; h01 += w * X[i]; h11 += w * X[i] * X[i]; } const det = h00 * h11 - h01 * h01; if (!det) break; const d0 = (h11 * g0 - h01 * g1) / det, d1 = (h00 * g1 - h01 * g0) / det; b0 += d0; b1 += d1; if (Math.abs(d0) + Math.abs(d1) < 1e-9) break; } return [b0, b1]; };
    const fitAt = (t) => { const tr = rows.filter((r) => r.k <= FX.mk(t, -24)); return tr.length > 120 ? { b: logit(tr.map((r) => r.c), tr.map((r) => r.y)), base: FX.mean(tr.map((r) => r.y)) } : null; };
    const P = [], PN = [], B = [], Y = [], oos = []; let from = null;
    for (const r of rows) { if (r.k < '1999-01') continue; const s = spr(r.k), f = fitAt(r.k); if (s == null || !f) continue; from ||= r.k;
      const pc = 1 / (1 + Math.exp(-(f.b[0] + f.b[1] * r.c))), pn = pNY(s), p = (pc + pn) / 2; P.push(p); PN.push(pn); B.push(f.base); Y.push(r.y); oos.push([r.k, r.y, FX.r(p, 3), FX.r(f.base, 3), FX.r(pn, 3)]); }
    if (P.length < 60) return null;
    const bri = (Q) => FX.mean(Q.map((q, i) => (q - Y[i]) ** 2)), br = bri(P), bb = bri(B), bn = bri(PN), t = FX.dm(P.map((q, i) => q - Y[i]), B.map((q, i) => q - Y[i]), 24); // long Newey-West window: overlapping 12-month labels
    let tp = 0, fp = 0, fn = 0; P.forEach((q, i) => { if (q >= .3 && Y[i]) tp++; else if (q >= .3) fp++; else if (Y[i]) fn++; });
    // now: probit on the latest spread + logit on the latest CFNAI, trained on every label known today
    const kn = [...cf.keys()].sort().at(-1), ks = [...sp.keys()].sort().at(-1), fN = kn ? fitAt(FX.mk(kn, 0)) : null;
    const nowC = fN && kn ? 1 / (1 + Math.exp(-(fN.b[0] + fN.b[1] * cf.get(kn)))) : null, nowN = ks ? pNY(sp.get(ks)) : null;
    const now = nowC != null && nowN != null ? (nowC + nowN) / 2 : nowN;
    return { kind: 'rec', from, n: P.length, brier: FX.r(br, 4), brierBase: FX.r(bb, 4), bss: FX.r(1 - br / bb, 3), brierNY: FX.r(bn, 4), bssNY: FX.r(1 - bn / bb, 3), p: FX.r(t.p, 3), trials: 12, base: FX.r(FX.mean(Y), 3), tp, fp, fn,
      f: now != null ? FX.r(now * 100, 1) : null, fNY: nowN != null ? FX.r(nowN * 100, 1) : null, fCF: nowC != null ? FX.r(nowC * 100, 1) : null, at: kn, oos,
      method: 'Average of the NY Fed term-spread probit and a logit on the Chicago Fed activity index (CFNAI), re-estimated monthly on known labels',
      note: 'CFNAI is revised data, not as first published; few recessions in the sample (2001, 2008, 2020).', src: 'Estrella & Mishkin (NY Fed); Chicago Fed CFNAI; forecast combination (Timmermann 2006)' }; });
  return { at: Date.now(), m: out, errs };
}
/* =====================================================================
   OFFICIAL MACRO (v43): BLS, BEA, ECB Data Portal and Eurostat, straight from the source.
   One schema for every observation: id, rg (us | ea), src, f (D/W/M/Q), u, ref (reference
   period, YYYY-MM-DD), pub (source update time, or first time the engine saw the value), v,
   prev (previous period) and rev (earlier value for the same period when it was revised).
   Vintages are kept in official.json (never overwritten), so revisions stay visible.
   Precedence: when a series exists in both, the official source wins for every period it has
   and FRED only fills the gaps (older history, missed runs). BEA needs a free key (Sources).
   ===================================================================== */
const OFF_FILE = path.join(DIR, 'official.json');
const OFF = { s: {}, at: {} };   // s[id] = { id, rg, src, f, u, obs: [[ref, v]], vint: { ref: [[pub, v, prel?]] }, upd }
try { Object.assign(OFF, JSON.parse(fs.readFileSync(OFF_FILE, 'utf8'))); } catch {}
const offSave = () => { try { fs.writeFileSync(OFF_FILE, JSON.stringify(OFF)); } catch {} };
// BLS ids for the FRED series the terminal already shows (FRED re-publishes BLS under these names)
const BLS_MAP = { CPIAUCSL: 'CUSR0000SA0', CPIUFDSL: 'CUSR0000SAF1', CPIENGSL: 'CUSR0000SA0E', CPILFESL: 'CUSR0000SA0L1E', CPIAPPSL: 'CUSR0000SAA',
  PAYEMS: 'CES0000000001', USPRIV: 'CES0500000001', MANEMP: 'CES3000000001', USCONS: 'CES2000000001', USLAH: 'CES7000000001', USGOVT: 'CES9000000001', AWHAETP: 'CES0500000002',
  UNRATE: 'LNS14000000', U6RATE: 'LNS13327709', CIVPART: 'LNS11300000', UNEMPLOY: 'LNS13000000',
  JTSJOL: 'JTS000000000000000JOL', JTSHIL: 'JTS000000000000000HIL', JTSQUR: 'JTS000000000000000QUR', JTSLDL: 'JTS000000000000000LDL' };
const blsIdOf = (id) => BLS_MAP[id] || (/^(CUSR|CES|LNS|JTS)\w+$/.test(id) ? id : null);
// BEA NIPA lines (matched by description, so a renumbered table does not map the wrong line)
const BEA_MAP = [['T10101', 'Q', /^Gross domestic product$/i, 'A191RL1Q225SBEA'], ['T20804', 'M', /^Personal consumption expenditures \(PCE\)$/i, 'PCEPI'],
  ['T20804', 'M', /^PCE excluding food and energy$/i, 'PCEPILFE'], ['T20806', 'M', /^Personal consumption expenditures \(PCE\)$/i, 'PCEC96']];
// Euro area: ECB Data Portal (SDMX csv) and Eurostat (JSON-stat). HICP uses Eurostat's own annual rates (RCH_A), so the number is the published one. PMIs are S&P Global property (not public), so the
// Commission's Economic Sentiment Indicator stands in as the survey gauge.
const EA_DEF = [
  ['EA_HICP', 'HICP, headline', 'infl', 'estat', 'prc_hicp_minr?geo=EA&coicop18=TOTAL&unit=RCH_A', { u: '% YoY', r: 1, h: 1 }],
  ['EA_HICPX', 'HICP core (ex energy, food, alcohol, tobacco)', 'infl', 'estat', 'prc_hicp_minr?geo=EA&coicop18=TOT_X_NRG_FOOD&unit=RCH_A', { u: '% YoY', r: 1, h: 1 }],
  ['EA_HICPS', 'HICP services', 'infl', 'estat', 'prc_hicp_minr?geo=EA&coicop18=SERV&unit=RCH_A', { u: '% YoY', r: 1 }],
  ['EA_UNR', 'Unemployment rate', 'labr', 'estat', 'une_rt_m?geo={EA}&s_adj=SA&age=TOTAL&sex=T&unit=PC_ACT', { u: '%', r: -1, h: 1 }],
  ['EA_GDP', 'Real GDP, q/q', 'grow', 'estat', 'namq_10_gdp?geo={EA}&unit=CLV_PCH_PRE&s_adj=SCA&na_item=B1GQ', { u: '% q/q', r: 1, f: 'Q', h: 1 }],
  ['EA_IP', 'Industrial production', 'grow', 'estat', 'sts_inpr_m?geo={EA}&indic_bt=PRD&nace_r2=B-D&s_adj=SCA&unit=I21', { t: 'yoy', u: '% YoY', r: 1 }],
  ['EA_ESI', 'Economic sentiment (EC survey)', 'grow', 'estat', 'ei_bssi_m_r2?geo={EA}&indic=BS-ESI-I&s_adj=SA', { u: 'index', r: 1, h: 1 }],
  ['EA_DFR', 'ECB deposit facility rate', 'fed', 'ecb', 'FM/B.U2.EUR.4F.KR.DFR.LEV', { u: '%', r: 0, f: 'D', ff: 1, h: 1 }],
  ['EA_ESTR', '€STR overnight rate', 'fed', 'ecb', 'EST/B.EU000A2X2A25.WT', { u: '%', r: 0, f: 'D' }],
  ['EA_2Y', 'AAA euro govt 2-year yield', 'fed', 'ecb', 'YC/B.U2.EUR.4F.G_N_A.SV_C_YM.SR_2Y', { u: '%', r: 0, f: 'D' }],
  ['EA_10Y', 'AAA euro govt 10-year yield', 'fed', 'ecb', 'YC/B.U2.EUR.4F.G_N_A.SV_C_YM.SR_10Y', { u: '%', r: 0, f: 'D', h: 1 }],
  ['EA_M3', 'M3 money supply, annual growth', 'liq', 'ecb', 'BSI/M.U2.Y.V.M30.X.I.U2.2300.Z01.A', { u: '% YoY', r: 1, h: 1 }],
  ['EA_BS', 'Eurosystem balance sheet', 'liq', 'ecb', 'ILM/W.U2.C.T000000.Z5.Z01', { u: '€ tn', k: 1e-6, r: 1, f: 'W', h: 1 }],
];
const EA_SRC = { estat: 'Eurostat', ecb: 'ECB' };
const isoWeek = (y, w) => { const d = new Date(Date.UTC(y, 0, 4)); d.setUTCDate(d.getUTCDate() - ((d.getUTCDay() + 6) % 7) + (w - 1) * 7 + 4); return d.toISOString().slice(0, 10); }; // Friday of ISO week
const refOf = (p) => { let m;
  if ((m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(p))) return p;
  if ((m = /^(\d{4})-?M?(\d{2})$/.exec(p))) return `${m[1]}-${m[2]}-01`;
  if ((m = /^(\d{4})-?Q(\d)$/.exec(p))) return `${m[1]}-${String(m[2] * 3 - 2).padStart(2, '0')}-01`;
  if ((m = /^(\d{4})-W(\d{2})$/.exec(p))) return isoWeek(+m[1], +m[2]);
  return null; };
// store one source's observations for a series; record a vintage whenever a value is new or changed
function offPut(id, meta, obs, pub) {
  const o = (OFF.s[id] ||= { id, vint: {} }); Object.assign(o, meta); o.vint ||= {};
  const old = new Map(o.obs || []), nowIso = new Date().toISOString();
  for (const [ref, v, prel] of obs) { const p = old.get(ref); if (p == null || Math.abs(p - v) > 1e-9) { const vv = (o.vint[ref] ||= []); vv.push([pub || nowIso, v, prel ? 1 : 0]); } }
  const keep = new Set(obs.slice(-36).map((x) => x[0])); for (const r in o.vint) if (!keep.has(r)) delete o.vint[r]; // vintages for the last 36 periods
  const mrg = new Map(o.obs || []); for (const [ref, v] of obs) mrg.set(ref, v); o.obs = [...mrg.entries()].sort((a, b) => a[0] < b[0] ? -1 : 1); o.upd = nowIso;
}
// the unified record for the latest period (what the page shows)
function offLast(o) {
  const L = o.obs?.at(-1); if (!L) return null; const P = o.obs.at(-2), V = o.vint?.[L[0]] || [], PV = P ? o.vint?.[P[0]] || [] : [];
  const rev = PV.length > 1 ? { ref: P[0], from: PV.at(-2)[1], to: PV.at(-1)[1], at: PV.at(-1)[0] } : V.length > 1 ? { ref: L[0], from: V.at(-2)[1], to: V.at(-1)[1], at: V.at(-1)[0] } : null;
  return { id: o.id, rg: o.rg, src: o.src, f: o.f, u: o.u, ref: L[0], pub: V[0]?.[0] || o.upd, v: L[1], prev: P ? P[1] : null, rev, prel: V.at(-1)?.[2] ? 1 : 0 };
}
async function blsLoad() {
  const ids = [...new Set(MACRO_CAT.map((c) => c.id).filter(blsIdOf))], key = CFG.blsKey, y1 = new Date().getUTCFullYear(), y0 = y1 - (key ? 19 : 9), errs = [];
  for (let i = 0; i < ids.length; i += key ? 50 : 25) {
    const part = ids.slice(i, i + (key ? 50 : 25)), body = { seriesid: part.map(blsIdOf), startyear: String(y0), endyear: String(y1), ...(key ? { registrationkey: key } : {}) };
    const j = await (await politeReq('https://api.bls.gov/publicAPI/v2/timeseries/data/', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body), timeout: 45000, cool: 60 })).json();
    if (j.status !== 'REQUEST_SUCCEEDED') throw new Error((j.message || [j.status]).join(' ').slice(0, 120));
    for (const s of j.Results?.series || []) {
      const fid = part.find((x) => blsIdOf(x) === s.seriesID); if (!fid) continue;
      const obs = (s.data || []).filter((d) => /^M(0[1-9]|1[0-2])$/.test(d.period) && isFinite(+d.value)).map((d) => [`${d.year}-${d.period.slice(1)}-01`, +d.value, (d.footnotes || []).some((f) => f?.code === 'P')]).sort((a, b) => a[0] < b[0] ? -1 : 1);
      if (!obs.length) { errs.push(s.seriesID); continue; } const def = MACRO_CAT.find((c) => c.id === fid);
      offPut(fid, { rg: 'us', src: 'BLS', sid: s.seriesID, f: 'M', u: def?.t === 'yoy' ? 'index' : def?.u || '' }, obs);
    }
    await sleep(1500);
  }
  return `${ids.length} series${errs.length ? ' · no data ' + errs.slice(0, 3).join(', ') : ''}${key ? '' : ' · no key: 10 years, 25 requests/day'}`;
}
async function beaLoad() {
  if (!CFG.beaKey) return null; const y1 = new Date().getUTCFullYear(), years = Array.from({ length: 6 }, (_, i) => y1 - 5 + i).join(','); let n = 0;
  for (const [tb, fq] of [...new Set(BEA_MAP.map((x) => x[0] + '|' + x[1]))].map((x) => x.split('|'))) {
    const u = `https://apps.bea.gov/api/data?UserID=${encodeURIComponent(String(CFG.beaKey).trim())}&method=GetData&datasetname=NIPA&TableName=${tb}&Frequency=${fq}&Year=${years}&ResultFormat=JSON`;
    const j = await (await politeReq(u, { timeout: 45000, cool: 30 })).json(), R = j?.BEAAPI?.Results, err = R?.Error || j?.BEAAPI?.Error;
    if (err) { const d = String(err.APIErrorDescription || err.ErrorDetail?.Description || JSON.stringify(err)).split(String(CFG.beaKey).trim()).join('***').slice(0, 120);
      throw new Error(/userid|user id/i.test(d) ? `BEA rejected the key (${d}): a new key works only after you click the activation link in BEA's email; then paste it again in Sources, without spaces` : d); }
    const rows = Array.isArray(R?.Data) ? R.Data : (R?.[0]?.Data || []);
    for (const [, , rx, fid] of BEA_MAP.filter((x) => x[0] === tb && x[1] === fq)) {
      const ln = rows.find((r) => rx.test(String(r.LineDescription || '').trim()))?.LineNumber; if (!ln) continue;
      const obs = rows.filter((r) => r.LineNumber === ln).map((r) => [refOf(r.TimePeriod), +String(r.DataValue).replace(/,/g, '')]).filter((x) => x[0] && isFinite(x[1])).sort((a, b) => a[0] < b[0] ? -1 : 1);
      if (obs.length) { const def = MACRO_CAT.find((c) => c.id === fid); offPut(fid, { rg: 'us', src: 'BEA', sid: tb + ':' + ln, f: fq, u: def?.t === 'yoy' ? 'index' : def?.u || '' }, obs); n++; }
    }
    await sleep(1200);
  }
  if (!n) throw new Error('BEA answered but no table line matched (GDP, PCE prices, real PCE)');
  return `${n}/4 series (GDP, PCE prices, real PCE)`;
}
function jsonStat(j) { // single-series JSON-stat 2.0 → [[period, value]]
  const t = j?.dimension?.time?.category?.index; if (!t || !j.value) return [];
  const pos = Object.entries(t).sort((a, b) => a[1] - b[1]).map((x) => x[0]); const st = j.size.at(-1);
  return Object.entries(j.value).map(([i, v]) => [pos[+i % st], +v]).filter((x) => x[0] && isFinite(x[1])).sort((a, b) => a[0] < b[0] ? -1 : 1);
}
async function estatLoad(q) {
  const base = 'https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/';
  for (const g of q.includes('{EA}') ? ['EA21', 'EA20', 'EA'] : ['']) { // current euro-area composition first (EA21 since Bulgaria, 2026)
    const j = await getJSON(base + q.replace('{EA}', g) + '&sinceTimePeriod=1999-01', { timeout: 40000 }); const obs = jsonStat(j);
    if (obs.length > 12) return { obs, pub: j.updated ? new Date(j.updated).toISOString() : null };
  }
  throw new Error('empty');
}
async function ecbLoad(key) {
  const t = await getText(`https://data-api.ecb.europa.eu/service/data/${key}?format=csvdata&detail=dataonly&startPeriod=1999-01-01`, { timeout: 90000, headers: { Accept: 'text/csv' } });
  const cl = (s) => s.trim().replace(/^"|"$/g, ''); // tolerate BOM, CRLF line ends and quoted fields
  const L = t.replace(/^\uFEFF/, '').trim().split(/\r?\n/), h = L[0].split(',').map(cl), it = h.indexOf('TIME_PERIOD'), iv = h.indexOf('OBS_VALUE');
  if (it < 0 || iv < 0) throw new Error('bad csv: ' + L[0].slice(0, 50).replace(/[^\x20-\x7e]/g, '?'));
  return { obs: L.slice(1).map((l) => l.split(',').map(cl)).map((c) => [c[it], +c[iv]]).filter((x) => x[0] && x[1] !== '' && isFinite(x[1])).sort((a, b) => a[0] < b[0] ? -1 : 1), pub: null };
}
const ffDaily = (obs) => { if (!obs.length) return obs; const out = [], m = new Map(obs); let v = obs[0][1]; const d = new Date(obs[0][0] + 'T00:00:00Z'), end = new Date();
  for (; d <= end; d.setUTCDate(d.getUTCDate() + 1)) { const k = d.toISOString().slice(0, 10); if (m.has(k)) v = m.get(k); const w = d.getUTCDay(); if (w > 0 && w < 6) out.push([k, v]); } return out; };
async function eaLoad() {
  const bad = { ecb: [], estat: [] }, ok = { ecb: 0, estat: 0 };
  for (const [id, n, a, src, q, o] of EA_DEF) {
    try { const { obs, pub } = src === 'ecb' ? await ecbLoad(q) : await estatLoad(q);
      const ob = obs.map(([p, v]) => [refOf(p), v * (o.k || 1)]).filter((x) => x[0]);
      offPut(id, { rg: 'ea', src: EA_SRC[src], sid: q.split('?')[0], f: o.f || (/namq/.test(q) ? 'Q' : 'M'), u: o.t === 'yoy' ? 'index' : o.u, n, a }, o.ff ? ffDaily(ob) : ob, pub); ok[src]++; }
    catch (e) { bad[src].push(id.slice(3) + ': ' + e.message); }
    await sleep(500);
  }
  return { ok, bad };
}
const OFF_EVERY = { bls: 8 * 3600e3, bea: 12 * 3600e3, ea: 6 * 3600e3 }; // BLS without a key allows 25 requests a day
async function offRefresh() {
  const kh = (k) => (k ? createHash('sha256').update(String(k).trim()).digest('hex').slice(0, 12) : '');
  for (const [k, key] of [['bls', CFG.blsKey], ['bea', CFG.beaKey]]) if ((OFF.kh ||= {})[k] !== kh(key)) { OFF.kh[k] = kh(key); OFF.at[k] = 0; }
  const due = (k) => Date.now() - (OFF.at[k] || 0) > OFF_EVERY[k];
  const st = (src, state, msg) => { (OFF.st ||= {})[src] = [state, msg]; status(src, state, msg); };
  for (const [src, [a, b]] of Object.entries(OFF.st || {})) if (!due(src.startsWith('BLS') ? 'bls' : src.startsWith('BEA') ? 'bea' : 'ea')) status(src, a, b);
  if (due('bls')) { try { const m = await blsLoad(); OFF.at.bls = Date.now(); st('BLS (official)', 'ok', m); } catch (e) { OFF.at.bls = Date.now() - OFF_EVERY.bls + 3600e3; st('BLS (official)', 'error', e.message + ' · FRED fills in'); } }
  if (due('bea')) { if (!CFG.beaKey) st('BEA (official)', 'off', 'add the free BEA key in Sources · FRED fills in'); else try { const m = await beaLoad(); OFF.at.bea = Date.now(); st('BEA (official)', 'ok', m); } catch (e) { OFF.at.bea = Date.now() - OFF_EVERY.bea + 3600e3; st('BEA (official)', 'error', e.message + ' · FRED fills in'); } }
  if (due('ea')) { const { ok, bad } = await eaLoad(); OFF.at.ea = Date.now();
    st('ECB Data Portal', bad.ecb.length && !ok.ecb ? 'error' : 'ok', `${ok.ecb} series (rates, €STR, yields, M3, balance sheet)${bad.ecb.length ? ' · failing ' + bad.ecb.join(', ') : ''}`);
    st('Eurostat', bad.estat.length && !ok.estat ? 'error' : 'ok', `${ok.estat} series (HICP, unemployment, GDP, industry, sentiment)${bad.estat.length ? ' · failing ' + bad.estat.join(', ') : ''}`); }
  offSave();
}
// official first, FRED fills the gaps: raw[id] = FRED observations replaced by the official ones for every period they cover
function offMerge(raw) {
  const src = {};
  for (const id in OFF.s) { const o = OFF.s[id]; if (o.rg !== 'us' || !o.obs?.length) continue;
    const m = new Map((raw[id] || []).map((x) => [x[0], x[1]])); for (const [r, v] of o.obs) m.set(r, v);
    raw[id] = [...m.entries()].sort((a, b) => a[0] < b[0] ? -1 : 1); src[id] = offLast(o); }
  return src;
}
function eaSeries() {
  const out = {};
  for (const [id, n, a, , , o] of EA_DEF) { const s = OFF.s[id]; if (!s?.obs?.length) continue;
    const def = C(id, n, a, { ...o, k: 1 }); /* k already applied when stored */ const st = stats(def, s.obs); if (!st) continue; const L = levels(def, s.obs); MRAW[id] = L;
    out[id] = { ...st, n, a, rg: 'ea', u: def.u, r: def.r, f: def.f, t: def.t, h: def.h, src: s.src, off: offLast(s), L0: L.length > 132 ? L[L.length - 132][0] : L[0][0], L: L.slice(-132).map((x) => r42(x[1])) }; }
  return out;
}
// v49: long monthly history (since 1960) for the recession model: the 12-month labels need many cycles to train on
const FRL_FILE = path.join(DIR, 'fredlong.json'), FRL_IDS = ['CFNAI', 'GS10', 'TB3MS', 'USREC'];
async function fredLong() {
  let c = null; try { c = JSON.parse(fs.readFileSync(FRL_FILE, 'utf8')); } catch {}
  if (c?.at && Date.now() - c.at < 20 * 3600e3 && FRL_IDS.every((id) => c.raw?.[id]?.length)) return c.raw;
  const raw = { ...(c?.raw || {}) };
  for (const id of FRL_IDS) { try { const L = parseFred2(await fredText(id, '1960-01-01')); if (L.length > 300) raw[id] = L; } catch {} await sleep(400); }
  try { fs.writeFileSync(FRL_FILE, JSON.stringify({ at: Date.now(), raw })); } catch {}
  return raw;
}
async function buildMacroV2(prev) {
  const ids = [...new Set([...MACRO_CAT.filter((c) => !c.der).map((c) => c.id), 'USREC', 'A091RC1Q027SBEA', 'W006RC1Q027SBEA'])];
  const { raw, errors } = await fetchFredThrottled(ids);
  try { raw.__long = await fredLong(); } catch { raw.__long = {}; }
  try { await offRefresh(); } catch (e) { status('BLS (official)', 'error', e.message); }
  const offSrc = offMerge(raw); // BLS / BEA replace FRED wherever they have the period; FRED keeps the older history
  const series = {};
  if (raw.CUSR0000SASLE && raw.CUSR0000SAH1) raw.SUPERCORE = deriveSupercore(raw.CUSR0000SASLE, raw.CUSR0000SAH1);
  for (const def of MACRO_CAT) {
    const r = raw[def.id];
    if (!r?.length) { if (prev?.series?.[def.id]) series[def.id] = { ...prev.series[def.id], stale: 1 }; continue; }
    const st = stats(def, r); if (!st) continue;
    const L = levels(def, r); MRAW[def.id] = L;
    const { id, n, a, p, lv, u, r: rr, w, f, t, g, c, h, m_ } = def;
    series[def.id] = { ...st, n, a, p, lv, u, r: rr, w, f, t, g, c, h, m_, L0: L.length > 132 ? L[L.length - 132][0] : L[0][0], L: L.slice(-132).map((x) => r42(x[1])), ...(offSrc[def.id] ? { src: offSrc[def.id].src, off: offSrc[def.id] } : {}) };
  }
  Object.assign(series, eaSeries()); // euro area (ECB, Eurostat): rg 'ea', shown with the US / Euro area switch in Macro
  // derivadas del termómetro (prob. recesión NY Fed, liquidez neta, intereses/ingresos) y recesiones NBER
  const dv = derived(raw, { months: 120 }); const rec = dv.__rec; delete dv.__rec;
  const meta = { RECNYF: { n: '12-month recession prob. (NY Fed model)', a: 'grow', u: '%', r: 1, f: 'M', h: 1 }, NETLIQ: { n: 'Net liquidity (balance sheet − TGA − reverse repo)', a: 'liq', u: '$tn', r: -1, f: 'W', h: 1 }, INTREC: { n: 'Federal interest / receipts', a: 'fisc', u: '%', r: 1, f: 'Q', h: 1 } };
  for (const k in dv) series[k] = { ...dv[k], ...meta[k] };
  let fcst = null; try { fcst = buildForecasts(raw); } catch (e) { fcst = { errs: [e.message] }; }
  let regime = null; try { regime = buildRegime(raw); } catch (e) { regime = { err: e.message }; }
  return { v: 2, at: Date.now(), series, errors, fcst, regime, rec: rec || prev?.rec || [['2001-04', '2001-12'], ['2008-01', '2009-07'], ['2020-03', '2020-05']] };
}
/* =====================================================================
   GROWTH NOWCASTS (v43): Atlanta Fed GDPNow and the NY Fed Staff Nowcast, each with its
   update history, next to the Sokovia bridge nowcast (macro.fcst.gdp, tested out of sample).
   - GDPNow: the RSS feed says when there is a new estimate; only then the engine downloads the
     workbook (≈11 MB) and reads TrackingArchives (every update since 2014: date, quarter, nowcast).
   - NY Fed: nowcast-history-meta-data.csv (quarters, final nowcast vs BEA advance) and one csv per
     quarter (weekly updates with the 50–80 % bands).
   - Sokovia: every engine run records the bridge value, so its own history builds up over time.
   Sent as {t:'nowc'} and shared as live/nowc.
   ===================================================================== */
const NWC_FILE = path.join(DIR, 'nowcast.json');
const NWC = { gdpnow: {}, nyfed: {}, soko: {}, gtr: null, nytr: null, gn: null, at: {} };
try { Object.assign(NWC, JSON.parse(fs.readFileSync(NWC_FILE, 'utf8'))); } catch {}
const nwSave = () => { try { fs.writeFileSync(NWC_FILE, JSON.stringify(NWC)); } catch {} };
const qOfDate = (d) => { const y = +d.slice(0, 4), m = +d.slice(5, 7); return `${y}Q${Math.ceil(m / 3)}`; };
const xlDate = (n) => new Date(Math.round((+n - 25569) * 864e5)).toISOString().slice(0, 10);
// minimal .xlsx reader (zip central directory + raw deflate): only what GDPNow needs, no dependencies
async function unzipEntries(buf, want) {
  const zlib = await import('node:zlib');
  let e = buf.length - 22; while (e >= 0 && buf.readUInt32LE(e) !== 0x06054b50) e--; if (e < 0) throw new Error('not a zip');
  const n = buf.readUInt16LE(e + 10); let p = buf.readUInt32LE(e + 16); const out = {};
  for (let i = 0; i < n; i++) {
    const meth = buf.readUInt16LE(p + 10), csz = buf.readUInt32LE(p + 20), nl = buf.readUInt16LE(p + 28), xl = buf.readUInt16LE(p + 30), cl = buf.readUInt16LE(p + 32), off = buf.readUInt32LE(p + 42);
    const name = buf.toString('utf8', p + 46, p + 46 + nl); p += 46 + nl + xl + cl;
    if (!want(name)) continue;
    const ln = buf.readUInt16LE(off + 26), lx = buf.readUInt16LE(off + 28), d = buf.subarray(off + 30 + ln + lx, off + 30 + ln + lx + csz);
    out[name] = (meth === 8 ? zlib.inflateRawSync(d) : d).toString('utf8');
  }
  return out;
}
async function xlsxSheet(buf, sheetName, cols) {
  const meta = await unzipEntries(buf, (f) => f === 'xl/workbook.xml' || f === 'xl/_rels/workbook.xml.rels');
  const rid = new RegExp(`<sheet [^>]*name="${sheetName}"[^>]*r:id="([^"]+)"`).exec(meta['xl/workbook.xml'])?.[1]; if (!rid) throw new Error('no sheet ' + sheetName);
  const rel = [...meta['xl/_rels/workbook.xml.rels'].matchAll(/<Relationship [^>]*>/g)].map((m) => m[0]).find((r) => r.includes(`Id="${rid}"`));
  const target = 'xl/' + /Target="([^"]+)"/.exec(rel)[1].replace(/^\/?xl\//, '');
  const xml = (await unzipEntries(buf, (f) => f === target))[target]; if (!xml) throw new Error('sheet not found');
  const rows = [];
  for (const m of xml.matchAll(/<row [^>]*>([\s\S]*?)<\/row>/g)) {
    const r = {}; for (const c of m[1].matchAll(/<c r="([A-Z]+)\d+"([^>]*?)(?:\/>|>([\s\S]*?)<\/c>)/g)) { if (!cols.includes(c[1]) || /t="s"/.test(c[2])) continue; const v = /<v>([^<]*)<\/v>/.exec(c[3] || ''); if (v) r[c[1]] = +v[1]; }
    rows.push(r);
  }
  return rows;
}
async function gdpnowLoad() {
  const rss = await getText('https://www.atlantafed.org/en/rss/GDPNow', { timeout: 30000 });
  const item = /<item>([\s\S]*?)<\/item>/.exec(rss)?.[1] || '', pub = Date.parse((/<pubDate>([^<]+)<\/pubDate>/.exec(item) || [])[1] || '');
  const desc = ((/<description>([\s\S]*?)<\/description>/.exec(item) || [])[1] || '').replace(/<!\[CDATA\[|\]\]>/g, '').replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ').trim();
  const nx = /next GDPNow update is ([A-Za-z]+, [A-Za-z]+ \d+)/.exec(desc)?.[1] || null;
  NWC.gn = { pub: pub || null, note: desc.split('. ').slice(0, 2).join('. ').slice(0, 400), next: nx };
  if (pub && NWC.at.gdpnowX && NWC.at.gdpnowX >= pub && Object.keys(NWC.gdpnow).length) return 'no new estimate';
  const buf = Buffer.from(await (await req('https://www.atlantafed.org/-/media/Project/Atlanta/FRBA/Documents/research-and-data/data/gdpnow/GDPTrackingModelDataAndForecasts.xlsx', { timeout: 120000 })).arrayBuffer());
  const rows = await xlsxSheet(buf, 'TrackingArchives', ['A', 'B', 'AB']); const by = {};
  for (const r of rows) if (r.A > 40000 && r.B > 40000 && isFinite(r.AB)) { const q = qOfDate(xlDate(r.B)); (by[q] ||= []).push([xlDate(r.A), Math.round(r.AB * 100) / 100]); }
  // the quarter in progress lives in CurrentQtrEvolution, in two side-by-side blocks (A–C and D–F)
  try { const cur = await xlsxSheet(buf, 'CurrentQtrEvolution', ['A', 'C', 'D', 'F']); const last = Object.keys(by).sort().at(-1); if (last) { const y = +last.slice(0, 4), k = +last.slice(5), q = k === 4 ? `${y + 1}Q1` : `${y}Q${k + 1}`; const pts = new Map();
    for (const r of cur) for (const [dc, vc] of [['A', 'C'], ['D', 'F']]) if (r[dc] > 40000 && isFinite(r[vc])) pts.set(xlDate(r[dc]), Math.round(r[vc] * 100) / 100);
    if (pts.size) by[q] = [...pts.entries()]; } } catch {}
  const qs = Object.keys(by).sort().slice(-12); if (!qs.length) throw new Error('TrackingArchives empty');
  NWC.gdpnow = Object.fromEntries(qs.map((q) => [q, by[q].sort((a, b) => a[0] < b[0] ? -1 : 1)]));
  try { const tr = await xlsxSheet(buf, 'TrackRecord', ['A', 'B', 'C']); NWC.gtr = tr.filter((r) => r.A > 40000 && isFinite(r.B) && isFinite(r.C)).map((r) => [qOfDate(xlDate(r.A)), Math.round(r.B * 100) / 100, Math.round(r.C * 100) / 100]).sort((a, b) => a[0] < b[0] ? -1 : 1); } catch {}
  NWC.at.gdpnowX = pub || Date.now();
  return `${qs.at(-1)}: ${NWC.gdpnow[qs.at(-1)].at(-1)[1]} %`;
}
const MON3 = { Jan: 1, Feb: 2, Mar: 3, Apr: 4, May: 5, Jun: 6, Jul: 7, Aug: 8, Sep: 9, Oct: 10, Nov: 11, Dec: 12 };
function csvRows(t) { // small RFC-4180 parser (the NY Fed csv quotes its descriptions)
  const out = []; let row = [], f = '', q = false; t = t.replace(/^\uFEFF/, '');
  for (let i = 0; i < t.length; i++) { const c = t[i];
    if (q) { if (c === '"') { if (t[i + 1] === '"') { f += '"'; i++; } else q = false; } else f += c; }
    else if (c === '"') q = true; else if (c === ',') { row.push(f); f = ''; } else if (c === '\n' || c === '\r') { if (c === '\r' && t[i + 1] === '\n') i++; row.push(f); out.push(row); row = []; f = ''; } else f += c; }
  if (f || row.length) { row.push(f); out.push(row); }
  const h = out.shift() || []; return out.filter((r) => r.length > 1).map((r) => Object.fromEntries(h.map((k, i) => [k.trim(), r[i]])));
}
async function nyfedLoad() {
  const B = 'https://www.newyorkfed.org/medialibrary/Research/Interactives/Data/NowCast/data/';
  const meta = csvRows(await getText(B + 'nowcast-history-meta-data.csv', { timeout: 30000 }));
  NWC.nytr = meta.filter((m) => m.concluded === '1' && isFinite(parseFloat(m.finalNowcast)) && isFinite(parseFloat(m.advancedGDP))).map((m) => [m.year + m.quarter, +m.finalNowcast, +m.advancedGDP]);
  const qs = meta.map((m) => m.year + m.quarter); const now = qOfDate(new Date().toISOString().slice(0, 10));
  const want = [...new Set([...qs.filter((q) => q >= qOfDate(isoAgo(200))), now])].sort().slice(-3); let n = 0;
  const nxt = (q) => { const y = +q.slice(0, 4), k = +q.slice(5); return k === 4 ? `${y + 1}Q1` : `${y}Q${k + 1}`; };
  for (const q of [...new Set([...want, nxt(now)])]) {
    let rows; try { rows = csvRows(await getText(B + q + '.csv', { timeout: 30000 })); } catch { continue; }
    const pts = new Map();
    for (const r of rows) { const v = parseFloat(r.Nowcast); const m = /^(\d{1,2})-([A-Za-z]{3})$/.exec(r.Update || ''); if (!m || !isFinite(v) || !MON3[m[2]]) continue;
      const d = `${r.Year || q.slice(0, 4)}-${String(MON3[m[2]]).padStart(2, '0')}-${m[1].padStart(2, '0')}`; pts.set(d, [d, v, +r['80_lb'] || null, +r['80_ub'] || null]); }
    if (pts.size) { NWC.nyfed[q] = [...pts.values()].sort((a, b) => a[0] < b[0] ? -1 : 1); n++; } await sleep(400);
  }
  for (const q of Object.keys(NWC.nyfed).sort().slice(0, -8)) delete NWC.nyfed[q];
  const L = Object.keys(NWC.nyfed).sort().filter((q) => NWC.nyfed[q].length).at(-1);
  return L ? `${L}: ${NWC.nyfed[L].at(-1)[1]} %` : 'no data';
}
// record the Sokovia bridge value from each macro build (history accumulates from here on)
function nwSoko(fc) {
  if (!fc?.f || !fc.q) return; const d = new Date().toISOString().slice(0, 10), L = (NWC.soko[fc.q] ||= []);
  if (L.length && L.at(-1)[0] === d) L[L.length - 1] = [d, fc.f, fc.se]; else L.push([d, fc.f, fc.se]);
  for (const q of Object.keys(NWC.soko).sort().slice(0, -8)) delete NWC.soko[q]; nwSave(); nwEmit();
}
const nwEmit = () => out({ t: 'nowc', at: Date.now(), gdpnow: NWC.gdpnow, nyfed: NWC.nyfed, soko: NWC.soko, gtr: NWC.gtr, nytr: NWC.nytr, gn: NWC.gn });
function startNowcasts() {
  if (Object.keys(NWC.gdpnow).length || Object.keys(NWC.nyfed).length) nwEmit();
  every(2 * 3600e3, async () => {
    try { status('GDPNow (Atlanta Fed)', 'ok', await gdpnowLoad()); } catch (e) { status('GDPNow (Atlanta Fed)', 'error', e.message); }
    try { status('Staff Nowcast (NY Fed)', 'ok', await nyfedLoad()); } catch (e) { status('Staff Nowcast (NY Fed)', 'error', e.message); }
    nwSave(); nwEmit();
  });
}
/* =====================================================================
   FORECAST HISTORY (v48): what the Sokovia view said, and how it did.
   - oos: per model, the expanding-window out-of-sample path [period, actual, forecast, naive, …]
     (last 120 periods; revised data). Sent apart from macro (that doc is near the 256 KiB limit).
   - log (fclog.json): the live record. For every US release in the ForexFactory calendar that a model
     covers, the last Sokovia value before the release time is frozen next to the consensus; the first
     print (FF actual) and later the revised value (FRED) are added. Entries are never rewritten after the print.
   ===================================================================== */
const FCL_FILE = path.join(DIR, 'fclog.json'), FCH_FILE = path.join(DIR, 'fchist.json');
const FCL = { e: {} }; try { Object.assign(FCL, JSON.parse(fs.readFileSync(FCL_FILE, 'utf8'))); } catch {}
const FC_TT = { cpi: /^CPI m\/m$/, corecpi: /^Core CPI m\/m$/, corepce: /^Core PCE Price Index m\/m$/, pce: /^PCE Price Index m\/m$/, nfp: /^Non-Farm Employment Change$/, ur: /^Unemployment Rate$/, claims: /^Unemployment Claims$/, retail: /^Retail Sales m\/m$/, coreretail: /^Core Retail Sales m\/m$/ };
const FC_COLS = { fed: ['actual', 'forecast', 'naive', 'raw'], infl5: ['actual', 'forecast', 'naive'], rec: ['actual', 'forecast', 'naive', 'nyfed'] };
let FCH = null; try { FCH = JSON.parse(fs.readFileSync(FCH_FILE, 'utf8')); } catch {}
function fcLogTick() {
  const m = FCH?.cur || {}; let items = []; try { items = JSON.parse(fs.readFileSync(ECAL, 'utf8')).items || []; } catch {}
  const now = Date.now(); let ch = 0;
  for (const x of items) {
    if (x.c !== 'USD') continue; const k = Object.keys(FC_TT).find((q) => FC_TT[q].test(x.t)); if (!k) continue;
    const at = +new Date(x.d); if (!isFinite(at)) continue; const id = k + '|' + String(x.d).slice(0, 10); let e = FCL.e[id]; const fc = m[k];
    if (at > now && at - now < 8 * 864e5 && fc?.f != null && (!e || e.a == null)) {
      e ||= (FCL.e[id] = { k, rel: x.d, first: now });
      if (e.f !== fc.f || e.cons !== x.f) ch = 1;
      Object.assign(e, { f: fc.f, se: fc.se, T: fc.target, lt: now, cons: x.f || '', prior: x.p || '', skill: fc.skill, p: fc.p });
    }
    if (e && at <= now && e.a == null && x.a) { e.a = x.a; e.at = now; ch = 1; }
  }
  for (const id in FCL.e) { const e = FCL.e[id]; const o = FCH?.oos?.[e.k]; if (e.ar == null && e.T && o) { const r = o.d.find((q) => q[0] === e.T); if (r) { e.ar = r[1]; ch = 1; } } }
  if (ch) { const ks = Object.keys(FCL.e).sort((a, b) => String(FCL.e[b].rel).localeCompare(String(FCL.e[a].rel))); for (const k of ks.slice(600)) delete FCL.e[k]; try { fs.writeFileSync(FCL_FILE, JSON.stringify(FCL)); } catch {} }
  return ch;
}
const fchEmit = () => { if (!FCH?.oos) return; const log = Object.entries(FCL.e).map(([id, e]) => ({ id, ...e })).sort((a, b) => String(b.rel).localeCompare(String(a.rel))).slice(0, 200); out({ t: 'fchist', at: FCH.at, oos: FCH.oos, log }); };
// split the out-of-sample paths off the macro build (kept in fchist.json), then update the live record
function fchFrom(fcst) {
  if (!fcst?.m) return; const oos = {}, cur = {};
  for (const [k, r] of Object.entries(fcst.m)) { if (r.oos?.length) oos[k] = { cols: FC_COLS[k] || ['actual', 'forecast', 'naive'], d: r.oos }; delete r.oos; cur[k] = { f: r.f, se: r.se, target: r.target, skill: r.skill, p: r.p }; }
  FCH = { at: fcst.at || Date.now(), oos, cur }; try { fs.writeFileSync(FCH_FILE, JSON.stringify(FCH)); } catch {}
  fcLogTick(); fchEmit();
}
const MACRO_FILE = path.join(DIR, 'macro.json');
function startMacro() {
  let prev = null;
  try { prev = JSON.parse(fs.readFileSync(MACRO_FILE, 'utf8')); if (prev?.v === 2) out({ t: 'macro', data: prev, cached: true }); } catch {}
  if (FCH?.oos) fchEmit();
  every(2 * 3600e3, async () => {
    const data = await buildMacroV2(prev);
    try { fchFrom(data.fcst); } catch (e) { (data.fcst ||= {}).errs?.push?.('fchist: ' + e.message); }
    const n = Object.keys(data.series).length;
    if (n < 60) { status('FRED (Reserva Federal)', 'error', `only ${n} series · ${data.errors.slice(0, 3).join(' · ')}`); return; }
    prev = data;
    try { fs.writeFileSync(MACRO_FILE, JSON.stringify(data)); } catch {}
    out({ t: 'macro', data });
    nwSoko(data.fcst?.m?.gdp); // the bridge value joins the nowcast history
    status('FRED (Reserva Federal)', data.errors.length ? 'error' : 'ok', `${n} series${data.errors.length ? ' · failing ' + data.errors.slice(0, 4).join(', ') : ''}`);
  });
}

/* =====================================================================
   10. POLYMARKET: históricos para gráficos y anomalías (data-api v2)
   ===================================================================== */
const PMH = 'https://data-api.polymarket.com/v2/prices-history';
async function pmHistory(token, h) {
  const q = h === 'max' ? 'interval=max&bucket_seconds=86400' : h === '1m' ? 'interval=1m&bucket_seconds=21600' : 'interval=1w&bucket_seconds=3600';
  const j = await getJSON(`${PMH}?token_id=${token}&${q}`);
  return (j.data || []).map((x) => [x.timestamp * 1000, Math.round(+x.price * 1000) / 1000]).filter((x) => isFinite(x[1]));
}
function startPmHistory() {
  let round = 0;
  every(30 * 60000, async () => {
    round++;
    const top = [...PM.markets.values()].filter((m) => m.token).sort((a, b) => b.vol - a.vol).slice(0, 40);
    const rows = [];
    let ok = 0;
    for (const [i, m] of top.entries()) {
      try {
        const w = await pmHistory(m.token, '1w');
        if (w.length) { ok++; out({ t: 'pmhist', id: m.id, h: '1w', pts: w }); }
        if (w.length >= 48) {
          const h = w.map((x) => x[1]);
          const d4 = []; for (let k = 4; k < h.length; k++) d4.push(h[k] - h[k - 4]);
          const now4 = h[h.length - 1] - h[h.length - 5];
          const z = (now4 - mean(d4)) / sd(d4);
          rows.push({ id: m.id, q: m.q, p: h[h.length - 1], d4: now4, z, url: m.url });
          if (Math.abs(z) >= 3 && Math.abs(now4) >= 0.04) out({ t: 'alert', kind: 'probabilidad', p: Math.abs(z) >= 4 ? 3 : 2, title: `${m.q}: ${now4 >= 0 ? '+' : ''}${fn(now4 * 100, 1)} pp en 4 h (${fn(z, 1)} sigma versus its week)`, src: 'Polymarket', url: m.url });
        }
        if (i < 15 && (round === 1 || round % 2 === 0)) {
          for (const h of ['1m', 'max']) { const pts = await pmHistory(m.token, h); if (pts.length) out({ t: 'pmhist', id: m.id, h, pts }); await sleep(250); }
        }
      } catch (e) { status('Polymarket históricos', 'error', e.message); }
      await sleep(300);
    }
    if (rows.length) out({ t: 'pmscan', rows: rows.sort((a, b) => Math.abs(b.z) - Math.abs(a.z)) });
    if (ok) status('Polymarket históricos', 'ok', ok + ' markets with chart');
  });
}
// petición bajo demanda desde la app (stdin): {"cmd":"pmhist","id":"…","h":"max"}
let stdinBuf = '';
process.stdin.on('data', async (ch) => {
  stdinBuf += ch;
  let i;
  while ((i = stdinBuf.indexOf('\n')) >= 0) {
    const line = stdinBuf.slice(0, i); stdinBuf = stdinBuf.slice(i + 1);
    try {
      const c = JSON.parse(line);
      if (c.cmd === 'hlc') { try { await hlCandles(c); } catch (e) { out({ t: 'hlc', rid: c.rid, coin: c.coin, error: e.message }); } }
      if (c.cmd === 'hluniv') await hlUniverse();
      if (c.cmd === 'oih') oiHist(c).catch((e) => out({ t: 'oih', rid: c.rid, coin: c.coin, interval: c.interval, venues: {}, err: { engine: String(e.message || e) } }));
      if (c.cmd === 'yq') yqLoad().catch(() => {});
      if (c.cmd === 'oil') oilEmit(true);
      if (c.cmd === 'oilVes') { try { const j = JSON.parse(fs.readFileSync(path.join(OIL.dir, 'data', 'processed', 'vessels.json'), 'utf8')); out({ t: 'oilves', at: j.at, v: j.v }); } catch {} }
      if (c.cmd === 'oilSer' || c.cmd === 'oilHist') { const X = path.join(OIL.dir, 'data', 'processed', 'export'), rd = (f) => { try { return fs.readFileSync(path.join(X, f), 'utf8'); } catch { return null; } };
        if (c.cmd === 'oilSer') { let d = null; try { d = JSON.parse(rd('chart_1h.json')); } catch {} out({ t: 'oilser', tf: '1h', d }); }
        else out({ t: 'oilhist', trades: rd('trades.csv'), preds: rd('predictions.csv'), sar: rd('sar_cushing.csv'), eia: rd('eia_cushing.csv') }); }
      if (c.cmd === 'oilImg' && /^\d{4}-\d\d-\d\d$/.test(c.day || '')) { const f = (x) => { try { return fs.readFileSync(path.join(OIL.dir, 'data', 'processed', 'sar', c.day + x + '.jpg')).toString('base64'); } catch { return null; } }; out({ t: 'oilimg', day: c.day, g: f(''), m: f('_m') }); }
      if (c.cmd === 'oilLogin') oilLogin().catch((e) => out({ t: 'oillogin', line: e.message, done: true, ok: false }));
      if (c.cmd === 'llm') llmChat(c);
      if (c.cmd === 'hedgeGet') out({ t: 'hedge', log: hedgeRead() });
      if (c.cmd === 'hedgeAdd' && c.rec && typeof c.rec === 'object') out({ t: 'hedge', log: hedgeAdd(c.rec) });
      if (c.cmd === 'llmStop') LLMC.get(c.id)?.abort();
      if (c.cmd === 'hlsub') { hlLive(c.coin, c.interval); if (CF_COINS.includes(c.coin) && CF.sel !== c.coin) { CF.sel = c.coin; cfWalls(c.coin).then(cfEmit); } }
      if (c.cmd === 'mkt' && MKT.at) out({ t: 'mkt', at: MKT.at, d: MKT.d });
      if (c.cmd === 'xhist' && XH.d) out({ t: 'xhist', ...XH.d });
      if (c.cmd === 'opt' && OPT.d) out({ t: 'opt', ...OPT.d, cached: true });
      if (c.cmd === 'optRun') { if (OPT.busy) status('Options chains', 'ok', 'a scan is already running'); else if (Date.now() - OPT.at < 30 * 60000) status('Options chains', 'ok', 'last scan under 30 min ago: wait to spare the API'); else { const e = etNow(); if (OPT.d && (!e.wk || e.hm < 9 * 60 + 45)) status('Options chains', 'ok', 'US market not open yet: the last session\'s scan stands'); else optScan('manual'); } }
      if (c.cmd === 'mhist') { const L = MRAW[c.id]; if (L) out({ t: 'mhist', id: c.id, L0: L[0][0], L: L.map((x) => r42(x[1])) }); }
      if (c.cmd === 'pmhist') { const m = PM.markets.get(c.id) || [...PM.earn.values()].find((x) => x.id === c.id); if (m?.token) out({ t: 'pmhist', id: c.id, h: c.h, pts: await pmHistory(m.token, c.h) }); }
    } catch {}
  }
});

/* =====================================================================
   11. EMPRESAS: resultados (Nasdaq) + «¿batirá?» de Polymarket + SEC EDGAR
   ===================================================================== */
const FOCUS = { energia: ['XOM', 'CVX', 'COP', 'OXY', 'SLB'], defensa: ['LMT', 'RTX', 'NOC', 'GD', 'LHX', 'BA'], semis: ['NVDA', 'AMD', 'AVGO', 'TSM', 'ASML', 'INTC', 'MU', 'QCOM', 'ARM', 'AMAT', 'LRCX'] };
const FOCUS_ALL = new Set(Object.values(FOCUS).flat());
PM.earn = new Map();
const NASDAQ_H = { Accept: 'application/json, text/plain, */*', 'Accept-Language': 'en-US,en;q=0.9', Origin: 'https://www.nasdaq.com', Referer: 'https://www.nasdaq.com/' };
const bizDays = (from, n) => { const out = []; const d = new Date(); d.setUTCHours(12, 0, 0, 0); d.setUTCDate(d.getUTCDate() + from); while (out.length < n) { const w = d.getUTCDay(); if (w > 0 && w < 6) out.push(d.toISOString().slice(0, 10)); d.setUTCDate(d.getUTCDate() + 1); } return out; };
const seenEps = new Set();
let earnInit = true;

/* ---------- MERCADO (Yahoo, diario): sectores, volatilidad y activos para flujos sistemáticos ---------- */
const MKT_SYMS = ['^TNX', 'SPY', 'RSP', 'QQQ', 'IWM', 'XLK', 'XLF', 'XLV', 'XLY', 'XLP', 'XLE', 'XLI', 'XLB', 'XLU', 'XLRE', 'XLC', 'SMH', 'KRE', 'XHB',
  '^GSPC', '^VIX9D', '^VIX', '^VIX3M', '^VIX6M', '^VVIX', '^SKEW', '^MOVE', 'TLT', 'IEF', 'GLD', 'USO', 'UUP', 'HYG', 'LQD', 'CPER', 'EEM',
  '^NDX', '^VXN', '^RUT', '^DJI', 'ZN=F', 'GC=F', 'CL=F', 'SI=F', 'HG=F', 'JPY=X', 'EURUSD=X', '^N225', '^STOXX50E', 'BTC-USD', 'MTUM',
  '^VIX1D', '^IRX', '^FVX', '^TYX', 'DX-Y.NYB', 'GBPUSD=X', 'AUDUSD=X', 'NZDUSD=X', 'CAD=X', 'CHF=X', 'CNH=X', 'MXN=X'];
const MKT = { d: {}, at: 0 };
async function yahooDaily(sym, range = '5y') {
  const u = `https://query1.finance.yahoo.com/v8/finance/chart/${encodeURIComponent(sym)}?range=${range}&interval=1d&includePrePost=false`;
  const j = await getJSON(u, { headers: UA });
  const r = j?.chart?.result?.[0]; if (!r?.timestamp) throw new Error(j?.chart?.error?.description || 'no data');
  const q = r.indicators?.adjclose?.[0]?.adjclose || r.indicators?.quote?.[0]?.close || [];
  const out = []; r.timestamp.forEach((t, i) => { const v = q[i]; if (v != null && isFinite(v)) out.push([new Date(t * 1000).toISOString().slice(0, 10), Math.round(v * 1e4) / 1e4]); });
  const live = r.meta?.regularMarketPrice, lt = r.meta?.regularMarketTime;
  if (live && lt) { const d = new Date(lt * 1000).toISOString().slice(0, 10); if (out.length && out[out.length - 1][0] === d) out[out.length - 1][1] = live; else if (!out.length || d > out[out.length - 1][0]) out.push([d, live]); }
  return out;
}
/* ---------- LONG HISTORY (v41): monthly returns since 1999 and stress windows, for Brain · RISK and REGIME ----------
   Once a day, Yahoo range=max for the market symbols. Levels (yields, volatility indices) are kept as changes in points,
   the rest as % returns. Sent as {t:'xhist'} and shared as live/xhist. */
const XH_LVL = (s) => /^\^(VIX|VVIX|SKEW|MOVE|TNX|IRX|FVX|TYX|VXN)/.test(s);
const XH_WIN = [['gfc', 'Lehman to the low (2008-09)', '2008-09-12', '2009-03-09'], ['eu11', 'Euro crisis and US downgrade (2011)', '2011-07-22', '2011-10-03'],
  ['cn15', 'China devaluation and oil (2015-16)', '2015-08-17', '2016-02-11'], ['q418', 'Fed tightening selloff (Q4 2018)', '2018-09-20', '2018-12-24'],
  ['covid', 'Covid crash (2020)', '2020-02-19', '2020-03-23'], ['r22', 'Rates shock (2022)', '2022-01-03', '2022-10-12'],
  ['svb', 'Regional banks, SVB (2023)', '2023-03-08', '2023-03-17'], ['jpy24', 'Yen carry unwind (Aug 2024)', '2024-07-16', '2024-08-05'],
  ['tar25', 'Tariff shock (Apr 2025)', '2025-04-02', '2025-04-08']];
const XH = { at: 0, d: null };
const XH_FILE = path.join(DIR, 'xhist.json');
function xhCalc(sym, obs) {
  const lv = XH_LVL(sym), r2 = (x) => x == null || !isFinite(x) ? null : Math.round(x * 100) / 100;
  const mon = new Map(); for (const [d, v] of obs) if (d >= '1998-12') mon.set(d.slice(0, 7), v);
  const ks = [...mon.keys()].sort(), mr = {};
  for (let i = 1; i < ks.length; i++) { const a = mon.get(ks[i - 1]), b = mon.get(ks[i]); if (a && b) mr[ks[i]] = r2(lv ? b - a : Math.log(b / a) * 100); }
  const at = (d) => { let v = null; for (const [dd, x] of obs) { if (dd > d) break; v = x; } return v; };
  const st = XH_WIN.map(([, , a, b]) => {
    if (!obs.length || obs[0][0] > a) return null;
    const p0 = at(a), p1 = at(b); if (p0 == null || p1 == null) return null;
    let pk = p0, dd = 0, lo = p0, hi = p0; for (const [d, x] of obs) { if (d < a) continue; if (d > b) break; pk = Math.max(pk, x); lo = Math.min(lo, x); hi = Math.max(hi, x); dd = Math.min(dd, lv ? 0 : x / pk - 1); }
    return lv ? [r2(p1 - p0), r2(hi - p0)] : [r2((p1 / p0 - 1) * 100), r2(dd * 100)];
  });
  return { mr, st };
}
async function xhistLoad() {
  const mr = {}, st = {}, bad = [];
  for (const s of MKT_SYMS) {
    try { const o = xhCalc(s, await yahooDaily(s, 'max')); mr[s] = o.mr; st[s] = o.st; } catch (e) { bad.push(s); }
    await sleep(400);
  }
  if (!Object.keys(mr).length) throw new Error('no data');
  const months = [...new Set(Object.values(mr).flatMap((o) => Object.keys(o)))].filter((k) => k >= '1999-01').sort();
  const m0 = months[0], pack = {};
  for (const s in mr) pack[s] = months.map((k) => mr[s][k] ?? null);
  XH.at = Date.now(); XH.d = { at: XH.at, m0, n: months.length, lvl: MKT_SYMS.filter(XH_LVL), win: XH_WIN, mr: pack, st };
  try { fs.writeFileSync(XH_FILE, JSON.stringify(XH.d)); } catch {}
  out({ t: 'xhist', ...XH.d });
  status('Long history (Yahoo)', bad.length > MKT_SYMS.length / 2 ? 'error' : 'ok', `${Object.keys(mr).length}/${MKT_SYMS.length} series since ${m0}` + (bad.length ? ' · failing ' + bad.slice(0, 5).join(', ') : ''));
}
function startXhist() {
  try { const c = JSON.parse(fs.readFileSync(XH_FILE, 'utf8')); if (c?.mr) { XH.d = c; XH.at = c.at; out({ t: 'xhist', ...c, cached: true }); } } catch {}
  const run = () => xhistLoad().catch((e) => status('Long history (Yahoo)', 'error', e.message));
  setTimeout(() => { if (Date.now() - XH.at > 20 * 3600e3) run(); }, 90000);
  setInterval(() => { if (Date.now() - XH.at > 20 * 3600e3) run(); }, 3600e3);
}
async function mktLoad() {
  let ok = 0, bad = [];
  for (const s of MKT_SYMS) {
    try { MKT.d[s] = await yahooDaily(s, MKT.at && MKT.d[s]?.length > 200 ? '1mo' : '5y').then((n) => { if (!MKT.at || !MKT.d[s]) return n; const m = new Map(MKT.d[s]); n.forEach(([d, v]) => m.set(d, v)); return [...m.entries()].sort((a, b) => a[0] < b[0] ? -1 : 1); }); ok++; }
    catch (e) { bad.push(s); }
    await sleep(250);
  }
  MKT.at = Date.now();
  out({ t: 'mkt', at: MKT.at, d: MKT.d });
  status('Mercado (Yahoo)', bad.length > MKT_SYMS.length / 2 ? 'error' : 'ok', `${ok}/${MKT_SYMS.length} daily series` + (bad.length ? ' · failing ' + bad.slice(0, 5).join(', ') : ''));
}

/* ---------- STOCK UNIVERSE (v63; the setups scanner was removed in v65): Nasdaq screener once a day, US common stocks
   and ADRs ≥ US$1 bn, price ≥ $5, top SW_N by dollar volume → ~/.terminal-geomacro/swu/univ.json. The options scan below
   takes its top optN; SW.earn keeps the Nasdaq earnings calendar for every company ≥ US$1 bn. */
const SW_N = 2500;
const SW = { dir: path.join(DIR, 'swu'), univ: null, uat: 0, busy: false, earn: new Map() };
const etNow = (t = Date.now()) => {
  const p = Object.fromEntries(new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hourCycle: 'h23', weekday: 'short' }).formatToParts(new Date(t)).map((x) => [x.type, x.value]));
  return { d: `${p.year}-${p.month}-${p.day}`, hm: +p.hour * 60 + +p.minute, wk: p.weekday !== 'Sat' && p.weekday !== 'Sun' };
};
const swNum = (s) => +String(s ?? '').replace(/[$,%\s]/g, '') || 0;
async function swUniverse() {
  const j = await getJSON('https://api.nasdaq.com/api/screener/stocks?tableonly=true&limit=10000&offset=0&download=true', { headers: NASDAQ_H, timeout: 60000 });
  const rows = j?.data?.rows || j?.data?.table?.rows || [];
  const U = [];
  for (const r of rows) {
    const s = String(r.symbol || '').trim(), nm = String(r.name || '').trim();
    if (!/^[A-Z]{1,5}([./][A-Z])?$/.test(s)) continue;
    if (/warrant|\bunits?\b|\brights?\b|preferred|each representing|notes due|debentures?|subordinated|\d+(\.\d+)?\s?%/i.test(nm)) continue;
    const mc = swNum(r.marketCap), px = swNum(r.lastsale), vol = swNum(r.volume);
    if (mc < 1e9 || px < 5) continue;
    U.push({ s: s.replace(/[./]/, '-'), n: nm.replace(/\s+(Common Stock|Ordinary Shares|Class [A-C] (Common|Ordinary) (Stock|Shares?)|Common Shares|American Depositary Shares?|Sponsored ADR)\b.*$/i, '').slice(0, 42), mc: Math.round(mc / 1e8) / 10, sec: String(r.sector || '').slice(0, 28), ind: String(r.industry || '').slice(0, 48), dv: px * vol });
  }
  U.sort((a, b) => b.dv - a.dv);
  return U.slice(0, SW_N).map((u) => ({ ...u, dv: Math.round(u.dv) }));
}
async function swUniv() {
  if (SW.busy) return; SW.busy = true;
  try {
    const U = await swUniverse(); if (U.length < 300) throw new Error('only ' + U.length + ' stocks');
    SW.univ = U; SW.uat = Date.now(); fs.writeFileSync(path.join(SW.dir, 'univ.json'), JSON.stringify({ at: SW.uat, u: U }));
    status('Stock universe (Nasdaq)', 'ok', U.length + ' US stocks ≥ $1 bn');
  } catch (e) { status('Stock universe (Nasdaq)', 'error', e.message + (SW.univ ? ' · using the list of ' + new Date(SW.uat).toISOString().slice(0, 10) : '')); }
  finally { SW.busy = false; }
}
function startSwu() {
  try { fs.mkdirSync(SW.dir, { recursive: true }); } catch {}
  try { const u = JSON.parse(fs.readFileSync(path.join(SW.dir, 'univ.json'), 'utf8')); if (u?.u?.length) { SW.univ = u.u; SW.uat = u.at; } } catch {}
  const due = () => !SW.univ || Date.now() - SW.uat > 20 * 3600e3;
  setTimeout(() => { if (due()) swUniv(); }, 60000);
  setInterval(() => { if (due()) swUniv(); }, 60 * 60000);
}
/* ---------- OPTIONS POSITIONING (v65, Pau 30 Dec): unusual far-strike positioning, 30+ days, from Cboe or Tradier ----------
   Source, first that works: Alpaca (Pau's keys), Tradier (his token), Cboe's free 15-min delayed chain (no key).
   Replaces the stock scanner. Pau's own Tradier brokerage token (Sources › tradierKey, saved only in config.json on this PC)
   is the only key that calls Tradier; the page shares the result as live/opt, so other readers never call Tradier themselves.
   Gentle on the API (Pau: a ban is a real risk): one request at a time, ≥ OPT_GAP_T ms apart for Tradier (≤ 80/min against its 120),
   backs off on X-Ratelimit-Available and 429, stops on 401/403. Two scans per US weekday: ~14:00 New York (partial volume,
   PC on in the afternoon in Madrid) and after 16:15 (final volume), plus at most one manual scan every 30 min.
   Per stock (top optN by dollar volume of the Nasdaq universe + optExtra): expirations 30-400 days (≤ OPT_EXP, monthlies
   first) plus ≤ OPT_LTX LEAPS up to 800 days, chain with greeks (ORATS through Tradier). A contract is flagged when it is far out of the money (≥ 7 % away and
   |delta| ≤ 0.25), traded ≥ 200 contracts and ≥ US$50k premium, and its volume is at least its open interest (Tradier's OI is
   the prior day's, so volume above it is new positioning or churn). Side from the last trade against bid/ask (last trade only:
   a hint, not the aggressor of every print). The next scan on a later session checks the open interest of yesterday's flags
   (≥ 50 % of the volume added = opened, ≤ 10 % = closed or day trade). History in ~/.terminal-geomacro/opt/days/<day>.json;
   REC_T 'opt' records every flag point in time for the research gate. Descriptive: no options-flow signal has passed it. */
const OPT_GAP = 1000, OPT_DTE0 = 30, OPT_DTE1 = 400, OPT_EXP = 7, OPT_N = 250;
// v70 structural read (Pau, House of Arbitrage «Open Interest & Volume Analysis» + «Volatility Discovery»): the long-dated chain
// (≥ OPT_LT0 days) says how money is positioned, not only what traded today. Up to OPT_LTX more expiries past OPT_DTE1 (LEAPS,
// ≤ OPT_LT1 days) are read too. Tradier at OPT_GAP_T (≤ 80 a minute; research tradier_cap keeps ≤ 30, Tradier allows 120).
const OPT_LT0 = 90, OPT_LT1 = 800, OPT_LTX = 3, OPT_GAP_T = 750;
const OPT_FALLBACK = 'AAPL MSFT NVDA AMZN GOOGL META TSLA AVGO AMD NFLX JPM BAC WFC GS MS C XOM CVX COP OXY SLB LLY UNH JNJ PFE MRK ABBV BMY GILD AMGN MRNA BA LMT RTX NOC GD CAT DE GE HON UPS FDX DIS NKE SBUX MCD WMT COST TGT HD LOW INTC MU QCOM ARM AMAT LRCX TSM ASML PLTR COIN MSTR SNOW CRM ORCL ADBE NOW SHOP UBER ABNB PYPL SQ SOFI RIVN F GM BABA PDD NIO SMCI DELL HPQ IBM CSCO T VZ KO PEP PM MO CVS WBA X CLF FCX NEM AAL DAL UAL CCL'.split(' ');
const OPT = { dir: path.join(DIR, 'opt'), busy: false, at: 0, d: null, last: 0, used: 0, pause: 0, calls: 0, err: null };
const optArr = (x) => (x == null ? [] : Array.isArray(x) ? x : [x]);
async function tradier(p, body) {
  if (!CFG.tradierKey) throw new Error('no Tradier token');
  for (let a = 0; a < 4; a++) {
    const w = Math.max(OPT.last + OPT_GAP_T - Date.now(), OPT.pause - Date.now(), 0); if (w) await sleep(w);
    OPT.last = Date.now(); OPT.calls++;
    let r;
    try { r = await nfetch('https://api.tradier.com/' + (p.startsWith('beta/') ? '' : 'v1/') + p, { method: body ? 'POST' : 'GET', body, headers: { Authorization: 'Bearer ' + CFG.tradierKey, Accept: 'application/json', ...(body ? { 'Content-Type': 'application/x-www-form-urlencoded' } : {}) }, signal: AbortSignal.timeout(20000) }); }
    catch (e) { await sleep(3000 * (a + 1)); if (a === 3) throw e; continue; }
    const av = +r.headers.get('x-ratelimit-available'), ex = +r.headers.get('x-ratelimit-expiry');
    if (isFinite(av) && av < 15 && ex > Date.now()) OPT.pause = ex + 1000;
    if (r.status === 401 || r.status === 403) { const t = await r.text().catch(() => ''); const e = new Error('HTTP ' + r.status + ' (token rejected or no market-data access) ' + t.slice(0, 80)); e.fatal = true; throw e; }
    if (r.status === 429) { OPT.pause = Date.now() + 65000; continue; }
    if (r.status >= 500) { await sleep(5000 * (a + 1)); continue; }
    if (!r.ok) throw new Error('HTTP ' + r.status);
    const t = await r.text();
    if (/^\s*</.test(t)) throw new Error('not JSON: ' + t.slice(0, 60)); // Tradier answers some errors as plain text
    return JSON.parse(t);
  }
  throw new Error('Tradier kept refusing (429/5xx)');
}
// Alpaca (Pau's own keys in Sources: alpacaKey + alpacaSecret, saved only in config.json). Open interest from the contracts
// endpoint (trading API: paper-api for PK… keys, api for live keys; OI = prior close, `open_interest_date`), volume, last
// trade, quote, greeks and IV from the options snapshots (market-data API, feed=indicative on the free plan). Same shape as
// Tradier's options so one detector serves every source. Gap ALP_GAP (≤ 150 a minute against Alpaca's 200).
const ALP_DATA = 'https://data.alpaca.markets', ALP_GAP = 400;
const alpTrade = () => (/^PK/.test(String(CFG.alpacaKey || '')) ? 'https://paper-api.alpaca.markets' : 'https://api.alpaca.markets');
async function alpaca(u) {
  for (let a = 0; a < 4; a++) {
    const w = Math.max(OPT.last + ALP_GAP - Date.now(), OPT.pause - Date.now(), 0); if (w) await sleep(w);
    OPT.last = Date.now(); OPT.calls++;
    let r;
    try { r = await nfetch(u, { headers: { 'APCA-API-KEY-ID': String(CFG.alpacaKey).trim(), 'APCA-API-SECRET-KEY': String(CFG.alpacaSecret).trim(), Accept: 'application/json' }, signal: AbortSignal.timeout(30000) }); }
    catch (e) { await sleep(3000 * (a + 1)); if (a === 3) throw e; continue; }
    const rem = +r.headers.get('x-ratelimit-remaining'), rs = +r.headers.get('x-ratelimit-reset');
    if (isFinite(rem) && rem < 10 && rs > 0) OPT.pause = rs * 1000 + 1000;
    if (r.status === 401 || r.status === 403) { const t = await r.text().catch(() => ''); const e = new Error('HTTP ' + r.status + ' (Alpaca keys rejected or no options data) ' + t.slice(0, 80)); e.fatal = true; throw e; }
    if (r.status === 429) { OPT.pause = Date.now() + 61000; continue; }
    if (r.status >= 500) { await sleep(5000 * (a + 1)); continue; }
    if (!r.ok) throw new Error('HTTP ' + r.status + ' ' + (await r.text().catch(() => '')).slice(0, 80));
    return r.json();
  }
  throw new Error('Alpaca kept refusing (429/5xx)');
}
async function optAlpaca(sym, asof) {
  const d0 = new Date(Date.parse(asof + 'T00:00:00Z') + OPT_DTE0 * 864e5).toISOString().slice(0, 10), d1 = new Date(Date.parse(asof + 'T00:00:00Z') + OPT_LT1 * 864e5).toISOString().slice(0, 10);
  const C = new Map(); let tok = null, n = 0;
  do {
    const j = await alpaca(`${alpTrade()}/v2/options/contracts?underlying_symbols=${encodeURIComponent(sym)}&expiration_date_gte=${d0}&expiration_date_lte=${d1}&status=active&limit=10000${tok ? '&page_token=' + encodeURIComponent(tok) : ''}`);
    for (const c of j?.option_contracts || []) C.set(c.symbol, c); tok = j?.next_page_token; n++;
  } while (tok && n < 5);
  const byE = new Map(); tok = null; n = 0;
  do {
    const j = await alpaca(`${ALP_DATA}/v1beta1/options/snapshots/${encodeURIComponent(sym)}?feed=indicative&limit=1000&expiration_date_gte=${d0}&expiration_date_lte=${d1}${tok ? '&page_token=' + encodeURIComponent(tok) : ''}`);
    for (const [k, v] of Object.entries(j?.snapshots || {})) {
      const m = /(\d{2})(\d{2})(\d{2})([CP])(\d{8})$/.exec(k); if (!m) continue;
      const e = `20${m[1]}-${m[2]}-${m[3]}`, c = C.get(k); if (!byE.has(e)) byE.set(e, []);
      // dailyBar is today's session; before the first trade of the day it is yesterday's, so volume counts only on its own date
      const bar = v?.dailyBar, today = bar?.t && String(bar.t).slice(0, 10) === asof;
      byE.get(e).push({ symbol: k, option_type: m[4] === 'C' ? 'call' : 'put', strike: c ? +c.strike_price : +m[5] / 1000, bid: +(v?.latestQuote?.bp || 0), ask: +(v?.latestQuote?.ap || 0), last: +(v?.latestTrade?.p || 0), volume: today ? +(bar.v || 0) : 0, open_interest: +(c?.open_interest || 0), greeks: { delta: v?.greeks?.delta != null ? +v.greeks.delta : null, mid_iv: v?.impliedVolatility > 0 ? +v.impliedVolatility : null } });
    }
    tok = j?.next_page_token; n++;
  } while (tok && n < 8);
  if (!byE.size) throw new Error('empty chain');
  return byE;
}
// Cboe's free delayed chain (the same CDN the GEX screen reads from the PC): one request per stock, every expiry.
// Normalised to Tradier's option shape so one detector serves both sources.
async function optCboe(sym) {
  const w = Math.max(OPT.last + OPT_GAP - Date.now(), 0); if (w) await sleep(w); OPT.last = Date.now(); OPT.calls++;
  const j = await getJSON(`https://cdn.cboe.com/api/global/delayed_quotes/options/${encodeURIComponent(sym)}.json`, { timeout: 45000, headers: { Referer: 'https://www.cboe.com/', Origin: 'https://www.cboe.com' } });
  const D = j?.data || j || {}, byE = new Map();
  for (const o of D.options || []) {
    const m = /(\d{2})(\d{2})(\d{2})([CP])(\d{8})$/.exec(o.option || ''); if (!m) continue;
    const e = `20${m[1]}-${m[2]}-${m[3]}`; if (!byE.has(e)) byE.set(e, []);
    byE.get(e).push({ symbol: o.option, option_type: m[4] === 'C' ? 'call' : 'put', strike: +m[5] / 1000, bid: +o.bid || 0, ask: +o.ask || 0, last: +o.last_trade_price || 0, volume: +o.volume || 0, open_interest: +o.open_interest || 0, greeks: { delta: o.delta != null && o.delta !== '' ? +o.delta : null, mid_iv: +o.iv > 0 ? +o.iv : null } });
  }
  if (!byE.size) throw new Error('empty chain');
  return { q: { last: +(D.current_price ?? D.close ?? D.last), change_percentage: D.price_change_percent != null ? +D.price_change_percent : null, description: '' }, byE };
}
const optThirdFri = (d) => { const x = new Date(d + 'T12:00:00Z'), w = x.getUTCDay(), day = x.getUTCDate(); return w === 5 && day >= 15 && day <= 21; };
function optPickExp(dates, today) {
  const t0 = Date.parse(today + 'T00:00:00Z');
  const A = dates.map((d) => ({ d, dte: Math.round((Date.parse(d + 'T00:00:00Z') - t0) / 864e5) }));
  const L = A.filter((x) => x.dte >= OPT_DTE0 && x.dte <= OPT_DTE1);
  // long-dated beyond OPT_DTE1: January LEAPS first (third Friday), then the furthest, at most OPT_LTX
  const X = A.filter((x) => x.dte > OPT_DTE1 && x.dte <= OPT_LT1), xj = X.filter((x) => optThirdFri(x.d) && x.d.slice(5, 7) === '01'), xo = X.filter((x) => !xj.includes(x)).reverse();
  const lx = [...xj, ...xo].slice(0, OPT_LTX);
  let P = L;
  if (L.length > OPT_EXP) { const m = L.filter((x) => optThirdFri(x.d)), o = L.filter((x) => !optThirdFri(x.d)); P = [...m, ...o].slice(0, OPT_EXP); }
  return [...P, ...lx].sort((a, b) => a.dte - b.dte);
}
const med = (a) => { const s = a.filter((x) => x > 0).sort((x, y) => x - y); return s.length ? s[s.length >> 1] : 0; };
function optDays() { try { return fs.readdirSync(path.join(OPT.dir, 'days')).filter((f) => /^\d{4}-\d\d-\d\d\.json$/.test(f)).sort(); } catch { return []; } }
function optReadDay(f) { try { return JSON.parse(fs.readFileSync(path.join(OPT.dir, 'days', f), 'utf8')); } catch { return null; } }
// Nasdaq earnings calendar far enough out for the options' expiries (startEarnings only looks 17 business days ahead):
// once a day, every weekday for the next 65 business days (~3 months), companies >= US$1 bn into SW.earn
async function optEarn() {
  const today = new Date().toISOString().slice(0, 10);
  if (OPT.eDay === today) return;
  let ok = 0, last = null;
  for (const day of bizDays(0, 65)) {
    try {
      const j = await getJSON(`https://api.nasdaq.com/api/calendar/earnings?date=${day}`, { headers: NASDAQ_H });
      for (const r of j?.data?.rows || []) {
        const mc = +String(r.marketCap || '').replace(/[$,]/g, '') || 0;
        if (mc >= 1e9 && r.symbol) { const k = String(r.symbol).replace(/[./]/, '-'), a = (SW.earn.get(k) || []).filter((x) => x.d !== day); a.push({ d: day, tm: String(r.time || '').replace('time-', '').replace('not-supplied', '') }); SW.earn.set(k, a.slice(-6)); }
      }
      ok++; last = day;
    } catch {}
    await sleep(400);
  }
  if (ok) { OPT.eDay = today; OPT.eTo = last; }
}
// ---- structural read of the long-dated chain (≥ OPT_LT0 days) ----
// Per stock: delta-weighted open interest of out-of-the-money calls vs puts (who holds upside vs downside exposure), the far
// upside tail (calls ≥ 25 % OTM vs puts ≥ 25 % OTM), the 25-delta risk reversal (call IV − put IV; Xing, Zhang & Zhao 2010:
// steep put skew precedes weak returns), the call − put IV spread at the same strikes near the money (Cremers & Weinbaum 2010),
// and how far-call open interest grew against puts over the last 5 / 20 scanned sessions (same expiries only).
function optLtAdd(LT, sk, atm, x, o, call, K, S0, oi, dl, mny) {
  const iv = o.greeks?.mid_iv != null ? +o.greeks.mid_iv : null;
  if (dl != null && iv > 0 && iv < 5) (call ? sk.c : sk.p).push([Math.abs(dl), iv]);
  if (iv > 0 && iv < 5 && K >= 0.9 * S0 && K <= 1.1 * S0) { const a = atm.get(K) || {}; a[call ? 'c' : 'p'] = iv; a[call ? 'oc' : 'op'] = oi; atm.set(K, a); }
  if (!(mny > 0) || !oi) return;
  const E = LT.e[x.d] || (LT.e[x.d] = [0, 0]), dn = oi * Math.abs(dl ?? (mny > 0.25 ? 0.1 : 0.3)) * 100 * S0;
  if (call) { LT.coi += oi; LT.cdn += dn; E[0] += oi; if (mny >= 0.25) LT.up += oi; if (mny >= 0.1) LT.kc.push({ k: K, e: x.d, oi, dl: dl == null ? null : Math.round(dl * 100) / 100, m: Math.round(mny * 1000) / 10 }); }
  else { LT.poi += oi; LT.pdn += dn; E[1] += oi; if (mny >= 0.25) LT.dn += oi; if (mny >= 0.1) LT.kp.push({ k: K, e: x.d, oi, dl: dl == null ? null : Math.round(dl * 100) / 100, m: Math.round(mny * 1000) / 10 }); }
}
function optIv25(L) { // IV at |delta| 0.25 by linear interpolation between the two nearest deltas
  const a = L.filter((p) => p[0] > 0.02 && p[0] < 0.98).sort((x, y) => x[0] - y[0]);
  for (let i = 1; i < a.length; i++) if (a[i - 1][0] <= 0.25 && a[i][0] >= 0.25) { const [d0, v0] = a[i - 1], [d1, v1] = a[i]; return d1 > d0 ? v0 + (v1 - v0) * (0.25 - d0) / (d1 - d0) : v0; }
  return null;
}
function optLtExp(LT, sk, atm, x) {
  const c = optIv25(sk.c), p = optIv25(sk.p);
  if (c != null && p != null) LT.rr.push([c - p, Math.sqrt(x.dte)]);
  for (const a of atm.values()) if (a.c != null && a.p != null) { const w = (a.oc || 0) + (a.op || 0) + 1; LT.cw[0] += (a.c - a.p) * w; LT.cw[1] += w; }
}
function optLtRow(s, S0, q, LT, local) {
  const r2 = (v, k = 2) => (v == null || !isFinite(v) ? null : Math.round(v * 10 ** k) / 10 ** k);
  const rw = LT.rr.reduce((a, r) => a + r[1], 0), lf = local.filter((f) => f.dte >= OPT_LT0);
  const fl = lf.reduce((a, f) => a + (f.cp === 'C' ? (f.sd === 'sell' ? -1 : 1) : (f.sd === 'sell' ? 1 : -1)) * f.prem * (f.sd === 'mid' ? 0.5 : 1), 0);
  LT.kc.sort((a, b) => b.oi - a.oi); LT.kp.sort((a, b) => b.oi - a.oi);
  return { s, px: r2(S0), ch: q?.change_percentage != null ? r2(+q.change_percentage) : null, ne: LT.ne, coi: LT.coi, poi: LT.poi, cdn: Math.round(LT.cdn), pdn: Math.round(LT.pdn),
    nd: LT.cdn + LT.pdn ? r2((LT.cdn - LT.pdn) / (LT.cdn + LT.pdn), 3) : null, ut: r2(Math.log((LT.up + 50) / (LT.dn + 50)), 3), up: LT.up, dnp: LT.dn,
    rr: rw ? r2(LT.rr.reduce((a, r) => a + r[0] * r[1], 0) / rw * 100, 2) : null, cw: LT.cw[1] ? r2(LT.cw[0] / LT.cw[1] * 100, 2) : null,
    fl: Math.round(fl), kc: LT.kc.slice(0, 6), kp: LT.kp.slice(0, 3), e: LT.e };
}
function optStDays() { try { return fs.readdirSync(path.join(OPT.dir, 'struct')).filter((f) => /^\d{4}-\d\d-\d\d\.json$/.test(f)).sort(); } catch { return []; } }
function optLtScore(L, asof, meta, rows) {
  // history: yesterday's and older files of OI by expiry, so growth compares the same contracts' expiries
  const files = optStDays().filter((f) => f.slice(0, 10) < asof), rd = (f) => { try { return JSON.parse(fs.readFileSync(path.join(OPT.dir, 'struct', f), 'utf8')); } catch { return null; } };
  const H5 = files.length ? rd(files[Math.max(0, files.length - 5)]) : null, H20 = files.length >= 10 ? rd(files[Math.max(0, files.length - 20)]) : null;
  const gOf = (r, H) => { const h = H?.[r.s]; if (!h) return null; let c1 = 0, c0 = 0, p1 = 0, p0 = 0, k = 0; for (const [e, v] of Object.entries(r.e)) if (h[e]) { c1 += v[0]; p1 += v[1]; c0 += h[e][0]; p0 += h[e][1]; k++; } return k ? Math.round((Math.log((c1 + 100) / (c0 + 100)) - Math.log((p1 + 100) / (p0 + 100))) * 1000) / 1000 : null; };
  for (const r of L) { r.g5 = gOf(r, H5); r.g20 = gOf(r, H20); }
  try { fs.mkdirSync(path.join(OPT.dir, 'struct'), { recursive: true }); fs.writeFileSync(path.join(OPT.dir, 'struct', asof + '.json'), JSON.stringify(Object.fromEntries(L.map((r) => [r.s, r.e])))); } catch {}
  for (const f of optStDays().slice(0, -120)) try { fs.unlinkSync(path.join(OPT.dir, 'struct', f)); } catch {}
  // cross-sectional percentile of each part among stocks with a real long-dated book (≥ 1,000 contracts open, ≥ 2 expiries)
  const E = L.filter((r) => r.coi + r.poi >= 1000 && r.ne >= 2), K = ['nd', 'ut', 'rr', 'cw', 'g5', 'g20', 'fl'];
  const pct = {}; for (const k of K) { const v = E.filter((r) => r[k] != null).map((r) => r[k]).sort((a, b) => a - b); pct[k] = v.length >= Math.max(10, E.length / 2) ? v : null; }
  const P = (k, x) => { const v = pct[k]; if (!v || x == null) return null; let lo = 0, hi = 0; for (const y of v) { if (y < x) lo++; if (y <= x) hi++; } return (lo + hi) / 2 / v.length; };
  const fm = new Map(rows.map((r) => [r.s, r]));
  const out = E.map((r) => { const p = {}; let a = 0, n = 0; for (const k of K) { const v = P(k, r[k]); if (v != null) { p[k] = Math.round(v * 100); a += v; n++; } }
    const u = meta.get(r.s) || {}, f = fm.get(r.s);
    return { ...r, e: undefined, n: u.n || '', sec: u.sec || '', mc: u.mc ?? null, er: f?.er ?? (SW.earn.get(r.s) || []).filter((x) => x.d >= asof).sort((x, y) => (x.d < y.d ? -1 : 1))[0]?.d ?? null, p, sc: n >= 3 ? Math.round(a / n * 100) : null };
  }).filter((r) => r.sc != null).sort((a, b) => b.sc - a.sc);
  return { rows: out, gd: [H5 ? files[Math.max(0, files.length - 5)].slice(0, 10) : null, H20 ? files[Math.max(0, files.length - 20)].slice(0, 10) : null], k: K.filter((k) => pct[k]) };
}
// ---- RANKING RECORD (v71, Pau: rank the most bullish and follow them) ----
// ~/.terminal-geomacro/opt/rank.ndjson, append only with a SHA-256 chain, never rewritten:
//   day  once per New York date: the top 20 of the structural score with price, and SPY (first scan of the day wins, so the
//        price is the one known when the ranking was made; at = time of the scan, fin = final or partial volume)
//   in   a stock enters: top 20, score ≥ 70, not in the top 20 of the 10 previous recorded days; score, parts, price, SPY,
//        the three largest far calls (strike, expiry, open interest, % from price) and the next earnings known that day
//   mark its return and SPY's at the first scan ≥ 20, 60, 120 and 250 US business days after entry (the test, frozen once)
// Pau: the aim is the next big swings, trends of months. So each entry also keeps its best and worst price seen at a scan
// since entry (opt/rank_path.json, derived, rebuilt from scans) and how many recorded days it stayed in the top 20.
// The follow-up table (d.trk) is recomputed from it on every scan with today's prices.
const RANK_F = () => path.join(OPT.dir, 'rank.ndjson'), RANK_N = 20, RANK_MIN = 70, RANK_GAP = 10, RANK_H = [20, 60, 120, 250], RANK_X = new Set(['SPY', 'QQQ', 'IWM', 'KRE', 'KBE', 'XLF']);
function rankRead() { try { return fs.readFileSync(RANK_F(), 'utf8').split('\n').filter(Boolean).map((l) => JSON.parse(l)); } catch { return []; } }
function rankAdd(L, rec) {
  const prev = L.length ? L[L.length - 1].h : '', body = { ...rec, n: L.length, tk: Date.now(), prev };
  const h = createHash('sha256').update(prev + JSON.stringify(body)).digest('hex');
  try { fs.appendFileSync(RANK_F(), JSON.stringify({ ...body, h }) + '\n'); L.push({ ...body, h }); } catch (e) { status('Options chains', 'error', 'ranking record: ' + e.message); }
}
const bdays = (a, b) => { let n = 0; const d = new Date(a + 'T12:00:00Z'), e = new Date(b + 'T12:00:00Z'); while (d < e) { d.setUTCDate(d.getUTCDate() + 1); const w = d.getUTCDay(); if (w > 0 && w < 6) n++; } return n; };
function optRank(st, sum, asof, final, spy0) {
  const L = rankRead(), px = new Map(sum.map((r) => [r[0], r[1]])), spy = spy0 > 0 ? +spy0 : null, r4 = (v) => (v == null ? null : Math.round(v * 1e4) / 1e4);
  const R = (st?.rows || []).filter((r) => !RANK_X.has(r.s)), top = R.slice(0, RANK_N);
  if (top.length && !L.some((x) => x.k === 'day' && x.day === asof)) {
    const days = L.filter((x) => x.k === 'day').slice(-RANK_GAP), seen = new Set(days.flatMap((x) => x.top.map((t) => t[0])));
    rankAdd(L, { k: 'day', day: asof, at: Date.now(), fin: !!final, spy, top: top.map((r) => [r.s, r.sc, r.px]) });
    top.forEach((r, i) => { if (r.sc >= RANK_MIN && !seen.has(r.s)) rankAdd(L, { k: 'in', day: asof, s: r.s, rank: i + 1, sc: r.sc, p: r.p, px: r.px, spy, nm: r.n || '', sec: r.sec || '', kc: (r.kc || []).slice(0, 3).map((k) => [k.k, k.e, k.oi, k.m]), er: r.er || null }); });
  }
  // marks: frozen returns at 20 / 60 / 120 business days
  const ins = L.filter((x) => x.k === 'in'), marks = L.filter((x) => x.k === 'mark'), has = new Set(marks.map((m) => m.ref + '|' + m.hz));
  for (const e of ins) for (const hz of RANK_H) { const p1 = px.get(e.s); if (has.has(e.h + '|' + hz) || p1 == null || !e.px || bdays(e.day, asof) < hz) continue;
    const r = p1 / e.px - 1, rs = spy && e.spy ? spy / e.spy - 1 : null; rankAdd(L, { k: 'mark', ref: e.h, s: e.s, hz, day: asof, px: p1, spy, r: r4(r), rs: r4(rs), ex: rs == null ? null : r4(r - rs) }); has.add(e.h + '|' + hz); }
  const M = new Map(); for (const m of L.filter((x) => x.k === 'mark')) M.set(m.ref + '|' + m.hz, m);
  let PTH = {}; try { PTH = JSON.parse(fs.readFileSync(path.join(OPT.dir, 'rank_path.json'), 'utf8')); } catch {}
  for (const e of ins) { const p1 = px.get(e.s), k = e.h.slice(0, 16), q = PTH[k] || (PTH[k] = { hi: e.px, hd: e.day, lo: e.px, ld: e.day }); if (p1 == null) continue; if (p1 > q.hi) { q.hi = p1; q.hd = asof; } if (p1 < q.lo) { q.lo = p1; q.ld = asof; } }
  try { fs.writeFileSync(path.join(OPT.dir, 'rank_path.json'), JSON.stringify(PTH)); } catch {}
  const DL = L.filter((x) => x.k === 'day');
  const now = new Map(R.map((r, i) => [r.s, { sc: r.sc, rk: i + 1 }]));
  const rows = ins.slice(-300).map((e) => { const p1 = px.get(e.s), r = p1 != null && e.px ? p1 / e.px - 1 : null, rs = spy && e.spy ? spy / e.spy - 1 : null;
    return { s: e.s, nm: e.nm, sec: e.sec, day: e.day, rank: e.rank, sc: e.sc, px0: e.px, px: p1 ?? null, r: r4(r), rs: r4(rs), ex: r == null || rs == null ? null : r4(r - rs), bd: bdays(e.day, asof), kc: e.kc, er: e.er, now: now.get(e.s) || null,
      m: Object.fromEntries(RANK_H.map((hz) => [hz, M.get(e.h + '|' + hz)?.ex ?? null])), h: e.h.slice(0, 12),
      mx: PTH[e.h.slice(0, 16)] && e.px ? r4(PTH[e.h.slice(0, 16)].hi / e.px - 1) : null, mxd: PTH[e.h.slice(0, 16)]?.hd || null, dd: PTH[e.h.slice(0, 16)] && e.px ? r4(PTH[e.h.slice(0, 16)].lo / e.px - 1) : null,
      ind: DL.filter((x) => x.day >= e.day && x.top.some((t) => t[0] === e.s)).length, nd: DL.filter((x) => x.day >= e.day).length }; }).reverse();
  const agg = RANK_H.map((hz) => { const v = rows.map((x) => x.m[hz]).filter((x) => x != null); return { hz, n: v.length, ex: v.length ? r4(v.reduce((a, b) => a + b, 0) / v.length) : null, hit: v.length ? Math.round(v.filter((x) => x > 0).length / v.length * 100) : null }; });
  const days = DL, old = rows.filter((x) => x.bd >= 60), big = { n: old.length, b50: old.filter((x) => x.mx >= 0.5).length, b25: old.filter((x) => x.mx >= 0.25).length, all50: rows.filter((x) => x.mx >= 0.5).length };
  return { rows, agg, big, days: days.length, since: days[0]?.day || null, last: days.slice(-1)[0] ? { day: days.slice(-1)[0].day, top: days.slice(-1)[0].top } : null, n: L.length, head: L.length ? L[L.length - 1].h.slice(0, 12) : null };
}
async function optScan(why) {
  if (OPT.busy) return;
  const okT = CFG.tradierKey && !OPT.tBad, okA = CFG.alpacaKey && CFG.alpacaSecret && !OPT.aBad, want = String(CFG.optSrc || '').toLowerCase();
  const src = want === 'alpaca' && okA ? 'alpaca' : want === 'cboe' ? 'cboe' : okT ? 'tradier' : okA ? 'alpaca' : 'cboe';
  OPT.busy = true; const t0 = Date.now(), c0 = OPT.calls, e = etNow(), asof = e.d, final = !e.wk || e.hm >= 16 * 60 + 15 || e.hm < 9 * 60 + 30;
  try {
    const N = Math.max(20, Math.min(600, +CFG.optN || OPT_N));
    const extra = String(CFG.optExtra || '').toUpperCase().split(/[\s,;]+/).filter((s) => /^[A-Z]{1,5}(-[A-Z])?$/.test(s));
    // banks (v68): the bank ETFs and the 40 largest listed US bank groups, so Sectors › BANKS can read their options
    if (CFG.optBanks !== false) extra.push('KRE', 'KBE', 'XLF', ...BK.list.slice(0, 40).map((b) => b.t).filter((t) => /^[A-Z]{1,5}$/.test(t)));
    const meta = new Map((SW.univ || []).map((u) => [u.s, u]));
    const syms = [...new Set([...extra, ...(SW.univ ? SW.univ.slice(0, N).map((u) => u.s) : OPT_FALLBACK)])].slice(0, N + extra.length);
    // underlying quotes, 150 per request (Tradier only; Cboe's chain carries its own underlying)
    const Q = new Map();
    const qs = syms.includes('SPY') ? syms : [...syms, 'SPY']; // SPY = benchmark price for the ranking record (optRank)
    if (src === 'alpaca') for (let i = 0; i < qs.length; i += 100) {
      const j = await alpaca(`${ALP_DATA}/v2/stocks/snapshots?symbols=${encodeURIComponent(qs.slice(i, i + 100).map((s) => s.replace('-', '.')).join(','))}&feed=iex`);
      for (const [k, v] of Object.entries(j || {})) { const last = +(v?.latestTrade?.p || v?.dailyBar?.c || 0), pc = +(v?.prevDailyBar?.c || 0); if (last > 0) Q.set(k.replace('.', '-'), { last, change_percentage: pc ? (last / pc - 1) * 100 : null, average_volume: null, description: '' }); }
    }
    for (let i = 0; src === 'tradier' && i < qs.length; i += 150) {
      const j = await tradier('markets/quotes', 'symbols=' + encodeURIComponent(qs.slice(i, i + 150).map((s) => s.replace('-', '.')).join(',')) + '&greeks=false');
      for (const q of optArr(j?.quotes?.quote)) if (q?.symbol && q.last > 0) Q.set(String(q.symbol).replace('.', '-'), q);
    }
    const days = optDays(), prevF = days.filter((f) => f.slice(0, 10) < asof).pop(), prev = prevF ? optReadDay(prevF) : null;
    const hist = days.filter((f) => f.slice(0, 10) < asof).slice(-20).map(optReadDay).filter(Boolean);
    const prevMap = new Map((prev?.flag || []).map((f) => [f.o, f]));
    const flags = [], base = {}, sum = [], conf = [], ltAll = []; let bad = 0, done = 0;
    for (const s of syms) {
      let q = Q.get(s); if (src !== 'cboe' && !q) { bad++; continue; }
      const ts = s.replace('-', '.');
      try {
        let E, byE = null;
        if (src === 'tradier') E = optPickExp(optArr((await tradier(`markets/options/expirations?symbol=${encodeURIComponent(ts)}&includeAllRoots=true&strikes=false`))?.expirations?.date), asof);
        else if (src === 'alpaca') { byE = await optAlpaca(ts, asof); E = optPickExp([...byE.keys()].sort(), asof); }
        else { const c = await optCboe(ts); q = c.q; byE = c.byE; E = optPickExp([...byE.keys()].sort(), asof); }
        const S0 = +q.last; if (!(S0 > 0)) throw new Error('no price');
        let cv = 0, pv = 0, far = 0, cp = 0, pp = 0; const local = [];
        const LT = { e: {}, cdn: 0, pdn: 0, coi: 0, poi: 0, up: 0, dn: 0, rr: [], cw: [0, 0], kc: [], kp: [], ne: 0 };
        for (const x of E) {
          const ch = byE ? byE.get(x.d) : optArr((await tradier(`markets/options/chains?symbol=${encodeURIComponent(ts)}&expiration=${x.d}&greeks=true`))?.options?.option);
          const farVols = [], lt = x.dte >= OPT_LT0, sk = { c: [], p: [] }, atm = new Map();
          if (lt) LT.ne++;
          for (const o of ch) {
            const v = +o.volume || 0, oi = +o.open_interest || 0, K = +o.strike, call = o.option_type === 'call';
            if (call) cv += v; else pv += v;
            const bid = +o.bid || 0, ask = +o.ask || 0, last = +o.last || 0, mid = bid > 0 && ask > bid ? (bid + ask) / 2 : last, px = last > 0 ? last : mid;
            if (call) cp += v * px * 100; else pp += v * px * 100;
            if (prevMap.has(o.symbol)) { const p = prevMap.get(o.symbol); conf.push({ o: o.symbol, s, d: prev.asof, v: p.v, oi0: p.oi, oi1: oi, add: oi - p.oi, r: p.v ? Math.round((oi - p.oi) / p.v * 100) / 100 : null, sd: p.sd, cp: p.cp, k: p.k, e: p.e, prem: p.prem }); }
            const mny = call ? K / S0 - 1 : 1 - K / S0, dl = o.greeks?.delta != null ? +o.greeks.delta : null;
            if (lt) optLtAdd(LT, sk, atm, x, o, call, K, S0, oi, dl, mny);
            if (!(mny >= 0.07) || (dl != null && Math.abs(dl) > 0.25)) continue;
            if (v > 0) farVols.push(v);
            far += v;
            const prem = v * px * 100;
            if (v < 200 || prem < 5e4 || v < oi) continue;
            let sd = 'mid'; if (bid > 0 && ask > bid && last > 0) { const a = (last - bid) / (ask - bid); sd = a >= 0.6 ? 'buy' : a <= 0.4 ? 'sell' : 'mid'; }
            local.push({ o: o.symbol, s, cp: call ? 'C' : 'P', k: K, e: x.d, dte: x.dte, v, oi, px: Math.round(px * 100) / 100, bid, ask, prem: Math.round(prem), mny: Math.round(mny * 1000) / 10, dl: dl == null ? null : Math.round(dl * 1000) / 1000, iv: o.greeks?.mid_iv != null ? Math.round(o.greeks.mid_iv * 1000) / 10 : null, sd, vo: Math.round(v / Math.max(oi, 1) * 10) / 10 });
          }
          const m = med(farVols); for (const f of local) if (f.e === x.d && f.rel == null) f.rel = m ? Math.round(f.v / m * 10) / 10 : null;
          if (lt) optLtExp(LT, sk, atm, x);
        }
        if (LT.ne) ltAll.push(optLtRow(s, S0, q, LT, local));
        const hb = hist.map((h) => h.base?.[s]).filter((x) => x != null), hm = hb.length >= 5 ? med(hb) : 0;
        base[s] = far;
        for (const f of local) {
          const ivp = prev?.iv?.[f.o]; f.div = ivp != null && f.iv != null ? Math.round((f.iv - ivp) * 10) / 10 : null;
          f.sc = Math.round((1 + Math.log10(f.prem / 5e4)) * Math.sqrt(Math.min(f.vo, 20)) * (f.sd === 'buy' ? 1.25 : f.sd === 'sell' ? 0.8 : 1) * (1 + 0.15 * Math.log2(Math.max(f.rel || 1, 1))) * 100) / 100;
          flags.push(f);
        }
        sum.push([s, Math.round(S0 * 100) / 100, q.change_percentage != null ? Math.round(q.change_percentage * 100) / 100 : null, cv, pv, Math.round(cp), Math.round(pp), far, hm ? Math.round(far / hm * 10) / 10 : null, q.average_volume ? Math.round(q.average_volume * S0) : meta.get(s)?.dv ?? null]);
        done++;
      } catch (er) { if (er.fatal) throw er; bad++; if (src === 'cboe' && /HTTP 403/.test(er.message) && !done && bad >= 5) throw new Error('Cboe refuses (403) · ' + er.message); }
      if (done % 25 === 0) status('Options chains', 'ok', `scanning ${done}/${syms.length} · ${OPT.calls - c0} requests`);
    }
    // companies
    const by = new Map(); for (const f of flags) { if (!by.has(f.s)) by.set(f.s, []); by.get(f.s).push(f); }
    const sm = new Map(sum.map((r) => [r[0], r]));
    const rows = [...by.entries()].map(([s, L]) => {
      L.sort((a, b) => b.sc - a.sc); const g = (cp, sd) => L.filter((f) => f.cp === cp && f.sd === sd).reduce((a, f) => a + f.prem, 0);
      const cb = g('C', 'buy'), pb = g('P', 'buy'), cs = g('C', 'sell'), ps = g('P', 'sell'), tot = L.reduce((a, f) => a + f.prem, 0), r = sm.get(s), u = meta.get(s) || {};
      const net = cb + ps - pb - cs, dv = r?.[9];
      return { s, n: u.n || Q.get(s)?.description || '', sec: u.sec || '', mc: u.mc ?? null, px: r?.[1], ch: r?.[2], k: L.length, tot, cb, pb, cs, ps, dir: tot ? Math.round(net / tot * 100) / 100 : 0, pdv: dv ? Math.round(tot / dv * 10000) / 100 : null, fx: r?.[8] ?? null, sc: Math.round(L.slice(0, 3).reduce((a, f) => a + f.sc, 0) * 100) / 100, top: L.slice(0, 8), er: null };
    }).sort((a, b) => b.sc - a.sc);
    // known catalysts for the flagged companies (Tradier corporate calendar, beta; one request each, top 40)
    for (const r of rows.slice(0, src === 'tradier' ? 40 : 0)) {
      try {
        const j = await tradier(`beta/markets/fundamentals/calendars?symbols=${encodeURIComponent(r.s.replace('-', '.'))}`);
        const ev = optArr(j).flatMap((x) => optArr(x?.results)).flatMap((x) => optArr(x?.tables?.corporate_calendars)).map((c) => ({ d: String(c.begin_date_time || '').slice(0, 10), ev: String(c.event || '').slice(0, 60), ty: c.event_type }))
          .filter((c) => c.d >= asof && /earn|result|report/i.test(c.ev)).sort((a, b) => (a.d < b.d ? -1 : 1));
        if (ev[0]) r.er = ev[0].d;
      } catch (er) { if (er.fatal) break; }
    }
    try { await optEarn(); } catch {}
    for (const r of rows) if (!r.er) { const a = (SW.earn.get(r.s) || []).filter((x) => x.d >= asof).sort((x, y) => (x.d < y.d ? -1 : 1)); if (a[0]) r.er = a[0].d; }
    conf.sort((a, b) => (b.prem || 0) - (a.prem || 0));
    const st = optLtScore(ltAll, asof, meta, rows);
    const trk = optRank(st, sum, asof, final, Q.get('SPY')?.last ?? sum.find((r) => r[0] === 'SPY')?.[1] ?? null);
    const d = { asof, at: Date.now(), final, why, n: done, bad, req: OPT.calls - c0, secs: Math.round((Date.now() - t0) / 1000), rule: { dte: [OPT_DTE0, OPT_LT1], mny: 7, dl: 0.25, v: 200, prem: 5e4 }, rows, conf: conf.slice(0, 200), sum, st, trk, lt: { dte: [OPT_LT0, OPT_LT1], n: ltAll.length, gd: st.gd }, eTo: OPT.eTo || null, src: src === 'alpaca' ? 'Alpaca (OPRA indicative)' : src === 'tradier' ? 'Tradier' : 'Cboe (15-min delayed)' };
    try { fs.mkdirSync(path.join(OPT.dir, 'days'), { recursive: true }); } catch {}
    const iv = {}; for (const f of flags) if (f.iv != null) iv[f.o] = f.iv;
    try { fs.writeFileSync(path.join(OPT.dir, 'days', asof + '.json'), JSON.stringify({ asof, at: d.at, final, flag: flags.map(({ o, s, cp, k, e, v, oi, sd, prem }) => ({ o, s, cp, k, e, v, oi, sd, prem })), iv, base })); } catch {}
    for (const f of optDays().slice(0, -90)) try { fs.unlinkSync(path.join(OPT.dir, 'days', f)); } catch {}
    try { fs.writeFileSync(path.join(OPT.dir, 'last.json'), JSON.stringify(d)); } catch {}
    OPT.d = d; OPT.at = d.at; OPT.err = null;
    out({ t: 'opt', ...d });
    status('Options chains', bad > syms.length / 3 ? 'error' : 'ok', `${d.src} · ${done} stocks · ${rows.length} with unusual far strikes · ${d.req} requests in ${Math.round(d.secs / 60)} min${final ? '' : ' · partial session'}` + (bad ? ` · ${bad} failing` : ''));
  } catch (er) { OPT.err = er.message; if (er.fatal && src !== 'cboe') { OPT[src === 'alpaca' ? 'aBad' : 'tBad'] = true; status('Options chains', 'error', (src === 'alpaca' ? 'Alpaca keys' : 'Tradier token') + ' rejected (' + er.message.slice(0, 60) + ') · next scan uses the next source'); OPT.at = Date.now() - 15 * 60000; } else status('Options chains', 'error', er.message); }
  finally { OPT.busy = false; }
}
function startOpt() {
  try { fs.mkdirSync(path.join(OPT.dir, 'days'), { recursive: true }); } catch {}
  try { const d = JSON.parse(fs.readFileSync(path.join(OPT.dir, 'last.json'), 'utf8')); if (d?.rows) { OPT.d = d; OPT.at = d.at; out({ t: 'opt', ...d, cached: true }); } } catch {}
  const next = () => (OPT.d ? 'last scan ' + OPT.d.asof : 'first scan at ' + (CFG.optRunET || '14:00') + ' New York');
  // one request at start so a bad key shows in Sources at once; Tradier first (Pau, 1 Jan 2027), then Alpaca, then Cboe
  const alpChk = () => setTimeout(() => alpaca(`${ALP_DATA}/v2/stocks/snapshots?symbols=SPY&feed=iex`).then(() => status('Options chains', 'ok', 'Alpaca keys ✓ · ' + next()))
    .catch((e) => { if (e.fatal) OPT.aBad = true; status('Options chains', 'error', (e.fatal ? 'Alpaca keys rejected · falls back to Cboe · ' : e.message + ' · ') + next()); }), 15000);
  if (CFG.tradierKey && String(CFG.optSrc || '').toLowerCase() !== 'alpaca') setTimeout(() => tradier('markets/clock').then((j) => status('Options chains', 'ok', `Tradier token ✓ · market ${j?.clock?.state || '?'} · ` + next()))
    .catch((e) => { if (e.fatal) { OPT.tBad = true; if (CFG.alpacaKey && CFG.alpacaSecret) return alpChk(); } status('Options chains', e.fatal ? 'ok' : 'error', (e.fatal ? 'Tradier token rejected · using ' + (CFG.alpacaKey && CFG.alpacaSecret ? 'Alpaca' : 'Cboe (15-min delayed)') + ' · ' : e.message + ' · ') + next()); }), 20000);
  else if (CFG.alpacaKey && CFG.alpacaSecret) alpChk();
  else status('Options chains', 'ok', 'Cboe (15-min delayed, no key) · ' + next());
  const [h0, m0] = String(CFG.optRunET || '14:00').split(':').map(Number), mid = (h0 || 14) * 60 + (m0 || 0);
  const due = () => { if (OPT.busy) return null; const e = etNow(); if (!e.wk) return null; const d = OPT.d, age = Date.now() - OPT.at;
    if (e.hm >= 16 * 60 + 15 && (!d || d.asof < e.d || !d.final) && age > 20 * 60000) return 'close';
    if (e.hm >= mid && e.hm < 16 * 60 && (!d || d.asof < e.d || (d.why === 'manual' && age > 60 * 60000)) && age > 20 * 60000) return 'session';
    return null; };
  const tick = () => { const w = due(); if (w) optScan(w); };
  setTimeout(tick, 90000); setInterval(tick, 5 * 60000);
}
/* ---------- LIVE QUOTES for the Charts watchlist (Yahoo, on request, at most every 45 s): US yields, Treasury futures, dollar, volatility ---------- */
const YQ_SYMS = ['^IRX', '2YY=F', '5YY=F', '10Y=F', '30Y=F', '^TNX', '^FVX', '^TYX', 'ZT=F', 'ZF=F', 'ZN=F', 'ZB=F', 'DX-Y.NYB', '^VIX', '^MOVE'];
const YQ = { q: {}, at: 0, busy: false };
async function yqLoad() {
  if (YQ.busy || Date.now() - YQ.at < 45000) { if (YQ.at) out({ t: 'yq', at: YQ.at, q: YQ.q }); return; }
  YQ.busy = true;
  try {
    for (const s of YQ_SYMS) {
      try {
        const j = await getJSON(`https://query1.finance.yahoo.com/v8/finance/chart/${encodeURIComponent(s)}?range=1d&interval=5m&includePrePost=true`, { headers: UA });
        const r = j?.chart?.result?.[0], m = r?.meta;
        if (m?.regularMarketPrice) {
          const cl = (r.indicators?.quote?.[0]?.close || []).filter((v) => v != null && isFinite(v)), k = Math.max(1, Math.floor(cl.length / 40));
          YQ.q[s] = { px: m.regularMarketPrice, pc: m.chartPreviousClose ?? m.previousClose ?? null, t: (m.regularMarketTime || 0) * 1000, sp: cl.filter((_, i) => i % k === 0).map((v) => Math.round(v * 1e4) / 1e4) };
        }
      } catch {}
      await sleep(120);
    }
    YQ.at = Date.now(); out({ t: 'yq', at: YQ.at, q: YQ.q });
    status('Live quotes (Yahoo)', Object.keys(YQ.q).length ? 'ok' : 'error', `${Object.keys(YQ.q).length}/${YQ_SYMS.length} quotes`);
  } finally { YQ.busy = false; }
}

/* ---------- SECTORES: histórico mensual largo (desde 1998) con dividendos, y valoración (P/E) ---------- */
const FX_M = ['EURUSD=X', 'JPY=X', 'GBPUSD=X', 'AUDUSD=X', 'NZDUSD=X', 'CAD=X', 'CHF=X', 'CNH=X', 'MXN=X', 'DX-Y.NYB', 'GC=F'];
const SECT_SYMS = ['SPY', 'XLK', 'XLF', 'XLV', 'XLY', 'XLP', 'XLE', 'XLI', 'XLB', 'XLU', 'XLRE', 'XLC', '^TNX'];
async function yahooMonthly(sym) {
  const u = `https://query1.finance.yahoo.com/v8/finance/chart/${encodeURIComponent(sym)}?range=max&interval=1mo&events=div`;
  const j = await getJSON(u, { headers: UA });
  const r = j?.chart?.result?.[0]; if (!r?.timestamp) throw new Error('no data');
  const ad = r.indicators?.adjclose?.[0]?.adjclose || [], cl = r.indicators?.quote?.[0]?.close || [];
  const m = []; r.timestamp.forEach((t, i) => { const a = ad[i] ?? cl[i], c = cl[i]; if (a != null && c != null) m.push([new Date(t * 1000).toISOString().slice(0, 7), Math.round(a * 1e4) / 1e4, Math.round(c * 1e4) / 1e4]); });
  const dv = Object.values(r.events?.dividends || {}).map((d) => [new Date(d.date * 1000).toISOString().slice(0, 10), d.amount]).sort();
  return { m, dv };
}
const YC = { cookie: '', crumb: '', at: 0 };
async function yahooCrumb() {
  if (YC.crumb && Date.now() - YC.at < 6 * 3600e3) return YC;
  const r = await fetch('https://fc.yahoo.com', { headers: UA, redirect: 'manual', signal: AbortSignal.timeout(15000) }).catch(() => null);
  const sc = r?.headers?.getSetCookie ? r.headers.getSetCookie() : [r?.headers?.get('set-cookie')].filter(Boolean);
  YC.cookie = sc.map((c) => c.split(';')[0]).join('; ');
  YC.crumb = (await getText('https://query1.finance.yahoo.com/v1/test/getcrumb', { headers: { ...UA, Cookie: YC.cookie } })).trim();
  YC.at = Date.now(); return YC;
}
const PEFILE = path.join(DIR, 'pe-hist.json');
let PEH = {}; try { PEH = JSON.parse(fs.readFileSync(PEFILE, 'utf8')); } catch {}
async function sectLoad() {
  const prevS = sectLoad.last || { m: {}, dv: {}, pe: {} }; const out2 = { m: { ...prevS.m }, dv: { ...prevS.dv }, pe: { ...prevS.pe }, peh: PEH }; let bad = [];
  for (const s of SECT_SYMS) { try { const x = await yahooMonthly(s); out2.m[s] = x.m; out2.dv[s] = x.dv; } catch { bad.push(s); } await sleep(300); }
  for (const s of FX_M) { try { const x = await yahooMonthly(s); out2.m[s] = x.m; } catch {} await sleep(300); }
  try {
    const c = await yahooCrumb(); const day = new Date().toISOString().slice(0, 10);
    for (const s of SECT_SYMS.filter((x) => !x.startsWith('^'))) {
      try {
        const j = await getJSON(`https://query1.finance.yahoo.com/v10/finance/quoteSummary/${s}?modules=summaryDetail&crumb=${encodeURIComponent(c.crumb)}`, { headers: { ...UA, Cookie: c.cookie } });
        const sd = j?.quoteSummary?.result?.[0]?.summaryDetail; const pe = sd?.trailingPE?.raw, y = sd?.yield?.raw ?? sd?.trailingAnnualDividendYield?.raw;
        out2.pe[s] = { pe, y: y != null ? y * 100 : null };
        if (pe) { const h = (PEH[s] ||= []); if (!h.length || h[h.length - 1][0] !== day) h.push([day, Math.round(pe * 100) / 100]); else h[h.length - 1][1] = Math.round(pe * 100) / 100; }
      } catch {}
      await sleep(250);
    }
    try { fs.writeFileSync(PEFILE, JSON.stringify(PEH)); } catch {}
  } catch (e) { bad.push('P/E (' + e.message + ')'); }
  sectLoad.last = out2; out({ t: 'sect', at: Date.now(), ...out2 });
  status('Sectores (Yahoo)', bad.length > 4 ? 'error' : 'ok', `${SECT_SYMS.length - bad.length}/${SECT_SYMS.length} monthly histories` + (Object.keys(out2.pe).length ? ` · P/E de ${Object.keys(out2.pe).length} ETF` : '') + (bad.length ? ' · failing ' + bad.slice(0, 4).join(', ') : ''));
}



/* ---------- HEDGE TEAM (v66): append-only, hash-chained paper record of Brain's agent desk (decisions, fills, memos).
   The page decides (it reads NETWORK); the engine only stores. One line per record in ~/.terminal-geomacro/hedge.ndjson,
   h = sha256(prev h + JSON of the record without h). Never rewritten: a decision is added once per day, a fill or memo once per decision. */
const HEDGE_F = path.join(DIR, 'hedge.ndjson');
function hedgeRead() { try { return fs.readFileSync(HEDGE_F, 'utf8').split('\n').filter(Boolean).map((l) => { try { return JSON.parse(l); } catch { return null; } }).filter(Boolean); } catch { return []; } }
function hedgeAdd(rec) {
  const L = hedgeRead(); const k = String(rec.k || '');
  if (!/^(dec|fill|memo)$/.test(k)) return L;
  if (L.some((x) => x.k === k && (k === 'dec' ? x.day === rec.day : x.ref === rec.ref))) return L;   // idempotent
  const prev = L.length ? L[L.length - 1].h : '';
  const { h: _h, n: _n, tk: _t, prev: _p, ...r } = rec;
  const body = { ...r, n: L.length, tk: Date.now(), prev };
  const h = createHash('sha256').update(prev + JSON.stringify(body)).digest('hex');
  try { fs.mkdirSync(DIR, { recursive: true }); fs.appendFileSync(HEDGE_F, JSON.stringify({ ...body, h }) + '\n'); L.push({ ...body, h }); } catch (e) { status('Hedge team', 'error', e.message); }
  return L;
}

/* ---------- CHAT: free models for the terminal's ASK panel (SOKO uses Gemini; Groq, local Ollama and custom OpenAI-compatible APIs stay available). Keys stay in config.json on this PC ---------- */
const LLMC = new Map();
const LLMP = { groq: ['https://api.groq.com/openai/v1', 'groqKey', 'groqModel', 'openai/gpt-oss-120b'], gemini: ['https://generativelanguage.googleapis.com/v1beta/openai', 'geminiKey', 'geminiModel', 'gemini-4-hydrogen', ['gemini-3.8-flash', 'gemini-3.6-flash', 'gemini-3.5-flash-lite']], custom: [null, 'llmKey', 'llmModel', ''] };
async function llmChat(c) {
  const send = (o) => out({ t: 'llm', id: c.id, ...o });
  try {
    let url, body, kind; const headers = { 'Content-Type': 'application/json' };
    if (c.prov === 'local') {
      let model = CFG.chatModel || OLLAMA;
      if (!model) { try { const j = await getJSON('http://127.0.0.1:11434/api/tags', { timeout: 4000 }); const ms = (j.models || []).map((m) => m.name); model = ms.find((m) => /qwen|llama|gemma|mistral|phi|deepseek/i.test(m)) || ms[0]; } catch {} }
      if (!model) throw new Error('Ollama is not running or has no model. Install Ollama and run, for example: ollama pull qwen2.5:7b');
      url = 'http://127.0.0.1:11434/api/chat'; body = { model, messages: c.messages, stream: true, options: { num_ctx: 16384, temperature: 0.3 } }; kind = 'ollama';
    } else {
      const P = LLMP[c.prov]; if (!P) throw new Error('Unknown provider ' + c.prov);
      const base = (P[0] || CFG.llmBase || '').replace(/\/$/, ''), key = CFG[P[1]], model = (c.prov === 'gemini' && /^[\w.-]{3,60}$/.test(c.model || '') && c.model) || CFG[P[2]] || P[3];
      if (!base || !key || !model) throw new Error('Missing ' + (!key ? 'API key' : !model ? 'model' : 'base URL') + ' for ' + c.prov + ': add it in Sources and keys, then save.');
      url = base + '/chat/completions'; headers.Authorization = 'Bearer ' + key; body = { model, messages: c.messages, stream: true, temperature: 0.3, max_tokens: c.maxTokens || 1400 }; if (/gpt-oss/.test(model)) body.reasoning_effort = 'low';
      // Gemini thinks before it answers and the thinking counts as output: give it room, medium effort (enough to reason, keeps the free quota)
      if (c.prov === 'gemini') { body.max_tokens = Math.max(body.max_tokens, 12000); body.reasoning_effort = 'medium'; delete body.temperature; }
      kind = 'oai';
    }
    const ctl = new AbortController(); LLMC.set(c.id, ctl); const to = setTimeout(() => ctl.abort(), 180000);
    let r = await fetch(url, { method: 'POST', headers, body: JSON.stringify(body), signal: ctl.signal });
    if (!r.ok && kind === 'oai' && (r.status === 404 || r.status === 400)) {
      // the configured model is gone or not enabled for this key: ask the provider which models this key can use and retry with the best one
      const t0 = await r.text().catch(() => '');
      if (/model/i.test(t0)) {
        let ids = [];
        try { const lr = await fetch(url.replace(/\/chat\/completions$/, '/models'), { headers }); const lj = await lr.json(); ids = (lj.data || lj.models || []).map((m) => String(m.id || m.name || '').replace(/^models\//, '')).filter(Boolean); } catch {}
        const chat = ids.filter((m) => !/whisper|tts|guard|embed|vision-preview|audio|image|moderation|distil/i.test(m));
        const pref = [/gpt-oss-120b/, /llama-4-maverick/, /llama-3\.3-70b/, /qwen3-32b|qwen-?3/, /kimi|deepseek/, /llama-4-scout/, /gemini-4/, /gemini-.*flash(?!-lite)/, /gemini/, /gpt-oss-20b/, /70b/, /.*/];
        const pick = pref.map((rx) => chat.find((m) => rx.test(m))).find(Boolean);
        if (!pick) throw new Error('HTTP ' + r.status + ' · model not available and the model list could not be read · ' + t0.replace(/\s+/g, ' ').slice(0, 200));
        body.model = pick; r = await fetch(url, { method: 'POST', headers, body: JSON.stringify(body), signal: ctl.signal });
        if (r.ok) send({ note: 'Model changed to ' + pick + ' (the configured one is not available for this key). Available: ' + chat.slice(0, 12).join(', ') });
      } else { throw new Error('HTTP ' + r.status + ' · ' + t0.replace(/\s+/g, ' ').slice(0, 300)); }
    }
    // Gemini free tier: when the model's quota (per minute or per day) runs out or it is overloaded (503/500), go down the list of lighter free models instead of waiting
    if ((r.status === 429 || r.status === 503 || r.status === 500) && c.prov === 'gemini') {
      for (const fb of (LLMP.gemini[4] || []).filter((m) => m !== body.model)) {
        const t0 = await r.text().catch(() => ''); body.model = fb;
        r = await fetch(url, { method: 'POST', headers, body: JSON.stringify(body), signal: ctl.signal });
        if (r.ok) { send({ note: (/high demand|overloaded|UNAVAILABLE/i.test(t0) ? 'The chosen model is overloaded' : 'Free quota of the chosen model used up' + (/day/i.test(t0) ? ' for today' : '')) + ': answering with ' + fb }); break; }
        if (![429, 503, 500, 404].includes(r.status)) break;
      }
    }
    if (r.status === 429) { const t = await r.text().catch(() => ''); const w = Math.min(40, Math.ceil(+((/try again in ([\d.]+)s/i.exec(t) || [])[1] || 12)) + 1); send({ note: 'Free-tier rate limit: retrying in ' + w + ' s' }); send({ text: '⏳ Free-tier limit reached: retrying in ' + w + ' s…' }); await sleep(w * 1000); r = await fetch(url, { method: 'POST', headers, body: JSON.stringify(body), signal: ctl.signal }); }
    if (!r.ok) { const t = await r.text().catch(() => ''); throw new Error('HTTP ' + r.status + ' · ' + t.replace(/\s+/g, ' ').slice(0, 300)); }
    const rd = r.body.getReader(), dec = new TextDecoder(); let buf = '', text = '', last = 0;
    for (;;) {
      const { done, value } = await rd.read(); if (done) break; buf += dec.decode(value, { stream: true }); let i;
      while ((i = buf.indexOf('\n')) >= 0) {
        let line = buf.slice(0, i).trim(); buf = buf.slice(i + 1); if (!line) continue;
        if (kind === 'oai') { if (!line.startsWith('data:')) continue; line = line.slice(5).trim(); if (line === '[DONE]') continue; }
        let j; try { j = JSON.parse(line); } catch { continue; }
        if (j.error) throw new Error(j.error.message || String(j.error));
        const d = kind === 'ollama' ? j.message?.content : j.choices?.[0]?.delta?.content; if (d) text += d;
      }
      if (Date.now() - last > 120) { last = Date.now(); send({ text }); }
    }
    clearTimeout(to); send({ text, done: true, model: body.model });
  } catch (e) { send({ err: e.name === 'AbortError' ? 'stopped' : String(e.message || e), done: true }); } finally { LLMC.delete(c.id); }
}

/* ---------- CRIPTO: flujo por exchange (CVD), liquidaciones agregadas, muros del libro y carteras buenas de Hyperliquid ---------- */
const CF_COINS = ['BTC', 'ETH', 'SOL'];
const CF = { m: {}, liq: {}, liqv: {}, walls: {}, hm: {}, big: {}, hloi: {}, xoi: {}, hlml: {}, sel: 'BTC' };   // liqv[coin][venue] = Map(minute -> [longUSD, shortUSD, long px·usd, short px·usd]); hloi[coin] = [[minute, oiUSD]] Hyperliquid, own 1-minute record
   // hm[coin] = [[minute, mid, [[px, bidUSD, askUSD]...]]] book heatmap, 24 h; big[coin] = large liquidations with price   // m[coin][venue] = Map(minuto -> [compraUSD, ventaUSD]); liq[coin] = Map(minuto -> [largosUSD, cortosUSD])
const cfMin = (t) => Math.floor(t / 60000) * 60000;
function cfAdd(coin, venue, t, usd, buy) {
  if (!CF_COINS.includes(coin)) return;
  const v = ((CF.m[coin] ||= {})[venue] ||= new Map()); const k = cfMin(t); const a = v.get(k) || [0, 0]; a[buy ? 0 : 1] += usd; v.set(k, a);
}
function cfLiq(coin, t, usd, longLiq, px, venue) { if (!CF_COINS.includes(coin) || !(usd > 0)) return; const k = cfMin(t);
  for (const v of [(CF.liq[coin] ||= new Map()), ((CF.liqv[coin] ||= {})[venue || '?'] ||= new Map())]) { const a = v.get(k) || [0, 0, 0, 0]; a[longLiq ? 0 : 1] += usd; if (px > 0) a[longLiq ? 2 : 3] += usd * px; v.set(k, a); }
  if (usd >= 50000 && px > 0) { const b = (CF.big[coin] ||= []); b.push([t, Math.round(usd), +px, longLiq ? 1 : 0, venue || '']); if (b.length > 400) b.splice(0, b.length - 400); } }
function cfPrune() { const lim = Date.now() - 3 * 864e5; for (const c in CF.m) for (const v in CF.m[c]) for (const k of CF.m[c][v].keys()) if (k < lim) CF.m[c][v].delete(k); for (const c in CF.liq) for (const k of CF.liq[c].keys()) if (k < lim) CF.liq[c].delete(k); for (const c in CF.liqv) for (const v in CF.liqv[c]) for (const k of CF.liqv[c][v].keys()) if (k < lim) CF.liqv[c][v].delete(k); const l7 = Date.now() - 7 * 864e5; for (const c in CF.hloi) { const h = CF.hloi[c]; while (h.length && h[0][0] < l7) h.shift(); } for (const v in CF.xoi) for (const c in CF.xoi[v]) { const h = CF.xoi[v][c]; while (h.length && h[0][0] < l7) h.shift(); } const lh = Date.now() - 864e5; for (const c in CF.hm) { const h = CF.hm[c]; while (h.length && h[0][0] < lh) h.shift(); } }
function wsKeep(name, url, onopen, onmsg, ping) {
  if (typeof WebSocket === 'undefined') return;
  let ws, alive = 0, pt = null, wait = 5000;
  const go = () => {
    try { ws = new WebSocket(url); } catch { setTimeout(go, 15000); return; }
    ws.onopen = () => { alive = Date.now(); wait = 5000; try { onopen && onopen(ws); } catch {} if (ping) { clearInterval(pt); pt = setInterval(() => { try { ws.send(ping); } catch {} }, 20000); } };
    ws.onmessage = (m) => { alive = Date.now(); try { onmsg(JSON.parse(m.data), ws); } catch {} };
    ws.onclose = () => { clearInterval(pt); pt = null; setTimeout(go, wait); wait = Math.min(wait * 2, 120000); }; ws.onerror = () => {};
  };
  go(); setInterval(() => { if (alive && Date.now() - alive > 90000) { try { ws.close(); } catch {} } }, 30000);
}
const symCoin = (s) => (s || '').replace(/USDT$|USD$|-USD$|PERP$/, '').replace(/-$/, '');
function startCryptoFlow() {
  // Binance spot y futuros (operaciones agregadas): m = el comprador es creador -> agresor vendedor
  const bs = CF_COINS.map((c) => c.toLowerCase() + 'usdt@aggTrade').join('/');
  wsKeep('binance-spot', 'wss://stream.binance.com:9443/stream?streams=' + bs, null, (d) => { const x = d.data; if (!x) return; cfAdd(symCoin(x.s), 'Binance spot', x.T, +x.p * +x.q, !x.m); });
  wsKeep('binance-perp', 'wss://fstream.binance.com/market/stream?streams=' + bs, null, (d) => { const x = d.data; if (!x) return; cfAdd(symCoin(x.s), 'Binance futures', x.T, +x.p * +x.q, !x.m); });
  // Liquidaciones de Binance futuros (todas): S = SELL -> se liquida un largo
  wsKeep('binance-liq', 'wss://fstream.binance.com/market/ws/!forceOrder@arr', null, (d) => { const o = d.o; if (!o) return; cfLiq(symCoin(o.s), o.T, +o.ap * +o.z, o.S === 'SELL', +o.ap, 'Binance'); });
  // Coinbase spot: side = lado del creador -> el agresor es el contrario
  wsKeep('coinbase', 'wss://ws-feed.exchange.coinbase.com', (ws) => ws.send(JSON.stringify({ type: 'subscribe', product_ids: CF_COINS.map((c) => c + '-USD'), channels: ['matches'] })),
    (x) => { if (x.type !== 'match') return; cfAdd(symCoin(x.product_id), 'Coinbase spot', Date.parse(x.time), +x.price * +x.size, x.side === 'sell'); });
  // Bybit futuros: operaciones y liquidaciones
  wsKeep('bybit', 'wss://stream.bybit.com/v5/public/linear', (ws) => { ws.send(JSON.stringify({ op: 'subscribe', args: CF_COINS.flatMap((c) => ['publicTrade.' + c + 'USDT', 'allLiquidation.' + c + 'USDT']) })); },
    (x) => { if (!x.topic || !x.data) return; const c = symCoin(x.topic.split('.')[1]);
      if (x.topic.startsWith('publicTrade')) for (const t of x.data) cfAdd(c, 'Bybit futures', t.T, +t.p * +t.v, t.S === 'Buy');
      else for (const l of x.data) cfLiq(c, l.T, +l.p * +l.v, l.S === 'Buy', +l.p, 'Bybit')   /* allLiquidation: S = position side, Buy = a long was liquidated */; }, '{"op":"ping"}');
  // Hyperliquid: operaciones (side = agresor)
  wsKeep('hl-trades', 'wss://api.hyperliquid.xyz/ws', (ws) => { CF_COINS.forEach((c) => ws.send(JSON.stringify({ method: 'subscribe', subscription: { type: 'trades', coin: c } }))); },
    (x) => { if (x.channel !== 'trades') return; for (const t of x.data) cfAdd(t.coin, 'Hyperliquid', t.time, +t.px * +t.sz, t.side === 'B'); }, '{"method":"ping"}');
  // OKX perpetuals (v51): trades (side = taker) and liquidations; sz is in contracts, ctVal from the instrument list
  okxCtVal().then(() => wsKeep('okx', 'wss://ws.okx.com:8443/ws/v5/public', (ws) => { ws.send(JSON.stringify({ op: 'subscribe', args: [...CF_COINS.map((c) => ({ channel: 'trades', instId: c + '-USDT-SWAP' })), { channel: 'liquidation-orders', instType: 'SWAP' }] })); },
    (x) => { const ch = x.arg?.channel; if (!ch || !x.data) return;
      if (ch === 'trades') for (const t of x.data) { const c = t.instId.split('-')[0]; cfAdd(c, 'OKX futures', +t.ts, +t.px * +t.sz * okxCt(t.instId), t.side === 'buy'); }
      else if (ch === 'liquidation-orders') for (const d of x.data) { if (!/-USDT-SWAP$/.test(d.instId || '')) continue; const c = d.instId.split('-')[0]; if (!CF_COINS.includes(c)) continue;
        for (const l of d.details || []) cfLiq(c, +l.ts, +l.bkPx * +l.sz * okxCt(d.instId), l.posSide === 'long' || (l.posSide !== 'short' && l.side === 'sell'), +l.bkPx, 'OKX'); } }, 'ping'));
  // Hyperliquid open interest: no public history, so the engine keeps its own 1-minute record
  oiRecLoad(); setInterval(hlOiSample, 60000); setTimeout(hlOiSample, 3000); setInterval(oiRecSave, 600000);
  setInterval(cfEmit, 5000); setInterval(cfPrune, 600000); setInterval(cfWallsAll, 20000); setTimeout(cfWallsAll, 4000);
}
const OKXCT = { 'BTC-USDT-SWAP': 0.01, 'ETH-USDT-SWAP': 0.1, 'SOL-USDT-SWAP': 1 };
const okxCt = (id) => OKXCT[id] || 1;
async function okxCtVal() { try { const j = await getJSON('https://www.okx.com/api/v5/public/instruments?instType=SWAP'); for (const r of j.data || []) if (r.ctVal && /-USDT-SWAP$/.test(r.instId)) OKXCT[r.instId] = +r.ctVal; status('OKX', 'ok', Object.keys(OKXCT).length + ' perpetuals'); } catch (e) { status('OKX', 'error', 'instruments ' + e.message); } }
async function hlOiSample() {
  try { const [meta, ctx] = await hl({ type: 'metaAndAssetCtxs' }); const mk = cfMin(Date.now()); const want = new Set([...CF_COINS, CF.sel, ...(OIH.want || [])]), px = {};
    meta.universe.forEach((u, i) => { if (!want.has(u.name) || !ctx[i]) return; px[u.name] = +ctx[i].markPx; if (u.maxLeverage) CF.hlml[u.name] = +u.maxLeverage; const h = (CF.hloi[u.name] ||= []); const v = Math.round(+ctx[i].openInterest * +ctx[i].markPx); if (!(v > 0)) return; if (h.length && h[h.length - 1][0] === mk) h[h.length - 1][1] = v; else h.push([mk, v]); });
    xoiSample(mk, px);
  } catch {}
}
// v69: venues without a public open-interest history (Bitget, Coinbase International, Deribit): the engine keeps its own 1-minute record, like Hyperliquid's,
// saved to oirec.json every 10 minutes so a restart keeps the last 7 days. Values in USD: coins × Hyperliquid mark (Bitget, Coinbase), USD contracts (Deribit inverse).
const XOI_ERR = {};
function xoiPush(v, c, mk, x) { if (!(x > 0)) return; const h = ((CF.xoi[v] ||= {})[c] ||= []); x = Math.round(x); if (h.length && h[h.length - 1][0] === mk) h[h.length - 1][1] = x; else h.push([mk, x]); }
async function xoiSample(mk, px) {
  const coins = Object.keys(px), jobs = [];
  for (const c of coins) {
    jobs.push(['Bitget', async () => { const j = await getJSON(`https://api.bitget.com/api/v2/mix/market/open-interest?symbol=${c}USDT&productType=usdt-futures`); const r = j?.data?.openInterestList?.[0]; if (!r) throw new Error(j?.msg || 'no data'); xoiPush('Bitget', c, mk, +r.size * px[c]); }]);
    jobs.push(['Coinbase', async () => { const j = await getJSON(`https://api.international.coinbase.com/api/v1/instruments/${c}-PERP`); const oi = +j?.open_interest, m = +j?.quote?.mark_price || px[c]; if (!(oi > 0)) throw new Error('no data'); xoiPush('Coinbase', c, mk, oi * m); }]);
  }
  for (const c of coins.filter((c) => c === 'BTC' || c === 'ETH')) jobs.push(['Deribit', async () => { const j = await getJSON(`https://www.deribit.com/api/v2/public/get_book_summary_by_currency?currency=${c}&kind=future`); const a = j?.result; if (!Array.isArray(a)) throw new Error('no data'); xoiPush('Deribit', c, mk, a.reduce((s, r) => s + (+r.open_interest || 0), 0)); }]);
  await Promise.all(jobs.map(async ([v, f]) => { try { await f(); delete XOI_ERR[v]; } catch (e) { XOI_ERR[v] = String(e.message || e).slice(0, 80); } }));
}
function oiRecSave() { try { fs.writeFileSync(path.join(DIR, 'oirec.json'), JSON.stringify({ at: Date.now(), hl: CF.hloi, x: CF.xoi })); } catch {} }
function oiRecLoad() { try { const j = JSON.parse(fs.readFileSync(path.join(DIR, 'oirec.json'), 'utf8')); const lim = Date.now() - 7 * 864e5, ok = (a) => Array.isArray(a) ? a.filter((r) => Array.isArray(r) && r[0] > lim && r[1] > 0) : [];
  for (const c in j.hl || {}) CF.hloi[c] = ok(j.hl[c]); for (const v in j.x || {}) for (const c in j.x[v] || {}) (CF.xoi[v] ||= {})[c] = ok(j.x[v][c]); } catch {} }
// v51: open-interest history by exchange for the Charts liquidation heatmap. {cmd:'oih',coin,interval,rid} → {t:'oih',…}
// Binance (30 days max, 500 rows), Bybit (200 per page), OKX (5m/1H/1D, 100 per page), Gate (100 per page, 5 pages); Hyperliquid, Bitget, Coinbase International and Deribit (own record). Cached 60 s.
const OIH = { c: new Map(), want: new Set() };
const OIH_P = (iv) => { const m = { '1m': 3e5, '3m': 3e5, '5m': 3e5, '15m': 9e5, '30m': 18e5, '1h': 36e5, '2h': 36e5, '4h': 144e5, '8h': 144e5, '12h': 144e5 }; return m[iv] || 864e5; };
async function oiHist(c) {
  const coin = String(c.coin || '').toUpperCase(); if (!coin || coin.includes(':')) return; const iv = c.interval || '1h', key = coin + '|' + iv; OIH.want.add(coin);
  const hit = OIH.c.get(key); if (hit && Date.now() - hit.at < 60000) { out({ ...hit.m, rid: c.rid }); return; }
  const p = OIH_P(iv), venues = {}, err = {};
  const bP = { 3e5: '5m', 9e5: '15m', 18e5: '30m', 36e5: '1h', 144e5: '4h', 864e5: '1d' }[p];
  const yP = { 3e5: '5min', 9e5: '15min', 18e5: '30min', 36e5: '1h', 144e5: '4h', 864e5: '1d' }[p];
  const oP = p < 36e5 ? '5m' : p < 864e5 ? '1H' : '1D';
  const jobs = [
    ['Binance', async () => { const j = await getJSON(`https://fapi.binance.com/futures/data/openInterestHist?symbol=${coin}USDT&period=${bP}&limit=500`); if (!Array.isArray(j)) throw new Error(j?.msg || 'no data'); return j.map((r) => [+r.timestamp, Math.round(+r.sumOpenInterestValue)]); }],
    ['Bybit', async () => { let rows = [], cur = ''; for (let pg = 0; pg < 3; pg++) { const j = await getJSON(`https://api.bybit.com/v5/market/open-interest?category=linear&symbol=${coin}USDT&intervalTime=${yP}&limit=200${cur ? '&cursor=' + encodeURIComponent(cur) : ''}`); if (j.retCode) throw new Error(j.retMsg || 'error ' + j.retCode); rows = rows.concat(j.result?.list || []); cur = j.result?.nextPageCursor; if (!cur) break; }
      // Bybit reports OI in coins: value it at the Hyperliquid candle close of the same time when we have it, else at the latest mark
      const px = (await hlPxAt(coin, rows.map((r) => +r.timestamp))); return rows.map((r) => [+r.timestamp, Math.round(+r.openInterest * (px.get(+r.timestamp) || px.last || 0))]).filter((r) => r[1] > 0); }],
    ['OKX', async () => { let rows = [], end = ''; for (let pg = 0; pg < 5; pg++) { const j = await getJSON(`https://www.okx.com/api/v5/rubik/stat/contracts/open-interest-history?instId=${coin}-USDT-SWAP&period=${oP}&limit=100${end ? '&end=' + end : ''}`); if (j.code !== '0') throw new Error(j.msg || 'error ' + j.code); const d = j.data || []; if (!d.length) break; rows = rows.concat(d); end = d[d.length - 1][0]; if (d.length < 100) break; await sleep(250); } return rows.map((r) => [+r[0], Math.round(+r[3])]); }],
    ['Gate', async () => { const gP = { 3e5: '5m', 9e5: '15m', 18e5: '30m', 36e5: '1h', 144e5: '4h', 864e5: '1d' }[p]; let rows = []; const now = Math.floor(Date.now() / 1000);
      for (let pg = 4; pg >= 0; pg--) { const j = await getJSON(`https://api.gateio.ws/api/v4/futures/usdt/contract_stats?contract=${coin}_USDT&interval=${gP}&limit=100&from=${now - (pg + 1) * 100 * p / 1000}`); if (!Array.isArray(j)) throw new Error(j?.message || j?.label || 'no data'); rows = rows.concat(j); }
      return rows.map((r) => [+r.time * 1000, Math.round(+r.open_interest_usd)]); }],
  ];
  // v69: who opened the new positions. Taker buy/sell volume (Binance, history) and the share of accounts long (Binance, Bybit, OKX), used by the page
  // to tilt the leverage of each side; the venue maximum leverage (Hyperliquid meta) caps the tiers.
  const side = { taker: {}, lsr: {} };
  const sj = [
    async () => { const j = await getJSON(`https://fapi.binance.com/futures/data/takerlongshortRatio?symbol=${coin}USDT&period=${bP}&limit=500`); if (Array.isArray(j)) side.taker.Binance = j.map((r) => [+r.timestamp, Math.round(+r.buyVol), Math.round(+r.sellVol)]); },
    async () => { const j = await getJSON(`https://fapi.binance.com/futures/data/globalLongShortAccountRatio?symbol=${coin}USDT&period=${bP}&limit=500`); if (Array.isArray(j)) side.lsr.Binance = j.map((r) => [+r.timestamp, +(+r.longAccount).toFixed(4)]); },
    async () => { const j = await getJSON(`https://api.bybit.com/v5/market/account-ratio?category=linear&symbol=${coin}USDT&period=${yP}&limit=500`); if (Array.isArray(j?.result?.list)) side.lsr.Bybit = j.result.list.map((r) => [+r.timestamp, +(+r.buyRatio).toFixed(4)]).reverse(); },
    async () => { const j = await getJSON(`https://www.okx.com/api/v5/rubik/stat/contracts/long-short-account-ratio-contract?instId=${coin}-USDT-SWAP&period=${oP}&limit=100`); if (Array.isArray(j?.data)) side.lsr.OKX = j.data.map((r) => [+r[0], +(+r[1] / (1 + +r[1])).toFixed(4)]).reverse(); },
  ];
  await Promise.all(sj.map((f) => f().catch(() => {})));
  await Promise.all(jobs.map(async ([v, f]) => { try { const r = await f(); const m = new Map(); r.forEach(([t, x]) => { if (t > 0 && x > 0) m.set(t, x); }); if (m.size) venues[v] = [...m.entries()].sort((a, b) => a[0] - b[0]); else err[v] = 'no data'; } catch (e) { err[v] = String(e.message || e).slice(0, 80); } }));
  const h = CF.hloi[coin]; if (h?.length) { const b = new Map(); for (const [t, x] of h) b.set(Math.floor(t / p) * p, x); venues.Hyperliquid = p <= 6e4 ? h.slice() : [...b.entries()]; } else err.Hyperliquid = 'recording since the engine started';
  for (const v of ['Bitget', 'Coinbase', 'Deribit']) { const x = CF.xoi[v]?.[coin]; if (x?.length > 1) { const b = new Map(); for (const [t, y] of x) b.set(Math.floor(t / p) * p, y); venues[v] = p <= 6e4 ? x.slice() : [...b.entries()]; } else if (v !== 'Deribit' || coin === 'BTC' || coin === 'ETH') err[v] = XOI_ERR[v] || 'recording since the engine started'; }
  const m = { t: 'oih', coin, interval: iv, p, venues, err, taker: side.taker, lsr: side.lsr, maxlev: CF.hlml[coin] ? { Hyperliquid: CF.hlml[coin] } : {} }; OIH.c.set(key, { at: Date.now(), m }); out({ ...m, rid: c.rid });
  status('OI by exchange', Object.keys(venues).length ? 'ok' : 'error', coin + ' ' + iv + ': ' + (Object.keys(venues).join(', ') || Object.values(err).join(' · ')));
}
// closes of the Hyperliquid 5-minute/1-hour candles to value Bybit's OI (given in coins)
async function hlPxAt(coin, ts) { const M = new Map(); if (!ts.length) return M; try { const lo = Math.min(...ts), hi = Math.max(...ts), iv = hi - lo > 15 * 864e5 ? '1h' : '5m', ms = iv === '1h' ? 36e5 : 3e5;
  const r = await hl({ type: 'candleSnapshot', req: { coin, interval: iv, startTime: lo - ms, endTime: hi + ms } }); const K = (r || []).map((k) => [k.t, +k.c]);
  let j = 0; for (const t of [...ts].sort((a, b) => a - b)) { while (j + 1 < K.length && K[j + 1][0] <= t) j++; if (K[j]) M.set(t, K[j][1]); } M.last = K.length ? K[K.length - 1][1] : 0; } catch {} return M; }
function cfEmit() {
  const c = CF.sel; if (!CF_COINS.includes(c)) return; const chg = cfEmit.coin !== c; const full = chg || Date.now() - (cfEmit.at || 0) > 60000; if (full) { cfEmit.coin = c; cfEmit.at = Date.now(); } const since = full ? Date.now() - 3 * 864e5 : Date.now() - 180000;
  const venues = Object.fromEntries(Object.entries(CF.m[c] || {}).map(([v, mp]) => [v, [...mp.entries()].filter(([k]) => k >= since).sort((a, b) => a[0] - b[0]).map(([k, a]) => [k, Math.round(a[0]), Math.round(a[1])])]));
  const liq = [...(CF.liq[c] || new Map()).entries()].sort((a, b) => a[0] - b[0]).map(([k, a]) => [k, Math.round(a[0]), Math.round(a[1]), a[0] ? Math.round(a[2] / a[0] * 100) / 100 : 0, a[1] ? Math.round(a[3] / a[1] * 100) / 100 : 0]);
  const liq2 = full ? liq : liq.filter(([k]) => k >= since);
  const liqv = Object.fromEntries(Object.entries(CF.liqv[c] || {}).map(([v, mp]) => [v, [...mp.entries()].filter(([k]) => full || k >= since).sort((a, b) => a[0] - b[0]).map(([k, a]) => [k, Math.round(a[0]), Math.round(a[1]), a[0] ? Math.round(a[2] / a[0] * 100) / 100 : 0, a[1] ? Math.round(a[3] / a[1] * 100) / 100 : 0])]));
  // book heatmap: the whole day when the coin changes, then only the new minutes
  const H = CF.hm[c] || []; const sent = chg ? 0 : (cfEmit.hs?.[c] || 0); const hm = H.filter((x) => x[0] > sent); (cfEmit.hs ||= {})[c] = H.length ? H[H.length - 1][0] : sent;
  out({ t: 'cflow', coin: c, inc: !full, venues, liq: liq2, liqv, walls: CF.walls[c] || null, hm, hmAll: !sent, big: (CF.big[c] || []).slice(full ? -400 : -40) });
}
async function cfWallsAll() { for (const c of [CF.sel, ...CF_COINS.filter((x) => x !== CF.sel)]) { await cfWalls(c); await sleep(400); } }
async function cfWalls(coin) {
  const c = coin || CF.sel; if (!CF_COINS.includes(c)) return;
  try {
    const bin = await getJSON(`https://fapi.binance.com/fapi/v1/depth?symbol=${c}USDT&limit=1000`);
    let hlb = null; try { hlb = await hl({ type: 'l2Book', coin: c, nSigFigs: 4 }); } catch {}
    const mid = (+bin.bids[0][0] + +bin.asks[0][0]) / 2, bin_ = mid * 0.001; const lv = new Map();
    const addL = (p, q, side) => { const k = Math.round(+p / bin_) * bin_; const a = lv.get(k) || [0, 0]; a[side] += +p * +q; lv.set(k, a); };
    bin.bids.forEach(([p, q]) => addL(p, q, 0)); bin.asks.forEach(([p, q]) => addL(p, q, 1));
    if (hlb?.levels) { hlb.levels[0].forEach((l) => addL(l.px, l.sz, 0)); hlb.levels[1].forEach((l) => addL(l.px, l.sz, 1)); }
    const arr = [...lv.entries()].filter(([p]) => Math.abs(p / mid - 1) < 0.05).map(([p, a]) => [Math.round(p * 100) / 100, Math.round(a[0]), Math.round(a[1])]);
    CF.walls[c] = { at: Date.now(), mid, lv: arr };
    const h = (CF.hm[c] ||= []); const mk = cfMin(Date.now()); const snap = [mk, Math.round(mid * 100) / 100, arr.filter((x) => Math.abs(x[0] / mid - 1) < 0.03)]; if (h.length && h[h.length - 1][0] === mk) h[h.length - 1] = snap; else h.push(snap);
  } catch {}
}
/* ---------- FONTANERÍA DEL TESORO Y LA FED (fuentes oficiales gratuitas, sin clave) ---------- */
const FD = 'https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/dts/';
const isoAgo = (d) => new Date(Date.now() - d * 864e5).toISOString().slice(0, 10);
async function fdAll(path, filter, fields) {
  const rows = []; let pg = 1;
  while (pg < 8) {
    const u = FD + path + '?filter=' + encodeURIComponent(filter) + '&fields=' + fields + '&sort=record_date&page%5Bsize%5D=1000&page%5Bnumber%5D=' + pg;
    const j = await getJSON(u, { timeout: 25000 }); rows.push(...(j.data || []));
    if (!j.meta || pg >= (j.meta['total-pages'] || 1)) break; pg++;
  }
  return rows;
}
const COT = { ES: ['13874A', 'S&P 500 (E-mini)'], NQ: ['209742', 'Nasdaq 100 (E-mini)'], TU: ['042601', '2-year Treasury'], TY: ['043602', '10-year Treasury'], US: ['020601', 'Long bond (UST)'], EC: ['099741', 'Euro'], JY: ['097741', 'Yen'], BP: ['096742', 'British pound'], AD: ['232741', 'Australian dollar'], CD: ['090741', 'Canadian dollar'], SF: ['092741', 'Swiss franc'], NE: ['112741', 'New Zealand dollar'], MP: ['095741', 'Mexican peso'], DX: ['098662', 'US dollar index'] };
const TREAS = { at: 0 };
async function treasLoad() {
  const tasks = {
    wt: () => fdAll('deposits_withdrawals_operating_cash', 'record_date:gte:' + isoAgo(800) + ',transaction_catg:eq:Taxes - Withheld Individual/FICA,transaction_type:eq:Deposits', 'record_date,transaction_today_amt')
      .then((r) => r.map((x) => [x.record_date, +x.transaction_today_amt]).filter((x) => isFinite(x[1]))),
    tga: () => fdAll('operating_cash_balance', 'record_date:gte:' + isoAgo(800) + ',account_type:eq:Treasury General Account (TGA) Closing Balance', 'record_date,open_today_bal')
      .then((r) => r.map((x) => [x.record_date, +x.open_today_bal / 1000]).filter((x) => isFinite(x[1]))),
    sofr: () => getJSON('https://markets.newyorkfed.org/api/rates/secured/sofr/last/500.json').then((j) => (j.refRates || []).map((x) => [x.effectiveDate, x.percentRate, x.percentPercentile1, x.percentPercentile99, x.volumeInBillions]).reverse()),
    effr: () => getJSON('https://markets.newyorkfed.org/api/rates/unsecured/effr/last/500.json').then((j) => (j.refRates || []).map((x) => [x.effectiveDate, x.percentRate, x.targetRateFrom, x.targetRateTo]).reverse()),
    rrp: () => getJSON('https://markets.newyorkfed.org/api/rp/reverserepo/propositions/search.json?startDate=' + isoAgo(730)).then((j) => (j.repo?.operations || []).map((x) => [x.operationDate, (x.totalAmtAccepted || 0) / 1e9]).sort((a, b) => a[0] < b[0] ? -1 : 1)),
    srf: () => getJSON('https://markets.newyorkfed.org/api/rp/repo/all/results/search.json?startDate=' + isoAgo(400)).catch(() => getJSON('https://markets.newyorkfed.org/api/rp/repo/all/results/lastTwoWeeks.json'))
      .then((j) => { const m = {}; for (const x of j.repo?.operations || []) if (x.operationType === 'Repo') m[x.operationDate] = (m[x.operationDate] || 0) + (x.totalAmtAccepted || 0) / 1e9; ST.srf = { ...(ST.srf || {}), ...m }; return Object.entries(ST.srf).sort((a, b) => a[0] < b[0] ? -1 : 1).slice(-400); }),
    auc: async () => { const out2 = [];
      for (const ty of ['Note', 'Bond']) { const j = await getJSON('https://www.treasurydirect.gov/TA_WS/securities/auctioned?format=json&type=' + ty + '&pagesize=120', { timeout: 25000 });
        for (const x of j || []) { const comp = +x.subtotalCompetitiveParAwardedInsideOfOfferingAmount || +x.offeringAmount; if (!+x.bidToCoverRatio || !comp) continue;
          out2.push({ d: (x.competitiveAuctionCloseDate || x.auctionDate || '').slice(0, 10), term: x.originalSecurityTerm || x.securityTerm, ty, tips: x.inflationProtected === 'Yes', frn: x.floatingRate === 'Yes', y: +x.highYield || null, btc: +x.bidToCoverRatio,
            ind: +x.indirectBiddersCompetitiveParAwarded / comp * 100, dir: +x.directBiddersCompetitiveParAwarded / comp * 100, pd: +x.primaryDealersCompetitiveParAwarded / comp * 100, amt: +x.offeringAmount / 1e9, ah: +x.allottedAtHighYieldPercentage || null, med: +x.medianYield || null }); } }
      return out2.sort((a, b) => a.d < b.d ? -1 : 1); },
    cust: () => fredText('WMTSECL1', isoAgo(3 * 365 + 40)).then((t) => t.trim().split('\n').slice(1).map((l) => l.split(',')).filter((x) => isFinite(+x[1]) && x[1] !== '').map((x) => [x[0], Math.round(+x[1] / 100) / 10])),
    walcl: () => fredText('WALCL', isoAgo(900)).then((t) => t.trim().split('\n').slice(1).map((l) => l.split(',')).filter((x) => isFinite(+x[1]) && x[1] !== '').map((x) => [x[0], +x[1] / 1000])),
    cot: async () => { const codes = Object.values(COT).map((c) => "'" + c[0] + "'").join(',');
      const u = 'https://publicreporting.cftc.gov/resource/gpe5-46if.json?$limit=8000&$order=report_date_as_yyyy_mm_dd&$select=report_date_as_yyyy_mm_dd,cftc_contract_market_code,open_interest_all,asset_mgr_positions_long,asset_mgr_positions_short,lev_money_positions_long,lev_money_positions_short,dealer_positions_long_all,dealer_positions_short_all&$where=' + encodeURIComponent('cftc_contract_market_code in(' + codes + ") AND report_date_as_yyyy_mm_dd > '" + isoAgo(5 * 365) + "'");
      const j = await getJSON(u, { timeout: 30000 }); const o = {};
      for (const [k, [code]] of Object.entries(COT)) o[k] = j.filter((x) => x.cftc_contract_market_code === code).map((x) => { const oi = +x.open_interest_all || 1; return [x.report_date_as_yyyy_mm_dd.slice(0, 10), (+x.asset_mgr_positions_long - +x.asset_mgr_positions_short) / oi * 100, (+x.lev_money_positions_long - +x.lev_money_positions_short) / oi * 100, (+x.dealer_positions_long_all - +x.dealer_positions_short_all) / oi * 100]; });
      return o; },
  };
  const res = {}, err = [];
  for (const [k, f] of Object.entries(tasks)) { try { res[k] = await f(); } catch (e) { err.push(k + ': ' + e.message); res[k] = TREAS[k]; } await sleep(400); }
  Object.assign(TREAS, res, { at: Date.now(), names: Object.fromEntries(Object.entries(COT).map(([k, v]) => [k, v[1]])) });
  out({ t: 'treas', ...TREAS });
  status('Tesoro y Fed (oficial)', err.length > 4 ? 'error' : 'ok', err.length ? 'partial · ' + err.join(' · ') : 'daily receipts, TGA, SOFR, repo, auctions and CFTC');
}
function startTreas() { setTimeout(() => treasLoad().catch((e) => status('Tesoro y Fed (oficial)', 'error', e.message)), 6000); setInterval(() => treasLoad().catch(() => {}), 3 * 3600e3); }


/* =====================================================================
   ON-CHAIN LIQUIDITY (v43). Four questions, one source each, every number with a reason:
   1. Are dollars entering crypto?  Stablecoin supply (DefiLlama): total, USDT, USDC and by chain;
      net issuance = day-on-day change in supply (mints minus burns).
   2. Is institutional money buying?  US spot BTC and ETH ETF daily net flows: SoSoValue (free key in
      Sources) first, Farside as fallback; history kept locally, so a source that fails loses nothing.
   3. What does on-chain leverage cost?  Aave v3 (Ethereum) USDC and USDT borrow rate and utilisation
      (DefiLlama yields); the page compares it with SOFR.
   4. Where in the cycle?  BTC and ETH MVRV and market cap (Coin Metrics community API, no key);
      realised cap = market cap / MVRV, its 30-day change is new capital at cost basis.
   Composite «crypto liquidity» ($/day) = stablecoin net issuance + BTC and ETH ETF net flows.
   Sent as {t:'chain'} and shared as live/chain (one document, trimmed to stay under 256 KiB).
   ===================================================================== */
const CH_FILE = path.join(DIR, 'chain.json');
const CH = { st: {}, stc: {}, tvl: [], tvlc: {}, lend: {}, cm: {}, etf: { btc: {}, eth: {} }, etfSrc: {}, at: {} };
try { Object.assign(CH, JSON.parse(fs.readFileSync(CH_FILE, 'utf8'))); } catch {}
const chSave = () => { try { fs.writeFileSync(CH_FILE, JSON.stringify(CH)); } catch {} };
const dIso = (t) => new Date(+t * (+t < 1e11 ? 1000 : 1)).toISOString().slice(0, 10);
const rM = (x) => Math.round(x / 1e5) / 10; // $ → $ millions, 1 decimal
const AAVE = { usdc: 'aa70268e-4b52-42bf-a116-608b370f9501', usdt: 'f981a304-bb6c-45b8-b0c5-fd2f515ad23a' }; // Aave v3 Ethereum main market pools (DefiLlama ids)
async function llamaLoad() {
  const S = 'https://stablecoins.llama.fi/', since = isoAgo(3 * 365);
  const pick = (j) => (j || []).map((x) => [dIso(x.date), x.totalCirculatingUSD?.peggedUSD]).filter((x) => x[0] >= since && isFinite(x[1])).map((x) => [x[0], rM(x[1])]);
  CH.st.all = pick(await getJSON(S + 'stablecoincharts/all', { timeout: 60000 })); await sleep(500);
  CH.st.usdt = pick(await getJSON(S + 'stablecoincharts/all?stablecoin=1', { timeout: 60000 })); await sleep(500);
  CH.st.usdc = pick(await getJSON(S + 'stablecoincharts/all?stablecoin=2', { timeout: 60000 })); await sleep(500);
  const chains = (await getJSON(S + 'stablecoinchains', { timeout: 30000 })).map((c) => [c.name, c.totalCirculatingUSD?.peggedUSD || 0]).sort((a, b) => b[1] - a[1]).slice(0, 7);
  const since2 = isoAgo(120); CH.stc = {};
  for (const [nm] of chains) { try { CH.stc[nm] = pick(await getJSON(S + 'stablecoincharts/' + encodeURIComponent(nm), { timeout: 30000 })).filter((x) => x[0] >= since2); } catch {} await sleep(400); }
  const L = 'https://api.llama.fi/';
  CH.tvl = (await getJSON(L + 'v2/historicalChainTvl', { timeout: 60000 })).map((x) => [dIso(x.date), rM(x.tvl)]).filter((x) => x[0] >= since); await sleep(400);
  const tc = (await getJSON(L + 'v2/chains', { timeout: 30000 })).sort((a, b) => b.tvl - a.tvl).slice(0, 7); CH.tvlc = {};
  for (const c of tc) { try { CH.tvlc[c.name] = (await getJSON(L + 'v2/historicalChainTvl/' + encodeURIComponent(c.name), { timeout: 30000 })).map((x) => [dIso(x.date), rM(x.tvl)]).filter((x) => x[0] >= since2); } catch {} await sleep(400); }
  for (const [k, id] of Object.entries(AAVE)) { try { const j = await getJSON('https://yields.llama.fi/chartLendBorrow/' + id, { timeout: 30000 }); const m = new Map();
    for (const x of j.data || []) { const d = x.timestamp.slice(0, 10); if (d >= since && isFinite(x.apyBaseBorrow)) m.set(d, [d, Math.round(x.apyBaseBorrow * 100) / 100, Math.round((x.apyBase || 0) * 100) / 100, x.totalSupplyUsd ? Math.round(x.totalBorrowUsd / x.totalSupplyUsd * 1000) / 10 : null, rM(x.totalBorrowUsd || 0)]); }
    CH.lend[k] = [...m.values()]; } catch {} await sleep(400); }
  return `stablecoins $${Math.round((CH.st.all.at(-1)?.[1] || 0) / 1000)} bn · ${Object.keys(CH.stc).length} chains · TVL · Aave rates`;
}
async function cmLoad() {
  const u = 'https://community-api.coinmetrics.io/v4/timeseries/asset-metrics?assets=btc,eth&metrics=CapMVRVCur,CapMrktCurUSD&frequency=1d&page_size=10000&start_time=2015-01-01';
  const rows = []; let next = u;
  for (let i = 0; next && i < 4; i++) { const j = await getJSON(next, { timeout: 60000 }); rows.push(...(j.data || [])); next = j.next_page_url || null; await sleep(600); }
  const by = { btc: [], eth: [] };
  for (const r of rows) { const mv = +r.CapMVRVCur, mc = +r.CapMrktCurUSD; if (by[r.asset] && mv > 0 && mc > 0) by[r.asset].push([r.time.slice(0, 10), Math.round(mv * 1000) / 1000, rM(mc)]); }
  for (const k in by) if (by[k].length) CH.cm[k] = by[k].sort((a, b) => a[0] < b[0] ? -1 : 1);
  return `BTC ${CH.cm.btc?.at(-1)?.[0] || '—'} · ETH ${CH.cm.eth?.at(-1)?.[0] || '—'}`;
}
// ETF flows ($ millions per day) merged into the local history; returns the number of days added
const etfPut = (k, rows) => { let n = 0; for (const [d, v] of rows) if (d && isFinite(v)) { if (CH.etf[k][d] == null) n++; CH.etf[k][d] = Math.round(v * 10) / 10; } return n; };
async function sosoLoad(k) {
  const H = { 'x-soso-api-key': CFG.sosoKey, Accept: 'application/json' }; let rows = null, last = '';
  try { const j = await getJSON(`https://openapi.sosovalue.com/openapi/v1/etfs/summary-history?symbol=${k.toUpperCase()}&country_code=US&limit=300`, { headers: H, timeout: 30000 });
    const L = j?.data?.list || j?.data || j; if (Array.isArray(L)) rows = L.map((x) => [String(x.date).slice(0, 10), +x.total_net_inflow / 1e6]); } catch (e) { last = e.message; }
  if (!rows?.length) { try { const r = await req('https://api.sosovalue.xyz/openapi/v2/etf/historicalInflowChart', { method: 'POST', headers: { ...H, 'Content-Type': 'application/json' }, body: JSON.stringify({ type: `us-${k}-spot` }), timeout: 30000 });
    const j = await r.json(), L = j?.data?.list || j?.data; if (Array.isArray(L)) rows = L.map((x) => [String(x.date).slice(0, 10), +x.totalNetInflow / 1e6]); else last = j?.msg || 'no data'; } catch (e) { last = e.message; } }
  if (!rows?.length) throw new Error(last || 'no data'); return rows;
}
async function farsideLoad(k) {
  const t = await politeText(`https://farside.co.uk/${k === 'btc' ? 'bitcoin' : 'ethereum'}-etf-flow-all-data/`, { timeout: 40000, cool: 120 });
  if (/Just a moment|cf-chl/i.test(t)) throw new Error('blocked by Cloudflare');
  const rows = []; const MON = { Jan: 1, Feb: 2, Mar: 3, Apr: 4, May: 5, Jun: 6, Jul: 7, Aug: 8, Sep: 9, Oct: 10, Nov: 11, Dec: 12 };
  for (const m of t.matchAll(/<tr[^>]*>([\s\S]*?)<\/tr>/g)) {
    const cells = [...m[1].matchAll(/<t[dh][^>]*>([\s\S]*?)<\/t[dh]>/g)].map((c) => c[1].replace(/<[^>]+>/g, '').replace(/&nbsp;/g, ' ').trim());
    const dm = /^(\d{1,2}) ([A-Z][a-z]{2}) (\d{4})$/.exec(cells[0] || ''); if (!dm || !MON[dm[2]]) continue;
    const tot = cells.at(-1).replace(/,/g, ''), v = /^\((.*)\)$/.test(tot) ? -parseFloat(tot.slice(1, -1)) : parseFloat(tot); if (!isFinite(v)) continue;
    const d = `${dm[3]}-${String(MON[dm[2]]).padStart(2, '0')}-${dm[1].padStart(2, '0')}`; if (d >= new Date().toISOString().slice(0, 10)) continue; // today's row is filled in the next morning
    rows.push([d, v]);
  }
  if (!rows.length) throw new Error('table not found'); return rows;
}
async function etfLoad() {
  const msg = [];
  for (const k of ['btc', 'eth']) {
    let got = null;
    if (CFG.sosoKey) try { got = etfPut(k, await sosoLoad(k)); CH.etfSrc[k] = 'SoSoValue'; } catch (e) { msg.push(`${k.toUpperCase()} SoSoValue: ${e.message}`); }
    if (got == null || !Object.keys(CH.etf[k]).length) try { got = etfPut(k, await farsideLoad(k)); CH.etfSrc[k] = 'Farside'; } catch (e) { msg.push(`${k.toUpperCase()} Farside: ${e.message}`); }
    await sleep(800);
  }
  const n = (k) => Object.keys(CH.etf[k]).length, last = (k) => Object.keys(CH.etf[k]).sort().at(-1) || '—';
  if (!n('btc') && !n('eth')) throw new Error((msg.join(' · ') || 'no source') + (CFG.sosoKey ? '' : ' · add the free SoSoValue key in Sources'));
  return `BTC to ${last('btc')} (${CH.etfSrc.btc || '—'}) · ETH to ${last('eth')} (${CH.etfSrc.eth || '—'})${msg.length ? ' · ' + msg.join(' · ') : ''}`;
}
const chEmit = () => { const etf = {}; for (const k of ['btc', 'eth']) etf[k] = Object.entries(CH.etf[k]).sort((a, b) => a[0] < b[0] ? -1 : 1).slice(-800);
  const cm = {}; for (const k in CH.cm) cm[k] = CH.cm[k].filter((x) => x[0] >= '2017-01-01');
  out({ t: 'chain', at: Date.now(), st: CH.st, stc: CH.stc, tvl: CH.tvl, tvlc: CH.tvlc, lend: CH.lend, cm, etf, etfSrc: CH.etfSrc }); };
function startChain() {
  if (CH.st?.all?.length) chEmit();
  const job = (k, ms, name, fn) => every(ms, async () => { try { status(name, 'ok', await fn()); CH.at[k] = Date.now(); } catch (e) { status(name, 'error', e.message); } chSave(); chEmit(); });
  job('llama', 3 * 3600e3, 'DefiLlama (stablecoins, TVL, Aave)', llamaLoad);
  job('cm', 12 * 3600e3, 'Coin Metrics (MVRV)', cmLoad);
  job('etf', 3 * 3600e3, 'Spot BTC/ETH ETF flows', etfLoad);
}
/* =====================================================================
   COMMODITIES · institutional view (v46). Three questions, primary sources only:
   1. Curves & carry: the futures curve of 9 benchmark contracts from Yahoo individual contracts
      (CLF27.NYM …): front, the contract ~12 months later, contango/backwardation and annualised
      roll yield ln(F_front/F_12)/years. Illiquid months are dropped (no trade in the last 5 sessions).
      The page keeps no history of the curve, so the engine stores one point a day in cmdty.json.
   2. Inventories: EIA weekly (crude ex-SPR, Cushing, gasoline, distillates, SPR, Lower-48 gas
      storage) through the EIA API v2 with the free key `eiaKey` (Sources form). 6 years weekly.
   3. Positioning: CFTC disaggregated futures-only report (managed money, producers/merchants,
      swap dealers) as % of open interest, 5 years weekly.
   Sent as {t:'cmdty'} and shared as live/cmdty.
   ===================================================================== */
const CM_FILE = path.join(DIR, 'cmdty.json');
const CM = { crv: {}, hist: {}, inv: {}, cot: {}, at: {} };
try { Object.assign(CM, JSON.parse(fs.readFileSync(CM_FILE, 'utf8'))); } catch {}
const cmSave = () => { try { fs.writeFileSync(CM_FILE, JSON.stringify(CM)); } catch {} };
// key: [Yahoo root, exchange suffix, liquid months, name, CFTC disaggregated code, unit]
const CMDTY = {
  CL: ['CL', 'NYM', 'FGHJKMNQUVXZ', 'WTI crude', '067651', '$/bbl'], BZ: ['BZ', 'NYM', 'FGHJKMNQUVXZ', 'Brent crude', '06765T', '$/bbl'],
  NG: ['NG', 'NYM', 'FGHJKMNQUVXZ', 'Natural gas (Henry Hub)', '023651', '$/MMBtu'], GC: ['GC', 'CMX', 'GJMQVZ', 'Gold', '088691', '$/oz'],
  SI: ['SI', 'CMX', 'HKNUZ', 'Silver', '084691', '$/oz'], HG: ['HG', 'CMX', 'HKNUZ', 'Copper', '085692', '$/lb'],
  ZC: ['ZC', 'CBT', 'HKNUZ', 'Corn', '002602', '¢/bu'], ZS: ['ZS', 'CBT', 'FHKNQUX', 'Soybeans', '005602', '¢/bu'], ZW: ['ZW', 'CBT', 'HKNUZ', 'Wheat (SRW)', '001602', '¢/bu'] };
const MCODE = 'FGHJKMNQUVXZ';
async function curveLoad() {
  const now = new Date(), y0 = now.getUTCFullYear(), m0 = now.getUTCMonth(), ok = [], bad = [];
  for (const [k, [root, ex, months]] of Object.entries(CMDTY)) {
    const pts = [];
    for (let i = 0; i <= 15; i++) { const y = y0 + Math.floor((m0 + i) / 12), m = (m0 + i) % 12, c = MCODE[m]; if (!months.includes(c)) continue;
      const sym = `${root}${c}${String(y).slice(2)}.${ex}`;
      try { const j = await getJSON(`https://query1.finance.yahoo.com/v8/finance/chart/${encodeURIComponent(sym)}?range=3mo&interval=1d`, { headers: UA, timeout: 15000 });
        const r = j?.chart?.result?.[0]; const ts = r?.timestamp || [], q = r?.indicators?.quote?.[0] || {}; const cl = [];
        ts.forEach((t, n) => { const v = q.close?.[n]; if (v != null && isFinite(v)) cl.push([new Date(t * 1000).toISOString().slice(0, 10), Math.round(v * 1e4) / 1e4, q.volume?.[n] || 0]); });
        if (cl.length) pts.push({ sym, ym: `${y}-${String(m + 1).padStart(2, '0')}`, c: cl }); } catch {}
      await sleep(250); }
    const last = pts.reduce((a, p) => (p.c.at(-1)[0] > a ? p.c.at(-1)[0] : a), '');
    // liquid = traded in the last 5 sessions of the newest contract, with some volume
    const live = pts.filter((p) => { const t = p.c.slice(-5); return p.c.at(-1)[0] >= isoShift(last, -7) && t.some((x) => x[2] > 0); });
    if (live.length < 3) { bad.push(k); continue; }
    const at = (p, d) => { let v = null; for (const x of p.c) { if (x[0] <= d) v = x[1]; else break; } return v; };
    const d1m = isoShift(last, -30);
    CM.crv[k] = { d: last, pts: live.map((p) => [p.ym, p.c.at(-1)[1], at(p, d1m)]), f1: live[0].c.slice(-70).map((x) => [x[0], x[1]]) };
    const f = live[0], b = live.reduce((a, p) => (Math.abs(ymDiff(p.ym, f.ym) - 12) < Math.abs(ymDiff(a.ym, f.ym) - 12) ? p : a), live[1]);
    const yrs = ymDiff(b.ym, f.ym) / 12, sp = (b.c.at(-1)[1] / f.c.at(-1)[1] - 1) * 100, ry = Math.log(f.c.at(-1)[1] / b.c.at(-1)[1]) / yrs * 100;
    const h = (CM.hist[k] ||= []); const row = [last, Math.round(sp * 100) / 100, Math.round(ry * 100) / 100];
    if (h.length && h.at(-1)[0] === last) h[h.length - 1] = row; else h.push(row); if (h.length > 1500) h.splice(0, h.length - 1500);
    ok.push(k);
  }
  if (!ok.length) throw new Error('no contract answered');
  return `${ok.length}/9 curves${bad.length ? ' · missing ' + bad.join(', ') : ''}`;
}
const isoShift = (d, n) => new Date(Date.parse(d) + n * 864e5).toISOString().slice(0, 10);
const ymDiff = (a, b) => { const [ya, ma] = a.split('-').map(Number), [yb, mb] = b.split('-').map(Number); return (ya - yb) * 12 + ma - mb; };
const EIA = { crude: ['PET.WCESTUS1.W', 'US crude ex-SPR', 'mb'], cush: ['PET.W_EPC0_SAX_YCUOK_MBBL.W', 'Cushing crude', 'mb'], gaso: ['PET.WGTSTUS1.W', 'Gasoline', 'mb'],
  dist: ['PET.WDISTUS1.W', 'Distillates', 'mb'], spr: ['PET.WCSSTUS1.W', 'Strategic reserve (SPR)', 'mb'], gas: ['NG.NW2_EPG0_SWO_R48_BCF.W', 'Natural gas storage (L48)', 'bcf'] };
// EIA API v2. The documented /data routes with a series facet come first (one request per route); the
// v1-compatible /seriesid/ route is the fallback. EIA sits behind Akamai, which answers an HTML «Access Denied»
// to a browser User-Agent sent from Node (the TLS fingerprint does not match): ask with an honest client name,
// then Node's default, then the system curl (built into Windows 10+). Errors carry EIA's message, never the key.
const EIA_HDR = [{ 'User-Agent': 'sokovia-terminal/1.0 (+https://github.com/mincatala/sokovia-termianl)', Accept: 'application/json' }, { Accept: 'application/json' }];
const akamai = (t) => /<title>\s*Access Denied/i.test(t);
const curlGet = (u) => new Promise((res, rej) => { import('node:child_process').then(({ execFile }) => execFile(process.platform === 'win32' ? 'curl.exe' : 'curl', ['-s', '-m', '30', '-w', '\n%{http_code}', u], { maxBuffer: 2e7, windowsHide: true }, (e, out) => { if (e) return rej(new Error('curl ' + (e.code || e.message))); const k = out.lastIndexOf('\n'); res({ status: +out.slice(k + 1), text: out.slice(0, k) }); })).catch(rej); });
async function eiaGet(u0) {
  const u = u0.replace(/\[/g, '%5B').replace(/\]/g, '%5D'); let st = 0, t = '';
  for (const h of EIA_HDR) { const r = await fetch(u, { headers: h, signal: AbortSignal.timeout(30000) }).catch((e) => { throw netErr(e); }); st = r.status; t = await r.text(); if (!akamai(t)) break; }
  if (akamai(t)) { try { ({ status: st, text: t } = await curlGet(u)); } catch {} }
  let j = null; try { j = JSON.parse(t); } catch {}
  if (akamai(t)) throw new Error('HTTP ' + st + ': EIA firewall (Akamai) blocked the request from this PC, not the key');
  const em = j?.error?.message || j?.error?.code || (typeof j?.error === 'string' ? j.error : '') || j?.response?.error || (typeof j?.message === 'string' ? j.message : '');
  if (st >= 400 || em) { const m = String(em || t.replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ').trim().slice(0, 120)).split(String(CFG.eiaKey).trim()).join('***'); throw new Error(`HTTP ${st}${m ? ': ' + m : ''}`); }
  return j; }
async function eiaLoad() {
  if (!CFG.eiaKey) throw new Error('add the free EIA key in Sources');
  const since = isoAgo(6 * 365 + 20), key = encodeURIComponent(String(CFG.eiaKey).trim()), errs = [], got = {};
  const routes = [['petroleum/stoc/wstk', ['crude', 'cush', 'gaso', 'dist', 'spr']], ['natural-gas/stor/wkly', ['gas']]];
  for (const [rt, ks] of routes) {
    const f = ks.map((k) => '&facets[series][]=' + EIA[k][0].split('.')[1]).join('');
    try { const j = await eiaGet(`https://api.eia.gov/v2/${rt}/data/?api_key=${key}&frequency=weekly&data[0]=value${f}&start=${since}&sort[0][column]=period&sort[0][direction]=asc&offset=0&length=5000`);
      for (const k of ks) { const sid = EIA[k][0].split('.')[1]; const rows = (j?.response?.data || []).filter((x) => x.series === sid).map((x) => [String(x.period).slice(0, 10), +x.value]).filter((x) => x[0] >= since && isFinite(x[1])).sort((a, b) => (a[0] < b[0] ? -1 : 1)); if (rows.length) got[k] = rows; }
    } catch (e) { errs.push(rt + ' ' + e.message); if (/Akamai/.test(e.message)) throw e; if (/HTTP 40[13]/.test(e.message) && /key/i.test(e.message)) throw new Error('EIA refused the key (' + e.message + '): check it in Sources'); }
    await sleep(400); }
  for (const k of Object.keys(EIA)) { if (got[k]) continue;
    try { const j = await eiaGet(`https://api.eia.gov/v2/seriesid/${EIA[k][0]}?api_key=${key}`);
      const rows = (j?.response?.data || []).map((x) => [String(x.period).slice(0, 10), +x.value]).filter((x) => x[0] >= since && isFinite(x[1])).sort((a, b) => (a[0] < b[0] ? -1 : 1));
      if (rows.length) got[k] = rows; else errs.push(k + ' empty'); } catch (e) { errs.push(k + ' ' + e.message); }
    await sleep(400); }
  Object.assign(CM.inv, got); const n = Object.keys(got).length;
  if (!n) throw new Error(errs[0] || 'no rows');
  return `${n}/6 series · last ${CM.inv.crude?.at(-1)?.[0] || '—'}${n < 6 ? ' · ' + errs.slice(0, 2).join(' · ') : ''}`;
}
async function ccotLoad() {
  const codes = Object.values(CMDTY).map((c) => "'" + c[4] + "'").join(',');
  const u = 'https://publicreporting.cftc.gov/resource/72hh-3qpy.json?$limit=8000&$order=report_date_as_yyyy_mm_dd&$select=report_date_as_yyyy_mm_dd,cftc_contract_market_code,open_interest_all,m_money_positions_long_all,m_money_positions_short_all,prod_merc_positions_long,prod_merc_positions_short,swap_positions_long_all,swap__positions_short_all&$where=' + encodeURIComponent('cftc_contract_market_code in(' + codes + ") AND report_date_as_yyyy_mm_dd > '" + isoAgo(5 * 365) + "'");
  const j = await getJSON(u, { timeout: 40000 }); const o = {};
  for (const [k, c] of Object.entries(CMDTY)) { const a = j.filter((x) => x.cftc_contract_market_code === c[4]).map((x) => { const oi = +x.open_interest_all || 1, p = (l, s) => Math.round((+x[l] - +x[s]) / oi * 1000) / 10;
    return [x.report_date_as_yyyy_mm_dd.slice(0, 10), p('m_money_positions_long_all', 'm_money_positions_short_all'), p('prod_merc_positions_long', 'prod_merc_positions_short'), p('swap_positions_long_all', 'swap__positions_short_all'), +x.open_interest_all]; });
    if (a.length) o[k] = a; }
  if (!Object.keys(o).length) throw new Error('no rows');
  CM.cot = o; return `${Object.keys(o).length}/9 contracts · report ${o.CL?.at(-1)?.[0] || Object.values(o)[0].at(-1)[0]}`;
}
const cmEmit = () => out({ t: 'cmdty', at: Date.now(), crv: CM.crv, hist: CM.hist, inv: CM.inv, cot: CM.cot, names: Object.fromEntries(Object.entries(CMDTY).map(([k, v]) => [k, [v[3], v[5]]])), inames: Object.fromEntries(Object.entries(EIA).map(([k, v]) => [k, [v[1], v[2]]])), eia: !!CFG.eiaKey });
function startCmdty() {
  if (Object.keys(CM.crv).length || Object.keys(CM.cot).length) cmEmit();
  const job = (k, ms, name, fn) => every(ms, async () => { try { status(name, 'ok', await fn()); CM.at[k] = Date.now(); } catch (e) { status(name, CFG.eiaKey || k !== 'inv' ? 'error' : 'off', e.message); } cmSave(); cmEmit(); });
  job('crv', 6 * 3600e3, 'Commodity futures curves (Yahoo)', curveLoad);
  job('inv', 6 * 3600e3, 'EIA inventories', eiaLoad);
  job('cot', 12 * 3600e3, 'CFTC commodities (disaggregated)', ccotLoad);
}
/* ---------- G10 RATES (v69): FX Repricing Engine, tool 1 (Pau, 31 Dec 2026). Per G10 currency: policy rate, market rates at
   3/6/12 months and the 2-year yield, straight from each central bank or debt office (free, no key), plus 9 dollar
   crosses from Yahoo and the fed funds futures path. Same sources and rules as research/sokoresearch/g10.py.
   History kept in g10.json next to the engine (last 800 days); the BoE OIS archive and MoF history are downloaded only
   when that file lacks them, the SNB bond file (6.7 MB, updated monthly) at most once a day.
   Sent as {t:'g10'}, shared by the page as live/g10. "g10": false in config.json turns it off. ---------- */
const G10F = path.join(DIR, 'g10.json');
let G10 = { at: 0, k: {}, fx: {}, zq: [], day: {} }; try { G10 = { ...G10, ...JSON.parse(fs.readFileSync(G10F, 'utf8')) }; } catch {}
const G10_INS = {
  USD: { pol: 'Fed funds target (mid)', r3: 'T-bill 3M', r6: 'T-bill 6M', r12: 'Treasury 1Y', y2: 'Treasury 2Y', fut: 'Fed funds futures (CBOT)' },
  EUR: { pol: 'ECB deposit rate', r3: 'AAA govt curve 3M', r6: 'AAA govt curve 6M', r12: 'AAA govt curve 1Y', y2: 'AAA govt curve 2Y' },
  GBP: { pol: 'Bank Rate', r3: 'SONIA OIS 3M', r6: 'SONIA OIS 6M', r12: 'SONIA OIS 1Y', y2: 'SONIA OIS 2Y' },
  JPY: { pol: 'BoJ policy rate', r12: 'JGB 1Y', y2: 'JGB 2Y' },
  AUD: { pol: 'RBA cash rate target', r3: 'OIS 3M (bank bills − 20 bp since 2023)', r6: 'OIS 6M (bank bills − 32 bp since 2023)', y2: 'ACGB 2Y' },
  CAD: { pol: 'BoC target overnight', r3: 'T-bill 3M', r6: 'T-bill 6M', r12: 'T-bill 1Y', y2: 'GoC 2Y benchmark' },
  CHF: { pol: 'SNB policy rate', r12: 'Confederation 1Y', y2: 'Confederation 2Y' },
  NOK: { pol: 'Norges Bank key rate', r3: 'T-bill 3M', r6: 'T-bill 6M', r12: 'T-bill 12M', y2: 'Govt 2Y (12M bill / 3Y bond mean)' },
  SEK: { pol: 'Riksbank policy rate', r3: 'T-bill 3M', r6: 'T-bill 6M', y2: 'Govt bond 2Y' },
  NZD: { pol: 'RBNZ OCR' },
};
const G10_NM = { USD: ['US dollar', 'Fed'], EUR: ['Euro', 'ECB'], GBP: ['British pound', 'BoE'], JPY: ['Japanese yen', 'BoJ'], CHF: ['Swiss franc', 'SNB'], CAD: ['Canadian dollar', 'BoC'], AUD: ['Australian dollar', 'RBA'], NZD: ['New Zealand dollar', 'RBNZ'], NOK: ['Norwegian krone', 'Norges Bank'], SEK: ['Swedish krona', 'Riksbank'] };
// policy rates with no free daily feed (decision date → rate), checked against the banks' statements
const G10_POL = { JPY: [['2025-01-24', 0.5], ['2025-12-19', 0.75], ['2026-06-16', 1.0], ['2026-09-18', 1.25], ['2026-12-18', 1.5]],
  NZD: [['2025-10-08', 2.5], ['2025-11-26', 2.25], ['2026-07-08', 2.5], ['2026-09-02', 2.75], ['2026-12-09', 3.0]] };
// 2027 decision days: Fed (federalreserve.gov), BoC (bankofcanada.ca), Norges Bank (norges-bank.no); the rest macrosetup.com / interestratedecision.com, 31 Dec 2026
const G10_MEET = {
  USD: ['2027-01-27', '2027-03-17', '2027-04-28', '2027-06-09', '2027-07-28', '2027-09-15', '2027-11-17'],
  EUR: ['2027-02-04', '2027-03-18', '2027-04-29', '2027-06-10', '2027-07-22', '2027-09-09', '2027-10-28', '2027-12-16'],
  GBP: ['2027-02-04', '2027-03-18', '2027-04-29', '2027-06-17', '2027-07-29', '2027-09-16', '2027-11-04', '2027-12-16'],
  JPY: ['2027-01-22', '2027-03-18', '2027-04-28', '2027-06-11', '2027-07-22', '2027-09-22', '2027-10-29', '2027-12-17'],
  CHF: ['2027-03-18', '2027-06-24', '2027-09-23', '2027-12-16'],
  CAD: ['2027-01-27', '2027-03-03', '2027-04-28', '2027-06-02', '2027-07-21', '2027-09-08', '2027-10-27', '2027-12-08'],
  AUD: ['2027-02-09', '2027-03-23', '2027-05-04', '2027-06-22', '2027-08-10', '2027-09-28', '2027-11-02', '2027-12-14'],
  NZD: ['2027-02-10', '2027-03-17', '2027-05-05', '2027-06-16', '2027-08-04', '2027-09-15', '2027-10-27', '2027-12-08'],
  NOK: ['2027-01-21', '2027-03-18', '2027-05-05', '2027-06-17', '2027-08-19', '2027-09-23', '2027-11-04', '2027-12-16'],
  SEK: ['2027-02-03', '2027-03-24', '2027-05-05', '2027-06-22', '2027-08-18', '2027-09-22', '2027-11-03', '2027-12-15'],
};
const G10_FX = { EUR: ['EURUSD=X', 1], GBP: ['GBPUSD=X', 1], AUD: ['AUDUSD=X', 1], NZD: ['NZDUSD=X', 1], JPY: ['JPY=X', -1], CHF: ['CHF=X', -1], CAD: ['CAD=X', -1], NOK: ['NOK=X', -1], SEK: ['SEK=X', -1] };
// rows as arrays (quote-aware; sep ',' or ';'): csvRows gives objects keyed by the first line, which these files do not have
function g10Rows(t, sep = ',') { const out = []; let row = [], f = '', q = false; t = t.replace(/^\uFEFF/, '');
  for (let i = 0; i < t.length; i++) { const c = t[i]; if (q) { if (c === '"') { if (t[i + 1] === '"') { f += '"'; i++; } else q = false; } else f += c; }
    else if (c === '"') q = true; else if (c === sep) { row.push(f); f = ''; } else if (c === '\n' || c === '\r') { if (c === '\r' && t[i + 1] === '\n') i++; row.push(f); out.push(row); row = []; f = ''; } else f += c; }
  if (f || row.length) { row.push(f); out.push(row); } return out; }
const g10Day = (d) => new Date(Date.now() - d * 864e5).toISOString().slice(0, 10);
const g10Put = (c, k, pairs) => { const m = ((G10.k[c] ||= {})[k] ||= {}); let n = 0; for (const [d, v] of pairs) { const x = +v; if (d && isFinite(x) && String(v).trim() !== '') { m[d] = Math.round(x * 1e4) / 1e4; n++; } } return n; };
const g10Table = (c) => { const t = G10_POL[c], out = []; for (let d = new Date(t[0][0]); d <= new Date(); d = new Date(+d + 864e5)) { const s = d.toISOString().slice(0, 10), w = d.getUTCDay(); if (w === 0 || w === 6) continue; let v = null; for (const [dd, r] of t) if (dd <= s) v = r; out.push([s, v]); } return out; };
async function g10Fred(id) { const t = await fredText(id, g10Day(820)); return t.split('\n').slice(1).map((l) => l.split(',')).filter((r) => r[1] && r[1] !== '.'); }
async function g10Ecb(key) { const t = await getText(`https://data-api.ecb.europa.eu/service/data/${key}?format=csvdata&startPeriod=${g10Day(820)}`, { timeout: 30000 }); return csvRows(t).map((r) => [r.TIME_PERIOD, r.OBS_VALUE]); }
const G10_JOB = {
  USD: async () => { const up = await g10Fred('DFEDTARU'), lo = new Map((await g10Fred('DFEDTARL')).map((r) => [r[0], +r[1]])); g10Put('USD', 'pol', up.filter((r) => lo.has(r[0])).map((r) => [r[0], (+r[1] + lo.get(r[0])) / 2]));
    for (const [k, id] of [['r3', 'DGS3MO'], ['r6', 'DGS6MO'], ['r12', 'DGS1'], ['y2', 'DGS2']]) { g10Put('USD', k, await g10Fred(id)); await sleep(400); }
    const code = 'FGHJKMNQUVXZ', t = new Date(), zq = []; for (let k = 0; k < 13; k++) { const y = t.getUTCFullYear() + Math.floor((t.getUTCMonth() + k) / 12), m = (t.getUTCMonth() + k) % 12; try { zq.push([`${y}-${String(m + 1).padStart(2, '0')}`, Math.round((100 - await yahooLast(`ZQ${code[m]}${String(y).slice(2)}.CBT`)) * 1e4) / 1e4]); } catch {} }
    if (zq.length > 6) G10.zq = zq; return `y2 ${up.length ? 'ok' : '—'} · futures ${zq.length} months`; },
  EUR: async () => { g10Put('EUR', 'pol', await g10Ecb('FM/D.U2.EUR.4F.KR.DFR.LEV')); for (const [k, t] of [['r3', '3M'], ['r6', '6M'], ['r12', '1Y'], ['y2', '2Y']]) g10Put('EUR', k, await g10Ecb(`YC/B.U2.EUR.4F.G_N_A.SV_C_YM.SR_${t}`)); return 'ok'; },
  GBP: async () => { const t = await getText(`https://www.bankofengland.co.uk/boeapps/database/_iadb-fromshowcolumns.asp?csv.x=yes&Datefrom=01/Jan/${new Date().getUTCFullYear() - 2}&Dateto=now&SeriesCodes=IUDBEDR&CSVF=TN&UsingCodes=Y&VPD=Y&VFD=N`, { timeout: 30000 });
    g10Put('GBP', 'pol', t.split('\n').slice(1).map((l) => l.split(',')).filter((r) => r[1]).map((r) => { const d = new Date(r[0] + ' UTC'); return [isNaN(d) ? null : d.toISOString().slice(0, 10), r[1]]; }));
    const have = Object.keys(G10.k.GBP?.y2 || {}).sort()[0];
    const urls = ['https://www.bankofengland.co.uk/-/media/boe/files/statistics/yield-curves/latest-yield-curve-data.zip']; if (!have || have > g10Day(500)) urls.unshift('https://www.bankofengland.co.uk/-/media/boe/files/statistics/yield-curves/oisddata.zip');
    let n = 0; for (const u of urls) { const zb = Buffer.from(await (await req(u, { timeout: 180000 })).arrayBuffer()); const names = Object.keys(unzipNames(zb)).filter((f) => /^ois.*(present|current)/i.test(f));
      for (const f of names) { const xb = await unzipBuf(zb, f); const rows = await xlsxSheet(xb, '3. spot, short end', ['A', 'D', 'G', 'M', 'Y']); const hd = rows.find((r) => Math.abs(r.D - 0.25) < 1e-6 && Math.abs(r.G - 0.5) < 1e-6 && Math.abs(r.M - 1) < 1e-6 && Math.abs(r.Y - 2) < 1e-6); if (!hd) throw new Error('BoE OIS layout changed');
        for (const r of rows) if (r.A > 30000) { const d = xlDate(r.A); n += g10Put('GBP', 'r3', [[d, r.D]]) + g10Put('GBP', 'r6', [[d, r.G]]) + g10Put('GBP', 'r12', [[d, r.M]]) + g10Put('GBP', 'y2', [[d, r.Y]]); } } }
    return `OIS ${n / 4 | 0} days (BoE publishes the curve about two weeks late)`; },
  JPY: async () => { const pick = (t) => t.split('\n').filter((l) => /^\d{4}\//.test(l)).map((l) => l.split(',')).map((r) => { const [y, m, d] = r[0].split('/'); return [`${y}-${m.padStart(2, '0')}-${d.trim().padStart(2, '0')}`, r[1], r[2]]; });
    let R = pick(await getText('https://www.mof.go.jp/english/policy/jgbs/reference/interest_rate/jgbcme.csv', { timeout: 30000 }));
    if (Object.keys(G10.k.JPY?.y2 || {}).length < 300) R = pick(await getText('https://www.mof.go.jp/english/policy/jgbs/reference/interest_rate/historical/jgbcme_all.csv', { timeout: 120000 })).filter((r) => r[0] >= g10Day(820)).concat(R);
    g10Put('JPY', 'r12', R.map((r) => [r[0], r[1]])); g10Put('JPY', 'y2', R.map((r) => [r[0], r[2]])); g10Put('JPY', 'pol', g10Table('JPY')); return 'ok'; },
  AUD: async () => { const rba = async (tab) => { const R = g10Rows(await getText(`https://www.rba.gov.au/statistics/tables/csv/${tab}-data.csv`, { timeout: 60000 })); const ids = R.find((r) => r[0] === 'Series ID') || []; return { ids, rows: R.filter((r) => /^\d{2}-[A-Z][a-z]{2}-\d{4}$/.test(r[0])).map((r) => { const d = new Date(r[0] + ' UTC'); return [d.toISOString().slice(0, 10), r]; }).filter(([d]) => d >= g10Day(820)) }; };
    const f1 = await rba('f1'), f2 = await rba('f2'); const col = (T, id, adj = 0) => { const j = T.ids.indexOf(id); return T.rows.map(([d, r]) => [d, r[j] !== '' && r[j] != null ? +r[j] - adj : '']); };
    g10Put('AUD', 'pol', col(f1, 'FIRMMCRTD')); g10Put('AUD', 'r3', col(f1, 'FIRMMBAB90D', 0.20)); g10Put('AUD', 'r6', col(f1, 'FIRMMBAB180D', 0.32)); g10Put('AUD', 'y2', col(f2, 'FCMYGBAG2D')); return 'ok'; },
  CAD: async () => { const ids = ['V39079', 'TB.CDN.90D.MID', 'TB.CDN.180D.MID', 'TB.CDN.1Y.MID', 'BD.CDN.2YR.DQ.YLD'], j = await getJSON(`https://www.bankofcanada.ca/valet/observations/${ids.join(',')}/json?start_date=${g10Day(820)}`, { timeout: 30000 });
    const o = j.observations || []; ['pol', 'r3', 'r6', 'r12', 'y2'].forEach((k, i) => g10Put('CAD', k, o.filter((x) => x[ids[i]]?.v != null).map((x) => [x.d, x[ids[i]].v]))); return 'ok'; },
  CHF: async () => { if (G10.day.CHF === g10Day(0) && Object.keys(G10.k.CHF?.y2 || {}).length) return 'checked today';
    const snb = async (cube) => g10Rows(await getText(`https://data.snb.ch/api/cube/${cube}/data/csv/en`, { timeout: 180000 }), ';').filter((r) => /^\d{4}-\d{2}/.test(r[0]));
    const by = {}; for (const r of await snb('rendoeid')) if (r[0] >= g10Day(820) && r[3] !== '') ((by[r[0]] ||= {})[r[1]] ||= {})[r[2]] = +r[3];
    const ip = (b, m) => { const p = Object.values(b).filter((x) => isFinite(x.R1) && isFinite(x.LZ)).sort((a, c) => a.LZ - c.LZ); for (let i = 1; i < p.length; i++) if (p[i - 1].LZ <= m && m <= p[i].LZ) return p[i - 1].R1 + (p[i].R1 - p[i - 1].R1) * (m - p[i - 1].LZ) / (p[i].LZ - p[i - 1].LZ); return null; };
    const ds = Object.keys(by).sort(); g10Put('CHF', 'r12', ds.map((d) => [d, ip(by[d], 1) ?? ''])); g10Put('CHF', 'y2', ds.map((d) => [d, ip(by[d], 2) ?? '']));
    const pol = (await snb('snboffzisa')).filter((r) => r[1] === 'LZ' && r[2] !== ''); const daily = []; for (let d = new Date(g10Day(820)); d <= new Date(); d = new Date(+d + 864e5)) { const s = d.toISOString().slice(0, 10), w = d.getUTCDay(); if (w === 0 || w === 6) continue; let v = ''; for (const r of pol) if (r[0] <= s.slice(0, 7)) v = r[2]; daily.push([s, v]); }
    g10Put('CHF', 'pol', daily); G10.day.CHF = g10Day(0); return `bonds to ${ds.at(-1)} (SNB publishes monthly)`; },
  NOK: async () => { const nb = async (flow, key) => { const t = await getText(`https://data.norges-bank.no/api/data/${flow}/${key}?format=csv&startPeriod=${g10Day(820)}&locale=en`, { timeout: 30000 }); const R = g10Rows(t, ';'); const h = R[0] || [], i = h.indexOf('TIME_PERIOD'), j = h.indexOf('OBS_VALUE'); return R.slice(1).map((r) => [r[i], String(r[j] ?? '').replace(/,/g, '')]); };
    g10Put('NOK', 'pol', await nb('IR', 'B.KPRA.SD.')); for (const [k, t] of [['r3', '3M'], ['r6', '6M'], ['r12', '12M']]) g10Put('NOK', k, await nb('GOVT_GENERIC_RATES', `B.${t}.TBIL.`));
    const y3 = new Map(await nb('GOVT_GENERIC_RATES', 'B.3Y.GBON.')); g10Put('NOK', 'y2', Object.entries(G10.k.NOK.r12 || {}).filter(([d]) => y3.has(d)).map(([d, v]) => [d, (v + +y3.get(d)) / 2])); return 'ok'; },
  SEK: async () => { for (const [k, id] of [['pol', 'SECBREPOEFF'], ['r3', 'SETB3MBENCH'], ['r6', 'SETB6MBENCH'], ['y2', 'SEGVB2YC']]) { const j = await getJSON(`https://api.riksbank.se/swea/v1/Observations/${id}/${g10Day(820)}/${g10Day(0)}`, { timeout: 30000 }); g10Put('SEK', k, (j || []).map((x) => [x.date, x.value])); await sleep(1500); } return 'ok'; },
  NZD: async () => { g10Put('NZD', 'pol', g10Table('NZD')); return 'policy rate only (RBNZ blocks scripts)'; },
};
const G10_SRC = { USD: 'FRED + fed funds futures', EUR: 'ECB Data Portal', GBP: 'Bank of England', JPY: 'Japan MoF', AUD: 'RBA', CAD: 'Bank of Canada Valet', CHF: 'SNB data portal', NOK: 'Norges Bank', SEK: 'Riksbank SWEA', NZD: 'RBNZ (table)' };
function unzipNames(buf) { const out = {}; let e = buf.length - 22; while (e >= 0 && buf.readUInt32LE(e) !== 0x06054b50) e--; if (e < 0) throw new Error('not a zip'); const n = buf.readUInt16LE(e + 10); let p = buf.readUInt32LE(e + 16); for (let i = 0; i < n; i++) { const nl = buf.readUInt16LE(p + 28), xl = buf.readUInt16LE(p + 30), cl = buf.readUInt16LE(p + 32); out[buf.toString('utf8', p + 46, p + 46 + nl)] = 1; p += 46 + nl + xl + cl; } return out; }
async function unzipBuf(buf, name) { // one entry as raw bytes (unzipEntries returns text; an xlsx inside a zip needs its bytes)
  const zlib = await import('node:zlib'); let e = buf.length - 22; while (e >= 0 && buf.readUInt32LE(e) !== 0x06054b50) e--; const n = buf.readUInt16LE(e + 10); let p = buf.readUInt32LE(e + 16);
  for (let i = 0; i < n; i++) { const meth = buf.readUInt16LE(p + 10), csz = buf.readUInt32LE(p + 20), nl = buf.readUInt16LE(p + 28), xl = buf.readUInt16LE(p + 30), cl = buf.readUInt16LE(p + 32), off = buf.readUInt32LE(p + 42); const nm = buf.toString('utf8', p + 46, p + 46 + nl); p += 46 + nl + xl + cl;
    if (nm !== name) continue; const ln = buf.readUInt16LE(off + 26), lx = buf.readUInt16LE(off + 28), d = buf.subarray(off + 30 + ln + lx, off + 30 + ln + lx + csz); return meth === 8 ? zlib.inflateRawSync(d) : Buffer.from(d); }
  throw new Error('zip entry not found: ' + name); }
function g10Pack(m, days, nd) { const ks = Object.keys(m || {}).filter((d) => d >= g10Day(days)).sort(); if (!ks.length) return null; const gaps = []; for (let i = 1; i < ks.length; i++) gaps.push(Math.round((Date.parse(ks[i]) - Date.parse(ks[i - 1])) / 864e5)); return [ks[0], gaps, ks.map((d) => Math.round(m[d] * 10 ** nd) / 10 ** nd)]; }
function g10Emit(days = 560) {
  const ccy = {}; for (const c of Object.keys(G10_NM)) { const k = {}; for (const kk of ['pol', 'r3', 'r6', 'r12', 'y2']) { const p = g10Pack(G10.k[c]?.[kk], days, 3); if (p) k[kk] = p; } ccy[c] = { n: G10_NM[c][0], cb: G10_NM[c][1], ins: G10_INS[c], k, meet: G10_MEET[c] }; }
  if (G10.zq?.length) ccy.USD.zq = G10.zq;
  const fx = {}; for (const c in G10_FX) { const p = g10Pack(G10.fx[c], days, 6); if (p) fx[c] = p; }
  out({ t: 'g10', asof: new Date(G10.at || Date.now()).toISOString().slice(0, 19) + '+00:00', src: 'engine', ccy, fx });
}
function g10Save() { const cut = g10Day(800); for (const c in G10.k) for (const k in G10.k[c]) for (const d in G10.k[c][k]) if (d < cut) delete G10.k[c][k][d]; for (const c in G10.fx) for (const d in G10.fx[c]) if (d < cut) delete G10.fx[c][d]; try { fs.writeFileSync(G10F, JSON.stringify(G10)); } catch {} }
async function g10Run() {
  for (const c of Object.keys(G10_JOB)) { try { status('G10 rates · ' + G10_SRC[c], 'ok', await G10_JOB[c]()); } catch (e) { status('G10 rates · ' + G10_SRC[c], 'error', e.message); } }
  let n = 0; for (const [c, [sym, sg]] of Object.entries(G10_FX)) { try { const s = await yahooDaily(sym, '2y'); const m = (G10.fx[c] ||= {}); for (const [d, v] of s) if (v > 0) { m[d] = Math.round((sg > 0 ? v : 1 / v) * 1e8) / 1e8; } n++; } catch {} await sleep(300); }
  status('G10 crosses (Yahoo)', n ? 'ok' : 'error', `${n}/9 dollar pairs`);
  G10.at = Date.now(); g10Save(); g10Emit();
}
function startG10() { if (CFG.g10 === false) return; if (G10.at) setTimeout(() => g10Emit(), 15000); setTimeout(() => g10Run().catch(() => {}), 120000); setInterval(() => g10Run().catch(() => {}), 6 * 3600e3); }
/* ---------- BANKS (v67): US bank stress, Pau's «Monitor bancario» (Sokovia_Bancos_Datos.zip, 30 Dec 2026) ported to the engine.
   1. Balance sheets: FDIC BankFind financials (no key) for the last three quarter ends, every insured bank (INSALL = 1).
      Each bank gets a 0-100 score from five parts: liquidity, funding, capital, credit, margin (same cut-offs and weights
      as core.py). The quarter's system summary (mean score, share of banks and of assets with a score of 50 or more)
      is appended to the 2006-2026 history computed by the zip (BK_SEED).
   2. Daily stress index (stress.py): balances 25 % (enters 60 days after the quarter end), deposits 18 % (Fed H.8),
      funding 22 % (discount window, reserves, SOFR − IORB), bank stocks 20 % (KRE, KBE against SPY and XLF) and
      general risk 15 % (VIX, HYG/LQD, NFCI). FRED and Yahoo, each with its publication lag.
   3. Listed banks: the holding companies traded on a US exchange (BK_TICK, 316 groups matched by RSSD holding id or
      FDIC CERT, checked against Yahoo on 30 Dec 2026), their subsidiaries added up, plus the stock (Yahoo daily, 1 year).
   Sent as {t:'banks'}; the page shares it as live/banks (listed banks) and live/bankd (daily index and system).
   "banks": false in config.json turns it off. ---------- */
const BK_DIR = path.join(DIR, 'banks');
const BK = { at: 0, q: null, list: [], sys: [], d: null, now: null, liq: null, err: {}, px: {}, pxAt: 0 };
const BK_FIELDS = 'CERT,REPDTE,NAME,STALP,CITY,ASSET,DEP,DEPDOM,DEPUNINS,CHBAL,SC,SCHA,SCHF,SCAF,SCAA,LNLSNET,LNCOMRE,BRO,OTHBOR,OTHBFHLB,NCLNLSR,EQTOT,INTAN,ROA,NIMY,RBC1AAJ,NAMEHCR,RSSDHCR,INSALL,BKCLASS,LNRECONS,LNREMULT,LNRENRES,LNRENROT';
const BK_SEED_COLS = ['fecha', 'n', 'validos', 'n50', 'breadth', 'asset50', 'empeoran', 'media', 'ponderado', 'htm', 'afs', 'gap30', 'activos', 'depositos', 'liq', 'fondeo', 'solv', 'credito', 'margen'];
const BK_SEED = [["2006-12-31",8680,8677,335,3.861,8.008,0.0,25.607,35.428,1.7,15.8,33.9,11861.9,7825.2,38.548,24.647,14.965,24.55,20.967],["2007-03-31",8649,8648,131,1.515,4.687,36.3,24.396,32.606,1.4,12.4,48.9,11982.3,7895.4,39.414,20.387,14.624,21.9,22.864],["2007-06-30",8615,8613,151,1.753,4.572,58.214,24.985,32.085,2.5,29.6,40.8,12261.4,8035.6,39.726,21.855,14.746,22.636,22.713],["2007-09-30",8559,8559,203,2.372,6.387,51.222,25.183,33.868,1.3,19.1,41.2,12706.1,8180.2,40.13,21.753,14.013,24.025,23.065],["2007-12-31",8534,8534,310,3.633,8.53,52.605,25.596,35.595,1.1,15.2,47.9,13033.9,8415.4,39.847,21.52,14.391,25.478,25.034],["2008-03-31",8494,8491,370,4.358,7.764,53.814,26.161,37.306,0.4,28.7,47.9,13369.3,8565.8,39.416,21.3,14.526,28.126,27.245],["2008-06-30",8451,8451,499,5.905,10.895,63.485,27.515,38.51,1.3,45.7,43.3,13300.4,8572.7,39.997,23.844,15.401,29.446,28.67],["2008-09-30",8384,8383,576,6.871,10.314,58.627,28.448,38.839,2.5,65.5,40.6,13572.5,8727.8,40.579,24.403,15.587,31.641,30.794],["2008-12-31",8305,8305,670,8.067,7.612,49.288,28.486,39.234,7.3,62.6,31.3,13841.1,9035.7,38.179,22.763,16.373,34.715,34.016],["2009-03-31",8247,8247,649,7.87,8.345,47.401,28.194,39.3,13.6,50.7,33.8,13526.2,8953.9,35.884,21.852,16.384,37.605,33.871],["2009-06-30",8195,8195,692,8.444,9.307,56.251,28.836,38.282,10.5,39.0,22.2,13279.7,9021.1,35.111,23.367,16.687,38.333,36.451],["2009-09-30",8099,8099,385,4.754,4.053,28.619,25.729,35.645,3.7,12.2,11.4,13226.0,9101.1,27.906,18.334,15.968,38.891,36.56],["2009-12-31",8012,8012,398,4.968,6.073,45.199,25.324,34.045,1.1,12.1,9.8,13086.8,9226.8,26.439,16.673,17.044,38.827,38.08],["2010-03-31",7934,7933,250,3.151,3.549,43.039,24.281,31.733,0.7,6.4,6.6,13336.0,9199.0,24.618,17.0,16.407,39.292,31.939],["2010-06-30",7830,7830,211,2.695,2.915,47.88,23.861,30.678,0.5,3.2,7.0,13199.5,9141.1,23.982,17.261,15.684,38.376,31.923],["2010-09-30",7761,7761,178,2.294,1.006,42.702,23.231,29.324,0.4,1.3,8.9,13372.7,9273.8,23.214,16.528,15.036,38.041,31.404],["2010-12-31",7658,7658,185,2.416,0.853,45.879,22.827,26.726,0.7,6.0,10.4,13318.9,9423.0,21.68,15.297,16.105,37.535,32.827],["2011-03-31",7574,7573,90,1.188,0.664,38.246,21.389,25.153,0.6,5.8,7.8,13414.2,9602.6,19.204,13.829,15.584,37.299,29.889],["2011-06-30",7513,7513,79,1.052,0.46,50.446,21.327,24.5,0.4,1.4,8.4,13602.0,9765.8,19.082,15.863,14.411,36.071,29.275],["2011-09-30",7437,7437,72,0.968,0.56,38.241,20.177,23.252,0.8,1.0,8.5,13811.9,10000.4,18.304,13.845,13.45,35.275,28.311],["2011-12-31",7357,7357,88,1.196,0.659,47.56,19.986,23.656,0.9,1.3,6.8,13891.3,10186.4,17.868,13.601,13.886,34.207,29.069],["2012-03-31",7308,7308,25,0.342,1.014,37.753,18.652,22.98,0.7,1.0,8.3,13925.4,10261.2,16.155,11.875,13.136,34.154,26.06],["2012-06-30",7245,7245,22,0.304,0.079,57.198,19.203,23.359,0.7,0.8,8.5,14030.8,10322.7,17.102,15.265,12.427,32.139,25.921],["2012-09-30",7181,7181,19,0.265,0.936,42.933,18.581,22.205,0.5,0.5,8.1,14222.9,10504.4,17.21,13.812,11.712,31.612,25.589],["2012-12-31",7083,7083,24,0.339,0.223,42.821,18.094,22.445,0.4,0.5,13.0,14450.4,10817.5,16.641,12.106,12.407,30.736,26.448],["2013-03-31",7019,7019,18,0.256,1.013,57.045,18.826,26.371,0.4,0.5,17.6,14423.8,10819.4,16.983,14.643,12.267,30.435,27.421],["2013-06-30",6940,6939,19,0.274,0.034,60.254,19.64,27.086,5.2,11.1,17.7,14409.8,10780.6,18.538,17.498,12.603,28.994,26.385],["2013-09-30",6891,6890,10,0.145,0.013,43.417,19.166,26.103,5.5,11.5,11.9,14603.6,11028.4,19.179,15.645,12.362,28.531,26.028],["2013-12-31",6812,6812,24,0.352,0.106,49.347,19.109,26.602,9.3,20.7,17.7,14730.8,11192.2,20.135,15.147,12.765,26.899,26.387],["2014-03-31",6730,6730,9,0.134,0.069,40.802,18.383,26.012,5.2,13.3,9.9,14909.9,11317.9,19.389,13.826,12.079,26.495,26.521],["2014-06-30",6656,6656,10,0.15,0.213,60.352,19.134,25.666,1.8,3.4,11.1,15171.9,11490.3,21.072,17.275,11.174,25.358,25.244],["2014-09-30",6589,6589,9,0.137,0.246,47.959,19.012,25.62,2.6,6.5,24.4,15348.7,11596.7,22.236,16.697,10.736,24.835,24.464],["2014-12-31",6509,6509,9,0.138,0.216,45.245,18.646,25.155,0.5,3.8,15.1,15553.7,11764.0,22.775,15.569,10.804,23.462,24.602],["2015-03-31",6419,6419,6,0.093,0.19,44.602,18.231,24.504,0.2,3.7,17.9,15778.0,11958.4,22.089,14.889,10.372,23.375,24.968],["2015-06-30",6348,6348,8,0.126,0.451,65.658,19.417,25.887,1.4,5.0,20.5,15753.6,11932.4,23.859,18.455,10.376,23.025,24.109],["2015-09-30",6270,6270,7,0.112,0.462,43.771,18.962,25.001,0.3,4.1,19.2,15800.1,11990.4,24.647,17.215,9.776,22.229,23.453],["2015-12-31",6182,6182,11,0.178,0.49,45.649,18.703,25.153,1.7,8.7,23.8,15967.7,12190.0,24.937,15.536,10.21,21.97,23.836],["2016-03-31",6122,6122,4,0.065,0.176,50.686,18.89,25.026,0.3,2.9,22.9,16293.3,12429.5,24.722,16.507,9.785,22.475,23.849],["2016-06-30",6058,6058,3,0.05,0.178,55.629,19.277,25.289,0.3,1.9,26.0,16534.0,12528.1,25.912,18.077,9.314,21.835,23.008],["2016-09-30",5980,5980,6,0.1,0.186,45.401,18.984,24.613,0.2,1.8,23.4,16766.6,12798.8,26.301,16.691,9.218,21.956,22.559],["2016-12-31",5913,5913,14,0.237,0.241,53.306,19.17,25.603,7.6,18.7,22.3,16779.7,12894.6,26.582,16.188,10.386,21.593,23.041],["2017-03-31",5856,5856,7,0.12,0.222,46.276,18.965,24.447,7.0,14.9,21.1,16965.6,13083.8,25.839,16.041,10.058,21.854,23.466],["2017-06-30",5787,5787,10,0.173,0.057,60.48,19.703,25.181,3.8,8.0,22.9,17069.5,13105.3,27.45,18.831,9.377,21.368,22.235],["2017-09-30",5738,5738,6,0.105,0.044,46.67,19.505,24.652,3.1,6.6,28.1,17242.5,13219.3,27.962,18.087,9.065,21.477,21.33],["2017-12-31",5670,5670,12,0.212,0.137,50.908,19.552,25.305,6.9,14.6,27.9,17415.4,13399.2,28.176,17.224,9.684,20.858,23.168],["2018-03-31",5606,5606,9,0.161,0.054,46.225,19.429,24.502,21.1,37.5,26.7,17530.3,13528.9,28.032,17.399,9.827,21.762,19.932],["2018-06-30",5542,5542,5,0.09,0.024,56.715,19.825,25.337,26.4,43.1,29.8,17532.9,13468.7,29.203,19.043,9.49,21.13,18.736],["2018-09-30",5477,5477,6,0.11,0.042,50.365,19.804,24.971,32.9,53.2,36.4,17672.8,13573.6,30.132,18.606,9.21,21.142,17.872],["2018-12-31",5406,5405,6,0.111,0.08,41.525,19.152,24.942,18.0,31.0,43.7,17943.0,13866.2,29.619,17.082,8.899,20.581,18.145],["2019-03-31",5362,5362,5,0.093,0.034,44.907,18.905,25.168,4.7,10.7,34.1,18090.0,13925.7,28.81,16.855,8.189,21.12,18.84],["2019-06-30",5303,5303,5,0.094,0.012,53.869,19.155,24.488,0.3,0.7,38.8,18265.9,14039.7,29.613,18.495,7.475,20.421,18.074],["2019-09-30",5258,5258,7,0.133,0.025,41.987,18.584,24.428,0.1,0.4,42.0,18481.9,14276.9,29.271,17.02,7.21,20.308,17.697],["2019-12-31",5177,5176,5,0.097,0.014,49.092,18.512,24.496,0.2,0.4,46.2,18645.7,14535.9,28.963,16.63,7.473,20.158,18.413],["2020-03-31",5116,5115,11,0.215,0.928,55.212,19.049,26.249,0.7,2.6,38.9,20255.2,15778.7,27.456,17.084,7.726,21.478,23.488],["2020-06-30",5066,5066,3,0.059,0.002,37.586,18.062,26.704,0.3,0.2,36.7,21139.3,16962.2,25.442,14.292,10.397,20.052,22.315],["2020-09-30",5033,5033,7,0.139,0.102,60.731,18.758,26.342,0.2,0.1,40.2,21209.4,17118.4,25.147,17.742,10.422,19.54,22.252],["2020-12-31",5002,5002,12,0.24,0.398,34.087,17.385,24.838,0.1,0.0,38.0,21868.8,17823.6,21.562,15.617,10.746,19.244,22.62],["2021-03-31",4978,4978,1,0.02,0.174,39.638,16.42,22.613,8.3,5.0,30.5,22546.9,18459.0,18.994,13.907,12.154,18.643,21.653],["2021-06-30",4950,4950,4,0.081,0.079,57.793,16.82,22.99,2.3,1.1,34.3,22774.4,18730.9,18.302,17.123,11.953,17.964,21.009],["2021-09-30",4914,4914,1,0.02,0.0,45.234,16.292,22.241,6.7,3.1,42.6,23251.9,19167.0,17.328,16.672,11.512,17.639,20.841],["2021-12-31",4839,4839,5,0.103,0.034,54.226,16.404,22.995,14.5,12.9,54.6,23719.7,19702.0,17.465,15.968,12.366,17.286,22.126],["2022-03-31",4796,4796,3,0.063,0.131,74.066,18.323,26.072,141.5,152.4,57.2,23973.1,19932.3,18.136,16.071,16.399,18.242,28.796],["2022-06-30",4771,4770,7,0.147,0.092,78.531,20.728,29.987,241.5,228.2,73.9,23717.4,19563.0,22.519,19.636,18.908,18.956,26.169],["2022-09-30",4746,4746,10,0.211,0.083,66.217,22.136,31.213,368.0,320.2,87.4,23626.9,19357.4,26.108,20.681,20.913,19.548,23.189],["2022-12-31",4706,4706,15,0.319,0.556,54.837,22.644,30.778,340.6,277.3,76.3,23595.4,19215.1,28.192,22.758,19.341,19.226,21.915],["2023-03-31",4672,4672,14,0.3,1.132,38.664,21.696,29.202,284.1,231.8,14.8,23715.1,18743.1,27.098,21.915,17.655,19.173,21.074],["2023-06-30",4645,4645,20,0.431,0.207,62.029,22.643,28.997,309.3,249.1,17.4,23460.9,18644.7,28.543,23.8,17.72,19.452,21.575],["2023-09-30",4614,4614,19,0.412,0.128,54.488,22.952,30.108,390.1,293.8,18.1,23408.3,18554.3,29.768,21.847,18.918,20.358,22.219],["2023-12-31",4587,4587,22,0.48,0.146,38.181,22.126,27.675,273.9,203.9,18.2,23666.4,18814.1,29.59,21.588,15.998,19.26,23.452],["2024-03-31",4568,4568,21,0.46,0.158,53.887,22.463,28.13,305.1,211.5,16.8,23957.7,18998.1,29.375,21.053,16.162,20.398,26.295],["2024-06-30",4538,4538,17,0.375,0.133,55.84,22.922,28.927,309.5,203.5,16.1,23888.1,18807.6,30.564,22.484,15.499,20.636,25.375],["2024-09-30",4517,4517,9,0.199,0.102,33.326,21.667,26.695,226.5,139.3,12.6,24212.0,19066.3,29.656,20.568,13.326,20.507,24.887],["2024-12-31",4487,4486,13,0.29,0.096,56.614,22.232,27.644,298.7,182.2,13.9,24100.9,19214.5,30.906,20.124,14.878,20.732,24.711],["2025-03-31",4462,4462,13,0.291,0.075,38.206,21.385,26.706,261.9,151.7,13.3,24537.7,19468.9,29.819,19.299,13.817,21.247,22.43],["2025-06-30",4421,4420,13,0.294,0.059,57.321,22.018,26.615,251.9,144.0,13.4,24988.6,19663.9,31.035,21.629,13.142,21.675,20.602],["2025-09-30",4379,4379,7,0.16,0.02,37.963,21.14,26.907,222.3,116.2,11.2,25113.2,19749.8,30.849,20.297,11.657,21.428,19.346],["2025-12-31",4338,4338,10,0.231,0.032,46.968,21.097,26.346,208.1,100.0,12.5,25257.2,20077.3,31.1,20.036,11.504,21.514,19.131],["2026-03-31",4279,4279,9,0.21,0.034,43.475,20.645,26.388,214.8,110.9,15.6,26145.4,20547.9,30.322,19.245,11.498,22.138,17.399],["2026-06-30",4239,4239,9,0.212,0.029,57.804,21.202,27.293,217.0,110.1,15.4,26462.4,20722.5,31.595,21.379,10.826,22.07,16.038],["2026-09-30",4205,4205,15,0.357,0.075,57.602,21.746,28.646,295.6,190.6,17.6,26649.7,20899.6,33.313,20.586,12.158,22.508,15.457]];
const BK_TICK = {"c110":"OZK","c18983":"RCBC","c19690":"NBN","c2270":"ZION","c32203":"SSBI","c32541":"FLG","c33539":"PFBC","c34697":"WEX","c35095":"TOWN","c57449":"MFIN","c57570":"BFH","c58177":"SLM","c58481":"FRBA","c90211":"HIFS","h1022764":"CPF","h1025309":"BOH","h1025541":"WABC","h1025608":"FHB","h1026632":"SCHW","h1029222":"CVBF","h1030170":"TCBK","h1032464":"FISI","h1037003":"MTB","h1039502":"JPM","h1048513":"TRST","h1048764":"CNOB","h1048773":"VLY","h1048812":"AROW","h1048867":"CBU","h1049341":"CBSH","h1049828":"UMBF","h1066713":"FSUN","h1067514":"THFF","h1068025":"KEY","h1068191":"HBAN","h1069778":"PNC","h1070345":"FITB","h1070448":"WSBC","h1070578":"PEBO","h1070644":"CTBI","h1071191":"FMNB","h1071276":"FFBC","h1071306":"FCF","h1071397":"STBA","h1071454":"SBFG","h1071502":"UBCP","h1073757":"BAC","h1074156":"TFC","h1075612":"FCNCA","h1076123":"FXNC","h1076217":"UBSI","h1076262":"CHCO","h1076431":"FBP","h1079562":"TRMK","h1080652":"CBK","h1082067":"ABCB","h1085013":"SBCF","h1085170":"CBAN","h1085509":"CCBG","h1085602":"PEBO","h1086168":"FUSB","h1086533":"HWC","h1094314":"CBC","h1094640":"FHN","h1094828":"SFNC","h1097025":"RBCAA","h1098303":"ONB","h1098620":"GABC","h1098844":"RNST","h1099784":"CFG","h1099805":"UNB","h1102312":"FFIN","h1102367":"CFR","h1104231":"IBOC","h1105470":"FCNCA","h1109599":"PB","h1111435":"STT","h1114940":"UNB","h1115040":"CMTV","h1115349":"WASH","h1115385":"BHB","h1116609":"UVSP","h1117129":"FULT","h1117316":"ASRV","h1117464":"ACNB","h1118238":"FRAF","h1118340":"CCNE","h1118368":"CZFS","h1118434":"QNBC","h1119794":"USB","h1120754":"WFC","h1123670":"FIBK","h1128040":"THFF","h1129382":"BPOP","h1129533":"AUBN","h1130249":"CAC","h1131497":"SMBK","h1131554":"PEBO","h1132104":"FBK","h1132449":"CFG","h1132672":"FUNC","h1133286":"BANF","h1133437":"SSB","h1133594":"CHMG","h1133932":"FNLC","h1134630":"FMAO","h1135972":"AMTB","h1136803":"INDB","h1139279":"NBTB","h1139297":"COFS","h1139541":"PFIS","h1139925":"NKSH","h1142336":"PRK","h1143623":"CZNC","h1199563":"ASB","h1199602":"SRCE","h1199611":"NTRS","h1201925":"INDB","h1202258":"ATLO","h1203602":"BUSE","h1204627":"BY","h1206760":"FMBH","h1206911":"OSBC","h1208009":"BFC","h1208120":"HBT","h1208559":"FRME","h1208595":"THFF","h1208906":"LKFN","h1209136":"HBNC","h1209499":"PEBO","h1210347":"CMTV","h1231333":"BMO","h1231342":"CM","h1231418":"BCS","h1232497":"RY","h1238565":"TD","h1239254":"SAN","h1242423":"DB","h1245068":"SBSI","h1246494":"CCNE","h1246533":"CIVB","h1247428":"FBIZ","h1248153":"ORRF","h1249347":"UCB","h1249730":"SYBT","h1275216":"AXP","h1401118":"ISBA","h1416523":"DCOM","h1426960":"BRBS","h1427239":"EBC","h1478017":"FCBC","h1491351":"MSBI","h1491409":"HOMB","h1562859":"ALLY","h1843080":"CATY","h1857108":"HSBC","h1883693":"BOKF","h1885307":"OBK","h1944204":"MPB","h1951350":"C","h1951770":"EFSI","h1971693":"AUB","h2003975":"GBCI","h2012436":"OVBC","h2033226":"SPFI","h2038409":"HWBK","h2067007":"ALRS","h2078816":"COLB","h2125813":"QCRH","h2126977":"BANR","h2162966":"MS","h2166124":"HFWA","h2181426":"UNTY","h2183493":"CFFI","h2237118":"FNWD","h2260406":"WTFC","h2277860":"COF","h2303910":"EFSC","h2333663":"BBT","h2337401":"FCCO","h2339133":"GSBC","h2349815":"WAL","h2365356":"NWFL","h2367921":"TMP","h2380443":"GS","h2390013":"CASH","h2429838":"SHBI","h2433312":"AMP","h2452630":"CBSH","h2480491":"CBSH","h2490575":"OFG","h2525048":"HOMB","h2571120":"CLBK","h2596776":"PBHC","h2608763":"MBWM","h2609975":"OCFC","h2618427":"PEBO","h2621548":"TSBK","h2651590":"PGC","h2652104":"EGBN","h2706735":"TCBI","h2722892":"UNB","h2734233":"EWBC","h2737814":"NPB","h2737823":"FMAO","h2743235":"RRBI","h2744894":"FBP","h2757111":"CBNK","h2759900":"LCNB","h2808590":"CBNK","h2820211":"MCB","h2840479":"PNBK","h2849799":"SFST","h2858773":"FDBC","h2867458":"FCAP","h2880626":"FNRN","h2881650":"BAFN","h2900261":"HAFC","h2935405":"CWBC","h2961879":"HOPE","h2976396":"BSRR","h3005332":"FNB","h3016338":"GBC","h3025385":"NRIM","h3030307":"LARK","h3063622":"SF","h3065617":"WAFD","h3098576":"PLBC","h3099443":"KRNY","h3103603":"NIC","h3107964":"SHG","h3133637":"PFS","h3135471":"CBSH","h3153130":"BANC","h3157549":"FINW","h3162927":"FSBC","h3170539":"BCBP","h3180060":"RVSB","h3180547":"EQBK","h3185355":"MFG","h3189906":"MYFW","h3203008":"CCB","h3211601":"MVBF","h3233126":"TFIN","h3242838":"RF","h3251661":"OPHC","h3256134":"BSVN","h3266227":"SMBC","h3271230":"RBKB","h3274727":"COSO","h3325740":"FRST","h3333718":"CBFV","h3333790":"RBCAA","h3347292":"PKBK","h3364178":"BVFL","h3378764":"BWB","h3382846":"MGYR","h3391129":"FRBT","h3393178":"INBK","h3435742":"NECB","h3488850":"BFST","h3530786":"MBIN","h3553815":"BWFG","h3587146":"BK","h3590388":"BMRC","h3595084":"PCB","h3596009":"OBT","h3597220":"CBNA","h3632493":"PROV","h3635319":"SFBS","h3680980":"AVBH","h3726440":"OVLY","h3793086":"LSBK","h3814310":"AX","h3815157":"RJF","h3823929":"CZWI","h3828577":"CFBK","h3843646":"SFBC","h3844269":"WSFS","h3848566":"UBCP","h3851191":"HBCP","h3866382":"WNEB","h3884863":"LOB","h3973888":"NBHC","h4028712":"BKU","h4057262":"GDOT","h4090054":"ISTR","h4122722":"NWBI","h4176855":"RBB","h4226910":"CFFN","h4267427":"ESQ","h4284536":"CUBI","h4346706":"FCBM","h4347208":"FSBW","h4366003":"HTB","h4438366":"FNWB","h4475473":"TCBX","h4504654":"SYF","h4517261":"VABK","h4523431":"WSBF","h4639435":"PEBO","h4738879":"HAPN","h4750086":"MCBS","h4795461":"UBS","h4875907":"FVCB","h4907219":"PBAM","h4977397":"MNSB","h4980409":"OPBK","h5010134":"HNVR","h5033580":"MRBK","h5039724":"JMSB","h5069897":"BCML","h5170805":"GBFH","h5309306":"WF","h5371947":"RMBI","h5374461":"PBFS","h5423547":"BSBK","h5443938":"BCAL","h5513121":"HFWA","h5530258":"CARE","h5580712":"PEBO","h5581607":"NACB","h5586741":"NEWT","h5586862":"TCBS","h5586871":"SOFI","h5587775":"CLST","h5653018":"PDLB","h5681262":"USCB","h5723621":"ECBK","h5756133":"BPRN","h5756704":"BHRB","h5805657":"SRBK","h5851711":"WCCB","h5860179":"CPBI","h5860236":"NBBK","h5926413":"FBLA","h5926918":"FDSB","h6006899":"WSBK","h6031006":"AVBC","h6052850":"HYNE","h6073350":"PNFP"};
const bkNum = (x) => (x == null || x === '' ? NaN : +x);
const bkOk = (x) => x != null && isFinite(x);
const bkDiv = (a, b) => (bkOk(a) && bkOk(b) && b > 0 ? a / b : NaN);
const bkScale = (a, l, h) => (bkOk(a) ? 100 * Math.min(1, Math.max(0, (a - l) / (h - l))) : NaN);
function bkAvg(v, w) { let s = 0, n = 0; for (let i = 0; i < v.length; i++) if (bkOk(v[i])) { s += v[i] * w[i]; n += w[i]; } return n ? s / n : NaN; }
const bkQend = (d) => `${d.slice(0, 4)}-${d.slice(4, 6)}-${d.slice(6, 8)}`;
// quarter ends from newest to oldest, at least 60 days old (the FDIC publishes about 50 days after the quarter)
function bkQuarters(n, now = Date.now()) { const out = []; let d = new Date(now - 60 * 864e5); let y = d.getUTCFullYear(), q = Math.floor(d.getUTCMonth() / 3);
  // last complete quarter end on or before d
  for (let i = 0; out.length < n && i < 40; i++) { const e = new Date(Date.UTC(y, (q + 1) * 3, 0)); if (e <= d) out.push(e.toISOString().slice(0, 10).replace(/-/g, '')); q--; if (q < 0) { q = 3; y--; } }
  return out; }
/* score one quarter. rows: FDIC rows of quarter t; prev: Map CERT → row of t−1 (with its own score); same formulas as core.py */
function bkScore(rows, prev, fecha) {
  const out = [];
  for (const r0 of rows) {
    const r = {}; for (const k of Object.keys(r0)) r[k] = ['NAME', 'STALP', 'CITY', 'NAMEHCR', 'RSSDHCR', 'REPDTE', 'BKCLASS'].includes(k) ? r0[k] : bkNum(r0[k]);
    if (r.INSALL !== 1) continue;
    const p = prev?.get(r.CERT);
    r.grupo = r.ASSET < 1e6 ? 0 : r.ASSET < 1e7 ? 1 : r.ASSET < 1e8 ? 2 : 3;
    r.ddep = p ? 100 * (bkDiv(r.DEP, p.DEP) - 1) : NaN;
    r.u = bkDiv(r.DEPUNINS, r.DEPDOM) * 100; if (!(r.u >= 0 && r.u <= 100)) r.u = NaN;
    r.capital = r.EQTOT - r.INTAN; r.tang = 100 * bkDiv(r.capital, r.ASSET - r.INTAN);
    r.htm = bkOk(r.SCHA - r.SCHF) ? Math.max(0, r.SCHA - r.SCHF) : NaN; r.afs = bkOk(r.SCAA - r.SCAF) ? Math.max(0, r.SCAA - r.SCAF) : NaN;
    r.loss = 100 * bkDiv(r.htm, r.capital); if (r.capital <= 0 && r.htm > 0) r.loss = 100;
    r.inmuebles = r.LNRECONS + r.LNREMULT + r.LNRENRES; r.cre = 100 * bkDiv(r.inmuebles, r.capital);
    // supervisory CRE concentration (2006 interagency guidance): construction + multifamily + non-owner-occupied nonfarm nonresidential (offices sit here)
    r.creAmt = bkOk(r.LNRENROT) ? r.LNRECONS + r.LNREMULT + r.LNRENROT : NaN;
    r.mix = 100 * bkDiv(r.BRO + r.OTHBOR, r.ASSET); r.ld = 100 * bkDiv(r.LNLSNET, r.DEP);
    r.liquido = r.CHBAL + 0.85 * r.SCAF; r.caja = 100 * bkDiv(r.liquido, r.DEP); r.crit = bkOk(r.u) ? 100 * bkDiv(r.liquido, r.DEPUNINS) : NaN;
    r.dnpl = p ? r.NCLNLSR - p.NCLNLSR : NaN;
    r.liq = bkAvg([bkScale(r.caja, 35, 5), bkScale(r.crit, 110, 15), bkScale(r.ld, 65, 115)], [0.4, 0.4, 0.2]);
    r.fondeo = bkAvg([bkScale(r.u, 10, 75), bkScale(r.mix, 1, 25), bkScale(r.ddep, 2, -12)], [0.35, 0.3, 0.35]);
    r.solv = bkAvg([bkScale(r.tang, 11, 3), bkScale(r.loss, 0, 70), bkScale(r.RBC1AAJ, 12, 4)], [0.35, 0.4, 0.25]);
    r.credito = bkAvg([bkScale(r.NCLNLSR, 0.25, 5), bkScale(r.cre, 60, 400), bkScale(r.dnpl, 0, 1.5)], [0.5, 0.25, 0.25]);
    r.margen = bkAvg([bkScale(r.ROA, 1.5, -1), bkScale(r.NIMY, 4, 1)], [0.7, 0.3]);
    r.cobertura = ['u', 'mix', 'ddep', 'caja', 'crit', 'ld', 'tang', 'loss', 'RBC1AAJ', 'NCLNLSR', 'cre', 'dnpl', 'ROA', 'NIMY'].filter((k) => bkOk(r[k])).length;
    r.score = r.cobertura >= 9 ? bkAvg([r.liq, r.fondeo, r.solv, r.credito, r.margen], [0.25, 0.25, 0.22, 0.18, 0.1]) : NaN;
    r.delta = p && bkOk(p.score) ? r.score - p.score : NaN;
    r.gap30 = bkOk(r.u) && bkOk(r.DEPUNINS * 0.3 - r.liquido) ? Math.max(0, r.DEPUNINS * 0.3 - r.liquido) : NaN;
    r.fecha = fecha; out.push(r);
  }
  // percentile of the score within its size group (pandas rank(pct=True), average ties)
  for (let g = 0; g < 4; g++) { const a = out.filter((r) => r.grupo === g && bkOk(r.score)).sort((x, y) => x.score - y.score); let i = 0;
    while (i < a.length) { let j = i; while (j + 1 < a.length && a[j + 1].score === a[i].score) j++; const rk = (i + j + 2) / 2; for (let k = i; k <= j; k++) a[k].percentil = 100 * rk / a.length; i = j + 1; } }
  return out;
}
function bkSystem(rows, fecha) {
  const z = rows.filter((r) => bkOk(r.score)), u = z.filter((r) => r.score >= 50), S = (a, k) => a.reduce((s, r) => s + (bkOk(r[k]) ? r[k] : 0), 0);
  const dz = z.filter((r) => bkOk(r.delta)), m = (k) => { const v = z.map((r) => r[k]).filter(bkOk); return v.length ? v.reduce((a, b) => a + b, 0) / v.length : NaN; };
  const za = S(z, 'ASSET');
  return { fecha, n: rows.length, validos: z.length, n50: u.length, breadth: 100 * u.length / z.length, asset50: 100 * S(u, 'ASSET') / za, empeoran: 100 * dz.filter((r) => r.delta > 0).length / Math.max(1, dz.length),
    media: m('score'), ponderado: z.reduce((s, r) => s + r.score * r.ASSET, 0) / za, htm: S(rows, 'htm') / 1e6, afs: S(rows, 'afs') / 1e6, gap30: S(z, 'gap30') / 1e6, activos: S(rows, 'ASSET') / 1e6, depositos: S(rows, 'DEP') / 1e6,
    liq: m('liq'), fondeo: m('fondeo'), solv: m('solv'), credito: m('credito'), margen: m('margen') };
}
/* listed groups: subsidiaries added up under their ticker */
function bkListed(rows, inst, old) {
  const G = new Map();
  for (const r of rows) { const k = r.NAMEHCR && r.RSSDHCR && +r.RSSDHCR ? 'h' + (+r.RSSDHCR) : 'c' + r.CERT, t = BK_TICK[k] || BK_TICK['c' + r.CERT]; if (!t) continue; (G.get(t) || G.set(t, []).get(t)).push(r); }
  const r1 = (x, d = 1) => (bkOk(x) ? Math.round(x * 10 ** d) / 10 ** d : null), out = [];
  for (const [t, subs] of G) {
    subs.sort((a, b) => b.ASSET - a.ASSET); const top = subs[0], S = (k) => subs.reduce((s, r) => s + (bkOk(r[k]) ? r[k] : 0), 0);
    const W = (k) => { let s = 0, w = 0; for (const r of subs) if (bkOk(r[k]) && r.ASSET > 0) { s += r[k] * r.ASSET; w += r.ASSET; } return w ? s / w : NaN; };
    const prevDep = subs.reduce((s, r) => s + (bkOk(r.ddep) ? r.DEP / (1 + r.ddep / 100) : 0), 0), depW = subs.reduce((s, r) => s + (bkOk(r.ddep) ? r.DEP : 0), 0);
    const ii = inst.get(top.CERT) || {}, cap = S('capital');
    out.push({ t, nm: top.NAMEHCR || top.NAME, bank: top.NAME, city: top.CITY, st: top.STALP, lat: r1(ii.lat, 3), lon: r1(ii.lon, 3), nsub: subs.length,
      a: Math.round(S('ASSET') / 1e3), dep: Math.round(S('DEP') / 1e3), sc: r1(W('score')), dl: r1(W('delta')), pc: r1(W('percentil'), 0),
      liq: r1(W('liq')), fon: r1(W('fondeo')), sol: r1(W('solv')), cre: r1(W('credito')), mar: r1(W('margen')),
      u: r1(100 * bkDiv(S('DEPUNINS'), S('DEPDOM'))), ddep: depW ? r1(100 * (depW / prevDep - 1), 2) : null, loss: r1(cap > 0 ? 100 * S('htm') / cap : null),
      crit: r1(100 * bkDiv(S('liquido'), S('DEPUNINS'))), cre_: r1(cap > 0 ? 100 * S('inmuebles') / cap : null), npl: r1(W('NCLNLSR'), 2), roa: r1(W('ROA'), 2), nim: r1(W('NIMY'), 2),
      crr: r1(cap > 0 ? 100 * S('creAmt') / cap : null, 0), ccon: r1(cap > 0 ? 100 * S('LNRECONS') / cap : null, 0), cmf: r1(cap > 0 ? 100 * S('LNREMULT') / cap : null, 0), cnoo: r1(cap > 0 ? 100 * S('LNRENROT') / cap : null, 0),
      cg36: (() => { if (!old) return null; let a = 0, b = 0; for (const r of subs) { const o = old.get(r.CERT); if (bkOk(o) && o > 0 && bkOk(r.creAmt)) { a += r.creAmt; b += o; } } return b > 0 ? r1(100 * (a / b - 1), 0) : null; })(),
      t1: r1(W('RBC1AAJ')), tang: r1(100 * bkDiv(cap, S('ASSET') - S('INTAN'))), gap: Math.round(S('gap30') / 1e3), subs: subs.slice(0, 6).map((r) => [r.NAME, r.CERT, Math.round(r.ASSET / 1e3), r1(r.score)]) });
  }
  return out.sort((a, b) => b.a - a.a);
}
/* daily index (stress.py). px: {SYM:[[d,v]]} Yahoo adjusted closes; fr: {ID:[[d,v]]} FRED; sys: quarter summaries */
function bkDaily(px, fr, sys) {
  const syms = ['SPY', 'KRE', 'IWM', 'XLF', 'KBE', 'HYG', 'LQD'], M = Object.fromEntries(syms.map((s) => [s, new Map(px[s] || [])]));
  const dates = [...M.SPY.keys()].filter((d) => syms.every((s) => M[s].has(d))).sort(), n = dates.length;
  const col = (s) => dates.map((d) => M[s].get(d));
  const lag = (id, days, stale = 18) => { const o = (fr[id] || []).map(([d, v]) => [Date.parse(d) + days * 864e5, v]); const r = new Array(n).fill(NaN); let j = -1;
    for (let i = 0; i < n; i++) { const t = Date.parse(dates[i]); while (j + 1 < o.length && o[j + 1][0] <= t) j++; if (j >= 0 && t - o[j][0] <= stale * 864e5) r[i] = o[j][1]; } return r; };
  const E = {}; for (const s of syms) E[s] = col(s);
  for (const s of ['WPC', 'WRESBAL', 'WALCL', 'WTREGEN']) E[s] = lag(s, 2);
  for (const s of ['SOFR', 'IORB', 'EFFR', 'RRPONTSYD', 'BAMLH0A0HYM2', 'VIXCLS', 'DGS10', 'DGS2']) E[s] = lag(s, 1, 6);
  for (const s of ['DPSLCBW027SBOG', 'DPSSCBW027SBOG', 'DPSACBW027SBOG', 'TOTBKCR']) E[s] = lag(s, 10, 25);
  E.NFCI = lag('NFCI', 7);
  const pc = (a, k = 20) => a.map((v, i) => (i >= k && bkOk(v) && bkOk(a[i - k]) ? v / a[i - k] - 1 : NaN));
  const Z = (f) => dates.map((_, i) => f(i));
  const [peq, gra, dpt, res, pre] = ['DPSSCBW027SBOG', 'DPSLCBW027SBOG', 'DPSACBW027SBOG', 'WRESBAL', 'TOTBKCR'].map((s) => pc(E[s]).map((x) => 100 * x));
  const mig = Z((i) => gra[i] - peq[i]), repo = Z((i) => 100 * (E.SOFR[i] - E.IORB[i]));
  const repo5 = Z((i) => { if (i < 4) return NaN; const w = repo.slice(i - 4, i + 1); if (!w.every(bkOk)) return NaN; w.sort((a, b) => a - b); return w[2]; });
  const fed = Z((i) => 100 * E.WPC[i] / E.WRESBAL[i]), netliq = Z((i) => 0.001 * (E.WALCL[i] - E.WTREGEN[i]) - E.RRPONTSYD[i]);
  const ratio = (a, b) => Z((i) => E[a][i] / E[b][i]);
  const regional = pc(ratio('KRE', 'SPY')).map((x) => 100 * x), bancos = pc(ratio('KBE', 'SPY')).map((x) => 100 * x), vsfin = pc(ratio('KRE', 'XLF')).map((x) => 100 * x), hy = pc(ratio('HYG', 'LQD')).map((x) => 100 * x);
  const draw = Z((i) => { if (i < 62) return NaN; let m = -Infinity; for (let k = i - 62; k <= i; k++) m = Math.max(m, E.KRE[k]); return 100 * (E.KRE[i] / m - 1); });
  // quarter summary enters on its alert date (quarter end + 60 days), carried forward
  const Q = sys.map((q) => [Date.parse(q.fecha) + 60 * 864e5, q]).sort((a, b) => a[0] - b[0]); let qj = -1;
  const rows = [];
  for (let i = 0; i < n; i++) {
    const t = Date.parse(dates[i]); while (qj + 1 < Q.length && Q[qj + 1][0] <= t) qj++; const q = qj >= 0 ? Q[qj][1] : null;
    const retiros = bkAvg([bkScale(peq[i], 1, -3), bkScale(mig[i], 0, 4), bkScale(dpt[i], 1, -2)], [0.4, 0.3, 0.3]);
    const financ = bkAvg([bkScale(fed[i], 0.02, 3), bkScale(res[i], 2, -15), bkScale(repo5[i], 0, 20)], [0.45, 0.25, 0.3]);
    const mercado = bkAvg([bkScale(regional[i], 1, -12), bkScale(draw[i], -2, -30), bkScale(vsfin[i], 1, -9), bkScale(bancos[i], 1, -10)], [0.35, 0.3, 0.2, 0.15]);
    const riesgo = bkAvg([bkScale(E.VIXCLS[i], 15, 45), bkScale(hy[i], 1, -6), bkScale(E.NFCI[i], -0.5, 1)], [0.35, 0.35, 0.3]);
    const balance = q ? bkAvg([q.media, bkScale(q.breadth, 0, 5), bkScale(q.asset50, 0, 10)], [0.6, 0.2, 0.2]) : NaN;
    const stress = bkAvg([balance, retiros, financ, mercado, riesgo], [0.25, 0.18, 0.22, 0.2, 0.15]), interno = bkAvg([balance, retiros, financ], [0.25, 0.18, 0.22]);
    rows.push({ d: dates[i], stress, interno, balance, retiros, financ, mercado, riesgo, kre: E.KRE[i], spy: E.SPY[i], vix: E.VIXCLS[i], repo: repo5[i], wpc: E.WPC[i], resv: E.WRESBAL[i], peq: peq[i], gra: gra[i], mig: mig[i], pre: pre[i], netliq: netliq[i], regional: regional[i], draw: draw[i], hy: hy[i], nfci: E.NFCI[i] });
  }
  for (let i = 0; i < rows.length; i++) rows[i].cambio = i >= 20 ? rows[i].stress - rows[i - 20].stress : NaN;
  return rows;
}
function bkStock(c, kre, ctx) {
  if (!c || c.length < 25) return null; const v = c.map((x) => x[1]), L = v.length, p = v[L - 1], r = (k) => (L > k ? 100 * (p / v[L - 1 - k] - 1) : null), r2 = (x) => (x == null || !isFinite(x) ? null : Math.round(x * 100) / 100);
  const hi = Math.max(...v.slice(-252)), lr = []; for (let i = Math.max(1, L - 60); i < L; i++) lr.push(Math.log(v[i] / v[i - 1]));
  const mu = lr.reduce((a, b) => a + b, 0) / lr.length, vol = Math.sqrt(lr.reduce((a, b) => a + (b - mu) ** 2, 0) / Math.max(1, lr.length - 1) * 252) * 100;
  const k20 = kre && kre.length > 20 ? 100 * (kre.at(-1)[1] / kre.at(-21)[1] - 1) : null;
  return { d: c.at(-1)[0], p: r2(p), d1: r2(r(1)), d20: r2(r(20)), d63: r2(r(63)), y1: r2(r(250)), off: r2(100 * (p / hi - 1)), vol: r2(vol), rk: k20 == null || r(20) == null ? null : r2(r(20) - k20), c: v.slice(-63).map((x) => Math.round(x * 100) / 100), ...bkRateBeta(c, ctx) };
}
/* daily stock return = a + b·S&P return + g·Δ10y (bp), last 250 sessions: g×10 = % move for +10 bp of the 10-year with the market held fixed */
function bkRateBeta(c, ctx) {
  if (!ctx?.spy || !ctx?.d10) return {}; const sp = new Map(ctx.spy), ty = new Map(ctx.d10.filter((x) => bkOk(x[1])));
  const X = [], Y = []; for (let i = 1; i < c.length; i++) { const d = c[i][0], d0 = c[i - 1][0]; if (!sp.has(d) || !sp.has(d0) || !ty.has(d) || !ty.has(d0)) continue; X.push([1, sp.get(d) / sp.get(d0) - 1, 100 * (ty.get(d) - ty.get(d0))]); Y.push(c[i][1] / c[i - 1][1] - 1); }
  const n = Math.min(250, X.length); if (n < 120) return {}; const x = X.slice(-n), y = Y.slice(-n);
  const A = [[0, 0, 0], [0, 0, 0], [0, 0, 0]], b = [0, 0, 0]; for (let i = 0; i < n; i++) for (let j = 0; j < 3; j++) { b[j] += x[i][j] * y[i]; for (let k = 0; k < 3; k++) A[j][k] += x[i][j] * x[i][k]; }
  const inv = (M) => { const [a, b1, c1] = M[0], [d, e, f] = M[1], [g, h, k] = M[2], det = a * (e * k - f * h) - b1 * (d * k - f * g) + c1 * (d * h - e * g); if (!det) return null;
    return [[e * k - f * h, c1 * h - b1 * k, b1 * f - c1 * e], [f * g - d * k, a * k - c1 * g, c1 * d - a * f], [d * h - e * g, b1 * g - a * h, a * e - b1 * d]].map((r) => r.map((z) => z / det)); };
  const Ai = inv(A); if (!Ai) return {}; const be = Ai.map((r) => r[0] * b[0] + r[1] * b[1] + r[2] * b[2]);
  let ss = 0; for (let i = 0; i < n; i++) { const e = y[i] - (be[0] + be[1] * x[i][1] + be[2] * x[i][2]); ss += e * e; } const se = Math.sqrt(ss / (n - 3) * Ai[2][2]);
  return { ty: Math.round(be[2] * 1000 * 1000) / 1000, tyt: Math.round(be[2] / se * 10) / 10, bm: Math.round(be[1] * 100) / 100 };
}
const bkRead = (f) => { try { return JSON.parse(fs.readFileSync(path.join(BK_DIR, f), 'utf8')); } catch { return null; } };
const bkWrite = (f, o) => { try { fs.mkdirSync(BK_DIR, { recursive: true }); fs.writeFileSync(path.join(BK_DIR, f), JSON.stringify(o)); } catch {} };
async function bkFdic(table, fields, filters, lim = 10000) {
  const rows = [];
  for (let g = 0; g < 20; g++) {
    const u = `https://api.fdic.gov/banks/${table}?fields=${fields}&limit=${lim}&offset=${rows.length}&format=json${filters ? '&filters=' + encodeURIComponent(filters) : ''}`;
    let j = null; for (let t = 0; t < 3; t++) { try { j = await getJSON(u, { timeout: 60000 }); break; } catch (e) { if (t === 2) throw e; await sleep(3000 * (t + 1)); } }
    rows.push(...(j?.data || []).map((x) => x.data)); if (rows.length >= (j?.meta?.total || 0) || !j?.data?.length) break; await sleep(500);
  }
  return rows;
}
async function bkQuarter(d, fresh) {
  const f = `q${d}.json`, c = bkRead(f); if (c && !fresh && (!c[0] || 'LNRENROT' in c[0])) return c;
  const rows = await bkFdic('financials', BK_FIELDS, 'REPDTE:' + d);
  if (rows.length < 2000) { if (c) return c; return null; }
  bkWrite(f, rows); return rows;
}
async function bkBalances() {
  const qs = bkQuarters(6); let got = [];
  for (const d of qs) { const fresh = !got.length && Date.now() - (bkRead('meta.json')?.[d] || 0) > 7 * 864e5; const r = await bkQuarter(d, fresh); if (r) { got.push([d, r]); if (fresh) bkWrite('meta.json', { ...(bkRead('meta.json') || {}), [d]: Date.now() }); } if (got.length === 3) break; await sleep(800); }
  if (got.length < 3) throw new Error('FDIC: fewer than three quarters answered');
  got.reverse(); let prev = null, sc = null; const sysNew = [];
  for (const [d, rows] of got) { sc = bkScore(rows, prev, bkQend(d)); prev = new Map(sc.map((r) => [r.CERT, r])); sysNew.push(bkSystem(sc, bkQend(d))); }
  const instC = bkRead('inst.json'); let inst = instC?.rows;
  if (!inst || Date.now() - (instC.at || 0) > 7 * 864e5) { try { inst = await bkFdic('institutions', 'CERT,LATITUDE,LONGITUDE,ACTIVE', 'ACTIVE:1'); bkWrite('inst.json', { at: Date.now(), rows: inst }); } catch (e) { if (!inst) throw e; } }
  const im = new Map(inst.map((x) => [+x.CERT, { lat: +x.LATITUDE, lon: +x.LONGITUDE }]));
  const seed = BK_SEED.map((r) => Object.fromEntries(BK_SEED_COLS.map((k, i) => [k, r[i]])));
  // the newest two summaries come from the engine; older quarters keep the zip's history (the first engine quarter has no t−1 delta)
  const keep = new Map(seed.map((s) => [s.fecha, s])); for (const s of sysNew.slice(1)) keep.set(s.fecha, s);
  BK.sys = [...keep.values()].sort((a, b) => (a.fecha < b.fecha ? -1 : 1)); BK.q = bkQend(got.at(-1)[0]);
  // CRE amounts 12 quarters earlier for the 36-month growth test of the guidance (one old quarter, cached for good)
  let old = null; try { const d12 = bkQuarters(16).find((d) => d.slice(0, 4) == +got.at(-1)[0].slice(0, 4) - 3 && d.slice(4) === got.at(-1)[0].slice(4)); const o = d12 && await bkQuarter(d12);
    if (o) old = new Map(o.map((r) => [+r.CERT, bkNum(r.LNRECONS) + bkNum(r.LNREMULT) + bkNum(r.LNRENROT)])); } catch {}
  BK.list = bkListed(sc, im, old); BK.nAll = sc.length;
  return `${sc.length} banks, quarter ${BK.q} · ${BK.list.length} listed groups · mean score ${sysNew.at(-1).media.toFixed(1)}`;
}
const BK_FRED = ['SOFR', 'IORB', 'EFFR', 'WRESBAL', 'WALCL', 'WTREGEN', 'RRPONTSYD', 'WPC', 'DPSACBW027SBOG', 'DPSLCBW027SBOG', 'DPSSCBW027SBOG', 'TOTBKCR', 'BAMLH0A0HYM2', 'VIXCLS', 'NFCI', 'DGS10', 'DGS2', 'WRMFNS'];
async function bkMarket() {
  const { raw, errors } = await fetchFredThrottled(BK_FRED);
  if (Object.keys(raw).length < 12) throw new Error('FRED: ' + (errors[0] || 'no series'));
  const px = {}; for (const s of ['SPY', 'KRE', 'IWM', 'XLF', 'KBE', 'HYG', 'LQD']) { px[s] = await yahooDaily(s, '10y'); await sleep(300); }
  const rows = bkDaily(px, raw, BK.sys.length ? BK.sys : BK_SEED.map((r) => Object.fromEntries(BK_SEED_COLS.map((k, i) => [k, r[i]])))).filter((r) => bkOk(r.stress));
  const r2 = (x) => (bkOk(x) ? Math.round(x * 100) / 100 : null), keys = ['stress', 'interno', 'balance', 'retiros', 'financ', 'mercado', 'riesgo', 'kre', 'spy', 'vix'];
  const last = rows.slice(-1600);
  BK.d = { cols: ['d', ...keys], rows: last.map((r) => [r.d, ...keys.map((k) => r2(r[k]))]) };
  const now = rows.at(-1), ago = rows.at(-21); BK.now = Object.fromEntries(Object.entries(now).map(([k, v]) => [k, typeof v === 'number' ? r2(v) : v]));
  BK.liq = ['repo', 'wpc', 'resv', 'peq', 'gra', 'mig', 'pre', 'netliq', 'regional', 'draw', 'hy', 'vix', 'nfci'].map((k) => [k, r2(now[k]), r2(ago?.[k])]);
  BK.kre = px.KRE; BK.spy = px.SPY; BK.d10 = raw.DGS10 || [];
  // H.8 weekly deposits ($bn, seasonally adjusted) and money funds: the last three years, levels
  const H = (id) => new Map((raw[id] || []).map(([d, v]) => [d, v])), sm = H('DPSSCBW027SBOG'), lg = H('DPSLCBW027SBOG'), rm = (raw.WRMFNS || []);
  const mf = (L, d) => { let v = null; for (const [x, y] of L) { if (x > d) break; v = y; } return v; };
  BK.h8 = { cols: ['d', 'sm', 'lg', 'rmf'], rows: [...sm.keys()].filter((d) => lg.has(d)).sort().slice(-160).map((d) => [d, r2(sm.get(d)), r2(lg.get(d)), r2(mf(rm, d))]) };
  return `index ${now.stress.toFixed(1)} on ${now.d}${errors.length ? ' · FRED missing ' + errors.length : ''}`;
}
async function bkStocks() {
  const kre = BK.kre || await yahooDaily('KRE', '1y').catch(() => null), bad = [];
  for (const b of BK.list) { let ok = false; for (let k = 0; k < 2 && !ok; k++) { try { BK.px[b.t] = bkStock(await yahooDaily(b.t, '1y'), kre, { spy: BK.spy, d10: BK.d10 }); ok = true; } catch { await sleep(2000); } } if (!ok) bad.push(b.t); await sleep(350); }
  BK.pxAt = Date.now(); bkWrite('px.json', { at: BK.pxAt, px: BK.px });
  return `${BK.list.length - bad.length}/${BK.list.length} bank stocks${bad.length ? ' · missing ' + bad.slice(0, 5).join(', ') : ''}`;
}
const bkEmit = () => { if (!BK.list.length && !BK.d) return; BK.at = Date.now(); out({ t: 'banks', at: BK.at, q: BK.q, nAll: BK.nAll, sys: BK.sys, list: BK.list.map((b) => ({ ...b, px: BK.px[b.t] || null })), d: BK.d, now: BK.now, liq: BK.liq, h8: BK.h8, pxAt: BK.pxAt }); bkWrite('state.json', { q: BK.q, nAll: BK.nAll, sys: BK.sys, list: BK.list, d: BK.d, now: BK.now, liq: BK.liq, h8: BK.h8 }); };
function startBanks() {
  if (CFG.banks === false) { status('Banks (FDIC)', 'off', '"banks": false in config.json'); return; }
  const c = bkRead('state.json'); if (c) Object.assign(BK, c); const p = bkRead('px.json'); if (p) { BK.px = p.px || {}; BK.pxAt = p.at || 0; } if (c) bkEmit();
  let busy = false;
  const run = async () => { if (busy) return; busy = true;
    try { status('Banks (FDIC)', 'ok', await bkBalances()); } catch (e) { status('Banks (FDIC)', BK.list.length ? 'warn' : 'error', e.message); }
    try { status('Bank stress index (FRED, Yahoo)', 'ok', await bkMarket()); } catch (e) { status('Bank stress index (FRED, Yahoo)', 'error', e.message); }
    bkEmit();
    try { if (Date.now() - BK.pxAt > 5 * 3600e3) status('Bank stocks (Yahoo)', 'ok', await bkStocks()); } catch (e) { status('Bank stocks (Yahoo)', 'error', e.message); }
    bkEmit(); busy = false; };
  setTimeout(run, 150000); setInterval(run, 6 * 3600e3);
}
/* ---------- OIL MODEL · PAPER (v53): Pau's oil-quant-satellite pipeline (Python, oil-quant-satellite/ in the repo).
   The page writes the .py files into DIR/oil-quant-satellite (SHA-256 checked, OIL_SHA). Here: install its Python
   packages once per requirements.txt, keep run_paper.py running 24/7 (paper mode, no keys, no orders), and relay its
   oil_state.json as {t:'oil'} (the page shares it as live/oil). "oil": false in config.json turns it off. ---------- */
const OIL = { dir: path.join(DIR, 'oil-quant-satellite'), proc: null, fails: 0, py: null, last: '' };
const oilExec = (cmd, args, ms) => new Promise((res) => import('node:child_process').then(({ execFile }) => execFile(cmd, args, { cwd: OIL.dir, timeout: ms, maxBuffer: 2e7, windowsHide: true }, (e, so, se) => res({ ok: !e, out: String(so || '') + String(se || '') }))));
async function oilPython() {
  const c = CFG.python ? [CFG.python] : process.platform === 'win32' ? ['py', 'python', 'python3'] : ['python3', 'python'];
  for (const p of c) { const r = await oilExec(p, ['-c', 'import sys;print(sys.version_info[:2]>=(3,10))'], 20000); if (r.ok && r.out.includes('True')) return p; }
  return null;
}
async function oilDeps(py) {
  const req = path.join(OIL.dir, 'requirements.txt');
  const h = createHash('sha256').update(fs.readFileSync(req)).digest('hex').slice(0, 12), mark = path.join(OIL.dir, 'data', '.deps-' + h);
  if (fs.existsSync(mark)) return true;
  status('Oil model (Python)', 'warn', 'installing Python packages (first run, a few minutes)…');
  const r = await oilExec(py, ['-m', 'pip', 'install', '--user', '--disable-pip-version-check', '-q', '-r', 'requirements.txt'], 30 * 60e3);
  if (!r.ok) { status('Oil model (Python)', 'error', 'pip install failed: ' + r.out.slice(-150)); return false; }
  fs.mkdirSync(path.dirname(mark), { recursive: true }); fs.writeFileSync(mark, new Date().toISOString());
  return true;
}
async function oilSpawn() {
  if (OIL.proc) return;
  if (!fs.existsSync(path.join(OIL.dir, 'run_paper.py'))) { status('Oil model (Python)', 'off', 'not installed yet: reconnect the engine from the page'); return; }
  OIL.py = OIL.py || await oilPython();
  if (!OIL.py) { status('Oil model (Python)', 'error', 'Python 3.10+ not found (install it from python.org, or set "python" in config.json)'); return; }
  if (!await oilDeps(OIL.py)) { setTimeout(oilSpawn, 6 * 3600e3); return; }
  const { spawn } = await import('node:child_process');
  const env = { ...process.env, OIL_WATCH_STDIN: '1', OIL_BOT_MODE: CFG.oilBotMode === 'testnet' ? 'testnet' : 'paper', HL_TESTNET_ADDR: CFG.hlTestAddr || '', HL_TESTNET_SECRET: CFG.hlTestSecret || '', PYTHONUNBUFFERED: '1', PYTHONIOENCODING: 'utf-8', EIA_API_KEY: CFG.eiaKey || '', BW_CLIENT_ID: CFG.bwClientId || '', BW_CLIENT_SECRET: CFG.bwSecret || '' };
  const p = spawn(OIL.py, ['run_paper.py'], { cwd: OIL.dir, env, windowsHide: true, stdio: ['pipe', 'ignore', 'pipe'] }); // stdin stays open: when the engine dies the pipe closes and Python exits
  OIL.proc = p; let err = '';
  p.stderr.on('data', (d) => { err = (err + d).slice(-2000); });
  p.on('exit', (code) => { OIL.proc = null; OIL.fails++; const tail = err.trim().split('\n').filter((l) => / ERROR |Traceback|Error:/.test(l)).slice(-1)[0] || ''; status('Oil model (Python)', 'error', `stopped (${code}) ${tail}`.slice(0, 180)); setTimeout(oilSpawn, Math.min(60e3 * 2 ** Math.min(OIL.fails, 6), 3600e3)); });
  status('Oil model (Python)', 'ok', 'paper pipeline running · ' + OIL.py);
  setTimeout(() => { if (OIL.proc === p) OIL.fails = 0; }, 30 * 60e3);
}
function oilEmit(force) {
  try {
    const txt = fs.readFileSync(path.join(OIL.dir, 'data', 'processed', 'oil_state.json'), 'utf8');
    if (!force && txt === OIL.last) return; OIL.last = txt;
    out({ t: 'oil', at: Date.now(), st: JSON.parse(txt) });
  } catch {}
}
/* SIGN IN button (page → {cmd:'oilLogin'}): runs `03_satellite_sar.py --login` and relays its lines (the
   Copernicus device link with the code) as {t:'oillogin'}. The account is created and signed in by the owner. */
async function oilLogin() {
  if (OIL.login) return;
  OIL.py = OIL.py || await oilPython();
  if (!OIL.py) { out({ t: 'oillogin', line: 'Python 3.10+ not found', done: true, ok: false }); return; }
  const { spawn } = await import('node:child_process');
  const p = spawn(OIL.py, ['03_satellite_sar.py', '--login'], { cwd: OIL.dir, windowsHide: true, env: { ...process.env, PYTHONUNBUFFERED: '1', PYTHONIOENCODING: 'utf-8' } });
  OIL.login = p; let buf = '';
  const on = (d) => { buf += d; let i; while ((i = buf.indexOf('\n')) >= 0) { const l = buf.slice(0, i).trim(); buf = buf.slice(i + 1); if (l && !/WARNING|DEBUG/.test(l)) out({ t: 'oillogin', line: l.slice(0, 400) }); } };
  p.stdout.on('data', on); p.stderr.on('data', (d) => { if (/Error|LOGIN/.test(String(d))) on(d); });
  p.on('exit', (code) => { OIL.login = null; out({ t: 'oillogin', done: true, ok: code === 0 }); setTimeout(() => oilEmit(true), 90e3); });
  setTimeout(() => { try { p.kill(); } catch {} }, 6 * 60e3);
}
function startOil() {
  if (CFG.oil === false) { status('Oil model (Python)', 'off', 'turned off in config.json'); return; }
  setTimeout(oilSpawn, 15000);
  setInterval(oilEmit, 60000); setTimeout(() => oilEmit(true), 20000);
  const stop = () => { try { OIL.proc?.kill(); } catch {} };
  process.on('exit', stop); process.on('SIGTERM', () => { stop(); process.exit(0); }); process.on('SIGINT', () => { stop(); process.exit(0); });
}

/* ---------- FLUJOS MECÁNICOS (ingeniería inversa de las notas de Nomura Cross-Asset) ----------
   1) ETF apalancados: reequilibrio al cierre = AUM · (L−1) · rentabilidad del ETF en el día  (≡ AUM · L(L−1) · r subyacente)
   2) Gamma de los dealers en opciones del S&P 500 con la cadena retrasada 15 min de Cboe (gratuita) */
const LEV = [
  ['SOXL', 3, 'Semis'], ['SOXS', -3, 'Semis'], ['USD', 2, 'Semis'],
  ['TQQQ', 3, 'Technology'], ['SQQQ', -3, 'Technology'], ['QLD', 2, 'Technology'], ['TECL', 3, 'Technology'],
  ['SPXL', 3, 'S&P 500'], ['UPRO', 3, 'S&P 500'], ['SSO', 2, 'S&P 500'], ['SPXU', -3, 'S&P 500'], ['SPXS', -3, 'S&P 500'], ['SDS', -2, 'S&P 500'],
  ['NVDL', 2, 'Mag7'], ['TSLL', 2, 'Mag7'], ['AAPU', 2, 'Mag7'], ['AMZU', 2, 'Mag7'], ['GGLL', 2, 'Mag7'], ['METU', 2, 'Mag7'], ['MSFU', 2, 'Mag7'],
  ['TNA', 3, 'Russell 2000'], ['TZA', -3, 'Russell 2000'], ['UWM', 2, 'Russell 2000'],
  ['UDOW', 3, 'Dow Jones'], ['SDOW', -3, 'Dow Jones'], ['FAS', 3, 'Financials'], ['FAZ', -3, 'Financials'],
  ['BITX', 2, 'Bitcoin'], ['BITU', 2, 'Bitcoin'], ['MSTU', 2, 'Bitcoin'], ['UGL', 2, 'Oro'], ['NUGT', 2, 'Oro'], ['AGQ', 2, 'Plata'],
];
const LV = { d: {}, aum: {}, aumAt: 0 };
async function levLoad() {
  let bad = 0;
  for (const [t] of LEV) {
    try { const n = await yahooDaily(t, LV.d[t]?.length > 200 ? '5d' : '2y'); const m = new Map(LV.d[t] || []); n.forEach(([d, v]) => m.set(d, v)); LV.d[t] = [...m.entries()].sort((a, b) => a[0] < b[0] ? -1 : 1).slice(-520); } catch { bad++; }
    await sleep(200);
  }
  if (Date.now() - LV.aumAt > 20 * 3600e3) {
    try { const c = await yahooCrumb();
      for (const [t] of LEV) { try { const j = await getJSON(`https://query1.finance.yahoo.com/v10/finance/quoteSummary/${t}?modules=summaryDetail,defaultKeyStatistics&crumb=${encodeURIComponent(c.crumb)}`, { headers: { ...UA, Cookie: c.cookie } });
        const r = j?.quoteSummary?.result?.[0]; const a = r?.summaryDetail?.totalAssets?.raw ?? r?.defaultKeyStatistics?.totalAssets?.raw; if (a) LV.aum[t] = a; } catch {} await sleep(250); }
      LV.aumAt = Date.now(); } catch {}
  }
  out({ t: 'lev', at: Date.now(), d: LV.d, aum: LV.aum, def: LEV });
  status('ETF apalancados', bad > LEV.length / 2 ? 'error' : 'ok', `${LEV.length - bad}/${LEV.length} ETF · AUM de ${Object.keys(LV.aum).length}`);
}
const ncdf = (x) => 0.5 * (1 + Math.tanh(0.7978845608 * (x + 0.044715 * x ** 3)));
const bsD = (S, K, T, v) => { const sq = v * Math.sqrt(T); const d1 = (Math.log(S / K) + 0.5 * v * v * T) / sq; return { d1, d2: d1 - sq, phi: Math.exp(-0.5 * d1 * d1) / Math.sqrt(2 * Math.PI) }; };
const bsGamma = (S, K, T, v) => { if (T <= 0 || v <= 0) return 0; const d1 = (Math.log(S / K) + 0.5 * v * v * T) / (v * Math.sqrt(T)); return Math.exp(-0.5 * d1 * d1) / Math.sqrt(2 * Math.PI) / (S * v * Math.sqrt(T)); };
// Cboe no sirve la cadena de NDX en su CDN (403): se usa la de QQQ, que replica el Nasdaq 100, y los strikes se pasan a puntos
// del índice con el cociente k = ^NDX/QQQ de Yahoo (gamma /k, interés abierto /k): la gamma en dólares no cambia.
async function cboeChain(sym) { const j = await getJSON(`https://cdn.cboe.com/api/global/delayed_quotes/options/${sym}.json`, { timeout: 45000, headers: { Referer: 'https://www.cboe.com/', Origin: 'https://www.cboe.com' } }); return j.data || j; }
async function yahooLast(sym) { const j = await getJSON(`https://query1.finance.yahoo.com/v8/finance/chart/${encodeURIComponent(sym)}?range=1d&interval=1d`); const v = +j?.chart?.result?.[0]?.meta?.regularMarketPrice; if (!v) throw new Error('no price for ' + sym); return v; }
async function gexLoad(und = 'SPX') {
  let D, k = 1, proxy = null;
  try { D = await cboeChain('_' + und); }
  catch (e) {
    if (und !== 'NDX' || !/HTTP 40[34]/.test(e.message)) throw e;
    D = await cboeChain('QQQ'); proxy = 'QQQ';
    const q = +(D.current_price ?? D.close ?? D.last); k = (await yahooLast('^NDX')) / q;
    if (!(k > 20 && k < 60)) throw new Error('bad NDX/QQQ ratio ' + k);
  }
  const S0 = +(D.current_price ?? D.close ?? D.last) * k; const opts = D.options || [];
  if (!S0 || !opts.length) throw new Error('empty chain');
  const now = Date.now(), rows = [];
  for (const o of opts) {
    const m = /(\d{6})([CP])(\d{8})$/.exec(o.option || o.symbol || ''); if (!m) continue;
    const oi = (+o.open_interest || 0) / k; if (!oi) continue; // en QQQ, contratos equivalentes del índice (cada uno vale 1/k)
    const exp = Date.UTC(2000 + +m[1].slice(0, 2), +m[1].slice(2, 4) - 1, +m[1].slice(4, 6), 21); const T = Math.max((exp - now) / (365 * 864e5), 0.5 / 365);
    if (T > 1.1) continue;
    const K = +m[3] / 1000 * k, iv = +o.iv || 0, c = m[2] === 'C' ? 1 : -1; const g = (+o.gamma ? +o.gamma / k : 0) || bsGamma(S0, K, T, iv);
    rows.push({ K, T, iv, c, oi, g, dte: Math.round(T * 365) });
  }
  // convención habitual: los dealers están largos en calls y cortos en puts de los clientes
  const per1 = (S, r) => r.c * (S === S0 ? r.g : bsGamma(S, r.K, r.T, r.iv)) * r.oi * 100 * S * S * 0.01;
  let tot = 0, tot0 = 0, vex = 0, chx = 0; const byK = new Map(), byE = {};
  // vanna: dealer futures flow if implied vol falls 1 pt; charm: flow from one day of time decay (dealers long calls, short puts)
  for (const r of rows) { if (!(r.iv > 0) || r.dte < 1) continue; const { d2, phi } = bsD(S0, r.K, r.T, r.iv); const vanna = -phi * d2 / r.iv, charm = phi * d2 / (2 * r.T); vex += r.c * vanna * 0.01 * r.oi * 100 * S0; chx += -r.c * charm / 365 * r.oi * 100 * S0; }
  for (const r of rows) { const v = per1(S0, r); tot += v; if (r.dte <= 1) tot0 += v; if (Math.abs(r.K / S0 - 1) < 0.12) { const a = byK.get(r.K) || [0, 0]; a[r.c > 0 ? 0 : 1] += v; byK.set(r.K, a); } const e = r.dte <= 1 ? '0-1d' : r.dte <= 7 ? '2-7d' : r.dte <= 35 ? '8-35d' : '>35d'; byE[e] = (byE[e] || 0) + v; }
  const sub = rows.filter((r) => r.T < 0.5 && r.iv > 0);
  const prof = []; for (let k = -40; k <= 40; k++) { const S = S0 * (1 + k / 400); let t = 0; for (const r of sub) t += per1(S, r); prof.push([Math.round(S * 100) / 100, t]); }
  let flip = null; for (let i = 1; i < prof.length; i++) if (Math.sign(prof[i][1]) !== Math.sign(prof[i - 1][1])) { const [a, b] = [prof[i - 1], prof[i]]; const x = a[0] + (b[0] - a[0]) * (-a[1]) / (b[1] - a[1]); if (flip == null || Math.abs(x - S0) < Math.abs(flip - S0)) flip = x; }
  const ks = [...byK.entries()].sort((a, b) => a[0] - b[0]);
  const cw = ks.filter(([k]) => k >= S0).sort((a, b) => b[1][0] - a[1][0])[0]?.[0] ?? null, pw = ks.filter(([k]) => k <= S0).sort((a, b) => a[1][1] - b[1][1])[0]?.[0] ?? null;
  const day = new Date().toISOString().slice(0, 10); const h = (ST.gexh ||= {})[und] ||= []; if (!h.length || h[h.length - 1][0] !== day) h.push([day, tot, S0]); else h[h.length - 1] = [day, tot, S0]; if (h.length > 400) h.shift();
  return { und, at: now, S: S0, tot, tot0, vex, chx, flip, cw, pw, byK: ks.map(([k, [c, p]]) => [k, c, p]), byE, prof, n: rows.length, hist: h, ...(proxy ? { proxy } : {}) };
}
async function gexAll() { const res = {}; for (const u of ['SPX', 'NDX']) { try { res[u] = await gexLoad(u); } catch (e) { status('Gamma de dealers (Cboe)', 'error', u + ': ' + e.message); } await sleep(1500); }
  if (Object.keys(res).length) { out({ t: 'gex', at: Date.now(), d: res }); status('Gamma de dealers (Cboe)', 'ok', Object.values(res).map((r) => `${r.und}${r.proxy ? ' (via ' + r.proxy + ')' : ''} ${(r.tot / 1e9).toFixed(1)} $bn per 1%`).join(' · ')); } }
function startMech() {
  const open = () => { const d = new Date(), h = d.getUTCHours() + d.getUTCMinutes() / 60, wd = d.getUTCDay(); return wd > 0 && wd < 6 && h >= 13.4 && h <= 21.3; };
  setTimeout(() => levLoad().catch((e) => status('ETF apalancados', 'error', e.message)), 30000);
  setTimeout(() => gexAll().catch(() => {}), 40000);
  setInterval(() => { if (open()) levLoad().catch(() => {}); }, 10 * 60000);
  setInterval(() => { if (open()) gexAll().catch(() => {}); }, 15 * 60000);
  setInterval(() => { if (!open()) { levLoad().catch(() => {}); gexAll().catch(() => {}); } }, 4 * 3600e3);
}

/* ---------- CALENDARIO ECONÓMICO con impacto (ForexFactory, semana actual) ---------- */
// El feed de ForexFactory se regenera cada hora y da 429 si se pide más (cada reinicio del motor lo pedía).
// Se guarda en ecal.json: con menos de 1 h se usa la copia; si falla, se emite la copia y se reintenta en 20 min.
const ECAL = path.join(DIR, 'ecal.json');
let ecalRetry = null;
async function ecalLoad() {
  let c = null; try { c = JSON.parse(fs.readFileSync(ECAL, 'utf8')); } catch {}
  const mapIt = (j) => (Array.isArray(j) ? j : []).map((x) => ({ t: x.title, c: x.country, d: x.date, i: x.impact, f: x.forecast || '', p: x.previous || '', a: x.actual || '' }));
  const week = (at) => { const d = new Date(at); d.setUTCHours(0, 0, 0, 0); d.setUTCDate(d.getUTCDate() - d.getUTCDay()); return +d; };
  const fresh = c?.items?.length && Date.now() - c.at < 3600e3 && week(c.at) === week(Date.now());
  let items, at, note = '';
  if (fresh) ({ items, at } = c);
  else {
    try {
      const t = await politeText('https://nfs.faireconomy.media/ff_calendar_thisweek.json', { cool: 30 });
      items = mapIt(JSON.parse(t)); at = Date.now();
      if (!items.length) throw new Error('empty calendar');
      try { fs.writeFileSync(ECAL, JSON.stringify({ at, items })); } catch {}
    } catch (e) {
      clearTimeout(ecalRetry); ecalRetry = setTimeout(() => ecalLoad().catch(() => {}), 20 * 60000);
      if (!c?.items?.length || week(c.at) !== week(Date.now())) throw e;
      ({ items, at } = c); note = ` · saved copy from ${new Date(at).toISOString().slice(5, 16).replace('T', ' ')} UTC (${e.message})`;
    }
  }
  out({ t: 'ecal', at, items });
  try { if (fcLogTick()) fchEmit(); } catch {}
  status('Calendario económico', 'ok', `${items.length} data points this week · ${items.filter((x) => x.i === 'High').length} high impact${note}`);
}

/* ---------- FOMC DOT PLOT: Figure 2 of the Summary of Economic Projections (accessible HTML) ---------- */
const DOTS_ST = { list: [] };
async function dotsLoad() {
  const cal = await getText('https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm', { timeout: 30000 });
  const dates = [...new Set([...cal.matchAll(/fomcprojtabl(\d{8})\.htm/g)].map((m) => m[1]))].sort().slice(-6);
  const list = [];
  for (const d of dates) {
    try {
      const h = await getText(`https://www.federalreserve.gov/monetarypolicy/fomcprojtabl${d}.htm`, { timeout: 30000 });
      let yrs = [], rows = [];
      const cells = (row) => [...row.matchAll(/<t[hd][^>]*>([\s\S]*?)<\/t[hd]>/gi)].map((m) => m[1].replace(/<[^>]+>/g, '').replace(/&nbsp;/g, ' ').trim());
      for (const mm of h.matchAll(/Figure 2\./gi)) {
        const i = mm.index, j = h.indexOf('Figure 3', i + 10); const seg = h.slice(i, j > 0 ? j : i + 80000); const t0 = seg.indexOf('<table'); if (t0 < 0) continue;
        const tb = seg.slice(t0, seg.indexOf('</table>', t0) + 8); const trs = [...tb.matchAll(/<tr[\s\S]*?<\/tr>/gi)].map((m) => cells(m[0]));
        const head = trs.find((r) => r.some((c) => /^20\d\d$/.test(c))); if (!head) continue;
        yrs = head.filter((c) => /^20\d\d$|longer/i.test(c)).map((c) => /longer/i.test(c) ? 'LR' : c);
        rows = trs.filter((r) => /^\d+(\.\d+)?$/.test(r[0])).map((r) => [+r[0], yrs.map((_, k) => +(r[k + 1] || 0) || 0)]).filter((r) => r[1].some((x) => x > 0));
        if (rows.length) break;
      }
      if (rows.length && yrs.length) list.push({ d: `${d.slice(0, 4)}-${d.slice(4, 6)}-${d.slice(6, 8)}`, yrs, rows });
    } catch {}
    await sleep(800);
  }
  if (list.length) { DOTS_ST.list = list; out({ t: 'dots', at: Date.now(), list }); status('Fed dot plot', 'ok', list.length + ' projection rounds'); }
  else status('Fed dot plot', 'error', 'could not read Figure 2');
}
function startMarket() {
  startTreas(); startMech();
  setTimeout(() => dotsLoad().catch((e) => status('Fed dot plot', 'error', e.message)), 45000); setInterval(() => dotsLoad().catch(() => {}), 12 * 3600e3);
  ecalLoad().catch((e) => status('Calendario económico', 'error', e.message)); setInterval(() => ecalLoad().catch(() => {}), 2 * 3600e3);
  setTimeout(() => sectLoad().catch((e) => status('Sectores (Yahoo)', 'error', e.message)), 20000); setInterval(() => sectLoad().catch(() => {}), 6 * 3600e3);
  mktLoad().catch((e) => status('Mercado (Yahoo)', 'error', e.message));
  startXhist();
  setInterval(() => { const h = new Date().getUTCHours(); if (h >= 13 && h <= 22) mktLoad().catch(() => {}); }, 10 * 60000);
  setInterval(() => { const h = new Date().getUTCHours(); if (h < 13 || h > 22) mktLoad().catch(() => {}); }, 3 * 3600e3);
}
function startEarnings() {
  every(60 * 60000, async () => {
    const rows = [];
    let err = null;
    for (const day of bizDays(-5, 17)) {
      try {
        const j = await getJSON(`https://api.nasdaq.com/api/calendar/earnings?date=${day}`, { headers: NASDAQ_H });
        for (const r of j?.data?.rows || []) {
          const mc = +String(r.marketCap || '').replace(/[$,]/g, '') || 0;
          if (mc >= 1e9 && r.symbol) { const k = String(r.symbol).replace(/[./]/, '-'), a = (SW.earn.get(k) || []).filter((x) => x.d !== day); a.push({ d: day, tm: String(r.time || '').replace('time-', '').replace('not-supplied', '') }); SW.earn.set(k, a.slice(-6)); }
          if (mc < 2e10 && !FOCUS_ALL.has(r.symbol)) continue;
          rows.push({ d: day, tk: r.symbol, name: String(r.name || '').replace(/,? (Inc|Corporation|Corp|plc|Ltd|Limited|Company|Co)\.?$/, '').slice(0, 30), mc: Math.round(mc / 1e9), time: String(r.time || '').replace('time-', ''), est: r.epsForecast || '', n: +r.noOfEsts || 0, ly: r.lastYearEPS || '', eps: r.eps || '', sur: r.surprise || '', fq: r.fiscalQuarterEnding || '' });
        }
      } catch (e) { err = e.message; }
      await sleep(400);
    }
    if (rows.length) {
      out({ t: 'earn', rows });
      status('Nasdaq resultados', err ? 'error' : 'ok', `${rows.length} companies${err ? ' · ' + err : ''}`);
      for (const r of rows) {
        const s = parseFloat(r.sur);
        if (r.eps && r.eps !== 'N/A' && isFinite(s) && !seenEps.has(r.tk + r.fq)) {
          seenEps.add(r.tk + r.fq);
          if (!earnInit && (FOCUS_ALL.has(r.tk) || r.mc >= 200) && Math.abs(s) >= 10 && Date.now() - Date.parse(r.d) < 3 * 864e5) {
            const pm = PM.earn.get(r.tk);
            out({ t: 'alert', kind: 'resultados', p: 2, title: `${r.tk} reports EPS ${r.eps} versus ${r.est} consensus (surprise ${s > 0 ? '+' : ''}${fn(s, 1)}%)${pm ? ` · Polymarket gave ${fn(pm.p * 100, 0)}% that it would beat` : ''}`, src: 'Nasdaq' });
          }
        }
      }
      earnInit = false;
    } else if (err) status('Nasdaq resultados', 'error', err);
  });
  // mercados de Polymarket «¿batirá resultados?»
  every(10 * 60000, async () => {
    try {
      const evs = [];
      for (const off of [0, 100]) { const j = await getJSON(`https://gamma-api.polymarket.com/events?active=true&closed=false&tag_slug=earnings&limit=100&offset=${off}`); evs.push(...(j || [])); if ((j || []).length < 100) break; await sleep(300); }
      const pm = {};
      for (const ev of evs) {
        const m = (ev.markets || [])[0]; if (!m) continue;
        const tk = ((ev.title || '').match(/\(([A-Z.]{1,6})\)/) || [])[1]; if (!tk) continue;
        let pr = m.outcomePrices; try { pr = JSON.parse(pr); } catch {} let tok = m.clobTokenIds; try { tok = JSON.parse(tok); } catch {}
        const it = { id: m.id, tk, p: +((pr || [])[0]), q: m.question || ev.title, end: m.endDate, vol: +(ev.volume24hr || 0), token: (tok || [])[0], url: 'https://polymarket.com/event/' + ev.slug };
        if (!isFinite(it.p)) continue;
        const prev = PM.earn.get(tk);
        if (!prev || Date.parse(it.end) < Date.parse(prev.end) && Date.parse(it.end) > Date.now() - 3 * 864e5) PM.earn.set(tk, it);
      }
      for (const [tk, it] of PM.earn) pm[tk] = { p: it.p, q: it.q, end: it.end, vol: it.vol, url: it.url, id: it.id };
      out({ t: 'pmearn', pm });
      status('Polymarket resultados', 'ok', Object.keys(pm).length + ' companies with a «will it beat?» market');
      // histórico de 1 semana para las de la lista foco y las grandes de esta semana
      for (const [tk, it] of PM.earn) {
        if (!FOCUS_ALL.has(tk) && Date.parse(it.end) - Date.now() > 10 * 864e5) continue;
        try { const pts = await pmHistory(it.token, '1w'); if (pts.length) out({ t: 'pmhist', id: it.id, h: '1w', pts }); } catch {}
        await sleep(300);
      }
    } catch (e) { status('Polymarket resultados', 'error', e.message); }
  });
}
const ITEMS_8K = { '1.01': 'Material agreement', '1.02': 'Termination of material agreement', '1.03': 'Bankruptcy', '2.01': 'Acquisition or disposal of assets', '2.02': 'Results', '2.03': 'New debt', '2.05': 'Restructuring/layoffs', '2.06': 'Asset impairment', '3.01': 'Delisting notice', '4.01': 'Change of auditor', '5.02': 'Change of officers', '5.07': 'Shareholder vote', '7.01': 'Investor information', '8.01': 'Other events', '9.01': 'Exhibits' };
const SEC_FORMS = /^(8-K|8-K\/A|4|6-K|10-Q|10-K|SC 13D|SC 13D\/A|SC 13G|SC 13G\/A|SCHEDULE 13D|SCHEDULE 13G)$/;
ST.sec ||= {};
function startSec() {
  const UAs = { 'User-Agent': `TerminalGeomacro personal research ${CFG.secContact || 'terminal-geomacro@users.noreply.github.com'}`, Accept: 'application/json, text/xml, */*' };
  let cik = null, first = !Object.keys(ST.sec).length;
  const loadCik = async () => { const j = await getJSON('https://www.sec.gov/files/company_tickers.json', { headers: UAs }); cik = {}; for (const v of Object.values(j)) cik[v.ticker] = v.cik_str; };
  const parse4 = async (c, acc, doc) => {
    const url = `https://www.sec.gov/Archives/edgar/data/${c}/${acc.replace(/-/g, '')}/${doc.replace(/^xslF345X\d+\//, '')}`;
    const x = await getText(url, { headers: UAs });
    const tag = (b, t) => decode(((b.match(new RegExp(`<${t}>[\\s\\S]*?<value>([\\s\\S]*?)</value>`)) || b.match(new RegExp(`<${t}>([^<]*)</${t}>`)) || [])[1]) || '');
    const owner = decode((x.match(/<rptOwnerName>([^<]*)</) || [])[1] || '');
    const title = decode((x.match(/<officerTitle>([^<]*)</) || [])[1] || ((x.match(/<isDirector>(1|true)</) ? 'Director' : '')));
    let shares = 0, value = 0, code = '', plan = /10b5-1/i.test(x);
    for (const b of x.match(/<nonDerivativeTransaction>[\s\S]*?<\/nonDerivativeTransaction>/g) || []) {
      const cd = tag(b, 'transactionCode'); const sh = +tag(b, 'transactionShares') || 0; const pxx = +tag(b, 'transactionPricePerShare') || 0; const ad = tag(b, 'transactionAcquiredDisposedCode');
      if (!['P', 'S'].includes(cd)) { if (!code) code = cd; continue; }
      code = code === 'P' || code === 'S' ? code : cd; const sgn = ad === 'D' ? -1 : 1; shares += sgn * sh; value += sgn * sh * pxx;
    }
    return { owner: owner.slice(0, 40), title: title.slice(0, 40), code, shares: Math.round(shares), value: Math.round(value), plan, url };
  };
  every(4 * 60000, async () => {
    if (!cik) { try { await loadCik(); } catch (e) { status('SEC EDGAR', 'error', `${e.message}${/403/.test(e.message) ? ' · add a contact email in Settings' : ''}`); return; } }
    const items = [];
    let err = null;
    for (const tk of FOCUS_ALL) {
      const c = cik[tk]; if (!c) continue;
      try {
        const j = await getJSON(`https://data.sec.gov/submissions/CIK${String(c).padStart(10, '0')}.json`, { headers: UAs });
        const r = j.filings?.recent; if (!r) continue;
        for (let i = 0; i < Math.min(r.form.length, 60); i++) {
          const form = r.form[i], acc = r.accessionNumber[i], date = r.filingDate[i];
          if (!SEC_FORMS.test(form) || Date.now() - Date.parse(date) > 30 * 864e5) continue;
          const key = tk + acc;
          if (ST.sec[key]) { items.push(ST.sec[key]); continue; }
          const it = { tk, form, date, at: Date.parse(r.acceptanceDateTime[i]) || Date.parse(date), acc, items: (r.items[i] || '').split(',').filter(Boolean), desc: r.primaryDocDescription[i] || '', url: `https://www.sec.gov/Archives/edgar/data/${c}/${acc.replace(/-/g, '')}/${r.primaryDocument[i]}` };
          it.itemsEs = it.items.map((x) => ITEMS_8K[x] || x).filter((x) => x !== 'Exhibits');
          if (form === '4') { try { it.ins = await parse4(c, acc, r.primaryDocument[i]); } catch {} await sleep(150); }
          ST.sec[key] = it; items.push(it);
          if (!first) {
            if (form === '4' && it.ins?.code === 'P' && it.ins.value >= 1e6) out({ t: 'alert', kind: 'directivos', p: 2, title: `${tk}: ${it.ins.owner} (${it.ins.title || 'insider'}) buys ${usdTxt(it.ins.value)} in shares on the open market`, src: 'SEC Form 4', url: it.url });
            else if (/^8-K/.test(form) && it.items.some((x) => ['1.01', '1.03', '2.01', '2.02', '2.05', '2.06', '3.01', '5.02'].includes(x))) out({ t: 'alert', kind: 'hecho relevante', p: 2, title: `${tk} · 8-K: ${it.itemsEs.join(', ')}`, src: 'SEC EDGAR', url: it.url });
            else if (/13D/.test(form)) out({ t: 'alert', kind: 'participación', p: 2, title: `${tk}: new filing ${form} (activist stake ≥5%)`, src: 'SEC EDGAR', url: it.url });
          }
        }
      } catch (e) { err = tk + ' ' + e.message; }
      await sleep(180);
    }
    first = false;
    for (const k in ST.sec) if (Date.now() - Date.parse(ST.sec[k].date) > 35 * 864e5) delete ST.sec[k];
    out({ t: 'sec', items: items.sort((a, b) => b.at - a.at).slice(0, 300) });
    status('SEC EDGAR', err ? 'error' : 'ok', `${items.length} filings in 30 days from ${FOCUS_ALL.size} companies${err ? ' · ' + err : ''}`);
  });
}
const usdTxt = (x) => (Math.abs(x) >= 1e6 ? fn(x / 1e6, 1) + ' M$' : fn(x / 1e3, 0) + ' k$');

/* =====================================================================
   Demostración y arranque
   ===================================================================== */
function demo() {
  const px = { WTI: 76.1, Brent: 82.4, Oro: 3672, Plata: 42.2, 'S&P 500': 6938, 'Nasdaq 100': 25990, DXY: 97.15, EURUSD: 1.0735, USDJPY: 162.1, Bitcoin: 86000 };
  status('DEMO', 'ok', 'simulated data');
  setInterval(() => { for (const k in px) { px[k] *= 1 + (Math.random() - 0.5) * 0.0014; out({ t: 'px', k, px: +px[k].toFixed(4), src: 'demo' }); } }, 1000);
  const heads = [['Iran says tanker hit by mine near Strait of Hormuz', 'G.News · Reuters'], ['Iran says a tanker was hit by mine near the Strait of Hormuz', 'TG · FinancialJuice'], ['ECB raises rates by 25 basis points to 2.75%', 'BCE'],
    ['Houthi missile intercepted near Riyadh', 'TG · clashreport'], ['China extends rare earth export controls', 'G.News · FT'], ['Fed Governor says more hikes possible', 'Fed · discursos']];
  let i = 0;
  setInterval(() => { const [h, s] = heads[i++ % heads.length]; emitNews({ title: h + (i > heads.length ? ' ' + i : ''), url: 'https://example.com', src: s, tier: s.startsWith('TG') ? 3 : 2, unverified: s.startsWith('TG') }); }, 3500);
  setInterval(() => out({ t: 'whale', wallet: '0xabc' + i, name: 'demo', side: 'BUY', outcome: 'Yes', price: 0.12, size: 120000, notional: 14400, title: 'US strike on Iran by December 31?', score: 78, reasons: ['bet against consensus at 12¢', 'almost new wallet (3 trades)'], n: 3, ageDays: 0.4, mkUrl: 'https://polymarket.com', time: Date.now() }), 6000);
  setInterval(() => out({ t: 'block', k: 'WTI', side: Math.random() > 0.5 ? 'BUY' : 'SELL', notional: 420000, px: px.WTI, fills: 7, slip: 0.04, addr: '0xdemo', repeat: 2 }), 5000);
  setInterval(() => out({ t: 'scan', rows: Object.keys(px).map((k) => ({ k, px: px[k], r4: Math.random() - 0.5, z4: (Math.random() - 0.5) * 5, r24: Math.random() * 2 - 1, z24: (Math.random() - 0.5) * 5, brk: 0, volx: 1 + Math.random(), oi24: Math.random() * 30 - 15, fundAnn: Math.random() * 40 - 20, imb: Math.random() - 0.5, score: Math.random() * 4 })) }), 4000);
}
out({ t: 'hello', version: 12, ver: VER, node: process.version, ws: typeof WebSocket !== 'undefined', dir: DIR });
if (DEMO) demo();
else {
  try {
    const lines = fs.readFileSync(LOG, 'utf8').trim().split('\n').slice(-500);
    for (const l of lines) { try { const o = JSON.parse(l); if (o.t === 'news') recent.push({ ...o, tk: tokens(o.title || '') }); out({ ...o, old: true, replay: true }); } catch {} }
  } catch {}
  startHyperliquid(); startPolymarket(); startFeeds(); startTelegram(); startGdelt(); startFirms(); startAis(); startUsgs();
  startMacro(); startNowcasts(); startPmHistory(); startMarket(); startCryptoFlow(); startChain(); startCmdty(); startG10(); startBanks(); startOil(); startSwu(); startOpt();
  setTimeout(hlUniverse, 8000); setInterval(hlUniverse, 5 * 60000);
  setInterval(scan, 60000); setTimeout(scan, 25000);
  detectOllama().then(aiLoop);
  { const k = (x) => (x ? 'key ✓' : 'no key'); status('SOKO (Gemini)', CFG.geminiKey ? 'ok' : 'off', CFG.geminiKey ? 'key ✓ · model ' + (CFG.geminiModel || LLMP.gemini[3]) : 'add the free Gemini key (aistudio.google.com/apikey) in Sources'); }
}
process.stdin.on('end', () => process.exit(0));
