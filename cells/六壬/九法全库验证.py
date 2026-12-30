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
  · read_cases 保留实录输入和初中末；有行证的缺项另标来源，冲突双算；
  · 统一四元：三传齐全且相符=matched；四元三空带「未裁」=undecided；
    未解析标题单列；引擎返回既非四元也未裁=format invalid（未核）；
  · CLI：全对 exit 0；有硬不符或校读复算失败 exit 1；源冲突 / 未裁 / 未解析 / 缺文件 exit 2；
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

# 本仓公开转录，定位按 UTF-8 行号。异本只用于有明确对应关系的条目。
CORPUS = HERE.parents[1] / 'corpus'
GAN = '甲乙丙丁戊己庚辛壬癸'

# 《断案》题头行 → 题头锚、同案内证、《壬占汇选》将时行、同案题头、初传行、校读类型。
# 不在这里存三传答案。异本题头、四课、三传从文本独立提取，绝不试转将时择优。
LINKS = {
    368: ('37）时生己酉年', '宅后逼山', 3930, 3930, 3933, '异本补题'),
    454: ('46）应秀才', '月将必不同', 1108, 1108, 1111, '异本补题'),
    623: ('62）邵二十一公', '同此数', 1272, 1272, 1274, '异本补题'),
    1005: ('99）李大夫', '末申作后', 51, 51, 53, '六亲栏异字'),
    1219: ('120）刘监仓', '传从火上起，支上与末传寅', 1068, 1068, 1070, '传序冲突'),
    1341: ('132）章监税', '童监税与妻家', 2618, 2627, 2630, '将时冲突'),
    1392: ('137）张克用', '独足', 4765, 4765, 4768, '将时冲突'),
    1466: ('144）汪五公', '与汪五公同月将日时', 1445, 1453, 1455, '同月将日时'),
    1487: ('146）刘一翁', '与刘判官同月将日时', 1370, 1378, 1380, '同月将日时'),
    1510: ('148）何学录', '前课二十二岁', 2882, 2891, 2894, '同课参照'),
    1990: ('197）同日酉将午时', '其子再占', 1027, 1027, 1029, '同日补日'),
    2137: ('208）林文', '木局生干上午火', 2285, 2285, 2288, '将时冲突'),
}

# 无括号的标题须另有明确的占事和将时，不能把普通数字行当作分界。
HEADER = re.compile(rf'^\s*(\d{{2,3}})(?:[）)]|(?=[一-龥].*占.*日[{ZHI}]将[{ZHI}]时))')
TIME_PAIR = re.compile(rf'([{ZHI}])将([{ZHI}])时|([{ZHI}])时([{ZHI}])将')
TRANSMISSION = re.compile(
    rf'[父兄财官子鬼]\s*[甲乙丙丁戊己庚辛壬癸空]?([{ZHI}])\s*[贵蛇朱雀六陈龙空虎常玄武阴后]\s*([初中末])'
)


def inputs(title):
    pair = TIME_PAIR.search(title)
    if not pair:
        return None
    js = pair[1] + pair[2] if pair[1] else pair[4] + pair[3]
    prefix = title[:pair.start()]
    day = rf'[{GAN}][{ZHI}]'
    # 112 例有「十五日甲午子将卯时」。不能把生年、纪事日当占日。
    dates = re.findall(day + '(?=日)', prefix)
    short = re.search('日(' + day + ')$', prefix)
    return short[1] + js if short else dates[-1] + js if dates else None


def parallel_record(ref, link, block, previous):
    """锁定异本题头，核两书四课上下八字。输入校读不调用三传算法。"""
    _, anchor, dayline, head, first, kind = link
    if anchor not in '\n'.join(block) or len(ref) < first + 2:
        return None
    args = inputs(ref[dayline-1])
    if not args or (head != dayline and not re.search('同得此课|同得是课|同年月日时', ref[head-1])):
        return None
    if kind.startswith('同'):
        before = inputs(previous)
        if not before or (kind == '同日补日' and before[:2] != args[:2]):
            return None
        if kind != '同日补日' and before != args:
            return None
    g, z, j, s = args
    offset = ZHI.index(j) - ZHI.index(s)
    def up(x):
        return ZHI[(ZHI.index(x) + offset) % 12]
    a, b = up('寅辰巳未巳未申戌亥丑'[GAN.index(g)]), up(z)
    rows = (up(b)+b+up(a)+a, b+z+a+g)
    # 两书此批课图均从右向左，列在传文前。验证位置，不能只看图中是否碰巧出现。
    for ix, row in enumerate(rows):
        pat = row + rf'[父兄财官子鬼癸][{GAN}空]?[{ZHI}]'
        if len(block) < 6 or not all(re.search(pat, ''.join(t.split()))
                for t in (block[4+ix], ref[first+ix])):
            return None
    trans = []
    for t in ref[first-1:first+2]:
        m = re.search(rf'[父兄财官子鬼][{GAN}空]?([{ZHI}])[贵蛇朱雀六合陈勾龙青空虎常玄武阴后][◎⊙]*$', ''.join(t.split()))
        if not m:
            return None
        trans.append(m[1])
    return args, tuple(trans)


def read_cases(corpus):
    lines = corpus.read_text(encoding='utf-8-sig').splitlines()
    heads = [(i, match[1]) for i, line in enumerate(lines) if (match := HEADER.match(line))]
    cases, ref = [], None
    for k, (i, tag) in enumerate(heads):
        h = lines[i].strip()
        end = heads[k + 1][0] if k + 1 < len(heads) else len(lines)
        block = lines[i:end]
        raw = args = inputs(h)
        link = LINKS.get(i+1)
        source, control = '题头', None
        if link and h.startswith(link[0]):
            if ref is None:
                ref = (CORPUS / '壬占汇选.txt').read_text(encoding='utf-8-sig').splitlines()
            control = parallel_record(ref, link, block, lines[heads[k-1][0]] if k else '')
            if not control:
                continue
            source = link[-1]
            if source == '同日补日' and '同日'+control[0][2]+'将'+control[0][3]+'时' not in h:
                continue
            if args is None:
                if source.endswith('冲突') or source == '六亲栏异字':
                    continue
                args = control[0]
        if not args:
            continue
        # 每例只接受初中末各一个值，避免跨行匹配和重复记录静默覆盖。
        values = [(stage, branch) for line in block[1:]
                  for branch, stage in TRANSMISSION.findall(line)]
        # 只认本例这一栏的异字；仍从《断案》取申。正文、异本均须相合。
        if source == '六亲栏异字':
            values.extend(('末', br) for br in re.findall(r'癸\s+壬(申)\s+后\s+末', block[5]))
        san = dict(values)
        if len(values) != 3 or len(san) != 3:
            continue
        want = tuple(san[t] for t in '初中末')
        conflict = source.endswith('冲突')
        if control:
            alt, other = control
            if source == '传序冲突':
                if args != alt or want != other[::-1] or want == other:
                    continue
            elif want != other or (args[:2]+args[3]+args[2] if conflict else args) != alt:
                continue
        cases.append(dict(tag=tag+'）', sourceLine=i+1, gan=args[0], zhi=args[1],
                          jiang=args[2], shi=args[3], want=want, source=source,
                          supplied=raw is None, conflict=conflict, control=control))
    return cases, len(heads)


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


def calculate(engine, args):
    g, z, j, s = args
    tp = engine.tianpan(j, s)
    return engine.sanzhuan_full(g, z, j, s, tp, engine.sike(g, z, tp))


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
        matched = mismatched = undecided = invalid = conflicts = 0
        fails = []
        undec = []
        conflict = []
        supplied = literal_diff = control_failures = 0
        for c in CASES:
            args4 = c['gan'] + c['zhi'] + c['jiang'] + c['shi']
            got = calculate(L, args4)
            kind = classify_result(got, c['want'])
            supplied += c['supplied']
            literal_diff += not c['supplied'] and kind == 'mismatch'
            if c['source'] != '题头':
                ref = LINKS[c['sourceLine']]
                print(f"  L{c['sourceLine']} {c['tag']} {c['source']} 《汇选》L{ref[2]}/{ref[4]} {args4} 复算={got!r} 原传={''.join(c['want'])}")
            if c['conflict']:
                conflicts += 1
                alt, other = c['control']
                trial = calculate(L, alt)
                check = classify_result(trial, other)
                control_failures += check == 'mismatch'
                invalid += 'invalid' in (check, kind)
                undecided += 'undecided' in (check, kind)
                conflict.append((c['sourceLine'], c['tag'], alt, trial, other, check))
                continue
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
    print(f'原题头可算 {len(CASES)-supplied}，原传直比不符 {literal_diff}；有据补输入 {supplied}')
    print("三传匹配 %d / %d，不符 %d，未裁 %d，格式非法 %d，源冲突 %d，未解析 %d"
          % (matched, len(CASES)-conflicts, mismatched, undecided, invalid, conflicts, len(unparsed)))
    for ln, tag, alt, trial, other, check in conflict:
        print(f'  L{ln} {tag} 源冲突（不计分） 校读={alt} 复算={trial!r} 异本={"".join(other)} {check}')
    for ln, tag, g, w, j, s in fails:
        print("  L%d %s 我=%s 原文=%s （将%s时%s）" % (ln, tag, g, w, j, s))
    for ln, tag, note, w, j, s in undec:
        print("  L%d %s 未裁 原文=%s （将%s时%s） %s" % (ln, tag, w, j, s, note))
    for ln, tag in unparsed:
        print("  L%d %s 未解析" % (ln, tag))

    if mismatched or control_failures:
        code = 1
        status = "MISMATCH"
    elif invalid or undecided or unparsed or conflicts:
        code = 2
        status = "UNVERIFIED"
    else:
        code = 0
        status = "MATCH"

    print(json.dumps({"status": status, "headers": headers, "parsed": len(CASES),
                      "matched": matched, "mismatched": mismatched, "undecided": undecided,
                      "invalid": invalid, "unparsed": len(unparsed),
                      "literalMismatch": literal_diff, "supplemented": supplied,
                      "controlMismatch": control_failures, "scored": len(CASES)-conflicts,
                      "sourceConflict": conflicts, "sourceConflictTags": [x[1] for x in conflict],
                      "scope": "仅原文三传地支对照", "enginePath": str(args.engine),
                      "corpusPath": str(args.corpus)}, ensure_ascii=False))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
