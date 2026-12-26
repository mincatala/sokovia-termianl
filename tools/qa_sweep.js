// Visual QA sweep: every screen x theme, with detectors (console errors, page overflow, elements off the right edge,
// clipped text, blurry canvases, low-contrast text) and a JPEG per screen.
// Usage: python3 -m http.server 8765 (in the repo; another port: QA_PORT=8771 node …), then
//   node tools/qa_sweep.js <outdir> <themes,comma|all> <routes,comma|all> <Look size %> <device pixel ratio> [0 = no screenshots]
// Example: node tools/qa_sweep.js /tmp/qa all all 100 1   ·   node tools/qa_sweep.js /tmp/qa125 bbg,ledger today,macro/eco 125 1.25
// Writes res.json (one entry per screen) next to the screenshots. The page needs no engine: it shows the public copy.
const {chromium}=require('playwright');const fs=require('fs');const path=require('path');
const ALLT=['bbg','sok','nomura','graphite','phosphor','ledger','aurora','obsidian','swiss','cockpit','frost','frostd'];
const ALLR=['today','monitor','top','macro/eco','macro/infl','macro/labr','macro/grow','macro/hous','macro/fed','macro/liq','macro/fisc','macro/taylor','macro/term','brain/net','brain/tri','brain/track','brain/regime','brain/xasset','brain/risk','brain/moves','studio','prob/merc','prob/ball','prob/anom','empr/foco','empr/ern','empr/sec','empr/ins','empr/cn','scan/esc','scan/bloq','cal','sect/res','sect/teo','sect/ciclo','sect/rot','sect/val','sect/tip','sect/disp','cmdty/curve','cmdty/inv','cmdty/pos','cmdty/oil','cmdty/supply','fx/res','fx/rates','fx/pos','fx/regime','fx/seas','bt','src','bonds/res','bonds/curve','bonds/priced','bonds/real','bonds/cycle','bonds/supply','bonds/guide','flow/res','flow/lvl','flow/gam','flow/vc','flow/lev','flow/cta','flow/cal','flow/chain'];
(async()=>{const [out,th,rt,zm,dp,sh]=process.argv.slice(2);fs.mkdirSync(out,{recursive:true});
 const T=th==='all'?ALLT:th.split(','),R=rt==='all'?ALLR:rt.split(','),Z=+zm||100,DPR=+dp||1,SHOTS=sh!=='0';
 const b=await chromium.launch();const res=[];
 for(const t of T){const ctx=await b.newContext({viewport:{width:Math.round(1920/DPR),height:Math.round(1040/DPR)},deviceScaleFactor:DPR});
  await ctx.addInitScript(([t,z])=>{try{localStorage.setItem('thm3',t);localStorage.setItem('uip',JSON.stringify({font:'sys',zoom:z,f40:1}))}catch(e){}},[t,Z]);
  const p=await ctx.newPage();let errs=[];p.on('pageerror',e=>errs.push('PE '+e.message));p.on('console',m=>{if(m.type()==='error')errs.push('CE '+m.text())});
  await p.goto('http://localhost:'+(process.env.QA_PORT||8765)+'/index.html#today',{waitUntil:'load'});await p.waitForTimeout(3500);
  for(const r of R){errs=[];await p.evaluate(h=>location.hash=h,r);await p.waitForTimeout(1600);
   const d=await p.evaluate(()=>{const W=innerWidth,H=innerHeight,o={};const vis=e=>{const r=e.getBoundingClientRect();return r.width>0&&r.height>0&&getComputedStyle(e).visibility!=='hidden'};
    const sel=e=>{let s=e.tagName.toLowerCase();if(e.id)s+='#'+e.id;else if(e.className&&typeof e.className==='string')s+='.'+e.className.trim().split(/\s+/).slice(0,2).join('.');const pid=e.closest('[id]');return (pid&&pid!==e?pid.id+'>':'')+s};
    o.hscroll=document.scrollingElement.scrollWidth-W;
    const view=document.querySelector('.view:not([hidden]), section.view.on')||document.body;
    const els=[...document.querySelectorAll('body *')].filter(e=>e.offsetParent!==null||getComputedStyle(e).position==='fixed');
    o.offR=[];o.clip=[];o.blur=[];o.lowc=[];
    for(const e of els){if(!vis(e))continue;const r=e.getBoundingClientRect();
     if(r.right>W+1&&r.left<W&&r.width<W*1.5&&!e.closest('[style*="overflow"]'))o.offR.push(sel(e)+' r='+Math.round(r.right));
     const cs=getComputedStyle(e);
     if(e.children.length===0&&e.textContent.trim()&&(cs.overflow.includes('hidden')||cs.overflowX==='hidden')&&e.scrollWidth>e.clientWidth+2&&cs.textOverflow!=='ellipsis')o.clip.push(sel(e)+' "'+e.textContent.trim().slice(0,30)+'"');
     if(e.tagName==='CANVAS'&&r.width>40){const dpr=devicePixelRatio;const ex=Math.abs(e.width-r.width*dpr)>1.5;if(ex)o.blur.push(sel(e)+` ${e.width}x${e.height} vs ${(r.width*dpr).toFixed(1)}x${(r.height*dpr).toFixed(1)}`)}
    }
    // contrast on leaf text
    const lum=c=>{const m=c.match(/[\d.]+/g);if(!m)return null;const [R,G,B,A]=m.map(Number);const f=v=>{v/=255;return v<=.03928?v/12.92:Math.pow((v+.055)/1.055,2.4)};return {L:.2126*f(R)+.7152*f(G)+.0722*f(B),a:A==null?1:A}};
    const bgOf=e=>{while(e&&e!==document.documentElement){const c=getComputedStyle(e).backgroundColor;const l=lum(c);if(l&&l.a>.5&&!getComputedStyle(e).backgroundImage.includes('gradient'))return l.L;e=e.parentElement}const l=lum(getComputedStyle(document.body).backgroundColor);return l?l.L:0};
    let n=0;for(const e of els){if(n>4000)break;if(!e.childNodes.length||![...e.childNodes].some(c=>c.nodeType===3&&c.textContent.trim()))continue;if(!vis(e))continue;const r=e.getBoundingClientRect();if(r.bottom<0||r.top>H)continue;n++;
     const cs=getComputedStyle(e);if(e.closest('svg'))continue;const fg=lum(cs.color);if(!fg||fg.a<.3||+cs.opacity<.5)continue;const bg=bgOf(e);const cr=(Math.max(fg.L,bg)+.05)/(Math.min(fg.L,bg)+.05);if(cr<3)o.lowc.push(sel(e)+' "'+e.textContent.trim().slice(0,24)+'" '+cr.toFixed(2))}
    for(const k of ['offR','clip','blur','lowc'])o[k]=[...new Set(o[k])];return o});
   d.t=t;d.r=r;d.errs=[...new Set(errs)];res.push(d);
   if(SHOTS)await p.screenshot({path:path.join(out,`${t}-${r.replace('/','_')}.jpg`),type:'jpeg',quality:70});
   process.stdout.write(`${t} ${r} h${d.hscroll} offR${d.offR.length} clip${d.clip.length} blur${d.blur.length} lowc${d.lowc.length} err${d.errs.length}\n`)}
  await ctx.close()}
 fs.writeFileSync(path.join(out,'res.json'),JSON.stringify(res,null,1));await b.close()})();
