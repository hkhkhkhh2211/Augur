# -*- coding: utf-8 -*-
"""定位《奇门旨归》卷三十八「占验课」全文，数可判对错的占例。"""
import sys
import re
import pathlib

sys.stdout.reconfigure(encoding="utf-8")
CORPUS = pathlib.Path(r"D:\dsh\home\botharness\bots\bot-27f8ac2ca45f4f2abd8850ab8e744535\memory\divination-kit\corpus")
t = (CORPUS / "奇门旨归.txt").read_text(encoding="utf-8", errors="replace")

# 找所有「占验课」「卷三十八」的位置
for kw in ["占验课", "卷三十八", "卷38"]:
    pos = [m.start() for m in re.finditer(kw, t)]
    print("「%s」出现 %d 次：%s" % (kw, len(pos), pos[:12]))

# 取最后一次出现（正文，非目录）之后 3000 字
pos = [m.start() for m in re.finditer("占验课", t)]
if len(pos) >= 2:
    s = pos[-1]
    print()
    print("=" * 80)
    print("正文「占验课」段落（位置 %d 起 3500 字）" % s)
    print("=" * 80)
    print(re.sub(r"\s+", "", t[s:s + 3500]))
