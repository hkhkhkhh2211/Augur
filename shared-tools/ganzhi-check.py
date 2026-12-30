#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ganzhi-check.py —— 稿子里每个「日期（干支）」都拿 lunar_python 核一遍。

## 为什么（2026-12-12 主人数出来的错）

我给主人的两篇稿子里，**共 17 处日期干支是手推的，全部偏一天**：

| 我写的 | 实际 |
|---|---|
| 12-11 庚申 | **己未** |
| 12-15 甲子 | **癸亥**（甲子是 12-16）|
| 12-28 丁卯 | **丙子**（丁卯是 12-19）|
| 2027-01-12 子日 | **辛卯**（不是子日）|

**错因**：起卦时刻 12-11 23:30 按时辰换日得庚申（这一步对），
但我拿它当 **12-11 的日柱**去顺推未来日期——而 12-11 白天是己未，于是整体偏一天。

**「主判窗口」因此整个错了**：原写 12-15~16，实际 12-15 是癸亥（不空），
真正出空的甲子是 **12-16**。

## 判据

**稿子里凡出现 `YYYY-MM-DD（X日）` 或 `YYYY-MM-DD X日` 这种写法，就用 lunar_python 核。**
不符即 FAIL，**不许手推**。

## 用法

    py tools/ganzhi-check.py <稿.md>
    py tools/ganzhi-check.py --selftest

退出码：0 全对；1 有错；2 参数错/缺库
"""
from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path

# Use the migrated, pinned copy; do not depend on whichever Python installation happens to run the gate.
_VENDOR = Path(__file__).resolve().parents[1] / "liuyao" / "engine" / "vendor"
if (_VENDOR / "lunar_python").is_dir() and str(_VENDOR) not in sys.path:
    sys.path.insert(0, str(_VENDOR))

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

try:
    from lunar_python import Solar
except ImportError:
    print("缺 lunar_python：pip install lunar_python")
    print("GATE=BLOCK")   # 环境缺失＝无法核＝不许发
    sys.exit(2)

# 匹配 `2026-12-16（甲子日）` / `2026-12-16 甲子` / `2026-12-16（甲子）`
PAT = re.compile(
    r"(20\d\d)-(\d{1,2})-(\d{1,2})"
    r"[（(\s]*\s*"
    r"([甲乙丙丁戊己庚辛壬癸][子丑寅卯辰巳午未申酉戌亥])"
    r"\s*日?[)）]?")

# 月柱写法：`2027-02-24（壬寅月）` / `（庚子月）` —— 这是**月干支**，不是日
MONTH_CONTEXT = re.compile(r"[（(]?\s*\S{0,4}月\s*[)）]?")


def is_month_claim(text: str, end: int, matched: str = "") -> bool:
    """看干支后面**紧随**的是不是「月」字——是则属月柱断言，不按日核。

    ⚠ 2026-12-12 第三处假阳性（工具本体被抓到，两次才修对）：
      `起卦：2026-12-03 辛亥日 月建亥` 这句里既有「日」也有「月」，
      于是「辛亥日」被判成「辛亥月」→ 报「写辛亥月实己亥」。

      **第一次修法错了**：我只改看「紧挨着下一个字」，
      但 PAT 本身已经吞掉了「日」字，`m.end()` 后面紧跟的是「 月建」——
      所以「紧挨着」仍然是「月」，照样误判。

      **正确判法**：先看**匹配到的文本自己**末尾是不是「日」。
      是「日」→ 这是日柱断言，**后面再有「月建」也跟它无关**。
    """
    if matched.rstrip().endswith("日"):
        return False
    i = end
    while i < len(text) and text[i] in " \t":
        i += 1
    return i < len(text) and text[i] == "月"


def is_boundary_note(text: str, start: int) -> bool:
    """看干支**前面**有没有 `→`／`-`／`至`／`到`——那是区间终点标注，不是当天月柱。

    2026-12-12 第二处假阳性：
      稿里写 `庚子（2026-12-07→2027-01-05）`，意思是「庚子月**到 1-05 结束**」。
      实际 2027-01-05 那天已进辛丑月。
      **但这个写法没错**——它标的是区间终点，不是「那天是庚子月」。
    判据：往前 6 个字符里有区间箭头，就不是「当天月柱」断言。
    """
    head = text[max(0, start - 6):start]
    return any(k in head for k in ("→", "->", "至", "到", "~", "～"))


def real_gz(y: int, m: int, d: int) -> str:
    return Solar.fromYmdHms(y, m, d, 12, 0, 0).getLunar().getDayInGanZhi()


def run_selftest() -> int:
    """自检：用已知答案的日期验解析器（问句二：这尺子准吗）。"""
    KNOWN = [
        (2026, 12, 11, "己未"),
        (2026, 12, 12, "庚申"),
        (2026, 12, 16, "甲子"),
        (2026, 12, 19, "丁卯"),
        (2026, 12, 28, "丙子"),
    ]
    bad = 0
    print("=== ganzhi-check 自检：解析器 vs 已知答案 ===")
    for y, m, d, want in KNOWN:
        got = real_gz(y, m, d)
        ok = got == want
        print("  %04d-%02d-%02d 期望 %s 实际 %s  %s"
              % (y, m, d, want, got, "PASS" if ok else "**FAIL**"))
        bad += 0 if ok else 1
    print()
    print("另验：常被写错的四对")
    for (y, m, d, wrong) in [(2026, 12, 11, "庚申"), (2026, 12, 15, "甲子"),
                             (2026, 12, 28, "丁卯"), (2027, 1, 12, "丙子")]:
        got = real_gz(y, m, d)
        ok = got != wrong
        print("  %04d-%02d-%02d 误写成 %s，实际 %s  %s"
              % (y, m, d, wrong, got, "PASS(能抓)" if ok else "**FAIL**"))
        bad += 0 if ok else 1
    return 0 if bad == 0 else 1


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("path", nargs="?")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()

    if a.selftest:
        return run_selftest()
    if not a.path or not os.path.exists(a.path):
        print("给一个稿子，或 --selftest")
        return 2

    text = open(a.path, encoding="utf-8", errors="replace").read()
    bad = 0
    n = 0
    print("=== ganzhi-check（%s）===" % os.path.basename(a.path))
    for m in PAT.finditer(text):
        y, mo, d, claimed = int(m.group(1)), int(m.group(2)), int(m.group(3)), m.group(4)
        n += 1
        # 若紧跟「月」字 → 月柱断言，按**月**核，不按日核
        if is_month_claim(text, m.end(), m.group(0)):
            # 但若是区间终点标注（…→2027-01-05），那不是「当天月柱」断言，跳过
            if is_boundary_note(text, m.start()):
                print("  [SKIP] %04d-%02d-%02d %s月（区间终点标注，非当天月柱）"
                      % (y, mo, d, claimed))
                n -= 1        # 不计入核对总数
                continue
            try:
                real = Solar.fromYmdHms(y, mo, d, 12, 0, 0).getLunar().getMonthInGanZhi()
            except Exception as e:
                print("  [ERR ] %04d-%02d-%02d 月柱无法核：%s" % (y, mo, d, e))
                bad += 1
                continue
            if real == claimed:
                print("  [ OK ] %04d-%02d-%02d %s月（月柱）" % (y, mo, d, claimed))
            else:
                print("  [FAIL] %04d-%02d-%02d 稿写 %s月，实际月柱 %s" % (y, mo, d, claimed, real))
                bad += 1
            continue
        try:
            real = real_gz(y, mo, d)
        except Exception as e:
            print("  [ERR ] %04d-%02d-%02d 无法核：%s" % (y, mo, d, e))
            bad += 1
            continue
        if real == claimed:
            print("  [ OK ] %04d-%02d-%02d %s" % (y, mo, d, claimed))
        else:
            print("  [FAIL] %04d-%02d-%02d 稿写 %s，实际 %s" % (y, mo, d, claimed, real))
            bad += 1
    print()
    if n == 0:
        print("  稿里没有「日期（干支）」写法——不可判。")
        print("GATE=NA")   # 本闸不适用于这份稿，不是不合格
        return 2
    print("  共 %d 处 ｜ 对 %d ｜ 错 %d" % (n, n - bad, bad))
    if bad:
        print("  ⚠ 干支不许手推。用 lunar_python 重核后改稿。")
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
