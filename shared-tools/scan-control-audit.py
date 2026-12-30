#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""scan-control-audit.py —— 判据工具「分母为 0 必须 exit≠0」的通则审计。

## 为什么（2026-12-12，人格助手给的验收一句话）

> **任何统计工具，分母为 0 必须 exit≠0。**

他指出的现状：5 个工具里只有 1 个（`material-gate.py`）会在 0 输入时喊停。
当晚我自己栽的第七次同形状「假 0」就是 `deliver-volume.py`：
拿一份明明有 5 个 `###` 格的稿跑，输出 `格数 0 ｜ 门数 0 ｜ exit=0`——
**数不到东西，却报成功。**

## 这个脚本做什么

不去读源码猜，**真喂空输入跑一遍**，看它 exit 是不是 ≠0。
「写了三态」和「三态会响」是两件事，只有跑出来才算。

## 用例（三类空输入）

1. **空文件**：0 字节
2. **只有标题**：`# 稿`，没有任何正文
3. **有正文但无格**：一段议论，没有任何 `## 格X` / `### + 落到`

## 用法

    py tools/scan-control-audit.py

退出码：0 全部合格；1 有工具在空输入上 exit=0（假 0）；2 找不到工具
"""
from __future__ import annotations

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
PY = sys.executable

# 只审「吃文件」的判据工具。不吃文件的（xunkong/bamen/corpus-quote）另算一类。
FILE_TOOLS = [
    "material-gate.py",
    "deliver-volume.py",
    "gate-triage.py",
]

FIXTURES = {
    "空文件": "",
    "只有标题": "# 稿\n",
    "有正文无格": "# 稿\n\n今天天气不错，说点别的。\n",
}


def run(tool: str, path: str) -> tuple[int, str]:
    r = subprocess.run([PY, os.path.join(HERE, tool), path],
                       capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    return r.returncode, (r.stdout + r.stderr).strip()


def main() -> int:
    missing = [t for t in FILE_TOOLS if not os.path.exists(os.path.join(HERE, t))]
    if missing:
        print("找不到工具：%s" % "／".join(missing))
        return 2

    tmp = tempfile.mkdtemp(prefix="sca-")
    bad = []
    total = 0
    print("=== 「分母为 0 必须 exit≠0」审计（真喂空输入，不看源码）===")
    for tool in FILE_TOOLS:
        print("\n── %s ──" % tool)
        for name, content in FIXTURES.items():
            total += 1
            p = os.path.join(tmp, "case.md")
            with open(p, "w", encoding="utf-8") as f:
                f.write(content)
            code, out = run(tool, p)
            # 合格：exit≠0。exit=0 在这个夹具上就是「数不到东西却报成功」。
            ok = code != 0
            print("   %-12s exit=%-2d  %s" % (name, code, "OK" if ok else "假0！"))
            if not ok:
                bad.append((tool, name, code, out.splitlines()[:3]))
    print("\n=== 合计 ===")
    print("  用例 %d ｜ 合格 %d ｜ 假0 %d" % (total, total - len(bad), len(bad)))
    for tool, name, code, head in bad:
        print("  FAIL %s 在「%s」上 exit=%d" % (tool, name, code))
        for h in head:
            print("       " + h)
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
