# -*- coding: utf-8 -*-
"""第二轮冻结测试 —— 只跑一次。

## 预注册 v3（commit c6a30f6，跑之前入库）
合格样本 n>=30，弃权率 <0.20，平衡准确率 >=0.80，95% 区间下界 >0.50，四缺一按三态判。

## 样本来源
《增删卜易》中开发集 23 例、第一轮 33 例**均未用过**的案例，
**按原书出现顺序取前 31 条可明确判定者，未挑选**。
"""
import sys
import math
import pathlib

sys.stdout.reconfigure(encoding="utf-8")
HERE = pathlib.Path(__file__).parent
sys.path.insert(0, str(HERE))
from duanfa_v3 import judge  # noqa: E402

# (本卦, 变卦或None, 月, 日干, 日支, 占事, 真值, 原文)
ROUND2 = [
    ("雷水解", "震为雷", "未", "丙", "子", "仆人为祸否", "吉", "庄上住过半月两仆不能相害"),
    ("地泽临", "火泽睽", "巳", "戊", "辰", "防流兵", "吉", "屡次遇兵变或有惊无险"),
    ("乾为天", "火天大有", "巳", "丙", "戌", "通乡避乱", "吉", "皆从南避得免于难"),
    ("巽为风", "天风姤", "巳", "乙", "酉", "父寿", "凶", "果终于本年冬至日"),
    ("火天大有", "乾为天", "申", "丙", "辰", "弟兄和好否", "吉", "果有金弟属猴后登申榜"),
    ("水火既济", "泽火革", "未", "辛", "丑", "兄弟还有", "吉", "后果异母有出"),
    ("地天泰", None, "酉", "辛", "巳", "夫妇将来和睦否", "凶", "后竟生离"),
    ("天雷无妄", "风地观", "巳", "丁", "未", "夫妻偕老否", "凶", "生过九子并无一存"),
    ("天风姤", "火山旅", "亥", "丙", "辰", "子易养否", "凶", "死于次年五月"),
    ("风雷益", "风地观", "酉", "丙", "子", "木经能发否", "凶", "逃至桥头跌折右足"),
    ("雷火丰", "泽火革", "亥", "丙", "戌", "道考", "吉", "果取案首"),
    ("泽风大过", "火风鼎", "申", "乙", "巳", "岁考", "吉", "后果取超等补禀"),
    ("地天泰", None, "午", "乙", "卯", "岁焉", "吉", "姑取三等"),
    ("水地比", "风地观", "寅", "乙", "未", "升迁", "吉", "果得升于亥月"),
    ("水山蹇", "水天需", "戌", "辛", "酉", "何日补官", "凶", "果于八月丁艰"),
    ("雷地豫", "天地否", "丑", "乙", "卯", "援例", "凶", "名败身丧"),
    ("风泽中孚", "山泽损", "申", "戊", "辰", "上书", "凶", "八月削职"),
    ("雷火丰", "火山旅", "未", "戊", "申", "因避误军粮已被劫", "吉", "果得首唱传胪"),
    ("风水涣", "泽天夬", "卯", "壬", "辰", "父何时起用", "吉", "果应于寅年"),
    ("泽火革", None, "酉", "戊", "午", "求财", "吉", "果得财"),
    ("水火既济", "风水涣", "巳", "丁", "巳", "求财", "吉", "果于次日送来"),
    ("天火同人", None, "申", "丁", "卯", "出行谒见贵人", "吉", "果于出空之日见官财利得意"),
    ("山雷颐", None, "寅", "己", "亥", "收货", "凶", "存货堆积四年朽坏大半大亏其本"),
    ("雷泽归妹", "兑为泽", "子", "己", "丑", "何时得价", "吉", "果于正月勃然大长"),
    ("山火贲", None, "寅", "己", "酉", "脱货于何时", "吉", "果去不数日得价出脱"),
    ("地泽临", None, "午", "戊", "子", "往楚买豆", "吉", "竟得厚利"),
    ("风山渐", "巽为风", "巳", "戊", "申", "鹌鹑", "凶", "果于次年寅月休妻"),
    ("地天泰", None, "巳", "丁", "卯", "婚于何时", "吉", "连生二子"),
    ("雷山小过", "雷地豫", "辰", "戊", "辰", "孕男女", "吉", "果于壬申日生女产母平安"),
    ("火山旅", "艮为山", "酉", "戊", "申", "母在外何时来", "吉", "后果在外平安"),
    ("泽火革", "泽天夬", "亥", "甲", "子", "仆人何日回", "吉", "果于巳日到"),
]

total = len(ROUND2)
pairs, abstain, instrument, skipped = [], [], [], []
for ben, bian, yue, rg, rz, zs, truth, txt in ROUND2:
    r, err, dong = judge(ben, bian, yue, rg, rz, zs)
    if r is None:
        # 区分仪器误差与模型"给不出"
        if err in ("本卦未识",):
            instrument.append((ben + "/" + zs, err))
        else:
            skipped.append((ben + "/" + zs, err))
        continue
    if r["判"] == "平":
        abstain.append((ben + "/" + zs, "判平"))
        continue
    pairs.append((truth, r["判"]))


def stats(ps):
    tp = sum(1 for t, p in ps if t == "吉" and p == "吉")
    fn = sum(1 for t, p in ps if t == "吉" and p == "凶")
    fp = sum(1 for t, p in ps if t == "凶" and p == "吉")
    tn = sum(1 for t, p in ps if t == "凶" and p == "凶")
    n = len(ps)
    rj = tp / (tp + fn) if tp + fn else 0.0
    rx = tn / (tn + fp) if tn + fp else 0.0
    bal = (rj + rx) / 2
    se = math.sqrt(rj * (1 - rj) / (tp + fn) + rx * (1 - rx) / (tn + fp)) / 2 if (tp + fn) and (tn + fp) else 0
    return dict(n=n, tp=tp, fn=fn, fp=fp, tn=tn, rj=rj, rx=rx, bal=bal, se=se,
                acc=(tp + tn) / n if n else 0)


s = stats(pairs)
r_abstain = (len(abstain) + len(skipped)) / total
print("=" * 72)
print("第二轮冻结测试（预注册 v3，commit c6a30f6）")
print("=" * 72)
print("总取样本 %d 条" % total)
print("  合格样本 n=%d" % s["n"])
print("  弃权（判平/给不出）%d 条，弃权率 %.1f%%" % (len(abstain) + len(skipped), 100 * r_abstain))
if abstain:
    print("    判平：%s" % [x[0] for x in abstain])
if skipped:
    print("    给不出：%s" % skipped)
if instrument:
    print("  仪器误差 %d 条（不计入、单列）：%s" % (len(instrument), instrument))
print()
print("真值分布：吉 %d / 凶 %d" % (
    sum(1 for t, p in pairs if t == "吉"), sum(1 for t, p in pairs if t == "凶")))
print("混淆：真吉→判吉%2d 判凶%2d ｜ 真凶→判吉%2d 判凶%2d" % (s["tp"], s["fn"], s["fp"], s["tn"]))
print("吉召回 %.3f ｜ 凶召回 %.3f" % (s["rj"], s["rx"]))
lo, hi = s["bal"] - 2 * s["se"], s["bal"] + 2 * s["se"]
print("准确率 %.1f%%" % (100 * s["acc"]))
print("**平衡准确率 %.3f**（基线 0.500）  95%% 区间 [%.3f, %.3f]" % (s["bal"], lo, hi))
print()
ok = [s["n"] >= 30, r_abstain < 0.20, s["bal"] >= 0.80, lo > 0.50]
names = ["n>=30", "弃权率<20%", "平衡准确率>=0.80", "区间下界>0.50"]
for nm, v in zip(names, ok):
    print("  %-18s %s" % (nm, "✓" if v else "✗"))
if all(ok):
    v = "超过基线"
elif not ok[0]:
    v = "未完成（n<30）"
else:
    v = "没有证据"
print()
print("预注册判定 → **%s**" % v)
if not all(ok) and ok[0] and s["bal"] < 0.50 and hi < 0.50:
    print("（区间上界 %.3f 也 < 0.50，此情形按预注册可报「低于基线」）" % hi)
elif not all(ok) and s["bal"] < 0.50:
    print("（点估计低于 0.50，但区间含 0.50，**不得**报「低于基线」）")
