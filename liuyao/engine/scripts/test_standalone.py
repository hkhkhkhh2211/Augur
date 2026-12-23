"""Small golden regression set for the standalone Skill runtime."""

from pathlib import Path

from cast_lines import _automatic_cast, _manual_cast
from cast_one_line import cast_one
from build_model_packet import FOLLOW_UP_POLICY, ROUTING_POLICY, SYSTEM_PROMPT, _load_method
from classify_sensitive import classify
from liuyao_core import build_chart, validate_lines
from render_chart_text import render
from render_final_report import build_final_report
from run_liuyao import run
from verify_facts import verify_report


def check(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def main() -> None:
    project_root = Path(__file__).resolve().parent.parent
    skill_text = (project_root / "SKILL.md").read_text(encoding="utf-8")
    coin_guide = (project_root / "references" / "manual-coin-casting.md").read_text(encoding="utf-8")
    follow_up_guide = (project_root / "references" / "follow-up-dialogue.md").read_text(encoding="utf-8")
    check("系统不会根据硬币图案自动判断正反" in skill_text, "manual coin mode lacks proactive side guidance")
    check("面额数字／文字的一面记为“正”" in skill_text and "国徽、花卉等图案面记为“反”" in skill_text, "default physical coin sides mismatch")
    check("请按顺序反馈六次结果" in skill_text and "正=字／面额面，反=国徽／花卉面" in skill_text, "manual coin response format missing")
    check("正面记 3，反面记 2" in skill_text and "第一次是初爻" in skill_text, "manual coin counting prompt mismatch")
    check("Agent 必须主动展示" in coin_guide, "manual coin guidance is not mandatory")
    check("不重新起卦" in follow_up_guide and "不事后改写原始结论" in follow_up_guide, "follow-up lock guide mismatch")
    tun = build_chart(
        [7, 8, 8, 6, 7, 8],
        day_ganzhi="庚戌", month_branch="未",
        cast_at="2026-08-04T11:17:00+08:00",
        question_category="career", question_subtype="job_search",
    )
    chart = tun["chart"]
    check(chart["originalHexagram"]["name"] == "水雷屯", "original hexagram mismatch")
    check(chart["changedHexagram"]["name"] == "泽雷随", "changed hexagram mismatch")
    check((chart["palace"], chart["shiPosition"], chart["yingPosition"]) == ("坎", 2, 5), "palace/shi/ying mismatch")
    check(chart["voidBranches"] == ["寅", "卯"], "void branches mismatch")
    check(chart["lines"][3]["changedLine"]["returnRelation"] == "other", "changed relation mismatch")
    check(chart["hiddenLines"][0]["sixRelative"] == "妻财", "hidden relative mismatch")
    check(len(tun["analysis"]["candidates"]) == 2, "career yongshen candidates mismatch")

    qian = build_chart(
        [7, 7, 7, 7, 7, 7],
        day_ganzhi="甲子", month_branch="子",
        cast_at="2026-01-01T12:00:00+08:00",
    )["chart"]
    check(qian["originalHexagram"]["name"] == "乾为天", "pure Qian mismatch")
    check((qian["palace"], qian["shiPosition"], qian["yingPosition"]) == ("乾", 6, 3), "pure Qian palace mismatch")

    kun_change = build_chart(
        [6, 8, 8, 8, 8, 8],
        day_ganzhi="甲子", month_branch="子",
        cast_at="2026-01-01T12:00:00+08:00",
    )["chart"]
    check(kun_change["originalHexagram"]["name"] == "坤为地", "pure Kun mismatch")
    check(kun_change["changedHexagram"]["name"] == "地雷复", "Kun-to-Fu mismatch")

    # Invalid line types must never be silently coerced into valid values.
    for bad_lines in ([6.9, 7, 8, 9, 6, 7], [True, 7, 8, 9, 6, 7], ["6", 7, 8, 9, 6, 7]):
        try:
            validate_lines(bad_lines)
        except (TypeError, ValueError):
            pass
        else:
            raise AssertionError(f"malformed line input accepted: {bad_lines!r}")
    for bad_day in ("??", "甲子x", "甲丑"):
        try:
            build_chart([7, 8, 8, 6, 7, 8], day_ganzhi=bad_day, month_branch="子", cast_at="2026-01-01T00:00:00+08:00")
        except ValueError:
            pass
        else:
            raise AssertionError(f"invalid dayGanzhi accepted: {bad_day!r}")

    manual = _manual_cast("正反反/正正反/反反反/正反反/正正正/正正反")
    check([row["value"] for row in manual] == [7, 8, 6, 7, 9, 8], "manual casting mismatch")

    automatic = _automatic_cast()
    check(len(automatic) == 6 and all(row["value"] in (6, 7, 8, 9) for row in automatic), "automatic casting mismatch")

    markdown = render(tun)
    check("水雷屯" in markdown and "泽雷随" in markdown and "| 爻位 |" in markdown and "伏神" in markdown, "Markdown chart mismatch")
    check("本内容基于玄学体系生成" in markdown, "Markdown safety disclaimer mismatch")
    check(_load_method("career")["methodId"] == "liuyao-career-v4", "career method version mismatch")
    check("先审题取用并处理用神多现" in SYSTEM_PROMPT, "interpretation order prompt mismatch")
    check("不可等权计票" in SYSTEM_PROMPT, "evidence priority prompt mismatch")
    check("总结与行动" in SYSTEM_PROMPT and "诚实但不泄气" in SYSTEM_PROMPT, "closing action summary prompt mismatch")
    check("不因当前日期变化重算原盘" in FOLLOW_UP_POLICY, "follow-up calendar lock missing")
    check("不自动重做 HTML 或分享图" in FOLLOW_UP_POLICY, "follow-up delivery lock missing")
    check(classify("未来三个月求职是否顺利").allowed, "ordinary question was blocked")
    check(not classify("怀孕后孩子会不会健康").allowed, "sensitive pregnancy question was not blocked")
    check(classify("孩子在学校健康快乐吗").allowed, "ordinary child wellbeing question was over-blocked")
    adversarial = verify_report("本卦为乾为天。世爻在五爻。初爻为官鬼。", tun)
    check(not adversarial["accepted"] and len(adversarial["errors"]) >= 3, "fabricated chart facts escaped audit")
    natural_adversarial = verify_report("二爻妻财卯木静。", tun)
    check(not natural_adversarial["accepted"], "natural no-copula line-relative claim escaped audit")
    inference = verify_report("此事可能先难后易，辰日或有机会，仍需结合现实条件。", tun)
    check(inference["accepted"], "traditional inference was incorrectly constrained")

    # 2026-12-15：verify_facts 新增三类「对程序盘事实反写」的检查（用神/视角/域、
    # 生克方向、回头生克）。每条都给正例与负例；判据只认 chart/analysis 事实。
    GOLD_FIXED = dict(lines_bottom_up=[7, 8, 8, 6, 7, 8], day_ganzhi="庚戌",
                      month_branch="未", cast_at="2026-08-04T11:17:00+08:00")
    msg_chart = build_chart(question_category="message", question_text="她回我消息了吗", **GOLD_FIXED)
    rel_chart = build_chart(question_category="relationship", question_perspective="male",
                            question_text="我和她还能继续发展吗", **GOLD_FIXED)
    ok_ys = verify_report("用神是四爻父母申金。本卦为水雷屯。", msg_chart)
    check(ok_ys["accepted"], "correct message yongshen declaration should pass")
    bad_ys = verify_report("男问婚恋，取官鬼为用神。", rel_chart)
    check(not bad_ys["accepted"] and any(e["type"] == "yongshen_mismatch" for e in bad_ys["errors"]),
          "wrong yongshen declaration should fail")
    bad_swap = verify_report("男问婚恋，取妻财为用神。", msg_chart)
    check(not bad_swap["accepted"], "message chart with marriage yongshen should fail")
    bad_sk = verify_report("日辰戌土生世爻寅木。", msg_chart)
    check(not bad_sk["accepted"] and any(e["type"] == "shengke_direction" for e in bad_sk["errors"]),
          "reversed shengke direction should fail")
    ok_sk = verify_report("月建未土生四爻申金。", msg_chart)
    check(ok_sk["accepted"], "correct shengke direction should pass")
    bad_ret = verify_report("父母申金动化亥水回头克。", msg_chart)
    check(not bad_ret["accepted"] and any(e["type"] == "return_relation" for e in bad_ret["errors"]),
          "wrong return relation should fail")
    ok_ret = verify_report("父母申金动化亥水。", msg_chart)
    check(ok_ret["accepted"], "plain 动化 without 回头 claim should pass")
    one_shot = run("未来三个月能否找到合适工作", "career", "lines", "Asia/Shanghai", "7,8,8,6,7,8", None)
    check(one_shot["result"]["analysis"]["questionContext"]["domain"] == "career", "one-shot Agent route mismatch")
    check(one_shot["result"]["chart"]["originalHexagram"]["name"] == "水雷屯", "one-shot chart mismatch")
    check(len(one_shot["prompt"]) > 1000, "one-shot Agent prompt missing")
    wealth_route = run("我开了个网店，这两个月能不能回本盈利？", "wealth", "lines", "Asia/Shanghai", "7,8,8,6,7,8", None)
    check("liuyao-wealth-v1" in wealth_route["prompt"], "Agent-selected wealth method was not loaded")
    check('"authority": "advisory"' in wealth_route["prompt"], "routing guidance was not marked advisory")
    check('"yongshenRelative"' not in wealth_route["prompt"].split('"routingGuidance"', 1)[0], "routing-derived yongshen leaked into deterministic facts")
    forced_career = run("我开了个网店，这两个月能不能回本盈利？", "career", "lines", "Asia/Shanghai", "7,8,8,6,7,8", None)
    check("liuyao-career-v4" in forced_career["prompt"], "question keywords overrode the Agent-selected route")
    check("不是盘面事实" in ROUTING_POLICY, "routing policy does not distinguish guidance from facts")
    female_relationship = run("我和他还能继续发展吗", "relationship", "lines", "Asia/Shanghai", "7,8,8,6,7,8", None, "female")
    check(female_relationship["result"]["analysis"]["questionContext"]["perspective"] == "female", "relationship perspective was not passed through")
    unspecified_relationship = run("我们还能继续发展吗", "relationship", "lines", "Asia/Shanghai", "7,8,8,6,7,8", None)
    check(unspecified_relationship["result"]["analysis"]["yongshenRelative"] is None, "unspecified relationship perspective was forced into a gender route")

    # 2026-12-15 D01「男女视角改取用不改盘」：换 perspective 只许换用神，不许改盘面。
    # 修前 male(妻财落伏神) 的 candidates 直接引用 hiddenLines 原字典，写 timingCandidates
    # 回盘面 → 同一盘 male/female 的 hiddenLines 不等。这是取用改盘。
    #
    # 2026-12-15 三修（按验收方口径）：
    #   协议比较的是 **盘面 chart 相等**（result['chart']），不是整个 run 结果相等——
    #   analysis 里用神（妻财/官鬼）与候选数（男 1 条伏神 / 女 2 条）本来就该不同，
    #   抹平它们才是错。artifacts 路径也允许不同。
    #   run() 两次调用各自取当前时刻 → castAt 天然不同，故用固定时刻测 run() 路径。
    import datetime as _dt
    import run_liuyao as _rl

    class _FixedDt(_dt.datetime):
        @classmethod
        def now(cls, tz=None):
            fixed = _dt.datetime(2026, 12, 15, 12, 0, 0,
                                 tzinfo=_dt.timezone(_dt.timedelta(hours=8)))
            return fixed.astimezone(tz) if tz else fixed

    fixed_kw = dict(
        lines_bottom_up=[7, 8, 8, 6, 7, 8], day_ganzhi="庚戌", month_branch="未",
        cast_at="2026-08-04T11:17:00+08:00", question_category="relationship",
    )
    male_chart = build_chart(question_perspective="male", **fixed_kw)
    female_chart = build_chart(question_perspective="female", **fixed_kw)
    check(male_chart["chart"] == female_chart["chart"],
          "build_chart: perspective changed chart face")
    check(male_chart["analysis"]["yongshenRelative"] == "妻财", "male relationship yongshen must be 妻财")
    check(female_chart["analysis"]["yongshenRelative"] == "官鬼", "female relationship yongshen must be 官鬼")
    check(all("timingCandidates" not in h for h in male_chart["chart"]["hiddenLines"]),
          "candidate timing leaked back into chart hiddenLines")

    # run() 真实路径：固定 moment，chart 必须逐字段相等；用神/候选必须各自不同且非空
    _orig_dt = _rl.datetime
    _rl.datetime = _FixedDt
    try:
        via_male = run("我和他还能继续发展吗", "relationship", "lines", "Asia/Shanghai",
                       "7,8,8,6,7,8", None, "male")
        via_female = run("我和他还能继续发展吗", "relationship", "lines", "Asia/Shanghai",
                         "7,8,8,6,7,8", None, "female")
    finally:
        _rl.datetime = _orig_dt
    mc = via_male["result"]["chart"]
    fc = via_female["result"]["chart"]
    check(mc == fc, "run(): perspective changed result['chart'] (chart face must be equal)")
    check(mc["castAt"] == fc["castAt"], "run(): fixed-moment castAt not equal")
    check(via_male["result"]["analysis"]["yongshenRelative"] == "妻财"
          and via_female["result"]["analysis"]["yongshenRelative"] == "官鬼",
          "run(): perspective did not change yongshen")
    ca_m = via_male["result"]["analysis"]["candidateArguments"]
    ca_f = via_female["result"]["analysis"]["candidateArguments"]
    check(bool(ca_m) and bool(ca_f), "run(): candidateArguments empty")
    check(len(ca_m) != len(ca_f), "run(): candidateArguments count should differ (伏神 1 vs 官鬼 2)")
    check([c["candidateRef"] for c in ca_m] != [c["candidateRef"] for c in ca_f],
          "run(): candidateArguments same for male/female")
    print("D01 run(): result['chart'] equal (%d fields); yongshen 妻财/官鬼; candidates %d vs %d"
          % (len(mc), len(ca_m), len(ca_f)))

    # 2026-12-15 D01「消息 / 婚姻分流」：交付规范 L12「问消息不等于问婚姻，按占信口径检
    # 父母爻，另核世应指向是否确为该人」。message 域用神是**消息载体（父母）**，
    # 婚恋仍是男妻财/女官鬼；同 fixed moment 下原盘不得因换域而变。
    _rl.datetime = _FixedDt
    try:
        via_message = run("她回我消息了吗", "message", "lines", "Asia/Shanghai",
                          "7,8,8,6,7,8", None)
        via_general = run("随便看看", "general", "lines", "Asia/Shanghai",
                          "7,8,8,6,7,8", None)
    finally:
        _rl.datetime = _orig_dt
    msg_an = via_message["result"]["analysis"]
    check(msg_an["yongshenRelative"] == "父母", "message domain yongshen must be 父母 (message carrier)")
    check(msg_an["selectionCompleteness"] == "complete", "message domain selection should be complete")
    check(bool(msg_an["candidates"]), "message domain should have 父母 candidates")
    check(all(c["sixRelative"] == "父母" for c in msg_an["candidates"]),
          "message candidates must all be 父母, not 财/官")
    check("liuyao-message-v1" in via_message["prompt"], "message methodId not loaded")
    check("消息载体" in via_message["prompt"], "message method lacks carrier-vs-person boundary")
    check(via_message["result"]["chart"] == mc,
          "message domain must not change chart face (same fixed moment/lines)")
    check(via_general["result"]["analysis"]["yongshenRelative"] is None,
          "general domain must stay unspecified (no keyword-forced route)")
    # 婚恋域仍按男女视角取财/官，未被 message 路由带跑
    check(via_male["result"]["analysis"]["yongshenRelative"] == "妻财"
          and via_female["result"]["analysis"]["yongshenRelative"] == "官鬼",
          "relationship domain semantics changed by message route")
    # 显式 category 不被问题关键词劫持：问句带「消息」但显式选 relationship，仍走婚恋财官
    check(forced_career["result"]["analysis"]["yongshenRelative"] == "官鬼",
          "explicit career route must not be changed by keywords")
    keyword_message = run("她回我消息了吗，我们的关系能成吗", "relationship", "lines", "Asia/Shanghai",
                          "7,8,8,6,7,8", None, "male")
    check(keyword_message["result"]["analysis"]["yongshenRelative"] == "妻财",
          "消息 keyword must not override an explicit relationship route")
    print("D01 message: yongshen 父母 (carrier); relationship still 妻财/官鬼; same chart face")
    single = cast_one(1)
    check(single["positionName"] == "初爻" and single["value"] in (6, 7, 8, 9), "single-line casting mismatch")
    report = """## 直接判断

这件事有推进空间，但需要先处理当前阻力。

## 盘面依据

- 本卦为水雷屯，变卦为泽雷随。
- 世爻在二爻，应爻在五爻。

## 现实建议

先验证需求，再决定投入节奏。
"""
    final_html, final_audit = build_final_report(one_shot, report)
    check(final_audit["accepted"], "valid final report failed audit")
    check("综合解读" in final_html and "这件事有推进空间" in final_html, "interpretation missing from final HTML")
    check("水雷屯" in final_html and "泽雷随" in final_html, "chart missing from final HTML")
    rejected_html, rejected_audit = build_final_report(one_shot, "本卦为乾为天。")
    check(not rejected_audit["accepted"] and not rejected_html, "invalid report produced final HTML")
    print("standalone fortune-liuyao regression: existing golden cases passed + 6 validation negatives")


if __name__ == "__main__":
    main()
