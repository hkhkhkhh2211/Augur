#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""marker-scope.py —— 标记词的豁免必须有「申报对象」，否则就是万能钥匙。

## 依据（2026-12-12 查到的工业标准，非我发明）

clang-tidy 的抑制指令原文（https://clang.llvm.org/extra/clang-tidy/）：

> `NOLINT` 让 clang-tidy 忽略**同一行**的警告
> （**它不适用于函数、代码块或任何其他语言结构；只适用于它所在的那一行**）。
> `NOLINTNEXTLINE` 抑制**下一行**。`NOLINTBEGIN/END` 抑制**两注释之间的所有行**。

**三种抑制都必须「显式声明作用范围」，没有一种是「命中某词就免检整段」。**
我的闸里有四把钥匙（所以／自我限定／有本门词就放行／否定式引用），
**形状全是「标记词一出现，整句免检」——工业界没有这种写法。**

## 判据（本次修法的核心）

**区分点不在「剥掉标记后还剩不剩内容」，而在「有没有申报对象」。**

| 句 | 性质 | 该不该留 |
|---|---|---|
| `卦给不出。` | 申报空缺，**有对象（盘）** | **留** |
| `给不出岁数。` | 申报空缺，**有对象（岁数）** | **留** |
| `盘推不出。` | 光有限定词，**无申报对象** | **杀** |
| `所以。` | 光有承接词，**无任何内容** | **杀** |
| `只能。` | 光有限定词，**无申报对象** | **杀** |

**实测依据**：扫 69 份真实交付、6041 句，
「只有标记词」的句子**只有 2 句**，且都是 `卦给不出`／`给不出岁数` —— **都是该留的**。
所以「有申报对象就放行」这条修法，**不会误伤真稿**。

## 用法

    py tools/marker-scope.py --selftest
    py tools/marker-scope.py <稿.md>

退出码：0 无万能钥匙；1 有；2 参数错
"""
from __future__ import annotations

import argparse
import os
import re
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

# 承接词：本身不主张任何东西，必须有前一句的料才成立
LINK_ONLY = re.compile(r"^(所以|因此|因而|故而|于是|这说明|这意味着)$")

# 限定词：**单独用时必须有申报对象**。`给不出` 后面没宾语 = 没申报对象
LIMIT_VERB = re.compile(r"^(给不出|说不出|推不出|盘推不出|盘上给不出|"
                        r"只能|就是编|是编的|编了|空着|未核)$")

# 申报空缺的**合法**形态。判据是：**读者读完知道是哪一层空着吗？**
#
#   ① 限定动词 + 宾语：「给不出岁数」「说不出具体是什么」 → 知道 ✓
#   ② 主语 + 限定动词：「卦给不出」→ 知道（这一盘）✓
#
# ⚠ 但「盘推不出」**不算**——它看着像②（主语=盘），实际是固定短语，
#   读者**不知道是哪一层推不出**，跟「所以」一样空转。
#   2026-12-12 我一度把它放进来，自检立刻抓出：那是**修出了一个假防线**。
#   判法：② 的主语必须是**具体载体**（卦/盘上/这门/这张盘），不能是泛指的「盘」。
DECLARE_OK = re.compile(
    r"(给不出|说不出|推不出)"
    r"([\u4e00-\u9fff]{1,12}|这一层|这一格|这个|具体)"
    r"|(卦|盘上|这门|这张盘|这一盘|本盘|六爻|塔罗|八字|紫微|星盘|奇门|六壬|梅花)"
    r"(给不出|说不出|推不出)$")

# 句末标点与空白
CLEAN = re.compile(r"[，,、：:；;—\-（）()【】「」『』\s\"'…*]+")


def sentences(text: str) -> list[str]:
    out = []
    for s in re.split(r"[。；\n]", text):
        s = s.strip().strip("*").strip()
        if s:
            out.append(s)
    return out


def judge(sent: str) -> tuple[str, str]:
    """返回 (判定, 说明)。判定 ∈ {'ok','void_ok','master_key'}"""
    core = CLEAN.sub("", sent)
    core = re.sub(r"^[①②③④⑤⑥⑦⑧⑨⑩]+", "", core)
    if not core:
        return "ok", "空句（标点/编号），不计"

    # ① 合法申报空缺：限定动词 + 对象
    if DECLARE_OK.search(core):
        return "void_ok", "申报空缺且有对象"

    # ② 纯承接词，没有内容 → 万能钥匙
    if LINK_ONLY.match(core):
        return "master_key", "只有承接词，没有任何内容"

    # ③ 纯限定词，没有申报对象 → 万能钥匙
    if LIMIT_VERB.match(core):
        return "master_key", "只有限定词，没有申报对象"

    return "ok", ""


def run_selftest() -> int:
    CASES = [
        # (句, 期望, 说明)
        ("卦给不出", "void_ok", "申报空缺·有对象（盘）→ 该留"),
        ("给不出岁数", "void_ok", "申报空缺·有对象（岁数）→ 该留"),
        ("说不出具体是什么", "void_ok", "申报空缺·有对象 → 该留"),
        ("盘推不出这一层", "void_ok", "申报空缺·有对象 → 该留"),
        ("所以", "master_key", "只有承接词 → 该杀"),
        ("只能", "master_key", "只有限定词·无对象 → 该杀"),
        ("盘推不出", "master_key", "限定词单独用·无宾语 → 该杀"),
        ("所以你应该等出空", "ok", "有内容，正常"),
        ("世爻庚子旬空", "ok", "有盘面，正常"),
    ]
    ok = 0
    bad = []
    for sent, want, desc in CASES:
        got, why = judge(sent)
        if got == want:
            ok += 1
        else:
            bad.append((sent, want, got, desc))
    print("=== marker-scope 自检（%d 用例）===" % len(CASES))
    print("通过 %d/%d" % (ok, len(CASES)))
    for sent, want, got, desc in bad:
        print("  FAIL 「%s」期望 %-11s 实际 %-11s %s" % (sent, want, got, desc))
    print()
    print("依据：clang-tidy NOLINT/NOLINTNEXTLINE/NOLINTBEGIN-END")
    print("      三种抑制都显式声明作用范围，没有『命中词就免检整段』这种写法。")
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
    bad = []
    void_ok = 0
    for s in sentences(text):
        v, why = judge(s)
        if v == "master_key":
            bad.append((s, why))
        elif v == "void_ok":
            void_ok += 1
    print("=== marker-scope（%s）===" % os.path.basename(a.path))
    print("  合法申报空缺：%d 处（该留）" % void_ok)
    print("  万能钥匙：%d 处" % len(bad))
    for s, why in bad:
        print("    [FAIL] 「%s」— %s" % (s[:40], why))
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
