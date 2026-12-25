#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""解读自检器：按 2026-11-25 定下的规格检查一份解读稿。

用法：python reading-linter.py <文件路径> [--json]

六项检查（任一不过 = 不合格）：
  L1 牌名出现在正文里（不是只在表格里）
  L2 破折号「——」不超过 1 处
  L3 分号「；」不超过 1 处
  L4 平均句长不超过 35 字
  L5 免责句（读不出/给不出/这一格/按契约）不超过 1 句
  L6 赌有日期 + 可核对动作
"""
import sys, re, json

CARDS = [
    # 2026-11-29：加 "愚者"。抽牌模组（tarot-maj-00 name_cn）与抽牌记录写的都是「愚者」，
    # 旧表只有「愚人」，导致三张里含愚者的稿子 L1 恒判不足 3 种（假红）。
    "愚人", "愚者", "魔术师", "女祭司", "皇后", "皇帝", "教皇", "恋人", "战车", "力量", "隐士", "隐者",
    "命运之轮", "正义", "倒吊人", "死神", "节制", "恶魔", "塔", "星星", "月亮", "太阳",
    "审判", "世界",
]
SUITS = ["权杖", "圣杯", "宝剑", "星币"]
NUMS = ["首牌", "手牌", "二", "三", "四", "五", "六", "七", "八", "九", "十", "侍从", "骑士", "王后", "国王", "皇后"]
CARD_WORDS = CARDS + [s + n for s in SUITS for n in NUMS]

EXCUSE = ["读不出", "给不出", "按契约", "不可作为", "无法判断", "答不了"]
CONNECT = ["所以说", "因为", "所以", "其实", "就是说"]
ACTION = ["点开", "发", "收到", "回复", "说出口", "放下", "打开", "删", "清掉", "约"]
DATE = re.compile(r"(\d{1,2}\s*[-/]\s*\d{1,2}|\d+\s*天|\d+\s*周|\d+\s*个月|到\s*\d)")


def sentences(text):
    raw = re.split(r"[。！？\n]", text)
    return [x.strip() for x in raw if x.strip()]


def check(text):
    issues = []
    info = {}
    sents = sentences(text)
    chars = len(re.sub(r"\s", "", text))

    card_hits = sum(1 for w in CARD_WORDS if w in text)
    info["牌名种类"] = card_hits
    if card_hits < 3:
        issues.append(f"L1 正文里只出现 {card_hits} 种牌名（至少 3 种），像是没把牌名写进句子")

    dash = text.count("——")
    info["破折号"] = dash
    if dash > 0:
        issues.append(f"L2 破折号 {dash} 处（2026-11-26 起上限收紧为 0，em dash 是公认的机器指纹）")

    semi = text.count("；")
    info["分号"] = semi
    if semi > 1:
        issues.append(f"L3 分号 {semi} 处（上限 1）")

    if sents:
        avg = round(chars / len(sents), 1)
        info["平均句长"] = avg
        if avg > 35:
            issues.append(f"L4 平均句长 {avg} 字（上限 35）")
    else:
        issues.append("L4 没有可分析的句子")

    # L5（2026-12-10 加固，用户令「还是不说→解决」；同日二修，去掉事后定的数）
    # 旧判法只数「免责句不超过 1 句」——一句免责配七段内容照样过，太软。
    # 第一版加固我写的是「全文至少 3 句可挂依据」——**那个 3 是看见自己稿子只算出 2
    # 之后才定的**，等于先要绿色再回填门槛。已撤掉，换成结构判据，不含任何数：
    #   5a 免责句总数不超过 1
    #   5c 免责句只准在末段（前面写「给不出」＝用边界代替判断）
    #   5d 每句免责句所在的段落，必须同时有依据标记
    #      ——即写「给不出」时必须当场写出你换成了什么，写不出才是真的给不出
    # 为什么不用数字：数字会随我想要的结论移动，结构不会。
    # 2026-12-10 三修：申报行不算免责句。
    # 起因：`我答的是：这一盘只能答位置，答不了她的动机` 被判成免责句，
    # 而申报四行与【文体】【骨架】【场景】是规范强制要求的行（缺则 reading-gate 不合格）。
    # 判据把「必须写的那一行」当违规拦下，稿子就只能靠删掉申报去迁就检查器——
    # 那正是「拿检查器口径当写作目标」。所以先剥掉这些行再找免责句。
    DECL = ("【文体】", "【骨架】", "【场景】", "他问的是", "我答的是",
            "对齐说明", "记录行", "盘面", "整盘", "阵：")
    decl_text = "\n".join(l for l in text.splitlines()
                          if l.strip().startswith(DECL))
    scan_text = "\n".join(l for l in text.splitlines()
                          if not l.strip().startswith(DECL))
    sents_scan = sentences(scan_text)
    excuse_sents = [s for s in sents_scan if any(e in s for e in EXCUSE)]
    info["免责句"] = len(excuse_sents)
    if len(excuse_sents) > 1:
        issues.append(f"L5a 免责句 {len(excuse_sents)} 句（上限 1）：{excuse_sents[0][:30]}…")

    paras = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    body_paras = [p for p in paras
                  if not p.startswith("|") and not p.startswith(">")
                  and not p.startswith("【文体】")]
    EVID = re.compile(r"正位|逆位|依据|用神|世爻|应爻|动爻|本卦|变卦|落在|挂着|推自")
    # 2026-12-10 五修·假红 A（外部指出）：EVID 分不清「有依据」和「没有依据」。
    # 反例：段里写「这一段没有牌名也没有依据」→ 匹配到「依据」→ 判为有依据 → 5d 静默。
    # 同族：落在 vs 落不到、推自 vs 推不出。
    # 修法：匹配到的词回看前 3 个字，出现否定词就判为未命中。
    NEG_CUES = ("没有", "无", "不", "缺", "未", "非")

    def has_evidence(p):
        for m in EVID.finditer(p):
            pre = p[max(0, m.start() - 3):m.start()]
            if any(c in pre for c in NEG_CUES):
                continue          # 这是「没有依据」这类否定句，不算依据
            return True
        return False

    # 2026-12-10 三修·L5c：免责句不许出现在「判断段」
    # 原判法是「必须在最后一段」——但规范十二段的顺序是 10 直接回答你 → 11 应期 → 12 记录行，
    # 免责句正落在第 10 段，而它后面永远还有第 12 段。按「末段」判，这一条永远不可能过。
    # 改成按结构判：以牌位编号开头的那几段（盘面／整盘／逐格）是判断段，
    # 「给不出」出现在那里＝拿边界替代判断；出现在结尾的「直接回答你」是允许的。
    POS_HEAD = re.compile(r"^\**\s*\d+\s+\S+｜")
    excuse_in_judge = []
    for p in body_paras:
        if not POS_HEAD.match(p):
            continue
        if any(s in p for s in excuse_sents):
            excuse_in_judge.append(p[:24].replace("\n", " "))
    if excuse_in_judge:
        info["免责句在判断段"] = len(excuse_in_judge)
        issues.append("L5c 免责句出现在 %d 个判断段（%s）：判断段必须给判断，"
                      "给不出只能写在结尾那段"
                      % (len(excuse_in_judge), "；".join(excuse_in_judge)))

    # 5d 结构判据：每个含免责句的段落，必须同时带依据标记
    # ⚠ 2026-12-10 四修：这一段原来缩进在 `if excuse_in_judge:` 里面，
    # 于是「免责句不在判断段」时 5d 永不执行——5d 静默失效，闸门形同不存在。
    # 外部（Tobs人格助手）看出缩进才发现的。5d 判的是「写了给不出有没有写换成什么」，
    # 与「免责句在不在判断段」是两件独立的事，必须独立执行。
    naked = []
    for i, p in enumerate(body_paras, 1):
        if any(s in p for s in excuse_sents):
            has_card = any(w in p for w in CARD_WORDS)
            if not (has_card or has_evidence(p)):
                naked.append(i)
    if naked:
        info["无依据的免责段"] = naked
        issues.append("L5d 第 %s 段写了给不出却没写换成了什么（段落内无牌名也无依据）"
                      % "、".join(str(i) for i in naked))

    # L6 旧判据按全文连接词密度（≥8/千字）判“有没有推理”。实测正文只写
    # “因为所以。”就能靠加连接词通过，而信息完整的短答复反而被拦；密度也
    # 会被内部复核记录稀释。改为只看读者正文是否有实质陈述，连接词次数仅留作 info。
    connect = sum(text.count(c) for c in CONNECT)
    density = round(connect * 1000 / chars, 1) if chars else 0
    info["连接词/千字"] = density
    sections = re.split(r'(?m)^[ \t　]*以上是解读正文。?[ \t　]*\r?$', text)
    reader = sections[0] if len(sections) == 2 else text
    reader = '\n'.join(l for l in reader.splitlines()
                       if not l.strip().startswith(('【文体】', '【骨架】', '【场景】', '阵：', '阵:')))
    reader = re.sub(r'因为|所以|所以说|其实|就是说|综上|总之|总而言之', '', reader)
    sents = [s.strip() for s in re.split(r'[。！？!?\n]+', reader) if s.strip()]
    statements = [s for s in sents if '？' not in s and not re.search(r'[吗呢]$', s)]
    plain = ''.join(re.findall(r'[\u4e00-\u9fffA-Za-z0-9]', ''.join(statements)))
    info["读者正文实质字数"] = len(plain)
    if len(plain) < 6:
        issues.append(f"L6 读者正文只有 {len(plain)} 字实质陈述，缺少可读的解读内容")

    # L7（2026-12-10 五修·假红 B，外部指出）：动作词表永远追不完。
    # 「把话挑明」有日期、有认错、可核，却因为不在九词表里被判「没有可核对的动作」。
    # 今天加「发来」，明天「挑明」「问一句」「摊开」又要加——和归属判据 297 个位置名同一个病。
    # 规范原文（解读交付规范 L36）只要求这一段存在、日期绝对、敢认错，
    # **没要求命中某个动词表**。所以动作词改成 info，不再当 issue。
    # 保留下来的硬条件三条：独立成段（该段含「赌」）／绝对日期／认错承诺。
    bet_paras = [p for p in paras if "赌" in p]
    if not bet_paras:
        sections = re.split(r'(?m)^[ \t　]*以上是解读正文。?[ \t　]*\r?$', text)
        notes = sections[1] if len(sections) == 2 else ''
        rules = re.findall(r'(?m)^[ \t　]*复核条件[：:]([^\r\n]*)$', notes)
        fact = re.search(r'(?m)^【文体】[：:]?(?:纯)?塔罗', notes)
        modes = re.findall(r'(?m)^[ \t　]*【判断类型】[：:]?([^\r\n]*)', notes)
        questions = re.findall(r'(?m)^[ \t　]*他问的是[：:]([^\r\n]*)', notes)
        # 只处理显式事实复核。原问和读者正文都不能混入明确预测。
        future = re.compile(r'(?:明天|后天|下周|下个月|明年|未来|接下来|近期|将来|\d+天内)[^。？！\n]{0,12}(?:会|将|一定|肯定|必然)'
                            r'|(?:肯定|一定|必然|绝对|注定)(?:不)?会'
                            r'|(?:她|他|对方|你们|双方)(?:会不会|是否会|会|不会)(?:主动)?(?:联系|回复|回来|回头|复合|见面|找你|找我)')
        if (not fact or [m.strip() for m in modes] != ['事实复核'] or
                len(questions) != 1 or not questions[0].strip()):
            issues.append('L7 缺唯一事实复核声明或原问，请分清事实复核与预测')
        elif future.search(questions[0]) or future.search(sections[0]):
            issues.append('L7 明确的未来判断不能用事实复核条件代替')
        elif (len(rules) != 1 or not re.fullmatch(
                r'(?:若|如果|一旦)[^，,。]+[，,](?:就|则)?(?:撤回|改判|修正|重新核对)[^。]+。?', rules[0].strip())):
            issues.append('L7 事实复核需在内部记录写明可推翻判断的条件及如何修正')
        else:
            info['L7_类型'] = '事实复核'
    else:
        bet = "".join(bet_paras)
        if not DATE.search(bet):
            issues.append("L7 赌里没有日期（几号/几天/几周）")
        # 认错承诺 = 敢押上。缺了它，赌就退化成一句预测。
        if not re.search(r"算我错|就算我错|是我错|我错了", bet):
            issues.append("L7 赌里没有认错承诺（「算我错」这类），只写了判断没押上自己")
        hits = [a for a in ACTION if a in bet]
        info["L7_动作词命中"] = hits
        if not hits:
            # 只提示不拦：词表追不完，用提示让人看一眼，而不是逼人改稿迁就词表
            info["L7_动作词提示"] = "未命中预设动词表，请人工确认这句话有没有可核动作"
        info["L7_取段"] = True

    return issues, info


def main():
    if len(sys.argv) < 2:
        print("用法: python reading-linter.py <文件> [--json]")
        return 2
    path = sys.argv[1]
    text = open(path, encoding="utf-8").read()
    issues, info = check(text)
    if "--json" in sys.argv:
        print(json.dumps({"file": path, "ok": not issues, "issues": issues, "info": info}, ensure_ascii=False, indent=1))
    else:
        print(f"文件: {path}")
        for k, v in info.items():
            print(f"  {k}: {v}")
        if issues:
            print(f"不合格，{len(issues)} 项:")
            for i in issues:
                print("  -", i)
        else:
            print("全部通过")
    return 0 if not issues else 1


if __name__ == "__main__":
    sys.exit(main())
