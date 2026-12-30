#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""交付前一条命令跑完当前文体的全部闸（2026-11-26 建；2026-11-27 改三处）

  python check-reading.py <解读稿.md>

改前 → 改后（2026-11-27，起因是拿六爻稿跑了一遍）：

① **加六爻路线**。改前只有塔罗三道；拿一篇六爻稿跑是「不合格 10 项」——
   牌名 0 种、没有【场景】、没有赌，**其中没有一项是为六爻设计的**。
   现在先问 liuyao-gate 适不适用，适用就走六爻闸，塔罗三道明写「不适用，未跑」。

② **三态显示**。改前打印「③ 盘面守恒: 过」，其实 panel-count 返回的是
   `applicable=false / verdict=not-applicable`——**把「没得比」记成「查过且通过」，
   正是它自己文档第一句警告的那个错**（「绿的时候最危险」）。现在分 过／没得比／命中。

③ **结论行三值**：可以发／不许发／**未覆盖**。没有任何适用检查器跑过的稿子，
   不许显示成通过。

退出码：0 = 所有适用检查都过、没有未核项；1 = 有 FAIL；2 = 无适用检查或存在未核项（不等于通过）。
"""
import subprocess
import sys
import io
import os
import json
import tempfile
import hashlib
import re

HERE = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable
ROOT = os.path.normpath(os.path.join(HERE, os.pardir))
ENV = dict(os.environ, PYTHONIOENCODING='utf-8', PYTHONUTF8='1')
VERIFY_FACTS = os.path.join(ROOT, 'liuyao', 'engine', 'scripts', 'verify_facts.py')
TAROT_OWN_FILE = os.path.join(ROOT, 'cells', '塔罗', 'card-ownership.json')
TAROT_CARDS_FILE = os.path.join(ROOT, 'cells', '塔罗', 'decks', 'tarotoo-cards-78.json')


def find_chart_source(path, session=None):
    """找与六爻稿配对的盘面 JSON（事实对账的唯一事实源）。

    查找顺序：显式 --session / 环境变量 LIUYAO_SESSION / 同目录配名文件
    （<stem>.session.json、<stem>.chart.json、<stem>.json、<stem>.run.json；
    liuyao-<x>.md 也接受 <x>.json 这种现有命名）。
    只读该 JSON，不读 artifacts、不读私人文稿目录。
    """
    candidates = []
    if session:
        candidates.append(session)
    env_session = os.environ.get('LIUYAO_SESSION')
    if env_session:
        candidates.append(env_session)
    stem = os.path.splitext(os.path.basename(path))[0]
    base = os.path.dirname(os.path.abspath(path))
    names = [stem, stem + '.session', stem + '.chart', stem + '.run']
    if stem.startswith('liuyao-'):
        rest = stem[len('liuyao-'):]
        names += [rest, rest + '.session', rest + '.chart', rest + '.run']
    for n in names:
        candidates.append(os.path.join(base, n + '.json'))
    for c in candidates:
        if not c or not os.path.isfile(c):
            continue
        try:
            with io.open(c, encoding='utf-8') as fh:
                d = json.load(fh)
        except (OSError, ValueError):
            continue
        if not isinstance(d, dict):
            continue
        r = d.get('result') if isinstance(d.get('result'), dict) else d
        if isinstance(r, dict) and isinstance(r.get('chart'), dict):
            return c
    return None


def run_fact_audit(session, path):
    """用 verify_facts 对稿件做盘面事实对账。返回 (state, issues)。

    state：'过' / '不合格 N 项' / '没得比'（未核）。
    verify_facts 的 JSON accepted 与退出码必须一致；不一致按检查器故障处理。
    """
    if not os.path.exists(VERIFY_FACTS):
        return '不合格 1 项', ['verify_facts.py 不存在（检查器缺失不等于通过）']
    out = tempfile.NamedTemporaryFile('w', delete=False, encoding='utf-8', suffix='.json')
    out_path = out.name
    out.close()
    try:
        r = subprocess.run([PY, VERIFY_FACTS, '--chart', session, '--report', path,
                            '--output', out_path],
                           capture_output=True, text=True, encoding='utf-8',
                           errors='replace', env=ENV, timeout=60)
        try:
            with io.open(out_path, encoding='utf-8') as fh:
                d = json.load(fh)
        except (OSError, ValueError):
            d = None
        if not isinstance(d, dict) or 'accepted' not in d:
            return '不合格 1 项', ['事实对账检查器未给出可解析结果（退出码 %s）' % r.returncode]
        accepted = bool(d.get('accepted'))
        if accepted != (r.returncode == 0):
            return '不合格 1 项', ['事实对账退出码与 JSON accepted 不一致：exit=%s accepted=%s'
                                   % (r.returncode, accepted)]
        if r.returncode not in (0, 2):
            return '不合格 1 项', ['事实对账异常退出 %s' % r.returncode]
        errs = d.get('errors') or []
        unver = d.get('unverified') or []
        if errs or unver:
            iss = []
            for e in errs:
                iss.append('事实对账 %s：%s（盘面=%s）'
                           % (e.get('type'), e.get('claimed', ''), e.get('actual', e.get('actorElement', ''))))
            for u in unver:
                iss.append('事实对账未核 %s：%s（%s）' % (u.get('type'), u.get('claimed', ''), u.get('reason', '')))
            return '不合格 %d 项' % len(iss), iss
        return '过', []
    except (OSError, subprocess.TimeoutExpired) as exc:
        return '不合格 1 项', ['事实对账检查器执行失败: %s' % exc]
    finally:
        try:
            os.remove(out_path)
        except OSError:
            pass


def run(script, path):
    full = os.path.join(HERE, script)
    if not os.path.exists(full):
        # An unavailable checker is an integration failure, not a non-applicable result.
        return {'ok': False, 'applicable': True, 'checker_error': True,
                'issues': ['%s 不存在（检查器缺失不等于通过）' % script], 'info': {}}
    try:
        r = subprocess.run([PY, full, path, '--json'],
                           capture_output=True, text=True, encoding='utf-8',
                           errors='replace', env=ENV, timeout=30)
        d = json.loads(r.stdout)
        if not isinstance(d, dict):
            raise ValueError('检查器 JSON 必须为对象')
        if r.returncode not in (0, 1, 2):
            raise ValueError('异常退出 %s' % r.returncode)
        if d.get('ok') is True and r.returncode != 0:
            raise ValueError('ok=True 但退出码非零')
        if d.get('ok') is False and r.returncode == 0:
            raise ValueError('ok=False 但退出码为零')
        return d
    except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
        return {'ok': False, 'applicable': True, 'checker_error': True,
                'issues': ['检查器 %s 执行失败: %s' % (script, exc)], 'info': {}}


def tri(d):
    """三态：过／没得比／不合格。有 verdict 的一律只认 applicable + verdict，不拿 ok 顶。"""
    if 'verdict' in d:
        if d.get('applicable') is False or d.get('verdict') == 'not-applicable':
            return '没得比', []
        return ('过' if d.get('verdict') == 'pass' else '命中'), d.get('issues') or []
    if d.get('applicable') is False or d.get('info', {}).get('applicable') is False:
        return '没得比', []
    if d.get('ok'):
        return '过', []
    issues = d.get('issues') or []
    return '不合格 %d 项' % len(issues), issues


def show(no, name, state, issues):
    print('%s %s: %s' % (no, name, state))
    for i in issues:
        print('   - %s' % i)
    return (name, state)


def _load_tarot_ref():
    """Load the 78-card names / id map / ownership table used by the draw check."""
    try:
        with io.open(TAROT_OWN_FILE, encoding='utf-8') as fh:
            own = (json.load(fh) or {}).get('ownership') or {}
        with io.open(TAROT_CARDS_FILE, encoding='utf-8') as fh:
            cards = json.load(fh)
    except (OSError, ValueError):
        return None
    id2name = {}
    if isinstance(cards, list):
        for c in cards:
            if isinstance(c, dict) and 'id' in c and 'name' in c:
                id2name[c['id']] = c['name']
    names = []
    if isinstance(own, dict):
        for en, v in own.items():
            if isinstance(v, dict) and v.get('name_cn'):
                names.append(v['name_cn'])
    if not names or not id2name:
        return None
    return {'names': sorted(set(names), key=len, reverse=True),
            'id2name': id2name, 'own': own}


def _paras(text):
    return [p.strip() for p in re.split(r'\n\s*\n', text) if p.strip()]


def _find_panel(text):
    for p in _paras(text):
        if p.startswith(('盘面', '【盘面】', '盘面：', '盘面:')):
            return p
    return None


from _boundary import tarot_panel_part as _tarot_panel_part


def _match_card_names(line, names):
    found = []
    for n in names:
        if not n:
            continue
        start = 0
        while True:
            i = line.find(n, start)
            if i < 0:
                break
            if n == '塔' and line[i + 1:i + 2] == '罗':
                start = i + 1
                continue
            found.append((i, n))
            start = i + max(1, len(n))
    found.sort(key=lambda x: x[0])
    out = []
    for i, n in found:
        if any(j <= i and i + len(n) <= j + len(m) and len(m) > len(n)
               for j, m in found):
            continue
        out.append(n)
    return out


def _parse_panel_rows(panel, names, roles=()):
    from _boundary import card_payload
    rows = []
    for line in _tarot_panel_part(panel).splitlines():
        m = re.match(r'^\s*(\d{1,2})\s+\S', line)
        if not m:
            continue
        payload = card_payload(line, roles)
        orient = '逆' if '逆位' in payload else ('正' if '正位' in payload else None)
        rows.append({'num': int(m.group(1)),
                     'names': _match_card_names(payload, names),
                     'orientation': orient, 'line': line.strip()})
    return rows


def _validate_draw_record(data, ref):
    issues = []
    seed = data.get('seed')
    if not isinstance(seed, str) or not seed.strip():
        issues.append('抽牌记录 seed 为空/非字符串')
    positions = data.get('positions')
    if not isinstance(positions, list) or not positions:
        return issues + ['抽牌记录 positions 为空/非数组']
    n = data.get('n')
    if n is not None and n != len(positions):
        issues.append('抽牌记录 n=%s 与 positions 数 %d 不符' % (n, len(positions)))
    picks = []
    seen_pos = set()
    seen_ids = set()
    for idx, p in enumerate(positions):
        if not isinstance(p, dict):
            issues.append('positions[%d] 不是对象' % idx)
            continue
        pos = p.get('position')
        if not isinstance(pos, int):
            issues.append('positions[%d] position 不是整数' % idx)
            continue
        seen_pos.add(pos)
        cid = p.get('card_id')
        ori = p.get('orientation')
        if ori not in ('正', '逆'):
            issues.append('位%s orientation 不是 正/逆：%r' % (pos, ori))
        if not isinstance(cid, int):
            issues.append('位%s card_id 不是整数' % pos)
        if cid in seen_ids:
            issues.append('位%s card_id 重复：%s' % (pos, cid))
        seen_ids.add(cid)
        en = p.get('name_en')
        cn = p.get('name_cn')
        if ref:
            if ref['id2name'].get(cid) != en:
                issues.append('位%s card_id=%s 与牌库 name_en=%s 不符' % (pos, cid, en))
            occ = ref['own'].get(en) if isinstance(en, str) else None
            if not isinstance(occ, dict) or occ.get('name_cn') != cn:
                issues.append('位%s name_en=%s 与归属表 name_cn=%s 不符' % (pos, en, cn))
        picks.append((cid, ori))
    if sorted(seen_pos) != list(range(1, len(positions) + 1)):
        issues.append('positions 位号必须恰好 1..%d，实得 %s'
                      % (len(positions), sorted(seen_pos)))
    try:
        expected_full = hashlib.sha256(
            ('%s|%s' % (seed, picks)).encode('utf-8')).hexdigest().upper()
        if data.get('signature_full') != expected_full:
            issues.append('抽牌记录 signature_full 与 seed+positions 重算不符')
        if data.get('signature') != expected_full[:16]:
            issues.append('抽牌记录 signature 与 seed+positions 重算不符')
    except Exception as exc:  # noqa: BLE001
        issues.append('抽牌记录签名重算失败：%s' % exc)
    return issues


def _spread_contract(data, expected):
    """核对起牌前选定的阵、登记位名和抽牌原始顺序。"""
    if not isinstance(expected, str) or not expected.strip():
        return None, '未提供 --expected-spread，预选阵名未核'
    if data.get('spread_name') != expected:
        return False, '预选阵名不符，不能以抽牌稿改换原阵'
    try:
        with io.open(os.path.join(ROOT, 'cells', '塔罗', '牌阵登记.json'), encoding='utf-8') as f:
            registry = json.load(f)
        blocked = registry['_meta']['blocked_spreads']
        if not isinstance(blocked, dict):
            return None, '禁用清单未核'
        if expected in blocked:
            return False, '该阵已禁用'
        entry = registry[expected]
        roles = entry['positions']['tarot']
        asks = entry.get('asks')
        if (not isinstance(roles, list) or not roles or
                not all(isinstance(r, str) and r.strip() for r in roles) or
                not isinstance(asks, list) or len(asks) != len(roles) or
                not all(a in ('self', 'other', 'relation', 'situation', 'env') for a in asks)):
            return None, '登记位名或逐位对象未核'
        if entry['draw'] != {'tarot': len(roles)}:
            return None, '纯塔罗登记张数未核'
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return None, '无法核实登记阵型'
    rows = data.get('positions')
    if not isinstance(rows, list) or len(rows) != len(roles):
        return False, '原盘位数与登记阵不符'
    for i, (row, role) in enumerate(zip(rows, roles), 1):
        if not isinstance(row, dict) or type(row.get('position')) is not int or row['position'] != i:
            return False, '位号与行序不符'
        if row.get('position_name') != role:
            return False, '第%d位登记位名不符' % i
    return entry, ''


def verify_tarot_draw(path, draw_path, expected_spread=None):
    """Verify the draft's 1..N panel against an explicit tarot-draw JSON record.

    Mis-matched panels are FAIL; missing/unreadable records are UNVERIFIED (not pass).
    The draft's own seed/signature text is never used as evidence.
    """
    if not draw_path:
        print('  [UNVERIFIED] 未提供 --draw：没有抽牌原盘，抽牌原盘核对没做——这不是通过')
        return '没得比', []
    if not os.path.isfile(draw_path):
        print('  [UNVERIFIED] --draw 文件不存在：%s；抽牌原盘核对没做——这不是通过' % draw_path)
        return '没得比', []
    try:
        with io.open(draw_path, encoding='utf-8') as fh:
            data = json.load(fh)
    except (OSError, ValueError) as exc:
        print('  [UNVERIFIED] 抽牌记录读不出来：%s；这不是通过' % exc)
        return '没得比', []
    if not isinstance(data, dict) or any(
            k not in data for k in ('seed', 'spread_name', 'positions', 'signature')):
        print('  [UNVERIFIED] 抽牌记录缺必要字段（schema/seed/spread/positions/signature）；这不是通过')
        return '没得比', []
    ref = _load_tarot_ref()
    if ref is None:
        print('  [UNVERIFIED] 牌库/归属表读不到，抽牌原盘核对没做——这不是通过')
        return '没得比', []
    entry, reason = _spread_contract(data, expected_spread)
    if entry is None:
        print('  [UNVERIFIED] ' + reason)
        return '没得比', [reason]
    if entry is False:
        return '不合格 1 项', [reason]
    issues = _validate_draw_record(data, ref)
    try:
        with io.open(path, encoding='utf-8') as fh:
            text = fh.read()
    except OSError as exc:
        return '不合格 1 项', ['读不了稿子：%s' % exc]
    declarations = re.findall(r'(?m)^[ \t　]*(?:牌)?阵[：:]([^\r\n]*)', text)
    if len(declarations) != 1:
        issues.append('阵名声明须唯一')
    elif declarations[0].strip().removesuffix('。') not in (expected_spread, entry.get('label')):
        issues.append('稿中阵名与预选阵名不符')
    panel = _find_panel(text)
    n = len(data.get('positions') or [])
    if not panel:
        issues.append('稿中找不到【盘面】段，无法与原盘对照')
    else:
        rows = _parse_panel_rows(panel, ref['names'], entry['positions']['tarot'])
        bypos = {}
        for r in rows:
            bypos.setdefault(r['num'], []).append(r)
        if len(rows) != n:
            issues.append('盘面序号行数 %d ≠ 抽牌记录 %d 位' % (len(rows), n))
        if sorted(bypos) != list(range(1, n + 1)):
            issues.append('盘面位号不是恰好 1..%d：%s' % (n, sorted(bypos)))
        for p in sorted([x for x in (data.get('positions') or []) if isinstance(x, dict)],
                        key=lambda x: x.get('position', 0)):
            pos = p.get('position')
            rs = bypos.get(pos) or []
            if not rs:
                issues.append('盘面缺位%s' % pos)
                continue
            r = rs[0]
            # 旧样稿允许略去位名末尾的括号注释，不能略去或改写位名本身。
            role = entry['positions']['tarot'][pos - 1]
            short_role = re.sub(r'（[^（）]*）$', '', role).strip()
            if len(r['names']) == 1:
                prefix = re.sub(r'^\d{1,2}\s+', '', r['line']).rpartition(r['names'][0])[0].strip()
                if not prefix or prefix not in (role, short_role):
                    issues.append('稿件第%d位位名不符' % pos)
            if r['orientation'] != p.get('orientation'):
                issues.append('位%s 方向不符：稿=%s 原盘=%s'
                              % (pos, r['orientation'], p.get('orientation')))
            if len(r['names']) != 1:
                issues.append('位%s 行内牌名数 %d ≠ 1（%s）'
                              % (pos, len(r['names']), '、'.join(r['names']) or '无'))
            elif r['names'][0] != p.get('name_cn'):
                issues.append('位%s 牌名不符：稿=%s 原盘=%s'
                              % (pos, r['names'][0], p.get('name_cn')))
        if len(rows) != len({r['num'] for r in rows}):
            issues.append('盘面存在重复位号')
    if issues:
        return '不合格 %d 项' % len(issues), issues
    print('  抽牌原盘: seed=%s spread=%s signature=%s'
          % (data.get('seed'), data.get('spread_name'), data.get('signature')))
    return '过', []


def main():
    argv = list(sys.argv[1:])
    session = None
    draw = None
    expected_spread = None
    if '--expected-spread' in argv:
        i = argv.index('--expected-spread')
        if argv.count('--expected-spread') != 1 or i + 1 >= len(argv) or argv[i + 1].startswith('--'):
            print('预选阵名须唯一且有值')
            return 2
        expected_spread = argv[i + 1]
        del argv[i:i + 2]
    if '--session' in argv:
        i = argv.index('--session')
        if i + 1 >= len(argv):
            print('用法: python check-reading.py <解读稿.md> [--session <盘面.json>] [--draw <抽牌.json>]')
            return 2
        session = argv[i + 1]
        del argv[i:i + 2]
    if '--draw' in argv:
        i = argv.index('--draw')
        if i + 1 >= len(argv):
            print('用法: python check-reading.py <解读稿.md> [--session <盘面.json>] [--draw <抽牌.json>]')
            return 2
        draw = argv[i + 1]
        del argv[i:i + 2]
    if not argv:
        print('用法: python check-reading.py <解读稿.md> [--session <盘面.json>] [--draw <抽牌.json>]')
        return 2
    path = argv[0]
    states = []
    is_tarot = False
    single_door = None

    print('稿子: %s' % os.path.basename(path))
    ly = run('liuyao-gate.py', path)

    if ly.get('applicable'):
        print('文体: 六爻（liuyao-gate 判为适用）')
        s, iss = tri(ly)
        states.append(show('①', '六爻三闸（单层取义／象义出处／成败依据）', s, iss))
        # ② 六爻事实对账（2026-12-15 接）：对程序盘面事实核对稿里显式主张。
        # 找不到盘面 JSON → 未核（不等于通过），不出稿。
        sess = find_chart_source(path, session)
        if sess:
            print('  事实对账盘面: %s' % os.path.basename(sess))
            s, iss = run_fact_audit(sess, path)
        else:
            s = '没得比'
            iss = []
            print('  [未核] 找不到与稿配对的盘面 JSON（--session / LIUYAO_SESSION / 同目录同名校 JSON）；'
                  '事实对账没做——**这不是通过**')
        states.append(show('②', '六爻事实对账（verify_facts）', s, iss))
        print('③ 塔罗三道（内容四闸／格式七项／盘面守恒）: 不适用，未跑')
    elif ly.get('applicable') is False:
        try:
            with io.open(path, encoding='utf-8') as fh:
                _genre_head = fh.read(3000)
        except OSError:
            _genre_head = ''
        explicit_tarot = any(tag in _genre_head for tag in ('【文体】塔罗', '【文体】纯塔罗', '【文体】:塔罗', '【文体】:纯塔罗'))
        # 旧入口兼容：老稿不写【文体】，只要六爻闸判不适用且稿里有盘面段，
        # 仍按塔罗走；抽牌原记录与预选阵名仍是硬输入，缺了由 ⓪ 判未核并 exit 2。
        legacy_tarot = (not explicit_tarot) and ('盘面' in _genre_head)
        if explicit_tarot:
            print('文体: 塔罗（稿头明确标记）')
            is_tarot = True
        else:
            # 2026-12-24 单门路由：六壬／奇门／星盘稿头或正文有本门标记时，
            # 不再掉进塔罗旧兼容，也不因「门类不明」直接退 2。
            dg = run('door-gates.py', path)
            if dg.get('checker_error'):
                states.append(show('①', '门类标记', '不合格 1 项', dg.get('issues') or []))
                print('结论: 不许发（门类检查器故障）')
                return 2
            if dg.get('door'):
                single_door = dg['door']
                print('文体: %s（door-gates 识别）' % dg.get('label', dg['door']))
                # 单门闸自己有 verdict 三态；比 check-reading 的 tri() 窄一层：
                # not-applicable == GATE=NA（未核，不出稿），不等于通过。
                if dg.get('verdict') == 'pass':
                    states.append(show('①', '单门两闸（盘面事实对账／越界）', '过', []))
                elif dg.get('verdict') == 'not-applicable':
                    # GATE=NA 是「未核」，必须让 check-reading 的结论层看到没得比，
                    # 否则会被当成「有适用检查跑过且通过」。打印仍显式写 GATE=NA。
                    print('  单门两闸 GATE=NA（未核，不等于通过）')
                    for i in dg.get('issues') or []:
                        print('   - %s' % i)
                    states.append(('①单门两闸', '没得比'))
                else:
                    iss = dg.get('issues') or []
                    states.append(show('①', '单门两闸（盘面事实对账／不越界）',
                                       '不合格 %d 项' % len(iss), iss))
                print('② 塔罗三道（内容四闸／格式七项／盘面守恒）: 不适用，未跑')
            elif legacy_tarot:
                print('文体: 塔罗（旧稿兼容：六爻闸判为不适用）')
                is_tarot = True
            else:
                states.append(show('①', '门类标记', '不合格 1 项',
                                   ['未由六爻标记识别，且缺少明确塔罗文体标记；不能默认拿塔罗闸检查其它门']))
                print('结论: 未核（门类不明）；不出稿')
                return 2
        if is_tarot:
            ds, diss = verify_tarot_draw(path, draw, expected_spread)
            states.append(show('⓪', '抽牌原盘核对（--draw）', ds, diss))
            for no, name, script in (('①', '内容四闸', 'reading-gate.py'),
                                     ('②', '格式七项', 'reading-linter.py'),
                                     ('③', '盘面守恒', 'panel-count.py')):
                s, iss = tri(run(script, path))
                states.append(show(no, name, s, iss))

    else:
        states.append(show('①', '文体检查器故障', '不合格 1 项',
                           ly.get('issues') or ['六爻检查器未返回明确适用性']))

    # ④ 语域（首句）：两种文体都查。同事给的规格，判定单一，2026-11-27 接进来
    s, iss = tri(run('check-voice.py', path))
    states.append(show('④', '语域（首句无内部词）', s, iss))

    # ⑤ 归属对账（2026-12-10 加）：位置问「她」而牌归属 self，却写成了她的内容 → 拦。
    # 主人问「能不能彻底解决一下」，弄好几次的就是这一件：抽牌时 tarot-draw 会喊，
    # 喊了我照样往下写。所以把它接进闸门，不再靠我记得跑。
    # exit=2（认不出阵）按「没得比」处理——未核对不许显示成通过。
    if ly.get('applicable') is True:
        print('⑤ 塔罗归属对账: 不适用六爻；取用须另行核查')
    elif single_door:
        print('⑤ 塔罗归属对账: 不适用%s；未跑' % {'liuren': '六壬', 'qimen': '奇门',
                                              'astro': '星盘', 'ziwei': '紫微', 'bazi': '八字'}.get(single_door, single_door))
    else:
        ow = run('ownership-gate.py', path)
        s, iss = tri(ow)
        # Legacy ownership checker uses exit=2/ok=False with no issues for
        # unknown spreads: this is unverified, never a passing ownership check.
        if ow.get('ok') is False and not ow.get('issues') and ow.get('info', {}).get('applicable') is not False:
            s = '不合格 1 项'
            iss = ['归属检查器失败：未提供检查结果']
        states.append(show('⑤', '归属对账（问她的位不许写成她）', s, iss))



    # ⑥ 心词闸（2026-12-11 加）：稿里断言「她在想什么」必须落在该门心词闭表内。
    # 塔罗没有独立心词表（2026-12-15 改）：不许拿六爻表冒充「过」。
    if is_tarot:
        print('⑥ 心词闸（断言她内在须在闭表内·塔罗）: 不适用（塔罗无独立心词闭表，未覆盖）')
        print('  注：塔罗没有独立心词表；没有跑六爻表，也不把 N/A 记为已核。')
    elif single_door and single_door != 'liuren':
        print('⑥ 心词闸（断言她内在须在闭表内·%s）: 不适用（本门无独立心词闭表，未覆盖）'
              % {'qimen': '奇门', 'astro': '星盘', 'ziwei': '紫微', 'bazi': '八字'}.get(single_door, single_door))
    else:
        try:
            with io.open(path, encoding='utf-8') as fh:
                _head = fh.read(3000)
        except OSError:
            _head = ''
        door = '六壬' if (single_door == 'liuren' or '六壬' in _head) else '六爻'
        ENV['MINDGATE_DOOR'] = door
        s, iss = tri(run('mindgate.py', path))
        states.append(show('⑥', '心词闸（断言她内在须在闭表内·%s）' % door, s, iss))

    fails = [s for n, s in states if s.startswith('不合格') or s == '命中']
    applicable = [s for n, s in states if s != '没得比']
    unverified = [n for n, s in states if s == '没得比']
    if fails:
        print('结论: 不许发')
        return 1
    if not applicable:
        print('结论: 未覆盖（没有任何适用的检查器跑过，不等于通过）')
        return 2
    if unverified:
        # N/A is not a violation, but an incomplete proof cannot release body text.
        print('结论: 未核（%s）；不出稿，不能按通过处理' % '、'.join(unverified))
        return 2
    print('结论: 可以发')
    return 0


if __name__ == '__main__':
    sys.exit(main())

