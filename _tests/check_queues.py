"""Run real page logic and post-game checks against public and synthetic samples."""
from pathlib import Path
import sys,json,re,subprocess,copy,tempfile,os
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'cells/英雄联盟'))
import build,review,cn_data


def check(mode):
    d=json.loads(build.SNAPSHOT.read_text('utf8'))
    f=json.loads((build.HERE/'flex.json').read_text('utf8'))
    c=json.loads((build.HERE/'cn-reference.json').read_text('utf8'))
    if mode=='wrong-queue':d['queue']=440
    page=build.PAGE.read_text('utf8')
    assert page==(build.HERE/'page.in.html').read_text('utf8').replace('/*SNAPSHOT*/',build.compact(build.payload(d)))
    assert c['rev']==cn_data.REV and c['matches']==64451257 and len(c['regions'])==7
    if mode=='wrong-total': c['data']['103']['hero'][1]+=1
    assert [sum(v['hero'][i] for v in c['data'].values()) for i in (0,1)]==[10*c['matches'],5*c['matches']], 'totals'
    for r in c['data'].values():
        for k in ('aug','spells'):
            assert len(set(a[0] for a in r[k]))==len(r[k])
            for key,g,w in r[k]:
                assert 0<=w<=g<=r['hero'][0] and g>=c['minimum'] and (k!='aug' or key in c['augment'])
    for table in (d,f):
        known={h['alias'] for h in table['heroes']}
        for lane,rows in table['stats'].items():
            assert rows and set(rows)<=known
            for key,r in rows.items():
                assert set(r['weak'])<=known-{key} and all(0<=float(r[i].removesuffix('%'))<=100 for i in ('win','pick','ban'))
    script,=re.findall(r'<script id="logic">(.*?)</script>',page,re.S)
    result=json.loads(subprocess.check_output(['node','-'],input=script+'''
    console.log(JSON.stringify(['420','440','cn420','cn440','2400','450','1700'].map(q=>{
      const row=lookup(q,'mid','Ahri');return row?.win||row?.hero||null;
    })));''',encoding='utf8',cwd=ROOT))
    assert result==[d['stats']['mid']['Ahri']['win'],f['stats']['mid']['Ahri']['win'],None,None,c['data']['103']['hero'],None,None]
    doc=dict(queue=440,ended=True,at=60,observations=[['camp_ready',True,60,True],['safe_exit',True,60,True],['time_to_clear',False,60,True]])
    if mode=='future':doc['observations'][0][2]=61
    if mode=='hidden':doc['observations'][0][3]=False
    actions=review.review(doc)['独立条件']
    assert actions['清野']['条件分']==2 and actions['尝试小龙']['条件分'] is None
    rows=[['CN','16.24',420,'jungle',1200,120,8000,9000],['CN','16.24',420,'jungle',1500,125,10000,12000]]
    if mode=='cross':rows[1][2]=440
    assert review.compare(rows)['补刀/分']=={'本人':6,'对照中位数':5,'对照数':1}
    print('PASS',result,'CN rows',*(sum(len(r[k])for r in c['data'].values())for k in ('aug','spells')))


def ui():
    from playwright.sync_api import sync_playwright
    with tempfile.TemporaryDirectory(dir=ROOT/'_tests') as td:
        os.environ.update(TMP=td,TEMP=td,TMPDIR=td)
        with sync_playwright() as pw:
            browser=pw.chromium.launch(channel='msedge',headless=True,args=['--disable-background-networking','--disable-breakpad','--disable-crash-reporter'])
            page=browser.new_page(offline=True,reduced_motion='reduce')
            page.set_default_timeout(4000)
            errors=[]
            page.on('pageerror',lambda e:errors.append(str(e)))
            page.on('request',lambda r:errors.append('HTTP') if r.url.startswith('http') else None)
            page.goto(build.PAGE.as_uri())
            page.click('#numbers');page.fill('#a','99');page.fill('#b','88');page.click('.cta')
            old=page.inner_text('#result')
            for q in ['440','cn440','2400','cn420','420']:
                page.select_option('#queue',q)
                assert page.inner_text('#result')==old and page.is_visible('#augPanel')==(q=='2400')
                if q.startswith('cn'): assert '未接' in page.inner_text('#rates') and '%' not in page.inner_text('#rates') and not page.inner_text('#weak')
                if q=='2400':
                    page.select_option('#aug',index=1);assert '567401' in page.inner_text('#augResult')
                    page.locator('.ref details').last.locator('summary').click()
                    for w in [1366,768,390,320]:
                        page.set_viewport_size({'width':w,'height':900})
                        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),w
            assert not errors,errors
            print('PASS offline',browser.version,'5 switches, 4 widths, 0 HTTP')
            browser.close()


if __name__=='__main__':
    mode=sys.argv[1:] or ['ok']
    if not __debug__ or len(mode)!=1 or mode[0] not in 'ok ui wrong-queue wrong-total future hidden cross'.split():sys.exit(2)
    try:ui() if mode[0]=='ui' else check(mode[0])
    except (ValueError,AssertionError) as exc:print('FAIL',exc);sys.exit(1)
