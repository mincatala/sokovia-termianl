# Builds snapshot.json (public copy for visitors without Claude) from a db_list dump of the artifact collection "live".
# Usage: python tools/build_snap.py <db_list_dump.txt> snapshot.json [--max-age-h N] [--prev old_snapshot.json]
#   --max-age-h N  refuse (exit 2) when live/macro is older than N hours: the engine is not running, nothing new to publish.
#   --prev FILE    refuse (exit 3) when the dump is not newer than FILE (the snapshot already published).
# On success it prints one JSON line: {"ok":true,"at":...,"age_h":...,"bytes":...,"docs":[...]}.
import json,sys,time
args=sys.argv[1:]
def opt(name):
    if name in args:
        i=args.index(name);v=args[i+1];del args[i:i+2];return v
max_age=opt('--max-age-h');prev=opt('--prev')
src,dst=args[0],args[1]
docs={}
for line in open(src,encoding='utf-8'):
    i=line.find('{')
    if i<0: continue
    try:o=json.loads(line[i:])
    except Exception: continue
    if 'id' in o and o.get('data') is not None: docs[o['id']]=o['data']
keep=['estado','noticias','conflictos','politicas','calendario','macro','poly','mkt','mkt_1','mkt_2','mkt_3','xhist','sect','ecal','treas','lev','gex','dots','surp','nowc','chain','cmdty']
if 'macro' not in docs:
    print(json.dumps({'ok':False,'why':'no live/macro in the dump','found':sorted(docs)}));sys.exit(1)
at=docs['macro'].get('at') or int(time.time()*1000)
age_h=round((time.time()*1000-at)/3.6e6,1)
if max_age is not None and age_h>float(max_age):
    print(json.dumps({'ok':False,'why':'live/macro is stale (engine not running?)','at':at,'age_h':age_h}));sys.exit(2)
if prev:
    try:pat=json.load(open(prev,encoding='utf-8')).get('at') or 0
    except Exception:pat=0
    if at<=pat:
        print(json.dumps({'ok':False,'why':'not newer than the published snapshot','at':at,'prev_at':pat}));sys.exit(3)
out={'at':at,'docs':{k:docs[k] for k in keep if k in docs}}
s=json.dumps(out,separators=(',',':'))
open(dst,'w',encoding='utf-8').write(s)
print(json.dumps({'ok':True,'at':at,'age_h':age_h,'bytes':len(s),'docs':sorted(out['docs'])}))
