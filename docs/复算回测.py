"""Rebuild the Purple Water rolling backtest from daily sales and simulated rates."""
import csv
from datetime import date, timedelta
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[1] / "猫小胖7.0" / "紫水路线"

def read(name):
    with (ROOT / name).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

rates = {r["材料"]: float(r["新版件每小时"]) for r in read("路线效率.csv")}
history = {(r["材料"], date.fromisoformat(r["日期"])): r for r in read("紫水日行情.csv")}
dates = sorted({day for _, day in history})
output = []
for day in dates[3:]:
    candidates = []
    for name, rate in rates.items():
        prior = [history[name, day - timedelta(days=n)] for n in (1, 2, 3)]
        units = [int(r["件数"]) for r in prior]
        if min(units) == 0 or median(units) < 100:
            continue
        price = sum(int(r["成交额"]) for r in prior) / sum(units)
        actual = history[name, day]["加权单价"]
        candidates.append((name, price * rate, float(actual) * rate if actual else 0))
    candidates.sort(key=lambda r: (-r[1], r[0]))
    winner = max(candidates, key=lambda r: r[2])
    output.append((day, candidates[0][0], winner[0], winner in candidates[:3]))
with (Path(__file__).parent / "逐日验证.csv").open("w", encoding="utf-8-sig", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(["日期", "预测第一", "当日最佳候选", "前三命中"])
    writer.writerows(output)
print(f"{len(output)} days; top 1: {sum(a == b for _, a, b, _ in output)}; top 3: {sum(hit for *_, hit in output)}")
