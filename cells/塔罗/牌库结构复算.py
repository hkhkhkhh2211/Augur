# -*- coding: utf-8 -*-
"""塔罗·78 张牌结构复算 —— 两套独立数据交叉。

托布仓库有两份独立的 78 张塔罗牌数据：
  A `archive-卜者-divination-kit/tarot-meanings-78.json`（183KB，含 Waite 正逆义）
  B `archive-卜者-divination-kit/decks/tarotoo-cards-78.json`（112KB，含元素/行星/星座）

验：
  ① 两套都是 78 张、id 0–77 无缺无重
  ② 大牌 22（0–21）／小牌 56（四花色 ×14）
  ③ 两套牌名逐 id 一致（跨源交叉，不是自证）
  ④ 每张都有正位与逆位义项（不可为空）
  ⑤ 负例：故意漏一张，完整性检查必须响
"""
import sys
import json
import pathlib

sys.stdout.reconfigure(encoding="utf-8")

BASE = pathlib.Path(r"D:\dsh\home\botharness\bots\bot-27f8ac2ca45f4f2abd8850ab8e744535\memory\divination-kit\archive-卜者-divination-kit")
A = json.loads((BASE / "tarot-meanings-78.json").read_text(encoding="utf-8"))
B = json.loads((BASE / "decks" / "tarotoo-cards-78.json").read_text(encoding="utf-8"))

ok = bad = 0


def check(label, got, want):
    global ok, bad
    if got == want:
        ok += 1
    else:
        bad += 1
    print("  %s %-40s 得%-8s 应%s" % ("ok " if got == want else "FAIL", label, got, want))


print("=== ① 两套均 78 张、id 无缺无重 ===")
for name, deck in (("A", A), ("B", B)):
    check("%s 张数" % name, len(deck), 78)
    ids = sorted(c["id"] for c in deck)
    check("%s id 0..77 无缺" % name, ids, list(range(78)))

print()
print("=== ② 大牌 22 / 小牌 56，小牌四花色各 14 ===")
for name, deck in (("A", A), ("B", B)):
    major = [c for c in deck if c.get("arcana") == "major"]
    check("%s 大牌数" % name, len(major), 22)
    # 两套键名不同：A 用 number，B 用 number_numerology
    num_key = "number" if "number" in major[0] else "number_numerology"
    check("%s 大牌编号 0..21（键=%s）" % (name, num_key),
          sorted(c[num_key] for c in major), list(range(22)))
    minor = [c for c in deck if c.get("arcana") == "minor"]
    check("%s 小牌数" % name, len(minor), 56)
    suits = {}
    for c in minor:
        suits[c.get("suit")] = suits.get(c.get("suit"), 0) + 1
    check("%s 小牌四花色" % name, len(suits), 4)
    check("%s 每花色14张" % name, sorted(suits.values()), [14, 14, 14, 14])

print()
print("=== ③ 跨源交叉：两套牌名逐 id 一致（真独立，不是自证）===")
a_names = {c["id"]: c["name"] for c in A}
b_names = {c["id"]: c["name"] for c in B}
diffs = [(i, a_names[i], b_names[i]) for i in range(78) if a_names[i] != b_names[i]]
check("78 张牌名两源全同", len(diffs), 0)
if diffs:
    for d in diffs[:6]:
        print("     差异:", d)

print()
print("=== ④ 每张有正逆两义（A 套 Waite）===")
no_up = [c["id"] for c in A if not (c.get("waite") or {}).get("upright")]
no_rev = [c["id"] for c in A if not (c.get("waite") or {}).get("reversed")]
check("正位义非空 78/78", len(no_up), 0)
check("逆位义非空 78/78", len(no_rev), 0)

print()
print("=== ⑤ 负例：漏一张必须被抓 ===")
broken = A[:-1]
check("负例·77张被抓", len(broken) == 78, False)
ids_broken = sorted(c["id"] for c in broken)
check("负例·id缺77被抓", ids_broken == list(range(78)), False)

print()
print("总计：对 %d，错 %d" % (ok, bad))
print()
print("=== 边界 ===")
print("① 验的是牌库结构完备与两源一致，不是占卜灵验。")
print("② 牌义文本内容未逐条验（不同流派牌义本就有差异）。")
print("③ 抽牌随机性、正逆判定、牌阵解读规则未验。")
