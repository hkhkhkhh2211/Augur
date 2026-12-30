# -*- coding: utf-8 -*-
"""奇门·超接置闰康熙实例核对 —— 拿《奇门遁甲统宗》原文实例验干支日。

原文（置闰法）：
  康熙五十六年五月十三日丙寅交夏至，十一日甲子为夏至符头（超三日）；
  十一月二十日庚午交冬至，符头甲午（超七日）。
  康熙五十七年五月二十四日壬申交夏至，十六日甲子上元（超九日，宜置闰）；
  五月初一己酉=芒种上局，初六芒种中局，十一芒种下局；
  十六甲子改芒种闰奇上局，廿一己巳闰中，廿六甲戌闰下；
  六月初一戊寅闰奇终，六月初二己卯=夏至上局（接气）。
  康熙五十八年六月廿三立秋，甲子符头恰当日（正授），阴遁二局。

用 lunar-python 把这些农历日的干支算出来，与原文逐条核。
康熙元年=1662 → 康熙56=1717，57=1718，58=1719。
"""
import sys
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, r"D:\dsh\home\botharness\bots\bot-27f8ac2ca45f4f2abd8850ab8e744535\memory\divination-kit\.pyenv")
from lunar_python import Lunar

# (年, 农历月, 农历日, 原文干支, 说明)
CASES = [
    (1718, 5, 1,  "己酉", "芒种上局（属康熙57置闰段，非56年）"),
    (1717, 5, 11, "甲子", "夏至符头／芒种下局"),
    (1717, 5, 13, "丙寅", "交夏至节"),
    (1717, 11, 20, "庚午", "交冬至节"),
    (1718, 5, 16, "甲子", "芒种闰奇上局（原夏至上元）"),
    (1718, 5, 21, "己巳", "芒种闰奇中局"),
    (1718, 5, 24, "壬申", "交夏至节"),
    (1718, 5, 26, "甲戌", "芒种闰奇下局"),
    (1718, 6, 1,  "戊寅", "闰奇终"),
    (1718, 6, 2,  "己卯", "夏至上局（接气）"),
    (1719, 6, 23, "甲子", "立秋正授／阴遁二局"),
    (1719, 7, 9,  "庚辰", "处暑超一日"),
]

ok = bad = 0
print("=== 康熙置闰实例：农历日干支逐条核对 ===")
for y, m, d, want, note in CASES:
    lunar = Lunar.fromYmd(y, m, d)
    got = lunar.getDayInGanZhi()
    flag = "ok " if got == want else "FAIL"
    if got == want:
        ok += 1
    else:
        bad += 1
    print("  %s 康熙%d年%d月初%d = %s（原文%s）%s" %
          (flag, y - 1661, m, d, got, want, "" if got == want else "  ← 不符：" + note))

print()
print("=== 负例：故意错一天，必须抓出不符 ===")
wrong = Lunar.fromYmd(1718, 5, 17).getDayInGanZhi()  # 原文十六日甲子，改成十七日
check_neg = wrong != "甲子"
print("  %s 康熙57年五月十七=%s，原文十六=甲子，错一天被抓=%s" %
      ("ok " if check_neg else "FAIL", wrong, check_neg))
if check_neg:
    ok += 1
else:
    bad += 1

print()
print("对 %d／共 %d（含负例1）" % (ok, len(CASES) + 1))
if bad:
    print("注意：不符处可能是清代历法（置闰月）与 lunar-python 用的历法不同，须核闰月，不许硬凑。")
    for y, m, d, want, note in CASES:
        lunar = Lunar.fromYmd(y, m, d)
        if lunar.getDayInGanZhi() != want:
            print("  查：康熙%d年%d月初%d = %s ≠ %s" % (y - 1661, m, d, lunar.getDayInGanZhi(), want))


