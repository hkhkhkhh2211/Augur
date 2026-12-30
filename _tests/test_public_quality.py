"""Only public teaching fixtures. No production logs or personal records."""
import ast
import io
import json
import os
from pathlib import Path
import re
import runpy
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / 'shared-tools'
sys.path.insert(0, str(TOOLS))
QM = runpy.run_path(str(ROOT / 'cells/奇门/deep_qimen.py'))
DREAM = runpy.run_path(str(ROOT / 'cells/解梦/dream-gate.py'))['check']
DREAMS = (ROOT / 'cells/解梦/dream-cases.md').read_text('utf8').split('## ')[1:]
BODY = '这十年能看出主题，不能推断哪年结婚。'
FACTS = '''\n以上是解读正文。
【文体】紫微
只复算本命和大限。
2000-06-15 04:00 男。命宫 庚辰 太阳。
大限起宫：邻宫
第3限 24-33 虚岁｜田宅 癸未
【失效条件】这行留作内部记录。
'''


def ship(extra):
    with tempfile.TemporaryDirectory(dir=ROOT / '_tests') as td:
        p = Path(td) / 'public.md'
        p.write_text(BODY + '\n\n' + extra + FACTS, encoding='utf8')
        log = p.with_suffix('.jsonl')
        env = dict(os.environ, TMPDIR=td, TMP=td, TEMP=td, PYTHONDONTWRITEBYTECODE='1',
                   AUGUR_LUNAR_PYTHON=str(ROOT / 'liuyao/engine/vendor'),
                   ZIWEI_OWN_PATH=str(ROOT / 'cells/紫微/ziwei_own.py'))
        proc = subprocess.run([sys.executable, '-B', '-X', 'utf8', str(TOOLS / 'reading-ship.py'),
                               str(p), '--log', str(log)], cwd=ROOT, env=env,
                              encoding='utf8', capture_output=True)
        return proc, json.loads(log.read_text('utf8'))


def qimen(hour, engine=QM):
    chart, err = engine['compute']('冬至', '上', hour)
    assert chart and not err, err
    output = io.StringIO()
    engine['render'](chart, output)
    return output.getvalue()


def measure(body):
    return len(re.sub(r'\s+', '', body)), len(re.split(r'\n\s*\n', body.strip()))


def baseline():
    tree = ast.parse((TOOLS / 'test-delivery-integration.py').read_text('utf8'))
    rows = {n.lineno: n.value for n in ast.walk(tree) if isinstance(n, ast.Constant)
            and isinstance(n.value, str) and n.lineno in (132, 134, 289, 337, 663, 760)
            and '。' in n.value}
    assert len(rows) == 6
    for line, text in sorted(rows.items()):
        print(line, *measure(text), text.replace('\n', ' '))
    for i, case in enumerate(DREAMS, 1):
        print('D', i, *measure(case.split('\n', 1)[1]))
    original = runpy.run_path(str(ROOT / 'cells/奇门/deep_qimen.py.bak-20261229-十门文体'))
    print('Q', *measure(next(s for s in qimen('庚戌', original).splitlines() if '白话：' in s)))


class Quality(unittest.TestCase):
    def test_no_internal_heading(self):
        for heading in ('### 能核的事\n请你去核一核。', '**失效条件**：没有回复。',
                        '> - 【失效条件】没有回复', '1. **能核的事：**', '## 成败依据',
                        '| 失效条件 | 推翻原判 |', '### 内部记录', '追踪记录：\n后续另记。'):
            with self.subTest(heading=heading):
                p, log = ship(heading)
                self.assertEqual(p.returncode, 1, p.stderr)
                self.assertIn('公开正文出现复核栏目', p.stdout)
                self.assertFalse(log['approved'] or log['emitted'])
                self.assertNotIn(BODY, p.stdout)

    def test_short_and_ordinary_language(self):
        for extra in ('', '合同里的失效条件写得很清楚。', '能核的事情已经说完了。',
                      '失效条件写在合同末页。', '若先有面试通知，才值得安排出行。'):
            p, log = ship(extra)
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            self.assertTrue(log['emitted'])
            self.assertIn(BODY, p.stdout)
            self.assertNotIn('这行留作内部记录', p.stdout)

    def test_dream_denials_and_later_assertions(self):
        for case in DREAMS:
            with self.subTest(case=case[:4]):
                self.assertEqual(DREAM(case), [])
        for bad in ('诊断为牙病', '托梦为真', '托梦要你做事', '周公解梦说', '不能不诊断',
                    '不能诊断牙病，但可以诊断其他病', '不是托梦为真，然而托梦要你马上去办',
                    '不编「周公解梦」出处。周公解梦说一定会发生。', '明天必有灾祸'):
            with self.subTest(bad=bad):
                self.assertTrue(DREAM(DREAMS[0] + bad))

    def test_center_projection(self):
        center = 0
        for jie in QM['SAN_YUAN']:
            for yuan in '上中下':
                for i in range(60):
                    hour = QM['GAN'][i % 10] + QM['ZHI'][i % 12]
                    chart, err = QM['compute'](jie, yuan, hour)
                    self.assertIsNone(err)
                    self.assertEqual(set(chart['八门'].values()), set(QM['DOOR_HOME'].values()))
                    g = chart['值使落宫']
                    self.assertEqual(chart['八门'][2 if g == 5 else g], chart['值使门'])
                    self.assertEqual(g == 5, '值使落中五寄坤二' in chart['值使寄宫'])
                    center += g == 5
        self.assertEqual(center, 432)
        self.assertIn('九宫计步到中五', qimen('戊辰'))

    def test_qimen_no_question(self):
        for hour in ('庚戌', '甲子', '丙寅'):
            text = qimen(hour)
            self.assertNotRegex(text, '原书取象|取象见原书|心里在意|主事人现在站')
            self.assertIn('未指定所问', text)
        self.assertIn('中正、田土、持重', qimen('庚戌'))
        self.assertIn('巽四', qimen('庚戌'))


if __name__ == '__main__':
    if sys.argv[1:] == ['baseline']:
        baseline()
    elif sys.argv[1:] in (['bad'], ['good']):
        p, log = ship('### 能核的事\n请你去核一核。' if sys.argv[1] == 'bad' else '')
        print(p.returncode, log['checks'], p.stdout.splitlines()[-1])
        sys.exit(p.returncode)
    else:
        unittest.main()
