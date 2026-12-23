# -*- coding: utf-8 -*-
"""六爻断法 v2：不做加法权重，改「生扶数 vs 克伤数」的计数比较。

## 为什么改
v1 用的权重（临月+2、月克-2…）是我拍的，书里没有这条量化口径。
书上说的是「旺相则吉」，是定性判断。硬转成加总分数，等于在测我的权重而不是测书。

v2 换成书上更贴的说法：数一数用神受几处生扶、受几处克伤。
  - 有生扶 → 吉；纯受克 → 凶
仍只用月建＋日辰，不用动爻。

## 判据（写死，不从数据算）
SUPPORT 判据三条：临月建 / 月建生 / 日辰生
HURT    判据三条：月建克 / 日辰克 / 日辰冲
判：support > hurt → 吉；support < hurt → 凶；相等 → 平（单列，不算命中也不算错）
"""
import sys
import pathlib

sys.stdout.reconfigure(encoding="utf-8")
HERE = pathlib.Path(__file__).parent
sys.path.insert(0, str(HERE))
from duanfa import zhuang, qu_yongshen, sheng, ke, ZHI, ZHI_WX  # noqa: E402

CASES = [
    ("乾为天", "辰", "戊", "申", "父近病", "吉", "果于丑日起床"),
    ("泽地萃", "卯", "戊", "寅", "父官事已拟重罪", "凶", "果至重刑"),
    ("水火既济", "辰", "丙", "申", "弟癌症业已临危", "吉", "临危有救，遇名医救活"),
    ("火天大有", "寅", "庚", "戌", "求财", "吉", "果于甲寅得之"),
    ("山风蛊", "酉", "丙", "寅", "谒贵", "吉", "果得见于丙子日"),
    ("艮为山", "寅", "丙", "申", "官之升迁", "吉", "果于三月升任云南太守"),
    ("泽水困", "午", "丁", "未", "弟被讼吉凶", "凶", "果于本年下狱至申年而重刑"),
    ("艮为山", "寅", "丁", "酉", "开铺面", "凶", "果于六月疾至八月伙计盗尽"),
    ("火地晋", "午", "戊", "辰", "妹临产吉凶", "吉", "母子平安"),
    ("天山遁", "申", "戊", "午", "病", "凶", "卒于亥月"),
    ("水雷屯", "申", "甲", "辰", "兄病", "吉", "至戊申日沉疴复起"),
    ("地火明夷", "申", "丙", "子", "出门", "凶", "女死辰日，此人未去"),
    ("离为火", "未", "丁", "巳", "已悔婚还可成否", "吉", "果于次年三月仍成婚"),
    ("风雷益", "巳", "戊", "戌", "财", "吉", "本日辰得财"),
    ("雷风恒", "午", "丙", "辰", "出外经商贸易财如何", "吉", "中途发财"),
    ("坤为地", "酉", "乙", "未", "子久出不归生死如何", "吉", "得意而归"),
    ("风火家人", "寅", "庚", "申", "子痘症", "凶", "后死于寅日寅时"),
    ("风水涣", "丑", "丁", "酉", "父出外一载无音", "吉", "果于二月得意而回"),
    ("离为火", "午", "丙", "寅", "主病", "凶", "果卒于九月丁亥日"),
    ("风火家人", "辰", "乙", "卯", "求财", "凶", "后果全无"),
    ("山火贲", "卯", "壬", "辰", "候文书何日得", "吉", "果得于甲午日"),
    ("地雷复", "卯", "丙", "辰", "父病", "凶", "果绝于亥月"),
    ("水泽节", "戌", "癸", "亥", "本年冬今得关差否", "吉", "果得于丑日"),
]


def judge(nm, yue, rg, rz, zs):
    z = zhuang(nm)
    if z is None:
        return None, "卦名未识"
    qin = qu_yongshen(zs)
    if qin is None:
        return None, "用神取不到"
    cands = [y for y in z["爻"] if (y["世"] if qin == "世" else y["六亲"] == qin)]
    if not cands:
        return None, "用神不上卦"
    # 多爻同六亲：取生扶最多者（「择其旺者而用之」）
    best = None
    for y in cands:
        sup, hurt, det = [], [], []
        yw, mw = y["五行"], ZHI_WX[yue]
        rw = ZHI_WX[rz]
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
        key = len(sup) - len(hurt)
        if best is None or key > best[0]:
            best = (key, y, sup, hurt, det)
    key, y, sup, hurt, det = best
    verdict = "吉" if key > 0 else ("凶" if key < 0 else "平")
    return {"判": verdict, "用神": qin, "支": y["支"], "生扶": len(sup),
            "克伤": len(hurt), "明细": det}, None


hit = wrong = tie = 0
skip = []
for nm, yue, rg, rz, zs, truth, txt in CASES:
    r, err = judge(nm, yue, rg, rz, zs)
    if r is None:
        skip.append((nm + "/" + zs, err))
        continue
    v = r["判"]
    if v == "平":
        tie += 1
        mark = "~"
    else:
        ok = v == truth
        hit += ok
        wrong += (not ok)
        mark = "✓" if ok else "✗"
    print("%s %s月%s%s日 占%-14s 用神%-3s 支%s 生扶%d 克伤%d 判%s 真%s %s" % (
        mark, yue, rg, rz, zs[:14], r["用神"], r["支"], r["生扶"], r["克伤"],
        v, truth, txt[:16]))

n = hit + wrong
print()
print("=== 结果 ===")
print("有效 %d 例（另有 %d 例判平，不计入）" % (n, tie))
print("命中 %d，准确率 %.1f%%" % (hit, 100.0 * hit / n if n else 0))
print("二分类随机基线 50.0%%｜多数类基线 60.9%%")
if skip:
    print("跳过：%s" % skip)
print()
print("=== 与 v1 对比 ===")
print("v1（加法权重）：7/16 = 43.8%")
print("v2（计数比较）：%d/%d = %.1f%%" % (hit, n, 100.0 * hit / n if n else 0))
