#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_ziwei.py —— 自写紫微排盘对照（只验我们关心的项）。

对照 1：本机 memory 判法稿手工盘（1995-11-15 00:30 男，子时）：
  命宫丙戌·土五局·身宫戌·紫微在申（夫妻甲申 紫微+天府）·生年四化 机禄梁权紫科阴忌·
  兄弟乙酉太阴[忌]·子女癸未天机[禄]·官禄戊寅七杀·父母丁亥巨门·疾厄辛巳太阳+天马·财帛壬午破军
对照 2（参考，不是标准）：iztro 2.7.1 对同一日期「酉时」的输出（work 目录），只比对能对上的项。
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ziwei_own as Z  # noqa: E402


def sub(d):
    return '｜'.join('%s %s %s' % (p['name'], p['ganzhi'], '/'.join(p['stars']))
                     for p in d['palaces'])


def get_palace(d, name):
    for p in d['palaces']:
        if p['name'] == name:
            return p
    return None


def main():
    fails = []

    # ---- 对照 1：手工盘（子时）
    c = Z.chart('1995-11-15', '00:30', 'male')
    checks = [
        ('命宫', c['soul_ganzhi'], '丙戌'),
        ('身宫', c['body_branch'], '戌'),
        ('五行局', c['bureau'], '土五局'),
        ('紫微位', c['ziwei_branch'], '申'),
        ('天府位', c['tianfu_branch'], '申'),
        ('命主', c['life_master'], '禄存'),
        ('身主', c['body_master'], '天机'),
        ('生年四化', c['four_hua'], {'天机化禄': '天机', '天梁化权': '天梁', '紫微化科': '紫微', '太阴化忌': '太阴'}),
        ('命宫星', get_palace(c, '命宫')['stars'], ['贪狼']),
        ('兄弟星', get_palace(c, '兄弟')['stars'], ['太阴[忌]']),
        ('夫妻星', get_palace(c, '夫妻')['stars'], ['紫微[科]', '天府']),
        ('子女星', get_palace(c, '子女')['stars'], ['天机[禄]']),
        ('财帛星', get_palace(c, '财帛')['stars'], ['破军']),
        ('疾厄星', get_palace(c, '疾厄')['stars'], ['太阳', '天马']),
        ('官禄星', get_palace(c, '官禄')['stars'], ['七杀', '陀罗']),
        ('父母星', get_palace(c, '父母')['stars'], ['巨门']),
    ]
    for name, got, want in checks:
        ok = got == want
        print(('OK   ' if ok else 'FAIL ') + '%s: got=%r want=%r' % (name, got, want))
        if not ok:
            fails.append(name)

    # ---- 对照 2：iztro 酉时（只比对：命宫干支/局/命主/身主/十二宫主星集合）
    c2 = Z.chart('1995-11-15', '17:00', 'male')
    iztro = {}
    out_path = os.environ.get('ZIWEI_REF') or os.path.join(HERE, 'ziwei-sample-output.txt')
    if os.path.exists(out_path):
        for line in open(out_path, encoding='utf-8'):
            line = line.strip()
            if '|' in line and '时' not in line.split('|')[0]:
                parts = [x.strip() for x in line.split('|')]
                if len(parts) >= 3 and len(parts[1]) == 2:
                    iztro[parts[0]] = parts[2]
    iz_checks = [
        ('命宫', c2['soul_ganzhi'], '己丑'),
        ('身宫', c2['body_branch'], '未'),
        ('五行局', c2['bureau'], '火六局'),
        ('命主', c2['life_master'], '巨门'),
        ('身主', c2['body_master'], '天机'),
    ]
    for name, got, want in iz_checks:
        ok = got == want
        print(('OK   ' if ok else 'FAIL ') + '[iztro对照] %s: got=%r want=%r' % (name, got, want))
        if not ok:
            fails.append('iztro:' + name)

    if iztro:
        print('\n十二宫主星对比（自写 vs iztro 主星字段；iztro 该字段为「/」并列）：')
        for p in c2['palaces']:
            mine = [s.split('[')[0] for s in p['stars'] if s.split('[')[0] in
                    ('紫微', '天机', '太阳', '武曲', '天同', '廉贞', '天府', '太阴',
                     '贪狼', '巨门', '天相', '天梁', '七杀', '破军')]
            _alias = {'奴仆': '仆役'}
            theirs = iztro.get(p['name'], iztro.get(_alias.get(p['name'], ''), ''))
            theirs_main = [x.strip() for x in theirs.split('/') if x.strip() and x.strip() != '-']
            ok = sorted(mine) == sorted(theirs_main)
            print(('OK   ' if ok else 'DIFF ') + '%s: 自写=%s iztro=%s' % (
                p['name'], '/'.join(mine) or '-', '/'.join(theirs_main) or '-'))
            if not ok:
                fails.append('iztro12:' + p['name'])
    else:
        print('WARN 未找到 iztro 对照文件（%s），跳过对照 2' % out_path)

    print('\nSUMMARY: %s fails=%d' % ('PASS' if not fails else 'FAIL', len(fails)))
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main())
