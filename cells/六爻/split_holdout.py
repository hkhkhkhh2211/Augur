# -*- coding: utf-8 -*-
"""切分：开发集（已用 23 例）冻结，另取未用过的案例作测试集。

## 纪律
1. 开发集 = 此前 23 例，**已冻结，不许再改**。
2. 测试集 = 从 145 例中本文件未出现过的，**只取一次、只跑一次、跑完不许回头调参**。
3. 本脚本只负责「切」和「打印原文供人工定标」，**不打印引擎预测**，
   避免我定标时被预测带偏（防止标签向引擎靠拢）。
"""
import sys
import re
import json
import pathlib

sys.stdout.reconfigure(encoding="utf-8")
CORPUS = pathlib.Path(r"D:\dsh\home\botharness\bots\bot-27f8ac2ca45f4f2abd8850ab8e744535\memory\divination-kit\corpus")
t = (CORPUS / "增删卜易.txt").read_text(encoding="utf-8", errors="replace")

CASE = re.compile(r"([子丑寅卯辰巳午未申酉戌亥])月([甲乙丙丁戊己庚辛壬癸][子丑寅卯辰巳午未申酉戌亥])日[，,]?占([^，。得]{1,20})[，,]?得([^\s。]{2,20})")
YAO = re.compile(r"[父母兄弟子孫妻财官鬼]{2}[子丑寅卯辰巳午未申酉戌亥][土金木水火]?[′″]")

# 开发集用过的 23 例（占事+月日作指纹），已冻结
DEV = {
    ("辰", "戊申", "父近病"), ("卯", "戊寅", "父官事已拟重罪"),
    ("辰", "丙申", "弟癌症业已临危"), ("寅", "庚戌", "求财"),
    ("酉", "丙寅", "谒贵"), ("寅", "丙申", "官之升迁"),
    ("午", "丁未", "弟被讼吉凶"), ("寅", "丁酉", "开铺面"),
    ("午", "戊辰", "妹临产吉凶"), ("申", "戊午", "病"),
    ("申", "甲辰", "兄病"), ("申", "丙子", "出门"),
    ("未", "丁巳", "已悔婚还可成否"), ("巳", "戊戌", "财"),
    ("午", "丙辰", "出外经商贸易财如何"), ("酉", "乙未", "子久出不归生死如何"),
    ("寅", "庚申", "子痘症"), ("丑", "丁酉", "父出外一载无音"),
    ("午", "丙寅", "主病"), ("辰", "乙卯", "求财"),
    ("卯", "壬辰", "候文书何日得"), ("卯", "丙辰", "父病"),
    ("戌", "癸亥", "本年冬今得关差否"),
}

ms = list(CASE.finditer(t))
pool = []
for k, m in enumerate(ms):
    key = (m.group(1), m.group(2), m.group(3).strip())
    if key in DEV:
        continue
    s = m.start()
    nxt = ms[k + 1].start() if k + 1 < len(ms) else s + 2000
    seg = re.sub(r"\s+", " ", t[s:nxt])
    last = None
    for mm in YAO.finditer(seg):
        last = mm
    body = (seg[last.end():] if last else seg)[:400]
    # 只保留带明确结果词的，减少人工量
    if not re.search(r"(果|后竟|竟|卒|死|愈|得财|升|中|败|尽|不成)", body):
        continue
    pool.append({
        "idx": k + 1, "月": m.group(1), "日": m.group(2),
        "占事": m.group(3).strip(), "卦名": m.group(4),
        "段": body,
    })

print("未用过的候选：%d 例" % len(pool))
print()
# 打印前 34 条供人工定标（不打印引擎预测）
sel = pool[:34]
for r in sel:
    print("[%03d] %s月%s日 占%s 得%s" % (r["idx"], r["月"], r["日"], r["占事"], r["卦名"]))
    print("   %s" % r["段"][:260])
    print()

pathlib.Path(r"D:\dsh\home\botharness\bots\bot-853304d5993c4fbabc9424a4790eef97\memory\.botharness\liuyao\holdout_pool.json").write_text(
    json.dumps(sel, ensure_ascii=False, indent=1), encoding="utf-8")
print("已写 holdout_pool.json（%d 条），开发集 23 例已冻结。" % len(sel))
