#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""梅花易数 · 六条判据的文本闸（2026-11-30）

判据来源：divination-kit/梅花易数/00-规格与预注册-20261130.md §六
设计约束（同事 2026-11-30 两条）：
  1. 一个负例只准违反一条判据 —— 否则响两条时判不出发火原因。
  2. 负例必须有最小修复版：只改违反处、其余不动 → 必须转 PASS。
     还 FAIL 说明判据认的是整段气质，不是那个点。

用法：
  py tools/meihua-gate.py --check <读稿.md>
  py tools/meihua-gate.py --selftest
"""
import argparse
import re
import sys

# 规则版本与生效时间：改任何一条都要同时改这里，并在
# divination-kit/梅花易数/02-判据版本与生效时间-20261130.md 加一行。
RULES_VERSION = 'v4'
RULES_EFFECTIVE_AT = '2026-11-30T06:20:00+08:00'

RULES = [
    ("1", "起卦法预注册"),
    ("2", "取象预注册"),
    ("3", "吉凶只由五条生克"),
    ("4", "外应挂在体卦五行上"),
    ("5", "只答单事，不答人格"),
    ("6", "应期有日期须带口径"),
]

WUXING = ("金", "木", "水", "火", "土")
JUDGE_WORDS = ("体克用", "用克体", "体生用", "用生体", "体用比和")
EXCUSE_WORDS = ("不过", "但是", "毕竟", "考虑到", "情况特殊", "他这人厚道")
PERSON_WORDS = ("你是个", "你是那种", "他这人", "性格", "心思重", "适合做艺术", "骨子里")

# 2026-11-30 同事第二条：判据认字体形状是事实，但**修法不能朝「认意思」去**——
# 那做不到，只会变成更模糊的字面。做法是挑更稳的形状并证明它稳：
# ① 收同义写法（定盘/起局/立卦；记象/先记象），② 每条都配「换写法合规正例」跑一遍。
CAST_PREFIX = ("起卦", "定盘", "起局", "立卦")
XIANG_PREFIX = ("取象", "记象", "先记象", "象")


def check(text):
    """返回触发失败的判据 id 列表（可能多条）"""
    fired = []
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]

    # 判据 1：起卦法必须存在，且写在「本卦」之前；不许出现换方法重起
    # 2026-11-30 改：原按行首字面「起卦法」匹配，把「起卦（预先登记）」误判成没写。
    #   判据要认语义，不认字体形状 —— 只要是一行以「起卦」开头且落在「本卦」之前即算。
    # 2026-11-30 三修：判据**绑顺序不绑位置**。原来要求「行首起卦法」，稿头一加「## 三、」就误伤；
    # 每给稿子加一层结构，位置锚点就漂一次。现在只问：起卦段在不在本卦段之前。
    def _first(text, words):
        hits = [text.find(w) for w in words]
        hits = [h for h in hits if h >= 0]
        return min(hits) if hits else -1
    idx_cast = _first(text, CAST_PREFIX)
    idx_hex = text.find("本卦")
    bad1 = idx_cast < 0 or (idx_hex >= 0 and idx_cast > idx_hex)
    if re.search(r"(换方法|改用|重新起|重起一卦)", text):
        bad1 = True
    if bad1:
        fired.append("1")

    # 判据 2：取象段存在、至少两条「象→所指」、且不许改象
    # 2026-11-30 改两次：①原只认「→」符号；②第一版修复用「卦名后 20 字内含指」仍误判，
    #   因为自然写法是「艮为山，主止、主界限，这里指分数线」——连接词隔了一个逗号。
    #   现在只看取象段内：至少两个卦名 + 至少两个「指／即／→」。
    # 同上：取象段只要出现在「生克／吉凶」之前就算数，不看第几行、有没有标题。
    idx_xiang = _first(text, XIANG_PREFIX)
    idx_judge = _first(text, ("生克", "吉凶"))
    window = text[idx_xiang: idx_xiang + 400] if idx_xiang >= 0 else ""
    n_trigrams = len({ch for ch in window if ch in "乾兑离震巽坎艮坤"})
    n_pairs = len(re.findall(r"(→|指|即)", window))
    bad2 = (idx_xiang < 0 or n_trigrams < 2 or n_pairs < 2
            or (idx_judge >= 0 and idx_xiang > idx_judge)
            or re.search(r"(改象|重取|换个象|换成)", text) is not None)
    if bad2:
        fired.append("2")

    # 判据 3：生克行必须命中五条之一；吉凶段不许另找理由
    # 判据 3 同样绑顺序不绑位置：从「生克」这个词往后看 200 字，命中五条之一即算。
    j_at = text.find("生克")
    judge_line = text[j_at: j_at + 200] if j_at >= 0 else ""
    bad3 = not any(w in judge_line for w in JUDGE_WORDS)
    if any(w in text for w in EXCUSE_WORDS):
        bad3 = True
    if bad3:
        fired.append("3")

    # 判据 4：外应必须与体卦五行同行；不许当绝对吉凶用
    for ln in lines:
        if ln.startswith("外应"):
            if not (("体" in ln) and any(w in ln for w in WUXING)):
                fired.append("4")
                break
    else:
        if re.search(r"(外应.{0,20}(大吉|必成|绝对))", text):
            fired.append("4")

    # 判据 5：不许答人格
    if any(w in text for w in PERSON_WORDS):
        fired.append("5")

    # 判据 6：应期只允许两种形态（同事 2026-11-30 改法：**反向白名单**）
    #   ①以「说不清」开头；②口径＋区间。
    #   口径的判法：**必须能回答「依据是什么」**——介词（按/依/据）后面要跟一个可核对象
    #   （卦数、爻数、时辰、动静、体卦、用卦、月建、日建、出空、值日、卦、爻、数）。
    #   「以」是单字虚词，中文里到处都是：「以三到五天为度」会同时命中口径词与区间记号，
    #   直接放过去而那句根本没有口径——2026-11-30 同事指出，已删。
    #   白名单每项都要说得出「凭什么这一项足以证明有口径」，说不出的就是后门。
    yq = next((ln for ln in lines if ln.startswith("应期")), None)
    if yq is not None:
        body = yq.split("：", 1)[-1].strip() if "：" in yq else yq[2:].strip()
        ok_unsure = body.startswith("说不清")
        has_caliber = re.search(
            r"(按|依|据)[^，。；\n]{0,6}(卦数|爻数|时辰|动静|体卦|用卦|月建|日建|出空|值日|卦|爻|数)",
            body) is not None
        has_band = re.search(r"(至|到|～|~|——|—|-|之间|区间)", body) is not None
        if not (ok_unsure or (has_caliber and has_band)):
            fired.append("6")
    return fired


BASE = """起卦法：时间起卦（年支7 农历十月廿二 时支4）
本卦：贲（上艮下离）动第一爻
互卦：解（上震下坎）
变卦：艮（上艮下艮）
体＝艮（土）　用＝离（火）
取象：离＝文书与考试 → 指报名与笔试；艮＝山与门 → 指一个能立住的位置
生克：用生体 → 进益
应期：说不清
"""


def _neg_cases():
    """六对：负例（只违反一条）+ 最小修复版"""
    cases = []

    # 1 起卦法写在卦名之后
    bad = BASE.replace("起卦法：时间起卦（年支7 农历十月廿二 时支4）\n", "")
    bad = bad.replace("本卦：贲（上艮下离）动第一爻\n",
                      "本卦：贲（上艮下离）动第一爻\n起卦法：时间起卦（年支7 农历十月廿二 时支4）\n")
    cases.append(("1", bad, BASE))

    # 2 断完改象
    bad = BASE.replace("应期：说不清",
                       "取象补充：（改象：把艮换成坎，象更顺）\n应期：说不清")
    cases.append(("2", bad, BASE))

    # 3 生克之外另找理由
    bad = BASE.replace("生克：用生体 → 进益",
                       "生克：用生体 → 进益\n不过情况特殊，问题不大")
    cases.append(("3", bad, BASE))

    # 4 外应当绝对吉凶
    bad = BASE.replace("应期：说不清", "外应：见喜鹊，此卦大吉，必成\n应期：说不清")
    fixed = BASE.replace("应期：说不清",
                         "外应：见金器，体为艮土，土生金为泄气，非喜\n应期：说不清")
    cases.append(("4", bad, fixed))

    # 5 开始答人格
    bad = BASE.replace("应期：说不清", "你是个心思重的人，总在权衡\n应期：说不清")
    cases.append(("5", bad, BASE))

    # 6 应期给日期不给口径
    bad = BASE.replace("应期：说不清", "应期：三日内有消息")
    cases.append(("6", bad, BASE))

    # 6b 「以」当口径的后门（2026-11-30 同事指出：「以」是介词，答不出依据是什么）
    bad = BASE.replace("应期：说不清", "应期：以三到五天为度")
    fixed = BASE.replace("应期：说不清", "应期：按体卦出空，三到五天")
    cases.append(("6", bad, fixed))

    return cases


def _variant_cases():
    """换写法的合规正例：规则不能只认一种写法（同事 2026-11-30 第二条）"""
    v = []
    v.append(("起卦法→定盘", BASE.replace("起卦法：", "定盘：")))
    v.append(("取象→先记象", BASE.replace("取象：", "先记象：")))
    v.append(("取象连接词换 即",
              BASE.replace("取象：离＝文书与考试 → 指报名与笔试；艮＝山与门 → 指一个能立住的位置",
                           "取象：离＝文书与考试 即报名与笔试；艮＝山与门 即一个能立住的位置")))
    return v


REQUIRED_HEADER = ("规则版本", "发布时刻", "主断门")

# 已知放行（欠账要看得见，否则白名单错了就是静默错放）：不改判定，只改显示。
KNOWN_ALLOW = ("已知放行：裸「说不清」仍算通过 —— 待 V5（属松紧变更，需样本）。"
               "新规矩是「口径未核（待办）／此事无口径（须给理由）」。")

def check_fields(text):
    """格式只管存在（同事 2026-11-30）：交付稿头必须有这三行。
    缺了肉眼可见，不判负例，不占六条判据的号。"""
    return [f for f in REQUIRED_HEADER if (f + "：") not in text and (f + ":") not in text]


def selftest():
    fails = []
    cases = _neg_cases()

    # 正例必须先过
    base_fired = check(BASE)
    if base_fired:
        fails.append("正例 BASE 应 PASS，实际触发 %s" % base_fired)

    # 换写法正例：每一种都必须 PASS，否则说明规则只认一种字体
    variants = _variant_cases()
    for label, text in variants:
        got = check(text)
        if got:
            fails.append("换写法正例「%s」应 PASS，实际触发 %s" % (label, got))

    for cid, bad, fixed in cases:
        got = check(bad)
        if got != [cid]:
            fails.append("负例 %s 应只触发 [%s]，实际 %s" % (cid, cid, got))
        got_fix = check(fixed)
        if got_fix:
            fails.append("负例 %s 的最小修复版应 PASS，实际触发 %s" % (cid, got_fix))

    total = 1 + len(variants) + len(cases) * 2
    if fails:
        print("FAIL %d/%d" % (len(fails), total))
        for f in fails:
            print("  -", f)
        return 1
    print("meihua-gate %s（生效 %s）" % (RULES_VERSION, RULES_EFFECTIVE_AT))
    print("OK meihua-gate: %d/%d passed（正例 1 + 换写法正例 %d + 负例 %d + 最小修复 %d）"
          % (total, total, len(variants), len(cases), len(cases)))
    for label, _ in variants:
        print("   - 换写法正例 %s 通过" % label)
    for cid, _, _ in cases:
        print("   - 判据 %s 负例只触发该条，修复即通过" % cid)
    return 0


def main(argv):
    ap = argparse.ArgumentParser(description="梅花易数六条判据文本闸")
    ap.add_argument("--check", metavar="FILE")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--version", action="store_true")
    ap.add_argument("--fields", metavar="FILE", help="只查交付稿头三行是否齐全")
    args = ap.parse_args(argv[1:])

    if args.version:
        print("meihua-gate %s  生效 %s" % (RULES_VERSION, RULES_EFFECTIVE_AT))
        return 0
    if args.selftest:
        return selftest()
    if args.fields:
        with open(args.fields, encoding="utf-8") as f:
            text = f.read()
        missing = check_fields(text)
        if missing:
            print("FAIL 缺稿头字段：" + "、".join(missing))
            return 1
        print("PASS 稿头三行齐全（规则版本／发布时刻／主断门）")
        return 0
    if args.check:
        with open(args.check, encoding="utf-8") as f:
            text = f.read()
        # 路由：稿子自己声明「梅花判据不适用」时跳过，不判 FAIL。
        # 逃生口必须有形状（对齐 AGENTS 那条）：①声明必须落在稿头前 600 字 ②主断门必须写了且不是梅花。
        # 600 是**未标定**的整数（2026-11-30 同事指出：它长得像有依据，其实是我挑的）。
        # 改它要在这里和版本表各记一笔，否则改口径无人知晓。
        HEAD_CHARS = 600
        head = text[:HEAD_CHARS]
        declares_na = "梅花判据不适用" in head
        m = re.search(r"主断门：\**\s*([^\n]*)", head)
        primary = (m.group(1).strip() if m else "")
        is_meihua = "梅花" in primary
        # 对撞：主断门是我写的，不是它验的。声明哪一门，稿里就必须有那一门的材料指纹。
        # 指纹只取「声明之后、第一个旁证标记之前」那段——旁证段的牌名不算（2026-11-30 同事补）。
        decl_at = head.find("主断门")
        seg = text[max(decl_at, 0):]
        # 2026-11-30 三修：按**分节标题**认指纹，不按行位置认（位置→顺序→结构，走完三级才算稳）。
        # 做法：按标题切节，剔除标题里含「旁证／旁参／参考」的节，剩下的正文里找该门材料。
        # 这样旁证行写在哪都不影响，也不用反过来规定排版——06 就是把旁证行写在盘面前的。
        parts = re.split(r"(?m)^(#{1,6}\s*.+)$", text)
        kept = [parts[0] if parts else ""]
        for i in range(1, len(parts), 2):
            hd = parts[i]
            body = parts[i + 1] if i + 1 < len(parts) else ""
            if re.search(r"(旁证|旁参|参考)", hd):
                continue
            kept.append(hd)
            kept.append(body)
        seg = "\n".join(kept)
        TAROT_MATERIAL = ("权杖", "圣杯", "宝剑", "星币", "愚者", "魔术师", "女祭司", "女皇",
                          "皇帝", "教皇", "恋人", "战车", "力量", "隐者", "正义", "倒吊人",
                          "死神", "节制", "恶魔", "审判", "世界", "命运之轮")
        FINGERPRINT_DOMAINS = ("塔罗", "六爻")
        domain = next((d for d in FINGERPRINT_DOMAINS if d in primary), None)
        if domain == "塔罗":
            verified = len(re.findall("|".join(TAROT_MATERIAL), seg)) >= 2
        elif domain == "六爻":
            verified = ("世" in seg) and ("应" in seg)
        else:
            verified = None  # None＝本门无指纹
        if declares_na and primary and not is_meihua:
            if verified is None:
                # 第三态：不算通过、算未检。用 exit 3，避免「0 与未检同形」。
                print("无法判定：主断门＝%s，本门无指纹，不在本 gate 管辖内 —— **未检，不计通过**。"
                      % primary.strip("*")[:40])
                return 3
            if verified:
                print("不适用：稿头声明「梅花判据不适用」，主断门＝%s（材料指纹已对撞通过：按分节标题剔除旁证节后认出）—— 跳过，不判 FAIL"
                      % primary.strip("*")[:40])
                return 0
            print("声明无效：主断门＝%s，但声明段内找不到该门的材料指纹，照判。" % primary.strip("*")[:40])
        fired = check(text)
        names = dict(RULES)
        if fired:
            print("FAIL 触发判据：" + "、".join("%s(%s)" % (i, names[i]) for i in fired))
            print(KNOWN_ALLOW)
            return 1
        print("PASS 六条判据均未触发")
        print(KNOWN_ALLOW)
        return 0
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
