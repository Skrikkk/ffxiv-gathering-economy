"""261209 AMD#1. Four equal post-launch weeks; compare fixed materials."""
import csv
from datetime import date
from collections import defaultdict
from statistics import median
from pathlib import Path
import matplotlib.pyplot as plt
root=Path(__file__).resolve().parent
days=defaultdict(dict)
with (root/'大区日价与收益.csv').open(encoding='utf-8-sig') as f:
    for r in csv.DictReader(f):
        d=(date.fromisoformat(r['日期'])-date(2024,9,27)).days+1
        days[r['材料']][d]=tuple(int(r[k]) for k in ('件数','成交额','笔数'))
def pool(rows):
    q,g,n=map(sum,zip(*rows))
    return (g/q if q else None,q,n)
weeks={}
for name,history in days.items():
    weeks[name]=[pool(history[d] for d in range(s,s+7)) for s in (2,9,16,23)]
with (root/'价量趋势分周.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f);w.writerow(['材料','起始日序','周加权价','日均成交件数','日均成交笔数','相对首周价格指数'])
    for name,periods in weeks.items():
        for j,(p,q,n) in enumerate(periods):
            w.writerow([name,2+7*j,p,q/7,n/7,100*p/periods[0][0]])
for j in range(4):
    print(j+1,median(100*v[j][0]/v[0][0] for v in weeks.values()),sum(v[j][1] for v in weeks.values())/7,sum(v[j][2] for v in weeks.values())/7)
    if j: print('price up, volume up, price down+volume up',sum(v[j][0]>v[j-1][0] for v in weeks.values()),sum(v[j][1]>v[j-1][1] for v in weeks.values()),sum(v[j][0]<v[j-1][0] and v[j][1]>v[j-1][1] for v in weeks.values()))
print('monotonic price decline',sum(all(v[k][0]>v[k+1][0] for k in range(3)) for v in weeks.values()))
print('first-last price decline, volume rises',sum(v[3][0]<v[0][0] for v in weeks.values()),sum(v[3][1]>v[0][1] for v in weeks.values()))
print('rebound',[(n,round(v[3][0]/v[2][0],2)) for n,v in weeks.items() if v[3][0]>v[2][0]])
plt.rcParams['font.family']='Microsoft YaHei'
fig,ax=plt.subplots(2,1,figsize=(9,6),sharex=True,layout='constrained')
for v in weeks.values(): ax[0].plot(range(1,5),[p/v[0][0]*100 for p,q,n in v],color='#9bbac1',alpha=.5)
ax[0].plot(range(1,5),[median(100*v[j][0]/v[0][0] for v in weeks.values()) for j in range(4)],color='#005865',marker='o',lw=3,label='22种材料的中位数');ax[0].legend()
ax[0].set_ylabel('价格指数（首周=100）')
ax[1].bar(range(1,5),[sum(v[j][1] for v in weeks.values())/70000 for j in range(4)],color='#a66a36')
ax[1].set_ylabel('日均成交（万件）');ax[1].set_xticks(range(1,5),['第2–8天','第9–15天','第16–22天','第23–29天'])
fig.suptitle('猫小胖 7.0 常驻新材料 · 价格与成交量');fig.savefig(root/'首月价量趋势.png',dpi=150)
