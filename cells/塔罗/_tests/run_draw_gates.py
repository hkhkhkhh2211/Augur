#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""塔罗抽牌入口 G03 回归 —— 2026-12-14 建

## 管什么

`tarot-draw.py` 是抽牌入口（登记阵闸门就在那里）。2026-12-14 前的两个 fail-open：

1. **disabled 阵照抽**：`_meta.blocked_spreads` 写着 horseshoe / relationship_seven
   不可抽，工具里一个 blocked 字样都没有 → 实测两阵都退出 0。
   **登记册写了禁令，工具不读**；禁令不生效等于没有禁令。
2. **归属表缺失被当成通过**：`load_ownership()` 读不到就返回 {}，于是
   `ownership_alert()` 得 None →「没报警」被读成「归属对账通过」，
   `--selftest` 里还专门断言「归属表缺失：不崩且警告数==0 = PASS」。
   缺表该说的是「归属未核」，不是「警告 0 = 好」。

## 判据（负例先 FAIL，正例再 PASS）

| 用例 | 期望 |
|---|---|
| disabled: horseshoe | exit 2，输出含 `blocked` |
| disabled: relationship_seven | exit 2，输出含 `blocked` |
| missing ownership（临时副本删掉 card-ownership.json） | exit 2，输出含 `[UNVERIFIED]` |
| 正常登记阵 tarot_relation_seven | exit 0，签名稳定 `EA6B3DDE85B097B4` |
| 原 `--selftest` | exit 0 |

**变异只在临时副本**：missing-ownership 那一格把 divination 树拷到
TemporaryDirectory，删掉 card-ownership.json 再跑，不碰主树。
**不改登记册数据**、不搜私密案例、不写发稿日志（本脚本只调 tarot-draw）。

用法：python run_draw_gates.py
退出码：0 全符合期望；1 有不符合
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
DIVINATION = os.path.normpath(os.path.join(HERE, os.pardir, os.pardir, os.pardir))
DRAW = os.path.join(DIVINATION, 'kit-tools', 'kit-tools', 'tarot-draw.py')
PY = sys.executable
ENV = dict(os.environ, PYTHONIOENCODING='utf-8', PYTHONUTF8='1')


def run(script, args, cwd=None):
    r = subprocess.run([PY, script] + args, capture_output=True, text=True,
                       encoding='utf-8', errors='replace', env=ENV,
                       timeout=120, cwd=cwd)
    return r.returncode, (r.stdout or '') + (r.stderr or '')


def case_disabled(name):
    code, out = run(DRAW, ['--seed', 'G03-disable|%s' % name, '--spread-name', name, '--n', '7'])
    return (code == 2) and ('blocked' in out), code, out


def case_normal():
    code, out = run(DRAW, ['--seed', 'seed-x', '--spread-name', 'tarot_relation_seven', '--n', '7'])
    ok = (code == 0) and ('EA6B3DDE85B097B4' in out)
    return ok, code, out


def case_missing_ownership():
    """临时副本：删掉 card-ownership.json 后再跑同一种子。"""
    tmp = tempfile.mkdtemp(prefix='g03-own-')
    try:
        own = build_whitelist_copy(tmp, mutate='drop-ownership')
        code, out = run(os.path.join(tmp, 'divination', 'kit-tools', 'kit-tools', 'tarot-draw.py'),
                        ['--seed', 'G03-own|missing|2026-12-15',
                         '--spread-name', 'tarot_relation_seven', '--n', '7'])
        return (code == 2) and ('[UNVERIFIED]' in out) and (not os.path.exists(own)), code, out
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def build_whitelist_copy(tmp, mutate=None):
    """只复制脚本 + 必需塔罗公开资源白名单，不 copy 整棵 divination。

    2026-12-15 修：原来 `shutil.copytree(DIVINATION, ...)` 会把 corpus、ledger、
    私密案例一起拷进临时目录——回归不该碰这些。只拷 5 个文件，逐个列名。

    mutate:
      · None          → 原样
      · 'drop-ownership' → 删 card-ownership.json
      · 'all-illegal'    → 78 张 energy 全改成非法值
      · 'drop-one-card'  → 删掉抽中那张（Five of Wands，见 seed）
      · 'blocked-not-dict' → 登记册有效，但 _meta.blocked_spreads 改成数组
    返回 ownership 文件路径。
    """
    import json
    dst = os.path.join(tmp, 'divination')
    os.makedirs(os.path.join(dst, 'kit-tools', 'kit-tools'), exist_ok=True)
    shutil.copy(os.path.join(DIVINATION, 'kit-tools', 'kit-tools', 'tarot-draw.py'),
                os.path.join(dst, 'kit-tools', 'kit-tools', 'tarot-draw.py'))
    tarot = os.path.join(dst, 'cells', '塔罗')
    os.makedirs(os.path.join(tarot, 'decks'), exist_ok=True)
    for rel in ('牌阵登记.json', 'card-ownership.json', 'cards_with_waite.json'):
        shutil.copy(os.path.join(DIVINATION, 'cells', '塔罗', rel), os.path.join(tarot, rel))
    for rel in ('tarotoo-cards-78.json', 'rws-imagery.json'):
        shutil.copy(os.path.join(DIVINATION, 'cells', '塔罗', 'decks', rel),
                    os.path.join(tarot, 'decks', rel))
    own = os.path.join(tarot, 'card-ownership.json')
    if mutate == 'drop-ownership':
        os.remove(own)
    elif mutate in ('all-illegal', 'drop-one-card'):
        with open(own, encoding='utf-8') as f:
            o = json.load(f)
        if mutate == 'all-illegal':
            for v in o['ownership'].values():
                v['energy'] = 'ILLEGAL'
        else:
            o['ownership'].pop('Five of Wands', None)
        with open(own, 'w', encoding='utf-8') as f:
            json.dump(o, f, ensure_ascii=False)
    elif mutate == 'blocked-not-dict':
        reg = os.path.join(tarot, '牌阵登记.json')
        with open(reg, encoding='utf-8') as f:
            d = json.load(f)
        d['_meta']['blocked_spreads'] = ['horseshoe', 'relationship_seven', 'chakra_seven']
        with open(reg, 'w', encoding='utf-8') as f:
            json.dump(d, f, ensure_ascii=False)
    return own


def case_all_illegal_ownership():
    """78 张 energy 全非法 → 必须 exit 2（改前实测 exit 0）。"""
    tmp = tempfile.mkdtemp(prefix='g03-badown-')
    try:
        build_whitelist_copy(tmp, mutate='all-illegal')
        code, out = run(os.path.join(tmp, 'divination', 'kit-tools', 'kit-tools', 'tarot-draw.py'),
                        ['--seed', 'G03-badown|all|2026-12-15',
                         '--spread-name', 'tarot_relation_seven', '--n', '7'])
        return (code == 2) and ('[UNVERIFIED]' in out) and ('bad-energy' in out), code, out
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def case_drop_one_card():
    """只删抽中那张（Five of Wands）的归属 → 必须 exit 2（改前实测 exit 0）。"""
    tmp = tempfile.mkdtemp(prefix='g03-misscard-')
    try:
        build_whitelist_copy(tmp, mutate='drop-one-card')
        code, out = run(os.path.join(tmp, 'divination', 'kit-tools', 'kit-tools', 'tarot-draw.py'),
                        ['--seed', 'G03-badown|all|2026-12-15',
                         '--spread-name', 'tarot_relation_seven', '--n', '7'])
        return (code == 2) and ('[UNVERIFIED]' in out) and ('missing-card' in out), code, out
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def case_blocked_not_dict():
    """登记册有效但 _meta.blocked_spreads 非 dict → 不能当空禁令放行（改前 exit 0）。"""
    tmp = tempfile.mkdtemp(prefix='g03-badblocked-')
    try:
        build_whitelist_copy(tmp, mutate='blocked-not-dict')
        code, out = run(os.path.join(tmp, 'divination', 'kit-tools', 'kit-tools', 'tarot-draw.py'),
                        ['--seed', 'G03-badblocked|x|2026-12-15',
                         '--spread-name', 'horseshoe', '--n', '7'])
        return (code == 2) and ('禁用阵配置读不出来' in out), code, out
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def case_no_asks():
    """现行未登记 asks 的时机三张应在抽前退出。"""
    code, out = run(DRAW, ['--entropy', '--spread-name', 'tarot_timing_three', '--n', '3'])
    ok = (code == 2 and '[UNVERIFIED]' in out and '没有 asks' in out
          and '熵源：' not in out and '本次抽牌签名' not in out)
    return ok, code, out


def case_full_asks_positive():
    """完整登记阵（带 asks）→ 解释状态 ok，exit 0；正例对照无 asks 的负例。"""
    code, out = run(DRAW, ['--seed', 'seed-x', '--spread-name', 'tarot_relation_seven', '--n', '7'])
    ok = (code == 0) and ('EA6B3DDE85B097B4' in out) and ('[UNVERIFIED]' not in out)
    return ok, code, out


def case_asks_bad_schema(variant):
    """asks 类型/允许值不合法的临时副本 → 必须 exit 2（改前实测 exit 0）。

    2026-12-15 窄 Schema 复核：`ASKS_KNOWN` 原来只判 `bool(ASKS) and len(ASKS)==len(positions)`，
    于是 'abcdefg'（7 字符字符串，长度恰好=位数）与 ['self',...,'BOGUS']（含非法值）
    都被当作「已核」→ exit 0。**类型与允许值没验，等于没验。**
    variant: 'string' | 'badvalue'
    """
    tmp = tempfile.mkdtemp(prefix='g03-asks-%s-' % variant)
    try:
        build_whitelist_copy(tmp)
        reg = os.path.join(tmp, 'divination', 'cells', '塔罗', '牌阵登记.json')
        with open(reg, encoding='utf-8') as f:
            d = json.load(f)
        if variant == 'string':
            d['tarot_relation_seven']['asks'] = 'abcdefg'
        else:
            d['tarot_relation_seven']['asks'] = [
                'self', 'other', 'relation', 'situation', 'other', 'situation', 'BOGUS']
        with open(reg, 'w', encoding='utf-8') as f:
            json.dump(d, f, ensure_ascii=False)
        code, out = run(os.path.join(tmp, 'divination', 'kit-tools', 'kit-tools', 'tarot-draw.py'),
                        ['--seed', 'seed-x', '--spread-name', 'tarot_relation_seven', '--n', '7'])
        want = 'asks 不是数组' if variant == 'string' else 'asks 含非法值'
        return (code == 2) and ('[UNVERIFIED]' in out) and (want in out), code, out
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def case_role_map(name, expected, signature):
    with open(os.path.join(DIVINATION, 'cells', '塔罗', '牌阵登记.json'), encoding='utf-8') as f:
        entry = json.load(f)[name]
    code, out = run(DRAW, ['--seed', 'public-regression', '--spread-name', name,
                           '--n', str(len(expected))])
    ok = (entry.get('asks') == expected and code == 0 and signature in out
          and '[UNVERIFIED]' not in out)
    if len(expected) == 3:
        rules = entry['reading_rules']
        links = rules['linkages']
        ok = (ok and rules['conclusion_positions'] == [3]
              and [x['pair'] for x in links] == [[1, 2], [2, 3]]
              and all(x.get('kind') and ('[位%d-%d] %s' % (*x['pair'], x['kind'])) in out
                      and x['rule'] in out and x['on_conflict'] in out for x in links))
    return ok, code, out


def case_selftest():
    code, out = run(DRAW, ['--selftest'])
    return (code == 0) and ('全部符合期望' in out), code, out


def main():
    bad = 0
    cases = [
        ('disabled: horseshoe', lambda: case_disabled('horseshoe')),
        ('disabled: relationship_seven', lambda: case_disabled('relationship_seven')),
        ('missing ownership（临时副本）', case_missing_ownership),
        ('all-illegal energy（临时副本）', case_all_illegal_ownership),
        ('drop-one-card（临时副本）', case_drop_one_card),
        ('blocked-not-dict（临时副本）', case_blocked_not_dict),
        ('asks 是字符串（临时副本）', lambda: case_asks_bad_schema('string')),
        ('asks 含非法值（临时副本）', lambda: case_asks_bad_schema('badvalue')),
        ('no-asks 阵（归属未核）', case_no_asks),
        ('镜像十张逐格对象', lambda: case_role_map('tarot_mirror_ten', ['self']*5 + ['other']*5, '622CE6759A385022')),
        ('维纳斯八张逐格对象', lambda: case_role_map('tarot_venus_eight', ['self', 'other', 'relation', 'other', 'self', 'relation', 'relation', 'situation'], '9EC52C8638BD7F88')),
        ('现状阻碍走向', lambda: case_role_map('tarot_three', ['situation'] * 3, 'CBDC4370B6817E77')),
        ('成因主阻力与走向', lambda: case_role_map('past_present_future', ['situation'] * 3, 'CBDC4370B6817E77')),
        ('过去现在未来', lambda: case_role_map('tarot_timeline', ['situation'] * 3, 'CBDC4370B6817E77')),
        ('问题本人行动与走向', lambda: case_role_map('tarot_problem_action_outcome', ['situation', 'self', 'situation'], 'CBDC4370B6817E77')),
        ('完整 asks 阵（正例）', case_full_asks_positive),
        ('原先正常登记阵 tarot_relation_seven', case_normal),
        ('原 --selftest', case_selftest),
    ]
    for label, fn in cases:
        ok, code, out = fn()
        bad += 0 if ok else 1
        tail = [l for l in (out or '').splitlines() if l.strip()][:2]
        print('  %-5s %-32s exit=%d  %s'
              % ('PASS' if ok else 'FAIL', label, code, ' | '.join(tail)[:110]))
    print()
    print('--- %s ---' % ('全部符合期望' if not bad else '%d 处不符' % bad))
    return 0 if not bad else 1


if __name__ == '__main__':
    sys.exit(main())
