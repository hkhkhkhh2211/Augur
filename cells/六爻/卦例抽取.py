# -*- coding: utf-8 -*-
"""六爻·把《增删卜易》183 个卦例抽成结构化题库。

这是给六爻建「断准」仪器的第一步：古籍卦例 = 输入（月建日辰+卦+六爻）+ 
输出（原书断语与应验）。

抽取字段：
  id, 月建, 日辰, 占事, 卦名, 变卦, 世爻位置, 应爻位置, 六爻原文, 后续断语片段

用法：产出 JSON 存到 .botharness/liuyao/cases_183.json，
并在托布仓库生成一份可读清单。
"""
import sys
import re
import json
import pathlib

sys.stdout.reconfigure(encoding="utf-8")
ZJ = pathlib.Path(r"D:\dsh\home\botharness\bots\bot-853304d5993c4fbabc9424a4790eef97\memory\.botharness")
CORPUS = pathlib.Path(r"D:\dsh\home\botharness\bots\bot-27f8ac2ca45f4f2abd8850ab8e744535\memory\divination-kit\corpus")
t = (CORPUS / "增删卜易.txt").read_text(encoding="utf-8", errors="replace")

PAT = re.compile(r"([子丑寅卯辰巳午未申酉戌亥])月([甲乙丙丁戊己庚辛壬癸][子丑寅卯辰巳午未申酉戌亥])日[，,]?占([^，。得]{1,20})[，,]?得([^\s。]{2,20})")

rows = []
for m in PAT.finditer(t):
    yue, ri, shi, gua = m.group(1), m.group(2), m.group(3).strip(), m.group(4)
    seg = t[m.start():m.start() + 700]
    # 世/应位置：数一数「世」字前有几个六亲
    yao_chunk = seg[:seg.find("断")] if "断" in seg[:400] else seg[:400]
    shi_pos = ying_pos = None
    # 六爻按自下而上列出；这里只能记录原文里的相对次序
    marks = [(mm.group(0), mm.start()) for mm in re.finditer(r"[世应]", yao_chunk)]
    rows.append({
        "id": len(rows) + 1,
        "月建": yue, "日辰": ri, "占事": shi, "卦名": gua,
        "世应标记": "".join(x for x, _ in marks),
        "原文片段": re.sub(r"\s+", " ", seg)[:260],
    })

print("抽到卦例：%d" % len(rows))
print("占事类别前 15：")
import collections
c = collections.Counter(r["占事"][:4] for r in rows)
for k, v in c.most_common(15):
    print("  %-6s %d" % (k, v))

(ZJ / "liuyao").mkdir(parents=True, exist_ok=True)
(ZJ / "liuyao" / "cases_183.json").write_text(
    json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
print()
print("已写 %s" % (ZJ / "liuyao" / "cases_183.json"))
