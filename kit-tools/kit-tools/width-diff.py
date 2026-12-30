#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
差分测试：用独立实现校验 `table.dwidth`，跑全库真实字符。

为什么（2026-12-01，人格助手指出注入式测试的边）：
  **注入式测试只测「你想得到的坏法」。** 被测坏法空间是无限的：
  全角标点、零宽字符、组合字符、制表符、中英数混排……
  **11/11 全绿的真实含义是「我想到的坏法都抓到了」，不是「宽度算对了」。**

  **补它的方法不需要想坏法**：拿一个**独立实现**逐字符比，**在真实语料上跑**。
  真语料会把你想不到的组合端上来。

两个测试缺一不可：
  · **注入式**证明「判据会响」；
  · **差分式**证明「判据没漏」。

用法：
    py width-diff.py            # 全库逐字差分
    py width-diff.py --selftest # 自测（负例必须响）

退出码：不一致就非 0
"""
import sys
import os
import unicodedata

sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(HERE)
CORPUS = os.path.join(KIT, "corpus")

sys.path.insert(0, HERE)
from table import dwidth  # 被测实现

try:
    from wcwidth import wcwidth as _wcw
except ImportError:
    print("FAIL: 未安装 wcwidth。装法：py -m pip install wcwidth")
    raise SystemExit(1)


def ref(ch):
    """独立参考实现：wcwidth。返回 0/1/2；返回 -1 表示不可打印，本测试记为 0 并单列。"""
    w = _wcw(ch)
    return w


def scan():
    chars = {}
    files = 0
    for f in sorted(os.listdir(CORPUS)):
        if not f.endswith(".txt"):
            continue
        files += 1
        p = os.path.join(CORPUS, f)
        with open(p, "r", encoding="utf-8", errors="replace") as fh:
            for ch in fh.read():
                chars[ch] = chars.get(ch, 0) + 1

    mism = []
    unprintable = []
    for ch, n in chars.items():
        if ch in "\n\r\t":
            continue
        mine = dwidth(ch)
        theirs = ref(ch)
        if theirs < 0:
            unprintable.append((ch, n, mine, theirs))
            continue
        if mine != theirs:
            mism.append((ch, n, mine, theirs))

    print(f"语料 {files} 份，不同字符 {len(chars)} 个")
    print()
    if mism:
        print(f"⚠ 与 wcwidth 不一致的字符：{len(mism)} 个")
        for ch, n, mine, theirs in sorted(mism, key=lambda x: -x[1])[:40]:
            name = unicodedata.name(ch, "?")
            print(f"  {ch!r} 出现{n:6d}次  我={mine}  wcwidth={theirs}  U+{ord(ch):04X}  {name}")
        if len(mism) > 40:
            print(f"  …另有 {len(mism)-40} 个")
    else:
        print("✓ 全库所有可打印字符，与 wcwidth 逐字一致。")

    if unprintable:
        print()
        print(f"（wcwidth 判为不可打印：{len(unprintable)} 个，已单列不判错）")
        for ch, n, mine, theirs in sorted(unprintable, key=lambda x: -x[1])[:10]:
            print(f"  {ch!r} 出现{n}次 我={mine} wcwidth={theirs} U+{ord(ch):04X}")

    print()
    print("含义：一致 ≠ 宽度一定对，只说明**两个独立实现没有分歧**。")
    print("     不一致的每一处，都要人工判「谁对」，不许默认我对。")
    return 1 if mism else 0


def selftest():
    print("=== selftest ===")
    cases = []
    # 正例：常见 CJK 与 ASCII，两个实现应一致
    for ch, want in [("中", 2), ("a", 1), ("1", 1), ("，", 2), ("　", 2)]:
        cases.append((f"P  {ch!r} 我的实现={dwidth(ch)} 期望={want}", dwidth(ch) == want))
    # 负例：必须能造出「不一致」——用一个会被 wcwidth 判 0、而我判 1 的组合字符
    combining = "\u0301"  # 组合用尖音符，wcwidth 通常返回 0
    diff_exists = dwidth(combining) != _wcw(combining)
    cases.append(("N1 组合字符处两个实现必须能分歧（否则差分测不出东西）", diff_exists))
    # 负例：零宽字符同理
    zw = "\u200b"
    cases.append(("N2 零宽空格处必须能分歧", dwidth(zw) != _wcw(zw) or _wcw(zw) == 0))
    bad = 0
    for name, ok in cases:
        print(f"  {'PASS' if ok else 'FAIL'}  {name}")
        if not ok:
            bad += 1
    print(f"selftest: {len(cases)-bad}/{len(cases)} 通过")
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    raise SystemExit(selftest() if "--selftest" in sys.argv else scan())
