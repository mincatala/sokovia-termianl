// Screenshots of the real page with a proposed style applied over it (no change to index.html).
// Usage: python3 -m http.server 8765  (in the repo), then
//   node tools/style_shots.js <current|graphite|phosphor|ledger|aurora> [today,macro,brain,studio] [outdir]
const {chromium}=require('playwright');const path=require('path');
(async()=>{const name=process.argv[2]||'current';const views=(process.argv[3]||'today,macro,brain,studio').split(',');
 const out=process.argv[4]||path.join(__dirname,'..','proposals','shots');const root=path.join(__dirname,'..');
 const b=await chromium.launch();const p=await b.newPage({viewport:{width:1600,height:900}});
 if(name!=='current')await p.addInitScript(()=>{try{localStorage.setItem('thm3','sok')}catch(e){}});
 const errs=[];p.on('pageerror',e=>errs.push(e.message));p.on('console',m=>{if(m.type()==='error')errs.push(m.text())});
 await p.goto('http://localhost:8765/index.html#today',{waitUntil:'load'});await p.waitForTimeout(4000);
 await p.addStyleTag({content:'.toast{display:none!important}'});
 if(name!=='current'){await p.addStyleTag({path:path.join(root,'proposals','styles',name+'.css')});
  await p.evaluate(n=>{document.body.classList.remove('bbg');document.body.classList.add('sty-'+n);window.dispatchEvent(new Event('resize'))},name);await p.waitForTimeout(1200)}
 for(const v of views){await p.evaluate(h=>location.hash=h,v);await p.waitForTimeout(2200);await p.evaluate(()=>window.dispatchEvent(new Event('resize')));await p.waitForTimeout(600);
  await p.screenshot({path:path.join(out,`${name}-${v.replace('/','_')}.jpg`),type:'jpeg',quality:82})}
 console.log(name,errs.length?'console errors: '+errs.slice(0,6).join(' | '):'no console errors');await b.close()})();
