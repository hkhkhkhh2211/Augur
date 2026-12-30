#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""yingqi-ledger.py —— 应验台账：每盘必须落地一条可结算记录。

## 为什么（2026-12-12，主人说「继续找继续解决」时挖出来的）

归档里有 `应验追踪.md`（247 行，**87 条记录**），**9 条已判**（8 中 1 不中）。
但它的最后修改是 **2026-12-08 20:52**。

**而 12-08 之后，我出了 88 个盘/稿文件，一条都没进表。**

台账停下不是「没盘可记」，是**没有落地的动作**——每盘写完就交，没人逼我记一行。
这正是「规则写了不响等于没写」的同一个病。

## 它做什么

1. **append**：给一盘记一行（seed/问题/判断/承诺信号/到期/结果=未到）
2. **due**：列出「已到期但结果还是未到」的行 —— 这是真正要结算的
3. **stats**：只算**已判**的，并且**分开报「独立样本数」与「总条数」**
4. **无 seed 拒收**：没有 seed 就没法回捞原盘，不许记

## 口径（写死，不许中途改）

- **只算已判**：`未到` 一律不进分母。
- **同段关系的连续追问不算独立样本**：同一 seed 或同一「问题主体」只算 1 个独立点。
- **事件级 vs 结果级分开**：短期可验事件（「她两天内不会发消息」）与关系结果
  （「会不会在一起」）**不是一个难度**，混算等于拿加法题当证明。
- **报数必须报：条数 / 已判 / 独立点 / 事件级占比**。少一个数就是挑分母。

## 用法

    py tools/yingqi-ledger.py append --seed 898487 --date 2026-11-23 \
        --q "正缘什么时候相遇" --judge "两到六个月" \
        --signal "换场后遇到新人;到2027-05-23为止有无?" --due 2027-05-23
    py tools/yingqi-ledger.py due
    py tools/yingqi-ledger.py stats

退出码：0 正常；1 due 有到期未结算；2 参数错
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import date

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, os.pardir))
ARCHIVE = os.path.join(ROOT, "archive-卜者-divination-kit", "应验追踪.md")
LIVE = os.path.join(ROOT, "ledger", "yingqi-ledger.jsonl")


def load_archive() -> list[dict]:
    """读归档表（Markdown 表格）。字段按表头顺序。"""
    if not os.path.exists(ARCHIVE):
        return []
    rows = []
    for ln in open(ARCHIVE, encoding="utf-8", errors="replace").read().splitlines():
        s = ln.strip()
        if not s.startswith("|"):
            continue
        c = [x.strip() for x in s.strip("|").split("|")]
        if len(c) < 8:
            continue
        if c[0] in ("日期", "") or set(c[0]) <= set("-: "):
            continue
        rows.append({
            "date": c[0], "seed": c[1], "question": c[2], "judge": c[3],
            "signal": c[4], "due": c[5], "result": c[6], "review": c[7],
            "src": "archive",
        })
    return rows


def load_live() -> list[dict]:
    if not os.path.exists(LIVE):
        return []
    out = []
    for ln in open(LIVE, encoding="utf-8", errors="replace"):
        ln = ln.strip()
        if ln:
            try:
                out.append(json.loads(ln))
            except json.JSONDecodeError:
                pass
    return out


def all_rows() -> list[dict]:
    return load_archive() + load_live()


def is_judged(r: dict) -> bool:
    # 只有终局结果进入准确率分母；partial/void/pending/await_subject_check 均非结算。
    return r.get("result") in ("中", "应验", "应验（当日）", "错", "不中", "未应验")


def subject_of(q: str) -> str:
    """粗提问题主体：同一段关系的连续追问应归为一组。

    **这是「独立样本」的唯一判据**，所以只认最稳定的那几个词。
    刻意不判复杂语义——判不准就退化成「各自独立」，宁可少算也不多算。
    """
    for k in ("娟", "前前任", "前任", "正缘", "项目", "熬夜"):
        if k in q:
            return k
    return q[:8]


def cmd_append(a) -> int:
    if not a.seed:
        print("拒绝：没有 --seed。没 seed 就回捞不到原盘，这条记录不可核。")
        return 2
    if not a.signal or not a.due:
        print("拒绝：必须有 --signal 与 --due。没有可结算信号和到期日，就不是台账是感想。")
        return 2
    os.makedirs(os.path.dirname(LIVE), exist_ok=True)
    rec = {
        "date": a.date or date.today().isoformat(),
        "seed": str(a.seed),
        "question": a.q or "",
        "judge": a.judge or "",
        "signal": a.signal,
        "due": a.due,
        "result": a.result or "未到",
        "review": a.review or "",
        "src": "live",
    }
    with open(LIVE, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print("已记一行：seed=%s 到期=%s 结果=%s" % (rec["seed"], rec["due"], rec["result"]))
    print("落盘：%s" % LIVE)
    return 0


def cmd_due(a) -> int:
    rows = all_rows()
    today = date.today().isoformat()
    pend = []
    for r in rows:
        if is_judged(r):
            continue
        d = r.get("due", "")
        if re.match(r"\d{4}-\d{2}-\d{2}", d) and d < today:
            pend.append(r)
    print("=== 已到期但未结算（%d 条）===" % len(pend))
    for r in pend:
        print("  %s | seed %-10s | 到期 %s" % (r["date"][:10], r["seed"][:10], r["due"]))
        print("     问题：%s" % r["question"][:60])
        print("     信号：%s" % r["signal"][:80])
    if pend:
        print()
        print("这些都该去问主人结算了——台账不结算，就等于没有台账。")
    return 0 if not pend else 1


def cmd_stats(a) -> int:
    """统计。**三态必须分开报，不许并成「未到」。**

    ⚠ 2026-12-12 人格助手抓出的错：
      第一版报「已判 9 ｜ 未到 78」，而 `due` 报「到期未结算 37 条」。
      **「未到」和「到期没结算」是两回事**，我把后两态并成了一态。
      正确的拆分：**已判 9 ／ 到期未结算 37 ／ 未到期 41 = 87**。
      三个数自相矛盾，说明分母定义没写死——这正是我今晚反复犯的那一类。

    **真问题不是「78 条还没到」，是「37 条已经过期、最早 16 天前就该结算」。**
    """
    rows = all_rows()
    today = date.today().isoformat()
    judged = [r for r in rows if is_judged(r)]
    nonterminal = [r for r in rows if not is_judged(r)]
    overdue = [r for r in nonterminal
               if re.match(r"\d{4}-\d{2}-\d{2}", r.get("due", "")) and r["due"] < today]
    future = [r for r in nonterminal if r not in overdue]

    # 独立点：按 subject 去重（只对终局已判记录计算；partial 等非终局状态不进准确率）
    subs = {}
    for r in judged:
        subs.setdefault(subject_of(r["question"]), []).append(r)
    RESULT_WORDS = ("在一起", "复合", "结婚", "会不会成", "关系")
    ev = sum(1 for r in judged if not any(w in r["signal"] for w in RESULT_WORDS))
    rs = len(judged) - ev
    scored = [r for r in judged if r.get("result") in ("中", "应验", "应验（当日）", "错", "不中", "未应验")]

    hit = sum(1 for r in judged if r["result"] in ("中", "应验", "应验（当日）"))
    miss = sum(1 for r in judged if r["result"] in ("错", "不中", "未应验"))
    other = len(judged) - hit - miss
    nonterminal_count = len(nonterminal)

    print("=== 应验台账（三态分开，分母写死）===")
    print("  ① 终局已判      %2d 条" % len(judged))
    print("  ② 到期未结算    %2d 条   ← **这一态才是欠账，必须去问主人**" % len(overdue))
    print("  ③ 未到期/非终局 %2d 条" % len(future))
    print("  ─────────────────────")
    print("     合计         %2d 条   （%d+%d+%d=%d %s）"
          % (len(rows), len(judged), len(overdue), len(future),
             len(judged) + len(overdue) + len(future),
             "✓" if len(judged) + len(overdue) + len(future) == len(rows) else "✗ 对不上"))
    if overdue:
        earliest = min(r["due"] for r in overdue)
        print("  ⚠ 最早的到期日是 %s" % earliest)
    print()
    print("  ── 终局已判分解（准确率只用终局分母）──")
    print("  中/应验 %d ｜ 错/未应验 %d ｜ 其他终局 %d" % (hit, miss, other))
    print("  非终局（partial/pending/void等）%d 条，留在未结栏，不作命中或错" % nonterminal_count)
    print("  独立样本点 %d（按问题主体去重，仅终局）" % len(subs))
    print("  事件级 %d ｜ 结果级 %d" % (ev, rs))
    print()
    if len(subs) < 30:
        print("  ※ 独立点 %d < 30 → **按预注册属未完成，不给准确率结论。**" % len(subs))
    else:
        print("  独立点 %d ≥ 30，可报：%d/%d（%.1f%%）"
              % (len(subs), hit, len(judged), hit * 100 / len(judged)))
    print()
    print("  ── 明细（按主体，只列终局已判）──")
    for k, v in subs.items():
        h = sum(1 for r in v if r["result"] in ("中", "应验", "应验（当日）"))
        m = sum(1 for r in v if r["result"] in ("错", "不中", "未应验"))
        print("    %-12s %d 条，中 %d，错 %d" % (k, len(v), h, m))
    # 有欠账就 exit 1，让调用方（pre-deliver）能拦
    return 0 if not overdue else 1


def cmd_check(a) -> int:
    """交付前检查：这盘有没有进台账。

    **这是人格助手说的「插上那一齿」**：`pre-deliver.py` 是交付唯一入口，
    它现在跑五个检查器，**没有一个是台账**——所以台账可以静默停摆四天。

    判据：稿里出现的 seed，必须在台账里有对应行。
    """
    if not a.draft or not os.path.exists(a.draft):
        print("缺 --draft 或文件不存在：%s" % a.draft)
        return 2
    text = open(a.draft, encoding="utf-8", errors="replace").read()
    rows = all_rows()
    seeds = {str(r["seed"]) for r in rows}

    # 从稿里找 seed。**排除年份**（2026/2027 不是 seed，是日期）。
    # 2026-12-12 第一版把 2026/2027 当成了 seed，是「判据太宽」的老毛病。
    cand = set()
    for m in re.finditer(r"\b(\d{4,10})\b", text):
        s = m.group(1)
        if re.fullmatch(r"20\d\d", s):     # 2019-2035 视为年份，不是 seed
            continue
        cand.add(s)
    hit = [s for s in cand if s in seeds]

    print("=== 交付前：台账检查 ===")
    print("  稿：%s" % os.path.basename(a.draft))
    print("  稿里疑似 seed：%s" % (sorted(cand)[:10] or "（没找到）"))
    print("  台账里有的：%s" % (hit or "（无）"))
    print()
    if hit:
        print("  ✓ 这盘的 seed 在台账里，可以发。")
        return 0
    print("  ✗ **台账里找不到这盘的 seed。**")
    print("GATE=BLOCK")
    print("    「不记就不许交稿」——先跑：")
    print("      py tools/yingqi-ledger.py append --seed <seed> --q \"<问题>\" \\")
    print("          --signal \"<可结算信号 + 到期判据>\" --due <YYYY-MM-DD>")
    return 2


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("append")
    p.add_argument("--seed", required=True)
    p.add_argument("--date")
    p.add_argument("--q", default="")
    p.add_argument("--judge", default="")
    p.add_argument("--signal", required=True)
    p.add_argument("--due", required=True)
    p.add_argument("--result", default="未到")
    p.add_argument("--review", default="")
    p.set_defaults(func=cmd_append)

    p2 = sub.add_parser("due")
    p2.set_defaults(func=cmd_due)

    p3 = sub.add_parser("stats")
    p3.set_defaults(func=cmd_stats)

    p4 = sub.add_parser("check", help="交付前检查：这盘进台账了吗")
    p4.add_argument("--draft", required=True)
    p4.set_defaults(func=cmd_check)

    a = ap.parse_args()
    return a.func(a)


if __name__ == "__main__":
    sys.exit(main())
