#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""narrative-gate.py —— 叙述闸（2026-12-25 建，主人令「从底层解决解读方式」）

## 它管什么
解读不是逐张报义项，是把牌/爻连成一条线。两道机械判据：

  N1 逐位编号罗列：公开正文里不许出现「第N格 / 位置N / 第N张」开头的成段罗列
     （≥2 段即 FAIL——那是词典式逐位，不是叙事）。牌面清单段（【盘面】/【整盘】）豁免。
  N2 没有串联：公开正文（剔除【盘面】/【整盘】清单）里找不到任何「两张牌/两爻连在一起」
     的句子 → FAIL。牌单里的牌名不能替正文提供串联。
     判据：同一句里出现 ≥2 个不同牌名，或 ≥2 个不同爻位名（初爻…上爻），
     或出现串联词（对着/连起来/串/接上/叠/前一张/上一张/这两张/合起来/连着/联动）。
  N3 内部核查句混进正文：【成败依据】/【内部记录】/【追踪记录】/「赌：」出现在
     分界线（以上是解读正文。）之前 → FAIL，必须挪到分界线之后。
  N4 未遇之人边界：原问（含分界后记录）提到正缘/未来伴侣/下一任，公开正文又没写
     已认识/已见过，则正文不许写「对你有意」这类话。否定式（从未见过面）不算已见。

## 边界
- 只查 shape，不查语义。N2 不响 ≠ 讲得好；N2 响 = 确定没有串联句。
- 非解读稿（既无牌名也无爻位名）→ exit 2 NOT-APPLICABLE。
退出码：0 过 / 1 不合格 / 2 不适用或用法错
"""
import io
import json
import re
import sys

CARDS = ["愚人", "愚者", "魔术师", "女祭司", "皇后", "皇帝", "教皇", "恋人", "战车", "力量",
         "隐士", "隐者", "命运之轮", "正义", "倒吊人", "死神", "节制", "恶魔", "塔", "星星",
         "月亮", "太阳", "审判", "世界"]
SUITS = ["权杖", "圣杯", "宝剑", "星币"]
NUMS = ["首牌", "手牌", "二", "三", "四", "五", "六", "七", "八", "九", "十", "侍从", "骑士", "王后", "国王", "皇后"]
CARD_WORDS = CARDS + [s + n for s in SUITS for n in NUMS]
YAO = ["初爻", "二爻", "三爻", "四爻", "五爻", "六爻", "上爻"]
LINK = ("对着", "连起来", "串起来", "串成", "接上", "叠在", "前一张", "上一张", "这两张", "这两爻",
        "合起来", "连着", "联动", "前一位", "上一位", "跟前", "和前面", "接着", "顺下来")
UNMET_ASK = ("正缘", "未来伴侣", "下一任", "正缘七张", "尚未出现")
UNMET_BAN = ("对你有意", "喜欢你", "心里有你", "在意你", "心里觉得你", "对你有感觉")
MET = ("已认识", "已经认识", "已见过", "见过面", "已遇到", "遇到过", "认识她", "认识他")
INTERNAL = ("【成败依据】", "【内部记录】", "【追踪记录】", "【骨架】", "【场景】", "【牌面对应】")
BOUNDARY = "以上是解读正文"
POS_HEAD = re.compile(r'^\s*(?:第\s*[一二三四五六七八九十0-9]+\s*[格张位]|位置\s*\d+|位\s*\d+)')
MET_NEG = re.compile(r'(?:不|没|未|无|尚未|从未|并非|还不|还没有|未曾)')


def _has_met(body):
    """公开正文里确有『已认识/已见过』。否定式（从未见过面）不算已见。"""
    for word in MET:
        start = 0
        while True:
            i = body.find(word, start)
            if i < 0:
                break
            if not MET_NEG.search(body[max(0, i - 4):i]):
                return True
            start = i + 1
    return False


def public_body(text):
    lines = []
    for line in text.splitlines():
        label = line.lstrip('\ufeff \t　#>*_-').strip()
        if label.startswith(BOUNDARY):
            break
        if label.startswith(INTERNAL):
            continue
        if re.match(r'^(?:赌|内部记录|追踪记录)\s*[：:]', label):
            continue
        if re.search(r'记录行\s*[，,、]\s*不属于解读', label):
            continue
        lines.append(line)
    return '\n'.join(lines).strip()


def panel_blocks(text):
    out = []
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        if lines[i].strip().startswith(("【盘面】", "【整盘】")):
            buf = [lines[i]]
            j = i + 1
            while j < len(lines) and lines[j].strip():
                buf.append(lines[j]); j += 1
            out.append("\n".join(buf))
            i = j
        else:
            i += 1
    return out


def check(text):
    issues, info = [], {}
    body = public_body(text)
    # 2026-12-26：紫微/八字稿不是塔罗/六爻，不适用本闸（「太阳」既是紫微星名也是塔罗牌名，会误判）。
    if any(m in body for m in ("紫微", "八字", "四柱", "命宫", "夫妻宫", "官禄宫", "星盘", "奇门", "六壬", "第七宫", "四课", "三传")):
        return issues, {'applicable': False}, False
    has_cards = any(w in body for w in CARD_WORDS)
    has_yao = any(w in body for w in YAO)
    if not has_cards and not has_yao:
        return issues, {'applicable': False}, False
    # N1 逐位编号成段
    panels = panel_blocks(body)
    cleaned = body
    for pb in panels:
        cleaned = cleaned.replace(pb, "")
    paras = [p.strip() for p in re.split(r'\n\s*\n', cleaned) if p.strip()]
    heads = [p for p in paras if POS_HEAD.match(p)]
    info['N1_逐位段数'] = len(heads)
    if len(heads) >= 2:
        issues.append('N1 逐位编号成段 %d 处（如「%s」）：把牌逐位报一遍是词典不是叙事' % (len(heads), heads[0][:24].replace('\n', ' ')))
    # N2 串联句（只读剔除盘面清单后的正文；牌单不能替正文串联）
    sents = [s.strip() for s in re.split(r'[。！？\n]', cleaned) if s.strip()]
    refs = []
    for s in sents:
        refs.append((
            {w for w in CARD_WORDS if w in s},
            {w for w in YAO if w in s},
        ))
    linked = False
    for i, s in enumerate(sents):
        cs, ys = refs[i]
        if len(cs) >= 2 or len(ys) >= 2:
            linked = True
            break
        if any(k in s for k in LINK):
            nearby_cards = set(cs)
            nearby_yao = set(ys)
            if i > 0:
                nearby_cards |= refs[i - 1][0]
                nearby_yao |= refs[i - 1][1]
            if i + 1 < len(sents):
                nearby_cards |= refs[i + 1][0]
                nearby_yao |= refs[i + 1][1]
            if len(nearby_cards) >= 2 or len(nearby_yao) >= 2:
                linked = True
                break
    info['N2_有串联句'] = linked
    if not linked:
        issues.append('N2 正文里找不到任何把两张牌/两爻连起来的句子（逐条罗列，没有线）')
    # N3 内部核查混进正文
    raw_before = text.split(BOUNDARY)[0] if BOUNDARY in text else text
    bad = [m for m in ("【成败依据】", "【内部记录】", "【追踪记录】") if m in raw_before]
    if bad:
        issues.append('N3 内部核查句在正文里：%s（应挪到「以上是解读正文。」之后）' % '、'.join(bad))
    # N4 未遇之人的边界：原问（含分界后的记录）提到正缘/未来伴侣时，正文不许写「对你有意」
    if any(w in text for w in UNMET_ASK) and not _has_met(body):
        for w in UNMET_BAN:
            if w in body:
                issues.append('N4 未遇之人写了「%s」：人还没遇到，盘面生克不能翻成对方心理（见 解读方式-叙事版 §五）' % w)
                break
    return issues, info, True


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    if len(args) != 1:
        print('用法: python narrative-gate.py <稿.md> [--json]')
        return 2
    try:
        text = io.open(args[0], encoding='utf-8').read()
    except OSError as e:
        print('读不到: %s' % e)
        return 2
    issues, info, applicable = check(text)
    if '--json' in sys.argv:
        print(json.dumps({'file': args[0], 'ok': bool(applicable and not issues),
                          'applicable': applicable,
                          'issues': issues, 'info': info}, ensure_ascii=False, indent=1))
        return 0 if (applicable and not issues) else (1 if issues else 2)
    if not applicable:
        print('RESULT=NOT-APPLICABLE（非解读稿）')
        return 2
    if issues:
        print('不合格 %d 项:' % len(issues))
        for i in issues: print('  -', i)
        print('RESULT=FAIL')
    else:
        print('叙述闸：过（无逐位罗列，有串联，内部句没混正文）')
        print('RESULT=PASS')
    return 1 if issues else 0


def selftest():
    cases = [
        ("pos", "这两张牌连起来看：前一张是死神逆，后一张是星币四逆。旧的不散，新的不来。\n\n以上是解读正文。\n\n【成败依据】用神两现皆静。\n", True),
        ("neg_n2", "宝剑二正。死神逆。星币四逆。\n", False),
        ("neg_n1", "第一格，宝剑二正，僵着。\n\n第二格，死神逆，拖着。\n", False),
        ("neg_n3", "宝剑二正和死神逆连起来看，旧的不散新的不来。\n\n【成败依据】用神静。\n\n以上是解读正文。\n", False),
        ("na", "今天天气挺好，出去走走。\n", None),
        ("neg_n4", "问正缘。宝剑二正配死神逆连起来看，旧的不散。盘面对你有意。\n", False),
        ("neg_n2_panel", "【盘面】宝剑二正位、死神逆位、星币四逆位\n\n宝剑二正。\n死神逆。\n星币四逆。\n", False),
        ("neg_n4_notes", "死神逆和星币四逆连起来看，旧的不散。她对你有意。\n\n以上是解读正文。\n他问的是：正缘什么时候到。\n", False),
        ("neg_n4_negmet", "问正缘。死神逆和星币四逆连起来看。从未见过面，她对你有意。\n", False),
        ("pos_n4_met", "问正缘。已认识她，死神逆和星币四逆连起来看，旧的不散。\n", True),
    ]
    bad = 0
    for name, text, want in cases:
        issues, info, app = check(text)
        got = None if not app else (not issues)
        ok = got == want
        bad += 0 if ok else 1
        print('%s %s got=%s want=%s %s' % ('[OK]' if ok else '[BAD]', name, got, want, issues[:1]))
    print('selftest bad=%d' % bad)
    return 0 if bad == 0 else 1


if __name__ == '__main__':
    if '--selftest' in sys.argv:
        sys.exit(selftest())
    sys.exit(main())


