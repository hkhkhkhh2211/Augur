#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""spread-capacity.py —— 抽牌前先看：这个牌位问的是谁，抽到不匹配的牌要打什么警告。

## 这份文件被推翻过两次，两次都记在这里

**第一版**：报「78 张里多少张能读对方」→ 算出 0.09 张 / 0.01 张。
**错在**：`energy_default` 不是「这张牌在讲谁」的分类。
它是模组 L666-688 的一个**警告开关**（抽到 self 牌 + 这一位问对方 → 打一行 `[!]`）。
拿它当牌义分类用，等于拿体温计量身高。

**第二版**：改口径（other+relation 一起算）→ 变成 0.33 张。
**第三版（现行）**：**两个都不报。**

## ⚠ 这里原先留着一句和事实相反的自述（2026-12-12 被抓）

第二版之后，文件头写过：

> 「两个口径都报，不单独报小的那个。」

**撤数之后那句话没跟着改，于是文件头声称的行为和实际行为正好相反。**
人格助手逐行扫出来：「『两个口径都报』这句现在是假的——它一个都不报。」

**这就是「改了内容不改那句话，文件会自己骗人」的又一次。**
──── 下面这张表只是**历史记录**，本工具现在**不输出任何数字** ────

| 口径 | 每张 | 2 个位 | 状态 |
|---|---:|---:|---|
| 只算 other | 1.28% | 0.03 张 | 已撤回 |
| other + relation | 16.67% | 0.33 张 | 已撤回 |

──────────── 表结束，以下才是现行行为 ────────────

**能佐证的实测**：宝剑七标 `other`，但正文主语是「我」；星币王后标 `self`，
但正文里「对方」出现 5 次、「你」3 次。**按出现次数它该是 other，按义项它该是 self**
——两个判法给出相反结果，说明这个字段本就不是按「讲谁」标的。

## 所以本工具现在只做两件事

1. **按位义文本**报「这一位问什么对象」（对方/你/事）——**不受任何牌分类影响**
2. 若有位问「对方」，给出：**警告文本（照原模组 L674-678 原样）+ 位义改写建议**

**不报任何百分比、期望张数、占比。** 给不出就不给。

## 为什么「改位义」优于「加警告」

原写法问「对方是怎样」，是要求牌给出它给不出的东西。改成问「你能观察到什么」：
  「对方现实可见的状态」→「你最近实际看到了他哪些动作」
同一个信息，从「牌告诉我他怎样」变成「牌提示我去看什么」——**self 牌全都能承载**。

## 用法

    py tools/spread-capacity.py                     # 全部牌阵
    py tools/spread-capacity.py relationship_seven
    py tools/spread-capacity.py --self-test         # who_of 的正负例

退出码：0 无「问对方」位；1 有「问对方」位（需打警告/改位义）；2 参数/文件错
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from collections import Counter

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.join(os.path.dirname(HERE), "divination-kit")
REG = os.path.join(KIT, "塔罗", "牌阵登记.json")
OWN = os.path.join(KIT, "塔罗", "card-ownership.json")


def load():
    reg = json.load(open(REG, encoding="utf-8"))
    own = json.load(open(OWN, encoding="utf-8"))["ownership"]
    cnt = Counter(v["energy"] for v in own.values())
    total = sum(cnt.values())
    return reg, cnt, total


def who_of(pos_text: str) -> str:
    """按位义文本判断这一位在问谁。

    ⚠ **这个判据的来历（2026-12-12）**：我曾用它算「能读对方的占比」，
    先算 0.03 张、再算 0.33 张，两次都报出去了。**两个数都已撤回。**

    撤回的原因不是「数太小」，是**分母不对**——见模块头。本函数现在只负责
    「这一位问的是谁」，不产出任何数字。
    """
    t = pos_text
    if "你" in t:
        return "self"
    NAME_OTHER = ("对方", "这个人", "那个人", "他的", "她的", "他真实", "她真实")
    if any(k in t for k in NAME_OTHER):
        if "条件" in t or "才会" in t:
            return "event"
        return "other"
    return "event"


def analyse(name: str, ent: dict, cnt: Counter, total: int, verbose=True):
    """报两件事，**不报任何百分比或期望张数**。

    2026-12-12 人格助手两次打回后定稿：

    **① 警告开关 vs 占比统计，是两回事**
      · 警告开关：抽到 self 牌 + 这一位问对方 → 打一行「这一格给不出对方心意，
        只许读可见动作」。**这是读法约束，不需要分类正确。**
      · 占比统计：78 张里多少张「能读对方」→ **这需要一个「牌在讲谁」的分类，
        你没有，所以这个数给不出。**

    **② 那个百分比必须删干净，不留「仅供参考」**
      他说：「留着它迟早被人当证据用。」
      我原先报 0.01 张，后来发现口径错（漏算 relation 12 张）→ 0.33 张，差 13 倍。
      但**两个数都不该报**——因为分母本身不可靠。

    **③ 该改的是位义，不是加警告**
      一个位如果天生要求牌给出它给不出的东西，正解是改写位义：
        「对方现实可见的状态」→「你最近实际看到了他哪些动作」
      同一个信息，从「牌告诉我他怎样」变成「牌提示我去看什么」，
      后者 self 牌全都能承载。

    所以本函数只输出：位义分类 + 告警提示 + 位义改写建议。
    """
    pos = (ent.get("positions") or {})
    tarot = pos.get("tarot") if isinstance(pos, dict) else pos
    tarot = tarot or []
    rows = [(i, p, who_of(p)) for i, p in enumerate(tarot, 1)]
    n_other = sum(1 for r in rows if r[2] == "other")

    if verbose:
        print("=" * 62)
        print("%s ｜ %s（%d 位）" % (name, ent.get("label", ""), len(tarot)))
        for i, p, w in rows:
            label = {"other": "对方", "self": "你", "event": "事"}[w]
            print("  %2d [%s] %s" % (i, label, p[:46]))
        print("  ── 位义分类（只靠位义文本，不依赖牌的分类）──")
        print("  问对方的位：%d 个 ｜ 问你的位：%d 个 ｜ 问事的位：%d 个"
              % (n_other,
                 sum(1 for r in rows if r[2] == "self"),
                 sum(1 for r in rows if r[2] == "event")))
        if n_other:
            print("  ⚠ 这些位问「对方」：抽到 self 牌时打警告（照原模组 L674-678 原样）：")
            print("     「这一格给不出对方的心意；只许读现实里可见的动作——")
            print("       发过什么、回没回、有没有主动。」")
            print("  ⚠ 但**警告是次选，首选是改位义**：")
            print("     「对方现实可见的状态」→「你最近实际看到了他哪些动作」")
            print("     从「牌告诉我他怎样」变成「牌提示我去看什么」，self 牌全都能承载。")
            print("  ※ 若位义已限定「只写可观察动作」，则该位合规，不必再改。")
        print("  ※ 本工具**不报**「能读对方的占比/期望张数」：")
        print("    那个数需要一个「牌在讲谁」的分类，现有 energy_default 是警告开关，")
        print("    不是牌义分类（宝剑七标 other 但正文主语是「我」）。**给不出，就不报。**")
    return n_other


def self_test(cnt: Counter, total: int) -> int:
    """自带正负例：who_of 的分类必须对。"""
    cases = [
        ("对方现实可见的状态", "other", "含「对方」→other"),
        ("你未说出口的部分", "self", "含「你」→self"),
        ("外部环境与他人", "event", "「他人」不是具体对象→event"),
        ("这个人出现的条件（什么变了才会遇到）", "event", "问条件不是问人→event"),
        ("这个人的可观察特征（只写能看见的，不写性格推断）", "other",
         "问「这个人」的特征→other（2026-12-12 漏判过一次）"),
        ("关系的真实互动模式", "event", "问关系→event"),
        ("对方未表达的部分", "other", "含「对方」→other"),
        ("你自己现在卡在哪（你的那一侧）", "self", "含「你」→self"),
    ]
    ok = 0
    bad = []
    for text, want, desc in cases:
        got = who_of(text)
        if got == want:
            ok += 1
        else:
            bad.append((text, want, got, desc))
    print("=== spread-capacity 自检（%d 用例）===" % len(cases))
    print("通过 %d/%d" % (ok, len(cases)))
    for text, want, got, desc in bad:
        print("  FAIL %-24s 期望 %-6s 实际 %-6s  %s" % (text, want, got, desc))
    print()
    # **不再打印「归属分布 X%」**（2026-12-12 人格助手）：
    # 那个百分比是「能读对方的占比」，它需要一个「牌在讲谁」的分类。
    # 现有的 energy_default 只是警告开关，不是分类 → 该数给不出，不报。
    print("※ 本工具不产出「能读对方的占比」：分母（牌在讲谁）不可靠，给不出就不给。")
    return 0 if not bad else 1


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("spread", nargs="?")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()

    if not os.path.exists(REG) or not os.path.exists(OWN):
        print("缺文件：%s / %s" % (REG, OWN))
        return 2
    reg, cnt, total = load()

    if a.self_test:
        return self_test(cnt, total)

    warns = 0
    names = [a.spread] if a.spread else [k for k in reg if k != "_meta"]
    for n in names:
        ent = reg.get(n)
        if not isinstance(ent, dict):
            print("找不到牌阵：%s" % n)
            return 2
        n_other = analyse(n, ent, cnt, total)
        # **不按「期望张数 < 阈值」判**——那个分母不可靠（见 analyse 文档）。
        # 只按「有没有问对方的位」报，并给警告文本与改位义建议。
        if n_other:
            warns += 1
    print()
    print("=== 结论 ===")
    print("牌阵总数：%d" % len(names))
    print("含「问对方」位的牌阵：%d 个" % warns)
    print("这些阵的位抽到 self 牌时必须打警告；**更好的做法是改位义**（见上）。")
    print("※ 本工具不报「能读对方的占比」：该数需要一个「牌在讲谁」的分类，")
    print("  现有 energy_default 只是警告开关，不是分类。**给不出，就不报。**")
    return 0 if warns == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
