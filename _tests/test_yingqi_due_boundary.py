# -*- coding: utf-8 -*-
"""Regression: date-only due means end of that local calendar day."""
import contextlib
import datetime
import hashlib
import importlib.util
import io
import pathlib
import tempfile

SOURCE = pathlib.Path(__file__).resolve().parents[1] / "shared-tools" / "yingqi-ledger.py"

class FrozenDate:
    @classmethod
    def today(cls):
        return datetime.date(2026, 12, 16)

def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

def evaluate(mod, due):
    mod.date = FrozenDate
    mod.all_rows = lambda: [{
        "date": "2026-12-15", "seed": "SYNTHETIC", "question": "synthetic only",
        "signal": "synthetic signal", "due": due, "result": "未到",
        "subject": "synthetic"
    }]
    out_due = io.StringIO()
    with contextlib.redirect_stdout(out_due):
        rc_due = mod.cmd_due(None)
    out_stats = io.StringIO()
    with contextlib.redirect_stdout(out_stats):
        rc_stats = mod.cmd_stats(None)
    return rc_due, "已到期但未结算（1 条）" in out_due.getvalue(), rc_stats, out_stats.getvalue()

def check(mod, label, due, expected_overdue):
    due_rc, due_banner, stats_rc, stats_text = evaluate(mod, due)
    exp_rc = 1 if expected_overdue else 0
    exp_stats = "② 到期未结算     1 条" if expected_overdue else "② 到期未结算     0 条"
    assert due_rc == exp_rc, (label, "due rc", due_rc, exp_rc)
    assert due_banner == expected_overdue, (label, "due banner", due_banner)
    assert stats_rc == exp_rc, (label, "stats rc", stats_rc, exp_rc)
    assert exp_stats in stats_text, (label, "stats line", stats_text)
    print(f"PASS {label}: due={due} overdue={expected_overdue} exit={due_rc}")

def main():
    original = SOURCE.read_bytes()
    original_hash = hashlib.sha256(original).hexdigest()
    text = original.decode("utf-8")
    old1 = 'd <= today'
    new1 = 'd < today'
    old2 = 'r["due"] <= today'
    new2 = 'r["due"] < today'
    assert text.count(new1) == 1 and text.count(new2) == 1, "production should contain both fixed comparisons"
    with tempfile.TemporaryDirectory(prefix="yingqi-due-boundary-") as td:
        td = pathlib.Path(td)
        baseline_path = td / "baseline.py"
        candidate_path = td / "candidate.py"
        # Reconstruct the pre-fix behavior only in a disposable file to prove red.
        baseline_text = text.replace(new1, old1).replace(new2, old2)
        assert baseline_text.count(old1) == 1 and baseline_text.count(old2) == 1
        baseline_path.write_text(baseline_text, encoding="utf-8")
        candidate_path.write_bytes(original)
        baseline = load(baseline_path, "baseline")
        candidate = load(candidate_path, "candidate")
        # Red proof: original code wrongly counts a due-today 24:00 item as overdue.
        rc, banner, _, _ = evaluate(baseline, "2026-12-16")
        assert rc == 1 and banner, "baseline did not reproduce the bug"
        print("BASELINE_RED due-today counted overdue (expected repro)")
        check(candidate, "yesterday overdue", "2026-12-15", True)
        check(candidate, "today deadline at 24:00 not overdue", "2026-12-16", False)
        check(candidate, "tomorrow not overdue", "2026-12-17", False)
    assert hashlib.sha256(SOURCE.read_bytes()).hexdigest() == original_hash, "production source changed during test"
    print("PASS 3/3; source SHA-256 unchanged")

if __name__ == "__main__":
    main()
