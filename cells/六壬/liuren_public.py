# -*- coding: utf-8 -*-
"""大六壬 · 天地盘 / 四课 / 三传（九法）—— 公共方法代码，自包含，无外部路径。

出处说明（公开方法，非私有资料）：
  本文件的规则全部来自公开古籍口径：
  · 十干寄宫：「甲课寅兮乙课辰，丙戊课巳不须论。丁己课未午庚申上，辛戌壬亥是其真。
    癸课原来丑宫坐，分明不用四正神。」（《六壬大全》卷一「入手法」，明刊本）
  · 伏吟：「伏吟有克还为用，无克刚干柔取辰。迤逦刑之作中末。」
  · 返吟：「返吟有克亦为用，无克别有井栏名。若知六日该无克，丑未同干丁己辛。
    丑日登明未太乙，辰中日末识原因。」
  · 昴星：「无遥无克昴星穷，阳仰阴俯酉位中」；「刚日先辰而后日，柔日先日而后辰」。
  · 涉害：「涉害行来本家止，路逢多克为用取。孟深仲浅季当休，复等柔辰刚日宜。」
  · 遥克：「四课无克号为遥，日与神兮递互招。先取神遥克其日，如无方取日来遥。」
  · 别责：「刚日干合上头神，柔日支前三合取。皆以天上作初传，阴阳中末干中寄。」
  · 八专：「两课无克号八专，阳日日阳顺行三，阴日辰阴逆三位，中末总向日上眠。」

版本与许可：
  · 代码作者：Tobs 人格助手（本仓作者自有代码）；随本仓 LICENSE（MIT）。
  · 本版按《六壬断案》L75 的干先据例取用，异说见《六壬直指御定》L4438–4442。
    保留四课原形，只有取克时排除该例的重复克。不改题头和原传。
  · 古籍原文属公共领域经典，引用不构成对特定整理本的复制（本文件不内嵌任何底本全文）。

接口（所有分支统一返回 4 元 tuple：`(初传, 中传, 末传, 课体/说明)`；
未裁时前三项为 None 且第 4 项必含「未裁」字样，调用方不得把它当作通过）：

  tianpan(jiang, shi)        -> {地盘支: 天盘支}
  sike(gan, zhi, tp)         -> [(上神, 下神, 名)]
  sanzhuan(gan, zhi, tp, sk) -> (初, 中, 末, 课体名)
  sanzhuan2(...)             -> 再加 遥克/别责
  sanzhuan3(...)             -> 再加 八专
  sanzhuan_full(gan, zhi, jiang, shi, tp, sk) -> 伏吟/返吟优先，再常规，最后昴星
  is_resolved(result)         -> True 仅当四元且前三项皆非 None 且非「未裁」

运行：py liuren_public.py            （跑内置古籍用例＋负例，全过 exit 0）
"""
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ZHI = "子丑寅卯辰巳午未申酉戌亥"
JI_GONG = {'甲': '寅', '乙': '辰', '丙': '巳', '戊': '巳', '丁': '未',
           '己': '未', '庚': '申', '辛': '戌', '壬': '亥', '癸': '丑'}
GAN_WX = {'甲': '木', '乙': '木', '丙': '火', '丁': '火', '戊': '土',
          '己': '土', '庚': '金', '辛': '金', '壬': '水', '癸': '水'}
WX = {'子': '水', '亥': '水', '寅': '木', '卯': '木', '巳': '火', '午': '火',
      '申': '金', '酉': '金', '丑': '土', '辰': '土', '未': '土', '戌': '土'}
YANG = set('子寅辰午申戌')
XING = {'子': '卯', '卯': '子', '寅': '巳', '巳': '申', '申': '寅',
        '丑': '戌', '戌': '未', '未': '丑',
        '辰': '辰', '午': '午', '酉': '酉', '亥': '亥'}
SELF_XING = {'辰', '午', '酉', '亥'}
CHONG = {ZHI[i]: ZHI[(i + 6) % 12] for i in range(12)}
MENG = set('寅申巳亥')
YANG_GAN = set('甲丙戊庚壬')

# 取值校验常量：合法天干/地支集合（用于入口 fail-fast，不猜缺省）
GAN = "甲乙丙丁戊己庚辛壬癸"

# 「未裁」统一标记：任何实现给不出的分支都必须带此字样
UNCUT = "未裁"


def _uncut(reason: str) -> tuple:
    """统一的未裁返回：四元扁平，前三 None，说明必带「未裁」。"""
    return (None, None, None, f"{UNCUT}：{reason}")


def is_resolved(result) -> bool:
    """四元且前三项皆非 None 且说明不含「未裁」，才算真正裁出三传。"""
    return (isinstance(result, tuple) and len(result) == 4
            and all(x is not None for x in result[:3])
            and UNCUT not in str(result[3]))


def _w(x):
    return GAN_WX[x] if x in GAN_WX else WX[x]


def _ke(a, b):
    """a 克 b ?（a/b 可天干可地支，按五行生克算）"""
    order = '木火土金水'
    return order[(order.index(_w(a)) + 2) % 5] == _w(b)


def tianpan(jiang, shi):
    """月将加时 → {地盘支: 天盘支}"""
    off = (ZHI.index(jiang) - ZHI.index(shi)) % 12
    return {z: ZHI[(i + off) % 12] for i, z in enumerate(ZHI)}


def sike(gan, zhi, tp):
    """四课：[(上神, 下神, 名)]，一课干上、二课干阴、三课支上、四课支阴。"""
    ji = JI_GONG[gan]
    return [(tp[ji], gan, '一课'), (tp[tp[ji]], tp[ji], '二课'),
            (tp[zhi], zhi, '三课'), (tp[tp[zhi]], tp[zhi], '四课')]


def _wei(u, tp):
    """天盘某支所临的地盘位"""
    return [z for z in ZHI if tp[z] == u][0]


def shehai(pool, tp, gan=None, sk=None):
    """涉害法：沿用现有地支计数，同深取孟、仲、季，复等按刚柔取用。

    返回 (选中项, 说明) 或 (None, 说明)。
    """
    seen, uniq = set(), []
    for p in pool:
        if p[0] in seen:
            continue
        seen.add(p[0])
        uniq.append(p)
    pool = uniq
    # 2026-12-24（主人批）：先按「孟深仲浅季当休」取临孟/临仲/临季（临 = 上神在地盘之位），
    # 只有同层多于一个时才回到涉害深浅。依据：《六壬大全·袖中金》「涉害浅深为见机……先取孟神，如无即取仲神为用」；
    # 《六壬断案》150/188/189/191 四例实证；全库 204→208/213、0 例被改坏。
    MENG = set('寅申巳亥')
    ZHONG = set('子午卯酉')
    JI = set('辰戌丑未')
    if len(pool) > 1:
        cands = [(u, d, n, _wei(u, tp)) for (u, d, n) in pool]
        for level, ss in (('孟', MENG), ('仲', ZHONG), ('季', JI)):
            peers = [c for c in cands if c[3] in ss]
            if len(peers) == 1:
                c = peers[0]
                return (0, c[0], c[1], c[2], c[3], ''), f'涉害：先取临{level}者 {c[0]}（临{c[3]}）'
            if len(peers) > 1:
                cands = peers
                break
        else:
            cands = []
        if cands and len(cands) < len(pool):
            pool = [(c[0], c[1], c[2]) for c in cands]
    scored = []
    for (u, d, n) in pool:
        start = _wei(u, tp)
        i0, i1 = ZHI.index(start), ZHI.index(u)
        path, k = [], i0
        while True:
            path.append(ZHI[k])
            if k == i1:
                break
            k = (k + 1) % 12
        n_ke = sum(1 for z in path if _ke(z, u))
        scored.append((n_ke, u, d, n, start, ''.join(path)))
    mx = max(s[0] for s in scored)
    top = [s for s in scored if s[0] == mx]
    if len(top) == 1:
        s = top[0]
        return s, f'涉害：{s[1]} 自 {s[4]} 归本家，路经 {s[5]}，遇克 {s[0]} 次（最多）'
    # 《六壬大全》3711–3717、3733 行。只用仍在同一最高档中的上神。
    for level, branches in [('孟', MENG), ('仲', '子午卯酉'), ('季', '辰戌丑未')]:
        peers = [s for s in top if s[4] in branches]
        if not peers:
            continue
        if len(peers) == 1:
            return peers[0], f'涉害等深，取临{level}者 {peers[0][1]}'
        if gan in GAN_WX and sk and len(sk) == 4 and sk[0][1] == gan:
            side = 0 if gan in YANG_GAN else 2
            preferred = sk[side][0]
            for s in peers:
                if s[1] == preferred:
                    return s, f'涉害复等，同临{level}，取{"干" if side == 0 else "支"}上神 {preferred}'
        break
    return None, '涉害复等，缺少有效干支依据或指定上神不在候选内，未裁'


def fuyin(gan, zhi, tp, sk):
    """伏吟法：有克取克者为用；无克刚日取干上、柔日取支上；迤逦刑之作中末。"""
    yang = gan in YANG_GAN
    zei = [(u, d, n) for (u, d, n) in sk if _ke(d, u)]
    keu = [(u, d, n) for (u, d, n) in sk if _ke(u, d)]
    pool = zei or keu
    if pool:
        up = pool[0][0]
        note = '伏吟有克，取克者为用'
    else:
        up = sk[0][0] if yang else sk[2][0]
        note = '伏吟无克，' + ('刚日取干上' if yang else '柔日取支上')
    chu = up
    zhong = XING[chu]
    if zhong == chu:                       # 初传自刑：次传颠倒日辰并
        zhong = sk[2][0] if yang else sk[0][0]
        note += '；初传自刑，次传颠倒日辰并'
    mo = XING[zhong]
    if mo == zhong:                        # 次传自刑：冲取末传
        mo = ZHI[(ZHI.index(zhong) + 6) % 12]
        note += '；次传自刑，冲取末传'
    return (chu, zhong, mo, note)


def _biyong(gan, pool, method):
    """《六壬大全》卷一比用法。比较的是不同的上神，重复课不增加选项。"""
    distinct = {}
    for row in pool:
        distinct.setdefault(row[0], row)
    choices = list(distinct.values())
    if len(choices) <= 1:
        return choices, method
    matching = [row for row in choices if (row[0] in YANG) == (gan in YANG_GAN)]
    if matching and len(matching) < len(choices):
        # 即使尚余数个候选，也不让被比用排除的上神重新参与涉害。
        return matching, method + '→比用'
    return choices, method


def fanyin(gan, zhi, tp, sk):
    """返吟法：有克用克（取贼克/比用/涉害同一条取用路径），中末走天盘链；
    无克用井栏（丁己辛丑未日：丑日登明亥、未日太乙巳）。

    依据（《六壬大全》L30、L4053）：
      「返吟有克亦为用，无克别有井栏名……阳日用辰，阴日用日，辰上作中，日上作末。」
      「凡返吟课无相克，以支辰傍射敌上神为用，曰井栏格……井栏无来去，
        必中投辰上神，而末投日上神为传。」
    有克时先取克者为用（贼克法），多候选按比用/涉害裁；中末按天盘链（初→中→末）。
    无克且非井栏日 → 显式未裁，不瞎给。
    """
    zei = [(u, d, n) for (u, d, n) in sk if _ke(d, u)]     # 下贼上
    keu = [(u, d, n) for (u, d, n) in sk if _ke(u, d)]     # 上克下
    pool, meth = (zei, '贼克') if zei else (keu, '上克下')
    if pool:
        pool, meth = _biyong(gan, pool, meth)
        if len(pool) > 1:
            s, note = shehai(pool, tp, gan, sk)
            if s is None:
                return _uncut('返吟有克但' + note)
            pool, meth = [(s[1], s[2], s[3])], '涉害'
        chu = pool[0][0]
        return (chu, tp[chu], tp[tp[chu]], '返吟法：有克，' + meth + '为初传，中末走天盘链')
    if gan in set('丁己辛') and zhi in ('丑', '未'):
        chu = '亥' if zhi == '丑' else '巳'
        # 井栏：中传取支上神，末传取干上神（不按阳/阴日分）。
        # 原文（《六壬大全》L4053）：「必中投辰上神，而末投日上神为传」；
        # L4070：「中传取支，末传取干」；L4083 例：辛丑日巳时亥将 → 初亥、中未（辰上见小吉）、末辰（日上见天罡）。
        # 异文备注：L30 注「阳日用辰，阴日用日，辰上作中，日上作末」与 L4076《观月经》
        # 丁未/己未「八专逆退三辰」另说；井栏六日、同卷 L4053 作四日（己丑、丁丑、辛未、辛丑）、
        # L4070/L4081 作六日（加丁未、己未），两处并存，未强断谁为准。
        zhong, mo = sk[2][0], sk[0][0]
        return (chu, zhong, mo, '返吟法：井栏，初传' + chu + '（中取支上、末取干上）')
    return _uncut('返吟无克且非井栏日（丁己辛丑未）')


def maoxing(gan, zhi, tp, sk):
    """昴星法：阳日仰取酉上神、中末「刚日先辰而后日」；
    阴日俯取酉下神、中末「柔日先日而后辰」（《六壬大全》昴星诀原文）。
    初传：阳=tp['酉']（地盘酉上所乘天盘神）；阴=天盘酉所临地盘支。
    """
    yang = gan in YANG_GAN
    chu = tp['酉'] if yang else [z for z in ZHI if tp[z] == '酉'][0]
    gan_up, zhi_up = sk[0][0], sk[2][0]
    if yang:                                    # 刚日先辰而后日
        return (chu, zhi_up, gan_up, '昴星法：阳日仰取酉上；中末刚日先辰后日')
    return (chu, gan_up, zhi_up, '昴星法：阴日俯取酉下；中末柔日先日后辰')


def yaoke(gan, sk):
    """遥克法：无克时，先取上神克日干（蒿矢），无则取日干克上神（弹射）。"""
    seen, uniq = set(), []
    for (u, d, n) in sk:
        if u in seen:
            continue
        seen.add(u)
        uniq.append(u)
    god_ke_day = [u for u in uniq if _ke(u, gan)]
    day_ke_god = [u for u in uniq if _ke(gan, u)]
    if god_ke_day:
        return god_ke_day, '遥克·蒿矢（神克日）'
    if day_ke_god:
        return day_ke_god, '遥克·弹射（日克神）'
    return [], ''


def biezé(gan, zhi, tp, sk):
    """别责法：四课不全且无遥无克。刚日取干合之寄宫上神，柔日取支前三合。"""
    HE = {'甲': '己', '己': '甲', '乙': '庚', '庚': '乙', '丙': '辛', '辛': '丙',
          '丁': '壬', '壬': '丁', '戊': '癸', '癸': '戊'}
    SANHE = {'子': '申', '申': '子', '寅': '午', '午': '寅', '卯': '亥', '亥': '卯',
             '辰': '酉', '酉': '辰', '巳': '丑', '丑': '巳', '未': '戌', '戌': '未'}
    yang = gan in YANG_GAN
    if yang:
        other = HE[gan]
        chu = tp[JI_GONG[other]]
        note = f'刚日取干合{other}之寄宫上神'
    else:
        chu = SANHE[zhi]
        note = f'柔日取支{zhi}三合前一辰'
    zhong = mo = sk[0][0]
    return (chu, zhong, mo, '别责法：' + note + '；中末取干上神')


def bazhuan(gan, zhi, tp, sk):
    """八专法：二课无克。阳日从日上神顺数三位，阴日从第四课上神逆数三位；中末取日上神。"""
    yang = gan in YANG_GAN
    ri_shang = sk[0][0]
    if yang:
        chu = ZHI[(ZHI.index(ri_shang) + 2) % 12]
        note = f'八专阳日：日上神{ri_shang}顺数三位'
    else:
        chu = ZHI[(ZHI.index(sk[3][0]) - 2) % 12]
        note = f'八专阴日：第四课上神{sk[3][0]}逆数三位'
    return (chu, ri_shang, ri_shang, '八专法：' + note + '；中末取日上神')


def sanzhuan(gan, zhi, tp, sk):
    """贼克（重审/元首）→比用→涉害；伏吟/返吟另法。
    返回统一四元 tuple 或 (None,None,None, 说明)。"""
    if all(tp[z] == z for z in ZHI):
        c, z2, m, note = fuyin(gan, zhi, tp, sk)
        return (c, z2, m, '伏吟法 · ' + note)
    if all(tp[z] == ZHI[(ZHI.index(z) + 6) % 12] for z in ZHI):
        # 返吟不在本函数内处理（由 sanzhuan_full 优先走 fanyin）；
        # 单独调用 sanzhuan 时给出显式未裁，不许伪装成其它法。
        return _uncut('sanzhuan 不处理返吟，请用 sanzhuan_full 或 fanyin')
    # 《断案》L75、《大全》L6969：前三课无克，第四课唯一的上克下
    # 正是第一课干已先据的寄宫。排除此克后按 L20 取遥。不扩到八专或下贼。
    u4, d4, _ = sk[3]
    if (d4 == JI_GONG[gan] and u4 == sk[0][0] and _ke(u4, d4)
            and not any(_ke(d, u) or _ke(u, d) for u, d, _ in sk[:3])):
        return _uncut('无克（干先据位，第四课不重取）')
    zei = [(u, d, n) for (u, d, n) in sk if _ke(d, u)]
    pool, meth = (zei, '重审(下贼上)') if zei else (
        [(u, d, n) for (u, d, n) in sk if _ke(u, d)], '元首(上克下)')
    if not pool:
        return _uncut('无克（遥克/昴星/别责/八专未实现）')
    pool, meth = _biyong(gan, pool, meth)
    if len(pool) > 1:
        s, note = shehai(pool, tp, gan, sk)
        if s is None:
            return _uncut('涉害：' + note)
        pool, meth = [(s[1], s[2], s[3])], '涉害法：' + note
    chu = pool[0][0]
    return (chu, tp[chu], tp[tp[chu]], meth)


def sanzhuan2(gan, zhi, tp, sk):
    """在 sanzhuan 之上再补 遥克→别责。返回统一四元或未裁显式。"""
    r = sanzhuan(gan, zhi, tp, sk)
    if r[0] is not None:
        return r
    if '无克' not in r[3]:
        return r
    if sk[0][0] == sk[2][0]:              # 八专：二课无克，论克不论遥
        return bazhuan(gan, zhi, tp, sk)
    cand, note = yaoke(gan, sk)
    if '干先据位' in r[3]:
        note += '（干先据位，第四课不重取）'
    if cand:
        yang = gan in YANG_GAN
        if len(cand) > 1:
            p2 = [u for u in cand if (u in YANG) == yang]
            if len(p2) == 1:
                cand = p2
        if len(cand) == 1:
            chu = cand[0]
            return (chu, tp[chu], tp[tp[chu]], note)
        return _uncut(note + f'（多候选 {cand}）')
    ups = [u for (u, d, n) in sk]
    if len(set(ups)) == 3:                # 四课不全三课备 → 别责
        return biezé(gan, zhi, tp, sk)
    return _uncut('无克无遥，须昴星/八专/返吟（未实现）')


def sanzhuan3(gan, zhi, tp, sk):
    """在 sanzhuan2 之上再兜底八专。返回统一四元或未裁显式。"""
    r = sanzhuan2(gan, zhi, tp, sk)
    if r[0] is not None:
        return r
    if sk[0][0] == sk[2][0]:
        return bazhuan(gan, zhi, tp, sk)
    return r


def sanzhuan_full(gan, zhi, jiang, shi, tp, sk):
    """伏吟/返吟优先，再常规九法，最后昴星。

    关键修正：只有当常规九法与昴星分支本身明确给出三传时才返回结果；
    任何「未裁」都原样向上冒泡（第 4 项带「未裁」），不得被昴星或其它兜底覆盖。
    """
    off = (ZHI.index(jiang) - ZHI.index(shi)) % 12
    if off == 0:
        return fuyin(gan, zhi, tp, sk)
    if off == 6:
        r = fanyin(gan, zhi, tp, sk)
        if r[0] is not None:
            return r
        # 返吟未裁：直接返回该未裁，不落入 sanzhuan3/昴星
        return r
    r = sanzhuan3(gan, zhi, tp, sk)
    if r[0] is not None:
        return r
    # 只有「无克无遥」这一条才是昴星的适用场景；
    # 涉害同深、遥克多候选、返吟未裁等「已经进入取用却裁不出」的，
    # 必须原样上冒为未裁，不能被昴星或其它兜底覆盖。
    if '无克无遥' in str(r[3]):
        return maoxing(gan, zhi, tp, sk)
    return r


# ── 测试用例（来源：公开古籍《六壬断案》，非私人个案）──────────────
# (标签, 日干, 日支, 月将, 时, 期望初, 期望中, 期望末)
CASES = [
    ('S1 贼克·重审', '己', '卯', '寅', '酉', '巳', '戌', '卯'),
    ('S2 贼克·元首', '戊', '申', '子', '申', '辰', '申', '子'),
    ('S3 伏吟', '癸', '丑', '辰', '辰', '丑', '戌', '未'),
    ('S4 涉害', '癸', '丑', '巳', '丑', '酉', '丑', '巳'),
    ('S5 遥克·蒿矢', '癸', '亥', '未', '酉', '未', '巳', '卯'),
    ('S6 弹射', '丙', '戌', '子', '辰', '酉', '巳', '丑'),
    ('S7 别责', '戊', '午', '卯', '寅', '寅', '午', '午'),
    ('S8 八专', '甲', '寅', '未', '戌', '丑', '亥', '亥'),
]


def main():
    ok = fail = 0
    fails = []
    for no, gan, zhi, jiang, shi, c, z, m in CASES:
        tp = tianpan(jiang, shi)
        sk = sike(gan, zhi, tp)
        got = sanzhuan3(gan, zhi, tp, sk)
        want = (c, z, m)
        if got[:3] == want and is_resolved(got):
            ok += 1
            print(f'  {no} {gan}{zhi}日 {jiang}将{shi}时 → {got[0]}{got[1]}{got[2]}  ✓  {got[3]}')
        else:
            fail += 1
            fails.append(no)
            print(f'  {no} {gan}{zhi}日 {jiang}将{shi}时 → {got[:3]}  ✗ 期望 {want}  {got[3]}')

    print(f'\n── 结果：{ok}/{len(CASES)} 例对上 ──')
    if fail:
        print('  不符:', fails)

    print('\n── 负例（必须响） ──')
    nfail = 0
    # N1：伏吟无克须走「刚日取干上」，不许瞎给
    tp3 = tianpan('辰', '辰')
    sk3 = sike('壬', '辰', tp3)
    g3 = sanzhuan('壬', '辰', tp3, sk3)
    n1 = g3[0] is not None and '伏吟无克' in g3[3] and ('自刑' in g3[3])
    print(f'  {"ok " if n1 else "FAIL"} N1 壬辰日伏吟 → {g3[:3]}：{g3[3]}')
    nfail += 0 if n1 else 1

    # N2：涉害多候选须能裁出唯一
    tp12 = tianpan('巳', '丑')
    sk12 = sike('癸', '丑', tp12)
    pool12 = [(u, d, n) for (u, d, n) in sk12 if _ke(d, u) or _ke(u, d)]
    s12, note12 = shehai(pool12, tp12)
    n2 = s12 is not None
    print(f'  {"ok " if n2 else "FAIL"} N2 涉害选出 {s12[1] if s12 else None}：{note12}')
    nfail += 0 if n2 else 1

    # N3：中＝初之上、末＝中之上的链式关系（无克时也成立）
    tp4 = tianpan('寅', '酉')
    sk4 = sike('己', '卯', tp4)
    c4, z4, m4, _ = sanzhuan('己', '卯', tp4, sk4)
    n3 = (z4 == tp4[c4]) and (m4 == tp4[z4])
    print(f'  {"ok " if n3 else "FAIL"} N3 链式关系')
    nfail += 0 if n3 else 1

    print(f'\n负例 {3 - nfail}/3 响')
    if fail or nfail:
        sys.exit(1)


if __name__ == '__main__':
    main()
