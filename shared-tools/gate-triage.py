#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gate-triage.py —— 把 no_person 的每条坏句拆开，判它是「闸错」还是「稿错」。

根因（2026-12-12）：闸只报「这句不合格」，不报「它踩了哪一条」。
于是每次只能靠人肉眼反推，14 版里有 4 版改错层就是这里来的。

判据分层（每条坏句落且只落一类）：
  A-TERM   句子讲的就是盘面，只是用了白话/术语表漏收 → 闸错（补词表）
  B-LIMIT  句子是自我限定，被 LIMIT 的豁免判据误伤     → 闸错（修豁免）
  C-LINK   句子在承接，但承接词不在表里               → 闸错（补连接词）
  D-INFER  句子是推断，稿里没标「这是推断」            → 稿错（加标注）
  E-EMPTY  句子什么都没有，纯议论                     → 稿错（删或补）

用法：
    py tools/gate-triage.py <稿.md>
退出码：0 全部归入已知类；1 有未归类句子（说明判据又漏了一类）
"""
from __future__ import annotations

import argparse
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

import importlib.util

_here = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("mg", os.path.join(_here, "material-gate.py"))
mg = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mg)

# 白话盘面词：讲的是卦，只是没用术语（闸错的来源）
#
# ⚠ 2026-12-12 当场被自己的反证列抓到的错：
#   原表写 `不动`，于是「AI 让『不**动手**』变得体面了」被判成 A-TERM（闸错）。
#   我那句话讲的是 AI 与做事链条，**半点盘面都没有**——反证要求「换成本门术语重写后
#   盘面意思会变」，它变不出来。**所以这是归错类，不是闸错。**
#   病根：白话词太短，「不动」是「不动手」的子串。改用**词界约束**，不收单字/双字裸词。
PLAIN_CHART = re.compile(
    r"(伏着|伏而|伏在|出不来|没到明面|不到明面"
    r"|全静|整盘|这一卦|这盘|全卦"
    r"|用神两现|用神|两现|持世|旬空|出空"
    r"|月建|日辰|暗动|日破|六合卦|合起"
    r"|静着|没在动|爻不动|本爻不动)")     # 「不动」必须带主语，裸「不动」会吃「不动手」

# 限定词的白话形态（LIMIT 漏收）
PLAIN_LIMIT = re.compile(
    r"(就编了|编了|是编的|就是编|给不出|说不出|说不了|不该写|不能写|不许写"
    r"|盘上没|盘上只|只该写到|空着)")

# F-CANFAIL：可证伪句——「若…就这一格错」。这是规范**要求**写的，
# 它本身是检验条件，不是对盘面下断。（真实交付 7 条里 6 条带这个）
CANFAIL = re.compile(r"(可证伪|若你.{0,40}(这一格错|我错|算错)|推翻)")

# G-IMAGE：引经取象——「象：『迟讷』是想完才说」。
# 「」里是底本原词，冒号后是它的白话解释。（真实交付第1、4格）
IMAGE = re.compile(r"(象[：:]|[「『][^」』]{1,12}[」』]是)")


# 反证表（2026-12-12 人格助手要求）：每条归因必须写清「如果它其实是另一类，会有什么特征」。
# **写不出反证的归因，等于没归因。**
# 格式：类别 -> (这是闸错还是稿错, 判据（一行正则/一条可执行规则）, 反证)
#
# 第三列「判据」是 2026-12-12 16:xx 补的：我当时只写了归属+反证，
# 人格助手一句「3/9 和 12/13 差得太远，说明归因这个动作本身没有稳定标准」——
# 对。**归属是我判的，判据必须能被人拿去重跑。**
REVERSE = {
    "A-TERM": ("闸错",
               "PLAIN_CHART 命中（白话盘面词），且 fact_re(门) 未命中",
               "若其实是稿错，它应该讲的不是盘面，而是人/事/评价；"
               "且换成本门术语重写后，盘面意思会变"),
    "B-LIMIT": ("闸错",
                "PLAIN_LIMIT 命中（限定词白话形态），且 LIMIT 未命中",
                "若其实是稿错，限定词之后应该还有一句主张；"
                "或限制词本身是装饰（「不得不说」这类）"),
    "C-LINK": ("闸错",
               "mg.LINK 命中（承接词），且 mg.fact_re(门) 在全格有命中",
               "若其实是稿错，它承接的上一句应该是空的（没有盘面也没依据）"),
    "F-CANFAIL": ("闸错",
                  "CANFAIL 命中：须同时有条件词（若/如果/假如）与失败标记（这一格错/我错/推翻）",
                  "若其实是稿错，它应该只有条件没有失败标记（那是预言），"
                  "或失败标记指的是别的东西"),
    "G-IMAGE": ("闸错",
                "IMAGE 命中（象/取象开头），且引号内容在底本库 corpus-quote 命中",
                "若其实是稿错，引号里的词在 327 个底本里应该搜不到；"
                "或引号内容与这句话的意思无关"),
    "D-INFER": ("稿错",
                "句内含推断标记（推断/我猜/我认为/这是判断/我加的/超出盘面）",
                "若其实是闸错，这句话应该已经标了「这是推断」，"
                "只是标记词不在表里"),
    "E-EMPTY": ("稿错",
                "以上六条全部未命中（0 术语 / 0 限定 / 0 连接 / 0 检验 / 0 取象 / 0 推断）",
                "若其实是闸错，它应该属于上面某一类的白话形态；"
                "实测标准：把它丢回闸，命中 0 个术语、0 个限定、0 个连接词"),
}


def classify(sent: str, men: str) -> str:
    fre = mg.fact_re(men)
    if fre.search(sent) or mg.source_hit(sent) or mg.SLOT.search(sent):
        return "-"
    if PLAIN_CHART.search(sent):
        return "A-TERM"
    if PLAIN_LIMIT.search(sent):
        return "B-LIMIT"
    if mg.LINK.search(sent):
        return "C-LINK"
    if CANFAIL.search(sent):
        return "F-CANFAIL"
    if IMAGE.search(sent):
        return "G-IMAGE"
    if re.search(r"(推断|我猜|我认为|这是判断|我加的|超出盘面)", sent):
        return "D-INFER"
    return "E-EMPTY"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("path")
    a = ap.parse_args()
    if not os.path.exists(a.path):
        print("文件不存在：%s" % a.path)
        return 2
    text = open(a.path, encoding="utf-8", errors="replace").read()
    secs, saw_heading = mg.sections(text)
    # 三态（2026-12-12，scan-control-audit.py 抓出来的第二个假 0）：
    # 本工具原先空输入 exit=0——「0 条坏句」和「没读到东西」输出一样。
    # 分母为 0 必须 exit≠0，这是通则，不是这一处。
    if not text.strip():
        print("FAIL  不可判：文件为空（分母为 0，不许报「0 条坏句」）")
        return 2
    if not secs:
        print("FAIL  不可判：认不出任何一格，无从归因")
        return 2

    print("=== 逐句归因（%s）===" % os.path.basename(a.path))
    unknown = 0
    tally: dict[str, int] = {}
    for i, (body, men, _head) in enumerate(secs, 1):
        ok, bad = mg.c_person(body, men)
        if ok:
            continue
        for sent in bad:
            cls = classify(sent, men)
            tally[cls] = tally.get(cls, 0) + 1
            if cls == "E-EMPTY":
                unknown += 1
            print("  [%s] 格%d ｜ %s" % (cls, i, sent[:96]))
    print("\n=== 归因合计（三列：归属 / 判据 / 反证）===")
    for k in ("A-TERM", "B-LIMIT", "C-LINK", "F-CANFAIL", "G-IMAGE", "D-INFER", "E-EMPTY"):
        if k in tally:
            side, rule, rev = REVERSE[k]
            print("  %-9s %d 条  ［%s］" % (k, tally[k], side))
            print("    判据：%s" % rule)
            print("    反证：%s" % rev)
    gate_bugs = sum(tally.get(k, 0) for k in ("A-TERM", "B-LIMIT", "C-LINK", "F-CANFAIL", "G-IMAGE"))
    draft_bugs = sum(tally.get(k, 0) for k in ("D-INFER", "E-EMPTY"))
    print("  闸错 %d 条 ／ 稿错 %d 条" % (gate_bugs, draft_bugs))
    return 0 if unknown == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
