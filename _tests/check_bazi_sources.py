"""核八字两张规则表的列、原书、行号和短引。--stdin 可喂改坏的副本，不写文件。"""
import argparse
from collections import Counter
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
DOCS = {'S': ('断法-十神组合-20261226.md', 18), 'Y': ('大运流年作用-20261226.md', 12)}
BOOKS = {'渊': '渊海子平.txt', '通': '三命通会-殆知阁过录-20261201.txt', '滴': '滴天髓阐微.txt'}
REF = re.compile(r'(渊|通|滴[诀原任])L([1-9][0-9]*)「([^「」\n]+)」')


def check(key, text):
    books = {k: (ROOT / 'corpus' / v).read_text(encoding='utf-8').split('\n')
             for k, v in BOOKS.items()}
    counts, ids, errors = Counter(), [], []
    for n, line in enumerate(text.splitlines(), 1):
        refs = REF.findall(line)
        if len(refs) != line.count('「') or len(refs) != line.count('」'):
            errors.append(f'L{n} 引文缺定位或引号不配对')
        for tag, num, quote in refs:
            book, i = books[tag[0]], int(num) - 1
            if i >= len(book) or quote not in book[i]:
                errors.append(f'L{n} {tag}L{num} 无原句：{quote}')
                continue
            if tag.startswith('滴'):
                s = book[i].lstrip()
                if (s.startswith('原注') and tag != '滴原' or s.startswith('任氏曰') and tag != '滴任'
                        or tag == '滴原' and not s.startswith('原注') or tag == '滴任' and not s.startswith('任氏曰')):
                    errors.append(f'L{n} {tag}L{num} 注者标记不符')
            counts[tag[0]] += 1
        if not re.match(r'^\s*\|\s*[SY]\d', line):
            continue
        row = [cell.strip() for cell in line.strip().strip('|').split('|')]
        ids.append(row[0])
        if len(row) != 6 or not all(row):
            errors.append(f'L{n} 应有六个非空栏')
            continue
        parts = [part.strip() for part in row[1].split('＋')]
        if len(set(parts)) < 2 or not all(parts):
            errors.append(f'L{n} {row[0]} 组合至少列两项不同条件')
        if not REF.search(row[-1]):
            errors.append(f'L{n} {row[0]} 缺原文')
    if ids != [f'{key}{n:02d}' for n in range(1, DOCS[key][1] + 1)]:
        errors.append(f'{key} 表行缺失、重复或乱序：{ids}')
    if counts.keys() != BOOKS.keys():
        errors.append('未覆盖三书')
    for error in errors:
        print('FAIL', error)
    print('FAIL' if errors else 'PASS', key, f'{len(ids)} 行，{sum(counts.values())} 处引文', dict(counts))
    return int(bool(errors))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('key', choices=DOCS)
    parser.add_argument('--stdin', action='store_true')
    args = parser.parse_args()
    path = ROOT / 'cells' / '八字' / DOCS[args.key][0]
    sys.exit(check(args.key, sys.stdin.read() if args.stdin else path.read_text(encoding='utf-8')))
