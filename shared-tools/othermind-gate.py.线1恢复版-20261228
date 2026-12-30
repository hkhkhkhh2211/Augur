#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""othermind-gate.py —— 读对方闸（2026-12-25 建）

## 它管什么
每份「涉及对方」的解读，必须把《读对方-输出契约》五栏写出来，缺一不发：
  1 倾向  2 行动（含时间窗）  3 你的影响  4 走向  5 失效条件
只禁两类：全称内心断言（「她心里想的就是…」「一定…」）与无出处的心理断定。

## 判法
- 先判是否「涉彼」：正文出现 对方/他/她/她那边/对方那边 等对象词。
  不涉彼（比如只问自己）→ exit 2 NOT-APPLICABLE。
- 五栏各按语义族探针判：
  倾向：牌面指向/卦面指向/倾向/可能/更像/或许/看起来/似乎/大概
  行动：具体动作词 + 时间窗（一周/两周/三天/下个月/这周/近期/天内/时间窗）
  影响：你/你这边 + 做/如果/一旦/改/停/问 + 会/就/才
  走向：按现状/若改变/如果…就…/两条路/分为两行（同时出现两分支）
  失效：失效/撤回/算我错/不成立/若…出现就改判
- 负例必响：缺任一栏 → FAIL；全称内心断言（一定/肯定/心里觉得等，
  否定语境如「不承诺她一定会回来」不算）→ FAIL。
  五栏与断言只查公开正文（分界线前），分界后的内部记录不能凑栏。
退出码：0 过 / 1 不合格 / 2 不适用（非涉彼稿或用法错）
"""
import io
import json
import os
import re
import sys

OBJ = re.compile(r'对方|她那边|他那边|他|她')
TEND = re.compile(r'牌面指向|卦面指向|牌面看|倾向|可能|更像|或许|也许|大概|看起来|似乎|迹象')
ACT = re.compile(r'发消息|发来|回复|回|主动|约|见面|开口|说清|联系|来找|推进|退|收|停|问')
TIME = re.compile(r'一周|两周|三天|几天|\d+\s*天|\d+\s*周|下周|这周|下个月|一个月|近期|天内|月底|月初|时间窗')
INFL = re.compile(r'你(?:这边|先|要是|如果|一|不|别|停|问|追|改|做)|如果你|一旦你')
WALK = re.compile(r'按现状|按现在|若改变|如果改变|两条|两种走法|一是|二是|若他|如果他')
FAIL = re.compile(r'失效|撤回|算我错|不成立|改判|判错|若.{0,12}出现.{0,6}就')
BOUNDARY = '以上是解读正文'
INTERNAL = ('【成败依据】', '【内部记录】', '【追踪记录】', '【骨架】', '【场景】', '【牌面对应】')
ABSOLUTE = re.compile(
    r'(?<!不)(?:一定是|肯定是|必然是|绝对是)'
    r'|注定|心里想的就是|心里只有|心里没有'
    r'|心里(?:觉得|认为|在想)'
    r'|(?<!不)(?:一定|肯定|必然|绝对)不'
    r'|(?<!不)(?:一定|肯定|必然|绝对)(?:会|能)?(?:爱|喜欢|想你|主动|联系|回复|回来|复合|是真心)'
    r'|唯一的|只会是|这个人就是')
# 否定/不承诺语境不算肯定断言（例："它不承诺她一定会回来"）。
DENIAL = re.compile(r'(?:不承诺|不代表|不意味着|不能说|无法保证|不能保证|不一定|不能肯定|'
                    r'不敢肯定|无法确认|不确定|说不准|未必|并非|不是说|不能|无法|不敢|不该)'
                    r'[^。！？\n]{0,8}$')


def absolute_hits(text):
    out = []
    for m in ABSOLUTE.finditer(text):
        prefix = text[max(0, m.start() - 18):m.start()]
        if DENIAL.search(prefix):
            continue
        out.append(m.group(0))
    return out
QIMEN = re.compile(r'奇门|时干|值符|值使|遁甲')
ASTRO = re.compile(r'星盘|第七宫|宫头|宫主星|合盘|相位')
TABLE_REF_QIMEN = re.compile(r'读对方-操作表|奇门/读对方|取象位')
TABLE_REF_ASTRO = re.compile(r'读对方-操作表|星盘/读对方|取象位')

def public_body(text):
    """只查公开正文：分界线后是内部记录，五栏与断言不得靠记录段凑数。"""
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

def is_other(text):
    return bool(OBJ.search(text))

def check(text):
    issues, info = [], {}
    body = public_body(text)
    if not is_other(body):
        return issues, {'applicable': False}, False
    cols = {
        '倾向': bool(TEND.search(body)),
        '行动': bool(ACT.search(body)),
        '时间窗': bool(TIME.search(body)),
        '你的影响': bool(INFL.search(body)),
        '走向': bool(WALK.search(body)),
        '失效条件': bool(FAIL.search(body)),
    }
    info['五栏'] = cols
    names = {'倾向':'1 倾向','行动':'2 行动','时间窗':'2 行动的时间窗','你的影响':'3 你的影响','走向':'4 走向','失效条件':'5 失效条件'}
    for k, ok in cols.items():
        if not ok:
            issues.append('缺栏 %s' % names[k])
    hits = absolute_hits(body)
    if hits:
        issues.append('全称内心断言：%s' % hits[0])
    if QIMEN.search(body) and not TABLE_REF_QIMEN.search(body):
        issues.append('涉奇门但没引《cells/奇门/读对方-操作表.md》的取象位')
    if ASTRO.search(body) and not TABLE_REF_ASTRO.search(body):
        issues.append('涉星盘但没引《cells/星盘/读对方-操作表.md》的取象位')
    return issues, info, True

def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    if len(args) != 1:
        print('用法: python othermind-gate.py <稿.md> [--json]')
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
    else:
        if not applicable:
            print('RESULT=NOT-APPLICABLE（非涉彼稿）')
            return 2
        if issues:
            print('不合格 %d 项:' % len(issues))
            for i in issues: print('  -', i)
            print('RESULT=FAIL')
        else:
            print('读对方闸：过（五栏齐）')
            print('RESULT=PASS')
    if not applicable:
        return 2
    return 1 if issues else 0

if __name__ == '__main__':
    sys.exit(main())
