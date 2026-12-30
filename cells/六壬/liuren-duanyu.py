# -*- coding: utf-8 -*-
"""六壬断语层 判定入口 v0（候选接线；只出倾向，不出人事细节）。

数据源（同目录，由 Grant 候选表复制）：
  liuren-duanyu-课体.json ← 课体-倾向-候选.json
  liuren-duanyu-毕法.json ← 毕法-条件-倾向-候选.json
底本：六壬大全.norm.txt（课经集 L3516-6195；毕法赋正文 L6451-6500，详解 L6502-7012）。

接口 judge(keti, bifa_ns, *, conditions_ok=True, missing_conditions=())
  → {"verdict": 吉/凶/参半/条件性/未定, "reason": 规则号, "hits":[{source,line,quote/name}]}

四条规则（判据草案.md v0）：
  R1 课体无名 / 未见明句 → 未定
  R2 条件不成立或缺条件 → 未定
  R3 课体与毕法相反 / 原文自身分条件 → 条件性
  R4 多条同向 → 从该倾向（方向杂乱 → 参半）
不改排盘（liuren_public.py 不动）。本文件是人工倾向表上的判定层，
「神将/旺相/空亡」入口未建，调用方须先把条件判清再传 bifa_ns。
"""
import json
import pathlib
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = pathlib.Path(__file__).resolve().parent
KETI = HERE / "liuren-duanyu-课体.json"
BIFA = HERE / "liuren-duanyu-毕法.json"

COND_MARKS = ("条件性", "参半", "若", "或逢", "如逢", "则吉", "则凶", "反", "得生旺", "墓", "空亡", "旺相", "吉则", "凶则")
NEG = ("凶", "不吉", "受屈", "损失", "不利", "困穷", "伤残", "崩颓", "倾", "阻滞", "难成", "流产", "破败", "不享", "多凶")
POS = ("吉", "顺利", "吉庆", "亨通", "荣", "利名", "成就", "昌", "喜", "升", "亨", "吉昌", "得利", "吉验")


def _load():
    k = json.loads(KETI.read_text(encoding="utf-8"))
    b = json.loads(BIFA.read_text(encoding="utf-8"))
    return {x["name"]: x for x in k["items"]}, {x["n"]: x for x in b["laws"]}


def _tag(rec, kind):
    """倾向分类：未定 / 条件性 / 吉 / 凶 / 参半。
    kind='keti' 时倾向串是散文（带条件句多），kind='bifa' 多为「吉：…」标签式。
    """
    t = (rec.get("tendency") or "").strip()
    if not t or t.startswith("未见明句") or (rec.get("quote") or "").strip() == "未见明句":
        return "未定"
    if kind == "bifa":
        if t.startswith("条件性"):
            return "条件性"
        if t.startswith("参半") or t.startswith("吉凶皆成") or t.startswith("凶中有救"):
            return "条件性"
        if t.startswith("利公") or t.startswith("利私"):
            return "条件性"
        if t.startswith("吉") and ("凶" in t or "条件" in t):
            return "条件性"
        if t.startswith("凶") and "吉" in t:
            return "条件性"
        if t.startswith("吉"):
            return "吉"
        if t.startswith("凶"):
            return "凶"
        return "未定"
    # 课体：散文
    if "未见明句" in t:
        return "未定"
    if "吉凶皆成" in t or "吉凶相半" in t:
        return "参半"
    if any(m in t for m in ("则吉", "则凶", "吉则", "凶则", "若", "或逢", "如逢", "获吉", "得吉", "凶去吉随", "变凶为吉", "化凶为吉", "可化")):
        return "条件性"
    neg = any(k in t for k in NEG)
    pos = any(k in t for k in POS)
    if pos and not neg:
        return "吉"
    if neg and not pos:
        return "凶"
    if pos and neg:
        return "条件性"
    return "未定"


def judge(keti, bifa_ns=(), conditions_ok=True, missing_conditions=()):
    kmap, bmap = _load()
    if not conditions_ok or missing_conditions:
        return {"verdict": "未定", "reason": "R2 条件不成立或缺条件",
                "missing": list(missing_conditions), "hits": []}

    kx = kmap.get(keti) or kmap.get(keti.rstrip("课"))
    if kx is None:
        return {"verdict": "未定", "reason": "R1 课体不在 64 课表", "hits": []}
    kd = _tag(kx, "keti")
    hits = [{"source": "课体", "name": kx["name"], "line": kx["evidenceLine"],
             "quote": kx["quote"], "tendency": kx["tendency"], "tag": kd}]
    if kd == "未定":
        return {"verdict": "未定", "reason": "R1 课体未见明句", "hits": hits}

    dirs = [kd]
    for n in bifa_ns:
        bx = bmap.get(int(n))
        if bx is None:
            return {"verdict": "未定", "reason": f"R2 毕法法号 {n} 不在表", "hits": hits}
        bd = _tag(bx, "bifa")
        hits.append({"source": "毕法", "n": bx["n"], "name": bx["name"],
                     "line": bx["line"], "quote": bx["quote"],
                     "tendency": bx["tendency"], "tag": bd})
        dirs.append(bd)

    real = [d for d in dirs if d != "未定"]
    if not real:
        return {"verdict": "未定", "reason": "R2 仅命中未定项", "hits": hits}
    if len(real) < len(dirs):
        # 有一项未定 → 不硬出吉凶
        return {"verdict": "未定", "reason": "R2 有项未定", "hits": hits}

    hard = [d for d in real if d in ("吉", "凶")]
    conds = [d for d in real if d in ("条件性", "参半")]
    if "吉" in hard and "凶" in hard:
        return {"verdict": "条件性", "reason": "R3 课体与毕法相反（吉凶并存）", "hits": hits}
    if conds and hard:
        return {"verdict": "条件性", "reason": "R3 条件项与明确倾向并存 / 原文自身分条件", "hits": hits}
    if conds and not hard:
        return {"verdict": "条件性", "reason": "R3 原文自身分条件", "hits": hits}
    if set(hard) == {"吉"}:
        return {"verdict": "吉", "reason": "R4 多条同向从吉", "hits": hits}
    if set(hard) == {"凶"}:
        return {"verdict": "凶", "reason": "R4 多条同向从凶", "hits": hits}
    return {"verdict": "未定", "reason": "R2 无法归向", "hits": hits}


def main(argv):
    if len(argv) < 2:
        print("用法: liuren-duanyu.py <课体名> [毕法法号 ...]")
        return 2
    r = judge(argv[1], [int(x) for x in argv[2:]])
    print(json.dumps(r, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
