# -*- coding: utf-8 -*-
"""奇门·六仪三奇布九宫复算 —— 拿《奇门遁甲统宗》原文实例验。

原文（卷「阳遁」「阴遁」段）：
  阳遁一局：甲子戊起坎一，甲戌己坤二，甲申庚震三，甲午辛巽四，甲辰壬中五，
            甲寅癸乾六（顺布六仪）；丁兑七，丙艮八，乙离九（逆布三奇）。
            二局戊起坤二，三局戊起震三（原文作「兑三」，宫序言三宫），余仿此。
  阴遁九局：甲子戊起离九，甲戌己艮八，甲申庚兑七，甲午辛乾六，甲辰壬中五，
            甲寅癸巽四（逆布六仪）；丁震三，丙坤二，乙坎一（顺布三奇）。
            八局戊起艮八，七局戊起兑七，余仿此。

规则：
  阳遁：戊从「局数」宫起，六仪顺行（宫+1），三奇继续顺行到 7/8/9 宫放丁丙乙
  —— 注意原文说「逆布三奇」是指乙丙丁排在六七八九的倒序，实际宫位是顺的。
  阴遁：戊从「10-局数」宫起（一局↔九局对称），六仪逆行（宫-1），三奇到 3/2/1 宫放丁丙乙。

九宫顺序：1坎 2坤 3震 4巽 5中 6乾 7兑 8艮 9离
  顺行 = 1→2→...→9→1；逆行 = 9→8→...→1→9
"""
import sys
sys.stdout.reconfigure(encoding="utf-8")

YI = ["戊", "己", "庚", "辛", "壬", "癸"]  # 甲子戊…甲寅癸
QI = ["丁", "丙", "乙"]

ok = bad = 0


def check(label, got, want):
    global ok, bad
    if got == want:
        ok += 1
    else:
        bad += 1
    print("  %s %-30s 我得%-14s 原文%s" % ("ok " if got == want else "FAIL", label, got, want))


def step(gong, delta):
    """九宫顺逆，1..9 循环"""
    return ((gong - 1 + delta) % 9) + 1


def layout(yang, ju):
    """返回 {宫: 干} —— 六仪+三奇按固定序列连续布满九宫。

    关键（我先前错在这里）：三奇不是固定在 7/8/9 宫，而是跟六仪连续排。
    序列恒为 戊己庚辛壬癸丁丙乙，阳遁顺布、阴遁逆布，正好占满九宫。
    原文一局=戊1己2…癸6丁7丙8乙9、九局=戊9己8…癸4丁3丙2乙1，皆是完整1-9。
    """
    start = ju  # 戊起局数宫（一局坎一、九局离九、阴八局艮八…皆证）
    delta = 1 if yang else -1
    pos = {}
    g = start
    for gan in YI + QI:   # 戊己庚辛壬癸丁丙乙
        pos[g] = gan
        g = step(g, delta)
    return pos


print("=== 阳遁一局：原文完整布盘 ===")
# 戊1 己2 庚3 辛4 壬5 癸6 丁7 丙8 乙9
want = {1:"戊",2:"己",3:"庚",4:"辛",5:"壬",6:"癸",7:"丁",8:"丙",9:"乙"}
got = layout(True, 1)
for g in range(1, 10):
    check("阳一局 宫%d" % g, got[g], want[g])

print()
print("=== 阴遁九局：原文完整布盘 ===")
# 戊9 己8 庚7 辛6 壬5 癸4 丁3 丙2 乙1
want = {9:"戊",8:"己",7:"庚",6:"辛",5:"壬",4:"癸",3:"丁",2:"丙",1:"乙"}
got = layout(False, 9)
for g in range(1, 10):
    check("阴九局 宫%d" % g, got[g], want[g])

print()
print("=== 原文另给的两条锚点 ===")
check("阳二局 戊起坤二", layout(True, 2)[2], "戊")
check("阴八局 戊起艮八", layout(False, 8)[8], "戊")
check("阴七局 戊起兑七", layout(False, 7)[7], "戊")

print()
print("=== 结构校验：九宫不重不漏（阳遁九局全扫）===")
ok_struct = True
for ju in range(1, 10):
    for yang in (True, False):
        vals = sorted(layout(yang, ju).values())
        if vals != sorted(YI + QI):
            ok_struct = False
check("18 种局九宫各不重复且齐全", ok_struct, True)

print()
print("=== 负例：故意把阴遁按阳遁布，必须与原盘不符 ===")
# 阴九局宫2：原文逆布=丙；若误按阳遁顺布=庚
right = layout(False, 9)[2]   # 丙
wrong = layout(True, 9)[2]    # 庚
check("负例·阴九局宫2原文丙≠误布庚", (right, wrong, wrong != right), ("丙", "庚", True))

print()
print("总计：对 %d，错 %d" % (ok, bad))
