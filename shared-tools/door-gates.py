#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""door-gates.py —— 六壬／奇门／星盘 单门最小闸（2026-12-24 候选）

三件必须能机械判的事：

  ① 门类识别：正文出现「六壬」「奇门」「星盘／占星」及样稿里实际用的
     出处标记（六壬大全、奇门遁甲、astro_own、Augur 等）时认作对应门。
     多门标记并存或没有标记 → 门类不明（check-reading 仍 exit 2）。

  ② 盘面事实对账：
     - 六壬：日干支＋月将＋时支 → 四课／三传／取法，用 liuren_public.py 复算。
     - 奇门：节气＋元＋时干支 → 阴阳遁几局／地盘九宫／值符落宫／值使落宫，
             用三元表＋布九宫规则复算（不接超接置闰）。
      - 星盘：日期＋时间＋时区＋经纬度＋宫制 → 行星星座度数／逆行／落宫／相位，
              用 astro_own.py 复算。
      - 紫微：核本命宫位；有「第3限 24-33 虚岁｜田宅 癸未」类记录时，另按
              「大限起宫：邻宫」或「大限起宫：命宫」核限次、年龄和落宫。

  ③ 不越界：必须有「本门只答这一格」的范围声明（只取／只回答／只复算／
     不能据此／还不能判断 等），且不许出现别门的专有词，不许在否定句之外
     写确定性结果（「会顺利」「必能成」等）。

  给不出时输出 GATE=NA，不冒充 PASS：引擎缺失、输入落在本闸没接的
  口径（如奇门值符值使落中五、星盘非 Placidus／整宫）都走 NA。

用法：
    python door-gates.py <稿.md> [--json]
退出码：0 = 该门两项检查全过；1 = 有 FAIL；2 = 门类不明或 NA（未核）。
"""
from __future__ import annotations

import importlib.util
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
VENDOR = os.path.join(HERE, "vendor")

ZHI = "子丑寅卯辰巳午未申酉戌亥"
GAN = "甲乙丙丁戊己庚辛壬癸"

DOOR_MARKERS = {
    "liuren": ["六壬", "liuren"],
    "qimen": ["奇门", "遁甲"],
    "astro": ["星盘", "占星", "astro", "augur"],
    "ziwei": ["紫微", "ziwei"],
    "bazi": ["八字", "bazi", "四柱"],
}
LABELS = {"liuren": "六壬", "qimen": "奇门", "astro": "星盘", "ziwei": "紫微", "bazi": "八字"}

# 别门专有词：出现即判越界（各门自己的词不在此列）。
CROSS_DOOR_WORDS = {
    "liuren": ["塔罗", "正位", "逆位", "牌阵", "用神", "世爻", "应爻", "变卦",
               "本卦", "奇门", "遁甲", "值符", "值使", "星座", "占星", "宫位",
               "相位", "星盘", "行星"],
    "qimen": ["塔罗", "正位", "逆位", "牌阵", "用神", "世爻", "应爻", "变卦",
              "本卦", "六壬", "四课", "三传", "月将", "星座", "占星", "宫位",
              "相位", "星盘"],
    "astro": ["塔罗", "正位", "逆位", "牌阵", "用神", "世爻", "应爻", "变卦",
              "本卦", "六壬", "四课", "三传", "奇门", "遁甲", "值符", "值使",
              "九宫"],
    "ziwei": ["塔罗", "正位", "逆位", "牌阵", "用神", "世爻", "应爻", "变卦",
              "本卦", "六壬", "四课", "三传", "奇门", "遁甲", "值符", "值使",
              "九宫", "星座", "占星", "星盘", "行星"],
    "bazi": ["塔罗", "正位", "逆位", "牌阵", "世爻", "应爻", "变卦",
             "本卦", "六壬", "四课", "三传", "奇门", "遁甲", "值符", "值使",
             "九宫", "星座", "占星", "星盘", "行星"],
}

SCOPE_PHRASES = ["只取", "只回答", "只复算", "本门只有", "不能据此",
                 "还不能判断", "不拿", "别的推不出", "只给", "只到"]

OUTCOME = re.compile(
    r"(会|能|必|一定|必然|肯定|保证|铁定)[^，。；\n]{0,6}"
    r"(顺利|成功|获批|通过|能成|成事|会成|复合|回心转意|好起来)")
NEGATION = ["不能", "不可", "无法", "不足以", "不据此", "还不能", "不拿",
            "只回答", "只取", "只复算", "本门只有", "给不出", "看不到",
            "推不出", "别的", "不把", "不算", "未必", "不一定", "不见得"]


def detect_door(text):
    low = text.lower()
    hits = {}
    for d, marks in DOOR_MARKERS.items():
        n = 0
        for m in marks:
            probe = m.lower() if m.isascii() else m
            n += low.count(probe) if probe.isascii() else text.count(probe)
        if n:
            hits[d] = n
    if not hits:
        return None, []
    ranked = sorted(hits.items(), key=lambda kv: (-kv[1], kv[0]))
    if len(ranked) > 1 and ranked[0][1] == ranked[1][1]:
        return None, sorted(hits)
    return ranked[0][0], sorted(hits)


def _check(name, issues, na_reason=None):
    if na_reason:
        return {"name": name, "applicable": False, "verdict": "not-applicable",
                "issues": ["GATE=NA " + na_reason], "ok": False}
    if issues:
        return {"name": name, "applicable": True, "verdict": "fail",
                "issues": issues, "ok": False}
    return {"name": name, "applicable": True, "verdict": "pass",
            "issues": [], "ok": True}


def _load_vendor(name):
    if VENDOR not in sys.path:
        sys.path.insert(0, VENDOR)
    try:
        return __import__(name)
    except Exception as exc:  # noqa: BLE001
        return exc


# ---------------- 六壬 ----------------
METHODS = ["重审", "元首", "比用", "涉害", "遥克", "昴星", "别责", "八专",
           "伏吟", "返吟"]


def check_liuren(text):
    # 全库与深度入口均用 cells 版本；旧 vendor 在涉害与重复取克上不同。
    path = os.path.join(os.path.dirname(HERE), 'cells', '六壬', 'liuren_public.py')
    try:
        spec = importlib.util.spec_from_file_location('liuren_cell', path)
        L = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(L)
    except Exception as exc:
        return _check("盘面事实对账（六壬）", [],
                      "liuren_public.py 不可用：%s" % exc), {}
    issues = []
    info = {}
    mday = re.search(r"([甲乙丙丁戊己庚辛壬癸])([子丑寅卯辰巳午未申酉戌亥])日", text)
    mjs = re.search(r"([子丑寅卯辰巳午未申酉戌亥])将([子丑寅卯辰巳午未申酉戌亥])时", text)
    if not mday:
        issues.append("盘面事实缺字段：日干支（如「己卯日」）")
    if not mjs:
        issues.append("盘面事实缺字段：月将与时支（如「寅将酉时」）")
    if issues:
        return _check("盘面事实对账（六壬）", issues), info
    gan, zhi = mday.group(1), mday.group(2)
    jiang, shi = mjs.group(1), mjs.group(2)
    tp = L.tianpan(jiang, shi)
    sk = L.sike(gan, zhi, tp)
    got = L.sanzhuan_full(gan, zhi, jiang, shi, tp, sk)
    if not L.is_resolved(got):
        return _check("盘面事实对账（六壬）", [],
                      "liuren_public 未裁：%s" % (got[3] if len(got) > 3 else "无结果")), info
    engine_pairs = [(u, d) for (u, d, _n) in sk]
    info["复算"] = {"日": gan + zhi, "月将": jiang, "时支": shi,
                   "四课": ["%s／%s" % p for p in engine_pairs],
                   "三传": list(got[:3]), "取法": got[3]}
    m4 = re.search(r"四课[^。\n]{0,20}?为([^。\n]+)", text)
    pairs = []
    if m4:
        pairs = re.findall(r"([子丑寅卯辰巳午未申酉戌亥])／([甲乙丙丁戊己庚辛壬癸子丑寅卯辰巳午未申酉戌亥])", m4.group(1))
    if len(pairs) != 4:
        issues.append("盘面事实缺字段：四课（须按上／下逐课写满四对，实得 %d 对）" % len(pairs))
    elif pairs != engine_pairs:
        issues.append("盘面事实不符：四课 稿=%s 复算=%s"
                      % ("、".join("%s／%s" % p for p in pairs),
                         "、".join("%s／%s" % p for p in engine_pairs)))
    m3 = re.search(r"三传为([子丑寅卯辰巳午未申酉戌亥])、([子丑寅卯辰巳午未申酉戌亥])、([子丑寅卯辰巳午未申酉戌亥])", text)
    if not m3:
        issues.append("盘面事实缺字段：三传（初、中、末）")
    elif tuple(m3.groups()) != tuple(got[:3]):
        issues.append("盘面事实不符：三传 稿=%s 复算=%s"
                      % ("、".join(m3.groups()), "、".join(got[:3])))
    claimed_methods = set(w for w in METHODS if w in text)
    engine_text = got[3] or ""
    bad_methods = sorted(w for w in claimed_methods if w not in engine_text)
    if bad_methods:
        issues.append("盘面事实不符：取法 稿写 %s 复算=%s"
                      % ("、".join(bad_methods), engine_text))
    return _check("盘面事实对账（六壬）", issues), info


# ---------------- 奇门 ----------------
SAN_YUAN = {
    "冬至": (1, 7, 4), "小寒": (2, 8, 5), "大寒": (3, 9, 6), "立春": (8, 5, 2),
    "雨水": (9, 6, 3), "惊蛰": (1, 7, 4), "春分": (3, 9, 6), "清明": (4, 1, 7),
    "谷雨": (5, 2, 8), "立夏": (4, 1, 7), "小满": (5, 2, 8), "芒种": (6, 3, 9),
    "夏至": (9, 3, 6), "小暑": (8, 2, 5), "大暑": (7, 1, 4), "立秋": (2, 5, 8),
    "处暑": (1, 4, 7), "白露": (9, 3, 6), "秋分": (7, 1, 4), "寒露": (6, 9, 3),
    "霜降": (5, 8, 2), "立冬": (6, 9, 3), "小雪": (5, 8, 2), "大雪": (4, 7, 1),
}
YANG_JIE = ["冬至", "小寒", "大寒", "立春", "雨水", "惊蛰", "春分", "清明",
            "谷雨", "立夏", "小满", "芒种"]
ZHI_YI = ["戊", "己", "庚", "辛", "壬", "癸", "丁", "丙", "乙"]
STAR_BY_PALACE = {1: "天蓬", 2: "天芮", 3: "天冲", 4: "天辅", 5: "天禽",
                  6: "天心", 7: "天柱", 8: "天任", 9: "天英"}
DOOR_BY_PALACE = {1: "休", 2: "死", 3: "伤", 4: "杜", 6: "开", 7: "惊",
                  8: "生", 9: "景"}
PALACE_NAME = {"坎一": 1, "坤二": 2, "震三": 3, "巽四": 4, "中五": 5,
               "乾六": 6, "兑七": 7, "艮八": 8, "离九": 9}
CN_DIGIT = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7,
            "八": 8, "九": 9}
DIGIT_CN = {v: k for k, v in CN_DIGIT.items()}
XUN_YI = {"子": "戊", "戌": "己", "申": "庚", "午": "辛", "辰": "壬", "寅": "癸"}


def _layout(yang, ju):
    pos = {}
    g = ju
    delta = 1 if yang else -1
    for gan in ZHI_YI:
        pos[g] = gan
        g = ((g - 1 + delta) % 9) + 1
    return pos


def _step(g, delta, n):
    return ((g - 1 + delta * n) % 9) + 1


def check_qimen(text):
    issues = []
    info = {}
    m = re.search(r"(冬至|小寒|大寒|立春|雨水|惊蛰|春分|清明|谷雨|立夏|小满|芒种|"
                  r"夏至|处暑|白露|秋分|寒露|霜降|立冬|小雪|大雪|小暑|大暑|立秋)(上|中|下)元", text)
    if not m:
        issues.append("盘面事实缺字段：节气与元（如「冬至上元」）")
        return _check("盘面事实对账（奇门）", issues), info
    jie, yuan = m.group(1), m.group(2)
    if jie not in SAN_YUAN:
        return _check("盘面事实对账（奇门）", [],
                      "节气「%s」不在本闸三元表内（缺判据）" % jie), info
    yang = jie in YANG_JIE
    idx = {"上": 0, "中": 1, "下": 2}[yuan]
    ju = SAN_YUAN[jie][idx]
    mtime = re.search(r"([甲乙丙丁戊己庚辛壬癸])([子丑寅卯辰巳午未申酉戌亥])时", text)
    if not mtime:
        issues.append("盘面事实缺字段：时干支（如「乙丑时」）")
        return _check("盘面事实对账（奇门）", issues), info
    hgan, hzhi = mtime.group(1), mtime.group(2)
    pos = _layout(yang, ju)
    yi_pos = {v: k for k, v in pos.items()}
    stem_idx = GAN.index(hgan)
    branch_idx = ZHI.index(hzhi)
    xun_branch = ((branch_idx - stem_idx) % 12)
    xun_zhi = ZHI[xun_branch]
    xun_yi = XUN_YI.get(xun_zhi)
    if xun_yi is None or xun_yi not in yi_pos:
        return _check("盘面事实对账（奇门）", [],
                      "推不出旬首六仪（时=%s%s）" % (hgan, hzhi)), info
    start_palace = yi_pos[xun_yi]
    if start_palace == 5:
        return _check("盘面事实对账（奇门）", [],
                      "值符起始宫为中五（寄坤口径未接，缺判据）"), info
    fu_star = STAR_BY_PALACE[start_palace]
    shi_door = DOOR_BY_PALACE.get(start_palace)
    if not shi_door:
        return _check("盘面事实对账（奇门）", [],
                      "值使起始宫无八门（缺判据）"), info
    target_stem = xun_yi if hgan == "甲" else hgan
    if target_stem not in yi_pos:
        return _check("盘面事实对账（奇门）", [],
                      "时干「%s」不在地盘（缺判据）" % target_stem), info
    fu_palace = yi_pos[target_stem]
    if fu_palace == 5:
        return _check("盘面事实对账（奇门）", [],
                      "值符落中五（寄坤口径未接，缺判据）"), info
    direction = 1 if yang else -1
    shi_palace = _step(start_palace, direction, (branch_idx - xun_branch) % 12)
    info["复算"] = {"节气": jie, "元": yuan, "阴阳遁": "阳" if yang else "阴",
                   "局": ju, "地盘": "".join(pos[g] for g in range(1, 10)),
                   "旬首": xun_zhi + xun_yi, "值符": fu_star, "值符落宫": fu_palace,
                   "值使": shi_door, "值使落宫": shi_palace}

    mju = re.search(r"(阳遁|阴遁)([一二三四五六七八九])局", text)
    mzhong = re.search(r"冬至上中下元对应阳遁([一二三四五六七八九])、([一二三四五六七八九])、([一二三四五六七八九])局", text)
    if mzhong:
        got3 = "".join(mzhong.groups())
        want3 = "".join(DIGIT_CN[x] for x in SAN_YUAN["冬至"])
        if got3 != want3:
            issues.append("盘面事实不符：三元表 稿=%s 复算=%s" % (got3, want3))
    want_ju = ("阳遁" if yang else "阴遁") + DIGIT_CN[ju] + "局"
    if not mju and mzhong:
        pass
    elif not mju:
        issues.append("盘面事实缺字段：阴阳遁与局（如「阳遁一局」）")
    else:
        got_ju = mju.group(1) + mju.group(2) + "局"
        if got_ju != want_ju:
            issues.append("盘面事实不符：局 稿=%s 复算=%s" % (got_ju, want_ju))
    m3 = re.search(r"(阳遁|阴遁)([一二三四五六七八九])、([一二三四五六七八九])、([一二三四五六七八九])局", text)
    if m3:
        got3 = m3.group(1) + "".join(m3.group(i) for i in (2, 3, 4))
        want3 = ("阳遁" if yang else "阴遁") + "".join(DIGIT_CN[x] for x in SAN_YUAN[jie])
        if got3 != want3:
            issues.append("盘面事实不符：三元表 稿=%s 复算=%s" % (got3, want3))
    mcase = re.search(r"本例取([一二三四五六七八九])局", text)
    if mcase and mcase.group(1) != DIGIT_CN[ju]:
        issues.append("盘面事实不符：本例取局 稿=%s 复算=%s"
                      % (mcase.group(1), DIGIT_CN[ju]))
    md = re.search(r"地盘一至九宫依次为([戊己庚辛壬癸丁丙乙]{9})", text)
    want_layout = "".join(pos[g] for g in range(1, 10))
    if not md:
        issues.append("盘面事实缺字段：地盘九宫（一至九宫依次九干）")
    elif md.group(1) != want_layout:
        issues.append("盘面事实不符：地盘 稿=%s 复算=%s" % (md.group(1), want_layout))
    mf = re.search(r"值符(天[蓬芮冲辅禽心柱任英])随([甲乙丙丁戊己庚辛壬癸])到([坎坤震巽中乾兑艮离][一二三四五六七八九])", text)
    if not mf:
        issues.append("盘面事实缺字段：值符与落宫（如「值符天蓬随乙到离九」）")
    else:
        if mf.group(1) != fu_star:
            issues.append("盘面事实不符：值符星 稿=%s 复算=%s" % (mf.group(1), fu_star))
        if mf.group(2) != hgan:
            issues.append("盘面事实不符：值符随干 稿=%s 时辰=%s" % (mf.group(2), hgan))
        if PALACE_NAME.get(mf.group(3)) != fu_palace:
            issues.append("盘面事实不符：值符落宫 稿=%s 复算=%s"
                          % (mf.group(3), DIGIT_CN[fu_palace]))
    ms = re.search(r"值使([休死伤杜开惊生景])门?随([子丑寅卯辰巳午未申酉戌亥])到([坎坤震巽中乾兑艮离][一二三四五六七八九])", text)
    mxiang = re.search(r"([Qq])[^\n]{0,20}", text) or re.search(r"(?:^|\n)原问[：:][^\n]+", text)
    mgo = re.search(r"前者跟时干走，后者跟时支走", text)
    if not ms:
        issues.append("盘面事实缺字段：值使与落宫（如「值使休门随丑到坤二」）")
    else:
        if ms.group(1) != shi_door:
            issues.append("盘面事实不符：值使门 稿=%s 复算=%s" % (ms.group(1), shi_door))
        if ms.group(2) != hzhi:
            issues.append("盘面事实不符：值使随时支 稿=%s 时辰=%s" % (ms.group(2), hzhi))
        if PALACE_NAME.get(ms.group(3)) != shi_palace:
            issues.append("盘面事实不符：值使落宫 稿=%s 复算=%s"
                          % (ms.group(3), DIGIT_CN[shi_palace]))
    return _check("盘面事实对账（奇门）", issues), info


# ---------------- 星盘 ----------------
CN_HOUSE = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7,
            "八": 8, "九": 9, "十": 10, "十一": 11, "十二": 12}
PLANETS = "太阳|月亮|水星|金星|火星|木星|土星|天王|海王|冥王"
SIGNS = ["白羊", "金牛", "双子", "巨蟹", "狮子", "处女", "天秤", "天蝎",
         "人马", "摩羯", "宝瓶", "双鱼"]
ASPECT_NAMES = ["合", "冲", "刑", "拱", "六合"]


def _astro_num(cn):
    if cn in CN_HOUSE:
        return CN_HOUSE[cn]
    if cn.startswith("十"):
        tail = cn[1:]
        return 10 + (CN_HOUSE.get(tail, 0) if tail else 0)
    return CN_HOUSE.get(cn)


def check_astro(text):
    A = _load_vendor("astro_own")
    if isinstance(A, Exception):
        return _check("盘面事实对账（星盘）", [],
                      "astro_own.py 不可用：%s" % A), {}
    issues = []
    info = {}
    m = re.search(r"(\d{4}-\d{1,2}-\d{1,2})\s+(\d{1,2}:\d{2})[，,\s]*UTC([+-]?\d+)", text)
    mll = re.search(r"([0-9.]+)°E[、，,\s]*([0-9.]+)°N", text)
    mh = re.search(r"宫制为\s*([A-Za-z\u4e00-\u9fff]+)", text)
    if not m:
        issues.append("盘面事实缺字段：日期、时间、时区（如「1990-01-01 12:00，UTC+8」）")
    if not mll:
        issues.append("盘面事实缺字段：经度、纬度（如「116.40°E、39.90°N」）")
    if not mh:
        issues.append("盘面事实缺字段：宫制（如「宫制为 Placidus」）")
    if issues:
        return _check("盘面事实对账（星盘）", issues), info
    date, time, tz = m.group(1), m.group(2), float(m.group(3))
    lon, lat = float(mll.group(1)), float(mll.group(2))
    house_raw = mh.group(1)
    if house_raw.lower() in ("placidus",):
        house = "P"
    elif house_raw in ("整宫",):
        house = "W"
    else:
        return _check("盘面事实对账（星盘）", [],
                      "宫制「%s」未接（缺判据：本闸只认 Placidus／整宫）" % house_raw), info
    try:
        got = A.chart(date, time, tz, lon, lat, house)
    except Exception as exc:  # noqa: BLE001
        return _check("盘面事实对账（星盘）", [],
                      "astro_own 复算失败：%s" % exc), info
    recomp = {}
    for pname in ["太阳", "月亮", "水星", "金星", "火星", "木星", "土星",
                  "天王", "海王", "冥王"]:
        lo = got["lons"][pname]
        z = int(lo // 30) % 12
        total_min = round((lo - z * 30) * 60)
        dd, mm = divmod(total_min, 60)
        recomp[pname] = {"星座": SIGNS[z], "度": dd, "分": mm,
                         "逆行": bool(got["retro"].get(pname)),
                         "宫": got["houses"].get(pname)}
    info["复算"] = recomp
    claims = 0
    for sent in re.split(r"[。\n]", text):
        for pm in re.finditer(r"(%s)\s*(%s)\s*(\d+)°\s*(\d+)[′']" % (PLANETS, "|".join(SIGNS)), sent):
            pname, sign, dd, mm = pm.group(1), pm.group(2), int(pm.group(3)), int(pm.group(4))
            claims += 1
            r = recomp[pname]
            if r["星座"] != sign:
                issues.append("盘面事实不符：%s 星座 稿=%s 复算=%s" % (pname, sign, r["星座"]))
            elif abs((dd * 60 + mm) - (r["度"] * 60 + r["分"])) > 1:
                issues.append("盘面事实不符：%s 度数 稿=%s°%s′ 复算=%s°%s′"
                              % (pname, dd, mm, r["度"], r["分"]))
            if "逆行" in sent:
                if not r["逆行"]:
                    issues.append("盘面事实不符：%s 逆行 稿=逆行 复算=顺行" % pname)
            elif "顺行" in sent:
                if r["逆行"]:
                    issues.append("盘面事实不符：%s 逆行 稿=顺行 复算=逆行" % pname)
            mh2 = re.search(r"在(?:第)?([一二三四五六七八九十]{1,2})宫", sent)
            if mh2:
                claimed_house = _astro_num(mh2.group(1))
                if claimed_house != r["宫"]:
                    issues.append("盘面事实不符：%s 落宫 稿=第%s宫 复算=第%s宫"
                                  % (pname, mh2.group(1), r["宫"]))
            ma = re.search(r"与(太阳|月亮|水星|金星|火星|木星|土星|天王|海王|冥王)成(合|冲|刑|拱|六合)", sent)
            if ma:
                other, aspect = ma.group(1), ma.group(2)
                found = None
                for a, nm, b, orb in got["aspects"]:
                    if {a, b} == {pname, other} and nm == aspect:
                        found = abs(orb)
                        break
                if found is None:
                    issues.append("盘面事实不符：%s %s %s 复算无此相位" % (pname, aspect, other))
                else:
                    mo = re.search(r"(?:离正对差约|容许度约)\s*([0-9.]+)°", sent)
                    if mo and abs(float(mo.group(1)) - found) > 0.05:
                        issues.append("盘面事实不符：%s %s %s 差值 稿=%s° 复算=%.2f°"
                                      % (pname, aspect, other, mo.group(1), found))
    if claims == 0:
        issues.append("盘面事实缺字段：至少写一颗行星的星座度数／落宫（如「木星巨蟹 5°24′、在第三宫」）")
    return _check("盘面事实对账（星盘）", issues), info


# ---------------- 不越界 ----------------

# ---------------- 紫微 ----------------
ZIWEI_PALACES = ["命宫", "兄弟", "夫妻", "子女", "财帛", "疾厄", "迁移",
                 "奴仆", "官禄", "田宅", "福德", "父母"]


def _load_ziwei():
    import importlib.util
    p = os.path.join(HERE, os.pardir, "cells", "紫微", "ziwei_own.py")
    spec = importlib.util.spec_from_file_location("ziwei_own_gate", p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _ziwei_limit_records(text):
    """只读独立的起宫声明和限表行。正文提到某个十年不视为机器可核的限表。"""
    labels, rows = [], []
    for n, raw in enumerate(text.splitlines(), 1):
        line = re.sub(r'^[-*+]\s+', '', raw.strip()).rstrip('。')
        label = re.fullmatch(r'大限起宫\s*[:：]\s*(.*)', line)
        if label:
            labels.append(label[1].strip())
        elif (re.match(r'第\s*[\d一二三四五六七八九十]+\s*大?限\s*[:：]?\s*(?:\d|虚岁|[｜|]|$)', line)
              or re.match(r'\d+\s*[-–—~至]\s*\d+\s*虚岁\s*[｜|]', line)):
            rows.append((n, line))
    return labels, rows


def _check_ziwei_limits(rows, limits, issues):
    checked = 0
    for n, line in rows:
        m = re.fullmatch(r'第\s*(\d{1,2})\s*大?限\s*[:：]?\s*(\d{1,3})\s*[-–—~至]\s*(\d{1,3})'
                         rf'\s*虚岁\s*[｜|]\s*(\S+?)\s*([{GAN}][{ZHI}])', line)
        if not m or not 1 <= int(m[1]) <= len(limits):
            issues.append(f'大限第{n}行缺字段或限次无效，格式：第3限 24-33 虚岁｜田宅 癸未')
            continue
        row = limits[int(m[1]) - 1]
        actual = f'{m[2]}-{m[3]} 虚岁｜{m[4]} {m[5]}'
        expected = f"{row['age']} 虚岁｜{row['palace']} {row['ganzhi']}"
        if actual != expected:
            issues.append(f'大限第{n}行不符：第{m[1]}限 稿={actual} 复算={expected}')
        checked += 1
    return checked


def check_ziwei(text):
    issues = []
    info = {}
    m = re.search(r"(\d{4}-\d{1,2}-\d{1,2})\s+(\d{1,2}:\d{2})\s*(男|女)", text)
    if not m:
        issues.append("盘面事实缺字段：公历日期、时间、性别（如「2002-03-26 18:00 男」）")
        return _check("盘面事实对账（紫微）", issues), info
    date, time, g = m.group(1), m.group(2), ("male" if m.group(3) == "男" else "female")
    labels, rows = _ziwei_limit_records(text)
    try:
        Z = _load_ziwei()
        if labels or rows:
            origins = {label: key for key, label in Z.LIMIT_ORIGINS.items()}
            if len(labels) != 1 or labels[0] not in origins or not rows:
                issues.append('大限须单列一行「大限起宫：邻宫」或「大限起宫：命宫」，并附所用限表行')
                return _check('盘面事实对账（紫微）', issues), info
            got = Z.chart(date, time, g, limit_origin=origins[labels[0]])
            checked = _check_ziwei_limits(rows, got['limits'], issues)
            info['大限'] = {'起宫': labels[0], '核对行数': checked}
        else:
            got = Z.chart(date, time, g)
    except Exception as exc:  # noqa: BLE001
        return _check("盘面事实对账（紫微）", [],
                      "ziwei_own 复算失败：%s" % exc), info
    by_name = {p["name"]: p for p in got.get("palaces", [])}
    info["复算"] = {k: {"branch": v.get("branch"), "stars": v.get("stars")}
                    for k, v in by_name.items()}
    claims = 0
    for sent in re.split(r"[。\n]", text):
        for pm in re.finditer(r"(命宫|兄弟|夫妻|子女|财帛|疾厄|迁移|奴仆|官禄|田宅|福德|父母)宫?\s*([甲乙丙丁戊己庚辛壬癸][子丑寅卯辰巳午未申酉戌亥])(?:[ \t]*([^\s，。；]+))?", sent):
            name, gz, stars = pm.group(1), pm.group(2), pm.group(3)
            claims += 1
            p = by_name.get(name)
            if not p:
                issues.append("盘面事实不符：%s 复算无此宫" % name)
                continue
            if p.get("ganzhi") != gz:
                issues.append("盘面事实不符：%s 干支 稿=%s 复算=%s" % (name, gz, p.get("ganzhi")))
            want = [s.replace("[禄]", "").replace("[权]", "").replace("[科]", "").replace("[忌]", "")
                    for s in p.get("stars", [])]
            got_stars = [s for s in re.split(r"[+＋、,，/]", stars or "") if s]
            if got_stars and sorted(got_stars) != sorted(want):
                issues.append("盘面事实不符：%s 星 稿=%s 复算=%s" % (name, got_stars, want))
    if claims == 0:
        issues.append("盘面事实缺字段：至少写一个宫的干支与星（如「命宫 丙午 天机」）")
    return _check("盘面事实对账（紫微）", issues), info


# ---------------- 八字 ----------------
def check_bazi(text):
    issues = []
    info = {}
    m = re.search(r"(\d{4}-\d{1,2}-\d{1,2})\s+(\d{1,2}:\d{2})\s*(男|女)", text)
    if not m:
        issues.append("盘面事实缺字段：公历日期、时间、性别（如「2002-03-26 18:00 男」）")
        return _check("盘面事实对账（八字）", issues), info
    date, time, g = m.group(1), m.group(2), ("male" if m.group(3) == "男" else "female")
    try:
        import importlib.util
        p = os.path.join(HERE, os.pardir, "cells", "八字", "deep_bazi.py")
        spec = importlib.util.spec_from_file_location("deep_bazi_gate", p)
        B = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(B)
        solar, ec, pillars, gans, zhis, day_gan = B.build(date, time, g, "ask")
    except Exception as exc:  # noqa: BLE001
        return _check("盘面事实对账（八字）", [],
                      "deep_bazi 复算失败：%s" % exc), info
    want = " ".join(pillars)
    info["复算"] = {"四柱": want, "日主": day_gan}
    claims = 0
    for sent in re.split(r"[。\n]", text):
        for pm in re.finditer(r"四柱[：:]\s*([甲乙丙丁戊己庚辛壬癸][子丑寅卯辰巳午未申酉戌亥](?:\s+[甲乙丙丁戊己庚辛壬癸][子丑寅卯辰巳午未申酉戌亥]){3})", sent):
            claims += 1
            got = pm.group(1).strip()
            if got != want:
                issues.append("盘面事实不符：四柱 稿=%s 复算=%s" % (got, want))
        for pm in re.finditer(r"日主\s*([甲乙丙丁戊己庚辛壬癸])", sent):
            claims += 1
            if pm.group(1) != day_gan:
                issues.append("盘面事实不符：日主 稿=%s 复算=%s" % (pm.group(1), day_gan))
    if claims == 0:
        issues.append("盘面事实缺字段：至少写四柱（如「四柱：壬午 癸卯 癸巳 辛酉」）")
    return _check("盘面事实对账（八字）", issues), info

def check_bound(text, door):
    issues = []
    if not any(p in text for p in SCOPE_PHRASES):
        issues.append("越界检查缺范围声明：须写明本门只答哪一格（只取／只回答／只复算／不能据此／还不能判断 等）")
    hits = [w for w in CROSS_DOOR_WORDS.get(door, []) if w in text]
    if hits:
        issues.append("越界：出现别门专有词（%s）" % "、".join(hits))
    for sent in re.split(r"[。！？\n]", text):
        if sent.strip().startswith(("原问：", "原问:")):
            continue
        if OUTCOME.search(sent) and not any(n in sent for n in NEGATION):
            issues.append("越界断言：本门只答自己那格，这句写了确定性结果：%s" % sent.strip()[:60])
    return issues


def main():
    argv = [a for a in sys.argv[1:] if a != "--json"]
    if len(argv) != 1:
        print("用法: python door-gates.py <稿.md> [--json]")
        return 2
    path = argv[0]
    try:
        text = io.open(path, encoding="utf-8").read()
    except OSError as exc:
        msg = "读不到稿子：%s" % exc
        if "--json" in sys.argv:
            print(json.dumps({"file": path, "door": None, "applicable": False,
                              "ok": False, "verdict": "not-applicable",
                              "issues": [msg], "checks": []}, ensure_ascii=False, indent=1))
        else:
            print(msg)
        return 2
    door, candidates = detect_door(text)
    if door is None:
        msg = ("门类不明：未识别为六壬／奇门／星盘" +
               ("（多门标记并存：%s）" % "、".join(LABELS[c] for c in candidates) if candidates else ""))
        out = {"file": path, "door": None, "applicable": False, "ok": False,
               "verdict": "not-applicable", "issues": [msg], "checks": []}
        if "--json" in sys.argv:
            print(json.dumps(out, ensure_ascii=False, indent=1))
        else:
            print("文件: %s" % path)
            print(msg)
            print("GATE=NA")
        return 2
    fcheck, info = {"liuren": check_liuren, "qimen": check_qimen,
                    "astro": check_astro, "ziwei": check_ziwei,
                    "bazi": check_bazi}[door](text)
    bcheck = _check("不越界检查（本门只答自己那格）", check_bound(text, door))
    checks = [fcheck, bcheck]
    issues = []
    for c in checks:
        issues.extend(c["issues"])
    fails = [c for c in checks if c["verdict"] == "fail"]
    nas = [c for c in checks if c["verdict"] == "not-applicable"]
    if fails:
        verdict, ok, code = "fail", False, 1
    elif nas:
        verdict, ok, code = "not-applicable", False, 2
    else:
        verdict, ok, code = "pass", True, 0
    out = {"file": path, "door": door, "label": LABELS[door],
           "applicable": verdict != "not-applicable", "ok": ok,
           "verdict": verdict, "issues": issues, "checks": checks,
           "info": info}
    if "--json" in sys.argv:
        print(json.dumps(out, ensure_ascii=False, indent=1))
    else:
        print("文件: %s" % path)
        print("门类: %s" % LABELS[door])
        for c in checks:
            print("%s: %s" % (c["name"], c["verdict"]))
            for i in c["issues"]:
                print("   - %s" % i)
            if c["verdict"] == "not-applicable":
                print("GATE=NA")
        print("结论: %s" % ("可以发这一门" if verdict == "pass" else
                           ("GATE=NA（未核，不等于通过）" if verdict == "not-applicable"
                            else "不许发")))
    return code


if __name__ == "__main__":
    sys.exit(main())







