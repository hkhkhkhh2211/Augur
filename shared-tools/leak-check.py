#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""leak-check.py —— 查正文有没有把「牌义材料」整段搬进来（句级泄漏，机械可查）

来历（2026-11-26，人格助手定的层）：
    正文里出现「时间倾向」「元素链」「窗口」这类材料词，是并表时顺手抄的。
    词级查不了（词表必然漏、还会生出「为过闸改内容」），但**搬运可以查**：
    正文与材料段的公共子串 ≥6 字，就报出来让人看。

边界（别越界）：
    · 只报，不判。命中不等于错，可能是必要术语（如牌名）。
    · 不做词表、不当闸门；改动与否由人定。
    · 词级泄漏它逮不到（「窗口」两个字），那一层只能人眼 + 对照表。

用法：
    python leak-check.py <稿.md> <并表后的材料.md> [--min 6] [--json]
退出码：0=无命中，1=有命中（仅提示，不阻断写作）。
"""

import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _boundary import BOUNDARY_TEXT, no_boundary_message, split_body

BODY_END = BOUNDARY_TEXT
PUNCT = "，。、；：！？「」『』（）()【】…—～·　 \n\r\t"


def read(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


HEAD_KEYS = ("【",)


def body_of(t):
    """正文＝去掉开头声明块（【题目对齐】到【场景】那几行）与追踪记录之后的部分。
    题目原文出现在声明块里是 Q1 要求的，不算泄漏。"""
    head, ok = split_body(t)
    if not ok:
        return None  # 无边界＝未定义，不许退回全文（2026-11-29 统一口径）
    out, started = [], False
    for line in head.splitlines():
        s = line.strip()
        if not s:
            continue
        if not started:
            if s.startswith("【") or s.startswith("他问的是") or s.startswith("我答的是") or s.startswith("对齐说明"):
                continue
            started = True
        out.append(s)
    return "\n".join(out)


def material_of(t):
    """比对源＝整份并表材料（不止「## 牌义材料」那一节）。
    实测：卡牌原文在材料文件前面那一段也有，只取后一节会漏掉真搬运。"""
    return t


def clean(s):
    return "".join(ch for ch in s if ch not in PUNCT)


def leaks(body, material, k=6):
    b, m = clean(body), clean(material)
    hits = []
    seen = set()
    n = len(b)
    for i in range(0, n - k + 1):
        w = b[i:i + k]
        if w in m and w not in seen:
            # 尽量向右扩展，取最长公共片段
            j = k
            while i + j <= n and b[i:i + j] in m:
                j += 1
            frag = b[i:i + j - 1]
            if len(frag) >= k:
                seen.add(w)
                hits.append(frag)
    # 去掉被更长的片段包含的短片段
    out = []
    for h in sorted(set(hits), key=len, reverse=True):
        if not any(h != o and h in o for o in out):
            out.append(h)
    return out


SUIT = ["权杖", "圣杯", "宝剑", "星币", "愚人", "魔术师", "女祭司", "皇后", "皇帝", "教皇", "恋人", "战车",
        "力量", "隐者", "隐士", "命运之轮", "正义", "倒吊人", "死神", "节制", "恶魔", "塔", "星星", "月亮",
        "太阳", "审判", "世界", "首牌", "侍从", "骑士", "王后", "国王", "逆位", "正位"]


def is_term(frag):
    return any(s in frag for s in SUIT)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("draft")
    ap.add_argument("material", nargs="+")
    ap.add_argument("--min", type=int, default=6)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)

    body = body_of(read(a.draft))
    if body is None:
        print(no_boundary_message())
        return 2
    mat = "\n".join(material_of(read(p)) for p in a.material)
    if not mat:
        print("材料文件是空的，先跑 expand-record.py")
        return 2

    hits = leaks(body, mat, a.min)
    if a.json:
        print(json.dumps({"file": a.draft, "min": a.min, "leaks": hits}, ensure_ascii=False, indent=1))
    else:
        print("稿子: %s\n材料: %s\n阈值: %d 字\n" % (a.draft, " + ".join(a.material), a.min))
        if not hits:
            print("句级泄漏: 无（正文与材料段没有 ≥%d 字的公共片段）" % a.min)
        else:
            print("句级泄漏: %d 处（只报不判，人工决定改不改）" % len(hits))
            for h in hits:
                print("  · %s%s" % (h, "   【术语，可忽略】" if is_term(h) else "   【需人工看】"))
        print("\n注：词级泄漏（窗口／时间倾向／元素链）它查不到，那一层靠对照表 + 人眼扫。")
    return 1 if hits else 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except SystemExit:
        raise
    except BaseException as exc:
        print('RESULT=CRASH')
        print('异常: %r' % (exc,))
        sys.exit(3)
