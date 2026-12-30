# -*- coding: utf-8 -*-
"""正反例测试：对齐 正反例.md 4 正 5 反（以原文倾向表为准）。"""
import sys, pathlib, importlib.util
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = pathlib.Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("ld", str(HERE / "liuren-duanyu.py"))
ld = importlib.util.module_from_spec(spec); spec.loader.exec_module(ld)

def run(name, keti, ns, want, **kw):
    r = ld.judge(keti, ns, **kw)
    ok = r["verdict"] == want
    return ok, f"{'PASS' if ok else 'FAIL'}  {name}: expect={want} got={r['verdict']}  [{r['reason']}]"

CASES = [
    ("正1 元首+毕法1 同向吉", "元首", [1], "吉", {}),
    ("正2 元首+毕法11 凶中有救→条件性", "元首", [11], "条件性", {}),
    ("反1 重审缺末传旺相条件→未定", "重审", [], "未定", {"missing_conditions": ["末传旺相/吉将未定"]}),
    ("反2 三阴+毕法31 课体凶vs毕法吉→条件性", "三阴", [31], "条件性", {}),
    ("正3 元首+毕法1+毕法2 双吉同向→吉", "元首", [1, 2], "吉", {}),
    ("正4 六纯+毕法5 公私分项→条件性", "六纯", [5], "条件性", {}),
    ("反3 元首+毕法7 缺旺禄空亡核验→未定", "元首", [7], "未定", {"missing_conditions": ["旺禄是否空亡未核"]}),
    ("反4 合欢+毕法84 合中犯杀→条件性", "合欢", [84], "条件性", {}),
    ("反5 元首+毕法13 缺时令旺相→条件性", "元首", [13], "条件性", {}),
    ("反6 解离课未见明句→未定", "解离", [], "未定", {}),
    ("反7 条件开关 conditions_ok=False→未定", "六纯", [5], "未定", {"conditions_ok": False}),
]

def main():
    ok = fail = 0
    rows = []
    for name, keti, ns, want, kw in CASES:
        good, line = run(name, keti, ns, want, **kw)
        rows.append(line)
        ok += good; fail += (not good)
    rows += ["", f"合计: {ok} PASS / {fail} FAIL / {ok+fail} 例",
             f"EXIT={0 if fail == 0 else 1}"]
    print("\n".join(rows))
    (HERE / "liuren-duanyu-test-results.txt").write_text("\n".join(rows) + "\n", encoding="utf-8")
    return 0 if fail == 0 else 1

if __name__ == "__main__":
    raise SystemExit(main())
