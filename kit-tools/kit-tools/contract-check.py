#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""contract-check.py — 把「出口契约」的五个格子做成能跑的负例。

契约见 `tools/出口契约-20261130.md`：每条出口要能回答五件事——
① 跑完了吗 ② 有东西被检查吗 ③ 有多少没被检查 ④ 成败码分开吗 ⑤ 多条件时取哪个码。

**为什么要有这个脚本**：契约写在纸上会漏。今晚漏过三次——`[DONE]` 漏在早退路径、
`[EMPTY]` 漏在兄弟工具、优先级漏在多条件同时成立。**空的那一格不会报错**，
只有拿负例去撞它才会响。

用法：
    python contract-check.py            # 跑全部
    python contract-check.py --verbose

退出码：0 全过；1 有 FAIL
"""
import hashlib
import os
import subprocess
import sys
import tempfile

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:  # noqa: BLE001
        pass

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(HERE)
REPO = os.path.dirname(KIT)
PY = sys.executable
CHECK = os.path.join(KIT, "tools", "check-quotes.py")
SCAN = os.path.join(REPO, "tools", "scan-ctrl.py")
CORPUS = os.path.join(KIT, "corpus", "增删卜易.txt")


def run(cmd):
    p = subprocess.run([PY, "-u"] + cmd, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def case(name, ok, detail=""):
    print("  %-52s %s%s" % (name, "PASS" if ok else "**FAIL**",
                            ("  " + detail) if detail and not ok else ""))
    return 0 if ok else 1


def main():
    bad = 0
    td = tempfile.mkdtemp(prefix="contract-")
    print("== 出口契约负例（临时目录 %s）==" % os.path.basename(td))

    # ① 跑完：正常退出末行必须有带 exit 的 [DONE]
    code, out = run([CHECK, "--card", os.path.join(KIT, "八字",
                     "03-取法卡-以日为主与六格法-20261130.md"),
                     "--corpus", os.path.join(KIT, "corpus", "渊海子平.txt")])
    last = [l for l in out.strip().split("\n") if l.strip()][-1]
    bad += case("① 正常退出 → 末行 [DONE] 带 exit=",
                "[DONE]" in last and "exit=" in last, last[:70])

    # ② 有东西被检查：空目录不能报 CLEAN
    empty = os.path.join(td, "empty")
    os.makedirs(empty, exist_ok=True)
    code, out = run([SCAN, "--root", empty])
    bad += case("② 空目录 → [EMPTY] 且非零码",
                "[EMPTY]" in out and code != 0, "code=%d" % code)

    # ③ 没检查的报数：造夹具文件应被 [跳过夹具] 点名
    fx = os.path.join(td, "fx")
    os.makedirs(fx, exist_ok=True)
    with open(os.path.join(fx, "neg-bel.txt"), "w", encoding="utf-8", newline="") as f:
        f.write("abc" + chr(7) + "def")
    code, out = run([SCAN, "--root", fx])
    bad += case("③ 夹具 → [跳过夹具] 逐条列出",
                "[跳过夹具]" in out and "neg-bel.txt" in out, out[:70])

    # ③b 短引用要报数（不检查，但要看得见）
    card = os.path.join(td, "short.md")
    with open(card, "w", encoding="utf-8", newline="") as f:
        f.write("# 测试\n\n这里有个短串「没有」，还有一个「不准」。\n")
    code, out = run([CHECK, "--card", card, "--corpus", CORPUS])
    bad += case("③b 短引用 → [SHORT] 报数", "[SHORT]" in out, out[:70])

    # ④ 码分开：状态表（无引文）默认不判失败；加 --require-quotes 才判
    status = os.path.join(td, "某门状态表.md")
    with open(status, "w", encoding="utf-8", newline="") as f:
        f.write("# 状态表\n\n没有任何引文的状态表。\n")
    c1, o1 = run([CHECK, "--card", status, "--corpus", CORPUS])
    c2, o2 = run([CHECK, "--card", status, "--corpus", CORPUS, "--no-require-quotes"])
    bad += case("④ 默认严：无引文的状态表也 5；显式 --no-require-quotes 才 0",
                c1 == 5 and c2 == 0, "c1=%d c2=%d" % (c1, c2))

    # ⑤ 优先级：无引文 + 一处 SUSPECT → 4，不是 5
    mix = os.path.join(td, "mix.md")
    with open(mix, "w", encoding="utf-8", newline="") as f:
        f.write("# 测试\n\n这句是我方转述，却给了「一个没有出处的说法」。\n")
    c, o = run([CHECK, "--card", mix, "--corpus", CORPUS])
    bad += case("⑤ 无引文 + SUSPECT → exit=4（不被 EMPTY 吞）", c == 4, "code=%d" % c)

    # ⑥ 默认值往哪边倒：无引文的「取法卡」不靠开关也必须失败；状态类自动免
    kit_card = os.path.join(td, "某门取法卡.md")
    with open(kit_card, "w", encoding="utf-8", newline="") as f:
        f.write("# 取法卡\n\n写漏了，一条引文都没有。\n")
    c6, o6 = run([CHECK, "--card", kit_card, "--corpus", CORPUS])
    stat2 = os.path.join(td, "某门总览.md")
    with open(stat2, "w", encoding="utf-8", newline="") as f:
        f.write("# 总览\n\n状态表。\n")
    c7, o7 = run([CHECK, "--card", stat2, "--corpus", CORPUS])
    bad += case("⑥ 默认严：无引文的取法卡 → 5（不靠开关）",
                c6 == 5, "code=%d" % c6)
    c8, o8 = run([CHECK, "--card", stat2, "--corpus", CORPUS, "--no-require-quotes"])
    bad += case("⑥b 状态类名字只是提示：总览 → 5；显式 --no-require-quotes → 0",
                c7 == 5 and c8 == 0, "c7=%d c8=%d" % (c7, c8))

    # ⑦ 名字不可绕过：把缺引文的卡片改名成状态类，仍然 5
    hack = os.path.join(td, "参考-名字里塞了参考.md")
    with open(hack, "w", encoding="utf-8", newline="") as f:
        f.write("# 取法卡\n\n写漏了，一条引文都没有。\n")
    c9, o9 = run([CHECK, "--card", hack, "--corpus", CORPUS])
    bad += case("⑦ 改名绕过 → 仍然 exit=5（名字只提示不免责）", c9 == 5, "code=%d" % c9)

    # ⑧ 工具自指纹：输出必须能回答「这是哪个版本的工具有效的」
    # ⑧ **不只看有没有指纹，还要看它是不是自己的**：
    # 工具自报的 hash 是**自述**（它算自己）；这里由**另一个程序**独立算一次再比。
    # 2026-11-30 同事指出：只判「有没有这一行」时，写死 DEADBEEF 的假工具照样 PASS。
    c10, o10 = run([CHECK, "--card", kit_card, "--corpus", CORPUS])
    import hashlib
    import re as _re
    def _real_hash(path):
        with open(path, "rb") as f:
            return hashlib.sha256(f.read()).hexdigest().upper()[:8]
    claimed = _re.search(r"工具：check-quotes\.py SHA256 前8 ([0-9A-F]{8})", o10)
    real = _real_hash(CHECK)
    fp_ok = bool(claimed) and claimed.group(1) == real
    bad += case("⑧ 自指纹必须等于外部独立计算的 hash",
                fp_ok, "自报=%s 实际=%s" % (claimed.group(1) if claimed else "无", real))

    print("\n  --- %s ---" % ("八格全过" if not bad else "%d 格 FAIL" % bad))
    print("[DONE] contract-check 正常结束（这一行不在，就是没跑完）")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
