# -*- coding: utf-8 -*-
"""Only terminal outcomes count in accuracy numerators/denominators."""
import contextlib
import importlib.util
import io
import pathlib
import sys

SCRIPT = pathlib.Path(__file__).resolve().parents[1] / "shared-tools" / "yingqi-ledger.py"

def load():
    spec=importlib.util.spec_from_file_location("yingqi_stats_test",SCRIPT)
    mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod); return mod

def main():
    mod=load()
    rows=[
      {"result":"中","question":"事件甲，收到确认","signal":"ordinary event","subject":"甲","due":"2099-01-01"},
      {"result":"错","question":"事件乙，未收到确认","signal":"ordinary event","subject":"乙","due":"2099-01-01"},
      {"result":"partial(2对/1错)","question":"事件丙，部分核验","signal":"ordinary event","subject":"丙","due":"2099-01-01"},
    ]
    mod.all_rows=lambda: rows
    out=io.StringIO()
    with contextlib.redirect_stdout(out): rc=mod.cmd_stats(None)
    text=out.getvalue()
    checks={
      "total_rows_3": "合计" in text and "3 条" in text,
      "judged_rows_2": "① 终局已判" in text and "2 条" in text,
      "overdue_0": "② 到期未结算" in text and "0 条" in text,
      "undecided_partial_in_future_bucket": "③ 未到期/非终局" in text and "1 条" in text,
      "partial_not_hit": "中/应验 1 ｜ 错/未应验 1 ｜ 其他终局 0" in text,
      "small_sample_suppresses_percentage": "独立点 2 < 30" in text and "可报：" not in text,
      "terminal_denominator_only": "其他终局 0" in text and "中/应验 1 ｜ 错/未应验 1" in text,
      "nonterminal_not_hit_counted": "非终局（partial/pending/void等）1 条" in text and "部分命中" not in text,
      "nonterminal_reported": "非终局（partial/pending/void等）1 条" in text,
      "exit_0": rc==0,
    }
    for k,v in checks.items(): print(('PASS' if v else 'FAIL'),k)
    print(text)
    print(f'RESULT={sum(checks.values())}/{len(checks)}')
    return 0 if all(checks.values()) else 1

if __name__=='__main__': raise SystemExit(main())
