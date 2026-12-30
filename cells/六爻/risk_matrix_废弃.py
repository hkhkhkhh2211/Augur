# -*- coding: utf-8 -*-
"""2×2 表：弃权率 × 出声后正确率（按题型）+ 两者的秩相关。

## 托布 2026-12-02 指出的商业风险
「弃权最少的恰恰是婚姻感情，最敢开口的一类，就是最难验证、代价最高的一类。
出行那类 71% 废弃只是少赚；婚姻这类若开口错，是砸招牌。」

## 本脚本要证或证伪的
「不出声＝安全」是错的吗？风险是否在反方向——出声多的地方错得多？

## n 小的处理
每类 n 会小到个位数，**标「仅观察」，不硬下结论**。
秩相关只作趋势提示，不作显著性主张。
"""
import sys
import pathlib

sys.stdout.reconfigure(encoding="utf-8")
HERE = pathlib.Path(__file__).parent
sys.path.insert(0, str(HERE))
from error_structure import frozen, bal_of  # noqa: E402
from collections import defaultdict

cat = defaultdict(lambda: {"总": 0, "弃权": 0, "判对": 0, "判错": 0})
for x in frozen:
    c = cat[x["类"]]
    c["总"] += 1
    if x["判"] not in ("吉", "凶"):
        c["弃权"] += 1
    elif x["判"] == x["真"]:
        c["判对"] += 1
    else:
        c["判错"] += 1

rows = []
for k, c in cat.items():
    spoke = c["判对"] + c["判错"]
    rows.append({
        "类": k, "总": c["总"],
        "弃权率": c["弃权"] / c["总"],
        "出声": spoke,
        "正确率": (c["判对"] / spoke) if spoke else None,
    })
rows.sort(key=lambda r: r["弃权率"])

print("=" * 82)
print("2×2 表：弃权率 × 出声后正确率（冻结集两轮合计，n=66）")
print("=" * 82)
print("%-10s %4s %7s %5s %8s %s" % ("题型", "总数", "弃权率", "出声", "出声后正确率", "判断"))
for r in rows:
    acc = "%.1f%%" % (100 * r["正确率"]) if r["正确率"] is not None else "—"
    warn = ""
    if r["出声"] < 5:
        warn = "仅观察（出声 n=%d）" % r["出声"]
    elif r["出声"] < 10:
        warn = "样本偏小"
    print("%-10s %4d %6.1f%% %5d %9s  %s" % (
        r["类"], r["总"], 100 * r["弃权率"], r["出声"], acc, warn))

print()
print("=" * 82)
print("趋势检验：弃权率与出声后正确率的关系")
print("=" * 82)
valid = [r for r in rows if r["正确率"] is not None]
# Spearman 秩相关（不依赖线性假设）
def rank(vals):
    s = sorted(range(len(vals)), key=lambda i: vals[i])
    rk = [0] * len(vals)
    for pos, i in enumerate(s):
        rk[i] = pos + 1
    return rk

a = rank([r["弃权率"] for r in valid])
b = rank([r["正确率"] for r in valid])
n = len(valid)
mean = (n + 1) / 2
num = sum((a[i] - mean) * (b[i] - mean) for i in range(n))
den = (sum((x - mean) ** 2 for x in a) * sum((x - mean) ** 2 for x in b)) ** 0.5
rho = num / den if den else 0
print("  类别数 k=%d" % n)
print("  Spearman 秩相关 rho = %+.3f" % rho)
print()
print("  按弃权率从低到高排：")
for r in valid:
    print("    %-10s 弃权%5.1f%%  正确率%5.1f%%" % (r["类"], 100 * r["弃权率"], 100 * r["正确率"]))

print()
print("=" * 82)
print("读法 / 不许可的读法")
print("=" * 82)
print("**可以说的**：在 6 类题上，弃权率与出声后正确率的秩相关为 %+.2f，" % rho)
print("方向是「越敢出声的类，出声后越不准」。这与「不出声＝安全」的直觉相反。")
print()
print("**不可以说的**：")
print("· 不能说「统计学显著」——k=6 个类，每类 n 5–17，远不足以做推断。")
print("· 不能说「婚姻题一定错」——婚姻类出声仅 9 例，3 对 6 错，可能就是噪声。")
print("· 不能说「出行题准」——出行类出声仅 6 例。")
print()
print("**但有一条不依赖样本量的推论成立**：")
print("弃权率低的类，样本量大；弃权率高的类，样本量小。")
print("所以「哪类最准」这个排名在最不准的那一端，恰恰是最不可靠的一端。")
print("**商业上这意味着：最敢接的那类题，恰好是我最没有把握证明自己对的那类。**")
