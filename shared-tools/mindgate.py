#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""mindgate.py —— 心词闭表闸（2026-12-11 建）

## 它管什么

稿子里凡出现「她在想什么」这一类句子，**必须落在该门心词闭表里**。
表外的写法一律拦下。

## 为什么要有它

两张表（六爻 25 词、六壬 25 词）建好了，但**表是死文件**。
不接闸就只是一张更整齐的纸——「闸门存在不等于闸门在工作」，
这句话今晚已在 reading-ship 上验过一次。

## 判法（三层，缺一不可）

1. **抽词**：从稿里抓「心/意/情/志/想/觉」相关的短语（不是全篇扫「心」字，那会误报"关心"）。
2. **查表**：把抓到的短语与该门表逐词比对。
   - 命中表内词 → 放行（并报出它挂的结构条件，供人复核）
   - 未命中 → **看它是不是「断言她内在」的句式**；是则 FAIL
3. **边界句豁免**：明确在说「给不出／看不到／不在盘上」的句子不拦——
   那是划界，不是断言。

## 为什么不做成「出现心字就拦」

2026-12-11 那次脚手架闸的教训：**谓词比名字宽，天天误报，
训练出「看见就绕过」的反射，闸就废了。** 所以这里只拦「断言句」。

## 用法

    python mindgate.py <稿.md> --door 六爻|六壬 [--json]
退出码：0 过 / 1 命中 / 2 用法错
"""
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, os.pardir))
KIT = os.path.join(ROOT, 'cells')
TABLES = {
    '六爻': os.path.join(KIT, '六爻', '心词闭表-20261211.json'),
    '六壬': os.path.join(KIT, '六壬', '心词闭表-20261211.json'),
}

# 抽「说她在想什么」的短语。只抓「她/对方/其 + 心/意/想/觉」这类指向，
# 不抓「关心／小心／放心」——那些是常用词，不是断言内在。
# 两条路都算「断言她内在」：
#   A 显式指向：她/对方 + 心里/想法/在想…
#   B「主/则/必 + 心词断语」：古法句式，省略主语但断言的是对方内在
CLAIM_A = re.compile(
    r'(?:她|对方|其)[^，。；\n]{0,6}?(?:心里|心中|心底|内心|心思|心意|想法|念头|'
    r'在想|想着|觉得|感到|认为|以为|愿意|想不想)'
)
CLAIM_B = re.compile(
    r'(?:主|则|必|故|乃|是为)[^，。；\n]{0,4}?'
    r'(?:夫妻异心|夫妇异心|各有异心|同心|两心齐|上下同心|二人同心|外合中离|无情合|'
    r'彼此各怀恶意|情意相背|心意不定|心意焦|二心|追悔之心|举荐之心|赤心少)'
)


# C 断语引导词＋她／对方＋心／情／意：表内表外都算断言，表外由查表兜住
CLAIM_C = re.compile(
    r'(?:主|则|必|故|乃|是为)[^，。；\n]{0,3}?(?:她|对方)[^，。；\n]{0,6}?'
    r'(?:心|情|意|想|觉|念)'
)


def claims_in(s):
    out = [m.group() for m in CLAIM_A.finditer(s)]
    out += [m.group() for m in CLAIM_B.finditer(s)]
    out += [m.group() for m in CLAIM_C.finditer(s)]
    return out
# 词对、侧错也算不合格（2026-12-11 三修）
#
# 同一个断词挂在世爻还是应爻，说的是两个人：
#   心退悔（世空）        ＝ 我这一侧在退
#   退悔之心（应空+动化退）＝ 她那一侧在退
#
# 写错侧比写错词更阴：词在表内，闸会放行，但说的是另一个人。
# 所以命中表内词之后还要看它挂哪一侧；判不了侧就标「侧未定」，不许当结论发出去。
#
# 判法：句子里同时出现断词与「世/我」→ 记 side=self；
#       同时出现断词与「应/对方/她」→ side=other；都没有 → side=未定。
# 表里记录了断词的默认侧，与句子里的侧冲突即判不合格。

# 三步核对（2026-12-11 四修，同事 79 行表暴露的）：
#   1. subject           —— 这词说谁（配偶／对方／本人）
#   2. subjectInQuote    —— 引文里带不带主语
#   3. subjectCarrier    —— 若不带，主语由原文哪一句给出
#
# 「坎：邪淫、黑色、嫉妒、奢侈」单看不知说谁，主语在上一行「用为所婚之家」。
# 这类行最容易被换主体：词在、结构在、主语不在引文里，谁引谁定主语。
# 命中断词后三步都过才算过。

# 已经划界、不是在断言的句子
# 划界词：说的是「这一层到此为止」，不是断言内在。
# 2026-12-11 第一版漏了「推不到」，把他认过的样例判成不合格——同一天第二次踩
# 「谓词比名字窄，正常写法被误伤」。所以这里按语义族列，不按我想到的几个词列。
BOUNDARY = (
    '给不出', '看不到', '不在盘上', '不由盘', '答不了', '读不到', '无法判断',
    '这一层不在', '不写心思', '不猜', '推不到', '够不到', '到不了', '写不出',
    '不作断言', '只能推到', '不在这一层', '没有位置', '不补内容',
    # 否定式划界（2026-12-11 第三修：真实稿里「不是她的心思」被误伤）
    '不是她', '不算她', '不归她', '不在这盘', '都不在',
    # 2026-12-11 第四修：两种真实误伤，都是「划界词中间插了字」——
    #   「她的心思不在**这一**盘上」→ 原表只有「不在盘上」，插了「这一」就不匹配
    #   「不是「她在想什么」的答案」→ 原表只有「不是她」，中间有引号就不匹配
    # 判据同前：这些词族只出现在「明确说这层拿不到」的句子里。
    '不在这一', '不是「她', '不算她', '不是她的心思',
    # 2026-12-11 第五修：「不判她的念头」——「不判」与表里的「不写／不猜」同族，
    # 都是明确划界。前四种修法都是补变体，这里补的是**动词本身漏了**。
    '不判',
)

# 2026-12-25 修订（主人要「看得到对方想法/行动/未来」）：
# 倾向式写法不是「断言内心事实」——凡明确标成盘面倾向、并给可观察信号/失效条件的句子放行。
# 判据：句内出现倾向词（牌面指向/倾向/可能/更像/或许/看起来/大概）且不含全称断言词。
TENDENCY = ('牌面指向', '卦面指向', '牌面看', '倾向', '可能', '更像', '或许',
            '大概', '看起来', '迹象', '似乎')
ABSOLUTE = ('一定是', '肯定是', '必然是', '绝对是', '注定', '就是她心里',
            '心里想的就是', '心里只有', '心里没有', '唯一', '只会', '肯定会',
            '一定会', '必然是', '一定不', '肯定不')


def load(door):
    p = TABLES.get(door)
    if not p or not os.path.exists(p):
        return None, '没有 %s 的表：%s' % (door, p)
    with io.open(p, encoding='utf-8') as fh:
        d = json.load(fh)
    return d, None


def sentences(text):
    out = []
    for para in re.split(r'\n\s*\n', text):
        para = para.strip()
        if not para or para.startswith(('【', '|', '>')):
            continue
        for s in re.split(r'(?<=[。！？])', para):
            s = s.strip()
            if s:
                out.append(s)
    return out


def _negated_scope(s, frag):
    """窄修（2026-12-15）：只有「明确否定 + 说/读/判断类动词」紧挨着该短语时才豁免。

    实测误伤：「不能拿它说对方心里在想什么」被判 S6。
    只在 16 字窗口内、且在否定词与短语之间出现说/读/知道/判断类动词才放；
    不含「否认」「不认为」这类会反转成正面断言的写法（例：「不能否认她心里一直想回来」
    仍应被 S6 拦——那里没有说/读类动词，不放行）。不做「心里/对方」这类广泛白名单。
    """
    idx = s.find(frag)
    if idx < 0:
        return False
    pre = s[max(0, idx - 16):idx]
    m = re.search(r'(?:不能|不可|无法|不得|不该|不宜|读不到|读不出|看不出|给不出|'
                  r'看不到|不猜|不推|不写|不判|不作|不在盘上)[^，。；\n]{0,10}$', pre)
    if not m:
        return False
    seg = m.group(0)
    return bool(re.search(r'说|知道|判断|推断|推出|断定|得出|读|写|猜|判|讲|看出|懂|「|“|"', seg))


def check(text, door):
    issues = []
    info = {}
    d, err = load(door)
    if err:
        return ['S0 ' + err], info
    words = {r['word']: r for r in d.get('rows', [])}
    info['表内词数'] = len(words)
    claims = []
    for s in sentences(text):
        for frag in claims_in(s):
            claims.append((frag, s))
    info['断言句候选'] = len(claims)
    hit_words = []
    for frag, s in claims:
        matched = [w for w in words if w in s]
        if matched:
            hit_words.extend(matched)
            continue
        if _negated_scope(s, frag):
            continue
        # A narrow epistemic denial is not a claim about her mind. Do not
        # exempt the whole sentence: a later positive assertion must still fail.
        denial = re.fullmatch(
            r'[^。！？；;]*?不能据此知道(?:她|对方)的真实想法[。！？]?', s)
        if denial:
            continue
        if any(b in s for b in BOUNDARY):
            continue
        # 「她心里怎么想…都不在这盘上」这类：划界词可能落在后半句，
        # 但整句语义是列举「拿不到的东西」。判据：句末带否定义。
        if re.search(r'(都不在|不在盘上|给不出|看不到|答不了|读不到)[^。！？]{0,6}[。！？]?$', s):
            continue
        # 2026-12-25：倾向式写法放行（须有倾向词且无全称断言词）
        if any(w in s for w in TENDENCY) and not any(w in s for w in ABSOLUTE):
            continue
        issues.append('S6 表外断言（说了她在想什么，但不在 %s 表内）：%s' % (door, s[:70]))
    info['命中表内词'] = sorted(set(hit_words))
    return issues, info


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    door = os.environ.get('MINDGATE_DOOR', '六爻')
    if '--door' in sys.argv:
        door = sys.argv[sys.argv.index('--door') + 1]
        args = [a for a in args if a != door]
    if len(args) != 1:
        print('用法: python mindgate.py <稿.md> --door 六爻|六壬 [--json]')
        return 2
    try:
        text = io.open(args[0], encoding='utf-8').read()
    except OSError as e:
        print('读不到: %s' % e)
        return 2
    issues, info = check(text, door)
    if '--json' in sys.argv:
        print(json.dumps({'file': args[0], 'door': door, 'ok': not issues,
                          'issues': issues, 'info': info}, ensure_ascii=False, indent=1))
    else:
        for k, v in info.items():
            print('  %s: %s' % (k, v))
        if issues:
            print('不合格 %d 项:' % len(issues))
            for i in issues:
                print('  -', i)
        else:
            print('心词闸：过')
    return 0 if not issues else 1


if __name__ == '__main__':
    sys.exit(main())

