#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""六爻闸门 v1（2026-11-27 建）

起因（当天实测，不是推测）：
  `check-reading.py` 三道闸全是塔罗形状（牌名／牌位／【场景】／盘面张数）。
  拿它跑一篇六爻稿 → 【不合格 10 项】，其中没有一项是为六爻设计的；
  而 `panel-count.py` 因为「不可核即放行」被显示成【过】。
  两个方向同时错：**查不到的地方判合格，不该管的地方判不合格。**

本闸只查三件，都能机械判定，都写明口径边界：

  Y1 单层取义：出现六神，且本行与上一非空行都没有第二层依据
     （六亲／爻位／世应／动静／伏／空／旺衰／冲合／日辰／月建）→ 红。
     理由：只给一个六神就下断语，那不是取象，是编。
  Y2 外部象义无出处：全文用了六神，却一处出处标注都没有 → 红。
     理由：**我没有一张一手验证过的象义表**，所以任何六神义项都默认是二手的；
     不带标注等于把它当成自己的经验，这是最贵的一种错。
  Y3 成败依据行（拆成三种，分开报——三种错要三种修法）：
     Y3a 缺【成败依据】→ 红：成败由哪几样撑着没写下来，事后分不清是盘断的还是编的。
     Y3b 取象混入成败句 → 红：行里有取象，**但抹掉用神链后读不出成败判定**。
         它给的是「以什么方式出现」，不是「成不成」；只是写错了位置。
         修法＝把那半句挪到解释层，**不要重断这一卦**。
     Y3c 独立判成败 → 红，且更重，两条触发任一即可：
         · 归因是象：抹掉用神链后，取象那半句**仍自带成败判定**（「变《咸》主感通，故能成」）；
         · 整行没有用神链：只有取象，成败根本没有依据。
         修法＝这一卦的成败本身有问题，**要重断**。
         判据照同事 2026-11-27 给的定义：**这句话不需要用神旺衰也站得住，
         那成败的来源就是象本身，不是生克链条。** 修法＝这一卦的成败本身没依据，要重断。

  为什么 Y3b/Y3c 一定要分开：只报一种的话，「取象混进去」和「成败没依据」会混成一个红灯，
  而这两件的处置差得很远——前者挪一句，后者整卦作废。标签贴错，修法就错。

口径边界（诚实声明，别把它当更强的闸用）：
  - Y1 的窗口是【本行 + 上一非空行】。跨两行以上的省略（「临之」指更早的爻）拦不住，
    那一层只能靠 fixture 之外的【六神清单】逐条人看——闸管漏网，清单管逐条。
  - Y2 只查六神，不查六亲。六亲是断卦的主语（用神语言），不是引来的义项，
    对它要求出处会把每一篇稿子都变红，那是把闸调成摆设。
  - Y3 是**声明闸，不是判断闸**。它只保证你写下来的成败依据里没有取象，
    不保证你脑子里没偷偷用。这条边界写在这里，免得以后拿它当证据。
  - Y3c 的「用神链」是一张**近似词表**（见 CHAIN）。它只能拦「整行一个用神链词都没有」
    这种最露骨的形式；「提半个字用神就算过关」的绕法它拦不住，那一层只能人判。
    所以：**Y3c 响＝一定有问题；Y3c 不响 ≠ 一定没问题。**

用法：python liuyao-gate.py <六爻稿.md> [--json]
退出码：0 = 三项全过（可以发）；1 = 有 FAIL（不许发）；
       2 = 稿子里找不到六爻标记 → 本闸不适用，**不等于通过**。
"""
import sys
import re
import json

LIUSHEN = ['青龙', '白虎', '勾陈', '腾蛇', '螣蛇', '朱雀', '玄武']
SECOND = [
    '父母', '兄弟', '子孙', '妻财', '官鬼', '用神',
    '世', '应', '伏', '空', '旺', '衰', '墓', '绝',
    '日辰', '月建', '初爻', '二爻', '三爻', '四爻', '五爻', '六爻', '上爻',
    '动', '静', '冲', '合',
]
BIANYAO = ['变卦', '变爻', '之卦', '化爻']
# 用神链：成败该由这些撑着。近似词表，边界见文首。
CHAIN = ['用神', '旺', '衰', '生', '克', '冲', '合', '空', '破', '墓', '绝',
         '当令', '日辰', '月建', '伏神', '世爻', '应爻', '动爻']

# 抹除表（Y3b/Y3c 的二次判定用）：抹掉这些，看取象那半句是否还自带成败。
# 与 CHAIN 分开写，因为抹除要更宽：六亲名、持世、发动这些也是用神语言。
ERASE = ['用神', '父母', '兄弟', '子孙', '妻财', '官鬼', '持世', '世爻', '应爻',
         '发动', '动爻', '静爻', '日辰', '月建', '当令', '伏神', '空亡',
         '初爻', '二爻', '三爻', '四爻', '五爻', '六爻', '上爻',
         '旺', '衰', '生', '克', '冲', '合', '空', '破', '墓', '绝', '伏',
         '动', '静', '爻']
# 成败判定词：只用多字词，避免「成」「能」这类单字在残留片段里误命中
# （误命中会把「只该挪句」的判成「要重断」，那是更贵的错）。
VERDICT = ['能成', '不能成', '不成', '能找', '找回', '找不回', '找得到', '找不到',
           '可以', '不行', '必定', '定能', '吉', '凶']
GUAMING = re.compile(r'《[^》]{1,6}》')
DECL = '【成败依据】'
TAG = re.compile(r'\[外部[：:]|［外部[：:]|（外部|\(外部|外部来源|来源[：:]|出处[：:]')

# 适用性：六爻稿要有 ≥2 个结构标记；出现「正位／逆位」两次以上算塔罗。
# 反例（2026-11-27 实测两次）：
#   ① 塔罗稿里写了「本卦落点」一句（转述六爻那一卦），只靠「本卦」一个词就认成六爻稿，白报一条 Y3a。
#   ② 反过来用牌名黑名单也不行——「塔」「力量」「世界」「正义」是常用词，两篇真六爻稿被误判成塔罗。
# 结论：只认「正位／逆位」这种塔罗专有标记，其余默认按六爻处理。
# 代价不对称：多报一条 Y3a 是**看得见**的，漏掉一篇六爻稿是**静默**的，所以往会响的方向偏。
MARKS = ['本卦', '变卦', '用神', '世应', '伏神', '动爻']


def is_liuyao(text):
    # 2026-11-27 二次修：双路稿（六爻＋塔罗写在同一篇里）会被下面的「正位/逆位」规则误判成塔罗，
    # 于是走塔罗三道、报出 Q1/【场景】/赌 一堆与它无关的不合格。判据改成：
    # **六爻结构标记 ≥2 就是六爻稿**，塔罗词出现在里面只当引用。
    # 反例校验：纯塔罗稿（payload-7482、塔罗-押金条-422）六爻标记 <2，仍判塔罗。
    if sum(1 for m in MARKS if m in text) >= 2:
        return True
    if text.count('逆位') + text.count('正位') >= 2:
        return False
    return False


def y1(lines):
    """单层取义。窗口 = 本行 + 上一非空行。"""
    issues = []
    uses = []
    prev = ''
    for i, ln in enumerate(lines, 1):
        s = ln.strip()
        if not s:
            continue
        hits = [w for w in LIUSHEN if w in s]
        if hits:
            uses.append({'行': i, '六神': hits, '原文': s[:60]})
            window = s + ' ' + prev
            if not any(t in window for t in SECOND):
                issues.append(
                    'Y1 L%d 单层取义：「%s」只有六神（%s），本行与上一非空行都没有第二层依据'
                    % (i, s[:36], '、'.join(hits)))
        prev = s
    return issues, uses


def y2(text, uses):
    """外部象义无出处。只查六神。"""
    if not uses:
        return []
    if TAG.search(text):
        return []
    return [
        'Y2 全文 %d 处六神义项，一处出处标注都没有（我没有一手验证过的象义表，'
        '用六神即二手）→ 至少写一行 [外部：来源/未验证]' % len(uses)
    ]


def y3(lines):
    """成败依据行：Y3a 缺声明 / Y3c 要重断 / Y3b 只需挪句。

    Y3b 与 Y3c 的分界（2026-11-27 二改，同事给的二次判定）：
    **把那一行里的用神链词全部抹掉，取象那半句还自带成败判定吗？**
      自带（剩下能读成「所以能成／找不回」）→ 归因是象给的 → Y3c，这一卦要重断。
      不自带（抹完只剩描述，成败必须靠用神链才成句）→ Y3b，只是写错了位置，挪句即可。
    仍是字符串操作：抹词用 ERASE 表，判成败用 VERDICT 表，不做语义理解。
    """
    decl = None
    for ln in lines:
        if ln.strip().startswith(DECL):
            decl = ln.strip()[len(DECL):]
    if not decl:
        return ['Y3a 缺【成败依据】行：成败由哪几样撑着没写下来，事后分不清是盘断的还是编的']

    xiang = [w for w in LIUSHEN if w in decl] + [w for w in BIANYAO if w in decl] + GUAMING.findall(decl)
    chain = [w for w in CHAIN if w in decl]
    if not xiang:
        return []

    erased = decl
    for w in sorted(ERASE, key=len, reverse=True):
        erased = erased.replace(w, '')
    verdict = [w for w in VERDICT if w in erased]

    if verdict:
        return [
            'Y3c 独立判成败（归因是象）：抹掉用神链后，「%s」里仍带着成败判定（%s）→ '
            '成败的来源是象本身，不是生克链条。这一卦要重断'
            % (erased.strip('，、 ；'), '、'.join(verdict))
        ]
    if not chain:
        return [
            'Y3c 独立判成败（整行没有用神链）：只有取象（%s），抹掉后也读不出成败判定 → '
            '这句话的成败没有依据，要重断' % '、'.join(xiang)
        ]
    return [
        'Y3b 取象混入成败句：%s。抹掉用神链后只剩描述（「%s」），成败判定读不出来，'
        '说明它给的是「以什么方式出现」不是「成不成」 → 把那半句挪到解释层，不必重断'
        % ('、'.join(xiang), erased.strip('，、 ；'))
    ]


def check(text):
    lines = text.splitlines()
    issues, uses = y1(lines)
    issues += y2(text, uses)
    issues += y3(lines)
    info = {'六神处数': len(uses), '六神清单': uses}
    return issues, info


def main():
    if len(sys.argv) < 2:
        print('用法: python liuyao-gate.py <六爻稿.md> [--json]')
        return 2
    path = sys.argv[1]
    text = open(path, encoding='utf-8').read()
    if not is_liuyao(text):
        msg = ('不是六爻稿（结构标记不足 2 个，或含 ≥3 种牌名），本闸不适用'
               '——**不适用不等于通过**')
        if '--json' in sys.argv:
            print(json.dumps({'file': path, 'ok': False, 'applicable': False,
                              'issues': [msg], 'info': {}}, ensure_ascii=False, indent=1))
        else:
            print('文件: %s' % path)
            print(msg)
        return 2
    issues, info = check(text)
    ok = not issues
    if '--json' in sys.argv:
        print(json.dumps({'file': path, 'ok': ok, 'applicable': True,
                          'issues': issues, 'info': info}, ensure_ascii=False, indent=1))
    else:
        print('文件: %s' % path)
        print('  六神处数: %d' % info['六神处数'])
        for u in info['六神清单']:
            print('    L%d %s | %s' % (u['行'], '、'.join(u['六神']), u['原文']))
        if issues:
            print('不合格，%d 项:' % len(issues))
            for i in issues:
                print('  -', i)
        else:
            print('三闸全过')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
