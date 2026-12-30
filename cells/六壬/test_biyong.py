"""Public examples only. Run with python -B -X utf8 test_biyong.py."""
import unittest
from unittest.mock import patch
import liuren_public as lr


def cast(gan, zhi, jiang, shi):
    tp = lr.tianpan(jiang, shi)
    return lr.sanzhuan_full(gan, zhi, jiang, shi, tp, lr.sike(gan, zhi, tp))


class BiyongTests(unittest.TestCase):
    def test_distinct_candidates(self):
        # 《六壬断案》L424–429、759–764、2225–2230，后两例为同一课式。
        for label, args, expected in [('43','甲寅未寅','子巳戌'),('75','壬辰丑午','午丑申'),
                                      ('214','壬辰酉寅','午丑申')]:
            with self.subTest(case=label):
                got = cast(*args)
                self.assertEqual(got[:3], tuple(expected))
                self.assertIn('比用', got[3])

    def test_unique_upper_must_not_reach_shehai(self):
        with patch.object(lr, 'shehai', side_effect=AssertionError('重复上神被视为多个候选')):
            self.assertEqual(cast(*'壬辰丑午')[:3], tuple('午丑申'))

    def test_genuinely_different_candidates(self):
        # 《六壬断案》L377–382，酉属仲而丑属季，取午。无复等取用依据时仍须停。
        with patch.object(lr, 'shehai', wraps=lr.shehai) as sh:
            g = cast(*'癸酉巳申')
            self.assertEqual(sh.call_count, 1)
            self.assertEqual({x[0] for x in sh.call_args.args[0]}, {'戌','午'})
            self.assertEqual(g[:3], tuple('午卯子'))
            self.assertIn('仲', g[3])

    def test_equal_depth(self):
        # 《六壬大全》L3713–3717、3733。戊辰午将亥时，俱孟取干上子。
        self.assertEqual(cast(*'戊辰午亥')[:3], tuple('子未寅'))
        self.assertEqual(cast(*'辛巳未子')[:3], tuple('未寅酉'))
        tp = lr.tianpan('午', '亥')
        sk = lr.sike('戊', '辰', tp)
        tie = [sk[0], sk[3]]
        for rows in (tie, tie[::-1]):
            self.assertIsNone(lr.shehai(rows, tp)[0])
            self.assertEqual(lr.shehai(rows, tp, '戊', sk)[0][1], '子')
            # 辰上亥不在候选内，不许回流。
            self.assertIsNone(lr.shehai(rows, tp, '己', sk)[0])

    def test_keep_only_matching_when_several_remain(self):
        # 《六壬断案》L770、1808、2319；《六壬直指御定》L1774–1777、802–806。
        for args, remain, expected in [('庚辰子巳','午戌','午丑申'), ('庚辰亥辰','午戌','午丑申'),
                                       ('辛未酉寅','巳酉','酉辰亥')]:
            with self.subTest(args=args), patch.object(lr, 'shehai', wraps=lr.shehai) as sh:
                got = cast(*args)
                self.assertEqual(sh.call_count, 1)
                self.assertEqual({x[0] for x in sh.call_args.args[0]}, set(remain))
                self.assertEqual(got[:3], tuple(expected))

    def test_previous_jinglan_fix(self):
        self.assertEqual(cast(*'辛丑亥巳')[:3], tuple('亥未辰'))
        self.assertNotEqual(cast(*'辛丑亥巳')[:3], tuple('亥辰未'))

    def test_candidates_in_all_charts(self):
        tested = occupied = 0
        for i in range(60):
            gan,zhi = lr.GAN[i%10], lr.ZHI[i%12]
            for off in range(1,12):
                jiang,shi = lr.ZHI[off], '子'
                tp = lr.tianpan(jiang,shi)
                sk = lr.sike(gan,zhi,tp)
                choices = {u for u,d,_ in sk if lr._ke(d,u)} or {u for u,d,_ in sk if lr._ke(u,d)}
                matching = {u for u in choices if lr.ZHI.index(u)%2 == i%2}
                if len(matching)==1:
                    tested += 1
                    with self.subTest(day=gan+zhi, offset=off):
                        got = cast(gan,zhi,jiang,shi)
                        # 《断案》L75 明载干先据位；保留《直指》L4438–4442 的常规候选作对照。
                        if (gan+zhi, off) == ('乙巳', 11):
                            occupied += 1
                            self.assertEqual(matching, {'卯'})
                            self.assertEqual([(u,d) for u,d,_ in sk],
                                             [('卯','乙'),('寅','卯'),('辰','巳'),('卯','辰')])
                            self.assertEqual(got[:3], tuple('辰卯寅'))
                            self.assertIn('遥克', got[3])
                        else:
                            self.assertIn(got[0],matching)
        self.assertEqual(occupied,1)
        self.assertGreater(tested,0)


if __name__=='__main__':
    unittest.main(verbosity=2)
