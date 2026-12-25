#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""divination-mcp.py — 占卜技能的 MCP 薄壳（纯标准库，stdio JSON-RPC 2.0）。

只做协议转发，不重新实现任何术数算法：
  liuyao_paipan   -> liuyao/engine/scripts/run_liuyao.py
  tarot_draw      -> kit-tools/tarot-draw.py
  lenormand_draw  -> shared-tools/lenormand-draw.py
  liuren_sanzhuan -> cells/六壬/liuren_public.py (import 调 sanzhuan_full)

支持方法：initialize、notifications/initialized、tools/list、tools/call、ping。
传输：一行一条 JSON；响应一行一条 JSON。stdout 只写协议消息，日志写 stderr。

用法：
  python mcp/divination-mcp.py            # 作为 MCP stdio server
  python mcp/divination-mcp.py --selftest # 进程内自检：跑 tools/list 与 tools/call

环境变量：
  DIVINATION_ROOT   仓根（含 cells/ 与 kit-tools/ 的那一层），缺省自动向上查找
  DIVINATION_PYTHON 调子脚本用的 Python，缺省 sys.executable
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import traceback

SERVER_NAME = "divination-mcp"
SERVER_VERSION = "0.1.0"
PROTOCOL_VERSION = "2024-11-05"

TOOLS = [
    {
        "name": "liuyao_paipan",
        "description": "六爻排盘：调用 run_liuyao.py，返回确定性卦盘 JSON（result/prompt/artifacts）。"
                       "method 支持 auto|lines|coins；lines 为初爻至上爻的 6/7/8/9，coins 为斜杠分隔的六轮正反。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "question": {"type": "string", "description": "占问事项"},
                "category": {"type": "string", "default": "general",
                             "enum": ["general", "career", "wealth", "relationship", "academic",
                                      "travel", "home", "legal_risk", "relationship_family"]},
                "method": {"type": "string", "default": "auto", "enum": ["auto", "lines", "coins"]},
                "lines": {"type": "string", "description": "method=lines 时必填，如 7,8,8,6,7,8"},
                "coins": {"type": "string", "description": "method=coins 时必填，如 正反反/正正反/..."},
                "timezone": {"type": "string", "default": "Asia/Shanghai"}
            },
            "required": ["question"]
        },
    },
    {
        "name": "tarot_draw",
        "description": "塔罗抽牌：调用 tarot-draw.py，按 seed 确定性抽牌。"
                       "必须给登记过的 spread_name（如 past_present_future / tarot_celtic_cross），n 须与登记位数一致。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "seed": {"type": "string", "description": "种子，如 原生家庭|-9213|2026-11-30"},
                "spread_name": {"type": "string", "description": "登记牌阵名"},
                "n": {"type": "integer", "minimum": 1, "maximum": 78},
                "allow_unregistered": {"type": "boolean", "default": False}
            },
            "required": ["seed", "spread_name"]
        },
    },
    {
        "name": "lenormand_draw",
        "description": "雷诺曼抽牌：调用 lenormand-draw.py，36 张含 timing。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "seed": {"type": "string", "description": "种子"},
                "n": {"type": "integer", "minimum": 1, "maximum": 36, "default": 3},
                "entropy": {"type": "boolean", "default": False}
            },
            "required": ["seed"]
        },
    },
    {
        "name": "liuren_sanzhuan",
        "description": "大六壬三传：调 cells/六壬/liuren_public.py 的 tianpan/sike/sanzhuan_full，"
                       "返回天地盘、四课与三传（含未裁标记）。四项输入须为干支/月将/占时原文。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "gan": {"type": "string", "description": "日干，甲…癸"},
                "zhi": {"type": "string", "description": "日支，子…亥"},
                "jiang": {"type": "string", "description": "月将，子…亥"},
                "shi": {"type": "string", "description": "占时，子…亥"}
            },
            "required": ["gan", "zhi", "jiang", "shi"]
        },
    },
    {
        "name": "gate_quality_check",
        "description": "对外稿质量闸（G1–G4 排除法）：调 shared-tools/quality-gate.py <draft>。"
                       "只读仓内相对路径；exit 0 全过 / 1 有 FAIL / 2 用法错。",
        "inputSchema": {
            "type": "object",
            "properties": {"draft": {"type": "string", "description": "仓内相对路径的对外稿 .md"}},
            "required": ["draft"]
        },
    },
    {
        "name": "gate_plain_check",
        "description": "人话闸（排除法）：调 shared-tools/plain-check.py --file <draft>。"
                       "exit 0 全过 / 1 有规则命中 / 2 用法错 / 3 环境错。",
        "inputSchema": {
            "type": "object",
            "properties": {"draft": {"type": "string", "description": "仓内相对路径的对外稿 .md"}},
            "required": ["draft"]
        },
    },
    {
        "name": "gate_leak_check",
        "description": "句级泄漏检查（只报不判）：调 shared-tools/leak-check.py <draft> <material...>。"
                       "exit 0 无命中 / 1 有命中 / 2 缺正文边界 / 3 崩溃。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "draft": {"type": "string", "description": "仓内相对路径的稿件 .md"},
                "material": {"type": "array", "items": {"type": "string"}, "minItems": 1,
                             "description": "仓内相对路径的材料文件（≥1 个）"}
            },
            "required": ["draft", "material"]
        },
    },
    {
        "name": "gate_check_reading",
        "description": "解读稿总闸（多闸聚合）：调 shared-tools/check-reading.py <draft> [--session] [--draw] [--expected-spread]。"
                       "exit 0 可发 / 1 有 FAIL / 2 无适用检查或未核。只读仓内相对路径。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "draft": {"type": "string", "description": "仓内相对路径的解读稿 .md"},
                "session": {"type": "string", "description": "可选，六爻盘面 JSON 相对路径"},
                "draw": {"type": "string", "description": "可选，塔罗抽牌记录 JSON 相对路径"},
                "expected_spread": {"type": "string", "description": "可选，预选阵名"}
            },
            "required": ["draft"]
        },
    },
]


def find_root():
    env = os.environ.get("DIVINATION_ROOT")
    if env and os.path.isdir(env):
        return os.path.abspath(env)
    here = os.path.dirname(os.path.abspath(__file__))
    cur = here
    for _ in range(6):
        for cand in (cur, os.path.join(cur, "divination-skills")):
            if os.path.isdir(os.path.join(cand, "cells")) and os.path.isdir(os.path.join(cand, "kit-tools")):
                return os.path.abspath(cand)
        parent = os.path.dirname(cur)
        if parent == cur:
            break
        cur = parent
    return os.path.abspath(os.path.join(here, ".."))


ROOT = find_root()
PYTHON = os.environ.get("DIVINATION_PYTHON") or sys.executable


def run_py(script_rel, args, timeout=180):
    script = os.path.join(ROOT, script_rel)
    if not os.path.isfile(script):
        return {"ok": False, "error": "脚本不存在: %s" % script}
    try:
        proc = subprocess.run(
            [PYTHON, script] + [str(a) for a in args],
            cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "超时: %s" % script_rel, "timeout": timeout}
    out = proc.stdout.strip()
    err = proc.stderr.strip()
    return {"ok": proc.returncode == 0, "exit": proc.returncode,
            "stdout": out, "stderr": err}


def _liuyao(args):
    q = str(args.get("question") or "").strip()
    if not q:
        return {"ok": False, "error": "缺 question"}
    method = args.get("method") or "auto"
    extra = []
    if method == "lines":
        if not args.get("lines"):
            return {"ok": False, "error": "method=lines 缺 lines"}
        extra = ["--method", "lines", "--lines", str(args["lines"])]
    elif method == "coins":
        if not args.get("coins"):
            return {"ok": False, "error": "method=coins 缺 coins"}
        extra = ["--method", "coins", "--coins", str(args["coins"])]
    else:
        extra = ["--method", "auto"]
    with tempfile.TemporaryDirectory() as td:
        outfile = os.path.join(td, "liuyao-session.json")
        cmd = ["liuyao/engine/scripts/run_liuyao.py",
               "--question", q,
               "--category", str(args.get("category") or "general"),
               "--timezone", str(args.get("timezone") or "Asia/Shanghai"),
               "--output", outfile] + extra
        r = run_py(cmd[0], cmd[1:])
        if r.get("ok") and os.path.isfile(outfile):
            try:
                with open(outfile, encoding="utf-8") as f:
                    session = json.load(f)
                r["session"] = session
            except Exception as exc:  # noqa: BLE001
                r["session_error"] = "读 output 失败: %s" % exc
    return r


def _tarot(args):
    seed = str(args.get("seed") or "").strip()
    spread = str(args.get("spread_name") or "").strip()
    if not seed or not spread:
        return {"ok": False, "error": "缺 seed 或 spread_name"}
    cmd = ["kit-tools/tarot-draw.py", "--seed", seed, "--spread-name", spread]
    if args.get("n") is not None:
        cmd += ["--n", str(args["n"])]
    if args.get("allow_unregistered"):
        cmd += ["--allow-unregistered"]
    return run_py(cmd[0], cmd[1:])


def _lenormand(args):
    seed = str(args.get("seed") or "").strip()
    if not seed:
        return {"ok": False, "error": "缺 seed"}
    cmd = ["shared-tools/lenormand-draw.py", "--seed", seed,
           "--n", str(args.get("n") or 3)]
    if args.get("entropy"):
        cmd += ["--entropy"]
    return run_py(cmd[0], cmd[1:])


def _liuren_runner(gan, zhi, jiang, shi):
    r"""子进程里 import liuren_public，避免污染 MCP 进程全局状态。"""
    code = r"""
import importlib.util, json, sys
path = sys.argv[1]
spec = importlib.util.spec_from_file_location("liuren_public", path)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
gan, zhi, jiang, shi = sys.argv[2:6]
for name, val in (("gan", gan), ("zhi", zhi), ("jiang", jiang), ("shi", shi)):
    pass
try:
    tp = mod.tianpan(jiang, shi)
    sk = mod.sike(gan, zhi, tp)
    res = mod.sanzhuan_full(gan, zhi, jiang, shi, tp, sk)
except Exception as exc:
    print(json.dumps({"ok": False, "error": "%s: %s" % (type(exc).__name__, exc)}, ensure_ascii=False))
    sys.exit(1)
out = {
    "ok": True,
    "input": {"gan": gan, "zhi": zhi, "jiang": jiang, "shi": shi},
    "tianpan": tp,
    "sike": [list(x) for x in sk],
    "sanzhuan": list(res),
    "resolved": bool(mod.is_resolved(res)),
}
print(json.dumps(out, ensure_ascii=False))
"""
    script = os.path.join(ROOT, "cells", "六壬", "liuren_public.py")
    if not os.path.isfile(script):
        return {"ok": False, "error": "脚本不存在: %s" % script}
    try:
        proc = subprocess.run(
            [PYTHON, "-c", code, script, gan, zhi, jiang, shi],
            cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120,
        )
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "六壬计算超时"}
    out = proc.stdout.strip()
    try:
        payload = json.loads(out.splitlines()[-1]) if out else {"ok": False, "error": "无输出"}
    except Exception:
        payload = {"ok": False, "error": "子进程输出不是 JSON", "stdout": out, "stderr": proc.stderr}
    if proc.returncode != 0 and payload.get("ok"):
        payload["ok"] = False
        payload["exit"] = proc.returncode
    if proc.stderr.strip():
        payload["stderr"] = proc.stderr.strip()
    return payload


def _liuren(args):
    vals = [str(args.get(k) or "").strip() for k in ("gan", "zhi", "jiang", "shi")]
    if not all(vals):
        return {"ok": False, "error": "gan/zhi/jiang/shi 四项必填"}
    return _liuren_runner(*vals)


def _safe_rel(p):
    """只允许仓内相对路径；拒绝绝对路径、.. 与越界。"""
    if not isinstance(p, str) or not p.strip():
        return None
    p = p.strip().replace("\\", "/")
    if p.startswith("/") or (len(p) > 1 and p[1] == ":") or ".." in p.split("/"):
        return None
    full = os.path.abspath(os.path.join(ROOT, p))
    if os.path.commonpath([full, os.path.abspath(ROOT)]) != os.path.abspath(ROOT):
        return None
    return full


def _gate_script(script_rel, argv):
    for a in argv:
        if a.startswith("--"):
            continue
        if a != script_rel:
            pass
    return run_py(script_rel, argv, timeout=45)


def _gate_quality(args):
    draft = _safe_rel(args.get("draft"))
    if not draft:
        return {"ok": False, "error": "draft 须为仓内相对路径"}
    if not os.path.isfile(draft):
        return {"ok": False, "error": "draft 不存在"}
    return run_py("shared-tools/quality-gate.py", [draft], timeout=45)


def _gate_plain(args):
    draft = _safe_rel(args.get("draft"))
    if not draft:
        return {"ok": False, "error": "draft 须为仓内相对路径"}
    if not os.path.isfile(draft):
        return {"ok": False, "error": "draft 不存在"}
    return run_py("shared-tools/plain-check.py", ["--file", draft], timeout=45)


def _gate_leak(args):
    draft = _safe_rel(args.get("draft"))
    mats = args.get("material") or []
    if not draft or not isinstance(mats, list) or not mats:
        return {"ok": False, "error": "需要 draft 与 material（至少 1 个）"}
    mfull = []
    for m in mats:
        full = _safe_rel(m)
        if not full or not os.path.isfile(full):
            return {"ok": False, "error": "material 须为仓内相对路径且存在: %s" % m}
        mfull.append(full)
    if not os.path.isfile(draft):
        return {"ok": False, "error": "draft 不存在"}
    return run_py("shared-tools/leak-check.py", [draft] + mfull, timeout=45)


def _gate_check_reading(args):
    draft = _safe_rel(args.get("draft"))
    if not draft:
        return {"ok": False, "error": "draft 须为仓内相对路径"}
    if not os.path.isfile(draft):
        return {"ok": False, "error": "draft 不存在"}
    argv = [draft]
    for key, flag in (("session", "--session"), ("draw", "--draw"),
                      ("expected_spread", "--expected-spread")):
        if args.get(key):
            full = _safe_rel(args[key])
            if not full:
                return {"ok": False, "error": "%s 须为仓内相对路径" % key}
            if key != "expected_spread" and not os.path.isfile(full):
                return {"ok": False, "error": "%s 不存在" % key}
            argv += [flag, full if key != "expected_spread" else args[key]]
    return run_py("shared-tools/check-reading.py", argv, timeout=45)


HANDLERS = {
    "liuyao_paipan": _liuyao,
    "tarot_draw": _tarot,
    "lenormand_draw": _lenormand,
    "liuren_sanzhuan": _liuren,
    "gate_quality_check": _gate_quality,
    "gate_plain_check": _gate_plain,
    "gate_leak_check": _gate_leak,
    "gate_check_reading": _gate_check_reading,
}


def _result(req_id, result):
    return {"jsonrpc": "2.0", "id": req_id, "result": result}


def _error(req_id, code, message, data=None):
    err = {"code": code, "message": message}
    if data is not None:
        err["data"] = data
    return {"jsonrpc": "2.0", "id": req_id, "error": err}


def handle(msg):
    """返回响应 dict；通知返回 None。"""
    method = msg.get("method")
    req_id = msg.get("id")
    params = msg.get("params") or {}
    if method == "initialize":
        return _result(req_id, {
            "protocolVersion": params.get("protocolVersion") or PROTOCOL_VERSION,
            "capabilities": {"tools": {}},
            "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
        })
    if method in ("notifications/initialized", "initialized"):
        return None
    if method == "ping":
        return _result(req_id, {})
    if method == "tools/list":
        return _result(req_id, {"tools": TOOLS})
    if method == "tools/call":
        name = params.get("name")
        handler = HANDLERS.get(name)
        if handler is None:
            return _error(req_id, -32602, "未知工具: %s" % name)
        try:
            payload = handler(params.get("arguments") or {})
        except Exception as exc:  # noqa: BLE001
            payload = {"ok": False, "error": "%s: %s" % (type(exc).__name__, exc),
                       "trace": traceback.format_exc(limit=3)}
        text = json.dumps(payload, ensure_ascii=False, indent=2)
        return _result(req_id, {
            "content": [{"type": "text", "text": text}],
            "isError": not bool(payload.get("ok")),
        })
    if req_id is None:
        return None
    return _error(req_id, -32601, "未知方法: %s" % method)


def serve():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except Exception as exc:  # noqa: BLE001
            resp = _error(None, -32700, "JSON 解析失败: %s" % exc)
            sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
            sys.stdout.flush()
            continue
        if isinstance(msg, list):
            resps = [r for r in (handle(m) for m in msg) if r is not None]
            if resps:
                sys.stdout.write(json.dumps(resps, ensure_ascii=False) + "\n")
                sys.stdout.flush()
            continue
        resp = handle(msg)
        if resp is not None:
            sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
            sys.stdout.flush()


def selftest():
    """不经过 stdio：直接验证 initialize / tools/list / 四个 tools/call 处理。"""
    fails = []
    init = handle({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                   "params": {"protocolVersion": PROTOCOL_VERSION}})
    if not init or "result" not in init:
        fails.append("initialize")
    tl = handle({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
    names = [t["name"] for t in tl["result"]["tools"]]
    want = ["liuyao_paipan", "tarot_draw", "lenormand_draw", "liuren_sanzhuan",
            "gate_quality_check", "gate_plain_check", "gate_leak_check", "gate_check_reading"]
    if names != want:
        fails.append("tools/list=%s" % names)
    cases = [
        ("liuyao_paipan", {"question": "自检：未来三个月工作", "category": "general", "method": "lines",
                           "lines": "7,8,8,6,7,8"}, True),
        ("tarot_draw", {"seed": "selftest|1|2026-12-18", "spread_name": "past_present_future", "n": 3}, True),
        ("lenormand_draw", {"seed": "selftest|1|2026-12-18", "n": 2}, True),
        ("liuren_sanzhuan", {"gan": "己", "zhi": "卯", "jiang": "寅", "shi": "酉"}, True),
    ]
    for i, (tool, args, expect_ok) in enumerate(cases, 3):
        r = handle({"jsonrpc": "2.0", "id": i, "method": "tools/call",
                    "params": {"name": tool, "arguments": args}})
        if "result" not in r or not r["result"].get("content"):
            fails.append("%s 无 result/content" % tool)
            continue
        payload = json.loads(r["result"]["content"][0]["text"])
        if payload.get("ok") != expect_ok:
            fails.append("%s ok=%s 期望 %s (%s)" % (tool, payload.get("ok"), expect_ok,
                                                    payload.get("error", "")[:120]))
        print("  %-16s ok=%s exit=%s" % (tool, payload.get("ok"), payload.get("exit", payload.get("resolved"))))
    if fails:
        print("SELFTEST FAIL:", "; ".join(fails))
        return 1
    print("SELFTEST PASS: initialize + tools/list + 4 tools/call")
    print("DIVINATION_ROOT=%s" % ROOT)
    return 0


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    if "--root" in sys.argv:
        print(ROOT)
        sys.exit(0)
    serve()
