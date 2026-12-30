# -*- coding: utf-8 -*-
"""deep_bazi.py —— 八字深读原型（只读底本，不改生产）。

范围：东八区钟表时；输入公历出生年月日 + 时（HH:MM）+ 性别。
输出：四柱、十神、五行力量（透明权重，非古籍）、日主强弱、格局（月令取格）、
      用神（扶抑/调候）、大运起运（阳男阴女顺排）。
每步给白话 + 出处行号（底本 = bot 27f... 的 divination-kit/corpus）。

晚子时规则（必须显式确认，不默认）：
  23:00–23:59 出生：
    --late-zi next  → 日柱按次日（晚子时换日）
    --late-zi same  → 日柱按当日（晚子时不换日）
    缺省(=ask)      → 退出码 2，提示先问清楚，不硬给。
  00:00–00:59 为早子时，按当日，无需确认（口径卡：早子时取当日）。

退出码：0 成功 / 2 信息缺失或需确认（缺时、晚子时未确认）/ 3 输入非法。

局限（如实）：五行力量权重、强弱阈值、用神取舍为自定启发式，未用古籍定则；
《穷通宝鉴》逐月调候表未核；阳男阴女顺排按算法实现，未逐字引古籍原文。
"""
import argparse
import os
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

# ---------------------------------------------------------------- 依赖装载
_HERE_DIR = os.path.dirname(os.path.abspath(__file__))
_ROOT_REL = os.path.normpath(os.path.join(_HERE_DIR, '..', '..'))
_LUNAR_CANDIDATES = [
    os.environ.get("BAZI_LUNAR_PATH", ""),
    os.path.join(_ROOT_REL, "liuyao", "engine", "vendor"),
    os.path.join(_ROOT_REL, "liuyao", "engine", "vendor", "lunar_python"),
    r"D:\dsh\home\botharness\bots\bot-27f8ac2ca45f4f2abd8850ab8e744535\memory\divination-kit\.pyenv",
]
for _p in _LUNAR_CANDIDATES:
    if _p and os.path.isdir(_p) and _p not in sys.path:
        sys.path.insert(0, _p)

try:
    from lunar_python import Solar  # noqa: E402
except Exception as exc:  # pragma: no cover
    print("缺依赖：找不到 lunar_python（%s）。请设置 BAZI_LUNAR_PATH 指向 divination-kit/.pyenv。" % exc)
    sys.exit(3)

# ---------------------------------------------------------------- 常量与出处
GAN_YANG = {"甲": 1, "丙": 1, "戊": 1, "庚": 1, "壬": 1,
            "乙": 0, "丁": 0, "己": 0, "辛": 0, "癸": 0}
WUXING = {"甲": "木", "乙": "木", "丙": "火", "丁": "火", "戊": "土", "己": "土",
          "庚": "金", "辛": "金", "壬": "水", "癸": "水"}
SHENG = {"木": "火", "火": "土", "土": "金", "金": "水", "水": "木"}      # 我生
KE = {"木": "土", "土": "水", "水": "火", "火": "金", "金": "木"}          # 我克
SHENG_WO = {v: k for k, v in SHENG.items()}
KE_WO = {v: k for k, v in KE.items()}
SHENG_ORDER = ["木", "火", "土", "金", "水"]

# 地支藏干（本气、中气、余气）
HIDDEN = {
    "子": ["癸"], "丑": ["己", "癸", "辛"], "寅": ["甲", "丙", "戊"],
    "卯": ["乙"], "辰": ["戊", "乙", "癸"], "巳": ["丙", "戊", "庚"],
    "午": ["丁", "己"], "未": ["己", "丁", "乙"], "申": ["庚", "壬", "戊"],
    "酉": ["辛"], "戌": ["戊", "辛", "丁"], "亥": ["壬", "甲"],
}
HIDDEN_W = [0.8, 0.25, 0.1]  # 本气/中气/余气；透明启发式

CITE = {
    "月令取格": ("渊海子平.txt", 56, "以日为主…后看月令中金木水火土，何者旺？"),
    "日为主": ("三命通会-殆知阁过录-20261201.txt", 339, "古法以年看子平以日看"),
    "月令天元": ("三命通会-殆知阁过录-20261201.txt", 355, "月令者天元也"),
    "中和": ("渊海子平.txt", 273, "宜得中和之气，太过与不及同"),
    "月令用神": ("渊海子平.txt", 65, "假令月令有用神，得父母力"),
    "大运看支": ("渊海子平.txt", 84, "子平之法，大运看支，岁君看干"),
    "四时节气": ("三命通会-殆知阁过录-20261201.txt", 295, "论四时节气"),
    "月令章": ("滴天髓阐微.txt", 20, "十五、月令"),
    "衰旺章": ("滴天髓阐微.txt", 22, "十七、衰旺"),
    "旺相休囚": ("滴天髓阐微.txt", 178, "凡五行旺相休囚，按四季而定之"),
}


def cite(key):
    f, ln, q = CITE[key]
    return "〔%s L%s：%s〕" % (f, ln, q)


def shishen(day_gan, other):
    """十神：以日干为我的标准推导。"""
    me, ot = WUXING[day_gan], WUXING[other]
    same = GAN_YANG[day_gan] == GAN_YANG[other]
    if ot == me:
        return "比肩" if same else "劫财"
    if SHENG[me] == ot:
        return "食神" if same else "伤官"
    if SHENG_WO[me] == ot:
        return "偏印" if same else "正印"
    if KE[me] == ot:
        return "偏财" if same else "正财"
    if KE_WO[me] == ot:
        return "偏官" if same else "正官"
    raise ValueError("十神推导失败: %s -> %s" % (day_gan, other))


def ge_name(ss):
    return {"正官": "正官格", "偏官": "七杀格", "正财": "正财格", "偏财": "偏财格",
            "食神": "食神格", "伤官": "伤官格", "正印": "正印格", "偏印": "偏印格",
            "比肩": "建禄格", "劫财": "月刃格"}[ss]


# ---------------------------------------------------------------- 校验
def validate(date_s, time_s, gender, late_zi):
    if not date_s:
        return False, "缺出生日期（年-月-日），先问清楚再排。"
    try:
        y, m, d = [int(x) for x in date_s.split("-")]
        import datetime
        datetime.date(y, m, d)
    except Exception:
        return False, "出生日期格式不对，要 YYYY-MM-DD，收到：%r" % date_s
    if not time_s:
        return False, "缺出生时辰（HH:MM）。八字四柱缺时柱不成立，先问清出生时间（或至少确认时辰范围），不硬给。"
    try:
        hh, mm = [int(x) for x in time_s.split(":")]
        assert 0 <= hh <= 23 and 0 <= mm <= 59
    except Exception:
        return False, "出生时间格式不对，要 HH:MM（24 小时制），收到：%r" % time_s
    if gender not in ("male", "female"):
        return False, "性别只接受 male / female，收到：%r" % gender
    if hh == 23 and late_zi == "ask":
        return False, ("出生在 23:00–23:59（晚子时），日柱换不换日两种口径结果不同。"
                       "先问清楚按哪种：--late-zi next（日柱按次日）或 --late-zi same（按当日），不默认。")
    return True, ""


# ---------------------------------------------------------------- 排盘
def build(date_s, time_s, gender, late_zi):
    y, m, d = [int(x) for x in date_s.split("-")]
    hh, mm = [int(x) for x in time_s.split(":")]
    solar = Solar.fromYmdHms(y, m, d, hh, mm, 0)
    lunar = solar.getLunar()
    ec = lunar.getEightChar()
    # lunar_python: sect 1 = 晚子时日柱按次日；sect 2 = 按当日
    ec.setSect(1 if late_zi == "next" else 2)
    pillars = [ec.getYear(), ec.getMonth(), ec.getDay(), ec.getTime()]
    gans = [p[0] for p in pillars]
    zhis = [p[1] for p in pillars]
    day_gan = gans[2]
    return solar, ec, pillars, gans, zhis, day_gan


def wuxing_power(gans, zhis, month_zhi):
    power = {w: 0.0 for w in SHENG_ORDER}
    detail = []
    for i, g in enumerate(gans):
        power[WUXING[g]] += 1.0
        detail.append("干%d %s→%s +1.00" % (i + 1, g, WUXING[g]))
    for i, z in enumerate(zhis):
        mult = 1.6 if i == 1 else 1.0  # 月支得令加权
        for gi, g in enumerate(HIDDEN[z]):
            w = HIDDEN_W[gi] * mult
            power[WUXING[g]] += w
            detail.append("支%d %s藏%s→%s +%.2f" % (i + 1, z, g, WUXING[g], w))
    return power, detail


def strength(day_gan, power):
    me = WUXING[day_gan]
    yin = SHENG_WO[me]
    support = power[me] + power[yin]
    total = sum(power.values())
    ratio = support / total if total else 0.0
    if ratio >= 0.55:
        lvl = "偏强"
    elif ratio <= 0.45:
        lvl = "偏弱"
    else:
        lvl = "中和"
    return ratio, lvl, support, total


def pattern(day_gan, zhis, gans):
    mz = zhis[1]
    stems = [gans[0], gans[1], gans[3]]  # 年、月、时干（不含日主）
    hidden = HIDDEN[mz]
    chosen = None
    for gi, g in enumerate(hidden):
        if g in stems:
            ss = shishen(day_gan, g)
            chosen = (ss, g, ["本气", "中气", "余气"][gi], "透干")
            break
    if chosen is None:
        g = hidden[0]
        chosen = (shishen(day_gan, g), g, "本气", "不透，取月支本气立格")
    ss, g, pos, how = chosen
    return ge_name(ss), ss, mz, g, pos, how, stems, hidden


def yongshen(day_gan, lvl, month_zhi):
    me = WUXING[day_gan]
    if lvl == "偏弱":
        base = "印（%s）生身，次取比劫（%s）帮身" % (SHENG_WO[me], me)
    elif lvl == "偏强":
        base = "官杀（%s）制身，次取食伤（%s）泄秀、财（%s）耗身" % (KE_WO[me], SHENG[me], KE[me])
    else:
        base = "中和：以月令格局所需为先，扶抑不强求（%s）" % me
    cold = month_zhi in ("亥", "子", "丑")
    hot = month_zhi in ("巳", "午", "未")
    if cold:
        tiao = "火（暖局）"
        conflict = lvl == "偏强" and "火" not in base
    elif hot:
        tiao = "水（润局）"
        conflict = lvl == "偏弱" and "水" not in base
    else:
        tiao = "不强制（非寒非热月）"
        conflict = False
    return base, tiao, cold, hot, conflict


# ---------------------------------------------------------------- 大运
def dayun(ec, gender):
    yun = ec.getYun(1 if gender == "male" else 0)
    out = {"yun": yun, "list": [], "start": ""}
    try:
        out["start"] = "%d年%d个月%d天" % (yun.getStartYear(), yun.getStartMonth(), yun.getStartDay())
    except Exception:
        pass
    try:
        out["start_solar"] = str(yun.getStartSolar().toYmd())
    except Exception:
        out["start_solar"] = ""
    try:
        days = yun.getDaYun()
        for dy in days:
            gz = dy.getGanZhi()
            if not gz:
                continue
            out["list"].append((gz, dy.getStartYear(), dy.getStartAge(), dy.getEndAge()))
    except Exception as exc:
        out["err"] = str(exc)
    return out


# ---------------------------------------------------------------- 输出
def print_report(date_s, time_s, gender, late_zi):
    solar, ec, pillars, gans, zhis, day_gan = build(date_s, time_s, gender, late_zi)
    lines = []
    P = lines.append

    P("=== 八字深读原型  %s %s  %s  晚子时=%s ===" % (date_s, time_s, gender, late_zi))
    P("公历 %s %02d:%02d（东八区钟表时，未做真太阳时校正）" % (date_s, hh_of(time_s), mm_of(time_s)))
    P("")
    P("【1 四柱】")
    P("  年柱 %s  月柱 %s  日柱 %s  时柱 %s" % tuple(pillars))
    P("  白话：四柱按节气定月、按日定日主；日干就是「我」。")
    P("  " + cite("日为主"))
    P("")

    P("【2 十神】日主 %s（%s，%s）" % (day_gan, WUXING[day_gan], "阳" if GAN_YANG[day_gan] else "阴"))
    for i, (g, z) in enumerate(zip(gans, zhis)):
        tag = ["年", "月", "日", "时"][i]
        if i == 2:
            P("  %s柱 %s%s：日主（不算十神）；地支%s藏 %s" % (
                tag, g, z, z, "、".join("%s(%s)" % (h, shishen(day_gan, h)) for h in HIDDEN[z])))
        else:
            P("  %s柱 %s%s：天干%s；地支%s藏 %s" % (
                tag, g, z, shishen(day_gan, g), z,
                "、".join("%s(%s)" % (h, shishen(day_gan, h)) for h in HIDDEN[z])))
    P("  白话：十神是「你」和其余干支的生克阴阳关系；干支透出与否决定这枚十神明显不明显。")
    P("")

    power, detail = wuxing_power(gans, zhis, zhis[1])
    P("【3 五行力量】透明权重：天干各 1.00；地支藏干 本气0.80/中气0.25/余气0.10，月支×1.60")
    for w in SHENG_ORDER:
        P("  %s %.2f" % (w, power[w]))
    P("  明细：" + "；".join(detail))
    P("  白话：这是自定的加权估分，只用来比较「我这一边」和「泄耗我这一边」的体量，**不是古籍定则**。")
    P("")

    ratio, lvl, support, total = strength(day_gan, power)
    P("【4 日主强弱】%s（日主 %s，同类+印 %.2f / 总 %.2f = %.1f%%）" % (lvl, day_gan, support, total, ratio * 100))
    P("  判据：%.0f%% 以上偏强，%.0f%% 以下偏弱，中间中和（自定阈值，未核古籍）。" % (55, 45))
    P("  " + cite("中和"))
    P("")

    gn, ss, mz, mg, pos, how, stems, hidden = pattern(day_gan, zhis, gans)
    P("【5 格局（月令取格）】%s" % gn)
    P("  月支 %s，藏 %s；月支%s %s %s（%s）。" % (
        mz, "、".join(hidden), pos, mg, how,
        "年/月/时干 %s" % "/".join(stems)))
    P("  白话：以月令为提纲，月支里有的十神又在年/月/时干透出，就以它立格；都不透则取月支本气。比肩不叫格，叫建禄；劫财叫月刃。")
    P("  " + cite("月令取格") + " " + cite("月令天元") + " " + cite("月令章"))
    P("")

    base, tiao, cold, hot, conflict = yongshen(day_gan, lvl, zhis[1])
    P("【6 用神】")
    P("  扶抑用神：%s" % base)
    P("  调候用神：%s（%s）" % (tiao, "寒月" if cold else ("热月" if hot else "非寒非热月")))
    P("  白话：扶抑看身强身弱选喜忌；调候看季节寒暖。两者若打架，口径卡要求「调候先于格局」，本脚本只标冲突不自动裁决。")
    if conflict:
        P("  ⚠ 冲突：扶抑与调候方向不一致，需人工裁决（未自动取一方）。")
    P("  " + cite("月令用神") + " " + cite("四时节气"))
    P("")

    dy = dayun(ec, gender)
    P("【7 大运】起运 %s%s；阳男阴女顺排，阴男阳女逆排（算法实现）" % (
        dy.get("start", "?"), "（交运 %s）" % dy.get("start_solar", "") if dy.get("start_solar") else ""))
    if dy.get("err"):
        P("  ⚠ 大运取值异常：%s" % dy["err"])
    for gz, sy, sa, ea in dy["list"]:
        P("  %s  %d年起  虚岁%d–%d" % (gz, sy, sa, ea))
    P("  白话：大运按出生年干阴阳、性别分顺逆；从月柱往下排，起运岁数由出生到节气的天数折算（三天折一岁，算法实现）。")
    P("  " + cite("大运看支"))
    P("")
    P("【未全验】五行权重/强弱阈值/用神取舍是自定启发式；《穷通宝鉴》逐月调候表未核；"
      "阳男阴女顺排只核到算法与底本「大运」章，未逐字引「阳男阴女」原句。")
    return "\n".join(lines), pillars, gn


def hh_of(time_s):
    return int(time_s.split(":")[0])


def mm_of(time_s):
    return int(time_s.split(":")[1])


def main(argv=None):
    ap = argparse.ArgumentParser(description="八字深读原型（东八区，只读底本）")
    ap.add_argument("--date", help="公历出生日期 YYYY-MM-DD")
    ap.add_argument("--time", help="出生时间 HH:MM（24小时制）；缺 → 退出码2")
    ap.add_argument("--gender", help="male / female")
    ap.add_argument("--late-zi", choices=["next", "same", "ask"], default="ask",
                    help="晚子时（23:00–23:59）日柱口径：next=次日，same=当日；缺省 ask 不硬给")
    ap.add_argument("--json", action="store_true", help="附打印 JSON 摘要")
    args = ap.parse_args(argv)

    ok, msg = validate(args.date, args.time, args.gender, args.late_zi)
    if not ok:
        print("NEED_INFO: " + msg)
        return 2

    import json
    report, pillars, gn = print_report(args.date, args.time, args.gender, args.late_zi)
    print(report)
    if args.json:
        print(json.dumps({"pillars": pillars, "pattern": gn}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
