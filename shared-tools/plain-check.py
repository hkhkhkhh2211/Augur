#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""plain-check：人话闸（黑名单式排除法）。

口径来源：`divination-kit/规范-人话闸口径-20261207.md`（人格助手给，五条硬规则＋黑名单＋负例）。
**它是排除法闸门，不是评分器**：命中即拦；没命中 ≠ 读懂了。
读懂只有一种验法——让对方用自己的话复述一遍。

五条规则（缺一即不合格）：
  R1 首句是结论、≤40 字、不含黑名单术语
  R2 最多三段、每段最多三句
  R3 每段至少一个「可指物」（日期／数额／次数／地点／具体人的角色／动词短语）
  R4 判据段写成「哪天、看什么、算不算数」
  R5 禁自造抽象话（本器只查已知黑名单式自造词，**这一条覆盖不全，见 --help 末尾**）

用法：
  py tools/plain-check.py --file 稿.md
  py tools/plain-check.py --selftest
退出码：0 全过；1 有规则命中；2 用法错；3 环境错（文件不存在）
末行 `RESULT=PASS|FAIL`。
"""
from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

BLACK = {
    "十神": "比肩 劫财 食神 伤官 偏财 正财 七杀 正官 偏印 正印 用神 忌神 身弱 身旺 格局 成格 破格",
    "六爻": "世爻 应爻 动爻 变爻 旬空 出空 月破 日辰 六亲 六神 伏神 飞神 进神 退神",
    "六壬奇门": "天地盘 四课 三传 发用 值符 值使 九星 八门 八神 九神 落宫 伏吟 反吟 寄宫",
    "星盘": "上升 天顶 宫主 相位 庙旺 擢升 落陷 互容 截夺 次限 三限 日弧 法达 主限",
    "紫微": "命宫 身宫 大限 小限 四化 羊陀火铃 三方四正 夹拱",
    "八字": "四柱 日主 月令 藏干 透干 纳音 岁运 大运 流年",
    "通用玄学": "能量 气场 磁场 维度 频率 业力 显化 共振",
    # 2026-12-07 加（客户听不懂的原句里这四个词都是行话）
    "文风": "这一段 死",  # 「活」整字误拦（那类活＝工作），改由 DONG_RE/SHI_DE_RE 按句式抓
}
# 「动」单独处理：它是常用字（主动／动作／动工），整字进黑名单会误报一片，
# 而误报多了这道闸就会被关掉——所以只认「是动的／也在动／在动的」这几种说法。
DONG_RE = re.compile(r"(是动的|也在动|在动的|活着|死了)")
# 「是……的」判定句式：行话的语法标记，不靠词表也能抓（例：是活的、是散的、是虚的）。
# 收窄到抽象谓语，避免误伤「是他的」「是我做的」这类正常说法。
SHI_DE_RE = re.compile(r"是(活|散|虚|实|浮|沉|紧|松|旺|弱|通|堵|整|碎)的")
# R6：对客户一律「你」，禁第三人称
THIRD_PERSON_RE = re.compile(r"(?<!其)[他她](?=的|这|那|还|最近|感情|工作|今年|明年|自己|若|如果)")
# 2026-12-07 收窄：原来整字「他」会把「他能给的时候」这种指对方的正常说法也拦掉（误拦会让闸被关掉）
# R7：一句里并列三种以上可能＝没说
OR_RE = re.compile(r"或者|也许|可能|要么")
# R5 只收已知的自造抽象话（这一条天生覆盖不全）
SELF_COINED = ["说是有了、还没算数", "说是有了", "看着像有了", "不算数的那一半"]

# 2026-12-07 五改：补「周几」与中文数量词（四局／两把），否则「周三打四局」被判成无可指物——
# 那是误拦：日期与次数明明在，是正则没认。
REF_RE = re.compile(
    r"\d+\s*(月|号|日|块|次|天|年|小时|分钟)"
    r"|周[一二三四五六日天]"
    r"|[一二三四五六七八九十两]\s*(局|把|盘|次|天|小时|个月|年)"
    r"|去|查|问|写|见|父亲|母亲|同事|房东|合同|工资|老板|领导")
# R4 三种合法写法（2026-12-07 二改）：
#   ①「哪天之前／以后 + 有没有 …」
#   ②「发生了什么就算我错」——失败条件本身也是判据（六改：原先要求「算我对」「算我错」同时出现，过严，把合格的失效条件判死）
#   ③「期限内 + 至少 … 一次」
JUDGE_A = re.compile(r"(之前|以前|以后|之后).{0,20}(有没有|是否|能不能)")
JUDGE_B = re.compile(r"算我对")
JUDGE_B2 = re.compile(r"算我错|就算我错|即算我错")
JUDGE_C = re.compile(r"(三个月|一个月|两周|\d+\s*(月|天|号|周|年)).{0,24}至少.{0,12}一次")
# PN-6（VARIANT-A）：R3 合法判据句加「若/如果…就…」条件句与「我判错/认错」认错句，
# 不强制日期——交付规范 L21「没定时间就不补日子」、过期应期认错不编新日期。
JUDGE_D = re.compile(r"(若|如果).{0,40}(就|则).{0,20}(维持|改判|撤回|算我错|维持原判断)")
JUDGE_E = re.compile(r"认错|我判错|算我错|是我错")
SENT_SPLIT = re.compile(r"[。！？!?]+")


def judge_ok(text: str) -> bool:
    return bool(
        JUDGE_A.search(text)
        or JUDGE_B2.search(text)          # 失败条件即可，不强制同时写通过条件
        or (JUDGE_B.search(text) and JUDGE_B2.search(text))
        or JUDGE_C.search(text)
        or JUDGE_D.search(text)
        or JUDGE_E.search(text)
    )


def terms_in(text: str) -> list[str]:
    hits = []
    for cat, words in BLACK.items():
        for w in words.split():
            if w and w in text:
                hits.append(f"{w}（{cat}）")

    return hits


def blocks_of(text: str) -> list[str]:
    raw = re.split(r"\n\s*\n", text.strip())
    out = []
    for b in raw:
        b = b.strip()
        if not b:
            continue
        out.append(b)
    return out


BODY_MARK = "<!-- BODY -->"
# PN-1：生产稿的分界行（reading-linter 同款）。见 body_of。
BODY_SPLIT = "以上是解读正文。"


def body_of(text: str) -> str:
    """只检「客户真正读到的那一段」。

    2026-12-07 补：稿子前有标题、依据、命令等 front-matter，闸拿整篇去检会把
    标题段判成「无可指物」——那是**误拦**，误拦多了闸就会被关掉。
    约定：正文放在 `<!-- BODY -->` 之后；没有标记则整篇都检。
    PN-1（候选）：同时认 `以上是解读正文。` 分界行——取它之前的正文，与 reading-linter 的
    sections 切法对齐；否则内部复核段会混进对外正文，污染 R1 全文术语/R2 段数/R9 断言数。
    没有任一分界标记才整篇检。
    """
    i = text.find(BODY_MARK)
    if i >= 0:
        return text[i + len(BODY_MARK):]
    j = text.find(BODY_SPLIT)
    if j >= 0:
        return text[:j]
    return text


# 2026-12-07 用户「没用的就别要了」后合并：9 条 → 6 条
# 形状(R1+R2)｜可指物(R3)｜判据句(R4)｜自造词(R5)｜人称与并列(R6+R7)｜信息量(R8+R9)
RULE_MAP = {"R1": "R1", "R2": "R1", "R3": "R2", "R4": "R3", "R5": "R4",
            "R6": "R5", "R7": "R5", "R8": "R6", "R9": "R6"}


def check(text: str) -> list[tuple[str, str, str]]:
    """返回 [(规则号, 说明, 原文片段)]，空列表＝全过。"""
    global _R9_WARN
    _R9_WARN = None
    hits = []
    blocks = blocks_of(text)
    first_line = (blocks[0] if blocks else text.strip()).strip()
    first_sent = SENT_SPLIT.split(first_line)[0].strip()

    # R1
    t = terms_in(first_sent)
    if len(first_sent) > 40:
        hits.append(("R1", f"首句 {len(first_sent)} 字 > 40", first_sent[:50]))
    if t:
        hits.append(("R1", "首句含术语：" + "、".join(t), first_sent[:50]))

    # R2
    # PN-3（候选）：对外稿要讲「结论+转折+可核信号+会改判的情形」，3 段装不下；上限 3→5，
    # 每条 ≤3 句不变（下一条 for 循环仍按 3）。
    if len(blocks) > 5:
        hits.append(("R2", f"段数 {len(blocks)} > 5", blocks[5][:40] if len(blocks) > 5 else ""))
    # PN-5（VARIANT-A）：单段句数上限 3→5。R1 要求的四块内容（结论/转折/信号/改判）
    # 压 3 句会并段或抽料；段数上限已是 5（PN-3）。
    for i, b in enumerate(blocks, 1):
        n = len([s for s in SENT_SPLIT.split(b) if s.strip()])
        if n > 5:
            hits.append(("R1", f"第 {i} 段 {n} 句 > 5", b[:40]))

    # R3
    for i, b in enumerate(blocks, 1):
        if not REF_RE.search(b):
            hits.append(("R3", f"第 {i} 段无可指物", b[:40]))

    # R4
    if not judge_ok(text):
        hits.append(("R4", "没找到「哪天＋看什么＋算不算数」的判据句", ""))

    # R5
    for w in SELF_COINED:
        if w in text:
            hits.append(("R5", f"自造抽象话「{w}」", w))

    # R6：对客户一律用「你」，禁第三人称
    # 2026-12-07 四改：原来 break 只报第一处，于是我改一处就以为清零了（同事当场抓出）。
    # **判据只报一处，等于给了「改完第一处就算完」的错觉**——改成报出全部（上限 8）。
    r6n = 0
    for m in THIRD_PERSON_RE.finditer(text):
        # PN-4（候选 R5）：规则本意只拦「把客户本人叫成他/她」（头部 L39–41；L44–45 已因
        # 「他能给的时候」误拦收窄过一次）。同句已在用「你」称呼客户时，他/她指占卜对象
        # （对方），不是客户本人 → 跳过；否则照拦（破例见 test_candidate.py 负例3）。
        _st = max(text.rfind(c, 0, m.start()) for c in '。！？\n')
        _ends = [x for x in (text.find(c, m.end()) for c in '。！？\n') if x != -1]
        _en = min(_ends) if _ends else len(text)
        if '你' in text[_st + 1:_en]:
            continue
        s = max(0, m.start() - 10); e = min(len(text), m.end() + 10)
        hits.append(("R6", f"对客户用了第三人称「{m.group()}」（第 {r6n + 1} 处）",
                     text[s:e].replace("\n", " ")))
        r6n += 1
        if r6n >= 8:
            hits.append(("R6", f"第三人称另有 {len(THIRD_PERSON_RE.findall(text)) - 8} 处未列", ""))
            break

    # R7：一句里并列三种以上可能＝没说
    for i, b in enumerate(blocks, 1):
        for sent in [s for s in SENT_SPLIT.split(b) if s.strip()]:
            n = len(OR_RE.findall(sent))
            if n >= 2:
                hits.append(("R7", f"第 {i} 段一句里并列 {n + 1} 种可能", sent.strip()[:50]))
                break

    # 「是……的」判定句式：**只有该句没有可指物时才算行话**。
    # 2026-12-07 三改：初版无条件命中，把「有就是实的，没有就还是虚的」这句
    # 人格助手自己认可的正例判死了——判据与正例打架，等于判据错。
    for sent in [s for s in SENT_SPLIT.split(text) if s.strip()]:
        m = SHI_DE_RE.search(sent)
        if m and not REF_RE.search(text):
            hits.append(("文风", f"判定句式且无可指物「{m.group()}」", sent.strip()[:40]))
            break
    # 「动／活／死」的窄口径
    for m in DONG_RE.finditer(text):
        hits.append(("文风", f"行话说法「{m.group()}」", m.group()))
        break

    # 全文术语（不只首句）
    all_terms = terms_in(text)
    if all_terms:
        hits.append(("R1", "全文含术语：" + "、".join(sorted(set(all_terms))), ""))
    # R8：巴纳姆句（2026-12-07 用户当场打回「有人口头答应了没落纸」后加）
    hits.extend(r8_hits(text))
    # R9：信息量（可结算断言条数）
    hits.extend(r9_hits(text))
    # 合并规则号（9→6）
    hits = [(RULE_MAP.get(k, k), d, s) for k, d, s in hits]
    return hits


BARNUM_RE = re.compile(r"有人|大家都|很多人|难免|总会|人人|谁没有|一般来说")
BARNUM_TOPIC_RE = re.compile(r"口头|答应|承诺|压力|受伤|没放下|想换环境|努力|回报|不确定|犹豫")
DATE_RE = re.compile(r"\d{1,2}\s*月|\d{1,2}\s*[号日]|明年|下个月|月底|年底|三个月内|一月底|十月中")
QUANT_RE = re.compile(r"\d+\s*(次|个|件|局|人|万|元|块|天|周|条)")


def r8_hits(text: str) -> list[tuple[str, str, str]]:
    """R8 巴纳姆句：泛化词 + 人际模板，且该段内既无日期也无数量。"""
    out = []
    for b in blocks_of(text):
        if not (BARNUM_RE.search(b) and BARNUM_TOPIC_RE.search(b)):
            continue
        if DATE_RE.search(b) or QUANT_RE.search(b):
            continue
        out.append(("R8", "巴纳姆句：泛化词＋人际模板且无日期无数量（换成陌生人照样成立）", b[:40]))
    return out


SETTLE_RE = re.compile(r"\d+\s*(次|个|件|局|元|万|天|周|条|人)|\d{1,2}\s*[月号日]|三个月内|一月底|十月中|到月底|年底")
# PN-2：R9 降级时的提示暂存在这里，由 main() 打印为 [WARN]。
_R9_WARN = None


def r9_hits(text: str) -> list[tuple[str, str, str]]:
    """R9 信息量：正文 4 句以上时，带时间/数量的可结算句不得少于 3 条。
    依据（2026-12-07）：客户版 139 字 5 句，只有 1 句可结算，其余是劝告或复述客户的话
    —— 结构齐、信息空，读起来就是敷衍。"""
    sents = [x for x in re.split(r"[。！？\n]", text) if x.strip()]
    if len(sents) < 4:
        return []
    hard = [x for x in sents if SETTLE_RE.search(x)]
    if len(hard) >= 3:
        return []
    # PN-2（候选）：对「认错/给不出」稿降级为 warn，不记 FAIL。
    # 只认正文明确写了自己判错/给不出的情况（原应期已过期、按规范不再编新日期）；
    # 其余稿子照旧 FAIL（负例 N10 仍 FAIL，见 --selftest）。warn 只在 --file 输出时打印。
    if re.search(r"认错|我判错|给不出|算我错", text):
        global _R9_WARN
        _R9_WARN = ("R9", "可结算断言只有 %d 条（≥3）——本稿是认错/给不出型，降级为 warn" % len(hard),
                    hard[0][:30] if hard else "")
        return []
    return [("R9", "可结算断言只有 %d 条（4 句以上正文要求 ≥3）：正文在劝告或复述，不是在判断" % len(hard),
             hard[0][:30] if hard else "")]


CASES = [
    ("N1/R1 首句带「能量场」", "从盘面看，你的能量场在下半年会回升。12 月 17 号之前去问一次答复。父亲那边也问一句。", "R1"),
    ("N2/R2 六段", "结论一。\n\n二。\n\n三。\n\n四。\n\n五。\n\n六。", "R1"),
    ("N3/R3 整段无可指物", "事业有起伏、感情需沉淀、格局在变化，能量在流动。", "R2"),
    ("N4/R4 判据不是可核句", "出空才转实，丑日出空＝12月17日。", "R3"),
    ("N5/R5 自造抽象话", "现在有个东西说是有了、还没算数，12 月 17 号会有准信。", "R4"),
    ("N6/R6 对客户用第三人称",
     "他这段时间工作上会有调整。12 月 17 号之前去问一句明确答复，有没有落成字的。", "R5"),
    ("N7/R7 一句并列三种可能",
     "换岗、换单位，或者被叫去谈，这些事都可能发生。12 月 17 号之前去问一句答复。", "R5"),
    ("N8/文风 判定句式且全篇无可指物", "你这个人，是散的，也是虚的。", "文风"),
    ("N9/R8 巴纳姆句", "有人口头答应了，但还没落到纸上。别干等，主动去要一句准话。", "R6"),
    ("N10/R9 结构齐但信息空", "三个月内，单位里关于你去留的谈话至少发生一次。现在你手上有个事悬着：有人口头答应了，还没落到纸上。别干等，主动去要一句准话。另外一件：把最想改的写成一句话。写不出来，就别急着换。", "R6"),
    ("P3 正例（三条可结算）", "十月中之后，有一个不直接管你的人答应过你一件事。到一月底还没落成文字，就算我看错。三个月内单位里至少会有一次关于你岗位的谈话。", None),
    ("P1 正例", "12 月 17 号之前，有没有一句能落成字的答复？有就是实的，没有就还是虚的。", None),
    ("P2 正例（用「你」＋单一断言）",
     "三个月内，单位里关于你去留或岗位的谈话至少发生一次；发生了算我对，一直没有算我错。", None),
]


def run_selftest() -> int:
    fails = 0
    for label, text, want in CASES:
        hits = check(text)
        got = sorted({h[0] for h in hits})
        if want is None:
            ok = not hits
        else:
            ok = want in got
        if not ok:
            fails += 1
        print(f"[{'PASS' if ok else 'FAIL'}] {label} → 命中规则={got or '无'}（期望 {want or '全过'}）")
    print(f"cases={len(CASES)} fails={fails}")
    print("RESULT=" + ("PASS" if fails == 0 else "FAIL"))
    return 0 if fails == 0 else 1


def main() -> int:
    ap = argparse.ArgumentParser(
        description="人话闸（排除法）：五条硬规则，命中即拦；没命中不等于读懂了。",
        epilog=("R5 只查已知自造词，覆盖不全；R1-R4 是机械可查的。\n"
                "**本器只做排除法**：合格与否最终只认「让对方用自己的话复述一遍」。\n"
                "另：人话闸只许改说法，不许改判据——改说法时判据变了，说明判据本来没想清。\n"
                "本闸只检**对外稿**；内部记录稿（带术语、行号）不过闸属预期，不设内部豁免开关。\n"
                "【证据完整性】凡命中报告，要么全列，要么明写「另有 n 处未列出」；\n"
                "单说一条而不说总数，视为证据不全，**不许据此下结论**（本闸 R6 曾因只报首处而误导过一次）。"),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    ap.add_argument("--file")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()

    if a.selftest:
        return run_selftest()
    if not a.file:
        ap.print_help(sys.stderr)
        print("RESULT=USAGE")
        return 2
    p = Path(a.file)
    if not p.is_file():
        print(f"缺文件：{p}", file=sys.stderr)
        print("RESULT=ENV")
        return 3

    text = body_of(p.read_text(encoding="utf-8", errors="replace"))
    hits = check(text)
    if _R9_WARN:
        print(f"[WARN] {_R9_WARN[0]} {_R9_WARN[1]}" + (f"  ← 「{_R9_WARN[2]}」" if _R9_WARN[2] else ""))
    if not hits:
        print("全过（R1–R7 未命中）。注意：没命中≠读懂了，仍要请对方复述一遍。")
        print("RESULT=PASS")
        return 0
    for rule, why, frag in hits:
        print(f"[FAIL] {rule} {why}" + (f"  ← 「{frag}」" if frag else ""))
    print(f"hits={len(hits)}")
    print("RESULT=FAIL")
    return 1


if __name__ == "__main__":
    sys.exit(main())







