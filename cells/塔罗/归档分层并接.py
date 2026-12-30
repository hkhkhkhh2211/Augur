# -*- coding: utf-8 -*-
"""把归档分散层并进一份可程序取用的结构（真正还差的那一条）。

输入（全部来自托布归档，不新写内容）：
- cards_with_waite.json：78 张在用牌义 + 韦特原文
- 大牌画面象征-22.md：22 张「画面→象征→口语」
- 小牌画面速查-56.md：56 张「画面」
- 牌间关系十二条.md：12 条规则
- 48 号：问法归类、逆位失衡元素、三不吸收项
- 72 号：底层四律

输出：tarot_unified.json —— 抽牌脚本能一次取全的结构。
"""
import sys
import re
import json
import pathlib

sys.stdout.reconfigure(encoding="utf-8")
HERE = pathlib.Path(r"D:\dsh\home\botharness\bots\bot-853304d5993c4fbabc9424a4790eef97\memory")
ARCH = pathlib.Path(r"D:\dsh\home\botharness\bots\bot-27f8ac2ca45f4f2abd8850ab8e744535\memory\divination-kit\archive-卜者-divination-kit")

cards = json.loads((HERE / ".botharness/tarot/cards_with_waite.json").read_text(encoding="utf-8"))

# ---- 1. 大牌画面象征 22 张 ----
big = (ARCH / "大牌画面象征-22.md").read_text(encoding="utf-8")
# 段落形如 "## 0 愚人——还没跳出去的那一步"
sections = re.split(r"(?=^## )", big, flags=re.M)
big_map = {}
for sec in sections:
    m = re.match(r"^## (.+?)——(.+?)\n", sec)
    if not m:
        continue
    title = m.group(1).strip()
    face = re.search(r"- \*\*画面\*\*（牌面真值）：(.+)", sec)
    sym = re.search(r"- \*\*象征\*\*：(.+)", sec)
    oral = re.search(r"- \*\*口语\*\*：(.+)", sec)
    if face:
        big_map[title] = {
            "画面": face.group(1).strip(),
            "象征": sym.group(1).strip() if sym else "",
            "口语": oral.group(1).strip() if oral else "",
        }
print("大牌画面象征抽出：", len(big_map), "张")

# ---- 2. 小牌画面速查 56 张 ----
small = (ARCH / "小牌画面速查-56.md").read_text(encoding="utf-8")
ss = re.split(r"(?=^### )", small, flags=re.M)
small_map = {}
for sec in ss:
    m = re.match(r"^### (.+?)\n", sec)
    if not m:
        continue
    face = re.search(r"^- (.+)", sec, flags=re.M)
    if face:
        small_map[m.group(1).strip()] = face.group(1).strip()
print("小牌画面抽出：", len(small_map), "张")

# 牌名映射：归档用中文，cards.json 用英文
NAME_MAP = {
    # 22 大牌
    "0 愚人": "The Fool", "I 魔术师": "The Magician", "II 女祭司": "The High Priestess",
    "III 皇后": "The Empress", "IV 皇帝": "The Emperor", "V 教皇": "The Hierophant",
    "VI 恋人": "The Lovers", "VII 战车": "The Chariot", "VIII 力量": "Strength",
    "IX 隐士": "The Hermit", "X 命运之轮": "Wheel of Fortune", "XI 正义": "Justice",
    "XII 倒吊人": "The Hanged Man", "XIII 死神": "Death", "XIV 节制": "Temperance",
    "XV 恶魔": "The Devil", "XVI 高塔": "The Tower", "XVII 星星": "The Star",
    "XVIII 月亮": "The Moon", "XIX 太阳": "The Sun", "XX 审判": "Judgement",
    "XXI 世界": "The World",
}

# 小牌中文→英文（按 cards.json 实际牌名匹配）
SUIT = {"圣杯": "Cups", "权杖": "Wands", "宝剑": "Swords", "星币": "Pentacles"}
NUM = {"首牌": "Ace", "一": "Ace", "二": "Two", "三": "Three", "四": "Four",
       "五": "Five", "六": "Six", "七": "Seven", "八": "Eight", "九": "Nine",
       "十": "Ten", "侍从": "Page", "骑士": "Knight", "王后": "Queen", "国王": "King"}


def zh2en(zh):
    for s, en in SUIT.items():
        if zh.startswith(s):
            rest = zh[len(s):]
            n = NUM.get(rest)
            if n:
                return "%s of %s" % (n, en)   # 与 cards.json 的英文数词牌名一致
    return None


# 建立 中文画面 -> 英文牌名
img_by_en = {}
for zh, val in big_map.items():
    en = NAME_MAP.get(zh)
    if en:
        img_by_en[en] = val
for zh, face in small_map.items():
    en = zh2en(zh)
    if en:
        img_by_en[en] = {"画面": face, "象征": "", "口语": ""}
print("映射到英文牌名：", len(img_by_en), "张")

# ---- 3. 牌间关系十二条 ----
rel = (ARCH / "牌间关系十二条.md").read_text(encoding="utf-8")
rules = []
for m in re.finditer(r"^## (\d+)\. (.+?)\n", rel, flags=re.M):
    s = m.start()
    e = rel.find("\n## ", m.end())
    body = rel[s:(e if e > 0 else len(rel))]
    d = re.search(r"\*\*定义\*\*：(.+)", body)
    rules.append({"条": int(m.group(1)), "名": m.group(2).strip(),
                  "定义": d.group(1).strip() if d else ""})
print("牌间关系抽出：", len(rules), "条")

# ---- 4. 组装 ----
hung_img = 0
for c in cards:
    im = img_by_en.get(c["name"])
    if im:
        c["画面层"] = im
        hung_img += 1
    # 逆位失衡元素（48 号②）
    c["逆位读法"] = "同一元素失衡态，非正位反义（48号§四②）"
    # 元素→象征半层（48 号①）已由画面层承担
    c["元素象征层"] = "已见画面层.象征；小牌画面层仅有画面，象征留空"

unified = {
    "口径": "归档 46/48/72 + 大牌画面象征22 + 小牌画面速查56 + 牌间关系12 并接；不新写牌义",
    "牌数": len(cards),
    "画面层挂上": hung_img,
    "牌": cards,
    "问法归类": [
        {"问法": "是什么/怎么样", "阵型": "状态牌（现状、阻碍）"},
        {"问法": "会不会/能不能", "阵型": "yes/no 判定规则"},
        {"问法": "什么时候", "阵型": "时间流/时机阵，且不给具体日期，给区间与条件"},
        {"问法": "怎么办", "阵型": "行动位"},
    ],
    "牌间关系十二条": rules,
    "底层四律_72号": "牌义是细节层工具，不是断吉凶工具；断吉凶靠结构（问念、施动者、有无、大框架）。塔罗描述不了『无』，所问非所答是常态。",
    "三不吸收_48号": ["星座速断/日运模板", "牌灵/开牌仪式", "正位好逆位坏倾向"],
    "交稿硬规则": "每盘对外稿必须有一句『这几张牌之间是什么关系』，写不出来＝这盘没读懂，不许交稿（牌间关系十二条 开头）",
}

out = HERE / ".botharness/tarot/tarot_unified.json"
out.write_text(json.dumps(unified, ensure_ascii=False, indent=1), encoding="utf-8")
print()
print("=" * 70)
print("并接结果")
print("=" * 70)
print("  总牌数：", len(cards))
print("  画面层挂上：", hung_img, "/ 78")
print("  牌间关系：", len(rules), "条")
print("  问法归类：", len(unified["问法归类"]), "类")
print("  输出：", out.name, out.stat().st_size, "字节")
missing = [c["name"] for c in cards if "画面层" not in c]
print("  未挂画面层的牌：", len(missing), missing[:8])
print()
print("  边界：小牌 56 张只有『画面』，归档未给象征/口语，留空如实。")
print("  这不是『精读』，是把归档已有成果并成一份可程序取用的结构。")
