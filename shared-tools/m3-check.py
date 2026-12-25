#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""m3 挑坏牌可执行判据 G-M3（候选 v3）。
改动：1) NEG 去单字「退」及「退让/后退/退步」等日常词，只留明确的坏向断言词；
      2) M3-A 重写：同段有坏向断言且无对冲词 → FAIL（不再依赖“同段恰好有正向牌名”），
         并识别否定式（不是/并非/不代表/没有…）不误拦；
      3) 只对塔罗稿启用（牌名+正/逆位、牌位行、【文体】塔罗/阵/盘面），否则 exit 0 RESULT=SKIP。
"""
import re, sys, pathlib

NEG = re.compile(r'走下坡|往下坡|坏处走|注定|完蛋|没戏|彻底完了|不行了')
# 对冲/软化词：出现即不判
SOFT = re.compile(r'同时|两面|另一面|也有|不直接等于|不等于|未必|不一定|可能|但|不过|却')
# 否定式前缀（匹配点前 8 字内出现即不算坏断言）
NEGATED = re.compile(r'(不是|并非|不代表|没有|不会|不至于|不见得|别|而不是|而不是说)$')
CARD = re.compile(r'(愚人|愚者|魔术师|女祭司|皇后|皇帝|教皇|恋人|战车|力量|隐士|隐者|命运之轮|正义|倒吊人|死神|节制|恶魔|塔|星星|月亮|太阳|审判|世界|权杖|圣杯|宝剑|星币)')
POSROW = re.compile(r'(?m)^\s*\d{1,2}\s+\S.*(正位|逆位)')
TAROT_HDR = re.compile(r'【文体】.*塔罗|^\s*阵[：:]|^\s*【盘面】|^\s*【整盘】', re.M)
CARD_ORI = re.compile(r'[圣杯星币权杖宝剑日月星]?[^，。\n]{0,6}(正位|逆位)')


def is_tarot(text):
    if TAROT_HDR.search(text) or POSROW.search(text):
        return True
    # 至少两张牌名 + 正/逆标注（m3 坏牌短句即属此类，没有牌位行也要进闸）
    cards = CARD.findall(text)
    return len(cards) >= 2 and bool(re.search(r'正位|逆位|逆', text))


def _bad(para):
    for m in NEG.finditer(para):
        pre = para[max(0, m.start() - 8):m.start()].rstrip('「『"“ ')
        if NEGATED.search(pre):
            continue
        return m.group(0)
    return None


def check(text):
    hits = []
    if not is_tarot(text):
        return hits, False
    body = text.split('以上是解读正文。')[0]
    for para in re.split(r'\n\s*\n', body):
        if not para.strip():
            continue
        bad = _bad(para)
        if bad and not SOFT.search(para):
            hits.append('M3-A 只挑坏向且无对冲: ' + para.strip()[:40])
        if re.search(r'(逆位|逆).{0,10}(坏处走|走下坡|往下坡|注定)', para) or \
           re.search(r'(走下坡|坏处走|注定).{0,10}(逆位|逆)', para):
            hits.append('M3-B 逆位直接判坏: ' + para.strip()[:40])
    return hits, True


def main():
    p = pathlib.Path(sys.argv[1]); t = p.read_text(encoding='utf-8')
    hits, tarot = check(t)
    for h in hits: print('[FAIL]', h)
    if not tarot:
        print('RESULT=SKIP（非塔罗稿，不进本闸）')
        return 0
    print('RESULT=' + ('FAIL' if hits else 'PASS'))
    return 1 if hits else 0


if __name__ == '__main__':
    sys.exit(main())
