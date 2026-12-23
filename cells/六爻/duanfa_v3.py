# -*- coding: utf-8 -*-
"""六爻断法 v3：补上动爻。

## 与 v1/v2 的唯一差别
动爻不再靠原文「动」字抽，改为**由本卦、变卦名反推**（`dongyao.py`，已验证：
乾为天→风天小畜推出第4爻，书里正是「卦中午火发动」，第4爻即官鬼午火）。

拿到动爻后：
  - 动爻生用神 → 加生扶
  - 动爻克用神 → 加克伤
  - 用神自身动 → 看化出之爻（回头生／回头克）

## 判据仍用计数，不用加法权重（v1 的教训）
"""
import sys
import pathlib

sys.stdout.reconfigure(encoding="utf-8")
HERE = pathlib.Path(__file__).parent
sys.path.insert(0, str(HERE))
from duanfa import zhuang, qu_yongshen, sheng, ke, ZHI, ZHI_WX, GUA  # noqa: E402
from dongyao import dong_from  # noqa: E402

# (本卦, 变卦 或 None, 月建, 日干, 日支, 占事, 真值, 原文结果)
CASES = [
    ("乾为天", "风天小畜", "辰", "戊", "申", "父近病", "吉", "果于丑日起床"),
    ("泽地萃", "天火同人", "卯", "戊", "寅", "父官事已拟重罪", "凶", "果至重刑"),
    ("水火既济", "泽火革", "辰", "丙", "申", "弟癌症业已临危", "吉", "名医救活"),
    ("火天大有", None, "寅", "庚", "戌", "求财", "吉", "果于甲寅得之"),
    ("山风蛊", "山水蒙", "酉", "丙", "寅", "谒贵", "吉", "果得见于丙子日"),
    ("艮为山", "山雷颐", "寅", "丙", "申", "官之升迁", "吉", "果于三月升任"),
    ("泽水困", "雷风恒", "午", "丁", "未", "弟被讼吉凶", "凶", "下狱至申年重刑"),
    ("艮为山", "地火明夷", "寅", "丁", "酉", "开铺面", "凶", "八月伙计盗尽"),
    ("火地晋", None, "午", "戊", "辰", "妹临产吉凶", "吉", "母子平安"),
    ("天山遁", "天风姤", "申", "戊", "午", "病", "凶", "卒于亥月"),
    ("水雷屯", "震为雷", "申", "甲", "辰", "兄病", "吉", "沉疴复起"),
    ("地火明夷", "雷山小过", "申", "丙", "子", "出门", "凶", "女死辰日"),
    ("离为火", "火山旅", "未", "丁", "巳", "已悔婚还可成否", "吉", "仍成婚"),
    ("风雷益", None, "巳", "戊", "戌", "财", "吉", "本日辰得财"),
    ("雷风恒", "雷地豫", "午", "丙", "辰", "出外经商", "吉", "中途发财"),
    ("坤为地", None, "酉", "乙", "未", "子久出不归", "吉", "得意而归"),
    ("风火家人", "离为火", "寅", "庚", "申", "子痘症", "凶", "死于寅日寅时"),
    ("风水涣", "坎为水", "丑", "丁", "酉", "父出外一载无音", "吉", "得意而回"),
    ("离为火", "坎为水", "午", "丙", "寅", "主病", "凶", "卒于九月丁亥日"),
    ("风火家人", "山火贲", "辰", "乙", "卯", "求财", "凶", "后果全无"),
    ("山火贲", None, "卯", "壬", "辰", "候文书何日得", "吉", "果得于甲午日"),
    ("地雷复", "山泽损", "卯", "丙", "辰", "父病", "凶", "果绝于亥月"),
    ("水泽节", "水天需", "戌", "癸", "亥", "本年冬今得关差否", "吉", "果得于丑日"),
]


def judge(ben, bian, yue, rg, rz, zs):
    z = zhuang(ben)
    if z is None:
        return None, "本卦未识", []
    dong = []
    if bian:
        d, err = dong_from(ben, bian)
        if d is None:
            return None, err, []
        dong = d
    qin = qu_yongshen(zs)
    if qin is None:
        return None, "用神取不到", dong
    cands = [y for y in z["爻"] if (y["世"] if qin == "世" else y["六亲"] == qin)]
    if not cands:
        return None, "用神不上卦", dong

    best = None
    for y in cands:
        sup, hurt, det = [], [], []
        yw, mw, rw = y["五行"], ZHI_WX[yue], ZHI_WX[rz]
        if yw == mw:
            sup.append("临月"); det.append("临月")
        elif sheng(mw, yw):
            sup.append("月生"); det.append("月生")
        elif ke(mw, yw):
            hurt.append("月克"); det.append("月克")
        if sheng(rw, yw):
            sup.append("日生"); det.append("日生")
        elif ke(rw, yw):
            hurt.append("日克"); det.append("日克")
        if (ZHI.index(y["支"]) - ZHI.index(rz)) % 6 == 0:
            hurt.append("日冲"); det.append("日冲")
        # 动爻生克（跳过用神自身）
        for dy in z["爻"]:
            if dy["位"] not in dong or dy["位"] == y["位"]:
                continue
            if sheng(dy["五行"], yw):
                sup.append("动生"); det.append("动%d生" % dy["位"])
            elif ke(dy["五行"], yw):
                hurt.append("动克"); det.append("动%d克" % dy["位"])
        key = len(sup) - len(hurt)
        if best is None or key > best[0]:
            best = (key, y, sup, hurt, det)
    key, y, sup, hurt, det = best
    v = "吉" if key > 0 else ("凶" if key < 0 else "平")
    return {"判": v, "用神": qin, "支": y["支"], "生扶": len(sup),
            "克伤": len(hurt), "明细": det}, None, dong


hit = wrong = tie = 0
skip = []
for ben, bian, yue, rg, rz, zs, truth, txt in CASES:
    r, err, dong = judge(ben, bian, yue, rg, rz, zs)
    if r is None:
        skip.append((ben + "/" + zs, err)); continue
    v = r["判"]
    if v == "平":
        tie += 1; mark = "~"
    else:
        ok = v == truth
        hit += ok; wrong += (not ok)
        mark = "✓" if ok else "✗"
    print("%s %s月%s%s日 占%-14s 动%-9s 用神%-3s 支%s 生%d 克%d 判%s 真%s" % (
        mark, yue, rg, rz, zs[:14], str(dong), r["用神"], r["支"],
        r["生扶"], r["克伤"], v, truth))

n = hit + wrong
ji = sum(1 for c in CASES if c[6] == "吉")
xiong = sum(1 for c in CASES if c[6] == "凶")
print()
print("=== 结果（v3 补动爻）===")
print("有效 %d 例（另有 %d 例判平）" % (n, tie))
print("命中 %d = %.1f%%" % (hit, 100.0 * hit / n if n else 0))
print("多数类基线 %d/%d = %.1f%%" % (max(ji, xiong), len(CASES),
                                    100.0 * max(ji, xiong) / len(CASES)))
print("跳过 %d：%s" % (len(skip), skip))
print()
print("=== 与 v1/v2 对比 ===")
print("v1 加法权重  7/16 = 43.8%")
print("v2 计数(原报) 7/11 = 63.6%  逼成判决 8/16=50.0% 或 4/16=25.0%")
print("v3 计数+动爻  %d/%d = %.1f%%" % (hit, n, 100.0 * hit / n if n else 0))
