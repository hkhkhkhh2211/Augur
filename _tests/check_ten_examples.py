"""Check source locations and teaching extracts, without issuing a live reading."""
from pathlib import Path
import re
import runpy
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'shared-tools'))
from meihua_numbers import cast

def check(mode):
    text = (ROOT / 'templates/十门标杆稿.md').read_text('utf8')
    if mode == 'bad-line':
        text = text.replace('增删卜易.txt:1693', '增删卜易.txt:1692', 1)
    if mode == 'bad-body':
        text = text.replace('### 对外示范\n', '### 对外示范\n### 能核的事\n', 1)
    if mode == 'bad-cast':
        text = text.replace('火雷噬嗑', '水雷屯', 1)
    heading = runpy.run_path(str(ROOT / 'shared-tools/reading-ship.py'))['review_heading']
    dream = runpy.run_path(str(ROOT / 'cells/解梦/dream-gate.py'))['check']
    parts = re.split(r'(?m)^## ', text)[1:]
    assert [s.split('｜')[0] for s in parts] == '六爻 紫微 八字 奇门 六壬 星盘 塔罗 梅花 相法 解梦'.split()
    count = 0
    for part in parts:
        door = part.split('｜')[0]
        _, body_notes = part.split('### 对外示范\n')
        body, notes = body_notes.split('### 教学复核\n')
        assert body.strip() and not heading(body), (door, '复核栏目外露')
        assert '判准与改进' in notes and '出处' in notes, door
        if door == '解梦':
            assert not dream(body), dream(body)
        if door == '梅花':
            facts = cast('99/88')
            for key in ('本卦', '互卦', '变卦', '体', '用'):
                assert facts[key] in notes, (door, key, facts[key])
            assert facts['动爻'] == 1 and '初爻动' in notes
        refs = re.findall(r'`((?:corpus|cells)/[^`]+?):(\d+)`「([^」]+)」', notes)
        assert refs and len(refs) == notes.count('`「'), door
        for f, n, fragment in refs:
            assert '..' not in Path(f).parts and (ROOT / f).resolve().is_relative_to(ROOT)
            assert fragment in (ROOT / f).read_text('utf8').splitlines()[int(n)-1], (door, f, n, fragment)
        count += len(refs)
        sentences = [s.strip() for s in re.split('[。！？\n]', body) if s.strip()]
        longest = max(sentences, key=len)
        print(door, len(''.join(body.split())), len(body.strip().split('\n\n')), len(refs), len(longest), longest if len(longest)>45 else '')
    print('PASS: 10 examples,', count, 'located excerpts; meaning needs human review')

if __name__ == '__main__':
    if not __debug__ or sys.argv[1:] not in ([], ['bad-line'], ['bad-body'], ['bad-cast']):
        sys.exit(2)
    try:
        check(sys.argv[1] if len(sys.argv)>1 else 'ok')
    except (AssertionError, ValueError, IndexError) as exc:
        print('FAIL:', exc)
        sys.exit(1)
