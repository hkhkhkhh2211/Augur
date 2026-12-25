#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""ownership-gate.py —— 「这一格写的是谁」的机器闸（2026-12-10 建）

## 为什么要有它

用户问「能不能彻底解决一下，感觉弄好几次了」。

弄好几次的是同一件事：
  · 位置问「她」（asks=other），抽到的牌默认归属 **self**（讲你自己），
    我照样往下写「她做出来的形状是收着」「她手上有占心思的正事」。
  · `tarot-draw.py` 里早就有 `ownership_alert()`，抽牌时会喊；
    但喊了不等于我停 —— 和「闸门存在不等于闸门在工作」是同一件事。

所以这次不再加规矩，改成一道**过不去就出不来**的闸：
  · 每条「她那一侧」的正文句，必须能追到一张 **other / relation** 的牌；
  · 追到 self 的，判 FAIL，并指名是哪一格、哪张牌。
  · 允许写的一种例外：**现实里可见的动作**（发过什么、回没回、有没有主动），
    但句子里必须出现「可核」字样，且不得出现念头动词。

## 用法

    python ownership-gate.py <稿.md> [--json]

稿子里每一格按这两种写法之一就能被识别：
    第二格，她现实里能看见的部分，审判逆位。
    2 对方 审判逆位
识别到「格 + 牌名」后，用 `牌阵登记.json` 的 asks 与 `card-ownership.json` 的 energy 对账。

## 2026-12-14 修三处 fail-open（都是「没比过」被写成了「比过并通过」）

1. **阿拉伯格号漏解析**：`split_cells()` 的中文分支只吃「第[一二三…]格」，
   `第2格，她，宝剑三逆位。` 两条写法都不匹配 → 该格根本不被解析 → 核对格数不增 →
   报「没有把 self 牌写成她」exit 0。同一句改成「第二格」就 FAIL。**格号写法不该改变结论。**
   修法：中文分支收 `第(N)格`（N 可为阿拉伯数字），盘面行分支收 1–2 位数字（十位阵如凯尔特十字有位 10）。
2. **正文取不到**：`cell_body()` 只搜「第%s格」字面。
   盘面行写法 `2 对方 宝剑三正位｜她想回来` 格被解析到了，正文却取不到 →
   念头词与「她」都看不见 → exit 0。修法：中文／阿拉伯格号互认，并认盘面行开头。
3. **无 asks 阵 fail-open**：40 个登记阵没有 `asks`，`asks_at = None` 一格都对不上，
   最后照旧输出 `applicable: True` + 0 issue + exit 0。实测 `正缘七张` +「她想回来」= exit 0。
   修法：没 `asks`、或一格都没解析到 → `applicable=False` + exit 2（**未核，不是通过**）。

退出码：0 = 没有越界；1 = 有越界；2 = 用法错／读不到数据／**未核（没得比，不等于通过）**。
"""
import json
import os
import re
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:  # noqa: BLE001
        pass

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, os.pardir))
TAROT = os.path.join(ROOT, "cells", "塔罗")
OWN_FILE = os.path.join(TAROT, "card-ownership.json")
REG_FILE = os.path.join(TAROT, "牌阵登记.json")

# 角色不随称谓变化。排除「其他」「吉他」等非代词及英文单词内部的 ta。
SUBJECT = re.compile(r'她|(?<![其吉])他|对方|(?<![a-zA-Z])ta(?![a-zA-Z])', re.I)
MENTAL = re.compile(r'\s*(?:其实|心里|觉得|认为|在想|想|不?希望|在意|不在乎|喜欢你|不喜欢)')
UNCERTAIN = re.compile(r'(?:无法判断|不能断定|不能说明|看不出|无法确认|给不出|讲不了|不能据此推断)\s*$')


def subject_issues(body, raw, idx, card):
    # 不把标题里的角色当作断语。否定和观察只对本分句有效。
    prose = body[len(raw):] if body.startswith(raw) else body
    issues = []
    for phrase in re.split(r'[，,。！？!?；;\n]|但是|可是|不过|然而|但|却', prose):
        for match in SUBJECT.finditer(phrase):
            before, after = phrase[:match.start()], phrase[match.end():]
            if UNCERTAIN.search(before) or before.endswith('不替') and after.startswith('作证'):
                continue
            thought = MENTAL.match(after)
            if thought:
                issues.append('O1 第%s格（问对方，牌是 self 的%s）出现念头词：%s%s'
                              % (idx, card, match[0], thought[0]))
            if not any(mark in phrase for mark in OBSERVABLE):
                issues.append('O2 第%s格问对方但牌是 self（%s），却写了「%s」的内容且无可见动作标记'
                              % (idx, card, match[0]))
    return issues
# 「可见动作」的合法标记
OBSERVABLE = ["可核", "发过", "回没回", "有没有主动", "看得见", "查得到"]

MAJOR = ["愚人", "愚者", "魔术师", "女祭司", "皇后", "皇帝", "教皇", "恋人", "战车",
         "力量", "隐士", "隐者", "命运之轮", "正义", "倒吊人", "死神", "节制",
         "恶魔", "塔", "星星", "月亮", "太阳", "审判", "世界"]
SUIT = ["权杖", "圣杯", "宝剑", "星币"]
RANK = ["首牌", "手牌", "二", "三", "四", "五", "六", "七", "八", "九", "十",
        "侍从", "骑士", "王后", "国王"]
CN2EN = {}   # 中文牌名 -> 英文 key（从 ownership 文件建）


def load_data():
    own = json.load(open(OWN_FILE, encoding="utf-8"))["ownership"]
    for en, v in own.items():
        CN2EN[v["name_cn"]] = en
    reg = json.load(open(REG_FILE, encoding="utf-8"))
    return own, reg


def find_spread(reg, text):
    """按稿里写的阵名找登记项。

    2026-12-10 二修：原来只认 key（tarot_relation_seven），而稿子里常写中文
    label（「关系七张」），于是识别不到 → 直接 exit=0 输出「没有把 self 牌写成她」。
    **那是假绿**：什么都没核对，却报了一个「没问题」。未识别一律 exit=2（未覆盖）。

    2026-12-10 三修：`纯塔罗关系七张` 与 `关系七张（含对方位）` 两个阵的中文名互相包含，
    按 dict 顺序取第一个会认错阵（asks 不同 → 对账结果不同）。
    改法：**先看稿里以「阵：」开头那一行**，按 label 长度从长到短匹配，最长者胜。
    """
    # 1) 优先从「阵：」行取
    m = re.search(r"阵[：:]\s*(.+)", text)
    line = m.group(1) if m else ""
    cands = []
    for key, sp in reg.items():
        if key.startswith("_") or not isinstance(sp, dict):
            continue
        label = (sp.get("label") or "").strip()
        short = label.split("（")[0].split("(")[0].strip()
        for name in {key, label, short}:
            if name and name in (line or text):
                cands.append((len(name), key, sp))
                break
    if cands:
        cands.sort(key=lambda x: -x[0])     # 最长匹配优先
        return cands[0][1], cands[0][2]
    return None, None


def split_cells(text, *, with_offsets=False):
    """抓「格 + 牌名」。返回 [(格号或位置名, 位置名, 牌中文名, 该格原文片段)]。

    2026-12-14 修：原来中文分支只认「第[一二三四五六七八九十]+格」，阿拉伯写法
    `第2格，她，宝剑三逆位。` 两条写法都不匹配 → 该格不被解析 → 结论从 FAIL 翻成
    exit 0「可以发」。**同一句话只改格号写法就改变结论，这是解析器的洞，不是判据的取舍。**
    现在中文与阿拉伯格号走同一支；盘面行数字放宽到 1–2 位（凯尔特十字有位 10）。
    """
    cells = []
    # 写法一：第二格／第2格，位置名，牌名正/逆位。
    for m in re.finditer(
            r"第([一二三四五六七八九十]+|\d{1,2})格[，,]\s*([^，,。]+)[，,]\s*([^\s，,。]+?)(正位|逆位)?[。，,]",
            text):
        row = (m.group(1), m.group(2).strip(), m.group(3).strip(), m.group(0))
        cells.append((*row, m.start()) if with_offsets else row)
    # 写法二：N 位置名 牌名正/逆位｜（盘面行）
    for m in re.finditer(r"(?m)^[ \t　]*(\d{1,2})[ \t　]+([^｜\r\n]+?)[ \t　]+([^\s｜，,。]+?)[ \t　]*(正位|逆位)?[｜，,。]", text):
        row = (m.group(1), m.group(2).strip(), m.group(3).strip(), m.group(0))
        cells.append((*row, m.start()) if with_offsets else row)
    return cells


def cell_body(text, idx, posname):
    """粗取该格正文：从该格出现处到下一个格或空行。

    2026-12-14 修两处取不到正文的洞（取不到正文 = 念头词与「她」都看不见 = 假绿）：
      ① 原来只搜「第%s格」字面，`idx` 是阿拉伯数字时搜不到（中文稿反而正常）；
      ② 盘面行写法 `2 对方 宝剑三正位｜她想回来` 里根本没有「第X格」，
         格被解析到了、正文永远取空 → exit 0。
    现在中文与阿拉伯格号互认，并额外认「行首 N 位置名」的盘面行。
    """
    cands = []
    cn = {1: "一", 2: "二", 3: "三", 4: "四", 5: "五",
          6: "六", 7: "七", 8: "八", 9: "九", 10: "十"}
    try:
        n = int(idx)
    except (TypeError, ValueError):
        n = None
    pats = [r"第%s格" % re.escape(str(idx))]
    if n is not None:
        pats.append(r"第%d格" % n)
        if n in cn:
            pats.append(r"第%s格" % cn[n])
    for p in pats:
        m = re.search(p, text)
        if m:
            cands.append(m.start())
    # 盘面行：行首 N 后跟位置名
    m = re.search(r"(?m)^\s*%s\s+%s" % (re.escape(str(idx)), re.escape(posname or "")), text)
    if m:
        cands.append(m.start())
    if not cands:
        return ""
    start = min(cands)
    rest = text[start:]
    nxt = re.search(r"\n\s*(?:第[一二三四五六七八九十\d]+格|\d{1,2}\s+\S)", rest[1:])
    seg = rest if not nxt else rest[:nxt.start() + 1]
    # 再截到空行：一格正文不会跨过段落分隔
    cut = re.search(r"\n\s*\n", seg)
    if cut:
        seg = seg[:cut.start()]
    return seg


def check(text):
    issues = []
    info = {}
    own, reg = load_data()
    key, sp = find_spread(reg, text)
    info["阵"] = key
    if not sp:
        info["结论"] = "未识别牌阵，未核对（不等于通过）"
        info["applicable"] = False
        # 2026-12-11 修：这行原来打到 stdout，与 --json 的 JSON 混排，
        # 使 check-reading.py 的 json.loads 必然失败，⑤ 永远显示「解析失败」。
        # 人读的话仍要能看到，所以走 stderr 或 --json 时不出。
        print("  [未覆盖] 认不出这是哪个阵，归属对账没做——**这不是通过**",
              file=sys.stderr)
        return issues, info, 2

    asks = sp.get("asks") or []
    positions = (sp.get("positions") or {}).get("tarot") or []
    cn_num = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5,
              "六": 6, "七": 7, "八": 8, "九": 9, "十": 10}

    # 2026-12-14 修 D3（fail-open → fail-closed）：
    # 40 个登记阵没有 asks，原来 asks_at = None → 一格都对不上 → 最后照旧
    # applicable=True + 0 issue + exit 0。实测「阵：正缘七张（寻找下一任）」+「她想回来」= exit 0。
    # 那是把「没得比」写成了「比过并通过」。没 asks 就是没得比，一律未核。
    if not asks:
        info["结论"] = "该阵没有 asks（逐位归属未登记），归属对账没得比"
        info["applicable"] = False
        print("  [未覆盖] 阵「%s」没有 asks，归属对账没做——**这不是通过**" % key,
              file=sys.stderr)
        return issues, info, 2

    ks = set()   # 本文出现过的「她刊」格号（asks=other 且牌是 self）
    parsed = 0   # 真的解析到「格 + 牌名」并查到归属的格数
    for idx, posname, card_cn, raw, offset in split_cells(text, with_offsets=True):
        en = CN2EN.get(card_cn)
        # 2026-12-11 修：split_cells 的非贪婪组会把「逆位／正位」吞进牌名，
        # 于是 CN2EN 查不到，整格被静默跳过——塔罗稿的标准写法恰好都带正逆位。
        # 负例（_neg4.md 修前返回 ok:true）证明这条必须补。
        if not en:
            stripped = re.sub(r'(正位|逆位)$', '', card_cn.strip())
            en = CN2EN.get(stripped)
        if not en:
            continue
        energy = own[en]["energy"]
        n = cn_num.get(idx)
        if n is None:
            try:
                n = int(idx)
            except ValueError:
                continue
        parsed += 1
        # 计数器放在 continue 之前：原来写在循环尾，「这一格已明写给不出」时
        # 会被 declared_giveup 的 continue 跳过，info 里少一个格，读报告的人以为没解析到。
        info["核对格数"] = info.get("核对格数", 0) + 1
        asks_at = asks[n - 1] if 0 < n <= len(asks) else None
        if asks_at == "other" and energy == "self":
            ks.add(n)
            # 从这次匹配的起点查找，避免同号段落都指向第一格。
            body = cell_body(text[offset:], idx, posname)
            issues.extend(subject_issues(body, raw, idx, card_cn))

    info["self牌冒充她的格"] = sorted(ks)
    if ks:
        info["这些格应写的"] = "这一格给不出她的信息，只写你自己；或只写她现实里可见、且带「可核」的动作"

    # 2026-12-14 修 D3 第二半：有 asks 但一格都没解析到，同样是「没得比」。
    # 原来这种情况下 info 里连「核对格数」都没有，却输出 applicable=True + exit 0。
    if parsed == 0:
        info["结论"] = "一格都没解析到「格 + 牌名」，归属对账没得比（稿里要写「第一格」或「1 位置名 牌名」）"
        info["applicable"] = False
        print("  [未覆盖] 没解析到任何「格 + 牌名」，归属对账没做——**这不是通过**",
              file=sys.stderr)
        return issues, info, 2

    info["applicable"] = True
    return issues, info, (0 if not issues else 1)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 1:
        print("用法: python ownership-gate.py <稿.md> [--json]")
        return 2
    path = args[0]
    if not os.path.exists(path):
        print("文件不存在: %s" % path)
        return 2
    text = open(path, encoding="utf-8").read()
    issues, info, code = check(text)
    if "--json" in sys.argv:
        print(json.dumps({"file": path, "ok": code == 0, "issues": issues, "info": info},
                         ensure_ascii=False, indent=1))
    else:
        print("文件: %s" % path)
        for k, v in info.items():
            print("  %s: %s" % (k, v))
        if issues:
            print("越界 %d 项:" % len(issues))
            for i in issues:
                print("  -", i)
        elif code == 0:
            print("归属对账：没有把 self 牌写成她")
    return code


if __name__ == "__main__":
    sys.exit(main())
