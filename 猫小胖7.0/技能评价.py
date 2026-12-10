"""261209 AMD#1. Expected yield/time per repeatable cycle, compared at fixed conditions."""
import argparse
import csv
from pathlib import Path

def evaluate(row):
    y,t,dy,dt,fy,ft,gp,available,low,high,goal = [
        float(row[k]) for k in ('常规产量件','常规耗时秒','触发增量件','触发增量秒',
        '每轮固定增量件','每轮固定增量秒','所需GP','可用GP','触发率下界','触发率上界','目标增幅')]
    if not (y>0 and t>0 and 0<=low<=high<=1 and goal>=0 and min(gp,available)>=0):
        raise ValueError(row)
    if min(t+ft,t+ft+dt)<=0 or min(y+fy,y+fy+dy)<0:
        raise ValueError(row)
    if gp>available:
        return [row['场景'],row['技能或特性'],'GP不足']+['']*7
    rate=lambda p:3600*(y+fy+p*dy)/(t+ft+p*dt)
    base=3600*y/t
    target=base*(1+goal)/3600
    slope=dy-target*dt
    gap=target*(t+ft)-y-fy
    if rate(low)>=3600*target-1e-9:
        threshold=low
    elif slope>0 and gap/slope<=high+1e-12:
        threshold=gap/slope
    else:
        threshold=''
    bounds=sorted((rate(low)/base-1,rate(high)/base-1))
    decision=('全区间达标' if bounds[0]>=goal-1e-12 else
              '部分区间达标' if bounds[1]>=goal-1e-12 else '区间内未达标')
    return [row['场景'],row['技能或特性'],decision,base,rate(low),rate(high),*bounds,threshold,goal]

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--input',type=Path,default=Path(__file__).with_name('技能评价输入.csv'))
    parser.add_argument('--output',type=Path,default=Path(__file__).with_name('技能评价结果.csv'))
    args=parser.parse_args()
    with args.input.open(encoding='utf-8-sig',newline='') as src:
        results=[evaluate(r) for r in csv.DictReader(src)]
    with args.output.open('w',encoding='utf-8-sig',newline='') as dest:
        writer=csv.writer(dest)
        writer.writerow('场景 技能或特性 判断 基准件每小时 下界触发率件每小时 上界触发率件每小时 最低增幅 最高增幅 区间内首次达标触发率 目标增幅'.split())
        writer.writerows(results)
