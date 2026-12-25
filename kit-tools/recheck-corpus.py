#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""recheck-corpus.py — 把《文献层-语料第二库》里的每个数变成断言。

用法：
    python tools/recheck-corpus.py                    # 全跑（含下载正文，约 1 分钟）
    python tools/recheck-corpus.py --api-only          # 跳过正文下载
    python tools/recheck-corpus.py --with-tree-retry    # 放宽 1.86 MB 递归树重试
    python tools/recheck-corpus.py --selftest           # 只跑守门夹具，不碰网络

退出码 **二元**（对外契约，不许再发明第三档）：
    0 = 全部验过且通过
    1 = 其余一切（有 FAIL，或有项没能验）

「未验 vs FAIL」的分别不进退出码，进：

    recheck-corpus.json   机器可读：{"total","verified","unverified","failed","mode"}
    stdout                [UNVERIFIED] / [FAIL] 两行

为什么不用三码：`diff`／`grep` 的 `2`＝trouble，是「这件事我没做完」，**属于失败的一种**；
我们原来那个 `2`＝「做完了但有项没验」，既不是成功也不是失败，是个新语义。
**给它一个非零码，又要求读码的人别按失败处理，这是语义双重记账**——
调用方加 `|| true` 不是粗心，是有人按标准正确读了它。

两类凭证分开报（同一栏会让人把「文档自洽」读成「与远端一致」）：
    PASS(doc)   文档里真的写着这个数（不碰网络，先跑，限流也能跑完）
    PASS(live)  这个数与本机本次现取的远端值一致

输出约定：
    [UNVERIFIED] 本次没能验的项 + 原因 + 验法，必须在 stdout（注释只在有人读源码时出现）
    [VERIFIED]   动态项本次现取到的值，标明「本次现取」，因为同名的两次 PASS 不可比
    [DONE]       末行固定；这一行不在 = 没跑完（被杀／超时／OOM），上面的数都不许读
                 所以守门代码不许用 assert 抛异常——traceback 会把这一行一起吃掉

限流：GitHub 未认证 60 次/小时，设 GITHUB_TOKEN 可到 5000/小时。
     403/429 rate limit **不重试**（不是瞬时错误），立刻降级成 [UNVERIFIED] 并继续收尾。

缓冲（[DONE] 契约的前提）：脚本内已设 `line_buffering=True`，但重定向／被别的程序包装时仍可能
     回到块缓冲——**对外调用请同时加 `python -u` 或 `PYTHONUNBUFFERED=1`**。
     2026-11-30 实测：块缓冲下进程被杀，48 行检查跑完了，log 里只剩 87 字节的 stderr。

产物：默认写 `divination-kit/recheck-corpus.json`（运生产物，**不要提交进库**，每次跑都变，
     进了库会把真 diff 淹掉）；要换位置用 `--json-out PATH`。
"""
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

for _s in (sys.stdout, sys.stderr):
    # ① Windows 控制台默认 GBK，乱码的检查结果等于没检查
    # ② line_buffering=True 是 [DONE] 契约的前提：重定向到文件时 Python 默认块缓冲，
    #    进程被杀（超时／OOM）会把缓冲里已跑完的输出一起丢掉，看起来像「没跑」——
    #    2026-11-30 实测：48 行的检查跑了，log 里只剩 87 字节的 stderr 重试行。
    try:
        _s.reconfigure(encoding="utf-8", line_buffering=True)
    except Exception:  # noqa: BLE001
        pass

REPO = "garychowcmu/daizhigev20"
BRANCH = "master"
CONTENTS = "https://api.github.com/repos/%s/contents/%s"
TREE = "https://api.github.com/repos/%s/git/trees/%s?recursive=1"
TOKEN = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
UA = {"User-Agent": "recheck-corpus"}
if TOKEN:
    UA["Authorization"] = "Bearer " + TOKEN

HERE = os.path.dirname(os.path.abspath(__file__))
DOCT = os.path.join(HERE, "..", "文献层-语料第二库-殆知阁-20261130.md")
JSONT = os.path.join(HERE, "..", "recheck-corpus.json")

EXP_DOC_STRINGS = [
    "**155** 个 txt", "**58**", "343 文件／345 节点", "15,912",
    "123,921 bytes", "107,639 bytes", "65,120", "71,110", "50,683",
    "2,465", "42,075 字", "36,874 字", "22,694 字", "23,776 字",
    "770,742", "301,714", "414,747", "259,295",
]
EXP_DIR_FILES = {"易藏/术数": 155, "道藏/正统道藏续道藏": 58}
LIST_ONLY = ["子藏/笔记"]
EXP_YIZANG = {"文件": 343, "节点": 345, "易经文件": 188}
EXP_SIZE = {
    "易藏/术数/梅花易数.txt": 123921,
    "易藏/术数/火珠林.txt": 65120,
    "易藏/术数/京氏易传.txt": 71110,
    "易藏/术数/黄金策.txt": 301714,
    "易藏/术数/卜筮全书.txt": 770742,
    "易藏/术数/焦氏易林注.txt": 1213482,
    "易藏/术数/焦氏易林.txt": 328616,
    "易藏/术数/滴天髓阐微.txt": 399446,
    "易藏/术数/渊海子平.txt": 179388,
    "道藏/正统道藏续道藏/紫微斗数.txt": 107639,
    "子藏/笔记/紫微杂说.txt": 50683,
}
EXP_CHARS = {
    "易藏/术数/梅花易数.txt": 42075,
    "易藏/术数/火珠林.txt": 22694,
    "易藏/术数/京氏易传.txt": 23776,
    "易藏/术数/焦氏易林注.txt": 408926,
    "易藏/术数/焦氏易林.txt": 113210,
    "易藏/术数/渊海子平.txt": 61526,
    "道藏/正统道藏续道藏/紫微斗数.txt": 36874,
}
EXP_MARK = [
    ("○校记", 2465, "○ 是异文校记的引导符"),
    ("宋元汲古", 7073, "宋本/元本/汲古 出现次数之和"),
    ("分卷标记", 17, "卷一至卷十六；卷十四重复一次，整理本瑕疵"),
]
EXP_TREE_TOTAL = 15912

# ---- 独立清单：从**被测数据表本身**派生，不再抄一遍数 ----
# 抄一遍就是两处定义（表改了、清单没改 → 端到端红在「差 1 条」上，红在错的地方）。
# 派生保证「加一条检查就自动 +1」；下面的文档字面量对账，保证「清单过期」当场喊出来。
PARTS = {
    "doc": len(EXP_DOC_STRINGS),
    "dir": len(EXP_DIR_FILES) + 3,   # 易经188 / 易藏文件343 / 易藏节点345 三条固定检查
    "bytes": len(EXP_SIZE),
    "tree": 2,                        # 条目总数 + truncated 标志
    "chars": len(EXP_CHARS),
    "yilin": len(EXP_MARK),
    "ziwei": 3,                       # 三卷各一条位置检查
}
API_ONLY_KEYS = ("doc", "dir", "bytes", "tree")
EXPECTED_TOTAL = {"api-only": sum(PARTS[k] for k in API_ONLY_KEYS),
                  "full": sum(PARTS.values())}

# ---- 规格：对账「查哪几类」，不对账「查几条」----
# 为什么不是环：`_DOC_TOTAL` 抄的是**条数**，条数随实现变化（35→36），只能靠手改，所以只能抄；
# **类别名由需求定义**——「要查文档里的字面数／目录项／文件字节／远端 tree」，这是规格说的，不是代码说的。
# 加一条字节检查：类别名不变、条数自动 +1。**这就是它们该分开的理由。**
# 它拦的是派生拦住的那一类：规格要求查一类，而表里根本没有这一类——那时 total 也少一条，
# executed 照样等于它，**不报错**。
SPEC_CATEGORIES = {
    "api-only": {"doc", "dir", "bytes", "tree"},
    "full": {"doc", "dir", "bytes", "tree", "chars", "yilin", "ziwei"},
}
_prob = []
if set(SPEC_CATEGORIES["full"]) != set(PARTS):
    _prob.append("full 类别不符：规格有而表无 %s；表有而规格无 %s"
                 % (SPEC_CATEGORIES["full"] - set(PARTS), set(PARTS) - SPEC_CATEGORIES["full"]))
if set(SPEC_CATEGORIES["api-only"]) != set(API_ONLY_KEYS):
    _prob.append("api-only 类别不符：规格有而表无 %s；表有而规格无 %s"
                 % (SPEC_CATEGORIES["api-only"] - set(API_ONLY_KEYS),
                    set(API_ONLY_KEYS) - SPEC_CATEGORIES["api-only"]))
if _prob:
    for _p in _prob:
        print("[INCONSISTENT] %s" % _p)
    print("  改规格就同时改 SPEC_CATEGORIES 与 PARTS；条数交给派生，类别交给规格。")
    print("[DONE] recheck-corpus 规格类别自检失败，未开始检查（这一行在，但上面的数不许读）")
    sys.exit(1)


def doc_spec_error():
    """规格副本在**文档正文的 `SPEC <mode>: ...` 行**里——人看得见，机器也读得到。

    为什么不用 HTML 注释：注释能咬代码，但**人不读它**。今晚一路在把「只写在注释里的东西」
    赶出去，这条反过来一样成立——**能被读到的东西才改得对；只有机器能读到的东西，
    人会在它旁边顺手改坏它。**

    同侧互比（SPEC_CATEGORIES 对 PARTS，两个都在源码里）只能防「表漏抄一类」，
    **防不了「规格声明本身错」**。判据：负例必须打在这条检查宣称独立的那一侧。
    """
    try:
        with open(DOCT, encoding="utf-8") as f:
            dt = f.read()
    except OSError as e:
        return "读不到文档：%s" % e
    spec, seen = {}, 0
    for line in dt.splitlines():
        m = re.match(r"^\s*SPEC\s+(api-only|full)\s*:\s*(.+?)\s*$", line)
        if not m:
            continue
        seen += 1
        spec[m.group(1)] = {c.strip() for c in m.group(2).split(",") if c.strip()}
    if seen == 0:
        return "文档正文里找不到 `SPEC <mode>: ...` 行（规格副本丢了，无法对账）"
    if seen > 2:
        return "文档里有 %d 行 SPEC 副本——超过两行就是「两处定义」，只留 api-only 与 full 各一行" % seen
    for mode in ("api-only", "full"):
        if mode not in spec:
            return "文档规格缺 %s 一行" % mode
        if spec[mode] != set(SPEC_CATEGORIES[mode]):
            return ("文档与代码的类别不一致（%s）：文档有而代码无 %s；代码有而文档无 %s"
                    % (mode, spec[mode] - set(SPEC_CATEGORIES[mode]),
                       set(SPEC_CATEGORIES[mode]) - spec[mode]))
    return None


_e = doc_spec_error()
if _e:
    print("[INCONSISTENT] 文档规格与代码不符：%s" % _e)
    print("  规格副本在文档 REQUIRED-CATEGORIES 那行；改任一侧都要同时改另一侧。")
    print("[DONE] recheck-corpus 文档规格自检失败，未开始检查（这一行在，但上面的数不许读）")
    sys.exit(1)

# 这里原来还有一个 `_DOC_TOTAL = {"api-only": 36, "full": 49}`，说是「与文档字面量对账」。
# 2026-11-30 被同事拆穿：它是**环**，不是对账——
#     派生值（len(EXP_SIZE)…） → 手抄成 _DOC_TOTAL → 文档再转述这个手抄值
# 三段都在描述同一件事，没有一段是「需求」。判据只有一句：
#     **把代码删掉，那句话还成立吗？** 不成立 = 环。
# 已删。现在真正管用的只有运行时那条：executed（运行时数出来的） vs total（配置派生出来的）。
# 两侧来源不同，少跑一条立刻对不上；而「清单过期」不需要额外判据，因为 total 本来就随表变。

fails, unverified, ndoc, nlive = [], [], 0, 0
# 分层计数：doc = 4a（本地产物，同手可改）；live = 4b（外部现取，我改不了远端）
STAT = {"doc": [0, 0], "live": [0, 0]}   # [已核, 未核]


class RateLimited(Exception):
    pass


def unv(name, why, cat="live"):
    """记一条「本次没核成」，并按层计数——可判率要能数，才有资格谈等级。"""
    unverified.append((name, why))
    STAT[cat][1] += 1


def chk(name, exp, act, kind="live"):
    global ndoc, nlive
    ok = str(exp) == str(act)
    print("%-24s 期望=%-11s 实测=%-11s %s"
          % (name, exp, act, ("PASS(%s)" % kind) if ok else "**FAIL**"))
    if ok:
        STAT[kind][0] += 1
        if kind == "doc":
            ndoc += 1
        else:
            nlive += 1
    else:
        fails.append("%s(期望 %s 实测 %s)" % (name, exp, act))


def exit_code_of(nfail, nunver):
    """对外契约：二元。0 只在「全部验过且通过」时给出。"""
    return 0 if (not nfail and not nunver) else 1


def invariant_error(nfail, nunver, code):
    """退出码是否与口径表自洽。返回 None 表示一致。

    口径表只有两行（互斥且穷尽）：
        0 = 无 FAIL 且无未验
        1 = 其余一切
    """
    if code not in (0, 1):
        return "非法码 %d（契约只有 0/1）" % code
    want = exit_code_of(nfail, nunver)
    if code != want:
        return "code=%d，但按口径表应为 %d（FAIL=%d UNVERIFIED=%d）" % (
            code, want, nfail, nunver)
    return None


def manifest_error(executed, total):
    """探针 C：执行条数必须对上独立清单。少跑一条时闭合校验不会喊（分子分母同源），这一条会。"""
    if executed == total:
        return None
    return "executed=%d ≠ 独立清单=%d（差 %d）" % (executed, total, total - executed)


def summary_close_error(d):
    """JSON 自己的数不闭合时，它比 stdout 更容易骗人——因为它看起来像结构化事实。"""
    need = ("total", "verified", "unverified", "failed")
    miss = [k for k in need if k not in d]
    if miss:
        return "缺字段 %s" % ",".join(miss)
    s = d["verified"] + d["unverified"] + d["failed"]
    if s != d["total"]:
        return "不闭合：verified+unverified+failed=%d ≠ total=%d" % (s, d["total"])
    return None


def run_selftest():
    """守门的检查本身也要有夹具——否则没人守守门的人。

    期望值手写在表里，不从被测函数算出来。
    两组夹具：①退出码二元契约 ②JSON 自闭合。都不碰网络。
    """
    bad = 0

    print("== selftest ①：退出码二元契约 ==")
    legal = [(0, 0, 0), (1, 0, 1), (0, 1, 1), (1, 1, 1)]  # (FAIL, UNVER, 正确码)
    for f, u, code in legal:
        err = invariant_error(f, u, code)
        ok = err is None
        bad += 0 if ok else 1
        print("  (FAIL=%d, UNVER=%d, code=%d) 合法 → %s  %s"
              % (f, u, code, "一致" if ok else "误判：%s" % err, "PASS" if ok else "**FAIL**"))
    for f, u, code in legal:
        for wrong in (0, 1):
            if wrong == code:
                continue
            err = invariant_error(f, u, wrong)
            ok = err is not None
            bad += 0 if ok else 1
            print("  (FAIL=%d, UNVER=%d, code=%d) 非法 → %s  %s"
                  % (f, u, wrong, ("判出：%s" % err) if ok else "漏放",
                     "PASS" if ok else "**FAIL**"))
    # 第三档必须被拒（这正是今晚改掉的那个语义）
    for legacy in (2, 3, -1):
        err = invariant_error(0, 1, legacy)
        ok = err is not None
        bad += 0 if ok else 1
        print("  (FAIL=0, UNVER=1, code=%d) 旧三态遗留 → %s  %s"
              % (legacy, ("判出：%s" % err) if ok else "漏放", "PASS" if ok else "**FAIL**"))

    print("\n== selftest ③：探针 C - 执行条数 vs 独立清单 ==")
    mc = [(27, 27, True, "27 条清单跑满 27"),
          (26, 27, False, "少跑一条（闭合仍可能成立，这条要抓）"),
          (27, 26, False, "被重复计数"),
          (0, 0, True, "零条也一致")]
    for ex, tot, should_ok, why in mc:
        err = manifest_error(ex, tot)
        ok = (err is None) == should_ok
        bad += 0 if ok else 1
        print("  %-24s 期望=%s 实测=%s  %s"
              % (why, "一致" if should_ok else "不一致",
                 "一致" if err is None else "不一致", "PASS" if ok else "**FAIL**"))

    print("\n== selftest ②：JSON 自闭合 ==")
    cases = [
        (dict(total=71, verified=70, unverified=1, failed=0), True, "正常闭合（含 1 未验）"),
        (dict(total=0, verified=0, unverified=0, failed=0), True, "零项也闭合"),
        (dict(total=71, verified=71, unverified=1, failed=0), False, "不闭合：72≠71"),
        (dict(total=70, verified=71, unverified=1, failed=0), False, "不闭合：72≠70"),
        (dict(total=5, verified=5, unverified=0), False, "缺 failed 字段"),
        (dict(total=5, verified=5, unverified=0, failed=0), True, "全过"),
    ]
    for d, should_close, why in cases:
        err = summary_close_error(d)
        ok = (err is None) == should_close
        bad += 0 if ok else 1
        print("  %-22s 期望=%s 实测=%s  %s"
              % (why, "闭合" if should_close else "不闭合",
                 "闭合" if err is None else "不闭合（%s）" % err, "PASS" if ok else "**FAIL**"))

    # 组数从各组的清单长度算（清单本身就是独立来源）；写死一个总数迟早忘了改
    total_cases = len(legal) + len(legal) + 3 + len(mc) + len(cases)
    print("\n  --- %d 组（①%d + ②%d + ③%d），%s ---"
          % (total_cases, len(legal) + len(legal) + 3, len(cases), len(mc),
             "全部符合期望" if not bad else "%d 组不符期望" % bad))
    print("[DONE] selftest 正常结束（这一行不在，就是没跑完）")
    return 1 if bad else 0


def get_bytes(url, headers, timeout=90, tries=4):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            body = ""
            try:
                body = e.read().decode("utf-8", "replace")[:200]
            except Exception:  # noqa: BLE001
                pass
            if e.code in (403, 429) and ("rate limit" in body.lower() or e.code == 429):
                raise RateLimited(body or "403 rate limit")  # 不是瞬时错误，不重试
            last = e
        except Exception as e:  # noqa: BLE001  IncompleteRead 等属网络截断，可重试
            last = e
        print("   [retry %d/%d] %s: %s" % (i + 1, tries, type(last).__name__, str(last)[:60]),
              file=sys.stderr)
        time.sleep(1.2 * (i + 1))
    raise RuntimeError("取不到 %s（%s）" % (url, last))


def list_dir(path):
    h = dict(UA, Accept="application/vnd.github+json")
    return json.loads(get_bytes(CONTENTS % (REPO, urllib.parse.quote(path)), h).decode("utf-8"))


def fetch_text(path):
    h = dict(UA, Accept="application/vnd.github.raw")
    return get_bytes(CONTENTS % (REPO, urllib.parse.quote(path)), h, 180).decode("utf-8", "replace")


def doc_checks():
    """本地先行：不碰网络，限流时也能跑完，且钉住「文档有没有偷偷改数」。"""
    print("== 文档自证（不碰网络，先跑） ==")
    try:
        with open(DOCT, encoding="utf-8") as f:
            dt = f.read()
    except OSError as e:
        unv("文档自证(%s)" % os.path.basename(DOCT), "读不到：%s" % e, "doc")
        return
    for s in EXP_DOC_STRINGS:
        chk("文档含 %s" % s, True, s in dt, kind="doc")


def remote_checks():
    print("\n== 远端：目录口径（文件 vs 节点，差 2 不是错） ==")
    sizes = {}
    for d, n in list(EXP_DIR_FILES.items()) + [(p, None) for p in LIST_ONLY]:
        ents = list_dir(d)
        for e in ents:
            if e.get("type") == "file":
                sizes["%s/%s" % (d, e["name"])] = e.get("size")
        if n is not None:
            chk(d + " 文件", n, len([1 for e in ents if e.get("type") == "file"]))

    yz = list_dir("易藏")
    yz_dirs = [e["name"] for e in yz if e.get("type") == "dir"]
    yz_files = 0
    for dn in yz_dirs:
        sub = list_dir("易藏/" + dn)
        f = len([1 for e in sub if e.get("type") == "file"])
        yz_files += f
        if dn == "易经":
            chk("易藏/易经 文件", EXP_YIZANG["易经文件"], f)
    chk("易藏 文件", EXP_YIZANG["文件"], yz_files)
    chk("易藏 节点", EXP_YIZANG["节点"], len(yz_dirs) + yz_files)

    print("\n== 远端：字节数 ==")
    for p, n in EXP_SIZE.items():
        chk(p.split("/")[-1], n, sizes.get(p, "MISSING"))

    if "--api-only" in sys.argv:
        print("\n--api-only：跳过正文下载")
    else:
        print("\n== 远端：字数（下载解码后数） ==")
        cache = {}
        for p, n in EXP_CHARS.items():
            tx = fetch_text(p)
            cache[p] = tx
            chk(p.split("/")[-1] + " 字", n, len(tx))

        print("\n== 远端：易林校勘指标 ==")
        j = cache["易藏/术数/焦氏易林注.txt"]
        for name, exp, why in EXP_MARK:
            if name.startswith("○"):
                act = j.count("○")
            elif name.startswith("宋元"):
                act = sum(j.count(k) for k in ("宋本", "元本", "汲古"))
            else:
                act = j.count("焦氏易林注卷")
            print("   # %s" % why)
            chk(name, exp, act)

        print("\n== 远端：紫微三卷位置（正文止于 36874） ==")
        z = cache["道藏/正统道藏续道藏/紫微斗数.txt"]
        for k, pos in (("紫微斗数卷之一", [40, 16638]),
                       ("紫微斗数卷之二", [16725, 26196]),
                       ("紫微斗数卷之三", [26207, 36806])):
            got, i = [], z.find(k)
            while i >= 0:
                got.append(i)
                i = z.find(k, i + 1)
            chk(k, pos, got)

    # 最后才碰大响应：挂了不拖垮前面结果；宁可快速降级也不吃掉整轮
    print("\n== 远端：全库 tree 条目总数（大响应，可能被截断） ==")
    try:
        retry = "--with-tree-retry" in sys.argv
        t = json.loads(get_bytes(TREE % (REPO, BRANCH), dict(UA, Accept="application/vnd.github+json"),
                                 300 if retry else 120, tries=2 if retry else 1).decode("utf-8"))
        n = len(t["tree"])
        chk("tree 条目总数", EXP_TREE_TOTAL, n)
        chk("truncated（清单被截?）", False, t.get("truncated", None))
        if str(EXP_TREE_TOTAL) == str(n):
            print("[VERIFIED] tree 条目总数=%d —— 本次现取，不沿用上次" % n)
    except RateLimited as e:
        print("   限流，跳过：%s" % str(e)[:70])
        unv("tree 条目总数(%d)" % EXP_TREE_TOTAL, "GitHub 未认证限流；本次未取到，**不沿用上次值**。设 GITHUB_TOKEN 后重跑。")
        unv("tree truncated 标志", "同上，tree 没取到，截断标志也未验。")
    except Exception as e:  # noqa: BLE001
        print("   爬不动：%s" % str(e)[:80])
        unv("tree 条目总数(%d)" % EXP_TREE_TOTAL,
            "1.86 MB 响应被通道截断；本次未取到，**不沿用上次值**。"
            "验法：加 --with-tree-retry（300s×2）。")
        unv("tree truncated 标志", "同上，tree 没取到，截断标志也未验。")


if "--selftest" in sys.argv:
    sys.exit(run_selftest())

doc_checks()
try:
    remote_checks()
except RateLimited as e:
    unv("其余远端检查", "GitHub 限流（%s）；设 GITHUB_TOKEN 后重跑。" % str(e)[:60])
except Exception as e:  # noqa: BLE001
    unv("其余远端检查", "异常中断：%s: %s" % (type(e).__name__, str(e)[:80]))

# ---------- 收尾：退出码二元 + 独立清单闭合，两者都自校验 ----------
mode = "api-only" if "--api-only" in sys.argv else "full"
executed = ndoc + nlive + len(fails) + len(unverified)
total = EXPECTED_TOTAL[mode]           # 独立清单，不由 executed 算出来
summary = dict(total=total, verified=ndoc + nlive,
               unverified=len(unverified), failed=len(fails), executed=executed,
               mode=mode, verified_doc=ndoc, verified_live=nlive)
code = exit_code_of(len(fails), len(unverified))

problems = []
# ---- 可判率：把「实际等级更低」变成能数的东西（`--history PATH` 启用） ----
# 一个三天两头 UNVERIFIED 的 4b，和从没运行过的过滤器是同一类：**都在输出上长得像在工作**。
# 不做持久化就没数据；那就明说没数据，不许假装。
HIST = None
for _i, _a in enumerate(sys.argv):
    if _a == "--history" and _i + 1 < len(sys.argv):
        HIST = sys.argv[_i + 1]
rate_line = ""
if HIST:
    try:
        hist = []
        if os.path.exists(HIST):
            with open(HIST, encoding="utf-8") as f:
                hist = json.load(f)
        hist = (hist + [dict(mode=mode, doc=STAT["doc"][:], live=STAT["live"][:])])[-20:]
        with open(HIST, "w", encoding="utf-8") as f:
            json.dump(hist, f, ensure_ascii=False)
        for layer in ("doc", "live"):
            v = sum(h[layer][0] for h in hist)
            u = sum(h[layer][1] for h in hist)
            if v + u < 3:
                continue
            r = v / float(v + u)
            if r < 2.0 / 3.0:
                # 算式消「反推」；标签消「位置」——两个都在，读者不必知道我们的约定就能读对。
                # 2026-11-30：先有 `7/23`（分母是谁要反推），后有 `5/（5+16=21）`（算式有了，
                # 但仍要记住斜线左边是已核、右边是总数）。加标签才彻底。
                rate_line += ("[DOWNGRADE] 层=%s 可判率(已核=%d / 总数=%d)=%.2f，低于 2/3 —— "
                              "本层不再计入强度（可得性也是强度的一部分）\n"
                              % (layer, v, v + u, r))
    except Exception as e:  # noqa: BLE001
        rate_line = "[UNVERIFIED] 历史文件读写失败：%s\n" % str(e)[:80]
else:
    rate_line = "[NODATA] 可判率需要 --history PATH（本次没给，不假装有数）\n"

e0 = manifest_error(executed, total)
if e0:
    problems.append("执行条数与独立清单不符：%s —— 有断言没执行，或被重复计数；这正是探针 C 要抓的" % e0)
e1 = invariant_error(len(fails), len(unverified), code)
if e1:
    problems.append("退出码与计数打架：%s" % e1)
e2 = summary_close_error(summary)
if e2:
    problems.append("汇总不闭合：%s" % e2)
for p in problems:
    print("\n[INCONSISTENT] %s —— 这次结果不可读，先修脚本" % p)
if problems:
    code = 1

out = JSONT
for i, a in enumerate(sys.argv):
    if a == "--json-out" and i + 1 < len(sys.argv):
        out = sys.argv[i + 1]
try:
    with open(out, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2, sort_keys=True)
    print("\n写出 %s（运生产物，别提交进库）：%s"
          % (os.path.basename(out), json.dumps(summary, ensure_ascii=False, sort_keys=True)))
except OSError as e:
    print("\n[UNVERIFIED] 写 %s 失败：%s" % (out, e))

print("\n=== 自证(文档) %d 项 / 现取(远端) %d 项 / FAIL %d / UNVERIFIED %d ==="
      % (ndoc, nlive, len(fails), len(unverified)))
for u in unverified:
    print("[UNVERIFIED] %s — %s" % u)
for f in fails:
    print("[FAIL] %s" % f)
sys.stdout.write(rate_line)
print("[DONE] recheck-corpus 正常结束（这一行不在，就是没跑完，别读上面的数）")
sys.exit(code)
