"""梅花两数起卦。仅复用八卦、卦名和五行常量，不引入六爻判法。"""
import argparse
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'liuyao/engine/scripts'))
from liuyao_core import TRIGRAMS, HEXAGRAM_NAMES, GENERATES, CONTROLS

ORDER = '乾兑离震巽坎艮坤'
BITS = {name: bits for bits, (name, _) in TRIGRAMS.items()}


def parse_numbers(raw):
    pair = re.fullmatch(r'\s*([0-9]{1,18})(?:\s*[/／,，、]\s*|\s+)([0-9]{1,18})\s*', raw)
    if not pair:
        raise ValueError('需要两组明确分开的数字，请确认分组后再起卦')
    return tuple(map(int, pair.groups()))


def relation(a, b):
    if a == b:
        return '体用比和'
    if GENERATES[a] == b:
        return '体生用'
    if GENERATES[b] == a:
        return '用生体'
    if CONTROLS[a] == b:
        return '体克用'
    if CONTROLS[b] == a:
        return '用克体'
    raise ValueError('未知五行')


def cast(raw):
    a, b = parse_numbers(raw)
    upper, lower = BITS[ORDER[(a-1)%8]], BITS[ORDER[(b-1)%8]]
    bits = lower + upper
    moving = (a+b-1)%6
    changed = tuple(1-x if i == moving else x for i, x in enumerate(bits))
    body = TRIGRAMS[upper if moving < 3 else lower]
    use = TRIGRAMS[lower if moving < 3 else upper]
    later = TRIGRAMS[changed[:3] if moving < 3 else changed[3:]]
    def name(s):
        return HEXAGRAM_NAMES[TRIGRAMS[s[3:]][0]][TRIGRAMS[s[:3]][0]]
    return {'本卦':name(bits), '动爻': moving+1, '互卦':name(bits[1:4]+bits[2:5]),
            '变卦':name(changed), '体':''.join(body), '用':''.join(use),
            '生克':relation(body[1],use[1]), '变后生克':relation(body[1],later[1])}


def verify_reading(record, body, raw, event):
    """Compare the draft with the separately supplied input, not its own labels."""
    facts = cast(raw)
    fields = {}
    for line in record.splitlines():
        key, sep, value = line.partition('：')
        if not sep:
            continue
        key = key.strip()
        if key in fields:
            raise ValueError('重复字段：' + key)
        fields[key] = value.strip()
    for key in ('规则版本', '发布时刻', '主断门', '起卦法', '原问事件', '判断事件',
                '用所指', '取象', '依据', '反证'):
        if not fields.get(key):
            raise ValueError('缺少' + key)
    if fields['主断门'] != '梅花易数' or fields['规则版本'] != 'v4':
        raise ValueError('主断门或规则版本不符')
    method = re.fullmatch(r'数字\s+(.+)', fields['起卦法'])
    if not method or parse_numbers(method[1]) != parse_numbers(raw):
        raise ValueError('原数不一致')
    if not event.strip() or fields['原问事件'] != event.strip() or fields['判断事件'] != event.strip():
        raise ValueError('原问与判断事件不一致')
    for key, value in facts.items():
        if fields.get(key) != str(value):
            raise ValueError(key + '与原数复算不符')
    if fields['依据'] == fields['反证']:
        raise ValueError('依据和反证重复')
    # Reject only explicit cross-topic openings. Silence and mixed statements
    # need a human reading, not a guess from matching a single generic word.
    first = re.split(r'[。！？!?\n]', body.strip(), maxsplit=1)[0]
    topic_patterns = {
        '关系走近': r'走近|亲近|拉近|更近|关系.{0,6}(?:进展|升温|发展|深入|改善)|靠近彼此',
        '收到回复': r'回复|回信|回消息|回了消息|收到回应|回你消息|回你一句',
    }
    topics = {topic for topic, pattern in topic_patterns.items() if re.search(pattern, first)}
    if event.strip() in topic_patterns and topics and event.strip() not in topics:
        raise ValueError('正文首句与原问不符，请复核是否换题')
    # Only explicit equivalence is machine-checkable. Other prose needs review.
    if re.search(r'(?:^|[。！？\n，])\s*只要(?:她|他|对方)?(?:回信|回复|回了消息)(?:了)?[，,]?就(?:说明|代表|意味着|算)(?:双方|你们)?(?:关系)?(?:已经|在)?走近', body):
        raise ValueError('不能只凭回复推断走近')
    if re.search(r'(?m)^\s*(?:起卦法|规则版本|主断门|生克|动爻|体|用|互卦|变卦|本卦|反证|用所指|判断事件|原问事件|发布时刻)[：:]',body):
        raise ValueError('内部记录混入正文')
    if any(t in body for t in ('【文体】塔罗', '【文体】纯塔罗', '【文体】六爻')):
        raise ValueError('文体与梅花复算冲突')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('numbers', nargs='+')
    args = ap.parse_args()
    try:
        print(json.dumps(cast(' '.join(args.numbers)),ensure_ascii=False))
    except ValueError as exc:
        ap.error(str(exc))
