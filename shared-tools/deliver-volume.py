#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""deliver-volume.py —— 付费档体量判据（总纲 §四 缺口 5 的补件）。

## 为什么（依据 `notes/占卜体系总纲-20261208.md` §1.4）

原文：「付费档体量：正文 ≥6000 字、单门 ≥1200、可核件 8 项……
作业单自己写「字数用脚本数，不用估」，**脚本未写 ← 缺口**。」

## ⚠ 本文件犯过两次同一个错，都记在这里（第三次不许再犯）

**第一次**：把「单门 ≥1200」的**门**当成了**格**，7 格逐格报「不足 1200」。
但规范说的「门」是八字/紫微/星盘这一层，一格 300 多字是正常的。→ 改按门归并。

**第二次**：按 `＋` 拆门号，`星盘·格六＋格七` 拆出 `格七` 当成第二个门，
报出一行不存在的「门：格七 376 字」。→ 拆出部分以「格」开头就丢。

**第三次（2026-12-12，人格助手实测抓的，最严重）**：
本脚本**自己实现了一套「什么算格」**（只认 `## 格X`），而真实交付写 `### 一、…`。
拿 `交付-该不该表白-20261204.md`（明明有 5 个 `###` 格）跑：

    格数 0 ｜ 门数 0 ｜ exit=0

**数不到东西却报成功——这就是今晚第七次同形状的「假 0」。**
根因不是词写错了，是**单位定义有两份**：`material-gate.py` 认 `### + 含落到`，
本脚本认 `## 格X`。两份必然漂移。

**修法**：不在这里重写判据，**直接 import `material-gate.sections()`**。
一套定义，两处使用。它认几格，这里就数几格。
外加三态：**格数 0 → exit 2 不可判**（分母为 0 不许报成功）。

## 口径

- **正文** = 去标题行、code fence、表格行、引用行 `>`、分隔线，以及骨架段
  （`【题目对齐】/【文体】/【骨架】/【场景】/【限度】/【口径】` 开头）。
- **字数** = 去空白字符数（中文按字，英文按字符，不折算词）。
- **单门字数** = 该门下所有格的正文之和（门从 `【八字·格三】` 这类标签取，或格标题里的门名）。

## 用法

    py tools/deliver-volume.py <稿.md>
    py tools/deliver-volume.py <稿.md> --paid      # 按付费档阈值判

退出码：0 达标；1 未达标；2 不可判（读不到 / 正文 0 字 / 认不出任何一格）
"""
from __future__ import annotations

import argparse
import importlib.util
import os
import re
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

PAID_BODY = 6000
PAID_DOOR = 1200
PAID_ITEMS = 8

SKELETON = re.compile(r"^【(题目对齐|文体|骨架|场景|限度|口径)】")
MEN_TAG = re.compile(r"【([^】]+)】")
MEN_HEAD = re.compile(r"^([\u4e00-\u9fff]{2,3})[·・]")

# ── 单位只有一份：借 material-gate 的格定义 ────────────────
_HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location(
    "mg", os.path.join(_HERE, "material-gate.py"))
mg = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mg)


def body_text(text: str) -> str:
    """正文：去掉标题/代码/表格/引用/骨架段后的纯文本。"""
    out: list[str] = []
    in_code = False
    for ln in text.splitlines():
        s = ln.strip()
        if s.startswith("```"):
            in_code = not in_code
            continue
        if in_code:
            continue
        if not s or s.startswith(("#", "|", "---", ">")):
            continue
        if SKELETON.match(s):
            continue
        out.append(s)
    return "".join(out)


def base_doors(head: str, men: str) -> list[str]:
    """从格标题或门名里取出**门**（不是格）。

    `八字·格三` → 八字 ｜ `星盘·格六＋格七` → 星盘 ｜ `紫微·格六＋八字·格四` → 紫微, 八字
    以「格」开头的部分是格号，丢掉。
    """
    tag = MEN_TAG.search(head)
    raw = tag.group(1) if tag else men
    out: list[str] = []
    for part in re.split(r"[＋+]", raw):
        p = part.strip()
        if not p or p in ("通用",):
            continue
        if p.startswith("格") or re.match(r"^第\s*[0-9一二三四五六七八九十]+", p):
            continue
        m = MEN_HEAD.match(p) or re.match(r"^([\u4e00-\u9fff]{2,3})", p)
        if m:
            d = m.group(1)
            if d not in out:
                out.append(d)
    return out


def nchars(s: str) -> int:
    return len(re.sub(r"\s", "", s))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("path")
    ap.add_argument("--paid", action="store_true", help="按付费档阈值判定")
    a = ap.parse_args()
    if not os.path.exists(a.path):
        print("文件不存在：%s" % a.path)
        return 2

    text = open(a.path, encoding="utf-8", errors="replace").read()
    nb = nchars(body_text(text))
    if nb == 0:
        print("FAIL  不可判：正文 0 字（口径：去标题/表/引用/骨架段后）")
        return 2

    # 格：用 material-gate 的同一套定义（`## 格X` 与 `### + 含落到` 都认）
    secs, saw_heading = mg.sections(text)
    # ⚠ 兜底格不是格（2026-12-12 实测）。
    # `sections()` 认不出格时会把**整篇当一格**交出去——那对闸是对的
    # （宁可判错也不许放过），但对**统计**是「假 1」，和假 0 一样假。
    # 兜底格的标志：head 为空字符串。
    real = [s for s in secs if s[2]]
    if not real:
        print("=== 体量（%s）===" % os.path.basename(a.path))
        print("  正文 %d 字" % nb)
        print("FAIL  不可判：认不出任何一格（分母为 0，不许报成功）。")
        if saw_heading:
            print("      稿里有标题，但没有一节符合「格」的结构定义。")
            print("      先跑 `py tools/material-gate.py <稿>` 看它的诊断；")
            print("      不要在这里另写一套格定义（本文件第三次栽的就是这个）。")
        else:
            print("      稿里连标题都没有。")
        return 2
    secs = real

    cells = []
    for body, men, head in secs:
        cells.append((head or men, men, nchars(body), base_doors(head, men)))

    by_door: dict[str, int] = {}
    for _h, _m, n, ds in cells:
        for d in ds:
            by_door[d] = by_door.get(d, 0) + n

    print("=== 体量（%s）===" % os.path.basename(a.path))
    print("  正文 %d 字（口径：去空白字符，含中英）" % nb)
    print("  ── 逐格（格定义借 material-gate.sections）──")
    for h, _m, n, _ds in cells:
        print("    %-30s %5d 字" % (h[:30], n))
    print("  ── 逐门（判「单门 ≥1200」用这一层）──")
    for k, n in sorted(by_door.items(), key=lambda x: -x[1]):
        print("    %-22s %5d 字" % (k, n))

    items = len(re.findall(r"可证伪|失效条件|应期|算我错|这一格错", text))
    print("  可核件 %d 项（口径：可证伪/失效条件/应期/算我错/这一格错 的出现次数）" % items)
    print("  格数 %d ｜ 门数 %d" % (len(cells), len(by_door)))

    if not a.paid:
        return 0

    bad = []
    if nb < PAID_BODY:
        bad.append("正文 %d < %d" % (nb, PAID_BODY))
    thin = [k for k, n in by_door.items() if n < PAID_DOOR]
    if thin:
        bad.append("单门不足 %d 字：%s" % (PAID_DOOR, "／".join(
            "%s(%d)" % (k, by_door[k]) for k in thin)))
    if items < PAID_ITEMS:
        bad.append("可核件 %d < %d" % (items, PAID_ITEMS))
    if bad:
        print("\n未达付费档：")
        for b in bad:
            print("  - " + b)
        return 1
    print("\n达付费档（正文 ≥%d／单门 ≥%d／可核件 ≥%d）" % (PAID_BODY, PAID_DOOR, PAID_ITEMS))
    return 0


if __name__ == "__main__":
    sys.exit(main())
