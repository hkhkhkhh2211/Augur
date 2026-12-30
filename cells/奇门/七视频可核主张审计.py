# -*- coding: utf-8 -*-
"""七份奇门教学字幕：抽「可核主张」，不逐行磨。

## 为什么这么做
主人指出「全读第一个也没用」——力气放错了地方。
逐行精读 8 小时级长课不划算；该抓的是**能跟 corpus 原文对上/对不上的结构性主张**。

## 抽什么
1. 定局/起局步骤（三元、符头、阴阳遁、局数、拆补置闰）
2. 符号名单（九星、八门、八神、六仪三奇）
3. 用神取法（日干=我、时干=事、值符值使、天干五合等）
4. 格局/断语（十干克应、吉凶格）
5. 立场性主张（反对什么、主张什么）

## 对什么
托布仓库 corpus 里已验的六块报告 + 古籍原文关键词。
"""
import sys
import re
import pathlib
import json
from collections import Counter

sys.stdout.reconfigure(encoding="utf-8")
BASE = pathlib.Path(r"D:\dsh\home\botharness\bots\bot-853304d5993c4fbabc9424a4790eef97\memory\bilibili-subtitles")
CORPUS = pathlib.Path(r"D:\dsh\home\botharness\bots\bot-27f8ac2ca45f4f2abd8850ab8e744535\memory\divination-kit\corpus")

FILES = sorted(BASE.glob("*.txt"))

# 结构名单词表（用于判断字幕里有没有讲、讲得全不全）
NAMES = {
    "九星": ["天蓬", "天芮", "天冲", "天辅", "天禽", "天心", "天柱", "天任", "天英"],
    "八门": ["休门", "生门", "伤门", "杜门", "景门", "死门", "惊门", "开门"],
    "八神": ["值符", "腾蛇", "太阴", "六合", "白虎", "玄武", "九地", "九天", "勾陈", "朱雀"],
    "六仪": ["甲子戊", "甲戌己", "甲申庚", "甲午辛", "甲辰壬", "甲寅癸"],
    "三奇": ["乙奇", "丙奇", "丁奇"],
    "三元": ["上元", "中元", "下元"],
    "起局法": ["拆补", "置闰", "茅山", "超神", "接气", "正授"],
    "格局": ["青龙回首", "飞鸟跌穴", "青龙逃走", "白虎猖狂", "朱雀投江", "螣蛇夭矫",
           "太白入荧", "荧入白", "伏吟", "反吟", "击刑", "入墓", "五不遇"],
    "用神": ["日干", "时干", "值符", "值使", "天干五合", "用神", "命宫", "引干", "四害"],
}

# 关键可核主张（一句话，判定标准）
CLAIMS = [
    ("九宫八卦方位", "坎一坤二震三巽四中五乾六兑七艮八离九", "洛书九宫数"),
    ("阳遁顺布六仪逆布三奇", "阳遁.*顺.*六仪|顺布六仪|逆飞三奇", "统宗/秘笈"),
    ("阴遁逆布六仪顺飞三奇", "阴遁.*逆.*六仪|逆布六仪|顺飞三奇", "统宗/秘笈"),
    ("值符随时干", "值符.*时干|加时干", "统宗卷二"),
    ("值使随时支", "值使.*时支|加时支", "统宗卷二"),
    ("八神阳遁顺阴遁逆", "八神|九神", "统宗卷二"),
    ("三奇得使", "三奇得使", "秘笈大全"),
    ("十干克应格局", "青龙回首|飞鸟跌穴|荧入白|太白入荧", "秘笈大全十干尅应诀"),
    ("拆补置闰差异", "拆补|置闰|超神|接气", "统宗论超接之法"),
]

print("=" * 84)
print("七份字幕 · 结构名单覆盖")
print("=" * 84)
print("%-34s %6s %6s %6s %6s %6s %6s" % ("视频", "九星", "八门", "八神", "六仪", "三奇", "格局"))
print("-" * 84)
rows = []
for f in FILES:
    t = f.read_text(encoding="utf-8", errors="replace")
    cov = {k: sum(1 for w in v if w in t) for k, v in NAMES.items()}
    # 归一：ASR 常有错字，按比例
    print("%-34s %6d %6d %6d %6d %6d %6d" % (
        f.stem[:34], cov["九星"], cov["八门"], cov["八神"],
        cov["六仪"], cov["三奇"], cov["格局"]))
    rows.append((f.name, cov))

print()
print("=" * 84)
print("可核主张：字幕里有没有讲到")
print("=" * 84)
alltext = "\n".join(f.read_text(encoding="utf-8", errors="replace") for f in FILES)
for label, pat, src in CLAIMS:
    hit = len(re.findall(pat, alltext))
    print("  %-22s 字幕命中 %-3d 次 ｜ 核处：%s" % (label, hit, src))

print()
print("=" * 84)
print("各视频「用神取法」关键词（判断是时家还是阴盘）")
print("=" * 84)
for f in FILES:
    t = f.read_text(encoding="utf-8", errors="replace")
    kws = [k for k in ["日干", "时干", "值符", "值使", "天干五合", "命宫", "引干", "四害", "终身局", "阴盘", "阳盘"] if k in t]
    print("  %-40s %s" % (f.stem[:40], "/".join(kws) if kws else "—"))

print()
print("=" * 84)
print("字幕里出现的「局数 / 节气」原句抽样（可核）")
print("=" * 84)
for f in FILES:
    t = f.read_text(encoding="utf-8", errors="replace")
    hits = re.findall(r"[^。\n]{0,30}(?:阳遁|阴遁)[一二三四五六七八九]局[^。\n]{0,30}", t)
    if hits:
        print("  --- %s（%d 句）" % (f.stem[:36], len(hits)))
        for h in hits[:3]:
            print("      ", re.sub(r"\s+", "", h)[:80])

pathlib.Path(r"D:\dsh\home\botharness\bots\bot-853304d5993c4fbabc9424a4790eef97\memory\.botharness\qimen\video_claims.json").write_text(
    json.dumps({"coverage": [{"file": n, "cov": c} for n, c in rows],
                "claims": [{"label": l, "hits": len(re.findall(p, alltext)), "source": s}
                           for l, p, s in CLAIMS]}, ensure_ascii=False, indent=1), encoding="utf-8")
print()
print("已写 video_claims.json")
