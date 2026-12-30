# -*- coding: utf-8 -*-
"""奇门取证：corpus 各奇门书里有没有「自带结果」的占例？

## 为什么做
六爻那套口径要能测「断得准」，必须书里自己写了后来应验什么。
此前我记的是「奇门连一个带结果的案例都没有」——按纪律，否定结论必须写清
查了哪几处、每处 0 命中的证据，不许凭记忆。

## 查法
1. 列出 corpus 里所有奇门相关书
2. 对每本统计：占验词（果/后果/应验/验/竟/后/卒）、占问句、局数标记
3. 找「占验章 / 占例 / 断验 / 应验」这类章节标题
4. 抽含「果/后果」的句子人工核：是真占例的结局，还是口诀里的衬字
"""
import sys
import re
import pathlib

sys.stdout.reconfigure(encoding="utf-8")
CORPUS = pathlib.Path(r"D:\dsh\home\botharness\bots\bot-27f8ac2ca45f4f2abd8850ab8e744535\memory\divination-kit\corpus")

BOOKS = [
    "奇门宝鉴御定.txt", "奇门遁甲秘笈大全.txt", "奇门遁甲统宗.txt",
    "奇门遁甲元灵经.txt", "奇门法窍.txt", "奇门旨归.txt",
    "遁甲符应经.txt", "遁甲演义.txt",
]

# 应验词
OUTCOME = ["果", "后果", "应验", "果验", "竟", "卒", "后竟", "果然", "果于", "果如"]
# 章节标题线索
CHAP = ["占验", "占例", "断验", "应验", "验案", "占断", "实例", "案例"]
# 起局结构：干支 + 局
JU = re.compile(r"([甲乙丙丁戊己庚辛壬癸][子丑寅卯辰巳午未申酉戌亥]).{0,12}(阳遁|阴遁|局)")

print("=" * 78)
print("奇门 corpus 取证：有无自带结果的占例")
print("=" * 78)
print("%-22s %7s %6s %6s %6s %6s %6s" % ("书名", "字数", "果", "应验", "占验章", "局标记", "占问"))
print("-" * 78)

detail = {}
for b in BOOKS:
    p = CORPUS / b
    if not p.exists():
        print("%-22s  【文件不存在】" % b)
        continue
    t = p.read_text(encoding="utf-8", errors="replace")
    guo = len(re.findall("果", t))
    yingyan = len(re.findall("应验|果验|验案", t))
    chap = sum(len(re.findall(c, t)) for c in CHAP)
    ju = len(JU.findall(t))
    zhan = len(re.findall(r"占[^。]{0,12}[，。]|问[^。]{0,10}[？?]", t))
    detail[b] = t
    print("%-22s %7d %6d %6d %6d %6d %6d" % (
        b.replace(".txt", ""), len(t), guo, yingyan, chap, ju, zhan))

print()
print("=" * 78)
print("含「果 / 后果」的句子抽样（判断是占例结局，还是口诀衬字）")
print("=" * 78)
for b, t in detail.items():
    hits = re.findall(r"[^。；\n]{0,40}(?:后果|果|果然|果于|果如)[^。；\n]{0,40}[。；]", t)
    if not hits:
        continue
    print("--- %s（%d 句）---" % (b.replace(".txt", ""), len(hits)))
    for h in hits[:6]:
        print("   ", re.sub(r"\s+", "", h)[:100])
    print()

print("=" * 78)
print("「占验 / 占例 / 应验」章节标题命中（若有，说明有案例章）")
print("=" * 78)
for b, t in detail.items():
    for c in CHAP:
        for m in re.finditer(c, t):
            s = max(0, m.start() - 12)
            seg = re.sub(r"\s+", "", t[s:m.start() + 20])
            print("  %-16s [%s] …%s…" % (b.replace(".txt", ""), c, seg))
            break   # 每书每词只显示第一处
