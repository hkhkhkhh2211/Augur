"""Regression for migrated delivery integration, not divination accuracy."""
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


check = load('reading_check', HERE / 'check-reading.py')
ship = load('reading_ship', HERE / 'reading-ship.py')
mind = load('reading_mind', HERE / 'mindgate.py')


class DeliveryTests(unittest.TestCase):
    def test_real_positive_negative(self):
        # Fixtures differ only in the last sentence; each otherwise exercises
        # both real checkers. A boundary sentence passes; mind-reading fails S6.
        for label, expected in [('positive', 0), ('negative', 1)]:
            with self.subTest(label=label):
                fixture = ROOT / '.botharness/divination-gate-test' / ('complete-liuyao-' + label + '.md')
                with tempfile.TemporaryDirectory() as td:
                    out = io.StringIO()
                    with patch.object(ship, 'LOG', Path(td) / 'audit.jsonl'), contextlib.redirect_stdout(out):
                        code = ship.ship(fixture)
                    self.assertEqual(code, expected)
                    rec = json.loads((Path(td) / 'audit.jsonl').read_text(encoding='utf-8'))
                    self.assertEqual(rec['approved'], expected == 0)
                    self.assertEqual(rec['emitted'], expected == 0)
                    self.assertEqual('=== 可发送正文 ===' in out.getvalue(), expected == 0)
                    if expected:
                        self.assertIn('S6', out.getvalue())

    def test_malformed_checker_output_blocks(self):
        fake = subprocess.CompletedProcess([], 0, 'not json', '')
        with patch.object(check.subprocess, 'run', return_value=fake):
            result = check.run('liuyao-gate.py', 'unused')
        self.assertTrue(result['applicable'])
        self.assertFalse(result['ok'])

    def test_checker_error_cannot_claim_pass(self):
        fake = subprocess.CompletedProcess([], 1, '{"ok":true}', '')
        with patch.object(check.subprocess, 'run', return_value=fake):
            result = check.run('liuyao-gate.py', 'unused')
        self.assertFalse(result['ok'])
        self.assertIn('退出码', result['issues'][0])

    def test_non_tarot_other_method_is_not_misclassified(self):
        fixture = ROOT / '.botharness/divination-gate-test/complete-liuyao-positive.md'
        with patch.object(check.sys, 'argv', ['check-reading.py', str(fixture)]), patch.object(check, 'run', return_value={'ok': False, 'applicable': False, 'issues': [], 'info': {}}), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(check.main(), 2)

    def test_uncovered_style_is_never_approved(self):
        fixture = ROOT / '.botharness/divination-gate-test/tarot-uncovered.md'
        with patch.object(check.sys, 'argv', ['check-reading.py', str(fixture)]), patch.object(check, 'run', return_value={'ok': False, 'applicable': False, 'issues': ['N/A'], 'info': {}}), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(check.main(), 2)

    def test_one_unverified_gate_blocks_otherwise_passing_tarot(self):
        def result(script, path):
            if script == 'liuyao-gate.py':
                return {'ok': False, 'applicable': False, 'issues': [], 'info': {}}
            if script == 'ownership-gate.py':
                return {'ok': False, 'issues': [], 'info': {'applicable': False}}
            return {'ok': True, 'issues': [], 'info': {}}
        fixture = ROOT / '.botharness/divination-gate-test/tarot-uncovered.md'
        with patch.object(check.sys, 'argv', ['check-reading.py', str(fixture)]), patch.object(check, 'run', side_effect=result), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(check.main(), 2)

    def test_second_gate_failure_is_not_logged_as_emitted(self):
        fixture = ROOT / '.botharness/divination-gate-test/complete-liuyao-positive.md'
        with tempfile.TemporaryDirectory() as td:
            with patch.object(ship, 'LOG', Path(td) / 'log.jsonl'), patch.object(
                    ship, 'run_gate', side_effect=[(0, 'gate pass'), (1, 'plain fail')]), contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(ship.ship(fixture), 1)
            rec = json.loads((Path(td) / 'log.jsonl').read_text(encoding='utf-8'))
            self.assertFalse(rec['emitted'])
            self.assertFalse(rec['approved'])

    def test_check_only_is_never_delivery(self):
        fixture = ROOT / '.botharness/divination-gate-test/complete-liuyao-positive.md'
        with tempfile.TemporaryDirectory() as td:
            with patch.object(ship, 'LOG', Path(td) / 'log.jsonl'), patch.object(
                    ship, 'run_gate', return_value=(0, 'gate pass')), contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(ship.ship(fixture, check_only=True), 0)
            rec = json.loads((Path(td) / 'log.jsonl').read_text(encoding='utf-8'))
            self.assertTrue(rec['approved'])
            self.assertFalse(rec['emitted'])

    def test_denial_does_not_hide_later_claim(self):
        issues, _ = mind.check('不能据此知道她的真实想法，但她心里一直放不下你。', '六爻')
        self.assertTrue(any('S6' in issue for issue in issues))

    def test_real_public_body_excludes_notes(self):
        fixtures = [
            (ROOT / '.botharness/divination-gate-test/complete-liuyao-positive.md', None, '给彼此一点空间'),
            (ROOT / 'divination/cells/塔罗/_tests/pos-compliant-7cards.md',
             ROOT / 'divination/cells/塔罗/_tests/pos-compliant-7cards.draw.json', '现在该干什么'),
        ]
        for fixture, draw, retained in fixtures:
            with self.subTest(fixture=fixture.name), tempfile.TemporaryDirectory() as td:
                out = io.StringIO()
                if draw:
                    record = fixture.read_text(encoding='utf-8')
                    fixture = Path(td)/'combined.md'
                    fixture.write_text('现在该干什么，先看这次是谁开的头。\n以上是解读正文。\n' + record, encoding='utf-8')
                with contextlib.redirect_stdout(out):
                    code = ship.ship(fixture, log_path=Path(td)/'check.jsonl', draw=draw,
                                     expected_spread='tarot_relation_seven' if draw else None)
                self.assertEqual(code, 0, out.getvalue())
                body = out.getvalue().partition('=== 可发送正文 ===')[2]
                self.assertIn(retained, body)
                self.assertNotIn('【成败依据】', body)
                self.assertNotIn('记录行，不属于解读', body)
                self.assertNotIn('赌：', body)

    tarot_examples = (
        ('pos-compliant-7cards', 'tarot_relation_seven',
         '有话可聊，还看不清谁会先开口。\n\n问一句才答一句，只能说明对方接了话。'),
        ('pos-celtic-cross-10cards', 'tarot_celtic_cross',
         '可以先小步推进这件事。\n\n先核实最容易出错的条件，再决定要不要加大投入。'),
    )

    def test_tarot_swapped_public_answers(self):
        for idx, (stem, spread, correct) in enumerate(self.tarot_examples):
            fixture = ROOT / 'divination/cells/塔罗/_tests' / (stem + '.md')
            record = fixture.read_text(encoding='utf-8')
            for body, valid in [(correct, True), (self.tarot_examples[1-idx][2], False)]:
                with self.subTest(spread=spread, valid=valid), tempfile.TemporaryDirectory() as td:
                    draft = Path(td)/'pair.md'
                    draft.write_text(body + '\n以上是解读正文。\n' + record, encoding='utf-8')
                    proc = subprocess.run([sys.executable, '-B', '-X', 'utf8', str(HERE/'reading-ship.py'),
                                           str(draft), '--expected-spread', spread, '--draw',
                                           str(fixture.with_suffix('.draw.json')), '--log', str(Path(td)/'log.jsonl')],
                                          cwd=HERE.parent, capture_output=True, text=True, encoding='utf-8', timeout=45)
                    self.assertEqual(proc.returncode, 0 if valid else 1, proc.stdout[:180])
                    _, emitted, output = proc.stdout.partition('=== 可发送正文 ===')
                    if valid:
                        self.assertEqual(output.strip(), correct)
                    else:
                        self.assertIn('正文与原问不符', proc.stdout)
                        self.assertFalse(emitted)

    def test_tarot_contact_intents(self):
        # One spread can support several different questions. Keep the cards fixed.
        fixture = ROOT / 'divination/cells/塔罗/_tests/pos-compliant-7cards.md'
        record = fixture.read_text(encoding='utf-8')
        original_question = '她最近还会不会主动联系我。'
        self.assertEqual(record.count(original_question), 1)
        pairs = [('她最近还会不会主动联系我。', '她会不会先开口，目前还看不清。'),
                 ('能不能收到她的回复。', '她有可能回消息。'),
                 ('我们能不能再走近一点。', '现在还看不出双方能否更亲近。')]
        for i, (question, _) in enumerate(pairs):
            for j, (_, answer) in enumerate(pairs):
                with self.subTest(question=i, answer=j), tempfile.TemporaryDirectory() as td:
                    draft = Path(td)/'draft.md'
                    draft.write_text(answer + '\n以上是解读正文。\n' + record.replace(original_question, question), encoding='utf-8')
                    buf = io.StringIO()
                    with contextlib.redirect_stdout(buf):
                        rc = ship.ship(draft, log_path=Path(td)/'audit.jsonl',
                                       draw=fixture.with_suffix('.draw.json'), expected_spread='tarot_relation_seven')
                    self.assertEqual(rc, 0 if i == j else 1, buf.getvalue()[:240])
                    self.assertEqual('=== 可发送正文 ===' in buf.getvalue(), i == j)
                    if i != j:
                        self.assertIn('正文与原问不符', buf.getvalue())
        source = '以上是解读正文。\n他问的是：她会主动来找我吗？'
        self.assertEqual(ship.check_tarot_topic(source, '她有可能回复，但还不能断定她会主动联系。'), '须人工核对')
        for split in ['。', '。\n\n', '！\r\n']:
            with self.subTest(split=split):
                contrast = '她有可能回消息' + split + '可她会不会主动联系，还看不出来。'
                self.assertEqual(ship.check_tarot_topic(source, contrast), '须人工核对')
        self.assertEqual(ship.check_tarot_topic(source, '她会不会先开口还不清楚。回复不能替代主动。'), '须人工核对')
        with self.assertRaisesRegex(ValueError, '正文与原问不符'):
            ship.check_tarot_topic(source, '她有可能回消息。也许她会回复你。')
        self.assertEqual(ship.check_tarot_topic(source, '要看谁先发消息。'), '同一主题')
        self.assertEqual(ship.check_tarot_topic(source, '暂时没有足够信息。'), '须人工核对')

    def test_tarot_public_boundary(self):
        for stem, spread, public in self.tarot_examples:
            fixture = ROOT / 'divination/cells/塔罗/_tests' / (stem + '.md')
            record = fixture.read_text(encoding='utf-8')
            marker = '\n以上是解读正文。\n'
            for label, content, expected in [
                    ('valid', public + marker + record, True),
                    ('crlf', (public + marker + record).replace('\n', '\r\n'), True),
                    ('legacy', record, False),
                    ('twice', public + marker + record + marker, False),
                    ('internal', public + '\n【盘面】\n1 你 圣杯二 逆位。' + marker + record, False),
                    ('late', record + marker + '备注', False),
                    ('metadata', '【内部记录】\n' + public + marker + record, False),
                    ('voice', '按台账看。' + marker + record, False)]:
                with self.subTest(stem=stem, case=label), tempfile.TemporaryDirectory() as td:
                    draft = Path(td)/'draft.md'
                    draft.write_bytes(content.encode('utf-8'))
                    out = io.StringIO()
                    with contextlib.redirect_stdout(out):
                        code = ship.ship(draft, log_path=Path(td)/'log.jsonl',
                                         draw=fixture.with_suffix('.draw.json'), expected_spread=spread)
                    self.assertEqual(code == 0, expected, out.getvalue()[:200])
                    _, marker_out, actual = out.getvalue().partition('=== 可发送正文 ===')
                    self.assertEqual(bool(marker_out), expected)
                    if expected:
                        self.assertEqual(actual.strip(), public)
                    elif label == 'voice':
                        self.assertIn('首句', out.getvalue())
                    else:
                        self.assertIn('正文边界', out.getvalue())

    def test_tarot_spread_contract_cli(self):
        fixture = ROOT / 'divination/cells/塔罗/_tests/pos-compliant-7cards.md'
        text = '有没有机会还要看实际联系。\n以上是解读正文。\n' + fixture.read_text(encoding='utf-8')
        original = fixture.with_suffix('.draw.json').read_text(encoding='utf-8')
        chosen = 'tarot_relation_seven'
        for case, spread, reason in [
                ('original', chosen, 'RESULT=PASS'),
                ('missing', None, '未提供 --expected-spread'),
                ('other', 'presence_partner_seven', '预选阵名不符'),
                ('role', chosen, '第5位登记位名不符'),
                ('number', chosen, '位号与行序不符'),
                ('draft', chosen, '稿件第5位位名不符'),
                ('prefix', chosen, '稿中阵名'),
                ('double', chosen, '阵名声明须唯一')]:
            with self.subTest(case=case), tempfile.TemporaryDirectory() as temp:
                folder = Path(temp)
                draft, draw = folder/'draft.md', folder/'original.json'
                record = json.loads(original)
                body = text
                if case == 'role':
                    record['positions'][4]['position_name'] = '走向'
                if case == 'number':
                    a, b = record['positions'][:2]
                    a['position'], b['position'] = 2, 1
                if case == 'draft':
                    body = body.replace('5 对方有哪些该做而没做的动作 ', '5 走向 ')
                if case == 'prefix':
                    body = body.replace('阵：纯塔罗关系七张。', '阵：纯塔罗关系七张改版。')
                if case == 'double':
                    body += '\n阵：正缘七张。\n'
                draft.write_text(body, encoding='utf-8')
                draw.write_text(json.dumps(record, ensure_ascii=False), encoding='utf-8')
                cmd = [sys.executable, '-B', '-X', 'utf8', str(HERE/'reading-ship.py'),
                       str(draft), '--draw', str(draw), '--log', str(folder/'test.jsonl')]
                if spread:
                    cmd += ['--expected-spread', spread]
                run = subprocess.run(cmd, cwd=HERE.parent, capture_output=True,
                                     text=True, encoding='utf-8', timeout=45)
                self.assertIn(reason, run.stdout, run.stderr[-160:])
                self.assertEqual(run.returncode == 0, case == 'original')
                self.assertEqual('=== 可发送正文 ===' in run.stdout, case == 'original')

    def test_tracking_tail_is_never_public(self):
        marker = '以上是解读正文。下面这条是追踪记录，不属于解读。'
        self.assertEqual(ship.body_of('答复。\n' + marker + '\n内部追踪'), '答复。')
        self.assertEqual(ship.body_of('【文体】六爻\n' + marker + '\n内部追踪'), '')
        self.assertEqual(ship.body_of('不值得赌：别冒险。\n赌：一条内部记录\n建议照常。'), '不值得赌：别冒险。\n建议照常。')

    def test_meihua_number_input(self):
        # Public handover example 99/88, no client data.
        def cast(*numbers):
            return subprocess.run([sys.executable, '-B', '-X', 'utf8', str(HERE/'meihua_numbers.py'), *numbers],
                                  text=True, capture_output=True, encoding='utf-8')
        ambiguous = cast('123')
        self.assertEqual(ambiguous.returncode, 2)
        self.assertIn('需要两组', ambiguous.stderr)
        self.assertNotIn('本卦', ambiguous.stdout)
        example = cast('99/88')
        self.assertEqual(example.returncode, 0, example.stderr)
        facts = json.loads(example.stdout)
        self.assertEqual((facts['本卦'], facts['动爻'], facts['体'], facts['用'], facts['生克']),
                         ('火地晋', 1, '离火', '坤土', '体生用'))
        self.assertEqual(json.loads(cast('16', '8').stdout)['动爻'], 6)
        for bad in [('1','2','3'), ('1.5','8'), ('-1','2'), ('一二','9')]:
            self.assertNotEqual(cast(*bad).returncode, 0)

    def test_meihua_delivery(self):
        body = ('这次还看不出双方在走近。倾向是可能先有试探，快则一周、慢则一个月。\n\n'
                '一次回信只能说明接了话。若你先追着问，对方会缩回去；按现状会拖着，'
                '若对方主动约见，此判断失效。')
        record = '''以上是解读正文。下面是内部记录。
规则版本：v4
发布时刻：2026-12-15T06:00:00+08:00
主断门：梅花易数
起卦法：数字 99/88
原问事件：关系走近
判断事件：关系走近
用所指：双方互动能否持续
本卦：火地晋
动爻：1
互卦：水山蹇
变卦：火雷噬嗑
体：离火
用：坤土
取象：离指表达，坤指承接。
生克：体生用
变后生克：用生体
依据：一开始需要自己多付出，后来才有得到回应的可能。
反证：若双方都主动安排下次见面并兑现，就应重新评估走近的可能。
应期：说不清，动静未记录，不给日期。'''
        for old, new, reason in [('', '', ''), ('动爻：1','动爻：6','动爻'),
                                ('判断事件：关系走近','判断事件：收到回复','事件不一致'),
                                ('体生用','用生体','生克'), ('99/88','123','需要两组'),
                                ('反证：若双方都主动安排下次见面并兑现，就应重新评估走近的可能。','','反证'),
                                ('一次回信只能说明接了话','只要回复就说明关系走近','回复推断走近'),
                                ('这次还看不出','按台账看不出','首句'),
                                ('水山蹇','乾为天','互卦'), ('99/88','88/99','原数不一致')]:
            with self.subTest(reason=reason), tempfile.TemporaryDirectory() as td:
                p = Path(td)/'draft.md'
                text = body+'\n'+record
                p.write_text(text.replace(old,new) if old else text,encoding='utf-8')
                args = ['--numbers', '123' if new == '123' else '99/88','--event','关系走近']
                proc = subprocess.run([sys.executable,'-B','-X','utf8',str(HERE/'reading-ship.py'),str(p),
                                       '--log',str(Path(td)/'log.jsonl'),*args],
                                      text=True,capture_output=True,encoding='utf-8')
                out = proc.stdout + proc.stderr
                if reason:
                    self.assertNotEqual(proc.returncode,0)
                    self.assertIn(reason, out)
                    self.assertNotIn('=== 可发送正文 ===',out)
                else:
                    self.assertEqual(proc.returncode,0,out)
                    self.assertEqual(proc.stdout.partition('=== 可发送正文 ===')[2].strip(),body)

        # Same public numbers, different question. No private messages in fixtures.
        reply = ('后续有收到回复的可能，时间还说不准。倾向是一周内回，但快慢没定。\n\n'
                 '哪怕只答了原来的问题，也算有回复。如果你再追问，对方可能只回一半；'
                 '按现状会拖着，若对方主动约见，判断失效。')
        other = (record.replace('关系走近','收到回复').replace('双方互动能否持续','原消息能否得到回应')
                 .replace('若双方都主动安排下次见面并兑现，就应重新评估走近的可能。','若只有自己追发的消息，就不能记为收到回复。'))
        # Keep the record and request aligned. Swap only the published text.
        for topic, notes, wrong in [('关系走近', record, reply), ('收到回复', other, body)]:
            with self.subTest(swapped=topic), tempfile.TemporaryDirectory() as td:
                p = Path(td)/'swapped.md'
                p.write_text(wrong+'\n'+notes, encoding='utf-8')
                with contextlib.redirect_stdout(io.StringIO()) as log:
                    code = ship.ship(p, log_path=Path(td)/'audit.jsonl', numbers='99/88', event=topic)
                self.assertNotEqual(code, 0)
                self.assertIn('正文首句与原问', log.getvalue())
                self.assertNotIn('=== 可发送正文 ===', log.getvalue())
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)/'reply.md'
            for sep in ['\n','\r\n']:
                p.write_bytes((reply+'\n'+other).replace('\n',sep).encode('utf-8'))
                with self.subTest(sep=repr(sep)), contextlib.redirect_stdout(io.StringIO()) as log:
                    self.assertEqual(ship.ship(p,log_path=Path(td)/'audit.jsonl',numbers='99/88',event='收到回复'),0,log.getvalue())
                    self.assertEqual(log.getvalue().partition('=== 可发送正文 ===')[2].strip(),reply)
                with contextlib.redirect_stdout(io.StringIO()) as log:
                    self.assertEqual(ship.ship(p,log_path=Path(td)/'audit.jsonl',numbers='99/88',event='关系走近'),1)
                    self.assertIn('事件不一致',log.getvalue())
                    self.assertNotIn('=== 可发送正文 ===',log.getvalue())

    def test_empty_body_blocked(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / 'empty.md'
            p.write_text('', encoding='utf-8')
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(ship.ship(p), 1)

    def test_mindgate_denial_scope_is_narrow(self):
        # 2026-12-15：合法否定引语（「不能拿它说对方心里在想什么」）不再误伤 S6。
        issues, _ = mind.check('不能拿它说对方心里在想什么。', '六爻')
        self.assertFalse(any(issue.startswith('S6') for issue in issues))
        # 但正向心念断言与「否认式」仍必须被拦（不 broad whitelist 心里/对方）。
        issues2, _ = mind.check('她心里一直放不下你。', '六爻')
        self.assertTrue(any(issue.startswith('S6') for issue in issues2))
        issues3, _ = mind.check('不能否认她心里一直想回来。', '六爻')
        self.assertTrue(any(issue.startswith('S6') for issue in issues3))

    def test_liuyao_fact_audit_connected_in_check_reading(self):
        # 2026-12-15：check-reading 六爻分支真接 verify_facts，用配对 session 拦住错卦名。
        chart = ROOT / '.botharness/divination-gate-test/complete-liuyao-positive.session.json'
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / 'draft.md'
            p.write_text('今天聊过这个事，我准备先核一核。\n\n本卦为乾为天。\n\n'
                         '用神是妻财午火，伏在第三爻。\n\n【成败依据】盘里的用神还伏着。\n',
                         encoding='utf-8')
            (Path(td) / 'draft.session.json').write_text(chart.read_text(encoding='utf-8'),
                                                          encoding='utf-8')
            out = io.StringIO()
            with patch.object(check.sys, 'argv', ['check-reading.py', str(p)]), \
                    contextlib.redirect_stdout(out):
                self.assertEqual(check.main(), 1)
            self.assertIn('事实对账', out.getvalue())
            self.assertIn('本卦', out.getvalue())

    def test_liuyao_without_chart_source_is_unverified(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / 'draft.md'
            p.write_text('今天聊过这个事，我准备先核一核。\n\n本卦是地火明夷。\n\n'
                         '用神是妻财午火，伏在第三爻。\n\n【成败依据】盘里的用神还伏着。\n',
                         encoding='utf-8')
            out = io.StringIO()
            with patch.object(check.sys, 'argv', ['check-reading.py', str(p)]), \
                    contextlib.redirect_stdout(out):
                self.assertEqual(check.main(), 2)
            self.assertIn('事实对账', out.getvalue())

    def test_ownership_subject_and_clause(self):
        gate = load('ownership', HERE/'ownership-gate.py')
        head = '【文体】纯塔罗\n阵：纯塔罗关系七张\n'
        for subject in ('她', '他', '对方', 'TA'):
            for form in ('2 对方 宝剑三正位｜', '第2格，对方，宝剑三逆位。'):
                for phrase, reason in [('想回来', 'O1'), ('一直在等你', 'O2'),
                                       ('发过一张照片', ''), ('回没回还不知道', ''),
                                       ('发过照片，但{p}心里还在等', 'O1')]:
                    text = head + form + subject + phrase.format(p=subject)
                    with self.subTest(text=text):
                        issues,info,code = gate.check(text)
                        self.assertEqual(code, int(bool(reason)), issues)
                        if reason:
                            self.assertTrue(any(t.startswith(reason) for t in issues), issues)
            for wording, expected in [('无法判断{p}想不想回来。', 0),
                                      ('给不出{p}的想法，但{p}想回来。', 1),
                                      ('只写你自己。{p}认为你错了。', 1),
                                      ('无法判断{p}有没有主动。', 0),
                                      ('其他材料不足。', 0)]:
                text = head + '2 对方 宝剑三正位｜' + wording.format(p=subject)
                with self.subTest(text=text):
                    issues,_,code = gate.check(text)
                    self.assertEqual(code, expected, issues)
                    if expected:
                        self.assertTrue(any(t.startswith('O1') for t in issues), issues)

    def test_ownership_each_occurrence(self):
        gate = load('ownership_repeat', HERE/'ownership-gate.py')
        head = '【文体】纯塔罗\n阵：纯塔罗关系七张\n'
        for label in ['第二格，对方，宝剑三正位。','第2格，对方，宝剑三正位。','2 对方 宝剑三正位｜']:
            good = label + '无法判断她想不想回来。'
            bad = label + '她想回来。'
            for first, second, rc in [(good,bad,1),(bad,good,1),(good,good,0)]:
                with self.subTest(first=first, second=second):
                    issues,info,code = gate.check(head + first + '\n\n' + second)
                    self.assertEqual(info['核对格数'], 2)
                    self.assertEqual(code,rc,issues)
                    self.assertEqual(sum(i.startswith('O1') for i in issues),rc)

    def test_tarot_panel_deck_boundary(self):
        panel = load('deck_panel', HERE/'panel-count.py')
        entry = json.loads((HERE.parent/'cells/塔罗/牌阵登记.json').read_bytes())['love_single_tarot']
        names = ['圣杯二', '权杖九', '星币首牌', '圣杯王后', '权杖八']
        part = '【盘面】\n' + '\n'.join('%d %s %s 正位。' % (n, title, card)
            for n,(title,card) in enumerate(zip(entry['positions']['tarot'], names),1))
        for label in ('雷诺曼：', '【神谕卡】', '神谕', '  雷诺曼牌'):
            combined = part + '\n' + label + '\n1 另种 星星 正位。'
            for cut in (panel.tarot_part, check._tarot_panel_part):
                with self.subTest(label=label, cut=cut.__name__):
                    self.assertEqual(cut(combined).strip(), part)
                    self.assertEqual(len(panel.panel_rows(cut(combined))), 5)
                    self.assertEqual(cut('【盘面】塔罗：太阳正位；雷诺曼：星星').strip(), '【盘面】塔罗：太阳正位；')

    def test_role_title_is_not_a_drawn_card(self):
        panel = load('tree_panel', HERE/'panel-count.py')
        roles = panel.load_registry()['tarot_tree_ten']['positions']['tarot']
        names = check._load_tarot_ref()['names']
        for fifth, count in [('力量 正位。',1),('星币十 逆位。',1),('',0),('力量 正位。太阳 逆位。',2)]:
            with self.subTest(fifth=fifth):
                cards=['塔 正位。','战车 正位。','正义 逆位。','月亮 正位。',fifth,'星星 逆位。','皇帝 正位。','世界 逆位。','星币四 正位。','宝剑二 逆位。']
                raw='【盘面】\n'+'\n'.join(f'{i} {role} {card}' for i,(role,card) in enumerate(zip(roles,cards),1))
                issues, info, applicable=panel.check('阵：tarot_tree_ten\n\n'+raw)
                self.assertTrue(applicable)
                self.assertEqual(info['盘面_塔罗总张数'],9+count)
                self.assertEqual(bool(issues),count!=1,issues)
                row=check._parse_panel_rows(raw,names,roles)[4]
                self.assertEqual(len(row['names']),count)
                self.assertIn('力量·欲与行动',row['line'])
                if count==1:
                    self.assertEqual(row['names'],[fifth.split()[0]])

    def test_registered_layouts_with_full_titles(self):
        panel = load('layout_panel', HERE/'panel-count.py')
        draw_tool = HERE.parent/'kit-tools/kit-tools/tarot-draw.py'
        spreads = json.loads((HERE.parent/'cells/塔罗/牌阵登记.json').read_bytes())
        # 事态 S，本人 M，具体场域 E。结论位空表示不能独自下结论。
        for key, roles, conclusions, action, signature in [
            ('single_card','S',[],[], '7CF940A3A5AC6274'),
            ('daily_three','SSM',[],[3], 'CBDC4370B6817E77'),
            ('tarot_week_seven','S'*7,[],[], 'E0AF5B39AC8B7058'),
            ('year_twelve','S'*12,[],[], '4FB7FC8F5274BAAD'),
            ('tarot_year_wheel','S'*13,[],[], '940796A339B6C653'),
            ('tarot_two_choice','SSS',[],[], 'CBDC4370B6817E77'),
            ('yes_no_three','SSS',[3],[], 'CBDC4370B6817E77'),
            ('love_single_tarot','MMEMM',[],[5], '433AD912EB8415BD'),
            ('tarot_cross_five','SSSSM',[3],[], '433AD912EB8415BD'),
            ('tarot_reconcile_five_pure','SSMRS',[5],[], '433AD912EB8415BD'),
            ('tarot_compatibility_six_pure','RRRRRR',[],[], 'EA550E83EB0EF6ED'),
            ('tarot_side_business_five_pure','MMESM',[],[5], '433AD912EB8415BD'),
            ('tarot_job_search_six_pure','MSESMM',[],[6], 'EA550E83EB0EF6ED'),
            ('tarot_study_five_pure','MMMMM',[],[4,5], '433AD912EB8415BD'),
            ('tarot_leave_or_stay_pure','SSSSSS',[6],[], 'EA550E83EB0EF6ED'),
            ('tarot_work_conflict_five_pure','SOMMS',[],[4], '433AD912EB8415BD'),
            ('tarot_habit_build_five_pure','MMESS',[],[2], '433AD912EB8415BD'),
            ('tarot_team_cooperation_five_pure','RRRRS',[],[], '433AD912EB8415BD'),
            ('tarot_promotion_six_pure','MSESMM',[],[6], 'EA550E83EB0EF6ED'),
            ('tarot_career_pivot_six_pure','MMESSM',[],[6], 'EA550E83EB0EF6ED'),
            ('fork_six','MSSMSS',[3,6],[], 'EA550E83EB0EF6ED'),
            ('cross_five','SSSMM',[3],[5], '433AD912EB8415BD'),
            ('decision_three','SSS',[],[], 'CBDC4370B6817E77'),
            ('tarot_mind_body_spirit','MMM',[],[], 'CBDC4370B6817E77'),
            ('tarot_money_five_pure','SSSSM',[],[5], '433AD912EB8415BD'),
            ('tarot_hexagram_six','MSMSSM',[5],[6], 'EA550E83EB0EF6ED'),
            ('breakthrough_five','SSSMS',[5],[4], '433AD912EB8415BD'),
            ('review_six','SSSSMS',[],[5], 'EA550E83EB0EF6ED'),
            ('tarot_tree_ten','MMMRMMSMSS',[10],[], '622CE6759A385022')]:
            with self.subTest(key=key), tempfile.TemporaryDirectory() as td:
                f = Path(td)/'draw.json'
                proc = subprocess.run([sys.executable,'-B','-X','utf8',str(draw_tool),'--spread-name',key,
                    '--seed','public-regression','--n',str(len(roles)),'--record',str(f)],
                    cwd=HERE.parent, text=True, encoding='utf-8',capture_output=True,timeout=20)
                self.assertEqual(proc.returncode,0,proc.stdout[:120])
                record = json.loads(f.read_bytes())
                self.assertEqual(record['signature'],signature)
                entry = spreads[key]
                self.assertEqual(entry['asks'],[{'S':'situation','M':'self','E':'env','R':'relation','O':'other'}[x] for x in roles])
                if 'E' in roles:
                    self.assertNotIn('谁在推、谁在退', proc.stdout)
                    self.assertIn('核对外部条件：' + entry['positions']['tarot'][roles.index('E')], proc.stdout)
                if entry.get('hard_rule'):
                    self.assertIn(entry['hard_rule'],proc.stdout)
                rr = entry['reading_rules']
                self.assertEqual(rr['conclusion_positions'],conclusions)
                self.assertEqual(rr['action_positions'],action)
                if len(roles)>1:
                    self.assertTrue(rr['linkages'])
                    for link in rr['linkages']:
                        self.assertTrue(link['kind'] and link['rule'] and link['on_conflict'])
                        for field in ('kind','rule','on_conflict'):
                            self.assertIn(link[field],proc.stdout)
                        self.assertTrue(all(1<=n<=len(roles) for n in (link.get('pair') or link['group'])))
                rows = ['{position} {position_name} {name_cn} {orientation}位。'.format(**x) for x in record['positions']]
                draft = Path(td)/'draft.md'
                content = '阵：' + key + '\n\n【盘面】\n' + '\n'.join(rows)
                draft.write_text(content,encoding='utf8')
                issues, info, applicable = panel.check(content)
                self.assertTrue(applicable and not issues,issues)
                self.assertEqual(info['盘面_塔罗总张数'],len(roles))
                self.assertEqual(check.verify_tarot_draw(str(draft),str(f),key),('过',[]))
                bad = content.replace(record['positions'][-1]['position_name']+' '+record['positions'][-1]['name_cn'], '错位 '+record['positions'][-1]['name_cn'])
                draft.write_text(bad,encoding='utf8')
                self.assertIn('稿件第%d位位名不符' % len(roles),check.verify_tarot_draw(str(draft),str(f),key)[1])
                variants = {
                    'breakthrough_five': [(2,'你在其中重复的动作'),(3,'一直回避的成本'),(5,'破局后的新问题')],
                    'review_six': [(3,'结果与预期差'),(4,'归因是否准确'),(5,'可复用做法'),(6,'下次要改的一件事'),(5,'可复用的经验'),(6,'下次要改的一条')]}
                for pos,old_title in variants.get(key, []):
                    with self.subTest(spread=key,pos=pos,old_title=old_title):
                        old_rows=rows.copy()
                        old_rows[pos-1]=rows[pos-1].replace(entry['positions']['tarot'][pos-1],old_title,1)
                        draft.write_text('阵：'+key+'\n\n【盘面】\n'+'\n'.join(old_rows),encoding='utf8')
                        self.assertEqual(check.verify_tarot_draw(str(draft),str(f),key)[1],['稿件第%d位位名不符' % pos])
                        mixed=json.loads(f.read_bytes())
                        mixed['positions'][pos-1]['position_name']=old_title
                        self.assertEqual(check._spread_contract(mixed,key),(False,'第%d位登记位名不符' % pos))
                if key in ('cross_five','tarot_cross_five'):
                    opposite = 'cross_five' if key=='tarot_cross_five' else 'tarot_cross_five'
                    wrong_title = spreads[opposite]['positions']['tarot'][4]
                    draft.write_text(content.replace(entry['positions']['tarot'][4],wrong_title),encoding='utf8')
                    self.assertIn('稿件第5位位名不符',check.verify_tarot_draw(str(draft),str(f),key)[1])
                    self.assertIn('预选阵名不符',check.verify_tarot_draw(str(draft),str(f),opposite)[1][0])

    def test_tarot_action_is_not_prediction(self):
        fixture = ROOT / 'divination/cells/塔罗/_tests/pos-compliant-7cards.md'
        notes = fixture.read_text(encoding='utf8')
        for body, issue in [
            ('只要你不找她，她就会主动联系你。', '不能把停止联系当成对方主动的保证'),
            ('你别再给他发消息，他一定会来找你。', '不能把停止联系当成对方主动的保证'),
            ('只要你断联，对方肯定会主动联系。', '不能把停止联系当成对方主动的保证'),
            ('你不找她，不代表她就会主动联系你。', ''),
            ('不能说只要你不找她，她就会主动联系你。', ''),
            ('如果她主动联系你，再看她提了什么。', ''),
            ('建议位说明她会不会主动联系还不清楚。', ''),
            ('建议位说明她不会主动联系。', '建议位不能证明对方行动'),
            ('建议位说明她会主动联系你。', '建议位不能证明对方行动'),
            ('第六格证明他会来找你。', '建议位不能证明对方行动'),
            ('第6位意味着对方会回复。', '建议位不能证明对方行动'),
            ('建议位不能证明她会主动联系你。', ''),
            ('第六格提醒你留出空间。她会不会主动联系还不清楚。', ''),
            ('她会不会主动联系还看不清。我的建议是，你可以先把自己的事做完。', ''),
            ('她会不会主动联系还看不清。你可以先把自己的事做完。', '建议未标来源'),
            ('建议位不能证明她会回复，但第六位说明她会主动联系。', '建议位不能证明对方行动')]:
            with self.subTest(body=body), tempfile.TemporaryDirectory() as td:
                f = Path(td)/'sample.md'
                f.write_text(body+'\n以上是解读正文。\n'+notes, encoding='utf8')
                out = io.StringIO()
                with contextlib.redirect_stdout(out):
                    rc = ship.ship(f,draw=fixture.with_suffix('.draw.json'),expected_spread='tarot_relation_seven',log_path=Path(td)/'temp.jsonl')
                self.assertEqual(rc, int(bool(issue)), out.getvalue()[:250])
                if issue:
                    self.assertIn(issue, out.getvalue())
                    self.assertNotIn('=== 可发送正文 ===',out.getvalue())
                else:
                    self.assertEqual(out.getvalue().partition('=== 可发送正文 ===')[2].strip(),body)

    def test_two_sides(self):
        for spread in ('tarot_reconcile_five_pure', 'tarot_compatibility_six_pure'):
            for notes, claim, issue in [
                ('本人依据：表态｜我答应改时间', '你表达了意愿，对方是否行动还不清楚。', ''),
                ('', '双方都已经改变了。', '双方行动依据不足'),
                ('本人依据：行动｜我改了时间', '对方已经改变了。', '对方行动依据不足'),
                ('本人依据：行动｜我改了时间\n对方依据：表态｜说愿意改时间', '双方都做到了。', '双方行动依据不足'),
                ('本人依据：行动｜我改了时间\n对方依据：行动｜对方也按新时间到场', '双方都做到了。', ''),
                ('本人依据：行动｜我改了时间', '不能说双方都做到了。', ''),
                ('本人依据：行动｜', '证据有限。', '缺行动或表态的记录'),
                ('对方依据：未知\n对方依据：行动｜已到场', '对方已经改变了。', '重复'),
                ('对方依据：未知', '不能说双方都有行动，但对方已经做到了。', '对方行动依据不足')]:
                with self.subTest(spread=spread, claim=claim, notes=notes):
                    if issue:
                        with self.assertRaisesRegex(ValueError, issue):
                            ship.check_two_sides(notes, claim, spread)
                    else:
                        data = ship.check_two_sides(notes, claim, spread)
                        if '对方依据' not in notes:
                            self.assertEqual(data['对方'], '未知')
        with self.assertRaisesRegex(ValueError,'不能预言对方回头'):
            ship.check_two_sides('', '她一定会回来。', 'tarot_reconcile_five_pure')

    def test_two_sides_event_scope(self):
        legacy = '本人依据：行动｜我按时到场\n对方依据：行动｜对方按时到场'
        arrival = legacy.replace('依据：', '依据【按时到场】：')
        paid = '本人依据【分摊费用】：行动｜已付一半\n对方依据【分摊费用】：行动｜已付另一半'
        ask = '分摊费用这件事，双方都做到了。'
        for spread in ('tarot_reconcile_five_pure','tarot_compatibility_six_pure'):
            for notes, claim, allowed in [
                (legacy,ask,False), (arrival,ask,False), (paid,ask,True),
                (paid,'在分摊费用上，双方都做到了。',True),
                (arrival,'双方都做到了分摊费用。',False),
                (arrival,'按时到场这件事，双方都做到了。分摊费用这件事，双方也做到了。',False),
                (arrival+'\n'+paid,'按时到场这件事，双方都做到了。'+ask,True),
                (arrival+'\n'+paid.replace('行动｜已付另一半','表态｜答应付款'),ask,False),
                (paid.splitlines()[0]+'\n'+arrival.splitlines()[1],ask,False),
                (arrival+'\n'+paid,'双方都做到了。',False),
                (arrival, '分摊费用这件事，不能说双方都做到了。',True),
                (paid, '对方依据【分摊费用】：行动｜已付另一半',False),
                (paid+'\n'+paid.splitlines()[0],ask,False)]:
                with self.subTest(spread=spread, claim=claim, notes=notes):
                    if allowed:
                        ship.check_two_sides(notes,claim,spread)
                    else:
                        with self.assertRaisesRegex(ValueError,'事项|行动依据不足|内部记录|重复'):
                            ship.check_two_sides(notes,claim,spread)

    def test_relation_public_release(self):
        for key,n in [('tarot_reconcile_five_pure',5), ('tarot_compatibility_six_pure',6)]:
            with tempfile.TemporaryDirectory() as td:
                folder = Path(td)
                f = folder/'draw.json'
                proc = subprocess.run([sys.executable,'-B','-X','utf8',str(HERE.parent/'kit-tools/kit-tools/tarot-draw.py'),
                    '--spread-name',key,'--seed','public-regression','--n',str(n),'--record',str(f)],
                    cwd=HERE.parent,text=True,encoding='utf-8',capture_output=True,timeout=20)
                self.assertEqual(proc.returncode,0,proc.stdout)
                rows = '\n'.join('{position} {position_name} {name_cn} {orientation}位。'.format(**x)
                                  for x in json.loads(f.read_bytes())['positions'])
                body = ('分摊费用这件事，双方都做到了。你们约好各出一半，两笔付款都已确认。\n\n'
                        '之前为了谁多付了钱吵过，这次至少把账算清了。因为这次有明确约定，所以能看出你们能一起处理一笔开支。'
                        '以后遇到临时增加的费用，还得看能不能在付款前一起商量。')
                notes = ('\n以上是解读正文。\n【文体】纯塔罗\n【判断类型】事实复核\n阵：'+key+'\n他问的是：这次分摊费用能说明什么？\n'
                         '我答的是：这一次的分摊约定已落实。\n对齐说明：因为双方都有付款记录，所以只就这次分摊作答。\n'
                         '【骨架】此刻 → 因果 → 走向\n【场景】共同开支的分摊\n\n'
                         '本人依据【按时到场】：行动｜我九点到了\n对方依据【按时到场】：行动｜对方也准时到了\n'
                         '本人依据【分摊费用】：行动｜已付一半\n对方依据【分摊费用】：行动｜已付另一半\n\n'
                         '【盘面】\n'+rows+'\n\n第一格，塔正位。曾有的冲突提示旧安排失效。因为宝剑五正位涉及争执，所以须核对现实分歧。'
                         '战车逆位提示推进需要协调。\n\n复核条件：若只有口头约定，就撤回已付判断。')
                for change, expected in [('行动｜已付另一半',''),('表态｜答应付款','双方行动依据不足'),('未知','双方行动依据不足')]:
                    with self.subTest(key=key,change=change):
                        draft=folder/'sample.md'
                        draft.write_text(body+notes.replace('行动｜已付另一半',change),encoding='utf8')
                        log=folder/'audit.jsonl'
                        out=io.StringIO()
                        with contextlib.redirect_stdout(out):
                            rc=ship.ship(draft,draw=f,expected_spread=key,log_path=log)
                        s=out.getvalue()
                        self.assertEqual(rc,int(bool(expected)),s)
                        if expected:
                            self.assertIn(expected,s)
                            self.assertNotIn('=== 可发送正文 ===',s)
                        else:
                            self.assertEqual(s.partition('=== 可发送正文 ===')[2].strip(),body)
                        self.assertNotIn('已付另一半',log.read_text(encoding='utf8'))

    def test_emotion_help_is_immediate(self):
        proc = subprocess.run([sys.executable, '-B', '-X', 'utf8',
            str(HERE.parent/'kit-tools/kit-tools/tarot-draw.py'), '--spread-name',
            'tarot_emotion_regulation_five_pure', '--seed', 'public-regression', '--n', '5'],
            cwd=HERE.parent, text=True, encoding='utf8', capture_output=True, timeout=20)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        warnings = [s for s in proc.stdout.splitlines() if '自伤念头' in s]
        self.assertEqual(len(warnings), 2)
        for line in warnings:
            with self.subTest(line=line):
                self.assertNotIn('两周', line)
                self.assertIn('立即', line)
        self.assertIn('急救', proc.stdout)
        self.assertIn('12356', proc.stdout)

    def test_advice_in_registered_titles(self):
        terms = load('advice_roles', HERE/'term-plain-pair.py')
        reg = json.loads((HERE.parent/'cells/塔罗/牌阵登记.json').read_bytes())
        for key, pos in [('tarot_emotion_regulation_five_pure',4),('daily_three',3),('love_single_tarot',5)]:
            entry = reg[key]
            title = entry['positions']['tarot'][pos-1]
            row = f'{pos} {title} 权杖王后 正位。'
            head = '有记录就按记录核对。\n以上是解读正文。\n【文体】纯塔罗\n阵：'+key+'\n\n【盘面】\n'
            for label, text, reject in [
                ('registered',head+row,False),
                ('full-label',head.replace(key,entry['label']+'。')+row,False),
                ('wrong-row',head+'1'+row[1:],True),
                ('wrong-title',head+row.replace(title,title+'改写'),True),
                ('wrong-spread',head.replace(key,'four_elements')+row,True),
                ('ambiguous',head.replace('阵：','阵：four_elements\n阵：')+row,True),
                ('extra',head+row+'你可以先记下事实。',True),
                ('body','你可以先记下事实。'+head+row,True),
                ('outside-panel',head.replace('【盘面】','【其他】')+row,True)]:
                with self.subTest(key=key,case=label):
                    self.assertEqual(bool(terms.check_advice_tagged(text)),reject)

    def test_fact_review_boundaries(self):
        lint = load('fact_lint', HERE/'reading-linter.py')
        terms = load('fact_terms', HERE/'term-plain-pair.py')
        owner = load('fact_owner', HERE/'ownership-gate.py')
        head = '这次已经有记录。\n以上是解读正文。\n【文体】纯塔罗\n【判断类型】事实复核\n阵：tarot_compatibility_six_pure\n他问的是：这次付款能说明什么？\n'
        rule = '复核条件：若只有口头约定，就撤回已付判断。'
        tag = '【判断类型】事实复核'
        for invalid in (head.replace(tag,''), head.replace(tag,'【判断类型】预测'),
                        head.replace(tag,tag+'\n'+tag),head.replace('这次付款能说明什么','她明天会不会主动联系'),
                        head.replace('这次已经有记录','她明天一定会主动联系'),
                        head.replace('这次已经有记录','对方肯定会回来'),
                        head.replace('这次已经有记录','你们下周就会复合')):
            with self.subTest(invalid=invalid):
                self.assertTrue(any(x.startswith('L7') for x in lint.check(invalid+rule)[0]))
        for extra, fail in [(rule,False),('',True),('复核条件：',True),(rule+'\n'+rule,True),
                            (rule+'\n赌：他会联系。',True),('赌：7 天之内没有回复，算我错。',False)]:
            with self.subTest(extra=extra):
                issues, _ = lint.check(head+extra)
                self.assertEqual(any(e.startswith('L7') for e in issues),fail,issues)
        self.assertTrue(any(e.startswith('L7') for e in lint.check(rule+'\n'+head)[0]))
        labels='本人依据【费用】：行动｜已经各自支付开支\n对方依据【费用】：行动｜已经付清账款\n本人依据【守时】：行动｜已经按时抵达'
        self.assertFalse(terms.check_long_sentence(head+labels))
        self.assertTrue(terms.check_long_sentence('已确认'*18+'。\n以上是解读正文。\n'+labels))
        self.assertTrue(terms.check_long_sentence('长句'*14+'\n'+'接上句'*10+'。'))
        panel='阵：tarot_relation_seven\n\n【盘面】\n1 你 圣杯二 逆位。\n2 你最近实际看到了对方哪些动作 权杖九 正位。'
        self.assertEqual(owner.check(panel)[1].get('核对格数'),2)
        self.assertEqual(owner.check(panel+'她想回来。')[2],1)

    def test_reader_text_is_independent_of_connector_count(self):
        lint = load('reader_text_lint', HERE/'reading-linter.py')
        notes = ('\n以上是解读正文。\n【文体】纯塔罗\n【判断类型】事实复核\n'
                 '他问的是：双方都在安排拍摄吗？\n我答的是：尚缺两人一起安排的记录。\n'
                 '对齐说明：区分口头答应和参与拟定方案。\n'
                 '复核条件：若对方也给了备选时间，就修正现有判断。')
        for body, reject in [('你提议单独拍照，对方说了好。还没看到对方提出时间或地点。',False),
                             ('因为所以。', True), ('所以说，其实，就是说。',True),
                             ('……',True), ('双方都在安排拍摄吗？',True)]:
            for suffix in ('','\n因为所以。'*12,'\n额外的复核说明。'*20):
                with self.subTest(body=body,suffix=len(suffix)):
                    issues, _ = lint.check(body+notes+suffix)
                    self.assertEqual(any(x.startswith('L6') for x in issues),reject,issues)

    def test_liuyao_positive_with_session_passes(self):
        fixture = ROOT / '.botharness/divination-gate-test/complete-liuyao-positive.md'
        out = io.StringIO()
        with patch.object(check.sys, 'argv', ['check-reading.py', str(fixture)]), \
                contextlib.redirect_stdout(out):
            self.assertEqual(check.main(), 0)
        self.assertIn('事实对账', out.getvalue())


if __name__ == '__main__':
    unittest.main(verbosity=2)
