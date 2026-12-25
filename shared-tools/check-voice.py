#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""语域闸 v1（2026-11-27 建，规格由同事给，判定必须一致）

拦住点：解牌稿交付前的第一条命令（已接进 check-reading.py 当第 ④ 项）。

判定单一：取稿件**第一句**（第一个 。 ？ ！ 或换行之前），
里面出现下面任一词 → exit 1，不许发。

    口径 分母 战绩 可核 台账 样本 成绩单 冗余 预注册 不进

两条边界（同事点出来的，写在这里免得日后自己改坏）：
  1. **词表不许扩大**。不把「记录／机制／判断」这类中性词加进来——
     误伤比漏放更糟，因为人会为了过闸去改内容，那比不过闸还坏。
  2. **只查第一句，不查全稿**。全稿出现内部词不一定错（附注里要交代失败条件），
     但第一句是唯一没有上下文的门面。查范围一扩大，人就开始绕词，闸就废了。

已知的洞（诚实写出来，不假装没有）：稿件第一行若是「【题目对齐】」这类元数据行，
闸校验的是那一行，不是真正的门面句。补不补由同事定，不自己改判据。

用法：
  python check-voice.py <稿.md> [--json]
  python check-voice.py --selftest
退出码：0 = 过；1 = 命中；2 = 用法错／自检失败。
"""
import sys
import re
import json

BAN = ['口径', '分母', '战绩', '可核', '台账', '样本', '成绩单', '冗余', '预注册', '不进']

NEG = '我这卦按口径不进分母，战绩是 0/1。'
POS = '能找回，但别现在就翻。12 月 3 日前没找到，就是我错，你直接去补开收据。'


def first_sentence(text):
    body = text.lstrip('\ufeff\r\n \t')
    parts = re.split(r'[。？！\n]', body, maxsplit=1)
    return (parts[0] if parts else '').strip()


def check_text(text):
    head = first_sentence(text)
    hits = [w for w in BAN if w in head]
    return hits, head


def selftest():
    ok = True
    lines = []

    h, head = check_text(NEG)
    want = {'口径', '分母', '战绩', '不进'}
    good = (len(h) > 0) and want.issubset(set(h))
    ok = ok and good
    lines.append('[%s] 负例必须响：命中=%s（要求含 %s）｜首句=%s'
                 % ('PASS' if good else 'FAIL', h, sorted(want), head))

    h2, head2 = check_text(POS)
    good2 = (len(h2) == 0)
    ok = ok and good2
    lines.append('[%s] 正例必须过：命中=%s｜首句=%s'
                 % ('PASS' if good2 else 'FAIL', h2, head2))

    # 反误伤：中性词不在词表里，必须不响
    neu = '我算了一遍，记录在下面，机制是这样，判断留给你。'
    h3, head3 = check_text(neu)
    good3 = (len(h3) == 0)
    ok = ok and good3
    lines.append('[%s] 反误伤：中性句必须不响：命中=%s｜首句=%s'
                 % ('PASS' if good3 else 'FAIL', h3, head3))

    # 只查第一句：禁词落在第二句必须不响
    later = '能找回，别急。下面附注：这一条按口径不进分母。'
    h4, head4 = check_text(later)
    good4 = (len(h4) == 0)
    ok = ok and good4
    lines.append('[%s] 范围：禁词在第二句必须不响：命中=%s｜首句=%s'
                 % ('PASS' if good4 else 'FAIL', h4, head4))

    lines.append('SELFTEST=%s' % ('PASS' if ok else 'FAIL'))
    print('\n'.join(lines))
    return 0 if ok else 2


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    if '--selftest' in sys.argv:
        return selftest()
    if not args:
        print('用法: python check-voice.py <稿.md> [--json] | --selftest')
        return 2
    path = args[0]
    text = open(path, encoding='utf-8').read()
    hits, head = check_text(text)
    ok = not hits
    # ── 2026-12-12 修 vacuous PASS（人格助手同类自曝引出）──
    # 原写：首句没命中内部词就打「通过」。于是**空稿**（首句为空字符串）
    # 打出「首句: （空）／通过：首句没有内部词」——一句都没看，却报通过。
    # 判据：首句为空 = 不可判，不是通过。分母为 0 必须 exit≠0。
    applicable = bool(head.strip())
    if '--json' in sys.argv:
        print(json.dumps({'file': path, 'ok': ok and applicable,
                          'applicable': applicable,
                          'issues': ([] if ok else ['V1 首句出现内部词（%s）：%s'
                                                    % ('、'.join(hits), head[:40])]),
                          'info': {'首句': head[:60], '命中': hits,
                                   'note': '' if applicable else '首句为空——不可判，不是通过'}},
                         ensure_ascii=False, indent=1))
    else:
        print('文件: %s' % path)
        print('  首句: %s' % head[:80])
        if not applicable:
            print('UNDECIDABLE：首句为空——没有可判的内容，**这不是通过**。')
            return 2
        if hits:
            print('不合格：首句出现 %s' % '、'.join(hits))
        else:
            print('通过：首句没有内部词')
    if not applicable:
        return 2
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
