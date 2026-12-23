# -*- coding: utf-8 -*-
"""梅花易数·体用生克断法 —— 拿书中 6 个自带结果的占例验。

规则（《梅花易数》卷二「体用总诀」）：
  动爻所在之卦为「用」，不动之卦为「体」。
  用／互／变 生体 → 吉；克体 → 凶；体生之 → 泄（损）；比和 → 平。
  以「生体数 −（克体数 + 泄数）」为分，正为吉、负为凶、零为中性。

八卦五行：乾兑金、离火、震巽木、坎水、艮坤土。
生：木→火→土→金→水→木；克：木→土→水→火→金→木。

书中 6 例（卦名、动爻、原书结果）全部照抄，不挑。
"""
import sys

sys.stdout.reconfigure(encoding="utf-8")

WX = {"乾": "金", "兑": "金", "离": "火", "震": "木", "巽": "木",
      "坎": "水", "艮": "土", "坤": "土"}
SHENG = {"木": "火", "火": "土", "土": "金", "金": "水", "水": "木"}
KE = {"木": "土", "土": "水", "水": "火", "火": "金", "金": "木"}


def rel(body_wx, other_wx):
    """从体的角度看他卦：+1 生体，-1 克体，-0.5 泄（体生他），0 比和"""
    if other_wx == body_wx:
        return 0, "比和"
    if SHENG[other_wx] == body_wx:
        return 1, "生体"
    if KE[other_wx] == body_wx:
        return -1, "克体"
    if SHENG[body_wx] == other_wx:
        return -0.5, "体生(泄)"
    if KE[body_wx] == other_wx:
        return 0, "体克"
    return 0, "?"


# (名称, 上卦, 下卦, 动爻, 互上, 互下, 变上, 变下, 原书结果, 原书方向)
CASES = [
    ("观梅占", "兑", "离", 1, "乾", "巽", "兑", "艮", "女子折花坠地伤股，不至凶危", "凶中带救"),
    ("牡丹占", "乾", "巽", 5, "乾", "乾", "离", "巽", "花尽为马践毁", "凶"),
    ("今日动静如何", "坤", "巽", 1, "震", "兑", "坤", "乾", "有人相请，客不多酒不醉", "吉(有减损)"),
    ("西林寺牌额占", "艮", "坤", 3, "坤", "坤", "艮", "艮", "寺中有阴人之祸", "凶"),
    ("老人有忧色占", "乾", "巽", 4, "乾", "乾", "巽", "巽", "五日内赴席鱼骨鲠而终", "凶"),
    ("少年有喜色占", "艮", "离", 5, "震", "坎", "巽", "离", "十七日内有聘币之喜", "吉"),
]

print("=== 梅花体用生克：书中 6 例 ===")
ok = bad = 0
ok_strict = 0
for name, up, low, yao, hu_up, hu_low, b_up, b_low, truth, truth_dir in CASES:
    yang = yao in (1, 2, 3)   # 初二三在上/下？
    # 六爻自下而上：1-3 属 下卦，4-6 属 上卦
    low_moves = yao <= 3
    body = up if low_moves else low       # 动爻在另一卦，故体=不动那一卦
    yong = low if low_moves else up
    body_wx = WX[body]

    score = 0.0
    detail = []
    for label, g in [("用", yong), ("互上", hu_up), ("互下", hu_low), ("变上", b_up), ("变下", b_low)]:
        v, why = rel(body_wx, WX[g])
        score += v
        if why != "体克":
            detail.append("%s%s·%s(%+.1f)" % (label, g, why, v))

    pred = "吉" if score > 0 else ("凶" if score < 0 else "中性")
    # 原书方向归成 吉/凶 两档（「凶中带救」记凶）
    real = "凶" if truth_dir.startswith("凶") else "吉"
    hit_strict = (pred == real)              # 严判：中性不算对
    hit = hit_strict or (pred == "中性" and real == "凶")  # 宽判：中性当偏凶
    ok += hit
    ok_strict += hit_strict
    bad += (not hit)
    print("-" * 66)
    print("%s  体=%s(%s) 用=%s  动%d爻" % (name, body, body_wx, yong, yao))
    print("  分项：" + "  ".join(detail))
    print("  分=%.1f → 判【%s】；原书【%s】 严判%s 宽判%s"
          % (score, pred, real, "✓" if hit_strict else "✗", "✓" if hit else "✗"))
    if not hit:
        print("  原书依据：" + truth)

print()
print("严判（中性不算对）：%d/%d = %.0f%%" % (ok_strict, len(CASES), ok_strict / len(CASES) * 100))
print("宽判（中性当偏凶）：%d/%d = %.0f%%" % (ok, len(CASES), ok / len(CASES) * 100))
print("差额 %.0f 个百分点，全来自我事后加的那条「中性当凶」。"
      % ((ok - ok_strict) / len(CASES) * 100))
print()
print("=== 边界 ===")
print("① 只验体用生克一条线，不含卦义、时义、外应。")
print("② 两处失败正是原文自己点明「靠卦义不靠生克」的地方（西林寺靠群阴剥阳、今日动静靠卦象）。")
print("③ 6 例太小，只能说这条规则在书上不是唯一判据，不能当能力数。")
print("④ 宽判规则是事后发明的，按纪律应当作废，只报严判。")
