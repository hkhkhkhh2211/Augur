# -*- coding: utf-8 -*-
"""细读：奇门占例的完整三段（起局 / 断语 / 应验）是否存在。

从《奇门遁甲元灵经》《奇门旨归》抽所有含「果/验」的句子，连同前后 500 字，
判断是否能拆出「盘 → 断 → 验」三段。
"""
import sys
import re
import pathlib

sys.stdout.reconfigure(encoding="utf-8")
CORPUS = pathlib.Path(r"D:\dsh\home\botharness\bots\bot-27f8ac2ca45f4f2abd8850ab8e744535\memory\divination-kit\corpus")

for book in ["奇门遁甲元灵经.txt", "奇门旨归.txt"]:
    t = (CORPUS / book).read_text(encoding="utf-8", errors="replace")
    print("=" * 80)
    print("《%s》—— 含「果/验」上下文（每段前后各 260 字）" % book.replace(".txt", ""))
    print("=" * 80)
    seen = set()
    for m in re.finditer(r"(果|验|应验|果验)", t):
        # 去重：邻近 600 字内只取一次
        key = m.start() // 600
        if key in seen:
            continue
        seen.add(key)
        s = max(0, m.start() - 260)
        e = min(len(t), m.start() + 260)
        seg = re.sub(r"\s+", "", t[s:e])
        print()
        print("[位置 %d] …%s…" % (m.start(), seg))
