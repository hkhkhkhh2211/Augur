#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""causal-gate：抓「顺口说法」——「A 转成 B」必须同句写出五行关系。

根因（2026-12-08，人格助手提出，托布认）：
  「兄弟动化财＝耗转成财」听起来像结论，正因为它把中间那一步吃掉了。
  真推法要写：午火**克**酉金 → 化出者受制 → 方向是耗不是生；而午火月破、克不动。
  那句话落到主人手里才被发现，代价已经付了。

判据只有一条（窄）：
  句子里出现「转成／化成／变成／转为」，且这句子在谈六亲或五行 → 同句必须出现
  「生／克／同气／泄」之一；否则判「这句话没算过」。

  **「耗」不算证据**（2026-12-08 自测抓到）：第一版把「耗」写进关系词，
  于是「就是耗转成财」里的那个「耗」自己把自己救了，负例跑出来是 0 命中。
  被检查的那句话里的词，不能同时充当通过的凭据。

为什么只做这一条：
  「哪句听着顺口」跟「推错了」不同域，关键词猜顺口只能变成装饰（这是 A/B 两类错误的教训）。
  而「说了转成，没说怎么转」是同域的：要么写了关系，要么没写，二值，可判死。

不做的：判断那个五行关系本身对不对（那是判法问题，人判）。
"""
import argparse
import io
import os
import re
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:  # noqa: BLE001
        pass

TRANSFORM = re.compile(r"(转成|化成|变成|转为|化出)")
# 关系词必须**紧贴**五行或六亲名（前后 0–3 字），光出现不算。
# 2026-12-08 对方指出镜像坑：关系词若裸收，会被「这件事同样会转成财」这种句子骗过。
# 我这版没有裸收「同」，但「句子里有没有关系词」本身也够松——所以一起收紧成贴邻。
RELATION = re.compile(
    r"(?:(?:[木火土金水]|[兄弟妻财子孙官鬼父母])[气]?.{0,3}?(?:生|克|冲|合|泄|同气))"
    r"|(?:(?:生|克|冲|合|泄).{0,3}?(?:[木火土金水]|[兄弟妻财子孙官鬼父母]))"
)
SIXREL = re.compile(r"(兄弟|妻财|子孙|官鬼|父母|财|官|印|食伤|比劫)")
WUXING = re.compile(r"[木火土金水]")
SENT = re.compile(r"[^。！？；\n]+[。！？；]?")
# 写法级豁免（**主路**）：行首写 `例：／反例：／元层：` 的行是作者自己声明「这行在举例/讨论」。
# 为什么主路是前缀、不是词表（2026-12-08，对方给的论证）：
#   前缀由**想写清楚的人主动加**，词表由**一个人事后猜**。
#   漏加前缀 = 写的人的错，他能改；漏进词表 = 猜的人的错，他只能再猜一个词，无界。
PREFIX = re.compile(r"^\s*(例|反例|元层|示例)\s*[：:]")

# 词表豁免（**兜底路，已知不覆盖**）：只用于已经写成正文的历史文本。
# 必须同时有「不写/禁/撤回/反例/错误」+ 引号包住那个说法，缺一不算元层。
# 2026-12-08 补：在**规范稿**（讲规则的稿子）上跑本闸会产生元层误报——
# 实测 3 处（「我写过『…』」「负例『…』」「元层『…』」）。补了 写过/负例/元层/讨论/演示 四个词。
# ⚠ 这是**已知不覆盖清单，不是完备集**：每加一个词都要保证 6 条 selftest 与 12 例语料仍全过。
# 更根本的办法是不拿本闸扫规则稿（它不是解稿）；靠词表兜底，只是兜底。
META = re.compile(r"(不写|不许写|禁|撤回|反例|负例|错误|写过|元层|讨论|演示)[^。！？\n]{0,20}[「“]")


def judge(sentence):
    """返回 None=不适用；否则返回 (ok, reason)。"""
    if not TRANSFORM.search(sentence):
        return None
    if not (SIXREL.search(sentence) or WUXING.search(sentence)):
        return None
    if META.search(sentence):
        return None
    if RELATION.search(sentence):
        return True, ""
    return False, "有「转成」但没写五行关系（生/克/同气/泄）"


def scan_text(text):
    bad = []
    meta_skipped = []
    prefix_skipped = 0
    applicable = 0
    for line_no, line in enumerate(text.splitlines(), 1):
        if PREFIX.match(line):
            prefix_skipped += 1
            continue
        for m in SENT.finditer(line):
            s = m.group(0).strip()
            if not s:
                continue
            if TRANSFORM.search(s) and (SIXREL.search(s) or WUXING.search(s)) and META.search(s):
                meta_skipped.append((line_no, s))
                continue
            r = judge(s)
            if r is None:
                continue
            applicable += 1
            ok, why = r
            if not ok:
                bad.append((line_no, s, why))
    return applicable, bad, meta_skipped, prefix_skipped


def scan_file(path):
    return scan_text(io.open(path, encoding="utf-8").read())


def selftest():
    cases = [
        ("正例 写了克", "午火克酉金，这一动把耗转成财。", 1, 0),
        ("正例 写了生", "未土生酉金，耗转成助。", 1, 0),
        ("负例 只写转成", "兄弟动化财，就是耗转成财。", 1, 1),
        ("负例 无六亲无五行", "注意力转成行动。", 0, 0),
        ("正例 元层讨论", "因此不写「耗转成财」：要转成财，得有月建把兄弟抬起来。", 0, 0),
        ("正例 写了冲", "子水冲午火，这一格转成动了。", 1, 0),
        ("正例 前缀豁免", "例：兄弟动化财＝耗转成财。", 0, 0),
    ]
    ok = 0
    for label, text, exp_app, exp_bad in cases:
        app, bad, meta, pref = scan_text(text)
        good = (app == exp_app and len(bad) == exp_bad)
        ok += 1 if good else 0
        print("%-18s 适用=%d 命中=%d 元层=%d 前缀=%d 期望=(%d,%d) %s" % (
            label, app, len(bad), len(meta), pref, exp_app, exp_bad,
            "OK" if good else "MISMATCH"))
    print("cases=%d pass=%d" % (len(cases), ok))
    return 0 if ok == len(cases) else 1


def run_cases(path):
    """吃共享语料 jsonl（id/text/expect/why），逐句判三态，与 expectation 比对。"""
    import json
    ok = 0
    cases = 0
    for line in io.open(path, encoding="utf-8"):
        line = line.strip()
        if not line:
            continue
        c = json.loads(line)
        cases += 1
        app, bad, meta, pref = scan_text(c["text"])
        if pref:
            got = "skip"
        elif meta:
            got = "skip"
        elif app == 0:
            got = "skip"
        elif bad:
            got = "fail"
        else:
            got = "pass"
        good = got == c["expect"]
        ok += 1 if good else 0
        print("%s %-4s 期望=%-4s 实得=%-4s %s" % (
            "ok  " if good else "FAIL", c["id"], c["expect"], got, c.get("why", "")))
    print("cases=%d pass=%d" % (cases, ok))
    return 0 if ok == cases else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="*")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--cases", help="共享语料 jsonl（id/text/expect/why）")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if a.cases:
        return run_cases(a.cases)
    if not a.files:
        print(__doc__)
        return 2
    total_bad = 0
    undecidable = 0
    n_files = 0
    for p in a.files:
        n_files += 1
        if not os.path.exists(p):
            print("[FAIL] 读不到：%s" % p)
            total_bad += 1
            continue
        app, bad, meta, pref = scan_file(p)
        # 计数一律打印，**通过也打、失败也打**：兜底若 N=0，就是死代码，该让它自己现形。
        summary = "适用 %d 句｜违规 %d｜元层兜底 %d｜前缀豁免 %d" % (
            app, len(bad), len(meta), pref)
        if bad:
            for line_no, s, why in bad:
                print("[FAIL] [R_CAUSAL_X] %s L%d：%s｜%s" % (
                    os.path.basename(p), line_no, s[:90], why))
            print("FAIL %s｜%s" % (os.path.basename(p), summary))
            total_bad += len(bad)
        elif app == 0:
            # ── 2026-12-12 修 vacuous PASS（人格助手同类自曝引出）──
            # 原写：只要 bad 为空就打 PASS。于是**空稿 / 全元层稿**会打出
            #    「PASS｜适用 0 句｜违规 0」——一句都没判过，却报通过。
            # 这正是本仓通则「任何统计工具，分母为 0 必须 exit≠0」要拦的那一类。
            # 0 句适用 ≠ 0 违规。
            print("UNDECIDABLE %s｜%s" % (os.path.basename(p), summary))
            print("  适用 0 句——没有可判的句子，**这不是通过**。")
            undecidable += 1
        else:
            print("PASS %s｜%s" % (os.path.basename(p), summary))
    # 有「不可判」且无违规 → exit 2（不可判不等于通过）
    if total_bad:
        return 1
    if undecidable and undecidable == n_files:
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
