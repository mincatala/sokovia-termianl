const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage();
await p.goto('file:///tmp/pp/paper_ps.html',{waitUntil:'networkidle'});
await p.pdf({path:'/tmp/pp/paper_ps.pdf',format:'A4',preferCSSPageSize:true,displayHeaderFooter:true,headerTemplate:'<span></span>',
footerTemplate:'<div style="width:100%;text-align:center;font-family:Liberation Serif,serif;font-size:8.5pt;color:#333"><span class="pageNumber"></span> / <span class="totalPages"></span></div>',printBackground:true});
await b.close();})();
