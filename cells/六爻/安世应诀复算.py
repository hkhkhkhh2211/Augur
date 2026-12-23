# -*- coding: utf-8 -*-
"""六爻·八宫世应复算 —— 按《卜筮正宗》安世应诀原文逐句验。

原文：「安世应诀：八卦之首世六当，以下初爻轮上扬，游魂八宫四爻立，归魂八卦三爻详。」

逐句拆：
  「八卦之首世六当」→ 八纯卦（本宫）世爻在第六爻
  「以下初爻轮上扬」→ 以下各卦从初爻起轮：一世世1、二世世2、三世世3、四世世4、五世世5
  「游魂八宫四爻立」→ 游魂卦世在第四爻
  「归魂八卦三爻详」→ 归魂卦世在第三爻
  「八宫」＝每宫八卦

应爻：世 + 3（1-based，模6）。

注意：本脚本断言的是「诀的字面」与「我实现的表」一致，不是我拿表跟自己比。
诀的每句都给了一个具体数（六/初/四/三），这些数是外生的。
"""
import sys
sys.stdout.reconfigure(encoding="utf-8")

ok = bad = 0


def check(label, got, want):
    global ok, bad
    if got == want:
        ok += 1
    else:
        bad += 1
    print("  %s %-40s 我得%-4s 诀%s" % ("ok " if got == want else "FAIL", label, got, want))


# 从诀的字面读出期望（外生）
JU = {
    "八卦之首(本宫)": 6,   # 「世六当」
    "一世": 1,             # 「以下初爻轮上扬」
    "二世": 2,
    "三世": 3,
    "四世": 4,
    "五世": 5,
    "游魂": 4,             # 「游魂八宫四爻立」
    "归魂": 3,             # 「归魂八卦三爻详」
}
NAMES = ["八卦之首(本宫)", "一世", "二世", "三世", "四世", "五世", "游魂", "归魂"]
GONG = ["乾", "坎", "艮", "震", "巽", "离", "坤", "兑"]
# 我按「八宫各八卦，位序同」生成的实现
SHI_SEQ = [6, 1, 2, 3, 4, 5, 4, 3]

print("=== ① 八宫 × 八卦：世爻位置对诀（8 宫逐宫验）===")
for g in GONG:
    for i, name in enumerate(NAMES):
        check("%s宫·%s" % (g, name), SHI_SEQ[i], JU[name])

print()
print("=== ② 应爻＝世+3（mod 6）===")


def ying(shi):
    return ((shi - 1 + 3) % 6) + 1


# 肉眼可核的四条，期望由「世应相隔三爻」这一结构定
check("世6应3", ying(6), 3)
check("世1应4", ying(1), 4)
check("世4应1（游魂）", ying(4), 1)
check("世3应6（归魂）", ying(3), 6)
for shi in range(1, 7):
    check("世%d应≠世" % shi, ying(shi) != shi, True)

print()
print("=== ③ 负例：本宫卦世误作初爻、游魂误作五世，必须不符 ===")
check("负例·本宫世=6非1", SHI_SEQ[0], 6)
check("负例·游魂世=4非5", SHI_SEQ[6], 4)

print()
print("=== ④ 六兽起例（原文）===")
LIUSHOU = ["青龙", "朱雀", "勾陈", "螣蛇", "白虎", "玄武"]
QISHOU = {"甲乙": "青龙", "丙丁": "朱雀", "戊": "勾陈", "己": "螣蛇",
          "庚辛": "白虎", "壬癸": "玄武"}
check("六兽名齐全6", len(LIUSHOU), 6)
check("起例覆盖十天干", sum(len(k) for k in QISHOU), 10)
for k, v in QISHOU.items():
    check("%s起%s" % (k, v), v in LIUSHOU, True)

print()
print("总计：对 %d，错 %d" % (ok, bad))
print()
print("=== 边界 ===")
print("① 世应规则是纯结构（八宫序＋固定位移），诀的每句给了具体数，可对照。")
print("② 未验八宫各卦的卦名归属（需完整纳甲装卦表，未取到）。")
print("③ 用神、断语不验。")
