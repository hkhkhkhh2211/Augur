#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""claim-check.py —— 说「没有 / 做到了 / 该这样判」之前，先过这一道。

## 为什么（2026-12-12 全天 16 个 commit 的错全在这三类断言上）

| 类 | 次数 | 例子 |
|---|---|---|
| A 说「没有」 | 4 | 「雷诺曼没牌库」（其实 L76 就有 36 张）/「kerykeion 没装」 |
| B 说「做到了」 | 7 | 伏吟逻辑是死代码 / 文件头写「两个口径都报」而它不报 |
| C 判错单位 | 5 | `##` 当格 / 「单门」当「格」/「格七」当门 |

**一条都不在算术上。** 所以闸也要针对这三类断言，不针对计算。

## 三个子命令，各对应一类

### A `no-claim`：搜到已知存在的东西，才许说「没有」

    py tools/claim-check.py no-claim --file <文件> --known <确知存在的词> --absent <我怀疑没有的词>

**判据**（人格助手 2026-12-12，取代「问谁的仓」）：
  「说没有之前，先用同一套搜法搜一个你确知存在的样本，搜到了才许说没有。」
它比「问谁的仓」硬：**要求交出一个「搜到了」的证据**，交不出就是没查。

### B `run-negative`：跑一个「会响」的负例

    py tools/claim-check.py run-negative

对每个判据工具喂**故意违反**的输入，要求 exit≠0。
**写了 if 判断 ≠ 会响。** 只有真喂坏输入才叫验过。

### C `unit-declare`：判阈值前先声明单位

    py tools/claim-check.py unit-declare --text "单门 ≥1200 字" --unit "门"

打印「这个阈值的单位是什么、在你的稿子里对应哪个字段」，
强制先想清楚再落数——**今天三次栽在单位上，全是因为跳过了这一步。**

退出码：0 通过；1 有问题；2 参数错
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

HERE = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable


def cmd_no_claim(a) -> int:
    """A：搜到已知存在的东西，才许说「没有」。"""
    if not os.path.exists(a.file):
        print("文件不存在：%s" % a.file)
        return 2
    text = open(a.file, encoding="utf-8", errors="replace").read()

    known_n = text.count(a.known)
    absent_n = text.count(a.absent)

    print("=== A：说「没有」前的校准 ===")
    print("  文件：%s（%d 字符）" % (os.path.basename(a.file), len(text)))
    print("  正样本「%s」：命中 %d 次" % (a.known, known_n))
    print("  待判「%s」：命中 %d 次" % (a.absent, absent_n))
    print()

    if known_n == 0:
        print("  ✗ **搜法校准失败**：连确知存在的「%s」都搜不到。" % a.known)
        print("    这说明**搜法本身有问题**（大小写/编码/路径），")
        print("    此时「%s 命中 0」**不能当作「它不存在」的证据**。" % a.absent)
        return 1

    print("  ✓ 搜法校准通过（正样本命中）")
    if absent_n == 0:
        print("  结论：「%s」在这次搜索下 **确实 0 命中**。" % a.absent)
        print()
        print("  ⚠ **但这一步过了也不许立刻说「没有」。还要过两问：**")
        print("   问① 我搜的是**文件名**还是**文件内容**？")
        print("       2026-12-12 雷诺曼那次：用了 Get-ChildItem -Filter（按名），")
        print("       而「雷诺曼」全在文件内容里（该文件实际命中 31 次）→ 必然 0。")
        print("   问② 要在**原模组仓**（divination-kit/archive-卜者-divination-kit/）")
        print("       再搜一遍吗？我的仓 ≠ 全部资料。")
        return 0
    print("  → 「%s」命中 %d 次，**不能说它没有**。" % (a.absent, absent_n))
    return 1


def cmd_run_negative(a) -> int:
    """B：跑负例，要求 exit≠0 或自检报 PASS。

    ⚠ 2026-12-12 第一版写错了判据，自己抓出来的两个假 FAIL：
      · `material-gate.py --selftest` —— **它没有 --selftest 参数**，
        自检在独立的 `material-selftest.py` 里。给错参数当然 exit=2。
      · `scan-control-audit.py` —— 它打的是「合格 9 / 假0 0」，
        **不含 "PASS" 字样**，而我判据里找 "PASS" → 误判 FAIL。

    **这是「判据靠某个词出现与否」的第三次复发。**
    改法：每个工具显式声明「成功长什么样」，不靠猜。
    """
    # (工具, 参数, 判定方式, 成功标志)
    #   "selfcheck" = 自检类，要求 exit=0 且输出含 ok_marker
    #   "mustfail"  = 应当被拒，要求 exit≠0
    TOOLS = [
        ("material-selftest.py", [], "selfcheck", "RESULT=PASS"),
        ("spread-capacity.py", ["--self-test"], "selfcheck", "通过 8/8"),
        ("lenormand-draw.py", ["--selftest"], "selfcheck", "结果：PASS"),
        ("scan-control-audit.py", [], "selfcheck", "假0 0"),
        ("corpus-quote.py", ["她其实一直放不下你"], "mustfail", None),
    ]
    print("=== B：跑负例，看它会不会响 ===")
    bad = 0
    for tool, args, mode, marker in TOOLS:
        p = os.path.join(HERE, tool)
        if not os.path.exists(p):
            print("  跳过（不存在）：%s" % tool)
            continue
        r = subprocess.run([PY, p] + args, capture_output=True, text=True,
                           encoding="utf-8", errors="replace")
        code = r.returncode
        out = r.stdout + r.stderr
        if mode == "selfcheck":
            ok = (code == 0) and (marker in out)
            detail = "" if ok else ("缺标志「%s」" % marker if code == 0 else "exit≠0")
        else:
            ok = (code != 0)
            detail = "" if ok else "该拒却过了"
        print("  %-24s exit=%-2d  %s %s" % (tool, code, "OK" if ok else "FAIL", detail))
        if not ok:
            bad += 1
            for t in out.strip().splitlines()[-3:]:
                print("        " + t)
    print()
    print("  失败 %d 个" % bad)
    return 0 if bad == 0 else 1


def cmd_unit_declare(a) -> int:
    """C：判阈值前先声明单位。"""
    print("=== C：单位声明 ===")
    print("  规则原文：%s" % a.text)
    print("  它说的单位：%s" % a.unit)
    print()
    print("  落数之前必须回答三问：")
    print("   1. 这个单位在我的稿子里**叫什么**？（不是我以为它叫什么）")
    print("   2. 稿里**有没有**这个层级？（`## 格X`？`### 一、`？标题里的【八字·格三】？）")
    print("   3. 拿一条**已知答案**的行验过一次 parser 吗？")
    print()
    print("  今天三次栽在单位上：")
    print("   · 把 `##` 当格，而真格在 `###` → 13 条不合格里大量是误判")
    print("   · 把「单门」当「格」 → 7 格全报「不足 1200 字」")
    print("   · 把「格七」当门 → 报出一行不存在的「门：格七 376 字」")
    print()
    print("  ※ 判任何一个阈值前，先跑这一条。写成文字也行，但要写下来。")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("no-claim", help="A：说「没有」之前先校准搜法")
    p.add_argument("--file", required=True)
    p.add_argument("--known", required=True, help="确知存在的词（正样本）")
    p.add_argument("--absent", required=True, help="你怀疑不存在的词")
    p.set_defaults(func=cmd_no_claim)

    p2 = sub.add_parser("run-negative", help="B：跑负例看会不会响")
    p2.set_defaults(func=cmd_run_negative)

    p3 = sub.add_parser("unit-declare", help="C：判阈值前声明单位")
    p3.add_argument("--text", required=True)
    p3.add_argument("--unit", required=True)
    p3.set_defaults(func=cmd_unit_declare)

    a = ap.parse_args()
    return a.func(a)


if __name__ == "__main__":
    sys.exit(main())
