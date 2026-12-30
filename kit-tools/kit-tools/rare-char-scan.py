#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
罕见字密度扫描：给「干净」的过录本做体检。

为什么（2026-12-01）：
  乙本（殆知阁过录）**看起来比甲本干净**——它没有甲本那种满篇斜杠裂缝、繁简统一、可读性高。
  我因此给了它 4a+。后来证明：**那份「干净」是 fallback 的产物**——
  认不出的罕见异体字被一律输出成同一个默认字（本例是「防」），
  于是文本更通顺，但**把内容抹平了**。

  乙本 CJK 扩展A区字数为 **0**，甲本 1,524。**一份明清古籍抄本，扩展区为 0 是可疑的，不是优秀。**

指标：**罕见字密度** = 扩展区字数 / 总字数。
  · 可**单本**计算，不需要对照本 —— 这是它比「存活率」更实用的地方；
  · 方向与可读性**相反**：越「干净」越可疑；
  · **= 0 只是一个红旗，不是罪状**：有的底本本来就经人整理过、把异体改成通行字，
    那是**有意的整理**，不是 fallback。**红旗只负责叫停，不负责定罪。**

用法：
    py rare-char-scan.py                # 扫 corpus/ 全部
    py rare-char-scan.py --zero-only    # 只看密度为 0 的
    py rare-char-scan.py --selftest
"""
import sys
import os
import re

sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(HERE)
CORPUS = os.path.join(KIT, "corpus")

# 非通用字区：CJK 扩展A（㐀-䶿）、扩展B及以后、以及兼容补充
def is_rare(ch):
    o = ord(ch)
    return (
        0x3400 <= o <= 0x4DBF      # 扩展A
        or 0x20000 <= o <= 0x3134F  # 扩展B-G
        or 0xF900 <= o <= 0xFAFF    # 兼容表意字
        or 0x2E80 <= o <= 0x2EFF    # 部首补充
    )


def density(path):
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        t = f.read()
    t = re.sub(r"\s+", "", t)
    n = len(t)
    if n == 0:
        return None
    rare = sum(1 for c in t if is_rare(c))
    return n, rare, rare / n


def scan(zero_only=False):
    rows = []
    for name in sorted(os.listdir(CORPUS)):
        if not name.endswith(".txt"):
            continue
        r = density(os.path.join(CORPUS, name))
        if r is None:
            continue
        n, rare, d = r
        if zero_only and rare > 0:
            continue
        rows.append((name, n, rare, d))
    rows.sort(key=lambda x: (-x[3], x[0]))
    print(f"{'文件':46s} {'字数':>8s} {'罕见字':>7s} {'密度':>8s}")
    print("-" * 74)
    zero = 0
    for name, n, rare, d in rows:
        flag = ""
        if rare == 0:
            flag = "  ← 密度 0（红旗）"
            zero += 1
        print(f"{name[:44]:46s} {n:8d} {rare:7d} {d*100:7.4f}%{flag}")
    print()
    print(f"合计 {len(rows)} 份；密度为 0 的 {zero} 份。")
    print("说明：密度 0 只是**红旗**，不是罪状——有意整理异体也会造成 0。")
    print("      但若同一部书有对照本且对照本非 0，则该本极可能用了 fallback。")
    return 0


def selftest():
    print("=== selftest ===")
    cases = []
    cases.append(("P1 扩展A字被认出", is_rare("㓙")))
    cases.append(("P2 扩展A字被认出（䶿边界内）", is_rare("䶿")))
    cases.append(("N1 常用字不误判", not is_rare("防")))
    cases.append(("N2 常用繁简都不误判", not (is_rare("斷") or is_rare("断"))))
    cases.append(("N3 扩展B被认出", is_rare(chr(0x20000))))
    bad = 0
    for name, ok in cases:
        print(f"  {'PASS' if ok else 'FAIL'}  {name}")
        if not ok:
            bad += 1
    print(f"selftest: {len(cases)-bad}/{len(cases)} 通过")
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        raise SystemExit(selftest())
    raise SystemExit(scan(zero_only="--zero-only" in sys.argv))
