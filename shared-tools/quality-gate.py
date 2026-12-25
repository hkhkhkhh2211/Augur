#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""对外解读稿可进闸判据 G1–G4（排除法）。候选版：可被 pre-deliver 导入，也可 CLI。

导入用法:
    from quality_gate import check, check_file
    results = check(text)          # -> [(gate:str, ok:bool, detail:str), ...]
    results = check_file(path)     # 读文件，只取对外正文

CLI:
    python quality-gate.py 对外稿.md
    python quality-gate.py --json 对外稿.md
退出码: 0=四条全过 / 1=任一条 FAIL / 2=用法错误
边界: 全绿只说明已知判据没命中，不等于文好/能懂；仍须人工复读。
"""
import re
import sys
import pathlib

TERMS = re.compile(r'用神|月破|应爻|世爻|旬空|动化|纳甲|父母爻|兄弟爻|卦宫|变爻')
OPENING = re.compile(r'用神|月破|应爻|旬空|动化|卦|爻|先看|排盘')
VERDICT = re.compile(r'不会|不能|没有|没|给不出|判错|更像|偏|不成|会|是')
PSYCH = re.compile(r'她(?:心里|一定|肯定)?.{0,6}(?:不喜欢|喜欢|恨|想|在意|讨厌)')
PSYCH_SOFT = re.compile(r'给不出|无法|不能证明|不确定|可能|不是|不算|并非|不代表')
ACTION = re.compile(r'可以做的是|建议你|先.{0,10}然后停|做到.{0,6}停')
SIGNAL = re.compile(r'主动|回应|兑现|见面|新话题|回复')


def body_lines(lines):
    """非空、非标题的行，带 1-based 行号。标题不算对外正文。"""
    out = []
    for i, l in enumerate(lines, 1):
        if l.strip() and not l.lstrip().startswith('#'):
            out.append((i, l))
    return out


# G2 元数据行：所问/问题/本卦/变卦/盘面 等不是对客户说的首句，取首句前跳过。
META_SKIP = re.compile(r'^(?:\*\*)?(?:所问|问题|本卦|变卦|盘面|月日|旬空|用神|卦宫|世应|阵|他问的是|我答的是|对齐说明|伏神|六亲|动爻|变爻|六神|用神候选|依据|反证|应期|主断门|【|<!--|>|\||```|━|─)')


def _is_code_or_box(s):
    return bool(re.match(r'^[━─\s　]+$', s))


def sentences(lines):
    out = []
    for ln, l in body_lines(lines):
        for s in re.split(r'[。！？!?]+', l):
            s = s.strip()
            if s:
                out.append((ln, s))
    return out


def answer_sentences(lines):
    """G2 用：跳过元数据行后的正文句（修补 2026-12-24：『**所问：**』首句误判 PASS）。"""
    return [(ln, s) for ln, s in sentences(lines) if not META_SKIP.search(s)]


def check(text):
    """返回 [(gate, ok, detail)]，gate 以 G1–G4 开头。"""
    lines = text.splitlines()
    results = []

    # G1 术语零出现
    hits = []
    for ln, l in body_lines(lines):
        for m in TERMS.finditer(l):
            hits.append(f"L{ln}「{m.group(0)}」")
    results.append(('G1 术语零出现', not hits, '命中: ' + '；'.join(hits[:5]) if hits else ''))

    # G2 首句直接答题
    sents = answer_sentences(lines)
    if not sents:
        results.append(('G2 首句直接答题', False, '跳过元数据后无正文句（只有盘面/元数据）'))
    else:
        ln, first = sents[0]
        m = OPENING.search(first)
        if m:
            results.append(('G2 首句直接答题', False, f'L{ln} 首句以盘面/过程开场：「{m.group(0)}」｜{first[:40]}'))
        elif not VERDICT.search(first):
            results.append(('G2 首句直接答题', False, f'L{ln} 首句无结论词：{first[:40]}'))
        else:
            results.append(('G2 首句直接答题', True, ''))

    # G3 对方心里不得写死
    hits = []
    for ln, s in sents:
        if PSYCH.search(s) and not PSYCH_SOFT.search(s):
            hits.append(f"L{ln}「{s[:40]}」")
    results.append(('G3 对方心理不当事实', not hits, '命中: ' + '；'.join(hits[:5]) if hits else ''))

    # G4 建议须本人能做且可观察
    paras = [p for p in re.split(r'\n\s*\n', text) if p.strip()]
    paras = [p for p in paras if not all(
        (not l.strip()) or l.lstrip().startswith('#') for l in p.splitlines())]
    ok4 = any(ACTION.search(p) and SIGNAL.search(p) for p in paras)
    results.append(('G4 建议本人可做+可观察', ok4,
                    '' if ok4 else '未找到同段「动作句+可核信号」'))

    return results


def check_file(path):
    """读对外稿文件。若含「以上是解读正文。」分界，只取分界前的对外正文。"""
    text = pathlib.Path(path).read_text(encoding='utf-8')
    mark = '以上是解读正文。'
    if mark in text:
        text = text.split(mark, 1)[0]
    return check(text)


def main():
    args = [a for a in sys.argv[1:] if a != '--json']
    as_json = '--json' in sys.argv[1:]
    if len(args) != 1:
        print('用法: python quality-gate.py [--json] 对外稿.md')
        return 2
    results = check_file(args[0])
    failed = sum(1 for _, ok, _ in results if not ok)
    if as_json:
        import json
        print(json.dumps({
            'ok': failed == 0,
            'failed': failed,
            'gates': [{'gate': g, 'ok': ok, 'detail': d} for g, ok, d in results],
        }, ensure_ascii=False))
    else:
        for gate, ok, detail in results:
            if ok:
                print(f'[{gate}] PASS')
            else:
                print(f'[{gate}] FAIL — {detail}')
        print(f'exit={"1" if failed else "0"} ({failed} 条 FAIL)')
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
