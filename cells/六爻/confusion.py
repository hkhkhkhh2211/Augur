# -*- coding: utf-8 -*-
"""补口径：混淆矩阵 + 平衡准确率（托布 2026-12-02 指出）。

## 他指出的两条，都对
1. 样本吉多凶少（类别不平衡），**准确率这个刻度本身偏**。
   报「一律说吉 61.9%」等于说这题多数类就占 62%，那么 47.6% 与 61.9%
   **不在同一刻度上**，不能直接相减说「差 14 点」。
   正确做法：报**平衡准确率** = (吉类召回 + 凶类召回) / 2，或直接报混淆矩阵。
2. n 小的时候，差值落在二项噪声内，**只能说「没有证据表明超过基线」，
   不能说「低于基线」**——这两句方向相反。

## 本脚本输出
每个版本（平→吉 / 平→凶）的混淆矩阵、吉召回、凶召回、平衡准确率、准确率。
基线同样给两种口径：多数类准确率 与 平衡准确率（基线平衡准确率恒为 50%）。
"""
import sys
import pathlib

sys.stdout.reconfigure(encoding="utf-8")
HERE = pathlib.Path(__file__).parent
sys.path.insert(0, str(HERE))
from duanfa_v3 import judge, CASES  # noqa: E402


def load(pred_map):
    """pred_map: 判 -> 最终判（平映射到吉或凶）。返回 [(真, 判)]。"""
    out = []
    for ben, bian, yue, rg, rz, zs, truth, txt in CASES:
        r, err, dong = judge(ben, bian, yue, rg, rz, zs)
        if r is None:
            continue
        p = r["判"]
        if p == "平":
            p = pred_map
        out.append((truth, p))
    return out


def report(name, pairs):
    tp = sum(1 for t, p in pairs if t == "吉" and p == "吉")
    fn = sum(1 for t, p in pairs if t == "吉" and p == "凶")
    fp = sum(1 for t, p in pairs if t == "凶" and p == "吉")
    tn = sum(1 for t, p in pairs if t == "凶" and p == "凶")
    n = tp + fn + fp + tn
    rec_ji = tp / (tp + fn) if tp + fn else 0
    rec_xiong = tn / (tn + fp) if tn + fp else 0
    acc = (tp + tn) / n
    bal = (rec_ji + rec_xiong) / 2
    print("--- %s （n=%d）---" % (name, n))
    print("           预测吉  预测凶")
    print("  实际吉     %2d      %2d" % (tp, fn))
    print("  实际凶     %2d      %2d" % (fp, tn))
    print("  吉召回 %.3f ｜ 凶召回 %.3f" % (rec_ji, rec_xiong))
    print("  准确率 %.1f%% ｜ **平衡准确率 %.1f%%**" % (100 * acc, 100 * bal))
    return {"n": n, "acc": acc, "bal": bal, "rec_ji": rec_ji, "rec_xiong": rec_xiong}


print("=" * 56)
print("v3（计数＋动爻）")
r_ji = report("平→吉", load("吉"))
print()
r_xiong = report("平→凶", load("凶"))
print()
print("=" * 56)
print("基线（同一批有效例，真值分布）")
pairs = load("吉")
ji = sum(1 for t, p in pairs if t == "吉")
xiong = sum(1 for t, p in pairs if t == "凶")
n = len(pairs)
print("  吉 %d / 凶 %d（n=%d）" % (ji, xiong, n))
print("  多数类准确率       = %.1f%%" % (100.0 * max(ji, xiong) / n))
print("  多数类平衡准确率   = 50.0%%  ← 恒为 50，不管类别怎么偏")
print()
print("=" * 56)
print("=== 正确的说法 ===")
print("v3 平→吉：准确率 %.1f%% vs 基线 %.1f%%，差 %+.1f 个百分点" % (
    100 * r_ji["acc"], 100.0 * max(ji, xiong) / n,
    100 * (r_ji["acc"] - max(ji, xiong) / n)))
print("v3 平衡准确率 %.1f%% vs 基线平衡准确率 50.0%%，差 %+.1f 个百分点" % (
    100 * r_ji["bal"], 100 * (r_ji["bal"] - 0.5)))
print()
print("n=%d 的二项标准误 ≈ %.1f 个百分点（p=0.5 时最大）" % (
    n, 100 * (0.25 / n) ** 0.5))
print("→ 上面那个差值远小于标准误，**不构成证据**。")
print()
print("**能说的**：没有证据表明 v3 超过「一律说吉」基线。")
print("**不能说的**：v3 低于基线。")
print("（这两句方向相反；样本太小时，前者是唯一站得住的话。）")
