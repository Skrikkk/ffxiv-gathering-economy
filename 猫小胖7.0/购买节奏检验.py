"""261209 AMD#1. Same-world, item and quality; six-hour purchase activity."""
import csv,gzip
from collections import defaultdict
from pathlib import Path
from statistics import median
ROOT=Path(__file__).resolve().parent
bins=defaultdict(lambda:defaultdict(list))
with gzip.open(ROOT/'成交明细.csv.gz','rt',encoding='utf-8-sig',newline='') as f:
    from datetime import datetime
    for r in csv.DictReader(f):
        dt=datetime.fromisoformat(r['成交时间'])
        slot=dt.date().toordinal()*4+dt.hour//6
        bins[r['世界'],r['名称'],r['HQ']][slot].append(int(r['单价']))
out=[]
for (world,item,hq),series in sorted(bins.items()):
    for slot,cur in sorted(series.items()):
        prev=series.get(slot-4,[])
        after=series.get(slot+1,[])
        if min(len(prev),len(cur),len(after))<3:continue
        ratio=len(cur)/len(prev)
        bucket='加快' if ratio>=1.5 else '放慢' if ratio<=2/3 else '居中'
        change=median(after)/median(cur)-1
        out.append((world,item,hq,datetime.fromordinal(slot//4).date(),6*(slot%4),len(prev),len(cur),len(after),bucket,median(cur),median(after),change))
with (ROOT/'购买节奏检验.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f);w.writerow('世界 材料 HQ 日期 起始时 昨日同期笔数 本窗笔数 后窗笔数 分组 本窗中位价 后窗中位价 后窗涨跌幅'.split());w.writerows(out)
for key in ('加快','居中','放慢'):
    v=[r[-1] for r in out if r[8]==key]
    print(key,len(v),sum(x>0 for x in v)/len(v),sum(x==0 for x in v)/len(v),median(v))
