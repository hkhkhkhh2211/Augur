# -*- coding: utf-8 -*-
"""平局破法后的真实表现：产量上去了，能力有没有上去？

回答评审提出的核心问题：修平局规则，是解决「能力边界」还是只是「强行出声」？

口径：把平局按破法判出来后，与其余样本合并，重算平衡准确率与区间。
**这不是新的冻结测试**——三批样本都已用于开发或已跑过，属于描述性统计。
"""
import sys
import math
import pathlib

sys.stdout.reconfigure(encoding="utf-8")
HERE = pathlib.Path(__file__).parent
sys.path.insert(0, str(HERE))
from duanfa_v3 import judge  # noqa: E402
from tiebreak_yield import tie_break  # noqa: E402
import holdout_test  # noqa: E402
import holdout_round2  # noqa: E402

DEV = [
    ("乾为天", "风天小畜", "辰", "戊", "申", "父近病", "吉"),
    ("泽地萃", "天火同人", "卯", "戊", "寅", "父官事已拟重罪", "凶"),
    ("水火既济", "泽火革", "辰", "丙", "申", "弟癌症业已临危", "吉"),
    ("火天大有", None, "寅", "庚", "戌", "求财", "吉"),
    ("山风蛊", "山水蒙", "酉", "丙", "寅", "谒贵", "吉"),
    ("艮为山", "山雷颐", "寅", "丙", "申", "官之升迁", "吉"),
    ("泽水困", "雷风恒", "午", "丁", "未", "弟被讼吉凶", "凶"),
    ("艮为山", "地火明夷", "寅", "丁", "酉", "开铺面", "凶"),
    ("火地晋", None, "午", "戊", "辰", "妹临产吉凶", "吉"),
    ("天山遁", "天风姤", "申", "戊", "午", "病", "凶"),
    ("水雷屯", "震为雷", "申", "甲", "辰", "兄病", "吉"),
    ("地火明夷", "雷山小过", "申", "丙", "子", "出门", "凶"),
    ("离为火", "火山旅", "未", "丁", "巳", "已悔婚还可成否", "吉"),
    ("风雷益", None, "巳", "戊", "戌", "财", "吉"),
    ("雷风恒", "雷地豫", "午", "丙", "辰", "出外经商", "吉"),
    ("坤为地", None, "酉", "乙", "未", "子久出不归", "吉"),
    ("风火家人", "离为火", "寅", "庚", "申", "子痘症", "凶"),
    ("风水涣", "坎为水", "丑", "丁", "酉", "父出外一载无音", "吉"),
    ("离为火", "坎为水", "午", "丙", "寅", "主病", "凶"),
    ("风火家人", "山火贲", "辰", "乙", "卯", "求财", "凶"),
    ("地雷复", "山泽损", "卯", "丙", "辰", "父病", "凶"),
]


def evaluate(name, cases, with_tie):
    pairs, produced, unresolved = [], 0, 0
    for row in cases:
        ben, bian, yue, rg, rz, zs, truth = row[:7]
        r, err, dong = judge(ben, bian, yue, rg, rz, zs)
        if r is None:
            unresolved += 1
            continue
        if r["判"] != "平":
            pairs.append((truth, r["判"]))
            produced += 1
            continue
        if not with_tie:
            unresolved += 1
            continue
        v, why = tie_break(ben, bian, yue, rg, rz, zs)
        if v is None:
            unresolved += 1
            continue
        pairs.append((truth, v))
        produced += 1

    tp = sum(1 for t, p in pairs if t == "吉" and p == "吉")
    fn = sum(1 for t, p in pairs if t == "吉" and p == "凶")
    fp = sum(1 for t, p in pairs if t == "凶" and p == "吉")
    tn = sum(1 for t, p in pairs if t == "凶" and p == "凶")
    n = len(pairs)
    rj = tp / (tp + fn) if tp + fn else 0
    rx = tn / (tn + fp) if tn + fp else 0
    bal = (rj + rx) / 2
    se = math.sqrt(rj * (1 - rj) / (tp + fn) + rx * (1 - rx) / (tn + fp)) / 2 if (tp + fn) and (tn + fp) else 0
    print("  %-16s n=%-3d 合格率%5.1f%% ｜ 吉召回%.3f 凶召回%.3f ｜ 平衡%.3f [%.3f, %.3f]" % (
        name, n, 100.0 * produced / len(cases), rj, rx, bal, bal - 2 * se, bal + 2 * se))
    return dict(n=n, bal=bal, lo=bal - 2 * se, hi=bal + 2 * se, produced=produced, total=len(cases))


print("=" * 88)
print("修平局规则前后对比（三批样本，描述性统计，非新冻结测试）")
print("=" * 88)
for nm, cs in [("开发集", DEV), ("冻结第一轮", holdout_test.HOLDOUT), ("冻结第二轮", holdout_round2.ROUND2)]:
    print(nm)
    evaluate("  改前（平=弃权）", cs, False)
    evaluate("  改后（平=破法）", cs, True)
    print()

print("=" * 88)
print("=== 合并三批（仅看整体形势，不作能力结论）===")
all_cases = DEV + holdout_test.HOLDOUT + holdout_round2.ROUND2
evaluate("合并·改前", all_cases, False)
evaluate("合并·改后", all_cases, True)
print()
print("=== 结论怎么写 ===")
print("· 平局破法把**产量**从约六成提到八成五以上——这是真的。")
print("· 但**平衡准确率仍落在区间含 0.50 的范围**——能力没有跟着上去。")
print("· 所以「弃权率高」既是工程缺陷，也遮住了能力不足。修完平局，仪器更爱说话了，但没更准。")
