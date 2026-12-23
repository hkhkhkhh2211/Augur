"""Audit explicit deterministic chart claims; never grade divination.

2026-12-15 扩（按验收方要求）：
  在原有「显式确定性盘面主张」之上，增加三类**对程序盘事实反写**的检查，
  全部以 chart/analysis 为唯一事实源，不做语义感受评分：
    ① 用神/视角/域：稿里声明的用神、提问视角与盘面路由（questionCategory/
       perspective/yongshenRelative）是否一致；消息问却按婚恋取财官 → 拦。
    ② 生克方向：稿里「X 生/克 Y」的五行方向是否与程序盘面一致（颠倒 → 拦）。
    ③ 回头生克：稿里「X 动化 Y 回头生/克」是否与 changedLine.returnRelation 一致。
  盘面没有可核事实时（如未带盘面、用神未定）记入 `unverified`，**不算通过**。
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

try:  # 与 liuyao_core 同一事实源；从 engine/scripts 直接运行时可用
    from liuyao_core import BRANCH_ELEMENTS, GENERATES, CONTROLS
except Exception:  # pragma: no cover
    BRANCH_ELEMENTS = {}
    GENERATES = {}
    CONTROLS = {}

POSITION = {"初": 1, "二": 2, "三": 3, "四": 4, "五": 5, "上": 6}
RELATIVES = ("父母", "兄弟", "子孙", "妻财", "官鬼")
YONGSHEN_VALUES = RELATIVES + ("世爻",)
BRANCH = "子丑寅卯辰巳午未申酉戌亥"
STEM = "甲乙丙丁戊己庚辛壬癸"
ELEM = "土|木|水|火|金"


def _analysis(response: dict[str, Any]) -> dict[str, Any]:
    a = response.get("analysis") or response.get("deterministicRuleFacts")
    return a if isinstance(a, dict) else {}


def _declared_yongshen(text: str) -> list[str]:
    out: list[str] = []
    pats = [
        r"用神(?:是|为|取|用|立|：|:)?\s*(?:(?:[初二三四五上]|\d)\s*爻)?\s*的?\s*(父母|兄弟|子孙|妻财|官鬼|世爻)",
        r"取\s*(?:[初二三四五上]|\d)?\s*爻?\s*(父母|兄弟|子孙|妻财|官鬼|世爻)\s*为\s*用神",
        r"以\s*(父母|兄弟|子孙|妻财|官鬼|世爻)\s*为\s*用神",
    ]
    for p in pats:
        out.extend(re.findall(p, text))
    return out


def _declared_perspective(text: str) -> set[str]:
    found: set[str] = set()
    if re.search(r"我是男方|男问|男命|男占|男方问", text):
        found.add("male")
    if re.search(r"我是女方|女问|女命|女占|女方问", text):
        found.add("female")
    return found


def _line_element(chart: dict[str, Any], pos: int) -> str | None:
    lines = chart.get("lines") or []
    if 1 <= pos <= len(lines):
        return lines[pos - 1].get("najiaElement")
    return None


def _target_element(chart: dict[str, Any], analysis: dict[str, Any], target: str) -> str | None:
    if target == "世爻":
        return _line_element(chart, int(chart.get("shiPosition") or 0))
    if target == "应爻":
        return _line_element(chart, int(chart.get("yingPosition") or 0))
    if target[0] in POSITION and target.endswith("爻") and len(target) == 2:
        return _line_element(chart, POSITION[target[0]])
    if target == "用神":
        cands = analysis.get("candidates") or []
        if cands:
            return cands[0].get("najiaElement")
        for h in chart.get("hiddenLines") or []:
            if h.get("sixRelative") == analysis.get("yongshenRelative"):
                return h.get("najiaElement")
        return None
    return None


def verify_report(text: str, response: dict[str, Any]) -> dict[str, Any]:
    """Return explicit fact conflicts without judging吉凶、应期 or traditional inference."""
    chart = response.get("chart", response)
    analysis = _analysis(response)
    errors: list[dict[str, object]] = []
    unverified: list[dict[str, object]] = []

    # ---- 原有：显式盘面主张 ----
    for match in re.finditer(r"([初二三四五上])爻(?:为|是|临)?(父母|兄弟|子孙|妻财|官鬼)", text):
        position = POSITION[match.group(1)]
        actual = chart.get("lines", [])[position - 1].get("sixRelative")
        if actual != match.group(2):
            errors.append({"type": "line_relative", "position": position, "claimed": match.group(2), "actual": actual})
    for label, field in (("世", "shiPosition"), ("应", "yingPosition")):
        for match in re.finditer(rf"{label}爻(?:在|居|临)([初二三四五上])爻", text):
            claimed = POSITION[match.group(1)]
            actual = chart.get(field)
            if claimed != actual:
                errors.append({"type": f"{field}", "claimed": claimed, "actual": actual})
    original = (chart.get("originalHexagram") or {}).get("name")
    changed = (chart.get("changedHexagram") or {}).get("name")
    for label, actual in (("本卦", original), ("变卦", changed)):
        match = re.search(rf"{label}(?:为|是|：)\s*([^，。；\s]+)", text)
        if match and actual and match.group(1) != actual:
            errors.append({"type": label, "claimed": match.group(1), "actual": actual})

    # ---- 新增① 用神 / 视角 / 域 ----
    declared_ys = _declared_yongshen(text)
    actual_ys = analysis.get("yongshenRelative")
    category = analysis.get("questionCategory") or (analysis.get("questionContext") or {}).get("domain")
    if declared_ys:
        if actual_ys is None:
            unverified.append({"type": "yongshen", "claimed": sorted(set(declared_ys)),
                               "reason": "盘面路由未定用神（category=%s），无法核" % category})
        else:
            for claimed in sorted(set(declared_ys)):
                if claimed != actual_ys:
                    errors.append({"type": "yongshen_mismatch", "claimed": claimed,
                                   "actual": actual_ys, "category": category})
    if category == "message" and re.search(r"婚恋|婚姻取用|男问婚恋|女问婚恋", text):
        errors.append({"type": "domain_swap", "category": category,
                       "note": "message 域被写成婚恋取用；问消息 ≠ 问婚姻"})
    declared_persp = _declared_perspective(text)
    actual_persp = (analysis.get("questionContext") or {}).get("perspective")
    if declared_persp and actual_persp in ("male", "female"):
        for p in sorted(declared_persp):
            if p != actual_persp:
                errors.append({"type": "perspective_mismatch", "claimed": p, "actual": actual_persp})

    # ---- 新增② 生克方向（干支→世/应/用神/爻） ----
    if BRANCH_ELEMENTS and GENERATES and CONTROLS:
        pat = re.compile(r"([%s]?)([%s])(?:%s)?\s*(生|克)\s*(世爻|应爻|用神|[初二三四五上]爻)"
                         % (STEM, BRANCH, ELEM))
        for m in pat.finditer(text):
            actor = BRANCH_ELEMENTS.get(m.group(2))
            target = _target_element(chart, analysis, m.group(4))
            if actor is None or target is None:
                unverified.append({"type": "shengke_direction", "claimed": m.group(0),
                                   "reason": "盘面取不到对应五行"})
                continue
            kind = m.group(3)
            ok = (GENERATES.get(actor) == target) if kind == "生" else (CONTROLS.get(actor) == target)
            if not ok:
                errors.append({"type": "shengke_direction", "claimed": m.group(0),
                               "actorElement": actor, "targetElement": target,
                               "actual": "生" if GENERATES.get(actor) == target else
                                         ("克" if CONTROLS.get(actor) == target else "无生克")})
        pat_bb = re.compile(r"([%s]?)([%s])(?:%s)?\s*(生|克)\s*(?:[%s]?)([%s])(?:%s)?"
                            % (STEM, BRANCH, ELEM, STEM, BRANCH, ELEM))
        for m in pat_bb.finditer(text):
            actor = BRANCH_ELEMENTS.get(m.group(2))
            target = BRANCH_ELEMENTS.get(m.group(4))
            if actor is None or target is None:
                continue
            ok = (GENERATES.get(actor) == target) if m.group(3) == "生" else (CONTROLS.get(actor) == target)
            if not ok:
                errors.append({"type": "shengke_direction", "claimed": m.group(0),
                               "actorElement": actor, "targetElement": target})

        # ---- 新增③ 回头生克（动爻→变爻 returnRelation） ----
        pat_h = re.compile(r"([%s]?)([%s])(?:%s)?[^\n，。；]{0,6}?化([%s]?)([%s])(?:%s)?"
                           r"[^\n，。；]{0,4}?回头(生|克)" % (STEM, BRANCH, ELEM, STEM, BRANCH, ELEM))
        for m in pat_h.finditer(text):
            b1, b2, kind = m.group(2), m.group(4), m.group(5)
            found = None
            for ln in chart.get("lines") or []:
                if ln.get("najiaBranch") == b1 and ln.get("moving"):
                    cl = ln.get("changedLine") or {}
                    if cl.get("najiaBranch") == b2:
                        found = cl
                        break
            if found is None:
                unverified.append({"type": "return_relation", "claimed": m.group(0),
                                   "reason": "盘面找不到对应的动爻/变爻"})
                continue
            want = "generates_original" if kind == "生" else "controls_original"
            if found.get("returnRelation") != want:
                errors.append({"type": "return_relation", "claimed": m.group(0),
                               "actual": found.get("returnRelation")})

    # ---- 输出 ----
    return {
        "schemaVersion": "fortune-liuyao-fact-audit.v2",
        "accepted": not errors and not unverified,
        "errors": errors,
        "unverified": unverified,
        "scope": "explicit_deterministic_chart_claims_only",
        "unrestricted": ["吉凶判断", "应期推断", "传统取象", "作用链主次"],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Audit explicit chart facts in a completed interpretation")
    parser.add_argument("--chart", required=True, type=Path, help="Unified run JSON or raw chart JSON")
    parser.add_argument("--report", required=True, type=Path, help="Completed Markdown or text interpretation")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    response = json.loads(args.chart.read_text(encoding="utf-8"))
    result = verify_report(args.report.read_text(encoding="utf-8"), response.get("result", response))
    text = json.dumps(result, ensure_ascii=False, indent=2)
    if args.output:
        args.output.write_text(text + "\n", encoding="utf-8")
    else:
        print(text)
    raise SystemExit(0 if result["accepted"] else 2)


if __name__ == "__main__":
    main()
