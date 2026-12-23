# Lessons

## 脱敏漏 lenormand 注释
- 症状：发布后注释里仍留内部称呼/自述。
- 根因：脱敏按行删，漏了相邻注释。
- 防法：全量模式扫描 + 通读复查。

## pycache 被推
- 症状：提交里混进 `__pycache__`/`.pyc`。
- 根因：跑过脚本后 `git add -A` 连带暂存。
- 防法：`.gitignore` 先行、用 `python -B`、提交前看 `git status`。

## tarot-draw 路径层级
- 症状：`load_linkages` 静默返回空。
- 根因：相对路径层级错一层。
- 防法：路径常量统一 + 断言文件可读。

## 压缩阈值/窗口元数据
- 症状：压缩阈值落回旧值。
- 根因：模型窗口元数据写错/默认回落。
- 防法：改配置先确认生效实例，报阈值带 contextWindow/headroom/reserved。
