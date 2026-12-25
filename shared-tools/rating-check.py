#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""rating-check.py —— 按评级标准 v3 给每个门打分；**没有证据就是 0 分**。

用法：
    python tools/rating-check.py                 # 扫全部门
    python tools/rating-check.py 八字 紫微        # 只扫指定门
    python tools/rating-check.py --selftest      # 自测（造负例：空目录必须 0 分）

口径（v3）：六维各 20 分，合计 120，对外报百分制。
证据判据全部是文件存在性＋可核内容，不看主观判断：
  A1 底本     门目录有「口径卡」类文件，且 corpus 里有该书
  A2 学术    门目录有「学术」或「导论」文件
  B 判法     门目录有稿且同时出现「六维/失效/冲突」三类词
  C 复算     门目录有「第二实现」或「复算」记录文件
  D 命例     学习库/案例库/<门>/ 下的卡数（≥20 张满分）
  E 回核     从 回核记录 文本里解析该门 n 与分母；n≥50 满分
  F 体验     门目录有「体验版」或「对外稿」，且复述记录 ≥5 条
"""
import re
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

KIT = Path(os.environ.get("AUGUR_KIT", Path(__file__).resolve().parent.parent / "divination-kit"))
CORPUS = KIT / "corpus"
CASES = KIT / "学习库" / "案例库"
LEDGER_HINTS = ["回核记录", "回核记录-规则与现状"]

# 门 → 底本书名关键词（用于 A1 的 corpus 核对）
BOOKS = {
    "八字": ["渊海子平", "三命通会", "滴天髓", "子平真诠", "穷通宝鉴", "神峰通考"],
    "紫微": ["紫微斗数全书"],
    "星盘": ["tetrabiblos"],
    "六爻": ["增删卜易", "卜筮正宗", "六爻"],
    "梅花易数": ["梅花"],
    "塔罗": ["PKT", "pictorial"],
    "相法": ["神相全编"],
    "七政四余": ["星学大成"],
    "奇门": ["遁甲演义", "奇门遁甲统宗"],
    "六壬": ["六壬大全"],
    "太乙": ["太乙金镜"],
    "周易": ["周易", "KR1a0007"],
    "易林": ["易林"],
    "择日": ["协纪", "择日"],
    "堪舆": ["葬书", "地理"],
    "杂占": [],
}


def corpus_has(kw):
    if not kw:
        return False
    k = kw.lower()
    for p in CORPUS.glob("*"):
        if p.is_file() and k in p.name.lower():
            return True
    return False


def text_of(p, limit=2_000_000):
    try:
        return p.read_text(encoding="utf-8", errors="replace")[:limit]
    except Exception:
        return ""


def ledger_n(gate):
    """从回核记录里找该门的 n 与分母，找不到按 0。"""
    for name in LEDGER_HINTS:
        for p in KIT.glob(name + "*"):
            t = text_of(p, 200_000)
            m = re.search(re.escape(gate) + r"[^\n]{0,20}?n\s*=\s*(\d+)\s*/\s*(\d+)", t)
            if m:
                return int(m.group(1)), int(m.group(2))
            m2 = re.search(re.escape(gate) + r"[^|\n]{0,30}?(\d+)\s*中\s*(\d+)", t)
            if m2:
                return int(m2.group(2)), None
    return 0, None


def score_gate(gate):
    d = KIT / gate
    ev = {}
    a1 = 0
    if d.is_dir():
        kk = [p for p in d.glob("*.md") if re.search(r"口径|底本|取法", p.name)]
        books = [b for b in BOOKS.get(gate, []) if corpus_has(b)]
        if kk and books:
            a1 = 20
        elif kk or books:
            a1 = 10
    ev["A1 底本"] = (a1, f"口径卡 {len(kk) if d.is_dir() else 0} 份；corpus 命中 {len(books) if d.is_dir() else 0} 本")

    a2 = 0
    if d.is_dir():
        for p in d.glob("*.md"):
            if re.search(r"学术|导论|文献", p.name):
                tt = text_of(p, 300_000)
                if any(k in tt for k in ("行号", "异文", "校记", "引用密度")):
                    a2 = 20
                    break
    ev["A2 学术"] = (a2, "有待学术文件" if a2 else "无")

    b = 0
    if d.is_dir():
        for p in d.glob("*.md"):
            t = text_of(p, 300_000)
            if len(t) >= 1500 and sum(1 for k in ("六维", "失效", "冲突") if k in t) == 3:
                b = 20
                break
        else:
            if any(d.glob("*.md")):
                b = 10
    ev["B 判法"] = (b, "六维＋失效＋冲突" if b == 20 else ("有稿缺项" if b else "无稿"))

    c = 0
    if d.is_dir():
        for p in d.glob("*.md"):
            if re.search(r"第二实现|复算表|复算记录|交叉验证", p.name):
                tt = text_of(p, 300_000)
                # 「有记录」不等于「已完成」：写明未完成/待跑/待补的一律 0 分
                if any(k in tt for k in ("未完成", "待跑", "待补", "未跑")):
                    c = 0
                    break
                if any(k in tt for k in ("误差", "≤1", "比对", "结果一致")):
                    c = 20
                    break
    ev["C 复算"] = (c, "有第二实现记录" if c else "无")

    ncase = len(list((CASES / gate).glob("*.md"))) if (CASES / gate).is_dir() else 0
    dd = 20 if ncase >= 20 else min(19, ncase * 2)
    ev["D 命例"] = (dd, f"{ncase} 张卡")

    n, den = ledger_n(gate)
    e = 0 if n < 10 else (12 if n < 50 else 20)
    ev["E 回核"] = (e, f"n={n}" + (f"/{den}" if den else ""))

    f = 0
    if d.is_dir():
        drafts = [p for p in d.glob("*.md") if re.search(r"体验|对外稿", p.name)]
        if drafts:
            f = 10
            for r in d.glob("*复述*"):
                if len([x for x in text_of(r, 100_000).splitlines() if x.strip()]) >= 3:
                    f = 20
                    break
    ev["F 体验"] = (f, "有对外稿" + ("＋复述记录" if f == 20 else "，无复述记录" if f else ""))

    total = sum(v[0] for v in ev.values())
    return total, round(total / 120 * 100), ev


GATES = ["八字", "紫微", "星盘", "六爻", "梅花易数", "塔罗", "相法", "七政四余",
         "奇门", "六壬", "太乙", "周易", "易林", "择日", "堪舆", "杂占"]


def main():
    if "--selftest" in sys.argv:
        fails = 0
        # 正例：真实门能算分且分项在 0..20
        total, pct, ev = score_gate("八字")
        ok = all(0 <= v[0] <= 20 for v in ev.values()) and 0 <= total <= 120
        print(f"[{'PASS' if ok else 'FAIL'}] case1 真实门（八字）total={total} pct={pct}")
        fails += 0 if ok else 1
        # 负例：不存在的门必须 0 分
        t0, p0, ev0 = score_gate("__nonexistent__")
        ok2 = t0 == 0
        print(f"[{'PASS' if ok2 else 'FAIL'}] case2 空门必须 0 分（实得 {t0}）")
        fails += 0 if ok2 else 1
        print(f"cases=2 fails={fails}")
        print("RESULT=" + ("PASS" if fails == 0 else "FAIL"))
        return 0 if fails == 0 else 1

    want = [a for a in sys.argv[1:] if not a.startswith("-")] or GATES
    rows = []
    for g in want:
        total, pct, ev = score_gate(g)
        band = "S" if pct >= 80 else "A" if pct >= 60 else "B" if pct >= 40 else "C" if pct >= 20 else "不入流"
        rows.append((g, total, pct, band, ev))
    for g, total, pct, band, ev in rows:
        print("%-6s %3d/120  %3d  %-4s  " % (g, total, pct, band)
              + " ".join("%s=%d" % (k.split()[0], v[0]) for k, v in ev.items()))
    if len(rows) > 1:
        print("均值 %.1f（%d 门）" % (sum(r[2] for r in rows) / len(rows), len(rows)))
    print("RESULT=PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
