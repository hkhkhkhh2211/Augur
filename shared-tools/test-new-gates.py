#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""新闸回归：K3 corpus-quote / m3-check / quality-gate（PATCH-2026-12-24-07）。
独立文件，不并入 test-delivery-integration.py（其后 35 个测试保持原样）。
夹具：shared-tools/testdata/new-gates/。
用法：在 shared-tools 目录 py -3 -B -X utf8 test-new-gates.py
退出码：0 全部符合期望；1 有不符合。
"""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SHIP = HERE / 'reading-ship.py'
QGATE = HERE / 'quality-gate.py'
TD = HERE / 'testdata' / 'new-gates'
DRAW = TD / 'draw-photo-pair.json'
ENV = dict(os.environ, PYTHONIOENCODING='utf-8')


def run_ship(fixture):
    with tempfile.TemporaryDirectory() as td:
        log = Path(td) / 'log.jsonl'
        p = subprocess.run([sys.executable, '-B', str(SHIP), str(fixture), '--check',
                            '--draw', str(DRAW), '--expected-spread', 'tarot_relation_seven',
                            '--log', str(log)],
                           capture_output=True, text=True, encoding='utf-8', errors='replace',
                           env=ENV, timeout=90)
        return p.returncode, (p.stdout or '') + (p.stderr or '')


def run_qgate(path):
    p = subprocess.run([sys.executable, '-B', str(QGATE), str(path)],
                       capture_output=True, text=True, encoding='utf-8', errors='replace',
                       env=ENV, timeout=60)
    return p.returncode, (p.stdout or '') + (p.stderr or '')


cases = [
    ('K3 真引文（迟讷）', 0, 'corpus-quote.py exit=0', lambda: run_ship(TD / 'k3-pos-tarot.md')),
    ('K3 假引文（她一直放不下你）', 1, 'corpus-quote.py exit=1', lambda: run_ship(TD / 'k3-neg-tarot.md')),
    ('K3 无引文 NA', 0, 'corpus-quote.py exit=NA', lambda: run_ship(TD / 'k3-na-tarot.md')),
    ('m3 坏牌稿', 1, 'm3-check.py exit=1', lambda: run_ship(TD / 'm3-bad.md')),
    ('m3 正常 tarot 稿（带牌名+对冲）', 0, 'm3-check.py exit=0', lambda: run_ship(TD / 'm3-normal-tarot.md')),
    ('quality-gate 224 人话稿', 0, '[G4 建议本人可做+可观察] PASS', lambda: run_qgate(TD / '224-human.md')),
    ('quality-gate 含术语稿', 1, '[G1 术语零出现] FAIL', lambda: run_qgate(TD / '224-with-terms.md')),
]


def main():
    out = []
    allok = True
    for name, want, marker, fn in cases:
        code, txt = fn()
        ok = (code == want) and (marker in txt)
        allok = allok and ok
        hits = [l.strip() for l in txt.splitlines()
                if any(k in l for k in ('corpus-quote', 'm3-check', 'G1 ', 'G2 ', 'G3 ', 'G4 ', 'RESULT='))]
        out.append('=== %s === expect exit=%d (%s) got exit=%d -> %s'
                   % (name, want, marker, code, 'OK' if ok else 'MISMATCH'))
        out += ['  ' + h for h in hits[:6]]
        out.append('')
    out.append('SUMMARY: ' + ('ALL PASS' if allok else 'FAILED') + ' (cases=%d)' % len(cases))
    print('\n'.join(out))
    return 0 if allok else 1


if __name__ == '__main__':
    sys.exit(main())
