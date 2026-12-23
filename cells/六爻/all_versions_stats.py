# -*- coding: utf-8 -*-
"""三版断法的正确口径：混淆矩阵 + 准确率 + 平衡准确率。

## 修一个真 bug
前两版 `verify_ties.py` / `verify_v3.py` 算「平→吉」准确率时写的是：
    B = count( 判 ∈ {吉,平} 且 真值==吉 )
这**只数了真值为吉的那些**，漏掉「判凶且真凶」那一格。
等于把分母当分子用，**系统性压低准确率**。

正确：accuracy = (对吉判对 + 对凶判对) / 全部。

## 三版口径统一
每个版本都给：混淆矩阵、准确率、平衡准确率、多数类基线。
平衡准确率基线恒为 50%，不受类别不平衡影响，是这题唯一公平的刻度。
"""
import sys
import pathlib

sys.stdout.reconfigure(encoding="utf-8")
HERE = pathlib.Path(__file__).parent
sys.path.insert(0, str(HERE))
from duanfa_v3 import judge, CASES  # noqa: E402
import duanfa_v2  # noqa: E402
import duanfa  # noqa: E402


def preds_v3(ping):
    out = []
    for ben, bian, yue, rg, rz, zs, truth, txt in CASES:
        r, err, dong = judge(ben, bian, yue, rg, rz, zs)
        if r is None:
            continue
        p = r["判"]
        if p == "平":
            p = ping
        out.append((truth, p))
    return out


def preds_v2(ping):
    out = []
    for nm, yue, rg, rz, zs, truth, txt in duanfa_v2.CASES:
        r, err = duanfa_v2.judge(nm, yue, rg, rz, zs)
        if r is None:
            continue
        p = r["判"]
        if p == "平":
            p = ping
        out.append((truth, p))
    return out


def stats(pairs):
    tp = sum(1 for t, p in pairs if t == "吉" and p == "吉")
    fn = sum(1 for t, p in pairs if t == "吉" and p == "凶")
    fp = sum(1 for t, p in pairs if t == "凶" and p == "吉")
    tn = sum(1 for t, p in pairs if t == "凶" and p == "凶")
    n = tp + fn + fp + tn
    rj = tp / (tp + fn) if tp + fn else 0.0
    rx = tn / (tn + fp) if tn + fp else 0.0
    return {"n": n, "tp": tp, "fn": fn, "fp": fp, "tn": tn,
            "acc": (tp + tn) / n, "bal": (rj + rx) / 2, "rj": rj, "rx": rx}


def show(tag, s, base_acc):
    print("%-18s n=%-3d 吉召回%.2f 凶召回%.2f | 准确率 %5.1f%% (基线%5.1f%%) | **平衡准确率 %5.1f%%** (基线50.0%%)" % (
        tag, s["n"], s["rj"], s["rx"], 100 * s["acc"], 100 * base_acc, 100 * s["bal"]))
    print("                   混淆：真吉→判吉%2d 判凶%2d ｜ 真凶→判吉%2d 判凶%2d" % (
        s["tp"], s["fn"], s["fp"], s["tn"]))


print("=" * 78)
print("v2（计数，无动爻）")
p2 = preds_v2("吉")
ji = sum(1 for t, p in p2 if t == "吉"); xiong = sum(1 for t, p in p2 if t == "凶")
base2 = max(ji, xiong) / len(p2)
for ping in ("吉", "凶"):
    show("平→%s" % ping, stats(preds_v2(ping)), base2)
print("  真值分布：吉%d 凶%d" % (ji, xiong))

print()
print("=" * 78)
print("v3（计数＋动爻）")
p3 = preds_v3("吉")
ji3 = sum(1 for t, p in p3 if t == "吉"); xiong3 = sum(1 for t, p in p3 if t == "凶")
base3 = max(ji3, xiong3) / len(p3)
for ping in ("吉", "凶"):
    show("平→%s" % ping, stats(preds_v3(ping)), base3)
print("  真值分布：吉%d 凶%d" % (ji3, xiong3))

print()
print("=" * 78)
print("=== 与前两版报的错数对照 ===")
a2 = stats(preds_v2("吉"))
a3 = stats(preds_v3("吉"))
print("v2 旧报 平→吉 8/16=50.0%% -> 实为 %d/%d=%.1f%%" % (
    a2["tp"] + a2["tn"], a2["n"], 100 * a2["acc"]))
print("v3 旧报 平→吉 10/21=47.6%% -> 实为 %d/%d=%.1f%%" % (
    a3["tp"] + a3["tn"], a3["n"], 100 * a3["acc"]))
print("病因：漏计「判凶且真凶」那一格。")

print()
print("=" * 78)
print("=== 现在能说什么、不能说什么 ===")
s3 = stats(preds_v3("吉"))
import math
se_bal = math.sqrt(s3["rj"] * (1 - s3["rj"]) / (s3["tp"] + s3["fn"]) +
                   s3["rx"] * (1 - s3["rx"]) / (s3["tn"] + s3["fp"])) / 2
print("v3 平衡准确率 %.1f%%，二项标准误约 %.1f 个百分点 → 95%%区间 [%.1f%%, %.1f%%]" % (
    100 * s3["bal"], 100 * se_bal,
    100 * (s3["bal"] - 2 * se_bal), 100 * (s3["bal"] + 2 * se_bal)))
if s3["bal"] - 2 * se_bal <= 0.5 <= s3["bal"] + 2 * se_bal:
    print("区间含 50%% → **没有证据表明超过基线，也没有证据表明低于基线**。")
    print("这才是唯一站得住的话。n=%d 太小。" % s3["n"])
print()
print("另外：v1 的 43.8%% 是在**不同的样本子集**上算的（16 例，含 v3 里因用神不上卦被跳过的 2 例），")
print("与 v2/v3 的 21 例不可直接比较。**三版之间不能拉一张表比高低。**")
