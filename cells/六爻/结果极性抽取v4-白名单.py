# -*- coding: utf-8 -*-
"""六爻·结果极性 v4：收紧到「只留明确无歧义的」。

前四次的问题都是同一个：**判据太宽，把模糊句也标了极性**。
本版改为白名单制——结果句必须命中**特定短语**才算数，且不得同时出现反义短语。

明确吉（白名单）：果得财 / 果于X日得财 / 果愈 / 即愈 / 母子平安 / 果得升 / 果升 / 果中 / 果得见 / 救活 / 果如其言
明确凶（白名单）：果死 / 竟死 / 死于 / 果卒 / 果至重刑 / 果于X年下狱 / 盗尽 / 分文不复 / 果败

其余一律「未明」。这样标签少但干净。
"""
import sys
import re
import json
import pathlib
import random
import collections

sys.stdout.reconfigure(encoding="utf-8")
CORPUS = pathlib.Path(r"D:\dsh\home\botharness\bots\bot-27f8ac2ca45f4f2abd8850ab8e744535\memory\divination-kit\corpus")
t = (CORPUS / "增删卜易.txt").read_text(encoding="utf-8", errors="replace")

CASE = re.compile(r"([子丑寅卯辰巳午未申酉戌亥])月([甲乙丙丁戊己庚辛壬癸][子丑寅卯辰巳午未申酉戌亥])日[，,]?占([^，。得]{1,20})[，,]?得([^\s。]{2,20})")
YAO = re.compile(r"[父母兄弟子孫妻财官鬼]{2}[子丑寅卯辰巳午未申酉戌亥][土金木水火]?[′″]")

JI_STRICT = [r"果得财", r"果於?于?\S{0,3}日?得财", r"果愈", r"即愈", r"母子平安",
             r"果得升", r"果升", r"果中", r"果得见", r"救活", r"果如其言", r"果得之"]
XIONG_STRICT = [r"果死", r"竟死", r"死於|死于", r"果卒", r"果至重刑", r"下狱",
                r"盗尽", r"分文不复", r"果败", r"而终"]

rows = []
for m in CASE.finditer(t):
    s = m.start()
    nxt = CASE.search(t, m.end())
    seg = re.sub(r"\s+", " ", t[s: nxt.start() if nxt else s + 2000])
    last = None
    for mm in YAO.finditer(seg):
        last = mm
    body = (seg[last.end():] if last else seg)[:900]
    cand = re.findall(r"[^。；]*(?:果|后竟|竟)[^。；]*[。；]", body)
    outcome = cand[0] if cand else ""
    j = any(re.search(p, outcome) for p in JI_STRICT)
    x = any(re.search(p, outcome) for p in XIONG_STRICT)
    pol = "未明" if j == x else ("吉" if j else "凶")
    rows.append({"id": len(rows) + 1, "月建": m.group(1), "日辰": m.group(2),
                 "占事": m.group(3).strip(), "卦名": m.group(4),
                 "结果句": outcome[-120:], "极性": pol})

clean = [r for r in rows if r["极性"] != "未明"]
print("总案例 %d，明确标签 %d（吉 %d / 凶 %d）" % (
    len(rows), len(clean),
    sum(1 for r in clean if r["极性"] == "吉"),
    sum(1 for r in clean if r["极性"] == "凶")))
print()
print("=== 全部明确标签逐条列出（人工核，错则作废）===")
for r in clean:
    print("id=%-3s 占%-12s 【%s】 %s" % (r["id"], r["占事"][:12], r["极性"], r["结果句"][-68:]))

ZJ = pathlib.Path(r"D:\dsh\home\botharness\bots\bot-853304d5993c4fbabc9424a4790eef97\memory\.botharness")
(ZJ / "liuyao" / "cases_v4.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
print()
print("已写 cases_v4.json")
