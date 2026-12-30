#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""liuyao-yingqi.py — 把《六爻·应期取法卡》做成可执行的：给定「用神 + 档」，输出应期日期。

设计边界（重要，别扩错）：
    本工具**不判旺衰、不判动静**。判档要靠月建／日建／六亲生克，那是上层的事。
    本工具只做「档 → 日期」这一步，因为这一步是机械的、换人算结果一样的。
    **档判错，日期再对也没用**——所以输出里永远把「档」和「依据」一起打出来。

用法：
    python liuyao-yingqi.py --use 午 --state 静
    python liuyao-yingqi.py --use 午 --state 入墓
    python liuyao-yingqi.py --use 午 --state 月破
    python liuyao-yingqi.py --use 亥 --state 世空元动 --yuan 亥
    python liuyao-yingqi.py --use 辰 --state 旬空 --day 甲辰     # 自动算空亡
    python liuyao-yingqi.py --selftest

退出码：0 = 给出应期或明确「须再占」；1 = 输入无法解析（缺必填、地支不认）
"""
import hashlib
import json
import os
import sys
import time
import urllib.parse
import urllib.request

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:  # noqa: BLE001
        pass

ZHI = "子丑寅卯辰巳午未申酉戌亥"
# 六冲：相隔六位
CHONG = dict(zip(ZHI, ZHI[6:] + ZHI[:6]))
# 六合
HE = {"子": "丑", "丑": "子", "寅": "亥", "亥": "寅", "卯": "戌", "戌": "卯",
      "辰": "酉", "酉": "辰", "巳": "申", "申": "巳", "午": "未", "未": "午"}
# 五行
WX = {"寅": "木", "卯": "木", "巳": "火", "午": "火", "申": "金", "酉": "金",
      "亥": "水", "子": "水", "辰": "土", "戌": "土", "丑": "土", "未": "土"}
# 生克：五行 → 我生
SHENG = {"木": "火", "火": "土", "土": "金", "金": "水", "水": "木"}
KE = {"木": "土", "土": "水", "水": "火", "火": "金", "金": "木"}
# 墓：只取原文有据的四个（水辰/木未/火戌/金丑）；土墓原文无据 → 不取
MU = {"水": "辰", "木": "未", "火": "戌", "金": "丑"}

# 六十甲子（只用于算旬空）
GAN = "甲乙丙丁戊己庚辛壬癸"
JIAZI = [GAN[i % 10] + ZHI[i % 12] for i in range(60)]


def xun_kong(day_gz):
    """日干支 → 旬空两支。甲子旬空戌亥，逐旬后移两位。"""
    if day_gz not in JIAZI:
        return None
    i = JIAZI.index(day_gz)
    head = (i // 10) * 10          # 旬首的六十甲子序号
    k1 = (head + 10) % 12
    k2 = (head + 11) % 12
    return ZHI[k1], ZHI[k2]


def five_of(z):
    return WX.get(z)


def days_of_wx(wx):
    """给五行，回它对应的地支（生用神之日、当令之季等要用）"""
    return [z for z in ZHI if WX[z] == wx]


def yingqi(use, state, yuan=None, day=None):
    """返回 (主取, 备取列表, 依据) 或 ('再占', [], 理由)"""
    if use not in ZHI:
        return ("再占", [], "「%s」不是地支" % use)
    chong = CHONG[use]
    he = HE[use]
    wx = five_of(use)

    if state == "静":
        return (use, [chong], "静而逢值逢冲：本支日或冲本支日")
    if state == "动":
        return (use, [he], "动而逢合逢值：本支日或合本支日")
    if state == "太旺":
        mu = MU.get(wx)
        return (chong, [mu] if mu else [], "太旺者逢墓逢冲：冲我用神日" + ("或入墓日" if mu else "；土无墓可依"))
    if state == "衰绝":
        sheng = [k for k, v in SHENG.items() if v == wx]
        sheng_zhi = days_of_wx(sheng[0]) if sheng else []
        return (sheng_zhi[2] if len(sheng_zhi) > 2 else "", sheng_zhi,
                "衰绝者遇生遇旺：生我之五行日，或当令之季")
    if state == "入墓":
        mu = MU.get(wx)
        if not mu:
            return ("再占", [], "%s 用神的墓库本门无据（原文只给水辰/木未/火戌/金丑），"
                              "土墓不取 → 这一档判不了" % wx)
        return (CHONG[mu], [], "入三墓俱喜冲开：冲墓之支日（%s墓于%s → %s）" % (wx, mu, CHONG[mu]))
    if state == "逢合":
        return (CHONG[he], [], "遇六合亦宜相击：冲开合之日（%s合%s → 冲%s）" % (use, he, CHONG[he]))
    if state == "月破":
        return (use + "月", [he], "月破喜填：填实之月，或合破之支日")
    if state == "旬空":
        if not day:
            return ("再占", [], "旬空档需要日干支（--day 甲辰 之类）才能算空亡；未给，不猜")
        kk = xun_kong(day)
        if not kk:
            return ("再占", [], "日干支「%s」不在六十甲子内" % day)
        if use not in kk:
            return ("再占", [], "%s 日属%s空，用神 %s 并不空 → 这一档不成立，回主表重判"
                    % (day, "/".join(kk), use))
        chong_k = CHONG[use]
        return (use, [chong_k], "旬空最爱填冲：%s 空，填实取 %s 日，冲空取 %s 日"
                % ("/".join(kk), use, chong_k))
    if state in ("化进", "化退"):
        if state == "化进":
            return (use, [he], "化进神逢值逢合：本支日或合本支日")
        return (use, [chong], "化退神忌值忌冲：退到之支日或冲该支日")
    if state == "世空元动":
        if not yuan:
            return ("再占", [], "世空元动需要元神地支（--yuan）才能取日；未给，不猜")
        return (yuan, [], "世空元动，须待元神逢值：取元神地支日（%s）" % yuan)
    if state == "世衰元静":
        if not yuan:
            return ("再占", [], "世衰元静需要元神地支（--yuan）才能取日；未给，不猜")
        return (CHONG[yuan], [], "世衰元静，必然是元气逢冲：取冲元神之日（%s→%s）" % (yuan, CHONG[yuan]))
    return ("再占", [], "「%s」不在本门九档＋两条元神档之内" % state)


# 裁判副本的指纹。**副本也会漂**：今天拉的不等于上游明天还是这版，
# 而 selftest 照样绿——它绿的是「副本内部一致」，不是「与今天的上游一致」。
# 所以副本必须带指纹，跟指纹不符就降级，不装作还是 4b。
EXPECT = {
    "bytes": 414747,
    "chars": 161743,
    "sha256": "81D73E4AAF29A1A591250DB9E43BB5D815B5EF4A06555C42C1087E9A3F3A3FA7",
}

# 每一句都是 selftest 里某一条的依据。**引文必须能在原文里搜到，否则红**——
# 2026-11-30 同事点破：引文写在注释里，等于只在我脑子里，抄错一个字没人能发现。
QUOTES = [
    "静而逢值逢冲：如主事爻临子水不动，后逢子日午日而应之",
    "动而逢合逢值：如主事爻临子水发动，后遇丑日子日而应之",
    "入三墓俱喜冲开：如主事爻临午火，假使火墓于戌，后逢辰日则应之",
    "月破喜填：如子月占，主事爻临午火，乃为月破",
    "旬空最爱填冲",
    "世空元动，须待元神逢值",
    "如甲辰旬，占求财，得困之坎，主亥日得财",
    "舍其用神，执之而决事者，谬也",
    "真空即春土、夏金、秋木、三冬逢火是真空",
    "凡遇旬空，命之再占",
    "卦有恍惚者，再占一卦，不可妄断",
]


CORPUS_REPO = "garychowcmu/daizhigev20"
CORPUS_PATH = "易藏/术数/增删卜易.txt"
RAW_URL = "https://raw.githubusercontent.com/%s/master/%s" % (
    CORPUS_REPO, urllib.parse.quote(CORPUS_PATH))
API_URL = "https://api.github.com/repos/%s/contents/%s" % (
    CORPUS_REPO, urllib.parse.quote(CORPUS_PATH))


def _get(url, headers=None, timeout=90):
    req = urllib.request.Request(url, headers=dict({"User-Agent": "liuyao-yingqi"}, **(headers or {})))
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


# 「落稿还缺」的判据清单——**每一项都要能指到代码里还缺的那个建模**，
# 指不到的项不该列（那是我们的期望，不是工具的缺口）。
# 分类只有两种，别混：
#   [未建模] = 本工具还没实现，能补
#   [供人判] = 建模也定不下来，要人看全盘（现在没有这一项——别为了对称硬加）
CASE_NEEDS = [
    ("世应关系（世爻与应爻的生克）", "未建模：需完整装卦与六亲定位"),
    ("动爻及其所化（进／退／回头生克）", "未建模：已有动静开关，未算所化"),
    ("元神与忌神是否上卦", "未建模：需六亲与卦宫"),
    ("月建日辰是否冲克世爻", "未建模：需先定位世爻"),
]

FRESH_MAX_DAYS = 30
FRESH_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".freshness.json")


def write_freshness(ubytes, usha, route):
    rec = dict(checkedAt=time.strftime("%Y-%m-%dT%H:%M:%S"),
               upstreamBytes=ubytes, upstreamSha256=usha, route=route)
    try:
        with open(FRESH_PATH, "w", encoding="utf-8") as f:
            json.dump(rec, f, ensure_ascii=False, indent=2)
        print("  已记 %s：%s 验新鲜，上游 %d B / %s…"
              % (os.path.basename(FRESH_PATH), rec["checkedAt"], ubytes, usha[:8]))
    except OSError as e:
        print("  **FAIL** 写新鲜度记录失败：%s（下次 selftest 会判「从未验过」）" % e)
    return None


def read_freshness():
    """返回 (age_days, rec) 或 (None, None)。

    **只用于「上次验新鲜在几天前」这类展示**。文件缺失、损坏、字段不全，一律返回 (None, None)——
    因为展示层不该因为一个坏文件而崩。

    但**判 3（登记损坏）不能靠这个返回值**：它把「不存在」和「坏了」压成了同一个 None，
    而这两件的处理方式不同（不存在＝新建，坏了＝查为什么坏的）。
    所以另有一个 freshness_state() 专门回答这件事，只用于判退出码。
    """
    try:
        with open(FRESH_PATH, encoding="utf-8") as f:
            rec = json.load(f)
        t = time.mktime(time.strptime(rec["checkedAt"], "%Y-%m-%dT%H:%M:%S"))
        return (time.time() - t) / 86400.0, rec
    except Exception:  # noqa: BLE001
        return None, None


def freshness_state():
    """回答「本地登记处于什么状态」，三态分开，不许压成一个：

        "absent"  —— 文件不存在（正常：新建即可）
        "broken"  —— 文件存在但读不出/字段不全（**仓库状态问题，要人查**）
        "ok"      —— 可读且字段齐
    """
    if not os.path.exists(FRESH_PATH):
        return "absent", None
    try:
        with open(FRESH_PATH, encoding="utf-8") as f:
            rec = json.load(f)
        need = ("checkedAt", "upstreamBytes", "upstreamSha256", "route")
        if any(k not in rec for k in need):
            return "broken", "缺字段：%s" % ",".join(k for k in need if k not in rec)
        time.strptime(rec["checkedAt"], "%Y-%m-%dT%H:%M:%S")
        return "ok", rec
    except Exception as e:  # noqa: BLE001
        return "broken", "%s: %s" % (type(e).__name__, e)


def check_upstream():
    """验新鲜：我登记的指纹 vs **今天的上游**。这一步必须联网，所以单独一个开关。

    为什么不并进 selftest：混在一起会有两种坏结局——离线环境跑不了（于是没人跑），
    或者为了跑得动把它降级成「网络失败就跳过」（于是新鲜度永远没人验）。
    判据要能独立降级，不能拖累离线那一半。

    退出码：0 一致；1 上游变了（要重登记＋重核引文）；2 通道不通（重试即可，**不说明任何事实**）；
            3 本地登记存在但读不出/字段不全（**仓库状态问题，要人查**）。
            文件不存在不算错——那是首次运行，验完会新建。

    走 raw 优先，API 兜底：2026-11-30 实测同一时刻 raw 1 秒拿到 415 KB，API 回 403 限流。
    **别用 API 元数据验新鲜，它有时限的墙。**
    """
    # 先判登记状态：坏了就别急着覆盖它——**覆盖会把「它为什么坏」一起抹掉**。
    # 2026-11-30 同事实测：注释里写了 3，代码里没有——注释承诺了一个不存在的码。
    # 补实现时顺带把「不存在」和「坏了」分开：前者是首次运行，后者才要人查。
    state, detail = freshness_state()
    if state == "broken":
        print("[REGISTER-BROKEN] 本地登记 .freshness.json 存在但读不出：%s" % detail)
        print("  **这不是「上游变了」，也不是「没验成」**——是工具/仓库状态问题，要人查。")
        print("  先看这个文件到底写了什么；确认无用再删，**不要直接覆盖**（覆盖会抹掉原因）。")
        print("  退出码 3 = 本地登记损坏（与 1=上游变、2=通道不通 分开）")
        return 3
    routes = [("raw.githubusercontent.com", RAW_URL, {}),
              ("api contents", API_URL, {"Accept": "application/vnd.github.raw"})]
    raw, used, errs = None, None, []
    for name, url, hdr in routes:
        try:
            raw = _get(url, hdr)
            used = name
            break
        except Exception as e:  # noqa: BLE001
            errs.append("%s: %s" % (name, type(e).__name__))
    if raw is None:
        print("[UNVERIFIED] 取不到上游（%s）——**不是「没变」**，是这次没验成" % "；".join(errs))
        print("  上游地址：%s" % RAW_URL)
        # **三种「验不了」必须分开**，否则同一条命令今天 2、明天 1，读的人无从判断：
        #   2 = 通道不通（网络/限流）——重试即可，不说明任何事实
        #   1 = 上游真变了——要重新登记并重核引文
        #   3 = 本地登记损坏——已在上面的 freshness_state() 判过并早退，此处不会走到
        #       （原注释写「登记缺失」，但文件缺失是可自动重建的正常情形，不是错。已改准。）
        # 2026-11-30 实测：同一条命令先 exit=1、几分钟后 exit=0，而当时未区分通道失败。
        print("  退出码 2 = 通道不通（**重试即可，不说明副本过期**）")
        return 2
    ubytes, usha = len(raw), hashlib.sha256(raw).hexdigest().upper()
    same = (ubytes == EXPECT["bytes"] and usha == EXPECT["sha256"])
    print("验新鲜（走 %s）：上游 %d B / %s…" % (used, ubytes, usha[:8]))
    print("            本地登记 %d B / %s…" % (EXPECT["bytes"], EXPECT["sha256"][:8]))
    if same:
        print("[FRESH] 上游与本地登记一致——副本没过期")
        write_freshness(ubytes, usha, used)
        return 0
    print("[STALE] 副本已过期或上游已变更")
    print("  处理：核对上游新版本 → 重新登记 EXPECT（bytes/chars/sha256）→ 再跑 selftest")
    print("  **不许只改本地文件了事**：改一个字节，它就不再是上游那一版，4b 退回 4a")
    print("  顺序还要多一步、不许省：若重登记后**引文**变红（上游改文），先写清")
    print("    「原文改了哪一处、改前改后各是什么、对本门取法有无影响」——写不出来就不许改引文。")
    print("    改登记 = 承认「上游变了」；改引文 = 主张「新原文支持旧结论」，后者要证据。")
    write_freshness(ubytes, usha, used)
    return 1


# 5 条用例提成模块级常量——**为了别人能复算**。
# 写在函数体里只有作者能算，那就不是口径，是签名（2026-11-30 同事指出）。
CASES = [
    {"use": "亥", "state": "世空元动", "kw": {"yuan": "亥"}, "expect": "亥",
     "cite": "如甲辰旬，占求财，得困之坎，主亥日得财"},
    {"use": "子", "state": "静", "kw": {}, "expect": "子",
     "cite": "静而逢值逢冲：如主事爻临子水不动，后逢子日午日而应之"},
    {"use": "午", "state": "入墓", "kw": {}, "expect": "辰",
     "cite": "入三墓俱喜冲开：如主事爻临午火，假使火墓于戌，后逢辰日则应之"},
    {"use": "辰", "state": "入墓", "kw": {}, "expect": "再占", "cite": None},
    {"use": "午", "state": "旬空", "kw": {"day": "甲辰"}, "expect": "再占", "cite": None},
    # 口径哨兵（2026-11-30 同事指出后补）：
    # 「kw 按 key 码点升序拼 k=v」这条规则，原来一条用例都执行不到——所有 kw 最多一个键，
    # 于是 `;` 这个分隔符换成空格、逗号、或干脆不分隔，**哈希完全一样**。
    # 一个不能被执行的口径规则 ≠ 已对齐，它是**空格**，会在最需要它的那天被各自填成想要的样子。
    # 这条用例的唯一职责就是让多 kw 的拼接真的跑一遍。
    # 语义上也成立：世空元动这一档取「元神地支日」，与日支无关——传 day 进去正好钉住「它不影响该档」。
    {"use": "午", "state": "世空元动", "kw": {"day": "甲辰", "yuan": "亥"}, "expect": "亥",
     "cite": None},
]


def canonical():
    """断言侧的 canonical 串。**口径写死在这里，别人照这段复算**：

    行序：先 QUOTES（**按本文件里的出现顺序**，不排序），再 CASES（按列表顺序，共 6 条）。
    引文一行一条，原样。
    用例一行一条：`用神|档|kw|期望`，kw 按 key 的码点升序拼 `k=v`，无 kw 写 `-`。
    全部以 \\n 连接，末尾再加一个 \\n，UTF-8 编码。
    cite 不进 canonical（它要么是 QUOTES 里已有的，要么为 None），避免同一句被算两次。
    """
    lines = list(QUOTES)
    for c in CASES:
        kw = ";".join("%s=%s" % (k, c["kw"][k]) for k in sorted(c["kw"])) or "-"
        lines.append("%s|%s|%s|%s" % (c["use"], c["state"], kw, c["expect"]))
    return "\n".join(lines) + "\n"


# 月建 -> 当旺五行（四时旺相章，只取原文明确的三档：旺 / 次旺 / 相 / 其余休囚）
YUE_WANG = {
    "寅": "木", "卯": "木",           # 正二月木旺、火相
    "辰": "土", "巳": "火", "午": "火",
    "未": "土", "申": "金", "酉": "金",
    "戌": "土", "亥": "水", "子": "水", "丑": "土",
}
SHENG_WX = {"木": "火", "火": "土", "土": "金", "金": "水", "水": "木"}


WANGSHUAI_CASES = [
    # (用神, 月建, 日辰, 动/静, 空, 合, 期望档, 期望日冲效果片段, 原文依据)
    ("寅", "寅", None, "静", False, False, "旺", None,
     "正月寅为月建，寅木旺，卯木次之"),
    ("午", "寅", None, "静", False, False, "相", None,
     "正二月木为旺、火为相"),
    ("申", "寅", None, "静", False, False, "休囚", None,
     "其余金火土作休囚"),
    ("子", "子", "午", "静", False, False, "旺", "暗动",
     "冲旺相之静爻，既为暗动，愈得其力"),
    ("午", "亥", "子", "静", False, False, "休囚", "日破",
     "冲衰弱之静爻为日破，愈加无用"),
    ("午", "亥", "子", "静", True, False, "休囚", "冲空则实",
     "爻遇旬空，日辰冲起而有用，谓之冲空则实"),
]


def wangshuai(use, month, day=None, state="静", kong=False, he=False):
    """旺衰判定（四时旺相章 + 日辰章）。**只落原文明写的档，不自行细分。**

    原文只分三档：旺（当月五行及其次旺）、相（生旺者）、**其余一律作休囚**。
    它没有分「死 / 囚」两级，本函数也不分——细分是推测，不是原文。
    """
    if use not in ZHI or month not in ZHI:
        return None, "地支不认：use=%r month=%r" % (use, month)
    uwx, mwx = WX[use], YUE_WANG[month]
    if uwx == mwx:
        level, why = "旺", "用神五行 %s 与月建 %s 同，当令" % (uwx, month)
    elif SHENG_WX[mwx] == uwx:
        level, why = "相", "月建 %s 旺 %s，%s 为相（旺者生之）" % (month, mwx, uwx)
    elif SHENG_WX[uwx] == mwx:
        level, why = "休", "用神 %s 生月建 %s，泄气" % (uwx, mwx)
    else:
        level, why = "休囚", "用神 %s 既非当令亦非旺者所生" % uwx

    extra = []
    if day and day in ZHI:
        dwx = WX[day]
        if dwx == uwx:
            extra.append("临日辰（%s 日同五行）：日辰四时俱旺，愈旺" % day)
            level = "旺" if level in ("旺", "相") else "有力"
        if CHONG[use] == day:
            if kong:
                extra.append("日冲旬空之爻 → **冲空则实**（冲起而有用）")
            elif he:
                extra.append("日冲合住之爻 → **冲合则散**（冲开）")
            elif state == "静":
                if level in ("旺", "相", "有力"):
                    extra.append("日冲旺相静爻 → **暗动**（愈得其力）")
                else:
                    extra.append("日冲衰弱静爻 → **日破**（愈加无用）")
            else:
                extra.append("用神发动，日冲不作暗动/日破论（原文只论静爻）")
    return dict(level=level, why=why, extra=extra), None


def roundtrip_error():
    """往返校验：把 canonical() 解析回来，必须还原出同一份 QUOTES 与 CASES。

    这一条抓的是**生成误差**里能被抓的那一半——行数、顺序、分隔符、字段数。
    不需要第二个实现：**错的编码还原不回来**。
    抓不到的那一半：自己和自己一致的错（比如两边约定都写错成同一个样子），那只能靠外部裁判。
    """
    # 字节级断言：结构往返看不见不可见字节（末尾换行就是这么丢的）。
    # 2026-11-30 同事补并复现过：砍掉末尾那一个 \n，只跑结构比较照样返回 None，
    # 因为按 \n 切行，带不带末尾换行切出来是同一份结构。**只有字节看得见它。**
    c = canonical()
    if not c.endswith(chr(10)):
        return "末尾缺换行（切行看不见它，字节看得见）"
    if c.count(chr(10)) != len(QUOTES) + len(CASES):
        return "换行数 %d ≠ 行数 %d（末尾那个也算）" % (c.count(chr(10)), len(QUOTES) + len(CASES))
    for line in c.split(chr(10))[:-1]:
        if "|" in line and line.count("|") != 3:
            return "用例行必须四段（用神|档|kw|期望）：%r" % line

    lines = c.split(chr(10))
    if lines and lines[-1] == "":
        lines = lines[:-1]
    want = len(QUOTES) + len(CASES)
    if len(lines) != want:
        return "行数 %d，应为 %d" % (len(lines), want)
    for i, q in enumerate(QUOTES):
        if lines[i] != q:
            return "第 %d 行引文不符" % (i + 1)
    for j, c in enumerate(CASES):
        line = lines[len(QUOTES) + j]
        parts = line.split("|")
        if len(parts) != 4:
            return "用例行字段数 %d≠4：%r" % (len(parts), line)
        if (parts[0], parts[1], parts[3]) != (c["use"], c["state"], c["expect"]):
            return "用例行内容不符：%r" % line
        kw = {} if parts[2] == "-" else dict(x.split("=", 1) for x in parts[2].split(";"))
        if kw != c["kw"]:
            return "用例 kw 还原不符：%r → %r，原为 %r" % (parts[2], kw, c["kw"])
    return None


def assertion_fingerprint():
    """断言侧 SHA256（大写）。口径不成立时 **fail closed**：拒绝出数并说明原因。

    口径不成立时给一个数，比不给更坏——它会被当成可对账的凭证。
    """
    if len(QUOTES) != 11:
        return None, "QUOTES 条数=%d，应为 11 —— 口径不成立，拒绝出 hash" % len(QUOTES)
    if len(CASES) != 6:
        return None, "CASES 条数=%d，应为 6 —— 口径不成立，拒绝出 hash" % len(CASES)
    for k in ("bytes", "chars", "sha256"):
        if k not in EXPECT:
            return None, "EXPECT 缺字段 %s —— 口径不成立，拒绝出 hash" % k
    rt = roundtrip_error()
    if rt:
        return None, "往返校验失败（%s）—— 口径不成立，拒绝出 hash" % rt
    return hashlib.sha256(canonical().encode("utf-8")).hexdigest().upper(), None


def load_judge(corpus):
    """裁判只有一份：原文全文。**没有原文就明说没核**，不再用摘录顶替。

    为什么删掉摘录：全文到了之后，摘录就成了同一个引文的**第二处定义**——
    两处并存，改一处漏一处的老毛病必然重演。
    """
    if not corpus:
        return None, "未给 --corpus：本次没有裁判，引文无从校验", None
    try:
        with open(corpus, "rb") as f:
            raw = f.read()
    except OSError as e:
        return None, "读不到 --corpus 指定文件：%s" % e, None
    txt = raw.decode("utf-8", "replace")
    sha = hashlib.sha256(raw).hexdigest().upper()
    fp = dict(bytes=len(raw), chars=len(txt), sha256=sha)
    drift = []
    if fp["bytes"] != EXPECT["bytes"]:
        drift.append("字节 %d≠%d" % (fp["bytes"], EXPECT["bytes"]))
    if fp["chars"] != EXPECT["chars"]:
        drift.append("字数 %d≠%d" % (fp["chars"], EXPECT["chars"]))
    if sha != EXPECT["sha256"]:
        drift.append("SHA256 %s…≠%s…" % (sha[:8], EXPECT["sha256"][:8]))
    if drift:
        return txt, "原文全文，但**指纹不符**（%s）——可能是副本被改，或上游换了版本" % "；".join(drift), "drift"
    return txt, "原文全文（指纹相符 %s…/%d B）" % (sha[:8], fp["bytes"]), "4b"


def run_selftest(corpus=None):
    """三条来自原书的算例 + 两条边界；**每条引文都要能在裁判文件里搜到**。

    期望值手写，不从被测函数算出来；引文也不许只写在注释里。
    """
    # 完整性先于任何内容检查。
    # 2026-11-30 同事实测：canonical 坏掉时 --selftest 仍 exit=0，因为
    # assertion_fingerprint() 原来只在 --fingerprint 分支被调用。
    # **判据挂在某个分支上，而那个分支的触发条件是「有人想算指纹」——平时没人算，所以平时它不存在。**
    _h, _err = assertion_fingerprint()
    if _err:
        print("== selftest 0：口径完整性 ==")
        print("  **FAIL** %s" % _err)
        return 1
    print("== selftest 0：口径完整性（统一闸已过） ==")
    print("  canonical 完整性通过（往返 + 字节断言），断言侧 SHA256 = %s" % _h)

    judge, judge_why, level = load_judge(corpus)
    bad = 0
    print("== selftest ①：裁判 = %s ==" % judge_why)
    if judge is None:
        # 没有裁判 ≠ 通过。明说没核，并按二元契约给非零。
        print("[UNVERIFIED] 引文未核（无原文）——用 --corpus <增删卜易.txt> 才能核")
        return 1
    # 新鲜度：指纹能答「有没有被改」，答不了「这个答案是多久以前的」。
    _age, _rec = read_freshness()
    if _age is None:
        bad += 1
        print("  **FAIL** 新鲜度：从未验过 —— 这轮的 4b 只证明「副本内部一致」，"
              "不证明「与今天上游一致」；跑 --check-upstream 登记")
    elif _age > FRESH_MAX_DAYS:
        bad += 1
        print("  新鲜度：%s 验过（距今 %.0f 天）" % (_rec["checkedAt"], _age))
        print("  [STALE-CHECK] 上次验新鲜在 %.0f 天前（阈值 %d）—— 这轮 4b 说的是"
              "「副本内部一致」，不是「与今天上游一致」" % (_age, FRESH_MAX_DAYS))
    else:
        print("  新鲜度：%s 验过（距今 %.1f 天）" % (_rec["checkedAt"], _age))

    lvl = {"4b": "4b（原文全文，指纹相符，我改不了）",
           "drift": "4b-副本漂移（指纹不符：可能是副本被改，或上游换版）——不许当 4b 用"}[level]
    print("  裁判等级：%s" % lvl)
    if level == "drift":
        # 指纹不符本身就是一条判据：判不了「这是不是上游那一版」，就不许给绿。
        bad += 1
        print("  **FAIL** 裁判指纹不符：本次结果不许当 4b 用（换正确副本，或确认上游已变更后更新 EXPECT）")
    for q in QUOTES:
        ok = q in judge
        bad += 0 if ok else 1
        print("  引文在裁判里：%s  %s" % (q[:26] + ("…" if len(q) > 26 else ""),
                                       "PASS" if ok else "**FAIL**"))

    cases = CASES   # 模块级常量，别人 import 得到才能复算 canonical
    print("\n== selftest ②：取法卡可执行（5 条）==")
    for c in cases:
        args, kw, exp_main, cite = (c["use"], c["state"]), c["kw"], c["expect"], c["cite"]
        main_day, extra, basis = yingqi(*args, **kw)
        ok = (main_day == exp_main)
        bad += 0 if ok else 1
        print("  用神%s/%s → 主取=%s 备=%s  %s"
              % (args[0], args[1], main_day, extra, "PASS" if ok else "**FAIL**"))
        print("      期望主取=%s；依据：%s" % (exp_main, basis))
        if cite:
            # 这条案例的依据必须能在裁判里找到，否则「依据」二字是空的
            cok = cite in judge
            bad += 0 if cok else 1
            print("      依据引文在裁判里：%s" % ("PASS" if cok else "**FAIL**"))
    print("\n== selftest ④：旺衰（四时旺相 + 日辰章，6 条）==")
    for (u, m, d, st, kg, hh, exp_lv, exp_eff, why) in WANGSHUAI_CASES:
        res, err = wangshuai(u, m, d, st, kg, hh)
        if err:
            bad += 1
            print("  用神%s/月建%s → **FAIL** %s" % (u, m, err))
            continue
        ok_lv = (res["level"] == exp_lv)
        ok_eff = True if exp_eff is None else any(exp_eff in e for e in res["extra"])
        ok = ok_lv and ok_eff
        bad += 0 if ok else 1
        print("  用神%s/月建%s/日%s → 档=%s 冲=%s  %s"
              % (u, m, d or "-", res["level"],
                 "/".join(res["extra"]) or "-", "PASS" if ok else "**FAIL**"))
        print("      期望 %s%s；原文：%s"
              % (exp_lv, ("＋" + exp_eff) if exp_eff else "", why))

    print("\n  --- %d 条引文 + %d 条用例，%s ---"
          % (len(QUOTES), len(cases), "全部符合期望" if not bad else "%d 处不符" % bad))
    return 1 if bad else 0


def run_case(use, month, day_gz, state, yuan, kong_flag, he_flag):
    """一条命令走「旬空 → 旺衰 → 应期 → 能不能落稿」。

    **它只判到「能不能落稿」，不替你写那一句成不成。** 成不成要世应关系、
    动爻与元神忌神的生克——那几样本函数不收，就在末尾列成「还缺什么」。
    列出来就是答案：**缺项没齐，落稿就是猜。**

    出处：`04-起卦到落稿-工序单` 第四到第七步。
    """
    missing = []

    print("== 第一步：旬空 ==")
    if day_gz:
        kk = xun_kong(day_gz)
        if kk is None:
            print("  日干支不在六十甲子内：%s" % day_gz)
            missing.append("日干支须为六十甲子之一")
        else:
            hit = "**用神落空**" if use in kk else "用神不空"
            print("  %s 属 %s 空 → %s" % (day_gz, "/".join(kk), hit))
    else:
        print("  未给日干支 → 空亡判不了（不猜）")
        missing.append("日干支（--day 甲辰）")

    print("")
    print("== 第二步：旺衰 ==")
    res, err = wangshuai(use, month, None, state if state in ("静", "动") else "静",
                         kong_flag, he_flag)
    if err:
        print("  [FAIL] %s" % err)
        return 1
    print("  用神 %s｜月建 %s → %s —— %s" % (use, month, res["level"], res["why"]))
    for e in res["extra"]:
        print("    · %s" % e)

    print("")
    print("== 第三步：应期 ==")
    main_zhi, alt, why = yingqi(use, state, yuan=yuan, day=day_gz)
    if main_zhi == "再占":
        print("  [再占] %s" % why)
        print("  这一档判不了 → 本门规矩：命之再占，不许硬断。")
        return 0
    print("  主取：%s 日" % main_zhi)
    if alt:
        print("  备取：%s" % "、".join("%s 日" % a for a in alt if a))
    print("  依据：%s" % why)

    print("")
    print("== 第四步：能不能落稿 ==")
    print("  本函数给的：日级应期、旺衰档、空亡判定。")
    print("  **落稿还缺（缺一不许写那一句成不成）**：")
    for i, (n, kind) in enumerate(CASE_NEEDS, 1):
        print("    %d. %s  [%s]" % (i, n, kind))
    if missing:
        print("  另：%s" % "、".join(missing))
    # **不要手写「四项」**：数目由列表长度算。手写的数目会在列表变长后继续撒谎
    # （AGENTS.md「改了内容，必须回头改那句话」：数目由脚本生成，手写的会过期）。
    print("  → %d 项齐了才能写「成／不成」；齐不了就写「判不了，再占一卦」。"
          % len(CASE_NEEDS))
    _nm = sum(1 for _t, _tag in CASE_NEEDS if _tag.startswith("未建模"))
    print("  注：上面标「未建模」的 %d 项**不是本门要求人判的**，是本工具还没建模——" % _nm)
    print("      能补，补完这一栏会缩短。写成「必须人判」会把可做的事推给人。")
    return 0


def main(argv):
    # 统一闸：**所有入口先过完整性检查**。
    # 2026-11-30 我上一版只在 --selftest 里装了它——一边说「每个入口都先过同一道闸」，
    # 一边只做了一个。判据挂在某个分支上、而那个分支平时没人走，它就等于不存在。
    _h0, _e0 = assertion_fingerprint()
    if _e0:
        print("[FAIL] 口径完整性未通过：%s" % _e0)
        print("  （--fingerprint / --selftest / --check-upstream 三个入口都在这里被拦下）")
        return 1

    if "--case" in argv:
        opt = {}
        for i2, a2 in enumerate(argv):
            if a2.startswith("--") and i2 + 1 < len(argv):
                opt[a2[2:]] = argv[i2 + 1]
        use_c, month_c = opt.get("use"), opt.get("month")
        if not use_c or not month_c:
            print("用法：--case --use 午 --month 巳 [--day 甲辰] [--state 静|动] [--yuan 寅] [--kong] [--he]")
            return 1
        return run_case(use_c, month_c, opt.get("day"), opt.get("state", "静"),
                        opt.get("yuan"), "--kong" in argv, "--he" in argv)

    if "--wangshuai" in argv:
        opt = {}
        for i2, a2 in enumerate(argv):
            if a2.startswith("--") and i2 + 1 < len(argv):
                opt[a2[2:]] = argv[i2 + 1]
        use, month = opt.get("use"), opt.get("month")
        if not use or not month:
            print("用法：--wangshuai --use 午 --month 巳 [--day 子] [--state 静|动] [--kong] [--he]")
            return 1
        res, err = wangshuai(use, month, opt.get("day"),
                             opt.get("state", "静"),
                             "--kong" in argv, "--he" in argv)
        if err:
            print("[FAIL] %s" % err)
            return 1
        print("用神=%s  月建=%s  日辰=%s" % (use, month, opt.get("day") or "未给"))
        print("旺衰：%s —— %s" % (res["level"], res["why"]))
        for e2 in res["extra"]:
            print("  · %s" % e2)
        print("边界：本函数只落四时旺相章与日辰章的明文；元神能否生（衰旺章五能生/六不能生）另判。")
        return 0

    if "--fingerprint" in argv:
        # --dump：把 canonical 的**字节**写出去，人不参与拼接。
        # 理由（同事 2026-11-30 亲自踩到）：显示用的串与哈希用的串一旦不同源，
        # 人照着显示抄会算出另一个值，还以为自己在核。**所以不给「可抄的串」，只给字节。**
        dump = None
        for i, a in enumerate(argv):
            if a == "--dump" and i + 1 < len(argv):
                dump = argv[i + 1]
        if dump:
            blob = canonical().encode("utf-8")
            try:
                with open(dump, "wb") as f:
                    f.write(blob)
            except OSError as e:
                print("[FAIL] 写 %s 失败：%s" % (dump, e))
                return 1
            print("已写出 canonical 字节：%s（%d B，%d 行）"
                  % (dump, len(blob), canonical().count(chr(10))))
            print("  复核：sha256sum '%s'  应等于下面的值（文件已含末尾换行，别再自己加）" % dump)
        h, err = assertion_fingerprint()
        if err:
            print("[FAIL] %s" % err)
            return 1
        print("断言侧 SHA256 = %s" % h)
        print("  口径：QUOTES(11，文件出现顺序) + CASES(6，列表顺序)；"
              "用例行格式 用神|档|kw|期望；\\n 连接；末尾再一个 \\n；UTF-8")
        print("  canonical 行数 = %d" % canonical().count(chr(10)))
        _rt = roundtrip_error()
        print("  往返校验：%s" % ("通过（解析回来与 QUOTES/CASES 逐项相同）" if _rt is None
                                 else "**失败** %s" % _rt))
        return 0
    if "--check-upstream" in argv:
        return check_upstream()
    if "--selftest" in argv:
        corpus = None
        for i, a in enumerate(argv):
            if a == "--corpus" and i + 1 < len(argv):
                corpus = argv[i + 1]
        return run_selftest(corpus)
    opt = {}
    i = 0
    while i < len(argv):
        a = argv[i]
        if a.startswith("--") and i + 1 < len(argv):
            opt[a[2:]] = argv[i + 1]
            i += 2
        else:
            i += 1
    use, state = opt.get("use"), opt.get("state")
    if not use or not state:
        print("缺参数。用法：--use 午 --state 入墓 [--yuan 亥] [--day 甲辰]")
        return 1
    main_day, extra, basis = yingqi(use, state, opt.get("yuan"), opt.get("day"))
    print("用神=%s  档=%s" % (use, state))
    print("依据：%s" % basis)
    if main_day == "再占":
        print("结论：**须再占**（不是判不了，是这一档缺据——写明缺在哪一环）")
        return 0
    print("主取：%s 日／%s 月（单位由事之远近定：近事日、远事年月）" % (main_day, main_day))
    if extra:
        print("备取：%s" % "、".join("%s 日／月" % e for e in extra))
    print("边界：本工具只做「档→日期」，**判档错误不在本工具的责任范围**；"
          "到期日必须带失效条件。")
    return 0


if __name__ == "__main__":
    # 统一出口打信标：**任何**返回路径都留痕，包括 --check-upstream 这类早退。
    # 2026-11-30：三处 [DONE] 都写在 selftest 里，于是 --check-upstream 跑完没有收尾标记，
    # 「跑完了」和「跑到一半被杀」在输出末尾长得一样。
    _code = main(sys.argv[1:])
    print("[DONE] liuyao-yingqi 正常结束（exit=%d；这一行不在，就是没跑完）" % _code)
    sys.exit(_code)
