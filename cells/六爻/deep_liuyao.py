# -*- coding: utf-8 -*-
"""deep_liuyao.py - chart.json -> 用神候选/世应/动爻/空破/伏神/进退 + 九档应期.
档位表与主备取法出处: cells/六爻/03-应期取法卡-判档与再占-20261130.md §2 L30-40.
旺衰口径出处: cells/六爻/05-旺衰判定-四时旺相与月将与元神-20261130.md §2/§8.
旬空出处: cells/六爻/02-应期补章-旬空与独发-20261130.md §1/§3.
两现口径: cells/六爻/00-六爻-解读规范-20261208.md §A0b（不自动选第一爻；
一空一实/一破一不破两读，分属两档不判档，未注册主用则逐条列出，exit=2）。
未裁规则: 取不到用神 / 多候选未定主用 / 用神伏藏 / 用神空又月破 /
缺月日 -> 报「未裁/须再占」, exit=2, 不硬断.
"""
import json, sys
sys.stdout.reconfigure(encoding="utf-8")
ZHI = "子丑寅卯辰巳午未申酉戌亥"
WX = dict(zip(ZHI, "水土木木土火火土金金土水"))
CHONG = {ZHI[i]: ZHI[(i + 6) % 12] for i in range(12)}
HE = {"子": "丑", "丑": "子", "寅": "亥", "亥": "寅", "卯": "戌", "戌": "卯",
      "辰": "酉", "酉": "辰", "巳": "申", "申": "巳", "午": "未", "未": "午"}
SHENG = {"金": "水", "水": "木", "木": "火", "火": "土", "土": "金"}
KE = {"金": "木", "木": "土", "土": "水", "水": "火", "火": "金"}
# 入墓：原文只给 水辰 / 木未 / 火戌 / 金丑 四个，土无据（03 §7.1 L128）
MU = {"水": "辰", "木": "未", "火": "戌", "金": "丑"}
SHENG_WX = {"金": "土", "木": "水", "水": "金", "火": "木", "土": "火"}  # 生我之五行
JI = {"木": "春", "火": "夏", "金": "秋", "水": "冬", "土": "四季"}


def rel(a, b):
    if a == b:
        return "比和"
    if SHENG.get(a) == b:
        return "世生应"
    if SHENG.get(b) == a:
        return "应生世"
    if KE.get(a) == b:
        return "世克应"
    if KE.get(b) == a:
        return "应克世"
    return "?"


def rel_name(r):
    return {"世生应": "我去生对方", "应生世": "对方来生我", "世克应": "我压对方",
            "应克世": "对方压我", "比和": "两方比和"}.get(r, r)


def load(path):
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    if not isinstance(d, dict):
        return d
    return d.get("result", d)


def collect_candidates(lines, hidden_lines, ysix):
    """只集候选、不代选：明爻按六亲（世爻按 isShi），伏神单列，按位置固定排序。"""
    if not ysix:
        return []
    if ysix == "世爻":
        visible = [l for l in lines if l.get("isShi")]
    else:
        visible = [l for l in lines if l.get("sixRelative") == ysix]
    hidden = [{**h, "hidden": True} for h in hidden_lines
              if ysix != "世爻" and h.get("sixRelative") == ysix]
    return sorted(visible + hidden,
                  key=lambda c: (c.get("position") if isinstance(c.get("position"), int) else 99,
                                 bool(c.get("hidden"))))


def void_exempt(pick):
    """野鹤豁免（02 §1.2 L26；03 §3 L56-59）：动、月同/月生/日生扶。月泄不算；缺字段不豁免。"""
    if not pick.get("isVoid"):
        return False
    signals = (pick.get("strengthEvidence") or {}).get("signals") or []
    sup = sum(1 for s in signals if s.get("direction") == "support")
    return bool(pick.get("moving") or sup > 0 or
                pick.get("monthRelation") in ("same_element", "generates"))


def candidate_head(pick):
    br = pick.get("najiaBranch", "?")
    wx = WX.get(br, "?")
    pos = pick.get("position", "?")
    if pick.get("hidden"):
        return (f"伏神第{pos}爻 {pick.get('sixRelative', '')}{br}{wx}"
                f"（飞神{pick.get('flyingSixRelative', '')}{pick.get('flyingBranch', '')}，"
                f"空={pick.get('isVoid')}，月破={pick.get('isMonthBreak')}）")
    st = "动" if pick.get("moving") else "静"
    return (f"第{pos}爻 {pick.get('sixRelative', '')}{br}{wx}"
            f"（空={pick.get('isVoid')}，月破={pick.get('isMonthBreak')}，{st}）")


def assess_candidate(pick, month_b, day_b, day_gz, lines, res):
    """单个候选的九档结论；伏神、空破并见或字段不全一律不判档。"""
    if pick.get("hidden"):
        return {"ok": False, "hidden": True,
                "reason": "用神伏藏，九档只对用神上卦且旺衰可判的盘成立，不套档硬报日期"}
    br = pick.get("najiaBranch")
    if br not in WX:
        return {"ok": False, "reason": f"候选地支无效（{br!r}），不能判档"}
    required = ("position", "isVoid", "isMonthBreak", "moving",
                "monthRelation", "dayRelation", "strengthEvidence")
    missing = [key for key in required if key not in pick]
    if missing:
        return {"ok": False, "reason": "候选盘面字段不全（" + "、".join(missing) + "），不能判档"}
    if pick.get("isVoid") and pick.get("isMonthBreak"):
        return {"ok": False, "reason": "用神旬空又月破，空破并见两说未合（03 §3），须再占"}
    return {"ok": True, "dang": judge_dang(pick, month_b, day_b, day_gz, lines, res)}


def judge_dang(pick, month_branch, day_branch, day_gz, lines, chart):
    """九档互斥：返回 (档号, 档名, 说明, 主取, 备取, 豁免/备注)。先看特殊档，再看动/静。"""
    br = pick["najiaBranch"]
    wx = WX[br]
    ch = pick.get("changedLine") or {}
    move = bool(pick.get("moving"))
    ev = (pick.get("strengthEvidence") or {}).get("signals") or []
    sup = sum(1 for s in ev if s.get("direction") == "support")
    mr, dr = pick.get("monthRelation"), pick.get("dayRelation")
    notes = []

    # 档9 化进退
    ar = ch.get("advanceRetreat") or "none"
    if ar in ("advance", "retreat", "进", "退"):
        tb = ch.get("najiaBranch", br)
        if ar in ("advance", "进"):
            return (9, "化进退", f"用神动化进神（{br}→{tb}）", br, HE[br],
                    "化进神逢值逢合（03 §2 L51-52）")
        return (9, "化进退", f"用神动化退神（{br}→{tb}）", tb, CHONG[tb],
                "化退神忌值忌冲（03 §2 L54-55）")

    # 档5 入墓
    mu = MU.get(wx)
    if mu and (mu == day_branch or mu == (ch.get("najiaBranch") or "")):
        return (5, "入墓", f"用神{wx}墓于{mu}，入墓（日墓或化墓）", CHONG[mu], "—",
                "入三墓俱喜冲开（03 §2 L36）")

    # 旬空空不空：野鹤三条豁免（02 §1.2 L26）
    void = pick.get("isVoid")
    if void and void_exempt(pick):
        notes.append("用神旬空但动/有扶，按野鹤『动不为空、生扶不为空』豁免（02 §1.2 L26）")
        void = False

    # 档7 月破
    if pick.get("isMonthBreak"):
        return (7, "月破", f"用神{br}被月建冲为月破", br, HE[br],
                "月破喜填（主取填实本支、备取合破；03 §2 L38）")

    # 档8 旬空（静而空；已豁免的 void 必须在这里生效）
    if void and not move:
        return (8, "旬空", f"用神{br}落旬空且静", br, CHONG[br],
                "旬空最爱填冲（03 §2 L39）；旺不为空/动不为空不成立")

    # 档3 太旺：得月日生扶两条以上，或用神与同类多
    same = sum(1 for l in lines if WX.get(l.get("najiaBranch", "")) == wx and l.get("position") != pick["position"])
    if sup >= 2 or (mr == "same_element" and dr == "same_element") or same >= 3:
        return (3, "太旺", f"用神{wx}得月日生扶（{sup}条）且同类{same}个，太旺",
                CHONG[br], mu or "—", "太旺者逢墓逢冲（03 §2 L34）")

    # 档4 衰绝：被月克且日不扶
    if mr in ("controlled_by", "controls") and dr not in ("generates", "same_element", "generated_by") and sup == 0:
        return (4, "衰绝", f"用神{wx}被月建克（{mr}）且日辰不扶（{dr}），休囚无气",
                SHENG_WX[wx], JI[wx], "衰绝者遇生遇旺（03 §2 L35）")

    # 档6 逢合：与月/日合，或动而化合
    rels = chart.get("analysis", {}).get("branchRelationFacts", [])
    he_pos = any(r.get("relation") == "harmony" and pick["position"] in
                 (r.get("leftPosition"), r.get("rightPosition")) for r in rels)
    he_day = HE[br] == day_branch or br == HE.get(day_branch, "")
    he_month = HE[br] == month_branch or br == HE.get(month_branch, "")
    if he_day or he_month or he_pos:
        key = HE[br]
        return (6, "逢合", f"用神{br}逢合（合支{key}）", CHONG[key], "—",
                "遇六合亦宜相击，冲开合月日应（03 §2 L37）")

    # 档2 动 / 档1 静
    if move:
        return (2, "动", f"用神{br}发动", br, HE[br],
                "动而逢合逢值（03 §2 L33）")
    return (1, "静", f"用神{br}不动", br, CHONG[br],
            "静而逢值逢冲（03 §2 L32）")


def main(path):
    try:
        res = load(path)
    except (OSError, ValueError) as exc:
        print(f"未裁：读取盘面失败（{exc}），不硬断。")
        return 2
    if not isinstance(res, dict):
        print("未裁：盘面 JSON 不是对象，不硬断。")
        return 2
    chart = res.get("chart") if isinstance(res.get("chart"), dict) else {}
    an = res.get("analysis") or res.get("deterministicRuleFacts") or {}
    if not isinstance(an, dict):
        an = {}
    lines = chart.get("lines") if isinstance(chart.get("lines"), list) else []
    if not lines:
        print("未裁：输入缺 chart.lines，不硬断。须补盘后再全。")
        return 2
    for l in lines:
        br = l.get("najiaBranch", "?")
        ch = l.get("changedLine") or {}
        flag = []
        if l.get("isShi"):
            flag.append("世")
        if l.get("isYing"):
            flag.append("应")
        if l.get("moving"):
            flag.append("动")
        if l.get("isVoid"):
            flag.append("空")
        if l.get("isMonthBreak"):
            flag.append("月破")
        tail = ""
        if ch:
            tail = (f" -> {ch.get('najiaBranch','?')}{WX.get(ch.get('najiaBranch',''), '')}"
                    f"({ch.get('returnRelation','')}/{ch.get('advanceRetreat','')})"
                    + (" 变空" if ch.get("isVoid") else ""))
        print(f"第{l['position']}爻 {l.get('yinYang','')} {l.get('sixRelative','')}{br}{WX.get(br,'?')}"
              + ("".join(flag)) + tail)

    # 伏神与进退
    hidden = an.get("hiddenLineFacts") or chart.get("hiddenLines") or []
    if hidden:
        for h in hidden:
            print(f"伏神：第{h.get('position')}爻 伏{h.get('sixRelative','')}{h.get('najiaBranch','')}"
                  f"{WX.get(h.get('najiaBranch',''), '')}（飞神{h.get('flyingSixRelative','')}{h.get('flyingBranch','')}，"
                  f"生克={h.get('flyingToHiddenRelation','')}，空={h.get('isVoid')}，月破={h.get('isMonthBreak')}，日冲={h.get('isDayClash')}）")
    else:
        print("伏神：无")
    adv = [(l["position"], (l.get("changedLine") or {}).get("advanceRetreat", "none"))
           for l in lines if (l.get("changedLine") or {}).get("advanceRetreat", "none") not in (None, "none")]
    print("进退爻：" + (str(adv) if adv else "无"))

    ysix = an.get("yongshenRelative")
    cands = collect_candidates(lines, hidden, ysix)
    shi = next((l for l in lines if l.get("isShi")), {})
    ying = next((l for l in lines if l.get("isYing")), {})
    print(f"用神={ysix or '（未给出）'}，世={shi.get('position')}，应={ying.get('position')}，"
          f"动爻={[l['position'] for l in lines if l.get('moving')]}")
    if not ysix or not cands:
        print(f"未裁：取不到用神（{ysix or '无'}），按取用神表须先定所取之爻/伏神，须再占或补定用神。不许断。")
        return 2

    if all(c.get("hidden") for c in cands):
        for c in cands:
            print(f"用神伏藏候选：{candidate_head(c)}")
        print("未裁：用神伏藏，九档只对用神上卦且旺衰可判的盘成立；不套档硬报日期，须补飞伏出伏条件或再占。")
        return 2

    cal = res.get("calendar") if isinstance(res.get("calendar"), dict) else {}
    month_raw = cal.get("monthGanzhi") or ""
    month_b = chart.get("monthBranch") or (month_raw[-1:] if month_raw else "")
    day_gz = cal.get("dayGanzhi") or chart.get("dayGanzhi") or ""
    day_b = day_gz[-1:] if day_gz else ""
    if (not isinstance(month_b, str) or not month_b or month_b not in ZHI
            or not isinstance(day_b, str) or not day_b or day_b not in ZHI):
        print(f"未裁：缺月建或日辰（月建={month_b!r}，日辰={day_gz!r}），不能判九档；须补盘后再全。")
        return 2

    if len(cands) > 1:
        print(f"候选共{len(cands)}条（用神={ysix}）；按位置排列，不默认取第一条：")
        results = []
        for i, c in enumerate(cands, 1):
            print(f"候选{i}：{candidate_head(c)}")
            a = assess_candidate(c, month_b, day_b, day_gz, lines, res)
            results.append((c, a))
            if a["ok"]:
                no, name, why, main_, back, src = a["dang"]
                signals = (c.get("strengthEvidence") or {}).get("signals") or []
                print(f"候选{i}旺衰：月建{month_b}（{c.get('monthRelation')}）、日辰{day_gz}（{c.get('dayRelation')}）、"
                      f"生扶条数{sum(1 for s in signals if s.get('direction') == 'support')}")
                print(f"候选{i}档位：{no} {name}——{why}。出处：{src}")
                print(f"候选{i}条件应期：主取 {main_}日，备取 {back}日。"
                      "依据 03-应期取法卡 §2 九档表 L30-40。（仅此候选）")
            else:
                print(f"候选{i}未裁：{a['reason']}。")
        visible = [c for c, _ in results if not c.get("hidden")]
        if len(visible) > 1 and len({bool(c.get("isVoid")) for c in visible}) > 1:
            print("两现提示：候选一空一实——按§A0b古法/野鹤两读须都给，先定主用及依据；本工具不代选。")
        if len(visible) > 1 and len({bool(c.get("isMonthBreak")) for c in visible}) > 1:
            print("两现提示：候选一破一不破——两种取法结论都已列出，先定主用及依据；不默认取破或不破。")
        reasons = []
        hidden_count = sum(1 for _, a in results if a.get("hidden"))
        if hidden_count:
            reasons.append(f"伏藏{hidden_count}条")
        if any(not a["ok"] and not a.get("hidden") for _, a in results):
            reasons.append("另有候选不能判档")
        good = [a["dang"] for _, a in results if a["ok"]]
        if good:
            dangs = {d[0] for d in good}
            timings = {(d[3], d[4]) for d in good}
            if len(good) > 1 and len(dangs) > 1:
                reasons.append("可见候选分属" + "/".join(str(x) for x in sorted(dangs)) + "档")
            elif len(good) > 1 and len(timings) > 1:
                reasons.append("可见候选同档但主备取法不同")
            elif len(good) == len(cands) and len(good) > 1:
                reasons.append("可见候选同档同取但仍未预注册主用与依据")
        if not reasons:
            reasons.append("未定唯一主用")
        print("未裁：用神候选共{}条（{}）；按§A0b两现规则须先明示主用及依据，"
              "或降层/再占，本工具不代选、不出唯一应期。".format(len(cands), "；".join(reasons)))
        return 2

    pick = cands[0]
    br = pick.get("najiaBranch", "?")
    st = "动" if pick.get("moving") else "静"
    print(f"用神爻：第{pick.get('position')}爻 {pick.get('sixRelative')}{br}（空={pick.get('isVoid')}，"
          f"月破={pick.get('isMonthBreak')}，{st}）；月建={pick.get('monthRelation')}，日辰={pick.get('dayRelation')}")
    assessed = assess_candidate(pick, month_b, day_b, day_gz, lines, res)
    if not assessed["ok"]:
        print(f"未裁：{assessed['reason']}。不许硬断。")
        return 2
    if pick.get("isVoid"):
        if void_exempt(pick):
            print("注：用神旬空，按野鹤『动不为空、日建动爻生扶不为空』豁免回九档重判（03 §3 L59）；"
                  "古法/野鹤两说并存（02 §1.3 L34-42），应期仅作参考，宜再占。")
        elif not pick.get("moving"):
            print("注：用神静而空，古法/野鹤两说并存（02 §1.3 L34-42），应期仅作参考，宜再占。")

    rs = rel(WX.get(shi.get("najiaBranch", ""), "?"), WX.get(ying.get("najiaBranch", ""), "?"))
    print(f"世应生克：{rs}（{rel_name(rs)}）")
    for l in lines:
        if l.get("moving"):
            ch = l.get("changedLine") or {}
            print(f"动爻：第{l['position']}爻 {l.get('sixRelative')}{l['najiaBranch']} -> {ch.get('najiaBranch')}，"
                  f"回头={ch.get('returnRelation')}，进退={ch.get('advanceRetreat')}")

    no, name, why, main_, back, src = assessed["dang"]
    print(f"旺衰：月建{month_b}（{pick.get('monthRelation')}）、日辰{day_gz}（{pick.get('dayRelation')}）、"
          f"生扶条数{sum(1 for s in (pick.get('strengthEvidence') or {}).get('signals', []) if s.get('direction') == 'support')}")
    print(f"档位：{no} {name}——{why}。出处：{src}")
    print(f"应期：主取 {main_}日，备取 {back}日。依据 03-应期取法卡 §2 九档表 L30-40。")
    yin = "悬着没落到实处" if pick.get("isVoid") and not void_exempt(pick) else "是实的"
    print(f"白话：用神取{pick.get('sixRelative')}{br}，{st}且{yin}；世应{rel_name(rs)}；按档{no}（{name}）看，"
          f"应期先看{main_}，次看{back}。")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "chart.json"))
