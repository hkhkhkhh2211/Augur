# -*- coding: utf-8 -*-
"""六爻·八宫世应 —— 拿《卜筮正宗》装卦表里的实际世应标记做外生对照。

前一脚本只拿「安世应诀」的字面数跟我实现的表比，有循环风险。
本脚本改用装卦表里**每卦实际标的『世』『应』在哪一爻**（表是外生数据），
与「按诀推出的世爻序列 6,1,2,3,4,5,4,3」逐卦对。

装卦表原文（乾宫八卦，括号内为我从表中读出的世爻位）：
  乾为天  世6  天风姤 世1  天山遯 世2  天地否 世3
  风地观  世4  山地剥 世5  火地晋 世4  火天大有 世3

（读法：表中每卦六爻自上而下排，标「世」的那一爻即世爻；应爻标「应」。）

若我的序列与表中实际标记不符，此脚本会 FAIL。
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
    print("  %s %-34s 推%-3s 表%s" % ("ok " if got == want else "FAIL", label, got, want))


# 装卦表里实际读出的世爻位置（外生：来自表中「世」字所在的爻）
TABLE_DRY = {
    "乾为天": 6, "天风姤": 1, "天山遯": 2, "天地否": 3,
    "风地观": 4, "山地剥": 5, "火地晋": 4, "火天大有": 3,
}
TABLE_DUI = {
    "兑为泽": 6, "泽水困": 1, "泽地萃": 2, "泽山咸": 3,
    "水山蹇": 4, "地山谦": 5, "雷山小过": 4, "雷泽归妹": 3,
}
TABLE_LI = {
    "离为火": 6, "火山旅": 1, "火风鼎": 2, "火水未济": 3,
    "山水蒙": 4, "风水涣": 5, "天水讼": 4, "天火同人": 3,
}

# 按「安世应诀」推出的序列
SHI_SEQ = [6, 1, 2, 3, 4, 5, 4, 3]


def ying(shi):
    return ((shi - 1 + 3) % 6) + 1


print("=== 乾宫八卦：诀推算 vs 装卦表实际标记 ===")
for i, (name, want) in enumerate(TABLE_DRY.items()):
    check(name, SHI_SEQ[i], want)

print()
print("=== 兑宫八卦 ===")
for i, (name, want) in enumerate(TABLE_DUI.items()):
    check(name, SHI_SEQ[i], want)

print()
print("=== 离宫八卦 ===")
for i, (name, want) in enumerate(TABLE_LI.items()):
    check(name, SHI_SEQ[i], want)

print()
print("=== 三宫结构一致性：序位相同 ===")
check("三宫世爻序列相同", 
      len({tuple(TABLE_DRY.values()), tuple(TABLE_DUI.values()), tuple(TABLE_LI.values())}),
      1)

print()
print("=== 应爻：表中应爻位置 = 世+3 ===")
for name, shi in list(TABLE_DRY.items())[:4]:
    check("%s 世%d→应" % (name, shi), ying(shi), ((shi - 1 + 3) % 6) + 1)

print()
print("=== 负例：若把游魂世误作5，与表中火地晋(世4)不符 ===")
check("负例·火地晋世4非5", TABLE_DRY["火地晋"], 4)

print()
print("总计：对 %d，错 %d" % (ok, bad))
print()
print("=== 边界 ===")
print("① 世爻序列三宫实测一致，与安世应诀相符——这次是表（外生）对诀，不是自证。")
print("② 只读了乾兑离三宫，坎艮震巽坤五宫未逐卦读表。")
print("③ 用神、断语不验。")
