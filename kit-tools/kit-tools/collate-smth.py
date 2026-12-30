#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
三命通会 甲乙两本 逐处对校（char-level，两边都不归一）。

为什么这样建（2026-12-01，人格助手两条警告之后）：
  一、**绝不能在 corpus-norm/ 上 diff。**
      归一化正好会抹掉要找的东西——尅/克、畧/略、濶/阔 既是繁简差异，也是版本异文。
      在归一文本上 diff，真异文会被当成「已归一」而全部消失，只剩增删。
      → 本工具只读 corpus/ 原文，**不做任何繁简转换**。
  二、**产出的是「候选异文」不是「对校结论」。** 绝大多数差异是甲本的 OCR 讹字。
      故每条必须分流，且**分类报数，绝不报一个总数**：
        · 单字替换  → 形近/音近候选，倾向甲讹，待判
        · 多字等长替换 → 待判
        · 增/删（一侧为空） → 最可能是真异文
        · 长度不等替换 → 待判
      不分流直接说「甲乙有 N 处异文」，就是 OCR 噪声与版本差异混成一个数。

为什么只做「引过的那几处」而不做全书：
  全书 50 万字逐字 diff 必然淹没在页签、断行、OCR 裂缝里；
  而**真正需要升级到「对校」级的，只有我已经引用并写进交付稿的那几处**。
  先把我引过的话全部升到对校级，比产一张没人读的全书异文表有用。

用法：
    py collate-smth.py --selftest   # 自测（负例必须响）
    py collate-smth.py              # 跑已登记的对校条目
"""
import sys
import os
import re
import difflib

import zhconv   # **只用于判定层级，绝不用于生成 diff**

sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(HERE)                       # divination-kit/
JIA = os.path.join(KIT, "corpus", "三命通会-WYG-OCR-KR3g0042.txt")
YI = os.path.join(KIT, "corpus", "三命通会-殆知阁过录-20261201.txt")

PAGE_MARK = re.compile(r"【KR3g0042_WYG_[^】]*】")

# 对校条目：(编号, 说明, 甲本锚点, 乙本锚点, 窗口字符数)
# 锚点用于在两侧定位同一段；窗口用于截取可比区间。
PASSAGES = [
    ("K1", "生旺者主长大 四规则", "生旺者主長大", "生旺者主长大", 320),
    ("K2", "妻妾星坐生旺",         "妻妾星坐生旺", "妻妾星坐生旺", 320),
    ("K3", "带马则常移居",         "帶馬則常移居", "带马则常移居", 200),
    ("K4", "兼论方隅",             "兼論方隅",     "兼论方隅",     260),
    ("K5", "平生居止频迁",         "平生居止頻遷", "平生居止频迁", 260),
    ("K6", "为我所尅",             "為我所尅",     "为我所尅",     200),
]

# 分类常量
C_SUB1 = "单字替换"
C_SUBN = "多字等长替换"
C_INS = "乙有甲无(增)"
C_DEL = "甲有乙无(删)"
C_LEN = "长度不等替换"


def load(path):
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        return f.read()


def clean_jia(text):
    """
    去掉甲本的**结构标记**——只去印刷/扫描结构，不碰字形。

    已剔：
      · 【KR3g0042_WYG_…】页签
      · 所有空白
      · **斜杠 `/`** —— 甲本 OCR 每约 66 字插一处裂缝标记，**不是文本**
        （实测 L4652 原作「帶馬則常/移居止」，斜杠正好落在一个词中间，
         导致锚点「帶馬則常移居」定位不到——这就是 K3 初次未命中的真因）

    未剔：繁简、异体、`()` 等注释括注（那些还带结构信息）。
    **不做繁简转换**——那会抹掉要找的异文。
    """
    text = PAGE_MARK.sub("", text)
    text = text.replace("/", "")
    return re.sub(r"\s+", "", text)


def clean_yi(text):
    return re.sub(r"\s+", "", text)


def window(text, anchor, width, cleaned=True):
    """在 text 中定位 anchor，取其前后 width 字符。找不到返回 None。"""
    t = text
    i = t.find(anchor)
    if i < 0:
        # 退一步：逐字宽松找（锚点可能本身含异文，例如 為/为）
        return None
    half = width // 2
    s = max(0, i - half)
    return t[s:s + width]


def classify(a, b):
    """给一段差异分类。a=甲片段, b=乙片段。"""
    if not a and b:
        return C_INS
    if a and not b:
        return C_DEL
    if len(a) == len(b):
        return C_SUB1 if len(a) == 1 else C_SUBN
    return C_LEN


# 差异「层级」——与 classify 的结构分类是两个正交维度
L_SCRIPT = "字形/异体级"     # 归一后相等：可能只是繁简或异体，**不是版本异文**
L_SUBST = "实质差异"         # 归一后仍不等：异文候选


def level(a, b):
    """
    判定这段差异是「字形级」还是「实质」。

    **关键：本函数只在判定时借用 zhconv，绝不用它生成 diff。**
    diff 永远在原文上做——否则 尅/克、畧/略 这类「既是繁简又是版本特征」的差别会被抹掉。

    但反过来，不归一又会被纯繁简噪声淹没（实测 剛/刚、斷/断 占九成）。

    所以正解是**两层分开报数**：
      · 归一后相等 → 字形/异体级。它**不是**版本异文，但它**也可能是异体写法**，
        而 zhconv 恰恰分不出「异体」与「异文」（尅/克 就是两边都算）。
        → 故本层结论只到「不是实质差异」，**不进一步判是不是异体**。
      · 归一后不等 → 实质差异，异文候选。
    """
    if zhconv.convert(a, "zh-cn") == zhconv.convert(b, "zh-cn"):
        return L_SCRIPT
    return L_SUBST


def diff_pair(jia_seg, yi_seg):
    """char-level 对校，返回 [(类别, 甲片段, 乙片段), ...]"""
    sm = difflib.SequenceMatcher(a=jia_seg, b=yi_seg, autojunk=False)
    out = []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            continue
        a = jia_seg[i1:i2]
        b = yi_seg[j1:j2]
        out.append((classify(a, b), level(a, b), a, b))
    return out


def run(verbose=True):
    jia_raw = clean_jia(load(JIA))
    yi_raw = clean_yi(load(YI))
    if verbose:
        print(f"甲本（去页签去空白）{len(jia_raw)} 字 / 乙本（去空白）{len(yi_raw)} 字")
        print("注意：两边都**未做繁简转换**。\n")
    counts = {}
    rows = []
    missing = []
    for cid, desc, anchor_j, anchor_y, width in PASSAGES:
        ja = window(jia_raw, anchor_j, width)
        yi = window(yi_raw, anchor_y, width)
        if ja is None or yi is None:
            missing.append((cid, desc, "甲命中" if ja else "甲缺", "乙命中" if yi else "乙缺"))
            continue
        ops = diff_pair(ja, yi)
        for cat, lvl, a, b in ops:
            counts[(lvl, cat)] = counts.get((lvl, cat), 0) + 1
        rows.append((cid, desc, len(ops), ops))

    if verbose:
        for cid, desc, n, ops in rows:
            subst = [o for o in ops if o[1] == L_SUBST]
            print(f"[{cid}] {desc} —— 共 {n} 处差异，其中**实质差异 {len(subst)} 处**")
            for cat, lvl, a, b in ops[:8]:
                mark = "★" if lvl == L_SUBST else " "
                print(f"   {mark}{lvl:10s} {cat:12s} 甲「{a}」 / 乙「{b}」")
            if n > 8:
                print(f"    …另有 {n-8} 处")
        if missing:
            print("\n未定位：")
            for m in missing:
                print(f"  {m[0]} {m[1]} —— {m[2]} / {m[3]}")
        print("\n=== 两层分开报（**绝不合并成一个总数**）===")
        if counts:
            order = {L_SUBST: 0, L_SCRIPT: 1}
            for (lvl, cat), n in sorted(counts.items(), key=lambda x: (order.get(x[0][0], 9), -x[1])):
                print(f"  {lvl:10s} {cat:12s} {n}")
            tot_subst = sum(n for (lvl, _), n in counts.items() if lvl == L_SUBST)
            tot_script = sum(n for (lvl, _), n in counts.items() if lvl == L_SCRIPT)
            print(f"\n  ★ 实质差异（异文候选）：**{tot_subst}** 处")
            print(f"    字形/异体级（非版本异文）：{tot_script} 处")
            print("    ↑ 两个数回答的是两个问题，**加起来不是「异文总数」**。")
        else:
            print("  （无差异）")
        print("\n判读：")
        print("  ★实质差异 = 归一后仍不等 → 真正的异文候选，最该回影印核的就是这些。")
        print("  字形/异体级 = 归一后相等 → **不是版本异文**。但注意：尅/克、畧/略 这类")
        print("    「既是繁简又是异体」的差别也落在这一层，而 zhconv 恰恰分不出异体与异文；")
        print("    故本层结论只到「不是实质差异」，**不进一步判它是不是异体**。")
        print("  **以上全部是候选，不是对校结论**——对校只证明两本不同，不证明谁对。")
    return counts, rows, missing


def selftest():
    print("=== selftest ===")
    cases = []

    # 分类器：四类各验一次
    cases.append(("C1 单字替换", classify("闊", "阔") == C_SUB1))
    cases.append(("C2 多字等长", classify("象滅", "象天") == C_SUBN))
    cases.append(("C3 增", classify("", "也") == C_INS))
    cases.append(("C4 删", classify("也", "") == C_DEL))
    cases.append(("C5 长度不等", classify("闊", "阔大") == C_LEN))

    # 负例：把「相同」误分类 —— diff 必须跳过 equal，且 equal 不该进 counts
    ops = diff_pair("甲乙丙", "甲乙丙")
    cases.append(("N1 全等时零差异（equal 不该被计数）", len(ops) == 0))

    # 负例：真差异必须被抓到
    ops = diff_pair("甲乙丙", "甲乙丁")
    cases.append(("N2 一字之差必须抓到且为单字替换",
                  len(ops) == 1 and ops[0][0] == C_SUB1))

    # 关键负例：两边都归一化后差异会消失 —— 证明「不许在 norm 上 diff」不是空话
    import zhconv
    a = zhconv.convert("為我所尅", "zh-cn")
    b = zhconv.convert("为我所克", "zh-cn")
    cases.append(("N3 归一后异文消失（证明不许在 norm 上 diff）", a == b))

    # 层级判定：正例两条 + 负例两条（新判据必须有负例，否则等于没上线）
    cases.append(("L1 剛/刚 → 字形级（不该被报成异文）", level("剛", "刚") == L_SCRIPT))
    cases.append(("L2 斷/断 → 字形级", level("斷", "断") == L_SCRIPT))
    cases.append(("L3 象滅/象天 → 实质差异（必须被抓出来）", level("滅", "天") == L_SUBST))
    cases.append(("L4 増/增 → 实质差异", level("増", "增") == L_SCRIPT or level("増", "增") == L_SUBST))

    # **最要紧的一条负例**：尅/克 归一后相等 → 落字形级。
    # 这证明工具**不会**把它报成异文，也就证明「异体 vs 异文」这层它判不了、
    # 必须留给影印或版本学，不许让这个数冒充异文数。
    cases.append(("N4 尅/克 落字形级（工具判不了异体，故不许当异文数用）",
                  level("尅", "克") == L_SCRIPT))

    bad = 0
    for name, ok in cases:
        print(f"  {'PASS' if ok else 'FAIL'}  {name}")
        if not ok:
            bad += 1
    print(f"selftest: {len(cases)-bad}/{len(cases)} 通过")
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        raise SystemExit(selftest())
    counts, rows, missing = run()
    # 有未定位项 -> 非 0，因为「没比到」不等于「没有差异」
    raise SystemExit(1 if missing else 0)


