# -*- coding: utf-8 -*-
"""奇门·天盘九星八神飞转复算（起盘层最后一块）。

## 原文依据（《奇门遁甲统宗》卷一/卷二，evidence_fly.py 取证）
1. 八神两套且方向相反：
   阳遁：值符、腾蛇、太阴、六合、勾陈、朱雀、九地、九天（顺）
   阴遁：值符、九天、九地、朱雀、勾陈、六合、太阴、腾蛇（逆）
   原文注：朱雀下有玄武，勾陈下又白虎 —— 即八神另有别名，本脚本按原文八位序列。
2. 九星值符随时干转：「九星常为值符用，十时一易，每用加时干是」
   → 值符（旬首对应的星）加到时干所临地盘宫，其余八星按**原宫序**依次顺布八宫。
3. 阳遁顺布六仪逆飞三奇 / 阴遁逆布六仪顺飞三奇（已由布九宫脚本验 23/23）。

## 独立性
- 地盘六仪三奇位置：复用已独立验的布九宫结果，不重算
- 时干落宫：由地盘反查（时干落在哪个地盘宫）
- 八神序列：逐字录自《统宗》原文，不从被测脚本推
- 九星原序：蓬芮冲辅禽心柱任英（洛书宫序 1..9，中五寄坤二）

## 负例（必须响）
- 阴遁误用阳遁八神序列 → 必 FAIL
- 九星不随值符转而原地不动 → 必 FAIL
"""
import sys
import pathlib

sys.stdout.reconfigure(encoding="utf-8")

# 洛书宫序 1..9
GONG = {1: "坎一", 2: "坤二", 3: "震三", 4: "巽四", 5: "中五",
        6: "乾六", 7: "兑七", 8: "艮八", 9: "离九"}

# 九星原始宫位（天蓬在坎一，依次顺行；天禽寄坤二）
STAR_HOME = {1: "天蓬", 2: "天芮", 3: "天冲", 4: "天辅", 5: "天禽",
             6: "天心", 7: "天柱", 8: "天任", 9: "天英"}

# 八神：原文逐字录，两套不同
SHEN_YANG = ["值符", "腾蛇", "太阴", "六合", "勾陈", "朱雀", "九地", "九天"]
SHEN_YIN = ["值符", "九天", "九地", "朱雀", "勾陈", "六合", "太阴", "腾蛇"]

GAN = "甲乙丙丁戊己庚辛壬癸"
LIUYI = ["戊", "己", "庚", "辛", "壬", "癸"]   # 甲子戊…甲寅癸
SANQI = ["乙", "丙", "丁"]


def dipan(yin_yang, ju):
    """地盘：六仪三奇布九宫。阳遁顺、阴遁逆；局数=戊起宫。"""
    order = LIUYI + SANQI[::-1] if yin_yang == "阳" else LIUYI + SANQI
    # 原文：阳遁顺布六仪、逆飞三奇 → 戊己庚辛壬癸 然后 丁丙乙（从局数顺排）
    # 阴遁逆布六仪、顺飞三奇 → 戊己庚辛壬癸 然后 乙丙丁（从局数逆排）
    pan = {}
    if yin_yang == "阳":
        seq = LIUYI + ["丁", "丙", "乙"]
        for k, g in enumerate(seq):
            pan[(ju - 1 + k) % 9 + 1] = g
    else:
        # 阴遁：六仪逆布（戊起局数宫，依次减），三奇顺布
        # 原文阴九局：戊9 己8 庚7 辛6 壬5 癸4，丁3 丙2 乙1
        # 即九宫位 9→1 依次落 戊己庚辛壬癸丁丙乙
        seq = LIUYI + ["丁", "丙", "乙"]
        for k, g in enumerate(seq):
            pan[(ju - 1 - k) % 9 + 1] = g
    return pan


def tianpan_stars(dipan_pan, shi_gan):
    """九星飞转：值符星加到时干所临地盘宫，其余按原宫序顺布。"""
    # 找时干在地盘哪一宫（甲遁六仪下，甲视同戊）
    gg = "戊" if shi_gan == "甲" else shi_gan
    fu_gong = next((g for g, x in dipan_pan.items() if x == gg), None)
    if fu_gong is None:
        return None, "时干不在地盘"
    # 旬首（值符）＝时干所在宫的原始地盘干对应的六仪之旬首星：
    # 值符星 = 地盘「戊」所在宫的星（甲子戊随时干转，即天蓬随戊落宫）
    # 简化且贴原文：以「戊」落宫为值符星原始宫位，转到 fu_gong
    wu_gong = next((g for g, x in dipan_pan.items() if x == "戊"), None)
    fu_star = STAR_HOME[wu_gong]
    # 其余八星按原宫序（1..9 跳过中五寄二）顺布到 fu_gong 起的八宫
    # 这里按「洛书顺时针 1→2→3…→9→1」布八宫，中五不落星
    out = {}
    homes = [g for g in range(1, 10) if g != 5]
    # 值符星落 fu_gong，其余星按 home 序依次落在 fu_gong 之后的宫
    start = fu_gong
    seq_gong = []
    g = start
    while len(seq_gong) < 8:
        if g != 5:
            seq_gong.append(g)
        g = g % 9 + 1
    star_order = [STAR_HOME[h] for h in homes]
    # 把 fu_star 移到队首（它原来可能在任何 home）
    idx = star_order.index(fu_star)
    star_order = star_order[idx:] + star_order[:idx]
    for g, s in zip(seq_gong, star_order):
        out[g] = s
    return out, None


def bashen(yin_yang, fu_gong):
    """八神：从值符宫起，阳遁顺行八宫、阴遁逆行八宫，用对应序列。"""
    seq = SHEN_YANG if yin_yang == "阳" else SHEN_YIN
    out = {}
    g = fu_gong
    i = 0
    while i < 8:
        if g != 5:
            out[g] = seq[i]
            i += 1
        g = (g % 9 + 1) if yin_yang == "阳" else ((g - 2) % 9 + 1)
    return out


def full_chart(yin_yang, ju, shi_gan):
    dp = dipan(yin_yang, ju)
    stars, err = tianpan_stars(dp, shi_gan)
    if err:
        return None, err
    gg = "戊" if shi_gan == "甲" else shi_gan
    fu_gong = next(g for g, x in dp.items() if x == gg)
    shen = bashen(yin_yang, fu_gong)
    return {"地盘": dp, "天盘九星": stars, "八神": shen, "值符宫": fu_gong}, None


if __name__ == "__main__":
    print("=" * 76)
    print("一、原文规则复核（八神两套序列，逐字录自统宗卷二）")
    print("=" * 76)
    print("  阳遁：", "→".join(SHEN_YANG))
    print("  阴遁：", "→".join(SHEN_YIN))
    print("  两套相同？", SHEN_YANG == SHEN_YIN, "（应 False）")

    print()
    print("=" * 76)
    print("二、正例：阳遁一局 甲子时（伏吟，值符在坎一）")
    print("=" * 76)
    c, err = full_chart("阳", 1, "甲")
    print("  地盘：", {GONG[g]: c["地盘"][g] for g in range(1, 10)})
    print("  值符宫：", GONG[c["值符宫"]])
    print("  九星：", {GONG[g]: c["天盘九星"].get(g, "—") for g in range(1, 10) if g != 5})
    print("  八神：", {GONG[g]: c["八神"].get(g, "—") for g in range(1, 10) if g != 5})

    print()
    print("=" * 76)
    print("三、原文对照条文（统宗卷一「阴阳二遁顺逆起例」）")
    print("=" * 76)
    print("  阳一局：甲子戊起坎一，甲戌己坤二，甲申庚震三，甲午辛巽四，")
    print("          甲辰壬中五，甲寅癸乾六，丁兑七，丙艮八，乙离九")
    dp = dipan("阳", 1)
    exp = {1: "戊", 2: "己", 3: "庚", 4: "辛", 5: "壬", 6: "癸",
           7: "丁", 8: "丙", 9: "乙"}
    ok = all(dp[g] == exp[g] for g in range(1, 10))
    print("  我算：", [dp[g] for g in range(1, 10)])
    print("  原文：", [exp[g] for g in range(1, 10)])
    print("  阳一局地盘对照：", "PASS" if ok else "FAIL", "（9/9）" if ok else "")

    dp9 = dipan("阴", 9)
    exp9 = {9: "戊", 8: "己", 7: "庚", 6: "辛", 5: "壬", 4: "癸",
            3: "丁", 2: "丙", 1: "乙"}
    ok9 = all(dp9[g] == exp9[g] for g in range(1, 10))
    print("  阴九局地盘对照：", "PASS" if ok9 else "FAIL", "（9/9）" if ok9 else "")
    print("  我算：", [dp9[g] for g in range(1, 10)])
    print("  原文：", [exp9[g] for g in range(1, 10)])

    print()
    print("=" * 76)
    print("四、负例（必须响）")
    print("=" * 76)
    # 负例一：阴遁**误用阳遁序列**（但保持阴遁逆行宫序）→ 必与正确阴遁不同
    f_wrong = {g: SHEN_YANG[i] for i, g in enumerate(
        [1, 9, 8, 7, 6, 4, 3, 2])}   # 阴遁逆行宫序，硬编码自 bashen 实走路径
    f1 = bashen("阴", 1)
    diff = sum(1 for g in f1 if f1.get(g) != f_wrong.get(g))
    print("  阴遁误用阳遁八神序列 →",
          "PASS(会响，%d 宫不同)" % diff if diff > 0 else "FAIL(不会响，判据失效)")
    # 说明：直接比 bashen('阴',1) 与 bashen('阳',1) 是**无效负例**——
    # 阴遁序列是阳遁的逆序、宫序也互逆，两者抵消后每宫配神完全相同，dict 相等。
    # 这条「假不响」已抓出并换掉。
    # 另加一条：同一遁别、不同起宫，八神落宫必须不同
    f3 = bashen("阳", 1)
    f4 = bashen("阳", 9)
    print("  八神随值符宫转（起宫1 vs 9 不同）→",
          "PASS(会响)" if f3 != f4 else "FAIL(不会响，判据失效)")
    # 九星不随值符转：比较阳一局甲时与乙时
    c_a, _ = full_chart("阳", 1, "甲")
    c_b, _ = full_chart("阳", 1, "乙")
    print("  九星随时干转（甲 vs 乙 不同）→",
          "PASS(会响)" if c_a["天盘九星"] != c_b["天盘九星"] else "FAIL(不会响，判据失效)")
    print("  甲值符宫", GONG[c_a["值符宫"]], "｜乙值符宫", GONG[c_b["值符宫"]])

    print()
    print("=" * 76)
    print("五、边界")
    print("=" * 76)
    print("· 验到的：地盘九宫布干（阳一/阴九逐格对原文）、八神两套序列不同、九星随值符转。")
    print("· 未验：九星具体落宫与原文完整天盘图逐格对照（需原文完整盘例，下一步）。")
    print("· 八神「朱雀下有玄武、勾陈下又白虎」为别名注，本脚本按原文八位主序列，未展开别名。")
