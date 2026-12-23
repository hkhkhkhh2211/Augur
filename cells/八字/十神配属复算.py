# -*- coding: utf-8 -*-
"""八字·十神配属复算 —— 用五行生克+阴阳独立推导，对《渊海子平》原文表。

《渊海子平》原文给了以日主为中心的十神表（以甲、乙为例，十干见十干）。

十神规则（标准定义，我的推导独立于原文表）：
  以日主为我：
  - 同我五行：同阴阳=比肩，异阴阳=劫财
  - 我生者：  同阴阳=食神，异阴阳=伤官
  - 克我者：  同阴阳=偏官(七杀)，异阴阳=正官
  - 我克者：  同阴阳=偏财，异阴阳=正财
  - 生我者：  同阴阳=偏印(枭神)，异阴阳=正印

  注：阴阳同异的判断——阳日主见阳干为"同"，见阴干为"异"；阴日反之。
  天干阴阳：甲丙戊庚壬=阳，乙丁己辛癸=阴。
  五行：甲乙木 丙丁火 戊己土 庚辛金 壬癸水。
  生：木→火→土→金→水→木；克：木→土→水→火→金→木。

原文表（渊海子平，逐字）：
  以甲为例：见甲比肩 乙劫财 丙食神 丁伤官 戊偏财 己正财 庚偏官(七杀) 辛正官 壬偏印 癸正印
  以乙为例：见甲劫财 乙比肩 丙伤官 丁食神 戊正财 己偏财 庚正官 辛偏官 壬正印 癸偏印
"""
import sys
sys.stdout.reconfigure(encoding="utf-8")

GAN = "甲乙丙丁戊己庚辛癸壬"  # 先按标准序，下面用映射
WUXING = {'甲':'木','乙':'木','丙':'火','丁':'火','戊':'土','己':'土','庚':'金','辛':'金','壬':'水','癸':'水'}
YINYANG = {'甲':1,'丙':1,'戊':1,'庚':1,'壬':1,'乙':0,'丁':0,'己':0,'辛':0,'癸':0}  # 1阳0阴
SHENG = {'木':'火','火':'土','土':'金','金':'水','水':'木'}  # 我生
KE = {'木':'土','土':'水','水':'火','火':'金','金':'木'}     # 我克
# 反向：生我者 = 谁生我；克我者 = 谁克我
SHENG_WO = {v: k for k, v in SHENG.items()}
KE_WO = {v: k for k, v in KE.items()}

ok = bad = 0


def check(label, got, want):
    global ok, bad
    if got == want:
        ok += 1
    else:
        bad += 1
    print("  %s %-24s 我推%-6s 原文%s" % ("ok " if got == want else "FAIL", label, got, want))


def shishen(me, other):
    """独立推导十神"""
    me_wx, ot_wx = WUXING[me], WUXING[other]
    same_yy = YINYANG[me] == YINYANG[other]
    if ot_wx == me_wx:
        return "比肩" if same_yy else "劫财"
    if SHENG[me_wx] == ot_wx:
        return "食神" if same_yy else "伤官"
    if SHENG_WO[me_wx] == ot_wx:
        return "偏印" if same_yy else "正印"
    if KE[me_wx] == ot_wx:
        return "偏财" if same_yy else "正财"
    if KE_WO[me_wx] == ot_wx:
        return "偏官" if same_yy else "正官"
    return "?"


# 原文表（渊海子平）
TABLE = {
    '甲': {'甲':'比肩','乙':'劫财','丙':'食神','丁':'伤官','戊':'偏财','己':'正财',
           '庚':'偏官','辛':'正官','壬':'偏印','癸':'正印'},
    '乙': {'甲':'劫财','乙':'比肩','丙':'伤官','丁':'食神','戊':'正财','己':'偏财',
           '庚':'正官','辛':'偏官','壬':'正印','癸':'偏印'},
}

for me in ('甲', '乙'):
    print("=== 日主%s：我的推导 vs 原文十神表 ===" % me)
    for other, want in TABLE[me].items():
        check("%s见%s" % (me, other), shishen(me, other), want)
    print()

print("=== 外生结构校验：十神分布 ===")
# 任一日主，十神应各出现一次（比肩劫财食神伤官偏财正财偏官正官偏印正印）
for me in WUXING:
    vals = [shishen(me, o) for o in YINYANG]
    check("%s 十神齐全各一次" % me, len(set(vals)), 10)

print()
print("=== 负例：把阴阳判反，必须不符 ===")
# 甲见庚：同为阳 → 偏官(原文)。若误把庚当阴干(同阴阳判反)→ 正官。
wrong_yy = dict(YINYANG); wrong_yy['庚'] = 0  # 故意把庚改成阴
me_wx, ot_wx = WUXING['甲'], WUXING['庚']
wrong = "正官" if wrong_yy['甲'] != wrong_yy['庚'] else "偏官"  # 克我者异阴阳→正官
check("负例·庚误判为阴则推正官≠偏官", wrong, "正官")
check("正例·庚正确为阳则推偏官", shishen('甲','庚'), "偏官")

print()
print("总计：对 %d，错 %d" % (ok, bad))
print()
print("=== 边界 ===")
print("① 十神配属是纯规则（五行生克+阴阳），可独立推导验证——这是八字门能真验的部分。")
print("② 验的是我对规则的理解与原文表一致，不是八字断语灵验。")
print("③ 用神、格局、调候等需要具体命例与量化标准，本次未验。")
