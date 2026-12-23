# -*- coding: utf-8 -*-
"""更正：2×2 表必须用同一个「弃权」定义。

## 我上一版错在哪
我对托布说：「婚姻最敢说（弃权 20%）最不准（33.3%），出行最沉默（弃权 71.4%）最准（83.3%）」。
**这两个数来自两张表，弃权定义不同：**
  - 20% / 71.4% 来自 `abstain_by_cat.py` —— **平局算弃权**
  - 33.3% / 83.3% 来自 `error_structure.py` —— **平局已被破法强行判掉，不算弃权**
把两把尺子的数拼进一句话，**同一类题的分母在左右两边不是同一个**。
这正是「分母变了要写清楚」那条的复发。

## 本脚本只用一把尺子
**定义（唯一）：**
  - 出声 = 引擎直接给出吉/凶（非平局、非给不出、非仪器误差）
  - 弃权 = 平局 ＋ 用神不上卦 ＋ 卦名未识
  - 正确率 = **只在这批「出声」样本上算**，分母 = 出声数
两者来自同一批样本、同一个分母族，可以比。
"""
import sys
import pathlib
from collections import defaultdict

sys.stdout.reconfigure(encoding="utf-8")
HERE = pathlib.Path(__file__).parent
sys.path.insert(0, str(HERE))
from duanfa_v3 import judge  # noqa: E402
from abstain_by_cat import cat_of  # noqa: E402
import holdout_test  # noqa: E402
import holdout_round2  # noqa: E402

FROZEN = holdout_test.HOLDOUT + holdout_round2.ROUND2

cat = defaultdict(lambda: {"总": 0, "出声": 0, "平局": 0, "给不出": 0, "对": 0, "错": 0})
for row in FROZEN:
    ben, bian, yue, rg, rz, zs, truth = row[:7]
    c = cat[cat_of(zs)]
    c["总"] += 1
    r, err, dong = judge(ben, bian, yue, rg, rz, zs)
    if r is None:
        c["给不出"] += 1
        continue
    if r["判"] == "平":
        c["平局"] += 1
        continue
    c["出声"] += 1
    if r["判"] == truth:
        c["对"] += 1
    else:
        c["错"] += 1

rows = []
for k, c in cat.items():
    ab = c["平局"] + c["给不出"]
    rows.append({
        "类": k, "总": c["总"], "出声": c["出声"],
        "弃权": ab, "弃权率": ab / c["总"],
        "平局率": c["平局"] / c["总"],
        "正确率": (c["对"] / c["出声"]) if c["出声"] else None,
    })
rows.sort(key=lambda r: r["弃权率"])

print("=" * 86)
print("2×2 表（唯一尺子：弃权=平局+给不出；正确率分母=出声数）")
print("=" * 86)
print("%-10s %4s %8s %7s %6s %10s %s" % (
    "题型", "总数", "弃权率", "其中平局", "出声", "出声后正确率", "可信度"))
print("-" * 86)
for r in rows:
    acc = "%.1f%%" % (100 * r["正确率"]) if r["正确率"] is not None else "—"
    tag = "仅观察" if r["出声"] < 5 else ("样本偏小" if r["出声"] < 10 else "")
    print("%-10s %4d %7.1f%% %7.1f%% %6d %9s  %s" % (
        r["类"], r["总"], 100 * r["弃权率"], 100 * r["平局率"], r["出声"], acc, tag))

print()
print("=" * 86)
print("秩相关（同一把尺子）")
print("=" * 86)


def rank(vals):
    s = sorted(range(len(vals)), key=lambda i: vals[i])
    rk = [0] * len(vals)
    for pos, i in enumerate(s):
        rk[i] = pos + 1
    return rk


valid = [r for r in rows if r["正确率"] is not None]
a = rank([r["弃权率"] for r in valid])
b = rank([r["正确率"] for r in valid])
n = len(valid)
mean = (n + 1) / 2
num = sum((a[i] - mean) * (b[i] - mean) for i in range(n))
den = (sum((x - mean) ** 2 for x in a) * sum((x - mean) ** 2 for x in b)) ** 0.5
rho = num / den if den else 0
print("  k=%d 个题型，Spearman rho = %+.3f" % (n, rho))
print("  解读：rho>0 表示「弃权率越高的类，出声后越准」；rho<0 表示相反。")
print()
print("  按弃权率从低到高：")
for r in valid:
    print("    %-10s 弃权%6.1f%%  出声%2d  正确率%6.1f%%" % (
        r["类"], 100 * r["弃权率"], r["出声"], 100 * r["正确率"]))

print()
print("=" * 86)
print("可以说 / 不可以说")
print("=" * 86)
print("· k=6 个类、每类出声 2–19 例，**这个秩相关只是趋势提示，不构成推断**。")
print("· 无论 rho 正负，**方向断言都不成立**：样本太小。")
print("· **能说的只有描述**：哪一类出声多、哪一类出声少、出声的里头对了几条。")
print()
print("**我上一版对托布说的「婚姻最敢说最不准、出行最沉默最准」——撤回。**")
print("那是两把尺子的数拼成的一句话。以下是用同一把尺子重算的结果。")
