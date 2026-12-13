"""261213 AMD#2. Render the two case studies using an installed CJK font."""
import argparse
import csv
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt, font_manager

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument('--font', help='Path to a Chinese TrueType font')
args = parser.parse_args()
if args.font:
    font_manager.fontManager.addfont(args.font)
    family = font_manager.FontProperties(fname=args.font).get_name()
else:
    family = ['Microsoft YaHei', 'PingFang SC', 'Noto Sans CJK SC']


def read(name):
    with (root / name).open(encoding='utf-8-sig', newline='') as source:
        return list(csv.DictReader(source))


ink, green, gold = '#193957', '#08796e', '#bc5b24'
plt.rcParams.update({'font.family': family, 'text.color': ink, 'xtick.color': ink,
                     'ytick.color': ink, 'font.size': 11})
fig, (market, skill) = plt.subplots(1, 2, figsize=(11.6, 4.2), facecolor='#f6f8fa')
fig.subplots_adjust(left=.065, right=.975, top=.70, bottom=.20, wspace=.26)
for ax in (market, skill):
    ax.set_facecolor('#f6f8fa')
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.tick_params(length=0, pad=7)
    ax.grid(axis='y', color='#dae2e7')
    ax.set_axisbelow(True)
for ax, title, sub in [
    (market, '钌金矿低价成交占比', '紫水栈桥  ·  2024 年 10 月 19–25 日  ·  按件数统计'),
    (skill, 'Revisit 对采集效率的影响', '触发率为模拟输入  ·  各策略相对零触发的增幅  ·  12 组均值')
]:
    x = ax.get_position().x0
    fig.text(x, .91, title, fontsize=17)
    fig.text(x, .83, sub, fontsize=11)

prices = {r['日期']: r for r in read('市场预测/成交量核查.csv') if r['材料'] == '钌金矿'}
days = list(range(19, 26))
week = [prices[f'2024-10-{day:02}'] for day in days]
shares = [100 * int(r['钌金矿低于350件数']) / int(r['件数']) for r in week]
market.bar(days, shares, color=[ink] * 6 + [gold], width=.62, label='单价低于 350 Gil 的件数占当日总件数的比例')
market.set_xticks(days, [f'{day}日' for day in days])
market.set_ylim(0, 92)
market.set_yticks([0,20,40,60,80], ['0%','20%','40%','60%','80%'])
for i in (2, 6):
    market.text(days[i], shares[i]+4, f"{int(week[i]['钌金矿低于350件数']):,} 件", ha='center', color=ink)
rates = read('猫小胖7.0/紫水路线/触发率反推.csv')
points = [r for r in rates if float(r['触发率']) in (0, .025, .05, .075, .10)]
for key, label, color in [('单击增幅', '单击增产', green), ('普采增幅', '普通采集', ink)]:
    y = [100 * float(r[key]) for r in points]
    skill.plot([100 * float(r['触发率']) for r in points], y, color=color, lw=2.5, marker='o', label=label)
    skill.annotate(f'+{y[2]:.1f}%', (5, y[2]), xytext=(-10, 10), textcoords='offset points',
                   ha='right', color=color)
skill.set_xticks([0, 2.5, 5, 7.5, 10], ['0%', '2.5%', '5%', '7.5%', '10%'])
skill.set_yticks([0, 10, 20, 30, 40], [f'{i}%' for i in [0, 10, 20, 30, 40]])
for ax in (market, skill):
    ax.legend(loc='upper center', bbox_to_anchor=(.5, -.17), ncol=3, frameon=False, fontsize=10)
fig.savefig(root / 'assets/overview.png', dpi=175)
