#!/usr/bin/env python3
"""六爻「卦名 ↔ 六值」自洽核对器。

⚠ 用途已降级（2026-11-27 第二版）：**它不是唯一性证明器，也证明不了反推合规。**
理由：每个爻的（阴阳, 动不动）四态唯一对应一个值，而卦名＋变卦名就能定出动爻，
所以任何一对卦名都恰好对应一组六值 —— 4096 组枚举**必然**命中 1 组，永远不响。
一个永远绿的判据就是假绿。反推是否合规只能靠时间戳（见手册 §一之二）。

它真正抓得到的是**抄写错位**：给卦名＋变卦名＋（可选）六值，查这六值是否对得上这组卦名。
抄错一位立刻 exit 3 —— 这个例子是真跑出来的，不是设计出来的。

用法：
    python tools/liuyao-unique.py --original 风雷益 --changed 风地观
    python tools/liuyao-unique.py --original 风雷益 --changed 风地观 --lines 9,8,8,8,7,7
    python tools/liuyao-unique.py --original 风雷益 --changed 风地观 --day 乙巳 --month 亥

退出码：0＝六值与卦名相符（或未给 --lines）／2＝0 组或异常／3＝给定六值对不上卦名。
"""

from __future__ import annotations

import argparse
import itertools
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent / "divination-kit" / "liuyao-skill"
sys.path.insert(0, str(SKILL / "scripts"))

from liuyao_core import build_chart  # noqa: E402

VALUES = (6, 7, 8, 9)


def main() -> int:
    ap = argparse.ArgumentParser(description="判定六值反推是否唯一")
    ap.add_argument("--original", required=True, help="本卦名，例如 风雷益")
    ap.add_argument("--changed", required=True, help="变卦名，例如 风地观")
    ap.add_argument("--day", default="乙巳", help="日干支（影响六亲/空亡，不影响卦名）")
    ap.add_argument("--month", default="亥", help="月建（同上）")
    ap.add_argument("--lines", help="可选：要核对的六值，自下而上，如 9,8,8,8,7,7")
    args = ap.parse_args()

    hits: list[tuple[int, ...]] = []
    for combo in itertools.product(VALUES, repeat=6):
        chart = build_chart(
            list(combo),
            day_ganzhi=args.day,
            month_branch=args.month,
            cast_at="2000-01-01T00:00:00+08:00",
            question_category="general",
        )["chart"]
        if (
            chart["originalHexagram"]["name"] == args.original
            and chart["changedHexagram"]["name"] == args.changed
        ):
            hits.append(combo)

    print(f"枚举总数 = {len(VALUES) ** 6}")
    print(f"{args.original} → {args.changed} 命中 = {len(hits)} 组")
    for h in hits:
        print("   ", ",".join(map(str, h)))

    if args.lines:
        want = tuple(int(x) for x in args.lines.replace("，", ",").split(",") if x.strip())
        ok = len(want) == 6 and want in hits
        print(f"--lines {','.join(map(str, want))} 在命中集内 = {ok}")
        if not ok:
            print("结论：给定的六值对不上这组卦名，或者反推条件不成立。", file=sys.stderr)
            return 3

    if len(hits) == 1:
        print("结论：六值与卦名自洽。")
        print("注意：命中数恒为 1，这条不构成对反推合规的证明；合规只能靠时间戳。")
        return 0
    print(f"结论：命中 {len(hits)} 组 —— 与「恒为 1」不符，说明名字或输入不合常规，先怀疑记错。", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
