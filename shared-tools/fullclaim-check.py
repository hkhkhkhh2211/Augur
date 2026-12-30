#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""全称句自检：X 从文件自己抽，再回同一份文件里搜实例。

为什么不用词表：全称是逻辑属性，不是词形。
  「无校勘记」「全是整理本」「一律不报」「均无版本页」——共同点是
  **名词 + 否定/量化**，而那个名词每次都不一样。列词表注定漏下一族。
  所以这里先把 X 从本文抽出来，再拿 X 回本文找实例：
  找到实例 = 这句话和本文打架（同文件内自证伪）。

用法：
  py tools/fullclaim-check.py <文件…> [--quiet]
  py tools/fullclaim-check.py --selftest

口径：
  · 抽取式（正则按句式，不按词表）：无X / 没有X / 不含X / 未收X / 全是X / 一律X / 均无X / 都不X
  · X 取 1–8 个中文字/字母，切到标点或虚词为止
  · 实例 = X 在同一文件中出现在别处（排除本条断言的所在行）
  · 输出只报「候选几处 / 有实例几处 / 具体哪句」
退出码：0＝无矛盾；1＝发现同文件内自证伪；2＝参数/文件错误
"""
import io
import re
import sys

# 句式（抽取用，不是词表）：把 X 抽出来
PATTERNS = [
    re.compile(r'无([\u4e00-\u9fa5A-Za-z]{1,8})'),
    re.compile(r'没有([\u4e00-\u9fa5A-Za-z]{1,8})'),
    re.compile(r'不含([\u4e00-\u9fa5A-Za-z]{1,8})'),
    re.compile(r'未收([\u4e00-\u9fa5A-Za-z]{1,8})'),
    re.compile(r'全是([\u4e00-\u9fa5A-Za-z]{1,8})'),
    re.compile(r'一律([\u4e00-\u9fa5A-Za-z]{1,6})'),
    re.compile(r'均无([\u4e00-\u9fa5A-Za-z]{1,8})'),
    re.compile(r'都不([\u4e00-\u9fa5A-Za-z]{1,6})'),
]
# 「无X」里 X 属固定搭配的（闭集：语法词，不是开放词汇表）
FIXED_PREFIX = set('法论数形限非比需须可疑误线边意奈辜妨')

# X 少于此长度视为噪声（单字命中率极低）
MIN_X_LEN = 2

# 装载处成员断言（不靠夹具）：表要是空的或装错了，这里立刻炸，不等下游
assert '法' in FIXED_PREFIX, '停止表装载异常：法 不在表里（set(...split()) 那类错）'
assert len(FIXED_PREFIX) >= 10, '停止表过小：%d 项，疑似装载失败' % len(FIXED_PREFIX)

# X 常见虚词尾巴，切掉
STOP_TAIL = ['的', '了', '是', '在', '和', '与', '或', '、', '，', '。', '；', '：', '（', '）']


def extract(text, stats=None):
    """从一段文本抽出 (句式命中的 X 列表)。

    stats: 可选的 dict，用于累计被过滤器丢弃的候选数（删除计数）。
    计数必须在过滤发生的同一处累加——另起一段代码去数，就又多一份要信的东西。
    """
    xs = []
    for pat in PATTERNS:
        for m in pat.finditer(text):
            x = m.group(1)
            for t in STOP_TAIL:
                if t in x:
                    x = x.split(t)[0]
            x = x.strip()
            if not x or len(x) < MIN_X_LEN:
                if stats is not None:
                    stats['dropped'] = stats.get('dropped', 0) + 1
                continue
            if x[0] in FIXED_PREFIX:      # 无法/无论/无数… 不是「否定+名词」
                if stats is not None:
                    stats['dropped'] = stats.get('dropped', 0) + 1
                continue
            xs.append(x)
    return xs


def check_file(path):
    lines = io.open(path, encoding='utf-8').read().split('\n')
    candidates = 0
    stats = {'dropped': 0}
    hits = []
    for i, line in enumerate(lines, 1):
        if not line.strip():
            continue
        for x in extract(line, stats):
            candidates += 1
            # 回同一份文件找实例，排除本行
            inst = []
            for j, other in enumerate(lines, 1):
                if j == i or not other.strip():
                    continue
                if x in other:
                    inst.append(j)
            if inst:
                hits.append((i, x, inst[:3], line.strip()[:80]))
    return candidates, hits, stats.get('dropped', 0)


def selftest():
    """自判式自检：正例必须 PASS，负例必须 FAIL。"""
    import tempfile
    import os
    cases = []

    # 负例：同一文件里「无校勘记」与「2,465 条校记」并存 → 必须报
    neg = "# 稿\n本批无校记。\n另：焦氏易林注有 2,465 条校记。\n"
    # 正例：说没有，文件里也没有 → 不该报
    pos = "# 稿\n本批无影印页。\n其余内容无关。\n"
    # 假阳性控制：『无法核实』里的「无」不是否定名词（法核实），必须不响
    fp = "# 稿\n这 9 行只能写「无法核实」。\n下一段又写：还是「无法核实」。\n"
    # 每条期望旁必须挂一句「它凭什么等于这个数」，而且这句要能被反驳。
    # 理由在，下一个人想改数就得先反驳理由；没有理由的数字，他只能改数。
    # （2026-11-30 人格助手提：写死的期望真正的失效方式不是算错，是有人把红灯改成实际值。）
    EXPECT = (
        ('neg', neg, True,
         '这份夹具有且仅有 1 处故意违规：「无校记」与「2,465 条校记」同文件并存'),
        ('pos', pos, False,
         '「无影印页」在本文件只出现 1 次，别处没有「影印页」实例'),
        ('fp', fp, False,
         '「无法核实」出现 2 次；停止表若失效必命中，故期望 0 才能测出过滤器真的在跑'),
    )
    for name, content, expect_hit, reason in EXPECT:
        fd, p = tempfile.mkstemp(suffix='.md')
        os.close(fd)
        io.open(p, 'w', encoding='utf-8').write(content)
        c, h, d = check_file(p)
        os.unlink(p)
        cases.append((name, expect_hit, bool(h), c, reason))

    ok = 0
    for name, expect, got, cand, reason in cases:
        good = (expect == got)
        ok += 1 if good else 0
        print('  [%s] %-3s 期望命中=%s 实际命中=%s 候选=%d'
              % ('PASS' if good else 'FAIL', name, expect, got, cand))
        print('        凭什么期望=%s：%s' % (expect, reason))
        if not good:
            print('        → 先反驳上面这条理由；不许直接把 %s 改成 %s' % (expect, got))
    print('selftest: %d/%d 通过' % (ok, len(cases)))
    return 0 if ok == len(cases) else 1


def main(argv):
    if '--selftest' in argv:
        return selftest()
    quiet = '--quiet' in argv
    files = [a for a in argv[1:] if not a.startswith('--')]
    if not files:
        print(__doc__)
        return 2
    total_c = 0
    total_h = 0
    for p in files:
        try:
            c, h, d = check_file(p)
        except Exception as e:
            print('ERR %s: %s' % (p, e))
            return 2
        total_c += c
        total_h += len(h)
        print('%s  候选 %d 处 / 同文件内找到实例 %d 处 / 被过滤器丢弃 %d 处' % (p, c, len(h), d))
        if not quiet:
            for ln, x, inst, sent in h:
                print('   L%-5d X=「%s」 实例行 %s' % (ln, x, inst))
                print('          %s' % sent)
    print('合计：候选 %d 处 / 有实例 %d 处' % (total_c, total_h))
    print('[DONE] fullclaim-check 正常结束（这一行不在，就是没跑完，别读上面的数）')
    return 1 if total_h else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
