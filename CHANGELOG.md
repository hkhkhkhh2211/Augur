# Changelog

## v0.6.0 — 2026-12-30
- 六壬纠错：13 案逐案复核，源冲突 120/137 采《壬占汇选》校读；132/208 保留源冲突；原刻未核、异文保留。
- 审稿层：新增 AI 味审稿 24 项（cells/审稿/），交付规范与叙事版补 D1–D5 深度方向 / Z1–Z5 凑数 / L1–L4 层梯 / 假平实两判据 / 术语去留 / 「或」口子。
- reading-ship 增加提示级审稿 review_hints（不拦，只出分排序）。
- 十门与周易对照（ten-door reference）+ 公开重放校验。
- 塔罗选阵入口括注误算、tarot-draw 校验晚于抽牌 —— 两处修复。
- 工具清查：183 份静态 + 23 项实跑（公开白名单）。

## v0.5.0 — 2026-12-25
- Public quality layer: 22 in-use gates consolidated into `shared-tools/` (plain-check, reading-gate, reading-linter, leak-check, m3-check, gate-triage, quality-gate, check-reading, ownership-gate, panel-count, liuyao-gate, door-gates, material-gate, mindgate, check-voice, lenormand-draw, claim-check, rating-check, reading-ship, term-plain-pair, yingqi-ledger, _boundary). 6 private-content gates sanitized.
- MCP: added 4 gate tools `gate_check_reading`, `gate_plain_check`, `gate_quality_check`, `gate_leak_check` (8 tools total); `--selftest` passes.
- Reading-the-other: relationship spread position 5 allows board-tendency phrasing with observable signals and falsification conditions; full-mind assertions still banned. mindgate allows tendency wording.
- Fixtures: `gate-fixtures/` minimal pass/fail samples for gate smoke checks.
- Docs: README/README.en/mcp README updated; mcpb manifest 0.5.0.

版本规则：仓库本身不打包发布，用 Git tag 记版本（`vMAJOR.MINOR.PATCH`）；每次合并的可核变化写在对应版本下。语义化版本：新增一门能力/接口 → MINOR；修 bug/文案/数据 → PATCH；不兼容改动 → MAJOR。

## v0.4.1 — 2026-12-24
- Title casing: Augur (capital A) in README/EN/web/docs; GitHub repo renamed Augur (old URL redirects).
- List packages: tarot-draw.py --deck lenormand (lenormand merged into tarot CLI).
- Engineering: ALGORITHM_RULES.md, CI (PYTHONUTF8), Dockerfile, .mcp.json, mcpb manifest, release + npm-publish workflows, offline demo page.

## v0.4.0 — 2026-12-24
- README rewritten: positioning (what augur is / is not), full inventory incl. new interfaces, honest limits (Ziwei/astro/yarrow not merged).
- Added `README.en.md` (English).
- Versioning policy + this changelog updated.

## v0.3.0 — 2026-12-24
- Five new Skills: `cells/塔罗|六壬|奇门|八字|梅花易数/SKILL.md` (trigger examples, flow, scripts, self-tests).
- New `mcp/` thin server: stdlib stdio JSON-RPC, 4 tools `liuyao_paipan`, `tarot_draw`, `lenormand_draw`, `liuren_sanzhuan`; `--selftest` passes.
- New `web/` offline demo page + optional read-only `server.py` (127.0.0.1).

## v0.2.0 — 2026-12-24
- Repository renamed `divination-skills` → `augur` (old URLs redirect).
- README: model experience note (personal impression, not a benchmark).
- LESSONS: split into symptom / root cause / guard format.

## v0.1.0 — 2026-12-24
- Initial public release: Liuyao engine, Liuren/Qimen/Tarot/Lenormand/Meihua/Bazi/Zhouyi calc scripts + public rule data.
- Sanitized personal data, local paths and internal bot names from shipped docs/comments.
- Added `.gitignore`, portable bash examples, README platform + feedback sections.
- Scanned 122 text files; remaining hits are classical almanac verse in vendored lunar_python (false positives).
- Specs per divination system; AGENTS/CONTRIBUTING/CHANGELOG/LESSONS docs.
