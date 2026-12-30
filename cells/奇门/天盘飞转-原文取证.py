# -*- coding: utf-8 -*-
"""取证：奇门诸书里「九星飞转 / 八神排布」的原文规则，能找到几条可核的例子。

按四问：先查哪几本书、每本命中什么、有没有「原文带完整天盘九星八神」的实例。
"""
import sys
import re
import pathlib

sys.stdout.reconfigure(encoding="utf-8")
CORPUS = pathlib.Path(r"D:\dsh\home\botharness\bots\bot-27f8ac2ca45f4f2abd8850ab8e744535\memory\divination-kit\corpus")
BOOKS = ["奇门遁甲统宗.txt", "奇门遁甲秘笈大全.txt", "奇门旨归.txt",
         "奇门法窍.txt", "奇门宝鉴御定.txt", "遁甲演义.txt", "遁甲符应经.txt"]

KEY = ["九星", "八神", "九神", "值符", "天蓬", "天芮", "天冲", "天辅", "天禽",
       "天心", "天柱", "天任", "天英", "腾蛇", "太阴", "六合", "白虎", "玄武",
       "九地", "九天", "飞转", "顺飞", "逆飞", "随时", "加时干", "加时支"]

print("=" * 78)
print("奇门诸书：天盘飞转相关词频")
print("=" * 78)
print("%-20s %6s %6s %6s %6s %6s" % ("书名", "九星", "八神/九神", "值符", "飞转", "加时"))
for b in BOOKS:
    p = CORPUS / b
    if not p.exists():
        continue
    t = p.read_text(encoding="utf-8", errors="replace")
    print("%-20s %6d %6d %6d %6d %6d" % (
        b.replace(".txt", ""),
        len(re.findall("九星", t)), len(re.findall("八神|九神", t)),
        len(re.findall("值符", t)),
        len(re.findall("飞转|顺飞|逆飞|随时.*飞", t)),
        len(re.findall("加时干|加时支", t))))

print()
print("=" * 78)
print("《奇门遁甲统宗》里讲「九星/八神怎么转」的段落（前后 200 字）")
print("=" * 78)
t = (CORPUS / "奇门遁甲统宗.txt").read_text(encoding="utf-8", errors="replace")
for kw in ["九星", "八神", "值符加", "随时干", "顺布", "逆布", "飞宫"]:
    for m in list(re.finditer(kw, t))[:2]:
        s = max(0, m.start() - 120)
        seg = re.sub(r"\s+", "", t[s:m.start() + 200])
        print("  [%s@%d] …%s…" % (kw, m.start(), seg))
        print()
