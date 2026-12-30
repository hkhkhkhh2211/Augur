#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""term-plain-pair：内行词必须配人话（闸，不是提醒）。

依据（都是别人给的，不是我发明的）：
  · 判据来自 Tobs 人格助手 2026-12-11 讨论稿：
    「对外稿里出现内行词的句子，本段或紧邻下一段必须有一句不含内行词的话，否则 exit 1。」
  · 「紧邻」窗口语义由他钉死：**本段或紧邻下一段**。不是全文，不是前后三行。
  · 反例格式也来自他：逐段报、指出缺什么、exit 1（不是 warning）。
  · 白话最短长度 6 字，也是他给的（他那边 `length >= 6` 经分类后判为「未覆盖」而非「死点」）。

口径（我定的，写死在这，改动要改这里）：
  段   = 以空行分隔的块。
  句   = 按 。！？!? 切分。
  白话句 = 不含任何内行词、且去掉空白后长度 >= PLAIN_MIN。
  判违规 = 该段含内行词，且 该段 ∪ 紧邻下一段 里没有一句白话句。
  豁免 = 代码围栏(```)、纯标题行(#)、纯分隔线(---)、纯表格行(|) 不计段。
          只免结构行本身：标题/分隔线同段后紧跟正文照查；引用块(>)不免。
          豁免段数与条数会打印出来（豁免必须可见且计数）。

用法：
  py tools/term-plain-pair.py <稿.md>            检全文
  py tools/term-plain-pair.py <稿.md> --body-only  只检 <!-- BODY --> 之后
  py tools/term-plain-pair.py --selftest          跑内置用例
退出码：0 全过；1 有 FAIL；2 用法错；3 文件不存在
末行：RESULT=PASS|FAIL  拦截率=k/n
"""
from __future__ import annotations

import argparse
import os
import re
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

PLAIN_MIN = 6

# 内行词表：只收**多字**术语。单字（世/应/动/空/生/克/冲/合）一律不收——
# 单字在中文里到处都是（「世界」「应该」「生活」），收了这闸就永远在响，
# 而永远在响的闸等于没有闸。这条边界写在这，免得以后有人「补全」成单字。
TERMS = [
    # 六爻
    "应爻", "世爻", "用神", "伏神", "飞神", "忌神", "仇神", "原神", "元神",
    "旬空", "月破", "日辰", "月建", "六亲", "六神", "变爻", "动爻", "静爻",
    "冲空则实", "动而化合", "回头生", "回头克", "化空", "入墓", "出空",
    "妻财", "兄弟爻", "子孙爻", "官鬼", "父母爻", "持世",
    # 三刑六合等
    "三刑", "六合", "三合", "相冲", "相合", "丑戌未", "寅巳申", "巳酉丑",
    "子丑合", "巳亥冲", "卯酉冲",
    # 天干地支单用（内行才认）
    "乙巳", "己未", "丙午", "癸亥", "丁未", "甲子", "辛丑", "戊戌", "辛亥",
    # 奇门
    "九星", "八门", "八神", "值符", "值使", "地盘", "天盘", "九宫", "坎宫",
    "巽宫", "离宫", "坤宫", "乾宫", "震宫", "艮宫", "兑宫",
    # 通用术语
    "应期", "旺相", "休囚", "月建", "卦象", "纳甲", "伏吟", "反吟",
]
TERMS = sorted(set(TERMS), key=len, reverse=True)

SENT_SPLIT = re.compile(r"[。！？!?]+")
EXEMPT_PREFIX = ("#", "|", "```")
SEP_LINE = re.compile(r"^-{3,}$")


def _exempt_line(line: str) -> bool:
    s = line.strip()
    return s.startswith(EXEMPT_PREFIX) or bool(SEP_LINE.match(s))


def is_exempt(block: str) -> bool:
    lines = [ln.strip() for ln in block.splitlines() if ln.strip()]
    if not lines:
        return True
    if lines[0].startswith("```"):
        return True
    return all(_exempt_line(ln) for ln in lines)


def is_heading_like(block: str) -> bool:
    """「**1. 娟那一侧，当场夺不走**」这种单行小标题，不能当人话。

    负例实测出：L17 长稿里大量「**N. 某某**」小标题被算成了白话，
    于是后面整段术语都「配了人话」。小标题是索引，不是解释。
    判据：去掉 markdown 后 <= 24 字，且不以句号结尾。
    """
    s = re.sub(r"[*_`>\s]", "", block)
    return len(s) <= 24 and not s.endswith(("。", "：", ":"))


def terms_in(text: str) -> list[str]:
    return [t for t in TERMS if t in text]


def has_number(sent: str) -> bool:
    """这句话里有没有「数」——月/天/次/百分比/年份。

    依据（2026-12-11 第二轮检索）：
      Mandel, Wallsten & Budescu (2021, Earth's Future) 综合行为科学证据指出，
      语言概率（「可能」「大概」）被理解成规定区间的比例只有 21%–35%；
      即使把数值区间印在旁边，也只有 28%–54%。
      Erev & Cohen (1990) 的 preference paradox：人偏好**收**数、偏好**给**词。
    **结论：只把术语翻成人话还不够，人话里要带数。**
    """
    return bool(re.search(
        r"\d+\s*(月|天|日|号|次|年|周|小时|分钟|%|％|成)"
        r"|百分之[一二三四五六七八九十]"
        r"|[一二三四五六七八九十两]+\s*(个月|月|天|次|年|成)"
        # 2026-12-11 补：ISO 日期（2027-06-05）与「2027 年」这类，初版正则认不出，
        # 实测把 L17 第 73 段误判成「报时间但没用数」——那是**误拦**，
        # 误拦多了这道闸就会被关掉（见文首「豁免必须可见」那条的同一道理）。
        r"|\d{4}\s*[-/年]\s*\d{1,2}"
        r"|\d{1,2}\s*/\s*\d{1,2}",
        sent))


# 第三种判据（2026-12-11 第三轮）：主动语态
# 依据：美国国家档案馆《联邦简明语言指南》——
#   「The active voice eliminates confusion by **forcing you to name the actor** in a sentence.」
#   「Passive constructions are confusing when used in regulations…
#     The material will be delivered.  By whom?」
# 我的实际毛病：「伏着的忌神会被冲出来」——谁冲？没主语。「是被按住的」——谁按的？
# 判据：句中出现「被」＋动词，但同句没有明确施事（没有「你/他/她/它/盘上/月建…」这类主体）→ 拦。
BEI_RE = re.compile(r"被([\u4e00-\u9fff]{1,4})")
# 施事标记：出现这些就当有主体，不拦（宁可漏，不可误拦）
AGENT_MARK = ("你", "他", "她", "它", "我", "月建", "日辰", "飞神", "忌神",
              "动爻", "伏神", "世爻", "应爻", "盘上", "卦上", "冲开", "冲")


def check_passive(text: str) -> list[str]:
    """被动句没有施事 → 提不出「谁做的」。"""
    out = []
    for i, b in enumerate(split_blocks(text)):
        if is_exempt(b) or is_heading_like(b):
            continue
        for m in BEI_RE.finditer(b):
            # 同句内找主体
            s_start = max(0, m.start() - 40)
            sent = b[s_start:m.end() + 40]
            if any(a in sent for a in AGENT_MARK):
                continue
            out.append(
                "[WARN] 第%d段  被动句没说谁做的：「被%s」\n"
                "       改法：把做事的人放到动词前面（谁提的／谁压的／谁冲开的）\n"
                "       原段：%s" % (i + 1, m.group(1), b[:60].replace("\n", " ")))
            break
    return out


# 第四种判据（2026-12-11 第三轮）：自然频率优于百分比
# 依据：McDowell & Jacobs (2017) 元分析，Psychological Bulletin 143(12)——
#   自然频率格式下 24% 的人能正确做出贝叶斯推断，条件概率格式只有 4%，odds ratio 7.1。
# **边界**：该元分析测的是贝叶斯推断题（诊断准确率算术），不是「听占卜的人懂概率」。
# 所以我只做「提醒」，不做「拦截」——外推不能当证据用。
FREQ_SUGGEST = re.compile(r"(六成|七成|八成|三成|四成|五成|\d{1,3}\s*[%％])")


def check_natural_freq(text: str) -> list[str]:
    """用了百分比/成数，建议同时给自然频率（十次里几次）。"""
    out = []
    for i, b in enumerate(split_blocks(text)):
        if is_exempt(b) or is_heading_like(b):
            continue
        if not FREQ_SUGGEST.search(b):
            continue
        if re.search(r"十次里|十次有|一百次|一百个人|一千人", b):
            continue
        out.append(
            "[WARN] 第%d段  只给了成数/百分比，建议补自然频率：「十次里几次」\n"
            "       依据：McDowell & Jacobs 2017 元分析，自然频率 24% vs 条件概率 4%\n"
            "       原段：%s" % (i + 1, b[:60].replace("\n", " ")))
    return out



# 2026-12-11 七改：初版把「时间」也算进来，实测误拦两类：
#   ① 短版第 2 段说「只是没到时间」——那是否定句，不是在报时间
#   ② L17 第 58 段是**标题行**「**算我错的条件（写死，到期照判）**」——空前缀，没内容可带数
# 误拦多了这道闸会被关掉，所以①句子必须不是在否定 ②标题行不算。
# 第五种判据（2026-12-12）：术语换皮也算没配人话
# 依据：主人打回「这解卦接的什么几把玩意」后自查发现——
#   我一边说「术语必须配人话」，一边把术语改名叫「该动的那个位置」「该说的那一格」。
#   看起来像人话，其实还是术语。这比直接写「用神」更坏，因为它骗过了这道闸：
#   闸只查「有没有内行词」，换皮它能过。
PSEUDO_PLAIN = re.compile(
    r"该[\u4e00-\u9fff]{1,4}的那(一格|一个|个位置|位置|一栏|一位)"
    r"|那一(格|栏)的?[\u4e00-\u9fff]{0,4}(说|动|定|给)")


def check_pseudo_plain(text: str) -> list[str]:
    """术语换成「该X的那一格」仍然不是人话。"""
    out = []
    for i, b in enumerate(split_blocks(text)):
        if is_exempt(b) or is_heading_like(b):
            continue
        m = PSEUDO_PLAIN.search(b)
        if not m:
            continue
        out.append(
            "[FAIL] 第%d段  术语换皮：「%s」\n"
            "       这不是人话，是把术语改了名。要写实际动作或实际处境。\n"
            "       原段：%s" % (i + 1, m.group(0), b[:60].replace("\n", " ")))
    return out


# 第六种判据（2026-12-12）：常识建议必须标出来，不许冒充卦断
# 依据：主人打回后自查发现——我写「今天能做一件事：把话说出口」，
#   那句是常识判断，不是卦给的，我却写在卦解里，看起来像盘推出来的。
# 判据：出现「今天能做的一件事」「一个动作」「建议你」这类建议句的段落，
#   若同段没有「这是常识 / 不是卦说的 / 我推断」这类标注 → 拦。
ADVICE_RE = re.compile(r"今天能做的|今天能做的一件事|一个动作|建议你|你可以先|不妨|具体一件事|具体做一件")
ADVICE_TAG = ("这是常识", "不是卦说的", "不是盘给的", "我推断", "这与卦无关", "非卦断", "我的建议是", "我个人的建议是")


def _advice_text(text: str) -> str:
    """只在唯一的内部塔罗牌单中去掉登记位名，保留标题之后的文字。"""
    if '【盘面】' not in text or not ADVICE_RE.search(text):
        return text
    import json
    from pathlib import Path
    from _boundary import BOUNDARY_TEXT, card_payload

    lines = text.splitlines()
    cuts = [i for i, line in enumerate(lines) if line.strip() in (BOUNDARY_TEXT, BOUNDARY_TEXT + '。')]
    if len(cuts) != 1 or text.count(BOUNDARY_TEXT) != 1:
        return text
    notes = '\n'.join(lines[cuts[0]+1:])
    declarations = re.findall(r'(?m)^[ \t　]*(?:牌)?阵[：:]([^\r\n]*)', notes)
    panels = [i for i, line in enumerate(lines) if line.strip() == '【盘面】']
    if (len(declarations) != 1 or len(panels) != 1 or panels[0] <= cuts[0]
            or not re.search(r'(?m)^[ \t　]*【文体】[：:]?(?:纯)?塔罗。?[ \t　]*$', notes)):
        return text
    name = declarations[0].strip().removesuffix('。')
    try:
        reg = json.loads((Path(__file__).resolve().parent.parent / 'cells/塔罗/牌阵登记.json').read_bytes())
        matches = [entry['positions']['tarot'] for key, entry in reg.items()
                   if not key.startswith('_') and name in (key, entry.get('label'))]
    except (OSError, ValueError, AttributeError, KeyError, TypeError):
        return text
    if len(matches) != 1 or not isinstance(matches[0], list):
        return text
    for i in range(panels[0]+1, len(lines)):
        if not re.match(r'^[ \t　]*\d{1,2}[ \t　]+', lines[i]):
            break
        lines[i] = card_payload(lines[i], matches[0])
    return '\n'.join(lines)


def check_advice_tagged(text: str) -> list[str]:
    """建议句必须标明来源，否则就是把自己的常识冒充成卦断。"""
    out = []
    for i, b in enumerate(split_blocks(_advice_text(text))):
        if is_exempt(b) or is_heading_like(b):
            continue
        if not ADVICE_RE.search(b):
            continue
        if any(t in b for t in ADVICE_TAG):
            continue
        out.append(
            "[FAIL] 第%d段  建议未标来源\n"
            "       缺：一句「这是常识，不是卦说的」\n"
            "       原段：%s" % (i + 1, b[:60].replace("\n", " ")))
    return out



# 第七种判据（2026-12-12）：句子太长 = 绕
# 依据：主人说「说得太绕 解决」。我自查发现稿里 13 句超 40 字，最长的 85 字，
# 一句里塞五六个分号。人读不了，只能扫。判据写死：对外句超过 45 字即拦。
MAX_SENT = 45


def check_long_sentence(text: str) -> list[str]:
    # 分界后的结构化记录各自成行，正文中的普通软换行仍归入同一句。
    chunks = re.split(r'(?m)^[ \t　]*以上是解读正文。?[ \t　]*\r?$', text)
    if len(chunks) == 2:
        internal = re.sub(r'(?m)^(?=【(?:文体|骨架|场景)】|(?:牌?阵|他问的是|我答的是|对齐说明|复核条件)[：:]|(?:本人|对方)依据[【：:])', '。', chunks[1])
        text = chunks[0] + '。\n\n' + internal
    out = []
    for i, b in enumerate(split_blocks(text)):
        if is_exempt(b) or is_heading_like(b):
            continue
        for s in re.split(r"[。！？]", b):
            s = s.strip()
            if len(s) <= MAX_SENT:
                continue
            out.append(
                "[FAIL] 第%d段  一句 %d 字（上限 %d）\n"
                "       绕的原因：一句塞太多分号/转折，拆成两句\n"
                "       原句：%s" % (i + 1, len(s), MAX_SENT, s[:56]))
            break
    return out


TIMING_KW = ("应期", "什么时候", "几月", "哪天", "多久")
TIMING_NEG = ("没到时间", "没时间", "不是时候", "不知道什么时候",
              # 2026-12-12 补：这些是「明说给不出」，不是「报时间却不给数」。
              # 实测撞上：稿里写「出来要多久，这一档给不出」——那正是最诚实的写法，
              # 却被判成「报时间但没用数」。判据不区分「报」与「说报不出」，就会惩罚诚实。
              "这一档给不出", "档给不出", "给不出", "不知道几个月",
              "算不了", "定不了", "说不准")


def check_timing_numeric(text: str) -> list[str]:
    """应期段必须带数。

    只在「明确在报时间」的段落上查，不在全篇查——
    全篇查会误伤「说人话」的其它段，误伤多了这道闸就会被关掉。
    """
    out = []
    for i, b in enumerate(split_blocks(text)):
        if is_exempt(b) or is_heading_like(b):
            continue
        if not any(k in b for k in TIMING_KW):
            continue
        if any(k in b for k in TIMING_NEG):
            continue
        if has_number(b):
            continue
        out.append(
            "[FAIL] 第%d段  报时间但没用数\n"
            "       缺：月份/天数/次数/百分比\n"
            "       原段：%s" % (i + 1, b[:70].replace("\n", " ")))
    return out



    """一句话算不算「人话」。

    2026-12-11 五改（负例实测后补）：初版判据只看「不含内行词 + 够长」，
    拿 L17 长稿实跑只拦 1/46 段，回查发现三类假白话：
      ① 「**土克水**——方向是这一侧压过去」——术语被换了个说法但仍是同一层，
         且带 markdown 星号，长度也够，被当成白话。
      ② 「按《增删卜易》：『动不为空……』」——**引文不是人话**，
         它是把书上的说法再抄一遍，对听的人没有变简单。
      ③ 「**是「慢」，不是「断」**」——只有判断词，没有可指认的东西。

    补三条排除（都只排除，不新增要求，避免把闸做大）：
      A 含引号书名或引号引文（《》「」『』""）
      B 去掉 markdown 符号后，剩余里的中文实义字 < 8
      C 整句以括号/星号包裹后剩下的部分，仍含内行词（被包裹着躲过去了）
    """
    s = sent.strip()
    if len(re.sub(r"\s", "", s)) < PLAIN_MIN:
        return False
    if terms_in(s):
        return False
    # A 引文不算人话
    if re.search(r"《[^》]*》|「[^」]*」|『[^』]*』", s):
        return False
    # B 剥掉 markdown 标记后要够实
    bare = re.sub(r"[*_`>#\-\[\]()]", "", s)
    if len(re.findall(r"[\u4e00-\u9fff]", bare)) < 8:
        return False
    # C 星号里包着术语的，算没配
    for seg in re.findall(r"\*\*([^*]+)\*\*", s):
        if terms_in(seg):
            return False
    return True


def is_plain_sentence(sent: str) -> bool:
    """一句话算不算「人话」。

    2026-12-11 五改（负例实测后补）：初版判据只看「不含内行词 + 够长」，
    拿 L17 长稿实跑只拦 1/46 段，回查发现三类假白话：
      ① 「**土克水**——方向是这一侧压过去」——术语换了皮但仍是同一层
      ② 「按《增删卜易》：『动不为空……』」——**引文不是人话**，是抄书
      ③ 「**是「慢」，不是「断」**」——只有判断词，没有可指认的东西
    """
    s = sent.strip()
    if len(re.sub(r"\s", "", s)) < PLAIN_MIN:
        return False
    if terms_in(s):
        return False
    # A 引文不算人话
    if re.search(r"《[^》]*》|「[^」]*」|『[^』]*』", s):
        return False
    # B 剥掉 markdown 标记后要够实
    bare = re.sub(r"[*_`>#\-\[\]()]", "", s)
    if len(re.findall(r"[\u4e00-\u9fff]", bare)) < 8:
        return False
    # C 星号里包着术语的，算没配
    for seg in re.findall(r"\*\*([^*]+)\*\*", s):
        if terms_in(seg):
            return False
    return True


def has_plain_sentence(block: str) -> bool:
    return any(is_plain_sentence(s) for s in SENT_SPLIT.split(block))


def split_blocks(text: str) -> list[str]:
    return [b.strip() for b in re.split(r"\n\s*\n", text.strip()) if b.strip()]


def check(text: str) -> tuple[list[str], dict]:
    blocks = split_blocks(text)
    fails: list[str] = []
    exempt = 0
    # 先剔豁免，但要记下它们原来占几段——豁免必须可见
    live: list[tuple[int, str]] = []
    for i, b in enumerate(blocks):
        if is_exempt(b):
            exempt += 1
        else:
            live.append((i, b))

    hits = 0
    for idx, (orig_i, b) in enumerate(live):
        ts = terms_in(b)
        if not ts:
            continue
        hits += 1
        # 「紧邻下一段」取自 live（已剔豁免段）之后的第一个**非小标题**段。
        # 2026-12-11 六改：初版直接取 live[idx+1]，结果小标题（「**1. 娟那一侧…**」）
        # 当了下一段，被算成「配了人话」，整段术语因此全过关。实测 1/46→5/46 就是这一步漏的。
        nxt = ""
        for j in range(idx + 1, len(live)):
            cand = live[j][1]
            if is_heading_like(cand):
                continue
            nxt = cand
            break
        if has_plain_sentence(b) or has_plain_sentence(nxt):
            continue
        fails.append(
            "[FAIL] 第%d段  内行词=%s\n"
            "       缺：本段或紧邻段没有一句不含内行词的话\n"
            "       原段：%s" % (orig_i + 1, "/".join(dict.fromkeys(ts)), b[:70].replace("\n", " "))
        )
    info = {"段数": len(blocks), "豁免段": exempt, "检了": len(live), "含内行词的段": hits}
    return fails, info


# ---------------- selftest ----------------
CASES = [
    # (名字, 文本, 期望是否通过)
    ("正例：每段都配了人话",
     "娟那个位置是水，正缘是土。这一头压得住，那一头过不来。\n\n"
     "用神动了一下，被今天这个日子推了一把。\n\n"
     "到明年六月五号之前能核，看那边有没有真往前走一步。", True),

    ("负例1：全是内行话，一句人话没有",
     "应爻父母亥，月建生之。\n\n"
     "伏神兄弟寅在飞神之下，且旬空，需待冲实。\n\n"
     "丑戌未三刑，应期在乙巳月。", False),

    ("负例2：全文只有一处白话，其余全内行（防放宽到全文）",
     "应爻父母亥，月建生之，用神有力。\n\n"
     "这一句是白话，给你听懂的。\n\n"
     "伏神兄弟寅在飞神之下，且旬空。\n\n"
     "丑戌未三刑，应期在乙巳月。\n\n"
     "月破之爻不可用，出空方可。", False),

    ("负例3：段落自身内行词堆叠，下一段也没有白话",
     "用神妻财两现，取动者辛丑。\n\n"
     "父母甲子与辛丑六合，动而化合。", False),

    ("负例3b：引用块包住全内行稿也能穿豁免",
     "> 应爻父母亥，月建生之。\n\n"
     "> 伏神兄弟寅在飞神之下，且旬空，需待冲实。", False),

    ("负例3c：标题与术语正文同段，不能整段豁免",
     "# 解读\n应爻父母亥，月建生之。", False),

    ("负例3d：分隔线与术语正文同段，不能整段豁免",
     "---\n应爻父母亥，月建生之。", False),

    ("正例3e：引用块里的术语后紧跟人话",
     "> 应爻父母亥，月建生之。这一头是对方在压着你，先别急着追。", True),

    # 第二轮加：应期必须带数（Mandel 2021 依据）
    ("负例4：报应期但只说「过一阵子」，没有数",
     "这件事的应期我不好说，大概过一阵子就会有消息。\n\n"
     "你自己多留意就好，别太急。", False),

    ("正例5：应期带数（月/天/成）",
     "应期大概在 5 到 6 个月，我估六成。\n\n"
     "到明年 3 月之前会有 1 次动静。", True),
]


def selftest() -> int:
    passed = failed = 0
    for name, text, want_pass in CASES:
        fails, _info = check(text)
        fails = fails + check_timing_numeric(text) + check_pseudo_plain(text) + check_advice_tagged(text) + check_long_sentence(text)
        ok = (len(fails) == 0) == want_pass
        if ok:
            passed += 1
            print("  [OK]   %s → %s" % (name, "PASS" if want_pass else "FAIL(%d段)" % len(fails)))
        else:
            failed += 1
            print("  [BAD]  %s → 期望 %s，实得 %s（%d 条）"
                  % (name, "PASS" if want_pass else "FAIL", "PASS" if not fails else "FAIL", len(fails)))
    total = len(CASES)
    print("=== selftest %d/%d 通过 ===" % (passed, total))
    return 0 if failed == 0 else 1


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("path", nargs="?")
    ap.add_argument("--body-only", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()

    if a.selftest:
        return selftest()
    if not a.path:
        print(__doc__)
        return 2
    if not os.path.exists(a.path):
        print("文件不存在：%s" % a.path)
        return 3

    text = open(a.path, encoding="utf-8", errors="replace").read()
    if a.body_only:
        i = text.find("<!-- BODY -->")
        if i >= 0:
            text = text[i + len("<!-- BODY -->"):]

    fails, info = check(text)
    # 第二轮加：应期段必须带数
    timing_fails = check_timing_numeric(text)
    pseudo_fails = check_pseudo_plain(text)
    advice_fails = check_advice_tagged(text)
    long_fails = check_long_sentence(text)
    fails = fails + timing_fails + pseudo_fails + advice_fails + long_fails
    print("=== 内行词-人话配对闸 ===")
    print("稿子: %s" % os.path.basename(a.path))
    for k, v in info.items():
        print("  %s: %d" % (k, v))
    if fails:
        for f in fails:
            print(f)
    total = info["检了"]
    rate = (info["含内行词的段"] / total) if total else 0
    if fails:
        print("=== %d 段中 %d 段不合格，exit=1 ===" % (total, len(fails)))
        print("RESULT=FAIL  拦截率=%d/%d" % (len(fails), total))
        return 1
    print("=== %d 段全过，exit=0 ===" % total)
    print("RESULT=PASS  拦截率=0/%d（含内行词的段 %d 个，都配了人话）" % (total, info["含内行词的段"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
