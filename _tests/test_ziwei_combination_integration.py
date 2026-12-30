"""深度紫微组合接入的合成盘测试；只验证盘面事实输出，不验证预测。"""
import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
MOD_PATH = ROOT / 'cells' / '紫微' / 'deep_ziwei.py'
SPEC = importlib.util.spec_from_file_location('deep_ziwei_combination_test', MOD_PATH)
deep = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(deep)


def palace(name, stars):
    return {'name': name, 'stars': list(stars)}


class CombinationIntegration(unittest.TestCase):
    def test_direct_same_palace_match_and_pending(self):
        palaces = [
            palace('夫妻', ['武曲[禄]']),
            palace('财帛', ['天机', '巨门']),
            palace('迁移', ['紫微']),
        ]
        lines = deep.combination_lines(palaces, {
            '左辅': ('迁移', '甲申', '申'),
        })
        joined = '\n'.join(lines)
        self.assertIn('Z03｜夫妻｜盘面满足', joined)
        self.assertIn('Z05｜财帛｜盘面满足', joined)
        self.assertIn('Z08｜迁移｜盘面满足', joined)
        self.assertIn('Z01｜待核｜缺庙旺亮度', joined)
        self.assertIn('Z09｜待核｜火铃空劫尚未排入', joined)

    def test_missing_fact_does_not_match(self):
        lines = deep.combination_lines([
            palace('夫妻', ['武曲']),
            palace('财帛', ['天机']),
            palace('迁移', ['紫微']),
        ], {})
        joined = '\n'.join(lines)
        self.assertIn('Z03｜夫妻｜未满足直接核对条件', joined)
        self.assertIn('Z05｜财帛｜未满足直接核对条件', joined)
        self.assertNotIn('Z03｜夫妻｜盘面满足', joined)
        self.assertNotIn('Z05｜财帛｜盘面满足', joined)

    def test_support_is_rule_specific_and_local(self):
        cases = [
            ('Z03', '夫妻', ['武曲[忌]'], {}, False),
            ('Z03', '夫妻', ['武曲[科]'], {}, True),
            ('Z05', '财帛', ['天机'], {'巨门': ('迁移','甲申','申')}, False),
            ('Z07', '财帛', ['武曲[科]', '天相'], {}, False),
            ('Z07', '财帛', ['武曲[权]', '天相'], {}, True),
            ('Z07', '财帛', ['武曲', '天相'], {'天魁': ('财帛','甲申','申')}, True),
            ('Z07', '财帛', ['武曲', '天相'], {'天魁': ('命宫','甲申','申')}, False),
            ('Z08', '迁移', ['紫微[权]'], {'右弼': ('夫妻','甲申','申')}, False),
            ('Z08', '迁移', ['紫微'], {'右弼': ('迁移','甲申','申')}, True),
        ]
        for ident, name, stars, aux, expected in cases:
            with self.subTest(ident=ident, stars=stars, aux=aux):
                lines = deep.combination_lines([palace(name, stars)], aux)
                self.assertEqual(any(s.startswith(f'{ident}｜{name}｜盘面满足') for s in lines), expected)
                self.assertEqual(sum('｜待核｜' in s for s in lines), 8)

    def test_real_render_contains_section_and_boundary(self):
        c = deep.ziwei_own.chart('2000-06-15', '04:00', 'male')
        text = deep.render(c, '2000-06-15', '04:00', 'male')
        self.assertIn('-- 六、组合核对（只核盘面事实） --', text)
        self.assertIn('组合编号对应《紫微断法层-组合表》', text)
        self.assertIn('不代表传统事象必然发生', text)


if __name__ == '__main__':
    unittest.main()
