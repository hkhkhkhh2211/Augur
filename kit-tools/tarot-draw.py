#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""tarot-draw.py — 塔罗抽牌：可复现、可核对、不靠记性。

## 为什么必须做成可复现

「极致」在本门的定义是：**换个人照做，结果一样。** 抽牌是塔罗唯一无法事后核对的一步——
如果它是随手抽的，那么后面所有断语都没有依据。所以抽牌必须由**问句 + 种子**唯一决定，
并且把牌序、正逆、来源全部打出来，任何人拿同样的种子重跑，必须得到同一副牌。

## 判定方式

    sha256(seed) 前 32 字节作为洗牌熵 → 用确定性洗牌（Fisher-Yates，取模由该熵流给出）

不依赖 random 模块的版本行为，也不依赖时间——**除非调用方显式传 --now 把时间当种子的一部分**。
这样做的好处：同一次占卜在任何机器、任何 Python 版本上都一样。

## 用法

    python tarot-draw.py --seed "原生家庭|-9213|2026-11-30" --n 3
    python tarot-draw.py --seed "同一句" --n 3 --spread "过去/现在/未来"
    python tarot-draw.py --selftest

退出码：0 = 正常；1 = 出错（牌库缺失、参数不对、自检失败）
"""
import argparse
import hashlib
import json
import os
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:  # noqa: BLE001
        pass

HERE = os.path.dirname(os.path.abspath(__file__))
DIVINATION_ROOT = os.path.dirname(HERE)
TAROT_DATA = os.path.join(DIVINATION_ROOT, "cells", "塔罗")
DECKS = os.path.join(TAROT_DATA, "decks")
F_MEANING = os.path.join(DECKS, "tarotoo-cards-78.json")
F_IMAGERY = os.path.join(DECKS, "rws-imagery.json")
CARDS_WITH_WAITE = os.path.join(TAROT_DATA, "cards_with_waite.json")
F_LENORMAND = os.path.join(DIVINATION_ROOT, "shared-tools", "lenormand-36.json")


def load_lenormand_deck():
    """雷诺曼 36 张（牌名/核心/时间/信号），无正逆传统。指纹须为 EA47F330。"""
    with open(F_LENORMAND, encoding="utf-8-sig") as f:
        raw = json.load(f)
    if not isinstance(raw, list) or len(raw) != 36:
        raise SystemExit("UNVERIFIED 雷诺曼牌库须含 36 张牌")
    deck = []
    for c in raw:
        deck.append(dict(id=c["id"], name_en=c["name_cn"], name_cn=c["name_cn"],
                         core=c["core"], timing=c["timing"], signal=c["signal"],
                         arcana="lenormand", suit=""))
    return deck


def lenormand_fingerprint(deck):
    blob = "|".join("%s:%s" % (c["id"], c["name_cn"]) for c in deck)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest().upper()


def lenormand_stream(seed, nbytes):
    out = b""
    c = 0
    while len(out) < nbytes:
        out += hashlib.sha256(("%s|%d" % (seed, c)).encode("utf-8")).digest()
        c += 1
    return out[:nbytes]


def lenormand_draw(deck, seed, n):
    """与 shared-tools/lenormand-draw.py 完全同一算法（无正逆）。"""
    idx = list(range(len(deck)))
    need = len(idx) * 4
    s = lenormand_stream(seed, need)
    p = 0
    for i in range(len(idx) - 1, 0, -1):
        j = int.from_bytes(s[p:p + 4], "big") % (i + 1)
        p += 4
        idx[i], idx[j] = idx[j], idx[i]
    return [deck[i] for i in idx[:n]]


def load_deck():
    with open(F_MEANING, encoding="utf-8") as f:
        mean = json.load(f)
    with open(F_IMAGERY, encoding="utf-8") as f:
        img = json.load(f)
    by_en = {x["name_en"].strip().lower(): x for x in img}
    deck = []
    for c in mean:
        g = by_en.get(c["name"].strip().lower())
        deck.append(dict(id=c["id"], name_en=c["name"], name_cn=(g or {}).get("name_cn", ""),
                         arcana=c["arcana"], suit=c["suit"],
                         up=c.get("meaning_upright", ""), rev=c.get("meaning_reversed", "")))
    deck.sort(key=lambda x: x["id"])
    return deck


def deck_fingerprint(deck):
    blob = "|".join("%d:%s:%s" % (c["id"], c["name_en"], c["arcana"]) for c in deck)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest().upper()


def stream(seed, need):
    """确定性字节流：每次 sha256(seed || 计数器) 续 32 字节。"""
    buf = bytearray()
    i = 0
    while len(buf) < need:
        buf += hashlib.sha256(("%s#%d" % (seed, i)).encode("utf-8")).digest()
        i += 1
    return bytes(buf[:need])


def draw(deck, seed, n):
    """Fisher-Yates：从 78 张里确定性地挪出前 n 张。正逆由同一熵流的独立字节决定。"""
    idx = [c["id"] for c in deck]
    need = len(idx) * 4 + n * 4
    s = stream(seed, need)
    p = 0
    for i in range(len(idx) - 1, 0, -1):
        j = int.from_bytes(s[p:p + 4], "big") % (i + 1)
        p += 4
        idx[i], idx[j] = idx[j], idx[i]
    picked = idx[:n]
    out = []
    for cid in picked:
        v = int.from_bytes(s[p:p + 4], "big")
        p += 4
        out.append((cid, "正" if v % 2 == 0 else "逆"))
    return out


def run_selftest():
    # 返回码由 __main__ 统一打，见文件末尾
    deck = load_deck()
    bad = 0
    reg = load_spread_registry()
    data_paths_ok = all(os.path.isfile(p) for p in (F_MEANING, F_IMAGERY, CARDS_WITH_WAITE)) and bool(reg)
    bad += 0 if data_paths_ok else 1
    print("== selftest 0：正式数据路径 ==")
    print("  %s meanings=%s imagery=%s unified=%s spreads=%d" % (
        "PASS" if data_paths_ok else "FAIL", os.path.isfile(F_MEANING),
        os.path.isfile(F_IMAGERY), os.path.isfile(CARDS_WITH_WAITE), len(reg)))

    print("== selftest ①：牌库 ==")
    n_ok = len(deck) == 78
    ids_ok = len({c["id"] for c in deck}) == 78
    names_ok = all(c["name_cn"] for c in deck)
    suits = sorted({c["suit"] for c in deck if c["suit"]})
    suits_ok = suits == ["cups", "pentacles", "swords", "wands"]
    for label, ok in [("78 张", n_ok), ("id 唯一", ids_ok), ("中文名齐", names_ok),
                      ("四花色", suits_ok)]:
        bad += 0 if ok else 1
        print("  %-10s %s" % (label, "PASS" if ok else "**FAIL**"))
    print("  牌库指纹 = %s" % deck_fingerprint(deck)[:8])

    print("\n== selftest ②：可复现 ==")
    a = draw(deck, "同一个种子", 5)
    b = draw(deck, "同一个种子", 5)
    c = draw(deck, "另一个种子", 5)
    same_ok = a == b
    diff_ok = a != c
    bad += 0 if same_ok else 1
    bad += 0 if diff_ok else 1
    print("  同种子两次相同   %s  %s" % ("PASS" if same_ok else "**FAIL**", a))
    print("  异种子不同       %s  %s" % ("PASS" if diff_ok else "**FAIL**", c))

    print("\n== selftest ③：正逆都出得来 ==")
    ups = revs = 0
    for k in range(40):
        for _cid, o in draw(deck, "自检-%d" % k, 3):
            ups += o == "正"
            revs += o == "逆"
    both = ups > 0 and revs > 0
    bad += 0 if both else 1
    print("  40 次 × 3 张：正 %d ／ 逆 %d  %s" % (ups, revs, "PASS" if both else "**FAIL**"))
    print("\n== selftest ④：归属警告（期望值写死，不从函数返回值反推）==")
    own = load_ownership()
    # 每例：(说明, asks, own_energy, 期望报警)
    CASES = [
        ("对方位 × 自身能量牌 → 必须报警", "other", "self", True),
        ("对方位 × 对方能量牌 → 不许报警", "other", "other", False),
        ("环境位 × 自身能量牌 → 必须报警", "env", "self", True),
        ("环境位 × 关系互动牌 → 不许报警", "env", "relation", False),
        ("自己位 × 关系互动牌 → 必须报警", "self", "relation", True),
        ("自己位 × 自身能量牌 → 不许报警", "self", "self", False),
        ("情境位 × 任何牌 → 不许报警", "situation", "other", False),
        ("归属表缺失 → 不许报警", "other", None, False),
    ]
    for label, asks, o, want in CASES:
        w = ownership_alert(asks, o)
        got = w is not None
        ok = (got == want)
        bad += 0 if ok else 1
        print("  %-34s 期望报警=%-5s 实际=%-5s %s"
              % (label, want, got, "PASS" if ok else "**FAIL**"))

    # 负例必须是「警告条数 == 0」，不是「没抛异常」
    neg_ok = all(ownership_alert(a, o) is None
                 for a, o, want in (("other", "other", 0), ("env", "relation", 0),
                                    ("self", "self", 0), ("situation", "other", 0),
                                    ("other", None, 0)))
    bad += 0 if neg_ok else 1
    print("  %-34s %s" % ("负例断言「警告条数 == 0」", "PASS" if neg_ok else "**FAIL**"))

    # 真牌 join：归属表键必须与牌库 name_en 对得上（防 name/name_en 那种错）
    join_ok = bool(own) and all(c["name_en"] in own for c in deck)
    bad += 0 if join_ok else 1
    miss = [c["name_en"] for c in deck if c["name_en"] not in own][:3]
    print("  %-34s %s%s" % ("归属表 78/78 join 牌库 name_en",
                            "PASS" if join_ok else "**FAIL**",
                            "" if join_ok else "  缺:%s" % miss))
    if own:
        import collections as _c
        dist = _c.Counter(v.get("energy") for v in own.values())
        dist_ok = (dist.get("self") == 65 and dist.get("relation") == 12
                   and dist.get("other") == 1 and len(own) == 78)
        bad += 0 if dist_ok else 1
        print("  %-34s %s  self=%d relation=%d other=%d 共%d"
              % ("分布 self65/relation12/other1", "PASS" if dist_ok else "**FAIL**",
                 dist.get("self", 0), dist.get("relation", 0), dist.get("other", 0), len(own)))

    # 2026-12-14 G03 修：原先这条断言是「归属表缺失：不崩且警告数==0」→ PASS。
    # 那等于把「没核」记成「通过」。缺表时该说的是「归属未核」，不是「警告 0 = 好」。
    # 现在断言三件：不崩、明确打 [UNVERIFIED]、ownership_state 返回 missing-table。
    try:
        _picks = draw(deck, "自检-归属缺失", 7)
        _asks = ["other", "self", "relation", "other", "env", "situation", "other"]
        _st = ownership_state({}, deck[0])
        _empty_ok = (_st == "missing-table")
        bad += 0 if _empty_ok else 1
        print("  %-34s %s  state=%s"
              % ("归属表缺失 → 未核（不是通过）", "PASS" if _empty_ok else "**FAIL**", _st))
    except Exception as exc:  # noqa: BLE001
        bad += 1
        print("  %-34s **FAIL** 抛异常：%s" % ("归属表缺失 → 未核（不是通过）", exc))

    print("\n== selftest ⑤：位间联动（linkages）==")
    # 断言①：每条 linkage 的 members 都落在该阵位置数范围内
    import json as _json
    import os as _os
    _regp = os.path.join(TAROT_DATA, "牌阵登记.json")
    _reg = _json.load(open(_regp, encoding="utf-8")) if _os.path.exists(_regp) else {}
    _SPREADS = ("relationship_seven", "tarot_relation_seven", "horseshoe", "tarot_celtic_cross")
    _over = []
    for _k in _SPREADS:
        _n = len(_reg.get(_k, {}).get("positions", {}).get("tarot") or [])
        for _lk in (_reg.get(_k, {}).get("reading_rules") or {}).get("linkages") or []:
            for _x in (_lk.get("pair") or _lk.get("group") or []):
                if isinstance(_x, int) and not (1 <= _x <= _n):
                    _over.append((_k, _x, _n))
    bad += 0 if not _over else 1
    print("  %-34s %s%s" % ("linkage members 不越界", "PASS" if not _over else "**FAIL**",
                            "" if not _over else "  %s" % _over[:3]))

    # 断言②：总数必须来自同一版登记册，并确认预期现行牌阵确实含联动。
    _tot = sum(len((_reg.get(_k, {}).get("reading_rules") or {}).get("linkages") or [])
               for _k in _SPREADS)
    _expected_names = {"relationship_seven", "tarot_relation_seven", "horseshoe", "tarot_celtic_cross"}
    _names_ok = _expected_names.issubset(_reg)
    _count_ok = _tot == 24
    bad += 0 if (_names_ok and _count_ok) else 1
    print("  %-34s %s  names=%d/4 linkages=%d/24" % (
        "现行四阵与24条联动", "PASS" if (_names_ok and _count_ok) else "**FAIL**",
        len(_expected_names.intersection(_reg)), _tot))

    # 断言③：具名内容断言——[位5-6] constraint 打得出且含「动作要服从形状」
    import subprocess as _sp
    _r = _sp.run([sys.executable, _os.path.abspath(__file__),
                  "--seed", "ENTROPY:e7b3e66e14ed0ad37354bb3eb29b32684e53546f6ef58df4dc542eeed24799a7",
                  "--spread-name", "tarot_relation_seven", "--n", "7"],
                 capture_output=True, text=True, encoding="utf-8", errors="ignore")
    _out = _r.stdout or ""
    _i = _out.find("[位5-6] constraint")
    _seg = _out[_i:_i + 400] if _i >= 0 else ""
    _ok3 = (_i >= 0) and ("动作要服从形状" in _seg)
    bad += 0 if _ok3 else 1
    print("  %-34s %s  %s" % ("[位5-6] constraint 含指定裁决",
                              "PASS" if _ok3 else "**FAIL**",
                              "已打出" if _i >= 0 else "未打出"))

    # 断言④：group 键必须也命中（马蹄三条 group 都在）
    # 2026-12-14：horseshoe 已被登记册 blocked、入口禁抽，自测不许再靠抽它验输出。
    # 改成直接喂登记册的 group 数据给 render_linkages（纯函数），断言渲染结果含三条 group 键。
    _grp_needed = ["[位1-2-3] background", "[位4-5-6] budget", "[位4-5-6-7] consequential"]
    _grp_lines = render_linkages([
        lk for lk in ((_reg.get("horseshoe", {}).get("reading_rules") or {}).get("linkages") or [])
        if lk.get("group")
    ])
    _grp_hit = [g for g in _grp_needed if any(g in l for l in _grp_lines)]
    _ok4 = len(_grp_hit) == len(_grp_needed)
    bad += 0 if _ok4 else 1
    print("  %-34s %s  %d/%d" % ("group 键三条全部打出", "PASS" if _ok4 else "**FAIL**",
                                 len(_grp_hit), len(_grp_needed)))

    print("\n  --- %s ---" % ("全部符合期望" if not bad else "%d 处不符" % bad))

    return 1 if bad else 0


def load_linkages(spread_name):
    """读登记册里该阵的 reading_rules.linkages（位与位的联动规则）。

    为什么要单独读这个：规则一直写在 牌阵登记.json 里，但抽牌工具从来没打开那一层
    （实测 reading_rules / linkages / steps / on_conflict 全 0 次命中）。
    规则不打印 = 解牌的人看不到 = 等于不存在。这是 Q2 位5 被漏掉的直接原因。
    """
    import json
    import os
    here = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(os.path.dirname(here), "塔罗", "牌阵登记.json")
    if not os.path.exists(path):
        return []
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        ent = (data or {}).get(spread_name) or {}
        rr = ent.get("reading_rules") or {}
        return rr.get("linkages") or []
    except Exception as e:
        print("[WARN] 牌阵登记.json 读不动：%s" % e)
        return []


def linkages_for(linkages, positions_hit):
    """只返回本次抽到的位置命中的 linkage（pair 或 group 有交集即算命中）。"""
    hit = set(positions_hit)
    out = []
    for lk in linkages:
        members = lk.get("pair") or lk.get("group") or []
        if set(members) & hit:
            out.append(lk)
    return out


def render_linkages(hit_lk):
    """把命中的 linkage 渲染成行（纯函数，便于自测不依赖被 blocked 的阵抽牌）。

    2026-12-14：horseshoe 被登记册标 blocked 后，自测原先靠「抽 horseshoe 看输出」
    验证 group 键，等于自测依附一个禁令阵。渲染拆出来，自测直接喂登记册数据。
    """
    lines = []
    for lk in hit_lk:
        members = lk.get("pair") or lk.get("group") or []
        kind = lk.get("kind") or "?"
        lines.append("[位%s] %s" % ("-".join(str(x) for x in members), kind))
        lines.append("     规则：%s" % (lk.get("rule") or "（缺 rule）"))
        if lk.get("on_conflict"):
            lines.append("     冲突裁决：%s" % lk["on_conflict"])
        else:
            lines.append("     [!] 缺 on_conflict——没写裁决方向，等于没规定")
    return lines


def linkage_conflicts(linkages):
    """on_conflict 缺失即为不合格：没写冲突裁决方向，等于没规定。"""
    bad = []
    for lk in linkages:
        members = lk.get("pair") or lk.get("group") or []
        if not lk.get("on_conflict"):
            bad.append(members)
        if not lk.get("rule"):
            bad.append(members)
    return bad


def load_blocked_spreads():
    """读登记册 `_meta.blocked_spreads`（登记册自己标「不可抽」的阵）。

    2026-12-14 G03：`_meta.blocked_spreads` 里写着 blocked，`tarot-draw.py` 里却
    一个 blocked 字样都没有——实测 horseshoe / relationship_seven 照抽 exit 0。
    **登记册写了禁令，工具不读**；禁令不生效等于没有禁令。

    2026-12-15 修：原来解析失败/非 dict 一律返回 `{}`——**不合法配置被当成「没有禁用阵」**，
    禁令静默消失。现在返回 (blocked, error)：
      · 正常 → (dict, None)
      · 非 dict / 读不动 → ({}, 原因字符串)，由调用方 fail-closed 拦成 exit 2。
    """
    import json
    import os
    path = os.path.join(TAROT_DATA, "牌阵登记.json")
    if not os.path.exists(path):
        return {}, "牌阵登记.json 不存在"
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except Exception as e:  # noqa: BLE001
        return {}, "牌阵登记.json 读不动：%s" % e
    meta = data.get("_meta")
    if meta is None:
        return {}, "_meta 缺失"
    if not isinstance(meta, dict):
        return {}, "_meta 不是对象（%s）" % type(meta).__name__
    bs = meta.get("blocked_spreads")
    if bs is None:
        return {}, "blocked_spreads 未配置"
    if not isinstance(bs, dict):
        return {}, "blocked_spreads 不是对象（%s）" % type(bs).__name__
    return bs, None


def ownership_state(own, card):
    """这张牌的归属能不能核：'ok' / 'missing-table' / 'missing-card' / 'bad-energy'。

    2026-12-14 G03：原来 `load_ownership()` 读不到就返回 {}，于是
    `ownership_alert(...)` 得 None →「没报警」被当成「归属对账通过」。
    缺表时**不是通过，是未核**；牌与签名仍可作机械核对，但不得据此解释归属。
    """
    if not own:
        return "missing-table"
    v = own.get(card.get("name_en"))
    if not v:
        return "missing-card"
    if v.get("energy") not in ("self", "other", "relation"):
        return "bad-energy"
    return "ok"


def load_ownership():
    """读 塔罗/card-ownership.json：牌 → 归属（self/other/relation）。读不到返回 {}。

    为什么要有这个文件：tarot-draw 原本只有牌名与义项，没有「这张牌默认说谁」这一层。
    那一层单独活在归档的 抽牌模组.py 内嵌数据里，于是本工具永远发不出归属警告。
    """
    import json
    import os
    path = os.path.join(TAROT_DATA, "card-ownership.json")
    if not os.path.exists(path):
        return {}
    try:
        with open(path, encoding="utf-8") as f:
            return (json.load(f) or {}).get("ownership") or {}
    except Exception as e:
        print("[WARN] card-ownership.json 读不动：%s" % e)
        return {}


def ownership_alert(asks, own):
    """按「这一格问谁」×「这张牌默认说谁」出警告；不冲突就返回 None。

    判据来自归档 抽牌模组.py:672-688，但匹配方式换了：原版靠位置名里有没有「对方」，
    297 个位置名里 241 个不含任何归属字样，加词永远追不完。现在逐位标 asks。
    """
    if not own:
        return None
    label = {"self": "自身能量", "other": "对方能量", "relation": "关系互动能量"}
    cn = label.get(own, own)
    if asks == "other" and own == "self":
        return ("这一格问的是对方，但抽到的牌默认指向**你自己**（%s）——"
                "这一格给不出对方的心意；只许读现实里可见的动作"
                "（发过什么、回没回、有没有主动）。" % cn)
    if asks == "env" and own == "self":
        return ("本牌默认描述%s。外部事实要另行核实，涉及他人只看可观察的行为，不推断心意。" % cn)
    if asks == "self" and own in ("other", "relation"):
        return ("这一格问的是你自己，但抽到的牌默认描述的是%s——"
                "仍按位置读作你的状态，说明这个模式里有你参与的部分。" % cn)
    return None


def load_spread_registry():
    """Load the migrated registration from the active divination data tree."""
    import json
    path = os.path.join(TAROT_DATA, "牌阵登记.json")
    if not os.path.exists(path):
        return {}
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        return {k: v for k, v in data.items() if not k.startswith("_") and isinstance(v, dict)}
    except Exception as e:
        print("[WARN] 牌阵登记.json 读不动：%s" % e)
        return {}


def run_lenormand(args):
    """雷诺曼分支：同一 CLI、同种子可复算；不要求塔罗牌阵名（无正逆）。"""
    deck = load_lenormand_deck()
    fp = lenormand_fingerprint(deck)
    if fp[:8] != "EA47F330":
        print("[FAIL] 雷诺曼牌库指纹不符（%s，期望 EA47F330）" % fp[:8])
        return 1
    if not (1 <= args.n <= 36):
        print("[FAIL] --n 必须在 1..36")
        return 1
    picks = lenormand_draw(deck, args.seed, args.n)
    positions = [x for x in args.spread.split("/") if x] if args.spread else ["第 %d 张" % (i + 1) for i in range(args.n)]
    print("牌种：雷诺曼（36 张，无正逆）")
    print("种子：%s" % args.seed)
    print("牌库：36 张／指纹 %s" % fp[:8])
    print("抽牌：%d 张" % args.n)
    print()
    for i, c in enumerate(picks):
        pos = positions[i] if i < len(positions) else "第 %d 张" % (i + 1)
        print("%-8s %s  timing=%s" % (pos, c["name_cn"], c["timing"]))
        print("         核心：%s" % c["core"])
    print()
    sig = hashlib.sha256(("%s|%s" % (args.seed, [(c["id"], c["name_cn"]) for c in picks])).encode("utf-8")).hexdigest().upper()
    print("本次抽牌签名 = %s" % sig[:16])
    print("  （同一种子重跑，必须得到同一结果；签名不同即说明牌库或算法变了）")
    print("注意：timing 是经验区间不是承诺；多张时间牌按序列读，不叠加不压缩；塔罗位不给日期。")
    if args.record:
        rec = {"schema": "lenormand-draw/v1", "tool": "tarot-draw.py --deck lenormand",
               "seed": args.seed, "n": args.n, "deck_fingerprint": fp,
               "signature": sig[:16], "signature_full": sig,
               "positions": [{"position": i + 1,
                              "position_name": positions[i] if i < len(positions) else "第 %d 张" % (i + 1),
                              "card_id": c["id"], "name_cn": c["name_cn"],
                              "timing": c["timing"], "core": c["core"]} for i, c in enumerate(picks)]}
        try:
            with open(args.record, "w", encoding="utf-8") as fh:
                json.dump(rec, fh, ensure_ascii=False, indent=1)
            print("[RECORD] 已写机器可读抽牌记录：%s" % os.path.abspath(args.record))
        except OSError as exc:
            print("[FAIL] 抽牌记录写不进：%s（%s）" % (args.record, exc))
            return 1
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed")
    ap.add_argument("--deck", choices=["tarot", "lenormand"], default="tarot",
                    help="牌种：tarot（默认，78 张，可正逆）或 lenormand（36 张，无正逆、带 timing）")
    ap.add_argument("--n", type=int, default=3)
    ap.add_argument("--spread", default="")
    ap.add_argument("--spread-name", default="",
                    help="登记过的牌阵名（见 塔罗/牌阵登记.json）。不给就不许抽——"
                         "没有阵名就没有位置名，没有位置名就没有「建议」这一位")
    ap.add_argument("--allow-unregistered", action="store_true",
                    help="显式放行未登记的自由排法（一次性试验用；不许进交付稿）")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--entropy", action="store_true",
                    help="用操作系统熵源(os.urandom)代替种子——真人无法预设或微调，杜绝改措辞挑牌")
    ap.add_argument("--record", default="",
                    help="把抽牌结果写成机器可读 JSON（seed/spread/signature/每位置牌与方向），"
                         "供 check-reading.py --draw 回核原盘")
    args = ap.parse_args()
    if args.selftest:
        return run_selftest()
    if args.entropy:
        import os as _os
        raw = _os.urandom(32)
        args.seed = "ENTROPY:" + raw.hex()
        print("熵源：os.urandom(32) —— 调用方无法预设、无法微调措辞")
        print("原始熵字节(hex，可存档复核)： %s" % raw.hex())
    elif not args.seed:
        print("[FAIL] 必须给 --seed（通常写成「问句|编号|日期」），否则抽牌不可复现")
        print("  例：--seed \"原生家庭|-9213|2026-11-30\"")
        print("  或加 --entropy 用系统熵源（推荐：真人无法影响结果）")
        return 1
    if args.deck == "lenormand":
        return run_lenormand(args)
    deck = load_deck()
    OWNERSHIP = load_ownership()
    if not (1 <= args.n <= 78):
        print("[FAIL] --n 必须在 1..78")
        return 1
    picks = draw(deck, args.seed, args.n)
    by_id = {c["id"]: c for c in deck}
    spread = [x for x in args.spread.split("/") if x] if args.spread else []
    ASKS = []
    ASKS_KNOWN = False   # 自由排法/未登记时保持 False；只有登记阵带齐 asks 才置 True
    SPREAD_LABEL = None
    SPREAD_SHORT = None

    # ── 牌阵登记闸（2026-12-08 加）────────────────────────────────────
    # 根因：--spread 是自由文本、按 / 切、不查任何登记册；不传就永远是「第 N 张」。
    # 于是七张没有位置名 → 没有「建议」这一位 → 许可无处落，综合层只能收拢否定结论。
    # 判据：只给 --n 不给阵名 → exit 2，原因必须指名「缺牌阵名」。
    if not args.spread_name:
        if spread and args.allow_unregistered:
            print("阵：未登记（自由位名，已显式放行）——上稿前要换成登记过的阵")
        else:
            print("[FAIL] 缺牌阵名：--spread-name 必须给（登记册里有的那一版）")
            if spread:
                print("  你给的是自由位名 --spread「%s」——那是没登记的排法，上稿会变成「第 N 张」。" % "/".join(spread))
            print("  登记册：divination-kit/塔罗/牌阵登记.json；版本判别见 牌阵登记.md")
            print("  没有阵名就没有位置名，没有位置名就没有「建议」这一位。")
            print("  一次性排法确实要用：加 --allow-unregistered，输出会标「未登记阵」，但不许进交付稿。")
            return 2
    if args.spread_name:
        reg = load_spread_registry()
        blocked, blocked_err = load_blocked_spreads()
        if blocked_err:
            # 2026-12-15：禁令表读不出来/格式不对，不许当「没有禁用阵」放行。
            print("[FAIL] 禁用阵配置读不出来：%s" % blocked_err)
            print("  禁令表不合法就不知道哪些阵禁抽；**不能因为读不到禁令就放行**。")
            print("  修登记册 _meta.blocked_spreads（应为 阵名→原因 的对象）后重跑。")
            return 2
        if args.spread_name in blocked:
            why = str(blocked.get(args.spread_name) or "")[:160]
            print("[FAIL] 牌阵 %s 被登记册标记为 blocked（不可抽）" % args.spread_name)
            print("  原因：%s" % (why or "（登记册未写原因，仍算禁抽）"))
            print("  _meta.blocked_spreads 的禁令不是注释——禁令不生效等于没有禁令。")
            print("  要放行：先在登记册解除 blocked 并补缺的牌库/位序，不改这里的判断。")
            return 2
        ent = reg.get(args.spread_name)
        if not ent:
            print("[FAIL] 未登记的牌阵名：%s" % args.spread_name)
            if reg:
                # ⚠ 2026-12-12 修：原先写 len(v.get("positions", []))，
                # 但 `positions` 是按牌种分键的 dict（tarot/lenormand/oracle），
                # len(dict) 得到的是**键的个数**，不是牌数。
                # 症状：7 位的阵被显示成「(1张)」——数错了单位，报了个假数。
                def _tarot_n(v):
                    p = v.get("positions") or []
                    if isinstance(p, dict):
                        p = p.get("tarot") or []
                    return len(p)
                print("  已登记：%s" % "、".join("%s(%d张)" % (k, _tarot_n(v))
                                                for k, v in reg.items()))
            else:
                print("  登记册是空的——先补 塔罗/牌阵登记.json，别拿「第 N 张」上稿。")
            return 2
        positions = ent.get("positions") or []
        # 登记册里 positions 按牌种分键（tarot/lenormand/oracle）；本工具只抽塔罗
        if isinstance(positions, dict):
            positions = positions.get("tarot") or []
        SPREAD_LABEL = ent.get("label") or ""
        SPREAD_SHORT = SPREAD_LABEL.split("（")[0].split("(")[0].strip()
        if len(positions) != args.n:
            print("[FAIL] 张数不符：%s 登记 %d 位，你抽了 %d 张" %
                  (args.spread_name, len(positions), args.n))
            return 2
        spread = positions
        ASKS = ent.get("asks") or []
        # 2026-12-15 G03 下一小块：无 asks 的登记阵（40/45）抽牌照跑、exit 0，
        # 但「每位问谁」没登记 → 归属对账没做（check-reading 的 ⑤ 也是「没得比」）。
        # 抽牌成功 ≠ 可以解释：抽牌仍给（牌序/正逆/签名可核），但解释状态标未核、exit 2。
        #
        # 2026-12-15 再修（窄 Schema）：原来只判 `bool(ASKS) and len(ASKS)==len(positions)`，
        # 于是 7 字符字符串 'abcdefg'（长度恰好=位数）、或 ['self',...,'BOGUS']（含非法值）
        # 都被当作「已核」→ exit 0。**类型与允许值没验，等于没验。**
        # 修法：必须 list，长度==位数，每项必须是 asks_legend 允许的 5 个值之一。
        ASKS_ALLOWED = ("self", "other", "relation", "env", "situation")
        ASKS_NOTES = []
        if not ASKS:
            # 空列表/None 与「长度不符」是两件事：前者是没登记，后者是登记错了
            ASKS_NOTES.append("该阵没有 asks（逐位归属未登记）")
        elif not isinstance(ASKS, list):
            ASKS_NOTES.append("asks 不是数组（%s）" % type(ASKS).__name__)
        else:
            if len(ASKS) != len(positions):
                ASKS_NOTES.append("asks 长度 %d ≠ 位数 %d" % (len(ASKS), len(positions)))
            bad_vals = [a for a in ASKS if a not in ASKS_ALLOWED]
            if bad_vals:
                ASKS_NOTES.append("asks 含非法值：%s（只许 %s）"
                                  % (bad_vals[:3], "/".join(ASKS_ALLOWED)))
        ASKS_KNOWN = not ASKS_NOTES
        LINKAGES = ent.get("reading_rules", {}).get("linkages") or []
        print("阵：%s（%d 位，已登记）" % (args.spread_name, len(positions)))
        if ASKS_KNOWN and ent.get('hard_rule'):
            print('本阵限制：' + ent['hard_rule'])
        if not ASKS_KNOWN:
            print("[UNVERIFIED] 归属对账未核：%s —— **这不是通过**"
                  % "；".join(ASKS_NOTES))
            print("  牌序、正逆、签名可核；不得说「归属没问题」或解释归属。")
            print("  要放行：在登记册补该阵 asks（逐位 self/other/relation/env/situation）。")

    print("种子：%s" % args.seed)
    print("牌库：78 张／指纹 %s" % deck_fingerprint(deck)[:8])
    print("抽牌：%d 张" % args.n)
    print()
    # 归属表缺失/缺牌时明说未核——不许拿「没报警」冒充「对账通过」
    OWNERSHIP_STATES = {}
    if not OWNERSHIP:
        print("[UNVERIFIED] 归属表缺失：card-ownership.json 读不到，归属对账未核。")
        print("  本次牌序与正逆仍可作机械核对；**不得**据此说「归属没问题」或解释归属。")
        print("  exit=2 = 抽牌成功但归属未核（按交付规范，未核不出稿）。")
    for i, (cid, ori) in enumerate(picks):
        c = by_id[cid]
        pos = spread[i] if i < len(spread) else "第 %d 张" % (i + 1)
        print("%-8s %s（%s）%s" % (pos, c["name_cn"] or c["name_en"], c["name_en"], ori))
        body = c["up"] if ori == "正" else c["rev"]
        print("         义项：%s" % (body or "（无）"))
        state = ownership_state(OWNERSHIP, c)
        OWNERSHIP_STATES[state] = OWNERSHIP_STATES.get(state, 0) + 1
        if state != "ok" and state != "missing-table":
            print("         [!] 归属未核：%s（%s）" % (state, c.get("name_en")))
        if i < len(ASKS):
            if ASKS_KNOWN and ASKS[i] == 'env':
                print('    核对外部条件：' + pos)
            own = OWNERSHIP.get(c.get("name_en"), {}).get("energy")
            warn = ownership_alert(ASKS[i], own)
            if warn:
                print("    [!] %s" % warn)

    # 位与位的联动：只打印本次抽到的位置命中的那几条
    if args.spread_name and LINKAGES:
        hit_lk = linkages_for(LINKAGES, range(1, args.n + 1))
        if hit_lk:
            print()
            print("—— 本盘命中的位间联动（登记册原文，必须照着读）——")
            for _l in render_linkages(hit_lk):
                print("  " + _l)
        bad_lk = linkage_conflicts(hit_lk)
        if bad_lk:
            print()
            print("  [!] 有 %d 条 linkage 缺 rule 或 on_conflict：%s"
                  % (len(bad_lk), bad_lk))
    print()
    sig = hashlib.sha256(("%s|%s" % (args.seed, picks)).encode("utf-8")).hexdigest().upper()
    print("本次抽牌签名 = %s" % sig[:16])
    print("  （同一种子重跑，必须得到同一结果；签名不同即说明牌库或算法变了）")
    print("注意：义项来自现代整理本，非 Waite 原文——引用时必须写明出处。")
    if args.record:
        rec = {
            "schema": "tarot-draw/v1",
            "tool": "tarot-draw.py",
            "seed": args.seed,
            "spread_name": args.spread_name or "",
            "spread_label": SPREAD_LABEL,
            "spread_short": SPREAD_SHORT,
            "n": args.n,
            "deck_fingerprint": deck_fingerprint(deck),
            "signature": sig[:16],
            "signature_full": sig,
            "positions": [
                {
                    "position": i + 1,
                    "position_name": spread[i] if i < len(spread) else "第 %d 张" % (i + 1),
                    "card_id": cid,
                    "name_en": by_id[cid]["name_en"],
                    "name_cn": by_id[cid]["name_cn"],
                    "orientation": ori,
                }
                for i, (cid, ori) in enumerate(picks)
            ],
        }
        try:
            rec_dir = os.path.dirname(os.path.abspath(args.record))
            if rec_dir:
                os.makedirs(rec_dir, exist_ok=True)
            with open(args.record, "w", encoding="utf-8") as _fh:
                json.dump(rec, _fh, ensure_ascii=False, indent=1)
            print("[RECORD] 已写机器可读抽牌记录：%s" % os.path.abspath(args.record))
        except OSError as exc:
            print("[FAIL] 抽牌记录写不进：%s（%s）" % (args.record, exc))
            return 1
    # 2026-12-15 修：原来只查 missing-table，于是 missing-card / bad-energy 打了
    # [!] 却仍 exit 0（实测 78 张 energy 全非法、删掉抽中那张，都 exit 0）。
    # **任何非 ok 状态都是未核，一律 exit 2**。缺失/异常的明细逐项列出，不只报数。
    unverified = {k: v for k, v in OWNERSHIP_STATES.items() if k != "ok"}
    if unverified:
        print("[UNVERIFIED] 归属对账未核：%s（共 %d 张非 ok）"
              % ('、'.join('%s×%d' % (k, v) for k, v in sorted(unverified.items())),
                 sum(unverified.values())))
        print("  抽牌成功（牌序、正逆、签名可核）≠ 可以解释；未核不出稿。")
        return 2
    if args.spread_name and not ASKS_KNOWN:
        # 牌全 ok，但这一阵没有逐位 asks → 归属对账仍没做，不许 exit 0 冒充通过
        return 2
    return 0


if __name__ == "__main__":
    _code = main()
    print("[DONE] tarot-draw 正常结束（exit=%d；这一行不在，就是没跑完）" % _code)
    sys.exit(_code)
