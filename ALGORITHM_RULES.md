# augur 算法口径与验证范围

这份文档写死每个门的**算法口径、可选流派、输入边界、验证范围**——照 taibu 的 `ALGORITHM_RULES.md` 那样，不让「输入范围」被误读成「精度承诺」，不让「不同流派」被悄悄合并。

> 原则：**算得清的说清，算不清的标缺。** 传统术数的判断语句是规则推演，不构成预测效果的验证。本仓只对**计算**负责，不对**解读**负责。

## 1. 时间与历法

- 输入：公历 `YYYY-MM-DD` + 本地时分 + IANA 时区（六爻引擎默认 `Asia/Shanghai`；占星/紫微原型尚未入库）。农历由随包 `lunar_python` 换算，闰月保留（`lunar.getMonth()<0` 为闰月）。
- **时区**：`Asia/Shanghai` 按运行环境 tz 数据库解析；不假定服务器自身 TZ。**历史夏令时未处理**——1986–1991 中国夏令时、以及境外历史 DST 目前按民用钟表时间直接算，可能偏 1 小时。要精确必须给 UTC 偏移或另行换算。
- **真太阳时**：本仓一律按**钟表时间**排盘，不做经度/均时差校正（六爻、六壬、塔罗、雷诺曼、八字、梅花、奇门、周易均如此）。要做真太阳时需要外部先把时间换算成真太阳时再传入。
- **日界**：
  - 六爻/六壬/奇门/八字/梅花/紫微：以本地日期换日（00:00）。
  - 六爻时支：23:00–00:59 为子时（`hour_index=0`）；**晚子时（23:00–23:59）按当日算**，不自动换到次日。要换日口径请在外部先改日期。
  - 六壬将时：月将按节气/中气口径由调用方给定（`liuren_public.py` 接受将、时）。
- **范围**：支持公历常规年份；六爻依赖 `lunar_python` 的节气表，远年（<1900 / >2100）未验证。**输入范围 ≠ 天文/历史历法全范围精度承诺。**

## 2. 领域支持矩阵

| 门 | 入口 | 算什么 | 状态 | 已知缺口 |
|---|---|---|---|---|
| 六爻 | `liuyao/engine/scripts/run_liuyao.py` | 文王纳甲/京房八宫：起卦（摇钱/报数）、装卦、六亲、世应、动爻、伏神、规则事实、HTML 报告、事实审计 | 可用；`--selfcheck` 过 | 断法不到「准确率」；复杂取用/完整解读未盲评；晚子时未换日 |
| 六壬 | `cells/六壬/liuren_public.py`、`九法全库验证.py` | 天地盘、四课、三传（九法：贼克/比用/涉害/遥克/昴星/别责/八专/伏吟/返吟） | 公开引擎；全库 213 例：匹配 204、不符 7、源冲突 2、未解析 8 | 只比三传地支，不比天将；不符 7 条中多数为涉害取用/传序未定；未与全部古籍逐条对拍 |
| 奇门 | `cells/奇门/*复算.py`（7 个） | 地盘/九宫/值符值使/三元表/天盘飞转/演卦法 | 脚本可跑 | 仅 7 局有逐宫原文锚点；余 11 局只有结构测试 |
| 八字 | `cells/八字/十神配属复算.py` | 十神配属（32/32 对照） | 脚本可跑 | 格局/用神/调候/大运未随包 |
| 梅花 | `cells/梅花易数/起卦复算.py`、`体用生克断法复算.py` | 起卦、体用生克 | 脚本可跑 | 体用严判 3/6；完整解读未验；三数起卦不自动拆 |
| 周易 | `cells/周易/卦名卦序复算.py` | 64 卦名/卦序复算 | 脚本可跑（缺语料 exit 2） | 只有确定性校对；**不含筮法/大衍**（原型在隔离目录，未入库）；底本不随包 |
| 塔罗 | `kit-tools/tarot-draw.py`、`cells/塔罗/牌阵登记.json` | 78 张抽牌（固定种子、正逆位、签名）、45 阵登记、选阵查询 | 抽牌可复算；`--selftest` 过 | 45 阵里 41 可用 / 2 blocked / 2 unverified；完整解读盲评未验 |
| 雷诺曼 | `shared-tools/lenormand-draw.py` | 36 张抽牌（含 timing） | `--selftest` 过 | 混合阵缺雷诺曼/神谕牌库时 blocked |
| 紫微 | `cells/紫微/ziwei_own.py` | 自写：命宫/身宫/十二宫/五行局/十四主星/四化/命主身主/大限 | 对照手工盘 16 项 + iztro 12 宫全对（`test_ziwei.py`）；不用 iztro | 亮度、辅星、流年流月未做 |
| 占星 | `cells/星盘/astro_own.py` | 自写：儒略日/太阳/月亮/九行星/Placidus+整宫/相位/逆行 | 与参考差 0.006–0.21°（`test_astro.py` PASS）；不 import 星历库 | 高精度星历、夏令时、宗派未做 |
| 大衍筮法 | `cells/周易/yangsheng.py` | 五十虚一、四营十八变、18 变出 6/7/8/9 + 本卦/之卦 | 自检 10/10 | 未卡方；未与手工蓍草对拍 |
| 解梦 | （未入库） | 隔离目录草案 | 草案待审 | 无 |

## 3. 必须保留的精度与流派限制

- **六爻**：`schoolProfile = wenwang_najia_v1`，京房八宫纳甲；月日/旬空按 `lunar_python` 节气；起卦法 `auto` 由题目方法决定（`lines` 报数六位 6/7/8/9 自下而上；`coins` 六轮三枚）。**不同起卦法结果不同，输出必须带 `castingAudit.method`。**
- **六壬**：将、时、日干支都由调用方给；九法按 `sanzhuan_full` 的取用顺序。**流派差异（涉害深浅、比用先后）目前按实现口径，未给选项**——如要换流派，改实现前请先读 `cells/六壬` 的口径卡。
- **塔罗**：牌库 RWS（CC BY 4.0），正逆位由种子决定；**抽牌签名**（可复算校验）必须随输出；牌阵登记里 `blocked` 的阵不抽牌只报原因。
- **奇门**：三元表按节气；适甲/寄宫口径写在脚本注释里；**17 局口径**（7 局有原文锚点）。
- **周易**：只有卦名/卦序复算，**不含占断**；筮法（大衍）在隔离原型，未入库。
- **八字**：只做十神复算，**不做格局/用神/大运**——别把「算了十神」当「排了八字全盘」。
- **紫微/占星（原型）**：口径在各自 `cells/*/口径卡.md` 与判法稿；**未入库前不许当成品**。

## 4. canonical JSON / MCP 契约

- **六爻输出**：`result.schemaVersion = fortune-liuyao-runtime.v1`；包含 `castingAudit`、`chart`、`analysis`、`deterministicRuleFacts`、`calendar`；`chart.schemaVersion = fortune-liuyao-chart.v1`。同输入同输出（除时间戳字段）。`prompt` 由引擎给出，**不包含断语**——断语由 Agent 写。
- **塔罗/雷诺曼输出**：`cards[]`（id/name/upright/...）+ `signature`；同 seed 必须同 `signature`。
- **六壬输出**：`tp`(天盘)、`sike`(四课)、`sanzhuan_full` 四元（三传 + 第 4 项说明）；`未裁` 表示方法给不出。
- **MCP 薄壳**（`mcp/divination-mcp.py`）：stdio JSON-RPC 2.0，一行一条 JSON；支持 `initialize`、`notifications/initialized`、`ping`、`tools/list`、`tools/call`；4 个工具：
  - `liuyao_paipan` → `liuyao/engine/scripts/run_liuyao.py`
  - `tarot_draw` → `kit-tools/tarot-draw.py`
  - `lenormand_draw` → `shared-tools/lenormand-draw.py`
  - `liuren_sanzhuan` → `cells/六壬/liuren_public.py`
  - `protocolVersion = 2024-11-05`；`SERVER_VERSION = 0.1.0`；stdout 只写协议消息，日志走 stderr；`DIVINATION_ROOT` 缺省向上查找含 `cells/` 与 `kit-tools/` 的目录。
  - **未实现**：Streamable HTTP、resources/prompts、认证。

## 5. 来源和证据

- **六爻**：`liuyao/engine/` 自带 `lunar_python`（MIT）+ 内置黄金卦/负例（`test_standalone.py` 19 字段相等、6 个验证负例）。
- **六壬**：`cells/六壬/LICENSE-liuren.txt`（MIT）；`九法全库验证.py` 对《六壬断案》语料逐例比对（204/213 匹配，7 不符、2 源冲突、8 未解析）。**语料不随包**。
- **奇门/八字/梅花/周易**：脚本注释里写口径来源（三元表/十神/体用/卦序）；文献表与底本不随包。
- **塔罗**：`cells/塔罗/LICENSE-RWS.txt`（CC BY 4.0），`card-ownership.json` 记归属。
- **雷诺曼**：`shared-tools/lenormand-36.json`（自带 timing）。
- **模型体感**：README 里「GPT-6.3/DS1214」是个人观感，不是基准。

## 6. 验证入口

| 门 | 命令 | 期望 |
|---|---|---|
| 六爻 | `python liuyao/engine/scripts/run_liuyao.py --selfcheck` | exit 0 |
| 六爻单测 | `python liuyao/engine/scripts/test_standalone.py` | exit 0（19 字段、6 负例） |
| 六壬 | `python cells/六壬/liuren_public.py` | exit 0（古例 8/8 + 负例 3/3） |
| 六壬全库 | `python cells/六壬/九法全库验证.py --corpus <《六壬断案》>` | 需外部语料；对照数见 §2 |
| 塔罗 | `python kit-tools/tarot-draw.py --selftest` | exit 0（78 牌、签名、正逆位） |
| 雷诺曼 | `python shared-tools/lenormand-draw.py --selftest` | exit 0 |
| 奇门 | `python cells/奇门/<各*复算.py>` | exit 0（7 个） |
| 八字 | `python cells/八字/十神配属复算.py` | exit 0 |
| 梅花 | `python cells/梅花易数/起卦复算.py`；`体用生克断法复算.py` | exit 0 |
| 周易 | `python cells/周易/卦名卦序复算.py` | 缺语料 exit 2（预期） |
| MCP | `python mcp/divination-mcp.py --selftest` | exit 0（4 工具 ok） |

## 7. 本仓不承诺什么

- 不承诺**解读质量**与**预测准确率**；本仓只保证**确定性计算**（同输入、同种子、可复算）。
- 不承诺**流派完整的正确性**：不同流派规则需显式选项，当前未给全选项。
- 不承诺**历史时区/夏令时**精确；不承诺**真太阳时**（需调用方先换算）。
- 不承诺**天文级星历精度**：紫微/占星只有隔离原型，且为简化轨道根数（行星约 0.1–0.2°）。
