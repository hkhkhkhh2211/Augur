# -*- coding: utf-8 -*-
"""六爻·从 145 卦例里抽「结果吉凶」，为断准仪器备料。

思路：《增删卜易》每个卦例都写明了结果，常见形如
  「果于寅日得财」「果至重刑」「后竟死」「果愈」
把结果抽成极性（吉/凶/未明），就能做成一个**二分类**题库：
  给定 月建+日辰+卦+占事，判断这件事最终成/不成、吉/凶。

注意：这是**极性标签**，不是原文断语；抽错会把整批带偏，
所以要随机抽若干条人工核（本脚本会把样本打出来）。
"""
import sys
import re
import json
import pathlib

sys.stdout.reconfigure(encoding="utf-8")
ZJ = pathlib.Path(r"D:\dsh\home\botharness\bots\bot-853304d5993c4fbabc9424a4790eef97\memory\.botharness")
rows = json.loads((ZJ / "liuyao" / "cases_183.json").read_text(encoding="utf-8"))

JI = ["果愈", "即愈", "得财", "果得", "果成", "成事", "平安", "无事", "果于", "果应",
      "皆验", "如心", "果如其言", "脱", "释放", "和好", "得子", "生子", "升", "中"]
XIONG = ["果死", "竟死", "死", "重刑", "败", "不成", "失", "凶", "病重", "亡", "破", "退",
         "不准", "罢", "落空", "无成", "终不", "不果"]

out = []
for r in rows:
    txt = r["原文片段"]
    tail = txt[-220:] if len(txt) > 220 else txt
    j = sum(1 for k in JI if k in tail)
    x = sum(1 for k in XIONG if k in tail)
    pol = "吉" if j > x else ("凶" if x > j else "未明")
    out.append({**r, "极性": pol, "吉词": j, "凶词": x})

import collections
c = collections.Counter(o["极性"] for o in out)
print("极性分布：", dict(c))
print()
print("=== 随机抽 6 条人工核（看抽得对不对）===")
import random
random.seed(1)
for o in random.sample([x for x in out if x["极性"] != "未明"], 6):
    print("--- id=%s %s 占%s → 判%s" % (o["id"], o["月建"] + "月" + o["日辰"] + "日", o["占事"], o["极性"]))
    print("   尾段：" + o["原文片段"][-120:])

(ZJ / "liuyao" / "cases_145_polarity.json").write_text(
    json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print()
print("已写 cases_145_polarity.json")
