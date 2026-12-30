# -*- coding: utf-8 -*-
"""deep_qimen_v2.py —— 隔离版：在 deep_qimen.py 基座上叠加「超神接气置闰」判定与 11 局锚点表。

判定依据与出处（底本 = divination-kit/corpus/）：
  统宗 L62  超神=节气未至符头先到；接气=符头未到节气先到；超有十日止五日
  统宗 L74  置闰只在芒种、大雪二节之后，二至（冬至/夏至）之前；他节超至十日亦不闰
  宝鉴御定 L351  超神/接气/正授定义；超不过十，接不过五；符头先到七日便当作闰
符头 = 最近甲/己日；符头支属子午卯酉=上元，寅申巳亥=中元，辰戌丑未=下元。
判定：符头早于交节 1-10 天=超神，早 7 天以上且只芒种/大雪=置闰候选；同日=正授；
节气早于符头 1-5 天=接气；超>10 或接>5=NA，不硬给。缺 --day/--jie-day 打 NA（正例仍 exit0）。
GATE=NA：非法节气/时干支等，exit 2。
"""
import argparse
import importlib.util
import pathlib
import sys

BASE = str(pathlib.Path(__file__).resolve().parent / "deep_qimen.py")
CORPUS = str(pathlib.Path(__file__).resolve().parents[2] / "corpus")
GAN = "甲乙丙丁戊己庚辛壬癸"
ZHI = "子丑寅卯辰巳午未申酉戌亥"
SHUO = {  # 11 局在底本里的九宫实例锚点（原文行号）；查不到/仅弱锚明写
    "阳四": "元灵经L1403（清明上元阳四局乙庚日丙子时，天禽值符加丙在坤）",
    "阳五": "元灵经L806（立春中元阳五局乙庚日丁巳时）、旨归L1212（阳五局甲寅日癸酉时）",
    "阳六": "秘笈大全L5583（仅『阳六局丙辛日乙未时』一句，弱锚；无逐宫展开）",
    "阳七": "元灵经L931（惊蛰中元阳七局甲己日丁卯时）、旨归L1223（阳七局庚午日乙酉时）",
    "阳八": "旨归L1214（阳八局戊申日丙辰时，符使同杜门、天辅星泊乾宫）",
    "阴一": "元灵经L1390（大暑中元阴一局戊癸日戊午时）、旨归L1246（阴一局甲午日丁卯时）",
    "阴二": "符应经L338（夏至中元阴二局乙庚日丙寅时，六庚在乙宫，天芮直符）",
    "阴四": "旨归L1202（阴四局乙巳日甲申时，符使同泊坤宫，天庚加地庚）",
    "阴五": "未找到，标缺（秘笈大全L5739 只存疑一句『阴五局丁壬日丙午时，九天重出，是否遗漏天柱？俟查』）",
    "阴六": "符应经L304（阴六局戊癸日哺时天蓬为直符）、L344（阴六局甲己日丙寅时天心）",
    "阴七": "旨归L1234（阴七局辛亥日丁酉时，同聚坎一宫，杜门天辅）",
}


def load_base():
    spec = importlib.util.spec_from_file_location("deep_qimen_base", BASE)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def gz_idx(gz):
    if len(gz) != 2 or gz[0] not in GAN or gz[1] not in ZHI:
        return None
    return next(i for i in range(60) if GAN[i % 10] == gz[0] and ZHI[i % 12] == gz[1])


def gz_of(i):
    return GAN[i % 10] + ZHI[i % 12]


def fu_tou(day_idx):
    """从日干支往前找最近甲/己日作符头（当日即甲/己则为当日）。"""
    d = day_idx
    while GAN[d % 10] not in "甲己":
        d = (d - 1) % 60
    return d


def yuan_of(fu_i):
    zhi = ZHI[fu_i % 12]
    if zhi in "子午卯酉":
        return "上"
    if zhi in "寅申巳亥":
        return "中"
    return "下"


def chaoshen(day, jie_day, jie):
    """返回 (判定, 详句)。判不出 → NA，不硬给。"""
    if not day or not jie_day:
        return "NA", "超接置闰: NA（缺日干支；需 --day 与 --jie-day）"
    di, ji = gz_idx(day), gz_idx(jie_day)
    if di is None or ji is None:
        return "NA", "超接置闰: NA（日干支非法：day=%r jie-day=%r）" % (day, jie_day)
    fu = fu_tou(di)
    k = (ji - fu) % 60
    if k > 30:
        k -= 60
    fu_s = gz_of(fu)
    yuan_s = yuan_of(fu)
    head = "符头=%s(%s元) 交节日=%s 符节气差=%+d天" % (fu_s, yuan_s, jie_day, k)
    src = "出处：统宗L62/L74、宝鉴L351"
    if k == 0:
        return "正授", "超接置闰: 正授 | %s | %s" % (head, src)
    if 1 <= k <= 10:
        if k >= 7 and jie in ("芒种", "大雪"):
            return "置闰候选", "超接置闰: 置闰候选（%s后、二至前，超神%d天） | %s | %s" % (jie, k, head, src)
        return "超神", "超接置闰: 超神 | %s | %s" % (head, src)
    if -5 <= k <= -1:
        return "接气", "超接置闰: 接气 | %s | %s" % (head, src)
    return "NA", "超接置闰: NA（超>10或接>5，不硬给） | %s | %s" % (head, src)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--jie", default=None)
    ap.add_argument("--yuan", default=None, choices=[None, "上", "中", "下"])
    ap.add_argument("--hour", default=None)
    ap.add_argument("--day", default=None)
    ap.add_argument("--jie-day", default=None)
    ap.add_argument("--auto", action="store_true")
    ap.add_argument("--now", default=None)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    base = load_base()
    r, err = base.compute(a.jie, a.yuan, a.hour,
                          base.datetime.datetime.fromisoformat(a.now) if a.now else None)
    out = open(a.out, "w", encoding="utf-8") if a.out else sys.stdout
    try:
        if err:
            out.write("GATE=NA\n原因：%s\n" % err)
            out.write(chaoshen(a.day, a.jie_day, a.jie)[1] + "\n")
            return 2
        base.render(r, out)
        out.write("\n【超接置闰】\n  %s\n" % chaoshen(a.day, a.jie_day, a.jie)[1])
        out.write("\n【11局底本锚点】\n")
        for k in ("阳四", "阳五", "阳六", "阳七", "阳八",
                  "阴一", "阴二", "阴四", "阴五", "阴六", "阴七"):
            out.write("  %s: %s\n" % (k, SHUO[k]))
        out.write("  底本目录：%s\n" % CORPUS)
        return 0
    finally:
        if a.out:
            out.close()


if __name__ == "__main__":
    sys.exit(main())
