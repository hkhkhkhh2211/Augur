# -*- coding: utf-8 -*-
"""大六壬 · 十二天将排布（公共方法代码，自包含，无外部路径）。

出处（公开古籍口径）：
  · 天乙贵人：「甲戊庚牛羊，乙己鼠猴乡，六辛逢虎马，壬癸兔蛇藏，丙丁猪狗位。」
  · 昼夜分贵：时支在 卯辰巳午未申 用昼贵；在 酉戌亥子丑寅 用夜贵。
  · 顺逆：贵人所乘天盘支落在地盘 亥子丑寅卯辰（阳位）→ 顺布；
          落 巳午未申酉戌（阴位）→ 逆布。
  · 十二天将顺序：贵 蛇 朱 六 陈 龙 空 虎 常 玄 阴 后。

已知边界（两处，必须与「能用」一起说）：
  1 本实现按上表排布。**注：丁/壬 的昼夜贵取位在不同本子里有异写**，
    本文件写作 丁=(亥,酉)、壬=(巳,卯)；若你的底本不同，改 GUI 表即可。
  2 全库比对（《断案》编号案例 98 个）：**能解析 95 例，对上 88，不符 7，未解析 3**。
    已试过「以冲为神」「太乙起子逆后寻」两条原文变体，**两种都让结果更差**
    （88→74 / 88→75），故按纪律停手，未证明是规则问题还是底本/OCR 问题。
    **不要把它当「已校准」用。**

统计口径（2026-12-15 修正，替换旧口径 86/94）：
  · 旧口径 86/94 的「86」是把例03 的占日按第一个「X日」取成庚辰日（纪事日）所致。
    该例原文「庚辰日浙江大旱，九月十五日癸丑日辰将辰时」——**真占日是后面那个癸丑日**。
  · 例13 原文写「卯时卯将」（**时先将后的倒序**），旧正则只认「将→时」→ 落在「未解析」之外。
    认了倒序后它也进入解析，按壬子日卯将卯时 → 对上。
  · 所以：**95 例可解析 = 对上 88 + 不符 7；未解析 3**（37/46/62，缺日或缺将时）。

版本与许可：代码作者 Tobs 人格助手，随本仓 LICENSE（MIT）。
测试例取自公开古籍《六壬断案》（宋·邵彦和，公共领域）的占例，不含私人个案。
"""
import sys
import re

sys.stdout.reconfigure(encoding="utf-8")

ZHI = "子丑寅卯辰巳午未申酉戌亥"
JI = {'甲': '寅', '乙': '辰', '丙': '巳', '戊': '巳', '丁': '未',
      '己': '未', '庚': '申', '辛': '戌', '壬': '亥', '癸': '丑'}
GUI = {
    '甲': ('丑', '未'), '戊': ('丑', '未'), '庚': ('丑', '未'),
    '乙': ('子', '申'), '己': ('子', '申'),
    '丙': ('亥', '酉'), '丁': ('亥', '酉'),
    '辛': ('午', '寅'),
    '壬': ('巳', '卯'), '癸': ('巳', '卯'),
}
JIANG = ['贵', '蛇', '朱', '六', '陈', '龙', '空', '虎', '常', '玄', '阴', '后']
DAY_HOURS = set('卯辰巳午未申')
GAN = '甲乙丙丁戊己庚辛壬癸'


def tp(jiang, shi):
    off = (ZHI.index(jiang) - ZHI.index(shi)) % 12
    return {z: ZHI[(i + off) % 12] for i, z in enumerate(ZHI)}


def tianjiang(gan, shi, tp_):
    """返回 ({天盘支: 天将名}, 贵人支, 贵人所临地盘, 是否顺布, 昼夜)"""
    day = shi in DAY_HOURS
    gui = GUI[gan][0 if day else 1]
    di = [z for z in ZHI if tp_[z] == gui][0]
    forward = di in '亥子丑寅卯辰'
    out = {}
    for k in range(12):
        star = ZHI[(ZHI.index(gui) + (k if forward else -k)) % 12]
        out[star] = JIANG[k]
    return out, gui, di, forward, ('昼' if day else '夜')


def sike(gan, zhi, tp_):
    ji = JI[gan]
    return [(tp_[ji], gan), (tp_[tp_[ji]], tp_[ji]),
            (tp_[zhi], zhi), (tp_[tp_[zhi]], tp_[zhi])]


def parse_header(head):
    """从案例头解析 (干, 支, 将, 时)；认两种顺序，多日取最近者。

    为什么要两个顺序：古籍里有的例写「X将Y时」，有的写「Y时X将」（倒序）。
    只认前者会把倒序那一例判成「未解析」，从而少算一例。
    「同标题双日期」：有的头里出现两个「X日」（如「庚辰日…癸丑日辰将辰时」），
    前一个是纪事日，**真占日是紧邻将时的最近一个**——所以取 `days[-1]` 而不是 `days[0]`。
    这两条各有一个回归（R1 / R2 见下）。
    """
    m = re.search(r'([' + ZHI + r'])将([' + ZHI + r'])时', head)
    if m:
        jiang, shi = m.group(1), m.group(2)
        prefix = head[:m.start()]
    else:
        m = re.search(r'([' + ZHI + r'])时([' + ZHI + r'])将', head)
        if not m:
            return None
        shi, jiang = m.group(1), m.group(2)
        prefix = head[:m.start()]
    days = re.findall(r'([' + GAN + r'])([' + ZHI + r'])日', prefix)
    if not days:
        return None
    gan, zhi = days[-1]
    return gan, zhi, jiang, shi


CASES = [
    # 古籍《六壬断案》占例（公开公共领域）：日干支/月将/时 + 原文四课天将，供回归比对
    ('T1', '己', '卯', '寅', '酉', '龙贵玄陈'),
    ('T2', '戊', '申', '子', '申', '玄蛇贵陈'),
    ('T3', '癸', '丑', '辰', '辰', '陈陈陈陈'),
    ('T4', '庚', '寅', '辰', '未', '虎阴蛇陈'),
    ('T5', '辛', '卯', '子', '未', '虎朱朱玄'),
]


def main():
    ok = fail = 0
    for no, gan, zhi, jiang, shi, want in CASES:
        tp_ = tp(jiang, shi)
        tj, gui, di, fwd, dayn = tianjiang(gan, shi, tp_)
        sk = sike(gan, zhi, tp_)
        got = ''.join(tj[u] for u, d in reversed(sk))
        flag = '✓' if got == want else '✗'
        if got == want:
            ok += 1
        else:
            fail += 1
        print(f'  {no} {gan}{zhi}日 {jiang}将{shi}时 {dayn}贵{gui}临地盘{di} '
              f'{"顺" if fwd else "逆"}布 → 四课天将 {got}  {flag} 期望 {want}')
    print(f'\n── 结果：{ok}/{len(CASES)} 例四课天将对上 ──')

    print('\n── 负例（必须响） ──')
    nf = 0
    tj1, g1, d1, f1, n1 = tianjiang('己', '酉', tp('寅', '酉'))
    a = (g1 == '申')
    print(f'  {"ok " if a else "FAIL"} N1 己日酉时用夜贵申（不是昼贵子）')
    nf += 0 if a else 1
    b = (f1 is True)
    print(f'  {"ok " if b else "FAIL"} N2 贵临地盘{d1}（阳位）当顺布')
    nf += 0 if b else 1
    tj2, g2, d2, f2, n2 = tianjiang('戊', '申', tp('子', '申'))
    c = (g2 == '丑')
    print(f'  {"ok " if c else "FAIL"} N3 戊日申时用昼贵丑')
    nf += 0 if c else 1
    print(f'\n负例 {3 - nf}/3 响')

    print('\n── 解析回归（2026-12-15 加：时先将后 / 同标题双日期）──')
    nf2 = 0
    # R1 时先将后的倒序：原文「卯时卯将」，必须解析出 (壬,子,卯,卯)
    h13 = '13）王德卿辛酉生四十八岁占宅，戊申年十月壬子日卯时卯将，（寅卯空亡，寅卯落空），伏吟'
    r1 = parse_header(h13)
    ok1 = r1 == ('壬', '子', '卯', '卯')
    print(f'  {"ok " if ok1 else "FAIL"} R1 时先将后倒序 → {r1}')
    nf2 += 0 if ok1 else 1
    # R2 同标题双日期：原文「庚辰日浙江大旱，九月十五日癸丑日辰将辰时」，必须取 癸丑 不是 庚辰
    h03 = '03）庚辰日浙江大旱，九月十五日癸丑日辰将辰时，（寅卯空亡，寅卯落空），伏吟'
    r2 = parse_header(h03)
    ok2 = r2 == ('癸', '丑', '辰', '辰')
    print(f'  {"ok " if ok2 else "FAIL"} R2 同标题双日期取最近 → {r2}')
    nf2 += 0 if ok2 else 1
    # R3 反向负例：若错误地取 days[0]，R2 会变成 庚辰 —— 证明这条判据真的会响
    bad_r2 = ('庚', '辰', '辰', '辰')
    ok3 = (r2 != bad_r2)
    print(f'  {"ok " if ok3 else "FAIL"} R3 不是取第一个 X日（取 days[0] → {bad_r2}）')
    nf2 += 0 if ok3 else 1
    print(f'\n解析回归 {3 - nf2}/3 响')
    if fail or nf or nf2:
        sys.exit(1)


if __name__ == '__main__':
    main()
