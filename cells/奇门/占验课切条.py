# -*- coding: utf-8 -*-
"""读全《奇门旨归》卷三十八占验课，切出条目，统计可用于断准测量的条数。"""
import sys
import re
import pathlib

sys.stdout.reconfigure(encoding="utf-8")
CORPUS = pathlib.Path(r"D:\dsh\home\botharness\bots\bot-27f8ac2ca45f4f2abd8850ab8e744535\memory\divination-kit\corpus")
t = (CORPUS / "奇门旨归.txt").read_text(encoding="utf-8", errors="replace")
pos = [m.start() for m in re.finditer("占验课", t)]
s = pos[-1]
seg = t[s:]

# 切条：「一、」「二、」…「十八、」等中文序号
items = re.split(r"(?=[一二三四五六七八九十]{1,3}、)", seg)
items = [x for x in items if re.match(r"^[一二三四五六七八九十]{1,3}、", x)]

print("占验课切出 %d 条" % len(items))
print()
# 每条：编号 / 标题【】 / 局数 / 应验词 / 是否含结果
for i, it in enumerate(items):
    head = re.sub(r"\s+", "", it[:60])
    m = re.search(r"【([^】]+)】", it)
    title = m.group(1) if m else "?"
    ju = re.search(r"(阳|阴)[一二三四五六七八九]局", it)
    ju = ju.group(0) if ju else "无局数"
    # 应验标志
    yy = [w for w in ["果", "后果", "验", "果验", "榜发", "竟", "已应", "均验", "不爽"] if w in it]
    print("  %2d. %-32s %-8s 应验词:%s" % (i + 1, title[:32], ju, "/".join(yy) if yy else "—"))

print()
print("=" * 80)
print("全文末尾 800 字（确认卷三十八在哪结束）")
print("=" * 80)
print(re.sub(r"\s+", "", seg[-800:]))
