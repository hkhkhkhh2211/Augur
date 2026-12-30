#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""引文边界检查：逐字比首尾，代替人眼的「看起来像一句话」（2026-11-29 建，同日二版）

为什么需要机器：
  人眼能验「像不像原文」，验不了「全不全」。两处截断都是**断点被补成句号**，
  于是它看起来像讲完了 —— 归属对、精度对、只有边界错，人眼会直接跳过，因为没有可疑之处。

判据（同事给的）：
  **判边界不看结尾像不像句，只看最后一个字与源头是否一致。**

做法：取源引文末 N 字（默认 12），在**正文**里搜这个串。

四种结局，都印出来，不许静默：
  HIT        —— 末 N 字命中：边界一致
  MISS       —— 正文里有这段的开头、但末 N 字没引到：**要人判**（截断就补／中文转述就放过），
                但这一条必须被看见
  NOT-QUOTE  —— 正文里连这段开头都没有：这一维不适用，**这是正确的结局，不是通过**
  NO-BOUNDARY—— 找不到正文边界行：**任何结果都不可信，包括 HIT**，一律 FAIL

（第二版改了两处：①UNVERIFIED 拆成 NOT-QUOTE 与 NO-BOUNDARY，否则「全转述」与「全没查」
看起来一样；②边界改用 tools/_boundary.py，**取消整份文件回退**——回退会把记录段里的
材料当成正文里的材料，正是当天修掉的那个假命中。）

用法：
  python tools/quote-boundary-check.py --draft <稿> --source <源> --anchor "<源里的起始片段>" [--anchor ...]
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _boundary import no_boundary_message, split_body


def last_n(s, n=12):
    s = s.strip()
    while s and s[-1] in '.。;；,，':
        s = s[:-1]
    return s[-n:]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--draft', required=True)
    ap.add_argument('--source', required=True)
    ap.add_argument('--anchor', action='append', required=True)
    ap.add_argument('--n', type=int, default=12)
    args = ap.parse_args()

    try:
        raw = open(args.draft, encoding='utf-8', errors='replace').read()
        src_lines = open(args.source, encoding='utf-8', errors='replace').read().splitlines()
    except OSError as exc:
        print('读不到文件: %s' % exc)
        return 2

    body, ok = split_body(raw)
    if not ok:
        print(no_boundary_message())
        print('  本工具不退回整份文件搜索：记录段里的完整引文会制造假命中。')
        return 2
    print('搜索范围：正文（边界行之前）')

    hits = miss = notquote = 0
    for anchor in args.anchor:
        src_quote = None
        for line in src_lines:
            if anchor in line:
                src_quote = line[line.index(anchor):].strip()
                break
        if src_quote is None:
            print('NOT-QUOTE｜源里找不到这个 anchor：%s' % anchor)
            notquote += 1
            continue

        tail = last_n(src_quote, args.n)
        head = anchor[:min(len(anchor), 20)]
        if tail in body:
            print('HIT       ｜末%d字命中：…%s' % (args.n, tail))
            hits += 1
        elif head not in body:
            print('NOT-QUOTE ｜正文里没有这段的开头（%s…）：这一维不适用' % head)
            notquote += 1
        else:
            print('MISS      ｜正文有这段开头、但末%d字没引到：源末＝…%s' % (args.n, tail))
            print('            要人判：截断就补，中文转述就放过——但这一条必须被看见。')
            miss += 1

    print('----')
    print('HIT=%d MISS=%d NOT-QUOTE=%d' % (hits, miss, notquote))
    if miss:
        print('RESULT=MISS')
        return 1
    if hits:
        print('RESULT=HIT')
        return 0
    # 一条引文都没验到：这不是通过，是这一维没被用到
    print('RESULT=ALL-NOT-QUOTE（不适用 ≠ 通过）')
    return 2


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
