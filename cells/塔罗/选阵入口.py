#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""按问题类别或登记ID查候选阵；只验证和建议，绝不自动抽牌。"""
from __future__ import annotations
import argparse
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
GUIDE = HERE / "选阵与方法来源指南.md"
REGISTRY = HERE / "牌阵登记.json"
ALIAS_IDS = {
    "凯尔特十字": ["tarot_celtic_cross"],
    "马蹄七张": ["horseshoe"],
    "关系七张": ["tarot_relation_seven"],
    "关系（有具体对象）": ["tarot_relation_seven"],
    "二选一": ["fork_six", "tarot_two_choice"],
}
ALLOWED_ASKS = {"self", "other", "relation", "situation", "env"}
MIXED_MISSING = {
    "relationship_seven": "雷诺曼 3 张、神谕 1 张",
    "horseshoe": "雷诺曼 3 张、神谕 1 张",
}


def _load_registry(path=None):
    path = Path(path or REGISTRY)
    return json.loads(path.read_text(encoding="utf-8"))


def _parse_table_row(line):
    if not line.startswith("|"):
        return None
    cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
    if len(cells) != 4 or cells[0] == "你在问什么" or set(cells[0]) <= set("-:"):
        return None
    # 括注描述字段，只有括注外的代码片段才是候选。拼错的 ID 仍报 unregistered。
    candidates = re.sub(r"（[^（）]*）|\([^()]*\)", "", cells[1])
    ids = re.findall(r"`([a-z][a-z0-9_]+)`", candidates)
    if not ids:
        return None
    return {"question": cells[0], "ids": ids, "counts": cells[2], "why": cells[3]}


def _load_table(path=None):
    path = Path(path or GUIDE)
    lines = path.read_text(encoding="utf-8").splitlines()
    in_section = False
    rows = []
    for line in lines:
        if line.startswith("### "):
            in_section = line.startswith("### 1.1 ")
            continue
        if in_section:
            row = _parse_table_row(line)
            if row:
                rows.append(row)
    return rows


def _make_rows(ids, source, why=""):
    return [{"question": source, "ids": list(ids), "why": why}]


def _evaluate_spread(entry, spread_id, base, blocked):
    """Classify one spread: available / blocked / unverified / unregistered."""
    if entry is None:
        return "unregistered", {**base, "status": "unregistered",
                                "reason": "指南ID不在active登记册，禁止使用。"}
    draw = entry.get("draw")
    positions_by_deck = entry.get("positions")
    roles = positions_by_deck.get("tarot") if isinstance(positions_by_deck, dict) else None
    asks = entry.get("asks")
    if not isinstance(draw, dict) or not isinstance(positions_by_deck, dict):
        return "unverified", {**base, "status": "unverified", "reason": "登记缺draw或positions配置。"}
    extras = {deck: count for deck, count in draw.items() if deck != "tarot" and count}
    missing_desc = MIXED_MISSING.get(spread_id)
    if extras:
        desc = missing_desc or "、".join("%s %s 张" % (deck, count) for deck, count in sorted(extras.items()))
        reason = "当前抽牌器只抽塔罗，缺%s；此混合阵不能作为完整阵抽取。" % desc
        if spread_id in blocked:
            reason += "登记册也标记为blocked：" + str(blocked[spread_id])
        return "blocked", {**base, "status": "blocked", "draw": draw,
                           "positionCount": len(roles) if isinstance(roles, list) else None,
                           "reason": reason}
    if spread_id in blocked:
        return "blocked", {**base, "status": "blocked", "draw": draw,
                           "positionCount": len(roles) if isinstance(roles, list) else None,
                           "reason": str(blocked[spread_id])}
    if set(draw) != {"tarot"} or type(draw.get("tarot")) is not int or draw["tarot"] <= 0:
        return "unverified", {**base, "status": "unverified", "reason": "draw格式异常，不放行。"}
    if (not isinstance(roles, list) or not roles or len(roles) != draw["tarot"] or
            not all(isinstance(role, str) and role.strip() for role in roles)):
        return "unverified", {**base, "status": "unverified", "draw": draw,
                              "reason": "登记位名缺失或draw/positions张数不一致。"}
    if (not isinstance(asks, list) or len(asks) != len(roles) or
            not all(isinstance(ask, str) and ask in ALLOWED_ASKS for ask in asks)):
        return "unverified", {**base, "status": "unverified", "draw": draw,
                              "positionCount": len(roles),
                              "reason": "逐位对象asks缺失、长度不符或值不合法；不放行。"}
    return "available", {**base, "status": "available", "draw": draw,
                         "positionCount": len(roles),
                         "reason": "active登记的牌数、位名与asks吻合；这只是候选/可核对性，不代表解读准确。"}


def recommend(question, guide_path=None, registry_path=None):
    question = question.strip()
    try:
        registry = _load_registry(registry_path)
        if (not isinstance(registry, dict) or not isinstance(registry.get('_meta'), dict)
                or not isinstance(registry['_meta'].get('blocked_spreads'), dict)):
            raise ValueError('禁用阵表无效')
        entries = {key: value for key, value in registry.items()
                   if not key.startswith("_") and isinstance(value, dict)}
        rows = _load_table(guide_path)
    except (OSError, ValueError, TypeError) as exc:
        return {"status": "unverified", "question": question,
                "reason": "指南或登记文件缺失/不可解析：%s" % type(exc).__name__,
                "recommendations": [], "confirmationRequired": False,
                "drawInvoked": False}

    blocked = registry.get("_meta", {}).get("blocked_spreads", {})
    if question == "--list":
        table_ids = [spread_id for row in rows for spread_id in row["ids"]]
        recommendations = []
        excluded = []
        for row in rows:
            for spread_id in row["ids"]:
                entry = entries.get(spread_id)
                base = {"id": spread_id, "question": row["question"], "why": row.get("why", ""),
                        "drawInvoked": False}
                _status, _detail = _evaluate_spread(entry, spread_id, base, blocked)
                if _status == "available":
                    recommendations.append(_detail)
                else:
                    excluded.append({"id": spread_id, "status": _status})
        return {"status": "list", "categoryCount": len(rows),
                "spreadCount": len(table_ids), "recommendations": recommendations,
                "excludedCount": len(excluded), "excluded": excluded,
                "confirmationRequired": False, "drawInvoked": False}

    if question in ALIAS_IDS:
        selected_ids = ALIAS_IDS[question]
        source_rows = _make_rows(selected_ids, question, "明确短别名；只展开候选，不合并阵位。")
        specified_id = False
    elif question in entries:
        source_rows = _make_rows([question], question, "调用方已给登记ID。")
        specified_id = True
    else:
        source_rows = [row for row in rows if row["question"] == question]
        if not source_rows:
            return {"status": "unclassified", "question": question,
                    "reason": "未命中指南中的精确问题类别/短别名/登记ID；不猜、不抽牌。",
                    "recommendations": [], "confirmationRequired": False,
                    "drawInvoked": False}
        specified_id = False

    blocked = registry.get("_meta", {}).get("blocked_spreads", {})
    recommendations = []
    for row in source_rows:
        for spread_id in row["ids"]:
            entry = entries.get(spread_id)
            base = {"id": spread_id, "question": row["question"], "why": row.get("why", ""),
                    "drawInvoked": False}
            _status, _detail = _evaluate_spread(entry, spread_id, base, blocked)
            recommendations.append(_detail)

    all_available = bool(recommendations) and all(item["status"] == "available" for item in recommendations)
    return {"status": "candidates" if recommendations else "unverified",
            "question": question, "recommendations": recommendations,
            "confirmationRequired": bool(recommendations) and not specified_id,
            "lockRequired": bool(recommendations) and not specified_id,
            "drawInvoked": False}


def main():
    try:
        import sys
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("question", nargs="?", help="精确类别、登记ID或明确短别名")
    parser.add_argument("--list", action="store_true", help="列出可用阵与被排除的阵")
    args = parser.parse_args()
    if args.list:
        if args.question:
            parser.error("--list 不能与 question 同时给出")
        result = recommend("--list")
    elif args.question is None:
        parser.error("需要给出 question，或用 --list")
    else:
        result = recommend(args.question)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["status"] in ("candidates", "list", "unclassified") else 1


if __name__ == "__main__":
    raise SystemExit(main())
