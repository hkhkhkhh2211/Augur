#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""历史交付入口：不作为当前入口使用（2026-11-29 建）

当前入口是 `shared-tools/reading-ship.py`；本文件保留给历史夹具和迁移记录。

为什么要这个文件：
  「该跑哪几个闸门」不能靠记。今天两份稿都是在闸门齐备的情况下发出去的——
  一份边界检查 FAIL、一份元记录占正文，两道门都在，只是没人去敲。
  **缺的不是判据，是一个入口。**

历史用法：
  python shared-tools/pre-deliver.py <稿.md> [--source <源库> --anchor "<起始片段>"]... [--material <材料.md>]...

当前用法：
  python -B shared-tools/reading-ship.py <稿.md> --check --log <临时日志>

退出码（只看这一个数就够）：
  0 = 全过（不适用项会列出来，但不阻断）
  1 = 有 FAIL，不许发
  2 = 边界缺失，不许发（**可操作**：去补边界行）
  3 = 工具崩溃，不许发（**工具坏了**，不是判决）
"""
import argparse
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable


# 必须阻断的闸：exit=2 对它们意味着「这份稿不合格」，不是「本闸不适用」。
# 2026-12-12 人格助手亲手拔出死齿：seed=999999 的稿在 pre-deliver 里报
# NOT-APPLICABLE、RESULT=PASS、exit=0 —— 齿在，咬不到。
GATED = {"yingqi-ledger.py", "ganzhi-check.py", "material-gate.py"}


def run(script, args):
    p = os.path.join(HERE, script)
    if not os.path.exists(p):
        return script, 'NO-BOUNDARY', '检查器不存在（缺失不等于通过）'
    r = subprocess.run([PY, p] + args, capture_output=True, text=True,
                       encoding='utf-8', errors='replace')
    result = None
    for line in (r.stdout or '').splitlines():
        if line.startswith('RESULT='):
            result = line.split('=', 1)[1].strip()
    if result is None:
        # ⚠ 2026-12-12 修：原先「没打 RESULT= 就按崩溃」，于是凡是
        # 用标准退出码（0/1/2）的检查器全被判 CRASH——
        # 我新加的两个（yingqi-ledger / ganzhi-check）第一次接上就被误判。
        # **这是「判据靠某个词出现与否」的老毛病换了个位置。**
        # 改为：没有 RESULT= 时退回用退出码，并明确标注来源。
        #
        # ⚠ 2026-12-12 二修（人格助手亲手拔出死齿）：
        # exit=2 有**两种完全不同的语义**，原先把它们一律当 NOT-APPLICABLE：
        #   · 「本闸不适用于这份稿」（liuyao-gate 认出不是六爻稿）→ 不阻断是对的
        #   · 「这份稿不合格」（台账没 seed／日期算错）→ **必须阻断**
        # 实测：seed=999999 的稿进 pre-deliver 报 NOT-APPLICABLE、
        #       RESULT=PASS、exit=0 —— **齿在，咬不到。**
        # 所以按工具名区分：GATED 里的工具，exit=2 按 FAIL 处理。
        # ⚠ 2026-12-12 三修（人格助手第二次拔刺）：
        #   上一版按**工具名**（GATED）区分 exit=2，方向反了还是错——
        #   把 ganzhi-check 整个放进 GATED，于是它「稿里没有日期断言→不可判」
        #   也被按 FAIL 处理。实测：一份干净六爻稿（无日期断言、seed 在台账）
        #   被判 RESULT=FAIL、exit=1，而 ganzhi-check 只说了「不可判」。
        #
        #   **根因和死齿是同一个：按工具名分类，没按语义分类。**
        #   上次把两种 exit=2 混成一种（都放行），这次还是混成一种（都拦）。
        #
        #   正解（人格助手给的）：**让闸自己声明**——exit=2 时打一行
        #     `GATE=BLOCK`（不合格，不许发） 或 `GATE=NA`（本闸不适用）
        #   pre-deliver 读那行，**不读工具名**。
        code = r.returncode
        gate = None
        for line in (r.stdout or '').splitlines():
            if line.strip().startswith('GATE='):
                gate = line.strip().split('=', 1)[1].strip()
        if code == 0:
            return script, 'PASS', ['（按退出码判定：exit=0）']
        if code == 1:
            return script, 'FAIL', ['（按退出码判定：exit=1）']
        if code == 2:
            if gate == 'BLOCK':
                return script, 'FAIL', ['（闸自声明 GATE=BLOCK：不合格，不许发）']
            if gate == 'NA':
                return script, 'NOT-APPLICABLE', ['（闸自声明 GATE=NA：本闸不适用）']
            # 没声明就按旧规矩（工具名）兜底，并明说这是兜底不是判据
            if script in GATED:
                return script, 'FAIL', ['（exit=2 无 GATE 声明，按工具名兜底为须阻断）']
            return script, 'NOT-APPLICABLE', ['（exit=2 无 GATE 声明，按工具名兜底为不适用）']
        return script, 'CRASH', ['（exit=%d）' % code]
    return script, result, (r.stdout or '').strip().splitlines()[-1:]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('draft')
    ap.add_argument('--source')
    ap.add_argument('--anchor', action='append', default=[])
    ap.add_argument('--material', action='append', default=[])
    ap.add_argument('--table', help='溯源表 json（有则跑归属与精度）')
    a = ap.parse_args()

    if not os.path.exists(a.draft):
        print('稿子不存在: %s' % a.draft)
        print('RESULT=NO-DRAFT')
        return 2

    plan = [('meta-leak-check.py', [a.draft]),
            ('independence-check.py', [a.draft])]
    # ── 2026-12-12 第四齿（人格助手指出）：material-gate 从来没被调用 ──
    # GATED 集合里写着 `material-gate.py`，但 plan 里**没有它**——
    # 也就是说：「交付唯一入口」和「判材闸」是两套并行的东西，谁也不管谁。
    # 后果：①修 material-gate 不会改变任何一次交付；
    #       ②它在 69 份真实稿上 69/69 FAIL，而这一点在交付路径上看不见。
    # **这和 gate-fp-test 是同一个病：验的是一个不参与交付的东西。**
    plan.append(('material-gate.py', [a.draft]))
    # PATCH-2026-12-24-02：对外稿质量闸 G1–G4（术语零出现/首句答问/不写死对方心理/
    # 建议本人可做+可观察）。插在 material-gate 之后、yingqi-ledger 之前；exit=1 按
    # run() 口径判 FAIL，无需 GATE= 声明。只读不改。
    plan.append(('quality-gate.py', [a.draft]))
    if a.source and a.anchor:
        qa = ['--draft', a.draft, '--source', a.source]
        for an in a.anchor:
            qa += ['--anchor', an]
        plan.append(('quote-boundary-check.py', qa))
    if a.material:
        plan.append(('leak-check.py', [a.draft] + a.material))
    if a.table:
        plan.append(('provenance-check.py', ['--draft', a.draft, '--table', a.table]))
    # ── 2026-12-12 插上那一齿（人格助手指出）：台账 ──
    # 原先 pre-deliver 是「交付唯一入口」，但它跑的五个检查器里**没有一个是台账**，
    # 所以 `应验追踪.md` 能静默停摆四天（12-08 之后 88 个盘/稿一条没记）。
    # 现在：台账里找不到这盘的 seed → 不许发（exit 2）。
    plan.append(('yingqi-ledger.py', ['check', '--draft', a.draft]))

    # 我两稿 17 处日期手推全部偏一天（12-28 丁卯 实际是丙子，丁卯在 12-19），
    # 「主判窗口」因此整个错。凡稿里写了「日期（干支）」就用 lunar_python 核。
    plan.append(('ganzhi-check.py', [a.draft]))

    print('交付前检查｜%s' % os.path.basename(a.draft))
    print('=' * 40)
    fails, no_boundary, crashes, skipped = [], [], [], []
    for script, args in plan:
        name, result, tail = run(script, args)
        print('%-26s %s' % (name, result))
        if result in ('FAIL', 'MISS'):
            fails.append(name)
        elif result == 'NO-BOUNDARY':
            no_boundary.append(name)
        elif result == 'CRASH':
            crashes.append(name)
        elif result in ('ALL-NOT-QUOTE', 'UNVERIFIED', 'NOT-APPLICABLE'):
            skipped.append(name)
    print('=' * 40)

    if crashes:
        print('不许发｜工具坏了: %s' % '、'.join(crashes))
        print('  这是崩溃，不是判决：先修工具，别跳过。')
        print('RESULT=CRASH')
        return 3
    if no_boundary:
        print('不许发｜边界缺失: %s' % '、'.join(no_boundary))
        print('  这是可操作的结论：稿里补一行「以上是解读正文。下面这条是追踪记录，不属于解读。」')
        print('RESULT=NO-BOUNDARY')
        return 2
    if fails:
        print('FAIL: %s' % '、'.join(fails))
        print('RESULT=FAIL')
        return 1
    if skipped:
        print('不适用（不等于通过，但按口径不阻断）: %s' % '、'.join(skipped))
        print('RESULT=PASS（%d 项不适用）' % len(skipped))
        return 0
    print('RESULT=PASS')
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except SystemExit:
        raise
    except BaseException as exc:
        print('RESULT=CRASH')
        print('异常: %r' % (exc,))
        sys.exit(3)
