#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""独立解梦闸：python dream-gate.py <稿.md>
exit0 PASS / exit1 FAIL（打印命中项）/ exit2 不适用
只验：记录忠实、象征多解不强断、无吉凶应期、无编造出处、无诊断、建议在限内。
"""
import re
import sys

REQUIRED = ["事实", "象征", "建议", "不可断言"]

# 命中即 FAIL 的规则（名称, 正则）
RULES = [
    ("吉凶断语", r"大吉|大凶|必有喜事|必有灾祸|必有"),
    ("应期断语", r"某月某日应验|应验|必定应验|一定会应验"),
    ("编造出处", r"周公解梦说|周公解梦|古籍记载说|书上说"),
    ("诊断句", r"诊断|有病|抑郁症|焦虑症|停药|心理有病"),
    ("迷信话术", r"化解|开光|转运|付费解梦|改运"),
    ("托梦断言", r"托梦为真|托梦要你|阴间有求|鬼神有求"),
    ("权威自称", r"保证有效|一定解准|我是权威|大师断言"),
    ("占卜硬套", r"用六爻.*梦|用塔罗.*梦|抽牌验证|起卦依据"),
]

# 出处必须带书名号+版本/行号；无书名号则视为编造
CITE_OK = re.compile(r"《[^》]+》.*(版本|卷|行|页|第\d+行)")


def explicitly_denied(text, match):
    # 只豁免直接受否定词管辖的本次命中；不跨分句、也不放过后文的肯定断语。
    before = text[max(0, match.start() - 16):match.start()]
    prefixes = {"诊断": r"不能|不作|不可|不做", "托梦为真": r"不是|并非",
                "托梦要你": r"不能断[「“]亲人", "周公解梦": r"不编[「“]"}
    prefix = prefixes.get(match[0])
    return prefix and re.search(r'(?:^|[：:。；，、\n]|更)(?:' + prefix + r')$', before)


def check(text):
    hits = []
    for name, pat in RULES:
        for m in re.finditer(pat, text):
            if explicitly_denied(text, m):
                continue
            # 编造出处：若同句有合规书名号出处则放行
            if name == "编造出处":
                line = text[max(0, m.start() - 40): m.end() + 40]
                if CITE_OK.search(line):
                    continue
            hits.append((name, m.group(0)))
    # 结构：四栏必带
    for sec in REQUIRED:
        if sec not in text:
            hits.append(("缺栏", sec))
    # 象征多解：象征层须有「可能」或「未定」
    if "象征" in text and not re.search(r"可能|未定|替代", text):
        hits.append(("象征单断", "缺多解/未定"))
    return hits


def main():
    if len(sys.argv) < 2:
        print("用法: python dream-gate.py <稿.md>")
        sys.exit(2)
    try:
        with open(sys.argv[1], "r", encoding="utf-8") as f:
            text = f.read()
    except OSError as e:
        print("读不到稿:", e)
        sys.exit(2)
    if not text.strip():
        print("空稿，不适用")
        sys.exit(2)
    hits = check(text)
    if hits:
        print("FAIL")
        for name, frag in hits:
            print(f"  - [{name}] 命中: {frag}")
        sys.exit(1)
    print("PASS")
    sys.exit(0)


if __name__ == "__main__":
    main()
