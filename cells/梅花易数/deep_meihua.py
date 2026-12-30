# -*- coding: utf-8 -*-
"""deep_meihua.py — 梅花易数「体用→人事」一层包装（只读复用生产起卦/复算）。

复用：memory/divination/shared-tools/meihua_numbers.py
  cast() / parse_numbers() / relation() / verify_reading()
  liuyao_core 的 TRIGRAMS / BITS / ORDER / HEXAGRAM_NAMES

只做三件事：
  1. 数字起卦（cast）或时间起卦（年支 农历月 农历日 时支）→ 本卦/互卦/变卦
  2. 体用（静体动用）、五行生克（只由五条）、吉凶倾向
  3. 应期只给区间与条件（不给单点日期）

出处行号 = `memory/divination/corpus/梅花易数.txt` 本地行号。
  187-190 卦以八除/爻以六除  192 互卦起例  195 年月日时起例
  559 占卜总决（体用生克）  561 动静迟速  571-573 体用总诀（五条）
  842 占卜克应之诀
"""
import argparse
import importlib.util
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

# --- 定位生产工具（只读复用，不改） ---
_HERE = Path(__file__).resolve()
_CAND = [
    _HERE.parents[2] / "shared-tools" / "meihua_numbers.py",
    Path(r"D:\dsh\home\botharness\bots\bot-8745ddd9b6084997af29c840700854ad\memory\divination\shared-tools\meihua_numbers.py"),
    _HERE.parents[3] / "memory" / "divination" / "shared-tools" / "meihua_numbers.py",
]
_SRC = next((p for p in _CAND if p.exists()), None)
if _SRC is None:
    print("ERROR 找不到 meihua_numbers.py（生产工具），拒绝硬断", file=sys.stderr)
    sys.exit(3)

_spec = importlib.util.spec_from_file_location("meihua_numbers", str(_SRC))
mh = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mh)

# 静体动用：动爻在下卦(1-3)→下卦为用、上卦为体
JUDGE = {
    "体克用": "吉（诸事吉）",
    "用克体": "凶（诸事凶）",
    "体生用": "耗失（有耗失之患）",
    "用生体": "进益（有进益之喜）",
    "体用比和": "顺遂（百事顺遂）",
}
SHI = {z: i + 1 for i, z in enumerate("子丑寅卯辰巳午未申酉戌亥")}
# 命令行传中文在 Windows 控制台会乱码：同时收 ASCII 拼音/数字序号（1-12）
ZHI_ASCII = {"zi": 1, "chou": 2, "yin": 3, "mao": 4, "chen": 5, "si": 6,
             "wu": 7, "wei": 8, "shen": 9, "you": 10, "xu": 11, "hai": 12}


def zhi_num(z):
    if z in SHI:
        return SHI[z]
    if z.isdigit() and 1 <= int(z) <= 12:
        return int(z)
    if z.lower() in ZHI_ASCII:
        return ZHI_ASCII[z.lower()]
    raise ValueError("未知地支 " + z)

OUT = {
    "起卦": "《梅花易数》卷一「卦以八除/爻以六除」L187-190；「年月日时起例」L195",
    "互卦": "《梅花易数》卷一「互卦起例」L192",
    "体用": "《梅花易数》卷二「体用总诀」L571；「体用动静之诀」L828",
    "五条": "《梅花易数》卷二「体用总诀」L573",
    "动静": "《梅花易数》卷二「占卜总决」L561（坐迟行速）",
    "应期": "《梅花易数》卷三「占卜克应之诀」L842",
}


def time_cast(year_zhi, month, day, hour_zhi):
    """年月日时起例（L195）：(年支+月+日)%8 上卦；(…+时)%8 下卦；(四项)%6 动爻，余0取8/6。"""
    y = zhi_num(year_zhi)
    h = zhi_num(hour_zhi)
    n = y + month + day
    total = n + h
    up = mh.ORDER[(n - 1) % 8]
    low = mh.ORDER[(total - 1) % 8]
    moving = (total - 1) % 6  # 0-based
    bits = mh.BITS[low] + mh.BITS[up]
    changed = tuple(1 - x if i == moving else x for i, x in enumerate(bits))

    def name(s):
        return mh.HEXAGRAM_NAMES[mh.TRIGRAMS[s[3:]][0]][mh.TRIGRAMS[s[:3]][0]]

    body = mh.TRIGRAMS[mh.BITS[up if moving < 3 else low]]
    use = mh.TRIGRAMS[mh.BITS[low if moving < 3 else up]]
    later = mh.TRIGRAMS[changed[:3] if moving < 3 else changed[3:]]
    return {
        "本卦": name(bits), "动爻": moving + 1, "互卦": name(bits[1:4] + bits[2:5]),
        "变卦": name(changed), "体": "".join(body), "用": "".join(use),
        "生克": mh.relation(body[1], use[1]), "变后生克": mh.relation(body[1], later[1]),
        "_成卦之数": total,
    }


def judge(facts):
    """吉凶倾向只由五条生克；附变后生克，不另找理由。"""
    rel = facts["生克"]
    v = {
        "生克": rel,
        "五条": JUDGE.get(rel, "未知"),
        "变后": facts.get("变后生克"),
        "变后倾向": JUDGE.get(facts.get("变后生克", ""), "未知"),
        "出处": OUT["五条"],
    }
    return v


def yingqi(facts):
    """应期只给区间与条件：按 L561 动静折半/倍，未记录动静→不落单点。"""
    total = facts.get("_成卦之数")
    if total is None:
        a = facts.get("_两数", (0, 0))
        lo, hi = (a[0] + a[1] + 1) / 2, (a[0] + a[1] + 12) / 2
        return {
            "口径": "数字起卦无时数：按 L842 成卦之数=上卦数+下卦数+时数，时支取1-12 给区间",
            "区间": "若行：约%.1f–%.1f日；时支越小越快（L561 行速坐迟）" % (lo, hi),
            "条件": "须补记起卦时支与动静（坐/行/走/卧）才可落具体区间；未记录则只保留此条件区间，不落日期",
            "出处": OUT["应期"] + "；" + OUT["动静"],
        }
    half = total / 2
    return {
        "口径": "成卦之数=上卦数+下卦数+时数（L842 原文算例：乾1+巽5+卯4=10，行→中分取半=5日）",
        "区间": "若行：约%.1f日；若坐：约%d日；若立：约%d日（L561「行则应速…坐则应迟」）" % (half, total * 2, total),
        "条件": "须起卦当时记录动静；未记录则只给区间、不落日期；绝不给单点应期",
        "出处": OUT["应期"] + "；" + OUT["动静"],
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description="梅花体用→人事包装")
    ap.add_argument("--numbers", help="两数，如 99/88")
    ap.add_argument("--time", nargs=4, metavar=("年支", "农历月", "农历日", "时支"), help="如 午 10 22 卯")
    ap.add_argument("--claim-move", type=int, help="负例：声称的动爻(1-6)")
    ap.add_argument("--claim-body", help="负例：声称的体卦(单字)")
    ap.add_argument("--claim-use", help="负例：声称的用卦(单字)")
    a = ap.parse_args(argv)

    if a.numbers:
        try:
            facts = mh.cast(a.numbers)
            facts["_两数"] = mh.parse_numbers(a.numbers)
            src = "数字起卦 " + a.numbers
        except ValueError as e:
            print("ERROR " + str(e), file=sys.stderr)
            return 2
    elif a.time:
        try:
            facts = time_cast(a.time[0], int(a.time[1]), int(a.time[2]), a.time[3])
            src = "时间起卦 年支%s 农历%s月%s日 时支%s" % tuple(a.time)
        except (KeyError, ValueError) as e:
            print("ERROR 时间输入非法：" + str(e), file=sys.stderr)
            return 2
    else:
        print("ERROR 需要 --numbers 或 --time", file=sys.stderr)
        return 2

    # 负例拦截：声称的动爻/体用与复算不符 → exit 2，不硬断
    bad = []
    if a.claim_move is not None and a.claim_move != facts["动爻"]:
        bad.append("动爻：声称%d 复算%d" % (a.claim_move, facts["动爻"]))
    if a.claim_body and a.claim_body != facts["体"]:
        bad.append("体：声称%s 复算%s" % (a.claim_body, facts["体"]))
    if a.claim_use and a.claim_use != facts["用"]:
        bad.append("用：声称%s 复算%s" % (a.claim_use, facts["用"]))
    if bad:
        print("FAIL 体用/动爻与复算不符，拒绝硬断：" + "；".join(bad), file=sys.stderr)
        print("   复算：" + json.dumps(facts, ensure_ascii=False), file=sys.stderr)
        return 2

    j = judge(facts)
    y = yingqi(facts)
    out = {
        "起卦": src,
        "本卦": facts["本卦"], "动爻": facts["动爻"], "互卦": facts["互卦"], "变卦": facts["变卦"],
        "体": facts["体"], "用": facts["用"],
        "体用规则": "静体动用：动爻所在卦为用，另一卦为体（" + OUT["体用"] + "）",
        "生克": facts["生克"], "吉凶倾向": j["五条"],
        "变后生克": facts["变后生克"], "变后倾向": j["变后倾向"],
        "应期": y,
        "出处": {k: OUT[k] for k in ("起卦", "互卦", "体用", "五条", "应期")},
    }
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
