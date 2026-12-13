"""261213 AMD#1. Revisit exposure per session of eligible original nodes."""
import csv
from pathlib import Path

folder = Path(__file__).resolve().parent
source = folder.parent / '猫小胖7.0/紫水路线/触发率反推.csv'


def metrics(p, n):
    none = (1-p)**n
    once = n*p*(1-p)**(n-1)
    # Probabilities of no adjacent successes ending in a miss or a hit.
    miss, hit = 1., 0.
    for _ in range(n):
        miss, hit = (miss+hit)*(1-p), miss*p
    return none, once, max(0., 1-none-once), max(0., 1-miss-hit)


def main():
    with source.open(encoding='utf-8-sig') as f:
        sweep = {float(r['触发率']): int(r['达标种子数']) for r in csv.DictReader(f)}
    accepted = []
    with (folder/'惊喜频率.csv').open('w', encoding='utf-8-sig', newline='') as f:
        out = csv.writer(f)
        out.writerow('来源 每点概率 点数 零次 恰好一次 至少两次 出现相邻触发 20点频率达标 频率与产率均达标'.split())
        for p in sorted([*sweep, 654/13000]):
            for n in (10,20,40,60):
                none, once, repeat, adjacent = metrics(p,n)
                ok = .40 <= 1-none <= .50 and repeat <= .12 and adjacent <= .02
                both = ok and sweep.get(p)==12
                if n==20 and both:
                    accepted.append(p)
                out.writerow(['模拟档位' if p in sweep else '玩家样本代入', p,n,none,once,
                              repeat,adjacent,ok if n==20 else '',both if n==20 and p in sweep else ''])
    print('双达标档位', accepted)


if __name__ == '__main__':
    main()
