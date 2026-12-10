"""261210 AMD#1. Compare price forecasts on identical eligible item-days."""
import csv
from datetime import date, timedelta
from pathlib import Path
from statistics import median

folder = Path(__file__).resolve().parent
source = folder.parent / "猫小胖7.0" / "紫水路线" / "紫水日行情.csv"
with source.open(encoding="utf-8-sig", newline="") as f:
    rows = list(csv.DictReader(f))
history = {(r["材料"], date.fromisoformat(r["日期"])): r for r in rows}
records = []
for (name, day), today in sorted(history.items()):
    prior = [history.get((name, day - timedelta(days=i))) for i in (1, 2, 3)]
    if not all(prior):
        continue
    units = [int(r["件数"]) for r in prior]
    if min(units) == 0 or median(units) < 100 or not int(today["件数"]):
        continue
    forecast = sum(int(r["成交额"]) for r in prior) / sum(units)
    records.append((day, name, forecast, float(prior[0]["加权单价"]), float(today["加权单价"])))
with (folder / "逐日价格预测.csv").open("w", encoding="utf-8-sig", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(["目标日", "材料", "前三天量加权预测", "昨日价基准", "当日成交均价"])
    writer.writerows(records)
print("材料日", len(records), "目标日", len({r[0] for r in records}))
for i in (2, 3):
    print("WAPE", sum(abs(r[i] - r[4]) for r in records) / sum(r[4] for r in records))
