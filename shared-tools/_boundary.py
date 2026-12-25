#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""正文边界：一处定义，四个工具共用（2026-11-29 建）

为什么单独成一个模块：
  这个常量原来在 `meta-leak-check.py`、`independence-check.py`、`leak-check.py`、
  `quote-boundary-check.py` 里各定义一份，而且**「找不到边界行」的处理还不一致**——
  一个直接 FAIL，一个退回整份文件搜索。后者会把记录段里的材料当成正文里的材料，
  正是当天刚修掉的那个假命中。

**统一口径（同事指出后定死）**：

- 边界只有一处定义，就是这个文件。
- **无边界一律 FAIL**：无边界时「正文」这个词没有定义，**任何结果都不可信，包括 HIT。**
- 不许退回整份文件搜索。

用法：
    from _boundary import split_body, BOUNDARY_TEXT
    body, ok = split_body(text)
    if not ok: ... # 打 RESULT=NO-BOUNDARY 并 return 2，不许继续判
"""

import re

BOUNDARY_TEXT = '以上是解读正文'

# 牌种分段标记须在行首或分隔符之后。括号内的位名说明不切断牌单。
_DECK_HEADER = re.compile(
    r'(?m)(?:^|(?<=[；;。｜|]))[ \t　]*(?:【|\[)?(?:雷诺曼|神谕卡?)(?:牌)?(?=[】\]：:（( \t　\r\n]|$)')


def tarot_panel_part(panel):
    marker = _DECK_HEADER.search(panel)
    return panel[:marker.start()] if marker else panel


def card_payload(line, roles):
    """只去掉与本位完全相符的登记标题，保留位号及所有实际牌名。"""
    m = re.match(r'^[ \t　]*(\d{1,2})[ \t　]+', line)
    if not m or not roles:
        return line
    i = int(m[1]) - 1
    if not 0 <= i < len(roles) or not isinstance(roles[i], str):
        return line
    role = roles[i].strip()
    rest = line[m.end():]
    if role and rest.startswith(role) and (len(rest) == len(role) or rest[len(role)].isspace()):
        # 标题存在但无牌也必须作为序号行留给缺牌检查。
        return line[:m.end()] + '◇ ' + rest[len(role):].lstrip()
    return line


def split_body(text):
    """返回 (正文, 是否找到边界行)。正文不含边界行本身。

    找不到边界时返回 (None, False)——调用方必须 FAIL，不许退回全文。
    """
    idx = text.find(BOUNDARY_TEXT)
    if idx < 0:
        return None, False
    return text[:idx], True


def no_boundary_message():
    # RESULT 行必须顶格：聚合器按 startswith('RESULT=') 判，缩进会被读成「没打 RESULT」=CRASH
    return ('FAIL｜找不到正文边界行（需含「%s」）\n'
            '  边界缺失时「正文」没有定义，任何结果都不可信，包括 HIT。\n'
            'RESULT=NO-BOUNDARY' % BOUNDARY_TEXT)
