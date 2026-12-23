# Builds snapshot.json (public copy for visitors without Claude) from a db_list dump of the artifact collection "live".
# Usage: python tools/build_snap.py <db_list_dump.txt> snapshot.json
import json,sys,time
src,dst=sys.argv[1],sys.argv[2]
docs={}
for line in open(src):
    i=line.find('{')
    if i<0: continue
    try:o=json.loads(line[i:])
    except Exception: continue
    if 'id' in o and o.get('data') is not None: docs[o['id']]=o['data']
keep=['estado','noticias','conflictos','politicas','calendario','macro','poly','mkt','mkt_1','mkt_2','mkt_3','sect','ecal','treas','lev','gex','dots','surp']
at=(docs.get('macro') or {}).get('at') or int(time.time()*1000)
out={'at':at,'docs':{k:docs[k] for k in keep if k in docs}}
json.dump(out,open(dst,'w'),separators=(',',':'))
print(len(json.dumps(out)),sorted(out['docs']))
