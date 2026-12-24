# mcpb 桌面扩展（Augur）

`manifest.json` 按 MCPB 规范 **0.3**（`manifest_version: "0.3"`）。

## 清单要点

- `server.type: python`，`entry_point: mcp/divination-mcp.py`
- `mcp_config.command: python`，`args: ["${__dirname}/mcp/divination-mcp.py"]`，`env.DIVINATION_ROOT=${__dirname}`
- 4 个工具：`liuyao_paipan` / `tarot_draw` / `lenormand_draw` / `liuren_sanzhuan`
- 运行要求：Python ≥ 3.10（纯标准库；六爻引擎自带 lunar_python）
- 平台：darwin / win32 / linux

## 打包（已在本机做过，原始文件不在仓库内）

`.mcpb` 就是 zip，根目录必须有 `manifest.json`，其余文件按 `mcp/`、`liuyao/`、`kit-tools/`、`shared-tools/`、`cells/`、`web/`、`specs/`、README、ALGORITHM_RULES 放：

```bash
cd <repo>
# 把 mcpb/manifest.json 复制成根 manifest.json，或直接用它覆盖
zip -r augur-0.4.1.mcpb manifest.json mcp liuyao kit-tools shared-tools cells web specs README.md README.en.md ALGORITHM_RULES.md LICENSE NOTICE.md
```

也可以装官方 CLI：`npm i -g @anthropic-ai/mcpb && mcpb pack`（会自动校验 manifest）。

## 已验证 / 未验证

- 已验证（2026-12-24）：manifest 必填字段齐全（manifest_version/name/version/description/author/server）；解压后 entry 文件存在；解压目录里跑 `python mcp/divination-mcp.py --selftest` → exit 0（4 工具 ok）。
- **未验证**：装进真实 Claude Desktop / Cursor 的「扩展」界面点击安装（这台机器没有那些客户端）。所以 MCPB 的「客户端加载 → 弹窗授权 → 运行」全链路未测，只有 bundle 内容与 selftest 是实测过的。
