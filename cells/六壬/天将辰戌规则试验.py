# -*- coding: utf-8 -*-
"""六壬天将·太乙起子逆后寻 —— 按《六壬大全》原文另一条。

原文：「贵人若临辰戌上者，则巳上起子，辰上起丑，卯上起寅，寅上起卯，
  丑上见辰，子上见巳，亥上见午，戌上见未，酉上见申，申上见酉，
  未上见戌，午上见亥，此谓太乙起子逆后寻也。」

即：当贵人临辰或戌时，十二天将从「巳位起子」开始，逆行排列：
  巳=子(贵), 辰=丑(蛇), 卯=寅(朱), 寅=卯(六), 丑=辰(陈), 子=巳(龙),
  亥=午(空), 戌=未(虎), 酉=申(常), 申=酉(玄), 未=戌(阴), 午=亥(后)

原文另说「诸将并随天乙顺逆、前后取之」——但这条重排序列本身是固定的逆行。

试：当贵人所临地盘支 di 是辰或戌时，用这套固定重排覆盖默认排法。
看能否把 base 的 86/94 提升。
"""
import sys, re, pathlib
sys.stdout.reconfigure(encoding="utf-8")

CORPUS = pathlib.Path(r"D:\dsh\home\botharness\bots\bot-27f8ac2ca45f4f2abd8850ab8e744535\memory\divination-kit\corpus")
ZHI = "子丑寅卯辰巳午未申酉戌亥"
JI = {'甲':'寅','乙':'辰','丙':'巳','戊':'巳','丁':'未','己':'未','庚':'申','辛':'戌','壬':'亥','癸':'丑'}
GUI = {'甲':('丑','未'),'戊':('丑','未'),'庚':('丑','未'),'乙':('子','申'),'己':('子','申'),
       '丙':('亥','酉'),'丁':('亥','酉'),'辛':('午','寅'),'壬':('巳','卯'),'癸':('巳','卯')}
JIANG = '贵蛇朱六陈龙空虎常玄阴后'
DAY = set('卯辰巳午未申')

# 「太乙起子逆后寻」固定重排：天盘支 → 天将
NIHOU = {}
seq = [('巳','贵'),('辰','蛇'),('卯','朱'),('寅','六'),('丑','陈'),('子','龙'),
       ('亥','空'),('戌','虎'),('酉','常'),('申','玄'),('未','阴'),('午','后')]
for zhi, j in seq:
    NIHOU[zhi] = j


def tp(j, s):
    off = (ZHI.index(j) - ZHI.index(s)) % 12
    return {z: ZHI[(i + off) % 12] for i, z in enumerate(ZHI)}


def tianjiang(gan, shi, tp_, mode):
    day = shi in DAY
    gui = GUI[gan][0 if day else 1]
    di = [z for z in ZHI if tp_[z] == gui][0]
    fwd = di in '亥子丑寅卯辰'
    if mode == 'nihou' and di in '辰戌':
        # 贵人临辰戌 → 用固定的「太乙起子逆后寻」天盘支→天将表
        return dict(NIHOU)
    out = {}
    for k in range(12):
        out[ZHI[(ZHI.index(gui) + (k if fwd else -k)) % 12]] = JIANG[k]
    return out


def sike(gan, zhi, tp_):
    ji = JI[gan]
    return [(tp_[ji], gan), (tp_[tp_[ji]], tp_[ji]),
            (tp_[zhi], zhi), (tp_[tp_[zhi]], tp_[zhi])]


t = (CORPUS / '六壬断案.txt').read_text(encoding='utf-8', errors='replace')
lines = [l.replace('\u3000', ' ') for l in t.split('\n')]
heads = [(i, l) for i, l in enumerate(lines) if re.match(r'^\d\d）', l)]
JJ = '贵蛇朱六陈龙空虎常玄阴后'

cases = []
for k, (i, h) in enumerate(heads):
    end = heads[k + 1][0] if k + 1 < len(heads) else min(i + 10, len(lines))
    block = '\n'.join(lines[i:end])
    m2 = re.search(r'([子丑寅卯辰巳午未申酉戌亥])将([子丑寅卯辰巳午未申酉戌亥])时', h)
    if not m2: continue
    m3 = re.search(r'([甲乙丙丁戊己庚辛壬癸])([子丑寅卯辰巳午未申酉戌亥])日', h[:m2.start()])
    if not m3: continue
    mz = re.search(r'(['+JJ+r'])\s*(['+JJ+r'])\s*(['+JJ+r'])\s*(['+JJ+r'])[\s\t]+([父兄财官子鬼])', block)
    if not mz: continue
    cases.append((h[:3], m3.group(1), m3.group(2), m2.group(1), m2.group(2), ''.join(mz.groups()[:4])))

for mode in ('base', 'nihou'):
    ok = 0
    fails = []
    for tag, gan, zhi, jiang, shi, want in cases:
        T = tp(jiang, shi)
        S = list(reversed(sike(gan, zhi, T)))
        tb = tianjiang(gan, shi, T, mode)
        got = ''.join(tb[u] for u, _ in S)
        if got == want: ok += 1
        else: fails.append(tag)
    print("mode=%-6s  %d/%d  失败:%s" % (mode, ok, len(cases), ' '.join(fails[:12])))
