# -*- coding: utf-8 -*-
"""六壬深层解读 v2（只读调用生产 cell；隔离目录工作副本）。

用法：py deep_liuren_v2.py --gan 壬 --zhi 申 --jiang 丑 --shi 戌 [--daynight auto|day|night] [--json]
退出码：0 = 已排盘（条件型输出）；2 = 输入非法/未裁（不硬给）；1 = 环境错误。
"""
import argparse
import importlib.util
import json
import pathlib
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

CELL = pathlib.Path(__file__).resolve().parent
CORPUS = pathlib.Path(__file__).resolve().parents[2] / "corpus" / "六壬大全.txt"
LINE_BIFA_BIAN = "行号未核"  # 本版未读 corpus，不编行号


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def wx_of(x, L):
    return L.GAN_WX.get(x) or L.WX[x]


def wangxiang(wx, month_zhi):
    """按月建给五行旺相休囚死。令旺、令生相、生令休、克令囚、令克死。"""
    if month_zhi in "寅卯":
        season = "春"; w, x = "木", "火"
    elif month_zhi in "巳午":
        season = "夏"; w, x = "火", "土"
    elif month_zhi in "申酉":
        season = "秋"; w, x = "金", "水"
    elif month_zhi in "亥子":
        season = "冬"; w, x = "水", "木"
    else:
        season = "四季土"; w, x = "土", "金"
    rest = {"木": "水", "火": "木", "土": "火", "金": "土", "水": "金"}  # 生令者休
    ke = {"木": "金", "火": "水", "土": "木", "金": "火", "水": "土"}   # 克令者囚
    killed = {"木": "土", "火": "金", "土": "水", "金": "木", "水": "火"}  # 令克者死
    table = {w: "旺", x: "相", rest[w]: "休", ke[w]: "囚", killed[w]: "死"}
    return table, season


def xunkong(gan, zhi, L):
    """日干支旬空两支。"""
    g = L.GAN.index(gan); z = L.ZHI.index(zhi)
    head = (z - g) % 12  # 旬首所在支索引
    return [L.ZHI[(head + 10) % 12], L.ZHI[(head + 11) % 12]]


def _tj_module():
    p = CELL / "liuren_tianjiang_public.py"
    if not p.is_file():
        return None
    try:
        return _load("liuren_tianjiang_public", p)
    except Exception:
        return None


def _corpus_lines():
    try:
        return CORPUS.read_text(encoding="utf-8", errors="replace").splitlines()
    except Exception:
        return []


def _find_line(lines, needle):
    for i, s in enumerate(lines, 1):
        if needle in s:
            return i
    return None


def bifa_checks(sanzhuan, sk, kong, tj, tj_ok, lines):
    out = []
    # 法74 三传皆空（「空空如也」/三传皆空亡）
    zhit = all(t in kong for t in (sanzhuan or []))
    ln74 = _find_line(lines, "三传皆空") or _find_line(lines, "空空如也")
    out.append({
        "法": "三传皆空", "条件满足": bool(zhit) if sanzhuan else None,
        "判定": ("命中" if zhit else "NA") if sanzhuan else "NA",
        "说明": "三传每传皆落日旬空亡" if sanzhuan else "未裁三传，不判",
        "出处": f"《六壬大全》L{ln74}" if ln74 else LINE_BIFA_BIAN,
    })
    # 法16 空上乘空：空亡位上乘天空将（以三传与四课上神检；天空将=将名「空」）
    sky = "空"
    hit = None
    if sanzhuan and tj_ok and tj:
        hit = any((t in kong) and tj.get(t) == sky for t in sanzhuan)
    elif sk and tj_ok and tj:
        hit = any((u in kong) and tj.get(u) == sky for (u, d, n) in sk)
    ln16 = _find_line(lines, "空上乘空")
    out.append({
        "法": "空上乘空", "条件满足": bool(hit) if (tj_ok and tj) else None,
        "判定": ("命中" if hit else "NA") if (tj_ok and tj) else "NA",
        "说明": "旬空支上又乘天空将（空+空）" if (tj_ok and tj) else "天将模块未核，不判",
        "出处": f"《六壬大全》L{ln16}" if ln16 else LINE_BIFA_BIAN,
    })
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description="六壬深层解读 v2（隔离副本，只读生产 cell）")
    ap.add_argument("--gan", required=True)
    ap.add_argument("--zhi", required=True)
    ap.add_argument("--jiang", required=True)
    ap.add_argument("--shi", required=True)
    ap.add_argument("--daynight", choices=("auto", "day", "night"), default="auto")
    ap.add_argument("--keti", default=None)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)

    if not (CELL / "liuren_public.py").is_file():
        print(f"环境错误：生产 cell 缺失：{CELL}", file=sys.stderr)
        return 1
    L = _load("liuren_public", CELL / "liuren_public.py")
    if a.gan not in L.GAN or a.zhi not in L.ZHI or a.jiang not in L.ZHI or a.shi not in L.ZHI:
        print("输入错误：干支/月将/时支不合法", file=sys.stderr)
        return 2

    tp = L.tianpan(a.jiang, a.shi)
    sk = L.sike(a.gan, a.zhi, tp)
    r = L.sanzhuan_full(a.gan, a.zhi, a.jiang, a.shi, tp, sk)
    res = {
        "input": f"{a.gan}{a.zhi}日 {a.jiang}将{a.shi}时({a.daynight})",
        "sike": [{"课": n, "上神": u, "下神": d} for (u, d, n) in sk],
        "sanzhuan": None, "qufa": str(r[3]), "keti": None, "resolved": False,
        "tianjiang": {"ok": False, "detail": "天将模块接口未核"},
        "wangxiang": [], "kongwang": [], "bifa": [],
    }
    # 课体名（从取法串识别）
    s = str(r[3] or "")
    for key in ("伏吟", "返吟", "昴星", "遥克", "别责", "八专", "涉害", "比用", "重审", "元首"):
        if key in s:
            res["keti"] = key
            break
    if a.keti:
        res["keti"] = a.keti

    resolved = L.is_resolved(r)
    res["resolved"] = bool(resolved)
    if resolved:
        res["sanzhuan"] = list(r[:3])

    # ① 天将
    TJ = _tj_module()
    tj_map, tj_ok = None, False
    if TJ is not None:
        try:
            shi_for_dn = a.shi
            if a.daynight == "day" and shi_for_dn not in TJ.DAY_HOURS:
                shi_for_dn = "午"
            if a.daynight == "night" and shi_for_dn in TJ.DAY_HOURS:
                shi_for_dn = "子"
            tm, gui, di, fwd, dayn = TJ.tianjiang(a.gan, shi_for_dn, tp)
            tj_map = tm; tj_ok = True
            tj = {
                "ok": True, "贵人": gui, "贵人所临地盘": di, "顺逆": "顺" if fwd else "逆",
                "昼夜": dayn,
                "四课上神天将": [tm.get(u) for (u, d, n) in sk],
                "三传天将": [tm.get(t) for t in (res["sanzhuan"] or [])] if resolved else [],
            }
            res["tianjiang"] = tj
        except Exception as e:
            res["tianjiang"] = {"ok": False, "detail": f"天将模块调用失败：{e}"}

    # ② 旺相：月将+3 = 月建
    mz = L.ZHI[(L.ZHI.index(a.jiang) + 3) % 12]
    table, season = wangxiang(mz, mz)
    res["wangxiang"] = [
        {"位置": f"{n}上神{u}", "五行": wx_of(u, L), "季令": season, "月建": mz, "状态": table[wx_of(u, L)]}
        for (u, d, n) in sk
    ]
    if resolved:
        res["wangxiang"] += [
            {"位置": f"{label}传{t}", "五行": wx_of(t, L), "季令": season, "月建": mz, "状态": table[wx_of(t, L)]}
            for label, t in zip(("初", "中", "末"), res["sanzhuan"])
        ]

    # ③ 空亡
    kong = xunkong(a.gan, a.zhi, L)
    res["kongwang"] = [
        {"位置": f"{n}上神{u}", "支": u, "空": u in kong} for (u, d, n) in sk
    ]
    if resolved:
        res["kongwang"] += [
            {"位置": f"{label}传{t}", "支": t, "空": t in kong}
            for label, t in zip(("初", "中", "末"), res["sanzhuan"])
        ]
    res["空亡"] = kong

    # ④ 毕法候选
    lines = _corpus_lines()
    res["bifa"] = bifa_checks(res["sanzhuan"], sk, kong, tj_map, tj_ok, lines)

    if a.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(f"起课：{res['input']}")
        print("四课：" + "；".join(f"{n} {u}/{d}" for (u, d, n) in sk))
        if resolved:
            print("三传：" + "→".join(res["sanzhuan"]) + f"（{res['qufa']}）")
        else:
            print(f"三传：未裁（{res['qufa']}）")
        print(f"课体：{res['keti'] or '未定'}")
        tj = res["tianjiang"]
        if tj.get("ok"):
            print(f"天将：{tj['昼夜']}贵{tj['贵人']}临{tj['贵人所临地盘']}{tj['顺逆']}布；四课上神天将 "
                  + "、".join(f"{x or '?'}" for x in tj["四课上神天将"])
                  + "；三传天将 " + ("、".join(str(x) for x in tj["三传天将"]) if resolved else "—"))
        else:
            print(f"天将：{tj.get('detail')}")
        print(f"旺相（月建{mz}·{season}）：" + "；".join(f"{x['位置']}{x['五行']}{x['状态']}" for x in res["wangxiang"]))
        print(f"空亡（旬空 {'、'.join(kong)}）：" + "；".join(f"{x['位置']}{'空' if x['空'] else '不空'}" for x in res["kongwang"]))
        print("毕法候选：")
        for b in res["bifa"]:
            print(f"  {b['法']} → {b['判定']}（{b['说明']}；{b['出处']}）")
    # 负例：显式假课体 → exit2 不硬给
    if a.keti and a.keti not in ("重审", "元首", "比用", "涉害", "遥克", "昴星", "别责", "八专", "伏吟", "返吟"):
        return 2
    return 0 if resolved else 2


if __name__ == "__main__":
    raise SystemExit(main())
