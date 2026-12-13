# -*- coding: utf-8 -*-
"""261213 AMD#4. Five distinct gathering point IDs per circuit. Python 3.8+."""
import csv,itertools,json,math,random,statistics,argparse
from pathlib import Path
from datetime import date,timedelta
root=Path(__file__).resolve().parent
def read(path):
    with path.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def save(name,cols,rows):
    with (root/(name+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(cols.split());w.writerows(rows)
ap=argparse.ArgumentParser()
for name,value in [('speed',20),('detour',1.15),('interaction',3.5),('hit',3),('cast',1.5),('prob',.05),('bounty',3)]:
    ap.add_argument('--'+name,type=float,default=value)
ap.add_argument('--skill-only', action='store_true', help='Skip market data export')
ap.add_argument('--balance', action='store_true', help='Sweep Revisit rates for ruthenium ore')
a=ap.parse_args()
assert a.speed>0 and a.detour>=1 and min(a.interaction,a.hit,a.cast)>0 and 0<=a.prob<=1
points=json.loads((root/'原始点位.json').read_text(encoding='utf8'))
catalog=read(root.parent/'材料目录.csv')
node_rows=read(root.parent.parent/'来源/en_GatheringPoint.csv')
def xyz(d):return tuple(d[k] for k in ('X','Y','Z'))
def route(base):
    ids=[r['#'] for r in node_rows if r['GatheringPointBase']==base and r['#'] in points]
    positions={i:[xyz(v) for v in points[i]] for i in ids}
    med={i:min(v,key=lambda x:sum(math.dist(x,y) for y in v)) for i,v in positions.items()}
    dist={(i,j):math.dist(med[i],med[j]) for i in ids for j in ids}
    paths=((group[0],)+tail for group in itertools.combinations(sorted(ids),5) for tail in itertools.permutations(group[1:]))
    path=min(paths,key=lambda path:sum(dist[i,path[(k+1)%5]] for k,i in enumerate(path)))
    return [(i,med[i],dist[i,path[(k+1)%5]]) for k,i in enumerate(path)]
def cycle(legs,p,policy,restore=True,detail=False,seed=710,target=None):
    # Equal seeded events per original node across all policies; time-average after warmup.
    rng=random.Random(seed); gp=900; elapsed=items=0; carry=0
    for k in range(6000):
        if target is None and k == 1000:
            elapsed = items = 0
        travel=legs[k%5]
        outside=travel+a.interaction
        carry+=outside
        gp=min(900,gp+8*int(carry//3));carry%=3
        elapsed+=outside
        revisit=rng.random()<p
        for segment in range(1+int(revisit)):
            if segment and restore:gp=900
            mult=1
            if policy in ('整点','组合') and gp>=500:
                gp-=500;mult+=2;elapsed+=a.cast
            for hit in range(4):
                gain=mult
                if policy in ('单击','组合') and gp>=100:
                    gp-=100;gain+=a.bounty;elapsed+=a.cast
                items+=gain;elapsed+=a.hit;gp=min(900,gp+6)
                if target is not None and items >= target:
                    return elapsed
    return (items*3600/elapsed,elapsed/1000,items/1000) if detail else items*3600/elapsed
paths=[]; model=[]; rates={}
for mat in catalog:
    name=mat['名称']; base=mat['节点组']
    path=route(base)
    legs=[d*a.detour/a.speed for _,_,d in path]
    for k,(i,(x,y,z),d) in enumerate(path):
        paths.append([name,k+1,i,x,y,z,d,legs[k]])
    results={}
    for policy in ('普采','单击','整点','组合'):
        for label,p in [('旧技能',0),('仅恢复次数',a.prob),('新增Revisit',a.prob)]:
            h=cycle(legs,p,policy,label!="仅恢复次数")
            model.append([name,label,policy,h]);results[label,policy]=h
    old=max(v for (l,_),v in results.items() if l=='旧技能')
    new=max(v for (l,_),v in results.items() if l=='新增Revisit')
    rates[name]=(old,new)
save('五点闭环','材料 顺序 节点ID 世界X 高度Y 世界Z 到下一点直距 飞行秒',paths)
save('技能策略','材料 技能集 用法 件每小时',model)
save('路线效率','材料 旧版件每小时 新版件每小时 增幅',([n,x,y,y/x-1] for n,(x,y) in rates.items()))
if not a.skill_only:
    market=[r for r in read(root.parent/'分服逐日.csv') if r['世界']=='紫水栈桥']
    save('紫水日行情','材料 日期 笔数 件数 成交额 加权单价',([r[k] for k in ('名称','日期','笔数','件数','总额','加权价')] for r in market))
print('钌金矿',rates['钌金矿'],[r for r in paths if r[0]=='钌金矿'])


ore_legs = [row[-1] for row in paths if row[0] == '钌金矿']
curve = []
for probability in sorted({0, .025, .05, .075, .10, a.prob}):
    for policy in ('普采', '单击', '整点', '组合'):
        rate, seconds, count = cycle(ore_legs, probability, policy, detail=True)
        curve.append([probability, policy, rate, seconds, count])
save('钌金矿触发曲线', '触发率 策略 件每小时 平均圈秒 平均圈件数', curve)

# 同一批随机数用于各档触发率和两种策略，按独立种子复核波动。
def balance_sweep(legs):
    baseline = cycle(legs, 0, '普采')
    skilled = cycle(legs, 0, '单击')
    results = []
    for step in range(101):
        probability = step / 1000
        trials = []
        for seed in range(711, 723):
            basic = cycle(legs, probability, '普采', seed=seed)
            active = cycle(legs, probability, '单击', seed=seed)
            trials.append((basic, active))
        ordinary = statistics.mean(pair[0] for pair in trials)
        boosted = statistics.mean(pair[1] for pair in trials)
        gains = [pair[1] / skilled - 1 for pair in trials]
        basic_gain = ordinary / baseline - 1
        active_gain = boosted / skilled - 1
        gap = boosted / ordinary - 1
        passed = basic_gain <= .05 and .10 <= active_gain <= .15 and gap <= .55
        hits = sum(b / baseline <= 1.05 and 1.10 <= x / skilled <= 1.15
                   and x / b <= 1.55 for b, x in trials)
        results.append([probability, ordinary, boosted, basic_gain, active_gain, gap,
                        min(gains), max(gains), hits, passed])
    save('触发率反推', '触发率 普采均产 单击均产 普采增幅 单击增幅 策略优势 单击最低增幅 单击最高增幅 达标种子数 均值达标', results)
    print('均值达标档位', [r[0] for r in results if r[-1]])
    print('全部种子达标', [r[0] for r in results if r[-2] == 12])


if a.balance:
    balance_sweep(ore_legs)


# Start each short session at full GP and count time until the target hit.
if a.balance:
    sessions = []
    for probability in [0, .028, .05]:
        for policy in ['普采', '单击']:
            seconds = sorted(cycle(ore_legs, probability, policy, seed=seed, target=100)
                             for seed in range(1000, 2000))
            sessions.append([probability, policy, statistics.mean(seconds),
                             statistics.median(seconds), seconds[899],
                             sum(t <= 540 for t in seconds) / len(seconds)])
    save('百件耗时', '触发率 策略 平均秒 中位秒 P90秒 九分钟内完成比例', sessions)
