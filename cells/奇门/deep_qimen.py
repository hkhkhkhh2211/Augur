# -*- coding: utf-8 -*-
"""deep_qimen.py —— 奇门完整起局（节气+元+时干支 → 阴阳遁/局/地盘/值符值使/天盘九星/八门/白话格局）

口径与出处（《奇门遁甲统宗》，memory/divination-kit/corpus/奇门遁甲统宗.txt）：
  L170-177 三元表：冬至(1,7,4)…同 door-gates.py check_qimen（不接超接置闰）
  L235 阳遁顺布六仪逆布三奇；L237 阴遁逆布六仪顺布三奇
  L227 九星本位：坎一天蓬…中五天禽…离九天英；天禽俱寄坤宫
  L250 以旬首取符使：地盘旬首所临之宫，其星为值符，其门为值使
  L252 值符加时干法：用时之干临地盘何宫，天盘值符加于此宫
  L255 值使加时支法：即从旬首宫起，阳顺阴逆数至时支（值使随时支）
  L220-221 九星吉凶；L139-141 八门所宜（白话格局引）
寄宫规则：中五寄坤二（L227 明载；L215「中宫寄坤宫也」）。
  - 值符/值使起始宫落中五 → 按坤二处理并在输出标注「寄坤二」
  - 时干落中五（值符目标宫）→ 同样寄坤二
GATE=NA：节气不在三元表、时干支非法、时干不在地盘 → 输出 GATE=NA，exit 2，不硬给。
"""
import argparse
import datetime
import sys

sys.stdout.reconfigure(encoding="utf-8")

GAN = "甲乙丙丁戊己庚辛壬癸"
ZHI = "子丑寅卯辰巳午未申酉戌亥"
SAN_YUAN = {
    "冬至": (1, 7, 4), "小寒": (2, 8, 5), "大寒": (3, 9, 6), "立春": (8, 5, 2),
    "雨水": (9, 6, 3), "惊蛰": (1, 7, 4), "春分": (3, 9, 6), "清明": (4, 1, 7),
    "谷雨": (5, 2, 8), "立夏": (4, 1, 7), "小满": (5, 2, 8), "芒种": (6, 3, 9),
    "夏至": (9, 3, 6), "小暑": (8, 2, 5), "大暑": (7, 1, 4), "立秋": (2, 5, 8),
    "处暑": (1, 4, 7), "白露": (9, 3, 6), "秋分": (7, 1, 4), "寒露": (6, 9, 3),
    "霜降": (5, 8, 2), "立冬": (6, 9, 3), "小雪": (5, 8, 2), "大雪": (4, 7, 1),
}
YANG_JIE = ["冬至", "小寒", "大寒", "立春", "雨水", "惊蛰", "春分", "清明",
            "谷雨", "立夏", "小满", "芒种"]
# 近似交节月日（不接超接置闰，仅 --auto 粗算元用）
JIE_DATE = {"小寒": (1, 6), "立春": (2, 4), "惊蛰": (3, 6), "清明": (4, 5),
            "立夏": (5, 6), "芒种": (6, 6), "小暑": (7, 7), "立秋": (8, 8),
            "白露": (9, 8), "寒露": (10, 8), "立冬": (11, 7), "大雪": (12, 7),
            "冬至": (12, 22)}
SEQ = ["戊", "己", "庚", "辛", "壬", "癸", "丁", "丙", "乙"]
XUN_YI = {"子": "戊", "戌": "己", "申": "庚", "午": "辛", "辰": "壬", "寅": "癸"}
PALACE_NAME = {1: "坎一", 2: "坤二", 3: "震三", 4: "巽四", 5: "中五",
               6: "乾六", 7: "兑七", 8: "艮八", 9: "离九"}
STAR_HOME = {1: "天蓬", 2: "天芮", 3: "天冲", 4: "天辅", 5: "天禽",
             6: "天心", 7: "天柱", 8: "天任", 9: "天英"}
DOOR_HOME = {1: "休门", 2: "死门", 3: "伤门", 4: "杜门", 6: "开门",
             7: "惊门", 8: "生门", 9: "景门"}
# 八门绕宫序（洛书环）：休1 生8 伤3 杜4 景9 死2 惊7 开6
DOOR_RING = [1, 8, 3, 4, 9, 2, 7, 6]
STAR_RING = [1, 8, 3, 4, 9, 2, 7, 6]  # 转盘九星环序：蓬任冲辅英芮柱心
DOOR_MEAN = {"休门": "休养、见贵、婚姻", "生门": "求财、经营、生发",
             "伤门": "争讼、捕猎、伤伐", "杜门": "闭塞、藏遁、保密",
             "景门": "文书、信息、声势", "死门": "吊丧、终结、不动",
             "惊门": "惊扰、口舌、词讼", "开门": "开创、远行、官事"}
STAR_MEAN = {"天蓬": "险谲、盗窃、大水", "天芮": "疾病、师徒、旧疾",
             "天冲": "威猛、武事、急动", "天辅": "文教、恩泽、辅佐",
             "天禽": "中正、田土、持重", "天心": "医药、谋略、贵人",
             "天柱": "破坏、口舌、阻滞", "天任": "任重、田土、信实",
             "天英": "火光、文采、躁烈"}


def layout(yang, ju):
    """地盘九宫：阳遁戊起局数宫顺布 SEQ，阴遁逆布。"""
    pos, g, d = {}, ju, (1 if yang else -1)
    for gan in SEQ:
        pos[g] = gan
        g = ((g - 1 + d) % 9) + 1
    return pos


def jizhong(g):
    """中五寄坤二，返回 (落宫, 是否寄宫)。"""
    return (2, True) if g == 5 else (g, False)


def step_from(start, delta, n):
    """九宫顺逆 n 步（含中五，与 door-gates 一致）。"""
    return ((start - 1 + delta * n) % 9) + 1


def rotate_ring(ring, home_g, target_g, delta, items):
    """把 items 按本位 home_g 对齐到 target_g，沿 ring 顺/逆布。"""
    hi, ti = ring.index(home_g), ring.index(target_g)
    out = {}
    for h, it in enumerate(items):  # items 按 ring 顺序排列，h 即本位环位
        ti_k = (ti + (h - hi) * delta) % 8  # delta=+1 顺 ring，-1 逆
        out[ring[ti_k]] = it
    return out


def parse_hour(hour):
    if len(hour) < 2 or hour[0] not in GAN or hour[1] not in ZHI:
        return None
    return hour[0], hour[1]


def ju_of(jie, yuan):
    if jie not in SAN_YUAN:
        return None
    yang = jie in YANG_JIE
    return yang, SAN_YUAN[jie][{"上": 0, "中": 1, "下": 2}[yuan]]


def auto_yuan(now):
    """按当前时间粗算节气与元（近似交节 + 甲己符头五日一元，不接超接置闰）。"""
    candidates = []
    for name, (m, d) in JIE_DATE.items():
        dt = datetime.date(now.year, m, d)
        if dt > now.date():
            dt = datetime.date(now.year - 1, m, d)
        candidates.append((dt, name))
    dt, jie = max(candidates)
    days = (now.date() - dt).days
    yuan = "上" if (days % 15) < 5 else ("中" if (days % 15) < 10 else "下")
    return jie, yuan


def auto_hour(now):
    """按当前时间起时干支（2000-01-07 作甲子日锚点）。"""
    anchor = datetime.date(2000, 1, 7)
    d_idx = (now.date() - anchor).days % 60
    day_gan = GAN[d_idx % 10]
    branch = ZHI[((now.hour + 1) // 2) % 12]  # 23:00 起子时
    start_gan = {"甲": "甲", "己": "甲", "乙": "丙", "庚": "丙", "丙": "戊",
                 "辛": "戊", "丁": "庚", "壬": "庚", "戊": "壬", "癸": "壬"}[day_gan]
    h_idx = ZHI.index(branch)
    h_gan = GAN[(GAN.index(start_gan) + h_idx) % 10]
    return h_gan + branch


def compute(jie, yuan, hour, now=None):
    if now is not None and jie is None:
        jie, yuan = auto_yuan(now)
        hour = hour or auto_hour(now)
    if jie is None or yuan is None:
        return None, "缺少节气或元"
    if jie not in SAN_YUAN:
        return None, "节气「%s」不在三元表内（不硬给）" % jie
    if yuan not in ("上", "中", "下"):
        return None, "元「%s」非法" % yuan
    parsed = parse_hour(hour or "")
    if not parsed:
        return None, "时干支「%s」非法" % hour
    hgan, hzhi = parsed
    yang, ju = ju_of(jie, yuan)
    pos = layout(yang, ju)
    yi_pos = {v: k for k, v in pos.items()}
    # 旬首：时干溯至本旬甲首
    stem_i, branch_i = GAN.index(hgan), ZHI.index(hzhi)
    xun_b = ZHI[(branch_i - stem_i) % 12]
    xun_yi = XUN_YI[xun_b]
    if xun_yi not in yi_pos:
        return None, "推不出旬首六仪"
    xun_palace = yi_pos[xun_yi]
    # 值符星：旬首宫本位星；中五 → 天禽寄坤二
    fu_home = xun_palace
    fu_star = STAR_HOME[fu_home]
    start_g, fu_jizhong = jizhong(xun_palace)
    if fu_jizhong:
        fu_star = STAR_HOME[2]  # 坤二本位天芮；天禽与天芮同宫，值符星记「天禽(寄坤二)」
        fu_star_label = "天禽（寄坤二，与天芮同宫）"
    else:
        fu_star_label = fu_star
    # 值使门：旬首宫本位门；中五 → 寄坤二取死门
    shi_door = DOOR_HOME.get(start_g)
    if shi_door is None:
        return None, "值使起始宫无八门"
    shi_jizhong = fu_jizhong
    # 值符落宫：时干所临地盘宫（甲用旬首仪）；中五寄坤二
    target_stem = xun_yi if hgan == "甲" else hgan
    if target_stem not in yi_pos:
        return None, "时干「%s」不在地盘" % target_stem
    fu_raw = yi_pos[target_stem]
    fu_palace, fu_target_jizhong = jizhong(fu_raw)
    # 天盘九星：值符星加时干宫，余星顺(阳)/逆(阴)转
    delta = 1 if yang else -1
    stars_home = {s: p for p, s in STAR_HOME.items() if p != 5}
    # 值符本位取 fu_star 对应宫（寄坤时取坤二）
    fu_star_home = 2 if fu_jizhong else fu_home
    star_items = [STAR_HOME[g] for g in STAR_RING]
    tian_stars = rotate_ring(STAR_RING, fu_star_home, fu_palace, delta, star_items)
    if fu_jizhong:
        tian_stars[fu_palace] = "天禽/天芮"
    # 八门：值使落宫 = 从旬首宫起顺/逆数至时支（旬内步数）
    shi_step = (ZHI.index(hzhi) - ZHI.index(xun_b)) % 12
    shi_palace = step_from(start_g, delta, shi_step)
    # 九宫计步保留原落宫供对账，只有排八门时才把中五映到坤二。
    door_target, shi_target_jizhong = jizhong(shi_palace)
    door_items = [DOOR_HOME[g] for g in DOOR_RING]
    tian_doors = rotate_ring(DOOR_RING, start_g, door_target, delta, door_items)
    return {
        "节气": jie, "元": yuan, "阴阳遁": "阳" if yang else "阴", "局": ju,
        "时干支": hour, "旬首": xun_b + xun_yi,
        "地盘": pos, "值符星": fu_star_label, "值符落宫": fu_palace,
        "值符落中五": False, "值符寄宫": (("中五寄坤二" if fu_jizhong else "")
                                   + ("、时干落中五寄坤二" if fu_target_jizhong else "")).strip("、"),
        "值使门": shi_door, "值使落宫": shi_palace,
        "值使寄宫": "、".join(filter(None, ("中五寄坤二" if shi_jizhong else "",
                                      "值使落中五寄坤二" if shi_target_jizhong else ""))),
        "天盘九星": tian_stars, "八门": tian_doors,
    }, None


def render(r, out):
    w = out.write
    w("=== 奇门起局 ===\n")
    w("%s%s元 %s遁%d局 时=%s 旬首=%s\n" % (r["节气"], r["元"], r["阴阳遁"], r["局"],
                                    r["时干支"], r["旬首"]))
    w("值符：%s 落 %s%s\n" % (r["值符星"], PALACE_NAME[r["值符落宫"]],
                           "（起始宫中五寄坤二）" if r["值符寄宫"] else ""))
    shi_note = r["值使寄宫"].removeprefix("中五寄坤二")
    if r["值使寄宫"].startswith("中五寄坤二"):
        shi_note = "起始宫中五寄坤二" + shi_note
    w("值使：%s 落 %s%s\n" % (r["值使门"], PALACE_NAME[r["值使落宫"]],
                           "（%s）" % shi_note if shi_note else ""))
    w("寄宫规则：中五寄坤二（统宗L227/L215）；本局处理=%s\n"
      % (r["值符寄宫"] or "无落中五，不触发"))
    w("\n九宫表（宫位 | 地盘干 | 天盘星 | 八门）：\n")
    order = [(4,), (9,), (2,), (3,), (5,), (7,), (8,), (1,), (6,)]
    row = [p[0] for p in order]
    for p in row:
        w("  %-4s | %s | %-8s | %s\n" % (
            PALACE_NAME[p], r["地盘"].get(p, "·"),
            r["天盘九星"].get(p, "—" if p == 5 else "?"),
            r["八门"].get(p, "—" if p == 5 else "?")))
    fu_g = r["值符落宫"]
    shi_g, target_center = jizhong(r["值使落宫"])
    if target_center:
        w("  九宫计步到中五，排八门时寄坤二（本仓采用统宗L215通则）。\n")
    w("\n【格局→人事 白话】（口径：只讲本盘星门落宫取象，不替人下吉凶）\n")
    star = r["值符星"].partition("（")[0]
    w("  值符星 %s 落 %s：%s。星取象据统宗L220-221、L299起各星所主。\n"
      % (r["值符星"], PALACE_NAME[fu_g], STAR_MEAN[star]))
    w("  值使门 %s 落 %s：%s。八门所宜据统宗L139-141。\n"
      % (r["值使门"], PALACE_NAME[shi_g], DOOR_MEAN[r["值使门"]]))
    relation = ("同落%s" % PALACE_NAME[fu_g] if fu_g == shi_g else
                "分别落在%s和%s" % (PALACE_NAME[fu_g], PALACE_NAME[shi_g]))
    w("  白话：%s和%s%s。未指定所问，以上只列传统象义。\n"
      % (star, r["值使门"], relation))
    w("  例如问远行，按《奇门法窍》L1190可另看开门。此局开门在%s。\n"
      % PALACE_NAME[next(g for g, door in r["八门"].items() if door == "开门")])
    if r["值符寄宫"] or r["值使寄宫"]:
        w("  中五不单列在八门环上。天禽本位中五，本法寄坤二（统宗L227）。\n")
    w("  出处：三元表=起局三元表-复算.py（四书互校）；值符值使法=统宗L250/L252/L255；"
      "天盘九星随值符转=L54；八门随值使转=L54/L255。\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--jie", default=None)
    ap.add_argument("--yuan", default=None, choices=[None, "上", "中", "下"])
    ap.add_argument("--hour", default=None)
    ap.add_argument("--auto", action="store_true")
    ap.add_argument("--now", default=None, help="ISO datetime, for --auto")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    now = datetime.datetime.fromisoformat(a.now) if a.now else (datetime.datetime.now() if a.auto else None)
    r, err = compute(a.jie, a.yuan, a.hour, now)
    out = open(a.out, "w", encoding="utf-8") if a.out else sys.stdout
    try:
        if err:
            out.write("GATE=NA\n原因：%s\n" % err)
            return 2
        render(r, out)
        return 0
    finally:
        if a.out:
            out.close()


if __name__ == "__main__":
    sys.exit(main())
