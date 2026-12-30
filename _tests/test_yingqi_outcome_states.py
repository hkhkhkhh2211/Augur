# -*- coding: utf-8 -*-
"""Only terminal prediction outcomes belong in the accuracy denominator."""
import importlib.util
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "shared-tools" / "yingqi-ledger.py"

def load():
    spec = importlib.util.spec_from_file_location("yingqi_outcome_test", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

def main():
    mod = load()
    expected = {
        "中": True,
        "应验": True,
        "应验（当日）": True,
        "错": True,
        "不中": True,
        "未应验": True,
        "未到": False,
        "": False,
        "?": False,
        "partial(2对/1错)": False,
        "pending": False,
        "await_subject_check": False,
        "void(误占·对象读错)": False,
    }
    failures = []
    for state, want in expected.items():
        got = mod.is_judged({"result": state})
        ok = got is want
        print(f"{'PASS' if ok else 'FAIL'} state={state!r} judged={got} expected={want}")
        if not ok:
            failures.append(state)
    print(f"RESULT={len(expected)-len(failures)}/{len(expected)}")
    return 1 if failures else 0

if __name__ == "__main__":
    sys.exit(main())
