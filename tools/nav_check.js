#!/usr/bin/env node
// Static navigation check for index.html (no browser, no engine).
// Usage: node tools/nav_check.js [path/to/index.html]   → exit 1 on any failure.
// Checks: CMDS0 has no duplicate keys; every command target is a view in VIEWS (or a view redirected by route())
// and its section exists (SECT tab, Macro screen or Macro alias); every F-bar letter is bound to the view it links;
// side-menu entries point to real views (limits ≤ 6 groups, ≤ 7 entries are reported, not enforced);
// no search-index hash points to a dead view.
'use strict';
const fs = require('fs'), path = require('path');
const file = process.argv[2] || path.join(__dirname, '..', 'index.html');
const html = fs.readFileSync(file, 'utf8');
const fail = [], warn = [];
const ok = (c, m) => { if (!c) fail.push(m) };

// literal right after `marker`, balanced on {} or []
function lit(src, marker) {
  const i = src.indexOf(marker); if (i < 0) throw new Error('not found: ' + marker);
  let j = i + marker.length; const open = src[j], close = open === '{' ? '}' : ']'; let d = 0, q = null;
  for (let k = j; k < src.length; k++) {
    const c = src[k];
    if (q) { if (c === '\\') { k++; continue } if (c === q) q = null; continue }
    if (c === "'" || c === '"' || c === '`') { q = c; continue }
    if (c === open) d++; else if (c === close && --d === 0) return src.slice(j, k + 1);
  }
  throw new Error('unbalanced: ' + marker);
}
const ev = (code, names = [], vals = []) => new Function(...names, 'return (' + code + ')')(...vals);

const VIEWS = ev(lit(html, 'const VIEWS='));
const SECT = ev(lit(html, 'const SECT='));
const SCR = ev(lit(html, 'const SCR='));
const SCRK = Object.keys(SCR);
const SIDE_MX = ev(lit(html, 'const SIDE_MX='));
const SIDE = ev(lit(html, 'const SIDE='), ['SCRK', 'SIDE_MX', 'SUBS'], [SCRK, SIDE_MX, () => null]);
const c0 = lit(html, 'const CMDS0=');
const CMDS0 = ev(c0);
// redirects in route(): `const R={lab:...,top:...}` plus the fixed ones
const routeSrc = html.slice(html.indexOf('function route()'), html.indexOf('function route()') + 1500);
const RED = new Set((/const R=\{([^}]*)\}/.exec(routeSrc)?.[1] || '').split(',').map(x => x.split(':')[0].trim()).filter(Boolean));
const MX_ALIAS = new Set(['taylor', 'rec', 'empl', 'qe']); // mxRoute aliases

// 1. duplicate keys in the CMDS0 literal
{
  const body = c0.slice(1, -1); const keys = []; let cur = '', q = null;
  for (let k = 0; k < body.length; k++) {
    const c = body[k];
    if (q) { cur += c; if (c === q) q = null; continue }
    if (c === "'" || c === '"') { q = c; cur += c; continue }
    if (c === ',') { keys.push(cur); cur = '' } else cur += c;
  }
  if (cur.trim()) keys.push(cur);
  const seen = new Map();
  keys.map(e => e.split(/:(?=\s*['"])/)[0].trim().replace(/^['"]|['"]$/g, '')).forEach(k => seen.set(k, (seen.get(k) || 0) + 1));
  [...seen].filter(([, n]) => n > 1).forEach(([k, n]) => fail.push(`CMDS0: key ${k} defined ${n} times`));
}

// 2. targets
const target = (h, where) => {
  const [v, s] = String(h).replace(/^#/, '').split('/');
  if (!VIEWS.includes(v)) { if (RED.has(v)) return; fail.push(`${where}: view «${v}» not in VIEWS and not redirected`); return }
  if (!s) return;
  if (v === 'macro') { ok(SCRK.includes(s) || MX_ALIAS.has(s), `${where}: macro screen «${s}» does not exist`); return }
  if (SECT[v]) ok(SECT[v].some(t => t[0] === s), `${where}: section «${v}/${s}» not in SECT.${v}`);
  else fail.push(`${where}: «${v}» has no sections, «/${s}» goes nowhere`);
};
Object.entries(CMDS0).forEach(([k, h]) => target(h, 'CMDS0.' + k));
ok(!/CMDS=Object\.fromEntries|Object\.assign\(CMDS,/.test(html), 'CMDS must be the CMDS0 literal (no second command table)');

// 3. F-bar letters
{
  const fk = /<nav class="fk"[^>]*>([\s\S]*?)<\/nav>/.exec(html)[1];
  const LK = ev('{' + (/LK=\{([^}]*)\}/.exec(html) || [, ''])[1] + '}');
  for (const m of fk.matchAll(/<a href="#([^"]+)"><b>([^<]+)<\/b>([^<]*)<\/a>/g)) {
    const [, href, key, name] = m; target(href, 'F-bar ' + name);
    const f = /^F(\d+)$/.exec(key);
    if (f) ok(VIEWS[+f[1] - 1] === href.split('/')[0], `F-bar ${key} ${name}: F${f[1]} opens ${VIEWS[+f[1] - 1]}, link is #${href}`);
    else ok(LK[key.toLowerCase()] === href.split('/')[0], `F-bar ${key} ${name}: letter not bound to #${href} (LK map)`);
    ok(!f && CMDS0[key] ? CMDS0[key] === href || CMDS0[key].split('/')[0] === href : true, `F-bar ${key}: command ${key} → ${CMDS0[key]}, link is #${href}`);
  }
}

// 4. side menu
SIDE.forEach(([g, items]) => {
  items.forEach(([k, f, n]) => { if (k !== '#colores') target(k, `SIDE ${g} › ${n}`) });
  if (items.length > 7) fail.push(`SIDE group ${g}: ${items.length} entries (limit 7)`);
});
if (SIDE.length > 6) fail.push(`SIDE: ${SIDE.length} groups (limit 6)`);
const VTAG = ev(lit(html, 'const VTAG='));
Object.keys(VTAG).forEach(v => ok(VIEWS.includes(v), `VTAG.${v}: not a view`));

// 5. search index
{
  const i = html.indexOf('function searchIndex()'); const body = html.slice(i, html.indexOf('\nfunction fuzzy', i));
  const scr = /\[\[('monitor'[\s\S]*?)\]\]\.forEach/.exec(body);
  if (scr) ev('[[' + scr[1] + ']]').forEach(([v]) => ok(VIEWS.includes(v), `searchIndex screen «${v}» not in VIEWS`));
  for (const m of body.matchAll(/location\.hash='#([a-z]+(?:\/[a-z]+)?)'/g)) target(m[1], 'searchIndex');
  ok(/Object\.entries\(SECT\)\.filter\(\(\[v\]\)=>VIEWS\.includes\(v\)\)/.test(body), 'searchIndex must list SECT tabs of live views only');
}

// 6. evidence registry (v57): every EVID key is a real view (and section when the view has tabs; a third part is a block inside it),
// every h-id has a file in research/findings/ (H… → H<id>_*.md, F1-F3 → _relations_19.md)
{
  const EVID = ev(lit(html, 'const EVID='));
  const fdir = path.join(__dirname, '..', 'research', 'findings');
  const files = fs.existsSync(fdir) ? fs.readdirSync(fdir) : [];
  Object.entries(EVID).forEach(([k, e]) => {
    const [v, sec] = k.split('/');
    if (!VIEWS.includes(v)) { fail.push(`EVID.${k}: view «${v}» not in VIEWS`); return }
    if (SECT[v] && sec) ok(SECT[v].some(t => t[0] === sec), `EVID.${k}: section «${v}/${sec}» not in SECT.${v}`);
    ok(['tested', 'descriptive', 'insample', 'untested', 'refuted'].includes(e.s), `EVID.${k}: status «${e.s}» unknown`);
    String(e.h || '').split(',').map(x => x.trim()).filter(Boolean).forEach(h => {
      const hit = /^F\d+$/.test(h) ? files.includes('_relations_19.md') : files.some(f => f.startsWith(h + '_') && f.endsWith('.md'));
      ok(hit, `EVID.${k}: finding ${h} has no file in research/findings/`);
    });
  });
}

warn.forEach(w => console.log('WARN ' + w));
fail.forEach(f => console.log('FAIL ' + f));
console.log(`nav_check: ${Object.keys(CMDS0).length} commands, ${VIEWS.length} views, ${SIDE.length} side groups · ${fail.length} failures, ${warn.length} warnings`);
process.exit(fail.length ? 1 : 0);
