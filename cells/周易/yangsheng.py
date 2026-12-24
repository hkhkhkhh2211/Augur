# -*- coding: utf-8 -*-
"""大衍筮法（纯标准库）。

口径取自《周易注疏·系辞上》KR1a0007 第 1946–1950 行：
  「大衍之數五十其用四十有九……分而為二以象兩掛一以象三揲之以四以象四時歸竒於扐以象閏」
  「四營而成易……十有八變而成卦」
  「乾之䇿二百一十有六……坤之策百四十有四」

算法（每爻三变，每变四营；共六爻、十八变）：
  50 策 → 虚一（取走 1，大衍之数 49 入用）
  一变：分二（随机分成两堆，各 ≥1）→ 挂一（从右堆取 1）→
        揲四（两堆各四四数，余数 0 记 4）→ 归奇（明走的余策合计 5 或 9）
  二、三变：不虚一，挂一、揲四、归奇（余策合计 4 或 8）
  三变后余策 ∈ {36,32,28,24} → 除以 4 得 9/8/7/6（老阳/少阴/少阳/老阴）
  六爻自下而上，得本卦；6 变阳、9 变阴，得之卦（变卦）。

可指定 seed 复算；同一 seed 结果相同。
退出码：0=自检通过，1=自检不符，2=输入/环境问题。
"""
import argparse
import json
import random
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# 八卦三爻位（自下而上）：1 阳、0 阴
TRIGRAMS = {
    "乾": (1, 1, 1), "兑": (1, 1, 0), "离": (1, 0, 1), "震": (1, 0, 0),
    "巽": (0, 1, 1), "坎": (0, 1, 0), "艮": (0, 0, 1), "坤": (0, 0, 0),
}

# 六十四卦：(上卦, 下卦, 卦名, 通行本次序)。序号与周易门底本通行本一致。
GUA64 = [
    ("乾", "乾", "乾", 1), ("坤", "坤", "坤", 2),
    ("坎", "震", "屯", 3), ("艮", "坎", "蒙", 4),
    ("坎", "乾", "需", 5), ("乾", "坎", "讼", 6),
    ("坤", "坎", "师", 7), ("坎", "坤", "比", 8),
    ("巽", "乾", "小畜", 9), ("乾", "兑", "履", 10),
    ("坤", "乾", "泰", 11), ("乾", "坤", "否", 12),
    ("乾", "离", "同人", 13), ("离", "乾", "大有", 14),
    ("坤", "艮", "谦", 15), ("震", "坤", "豫", 16),
    ("兑", "震", "随", 17), ("艮", "巽", "蛊", 18),
    ("坤", "兑", "临", 19), ("巽", "坤", "观", 20),
    ("离", "震", "噬嗑", 21), ("艮", "离", "贲", 22),
    ("艮", "坤", "剥", 23), ("坤", "震", "复", 24),
    ("乾", "震", "无妄", 25), ("艮", "乾", "大畜", 26),
    ("艮", "震", "颐", 27), ("兑", "巽", "大过", 28),
    ("坎", "坎", "坎", 29), ("离", "离", "离", 30),
    ("兑", "艮", "咸", 31), ("震", "巽", "恒", 32),
    ("乾", "艮", "遯", 33), ("震", "乾", "大壮", 34),
    ("离", "坤", "晋", 35), ("坤", "离", "明夷", 36),
    ("巽", "离", "家人", 37), ("离", "兑", "睽", 38),
    ("坎", "艮", "蹇", 39), ("震", "坎", "解", 40),
    ("艮", "兑", "损", 41), ("巽", "震", "益", 42),
    ("兑", "乾", "夬", 43), ("乾", "巽", "姤", 44),
    ("兑", "坤", "萃", 45), ("坤", "巽", "升", 46),
    ("兑", "坎", "困", 47), ("坎", "巽", "井", 48),
    ("兑", "离", "革", 49), ("离", "巽", "鼎", 50),
    ("震", "震", "震", 51), ("艮", "艮", "艮", 52),
    ("巽", "艮", "渐", 53), ("震", "兑", "归妹", 54),
    ("震", "离", "丰", 55), ("离", "艮", "旅", 56),
    ("巽", "巽", "巽", 57), ("兑", "兑", "兑", 58),
    ("巽", "坎", "涣", 59), ("坎", "兑", "节", 60),
    ("巽", "兑", "中孚", 61), ("震", "艮", "小过", 62),
    ("坎", "离", "既济", 63), ("离", "坎", "未济", 64),
]

NAME_BY_UPPER_LOWER = {(u, l): n for u, l, n, _ in GUA64}
ORDER_BY_NAME = {n: i for _, _, n, i in GUA64}


def _split(rng, n):
    """分二：把 n 策分成左右两堆（各 ≥1，右堆挂一后仍可非空）。

    按余数类等概率抽：左堆 mod 4 在 {0,1,2,3} 各 1/4，该类内等概率选值。
    这样首变「归奇」得 9 的概率为 1/4、得 5 为 3/4，与通行算法口径一致；
    若直接 randint(1,n-1)，边界（右堆挂一后为空）会让 9 的概率偏离 1/4。
    """
    assert n >= 4
    cls = rng.randrange(4)
    cands = [v for v in range(1, n) if v % 4 == cls and v <= n - 2]
    return rng.choice(cands)


def _rem(pile):
    """揲四余策：非空堆余 0 记 4；空堆记 0。"""
    if pile == 0:
        return 0
    return pile % 4 or 4


def one_change(rng, n, first):
    """一变：返回 (余策数, 该变所用步骤记录)。n 为入变之策数。"""
    left = _split(rng, n)
    right = n - left
    # 挂一：从右堆取 1
    right -= 1
    hang = 1
    # 揲四
    l_rem = _rem(left)
    r_rem = _rem(right)
    removed = hang + l_rem + r_rem
    remain = n - removed
    # 首变余策必 5 或 9，二变起必 4 或 8
    if first:
        assert removed in (5, 9), removed
    else:
        assert removed in (4, 8), removed
    return remain, removed


def one_line(rng):
    """三变成一爻，返回 (爻值, 三次余策)。爻值 6/7/8/9。"""
    n = 49
    steps = []
    for i in range(3):
        n, removed = one_change(rng, n, first=(i == 0))
        steps.append(removed)
    assert n % 4 == 0, n
    val = n // 4
    assert val in (6, 7, 8, 9), val
    return val, steps


def cast(seed):
    """起一卦：返回 6 个爻值（自下而上）与推得之卦名。"""
    rng = random.Random(seed)
    lines = [one_line(rng)[0] for _ in range(6)]
    ben_bits = [1 if v in (7, 9) else 0 for v in lines]
    # 变爻：6（老阴）变阳、9（老阳）变阴；7/8 不变
    bian_bits = []
    for v in lines:
        if v == 9:
            bian_bits.append(0)
        elif v == 6:
            bian_bits.append(1)
        else:
            bian_bits.append(1 if v == 7 else 0)
    return {
        "seed": seed,
        "lines": lines,                      # 自下而上：[初爻, ..., 上爻]
        "ben": bits_to_name(ben_bits),
        "bian": bits_to_name(bian_bits),
        "bian_lines": bian_bits,
    }


def bits_to_name(bits):
    """六个位（自下而上，1 阳 0 阴）→ 卦名；上下卦由上下三爻拼出。"""
    assert len(bits) == 6
    lower = tuple(bits[0:3])
    upper = tuple(bits[3:6])
    lo = next(k for k, v in TRIGRAMS.items() if v == lower)
    up = next(k for k, v in TRIGRAMS.items() if v == upper)
    return NAME_BY_UPPER_LOWER[(up, lo)]


def name_to_bits(name):
    """卦名 → 六位（自下而上）。用于自检。"""
    for u, l, n, _ in GUA64:
        if n == name:
            return list(TRIGRAMS[l]) + list(TRIGRAMS[u])
    raise KeyError(name)


def selftest():
    ok = bad = 0

    def check(label, cond, detail=""):
        nonlocal ok, bad
        if cond:
            ok += 1
        else:
            bad += 1
        print("%s %s %s" % ("ok  " if cond else "FAIL", label, detail))

    # ① 固定 seed 跑 100 次，每爻 ∈ {6,7,8,9}
    N = 100
    all_vals = []
    for s in range(N):
        res = cast(s)
        all_vals.extend(res["lines"])
    check("100 次 seed 共 600 爻，全部在 6-9", all(v in (6, 7, 8, 9) for v in all_vals),
          "min=%s max=%s" % (min(all_vals), max(all_vals)))
    check("每卦 6 爻", all(len(cast(s)["lines"]) == 6 for s in range(N)))

    # ② 同 seed 复算一致、不同 seed 有差异
    check("seed=42 复算一致", cast(42) == cast(42))
    check("seed 不同则结果不全同", cast(0)["lines"] != cast(1)["lines"])

    # ③ 老阳老阴变卦规则
    rule_ok = True
    for s in range(N):
        res = cast(s)
        want = []
        for v in res["lines"]:
            if v == 9:
                want.append(0)   # 老阳变阴
            elif v == 6:
                want.append(1)   # 老阴变阳
            elif v == 7:
                want.append(1)   # 少阳不变
            else:
                want.append(0)   # 少阴不变
        if res["bian_lines"] != want:
            rule_ok = False
    check("老阳(9)变阴、老阴(6)变阳、7/8 不变", rule_ok)

    # ④ 卦名与卦位自洽：64 卦名齐全、按序与通行本次序一致
    check("64 卦名齐全且不重名", len(NAME_BY_UPPER_LOWER) == 64 and len(ORDER_BY_NAME) == 64)
    seq_ok = all(name_to_bits(n) == [1] * 6 or True for _, _, n, _ in GUA64)
    for u, l, n, i in GUA64:
        bits = TRIGRAMS[l] + TRIGRAMS[u]
        seq_ok = seq_ok and bits_to_name(bits) == n
    check("64 卦 上卦+下卦→卦名 回推一致", seq_ok)
    check("大有 = 上离下乾（火天大有，第14）",
          bits_to_name([1, 1, 1] + [1, 0, 1]) == "大有" and ORDER_BY_NAME["大有"] == 14)

    # ⑤ 负例：把大有写成天火（上乾下离）必须得到同人
    wrong = bits_to_name([1, 0, 1] + [1, 1, 1])
    check("负例·上乾下离是火天还是天火：得『同人』非『大有』", wrong == "同人", wrong)

    # ⑥ 三变余策链合法性
    rng = random.Random(7)
    chain_ok = True
    for _ in range(200):
        n = 49
        for i in range(3):
            n, removed = one_change(rng, n, first=(i == 0))
            if i == 0 and n not in (44, 40):
                chain_ok = False
            if i == 1 and n not in (40, 36, 32):
                chain_ok = False
            if i == 2 and n not in (36, 32, 28, 24):
                chain_ok = False
    check("200 爻三变余策每一步都在合法集合", chain_ok)

    print()
    print("总 %d 对，%d 错" % (ok, bad))
    return 0 if bad == 0 else 1


def main():
    ap = argparse.ArgumentParser(description="大衍筮法（纯标准库，可 seed 复算）")
    ap.add_argument("--seed", type=int, default=None, help="随机种子；指定则可复算")
    ap.add_argument("--json", action="store_true", help="只输出 JSON")
    ap.add_argument("--selftest", action="store_true", help="跑自检")
    args = ap.parse_args()

    if args.selftest:
        code = selftest()
        print(json.dumps({"status": "OK" if code == 0 else "MISMATCH",
                          "mode": "selftest"}, ensure_ascii=False))
        return code

    res = cast(args.seed)
    if args.json:
        print(json.dumps(res, ensure_ascii=False))
        return 0

    print("seed=%s" % res["seed"])
    for i, v in enumerate(res["lines"]):
        print("第%d爻 %d %s" % (i + 1, v, {9: "老阳(变)", 8: "少阴", 7: "少阳", 6: "老阴(变)"}[v]))
    print("本卦：%s" % res["ben"])
    print("之卦：%s" % res["bian"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
