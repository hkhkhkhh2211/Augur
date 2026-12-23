# -*- coding: utf-8 -*-
"""验算：v2 的「平」弃权对准确率的影响（不手数，脚本出）。

同时给三个数：
  A 只算非平（脚本原报的 63.6%）
  B 平一律判吉
  C 平一律判凶
  D 多数类基线（全判吉 / 全判凶取大）
弃权率单列。
"""
import sys
import pathlib

sys.stdout.reconfigure(encoding="utf-8")
HERE = pathlib.Path(__file__).parent
sys.path.insert(0, str(HERE))
from duanfa_v2 import judge, CASES  # noqa: E402

rows = []
for nm, yue, rg, rz, zs, truth, txt in CASES:
    r, err = judge(nm, yue, rg, rz, zs)
    if r is None:
        rows.append((nm, zs, truth, None, txt, err))
    else:
        rows.append((nm, zs, truth, r["判"], txt, None))

valid = [r for r in rows if r[3] is not None]
skipped = [r for r in rows if r[3] is None]

n = len(valid)
non_tie = [r for r in valid if r[3] != "平"]
ties = [r for r in valid if r[3] == "平"]

A = sum(1 for r in non_tie if r[3] == r[2])
B = sum(1 for r in valid if (r[3] == "吉" or (r[3] == "平" and True)) and r[2] == "吉")
C = sum(1 for r in valid if (r[3] == "凶" or (r[3] == "平" and True)) and r[2] == "凶")
D_ji = sum(1 for r in valid if r[2] == "吉")
D_xiong = sum(1 for r in valid if r[2] == "凶")

print("有效 %d 例，跳过 %d 例" % (n, len(skipped)))
print("其中 平（弃权）%d 例，占 %.1f%%" % (len(ties), 100.0 * len(ties) / n))
print("弃权里的真值：吉 %d / 凶 %d" % (
    sum(1 for r in ties if r[2] == "吉"), sum(1 for r in ties if r[2] == "凶")))
print()
print("=== 四个数（全部脚本算）===")
print("A 只算非平        : %d/%d = %.1f%%   <- 原报的 63.6%%" % (
    A, len(non_tie), 100.0 * A / len(non_tie)))
print("B 平一律判吉      : %d/%d = %.1f%%" % (B, n, 100.0 * B / n))
print("C 平一律判凶      : %d/%d = %.1f%%" % (C, n, 100.0 * C / n))
print("D 多数类基线      : 吉%d 凶%d → %d/%d = %.1f%%" % (
    D_ji, D_xiong, max(D_ji, D_xiong), n, 100.0 * max(D_ji, D_xiong) / n))
print()
print("=== 判定 ===")
best = max(B, C)
base = max(D_ji, D_xiong)
if best <= base:
    print("把弃权逼成判决后，准确率 %d/%d=%.1f%%，**不高于**多数类基线 %.1f%%。" % (
        best, n, 100.0 * best / n, 100.0 * base / n))
    print("→ v2 没有超出基线的信号。")
else:
    print("高于基线 %.1f 个百分点，但 n=%d，需扩样再判。" % (
        100.0 * (best - base) / n, n))
