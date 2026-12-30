#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""塔罗入口闸回归 —— 2026-12-14 建，2026-12-15 扩

## 为什么要有它

AGENTS.md：「改动涉及闸门/检查器时，负例要进回归用例，否则漂移时没有任何东西兜底。」
本次修的三处 fail-open 原来**一条回归都没有**（`cells/塔罗/_tests/` 是 0 文件空目录），
所以 `第2格` 写成她、7 位阵只列 6 张、无 asks 阵写「她想回来」，全都 exit 0 一路放行。

## 2026-12-15 加的三条（只数序号行 ≠ 核过牌）

上一版 Q9d 只数「序号行」条数，于是
`1 占位 未给牌` × 7、`[(1),(1),(3)…]` 重复位号，都算出「7 位齐」→ issues=[] / compared=True。
**只数行没有核牌**，是「没比过被写成比过通过」的同一个病换了位置。
现在 Q9d 核三件：位号集合必须恰好 1..N、每行必须自带合法牌名、不许同行多牌。

## 判据（按「负例必须先响，正例必须过」写死，不按当前实现反推）

| 夹具 | 期望 | 必须命中的判据 |
|---|---|---|
| neg-d1-missing-card-7in6.md | FAIL | Q9d（7 位阵只列 6 张） |
| neg-d1-missing-card-7in3.md | FAIL | Q9d（7 位阵只列 3 张） |
| neg-d2-arabic-cell.md | FAIL | O2（`第2格` 写成她） |
| neg-d2-panel-row.md | FAIL | O1 或 O2（盘面行写法取不到正文那条洞） |
| neg-d3-no-asks-spread.md | 未核 | 归属闸 applicable=false / exit 2 |
| neg-q9d-duplicate-position.md | FAIL | Q9d（位号 1 出现两次、缺位 2） |
| neg-q9d-empty-card.md | FAIL | Q9d（第 2 位写「未给牌」） |
| neg-q9d-illegal-card-name.md | FAIL | Q9d（第 7 位「星币二十」不是牌） |
| neg-q9d-two-cards-one-row.md | FAIL | Q9d（第 7 行塞两张牌） |
| neg-q9d-rows-but-no-cards.md | FAIL | Q9d（7 行全无牌名 + 重复位号） |
| pos-compliant-7cards.md | PASS | panel-count 全过 + **check-reading 真实入口 exit 0** |
| pos-celtic-cross-10cards.md | PASS | 同上（10 位阵，验证 1..10 不被截成 1 位） |

**只断言退出码是不够的**：`第2格` 那个负例改前也「跑得动」，只是 exit 0。
所以每条负例都同时断言「命中了指定判据」，否则判据可能一次都没响（假绿）。

**正例必须走真实入口**：2026-12-15 指出上一版正例只跑 panel-count，
panel-count 过 ≠ 能发稿。现在正例同时要求 check-reading.py exit 0 且结论「可以发」。
`check-reading.py` 只读稿、不写 `reading-ship-log.jsonl`（那个是 reading-ship.py 的事），
所以这个回归不产生任何生产发稿日志。

用法：python run_gates.py
退出码：0 全符合期望；1 有不符合
"""
import io
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
# _tests → 塔罗 → cells → divination。shared-tools 与 cells 同级在 divination 下。
DIVINATION = os.path.normpath(os.path.join(HERE, os.pardir, os.pardir, os.pardir))
TOOLS = os.path.join(DIVINATION, 'shared-tools')
PY = sys.executable
ENV = dict(os.environ, PYTHONIOENCODING='utf-8', PYTHONUTF8='1')

# (夹具, 期望退出码集合, 必须在 issues 里的判据前缀, 说明)
NEG_Q9D = [
    ('neg-d1-missing-card-7in6.md', '缺一牌：7 位阵只列 6 张'),
    ('neg-d1-missing-card-7in3.md', '缺四牌：7 位阵只列 3 张'),
    ('neg-q9d-duplicate-position.md', '重复位号 1 + 缺位 2'),
    ('neg-q9d-empty-card.md', '空牌：第 2 位「未给牌」'),
    ('neg-q9d-illegal-card-name.md', '非法牌名：星币二十'),
    ('neg-q9d-two-cards-one-row.md', '一行两张牌'),
    ('neg-q9d-rows-but-no-cards.md', '七行全无牌名 + 重复位号'),
]
NEG_OWN = [
    ('neg-d2-arabic-cell.md', ['O2'], '阿拉伯格号写成她'),
    ('neg-d2-panel-row.md', ['O1', 'O2'], '盘面行写法写成她'),
    ('neg-d3-no-asks-spread.md', [], '无 asks 阵必须未核（exit 2）'),
]
POS = [
    ('pos-compliant-7cards.md', 'pos-compliant-7cards.draw.json', '合规 7 位阵（同 seed 抽牌原盘）'),
    ('pos-celtic-cross-10cards.md', 'pos-celtic-cross-10cards.draw.json', '合规 10 位阵（凯尔特十字，同 seed 抽牌原盘）'),
]


def run(script, path):
    r = subprocess.run([PY, os.path.join(TOOLS, script), path, '--json'],
                       capture_output=True, text=True, encoding='utf-8',
                       errors='replace', env=ENV, timeout=60)
    try:
        d = json.loads(r.stdout)
    except ValueError:
        d = None
    return r.returncode, d, r.stdout


def run_entry(path, draw=None):
    """真实入口：check-reading.py 读稿出结论，不写任何发稿日志。"""
    cmd = [PY, os.path.join(TOOLS, 'check-reading.py'), path]
    if draw:
        expected = {'pos-compliant-7cards.md': 'tarot_relation_seven',
                    'pos-celtic-cross-10cards.md': 'tarot_celtic_cross'}[os.path.basename(path)]
        cmd += ['--draw', draw, '--expected-spread', expected]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8',
                       errors='replace', env=ENV, timeout=120)
    return r.returncode, (r.stdout or '')


def main():
    bad = 0

    for name, desc in NEG_Q9D:
        path = os.path.join(HERE, name)
        if not os.path.exists(path):
            print('  FAIL %-34s 夹具不存在：%s' % (name, path))
            bad += 1
            continue
        code, d, raw = run('panel-count.py', path)
        issues = (d or {}).get('issues') or []
        ok = (code == 1) and any(i.startswith('Q9d') for i in issues)
        bad += 0 if ok else 1
        print('  %-5s %-32s %s  exit=%d issues=%s'
              % ('PASS' if ok else 'FAIL', name, desc, code, issues[:2]))

    for name, want_prefix, desc in NEG_OWN:
        path = os.path.join(HERE, name)
        if not os.path.exists(path):
            print('  FAIL %-34s 夹具不存在：%s' % (name, path))
            bad += 1
            continue
        code, d, raw = run('ownership-gate.py', path)
        issues = (d or {}).get('issues') or []
        applicable = (d or {}).get('info', {}).get('applicable')
        if name.startswith('neg-d3'):
            ok = (code == 2) and (applicable is False)
        else:
            ok = (code == 1) and any(i.startswith(tuple(want_prefix)) for i in issues)
        bad += 0 if ok else 1
        print('  %-5s %-32s %s  exit=%d applicable=%s issues=%s'
              % ('PASS' if ok else 'FAIL', name, desc, code, applicable, issues[:2]))

    for name, draw_name, desc in POS:
        path = os.path.join(HERE, name)
        draw_path = os.path.join(HERE, draw_name)
        if not os.path.exists(path) or not os.path.exists(draw_path):
            print('  FAIL %-34s 夹具或抽牌记录不存在：%s' % (name, path))
            bad += 1
            continue
        p_code, p_d, _ = run('panel-count.py', path)
        p_ok = (p_code == 0) and (p_d or {}).get('verdict') == 'pass'
        e_code, e_out = run_entry(path, draw_path)
        e_ok = (e_code == 0) and ('可以发' in e_out)
        # 10 位阵还要额外确认位号没被截断（1..10 全在）
        idx_ok = True
        if '10cards' in name:
            idx = (p_d or {}).get('info', {}).get('Q9d_盘面序号') or []
            idx_ok = idx == list(range(1, 11))
        ok = p_ok and e_ok and idx_ok
        bad += 0 if ok else 1
        print('  %-5s %-32s %s  panel=%s 入口=%s 位号齐=%s'
              % ('PASS' if ok else 'FAIL', name, desc,
                 'pass' if p_ok else 'FAIL', 'exit0可以发' if e_ok else 'FAIL(%d)' % e_code,
                 idx_ok))

    print()
    total = len(NEG_Q9D) + len(NEG_OWN) + len(POS)
    print('--- %s（%d 例）---' % ('全部符合期望' if not bad else '%d 处不符' % bad, total))
    return 0 if not bad else 1


if __name__ == '__main__':
    sys.exit(main())
