# -*- coding: utf-8 -*-
"""六壬·九法补齐版：伏吟/返吟优先判，再走常规。

原文（《六壬大全》九宗门）：
  八 伏吟法：「伏吟有克还为用，无克刚干柔取辰。迤逦刑之作中末。
            若也自刑为发用，次传颠倒日辰并。次传更复自刑者，冲取末传不论刑。」
  九 返吟法：「返吟有克亦为用，无克别有井栏名。若知六日该无克，丑未同干丁己辛。
            丑日登明未太乙，辰中日末识原因」——登明＝亥，太乙＝巳。
  五 昴星法：「无遥无克昴星穷，阳仰阴俯酉位中」；「刚日先辰而后日，柔日先日而后辰」。

关键：伏吟（月将==时支）、返吟（月将与时支相冲）必须**先判**，
否则会被贼克抢走，得出一张看着正常、其实全错的课。

本文件为 pre-public-engine.py（只读验证器基线）的改版：
  · 删去旧 ZJ / 绝对外仓路径，不再指向任何 Bot Memory；
  · 删去重复的 fuyin/fanyin/maoxing/sanzhuan_full 算法，默认只调
    同目录 liuren_public.py 的 sanzhuan_full（可用 --engine 覆盖）；
  · read_cases 全文与上下文逐字保留（含行首空白、无括号标题、缩写占日）；
  · 统一四元：三传齐全且相符=matched；四元三空带「未裁」=undecided；
    未解析标题单列；引擎返回既非四元也未裁=format invalid（未核）；
  · CLI：全对 exit 0；有硬不符 exit 1；只有未裁 / 未解析 / 缺文件 exit 2；
  · 失败输出带原文行号，同号不合并。
"""
import sys
import re
import pathlib
import argparse
import importlib.util
import json

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = pathlib.Path(__file__).resolve().parent
ENGINE = HERE / "liuren_public.py"

ZHI = "子丑寅卯辰巳午未申酉戌亥"

# 本仓只用已与 B9-3of3 核过 SHA256 的公开底本，按验证器位置定位。
CORPUS = HERE.parents[1] / 'corpus'

# 无括号的标题须另有明确的占事和将时，不能把普通数字行当作分界。
HEADER = re.compile(rf'^\s*(\d{{2,3}})(?:[）)]|(?=[一-龥].*占.*日[{ZHI}]将[{ZHI}]时))')
TIME_PAIR = re.compile(rf'([{ZHI}])将([{ZHI}])时|([{ZHI}])时([{ZHI}])将')
TRANSMISSION = re.compile(
    rf'[父兄财官子鬼]\s*[甲乙丙丁戊己庚辛壬癸空]?([{ZHI}])\s*[贵蛇朱雀六陈龙空虎常玄武阴后]\s*([初中末])'
)


def read_cases(corpus):
    lines = corpus.read_text(encoding='utf-8-sig').splitlines()
    # 按标题出现的次序分段。同号案例保留各自的行号，不按编号合并。
    heads = [(i, match[1]) for i, line in enumerate(lines) if (match := HEADER.match(line))]
    CASES = []
    for k, (i, tag) in enumerate(heads):
        h = lines[i]
        end = heads[k + 1][0] if k + 1 < len(heads) else len(lines)
        pair = TIME_PAIR.search(h)
        if not pair:
            continue
        jiang, shi = (pair[1], pair[2]) if pair[1] else (pair[4], pair[3])
        # 取将时前最后一组明确占日。112 例有「十五日甲午子将卯时」，
        # 仅当干支紧跟日字、紧邻将时时才识别省略的第二个日字。
        prefix = h[:pair.start()]
        day = rf'([甲乙丙丁戊己庚辛壬癸])([{ZHI}])'
        cands = re.findall(day + '日', prefix)
        abbreviated = re.search('日' + day + '$', prefix)
        if abbreviated:
            m3 = abbreviated.groups()
        elif cands:
            m3 = cands[-1]
        else:
            continue
        # 每例只接受初中末各一个值，避免跨行匹配和重复记录静默覆盖。
        values = [(stage, branch) for line in lines[i+1:end]
                  for branch, stage in TRANSMISSION.findall(line)]
        san = dict(values)
        if len(values) != 3 or len(san) != 3:
            continue
        CASES.append({"tag": tag + '）', "sourceLine": i + 1, "gan": m3[0], "zhi": m3[1],
                      "jiang": jiang, "shi": shi,
                      "want": (san["初"], san["中"], san["末"])})
    return CASES, len(heads)


def unparsed_list(corpus, cases):
    """单列未解析标题：按 read_cases 的同一 HEADER 扫描，只报标题行，不改 read_cases。"""
    lines = corpus.read_text(encoding='utf-8-sig').splitlines()
    heads = [(i + 1, match[1] + '）') for i, line in enumerate(lines)
             if (match := HEADER.match(line))]
    known = {c["sourceLine"] for c in cases}
    return [(ln, tag) for ln, tag in heads if ln not in known]


def load_engine(path):
    spec = importlib.util.spec_from_file_location("liuren_public", str(path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def is_quad(r):
    return isinstance(r, (tuple, list)) and len(r) == 4


def _valid_branch(x):
    return isinstance(x, str) and len(x) == 1 and x in ZHI


def classify_result(got, want):
    """把一次 sanzhuan_full 结果归类：matched / undecided / invalid / mismatch。

    · 四元、三传皆合法地支且等于期望 → matched
    · 四元、三传三空、第 4 项含「未裁」 → undecided（方法给不出，不是失败）
    · 其它任何非四元、部分空、非地支、三空却不带未裁 → invalid（格式非法，未核）
    · 四元、三传合法地支但不等于期望 → mismatch（硬不符）
    """
    if not is_quad(got):
        return "invalid"
    g = tuple(got[:3])
    note = str(got[3]) if len(got) > 3 else ""
    if g == (None, None, None) and "未裁" in note:
        return "undecided"
    if not all(_valid_branch(x) for x in g):
        return "invalid"
    return "matched" if g == want else "mismatch"


def main():
    ap = argparse.ArgumentParser(description="公共古籍三传复算，0全对、1硬不符、2未核")
    ap.add_argument("--engine", type=pathlib.Path, default=ENGINE)
    ap.add_argument("--corpus", type=pathlib.Path, default=CORPUS / "六壬断案.txt")
    args = ap.parse_args()

    missing = [str(path) for path in (args.engine, args.corpus) if not path.is_file()]
    if missing:
        print(json.dumps({"status": "UNVERIFIED", "missingPaths": missing}, ensure_ascii=False))
        return 2

    try:
        L = load_engine(args.engine)
        CASES, headers = read_cases(args.corpus)
    except Exception as exc:
        print(json.dumps({"status": "UNVERIFIED", "enginePath": str(args.engine),
                          "corpusPath": str(args.corpus), "error": str(exc)}, ensure_ascii=False))
        return 2

    if not CASES:
        print(json.dumps({"status": "UNVERIFIED", "headers": headers,
                          "parsed": 0, "reason": "没有可复算案例"}, ensure_ascii=False))
        return 2

    try:
        print("可解析三传的案例：%d" % len(CASES))
        matched = mismatched = undecided = invalid = 0
        fails = []
        undec = []
        for c in CASES:
            tp = L.tianpan(c["jiang"], c["shi"])
            sk = L.sike(c["gan"], c["zhi"], tp)
            got = L.sanzhuan_full(c["gan"], c["zhi"], c["jiang"], c["shi"], tp, sk)
            kind = classify_result(got, c["want"])
            if kind == "matched":
                matched += 1
            elif kind == "undecided":
                undecided += 1
                note = str(got[3]) if is_quad(got) and len(got) > 3 else ""
                undec.append((c["sourceLine"], c["tag"], note, c["want"], c["jiang"], c["shi"]))
            elif kind == "invalid":
                invalid += 1
                fails.append((c["sourceLine"], c["tag"], got, c["want"], c["jiang"], c["shi"]))
            else:
                mismatched += 1
                fails.append((c["sourceLine"], c["tag"], tuple(got[:3]), c["want"], c["jiang"], c["shi"]))
    except Exception as exc:
        print(json.dumps({"status": "UNVERIFIED", "parsed": len(CASES),
                          "error": str(exc), "enginePath": str(args.engine),
                          "corpusPath": str(args.corpus)}, ensure_ascii=False))
        return 2

    unparsed = unparsed_list(args.corpus, CASES)
    print("三传匹配 %d / %d，不符 %d，未裁 %d，格式非法 %d，未解析 %d"
          % (matched, len(CASES), mismatched, undecided, invalid, len(unparsed)))
    for ln, tag, g, w, j, s in fails:
        print("  L%d %s 我=%s 原文=%s （将%s时%s）" % (ln, tag, g, w, j, s))
    for ln, tag, note, w, j, s in undec:
        print("  L%d %s 未裁 原文=%s （将%s时%s） %s" % (ln, tag, w, j, s, note))
    for ln, tag in unparsed:
        print("  L%d %s 未解析" % (ln, tag))

    if mismatched:
        code = 1
        status = "MISMATCH"
    elif invalid or undecided or unparsed:
        code = 2
        status = "UNVERIFIED"
    else:
        code = 0
        status = "MATCH"

    print(json.dumps({"status": status, "headers": headers, "parsed": len(CASES),
                      "matched": matched, "mismatched": mismatched, "undecided": undecided,
                      "invalid": invalid, "unparsed": len(unparsed),
                      "scope": "仅原文三传地支对照", "enginePath": str(args.engine),
                      "corpusPath": str(args.corpus)}, ensure_ascii=False))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
