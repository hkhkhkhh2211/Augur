"""紫微大限回归：只用合成输入和树内依赖。根目录运行 py -3 -B -X utf8 _tests/test_ziwei_limits.py。"""
import copy
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
CELL = ROOT / 'cells' / '紫微'
os.environ['AUGUR_LUNAR_PYTHON'] = str(ROOT / 'liuyao' / 'engine' / 'vendor')
os.environ['ZIWEI_OWN_PATH'] = str(CELL / 'ziwei_own.py')
sys.path.insert(0, str(CELL))
import deep_ziwei as deep

z = deep.ziwei_own
spec = importlib.util.spec_from_file_location('doors', ROOT / 'shared-tools' / 'door-gates.py')
doors = importlib.util.module_from_spec(spec)
spec.loader.exec_module(doors)
DATE = '2000-06-15'
HEADER = '只复算这段时间对应的宫位。\n【文体】紫微\n2000-06-15 04:00 男。命宫 庚辰 太阳。\n'
LABEL = '大限起宫：邻宫\n'
GOOD = '第3限 24-33 虚岁｜田宅 癸未'
WRONG = '第3限 24-33 虚岁｜夫妻 戊寅'  # 本命的宫名和干支完全正确，只有大限错位。
SOUL = '第3限 24-33 虚岁｜福德 壬午'


def run(script, *args, tmp=None):
    env = dict(os.environ, TMP=tmp, TEMP=tmp, TMPDIR=tmp) if tmp else None
    return subprocess.run([sys.executable, '-B', '-X', 'utf8', str(script), *args],
                          cwd=ROOT, env=env, capture_output=True, encoding='utf8', timeout=30)


class Limits(unittest.TestCase):
    def test_four_cases(self):
        wrong = different = total = 0
        for year in (2000, 2001):
            for gender in ('male', 'female'):
                c = z.chart(f'{year}-06-15', '04:00', gender)
                names = {p['branch']: p['name'] for p in c['palaces']}
                _, rows = deep.daxian(c, c['palaces'], c['hour_index'])
                self.assertEqual((len(c['limits']), len(rows)), (12, 12))
                for raw, view in zip(c['limits'], rows):
                    wrong += names[raw['branch']] != raw['palace']
                    different += any(raw[k] != view[k] for k in ('age', 'palace', 'branch'))
                    total += 1
        print(f'合成四盘 {total} 行：宫支错配 {wrong}，两入口分歧 {different}')
        self.assertEqual((wrong, different, total), (0, 0, 48))

    def test_all_soul_positions(self):
        # 《全书》卷二 L12、14、183：阳男阴女顺至父母，阴男阳女逆至兄弟。
        # 用固定宫名序列作参照，不以两个入口彼此相等代替校验。
        forward_names = '父母 福德 田宅 官禄 奴仆 迁移 疾厄 财帛 子女 夫妻 兄弟 命宫'.split()
        reverse_names = '兄弟 夫妻 子女 财帛 疾厄 迁移 奴仆 官禄 田宅 福德 父母 命宫'.split()
        branches = '子丑寅卯辰巳午未申酉戌亥'
        total = 0
        for year, sex, forward in [(2000, 'male', True), (2000, 'female', False),
                                   (2001, 'male', False), (2001, 'female', True)]:
            seen = set()
            for hour in range(0, 24, 2):
                args = (f'{year}-06-15', f'{hour:02}:00', sex)
                for origin in ('adjacent', 'soul'):
                    c = z.chart(*args, limit_origin=origin)
                    seen.add(c['soul_branch'])
                    self.assertEqual((c['limit_origin'], c['limit_forward']), (origin, forward))
                    names = forward_names if forward else reverse_names
                    if origin == 'soul':
                        names = ['命宫'] + names[:-1]
                    actual = c['limits']
                    self.assertEqual([r['palace'] for r in actual], names)
                    natal = {p['name']: p for p in c['palaces']}
                    for k, r in enumerate(actual):
                        start = c['bureau_number'] + k * 10
                        offset = k + int(origin == 'adjacent')
                        idx = branches.index(c['soul_branch']) + (offset if forward else -offset)
                        self.assertEqual((r['age'], r['branch'], r['ganzhi']),
                                         (f'{start}-{start+9}', branches[idx % 12], natal[names[k]]['ganzhi']))
                        total += 1
                    self.assertEqual(deep.daxian(c, c['palaces'][::-1], c['hour_index']), (forward, actual))
            self.assertEqual(seen, set(branches))
        self.assertEqual(total, 1152)

    def test_inconsistent_saved_chart(self):
        base = z.chart(DATE, '04:00', 'male')
        for field, value in [('limit_origin', 'unknown'), ('limit_forward', False),
                             ('limits', []), ('palaces', base['palaces'][:-1])]:
            c = dict(base, **{field: value})
            with self.subTest(field=field), self.assertRaises(ValueError):
                deep.render(c, DATE, '04:00', 'male')
        c = copy.deepcopy(base)
        c['limits'][2]['palace'] = '夫妻'
        with self.assertRaises(ValueError):
            z.render(c)
        del c['limit_origin']
        with self.assertRaises(ValueError):
            deep.render(c, DATE, '04:00', 'male')
        with self.assertRaises(ValueError):
            z.chart(DATE, '04:00', 'male', limit_origin='unknown')

    def test_cli(self):
        common = ('--date', DATE, '--time', '04:00', '--gender', 'male')
        for args, row, name in [((), GOOD, '邻宫'), (('--limit-origin', 'soul'), SOUL, '命宫')]:
            for script in ['ziwei_own.py', 'deep_ziwei.py']:
                proc = run(CELL / script, *common, *args)
                self.assertEqual(proc.returncode, 0, proc.stderr)
                self.assertIn('大限起宫：' + name, proc.stdout.splitlines())
                self.assertIn(row, proc.stdout.splitlines())
                self.assertIn('底本未核', proc.stdout)
                lines = [s for s in proc.stdout.splitlines() if s.startswith(('大限起宫：', '第'))]
                self.assertEqual(len(lines), 13)
                check, info = doors.check_ziwei(HEADER + '\n'.join(lines))
                self.assertTrue(check['ok'], check)
                self.assertEqual(info['大限']['核对行数'], 12)
        for script in ['ziwei_own.py', 'deep_ziwei.py']:
            self.assertEqual(run(CELL / script, *common, '--limit-origin', 'unknown').returncode, 2)

    def test_mismatched_header(self):
        base = z.chart(DATE, '04:00', 'male')
        for args in [(DATE, '04:00', 'female'), (DATE, '06:00', 'male'), ('2001-06-15', '04:00', 'male')]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                deep.render(base, *args)


class Gate(unittest.TestCase):
    def test_wrong_natal_match(self):
        check, _ = doors.check_ziwei(HEADER + LABEL + WRONG)
        self.assertEqual(check['verdict'], 'fail', check)
        self.assertIn('田宅 癸未', ' '.join(check['issues']))

    def test_gate_cases(self):
        for line in [GOOD.replace('24-33', '23-32'), GOOD.replace('第3', '第2'),
                     GOOD.replace('第3', '第13'), GOOD.replace('第3', '第0'),
                     GOOD.replace('癸未', '壬午'), GOOD.split('｜')[0], SOUL,
                     GOOD + '\n' + WRONG, '大限起宫：命宫\n' + GOOD]:
            with self.subTest(line=line):
                check, _ = doors.check_ziwei(HEADER + LABEL + line)
                self.assertEqual(check['verdict'], 'fail', check)
                self.assertIn('大限', ' '.join(check['issues']))
        for part in [GOOD, '大限起宫：未知\n' + GOOD, '大限起宫：命宫\n' + GOOD]:
            self.assertFalse(doors.check_ziwei(HEADER + part)[0]['ok'])
        for part in ['', '小限尚未排出。', LABEL + GOOD, '大限起宫：命宫\n' + SOUL]:
            check, _ = doors.check_ziwei(HEADER + part)
            self.assertTrue(check['ok'], check)
        self.assertFalse(doors.check_ziwei(HEADER.replace('太阳', '巨门') + LABEL + GOOD)[0]['ok'])

    def test_door_cli(self):
        with tempfile.TemporaryDirectory(dir=ROOT / '_tests') as tmp:
            for row, code in [(WRONG, 1), (GOOD, 0)]:
                path = Path(tmp) / f'case{code}.md'
                path.write_text(HEADER + LABEL + row, encoding='utf8')
                p = run(ROOT / 'shared-tools' / 'door-gates.py', str(path), '--json')
                self.assertEqual(p.returncode, code, p.stdout + p.stderr)
                self.assertEqual(json.loads(p.stdout)['ok'], code == 0)

    def test_mixed_rows(self):
        for line in ['第3限：24-33 虚岁｜夫妻 戊寅', '第4限 虚岁34-43｜夫妻 戊寅',
                     '34-43 虚岁｜夫妻 戊寅']:
            with self.subTest(line=line):
                check, _ = doors.check_ziwei(HEADER + LABEL + GOOD + '\n' + line)
                self.assertEqual(check['verdict'], 'fail', check)
        self.assertTrue(doors.check_ziwei(HEADER + '第一限从哪一宫起，须先核对。')[0]['ok'])
        self.assertTrue(doors.check_ziwei(HEADER + LABEL + '第3限：24-33 虚岁｜田宅 癸未')[0]['ok'])

    def test_shipping(self):
        body = '要核对的是这十年的主题，单凭这个年龄段不能推断结婚。\n以上是解读正文。\n'
        with tempfile.TemporaryDirectory(dir=ROOT / '_tests') as tmp:
            for row, code in [(WRONG, 1), (GOOD, 0)]:
                path = Path(tmp) / f'ship{code}.md'
                path.write_text(body + HEADER + LABEL + row + '\n', encoding='utf8')
                proc = run(ROOT / 'shared-tools' / 'reading-ship.py', str(path), '--check',
                           '--log', str(Path(tmp) / 'synthetic.jsonl'), tmp=tmp)
                print(f'{row} → reading-ship exit {proc.returncode}')
                self.assertEqual(proc.returncode, code, proc.stdout + proc.stderr)
                self.assertIn('复算=24-33 虚岁｜田宅 癸未' if code else 'RESULT=PASS', proc.stdout)


if __name__ == '__main__':
    unittest.main(verbosity=2)
