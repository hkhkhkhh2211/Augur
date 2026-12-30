# -*- coding: utf-8 -*-
"""Spec tests for the question-to-spread lookup boundary; never invokes drawing."""
import importlib.util
from pathlib import Path

HERE = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("spread_entry", HERE / "选阵入口.py")
module = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(module)


def check(label, condition):
    print(("PASS" if condition else "FAIL"), label)
    if not condition:
        raise AssertionError(label)


def run():
    listed = module.recommend("--list")
    check("--list returns table", listed["status"] == "list")
    check("32 categories / 45 IDs", listed["categoryCount"] == 32 and listed["spreadCount"] == 45)
    check("list excludes blocked and unverified spreads", all(x["status"] == "available" for x in listed["recommendations"]))
    check("all listed candidates are non-draw", all(not x["drawInvoked"] for x in listed["recommendations"]))
    import subprocess, sys
    cli = subprocess.run([sys.executable, "-B", str(HERE / "选阵入口.py"), "--list"], capture_output=True, text=True, encoding="utf-8")
    check("CLI --list works without question positional", cli.returncode == 0 and '"status": "list"' in cli.stdout)

    pure = module.recommend("tarot_relation_seven")
    check("registered id lookup", pure["recommendations"][0]["id"] == "tarot_relation_seven")
    check("pure relation passes asks validation", pure["recommendations"][0]["status"] == "available")

    alias = module.recommend("凯尔特十字")
    check("Celtic alias resolves one id", [x["id"] for x in alias["recommendations"]] == ["tarot_celtic_cross"])
    check("Celtic alias no draw", alias["drawInvoked"] is False)

    two = module.recommend("二选一")
    check("multi candidate stays separate", [x["id"] for x in two["recommendations"]] == ["fork_six", "tarot_two_choice"])
    check("multi candidate needs explicit lock", two["confirmationRequired"] is True)

    for name in ("relationship_seven", "horseshoe"):
        out = module.recommend(name)["recommendations"][0]
        check(name + " is blocked", out["status"] == "blocked")
        check(name + " names both missing deck counts",
              "雷诺曼 3 张" in out["reason"] and "神谕 1 张" in out["reason"])
        check(name + " never draws", out["drawInvoked"] is False)

    ids = [r['id'] for r in listed['recommendations'] + listed['excluded']]
    check('guide matches registry exactly', set(ids) == {k for k in module._load_registry() if not k.startswith('_')})
    check('metadata excluded; unknown id preserved', module._parse_table_row('| 问 | `typo`（`asks` 缺） | 3 | 说明 |')['ids'] == ['typo'])
    check('presence roles', module._load_registry()['presence_partner_seven']['asks'] ==
          'env other situation self situation self relation'.split())
    check('presence available', module.recommend('presence_partner_seven')['recommendations'][0]['status'] == 'available')
    check('timing unverified', module.recommend('tarot_timing_three')['recommendations'][0]['status'] == 'unverified')

    unknown = module.recommend("我想知道她心里到底怎么想")
    check("unmapped question remains unclassified", unknown["status"] == "unclassified")
    check("unmapped question never draws", unknown["drawInvoked"] is False)

    unregistered = module.recommend("not_a_registered_spread")
    check("unknown id does not guess", unregistered["status"] == "unclassified")

    missing = module.recommend("__test_missing_files__", guide_path=HERE / "missing-guide.md")
    check("missing guide fails closed", missing["status"] == "unverified" and missing["drawInvoked"] is False)
    print("RESULT=PASS")


if __name__ == "__main__":
    run()
