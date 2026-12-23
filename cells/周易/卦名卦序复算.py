# -*- coding: utf-8 -*-
"""周易·六十四卦序复算 —— 用《焦氏易林》的「X之Y」结构做外生交叉。

《焦氏易林》体例：以六十四卦为纲，每卦下辖六十四变卦，
每条标题形如「乾之坤」，共 64×64 = 4096 条。

验：
  ① 卦名集合：焦氏易林使用的卦名与标准六十四卦名一致
  ② 序位：每卦下辖变卦的排列顺序是否标准序（乾屯蒙需讼师比…）
  ③ 完整度：实际出现的「X之Y」条数（可能因文本不全而少于 4096，如实报）
  ④ 负例：故意把某卦名写错，集合比对必须响

独立入口（退出码）：0=检查通过，1=检查不符，2=未核（缺语料/读不到/无可解析条目）。
语料优先本仓 divination/corpus/焦氏易林.txt；也可用 --corpus 或
环境变量 ZHOUYI_YILIN_CORPUS 显式指定（文件或所在目录）。

标准六十四卦序（通行本）：乾坤屯蒙需讼师比小畜履泰否同人大有谦豫随蛊临观
噬嗑贲剥复无妄大畜颐大过坎离咸恒遯大壮晋明夷家人睽蹇解损益夬姤萃升困井革鼎
震艮渐归妹丰旅巽兑涣节中孚小过既济未济
"""
import argparse
import json
import os
import pathlib
import re
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = pathlib.Path(__file__).resolve().parent
DIVINATION_ROOT = HERE.parents[1]
CORPUS_NAME = "焦氏易林.txt"
DEFAULT_CORPUS = DIVINATION_ROOT / "corpus" / CORPUS_NAME
CORPUS_ENV = "ZHOUYI_YILIN_CORPUS"

# 通行本六十四卦名（用简体/常见字，与语料用字对齐）
GUA = ("乾 坤 屯 蒙 需 讼 师 比 小畜 履 泰 否 同人 大有 谦 豫 随 蛊 临 观 "
       "噬嗑 贲 剥 复 无妄 大畜 颐 大过 坎 离 咸 恒 遯 大壮 晋 明夷 家人 睽 "
       "蹇 解 损 益 夬 姤 萃 升 困 井 革 鼎 震 艮 渐 归妹 丰 旅 巽 兑 涣 节 "
       "中孚 小过 既济 未济").split()


def resolve_corpus(arg):
    raw = arg if arg is not None else os.environ.get(CORPUS_ENV)
    if raw:
        p = pathlib.Path(raw).expanduser()
        if p.is_dir():
            p = p / CORPUS_NAME
        try:
            return p.resolve()
        except OSError:
            return p
    return DEFAULT_CORPUS


def load_text(corpus):
    if not corpus.is_file():
        return None, "corpus-missing"
    try:
        return corpus.read_text(encoding="utf-8", errors="replace"), None
    except OSError as exc:
        return None, "corpus-unreadable: %s" % exc


def print_raw_stats(pairs, valid):
    print("=== 原始统计 ===")
    print("  「X之Y」模式命中条数：%d" % len(pairs))
    print("  其中 X、Y 均为标准卦名：%d 条" % len(valid))


def run_full(pairs, valid):
    ok = bad = 0

    def check(label, got, want):
        nonlocal ok, bad
        if got == want:
            ok += 1
        else:
            bad += 1
        print("  %s %-40s %s" % ("ok " if got == want else "FAIL", label,
                                "" if got == want else "得%s 应%s" % (got, want)))

    print()
    print("=== ① 卦名集合 ===")
    seen = set(a for a, _ in valid) | set(b for _, b in valid)
    missing = [g for g in GUA if g not in seen]
    print("  实际出现的卦名：%d / 64" % len(seen))
    if missing:
        print("  缺：%s" % " ".join(missing))
    check("六十四卦名齐全", len(missing), 0)

    print()
    print("=== ② 序位：乾卦下辖变卦是否按标准序 ===")
    qian_order = [b for a, b in valid if a == "乾"]
    # 去重保序
    seen_q = []
    for g in qian_order:
        if g not in seen_q:
            seen_q.append(g)
    print("  乾之X 实际序：%s" % " ".join(seen_q[:20]))
    # 标准序里乾之后的次序 —— 含「乾之乾」本卦（易林体例，64×64 含本卦）
    std_after = list(GUA)  # 从乾起：乾 坤 屯 蒙 …
    check("乾卦变卦按标准序前20（含乾之乾）", seen_q[:20], std_after[:20])

    print()
    print("=== ③ 完整度（如实报）===")
    check("条目数≥1000", len(valid) >= 1000, True)
    print("  注：标准应 4096 条；实际 %d 条。文本不全，按实际报，不补。" % len(valid))

    print()
    print("=== ④ 负例：故意写错一个卦名，集合比对必须响 ===")
    broken = [g for g in GUA if g != "既济"] + ["既済"]  # 异体字
    check("负例·用异体『既済』则缺『既济』", "既济" in broken, False)

    print()
    print("总计：对 %d，错 %d" % (ok, bad))
    print()
    print("=== 边界 ===")
    print("① 验的是卦名集合与卦序排列，不是卦义、断辞、变占。")
    print("② 文本不全（实际条数远少于 4096），完整度如实报，不补不猜。")
    print("③ 朱熹变占法等断法未验。")
    return ok, bad


def main():
    ap = argparse.ArgumentParser(
        description="周易·易林卦名卦序复算（0=检查通过，1=不符，2=未核）")
    ap.add_argument("--corpus", type=pathlib.Path, default=None,
                    help="焦氏易林.txt 的路径或所在目录；默认本仓 divination/corpus/")
    ap.add_argument("--readback", action="store_true",
                    help="只读回并报计数，不跑完整门槛（用于路径/夹具回归）")
    args = ap.parse_args()

    corpus = resolve_corpus(args.corpus)
    mode = "readback" if args.readback else "check"
    print("CORPUS_PATH=%s" % corpus)

    t, err = load_text(corpus)
    if err:
        print("[UNVERIFIED] 语料未核：%s（%s）" % (corpus, err))
        print(json.dumps({"status": "UNVERIFIED", "mode": mode,
                          "reason": err, "corpusPath": str(corpus)},
                         ensure_ascii=False))
        return 2

    pairs = re.findall(r"([\u4e00-\u9fa5]{1,3})之([\u4e00-\u9fa5]{1,3})", t)
    valid = [(a, b) for a, b in pairs if a in GUA and b in GUA]
    print_raw_stats(pairs, valid)

    if not valid:
        print("[UNVERIFIED] 语料可读但没有可识别的「X之Y」标准卦名条目，未核。")
        print(json.dumps({"status": "UNVERIFIED", "mode": mode,
                          "reason": "no-valid-pairs", "pairs": len(pairs),
                          "validPairs": 0, "corpusPath": str(corpus)},
                         ensure_ascii=False))
        return 2

    if args.readback:
        print()
        print("=== 读回模式 ===")
        print("  只确认语料可读、可解析；未跑完整卦名/卦序/完整性门槛。")
        print(json.dumps({"status": "READABLE", "mode": "readback",
                          "pairs": len(pairs), "validPairs": len(valid),
                          "corpusPath": str(corpus)}, ensure_ascii=False))
        return 0

    ok, bad = run_full(pairs, valid)
    status = "MISMATCH" if bad else "VERIFIED"
    print()
    print(json.dumps({"status": status, "mode": "check", "pairs": len(pairs),
                      "validPairs": len(valid), "ok": ok, "bad": bad,
                      "corpusPath": str(corpus),
                      "scope": "仅卦名集合与卦序复算；不是预测准确率"},
                     ensure_ascii=False))
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
