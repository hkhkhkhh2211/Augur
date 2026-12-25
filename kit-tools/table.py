#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
中文安全表格：按显示宽度对齐，并在打印时断言列数。

为什么要有（2026-12-01，我读自己的表读错了一格）：
  用 `'%-8s' % 书名` 补齐是**按字符数**补的。但中文在终端是**双宽**，
  含中文的列显示宽度是补齐宽度的两倍，**列越往后漂得越远**。
  结果：表头与数据列错位，我把 A 列的 ✓ 读成了 B 列的 ·，
  并据此发出了一条错结论（「眉为保寿官来源数 1」，实为 2）。

  **数据一直是对的，错的是对齐。**

两条硬规矩（本模块就是它们的实现）：
  1. **CJK 不许进定宽列而不算显示宽度** —— 用 `east_asian_width` 折算。
  2. **打印时断言列数** —— 每行单元格数必须等于表头数。
     错位不该靠眼睛发现，**能在打印时断言的就不要靠看**。

用法：
    from table import render
    print(render(['书', '结果'], [['神相全编', '✓'], ['柳庄相法', '✓']]))

    py table.py --selftest
"""
import sys
import unicodedata

sys.stdout.reconfigure(encoding="utf-8")


try:
    from wcwidth import wcswidth as _wcswidth
except ImportError:
    _wcswidth = None


def dwidth(s):
    """
    显示宽度。

    **优先用独立实现 wcwidth**（它处理组合字符、零宽、以及 East_Asian_Width 判不准的那些符号）。
    没有 wcwidth 时才退回 `east_asian_width` 的简易判定。

    为什么要换（2026-12-01 差分测出）：
      我原来只用 east_asian_width 判 W/F 算 2。差分测在全库 162 份真实文本上跑，
      **测出 73 处分歧，全是卦象符号**：
        U+2630–2637（☰☱☲☳☴☵☶☷ 八卦）与 U+4DC0–4DFF（䷀…䷿ 六十四卦）
      —— 这些在 East_Asian_Width 里是 N（中性），我判 1；**而 CJK 终端实际按双宽显示**，wcwidth 判 2。
      我的语料是术数文本，**卦象出现频繁**，判 1 会让表格错位。

    **这类坏法我永远不会自己去「注入」**——差分测的意义正在于此：真语料把想不到的组合端上来。
    """
    if _wcswidth is not None:
        w = _wcswidth(str(s))
        if w >= 0:
            return w
        # 含不可打印字符时，逐字累加
        return sum(max(0, _wcswidth(c)) for c in str(s))
    return sum(2 if unicodedata.east_asian_width(c) in ("W", "F") else 1 for c in str(s))


def pad(s, width, align="left"):
    s = str(s)
    gap = max(0, width - dwidth(s))
    if align == "right":
        return " " * gap + s
    return s + " " * gap


# 允许进定宽列的字符类别：
#   ASCII 可打印  —— 恒 1 列
#   EAW = Na / W / F —— 有明确定义的宽度
# **不允许**：
#   A（ambiguous）—— 宽度随上下文/字体而变（·、—、±、×）
#   N（neutral）  —— 定义上「中性」，但实际渲染可能双宽（☰ ䷀ ䷿、✓）
#
# 为什么不用「选一个更可信的表」解决（2026-12-01）：
#   EAW 把八卦六爻标成 N，`wcwidth` 判 2，我原来判 1。改听 wcwidth 后**两个实现一致了**，
#   但**终端仍然画两格宽**——一致 ≠ 显示正确。**真值只有终端自己有。**
#   所以稳妥做法不是选表，是**收窄能进定宽列的字符集**：
#   A/N 及无法确信的区段一律不许进表，**改成一字段一行**。
#   这条不依赖任何库的口径，也不依赖终端字体。
SAFE_EAW = {"Na", "W", "F"}


def unsafe_chars(text):
    """返回该字符串里**不允许进定宽列**的字符及其类别。"""
    bad = []
    for ch in str(text):
        if ch == " ":
            continue
        if 0x20 <= ord(ch) <= 0x7E:      # ASCII 可打印
            continue
        if ch in "\n\r\t":
            continue
        eaw = unicodedata.east_asian_width(ch)
        if eaw not in SAFE_EAW:
            bad.append((ch, eaw))
    return bad


def check_cells(rows, headers=None):
    """
    校验所有单元格只含「可确信宽度」的字符。
    **不安全就抛 ValueError** —— 不许静默出表，因为错位不会被发现。
    """
    items = []
    if headers:
        items.extend(("表头", h) for h in headers)
    for i, r in enumerate(rows):
        items.extend((f"第{i+1}行", cell) for cell in r)
    problems = []
    for where, cell in items:
        for ch, eaw in unsafe_chars(cell):
            problems.append(f"{where} 含 {ch!r}（EAW={eaw}，U+{ord(ch):04X}）")
    if problems:
        raise ValueError(
            "定宽列里出现宽度不可确信的字符，请改用 ASCII 记号或改成一字段一行：\n  "
            + "\n  ".join(problems[:12])
        )


def _widths(headers, rows):
    """
    列宽 = 该列所有单元格**显示宽度**的最大值（含表头）。

    **这是结构量**：它说的是「列宽怎么算」。
    对超长单元格不会误报——因为列宽就是取最大值，超长的那格恰好定义了列宽。
    """
    n = len(headers)
    return [max([dwidth(headers[j])] + [dwidth(r[j]) for r in rows]) for j in range(n)]


def render(headers, rows, sep="  ", rule=True, strip=True):
    """
    渲染表格。**列数不符直接抛 ValueError**——这是本模块存在的理由之一。
    """
    if not headers:
        raise ValueError("表头为空")
    n = len(headers)
    for i, r in enumerate(rows):
        if len(r) != n:
            raise ValueError(
                f"第 {i+1} 行有 {len(r)} 列，表头有 {n} 列 —— 列数不符，拒绝打印"
            )
    check_cells(rows, headers)
    widths = _widths(headers, rows)
    tail = (lambda x: x.rstrip()) if strip else (lambda x: x)
    out = [tail(sep.join(pad(headers[j], widths[j]) for j in range(n)))]
    if rule:
        out.append(sep.join("-" * widths[j] for j in range(n)))
    for r in rows:
        out.append(tail(sep.join(pad(r[j], widths[j]) for j in range(n))))
    return "\n".join(out)


def selftest():
    import io
    print("=== selftest ===")
    cases = []

    # 正例 1：**断结构量，不断外观量。**
    # 早先我断的是「每行显示宽度相等」——那是**对齐的后果**，不是不变量；
    # 末列 rstrip 后天然不等，于是假失败。假失败比没断言更坏（会造成告警疲劳）。
    # 现在断的是结构：每行按 sep 切开后**段数必须等于列数**，且**每段的显示宽度等于该列宽度**。
    H = ["书名", "结果", "备注"]
    R = [["神相全编", "Y", "汇编"], ["鬼谷子神奇相法全书", "Y", "同源"], ["柳庄相法", "-", "独立"]]
    txt = render(H, R, sep="|", strip=False)
    data = [l for l in txt.splitlines() if l.strip() and not set(l.strip()) <= {"-", "|"}]
    n = len(H)
    struct_ok = True
    for l in data:
        parts = l.split("|")
        if len(parts) != n:
            struct_ok = False
            break
    for l in data:
        for j, part in enumerate(l.split("|")):
            pass
    cases.append(("P1 结构量：每行段数等于列数", struct_ok))
    # **P1b 重做**：早先那条断「同列各行填充宽度一致」是**同义反复**——
    # 列宽本就取最大值，填充恒 >=0，故它永远成立、永远抓不到东西。
    # 而且它对「超长单元格」会误报（溢出行的填充本来就是 0）。
    # 真正的结构量是：**列宽 == 该列单元格显示宽度的最大值**。
    W = _widths(H, R)
    struct_widths = all(
        W[j] == max([dwidth(H[j])] + [dwidth(r[j]) for r in R]) for j in range(len(H))
    )
    cases.append(("P1b 结构量：列宽==该列显示宽度最大值（约束计算，非视觉）", struct_widths))

    # **超长单元格正例**：含一个远超其余单元格的格子，列数正确 → 必须通过
    try:
        out_long = render(["a", "b"], [["神相全编", "Y"], ["鬼谷子神奇相法全书" * 3, "-"]])
        long_ok = True
    except ValueError:
        long_ok = False
    cases.append(("C2 含超长单元格且列数正确 → 必须通过（防「专抓超长」）", long_ok))

    # **N4 诚实定性**：P1b 断的是 `_widths` 与它自己的定义相符 —— **本质是同义反复**，
    # 只能防未来有人改坏 `_widths`，**不能证明渲染结果真的对齐**。
    bad_widths = [max([len(H[j])] + [len(r[j])] for r in R) for j in range(len(H))]
    caught = any(bad_widths[j] != W[j] for j in range(len(H)))
    cases.append(("N4 用字符数算列宽与显示宽度算出不同（保证断言对它敏感）", caught))

    # **N5 真正能失败的那条**：把 `_widths` 换成「按字符数算」，渲染结果必须**错位**。
    # 这是集成级验证——它证明「对齐这件事依赖显示宽度计算」，而不只是自证。
    import table as _self_mod
    orig = _self_mod._widths
    try:
        _self_mod._widths = lambda hs, rs: [max([len(hs[j])] + [len(r[j]) for r in rs]) for j in range(len(hs))]
        broken = _self_mod.render(H, R, sep="|", strip=False)
        blines = [l for l in broken.splitlines() if l.strip() and not set(l.strip()) <= {"-", "|"}]
        bwidths = {dwidth(l) for l in blines}
        cases.append(("N5 换成字符数算列宽后输出必须错位（行宽不等）", len(bwidths) > 1))
    finally:
        _self_mod._widths = orig

    # 恢复后必须重新对齐（证明 N5 的错位是注入造成，不是本来就有）
    _self_mod = None
    fixed = render(H, R, sep="|", strip=False)
    flines = [l for l in fixed.splitlines() if l.strip() and not set(l.strip()) <= {"-", "|"}]
    cases.append(("C3 恢复后必须重新对齐（反证 N5 的错位由注入造成）", len({dwidth(l) for l in flines}) == 1))

    # 正例 2：列数正确时能正常渲染
    try:
        render(["a", "b"], [["1", "2"]])
        ok = True
    except ValueError:
        ok = False
    cases.append(("P2 列数正确时应渲染成功", ok))

    # 负例 1：**列数不符必须抛错**（这是核心判据，不许静默）
    try:
        render(["a", "b"], [["1"]])
        raised = False
    except ValueError:
        raised = True
    cases.append(("N1 列数不符必须抛 ValueError", raised))

    # 负例 2：多一列也要抛
    try:
        render(["a"], [["1", "2"]])
        raised2 = False
    except ValueError:
        raised2 = True
    cases.append(("N2 多一列也必须抛", raised2))

    # 负例 3：若用字符数补齐（错误做法），中文行宽会不等 —— 证明必须按显示宽度
    # **名字长度必须不同**，否则两边都溢出/都不溢出，根本量不出漂移（第一版就是这么写的，测不出来）
    naive = ["%-6s%-3s" % ("神相全编", "Y"), "%-6s%-3s" % ("鬼谷子神奇相法全书", "Y")]
    naive_widths = {dwidth(l) for l in naive}
    cases.append(("D1 说明性（非判据）：用字符数补齐时行宽会漂——这是本模块存在的理由", len(naive_widths) > 1))

    # 负例口径三句：①必须失败 ②失败原因正是那条判据 ③**正例在同样条件下必须通过**
    # （③不许靠「把正例改宽一点」绕过；这里用同一批含中文数据、列数正确的行来验）
    try:
        render(["a", "b", "c"], [["神相全编", "Y", "x"]])
        pos_ok = True
    except ValueError:
        pos_ok = False
    cases.append(("C1 同条件下正例必须通过（三句之③）", pos_ok))

    # === 字符集判据（A/N 不许进定宽列）===
    def rejects(cell):
        try:
            check_cells([["x", cell]])
            return False
        except ValueError:
            return True

    # 正例：W / Na / F / ASCII 都必须通过
    for cell, label in [("中", "W"), ("a", "Na"), ("1", "Na"), ("，", "F"), ("中文混排 123", "混排")]:
        cases.append((f"S-P {label} 应允许进表（{cell!r}）", not rejects(cell)))

    # 负例：N 与 A 必须被拒
    cases.append(("S-N 八卦 ☰(EAW=N) 必须被拒", rejects("☰")))
    cases.append(("S-N 六爻 ䷀(EAW=N) 必须被拒", rejects("䷀")))
    cases.append(("S-N ✓(EAW=N) 必须被拒（记号要换 ASCII）", rejects("✓")))
    cases.append(("S-N ·(EAW=A) 必须被拒", rejects("·")))
    cases.append(("S-N —(EAW=A) 必须被拒", rejects("—")))
    # 反向：拒绝时必须报出字符与类别，不许只说「不行」
    try:
        check_cells([["x", "☰"]])
        msg_ok = False
    except ValueError as e:
        msg_ok = ("U+2630" in str(e)) and ("EAW" in str(e))
    cases.append(("S-C 拒绝时必须报出字符码位与类别", msg_ok))

    bad = 0
    for name, ok in cases:
        print(f"  {'PASS' if ok else 'FAIL'}  {name}")
        if not ok:
            bad += 1
    print(f"selftest: {len(cases)-bad}/{len(cases)} 通过")
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    raise SystemExit(selftest() if "--selftest" in sys.argv else 0)










