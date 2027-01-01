# Run after editing collector.mjs: writes its SHA-256 into index.html (COLLECTOR_SHA) so the app downloads the new engine.
import hashlib,re,os
d=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
h=hashlib.sha256(open(os.path.join(d,'collector.mjs'),'rb').read()).hexdigest()
p=os.path.join(d,'index.html');s=open(p,encoding='utf-8').read()
s=re.sub(r"const COLLECTOR_SHA='[^']*'",f"const COLLECTOR_SHA='{h}'",s);open(p,'w',encoding='utf-8').write(s);print(h)
# v51: the oil-quant-satellite files the page installs next to the engine (OIL_SHA, checked before writing).
import json
OIL=['oq_common.py','01_market_data.py','02_ais_collector.py','03_satellite_sar.py','04_train_model.py','05_hyperliquid_bot.py','06_oil_books.py','run_paper.py','requirements.txt']
od=os.path.join(d,'oil-quant-satellite')
m={f:hashlib.sha256(open(os.path.join(od,f),'rb').read()).hexdigest() for f in OIL}
s=open(p,encoding='utf-8').read()
s=re.sub(r"const OIL_SHA=\{[^}]*\};","const OIL_SHA="+json.dumps(m,separators=(',',':'))+";",s);open(p,'w',encoding='utf-8').write(s);print('oil files',len(m))
