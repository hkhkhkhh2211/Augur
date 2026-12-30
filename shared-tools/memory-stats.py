#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""memory-stats.py —— 生成 MEMORY.md 的应验统计块，**不许手打**。

## 为什么（2026-12-12 人格助手抓出的最危险一种错）

我在 MEMORY.md 手写：
```
已判 10 条中：中 7 ／ 不中 1 ／ 不可结算 2
```
`stats` 实际：
```
中/应验 8 ｜ 不中 1 ｜ 不可结算 1
```

**两个分母都对（7+1+2=10，8+1+1=10），每一项都像真的，只有总数差 1。**

人格助手的定性：
> 「分母对、每一项都像真的、只有总数差 1。**这正是最危险的一种。**」
> 「MEMORY.md 那行必须由脚本生成或粘贴脚本输出，不许手打。
>   你已经有一个会算 stats 的工具，**而这一次它没被用上。**」

## 判据

**数字只能有一个来源。** 手写=第二个来源，两份必然漂移，漂移不报错。

## 用法

    py tools/memory-stats.py            # 打印该块（人眼看）
    py tools/memory-stats.py --check    # 校验 MEMORY.md 里的块与实测一致，不一致 exit 1
    py tools/memory-stats.py --write    # 把实测块写回 MEMORY.md（替换标记之间的内容）

MEMORY.md 里用这两个标记圈住：
    <!-- BEGIN-YINGqi-STATS -->
    ...
    <!-- END-YINGqi-STATS -->
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LEDGER = os.path.join(HERE, "yingqi-ledger.py")
MEMORY = os.path.join(ROOT, "MEMORY.md")
BEGIN = "<!-- BEGIN-YINGqi-STATS -->"
END = "<!-- END-YINGqi-STATS -->"


def read_stats() -> dict:
    """跑 yingqi-ledger stats，解析出权威数字。**不重算，只解析它的输出。**"""
    r = subprocess.run([sys.executable, LEDGER, "stats"],
                       capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    out = r.stdout
    d = {}
    m = re.search(r"合计\s+(\d+)\s+条", out)
    if m:
        d["total"] = int(m.group(1))
    for key, pat in (
        ("judged", r"① 已判\s+(\d+)\s+条"),
        ("overdue", r"② 到期未结算\s+(\d+)\s+条"),
        ("pending", r"③ 未到期\s+(\d+)\s+条"),
        ("hit", r"中/应验 (\d+)"),
        ("miss", r"不中 (\d+)"),
        ("unsettle", r"不可结算 (\d+)"),
        ("indep", r"独立样本点 (\d+)"),
        ("evlevel", r"事件级 (\d+)"),
        ("rslevel", r"结果级 (\d+)"),
    ):
        mm = re.search(pat, out)
        if mm:
            d[key] = int(mm.group(1))
    me = re.search(r"最早的到期日是 (\d{4}-\d{2}-\d{2})", out)
    if me:
        d["earliest"] = me.group(1)
    return d


def render(d: dict) -> str:
    """生成块正文（不含标记行）。数字全部来自 d，不手打。"""
    lines = []
    lines.append("- 总 %d ｜ 已判 %d ｜ **到期未结算 %d**%s ｜ 未到期 %d。"
                 % (d.get("total", 0), d.get("judged", 0), d.get("overdue", 0),
                    ("（最早 %s）" % d["earliest"]) if d.get("earliest") else "",
                    d.get("pending", 0)))
    lines.append("- 已判 %d：**中 %d ｜ 不中 %d ｜ 不可结算 %d**；独立点 %d"
                 "（按主体去重，非「中 %d」）。"
                 % (d.get("judged", 0), d.get("hit", 0), d.get("miss", 0),
                    d.get("unsettle", 0), d.get("indep", 0), d.get("hit", 0)))
    lines.append("- 事件级 %d ｜ 结果级 %d。**独立点 < 30 → 不给准确率结论。**"
                 % (d.get("evlevel", 0), d.get("rslevel", 0)))
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="校验 MEMORY.md 与实测一致")
    ap.add_argument("--write", action="store_true", help="写回 MEMORY.md")
    a = ap.parse_args()

    d = read_stats()
    if not d:
        print("stats 没解析出任何数——不可判（分母为 0 不许报成功）")
        return 2
    block = render(d)

    if not a.check and not a.write:
        print(block)
        return 0

    if not os.path.exists(MEMORY):
        print("MEMORY.md 不存在")
        return 2
    t = open(MEMORY, encoding="utf-8").read()

    if a.write:
        if BEGIN not in t or END not in t:
            print("MEMORY.md 里没有标记 %s / %s，无法定点替换。" % (BEGIN, END))
            return 2
        new = re.sub(re.escape(BEGIN) + r".*?" + re.escape(END),
                     BEGIN + "\n" + block + "\n" + END, t, flags=re.S)
        open(MEMORY, "w", encoding="utf-8").write(new)
        print("已写回 MEMORY.md（数字来自 stats 实测）")
        return 0

    # --check
    m = re.search(re.escape(BEGIN) + r"(.*?)" + re.escape(END), t, re.S)
    if not m:
        print("FAIL MEMORY.md 里找不到标记，无法校验")
        return 1
    current = m.group(1).strip()
    norm = lambda s: re.sub(r"\s+", "", s)
    if norm(current) == norm(block):
        print("PASS MEMORY.md 的应验统计块与 stats 实测一致")
        return 0
    print("FAIL MEMORY.md 的块与 stats 实测不一致：")
    print("  ---- MEMORY.md 现有 ----")
    for ln in current.splitlines():
        print("   " + ln)
    print("  ---- stats 实测 ----")
    for ln in block.splitlines():
        print("   " + ln)
    print()
    print("  修：跑 `py tools/memory-stats.py --write`")
    return 1


if __name__ == "__main__":
    sys.exit(main())
