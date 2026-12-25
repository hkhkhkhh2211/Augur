# divination-mcp

占卜技能的 MCP 薄壳。**纯 Python 标准库**，stdio 传输（一行一条 JSON-RPC 2.0），
只做协议转发，不重写任何术数算法——每个工具都调本仓既有脚本。新增 4 个质量闸门工具（gate_check_reading / gate_plain_check / gate_quality_check / gate_leak_check），参数见文末。

## 传输与方法

- stdin 逐行读 JSON，stdout 逐行写 JSON 响应；日志只写 stderr。
- 支持：`initialize`、`notifications/initialized`、`ping`、`tools/list`、`tools/call`。
- 响应里的工具结果是 `content: [{"type":"text","text":"<JSON 字符串>"}]`，
  `isError` 由内层 `ok` 决定。

## 暴露的 8 个工具

| 工具 | 调用的脚本 | 关键参数 |
|---|---|---|
| `liuyao_paipan` | `liuyao/engine/scripts/run_liuyao.py` | `question`（必填）、`category`、`method=auto\|lines\|coins`、`lines`、`coins`、`timezone` |
| `tarot_draw` | `kit-tools/tarot-draw.py` | `seed`、`spread_name`（必填，登记过的阵名）、`n`、`allow_unregistered` |
| `lenormand_draw` | `shared-tools/lenormand-draw.py` | `seed`（必填）、`n`、`entropy` |
| `liuren_sanzhuan` | `cells/六壬/liuren_public.py` | `gan`、`zhi`、`jiang`、`shi`（四项必填） |

细节：

- `liuyao_paipan` 会把 `run_liuyao.py --output` 写出的 session JSON 读回放进 `session` 字段。
- `liuren_sanzhuan` 在子进程里 import `liuren_public`，调 `tianpan` / `sike` / `sanzhuan_full`，
  返回 `tianpan`、`sike`、`sanzhuan`、`resolved`；`resolved=false` 表示有分支「未裁」，不得当通过。
- `tarot_draw` 不给 `--spread-name` 会退出 2；`n` 必须等于登记位数。

## 环境变量

- `DIVINATION_ROOT`：仓根（含 `cells/` 与 `kit-tools/` 的那一层）。缺省从脚本位置向上找。
- `DIVINATION_PYTHON`：调子脚本用的 Python，缺省 `sys.executable`。

## 自检

```bash
python mcp/divination-mcp.py --selftest    # 进程内：initialize + tools/list + 4 × tools/call
pwsh -NoProfile -File mcp/selftest-stdio.ps1   # 真管道：stdin 喂 JSON，断言响应含 result
```

两条都应 exit 0。第一条实测 4 个工具 `ok=true`；第二条实测 3 行响应（initialize / tools/list /
tools/call）都含 `result`。没跑过真实 MCP 客户端（Claude Desktop、Codex 等）的兼容性——未测。

## 接入

任何支持 stdio MCP 的客户端，配置命令 `python <仓根>/mcp/divination-mcp.py`、工作目录设为仓根即可。

| `gate_check_reading` | `shared-tools/check-reading.py` | `draft`（稿内相对路径）、`spread`（可选登记 id） |
| `gate_plain_check` | `shared-tools/plain-check.py` | `draft` |
| `gate_quality_check` | `shared-tools/quality-gate.py` | `draft` |
| `gate_leak_check` | `shared-tools/leak-check.py` | `draft`、`material`（可选） |

闸门工具只接受仓内相对路径，拒绝绝对路径；返回 `ok` 与 exit code，供 agent 在发布前自检。
