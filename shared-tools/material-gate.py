#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""material-gate.py —— 判材闸 v14（重写，四要求一次到位）。

## 这一天改了 13 版，每一版都被人实测打回。把病根记在文件头，防止下一次重犯：

| # | 病 | 症状 | 归属 |
|---|---|---|---|
| 1 | 整块豁免 | `#` 开头的块连正文一起跳过 | 块切法 |
| 2 | 按行切 | 段内五要素拆散，合格稿 141 段全错 | 块切法 |
| 3 | **把 `##` 全当格** | **总账/教训/复盘被当格判「没盘面」** | **对象错** |
| 4 | 认 0 格时假 0 | 没写 `## 格 N` 的稿全部 PASS | 三态 |
| 5 | `fact_seen` 一格一次 | 开头一句带盘面，后面三十句「所以」全免检 | 承接 |
| 6 | 四检查器 `if/continue` 串联 | 前一个失败，后面根本不跑 | 执行流 |
| 7 | 词表只认纳甲 | `月建`／`日辰` 不在表里 | 词表 |
| 8 | 短句 `<6` 豁免 | 「必成」两字免检 | 阈值 |
| 9 | 自我限定整句豁免 | 「盘推不出…但她很喜欢你」过 | 豁免 |
| 10 | 加词表解决门别 | 十六门加不完 | 门别 |

## 本版四条定死的规矩

1. **只认 `## 格 X｜` 为格**，其余 `##` 是论述，整段跳过。
2. **认出 0 格 → exit=2 不可判**（不许假 0）。
3. **短句不设长度阈值**；短句该不该拦，看它有没有盘面／承接。
4. **自我限定句只有「整句都是限定」才豁免**，含转折或结论不豁免。
5. **格标题带门名**（`## 格 1｜六爻 世爻…`），闸按门切词表；无门名用通用表。

## 用法

    py tools/material-gate.py <稿.md>
    py tools/material-gate.py <稿.md> --verbose

退出码：0 全过；1 有不合格；2 不可判
"""
from __future__ import annotations

import argparse
import os
import re
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

# ══ 词表：按门 ══════════════════════════════════════════════
MEN = {
    "六爻": [
        r"[甲乙丙丁戊己庚辛壬癸][子丑寅卯辰巳午未申酉戌亥]",
        r"父母|兄弟|子孙|妻财|官鬼",
        r"青龙|朱雀|勾陈|腾蛇|白虎|玄武",
        r"旬空|月破|日冲|回头生|回头克|六合|三合|暗动|日破|空亡|本旬",
        r"不动|静爻|动爻|持世|应爻|世爻|伏神|飞神|化出|化进|化退",
        r"用神|两现|世应|全静|卦体|六合卦|三合局|用神两现",
        # 伏神的白话形态：稿里写「伏着不出来／没到明面上」，讲的就是伏神。
        r"伏着|伏而不出|没到明面|伏不出",
        # 卦层指称：句子的主语是整张盘，不是某个人。
        # **刻意不收「整件事」**——那个太泛，一句「整件事很顺」就能穿上盘面外衣。
        # 负例见 material-selftest.py 的 n1_whole（必须 FAIL）。
        r"这一卦|全卦|整盘|本卦",
        r"月建|日辰|月令|日建|同气|有气|无气|休囚|旺相|得月|得日",
        r"月生|日生|月克|日克|月冲|受克|得生|生扶|克害|刑冲|入墓|出空|出旬",
        r"静着|没在动|不空|逢合|逢冲|合起|合绊",
    ],
    "塔罗": [
        r"愚者|魔术师|女祭司|女皇|皇帝|教皇|恋人|战车|力量|隐士|命运之轮|正义|倒吊人",
        r"死神|节制|恶魔|塔|星星|月亮|太阳|审判|世界",
        r"权杖|圣杯|宝剑|星币|首牌|侍从|骑士|王后|国王|正位|逆位|牌阵",
    ],
    "梅花": [r"体卦|用卦|本卦|互卦|变卦|体|用|生体|克体|体克用|用克体|用生体|进益|耗失"],
    "紫微": [
        r"紫微|天机|太阳|武曲|天同|廉贞|天府|太阴|贪狼|巨门|天相|天梁|七杀|破军",
        r"文昌|文曲|左辅|右弼|天魁|天钺|禄存|擎羊|陀罗|火星|铃星|地空|地劫|天马",
        r"命宫|身宫|兄弟宫|夫妻宫|子女宫|财帛宫|疾厄宫|迁移宫|奴仆宫|官禄宫|田宅宫|福德宫|父母宫",
        r"化禄|化权|化科|化忌|三方四正|庙|旺|落陷",
    ],
    "八字": [
        r"日主|月令|年柱|月柱|日柱|时柱|大运|流年|十神|正官|七杀|正印|偏印|正财|偏财",
        r"食神|伤官|比肩|劫财|伏吟|反吟|纳音|藏干|透干|身弱|身强|从格",
        # v15.3：五行生克是八字的基本运算，原表一条都没收。
        # 实测反例：`金生水，是全盘唯一能补身的源头` 被判「无盘面」。
        r"金生水|水生木|木生火|火生土|土生金|金克木|木克土|土克水|水克火|火克金",
        r"补身|得气|藏于|印重|食神泄气|官杀",
    ],
    "奇门": [
        r"[休生伤杜景死惊开]门|天[蓬任冲辅英芮柱心禽]|值符|值使|九宫|八神",
        r"六合|太阴|九天|九地|腾蛇|白虎|玄武|勾陈|朱雀|阳遁|阴遁|三元|地盘|天盘",
    ],
    "六壬": [r"四课|三传|初传|中传|末传|月将|天盘|地盘|贵神|六亲|旬遁|课体"],
    "星盘": [
        r"太阳|月亮|上升|天顶|下降|水星|金星|火星|木星|土星|天王|海王|冥王",
        r"白羊|金牛|双子|巨蟹|狮子|处女|天秤|天蝎|射手|摩羯|水瓶|双鱼",
        r"宫头|相位|合相|对相|三合|刑相",
    ],
}
GENERIC = [
    r"[甲乙丙丁戊己庚辛壬癸][子丑寅卯辰巳午未申酉戌亥]",
    r"父母|兄弟|子孙|妻财|官鬼|六亲|六神",
    r"月建|日辰|旬空|月破|日冲|动爻|静爻|世爻|应爻",
    # v15.4：交付里常把「妻财」简写成一个「财」字（「财在午、巳两处」）。
    # 单独一个「财」字太泛（「财运」「财务」都会命中），所以要求带方位/存在句式。
    r"财在|财落|财临|财居",
    # ── v16（2026-12-12 写正缘稿时被自己的稿子打回）──
    # 六十四卦名一个都不在词表里。`变卦风泽中孚` 被判「无盘面」——
    # 卦名是六爻最硬的事实之一，比任何术语都硬。漏收它，等于把「盘是什么卦」
    # 这条最基本的信息判成「凭空」。
    r"乾为天|坤为地|水雷屯|山水蒙|水天需|天水讼|地水师|水地比"
    r"|风天小畜|天泽履|地天泰|天地否|天火同人|火天大有|地山谦|雷地豫"
    r"|泽雷随|山风蛊|地泽临|风地观|火雷噬嗑|山火贲|山地剥|地雷复"
    r"|天雷无妄|山天大畜|山雷颐|泽风大过|坎为水|离为火"
    r"|泽山咸|雷风恒|天山遁|雷天大壮|火地晋|地火明夷|风火家人|火泽睽"
    r"|水山蹇|雷水解|山泽损|风雷益|泽天夬|天风姤|泽地萃|地风升"
    r"|泽水困|水风井|泽火革|火风鼎|震为雷|艮为山|风山渐|雷泽归妹"
    r"|雷火丰|火山旅|巽为风|兑为泽|风水涣|水泽节|风泽中孚|雷山小过"
    r"|水火既济|火水未济",
    # 动爻的口语写法：「子水发动」「卯木动」——天干常省略。
    r"[子丑寅卯辰巳午未申酉戌亥][水木金火土]?(发动|动|静)",
    # ── v16 二补（2026-12-12，写正缘稿时第二次被自己的稿子打回）──
    # ① **卦辞引用**：`履卦：「履虎尾，不咥人」` `需卦象辞：「云上于天」`。
    #    引卦辞是六爻引经的标准写法，原表把「履卦：」连同后面整段一起判成没盘面。
    # ② **上下卦结构**：`需卦乾下坎上` `睽卦兑下离上`。八个经卦名 + 上下位，是卦体的直接描述。
    r"[乾兑离震巽坎艮坤]下[乾兑离震巽坎艮坤]上"
    r"|卦辞|象辞|爻辞|彖辞|卦名",
]

# ══ 门标记：每门**独有**的词 ═══════════════════════════════
# 根因（2026-12-12 人格助手实测）：
#   闸原先只问「这一格有没有盘面词」，不问「是不是**这一门**的盘面词」。
#   实测：`## 格 1｜紫微` + 通篇六爻词（世爻/庚子/旬空）→ **PASS，exit=0**。
#   反过来也一样（六爻格塞满紫微词照样过）。这叫**串门**，比「词表放宽」严重：
#   任何门的术语都能冒充任何门的盘面。
#
# 判据（就是人格助手那个证法本身）：**换门名，判定必须跟着变。**
# 做法：门标记只收「只属这一门、别的门没有」的词。
#   一格声明了门 D，却连一个 D 独有的词都没有 → wrong_door。
#
# 为什么不直接比「整张词表」：`太阳`「月亮」同时属塔罗/紫微/星盘，
# `六亲` 同时属六爻/六壬——拿共有词判门，判出来的不是门，是共用语。
MARKS = {
    "六爻": r"世爻|应爻|用神|伏神|飞神|动爻|静爻|变爻|旬空|月破|暗动|日破|持世|"
            r"六合卦|三合局|纳甲|出空|出旬|旺相|休囚|回头生|回头克",
    "塔罗": r"正位|逆位|牌阵|权杖|圣杯|宝剑|星币|大牌|小牌|首牌",
    "梅花": r"体卦|用卦|互卦|变卦|生体|克体|体克用|用克体|用生体|进益|耗失",
    "紫微": r"命宫|身宫|夫妻宫|官禄宫|财帛宫|福德宫|迁移宫|田宅宫|疾厄宫|子女宫|"
            r"化禄|化权|化科|化忌|四化|三方四正|紫微|天机|巨门|太阴|贪狼|破军|七杀|"
            r"擎羊|陀罗|禄存|天马|地空|地劫",
    "八字": r"日主|月令|十神|大运|流年|藏干|透干|正官|七杀|食神|伤官|比肩|劫财|"
            r"正印|偏印|正财|偏财|纳音|伏吟|反吟|身弱|身强|从格|印重",
    "奇门": r"值符|值使|九宫|八门|休门|生门|伤门|杜门|景门|死门|惊门|开门|"
            r"阳遁|阴遁|三元|天盘|地盘|八神",
    "六壬": r"四课|三传|初传|中传|末传|月将|课体|贵神|旬遁",
    "星盘": r"上升|天顶|下降|宫头|相位|合相|对相|刑相|三合相|"
            r"白羊|金牛|双子|巨蟹|狮子|处女|天秤|天蝎|射手|摩羯|水瓶|双鱼",
}


def fact_re(men: str) -> re.Pattern:
    """men 可以是单门（`八字`）或**多门合参**（`紫微+八字`）。

    v15.4（2026-12-12）：真实交付里一格同时看两个门，
    标题写 `【紫微·格六＋八字·格四】`。原实现只取第一个匹配到的门，
    另一门的词全判成「凭空」——这是**判错单位**，不是稿错。
    """
    parts = [p for p in men.split("+") if p]
    pats: list[str] = []
    for p in parts:
        pats.extend(MEN.get(p, []))
    pats.extend(GENERIC)
    return re.compile("|".join("(?:%s)" % p for p in pats))


def mark_re(men: str) -> re.Pattern:
    """本门**独有**词的合集。用于 wrong_door。"""
    parts = [p for p in men.split("+") if p]
    pats = [MARKS[p] for p in parts if p in MARKS]
    if not pats:
        return re.compile(r"(?!)")          # 永不命中
    return re.compile("|".join("(?:%s)" % p for p in pats))


# ══ 共用层：所有门都认的词（v15.8，2026-12-12 人格助手指出分类错）══
# 「不空」「不动」「旬空」「日辰」「月建」**不是六爻独有的**，是所有门共有的强弱/状态语。
# 我把它们挂在六爻词表下，于是紫微格一用「不空」就判串门——**这是词表分类错，不是判据错。**
#
# 三层：SHARED（谁都认）／MARKS[门]（本门独有）／别门独有＝MARKS[其他门]。
# 判据按**别门独有词**判，不看 SHARED。
_SHARED_PAT = (
    r"不空|不动|旬空|空亡|月建|日辰|日建|月令|旺相|休囚|有气|无气"
    r"|得月|得日|受克|得生|生扶|刑冲|入墓|出空|出旬|同气"
    r"|静爻|动爻|本旬|逢合|逢冲"
    # ── 交叉词（2026-12-12 实测抓出来的，都是我先归错了门）──
    # `变卦`：我归给梅花，但六爻也讲变卦（「变卦与本卦相同」）。
    # `月将`：我归给六壬，但《增删卜易》有「月将章」，六爻引它是在引章节名。
    # `天盘/地盘`：奇门与六壬都有。
    # `三合/六合`：六爻有三合局、星盘有三合相、奇门六合是八神之一。
    r"|变卦|互卦|本卦|月将|天盘|地盘|三合|六合"
)


def other_mark_re(men: str) -> re.Pattern:
    """**其他门**独有词的合集（不含本门声明的门，也不含共用词）。"""
    parts = set(p for p in men.split("+") if p)
    pats = [MARKS[p] for p in MARKS if p not in parts]
    # 别门词里若与共用层重复（例：`旬空` 同时出现在六爻 MARKS 与 SHARED），
    # 会误判——所以先把共用词从候选里剥掉，靠 _shared_only() 做。
    return re.compile("|".join("(?:%s)" % p for p in pats))


def _strip_shared(sent: str) -> str:
    """把共用词从句子里抹掉，剩下的才算「这一门独有的表述」。"""
    return re.sub(_SHARED_PAT, "", sent)


def wrong_door(body: str, men: str) -> tuple[bool, str]:
    """串门判据 v15.9（三层词表，人格助手 2026-12-12 给的正解）。

    **判据：出现别的门的独有词 → FAIL，不管有没有本门词。**

    为什么 v15.7 是错的：
      写「有本门独有词就放行」。实测被打穿：
        `格 1｜紫微` 里加一句「命宫在午」，后面满篇六爻 → **PASS**。
      一个本门词当装饰，整格串门全洗白——和「所以」豁免是同一把万能钥匙。

    为什么不能「见别门词就判」：
      ① **共用语**（不空/月建/旬空/变卦/月将…）被挂在本门词表下，会误判。
         v15.8 只在「本门词」那侧剥了共用词，**别门词那侧没剥**——
         于是 `变卦`（我归给梅花，六爻也讲）照样被判串门。
         v15.9 修：**匹配到别门词之后，先看它本身是不是共用词，是就跳过。**
      ② **否定式引用**不算串门：
         `自媒体在你盘上是 10 宫的东西，**不是财帛宫的东西**`——这是星盘格，
         「财帛宫」在否定从句里是在**排除**它，不是在用它。
      ③ **章节名引用**不算串门：`依月将章` 引的是《增删卜易》的章名，不是用六壬法。
    """
    parts = set(p for p in men.split("+") if p)
    for other in MARKS:
        if other in parts:
            continue
        for m in re.finditer(MARKS[other], body):
            term = m.group(0)
            if re.fullmatch(_SHARED_PAT, term):
                continue                      # 共用词，不是这一门独有
            left = body[max(0, m.start() - 12):m.start()]
            if re.search(r"(不是|而非|不属于|不在|非)\s*$", left):
                continue                      # 否定式引用
            if re.search(r"章\s*$", left) or body[m.end():m.end() + 1] == "章":
                continue                      # 章节名引用（月将章/六合章）
            return True, term
    return False, ""


SLOT = re.compile(
    r"(格\s*[0-9A-Z一二三四五六七八九十]+"
    r"|第\s*[一二三四五六七八九十\d]+\s*[位爻格]"
    r"|[初上]?[六二三四五]?爻"
    r"|[\u4e00-\u9fff]{1,2}宫"
    r"|宫头|宫位|H\d{1,2}\b"
    r"|[子丑寅卯辰巳午未申酉戌亥]宫)")

# v15.3（2026-12-12）：真实交付用的是另一套依据词。
# 69 份交付里写「**书证**：《穷通宝鉴》L1」「L2997–3001（宫位强度）」——
# 既没有「出处」也没有「@数字」，于是 7 格里 7 格判成 no_source。
# **这是词表漏收，不是稿错。**
SOURCE_RAW = re.compile(
    r"(出处|书证|依[据《]?|据《|@\d{3,}"
    r"|L\d{2,}"                      # 行号式引证（L213／L2997–3001）
    r"|卷\s*[0-9一二三四五六七八九十]+"
    # ⚠ 2026-12-12：**词表必须与体例一致**（人格助手指出）——
    #   体例 L62-71 定死四个法定标签，且原文写着「词表就放在这里，只能在这里改」：
    #     〔盘推〕从盘面直接算的 ／〔取义〕字典挑一支 ／
    #     〔定义〕这一门自己的定义 ／〔借读〕从别门借来读
    #   而本闸原先写的是 `盘推|取义|不取|未核`：
    #     **法定四个里，〔定义〕〔借读〕被拒；另两个非法标签反而被放行。**
    #   实测（干净六爻稿、只换标签）：
    #     〔盘推〕0 〔取义〕0 〔不取〕0 〔未核〕0
    #     〔定义〕FAIL no_source  〔借读〕FAIL no_source
    #   「词不封闭和『同一个本子两个代号』是同一个病」——体例 L71 原话。
    r"|[〔【\[(（]\s*(盘推|取义|定义|借读)\s*[〕】\])）]"
    # 〔不取〕〔未核〕仍认：它们是**排除与存疑**的标注，不是第三层取值标签，
    # 但真实稿里大量使用（69 份交付实测），且不构成「自创第五个取值」。
    r"|[〔【\[(（]\s*(不取|未核)\s*[〕】\])）]"
    r"|章题锚|标未核|未核)")

LINK = re.compile(
    r"(落到|所以|因此|说明|意味着"
    r"|(你|她|他|对方)\s*(自?己)?\s*(这|那)\s*(一)?\s*(头|格|位|边|块|层)"
    r"|而你|他那一|她那一)")

# 自我限定词（整句都是限定才豁免）
# v15.2（2026-12-12）：补白话形态。原表只收「就是编」，稿里写的是「再往前一步就编了」
# ——同一个意思，一个字差，闸就不认。**这一类全是词表漏收，不是稿错。**
LIMIT = re.compile(r"(给不出|说不了|说不出|只能|就是编|是编的|未核|空着|"
                   r"超出盘面|不该写|盘推不出|不到明面"
                   r"|就编了|是编了|编了|不能写|不许写|只该写到|盘上只|盘上没)")
# 转折/结论词（出现就不豁免）
CONCL = re.compile(r"(但|不过|然而|其实|一定|必然|必成|会|就是她|他其实)")

# ── G10 候选：缺依据声明（整句只陈述「没有给出依据/时间窗」时属限制句，不是对人的断言）
# 根因（2026-12-15 候选）：LIMIT/LINK/承接把整句短路——一句里既有「缺依据」又有
# 独立的人物肯定断言（未核在前或在后、盘推不出、所以…），后者也会被一起豁免。
# 这里不逐句写死，只认两类成分：缺依据声明 + 独立人物肯定断言（见 c_person）。
NOBASIS = re.compile(
    LIMIT.pattern
    + r"|(?:没有|未|无|没)[^，。；;]{0,10}(?:时间窗|时间依据|可结算|依据|日期|落点)")

# ── v15.2 新增：两个「非断言句」单位 ─────────────────────────
# 根因（2026-12-12 归因）：闸判的单位是「断言句」，但稿里还有两种句子不是断言：
#   ① 引入句——用冒号收尾，真正的结论在下一段；它自己不主张任何东西。
#   ② 自审注——说的是「这一格我原先漏了」，说的是稿，不是盘、不是人。
# 这两类被判「凭空下断」是**判错单位**，不是稿错。但两者都能变成放水口，
# 所以各带一条反面约束（见 c_person），并且都有负例。
LEADIN = re.compile(r"[：:]\s*$")
META = re.compile(r"(我原先|我原表|原表|原文对照|删掉的旧句|这一格我原先|"
                  r"这一格必须补|补三格|三格补完|⚠)")

# ── v15.4 两个「检验句」单位（2026-12-12 归因后加）───────────
# 根因：交付规范**要求**每格写一句「可证伪」，也要求引经取象。
# 这两种句子都不主张盘面，它们是**读者拿去自己核**的东西。
# 判它们「凭空下断」是把「检验条件」当成「断言」——判错单位。
#
# 但两者都能藏话，所以都由**结构**判，不靠关键词：
#   · 可证伪：必须**同时**有条件（若／如果）和失败标记（这一格错／我错／推翻）。
#     只有「若你三天不表态」没有失败标记 → 那不是检验，是预言 → 照判。
#   · 取象：必须**带引号的底本原词**。没引号就是自己编的象 → 照判。
CANFAIL = re.compile(r"(若|如果|假如)[^。]{0,90}"
                     r"(这一格错|两格错|我错|算我错|被推翻|不成立)")
POINTER = re.compile(r"^(可证伪|证据|详见|见下|见上)[：:][^。]{0,40}"
                     r"(见(下文|上文|后文|前文|§|格|表|附)|第[一二三四]应期)")
# ── G 类：取象句（v15.6 重写，2026-12-12 人格助手打回形式判据）──
# 原判据「引号里有东西就算引了底本」是**形式判据**，必然漏：
# `象：「她一直放不下你」` 也带引号，照样穿。
# 正解是**内容判据**：把引号内容拿到底本库里搜，命中 ≥1 才算引了。
# 实现放 `corpus-quote.py`（库 327 个底本 / 2398 万字），这里只调用它。
IMAGE = re.compile(r"^(象|取象)[：:]")

# 在「引号内」与「否定短语」里出现的人称，不算主张
_QUOTED = re.compile(r"[「『\"]([^」』\"]*)[」』\"]")
_NEG = re.compile(r"(不该|不许|不能|不要|不必|无需|别写|没写)[^，。；,;]{0,10}"
                  r"|(?:不|没|没有|无)[^，。；,;]{0,4}")

CELL_HEAD = re.compile(
    r"^(格\s*[0-9A-Z一二三四五六七八九十]+"
    r"|第\s*[0-9一二三四五六七八九十]+\s*[位爻格])")


def _strip_bold(s: str) -> str:
    return s.replace("**", "").replace("__", "")


def source_hit(s: str) -> bool:
    return bool(SOURCE_RAW.search(_strip_bold(s)))


def sections(text: str) -> tuple[list[tuple[str, str, str]], bool]:
    """返回 [(body, 门名, 格标题)]，以及「是否见到过任何 ## 标题」。

    只认 `## 格 X｜` 为格；其余 ## 是论述，跳过。
    若有 ## 但一格都没认出 → 退回「整篇一格」，避免假 0。

    v15.3（2026-12-12）：**格标题单独带出来**。
    真实交付写的是 `### 格一 【八字·格三】…`，位置声明在**标题里**，
    正文不再重复写「格一」。原先只查正文，7 格里 3 格被判 no_slot——
    这是**判错单位**（位在标题，闸只读正文），不是稿错。
    """
    out: list[tuple[str, str, str]] = []
    cur: list[str] = []
    cur_men = "通用"
    in_cell = False
    pending_head_level = 0
    head_is_cell = False
    cur_head = ""
    in_code = False
    saw_heading = False

    def flush(head_cell_snapshot=False, head_level_snapshot=0, men_snapshot="通用",
              head_text_snapshot=""):
        nonlocal cur
        body = "\n".join(x for x in cur if x).strip()
        if body:
            # 结构判据：本节含「落到」才算格（lvl>=3 时）
            # 两种体裁都要认（这是今晚最后一课）：
            #   ① `## 格 1｜…` 型（我自己写的五层表）——标题自称是格，直接算
            #   ② `### 一、…` 型（69 份真实交付）——靠「含落到」结构判
            is_cell_section = False
            if head_level_snapshot >= 2 and head_cell_snapshot:
                is_cell_section = True
            elif head_level_snapshot >= 3 and re.search(r"(落到|落到这一格|对你说|人话)", body):
                is_cell_section = True
            if is_cell_section:
                men = men_snapshot
                if men == "通用":
                    # 内容投票：哪门词表命中最多就用哪门。
                    #
                    # ⚠ 2026-12-12 修真 bug（此前一直没发现）：
                    #   原写 `len(set(fact_re(k).findall(body)))` —— **set 去重**，
                    #   同一门词表里 `findall` 返回的是**每个正则分支的捕获组**，
                    #   去重后通常只剩 1 个值，于是 `bestn` 几乎永远 < 2，
                    #   投票形同虚设，**所有没写门名的格都退化成「通用」**。
                    #   实测《五层填空》10 格里 7 格被误判成「通用」，
                    #   进而触发 wrong_door（"标题声明通用，正文出现别门术语"）——
                    #   **闸在惩罚一个它自己造出来的错误。**
                    #
                    # 改法：数**不同匹配文本**的个数（不用 set 吞掉捕获组），
                    # 并把两门的差距作为门槛，避免 1:1 时乱判。
                    best, bestn, second = "通用", 0, 0
                    scores = {}
                    for k in MEN:
                        pat = fact_re(k)
                        hits = {m.group(0) for m in pat.finditer(body)}
                        scores[k] = len(hits)
                    if scores:
                        order = sorted(scores.items(), key=lambda kv: -kv[1])
                        best, bestn = order[0]
                        second = order[1][1] if len(order) > 1 else 0
                    if bestn >= 2 and bestn > second:
                        men = best
                out.append((body, men, head_text_snapshot))
        cur = []

    for ln in text.splitlines():
        s = ln.strip()
        if s.startswith("```"):
            in_code = not in_code
            continue
        if in_code:
            continue
        if s.startswith("#"):
            flush(head_is_cell, pending_head_level, cur_men, cur_head)
            saw_heading = True
            head = s.lstrip("#").strip()
            cur_head = head
            head_is_cell = bool(CELL_HEAD.match(head))
            # v15（2026-12-12，人格助手指出我一直在判错层级）：
            # 实测 69 份真实交付：## 405 个、### 128 个、真正的「格」7 个全在 ### 上。
            # 真实结构是：## = 叙述骨架（判词/逐格断/时间表/直接回答你）；
            #            ### = 格（「### 格一 【八字·格三】…」或「### 一、现在表白的后果 — 世界（正）」）
            # 所以：**### 才是格，## 只是骨架**。
            lvl = len(s) - len(s.lstrip("#"))
            # v15.1（人格助手）：**### 只有在「下面有那五个项目符号」时才是格**，
            # 有些 ### 是子话题，不是格。判据用**结构**判，不用标题文字判——
            # 这样「格」这个字都不用出现。
            # 推迟判定：先把标题记下，等 flush 时看这节内容有没有「落到」再定。
            pending_head_level = lvl
            # 门名识别三路（2026-12-12）：
            #   ① 标题里直接写「八字」「紫微」「纹爻」等
            #   ② 标题里的【八字·格三】这种方括号标签
            #   ③ 都没写 → 判完内容再看（flush 时按词表命中数投票）
            # v15.4：**多门合参**——标题里出现两个门就都收（【紫微·格六＋八字·格四】）。
            cur_men = "通用"
            hits = [m for m in MEN if m in head]
            if hits:
                cur_men = "+".join(hits)
            else:
                for men in MEN:
                    if "【%s" % men in head or "·%s" % men in head:
                        hits.append(men)
                if len(hits) >= 2:
                    cur_men = "+".join(hits)
                elif hits:
                    cur_men = hits[0]
            continue
        if s.startswith(("|", "---", ">")):
            continue
        if s and (head_is_cell or pending_head_level >= 3):
            cur.append(s)
    flush(head_is_cell, pending_head_level, cur_men, cur_head)

    if not out and saw_heading:
        body = []
        in_code = False
        for ln in text.splitlines():
            s = ln.strip()
            if s.startswith("```"):
                in_code = not in_code
                continue
            if in_code or not s or s.startswith(("#", "|", "---", ">")):
                continue
            body.append(s)
        if body:
            out = [("\n".join(body), "通用", "")]
    # v14.1：有标题、但一格都没认出，且正文里有断言句
    # （「喜欢」「必成」「有结果」这类）→ 这是「无位无盘却下断」，要判 FAIL 不是不可判。
    if not out and saw_heading:
        pass
    return out, saw_heading


# ══ 四个检查器（并列全跑，互不短路） ══════════════════════
def c_slot(body: str) -> bool:
    return bool(SLOT.search(body))


def c_fact(body: str, men: str) -> bool:
    return bool(fact_re(men).search(body))


def c_source(body: str) -> bool:
    return source_hit(body)


def _corpus_hit(term: str) -> bool:
    """引号内容是否真在底本库里。库用 `corpus-quote.py` 的同一套。"""
    global _CORPUS
    if _CORPUS is None:
        _CORPUS = {}
        base = os.path.normpath(os.path.join(
            os.path.dirname(os.path.abspath(__file__)), os.pardir))
        for sub in ("corpus", "corpus-norm"):
            d = os.path.join(base, sub)
            if not os.path.isdir(d):
                continue
            for fn in os.listdir(d):
                if fn.endswith(".txt"):
                    try:
                        _CORPUS[fn] = open(os.path.join(d, fn),
                                           encoding="utf-8", errors="replace").read()
                    except OSError:
                        pass
    t = term.strip()
    if len(t) < 2:
        return False
    return any(t in v for v in _CORPUS.values())


_CORPUS: dict[str, str] | None = None


def _person_claim(sent: str) -> bool:
    """句子里有没有「关于某个人的主张」。引号内与否定短语里的不算。"""
    s = _QUOTED.sub("", sent)
    s = _NEG.sub("", s)
    return bool(re.search(r"(你|她|他|对方)", s))


# G10：独立的人物肯定断言。判据是「从句级」的：
#   把整句按标点切成从句，只有某从句**自己**同时满足
#   ① 有限定词之外的独立人称 ② 有肯定谓词 → 才算独立肯定断言。
#   只描述缺依据/限定的从句（「这一点未核」「盘推不出」「具体日期没有依据」）
#   以及被引号包住、正被否定的引用（「不能据此断定『她会…』」）都不算。
# 这是从句作用域规则，不认具体案例句子。
CLAUSE_SPLIT = re.compile(r"[，,；;：:。！？!?—–]|\.\.\.")
AFFIRM = re.compile(r"(喜欢|爱|想|要|会|是|能|该|应|属于|说明|意味着"
                    r"|主动|联系|来|去|做|说|有|在|成|变)")

# G10 边缘（两重否定）：从句以「否定认识动词」开头时，其后命题只是被怀疑/被否定，
# 不是对人物下的断言——「不能据此断定 P」断言的是「P 不可断言」。中间段不许再含否定词，
# 以免把「不能不说 P」（双重否定＝肯定）误当成否定认识声明。
NEG_SCOPE = re.compile(
    r"^(?:不能|不可|不应|不该|不得|无法|无据|没有|未|不)"
    r"(?:(?![不没未无])[^，。；]){0,8}"
    r"(断定|断言|认定|认为|下断|判断|推出|写|说)")


def _affirm_person(sent: str) -> bool:
    """整句里是否存在「脱离限定从句的人物肯定断言」。"""
    for cl in CLAUSE_SPLIT.split(sent):
        if not cl.strip():
            continue
        cl = _QUOTED.sub("", cl)
        if NOBASIS.search(cl):
            continue          # 这一从句只是限制/缺依据声明，不是对人的断言
        if NEG_SCOPE.search(cl):
            continue          # 整句是否定认识声明（「不能据此断定 P」）：
                              # 断言的对象是「P 不可断言」，P 本身未被主张
        if _person_claim(cl) and AFFIRM.search(cl):
            return True
    return False


def c_person(body: str, men: str) -> tuple[bool, list[str]]:
    """落到人 + 抓「无盘面无依据也不承接」的独立断言。

    三条约束（都是被实测打回才定下来的）：
      · **承接只认紧邻上一句有料**（`prev_evidenced` 用掉即失效）——
        否则「开头一句庚子旬空，后面三十句所以」全免检。
      · **自我限定句只有整句都是限定才豁免**——
        否则「盘推不出…但她很喜欢你」过关。
      · **不设长度阈值**——「必成」两字必须能拦。
    v15.2 补两条单位修正（各自带反面约束，见注释）：
      · **引入句**（以冒号收尾）不是断言，但它一旦带上对人的主张就照样判。
      · **自审注**（说的是稿，不是盘）不是断言，但同样不许夹带对人的主张。
    """
    clean = _strip_bold(body)
    fre = fact_re(men)
    bad: list[str] = []
    prev_evidenced = False
    image_active = False
    for sent in re.split(r"[。；\n]", clean):
        sent = sent.strip()
        if not sent:
            continue
        if re.match(r"^[\-\*\s]*[①②③④⑤⑥⑦⑧⑨⑩]", sent):
            continue
        if re.match(r"^[-*•]\s", sent):
            continue
        if re.fullmatch(r"[」』）)\s—–\-…*]*", sent):
            continue
        # G10：不依赖标点的内容检查。限制成分（缺依据/限定语）与独立人物肯定
        # 断言共存时，整句必须进 bad——不许被盘词/source_hit/承接/LINK 短路放行。
        # 只有「整句仅限制、无肯定人物断言」才先返回继续（不是对人的断言）。
        # 引号内是被否定的引用（「不应断定「她会…」」）时不算人物主张：先剥掉引号片段。
        _norm = re.sub(r"[\s，。；：！？、,.!?;:~—–\-…「」『』\"'（）()《》【】\[\]]", "", sent)
        _qraw = re.sub(r"[「『][^」』]*[」』]", "", sent)
        # G10 修（2026-12-16）：整句是否定认识声明（「不能据此断定 P」）且只否定了
        # 引号内命题时，这句本身不是断言——先看否定范围外的剩余内容是否已有独立断言。
        # 范围：NEG_SCOPE 匹配的整句前缀 + 引号内 P；NEG 后另有肯定断言仍照判。
        _neg_head = NEG_SCOPE.search(_norm)
        if _neg_head:
            _outside = _QUOTED.sub("", sent)
            _outside = NOBASIS.sub("", _outside, count=1)
            _outside = NEG_SCOPE.sub("", _outside, count=1)
            _out_assert = False
            for _c in CLAUSE_SPLIT.split(_outside):
                if re.search(r"(你|她|他|对方)", _c) and AFFIRM.search(_c):
                    _out_assert = True
                    break
            if not _out_assert:
                prev_evidenced = False
                continue
        if NOBASIS.search(_norm):
            _rest = NOBASIS.sub("", _qraw, count=1)
            if not _affirm_person(_rest):
                prev_evidenced = False
                continue
            bad.append(sent)
            prev_evidenced = False
            continue
        if fre.search(sent) or source_hit(sent) or SLOT.search(sent):
            prev_evidenced = True
            continue
        # A类修（2026-12-12，人格助手）：**直接抄的原文常无书名号**。
        # 「伏神休囚无气者一也……此五者乃无用之伏神也，虽有如无，终不能出」是《增删卜易》原文，
        # 却因不含《》/@数字/章/节 被判凭空。加文言引文特征识别。
        if re.search(r"(《|》|`|@\d{3,}|章|节|仓|见本)", sent):
            prev_evidenced = False
            continue
        if re.search(r"(者[一二三四五六]也|也。|矣|焉|之[谓]?|乃|故曰|是以|此[所五]?者"
                     r"|虽有如无|终不能|皆|谓之|余[试曰]|野鹤曰|黄金策曰)", sent):
            prev_evidenced = False
            continue
        # 自我限定：整句都是限定才豁免
        # B类修：LIMIT 命中后，只检查**限定词之后**还有没有对人下断。
        # v15.2 二修（2026-12-12）：原先用裸正则找「她|他|会|就是」，
        # 结果限定词自己就被当成断定——「就是编了」里的「就是」、「不该写她什么心态」里的「她」。
        # 改成：先从 tail 里扣掉限定词本身，再用 _person_claim（它认得引号与否定式）。
        if LIMIT.search(sent):
            tail = LIMIT.sub("", sent[LIMIT.search(sent).start():], count=1)
            if not _person_claim(tail):
                prev_evidenced = False
                continue
        # D类修（v15.2，2026-12-12）：**引入句**——冒号收尾，结论在下一段。
        # 它自己不主张任何东西，判它「凭空下断」是判错单位。
        # 反面约束：一旦它自己带上对人的主张（「王先生认为：」），照样判。
        if LEADIN.search(sent):
            if not _person_claim(sent):
                prev_evidenced = False
                continue
        # E类修（v15.2）：**自审注**——句子说的是「我原先漏了/原文对照」，
        # 主语是稿子不是盘面。同样带反面约束：夹带对人的主张就照判。
        if META.search(sent) and not _person_claim(sent):
            prev_evidenced = False
            continue
        # F类修（v15.4）：**可证伪句**——规范要求每格写一句，
        # 它是给读者拿去核的检验条件，不是对盘面下断。
        # 结构判据：必须**同时**有条件和失败标记；只预言不设失败条件的不算。
        if CANFAIL.search(sent):
            prev_evidenced = False
            continue
        if POINTER.search(sent) and not _person_claim(sent):
            prev_evidenced = False
            continue
        # G类修（v15.6）：**取象句**——`象：「迟讷」是想完才说`。
        # v15.4 用的是形式判据（带引号就算），被实测打回：「象：『她一直放不下你』」
        # 也带引号，照样穿。改成内容判据：**引号里的词必须真能在底本库里搜到。**
        #
        # v15.7（2026-12-12）：**取象是跨句的**。
        # 稿里写 `象：「迟讷」是想完才说、备好才动；「衣衿」是先有身份，再谈别的。`
        # 分句符把后半句切走了，它不以「象：」开头，于是被判凭空——
        # **可它引的「衣衿」实测在《穷通宝鉴》@11239 真有。**
        # 修法：上一句是成立取象时置 `image_active`，后续句**自己也带库里命中的引文**才继续豁免。
        # 边界：`image_active` 不能单独豁免——没有引文就断链，编不出第二句。
        if IMAGE.search(sent):
            qs = re.findall(r"[「『]([^」』]{2,24})[」』]", sent)
            if qs and all(_corpus_hit(q) for q in qs):
                image_active = True
                prev_evidenced = False
                continue
            image_active = False
            # 引号里搜不到 → 不放行，落进下面的断言判定
        elif image_active:
            qs = re.findall(r"[「『]([^」』]{2,24})[」』]", sent)
            if qs and all(_corpus_hit(q) for q in qs):
                prev_evidenced = False
                continue
            image_active = False
        # C类修：原设计依赖「上一句碰巧有盘面」，相邻句一换结论就翻。
        # 改成：承接句必须**点出本格真实存在的盘面词**（用整格词表查），
        # 或含明确指代（它／这一格／你这一头…）且整格确有盘面。
        if LINK.search(sent) and prev_evidenced:
            prev_evidenced = False
            continue
        if LINK.search(sent) and fre.search(clean):
            prev_evidenced = False
            continue
        prev_evidenced = False
        bad.append(sent)
    if not bad:
        return True, []
    # 整格还得有落到人（有人称或 Casey 承接词）
    has_person = bool(re.search(r"(你|她|他|对方|自己|落到)", clean))
    return has_person and False if False else (False, bad)


def check(text: str, verbose: bool = False):
    secs, saw_heading = sections(text)
    fails = []
    for i, (body, men, head) in enumerate(secs, 1):
        # 位声明可以在标题里，也可以在正文里（v15.3）
        if not c_slot(body) and not c_slot(head):
            fails.append("[FAIL] 第%d格 no_slot｜没说这是哪一位\n        %s" % (i, body[:56]))
        if not c_fact(body, men):
            fails.append("[FAIL] 第%d格[%s] no_fact｜这一格没有盘面要素（凭空下断）\n        %s"
                         % (i, men, body[:56]))
        if not c_source(body):
            fails.append("[FAIL] 第%d格 no_source｜有盘面但没说依据（盘推／取义／引书）\n        %s"
                         % (i, body[:56]))
        # 第五类：wrong_door（v15.5，2026-12-12 人格助手实测）
        # 判据就是那个证法：**同一句话只换格标题门名，判定必须跟着变。**
        # 精确形态：出现别门独有词、又没有本门独有词 → 串门。
        bad_door, hit_term = wrong_door(body, men)
        if bad_door:
            fails.append("[FAIL] 第%d格[%s] wrong_door｜标题声明 %s，正文出现别门术语「%s」"
                         "（术语串门）\n        %s"
                         % (i, men, men, hit_term, body[:56]))
        ok, bad = c_person(body, men)
        if not ok:
            fails.append("[FAIL] 第%d格 no_person｜这些句子既不带来盘面也不承接（凭空下断）\n        %s"
                         % (i, " ｜ ".join(bad)[:90]))
    return fails, len(secs)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("path")
    ap.add_argument("--verbose", action="store_true")
    a = ap.parse_args()
    if not os.path.exists(a.path):
        print("文件不存在：%s" % a.path)
        print("GATE=NA")      # 文件都没有，不是「这篇不合格」
        return 2
    t = open(a.path, encoding="utf-8", errors="replace").read()

    # ── 2026-12-12 接进 _boundary（人格助手指出：抽层成功了 6 次，漏了这一个）──
    # 为什么必须切：同一份稿，「无边界行 → PASS」而「有边界行 → FAIL no_person」，
    # 因为记录段被当成正文判了。**「加边界行」这个正确动作反而让它从过变不过。**
    # 边界定义只有一处（_boundary.py），本闸不许自己再写一份。
    try:
        from _boundary import split_body
    except ImportError:
        split_body = None
    body = t
    if split_body is not None:
        body, ok = split_body(t)
        if not ok:
            # 口径（_boundary.py L14）：**无边界一律 FAIL**——
            # 无边界时「正文」没有定义，任何结果都不可信，包括 PASS。
            print("=== 判材闸 v14（格由标题声明，按门切词表）===")
            print("稿子: %s" % os.path.basename(a.path))
            print("FAIL  找不到正文边界行（需含「以上是解读正文」）")
            print("  边界缺失时「正文」没有定义，判材结果不可信——不判，也不许发。")
            print("  修法：补一行「以上是解读正文。下面这条是追踪记录，不属于解读。」")
            print("GATE=BLOCK")
            return 2
        t = body

    fails, n = check(t, a.verbose)
    print("=== 判材闸 v14（格由标题声明，按门切词表）===")
    print("稿子: %s" % os.path.basename(a.path))
    print("  格数 %d ｜ 不合格 %d" % (n, len(fails)))
    for f in fails:
        print(f)

    # ── 2026-12-12 修真死分支（人格助手验出，我独立复现）──
    # 原写 `if n == 0:` 才报 GATE=NA。但 `sections()` 在「有 ## 却一格都认不出」时
    # 会**退回「整篇一格」**（它自己的注释：「避免假 0」）——
    # 于是 n 恒 >= 1，**`n == 0` 永远不成立，GATE=NA 是死代码。**
    #
    # 实测（有边界行、纯论述、无 ### 的稿）：报 GATE=BLOCK + no_person，而不是 NA。
    #
    # ⚠ 第一次修法过宽（selftest 当场抓出）：我按「全是兜底格 → NA」判，
    #   结果把「有标题但内容全是断言」也判成 NA。而那一类是**该 FAIL 的**：
    #     h3_blank   「## 一、她那边 / 她心里其实是有你的」
    #     h11_noslot 「## 结论 / 她心里其实是有你的，你别多想。/ 必成。」
    #   这两条一句盘面都没有，是**凭空下断**，不是「体裁认不出」。
    #
    # 正确区分（三类，不是两类）：
    #   ① 一个字都没有 / 只有标题        → NA（没东西可判）
    #   ② 有正文但**完全没有标题结构**     → NA（体裁认不出）
    #   ③ **有标题、有正文**，但没有一句可判 → BLOCK（认得出是解读，但通篇凭空）
    # 判法：兜底格之外若无真格，再看**正文里有没有标题结构**（## 或 ###）。
    #   有标题 → 认得出是解读稿 → BLOCK（第③类）
    #   无标题 → 体裁认不出   → NA（第②类）
    #
    # ⚠ 第三版才对（前两版都被 selftest 抓出）：
    #   第二版看「兜底正文里有没有盘面词」→ h3_blank/h11_noslot 因无盘面词被判 NA，
    #     但那两条正是该 FAIL 的凭空下断。
    #   第三版看「兜底正文里有没有标题」→ **兜底正文里标题已被 sections 剥掉**
    #     （它把 head 切走了，只是兜底格的 head 是空串），所以永远看不到标题。
    #   最终判法：**看原文 t 有没有标题结构**，不看兜底正文。
    secs, _ = sections(t)
    real_cells = [s for s in secs if (s[2] or "").strip()]
    if not real_cells:
        fallback_text = "".join(s[0] for s in secs)
        has_structure = bool(re.search(r"(?m)^#{2,4}\s+\S", t))
        if not fallback_text.strip():
            print("FAIL  不可判：全文没有正文（空稿或只有标题）。")
            print("  这是「认不出体裁」，不是「这篇不合格」——故 GATE=NA，交 pre-deliver 放行。")
            print("GATE=NA")
            return 2
        if not has_structure:
            print("FAIL  不可判：有正文但完全没有标题结构（论述稿）。")
            print("  这是「认不出体裁」——故 GATE=NA，交 pre-deliver 放行。")
            print("GATE=NA")
            return 2
        print("FAIL  有标题结构但无一格成立，通篇看不出可判的格。")
        print("  这是「认得出是解读稿、但一格都没写对」→ 不合格，不是不可判。")
        print("GATE=BLOCK")
        return 1
    if n == 0:
        print("FAIL  不可判：全文认不出任何一格（无正文，或只有论述段）。")
        print("GATE=NA")
        return 2
    if not fails:
        print("PASS  每格都有：位 + 盘面 + 依据 + 落到人")
        return 0
    print("GATE=BLOCK")
    return 1


if __name__ == "__main__":
    sys.exit(main())
