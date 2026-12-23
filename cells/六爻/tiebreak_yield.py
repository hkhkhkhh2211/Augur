# -*- coding: utf-8 -*-
"""平局破法 —— 先写死，再做产量预演。

## 破法（写在这一行，先于结果）
**平局（生扶数 == 克伤数）时：用神「有根」则判吉，无根则判凶。**
「有根」定义：用神五行临月建，或用神地支临日辰。
依据：《增删卜易》「旺相者冲之不散，休囚者冲之则散」——有根能任克，无根受克即伤。

## 为什么这条可辩护
它不是在两可之间挑好看的：**有根的用神承受同样的克伤仍然不倒，无根的一克就伤**。
这是书里明写的旺衰差别，不是我发明的。

## 本脚本用途
**只做产量预演（yield rehearsal）**：拿已判过的开发集与两轮冻结集按新破法重算，
看「合格样本占比」能从多少提到多少。
**预演不产生能力结论**——冻结集的分数已经跑完并留档，预演只算产量，不重判分数。
"""
import sys
import pathlib

sys.stdout.reconfigure(encoding="utf-8")
HERE = pathlib.Path(__file__).parent
sys.path.insert(0, str(HERE))
from duanfa_v3 import judge  # noqa: E402
from duanfa import zhuang, qu_yongshen, sheng, ke, ZHI, ZHI_WX  # noqa: E402
import holdout_test  # noqa: E402
import holdout_round2  # noqa: E402


def tie_break(ben, bian, yue, rg, rz, zs):
    """平局破法：用神有根→吉，无根→凶。返回 ('吉'|'凶'|None, 说明)。"""
    z = zhuang(ben)
    if z is None:
        cand = [k for k in __import__("duanfa").GUA if k.endswith(ben)]
        if len(cand) == 1:
            z = zhuang(cand[0])
        if z is None:
            return None, "本卦未识"
    qin = qu_yongshen(zs)
    if qin is None:
        return None, "用神取不到"
    if qin == "世":
        cands = [y for y in z["爻"] if y["世"]]
    else:
        cands = [y for y in z["爻"] if y["六亲"] == qin]
    if not cands:
        return None, "用神不上卦"
    mw, rw = ZHI_WX[yue], ZHI_WX[rz]
    # 取生扶最多的那爻（与引擎一致）
    best = None
    for y in cands:
        yw = y["五行"]
        sup = sum([yw == mw, sheng(mw, yw), sheng(rw, yw)])
        hurt = sum([ke(mw, yw), ke(rw, yw), (ZHI.index(y["支"]) - ZHI.index(rz)) % 6 == 0])
        key = sup - hurt
        if best is None or key > best[0]:
            best = (key, y, sup, hurt)
    key, y, sup, hurt = best
    if key != 0:
        return ("吉" if key > 0 else "凶"), "非平局"
    # 平局：判有根
    rooted = (y["五行"] == mw) or (y["支"] == rz)
    return ("吉" if rooted else "凶"), ("有根" if rooted else "无根")


def yield_of(name, cases):
    total = len(cases)
    old_q = new_q = 0
    flipped = []
    for ben, bian, yue, rg, rz, zs, truth, txt in cases:
        r, err, dong = judge(ben, bian, yue, rg, rz, zs)
        if r is not None and r["判"] != "平":
            old_q += 1
            new_q += 1
            continue
        if r is None:
            continue          # 真给不出／仪器误差，破法也救不回
        # 原来是平局
        v, why = tie_break(ben, bian, yue, rg, rz, zs)
        if v is not None:
            new_q += 1
            flipped.append((zs, v, truth, why, v == truth))
    print("%-12s 总%3d ｜ 原合格 %2d（%.0f%%）→ 新合格 %2d（%.0f%%）"
          % (name, total, old_q, 100.0 * old_q / total, new_q, 100.0 * new_q / total))
    if flipped:
        right = sum(1 for f in flipped if f[4])
        print("             平局破出 %d 条，其中判对 %d 条（%.0f%%）" % (
            len(flipped), right, 100.0 * right / len(flipped)))
        for zs, v, truth, why, ok in flipped:
            print("               %s %s %s 判%s 真%s %s" % (
                "✓" if ok else "✗", zs[:14].ljust(14), why, v, truth, ""))
    return old_q, new_q, total


print("=" * 74)
print("产量预演：平局破法（有根判吉／无根判凶）能救回多少合格样本")
print("=" * 74)
print()
yield_of("开发集(21例)", [
    ("乾为天", "风天小畜", "辰", "戊", "申", "父近病", "吉", ""),
    ("泽地萃", "天火同人", "卯", "戊", "寅", "父官事已拟重罪", "凶", ""),
    ("水火既济", "泽火革", "辰", "丙", "申", "弟癌症业已临危", "吉", ""),
    ("火天大有", None, "寅", "庚", "戌", "求财", "吉", ""),
    ("山风蛊", "山水蒙", "酉", "丙", "寅", "谒贵", "吉", ""),
    ("艮为山", "山雷颐", "寅", "丙", "申", "官之升迁", "吉", ""),
    ("泽水困", "雷风恒", "午", "丁", "未", "弟被讼吉凶", "凶", ""),
    ("艮为山", "地火明夷", "寅", "丁", "酉", "开铺面", "凶", ""),
    ("火地晋", None, "午", "戊", "辰", "妹临产吉凶", "吉", ""),
    ("天山遁", "天风姤", "申", "戊", "午", "病", "凶", ""),
    ("水雷屯", "震为雷", "申", "甲", "辰", "兄病", "吉", ""),
    ("地火明夷", "雷山小过", "申", "丙", "子", "出门", "凶", ""),
    ("离为火", "火山旅", "未", "丁", "巳", "已悔婚还可成否", "吉", ""),
    ("风雷益", None, "巳", "戊", "戌", "财", "吉", ""),
    ("雷风恒", "雷地豫", "午", "丙", "辰", "出外经商", "吉", ""),
    ("坤为地", None, "酉", "乙", "未", "子久出不归", "吉", ""),
    ("风火家人", "离为火", "寅", "庚", "申", "子痘症", "凶", ""),
    ("风水涣", "坎为水", "丑", "丁", "酉", "父出外一载无音", "吉", ""),
    ("离为火", "坎为水", "午", "丙", "寅", "主病", "凶", ""),
    ("风火家人", "山火贲", "辰", "乙", "卯", "求财", "凶", ""),
    ("地雷复", "山泽损", "卯", "丙", "辰", "父病", "凶", ""),
])
print()
yield_of("冻结第一轮", holdout_test.HOLDOUT)
print()
yield_of("冻结第二轮", holdout_round2.ROUND2)
print()
print("=" * 74)
print("=== 读法 ===")
print("· 这只是「产量」：破法能把多少弃权变成有判断。")
print("· 它同时印出破法的**判对率**——若接近 50%，说明破法本身没带来信号，只是强行出声。")
print("· 冻结集的正式分数已跑完留档，本文不改那两轮的判定。")
