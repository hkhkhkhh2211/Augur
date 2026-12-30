#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""塔罗抽牌原盘核对回归（2026-12-15）。

检 check-reading.py 的 --draw 真连：同 seed 正例过；牌位对调必拦；
没有 --draw（或只有稿内自报签名）时必须 UNVERIFIED（exit 2），不是 PASS。
不运行 reading-ship，因此不写发稿日志。
"""
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
DIVINATION = os.path.normpath(os.path.join(HERE, os.pardir, os.pardir, os.pardir))
TOOLS = os.path.join(DIVINATION, 'shared-tools')
PY = sys.executable
ENV = dict(os.environ, PYTHONIOENCODING='utf-8', PYTHONUTF8='1')


def run_entry(path, draw=None):
    cmd = [PY, os.path.join(TOOLS, 'check-reading.py'), path]
    if draw:
        # 预期阵型由固定测试题给出，不读取待查抽牌记录来生成。
        chosen = ('tarot_celtic_cross' if os.path.basename(path) == 'pos-celtic-cross-10cards.md'
                  else 'tarot_relation_seven')
        cmd += ['--draw', draw, '--expected-spread', chosen]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8',
                       errors='replace', env=ENV, timeout=120)
    return r.returncode, (r.stdout or '') + (r.stderr or '')


def main():
    pos = os.path.join(HERE, 'pos-compliant-7cards.md')
    pos_draw = os.path.join(HERE, 'pos-compliant-7cards.draw.json')
    neg = os.path.join(HERE, 'neg-draw-swapped-positions.md')
    neg_draw = os.path.join(HERE, 'neg-draw-swapped-positions.draw.json')
    celtic = os.path.join(HERE, 'pos-celtic-cross-10cards.md')
    celtic_draw = os.path.join(HERE, 'pos-celtic-cross-10cards.draw.json')
    bad = 0

    cases = [
        ('正例同 seed 带原盘', pos, pos_draw, 0, ['抽牌原盘核对（--draw）: 过', '结论: 可以发']),
        ('正例无原盘必须未核', pos, None, 2, ['UNVERIFIED', '结论: 未核']),
        ('牌位对调必须拦', neg, neg_draw, 1, ['牌名不符', '结论: 不许发']),
        ('牌位对调但无原盘仍必须未核', neg, None, 2, ['UNVERIFIED', '结论: 未核']),
        ('10 位正例同 seed 带原盘', celtic, celtic_draw, 0, ['抽牌原盘核对（--draw）: 过', '结论: 可以发']),
    ]
    with tempfile.TemporaryDirectory() as td:
        # 1) 稿内自报签名，但没有 --draw：不得因此 PASS
        selfsig = os.path.join(td, 'self-reported-signature.md')
        with open(neg, encoding='utf-8') as fh:
            text = fh.read()
        with open(selfsig, 'w', encoding='utf-8') as fh:
            fh.write(text + '\n签名：F05E2E42D8C8B6E3\n')
        cases.append(('稿内自报签名但无原盘', selfsig, None, 2, ['UNVERIFIED', '结论: 未核']))

        # 2) 原盘 JSON 位序被改（签名没有重算）→ 必须拦
        with open(pos_draw, encoding='utf-8') as fh:
            d = json.load(fh)
        a, b = d['positions'][0], d['positions'][6]
        for key in ('card_id', 'name_en', 'name_cn', 'orientation'):
            a[key], b[key] = b[key], a[key]
        tampered = os.path.join(td, 'tampered.draw.json')
        with open(tampered, 'w', encoding='utf-8') as fh:
            json.dump(d, fh, ensure_ascii=False)
        cases.append(('原盘 JSON 被篡改', pos, tampered, 1,
                      ['signature', '牌名不符']))

        for name, path, draw, want_code, must in cases:
            code, out = run_entry(path, draw)
            ok = (code == want_code) and all(s in out for s in must)
            bad += 0 if ok else 1
            print('  %-5s %-28s exit=%d（期望 %d）'
                  % ('PASS' if ok else 'FAIL', name, code, want_code))
            if not ok:
                print('      漏掉的判据：%s' % [s for s in must if s not in out])
    print('--- %s（%d 例）---' % ('全部符合期望' if not bad else '%d 处不符' % bad, len(cases)))
    return 0 if not bad else 1


if __name__ == '__main__':
    sys.exit(main())
