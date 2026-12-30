#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""假独立／互证检查（2026-11-29 建，同日按更硬的判据重写一次）

为什么单开一个，不并进 meta-leak-check：
  meta-leak 的红灯叫你**删声明**；这一个叫你**补输入**。
  同一个红灯两种处置，混在一份报告里会让人照错方向改。

**判据（2026-11-29 二版，比第一版硬）**
「印证」合法的唯一情形是「盘 × 事实」。**两套盘互相印证，永远是假的。**
  · 八字 × 紫微 × 星盘 → 输入同源，一份出生时间。
  · 六爻 × 塔罗 → 问题同源，同一问抽两次。
  · 盘 × 他自己身上实际发生了什么（回核） → 这个才叫印证。

所以本闸不去判「能不能指得出两个不同输入」，直接判更锋利的：
**同段里出现「独立／印证／互证」这类词，且同段出现两个以上「盘」的词 → FAIL。**
盘 × 事实只会有 1 个盘词，天然放行。

上限（写死在代码里，免得下次自己忘）：这是地板。把「两处独立」改成「两处都这么说」就绕过去了。
它拦得住手，拦不住判断。

用法：python tools/independence-check.py <稿.md>
退出码：0 = 没有这类断言，或只有 1 个盘词（盘×事实）；1 = 盘×盘互证；2 = 找不到正文边界。
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _boundary import BOUNDARY_TEXT, split_body


WORDS = ['独立', '互证', '互相印证', '双重印证', '三重印证', '印证']

# 「盘」的词：两个以上同时出现，说明这一段在拿两套盘互证。
BOARDS = ['八字', '紫微', '星盘', '星图', '本命盘', '六爻', '塔罗', '卦盘', '卦象', '本卦', '变卦', '雷诺曼', '神谕卡']

# 只说「两套体系／两处／双重」而不点名是哪两套，同样是在宣称两处，必须拦——
# 否则真句「两套独立体系各自算出来的」会漏掉（2026-11-29 实测漏掉过一次）。
QUANT = ['两套', '三套', '两处', '双方', '两方', '双重', '三重', '两个体系', '两套系统']


def paragraphs(lines):
    out, buf, start = [], [], None
    for i, line in enumerate(lines, start=1):
        if line.strip() == '':
            if buf:
                out.append((start, '\n'.join(buf)))
                buf, start = [], None
            continue
        if start is None:
            start = i
        buf.append(line)
    if buf:
        out.append((start, '\n'.join(buf)))
    return out


def main():
    if len(sys.argv) < 2:
        print('用法: python tools/independence-check.py <稿.md>')
        return 2
    path = sys.argv[1]
    try:
        with open(path, 'r', encoding='utf-8', errors='replace') as fh:
            text = fh.read()
    except OSError as exc:
        print('读不到文件: %s (%s)' % (path, exc))
        return 2

    body_text, ok = split_body(text)
    if not ok:
        print('FAIL｜找不到正文边界行（需含「%s」），边界缺失不许发' % BOUNDARY_TEXT)
        print('RESULT=NO-BOUNDARY')
        return 2

    body = body_text.splitlines()
    fails, oks = [], []
    for start, para in paragraphs(body):
        hits = sorted({w for w in WORDS if w in para})
        if not hits:
            continue
        boards = sorted({b for b in BOARDS if b in para})
        quants = sorted({q for q in QUANT if q in para})
        if len(boards) >= 2 or quants:
            fails.append((start, hits, boards + quants, para))
        else:
            oks.append((start, hits, boards, para))

    print('正文: 第 1–%d 行' % len(body))

    for start, hits, boards, para in oks:
        snippet = re.sub(r'\s+', ' ', para)[:80]
        print('WARN｜第%d行 [%s] 只 1 个盘词（盘×事实的形状），放行但请确认事实那一侧真有来源：%s'
              % (start, '/'.join(hits), snippet))

    if fails:
        print('FAIL｜%d 段拿两套盘互证（盘×盘永远是假的）：' % len(fails))
        for start, hits, boards, para in fails:
            snippet = re.sub(r'\s+', ' ', para)[:110]
            print('  第%d行 [%s] 盘词=%s → %s' % (start, '/'.join(hits), '/'.join(boards), snippet))
        print('  处置：删掉「独立／印证」这个断言，或把它改成「同一份输入的两次渲染，不一致也不算验证」；')
        print('  「两处都指公开的位置」不算，它没宣称独立性。')
        print('RESULT=FAIL')
        return 1

    print('PASS｜正文没有「盘 × 盘」式互证')
    print('RESULT=PASS')
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except SystemExit:
        raise
    except BaseException as exc:  # 任何异常都必须有自己的名字
        print('RESULT=CRASH')
        print('异常: %r' % (exc,))
        print('  崩溃不许伪装成合法结论：合法 RESULT= 只能由正常路径打印。')
        sys.exit(3)
