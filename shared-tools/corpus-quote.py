#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""corpus-quote.py —— 「引号里的词是不是真在库里」的内容判据。

## 为什么（2026-12-12，人格助手给的判据）

我原先卡「取象句」用的是**形式判据**：引号里有东西就算引了底本。
他一句话打回：「象：『她一直放不下你』」也带引号，照样穿。

**正解：把引号内容拿去全库搜，命中 ≥1 才算引了。这是内容判据。**

## 但他说的一句我要纠正（核过才敢写）

他说「你稿里写简体「迟讷」，闸拿简体去繁体库里搜是搜不到的」。
**实测相反**：
  · `三命通会-殆知阁过录-20261201.txt` 里 **繁体「遲訥」= -1（不存在）**，
    **简体「迟讷」= offset 168079**（就是 @168079，位置他记对了）；
  · `corpus-norm/` 版本同样是简体（168094）。
**所以这座库本身就是简体过录，简繁并不是这个 case 的病根。**
这个纠正很重要，因为「简繁搜不到」会让我去加一个没用的繁简转换层。

## 用法

    py tools/corpus-quote.py "迟讷"          # 单条
    py tools/corpus-quote.py --file 稿.md    # 抽出稿里所有「」内容逐条核

退出码：0 全部命中；1 有未命中；2 参数错
"""
from __future__ import annotations

import argparse
import glob
import os
import re
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.normpath(os.path.join(HERE, os.pardir))

# 只扫经部底本，不扫我自己写的笔记（自己写的当然「搜得到」，那是自证）
CORPUS_GLOBS = [
    os.path.join(KIT, "corpus", "*.txt"),
    os.path.join(KIT, "corpus-norm", "*.txt"),
]

_cache: dict[str, str] = {}


def load_corpus() -> dict[str, str]:
    if _cache:
        return _cache
    for pat in CORPUS_GLOBS:
        for p in glob.glob(pat):
            try:
                _cache[p] = open(p, encoding="utf-8", errors="replace").read()
            except OSError:
                continue
    return _cache


def search(term: str) -> list[tuple[str, int]]:
    hits = []
    for p, t in load_corpus().items():
        i = t.find(term)
        if i >= 0:
            hits.append((os.path.basename(p), i))
    return hits


def quotes(text: str) -> list[str]:
    out = []
    for m in re.finditer(r"[「『]([^」』]{2,24})[」』]", text):
        q = m.group(1).strip()
        if q and q not in out:
            out.append(q)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("term", nargs="?")
    ap.add_argument("--file")
    a = ap.parse_args()

    n_files = len(load_corpus())
    if n_files == 0:
        print("库为空：%s" % " / ".join(CORPUS_GLOBS))
        return 2
    total_chars = sum(len(v) for v in _cache.values())
    print("=== 库：%d 个底本 / %d 字 ===" % (n_files, total_chars))

    terms: list[str] = []
    if a.file:
        if not os.path.exists(a.file):
            print("文件不存在：%s" % a.file)
            return 2
        terms = quotes(open(a.file, encoding="utf-8", errors="replace").read())
        if not terms:
            print("稿里没有「」引文，无从核")
            return 2
    elif a.term:
        terms = [a.term]
    else:
        print("给一个词，或 --file <稿.md>")
        return 2

    miss = 0
    for t in terms:
        h = search(t)
        if h:
            print("  HIT  %-20s %s @%d" % (t, h[0][0], h[0][1]))
        else:
            miss += 1
            print("  MISS %-20s 全库 0 命中" % t)
    print("\n命中 %d / %d ｜ 未命中 %d" % (len(terms) - miss, len(terms), miss))
    return 0 if miss == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
