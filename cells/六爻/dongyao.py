# -*- coding: utf-8 -*-
"""从「本卦变变卦」的卦名反推动爻位置。

## 为什么这条路可靠
原文里「动」字标记和变卦爻交错排，抽不准（上一轮已证）。
但**动爻的定义就是「变卦与本卦阴阳不同的那几爻」**——
只要两个卦名都对，动爻位置是唯一的，不需要文本里的「动」字。

## 反推方法
卦名直接给出上下八卦（天风姤＝乾上巽下），八卦给三爻阴阳，
拼成六位二进制（初爻在最低位），逐位比，不同处即位动爻。
"""
import sys
import pathlib

sys.stdout.reconfigure(encoding="utf-8")
HERE = pathlib.Path(__file__).parent
sys.path.insert(0, str(HERE))
from duanfa import TRI, XIANG_INV, GUA  # noqa: E402


def bits_of(name):
    """卦名 → 六位串（初爻在最左）。TRI 的三元组是 (初,中,上) 顺序。"""
    if name not in GUA:
        return None
    _, _, up, low = GUA[name]
    return tuple(TRI[low]) + tuple(TRI[up])


def dong_from(ben, bian):
    """本卦、变卦名 → 动爻位列表（1-6）。"""
    a, b = bits_of(ben), bits_of(bian)
    if a is None or b is None:
        return None, "卦名未识: %s/%s" % (ben, bian)
    if len(a) != 6 or len(b) != 6:
        return None, "位数异常"
    return [i + 1 for i in range(6) if a[i] != b[i]], None


if __name__ == "__main__":
    print("=== 正例：卦名推位与已知案例对照 ===")
    # 增删卜易 [001] 乾为天 变 天小畜（书中作「天小畜」，即风天小畜）
    for ben, bian in [("乾为天", "风天小畜"), ("乾为天", "乾为天"),
                      ("水火既济", "水雷屯"), ("泽地萃", "天火同人")]:
        d, err = dong_from(ben, bian)
        print("  %s → %s : 动爻 %s %s" % (ben, bian, d, err or ""))
    print()
    print("=== 负例（必须响）===")
    d, err = dong_from("乾为天", "不存在的卦名")
    print("  不存在的变卦 →", d, err, "（应为 None + 报错）")
    d2, _ = dong_from("乾为天", "乾为天")
    print("  本变相同 → 动爻 %s（应为空列表）" % d2)
