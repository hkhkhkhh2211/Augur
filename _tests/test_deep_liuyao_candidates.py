# -*- coding: utf-8 -*-
"""合成回归：deep_liuyao 的世爻/多候选/伏藏/旬空豁免，不读真实盘或台账。

用法：
    py -3 -B -X utf8 _tests/test_deep_liuyao_candidates.py
    py -3 -B -X utf8 _tests/test_deep_liuyao_candidates.py <另一份工具.py>
第二式用于拿旧备份当负对照，旧版应有多项 FAIL、exit=1。
"""
import contextlib
import copy
import importlib.util
import io
import sys
from importlib.machinery import SourceFileLoader
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROD = ROOT / "cells" / "六爻" / "deep_liuyao.py"
sys.path.insert(0, str(ROOT / "liuyao" / "engine" / "scripts"))
from liuyao_core import build_chart  # noqa: E402

FIXED = dict(day_ganzhi="庚戌", month_branch="未",
             cast_at="2026-08-04T11:17:00+08:00")


def load_module(path, name):
    path = Path(path).resolve()
    loader = SourceFileLoader(name, str(path))
    spec = importlib.util.spec_from_loader(name, loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


def run_case(module, result):
    old_load = module.load
    module.load = lambda _path: result
    try:
        with contextlib.redirect_stdout(io.StringIO()) as output:
            rc = module.main("synthetic-only.json")
    finally:
        module.load = old_load
    return rc, output.getvalue()


def has_line(output, prefix):
    return any(line.startswith(prefix) for line in output.splitlines())


def test_single_visible_keeps_timing(module):
    chart = build_chart([7] * 6, question_category="career", **FIXED)
    rc, out = run_case(module, chart)
    assert rc == 0, (rc, out)
    assert has_line(out, "用神爻：第4爻 官鬼午"), out
    assert "档位：5 入墓" in out, out
    assert has_line(out, "应期：主取 辰日"), out


def test_travel_uses_shi_candidate(module):
    chart = build_chart([7] * 6, question_category="travel", **FIXED)
    assert chart["analysis"]["yongshenRelative"] == "世爻"
    rc, out = run_case(module, chart)
    assert rc == 0, (rc, out)
    assert has_line(out, "用神爻：第6爻 父母戌"), out
    assert "档位：3 太旺" in out, out
    assert has_line(out, "应期：主取 辰日"), out


def test_two_candidates_same_dang_refuse_and_order_invariant(module):
    chart = build_chart([7, 7, 7, 7, 8, 7], question_category="message", **FIXED)
    rc, out = run_case(module, chart)
    assert rc == 2, (rc, out)
    assert not has_line(out, "应期：") and not has_line(out, "用神爻："), out
    assert has_line(out, "候选1：第3爻"), out
    assert has_line(out, "候选2：第5爻"), out
    assert has_line(out, "候选1条件应期：主取 戌日"), out
    assert has_line(out, "候选2条件应期：主取 丑日"), out
    assert "同档但主备取法不同" in out, out
    reversed_chart = copy.deepcopy(chart)
    reversed_chart["chart"]["lines"].reverse()
    rc_rev, out_rev = run_case(module, reversed_chart)
    assert rc_rev == 2, (rc_rev, out_rev)
    candidates = lambda text: text[text.index("候选共"):]
    assert candidates(out_rev) == candidates(out), "line order changed candidate verdicts"


def test_two_candidates_different_dang_refuse(module):
    chart = build_chart([7, 7, 8, 7, 7, 8], question_category="message", **FIXED)
    rc, out = run_case(module, chart)
    assert rc == 2, (rc, out)
    assert not has_line(out, "应期：") and not has_line(out, "用神爻："), out
    assert "候选1档位：7 月破" in out, out
    assert "候选2档位：3 太旺" in out, out
    assert "分属3/7档" in out, out
    assert "一破一不破" in out, out


def test_one_void_one_solid_shows_both_no_single_date(module):
    chart = build_chart([7, 7, 7, 7, 7, 8], question_category="wealth",
                        day_ganzhi="甲寅", month_branch="申",
                        cast_at="2026-08-04T11:17:00+08:00")
    rc, out = run_case(module, chart)
    assert rc == 2, (rc, out)
    assert not has_line(out, "应期：") and not has_line(out, "用神爻："), out
    assert "候选1档位：1 静" in out, out
    assert "候选2档位：6 逢合" in out, out
    assert has_line(out, "候选1条件应期：主取 子日"), out
    assert has_line(out, "候选2条件应期：主取 申日"), out
    assert "一空一实" in out, out


def test_both_candidates_void_month_break_refuse(module):
    chart = build_chart([7, 7, 8, 8, 7, 7], question_category="career",
                        day_ganzhi="甲辰", month_branch="酉",
                        cast_at="2026-08-04T11:17:00+08:00")
    rc, out = run_case(module, chart)
    assert rc == 2, (rc, out)
    assert not has_line(out, "应期：") and not has_line(out, "用神爻："), out
    assert "候选1未裁：用神旬空又月破" in out, out
    assert "候选2未裁：用神旬空又月破" in out, out
    assert not has_line(out, "候选1档位：") and not has_line(out, "候选2档位："), out


def test_hidden_candidate_not_given_nine_dang_date(module):
    chart = build_chart([7, 8, 8, 6, 7, 8], question_category="relationship",
                        question_perspective="male", **FIXED)
    rc, out = run_case(module, chart)
    assert rc == 2, (rc, out)
    assert has_line(out, "用神伏藏候选：伏神第3爻 妻财午火"), out
    assert "不套档硬报日期" in out, out
    assert not has_line(out, "应期：") and not has_line(out, "用神爻："), out
    assert "档位：" not in out, out


def test_void_exemption_is_applied(module):
    chart = build_chart([7] * 6, question_category="wealth",
                        day_ganzhi="辛亥", month_branch="未",
                        cast_at="2026-08-04T11:17:00+08:00")
    pick = next(line for line in chart["chart"]["lines"]
                if line["sixRelative"] == chart["analysis"]["yongshenRelative"])
    assert pick["isVoid"] and not pick["moving"], pick
    assert sum(s["direction"] == "support"
               for s in pick["strengthEvidence"]["signals"]) > 0, pick
    rc, out = run_case(module, chart)
    assert rc == 0, (rc, out)
    assert "豁免" in out and "再占" in out, out
    assert "档位：6 逢合" in out, out
    assert "档位：8 旬空" not in out, out
    assert has_line(out, "应期：主取 巳日"), out


def test_month_drain_void_is_not_exempted(module):
    chart = build_chart([7, 7, 8, 7, 8, 8], question_category="travel",
                        day_ganzhi="甲寅", month_branch="申",
                        cast_at="2026-08-04T11:17:00+08:00")
    pick = next(line for line in chart["chart"]["lines"] if line.get("isShi"))
    assert pick["isVoid"] and not pick["moving"], pick
    assert pick["monthRelation"] == "generated_by", pick
    rc, out = run_case(module, chart)
    assert rc == 0, (rc, out)
    assert "档位：8 旬空" in out, out
    assert "古法/野鹤两说并存" in out, out
    assert has_line(out, "应期：主取 丑日"), out


def test_missing_calendar_and_missing_yongshen_refuse(module):
    chart = build_chart([7] * 6, question_category="career", **FIXED)
    chart["chart"].pop("monthBranch", None)
    rc, out = run_case(module, chart)
    assert rc == 2 and "缺月建或日辰" in out, (rc, out)
    assert not has_line(out, "档位：") and not has_line(out, "应期："), out
    general = build_chart([7] * 6, question_category="general", **FIXED)
    rc, out = run_case(module, general)
    assert rc == 2 and "取不到用神（无）" in out, (rc, out)
    assert not has_line(out, "应期："), out


def test_missing_file_refuses_without_traceback(module):
    missing = ROOT / "_tests" / "__missing_line5_candidate__.json"
    with contextlib.redirect_stdout(io.StringIO()) as output:
        rc = module.main(str(missing))
    assert rc == 2, rc
    assert "读取盘面失败" in output.getvalue(), output.getvalue()


def test_bad_json_and_non_object_refuse(module):
    import shutil
    import tempfile
    tmp = Path(tempfile.mkdtemp(dir=str(ROOT / "_tests")))
    try:
        bad = tmp / "bad.json"
        bad.write_text("{", encoding="utf-8")
        arr = tmp / "array.json"
        arr.write_text("[]", encoding="utf-8")
        for path in (bad, arr):
            with contextlib.redirect_stdout(io.StringIO()) as output:
                rc = module.main(str(path))
            assert rc == 2, (path.name, rc, output.getvalue())
            assert "未裁" in output.getvalue(), (path.name, output.getvalue())
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


TESTS = [
    ("single_visible_keeps_timing", test_single_visible_keeps_timing),
    ("travel_uses_shi_candidate", test_travel_uses_shi_candidate),
    ("two_same_dang_refuse_and_order_invariant", test_two_candidates_same_dang_refuse_and_order_invariant),
    ("two_different_dang_refuse", test_two_candidates_different_dang_refuse),
    ("one_void_one_solid_shows_both", test_one_void_one_solid_shows_both_no_single_date),
    ("both_candidates_void_break_refuse", test_both_candidates_void_month_break_refuse),
    ("hidden_candidate_no_nine_dang_date", test_hidden_candidate_not_given_nine_dang_date),
    ("void_exemption_is_applied", test_void_exemption_is_applied),
    ("month_drain_void_is_not_exempted", test_month_drain_void_is_not_exempted),
    ("missing_calendar_and_yongshen_refuse", test_missing_calendar_and_missing_yongshen_refuse),
    ("missing_file_refuses", test_missing_file_refuses_without_traceback),
    ("bad_json_and_non_object_refuse", test_bad_json_and_non_object_refuse),
]


def main():
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else PROD
    module = load_module(target, "deep_liuyao_under_test")
    failed = 0
    for name, case in TESTS:
        try:
            case(module)
        except Exception as exc:  # noqa: BLE001
            failed += 1
            print(f"FAIL {name}: {type(exc).__name__}: {exc}")
        else:
            print(f"PASS {name}")
    print(f"SUMMARY {len(TESTS) - failed}/{len(TESTS)} passed; target={target.name}; "
          f"exit={1 if failed else 0}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
