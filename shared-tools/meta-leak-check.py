#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""元记录泄漏检查：正文里不许出现「给核的人看」的词（2026-11-29 建，二版）

判据来源：同事量的元记录密度——被主人认下的两份（八字详解、紫微详解）
0 处「回核」0 处「闸门」；而我当日六爻正文 4 处「回核」3 处「闸门」另加 3 处「口径」。
病灶不是表格，是给核的人看的东西占了正文。

边界：**统一从 `tools/_boundary.py` 取**（2026-11-29 二版）。
原先这里自带一份常量、`independence-check.py` 自带一份、`quote-boundary` 自带一份，
而且「找不到边界行」的处理不一致。现在只有一处定义，**无边界一律 FAIL**。

用法：python tools/meta-leak-check.py <稿.md>
退出码：0 = 正文干净；1 = 命中；2 = 找不到边界行（也算 FAIL，不许静默通过）
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _boundary import BOUNDARY_TEXT, no_boundary_message, split_body

# 词表：只收「给核的人看」的词。裸前缀不收（「这一条」会误伤「这一条路」），
# 需要覆盖的情形由「核不了」「分档」「可核」这些真正的判据词兜住。
LEAK_WORDS = ['回核', '闸门', '口径', '判据', '核不了', '分档', '可核', '不属于解读']


def main():
    if len(sys.argv) < 2:
        print('用法: python tools/meta-leak-check.py <稿.md>')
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
        print(no_boundary_message())
        print('  没有边界就分不清正文与记录：扫全文会误伤正当的「回核」「闸门记录」，')
        print('  扫不到又会静默通过。')
        return 2

    lines = text.splitlines()
    boundary_no = next(i for i, ln in enumerate(lines, 1) if BOUNDARY_TEXT in ln)
    body = lines[:boundary_no - 1]
    rest = len(lines) - boundary_no

    hits = []
    for i, line in enumerate(body, start=1):
        for w in LEAK_WORDS:
            if w in line:
                hits.append((i, w, line.strip()))

    print('正文: 第 1–%d 行｜边界在第 %d 行｜记录段 %d 行' % (len(body), boundary_no, rest))

    if not hits:
        print('PASS｜正文 0 处元记录词')
        print('RESULT=PASS')
        return 0

    print('FAIL｜正文命中 %d 处元记录词' % len(hits))
    for i, w, line in hits:
        excerpt = line if len(line) <= 90 else line[:90] + '…'
        print('  第%d行 [%s] %s' % (i, w, excerpt))
    print('  改法：判断留在正文，声明与判据退到记录段或删掉。')
    print('RESULT=FAIL')
    return 1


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
