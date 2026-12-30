"""Offline regression of the shipped file. No live data, user profiles or external logs."""
from datetime import date
from pathlib import Path
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
HERE = ROOT / 'cells/英雄联盟'
sys.path.insert(0, str(HERE))
import build as app


def vector(c):
    return [c[k] for k in ('本卦', '动爻', '互卦', '变卦', '体', '用', '生克', '变后生克')]


def check(mode):
    page = app.PAGE.read_text('utf8')
    data = json.loads(app.SNAPSHOT.read_text('utf8'))
    known = {h['alias'] for h in data['heroes']}
    assert len(known) == len(data['heroes']) == len({h['heroId'] for h in data['heroes']})
    assert tuple(data['stats']) == app.LANES and data['op'] == app.OP and data['cn'] == app.TENCENT
    rows = [(lane, k, v) for lane, items in data['stats'].items() for k,v in items.items()]
    for lane, hero, v in rows:
        assert hero in known and set(v['weak']) <= known - {hero} and len(set(v['weak'])) == len(v['weak'])
        assert all(re.fullmatch(r'\d+\.\d+%', v[k]) and float(v[k][:-1]) <= 100 for k in ('win','pick','ban'))
    assert not re.search(r'<(?:script|img|iframe|link)\b[^>]*(?:src|href)=',page,re.I)
    print('heroes, lane rows, unique ranked, weak links:',len(known),len(rows),len({k for _,k,_ in rows}),sum(len(v['weak']) for _,_,v in rows))
    if mode == 'bad-region':
        app.extract('LoL Tier List Patch 16.24 Emerald+ Patch 16.24 "region":"cn","selectId":"desktopMainFilter"', 'mid', {})
        return
    script, = re.findall(r'<script id="logic">(.*?)</script>',page,re.S)
    if mode == 'bad-cast':
        script = script.replace('"乾为天"','"错误卦名"',1)
    # Compare the real JS in the HTML with the repository engine, including 18-digit input.
    pairs = [(x,y) for x in range(1,9) for y in range(1,25)] + [(0,0),(99,88),(10**18-1,10**18-2)]
    times = ['2020-01-01T00:00','2040-12-31T23:59','2026-12-29T03:15']
    for d in ['2024-02-09','2024-02-10','2025-07-25','2026-02-16','2026-02-17','2033-12-22']:
        times += [d+'T%02d:30'%h for h in range(24)]
    js = script + '''
    const vector=c=>[c.main,c.line,c.inner,c.end,c.body,c.use,c.first,c.last];
    const pairs=PAIRS.map(([a,b])=>vector(numbers(a,b)));
    const dates=TIMES.map(s=>vector(clock(s)));
    const all=[];
    for(let a=1n;a<=8n;a++)for(let b=1n;b<=8n;b++)for(let i=1n;i<=6n;i++)all.push(vector(cast(a,b,i)));
    const invalid=[()=>numbers('','5'),()=>numbers('9.1','1'),()=>numbers('4','-1'),()=>numbers('1'.repeat(19),'1'),()=>numbers('99/88',''),()=>clock('2023-02-29T03:12'),()=>clock('2019-12-31T00:00'),()=>clock('2041-01-01T00:00'),()=>clock('2026-12-29T24:00')];
    const rejected=invalid.filter(f=>{try{f();return false}catch(e){return true}}).length;
    console.log(JSON.stringify({pairs,dates,all,rejected,stats:db.stats,heroes:db.heroes}));
    '''.replace('PAIRS',json.dumps([[str(a),str(b)] for a,b in pairs])).replace('TIMES',json.dumps(times))
    result = json.loads(subprocess.check_output(['node','-'],input=js,encoding='utf8',cwd=ROOT))
    assert result['rejected']==9 and result['stats']==data['stats'] and result['heroes']==data['heroes']
    eng=app.engine
    for (a,b), row in zip(pairs,result['pairs'],strict=True):
        expected=vector(eng.cast(f'{a}/{b}'))
        assert row==expected, (a,b,row,expected)
    for s,row in zip(times,result['dates'],strict=True):
        d=date.fromisoformat(s[:10]); hour=int(s[11:13]); lunar=app.Solar.fromYmdHms(d.year,d.month,d.day,hour,0,0).getLunar()
        branches='子丑寅卯辰巳午未申酉戌亥'
        a=branches.index(lunar.getYearZhi())+1+abs(lunar.getMonth())+lunar.getDay()
        b=a+branches.index(lunar.getTimeZhi())+1
        # The time method uses the lower sum alone for the moving line.
        up=eng.BITS[eng.ORDER[(a-1)%8]];lo=eng.BITS[eng.ORDER[(b-1)%8]]
        assert row==expected_vector(up,lo,(b-1)%6), (s,row,expected_vector(up,lo,(b-1)%6))
    expected=[expected_vector(eng.BITS[u],eng.BITS[l],i) for u in eng.ORDER for l in eng.ORDER for i in range(6)]
    assert len(set(r[0] for r in result['all']))==64 and result['all']==expected
    print('PASS: 64 names, 384 changes,',len(pairs),'pairs,',len(times),'clock cases, 9 invalid inputs')
    print('99/88',result['pairs'][-2], '2026-12-29 03:15',result['dates'][2])
    template=(HERE/'page.in.html').read_text('utf8')
    assert page==template.replace('/*SNAPSHOT*/',app.compact(app.payload(data))), 'stale page'


def expected_vector(up,lo,i):
    e=app.engine
    base=list(lo+up);after=base.copy();after[i]^=1
    def name(bits):
        return e.HEXAGRAM_NAMES[e.TRIGRAMS[tuple(bits[3:])][0]][e.TRIGRAMS[tuple(bits[:3])][0]]
    body=e.TRIGRAMS[up if i<3 else lo];use=e.TRIGRAMS[lo if i<3 else up]
    new=e.TRIGRAMS[tuple(after[:3] if i<3 else after[3:])]
    return [name(base),i+1,name(base[1:4]+base[2:5]),name(after),''.join(body),''.join(use),e.relation(body[1],use[1]),e.relation(body[1],new[1])]


def ui():
    from playwright.sync_api import sync_playwright
    with tempfile.TemporaryDirectory(dir=ROOT/'_tests') as td:
        os.environ.update(TMP=td,TEMP=td,TMPDIR=td)
        with sync_playwright() as pw:
            browser=pw.chromium.launch(channel='msedge',headless=True,args=['--disable-background-networking','--disable-breakpad','--disable-crash-reporter'])
            p=browser.new_page(offline=True,reduced_motion='reduce',viewport={'width':1366,'height':900})
            errors=[];requests=[]
            p.on('pageerror',lambda e:errors.append(str(e)))
            p.on('request',lambda req:requests.append(req.url) if req.url.startswith('http') else None)
            p.set_default_timeout(4000)
            p.goto(app.PAGE.as_uri())
            assert p.input_value('#hero')=='Ahri' and p.input_value('#lane')=='mid'
            p.click('#numbers');p.fill('#a','99');p.fill('#b','88');p.click('.cta')
            assert p.locator('#hexes b').all_text_contents()==['火地晋','水山蹇','火雷噬嗑']
            assert '体生用 → 用生体' in p.inner_text('#relation') and '阿狸' in p.inner_text('#tactic')
            print('mid Ahri',p.inner_text('#decision'),p.inner_text('#story'),p.inner_text('#rates').split(),p.inner_text('#weak'))
            assert p.evaluate('[turns.outer%360,turns.upper%360,turns.lower%360]')==[216,270,45]
            for width in (1366,1024,768,390,320):
                p.set_viewport_size({'width':width,'height':900})
                assert p.evaluate('document.documentElement.scrollWidth<=innerWidth'), ('overflow',width)
            p.fill('#b','');p.click('.cta');assert p.is_hidden('#result') and p.inner_text('#error')
            p.click('#time');p.fill('#clock','2026-12-29T03:15');p.click('.cta')
            assert '年支 7' in p.text_content('#calc') and '时支 3' in p.text_content('#calc')
            p.select_option('#lane','jungle');assert p.is_hidden('#result') and p.input_value('#hero')=='Ahri'
            assert '数据层未接' in p.inner_text('#rates') and not p.locator('#rates b').count()
            p.fill('#filter','不存在的英雄');p.click('.cta');assert '英雄' in p.inner_text('#error')
            p.fill('#filter','九尾妖狐');assert p.input_value('#hero')=='Ahri'
            p.click('#random');assert '玩票' in p.inner_text('#modeLabel') and p.is_visible('#result')
            assert not requests and not errors, (requests,errors)
            print('PASS: Edge',browser.version,'offline; 5 widths; pending, time, pair, random, search, missing lane; HTTP requests 0')
            browser.close()


def sample():
    with tempfile.TemporaryDirectory(dir=ROOT/'_tests') as td:
        return subprocess.call([sys.executable,'-B','-X','utf8','shared-tools/reading-ship.py',
            str(HERE/'排位占卜示例.md'),'--numbers','99/88','--event','今天用阿狸打中单排位是否合适',
            '--check','--log',str(Path(td)/'check.jsonl')],cwd=ROOT,
            env=dict(os.environ,TMPDIR=td,TMP=td,TEMP=td,PYTHONDONTWRITEBYTECODE='1'))


if __name__=='__main__':
    if not __debug__: sys.exit(2)
    parser=argparse.ArgumentParser()
    parser.add_argument('mode',choices=['ok','bad-cast','bad-region','ui','sample'],nargs='?',default='ok')
    mode=parser.parse_args().mode
    try:
        if mode=='sample':sys.exit(sample())
        elif mode=='ui':ui()
        else:check(mode)
    except (AssertionError,ValueError) as e:
        print('FAIL:',e)
        sys.exit(1)
