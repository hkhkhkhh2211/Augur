#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Local adaptation of Tob tools/reading-ship.py (2026-12-10).
Run both existing checkers; release text only after both succeed.
This is a local CLI gate, not a Host send permission or accuracy certificate.
"""
import argparse
import hashlib
import json
import os
import re
from _boundary import BOUNDARY_TEXT
from pathlib import Path
import subprocess
import sys
from datetime import datetime, timezone

HERE = Path(__file__).resolve().parent
LOG = HERE.parents[1] / '.botharness' / 'divination-delivery' / 'reading-ship-log.jsonl'
STRIP_PREFIX = ('【文体】', '【骨架】', '【场景】', '他问的是：', '他问的是:',
                '我答的是：', '我答的是:', '对齐说明：', '对齐说明:', '阵：', '阵:')


def run_gate(script, path, extra=None):
    cmd = [sys.executable, '-B', str(HERE / script), str(path)]
    if extra:
        cmd.extend(extra)
    try:
        p = subprocess.run(cmd,
                           capture_output=True, text=True, encoding='utf-8',
                           errors='replace', timeout=45,
                           env=dict(os.environ, PYTHONIOENCODING='utf-8', PYTHONUTF8='1',
                                    PYTHONDONTWRITEBYTECODE='1'))
        return p.returncode, (p.stdout or '') + (p.stderr or '')
    except (OSError, subprocess.TimeoutExpired) as exc:
        return 3, str(exc)


def body_of(text):
    """Render only the public portion. Legacy drafts can have inline audit rows."""
    lines = []
    for line in text.splitlines():
        label = line.lstrip('\ufeff \t　#>*_-').strip()
        if label.startswith(BOUNDARY_TEXT):
            break
        if label.startswith(STRIP_PREFIX + ('【成败依据】', '【追踪记录】', '【内部记录】')):
            continue
        if re.match(r'^(?:赌|内部记录|追踪记录)\s*[：:]', label):
            continue
        if re.search(r'记录行\s*[，,、]\s*不属于解读', label):
            continue
        lines.append(line)
    return '\n'.join(lines).strip()


_REVIEW_LABEL = re.compile(
    r'^(?:\d+[.、)]\s*)?(?:【(?:能核的事|失效条件|成败依据|内部记录|追踪记录)】'
    r'|(?:能核的事|失效条件|成败依据|内部记录|追踪记录)(?=\s*(?:[：:|]|$)))')


def review_heading(text):
    """Check before body_of strips a label and leaves its follow-up lines exposed."""
    for number, line in enumerate(text.splitlines(), 1):
        label = line.lstrip('\ufeff \t　#>*_-').strip()
        if label.startswith(BOUNDARY_TEXT):
            break
        label = re.sub(r'[*_`]', '', label).strip(' \t　#>|+-')
        if _REVIEW_LABEL.match(label):
            return number
    return None


def check_numbers(text, numbers, event):
    """Validate the private record separately from the exact public text."""
    import tempfile
    from meihua_numbers import verify_reading
    markers = list(re.finditer(r'(?m)^[ \t　]*' + re.escape(BOUNDARY_TEXT) + r'[^\n]*$', text))
    if len(markers) != 1 or text.count(BOUNDARY_TEXT) != 1:
        raise ValueError('需要唯一正文边界行')
    # Match body_of's newline normalization while preserving raw bytes for audit.
    body = '\n'.join(text[:markers[0].start()].splitlines()).strip()
    record = text[markers[0].end():].strip()
    if not body or body != body_of(text) or body.startswith(('|', '#', '```')):
        raise ValueError('正文为空或首段含内部格式')
    verify_reading(record, body, numbers, event)
    results = []
    with tempfile.TemporaryDirectory(prefix='reading-') as tmp:
        public, private = Path(tmp)/'body.md', Path(tmp)/'facts.md'
        public.write_text(body, encoding='utf-8')
        private.write_text(record, encoding='utf-8')
        for script, arg, extra, marker in (
                ('meihua-gate.py', '--fields', [str(private)], 'PASS 稿头三行齐全'),
                ('meihua-gate.py', '--check', [str(private)], 'PASS 六条判据均未触发'),
                ('check-voice.py', public, None, '通过：首句没有内部词'),
                ('term-plain-pair.py', public, None, 'RESULT=PASS')):
            code, diagnostic = run_gate(script, arg, extra)
            if code == 0 and marker not in diagnostic:
                code = 3
            label = '首句' if script == 'check-voice.py' else script
            print(f'=== {label} exit={code} ===')
            if code:
                print('检查未通过：' + diagnostic[:160])
            results.append({'checker': script, 'exit': code})
    return results


def tarot_public_body(text):
    """Only an explicit, separate public section can be emitted for a Tarot draft."""
    lines = text.splitlines()
    cuts = [i for i, line in enumerate(lines) if line.strip() in (BOUNDARY_TEXT, BOUNDARY_TEXT + '。')]
    if len(cuts) != 1 or text.count(BOUNDARY_TEXT) != 1:
        raise ValueError('需要唯一独立行「以上是解读正文。」')
    body = '\n'.join(lines[:cuts[0]]).strip()
    notes = '\n'.join(lines[cuts[0] + 1:]).strip()
    if not body or body != body_of(text) or not notes:
        raise ValueError('缺正文、缺复核记录或正文含内部字段')
    if any(tag in body for tag in ('【盘面】', '【整盘】', '【内部记录】', '【追踪记录】', '【牌面对应】')):
        raise ValueError('牌单或内部字段出现在分界前')
    if '【盘面】' not in notes or not re.search(r'(?m)^\s*【文体】[：:]?(?:纯)?塔罗', notes):
        raise ValueError('分界后缺少塔罗记录或盘面')
    return body


# Compare explicit topics, independent of the spread. Mixed or unrecognised
# wording needs editorial review. A recommendation can mention either topic.
TAROT_TOPICS = {
    '收到回复': re.compile(r'回复|回信|回(?:了|过)?(?:我|你|她|他)?(?:的)?消息|回[我你]一句|答复|收到回应'),
    '关系走近': re.compile(r'走近|更亲近|拉近(?:距离|关系)|靠近彼此|彼此靠近|关系.{0,6}(?:更近|进展|升温|发展|深入|改善)'),
    '主动联系': re.compile(r'主动(?:来)?(?:联系|发消息|找[我你]|开口)|(?:谁|[她他]|对方).{0,5}先(?:开口|发消息|联系|来找|找[我你])|谁.{0,4}开的头'),
    '推进事项': re.compile(r'(?:推进|推动|开展|启动|着手|搁置|暂缓|跟进)(?:这|那|该|手头的)?(?:一?件事|个?项目|项?计划|项?工作|个?方案)|(?:项目|计划|方案|这件事).{0,10}(?:推进|开展|启动|暂缓|搁置)'),
}


def check_tarot_advice(public, spread):
    """仅拦明确以建议位证明他人行动的断语。位号取自预选阵的登记。"""
    with (HERE.parent / 'cells' / '塔罗' / '牌阵登记.json').open(encoding='utf-8') as src:
        entry = json.load(src).get(spread) or {}
    rules = entry.get('reading_rules') or {}
    actions = entry.get('action_positions', rules.get('action_positions', []))
    labels = ['建议位', '行动位']
    for pos in actions:
        if type(pos) is not int or pos < 1:
            raise ValueError('建议位登记无效')
        for number in ([str(pos), '一二三四五六七八九十'[pos-1]] if pos <= 10 else [str(pos)]):
            labels.extend('第' + number + unit for unit in ('位', '格', '张'))
    pattern = re.compile(r'(?:' + '|'.join(labels) + r')\s*(?:这张牌|的牌)?\s*'
                         r'(?:说明|证明|表示|意味着|预示|代表|显示|意味着的就是)\s*[，,:：]?\s*'
                         r'(?:她|他|对方|TA)\s*(?:(?:一定|肯定|很快|就|还|将|也|不会|会|主动|先|再|来|去)\s*)*'
                         r'(?:联系|回复|回信|回消息|发消息|找你|找我|开口|回来|复合|道歉|邀约|约你|约我)', re.I)
    denied = re.compile(r'(?:不能说|不能认为|不能据此说|不能由|不能拿|不代表|并非|不是说|无法认定|不能保证)\s*[「“]?\s*$')
    for match in pattern.finditer(public):
        if '会不会' in match[0] or denied.search(public[:match.start()]):
            continue
        raise ValueError('建议位不能证明对方行动')
    # 只核对明确把停止联系说成换来回应的充分条件。区分引述、否定和观察。
    promise = re.compile(
        r'(?:只要\s*)?你\s*(?:断联|(?:不|别|不要|停止)(?:再)?(?:主动)?(?:找|联系)(?:他|她|对方|TA)?'
        r'|(?:不|别|不要)(?:再)?(?:给|向)(?:他|她|对方|TA)发消息)'
        r'\s*[，,]\s*(?:她|他|对方|TA)\s*(?:就|一定|肯定|必然|绝对)会(?:主动)?(?:来)?'
        r'(?:联系|找你|回复|回消息|发消息|开口|回来|复合)', re.I)
    for match in promise.finditer(public):
        if not denied.search(public[:match.start()]):
            raise ValueError('不能把停止联系当成对方主动的保证')


def check_two_sides(notes, public, spread):
    """核对双人关系稿中显式记录的层次。不能代替人工核对材料来源与事件。"""
    if spread not in ('tarot_reconcile_five_pure', 'tarot_compatibility_six_pure'):
        return None
    unknown = {'本人': '未知', '对方': '未知'}
    by_event = {}
    for line in notes.splitlines():
        if not re.match(r'\s*(?:本人|对方)依据[【：:]', line):
            continue
        row = re.fullmatch(r'\s*(本人|对方)依据(?:【([^【】]+)】)?[：:]\s*(.*)', line)
        if not row:
            raise ValueError('事项依据格式错误')
        owner, event, value = row.groups()
        event = event.strip() if event is not None else None
        if event == '':
            raise ValueError('事项名不能为空')
        group = by_event.setdefault(event, {})
        if owner in group:
            raise ValueError(owner + '同一事项依据重复')
        if value.strip() == '未知':
            group[owner] = '未知'
            continue
        label, sep, evidence = value.replace('|', '｜', 1).partition('｜')
        if label.strip() not in ('行动', '表态') or not sep or evidence.strip() in ('', '未知', '无', '未提供'):
            raise ValueError(owner + '缺行动或表态的记录')
        group[owner] = label.strip()
    if re.search(r'(?:本人|对方)依据[【：:]', public):
        raise ValueError('双方依据只能写在内部记录')
    claim = re.compile(r'(双方|两人|你们俩?|对方|她|他|TA|你)(?:都|也)?(?:已经|已)?(?:改变了|做到了|兑现了|有了?行动|付诸行动)', re.I)
    for part in re.split(r'[。！？!?；;\r\n]|但是|然而|可是|却|但', public):
        event = None
        for clause in re.split(r'[，,]', part):
            clause = clause.strip()
            scope = re.fullmatch(r'(?:关于)?(.+?)这件事(?:上)?|在(.+?)上', clause)
            if scope:
                event = (scope[1] or scope[2]).strip()
                continue
            for match in claim.finditer(clause):
                prefix = clause[:match.start()].strip()
                if re.search(r'(?:不能说|不代表|无法确认|并非|还看不出|如果|假如|只有|若)$', prefix):
                    continue
                suffix = clause[match.end():].strip()
                if suffix in ('吗','么','没有','吗？'):
                    continue
                # 明示事项只查同名条目。旧格式只能支持无事项的单项表述。
                named = [x for x in (event, prefix, suffix) if x]
                if len(set(named)) > 1:
                    raise ValueError('事项不唯一，须分别核对')
                key = named[0] if named else None
                if key is None and any(by_event):
                    raise ValueError('须明确本句对应的事项')
                if key is not None and key not in by_event:
                    raise ValueError('该事项未找到对应行动依据')
                group = by_event.get(key, {})
                who = match[1]
                if who in ('双方', '两人', '你们', '你们俩'):
                    if any(group.get(owner) != '行动' for owner in unknown):
                        raise ValueError('双方行动依据不足')
                else:
                    owner = '本人' if who == '你' else '对方'
                    if group.get(owner) != '行动':
                        raise ValueError(owner + '行动依据不足')
        if spread == 'tarot_reconcile_five_pure':
            for prediction in re.finditer(r'(?:她|他|对方|TA)(?:肯定|一定|必然|很快)?(?:会|不会)(?:主动)?(?:回来|回头|复合)', part, re.I):
                if not re.search(r'(?:不能说|无法判断|看不出|不代表|不能保证|如果|若)\s*$', part[:prediction.start()]):
                    raise ValueError('复合阵不能预言对方回头')
    # 保留旧单项调用的两个字段。多事项不汇成全篇的“已行动”。
    if not any(by_event):
        return {**unknown, **by_event.get(None, {})}
    return {'分项': [{**unknown, **group} for group in by_event.values()]}


def check_tarot_topic(text, public):
    notes = text.partition(BOUNDARY_TEXT)[2]
    questions = re.findall(r'(?m)^[ \t　]*他问的是[：:]([^\r\n]*)', notes)
    if len(questions) != 1 or not questions[0].strip():
        raise ValueError('复核记录须保留唯一原问')
    def topics(s):
        # Check every sentence, without joining unrelated words across sentences.
        return {name for part in re.split(r'[。！？!?\r\n]+', s)
                for name, pattern in TAROT_TOPICS.items() if pattern.search(part)}
    asked, answered = topics(questions[0]), topics(public)
    if len(asked) == 1 and answered and asked.isdisjoint(answered):
        raise ValueError('正文与原问不符，请核对是否换题')
    return '同一主题' if len(asked) == 1 and asked == answered else '须人工核对'


def check_public_text(body):
    import tempfile
    results = []
    with tempfile.TemporaryDirectory(prefix='tarot-body-') as folder:
        file = Path(folder) / 'public.md'
        file.write_text(body, encoding='utf-8')
        for script, label, evidence in [('check-voice.py', '首句', '通过：首句没有内部词'),
                                        ('term-plain-pair.py', '术语', 'RESULT=PASS')]:
            code, diagnostic = run_gate(script, file)
            if code == 0 and evidence not in diagnostic:
                code = 3
            print(f'=== 公开正文{label} exit={code} ===')
            results.append({'checker': 'public/' + script, 'exit': code})
    return results


def review_hints(public):
    """2026-12-30 提示级审稿（主人令：把审稿接进发稿入口；只出分排序，不硬拦）。
    规则来自 交付规范「AI 味审稿：24 项怎么用」+ 假平实两判据 + 深度层。
    返回 (hints, p0) ；hints=提示列表，p0=硬伤列表（只有 p0 非空才可能挡）。
    """
    hints = []
    p0 = []
    if not public:
        return hints, p0
    paragraphs = [s.strip() for s in re.split(r"\n\s*\n", public) if s.strip()]
    for n, para in enumerate(paragraphs, 1):
        sentences = [v for v in re.split(r"[。！？]", para) if v.strip()]
        if len(sentences) >= 6:
            hints.append((2, "P2", n, "段内转折需复读（六句以上）", len(sentences)))
        for v in sentences:
            if len(v) > 45:
                hints.append((2, "P2", n, "句长（含句内标点）", len(v)))
        # 假平实：承诺词后同句要有实例（动作/时间/数/可指认名词）
        for m in re.finditer(r"(落到具体|具体来说|说白了|换句话说|说穿了|说到底|实际上|事实上|本质上是|一句话|简单说|归根到底|也就是)[，,：:]", para):
            tail = para[m.end():]
            tail = re.split(r"[。！？；]", tail)[0]
            if not re.search(r"[0-9０-９]|今天|明天|昨天|周[一二三四五六日]|月|年|点|次|个|张|第|把", tail):
                hints.append((2, "P2", n, "承诺词后同句无实例（假平实判据一）", m.group(1)))
        # 冻结 AI 味词：出现即提示（不拦）
        for w in ("希望这个回答对你有帮助", "有什么可以帮您", "随时找我", "作为 AI", "这是个好问题", "总结一下", "总而言之", "以上就是"):
            if w in para:
                hints.append((2, "P2", n, "AI 味词", w))
        # 对照结构后半空（假平实判据二）粗检
        if re.search(r"不是.{2,20}是|与其.{2,20}不如", para):
            tail = re.split(r"是|不如", para)[-1]
            if not re.search(r"[0-9０-９]|今天|明天|昨天|周[一二三四五六日]|点|次|个|张|第|把", tail):
                hints.append((2, "P2", n, "对照结构后半比前半空（假平实判据二）", ""))
    return hints, p0


def ship(path, check_only=False, log_path=None, draw=None, numbers=None, event=None,
         expected_spread=None):
    path = Path(path)
    actual_log = Path(log_path).expanduser().resolve() if log_path else LOG
    print('LOG_PATH=%s' % actual_log)
    try:
        raw = path.read_bytes()
        text = raw.decode('utf-8')
    except (OSError, UnicodeError) as exc:
        print('RESULT=ERROR ' + str(exc))
        return 2
    if not text.strip() or not body_of(text):
        print('RESULT=FAIL empty body')
        return 1
    digest = hashlib.sha256(raw).hexdigest()
    checks = []
    numeric = numbers is not None or event is not None
    public = body_of(text)
    tarot = draw is not None or expected_spread is not None or bool(
        re.search(r'【文体】[：:]?(?:纯)?塔罗', text))
    if tarot and not numeric:
        try:
            public = tarot_public_body(text)
        except ValueError as exc:
            print('RESULT=FAIL 塔罗正文边界：' + str(exc))
            return 1
        try:
            check_tarot_advice(public, expected_spread)
            states = check_two_sides(text.partition(BOUNDARY_TEXT)[2], public, expected_spread)
            if states is not None:
                for i, group in enumerate(states.get('分项', [states]), 1):
                    print('双方记录第%d项：本人%s，对方%s。须人工核实事件。' % (i, group['本人'], group['对方']))
            topic_status = check_tarot_topic(text, public)
            print('原问与公开正文主题：' + topic_status)
            checks.append({'checker': 'tarot-topic', 'review': topic_status, 'exit': 0})
        except ValueError as exc:
            print('RESULT=FAIL 塔罗题目核对：' + str(exc))
            checks.append({'checker': 'tarot-topic', 'exit': 1})
        try:
            checks.extend(check_public_text(public))
        except OSError as exc:
            print('RESULT=ERROR 塔罗正文检查：' + str(exc))
            return 3
    if numeric:
        if draw is not None or expected_spread is not None or numbers is None or not event:
            print('RESULT=ERROR 数字梅花须同时提供 --numbers 和 --event，不与塔罗参数混用')
            return 2
        try:
            checks = check_numbers(text, numbers, event)
        except (OSError, ValueError, ImportError) as exc:
            print('RESULT=FAIL 梅花复算：' + str(exc))
            return 1
    line_no = review_heading(text)
    _hints, _p0 = review_hints(public)
    if _hints:
        print('=== 审稿提示（%d 条，不拦；先按 P0→P3 再按原分排） ===' % len(_hints))
        for _h in _hints:
            print('  - P%d 段%d %s：%s' % (_h[0], _h[2], _h[3], _h[4]))
        checks.append({'checker': 'review-hints', 'exit': 0, 'hints': len(_hints)})
    if _p0:
        for _h in _p0:
            print('  - P0 硬伤 段%d %s' % (_h[2], _h[3]))
    checks.append({'checker': 'public/review-heading', 'exit': int(line_no is not None)})
    if line_no is not None:
        print('公开正文出现复核栏目（第%d行），请移至正文分界后。' % line_no)
    # PATCH-2026-12-24-04（K3）：语料-转写闸 corpus-quote，只对对外正文里带「」引文且含出处标记
    # （书名号《》或「经」「典」「原文」等）的稿启用；无引文 → NOT-APPLICABLE（exit2 不算 FAIL）。
    k3_public = public if not numeric else body_of(text)
    if k3_public:
        _quotes = re.findall(r'「([^」]{2,60})」', k3_public)
        _has_src = bool(re.search(r'《[^》]+》|出处|原文|经文|典籍|古籍', k3_public))
        if _quotes and _has_src:
            import tempfile
            with tempfile.TemporaryDirectory(prefix='k3-') as _td:
                _qf = Path(_td) / 'public.md'
                _qf.write_text(k3_public, encoding='utf-8')
                code, diagnostic = run_gate('corpus-quote.py', _qf, ['--file', str(_qf)])
            if code == 2:
                checks.append({'checker': 'corpus-quote.py', 'exit': 0, 'applicable': False})
                print('=== corpus-quote.py exit=NA ===（exit2：无引文或库空，NOT-APPLICABLE）')
            else:
                checks.append({'checker': 'corpus-quote.py', 'exit': code})
                print('=== corpus-quote.py exit=%s ===' % code)
            print(diagnostic.rstrip())
        else:
            checks.append({'checker': 'corpus-quote.py', 'exit': 0, 'applicable': False})
            print('=== corpus-quote.py exit=NA ===（无「」引文或出处标记，NOT-APPLICABLE）')
    else:
        checks.append({'checker': 'corpus-quote.py', 'exit': 0, 'applicable': False})
        print('=== corpus-quote.py exit=NA ===（无正文）')
    # PATCH-2026-12-24-05（m3）：挑坏牌判据 M3-A/M3-B，只对 tarot 分支、只传对外正文 public。
    # exit0=PASS/SKIP（非塔罗稿不阻断）；exit1=FAIL 记入 checks 由 ok=all(exit==0) 拦下。
    if tarot:
        import tempfile
        with tempfile.TemporaryDirectory(prefix='m3-') as _td:
            _mf = Path(_td) / 'public.md'
            _mf.write_text(public, encoding='utf-8')
            _m3code, _m3diag = run_gate('m3-check.py', _mf)
        checks.append({'checker': 'm3-check.py', 'exit': _m3code})
        print('=== m3-check.py exit=%s ===' % _m3code)
        print(_m3diag.rstrip())
    # 2026-12-27 主人令：删掉只会逼着把解读写成骨架的两道闸（读对方五栏、叙述），只留事实对账。
    for script in (() if numeric else ('check-reading.py',)):
        extra = []
        if script == 'check-reading.py':
            if draw:
                extra.extend(['--draw', str(draw)])
            if expected_spread:
                extra.extend(['--expected-spread', expected_spread])
        code, diagnostic = run_gate(script, path, extra)
        checks.append({'checker': script, 'exit': code})
        print('=== %s exit=%s ===' % (script, code))
        print(diagnostic.rstrip())
        if code == 0 and not diagnostic.strip():
            checks[-1]['exit'] = 3
            print('ERROR: checker returned no evidence')
    ok = all(row['exit'] == 0 for row in checks)
    try:
        if path.read_bytes() != raw:
            ok = False
            print('ERROR: draft changed during checks')
        rec = {'at': datetime.now(timezone.utc).isoformat(), 'file': path.name,
               'sha256': digest, 'checks': checks, 'approved': ok,
               'emitted': ok and not check_only,
               'deliveryStatus': 'not-sent-by-this-cli',
               'log': str(actual_log)}
        actual_log.parent.mkdir(parents=True, exist_ok=True)
        with actual_log.open('a', encoding='utf-8') as fh:
            fh.write(json.dumps(rec, ensure_ascii=False) + '\n')
    except OSError as exc:
        print('RESULT=ERROR audit write/read failed: ' + str(exc))
        return 3
    if not ok:
        print('RESULT=FAIL; body withheld')
        return 1
    _na = sum(1 for row in checks if row.get('applicable') is False)
    print('RESULT=PASS; automated checks only, interpretation requires review'
          + ('; NA=%d' % _na if _na else ''))
    if not check_only:
        print('=== 可发送正文 ===')
        print(public)
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('draft')
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--log', default=None,
                    help='显式发稿日志路径（默认仍为生产日志；测试请传沙箱路径）')
    ap.add_argument('--draw', default=None,
                    help='塔罗抽牌记录 JSON；转发给 check-reading.py --draw')
    ap.add_argument('--expected-spread', help='塔罗起牌前独立选定的登记阵名，和 --draw 原始记录一起提供')
    ap.add_argument('--numbers', help='梅花两组原数，用斜杠隔开，不自动拆分')
    ap.add_argument('--event', help='原问的单一事件，必须与记录、判断一致')
    a = ap.parse_args()
    return ship(a.draft, a.check, log_path=a.log, draw=a.draw, numbers=a.numbers,
                event=a.event, expected_spread=a.expected_spread)


if __name__ == '__main__':
    sys.exit(main())

