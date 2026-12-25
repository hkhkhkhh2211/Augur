#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""解读闸门 v1：查「格式对不对」之外的四件事（2026-11-26 建）

旧 reading-linter.py 的七项全查格式（牌名/破折号/分号/句长/免责/连接词/赌），
没有一项检查「这盘答的是不是他问的那件事」。本脚本补四道闸：

  Q1 题目对齐：必须有「他问的是／我答的是／对齐说明」三行，且不许换题
  Q4 叙述顺序：必须有骨架声明，且不许按牌位分段（正文不得以「位置1／第1张」成段）
  Q5 单场景：必须声明一个场景，且正文不得出现 ≥2 个场景切换词
  Q6 自造词：黑名单里的自造比喻，必须在【牌面对应】里写明它对应牌面哪个动作

口径说明（诚实边界）：
  Q1 只保证「这一步做了」，不判断语义对不对——语义只能人看。
  这是声明闸，不是判断闸。

用法：
  python reading-gate.py <文件> [--json]
退出码 0=全过，1=有 FAIL。
"""
import sys, re, json, os

HERE = os.path.dirname(os.path.abspath(__file__))
BLACKLIST_FILE = os.path.join(HERE, 'selfmade-words.txt')

SWITCH_WORDS = ['第二天', '次日', '隔天', '后来', '另一边', '与此同时', '回过头', '再后来', '过了一会儿']
POS_HEAD = re.compile(r'^\s*(?:位置\s*\d+|位\s*\d+|第\s*[一二三四五六七八九十]\s*张)')

# 与 reading-linter.py 同表，供 Q8 检查首块是否已开始报牌
CARDS = [
    "愚人", "魔术师", "女祭司", "皇后", "皇帝", "教皇", "恋人", "战车", "力量", "隐士", "隐者",
    "命运之轮", "正义", "倒吊人", "死神", "节制", "恶魔", "塔", "星星", "月亮", "太阳",
    "审判", "世界",
]
SUITS = ["权杖", "圣杯", "宝剑", "星币"]
NUMS = ["首牌", "手牌", "二", "三", "四", "五", "六", "七", "八", "九", "十", "侍从", "骑士", "王后", "国王", "皇后"]
CARD_WORDS = CARDS + [s + n for s in SUITS for n in NUMS]


def load_blacklist():
    if not os.path.exists(BLACKLIST_FILE):
        return []
    out = []
    for line in open(BLACKLIST_FILE, encoding='utf-8'):
        line = line.strip()
        if line and not line.startswith('#'):
            out.append(line)
    return out


def grab(text, label):
    m = re.search(re.escape(label) + r'[：:]\s*(.+)', text)
    return m.group(1).strip() if m else None


def grab_line(text, label):
    for line in text.splitlines():
        if line.strip().startswith(label):
            return line.strip()[len(label):].strip(' 　:：')
    return None


def check(text):
    issues = []
    info = {}

    # ---------- Q1 题目对齐 ----------
    q_ask = grab(text, '他问的是')
    q_ans = grab(text, '我答的是')
    q_why = grab(text, '对齐说明')
    info['Q1_他问'] = (q_ask or '')[:24]
    info['Q1_我答'] = (q_ans or '')[:24]
    if not q_ask or len(q_ask) < 6:
        issues.append('Q1a 缺「他问的是」或不足 6 字')
    if not q_ans or len(q_ans) < 6:
        issues.append('Q1b 缺「我答的是」或不足 6 字')
    if not q_why or len(q_why) < 10:
        issues.append('Q1c 缺「对齐说明」或不足 10 字（这一行是给自己看的：凭什么说答的是同一件事）')

    # ---------- Q4 顺序 ----------
    skel = grab_line(text, '【骨架】')
    info['Q4_骨架'] = skel or None
    if not skel:
        issues.append('Q4a 缺【骨架】声明（三段骨架：他此刻 → 因果 → 走向）')
    else:
        for kw in ('此刻', '因果', '走向'):
            if kw not in skel:
                issues.append('Q4a 骨架里缺「%s」' % kw)
                break
    body = text
    heads = [s for s in body.splitlines() if POS_HEAD.match(s.strip())]
    info['Q4_牌位段数'] = len(heads)
    if len(heads) >= 2:
        issues.append('Q4b 正文有 %d 段以牌位开头（位置N／第N张），这是「逐张分段」的老毛病' % len(heads))

    # ---------- Q5 单场景 ----------
    scene = grab_line(text, '【场景】')
    info['Q5_场景'] = scene or None
    if not scene or len(scene) < 4:
        issues.append('Q5a 缺【场景】声明或太短（全文只许一个主场景）')
    sw = [w for w in SWITCH_WORDS if w in body]
    info['Q5_切换词'] = sw
    if len(sw) >= 2:
        issues.append('Q5b 正文出现 %d 个场景切换词（%s），画面在跨场景漂' % (len(sw), '、'.join(sw)))

    # ---------- Q6 自造词 ----------
    bl = load_blacklist()
    declared = {}
    for line in text.splitlines():
        if line.strip().startswith('【牌面对应】'):
            raw = line.strip()[len('【牌面对应】'):]
            if '=' in raw:
                k = raw.split('=', 1)[0].strip(' 　：:')
                declared[k] = raw.split('=', 1)[1].strip()
    hit = [w for w in bl if w in body and w not in declared]
    # 去掉被更长命中项包含的短词（「被举起来」命中时不再重复报「举起来」）
    hit = [w for w in hit if not any(w != o and w in o for o in hit)]
    info['Q6_黑名单命中'] = hit
    info['Q6_已声明'] = list(declared.keys())
    for w in hit:
        issues.append('Q6 自造比喻「%s」没写【牌面对应】（它对应牌面哪个具体动作？）' % w)

    # ---------- Q8 首块禁令（2026-11-26 分段交付落地）----------
    # 2026-12-10 修两处 bug（外部指出）：
    # Bug1 切块不停：从【场景】下一行一路切到文末，申报四行与「阵：…」都被算进首块。
    #      改法：切到【场景】就 break（只认第一处），并在块内跳过申报行与「阵：」行。
    # Bug2「塔」来自「塔罗」：CARD_WORDS 里有「塔」，而「纯塔罗关系七张」里就含「塔」，
    #      于是任何稿子只要首块写了术数名就被误判报牌。**术数的名字不能同时是它内部一张牌的匹配目标。**
    #      改法：判 Q8a 前先剥掉含「塔罗／tarot／阵：」的行。
    body_lines = text.splitlines()
    start = 0
    for i, line in enumerate(body_lines):
        if line.strip().startswith('【场景】'):
            start = i + 1
            break                      # Bug1：只认第一处，不许取最后一次出现
    body = '\n'.join(body_lines[start:]).lstrip('\n')
    blocks = [b.strip() for b in re.split(r'\n\s*\n', body) if b.strip()]
    first_block = blocks[0] if blocks else ''
    info['Q8_块数'] = len(blocks)
    info['Q8_首块'] = first_block[:30]

    # Bug2：剥掉术数名与阵名行，再判牌名
    # 2026-12-10 五修（外部指出假阴性）：原来按**整行**删除，
    # 「这一盘是纯塔罗，第一张就是塔牌」整行被删，真牌名「塔」一起没了 → 假阴性。
    # 改成按**词组**替换：只吃掉术数名本身，同一行后面的真牌名保留。
    fcard_block = first_block
    for phrase in ('纯塔罗', '塔罗牌', '这套塔罗', '塔罗'):
        fcard_block = fcard_block.replace(phrase, '　')   # 换全角空格占位，位置保留
    fcard_block = '\n'.join(
        l for l in fcard_block.splitlines()
        if not l.strip().startswith(('阵：', '阵:', '他问的是', '我答的是',
                                     '对齐说明', '【骨架】', '【场景】')))
    fcard = [w for w in CARD_WORDS if w in fcard_block]
    if fcard:
        issues.append('Q8a 首块里出现牌名（%s）：第一段只做反映，先别报牌' % '、'.join(fcard[:3]))
    if '赌' in first_block:
        issues.append('Q8b 首块里出现「赌」：赌放在确认之后，不许开口就下注')
    if len(blocks) < 2:
        issues.append('Q8c 只有 1 块：分段交付至少要留一个停点（≥2 块）')

    return issues, info


def main():
    if len(sys.argv) < 2:
        print('用法: python reading-gate.py <文件> [--json]')
        return 2
    path = sys.argv[1]
    text = open(path, encoding='utf-8').read()
    issues, info = check(text)
    if '--json' in sys.argv:
        print(json.dumps({'file': path, 'ok': not issues, 'issues': issues, 'info': info},
                         ensure_ascii=False, indent=1))
    else:
        print('文件: %s' % path)
        for k, v in info.items():
            print('  %s: %s' % (k, v))
        if issues:
            print('不合格，%d 项:' % len(issues))
            for i in issues:
                print('  -', i)
        else:
            print('四道闸全过')
    return 0 if not issues else 1


if __name__ == '__main__':
    sys.exit(main())
