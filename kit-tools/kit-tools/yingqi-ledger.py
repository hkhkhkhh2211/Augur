#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""yingqi-ledger.py — 应期规则记账器（多规则并列候选 ＋ 候选集）。

## 它解决什么

一条卦例常常同时满足两条应期规则。《增删卜易》应期章 L959（太旺者逢墓逢冲，取墓支戌）
与 L961（入三墓俱喜冲开，取冲支辰）在同一个午火用神上挂得住，书取哪条不由「哪条更专」定。
旧做法「一条案例指派一条规则」，指派一次就可能把一行对的换成错的。

记账单位改成 **案例 → 命中集合**：一个案例可以有多条规则候选，每条规则独立记分，
谁也不覆盖谁。

## 判定优先级（2026-12-01 修，有外部实测反例）

**显式 `结果` 优先，候选集只在没给结果时才算。**

原本写成「候选集优先」，结果把上游已经判定 `结果:"不动"` 的三行重算成了「失」——
对门拿 49 案实测：他文件里 失 43／不动 3，本工具输出 失 46／不动 0，差的正好是那三行。
症状与「没核填成没中」完全同型，只是错在读取端。**上游说「不动」就是不动，读取端不许替它改判。**

## 候选集，以及它的代价

一条规则常常给出不止一个日子（值／冲／合各一支）。只记主推一支、别的记成「失」，失会被抬高；
多支都记「得」，命中率会被抬高。**两个方向都是旋钮。**
所以两边都记：既记 得／失，也记 **候选数**。**只有均候选相同的两行，得／失才可比。**
报表不出「命中率」三个字；要算，必须写明是 raw 还是按均候选折算。

## 它不做什么

不装卦、不解析卦线、不判命中。同目录 backtest-liuyao.py 明写「当前可自动回测条数 = 0，
缺装卦解析」——那一格没补之前，任何"命中率"都是假的；本工具补的是**记账格式**。

## 输入

    {"case": "终身财福", "yongshen": "巳火",
     "hits": [{"rule": "L961", "date": "辰日", "结果": "得"},
              {"rule": "L959", "候选": ["戌日", "申日"], "实际": "戌日"}]}

- `结果` ∈ {得, 失, 不动, 未到期}；给了就以它为准（未到期／其它值记「不动」）。
- 没给 `结果` 才用 `候选`＋`实际` 算：落在候选里「得」，落在外面「失」，没给实际「不动」。

## 用法

    python yingqi-ledger.py --json cases.json
    python yingqi-ledger.py --selftest
    python yingqi-ledger.py --selftest --inject-bug=overwrite

退出码：0 全过；1 有失败；2 输入读不到。
"""
import argparse
import json
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:  # noqa: BLE001
        pass

OK = ("得", "失")


def judge(h, bug=None):
    """返回 (结果, 候选数)。**显式结果优先**；没给结果才用候选集算。

    bug="cand-override" 是注入的旧写法（候选集优先），只为证明「显式不动」那条判据会响。
    """
    cands = h.get("候选")
    ncand = len(cands) if isinstance(cands, list) and cands else 1
    res = h.get("结果")
    if bug == "cand-override":
        res = None                      # 旧写法看不见显式结果
    if res in OK:
        return res, ncand
    if res in ("不动", "未到期"):
        return "不动", ncand
    if isinstance(cands, list) and cands:
        actual = h.get("实际")
        if actual is None:
            return "不动", ncand
        return ("得" if actual in cands else "失"), ncand
    return "不动", 1


def score(cases, bug=None):
    """返回 (每规则统计, 多规则案例数, 记录总数, 候选合计)。

    bug="overwrite" 是故意注入的旧写法：一条案例只留第一条规则。
    只用于证明 --selftest 的负例会响，正常路径不许用。
    """
    per_rule = {}
    multi = 0
    total = 0
    cand_total = 0
    for c in cases:
        hits = list(c.get("hits", []))
        if bug == "overwrite":
            hits = hits[:1]
        if len(hits) >= 2:
            multi += 1
        seen_rule = set()
        for h in hits:
            rule = h.get("rule", "(未标)")
            st = per_rule.setdefault(rule, {"案例": 0, "得": 0, "失": 0, "不动": 0, "候选": 0})
            if rule not in seen_rule:      # 同一规则在同一案例重复出现只算一个案例
                st["案例"] += 1
                seen_rule.add(rule)
            total += 1
            res, ncand = judge(h, bug=bug)
            st[res] += 1
            st["候选"] += ncand
            cand_total += ncand
    return per_rule, multi, total, cand_total


def report(per_rule, multi, total, cand_total, n_cases):
    print("== 应期记账（单位＝案例→命中集合，不是案例→一条规则）==")
    print("  案例数 %d　记录数 %d　**多规则案例 %d**　候选合计 %d"
          % (n_cases, total, multi, cand_total))
    print("  规则           案例   得   失  不动   候选  均候选")
    for rule in sorted(per_rule):
        st = per_rule[rule]
        avg = (st["候选"] / st["案例"]) if st["案例"] else 0.0
        print("  %-12s %5d %5d %5d %5d %6d  %5.2f"
              % (rule, st["案例"], st["得"], st["失"], st["不动"], st["候选"], avg))
    print("  注1：多规则案例里每条规则独立记分，双命中不合并、不覆盖。")
    print("  注2：**只有均候选相同的两行，得／失才可比**；均候选不同就是在比旋钮。")
    print("  注3：本表不出「命中率」。要出必须写明是按候选数折算（1/均候选）还是 raw。")
    return 0


def selftest(bug=None):
    cases = [
        {"case": "C1", "yongshen": "午火",
         "hits": [{"rule": "L959", "date": "戌日", "结果": "得"},
                  {"rule": "L961", "date": "辰日", "结果": "失"}]},
        {"case": "C2", "yongshen": "午火",
         "hits": [{"rule": "L961", "date": "辰日", "结果": "得"}]},
        {"case": "C3", "yongshen": "午火",
         "hits": [{"rule": "L959", "候选": ["戌日", "申日"], "实际": "戌日"}]},
        # 外部实测反例：上游已判「不动」（相对日明日），同时带了候选集。
        # 旧写法「候选集优先」会把它重算成「失」——49 案实测正是差的这三行。
        {"case": "C4", "yongshen": "午火",
         "hits": [{"rule": "L961", "结果": "不动", "候选": ["辰日"], "实际": "明日"}]},
    ]
    per_rule, multi, total, cand = score(cases, bug=bug)
    miss_rule, _m, _t, _c = score(
        [{"case": "X", "hits": [{"rule": "Rmiss", "候选": ["子日"], "实际": "丑日"}]}], bug=bug)
    checks = [
        ("规则行数为 2（L959 与 L961 都在）", len(per_rule) == 2, "实为 %d" % len(per_rule)),
        ("L959 案例 2／得 2（含候选集命中）",
         per_rule.get("L959", {}).get("案例") == 2 and per_rule.get("L959", {}).get("得") == 2,
         str(per_rule.get("L959"))),
        ("L961 案例 3／得 1／失 1／不动 1",
         per_rule.get("L961", {}).get("案例") == 3
         and per_rule.get("L961", {}).get("失") == 1
         and per_rule.get("L961", {}).get("不动") == 1,
         str(per_rule.get("L961"))),
        ("**显式「不动」不被候选集改写成「失」**",
         per_rule.get("L961", {}).get("不动") == 1, "不动=%s" % per_rule.get("L961", {}).get("不动")),
        ("多规则案例 = 1（旧写法会记成 0）", multi == 1, "实为 %d" % multi),
        ("记录总数 = 5（旧写法会记成 4）", total == 5, "实为 %d" % total),
        ("候选合计 = 6（C1 1＋C2 1＋C1 1＋C3 2＋C4 1）", cand == 6, "实为 %d" % cand),
        ("候选集未命中记「失」，不记不动",
         miss_rule.get("Rmiss", {}).get("失") == 1 and miss_rule.get("Rmiss", {}).get("不动") == 0,
         str(miss_rule.get("Rmiss"))),
    ]
    fails = [(n, d) for n, ok, d in checks if not ok]
    for n, ok, d in checks:
        print("  %s  %s%s" % ("PASS" if ok else "FAIL", n, "" if ok else "  → " + d))

    if bug:
        targeted = [n for n, ok, _ in checks if not ok and
                    ("多规则" in n or "总数" in n or "L961" in n or "显式" in n)]
        print("  [负例] 注入 %s 后 FAIL %d 项，其中针对多规则记账与显式判定的 %d 项"
              % (bug, len(fails), len(targeted)))
        if not targeted:
            print("  [负例] FAIL —— 注入旧写法却没有一条相关判据响：这套自测不会响")
            return 1
        print("  [负例] PASS（说明这几条判据真的会响）")
        return 0

    print("  %d/%d 通过" % (len(checks) - len(fails), len(checks)))
    return 0 if not fails else 1


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", help="案例记账 JSON 路径")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--inject-bug", choices=["overwrite", "cand-override"], default=None,
                    help="仅用于证明负例会响，不许在生产里用")
    args = ap.parse_args(argv)

    if args.selftest:
        return selftest(bug=args.inject_bug)
    if args.inject_bug:
        print("[FAIL] --inject-bug 只能配合 --selftest 使用：生产路径不许注入旧写法")
        return 1
    if not args.json:
        print("[FAIL] 需要 --json 或 --selftest")
        return 2
    try:
        with open(args.json, encoding="utf-8") as f:
            cases = json.load(f)
    except OSError as e:
        print("[FAIL] 读不到：%s" % e)
        return 2
    except json.JSONDecodeError as e:
        print("[FAIL] JSON 解析失败：%s" % e)
        return 2
    per_rule, multi, total, cand = score(cases)
    return report(per_rule, multi, total, cand, len(cases))


if __name__ == "__main__":
    _code = main()
    print("[DONE] yingqi-ledger 结束（exit=%d；这一行不在，就是没跑完）" % _code)
    sys.exit(_code)
