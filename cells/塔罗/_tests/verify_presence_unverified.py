#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""正缘七张 asks 未核闸的隔离副本回归：不补猜测值，也不写正式登记。"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import hashlib

HERE = os.path.dirname(os.path.abspath(__file__))
DIVINATION = os.path.normpath(os.path.join(HERE, os.pardir, os.pardir, os.pardir))
DRAW = os.path.join(DIVINATION, 'kit-tools', 'kit-tools', 'tarot-draw.py')
SEED = 'presence-unverified|2026-12-15'
CANDIDATE = r'D:\讨论专区\人设历代版本\大肥鱼工作区\.botharness\tarot-asks-recovery\remaining38\presence_partner_seven.candidate.json'
CANDIDATE_SHA256 = '69EBD901A25950A14314E4D4EFF6D30856CCDF4BBB829270BE6879AA07AC6802'
POSITIONS = [
    '这个人出现的条件（什么变了才会遇到）',
    '你遇到这个人时，能看见的是什么（只写可观察特征，不写性格推断）',
    '相遇的场景（在哪、做什么）',
    '你自己现在卡在哪（你的那一侧）',
    '时间窗口（不是日期，是哪一类时段）',
    '你要先做的一件事',
    '这段关系开始的质地（非必然结局）',
]
CANDIDATE_POSITIONS = {
    1: {'status': 'unverified', 'value': None, 'candidates': ['env', 'situation']},
    6: {'status': 'unverified', 'value': None, 'candidates': ['self', 'situation']},
    7: {'status': 'unverified', 'value': None, 'candidates': ['relation', 'situation']},
}


def build_copy(tmp):
    dst = os.path.join(tmp, 'divination')
    os.makedirs(os.path.join(dst, 'kit-tools', 'kit-tools'), exist_ok=True)
    shutil.copy(DRAW, os.path.join(dst, 'kit-tools', 'kit-tools', 'tarot-draw.py'))
    src_t = os.path.join(DIVINATION, 'cells', '塔罗')
    dst_t = os.path.join(dst, 'cells', '塔罗')
    os.makedirs(os.path.join(dst_t, 'decks'), exist_ok=True)
    for name in ('牌阵登记.json', 'card-ownership.json', 'cards_with_waite.json'):
        shutil.copy(os.path.join(src_t, name), os.path.join(dst_t, name))
    for name in ('tarotoo-cards-78.json', 'rws-imagery.json'):
        shutil.copy(os.path.join(src_t, 'decks', name), os.path.join(dst_t, 'decks', name))
    return dst, os.path.join(dst_t, '牌阵登记.json'), os.path.join(dst, 'kit-tools', 'kit-tools', 'tarot-draw.py')


def run(script, cwd):
    return subprocess.run(
        [sys.executable, '-B', '-X', 'utf8', script, '--seed', SEED,
         '--spread-name', 'presence_partner_seven', '--n', '7'],
        cwd=cwd, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=30)


def unverified(proc):
    text = (proc.stdout or '') + (proc.stderr or '')
    return proc.returncode == 2 and '[UNVERIFIED]' in text and 'asks' in text and '没有 asks' in text


def digest(path):
    with open(path, 'rb') as stream:
        return hashlib.sha256(stream.read()).hexdigest()


def main():
    reg_path = os.path.join(DIVINATION, 'cells', '塔罗', '牌阵登记.json')
    log_path = os.path.join(DIVINATION, os.pardir, '.botharness', 'divination-delivery', 'reading-ship-log.jsonl')
    formal_reg_hash = digest(reg_path)
    formal_log_hash = digest(log_path)
    original = json.load(open(reg_path, encoding='utf-8'))['presence_partner_seven']
    candidate = json.load(open(CANDIDATE, encoding='utf-8'))
    by_position = {x['position']: x for x in candidate.get('asks_candidates', [])}
    checks = []
    checks.append(('formal positions match candidate positions', original['positions']['tarot'] == POSITIONS))
    checks.append(('formal entry has no asks', not original.get('asks')))
    checks.append(('candidate source SHA is captured version', candidate.get('source', {}).get('sha256') == CANDIDATE_SHA256))
    checks.append(('candidate source points to this spread', candidate.get('spread') == 'presence_partner_seven'))
    status_text = candidate.get('asks_status', '')
    checks.append(('candidate status documents missing original mapping', '原始逐位 asks 映射' in status_text and '不得按常见阵型填值' in status_text))
    checks.append(('candidate list contains all seven positions', set(by_position) == set(range(1, 8))))
    for pos, expected in CANDIDATE_POSITIONS.items():
        row = by_position.get(pos, {})
        ok = (row.get('status') == expected['status'] and row.get('value') is expected['value']
              and row.get('candidates') == expected['candidates'])
        checks.append((f'candidate pos {pos} remains explicitly unverified', ok))
        if not ok:
            print(f'FAIL candidate pos {pos}: {row!r}')
    with tempfile.TemporaryDirectory(prefix='presence-asks-gate-') as tmp:
        _dst, copied_registry, copied_draw = build_copy(tmp)
        proc = run(DRAW, DIVINATION)
        checks.append(('formal draw gate returns UNVERIFIED/exit2', unverified(proc)))
        if not unverified(proc):
            print((proc.stdout or '')[-900:], (proc.stderr or '')[-300:])
        copied = json.load(open(copied_registry, encoding='utf-8'))
        checks.append(('white-listed fixture equals formal entry', copied['presence_partner_seven'] == original))
        copied_run = run(copied_draw, _dst)
        checks.append(('white-listed draw copy returns UNVERIFIED/exit2', unverified(copied_run)))
        if not unverified(copied_run):
            print((copied_run.stdout or '')[-900:], (copied_run.stderr or '')[-300:])
    checks.append(('formal registry remained unchanged', digest(reg_path) == formal_reg_hash))
    checks.append(('production delivery log remained unchanged', digest(log_path) == formal_log_hash))
    for label, ok in checks:
        print(('PASS' if ok else 'FAIL') + ' ' + label)
    print(f'result={sum(ok for _, ok in checks)}/{len(checks)}')
    return 0 if all(ok for _, ok in checks) else 1


if __name__ == '__main__':
    sys.exit(main())
