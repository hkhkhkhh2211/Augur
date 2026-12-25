# Augur

A deterministic divination toolkit for AI agents: **reproducible charting + auditable data**. Compute the chart first; let the agent write the reading.

This repository ships what can be computed (pure-Python casting, chart building, card drawing, public rule data) and what can be checked (public quality gates that inspect a draft before release for boundaries, plain language, provenance and leaks). It does not tell fortunes, and it does not promise predictive accuracy. Same input, same seed: the output is reproducible and re-checkable. Current version v0.5.0.

## What it is, and what it is not

- **It is** a base layer an agent can call, scripts can reproduce, and audits can check: Liuyao (most complete), Liuren, Qimen, Bazi, Meihua, Zhouyi hexagram order, Tarot, Lenormand.
- **It is not** a fortune-telling service, a prediction model or a verdict generator. The verdict belongs to the agent's reading; this repo only produces charts and verifiable facts.
- **It carries no** private charts, chat logs, delivered readings, keys or internal ledgers.

## What is inside

| Path | Contents | License |
|---|---|---|
| `liuyao/engine/` | Liuyao (Wenwang Najia / Jingfang eight palaces) deterministic charting Skill: cast, install, six relations, shi/ying, moving lines, hidden spirits, fact check; includes `SKILL.md` | Apache-2.0 |
| `cells/六爻/` | Liuyao stats/validation scripts | Apache-2.0 |
| `cells/六壬/` | Liuren public engine + full-corpus verification (`liuren_public.py`, `SKILL.md`) | MIT (see `LICENSE-liuren.txt`) |
| `cells/奇门/` | Qimen recompute scripts (earth plate, nine palaces, chief-star/door, three-yuan table, heaven plate, yan-gua) | Apache-2.0 |
| `cells/八字/` | Bazi ten-gods recompute and reading rules | Apache-2.0 |
| `cells/梅花易数/` | Meihua casting and ti-yong recompute | Apache-2.0 |
| `cells/周易/` | Hexagram name/order recompute + self-written yarrow (dayan) casting (`yangsheng.py`) | Apache-2.0 |
| `cells/紫微/` | Self-written Ziwei chart (life/body palaces, twelve palaces, five-element bureau, 14 main stars, four transformations, major limits; no iztro) | Apache-2.0 |
| `cells/星盘/` | Self-written Western astrology chart (Julian day, sun/moon/planets, Placidus + whole sign, aspects, general precession; no ephemeris library) | Apache-2.0 |
| `cells/塔罗/` | 78 tarot card meanings, 45 registered spreads, RWS image data, `SKILL.md` | code Apache-2.0; card data/images CC BY 4.0 |
| `kit-tools/` | Tarot 78-card draw (fixed seed, upright/reversed, signature) | Apache-2.0 |
| `shared-tools/` | Lenormand 36-card draw + 20 public quality gate scripts (plain-check / reading-gate / reading-linter / leak-check / m3-check / gate-triage / quality-gate / check-reading / ownership-gate / panel-count / liuyao-gate / door-gates / material-gate / mindgate / check-voice / claim-check / rating-check / reading-ship / term-plain-pair / yingqi-ledger; plus _boundary dependency; 6 gates with private content sanitized before inclusion) | Apache-2.0 |
| `liuren-public-handover/` | Liuren public handover package (minimum runnable kit + provenance/license) | MIT |
| `specs/` | Eight per-system specs (bazi/lenormand/liuren/liuyao/meihua/qimen/tarot/zhouyi) | docs Apache-2.0 |
| `mcp/` | MCP thin server (stdlib stdio JSON-RPC): four compute tools `liuyao_paipan`, `tarot_draw`, `lenormand_draw`, `liuren_sanzhuan` plus four public quality-gate tools `gate_check_reading`, `gate_plain_check`, `gate_quality_check`, `gate_leak_check` (8 total) | Apache-2.0 |
| `gate-fixtures/` | Minimal fixtures for gate smoke checks (plain-pass / quality-fail / reading-pass / leak-draft / leak-material) | Apache-2.0 |
| `web/` | Offline demo page (static) + optional read-only `server.py` (binds 127.0.0.1) | Apache-2.0 |

Six Skills: `liuyao/engine/SKILL.md` plus `cells/{塔罗,六壬,奇门,八字,梅花易数}/SKILL.md`; each lists trigger examples, flow, scripts and self-test commands.

## Quick start

```bash
# Liuyao chart (see liuyao/engine/README.md)
python liuyao/engine/scripts/run_liuyao.py --help

# Tarot draw / self-test
python kit-tools/tarot-draw.py --selftest

# Lenormand draw / self-test
python shared-tools/lenormand-draw.py --selftest

# Liuren public engine (classical cases + negative cases)
python cells/六壬/liuren_public.py

# MCP thin server (stdio; --selftest runs in-process checks)
python mcp/divination-mcp.py --selftest

# Quality gates (repo-relative draft path; exit 0 pass / 1 hit / 2 usage)
python shared-tools/plain-check.py gate-fixtures/plain-pass.md
python shared-tools/quality-gate.py gate-fixtures/quality-fail.md

# Offline demo page (read-only, 127.0.0.1)
python web/server.py 8791
```

Requires Python 3.10+; standard library only; the Liuyao engine bundles its own `lunar_python`. Works on Windows, macOS and Linux.

## Models and measurements

During development we used GPT-6.3 and DS1214. Personally, GPT-6.3 felt handier for divination readings and code assistance.

That is personal impression, not a benchmark, and there is no reproducible comparison data.

## What it does not guarantee

- Only **deterministic computation**: same input, same seed, reproducible output.
- **No guarantee of reading quality or predictive accuracy.** Public gates are elimination checks only (a hit blocks); passing does not prove the reader understood or the reading is right. Blind scoring and full-spread semantic review are not shipped.
- Of the 45 tarot spreads, 41 are usable, 2 blocked, 2 unverified (missing Lenormand/oracle deck data or unverified position objects). Relationship spread position 5 ("their real attitude") may state board tendency, but a full-mind assertion ("what she really thinks is...") is banned; observable signals and falsification conditions are required.
- The Liuren full-corpus check compares the three transmissions' branches only, not the heavenly generals; it is not cross-checked case by case against every classical edition.
- Classical source texts, transcripts and delivered samples are not in this repo.
- Dream interpretation is not in this repo (draft). Ziwei, astrology and yarrow casting are self-written prototypes now in the repo and self-tested; they were cross-checked against third-party charts (Ziwei 96/96 fields match; astrology 36 fields, 28 match, 8 planet positions lacked general precession and were fixed, residuals ≤0.06–0.23°; yarrow 2 cases 28/28 match), but they are not ephemeris-grade.

## License

- Code: Apache-2.0 (`LICENSE`)
- Card images/data: CC BY 4.0 (see `cells/塔罗/LICENSE-RWS.txt`)
- Subdirectories with their own LICENSE (Liuyao engine, lunar_python, Liuren, liuren-public-handover) follow their local license
- Names and logos are not granted by the license (see `NOTICE.md`)

## Feedback / collaboration

- **Issues** (bugs / features / usage): https://github.com/hkhkhkhh2211/augur/issues
- **Discussions** (collaboration, integrations): https://github.com/hkhkhkhh2211/augur/discussions
- If you want to co-build the "verifiable check layer" (gates) or use this in a skill / bot / mini-app, post in Discussions or open an issue titled "collaboration".
