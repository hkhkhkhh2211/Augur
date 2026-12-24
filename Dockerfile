# augur —— 纯 Python 工具包；这个镜像只用于把 CLI / MCP / 离线页放进容器
FROM python:3.12-slim
WORKDIR /app
COPY . /app
# 无第三方依赖；六爻引擎自带 lunar_python
CMD ["python", "liuyao/engine/scripts/run_liuyao.py", "--selfcheck"]
