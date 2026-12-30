#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check-staged-quotes.py — 按卡片所在目录选底本，对指定卡片跑一次引文核验。

## 为什么是脚本，不是钩子

钩子能做的只是**提醒**——提交被拦，人一按 `--no-verify` 就过。
**能手动全量重跑的那一份，才算检查。** 所以这里提供的是「一条命令」，钩子想挂也可以挂。

## 目录 → 底本对照（钩子/脚本都不知道，必须有人写下来）

    六爻     → corpus/增删卜易.txt            （--allow-normalized 不适用，中文不折行）
    梅花易数 → corpus/梅花易数.txt
    八字     → corpus/渊海子平.txt
    紫微     → corpus/紫微斗数-daozang.txt
    星盘     → corpus/tetrabiblos-70850-0.txt （**必须 --allow-normalized**：英文按行折行）
    塔罗     → 无底本（exit=5 是正确信号，用 --no-require-quotes 才过）

## 用法

    python check-staged-quotes.py                     # 对全部门跑一遍
    python check-staged-quotes.py --dir 六爻 八字      # 只跑指定门
    python check-staged-quotes.py --silent             # 只输出失败

退出码：0 全部通过；1 有门失败；2 底本缺失
"""
import argparse
import os
import subprocess
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:  # noqa: BLE001
        pass

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(HERE)
CHECK = os.path.join(HERE, "check-quotes.py")

# 目录 → (底本文件名, 额外参数)
MAP = {
    "六爻": ("增删卜易.txt", []),
    "梅花易数": ("梅花易数.txt", []),
    "八字": ("渊海子平.txt", []),
    "紫微": ("紫微斗数-daozang.txt", []),
    "星盘": ("tetrabiblos-70850-0.txt", ["--allow-normalized"]),
    "塔罗": (None, ["--no-require-quotes"]),      # 无底本：exit=5 是正确信号
}


def run_dir(name, silent=False):
    corpus_file, extra = MAP[name]
    card_dir = os.path.join(KIT, name)
    if not os.path.isdir(card_dir):
        return True, "%s：目录不在，跳过" % name
    if corpus_file is None:
        corpus = os.devnull
        note = "无底本（结构性 exit=5，此处显式免检）"
    else:
        corpus = os.path.join(KIT, "corpus", corpus_file)
        if not os.path.exists(corpus):
            return False, "%s：底本缺 %s" % (name, corpus_file)
        note = corpus_file
    cmd = [sys.executable, "-u", CHECK, "--card-dir", card_dir, "--corpus", corpus] + extra
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    out = (p.stdout or "") + (p.stderr or "")
    tool = next((l.strip() for l in out.split("\n") if l.startswith("  工具：")), "")
    total = next((l.strip() for l in out.split("\n") if l.strip().startswith("=== 合计")), "")
    head = [tool, total]
    ok = p.returncode == 0
    line = "%-8s exit=%-2d %-34s %s" % (name, p.returncode, note,
                                       (total or "(无合计行)").replace("=== 合计：", ""))
    if not silent or not ok:
        print("  " + line)
    if not ok and p.returncode not in (0,):
        for l in out.split("\n"):
            if "未命中" in l or "SUSPECT" in l or "EXIT" in l:
                print("      " + l.strip()[:100])
    return ok, line


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", nargs="*", default=None)
    ap.add_argument("--silent", action="store_true")
    args = ap.parse_args()
    names = args.dir or list(MAP)
    unknown = [n for n in names if n not in MAP]
    if unknown:
        print("[FAIL] 未知目录：%s（已知：%s）" % ("、".join(unknown), "、".join(MAP)))
        return 1
    print("== 按目录逐门核验（底本对照写在脚本里，不靠记忆）==")
    bad = 0
    for n in names:
        ok, _ = run_dir(n, args.silent)
        if not ok:
            bad += 1
    print("\n  --- %s ---" % ("全部通过" if not bad else "%d 门未通过" % bad))
    return 1 if bad else 0


if __name__ == "__main__":
    _code = main()
    print("[DONE] check-staged-quotes 正常结束（exit=%d；这一行不在，就是没跑完）" % _code)
    sys.exit(_code)
