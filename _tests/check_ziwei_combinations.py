"""紫微组合断法表的结构与短引回归。根目录运行：py -3 -B -X utf8 _tests/check_ziwei_combinations.py ok"""
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / 'cells' / '紫微' / '断法层-组合表.md'


def main(mode):
    text = DOC.read_text(encoding='utf8')
    if mode == 'bad-line':
        text = text.replace('卷二 L1456「天机劳心费力生财，巨门同闹中求取」',
                            '卷二 L1455「天机劳心费力生财，巨门同闹中求取」', 1)
    elif mode != 'ok':
        raise SystemExit('用法：ok 或 bad-line')
    body = text.split('## 复算与负例', 1)[0]
    entries = re.findall(r'^\| Z(\d{2}) \|(.+?)\|(.+?)\|\s*卷二 L(\d+)「([^」]+)」', body, re.M)
    assert len(entries) == 12, f'组合条数={len(entries)}'
    assert [int(e[0]) for e in entries] == list(range(1, 13)), '编号不连续'
    books = (ROOT / 'corpus' / '紫微斗数全书-卷2.txt').read_text(encoding='utf8').splitlines()
    for no, combo, event, line, quote in entries:
        assert ('＋' in combo or '同时' in combo or '另有' in combo), f'Z{no} 组合少于两项事实'
        assert event.strip(), f'Z{no} 缺事象'
        assert quote in books[int(line) - 1], (no, line, quote)
    assert body.count('适用条件') == 1 and body.count('反例与降级') == 1
    print(f'PASS {len(entries)} 条组合；短引逐行存在；每条含组合和事象')


if __name__ == '__main__':
    try:
        main(sys.argv[1] if len(sys.argv) == 2 else '')
    except (AssertionError, IndexError) as exc:
        print('FAIL', exc)
        raise SystemExit(1)
