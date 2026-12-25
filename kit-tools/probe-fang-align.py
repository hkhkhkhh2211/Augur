#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
乙本「防」逐位回查甲本：把「总量差」变成「位置」。

为什么要有这一步（2026-12-01）：
  我先犯了「两个总量差相减 → 1,057 来自别的字」的错。总量能出**不等式**，不能出**分配**。
  要判「防 替的是谁」，必须**逐位对齐**。
  而全书 52 万字逐字跑 difflib.SequenceMatcher 不现实（O(n·m)），所以改成
  **上下文锚定**：每个「防」用它左右各 K 字去甲本唯一定位，定到了才知道甲本那一格是什么字。

三条纪律（人格助手指出，照做）：
  1. **先清甲的斜杠裂缝**（词中 `/`），否则每处裂缝都会被算成一处替代/增删。
  2. **乙的「防」不许先动** —— 它就是被测对象，改了就没得测。
  3. **不用 autojunk**：本工具不用 SequenceMatcher，改锚定法，天然没有这个坑。

诚实边界：
  · 锚定法**只能覆盖「上下文唯一」的那些**；定不到的不许算作「已排除」，
    单列「未对齐」，并按三分类（两读皆通／缺上下文／文本晦涩）进人工。
  · 锚定成功也只给「甲本那一格是哪个字」，**不判谁对**——判对错仍要看上下文。

用法：
    py probe-fang-align.py --selftest
    py probe-fang-align.py [--k 14] [--show 30] [--csv out.csv]
"""
import sys
import os
import re
import csv

import zhconv

sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(HERE)
JIA = os.path.join(KIT, "corpus", "三命通会-WYG-OCR-KR3g0042.txt")
YI = os.path.join(KIT, "corpus", "三命通会-殆知阁过录-20261201.txt")

PAGE_MARK = re.compile(r"【KR3g0042_WYG_[^】]*】")
TARGET = "防"


def load(p):
    with open(p, "r", encoding="utf-8", errors="replace") as f:
        return f.read()


def clean_jia(text):
    """只去结构：页签、空白、斜杠裂缝。**不碰字形、不做繁简转换。**"""
    text = PAGE_MARK.sub("", text)
    text = text.replace("/", "")
    return re.sub(r"\s+", "", text)


def clean_yi(text):
    """只去空白。**「防」不许动。**"""
    return re.sub(r"\s+", "", text)


def build_index(jia, k):
    """
    甲本 k-gram -> 位置列表（只建一次，O(n)）。

    **索引建在归一形上，但报字取自原字。**
    原因：甲繁乙简，原字上下文根本锚不上（实测 k=14 只对齐 0.9%）。
    归一只用于**定位**；对齐成功后读的仍是 jia_raw 里那一格的**原字**。
    这与「不许在 norm 上 diff」不冲突——那条禁的是**用它产出差异**，不是禁它定位。
    """
    import zhconv
    jia_n = zhconv.convert(jia, "zh-cn")
    idx = {}
    n = len(jia_n)
    for i in range(n - k + 1):
        idx.setdefault(jia_n[i:i + k], []).append(i)
    return idx


def align_hits(yi, jia, idx, k, jia_norm=None):
    """
    对乙本每个「防」，用左侧 k 字在甲本唯一定位。
    返回 (aligned, ambiguous, unaligned)，每项是 dict。
    """
    aligned, ambiguous, unaligned = [], [], []
    for m in re.finditer(re.escape(TARGET), yi):
        p = m.start()
        left = yi[max(0, p - k):p]
        right = yi[p + 1:p + 1 + k]
        if len(left) < k:
            unaligned.append({"pos": p, "why": "左侧不足 k 字", "ctx": yi[max(0, p-20):p+20]})
            continue
        emp = zhconv.convert(left, "zh-cn")
        cands = idx.get(emp, [])
        # 用右侧再筛：候选位置之后应是 right 的开头（同样按归一形比）
        good = []
        eright = zhconv.convert(right, "zh-cn")
        for c in cands:
            q = c + k          # 对应「防」在甲本的位置
            if q < len(jia) and (len(eright) == 0 or jia_norm[q + 1:q + 1 + min(len(eright), 6)] == eright[:min(len(eright), 6)]):
                good.append(q)
        rec = {"pos": p, "ctx": yi[max(0, p - 24):p + 24]}
        if len(good) == 1:
            q = good[0]
            rec["jia_char"] = jia[q]
            rec["jia_ctx"] = jia[max(0, q - 24):q + 24]
            aligned.append(rec)
        elif len(good) > 1:
            rec["why"] = f"甲本命中 {len(good)} 处"
            ambiguous.append(rec)
        else:
            rec["why"] = "左侧 k 字在甲本找不到"
            unaligned.append(rec)
    return aligned, ambiguous, unaligned


def report(aligned, ambiguous, unaligned, show=20, csv_path=None):
    from collections import Counter
    tot = len(aligned) + len(ambiguous) + len(unaligned)
    print(f"乙本「{TARGET}」共 {tot} 处")
    print(f"  唯一定位（可判位置）：**{len(aligned)}**")
    print(f"  多处命中（需人工）：  {len(ambiguous)}")
    print(f"  未对齐（不可判）：    **{len(unaligned)}**")
    print()
    if aligned:
        c = Counter(r["jia_char"] for r in aligned)
        print("甲本对应位置的字符分布（这才是「分配」，不是残数）：")
        for ch, n in c.most_common():
            print(f"   甲作「{ch}」  {n}")
    print()
    print(f"=== 举例（前 {min(show, len(aligned))} 处）===")
    for r in aligned[:show]:
        print(f"  乙 …{r['ctx']}…")
        print(f"  甲 …{r['jia_ctx']}…   ← 甲此处作「{r['jia_char']}」")
    if unaligned:
        print(f"\n=== 未对齐举例（前 {min(6, len(unaligned))} 处，**不许算成已排除**）===")
        for r in unaligned[:6]:
            print(f"  乙 …{r['ctx']}…   （{r['why']}）")
    if csv_path:
        with open(csv_path, "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            w.writerow(["status", "yi_pos", "yi_ctx", "jia_char", "jia_ctx", "why"])
            for r in aligned:
                w.writerow(["aligned", r["pos"], r["ctx"], r["jia_char"], r["jia_ctx"], ""])
            for r in ambiguous:
                w.writerow(["ambiguous", r["pos"], r["ctx"], "", "", r.get("why", "")])
            for r in unaligned:
                w.writerow(["unaligned", r["pos"], r["ctx"], "", "", r.get("why", "")])
        print(f"\n明细已写：{csv_path}")


def selftest():
    print("=== selftest ===")
    k = 6
    # 构造迷你两本：甲用「凶」，乙用「防」
    jia = clean_jia("甲乙丙丁戊己庚辛" + "凶" + "壬癸子丑寅卯辰巳")
    yi = clean_yi("甲乙丙丁戊己庚辛" + "防" + "壬癸子丑寅卯辰巳")
    idx = build_index(jia, k)
    jn = zhconv.convert(jia, "zh-cn")
    a, amb, un = align_hits(yi, jia, idx, k, jn)
    cases = []
    cases.append(("P1 能定位到一处", len(a) == 1))
    cases.append(("P2 甲本该位置是「凶」", len(a) == 1 and a[0]["jia_char"] == "凶"))

    # 负例：乙的「防」在甲本上下文里不存在 -> 必须落 unaligned，不许被算成 aligned
    jia2 = clean_jia("别的完全不同的文字内容在这里放着测试")
    idx2 = build_index(jia2, k)
    jn2 = zhconv.convert(jia2, "zh-cn")
    a2, amb2, un2 = align_hits(yi, jia2, idx2, k, jn2)
    cases.append(("N1 上下不匹配必须落 unaligned（不许当已排除）", len(un2) == 1 and len(a2) == 0))

    # 负例：悬空目标字不能被改掉——clean_yi 只去空白
    cases.append(("N2 clean_yi 不改字形", clean_yi(" A B 防 ") == "AB防"))

    # 负例：甲本斜杠必须被清掉，否则锚点被裂缝打断
    jia3 = clean_jia("甲乙丙丁戊己庚辛/凶壬癸子丑寅卯")
    cases.append(("N3 甲本斜杠被清", "/" not in jia3))

    bad = 0
    for name, ok in cases:
        print(f"  {'PASS' if ok else 'FAIL'}  {name}")
        if not ok:
            bad += 1
    print(f"selftest: {len(cases)-bad}/{len(cases)} 通过")
    return 0 if bad == 0 else 1


def main():
    args = sys.argv[1:]
    if "--selftest" in args:
        return selftest()
    k = 14
    show = 20
    csv_path = None
    for i, a in enumerate(args):
        if a == "--k" and i + 1 < len(args):
            k = int(args[i + 1])
        if a == "--show" and i + 1 < len(args):
            show = int(args[i + 1])
        if a == "--csv" and i + 1 < len(args):
            csv_path = args[i + 1]
    jia = clean_jia(load(JIA))
    yi = clean_yi(load(YI))
    print(f"甲本 {len(jia)} 字（已清页签/空白/斜杠） / 乙本 {len(yi)} 字（仅清空白）")
    print(f"定位窗口 k={k}\n")
    idx = build_index(jia, k)
    jia_norm = zhconv.convert(jia, "zh-cn")
    aligned, ambiguous, unaligned = align_hits(yi, jia, idx, k, jia_norm)
    report(aligned, ambiguous, unaligned, show=show, csv_path=csv_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())



