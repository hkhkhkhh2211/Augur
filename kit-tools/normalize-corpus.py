#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
底本归一化：把 corpus/ 的简繁混排文本映射到一套规范形（简体），落到 corpus-norm/。

为什么不在查询侧做（2026-12-01，人格助手指出后改的）：
  「整句列繁简两版」只覆盖 2^n 里两种组合；
  「按字拆变体集」在查询侧展开，n 一大照样崩。
  两者都是**在便宜的一侧省事、把代价留在每次查询上**。
  → 正解是把变体表**施加到文本上一次**，之后所有检索都是普通字符串匹配。

判据来源：当日四次繁简假阴性（大運/大运、略/畧、克/尅、阔/濶），
最后一次「背圆腰濶」是简繁**混排**在一句里，才暴露整句两版根本不够。

用法：
    py normalize-corpus.py            # 归一 corpus/ -> corpus-norm/
    py normalize-corpus.py --selftest # 自测：必须能被"混排字"难住再被扛住

退出码：0 成功；1 失败
"""
import sys
import os
import json
import hashlib

sys.stdout.reconfigure(encoding="utf-8")

try:
    import zhconv
except ImportError:
    print("FAIL: 未安装 zhconv。装法：py -m pip install zhconv")
    raise SystemExit(1)

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(HERE)                 # divination-kit/
SRC = os.path.join(KIT, "corpus")
DST = os.path.join(KIT, "corpus-norm")


def norm(text):
    """繁 -> 简。zhconv 的表按字级映射，正是我们要的粒度。"""
    return zhconv.convert(text, "zh-cn")


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def run():
    if not os.path.isdir(SRC):
        print(f"FAIL: 源目录不存在 {SRC}")
        return 1
    os.makedirs(DST, exist_ok=True)
    manifest = []
    files = sorted(f for f in os.listdir(SRC) if f.endswith(".txt"))
    if not files:
        print("FAIL: corpus/ 下没有 .txt")
        return 1
    for name in files:
        sp = os.path.join(SRC, name)
        out_name = name[:-4] + ".norm.txt"
        dp = os.path.join(DST, out_name)
        with open(sp, "r", encoding="utf-8", errors="replace") as f:
            raw = f.read()
        converted = norm(raw)
        with open(dp, "w", encoding="utf-8", newline="") as f:
            f.write(converted)
        changed = sum(1 for a, b in zip(raw, converted) if a != b)
        manifest.append({
            "src": name,
            "norm": out_name,
            "src_bytes": os.path.getsize(sp),
            "norm_bytes": os.path.getsize(dp),
            "chars": len(converted),
            "chars_changed": changed,
            "src_sha256": sha(sp),
            "norm_sha256": sha(dp),
        })
        print(f"  {name:44s} {changed:7d} 字被归一")
    # 清理旧产物：源文件已删除的 .norm.txt 不该留着（否则后续统计会把它当独立文件）
    expected = {m["norm"] for m in manifest}
    stale = []
    for f in os.listdir(DST):
        if f.endswith(".norm.txt") and f not in expected:
            os.remove(os.path.join(DST, f))
            stale.append(f)
    if stale:
        print(f"  清理旧产物 {len(stale)} 份：{', '.join(stale)}")

    mpath = os.path.join(DST, "MANIFEST.json")
    with open(mpath, "w", encoding="utf-8") as f:
        json.dump({
            "tool": "zhconv",
            "target": "zh-cn",
            "note": "简繁混排 -> 简体。检索一律查本目录，不查 corpus/ 原文。",
            "files": manifest,
        }, f, ensure_ascii=False, indent=2)
    total = sum(m["chars_changed"] for m in manifest)
    print(f"\n完成：{len(manifest)} 份，合计 {total} 字被归一 → {DST}")
    print(f"清单：{mpath}")
    return 0


def selftest():
    """自测：正例必须通；负例必须响——这里的「响」指能证明不归一就会漏。"""
    print("=== selftest ===")
    cases = []

    # 正例：混排句归一后应变成同一形
    a = "背圆腰濶"     # 简+繁混排（真实原文）
    b = "背圆腰阔"     # 全简
    cases.append(("P1 混排归一后与全简相同", norm(a) == norm(b)))

    # 正例：三个当日错过的字
    cases.append(("P2 畧→略", norm("畧带官星") == "略带官星"))
    cases.append(("P3 尅→克", "克" in norm("为我所尅")))
    cases.append(("P4 濶→阔", "阔" in norm("腰濶")))

    # 负例 1：**不做归一**时，混排句与全简句不相等——证明这个工具确实必需
    raw_equal = (a == b)
    cases.append(("N1 未归一时两者不等（证明工具必要）", raw_equal is False))

    # 负例 2：归一会把繁体的「幹」等字也变——确认它不是「只改我关心的那几个字」
    cases.append(("N2 归一是全表映射，不是白名单", norm("學問") == "学问"))

    bad = 0
    for name, ok in cases:
        print(f"  {'PASS' if ok else 'FAIL'}  {name}")
        if not ok:
            bad += 1
    print(f"selftest: {len(cases)-bad}/{len(cases)} 通过")
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    raise SystemExit(selftest() if "--selftest" in sys.argv else run())

