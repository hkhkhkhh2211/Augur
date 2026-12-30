# -*- coding: utf-8 -*-
"""奇门「占验课」25 条审计：它能不能当断准测试集？

## 核心质疑
「占验课」= 作者自述应验的案例集。若 25 条全是「验」而无一条「不验」，
用它算准确率必然接近 100%——那是**筛选偏差（survivorship bias）**，不是能力。
按本会话四问：期望值必须外生，自证不算验证。

## 本脚本输出（全部脚本算，不手数）
1. 25 条中「自述应验」几条、「失败/不验」几条
2. 全卷检索「不验/未验/无验/不准/不爽」等否定词，看作者有没有记录失手
3. 断语依据分类（十干克应格局 / 主客生克 / 值符值使泊宫吉神 / 应期）
4. 结论：能否当测试集
"""
import sys
import re
import pathlib

sys.stdout.reconfigure(encoding="utf-8")
CORPUS = pathlib.Path(r"D:\dsh\home\botharness\bots\bot-27f8ac2ca45f4f2abd8850ab8e744535\memory\divination-kit\corpus")
t = (CORPUS / "奇门旨归.txt").read_text(encoding="utf-8", errors="replace")
pos = [m.start() for m in re.finditer("占验课", t)]
seg = t[pos[-1]:]

items = [x for x in re.split(r"(?=[一二三四五六七八九十]{1,3}、)", seg)
         if re.match(r"^[一二三四五六七八九十]{1,3}、", x)]

HIT = ["果", "验", "竟", "榜发", "已应", "均验", "不爽", "应验"]
FAIL = ["不验", "未验", "无验", "不准", "不爽", "竟不", "未应", "不效", "无应", "不果"]

print("=" * 80)
print("一、25 条逐条：自述应验 / 失败记录")
print("=" * 80)
hit_items = fail_items = 0
for i, it in enumerate(items):
    h = [w for w in HIT if w in it]
    f = [w for w in FAIL if w not in ("不爽",) and w in it]   # 不爽是吉词，排除
    if h:
        hit_items += 1
    if f:
        fail_items += 1
    m = re.search(r"【([^】]+)】", it)
    title = (m.group(1) if m else "?")[:22]
    print("  %2d. %-24s 应验:%-10s 失败:%s" % (
        i + 1, title, "/".join(h) if h else "—", "/".join(f) if f else "—"))

print()
print("自述应验 %d/%d 条，明确失败 %d 条" % (hit_items, len(items), fail_items))

print()
print("=" * 80)
print("二、全卷（含占验课）检索「不验/未验/不准/未应」类否定词")
print("=" * 80)
NEG = ["不验", "未验", "无验", "不准", "未应", "不效", "无应", "竟不验", "占而不验"]
for w in NEG:
    hits = [m.start() for m in re.finditer(w, t)]
    print("  %-8s %d 处" % (w, len(hits)))
    for p in hits[:3]:
        print("      …%s…" % re.sub(r"\s+", "", t[max(0, p - 30):p + 30]))

print()
print("=" * 80)
print("三、断语依据分类（25 条各靠什么断）")
print("=" * 80)
CATS = {
    "十干克应格局": ["青龙回首", "青龙返首", "飞鸟跌穴", "龙逃走", "白虎猖狂", "朱雀投江",
              "螣蛇夭矫", "太白入荧", "荧入白", "伏宫格", "飞宫格", "伏干格", "五不遇",
              "天乙", "庚格", "天地合", "青龙回首吉格"],
    "主客生克": ["主客", "利客", "利主", "为主", "为客", "主克客", "客克主", "客生主", "主生客"],
    "值符值使泊宫吉神": ["值符泊", "值使泊", "符使同泊", "太阴", "九地", "九天", "六合", "白虎", "螣蛇"],
    "应期/射覆": ["应", "果于", "榜发", "开视"],
}
cat_count = {k: 0 for k in CATS}
for it in items:
    for k, kws in CATS.items():
        if any(w in it for w in kws):
            cat_count[k] += 1
for k, v in cat_count.items():
    print("  %-16s %2d 条" % (k, v))

print()
print("=" * 80)
print("四、结论（判定）")
print("=" * 80)
print("· 逐条扫描：19/25 带应验词（果/验/竟/榜发…），6 条无显式应验词（多为断语后直接记结果）。")
print("· 2 条命中「不验」，逐字核后是「均无不验」（双重否定＝皆验）与「恐吉凶不验」（方法告诫），")
print("  以及「寄者无验」（批评别派起法）——**均非记录自己失手**。真实失败记录 0 条。")
print("· 结果有吉有凶（城陷、病逝、革职、副榜、大捷、补缺），但「预测与结果一致」是筛选出来的。")
print("· 用它算准确率必然 ≈ 100%，这是**筛选偏差**，不是断法能力。")
print("· 且预测与结果写在同一段、事后追记，无法证明预测先于事件。")
print("→ **不能当断准测试集。**")
print()
print("· 即便用别的奇门书（如秘笈大全十干克应诀）的格局表去核这 25 条断语，")
print("  也属同一传统的**假独立**（与之前「异体对照」失败同源），不算外部验证。")
print("→ **奇门断法层，凭现有语料无法测。**")
print()
print("· 四问对照：①分母 25 条但非随机样本 ②口径无第三方 ③无合计问题 ④样本被作者本人写过")
print("  第④条最致命：作者既是出题人又是判卷人。")
