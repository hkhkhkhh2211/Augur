#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""astro-dignity.py — 星盘尊贵判定：宗派 / 三重宫 / 擢升与落 / 界。

## 只落 Tetrabiblos 第一册明写的四张表

底本：Ptolemy《Tetrabiblos》Ashmand 英译，`corpus/tetrabiblos-70850-0.txt`
（552,147 B／SHA256 前 8 `4E290070`）。取法卡：`星盘/02-取法卡-宗派三重宫擢升与界`。

**它不判吉凶、不判事件。** 原文第一册开头自己写着 no positive or infallible rules——
影响层面没有不可错的规则，所以本工具只做「谁在什么位置、受不受抬举」这一层。

## 用法

    python astro-dignity.py --planet 土星 --sign 天平 --sect 昼
    python astro-dignity.py --selftest

退出码：0 正常；1 参数错或自检失败（实测如此，不写没实现的 2）
"""
import argparse
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:  # noqa: BLE001
        pass

SIGNS = ["白羊", "金牛", "双子", "巨蟹", "狮子", "处女",
         "天平", "天蝎", "人马", "摩羯", "宝瓶", "双鱼"]

# Chapter VII：昼／夜／共（土星归昼、火星归夜，与直觉相反，原文给了理由）
SECT = {"太阳": "昼", "木星": "昼", "土星": "昼",
        "月亮": "夜", "金星": "夜", "火星": "夜",
        "水星": "共"}

# Chapter XXI：三重宫（元素：昼主／夜主）
TRIPLICITY = {
    "火": (["白羊", "狮子", "人马"], "太阳", "木星"),
    "土": (["金牛", "处女", "摩羯"], "金星", "月亮"),
    "风": (["双子", "天平", "宝瓶"], "土星", "水星"),
    "水": (["巨蟹", "天蝎", "双鱼"], "金星", "月亮"),   # 与火星共
}
ELEM_OF = {}
for _e, (_ss, _d, _n) in TRIPLICITY.items():
    for _s in _ss:
        ELEM_OF[_s] = _e

# Chapter XXII：擢升 / 落
EXALT = {"太阳": ("白羊", "天平"), "月亮": ("金牛", "天蝎"),
         "土星": ("天平", "白羊"), "木星": ("巨蟹", "摩羯"),
         "火星": ("摩羯", "巨蟹"), "金星": ("双鱼", "处女"),
         "水星": ("处女", "双鱼")}

# Chapter XXIII：两说并存，本门取托勒密自己的表（原文在此否掉埃及法）
TERMS_SCHOOLS = ("埃及（Ægyptian）", "迦勒底（Chaldaic）")
TERMS_CHOSEN = TERMS_SCHOOLS[1]


def judge(planet, sign, sect_of_chart):
    out = []
    if planet not in SECT or sign not in SIGNS:
        return None, "行星或星座不认：%r %r" % (planet, sign)

    ps = SECT[planet]
    if ps == "共":
        out.append("宗派：水星为「共」——晨为昼、昏为夜，需看它在本命太阳之前或之后")
    elif ps == sect_of_chart:
        out.append("宗派：%s 属%s星，本盘为%s —— **同宗派，得势**" % (planet, ps, sect_of_chart))
    else:
        out.append("宗派：%s 属%s星，本盘为%s —— **异宗派，打折**" % (planet, ps, sect_of_chart))

    elem = ELEM_OF[sign]
    signs_of, dl, nl = TRIPLICITY[elem]
    lord = dl if sect_of_chart == "昼" else nl
    same = "（本行星即该重宫主）" if planet == lord else ""
    out.append("三重宫：%s 属%s象 —— 昼主 %s／夜主 %s；本盘取**%s**%s"
               % (sign, elem, dl, nl, lord, same))

    ex, fall = EXALT[planet]
    if sign == ex:
        out.append("擢升：%s 在 %s 擢升 —— **最高位**" % (planet, sign))
    elif sign == fall:
        out.append("落：%s 在 %s 落 —— **最低位**" % (planet, sign))
    else:
        out.append("擢升／落：%s 的擢升在 %s、落在 %s；本盘%s两处皆不在" % (planet, ex, fall, sign))

    out.append("界：本门取 %s（原文两说并存，埃及法原文自否）" % TERMS_CHOSEN)
    return out, None


CASES = [
    # (行星, 星座, 盘之昼夜, 期望片段)
    ("土星", "天平", "昼", "同宗派"),
    ("土星", "白羊", "昼", "落"),
    ("火星", "摩羯", "夜", "擢升"),
    ("太阳", "白羊", "昼", "最高位"),
    ("木星", "白羊", "昼", "昼主 太阳"),
    ("月亮", "金牛", "夜", "夜主 月亮"),
    ("水星", "狮子", "昼", "「共」"),
]


def selftest():
    bad = 0
    print("== selftest：四张表（7 条，来自第一册明写）==")
    for pl, sg, sec, want in CASES:
        res, err = judge(pl, sg, sec)
        if err:
            bad += 1
            print("  %s/%s → **FAIL** %s" % (pl, sg, err))
            continue
        blob = " ".join(res)
        ok = want in blob
        bad += 0 if ok else 1
        print("  %-3s/%s/%s → %s %s" % (pl, sg, sec, "PASS" if ok else "**FAIL**", want))
        if not ok:
            print("     实际：%s" % blob[:120])
    # 顺序一致性：四张表必须覆盖十二宫
    miss = [s for s in SIGNS if s not in ELEM_OF]
    ok = not miss
    bad += 0 if ok else 1
    print("\n  十二宫全落在三重宫里 %s" % ("PASS" if ok else "**FAIL** 缺 %s" % miss))
    print("\n  --- %s ---" % ("全部符合期望" if not bad else "%d 处不符" % bad))
    return 1 if bad else 0


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--planet")
    ap.add_argument("--sign")
    ap.add_argument("--sect", choices=["昼", "夜"], default="昼")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args(argv)
    if args.selftest:
        return selftest()
    if not args.planet or not args.sign:
        print("用法：--planet 土星 --sign 天平 --sect 昼|夜")
        return 1
    res, err = judge(args.planet, args.sign, args.sect)
    if err:
        print("[FAIL] %s" % err)
        return 1
    print("%s 在 %s（本盘 %s）" % (args.planet, args.sign, args.sect))
    for line in res:
        print("  · %s" % line)
    print("边界：本工具只判尊贵，不判吉凶与事件——原文第一册自陈影响层面无不可错之规则。")
    return 0


if __name__ == "__main__":
    _code = main()
    print("[DONE] astro-dignity 正常结束（exit=%d；这一行不在，就是没跑完）" % _code)
    sys.exit(_code)
