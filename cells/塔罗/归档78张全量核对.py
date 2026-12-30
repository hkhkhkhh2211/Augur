# -*- coding: utf-8 -*-
"""塔罗归档全量核对：78 张牌义库是否完整、韦特原文是否齐备。

## 为什么做
主人问「塔罗做完了吗」。此前我 12-01 写「牌义无底本」，但归档里
`tarot-meanings-78.json`（183 KB）每张牌都带 waite.upright / waite.reversed。
先核数据，再谈做没做完。

## 口径（四问）
分母 = 78 张（归档 tarot-meanings-78.json，非随机样本，是全集）
口径 = 韦特《Pictorial Key to the Tarot》Part III 逐牌原文
不报合计与分行并排；报的是「全集有没有缺项」
样本被谁看过 = 归档 11-19 已由转写+蒸馏流程处理过，是别人的成果，不是我新做的
"""
import sys
import json
import pathlib
from collections import Counter

sys.stdout.reconfigure(encoding="utf-8")
BASE = pathlib.Path(r"D:\dsh\home\botharness\bots\bot-27f8ac2ca45f4f2abd8850ab8e744535\memory\divination-kit\archive-卜者-divination-kit")

meanings = json.loads((BASE / "tarot-meanings-78.json").read_text(encoding="utf-8"))
tarotoo = json.loads((BASE / "decks" / "tarotoo-cards-78.json").read_text(encoding="utf-8"))

print("=" * 76)
print("一、78 张全集核对（归档 tarot-meanings-78.json）")
print("=" * 76)
print("  总条数：", len(meanings))
ids = [c["id"] for c in meanings]
print("  id 连续 0..77：", ids == list(range(78)))
print("  大牌数：", sum(1 for c in meanings if c["arcana"] == "major"))
print("  小牌数：", sum(1 for c in meanings if c["arcana"] == "minor"))
print("  花色分布：", dict(Counter(c["suit"] for c in meanings if c["suit"])))

# 韦特原文齐备性
miss_up = [c["name"] for c in meanings if not c.get("waite", {}).get("upright")]
miss_rev = [c["name"] for c in meanings if not c.get("waite", {}).get("reversed")]
same = [c["name"] for c in meanings
        if c.get("waite", {}).get("upright") == c.get("waite", {}).get("reversed")]
sec = [c["name"] for c in meanings
       if not c.get("waite", {}).get("upright_section")]
print()
print("  缺 waite.upright：", len(miss_up), miss_up[:5])
print("  缺 waite.reversed：", len(miss_rev), miss_rev[:5])
print("  正逆义完全相同（=无逆位）：", len(same), same[:5])
print("  缺 upright_section 出处：", len(sec), sec[:5])

# source_id
sids = [c.get("waite", {}).get("source_id") for c in meanings]
print("  source_id 种类：", dict(Counter(s for s in sids if s)))

print()
print("=" * 76)
print("二、与 tarotoo-cards-78.json 逐牌对位")
print("=" * 76)
by_name_t = {c["name"]: c for c in tarotoo}
unmatched = [c["name"] for c in meanings if c["name"] not in by_name_t]
print("  两份 78 张按牌名对不上：", len(unmatched), unmatched[:6])
has_kw = sum(1 for c in tarotoo if c.get("keywords_upright") and c.get("keywords_reversed"))
print("  tarotoo 正逆关键词齐备：", has_kw, "/", len(tarotoo))
has_yn = sum(1 for c in tarotoo if c.get("yes_no") and c.get("yes_no_reversed"))
print("  tarotoo yes/no 判定齐备：", has_yn, "/", len(tarotoo))

print()
print("=" * 76)
print("三、46 号韦特全表与 48 号结论的落点")
print("=" * 76)
full = (BASE / "46-韦特1910原文牌义与实用分类全表.md").read_text(encoding="utf-8", errors="replace")
print("  46 号字节：", len(full.encode("utf-8")), " 行数：", len(full.splitlines()))
print("  含 'Part III'：", "Part III" in full)
print("  含 'Reversed'：", "Reversed" in full or "逆位" in full)

print()
print("=" * 76)
print("四、判定（能说什么 / 不能说什么）")
print("=" * 76)
ok = (len(meanings) == 78 and ids == list(range(78))
      and not miss_up and not miss_rev and not same)
if ok:
    print("  能说：**归档里 78 张牌的韦特原文正逆义齐备、无缺、无重复** ——")
    print("  「塔罗牌义无底本」这句是错的，撤回。")
else:
    print("  有缺项，见上。")
print("  不能说：「塔罗做完了」——牌义库齐备只是归档已有的成果，")
print("  不等于我把 48 号三条可吸收结论落进了当前在用的牌意表，")
print("  也不等于 41/42/44/66-78/84/85 已逐份精读。")
print()
print("  本脚本是「核数据」，不是「做完了」。")
