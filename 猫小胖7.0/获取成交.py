# -*- coding: utf-8 -*-
"""261209 AMD#1. Cat's Eye DC, 30 Shanghai calendar days starting at CN 7.0."""
import csv, gzip, hashlib, json, subprocess, time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT=Path(__file__).resolve().parent
SRC=ROOT/'来源'
CACHE=SRC/'成交响应'
CACHE.mkdir(exist_ok=True)
def load(file):
    return json.loads((SRC/file).read_text(encoding='utf-8-sig'))
def export(name,header,rows):
    with (ROOT/(name+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f);writer.writerow(header);writer.writerows(rows)
patch=load('item-patch.json')
version=next(k for k,v in load('patch-names.json').items() if v['version']=='7.0')
market=set(load('market-items.json'))
names=load('中文物品.json')
materials=defaultdict(list)
for node,info in load('7.0节点.json').items():
    if info['type'] not in (0,2) or any(info.get(x) for x in ('limited','legendary','ephemeral','spawns')):
        continue
    for item in info['items']:
        if item>19 and item in market and str(patch.get(str(item)))==version:
            materials[item].append((node,info['type'],info['level']))
export('材料目录',['物品ID','名称','采集方式','节点组','节点等级'],((i,names[str(i)]['zh'],['采矿','伐木'][typ//2],node,lvl) for i in sorted(materials) for node,typ,lvl in materials[i]))
def cached_meta(name):
    path=SRC/(name+'.json')
    if not path.exists():
        path.write_bytes(subprocess.check_output(['curl.exe','-fsSL','--retry','3','https://universalis.app/api/v2/'+name]))
    return load(name+'.json')
worlds=next(d['worlds'] for d in cached_meta('data-centers') if d['name']=='猫小胖')
world_names={r['id']:r['name'] for r in cached_meta('worlds')}
tz=timezone(timedelta(hours=8))
start=int(datetime(2024,9,27,tzinfo=tz).timestamp())
end=start+30*86400
ids=sorted(materials)
def request(job):
    world,subset,lo,hi=job
    key=f'{world}_'+','.join(map(str,subset))+f'_{lo}_{hi}'
    path=CACHE/(key+'.json.gz')
    url=f"https://universalis.app/api/v2/history/{world}/{','.join(map(str,subset))}?entriesUntil={hi}&entriesWithin={hi-lo+1}&entriesToReturn=9999"
    if not path.exists():
        for attempt in range(4):
            try:
                raw=subprocess.check_output(['curl.exe','-fsSL','--compressed','--max-time','70',url])
                obj=json.loads(raw)
                if not ('items' in obj or 'itemID' in obj): raise ValueError('missing market payload')
                path.write_bytes(gzip.compress(raw));break
            except (ValueError,subprocess.CalledProcessError):
                if attempt==3:raise
                time.sleep(2**attempt)
    else:
        raw=gzip.decompress(path.read_bytes());obj=json.loads(raw)
    entries=obj.get('items') or {str(obj.get('itemID')):obj}
    for i in subset:
        if str(i) not in entries: raise ValueError((key,i,'missing item'))
    if any(len(entries[str(i)]['entries'])>=9999 for i in subset):
        mid=(lo+hi)//2
        if mid==lo: raise ValueError('unresolved second-level limit')
        return request((world,subset,lo,mid))+request((world,subset,mid,hi))
    rows=[]
    for i in subset:
        for row in entries[str(i)]['entries']:
            t=row['timestamp']
            if lo<=t<hi:
                p,q=row['pricePerUnit'],row['quantity']
                assert p>0 and q>0
                rows.append((world,world_names[world],i,names[str(i)]['zh'],datetime.fromtimestamp(t,tz).isoformat(),p,q,p*q,int(row['hq'])))
    return [(rows,[key,url,len(rows),hashlib.sha256(raw).hexdigest()])]
jobs=[(w,ids[j:j+4],start,end) for w in worlds for j in range(0,len(ids),4)]
manifest=[]; daily=defaultdict(lambda:[0,0,0])
with gzip.open(ROOT/'成交明细.csv.gz','wt',encoding='utf-8-sig',newline='') as out, ThreadPoolExecutor(max_workers=4) as pool:
    writer=csv.writer(out);writer.writerow('世界ID 世界 物品ID 名称 成交时间 单价 件数 金额 HQ'.split())
    for batches in pool.map(request,jobs):
        for rows,meta in batches:
            manifest.append(meta);writer.writerows(rows)
            for w,_,i,_,ts,p,q,gil,_ in rows:
                a=daily[w,i,ts[:10]];a[0]+=1;a[1]+=q;a[2]+=gil
export('接口核验',['缓存键','URL','窗口笔数','SHA256'],manifest)
dates=[datetime.fromtimestamp(start+k*86400,tz).date().isoformat() for k in range(30)]
result=[]
for w in worlds:
    for i in ids:
        for date in dates:
            n,q,g=daily[w,i,date]
            result.append([world_names[w],i,names[str(i)]['zh'],date,n,q,g,g/q if q else ''])
export('分服逐日','世界 物品ID 名称 日期 笔数 件数 总额 加权价'.split(),result)
print('materials/worlds/trades',len(ids),len(worlds),sum(x[2] for x in manifest))
