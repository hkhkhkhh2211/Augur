# Lessons

- 脱敏按行删会漏：docstring 里仍有内部称呼 -> 全量模式扫描 + 通读复查。
- 跑过脚本后 `git add -A` 带上 `__pycache__` -> `.gitignore` 先行、用 `python -B`、提交前 `git status`。
- tarot-draw 的路径层级错一层时 `load_linkages` 静默返回空 -> 路径常量统一 + 断言文件可读。
- 模型窗口元数据写错会让压缩阈值落回旧值 -> 改配置先确认实际生效实例，报阈值带 contextWindow/headroom/reserved。
