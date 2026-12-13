"""261213 AMD#2. Rebuild the Purple Water rolling backtest from daily sales and simulated rates."""
import csv
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "猫小胖7.0" / "紫水路线"

def read(name):
    with (ROOT / name).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

rates = {r["材料"]: float(r["新版件每小时"]) for r in read("路线效率.csv")}
folder = ROOT.parents[1] / '市场预测'
with (folder / '成交量核查.csv').open(encoding='utf-8-sig') as source:
    history = {(r['材料'], date.fromisoformat(r['日期'])): r for r in csv.DictReader(source)}
with (folder / '逐日价格预测.csv').open(encoding='utf-8-sig') as source:
    forecast = {(r['材料'], date.fromisoformat(r['目标日'])): float(r['三日中位价'])
                for r in csv.DictReader(source)}
dates = sorted({d for _, d in history})
output = []
for day in dates[5:]:
    candidates = []
    for name, rate in rates.items():
        prior = [history.get((name, day - timedelta(days=n))) for n in range(1, 6)]
        if not all(prior) or any(int(r['件数']) < 1000 or int(r['笔数']) < 20 for r in prior):
            continue
        prices = [int(r['件数加权中位价']) for r in prior]
        if max(prices) * 10 > min(prices) * 13:
            continue
        actual = history.get((name, day))
        if not actual:
            candidates = []
            break
        candidates.append((name, forecast[name,day] * rate, int(actual['件数加权中位价']) * rate))
    if not candidates:
        continue
    candidates.sort(key=lambda r: (-r[1], r[0]))
    winner = max(candidates, key=lambda r: r[2])
    output.append((day, candidates[0][0], winner[0], winner in candidates[:3]))
with (Path(__file__).parent / "逐日验证.csv").open("w", encoding="utf-8-sig", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(["日期", "预测第一", "当日最佳候选", "前三命中"])
    writer.writerows(output)
print(f"{len(output)} days; top 1: {sum(a == b for _, a, b, _ in output)}; top 3: {sum(hit for *_, hit in output)}")
