#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""引文核验：卡片里每一条「」引文，必须能在原文里**逐字**搜到。

口径（写死）：
  · 只取「」括起来的串，长度 >= 6 字（短的可能是术语，不是引文）
  · 逐字搜，**不做任何剥离**（不改 ** 、不去空格、不换全半角）
  · 搜不到时，额外报「去掉 markdown 标记后能否命中」，用来区分两类失败：
      加粗进引号（假阴，格式问题）／转述套引号（假阳，内容问题）

用法：py tools/quote-check.py <卡片.md> <原文.txt>
退出码：0 全部命中；1 有未命中；2 文件/参数错误
"""
import io
import re
import sys


def main(argv):
    if len(argv) != 3:
        print(__doc__)
        return 2
    card_path, src_path = argv[1], argv[2]
    try:
        card = io.open(card_path, encoding="utf-8").read()
        src = io.open(src_path, encoding="utf-8").read()
    except OSError as e:
        print("读不到：%s" % e)
        return 2
    quotes = re.findall(r'「([^」]{6,})」', card)
    # 前置断言：没有引文或原文过短时，「0 未命中」没有意义。
    if not quotes or len(src) < 1000:
        print("[ABORT] 输入可疑：引文 %d 条 / 原文 %d 字 —— 不报命中数" % (len(quotes), len(src)))
        return 2
    print("卡片引文 %d 条 / 原文 %d 字" % (len(quotes), len(src)))
    miss = 0
    for q in quotes:
        if q in src:
            continue
        miss += 1
        stripped = q.replace("**", "").replace("*", "")
        why = "加粗进引号（去标记后可命中）" if stripped in src else "原文里没有（疑似转述套引号）"
        print("  **未命中** %s" % q[:46])
        print("            判为：%s" % why)
    print("命中 %d / 未命中 %d / 合计 %d" % (len(quotes) - miss, miss, len(quotes)))
    print("[DONE] quote-check 正常结束（这一行不在，就是没跑完）")
    return 1 if miss else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
