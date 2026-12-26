# Leak scan report

Scan performed before publishing the staged package.

- Patterns: personal identifiers, local drive paths (`D:\`, `C:\`), bot ids (`bot-`), token prefixes (`sk-`, `Bearer `, `gho_`, `github_pat_`).
- Files scanned: 119 text files (`.py`, `.json`, `.md`, `.txt`, `.jsonl`, `.yml`, `.toml`, `.gitignore`).
- Hits: 4 lines, all the word `\u4e3b\u4eba` inside classical almanac verse strings in the vendored
  `lunar_python/util/LunarUtil.py` (e.g. line 114 "辛不合酱主人不尝"). These are original classical texts,
  not personal references -> false positives, kept as-is.
- No local drive path, bot id, token prefix or personal name matched.

Files removed before publishing because they carried local absolute paths or owner data:
- 11 qimen scripts referencing local corpus paths / owner's lifetime chart
- 1 liuren script referencing a local corpus path
- personal note line removed from shared-tools/lenormand-draw.py
- 4 liuyao scripts referencing local corpus paths

<!-- augur-push-smoke 20261226 -->
