# -*- coding: utf-8 -*-
"""查全部视频的分 P 结构，算清「字幕只覆盖 1.5%-32%」的根因。

用 B 站公开 web-interface/view API（api.github 同类，公开读）。
输出：每个视频总集数、总时长、第一集时长、当前转写覆盖到哪一集。
"""
import sys
import json
import urllib.request
import pathlib

sys.stdout.reconfigure(encoding="utf-8")

BVS = [
    ("BV1EoWt63EZ7", "正缘/阴盘终身局", 1087),
    ("BV1jG411q7ix", "王道长·神奇之门(一)", 6840),
    ("BV1SNW5euEAS", "雨霖·0基础到职业", 32073),
    ("BV1xKfuBjEWH", "自学入门·排盘+符号+案例", 71923),
    ("BV1ar421p7kw", "掀翻玄学桌子", 2402),
    ("BV1E6wreyEXs", "阳盘奇门进阶班", 43845),
    ("BV1kQ4y1B7Af", "奇门入门进阶篇", 100160),
    ("BV1XkJpzDETq", "塔罗78张详解(月塔)", 30964),
    ("BV1dw411s78P", "阿绿零基础教程(归档引用)", None),
]

out = []
for bv, label, dur in BVS:
    url = "https://api.bilibili.com/x/web-interface/view?bvid=" + bv
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=15) as r:
            d = json.loads(r.read().decode("utf-8"))
        if d.get("code") != 0:
            print("%-15s %-24s API: %s" % (bv, label, d.get("message")))
            continue
        data = d["data"]
        pages = data["pages"]
        total = data["duration"]
        p1 = pages[0]["duration"] if pages else 0
        out.append({"bv": bv, "label": label, "videos": data["videos"],
                    "total": total, "p1": p1,
                    "parts": [(p["page"], p["part"], p["duration"]) for p in pages]})
        print("%-15s %-24s 共 %2d 集  总 %6d 秒  第1集 %5d 秒  → 单P字幕覆盖率 %5.1f%%" % (
            bv, label, data["videos"], total, p1, 100.0 * p1 / total if total else 0))
    except Exception as e:
        print("%-15s %-24s 请求失败: %s" % (bv, label, e))

# 保存分 P 清单
p = pathlib.Path(r"D:\dsh\home\botharness\bots\bot-853304d5993c4fbabc9424a4790eef97\memory\.botharness\qimen\video_pages.json")
p.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print()
print("已写 video_pages.json，共", len(out), "个视频的分P清单")
print()
print("=== 自学入门 40 集里，与我方缺口直接相关的集 ===")
for v in out:
    if v["bv"] == "BV1xKfuBjEWH":
        for pg, part, sec in v["parts"]:
            if any(k in part for k in ["起局", "断局", "应期", "克应", "案例", "阴盘", "飞盘", "茅山"]):
                print("  P%-2d %-42s %5d 秒" % (pg, part[:42], sec))
