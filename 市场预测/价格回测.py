"""261213 AMD#3. Purple Water market screen, using only preceding calendar days."""
import csv
import gzip
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path

folder = Path(__file__).resolve().parent
source = folder.parent / '猫小胖7.0'
start = date(2024, 9, 27)
first = start + timedelta(days=1)
end = date(2024, 10, 26)
trades = defaultdict(Counter)
counts = Counter()
audit = Counter()


def write(name, header, rows):
    with (folder / name).open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(header.split())
        for row in rows:
            writer.writerow([f'D{(v-start).days+1:02}' if isinstance(v,date) else v for v in row])


def midpoint(book):
    total = sum(book.values())
    running = 0
    for price in sorted(book):
        running += book[price]
        if running * 2 >= total:
            return price
    raise ValueError('无可用成交')


with gzip.open(source / '成交明细.csv.gz', 'rt', encoding='utf-8-sig') as f:
    for trade in csv.DictReader(f):
        audit['全区'] += 1
        if trade['世界'] != '紫水栈桥':
            continue
        audit['紫水'] += 1
        day = datetime.fromisoformat(trade['成交时间']).date()
        price, units = int(trade['单价']), int(trade['件数'])
        if not start <= day <= end or min(price, units) <= 0 or price * units != int(trade['金额']):
            audit['无效'] += 1
            continue
        if day < first:
            audit['首日'] += 1
            continue
        if int(trade['HQ']):
            audit['HQ'] += 1
            continue
        key = (trade['名称'], day)
        trades[key][price] += units
        counts[key] += 1

daily = []
values = {}
for key, book in sorted(trades.items()):
    price = midpoint(book)
    qty = sum(book.values())
    avg = sum(p * n for p, n in book.items()) / qty
    low = sum(n for p, n in book.items() if 10 * p < 7 * price)
    values[key] = price
    daily.append([*key, counts[key], qty, price, avg, low, low / qty, min(book), sum(n for p,n in book.items() if p < 350) if key[0] == "钌金矿" else ""])
write('成交量核查.csv', '材料 开服日 笔数 件数 件数加权中位价 加权均价 低于中位价七成件数 低价件数占比 最低价 钌金矿低于350件数', daily)
print(audit, sum(counts.values()), sum(r[3] for r in daily))

# Descriptive series only. Keep the original chart's unit-weighted means.
trend = []
for i in range(4, 11):
    day = start + timedelta(days=i)
    books = [trades['钌金矿', day - timedelta(days=j)] for j in range(4)]
    def average(group):
        return sum(p*n for b in group for p,n in b.items()) / sum(sum(b.values()) for b in group)
    trend.append([day, average(books[:1]), average(books[1:2]), average(books[1:])])
write('钌金矿趋势.csv', '开服日 当日成交均价 昨日价基准 前三天量加权预测', trend)
with (source / '紫水路线/路线效率.csv').open(encoding='utf-8-sig') as f:
    items = [r['材料'] for r in csv.DictReader(f)]


def forecast(limit, min_volume, min_trades, window=5):
    predictions, screen = [], []
    for i in range(window, (end - first).days + 1):
        day = first + timedelta(days=i)
        for item in items:
            keys = [(item, day - timedelta(days=j)) for j in range(1, window + 1)]
            smallest = min(counts[k] for k in keys)
            qty = min(sum(trades.get(k, {}).values()) for k in keys)
            if smallest < min_trades or qty < min_volume:
                screen.append([day, item, smallest, qty, '', '成交不足'])
                continue
            prior = [values[k] for k in keys]
            spread = max(prior) / min(prior) - 1
            if spread > limit + 1e-10:
                screen.append([day, item, smallest, qty, spread, '波动过大'])
                continue
            screen.append([day, item, smallest, qty, spread, '入选'])
            pool = Counter()
            for k in keys[:3]:
                pool.update(trades[k])
            predictions.append([day, item, midpoint(pool), prior[0], values.get((item, day)), sum(trades.get((item, day), {}).values())])
    return predictions, screen


def error(rows, index):
    valid = [r for r in rows if r[4]]
    return sum(abs(r[index] - r[4]) for r in valid) / sum(r[4] for r in valid) if valid else None


sensitivity = []
for limit, qty, lots in [(.2,1000,20), (.3,1000,20), (.4,1000,20), (.3,2000,40), (.3,5000,50)]:
    results, reasons = forecast(limit, qty, lots)
    sensitivity.append([limit, qty, lots, len(results), len(set(r[0] for r in results)), error(results,3), error(results,2)])
    print(sensitivity[-1])
results, reasons = forecast(.3, 1000, 20)
print(Counter(r[-1] for r in reasons),Counter(r[0] for r in results),len(set(r[1] for r in results)))
write('门槛敏感性.csv','五日振幅上限 日件数下限 日笔数下限 入选材料日 有候选日 昨日WAPE 三日WAPE',sensitivity)
write('入选记录.csv','目标日 材料 最少日笔数 最少日件数 五日振幅 结果',reasons)
write('逐日价格预测.csv','目标日 材料 三日中位价 昨日中位价 当日中位价 当日件数',results)
