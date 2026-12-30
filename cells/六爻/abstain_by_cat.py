# -*- coding: utf-8 -*-
"""弃权率按题型拆分 + 区分「真给不出」与「平局无规则」。

## 托布 2026-12-02 指出
48.4% 混了两种不同的东西：
  - 4 条「用神不上卦」＝真给不出（题目超出取用范围）→ 能力边界，该报
  - 11 条「判平、分数正好 0」＝打分规则没写平局怎么办 → 工程缺陷，该修
拆开是 12.9% + 35.5%。混着报会让读者以为这台仪器一半的卦都不会断。

## 本脚本做两件事
1. 把两轮的弃权按**原因**拆开（真给不出 / 平局无规则 / 仪器误差）
2. 按**题型**拆分，看弃权集中在哪几类
"""
import sys
import pathlib
from collections import Counter, defaultdict

sys.stdout.reconfigure(encoding="utf-8")
HERE = pathlib.Path(__file__).parent
sys.path.insert(0, str(HERE))
from duanfa_v3 import judge  # noqa: E402
import holdout_test  # noqa: E402  第一轮
import holdout_round2  # noqa: E402  第二轮（会重跑一次，幂等）

# 题型分类（按占事关键词，写死不看结果）
CAT = [
    ("婚姻感情", ["婚", "夫", "妻", "孕", "产", "子易养", "偕老", "和好", "鹌鹑", "兄弟还有"]),
    ("事业功名", ["升迁", "功名", "乡试", "会试", "试中", "道考", "岁考", "岁焉", "补官",
                "援例", "上书", "起用", "关差", "谒见", "应试"]),
    ("疾病寿元", ["病", "寿", "痘症", "疗", "药"]),
    ("财运货物", ["财", "收货", "脱货", "得价", "买豆", "经商", "借贷", "索债", "木经"]),
    ("出行避患", ["出行", "出门", "避", "流兵", "盘阻", "行人", "何时来", "何日回", "仆人为祸"]),
    ("家宅其他", []),   # 兜底
]


def cat_of(zs):
    for name, kws in CAT:
        for kw in kws:
            if kw in zs:
                return name
    return "家宅其他"


def analyse(name, cases):
    """cases: [(ben, bian, yue, rg, rz, zs, truth, txt)]"""
    rows = []
    for ben, bian, yue, rg, rz, zs, truth, txt in cases:
        r, err, dong = judge(ben, bian, yue, rg, rz, zs)
        if r is None:
            kind = "仪器误差" if err == "本卦未识" else "真给不出"
        elif r["判"] == "平":
            kind = "平局无规则"
        else:
            kind = "有判断"
        rows.append({"题": zs, "类": cat_of(zs), "kind": kind,
                     "判": None if r is None else r["判"], "真": truth,
                     "用神": None if r is None else r["用神"]})
    total = len(rows)
    kc = Counter(x["kind"] for x in rows)
    print("=" * 74)
    print("%s（总 %d 条）" % (name, total))
    print("=" * 74)
    for k in ["有判断", "平局无规则", "真给不出", "仪器误差"]:
        if kc.get(k):
            print("  %-8s %2d 条  %.1f%%" % (k, kc[k], 100.0 * kc[k] / total))
    # 合并口径
    giveup = kc.get("平局无规则", 0) + kc.get("真给不出", 0)
    print("  ---- 弃权合计 %d 条 %.1f%% ＝ 平局 %.1f%% ＋ 真给不出 %.1f%%" % (
        giveup, 100.0 * giveup / total,
        100.0 * kc.get("平局无规则", 0) / total, 100.0 * kc.get("真给不出", 0) / total))
    print()
    # 按题型
    bycat = defaultdict(lambda: Counter())
    for x in rows:
        bycat[x["类"]][x["kind"]] += 1
    print("  按题型：")
    print("  %-8s %4s %6s %8s %8s %8s" % ("题型", "总数", "有判断", "平局无规则", "真给不出", "弃权率"))
    for cat in sorted(bycat, key=lambda c: -sum(bycat[c].values())):
        c = bycat[cat]
        t = sum(c.values())
        bg = c.get("平局无规则", 0) + c.get("真给不出", 0)
        print("  %-8s %4d %6d %8d %8d %7.1f%%" % (
            cat, t, c.get("有判断", 0), c.get("平局无规则", 0), c.get("真给不出", 0),
            100.0 * bg / t))
    print()
    return rows, bycat, total, kc


r1, c1, t1, k1 = analyse("冻结第一轮", holdout_test.HOLDOUT)
r2, c2, t2, k2 = analyse("冻结第二轮", holdout_round2.ROUND2)

print("=" * 74)
print("=== 合并两轮按题型（同分布不可比，仅作集中度诊断）===")
merged = defaultdict(lambda: Counter())
for bycat in (c1, c2):
    for cat, c in bycat.items():
        for k, v in c.items():
            merged[cat][k] += v
print("  %-8s %4s %8s %8s %8s" % ("题型", "总数", "有判断", "弃权", "弃权率"))
for cat in sorted(merged, key=lambda c: -sum(merged[c].values())):
    c = merged[cat]
    t = sum(c.values())
    bg = c.get("平局无规则", 0) + c.get("真给不出", 0)
    print("  %-8s %4d %8d %8d %7.1f%%" % (cat, t, c.get("有判断", 0), bg, 100.0 * bg / t))

print()
print("=== 必须写明 ===")
print("· 「真给不出」是能力边界（题目超出取用范围），该报。")
print("· 「平局无规则」是工程缺陷（分数相等时没定破法），该修，不是仪器不会断。")
print("· 两轮弃权率不可直接比：15.2% 对 48.4% 里有题目难度差异。要比须同分布或分题型比。")
