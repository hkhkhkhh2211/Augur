"""《六壬断案》公开转录及合成稿。所有临时文件限本目录。"""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
CELL = ROOT / 'cells/六壬'
sys.path.insert(0, str(CELL))
import liuren_public as L
import 九法全库验证 as V

BOOK = ROOT / 'corpus/六壬断案.txt'
LINES = BOOK.read_text(encoding='utf-8-sig').splitlines()
PY = [sys.executable, '-B', '-X', 'utf8']


def cast(args):
    g, z, j, s = args
    tp = L.tianpan(j, s)
    return L.sanzhuan_full(g, z, j, s, tp, L.sike(g, z, tp))


def ship(mode):
    text = '''按这份图，起点在辰。再往下走，依次是卯和寅。
以上是解读正文。
【文体】六壬
只复算四课和三传。乙巳日戌将亥时。四课为卯／乙、寅／卯、辰／巳、卯／辰。遥克，三传为辰、卯、寅。'''
    if mode == 'bad':
        text = text.replace('辰、卯、寅', '卯、寅、丑')
    elif mode == 'normal':
        text = '''卸货点先留在正门。换路后又绕回原处，是我担心的那趟冤枉路。
以上是解读正文。
【文体】六壬
只复算路线。丁卯日午将子时。四课为丑／丁、未／丑、酉／卯、卯／酉。返吟，三传为卯、酉、卯。'''
    with tempfile.TemporaryDirectory(dir=ROOT / '_tests') as td:
        draft = Path(td) / 'teaching.md'
        draft.write_text(text, encoding='utf8')
        log = draft.with_suffix('.jsonl')
        env = dict(os.environ, TMP=td, TEMP=td, TMPDIR=td, PYTHONDONTWRITEBYTECODE='1')
        p = subprocess.run(PY + ['shared-tools/reading-ship.py', str(draft), '--check', '--log', str(log)],
                           cwd=ROOT, env=env, capture_output=True, encoding='utf8')
        print(p.stdout, p.stderr)
        rec = json.loads(log.read_text('utf8'))
        assert not rec['emitted'] and rec['approved'] == (p.returncode == 0)
        return p.returncode


class Recheck(unittest.TestCase):
    def test_occupied(self):
        self.assertEqual(cast('乙巳戌亥')[:3], tuple('辰卯寅'))
        self.assertIn('弹射', cast('乙巳戌亥')[3])
        self.assertEqual(cast('乙巳亥子')[:3], tuple('辰卯寅'))
        self.assertEqual(cast('癸丑亥子')[:3], tuple('子亥戌'))
        self.assertEqual(cast('戊寅卯子')[:3], tuple('申亥寅'))

    def test_all_rows(self):
        cs, n = V.read_cases(BOOK)
        self.assertEqual((len(cs), n, len({c['sourceLine'] for c in cs})), (221, 221, 221))
        self.assertEqual(sum(c['tag']=='141）' for c in cs), 2)
        selected = {c['sourceLine']: c for c in cs}
        for ln, args, expected in [(368,'庚戌亥酉','子寅辰'),(454,'庚辰午卯','寅巳申'),
                (623,'辛巳寅丑','午未申'),(1005,'甲子子戌','辰午申'),(1466,'甲申申巳','申亥寅'),
                (1487,'癸未午卯','辰未戌'),(1510,'丁酉申辰','亥卯未'),(1990,'庚辰酉午','寅巳申')]:
            c = selected[ln]
            self.assertEqual(''.join(c[k] for k in ('gan','zhi','jiang','shi')), args)
            self.assertEqual(c['want'], tuple(expected))
            self.assertEqual(cast(args)[:3], c['want'])
        self.assertEqual([c['sourceLine'] for c in cs if c.get('conflict')], [1219,1341,1392,2137])
        self.assertEqual(selected[1219]['want'], tuple('寅辰午'))
        self.assertEqual(selected[1341]['jiang'], '丑')
        self.assertEqual(selected[2137]['shi'], '午')

    def test_do_not_mask(self):
        with tempfile.TemporaryDirectory(dir=ROOT / '_tests') as td:
            p = Path(td) / 'sample.txt'
            for change, expected in [('120）','MISMATCH'),('137）','MISMATCH'),('duplicate','UNVERIFIED')]:
                fragment = '\n'.join(LINES[67:76]).replace('07）',change).replace('甲辰 陈 初','甲午 陈 初')
                if change == 'duplicate':
                    fragment = '\n'.join(LINES[67:76]) + '\n' + LINES[70]
                p.write_text(fragment, encoding='utf8')
                proc = subprocess.run(PY + [str(CELL/'九法全库验证.py'), '--corpus', str(p)],
                                      cwd=ROOT, capture_output=True, encoding='utf8')
                self.assertEqual(proc.returncode, 1 if expected == 'MISMATCH' else 2)
                self.assertEqual(json.loads(proc.stdout.splitlines()[-1])['status'], expected)

    def test_source_damage(self):
        with tempfile.TemporaryDirectory(dir=ROOT / '_tests') as td:
            p = Path(td) / 'changed.txt'
            for ln, old, new, key in [(372,'寅','申',368),(454,'应秀才','某甲',454),
                    (1010,'壬申','壬午',1005),(1990,'同日','次日',1990),(1476,'同月将日时','异时',1466)]:
                rows = LINES.copy()
                self.assertIn(old, rows[ln-1])
                rows[ln-1] = rows[ln-1].replace(old, new)
                p.write_text('\n'.join(rows), encoding='utf8')
                self.assertNotIn(key, {c['sourceLine'] for c in V.read_cases(p)[0]})

    def test_gate(self):
        for mode, expected in [('bad',1),('good',0),('normal',0)]:
            self.assertEqual(ship(mode), expected)


if __name__ == '__main__':
    if sys.argv[1:] in (['good'], ['bad'], ['normal']):
        sys.exit(ship(sys.argv[1]))
    unittest.main()
