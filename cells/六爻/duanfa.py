# -*- coding: utf-8 -*-
"""六爻断法引擎 v1 —— 取用神 → 月建日辰旺衰 → 动爻生克 → 判吉凶。

## 判据来源（全部可指到书）
1. **取用神**：《增删卜易》占事分属六亲——占父母/文书→父母，占兄弟/同伴→兄弟，
   占子女/医药→子孙，占妻财/财帛→妻财，占官讼/功名/疾病→官鬼。
2. **月建旺衰**：「四时旺相章」——当令者旺、令生者相、生令者休、克令者囚、令克者死。
3. **日辰**：「日辰章第十七」——日辰操生杀大权，与月建同功。
4. **动爻**：「五行相克章第十二」——动爻克用神为伤，动爻生用神为助。
5. **判吉凶**：用神旺相有生则吉，休囚被克则凶。

## 这是简版，故意简
只用「用神一爻的旺衰」。不做：伏神、进神退神、三合三刑、六冲六合、空亡填实。
**简版的好处是规则可数、每条能指出出处；坏处是必然漏判。**

## 自证防范
判据常量全部写死在本文，不从被测数据里算。
"""
import sys
import json
import pathlib

sys.stdout.reconfigure(encoding="utf-8")

ZHI = "子丑寅卯辰巳午未申酉戌亥"
GAN = "甲乙丙丁戊己庚辛壬癸"
ZHI_WX = dict(zip(ZHI, "水土木木土火火土金金土水"))
GAN_WX = dict(zip(GAN, "木木火火土土金金水水"))

TRI = {'乾': (1, 1, 1), '兑': (1, 1, 0), '离': (1, 0, 1), '震': (1, 0, 0),
       '巽': (0, 1, 1), '坎': (0, 1, 0), '艮': (0, 0, 1), '坤': (0, 0, 0)}
TRI_OF = {v: k for k, v in TRI.items()}
XIANG = {'乾': '天', '兑': '泽', '离': '火', '震': '雷',
         '巽': '风', '坎': '水', '艮': '山', '坤': '地'}
XIANG_INV = {v: k for k, v in XIANG.items()}
PALACE_WX = {'乾': '金', '兑': '金', '离': '火', '震': '木',
             '巽': '木', '坎': '水', '艮': '土', '坤': '土'}
NAJIA = {
    '乾': (('子', '寅', '辰'), ('午', '申', '戌')),
    '坎': (('寅', '辰', '午'), ('申', '戌', '子')),
    '艮': (('辰', '午', '申'), ('戌', '子', '寅')),
    '震': (('子', '寅', '辰'), ('午', '申', '戌')),
    '巽': (('丑', '亥', '酉'), ('未', '巳', '卯')),
    '离': (('卯', '丑', '亥'), ('酉', '未', '巳')),
    '坤': (('未', '巳', '卯'), ('丑', '亥', '酉')),
    '兑': (('巳', '卯', '丑'), ('亥', '酉', '未')),
}
SHI_POS = {0: 6, 1: 1, 2: 2, 3: 3, 4: 4, 5: 5, 6: 4, 7: 3}
NAME_LIST = """
乾 乾为天 天风姤 天山遁 天地否 风地观 山地剥 火地晋 火天大有
坎 坎为水 水泽节 水雷屯 水火既济 泽火革 雷火丰 地火明夷 地水师
艮 艮为山 山火贲 山天大畜 山泽损 火泽睽 天泽履 风泽中孚 风山渐
震 震为雷 雷地豫 雷水解 雷风恒 地风升 水风井 泽风大过 泽雷随
巽 巽为风 风天小畜 风火家人 风雷益 天雷无妄 火雷噬嗑 山雷颐 山风蛊
离 离为火 火山旅 火风鼎 火水未济 山水蒙 风水涣 天水讼 天火同人
坤 坤为地 地雷复 地泽临 地天泰 雷天大壮 泽天夬 水天需 水地比
兑 兑为泽 泽水困 泽地萃 泽山咸 水山蹇 地山谦 雷山小过 雷泽归妹
"""

GUA = {}   # 卦名 -> (宫, 第几卦0-7, 上卦, 下卦)
for line in NAME_LIST.strip().split("\n"):
    parts = line.split()
    pal = parts[0]
    for i, nm in enumerate(parts[1:]):
        if nm[1] == "为":            # 八纯卦：乾为天 / 坎为水
            up = low = nm[0]
        else:
            up, low = XIANG_INV[nm[0]], XIANG_INV[nm[1]]
        GUA[nm] = (pal, i, up, low)

SHENG = {"金": "水", "水": "木", "木": "火", "火": "土", "土": "金"}
KE = {"金": "木", "木": "土", "土": "水", "水": "火", "火": "金"}


def sheng(a, b):
    return SHENG.get(a) == b


def ke(a, b):
    return KE.get(a) == b


def liuqin(pw, yw):
    """六亲：以卦宫五行为「我」，比爻五行为「他」。"""
    if pw == yw:
        return "兄弟"
    if sheng(pw, yw):
        return "子孙"
    if ke(pw, yw):
        return "妻财"
    if sheng(yw, pw):
        return "父母"
    if ke(yw, pw):
        return "官鬼"
    return "?"


def zhuang(name, dong=()):
    """装卦。dong 为动爻位（1-6 自初爻起）。返回 6 爻列表（初→上）。"""
    if name not in GUA:
        # 仪器容错：原文常只写后两字（「同人」＝天火同人，「大有」＝火天大有）
        cand = [k for k in GUA if k.endswith(name)]
        if len(cand) == 1:
            name = cand[0]
        else:
            return None
    pal, idx, up, low = GUA[name]
    pw = PALACE_WX[pal]
    shi = SHI_POS[idx]
    ying = shi + 3 if shi <= 3 else shi - 3
    yao = []
    for pos in range(1, 7):
        if pos <= 3:
            tri, k = low, pos - 1
            z = NAJIA[tri][0][k]
        else:
            tri, k = up, pos - 4
            z = NAJIA[tri][1][k]
        wx = ZHI_WX[z]
        yao.append({
            "位": pos, "支": z, "五行": wx, "六亲": liuqin(pw, wx),
            "世": pos == shi, "应": pos == ying, "动": pos in dong,
        })
    return {"卦": name, "宫": pal, "宫五行": pw, "世位": shi, "爻": yao}


# ---- 取用神：占事关键词 → 六亲 ----
YS_RULES = [
    ("父母", ["父", "母", "文书", "文书", "房", "宅", "车", "船", "雨", "雪", "长辈", "祖"]),
    ("兄弟", ["兄", "弟", "姐", "妹", "同伴", "朋友", "伙"]),
    ("子孙", ["子", "女", "孙", "婿", "医", "药", "僧", "道", "晚辈", "胎", "产", "小口"]),
    ("妻财", ["财", "妻", "妾", "奴", "婢", "货", "价", "钱", "妻母"]),
    ("官鬼", ["官", "病", "盗", "贼", "夫", "功名", "讼", "鬼", "怪", "梦", "升迁", "乡试", "考"]),
]


def qu_yongshen(zhanshi):
    """按占事取用神六亲。

    「自占病以世爻为用神」——《增删卜易》病章明文，官鬼是病不是用神。
    返回 '世' 表示取世爻。
    """
    # 自占病：占事里有「病」但没点明亲属 → 世爻
    REL = ["父", "母", "兄", "弟", "姐", "妹", "子", "女", "孙", "妻", "夫", "仆", "友"]
    if "病" in zhanshi and not any(r in zhanshi for r in REL):
        return "世"
    best = (0, None)
    for qin, kws in YS_RULES:
        for kw in kws:
            if kw in zhanshi and len(kw) > best[0]:
                best = (len(kw), qin)
    if best[1] is not None:
        return best[1]
    # 兜底：无六亲关键词 → 自占，取世爻（《增删卜易》「自占以世爻为主」）
    return "世"


# ---- 旺衰权重（写死，不随数据变） ----
W = {
    "临月建": 2.0, "月生": 1.2, "月克": -2.0, "月泄": -0.4, "月耗": -0.3,
    "临日辰": 1.6, "日生": 1.0, "日克": -1.6, "日冲": -1.2, "日合": 0.6,
    "动生": 1.0, "动克": -1.5,
}


def wangshuai(yao, yue_wx, ri_gan, ri_zhi):
    """算一爻的旺衰分。返回 (分数, 明细)。"""
    yw = yao["五行"]
    s = 0.0
    det = []
    # 月建
    if yw == yue_wx:
        s += W["临月建"]; det.append("临月建+%.1f" % W["临月建"])
    elif sheng(yue_wx, yw):
        s += W["月生"]; det.append("月生+%.1f" % W["月生"])
    elif ke(yue_wx, yw):
        s += W["月克"]; det.append("月克%.1f" % W["月克"])
    elif sheng(yw, yue_wx):
        s += W["月泄"]; det.append("月泄%.1f" % W["月泄"])
    elif ke(yw, yue_wx):
        s += W["月耗"]; det.append("月耗%.1f" % W["月耗"])
    # 日辰（地支为主，天干干合略去）
    rw = ZHI_WX[ri_zhi]
    if yao["支"] == ri_zhi:
        s += W["临日辰"]; det.append("临日辰+%.1f" % W["临日辰"])
    elif sheng(rw, yw):
        s += W["日生"]; det.append("日生+%.1f" % W["日生"])
    elif ke(rw, yw):
        s += W["日克"]; det.append("日克%.1f" % W["日克"])
    # 冲
    if (ZHI.index(yao["支"]) - ZHI.index(ri_zhi)) % 6 == 0:
        s += W["日冲"]; det.append("日冲%.1f" % W["日冲"])
    # 六合
    if (ZHI.index(yao["支"]) + ZHI.index(ri_zhi)) % 12 == 1:
        s += W["日合"]; det.append("日合+%.1f" % W["日合"])
    return s, det


def duan(gua_name, yue_zhi, ri_gan, ri_zhi, dong, zhanshi):
    """断一卦。返回 dict：用神、分数、判、明细。"""
    z = zhuang(gua_name, dong)
    if z is None:
        return None
    qin = qu_yongshen(zhanshi)
    if qin is None:
        return None
    if qin == "世":
        cands = [y for y in z["爻"] if y["世"]]
    else:
        cands = [y for y in z["爻"] if y["六亲"] == qin]
    if not cands:
        return {"卦": gua_name, "用神": qin, "判": None, "原因": "用神不上卦"}
    # 多爻同六亲：取旺者（「当择其旺者而用之」，增删卜易原话）
    scored = []
    for y in cands:
        sc, det = wangshuai(y, ZHI_WX[yue_zhi], ri_gan, ri_zhi)
        scored.append((sc, y, det))
    scored.sort(key=lambda x: -x[0])
    base, yaoo, det = scored[0]
    s = base
    # 动爻生克
    for y in z["爻"]:
        if not y["动"] or y["位"] == yaoo["位"]:
            continue
        if sheng(y["五行"], yaoo["五行"]):
            s += W["动生"]; det.append("动%s(位%d)生+%.1f" % (y["六亲"], y["位"], W["动生"]))
        elif ke(y["五行"], yaoo["五行"]):
            s += W["动克"]; det.append("动%s(位%d)克%.1f" % (y["六亲"], y["位"], W["动克"]))
    return {"卦": gua_name, "用神": qin, "用神位": yaoo["位"], "用神支": yaoo["支"],
            "分": round(s, 2), "判": "吉" if s > 0 else "凶", "明细": det}


if __name__ == "__main__":
    print("=== 自检：装卦 3 例对照原书 ===")
    for nm in ["乾为天", "天风姤", "地水师"]:
        z = zhuang(nm)
        print(" %s 宫%s(世%d) 六亲=%s" % (nm, z["宫"], z["世位"],
                                        [y["六亲"] + y["支"] for y in z["爻"]]))
    print()
    print("=== 自检：取用神 ===")
    for q in ["父近病", "求财", "弟被讼吉凶", "占乡试", "妹临产吉凶"]:
        print("  占%s → 用神 %s" % (q, qu_yongshen(q)))
