"""261213 AMD#1. Weight simulated hourly output by gathering time."""
import argparse
import csv
from math import isfinite
from pathlib import Path

folder = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument('--hours', type=float, default=100, help='Total gathering hours')
parser.add_argument('--shares', type=float, nargs='+', default=[0, .25, .5, .75, 1])
args = parser.parse_args()
if not isfinite(args.hours) or args.hours <= 0 or any(not 0 <= x <= 1 for x in args.shares):
    parser.error('工时须为正数，单击策略的工时占比须在 0 到 1 之间。')

source = folder.parent / '猫小胖7.0' / '紫水路线' / '触发率反推.csv'
with source.open(encoding='utf-8-sig', newline='') as stream:
    trials = list(csv.DictReader(stream))


def output(trial, share):
    hourly = (1 - share) * float(trial['普采均产']) + share * float(trial['单击均产'])
    return args.hours * hourly


baseline = next(r for r in trials if float(r['触发率']) == 0)
with (folder / '工时与产出.csv').open('w', encoding='utf-8-sig', newline='') as stream:
    writer = csv.writer(stream)
    writer.writerow(['触发率','采集总工时','单击工时占比','原产量','新产量','新增件数','增幅'])
    for trial in trials:
        for share in args.shares:
            old = output(baseline, share)
            new = output(trial, share)
            writer.writerow([trial['触发率'], args.hours, share, old, new, new - old, new / old - 1])
