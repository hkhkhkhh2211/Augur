#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""deep_ziwei.py —— 在 ziwei_own.chart() 之上补：辅星（左辅右弼文昌文曲天魁天钺）、生年四化落宫、大限、宫位→人事白话。

底本：《紫微斗数全书》卷1/卷2（corpus/紫微斗数全书-卷1.txt、卷2.txt）；L#### 为卷2行号，卷1另标。
用法：python deep_ziwei.py --date 1995-11-15 --time 17:30 --gender male
"""
import argparse
import importlib.util
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
_ZIWEI = os.environ.get('ZIWEI_OWN_PATH') or next(
    (c for c in [os.path.join(_HERE, 'ziwei_own.py'),
                 os.path.join(_HERE, '..', '..', '..', '..', '..', '.botharness', 'divination-ziwei-own', 'work', 'ziwei_own.py')]
     if os.path.isfile(c)), os.path.join(_HERE, 'ziwei_own.py'))
_spec = importlib.util.spec_from_file_location('ziwei_own', _ZIWEI)
ziwei_own = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ziwei_own)

STEMS = ziwei_own.STEMS
BRANCHES = ziwei_own.BRANCHES
# 生年四化（禄权科忌）：《紫微斗数全书》卷二 L80-88（甲廉破武阳…癸破巨阴贪）
FOUR = ziwei_own.FOUR_HUAS
# 天魁天钺（论生年干）：卷二 L54-58「甲戊庚牛羊，乙己鼠猴乡，六辛逢虎马，壬癸免蛇藏，丙丁猪狗位」
KUIYUE = {'甲': (1, 7), '戊': (1, 7), '庚': (1, 7), '乙': (0, 8), '己': (0, 8),
          '丙': (11, 9), '丁': (11, 9), '辛': (2, 6), '壬': (3, 5), '癸': (3, 5)}
# 十二宫→人事白话与出处（卷二各宫章行号）
PALACE_DESC = {
    '命宫': ('命宫看一个人的性情与一生底色［卷二 L368］', 'L368'),
    '兄弟': ('兄弟宫看手足与同辈往来［卷二 L1290］', 'L1290'),
    '夫妻': ('夫妻宫看配偶与婚恋相处［卷二 L1336］', 'L1336'),
    '子女': ('子女宫看子嗣与晚辈［卷二 L1384］', 'L1384'),
    '财帛': ('财帛宫看赚钱与用钱的方式［卷二 L1450］', 'L1450'),
    '疾厄': ('疾厄宫看身体薄弱处与病痛倾向［卷二 L1510］', 'L1510'),
    '迁移': ('迁移宫看出外、搬迁与在外境遇［卷二 L1558］', 'L1558'),
    '奴仆': ('仆役宫看朋友、下属与人际助力［卷二 L1608］', 'L1608'),
    '官禄': ('官禄宫看事业与职分［卷二 L1658］', 'L1658'),
    '田宅': ('田宅宫看家宅、不动产与家庭根基［卷二 L1734］', 'L1734'),
    '福德': ('福德宫看心境、享受与精神生活［卷二 L1782］', 'L1782'),
    '父母': ('父母宫看双亲、长辈与文书之事［卷二 L1838］', 'L1838'),
}
# 主星/辅星本性（卷一各星问答行号；卷2 L268-288 为星性总表）
STAR_DESC = {
    '紫微': ('帝座之星，主掌枢机', '卷1 L371'), '天机': ('善星，主谋略与变动', '卷1 L407'),
    '太阳': ('日之精，主贵气与官禄', '卷1 L424'), '武曲': ('属金司财，主刚果', '卷1 L440'),
    '天同': ('福星，主温和与福气', '卷1 L442'), '廉贞': ('属火司权令，主品秩', '卷1 L445'),
    '天府': ('财帛之主，主福权', '卷1 L451'), '太阴': ('水之精，主田宅与富', '卷1 L458'),
    '贪狼': ('解厄之神，化气为桃花', '卷1 L462'), '巨门': ('阴精之星，化气为暗，主口舌', '卷1 L464'),
    '天相': ('司爵之宿，化气曰印', '卷1 L467'), '天梁': ('司寿化荫，为福寿之星', '卷1 L476'),
    '七杀': ('斗中上将，主威权与成败', '卷1 L487'), '破军': ('化气曰耗，主变动与耗损', '卷1 L496'),
    '文昌': ('属金司科甲，文魁之首', '卷2 L268'), '文曲': ('属水主科甲', '卷2 L270'),
    '左辅': ('北斗善星，主辅佐', '卷2 L272'), '右弼': ('北斗善星，主辅佐', '卷2 L272'),
    '禄存': ('北斗第三星，主贵爵寿基', '卷1 L542'), '擎羊': ('属金北斗浮星化刑', '卷2 L280'),
    '陀罗': ('属金北斗助星化忌', '卷2 L282'), '天马': ('属火主驿马', '卷2 L278'),
    '天魁': ('属火贵人星，主科甲', '卷2 L54-58, L276'), '天钺': ('属火贵人星，主科甲', '卷2 L54-58, L276'),
}
HUA_DESC = {'禄': '化禄主财禄顺遂（卷二 L292，原注「化禄属土喜见禄存」）',
            '权': '化权主权柄与担当（卷二 L294「化权属木喜会巨门武曲」）',
            '科': '化科主名声与文书（卷二 L296「化科属水喜会魁钺」）',
            '忌': '化忌主阻滞与操烦（卷二 L298「化忌属水即计都星」）'}


def _branch_index(ch):
    return BRANCHES.index(ch)


def _palace_of_branch(palaces, br):
    for p in palaces:
        if p['branch'] == BRANCHES[br]:
            return p
    return None


def fuxing(year_gan, year_zhi, month, hour_index):
    """左辅右弼（卷二 L48-52）+ 文昌文曲（L40-46）+ 天魁天钺（L54-58）。返回 {星: 支index}。"""
    out = {
        '左辅': (4 + (month - 1)) % 12,        # 辰上起正月，顺行
        '右弼': (10 - (month - 1)) % 12,       # 戌上起正月，逆行
        '文昌': (10 - hour_index) % 12,        # 戌上起子时，逆至生时
        '文曲': (4 + hour_index) % 12,         # 辰上起子时，顺至生时
    }
    kq = KUIYUE.get(year_gan)
    if kq:
        out['天魁'], out['天钺'] = kq[0], kq[1]
    return out


def daxian(c, palaces, hour_index):
    """保留旧调用签名；时支已用于安命宫，此处只核原盘所选的大限口径。"""
    return ziwei_own.checked_limits(c, palaces)


def _stars_plain(stars):
    bits = []
    for s in stars:
        nm = s.split('[')[0]
        d = STAR_DESC.get(nm)
        if d:
            bits.append('%s（%s，%s）' % (nm, d[0], d[1]))
    return '；'.join(bits) if bits else '无主星，借对宫与三方看'


AUTO_COMBINATIONS = (
    {
        'id': 'Z03', 'palace': '夫妻', 'required': ('武曲',),
        'support_names': (), 'support_tags': ('禄', '权', '科'),
        'source': '卷二 L1346',
        'boundary': '只提示婚恋与资源、执行有关；不改写成对方一定带钱。',
    },
    {
        'id': 'Z05', 'palace': '财帛', 'required': ('天机', '巨门'),
        'support_names': (), 'support_tags': (),
        'source': '卷二 L1456',
        'boundary': '只提示脑力、信息流和沟通成本；需现实核客户来源、交付和回款。',
    },
    {
        'id': 'Z07', 'palace': '财帛', 'required': ('武曲', '天相'),
        'support_names': ('天魁', '天钺'), 'support_tags': ('禄', '权'),
        'source': '卷二 L1460',
        'boundary': '只提示制度、管理或协作资源；不把“遇贵”当成现实人物已经出现。',
    },
    {
        'id': 'Z08', 'palace': '迁移', 'required': ('紫微',),
        'support_names': ('左辅', '右弼'), 'support_tags': (),
        'source': '卷二 L1560',
        'boundary': '当前只核同宫辅星；会照仍待三方四正模块，现实需核引荐或资源支持。',
    },
)

UNVERIFIED_COMBINATIONS = (
    ('Z01', '缺庙旺亮度，不能核太阳是否达到条件'),
    ('Z02', '缺庙旺亮度，且会照关系未接入'),
    ('Z04', '缺完整四杀清单，不能证明“没有四杀”'),
    ('Z06', '左右与昌曲的会照关系未接入'),
    ('Z09', '火铃空劫尚未排入当前引擎'),
    ('Z10', '缺庙旺亮度与三方四正会照'),
    ('Z11', '缺庙旺亮度、完整煞曜和限年四化'),
    ('Z12', '火铃空劫尚未排入当前引擎'),
)


def _star_names(stars):
    return {s.split('[', 1)[0] for s in stars}


def combination_lines(palaces, fx_place=None):
    """返回可由当前盘面直接核对的组合事实；不输出未满足的传统吉凶。"""
    by_name = {p['name']: p for p in palaces}
    auxiliary = {name: set() for name in by_name}
    if fx_place:
        for star, (palace, _ganzhi, _branch) in fx_place.items():
            auxiliary.setdefault(palace, set()).add(star)

    out = []
    matched = set()
    for rule in AUTO_COMBINATIONS:
        p = by_name.get(rule['palace'])
        if not p:
            continue
        stars = _star_names(p.get('stars', []))
        available = stars | auxiliary.get(rule['palace'], set())
        missing = [nm for nm in rule['required'] if nm not in stars]
        support = sorted((available & set(rule['support_names'])) | {
            tag for s in p.get('stars', []) if '[' in s
            for tag in rule['support_tags'] if '[%s]' % tag in s
        })
        if not missing and (rule['support_names'] or rule['support_tags']) and not support:
            missing.append('同宫支持星或禄权科标记')
        if missing:
            out.append('%s｜%s｜未满足直接核对条件：缺%s。' % (
                rule['id'], rule['palace'], '、'.join(missing)))
            continue
        matched.add(rule['id'])
        facts = '、'.join(rule['required'])
        if support:
            facts += '；支持：' + '、'.join(support)
        out.append('%s｜%s｜盘面满足：%s。%s［%s］' % (
            rule['id'], rule['palace'], facts, rule['boundary'], rule['source']))

    for ident, reason in UNVERIFIED_COMBINATIONS:
        out.append('%s｜待核｜%s。' % (ident, reason))
    if not out:
        out.append('当前盘面没有可直接核对的组合；庙旺、煞曜和会照仍未自动判断。')
    return out


def render(c, solar, hhmm, gender):
    if (solar, hhmm, gender) != (c['solar'], c['time'], c['gender']):
        raise ValueError('稿头日期、时间或性别与起盘输入不一致，不能套用这张大限表')
    palaces = c['palaces']
    forward, limits = daxian(c, palaces, c['hour_index'])
    year_gan = c['lunar']['year_ganzhi'][0]
    year_zhi = c['lunar']['year_ganzhi'][1]
    hour_index = c['hour_index']
    month = abs(c['lunar']['month'])
    fx = fuxing(year_gan, year_zhi, month, hour_index)
    hua = FOUR[year_gan]
    hua_map = {nm: tag for nm, tag in zip(hua, '禄权科忌')}
    # 辅星落宫
    fx_place = {}
    for nm, br in fx.items():
        p = _palace_of_branch(palaces, br)
        fx_place[nm] = (p['name'], p['ganzhi'], BRANCHES[br])
    # 四化落宫（含辅星）
    hua_place = {}
    for nm in hua:
        tag = hua_map[nm]
        found = None
        for p in palaces:
            for s in p['stars']:
                if s.split('[')[0] == nm:
                    found = ('主星', p['name'], p['ganzhi'])
        if found is None and nm in fx:
            found = ('辅星', fx_place[nm][0], fx_place[nm][1])
        hua_place[nm] = (tag, found)

    out = []
    out.append('== 紫微斗数深度解读（ziwei_own + 紫微斗数全书） ==')
    out.append('公历 %s %s %s｜农历 %d年%d月%d日%s｜年干支 %s｜时支 %s（时index %d）' % (
        solar, hhmm, '男' if gender == 'male' else '女', c['lunar']['year'], c['lunar']['month'],
        c['lunar']['day'], '（闰）' if c['lunar']['leap'] else '', c['lunar']['year_ganzhi'],
        c['lunar']['hour_branch'], hour_index))
    out.append('命宫 %s｜身宫 %s｜%s（局数 %d）｜命主 %s｜身主 %s｜紫微在 %s｜天府在 %s' % (
        c['soul_ganzhi'], c['body_branch'], c['bureau'], c['bureau_number'],
        c['life_master'], c['body_master'], c['ziwei_branch'], c['tianfu_branch']))
    out.append('安命身：寅起正月顺数至生月，再自生月宫起子时逆数至生时安命、顺数安身［卷二 L5-8］')
    out.append('五行局：命宫干支纳音定局［卷二 L18-32］；命宫 %s → %s' % (c['soul_ganzhi'], c['bureau']))
    out.append('')
    out.append('-- 一、十二宫干支与主星 --')
    for p in palaces:
        mark = '【命】' if p['is_soul'] else ('【身】' if p['is_body'] else '')
        out.append('%s %s %s %s' % (p['name'], p['ganzhi'], mark, '/'.join(p['stars']) if p['stars'] else '—'))
    out.append('')
    out.append('-- 二、生年四化（%s年，卷二 L80-88 表） --' % year_gan)
    out.append('表：%s' % '、'.join('%s化%s' % (nm, hua_map[nm]) for nm in hua) + '［卷二 L82-88］')
    for nm in hua:
        tag, f = hua_place[nm]
        loc = ('%s %s' % (f[1], f[2]) + ('（%s）' % f[0] if f else '')) if f else '未找到落宫'
        out.append('%s化%s → %s｜%s' % (nm, tag, loc, HUA_DESC[tag]))
    out.append('')
    out.append('-- 三、辅星（左辅右弼文昌文曲天魁天钺） --')
    src = {'左辅': '卷二 L48-52', '右弼': '卷二 L48-52', '文昌': '卷二 L40-46',
           '文曲': '卷二 L40-46', '天魁': '卷二 L54-58', '天钺': '卷二 L54-58'}
    for nm in ['左辅', '右弼', '文昌', '文曲', '天魁', '天钺']:
        if nm in fx_place:
            pn, gz, br = fx_place[nm]
            out.append('%s → %s %s｜（%s）［%s］' % (nm, pn, gz, STAR_DESC[nm][0], src[nm]))
        else:
            out.append('%s → 未做（缺年干/月/时输入）' % nm)
    out.append('未做：火星铃星、地空地劫、三台八座、红鸾天喜等小星；庙旺亮度。')
    out.append('')
    out.append('-- 四、大限（%s） --' % ('顺行' if forward else '逆行'))
    out.append('年干 %s → %s；%s → %s' % (year_gan, '阳' if year_gan in '甲丙戊庚壬' else '阴',
                                       '男' if gender == 'male' else '女', '顺行' if forward else '逆行'))
    out.extend(ziwei_own.limit_lines(c['limit_origin'], limits))
    out.append('说明：大限只给宫位与当前实现采用的虚岁起止；起岁=局数未由底本独立核验，未算大限干四化与流年小限。')
    out.append('')
    out.append('-- 五、宫位→人事（白话 + 出处） --')
    for p in palaces:
        head, src_line = PALACE_DESC[p['name']]
        hua_tags = [s for s in p['stars'] if '[' in s]
        out.append('%s（%s）：%s。宫里星曜：%s。%s%s［%s］' % (
            p['name'], p['ganzhi'], head, '、'.join(p['stars']) if p['stars'] else '无主星',
            _stars_plain(p['stars']),
            ('；四化：' + '、'.join(hua_tags) + '（卷二 L80-88）') if hua_tags else '',
            src_line))
    out.append('')
    out.append('-- 六、组合核对（只核盘面事实） --')
    out.extend(combination_lines(palaces, fx_place))
    out.append('组合编号对应《紫微断法层-组合表》；“盘面满足”只表示条件已在当前输出中找到，不代表传统事象必然发生。')
    out.append('')
    out.append('-- 七、口径与边界 --')
    out.append('底色本：紫微斗数全书·卷1/卷2（中州派王亭之为主取法，见口径卡）；行号以本机 corpus/紫微斗数全书-卷1.txt、卷2.txt 为准。')
    out.append('口径卡边界：四化体系须与第二实现对齐后才出四化断语；本脚本只报生年四化落宫与表，不出「化禄=发财」这类断语。')
    out.append('宫位→人事给定位句、主星星性和可复算组合事实；组合事象仍需按适用条件、反例和现实信号人工复核。')
    out.append('未做：庙旺亮度、起限年龄的底本核对、流年小限、大限干四化、火铃空劫等小星、晚子时换日、四化与第二实现对齐。')
    return '\n'.join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--date', default='1995-11-15')
    ap.add_argument('--time', default='')
    ap.add_argument('--gender', default='male', choices=['male', 'female'])
    ziwei_own.add_limit_option(ap)
    a = ap.parse_args()
    if not a.time or not a.time.strip():
        print('错误：缺出生时间（--time 为空）。时辰定命宫身宫与大限顺逆，缺时间不能排盘。', file=sys.stderr)
        return 2
    try:
        c = ziwei_own.chart(a.date, a.time, a.gender, limit_origin=a.limit_origin)
    except Exception as e:
        print('错误：输入不合法（%s %s）：%s' % (a.date, a.time, e), file=sys.stderr)
        return 2
    print(render(c, a.date, a.time, a.gender))
    return 0


if __name__ == '__main__':
    sys.exit(main())
