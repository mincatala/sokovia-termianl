# Builds snapshot.json (public copy for visitors without Claude) from a db_list dump of the artifact collection "live".
# Usage: python tools/build_snap.py <db_list_dump.txt> snapshot.json [--max-age-h N] [--prev old_snapshot.json]
#   --max-age-h N  refuse (exit 2) when live/macro is older than N hours: the engine is not running, nothing new to publish.
#   --prev FILE    refuse (exit 3) when the dump is not newer than FILE (the snapshot already published).
#   --warn-missing name the expected docs that are missing or stale (same list and ages as Today's health line):
#                  one line on stderr and a "warn" field in the JSON line. Exit codes do not change.
# On success it prints one JSON line: {"ok":true,"at":...,"age_h":...,"bytes":...,"docs":[...]}.
import json,sys,time
from datetime import datetime
args=sys.argv[1:]
warn_missing='--warn-missing' in args
if warn_missing: args.remove('--warn-missing')
# expected docs and their usual refresh, in hours (index.html DOCX)
<<<<<<< HEAD
EXPECT={'macro':36,'mkt':36,'surp':168,'gex':36,'nowc':168,'fchist':168,'chain':48,'cmdty':48,'oil':36,'opt':84,'xhist':72,'treas':72,'ecal':72,'estado':36,'noticias':36}
=======
EXPECT={'macro':36,'mkt':36,'surp':168,'gex':36,'nowc':168,'fchist':168,'chain':48,'cmdty':48,'g10':60,'oil':36,'swu':84,'xhist':72,'treas':72,'ecal':72,'estado':36,'noticias':36}
>>>>>>> origin/main
def ts(v):
    if isinstance(v,(int,float)): return v
    try: return datetime.fromisoformat(str(v).replace('Z','+00:00')).timestamp()*1000
    except Exception: return 0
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
<<<<<<< HEAD
keep=['estado','noticias','conflictos','politicas','calendario','macro','poly','mkt','mkt_1','mkt_2','mkt_3','xhist','sect','ecal','treas','lev','gex','dots','surp','nowc','chain','cmdty','fchist','oil','opt']
=======
keep=['estado','noticias','conflictos','politicas','calendario','macro','poly','mkt','mkt_1','mkt_2','mkt_3','xhist','sect','ecal','treas','lev','gex','dots','surp','nowc','chain','cmdty','g10','fchist','oil','swu']
>>>>>>> origin/main
warn=None
if warn_missing:
    now=time.time()*1000
    miss=[k for k in EXPECT if k not in docs]
    stale={k:round((now-ts(docs[k].get('at') if isinstance(docs[k],dict) else 0))/3.6e6,1) for k in EXPECT if k in docs}
    stale={k:h for k,h in stale.items() if h>EXPECT[k]}
    warn={'missing':miss,'stale_h':stale}
    print('warn: missing '+(', '.join(miss) or 'none')+' · stale '+(', '.join(f'{k} {h} h' for k,h in stale.items()) or 'none'),file=sys.stderr)
def done(o,code=0):
    if warn is not None: o['warn']=warn
    print(json.dumps(o));sys.exit(code)
if 'macro' not in docs:
    done({'ok':False,'why':'no live/macro in the dump','found':sorted(docs)},1)
at=docs['macro'].get('at') or int(time.time()*1000)
age_h=round((time.time()*1000-at)/3.6e6,1)
if max_age is not None and age_h>float(max_age):
    done({'ok':False,'why':'live/macro is stale (engine not running?)','at':at,'age_h':age_h},2)
if prev:
    try:pat=json.load(open(prev,encoding='utf-8')).get('at') or 0
    except Exception:pat=0
    if at<=pat:
        done({'ok':False,'why':'not newer than the published snapshot','at':at,'prev_at':pat},3)
out={'at':at,'docs':{k:docs[k] for k in keep if k in docs}}
s=json.dumps(out,separators=(',',':'))
open(dst,'w',encoding='utf-8').write(s)
done({'ok':True,'at':at,'age_h':age_h,'bytes':len(s),'docs':sorted(out['docs'])})
