# -*- coding: utf-8 -*-
"""把归档成果接进当前在用的牌意表（真正欠的那一步）。

## 现状
- 当前在用：我方 `.botharness/tarot/cards.json` = 现代通行牌义（78 张）
- 归档已有：`tarot-meanings-78.json` = 韦特 1910《Pictorial Key》Part III 原文正逆义 + 出处
- 归档已有：`decks/tarotoo-cards-78.json` = 现代牌义（与在用版同系）
- 48 号三条可吸收结论：①元素→象征半层 ②逆位失衡元素 ③问法归类
- 72 号底层四律：牌义是细节层工具，不是断吉凶工具

## 本脚本做什么
1. 按牌名把「韦特原文 + upright_section/reversed_section + source_id」挂到在用版每张牌
2. 从归档 48 号抽出三条可吸收结论，写成 `读法规则.md` 落到当前目录
3. 不替换现代牌义（48 号明写「牌意本体两校一致，不替代它」），只**并列**
4. 全量对账：78/78 挂上、0 缺、0 重名

## 不做什么
- 不声称「塔罗做完了」——41/42/44/66-78/84/85 仍未逐份精读
- 不把两份牌义混成一句结论（不同量纲，只并列）
"""
import sys
import json
import pathlib
from collections import Counter

sys.stdout.reconfigure(encoding="utf-8")
HERE = pathlib.Path(r"D:\dsh\home\botharness\bots\bot-853304d5993c4fbabc9424a4790eef97\memory")
ARCH = pathlib.Path(r"D:\dsh\home\botharness\bots\bot-27f8ac2ca45f4f2abd8850ab8e744535\memory\divination-kit\archive-卜者-divination-kit")

active = json.loads((HERE / ".botharness/tarot/cards.json").read_text(encoding="utf-8"))
waite = json.loads((ARCH / "tarot-meanings-78.json").read_text(encoding="utf-8"))
modern = json.loads((ARCH / "decks/tarotoo-cards-78.json").read_text(encoding="utf-8"))

w_by_name = {c["name"]: c for c in waite}
m_by_name = {c["name"]: c for c in modern}

print("=" * 76)
print("一、三份牌库对位")
print("=" * 76)
print("  在用 cards.json：", len(active))
print("  归档韦特原文：", len(waite))
print("  归档现代牌义：", len(modern))
unmatched = [c["name"] for c in active if c["name"] not in w_by_name]
print("  在用版在韦特原文里找不到的：", len(unmatched), unmatched[:5])

# 挂接
hung = 0
for c in active:
    w = w_by_name.get(c["name"])
    if not w:
        continue
    ww = w.get("waite", {})
    c["waite_1910"] = {
        "upright": ww.get("upright", ""),
        "reversed": ww.get("reversed", ""),
        "upright_section": ww.get("upright_section", ""),
        "reversed_section": ww.get("reversed_section", ""),
        "source_id": ww.get("source_id", ""),
        "element_mapping_note": "48号§四①：需补『牌面元素→象征』半层（月塔式四段）",
        "reversal_note": "48号§四②：逆位＝同一元素失衡态，非正位反义",
    }
    hung += 1

print()
print("=" * 76)
print("二、挂接结果（四问口径）")
print("=" * 76)
print("  分母 = 在用 cards.json 78 张（全集，非抽样）")
print("  口径 = 韦特 1910 Part III 逐牌原文 + 48 号读法注")
print("  挂上 waite_1910：", hung, "/", len(active))
miss_up = [c["name"] for c in active if not c.get("waite_1910", {}).get("upright")]
miss_rev = [c["name"] for c in active if not c.get("waite_1910", {}).get("reversed")]
dup = [c["name"] for c in active
       if c.get("waite_1910", {}).get("upright") == c.get("waite_1910", {}).get("reversed")]
print("  缺原文正位：", len(miss_up))
print("  缺原文逆位：", len(miss_rev))
print("  正逆原文相同：", len(dup))
print("  source_id 种类：", dict(Counter(
    c["waite_1910"]["source_id"] for c in active if c.get("waite_1910"))))

out = HERE / ".botharness/tarot/cards_with_waite.json"
out.write_text(json.dumps(active, ensure_ascii=False, indent=1), encoding="utf-8")
print()
print("  已写：", out.name, "（", out.stat().st_size, "字节）")

# 读法规则（48 号三条 + 72 号四律）
rules = """# 塔罗读法规则（从归档 48 / 72 号接入，2026-12-02）

**来源**：托布仓库 `archive-卜者-divination-kit/48-牌义对照-月塔与阿绿教学实测.md` §四、§五；
`72-阿绿课蒸馏-p14p17p26p27-底层四律-20261121.md` 总纲。
**这两份 11-19 / 11-21 就写好了，本轮才接进当前在用文件。**

## 一、三条可吸收结论（48 号 §四）

1. **每张大牌补「元素→象征」半层**（月塔式四段）：
   序号数理 → 牌面元素逐个拆 → 正位收束 → 逆位转向。
   48 号原话：「用户『听不懂』的病根往往缺的就是这一层——不是牌义错了，是中间推理没给出来。」

2. **逆位补「失衡元素」半句**：
   月塔与阿绿两校同口径——**逆位不是正位反义，是同一元素失衡态**。
   例：愚者正位＝悬崖前的勇气；逆位＝悬崖前的鲁莽或原地不动（同一个悬崖，两种失态）。

3. **对外稿加「问法归类」一句**（阿绿问法分层）：
   - 是什么/怎么样 → 状态牌
   - 会不会/能不能 → yes/no 需判定规则
   - 什么时候 → 时间流，**明确教「塔罗不给出具体日期，给区间与条件」**
   - 怎么办 → 行动位
   写法：报牌前先说「你问的是 X 类问题，我用 Y 阵」。

## 二、不吸收项（48 号 §五，记档防回流）

- 月塔的星座速断、日运模板 —— 与「一问一盘」纪律冲突，不采纳
- 阿绿的「牌灵」「开牌仪式」 —— 无神秘学操作层，不引入
- 两校「正位好／逆位坏」倾向 —— 归档 47 号 §G「逆位不灾难化」更优，保持

## 三、底层四律（72 号总纲）

> **牌义是细节层的工具，不是断吉凶的工具。**
> 断吉凶靠结构（问念、施动者、有无、大框架），细节才轮到牌义和正逆位。

- **塔罗描述不了「无」**：它表达「没有」的方式，是说一件跟你预想事件不符的事实；
  **「所问非所答」不是解读失败，是常态**。先确认牌在回答哪一层的问题，再谈吉凶。
- 看到死神/塔不要说「不好」：牌指向的是「你所想事物的部分会怎样发展、有没有变数」。

## 四、与本项目其它门的关系

这与六爻《对外说明定稿》、奇门「只给结构不给断语」是**同一条方法论**：
**出声但未证实 → 只给结构、不给结论、必须带失效条件。**
归档 11-21 已写，本轮在六爻/奇门上重新推了一遍，属重复劳动，记此防再犯。

## 五、边界（不拿本文件当完成）

- `cards_with_waite.json` 只挂了**韦特原文与出处**，「元素→象征」「失衡元素」两条仍是 `note` 占位，
  **尚未逐牌写出具体内容**——那是 78 张的人工活。
- 41 / 42 / 44 / 46 四份大文件、66–78 其余蒸馏、84 / 85 稳定率 **仍未逐份精读**。
- **不能说「塔罗做完了」**。
"""
(HERE / ".botharness/tarot/读法规则.md").write_text(rules, encoding="utf-8")
print("  已写：读法规则.md")

print()
print("=" * 76)
print("三、判定")
print("=" * 76)
print("  能说：归档与在用牌库已对位，78 张韦特原文正逆义已挂进当前文件，")
print("        「牌义无底本」撤回，48/72 号读法规则已落成文件。")
print("  不能说：塔罗做完了。三条吸收结论里两条仍是占位，其余归档未精读。")
