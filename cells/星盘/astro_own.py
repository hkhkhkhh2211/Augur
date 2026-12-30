#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""astro_own.py —— 自写占星排盘（纯标准库，不 import libephemeris / pyswisseph）。

算法与来源：
- 儒略日：公历→JD（Meeus《Astronomical Algorithms》Ch.7）。
- 太阳视黄经：Meeus Ch.25 低精度公式（精度约 0.01°）。
- 月亮黄经：Meeus Ch.47 主项级数截断（约 20 项，精度约 0.1–0.3°）。
- 行星（水金火木土天王海王冥王）：JPL「Keplerian Elements for Approximate Positions of the
  Major Planets」J2000 根数 + 每世纪线性变化率，日心黄道 → 地心黄经（1800–2050 约数角分–几度）。
- 宫位：Placidus（迭代半弧法）+ 整宫；ASC/MC 由恒星时与黄赤交角算。
- 相位：合/冲/刑/拱/六合 + 容许度；逆行由隔日黄经差判符号。

用法：python astro_own.py --date 1990-01-01 --time 12:00 --tz 8 --lon 116.40 --lat 39.90
"""
import argparse
import math
import sys

D = math.radians
R = math.degrees
ZZ = ['白羊', '金牛', '双子', '巨蟹', '狮子', '处女', '天秤', '天蝎', '人马', '摩羯', '宝瓶', '双鱼']


def norm360(x):
    return x % 360.0


def jd_from_utc(y, mo, d, h, mi=0, s=0):
    """Meeus Ch.7；返回 UT 儒略日。"""
    if mo <= 2:
        y -= 1
        mo += 12
    A = y // 100
    B = 2 - A + A // 4
    jd = int(365.25 * (y + 4716)) + int(30.6001 * (mo + 1)) + d + B - 1524.5
    jd += (h + mi / 60.0 + s / 3600.0) / 24.0
    return jd


def T_of(jd):
    return (jd - 2451545.0) / 36525.0


def eps_of(jd):
    """黄赤交角（度）。"""
    T = T_of(jd)
    return 23.439291 - 0.0130042 * T - 1.64e-7 * T ** 2 + 5.04e-7 * T ** 3


def nutation_obliquity(jd):
    """平黄赤交角。"""
    return eps_of(jd)


# ---------------- 太阳（Meeus Ch.25） ----------------
def sun_lon(jd):
    T = T_of(jd)
    L0 = 280.46646 + 36000.76983 * T + 0.0003032 * T * T
    M = 357.52911 + 35999.05029 * T - 0.0001537 * T * T
    e = 0.016708634 - 0.000042037 * T - 0.0000001267 * T * T
    Mr = D(M)
    C = ((1.914602 - 0.004817 * T - 0.000014 * T * T) * math.sin(Mr)
         + (0.019993 - 0.000101 * T) * math.sin(2 * Mr)
         + 0.000289 * math.sin(3 * Mr))
    true_lon = L0 + C
    omega = 125.04 - 1934.136 * T
    app = true_lon - 0.00569 - 0.00478 * math.sin(D(omega))
    return norm360(app)


# ---------------- 月亮（Meeus Ch.47 主项） ----------------
_MOON_TERMS = [
    (0, 0, 1, 0, 6288774), (2, 0, -1, 0, 1274027), (2, 0, 0, 0, 658314),
    (0, 0, 2, 0, 213618), (0, 1, 0, 0, -185116), (0, 0, 0, 2, -114332),
    (2, 0, -2, 0, 58793), (2, -1, -1, 0, 57066), (2, 0, 1, 0, 53322),
    (2, -1, 0, 0, 45758), (0, 1, -1, 0, -40923), (1, 0, 0, 0, -34720),
    (0, 1, 1, 0, -30383), (2, 0, 0, -2, 15327), (0, 0, 1, 2, -12528),
    (0, 0, 1, -2, 10980), (4, 0, -1, 0, 10675), (0, 0, 3, 0, 10034),
    (4, 0, -2, 0, 8548), (2, 1, -1, 0, -7888), (2, 1, 0, 0, -6766),
    (1, 0, -1, 0, -5163), (1, 1, 0, 0, 4987), (2, -1, 1, 0, 4036),
]


def moon_lon(jd):
    T = T_of(jd)
    Lp = 218.3164477 + 481267.88123421 * T - 0.0015786 * T * T
    Dm = 297.8501921 + 445267.1114034 * T - 0.0018819 * T * T
    M = 357.5291092 + 35999.0502909 * T - 0.0001536 * T * T
    Mp = 134.9633964 + 477198.8675055 * T + 0.0087414 * T * T
    F = 93.2720950 + 483202.0175233 * T - 0.0036539 * T * T
    E = 1 - 0.002516 * T - 0.0000074 * T * T
    s = 0.0
    for d, m, mp, f, coef in _MOON_TERMS:
        arg = D(d * Dm + m * M + mp * Mp + f * F)
        c = coef
        if m == 1:
            c *= E
        elif m == -1:
            c *= E
        elif abs(m) == 2:
            c *= E * E
        s += c * math.sin(arg)
    # additive terms (small)
    A1 = D(119.75 + 131.849 * T)
    A2 = D(53.09 + 479264.290 * T)
    s += 3958 * math.sin(A1) + 1962 * math.sin(D(Lp - F)) + 318 * math.sin(A2)
    return norm360(Lp + s / 1e6)


# ---------------- 行星（JPL 近似根数） ----------------
# name: (a, e, I, L, long.peri, long.node) J2000 + rates per century
_ELEMENTS = {
    '水星': ((0.38709927, 0.20563593, 7.00497902, 252.25032350, 77.45779628, 48.33076593),
           (0.00000037, 0.00001906, -0.00594749, 149472.67411175, 0.16047689, -0.12534081)),
    '金星': ((0.72333566, 0.00677672, 3.39467605, 181.97909950, 131.60246718, 76.67984255),
           (0.00000390, -0.00004107, -0.00078890, 58517.81538729, 0.00268329, -0.27769418)),
    '地球': ((1.00000261, 0.01671123, -0.00001531, 100.46457166, 102.93768193, 0.0),
           (0.00000562, -0.00004392, -0.01294668, 35999.37244981, 0.32327364, 0.0)),
    '火星': ((1.52371034, 0.09339410, 1.84969142, -4.55343205, -23.94362959, 49.55953891),
           (0.00001847, 0.00007882, -0.00813131, 19140.30268499, 0.44441088, -0.29257343)),
    '木星': ((5.20288700, 0.04838624, 1.30439695, 34.39644051, 14.72847983, 100.47390909),
           (-0.00011607, -0.00013253, -0.00183714, 3034.74612775, 0.21252668, 0.20469106)),
    '土星': ((9.53667594, 0.05386179, 2.48599187, 49.95424423, 92.59887831, 113.66242448),
           (-0.00125060, -0.00050991, 0.00193609, 1222.49362201, -0.41897216, -0.28867794)),
    '天王': ((19.18916464, 0.04725744, 0.77263783, 313.23810451, 170.95427630, 74.01692503),
           (-0.00196176, -0.00004397, -0.00242939, 428.48202785, 0.40805281, 0.04240589)),
    '海王': ((30.06992276, 0.00859048, 1.77004347, -55.12002969, 44.96476227, 131.78422574),
           (0.00026291, 0.00005105, 0.00035372, 218.45945325, -0.32241464, -0.00508664)),
    '冥王': ((39.48211675, 0.24882730, 17.14001206, 238.92903833, 224.06891629, 110.30393684),
           (-0.00031596, 0.00005170, 0.00004818, 145.20780515, -0.04062942, -0.01183482)),
}


def _helio(name, T):
    (a, e, I, L, w, Om), rates = _ELEMENTS[name]
    a += rates[0] * T
    e += rates[1] * T
    I += rates[2] * T
    L += rates[3] * T
    w += rates[4] * T
    Om += rates[5] * T
    M = D(norm360(L - w))
    E = M
    for _ in range(60):
        E2 = E - (E - e * math.sin(E) - M) / (1 - e * math.cos(E))
        if abs(E2 - E) < 1e-12:
            E = E2
            break
        E = E2
    xp = a * (math.cos(E) - e)
    yp = a * math.sqrt(max(0.0, 1 - e * e)) * math.sin(E)
    wi = D(w - Om)   # JPL 的 long.peri 是近日点黄经 ϖ，需减升交点黄经得近日点幅角 ω
    Omi = D(Om)
    Ii = D(I)
    x = (math.cos(wi) * math.cos(Omi) - math.sin(wi) * math.sin(Omi) * math.cos(Ii)) * xp \
        + (-math.sin(wi) * math.cos(Omi) - math.cos(wi) * math.sin(Omi) * math.cos(Ii)) * yp
    y = (math.cos(wi) * math.sin(Omi) + math.sin(wi) * math.cos(Omi) * math.cos(Ii)) * xp \
        + (-math.sin(wi) * math.sin(Omi) + math.cos(wi) * math.cos(Omi) * math.cos(Ii)) * yp
    return x, y


def planet_geo_lon(name, jd):
    T = T_of(jd)
    px, py = _helio(name, T)
    ex, ey = _helio('地球', T)
    lam = R(math.atan2(py - ey, px - ex))
    # 2026-12-25 对拍修正：JPL 根数为 J2000 黄道坐标，须加黄经总岁差化为当日分点
    # (IAU 一般岁差 p_A = 5029.0966*T + 1.11113*T^2 - 0.000006*T^3 角秒)
    p = (5029.0966 * T + 1.11113 * T * T - 0.000006 * T ** 3) / 3600.0
    return norm360(lam + p)


# ---------------- 恒星时 / 宫位 ----------------
def jd_local_to_utc(jd_local, tz_hours):
    return jd_local - tz_hours / 24.0


def lst(jd_ut, lon_deg):
    """当地恒星时（度）。"""
    T = T_of(jd_ut)
    gmst = 280.46061837 + 360.98564736629 * (jd_ut - 2451545.0) \
        + 0.000387933 * T * T - T ** 3 / 38710000.0
    return norm360(gmst + lon_deg)


def mc_lon(ramc, eps):
    r = D(ramc)
    e = D(eps)
    # λ_MC = atan2(sin RA, cos RA cos ε)（由 tan RA = tan λ cos ε 反解）
    x = math.cos(r) * math.cos(e)
    y = math.sin(r)
    return norm360(R(math.atan2(y, x)))


def asc_lon(ramc, lat, eps):
    r = D(ramc)
    e = D(eps)
    phi = D(lat)
    x = math.cos(r)
    y = -(math.sin(r) * math.cos(e) + math.tan(phi) * math.sin(e))
    return norm360(R(math.atan2(x, y)))


def placidus_cusp(ramc, lat, eps, house):
    """Placidus 宫头：house ∈ {11,12,2,3}；迭代求黄经。
    公式：对于半弧比例 f（H11 1/3, H12 2/3, H2 2/3, H3 1/3），
    RA_c = RAMC + 30*(H-10) for 11/12；RA_c = RAMC + 30*(H+2) for 2/3
    再用 λ = atan2(sin RA, cos RA cos ε) 与半弧修正迭代。
    """
    phi = D(lat)
    e = D(eps)
    if house in (11, 12):
        base = ramc + 30.0 * (house - 10)
        frac = 1.0 if house == 11 else 2.0
        frac /= 3.0
        # 上中天到上升（上半弧）：declination 修正
        ra = base
        for _ in range(60):
            lam = R(math.atan2(math.sin(D(ra)), math.cos(D(ra)) * math.cos(e)))
            dec = math.asin(max(-1.0, min(1.0, math.sin(e) * math.sin(D(lam)))))
            ad = R(math.asin(max(-1.0, min(1.0, math.tan(phi) * math.tan(dec)))))
            # 半弧：天顶到上升为 90+ad? 用：H = (ramc + 90 + ad) 为上升点赤经
            # 半弧比例：RA_c = RAMC + (1/3 or 2/3) * (90 + ad)
            new_ra = ramc + frac * (90.0 + ad)
            if abs(new_ra - ra) < 1e-8:
                ra = new_ra
                break
            ra = new_ra
    else:
        frac = 2.0 if house == 2 else 1.0
        frac /= 3.0
        ra = ramc + 180.0 - 30.0 * (2 if house == 2 else 3)
        for _ in range(60):
            lam = R(math.atan2(math.sin(D(ra)), math.cos(D(ra)) * math.cos(e)))
            dec = math.asin(max(-1.0, min(1.0, math.sin(e) * math.sin(D(lam)))))
            ad = R(math.asin(max(-1.0, min(1.0, math.tan(phi) * math.tan(dec)))))
            new_ra = ramc + 180.0 + frac * (90.0 - ad) * -1.0 + 180.0
            # 下半弧：对立点（IC→下降）：用 RAmc+180 与 90-ad
            new_ra = ramc + 180.0 - frac * (90.0 - ad)
            if abs(new_ra - ra) < 1e-8:
                ra = new_ra
                break
            ra = new_ra
    return norm360(R(math.atan2(math.sin(D(ra)), math.cos(D(ra)) * math.cos(e))))


def houses(ramc, lat, eps, system='P'):
    if system.upper() == 'W':
        # 整宫：ASC 所在星座为第 1 宫
        asc = asc_lon(ramc, lat, eps)
        first = int(asc // 30) * 30
        return [norm360(first + 30 * i) for i in range(12)], asc, mc_lon(ramc, eps)
    asc = asc_lon(ramc, lat, eps)
    mc = mc_lon(ramc, eps)
    cusp = [0.0] * 12
    cusp[9] = mc
    cusp[0] = asc
    cusp[10] = placidus_cusp(ramc, lat, eps, 11)
    cusp[11] = placidus_cusp(ramc, lat, eps, 12)
    cusp[1] = placidus_cusp(ramc, lat, eps, 2)
    cusp[2] = placidus_cusp(ramc, lat, eps, 3)
    cusp[6] = norm360(asc + 180)
    cusp[3] = norm360(mc + 180)
    cusp[4] = norm360(cusp[10] + 180)
    cusp[5] = norm360(cusp[11] + 180)
    cusp[7] = norm360(cusp[1] + 180)
    cusp[8] = norm360(cusp[2] + 180)
    return cusp, asc, mc


# ---------------- 相位 ----------------
ASPECTS = [(0, '合', 8), (90, '刑', 6), (180, '冲', 8), (120, '拱', 6), (60, '六合', 5)]


def aspects(lons):
    out = []
    names = list(lons.keys())
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            a, b = names[i], names[j]
            d = abs((lons[a] - lons[b] + 180) % 360 - 180)
            for ang, nm, orb in ASPECTS:
                if abs(d - ang) <= orb:
                    out.append((a, nm, b, d - ang))
                    break
    return out


def fmt_deg(lon):
    z = int(lon // 30) % 12
    d = lon - z * 30
    dd = int(d)
    mm = int(round((d - dd) * 60))
    if mm == 60:
        dd += 1
        mm = 0
    return '%s %d°%02d\'' % (ZZ[z], dd, mm)


def chart(date, time, tz, lon, lat, house='P'):
    y, mo, d = [int(x) for x in date.split('-')]
    hh, mm = [int(x) for x in time.split(':')]
    jd_local = jd_from_utc(y, mo, d, hh, mm, 0)
    jd_ut = jd_local_to_utc(jd_local, tz)
    eps = eps_of(jd_ut)
    ramc = lst(jd_ut, lon)
    cusps, asc, mc = houses(ramc, lat, eps, house)

    lons = {'太阳': sun_lon(jd_ut), '月亮': moon_lon(jd_ut)}
    for nm in ['水星', '金星', '火星', '木星', '土星', '天王', '海王', '冥王']:
        lons[nm] = planet_geo_lon(nm, jd_ut)
    retro = {}
    for nm in ['水星', '金星', '火星', '木星', '土星', '天王', '海王', '冥王']:
        l2 = planet_geo_lon(nm, jd_ut + 1.0)
        diff = (lons[nm] - l2 + 180) % 360 - 180
        retro[nm] = diff > 0  # 明天比今天小（黄经回落）→ 逆行
    # 落宫
    houses_of = {}
    for nm, lo in lons.items():
        h = None
        for i in range(12):
            a = cusps[i]
            b = cusps[(i + 1) % 12]
            if a < b:
                if a <= lo < b:
                    h = i + 1
                    break
            else:
                if lo >= a or lo < b:
                    h = i + 1
                    break
        houses_of[nm] = h
    return {
        'jd_ut': jd_ut, 'eps': eps, 'ramc': ramc,
        'asc': asc, 'mc': mc, 'cusps': cusps,
        'lons': lons, 'retro': retro, 'houses': houses_of,
        'aspects': aspects(lons),
        'house_system': house,
    }


def render(c):
    out = []
    out.append('JD_UT %.5f | 黄赤交角 %.4f | RAMC %.2f | 宫制 %s' % (
        c['jd_ut'], c['eps'], c['ramc'], 'Placidus' if c['house_system'].upper() == 'P' else '整宫'))
    out.append('ASC %s   MC %s' % (fmt_deg(c['asc']), fmt_deg(c['mc'])))
    out.append('-- 行星黄经 --')
    for nm, lo in c['lons'].items():
        out.append('%-4s %8.2f  %-10s %s' % (nm, lo, fmt_deg(lo), 'R' if c['retro'].get(nm) else ''))
    out.append('-- 宫头 --')
    for i, cu in enumerate(c['cusps'], 1):
        out.append('H%-2d %6.2f %s' % (i, cu, fmt_deg(cu)))
    out.append('-- 落宫 --')
    for nm, h in c['houses'].items():
        out.append('%s → H%s' % (nm, h))
    out.append('-- 相位 --')
    for a, nm, b, orb in c['aspects']:
        out.append('%s %s %s  orb %+.2f°' % (a, nm, b, orb))
    return '\n'.join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--date', default='1990-01-01')
    ap.add_argument('--time', default='12:00')
    ap.add_argument('--tz', type=float, default=8.0)
    ap.add_argument('--lon', type=float, default=116.40)
    ap.add_argument('--lat', type=float, default=39.90)
    ap.add_argument('--house', default='P', choices=['P', 'W'])
    a = ap.parse_args()
    c = chart(a.date, a.time, a.tz, a.lon, a.lat, a.house)
    print(render(c))
    return 0


if __name__ == '__main__':
    sys.exit(main())
