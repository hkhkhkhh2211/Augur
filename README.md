# Augur

![CI](https://github.com/hkhkhkhh2211/augur/actions/workflows/ci.yml/badge.svg)

给 AI 用的占卜工具包：**确定性排盘 + 可审计数据**。先把盘算清楚，再让 Agent 写解读。

这个仓管两件事：**能算的部分**（纯 Python 的起盘、排卦、抽牌与公开规则数据）和**能验的部分**（公开质量闸门：稿子发出去之前自检有没有越界、说人话、有出处、不泄密）。它不替你断吉凶，也不承诺预测准确率——只保证同样的输入、同样的种子输出可复算、可核对。版本 v0.5.0。

## 它是什么，不是什么

- **是**：一套能被 Agent 调用、被脚本复算、被审计的排盘/抽牌/规则事实底座。六爻（最全）、六壬、奇门、八字、梅花易数、周易卦名卦序、塔罗、雷诺曼。
- **不是**：算命服务、预测模型、吉凶判断器。断语由 Agent 写在解读里，本仓只出盘面与可核事实。
- **不带**：私人盘、聊天记录、交付稿、密钥、内部台账。

![离线展示页截图](docs-assets/demo.png)

## 3 步跑起来

```bash
git clone https://github.com/hkhkhkhh2211/augur.git && cd augur
python kit-tools/tarot-draw.py --selftest          # ① 抽牌自检（应 exit 0）
python mcp/divination-mcp.py --selftest            # ② MCP 8 工具自检（应 exit 0）
python web/server.py 8791                          # ③ 打开 http://127.0.0.1:8791 看离线页
```

细节见 [ALGORITHM_RULES.md](./ALGORITHM_RULES.md)（每门口径/边界/验证入口）。

## 里面有什么

| 目录 | 内容 | 许可 |
|---|---|---|
| `liuyao/engine/` | 六爻（文王纳甲/京房八宫）确定性排盘 Skill：起卦、装卦、六亲、世应、动爻、伏神、事实核对；含 `SKILL.md` | Apache-2.0 |
| `cells/六爻/` | 六爻统计/校验脚本（装卦表对照、动爻、断法 v1–v3、留出集统计） | Apache-2.0 |
| `cells/六壬/` | 六壬公开引擎与九法全库验证（`liuren_public.py`、`SKILL.md`） | MIT（见 `LICENSE-liuren.txt`） |
| `cells/奇门/` | 奇门地盘/九宫/值符值使/三元表/天盘飞转/演卦法复算脚本 | Apache-2.0 |
| `cells/八字/` | 十神配属复算与八字取法 | Apache-2.0 |
| `cells/梅花易数/` | 起卦、体用生克断法复算 | Apache-2.0 |
| `cells/周易/` | 卦名卦序复算、大衍筮法（`yangsheng.py`，自写） | Apache-2.0 |
| `cells/紫微/` | 紫微斗数自写排盘（`ziwei_own.py`：命身宫/十二宫/五行局/十四主星/四化/大限；不用 iztro） | Apache-2.0 |
| `cells/星盘/` | 西洋占星自写排盘（`astro_own.py`：儒略日/太阳月亮/行星/Placidus+整宫/相位/黄经总岁差；不 import 星历库） | Apache-2.0 |
| `cells/塔罗/` | 塔罗 78 张牌义、45 阵登记、RWS 画面数据、`SKILL.md` | 代码 Apache-2.0；牌库/图像 CC BY 4.0 |
| `kit-tools/` | 塔罗 78 张抽牌（固定种子、正逆位、签名） | Apache-2.0 |
| `shared-tools/` | 雷诺曼 36 张抽牌 + 公开质量闸门（20 个公开闸门脚本：plain-check / reading-gate / reading-linter / leak-check / m3-check / gate-triage / quality-gate / check-reading / ownership-gate / panel-count / liuyao-gate / door-gates / material-gate / mindgate / check-voice / claim-check / rating-check / reading-ship / term-plain-pair / yingqi-ledger；另有 _boundary 依赖；带私人内容的 6 个已脱敏后并入） | Apache-2.0 |
| `liuren-public-handover/` | 六壬公开交接包（最小可运行包 + 来源与许可） | MIT |
| `specs/` | 八份门类规格（bazi/lenormand/liuren/liuyao/meihua/qimen/tarot/zhouyi） | 文档 Apache-2.0 |
| `mcp/` | MCP 薄壳（纯标准库 stdio JSON-RPC）：`liuyao_paipan`、`tarot_draw`、`lenormand_draw`、`liuren_sanzhuan` 四个计算工具 + 四个质量闸门工具 `gate_check_reading`、`gate_plain_check`、`gate_quality_check`、`gate_leak_check`（共 8 个） | Apache-2.0 |
| `gate-fixtures/` | 闸门冒烟用小样例（plain-pass / quality-fail / reading-pass / leak-draft / leak-material） | Apache-2.0 |
| `web/` | 离线展示页（静态）+ 可选只读 `server.py`（绑 127.0.0.1） | Apache-2.0 |

Skill 共 6 份：`liuyao/engine/SKILL.md` + `cells/{塔罗,六壬,奇门,八字,梅花易数}/SKILL.md`；每份写明正反例触发词、流程、指向的脚本与自检命令。

## 快速开始

```bash
# 六爻排盘（详见 liuyao/engine/README.md）
python liuyao/engine/scripts/run_liuyao.py --help

# 塔罗抽牌 / 自检
python kit-tools/tarot-draw.py --selftest

# 雷诺曼抽牌 / 自检
python shared-tools/lenormand-draw.py --selftest

# 六壬公开引擎（古例 + 负例）
python cells/六壬/liuren_public.py

# MCP 薄壳（stdio；--selftest 进程内自检）
python mcp/divination-mcp.py --selftest

# 质量闸门（对仓内相对路径的稿子跑自检；退出码 0 过 / 1 命中 / 2 用法）
python shared-tools/plain-check.py gate-fixtures/plain-pass.md
python shared-tools/quality-gate.py gate-fixtures/quality-fail.md

# 离线展示页（只读，127.0.0.1）
python web/server.py 8791
```

要求：Python 3.10+，纯标准库为主；六爻引擎自带内置 `lunar_python`，无需外部依赖。Windows / macOS / Linux 均可。

## v0.6.0（2026-12-30）更新
- **六壬纠错**：13 案逐案复核（`cells/六壬/九法全库验证.py`；源冲突 120/137 采《壬占汇选》校读，132/208 保留源冲突；原刻未核、异文保留）
- **审稿层**：`cells/审稿/AI味审稿词卡-20261229.md` + 24 项词表；交付规范/叙事版补 **D1–D5 深度方向 / Z1–Z5 凑数 / L1–L4 层梯 / 假平实两判据 / 术语去留 / 「或」口子**
- **reading-ship 提示级审稿**：`review_hints`（不拦，只出分排序；P0 事实硬伤才停稿）
- **十门与周易对照**（`open-code/十门与周易对照-20261230.md`）+ 公开重放校验（`_tests/check_public_replay.py`、`check_ten_examples.py`）
- **修复**：塔罗选阵入口括注误算、tarot-draw 校验晚于抽牌
- **工具清查**：183 份静态 + 23 项实跑（公开白名单）

## 模型与实测

开发期间用过 GPT-6.3 与 DS1214 两条模型。就个人体感，GPT-6.3 在占卜解读与代码辅助上更顺手。

这是个人观感，不是基准测试，也没有可复现的对照数据。

## 它不保证什么

- 只保证**确定性计算**：同一输入、同一种子，输出可复算。
- **不保证解读质量与预测准确率**。公开质量闸门只做排除法（命中就拦），不证明「听懂了 / 判对了」；盲评与整阵语义审阅没有随包发布。
- 塔罗 45 阵里，可用 41、blocked 2、unverified 2（缺雷诺曼/神谕牌库或逐位对象未核）。关系阵第 5 位「对方真实态度」可写牌面倾向，但禁写「她心里想的其实是…」式全称内心断言，须给可观察信号与失效条件。
- 六壬全库复算只比三传地支，不比天将；未与全部古籍逐条对拍。
- 古籍底本随仓（`corpus/`，增删卜易/紫微斗数全书/渊海子平/三命通会/六壬断案/壬占汇选/奇门/梅花/周易等 172 个 txt，约 32MB）；转写稿、交付样例、私人盘、ledger、open-code（操作手册/任务/进度）不在本仓。
- 解梦不在本仓（草案）。紫微/占星/大衍为自写原型：已入库并自检，且已与第三方盘对拍（紫微 96/96 字段一致；星盘 36 字段 28 一致、8 处行星漏岁差已修，残差 ≤0.06–0.23°；大衍 2 例 28/28 一致），但仍非天文级星历。

## 许可

- 代码：Apache-2.0（`LICENSE`）
- 牌图/牌库数据：CC BY 4.0（见 `cells/塔罗/LICENSE-RWS.txt`）
- 子目录自带 LICENSE 的（六爻引擎、lunar_python、六壬交易所、liuren-public-handover），以子目录内的为准
- 名称与 Logo 的商标权不随许可授予（见 `NOTICE.md`）

## 反馈 · 合作

- **开 Issue**（bug / 功能 / 用法）：https://github.com/hkhkhkhh2211/augur/issues
- **Discussions**（合作、集成想法、交流）：https://github.com/hkhkhkhh2211/augur/discussions
- 想一起做「可验证检查层」（门禁）或拿去做 skill / bot / 小程序，在 Discussions 里发帖，或开一个 issue 标题写「合作」。
- 我会看所有 issue 和 discussions；GitHub 通知开了就会收到邮件。

## English

See [README.en.md](./README.en.md).

