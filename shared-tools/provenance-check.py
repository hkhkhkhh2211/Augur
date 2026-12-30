#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""溯源检查（三版）：from 必须可解析，闸门去核那一行（2026-11-29）

三版只加一件事，因为它是一版／二版的共同死法：
  **新加的字段，第一版都会被填满当装饰。**
  二版的 `from` 是自由文本——「六爻二爻妻财卯动而空…笔记 L35」写得再漂亮，闸门也没去看过。
  人可以给任何一个日期配一句漂亮的 from，闸门照绿。

所以三版：
  1. `from` 必须是对象 `{file, line, contains}`，闸门**打开那个文件、读那一行、核对字样**。
     指不到 = FROM-INVALID，不许放行。自由文本的 from 直接判表不合格。
  2. `allow_checkpoint` 每项必须带 `why`（它为什么是检查点而不是应期）。
     否则「检查点」会变成比「无卦上依据」更好用的逃生门——它连 marker 都不用，只要进表就行。
  3. 检查点若在正文出现，该行仍须带 marker。

退出码：0 过｜1 稿不过｜2 缺边界｜3 崩溃｜4 表不合格（含 from 指不到／why 为空）
"""
import argparse
import json
import os
import re
import sys

DATE_RE = re.compile(r'20\d\d-\d\d-\d\d')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def check_from(item, field, sources=None):
    """返回 (value, 问题描述或 None)。from 必须能落到文件某一行且字样命中。"""
    value = item.get('value') if isinstance(item, dict) else item
    if not isinstance(item, dict):
        return value, '%s 项「%s」的 from 是裸字符串，不是可解析对象' % (field, value)
    src = item.get('from')
    if not isinstance(src, dict):
        return value, '%s 项「%s」没有可解析的 from（需要 file/line/contains）' % (field, value)
    if sources is not None:
        rel = (src.get('file') or '').replace('\\', '/')
        if not any(rel == s or rel.startswith(s) for s in sources):
            return value, ('%s 项「%s」的出处不在本盘白名单内：%s'
                           '（可核查 ≠ 属于这一盘）' % (field, value, src.get('file')))
    path = os.path.join(ROOT, src.get('file', ''))
    line_no = src.get('line')
    needle = src.get('contains')
    if not (src.get('file') and isinstance(line_no, int) and needle):
        return value, '%s 项「%s」的 from 缺 file／line／contains' % (field, value)
    if not os.path.exists(path):
        return value, '%s 项「%s」的 from 指向不存在的文件：%s' % (field, value, src['file'])
    try:
        lines = open(path, encoding='utf-8', errors='replace').read().splitlines()
    except OSError as exc:
        return value, '%s 项「%s」的 from 文件读不到：%s' % (field, value, exc)
    if line_no < 1 or line_no > len(lines):
        return value, '%s 项「%s」的 from 行号越界（该文件共 %d 行，指了第 %d 行）' % (
            field, value, len(lines), line_no)
    if needle not in lines[line_no - 1]:
        return value, '%s 项「%s」的 from 指到了第 %d 行，但那一行没有「%s」' % (
            field, value, line_no, needle)
    return value, None


def main():
    problems_src = []
    ap = argparse.ArgumentParser()
    ap.add_argument('--draft', required=True)
    ap.add_argument('--table', required=True)
    a = ap.parse_args()

    try:
        draft = open(a.draft, encoding='utf-8', errors='replace').read()
        table = json.load(open(a.table, encoding='utf-8'))
    except (OSError, ValueError) as exc:
        print('读不到稿或表: %s' % exc)
        print('RESULT=CRASH')
        return 3

    raw_sources = table.get('sources') or []
    sources = []
    layers = []
    for s in raw_sources:
        if isinstance(s, dict):
            if not s.get('layer'):
                problems_src.append('sources 项缺 layer：%r' % (s.get('path'),))
            sources.append(s.get('path', ''))
            layers.append(s.get('layer', ''))
        else:
            sources.append(s)
            problems_src.append('sources 项是裸字符串（%s）：白名单要按『层』列，每项须带 layer 与 why' % s)
    expected = table.get('expected_layers')
    distinct = sorted(set(x for x in layers if x))
    if expected and len(distinct) != expected:
        problems_src.append('层数不对：声明 expected_layers=%d，实际只有 %d 层（%s）' %
                            (expected, len(distinct), '、'.join(distinct) or '空'))
    problems = list(problems_src)
    required = {}
    allowed_yingqi = {}
    for field in ('require', 'allow_yingqi'):
        bucket = required if field == 'require' else allowed_yingqi
        for item in table.get(field) or []:
            value, err = check_from(item, field, sources)
            if err:
                problems.append(err)
            else:
                bucket[value] = item['from']
    yingqi = dict(required)
    yingqi.update(allowed_yingqi)

    checkpoints = {}
    for item in table.get('allow_checkpoint') or []:
        if not isinstance(item, dict) or not item.get('value'):
            problems.append('allow_checkpoint 有裸值项：%r（每项须带 value 与 why）' % (item,))
            continue
        why = (item.get('why') or '').strip()
        if not why:
            problems.append('检查点「%s」没写 why：它为什么是检查点而不是应期' % item['value'])
        # 检查点若也写了 from，同样要过白名单与逐行核对（跨盘搬运正是在这里发生）
        if item.get('from'):
            _, err = check_from(item, 'allow_checkpoint', sources)
            if err:
                problems.append(err)
        checkpoints[item['value']] = why

    markers = table.get('markers', [])

    if problems:
        print('TABLE-INVALID｜表本身不合格（%d 处）' % len(problems))
        for p in problems:
            print('  · %s' % p)
        print('  表项指不到出处，闸门守的就只是「我登记过没有」，不是「它该不该在」。')
        print('RESULT=TABLE-INVALID')
        return 4

    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from _boundary import no_boundary_message, split_body
    body, ok = split_body(draft)
    if not ok:
        print(no_boundary_message())
        return 2

    # 只有 require 必须出现（精度）；allow_yingqi 是「允许出现」，不强制
    miss = [(v, src) for v, src in required.items() if v not in body]

    bad = []
    for line in body.splitlines():
        has_marker = any(m in line for m in markers)
        for d in DATE_RE.findall(line):
            if d in yingqi:
                continue
            if d in checkpoints:
                if not has_marker:
                    bad.append((d, '是检查点但没带 marker', line.strip()[:70]))
                continue
            bad.append((d, '未登记（既不是应期，也不在检查点表里）', line.strip()[:70]))

    if miss:
        print('FAIL｜精度：源头的精确值没在正文出现')
        for v, src in miss:
            print('  缺 %s（出处 %s:%s）' % (v, src.get('file'), src.get('line')))
    if bad:
        print('FAIL｜归属：这些日期不该这么出现')
        seen = set()
        for d, why, line in bad:
            if (d, why) in seen:
                continue
            seen.add((d, why))
            print('  %s —— %s：%s' % (d, why, line))

    if miss or bad:
        print('RESULT=FAIL')
        return 1

    print('PASS｜应期项 %d 个出处已逐行核实；检查点 %d 个均有 why' % (len(yingqi), len(checkpoints)))
    print('RESULT=PASS')
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except SystemExit:
        raise
    except BaseException as exc:
        print('RESULT=CRASH')
        print('异常: %r' % (exc,))
        sys.exit(3)
