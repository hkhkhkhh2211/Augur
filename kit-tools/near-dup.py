#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
近似查重：抓「同书异本」，补 SHA256 抓不到的那一级。

为什么需要（2026-12-01，人格助手指出）：
  SHA256 只能抓**完全相同的重复**。但本库里有「同书、同底本、一为另一的下游加工」的成对文件
  （`三命通会-WYG-OCR-KR3g0042` 与 `三命通会-殆知阁过录`）——**哈希不同，去重会把它俩都留下**。
  于是「命中书数」这个分母里，仍然装着一本书的两个本子。

  **所以去重要两级**：
    ① 哈希级（字节完全相同）——已做
    ② **近似级**（本文）——用归一形 + bottom-k shingle sketch 抓「同书异本」

方法：
  · 语料先归一（繁→简），只去空白；
  · 取 k-字（默认 k=10）shingle，哈希后保留**最小的 K 个**（bottom-k sketch）；
  · 两文的相似度用 sketch 重叠率估计（Jaccard 的稳定估计）；
  · 超过阈值即成对报出。

边界（必须同报）：
  · **这是估计，不是证明。** 报出的对子只是「疑似同一文本」，须人确认。
  · **同书异本多数不会 100% 相似**（下游有加工），所以阈值不能定太高，否则抓不到。
    也因此**误报必然存在**，本工具只产出候选。

用法：
    py near-dup.py --selftest
    py near-dup.py [--k 10] [--sketch 128] [--thres 0.30]
"""
import sys
import os
import re
import hashlib

sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(HERE)
CORPUS = os.path.join(KIT, "corpus")


def norm(path):
    """归一 + 只去空白。归一是为了抓同书异本（一繁一简）。"""
    import zhconv
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        t = f.read()
    t = re.sub(r"\s+", "", t)
    return zhconv.convert(t, "zh-cn")


def sketch(text, k, size):
    """bottom-k 最小哈希 sketch。"""
    if len(text) < k:
        return set()
    hs = set()
    for i in range(len(text) - k + 1):
        h = hashlib.blake2b(text[i:i + k].encode("utf-8"), digest_size=8).digest()
        hs.add(h)
    return set(sorted(hs)[:size])


def jaccard_est(a, b):
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def containersize(text, k, size):
    """储器大小受文本长度限制时，k 太小的 sketch 会天然高相似——算出上界提示。"""
    n = max(0, len(text) - k + 1)
    return min(size, n)


def scan(k=10, size=128, thres=0.30, verbose=True):
    files = sorted(f for f in os.listdir(CORPUS) if f.endswith(".txt"))
    docs = []
    for f in files:
        p = os.path.join(CORPUS, f)
        t = norm(p)
        n = max(0, len(t) - k + 1)
        docs.append({
            "name": f,
            "len": len(t),
            "cap": min(size, n),      # 该文实际储存器大小
            "sk": sketch(t, k, size),
        })
    pairs = []
    for i in range(len(docs)):
        for j in range(i + 1, len(docs)):
            a, b = docs[i], docs[j]
            # 两边 sketch 都没填满时，相似度不可靠，跳过并计数
            if a["cap"] < size or b["cap"] < size:
                continue
            s = jaccard_est(a["sk"], b["sk"])
            if s >= thres:
                pairs.append((s, a["name"], b["name"]))
    pairs.sort(reverse=True)
    if verbose:
        print(f"语料 {len(docs)} 份，k={k}，sketch={size}，阈值 {thres}")
        skipped = sum(1 for d in docs if d["cap"] < size)
        print(f"因文本过短(<{k+size})被跳过求对的: {skipped} 份")
        print()
        if not pairs:
            print("未发现近似同文本对。")
        else:
            print(f"疑似同文本对 {len(pairs)} 组：")
            for s, a, b in pairs:
                print(f"  {s:.3f}  {a}")
                print(f"         {b}")
        print()
        print("提醒：这是**估计**。同书异本不会 100% 相似，故阈值定低必然带误报；只作候选，须人确认。")
    return pairs


def selftest():
    print("=== selftest ===")
    import tempfile
    cases = []
    k, size = 6, 64

    def sk_of(s):
        return sketch(re.sub(r"\s+", "", s), k, size)

    # **测试数据必须用变化的字符**：若用「甲」*200，shingle 集合只有 1 个元素，
    # 指纹退化，测出来的相似度没有意义（我第一版就是这么错的）。
    base = "".join(chr(0x4E00 + i) for i in range(400))
    a = sk_of(base)
    # 正例：只差末尾 5 字 → 高相似
    b = sk_of(base[:-5] + "".join(chr(0x9000 + i) for i in range(5)))
    cases.append(("P1 近同文本应高相似(>0.5)", jaccard_est(a, b) > 0.5))

    # 负例：完全换一批字 → 应低相似
    c = sk_of("".join(chr(0x9000 + i) for i in range(400)))
    cases.append(("N1 完全不同文本应低相似(<0.1)", jaccard_est(a, c) < 0.1))

    # 负例：重复文本指纹退化 —— 必须能被识别（元素数远小于 k 覆盖）
    deg = sk_of("甲" * 200)
    cases.append(("N2b 重复文本 shingle 退化(元素数应远小于窗口数)", len(deg) < 5))

    # 负例：太短文本 sketch 未填满 → 必须被 cap 拦掉（不许给出虚高相似）
    short = "甲乙丙丁"
    cap = containersize(short, k, size)
    cases.append(("N2 过短文本 cap 小于 sketch 尺寸(须被跳过)", cap < size))

    bad = 0
    for name, ok in cases:
        print(f"  {'PASS' if ok else 'FAIL'}  {name}")
        if not ok:
            bad += 1
    print(f"selftest: {len(cases)-bad}/{len(cases)} 通过")
    return 0 if bad == 0 else 1


def main():
    a = sys.argv[1:]
    if "--selftest" in a:
        return selftest()
    k, size, thres = 10, 128, 0.30
    for i, x in enumerate(a):
        if x == "--k" and i + 1 < len(a):
            k = int(a[i + 1])
        if x == "--sketch" and i + 1 < len(a):
            size = int(a[i + 1])
        if x == "--thres" and i + 1 < len(a):
            thres = float(a[i + 1])
    scan(k, size, thres)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

