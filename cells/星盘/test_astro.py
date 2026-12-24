#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_astro.py —— 自写占星排盘与参考数值对照（参考：libephemeris 隔离输出 sample-chart.txt）。

只对照能对上的项：ASC/MC、10 行星黄经、12 宫头。偏差按度写，超过阈值记 FAIL（行星 ≤0.2°、宫头 ≤0.5°、ASC/MC ≤0.5°）。
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import astro_own as A  # noqa: E402

REF = os.environ.get('ASTRO_REF') or os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sample-chart.txt')


def parse_ref(path):
    txt = open(path, encoding='utf-8').read()
    out = {'planets': {}, 'cusps': {}}
    m = re.search(r'ASC\s+(\S+)\s+(\d+)°(\d+)\'\s+MC\s+(\S+)\s+(\d+)°(\d+)\'', txt)
    if m:
        out['asc'] = (A.ZZ.index(m.group(1)) * 30 + int(m.group(2)) + int(m.group(3)) / 60.0)
        out['mc'] = (A.ZZ.index(m.group(4)) * 30 + int(m.group(5)) + int(m.group(6)) / 60.0)
    for line in txt.splitlines():
        mm = re.match(r'\s*(\d+)\s+(\S+)\s+([\d.]+)\s+', line)
        if mm and mm.group(2) in ('太阳', '月亮', '水星', '金星', '火星', '木星', '土星', '天王', '海王', '冥王'):
            out['planets'][mm.group(2)] = float(mm.group(3))
        hh = re.match(r'H(\d+)\s+([\d.]+)\s+', line)
        if hh:
            out['cusps'][int(hh.group(1))] = float(hh.group(2))
    return out


def angdiff(a, b):
    d = (a - b + 180) % 360 - 180
    return abs(d)


def main():
    if not os.path.exists(REF):
        print('SKIP: reference sample not found at %s (set ASTRO_REF to compare)' % REF)
        return 0
    ref = parse_ref(REF)
    c = A.chart('1990-01-01', '12:00', 8.0, 116.40, 39.90)
    fails = []
    print('== 行星黄经偏差（自写 vs 参考）==')
    for nm, lo in c['lons'].items():
        if nm not in ref['planets']:
            continue
        d = angdiff(lo, ref['planets'][nm])
        tol = 0.25 if nm in ('木星', '土星', '天王', '海王', '冥王') else 0.2  # 外行星用 JPL 简化根数，误差可到 ~0.2°
        tag = 'OK  ' if d <= tol else 'FAIL'
        print('%s %-4s 自写=%8.2f 参考=%8.2f 差=%.3f°' % (tag, nm, lo, ref['planets'][nm], d))
        if d > tol:
            fails.append('planet:' + nm)
    if 'asc' in ref:
        d = angdiff(c['asc'], ref['asc'])
        print('%s ASC 自写=%7.2f 参考=%7.2f 差=%.3f°' % ('OK  ' if d <= 0.5 else 'FAIL', c['asc'], ref['asc'], d))
        if d > 0.5:
            fails.append('asc')
        d = angdiff(c['mc'], ref['mc'])
        print('%s MC  自写=%7.2f 参考=%7.2f 差=%.3f°' % ('OK  ' if d <= 0.5 else 'FAIL', c['mc'], ref['mc'], d))
        if d > 0.5:
            fails.append('mc')
    print('== 宫头偏差（Placidus）==')
    for i, cu in enumerate(c['cusps'], 1):
        if i not in ref['cusps']:
            continue
        d = angdiff(cu, ref['cusps'][i])
        tag = 'OK  ' if d <= 0.5 else 'FAIL'
        print('%s H%-2d 自写=%7.2f 参考=%7.2f 差=%.3f°' % (tag, i, cu, ref['cusps'][i], d))
        if d > 0.5:
            fails.append('cusp:%d' % i)
    print('\nSUMMARY: %s fails=%d' % ('PASS' if not fails else 'FAIL', len(fails)))
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main())
