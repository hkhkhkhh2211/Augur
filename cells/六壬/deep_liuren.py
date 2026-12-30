# -*- coding: utf-8 -*-
"""六壬深层解读入口 v0（只读调用 liuren_public / liuren-duanyu，不改生产）。

用法：
  py deep_liuren.py --gan 壬 --zhi 申 --jiang 丑 --shi 戌
  py deep_liuren.py --gan 戊 --zhi 申 --jiang 子 --shi 申
  可选：--bifa 89 90（调用方已验条件的毕法法号）；--keti 课体名（自检/负例）；
        --evidence-line L999999（负例注入，模拟表里行号不存在）；--json

流程：
  1) liuren_public 起天地盘/四课/三传/取法 → 归一为 10 课体之一；
  2) liuren-duanyu.judge(课体[, 毕法]) 查倾向；课体不在表 → 未定；
  3) 逐条核对出处行号：六壬大全.txt 行数内，且 quote 命中该行区间；不命中 → 未定；
  4) 输出四课/三传/课体/取法 +「课体→人事」白话 + 出处 L 号。

退出码：0 = 已定（含条件性）；2 = 未定（负例/缺依据，不硬给）；1 = 输入或环境错误。
"""
import argparse
import importlib.util
import json
import pathlib
import re
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

_HERE_DIR = pathlib.Path(__file__).resolve().parent
_ROOT_REL = pathlib.Path(__file__).resolve().parents[3]
DEFAULT_CELL = str(_HERE_DIR)
DEFAULT_CORPUS = str(_ROOT_REL / "divination" / "corpus" / "六壬大全.txt")

# 10 个覆盖课体：显示名 → 断语表键名
KETI_TABLE = {
    "重审": "重审", "元首": "元首", "比用": "知一", "涉害": "涉害",
    "遥克": "遥克", "昴星": "昴星", "别责": "别责", "八专": "八专",
    "伏吟": "伏吟", "返吟": "返吟",
}
ALIAS = {"知一": "比用", "比用": "比用", "知一课": "比用"}

PLAIN = {
    "重审": "事情从下面/内部顶上来，开头别扭、费劲，扛过去才成；后头有救就转好，没救就一路难。",
    "元首": "上面压下面、顺着规矩走，常事多顺；原文把它当元吉第一课，但前提是余课无克、不是乱动。",
    "比用": "两条路都能走时，挑跟日干同阴阳的那条；事在近处、找同路人，别贪远。",
    "涉害": "事多阻、走得慢，要过几道关才拿得到；神将凶则灾深，吉则忧浅。",
    "遥克": "隔着人、隔着事使力，声势有、劲道薄；话可以说得漂亮，兑现时偏虚。",
    "昴星": "四课无克又无遥，路路不通，宜守不宜动；关梁闭塞，硬闯容易卡住。",
    "别责": "课不全，另找一处借力；事有缺、财物不全，靠人情或合神凑，先天不齐。",
    "八专": "干支同位，事集中不散；进还是退看日之阴阳，利合不利分，也容易牵扯口舌。",
    "伏吟": "盘全不动，静中有动；宜守旧待新，谨慎就不出错，自己折腾反而坏事。",
    "返吟": "十二神全冲，来回反复、得失不定；利于复旧事，不利新开一摊。",
}

# 课体名归一：从 liuren_public 的取法串里认出课体
def norm_keti(note):
    s = str(note or "")
    for key in ("伏吟", "返吟", "昴星", "遥克", "别责", "八专", "涉害"):
        if key in s:
            return key
    if "比用" in s:
        return "比用"
    if "重审" in s:
        return "重审"
    if "元首" in s:
        return "元首"
    return None


def _load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _parse_lines(ev):
    return [int(x) for x in re.findall(r"\d+", str(ev or ""))]


def check_evidence(record, corpus_lines, *, kind):
    """核对出处：行号在文件内且 quote 命中行区间。返回 (ok, lines, note)。"""
    if kind == "keti":
        ev = record.get("evidenceLine")
        quote = (record.get("quote") or "").strip()
    else:
        ev = record.get("line")
        quote = (record.get("quote") or "").strip()
    ns = _parse_lines(ev)
    if not ns:
        return False, [], f"行号缺失或无法解析：{ev!r}"
    if any(n < 1 or n > len(corpus_lines) for n in ns):
        return False, ns, f"行号超出六壬大全范围（1..{len(corpus_lines)}）：{ev}"
    lo, hi = min(ns), max(ns)
    span = "\n".join(corpus_lines[lo - 1:hi])
    if not quote or quote == "未见明句":
        return False, ns, f"该条 quote 为「未见明句」，无可核原文：{ev}"
    if quote not in span:
        return False, ns, f"quote 未命中 L{lo}-L{hi}：{quote[:30]}…"
    return True, ns, f"L{lo}-L{hi} quote 命中"


def bifa_candidates(keti_name, bmap, limit=6):
    """关键词候选：毕法名称/条件里出现课体名。只列候选，不擅自纳入判定。"""
    keys = {keti_name}
    if keti_name in ALIAS:
        keys.add(ALIAS[keti_name])
    out = []
    for x in bmap.values():
        hay = f"{x.get('name', '')} {x.get('condition', '')}"
        if any(k in hay for k in keys):
            out.append(x)
    return out[:limit]


def main(argv=None):
    ap = argparse.ArgumentParser(description="六壬深层解读（只读）")
    ap.add_argument("--gan", required=True)
    ap.add_argument("--zhi", required=True)
    ap.add_argument("--jiang", required=True)
    ap.add_argument("--shi", required=True)
    ap.add_argument("--bifa", nargs="*", type=int, default=[])
    ap.add_argument("--keti", default=None, help="覆盖课体名（自检/负例）")
    ap.add_argument("--evidence-line", default=None, help="负例注入：覆盖课体出处行号")
    ap.add_argument("--cell", default=DEFAULT_CELL)
    ap.add_argument("--corpus", default=DEFAULT_CORPUS)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)

    cell = pathlib.Path(a.cell)
    corpus = pathlib.Path(a.corpus)
    if not (cell / "liuren_public.py").is_file() or not (cell / "liuren-duanyu.py").is_file():
        print(f"环境错误：六壬 cell 不完整：{cell}", file=sys.stderr)
        return 1
    if not corpus.is_file():
        print(f"环境错误：底本缺失：{corpus}", file=sys.stderr)
        return 1

    L = _load_module("liuren_public", cell / "liuren_public.py")
    D = _load_module("liuren_duanyu", cell / "liuren-duanyu.py")
    corpus_lines = corpus.read_text(encoding="utf-8", errors="replace").splitlines()
    kmap, bmap = D._load()

    if a.gan not in L.GAN or a.zhi not in L.ZHI or a.jiang not in L.ZHI or a.shi not in L.ZHI:
        print("输入错误：干支/月将/时支不合法（干∈甲乙丙丁戊己庚辛壬癸，支∈十二地支）", file=sys.stderr)
        return 1

    tp = L.tianpan(a.jiang, a.shi)
    sk = L.sike(a.gan, a.zhi, tp)
    r = L.sanzhuan_full(a.gan, a.zhi, a.jiang, a.shi, tp, sk)

    res = {
        "input": f"{a.gan}{a.zhi}日 {a.jiang}将{a.shi}时",
        "sike": [{"up": u, "down": d, "name": n} for (u, d, n) in sk],
        "sanzhuan": None, "qufa": str(r[3]), "keti": None, "keti_key": None,
        "verdict": "未定", "reason": None, "hits": [], "plain": None,
        "bifa_candidates": [], "verified": [],
    }

    if not L.is_resolved(r):
        res["reason"] = f"起课未裁：{r[3]}"
        return _emit(a, res, 2)

    res["sanzhuan"] = list(r[:3])
    k_norm = norm_keti(r[3])
    if a.keti:
        k_norm = a.keti
    res["keti"] = k_norm
    if k_norm is None:
        res["reason"] = "无法从取法串识别课体名 → 未定"
        return _emit(a, res, 2)

    table_key = KETI_TABLE.get(k_norm) or k_norm
    res["keti_key"] = table_key

    j = D.judge(table_key, list(a.bifa), conditions_ok=True)
    res["verdict"], res["reason"], res["hits"] = j["verdict"], j["reason"], j["hits"]
    if j["verdict"] == "未定":
        res["plain"] = None
        return _emit(a, res, 2)

    # 逐条核对出处行号（课体 + 判中找到的条目）
    krec = kmap.get(table_key)
    if krec is None:
        res["verdict"], res["reason"] = "未定", "R1 课体不在 64 课表"
        return _emit(a, res, 2)
    if a.evidence_line:
        krec = dict(krec, evidenceLine=a.evidence_line)

    problems = []
    ok, ns, note = check_evidence(krec, corpus_lines, kind="keti")
    if not ok:
        problems.append(f"课体出处 {table_key}：{note}")
    else:
        res["verified"].append({"source": "课体", "name": krec["name"], "lines": ns, "check": note})

    for n in a.bifa:
        bx = bmap.get(int(n))
        if bx is None:
            problems.append(f"毕法法号 {n} 不在表")
            continue
        okb, nsb, noteb = check_evidence(bx, corpus_lines, kind="bifa")
        if not okb:
            problems.append(f"毕法出处 #{n}：{noteb}")
        else:
            res["verified"].append({"source": "毕法", "n": int(n), "name": bx["name"],
                                    "lines": nsb, "check": noteb})

    if problems:
        res["verdict"], res["reason"] = "未定", "出处核对失败：" + "；".join(problems)
        res["plain"] = None
        return _emit(a, res, 2)

    # 白话：课体→人事
    disp = "比用" if table_key == "知一" else table_key
    tend = (krec.get("tendency") or "").strip()
    res["plain"] = (
        f"{disp}课：{PLAIN.get(disp, tend)}"
        f"（表内原文倾向：{tend}；出处《六壬大全》{krec['evidenceLine']}「{krec['quote']}」）。"
        f"倾向标签：{j['verdict']}（{j['reason']}）；此为课体本象，神将旺相空亡未验，不作定断。"
    )
    res["bifa_candidates"] = [
        {"n": x["n"], "name": x["name"], "line": x["line"], "condition": x.get("condition", ""),
         "tag": D._tag(x, "bifa"), "note": "关键词命中，条件未验，未纳判定"}
        for x in bifa_candidates(table_key, bmap)
    ]
    return _emit(a, res, 0)


def _emit(a, res, code):
    if a.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return code
    print(f"起课：{res['input']}")
    print("四课：" + "；".join(f"{x['name']} {x['up']}/{x['down']}" for x in res["sike"]))
    if res["sanzhuan"]:
        print("三传：" + "→".join(res["sanzhuan"]))
    print(f"取法：{res['qufa']}")
    print(f"课体：{res['keti'] if res['keti'] else '未定'}"
          + (f"（断语表键：{res['keti_key']}）" if res.get("keti_key") and res["keti_key"] != res["keti"] else ""))
    print(f"倾向：{res['verdict']}（{res['reason']}）")
    if res["plain"]:
        print("课体→人事：" + res["plain"])
    else:
        print(f"课体→人事：未定——{res['reason']}")
    for v in res["verified"]:
        if v["source"] == "课体":
            print(f"出处核对：课体 {v['name']} {v['check']}")
        else:
            print(f"出处核对：毕法 #{v['n']} {v['name']} {v['check']}")
    if res["bifa_candidates"]:
        print("毕法候选（关键词命中，条件未验，未纳判定）：" + "；".join(
            f"#{x['n']} {x['name']} {x['line']} [{x['tag']}]" for x in res["bifa_candidates"]))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
