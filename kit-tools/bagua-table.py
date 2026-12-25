#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""bagua-table.py — 从《增删卜易》「八宫图第三」抽 64 卦装配表，并与独立期望值对账。

装卦算法需要**外部期望值**，否则只是自比。这本书 5726–10150 自带 8 宫 × 8 卦 × 6 爻的
装配表（六亲／地支／五行／阴阳／世应），作者不是我们 → 属于「代码 vs 代码之外」。
本脚本解析它，并用**另外两个独立来源**对账：

  校验 A（结构）  64 卦去重、每卦 6 爻
  校验 B（内部）  每卦恰 1 世 1 应，世应相隔 3 爻
  校验 C（八宫规律） 世位须为 6/1/2/3/4/5/4/3（本宫→游魂→归魂）
  校验 D（纳甲）  八纯卦地支须合纳甲表

**C 与 D 的期望值来自我的记忆，不是文献引文**——所以对不上时只报差异，先查是谁错，
不许直接判「书上错」。这条标注很重要：期望值来源的可靠度必须写在输出里。

用法：
    py bagua-table.py           全量对账
    py bagua-table.py --dump 乾  打印某宫解析结果
"""
import re
import sys
import os

sys.stdout.reconfigure(encoding="utf-8")

ZHI = "子丑寅卯辰巳午未申酉戌亥"
WX = "木火土金水"
# 地支→五行是固定的，所以「五行缺失」不需要猜，由地支唯一确定。
# 这一步既是补全也是校验：原文五行若与它不符，就是 OCR 错。
ZHI_WX = {"子": "水", "丑": "土", "寅": "木", "卯": "木", "辰": "土", "巳": "火",
          "午": "火", "未": "土", "申": "金", "酉": "金", "戌": "土", "亥": "水"}
# 「官鬼」漏掉过一次：64 卦只解析出 24 个完整卦，含官鬼的那一爻被整行丢弃。
# 「一个字符的过严 = 大范围漏收」，与句末句号、开头「如」是同一个错。
QIN = r"(?:父母|兄弟|子孙|妻财|官鬼|妻则|兄第)"
QIN_FIX = {"妻则": "妻财", "兄第": "兄弟"}
PALACE_RE = re.compile(r"([乾坎艮震巽离坤兑])宫八卦属([金木水火土])")
CELL_RE = re.compile(r"(?P<qin>" + QIN + r")(?P<zhi>[\u4e00-\u9fa5])(?P<wx>[" + WX + r"])?")
GUANAME_RE = re.compile(r"^[\u4e00-\u9fa5]{2,5}$")

DEFAULT_CORPUS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "corpus", "增删卜易.txt")

# 校验 C：八宫世位（本宫 6 → 一二三四五世 → 游魂 4 → 归魂 3）
SHI_EXPECT = ["6", "1", "2", "3", "4", "5", "4", "3"]
# 校验 D：八纯卦纳甲（初爻→上爻）。来自我的记忆，非文献引文。
NAJIA = {
    "乾为天": "子寅辰午申戌",
    "坎为水": "寅辰午申戌子",
    "艮为山": "辰午申戌子寅",
    "震为雷": "子寅辰午申戌",
    "巽为风": "丑亥酉未巳卯",
    "离为火": "卯丑亥酉未巳",
    "坤为地": "未巳卯丑亥酉",
    "兑为泽": "巳卯丑亥酉未",
}

# 人工核过的 OCR 错字。每条都写明**依据**，因为「理由里的数字必须出现在断言里」：
# 没有依据的修正只是一次替换，下次没人敢再动。
CORRECTIONS = {
    # 这一条我第一版把五行填成「土」，理由却写着「申属金」——理由和值自相矛盾。
    # 是「地支→五行」固定映射（校验 G）把它抓出来的，不是靠我再看一眼。
    ("乾为天", 5): ("申", "金", "乾卦纳甲子寅辰午申戌；申属金，与兄弟+金相符"),
    ("兑为泽", 6): ("未", "土", "兑卦纳甲巳卯丑亥酉未；未属土，与父母+土相符"),
    ("地火明夷", 4): ("丑", "土", "坎宫游魂世在四爻；原文『官鬼五上』＝『官鬼丑土』，丑误读为五、土误读为上"),
}


def cols(line):
    return [p.strip() for p in re.split(r"\t+|[ ]{2,}", line.rstrip()) if p.strip()]


def is_table_row(cs):
    """表格行判据：列数 ≤4 且每列短。

    没有这一条，「子孙持世」「官鬼持世」这类叙述句会被当成爻行
    （六亲+任意汉字可以命中任意散文），坤宫尾部因此多出 4 个假爻。
    """
    return bool(cs) and len(cs) <= 4 and max(len(c) for c in cs) <= 14


def parse_palace(seg):
    """返回 [(卦名, [爻单元,…])]；爻单元保持原文顺序（第 1 行＝上爻）。"""
    groups = []
    cur = None
    for line in seg.split("\n"):
        if not line.strip():
            continue
        cs = cols(line)
        if not is_table_row(cs):
            continue
        if any(re.match(QIN, c) for c in cs):
            if cur is None:
                cur = ([], [])
                groups.append(cur)
            cur[1].append(cs)
        else:
            names = [c for c in cs if GUANAME_RE.match(c)]
            if names:
                cur = (names, [])
                groups.append(cur)
    out = []
    for names, rows in groups:
        for j, nm in enumerate(names):
            out.append((nm, [r[j] for r in rows if j < len(r)]))
    return out


def parse_cell(c):
    """'父母戌土′世' → (六亲, 地支, 五行, 阴阳, 世应)"""
    m = CELL_RE.search(c)
    if not m:
        return None
    qin = QIN_FIX.get(m.group("qin"), m.group("qin"))
    zhi = m.group("zhi")
    wx = m.group("wx")
    tail = c[m.end():]
    if "、、" in tail or "″" in tail:
        yin = "阴"
    elif "、" in tail or "′" in tail:
        yin = "阳"
    else:
        yin = "?"          # OCR 丢了符号
    mark = "世" if "世" in tail else ("应" if "应" in tail else "")
    return (qin, zhi, wx, yin, mark)


def main(argv):
    corpus = DEFAULT_CORPUS
    if "--corpus" in argv:
        corpus = argv[argv.index("--corpus") + 1]
    if not os.path.exists(corpus):
        print("[FAIL] 读不到语料：%s（用 --corpus 指定）" % corpus)
        return 2
    text = open(os.path.abspath(corpus), encoding="utf-8").read()
    marks = list(PALACE_RE.finditer(text))
    if len(marks) != 8:
        print("[FAIL] 宫段 %d 个，不是 8，解析口径不对，先别用" % len(marks))
        return 1

    want = argv[argv.index("--dump") + 1] if "--dump" in argv else None
    gua = []   # [(宫, 宫内序号, 卦名, [(qin,zhi,wx,yin,mark)×6 初→上])]
    applied = []
    wxfilled = []
    wxconflict = []
    for k, m in enumerate(marks):
        start = m.end()
        end = marks[k + 1].start() if k + 1 < len(marks) else start + 1200
        parsed = parse_palace(text[start:end])
        for idx, (nm, raw) in enumerate(parsed):
            cells = [parse_cell(c) for c in raw]
            yaos = list(reversed(cells))     # 原文第 1 行＝上爻 → 反成初→上
            for i, c in enumerate(yaos):
                fix = CORRECTIONS.get((nm, i + 1))
                if c and fix and (c[1], c[2]) != (fix[0], fix[1]):
                    applied.append((nm, i + 1, c[1] + (c[2] or ""), fix[0] + fix[1], fix[2]))
                    yaos[i] = (c[0], fix[0], fix[1], c[3], c[4])
            for i, c in enumerate(yaos):
                if not c:
                    continue
                zhi_wx = ZHI_WX.get(c[1])
                if c[2] is None and zhi_wx:
                    yaos[i] = (c[0], c[1], zhi_wx, c[3], c[4])
                    wxfilled.append((nm, i + 1, c[1], zhi_wx))
                elif c[2] and zhi_wx and c[2] != zhi_wx:
                    wxconflict.append((nm, i + 1, c[1], c[2], zhi_wx))
            gua.append((m.group(1), idx, nm, yaos))
        if want and m.group(1) == want:
            print("== %s宫 属%s ==" % (m.group(1), m.group(2)))
            for idx, (nm, raw) in enumerate(parsed):
                print("  %s" % nm)
                for i, c in enumerate(reversed(raw)):
                    print("    第%d爻 %s" % (i + 1, c))

    print("")
    print("== 校验 A：结构 ==")
    print("  卦 %d 个，去重 %d 个" % (len(gua), len({g[2] for g in gua})))
    bad6 = [(g[0], g[2], len(g[3])) for g in gua if len(g[3]) != 6 or any(c is None for c in g[3])]
    print("  6 爻且每爻可解析：%d / %d" % (len(gua) - len(bad6), len(gua)))
    for p, nm, c in bad6:
        print("    缺：%s宫 %s（%s 爻）" % (p, nm, c))
    print("")

    print("== 校验 B：每卦 1 世 1 应，相隔 3 爻 ==")
    badb = []
    for p, idx, nm, ys in gua:
        marks_ = [(i + 1, c[4]) for i, c in enumerate(ys) if c and c[4]]
        shi = [i for i, mk in marks_ if mk == "世"]
        ying = [i for i, mk in marks_ if mk == "应"]
        if len(shi) != 1 or len(ying) != 1 or abs(shi[0] - ying[0]) != 3:
            badb.append((p, nm, shi, ying))
    print("  合：%d / %d" % (len(gua) - len(badb), len(gua)))
    for p, nm, s, y in badb:
        print("    %s宫 %s：世%s 应%s" % (p, nm, s, y))
    print("")

    print("== 校验 C：世位合八宫规律（期望来源＝我的记忆，非文献）==")
    badc = []
    for p, idx, nm, ys in gua:
        shi = [i + 1 for i, c in enumerate(ys) if c and c[4] == "世"]
        if not shi:
            continue
        exp = SHI_EXPECT[idx] if idx < len(SHI_EXPECT) else "?"
        if str(shi[0]) != exp:
            badc.append((p, nm, idx, shi[0], exp))
    print("  合：%d / %d" % (len(gua) - len(badc), len(gua)))
    for p, nm, i, got, exp in badc:
        print("    %s宫第 %d 卦 %s：书上世在 %d，期望 %s" % (p, i + 1, nm, got, exp))
    print("")

    print("== 校验 E：地支是否合法（不合法＝OCR 疑字，须人工核）==")
    badzhi = []
    for g in gua:
        for i, c in enumerate(g[3]):
            if c and c[1] not in ZHI:
                badzhi.append((g[2], i + 1, c[1], c[0]))
    print("  %d 爻地支不在十二支内" % len(badzhi))
    for nm, i, z, q in badzhi:
        print("    %s 第%d爻：%s%s" % (nm, i, q, z))
    print("")

    print("== 五行补全（地支→五行固定，故不需要猜）==")
    print("  由地支补全 %d 爻；原文五行与地支冲突 %d 爻" % (len(wxfilled), len(wxconflict)))
    for nm, i, z, w in wxfilled:
        print("    %s 第%d爻 %s→%s（原文五行缺失，多为『土』讹成『士』）" % (nm, i, z, w))
    for nm, i, z, w, exp in wxconflict:
        print("    [冲突] %s 第%d爻 %s 原文%s，地支推 %s" % (nm, i, z, w, exp))
    print("")

    print("== 校验 G：五行是否合法（缺或不合法＝OCR 疑字）==")
    # 校验 E 只查地支，所以 `父母辰士`（士≠土）这类五行讹字漏掉了。
    # 只查一列就只发现那一列的错——这是「判据覆盖不到的地方静默」的又一例。
    badwx = []
    for g in gua:
        for i, c in enumerate(g[3]):
            if c and (c[2] is None or c[2] not in WX):
                badwx.append((g[2], i + 1, c[0], c[1], c[2]))
    print("  %d 爻五行缺失或不合法" % len(badwx))
    for nm, i, q, z, w in badwx:
        print("    %s 第%d爻：%s%s + 五行=%s" % (nm, i, q, z, w if w else "(空)"))
    print("")

    print("== 校验 H：六亲原文错字（解析时被修正的）==")
    badqin = []
    for k, m in enumerate(marks):
        start = m.end()
        end = marks[k + 1].start() if k + 1 < len(marks) else start + 1200
        for line in text[start:end].split("\n"):
            for w in QIN_FIX:
                if w in line:
                    badqin.append((m.group(1), w, QIN_FIX[w], line.strip()[:40]))
    if badqin:
        for p, w, fix, line in badqin:
            print("    %s 宫：『%s』应为『%s』｜%s" % (p, w, fix, line))
    else:
        print("    0 处")
    print("")

    print("== 校验 D：八纯卦纳甲（期望来源＝我的记忆，非文献）==")
    badd = []
    for p, idx, nm, ys in gua:
        if nm not in NAJIA or idx != 0:
            continue
        if any(c is None for c in ys):
            badd.append((nm, "(解析不全)", NAJIA[nm]))
            continue
        got = "".join(c[1] for c in ys)
        if got != NAJIA[nm]:
            badd.append((nm, got, NAJIA[nm]))
    print("  合：%d / %d" % (len(NAJIA) - len(badd), len(NAJIA)))
    for nm, got, exp in badd:
        print("    %s：书上 %s，期望 %s" % (nm, got, exp))
    print("")

    print("== 阴阳符缺失（OCR 丢符号 = 该爻不能判阳阴）==")
    miss = [(g[2], i + 1) for g in gua for i, c in enumerate(g[3]) if c and c[3] == "?"]
    print("  %d 爻" % len(miss))
    for nm, i in miss[:10]:
        print("    %s 第%d爻" % (nm, i))
    print("== 校验 F：阴阳符 vs 卦象推得的阴阳（先验 380 爻，再补缺失）==")
    # 八卦阴阳（初→上）：1=阳 0=阴
    TRI = {
        "乾": "111", "兑": "110", "离": "101", "震": "100",
        "巽": "011", "坎": "010", "艮": "001", "坤": "000",
    }
    XIANG = {"天": "乾", "地": "坤", "雷": "震", "风": "巽",
             "水": "坎", "火": "离", "山": "艮", "泽": "兑",
             "乾": "乾", "坤": "坤", "震": "震", "巽": "巽",
             "坎": "坎", "离": "离", "艮": "艮", "兑": "兑"}

    def yinyang_from_name(nm):
        """卦名 → 六爻阴阳串（初→上）。

        卦名不都是 3 字：风泽中孚、雷山小过、山天大畜、天火同人 都是 4 字。
        第一版写成 `len(nm) == 3` 才解析，15 个 4 字卦整卦被跳过，
        于是「380 爻只对上 289」——**又是一种「长度假设比数据窄」，与句号、『如』、『官鬼』同族**。
        """
        if len(nm) >= 3 and nm[1] == "为":
            up = dn = XIANG[nm[0]]
        elif len(nm) >= 3:
            up, dn = XIANG[nm[0]], XIANG[nm[1]]
        else:
            return None
        return TRI[dn] + TRI[up]

    agree = 0
    disagree = []
    for p, idx, nm, ys in gua:
        exp = yinyang_from_name(nm)
        if exp is None or len(exp) != len(ys):
            continue
        for i, c in enumerate(ys):
            if not c or c[3] == "?":
                continue
            got = "1" if c[3] == "阳" else "0"
            if got == exp[i]:
                agree += 1
            else:
                disagree.append((nm, i + 1, c[3], "阳" if exp[i] == "1" else "阴"))
    has_sym = sum(1 for g in gua for c in g[3] if c and c[3] != "?")
    print("  书上写了符号的 %d 爻，与卦象一致 %d 爻（%.2f%%）" % (
        has_sym, agree, 100.0 * agree / has_sym if has_sym else 0))
    for nm, i, got, exp in disagree[:12]:
        print("    不一：%s 第%d爻 书上%s，卦象推 %s" % (nm, i, got, exp))
    print("")

    print("")
    print("== 人工修正已生效（每条带依据）==")
    print("  修正 %d 处 / 登记 %d 处" % (len(applied), len(CORRECTIONS)))
    for nm, i, got, exp, why in applied:
        print("    %s 第%d爻 %s → %s（%s）" % (nm, i, got, exp, why))
    unused = [k for k in CORRECTIONS if not any(k[0] == a[0] and k[1] == a[1] for a in applied)]
    if unused:
        print("  [注意] 登记了但没生效：%s" % unused)
    print("")

    if "--json" in argv:
        import json
        out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bagua-64.json")
        data = {"source": "增删卜易 八宫图第三", "note": "阴阳=阳/阴/?；第1爻=初爻",
                "gua": [{"palace": p, "index": i + 1, "name": nm,
                         "yao": [{"qin": c[0], "zhi": c[1], "wx": c[2],
                                  "yin": c[3], "mark": c[4]} for c in ys]}
                        for p, i, nm, ys in gua]}
        with open(out, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
        print("  已写出 %s（%d 卦）" % (os.path.basename(out), len(gua)))
    print("")
    print("[DONE] bagua-table 正常结束")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
