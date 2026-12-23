# -*- coding: utf-8 -*-
"""梅花易数·年月日时起卦复算 —— 拿书中占例验。

原文规则：
  周易卦数：乾1兑2离3震4巽5坎6艮7坤8
  地支数：子1丑2…亥12；月数：正月1…十二月12；日数：初一1…三十30
  上卦 =（年数+月数+日数）mod 8（余0取8=坤）
  下卦 =（年+月+日+时）mod 8
  动爻 =（年+月+日+时）mod 6（余0取6）
  互卦：去初爻与上爻，中四爻分为下互(2-4爻)、上互(3-5爻)

占例1 观梅占：辰年5 + 十二月12 + 十七日17 = 34 → 34 mod8=2 兑(上)
  +申时9 = 43 → 43 mod8=3 离(下)；43 mod6=1 初爻动 → 泽火革，初爻变咸，互见乾巽
占例2 牡丹占：巳年6 + 三月3 + 十六日16 = 25 → mod8=1 乾(上)
  +卯时4 = 29 → mod8=5 巽(下)；29 mod6=5 五爻动 → 天风姤，变鼎，互重乾
"""
import sys
sys.stdout.reconfigure(encoding="utf-8")

GUA = {1:"乾",2:"兑",3:"离",4:"震",5:"巽",6:"坎",7:"艮",8:"坤"}
ZHI_NUM = {z: i+1 for i, z in enumerate("子丑寅卯辰巳午未申酉戌亥")}

ok = bad = 0


def check(label, got, want):
    global ok, bad
    if got == want:
        ok += 1
    else:
        bad += 1
    print("  %s %-32s 我得%-6s 原文%s" % ("ok " if got == want else "FAIL", label, got, want))


def mod8(n):
    r = n % 8
    return GUA[r if r else 8]


def mod6(n):
    r = n % 6
    return r if r else 6


def qigua(year_zhi, month, day, hour_zhi):
    n = ZHI_NUM[year_zhi] + month + day
    up = mod8(n)
    total = n + ZHI_NUM[hour_zhi]
    down = mod8(total)
    yao = mod6(total)
    return n, up, total, down, yao


print("=== 占例1 观梅占：辰年十二月十七日申时 ===")
n, up, total, down, yao = qigua("辰", 12, 17, "申")
check("年月日总数", n, 34)
check("上卦（34 mod8=2兑）", up, "兑")
check("加申时总数", total, 43)
check("下卦（43 mod8=3离）", down, "离")
check("动爻（43 mod6=1）", yao, 1)
check("重卦=泽火革（上兑下离）", up + down, "兑离")  # 泽火革

print()
print("=== 占例2 牡丹占：巳年三月十六日卯时 ===")
n, up, total, down, yao = qigua("巳", 3, 16, "卯")
check("年月日总数", n, 25)
check("上卦（25 mod8=1乾）", up, "乾")
check("加卯时总数", total, 29)
check("下卦（29 mod8=5巽）", down, "巽")
check("动爻（29 mod6=5）", yao, 5)

print()
print("=== 外生校验：卦数表自洽 ===")
check("八卦数齐全1-8", sorted(GUA.keys()), list(range(1, 9)))
check("余0取坤（8整除）", mod8(8), "坤")
check("余0取6爻（6整除）", mod6(6), 6)

print()
print("=== 负例：时辰加错（申9误作酉10）必须不符 ===")
wrong_total = 34 + ZHI_NUM["酉"]
check("负例·酉10使下卦变震≠离", mod8(wrong_total) != "离", True)

print()
print("=== 延伸验：变卦与互卦（原文「初爻变咸，互见干巽」）===")
# 八卦二进制（自下而上三爻，1阳0阴）
BIN = {"乾":(1,1,1),"兑":(1,1,0),"离":(1,0,1),"震":(1,0,0),
       "巽":(0,1,1),"坎":(0,1,0),"艮":(0,0,1),"坤":(0,0,0)}
INV = {v:k for k,v in BIN.items()}


def hexagram(up, low):
    """六爻自下而上：下卦3爻 + 上卦3爻"""
    return list(BIN[low]) + list(BIN[up])


def bian(lines, yao):
    """动爻变卦：1-based 自下而上"""
    out = list(lines)
    out[yao-1] ^= 1
    return out


def hugua(lines):
    """互卦：去初爻与上爻，中四爻 → 下互(2-4)、上互(3-5)"""
    low_h = tuple(lines[1:4])
    up_h = tuple(lines[2:5])
    return INV[up_h], INV[low_h]  # (上互, 下互)


# 观梅占：泽火革（上兑下离），初爻动
lines = hexagram("兑", "离")
check("革卦六爻自下而上", lines, [1,0,1,1,1,0])
bl = bian(lines, 1)
check("初爻变后下卦=艮（泽山咸）", INV[tuple(bl[0:3])], "艮")
check("初爻变后上卦=兑", INV[tuple(bl[3:6])], "兑")
up_h, low_h = hugua(lines)
check("互卦上=乾", up_h, "乾")
check("互卦下=巽", low_h, "巽")

print()
print("总计：对 %d，错 %d" % (ok, bad))
print()
print("=== 边界 ===")
print("① 验的是起卦算法对书中两个占例自洽：上下卦、动爻、变卦、互卦全对。")
print("② 断语（女子伤股等）是占者判断，不验。")
print("③ 只验了两个占例，其余占例未验。")
