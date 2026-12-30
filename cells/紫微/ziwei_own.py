#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ziwei_own.py —— 自写紫微斗数排盘（纯标准库；历法用本仓 vendor 的 lunar_python）。

口径来源（本机 memory，只读）：
- cells/紫微/判法稿-客户19951115.md（手工盘样例：1995-11-15 00:30 男）
- cells/紫微/口径卡.md、01-形貌取法卡-紫微斗数全书卷一-20261201.md
- 《紫微斗数全书》卷一所载：安命身宫、五虎遁宫干、纳音五行局、安紫微诸星诀、安天府诸星诀、十干四化。

不用 iztro / ziwei-doushu 等任何第三方排盘库（只把 iztro 输出当对照，不 import 它）。
规则依据写在每个函数上面。

用法：
  python ziwei_own.py --date 1995-11-15 --time 00:30 --gender male [--json]
"""
import argparse
import json
import os
import sys

STEMS = '甲乙丙丁戊己庚辛壬癸'
BRANCHES = '子丑寅卯辰巳午未申酉戌亥'


def _load_lunar_python():
    """本仓自带的 lunar_python（旧历转换用；不算别人的排盘库）。"""
    here = os.path.dirname(os.path.abspath(__file__))
    cands = [
        os.environ.get('AUGUR_LUNAR_PYTHON', ''),
        os.path.join(here, 'vendor', 'lunar_python'),
        r'D:\讨论专区\人设历代版本\大肥鱼工作区\.botharness\open-source-package\divination-skills\liuyao\engine\vendor',
        r'D:\dsh\home\botharness\bots\bot-8745ddd9b6084997af29c840700854ad\memory\divination\liuyao\engine\vendor',
    ]
    for c in cands:
        if c and os.path.isdir(os.path.join(c, 'lunar_python')):
            sys.path.insert(0, c)
            break
    from lunar_python import Solar  # noqa: E402
    return Solar


# 安命宫：寅起正月，顺数至生月，再从生月宫起子时，逆数至生时（子=0…亥=11）。
# 命宫地支 index = (寅=2 + (月-1) - 时index) mod 12。
# 身宫：同上但顺数时 → (2 + (月-1) + 时index) mod 12。
def soul_body_branch(month, hour_index):
    soul = (2 + (month - 1) - hour_index) % 12
    body = (2 + (month - 1) + hour_index) % 12
    return soul, body


# 五虎遁（定寅宫天干）：甲己之年丙作首，乙庚之岁戊为头，丙辛必定寻庚起，丁壬壬位顺行流，戊癸何方发，甲寅之上好追求。
def yin_month_stem(year_stem_index):
    return ((year_stem_index % 5) * 2 + 2) % 10


def palace_stem(branch_index, year_stem_index):
    base = yin_month_stem(year_stem_index)
    off = (branch_index - 2) % 12
    return (base + off) % 10


# 六十甲子纳音（紫微斗数全书 · 论五行局：以命宫干支纳音定局）。
NAYIN = [
    '海中金', '炉中火', '大林木', '路旁土', '剑锋金',
    '山头火', '涧下水', '城头土', '白蜡金', '杨柳木',
    '泉中水', '屋上土', '霹雳火', '松柏木', '长流水',
    '沙中金', '山下火', '平地木', '壁上土', '金箔金',
    '覆灯火', '天河水', '大驿土', '钗钏金', '桑柘木',
    '大溪水', '沙中土', '天上火', '石榴木', '大海水',
]


def ganzhi_index(stem, branch):
    """该干该支在六十甲子中的序号（0..59），要求阴阳相配。"""
    for i in range(60):
        if i % 10 == stem and i % 12 == branch:
            return i
    raise ValueError('阴阳不配：%s%s' % (STEMS[stem], BRANCHES[branch]))


def five_elements_class(stem, branch):
    """五行局：纳音五行 → 水二局 / 木三局 / 金四局 / 土五局 / 火六局。"""
    ny = NAYIN[ganzhi_index(stem, branch) // 2]
    elem = ny[-1]
    return {'水': ('水二局', 2), '木': ('木三局', 3), '金': ('金四局', 4),
            '土': ('土五局', 5), '火': ('火六局', 6)}[elem]


# 安紫微星（《紫微斗数全书》：局数除日数，商数宫前走；若见数无余，便要起虎口；日数小于局，还直宫中守）。
# 实现：offset 从 0 起，divisor = 日 + offset，除到整除为止；
# 商 = floor(divisor/局) % 12，ziweiIndex = 商 - 1（寅为 0）；offset 偶 → +offset，奇 → -offset。
# 这是 iztro 的等价写法（该诀的常见展开）；结果需与手工盘/经典盘对拍。
def ziwei_index(day, bureau):
    offset = 0
    while True:
        divisor = day + offset
        q, r = divmod(divisor, bureau)
        if r == 0:
            break
        offset += 1
    q %= 12
    idx = q - 1
    idx += offset if offset % 2 == 0 else -offset
    return idx % 12


# 安天府：与紫微相对（寅起 0 计：tianfu = (12 - ziwei) % 12）。
def tianfu_index(zi):
    return (12 - zi) % 12


# 紫微星系（逆）：紫微、天机、（空一）、太阳、武曲、天同、（空二）、廉贞。
ZIWEI_GROUP = [(0, '紫微'), (1, '天机'), (3, '太阳'), (4, '武曲'), (5, '天同'), (8, '廉贞')]
# 天府星系（顺）：天府、太阴、贪狼、巨门、天相、天梁、七杀、（空三）、破军。
TIANFU_GROUP = [(0, '天府'), (1, '太阴'), (2, '贪狼'), (3, '巨门'),
                (4, '天相'), (5, '天梁'), (6, '七杀'), (10, '破军')]

PALACE_NAMES = ['命宫', '兄弟', '夫妻', '子女', '财帛', '疾厄',
                '迁移', '奴仆', '官禄', '田宅', '福德', '父母']

# 命主（按命宫地支）与身主（按年支）。
LIFE_MASTER = ['贪狼', '巨门', '禄存', '文曲', '廉贞', '武曲',
               '破军', '武曲', '廉贞', '文曲', '禄存', '巨门']
BODY_MASTER = ['火星', '天相', '天梁', '天同', '文昌', '天机',
               '火星', '天相', '天梁', '天同', '文昌', '天机']

# 十干四化（《紫微斗数全书》）：禄、权、科、忌。
FOUR_HUAS = {
    '甲': ('廉贞', '破军', '武曲', '太阳'),
    '乙': ('天机', '天梁', '紫微', '太阴'),
    '丙': ('天同', '天机', '文昌', '廉贞'),
    '丁': ('太阴', '天同', '天机', '巨门'),
    '戊': ('贪狼', '太阴', '右弼', '天机'),
    '己': ('武曲', '贪狼', '天梁', '文曲'),
    '庚': ('太阳', '武曲', '太阴', '天同'),
    '辛': ('巨门', '太阳', '文曲', '文昌'),
    '壬': ('天梁', '紫微', '左辅', '武曲'),
    '癸': ('破军', '巨门', '太阴', '贪狼'),
}

# 禄存（按年干）：甲寅 乙卯 丙戊巳 丁己午 庚申 辛酉 壬亥 癸子 → 寅起 0 的 index。
LU_CUN = {'甲': 0, '乙': 1, '丙': 3, '丁': 5, '戊': 3, '己': 5,
          '庚': 6, '辛': 7, '壬': 11, '癸': 12 - 1 + 0}  # 癸在子 → 寅起 0 计为 10? 见下修正
# 寅=0 卯=1 辰=2 巳=3 午=4 未=5 申=6 酉=7 戌=8 亥=9 子=10 丑=11
LU_CUN = {'甲': 0, '乙': 1, '丙': 3, '丁': 4, '戊': 3, '己': 4,
          '庚': 6, '辛': 7, '壬': 9, '癸': 10}
# 天马（按年支三合）：寅午戌在申，申子辰在寅，巳酉丑在亥，亥卯未在巳。
TIAN_MA = {'寅': 6, '午': 6, '戌': 6, '申': 0, '子': 0, '辰': 0,
           '巳': 9, '酉': 9, '丑': 9, '亥': 3, '卯': 3, '未': 3}


def index_of_branch(branch_index):
    """子=0..亥=11 的支序 → 寅起 0 的宫 index。"""
    return (branch_index - 2) % 12


LIMIT_ORIGINS = {'adjacent': '邻宫', 'soul': '命宫'}
DEFAULT_LIMIT_ORIGIN = 'adjacent'


def add_limit_option(parser):
    parser.add_argument('--limit-origin', choices=LIMIT_ORIGINS, default=DEFAULT_LIMIT_ORIGIN,
                        help='大限首宫：adjacent 按卷二 L183 从父母/兄弟起（默认）；soul 从命宫起')


def build_limits(palaces, year_stem, gender, bureau, origin):
    """卷二 L12–14、183，卷三 L127。按支移动，宫名和干支始终取同一条本命记录。"""
    if origin not in LIMIT_ORIGINS:
        raise ValueError('大限起宫口径缺失或未知，请先确认邻宫起或命宫起')
    if year_stem not in tuple(STEMS) or gender not in ('male', 'female') or bureau not in range(2, 7):
        raise ValueError('大限须有有效年干、性别和五行局数')
    by_branch = {p['branch']: p for p in palaces}
    if len(palaces) != 12 or set(by_branch) != set(BRANCHES):
        raise ValueError('大限须有十二个不同地支的本命宫位')
    by_name = {p['name']: p for p in palaces}
    if set(by_name) != set(PALACE_NAMES):
        raise ValueError('大限须有十二个不同的本命宫名')
    soul = BRANCHES.index(by_name['命宫']['branch'])
    forward = (year_stem in '甲丙戊庚壬') == (gender == 'male')
    step = 1 if forward else -1
    # 卷二起于相邻宫；命宫起是另一套口径，详见《大限流年》§4.1。
    first = 1 if origin == 'adjacent' else 0
    limits = []
    for k in range(12):
        offset = step * (first + k)
        p = by_branch[BRANCHES[(soul + offset) % 12]]
        if p['name'] != PALACE_NAMES[-offset % 12] or p['ganzhi'] != p['stem'] + p['branch']:
            raise ValueError('本命宫序或干支不一致，不能排大限')
        start = bureau + 10 * k  # 起岁等于局数是实现约定，卷二 L183 未注明起岁。
        limits.append({'age': f'{start}-{start + 9}', 'palace': p['name'],
                       'branch': p['branch'], 'ganzhi': p['ganzhi']})
    return forward, limits


def checked_limits(c, palaces):
    """旧盘未标起法或保存值与本命不符时停止，避免显示时静默换法。"""
    forward, limits = build_limits(palaces, c['lunar']['year_ganzhi'][0], c['gender'],
                                   c['bureau_number'], c.get('limit_origin'))
    if c.get('limit_forward') != forward or c.get('limits') != limits:
        raise ValueError('保存的大限与本命或起宫口径不符，请核原记录')
    return forward, limits


def limit_lines(origin, limits):
    rule = ('阳男阴女从父母宫顺行，阴男阳女从兄弟宫逆行［卷二 L183］'
            if origin == 'adjacent' else '从命宫起，阳男阴女顺行，阴男阳女逆行［iztro 对照法］')
    return [f'大限起宫：{LIMIT_ORIGINS[origin]}',
            f'规则：{rule}；每限十年［卷三 L127］；起岁=五行局数是实现约定，底本未核。',
            *(f"第{i}限 {r['age']} 虚岁｜{r['palace']} {r['ganzhi']}" for i, r in enumerate(limits, 1))]


def chart(solar_date, hhmm, gender, *, limit_origin=DEFAULT_LIMIT_ORIGIN):
    Solar = _load_lunar_python()
    y, m, d = [int(x) for x in solar_date.split('-')]
    hh, mm = [int(x) for x in hhmm.split(':')]
    hour_index = ((hh + 1) // 2) % 12  # 23:00-00:59 子时；1-2 丑；… 21-22 亥
    solar = Solar.fromYmdHms(y, m, d, hh, mm, 0)
    lunar = solar.getLunar()
    month = lunar.getMonth()
    day = lunar.getDay()
    lyear = lunar.getYear()
    ystem = STEMS.index(lunar.getYearGan())
    ybranch = BRANCHES.index(lunar.getYearZhi())
    leap = month < 0
    month = abs(month)

    soul_br, body_br = soul_body_branch(month, hour_index)
    s_stem = palace_stem(soul_br, ystem)
    class_name, bureau = five_elements_class(s_stem, soul_br)
    zi = ziwei_index(day, bureau)
    tf = tianfu_index(zi)

    # 起寅起 0 的 12 宫位里安主星
    stars_at = {i: [] for i in range(12)}
    for off, name in ZIWEI_GROUP:
        stars_at[(zi - off) % 12].append(name)
    for off, name in TIANFU_GROUP:
        stars_at[(tf + off) % 12].append(name)
    # 禄存 / 擎羊（禄前）/ 陀罗（禄后）/ 天马
    lu = LU_CUN[lunar.getYearGan()]
    stars_at[lu].append('禄存')
    stars_at[(lu + 1) % 12].append('擎羊')
    stars_at[(lu - 1) % 12].append('陀罗')
    stars_at[TIAN_MA[lunar.getYearZhi()]].append('天马')

    hua = FOUR_HUAS[lunar.getYearGan()]
    hua_map = {hua[0]: '禄', hua[1]: '权', hua[2]: '科', hua[3]: '忌'}

    soul_idx = index_of_branch(soul_br)
    body_idx = index_of_branch(body_br)
    palaces = []
    for k in range(12):
        idx = (soul_idx - k) % 12  # 命宫起，逆布兄弟→父母
        br = (idx + 2) % 12
        st = palace_stem(br, ystem)
        star_list = []
        for nm in stars_at[idx]:
            tag = hua_map.get(nm)
            star_list.append(nm + ('[%s]' % tag if tag else ''))
        palaces.append({
            'name': PALACE_NAMES[k],
            'branch': BRANCHES[br],
            'stem': STEMS[st],
            'ganzhi': STEMS[st] + BRANCHES[br],
            'stars': star_list,
            'is_soul': idx == soul_idx,
            'is_body': idx == body_idx,
        })

    forward, limits = build_limits(palaces, STEMS[ystem], gender, bureau, limit_origin)

    return {
        'solar': solar_date, 'time': hhmm, 'gender': gender,
        'lunar': {'year': lyear, 'month': month, 'day': day, 'leap': leap,
                  'year_ganzhi': lunar.getYearGan() + lunar.getYearZhi(),
                  'hour_branch': BRANCHES[(hour_index * 1) % 12]},
        'hour_index': hour_index,
        'soul_branch': BRANCHES[soul_br],
        'body_branch': BRANCHES[body_br],
        'soul_ganzhi': STEMS[s_stem] + BRANCHES[soul_br],
        'bureau': class_name, 'bureau_number': bureau,
        'ziwei_branch': BRANCHES[(zi + 2) % 12],
        'tianfu_branch': BRANCHES[(tf + 2) % 12],
        'life_master': LIFE_MASTER[soul_br],
        'body_master': BODY_MASTER[ybranch],
        'four_hua': {'%s化%s' % (nm, tag): nm for nm, tag in zip(hua, '禄权科忌')},
        'palaces': palaces,
        'limits': limits,
        'limit_origin': limit_origin,
        'limit_forward': forward,
        'notes': ['亮度/庙旺未实现', '大限只给宫位与虚岁起止',
                  '起岁=五行局数是实现约定，底本未核',
                  '左辅右弼文昌文曲天魁天钺火铃空劫未实现',
                  '晚子时(23:00-23:59)按当日算，换日口径未做'],
    }


def render(c):
    out = []
    out.append('公历 %s %s %s｜农历 %d-%d-%d%s｜%s' % (
        c['solar'], c['time'], '男' if c['gender'] == 'male' else '女',
        c['lunar']['year'], c['lunar']['month'], c['lunar']['day'],
        '（闰）' if c['lunar']['leap'] else '', c['lunar']['year_ganzhi']))
    out.append('命宫 %s｜身宫 %s｜%s｜命主 %s｜身主 %s' % (
        c['soul_ganzhi'], c['body_branch'], c['bureau'], c['life_master'], c['body_master']))
    out.append('紫微在 %s｜天府在 %s' % (c['ziwei_branch'], c['tianfu_branch']))
    out.append('生年四化：' + ' '.join('%s化%s' % (v, k[-1]) for k, v in c['four_hua'].items()))
    for p in c['palaces']:
        mark = '【命】' if p['is_soul'] else ('【身】' if p['is_body'] else '')
        out.append('%s %s %s %s %s' % (p['name'], p['ganzhi'], mark,
                                       '/'.join(p['stars']) if p['stars'] else '—', ''))
    forward, limits = checked_limits(c, c['palaces'])
    out.append('大限（%s）：' % ('顺行' if forward else '逆行'))
    out.extend(limit_lines(c['limit_origin'], limits))
    return '\n'.join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--date', default='1995-11-15')
    ap.add_argument('--time', default='00:30')
    ap.add_argument('--gender', default='male', choices=['male', 'female'])
    ap.add_argument('--json', action='store_true')
    add_limit_option(ap)
    a = ap.parse_args()
    c = chart(a.date, a.time, a.gender, limit_origin=a.limit_origin)
    if a.json:
        print(json.dumps(c, ensure_ascii=False, indent=1))
    else:
        print(render(c))
    return 0


if __name__ == '__main__':
    sys.exit(main())
