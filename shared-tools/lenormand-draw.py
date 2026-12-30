#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lenormand-draw.py —— 雷诺曼 36 张抽牌（含 timing，唯一能给时间刻度的牌种）。

## 为什么

2026-12-12 夜里，我对主人说过这句话：

> 「雷诺曼牌库全仓零结果」

**这是错的。** `抽牌模组.py` L76 就是 `_RAW_LENORMAND`，36 张，字段
`id / name_cn / core / timing / signal` 全部齐备，**36/36 都有 timing**。
`decks/lenormand-timing.md`（6,755 B）也是从它原样抽出来的全表。

**我为什么会搜不到**：我搜的是「雷诺曼」这三个中文字，
而变量名和文件名是英文 `lenormand` / `_RAW_LENORMAND`，牌名是「骑士」「四叶草」「船」。
**搜的是我以为的字，不是库里存的字。** 这和「迟讷/遲訥」是同一个病。

## 判据（人格助手 2026-12-12 给的可执行版，取代我原先的「问谁的仓」）

> **说「没有」之前，先用同一套搜法搜一个你确知存在的样本，搜到了才许说没有。**

今晚实测：搜「雷诺曼」0 命中 → 用同一套搜法搜「塔罗」→ 命中 →
说明**搜法没问题、词选错了** → 换牌名（镰刀/鹳/狐狸）→ 36 张出来。
**它比「问谁的仓」硬：它要求你交出一个「搜到了」的证据。**

## 使用纪律（抄自 decks/lenormand-timing.md，一字未改）

1. **timing 是经验区间，不是承诺。**
2. **多张时间牌按序列读，不叠加、不压缩**——不许求交集后收窄成更短的承诺。
3. **塔罗位永远不给日期**，只给成熟度；**日期只从雷诺曼 timing 来**。
4. 给不出时间窗时，先确认牌库到底有没有这个字段，不要先断言这副牌不给刻度。

## 用法

    py tools/lenormand-draw.py --n 3 --entropy
    py tools/lenormand-draw.py --n 3 --seed "正缘|2026-12-12"
    py tools/lenormand-draw.py --selftest

退出码：0 正常；1 自检失败；2 参数错
"""
from __future__ import annotations

import argparse
import hashlib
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
DECK_PATH = os.path.join(HERE, "lenormand-36.json")


def load_deck() -> list[dict]:
    """Read the verified B8 _RAW_LENORMAND data without importing archived code."""
    try:
        with open(DECK_PATH, encoding='utf-8-sig') as source:
            deck = json.load(source)
    except (OSError, ValueError) as exc:
        raise SystemExit(f'UNVERIFIED 雷诺曼牌库不可读：{exc}') from exc
    if not isinstance(deck, list) or len(deck) != 36:
        raise SystemExit('UNVERIFIED 雷诺曼牌库须含 36 张牌')
    fields = {'id', 'name_cn', 'core', 'timing', 'signal'}
    for position, card in enumerate(deck, 1):
        if not isinstance(card, dict) or set(card) != fields or any(
                not isinstance(value, str) or not value.strip() for value in card.values()):
            raise SystemExit(f'UNVERIFIED 第 {position} 张牌字段不完整或类型错误')
        if card['id'] != f'len-{position:02d}':
            raise SystemExit(f'UNVERIFIED 第 {position} 张牌编号或顺序错误')
    if fingerprint(deck) != 'EA47F330':
        raise SystemExit('UNVERIFIED 雷诺曼牌名与已核牌序不符')
    return deck


def stream(seed: str, nbytes: int) -> bytes:
    """确定性字节流：同 seed 必得同结果。"""
    out = b""
    c = 0
    while len(out) < nbytes:
        out += hashlib.sha256(("%s|%d" % (seed, c)).encode("utf-8")).digest()
        c += 1
    return out[:nbytes]


def draw(deck: list[dict], seed: str, n: int) -> list[dict]:
    """Fisher-Yates。雷诺曼不读正逆（36 张无逆位传统），故不掷正逆。"""
    idx = list(range(len(deck)))
    need = len(idx) * 4
    s = stream(seed, need)
    p = 0
    for i in range(len(idx) - 1, 0, -1):
        j = int.from_bytes(s[p:p + 4], "big") % (i + 1)
        p += 4
        idx[i], idx[j] = idx[j], idx[i]
    return [deck[i] for i in idx[:n]]


def fingerprint(deck) -> str:
    blob = "|".join("%s:%s" % (c["id"], c["name_cn"]) for c in deck)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()[:8].upper()


def run_selftest() -> int:
    bad = 0
    deck = load_deck()
    print("== 自检 ①：牌库 ==")
    ok1 = len(deck) == 36
    ok2 = len({c["id"] for c in deck}) == 36
    ok3 = all(c.get("timing") for c in deck)
    for name, ok in (("36 张", ok1), ("id 唯一", ok2), ("36/36 有 timing", ok3)):
        print("   %-16s %s" % (name, "PASS" if ok else "**FAIL**"))
        bad += 0 if ok else 1

    print("== 自检 ②：可复现 ==")
    a = [c["id"] for c in draw(deck, "同一个种子", 5)]
    b = [c["id"] for c in draw(deck, "同一个种子", 5)]
    c = [c["id"] for c in draw(deck, "另一个种子", 5)]
    ok = (a == b) and (a != c)
    print("   同种子同结果 / 异种子异结果  %s" % ("PASS" if ok else "**FAIL**"))
    bad += 0 if ok else 1

    print("== 自检 ③：timing 必须非空（这是本牌种唯一的用处）==")
    miss = [x["name_cn"] for x in deck if not x.get("timing")]
    print("   缺 timing 的牌：%s" % (miss or "无"))
    bad += 1 if miss else 0

    print()
    print("结果：%s（失败 %d）" % ("PASS" if bad == 0 else "FAIL", bad))
    return 0 if bad == 0 else 1


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=3)
    ap.add_argument("--seed")
    ap.add_argument("--entropy", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()

    if a.selftest:
        return run_selftest()

    deck = load_deck()
    if a.entropy:
        seed = "ENTROPY:%s" % os.urandom(32).hex()
        print("熵源：os.urandom(32) —— 调用方无法预设或微调措辞")
    elif a.seed:
        seed = a.seed
    else:
        print("要么给 --seed，要么 --entropy（推荐）")
        return 2

    if not 1 <= a.n <= 36:
        print("--n 必须在 1..36")
        return 2

    print("种子：%s" % seed)
    print("牌库：雷诺曼 36 张／指纹 %s" % fingerprint(deck))
    print("抽牌：%d 张" % a.n)
    print()
    for i, c in enumerate(draw(deck, seed, a.n), 1):
        print("%d. %-6s timing=%-12s" % (i, c["name_cn"], c["timing"]))
        print("   core：%s" % c["core"])
        print("   signal：%s" % c["signal"])
    print()
    print("※ 使用纪律（抄自 decks/lenormand-timing.md）：")
    print("  1. timing 是经验区间，不是承诺。")
    print("  2. 多张时间牌按序列读，不叠加、不压缩——不许求交集后收窄。")
    print("  3. 塔罗位永远不给日期，只给成熟度；日期只从这里来。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
