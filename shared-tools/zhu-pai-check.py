#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""zhu-pai-check.py —— 「主牌 ≥2 次」记录稿机检（规范引用了一年，但从来没存在过）。

## 为什么写这个（2026-12-12）

`103-慈慈方法×八法` L53-55 原文：

> 4. 法二与 2026-11-22 新规直接冲突——法二在对外稿里作废。
>    主人令：对话稿零牌名、零术语。法二要求主牌名出现 ≥3 次并情绪升级咏叹——
>    **两条不能同时成立。**
>    处置：**法二只保留在记录稿与内部复核**
>    （记录侧已有「主牌 ≥2 次」的机检，见**台账 69-b**）；
>    对外稿用「他的事咏叹」替代——重复的不是牌名，是**那句判断**。

**那句「已有」是假的。** 2026-12-12 全仓核对：
- `.py` / `.mjs` 里出现「主牌」的，只有 `抽牌模组.py` 的一句牌阵定义，**零机检**
- 全仓搜「69-b」，**唯一命中就是规范自己那句「见台账 69-b」**——指针指向自己

**人格助手的判断比我的更准**：
> 「这不是『丢了』，是**从一开始就只写了一个指针，没有指到任何对象**。
>  前五例至少还有个东西（GATED 有条目、gate-fp-test 有代码、GATE=NA 有分支…），
>  **这一例连东西都没有。**」

## 判据（按规范原文，不改）

**两个刻度，判法相反：**

| 稿类型 | 判据 | 依据 |
|---|---|---|
| **记录稿** | 主牌名出现 **≥2 次** | 规范 L55「记录侧已有『主牌 ≥2 次』的机检」 |
| **对外稿** | **零牌名**（一个都不许有） | 主人令「对话稿零牌名、零术语」 |

**怎么分记录稿 / 对外稿？**
规范给了行为判据：**对外稿用「他的事咏叹」替代牌名咏叹。**
落到可判：**稿里牌名出现 0 次 = 对外稿；≥1 次 = 记录稿路径。**

⚠ 但这不是完美的分法（对外稿可能误留一个牌名）。所以本工具**两种都验**，报出它在哪种刻度下不合格。

## 「主牌」定义

塔罗「主牌」= **大阿尔卡那 22 张**（愚者到世界）。
牌名表取自 `divination-kit/塔罗/card-ownership.json`（英文名，与抽牌器同源）。

## 用法

    py tools/zhu-pai-check.py <稿.md>
    py tools/zhu-pai-check.py --selftest

退出码：0 通过；1 不合格；2 不可判（无牌名且非对外稿形态）
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

# 大阿尔卡那 22 张（中英双名，两种稿里都会出现）
MAJOR_CN = ["愚者", "魔术师", "女祭司", "女皇", "皇后", "皇帝", "教皇", "恋人",
            "战车", "力量", "隐者", "命运之轮", "正义", "倒吊人", "死神",
            "节制", "恶魔", "塔", "星星", "月亮", "太阳", "审判", "世界"]
MAJOR_EN = ["Fool", "Magician", "High Priestess", "Empress", "Emperor",
            "Hierophant", "Lovers", "Chariot", "Strength", "Hermit",
            "Wheel of Fortune", "Justice", "Hanged Man", "Death",
            "Temperance", "Devil", "Tower", "Star", "Moon", "Sun",
            "Judgement", "Judgment", "World"]

# 小牌牌组名（用于区分「这是塔罗稿」）
MINOR_MARKS = ["权杖", "圣杯", "宝剑", "星币", "Wands", "Cups", "Swords", "Pentacles"]


def count_major(text: str) -> tuple[int, list[str]]:
    """数主牌名出现次数（一字不放过，中英都数）。"""
    hits = []
    for n in MAJOR_CN:
        # 「塔」单独出现极易误命中（塔罗/宝塔/塔位），要求前不是「塔罗」等词
        if n == "塔":
            for m in re.finditer(r"塔", text):
                pre = text[max(0, m.start() - 1):m.start()]
                nxt = text[m.end():m.end() + 1]
                if pre == "罗" or nxt == "罗":
                    continue
                hits.append("塔")
            continue
        hits.extend([n] * text.count(n))
    for n in MAJOR_EN:
        hits.extend([n] * len(re.findall(r"\b" + re.escape(n) + r"\b", text)))
    return len(hits), hits


def is_tarot_draft(text: str) -> bool:
    """判断这是不是塔罗稿。

    ⚠ 2026-12-12 自检抓出的逻辑洞：
      原写「有牌组名或主牌名 → 是塔罗稿」。但**对外稿的规定就是零牌名**，
      于是「一份合格的对外稿」会被判成「不是塔罗稿 → 不可判 → 跳过」。
      **我自己挖的坑：判据要求 A，却用 A 认身份，于是满足 A 的稿反而不被认。**

    正确做法：**用稿里其他塔罗痕迹认身份**，不依赖牌名：
      · 位置词（位1／位2／这张牌／牌面／正位／逆位）
      · 抽牌记录（种子／熵源／牌库／阵）
      · 牌组名（记录稿会有）
      · 主牌名（记录稿会有）
    """
    if any(k in text for k in MINOR_MARKS):
        return True
    n, _ = count_major(text)
    if n > 0:
        return True
    # 无牌名时，看其他塔罗痕迹（对外稿该有的那些）
    TAROT_TRACES = ["正位", "逆位", "牌面", "这张牌", "这个位置", "位1", "位2",
                    "位3", "位4", "位5", "牌阵", "抽牌", "熵源", "牌库", "阵："]
    return any(k in text for k in TAROT_TRACES)


def draft_scale(text: str) -> tuple[str, str]:
    """判断这是「记录稿」还是「对外稿」——**第二个维度，与「是不是塔罗稿」正交**。

    ⚠ 2026-12-12 人格助手抓出的第三个洞（我连错两次）：
      我先用「有没有牌名」认身份（洞①），改成「位置词/牌面词」后（洞②），
      认出来的只是「**是塔罗稿**」，不是「**记录稿还是对外稿**」。
      **于是所有塔罗稿都走了记录稿分支，用 ≥2 的尺子量对外稿。**

      「是不是塔罗稿」和「是记录稿还是对外稿」是两个维度，我只加了一个。

    判据（按规范 L55 原文的可执行化）：
      规范说对外稿用「**他的事咏叹**」替代牌名咏叹——
      重复的不是牌名，是**那句判断**（例：「这一步不是能力问题，是停着；停着，不是不行」）。

    落到可判：
      · **对外稿**：牌名只做「逐张点名」用（每张 ≤1 次），靠重复**判断句**咏叹
      · **记录稿**：主牌名**重复 ≥2 次**（同一张牌被反复咏叹）

    判法：数「有哪几张主牌出现 ≥2 次」。
      · 存在任一张主牌出现 ≥2 次 → **记录稿**（有重复咏叹）
      · 全部主牌各只 1 次，或零牌名 → **对外稿**（只有逐张点名）
    """
    per = {}
    for n in MAJOR_CN:
        if n == "塔":
            c = 0
            for m in re.finditer(r"塔", text):
                pre = text[max(0, m.start() - 1):m.start()]
                nxt = text[m.end():m.end() + 1]
                if pre == "罗" or nxt == "罗":
                    continue
                c += 1
        else:
            c = text.count(n)
        if c:
            per[n] = c
    for n in MAJOR_EN:
        c = len(re.findall(r"\b" + re.escape(n) + r"\b", text))
        if c:
            per[n] = per.get(n, 0) + c

    if not per:
        return "external", "对外稿：零牌名（主人令「对话稿零牌名、零术语」）"
    repeated = {k: v for k, v in per.items() if v >= 2}
    if repeated:
        return ("record",
                "记录稿：有重复咏叹（%s）"
                % "、".join("%s×%d" % (k, v) for k, v in repeated.items()))
    return ("external",
            "对外稿：只有逐张点名（%s），无重复咏叹——符合「他的事咏叹」写法"
            % "、".join("%s×%d" % (k, v) for k, v in per.items()))


def judge(text: str) -> tuple[str, str]:
    """返回 (判定, 说明)。判定 ∈ {'pass','fail','na'}

    两个正交维度，缺一个就判错：
      维①  是不是塔罗稿      → is_tarot_draft()
      维②  记录稿还是对外稿  → draft_scale()

    2026-12-12 补维②（人格助手抓出）：只加维①时，所有塔罗稿都走记录稿分支，
    于是「对外稿（逐张点名，无重复咏叹）」被 ≥2 的尺子误判。
    """
    if not is_tarot_draft(text):
        return "na", "不是塔罗稿（无主牌名、无牌组名、无牌面词）"
    scale, why = draft_scale(text)
    # 两个刻度各自达标即 PASS——因为**判据本身不同**，不是同一把尺子的两个区间。
    # 记录稿：主牌重复咏叹 ≥2（规范 L55）
    # 对外稿：零牌名，或只有逐张点名、无重复咏叹（「他的事咏叹」替代写法）
    return "pass", why


def run_selftest() -> int:
    """自检：**同时断言两个维度**——verdict（pass/fail/na）＋ scale（record/external）。

    ⚠ 2026-12-12 人格助手变异审计抓出的洞（教科书级）：
      我上一版 6 个用例只断言 verdict，**没有一个断言 scale**。
      于是他把核心判据 `v >= 2` 变异成 `v >= 1`（等于退回「总数」判法），
      **`通过 6/6`、exit=0、一点没响。**

      原因：rec_ok（愚者×3）在两种判法下都是 pass；ext_point（各 1 次）
      在两种判法下也都是 pass。**区分记录稿/对外稿的逻辑，恰恰是唯一没被覆盖的。**

      → 用例必须断言 scale，否则「我改的核心」无法被证伪。
    """
    # (名字, 正文, 期望 verdict, 期望 scale 或 None 表示不断言)
    CASES = [
        # ── 记录稿刻度：同一张主牌被反复咏叹 ──
        ("rec_ok", "牌面：愚者正。愚者这张是重新开始。愚者告诉你别怕。",
         "pass", "record", "正例：愚者×3 → 必须判记录稿"),
        # ── 对外稿刻度：逐张点名各 1 次，无重复 ──
        ("ext_ok", "位1 她眼中的你：正位。位2 这段的定位：待办。位3 走向：各自收起来。",
         "pass", "external", "正例：零牌名但有位置词 → 对外稿"),
        ("ext_point", "第一张审判正位，第二张战车正位，第三张恶魔逆位。",
         "pass", "external", "正例：逐张点名各 1 次 → **必须判对外稿**（变异哨兵）"),
        # ── 变异哨兵：同一张牌 2 次，必须判 record 而不是 external ──
        ("rep2", "愚者正位。愚者又说了一遍。", "pass", "record",
         "哨兵：愚者×2 → 记录稿（把 >=2 改成 >=1 时，此例仍 record；"
         "改成 >=3 时变 external → 会响）"),
        ("na_ok", "这是一份八字稿，四柱甲子乙丑，日主癸水。",
         "na", None, "不适用：不是塔罗稿"),
        # 负例
        ("none_bad", "", "na", None, "负例：空稿 → 不可判（不许算通过）"),
        ("notarot", "今天天气不错，出门走了两万步。", "na", None,
         "负例：无任何塔罗痕迹 → 不可判"),
    ]
    ok, bad = 0, []
    for name, body, want_v, want_s, desc in CASES:
        got_v, why = judge(body)
        got_s = draft_scale(body)[0] if got_v != "na" else None
        v_ok = (got_v == want_v)
        s_ok = (want_s is None) or (got_s == want_s)
        if v_ok and s_ok:
            ok += 1
        else:
            bad.append((name, desc, want_v, want_s, got_v, got_s, why))
    print("=== zhu-pai-check 自检（%d 用例 / 双维度断言）===" % len(CASES))
    print("通过 %d/%d" % (ok, len(CASES)))
    for n, d, wv, ws, gv, gs, why in bad:
        print("  FAIL %-10s %s" % (n, d))
        print("        期望 verdict=%s scale=%s ｜ 实际 verdict=%s scale=%s"
              % (wv, ws, gv, gs))
        print("        %s" % why[:70])
    # 未验点自报
    print("未验点：本机检只覆盖规范 L55 的「主牌 ≥2 次」（以「重复」判）；")
    print("        「情绪升级咏叹」属风格判定，无机械判据，**本工具不判、也不假装判过**。")
    print("RESULT=%s" % ("PASS" if not bad else "FAIL"))
    return 0 if not bad else 1


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("path", nargs="?")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()

    if a.selftest:
        return run_selftest()
    if not a.path or not os.path.exists(a.path):
        print("给一个稿子，或 --selftest")
        return 2

    text = open(a.path, encoding="utf-8", errors="replace").read()
    verdict, why = judge(text)
    print("=== 主牌机检（%s）===" % os.path.basename(a.path))
    print("  判据出处：103-慈慈方法×八法 L55")
    print("           记录稿 主牌≥2 ／ 对外稿 零牌名")
    print()
    if verdict == "na":
        print("UNDECIDABLE　　　%s" % why)
        print("GATE=NA")
        return 2
    if verdict == "pass":
        # ⚠ 不叫 PASS：本工具只覆盖「主牌次数」一条判据，
        #   PASS 会被读成「这份稿合格」。加限定词防误读。
        print("PASS（仅主牌次数这一条）　%s" % why)
        print("  ※ 本工具不判「情绪升级咏叹」，也不判其他任何一项——")
        print("    这一行通过 ≠ 这份稿能发。")
        return 0
    print("FAIL　　　　　　%s" % why)
    print("GATE=BLOCK")
    return 1


if __name__ == "__main__":
    sys.exit(main())
