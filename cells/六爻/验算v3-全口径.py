# -*- coding: utf-8 -*-
"""v3 全口径验算：把「判平」逼成判决，并与同口径多数类基线比。

不手数——全部脚本算。
"""
import sys
import pathlib

sys.stdout.reconfigure(encoding="utf-8")
HERE = pathlib.Path(__file__).parent
sys.path.insert(0, str(HERE))
from duanfa_v3 import judge, CASES  # noqa: E402

rows = []
for ben, bian, yue, rg, rz, zs, truth, txt in CASES:
    r, err, dong = judge(ben, bian, yue, rg, rz, zs)
    rows.append((ben, zs, truth, None if r is None else r["判"], dong, err))

valid = [x for x in rows if x[3] is not None]
skip = [x for x in rows if x[3] is None]
n = len(valid)
tie = [x for x in valid if x[3] == "平"]
non = [x for x in valid if x[3] != "平"]

A = sum(1 for x in non if x[3] == x[2])
B = sum(1 for x in valid if (x[3] in ("吉", "平")) and x[2] == "吉")
C = sum(1 for x in valid if (x[3] in ("凶", "平")) and x[2] == "凶")
ji = sum(1 for x in valid if x[2] == "吉")
xiong = sum(1 for x in valid if x[2] == "凶")

print("有效 %d，跳过 %d，判平 %d（%.0f%%）" % (n, len(skip), len(tie), 100.0 * len(tie) / n))
print("有效集真值分布：吉 %d / 凶 %d" % (ji, xiong))
print("平里的真值：吉 %d / 凶 %d" % (
    sum(1 for x in tie if x[2] == "吉"), sum(1 for x in tie if x[2] == "凶")))
print()
print("=== 口径 ===")
print("A 只算非平（原报）    : %d/%d = %.1f%%" % (A, len(non), 100.0 * A / len(non)))
print("B 平一律判吉          : %d/%d = %.1f%%" % (B, n, 100.0 * B / n))
print("C 平一律判凶          : %d/%d = %.1f%%" % (C, n, 100.0 * C / n))
print("D 同口径多数类基线    : %d/%d = %.1f%%" % (max(ji, xiong), n,
                                            100.0 * max(ji, xiong) / n))
print()
best = max(B, C)
base = max(ji, xiong)
if best <= base:
    print("判定：逼成判决后最好 %d/%d=%.1f%%，**不高于**基线 %.1f%%。无信号。" % (
        best, n, 100.0 * best / n, 100.0 * base / n))
else:
    print("判定：最好 %d/%d=%.1f%%，高于基线 %.1f 个百分点。" % (
        best, n, 100.0 * best / n, 100.0 * (best - base) / n))
    print("但 n=%d，二项分布 95%% 区间约 ±%.0f 个百分点，差 %.1f pp 落在噪声内。" % (
        n, 196 * (0.5 * 0.5 / n) ** 0.5, 100.0 * (best - base) / n))
print()
print("=== 三个版本同口径对比 ===")
print("v1 加法权重     7/16 = 43.8%")
print("v2 计数（原报） 7/11 = 63.6%；逼成判决 8/16=50.0% 或 4/16=25.0%")
print("v3 计数+动爻    %d/%d = %.1f%%（原报）；逼成判决 %d/%d=%.1f%% 或 %d/%d=%.1f%%" % (
    A, len(non), 100.0 * A / len(non), B, n, 100.0 * B / n, C, n, 100.0 * C / n))
print()
print("=== 必须写明的一条 ===")
print("v3 的两条改动（补动爻、无关键词取世爻）都是看了错例之后改的，")
print("属于在测试集上迭代。**不能说「v3 提升了 18.7 个百分点」**——")
print("那是同一批题上反复调参的结果，换一批题不保证重现。")
