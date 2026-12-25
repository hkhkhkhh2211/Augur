#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check-quotes.py — 核对卡片里的引文是否逐字出现在原文里。

为什么要有这个工具（2026-11-30）：
    我手写过「9 条里 4 条命中、8 条未命中」——4+8=12≠9，因为我把两次运行的数
    拼成了一句：条数取第二次（9），命中/未命中取第一次（4/8，那次是 12 条）。
    **手写的对账数字，是今晚被抓到次数最多的一种假。** 所以对账数字由脚本出，不手写。

用法：
    python check-quotes.py --card <卡片.md> --corpus <原文.txt>
    python check-quotes.py --card-dir <目录> --corpus <原文.txt>     # 目录下所有 .md

判定：
    卡片里「…」内长度 ≥ MINLEN 的串，视为引文；必须逐字出现在原文里。
    命中 → PASS；未命中 → FAIL，并给出可能原因（含加粗标记 / 转述套引号）。

退出码：0 = 全部引文逐字命中；1 = 有未命中或读不到文件。
"""
import argparse
import os
import re
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:  # noqa: BLE001
        pass

MINLEN = 6

# 元层（use–mention）：一行里同时在讨论「引号／归一／规则／口径」这些东西，
# 那它很可能是在**讨论符号本身**，不是在引用原文。2026-11-30 同事指出：
# 「讨论一个符号时，用代码标它，不要用它」——但讲规则的文档免不了要用到它，
# 所以工具需要这一档，否则分母会被元层引用污染。
# 哪类文件该有引文，**路径里就写着**，不必交给人记得加开关。
# 2026-11-30 同事指出：可选开关的默认值决定它会不会被用；
# **松的默认不给失败留痕迹，严的默认会留一条失败记录。**
NO_QUOTE_KINDS = ("总览", "状态", "参考", "规格", "README", "工序单", "章目", "契约")


def should_require_quotes(path, force_on, force_off):
    """**名字用来提醒，不用来免责。**

    2026-11-30 同事实测：同一份内容只改文件名，就能从「必须有引文」变成「免引文」——
    而改名是最廉价的改动，**不需要理解规则，只需要起个名字**。
    所以启发式只能产生提示，**豁免必须来自一次显式决定**（--no-require-quotes）。

    今晚启发式已经误判过三次（blockquote/含原文判引文、元词判元层、文件名判文档类型），
    三次都是同一个动作：**用启发式替代显式约定。**
    """
    if force_on:
        return True, "显式 --require-quotes"
    if force_off:
        return False, "显式 --no-require-quotes（这是一次决定，不是自动判定）"
    base = os.path.basename(path)
    for k in NO_QUOTE_KINDS:
        if k in base:
            return True, ("**仍然是严**：文件名含「%s」看起来像状态类，"
                          "但那只是提示——若确实无需引文，请加 --no-require-quotes" % k)
    return True, "默认严：非状态类文档必须有引文"


META_WORDS = ("归一", "反引号", "引号", "规则", "口径", "格式", "分隔符", "占位符")

# 第五类不是引文档，是**写作缺陷**：一行里明说了「这是我方转述／不是原文」，
# 却仍给那串加了引号——**声明和形式打架**。
# 2026-11-30 同事指出：正确修法不是加判据把它归到某档，是**别给它引号**。
# 所以这里只报警（[SUSPECT]），不改判分档，让它留在该在的失败里。
PARAPHRASE_WORDS = ("转述", "不是原文", "非字面", "我方")


def self_fingerprint():
    """工具自身的指纹。**默认值是接口的一部分**——改它等于让此前所有实测结论静默失效，
    所以每条输出都要能回答「这是哪个版本的工具给的数」。"""
    import hashlib
    try:
        with open(os.path.abspath(__file__), "rb") as f:
            return hashlib.sha256(f.read()).hexdigest().upper()[:8]
    except OSError:
        return "????????"


def norm(x):
    # 只做一件事：把连续空白折成一个空格。
    # 英文底本按 70 字符折行，跨行引文逐字比永远不命中；折叠空白不会掩盖任何字母错误。
    return re.sub(r"\s+", " ", x).strip()

QUOTE_RE = re.compile(r"「([^」\n]{%d,})」" % MINLEN)
# 短引用：<MINLEN 的「」。**不判对错，但必须报数**——
# 「有多少东西没被检查」这一格现在是空的，而空的那一格会被读成零。
SHORT_RE = re.compile(r"「([^」\n]{1,%d})」" % (MINLEN - 1))


def diagnose(q):
    hints = []
    if "**" in q:
        hints.append("引文里混进了加粗标记（**）——原文里不会有它")
    if q.startswith("如") and not q.startswith("如甲") and len(q) < 14:
        hints.append("疑似自造引文，请对原文确认")
    return hints


def check(card_path, corpus_text):
    # 对象标识：数字必须绑到「哪一版稿子」。
    # 语料有指纹、断言有 SHA256、新鲜度有 checkedAt——**卡片是唯一还没有标识的一环**，
    # 于是它是唯一「数会漂而你不知道它漂了」的地方（2026-11-30 同事指出）。
    import hashlib
    with open(card_path, "rb") as fb:
        blob = fb.read()
    md = blob.decode("utf-8")
    fp = hashlib.sha256(blob).hexdigest().upper()[:8]
    # 只核「被当作原文引用」的那部分：blockquote 行（> 开头）或含「原文」的行。
    # 2026-11-30 第一版把所有 「」 都当引文，115 条里报 91 条未命中——**那不是判据，是探针**：
    # 卡片里还有提问、术语、我自己的转述，它们本来就不在原文里。误报率 100% 的检查会被关掉。
    # 2026-11-30 同事指出：这里原来把不符合条件的行**静默跳过**，只报一个总数。
    # 那是漏检，不是误报——漏检不报警，输出照样 exit=0、照样 0 未命中。
    # 修法：跳过的必须逐条打出来，否则「跳过 5 处」永远无法判断跳对了没有。
    #
    # 约定（替代启发式）：**原文引文一律写成 > 「…」**；正文里不出现「」。
    # 约定一旦成立，就没有「需要跳过」的东西，分母自动稳定。
    lines = md.split(chr(10))
    quotes, skipped_list, meta, suspect = [], [], [], []
    short = []
    for no, ln in enumerate(lines, 1):
        found = QUOTE_RE.findall(ln)
        short.extend(QUOTE_RE.sub("", ln) and SHORT_RE.findall(ln) or [])
        if not found:
            continue
        if any(w in ln for w in PARAPHRASE_WORDS):
            suspect.extend((no, q) for q in found)   # 声明了转述却用引号：写作缺陷
            continue
        if any(w in ln for w in META_WORDS):
            meta.extend((no, q) for q in found)     # 元层引用：不进引文分母
            continue
        # 入范围的三种写法（都是「这确实是在引原文」的信号）：
        #   1) blockquote 行（> 「…」）
        #   2) 行内含「原文」
        #   3) 引文紧跟冒号（…：「…」）——冒号后接引号就是我引出原文的写法
        colon_q = re.findall(r"：\s*「([^」\n]{%d,})」" % MINLEN, ln)
        if ln.lstrip().startswith(">") or "原文" in ln or colon_q:
            quotes.extend(found)
        else:
            for q in found:
                skipped_list.append((no, q))
    skipped = len(skipped_list)
    bad, soft, exact = [], [], []
    ncorpus = norm(corpus_text)
    for q in quotes:
        if q in corpus_text:
            exact.append(q)
        elif norm(q) in ncorpus:
            soft.append(q)      # 归一后 = **不是逐字**。单列一档，绝不并进「命中」。
        else:
            bad.append(q)
    print("卡片：%s" % os.path.basename(card_path))
    print("  对象：%d B／%d 字／SHA256 前8 %s —— 数字与本指纹绑定，稿子一改指纹就变"
          % (len(blob), len(md), fp))
    if short:
        print("  [SHORT] %d 条短引用（<6 字，不检查）：%s"
              % (len(short), "、".join("「%s」" % x for x in short[:6])))
    print("  引文 %d 条／逐字 %d／[NORMALIZED] %d／未命中 %d"
          "（另跳过 %d 处、[META] %d 处，均逐条列出）"
          % (len(quotes), len(exact), len(soft), len(bad), skipped, len(meta)))
    for no, q in suspect:
        print("  [SUSPECT] L%d %s —— 该行已声明是转述，却用了引号；**转述不该有引号**" % (no, q[:40]))
    for no, q in meta:
        print("  [META] L%d %s —— 该行在讨论符号/规则，不计入引文分母" % (no, q[:44]))
    for no, q in skipped_list:
        print("  [跳过] L%d %s" % (no, q[:50].replace(chr(10), " ")))
    for q in soft:
        print("  [NORMALIZED] %s" % q[:56].replace("\n", " "))
    for q in bad:
        print("  **未命中** %s" % q[:60].replace("\n", " "))
        for h in diagnose(q):
            print("      · %s" % h)
    return len(quotes), len(bad), len(soft), len(suspect), len(short)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--card")
    ap.add_argument("--card-dir")
    ap.add_argument("--corpus", required=True)
    ap.add_argument("--require-quotes", action="store_true",
                    help="强制要求有引文（默认已按文件名自动判定）")
    ap.add_argument("--no-require-quotes", action="store_true",
                    help="强制不要求引文（覆盖自动判定）")
    ap.add_argument("--allow-normalized", action="store_true",
                    help="接受「空白归一后才命中」（英文底本折行时用）；不加则 exit=3")
    args = ap.parse_args()
    try:
        with open(args.corpus, encoding="utf-8") as f:
            corpus = f.read()
    except OSError as e:
        print("[FAIL] 读不到原文：%s" % e)
        return 1

    cards = []
    if args.card:
        cards.append(args.card)
    if args.card_dir:
        for name in sorted(os.listdir(args.card_dir)):
            if name.endswith(".md"):
                cards.append(os.path.join(args.card_dir, name))
    if not cards:
        print("[FAIL] 没给 --card 或 --card-dir")
        return 1

    require_flag, require_why = should_require_quotes(
        cards[0], args.require_quotes, args.no_require_quotes) if len(cards) == 1 else (False, "多卡模式：只核已有引文，不查「该不该有引文」（目录里混着工序单/参考表）")
    print("工具：check-quotes.py SHA256 前8 %s" % self_fingerprint())
    print("要求引文：%s（%s）" % ("是" if require_flag else "否", require_why))
    print("口径（读这一行就不必猜）：")
    print("  · 引文＝「」内长度 ≥%d 的串" % MINLEN)
    print("  · 入范围＝blockquote 行／行内含『原文』／冒号紧跟引号；其余行里的「」跳过**并逐条列出**")
    print("  · 篇名、术语、我自己的转述如果落在被跳过的行里，**不计入引文**")
    print("  · 同一句重复出现按**次数**计，每次各核一遍（不去重）")
    print("  · **空白折叠**：连续空白折成一个空格后仍比对（英文底本折行用），此情形会单独标注")
    print("  · 本工具只判『是否逐字出现在原文』，不判该不该引用")
    print()



    total_q = total_bad = total_soft = total_susp = total_short = 0
    for c in cards:
        q, b, sf, sp, sh = check(c, corpus)
        total_q += q
        total_bad += b
        total_soft += sf
        total_susp += sp
        total_short += sh
    print("\n=== 合计：卡片 %d／引文 %d 条／未命中 %d／[NORMALIZED] %d ===" % (len(cards), total_q, total_bad, total_soft))
    print("（这些数字由本脚本输出，不写进卡片正文——手写的对账数字会漂）")
    if total_q == 0:
        print("\n[EMPTY] 本文件不含（≥%d 字的）可核引文——这**不是**「引文全对」。" % MINLEN)
        if total_short:
            print("  另有 %d 条短引用没检查；状态表这类文档**根本不该用这个符号**。" % total_short)

    # 多条同时成立时，退出码按「**需要人做什么**」排序，不按代码里的判断顺序。
    # 2026-11-30 同事实测：EMPTY 先 return，把 SUSPECT 那条必须改的吞了——
    # 调用方只看到一个数字，那个数字必须代表最该被处理的那件事。
    #   4 SUSPECT   稿子有错        必须改
    #   1 未命中     引文引错        必须改
    #   3 NORMALIZED 跨行需标注      看一眼
    #   5 EMPTY      没有可核引文    通常不用动（状态表本来就没有）
    if total_bad:
        print("\n[EXIT1] 有 %d 条引文在原文里找不到——必须改。" % total_bad)
        return 1
    if total_susp:
        print("\n[EXIT4] 有 %d 处「声明为转述却加了引号」——这是写作缺陷：**转述不该有引号**。"
              % total_susp)
        print("  修法不是让工具放过，是把那串的「」去掉。")
        return 4
    if total_soft and not args.allow_normalized:
        print("\n[EXIT3] 有 %d 条只在空白归一后命中——它们不是逐字引文（多半是跨行）。"
              % total_soft)
        print("  若这类底本本来就按行折行、且你接受归一核对，加 --allow-normalized 后视为通过。")
        print("  **不默认放过，是因为「归一」就是「先做减法再比对」——那次结论是减法会掩盖差异。**")
        return 3
    if total_q == 0 and require_flag:
        print("  [REQUIRE-QUOTES] 本文件被判定为必须有引文（%s），但一条也没有 → exit=5" % require_why)
        return 5
    return 0


if __name__ == "__main__":
    # 统一出口打信标：**任何**返回路径都留痕，包括「发现问题后提前退出」。
    # 2026-11-30：原来只有全干净那条路打 [DONE]，于是「跑到一半被杀」和
    # 「跑完并发现 1 处」在输出末尾长得一样。
    _code = main()
    print("[DONE] check-quotes 正常结束（exit=%d；这一行不在，就是没跑完）" % _code)
    sys.exit(_code)
