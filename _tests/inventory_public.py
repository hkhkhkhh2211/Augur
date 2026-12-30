"""清点自有工具，静态检查 + 白名单实跑。标准输出为 Markdown，exit 1 保留已知不符。"""
import ast,os,sys,subprocess,collections,re
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
ROOT=Path(__file__).resolve().parents[1]
RUN={
    'cells/六壬/九法全库验证.py':'', 'cells/周易/卦名卦序复算.py':'', 'cells/梅花易数/起卦复算.py':'',
    'cells/塔罗/test_选阵入口.py':'', 'cells/塔罗/选阵入口.py':'--list',
    'kit-tools/kit-tools/liuyao-yingqi.py':'--selftest --corpus corpus/增删卜易.txt',
    'kit-tools/kit-tools/tarot-draw.py':'--selftest','cells/英雄联盟/review.py':'demo',
    **{'cells/塔罗/_tests/'+s+'.py':'' for s in ('run_gates','run_draw_gate','run_draw_gates')},
    **{'_tests/'+s+'.py':'' for s in ('check_public_replay','check_queues','test_public_quality','check_ten_examples','test_lol_wheel')},
    '_tests/check_bazi_sources.py':'S','_tests/check_ziwei_combinations.py':'ok',
    **{'shared-tools/'+s+'.py':'--selftest' for s in ('narrative-gate','check-voice','meihua-gate','term-plain-pair','ganzhi-check')},
}


def run(path):
    env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',PYTHONUTF8='1',**{k:str(ROOT/'_tests') for k in ('TEMP','TMP','TMPDIR')})
    r=subprocess.run([sys.executable,'-B','-X','utf8',path,*RUN[path].split()],cwd=ROOT,env=env,timeout=150,capture_output=True,encoding='utf8')
    return r.returncode


def main():
    counts=collections.Counter();rows=[];bad=[];excluded=0
    with ThreadPoolExecutor(3) as ex:rc=dict(zip(RUN,ex.map(run,RUN)))
    for top in ('shared-tools','kit-tools','cells','liuyao/engine','_tests','open-code','templates'):
        for p in sorted((ROOT/top).rglob('*.py')):
            f=p.relative_to(ROOT).as_posix()
            if '.bak-' in f or 'vendor' in p.parts:continue
            if '主人' in f or '私人' in f:
                excluded+=1;continue
            counts[top]+=1
            try:
                src=p.read_text('utf-8-sig');tree=ast.parse(src,filename=f)
            except (SyntaxError,UnicodeError):
                bad.append(f);rows.append(f'| `{f}` | 语法/编码错误 | 未验 | 未运行 |');continue
            names=[n.name for n in tree.body if isinstance(n,(ast.FunctionDef,ast.ClassDef)) and not n.name.startswith('_')]
            api=', '.join(names[:3]) or '顶层脚本或无公开函数'
            markers=[]
            for title,pattern in [('自检线索',r'(?i)selftest|self_test|def test_'),('外部依赖待查',r'(?i)https?://|\.botharness|[a-z]:[\\/]'),('写入待查',r'write_text|write_bytes|json\.dump\(|open\([^\n]*[\x22\x27][wax]')]:
                if re.search(pattern,src):markers.append(title)
            state=f'exit {rc[f]} `{RUN[f] or "无参数"}`' if f in rc else '静态，行为未核'
            rows.append(f'| `{f}` | {api} | {"；".join(markers) or "无命中"} | {state} |')
    errors={k:v for k,v in rc.items() if v!=0}
    print('# 工具核查 · 2026-12-30\n')
    print('按文件计：',dict(counts),'共',len(rows),'份，另有私人脚本',excluded,'份未读。排除备份与随附 vendor 依赖；模板目录另按文档核。')
    print('语法/编码异常：',bad,'；白名单实跑',len(rc),'项，非零：',errors)
    print('复跑 `py -3 -B -X utf8 _tests/inventory_public.py`。执行列复跑方式：同样前缀 + 路径 + 所列参数。仅执行白名单；静态标记按源码文本，注释亦会命中。无命中不表示没有副作用。只列前三个公开符号。')
    print('六壬不符详见 `corpus/六壬断案.txt` L68、1341、2137；来源冲突 L1219、1392；未解析 L368、454、623、1005、1466、1487、1510、1990。禁止改期望值抵消差异。')
    print('`shared-tools/reading-ship.py:92–95,259–260,336–364` 按门调用；叙事和涉彼诊断仍独立。`verify_presence_unverified.py` 依赖树外旧候选，本轮不执行。`起卦复算.py` 只印统计，故复验入口另查 bad 计数。')
    print('工程基准：[unittest](https://docs.python.org/3/library/unittest.html) 的独立断言、[secrets](https://docs.python.org/3/library/secrets.html) 的随机源。负例、原盘核对和独立盲测各管不同的问题。')
    print('\n|路径|入口线索|静态线索|本次实际执行|\n|---|---|---|---|')
    print('\n'.join(rows))
    return int(bool(bad or errors))


if __name__=='__main__':sys.exit(main())
