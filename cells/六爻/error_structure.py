# -*- coding: utf-8 -*-
"""口径拆分 + 误差结构三张表。

## 第一件：口径拆开（托布 2026-12-02 指出）
n=75 是「开发集 21 + 冻结两轮 66」合并的。
**开发集我看过、改过判据，不具独立证据资格。**
合并后的区间既不是冻结集区间，也不是无偏估计。
→ 必须两行分开报，开发集只作过程留档。

## 第二件：误差结构（下一步该做的）
1. 哪类题错得多
2. 哪种用神取错
3. 哪种卦型平局多
这三张表不需要冻结集，不花钱，且是改判据的依据。
"""
import sys
import math
import pathlib
from collections import Counter, defaultdict

sys.stdout.reconfigure(encoding="utf-8")
HERE = pathlib.Path(__file__).parent
sys.path.insert(0, str(HERE))
from duanfa_v3 import judge  # noqa: E402
from after_tiebreak import DEV, evaluate  # noqa: E402
from abstain_by_cat import cat_of  # noqa: E402
import holdout_test  # noqa: E402
import holdout_round2  # noqa: E402


def collect(cases):
    """返回逐案记录：真值、破法后判断、是否平局、用神、题型、卦。"""
    out = []
    for row in cases:
        ben, bian, yue, rg, rz, zs, truth = row[:7]
        r, err, dong = judge(ben, bian, yue, rg, rz, zs)
        if r is None:
            out.append(dict(卦=ben, 题=zs, 类=cat_of(zs), 真=truth, 判=None,
                            kind=err, 用神=None, 动=tuple(dong)))
            continue
        if r["判"] == "平":
            from tiebreak_yield import tie_break
            v, why = tie_break(ben, bian, yue, rg, rz, zs)
            out.append(dict(卦=ben, 题=zs, 类=cat_of(zs), 真=truth, 判=v,
                            kind="平局破出", 用神=r["用神"], 动=tuple(dong)))
        else:
            out.append(dict(卦=ben, 题=zs, 类=cat_of(zs), 真=truth, 判=r["判"],
                            kind="直接判", 用神=r["用神"], 动=tuple(dong)))
    return out


def bal_of(recs):
    ps = [(x["真"], x["判"]) for x in recs if x["判"] in ("吉", "凶")]
    tp = sum(1 for t, p in ps if t == "吉" and p == "吉")
    fn = sum(1 for t, p in ps if t == "吉" and p == "凶")
    fp = sum(1 for t, p in ps if t == "凶" and p == "吉")
    tn = sum(1 for t, p in ps if t == "凶" and p == "凶")
    n = len(ps)
    rj = tp / (tp + fn) if tp + fn else 0
    rx = tn / (tn + fp) if tn + fp else 0
    bal = (rj + rx) / 2
    se = math.sqrt(rj * (1 - rj) / (tp + fn) + rx * (1 - rx) / (tn + fp)) / 2 if (tp + fn) and (tn + fp) else 0
    return dict(n=n, bal=bal, lo=bal - 2 * se, hi=bal + 2 * se, rj=rj, rx=rx,
                tp=tp, fn=fn, fp=fp, tn=tn)


dev = collect(DEV)
r1 = collect(holdout_test.HOLDOUT)
r2 = collect(holdout_round2.ROUND2)
frozen = r1 + r2

print("=" * 80)
print("一、口径拆开（这是正确的报法，不许合并）")
print("=" * 80)
for nm, recs in [("冻结集（干净）", frozen), ("  其中第一轮", r1), ("  其中第二轮", r2),
                 ("开发集（参考，不计入主张）", dev)]:
    b = bal_of(recs)
    print("%-24s n=%-3d 平衡准确率 %.3f  95%%区间 [%.3f, %.3f]  吉召回%.3f 凶召回%.3f" % (
        nm, b["n"], b["bal"], b["lo"], b["hi"], b["rj"], b["rx"]))
print()
print("**注意：上一版报的 n=75 / 0.534 是合并了开发集的数，作废。**")
print("**开发集不具独立证据资格，只能作为过程留档。**")

print()
print("=" * 80)
print("二、误差结构表 1：哪类题错得多（只统计有判断的）")
print("=" * 80)
print("%-12s %4s %4s %4s %6s" % ("题型", "总数", "判对", "判错", "正确率"))
bycat = defaultdict(lambda: [0, 0, 0])
for x in frozen:
    if x["判"] not in ("吉", "凶"):
        continue
    c = bycat[x["类"]]
    c[0] += 1
    if x["判"] == x["真"]:
        c[1] += 1
    else:
        c[2] += 1
for cat in sorted(bycat, key=lambda c: -bycat[c][0]):
    n, ok, bad = bycat[cat]
    print("%-12s %4d %4d %4d %5.1f%%" % (cat, n, ok, bad, 100.0 * ok / n))

print()
print("=" * 80)
print("三、误差结构表 2：哪种用神取错（用神 × 正确率）")
print("=" * 80)
byys = defaultdict(lambda: [0, 0, 0])
for x in frozen:
    if x["判"] not in ("吉", "凶"):
        continue
    k = x["用神"] or "?"
    c = byys[k]
    c[0] += 1
    if x["判"] == x["真"]:
        c[1] += 1
    else:
        c[2] += 1
print("%-8s %4s %4s %4s %6s" % ("用神", "总数", "判对", "判错", "正确率"))
for k in sorted(byys, key=lambda c: -byys[c][0]):
    n, ok, bad = byys[k]
    print("%-8s %4d %4d %4d %5.1f%%" % (k, n, ok, bad, 100.0 * ok / n))

print()
print("=" * 80)
print("四、误差结构表 3：哪种卦型平局多")
print("=" * 80)
byg = defaultdict(lambda: [0, 0])
for x in frozen:
    c = byg[x["卦"]]
    c[0] += 1
    if x["kind"] == "平局破出":
        c[1] += 1
print("%-10s %4s %4s %8s" % ("本卦", "总数", "平局", "平局率"))
for g in sorted(byg, key=lambda c: -byg[c][1] / byg[c][0]):
    n, t = byg[g]
    if t == 0:
        continue
    print("%-10s %4d %4d %7.1f%%" % (g, n, t, 100.0 * t / n))

print()
print("=" * 80)
print("五、动爻数与平局的关系")
print("=" * 80)
byd = defaultdict(lambda: [0, 0])
for x in frozen:
    k = len(x["动"])
    byd[k][0] += 1
    if x["kind"] == "平局破出":
        byd[k][1] += 1
print("%-8s %4s %4s %8s" % ("动爻数", "总数", "平局", "平局率"))
for k in sorted(byd):
    n, t = byd[k]
    print("%-8d %4d %4d %7.1f%%" % (k, n, t, 100.0 * t / n if n else 0))
