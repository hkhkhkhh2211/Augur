# -*- coding: utf-8 -*-
"""口径 B 分题型表 —— 对外只用这一张。

## 规则（托布 2026-12-02 定）
**一张表只能有一种口径。报数时把「口径＋表名＋分母」写在同一行。**
两行都留着，但**不许把 A 的分子和 B 的分母拼成一句**。

## 为什么对外用口径 B
口径 B ＝ 平局已破法。**这是最终交付时的真实行为**——用户会拿到一个判断，
不会拿到「平局」。口径 A 只用于内部说明「规则缺口有多大」。

## 口径 B 定义
- **出声** = 引擎最终给出吉／凶（含破法判出的）
- **弃权** = 只有「用神不上卦／卦名未识」这类真给不出
- **正确率** = 正确数 / 出声数
"""
import sys
import pathlib
from collections import defaultdict

sys.stdout.reconfigure(encoding="utf-8")
HERE = pathlib.Path(__file__).parent
sys.path.insert(0, str(HERE))
from duanfa_v3 import judge  # noqa: E402
from tiebreak_yield import tie_break  # noqa: E402
from abstain_by_cat import cat_of  # noqa: E402
import holdout_test  # noqa: E402
import holdout_round2  # noqa: E402

FROZEN = holdout_test.HOLDOUT + holdout_round2.ROUND2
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


def table(cases, label):
    cat = defaultdict(lambda: {"总": 0, "出声": 0, "给不出": 0, "对": 0, "错": 0})
    for row in cases:
        ben, bian, yue, rg, rz, zs, truth = row[:7]
        c = cat[cat_of(zs)]
        c["总"] += 1
        r, err, dong = judge(ben, bian, yue, rg, rz, zs)
        if r is None:
            c["给不出"] += 1
            continue
        p = r["判"]
        if p == "平":
            p, why = tie_break(ben, bian, yue, rg, rz, zs)
            if p is None:
                c["给不出"] += 1
                continue
        c["出声"] += 1
        if p == truth:
            c["对"] += 1
        else:
            c["错"] += 1
    print("【%s·口径B】" % label)
    print("%-10s %4s %6s %8s %5s %10s %s" % ("题型", "总数", "出声", "出声率", "给不出", "出声后正确率", "可信度"))
    rows = []
    for k, c in cat.items():
        acc = (c["对"] / c["出声"]) if c["出声"] else None
        rows.append((k, c, acc))
    rows.sort(key=lambda r: -r[1]["出声"] / r[1]["总"])
    for k, c, acc in rows:
        a = "%.1f%%" % (100 * acc) if acc is not None else "—"
        tag = "仅观察" if c["出声"] < 5 else ("样本偏小" if c["出声"] < 10 else "")
        print("%-10s %4d %6d %7.1f%% %5d %9s  %s" % (
            k, c["总"], c["出声"], 100.0 * c["出声"] / c["总"], c["给不出"], a, tag))
    tot = sum(c["总"] for _, c, _ in rows)
    sp = sum(c["出声"] for _, c, _ in rows)
    ok = sum(c["对"] for _, c, _ in rows)
    print("合计：总 %d，出声 %d（%.1f%%），出声后正确率 %.1f%%" % (
        tot, sp, 100.0 * sp / tot, 100.0 * ok / sp if sp else 0))
    print()


print("=" * 88)
print("口径 B 分题型表（对外只用这一张；平局已破法，用户拿到的就是判断）")
print("=" * 88)
print()
table(FROZEN, "冻结集两轮")
print("（开发集见下，仅过程留档，不作主张）")
print()
table(DEV, "开发集")

print("=" * 88)
print("口径纪律（托布定，写在此处以便复用）")
print("=" * 88)
print("· 一张表只有一种口径。")
print("· 报数同行写清：口径 ＋ 表名 ＋ 分母。例：`口径B（平局已破法）｜婚姻感情 出声 8/10`")
print("· 口径 A（平局算弃权）只用于内部说明规则缺口，不用于对外。")
print("· 不许把 A 的分子与 B 的分母拼成一句——那样每个百分比都像真的。")
