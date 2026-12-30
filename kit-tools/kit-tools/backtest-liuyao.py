#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""backtest-liuyao.py — 用《增删卜易》自己的算例做回测的**分母统计**。

## 它现在做什么

书里有大量「如<月>月<日>占<事>得<卦>变<卦>」的算例，事后写明应期（「果于…日」「…日应之」）。
**这是一门技艺唯一的准确性来源**：不是我认为对，是原书记载的结果对得上。

本工具只做**分母**：数清书里究竟有多少条可回测的**卦例**（一座卦＝6 爻行，
一个算例里可能有连占两卦，所以「段落数」不等于「卦例数」）。
它**不宣称命中率**——因为还缺装卦解析（把卦线转成用神／动静／世应）。

## 分母是怎么定的（三版都栽在「我拿样例当格式」，记在这里）

| 版 | 判据 | 结果 | 错在哪 |
|---|---|---|---|
| 一 | 「得X卦。」要求句末有句号 | 14 | 算例多以换行结束 |
| 二 | 六亲取一个字 `[父母兄弟…]` | 0 | 六亲是两个字 |
| 三 | 开头钉成「如…日占」 | 136 | 例：／曾于／无前缀起头的全被挡 |
| 四 | 只看「X月X日」＋后续 8 行内有卦线 | 213 | **窗口长度决定答案**：后 4 行 212、8 行 213、12 行 216、16 行 217 |
| 五 | 按「本前缀→下一前缀」划区间，区间内数爻行 | 见输出 | —（窗口由材料自己决定，不由我挑） |

## 用法

    python backtest-liuyao.py                    # 默认读 ../corpus/增删卜易.txt
    python backtest-liuyao.py --corpus … --list  # 连前 20 条标题一起列

退出码：0 统计完成；2 语料读不到
"""
import argparse
import os
import re
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:  # noqa: BLE001
        pass

ZHI = "子丑寅卯辰巳午未申酉戌亥"
GAN = "甲乙丙丁戊己庚辛壬癸"

# 算例开头只认「X月X日」，**不许再钉前缀字**（「如」「占」各钉过一次，各丢一批）。
# 日可以不带天干：书里有「巳月亥日占仆何日回」「申月卯日占兄弟」这种写法（13 处，
# 其中 4 处是真算例），钉死「天干＋地支」会把它们并进上一个区间，把那个区间搅成残缺。
CASE_RE = re.compile(
    r"(?P<mon>[" + ZHI + r"])月"
    r"(?P<day>[" + GAN + r"]?[" + ZHI + r"])日"
    r"(?P<what>[^。\n]{0,40})"
)

# 卦线行：六亲＋地支＋五行。**六神前缀要容**——「元武　兄弟子水″」这种行首不是六亲，
# 严格行首会把整座卦判成「没有卦线」（2026-11-30 实测：申月甲辰日那例就是这样被漏的）。
# 六神在本书里写「腾蛇」12 次、讹成「媵蛇」1 次，**一次都没写「螣蛇」**——照标准写法收就漏 13 行。
LIUSHEN = "青龙|朱雀|勾陈|腾蛇|媵蛇|滕蛇|螣蛇|白虎|元武|玄武"
LINE_RE = re.compile(
    r"^(?:(?:" + LIUSHEN + r")\s*)?(?:父母|兄弟|子孙|妻财|官鬼)[" + ZHI + r"][木火土金水]"
)

# 书里自陈的应期写法。**分成紧／宽两套，不是为了挑一个，是为了把灵敏度摊开给人看**：
# 三条紧的（果于／至X日／后逢）→ 合并 94；再加一条宽的 `X日…(应之|得财|得|而应)` → 合并 210。
# 同一个数凭什么翻一倍？凭我这条正则的松紧。**由我调出来的数不是测量，是旋钮**（2026-11-30 自查）。
YING_TIGHT = [
    re.compile(r"果于"),
    re.compile(r"至[^。，、\n]{1,20}日"),
    re.compile(r"后逢"),
]
YING_LOOSE = YING_TIGHT + [
    re.compile(r"(?P<when>[" + ZHI + r"]日)[^。\n]{0,6}(?:应之|得财|得|而应)"),
]
YING_RE = YING_LOOSE      # 粗筛那行沿用宽的一套（只作观察，不作结论）

DEFAULT_CORPUS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                              "corpus", "增删卜易.txt")


def self_fingerprint():
    import hashlib
    try:
        with open(os.path.abspath(__file__), "rb") as f:
            return hashlib.sha256(f.read()).hexdigest().upper()[:8]
    except OSError:
        return "????????"


def headers(text):
    """返回 [(match, 是否「至X月X日」应期句)]。

    两条收，其余不收：
    1. **日带天干**（`丁酉日`）——这是算例的主流写法，句中句首都算；
    2. **日不带天干但顶在行首**（`巳月亥日占仆何日回`）——只在行首才是算例开头，
       句中出现的「果于午月卯日得信」「午月午日占卦也以…」是**散文里提到的月日**，
       收进来会把它前面那段真卦并成「残缺区间」（2026-11-30 实测 2 处，都是这么来的）。
    """
    out = []
    for m in CASE_RE.finditer(text):
        before = text[max(0, m.start() - 1):m.start()]
        ls = text.rfind("\n", 0, m.start()) + 1
        prefix = text[ls:m.start()].strip()
        # 「行首」容许短引词（又如：／例：／曾于／伊存格式：），不容许句子中间的断句标点：
        # 「，预防不测，果于午月卯日得信」那种前缀带逗号，是散文不是算例。
        near_start = len(prefix) <= 6 and not re.search(r"[。，、？！；]", prefix)
        has_gan = len(m.group("day")) == 2
        if not (has_gan or near_start):
            continue
        out.append((m, before == "至"))
    return out


def ranges(text, hs):
    """按「本前缀→下一前缀」切区间。区间由材料自己划，不由我挑窗口长度。"""
    out = []
    for i, (m, _bad) in enumerate(hs):
        end = hs[i + 1][0].start() if i + 1 < len(hs) else len(text)
        out.append(text[m.start():end])
    return out


def liuyao_lines(seg):
    return [l.strip() for l in seg.split("\n") if LINE_RE.match(l.strip())]


def merge_by_ying(text, patterns):
    """按「应验句」合并：一句应验覆盖几座卦，就合 1 条。

    **这个数对正则的松紧极敏感**（紧 94／宽 210），所以调用方必须两套都报，
    并写明「它不是材料的性质，是判据的性质」。判据见 00-总览 §九。
    """
    events = []
    cnt = 0
    for i, l in enumerate(text.split("\n")):
        if LINE_RE.match(l.strip()):
            cnt += 1
            if cnt % 6 == 0:
                events.append((i, 0))          # 0=卦
        if any(r.search(l) for r in patterns):
            events.append((i, 1))              # 1=应验句
    events.sort()
    merged = 0
    pending = 0
    for _pos, kind in events:
        if kind == 0:
            pending += 1
        elif pending:
            merged += 1
            pending = 0
    if pending:
        merged += 1
    return cnt // 6, merged


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus", default=DEFAULT_CORPUS)
    ap.add_argument("--list", action="store_true")
    args = ap.parse_args(argv)

    print("工具：backtest-liuyao.py SHA256 前8 %s" % self_fingerprint())
    if not os.path.exists(args.corpus):
        print("[FAIL] 读不到语料：%s" % args.corpus)
        return 2
    # 报数要四样，不是三样：**被读文件的内容哈希**。同一份语料改过之后，
    # 两边看到的「同一个数」会变成两份不同文件的数（2026-11-30 对门因读旧产物报错 24／44 得出教训）。
    import hashlib
    with open(args.corpus, "rb") as _f:
        _corpus_sha = hashlib.sha256(_f.read()).hexdigest().upper()[:8]
    print("语料：%s  SHA256 前8 %s" % (os.path.basename(args.corpus), _corpus_sha))
    with open(args.corpus, encoding="utf-8") as f:
        text = f.read()

    hs = headers(text)
    bad_ying = [(m, b) for m, b in hs if b]
    kept = [(m, b) for m, b in hs if not b]
    segs = ranges(text, kept)

    full = 0          # 爻行数是 6 的倍数（= 完整卦例）
    broken = 0        # 不是 6 的倍数（残缺）
    empty = 0         # 一行爻线都没有（只写卦名或纯叙述）
    gua = 0           # 卦例数 = 爻行 ÷ 6
    with_ying = 0
    samples = []
    for seg in segs:
        n = len(liuyao_lines(seg))
        if n == 0:
            empty += 1
        else:
            # 残缺区间也要按「整数座」计：11 行 = 1 座 + 5 行余数。
            # 只把余数当残缺，不把整座丢掉——不然「残缺」会连带吞掉一座真卦（2026-11-30 对门定位）。
            gua += n // 6
            if n % 6 == 0:
                full += 1
            else:
                broken += 1
        hit = None
        for r in YING_RE:
            mm = r.search(seg)
            if mm:
                hit = mm.group("when") if "when" in r.groupindex else mm.group(0)
                break
        if hit:
            with_ying += 1
            if len(samples) < 20:
                g = re.search(r"得([^。\n]{2,14})", seg)
                m = kept[len(samples)][0] if len(samples) < len(kept) else None
                samples.append((seg, g.group(1) if g else "(未写卦名)", hit))

    print("== 《增删卜易》算例分母（分母＝卦例数，不是段落数）==")
    print("  月日式前缀（任意写法，不钉「如」也不钉「占」）  %d" % len(hs))
    print("  其中「至X月X日」是应期句里的月日，排除            %d" % len(bad_ying))
    print("  区间数（本前缀 → 下一前缀，窗口由材料自己划）      %d" % len(segs))
    print("  － 区间内含完整卦（爻行数是 6 的倍数）            %d" % full)
    print("  － 区间内残缺（爻行数不是 6 的倍数）              %d" % broken)
    print("  － 区间内无爻行（只写卦名或纯叙述）                %d" % empty)
    print("  **卦例数 = 爻行总和 ÷ 6（一座卦＝6 爻行）          %d**" % gua)
    _gt, m_tight = merge_by_ying(text, YING_TIGHT)
    _gt2, m_loose = merge_by_ying(text, YING_LOOSE)
    print("  按应验句合并：紧判据(3条) %d ／ 宽判据(加「X日…得」) %d" % (m_tight, m_loose))
    print("  **这两个数差多少，就是这条判据有多不可靠**——它不是材料的性质，是正则的旋钮。"
          "不许拿任一个当「合并后条数」去算命中率。")
    print("  可信的只有：按卦 %d ／ 按区间算例 %d（两数由材料决定，不由参数决定）。"
          % (gua, full + broken))
    print("")
    print("  [粗筛·未校验] 区间里出现应期词样的               %d" % with_ying)
    print("  （这个数**不可当结论**：抽出来的多是叙述片段，不是应期句。）")
    print("")
    print("== 当前可自动回测条数 ==")
    print("  0 —— **缺装卦解析**：要把卦线转成「用神／动静／世应」，那一步没做完。")
    print("  所以现在**不许报命中率**；这一格是分母，不是成绩。")

    if args.list and samples:
        print("")
        print("== 前 %d 条（月／日／所占／卦／书里写的应期）==" % len(samples))
        for seg, g, when in samples:
            mm = CASE_RE.search(seg)
            print("  %s月%s日｜%s｜%-12s｜%s"
                  % (mm.group("mon"), mm.group("day"), mm.group("what")[:18], g, when))
        print("\n  （没有抽到写应期的样例）" if not samples else "")

    return 0


if __name__ == "__main__":
    _code = main()
    print("[DONE] backtest-liuyao 正常结束（exit=%d；这一行不在，就是没跑完）" % _code)
    sys.exit(_code)
