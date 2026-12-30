#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""线1·闸门漏回归（2026-12-28）

每个实漏都给合成坏稿（旧版应放行/漏响）与最小修复正例。
只写 shared-tools 下临时目录，不碰 ledger/真实盘/私人数据/树外路径。
用法：在 shared-tools 目录 py -3 -B -X utf8 test-line1-gates.py
退出码：0 全部符合期望；1 有不符合。
"""
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PY = sys.executable
ENV = dict(os.environ, PYTHONIOENCODING='utf-8', PYTHONUTF8='1')
RESULTS = []


def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, HERE / filename)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def check(name, ok, detail=''):
    RESULTS.append((name, bool(ok), detail))
    print('%-4s %-34s %s' % ('PASS' if ok else 'FAIL', name, detail[:160]))


def run(cmd, cwd=None):
    p = subprocess.run([PY, '-B', '-X', 'utf8'] + cmd, cwd=str(cwd or ROOT),
                       capture_output=True, text=True, encoding='utf-8',
                       errors='replace', env=ENV, timeout=90)
    return p.returncode, (p.stdout or '') + (p.stderr or '')


def main():
    ng = load('l1_narrative', 'narrative-gate.py')
    og = load('l1_othermind', 'othermind-gate.py')
    tg = load('l1_term', 'term-plain-pair.py')
    lg = load('l1_liuyao', 'liuyao-gate.py')

    # A. narrative-gate: N2 牌单不能替正文串联；N4 分界后原问/否定式已见
    n1 = ('【盘面】宝剑二正位、死神逆位、星币四逆位\n\n'
          '宝剑二正。\n死神逆。\n星币四逆。\n')
    iss, _info, app = ng.check(n1)
    check('narrative.N2_panel_no_link', app and any('N2' in x for x in iss), str(iss[:1]))
    n2 = ('死神逆和星币四逆连起来看，旧的不散。她对你有意。\n\n'
          '以上是解读正文。\n他问的是：正缘什么时候到。\n')
    iss, _info, app = ng.check(n2)
    check('narrative.N4_ask_in_notes', app and any('N4' in x for x in iss), str(iss[:1]))
    n3 = '问正缘。死神逆和星币四逆连起来看，旧的不散。从未见过面，她对你有意。\n'
    iss, _info, app = ng.check(n3)
    check('narrative.N4_negated_met', app and any('N4' in x for x in iss), str(iss[:1]))
    n4 = '问正缘。已认识她，死神逆和星币四逆连起来看，旧的不散。\n'
    iss, _info, app = ng.check(n4)
    check('narrative.pos_known_met', app and not iss, str(iss[:1]))
    rc, out = run([str(HERE / 'narrative-gate.py'), '--selftest'])
    check('narrative.selftest', rc == 0 and 'selftest bad=0' in out, out[-80:])
    with tempfile.TemporaryDirectory(dir=HERE, prefix='l1-json-') as td:
        na = Path(td) / 'na.md'
        na.write_text('今天天气挺好，出去走走。\n', encoding='utf-8')
        rc, out = run([str(HERE / 'narrative-gate.py'), str(na), '--json'])
        try:
            data = json.loads(out)
        except ValueError:
            data = {}
        check('narrative.json_na_exit2',
              rc == 2 and data.get('ok') is False and data.get('applicable') is False,
              'rc=%s ok=%s' % (rc, data.get('ok')))

    # B. othermind-gate: 五栏只查公开正文；全称断言扩充且否定语境不误伤
    o1 = ('她觉得你挺好的，不过最近有点忙。\n\n'
          '以上是解读正文。\n'
          '【内部记录】倾向可能；行动回消息；一周；如果你问；按现状；失效。\n')
    iss, _info, app = og.check(o1)
    check('othermind.columns_only_notes',
          app and any('缺栏' in x for x in iss) and len(iss) >= 5, str(iss[:2]))
    good = ('她的倾向是可能下周主动回消息。如果你这周先问，按现状她会回一半；'
            '若你停两周，她可能自己来找。若她本周主动约见，此判断失效。\n')
    iss, _info, app = og.check(good)
    check('othermind.pos_five_columns', app and not iss, str(iss[:1]))
    for tag, extra in [
            ('abs_certain_contact', '她一定会主动联系你。'),
            ('abs_mind_think', '她心里觉得你不错。'),
            ('abs_certain_not_love', '她肯定不爱你。')]:
        iss, _info, app = og.check(good + extra)
        check('othermind.' + tag,
              app and any('全称内心断言' in x for x in iss), str(iss[:1]))
    for tag, extra in [
            ('deny_not_guarantee', '这不代表她一定会回来。'),
            ('deny_not_sure', '我不确定她是不是一定会回来。'),
            ('deny_not_necessarily', '她不一定回来。')]:
        iss, _info, app = og.check(good + extra)
        check('othermind.' + tag, app and not iss, str(iss[:1]))
    with tempfile.TemporaryDirectory(dir=HERE, prefix='l1-json-') as td:
        na = Path(td) / 'na.md'
        na.write_text('今天天气挺好，出去走走。\n', encoding='utf-8')
        rc, out = run([str(HERE / 'othermind-gate.py'), str(na), '--json'])
        try:
            data = json.loads(out)
        except ValueError:
            data = {}
        check('othermind.json_na_exit2',
              rc == 2 and data.get('ok') is False and data.get('applicable') is False,
              'rc=%s ok=%s' % (rc, data.get('ok')))

    # C. term-plain-pair: 整段豁免只给纯结构行/代码围栏，引用块照查
    def term_issues(text):
        return (tg.check(text)[0] + tg.check_timing_numeric(text)
                + tg.check_pseudo_plain(text) + tg.check_advice_tagged(text)
                + tg.check_long_sentence(text))
    bad_t = '> 应爻父母亥，月建生之。\n\n> 伏神兄弟寅在飞神之下，且旬空，需待冲实。\n'
    check('term.neg_blockquote', bool(term_issues(bad_t)), str(term_issues(bad_t)[:1]))
    check('term.neg_heading_same_block',
          bool(term_issues('# 解读\n应爻父母亥，月建生之。\n\n伏神兄弟寅在飞神之下，且旬空，需待冲实。')),
          'heading+term must not be exempt')
    check('term.neg_sep_same_block',
          bool(term_issues('---\n应爻父母亥，月建生之。\n\n伏神兄弟寅在飞神之下，且旬空，需待冲实。')),
          'separator+term must not be exempt')
    good_t = ('> 应爻父母亥，月建生之。这一头是对方在压着你，先别急着追。\n\n'
              '> 伏神兄弟寅在飞神之下，需等冲开才现。你先稳住自己的节奏。\n')
    check('term.pos_blockquote_plain', not term_issues(good_t), str(term_issues(good_t)[:1]))
    rc, out = run([str(HERE / 'term-plain-pair.py'), '--selftest'])
    check('term.selftest', rc == 0 and 'selftest 10/10' in out, out[-80:])

    # D. liuyao-gate: Y1 单字不充依据；Y3 不靠《》也识别卦象取象
    y1_bad = ('本卦记录放在这里。\n\n这一次应该多给对方空间。\n\n玄武说他在回避。\n\n'
              '来源：通行读法。\n【成败依据】用神旺相，能成。\n')
    issues, _info = lg.check(y1_bad)
    check('liuyao.Y1_yinggai_not_basis',
          lg.is_liuyao(y1_bad) and any(x.startswith('Y1') for x in issues), str(issues[:1]))
    y1_ok = ('本卦用神旺相，世爻得力。\n\n玄武临应爻，父母持世。\n\n'
             '来源：通行读法。\n【成败依据】用神旺相，日辰生之，故能成。\n')
    issues, _info = lg.check(y1_ok)
    check('liuyao.pos_full_chain', lg.is_liuyao(y1_ok) and not issues, str(issues[:2]))
    y3_bad = ('本卦用神旺相，世爻得力。\n\n玄武临应爻，父母持世。\n\n'
              '来源：通行读法。\n【成败依据】卦象是咸，主感通，所以能成。\n')
    issues, _info = lg.check(y3_bad)
    check('liuyao.Y3_guaxiang_no_book',
          lg.is_liuyao(y3_bad) and any(x.startswith('Y3c') for x in issues), str(issues[:1]))

    # E. reading-ship 数字稿 smoke（othermind/narrative 已按 2026-12-27 主人令不在出口串；本脚本只验闸本身）
    body = ('这次还看不出双方在走近。倾向是可能先有试探，快则一周、慢则一个月。\n\n'
            '一次回信只能说明接了话。若你先追着问，对方会缩回去；按现状会拖着，'
            '若对方主动约见，此判断失效。')
    record = '''以上是解读正文。下面是内部记录。
规则版本：v4
发布时刻：2026-12-15T06:00:00+08:00
主断门：梅花易数
起卦法：数字 99/88
原问事件：关系走近
判断事件：关系走近
用所指：双方互动能否持续
本卦：火地晋
动爻：1
互卦：水山蹇
变卦：火雷噬嗑
体：离火
用：坤土
取象：离指表达，坤指承接。
生克：体生用
变后生克：用生体
依据：一开始需要自己多付出，后来才有得到回应的可能。
反证：若双方都主动安排下次见面并兑现，就应重新评估走近的可能。
应期：说不清，动静未记录，不给日期。'''
    with tempfile.TemporaryDirectory(dir=HERE, prefix='l1-ship-') as td:
        td = Path(td)
        draft = td / 'meihua.md'
        draft.write_text(body + '\n' + record, encoding='utf-8')
        rc, out = run([str(HERE / 'reading-ship.py'), str(draft), '--check',
                       '--log', str(td / 'log.jsonl'), '--numbers', '99/88',
                       '--event', '关系走近'])
        log = json.loads((td / 'log.jsonl').read_text(encoding='utf-8'))
        names = [x['checker'] for x in log['checks']]
        check('ship.meihua_smoke',
              rc == 0 and log['approved'] is True and 'meihua-gate.py' in names,
              'rc=%s checks=%s' % (rc, names))

    # F. check-reading 旧事实闸未受线1影响（owner 已还原它，不串新闸）
    neg = ROOT / 'cells' / '塔罗' / '_tests' / 'neg-d1-missing-card-7in6.md'
    rc, out = run([str(HERE / 'check-reading.py'), str(neg)])
    check('check_reading.fact_gate_intact',
          rc == 1 and '结论: 不许发' in out, 'rc=%s' % rc)

    bad = [r for r in RESULTS if not r[1]]
    print('=== line1-gates: %d/%d PASS, %d FAIL ==='
          % (len(RESULTS) - len(bad), len(RESULTS), len(bad)))
    return 1 if bad else 0


if __name__ == '__main__':
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.exit(main())
