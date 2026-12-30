# -*- coding: utf-8 -*-
"""从归档 117 号把小牌的「画面 + 龙女读法」接进 tarot_unified.json。

117 号只覆盖 22 张**有画面**的小牌，其余 34 张小牌归档未给画面与读法。
如实：接 22 张，其余留空，不脑补（117 号自己标了「薄画面标薄，不脑补」）。
"""
import sys
import re
import json
import pathlib

sys.stdout.reconfigure(encoding="utf-8")
HERE = pathlib.Path(r"D:\dsh\home\botharness\bots\bot-853304d5993c4fbabc9424a4790eef97\memory")
ARCH = pathlib.Path(r"D:\dsh\home\botharness\bots\bot-27f8ac2ca45f4f2abd8850ab8e744535\memory\divination-kit\archive-卜者-divination-kit")

t = (ARCH / "117-小牌画面层-龙女逐字稿vs-Ire-20261122.md").read_text(encoding="utf-8")
secs = re.split(r"(?=^#{1,6} )", t, flags=re.M)

# 中文牌名 -> 英文
SUIT = {"权杖": "Wands", "圣杯": "Cups", "宝剑": "Swords", "星币": "Pentacles"}
NUM = {"首牌": "Ace", "一": "One", "二": "Two", "三": "Three", "四": "Four",
       "五": "Five", "六": "Six", "七": "Seven", "八": "Eight", "九": "Nine",
       "十": "Ten", "侍从": "Page", "骑士": "Knight", "王后": "Queen", "国王": "King",
       "女皇": "Queen"}

mini_map = {}
for s in secs:
    lines = s.splitlines()
    if not lines:
        continue
    m = re.match(r"^#{1,6} (.+)$", lines[0].strip())
    if not m:
        continue
    head = m.group(1).strip()
    # 去掉前缀序号（①②③... 或 1.）
    # 先剥掉圈码前缀，再抽牌名
    head = re.sub(r"^[①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳㉑㉒㉓㉔㉕㉖㉗㉘㉙㉚㉛㉜㉝㉞㉟㊱㊲㊳㊴㊵㊶㊷㊸㊹㊺㊻㊼㊽㊾㊿]", "", head).strip()
    head = re.sub(r"^\d+\.\s*", "", head)
    head = re.sub(r"〔.*?〕", "", head).strip()        # 去〔翻案〕等
    head = head.replace("（王后）", "王后").replace("（", "").replace("）", "").strip()
    # 抽花色前缀
    suit_hit = None
    for sname, en_suit in SUIT.items():
        if head.startswith(sname):
            suit_hit = en_suit
            rest = head[len(sname):].strip()
            break
    if not suit_hit:
        continue
    # rest 可能是 "二" / "骑士" / "女皇王后" 等；去掉残留花色
    rest = re.sub(r"^(权杖|圣杯|宝剑|星币)", "", rest).strip()
    n = NUM.get(rest)
    if not n:
        # 试拼：如 "女皇王后" → "女皇"
        n = NUM.get(rest[:2])
    if not n:
        n = NUM.get(rest[-2:])
    if not n:
        continue
    en = "%s of %s" % (n, suit_hit)
    body = re.sub(r"^>.*$", "", s, flags=re.M).strip()
    body = re.sub(r"\s+", " ", body)
    # 画面句：「这张画在演什么：...」
    face = re.search(r"这张画在演什么：(.+?)(?:\s*〔|$)", body)
    # 龙女读法
    longnv = re.search(r"〔龙女〕\]?(.+?)(?:\s*- \*\*〔Ire〕|$)", body)
    mini_map[en] = {
        "画面": face.group(1).strip() if face else "",
        "龙女读法": longnv.group(1).strip() if longnv else "",
    }

print("117 号小牌抽出：", len(mini_map), "张")

u = json.loads((HERE / ".botharness/tarot/tarot_unified.json").read_text(encoding="utf-8"))
hung = 0
for c in u["牌"]:
    if c["name"] in mini_map:
        m = mini_map[c["name"]]
        c.setdefault("画面层", {})
        c["画面层"]["小牌读法层"] = m
        c["画面层"]["来源"] = "117号 龙女逐字稿vs-Ire"
        hung += 1
u["画面层_小牌读法挂上"] = hung
out = HERE / ".botharness/tarot/tarot_unified.json"
out.write_text(json.dumps(u, ensure_ascii=False, indent=1), encoding="utf-8")
print("挂上 117 号读法：", hung, "/ 78")
print("输出：", out.stat().st_size, "字节")
print()
print("边界：117 号仅 22 张有画面小牌有读法，其余 34 张小牌归档未给，留空未脑补。")
