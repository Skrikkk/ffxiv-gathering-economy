"""261213 AMD#3. Compare rankings before looking up target-day prices."""
from collections import defaultdict
import csv
from pathlib import Path
from statistics import median, mean

folder = Path(__file__).resolve().parent
route = folder.parent / '猫小胖7.0' / '紫水路线'


def read(path):
    with path.open(encoding='utf-8-sig', newline='') as source:
        return list(csv.DictReader(source))


def write(name, header, rows):
    with (folder / name).open('w', encoding='utf-8-sig', newline='') as target:
        writer = csv.writer(target)
        writer.writerow(header.split())
        writer.writerows(rows)


def wape(group, column):
    actual = [float(r['当日中位价']) for r in group]
    errors = [abs(float(r[column]) - x) for r, x in zip(group, actual)]
    return sum(errors) / sum(actual)


prices = read(folder / '逐日价格预测.csv')
groups = []
for column in ['目标日', '材料']:
    grouped = defaultdict(list)
    for row in prices:
        if not row["当日中位价"]:
            continue
        grouped[row[column]].append(row)
    for key, group in sorted(grouped.items()):
        groups.append([column, key, len(group), wape(group, '昨日中位价'), wape(group, '三日中位价')])
write('分组误差.csv', '分组 对象 材料日 昨日WAPE 三日WAPE', groups)

rates = {r['材料']: float(r['新版件每小时']) for r in read(route / '路线效率.csv')}
by_day = defaultdict(dict)
for row in prices:
    by_day[row['目标日']][row['材料']] = row
results = []
selections = []
for day, quotes in sorted(by_day.items()):
    candidates = {}
    for name, row in quotes.items():
        candidates[name] = (float(row['昨日中位价']) * rates[name],
                            float(row['三日中位价']) * rates[name])
    rankings = [sorted(candidates, key=lambda n: (-candidates[n][i], n)) for i in (0, 1)]
    for name in rankings[0]:
        yesterday, pooled = candidates[name]
        selections.append([day, name, rates[name], yesterday, rankings[0].index(name)+1,
                           pooled, rankings[1].index(name)+1])
    actual = {n: quotes[n]['当日中位价'] for n in candidates}
    if not candidates or not all(actual.values()):
        print('缺少可比成交，跳过整日', day)
        continue
    income = {n: float(actual[n]) * rates[n] for n in candidates}
    best = max(income, key=income.get)
    row = [day, len(candidates), best, income[best]]
    for rank in rankings:
        row.extend([rank[0], income[rank[0]], best in rank[:3], income[best] - income[rank[0]]])
    results.append(row)
write('每日候选.csv', '开服日 材料 模拟时产 昨日预计毛收入 昨日排名 三日预计毛收入 三日排名', selections)
write('选材收益对照.csv', '开服日 候选数 事后最佳 最高毛收入 昨日首选 昨日首选毛收入 昨日前三命中 昨日少赚 三日首选 三日首选毛收入 三日前三命中 三日少赚', results)
if not results:
    raise ValueError('没有可核验的完整交易日')
print('可比天数', len(results), '候选', sum(r[1] for r in results))
for i in (4, 8):
    print('首选命中、前三命中、日均毛收入、中位毛收入、平均差额',
          sum(r[i] == r[2] for r in results), sum(r[i+2] for r in results),
          mean(r[i+1] for r in results), median(r[i+1] for r in results), mean(r[i+3] for r in results))
differences = [(r[5] - r[9], r[0]) for r in results]
print('昨日更高、三日更高、持平', sum(v > 0 for v, _ in differences),
      sum(v < 0 for v, _ in differences), sum(v == 0 for v, _ in differences))
reduced = []
if len(results) > 1:
    total = sum(value for value, _ in differences)
    reduced = [(day, value, (total - value) / (len(results) - 1)) for value, day in differences]
write('逐日剔除检验.csv', '剔除日 当日首选收益差 剩余日平均差', reduced)
