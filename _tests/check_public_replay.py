"""Public counterexamples + replay of synthetic inputs only. No production records."""
import sys,runpy,contextlib,io,tempfile,json,hashlib,collections,itertools
from pathlib import Path
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
def load(p):return runpy.run_path(str(ROOT/p))
def want(got,expected,what):
    if got!=expected:raise ValueError(what)


def verify(record,locked,entry,seed,tarot,deck):
    """The original lock and seed must come from outside the record under review."""
    want((record['schema'],record['spread_name'],record['seed']),('tarot-draw/v1',locked,seed),'锁定阵/种子')
    want(record['deck_fingerprint'],tarot['deck_fingerprint'](deck),'牌库')
    names=entry['positions']['tarot']
    want((record['n'],len(record['positions']),record['spread_label']),(len(names),len(names),entry['label']),'张数/标题')
    order=tarot['draw'](deck,seed,len(names))
    digest=hashlib.sha256(f'{seed}|{order}'.encode('utf8')).hexdigest().upper()
    want((record['signature_full'],record['signature']),(digest,digest[:16]),'校验值')
    mapping={c['id']:c for c in deck}
    for i,((cid,ori),title,actual) in enumerate(zip(order,names,record['positions'],strict=True),1):
        want(actual,dict(position=i,position_name=title,card_id=cid,name_en=mapping[cid]['name_en'],
                         name_cn=mapping[cid]['name_cn'],orientation=ori),'位序/正逆/牌名')


def spreads(mode):
    chooser=load('cells/塔罗/选阵入口.py')
    reg=chooser['_load_registry']()
    candidates=chooser['recommend']('--list')
    usable={r['id'] for r in candidates['recommendations']}
    want((candidates['categoryCount'],candidates['spreadCount'],len(usable)),(32,45,42),'选阵')
    tarot=load('kit-tools/kit-tools/tarot-draw.py')
    deck=tarot['load_deck']();own=tarot['load_ownership']()
    want(len({c['id'] for c in deck}),78,'牌号');want(len({c['name_en'] for c in deck}),78,'牌名')
    for c in deck:want(tarot['ownership_state'](own,c),'ok','归属表')
    seed='seed-x';roles=collections.Counter();warnings=0
    def forbidden(*args):raise ValueError('禁用阵提前抽牌或消耗熵')
    with tempfile.TemporaryDirectory(dir=ROOT/'_tests') as td:
        for key,e in reg.items():
            if key.startswith('_'):continue
            file=Path(td)/(key+'.json')
            argv=['draw','--spread-name',key,'--n',str(e['draw']['tarot']),'--record',str(file)]
            with contextlib.redirect_stdout(io.StringIO()):
                if key not in usable:
                    with patch.object(sys,'argv',argv+['--entropy']),patch('os.urandom',forbidden),patch.dict(tarot['main'].__globals__,draw=forbidden):
                        want(tarot['main'](),2,key);want(file.exists(),False,key)
                    continue
                with patch.object(sys,'argv',argv+['--seed',seed]):want(tarot['main'](),0,key)
            r=json.loads(file.read_text('utf8'))
            if key=='tarot_relation_seven':want(r['signature'],'EA6B3DDE85B097B4','历史向量')
            if key=='tarot_three':
                if mode=='swap':r['spread_name']='daily_three'
                if mode=='title':r['positions'][1]['position_name']='建议'
                if mode=='flip':r['positions'][0]['orientation']='正' if r['positions'][0]['orientation']=='逆' else '逆'
                if mode=='seed':r['seed']='different'
            verify(r,key,e,seed,tarot,deck)
            roles.update(e['asks'])
            for role in e['asks']:
                for c in deck:
                    energy=own[c['name_en']]['energy']
                    warn=bool(tarot['ownership_alert'](role,energy))
                    want(warn,(role in ('other','env') and energy=='self') or (role=='self' and energy!='self'),'归属告警')
                    warnings+=warn
    print('42 replayed, 3 blocked before draw;',dict(roles),sum(roles.values())*len(deck),'pairs;',warnings,'alerts')


def examples(mode):
    load('_tests/check_ten_examples.py')['check']('ok')
    coins=load('liuyao/engine/scripts/cast_lines.py')
    combinations=[''.join(x) for x in itertools.product('正反',repeat=3)]
    freq=collections.Counter(coins['_manual_cast']('/'.join([c]*6))[0]['value'] for c in combinations)
    want(dict(freq),{6:1,7:3,8:3,9:1},'铜钱')
    rounds=coins['_automatic_cast']()
    want(coins['_manual_cast']('/'.join(r['coins']for r in rounds)),rounds,'六轮复现')
    m=load('shared-tools/meihua_numbers.py')
    want(m['cast']('99/88'),{'本卦':'火地晋','动爻':1,'互卦':'水山蹇','变卦':'火雷噬嗑','体':'离火','用':'坤土','生克':'体生用','变后生克':'用生体'},'两数')
    try:m['cast']('988')
    except ValueError:pass
    else:raise ValueError('擅自分组')
    with io.TextIOWrapper(io.BytesIO(),encoding='utf8') as buf, contextlib.redirect_stdout(buf):
        t=load('cells/梅花易数/起卦复算.py')
    want(t['bad'],0,'古例');want(t['qigua']('辰',12,17,'申'),(34,'兑',43,'离',1),'观梅占')
    z=load('cells/紫微/ziwei_own.py')['chart']('2000-06-02','22:00','male')
    p={r['name']:[s.split('[')[0]for s in r['stars']] for r in z['palaces']}
    want((z['soul_ganzhi'],p['财帛'],p['迁移'],p['官禄']),('癸未',['天机','巨门'],['太阳','太阴'],['天同']),'紫微')
    b=load('cells/八字/deep_bazi.py');want(b['build']('2001-08-11','12:00','male','same')[2],'辛巳 丙申 丙午 甲午'.split(),'四柱')
    want(b['validate']('2001-08-11','23:10','male','ask')[0],False,'晚子')
    q,err=load('cells/奇门/deep_qimen.py')['compute']('冬至','上','庚戌')
    want((err,q['局'],q['值符落宫'],q['值使落宫'],q['八门'][4]),(None,1,3,8,'开门'),'奇门')
    l=load('cells/六壬/liuren_public.py');tp=l['tianpan']('午','子');sk=l['sike']('丁','卯',tp)
    want(l['sanzhuan_full']('丁','卯','午','子',tp,sk)[:3],('卯','酉','卯'),'返吟')
    star=load('cells/星盘/astro_own.py')['chart']
    for time,h in [('12:00',10),('14:00',9)]:
        c=star('2000-04-05',time,8,116.4,39.9,'P')
        want((int(c['lons']['太阳']//30),c['houses']['太阳']),(0,h),'宫位')
    want((180-120,180-128),(60,52),'相法示意')
    notes=(ROOT/'open-code/十门与周易对照-20261230.md').read_text('utf8')
    source=(ROOT/'corpus-norm/KR-周易注疏-KR1a0007.norm.txt').read_text('utf8').splitlines()
    for n,phrase in [(204,'初九濳龙勿用'),(210,'九二见龙在田利见大人')]:
        want(phrase in source[n-1] and f'L{n}「{phrase}」' in notes,True,'周易爻辞')
    want([x.split('｜')[0] for x in notes.split('\n### ')[1:]],'六爻 紫微 八字 奇门 六壬 星盘 塔罗 梅花 相法 解梦 周易'.split(),'对照缺门')
    print('PASS: 11 topics; synthetic/teaching scope only')


if __name__=='__main__':
    args=sys.argv[1:] or ['ok']
    if not __debug__ or len(args)!=1 or args[0] not in ('ok','swap','title','flip','seed'):sys.exit(2)
    try:spreads(args[0]);examples(args[0])
    except (ValueError,AssertionError) as e:print('FAIL:',e);sys.exit(1)
