#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""deep_astro.py —— 在 astro_own.chart() 之上补：落宫、主要相位、托勒密式得势/失势。

底本：Ptolemy《Tetrabiblos》Ashmand 英译（Proclus 转述本），
corpus/tetrabiblos-70850-0.txt（10019 行）；下文 L#### 均指该文件行号。
用法：python deep_astro.py --date 1990-01-01 --time 12:00 --tz 8 --lon 116.40 --lat 39.90
"""
import argparse
import importlib.util
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
_ASTRO = os.environ.get('ASTRO_OWN_PATH') or next(
    (c for c in [os.path.join(_HERE, 'astro_own.py'),
                 os.path.join(_HERE, '..', '..', '..', '..', '..', '.botharness', 'divination-astro-own', 'work', 'astro_own.py')]
     if os.path.isfile(c)), os.path.join(_HERE, 'astro_own.py'))
_spec = importlib.util.spec_from_file_location('astro_own', _ASTRO)
astro_own = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(astro_own)

ZZ = astro_own.ZZ
ELEM = {0: '火', 4: '火', 8: '火', 1: '土', 5: '土', 9: '土',
        2: '风', 6: '风', 10: '风', 3: '水', 7: '水', 11: '水'}
# 庙（家）：星系归属见 L2412-2464
DOM = {'太阳': [4], '月亮': [3], '水星': [2, 5], '金星': [1, 6],
       '火星': [0, 7], '木星': [8, 11], '土星': [9, 10]}
# 擢升：L2555-2601（落为对宫）
EXALT = {'太阳': 0, '月亮': 1, '土星': 6, '木星': 3, '火星': 9, '金星': 11, '水星': 5}
# 宗派：L1712-1737（土星昼、火星夜，L1725-1736）
SECT_DAY = {'太阳', '木星', '土星'}
SECT_NIGHT = {'月亮', '金星', '火星'}
# 三重宫主：L2481-2538（火 L2493-2497；土 L2507-2509；风 L2519-2523；水 L2530-2534）
TRIP = {'火': ('太阳', '木星'), '土': ('金星', '月亮'),
        '风': ('土星', '水星'), '水': ('金星', '月亮')}
# 行星性质：L1597-1676（太阳热、月湿、土寒、木温、火干、金润；吉凶 L1655-1672）
NATURE = {'太阳': '热而适度干', '月亮': '湿', '水星': '随所合之星而变',
          '金星': '温润', '火星': '干', '木星': '温润', '土星': '寒'}
PTOLEMY7 = set(NATURE)
ASPECT_TEXT = {
    '合': ('两星同处一带，力量合并；托勒密在论配置章注明「合」不在星座配置之列（L2259-2267），'
          '其效在论「应用/分离」处说明（L2945-2956）', 'L2940-2956'),
    '冲': ('直径相对，托勒密归为不和谐配置，因两星座性质相反（L2272-2274）', 'L2228-2230, L2272-2274'),
    '刑': ('四分相距，同归不和谐配置（L2272-2274）', 'L2233-2234, L2272-2274'),
    '拱': ('三分相距，同属一类星座，归为和谐配置（L2269-2272）', 'L2230-2232, L2269-2274'),
    '六合': ('六分相距，归为和谐配置（L2269-2272）', 'L2234-2236, L2269-2274'),
}
# 托勒密七曜之外：只给相位，不给古典尊贵
OUTER_NOTE = '（天王/海王/冥王不在托勒密七曜之内，只作现代相位参考，不给古典得势判断）'


def _sign(lon):
    z = int(lon // 30) % 12
    return z, ZZ[z], astro_own.fmt_deg(lon)


def _dignities(name, sign_idx, day):
    """返回 (得势列表, 失势列表)。"""
    good, bad = [], []
    if sign_idx in DOM.get(name, []):
        good.append('庙（本宫）［L2412-2464］')
    elif name in PTOLEMY7 and sign_idx in [DOM[o][0] for o in DOM if name in DOM[o]]:
        pass
    # 失势（落对面庙）
    if name in DOM and any((d + 6) % 12 == sign_idx for d in DOM[name]):
        bad.append('失势（对宫）［L2412-2464］')
    if name in EXALT:
        if sign_idx == EXALT[name]:
            good.append('擢升［L2555-2601］')
        if sign_idx == (EXALT[name] + 6) % 12:
            bad.append('落（擢升对宫）［L2555-2601］')
    if name in PTOLEMY7:
        elem = ELEM[sign_idx]
        d_lord, n_lord = TRIP[elem]
        if day and name == d_lord:
            good.append('%s象三重宫昼主［L2481-2538］' % elem)
        if (not day) and name == n_lord:
            good.append('%s象三重宫夜主［L2481-2538］' % elem)
        if name == '水星':
            good.append('宗派随晨昏（共）［L1721-1723］')
        elif (day and name in SECT_DAY) or ((not day) and name in SECT_NIGHT):
            good.append('同宗派（%s盘）［L1721-1736］' % ('昼' if day else '夜'))
        else:
            bad.append('异宗派（%s盘）［L1721-1736］' % ('昼' if day else '夜'))
    return good, bad


def _verdict(good, bad):
    if good and not bad:
        return '得势'
    if bad and not good:
        return '失势'
    if good and bad:
        return '有得有失'
    return '中性（无古典尊贵可取）'


def _plain(name, sign_name, house, good, bad, retro, day):
    v = _verdict(good, bad)
    bits = []
    bits.append('%s落「%s」，在%s宫，%s。' % (name, sign_name, house, '逆行' if retro else '顺行'))
    if good:
        bits.append('它在这里有抬举：' + '、'.join(g.split('［')[0] for g in good) + '。')
    if bad:
        bits.append('同时被削弱：' + '、'.join(b.split('［')[0] for b in bad) + '。')
    if not good and not bad:
        bits.append('既不在本宫、擢升，也未落入对面，宗派与三重宫也不归它，所以按托勒密这套表只能算中性。')
    bits.append('这盘按「%s盘」算，同一颗星位置不同力量就不同；托勒密只用庙、擢升、落、三重宫、宗派这几张表判断它受不受抬举。' % ('昼' if day else '夜'))
    if name in NATURE:
        bits.append('它的本性是「%s」［L1597-1654］。' % NATURE[name])
    return v, ''.join(bits)


def render_deep(c, day, sign, house_note):
    out = []
    out.append('== 星盘深度解读（astro_own + 托勒密四书） ==')
    out.append('JD_UT %.5f｜%s｜ASC %s｜MC %s｜宫制 %s｜%s盘' % (
        c['jd_ut'], house_note, astro_own.fmt_deg(c['asc']), astro_own.fmt_deg(c['mc']),
        'Placidus' if c['house_system'].upper() == 'P' else '整宫', '昼' if day else '夜'))
    out.append('[昼夜判据] 太阳在第 %d 宫，%s地平线 → 按托勒密 L1712-1737 取%s盘' % (
        c['houses']['太阳'], '上' if 7 <= c['houses']['太阳'] <= 12 else '下', '昼' if day else '夜'))
    out.append('')
    out.append('-- 一、行星落宫 --')
    for nm, lo in c['lons'].items():
        z, sn, txt = _sign(lo)
        out.append('%-2s %8.2f %s → 第%d宫 %s' % (nm, lo, txt, c['houses'][nm], 'R' if c['retro'].get(nm) else ''))
    out.append('')
    out.append('-- 二、主要相位（合/冲/刑/拱/六合） --')
    for a, nm, b, orb in c['aspects']:
        out.append('%s %s %s｜orb %+.2f°｜%s［%s］' % (a, nm, b, orb, ASPECT_TEXT[nm][0], ASPECT_TEXT[nm][1]))
    out.append('')
    out.append('-- 三、逐星得势/失势（托勒密七曜＋外行星说明） --')
    for nm, lo in c['lons'].items():
        z, sn, _ = _sign(lo)
        if nm not in PTOLEMY7:
            out.append('%s｜%s｜第%d宫｜现代外行星%s' % (nm, sn, c['houses'][nm], OUTER_NOTE))
            continue
        good, bad = _dignities(nm, z, day)
        v, plain = _plain(nm, sn, c['houses'][nm], good, bad, c['retro'].get(nm, False), day)
        out.append('%s｜%s｜第%d宫｜结论：%s' % (nm, sn, c['houses'][nm], v))
        out.append('  依据：%s' % ('；'.join(good + bad) if (good or bad) else '无'))
        out.append('  白话：' + plain)
    out.append('')
    out.append('-- 四、口径与边界 --')
    out.append('得势/失势只用托勒密第一册的庙、擢升/落、宗派、三重宫四张表；界（terms）与面（faces）本脚本未并入。')
    out.append('吉凶（吉星木金月、凶星土火、日月水共）［L1655-1672］只作性质说明，不单独出「好/坏」断语。')
    out.append('宫位吉凶、具体事件本脚本不给：底本第一册自陈「no positive or infallible rules」，卷三主题章须另核行号。')
    return '\n'.join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--date', default='1990-01-01')
    ap.add_argument('--time', default='')
    ap.add_argument('--tz', type=float, default=8.0)
    ap.add_argument('--lon', type=float, default=116.40)
    ap.add_argument('--lat', type=float, default=39.90)
    ap.add_argument('--house', default='P', choices=['P', 'W'])
    a = ap.parse_args()
    if not a.time or not a.time.strip():
        print('错误：缺出生时间（--time 为空）。ASC/MC 与十二宫都从出生时刻起算，缺时间不能出盘。', file=sys.stderr)
        return 2
    try:
        c = astro_own.chart(a.date, a.time, a.tz, a.lon, a.lat, a.house)
    except Exception as e:
        print('错误：输入不合法（%s）：%s' % (a.date + ' ' + a.time, e), file=sys.stderr)
        return 2
    day = 7 <= c['houses']['太阳'] <= 12
    print(render_deep(c, day, None, '宫头与落宫沿用 astro_own；宫制未定属于本仓口径卡边界，这里按所选宫制出数'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
