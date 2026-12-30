#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gate-fp-test.py —— 误报率护栏：在「已知全对」的样本上，闸一个都不许 FAIL。

## 为什么（2026-12-12 人格助手给的最后一条）

他原话：

> 「你今天 `ganzhi-check` 连修三次假阳性、卦名误报两次、旬空误报六次——
>   **每次都是修完就算过，没有一次量过『在已知正确的样本上它会误报几次』。**
>   建议：每道闸配一份**已知全对的样本**，要求闸在上面**零 FAIL**。
>   这是唯一能让『我修好了』变成可证伪的办法。」

**这条补上了我今天所有闸缺的那一关。**

我今天补了十几道闸，每一道都只验过「它能抓错」（负例），
**没有一道验过「它不误抓对」（假阳性）**——而假阳性恰好是我今天最频繁的错：

| 闸 | 假阳性次数 |
|---|---|
| ganzhi-check | 3（`日/月`、区间终点、`**`） |
| 卦名核对 | 2（`**` 未剥、全角空格） |
| 旬空核对 | 6（顿号截断、跨行抓错日柱） |

**闸会响不等于闸对。** 会响只证明它能抓错，不证明它不抓对。

## 判据

**在「已知全对」的样本上跑，要求 0 FAIL。**
任何一个 FAIL 都算假阳性，必须修到 0 才算这道闸能用。

## 用法

    py tools/gate-fp-test.py
    py tools/gate-fp-test.py --rebuild     # 重建已知全对样本

退出码：0 零假阳性；1 有假阳性；2 无样本/缺库
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
GOLDEN = os.path.join(ROOT, ".botharness", "golden-ganzhi.json")
PY = sys.executable


def build_golden() -> int:
    """扫全部稿子，把「日期（干支）」里**权威库确认正确**的挑出来做样本。"""
    try:
        from lunar_python import Solar
    except ImportError:
        print("缺 lunar_python，无法建样本")
        return 2
    import re
    PAT = re.compile(r"(20\d\d)-(\d{1,2})-(\d{1,2})[（(\s]*\s*"
                     r"([甲乙丙丁戊己庚辛壬癸][子丑寅卯辰巳午未申酉戌亥])")
    files = []
    for r in ("divination-kit/交付", ".botharness"):
        for root, _, fs in os.walk(os.path.join(ROOT, r)):
            for f in fs:
                if f.endswith(".md"):
                    files.append(os.path.join(root, f))
    golden = []
    for p in files:
        try:
            t = open(p, encoding="utf-8", errors="replace").read()
        except OSError:
            continue
        for m in PAT.finditer(t):
            y, mo, d, c = m.groups()
            try:
                real = Solar.fromYmdHms(int(y), int(mo), int(d), 12, 0, 0) \
                    .getLunar().getDayInGanZhi()
            except Exception:
                continue
            if real == c:
                golden.append({"file": os.path.basename(p),
                               "date": "%s-%s-%s" % (y, mo, d), "gz": c})
    os.makedirs(os.path.dirname(GOLDEN), exist_ok=True)
    json.dump(golden, open(GOLDEN, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("已建样本 %d 条 → %s" % (len(golden), GOLDEN))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rebuild", action="store_true")
    a = ap.parse_args()

    if a.rebuild or not os.path.exists(GOLDEN):
        rc = build_golden()
        if rc != 0:
            return rc

    golden = json.load(open(GOLDEN, encoding="utf-8"))
    if not golden:
        print("样本为空——不可判（分母为 0 不许报成功）")
        return 2

    print("=== 误报率护栏（%d 条已知全对的干支断言）===" % len(golden))
    print("要求：在**正确**的样本上，闸必须 0 FAIL。")
    print()

    # 把已知正确的断言拼成一份稿，喂给 ganzhi-check
    lines = ["# 误报率测试稿", ""]
    for g in golden:
        lines.append("%s（%s日）" % (g["date"], g["gz"]))
    text = "\n".join(lines) + "\n"

    tf = tempfile.NamedTemporaryFile("w", suffix=".md", delete=False,
                                     encoding="utf-8")
    tf.write(text)
    tf.close()
    try:
        r = subprocess.run([PY, os.path.join(HERE, "ganzhi-check.py"), tf.name],
                           capture_output=True, text=True,
                           encoding="utf-8", errors="replace")
        fails = [l for l in r.stdout.splitlines() if "[FAIL]" in l]
        print("ganzhi-check 在样本上 FAIL 数：%d" % len(fails))
        for f in fails[:10]:
            print("   " + f.strip()[:90])
        if not fails:
            print()
            print("PASS  零假阳性——这道闸可以用。")
            return 0
        print()
        print("FAIL  有 %d 处假阳性：它把正确的判成错的。" % len(fails))
        print("      **闸会响不等于闸对。** 修到 0 才算这道闸能用。")
        return 1
    finally:
        os.unlink(tf.name)


if __name__ == "__main__":
    sys.exit(main())
