# divination-skills

AI 占卜的可复现工具包：确定性排盘 + 可审计数据，先算清楚，再让 Agent 写解读。

这个仓只放**能算的部分**：纯 Python 的确定性起盘、排卦、抽牌与公开规则数据。
不带任何私人盘、聊天记录、交付稿、密钥或内部台账。

## 里面有什么

| 目录 | 内容 |
|---|---|
| `liuyao/engine/` | 六爻（文王纳甲/京房八宫）确定性排盘 Skill：起卦、装卦、六亲、世应、动爻、伏神、事实核对。Apache-2.0 |
| `cells/六爻/` | 六爻统计/校验脚本（装卦表对照、动爻、断法 v1–v3、留出集统计） |
| `cells/六壬/` | 六壬公开引擎与九法全库验证（含 `liuren_public.py`、LICENSE-liuren.txt） |
| `cells/奇门/` | 奇门地盘/九宫/值符值使/三元表复算脚本 |
| `cells/梅花易数/`、`cells/八字/`、`cells/周易/` | 起卦、十神、卦名卦序复算 |
| `cells/塔罗/` | 塔罗牌库数据（RWS 牌义、牌阵登记结构），CC BY 4.0 |
| `shared-tools/` | 雷诺曼 36 张抽牌 |
| `kit-tools/` | 塔罗 78 张抽牌（固定种子、正逆位、签名） |
| `liuren-public-handover/` | 六壬公开交接包（MIT，六壬最小可运行包） |

## 快速开始

```bash
# 六爻排盘（示例，详见 liuyao/engine/README.md）
python liuyao/engine/scripts/run_liuyao.py --help

# 塔罗抽牌
python kit-tools/tarot-draw.py --selftest

# 雷诺曼抽牌
python shared-tools/lenormand-draw.py --selftest
```

## 模型与实测

开发期间用过 GPT-6.3 与 DS1214 两条模型。就个人体感，GPT-6.3 在占卜解读与代码辅助上更顺手。

这是个人观感，不是基准测试，也没有可复现的对照数据。

## 它不保证什么

- 只保证**确定性计算**：同一输入、同一种子，输出可复算。
- **不保证解读质量与预测准确率**。门槛检查、盲评和整阵语义审阅没有随包发布。
- 塔罗 45 阵里，可用 41、blocked 2、unverified 2（缺雷诺曼/神谕牌库或逐位对象未核）。
- 古籍底本、转写稿、交付样例不在本仓。

## 许可

- 代码：Apache-2.0（`LICENSE`）
- 牌图/牌库数据：CC BY 4.0（见 `cells/塔罗/LICENSE-RWS.txt`）
- 子目录自带 LICENSE 的（六爻引擎、lunar_python、六壬），以子目录内的为准
- 名称与 Logo 的商标权不随许可授予（见 `NOTICE.md`）

## 平台

Windows 和 macOS / Linux 都能跑（纯 Python + 内置 lunar_python，无外部依赖，命令示例用 bash 写法）。

## 反馈 · 合作

- **开 Issue**（bug / 功能 / 用法）：https://github.com/hkhkhkhh2211/divination-skills/issues
- **Discussions**（合作、集成想法、交流）：https://github.com/hkhkhkhh2211/divination-skills/discussions
- 想一起做"可验证检查层"（门禁）或拿去做 skill / bot / 小程序，在 Discussions 里发帖，或开一个 issue 标题写「合作」。
- 我会看所有 issue 和 discussions；GitHub 通知开了就会收到邮件。
