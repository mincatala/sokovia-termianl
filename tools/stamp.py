# Run after editing collector.mjs: writes its SHA-256 into index.html (COLLECTOR_SHA) so the app downloads the new engine.
import hashlib,re,os
d=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
h=hashlib.sha256(open(os.path.join(d,'collector.mjs'),'rb').read()).hexdigest()
p=os.path.join(d,'index.html');s=open(p,encoding='utf-8').read()
s=re.sub(r"const COLLECTOR_SHA='[^']*'",f"const COLLECTOR_SHA='{h}'",s);open(p,'w',encoding='utf-8').write(s);print(h)
