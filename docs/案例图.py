"""Render the two figures for the interview case using the published CSVs."""
import csv
from pathlib import Path
import matplotlib.pyplot as plt

base = Path(__file__).resolve().parents[1]
folder = base / "猫小胖7.0" / "紫水路线"
def read(name):
    with (folder / name).open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))

plt.rcParams.update({"font.family": ["Microsoft YaHei", "DejaVu Sans"], "axes.spines.top": False, "axes.spines.right": False})
fig, (route, gain) = plt.subplots(1, 2, figsize=(11, 4.5), layout="constrained")
rows = [r for r in read("五点闭环.csv") if r["材料"] == "钌金矿"]
points = [(21.5 + float(r["世界X"]) * 41/2048, 21.5 + float(r["世界Z"]) * 41/2048) for r in rows]
for idx, (x, y) in enumerate(points):
    nx, ny = points[(idx + 1) % 5]
    route.annotate("", (nx, ny), (x, y), arrowprops=dict(arrowstyle="->", color="#10756e"))
    route.scatter(x, y, color="#10756e")
    offset = [(-9,-14),(6,10),(8,-10),(-9,10),(-10,-13)][idx]
    route.annotate("ABCDE"[idx], (x,y), xytext=offset,textcoords="offset points", weight="bold")
route.invert_yaxis()
route.margins(.16)
route.set(title="夏劳尼荒野 · 钌金矿五点路线", xlabel="游戏地图 X", ylabel="游戏地图 Y")
for policy,color in [("普采","#7c878d"),("单击","#10756e"),("整点","#a16b24"),("组合","#6476b2")]:
    rows = [r for r in read("钌金矿触发曲线.csv") if r["策略"] == policy]
    gain.plot([100*float(r["触发率"]) for r in rows],[float(r["件每小时"]) for r in rows],marker="o",label=policy,color=color)
gain.set(title="同一路线 · 不同用法的产量", xlabel="假设 Revisit 触发率（%）", ylabel="模拟产量（件/小时）")
gain.legend(frameon=False)
gain.grid(axis="y",alpha=.2)
fig.savefig(base / "docs" / "路线与收益.png", dpi=150)
