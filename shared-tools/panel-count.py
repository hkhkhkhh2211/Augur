#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Q9 盘面守恒 —— 查「盘面段真列出来的牌」与「整盘段报的张数」是否对得上，
再把盘面张数跟**牌阵登记册里的位数**对一次（Q9d）。

起因（2026-11-27，五篇真实稿各命中一次）：整盘段的「三张权杖／四张宝剑／
三张正位四张逆位」都是手数的，从没跟盘面核对过。五处错法完全相同：
**合计对得上、分项对不上**，所以看起来像对的（详见共享目录 07-盘面守恒-提升包）。

Q9d 起因（2026-12-14）：上面那套只比**稿内**两个段。「七位阵诚实少列一张、
整盘声称同步改成六张」两个段自己是一致的 → 一道闸都不响，实测 exit 0 可以发。
**缺牌只有在你「声称」了才抓得到，诚实少列就永远安全** —— 这是 fail-open。
补法不是加提示词，是补上取数：读 `牌阵登记.json` 该阵的位数，与盘面张数对账。
认不出「阵：」行时 Q9d 记 not-compared（info 里写明），不假装比过。

口径（诚实边界）：
  只查张数这一层，花色多寡意味着什么不在这里管。
  塔罗只取「盘面」段在「雷诺曼」之前的部分，免得把雷诺曼的星星／太阳／塔算成大牌。
  盘面有牌没标正逆时，正逆那一项整项跳过（前提不成立就不报数）。
  整盘用「全是／只有」这类不报具体张数的写法时，不比对也不报错（宁漏不误杀）。
  Q9d 只读登记册的位数，不改登记册；阵名认不出时不报命中（交给 ownership-gate 判未核）。

用法：
  python panel-count.py <解读稿.md> [--json]
退出码：0 = 判据没响（含不可核），1 = 判据响了，2 = 脚本自己崩了（不是命中）。

JSON 三个字段分工不同，统计的人只认后两个，**不许拿文字标签去匹**：
  contract    契约版本（当前 q9/v2）。字段都在、语义变了，字段检查抓不到，只有版本号抓得到。
              **判定语义或任一字段含义一变，就升到 q9/v2**；只追加字段、不改含义时不升。
              q9/v1 → q9/v2（2026-12-14）：新增 Q9d 缺牌对账；`applicable` 的含义从
              「稿内两段比过没」扩到「稿内两段或登记位数任一比过没」。**语义变了，所以升版。**
  ok          闸门放行：没命中就是 true。不可核的稿也放行，否则旧格式全被拦。
  applicable  这一次真的比过账没有（no-panel／整盘没报张数／阵名认不出且整盘没数字 = false）
  verdict     pass / hit / not-applicable
  → 「查过并通过」只有一种写法：applicable 为 true 且 verdict 为 pass。
  只认 ok 会把「没得比」记成「查过且通过」，那正是「绿的时候最危险」。
  三者还要互相自洽：hit ⇒ ok 为 false；pass／not-applicable ⇒ ok 为 true。
"""
import sys
import re
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REGISTRY = os.path.join(HERE, os.pardir, 'cells', '塔罗', '牌阵登记.json')

SUIT = ['权杖', '圣杯', '宝剑', '星币']
RANK = ['首牌', '二', '三', '四', '五', '六', '七', '八', '九', '十',
        '侍从', '骑士', '王后', '国王']
MAJOR = ["愚人", "愚者", "魔术师", "女祭司", "皇后", "皇帝", "教皇", "恋人", "战车",
         "力量", "隐士", "隐者", "命运之轮", "正义", "倒吊人", "死神", "节制",
         "恶魔", "塔", "星星", "月亮", "太阳", "审判", "世界"]
CN = {'一': 1, '二': 2, '三': 3, '四': 4, '五': 5, '六': 6, '七': 7,
      '八': 8, '九': 9, '十': 10, '两': 2, '零': 0}
NUM = r'[一二三四五六七八九十两零]|\d+'
CONTRACT = 'q9/v2'
KIND = '权杖|圣杯|宝剑|星币|大牌|小牌'
SUIT_CARD = '(?:%s)(?:%s)' % ('|'.join(SUIT), '|'.join(RANK))
TOKEN = re.compile('(%s)|(%s)' % (SUIT_CARD, '|'.join(re.escape(m) for m in MAJOR)))


def paras(text):
    return [p.strip() for p in re.split(r'\n\s*\n', text) if p.strip()]


def load_registry():
    """读 塔罗/牌阵登记.json。读不到返回 {}，不抛——读不到不等于通过，见 Q9d。"""
    if not os.path.exists(REGISTRY):
        return {}
    try:
        with open(REGISTRY, encoding='utf-8') as fh:
            data = json.load(fh)
        return {k: v for k, v in (data or {}).items()
                if not k.startswith('_') and isinstance(v, dict)}
    except (OSError, ValueError):
        return {}


def spread_size(ent):
    """登记册里该阵的塔罗位数。positions 可能是 dict（按牌种分键）也可能是 list。"""
    pos = ent.get('positions') or {}
    if isinstance(pos, dict):
        pos = pos.get('tarot') or []
    return len(pos)


def declared_spread(text, reg):
    """从「阵：」行认出登记册里的阵，返回 (key, ent, 登记位数) 或 (None, None, None)。

    认法照 ownership-gate.py：先取「阵：」那一行，label／短写／key 三种名都能匹，
    **最长匹配优先**——`纯塔罗关系七张` 与 `关系七张（含对方位）` 互相包含，
    按 dict 顺序取第一个会认错阵。与 ownership-gate 保持一致，免得两道闸认成两个阵。
    """
    m = re.search(r'阵[：:]\s*(.+)', text)
    line = m.group(1).strip() if m else ''
    if not line:
        return None, None, None
    cands = []
    for key, ent in reg.items():
        label = (ent.get('label') or '').strip()
        short = label.split('（')[0].split('(')[0].strip()
        for name in {key, label, short}:
            if name and name in line:
                cands.append((len(name), key, ent))
                break
    if not cands:
        return None, None, None
    cands.sort(key=lambda x: -x[0])
    _n, key, ent = cands[0]
    return key, ent, spread_size(ent)


def find_para(text, head):
    marks = (head, '【' + head + '】', head + '：', head + ':')
    for p in paras(text):
        if p.startswith(marks):
            return p
    return None


from _boundary import tarot_panel_part as tarot_part


def parse_cards(part):
    """按出现顺序把牌抓出来，并读紧跟其后的正／逆。读不到就记 '?'，不猜。"""
    cards = []
    for m in TOKEN.finditer(part):
        name, major = m.group(1), m.group(2)
        if major == '塔' and part[m.end():m.end() + 1] == '罗':
            continue
        tail = part[m.end():m.end() + 4]
        orient = '逆' if '逆' in tail else ('正' if '正' in tail else '?')
        cards.append((major or name, '大牌' if major else name[:2], orient))
    return cards


def normalize(sent):
    """两种真实出现过的写法先摊平，否则会误报：
    「没有一张大牌」（否定被读成正数）、「大牌只有一张」（数量在名词后面）。"""
    s = re.sub(r'没有\s*一?\s*张\s*(大牌|小牌)', r'零张\1', sent)
    s = re.sub(r'没有\s*(大牌|小牌)', r'零张\1', s)
    s = re.sub(r'(' + NUM + r')\s*张\s*是\s*', r'\1张', s)
    s = re.sub(r'(大牌|小牌)[^，。；、]{0,8}?(' + NUM + r')\s*张',
               lambda m: '%s张%s' % (m.group(2), m.group(1)), s)
    return s


def claim_groups(whole):
    """按句切，句内把「N 张 X」成对收起来。

    一句两对以上 = 分布句，要连同合计一起对账；只有一对 = 单花色断言，只对那一项。
    不把整段各句的数字相加 —— 那样会把分布句和后面的复述合起来，凭空多出张数。
    """
    groups = []
    for sent in re.split(r'[。！？]', whole):
        sent = normalize(sent)
        pairs = []
        for m in re.finditer(r'(' + NUM + r')\s*张\s*(' + KIND + ')', sent):
            raw, kind = m.group(1), m.group(2)
            n = int(raw) if raw.isdigit() else CN.get(raw, 0)
            if n:  # 「没有一张大牌」这类零声称不对账：它常带位置限定（落在走向位），宁漏不误杀
                pairs.append((n, kind))
        if pairs:
            groups.append((sent.strip(), pairs))
    return groups


def orient_claims(whole):
    """正逆分布也是数出来的。两种写法都收：「三张正位」与「正位三张」。

    还要分清全局与某一类之内：「四张圣杯里三张逆位」说的是圣杯那四张里几张逆，
    不能拿去跟全盘逆位总数对账 —— 那会把「数错一张」报成「数错两张」。
    """
    out = []
    for sent in re.split(r'[。！？]', whole):
        m = re.search(r'(' + NUM + r')?\s*张?\s*(权杖|圣杯|宝剑|星币)\s*里', sent)
        subject = m.group(2) if m else None
        got = []
        for mm in re.finditer(r'(' + NUM + r')\s*张\s*(正位|逆位)', sent):
            got.append((mm.start(), mm.end(), mm.group(2), mm.group(1)))
        for mm in re.finditer(r'(正位|逆位)\s*(' + NUM + r')\s*张', sent):
            got.append((mm.start(), mm.end(), mm.group(1), mm.group(2)))
        got.sort(key=lambda x: (x[0], -(x[1] - x[0])))
        last = -1
        for start, end, kind, raw in got:
            if start < last:
                continue
            last = end
            n = int(raw) if raw.isdigit() else CN.get(raw, 0)
            if n is not None:
                out.append((subject, kind, n))
    return out


def cards_in_row(body):
    """取一行里所有牌名（按出现顺序），并返回每个命中的边界，供判「同行多牌」。

    2026-12-15 加：上一版只 `TOKEN.search()` 取第一个，于是
      · `星币二十` 里的 `星币二` 被当成合法牌 —— 二十读成二，**假牌名通过**；
      · `世界 正位、愚者 正位` 塞一行里，第二张被丢掉 —— **多牌不算违规**。
    修法两条：
      ① 牌名后面紧跟「十」且在 RANK 里的（二十→二），或紧跟数字，判为非法牌名；
      ② 收集整行全部命中，多于一张即「同行多牌」。
    """
    names = []
    spans = []
    for t in TOKEN.finditer(body):
        major = t.group(2)
        if major == '塔' and body[t.end():t.end() + 1] == '罗':
            continue          # 「塔罗」不是塔牌
        name = major or t.group(1)
        tail = body[t.end():t.end() + 2]
        # 「星币二十」：命中「星币二」，后面紧跟「十」→ 这是编的牌名，不裁成合法牌
        illegal = False
        if not major and tail.startswith('十'):
            illegal = True
        if not major and re.match(r'\d', tail):
            illegal = True
        names.append((name, illegal))
        spans.append((t.start(), t.end()))
    return names, spans


def panel_rows(panel, cards=None):
    """盘面段里「带序号的行」，并把该行的**牌名一起核出来**。

    2026-12-15 修：上一版只数序号行（`^\\s*(\\d{1,2})\\s+\\S`），于是
    `1 占位 未给牌` × 7 这种行也叫「7 位齐」，`[(1),(1),(3)...]` 重复位号也叫齐。
    **只数行不等核过牌**——这是「没比过被写成比过通过」的同一病换了个位置。

    每行返回 (序号, 行原文, 牌名信息 dict)：
      {'names': [合法牌名...], 'illegal': [编的牌名...], 'multi': 是否同行多牌}
    牌名只在本行内取，不把正文别处的重复提及算成新牌。
    """
    rows = []
    for line in panel.splitlines():
        m = re.match(r'^\s*(\d{1,2})\s+\S', line)
        if not m:
            continue
        body = line[m.start():]
        names, _spans = cards_in_row(body)
        info = {
            'names': [n for n, bad in names if not bad],
            'illegal': [n for n, bad in names if bad],
            'multi': len(names) > 1,
        }
        rows.append((int(m.group(1)), line.strip(), info))
    return rows


def check_q9d(text, info, total, rows):
    """Q9d 盘面结构对账：位号集合 vs 牌阵登记册，且每位必须恰有一张登记牌。

    2026-12-14 加：只比稿内两段时，「七位阵诚实少列一张、整盘声称同步改成六张」
    两段自己一致 → 缺一张这件事全链路没有一道闸知道，实测 exit 0 可以发。

    2026-12-15 修（只数序号行不算核过）：
      · 位号集合必须**恰好**是 1..N —— 缺位、重复位、越界位都阻断；
      · 每个序号行必须**各自带一个合法牌名** —— 空牌、乱写牌名都阻断；
      · 序号与牌名一起核，不拿正文重复提及当新牌（同行内只取第一个 TOKEN）；
      · 无序号行时退回 token 数，但那只标 `token-estimate`，**不算完整位号验过**。

    返回 (issues, 对账过没)。
    """
    issues = []
    reg = load_registry()
    if not reg:
        info['Q9d'] = 'not-compared：读不到牌阵登记.json，缺牌未对账'
        return issues, False
    key, ent, want = declared_spread(text, reg)
    if not key:
        info['Q9d'] = 'not-compared：认不出「阵：」是哪个登记阵，缺牌未对账'
        return issues, False
    if not want:
        info['Q9d'] = 'not-compared：%s 在登记册里没有塔罗位数' % key
        return issues, False

    info['Q9d_阵'] = key
    info['Q9d_登记位数'] = want

    if not rows:
        # 兼容旧稿：没有序号行时只做 token 估数。
        # **兼容 = 仍然放行**（否则历史稿全被新判据拦死，那是拿检查器口径改内容）；
        # **但不许冒充验过**：另立一个字段明写「完整位号未核」，让人一眼看见口径。
        info['Q9d_取数口径'] = 'token-estimate（无序号行）'
        info['Q9d_完整位号'] = False
        info['Q9d_盘面张数'] = total
        if total != want:
            issues.append('Q9d 阵「%s」登记 %d 位，盘面段牌名 token 数 %d（缺牌或重复提及，需人看一眼）'
                          % (key, want, total))
        return issues, True

    info['Q9d_取数口径'] = 'position-set（序号行 + 每行牌名）'
    info['Q9d_完整位号'] = True
    idx = [n for n, _l, _c in rows]
    info['Q9d_盘面行数'] = len(idx)
    info['Q9d_盘面序号'] = idx

    # ① 位号必须恰好覆盖 1..want，不许缺、不许重、不许越界
    seen = set()
    dup = []
    for n in idx:
        if n in seen:
            dup.append(n)
        seen.add(n)
    if dup:
        issues.append('Q9d 重复位号 %s（每个位号只能出现一次）'
                      % '、'.join(str(i) for i in sorted(set(dup))))
    missing = [i for i in range(1, want + 1) if i not in seen]
    extra = [i for i in seen if not (1 <= i <= want)]
    if missing:
        issues.append('Q9d 阵「%s」登记 %d 位，缺位：%s（盘面共 %d 行）'
                      % (key, want, '、'.join(str(i) for i in missing), len(idx)))
    if extra:
        issues.append('Q9d 盘面出现登记范围外的位号 %s（该阵只有 1..%d）'
                      % ('、'.join(str(i) for i in sorted(extra)), want))

    # ② 每行必须自带恰一个合法牌名：空牌、编的牌名、同行多牌 都阻断
    nameless = [n for n, _l, c in rows if not c['names'] and not c['illegal']]
    illegal = [(n, c['illegal']) for n, _l, c in rows if c['illegal']]
    multi = [n for n, _l, c in rows if c['multi']]
    if nameless:
        issues.append('Q9d 位号 %s 的行里没有可识别的牌名（空牌／占位／乱写都算缺牌）'
                      % '、'.join(str(i) for i in nameless))
    if illegal:
        issues.append('Q9d 位号 %s 用了不存在的牌名（%s）——牌库只有 1..10 与四张宫廷牌，'
                      '「二十」这类是编的'
                      % ('、'.join(str(n) for n, _ in illegal),
                         '、'.join(b for _n, bs in illegal for b in bs)))
    if multi:
        issues.append('Q9d 位号 %s 一行里写了多张牌（每位恰一张）'
                      % '、'.join(str(i) for i in multi))

    # ③ 位号数与登记位数不符（即便集合恰好、行数也不同，这是计数口径的兜底）
    if len(idx) != want and not (missing or extra or dup or nameless or illegal or multi):
        issues.append('Q9d 阵「%s」登记 %d 位，盘面列了 %d 行（数量不符）'
                      % (key, want, len(idx)))

    return issues, True


def check(text):
    issues = []
    info = {}
    panel = find_para(text, '盘面')
    whole = find_para(text, '整盘')
    if not panel:
        info['Q9'] = 'no-panel'
        info['Q9d'] = 'not-compared：没有盘面段，缺牌未对账'
        return issues, info, False

    from _boundary import card_payload
    _, entry, _ = declared_spread(text, load_registry())
    positions = (entry or {}).get('positions') or {}
    roles = positions.get('tarot') if isinstance(positions, dict) else positions
    part = '\n'.join(card_payload(line, roles) for line in tarot_part(panel).splitlines())
    cards = parse_cards(part)
    total = len(cards)
    counts = {s: 0 for s in SUIT}
    names = {s: [] for s in SUIT}
    majors = []
    for name, kind, _o in cards:
        if kind == '大牌':
            majors.append(name)
        else:
            counts[kind] += 1
            names[kind].append(name)
    info['盘面_塔罗总张数'] = total
    info['盘面_分花色'] = {k: v for k, v in counts.items() if v}
    info['盘面_大牌'] = majors

    # Q9d 必须在「整盘段缺失就早退」之前跑：缺牌对账不依赖整盘段。
    q9d_issues, q9d_compared = check_q9d(text, info, total, panel_rows(part, cards))
    issues.extend(q9d_issues)

    if not whole:
        info['Q9'] = '整盘段缺失，跳过'
        return issues, info, bool(q9d_compared)

    compared = False
    unknown = sum(1 for _n, _k, o in cards if o == '?')
    if unknown:
        info['Q9_正逆'] = '盘面有 %d 张没标正逆，正逆项跳过' % unknown
    else:
        pos_n = sum(1 for _n, _k, o in cards if o == '正')
        neg_n = sum(1 for _n, _k, o in cards if o == '逆')
        info['盘面_正逆'] = {'正位': pos_n, '逆位': neg_n}
        oc = orient_claims(whole)
        info['整盘_正逆声称'] = oc
        compared = bool(oc)
        for subject, kind, want in oc:
            ch = kind[0]
            if subject:
                have = sum(1 for _n, k, o in cards if k == subject and o == ch)
                scope = '%s那组里' % subject
            else:
                have = pos_n if kind == '正位' else neg_n
                scope = '全盘'
            if want != have:
                issues.append('Q9c 整盘报「%d 张%s」，%s实际 %d 张' % (want, kind, scope, have))

    cl = claim_groups(whole)
    info['整盘_声称'] = [g[1] for g in cl]
    if not cl:
        if compared:
            # 花色没报、但正逆真的对过账且对上了 —— 这是「比对了没响」，不是「跳过」
            info['Q9_花色'] = '整盘没报花色张数（正逆已对账）'
        else:
            info['Q9'] = '整盘没报具体张数，跳过'
        return issues, info, bool(issues) or compared

    seen = {}
    for sent, pairs in cl:
        for want, kind in pairs:
            if kind == '大牌':
                have = len(majors)
            elif kind == '小牌':
                have = total - len(majors)
            else:
                have = counts.get(kind, 0)
            seen.setdefault(kind, []).append(want)
            if want != have:
                who = '、'.join(names.get(kind, [])) or '、'.join(majors) or '无'
                issues.append('Q9a 整盘报「%d 张%s」，盘面实际 %d 张（%s）｜原句：%s'
                              % (want, kind, have, who, sent[:40]))
        if len(pairs) >= 2:
            s = sum(n for n, _ in pairs)
            if s != total:
                issues.append('Q9b 这一句各花色合计 %d 张，盘面一共 %d 张｜原句：%s'
                              % (s, total, sent[:40]))

    for kind, wants in seen.items():
        if len(set(wants)) > 1:
            info.setdefault('整盘_自相矛盾', []).append(
                '%s 在同一段里报过 %s 张' % (kind, '／'.join(str(w) for w in wants)))

    for suit in SUIT:
        if counts.get(suit, 0) and suit not in seen:
            info.setdefault('整盘_未提及花色', []).append(
                '%s %d 张（%s）' % (suit, counts[suit], '、'.join(names[suit])))
    return issues, info, bool(issues) or compared or bool(cl)


def main():
    if len(sys.argv) < 2:
        print('用法: python panel-count.py <解读稿.md> [--json]')
        return 2
    path = sys.argv[1]
    if not os.path.exists(path):
        print('读不到文件: %s' % path)
        return 2
    text = open(path, encoding='utf-8').read()
    issues, info, applicable = check(text)
    verdict = 'hit' if issues else ('pass' if applicable else 'not-applicable')
    if '--json' in sys.argv:
        print(json.dumps({'file': path, 'contract': CONTRACT, 'ok': not issues,
                          'applicable': applicable, 'verdict': verdict,
                          'issues': issues, 'info': info},
                         ensure_ascii=False, indent=1))
        return 0 if not issues else 1
    print('文件: %s' % path)
    print('  适用: %s   判定: %s' % ('是' if applicable else '否', verdict))
    for k, v in info.items():
        print('  %s: %s' % (k, v))
    if issues:
        print('不合格，%d 项:' % len(issues))
        for i in issues:
            print('  -', i)
    elif applicable:
        print('Q9 一致')
    else:
        print('Q9 不适用：这份稿没有可比对的盘面／整盘数字（ok:true 只表示没拦，不代表查过）')
    return 0 if not issues else 1


if __name__ == '__main__':
    try:
        sys.exit(main())
    except SystemExit:
        raise
    except Exception as exc:
        # 崩溃不许装成命中：脚本自己死掉必须 exit 2，绝不与「判据响了」的 exit 1 混为一谈
        print('ERR 脚本崩了，这不是命中: %r' % (exc,))
        sys.exit(2)
