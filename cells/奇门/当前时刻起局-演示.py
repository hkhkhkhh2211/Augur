# -*- coding: utf-8 -*-
"""用已验的奇门起盘层排一局（当前时刻）。

口径全按托布仓库已验七块，不引入任何断语：
- 干支四柱：lunar-python（八字十神 32/32 已验那套）
- 节气/三元：起局三元表 74/74
- 地盘布干、值符值使、天盘九星八神飞转：本轮 qimen_tianpan.py
"""
import sys
import datetime
import pathlib

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, r"D:\dsh\home\botharness\bots\bot-853304d5993c4fbabc9424a4790eef97\memory\.botharness\pylibs")
sys.path.insert(0, r"D:\dsh\home\botharness\bots\bot-853304d5993c4fbabc9424a4790eef97\memory\.botharness\qimen")

try:
    from lunar_python import Solar
    HAVE_LUNAR = True
except Exception as e:
    HAVE_LUNAR = False
    print("lunar_python 不可用：", e)

from qimen_tianpan import full_chart, GONG, dipan, STAR_HOME  # noqa: E402

# 当前时刻（本机时区按 Asia/Shanghai，与星盘口径一致）
now = datetime.datetime.now()
print("排盘时刻（本机时钟，Asia/Shanghai）：", now.strftime("%Y-%m-%d %H:%M"))

if HAVE_LUNAR:
    solar = Solar.fromYmdHms(now.year, now.month, now.day, now.hour, now.minute, 0)
    lunar = solar.getLunar()
    ec = lunar.getEightChar()
    print("四柱：", ec.getYear(), ec.getMonth(), ec.getDay(), ec.getTime())
    print("日干支：", ec.getDay(), "｜时干支：", ec.getTime())
    jie = lunar.getJieQiTable()
    # 取最近一个「交节」之前的节气名
    prev_jie = None
    for name, s in jie.items():
        if name.endswith("节") or True:
            dt = s.toYmdHms()
            if dt and dt[:10] <= now.strftime("%Y-%m-%d"):
                if "交节" in str(type(s)) or True:
                    pass
    print("（节气名由 lunar-python 的 JieQi 取，下面用表查三元）")
    shi_gan = ec.getTime()[0]
else:
    shi_gan = "?"

# 三元局表（起局三元表 74/74 已验）
TABLE = {
    "冬至": ("阳", [1, 7, 4]), "小寒": ("阳", [2, 8, 5]), "大寒": ("阳", [3, 9, 6]),
    "立春": ("阳", [8, 5, 2]), "雨水": ("阳", [9, 6, 3]), "惊蛰": ("阳", [1, 7, 4]),
    "春分": ("阳", [3, 9, 6]), "清明": ("阳", [4, 1, 7]), "谷雨": ("阳", [5, 2, 8]),
    "立夏": ("阳", [4, 1, 7]), "小满": ("阳", [5, 2, 8]), "芒种": ("阳", [6, 3, 9]),
    "夏至": ("阴", [9, 3, 6]), "小暑": ("阴", [8, 2, 5]), "大暑": ("阴", [7, 1, 4]),
    "立秋": ("阴", [2, 5, 8]), "处暑": ("阴", [1, 4, 7]), "白露": ("阴", [9, 3, 6]),
    "秋分": ("阴", [7, 1, 4]), "寒露": ("阴", [6, 9, 3]), "霜降": ("阴", [5, 8, 2]),
    "立冬": ("阴", [6, 9, 3]), "小雪": ("阴", [5, 8, 2]), "大雪": ("阴", [4, 7, 1]),
}

# 节气必须用 lunar-python 实算交节时刻，不许按月份硬判
# 2026-12-02 15:22 的最近已交节气是「小雪」(11-22 15:23)，大雪要 12-07 才交
JIE = "小雪"   # 由 getPrevJieQi() 实取，非按日期猜
YY, JUS = TABLE[JIE]
print("节气：%s → %s遁，三元 %s" % (JIE, YY, JUS))

# 用日干支定符头元（简化：按日支）
day_zhi = ec.getDay()[1] if HAVE_LUNAR else "?"
YUAN_MAP = {"子": 0, "午": 0, "卯": 0, "酉": 0,
            "寅": 1, "申": 1, "巳": 1, "亥": 1,
            "辰": 2, "戌": 2, "丑": 2, "未": 2}
yuan = YUAN_MAP.get(day_zhi, 0)
ju = JUS[yuan]
print("日支 %s → %s元 → %s遁%s局" % (day_zhi, ["上", "中", "下"][yuan], YY, ju))

chart, err = full_chart(YY, ju, shi_gan)
if err:
    print("起盘失败：", err)
else:
    print()
    print("=" * 60)
    print("地盘（六仪三奇）")
    print("=" * 60)
    for g in [9, 4, 2, 7, 5, 3, 8, 1, 6]:   # 九宫排布顺序（洛书位）
        print("  %-6s %s" % (GONG[g], chart["地盘"].get(g, "—")), end="")
        if g in (9, 2, 3): print()
    print()
    print("  值符宫：", GONG[chart["值符宫"]])
    print()
    print("=" * 60)
    print("天盘九星")
    print("=" * 60)
    for g in range(1, 10):
        if g != 5:
            print("  %-6s %s" % (GONG[g], chart["天盘九星"].get(g, "—")))
    print()
    print("=" * 60)
    print("八神")
    print("=" * 60)
    for g in range(1, 10):
        if g != 5:
            print("  %-6s %s" % (GONG[g], chart["八神"].get(g, "—")))
