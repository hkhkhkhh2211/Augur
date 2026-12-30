# -*- coding: utf-8 -*-
"""奇门·十干尅应格局表抽取 —— 从《奇门遁甲秘笈大全》抽「天盘干＋地盘干→格局」。

原文体例：
  「戊加丙为『青龙返首』，动作大吉…」
  「加丁为『青龙耀明』…」（承前，天盘仍是戊）
本脚本先按「X加Y」直取，再承前补全省略的天盘干。

验：① 抽出的格局条数；② 十干各为天盘时的覆盖数；③ 负例（不存在的组合必查无）。
"""
import sys
import re
import json
import pathlib

sys.stdout.reconfigure(encoding="utf-8")
CORPUS = pathlib.Path(r"D:\dsh\home\botharness\bots\bot-27f8ac2ca45f4f2abd8850ab8e744535\memory\divination-kit\corpus")
t = (CORPUS / "奇门遁甲秘笈大全.txt").read_text(encoding="utf-8", errors="replace")

GAN = "甲乙丙丁戊己庚辛壬癸"
# 六甲同六戊：甲视同戊
NORM = {"甲": "戊"}


def norm(g):
    return NORM.get(g, g)


# ① 直取「X加Y为/名『Z』」
DIRECT = re.compile(r"([甲乙丙丁戊己庚辛壬癸])加([甲乙丙丁戊己庚辛壬癸])[为名]?[，]?[“\"『]?([\u4e00-\u9fa5]{2,6})[”\"』]?")
# ② 承前式：「加Y为『Z』」
CONT = re.compile(r"加([甲乙丙丁戊己庚辛壬癸])[为名][，]?[“\"『]?([\u4e00-\u9fa5]{2,6})[”\"』]?")

table = {}
order = []
for line in t.split("\n"):
    line = line.strip()
    if not line:
        continue
    for m in DIRECT.finditer(line):
        up, low, name = norm(m.group(1)), norm(m.group(2)), m.group(3)
        table[(up, low)] = name
    # 承前：上一行/本行若出现「X加Y」则记住天盘 X
    m0 = re.search(r"([甲乙丙丁戊己庚辛壬癸])加([甲乙丙丁戊己庚辛壬癸])", line)
    if m0:
        cur_up = norm(m0.group(1))
        rest = line[m0.end():]
        for m in CONT.finditer(rest):
            low, name = norm(m.group(1)), m.group(2)
            table.setdefault((cur_up, low), name)

print("抽出格局条数：%d" % len(table))
print()
print("=== 各天盘干覆盖（应为 9 个对手干）===")
from collections import Counter
cnt = Counter(u for (u, _) in table)
for g in "戊乙丙丁己庚辛壬癸":
    print("  天盘%s: %d 条" % (g, cnt.get(g, 0)))

print()
print("=== 抽样 12 条核对原文 ===")
for (u, l), n in list(table.items())[:12]:
    print("  %s加%s → %s" % (u, l, n))

print()
print("=== 负例：不存在的组合必查无 ===")
print("  甲加甲 在表中？", ("甲", "甲") in table, "（应为 False，甲已归戊）")
print("  戊加甲 在表中？", ("戊", "甲") in table, "（应为 False，地盘甲已归戊）")

ZJ = pathlib.Path(r"D:\dsh\home\botharness\bots\bot-853304d5993c4fbabc9424a4790eef97\memory\.botharness")
(ZJ / "qimen").mkdir(parents=True, exist_ok=True)
out = [{"天盘": u, "地盘": l, "格局": n} for (u, l), n in table.items()]
(ZJ / "qimen" / "shigan_geju.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print()
print("已写 shigan_geju.json（%d 条）" % len(out))
print()
print("=== 边界 ===")
print("① 这是「格局名」层，不是吉凶判定层——原文每个格局都带条件（门吉则吉、逢迫墓击刑则变凶）。")
print("② 只从这一本书抽，未与其他版本互校。")
print("③ 覆盖面若不足 81 条（9 干×9 干），说明原书未全列，缺口如实报。")
